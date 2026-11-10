"""Rating writes stay associated with the selected song and account."""
import json
import subprocess
import unittest

from test_replay import NODE, qml_function


@unittest.skipUnless(NODE, "Node is needed for the QML JavaScript harness")
class RatingQmlTests(unittest.TestCase):
    def test_pending_failure_success_and_account_reset(self):
        functions = "\n".join(qml_function(name) for name in
                              ("ratingFor", "rateSong", "finishRating", "resetSongAccountState"))
        script = """
const assert = require('node:assert/strict'), vm = require('node:vm');
const calls = [];
const state = {canRateSongs: false, songRatings: {}, ratingAction: {}, _ratingRequest: 0, _songLibraryRequest: 0,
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
        assertions = """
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
"""
        result = subprocess.run(
            [NODE, "-e", script + "vm.runInContext(" + json.dumps(functions) + ", state);\n" + assertions],
            text=True, capture_output=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
