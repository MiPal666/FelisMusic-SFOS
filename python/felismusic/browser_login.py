#!/usr/bin/env python3
"""Verify a browser/WebView YouTube session; never retain credentials.

Close Sailfish Browser first. Reads only YouTube cookies from known Gecko profiles.
Inspired by FinTune's browser-session flow; uses ytmusicapi for live verification.
"""

import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import sys
import time

# The separate tools/probe_login.py remains a read-only diagnostic.
if __package__:
    from .auth_temporary import private_auth_temporary
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from felismusic.auth_temporary import private_auth_temporary


BROWSER_DATABASES = (
    ".local/share/org.sailfishos/browser/.mozilla/cookies.sqlite",
    ".mozilla/mozembed/cookies.sqlite",
    ".local/share/org.sailfishos/sailfish-browser/.mozilla/cookies.sqlite",
)
COOKIE_NAMES = {
    "__Secure-3PAPISID", "SAPISID", "__Secure-1PAPISID", "__Secure-3PSID",
    "__Secure-1PSID", "SID", "HSID", "SSID", "APISID", "SIDCC",
    "__Secure-3PSIDCC", "__Secure-1PSIDCC", "LOGIN_INFO", "PREF",
    "VISITOR_INFO1_LIVE", "__Secure-3PSIDTS", "__Secure-1PSIDTS",
}


class LoginProbeError(Exception):
    pass


def own_profile_databases(home=None):
    home = Path(home) if home is not None else Path.home()
    cache = Path(os.environ.get("XDG_CACHE_HOME") or home / ".cache")
    root = cache / "cz.feliscatus/felismusic"
    if root.is_symlink():
        return []
    candidates = [root / ".mozilla/cookies.sqlite", root / "cookies.sqlite"]
    candidates.extend(sorted(root.glob(".mozilla/*/cookies.sqlite")))
    return list(dict.fromkeys(path for path in candidates
                if path.is_file() and path.resolve().is_relative_to(root.resolve())))


def protect_own_profile(home=None):
    """Tighten only this application's cookie DB and its SQLite sidecars."""
    databases = own_profile_databases(home)
    for database in databases:
        for suffix in ("", "-wal", "-shm", "-journal"):
            path = Path(str(database) + suffix)
            try:
                descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            except FileNotFoundError:
                continue
            try:
                info = os.fstat(descriptor)
                if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
                    raise LoginProbeError("COOKIE_FILE_NOT_PRIVATE")
                os.fchmod(descriptor, 0o600)
            finally:
                os.close(descriptor)
    return databases


def cookie_rows(path, private_copy=False):
    # Normal read-only SQLite includes committed WAL changes in its snapshot.
    # immutable=1 would ignore them, and the mere existence of WAL does not
    # imply that the browser is still open or that its session is invalid.
    mode = "rw" if private_copy else "ro"
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=" + mode, uri=True, timeout=0.5)) as database:
        columns = {row[1] for row in database.execute("PRAGMA table_info(moz_cookies)")}
        if not {"name", "value", "host", "path", "expiry"} <= columns:
            raise LoginProbeError("UNSUPPORTED_COOKIE_SCHEMA")
        isolation = ' AND originAttributes = \'\'' if "originAttributes" in columns else ""
        secure = "isSecure" if "isSecure" in columns else "1"
        return database.execute(
            "SELECT name, value, host, path, expiry, " + secure + " FROM moz_cookies "
            "WHERE (host = 'youtube.com' OR host = '.youtube.com' OR host LIKE '%.youtube.com')" + isolation
        ).fetchall()


def file_stamp(path):
    try:
        info = path.stat()
        return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    except FileNotFoundError:
        return None


def copied_cookie_rows(path):
    """Read an exclusively locked profile via an owner-only, short-lived copy.

    Copy DB and WAL, not SHM (SQLite reconstructs its own). Reject concurrent
    source changes rather than claiming a live file copy is an atomic backup.
    The browser should still be closed before running this diagnostic.
    """
    sources = (path, Path(str(path) + "-wal"))
    for _attempt in range(3):
        before = tuple(file_stamp(source) for source in sources)
        if before[0] is None:
            raise LoginProbeError("BROWSER_DATABASE_DISAPPEARED")
        if sum(stamp[2] for stamp in before if stamp) > 128 * 1024 * 1024:
            raise LoginProbeError("BROWSER_DATABASE_TOO_LARGE")
        with private_auth_temporary("login") as temporary:
            snapshot = Path(temporary) / "cookies.sqlite"
            try:
                for source, stamp, suffix in zip(sources, before, ("", "-wal")):
                    if stamp is not None:
                        target = Path(str(snapshot) + suffix)
                        shutil.copyfile(source, target)
                        target.chmod(0o600)
            except FileNotFoundError:
                continue
            if before != tuple(file_stamp(source) for source in sources):
                continue
            return cookie_rows(snapshot, private_copy=True)
    raise LoginProbeError("BROWSER_DATABASE_CHANGING_CLOSE_BROWSER_AND_RETRY")


def read_session(path, now=None, on_snapshot=None, include_scope=False):
    now = int(time.time()) if now is None else now
    try:
        rows = cookie_rows(path)
    except sqlite3.OperationalError as error:
        if (getattr(error, "sqlite_errorcode", 0) & 255) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            raise
        if on_snapshot is not None:
            on_snapshot()
        rows = copied_cookie_rows(path)

    chosen = {}
    ranks = {}
    for name, value, host, cookie_path, expiry, secure in rows:
        if name not in COOKIE_NAMES or not value or any(c in value for c in ("\r", "\n", ";")):
            continue
        if expiry and int(expiry) <= now:
            continue
        domain = host.lstrip(".").lower()
        target = "music.youtube.com"
        if not (target == domain or (host.startswith(".") and target.endswith("." + domain))):
            continue
        cookie_path = cookie_path or "/"
        request_path = "/youtubei/v1/"
        if not (request_path == cookie_path or request_path.startswith(cookie_path.rstrip("/") + "/")):
            continue
        rank = (len(domain), len(cookie_path))
        if name not in chosen or rank > ranks[name]:
            chosen[name] = ({"value": value, "domain": host, "path": cookie_path,
                             "expires": int(expiry or 0), "secure": bool(secure)}
                            if include_scope else value)
            ranks[name] = rank
    return chosen


def headers_for(cookies, authuser):
    from ytmusicapi.helpers import initialize_headers
    secret = cookies.get("__Secure-3PAPISID")
    if not secret:
        raise LoginProbeError("NO_AUTH_COOKIE_SIGN_IN_AT_MUSIC_YOUTUBE")
    origin = "https://music.youtube.com"
    timestamp = str(int(time.time()))
    digest = hashlib.sha1((timestamp + " " + secret + " " + origin).encode()).hexdigest()
    headers = dict(initialize_headers())
    headers.pop("content-encoding", None)
    headers.update({
        "cookie": "; ".join(name + "=" + value for name, value in sorted(cookies.items())),
        "authorization": "SAPISIDHASH " + timestamp + "_" + digest,
        "origin": origin, "x-origin": origin, "x-goog-authuser": str(authuser),
    })
    return headers


def error_summary(error):
    # Never include exception text: HTTP libraries can include request headers.
    result = {"error_type": type(error).__name__}
    if isinstance(error, sqlite3.Error):
        for field in ("sqlite_errorcode", "sqlite_errorname"):
            value = getattr(error, field, None)
            if value is not None:
                result[field] = value
        # Only fixed SQLite diagnostics, never arbitrary exception/query text.
        safe_messages = {
            "unable to open database file", "attempt to write a readonly database",
            "database is locked", "database table is locked", "disk I/O error",
            "database disk image is malformed", "file is not a database",
            "no such table: moz_cookies", "authorization denied",
            "not authorized", "locking protocol",
        }
        if str(error) in safe_messages:
            result["sqlite_message"] = str(error)
    response = getattr(error, "response", None)
    if response is not None:
        result["http_status"] = response.status_code
    return result


def storage_summary(path):
    """Only file availability/permissions; never inspect cookie values for logs."""
    result = {}
    for label, suffix in (("database", ""), ("wal", "-wal"), ("shm", "-shm")):
        candidate = Path(str(path) + suffix)
        try:
            info = candidate.stat()
            result[label] = {
                "exists": True, "bytes": info.st_size,
                "readable": os.access(candidate, os.R_OK),
                "writable": os.access(candidate, os.W_OK),
            }
        except FileNotFoundError:
            result[label] = {"exists": False}
        except OSError as error:
            result[label] = {"error_type": type(error).__name__, "errno": error.errno}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authuser", type=int, choices=range(10), default=0)
    parser.add_argument("--own-webview", action="store_true",
                        help="Read only FelisMusic's own WebView profile, never Sailfish Browser")
    args = parser.parse_args()
    report = {"credentials_saved": False, "account_verified": False,
              "sqlite_version": sqlite3.sqlite_version}
    if args.own_webview:
        candidates = own_profile_databases()
        report["session_source"] = "felismusic_webview"
    else:
        candidates = [Path.home() / relative for relative in BROWSER_DATABASES]
        candidates = [path for path in candidates if path.is_file()]
        report["session_source"] = "sailfish_browser"
    report["browser_databases_found"] = len(candidates)
    if not candidates:
        if args.own_webview:
            report["status"] = "NO_FELISMUSIC_WEBVIEW_DATABASE"
            print(json.dumps(report, indent=2))
            return 1
        raise LoginProbeError("NO_BROWSER_DATABASE_OPEN_SAILFISH_BROWSER_FIRST")
    cookies = None
    errors = []
    for index, candidate in enumerate(candidates):
        try:
            session = read_session(candidate, on_snapshot=lambda: report.update(temporary_browser_snapshot=True))
            if session.get("__Secure-3PAPISID"):
                cookies = session
                break
        except LoginProbeError as error:
            errors.append(str(error))
        except (OSError, sqlite3.Error) as error:
            errors.append(dict(error_summary(error), database_index=index,
                               storage=storage_summary(candidate)))
    if cookies is None:
        report["status"] = "NO_USABLE_BROWSER_SESSION"
        report["read_errors"] = errors
        print(json.dumps(report, indent=2))
        return 1
    report["youtube_cookie_count"] = len(cookies)
    print("YouTube session found; verifying account with Google (credentials stay in memory)...", flush=True)
    from ytmusicapi import YTMusic
    import requests
    from functools import partial
    with requests.Session() as session:
        session.request = partial(session.request, timeout=20)
        api = YTMusic(headers_for(cookies, args.authuser), requests_session=session)
        try:
            account = api.get_account_info()
            if not account.get("accountName"):
                raise LoginProbeError("ACCOUNT_NOT_CONFIRMED")
            report["account_verified"] = True
            report["account_name"] = account["accountName"]
        except Exception as error:
            report["status"] = "ACCOUNT_VERIFICATION_FAILED"
            report.update(error_summary(error))
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 1
        try:
            playlists = api.get_library_playlists(limit=5)
            report["library_access"] = "ok"
            report["playlist_sample_count"] = len(playlists)
        except Exception as error:
            report["library_access"] = "failed"
            report["library_error"] = error_summary(error)
    report["status"] = "VERIFIED_IN_MEMORY"
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except LoginProbeError as error:
        print(json.dumps({"status": str(error), "credentials_saved": False}))
        sys.exit(1)
    except Exception as error:
        print(json.dumps(dict(status="PROBE_FAILED", credentials_saved=False, **error_summary(error))))
        sys.exit(1)
