"""Browser imports must respect cookie scope and leave the browser DB untouched."""

import importlib.util
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "probe_login", Path(__file__).resolve().parents[1] / "tools/probe_login.py"
)
PROBE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROBE)


class LoginProbeTests(unittest.TestCase):
    def test_scopes_expiry_and_container_are_respected_without_writes(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "cookies.sqlite"
            with closing(sqlite3.connect(path)) as database:
                database.execute("CREATE TABLE moz_cookies (name, value, host, path, expiry, originAttributes)")
                database.executemany("INSERT INTO moz_cookies VALUES (?, ?, ?, ?, ?, ?)", [
                    ("SID", "valid", ".youtube.com", "/", 5000, ""),
                    ("SAPISID", "expired", ".youtube.com", "/", 999, ""),
                    ("SSID", "wrong-host", "www.youtube.com", "/", 5000, ""),
                    ("HSID", "wrong-path", ".youtube.com", "/watch", 5000, ""),
                    ("APISID", "container", ".youtube.com", "/", 5000, "^userContextId=1"),
                    ("__Secure-3PAPISID", "scoped", "music.youtube.com", "/", 5000, ""),
                    ("__Secure-3PAPISID", "general", ".youtube.com", "/", 5000, ""),
                    ("LOGIN_INFO", "lookalike", ".evilyoutube.com", "/", 5000, ""),
                ])
                database.commit()
            before = path.read_bytes()
            result = PROBE.read_session(path, now=1000)
            self.assertEqual(result, {"SID": "valid", "__Secure-3PAPISID": "scoped"})
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual([item.name for item in Path(temporary).iterdir()], ["cookies.sqlite"])

    def test_committed_wal_session_is_read_without_modifying_database(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "cookies.sqlite"
            with closing(sqlite3.connect(path)) as browser:
                browser.execute("PRAGMA journal_mode=WAL")
                browser.execute("CREATE TABLE moz_cookies (name, value, host, path, expiry)")
                browser.commit()
                browser.execute("INSERT INTO moz_cookies VALUES (?, ?, ?, ?, ?)",
                                ("__Secure-3PAPISID", "synthetic-session", ".youtube.com", "/", 5000))
                browser.commit()
                wal = Path(str(path) + "-wal")
                self.assertGreater(wal.stat().st_size, 0)
                before = (path.read_bytes(), wal.read_bytes())
                self.assertEqual(PROBE.read_session(path, now=1000),
                                 {"__Secure-3PAPISID": "synthetic-session"})
                self.assertEqual((path.read_bytes(), wal.read_bytes()), before)

    def test_uncommitted_cookie_update_is_not_imported(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "cookies.sqlite"
            with closing(sqlite3.connect(path)) as browser:
                browser.execute("PRAGMA journal_mode=WAL")
                browser.execute("CREATE TABLE moz_cookies (name, value, host, path, expiry)")
                browser.execute("INSERT INTO moz_cookies VALUES (?, ?, ?, ?, ?)",
                                ("SID", "committed", ".youtube.com", "/", 5000))
                browser.commit()
                browser.execute("UPDATE moz_cookies SET value = 'not-committed'")
                self.assertEqual(PROBE.read_session(path, now=1000), {"SID": "committed"})
                browser.rollback()

    def test_error_summary_does_not_disclose_exception_message(self):
        self.assertEqual(PROBE.error_summary(RuntimeError("Cookie: secret")), {"error_type": "RuntimeError"})
        self.assertEqual(PROBE.error_summary(sqlite3.OperationalError("Cookie: secret")),
                         {"error_type": "OperationalError"})

    def test_own_profile_discovery_does_not_include_system_browser(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            system = home / PROBE.BROWSER_DATABASES[0]
            system.parent.mkdir(parents=True)
            system.write_bytes(b"synthetic system profile")
            own = home / ".cache/cz.feliscatus/felismusic/.mozilla/cookies.sqlite"
            own.parent.mkdir(parents=True)
            own.write_bytes(b"synthetic own profile")
            with patch.dict(PROBE.os.environ, {"XDG_CACHE_HOME": ""}):
                self.assertEqual(PROBE.own_profile_databases(home), [own])
                own.unlink()
                self.assertEqual(PROBE.own_profile_databases(home), [])

    def test_sqlite_open_failure_has_safe_diagnostic_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "absent.sqlite"
            with self.assertRaises(sqlite3.OperationalError) as caught:
                PROBE.read_session(path)
            summary = PROBE.error_summary(caught.exception)
            self.assertEqual(summary["sqlite_errorname"], "SQLITE_CANTOPEN")
            self.assertEqual(summary["sqlite_message"], "unable to open database file")
            self.assertFalse(path.exists())

    def test_exclusive_browser_lock_uses_private_copy_and_cleans_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "cookies.sqlite"
            snapshots = []
            original_rows = PROBE.cookie_rows
            def inspect_private_copy(database_path, private_copy=False):
                if private_copy:
                    snapshots.append(database_path.parent)
                    self.assertEqual(database_path.parent.stat().st_mode & 0o777, 0o700)
                    self.assertEqual(database_path.stat().st_mode & 0o777, 0o600)
                return original_rows(database_path, private_copy)
            with closing(sqlite3.connect(path)) as browser:
                browser.execute("PRAGMA locking_mode=EXCLUSIVE")
                browser.execute("PRAGMA journal_mode=WAL")
                browser.execute("CREATE TABLE moz_cookies (name, value, host, path, expiry)")
                browser.execute("INSERT INTO moz_cookies VALUES (?, ?, ?, ?, ?)",
                                ("__Secure-3PAPISID", "synthetic-session", ".youtube.com", "/", 5000))
                browser.commit()
                wal = Path(str(path) + "-wal")
                self.assertFalse(Path(str(path) + "-shm").exists())
                before = (path.read_bytes(), wal.read_bytes())
                with patch.object(PROBE, "cookie_rows", side_effect=inspect_private_copy):
                    self.assertEqual(PROBE.read_session(path, now=1000),
                                     {"__Secure-3PAPISID": "synthetic-session"})
                self.assertEqual(before, (path.read_bytes(), wal.read_bytes()))
                self.assertEqual(len(snapshots), 1)
                self.assertFalse(snapshots[0].exists())

    def test_changing_source_copy_is_rejected_and_removed(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "cookies.sqlite"
            path.write_bytes(b"synthetic database")
            copies = []
            original_copy = PROBE.shutil.copyfile
            def changing_copy(source, target):
                copies.append(target.parent)
                result = original_copy(source, target)
                with source.open("ab") as output:
                    output.write(b"changed")
                return result
            with patch.object(PROBE.shutil, "copyfile", side_effect=changing_copy):
                with self.assertRaisesRegex(PROBE.LoginProbeError, "CHANGING"):
                    PROBE.copied_cookie_rows(path)
            self.assertEqual(len(copies), 3)
            self.assertTrue(all(not copy.exists() for copy in copies))


if __name__ == "__main__":
    unittest.main()
