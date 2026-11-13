"""Album menu requests, stale results and action payloads on production Qt QML."""
import importlib.util
from pathlib import Path
import unittest
import test_navigation_panel

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(importlib.util.find_spec('PyQt5'), 'Qt5 bindings required')
class AlbumMenuTests(unittest.TestCase):
    run_qml=test_navigation_panel.NavigationPanelTests.run_qml

    def album_qml(self,checks):
        self.run_qml('''
 Item {id:owner;property int status:PageStatus.Active;property int orientation:Orientation.Portrait}
 QtObject {
  id:player
  property bool ready:true
  property bool canRateSongs:true
  property bool mixBusy:false
  property int _contentRequest:0
  property string albumLibraryTarget:""
  property var playlistSave:({pending:false})
  property var calls:[]
  signal contentReady(var result)
  signal contentFailed(var result)
  signal albumLibraryFinished(var result,bool failed)
  function record(key,value){calls=calls.concat([{key:key,value:value}])}
  function loadContent(kind,id,section){_contentRequest++;record("load",{kind:kind,id:id,section:section});return _contentRequest}
  function closeBrowseView(lane,request){record("close",{lane:lane,request:request})}
  function publicLink(target){return target.browseId?"https://example.invalid/"+target.browseId:""}
  function copyPublicLink(link){record("copy",link)}
  function openPublicLink(link){record("browser",link)}
  function beginPlaylistSelection(songs,title,all){record("save",{songs:songs,title:title,all:all});return true}
  function playCollectionAction(action,songs,id,title,mixId,origin){record(action,{songs:songs,id:id,title:title,mixId:mixId,origin:origin});return true}
  function changeAlbumLibrary(id,controls){record("library",{id:id,controls:controls})}
 }
 QtObject {id:pageStack;function push(url,args){player.record("page",url.toString())}}
 AlbumCollectionMenu {id:menu;backend:player;owner:owner}
 function panel(){
  for(var i=0;i<menu.children.length;i++)if(menu.children[i].actions!==undefined)return menu.children[i]
  throw Error("No collection panel")
 }
 function ready(request){player.contentReady({request:request,title:"Loaded album",thumbnail:"",audioPlaylistId:"OLAKmix",
  albumLibrary:{playlistId:"OLAKmix",inLibrary:true},header:{creator:"Artist",year:"2026",total:2},
  items:[{title:"One",videoId:"abcdefghijk",playable:true,duration:"3:00"},
         {title:"Unavailable",playable:false,duration:"2:00"}],more:false})}
 Component.onCompleted: {
 CHECKS
  test.passed=true
 }
'''.replace('CHECKS',checks))

    def test_album_list_pulldown_order_and_equal_spacing(self):
        self.run_qml('''
 BrowseMenu {id:menu;backend:bridge;refreshBeforeSort:true;uniformSpacing:true;showRefresh:true;showSort:true}
 Component.onCompleted:{
  var labels=[]
  for(var i=0;i<menu.children.length;i++) {
   var item=menu.children[i]
   if(item.text!==undefined && item.visible)labels.push(item.text)
  }
  check(labels.join("|")==="Outputs|Refresh|Sort by…|Go to…","album pull-down order")
  for(var n=0;n<menu.actionLayout.length;n++)
   check(menu.gapBefore(n)===(menu.actionLayout[n].shown && n>0?Theme.paddingLarge:0),"equal album menu gaps")
  // Open-album layout: no Sort; selection actions must keep the same gaps.
  menu.showSort=false;menu.showSelectSongs=true;menu.showSelectAllSongs=true
  for(var mode=0;mode<2;mode++) {
   if(mode===1) {
    menu.showSelectSongs=false;menu.showSelectionQueueActions=true;menu.showSelectionSave=true
   }
   var previous=false
   for(var j=0;j<menu.actionLayout.length;j++) {
    var shown=menu.actionLayout[j].shown
    check(menu.gapBefore(j)===(shown && previous ? Theme.paddingLarge : 0),"detail album gaps, selection "+mode)
    if(shown)previous=true
   }
  }
  passed=true
 }
''')

    def test_menu_copies_target_loads_once_and_ignores_old_results(self):
        self.album_qml('''
 var first={kind:"album",browseId:"MPREone",title:"One",thumbnail:""}
 menu.show(first);var oldRequest=menu.request
 first.title="Changed outside";check(menu.target.title==="One","target copied")
 check(menu.opened && !menu.collectionReady,"panel opens while loading")
 check(player.calls.filter(function(c){return c.key==="load"}).length===1,"one request per opening")
 check(player.calls.every(function(c){return c.key!=="page"}),"no detail page needed")
 menu.show({kind:"album",browseId:"MPREtwo",title:"Two"})
 ready(oldRequest);check(menu.songs.length===0,"old album response ignored")
 ready(menu.request);check(menu.collectionReady && menu.songs.length===2,"new album ready")
 check(menu.target.title==="Loaded album" && menu.audioPlaylistId==="OLAKmix","server metadata retained")
 check(panel().actions.filter(function(a){return a.key==="mix"})[0].text==="Start album mix","specific album label")
 owner.status=PageStatus.Inactive;check(!menu.opened,"navigation closes overlay")
''')

    def test_collection_actions_keep_song_occurrences_origin_and_library_controls(self):
        self.album_qml('''
 menu.show({kind:"album",browseId:"MPREone",title:"One"});ready(menu.request)
 panel().choose("next")
 var next=player.calls.filter(function(c){return c.key==="next"})[0].value
 check(next.songs.length===2 && next.songs[1].playable===false,"backend retains unavailable occurrence for filtering")
 check(next.origin.kind==="album" && next.origin.browseId==="MPREone" && next.origin.section==="songs","source return context")
 check(next.mixId==="OLAKmix" && next.id==="","album queue arguments")
 panel().choose("save")
 check(player.calls.filter(function(c){return c.key==="save"})[0].value.all,"whole album save")
 panel().choose("library")
 check(player.calls.filter(function(c){return c.key==="library"})[0].value.id==="MPREone","library action retains album ID")
 player.albumLibraryFinished({browseId:"MPREone",controls:{playlistId:"OLAKmix",inLibrary:false}},false)
 ready(menu.request)
 check(!menu.controls.inLibrary,"late initial metadata does not overwrite confirmed controls")
 player.albumLibraryFinished({browseId:"MPREone"},true)
 check(menu.opened && menu.libraryError.length>0,"failed library verification is visible")
 check(menu.collectionReady,"library failure does not prevent playback of loaded album")
''')

    def test_failure_and_upload_album_permissions(self):
        self.album_qml('''
 menu.show({kind:"album",browseId:"MPREone",title:"One"})
 player.contentFailed({request:menu.request})
 check(!menu.loading && !menu.collectionReady && menu.errorText.length>0,"read failure disables collection actions")
 panel().choose("next");check(player.calls.every(function(c){return c.key!=="next"}),"disabled action does nothing")
 menu.show({kind:"upload_album",browseId:"FEmusic_library_privately_owned_release_detail1",title:"Upload"})
 ready(menu.request)
 check(!panel().actions.some(function(a){return a.key==="library"}),"upload album has no catalog bookmark")
 check(menu.collectionReady,"uploaded album supports existing collection actions")
''')

    def test_album_row_buttons_and_header_are_wired_without_live_row_bindings(self):
        catalog=(ROOT/'qml/pages/CatalogPage.qml').read_text()
        self.assertIn('if (row.albumRow) albumActions.show(model)',catalog)
        self.assertIn('anchors.right: parent.right',catalog)
        self.assertIn('if (row.albumRow) albumActions.show(model)',catalog)
        detail=(ROOT/'qml/pages/ContentPage.qml').read_text()
        self.assertIn('["album", "upload_album", "artist"].indexOf(page.kind) < 0',detail)
