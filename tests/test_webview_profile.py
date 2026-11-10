"""Logout must not delete an open Gecko profile or another application's data."""

import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from felismusic.webview_profile import request_reset, finish_pending_reset
from felismusic.paths import cache_directory


class ProfileTests(unittest.TestCase):
    def test_reset_waits_until_next_start_and_preserves_other_data(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(root / "config"), "XDG_CACHE_HOME": str(root / "cache")}):
                profile = cache_directory() / ".mozilla"
                profile.mkdir(parents=True)
                (profile / "cookies.sqlite").write_bytes(b"synthetic cookies")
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
                self.assertTrue((audio / "track").exists())
                self.assertTrue((other / "keep").exists())

    def test_symlink_reset_never_recurses_outside_own_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(root / "config"), "XDG_CACHE_HOME": str(root / "cache")}):
                outside = root / "outside"
                outside.mkdir()
                (outside / "keep").touch()
                cache_directory().mkdir(parents=True)
                (cache_directory() / ".mozilla").symlink_to(outside, target_is_directory=True)
                request_reset()
                finish_pending_reset()
                self.assertTrue((outside / "keep").exists())
