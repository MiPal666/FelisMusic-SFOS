"""Page cancellation must never cancel a more recent nested browse request."""
import json
import re
import shutil
import subprocess
import unittest
from test_replay import ROOT, qml_function

NODE=shutil.which('node')


@unittest.skipUnless(NODE,'Node is needed for the QML JS harness')
class BrowseRequestsTests(unittest.TestCase):
    def check_js(self,assertions,extra_functions=()):
        code='\n'.join(qml_function(name) for name in (
            'loadCatalog','loadContent','cancelPage','loadLibrary','libraryPlaylistRow','applyLibraryPage',
            'beginPlaylistCreation','createPlaylist','finishPlaylistCreation',
            'beginPlaylistSave','beginPlaylistSelection','savePlaylistSongs','finishPlaylistSave',
            'beginPlaylistEdit','savePlaylistEdit','finishPlaylistEdit',
            'playlistSnapshot','refreshPlaylistViewItems','canRemovePlaylistSongs','removePlaylistSongs','finishPlaylistRemoval','appendPlaylistRows',
            'canMovePlaylistSong','movePlaylistSong','finishPlaylistMove','applyPlaylistOrder',
            'isPlaylistDeleted','beginPlaylistDelete','confirmPlaylistDelete','finishPlaylistDelete',
        ))
        code += '\n' + '\n'.join(extra_functions)
        script=r'''
const assert=require('node:assert/strict'),vm=require('node:vm');
const calls=[];
const rows=[];
const songs=[];
const searchRows=[];
const state={sourceSong:song=>song,originContext:()=>({}),sourcePlaybackRequest:-1,sourceLoading:false, waitingForSource:false, releaseSource(){}, sourceMatches(){return false;},ready:true,accountName:'Test',_catalogRequest:0,_contentRequest:0,
             _libraryRequest:0,_playlistCreateRequest:0,playlistCreation:{},_pendingCreatedPlaylists:[],
             playlistLibraryRevision:0,canRateSongs:true,qsTr:text=>text,
             playlistSave:{},_playlistSaveRequest:0,playlistItemsChanged(){},
             playlistEdit:{},_playlistEditRequest:0,playlistEditor:null,_playlistRequest:0,_playlistLibraryId:'',
             playlistBusy:false,playlistHasMore:false,playlistError:'',playlistMove:{},_playlistMoveRequest:0,
             get playlistViewItems(){return songs.map(song=>({...song}));},set playlistViewItems(value){},
             playlistHeader:{},playlistRemove:{},_playlistRemoveRequest:0,_removedPlaylistRows:{},queueSourceId:'',
             playlistDelete:{},_playlistDeleteRequest:0,_deletedPlaylists:[],playlistDeleted(){},
             playlistSearchResults:{get count(){return searchRows.length;},get(index){return searchRows[index];},
                 remove(index,count){searchRows.splice(index,count);}},
             playlistResults:{
                 get count(){return songs.length;},get(index){return songs[index];},
                 clear(){songs.length=0;},
                 append(row){songs.push(row);},remove(index,count){songs.splice(index,count);},
                 move(from,to,count){songs.splice(to,0,...songs.splice(from,count));},
             },
             libraryResults:{
                 get count(){return rows.length;},get(index){return rows[index];},
                 clear(){rows.length=0;},append(row){rows.push(row);},
                 remove(index,count){rows.splice(index,count);},insert(index,row){rows.splice(index,0,row);},
                 setProperty(index,key,value){rows[index][key]=value;},
             },
             py:{call(method,args){calls.push([method,args]);}}};
vm.createContext(state);
'''
        result=subprocess.run([NODE,'-e',script+'\nvm.runInContext('+json.dumps(code)+',state);\n'+assertions],
                              capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_old_page_destruction_cannot_cancel_new_nested_page(self):
        self.check_js('''
const old=state.loadContent('album','MPREold','songs');
const fresh=state.loadContent('artist','UCmain','songs');
state.cancelPage('content',old);
assert.equal(state._contentRequest,fresh);
assert.equal(calls.length,3);
assert.deepEqual(Array.from(calls[2][1]),['content',old]);
state.cancelPage('content',fresh);
assert.equal(state._contentRequest,fresh+1);
assert.equal(calls[3][0],'felismusic.controller.cancel_browse');
assert.deepEqual(Array.from(calls[3][1]),['content',fresh]);
''')

    def test_playlist_multiselect_saves_occurrences_in_list_order_without_playing(self):
        self.check_song_selection('PlaylistPage')

    def test_album_multiselect_saves_occurrences_in_list_order_without_playing(self):
        self.check_song_selection('ContentPage')

    def test_catalog_multiselect_saves_occurrences_in_list_order_without_playing(self):
        self.check_song_selection('CatalogPage')

    def test_search_multiselect_saves_occurrences_in_result_order_without_playing(self):
        self.check_song_selection('SearchPage')

    def test_queue_multiselect_saves_occurrences_in_display_order_without_playing(self):
        self.check_song_selection('QueuePage')

    def test_dynamic_mix_selection_uses_the_loaded_preview(self):
        source = (ROOT / 'qml/pages/PlaylistPage.qml').read_text()
        expression = re.search(
            r'readonly property bool selectionReady: (.*?)(?=\n    readonly)',
            source, re.DOTALL,
        ).group(1)
        getter = 'Object.defineProperty(this, "selectionReady", {get: function() {return (' + expression + ');}});'
        self.check_js('''
state.backend=state; state.request=0; state.finitePlaylist=false;
state.playlistLoaded=true; state.playlistDynamic=true;
state.playlistHasMore=true; state.playlistBusy=false; state.mixBusy=false;
state.moveState={}; state.removal={};
songs.push({videoId:'abcdefghijk',playable:true});
assert.equal(state.selectionReady,true);
state.playlistBusy=true;
assert.equal(state.selectionReady,true);
state.playlistError='Continuation failed';
assert.equal(state.selectionReady,true);
state.playlistDynamic=false;
assert.equal(state.selectionReady,false);
state.finitePlaylist=true; state.playlistError=''; state.playlistBusy=false;
assert.equal(state.selectionReady,false);
state.playlistHasMore=false;
assert.equal(state.selectionReady,true);
state.playlistLoaded=false;
assert.equal(state.selectionReady,false);
''', [getter])

    def test_search_selection_requires_finished_song_results(self):
        source = (ROOT / 'qml/pages/SearchPage.qml').read_text()
        expression = re.search(
            r'readonly property bool selectionActionsReady: (.*?)(?=\n    allowed)',
            source, re.DOTALL,
        ).group(1)
        getter = 'Object.defineProperty(this, "selectionActionsReady", {get: function() {return (' + expression + ');}});'
        self.check_js('''
state.backend=state;
state.searchFilter='songs'; state.searchResultType='songs';
state.searchScope='catalog'; state.searchResultScope='catalog';
state.searchBusy=false; state.hasSearched=true; state.errorMessage='';
state.searchResults={count:3};state.searchSnapshot=()=>[{playable:true}];
assert.equal(state.selectionActionsReady,true);
state.searchFilter='all';assert.equal(state.selectionActionsReady,false);
state.searchResultType='all';assert.equal(state.selectionActionsReady,true);
state.searchScope='library';assert.equal(state.selectionActionsReady,false);
state.searchResultScope='library';assert.equal(state.selectionActionsReady,true);
state.searchSnapshot=()=>[{playable:false}];assert.equal(state.selectionActionsReady,false);
state.searchSnapshot=()=>[{playable:true}];state.searchBusy=true;
assert.equal(state.selectionActionsReady,false);
state.searchBusy=false; state.errorMessage='Failed';
assert.equal(state.selectionActionsReady,false);
state.errorMessage=''; state.canRateSongs=false;
assert.equal(state.selectionActionsReady,false);
state.canRateSongs=true; state.searchResults.count=0;
assert.equal(state.selectionActionsReady,false);
''', [getter])

    def test_catalog_selection_requires_complete_song_lists(self):
        source = (ROOT / 'qml/pages/CatalogPage.qml').read_text()
        properties = []
        for name in ('songList', 'selectionActionsReady'):
            expression = re.search(
                rf'readonly property bool {name}: (.*?)(?=\n    (?:readonly|allowed))',
                source, re.DOTALL,
            ).group(1)
            properties.append(f'Object.defineProperty(this, "{name}", {{get: function() {{return ({expression});}}}});')
        self.check_js('''
state.backend=state;
state.loaded=true; state.busy=false; state.errorText='';
state.selection=[{videoId:'abcdefghijk',playable:true}];
for (const category of ['songs','liked','history','upload_songs']) {
    state.category=category;
    assert.equal(state.selectionActionsReady,true);
}
for (const category of ['albums','artists','mixes','upload_albums','upload_artists']) {
    state.category=category;
    assert.equal(state.selectionActionsReady,false);
}
state.category='songs'; state.busy=true;
assert.equal(state.selectionActionsReady,false);
state.busy=false; state.errorText='Incomplete';
assert.equal(state.selectionActionsReady,false);
state.errorText=''; state.canRateSongs=false;
assert.equal(state.selectionActionsReady,false);
state.canRateSongs=true; state.selection=[];
assert.equal(state.selectionActionsReady,false);
''', properties)

    def test_artist_selection_requires_a_complete_song_section(self):
        source = (ROOT / 'qml/pages/ContentPage.qml').read_text()
        properties = []
        for name in ('songList', 'songsReady', 'collectionReady', 'selectionActionsReady'):
            expression = re.search(
                rf'readonly property bool {name}: (.*?)(?=\n    readonly)',
                source, re.DOTALL,
            ).group(1)
            properties.append(f'Object.defineProperty(this, "{name}", {{get: function() {{return ({expression});}}}});')
        self.check_js('''
state.backend=state;
state.kind='artist'; state.loaded=true; state.busy=false; state.errorText='';
state.selection=[{videoId:'abcdefghijk',playable:true}];
for (const section of ['library','songs']) {
    state.section=section;
    assert.equal(state.selectionActionsReady,true);
    assert.equal(state.collectionReady,false);
}
for (const section of ['albums','singles']) {
    state.section=section;
    assert.equal(state.selectionActionsReady,false);
}
state.kind='album';
assert.equal(state.selectionActionsReady,true);
assert.equal(state.collectionReady,true);
state.kind='artist'; state.section='songs';
state.busy=true;
assert.equal(state.selectionActionsReady,false);
state.busy=false; state.errorText='Incomplete';
assert.equal(state.selectionActionsReady,false);
state.errorText=''; state.canRateSongs=false;
assert.equal(state.selectionActionsReady,false);
state.canRateSongs=true; state.selection=[];
assert.equal(state.selectionActionsReady,false);
''', properties)

    def test_select_all_preserves_occurrences_and_skips_unplayable_rows(self):
        for page in ('PlaylistPage', 'ContentPage', 'CatalogPage', 'SearchPage', 'QueuePage'):
            with self.subTest(page=page):
                functions = [qml_function(name, f'qml/pages/{page}.qml') for name in (
                    'selectAllSongs', 'toggleSongSelection', 'selectedSongs')]
                self.check_js("""
state.backend = state;
state.selection = songs;
state.songs = {get count(){return songs.length;},get(index){return songs[index];}};
state.queue = state.songs;
state.searchResults = state.songs;
songs.push({videoId:'same', playable:true, title:'First'},
           {videoId:'blocked', playable:false},
           {videoId:'same', playable:true, title:'Second'},
           {videoId:'last', playable:true, title:'Last'});
state.selectedSongIndices = [2];
state.selectionSaveRequest = 42;
state.selectingSongs = false;
state.selectionActionsReady = false;
state.selectAllSongs();
assert.deepEqual(Array.from(state.selectedSongIndices), [2]);
assert.equal(state.selectionSaveRequest, 42);
state.selectionActionsReady = true;
state.selectAllSongs();
assert.equal(state.selectingSongs, true);
assert.deepEqual(Array.from(state.selectedSongIndices), [0,2,3]);
assert.deepEqual(Array.from(state.selectedSongs(), x=>x.title), ['First','Second','Last']);
assert.equal(state.selectionSaveRequest, -1);
state.selectAllSongs();
assert.deepEqual(Array.from(state.selectedSongIndices), [0,2,3]);
state.toggleSongSelection(2);
assert.deepEqual(Array.from(state.selectedSongs(), x=>x.title), ['First','Last']);
assert.equal(calls.length, 0);
""", functions)

    def test_catalog_sort_reloads_with_new_order_and_clears_selection(self):
        functions = [qml_function(name, 'qml/pages/CatalogPage.qml') for name in
                     ('changeSort', 'reload', 'clearSongSelection', 'cancelSourcePlayback')]
        self.check_js("""
state.backend = state;
state.sortable = true;
state.busy = false;
state.category = 'songs';
state.sortOrder = 'recently_added';
state.sortOptions = ['recently_added','a_to_z','z_to_a'].map(key=>({key}));
state.rows = {clear(){}};
state.list = {positionViewAtBeginning(){}};
state.selection = [{videoId:'same'}];
state.selectedSongIndices = [0];
state.selectingSongs = true;
state.changeSort('bad');
assert.equal(calls.length,0);
state.changeSort('a_to_z');
assert.equal(state.selectingSongs,false);
assert.equal(state.selection.length,0);
assert.equal(state.busy,true);
assert.equal(calls[0][0],'felismusic.controller.load_catalog');
assert.deepEqual(Array.from(calls[0][1]),['songs',1,'a_to_z']);
state.changeSort('z_to_a');
assert.equal(calls.length,1);
state.busy=false;
state.changeSort('z_to_a');
assert.deepEqual(Array.from(calls[1][1]),['songs',2,'z_to_a']);
""", functions)

    def test_liked_sort_is_local_reversible_and_rejects_incomplete_lists(self):
        functions = [qml_function(name, 'qml/pages/CatalogPage.qml') for name in
                     ('changeSort', 'applyLikedSort', 'clearSongSelection', 'cancelSourcePlayback')]
        self.check_js("""
state.category='liked';state.sortable=true;state.busy=false;state.loaded=true;state.errorText='';
state.sortOrder='';state.sortOptions=[{key:''},{key:'a_to_z'},{key:'z_to_a'}];
state.likedDefault=[{videoId:'same',title:'Z'},{videoId:'same',title:'A'},{videoId:'last',title:'M'}];
state.selection=state.likedDefault.slice();state.likedSortOrders={};
state.rows={clear(){rows.length=0},append(x){rows.push(x)}};
state.list={positionViewAtBeginning(){}};
state.changeSort('a_to_z');assert.equal(state.sortOrder,'');
state.likedSortOrders={a_to_z:[1,2,0],z_to_a:[0,2,1]};
state.selectingSongs=true;state.selectedSongIndices=[0];
state.changeSort('a_to_z');
assert.deepEqual(rows.map(x=>x.title),['A','M','Z']);
assert.equal(state.selectingSongs,false);
state.changeSort('z_to_a');assert.deepEqual(rows.map(x=>x.title),['Z','M','A']);
state.changeSort('');assert.deepEqual(rows.map(x=>x.title),['Z','A','M']);
assert.equal(calls.length,0);
state.errorText='incomplete';state.changeSort('a_to_z');assert.equal(state.sortOrder,'');
state.errorText='';state.busy=true;state.changeSort('a_to_z');assert.equal(state.sortOrder,'');
""", functions)

    def test_artist_sort_is_local_per_section_and_restores_source_order(self):
        functions = [qml_function(name, 'qml/pages/ContentPage.qml') for name in
                     ('changeSort', 'applySort', 'clearSongSelection', 'cancelSourcePlayback')]
        self.check_js("""
state.sortReady=true;state.sortSection='songs';state.sectionOrders={};
Object.defineProperty(state,'sortOrder',{get(){return state.sectionOrders[state.sortSection] || 'default'}});
state.sortOptions=[{key:'default'},{key:'a_to_z'},{key:'z_to_a'}];
state.defaultRows=[{videoId:'same',title:'Z'},{videoId:'same',title:'A'}];
state.sortOrders={a_to_z:[1,0],z_to_a:[0,1]};
state.rows={clear(){rows.length=0},append(x){rows.push(x)}};
state.list={positionViewAtBeginning(){}};
state.selectingSongs=true;state.selectedSongIndices=[1];
state.changeSort('a_to_z');assert.deepEqual(rows.map(x=>x.title),['A','Z']);
assert.equal(state.selectingSongs,false);
state.changeSort('newest');assert.equal(state.sortOrder,'a_to_z');
state.sortSection='albums';state.sortOptions.push({key:'newest'},{key:'oldest'});
state.sortOrders.newest=[1,0];state.sortOrders.oldest=[0,1];
assert.equal(state.sortOrder,'default');state.changeSort('newest');
assert.equal(state.sectionOrders.songs,'a_to_z');assert.equal(state.sectionOrders.albums,'newest');
state.sortSection='songs';assert.equal(state.sortOrder,'a_to_z');
state.changeSort('default');assert.deepEqual(rows.map(x=>x.title),['Z','A']);
state.sortReady=false;state.changeSort('z_to_a');assert.equal(state.sortOrder,'default');
assert.equal(calls.length,0);
""", functions)

    def check_song_selection(self, page):
        functions = [qml_function(name, f'qml/pages/{page}.qml') for name in (
            'clearSongSelection', 'toggleSongSelection', 'selectedSongs', 'beginSelectedSongsSave',
            'enqueueSelectedSongs',
        )]
        self.check_js('''
state.backend = state;
state.selection = songs;
state.songs = {get count(){return songs.length;},get(index){return songs[index];}};
state.queue = state.songs;
state.searchResults = state.songs;
state.qsTr = text => ({arg(count){return text.replace('%1', count);}});
state.selectingSongs = true;
state.selectionActionsReady = false;
state.selectedSongIndices = [];
const repeated = 'abcdefghijk';
const last = '12345678901';
songs.push({videoId:repeated, playable:true}, {videoId:'zzzzzzzzzzz', playable:true},
           {videoId:repeated, playable:true}, {videoId:last, playable:true});
state.toggleSongSelection(0);
assert.equal(state.beginSelectedSongsSave(), false);
state.selectionActionsReady = true;
for (const index of [3, 1, 2, 0, 1])
    state.toggleSongSelection(index);
assert.equal(calls.length, 0);
assert.equal(state.beginSelectedSongsSave(), true);
assert.deepEqual(Array.from(state.playlistSave.videoIds), [repeated, repeated, last]);
assert.equal(state.playlistSave.title, 'Selected songs: 3');
assert.equal(state.playlistSave.collection, true);
assert.equal(calls.length, 1);
assert.equal(calls[0][0], 'felismusic.controller.playlist_save_targets');
assert.equal(state.selectionSaveRequest, state._playlistSaveRequest);
state.enqueueSongs = (items, next) => {
    assert.deepEqual(Array.from(items, item => item.videoId), [repeated, repeated, last]);
    calls.push(['enqueue', next]);
    return !next;
};
state.enqueueSelectedSongs(true);
assert.equal(state.selectingSongs, true);
state.enqueueSelectedSongs(false);
assert.deepEqual(calls.slice(1), [['enqueue', true], ['enqueue', false]]);
assert.equal(state.selectingSongs, false);
assert.equal(state.selectedSongIndices.length, 0);
assert.equal(state.selectionSaveRequest, -1);
''', functions)

    def test_catalog_cancellation_is_independent_of_content(self):
        self.check_js('''
const catalog=state.loadCatalog('albums');
const content=state.loadContent('album','MPREalbum','songs');
state.cancelPage('catalog',catalog);
assert.equal(state._contentRequest,content);
assert.equal(state._catalogRequest,catalog+1);
state.cancelPage('catalog',-1);
assert.equal(calls.length,3);
''')

    def test_personal_sections_require_account_but_catalog_details_can_be_anonymous(self):
        self.check_js('''
state.accountName='';
assert.equal(state.loadCatalog('artists'),-1);
assert.equal(calls.length,0);
assert.equal(state.loadContent('artist','UCmain','songs'),1);
state.ready=false;
assert.equal(state.loadContent('album','MPREalbum','songs'),-1);
assert.equal(calls.length,1);
''')

    def test_confirmed_creation_survives_delayed_pages_and_yields_to_server_metadata(self):
        self.check_js('''
state.beginPlaylistCreation();
state.createPlaylist('  Same name  ','PRIVATE');
state.createPlaylist('  Same name  ','PRIVATE');
assert.equal(calls.length,1);
assert.equal(state.beginPlaylistCreation(),false);
state.finishPlaylistCreation({request:1,playlist:{playlistId:'PLnew',title:'Same name'}});
assert.equal(state.playlistLibraryRevision,1);
assert.equal(state.playlistCreation.playlist,null);
const old={playlistId:'PLold',title:'Same name'};
let request=state.loadLibrary();
state.applyLibraryPage({request,playlists:[old],more:false});
assert.deepEqual(rows.map(x=>x.playlistId),['PLnew','PLold']);
request=state.loadLibrary();
state.applyLibraryPage({request,playlists:[old],more:true});
state.applyLibraryPage({request,playlists:[{playlistId:'VLPLnew',title:'Server title'}],more:false});
assert.deepEqual(rows.map(x=>x.title),['Same name','Server title']);
assert.equal(state._pendingCreatedPlaylists.length,0);
request=state.loadLibrary();
state.applyLibraryPage({request,playlists:[old],more:false});
assert.deepEqual(rows.map(x=>x.playlistId),['PLold']);
''')

    def test_sorted_playlist_replacements_keep_pending_and_hide_deleted(self):
        self.check_js("""
state._pendingCreatedPlaylists=[{playlistId:'PLpending',title:'Pending'}];
state._deletedPlaylists=['PLgone'];
let request=state.loadLibrary('a_to_z');
assert.deepEqual(Array.from(calls[0][1]),[request,'a_to_z']);
state.applyLibraryPage({request,replace:true,more:true,playlists:[{playlistId:'PLz',title:'Zulu'}]});
assert.deepEqual(rows.map(x=>x.playlistId),['PLpending','PLz']);
state.applyLibraryPage({request,replace:true,more:false,playlists:[
 {playlistId:'PLa',title:'Alpha'}, {playlistId:'PLgone',title:'Gone'},
 {playlistId:'PLpending',title:'Pending'}, {playlistId:'PLz',title:'Zulu'}]});
assert.deepEqual(rows.map(x=>x.playlistId),['PLa','PLpending','PLz']);
assert.equal(state._pendingCreatedPlaylists.length,0);
state.applyLibraryPage({request:request-1,replace:true,more:false,playlists:[]});
assert.equal(rows.length,3);
request=state.loadLibrary('');
state.applyLibraryPage({request,more:false,playlists:[{playlistId:'PLz'},{playlistId:'PLa'}]});
assert.deepEqual(rows.map(x=>x.playlistId),['PLz','PLa']);
""")

    def test_uncertain_creation_locks_submission_and_refreshes_library(self):
        self.check_js('''
state.beginPlaylistCreation();
state.createPlaylist('Name','PRIVATE');
state.finishPlaylistCreation({request:0,uncertain:true});
assert.equal(state.playlistCreation.pending,true);
state.finishPlaylistCreation({request:1,uncertain:true});
state.createPlaylist('Name','PRIVATE');
assert.equal(calls.length,1);
assert.equal(state.playlistCreation.locked,true);
assert.equal(state.playlistLibraryRevision,1);
assert.equal(rows.length,0);
''')

    def test_playlist_save_keeps_original_song_and_locks_recheck_to_the_same_target(self):
        self.check_js('''
const song={videoId:'abcdefghijk',title:'Original',playable:true};
assert.equal(state.beginPlaylistSave(song),true);
song.videoId='12345678901';
state.finishPlaylistSave({request:1,outcome:'targets',targets:[{playlistId:'PLmine'}]});
state.savePlaylistSongs('PLother',true,false);
state.savePlaylistSongs('PLmine',false,false);
state.savePlaylistSongs('PLmine',false,false);
assert.equal(calls.length,2);
assert.deepEqual(JSON.parse(JSON.stringify(calls[1][1])),['PLmine',['abcdefghijk'],false,2]);
state.finishPlaylistSave({request:2,outcome:'acknowledged',playlistId:'PLmine',minimum:{abcdefghijk:1}});
state.savePlaylistSongs('PLmine',true,false);
state.savePlaylistSongs('PLother',true,true);
state.savePlaylistSongs('PLmine',false,true);
assert.equal(calls.length,3);
assert.deepEqual(JSON.parse(JSON.stringify(calls[2][1])),['PLmine',['abcdefghijk'],false,3,{abcdefghijk:1}]);
''')

    def test_creation_from_song_can_recheck_new_playlist_without_recreating(self):
        self.check_js('''
state.beginPlaylistSave({videoId:'abcdefghijk',title:'Original',playable:true});
state.finishPlaylistSave({request:1,outcome:'targets',targets:[]});
assert.equal(state.beginPlaylistCreation(true),true);
state.createPlaylist('  New  ','PUBLIC');
assert.deepEqual(JSON.parse(JSON.stringify(calls[1][1])),['New','PUBLIC',1,['abcdefghijk']]);
assert.equal(state.beginPlaylistSave({videoId:'12345678901'}),false);
state.finishPlaylistCreation({request:1,playlist:{playlistId:'VLPLnew',title:'New'},verified:false,minimum:{abcdefghijk:1}});
assert.equal(state.playlistSave.outcome,'created_acknowledged');
assert.equal(state.playlistCreation.completed,true);
assert.equal(state.playlistCreation.playlist.playlistId,'VLPLnew');
assert.equal(state.playlistCreation.expectedSongs.abcdefghijk,1);
assert.equal(state.playlistSave.minimum.abcdefghijk,1);
assert.deepEqual(rows.map(row=>row.playlistId),['VLPLnew']);
assert.equal(state.beginPlaylistCreation(true),false);
state.savePlaylistSongs('PLnew',false,true);
assert.deepEqual(JSON.parse(JSON.stringify(calls[2][1])),['PLnew',['abcdefghijk'],false,2,{abcdefghijk:1}]);
''')

    def test_collection_save_captures_playable_occurrences_in_source_order(self):
        self.check_js('''
const a={videoId:'abcdefghijk',playable:true};
const b={videoId:'12345678901',playable:true};
const source=[a,{videoId:'00000000001',playable:false},b,a];
assert.equal(state.beginPlaylistSelection(source,'Album',true),true);
source.reverse();
a.videoId='11111111111';
state.finishPlaylistSave({request:1,outcome:'targets',targets:[{playlistId:'PLmine'}]});
state.savePlaylistSongs('PLmine',true,false);
assert.equal(state.playlistSave.collection,true);
assert.deepEqual(JSON.parse(JSON.stringify(calls[1][1])),
    ['PLmine',['abcdefghijk','12345678901','abcdefghijk'],true,2]);
''')

    def test_playlist_edit_stays_bound_to_loaded_id_and_updates_only_its_library_row(self):
        self.check_js('''
const details={title:'Original',description:'Old',privacy:'PRIVATE'};
state._playlistLibraryId='PLmine';
state.playlistEditor=details;
rows.push({playlistId:'VLPLmine',title:'Original'},{playlistId:'PLother',title:'Original'});
assert.equal(state.beginPlaylistEdit(1),false);
assert.equal(state.beginPlaylistEdit(0),true);
state._playlistLibraryId='PLother';
state.playlistTitle='Original';
state.savePlaylistEdit(' Renamed ','New','PUBLIC');
state.savePlaylistEdit('Again','New','PUBLIC');
assert.equal(calls.length,1);
assert.deepEqual(Array.from(calls[0][1]),['PLmine','Renamed','New','PUBLIC',1]);
state.finishPlaylistEdit({request:1,playlistId:'PLmine',outcome:'saved',details:{title:'Renamed'}});
assert.equal(state.playlistTitle,'Original');
assert.deepEqual(rows.map(row=>row.title),['Renamed','Original']);
assert.equal(state.playlistEdit.locked,true);
''')

    def test_batch_removal_waits_for_countdown_and_rejects_changed_selection(self):
        function = qml_function('confirmRemoval', 'qml/pages/PlaylistPage.qml')
        self.check_js('''
state.backend=state;
state.request=0;
state._playlistLibraryId='PLmine';
state.playlistEditor={};
state.selectedSongIndices=[0,1];
let confirm;
state.removeRemorse={active:false,execute(message, callback){confirm=callback;}};
const items=[{videoId:'abcdefghijk',setVideoId:'first'},{videoId:'abcdefghijk',setVideoId:'second'}];
state.appendPlaylistRows(items.map(item=>({playlistVideoId:item.videoId,setVideoId:item.setVideoId})));
state.confirmRemoval(items,'Removing');
assert.equal(calls.length,0);
state.selectedSongIndices=[0];
confirm();
assert.equal(calls.length,0);
state.selectedSongIndices=[0,1];
state.confirmRemoval(items,'Removing');
confirm();
assert.deepEqual(Array.from(calls[0][1]),['PLmine',items,1]);
''', [function])

    def test_playlist_removal_keeps_duplicates_and_hides_stale_server_rows(self):
        self.check_js('''
const first={playlistVideoId:'abcdefghijk',setVideoId:'first'};
const second={playlistVideoId:'abcdefghijk',setVideoId:'second'};
const last={playlistVideoId:'12345678901',setVideoId:'last'};
const selected=[{videoId:second.playlistVideoId,setVideoId:'second'},{videoId:last.playlistVideoId,setVideoId:'last'}];
state._playlistLibraryId='PLmine';
state.playlistEditor={};
state.queueSourceId='VLPLmine';
state.appendPlaylistRows([first,second,last]);
state.removePlaylistSongs(1,selected);
state.removePlaylistSongs(0,[selected[0],{...selected[1],videoId:'wrong'}]);
state.removePlaylistSongs(0,[selected[0],selected[0]]);
assert.equal(calls.length,0);
state.removePlaylistSongs(0,selected);
assert.deepEqual(Array.from(calls[0][1]),['PLmine',selected,1]);
state.finishPlaylistRemoval({request:0,playlistId:'PLmine',outcome:'removed'});
assert.equal(songs.length,3);
state.finishPlaylistRemoval({request:1,playlistId:'PLmine',outcome:'removed'});
assert.deepEqual(songs,[first]);
assert.equal(state.queueSourceId,'');
songs.length=0;
state.appendPlaylistRows([first,second,last,{...second,setVideoId:'new'}]);
assert.deepEqual(songs.map(song=>song.setVideoId),['first','new']);
''')

    def test_playlist_move_uses_neighbor_id_and_reorders_without_rebuilding_rows(self):
        self.check_js('''
const first={playlistVideoId:'abcdefghijk',setVideoId:'first'};
const second={playlistVideoId:'abcdefghijk',setVideoId:'second'};
state._playlistLibraryId='PLmine';
state.playlistEditor={};
state.queueSourceId='VLPLmine';
state.appendPlaylistRows([first,second]);
state.movePlaylistSong(0,0,-1);
assert.equal(calls.length,0);
state.movePlaylistSong(0,0,1);
assert.deepEqual(JSON.parse(JSON.stringify(calls[0][1])),['PLmine',
    {setVideoId:'first',videoId:'abcdefghijk'},{setVideoId:'second',videoId:'abcdefghijk'},1,[],1]);
state.finishPlaylistMove({request:1,playlistId:'PLmine',outcome:'moved',order:['second','first']});
assert.equal(songs[0],second);
assert.equal(songs[1],first);
assert.equal(state.queueSourceId,'');
assert.equal(state.applyPlaylistOrder(['first','unknown']),false);
assert.equal(songs[0],second);
''')

    def test_playlist_delete_preserves_same_name_and_filters_stale_rows(self):
        self.check_js('''
const own={playlistId:'VLPLmine',title:'Same'};
const other={playlistId:'PLother',title:'Same'};
state._playlistLibraryId='PLmine';
state.playlistEditor={title:'Same'};
state.playlistSave={targets:[own,other]};
rows.push(own,other);
searchRows.push(own,other);
assert.equal(state.beginPlaylistDelete(0),true);
assert.equal(calls.length,0);
state.confirmPlaylistDelete();
state.confirmPlaylistDelete();
assert.deepEqual(Array.from(calls[0][1]),['PLmine','Same',1,false]);
state.finishPlaylistDelete({request:1,playlistId:'PLmine',outcome:'uncertain'});
assert.deepEqual(rows,[own,other]);
state.confirmPlaylistDelete();
assert.deepEqual(Array.from(calls[1][1]),['PLmine','Same',2,true]);
state.finishPlaylistDelete({request:2,playlistId:'PLmine',outcome:'deleted'});
assert.deepEqual(rows,[other]);
assert.deepEqual(searchRows,[other]);
assert.deepEqual(Array.from(state.playlistSave.targets),[other]);
state.applyLibraryPage({request:0,playlists:[own],more:false});
assert.deepEqual(rows,[other]);
''')
