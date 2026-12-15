"""Run the production QML output adapter on Qt5, including event handlers."""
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
class CastQmlTests(unittest.TestCase):
    def test_handoff_pause_volume_stale_events_and_local_return(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            shutil.copy(ROOT/'qml/OutputControl.qml', root/'OutputControl.qml')
            (root/'Harness.qml').write_text('''import QtQuick 2.6
Item {
 id: harness
 property bool passed: false
 QtObject {
  id: bridge
  property bool ready: true
  property bool preparing: false
  property bool mixBusy: false
  property bool waitingForRadio: false
  property bool waitingForSource: false
  property bool playing: true
  property bool paused: false
  property bool hasSource: true
  property int position: 42000
  property int duration: 180000
  property int _playRequest: 7
  property string _uri: "file:///old.m4a"
  property bool _autoAdvance: true
  property bool _radioArmed: false
  property bool radioActive: true
  property var currentSong: ({videoId:"ojvldIzbaMo",title:"Song"})
  property string errorMessage: ""
  property int ends: 0
  signal playbackSeeked(int position)
  function syncPrefetch() {}
  function handleEnd() { ends++ }
 }
 QtObject {
  id: python
  property var handlers: ({})
  property var calls: []
  function setHandler(name, callback) { handlers[name]=callback }
  function call(name, args) { calls.push([name,args]) }
 }
 QtObject {
  id: player
  property string source: "file:///old.m4a"
  property string state: "PLAYING"
  property int position: 0
  property bool seekable: true
  function pause() { state="PAUSED" }
  function play() { state="PLAYING" }
  function stop() { state="IDLE" }
  function seek(value) { position=value }
 }
 OutputControl { id: control; backend: bridge; python: python; localAudio: player }
 function check(ok, message) { if (!ok) throw Error(message) }
 function emit(name, data) { python.handlers[name](data) }
 Component.onCompleted: {
  control.registerHandlers()
  control.setVolume(.3);control.setMuted(true)
  check(control.volume===.3 && control.muted,"local gain and mute")
  control.select("speaker")
  check(control.busy,"switch pending")
  emit("cast_candidate",{request:0})
  check(player.state==="PLAYING","stale target cannot pause local")
  emit("cast_candidate",{request:1})
  check(player.state==="PAUSED","pause local at commit")
  check(python.calls[1][1][1]===42000,"handoff position")
  emit("output_error",{request:1,recovered:true})
  check(player.state==="PLAYING" && !control.castSelected,"failed target resumes local")
  control.select("speaker")
  emit("cast_candidate",{request:2})
  emit("output_selected",{request:2,deviceId:"speaker",name:"Speaker",active:true,paused:false,position:42000,volume:.2,muted:true})
  check(control.castSelected && player.source==="" && bridge._uri==="","release old local audio")
  emit("cast_status",{request:7,deviceId:"speaker",state:"PLAYING",position:43000,duration:180000,hasSource:true,volume:.4,muted:false})
  check(control.volume===.4 && control.status.position===43000,"remote status")
  control.setVolume(.2);check(python.calls[python.calls.length-1][1][0]==="volume","receiver volume command")
  emit("cast_status",{request:6,deviceId:"speaker",state:"PLAYING",position:1,volume:.5,muted:false})
  check(control.status.position===43000,"stale playback status rejected")
  emit("cast_status",{request:7,deviceId:"other",state:"PLAYING",position:1,volume:0})
  check(control.volume===.5,"unrelated output rejected")
  emit("cast_ended",{request:6});check(bridge.ends===0,"stale end ignored")
  emit("cast_ended",{request:7});check(bridge.ends===1,"natural Cast end reaches queue")
  control.select("local")
  emit("local_candidate",{request:3,uri:"file:///new.m4a",position:43000,active:true,paused:true})
  check(control.castSelected && player.source==="file:///new.m4a","wait for native decoder")
  control.finishLocal()
  check(!control.castSelected && !control.busy && player.state==="PAUSED","paused return preserved")
  check(player.position===43000 && bridge._uri==="file:///new.m4a","local seek and ownership")
  check(control.volume===.3 && control.muted,"retain local volume across Cast")
  control.select("speaker")
  bridge.preparing=true
  check(!control.busy,"new song cancels old output handoff")
  emit("output_selected",{request:4,deviceId:"speaker",name:"Late"})
  check(!control.castSelected,"late handoff cannot replace new source")
  bridge.preparing=false
  control.castSelected=true;control.deviceId="speaker"
  emit("cast_lost",{})
  check(control.disconnected && !control.status.hasSource && player.state==="PAUSED","loss never auto-plays locally")
  control.select("speaker");check(control.busy,"lost output can reconnect to same device")
  control.cancelSwitch()
  passed=true
 }
}
''')
            # Avoid an intentional same-name property/id binding in the harness.
            text=(root/'Harness.qml').read_text().replace('id: python','id: fakePython').replace('python: python','python: fakePython').replace('python.handlers','fakePython.handlers').replace('python.calls','fakePython.calls')
            (root/'Harness.qml').write_text(text)
            program='''import sys
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlEngine,QQmlComponent
from PyQt5.QtCore import QUrl
app=QGuiApplication([]);engine=QQmlEngine();warnings=[]
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
c=QQmlComponent(engine,QUrl.fromLocalFile(sys.argv[1]+'/Harness.qml'));obj=c.create()
assert obj is not None,[e.toString() for e in c.errors()]
assert obj.property('passed'),warnings
assert not warnings,warnings
'''
            result=subprocess.run([sys.executable,'-B','-c',program,str(root)],env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),text=True,capture_output=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)

    def test_complete_backend_loads_with_native_qt_audio_and_output_bindings(self):
        # Only the unavailable Sailfish/PyOtherSide boundary is replaced. Load the
        # complete production Backend/OutputControl with real QtMultimedia types.
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name in ('Backend.qml','OutputControl.qml','Queue.js','PublicLinks.js','Origin.js'):
                shutil.copy(ROOT/'qml'/name,root/name)
            source=(root/'Backend.qml').read_text().replace('import Sailfish.Silica 1.0\n','').replace('import io.thp.pyotherside 1.5\n','')
            (root/'Backend.qml').write_text(source)
            (root/'Python.qml').write_text('''import QtQuick 2.6
Item {
 objectName: "test-python-bridge"
 signal error(string message)
 function setHandler(name, callback) {}
 function addImportPath(path) {}
 function importModule(name, callback) {}
 function call(name, args) {}
 function call_sync(name, args) {}
}
''')
            script='''import sys
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlEngine,QQmlComponent
from PyQt5.QtCore import QUrl
app=QGuiApplication([]);engine=QQmlEngine();warnings=[]
engine.rootContext().setContextProperty('pythonImportPath','/test/python')
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
c=QQmlComponent(engine,QUrl.fromLocalFile(sys.argv[1]+'/Backend.qml'));obj=c.create()
assert obj is not None,[e.toString() for e in c.errors()]
assert not obj.property('castSelected')
assert not obj.property('outputBusy')
assert obj.property('outputVolume')==1
assert not warnings,warnings
from PyQt5.QtCore import QObject,QMetaObject
bridge=obj.findChild(QObject,'test-python-bridge')
notice=obj.findChild(QObject,'bridge-operation-notice')
assert bridge is not None and notice is not None
obj.setProperty('ready',True)
bridge.error.emit('private details must not enter the UI')
assert obj.property('errorMessage')=='An application operation failed. Try the action again.'
assert notice.property('running')
obj.setProperty('errorMessage','A later, different operation failed')
QMetaObject.invokeMethod(notice,'triggered')
assert obj.property('errorMessage')=='A later, different operation failed'
bridge.error.emit('synthetic failure')
QMetaObject.invokeMethod(notice,'triggered')
assert obj.property('errorMessage')==''
assert not warnings,warnings
'''
            result=subprocess.run([sys.executable,'-B','-c',script,str(root)],env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),text=True,capture_output=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)

    @unittest.skipUnless(shutil.which('node'), 'Node required for an ES5-only JS context')
    def test_inflight_cast_status_without_object_assign(self):
        import json
        from test_replay import qml_function
        source=qml_function('registerHandlers','qml/OutputControl.qml')
        script="""
const vm=require('node:vm'),assert=require('node:assert/strict');
const handlers={};
const state={castSelected:true,deviceId:'speaker',busy:true,disconnected:false,
 backend:{_playRequest:7,preparing:false},status:{state:'PAUSED',position:42000},
 python:{setHandler(name,callback){handlers[name]=callback}}};
vm.createContext(state);
vm.runInContext('Object.assign=undefined;',state);
vm.runInContext(SOURCE,state);state.registerHandlers();
handlers.cast_status({request:7,deviceId:'speaker',state:'PLAYING',position:1,volume:.4,muted:true});
assert.equal(state.status.position,42000);
assert.equal(state.status.state,'PAUSED');
assert.equal(state.status.volume,.4);assert.equal(state.status.muted,true);
""".replace('SOURCE',json.dumps(source))
        result=subprocess.run(['node','-e',script],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
