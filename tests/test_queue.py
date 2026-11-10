"""Run the actual QML queue helper in a host JS engine; Node is not a phone dependency."""

from pathlib import Path
import shutil
import subprocess
import unittest


QUEUE = Path(__file__).resolve().parents[1] / "qml/Queue.js"
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "Node is needed on the test host for the QML JavaScript helper")
class QueueTests(unittest.TestCase):
    def check_js(self, assertions):
        setup = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const q = vm.createContext({});
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8').replace(/^\.pragma library\s*\n/, ''), q);
const songs = q.snapshot([
    {videoId: 'ojvldIzbaMo', title: 'First'},
    {videoId: '', title: 'Deleted', playable: false},
    {videoId: 'abcdefghijk', title: 'Blocked', playable: false},
    {videoId: 'ojvldIzbaMo', title: 'First again'},
    {videoId: '12345678901', title: 'Last'},
]);
'''
        result = subprocess.run([NODE, "-e", setup + assertions, str(QUEUE)],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_playlist_refresh_cannot_mutate_the_queue(self):
        self.check_js('''
const original = [{videoId: 'ojvldIzbaMo', title: 'Keep', thumbnail: 'cover'}];
const copy = q.snapshot(original);
original[0].title = 'Changed';
original.splice(0, 1);
assert.equal(copy[0].title, 'Keep');
assert.equal(copy[0].thumbnail, 'cover');
assert.equal(copy[0].playable, true);
''')

    def test_duplicate_ids_remain_distinct_queue_positions(self):
        self.check_js('''
assert.equal(songs.length, 5);
assert.equal(songs[0].videoId, songs[3].videoId);
assert.equal(q.adjacent(songs, 0, 1), 3);
assert.equal(q.adjacent(songs, 3, 1), 4);
''')

    def test_previous_and_next_skip_unavailable_rows(self):
        self.check_js('''
assert.equal(q.adjacent(songs, 0, 1), 3);
assert.equal(q.adjacent(songs, 3, -1), 0);
assert.equal(q.playableAt(songs, 1), false);
assert.equal(q.playableAt(songs, 2), false);
''')

    def test_end_of_media_advances_only_the_armed_current_source(self):
        self.check_js('''
assert.equal(q.afterEnd(songs, 0, true, 'file:///current.m4a', 'file:///current.m4a'), 3);
assert.equal(q.afterEnd(songs, 0, false, 'file:///current.m4a', 'file:///current.m4a'), -1);
assert.equal(q.afterEnd(songs, 0, true, 'file:///old.m4a', 'file:///new.m4a'), -1);
assert.equal(q.afterEnd(songs, 0, true, '', ''), -1);
''')

    def test_end_of_queue_does_not_wrap_or_restart(self):
        self.check_js('''
assert.equal(q.adjacent(songs, 4, 1), -1);
assert.equal(q.afterEnd(songs, 4, true, 'file:///last', 'file:///last'), -1);
assert.equal(q.adjacent(songs, 0, -1), -1);
''')

    def test_empty_and_invalid_selection_cannot_start_playback(self):
        self.check_js('''
assert.equal(q.playableAt([], 0), false);
assert.equal(q.playableAt(songs, -1), false);
assert.equal(q.playableAt(songs, 0.5), false);
assert.equal(q.playableAt(songs, 99), false);
assert.equal(q.snapshot([{videoId: 'invalid'}])[0].playable, false);
assert.equal(q.adjacent(songs, 0, 0), -1);
''')

    def test_shuffle_visits_each_playable_position_once_including_duplicate_ids(self):
        self.check_js('''
const order = q.makeOrder(songs, 3, true, () => 0);
assert.equal(order[0], 3);
assert.equal(JSON.stringify(order), '[3,4,0]');
assert.equal(new Set(order).size, 3);
assert.equal(JSON.stringify(Array.from(order).sort((a,b) => a-b)), '[0,3,4]');
assert.equal(songs[0].videoId, songs[3].videoId);
''')

    def test_previous_retraces_shuffle_without_drawing_new_random_values(self):
        self.check_js('''
let draws = 0;
const order = q.makeOrder(songs, 0, true, () => { ++draws; return 0; });
const before = JSON.stringify(order);
let current = order[0];
for (let i = 1; i < order.length; ++i) current = q.step(order, current, 1, false);
for (let i = 1; i < order.length; ++i) current = q.step(order, current, -1, false);
assert.equal(current, order[0]);
assert.equal(draws, 1);
assert.equal(JSON.stringify(order), before);
''')

    def test_repeat_queue_wraps_only_when_enabled(self):
        self.check_js('''
const order = q.makeOrder(songs, 0, true, () => 0);
const last = order[order.length - 1];
assert.equal(q.step(order, last, 1, false), -1);
assert.equal(q.step(order, last, 1, true), order[0]);
assert.equal(q.step(order, order[0], -1, true), last);
assert.equal(q.afterEnd(songs, last, true, 'file:///current', 'file:///current', order, 1), order[0]);
assert.equal(q.afterEnd(songs, last, true, 'file:///current', 'file:///current', order, 0), -1);
''')

    def test_repeat_song_does_not_trap_manual_next_or_revive_stopped_sources(self):
        self.check_js('''
const order = q.makeOrder(songs, 0, false);
assert.equal(q.afterEnd(songs, 0, true, 'file:///a', 'file:///a', order, 2), 0);
assert.equal(q.step(order, 0, 1, false), 3);
for (const mode of [0,1,2]) {
    assert.equal(q.afterEnd(songs, 0, false, 'file:///a', 'file:///a', order, mode), -1);
    assert.equal(q.afterEnd(songs, 0, true, 'file:///old', 'file:///new', order, mode), -1);
}
''')

    def test_display_order_maps_shuffle_rows_to_original_positions(self):
        self.check_js('''
const order = q.makeOrder(songs, 3, true, () => 0);
assert.equal(JSON.stringify(q.displayOrder(songs, order, true)), '[3,4,0,1,2]');
assert.equal(JSON.stringify(q.displayOrder(songs, order, false)), '[0,1,2,3,4]');
assert.equal(songs[order[0]].title, 'First again');
assert.equal(songs[order[2]].title, 'First');
''')

    def test_disabling_shuffle_restores_original_order_without_changing_current(self):
        self.check_js('''
const current = 3;
const order = q.makeOrder(songs, current, false);
assert.equal(JSON.stringify(order), '[0,3,4]');
assert.equal(q.step(order, current, 1, false), 4);
assert.equal(q.step(order, current, -1, false), 0);
assert.equal(songs[current].title, 'First again');
''')

    def test_single_song_repeat_and_empty_queue(self):
        self.check_js('''
const one = q.snapshot([{videoId: 'ojvldIzbaMo'}]);
const order = q.makeOrder(one, 0, true);
assert.equal(JSON.stringify(order), '[0]');
assert.equal(q.afterEnd(one, 0, true, 'file:///a', 'file:///a', order, 0), -1);
assert.equal(q.afterEnd(one, 0, true, 'file:///a', 'file:///a', order, 1), 0);
assert.equal(q.afterEnd(one, 0, true, 'file:///a', 'file:///a', order, 2), 0);
assert.equal(JSON.stringify(q.makeOrder([], -1, true)), '[]');
assert.equal(q.step([], -1, 1, true), -1);
''')

    def test_enqueue_next_inserts_after_current_without_mutating_source(self):
        self.check_js('''
const before = JSON.stringify(songs);
const order = q.makeOrder(songs, 3, false);
const updated = q.insertSong(songs, order, 3,
    {videoId: 'abcdefghijk', title: 'Inserted', thumbnail: 'cover'}, true, false);
assert.equal(JSON.stringify(songs), before);
assert.equal(JSON.stringify(order), '[0,3,4]');
assert.equal(updated.current, 3);
assert.equal(updated.songs[3].title, 'First again');
assert.equal(updated.songs[4].title, 'Inserted');
assert.equal(updated.songs[4].thumbnail, 'cover');
assert.equal(updated.songs[5].title, 'Last');
assert.equal(JSON.stringify(updated.order), '[0,3,4,5]');
''')

    def test_enqueue_append_retains_duplicates_and_skips_unavailable_rows(self):
        self.check_js('''
const updated = q.insertSong(songs, q.makeOrder(songs, 0, false), 0,
                            songs[0], false, false);
assert.equal(updated.songs.length, 6);
assert.equal(updated.songs[5].videoId, songs[0].videoId);
assert.equal(updated.current, 0);
assert.equal(JSON.stringify(updated.order), '[0,3,4,5]');
assert.equal(q.step(updated.order, 4, 1, false), 5);
assert.equal(q.step(updated.order, 5, 1, true), 0);
''')

    def test_enqueue_shuffle_next_preserves_permutation_and_previous_history(self):
        self.check_js('''
const order = [4,3,0];
const updated = q.insertSong(songs, order, 3,
                           {videoId: 'abcdefghijk', title: 'New'}, true, true);
assert.equal(JSON.stringify(order), '[4,3,0]');
assert.equal(JSON.stringify(updated.order), '[5,3,4,0]');
assert.equal(updated.songs[q.step(updated.order, 3, -1, false)].title, 'Last');
assert.equal(updated.songs[q.step(updated.order, 3, 1, false)].title, 'New');
assert.equal(q.step(updated.order, 4, 1, false), 0);
assert.equal(JSON.stringify(q.makeOrder(updated.songs, 3, false)), '[0,3,4,5]');
assert.equal(new Set(updated.order).size, 4);
''')

    def test_enqueue_shuffle_append_is_last_in_play_order(self):
        self.check_js('''
const updated = q.insertSong(songs, [4,3,0], 3,
                           {videoId: 'abcdefghijk', title: 'New'}, false, true);
assert.equal(JSON.stringify(updated.order), '[4,3,0,5]');
assert.equal(updated.songs[updated.order[3]].title, 'New');
assert.equal(q.step(updated.order, 0, 1, false), 5);
''')

    def test_enqueue_empty_queue_selects_first_and_rejects_invalid_tracks(self):
        self.check_js('''
for (const next of [true, false]) {
    for (const shuffle of [true, false]) {
        const updated = q.insertSong([], [], -1, songs[0], next, shuffle);
        assert.equal(updated.current, 0);
        assert.equal(JSON.stringify(updated.order), '[0]');
        assert.equal(updated.songs[0].title, 'First');
    }
}
for (const bad of [{videoId: 'bad'}, songs[1], songs[2]])
    assert.equal(q.insertSong(songs, [0,3,4], 0, bad, true, false), null);
assert.equal(q.insertSong(songs, [0,3,4], -1, songs[0], true, false), null);
''')

    def test_repeated_play_next_uses_latest_selection_first(self):
        self.check_js('''
for (const shuffle of [true, false]) {
    let updated = {songs, order: q.makeOrder(songs, 3, shuffle, () => 0), current: 3};
    for (const title of ['Earlier', 'Latest']) {
        updated = q.insertSong(updated.songs, updated.order, updated.current,
                              {videoId: 'abcdefghijk', title}, true, shuffle);
    }
    const next = q.step(updated.order, updated.current, 1, false);
    assert.equal(updated.songs[next].title, 'Latest');
    assert.equal(updated.songs[q.step(updated.order, next, 1, false)].title, 'Earlier');
}
''')


    def test_navigation_metadata_survives_snapshot_without_aliasing_browse_data(self):
        self.check_js('''
const raw = [{videoId:'ojvldIzbaMo', albumId:'MPREalbum',
              artistLinksJson:'[{"id":"UCmain","name":"Main"},{"id":"UCguest","name":"Guest"}]'}];
const copy=q.snapshot(raw);
raw[0].albumId='MPREchanged';
raw[0].artistLinksJson='[]';
assert.equal(copy[0].albumId,'MPREalbum');
assert.equal(JSON.parse(copy[0].artistLinksJson)[1].id,'UCguest');
''')
