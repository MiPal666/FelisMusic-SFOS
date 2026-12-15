"""Logout must not delete an open Gecko profile or another application's data."""

import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from felismusic.webview_profile import acquire_profile_lock, request_reset, finish_pending_reset
from felismusic.paths import cache_directory, config_directory, data_directory


class ProfileTests(unittest.TestCase):
    def test_reset_waits_until_next_start_and_preserves_other_data(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(root / "config"), "XDG_CACHE_HOME": str(root / "cache"), "XDG_DATA_HOME": str(root / "data")}):
                profile = cache_directory() / ".mozilla"
                profile.mkdir(parents=True)
                (profile / "cookies.sqlite").write_bytes(b"synthetic cookies")
                data_directory().mkdir(parents=True)
                prefs = data_directory() / "__PREFS_WRITTEN__"
                prefs.touch()
                audio = cache_directory() / "audio"
                audio.mkdir()
                (audio / "track").write_bytes(b"audio")
                other = root / "cache/cz.feliscatus/felischatgpt"
                other.mkdir(parents=True)
                (other / "keep").touch()
                finish_pending_reset()
                self.assertTrue(profile.exists())
                request_reset()
                self.assertTrue(profile.exists())
                finish_pending_reset()
                self.assertFalse(profile.exists())
                self.assertFalse(prefs.exists())
                self.assertTrue((audio / "track").exists())
                self.assertTrue((other / "keep").exists())

    def test_symlink_reset_never_recurses_outside_own_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(root / "config"), "XDG_CACHE_HOME": str(root / "cache"), "XDG_DATA_HOME": str(root / "data")}):
                outside = root / "outside"
                outside.mkdir()
                (outside / "keep").touch()
                cache_directory().mkdir(parents=True)
                (cache_directory() / ".mozilla").symlink_to(outside, target_is_directory=True)
                request_reset()
                finish_pending_reset()
                self.assertTrue((outside / "keep").exists())

    def test_missing_profile_clears_only_stale_preferences_marker(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(root / "config"), "XDG_CACHE_HOME": str(root / "cache"), "XDG_DATA_HOME": str(root / "data")}):
                data_directory().mkdir(parents=True)
                prefs = data_directory() / "__PREFS_WRITTEN__"
                prefs.touch()
                session = config_directory() / "auth/session.json"
                session.parent.mkdir(parents=True)
                session.write_text("synthetic")
                logout = unittest.mock.Mock()
                finish_pending_reset(logout)
                self.assertFalse(prefs.exists())
                self.assertEqual(session.read_text(), "synthetic")
                logout.assert_not_called()
                profile = cache_directory() / ".mozilla"
                profile.mkdir(parents=True)
                prefs.touch()
                finish_pending_reset(logout)
                self.assertTrue(prefs.exists())

    def test_incomplete_logout_retries_before_clearing_marker(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(root / "config"), "XDG_CACHE_HOME": str(root / "cache"), "XDG_DATA_HOME": str(root / "data")}):
                request_reset()
                marker = config_directory() / "reset-webview"
                logout = unittest.mock.Mock(side_effect=OSError("synthetic"))
                with self.assertRaises(OSError):
                    finish_pending_reset(logout)
                self.assertTrue(marker.exists())
                logout.side_effect = None
                finish_pending_reset(logout)
                self.assertFalse(marker.exists())
                self.assertEqual(logout.call_count, 2)

    def test_symlink_app_root_does_not_remove_external_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(root / "config"), "XDG_CACHE_HOME": str(root / "cache"), "XDG_DATA_HOME": str(root / "data")}):
                outside = root / "outside"
                outside.mkdir()
                (outside / ".mozilla").mkdir()
                cache_directory().parent.mkdir(parents=True)
                cache_directory().symlink_to(outside, target_is_directory=True)
                request_reset()
                with self.assertRaises(OSError):
                    finish_pending_reset()
                self.assertTrue((outside / ".mozilla").exists())
                self.assertTrue((config_directory() / "reset-webview").exists())

    def test_profile_lock_excludes_other_open_descriptors(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": temporary}):
                descriptor = acquire_profile_lock()
                try:
                    with self.assertRaises(BlockingIOError):
                        acquire_profile_lock()
                finally:
                    os.close(descriptor)
                descriptor = acquire_profile_lock()
                os.close(descriptor)
