"""Rating writes stay associated with the selected song and account."""
import importlib.util
import json
import subprocess
import unittest

from test_replay import ROOT, NODE, qml_function


@unittest.skipUnless(NODE, "Node is needed for the QML JavaScript harness")
class RatingQmlTests(unittest.TestCase):
    def check_js(self, assertions):
        functions = "\n".join(qml_function(name) for name in
                              ("ratingFor", "loadRating", "forgetRatingLookup", "applySongRating", "applySongRatings", "rememberLikedRatings", "finishRatingLookup", "rateSong", "toggleCurrentSongRating", "finishRating", "resetSongAccountState"))
        script = """
const assert = require('node:assert/strict'), vm = require('node:vm');
const calls = [];
const fs=require('node:fs'),Queue=vm.createContext({});vm.runInContext(fs.readFileSync(process.argv[1],'utf8').replace('.pragma library',''),Queue);
const queue=[];
const state = {Queue,_queueSnapshot:[],currentSong:{},queueResults:{get count(){return queue.length},get:i=>queue[i],setProperty(i,k,v){queue[i][k]=v}},
 ratingLookups:{},_ratingLookupRequest:0,likedRevision:0,canRateSongs: false, songRatings: {}, ratingAction: {}, _ratingRequest: 0, _songLibraryRequest: 0,
               _albumLibraryRequest: 0, albumLibraryTarget: '',
               _playlistLibraryRequest: 0, playlistLibraryTarget: '', playlistLibraryControls: null,
               playlistLibraryFailed: false, _playlistLibraryChecked: false,
               _artistSubscriptionRequest: 0, artistSubscriptionTarget: null,
               _playlistCreateRequest: 0, playlistCreation: {}, _pendingCreatedPlaylists: [],
               _playlistSaveRequest: 0, playlistSave: {},
               _playlistEditRequest: 0, playlistEdit: {}, playlistEditor: null,
               _playlistRemoveRequest: 0, playlistRemove: {}, _removedPlaylistRows: {},
               _playlistMoveRequest: 0, playlistMove: {},
               _playlistDeleteRequest: 0, playlistDelete: {}, _deletedPlaylists: [],
               py: {call(name, args) { calls.push([name, Array.from(args)]); }}};
vm.createContext(state);
"""
        result = subprocess.run(
            [NODE, "-e", script + "vm.runInContext(" + json.dumps(functions) + ", state);\n" + assertions, str(ROOT / "qml/Queue.js")],
            text=True, capture_output=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_pending_failure_success_and_account_reset(self):
        self.check_js("""
const song = {videoId: 'abcdefghijk', playable: true, likeStatus: 'LIKE'};
const other = {videoId: '12345678901', playable: true};
state.rateSong(song, 'DISLIKE');
assert.equal(calls.length, 0);
state.canRateSongs = true;
state.rateSong(song, 'DISLIKE');
state.rateSong(other, 'LIKE');
assert.deepEqual(calls, [['felismusic.controller.rate_song', [song.videoId, 'DISLIKE', 1]]]);
assert.equal(state.ratingFor(song), 'LIKE');
state.finishRating({request: 1, videoId: other.videoId, rating: 'LIKE'}, false);
assert.equal(state.ratingAction.pending, true);
state.finishRating({request: 1, videoId: song.videoId}, true);
assert.equal(state.ratingAction.failed, true);
assert.equal(state.ratingFor(song), 'LIKE');
state.rateSong(song, 'INDIFFERENT');
state.finishRating({request: 2, videoId: song.videoId, rating: 'INDIFFERENT'}, false);
assert.equal(state.ratingFor(song), 'INDIFFERENT');
assert.equal(state.ratingFor({...song, likeStatus: 'UNKNOWN'}), 'INDIFFERENT');
assert.equal(state.ratingFor(other), 'UNKNOWN');
state.rateSong(song, 'LIKE');
state.resetSongAccountState();
state.finishRating({request: 3, videoId: song.videoId, rating: 'LIKE'}, false);
assert.deepEqual(Object.keys(state.songRatings), []);
""")

    def test_parallel_probes_fill_duplicates_without_refreshing_likes_or_touching_audio(self):
        self.check_js('''
state.canRateSongs=true;
const a={videoId:'abcdefghijk',playable:true,likeStatus:'UNKNOWN'};
const b={videoId:'12345678901',playable:true,likeStatus:'UNKNOWN'};
const first=Queue.snapshot([a])[0],duplicate=Queue.snapshot([a])[0];
state._queueSnapshot=[first,duplicate];state.currentSong=first;
queue.push({...first},{...duplicate});
state.position=42000;state.playing=false;state.selectedSongIndices=[1];
assert.equal(state.loadRating(a),true);const ra=state.ratingLookups[a.videoId].request;
assert.equal(state.loadRating(a),false);assert.equal(state.loadRating(b),true);
const rb=state.ratingLookups[b.videoId].request;
state.finishRatingLookup({request:rb,videoId:b.videoId,rating:'DISLIKE'},false);
state.finishRatingLookup({request:ra,videoId:a.videoId,rating:'LIKE'},false);
assert.equal(state.ratingFor(a),'LIKE');assert.equal(state.ratingFor(b),'DISLIKE');
assert.equal(first.likeStatus,'LIKE');assert.equal(duplicate.likeStatus,'LIKE');
assert.equal(state._queueSnapshot[0],first);assert.equal(state._queueSnapshot[1],duplicate);
assert.equal(queue[1].likeStatus,'LIKE');assert.equal(state.currentSong.likeStatus,'LIKE');
assert.equal(state.position,42000);assert.equal(state.playing,false);
assert.deepEqual(state.selectedSongIndices,[1]);assert.equal(state.likedRevision,0);
''')

    def test_probe_cannot_overwrite_a_write_even_after_failed_write_or_revisit(self):
        self.check_js('''
state.canRateSongs=true;
const a={videoId:'abcdefghijk',playable:true};
state.loadRating(a);const request=state.ratingLookups[a.videoId].request;
state.rateSong(a,'DISLIKE');
assert.equal(state.loadRating(a),false);
state.finishRating({request:state._ratingRequest,videoId:a.videoId,rating:'DISLIKE'},false);
state.finishRatingLookup({request,videoId:a.videoId,rating:'LIKE'},false);
assert.equal(state.ratingFor(a),'DISLIKE');assert.equal(state.likedRevision,1);
state.songRatings={};state.loadRating(a);const old=state.ratingLookups[a.videoId].request;
state.rateSong(a,'LIKE');state.finishRating({request:state._ratingRequest,videoId:a.videoId},true);
state.finishRatingLookup({request:old,videoId:a.videoId,rating:'LIKE'},false);
assert.equal(state.ratingFor(a),'UNKNOWN');assert.equal(state.likedRevision,1);
''')

    def test_failed_probe_keeps_unknown_allows_retry_and_rejects_old_account(self):
        self.check_js('''
state.canRateSongs=true;const a={videoId:'abcdefghijk',playable:true};
state.loadRating(a);let request=state.ratingLookups[a.videoId].request;
state.finishRatingLookup({request,videoId:a.videoId},true);
assert.equal(state.ratingFor(a),'UNKNOWN');assert.equal(state.ratingLookups[a.videoId].failed,true);
assert.equal(state.loadRating(a),false);assert.equal(state.loadRating(a,true),true);
request=state.ratingLookups[a.videoId].request;
state.resetSongAccountState();
state.finishRatingLookup({request,videoId:a.videoId,rating:'LIKE'},false);
assert.equal(state.ratingFor(a),'UNKNOWN');assert.equal(state.likedRevision,0);
''')

    def test_liked_refresh_accepts_external_change_but_not_a_page_older_than_write(self):
        self.check_js('''
state.canRateSongs=true;const a={videoId:'abcdefghijk',playable:true,likeStatus:'UNKNOWN'};
state.rateSong(a,'DISLIKE');state.finishRating({request:1,videoId:a.videoId,rating:'DISLIKE'},false);
state.rememberLikedRatings([{...a,likeStatus:'LIKE'}],0);
assert.equal(state.ratingFor(a),'DISLIKE');
state.loadRating({videoId:'12345678901',playable:true});const stale=state.ratingLookups['12345678901'].request;
state.rememberLikedRatings([{...a,likeStatus:'LIKE'},{videoId:'12345678901',likeStatus:'LIKE'}],1);
state.finishRatingLookup({request:stale,videoId:'12345678901',rating:'DISLIKE'},false);
assert.equal(state.ratingFor(a),'LIKE');assert.equal(state.ratingFor({videoId:'12345678901'}),'LIKE');
assert.equal(state.likedRevision,1);
''')

    def test_unsupported_known_and_invalid_rows_do_not_start_reads_or_writes(self):
        self.check_js('''
state.canRateSongs=true;
for(const kind of ['episode','album','profile']) {
 const row={kind,videoId:'abcdefghijk',playable:true};
 assert.equal(state.loadRating(row),false);state.rateSong(row,'LIKE');
}
assert.equal(state.loadRating({videoId:'wrong',playable:true}),false);
assert.equal(state.loadRating({videoId:'abcdefghijk',playable:true,likeStatus:'LIKE'}),false);
assert.equal(state.loadRating(null),false);state.rateSong(null,'LIKE');
assert.equal(calls.length,0);
''')
    @unittest.skipUnless(importlib.util.find_spec('PyQt5'), 'Qt 5 required')
    def test_real_qt_player_probe_binding_and_duplicate_role_updates(self):
        import os
        import sys
        functions = '\n'.join(qml_function(name) for name in (
            'ratingFor', 'loadRating', 'applySongRating', 'applySongRatings', 'finishRatingLookup'))
        qml = '''import QtQuick 2.6
import "Queue.js" as Queue
Item {
 property bool canRateSongs: false
 property var currentSong: ({})
 onCurrentSongChanged: loadRating(currentSong)
 onCanRateSongsChanged: {if (canRateSongs) loadRating(currentSong)}
 property var songRatings: ({})
 property var ratingLookups: ({})
 property var ratingAction: ({})
 property int _ratingLookupRequest: 0
 property var _queueSnapshot: []
 property var calls: []
 property bool passed: false
 readonly property bool heart: ratingFor(currentSong) === "LIKE"
 ListModel {id: queueResults}
 property var py: QtObject {function call(name,args) {calls.push([name,args])}}
 FUNCTIONS
 Component.onCompleted: {
  canRateSongs=true
  var row={videoId:"abcdefghijk",kind:"song",playable:true,likeStatus:"UNKNOWN"}
  _queueSnapshot=Queue.snapshot([row,row])
  queueResults.append(_queueSnapshot[0]);queueResults.append(_queueSnapshot[1])
  currentSong=_queueSnapshot[0]
  if (calls.length!==1) throw Error('Player did not schedule one probe')
  finishRatingLookup({request:_ratingLookupRequest,videoId:row.videoId,rating:"LIKE"},false)
  if (!heart || queueResults.get(1).likeStatus!=="LIKE") throw Error('Rating did not propagate')
  if (calls.length!==1) throw Error('Applying result recursively scheduled a probe')
  passed=true
 }
}'''.replace('FUNCTIONS',functions)
        script = '''import sys
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlEngine,QQmlComponent
app=QGuiApplication([]);engine=QQmlEngine();warnings=[]
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
c=QQmlComponent(engine);c.setData(sys.stdin.read().encode(),QUrl.fromLocalFile(sys.argv[1]))
obj=c.create();assert obj is not None,[e.toString() for e in c.errors()]
app.processEvents();assert obj.property('passed'),warnings
assert not warnings,warnings
'''
        result = subprocess.run([sys.executable,'-c',script,str(ROOT/'qml/rating-probe.qml')],
                                input=qml, text=True, capture_output=True,
                                env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_uploaded_song_supports_lookup_and_all_three_rating_states(self):
        self.check_js("""
state.canRateSongs=true;
const upload={kind:'upload_song',videoId:'abcdefghijk',playable:true,likeStatus:'UNKNOWN'};
assert.equal(state.loadRating(upload),true);
state.finishRatingLookup({request:state._ratingLookupRequest,videoId:upload.videoId,rating:'LIKE'},false);
assert.equal(state.ratingFor(upload),'LIKE');
for(const rating of ['DISLIKE','INDIFFERENT','LIKE']) {
 state.rateSong(upload,rating);
 assert.equal(calls.at(-1)[0],'felismusic.controller.rate_song');
 assert.deepEqual(calls.at(-1)[1],[upload.videoId,rating,state._ratingRequest]);
 state.finishRating({request:state._ratingRequest,videoId:upload.videoId,rating},false);
 assert.equal(state.ratingFor(upload),rating);
}
assert.equal(state.likedRevision,3);
""")
        source=(ROOT/'qml/pages/TrackInfoPage.qml').read_text()
        self.assertIn('visible: page.ratingSupported && backend.canRateSongs',source)
        self.assertIn('readonly property bool librarySupported: ["upload_song", "episode"].indexOf(information.kind) < 0',source)

    def test_player_toggle_all_six_transitions_are_confirmed_and_update_duplicate_hearts(self):
        self.check_js('''
state.canRateSongs=true;
const transitions=[['INDIFFERENT','LIKE','LIKE'],['INDIFFERENT','DISLIKE','DISLIKE'],
 ['LIKE','LIKE','INDIFFERENT'],['LIKE','DISLIKE','DISLIKE'],
 ['DISLIKE','LIKE','LIKE'],['DISLIKE','DISLIKE','INDIFFERENT']];
for(const [before,wanted,after] of transitions) {
 state.songRatings={};state.ratingAction={};queue.length=0;
 const song={videoId:'abcdefghijk',kind:'song',playable:true,likeStatus:before};
 state.currentSong=Queue.snapshot([song])[0];state._queueSnapshot=Queue.snapshot([song,song]);
 queue.push({...song},{...song});
 const count=calls.length;
 state.toggleCurrentSongRating(wanted);state.toggleCurrentSongRating(wanted);
 assert.equal(calls.length,count+1);
 assert.deepEqual(calls.at(-1)[1],[song.videoId,after,state._ratingRequest]);
 assert.equal(state.ratingFor(state.currentSong),before,'no premature success');
 state.finishRating({request:state._ratingRequest,videoId:song.videoId,rating:after},false);
 assert.equal(state.ratingFor(state.currentSong),after);
 for(const row of [...queue,...state._queueSnapshot]) {
  assert.equal(row.likeStatus,after);assert.equal(state.ratingFor(row)==='LIKE',after==='LIKE');
 }
}
''')

    def test_player_toggle_keeps_original_target_across_skip_and_rejects_stale_reply(self):
        self.check_js('''
state.canRateSongs=true;
const a={videoId:'abcdefghijk',kind:'song',playable:true,likeStatus:'INDIFFERENT'};
const b={videoId:'12345678901',kind:'song',playable:true,likeStatus:'DISLIKE'};
queue.push({...a},{...a},{...b});state._queueSnapshot=Queue.snapshot([a,a,b]);state.currentSong={...a};
state.toggleCurrentSongRating('LIKE');const request=state._ratingRequest;
state.currentSong={...b};state.position=42000;state.playing=true;
state.toggleCurrentSongRating('LIKE');assert.equal(calls.length,1);
state.finishRating({request:request-1,videoId:a.videoId,rating:'LIKE'},false);
state.finishRating({request,videoId:b.videoId,rating:'LIKE'},false);
assert.equal(state.ratingAction.pending,true);assert.equal(queue[0].likeStatus,'INDIFFERENT');
state.finishRating({request,videoId:a.videoId,rating:'LIKE'},false);
assert.equal(state.currentSong.videoId,b.videoId);assert.equal(state.currentSong.likeStatus,'DISLIKE');
assert.equal(queue[0].likeStatus,'LIKE');assert.equal(queue[1].likeStatus,'LIKE');
assert.equal(queue[2].likeStatus,'DISLIKE');assert.equal(state.position,42000);assert.equal(state.playing,true);
state.toggleCurrentSongRating('DISLIKE');assert.equal(calls.at(-1)[1][1],'INDIFFERENT');
state.finishRating({request:state._ratingRequest,videoId:b.videoId},true);
assert.equal(state.currentSong.likeStatus,'DISLIKE');assert.equal(state.ratingAction.failed,true);
state.toggleCurrentSongRating('DISLIKE');assert.equal(calls.at(-1)[1][1],'INDIFFERENT');
''')

    def test_player_toggle_unknown_unsupported_and_signed_out_do_not_write(self):
        self.check_js('''
state.canRateSongs=true;
for(const song of [{},null,{videoId:'abcdefghijk',playable:false,likeStatus:'LIKE'},
 {kind:'episode',videoId:'abcdefghijk',playable:true,likeStatus:'LIKE'},
 {videoId:'abcdefghijk',playable:true,likeStatus:'UNKNOWN'}]) {
 state.currentSong=song;state.toggleCurrentSongRating('LIKE');
}
state.currentSong={videoId:'abcdefghijk',playable:true,likeStatus:'LIKE'};
state.toggleCurrentSongRating('UNKNOWN');state.canRateSongs=false;state.toggleCurrentSongRating('LIKE');
assert.equal(calls.length,0);
''')
