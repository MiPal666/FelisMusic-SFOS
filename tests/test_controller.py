"""Background results must not revive a stopped or superseded playback request."""

from contextlib import contextmanager
from pathlib import Path
import sys
import tempfile
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from felismusic.audio import PreparedAudio
from felismusic.controller import Controller, normalize_songs
from felismusic.library import collection_header
from felismusic.session import SessionError


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.messages = []
        self.ready = Event()
        self.gate = Event()
        self.started = Event()
        self.store = SimpleNamespace(directory=self.root / "auth", path=self.root / "auth/session.json",
                                     cancel_import=Mock(), logout=Mock())
        self.store.has_saved = self.store.path.exists
        def send(event, data):
            self.messages.append((event, data))
            if event == "audio_ready" or event == "search_ready":
                self.ready.set()
        self.controller = Controller(send, store=self.store, cache=self.root / "cache")

        # Controller tests isolate transport scheduling from the parser. Real
        # continuation responses are exercised separately in test_paging.py.
        def playlist_pages(api, playlist_id, cancelled, **kwargs):
            data = api.get_playlist(playlist_id, limit=None)
            from felismusic.library import playlist
            yield dict(playlist(data), more=False)
        def catalog_pages(api, category, cancelled):
            from felismusic.browsing import catalog
            yield {'items': catalog(api, category), 'more': False}
        def library_pages(api, cancelled):
            from felismusic.library import playlists
            yield {'playlists': playlists(api.get_library_playlists(limit=None)), 'more': False}
        for name, implementation in [('playlist_pages', playlist_pages), ('catalog_pages', catalog_pages),
                                     ('library_pages', library_pages)]:
            patcher = patch('felismusic.controller.browsing.' + name, implementation)
            patcher.start()
            self.addCleanup(patcher.stop)

    def tearDown(self):
        self.gate.set()
        self.controller.shutdown()
        self.join()
        self.temporary.cleanup()

    def join(self):
        with self.controller._lock:
            threads = list(self.controller._threads)
        for thread in threads:
            thread.join(2)
            self.assertFalse(thread.is_alive())

    def delayed_audio(self, video_id, directory, **kwargs):
        self.started.set()
        if not self.gate.wait(2):
            raise RuntimeError("Test gate timed out")
        path = self.root / (video_id + ".m4a")
        path.write_bytes(b"test audio")
        return PreparedAudio(path, "direct")

    def test_stop_discards_late_audio_and_removes_file(self):
        self.controller.prepare = self.delayed_audio
        self.controller.play("ojvldIzbaMo", 1)
        self.assertTrue(self.started.wait(2))
        self.controller.stop()
        self.gate.set()
        self.join()
        self.assertFalse(self.messages)
        self.assertFalse(list(self.root.glob("*.m4a")))

    def test_shutdown_discards_late_audio_and_removes_file(self):
        self.controller.prepare = self.delayed_audio
        self.controller.play("ojvldIzbaMo", 1)
        self.assertTrue(self.started.wait(2))
        self.controller.shutdown()
        self.gate.set()
        self.join()
        self.assertFalse(self.messages)
        self.assertFalse(list(self.root.glob("*.m4a")))

    def test_new_selection_wins_over_slow_previous_track(self):
        def prepare(video_id, directory, **kwargs):
            if video_id == "ojvldIzbaMo":
                return self.delayed_audio(video_id, directory, **kwargs)
            path = self.root / "new.m4a"
            path.write_bytes(b"new audio")
            return PreparedAudio(path, "direct")
        self.controller.prepare = prepare
        self.controller.play("ojvldIzbaMo", 1)
        self.assertTrue(self.started.wait(2))
        self.controller.play("abcdefghijk", 2)
        self.assertTrue(self.ready.wait(2))
        self.gate.set()
        self.join()
        self.assertEqual([data["request"] for event, data in self.messages if event == "audio_ready"], [2])
        self.assertFalse((self.root / "ojvldIzbaMo.m4a").exists())

    def test_release_cannot_remove_unowned_path(self):
        path = self.root / "unrelated.m4a"
        path.write_bytes(b"keep")
        self.controller.release(path.as_uri())
        self.assertEqual(path.read_bytes(), b"keep")

    def test_expired_login_still_allows_anonymous_audio(self):
        self.store.path.parent.mkdir()
        self.store.path.write_text("synthetic placeholder")
        @contextmanager
        def expired():
            raise SessionError("SESSION_EXPIRED_REIMPORT_BROWSER")
            yield
        self.store.playback_credentials = expired
        self.controller.prepare = self.delayed_audio
        self.gate.set()
        self.controller.play("ojvldIzbaMo", 1)
        self.assertTrue(self.ready.wait(2))
        self.join()
        self.assertEqual(self.messages[0][0], "audio_ready")

    def test_old_search_response_is_not_published(self):
        class API:
            def search(_self, query, **kwargs):
                if query == "old":
                    self.started.set()
                    self.gate.wait(2)
                return [{"videoId": "ojvldIzbaMo", "title": query}]
        @contextmanager
        def api():
            yield API()
        self.controller._api = api
        self.controller.search("old", 1)
        self.assertTrue(self.started.wait(2))
        self.controller.search("new", 2)
        self.assertTrue(self.ready.wait(2))
        self.gate.set()
        self.join()
        self.assertEqual([data["request"] for event, data in self.messages], [2])

    def test_song_results_support_missing_optional_metadata(self):
        songs = normalize_songs([{"videoId": "ojvldIzbaMo", "artists": [{"name": None}], "duration": None}])
        self.assertEqual(songs[0]["subtitle"], "")
        self.assertEqual(songs[0]["duration"], "")
        self.assertEqual(songs[0]["thumbnail"], "")

    def test_login_uses_only_own_webview_and_reports_request(self):
        self.store.import_webview = Mock(return_value={"account_verified": True, "account_name": "Test"})
        self.store.import_browser = Mock(side_effect=AssertionError("System browser must not be read"))
        self.controller.import_webview(42)
        self.join()
        self.assertEqual(self.messages, [("login_ready", {"account_verified": True, "account_name": "Test", "request": 42})])
        self.store.import_browser.assert_not_called()

    def test_leaving_login_discards_late_verification(self):
        def verify(**kwargs):
            self.started.set()
            self.gate.wait(2)
            return {"account_verified": True, "account_name": "Test"}
        self.store.import_webview = verify
        self.controller.import_webview(1)
        self.assertTrue(self.started.wait(2))
        self.controller.cancel_login()
        self.gate.set()
        self.join()
        self.assertFalse(self.messages)

    def library_api(self, api):
        @contextmanager
        def authenticated(**kwargs):
            yield api
        self.store.api = authenticated
        self.controller._api = Mock(side_effect=AssertionError("Personal library must not use anonymous API"))

    def test_create_empty_playlist_serializes_writes_and_preserves_playback(self):
        api = Mock()
        self.library_api(api)

        def create(*args, **kwargs):
            self.started.set()
            self.gate.wait(2)
            return "PLnew"

        api.create_playlist.side_effect = create
        self.controller.create_playlist("  Same name  ", "UNLISTED", 1)
        self.assertTrue(self.started.wait(2))
        self.controller.create_playlist("Same name", "UNLISTED", 2)
        self.gate.set()
        self.join()
        api.create_playlist.assert_called_once_with("Same name", "", privacy_status="UNLISTED")
        self.assertEqual(self.messages, [("playlist_create_ready", {"request": 1, "playlist": {
            "playlistId": "PLnew", "title": "Same name", "thumbnail": "",
        }})])
        api.add_playlist_items.assert_not_called()
        self.assertFalse(self.controller._play_cancel.is_set())

    def test_create_playlist_validates_and_reports_uncertain_writes_without_retry(self):
        api = Mock()
        self.library_api(api)
        for request, (title, privacy) in enumerate((("", "PRIVATE"), ("<bad>", "PUBLIC"), ("Name", "unknown")), 1):
            self.controller.create_playlist(title, privacy, request)
            self.join()
        api.create_playlist.assert_not_called()
        api.create_playlist.side_effect = RuntimeError("private server response")
        self.controller.create_playlist("Empty", "PUBLIC", 4)
        self.join()
        api.create_playlist.assert_called_once_with("Empty", "", privacy_status="PUBLIC")
        self.assertEqual(self.messages, [
            ("playlist_create_error", {"request": request, "uncertain": request == 4})
            for request in range(1, 5)
        ])

    def test_create_playlist_with_song_uses_one_write_and_retries_only_readback(self):
        api = Mock()
        self.library_api(api)
        video = "abcdefghijk"
        api.create_playlist.return_value = "PLnew"
        api.get_playlist.side_effect = [
            RuntimeError("Not yet visible"), {"owned": True, "tracks": []},
            {"owned": True, "tracks": [{"videoId": video}]},
        ]
        with patch("felismusic.controller._PLAYLIST_SAVE_VERIFY_DELAYS", (0, 0, 0)):
            self.controller.create_playlist("New", "UNLISTED", 1, [video])
            self.join()
        api.create_playlist.assert_called_once_with("New", "", privacy_status="UNLISTED", video_ids=[video])
        api.add_playlist_items.assert_not_called()
        self.assertEqual(api.get_playlist.call_count, 3)
        self.assertEqual(self.messages[0][0], "playlist_create_ready")
        self.assertTrue(self.messages[0][1]["verified"])

    def test_create_playlist_with_song_keeps_confirmed_id_if_contents_are_unavailable(self):
        api = Mock()
        self.library_api(api)
        api.create_playlist.return_value = "PLnew"
        api.get_playlist.side_effect = RuntimeError("Unavailable")
        with patch("felismusic.controller._PLAYLIST_SAVE_VERIFY_DELAYS", (0,)):
            self.controller.create_playlist("New", "PRIVATE", 1, ["abcdefghijk"])
            self.join()
        self.assertEqual(self.messages, [("playlist_create_ready", {
            "request": 1, "playlist": {"playlistId": "PLnew", "title": "New", "thumbnail": ""}, "verified": False,
            "minimum": {"abcdefghijk": 1},
        })])
        api.create_playlist.assert_called_once()

    def test_playlist_save_choices_only_include_owned_finite_playlists(self):
        api = Mock()
        self.library_api(api)
        api.get_library_playlists.return_value = [
            {"playlistId": "VLPLmine", "title": "Mine", "owned": True},
            {"playlistId": "PLother", "owned": False},
            {"playlistId": "PLunknown"},
            {"playlistId": "LM", "owned": True},
            {"playlistId": "RDmix", "owned": True},
        ]
        self.controller.playlist_save_targets(1)
        self.join()
        self.assertEqual(self.messages[0][1]["targets"],
                         [{"playlistId": "PLmine", "title": "Mine", "thumbnail": ""}])

    def test_playlist_save_skips_duplicates_and_rechecks_without_another_write(self):
        api = Mock()
        self.library_api(api)
        video = "abcdefghijk"
        old = {"owned": True, "tracks": [{"videoId": video}]}
        api.get_playlist.return_value = old
        api.add_playlist_items.return_value = {"status": "STATUS_SUCCEEDED"}
        with patch("felismusic.controller._PLAYLIST_SAVE_VERIFY_DELAYS", (0, 0)):
            self.controller.save_playlist_songs("PLmine", [video], False, 1)
            self.join()
            api.add_playlist_items.assert_not_called()
            self.controller.save_playlist_songs("VLPLmine", [video], True, 2)
            self.join()
            api.get_playlist.return_value = dict(old, tracks=old["tracks"] * 2)
            self.controller.save_playlist_songs("PLmine", [video], True, 3, {video: 2})
            self.join()
        self.assertEqual([result["outcome"] for _, result in self.messages],
                         ["duplicate", "acknowledged", "verified"])
        self.assertEqual(self.messages[1][1]["minimum"], {video: 2})
        api.add_playlist_items.assert_called_once_with("PLmine", videoIds=[video], duplicates=True)
        self.assertFalse(self.controller._play_cancel.is_set())

    def test_playlist_save_rechecks_ownership_and_keeps_uncertain_writes_distinct(self):
        api = Mock()
        self.library_api(api)
        video = "abcdefghijk"
        api.get_playlist.side_effect = [{"owned": False}, {"owned": True, "tracks": []}]
        api.add_playlist_items.side_effect = RuntimeError("Server response")
        self.controller.save_playlist_songs("PLmine", [video], False, 1)
        self.join()
        api.add_playlist_items.assert_not_called()
        self.controller.save_playlist_songs("PLmine", [video], False, 2)
        self.join()
        self.assertEqual([result["outcome"] for _, result in self.messages], ["not_owned", "uncertain"])
        api.add_playlist_items.assert_called_once()

    def test_playlist_collection_preserves_order_and_verifies_every_requested_count(self):
        api = Mock()
        self.library_api(api)
        a, b, c = "abcdefghijk", "12345678901", "00000000001"
        old = {"owned": True, "tracks": [{"videoId": b}]}
        partial = dict(old, tracks=[{"videoId": value} for value in (b, a)])
        api.get_playlist.side_effect = [old, partial, dict(old, tracks=[{"videoId": v} for v in (b, a, c)])]
        api.add_playlist_items.return_value = {"status": "STATUS_SUCCEEDED"}
        with patch("felismusic.controller._PLAYLIST_SAVE_VERIFY_DELAYS", (0,)):
            self.controller.save_playlist_songs("PLmine", [a, b, a, c], False, 1)
            self.join()
            self.controller.save_playlist_songs("PLmine", [a, b, a, c], False, 2, {a: 1, c: 1})
            self.join()
        api.add_playlist_items.assert_called_once_with("PLmine", videoIds=[a, c], duplicates=False)
        result = self.messages[0][1]
        self.assertEqual((result["outcome"], result["added"], result["skipped"]), ("acknowledged", 2, 2))
        self.assertEqual(self.messages[1][1]["outcome"], "verified")

    def test_playlist_collection_explicit_duplicates_and_new_playlist_deduplication(self):
        api = Mock()
        self.library_api(api)
        a, b = "abcdefghijk", "12345678901"
        api.get_playlist.return_value = {"owned": True, "tracks": [{"videoId": a}, {"videoId": b}]}
        api.add_playlist_items.return_value = "STATUS_SUCCEEDED"
        api.create_playlist.return_value = "PLnew"
        with patch("felismusic.controller._PLAYLIST_SAVE_VERIFY_DELAYS", (0,)):
            self.controller.save_playlist_songs("PLmine", [a, b, a], True, 1)
            self.join()
            self.controller.create_playlist("New", "PRIVATE", 2, [b, a, b])
            self.join()
        api.add_playlist_items.assert_called_once_with("PLmine", videoIds=[a, b, a], duplicates=True)
        self.assertEqual(self.messages[0][1]["minimum"], {a: 3, b: 2})
        api.create_playlist.assert_called_once_with("New", "", privacy_status="PRIVATE", video_ids=[b, a])
        self.assertTrue(self.messages[1][1]["verified"])

    def test_playlist_edit_checks_exact_ownership_and_can_clear_description(self):
        api = Mock()
        self.library_api(api)
        api.get_playlist.side_effect = [{"id": "PLother", "owned": True}, {"id": "VLPLmine", "owned": True}]
        api._send_request.return_value = {"status": "STATUS_SUCCEEDED"}
        self.controller.edit_playlist("VLPLmine", "Name", "", "PUBLIC", 1)
        self.join()
        api._send_request.assert_not_called()
        self.controller.edit_playlist("VLPLmine", "  Name  ", "", "PUBLIC", 2)
        self.join()
        api._send_request.assert_called_once_with("browse/edit_playlist", {
            "playlistId": "PLmine", "actions": [
                {"action": "ACTION_SET_PLAYLIST_NAME", "playlistName": "Name"},
                {"action": "ACTION_SET_PLAYLIST_DESCRIPTION", "playlistDescription": ""},
                {"action": "ACTION_SET_PLAYLIST_PRIVACY", "playlistPrivacy": "PUBLIC"},
            ],
        })
        self.assertEqual([result["outcome"] for _, result in self.messages], ["not_owned", "saved"])
        api.edit_playlist.assert_not_called()
        self.assertFalse(self.controller._play_cancel.is_set())

    def test_playlist_edit_saves_multiline_description_and_requires_server_success(self):
        api = Mock()
        self.library_api(api)
        api.get_playlist.return_value = {"owned": True}
        api.edit_playlist.side_effect = ["STATUS_SUCCEEDED", {"status": "STATUS_FAILED"}]
        for request in (1, 2):
            self.controller.edit_playlist("PLmine", "Name", "Two\nlines", "UNLISTED", request)
            self.join()
        api.edit_playlist.assert_called_with("PLmine", title="Name", description="Two\nlines", privacyStatus="UNLISTED")
        self.assertEqual([result["outcome"] for _, result in self.messages], ["saved", "uncertain"])
        self.assertNotIn("details", self.messages[1][1])

    def test_playlist_removal_writes_only_exact_duplicate_occurrence(self):
        api = Mock()
        self.library_api(api)
        selected = {"videoId": "abcdefghijk", "setVideoId": "second"}
        api.get_playlist.return_value = {"owned": True, "id": "PLmine", "tracks": [
            dict(selected, setVideoId="first"), selected,
        ]}
        api.remove_playlist_items.return_value = "STATUS_SUCCEEDED"
        self.controller.remove_playlist_songs("VLPLmine", [selected], 1)
        self.join()
        api.remove_playlist_items.assert_called_once_with("PLmine", [selected])
        self.assertEqual(self.messages[0][1]["outcome"], "removed")
        self.assertFalse(self.controller._play_cancel.is_set())

    def test_playlist_removal_rejects_mismatched_identity_and_does_not_retry_uncertain_write(self):
        api = Mock()
        self.library_api(api)
        selected = {"videoId": "abcdefghijk", "setVideoId": "second"}
        api.get_playlist.side_effect = [
            {"owned": False}, {"owned": True, "tracks": [selected, selected]},
            {"owned": True, "tracks": [dict(selected, videoId="12345678901")]},
            {"owned": True, "tracks": [dict(selected, setVideoId="first")]},
            {"owned": True, "tracks": [selected]},
        ]
        api.remove_playlist_items.side_effect = RuntimeError("Server response")
        for request in range(1, 6):
            self.controller.remove_playlist_songs("PLmine", [selected], request)
            self.join()
        self.assertEqual([result["outcome"] for _, result in self.messages],
                         ["read_error", "read_error", "read_error", "missing", "uncertain"])
        api.remove_playlist_items.assert_called_once_with("PLmine", [selected])

    def test_batch_removal_validates_every_occurrence_before_one_write(self):
        api = Mock()
        self.library_api(api)
        first = {"videoId": "abcdefghijk", "setVideoId": "first"}
        second = dict(first, setVideoId="second")
        last = {"videoId": "12345678901", "setVideoId": "last"}
        owned = {"owned": True}
        api.get_playlist.side_effect = [
            dict(owned, tracks=[first, second, dict(last, videoId=first["videoId"])]),
            dict(owned, tracks=[first, second, last, last]),
            dict(owned, tracks=[first, second, last]),
            dict(owned, tracks=[first, last]),
        ]
        api.remove_playlist_items.return_value = "STATUS_SUCCEEDED"
        for request in range(1, 5):
            self.controller.remove_playlist_songs("PLmine", [second, last], request)
            self.join()
        self.assertEqual([result["outcome"] for _, result in self.messages],
                         ["read_error", "read_error", "removed", "removed"])
        self.assertEqual([call.args for call in api.remove_playlist_items.call_args_list],
                         [("PLmine", [second, last]), ("PLmine", [last])])

    def test_playlist_move_keeps_exact_occurrences_through_lagging_reads(self):
        api = Mock()
        self.library_api(api)
        first = {"videoId": "abcdefghijk", "setVideoId": "first"}
        second = dict(first, setVideoId="second")
        last = {"videoId": "12345678901", "setVideoId": "last"}
        api.get_playlist.return_value = {"owned": True, "id": "PLmine", "tracks": [first, second, last]}
        api.edit_playlist.return_value = "STATUS_SUCCEEDED"
        self.controller.move_playlist_song("VLPLmine", first, second, 1, [], 1)
        self.join()
        self.controller.move_playlist_song("PLmine", last, first, -1, [], 2)
        self.join()
        self.assertEqual([call.kwargs["moveItem"] for call in api.edit_playlist.call_args_list],
                         [("second", "first"), ("last", "first")])
        self.assertEqual(self.messages[-1][1]["order"], ["second", "last", "first"])
        self.assertEqual(self.controller._project_playlist_order("PLmine", ["first", "second", "last"], lambda: False),
                         ["second", "last", "first"])
        self.assertEqual(self.controller._project_playlist_order("PLmine", ["second", "first", "last"], lambda: False),
                         ["second", "last", "first"])
        self.controller._project_playlist_order("PLmine", ["second", "last", "first"], lambda: False)
        self.assertEqual(self.controller._playlist_moves, {})
        self.assertFalse(self.controller._play_cancel.is_set())

    def test_playlist_move_refuses_stale_neighbors_and_uncertain_write_is_not_applied(self):
        api = Mock()
        self.library_api(api)
        first = {"videoId": "abcdefghijk", "setVideoId": "first"}
        second = dict(first, setVideoId="second")
        api.get_playlist.return_value = {"owned": True, "tracks": [first, {"setVideoId": ""}, second]}
        self.controller.move_playlist_song("PLmine", first, second, 1, [], 1)
        self.join()
        api.edit_playlist.assert_not_called()
        api.get_playlist.return_value["tracks"] = [first, second]
        api.edit_playlist.return_value = "STATUS_FAILED"
        self.controller.move_playlist_song("PLmine", first, second, 1, [], 2)
        self.join()
        self.assertEqual([result["outcome"] for _, result in self.messages], ["read_error", "uncertain"])
        self.assertEqual(self.controller._playlist_moves, {})

    def test_playlist_delete_checks_identity_and_name_before_writing(self):
        api = Mock()
        self.library_api(api)
        api.get_playlist.side_effect = [{"id": "PLother", "owned": True, "title": "Name"},
                                       {"id": "PLmine", "owned": True, "title": "Changed"},
                                       {"id": "PLmine", "owned": True, "title": "Name"}]
        api.delete_playlist.return_value = "STATUS_SUCCEEDED"
        with patch.object(self.controller, "_playlist_library_ids", return_value={"PLmine", "PLother"}):
            for request in range(1, 4):
                self.controller.delete_playlist("VLPLmine", "Name", request)
                self.join()
        self.assertEqual([result["outcome"] for _, result in self.messages], ["read_error", "read_error", "deleted"])
        api.delete_playlist.assert_called_once_with("PLmine")
        self.assertFalse(self.controller._play_cancel.is_set())

    def test_uncertain_playlist_delete_rechecks_without_resending_write(self):
        api = Mock()
        self.library_api(api)
        api.get_playlist.return_value = {"owned": True, "title": "Name"}
        api.delete_playlist.side_effect = RuntimeError("Lost response")
        with patch("felismusic.controller._PLAYLIST_DELETE_VERIFY_DELAYS", (0,)), patch.object(
            self.controller, "_playlist_library_ids", side_effect=[{"PLmine"}, ValueError("Invalid layout"), set()],
        ):
            self.controller.delete_playlist("PLmine", "Name", 1)
            self.join()
            self.controller.delete_playlist("PLmine", "Name", 2, recheck=True)
            self.join()
        self.assertEqual([result["outcome"] for _, result in self.messages], ["uncertain", "deleted"])
        api.delete_playlist.assert_called_once_with("PLmine")

    def test_already_absent_playlist_requires_explicit_not_found(self):
        from ytmusicapi.exceptions import YTMusicServerError

        api = Mock()
        self.library_api(api)
        api.get_playlist.side_effect = [
            {"owned": True, "title": "Name"}, RuntimeError("Network down"),
            YTMusicServerError("Server returned HTTP 404: Not Found."),
        ]
        api.delete_playlist.return_value = {}
        with patch("felismusic.controller._PLAYLIST_DELETE_VERIFY_DELAYS", (0,)), patch.object(
            self.controller, "_playlist_library_ids", return_value=set(),
        ):
            self.controller.delete_playlist("PLmine", "Name", 1)
            self.join()
            self.controller.delete_playlist("PLmine", "Name", 2, recheck=True)
            self.join()
        self.assertEqual([result["outcome"] for _, result in self.messages], ["uncertain", "deleted"])
        api.delete_playlist.assert_called_once()

    def test_library_loads_all_pages_with_personal_session(self):
        api = Mock()
        api.get_library_playlists.return_value = [{"playlistId": "PL_example", "title": "Example"}]
        self.library_api(api)
        self.controller.load_library(1)
        self.join()
        api.get_library_playlists.assert_called_once_with(limit=None)
        self.assertEqual(self.messages[0][0], "library_ready")
        self.assertEqual(self.messages[0][1]["playlists"][0]["title"], "Example")

    def test_playlist_loads_all_tracks_and_preserves_empty_success(self):
        api = Mock()
        api.get_playlist.return_value = {"title": "Empty", "tracks": []}
        self.library_api(api)
        self.controller.load_playlist("PL_example", 4)
        self.join()
        api.get_playlist.assert_called_once_with("PL_example", limit=None)
        self.assertEqual(self.messages, [("playlist_ready", {"request": 4, "title": "Empty", "songs": [], "more": False, "header": collection_header({})})])

    def test_browse_failure_is_not_published_as_empty_success_or_raw_error(self):
        api = Mock()
        api.get_library_playlists.side_effect = RuntimeError("synthetic secret URL")
        self.library_api(api)
        self.controller.load_library(7)
        self.join()
        self.assertEqual(self.messages, [("library_error", {"request": 7})])

    def test_old_playlist_cannot_replace_new_selection(self):
        api = Mock()
        def load(playlist_id, **kwargs):
            if playlist_id == "PL_old":
                self.started.set()
                self.gate.wait(2)
            return {"title": playlist_id, "tracks": []}
        api.get_playlist.side_effect = load
        self.library_api(api)
        self.controller.load_playlist("PL_old", 1)
        self.assertTrue(self.started.wait(2))
        self.controller.load_playlist("PL_new", 2)
        self.gate.set()
        self.join()
        self.assertEqual([data["request"] for event, data in self.messages], [2])

    def test_back_navigation_discards_pending_playlist(self):
        api = Mock()
        def load(*args, **kwargs):
            self.started.set()
            self.gate.wait(2)
            return {"title": "Late", "tracks": []}
        api.get_playlist.side_effect = load
        self.library_api(api)
        self.controller.load_playlist("PL_example", 1)
        self.assertTrue(self.started.wait(2))
        self.controller.cancel_browse("playlist")
        self.gate.set()
        self.join()
        self.assertFalse(self.messages)

    def test_logout_discards_pending_personal_library(self):
        api = Mock()
        def load(**kwargs):
            self.started.set()
            self.gate.wait(2)
            return [{"playlistId": "PL_old_account"}]
        api.get_library_playlists.side_effect = load
        self.library_api(api)
        self.controller.load_library(1)
        self.assertTrue(self.started.wait(2))
        with patch("felismusic.controller.request_reset"):
            self.controller.logout()
        self.gate.set()
        self.join()
        self.assertEqual(self.messages, [("signed_out", {})])


    def test_rating_uses_saved_account_and_reports_only_confirmed_changes(self):
        api = Mock()
        api.rate_song.side_effect = [{}, {"status": "STATUS_SUCCEEDED"}, {"status": "STATUS_FAILED"}]
        self.library_api(api)
        video_id = "abcdefghijk"
        for request, rating in enumerate(("LIKE", "INDIFFERENT", "DISLIKE"), 1):
            self.controller.rate_song(video_id, rating, request)
            self.join()
        self.controller.rate_song(video_id, "UNKNOWN", 4)
        self.join()
        self.assertEqual([call.args for call in api.rate_song.call_args_list],
                         [(video_id, "LIKE"), (video_id, "INDIFFERENT"), (video_id, "DISLIKE")])
        self.assertEqual(self.messages, [
            ("rating_ready", {"request": 1, "videoId": video_id, "rating": "LIKE"}),
            ("rating_ready", {"request": 2, "videoId": video_id, "rating": "INDIFFERENT"}),
            ("rating_error", {"request": 3, "videoId": video_id}),
            ("rating_error", {"request": 4, "videoId": video_id}),
        ])

    def test_logout_discards_late_rating_response(self):
        api = Mock()

        def delayed(*args):
            self.started.set()
            self.gate.wait(2)
            return {}

        api.rate_song.side_effect = delayed
        self.library_api(api)
        self.controller.rate_song("abcdefghijk", "LIKE", 1)
        self.assertTrue(self.started.wait(2))
        with patch("felismusic.controller.request_reset"):
            self.controller.logout()
        self.gate.set()
        self.join()
        self.assertEqual(self.messages, [("signed_out", {})])

    def test_song_library_uses_album_fallback_and_verifies_both_directions(self):
        api = Mock()
        self.library_api(api)
        video_id = "abcdefghijk"
        member = False

        def album(album_id):
            return {"tracks": [
                {"videoId": "12345678901", "inLibrary": False, "feedbackTokens": {"add": "wrong"}},
                {"videoId": video_id, "inLibrary": member, "feedbackTokens": {"add": "add", "remove": "remove"}},
            ]}

        def edit(*, feedbackTokens):
            nonlocal member
            member = feedbackTokens == ["add"]

        api.get_watch_playlist.return_value = {"tracks": [{"videoId": video_id, "likeStatus": "LIKE"}]}
        api.get_album.side_effect = album
        api.edit_song_library_status.side_effect = edit
        for request, wanted in enumerate((None, True, False), 1):
            self.controller.song_library(video_id, "MPREalbum", request, wanted)
            self.join()
        self.assertEqual([call.kwargs["feedbackTokens"] for call in api.edit_song_library_status.call_args_list],
                         [["add"], ["remove"]])
        self.assertEqual([(event, result["inLibrary"], result["refresh"]) for event, result in self.messages],
                         [("song_library_ready", False, False),
                          ("song_library_ready", True, True),
                          ("song_library_ready", False, True)])
        api.rate_song.assert_not_called()

    def test_song_library_uncertain_write_requests_refresh_without_claiming_membership(self):
        api = Mock()
        self.library_api(api)
        api.get_watch_playlist.return_value = {"tracks": [
            {"videoId": "abcdefghijk", "inLibrary": False, "feedbackTokens": {"add": "add"}}
        ]}
        self.controller.song_library("abcdefghijk", "", 1, True)
        self.join()
        api.edit_song_library_status.assert_called_once_with(feedbackTokens=["add"])
        self.assertEqual(self.messages, [
            ("song_library_error", {"request": 1, "videoId": "abcdefghijk", "refresh": True})
        ])

    def test_song_library_skips_write_when_already_in_desired_state_or_missing_controls(self):
        api = Mock()
        self.library_api(api)
        api.get_watch_playlist.side_effect = [
            {"tracks": [{"videoId": "abcdefghijk", "inLibrary": True, "feedbackTokens": {"remove": "remove"}}]},
            {"tracks": [{"videoId": "abcdefghijk", "likeStatus": "LIKE"}]},
        ]
        self.controller.song_library("abcdefghijk", "", 1, True)
        self.join()
        self.controller.song_library("abcdefghijk", "", 2, True)
        self.join()
        api.edit_song_library_status.assert_not_called()
        self.assertTrue(self.messages[0][1]["inLibrary"])
        self.assertEqual(self.messages[1], ("song_library_error", {
            "request": 2, "videoId": "abcdefghijk", "refresh": False
        }))

    def test_album_library_changes_only_album_membership_and_verifies_both_directions(self):
        api = Mock()
        self.library_api(api)
        saved = False

        def load(*args):
            return {}, {"playlistId": "OLAKalbum", "inLibrary": saved}

        def write(playlist_id, rating):
            nonlocal saved
            saved = rating == "LIKE"
            return {}

        api.rate_playlist.side_effect = write
        with patch("felismusic.browsing.load_catalog_album", side_effect=load) as read:
            for request, wanted in enumerate((True, True, False), 1):
                self.controller.album_library("MPREalbum", "OLAKalbum", request, wanted)
                self.join()
        self.assertEqual(read.call_count, 5)
        self.assertEqual([call.args for call in api.rate_playlist.call_args_list],
                         [("OLAKalbum", "LIKE"), ("OLAKalbum", "INDIFFERENT")])
        self.assertEqual([(event, result["controls"]["inLibrary"], result["refresh"])
                          for event, result in self.messages],
                         [("album_library_ready", state, True) for state in (True, True, False)])
        api.rate_song.assert_not_called()
        api.edit_song_library_status.assert_not_called()
        self.assertFalse(self.controller._play_cancel.is_set())

    def test_album_library_refuses_changed_identity_and_reports_unverified_write(self):
        api = Mock()
        self.library_api(api)
        with patch("felismusic.browsing.load_catalog_album") as read:
            read.return_value = {}, {"playlistId": "OLAKother", "inLibrary": False}
            self.controller.album_library("MPREalbum", "OLAKalbum", 1, True)
            self.join()
            api.rate_playlist.assert_not_called()
            read.return_value = {}, {"playlistId": "OLAKalbum", "inLibrary": False}
            self.controller.album_library("MPREalbum", "OLAKalbum", 2, True)
            self.join()
        api.rate_playlist.assert_called_once_with("OLAKalbum", "LIKE")
        self.assertEqual(self.messages, [
            ("album_library_error", {"request": 1, "browseId": "MPREalbum", "refresh": False}),
            ("album_library_error", {"request": 2, "browseId": "MPREalbum", "refresh": True}),
        ])

    def test_video_search_normalizes_audio_actions_and_filters_unplayable_results(self):
        api = Mock()
        api.search.return_value = [
            {'videoId':'abcdefghijk','title':'Clip','resultType':'video',
             'artists':[{'name':'Artist','id':'UCartist'}], 'thumbnails':[{'url':'https://example.test/cover'}]},
            {'videoId':'invalid','title':'Invalid'},
            {'videoId':'12345678901','title':'Unavailable','isAvailable':False}]
        @contextmanager
        def client():
            yield api
        self.controller._api = client
        self.controller.search(' clip ', 42, 'videos')
        self.join()
        api.search.assert_called_once_with('clip', filter='videos', limit=20)
        event, result = self.messages[-1]
        self.assertEqual(event, 'search_ready')
        self.assertEqual(result['request'], 42)
        self.assertEqual(len(result['songs']), 1)
        item = result['songs'][0]
        self.assertEqual(item['videoId'], 'abcdefghijk')
        self.assertEqual(item['kind'], 'video')
        self.assertTrue(item['playable'])
        self.assertEqual(item['thumbnail'], 'https://example.test/cover')
        self.assertIn('UCartist', item['artistLinksJson'])

    def test_album_artist_search_filters_ids_and_returns_openable_collections(self):
        from felismusic import library
        for request, kind in enumerate(('albums', 'artists'), 30):
            api = Mock()
            raw = ([{'browseId':'MPREalbum','title':'Album','artists':[{'name':'Artist'}],'year':'2026'},
                    {'browseId':'UCwrong','title':'Wrong kind'}, {'browseId':'MPREalbum','title':'Duplicate'}]
                   if kind == 'albums' else
                   [{'browseId':'UCartist','artist':'Artist'}, {'browseId':'MPREwrong','title':'Wrong kind'},
                    {'browseId':'UCartist','artist':'Duplicate'}])
            api.search.return_value = raw
            @contextmanager
            def client():
                yield api
            self.controller._api = client
            self.controller.search('  query  ', request, kind)
            self.join()
            api.search.assert_called_once_with('query', filter=kind, limit=20)
            expected = library.collections(raw, 'album' if kind == 'albums' else 'artist')
            self.assertEqual(len(expected), 1)
            self.assertEqual(self.messages[-1], ('search_ready', {'request':request,'collections':expected}))

    def test_playlist_search_uses_browse_ids_and_keeps_only_openable_finite_playlists(self):
        api = Mock()
        api.search.return_value = [
            {"browseId": "VLPLforeign", "title": "Foreign"},
            {"playlistId": "PLforeign", "title": "Duplicate"},
            {"playlistId": "RDmix", "title": "Mix"},
            {"browseId": "MPREalbum", "title": "Album"},
        ]
        @contextmanager
        def client():
            yield api

        self.controller._api = client
        self.controller.search("metal", 2, "playlists")
        self.join()
        api.search.assert_called_once_with("metal", filter="playlists", limit=20)
        self.assertEqual(self.messages, [("search_ready", {"request": 2, "playlists": [
            {"playlistId": "PLforeign", "title": "Foreign", "thumbnail": ""},
        ]})])

    def test_playlist_library_verifies_both_directions_and_stops_if_ownership_changes(self):
        api = Mock()
        self.library_api(api)
        target = "PLforeign"
        saved, unsaved = ({"playlistId": target, "inLibrary": value} for value in (True, False))
        with patch("felismusic.browsing.read_playlist_library",
                   side_effect=[unsaved, saved, saved, unsaved, None]) as read:
            for request, wanted in enumerate((True, False, True), 1):
                self.controller.playlist_library("VL" + target, request, wanted)
                self.join()
        self.assertEqual(read.call_count, 5)
        self.assertTrue(all(call.args == (api, target) for call in read.call_args_list))
        self.assertEqual([call.args for call in api.rate_playlist.call_args_list],
                         [(target, "LIKE"), (target, "INDIFFERENT")])
        self.assertEqual([(event, result.get("controls")) for event, result in self.messages],
                         [("playlist_library_ready", saved), ("playlist_library_ready", unsaved),
                          ("playlist_library_error", None)])
        api.delete_playlist.assert_not_called()
        api.edit_playlist.assert_not_called()
        self.assertFalse(self.controller._play_cancel.is_set())

    def test_artist_subscription_retries_reads_with_exact_channel_and_keeps_playback(self):
        api = Mock()
        self.library_api(api)
        for request, wanted in enumerate((True, False), 1):
            old = {"channelId": "UCchannel", "subscribed": not wanted}
            new = dict(old, subscribed=wanted)
            api.get_artist.side_effect = [old, old, RuntimeError("read failed"), {}, old, old, new]
            before = api.get_artist.call_count
            with patch("felismusic.controller._ARTIST_SUBSCRIPTION_VERIFY_DELAYS", (0,) * 6):
                self.controller.artist_subscription("MPLAUCbrowse", "UCchannel", request, wanted)
                self.join()
            self.assertEqual(api.get_artist.call_count - before, 7)
            self.assertEqual(self.messages[-1], ("artist_subscription_ready", {
                "request": request, "browseId": "UCbrowse", "channelId": "UCchannel",
                "controls": new, "refresh": True,
            }))
        self.assertTrue(all(call.args == ("UCbrowse",) for call in api.get_artist.call_args_list))
        api.subscribe_artist.assert_called_once_with("UCchannel")
        api.unsubscribe_artists.assert_called_once_with(["UCchannel"])
        api.edit_song_library_status.assert_not_called()
        self.assertFalse(self.controller._play_cancel.is_set())

    def test_artist_subscription_preflight_is_idempotent_and_wrong_channel_aborts(self):
        api = Mock()
        self.library_api(api)
        subscribed = {"channelId": "UCchannel", "subscribed": True}
        other = {"channelId": "UCother", "subscribed": True}
        api.get_artist.side_effect = [subscribed, other, dict(subscribed, subscribed=False), other]
        for request in range(1, 4):
            self.controller.artist_subscription("UCbrowse", "UCchannel", request, True)
            self.join()
        api.subscribe_artist.assert_called_once_with("UCchannel")
        self.assertEqual([(event, result["refresh"]) for event, result in self.messages],
                         [("artist_subscription_ready", True), ("artist_subscription_error", False),
                          ("artist_subscription_error", True)])

    def test_logout_interrupts_subscription_readback_wait(self):
        api = Mock()
        self.library_api(api)
        api.get_artist.return_value = {"channelId": "UCchannel", "subscribed": False}
        api.subscribe_artist.side_effect = lambda channel: self.started.set() or {}
        with patch("felismusic.controller._ARTIST_SUBSCRIPTION_VERIFY_DELAYS", (60,)):
            self.controller.artist_subscription("UCbrowse", "UCchannel", 1, True)
            self.assertTrue(self.started.wait(2))
            with patch("felismusic.controller.request_reset"):
                self.controller.logout()
            self.join()
        api.get_artist.assert_called_once_with("UCbrowse")
        self.assertEqual(self.messages, [("signed_out", {})])

    def mix_api(self, api):
        @contextmanager
        def client():
            yield api
        self.controller._api = client

    def test_collection_radio_uses_playlist_seed_and_keeps_first_recommendation(self):
        api = Mock()
        api.get_watch_playlist.return_value = {"tracks": [
            {"videoId": "abcdefghijk", "title": "Recommendation"},
            {"videoId": "abcdefghijk", "title": "Duplicate"},
            {"videoId": "12345678901", "isAvailable": False},
        ]}

        @contextmanager
        def client(*, cancelled):
            self.assertFalse(cancelled())
            yield api

        self.controller._api = client
        for source in ("VLOLAKalb", "RDAMPLOLAKalb"):
            self.controller.load_collection_mix(source, 27)
            self.join()
        self.assertEqual(api.get_watch_playlist.call_count, 2)
        for call in api.get_watch_playlist.call_args_list:
            self.assertEqual(call.kwargs, {"playlistId": "RDAMPLOLAKalb", "limit": 100, "radio": True})
        for event, result in self.messages:
            self.assertEqual(event, "mix_ready")
            self.assertTrue(result["collection"])
            self.assertEqual(result["request"], 27)
            self.assertEqual([track["videoId"] for track in result["songs"]], ["abcdefghijk"])

    def test_mix_uses_radio_seed_and_filters_duplicates_and_unavailable_tracks(self):
        api = Mock()
        api.get_watch_playlist.return_value = {"tracks": [
            {"videoId": "ojvldIzbaMo", "title": "Seed"},
            {"videoId": "abcdefghijk", "title": "Next", "length": "3:21",
             "thumbnail": [{"url": "https://example.test/radio.jpg"}]},
            {"videoId": "abcdefghijk", "title": "Duplicate"},
            {"videoId": "12345678901", "isAvailable": False},
        ]}
        self.mix_api(api)
        self.controller.load_mix("ojvldIzbaMo", 15)
        self.join()
        api.get_watch_playlist.assert_called_once_with(videoId="ojvldIzbaMo", limit=100, radio=True)
        self.assertEqual(self.messages[0][0], "mix_ready")
        self.assertEqual(self.messages[0][1]["request"], 15)
        self.assertEqual([x["videoId"] for x in self.messages[0][1]["songs"]], ["abcdefghijk"])
        self.assertEqual(self.messages[0][1]["songs"][0]["duration"], "3:21")
        self.assertEqual(self.messages[0][1]["songs"][0]["thumbnail"], "https://example.test/radio.jpg")

    def test_empty_or_failed_radio_reports_safe_error_without_touching_audio(self):
        api = Mock()
        self.mix_api(api)
        self.controller.prepare = Mock(side_effect=AssertionError("Mix must not resolve audio"))
        path = self.root / "keep.m4a"
        path.write_bytes(b"existing audio")
        self.controller._files[path.as_uri()] = path
        for value in [{"tracks": []}, {"tracks": [{"videoId": "ojvldIzbaMo"}]}]:
            api.get_watch_playlist.return_value = value
            self.controller.load_mix("ojvldIzbaMo", 4)
            self.join()
        api.get_watch_playlist.side_effect = RuntimeError("synthetic private URL")
        self.controller.load_mix("ojvldIzbaMo", 5)
        self.join()
        self.assertEqual(self.messages, [("mix_error", {"request": 4}),
                                         ("mix_error", {"request": 4}),
                                         ("mix_error", {"request": 5})])
        self.assertEqual(path.read_bytes(), b"existing audio")
        self.controller.prepare.assert_not_called()

    def test_cancel_stop_and_logout_discard_late_mix(self):
        for action in [lambda: self.controller.cancel_browse("mix"), self.controller.stop,
                       self.controller.logout, self.controller.shutdown]:
            self.messages.clear()
            self.started.clear()
            self.gate.clear()
            api = Mock()
            def delayed(**kwargs):
                self.started.set()
                self.gate.wait(2)
                return {"tracks": [{"videoId": "abcdefghijk"}]}
            api.get_watch_playlist.side_effect = delayed
            self.mix_api(api)
            self.controller.load_mix("ojvldIzbaMo", 1)
            self.assertTrue(self.started.wait(2))
            with patch("felismusic.controller.request_reset"):
                action()
            self.gate.set()
            self.join()
            self.assertFalse([m for m in self.messages if m[0].startswith("mix_")])

    def test_new_mix_supersedes_old_mix(self):
        api = Mock()
        def load(videoId, **kwargs):
            if videoId == "ojvldIzbaMo":
                self.started.set()
                self.gate.wait(2)
            return {"tracks": [{"videoId": "12345678901"}]}
        api.get_watch_playlist.side_effect = load
        self.mix_api(api)
        self.controller.load_mix("ojvldIzbaMo", 1)
        self.assertTrue(self.started.wait(2))
        self.controller.load_mix("abcdefghijk", 2)
        self.gate.set()
        self.join()
        self.assertEqual([(e, data["request"]) for e, data in self.messages], [("mix_ready", 2)])

    def test_invalid_mix_seed_does_not_call_network(self):
        api = Mock()
        self.mix_api(api)
        self.controller.load_mix("bad seed", 1)
        self.join()
        api.get_watch_playlist.assert_not_called()
        self.assertEqual(self.messages, [("mix_error", {"request": 1})])


    def test_radio_refill_survives_normal_audio_preparation(self):
        api = Mock()
        def delayed(**kwargs):
            self.started.set()
            self.gate.wait(2)
            return {"tracks": [{"videoId": "abcdefghijk", "thumbnail": [{"url": "https://example.test/cover"}]}]}
        api.get_watch_playlist.side_effect = delayed
        self.mix_api(api)
        self.controller.refill_mix("ojvldIzbaMo", 9)
        self.assertTrue(self.started.wait(2))
        def prepare(*args, **kwargs):
            path = self.root / "current.m4a"
            path.write_bytes(b"audio")
            return PreparedAudio(path, "direct")
        self.controller.prepare = prepare
        self.controller.play("12345678901", 10)
        self.assertTrue(self.ready.wait(2))
        self.gate.set()
        self.join()
        refill = [data for event, data in self.messages if event == "refill_ready"]
        self.assertEqual(len(refill), 1)
        self.assertEqual(refill[0]["request"], 9)
        self.assertEqual(refill[0]["songs"][0]["thumbnail"], "https://example.test/cover")
        api.get_watch_playlist.assert_called_once_with(videoId="ojvldIzbaMo", limit=100, radio=True)

    def test_radio_refill_stop_cancel_logout_and_shutdown_discard_late_result(self):
        for action in [lambda: self.controller.cancel_browse("refill"), self.controller.stop,
                       self.controller.logout, self.controller.shutdown]:
            self.messages.clear()
            self.started.clear()
            self.gate.clear()
            api = Mock()
            def delayed(**kwargs):
                self.started.set()
                self.gate.wait(2)
                return {"tracks": [{"videoId": "abcdefghijk"}]}
            api.get_watch_playlist.side_effect = delayed
            self.mix_api(api)
            self.controller.refill_mix("ojvldIzbaMo", 1)
            self.assertTrue(self.started.wait(2))
            with patch("felismusic.controller.request_reset"):
                action()
            self.gate.set()
            self.join()
            self.assertFalse([m for m in self.messages if m[0].startswith("refill_")])

    def test_refill_failure_has_own_event_without_touching_playback(self):
        api = Mock()
        api.get_watch_playlist.side_effect = RuntimeError("synthetic private URL")
        self.mix_api(api)
        self.controller.refill_mix("ojvldIzbaMo", 11)
        self.join()
        self.assertEqual(self.messages, [("refill_error", {"request": 11})])
        self.assertFalse(self.controller._play_cancel.is_set())


    def test_catalog_and_content_do_not_modify_current_audio(self):
        api = Mock()
        api.get_library_albums.return_value = [{"browseId": "MPREalbum", "title": "Album"}]
        self.library_api(api)
        path = self.root / "keep.m4a"
        path.write_bytes(b"playing")
        self.controller._files[path.as_uri()] = path
        self.controller.load_catalog("albums", 1)
        self.join()
        api.get_library_albums.assert_called_once_with(limit=None)
        self.assertEqual(self.messages[0][0], "catalog_ready")
        @contextmanager
        def client(**kwargs):
            self.assertTrue(callable(kwargs["cancelled"]))
            yield api
        self.controller._api = client
        api.get_album.return_value = {"title": "Album", "tracks": [{"videoId": "ojvldIzbaMo"}]}
        self.controller.load_content("album", "MPREalbum", "songs", 2)
        self.join()
        self.assertEqual(self.messages[-1][0], "content_ready")
        self.assertEqual(self.messages[-1][1]["items"][0]["albumId"], "MPREalbum")
        self.assertEqual(path.read_bytes(), b"playing")
        self.assertFalse(self.controller._play_cancel.is_set())

    def test_new_content_wins_over_slow_previous_album(self):
        api = Mock()
        def album(browse_id):
            if browse_id == "MPREold":
                self.started.set()
                self.gate.wait(2)
            return {"title": browse_id, "tracks": []}
        api.get_album.side_effect = album
        @contextmanager
        def client(**kwargs):
            yield api
        self.controller._api = client
        self.controller.load_content("album", "MPREold", "songs", 1)
        self.assertTrue(self.started.wait(2))
        self.controller.load_content("album", "MPREnew", "songs", 2)
        self.gate.set()
        self.join()
        self.assertEqual([(e, data["request"]) for e, data in self.messages], [("content_ready", 2)])

    def test_cancelled_catalog_and_logged_out_content_do_not_publish_old_results(self):
        api = Mock()
        def delayed_albums(**kwargs):
            self.started.set()
            self.gate.wait(2)
            return []
        api.get_library_albums.side_effect = delayed_albums
        self.library_api(api)
        self.controller.load_catalog("albums", 1)
        self.assertTrue(self.started.wait(2))
        self.controller.cancel_browse("catalog")
        self.gate.set()
        self.join()
        self.assertFalse(self.messages)
        self.started.clear()
        self.gate.clear()
        def delayed_album(*args):
            self.started.set()
            self.gate.wait(2)
            return {"title": "Old account", "tracks": []}
        api.get_album.side_effect = delayed_album
        @contextmanager
        def client(**kwargs):
            yield api
        self.controller._api = client
        self.controller.load_content("album", "MPREalbum", "songs", 2)
        self.assertTrue(self.started.wait(2))
        with patch("felismusic.controller.request_reset"):
            self.controller.logout()
        self.gate.set()
        self.join()
        self.assertEqual(self.messages, [("signed_out", {})])

    def test_catalog_auth_failure_and_content_failure_are_safe_errors(self):
        @contextmanager
        def missing(**kwargs):
            raise SessionError("synthetic private authentication detail")
            yield
        self.store.api = missing
        self.controller.load_catalog("artists", 1)
        self.join()
        @contextmanager
        def failed(**kwargs):
            raise RuntimeError("synthetic signed URL")
            yield
        self.controller._api = failed
        self.controller.load_content("album", "MPREalbum", "songs", 2)
        self.join()
        self.assertEqual(self.messages, [("catalog_error", {"request": 1}), ("content_error", {"request": 2})])


    def test_saved_and_liked_songs_require_personal_api_and_leave_audio_untouched(self):
        api=Mock()
        api.get_library_songs.return_value=[{"videoId":"ojvldIzbaMo","title":"Saved"}]
        api.get_liked_songs.return_value={"tracks":[{"videoId":"abcdefghijk","title":"Liked"}]}
        self.library_api(api)
        for request,category in enumerate(["songs","liked"],1):
            self.controller.load_catalog(category,request)
            self.join()
        self.assertEqual([(e,d["request"]) for e,d in self.messages],[("catalog_ready",1),("catalog_ready",2)])
        self.assertEqual(self.messages[0][1]["items"][0]["title"],"Saved")
        self.assertEqual(self.messages[1][1]["items"][0]["likeStatus"],"LIKE")
        self.assertFalse(self.controller._play_cancel.is_set())
        api.get_library_songs.assert_called_once_with(limit=None)
        api.get_liked_songs.assert_called_once_with(limit=None)

    def test_slow_saved_list_cannot_overwrite_new_liked_list(self):
        api=Mock()
        def delayed(**kwargs):
            self.started.set()
            self.gate.wait(2)
            return [{"videoId":"ojvldIzbaMo","title":"Old"}]
        api.get_library_songs.side_effect=delayed
        api.get_liked_songs.return_value={"tracks":[{"videoId":"abcdefghijk","title":"New"}]}
        self.library_api(api)
        self.controller.load_catalog("songs",1)
        self.assertTrue(self.started.wait(2))
        self.controller.load_catalog("liked",2)
        self.gate.set()
        self.join()
        self.assertEqual([(e,d["request"]) for e,d in self.messages],[("catalog_ready",2)])

    def test_liked_load_failure_does_not_fall_back_to_anonymous_or_empty_success(self):
        api=Mock()
        api.get_liked_songs.side_effect=RuntimeError("synthetic private URL")
        self.library_api(api)
        self.controller.load_catalog("liked",3)
        self.join()
        self.assertEqual(self.messages,[("catalog_error",{"request":3})])

    def test_cast_prefetch_resolves_url_instead_of_downloading_local_file(self):
        manager=Mock();manager.active=True
        self.controller._outputs=manager
        self.controller.prepare=Mock(side_effect=AssertionError("No local Cast download"))
        self.controller.prefetch("ojvldIzbaMo")
        manager.prefetch.assert_called_once_with("ojvldIzbaMo")
        self.controller.prepare.assert_not_called()

    def test_return_file_ownership_is_released_on_cancel(self):
        manager=Mock();self.controller._outputs=manager
        path=self.root/"return.m4a";path.write_bytes(b"audio")
        self.controller._prepare_track=Mock(return_value=PreparedAudio(path,"test"))
        self.controller.select_output("local",{"videoId":"ojvldIzbaMo"},12)
        args=manager.return_local.call_args.args
        result=args[1](lambda:False)
        self.assertIn(result.uri,self.controller._files)
        args[2](result.uri)
        self.assertNotIn(result.uri,self.controller._files)
        self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
