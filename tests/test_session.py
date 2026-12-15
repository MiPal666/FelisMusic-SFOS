"""Persistent login, atomic replacement, cancellation and credential scoping."""

from contextlib import closing
import http.cookiejar
import json
import os
import shutil
from pathlib import Path
import sqlite3
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from felismusic import browser_login
from felismusic.session import SessionStore, SessionError, ImportCancelled
from felismusic.session import default_directory, api_for


class FakeSecrets:
    def __init__(self):
        self.values = {}
        self.fail = None
        self.corrupt_read = False

    def __call__(self, op, key, data=None):
        if self.fail == op:
            raise OSError("synthetic storage failure")
        if op == "store":
            self.values[key] = data
            return True
        if op == "read":
            value = self.values.get(key)
            return b"mismatch" if self.corrupt_read and value is not None else value
        if op == "delete":
            self.values.pop(key, None)
            return True
        raise AssertionError("Unexpected RPC")


class SessionTests(unittest.TestCase):
    def test_default_location_matches_felis_configuration_namespace(self):
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": ""}), patch("felismusic.session.Path.home", return_value=Path("/test-home")):
            self.assertEqual(default_directory(), Path("/test-home/.config/cz.feliscatus/felismusic/auth"))
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": "/custom-config"}):
            self.assertEqual(default_directory(), Path("/custom-config/cz.feliscatus/felismusic/auth"))

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.home = self.root / "home"
        self.database = self.home / browser_login.BROWSER_DATABASES[0]
        self.database.parent.mkdir(parents=True)
        with closing(sqlite3.connect(self.database)) as database:
            database.execute("CREATE TABLE moz_cookies (name, value, host, path, expiry, isSecure)")
            database.executemany("INSERT INTO moz_cookies VALUES (?, ?, ?, ?, ?, ?)", [
                ("__Secure-3PAPISID", "synthetic-primary", "music.youtube.com", "/", int(time.time()) + 3600, 1),
                ("SID", "synthetic-session", ".youtube.com", "/", 0, 1),
            ])
            database.commit()
        self.verifier = Mock(return_value="Test account")
        self.rpc = FakeSecrets()
        self.store = SessionStore(self.root / "auth", verifier=self.verifier, rpc=self.rpc)

    def legacy_record(self):
        record = {"format": 1, "authuser": 0, "account_name": "Test account",
                  "imported_at": int(time.time()),
                  "cookies": browser_login.read_session(self.database, include_scope=True)}
        self.store.directory.mkdir(mode=0o700, exist_ok=True)
        self.store.path.write_text(json.dumps(record))
        self.store.path.chmod(0o600)
        return record

    def active_id(self):
        return json.loads(self.store.persistence.state_file.read_text())["active"]

    def imported(self):
        return self.store.import_browser(home=self.home)

    def test_verified_import_is_private_even_under_permissive_umask(self):
        previous = os.umask(0)
        try:
            result = self.imported()
        finally:
            os.umask(previous)
        self.assertEqual(result["status"], "IMPORTED_AND_VERIFIED")
        self.assertNotIn("cookies", result)
        self.assertFalse(self.store.path.exists())
        self.assertEqual(self.store.persistence.state_file.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("synthetic-primary", self.store.persistence.state_file.read_text())
        self.assertEqual(self.store.directory.stat().st_mode & 0o777, 0o700)
        self.assertEqual({item.name for item in self.store.directory.iterdir()},
                         {"secure-session.json", "secure-session.lock"})
        saved = self.store._load()
        self.assertEqual(saved["cookies"]["__Secure-3PAPISID"]["domain"], "music.youtube.com")
        self.assertEqual(saved["cookies"]["SID"]["expires"], 0)

    def test_failed_verification_preserves_existing_session(self):
        self.imported()
        before = self.store._load()
        self.verifier.side_effect = SessionError("OFFLINE")
        with self.assertRaisesRegex(SessionError, "OFFLINE"):
            self.imported()
        self.assertEqual(self.store._load(), before)
        self.assertEqual({item.name for item in self.store.directory.iterdir()},
                         {"secure-session.json", "secure-session.lock"})

    def test_failed_first_verification_saves_nothing(self):
        self.verifier.side_effect = SessionError("OFFLINE")
        with self.assertRaises(SessionError):
            self.imported()
        self.assertFalse(self.store.directory.exists())

    def test_own_webview_import_uses_own_cookie_store(self):
        own = self.home / ".cache/cz.feliscatus/felismusic/.mozilla/cookies.sqlite"
        own.parent.mkdir(parents=True)
        shutil.copyfile(self.database, own)
        with closing(sqlite3.connect(own)) as database:
            database.execute("UPDATE moz_cookies SET value = 'synthetic-webview' WHERE name = '__Secure-3PAPISID'")
            database.commit()
        with patch.dict(os.environ, {"XDG_CACHE_HOME": ""}):
            self.store.import_webview(home=self.home)
        saved = self.store._load()
        self.assertEqual(saved["cookies"]["__Secure-3PAPISID"]["value"], "synthetic-webview")
        self.assertEqual(own.stat().st_mode & 0o777, 0o600)

    def test_cookie_permissions_only_change_own_profile(self):
        own = self.home / ".cache/cz.feliscatus/felismusic/.mozilla/cookies.sqlite"
        own.parent.mkdir(parents=True)
        for suffix in ("", "-wal", "-shm", "-journal"):
            path = Path(str(own) + suffix)
            path.touch()
            path.chmod(0o644)
        self.database.chmod(0o644)
        with patch.dict(os.environ, {"XDG_CACHE_HOME": ""}):
            self.assertEqual(browser_login.protect_own_profile(self.home), [own])
        for suffix in ("", "-wal", "-shm", "-journal"):
            self.assertEqual(Path(str(own) + suffix).stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.database.stat().st_mode & 0o777, 0o644)

    def test_cookie_sidecar_link_does_not_change_external_file(self):
        own = self.home / ".cache/cz.feliscatus/felismusic/.mozilla/cookies.sqlite"
        own.parent.mkdir(parents=True)
        own.touch()
        self.database.chmod(0o644)
        Path(str(own) + "-wal").symlink_to(self.database)
        with patch.dict(os.environ, {"XDG_CACHE_HOME": ""}):
            with self.assertRaises(OSError):
                browser_login.protect_own_profile(self.home)
        self.assertEqual(self.database.stat().st_mode & 0o777, 0o644)

    def test_missing_own_webview_never_falls_back_to_system_browser(self):
        # A usable system-browser profile exists from setUp(), but it must not be used.
        with patch.dict(os.environ, {"XDG_CACHE_HOME": ""}), patch.object(browser_login, "read_session") as reader:
            with self.assertRaisesRegex(SessionError, "NO_USABLE_BROWSER_SESSION"):
                self.store.import_webview(home=self.home)
        reader.assert_not_called()
        self.assertFalse(self.store.path.exists())

    def test_cancel_callback_after_verification_blocks_publish(self):
        cancelled = False
        def verify(_record):
            nonlocal cancelled
            cancelled = True
            return "Test account"
        self.store._verify = verify
        with self.assertRaises(ImportCancelled):
            self.store.import_browser(home=self.home, cancelled=lambda: cancelled)
        self.assertFalse(self.store.path.exists())

    def test_atomic_replace_failure_preserves_previous_and_removes_temporary(self):
        self.imported()
        before = self.store._load()
        with patch("felismusic.secure_session.os.replace", side_effect=OSError("synthetic disk failure")):
            with self.assertRaisesRegex(SessionError, "SECURE_STORAGE_UNAVAILABLE"):
                self.imported()
        self.assertEqual(self.store._load(), before)
        self.assertEqual({item.name for item in self.store.directory.iterdir()},
                         {"secure-session.json", "secure-session.lock"})

    def test_new_store_loads_saved_session_without_reading_browser(self):
        self.imported()
        restored = SessionStore(self.store.directory, verifier=self.verifier, rpc=self.rpc)
        with patch.object(browser_login, "read_session") as reader:
            result = restored.check_saved()
        reader.assert_not_called()
        self.assertTrue(result["account_verified"])
        self.assertEqual(result["status"], "SAVED_SESSION_VERIFIED")

    def test_cancel_during_verification_does_not_replace_session(self):
        self.imported()
        before = self.store._load()
        def verify(_record):
            self.store.cancel_import()
            return "Test account"
        self.store._verify = verify
        with self.assertRaises(ImportCancelled):
            self.imported()
        self.assertEqual(self.store._load(), before)

    def test_logout_during_verification_cannot_resurrect_login(self):
        self.imported()
        def verify(_record):
            self.store.logout()
            return "Test account"
        self.store._verify = verify
        with self.assertRaises(ImportCancelled):
            self.imported()
        self.assertFalse(self.store.path.exists())

    def test_logout_keeps_browser_and_unrelated_app_file(self):
        self.imported()
        browser_before = self.database.read_bytes()
        unrelated = self.store.directory / "keep.txt"
        unrelated.write_text("keep")
        result = self.store.logout()
        self.assertFalse(result["credentials_saved"])
        self.assertFalse(self.store.has_saved())
        self.assertFalse(self.rpc.values)
        self.assertFalse(self.store.path.exists())
        self.assertEqual(self.database.read_bytes(), browser_before)
        self.assertEqual(unrelated.read_text(), "keep")
        self.store.logout()  # idempotent

    def test_expiry_does_not_delete_saved_session(self):
        self.imported()
        record = self.store._load()
        record["cookies"]["__Secure-3PAPISID"]["expires"] = int(time.time()) - 1
        self.rpc.values[self.active_id()] = json.dumps(record).encode("utf-8")
        with self.assertRaisesRegex(SessionError, "SESSION_EXPIRED"):
            self.store.check_saved()
        self.assertTrue(self.store.has_saved())

    def test_insecure_file_is_not_loaded(self):
        self.legacy_record()
        self.store.path.chmod(0o644)
        with self.assertRaisesRegex(SessionError, "NOT_PRIVATE"):
            self.store.check_saved()

    def test_playback_jar_keeps_scope_and_is_removed_on_error(self):
        self.imported()
        before = self.store._load()
        helpers = types.ModuleType("ytmusicapi.helpers")
        helpers.initialize_headers = lambda: {"user-agent": "test-user-agent"}
        path = None
        with patch.dict(sys.modules, {"ytmusicapi.helpers": helpers}):
            with self.assertRaisesRegex(RuntimeError, "synthetic"):
                with self.store.playback_credentials() as credentials:
                    path = Path(credentials["cookie_file"])
                    self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                    self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
                    self.assertEqual(credentials["auth_headers"], {"User-Agent": "test-user-agent"})
                    jar = http.cookiejar.MozillaCookieJar(str(path))
                    jar.load(ignore_discard=True)
                    domains = {cookie.name: cookie.domain for cookie in jar}
                    self.assertEqual(domains["__Secure-3PAPISID"], "music.youtube.com")
                    self.assertEqual(domains["SID"], ".youtube.com")
                    raise RuntimeError("synthetic error")
        self.assertFalse(path.parent.exists())
        self.assertEqual(self.store._load(), before)

    def test_migration_removes_legacy_only_after_verified_store(self):
        legacy = self.legacy_record()
        self.assertEqual(self.store._load(), legacy)
        self.assertFalse(self.store.path.exists())
        self.assertEqual(len(self.rpc.values), 1)
        self.assertEqual(json.loads(self.rpc.values[self.active_id()]), legacy)
        self.assertNotIn("synthetic-primary", self.store.persistence.state_file.read_text())

    def test_migration_store_failure_preserves_legacy_then_retries(self):
        legacy = self.legacy_record()
        before = self.store.path.read_bytes()
        self.rpc.fail = "store"
        with self.assertRaisesRegex(SessionError, "SECURE_STORAGE_UNAVAILABLE"):
            self.store._load()
        self.assertEqual(self.store.path.read_bytes(), before)
        self.rpc.fail = None
        self.assertEqual(self.store._load(), legacy)
        self.assertFalse(self.store.path.exists())

    def test_migration_readback_mismatch_keeps_legacy_and_cleans_pending(self):
        legacy = self.legacy_record()
        before = self.store.path.read_bytes()
        self.rpc.corrupt_read = True
        with self.assertRaisesRegex(SessionError, "SECURE_STORAGE_UNAVAILABLE"):
            self.store._load()
        self.assertEqual(self.store.path.read_bytes(), before)
        self.rpc.corrupt_read = False
        self.assertEqual(self.store._load(), legacy)
        self.assertEqual(len(self.rpc.values), 1)
        self.assertFalse(self.store.path.exists())

    def test_migration_interrupted_after_pointer_commit_recovers(self):
        legacy = self.legacy_record()
        with patch.object(self.store.persistence, "_remove_legacy", side_effect=OSError("synthetic")):
            with self.assertRaisesRegex(SessionError, "SECURE_STORAGE_UNAVAILABLE"):
                self.store._load()
        self.assertTrue(self.store.path.exists())
        self.assertEqual(self.store._load(), legacy)
        self.assertFalse(self.store.path.exists())

    def test_missing_active_secret_never_falls_back_to_legacy(self):
        self.imported()
        self.legacy_record()
        self.rpc.values.clear()
        with self.assertRaisesRegex(SessionError, "SECURE_STORAGE_UNAVAILABLE"):
            self.store._load()
        self.assertFalse(self.store.path.exists())

    def test_logout_tombstone_prevents_resurrection_when_delete_fails(self):
        self.imported()
        self.rpc.fail = "delete"
        with self.assertRaisesRegex(SessionError, "SECURE_STORAGE_UNAVAILABLE"):
            self.store.logout()
        self.assertFalse(self.store.has_saved())
        self.legacy_record()
        self.rpc.fail = None
        with self.assertRaisesRegex(SessionError, "NO_SAVED_SESSION"):
            self.store._load()
        self.assertFalse(self.rpc.values)
        self.assertFalse(self.store.path.exists())

    def test_cancelled_library_request_closes_response_and_skips_next_page(self):
        cancelled = False
        response = Mock()
        def request(*args, **kwargs):
            nonlocal cancelled
            cancelled = True
            return response
        network = Mock()
        network.request = Mock(side_effect=request)
        original_request = network.request
        from contextlib import contextmanager
        @contextmanager
        def network_session():
            yield network
        requests = types.ModuleType("requests")
        requests.Session = network_session
        ytmusicapi = types.ModuleType("ytmusicapi")
        ytmusicapi.YTMusic = lambda headers, requests_session: requests_session
        with patch.dict(sys.modules, {"requests": requests, "ytmusicapi": ytmusicapi}), patch.object(browser_login, "headers_for", return_value={}), patch("felismusic.session.cookie_values", return_value={}):
            with api_for({"authuser": 0}, cancelled=lambda: cancelled) as api:
                with self.assertRaises(ImportCancelled):
                    api.request("POST", "https://example.test/page1")
                with self.assertRaises(ImportCancelled):
                    api.request("POST", "https://example.test/page2")
        response.close.assert_called_once()
        original_request.assert_called_once_with("POST", "https://example.test/page1", timeout=20)


if __name__ == "__main__":
    unittest.main()
