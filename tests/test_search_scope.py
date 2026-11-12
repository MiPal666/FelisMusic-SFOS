"""Exercise search menu bindings across a real Qt Quick list header scope."""
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest
from test_replay import qml_function


@unittest.skipUnless(importlib.util.find_spec("PyQt5"), "Qt 5 Python bindings are needed")
class SearchScopeTests(unittest.TestCase):
    def test_song_selection_menu_can_read_the_search_filter_outside_the_header(self):
        source = (Path(__file__).resolve().parents[1] / "qml/pages/SearchPage.qml").read_text()
        filter_property = re.search(r"    property int searchTypeIndex: .*", source).group()
        ready_property = re.search(
            r"    readonly property bool selectionActionsReady: .*?(?=\n    allowed)",
            source, re.DOTALL,
        ).group()
        menu_binding = re.search(r"            showSelectSongs: .*?(?=\n            selectSongsEnabled)", source, re.DOTALL).group()
        filter_binding = re.search(r'                    value: page.searchTypeLabel\(\).*', source).group()
        qml = """
import QtQuick 2.6
Item {
    id: page
    width: 100
    height: 100
    property QtObject backend: QtObject {
        property bool ready: true
        property bool canRateSongs: true
        property string searchResultType: "songs"
        property bool searchShowsPlaylists: false
        property bool searchBusy: false
        property bool hasSearched: true
        property string errorMessage: ""
        property bool mixBusy: false
        property var songs: ({count: 3})
    }
    property bool selectingSongs: false
    property alias selectionMenuShown: selectionMenu.showSelectSongs
""" + filter_property + "\n" + ready_property + "\n" + qml_function('searchTypeLabel', 'qml/pages/SearchPage.qml') + """
    ListView {
        anchors.fill: parent
        Item {
            id: selectionMenu
            property bool showSelectSongs
""" + menu_binding + """
        }
        header: Item {
            height: 10
            property string value
""" + filter_binding + """
        }
    }
}
"""
        script = """
import sys
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlComponent, QQmlEngine
app = QGuiApplication([])
engine = QQmlEngine()
warnings = []
engine.warnings.connect(lambda errors: warnings.extend(error.toString() for error in errors))
component = QQmlComponent(engine)
component.setData(sys.stdin.read().encode(), QUrl('file:///tmp/search-scope-test.qml'))
page = component.create()
assert page is not None, [error.toString() for error in component.errors()]
for index, shown in ((0, True), (1, False), (2, False), (3, False), (0, True)):
    page.setProperty('searchTypeIndex', index)
    app.processEvents()
    assert page.property('selectionMenuShown') is shown
    assert page.property('selectionActionsReady') is shown
backend = page.property('backend')
backend.setProperty('searchResultType', 'videos')
page.setProperty('searchTypeIndex', 4)
app.processEvents()
assert page.property('selectionMenuShown') is True
assert page.property('selectionActionsReady') is True
page.setProperty('searchTypeIndex', 0)
app.processEvents()
assert page.property('selectionActionsReady') is False
backend.setProperty('searchResultType', 'albums')
app.processEvents()
assert page.property('selectionMenuShown') is False
assert page.property('selectionActionsReady') is False
assert not warnings, warnings
"""
        result = subprocess.run(
            [sys.executable, "-c", script], input=qml, capture_output=True, text=True,
            env=dict(os.environ, QT_QPA_PLATFORM="offscreen"), timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
