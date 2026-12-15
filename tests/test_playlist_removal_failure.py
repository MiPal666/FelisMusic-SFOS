"""Failed/ambiguous removals preserve selected occurrences; no live account needed."""
from contextlib import contextmanager
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from test_replay import ROOT, qml_function
sys.path.insert(0, str(ROOT / 'python'))
from felismusic.controller import Controller

A = 'abcdefghijk'
ITEMS = [dict(videoId=A,setVideoId='first'), dict(videoId=A,setVideoId='second')]


class RemovalTransportTests(unittest.TestCase):
    def check_failure(self, stage):
        with tempfile.TemporaryDirectory() as temp:
            events=[];api=Mock();server=[dict(x) for x in ITEMS]
            api.get_playlist.side_effect=lambda *a,**kw: dict(owned=True,id='PLmine',tracks=list(server))
            if stage=='read':
                api.get_playlist.side_effect=TimeoutError('PRIVATE_READ_RESPONSE')
            elif stage=='status':
                api.remove_playlist_items.return_value={'status':'STATUS_FAILED'}
            else:
                def write(*args):
                    if stage=='applied_timeout':server.clear()
                    raise TimeoutError('PRIVATE_WRITE_RESPONSE')
                api.remove_playlist_items.side_effect=write
            @contextmanager
            def context(**kwargs):yield api
            store=SimpleNamespace(api=context,cancel_import=lambda:None,path=Path(temp)/'session')
            store.has_saved = store.path.exists
            c=Controller(lambda event,data:events.append((event,data)),store=store,cache=Path(temp)/'cache')
            try:
                c.remove_playlist_songs('PLmine',ITEMS,1)
                for thread in list(c._threads):
                    thread.join(2);self.assertFalse(thread.is_alive())
                expected='read_error' if stage=='read' else 'uncertain'
                self.assertEqual(events,[('playlist_remove_result',dict(request=1,playlistId='PLmine',outcome=expected))])
                self.assertEqual(api.remove_playlist_items.call_count,0 if stage=='read' else 1)
                if stage=='applied_timeout':self.assertEqual(server,[])
                else:self.assertEqual(server,ITEMS)
            finally:c.shutdown()

    def test_read_failure_does_not_attempt_write(self):self.check_failure('read')
    def test_failed_status_does_not_claim_removal(self):self.check_failure('status')
    def test_timeout_before_apply_does_not_retry_or_claim_success(self):self.check_failure('timeout')
    def test_timeout_after_apply_is_still_uncertain_and_never_retries(self):self.check_failure('applied_timeout')


@unittest.skipUnless(importlib.util.find_spec('PyQt5'), 'Qt 5 required')
class RemovalSelectionTests(unittest.TestCase):
    def test_real_qt_pending_failure_success_refresh_and_cancel(self):
        page_source=(ROOT/'qml/pages/PlaylistPage.qml').read_text()
        properties=[]
        for name in ('selectionReady','selectionActionsReady'):
            properties.append(re.search(r'    readonly property bool '+name+r': .*?(?=\n    (?:readonly|//))',page_source,re.S).group())
        changed=re.search(r'    onSelectionReadyChanged: \{.*?^    }',page_source,re.M|re.S).group()
        connections=re.search(r'    Connections \{\n        target: backend.playlistSongs\n.*?^    }',page_source,re.M|re.S).group()
        functions='\n'.join(qml_function(name) for name in ('playlistSnapshot','refreshPlaylistViewItems','canRemovePlaylistSongs','removePlaylistSongs','finishPlaylistRemoval'))
        template='''import QtQuick 2.6
Item {
 id: page
 property int request: 1
 property bool finitePlaylist: true
 property bool selectingSongs: false
 property var selectedSongIndices: []
 property int selectionSaveRequest: -1
 property bool passed: false
 property var moveState: backend.playlistMove
 property var removal: backend.playlistRemove
 property var removeRemorse: QtObject {property bool active: false}
 property QtObject backend: QtObject {
  property bool canRateSongs: true
  property bool ready: true
  property bool playlistLoaded: true
  property bool playlistBusy: false
  property bool playlistHasMore: false
  property bool playlistDynamic: false
  property string playlistError: ""
  property bool mixBusy: false
  property int _playlistRequest: 1
  property string _playlistLibraryId: "PLmine"
  property int _playlistRemoveRequest: 0
  property var playlistEditor: ({})
  property var playlistHeader: ({})
  property var playlistRemove: ({})
  property var playlistMove: ({})
  property var playlistDelete: ({})
  property var playlistSave: ({})
  property var _removedPlaylistRows: ({})
  property string queueSourceId: "PLmine"
  property int position: 42000
  property bool playing: true
  property var py: QtObject {function call(name,args) {backend.calls.push([name,args])}}
  property var calls: []
  property var playlistResults: playlistRows
  property var playlistSongs: playlistRows
  property var playlistViewItems: []
  FUNCTIONS
 }
 ListModel {id: playlistRows}
 PROPERTIES
 CHANGED
 CLEAR
 CONNECTIONS
 function begin() {
  playlistRows.append({playlistVideoId:"abcdefghijk",videoId:"abcdefghijk",setVideoId:"first",playable:true})
  playlistRows.append({playlistVideoId:"abcdefghijk",videoId:"abcdefghijk",setVideoId:"second",playable:true})
  backend.refreshPlaylistViewItems()
  selectingSongs=true
  selectedSongIndices=[0,1]
  backend.removePlaylistSongs(request,[{videoId:"abcdefghijk",setVideoId:"first"},{videoId:"abcdefghijk",setVideoId:"second"}])
  if (!selectingSongs || selectedSongIndices.length!==2 || selectionActionsReady)
   throw Error('Pending operation lost selection or left actions enabled')
 }
 Component.onCompleted: {
  begin()
  TEST
  if (backend.position!==42000 || !backend.playing) throw Error('Removal changed playback')
  passed=true
 }
}'''.replace('FUNCTIONS',functions).replace('PROPERTIES','\n'.join(properties)).replace('CHANGED',changed).replace('CLEAR',qml_function('clearSongSelection','qml/pages/PlaylistPage.qml')).replace('CONNECTIONS',connections)
        cases={
            'read_error': '''var chosen=selectedSongIndices;backend.finishPlaylistRemoval({request:1,playlistId:'PLmine',outcome:'read_error'});
 if (!selectingSongs || selectedSongIndices!==chosen || playlistRows.count!==2 || !selectionActionsReady) throw Error('Failure lost selected occurrences')
 if (!backend.canRemovePlaylistSongs(request,[{videoId:'abcdefghijk',setVideoId:'second'}])) throw Error('Verified read failure cannot be retried')''',
            'uncertain': '''var chosen=selectedSongIndices;backend.finishPlaylistRemoval({request:1,playlistId:'PLmine',outcome:'uncertain'});
 if (!selectingSongs || selectedSongIndices!==chosen || playlistRows.count!==2 || !selectionActionsReady) throw Error('Uncertain result lost selection')
 backend.removePlaylistSongs(request,[{videoId:'abcdefghijk',setVideoId:'second'}]);
 if (backend.calls.length!==1) throw Error('Ambiguous write was repeated')''',
            'removed': '''backend.finishPlaylistRemoval({request:1,playlistId:'PLmine',outcome:'removed'});
 if (selectingSongs || selectedSongIndices.length || playlistRows.count) throw Error('Success retained stale selection')''',
            'stale': '''backend.finishPlaylistRemoval({request:0,playlistId:'PLmine',outcome:'removed'});
 backend.finishPlaylistRemoval({request:1,playlistId:'PLother',outcome:'removed'});
 if (!selectingSongs || selectedSongIndices.length!==2 || playlistRows.count!==2 || !backend.playlistRemove.pending) throw Error('Stale result applied')''',
            'refresh': '''backend._playlistRequest=2;playlistRows.clear();
 backend.finishPlaylistRemoval({request:1,playlistId:'PLmine',outcome:'uncertain'});
 if (selectingSongs || selectedSongIndices.length) throw Error('Refresh kept invalid indices')''',
            'cancel': '''clearSongSelection();backend.finishPlaylistRemoval({request:1,playlistId:'PLmine',outcome:'read_error'});
 if (selectingSongs || selectedSongIndices.length) throw Error('Failure restored cancelled selection')''',
            'logout': '''backend.canRateSongs=false;
 if (selectingSongs || selectedSongIndices.length) throw Error('Account change retained old selection')'''
        }
        script='''import sys
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlComponent,QQmlEngine
app=QGuiApplication([]);engine=QQmlEngine();warnings=[]
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
c=QQmlComponent(engine);c.setData(sys.stdin.read().encode(),QUrl('file:///tmp/removal-selection.qml'))
p=c.create();assert p is not None,[e.toString() for e in c.errors()]
app.processEvents();assert p.property('passed'),warnings
assert not warnings,warnings
'''
        for case,body in cases.items():
            with self.subTest(case=case):
                result=subprocess.run([sys.executable,'-c',script],input=template.replace('TEST',body),
                    capture_output=True,text=True,env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),timeout=15)
                self.assertEqual(result.returncode,0,result.stderr)
