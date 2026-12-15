"""Authenticated, independent rating reads with account cancellation barriers."""
from contextlib import contextmanager
from pathlib import Path
import sys
import tempfile
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from test_replay import ROOT
sys.path.insert(0, str(ROOT / 'python'))
from felismusic.controller import Controller

A, B = 'abcdefghijk', '12345678901'


class RatingProbeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.api = Mock()
        self.messages = []
        @contextmanager
        def context(**kwargs):
            yield self.api
        self.store = SimpleNamespace(api=context, path=Path(self.temp.name)/'session',
                                     cancel_import=Mock(), logout=Mock())
        self.store.has_saved = self.store.path.exists
        self.c = Controller(lambda event, data: self.messages.append((event, data)),
                            store=self.store, cache=Path(self.temp.name)/'cache')
        self.c._api = Mock(side_effect=AssertionError('No anonymous fallback'))
        self.release = Event()

    def join(self):
        for thread in list(self.c._threads):
            thread.join(2)
            self.assertFalse(thread.is_alive())

    def tearDown(self):
        self.release.set()
        self.c.shutdown()
        self.join()
        self.temp.cleanup()

    def test_exact_track_status_and_missing_status_default_match_desktop(self):
        for request, status in enumerate(('LIKE', 'DISLIKE', 'INDIFFERENT', None), 1):
            track = dict(videoId=A)
            if status is not None:
                track['likeStatus'] = status
            self.api.get_watch_playlist.return_value = dict(tracks=[dict(videoId=B,likeStatus='DISLIKE'),track])
            self.c.song_rating(A, request); self.join()
            self.assertEqual(self.messages[-1], ('song_rating_ready',
                dict(request=request,videoId=A,rating=status or 'INDIFFERENT')))
        self.api.get_watch_playlist.assert_called_with(videoId=A, limit=1)
        self.api.rate_song.assert_not_called()
        self.c._api.assert_not_called()

    def test_network_empty_mismatched_and_invalid_status_remain_unknown(self):
        for request, response in enumerate((RuntimeError('PRIVATE'), {},
                dict(tracks=[dict(videoId=B,likeStatus='LIKE')]),
                dict(tracks=[dict(videoId=A,likeStatus='UNKNOWN')])), 1):
            self.api.get_watch_playlist.side_effect = response if isinstance(response, Exception) else None
            self.api.get_watch_playlist.return_value = response
            self.c.song_rating(A, request); self.join()
            self.assertEqual(self.messages[-1], ('song_rating_error',dict(request=request,videoId=A)))

    def test_info_probe_does_not_cancel_the_playing_track_read(self):
        entered = Event()
        def watch(videoId, limit):
            if videoId == A:
                entered.set()
                if not self.release.wait(2): raise AssertionError('gate timeout')
            return dict(tracks=[dict(videoId=videoId,likeStatus='LIKE')])
        self.api.get_watch_playlist.side_effect = watch
        self.c.song_rating(A, 1); self.assertTrue(entered.wait(2))
        self.c.song_rating(B, 2)
        self.release.set();self.join()
        self.assertCountEqual(self.messages, [('song_rating_ready',dict(request=i,videoId=vid,rating='LIKE'))
                                             for i,vid in ((1,A),(2,B))])
        self.assertFalse(any(lane.startswith('rating_probe:') for lane in self.c._tokens))

    def test_logout_discards_read_from_previous_account(self):
        entered = Event()
        def watch(**kwargs):
            entered.set()
            if not self.release.wait(2): raise AssertionError('gate timeout')
            return dict(tracks=[dict(videoId=A,likeStatus='LIKE')])
        self.api.get_watch_playlist.side_effect = watch
        self.c.song_rating(A, 1); self.assertTrue(entered.wait(2))
        with patch('felismusic.controller.request_reset'):
            self.c.logout()
        self.release.set();self.join()
        self.assertFalse(any(event.startswith('song_rating_') for event,data in self.messages))

    def test_invalid_ids_never_reach_api(self):
        self.c.song_rating('bad&token=secret',1);self.join()
        self.api.get_watch_playlist.assert_not_called()
        self.assertEqual(self.messages[0][0], 'song_rating_error')
