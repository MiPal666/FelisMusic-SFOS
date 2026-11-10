"""Exercise Backend.qml replay functions with an EndOfMedia player double.

This catches a backend which cannot seek/play a finished source without reopening
it. Actual Qt/GStreamer playback is still a required device check.
"""
from pathlib import Path
import json
import re
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which('node')


def qml_function(name, path='qml/Backend.qml'):
    source = (ROOT / path).read_text()
    start = source.index('    function ' + name + '(')
    end = re.search(r'^    }$', source[start:], re.MULTILINE).end() + start
    return source[start:end]


@unittest.skipUnless(NODE, 'Node is needed for the QML JavaScript test harness')
class ReplayTests(unittest.TestCase):
    def check_js(self, assertions):
        functions = '\n'.join(qml_function(name) for name in (
            'restartCompletedSource', 'finishReplay', 'clearSource', 'stop', 'cancelRefill'))
        setup = r'''
const assert = require('node:assert/strict');
const vm = require('node:vm');
const calls = [];
let source = 'file:///cached.m4a';
let ended = true;
const state = {
    radioActive:false, _radioArmed:false, _refillRequest:0, refillBusy:false,
    waitingForRadio:false, _refillNextAt:0, radioMessage:"",
    mixBusy: false,
    _autoAdvance: true, _playRequest: 7, _uri: source, ready: true,
    preparing: false, queueRemovalPending: false,
    replay: {
        running: false,
        restart() { this.running = true; },
        stop() { this.running = false; },
    },
    py: { call(method, args) { calls.push([method, args]); } },
    audio: {
        get source() { return source; },
        set source(value) {
            source = value;
            if (!value) ended = false;
            calls.push(['source', value]);
        },
        stop() { calls.push(['stop']); },
        play() {
            assert.equal(ended, false, 'EndOfMedia source must be reopened');
            assert.equal(source, 'file:///cached.m4a');
            calls.push(['play']);
        },
    },
};
vm.createContext(state);
'''
        result = subprocess.run(
            [NODE, '-e', setup + '\nvm.runInContext(' + json.dumps(functions)
             + ', state);\n' + assertions],
            text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_reopens_retained_local_file_without_download_or_release(self):
        self.check_js('''
state.restartCompletedSource();
assert.equal(state._autoAdvance, false);
assert.equal(state.audio.source, '');
assert.equal(state._uri, 'file:///cached.m4a');
assert.equal(state.replay.running, true);
state.finishReplay();
assert.equal(state._autoAdvance, true);
assert.equal(calls.filter(c => c[0] === 'play').length, 1);
assert.equal(calls.filter(c => c[0].startsWith('felismusic.')).length, 0);
''')

    def test_stop_cancels_pending_replay_and_releases_file(self):
        self.check_js('''
state.restartCompletedSource();
state.stop();
assert.equal(state.replay.running, false);
state.finishReplay(); // Even a stale callback must be harmless.
assert.equal(state._autoAdvance, false);
assert.equal(calls.filter(c => c[0] === 'play').length, 0);
assert.equal(calls.filter(c => c[0] === 'felismusic.controller.release').length, 1);
''')

    def test_track_switch_rejects_old_replay(self):
        self.check_js('''
state.restartCompletedSource();
state._playRequest++;
state.clearSource();
state._uri = 'file:///next.m4a';
state.finishReplay();
assert.equal(calls.filter(c => c[0] === 'play').length, 0);
assert.equal(state._autoAdvance, false);
''')

    def test_failed_reload_cannot_play_after_error_handler_stops(self):
        self.check_js('''
state.restartCompletedSource();
Object.defineProperty(state.audio, 'source', {
    set(value) { if (value) state.stop(); },
});
state.finishReplay();
assert.equal(calls.filter(c => c[0] === 'play').length, 0);
assert.equal(state._autoAdvance, false);
''')
