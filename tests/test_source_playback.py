"""Desktop artist/liked radio IDs, finite shuffle occurrences and cancellation."""
from contextlib import contextmanager
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from test_replay import ROOT, qml_function

sys.path.insert(0,str(ROOT/'python'))
from felismusic.controller import Controller
from felismusic import browsing

A,B='abcdefghijk','12345678901'


class SourceControllerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.events=[];self.api=Mock();self.private=[]
        @contextmanager
        def context(**kwargs):
            self.private.append(kwargs);yield self.api
        store=SimpleNamespace(api=context,path=Path(self.temp.name)/'session',cancel_import=lambda:None)
        store.has_saved = store.path.exists
        self.c=Controller(lambda event,data:self.events.append((event,data)),store=store,cache=Path(self.temp.name)/'cache')
        @contextmanager
        def public(**kwargs):yield self.api
        self.c._api=public
    def join(self):
        for thread in list(self.c._threads):
            thread.join(2);self.assertFalse(thread.is_alive())
    def tearDown(self):
        self.c.shutdown();self.join();self.temp.cleanup()
    def test_artist_mix_preserves_issued_id_and_filters_unavailable_duplicates(self):
        self.api.get_watch_playlist.return_value={'tracks':[
            {'videoId':A,'title':'Radio','thumbnails':[{'url':'cover'}]}, {'videoId':A},
            {'videoId':B,'isAvailable':False},{'title':'No ID'}]}
        self.c.load_artist_mix('RDEMartist',7);self.join()
        self.api.get_watch_playlist.assert_called_once_with(playlistId='RDEMartist',limit=100)
        self.assertEqual(self.events[0][0],'mix_ready');result=self.events[0][1]
        self.assertTrue(result['collection']);self.assertEqual([x['videoId'] for x in result['songs']],[A])
        self.assertEqual(result['songs'][0]['thumbnail'],'cover')
    def test_liked_radio_uses_authenticated_whole_collection_endpoint(self):
        self.api.get_watch_playlist.return_value={'tracks':[{'videoId':A}]}
        with patch.object(self.c,'_api',side_effect=AssertionError('anonymous fallback')):
            self.c.load_collection_mix('LL',2);self.join()
        self.assertEqual(len(self.private),1)
        self.api.get_watch_playlist.assert_called_once_with(playlistId='RDAMPLLL',limit=100,radio=True)
        self.assertEqual(self.events[0][0],'mix_ready')
    def test_invalid_empty_and_network_mix_errors_are_sanitized(self):
        self.c.load_artist_mix('https://wrong',1);self.join();self.api.get_watch_playlist.assert_not_called()
        self.api.get_watch_playlist.return_value={'tracks':[]}
        self.c.load_artist_mix('RDEMempty',2);self.join()
        self.c.load_collection_mix('LL',3);self.join()
        self.api.get_watch_playlist.side_effect=RuntimeError('PRIVATE_RESPONSE')
        self.c.load_artist_mix('RDEMerror',4);self.join()
        self.assertEqual(self.events,[('mix_error',{'request':i}) for i in range(1,5)])
    def test_artist_shuffle_from_library_id_loads_public_songs_and_preserves_occurrences(self):
        items=[{'videoId':A,'title':'Z','playable':True}, {'videoId':A,'title':'A','playable':True}, {'videoId':B,'title':'M','playable':True}]
        def pages(api,kind,ident,section,cancelled):
            self.assertEqual((kind,ident,section),('artist','UCartist','songs'))
            yield {'items':items[:1],'more':True}
            yield {'items':items[1:],'more':False,'sortOrders':{'a_to_z':[1,2,0]}}
        with patch('felismusic.controller.browsing.content_pages',pages):
            self.c.load_artist_shuffle('MPLAUCartist','a_to_z',8);self.join()
        result=self.events[0][1];self.assertTrue(result['shuffle']);self.assertTrue(result['collection'])
        self.assertEqual([x['title'] for x in result['songs']],['A','M','Z'])
        self.assertEqual([x['videoId'] for x in result['songs']],[A,B,A]);self.api.get_watch_playlist.assert_not_called()
    def test_artist_shuffle_failure_never_publishes_a_partial_list(self):
        def pages(*args):
            yield {'items':[{'videoId':A,'playable':True}],'more':True}
            raise RuntimeError('PRIVATE_RESPONSE')
        with patch('felismusic.controller.browsing.content_pages',pages):
            self.c.load_artist_shuffle('UCartist','default',1);self.join()
        self.assertEqual(self.events,[('mix_error',{'request':1})])
    def test_artist_shuffle_rejects_invalid_source_order_and_empty_list(self):
        with patch('felismusic.controller.browsing.content_pages',return_value=iter([])) as read:
            self.c.load_artist_shuffle('MPREalbum','default',1);self.join()
            self.c.load_artist_shuffle('UCartist','newest',2);self.join();read.assert_not_called()
            self.c.load_artist_shuffle('UCartist','default',3);self.join()
        self.assertEqual(self.events,[('mix_error',{'request':i}) for i in (1,2,3)])
    def test_stop_cancellation_suppresses_late_success_and_failure(self):
        for fail in (False,True):
            with self.subTest(fail=fail):
                entered,release=Event(),Event()
                def watch(**kwargs):
                    entered.set()
                    if not release.wait(2):raise AssertionError('test gate timeout')
                    if fail:raise RuntimeError('PRIVATE_RESPONSE')
                    return {'tracks':[{'videoId':A}]}
                self.api.get_watch_playlist.side_effect=watch
                self.c.load_artist_mix('RDEMartist',4)
                self.assertTrue(entered.wait(2));self.c.cancel_browse('mix');release.set();self.join()
                self.assertEqual(self.events,[])
    def test_artist_metadata_keeps_radio_independent_of_song_availability(self):
        data={'name':'Empty','radioId':' RDEMartist ','shuffleId':'RDAignored','songs':{}}
        meta=browsing.artist_metadata(data)
        self.assertEqual(meta['radioId'],'RDEMartist');self.assertFalse(meta['hasSongs'])
        self.assertNotIn('shuffleId',meta)
        data['songs']={'results':[{'videoId':A}]};self.assertTrue(browsing.artist_metadata(data)['hasSongs'])


@unittest.skipUnless(shutil.which('node'),'Node required')
class SourceQmlTests(unittest.TestCase):
    def run_js(self,body,extra=''):
        functions='\n'.join(qml_function(name) for name in (
            'startCollectionMix','startArtistShuffle','applyMix','shuffleCollection','startQueue','cancelMix',
            'cancelRefill','rebuildQueueView','appendQueueRow'))+'\n'+extra
        script=r'''
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const Queue=vm.createContext({});vm.runInContext(fs.readFileSync(process.argv[1],'utf8').replace('.pragma library',''),Queue);
const calls=[],rows=[],started=[];
const state={originContext:()=>({}),kind:"artist",sourceUploaded:false,ready:true,canRateSongs:true,Queue,qsTr:s=>s,mixBusy:false,_mixRequest:0,_mixSeed:{},errorMessage:'',
 _refillRequest:0,_radioArmed:true,radioActive:true,refillBusy:false,waitingForRadio:false,
 queueRemovalPending:false,_queueSnapshot:Queue.snapshot([{videoId:'12345678901',title:'Old'}]),
 queueIndex:0,_playOrder:[0],_queueViewOrder:[0],shuffleEnabled:true,repeatMode:2,queueTitle:'Old',hasSource:true,
 currentSong:{videoId:'12345678901',title:'Old'},queueSourceId:'old',sourceLoading:false,
 releaseSource(){},
 stop(){calls.push(['stop']);state.hasSource=false;if(state.mixBusy)state.cancelMix()},
 clearSource(){},playQueueIndex(i){calls.push(['play',i]);state.queueIndex=i;state.currentSong=state._queueSnapshot[i]},
 syncPrefetch(){},sourcePlaybackStarted(r){started.push(r)},
 queueResults:{clear(){rows.length=0},append(row){rows.push(row)}},py:{call(name,args){calls.push([name,args])}}};
vm.createContext(state);vm.runInContext('String.prototype.arg=function(x){return this.replace("%1",x)}',state);
vm.runInContext(CODE,state);
'''.replace('CODE',json.dumps(functions))+body
        result=subprocess.run(['node','-e',script,str(ROOT/'qml/Queue.js')],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
    def test_artist_radio_keeps_old_queue_until_success_resets_modes_and_notifies(self):
        self.run_js('''
assert.equal(state.startCollectionMix('RDEMartist','Artist','artist'),true);
assert.equal(calls.at(-1)[0],'felismusic.controller.load_artist_mix');
assert.equal(calls.at(-1)[1][0],'RDEMartist');
assert.equal(state.queueTitle,'Old');assert.equal(state.repeatMode,2);assert.equal(state.hasSource,true);
assert.equal(state.startCollectionMix('RDEMartist','Artist','artist'),false);
state.applyMix({request:state._mixRequest,collection:true,songs:[{videoId:'abcdefghijk',title:'Radio'}]});
assert.equal(state.queueTitle,'Mix: Artist');assert.equal(state.radioActive,true);
assert.equal(state.shuffleEnabled,false);assert.equal(state.repeatMode,0);
assert.equal(rows[0].title,'Radio');assert.equal(started.length,1);
''')
    def test_shuffle_success_preserves_every_occurrence_and_never_enables_radio(self):
        self.run_js('''
assert.equal(state.startArtistShuffle('MPLAUCartist','Artist','a_to_z'),true);
assert.equal(calls.at(-1)[0],'felismusic.controller.load_artist_shuffle');
assert.equal(state.queueTitle,'Old');assert.equal(state.repeatMode,2);
state.applyMix({request:state._mixRequest,collection:true,shuffle:true,songs:[
 {videoId:'abcdefghijk',title:'First'}, {videoId:'12345678901',playable:false},
 {videoId:'abcdefghijk',title:'Second'}, {videoId:'00000000000',title:'Third'}]});
assert.equal(state.radioActive,false);assert.equal(state.shuffleEnabled,true);assert.equal(state.repeatMode,0);
assert.equal(state._playOrder.length,3);
assert.deepEqual(Array.from(state._playOrder).sort(),[0,2,3]);
assert.deepEqual(rows.filter(x=>x.playable).map(x=>x.title).sort(),['First','Second','Third']);
assert.equal(started.length,1);
''')
    def test_late_results_after_cancel_or_new_request_do_not_replace_queue(self):
        self.run_js('''
state.startArtistShuffle('UCartist','Artist','default');const old=state._mixRequest;
state.cancelMix();state.applyMix({request:old,shuffle:true,songs:[{videoId:'abcdefghijk'}]});
assert.equal(state.queueTitle,'Old');assert.equal(started.length,0);
state.startCollectionMix('LL','Liked','liked');
assert.equal(calls.at(-1)[0],'felismusic.controller.load_collection_mix');
state.applyMix({request:old,collection:true,songs:[{videoId:'abcdefghijk'}]});
assert.equal(state.queueTitle,'Old');
''')
    def test_page_routes_artist_all_sections_to_public_shuffle_and_cancels_only_owned_request(self):
        extra='\n'.join(qml_function(n,'qml/pages/ContentPage.qml') for n in ('startSourcePlayback','cancelSourcePlayback'))
        self.run_js('''
state.backend=state;state.page=state;state.artistPlaybackReady=true;state.artistShuffleReady=true;
state.section='albums';state.sectionOrders={songs:'z_to_a'};state.browseId='MPLAUCartist';state.displayTitle='Artist';state.sourcePlaybackRequest=-1;
state.artistRadioId='RDEMartist';state.selection=[{kind:'album',browseId:'MPREalbum'}];
state.pageStack={push(){throw Error('Must wait for successful queue')}};
assert.equal(state.startSourcePlayback('shuffle'),true);
assert.equal(calls.at(-1)[1][1],'z_to_a');assert.equal(state.sourcePlaybackRequest,state._mixRequest);
state.cancelSourcePlayback();assert.equal(state.mixBusy,false);assert.equal(state.sourcePlaybackRequest,-1);
state.startCollectionMix('LL','Other','liked');const newer=state._mixRequest;
state.sourcePlaybackRequest=newer-1;state.cancelSourcePlayback();assert.equal(state.mixBusy,true);
state.cancelMix();state.artistRadioId='';assert.equal(state.startSourcePlayback('mix'),false);
state.artistRadioId='RDEMartist';assert.equal(state.startSourcePlayback('mix'),true);
assert.equal(calls.at(-1)[0],'felismusic.controller.load_artist_mix');
''',extra)
    def test_artist_visible_public_songs_shuffle_is_local(self):
        extra=qml_function('startSourcePlayback','qml/pages/ContentPage.qml')
        self.run_js('''
state.backend=state;state.page=state;state.artistPlaybackReady=true;state.artistShuffleReady=true;
state.section='songs';state.browseId='UCartist';state.displayTitle='Artist';state.sourcePlaybackRequest=-1;
state.selection=[{videoId:'abcdefghijk',playable:true},{videoId:'abcdefghijk',playable:true}];
let navigated=0;state.pageStack={push(){navigated++}};state.Qt={resolvedUrl:s=>s};
assert.equal(state.startSourcePlayback('shuffle'),true);assert.equal(navigated,1);
assert.equal(calls.filter(x=>x[0]==='felismusic.controller.load_artist_shuffle').length,0);
assert.equal(state._playOrder.length,2);assert.equal(state.sourcePlaybackRequest,-1);
''',extra)
    def test_liked_and_library_shuffle_are_local_and_block_partial_history_selection(self):
        extra=qml_function('startSourcePlayback','qml/pages/CatalogPage.qml')
        self.run_js('''
state.backend=state;state.page=state;state.selectionActionsReady=true;state.selectingSongs=false;
state.selection=Array.from({length:1600},(_,i)=>({videoId:'abcdefghijk',title:String(i),playable:true}));
state.pageTitle='List';state.sourcePlaybackRequest=-1;state.Qt={resolvedUrl:s=>s};state.pageStack={push(){}};
for(const category of ['liked','songs']){
 state.category=category;assert.equal(state.startSourcePlayback('shuffle'),true);
 assert.equal(state._playOrder.length,1600);assert.equal(state.radioActive,false);
 assert.equal(new Set(state._playOrder).size,1600);
}
state.category='history';assert.equal(state.startSourcePlayback('shuffle'),false);
state.category='liked';state.selectionActionsReady=false;assert.equal(state.startSourcePlayback('mix'),false);
state.selectionActionsReady=true;state.selectingSongs=true;assert.equal(state.startSourcePlayback('shuffle'),false);
state.selectingSongs=false;assert.equal(state.startSourcePlayback('mix'),true);
assert.equal(calls.at(-1)[1][0],'LL');assert.equal(state.sourcePlaybackRequest,state._mixRequest);
''',extra)

    def test_artist_action_readiness_keeps_empty_artist_radio_independent_of_shuffle(self):
        source=(ROOT/'qml/pages/ContentPage.qml').read_text()
        getters=''
        for name in ('artistPlaybackReady','artistShuffleReady'):
            expression=re.search(r'readonly property bool '+name+r': (.*?)(?=\n    (?:readonly|property))',source,re.S).group(1)
            getters+='Object.defineProperty(this,'+json.dumps(name)+',{get:function(){return ('+expression+');}});\n'
        self.run_js('''
state.backend=state;state.kind='artist';state.loaded=true;state.busy=false;state.errorText='';
state.selectingSongs=false;state.section='albums';state.artistHasSongs=false;state.selection=[];
assert.equal(state.artistPlaybackReady,true);assert.equal(state.artistShuffleReady,false);
state.artistHasSongs=true;assert.equal(state.artistShuffleReady,true);
state.section='songs';assert.equal(state.artistShuffleReady,false);
state.selection=[{playable:true}];assert.equal(state.artistShuffleReady,true);
for(const property of ['busy','selectingSongs','mixBusy']){
 state[property]=true;assert.equal(state.artistPlaybackReady,false);state[property]=false;
}
state.errorText='incomplete';assert.equal(state.artistPlaybackReady,false);
state.errorText='';state.kind='profile';assert.equal(state.artistPlaybackReady,false);
''',getters)

    def test_new_artist_radio_uses_existing_automatic_refill_without_duplicates(self):
        extra='\n'.join(qml_function(n) for n in ('maybeRefill','applyRefill','refillFailed'))
        self.run_js('''
state.startCollectionMix('RDEMartist','Artist','artist');
state.applyMix({request:state._mixRequest,collection:true,songs:[{videoId:'abcdefghijk',title:'Radio'}]});
state._radioArmed=true;state.hasSource=true;state.preparing=false;state._refillNextAt=0;
assert.equal(state.maybeRefill(),true);
assert.equal(calls.at(-1)[0],'felismusic.controller.refill_mix');assert.equal(calls.at(-1)[1][0],'abcdefghijk');
const refill=state._refillRequest;
state.applyRefill({request:refill,songs:[{videoId:'abcdefghijk'},{videoId:'00000000000'},{videoId:'00000000000'}]});
assert.equal(rows.length,2);assert.equal(rows[1].videoId,'00000000000');
assert.equal(state.radioActive,true);assert.equal(state.repeatMode,0);
state.cancelRefill();state.applyRefill({request:refill,songs:[{videoId:'99999999999'}]});assert.equal(rows.length,2);
''',extra)


class SourceNavigationQtTests(unittest.TestCase):
    def test_matching_completion_navigates_once_with_real_qt_signal_parameters(self):
        import importlib.util
        import os
        if not importlib.util.find_spec('PyQt5'):self.skipTest('Qt 5 bindings required')
        for filename in ('ContentPage','CatalogPage'):
            with self.subTest(page=filename):
                source=(ROOT/('qml/pages/'+filename+'.qml')).read_text()
                handler=re.search(r'        onSourcePlaybackStarted:.*?(?=\n        onPlaylistSaveChanged:)',source,re.S).group()
                qml='''import QtQuick 2.6
Item {
 id: page
 property int sourcePlaybackRequest: 7
 property bool passed: false
 property QtObject backend: QtObject { signal sourcePlaybackStarted(int request) }
 property QtObject pageStack: QtObject { property int pushes: 0; function push(url,properties){pushes++} }
 Connections { target: backend
 HANDLER
 }
 Component.onCompleted: {
  backend.sourcePlaybackStarted(6)
  if (pageStack.pushes!==0) throw Error('Stale completion navigated')
  backend.sourcePlaybackStarted(7)
  if (pageStack.pushes!==1 || sourcePlaybackRequest!==-1) throw Error('Matching completion lost')
  backend.sourcePlaybackStarted(7)
  if (pageStack.pushes!==1) throw Error('Completion navigated twice')
  passed=true
 }
}
'''.replace('HANDLER',handler)
                script='''import sys
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlEngine,QQmlComponent
app=QGuiApplication([]);engine=QQmlEngine();warnings=[]
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
c=QQmlComponent(engine);c.setData(sys.stdin.read().encode(),QUrl('file:///tmp/source-navigation.qml'))
p=c.create();assert p is not None,[e.toString() for e in c.errors()]
app.processEvents();assert p.property('passed');assert not warnings,warnings
'''
                result=subprocess.run([sys.executable,'-c',script],input=qml,capture_output=True,text=True,
                                      env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),timeout=15)
                self.assertEqual(result.returncode,0,result.stderr)
