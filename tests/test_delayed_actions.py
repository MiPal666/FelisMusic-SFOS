"""Destructive UI actions wait, can be cancelled, and retain exact queue targets."""
import json
import shutil
import subprocess
import unittest
from test_replay import qml_function


@unittest.skipUnless(shutil.which('node'), 'Node is needed')
class DelayedActionsTests(unittest.TestCase):
    def test_countdown_and_queue_identity_guard(self):
        code = qml_function('run', 'qml/DelayedAction.qml') + '\n' + qml_function('confirmQueueAction', 'qml/pages/QueuePage.qml')
        script = r'''
const assert = require('node:assert/strict'), vm = require('node:vm');
let pending = null, writes = [];
const backend = {_queueSnapshot: [{id:'same'},{id:'same'}],
    clearQueue(){writes.push('clear')}, removeQueueItem(i){writes.push(i)}};
const s = {backend, PageStatus:{Active:1}, owner:{status:1}, active:false, qsTr:x=>x,
    execute(message, action, delay){assert.equal(delay,5000); pending=action; this.active=true},
    cancel(){pending=null; this.active=false}};
vm.createContext(s);
vm.runInContext(CODE, s);
s.destructiveAction = s;
s.confirmQueueAction(1);
assert.deepEqual(writes, []);
s.cancel();
assert.equal(pending, null);
assert.deepEqual(writes, []);
s.confirmQueueAction(1);
pending();
assert.deepEqual(writes, [1]);
s.confirmQueueAction(0);
backend._queueSnapshot = [{id:'same'}];
pending();
assert.deepEqual(writes, [1]);
s.confirmQueueAction(-1);
backend._queueSnapshot = [];
pending();
assert.deepEqual(writes, [1]);
s.confirmQueueAction(-1);
s.owner.status = 0;
pending();
assert.deepEqual(writes, [1]);
s.owner.status = 1;
s.confirmQueueAction(-1);
pending();
assert.deepEqual(writes, [1,'clear']);
'''.replace('CODE', json.dumps(code))
        result = subprocess.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
