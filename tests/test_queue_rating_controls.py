"""Production Queue transport and heart bindings with small host Silica wrappers."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_replay import ROOT, qml_function


@unittest.skipUnless(importlib.util.find_spec('PyQt5'), 'Qt5 bindings required')
class QueueRatingControlsTests(unittest.TestCase):
    def run_qml(self, body, translated=False):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);silica=root/'Sailfish/Silica';silica.mkdir(parents=True)
            controls={
                'IconButton':'''MouseArea {
 width:Theme.itemSizeMedium;height:Theme.itemSizeMedium
 property alias icon: glyph
 Icon {id:glyph}
}''',
                'Icon':'Item {property url source;property color color:"white"}',
                'Label':'Text {property int truncationMode:0}',
                'TruncationMode':'QtObject {enum Values {Fade=1}}',
                'Theme':'''QtObject {
 property real itemSizeMedium:100;property real iconSizeMedium:64;property real paddingMedium:12;property real paddingSmall:8
 property real horizontalPageMargin:24;property real fontSizeExtraSmall:20
 property color highlightColor:"cyan";property color primaryColor:"white";property color secondaryColor:"#b3b3b3"
}''',
            }
            qmldir='module Sailfish.Silica\n'
            for name,code in controls.items():
                singleton=name in ('Theme','TruncationMode')
                qmldir+=('singleton ' if singleton else '')+name+' 1.0 '+name+'.qml\n'
                (silica/(name+'.qml')).write_text(('pragma Singleton\n' if singleton else '')+'import QtQuick 2.6\nimport Sailfish.Silica 1.0\n'+code)
            (silica/'qmldir').write_text(qmldir)
            for name in ('TransportControls.qml','SoundButton.qml','SongTitle.qml','Queue.js'):
                shutil.copy(ROOT/'qml'/name,root/name)
            shutil.copytree(ROOT/'qml/images',root/'images')
            functions='\n'.join(qml_function(name) for name in (
                'ratingFor','forgetRatingLookup','applySongRating','applySongRatings',
                'rateSong','toggleCurrentSongRating','finishRating'))
            qml='''import QtQuick 2.6
import Sailfish.Silica 1.0
import "Queue.js" as Queue
Item {
 id: bridge;width:930;height:500
 property bool passed:false
 property bool ready:true
 property bool canRateSongs:true
 property int queueIndex:0
 property bool canNext:true
 property bool playing:false
 property bool waitingForRadio:false
 property bool waitingForSource:false
 property bool preparing:false
 property bool outputBusy:false
 property var currentSong:({})
 property var songRatings:({})
 property var ratingAction:({})
 property var ratingLookups:({})
 property int _ratingRequest:0
 property int likedRevision:0
 property var _queueSnapshot:[]
 property var calls:[]
 property QtObject outputs:QtObject {
  property bool muted:false;property bool busy:false;property bool disconnected:false
  function setMuted(value){muted=value}
 }
 function soundControlsRequested(){calls.push('sound')}
 function previous(){calls.push('previous')}
 function togglePlayback(){calls.push('play')}
 function next(){calls.push('next')}
 function stop(){calls.push('stop')}
 property var py:QtObject {function call(name,args){bridge.calls.push([name,args])}}
 ListModel {id:queueResults}
 FUNCTIONS
 function check(ok,message){if(!ok)throw Error(message)}
 function transportButtons() {
  var result=[]
  for(var i=0;i<transport.children.length;i++)
   if(transport.children[i].objectName.indexOf('queue-')===0)result.push(transport.children[i])
  return result
 }
 function setupSong(status) {
  songRatings={};ratingAction={};queueResults.clear()
  var song={videoId:'abcdefghijk',kind:'song',playable:true,title:'Test',likeStatus:status}
  _queueSnapshot=Queue.snapshot([song,song]);currentSong=Queue.snapshot([song])[0]
  queueResults.append(_queueSnapshot[0]);queueResults.append(_queueSnapshot[1])
 }
 TransportControls {id:transport;anchors.horizontalCenter:parent.horizontalCenter;backend:bridge}
 Column {
  y:120;width:parent.width
  Repeater {
   id:hearts;model:queueResults
   SongTitle {
    width:parent.width;text:model.title
    liked:bridge.ratingFor({kind:model.kind,videoId:model.videoId,likeStatus:model.likeStatus})==='LIKE'
   }
  }
 }
 BODY
}'''.replace('FUNCTIONS',functions).replace('BODY',body)
            (root/'Harness.qml').write_text(qml)
            args=[]
            if translated:
                subprocess.run(['lrelease6',str(ROOT/'translations/harbour-felismusic-cs.ts'),'-qm',str(root/'cs.qm')],check=True,capture_output=True)
                args=[str(root/'cs.qm')]
            script='''import sys
from PyQt5.QtCore import QUrl,QElapsedTimer,QTranslator
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQuick import QQuickItem,QQuickWindow
from PyQt5.QtQml import QQmlComponent,QQmlEngine
app=QGuiApplication([]);engine=QQmlEngine();engine.addImportPath(sys.argv[1]);warnings=[]
translator=QTranslator()
if len(sys.argv)>2:
 assert translator.load(sys.argv[2]);app.installTranslator(translator)
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
c=QQmlComponent(engine,QUrl.fromLocalFile(sys.argv[1]+'/Harness.qml'));obj=c.create()
assert obj is not None,[e.toString() for e in c.errors()]
from PyQt5.QtQuick import QQuickWindow
window=QQuickWindow();window.resize(930,500);obj.setParentItem(window.contentItem());window.show()
clock=QElapsedTimer();clock.start()
while not obj.property('passed') and clock.elapsed()<2000:app.processEvents()
assert obj.property('passed'),warnings
assert not warnings,warnings
'''
            result=subprocess.run([sys.executable,'-B','-c',script,str(root)]+args,
                env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software'),
                text=True,capture_output=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stderr)

    def test_single_row_order_and_width_in_portrait_landscape_and_small_viewports(self):
        self.run_qml('''
 Timer {
  interval:20;running:true;repeat:true;property int phase:0
  onTriggered:{
   if(phase%2===0)bridge.width=[360,480,930,1600][phase/2]
   else {
    var names=['queue-sound','queue-like','queue-previous','queue-play-pause','queue-next','queue-stop','queue-dislike']
    var buttons=transportButtons()
    check(buttons.length===7,'one row with seven buttons')
    for(var i=0;i<buttons.length;i++) {
     check(buttons[i].objectName===names[i],'GIMP order')
     check(buttons[i].y===0 && buttons[i].height===100,'existing transport height')
     check(buttons[i].width>=36 && buttons[i].width<=100,'usable bounded width')
     check(buttons[i].icon.width<=buttons[i].width,'icon fits its touch area')
     if(i)check(buttons[i].x>=buttons[i-1].x+buttons[i-1].width,'no overlap')
    }
    check(transport.x>=24-0.1 && transport.x+transport.width<=bridge.width-24+0.1,'within viewport margins '+[bridge.width,transport.x,transport.width,transport.buttonWidth,transport.spacing,buttons.map(function(b){return b.width})])
   }
   phase++;if(phase===8){stop();passed=true}
  }
 }
''')

    def test_buttons_and_both_duplicate_hearts_follow_confirmed_rating_and_menu_write(self):
        self.run_qml('''
 Timer {
  interval:20;running:true;repeat:true;property int phase:0
  onTriggered:{
   var buttons=transportButtons()
   var like=buttons[1],dislike=buttons[6]
   if(phase===0)setupSong('INDIFFERENT')
   if(phase===1){
    check(like.enabled && dislike.enabled,'rating is ready')
    check(like.icon.color.toString()==='#b3b3b3' && dislike.icon.color.toString()==='#b3b3b3','neutral ratings use the secondary color')
    like.clicked(null)
    check(!like.enabled && !dislike.enabled,'pending blocks both controls')
    check(!hearts.itemAt(0).liked && !hearts.itemAt(1).liked,'no premature hearts')
    finishRating({request:_ratingRequest,videoId:currentSong.videoId,rating:'LIKE'},false)
   }
   if(phase===2){
    check(hearts.itemAt(0).liked && hearts.itemAt(1).liked,'both hearts after LIKE')
    check(like.icon.color.toString()==='#00ffff' && dislike.icon.color.toString()==='#b3b3b3','LIKE exclusive')
    like.clicked(null);check(calls[calls.length-1][1][1]==='INDIFFERENT','active button clears rating')
    finishRating({request:_ratingRequest,videoId:currentSong.videoId,rating:'INDIFFERENT'},false)
   }
   if(phase===3){
    check(!hearts.itemAt(0).liked && !hearts.itemAt(1).liked,'clear removes duplicate hearts')
    // Same backend entry used by the original Info actions.
    rateSong(currentSong,'DISLIKE');finishRating({request:_ratingRequest,videoId:currentSong.videoId,rating:'DISLIKE'},false)
   }
   if(phase===4){
    check(dislike.icon.color.toString()==='#00ffff' && like.icon.color.toString()==='#b3b3b3','Info updates buttons')
    dislike.clicked(null);finishRating({request:_ratingRequest,videoId:currentSong.videoId},true)
   }
   if(phase===5){
    check(dislike.enabled && dislike.icon.color.toString()==='#00ffff','failure keeps confirmed state')
    setupSong('UNKNOWN');check(!like.enabled && !dislike.enabled,'unknown cannot masquerade as neutral')
    setupSong('LIKE');canRateSongs=false;check(!like.enabled && !dislike.enabled,'signed out')
    stop();passed=true
   }
   phase++
  }
 }
''')

    def test_original_transport_and_sound_clicks_are_unchanged(self):
        self.run_qml('''
 Timer {
  interval:20;running:true
  onTriggered:{
   var buttons=transportButtons()
   check(buttons[0].icon.color.toString()==='#b3b3b3','queue sound uses the secondary color')
   for(var i=0;i<buttons.length;i++)if(i!==1 && i!==6)buttons[i].clicked(null)
   check(JSON.stringify(calls)===JSON.stringify(['sound','previous','play','next','stop']),'original transport calls')
   preparing=true;check(!buttons[3].enabled,'play preparation guard')
   preparing=false;outputBusy=true;check(!buttons[3].enabled,'Cast switch guard')
   canNext=false;check(!buttons[4].enabled,'next guard')
   stop();passed=true
  }
 }
''')
