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
    def run_qml(self, body):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);module=root/'Sailfish/Silica';module.mkdir(parents=True)
            components={
                'PullDownMenu':'Item {}',
                'MenuItem':'Item { implicitHeight:60; property string text; signal clicked() }',
                'Label':'Text {}',
                'Button':'MouseArea { property string text; implicitHeight:60; height:implicitHeight; width:120 }',
                'BackgroundItem':'MouseArea { property bool down:pressed; property bool highlighted:down }',
                'SilicaGridView':'GridView {}',
                'VerticalScrollDecorator':'Item {}',
                'Theme':'''QtObject { property real paddingMedium:12; property real paddingLarge:24
property real horizontalPageMargin:24; property real itemSizeMedium:100
property real fontSizeSmall:24; property real fontSizeLarge:32; property real iconSizeSmall:24
property real opacityLow:0.3; property color primaryColor:"white"; property color highlightColor:"cyan"
property color highlightDimmerColor:"#123456" }''',
                'Screen':'QtObject { property bool hasCutouts:true; property rect topCutout:Qt.rect(0,0,120,80) }',
                'Orientation':'QtObject { enum Values { Portrait=1, Landscape=2, PortraitInverted=4, LandscapeInverted=8 } }',
            }
            qmldir='module Sailfish.Silica\n'
            for name,source in components.items():
                singleton=name in ('Theme','Screen','Orientation')
                qmldir+=('singleton ' if singleton else '')+name+' 1.0 '+name+'.qml\n'
                (module/(name+'.qml')).write_text(('pragma Singleton\n' if singleton else '')+'import QtQuick 2.6\n'+source+'\n')
            (module/'qmldir').write_text(qmldir)
            for name in ('BrowseMenu.qml','NavigationPanel.qml','Navigation.js','StableListHeader.qml'):
                shutil.copy(ROOT/'qml'/name,root/name)
            shutil.copytree(ROOT/'qml/images',root/'images')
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
c=QQmlComponent(engine,QUrl.fromLocalFile(sys.argv[1]+'/Harness.qml'));obj=c.create()
assert obj is not None,[e.toString() for e in c.errors()]
from PyQt5.QtQuick import QQuickWindow
window=QQuickWindow();window.resize(480,800);obj.setParentItem(window.contentItem());window.show()
from PyQt5.QtCore import QElapsedTimer
clock=QElapsedTimer();clock.start()
while not obj.property('passed') and clock.elapsed()<1500:
 app.processEvents()
assert obj.property('passed'),warnings
assert not warnings,warnings
'''
            result=subprocess.run([sys.executable,'-B','-c',script,str(root)],env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software'),text=True,capture_output=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stderr)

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
   for(var i=0;i<menu.actionItems.length;i++) {
    var item=menu.actionItems[i]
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
  var visible=menu.actionItems.filter(function(item) {return item.visible})
  check(JSON.stringify(visible.map(function(item){return item.text}))===JSON.stringify(expected),"liked order")
  visible[5].clicked();check(menu.invoked==="mix","mix signal")
  visible[6].clicked();check(menu.invoked==="shuffle","shuffle signal")
  menu.showSelectSongs=false;menu.showSourcePlayback=false;menu.showSort=false
  menu.showSelectionQueueActions=true;menu.showSelectionSave=true
  var previous=null
  for(var i=0;i<menu.actionItems.length;i++) {
   var item=menu.actionItems[i]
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
