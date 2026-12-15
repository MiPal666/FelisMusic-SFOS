"""A damaged download must never replace the candidate executable."""

import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile


SPEC = importlib.util.spec_from_file_location(
    "setup_device_runtime", Path(__file__).resolve().parents[1] / "tools/setup_device_runtime.py"
)
SETUP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SETUP)


class DownloadTests(unittest.TestCase):
    def test_login_only_skips_deno_and_audio_packages(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch.object(SETUP, "BASE", Path(temporary)), \
                 patch.object(SETUP.platform, "machine", return_value="aarch64"), \
                 patch.object(SETUP.os, "geteuid", return_value=100000), \
                 patch.object(SETUP.os, "umask"), \
                 patch.object(SETUP.sys, "argv", ["setup", "--login-only"]), \
                 patch.object(SETUP.venv, "EnvBuilder"), \
                 patch.object(SETUP, "run") as run, \
                 patch.object(SETUP, "download") as download:
                SETUP.main()
            download.assert_not_called()
            self.assertIn("ytmusicapi==1.12.3", run.call_args_list[0].args[0])
            self.assertNotIn(f"yt-dlp[default]=={SETUP.YTDLP_VERSION}", run.call_args_list[0].args[0])
            self.assertFalse((Path(temporary) / "bin/deno").exists())

    def test_mismatch_keeps_existing_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "download.zip"
            archive.write_bytes(b"corrupted")
            candidate = root / "deno"
            candidate.write_bytes(b"previous")
            with self.assertRaisesRegex(ValueError, "mismatch"):
                SETUP.unpack_deno(archive, "0" * 64, candidate)
            self.assertEqual(candidate.read_bytes(), b"previous")

    def test_only_expected_member_is_extracted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "download.zip"
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("deno", b"test executable")
                bundle.writestr("../unexpected", b"must not extract")
            checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
            candidate = root / "deno"
            SETUP.unpack_deno(archive, checksum + "  download.zip\n", candidate)
            self.assertEqual(candidate.read_bytes(), b"test executable")
            self.assertEqual(candidate.stat().st_mode & 0o777, 0o700)
            self.assertEqual(sorted(path.name for path in root.iterdir()), ["deno", "download.zip"])

    def test_release_checksum_must_match_pinned_digest(self):
        expected = SETUP.DENO_ARCHIVE_SHA256
        self.assertEqual(SETUP.check_deno_release_checksum(expected + "  deno.zip\n"), expected)
        for invalid in ("", "0" * 64, "<html>error</html>"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                SETUP.check_deno_release_checksum(invalid)

    def test_invalid_checksum_rejected(self):
        with self.assertRaisesRegex(ValueError, "Invalid"):
            SETUP.unpack_deno(Path("unused"), "<html>error</html>", Path("unused"))


if __name__ == "__main__":
    unittest.main()
