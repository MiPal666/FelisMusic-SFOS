"""Actual QML prefetch scheduling follows playback order and transport state."""
import json
import shutil
import subprocess
import unittest

from test_replay import ROOT, qml_function

NODE = shutil.which('node')


@unittest.skipUnless(NODE, 'Node is needed for the QML JavaScript harness')
class PrefetchSchedulingTests(unittest.TestCase):
    def check_js(self, assertions):
        script = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs'), vm = require('node:vm');
const queue=vm.createContext({});
vm.runInContext(fs.readFileSync(process.argv[1],'utf8').replace(/^\.pragma library\s*\n/,''),queue);
const calls=[];
const state={sourceLoading:false, waitingForSource:false, releaseSource(){}, sourceMatches(){return false;},Queue:queue,ready:true,preparing:false,hasSource:true,_autoAdvance:true,
    repeatMode:0,queueIndex:0,queueRemovalPending:false,_playOrder:[0,2,3],
    _queueSnapshot:queue.snapshot([
        {videoId:'ojvldIzbaMo'}, {videoId:'',playable:false},
        {videoId:'abcdefghijk'}, {videoId:'12345678901'},
    ]),py:{call(method,args){calls.push([method,args]);}}};
vm.createContext(state);
'''
        result=subprocess.run([NODE,'-e',script+'\nvm.runInContext('
                               +json.dumps(qml_function('syncPrefetch'))+',state);\n'+assertions,
                               str(ROOT/'qml/Queue.js')],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_prefetch_targets_next_playable_track(self):
        self.check_js('''
state.syncPrefetch();
assert.equal(calls[0][0],'felismusic.controller.prefetch');
assert.equal(calls[0][1][0],'abcdefghijk');
state.queueIndex=2;
state.syncPrefetch();
assert.equal(calls[1][1][0],'12345678901');
''')

    def test_shuffle_and_repeat_queue_follow_real_next_position(self):
        self.check_js('''
state._playOrder=[2,0,3];
state.queueIndex=2;
state.syncPrefetch();
assert.equal(calls[0][1][0],'ojvldIzbaMo');
state.queueIndex=3;
state.repeatMode=1;
state.syncPrefetch();
assert.equal(calls[1][1][0],'abcdefghijk');
''')

    def test_repeat_song_queue_end_and_singleton_discard_unneeded_prefetch(self):
        self.check_js('''
state.repeatMode=2;
state.syncPrefetch();
assert.equal(calls.pop()[1][0],'');
state.repeatMode=0;
state.queueIndex=3;
state.syncPrefetch();
assert.equal(calls.pop()[1][0],'');
state.repeatMode=1;
state._playOrder=[3];
state.syncPrefetch();
assert.equal(calls.pop()[1][0],'');
''')

    def test_stopped_or_preparing_state_must_not_cancel_inflight_handoff(self):
        self.check_js('''
state.preparing=true;
state.syncPrefetch();
state.preparing=false;
state.hasSource=false;
state.syncPrefetch();
state.hasSource=true;
state._autoAdvance=false;
state.syncPrefetch();
state._autoAdvance=true;
state.ready=false;
state.syncPrefetch();
assert.equal(calls.length,0);
''')
