"""Playlist UI must not retain ListModel.get() objects across page destruction."""
import json
import shutil
import subprocess
import unittest
from test_replay import qml_function


@unittest.skipUnless(shutil.which('node'), 'Node required for production JS')
class PlaylistViewSnapshotTests(unittest.TestCase):
    def check_js(self, body):
        code='\n'.join(qml_function(name) for name in (
            'refreshPlaylistViewItems','playlistSnapshot','appendPlaylistRows',
            'applyPlaylistOrder','finishPlaylistRemoval'))
        script='''const assert=require('node:assert/strict'),vm=require('node:vm');
const rows=[];
const state={playlistViewItems:[],_removedPlaylistRows:{},_playlistLibraryId:'PLone',
 _playlistRemoveRequest:1,playlistRemove:{},queueSourceId:'',playlistHeader:{total:3},
 playlistResults:{get count(){return rows.length},get(i){return rows[i]},
 append(row){rows.push({...row})},remove(i,n){rows.splice(i,n)},
 move(from,to,n){rows.splice(to,0,...rows.splice(from,n))}}};
vm.createContext(state);
vm.runInContext(CODE,state);
'''.replace('CODE',json.dumps(code))
        result=subprocess.run(['node','-e',script+body],text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_display_snapshot_is_detached_and_no_get_is_needed_to_read_it(self):
        self.check_js('''
state.appendPlaylistRows([{videoId:'abcdefghijk',duration:'1:00',setVideoId:'first',
 playlistVideoId:'abcdefghijk',playable:true,likeStatus:'LIKE',albumId:'MPREalbum',artistLinksJson:'[]'}]);
const saved=state.playlistSnapshot();
rows[0].duration='9:00';rows[0].setVideoId='mutated';
const get=state.playlistResults.get;
state.playlistResults.get=()=>{throw Error('UI read a live model wrapper')};
assert.equal(state.playlistSnapshot()[0].duration,'1:00');
assert.equal(saved[0].setVideoId,'first');
assert.equal(saved[0].playlistVideoId,'abcdefghijk');
assert.equal(saved[0].likeStatus,'LIKE');
state.playlistSnapshot().pop();assert.equal(state.playlistSnapshot().length,1);
state.playlistResults.get=get;
state.refreshPlaylistViewItems();assert.equal(state.playlistSnapshot()[0].duration,'9:00');
''')

    def test_append_move_and_verified_removal_keep_exact_occurrences_in_view_cache(self):
        self.check_js('''
state.appendPlaylistRows(['first','second','third'].map(setVideoId=>({
 videoId:'abcdefghijk',playlistVideoId:'abcdefghijk',setVideoId,duration:'1:00',playable:true})));
assert.equal(state.playlistSnapshot().length,3);
assert.equal(state.applyPlaylistOrder(['third','first','second']),true);
assert.equal(state.playlistSnapshot().map(row=>row.setVideoId).join(','),'third,first,second');
state.playlistRemove={pending:true,playlistId:'PLone',setVideoIds:['first']};
state.finishPlaylistRemoval({request:1,playlistId:'PLone',outcome:'removed'});
assert.equal(state.playlistSnapshot().map(row=>row.setVideoId).join(','),'third,second');
state.appendPlaylistRows([{setVideoId:'first',videoId:'abcdefghijk',playable:true}]);
assert.equal(state.playlistSnapshot().length,2);
assert.equal(state.applyPlaylistOrder(['missing','second']),false);
assert.equal(state.playlistSnapshot().map(row=>row.setVideoId).join(','),'third,second');
''')
