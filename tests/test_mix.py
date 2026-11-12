"""Exercise mix application/cancellation and info snapshots from Backend.qml."""
import json
import shutil
import subprocess
import unittest

from test_replay import ROOT, qml_function

NODE = shutil.which('node')


@unittest.skipUnless(NODE, 'Node is needed for the QML JavaScript harness')
class MixBackendTests(unittest.TestCase):
    def check_js(self, assertions):
        functions = '\n'.join(qml_function(name) for name in (
            'startMix', 'startCollectionMix', 'cancelMix', 'applyMix', 'rebuildQueueView', 'enqueueSong', 'enqueueSongs',
            'trackInformation', 'timestamp', 'appendQueueRow', 'cancelRefill', 'syncPrefetch'))
        setup = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const queue = vm.createContext({});
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8').replace(/^\.pragma library\s*\n/, ''), queue);
const seed = {videoId:'ojvldIzbaMo', title:'Seed', album:'Album', likeStatus:'LIKE'};
const rows = [], calls = [];
const state = {sourceUploaded:false,sourceLoading:false, waitingForSource:false, releaseSource(){}, sourceMatches(){return false;},
    radioActive:false, _radioArmed:false, _refillRequest:0, refillBusy:false,
    waitingForRadio:false, _refillNextAt:0, radioMessage:"",
    Queue:queue, qsTr:text=>text, ready:true, mixBusy:false, _mixRequest:0,
    _mixSeed:{}, errorMessage:'', currentSong:seed,
    _queueSnapshot:queue.snapshot([seed]), _playOrder:[0], _queueViewOrder:[0],
    queueIndex:0, queueRemovalPending:false, queueTitle:'Playlist', queueSourceId:'PL_test',
    hasSource:true, _uri:'file:///seed.m4a', _playRequest:7,
    playing:false, preparing:false, position:15000, duration:241000, _autoAdvance:true,
    shuffleEnabled:true, repeatMode:2,
    queueResults:{clear(){rows.length=0;}, append(row){rows.push(row);}},
    py:{call(method,args){calls.push([method,args]);}},
    stop(){calls.push(['stop']); this._uri=''; this.hasSource=false; this._playRequest++;},
    playQueueIndex(index){calls.push(['play',index]);},
};
vm.createContext(state);
vm.runInContext('String.prototype.arg = function(value) { return this.replace("%1",value); };', state);
const result = request => ({request, songs:[{videoId:'abcdefghijk', title:'Next', thumbnail:'https://example.test/radio.jpg'}]});
'''
        result = subprocess.run(
            [NODE, '-e', setup + '\nvm.runInContext(' + json.dumps(functions)
             + ', state);\n' + assertions, str(ROOT / 'qml/Queue.js')],
            text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_current_seed_mix_preserves_paused_audio_position_and_file(self):
        self.check_js('''
assert.equal(state.startMix(seed),true);
assert.equal(state._uri,'file:///seed.m4a');
assert.equal(state.queueTitle,'Playlist');
state.applyMix(result(1));
assert.equal(state.mixBusy,false);
assert.equal(state.playing,false);
assert.equal(state.position,15000);
assert.equal(state._uri,'file:///seed.m4a');
assert.equal(state._playRequest,7);
assert.equal(state._autoAdvance,true);
assert.equal(rows.length,2);
assert.equal(rows[1].thumbnail,'https://example.test/radio.jpg');
assert.equal(state.trackInformation(rows[1],1).thumbnail,'https://example.test/radio.jpg');
assert.equal(rows[0].album,'Album');
assert.equal(rows[0].likeStatus,'LIKE');
assert.equal(state.queueTitle,'Mix: Seed');
assert.equal(state.repeatMode,0);
assert.equal(state.shuffleEnabled,false);
assert.equal(calls.filter(c=>['stop','play'].includes(c[0])).length,0);
''')

    def test_different_seed_starts_only_after_success_and_ignores_old_response(self):
        self.check_js('''
state.startMix({videoId:'12345678901',title:'Other'});
state.applyMix(result(0));
assert.equal(state.queueTitle,'Playlist');
assert.equal(state._uri,'file:///seed.m4a');
state.applyMix(result(1));
assert.equal(rows[0].videoId,'12345678901');
assert.equal(state.queueIndex,0);
assert.equal(calls.filter(c=>c[0]==='stop').length,1);
assert.equal(calls.filter(c=>c[0]==='play').length,1);
assert.equal(state.queueSourceId,'');
''')

    def test_cancelled_or_superseded_mix_cannot_replace_queue(self):
        self.check_js('''
state.startMix(seed);
state.cancelMix();
state.applyMix(result(1));
assert.equal(state.queueTitle,'Playlist');
assert.equal(state._uri,'file:///seed.m4a');
state.startMix(seed);
const old = state._mixRequest;
state.startMix({videoId:'12345678901',title:'Newest'});
state.applyMix(result(old));
assert.equal(state.queueTitle,'Playlist');
state.applyMix(result(state._mixRequest));
assert.equal(state.currentSong.title,'Newest');
''')

    def test_queue_edit_cancels_mix_without_changing_playback(self):
        self.check_js('''
state.startMix(seed);
const request = state._mixRequest;
state.enqueueSong({videoId:'12345678901',title:'Manual'},true);
assert.equal(state.mixBusy,false);
state.applyMix(result(request));
assert.equal(rows[1].title,'Manual');
assert.equal(state._uri,'file:///seed.m4a');
assert.equal(state._playRequest,7);
''')

    def test_information_preserves_metadata_and_maps_shuffle_position(self):
        self.check_js('''
state._queueViewOrder=[2,0,1];
state._queueSnapshot=queue.snapshot([seed,seed,seed]);
const info = state.trackInformation(seed,0);
assert.equal(info.album,'Album');
assert.equal(info.likeStatus,'LIKE');
assert.equal(info.duration,'4:01');
assert.equal(info.queuePosition,2);
assert.equal(info.queueCount,3);
assert.equal(state.trackInformation(seed,-1).queuePosition,0);
seed.album='Changed';
assert.equal(info.album,'Album');
assert.equal(calls.length,0);
''')

    def test_collection_mix_starts_with_server_result_and_ignores_cancelled_reply(self):
        self.check_js('''
assert.equal(state.startCollectionMix('OLAKalbum','Album'),true);
assert.deepEqual(calls.at(-1)[0], 'felismusic.controller.load_collection_mix');
const first = state._mixRequest;
state.cancelMix();
state.applyMix({...result(first), collection:true});
assert.equal(state.currentSong.title,'Seed');
assert.equal(state.startCollectionMix('OLAKalbum','Album'),true);
state.applyMix({...result(state._mixRequest), collection:true});
assert.equal(state.queueTitle,'Mix: Album');
assert.equal(state.currentSong.videoId,'abcdefghijk');
assert.equal(rows.length,1);
assert.equal(state.radioActive,true);
assert.equal(state.repeatMode,0);
''')
