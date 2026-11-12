"""Exercise production search JS: scopes, stale results, routing and audio queues."""
import json
import shutil
import subprocess
import unittest
from test_replay import qml_function, ROOT


@unittest.skipUnless(shutil.which('node'), 'Node required')
class SearchTypesTests(unittest.TestCase):
    def test_scopes_results_actions_and_detail_routes(self):
        functions = '\n'.join(qml_function(name) for name in ('search', 'finishSearch', 'searchSnapshot', 'beginLogin', 'logout'))
        functions += '\n' + '\n'.join(qml_function(name, 'qml/pages/SearchPage.qml') for name in (
            'chooseSearchType', 'chooseSearchScope', 'clearSongSelection', 'selectedSearchFilter', 'playResult'))
        functions += '\n' + qml_function('openResult', 'qml/harbour-felismusic.qml')
        options = (ROOT / 'qml/SearchOptions.js').read_text().replace('.pragma library', '')
        script = r'''
const assert=require('node:assert/strict'),vm=require('node:vm');
function model(){const rows=[];return {rows,get count(){return rows.length},get(i){return rows[i]},clear(){rows.length=0},append(x){rows.push(x)}}}
const calls=[],opened=[],queues=[];
const options={qsTranslate:(c,s)=>s};vm.createContext(options);vm.runInContext(OPTIONS,options);
const state={sourceSong:song=>song,originContext:()=>({}),ready:true,canRateSongs:true,searchResultType:'all',searchResultScope:'catalog',searchScope:'catalog',searchFilter:'all',
 results:model(),playlistSearchResults:model(),collectionSearchResults:model(),allSearchResults:model(),_searchRequest:0,
 SearchOptions:options,qsTr:s=>s,Qt:{resolvedUrl:x=>x},
 isPlaylistDeleted:id=>id==='PLgone',py:{call(method,args){calls.push([method,args])}},
 pageStack:{push(url,properties){opened.push([url,properties])}},
 startQueue(items,index){queues.push([Array.from(items),index]);return true}};
state.searchResults=state.allSearchResults;
state.clearQueue=()=>{};state.clearLibrary=()=>{};state.resetSongAccountState=()=>{};
state.backend=state;state.page=state;state.bridge=state;
vm.createContext(state);vm.runInContext(CODE,state);
state.search('mixed','all','catalog');const old=state._searchRequest;
state.search('mine','albums','library');
assert.deepEqual(Array.from(calls.at(-1)[1]),['mine',old+1,'albums','library']);
state.finishSearch({request:old,items:[{title:'stale'}]});assert.equal(state.searchBusy,true);
assert.equal(state.searchResults.count,0);
state.finishSearch({request:state._searchRequest,items:[{kind:'playlist',playlistId:'PLgone'},{kind:'album',browseId:'MPREalbum',title:'Album'}]});
assert.equal(state.searchBusy,false);assert.equal(state.searchResults.count,1);
for(const kind of ['album','artist','upload_album','upload_artist','profile','podcast','playlist']){
 const item={kind,browseId:'browse',playlistId:'list',title:'Title'};
 assert.equal(state.openResult(item),true);
 assert.equal(opened.at(-1)[1].kind,kind==='playlist'?undefined:kind);
 if(kind==='podcast')assert.equal(opened.at(-1)[1].browseId,'list');
}
let count=opened.length;
assert.equal(state.openResult({kind:'wrong'}),false);assert.equal(opened.length,count);
state.search('audio','all','catalog');
state.finishSearch({request:state._searchRequest,items:[
 {kind:'album',title:'Album',playable:false},
 {kind:'song',videoId:'same',playable:true},
 {kind:'video',videoId:'same',playable:true},
 {kind:'episode',videoId:'episode',playable:true}]});
state.playResult(2);assert.equal(queues.length,1);assert.equal(queues[0][1],1);
assert.deepEqual(queues[0][0].map(x=>x.kind),['song','video','episode']);
state.playResult(0);assert.equal(queues.length,1);
state.search('upload','videos','uploads');assert.equal(calls.at(-1)[1][2],'all');
state.search('library','playlists','library');assert.equal(calls.at(-1)[1][2],'all');
count=calls.length;state.search('bad','unknown','catalog');assert.equal(calls.length,count);
state.canRateSongs=false;
state.search('private','all','library');state.search('private','all','uploads');assert.equal(calls.length,count);
state.search('public','profiles','catalog');assert.equal(calls.length,count+1);
state.canRateSongs=true;
state.searchScope='catalog';state.chooseSearchType('episodes');assert.equal(state.searchFilter,'episodes');
state.chooseSearchScope('library');assert.equal(state.searchFilter,'all');
state.chooseSearchType('albums');assert.equal(state.searchFilter,'albums');
state.chooseSearchScope('uploads');assert.equal(state.selectedSearchFilter(),'all');
state.chooseSearchType('songs');assert.equal(state.searchFilter,'all');
state.canRateSongs=false;state.chooseSearchScope('library');assert.equal(state.searchScope,'uploads');
state.searchResults.append({kind:'album'});state.logout();assert.equal(state.searchResults.count,0);
state.finishSearch({request:state._searchRequest-1,items:[{kind:'album'}]});assert.equal(state.searchResults.count,0);
state.searchResults.append({kind:'profile'});state.beginLogin();assert.equal(state.searchResults.count,0);
'''.replace('OPTIONS', json.dumps(options)).replace('CODE', json.dumps(functions))
        result = subprocess.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_upload_episode_guards_and_queue_type_snapshots(self):
        functions = '\n'.join(qml_function(name) for name in ('beginPlaylistSelection', 'startMix', 'loadSongLibrary'))
        queue = (ROOT / 'qml/Queue.js').read_text().replace('.pragma library', '')
        script = r'''const assert=require('node:assert/strict'),vm=require('node:vm');
const state={};vm.createContext(state);vm.runInContext(CODE,state);vm.runInContext(QUEUE,state);
for (const kind of ['upload_song','episode']) {
 const song={kind,videoId:'abcdefghijk',playable:true,albumId:'Private',artistLinksJson:'[]'};
 assert.equal(state.startMix(song),false);
 assert.equal(state.loadSongLibrary(song),undefined);
 const copy=state.snapshot([song]);assert.equal(copy[0].kind,kind);assert.equal(copy[0].albumId,'Private');
}
assert.equal(state.beginPlaylistSelection([{kind:'episode',playable:true}],'Episode',false),false);
'''.replace('CODE',json.dumps(functions)).replace('QUEUE',json.dumps(queue))
        result=subprocess.run(['node','-e',script],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
