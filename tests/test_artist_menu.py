"""Production artist-list overlay actions and asynchronous ownership on Qt5."""
import importlib.util
import unittest
from pathlib import Path
import test_navigation_panel


@unittest.skipUnless(importlib.util.find_spec('PyQt5'), 'Qt5 bindings required')
class ArtistMenuTests(unittest.TestCase):
    run_qml=test_navigation_panel.NavigationPanelTests.run_qml

    def artist_qml(self,checks):
        self.run_qml('''
 Item {id:owner;property int status:PageStatus.Active;property int orientation:Orientation.Portrait}
 QtObject {
  id:player
  property bool ready:true
  property bool canRateSongs:true
  property bool mixBusy:false
  property int _contentRequest:0
  property int _mixRequest:0
  property var artistSubscriptionTarget:null
  property var calls:[]
  signal contentReady(var result)
  signal contentFailed(var result)
  signal artistSubscriptionFinished(var result,bool failed)
  signal sourcePlaybackStarted(int request)
  function record(key,value){calls=calls.concat([{key:key,value:value}])}
  function loadContent(kind,id,section){_contentRequest++;record("load",{kind:kind,id:id,section:section});return _contentRequest}
  function closeBrowseView(lane,request){record("close",{lane:lane,request:request})}
  function publicLink(target){return target.browseId?"https://example.invalid/"+target.browseId:""}
  function copyPublicLink(link){record("copy",link)}
  function openPublicLink(link){record("browser",link)}
  function shuffleCollection(songs,id,title,origin){record("shuffle",{songs:songs,origin:origin});return true}
  function startArtistShuffle(id,title,order){_mixRequest++;record("libraryShuffle",{id:id,order:order});return true}
  function startCollectionMix(id,title,kind,origin){_mixRequest++;record("mix",{id:id,kind:kind,origin:origin});return true}
  function changeArtistSubscription(id,controls){record("subscription",{id:id,controls:controls})}
 }
 QtObject {id:pageStack;function push(url,args){player.record("page",url.toString())}}
 ArtistCollectionMenu {id:menu;backend:player;owner:owner}
 function panel(){
  for(var i=0;i<menu.children.length;i++)if(menu.children[i].actions!==undefined)return menu.children[i]
  throw Error("No artist panel")
 }
 function ready(request,more,hasSongs){player.contentReady({request:request,title:"Loaded artist",thumbnail:"",radioId:"RDartist",
  artistSubscription:{channelId:"UCchannel",subscribed:true},header:{description:"Description"},hasSongs:hasSongs,
  items:hasSongs?[{title:"One",videoId:"abcdefghijk",playable:true,duration:"3:00"}]:[],more:more})}
 Component.onCompleted: {
 CHECKS
  test.passed=true
 }
'''.replace('CHECKS',checks))

    def test_target_copy_and_stale_requests_and_completion_guards(self):
        self.artist_qml('''
 var first={kind:"artist",browseId:"UCartist",title:"First"}
 menu.show(first);var old=menu.request
 first.title="Changed";check(menu.target.title==="First","plain target copy")
 menu.show({kind:"artist",browseId:"UCsecond",title:"Second"})
 ready(old,false,true);check(menu.songs.length===0,"stale response ignored")
 ready(menu.request,true,true);check(!menu.playbackReady,"partial collection not shuffled")
 ready(menu.request,false,true);check(menu.playbackReady && menu.songs.length===2,"complete pages combined")
 check(player.calls.every(function(c){return c.key!=="page"}),"opening menu does not push detail")
 owner.status=PageStatus.Inactive;check(!menu.opened,"leaving page closes panel")
''')

    def test_public_artist_shuffle_and_mix_preserve_source_and_callback(self):
        self.artist_qml('''
 menu.show({kind:"artist",browseId:"UCartist",title:"Artist"});ready(menu.request,false,true)
 panel().choose("source:shuffle")
 var shuffle=player.calls.filter(function(c){return c.key==="shuffle"})[0].value
 check(shuffle.songs.length===1 && shuffle.origin.browseId==="UCartist" && shuffle.origin.section==="songs","public artist shuffle origin")
 var before=player.calls.filter(function(c){return c.key==="page"}).length
 panel().choose("source:mix")
 var mix=player.calls.filter(function(c){return c.key==="mix"})[0].value
 check(mix.id==="RDartist" && mix.kind==="artist" && mix.origin.browseId==="UCartist","artist radio ID and origin")
 check(player.calls.filter(function(c){return c.key==="page"}).length===before,"wait for asynchronous mix")
 player.sourcePlaybackStarted(player._mixRequest+1)
 check(player.calls.filter(function(c){return c.key==="page"}).length===before,"ignore other operation")
 player.sourcePlaybackStarted(player._mixRequest)
 check(player.calls.filter(function(c){return c.key==="page"}).length===before+1,"matching operation opens queue once")
 player.sourcePlaybackStarted(player._mixRequest)
 check(player.calls.filter(function(c){return c.key==="page"}).length===before+1,"no repeated navigation")
''')

    def test_library_artist_retains_library_identity_and_catalog_shuffle(self):
        self.artist_qml('''
 menu.show({kind:"artist",browseId:"MPLAUCmine",title:"Mine"})
 check(menu.section==="library","library section retained")
 check(player.calls[0].value.section==="library","library content load")
 ready(menu.request,false,true);panel().choose("source:shuffle")
 var call=player.calls.filter(function(c){return c.key==="libraryShuffle"})[0].value
 check(call.id==="MPLAUCmine" && call.order==="default","preserve backend artist shuffle contract")
 owner.status=PageStatus.Inactive
 player.sourcePlaybackStarted(player._mixRequest)
 check(player.calls.every(function(c){return c.key!=="page"}),"no delayed navigation from inactive owner")
''')

    def test_subscription_confirmation_alias_and_failure(self):
        self.artist_qml('''
 menu.show({kind:"artist",browseId:"MPLAUCmine",title:"Mine"});ready(menu.request,false,true)
 panel().choose("library")
 var call=player.calls.filter(function(c){return c.key==="subscription"})[0].value
 check(call.id==="MPLAUCmine" && call.controls.channelId==="UCchannel","subscription uses browse and channel IDs")
 player.artistSubscriptionFinished({browseId:"UCmine",controls:{channelId:"UCchannel",subscribed:false}},false)
 ready(menu.request,false,true)
 check(!menu.controls.subscribed,"late content cannot overwrite verified subscription")
 player.artistSubscriptionFinished({browseId:"UCelse",channelId:"UCchannel"},true)
 check(menu.opened && menu.subscriptionError.length>0 && menu.controls===null,"alias failure visible")
''')

    def test_empty_songs_keep_mix_and_errors_disable_playback(self):
        self.artist_qml('''
 menu.show({kind:"artist",browseId:"UCempty",title:"No songs"});ready(menu.request,false,false)
 check(menu.playbackReady && !menu.shuffleReady,"empty artist is valid without shuffle")
 var mix=panel().actions.filter(function(a){return a.key==="source:mix"})[0]
 check(mix.enabled,"radio independent of song list")
 player.contentFailed({request:menu.request})
 check(!menu.playbackReady && menu.errorText.length>0,"load error disables playback")
 menu.startPlayback("mix");check(player.calls.every(function(c){return c.key!=="mix"}),"no playback after error")
''')

    def test_artist_row_wiring_and_detail_header(self):
        root=Path(__file__).resolve().parents[1]
        source=(root/'qml/pages/CatalogPage.qml').read_text()
        self.assertIn('else if (row.artistRow) artistActions.show(model)',source)
        self.assertIn('(row.albumRow || row.artistRow || !!row.menu)',source)
        self.assertIn('ArtistCollectionMenu { id: artistActions;',source)
        detail=(root/'qml/pages/ContentPage.qml').read_text()
        self.assertIn('["album", "upload_album", "artist"].indexOf(page.kind) < 0',detail)
