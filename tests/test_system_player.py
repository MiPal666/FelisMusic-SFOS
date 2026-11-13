"""System controls use the real QML command handlers without live D-Bus/audio."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import importlib.util
from pathlib import Path
from test_replay import ROOT, qml_function


@unittest.skipUnless(shutil.which('node'), 'Node required')
class SystemCommandsTests(unittest.TestCase):
    def test_play_pause_are_idempotent_and_preparation_can_be_cancelled(self):
        functions = '\n'.join(qml_function(name) for name in ('remotePlay', 'remotePause', 'togglePlayback'))
        script = r'''
const assert=require('node:assert/strict'),vm=require('node:vm');
const calls=[];
const state={castSelected:false,outputBusy:false,ready:true,mixBusy:false,preparing:false,waitingForRadio:false,waitingForSource:false,
 playing:true,hasSource:true,queueIndex:0,currentSong:{videoId:'same'},
 audio:{pause(){calls.push('pause');state.playing=false},play(){calls.push('play');state.playing=true}},
 stop(){calls.push('stop');state.preparing=false;state.waitingForRadio=false;state.waitingForSource=false;state.playing=false},
 playQueueIndex(index){calls.push(['queue',index])}};
vm.createContext(state);vm.runInContext(CODE,state);
state.remotePlay();assert.deepEqual(calls,[]);
state.remotePause();state.remotePause();assert.deepEqual(calls,['pause']);
state.remotePlay();state.remotePlay();assert.deepEqual(calls,['pause','play']);
state.preparing=true;state.remotePlay();assert.equal(calls.length,2);
state.remotePause();assert.equal(calls.at(-1),'stop');
for (const waiting of ['waitingForRadio','waitingForSource']) {
 state[waiting]=true;state.remotePlay();state.remotePause();assert.equal(calls.at(-1),'stop');
}
state.hasSource=false;state.remotePlay();assert.deepEqual(calls.at(-1),['queue',0]);
state.ready=false;const length=calls.length;state.remotePlay();state.remotePause();assert.equal(calls.length,length);
'''.replace('CODE', json.dumps(functions))
        result = subprocess.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


@unittest.skipUnless(importlib.util.find_spec('PyQt5'), 'Qt5 Python bindings required')
class SystemPlayerBindingsTests(unittest.TestCase):
    def test_real_qml_metadata_controls_duplicate_identity_and_stale_seek(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            module = root / 'Amber/Mpris'
            module.mkdir(parents=True)
            (module / 'qmldir').write_text('module Amber.Mpris\nMprisPlayer 1.0 MprisPlayer.qml\nsingleton Mpris 1.0 Mpris.qml\nMprisMetaData 1.0 MprisMetaData.qml\n')
            (module / 'Mpris.qml').write_text('pragma Singleton\nimport QtQuick 2.6\nQtObject { enum PlaybackStatus { Stopped, Playing, Paused } }')
            properties = '\n'.join('property bool '+name+': false' for name in (
                'canControl','canQuit','canRaise','canPlay','canPause','canGoNext','canGoPrevious','canSeek'))
            properties += '\n' + '\n'.join('property string '+name+': ""' for name in ('serviceName','identity','desktopEntry'))
            metadata = '\n'.join('property var '+name for name in ('trackId','title','contributingArtist','albumTitle','artUrl','duration'))
            (module / 'MprisMetaData.qml').write_text('import QtQuick 2.6\nQtObject {\n' + metadata + '\n}')
            (module / 'MprisPlayer.qml').write_text('''import QtQuick 2.6
Item {
 objectName: "mpris-test"
 PROPERTIES
 property int playbackStatus: 0
 property double volume: 1
 signal volumeRequested(double volume)
 property double position: 0
 property MprisMetaData metaData: MprisMetaData {}
 signal positionRequested()
 signal playRequested()
 signal pauseRequested()
 signal playPauseRequested()
 signal stopRequested()
 signal nextRequested()
 signal previousRequested()
 signal seekRequested(double offset)
 signal setPositionRequested(string trackId, double position)
 signal seeked(double position)
}
'''.replace('PROPERTIES', properties).replace('METADATA', metadata))
            shutil.copy(ROOT / 'qml/SystemPlayer.qml', root / 'SystemPlayer.qml')
            (root / 'Harness.qml').write_text('''import QtQuick 2.6
Item {
 id: test
 property bool passed: false
 QtObject {
  id: bridge
  property var currentSong: ({videoId:"duplicate",title:"Title",subtitle:"Artist",album:"Album",thumbnail:"https://example.test/art"})
  property double outputVolume: 0.7
  function setOutputVolume(value) { outputVolume=value }
  property bool ready: true
  property bool outputBusy: false
  property bool preparing: false
  property bool waitingForRadio: false
  property bool waitingForSource: false
  property bool mixBusy: false
  property bool playing: true
  property bool paused: false
  property bool canNext: true
  property int queueIndex: 0
  property bool hasSource: true
  property bool seekable: true
  property int position: 12345
  property int duration: 180000
  property int seekCount: 0
  property int nextCount: 0
  signal playbackSeeked(int milliseconds)
  function seek(value) { position=value;seekCount++;playbackSeeked(value) }
  function next() { nextCount++ }
  function previous() {}
  function stop() { playing=false;hasSource=false }
  function remotePlay() {}
  function remotePause() {}
 }
 SystemPlayer { id: remote; backend: bridge }
 function check(ok, message) { if (!ok) throw Error(message) }
 Component.onCompleted: {
  var player=remote.children[0]
  check(player.volume===0.7,"MPRIS volume binding")
  player.volumeRequested(0.4);check(bridge.outputVolume===0.4,"MPRIS requested volume")
  check(player.objectName==="mpris-test","MPRIS object")
  check(player.metaData.title==="Title" && player.metaData.albumTitle==="Album","metadata")
  check(player.metaData.contributingArtist[0]==="Artist","artist array")
  check(player.metaData.duration===180000,"Amber duration is milliseconds")
  check(player.playbackStatus===1,"playing status")
  player.positionRequested();check(player.position===12345,"position milliseconds")
  var old=remote.trackId
  bridge.currentSong={videoId:"duplicate",title:"Title",subtitle:"Other",thumbnail:""}
  check(remote.trackId!==old,"duplicate occurrences need distinct track IDs")
  check(player.metaData.artUrl==="" && player.metaData.albumTitle==="","clear stale metadata")
  player.setPositionRequested(old,20000);check(bridge.seekCount===0,"ignore stale seek")
  player.setPositionRequested(remote.trackId,20000);check(bridge.position===20000,"absolute seek units")
  player.seekRequested(-50000);check(bridge.position===0,"negative relative seek clamps")
  player.setPositionRequested(remote.trackId,200000);check(bridge.seekCount===2,"invalid absolute seek ignored")
  player.seekRequested(200000);check(bridge.nextCount===1,"relative seek beyond track goes next")
  bridge.playing=false;bridge.paused=true;check(player.playbackStatus===2,"paused status")
  bridge.preparing=true;check(!player.canPlay && player.canPause && !player.canSeek,"preparation capabilities")
  bridge.preparing=false;bridge.paused=false;bridge.hasSource=false;check(player.playbackStatus===0,"stopped status")
  bridge.currentSong={};check(!player.canPlay && player.metaData.title==="","empty queue")
  check(remote.trackId==="/org/mpris/MediaPlayer2/TrackList/NoTrack","NoTrack path")
  passed=true
 }
}
''')
            program = '''import sys
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlEngine, QQmlComponent
from PyQt5.QtCore import QUrl
app=QGuiApplication([])
engine=QQmlEngine();engine.addImportPath(sys.argv[1])
component=QQmlComponent(engine,QUrl.fromLocalFile(sys.argv[1]+'/Harness.qml'))
obj=component.create()
assert obj is not None, '\\n'.join(e.toString() for e in component.errors())
assert obj.property('passed'), 'QML checks did not complete'
'''
            result = subprocess.run([sys.executable, '-c', program, str(root)],
                env=dict(os.environ, QT_QPA_PLATFORM='offscreen'), capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
