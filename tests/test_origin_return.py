"""Occurrence identity and source navigation never rebuild the playback queue."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

from test_replay import ROOT, qml_function


@unittest.skipUnless(shutil.which('node'),'Node required')
class OriginTests(unittest.TestCase):
    def check_js(self, body):
        code='\n'.join(qml_function(name) for name in ('sourceTarget','returnToSource'))+'\n'+qml_function('restoreSource','qml/harbour-felismusic.qml')
        setup=r'''
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const Origin=vm.createContext({}),Queue=vm.createContext({});
vm.runInContext(fs.readFileSync(process.argv[1],'utf8').replace('.pragma library',''),Origin);
vm.runInContext(fs.readFileSync(process.argv[2],'utf8').replace('.pragma library',''),Queue);
const opened=[],popped=[],signals=[],pages=[];
const queue=[{videoId:'abcdefghijk'}],current=queue[0];
const bridge={ready:true,_queueSnapshot:queue,currentSong:current,position:42000,playing:true,
 _playlistLibraryId:'PLsource',_playlistRequest:7,playlistLoaded:true,hasSearched:true,searchBusy:false,
 searchResultQuery:'old query',searchResultType:'all',searchResultScope:'catalog',
 py:{call(){throw Error('Source navigation must not call playback/API directly')}},
 stop(){throw Error('Must not stop')},startQueue(){throw Error('Must not replace queue')}};
const state={Origin,bridge,ready:true,sourceReturnRequested:t=>signals.push(t),
 Qt:{resolvedUrl:s=>s},pageStack:{find:f=>pages.find(f),pop:p=>popped.push(p),push:(url,props)=>opened.push([url,props])}};
vm.createContext(state);vm.runInContext(CODE,state);
'''.replace('CODE',json.dumps(code))
        result=subprocess.run(['node','-e',setup+body,str(ROOT/'qml/Origin.js'),str(ROOT/'qml/Queue.js')],
                              capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_playlist_identity_survives_reordering_and_never_selects_another_copy(self):
        self.check_js('''
const context={destination:'playlist',playlistId:'PLsource'};
const rows=[{videoId:'abcdefghijk',playlistVideoId:'abcdefghijk',setVideoId:'first',title:'Same'},
 {videoId:'abcdefghijk',playlistVideoId:'abcdefghijk',setVideoId:'second',title:'Same'}];
const copy=Queue.withOrigin(rows,context,0),target=Origin.target(copy[1]);
assert.equal(target.setVideoId,'second');
assert.equal(Origin.find([rows[1],rows[0]],target,false).index,0);
assert.equal(Origin.find([rows[0]],target,false).status,'missing');
assert.equal(Origin.find([rows[0]],target,true).status,'pending');
assert.equal(Origin.target(Queue.snapshot(copy)[1]).setVideoId,'second');
assert.equal(rows[1].originJson,undefined);
''')

    def test_unique_match_follows_identity_while_identical_copies_are_ambiguous(self):
        self.check_js('''
const target={videoId:'abcdefghijk',index:0,setVideoId:'',title:'Same',subtitle:'Artist',duration:'1:00'};
const row={...target};
assert.equal(Origin.find([{videoId:'12345678901'},row],target,false).index,1);
assert.equal(Origin.find([row,row],target,false).status,'ambiguous');
assert.equal(Origin.find([{...row,title:'Other'},row],target,false).index,1);
assert.equal(Origin.find([],target,false).status,'missing');
''')

    def test_routes_recreate_sections_sort_and_search_and_reject_unknown_contexts(self):
        self.check_js('''
const upload=Origin.route({destination:'uploads',category:'upload_songs',order:'a_to_z'});
assert.equal(upload.properties.category,'upload_songs');assert.equal(upload.properties.sortOrder,'a_to_z');
const artist=Origin.route({destination:'content',kind:'artist',browseId:'MPLAUCartist',section:'library',order:'z_to_a'});
assert.equal(artist.properties.sectionOrders.songs,'z_to_a');
assert.equal(Origin.route({destination:'content',kind:'album',browseId:'MPREalbum'}).page,'ContentPage.qml');
assert.equal(Origin.route({destination:'search',query:'song',scope:'uploads',filter:'all'}).properties.queryText,'song');
for(const context of [{destination:'manual'},{destination:'search',query:'',scope:'catalog',filter:'all'},
 {destination:'content',kind:'album',browseId:'https://bad'},
 {destination:'content',kind:'artist',browseId:'MPREwrong'},
 {destination:'songs',order:'invalid'}]) assert.equal(Origin.route(context),null);
assert.equal(Origin.key({destination:'playlist',playlistId:'VLPLsame'}),Origin.key({destination:'playlist',playlistId:'PLsame',generated:true}));
assert.equal(state.sourceTarget({originJson:'bad'}),null);
assert.equal(state.returnToSource(null),false);
''')

    def test_existing_source_is_reused_without_touching_audio_or_queue(self):
        self.check_js('''
const context={destination:'content',kind:'album',browseId:'MPREalbum',section:'songs',order:'default'};
const page={originContext:()=>context,clearSongSelection(){this.cleared=true}};
pages.push(page);
const target={context,videoId:'abcdefghijk'};
assert.equal(state.restoreSource(target),true);
assert.equal(popped[0],page);assert.equal(page.originTarget,target);assert.equal(page.cleared,true);
assert.equal(opened.length,0);
assert.equal(bridge._queueSnapshot,queue);assert.equal(bridge.currentSong,current);
assert.equal(bridge.position,42000);assert.equal(bridge.playing,true);
assert.equal(state.returnToSource(target),true);assert.equal(signals[0],target);
''')

    def test_retained_playlist_reuses_reader_but_reloaded_mix_is_marked(self):
        self.check_js('''
state.restoreSource({context:{destination:'playlist',playlistId:'VLPLsource'},videoId:'abcdefghijk'});
assert.equal(opened[0][1].originReuse,true);
const target={context:{destination:'playlist',playlistId:'RDnew',generated:true},videoId:'abcdefghijk'};
state.restoreSource(target);
assert.equal(opened[1][1].originReuse,false);assert.equal(target.reloadedMix,true);
assert.equal(bridge._playlistRequest,7);
''')

    def test_search_reuses_matching_results_or_restores_the_original_query(self):
        self.check_js('''
const context={destination:'search',query:'old query',filter:'all',scope:'catalog'};
const page={originContext:()=>context,clearSongSelection(){},queryText:'unfinished edit',searchScope:'uploads',searchFilter:'songs'};
pages.push(page);state.restoreSource({context});
assert.equal(page.queryText,'old query');assert.equal(page.searchScope,'catalog');assert.equal(page.searchFilter,'all');
pages.length=0;
state.restoreSource({context});assert.equal(opened[0][1].reloadOriginSearch,false);
state.restoreSource({context:{...context,query:'different'}});assert.equal(opened[1][1].reloadOriginSearch,true);
''')

    def test_retained_playlist_page_keeps_the_exact_reader_request(self):
        source=(ROOT/'qml/pages/PlaylistPage.qml').read_text()
        handler=source.split('    Component.onCompleted: ',1)[1].split('\n    Component.onDestruction:',1)[0].strip()
        self.check_js("""
vm.runInContext('function finishSourcePage() '+HANDLER,state);
let calls=0;state.backend=bridge;state.originReuse=true;state.playlistId='VLPLsource';state.title='Source';
bridge.sourceViewClosed=true;bridge.sourceMatches=(lane,request)=>lane==='playlist' && request===7;
bridge.loadPlaylist=()=>{calls++;return 8};
state.finishSourcePage();
assert.equal(calls,0);assert.equal(state.request,7);assert.equal(bridge.sourceViewClosed,false);
state.originReuse=false;state.finishSourcePage();assert.equal(calls,1);assert.equal(state.request,8);
assert.equal(bridge._queueSnapshot,queue);assert.equal(bridge.position,42000);
""".replace('HANDLER',json.dumps(handler)))


@unittest.skipUnless(importlib.util.find_spec('PyQt5'),'Qt 5 required')
class FocusQtTests(unittest.TestCase):
    def test_progress_highlight_duplicates_errors_generated_sources_and_manual_limit(self):
        qml='''import QtQuick 2.6
Item {
 property var inputTarget: null
 property var inputContext: null
 property var rows: []
 property bool loaded: false
 property bool loading: false
 property bool more: false
 property bool failed: false
 property bool manual: false
 property int requests: 0
 property alias highlighted: locator.highlightedIndex
 property QtObject backend: QtObject {
  property var notices: []
  function sourceNotice(message) { notices=notices.concat(message) }
 }
 property QtObject view: QtObject {
  property var positions: []
  function forceLayout() {}
  function positionViewAtIndex(index,mode) { positions=positions.concat(index) }
 }
 SourceFocus {
  id: locator
  backend: parent.backend
  listView: parent.view
  target: parent.inputTarget
  context: parent.inputContext
  items: parent.rows
  active: true
  loaded: parent.loaded
  loading: parent.loading
  hasMore: parent.more
  failed: parent.failed
  manual: parent.manual
  onRequestMore: {parent.requests+=1;parent.loading=true}
 }
}'''
        script=r'''
import sys,time
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlComponent,QQmlEngine
app=QGuiApplication([]);engine=QQmlEngine();warnings=[]
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
c=QQmlComponent(engine);c.setData(sys.stdin.read().encode(),QUrl.fromLocalFile(sys.argv[1]))
p=c.create();assert p is not None,[e.toString() for e in c.errors()]
b=p.property('backend');v=p.property('view')
def val(obj,name):
 x=obj.property(name)
 return x.toVariant() if hasattr(x,'toVariant') else x
def tick():
 for _ in range(8):app.processEvents()
def setp(**props):
 for k,x in props.items():p.setProperty(k,x)
 tick()
context=dict(destination='playlist',playlistId='PLtest')
row=dict(videoId='abcdefghijk',playlistVideoId='abcdefghijk',setVideoId='first',title='Same')
target=dict(context=context,videoId='abcdefghijk',setVideoId='second',title='Same',subtitle='',duration='')
setp(inputContext=context,inputTarget=target,loading=True,more=True)
assert val(v,'positions')==[]
setp(rows=[row],loaded=True)
assert val(v,'positions')==[]
setp(rows=[row,dict(row,setVideoId='second')])
assert val(v,'positions')==[1] and val(p,'highlighted')==1
setp(rows=[row,dict(row,setVideoId='second'),dict(row,setVideoId='third')])
assert val(v,'positions')==[1] and val(p,'highlighted')==1
# A changed order removes the old highlight instead of jumping a second time.
setp(rows=[dict(row,setVideoId='second'),row])
assert val(p,'highlighted')==-1 and val(v,'positions')==[1]
setp(inputTarget=None,loading=False,more=False)
setp(inputTarget=dict(target,setVideoId='gone'))
assert 'no longer' in val(b,'notices')[-1]
setp(inputTarget=None,rows=[row,row])
setp(inputTarget=dict(target,setVideoId=''))
assert 'several' in val(b,'notices')[-1]
# Failure does not discard the target; a later reload can find it.
setp(inputTarget=None,failed=True,loaded=False)
setp(inputTarget=target)
assert 'Could not load' in val(b,'notices')[-1]
setp(failed=False,loaded=True,rows=[dict(row,setVideoId='second')])
assert val(p,'highlighted')==0
setp(inputTarget=None,failed=True,loaded=True,rows=[dict(row,setVideoId='second')])
setp(inputTarget=target)
assert val(p,'highlighted')==0
setp(failed=False)
# Generated recommendations never auto-fetch an endless mix/archive.
setp(inputTarget=None,rows=[],manual=True,more=True)
setp(inputTarget=dict(target,context=dict(context,generated=True)))
assert val(p,'requests')==0 and 'mix source' in val(b,'notices')[-1]
# Finite manual archive search is bounded, and later user loading still works.
setp(inputTarget=None,loading=False,rows=[])
setp(inputTarget=target)
for i in range(1,6):
 assert val(p,'requests')==i
 setp(rows=[dict(row,setVideoId=str(n)) for n in range(i)],loading=False)
assert val(p,'requests')==5 and 'outside the loaded part' in val(b,'notices')[-1]
setp(rows=[dict(row,setVideoId='second')],more=False)
assert val(p,'highlighted')==0
# Changing to another source cannot focus its coincidentally matching song.
setp(inputTarget=None,inputContext=dict(destination='playlist',playlistId='PLother'))
old=val(v,'positions')
setp(inputTarget=target)
assert val(v,'positions')==old
assert not warnings,warnings
'''
        result=subprocess.run([sys.executable,'-c',script,str(ROOT/'qml/origin-focus-test.qml')],input=qml,
            capture_output=True,text=True,env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
