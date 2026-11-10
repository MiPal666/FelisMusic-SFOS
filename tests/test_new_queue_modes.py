"""New playback queues reset modes; invalid selections leave modes alone."""
import json
import shutil
import subprocess
import unittest
from test_replay import ROOT,qml_function

NODE=shutil.which('node')


@unittest.skipUnless(NODE,'Node needed for QML JS harness')
class NewQueueModesTests(unittest.TestCase):
    def check_js(self,assertions):
        script=r'''
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const queue=vm.createContext({});
vm.runInContext(fs.readFileSync(process.argv[1],'utf8').replace(/^\.pragma library\s*\n/,''),queue);
const selected=[];
const state={sourceLoading:false, waitingForSource:false, releaseSource(){}, sourceMatches(){return false;},Queue:queue,ready:true,shuffleEnabled:true,repeatMode:2,radioActive:true,
    stop(){},rebuildQueueView(){},playQueueIndex(index){selected.push(index);}};
vm.createContext(state);
const tracks=[{videoId:'ojvldIzbaMo'},{videoId:'abcdefghijk'}];
'''
        result=subprocess.run([NODE,'-e',script+'\nvm.runInContext('+json.dumps(qml_function('startQueue') + '\n' + qml_function('shuffleCollection'))+',state);\n'+assertions,str(ROOT/'qml/Queue.js')],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_new_playlist_album_artist_or_search_queue_starts_with_modes_off(self):
        self.check_js('''
for(const source of ['playlist','album','artist','']) {
    state.shuffleEnabled=true;
    state.repeatMode=2;
    assert.equal(state.startQueue(tracks,1,source,'Title'),true);
    assert.equal(state.shuffleEnabled,false);
    assert.equal(state.repeatMode,0);
    assert.equal(state.radioActive,false);
    assert.equal(JSON.stringify(state._playOrder),'[0,1]');
    assert.equal(selected.pop(),1);
}
''')

    def test_invalid_selection_does_not_reset_existing_queue_modes(self):
        self.check_js('''
assert.equal(state.startQueue(tracks,-1,'',''),false);
assert.equal(state.shuffleEnabled,true);
assert.equal(state.repeatMode,2);
assert.equal(state.radioActive,true);
assert.equal(selected.length,0);
''')

    def test_collection_shuffle_keeps_duplicate_occurrences_and_original_indices(self):
        self.check_js('''
const collection = [tracks[0], {...tracks[1], playable:false}, tracks[0], tracks[1]];
assert.equal(state.shuffleCollection(collection,'PLalbum','Album'),true);
assert.equal(state.shuffleEnabled,true);
assert.equal(state.repeatMode,0);
assert.equal(state.queueSourceId,'PLalbum');
assert.equal(state._queueSnapshot.length,4);
assert.equal(JSON.stringify(Array.from(state._playOrder).sort()),'[0,2,3]');
assert.equal(selected[0],state._playOrder[0]);
''')
