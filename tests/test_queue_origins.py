"""Occurrence origins survive mixed search rows, selection and queue copies."""
import json
import shutil
import subprocess
import unittest

from test_replay import ROOT, qml_function


@unittest.skipUnless(shutil.which('node'), 'Node required')
class QueueOriginsTests(unittest.TestCase):
    def run_js(self, page, body):
        functions = qml_function('sourceSong') + '\n' + '\n'.join(
            qml_function(name, 'qml/pages/' + page + '.qml')
            for name in ('originContext', 'selectedSongs'))
        if page == 'SearchPage':
            functions += '\n' + qml_function('playResult', 'qml/pages/SearchPage.qml')
        setup = r'''
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const Queue=vm.createContext({});vm.runInContext(fs.readFileSync(process.argv[1],'utf8').replace('.pragma library',''),Queue);
const songs=[{videoId:'abcdefghijk',title:'First',playable:true,setVideoId:'first'},
 {kind:'album',title:'Album',playable:false},
 {videoId:'abcdefghijk',title:'Duplicate',playable:true,setVideoId:'second'}];
const queues=[];
const state={Queue,qsTr:s=>s,selectingSongs:true,selectionActionsReady:true,selectedSongIndices:[2,0],
 selection:songs,category:'songs',isUploads:false,sortOrder:'a_to_z',pageTitle:'Library',
 kind:'artist',browseId:'UCartist',section:'songs',displayTitle:'Artist',
 playlistId:'PLoriginal',title:'Playlist',finitePlaylist:true,playlistTitle:'Playlist',
 searchResultQuery:'original',searchResultType:'all',searchResultScope:'library',
 playlistSnapshot:()=>songs,searchSnapshot:()=>songs,searchResults:{count:3,get:i=>songs[i]},
 Qt:{resolvedUrl:s=>s},pageStack:{push(){}},
 startQueue(songs,index){queues.push({songs:Queue.snapshot(songs),index});return true}
};state.backend=state;state.page=state;vm.createContext(state);
'''
        result = subprocess.run(
            ['node', '-e', setup + '\nvm.runInContext(' + json.dumps(functions) + ',state);\n' + body,
             str(ROOT / 'qml/Queue.js')], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_selected_duplicates_keep_original_rows_and_playlist_occurrence_ids(self):
        for page in ('CatalogPage', 'ContentPage', 'PlaylistPage', 'SearchPage'):
            with self.subTest(page=page):
                self.run_js(page, '''
const selected=state.selectedSongs();
assert.deepEqual(Array.from(selected,x=>x.setVideoId),['first','second']);
const queued=Queue.snapshot(selected);
assert.deepEqual(Array.from(queued,x=>JSON.parse(x.originJson).index),[0,2]);
state.sortOrder='z_to_a';state.browseId='UCdifferent';state.playlistId='PLdifferent';state.searchResultQuery='new';
const context=JSON.parse(queued[1].originJson).context;
assert.notEqual(context.order,'z_to_a');assert.notEqual(context.browseId,'UCdifferent');
assert.notEqual(context.playlistId,'PLdifferent');assert.notEqual(context.query,'new');
assert.equal(songs[0].originJson,undefined);
''')

    def test_mixed_search_playback_keeps_row_before_audio_filtering(self):
        self.run_js('SearchPage', '''
assert.equal(state.playResult(2),true);
assert.equal(queues[0].index,1);
assert.deepEqual(Array.from(queues[0].songs,x=>JSON.parse(x.originJson).index),[0,2]);
assert.equal(JSON.parse(queues[0].songs[1].originJson).context.query,'original');
assert.equal(JSON.parse(queues[0].songs[1].originJson).context.scope,'library');
''')
