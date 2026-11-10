from pathlib import Path
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from felismusic.paths import config_directory, data_directory, cache_directory


class DirectoryTests(unittest.TestCase):
    def test_all_default_roots_share_the_felis_identity(self):
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": "", "XDG_DATA_HOME": "", "XDG_CACHE_HOME": ""}), patch("felismusic.paths.Path.home", return_value=Path("/test-home")):
            self.assertEqual(config_directory(), Path("/test-home/.config/cz.feliscatus/felismusic"))
            self.assertEqual(data_directory(), Path("/test-home/.local/share/cz.feliscatus/felismusic"))
            self.assertEqual(cache_directory(), Path("/test-home/.cache/cz.feliscatus/felismusic"))

    def test_xdg_roots_keep_the_same_identity(self):
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": "/config", "XDG_DATA_HOME": "/data", "XDG_CACHE_HOME": "/cache"}):
            self.assertEqual(config_directory(), Path("/config/cz.feliscatus/felismusic"))
            self.assertEqual(data_directory(), Path("/data/cz.feliscatus/felismusic"))
            self.assertEqual(cache_directory(), Path("/cache/cz.feliscatus/felismusic"))
