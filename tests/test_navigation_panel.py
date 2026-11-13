"""Exercise production menu spacing and overlay bindings on real Qt5.

Only Silica controls are replaced by small QtQuick wrappers on the build host.
The real phone remains the authority for native gestures and rendering.
"""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_replay import ROOT


@unittest.skipUnless(importlib.util.find_spec('PyQt5'), 'Qt5 bindings required')
class NavigationPanelTests(unittest.TestCase):
    def run_qml(self, body, event_script="", translate=False):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);module=root/'Sailfish/Silica';module.mkdir(parents=True)
            components={
                'PullDownMenu':'Item {}',
                'MenuItem':'Item { implicitHeight:60; property string text; signal clicked() }',
                'Label':'Text {}',
                'Button':'MouseArea { property string text; implicitHeight:60; height:implicitHeight; width:120 }',
                'BackgroundItem':'MouseArea { property bool down:pressed; property bool highlighted:down }',
                'SilicaGridView':'GridView {}',
                'SilicaListView':'ListView {}',
                'PageHeader':'Item {property string title;property string description;height:100}',
                'BusyIndicator':'Item {property bool running;property int size;width:32;height:32}',
                'BusyIndicatorSize':'QtObject {enum Values { Small=1 }}',
                'PageStatus':'QtObject {enum Values { Active=1, Inactive=2, Deactivating=3 }}',
                'DelayedAction':'Item {property var owner;property bool active:false;function run(message,callback){callback()} function cancel(){active=false}}',
                'ValueButton':'MouseArea { property string label;property string value;implicitHeight:64;height:implicitHeight }',
                'ContextMenu':'''Item { property bool active:false; property bool closeOnActivation:true; height:active?120:0
function open(host) {parent=host;active=true}
function close() {active=false;parent=null} }''',
                'VerticalScrollDecorator':'Item {}',
                'Theme':'''QtObject { property real paddingMedium:12; property real paddingLarge:24; property real paddingSmall:8; property real itemSizeSmall:64
property real horizontalPageMargin:24; property real itemSizeMedium:100
property real fontSizeSmall:24; property real fontSizeLarge:32; property real iconSizeSmall:24
property real opacityLow:0.3; property real fontSizeExtraSmall:20; property color secondaryColor:"gray";property color primaryColor:"white"; property color highlightColor:"cyan"
property color highlightDimmerColor:"#123456" }''',
                'Screen':'QtObject { property bool hasCutouts:true; property rect topCutout:Qt.rect(0,0,120,80) }',
                'Orientation':'QtObject { enum Values { Portrait=1, Landscape=2, PortraitInverted=4, LandscapeInverted=8 } }',
            }
            qmldir='module Sailfish.Silica\n'
            for name,source in components.items():
                singleton=name in ('Theme','Screen','Orientation','BusyIndicatorSize','PageStatus')
                qmldir+=('singleton ' if singleton else '')+name+' 1.0 '+name+'.qml\n'
                (module/(name+'.qml')).write_text(('pragma Singleton\n' if singleton else '')+'import QtQuick 2.6\n'+source+'\n')
            (module/'qmldir').write_text(qmldir)
            for name in ('BrowseMenu.qml','NavigationPanel.qml','Navigation.js','StableListHeader.qml','CollectionActionPanel.qml','MoreButton.qml','InlineChoice.qml','PlaylistCollectionMenu.qml','Summary.js','TrackActions.qml','CollectionLabels.js','AlbumCollectionMenu.qml','ArtistCollectionMenu.qml','ListCount.qml','ListCounts.js','CollectionSummary.qml'):
                shutil.copy(ROOT/'qml'/name,root/name)
            shutil.copytree(ROOT/'qml/images',root/'images')
            translation_args=[]
            if translate:
                compiled=root/'cs.qm'
                subprocess.run(['lrelease6',str(ROOT/'translations/harbour-felismusic-cs.ts'),'-qm',str(compiled)],check=True,capture_output=True)
                translation_args=[str(compiled)]
            (root/'Harness.qml').write_text('''import QtQuick 2.6
import Sailfish.Silica 1.0
Item {
 id: test
 width:480; height:800
 property bool passed:false
 QtObject {
  id: bridge
  property bool ready:true
  property bool accountBusy:false
  property string accountName:"Test"
  property var queue:({count:5})
  property string selected:""
  function navigateRequested(destination) { selected=destination }
 }
 function check(ok,message) { if (!ok) throw Error(message) }
 function menuItems(menu) {
  var result=[]
  for(var i=0;i<menu.children.length;i++)
   if(menu.children[i].actionGroup!==undefined)result.push(menu.children[i])
  return result
 }
 BODY
}
'''.replace('BODY',body))
            script='''import sys
from PyQt5.QtQuick import QQuickItem,QQuickWindow
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlComponent,QQmlEngine
from PyQt5.QtCore import QUrl
app=QGuiApplication([]);engine=QQmlEngine();engine.addImportPath(sys.argv[1]);warnings=[]
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
from PyQt5.QtCore import QTranslator
translator=QTranslator()
if len(sys.argv)>2:
 assert translator.load(sys.argv[2])
 app.installTranslator(translator)
c=QQmlComponent(engine,QUrl.fromLocalFile(sys.argv[1]+'/Harness.qml'));obj=c.create()
assert obj is not None,[e.toString() for e in c.errors()]
from PyQt5.QtQuick import QQuickWindow
window=QQuickWindow();window.resize(480,800);obj.setParentItem(window.contentItem());window.show()
EVENT_SCRIPT
from PyQt5.QtCore import QElapsedTimer
clock=QElapsedTimer();clock.start()
while not obj.property('passed') and clock.elapsed()<1500:
 app.processEvents()
assert obj.property('passed'),warnings
assert not warnings,warnings
'''.replace('EVENT_SCRIPT', event_script)
            result=subprocess.run([sys.executable,'-B','-c',script,str(root)]+translation_args,env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software'),text=True,capture_output=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stderr)

    def test_outputs_page_hides_self_navigation_and_has_no_leading_gap(self):
        self.run_qml('''
 BrowseMenu {
  id:menu; backend:bridge; currentDestination:"outputs"
  showRefresh:true; uniformSpacing:true
 }
 Component.onCompleted: {
  var visible=menuItems(menu).filter(function(item){return item.visible})
  check(visible.length===2,"only refresh and navigation")
  check(visible[0].text==="Refresh" && visible[1].text==="Go to…","output menu order")
  check(menu.gapBefore(3)===0,"refresh has no leading gap")
  check(menu.gapBefore(menu.actionLayout.length-1)===Theme.paddingLarge,"uniform navigation gap")
  menu.currentDestination="songs"
  check(menuItems(menu)[0].visible,"outputs action remains on other pages")
  passed=true
 }
''')

    def test_spacing_reacts_to_visible_groups_without_empty_or_duplicate_gaps(self):
        self.run_qml('''
 BrowseMenu { id: menu; backend:bridge }
 Component.onCompleted: {
  var states=[{}, {showClearQueue:true,showSelectSongs:true,showSelectAllSongs:true},
   {showSort:true,showRefresh:true,libraryActionText:"Library",showDeletePlaylist:true},
   {showSourcePlayback:true,showSourceMix:true,showCollectionActions:true,collectionMixId:"mix",showSaveCollection:true},
   {showSelectionQueueActions:true,showSelectionSave:true,showSelectionRemove:true,showSelectAllSongs:true},
   {collectionInformation:{title:"Info"},publicLink:"https://example.invalid/"}]
  for (var n=0;n<states.length;n++) {
   menu.showClearQueue=false;menu.showSort=false;menu.showRefresh=false;menu.libraryActionText=""
   menu.showDeletePlaylist=false;menu.showSourcePlayback=false;menu.showSourceMix=false
   menu.showCollectionActions=false;menu.showSaveCollection=false;menu.showSelectSongs=false
   menu.showSelectAllSongs=false;menu.showSelectionQueueActions=false;menu.showSelectionSave=false
   menu.showSelectionRemove=false;menu.collectionInformation=null;menu.publicLink=""
   Object.keys(states[n]).forEach(function(key) {menu[key]=states[n][key]})
   var previous=null
   for(var i=0;i<menuItems(menu).length;i++) {
    var item=menuItems(menu)[i]
    check(item.text!=="Account","Account removed from shared menu")
    var expected=!item.visible||!previous ? 0
      : previous.actionGroup===item.actionGroup ? Theme.paddingMedium:Theme.paddingLarge
    check(menu.gapBefore(i)===expected,"gap follows visible groups in state "+n+" item "+i)
    if(item.visible) previous=item
   }
  }
  passed=true
 }
''')

    def test_overlay_choice_preserves_unavailable_targets_and_closes_on_valid_choice(self):
        self.run_qml('''
 NavigationPanel { id: panel; backend:bridge }
 Component.onCompleted: {
  panel.show("queue")
  check(panel.opened && panel.currentDestination==="queue","current page marked")
  check(panel.destinations.length===13,"all destinations")
  check(panel.destinations[12].destination==="library","library present")
  bridge.accountName=""
  panel.choose("profiles");check(panel.opened && !bridge.selected.length,"unavailable target rejected")
  panel.choose("queue");check(!panel.opened && bridge.selected==="queue","choice routes without navigation page")
  panel.orientation=Orientation.Landscape;test.width=800;test.height=480
  panel.show("search");check(panel.opened,"landscape can open")
  panel.close();check(!panel.opened,"dismissal")
  passed=true
 }
''')

    def test_liked_menu_order_signals_and_selection_mode(self):
        self.run_qml('''
 BrowseMenu {
  id: menu; backend:bridge; likedMusicLayout:true
  showRefresh:true; showSort:true; showSelectSongs:true; showSelectAllSongs:true
  showSourcePlayback:true; showSourceMix:true
  property string invoked:""
  onSourcePlaybackRequested: invoked=action
 }
 Component.onCompleted: {
  var expected=["Outputs","Refresh","Select all songs","Select songs","Sort by…","Start mix","Shuffle songs","Go to…"]
  var visible=menuItems(menu).filter(function(item) {return item.visible})
  check(JSON.stringify(visible.map(function(item){return item.text}))===JSON.stringify(expected),"liked order")
  visible[5].clicked();check(menu.invoked==="mix","mix signal")
  visible[6].clicked();check(menu.invoked==="shuffle","shuffle signal")
  menu.showSelectSongs=false;menu.showSourcePlayback=false;menu.showSort=false
  menu.showSelectionQueueActions=true;menu.showSelectionSave=true
  var previous=null
  for(var i=0;i<menuItems(menu).length;i++) {
   var item=menuItems(menu)[i]
   var gap=!item.visible||!previous ? 0 : previous.actionGroup===item.actionGroup ? Theme.paddingMedium:Theme.paddingLarge
   check(menu.gapBefore(i)===gap,"selection gap "+i)
   if(item.visible)previous=item
  }
  passed=true
 }
''')

    def test_header_growth_and_shrink_keep_title_visible_without_resetting_scrolled_rows(self):
        self.run_qml('''
 ListView {
  id: list; width:480; height:500; model:100
  property real noticeHeight:0
  header: StableListHeader {
   view:list; width:list.width
   Item {width:480;height:100}
   Item {width:480;height:list.noticeHeight}
  }
  delegate: Item {width:480;height:80}
 }
 Timer {
  interval:20;running:true;repeat:true
  property int phase:0
  property real scrolled:0
  onTriggered: {
   if(phase===0) {list.positionViewAtBeginning();list.noticeHeight=120}
   if(phase===1) {
    check(Math.abs(list.contentY-(list.headerItem.y))<1,"growth keeps title visible: "+list.contentY+" origin "+list.originY+" height "+list.headerItem.height)
    list.noticeHeight=0
   }
   if(phase===2) {
    check(Math.abs(list.contentY-(list.headerItem.y))<1,"shrink keeps title visible")
    list.contentY=1000;scrolled=list.contentY;list.noticeHeight=150
   }
   if(phase===3) {
    check(Math.abs(list.contentY-scrolled)<1,"growth preserves scrolled rows")
    list.noticeHeight=0
   }
   if(phase===4) {
    check(Math.abs(list.contentY-scrolled)<1,"shrink preserves scrolled rows")
    stop();passed=true
   }
   phase++
  }
 }
''')

    def test_collection_panel_routes_enabled_actions_and_bounds_long_menu_in_all_orientations(self):
        self.run_qml('''
 CollectionActionPanel {
  id: panel; backend:bridge; title:"Playlist"
  showCollectionActions:true; collectionMixId:"mix"; collectionReady:true
  showSaveCollection:true; saveCollectionEnabled:true
  publicLink:"https://example.invalid/";collectionInformation:({title:"Info"})
  libraryActionText:"Edit playlist";libraryActionEnabled:true
  showDeletePlaylist:true;deletePlaylistEnabled:false
  property string invoked:""
  onCollectionAction: invoked=action
  onDeletePlaylistRequested: invoked="delete"
 }
 Component.onCompleted: {
  panel.show()
  check(panel.actions.map(function(a){return a.key}).join(",")==="mix,shuffle,next,end,save,info,copy,open,library,delete","whole collection actions")
  panel.choose("delete");check(panel.opened && panel.invoked==="","disabled delete cannot run")
  panel.choose("next");check(!panel.opened && panel.invoked==="next","queue action closes and dispatches")
  panel.collectionReady=false
  panel.show();panel.choose("mix");check(panel.opened,"disabled mix cannot run")
  panel.showCollectionActions=false;panel.showSourcePlayback=true;panel.showSourceMix=true
  panel.sourceMixEnabled=true;panel.sourceShuffleEnabled=false
  check(panel.actions[0].key==="source:mix","artist menu retains source actions")
  var directions=[Orientation.Portrait,Orientation.Landscape,Orientation.PortraitInverted,Orientation.LandscapeInverted]
  for(var i=0;i<directions.length;i++) {
   panel.orientation=directions[i]
   test.width=i%2?800:480;test.height=i%2?480:800
   var safe=panel.children[2],sheet=safe.children[0]
   check(sheet.height<=safe.height*0.8+1,"long menu height capped")
   var top=sheet.mapToItem(test,0,0),bottom=sheet.mapToItem(test,sheet.width,sheet.height)
   check(top.y>=0 && top.x>=0 && bottom.x<=test.width && bottom.y<=test.height,"sheet in viewport")
  }
  passed=true
 }
''')

    def test_playlist_sort_follows_refresh_without_changing_other_menu_order(self):
        self.run_qml('''
 BrowseMenu {id: menu;backend:bridge;showSort:true;showRefresh:true;refreshBeforeSort:true;libraryActionText:"New playlist"}
 Component.onCompleted: {
  var names=menuItems(menu).filter(function(a){return a.visible}).map(function(a){return a.text})
  check(names.join("|")==="Outputs|Refresh|Sort by…|New playlist|Go to…","playlist menu order")
  menu.refreshBeforeSort=false
  names=menuItems(menu).filter(function(a){return a.visible}).map(function(a){return a.text})
  check(names[1]==="Sort by…" && names[2]==="Refresh","other menus retain order")
  passed=true
 }
''')

    def test_inline_sort_can_open_from_menu_without_a_duplicate_button_or_new_page(self):
        self.run_qml('''
 InlineChoice {
  id: choice; width:400;showButton:false
  options:[{key:"",title:"Default"},{key:"a_to_z",title:"A–Z"}]
  property bool openedFromMenu:false
  onOpening: openedFromMenu=true
 }
 Component.onCompleted: {
  check(choice.height===0,"no duplicate sort row when closed: "+choice.height+" button "+choice.children[0].height+" menu "+choice.children[1].parent)
  choice.open()
  check(choice.openedFromMenu && choice.height===120,"menu opens inline in expanded host")
  choice.close();check(choice.height===0,"closed menu leaves no gap")
  passed=true
 }
''')

    def test_more_button_consumes_tap_without_playing_the_parent_row(self):
        self.run_qml('''
 property int rowClicks:0
 property int menuOpens:0
 MouseArea {
  width:480;height:100
  onClicked: test.rowClicks++
  MoreButton {
   objectName:"dots"
   anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter
   onClicked: test.menuOpens++
  }
 }
''', event_script='''
from PyQt5.QtCore import QPoint,Qt
from PyQt5.QtTest import QTest
app.processEvents()
dots=obj.findChild(QQuickItem,'dots')
assert dots is not None
QTest.mouseClick(window,Qt.LeftButton,Qt.NoModifier,QPoint(448,50))
app.processEvents()
assert obj.property('menuOpens')==1
assert obj.property('rowClicks')==0
obj.setProperty('passed',True)
''')

    def test_real_library_header_opens_sort_through_header_item_scope(self):
        source=(ROOT/'qml/pages/LibraryPage.qml').read_text()
        start=source.index('StableListHeader {',source.index('header:'))
        depth=0
        for end in range(source.index('{',start),len(source)):
            if source[end]=='{':depth+=1
            elif source[end]=='}':
                depth-=1
                if not depth:break
        header=source[start:end+1]
        self.run_qml('''
 property var backend:fake
 Item {
  id: page
  property int status:PageStatus.Active
  property var backend:fake
  property string sortOrder:""
  property var sortOptions:[{key:"",title:"Default"},{key:"a_to_z",title:"A–Z"}]
  function changeSort(key) {sortOrder=key}
  QtObject {
   id: fake
   property bool libraryBusy:false
   property bool libraryLoaded:true
   property var playlists:({count:2})
   property var playlistCreation:({message:""})
   property string libraryError:""
   property string errorMessage:""
  }
  ListView {id:list;width:480;height:500;model:2;delegate:Item{height:60;width:480} header:HEADER}
  BrowseMenu {id:menu;backend:bridge;showSort:true;sortEnabled:true;onSortRequested:{if(list.headerItem)list.headerItem.openSort()}}
  Timer {
   interval:30;running:true;repeat:true;property int phase:0;property real old:0
   onTriggered: {
    if(phase===0) {old=list.headerItem.height;menu.sortRequested()}
    if(phase===1) {
     check(list.headerItem.height>old,"sort opens across real header component boundary")
     list.headerItem.closeSort()
    }
    if(phase===2) {check(list.headerItem.height===old,"sort closes without page push");stop();passed=true}
    phase++
   }
  }
 }
'''.replace('HEADER',header))

    def test_inactive_header_does_not_schedule_position_changes_during_pop(self):
        self.run_qml('''
 ListView {
  id:list;width:480;height:500;model:100
  property real extra:0
  property bool pageActive:true
  header:StableListHeader {
   view:list;active:list.pageActive;width:list.width
   Item {width:480;height:100+list.extra}
  }
  delegate:Item {width:480;height:60}
 }
 Timer {
  interval:25;running:true;repeat:true;property int phase:0
  property real before:0
  onTriggered: {
   if(phase===0) {
    list.positionViewAtBeginning()
    list.extra=100
    list.pageActive=false
    before=list.contentY
   } else {
    check(list.contentY===before,"pending settle cancelled before page removal")
    stop();passed=true
   }
   phase++
  }
 }
''')

    def test_playlist_row_menu_loads_without_navigation_and_rejects_stale_targets(self):
        self.run_qml('''
 QtObject {
  id: fake
  property bool ready:true
  property bool canRateSongs:true
  property int _playlistRequest:0
  property string _playlistLibraryId:""
  property var playlistLibraryControls:null
  property var playlistEditor:null
  property bool playlistLoaded:false
  property bool playlistBusy:false
  property bool playlistHasMore:false
  property bool mixBusy:false
  property string playlistError:""
  property string playlistTitle:""
  property var playlistHeader:({})
  property var playlistSave:({pending:false})
  property var playlistEdit:({pending:false})
  property var playlistDelete:({pending:false})
  property var playlistMove:({pending:false})
  property var playlistRemove:({pending:false})
  property string playlistLibraryTarget:""
  property int queueRevision:12
  property string chosen:""
  property var playlistViewItems:[{videoId:"abcdefghijk",playable:true,title:"Song",duration:"3:00"}]
  function playlistSnapshot() {return playlistViewItems}
  function loadPlaylist(id,title) {
   _playlistRequest++;_playlistLibraryId=id;playlistTitle=title
   playlistBusy=true;playlistLoaded=false
   return _playlistRequest
  }
  function closeBrowseView(lane,request) {}
  function publicLink(item) {return item.playlistId ? "https://music.youtube.com/playlist?list="+item.playlistId:""}
  function playCollectionAction(action,songs,id,title,mix,origin) {chosen=id+":"+action;return false}
 }
 Item {id:owner;property int status:PageStatus.Active;property int orientation:Orientation.Portrait}
 PlaylistCollectionMenu {id:actions;backend:fake;owner:owner}
 Component.onCompleted: {
  var row={playlistId:"PLfirst",title:"First",thumbnail:""}
  actions.show(row)
  check(actions.opened && !actions.collectionReady,"menu opens while preparing independent target")
  row.title="Mutated row"
  check(actions.title==="First","target copied from ListModel")
  check(fake.queueRevision===12,"opening menu does not replace playing queue")
  var panel=null
  for(var i=0;i<actions.children.length;i++) if(actions.children[i].actions!==undefined)panel=actions.children[i]
  panel.choose("next");check(fake.chosen==="","incomplete collection cannot enqueue")
  fake.playlistBusy=false;fake.playlistLoaded=true
  check(actions.collectionReady,"complete playlist enables collection actions")
  panel.choose("next");check(fake.chosen==="PLfirst:next","whole playlist action targets chosen row")
  actions.show({playlistId:"PLsecond",title:"Second"})
  fake._playlistRequest++
  fake.playlistLoaded=true;fake.playlistBusy=false
  panel.choose("shuffle")
  check(fake.chosen==="PLfirst:next" && !actions.collectionReady,"later request cannot act on stale target")
  actions.close();passed=true
 }
''')

    def test_destroying_headers_with_pending_layout_and_shared_model_updates(self):
        self.run_qml('''
 ListModel {id:shared}
 property int remaining:40
 Component {
  id:factory
  Item {
   id:temporary
   property bool active:true
   property real extra:0
   ListView {
    id:records;width:480;height:500;model:shared
    header:StableListHeader {
     active:temporary.active;view:records;width:480
     Item {width:480;height:100+temporary.extra}
    }
    delegate:Item {width:480;height:60}
   }
  }
 }
 Timer {
  interval:5;running:true;repeat:true
  onTriggered: {
   var item=factory.createObject(test)
   shared.append({title:"Track"})
   item.extra=120
   item.active=false
   item.destroy()
   shared.clear()
   remaining--
   if(remaining===0) {stop();finish.start()}
  }
 }
 Timer {id:finish;interval:30;onTriggered:passed=true}
''')

    def test_menu_spacing_has_no_dependency_on_effective_child_visibility(self):
        self.run_qml('''
 BrowseMenu {id:menu;backend:bridge;showSelectSongs:true;showSelectAllSongs:true}
 Component.onCompleted: {
  var gaps=[]
  for(var i=0;i<menu.actionLayout.length;i++) {
   check(typeof menu.actionLayout[i].shown==="boolean","layout captures boolean flags")
   check(typeof menu.actionLayout[i].group==="string","layout captures plain group names")
   gaps.push(menu.gapBefore(i))
  }
  menu.visible=false
  for(var i=0;i<gaps.length;i++)
   check(menu.gapBefore(i)===gaps[i],"closing ancestor does not rebuild gaps from native children")
  menu.visible=true
  passed=true
 }
''')

    def test_menu_can_remove_native_children_without_re_evaluating_spacing_through_them(self):
        self.run_qml('''
 Component {id:factory;BrowseMenu {backend:bridge;showRefresh:true;showSelectSongs:true;showSelectAllSongs:true}}
 property var current:null
 property int cycles:0
 Timer {
  interval:5;running:true;repeat:true
  onTriggered: {
   var menu=factory.createObject(test)
   var expected=menu.gapBefore(menu.actionLayout.length-1)
   var items=menuItems(menu)
   // Simulate the native pulley hiding and removing children during page pop.
   for(var i=0;i<items.length;i++) {items[i].visible=false;items[i].parent=null}
   check(menu.gapBefore(menu.actionLayout.length-1)===expected,"no sibling guard needed after detach")
   menu.destroy()
   cycles++
   if(cycles===40) {stop();finish.start()}
  }
 }
 Timer {id:finish;interval:30;onTriggered:passed=true}
''')

    def test_library_song_order_and_uniform_gaps_in_normal_and_selection_modes(self):
        self.run_qml('''
 BrowseMenu {
  id: menu; backend:bridge; songLibraryLayout:true
  showRefresh:true; showSort:true; showSelectSongs:true; showSelectAllSongs:true
  showSourcePlayback:true
  property string invoked:""
  onSourcePlaybackRequested:invoked=action
 }
 Component.onCompleted: {
  var items=menuItems(menu).filter(function(item){return item.visible})
  var expected=["Outputs","Refresh","Select all songs","Select songs","Sort by…","Shuffle songs","Go to…"]
  check(JSON.stringify(items.map(function(item){return item.text}))===JSON.stringify(expected),"library song order")
  items[5].clicked();check(menu.invoked==="shuffle","shuffle handler preserved")
  for(var n=0;n<2;n++) {
   if(n===1) {
    menu.showSelectSongs=false;menu.showSort=false;menu.showSourcePlayback=false
    menu.showSelectionQueueActions=true;menu.showSelectionSave=true
   }
   var previous=false
   for(var i=0;i<menu.actionLayout.length;i++) {
    var shown=menu.actionLayout[i].shown
    check(menu.gapBefore(i)===(shown && previous ? Theme.paddingLarge : 0),"equal gaps, mode "+n+" row "+i)
    if(shown)previous=true
   }
  }
  passed=true
 }
''')

    def test_collection_labels_follow_kind_in_both_menu_surfaces(self):
        self.run_qml('''
 BrowseMenu {id:menu;backend:bridge;showCollectionActions:true;collectionMixId:"mix";showSaveCollection:true}
 CollectionActionPanel {id:panel;backend:bridge;showCollectionActions:true;collectionMixId:"mix";showSaveCollection:true}
 Component.onCompleted: {
  var kinds=["playlist","album","upload_album","artist","upload_artist","podcast","mix","profile","upload_songs"]
  var expected=["Shuffle playlist","Shuffle album","Shuffle album","Shuffle artist songs","Shuffle artist songs","Shuffle podcast episodes","Shuffle mix","Shuffle videos","Shuffle songs"]
  for(var n=0;n<kinds.length;n++) {
   panel.collectionKind=kinds[n];menu.collectionKind=kinds[n]
   var action=panel.actions.filter(function(a){return a.key==="shuffle"})[0]
   check(action.text===expected[n],"concrete collection name for "+kinds[n])
   check(panel.actions.every(function(a){return a.text.indexOf("collection")<0}),"no technical collection wording")
   check(menuItems(menu).some(function(item){return item.visible && item.text===expected[n]}),"pulldown labels agree with panel")
  }
  passed=true
 }
''')

    def test_czech_collection_labels_use_complete_inflected_phrases(self):
        self.run_qml('''
 CollectionActionPanel {id:panel;backend:bridge;showCollectionActions:true;collectionMixId:"mix";showSaveCollection:true}
 function label(key) {return panel.actions.filter(function(a){return a.key===key})[0].text}
 Component.onCompleted: {
  panel.collectionKind="album"
  check(label("mix")==="Spustit mix alba","album genitive")
  check(label("end")==="Přidat album na konec fronty","album accusative")
  panel.collectionKind="playlist"
  check(label("shuffle")==="Přehrát playlist náhodně","playlist label")
  check(label("mix")==="Spustit mix playlistu","playlist genitive")
  panel.collectionKind="upload_artist"
  check(label("next")==="Přehrát skladby interpreta jako další","uploaded artist songs")
  panel.collectionKind="profile"
  check(label("save")==="Uložit videa do playlistu…","profile video contents")
  passed=true
 }
''', translate=True)
