"""The search header must expose filters to menu bindings outside its delegate."""
import importlib.util
import os
import re
import subprocess
import sys
import unittest
from test_replay import ROOT
sys.path.insert(0, str(ROOT / "python"))


@unittest.skipUnless(importlib.util.find_spec('PyQt5'), 'Qt 5 bindings required')
class SearchScopeTests(unittest.TestCase):
    def test_song_selection_menu_can_read_the_search_filter_outside_the_header(self):
        source = (ROOT / 'qml/pages/SearchPage.qml').read_text()
        properties = '\n'.join(re.findall(r'    property string search(?:Filter|Scope): .*', source))
        readiness = re.search(r'    readonly property bool selectionActionsReady: .*?(?=\n    allowed)', source, re.S).group()
        menu_binding = re.search(r'            showSelectSongs: .*?(?=\n            selectSongsEnabled)', source, re.S).group()
        qml = '''import QtQuick 2.6
Item {
 id: page
 width: 100; height: 100
 property QtObject backend: QtObject {
  property bool ready: true
  property bool canRateSongs: true
  property string searchResultType: 'all'
  property string searchResultScope: 'catalog'
  property bool searchBusy: false
  property bool hasSearched: true
  property string errorMessage: ''
  property bool mixBusy: false
  property var searchResults: ({count:3})
  function searchSnapshot(){return [{playable:true}]}
 }
 property bool selectingSongs: false
 property alias selectionMenuShown: selectionMenu.showSelectSongs
 PROPERTIES
 READINESS
 ListView {
  anchors.fill: parent
  Item { id: selectionMenu; property bool showSelectSongs
   MENU
  }
  header: Item { height: 10; property string value: page.searchFilter + page.searchScope }
 }
}
'''.replace('PROPERTIES', properties).replace('READINESS', readiness).replace('MENU', menu_binding)
        script = '''import sys
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlComponent,QQmlEngine
app=QGuiApplication([]);engine=QQmlEngine();warnings=[]
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
c=QQmlComponent(engine);c.setData(sys.stdin.read().encode(),QUrl('file:///tmp/search-scope.qml'))
p=c.create();assert p is not None,[e.toString() for e in c.errors()]
for scope,kind in [('catalog','all'),('catalog','videos'),('library','songs'),('uploads','all')]:
 b=p.property('backend');b.setProperty('searchResultType',kind);b.setProperty('searchResultScope',scope)
 p.setProperty('searchFilter',kind);p.setProperty('searchScope',scope);app.processEvents()
 assert p.property('selectionActionsReady') is True
 assert p.property('selectionMenuShown') is True
 p.setProperty('searchScope','mismatch');app.processEvents()
 assert p.property('selectionActionsReady') is False
assert not warnings,warnings
'''
        result = subprocess.run([sys.executable, '-c', script], input=qml, capture_output=True, text=True,
                                env=dict(os.environ, QT_QPA_PLATFORM='offscreen'), timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_mixed_search_model_produces_independent_playback_snapshots(self):
        from test_replay import qml_function
        from felismusic import searching
        import json
        rows=[searching.normalize(x) for x in [
            {'videoId':'abcdefghijk','title':'Track','resultType':'song'},
            {'browseId':'MPREalbum','title':'Album','resultType':'album'},
            {'browseId':'UCprofile','title':'User','resultType':'profile'},
            {'videoId':'12345678901','title':'Episode','resultType':'episode'}]]
        qml='''import QtQuick 2.6
Item {
 property bool passed: false
 ListModel { id: allSearchResults }
 SNAPSHOT
 Component.onCompleted: {
  var rows=ROWS
  rows.forEach(function(row){allSearchResults.append(row)})
  var copy=searchSnapshot()
  if (copy.length!==4 || copy[0].videoId!=='abcdefghijk' || copy[3].kind!=='episode') throw Error('Snapshot lost typed roles')
  allSearchResults.clear()
  if (copy[0].title!=='Track' || copy[2].browseId!=='UCprofile') throw Error('Snapshot depends on cleared model')
  passed=true
 }
}
'''.replace('SNAPSHOT',qml_function('searchSnapshot')).replace('ROWS',json.dumps(rows))
        script='''import sys
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlComponent,QQmlEngine
app=QGuiApplication([]);engine=QQmlEngine();warnings=[]
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
c=QQmlComponent(engine);c.setData(sys.stdin.read().encode(),QUrl('file:///tmp/search-model.qml'))
p=c.create();assert p is not None,[e.toString() for e in c.errors()]
app.processEvents();assert p.property('passed');assert not warnings,warnings
'''
        result=subprocess.run([sys.executable,'-c',script],input=qml,text=True,capture_output=True,
                              env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
