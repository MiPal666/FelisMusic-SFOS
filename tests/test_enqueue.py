"""Queue edits must leave the actual Backend.qml playback state untouched."""
import json
import shutil
import subprocess
import unittest

from test_replay import ROOT, qml_function

NODE = shutil.which('node')


@unittest.skipUnless(NODE, 'Node is needed for the QML JavaScript harness')
class EnqueueTests(unittest.TestCase):
    def check_js(self, assertions, extra_functions=()):
        functions = '\n'.join(qml_function(name) for name in (
            'enqueueSong', 'enqueueSongs', 'rebuildQueueView', 'appendQueueRow', 'cancelRefill',
            'syncPrefetch', 'canMoveQueueItem', 'moveQueueItem',
        ))
        functions += '\n' + '\n'.join(extra_functions)
        setup = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const queue = vm.createContext({});
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8').replace(/^\.pragma library\s*\n/, ''), queue);
const current = {videoId: 'ojvldIzbaMo', title: 'Current'};
const rows = [];
const calls = [];
const state = {sourceUploaded:false,sourceLoading:false, waitingForSource:false, releaseSource(){}, sourceMatches(){return false;},
    radioActive:false, _radioArmed:false, _refillRequest:0, refillBusy:false,
    waitingForRadio:false, _refillNextAt:0, radioMessage:"",
    mixBusy: false,
    py: {call(method, args) {
        assert.ok(["felismusic.controller.cancel_browse","felismusic.controller.prefetch"].includes(method));
        calls.push([method, Array.from(args)]);
    }},
    Queue: queue, qsTr: text => text, ready: true,
    _queueSnapshot: queue.snapshot([current]), _playOrder: [0],
    queueIndex: 0, queueRemovalPending: false, queueSourceId: 'playlist', queueTitle: 'Playlist',
    shuffleEnabled: false, currentSong: current,
    _uri: 'file:///current.m4a', _autoAdvance: true, _playRequest: 12,
    playing: true, preparing: false,
    get canMoveQueue() {
        return this.ready && !this.preparing && !this.mixBusy && !this.waitingForSource
            && !this.waitingForRadio && this.queueIndex >= 0;
    },
    get hasSource() { return !!this._uri; }, repeatMode:0,
    queueResults: {
        clear() { rows.length = 0; },
        append(row) { rows.push(row); },
        move(from, to, count) { rows.splice(to, 0, ...rows.splice(from, count)); },
        setProperty(index, key, value) { rows[index][key] = value; },
    },
    stop() { throw Error('Queue edits must not stop playback'); },
    prepareSong() { throw Error('Queue edits must not resolve audio'); },
};
vm.createContext(state);
const added = {videoId: 'abcdefghijk', title: 'Added', thumbnail: 'cover'};
'''
        result = subprocess.run(
            [NODE, '-e', setup + '\nvm.runInContext(' + json.dumps(functions)
             + ', state);\n' + assertions, str(ROOT / 'qml/Queue.js')],
            text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_enqueue_does_not_touch_active_paused_preparing_or_stopped_playback(self):
        self.check_js('''
for (const [playing, preparing, uri, armed] of [
    [true,false,'file:///current.m4a',true],
    [false,false,'file:///current.m4a',true],
    [false,true,'',false], [false,false,'',false],
]) {
    Object.assign(state, {playing, preparing, _uri:uri, _autoAdvance:armed});
    assert.equal(state.enqueueSong(added, true), true);
    assert.equal(state.currentSong, current);
    assert.equal(state._uri, uri);
    assert.equal(state._playRequest, 12);
    assert.equal(state._autoAdvance, armed);
    assert.equal(state.playing, playing);
    assert.equal(state.preparing, preparing);
    assert.equal(state.queueIndex, 0);
    assert.equal(state.queueSourceId, '');
    assert.equal(rows[1].title, 'Added');
}
''')

    def test_enqueue_empty_prepares_selection_but_never_starts_audio(self):
        self.check_js('''
Object.assign(state, {_queueSnapshot:[], _playOrder:[], queueIndex:-1,
    currentSong:{}, playing:false, _uri:'', _autoAdvance:false});
assert.equal(state.enqueueSong(added, false), true);
assert.equal(state.currentSong.title, 'Added');
assert.equal(state.queueIndex, 0);
assert.equal(state._uri, '');
assert.equal(state._playRequest, 12);
assert.equal(state._autoAdvance, false);
assert.equal(rows.length, 1);
assert.equal(rows[0].thumbnail, 'cover');
''')

    def test_not_ready_or_invalid_selection_leaves_queue_intact(self):
        self.check_js('''
const original = state._queueSnapshot;
state.ready = false;
assert.equal(state.enqueueSong(added, true), false);
state.ready = true;
assert.equal(state.enqueueSong({videoId:'bad'}, true), false);
assert.equal(state._queueSnapshot, original);
assert.equal(state.currentSong, current);
assert.equal(state.queueSourceId, 'playlist');
assert.equal(rows.length, 0);
''')

    def test_enqueue_preserves_modes_in_existing_queue_but_resets_empty_queue(self):
        self.check_js('''
state.shuffleEnabled=true;
state.repeatMode=2;
assert.equal(state.enqueueSong(added,true),true);
assert.equal(state.shuffleEnabled,true);
assert.equal(state.repeatMode,2);
Object.assign(state,{_queueSnapshot:[],_playOrder:[],queueIndex:-1,currentSong:{},_uri:'',_autoAdvance:false});
assert.equal(state.enqueueSong(added,false),true);
assert.equal(state.shuffleEnabled,false);
assert.equal(state.repeatMode,0);
''')

    def test_enqueue_collection_preserves_block_and_current_audio_in_shuffled_queue(self):
        self.check_js('''
const last = {videoId:'12345678901', title:'Last'};
Object.assign(state, {
    _queueSnapshot: queue.snapshot([last,current,added]),
    _playOrder:[1,2,0],queueIndex:1,shuffleEnabled:true,repeatMode:1
});
assert.equal(state.enqueueSongs([added,{...last,playable:false},added,last],true),true);
assert.equal(JSON.stringify(Array.from(state._playOrder)), '[1,2,3,4,5,0]');
assert.equal(state._queueSnapshot[state.queueIndex].title,'Current');
assert.equal(JSON.stringify(Array.from(state._playOrder.slice(1,4),i=>state._queueSnapshot[i].title)),
             '["Added","Added","Last"]');
assert.equal(state._uri,'file:///current.m4a');
assert.equal(state._playRequest,12);
assert.equal(state.repeatMode,1);
assert.equal(state.enqueueSongs([last,added],false),true);
assert.equal(JSON.stringify(Array.from(state._playOrder.slice(-2),i=>state._queueSnapshot[i].title)),
             '["Last","Added"]');
''')

    def test_queue_selection_captures_shuffled_duplicate_occurrences_before_inserting(self):
        functions = [qml_function(name, 'qml/pages/QueuePage.qml') for name in (
            'selectedSongs', 'enqueueSelectedSongs', 'clearSongSelection', 'showCurrent',
        )]
        self.check_js('''
state.backend=state;
const first={...added,title:'First copy'};
const second={...added,title:'Second copy'};
Object.assign(state, {
    _queueSnapshot:queue.snapshot([first,added,current,second]),
    _playOrder:[2,3,0,1],queueIndex:2,shuffleEnabled:true,repeatMode:1,
    selectingSongs:true,selectedSongIndices:[2,1],selectionActionsReady:true,
    queue:{get count(){return rows.length;},get(index){return rows[index];}},
});
state.rebuildQueueView();
let scrolls=0;
state.queueViewIndex=0;
state.ListView={Contain:0};
state.list={positionViewAtIndex(){scrolls++;}};
state.showCurrent();
assert.equal(scrolls,0);
state.enqueueSelectedSongs(true);
assert.deepEqual(Array.from(state._playOrder, index=>state._queueSnapshot[index].title),
                 ['Current','Second copy','First copy','Second copy','First copy','Added']);
assert.equal(state.currentSong,current);
assert.equal(state._uri,'file:///current.m4a');
assert.equal(state._playRequest,12);
assert.equal(state.repeatMode,1);
assert.equal(state.selectingSongs,false);
assert.equal(state.selectedSongIndices.length,0);
state.showCurrent();
assert.equal(scrolls,1);
''', functions)

    def test_move_exact_duplicate_and_current_keeps_audio_and_paged_source(self):
        self.check_js('''
const first = {...added, title:'First copy'};
const second = {...added, title:'Second copy'};
const last = {videoId:'12345678901', title:'Last'};
Object.assign(state, {_queueSnapshot:queue.snapshot([first,current,second,last]),
    _playOrder:[0,1,2,3], queueIndex:1, playing:false, sourceLoading:true, repeatMode:1,
    releaseSource() { throw Error('The paged source must stay attached'); }});
state.rebuildQueueView();
assert.equal(state.moveQueueItem(2,-1),true);
assert.deepEqual(rows.map(row=>row.title), ['First copy','Second copy','Current','Last']);
assert.deepEqual(rows.map(row=>row.sourceIndex), [0,1,2,3]);
assert.equal(state.queueIndex,2);
assert.equal(state.currentSong,current);
assert.equal(state._uri,'file:///current.m4a');
assert.equal(state._playRequest,12);
assert.equal(state.playing,false);
assert.equal(state.repeatMode,1);
assert.equal(state.queueSourceId,'');
assert.equal(state.sourceLoading,true);
assert.equal(calls.at(-1)[1][0],last.videoId);
assert.equal(state.moveQueueItem(2,1),true);
assert.equal(state.queueIndex,3);
assert.equal(state._queueSnapshot[3].title,'Current');
''')

    def test_move_in_shuffle_keeps_base_order_and_unavailable_rows(self):
        self.check_js('''
const last = {videoId:'12345678901', title:'Last'};
const original = queue.snapshot([last,current,added,{title:'Blocked',playable:false}]);
Object.assign(state, {_queueSnapshot:original, _playOrder:[1,2,0], queueIndex:1, shuffleEnabled:true});
state.rebuildQueueView();
assert.equal(state.moveQueueItem(0,1),false);
assert.equal(state.moveQueueItem(1,-1),false);
assert.equal(state.moveQueueItem(0,0),false);
state.waitingForSource = true;
assert.equal(state.moveQueueItem(0,-1),false);
state.waitingForSource = false;
state.preparing = true;
assert.equal(state.moveQueueItem(0,-1),false);
state.preparing = false;
assert.equal(state.moveQueueItem(0,-1),true);
assert.equal(state._queueSnapshot,original);
assert.equal(state.queueIndex,1);
assert.equal(state.currentSong,current);
assert.deepEqual(rows.map(row=>row.sourceIndex), [1,0,2,3]);
assert.equal(queue.step(state._playOrder, state.queueIndex, 1, false), 0);
assert.equal(calls.at(-1)[1][0],last.videoId);
''')
