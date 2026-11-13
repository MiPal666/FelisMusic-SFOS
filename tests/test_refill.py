"""Radio refill state machine runs actual Backend.qml JavaScript functions."""
import json
import shutil
import subprocess
import unittest

from test_replay import ROOT, qml_function

NODE = shutil.which('node')


@unittest.skipUnless(NODE, 'Node is needed for the QML JavaScript harness')
class RefillTests(unittest.TestCase):
    def check_js(self, assertions):
        functions = '\n'.join(qml_function(name) for name in (
            'maybeRefill', 'applyRefill', 'refillFailed', 'cancelRefill',
            'appendQueueRow', 'rebuildQueueView', 'handleEnd', 'clearSource', 'stop',
            'playQueueIndex', 'enqueueSong', 'enqueueSongs', 'startMix', 'togglePlayback', 'syncPrefetch',
            'canMoveQueueItem', 'moveQueueItem', 'canRemoveQueueItem', 'removeQueueItem', 'removeQueueOccurrence'))
        setup = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const queue = vm.createContext({});
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8').replace(/^\.pragma library\s*\n/, ''), queue);
const track = n => ({videoId:String(n).padStart(11,'0'), title:'Song '+n,
                    thumbnail:'https://example.test/'+n, album:'Album', likeStatus:'LIKE'});
const songs = queue.snapshot(Array.from({length:8},(_,i)=>track(i)));
const calls = [], rows = Array.from(songs), current = songs[2];
let now = 100000, source = 'file:///current.m4a';
const state = {castSelected:false,outputBusy:false,radioOrigin:{destination:"mix",generated:true},sourceUploaded:false,sourceLoading:false, waitingForSource:false, releaseSource(){}, sourceMatches(){return false;},
    Queue:queue, qsTr:text=>text, Date:{now:()=>now},
    ready:true, radioActive:true, _radioArmed:true, refillBusy:false, mixBusy:false,
    waitingForRadio:false, _mixRequest:0, _mixSeed:{}, errorMessage:"", radioMessage:'', _refillRequest:0, _refillNextAt:0,
    _queueSnapshot:songs, _playOrder:Array.from({length:8},(_,i)=>i),
    _queueViewOrder:Array.from({length:8},(_,i)=>i), queueIndex:2, queueRemovalPending:false,
    queueSourceId:'', queueTitle:'Mix', currentSong:current,
    shuffleEnabled:false, repeatMode:0, playing:true, preparing:false,
    _autoAdvance:true, _uri:source, _playRequest:7,
    position:15000, get hasSource(){return !!source;},
    get canMoveQueue(){return this.ready && !this.preparing && !this.mixBusy
        && !this.waitingForSource && !this.waitingForRadio && this._queueViewOrder.length > 0;},
    queueResults:{clear(){rows.length=0;}, append(row){rows.push(row);},
        remove(index,count){rows.splice(index,count);},
        move(from,to,count){rows.splice(to,0,...rows.splice(from,count));},
        setProperty(index,key,value){rows[index][key]=value;}},
    py:{call(method,args){calls.push([method,args]);}},
    replay:{stop(){}},
    audio:{get source(){return source;}, set source(value){source=value;},
           stop(){state.playing=false;}},
    prepareSong(song){calls.push(['prepare',song.videoId]); state.preparing=true;},
    restartCompletedSource(){calls.push(['replay']);},
};
vm.createContext(state);
'''
        result = subprocess.run(
            [NODE, '-e', setup + '\nvm.runInContext(' + json.dumps(functions)
             + ', state);\n' + assertions, str(ROOT / 'qml/Queue.js')],
            text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_refill_threshold_and_single_pending_request(self):
        self.check_js('''
state.queueIndex=1;
assert.equal(state.maybeRefill(),false);
state.queueIndex=2;
assert.equal(state.maybeRefill(),true);
assert.equal(state.maybeRefill(),false);
assert.equal(calls.length,1);
assert.equal(calls[0][0],'felismusic.controller.refill_mix');
assert.equal(calls[0][1][0],track(7).videoId);
assert.equal(state._uri,'file:///current.m4a');
assert.equal(state._playRequest,7);
''')

    def test_append_deduplicates_preserves_audio_metadata_and_existing_rows(self):
        self.check_js('''
state.playing=false; // A paused radio may load metadata, but may not resume.
state.maybeRefill();
const row = rows[0], request=state._refillRequest;
state.applyRefill({request,songs:[track(7),track(8),track(8),track(9),{videoId:'bad'}]});
assert.equal(state._queueSnapshot.length,10);
assert.equal(rows.length,10);
assert.equal(rows[0],row);
assert.equal(rows[8].thumbnail,track(8).thumbnail);
assert.equal(rows[8].album,'Album');
assert.equal(state.queueIndex,2);
assert.equal(state.currentSong,current);
assert.equal(state._playRequest,7);
assert.equal(state.position,15000);
assert.equal(state._uri,'file:///current.m4a');
assert.equal(state.playing,false);
assert.equal(state.refillBusy,false);
assert.equal(calls.filter(c=>c[0]==='prepare').length,0);
''')

    def test_natural_end_waits_for_pending_refill_then_starts_new_suffix(self):
        self.check_js('''
state.queueIndex=7;
state.maybeRefill();
const request=state._refillRequest;
state.handleEnd();
assert.equal(state.waitingForRadio,true);
assert.equal(state._uri,'');
assert.equal(state._radioArmed,true);
assert.equal(state.refillBusy,true);
state.applyRefill({request,songs:[track(8)]});
assert.equal(state.waitingForRadio,false);
assert.equal(state.queueIndex,8);
assert.equal(calls.filter(c=>c[0]==='prepare').length,1);
assert.equal(calls.find(c=>c[0]==='prepare')[1],track(8).videoId);
''')

    def test_stop_while_waiting_rejects_late_success_and_prevents_retry(self):
        self.check_js('''
state.queueIndex=7;
state.handleEnd();
const request=state._refillRequest;
state.stop();
state.applyRefill({request,songs:[track(8)]});
assert.equal(state.waitingForRadio,false);
assert.equal(state._radioArmed,false);
assert.equal(state.refillBusy,false);
assert.equal(state._queueSnapshot.length,8);
now+=60000;
assert.equal(state.maybeRefill(),false);
assert.equal(calls.filter(c=>c[0]==='prepare').length,0);
''')

    def test_empty_duplicate_block_and_network_error_retry_after_30_seconds(self):
        self.check_js('''
state.maybeRefill();
state.applyRefill({request:state._refillRequest,songs:[track(7),track(0)]});
assert.equal(state.refillBusy,false);
assert.equal(state._queueSnapshot.length,8);
assert.equal(state._refillNextAt,now+30000);
assert.equal(state.maybeRefill(),false);
now+=29999;
assert.equal(state.maybeRefill(),false);
now++;
assert.equal(state.maybeRefill(),true);
state.refillFailed(state._refillRequest);
assert.equal(state._refillNextAt,now+30000);
assert.equal(state._uri,'file:///current.m4a');
''')

    def test_move_and_remove_reject_old_radio_batch_then_allow_new_refill(self):
        for action in ('state.moveQueueItem(6,-1)', 'state.removeQueueItem(6)'):
            with self.subTest(action=action):
                self.check_js("""
state.maybeRefill();const old=state._refillRequest;
ACTION;
assert.equal(state.refillBusy,false);
const length=state._queueSnapshot.length;
state.applyRefill({request:old,songs:[track(99)]});
assert.equal(state._queueSnapshot.length,length);
assert.equal(state.playing,true);assert.equal(state.position,15000);
assert.equal(state.maybeRefill(),true);
state.applyRefill({request:state._refillRequest,songs:[track(98)]});
assert.equal(state._queueSnapshot.length,length+1);
assert.equal(JSON.parse(state._queueSnapshot.at(-1).originJson).index,-1);
""".replace('ACTION',action))

    def test_manual_queue_edit_invalidates_pending_reply_without_starting_audio(self):
        self.check_js('''
state.queueIndex=7;
state.handleEnd();
const request=state._refillRequest;
state.enqueueSong(track(10),true);
state.applyRefill({request,songs:[track(8)]});
assert.equal(state._queueSnapshot.length,9);
assert.equal(state._queueSnapshot[8].videoId,track(10).videoId);
assert.equal(state.waitingForRadio,false);
assert.equal(state.maybeRefill(),false); // No source and user cancelled waiting.
assert.equal(calls.filter(c=>c[0]==='prepare').length,0);
''')

    def test_shuffle_history_and_repeat_song_survive_refill(self):
        self.check_js('''
state.shuffleEnabled=true;
state._playOrder=[6,1,5,2,0,7,4,3];
state._queueViewOrder=state._playOrder.slice();
state.queueIndex=5;
state.maybeRefill();
assert.equal(calls[0][1][0],track(3).videoId);
state.applyRefill({request:state._refillRequest,songs:[track(8)]});
assert.equal(JSON.stringify(state._playOrder),'[6,1,5,2,0,7,4,3,8]');
assert.equal(queue.step(state._playOrder,5,-1,false),1);
state.repeatMode=2;
state.handleEnd();
assert.equal(calls.filter(c=>c[0]==='replay').length,1);
assert.equal(state.waitingForRadio,false);
''')

    def test_new_mix_and_disabled_radio_reject_pending_refill(self):
        self.check_js('''
state.maybeRefill();
const request=state._refillRequest;
state.startMix(track(10));
state.applyRefill({request,songs:[track(8)]});
assert.equal(state._queueSnapshot.length,8);
assert.equal(state.refillBusy,false);
state.mixBusy=false;
state.radioActive=false;
assert.equal(state.maybeRefill(),false);
state.queueIndex=7;
state.handleEnd();
assert.equal(state.waitingForRadio,false);
assert.equal(state._radioArmed,false);
''')


    def test_pause_control_while_waiting_cancels_future_auto_resume(self):
        self.check_js('''
state.queueIndex=7;
state.handleEnd();
const request=state._refillRequest;
state.togglePlayback();
assert.equal(state.waitingForRadio,false);
assert.equal(state._radioArmed,false);
state.applyRefill({request,songs:[track(8)]});
assert.equal(calls.filter(c=>c[0]==='prepare').length,0);
''')

    def test_remove_exact_duplicate_and_keep_paused_current_in_shuffle(self):
        self.check_js('''
state.playing=false;
state.shuffleEnabled=true;
state._queueSnapshot[0]={...current,title:'Duplicate'};
state._playOrder=[2,0,1,3,4,5,6,7];
state.rebuildQueueView();
assert.equal(state.removeQueueItem(0),true);
assert.equal(state.queueIndex,1);
assert.equal(state.currentSong,current);
assert.equal(state.position,15000);
assert.equal(state._uri,'file:///current.m4a');
assert.equal(state._playRequest,7);
assert.equal(rows[0].title,current.title);
assert.equal(rows[0].sourceIndex,1);
assert.equal(state.removeQueueItem(1),true);
assert.equal(state.removeQueueItem(1),false);
assert.equal(state.queueRemovalPending,true);
state.stop();
assert.equal(state.queueRemovalPending,false);
assert.equal(state.currentSong.videoId,track(1).videoId);
assert.equal(calls.filter(c=>c[0]==='prepare').length,0);
''')

    def test_pending_removal_overrides_repeat_one_and_prefetches_successor(self):
        self.check_js('''
state.repeatMode=2;
assert.equal(state.removeQueueItem(2),true);
assert.equal(state._queueSnapshot.length,8);
assert.equal(calls.at(-1)[1][0],track(3).videoId);
state.handleEnd();
assert.equal(state.queueRemovalPending,false);
assert.equal(state.repeatMode,2);
assert.equal(state._queueSnapshot.length,7);
assert.equal(state._queueSnapshot[state.queueIndex].videoId,track(3).videoId);
assert.equal(calls.filter(c=>c[0]==='replay').length,0);
assert.equal(calls.filter(c=>c[0]==='prepare')[0][1],track(3).videoId);
''')

    def test_pending_tail_waits_for_radio_and_plays_first_new_recommendation(self):
        self.check_js('''
state.queueIndex=7;
assert.equal(state.removeQueueItem(7),true);
state.handleEnd();
assert.equal(state.waitingForRadio,true);
assert.equal(state.queueRemovalPending,true);
state.applyRefill({request:state._refillRequest,songs:[track(8),track(9)]});
assert.equal(state.waitingForRadio,false);
assert.equal(state.queueRemovalPending,false);
assert.equal(state._queueSnapshot.some(song=>song.videoId===track(7).videoId),false);
assert.equal(calls.filter(c=>c[0]==='prepare')[0][1],track(8).videoId);
''')

    def test_manual_track_switch_removes_pending_row_and_selects_exact_duplicate(self):
        self.check_js('''
state._queueSnapshot[5]={...current,title:'Another occurrence'};
state.rebuildQueueView();
assert.equal(state.removeQueueItem(2),true);
state.playQueueIndex(5);
assert.equal(state.queueIndex,4);
assert.equal(state.currentSong.title,'Another occurrence');
assert.equal(rows[4].sourceIndex,4);
assert.equal(state.queueRemovalPending,false);
assert.equal(calls.filter(c=>c[0]==='prepare').length,1);
''')

    def test_removing_last_playable_track_keeps_unavailable_rows_and_can_enqueue(self):
        self.check_js('''
Object.assign(state,{radioActive:false,_radioArmed:false,repeatMode:1,queueIndex:0,
    _queueSnapshot:queue.snapshot([current,{title:'Unavailable',playable:false}]),_playOrder:[0]});
state.rebuildQueueView();
assert.equal(state.removeQueueItem(0),true);
state.handleEnd();
assert.equal(state.queueIndex,-1);
assert.equal(state.currentSong.videoId,undefined);
assert.deepEqual(rows.map(row=>row.title),['Unavailable']);
assert.equal(state.enqueueSong(track(9),true),true);
assert.equal(state.currentSong.videoId,track(9).videoId);
assert.equal(state.repeatMode,0);
assert.equal(calls.filter(c=>c[0]==='prepare').length,0);
''')

    def test_cast_end_advances_and_repeats_without_local_file(self):
        self.check_js('''
state.castSelected=true;state._uri='';state.audio.source='';
state.handleEnd();assert.equal(state.queueIndex,3);
assert.equal(calls.at(-1)[0],'prepare');
state.preparing=false;state._autoAdvance=true;state.repeatMode=2;
state.handleEnd();assert.equal(state.queueIndex,3);
assert.equal(calls.at(-1)[0],'prepare');
assert.equal(calls.filter(c=>c[0]==='replay').length,0);
''')
