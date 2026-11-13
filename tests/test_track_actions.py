"""Production track menu bindings/signals; native Silica gestures need Jolla QA."""
import importlib.util
import unittest
import test_navigation_panel


@unittest.skipUnless(importlib.util.find_spec('PyQt5'), 'Qt5 bindings required')
class TrackActionsTests(unittest.TestCase):
    run_qml = test_navigation_panel.NavigationPanelTests.run_qml

    def track_qml(self, checks):
        self.run_qml('''
 QtObject {
  id: player
  property bool ready:true
  property bool canRateSongs:true
  property bool mixBusy:false
  property var playlistSave:({pending:false})
  property var calls:[]
  function record(name,value) {calls=calls.concat([{name:name,value:value}])}
  function publicLink(song) {return song.link || ""}
  function sourceTarget(song) {return song.source || null}
  function canMoveQueueItem(i,d) {return i+d>=0 && i+d<5}
  function canRemoveQueueItem(i) {return i>=0 && i<5}
  function openResultRequested(target) {record("open",target)}
  function enqueueSong(song,next) {record("enqueue",next)}
  function moveQueueItem(i,d) {record("move",{index:i,direction:d})}
  function returnToSource(target) {record("source",target)}
  function copyPublicLink(link) {record("copy",link)}
  function openPublicLink(link) {record("browser",link)}
  function trackInformation(song,index) {record("info",index);return {title:song.title}}
  function startMix(song) {record("mix",song.title);return true}
  function beginPlaylistSave(song) {record("save",song.title);return true}
 }
 QtObject {id:pageStack;function push(url,args){player.record("page",url.toString())}}
 TrackActions {
  id:menu
  backend:player
  sourceIndex:2
  song:({title:"Song",kind:"song",playable:true,albumId:"MPREabc",album:"Album",
   artistLinksJson:'[{"id":"UCone","name":"One"},{"id":"UCtwo","name":"Two"}]',
   link:"https://example.invalid/song",source:{title:"Source"}})
  onPlaylistRemovalRequested:player.record("removePlaylist",true)
  onPlaylistMoveRequested:player.record("movePlaylist",direction)
  onQueueRemovalRequested:player.record("removeQueue",index)
 }
 function rows() {
  var result=[]
  for(var i=0;i<menu.children.length;i++) {
   var child=menu.children[i]
   if(child.text!==undefined && child.visible) result.push(child)
  }
  return result
 }
 function find(label) {
  var items=rows()
  for(var i=0;i<items.length;i++) if(items[i].text.indexOf(label)===0)return items[i]
  throw Error("Missing menu action: "+label)
 }
 Component.onCompleted: {
  menu.active=true
 CHECKS
  test.passed=true
 }
'''.replace('CHECKS', checks))

    def test_order_uniform_spacing_and_conditional_states(self):
        self.track_qml('''
 var expected=["Information","Open album","Choose artist… ▾","Start mix",
  "Remove from playlist","Add to playlist…","Move up in playlist","Move down in playlist",
  "Play next","Add to end of queue","Move up in queue","Move down in queue",
  "Remove from queue","Go to source","Copy link","Open link in browser"]
 menu.canMoveInPlaylist=true;menu.canRemoveFromPlaylist=true;menu.fromQueue=true
 check(JSON.stringify(rows().map(function(r){return r.text}))===JSON.stringify(expected),"complete menu order")
 var states=[{queue:false,playlist:false,kind:"song",album:"MPREabc",artists:'[]'},
  {queue:true,playlist:false,kind:"episode",album:"",artists:'[]'},
  {queue:false,playlist:true,kind:"upload_song",album:"FEmusic_library_privately_owned_release_detail123",artists:'[]'}]
 for(var n=0;n<states.length;n++) {
  var state=states[n]
  menu.fromQueue=state.queue;menu.canMoveInPlaylist=state.playlist;menu.canRemoveFromPlaylist=state.playlist
  menu.song={kind:state.kind,albumId:state.album,artistLinksJson:state.artists,playable:true}
  var items=rows()
  for(var i=0;i<items.length;i++) check(items[i].height===Theme.itemSizeSmall,"uniform row height, state "+n)
  check(items[0].text==="Information","information always first")
  if(state.kind!=="song") check(!items.some(function(r){return r.text==="Start mix"}),"no mix for episode/upload")
 }
 menu.fromQueue=true;menu.sourceIndex=0
 check(!find("Move up in queue").enabled,"queue boundary preserved")
 menu.canRemoveFromPlaylist=true;menu.playlistRemovalEnabled=false
 check(!find("Remove from playlist").enabled,"removal guard preserved")
 player.playlistSave={pending:true}
 menu.song={kind:"song",playable:true}
 check(!find("Add to playlist").enabled,"pending save guard")
''')

    def test_multi_artist_expands_without_navigation_and_routes_uploads(self):
        self.track_qml('''
 find("Choose artist").clicked()
 check(menu.active && menu.artistsExpanded,"artist expansion retains menu")
 check(player.calls.length===0,"no page opened on expansion")
 check(find("↳ One").height===Theme.itemSizeSmall,"artist row height")
 find("Choose artist").clicked()
 check(menu.active && !menu.artistsExpanded,"collapse retains menu")
 find("Choose artist").clicked()
 find("↳ Two").clicked()
 check(!menu.active && !menu.artistsExpanded,"choosing artist closes menu")
 check(player.calls[0].value.browseId==="UCtwo","chosen artist ID")
 menu.song={kind:"upload_song",artistLinksJson:'[{"id":"FEmusic_library_privately_owned_artist123","name":"Upload"}]'}
 menu.active=true
 find("Open artist").clicked()
 check(player.calls[1].value.kind==="upload_artist","uploaded artist route")
 check(!menu.active,"single artist closes menu")
 menu.active=true;menu.song={kind:"song",artistLinksJson:'broken'}
 check(menu.navigationArtists.length===0,"invalid JSON has no choices")
''')

    def test_actions_keep_arguments_signals_and_close_menu(self):
        self.track_qml('''
 menu.fromQueue=true;menu.canRemoveFromPlaylist=true;menu.playlistRemovalEnabled=true
 menu.canMoveInPlaylist=true;menu.playlistMoveUpEnabled=true;menu.playlistMoveDownEnabled=true
 var labels=["Information","Open album","Start mix","Remove from playlist","Add to playlist",
  "Move up in playlist","Move down in playlist","Play next","Add to end of queue",
  "Move up in queue","Move down in queue","Remove from queue","Go to source","Copy link","Open link in browser"]
 for(var i=0;i<labels.length;i++) {
  menu.active=true;find(labels[i]).clicked()
  check(!menu.active,"action closes menu: "+labels[i])
 }
 var enqueues=player.calls.filter(function(c){return c.name==="enqueue"})
 check(enqueues.length===2 && enqueues[0].value===true && enqueues[1].value===false,"next/end ordering")
 var moves=player.calls.filter(function(c){return c.name==="move"})
 check(moves[0].value.index===2 && moves[0].value.direction===-1 && moves[1].value.direction===1,"queue moves")
 check(player.calls.some(function(c){return c.name==="removeQueue" && c.value===2}),"removal occurrence index")
 check(player.calls.filter(function(c){return c.name==="movePlaylist"}).map(function(c){return c.value}).join() === "-1,1","playlist move signals")
 check(player.calls.some(function(c){return c.name==="removePlaylist"}),"playlist remorse signal")
 check(player.calls.some(function(c){return c.name==="source" && c.value.title==="Source"}),"source target")
 check(player.calls.some(function(c){return c.name==="page" && c.value.indexOf("ArtistChoicePage")>=0})===false,"no artist selector page")
''')
