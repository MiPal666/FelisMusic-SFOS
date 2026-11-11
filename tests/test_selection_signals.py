"""Selection must survive metadata updates and clear on structural model changes."""
import importlib.util
import os
import re
import subprocess
import sys
import unittest

from test_replay import ROOT, qml_function


@unittest.skipUnless(importlib.util.find_spec("PyQt5"), "Qt 5 Python bindings are needed")
class SelectionSignalTests(unittest.TestCase):
    def test_queue_and_playlist_model_changes_invalidate_selected_occurrences(self):
        for filename, model_name in (("QueuePage", "queue"), ("PlaylistPage", "playlistSongs")):
            with self.subTest(page=filename):
                path = f"qml/pages/{filename}.qml"
                source = (ROOT / path).read_text()
                connections = re.search(
                    rf"    Connections {{\n        target: backend\.{model_name}\n.*?^    }}",
                    source, re.MULTILINE | re.DOTALL,
                ).group()
                qml = """
import QtQuick 2.6
Item {
    id: page
    property bool selectingSongs: false
    property var selectedSongIndices: []
    property int selectionSaveRequest: -1
    property bool passed: false
    property QtObject backend: QtObject {
        property ListModel """ + model_name + """: ListModel {}
    }
""" + qml_function("clearSongSelection", path) + "\n" + connections + """
    function beginSelection() {
        selectingSongs = true
        selectedSongIndices = [0, 1]
        selectionSaveRequest = 7
    }
    function checkCleared() {
        if (selectingSongs || selectedSongIndices.length || selectionSaveRequest !== -1)
            throw Error("Stale selection after structural model change")
    }
    Component.onCompleted: {
        var model = backend.""" + model_name + """
        model.append({videoId: "abcdefghijk", likeStatus: "UNKNOWN"})
        model.append({videoId: "abcdefghijk", likeStatus: "UNKNOWN"})
        beginSelection()
        model.setProperty(0, "likeStatus", "LIKE")
        if (!selectingSongs || selectedSongIndices.length !== 2)
            throw Error("Rating update cleared selection")
        model.append({videoId: "12345678901", likeStatus: "UNKNOWN"})
        checkCleared()
        beginSelection()
        model.move(0, 1, 1)
        checkCleared()
        beginSelection()
        model.remove(0)
        checkCleared()
        beginSelection()
        model.clear()
        checkCleared()
        passed = true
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
component.setData(sys.stdin.read().encode(), QUrl('file:///tmp/selection-model-test.qml'))
page = component.create()
assert page is not None, [error.toString() for error in component.errors()]
app.processEvents()
assert not warnings, warnings
assert page.property('passed')
"""
                result = subprocess.run(
                    [sys.executable, "-c", script], input=qml, capture_output=True, text=True,
                    env=dict(os.environ, QT_QPA_PLATFORM="offscreen"), timeout=15,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
