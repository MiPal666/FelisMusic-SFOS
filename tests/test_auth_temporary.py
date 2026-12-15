"""Authentication scratch files are removed even after process termination."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from felismusic.auth_temporary import cleanup_stale_auth, private_auth_temporary


class AuthTemporaryTests(unittest.TestCase):
    def test_private_and_removed_on_exception(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "scratch"
            previous = os.umask(0)
            try:
                with self.assertRaises(RuntimeError):
                    with private_auth_temporary("playback", root=root) as path:
                        self.assertEqual(root.stat().st_mode & 0o777, 0o700)
                        self.assertEqual(path.stat().st_mode & 0o777, 0o700)
                        (path / "cookies.txt").write_text("synthetic")
                        raise RuntimeError("test")
            finally:
                os.umask(previous)
            self.assertFalse(path.exists())

    def test_cleanup_skips_live_directories_and_unrelated_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "scratch"
            outside = Path(temporary) / "outside"
            outside.mkdir()
            (outside / "keep").touch()
            with private_auth_temporary("login", root=root) as first:
                (first / "cookies.sqlite").write_text("synthetic")
                (root / "unrelated").mkdir()
                (root / "login-aaaaaaaa").symlink_to(outside, target_is_directory=True)
                with private_auth_temporary("playback", root=root) as second:
                    cleanup_stale_auth(root)
                    self.assertTrue(first.exists())
                    self.assertTrue(second.exists())
                self.assertFalse(second.exists())
                self.assertTrue((outside / "keep").exists())
            self.assertTrue((root / "unrelated").exists())
            self.assertTrue((root / "login-aaaaaaaa").is_symlink())

    def test_abrupt_exit_is_cleaned_next_start(self):
        script = """
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from felismusic.auth_temporary import private_auth_temporary
with private_auth_temporary("session", root=Path(sys.argv[2])) as path:
    (path / "synthetic").write_text("no real credentials")
    os._exit(23)
"""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "scratch"
            result = subprocess.run([sys.executable, "-I", "-B", "-c", script,
                                     str(Path(__file__).resolve().parents[1] / "python"),
                                     str(root)])
            self.assertEqual(result.returncode, 23)
            self.assertEqual(len(list(root.iterdir())), 1)
            cleanup_stale_auth(root)
            self.assertEqual(list(root.iterdir()), [])

    def test_symlink_root_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            outside = folder / "outside"
            outside.mkdir()
            outside.chmod(0o755)
            root = folder / "scratch"
            root.symlink_to(outside, target_is_directory=True)
            with self.assertRaises(OSError):
                cleanup_stale_auth(root)
            with self.assertRaises(OSError):
                with private_auth_temporary("login", root=root):
                    self.fail("unsafe root accepted")
            self.assertEqual(outside.stat().st_mode & 0o777, 0o755)
