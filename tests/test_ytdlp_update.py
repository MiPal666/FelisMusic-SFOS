"""Regression checks for private updates and the RPM fallback."""

import contextlib
import fcntl
import os
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile
from urllib.error import URLError
from urllib.request import Request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from felismusic import ytdlp_update


def wheel(package, version, requirements=""):
    output = BytesIO()
    filename = f"{package}-{version}-py3-none-any.whl"
    with ZipFile(output, "w") as archive:
        archive.writestr(f"{package}/__init__.py", "")
        archive.writestr(f"{package}-{version}.dist-info/METADATA", requirements)
    data = output.getvalue()
    url = f"https://files.pythonhosted.org/{filename}"
    release = {"info": {"version": version}, "urls": [
        {"filename": filename, "url": url, "digests": {"sha256": sha256(data).hexdigest()}}
    ]}
    return release, url, data


class YtdlpUpdateTests(unittest.TestCase):
    def test_validation_uses_sailjail_visible_native_launcher(self):
        with patch.object(ytdlp_update.subprocess, "run") as run:
            ytdlp_update.validate_update(Path("/candidate"), Path("/packages"),
                                         Path("/deno"), "2026.12.12")
        run.assert_called_once_with(
            ["/usr/bin/harbour-felismusic", "--validate-ytdlp", "/candidate",
             "/packages", "/deno", "2026.12.12"],
            check=True, timeout=30, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def test_fixed_probe_accepts_matching_pair_and_rejects_mismatch(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            candidate, packages = root / "candidate", root / "packages"
            self.make_package(candidate, "2026.12.12")
            packages.mkdir()
            runtime = candidate / "yt_dlp/utils/_jsruntime.py"
            runtime.parent.mkdir()
            runtime.write_text("class DenoJsRuntime:\n"
                               "    def __init__(self, path):\n"
                               "        self.info = type('Info', (), {'supported': True})()\n")
            script = Path(ytdlp_update.__file__).with_name("ytdlp_probe.py")
            args = [sys.executable, "-I", "-B", str(script), str(candidate),
                    str(packages), "/deno"]
            self.assertEqual(subprocess.run(args + ["2026.12.12"]).returncode, 0)
            self.assertEqual(subprocess.run(args + ["2026.12.13"]).returncode, 11)
            (candidate / "yt_dlp_ejs/yt/solver.py").write_text("def core(): return ''\ndef lib(): return ''")
            self.assertEqual(subprocess.run(args + ["2026.12.12"]).returncode, 12)
            (candidate / "yt_dlp_ejs/yt/solver.py").write_text("def core(): return 'core'\ndef lib(): return 'lib'")
            runtime.write_text("class DenoJsRuntime:\n"
                               "    def __init__(self, path):\n"
                               "        self.info = None\n")
            self.assertEqual(subprocess.run(args + ["2026.12.12"]).returncode, 13)

    def test_metadata_failure_reports_stage_and_type(self):
        log = StringIO()
        with patch.object(ytdlp_update, "release_metadata",
                          side_effect=ValueError("PyPI metadata is too large")), \
                contextlib.redirect_stderr(log), self.assertRaises(ValueError):
            ytdlp_update.install_update(None, None, "2026.11.23", lambda: False)
        self.assertIn('"stage": "yt_dlp_metadata"', log.getvalue())
        self.assertIn('"error_type": "ValueError"', log.getvalue())
        self.assertNotIn("PyPI metadata is too large", log.getvalue())

    def test_diagnostics_do_not_print_exception_message_or_command(self):
        log = StringIO()
        with contextlib.redirect_stderr(log):
            ytdlp_update.report_failure("yt_dlp_metadata", URLError("PRIVATE_PROXY_SECRET"))
            ytdlp_update.report_failure("runtime_probe", subprocess.CalledProcessError(
                7, ["PRIVATE_COMMAND"], stderr=b"PRIVATE_OUTPUT"))
            ytdlp_update.report_failure("yt_dlp_wheel", ValueError("PRIVATE_VALUE"))
        self.assertIn('"exit_code": 7', log.getvalue())
        self.assertIn('"error_type": "URLError"', log.getvalue())
        self.assertNotIn("PRIVATE_", log.getvalue())

    def test_pypi_redirect_rejects_other_hosts_and_http(self):
        handler = ytdlp_update.PyPIRedirectHandler()
        request = Request("https://pypi.org/pypi/yt-dlp/json")
        for url in ("http://pypi.org/next", "https://example.org/next",
                    "https://pypi.org@example.org/next",
                    "https://files.pythonhosted.org/next"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                handler.redirect_request(request, None, 302, "", {}, url)
        allowed = handler.redirect_request(request, None, 302, "", {}, "https://pypi.org/next")
        self.assertEqual(allowed.full_url, "https://pypi.org/next")

    def test_metadata_size_limit_and_valid_json(self):
        with patch.object(ytdlp_update, "_METADATA_LIMIT", 32):
            with patch.object(ytdlp_update, "urlopen", return_value=BytesIO(b"x" * 33)):
                with self.assertRaisesRegex(ValueError, "metadata is too large"):
                    ytdlp_update.release_metadata("yt-dlp")
            with patch.object(ytdlp_update, "urlopen", return_value=BytesIO(b'{"info": {}}')):
                self.assertEqual(ytdlp_update.release_metadata("yt-dlp"), {"info": {}})

    def test_final_response_url_is_checked_and_closed(self):
        response = BytesIO(b"")
        response.geturl = lambda: "https://example.org/next"
        with patch.object(ytdlp_update, "build_opener") as opener:
            opener.return_value.open.return_value = response
            with self.assertRaises(ValueError):
                ytdlp_update.urlopen("https://pypi.org/pypi/yt-dlp/json", timeout=20)
        self.assertTrue(response.closed)


    def test_failed_update_preserves_previous_copy_and_retry_publishes_pair(self):
        release, url, data = wheel("yt_dlp", "2026.11.23",
                                   "Requires-Dist: yt-dlp-ejs==0.8.0; extra == 'default'\n")
        solver, solver_url, solver_data = wheel("yt_dlp_ejs", "0.8.0")
        with TemporaryDirectory() as folder:
            root = Path(folder)
            previous = root / ("2026.10.26-" + "a" * 32)
            previous.mkdir()
            (previous / "marker").write_text("working")
            with patch.object(ytdlp_update, "release_metadata", side_effect=[release, solver] * 2), \
                 patch.object(ytdlp_update, "urlopen", side_effect=lambda requested, **_: BytesIO(
                     {url: data, solver_url: solver_data}[requested])), \
                 patch.object(ytdlp_update, "validate_update", side_effect=[OSError(), None]):
                with self.assertRaises(OSError):
                    ytdlp_update.install_update(root, root, "2026.10.26", lambda: False)
                self.assertEqual(list(root.iterdir()), [previous])
                self.assertEqual(ytdlp_update.install_update(
                    root, root, "2026.10.26", lambda: False), "2026.11.23")
            published, = root.glob("2026.11.23-*")
            self.assertTrue((published / "yt_dlp" / "__init__.py").is_file())
            self.assertTrue((published / "yt_dlp_ejs" / "__init__.py").is_file())
            self.assertEqual((previous / "marker").read_text(), "working")

    def test_active_version_at_least_as_new_does_not_download(self):
        release = {"info": {"version": "2026.11.9"}}
        with patch.object(ytdlp_update, "release_metadata", return_value=release), \
             patch.object(ytdlp_update, "unpack_wheel") as download:
            self.assertIsNone(ytdlp_update.install_update(None, None, "2026.11.23", lambda: False))
            download.assert_not_called()

    def test_startup_prefers_newer_update_then_matching_or_newer_rpm(self):
        script = """
import sys
from pathlib import Path
sys.path[0:0] = sys.argv[1:3]
from felismusic.ytdlp_update import load_version
assert load_version(Path(sys.argv[2]), Path(sys.argv[3])) == sys.argv[4]
import yt_dlp
assert Path(yt_dlp.__file__).parents[1] == Path(sys.argv[5])
"""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            rpm, updates = root / "rpm", root / "updates"
            updates.mkdir(mode=0o700)
            self.make_package(rpm, "2026.11.23")
            tie = updates / ("2026.11.23-" + "a" * 32)
            self.make_package(tie, "2026.11.23")
            newer = updates / ("2026.12.1-" + "b" * 32)
            self.make_package(newer, "2026.12.1")
            ytdlp_update.seal_update(tie)
            ytdlp_update.seal_update(newer)
            newer_rpm = root / "new-rpm"
            self.make_package(newer_rpm, "2026.12.2")
            for packages, expected, source in (
                (rpm, "2026.12.1", newer),
                (newer_rpm, "2026.12.2", newer_rpm),
                (rpm, "2026.11.23", rpm),
            ):
                subprocess.run([sys.executable, "-I", "-B", "-c", script,
                                str(Path(ytdlp_update.__file__).parents[1]),
                                str(packages), str(updates), expected, str(source)], check=True)
                if packages == newer_rpm:
                    (newer / "yt_dlp/__init__.py").write_text("raise SystemExit('must not execute corrupt update')")

    def test_integrity_rejects_modified_missing_extra_and_linked_files(self):
        for problem in ("modified", "missing", "extra", "symlink", "unsealed"):
            with self.subTest(problem=problem), TemporaryDirectory() as folder:
                root = Path(folder)
                self.make_package(root, "2026.12.1")
                if problem != "unsealed":
                    ytdlp_update.seal_update(root)
                    self.assertTrue(ytdlp_update.verify_integrity(root))
                target = root / "yt_dlp/__init__.py"
                if problem == "modified":
                    target.write_text("changed")
                elif problem == "missing":
                    target.unlink()
                elif problem == "extra":
                    (root / "unexpected.py").touch()
                elif problem == "symlink":
                    target.unlink()
                    target.symlink_to(root / "yt_dlp/version.py")
                self.assertFalse(ytdlp_update.verify_integrity(root))

    def test_startup_does_not_import_unsealed_legacy_update(self):
        script = """
import sys
from pathlib import Path
sys.path[0:0] = sys.argv[1:3]
from felismusic.ytdlp_update import load_version
assert load_version(Path(sys.argv[2]), Path(sys.argv[3])) == "2026.11.23"
"""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            rpm, updates = root / "rpm", root / "updates"
            updates.mkdir(mode=0o700)
            self.make_package(rpm, "2026.11.23")
            legacy = updates / ("2026.12.1-" + "c" * 32)
            self.make_package(legacy, "2026.12.1")
            (legacy / "yt_dlp/__init__.py").write_text("raise SystemExit('legacy executed')")
            subprocess.run([sys.executable, "-I", "-B", "-c", script,
                            str(Path(ytdlp_update.__file__).parents[1]),
                            str(rpm), str(updates)], check=True)

    def test_pruning_preserves_two_latest_locked_and_legacy_updates(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            paths = [root / (f"2026.12.{n}-" + "a" * 32) for n in range(1, 5)]
            for n, path in enumerate(paths, 1):
                self.make_package(path, f"2026.12.{n}")
                ytdlp_update.seal_update(path)
            legacy = root / ("2026.11.1-" + "b" * 32)
            legacy.mkdir()
            descriptor = ytdlp_update.lock_update(paths[0], fcntl.LOCK_SH)
            try:
                ytdlp_update.prune_updates(root)
                self.assertTrue(paths[0].exists())
                self.assertFalse(paths[1].exists())
                self.assertTrue(paths[2].exists())
                self.assertTrue(paths[3].exists())
                self.assertTrue(legacy.exists())
            finally:
                os.close(descriptor)
            ytdlp_update.prune_updates(root)
            self.assertFalse(paths[0].exists())
            self.assertTrue(legacy.exists())

    def test_malformed_manifest_falls_back(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_package(root, "2026.12.1")
            ytdlp_update.seal_update(root)
            (root / ytdlp_update._MANIFEST).write_text("[" * 2000 + "]" * 2000)
            self.assertFalse(ytdlp_update.verify_integrity(root))

    @staticmethod
    def make_package(root, version):
        for name, code in {
            "yt_dlp/__init__.py": "class YoutubeDL: pass",
            "yt_dlp/version.py": f"__version__ = {version!r}",
            "yt_dlp/extractor/youtube/_base.py": "INNERTUBE_CLIENTS = {}",
            "yt_dlp_ejs/__init__.py": "",
            "yt_dlp_ejs/yt/solver.py": "def core(): return 'core'\ndef lib(): return 'lib'",
            f"yt_dlp-{version}.dist-info/METADATA": f"Name: yt-dlp\nVersion: {version}\n",
        }.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(code)
