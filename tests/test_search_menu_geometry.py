"""Exercise actual search safe-inset and expanded-host bindings in Qt Quick."""
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest
from test_replay import ROOT


@unittest.skipUnless(importlib.util.find_spec('PyQt5'), 'Qt 5 bindings required')
class SearchMenuGeometryTests(unittest.TestCase):
    def test_expanded_options_stay_below_control_inside_safe_viewport(self):
        self.check_geometry('SearchPage')

    def test_artist_sections_respect_the_cutout_in_all_orientations(self):
        self.check_geometry('ContentPage')

    def test_upload_section_and_sort_picker_viewport_respects_the_cutout(self):
        self.check_geometry('CatalogPage')

    def check_geometry(self, page):
        source = (ROOT / ('qml/pages/' + page + '.qml')).read_text()
        insets = re.search(r'    readonly property real cutoutDepth:.*?(?=\n    readonly property bool selectionActionsReady)', source, re.S).group()
        margins = '\n'.join(re.findall(r'        anchors\.(?:top|left|right|bottom)Margin: page\.safe\w+', source))
        choice = (ROOT / 'qml/InlineChoice.qml').read_text()
        host_height = re.search(r'    implicitHeight: button\.height.*', choice).group().replace('implicitHeight:', 'height:').replace('button.', 'typeButton.').replace('menu.', 'typeMenu.').replace('=== choice', '=== typeHost')
        qml = '''import QtQuick 2.6
Item {
 id: page
 width: 480; height: 900
 property int orientation: 1
 property bool passed: false
 INSETS
 Item { id: selectionBar; y: page.height }
 Item {
  id: viewport
  anchors.top: parent.top; anchors.left: parent.left
  anchors.right: parent.right; anchors.bottom: selectionBar.top
  MARGINS
  clip: true
  Item {
   id: typeHost
   y: 100
   width: parent.width
   HOST_HEIGHT
   Item { id: typeButton; width: parent.width; height: 60 }
  }
 }
 Item {
  id: typeMenu
  parent: null
  width: parent ? parent.width : 0
  height: 240
  anchors.bottom: parent ? parent.bottom : undefined
 }
 function check(ok,message) { if (!ok) throw Error(message) }
 function verify() {
  for (var direction=1;direction<=4;direction++) {
   orientation=direction
   typeMenu.parent=typeHost
   check(typeHost.height===300,'expanded host includes menu')
   var top=typeMenu.mapToItem(page,0,0)
   var bottom=typeMenu.mapToItem(page,typeMenu.width,typeMenu.height)
   check(top.y>=safeTopInset+typeHost.y+typeButton.height,'menu opens below control')
   check(top.x>=safeLeftInset && bottom.x<=page.width-safeRightInset,'safe horizontal bounds')
   check(bottom.y<=page.height-safeBottomInset,'safe lower bound')
   typeMenu.parent=null
   check(typeHost.height===60,'closed host does not reserve menu height')
  }
  passed=true
 }
}
'''.replace('INSETS', insets).replace('MARGINS', margins).replace('HOST_HEIGHT', host_height)
        script = '''import sys
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlEngine, QQmlComponent
from PyQt5.QtCore import QUrl, QMetaObject
app=QGuiApplication([]);engine=QQmlEngine()
engine.rootContext().setContextProperty('Screen',{'hasCutouts':True,'topCutout':{'y':0,'height':80}})
engine.rootContext().setContextProperty('Orientation',{'Portrait':1,'Landscape':2,'PortraitInverted':3,'LandscapeInverted':4})
component=QQmlComponent(engine);component.setData(sys.stdin.read().encode(),QUrl('file:///tmp/menu-geometry.qml'))
obj=component.create();assert obj is not None,[e.toString() for e in component.errors()]
app.processEvents();QMetaObject.invokeMethod(obj,'verify')
assert obj.property('passed'),'geometry checks did not complete'
'''
        result = subprocess.run([sys.executable,'-c',script], input=qml, text=True, capture_output=True,
                                env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
