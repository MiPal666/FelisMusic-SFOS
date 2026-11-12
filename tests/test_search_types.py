"""Typed search isolates models and routes collections without touching playback."""
import json
import shutil
import subprocess
import unittest
from test_replay import qml_function


@unittest.skipUnless(shutil.which('node'), 'Node required')
class SearchTypesTests(unittest.TestCase):
    def test_filter_switch_stale_results_and_detail_routes(self):
        functions='\n'.join(qml_function(name) for name in ('search','finishSearch','beginLogin','logout'))
        functions+='\n'+'\n'.join(qml_function(name,'qml/pages/SearchPage.qml') for name in ('openCollection','chooseSearchType','clearSongSelection','selectedSearchFilter'))
        script=r'''
const assert=require('node:assert/strict'),vm=require('node:vm');
function model(){const rows=[];return {rows,clear(){rows.length=0},append(x){rows.push(x)}}}
const calls=[],opened=[];
const state={ready:true,canRateSongs:true,searchResultType:'songs',searchShowsPlaylists:false,
 results:model(),playlistSearchResults:model(),collectionSearchResults:model(),_searchRequest:0,
 isPlaylistDeleted:id=>id==='PLgone',py:{call(method,args){calls.push([method,args])}},
 Qt:{resolvedUrl:x=>x},pageStack:{push(url,properties){opened.push([url,properties])}}};
state.clearQueue=()=>{};state.clearLibrary=()=>{};state.resetSongAccountState=()=>{};
state.backend=state;state.page=state;
Object.defineProperty(state,'searchShowsCollections',{get(){return ['albums','artists'].includes(state.searchResultType)}});
vm.createContext(state);vm.runInContext(CODE,state);
state.search(' album ','albums');
assert.equal(calls[0][1][2],'albums');
const old=state._searchRequest;
state.search('artist','artists');
state.finishSearch({request:old,collections:[{browseId:'MPREold'}]});
assert.equal(state.collectionSearchResults.rows.length,0);assert.equal(state.searchBusy,true);
state.finishSearch({request:state._searchRequest,collections:[{browseId:'UCnew',title:'Artist'}]});
assert.equal(state.searchBusy,false);
state.openCollection(state.collectionSearchResults.rows[0]);
assert.equal(opened[0][0],'ContentPage.qml');assert.equal(opened[0][1].kind,'artist');
assert.equal(opened[0][1].browseId,'UCnew');
state.search('album','albums');
state.finishSearch({request:state._searchRequest,collections:[{browseId:'MPREalbum',title:'Album'}]});
state.openCollection(state.collectionSearchResults.rows[0]);
assert.equal(opened[1][1].kind,'album');assert.equal(opened[1][1].browseId,'MPREalbum');
state.search('song','songs');assert.equal(state.collectionSearchResults.rows.length,0);
state.finishSearch({request:state._searchRequest,songs:[{videoId:'track'}]});
assert.equal(state.results.rows[0].videoId,'track');
state.openCollection({});assert.equal(opened.length,2);
state.search('clip','videos');assert.equal(calls.at(-1)[1][2],'videos');
state.finishSearch({request:state._searchRequest,songs:[{videoId:'clip',kind:'video'}]});
assert.equal(state.results.rows[0].videoId,'clip');assert.equal(state.searchShowsCollections,false);
state.openCollection({});assert.equal(opened.length,2);
state.search('playlist',true);assert.equal(calls.at(-1)[1][2],'playlists');
state.finishSearch({request:state._searchRequest,playlists:[{playlistId:'PLgone'},{playlistId:'PLok'}]});
assert.equal(state.playlistSearchResults.rows.length,1);
let count=calls.length;
state.search('query','bad');assert.equal(calls.length,count);
state.canRateSongs=false;state.search('query','playlists');assert.equal(calls.length,count);
state.search('album','albums');assert.equal(calls.length,count+1);
state.finishSearch({request:state._searchRequest,collections:[{browseId:'MPREalbum'}]});
state.logout();assert.equal(state.collectionSearchResults.rows.length,0);
state.finishSearch({request:state._searchRequest-1,collections:[{browseId:'MPREstale'}]});
assert.equal(state.collectionSearchResults.rows.length,0);
state.collectionSearchResults.append({browseId:'MPREtest'});
state.beginLogin();assert.equal(state.collectionSearchResults.rows.length,0);
state.searchTypeIndex=0;state.selectingSongs=true;
const callsBeforeChoice=calls.length;
state.canRateSongs=true;
for (const [index,key] of ['songs','playlists','albums','artists','videos'].entries()) {
 state.chooseSearchType(key);assert.equal(state.searchTypeIndex,index);
 assert.equal(state.selectedSearchFilter(),key);assert.equal(state.selectingSongs,false);
}
state.canRateSongs=false;state.chooseSearchType('songs');
state.chooseSearchType('playlists');assert.equal(state.searchTypeIndex,0);
state.chooseSearchType('unknown');assert.equal(state.searchTypeIndex,0);
assert.equal(calls.length,callsBeforeChoice);

'''.replace('CODE',json.dumps(functions))
        result=subprocess.run(['node','-e',script],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
