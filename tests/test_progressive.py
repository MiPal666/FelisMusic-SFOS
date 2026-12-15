"""Progressive source ownership, delayed pages and the real QML queue functions."""
from contextlib import contextmanager
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from test_replay import ROOT, qml_function
sys.path.insert(0, str(ROOT / 'python'))
from felismusic.controller import Controller


class ProgressiveControllerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.messages, self.first, self.entered, self.release = [], Event(), Event(), Event()
        @contextmanager
        def api(**kwargs):
            yield object()
        store = SimpleNamespace(api=api, path=Path(self.temp.name) / 'session', cancel_import=lambda: None)
        store.has_saved = store.path.exists
        def send(event, data):
            self.messages.append((event, data))
            self.first.set()
        self.controller = Controller(send, store=store, cache=Path(self.temp.name) / 'cache')
        def pages(api, category, cancelled):
            yield {'items': [{'title': category}], 'more': category == 'songs'}
            if category == 'songs':
                self.entered.set()
                if not self.release.wait(3):
                    raise TimeoutError('Test gate timeout')
                if getattr(self, 'page_failure', False):
                    raise RuntimeError('private URL must not escape')
                yield {'items': [{'title': 'last'}], 'more': False}
        self.patcher = patch('felismusic.controller.browsing.catalog_pages', pages)
        self.patcher.start()

    def join(self):
        with self.controller._lock:
            threads = list(self.controller._threads)
        for thread in threads:
            thread.join(3)
            self.assertFalse(thread.is_alive())

    def tearDown(self):
        self.release.set()
        self.controller.shutdown()
        self.join()
        self.patcher.stop()
        self.temp.cleanup()

    def load(self):
        self.controller.load_catalog('songs', 1)
        self.assertTrue(self.first.wait(2))
        self.assertTrue(self.entered.wait(2))
        self.assertEqual(self.messages[0][1]['more'], True)

    def test_first_batch_published_before_next_request_finishes(self):
        self.load()
        self.assertEqual(len(self.messages), 1)
        self.release.set()
        self.join()
        self.assertEqual([data['more'] for _, data in self.messages], [True, False])

    def test_playing_source_survives_new_browse_and_targeted_cancellation(self):
        self.load()
        self.controller.pin_browse('catalog', 1)
        self.controller.load_catalog('liked', 2)
        self.controller.cancel_browse('catalog', 2)
        self.release.set()
        self.join()
        old = [data for _, data in self.messages if data['request'] == 1]
        self.assertEqual([data['more'] for data in old], [True, False])
        self.assertFalse(self.controller._browse_pinned)
        self.assertFalse(any(':' in lane for lane in self.controller._tokens))

    def test_cancellation_suppresses_late_batch(self):
        self.load()
        self.controller.cancel_browse('catalog', 1)
        self.release.set()
        self.join()
        self.assertEqual(len(self.messages), 1)

    def test_partial_failure_retains_first_batch_and_emits_safe_error(self):
        self.page_failure = True
        self.load()
        self.release.set()
        self.join()
        self.assertEqual(self.messages[-1], ('catalog_error', {'request': 1}))
        self.assertEqual(self.messages[0][1]['items'][0]['title'], 'songs')


@unittest.skipUnless(shutil.which('node'), 'Node required for QML harness')
class ProgressiveQueueTests(unittest.TestCase):
    def check_js(self, assertions):
        functions = '\n'.join(qml_function(name) for name in (
            'sourceMatches', 'bindSource', 'closeBrowseView', 'releaseSource', 'appendSource', 'sourceFailed',
            'startQueue', 'handleEnd', 'stop', 'cancelRefill', 'playQueueIndex', 'enqueueSong', 'enqueueSongs',
            'rebuildQueueView', 'appendQueueRow', 'removeQueueOccurrence', 'sourceSong', 'canMoveQueueItem', 'moveQueueItem', 'cancelPage', 'cancelBrowse'))
        setup = r'''
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const queue=vm.createContext({});
vm.runInContext(fs.readFileSync(process.argv[1],'utf8').replace(/^\.pragma library\s*\n/,''),queue);
const calls=[], rows=[];
const track=n=>({videoId:String(n).padStart(11,'0'),title:'Song '+n});
const state={castSelected:false,outputBusy:false,sourceViewClosed:false,_sourceContext:{},_sourceOffset:0,_catalogRequest:1,_contentRequest:0,_playlistRequest:0,Queue:queue,ready:true,qsTr:s=>s,sourceLoading:false,waitingForSource:false,
 _queueViewOrder:[0,1],_sourceLane:'',_sourceRequest:-1,sourceMessage:'',mixBusy:false,radioActive:false,_radioArmed:false,
 _refillRequest:0,_refillNextAt:0,refillBusy:false,waitingForRadio:false,radioMessage:'',
 _playRequest:0,_autoAdvance:true,_uri:'file:///current',hasSource:true,preparing:false,
 shuffleEnabled:false,repeatMode:0,queueIndex:0,queueRemovalPending:false,position:12000,playing:false,
 audio:{source:'file:///current'},
 py:{call(method,args){calls.push([method,args]);}},
 get canMoveQueue(){return this.ready && !this.preparing && !this.mixBusy && !this.waitingForSource && !this.waitingForRadio;},
 queueResults:{clear(){rows.length=0;},append(row){rows.push(row);},move(){},remove(index,count){rows.splice(index,count);},setProperty(){}},
 maybeSourceMore(){},rebuildQueueView(){},appendQueueRow(i){rows.push(state._queueSnapshot[i]);},syncPrefetch(){},
 clearSource(){state._autoAdvance=false;state._uri='';state.hasSource=false;},
 prepareSong(song){calls.push(['play',song.videoId]);state.currentSong=song;},
 restartCompletedSource(){calls.push(['replay']);},
};
vm.createContext(state);
'''
        assertions = '''
state.startQueue([track(1),track(2)],0,'','Source');
state.bindSource('catalog',1,true);
calls.length=0;
state._autoAdvance=true;state._uri='file:///current';state.hasSource=true;
''' + assertions
        result = subprocess.run([shutil.which('node'), '-e', setup + '\nvm.runInContext(' + json.dumps(functions)
                                 + ',state);\n' + assertions, str(ROOT / 'qml/Queue.js')], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_append_keeps_duplicates_metadata_and_paused_playback(self):
        self.check_js('''
state.appendSource('catalog',{request:1,items:[track(2),{videoId:'',playable:false},track(3)],more:false});
assert.equal(state._queueSnapshot.length,5);
assert.equal(JSON.stringify(state._playOrder),'[0,1,2,4]');
assert.equal(state.position,12000);assert.equal(state.playing,false);
assert.equal(state.queueIndex,0);assert.equal(state.sourceLoading,false);
assert.equal(calls.filter(x=>x[0]==='play').length,0);
''')

    def test_end_of_prefix_waits_then_resumes_at_first_new_playable_occurrence(self):
        self.check_js('''
state.queueIndex=1;state.repeatMode=1;
state.handleEnd();assert.equal(state.waitingForSource,true);
state.appendSource('catalog',{request:1,items:[{videoId:'',playable:false}],more:true});
assert.equal(state.waitingForSource,true);
state.appendSource('catalog',{request:1,items:[track(3)],more:false});
assert.equal(state.waitingForSource,false);assert.equal(state.queueIndex,3);
assert.equal(calls.filter(x=>x[0]==='play').length,1);
''')

    def test_stop_while_waiting_never_restarts_from_late_page(self):
        self.check_js('''
state.queueIndex=1;state.handleEnd();assert.equal(state.waitingForSource,true);
state.stop();state.appendSource('catalog',{request:1,items:[track(3)],more:false});
assert.equal(state.waitingForSource,false);assert.equal(state._queueSnapshot.length,3);
assert.equal(calls.filter(x=>x[0]==='play').length,0);
''')

    def test_new_queue_detaches_old_stream_but_manual_insert_preserves_it(self):
        self.check_js('''
state.startQueue([track(7)],0,'','New');
state.appendSource('catalog',{request:1,items:[track(3)],more:false});
assert.equal(state._queueSnapshot.length,1);
state.bindSource('catalog',2,true);
state.enqueueSong(track(8),false);
state.appendSource('catalog',{request:2,items:[track(9)],more:false});
assert.equal(state._queueSnapshot.length,3);assert.equal(state.sourceLoading,false);
''')

    def test_edits_preserve_stream_and_original_occurrences(self):
        self.check_js("""
const context={destination:'content',kind:'album',browseId:'MPREalbum',title:'Album'};
state.startQueue([track(1),track(1)],0,'','Album',false,context);
state.bindSource('content',4,true);
const initial=state._queueSnapshot[0].originJson;
context.title='Changed after starting';
const manual=state.sourceSong({...track(8),setVideoId:'occurrence'}, {destination:'playlist',playlistId:'PLother'}, 17);
assert.equal(manual.setVideoId,'occurrence');
state.enqueueSongs([manual,manual],true);
assert.equal(state.sourceLoading,true);
assert.equal(state.moveQueueItem(3,-1),true);
state.removeQueueOccurrence(1);
state.appendSource('content',{request:4,items:[track(1),track(2)],more:false});
assert.equal(state._queueSnapshot.length,5);
assert.equal(state._queueSnapshot.filter(x=>x.videoId===track(1).videoId).length,3);
assert.equal(state._queueSnapshot[0].originJson,initial);
assert.equal(JSON.parse(initial).context.title,'Album');
assert.equal(JSON.parse(state._queueSnapshot[3].originJson).index,2);
assert.equal(JSON.parse(state._queueSnapshot[4].originJson).index,3);
assert.equal(JSON.parse(state._queueSnapshot.find(x=>x.videoId===track(8).videoId).originJson).index,17);
assert.equal(state.currentSong.videoId,track(1).videoId);
""")

    def test_closed_playing_view_keeps_reader_until_queue_replacement(self):
        self.check_js("""
state.closeBrowseView('catalog',1);
assert.equal(state.sourceViewClosed,true);
assert.equal(calls.length,0);
state.enqueueSong(track(8),false);
state.appendSource('catalog',{request:1,items:[track(9)],more:true});
assert.equal(state._queueSnapshot.length,4);
assert.equal(state.sourceLoading,true);
state.startQueue([track(7)],0,'','New');
assert.equal(calls.some(x=>x[0]==='felismusic.controller.cancel_browse' && x[1][0]==='catalog' && x[1][1]===1),true);
state.appendSource('catalog',{request:1,items:[track(9)],more:false});
assert.equal(state._queueSnapshot.length,1);
""")

    def test_upload_mix_release_cancels_its_own_lane(self):
        self.check_js("""
state.releaseSource();calls.length=0;
state.bindSource('upload_mix',9,true,false,true);
state.releaseSource();
assert.equal(calls.some(x=>x[0]==='felismusic.controller.cancel_browse' && x[1][0]==='upload_mix' && x[1][1]===9),true);
assert.equal(calls.some(x=>x[0]==='felismusic.controller.cancel_browse' && x[1][0]==='playlist'),false);
""")

    def test_error_keeps_prefix_and_stops_waiting_stale_error_is_ignored(self):
        self.check_js('''
state.sourceFailed('catalog',{request:0});assert.equal(state.sourceLoading,true);
state.queueIndex=1;state.handleEnd();state.sourceFailed('catalog',{request:1});
assert.equal(state.waitingForSource,false);assert.equal(state.sourceLoading,false);
assert.equal(state._queueSnapshot.length,2);assert.ok(state.sourceMessage.length);
''')

    def test_shuffle_history_and_repeat_one_are_preserved(self):
        self.check_js('''
state.shuffleEnabled=true;state._playOrder=[1,0];state.repeatMode=2;
state.appendSource('catalog',{request:1,items:[track(3)],more:true});
assert.equal(JSON.stringify(state._playOrder),'[1,0,2]');
assert.equal(state.repeatMode,2);state.handleEnd();
assert.equal(calls.filter(x=>x[0]==='replay').length,1);
assert.equal(state.waitingForSource,false);
''')

    def test_pending_tail_waits_for_first_playable_continuation(self):
        self.check_js('''
state.queueIndex=1;state.queueRemovalPending=true;state.repeatMode=2;
state.handleEnd();
assert.equal(state.waitingForSource,true);
state.appendSource('catalog',{request:1,items:[{videoId:'',playable:false}],more:true});
assert.equal(state.waitingForSource,true);
state.appendSource('catalog',{request:1,items:[track(3),track(4)],more:false});
assert.equal(state.queueRemovalPending,false);
assert.equal(state.waitingForSource,false);
assert.equal(state._queueSnapshot.length,4);
assert.equal(state._queueSnapshot.some(song=>song.videoId===track(2).videoId),false);
assert.equal(calls.filter(c=>c[0]==='play')[0][1],track(3).videoId);
''')
