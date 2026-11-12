"""Cover image loading/fallback uses actual Qt Images and production bindings."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_replay import ROOT


@unittest.skipUnless(importlib.util.find_spec('PyQt5'), 'Qt 5 required')
class CoverArtworkTests(unittest.TestCase):
    def test_start_play_pause_stop_missing_broken_and_recovered_artwork(self):
        source=(ROOT/'qml/cover/CoverPage.qml').read_text()
        # Native Cover/Label/action wrappers require the phone's Silica plugin.
        # Keep production image/layout bindings, testing them with Qt Item/Text.
        source=source.replace('import Sailfish.Silica 1.0\n','').replace('CoverBackground {', '''Item {
    width: 240
    height: 320
    property Item coverActionArea: Item {height: 40}''',1)
        source=source[:source.index('    CoverActionList {')]+'}\n'
        source=source.replace('    property var backend', '''    property var backend: QtObject {
        property var currentSong: ({})
        property bool playing: false
    }''',1).replace('Label {','Text {').replace('truncationMode: TruncationMode.Fade','elide: Text.ElideRight')
        script=r'''
import sys,time
from PyQt5.QtCore import QUrl,QObject
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlComponent,QQmlEngine
app=QGuiApplication([]);engine=QQmlEngine();warnings=[]
engine.rootContext().setContextProperty('Theme',dict(paddingMedium=8,paddingSmall=4,itemSizeSmall=40,
    fontSizeSmall=18,fontSizeExtraSmall=14,highlightColor='lightblue',secondaryColor='gray'))
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
c=QQmlComponent(engine);c.setData(sys.stdin.read().encode(),QUrl.fromLocalFile(sys.argv[1]))
root=c.create();assert root is not None,[e.toString() for e in c.errors()]
backend=root.property('backend');logo=root.findChild(QObject,'coverLogo')
art=root.findChild(QObject,'coverArtwork');title=root.findChild(QObject,'coverTrackTitle')
def until(predicate):
    deadline=time.monotonic()+3
    while not predicate():
        app.processEvents()
        if time.monotonic()>deadline:raise AssertionError('Qt image/layout timeout: '+str(warnings))
        time.sleep(.005)
    app.processEvents()
def set_song(thumb,name='Track',artist='Artist'):
    backend.setProperty('currentSong',dict(videoId='abcdefghijk',thumbnail=thumb,title=name,subtitle=artist))
    app.processEvents()
valid=QUrl.fromLocalFile(sys.argv[2]).toString()
until(lambda:logo.property('status')==1)
assert logo.property('visible') and not art.property('visible')
assert title.property('text')=='Search and play'
set_song(valid);backend.setProperty('playing',True)
until(lambda:art.property('status')==1)
assert art.property('visible') and not logo.property('visible')
assert art.property('source').toString()==valid
backend.setProperty('playing',False);app.processEvents()  # Paused/stopped use retained song metadata.
assert art.property('visible') and title.property('text')=='Track'
set_song('')
assert logo.property('visible') and not art.property('visible')
set_song(QUrl.fromLocalFile(sys.argv[2]+'.missing').toString())
until(lambda:art.property('status')==3)
assert logo.property('visible') and not art.property('visible')
set_song(valid,'Long song title '*15,'Long artist '*15)
until(lambda:art.property('status')==1)
for width,height in [(240,320),(120,160),(360,480)]:
    root.setProperty('width',width);root.setProperty('height',height);app.processEvents()
    frame=art.parent();content=frame.parent()
    assert frame.property('width')>0
    assert frame.property('width')==frame.property('height')
    assert frame.property('y')+frame.property('height')<=content.property('height')
    assert title.property('lineCount')<=2
backend.setProperty('currentSong',{});app.processEvents()
assert logo.property('visible') and not art.property('visible')
assert title.property('text')=='Search and play'
assert not [w for w in warnings if any(x in w for x in ['ReferenceError','TypeError','Binding loop'])],warnings
'''
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp)
            shutil.copyfile(ROOT/'icons/172x172/harbour-felismusic.png',directory/'harbour-felismusic.png')
            shutil.copyfile(ROOT/'icons/128x128/harbour-felismusic.png',directory/'album.png')
            result=subprocess.run([sys.executable,'-c',script,str(directory/'CoverPage.qml'),str(directory/'album.png')],
                input=source,text=True,capture_output=True,env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_fallback_icon_is_installed_alongside_the_cover(self):
        project=(ROOT/'harbour-felismusic.pro').read_text()
        self.assertIn('qml_cover.files += icons/172x172/harbour-felismusic.png',project)
        self.assertIn('qml_cover.path = /usr/share/$${TARGET}/qml/cover',project)
        self.assertTrue((ROOT/'icons/172x172/harbour-felismusic.png').is_file())
