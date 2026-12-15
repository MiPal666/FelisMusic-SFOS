"""Verified browser-session import, private persistence and explicit logout.

No password handling. The browser is read only on an explicit import. A failed
verification leaves the previous session intact. Do network work off the UI thread.
"""

from contextlib import contextmanager
from functools import partial
import http.cookiejar
import json
import os
from pathlib import Path
import stat
import tempfile
from threading import RLock
import time

from . import browser_login
from .paths import config_directory
from .auth_temporary import private_auth_temporary


class SessionError(Exception):
    """A fixed, credential-free error code safe to expose in a status message."""


class ImportCancelled(SessionError):
    pass


def default_directory():
    return config_directory() / "auth"


def cookie_values(record):
    now = int(time.time())
    result = {}
    for name, cookie in record["cookies"].items():
        if not cookie["expires"] or cookie["expires"] > now:
            result[name] = cookie["value"]
    if not result.get("__Secure-3PAPISID"):
        raise SessionError("SESSION_EXPIRED_REIMPORT_BROWSER")
    return result


@contextmanager
def api_for(record, *, cancelled=None):
    import requests
    from ytmusicapi import YTMusic
    with requests.Session() as network:
        request = partial(network.request, timeout=20)
        def checked_request(*args, **kwargs):
            if cancelled is not None and cancelled():
                raise ImportCancelled("REQUEST_CANCELLED")
            response = request(*args, **kwargs)
            if cancelled is not None and cancelled():
                response.close()
                raise ImportCancelled("REQUEST_CANCELLED")
            return response
        network.request = checked_request
        headers = browser_login.headers_for(cookie_values(record), record["authuser"])
        yield YTMusic(headers, requests_session=network)


def verify_account(record):
    try:
        with api_for(record) as api:
            account = api.get_account_info()
        name = account.get("accountName")
        if not isinstance(name, str) or not name.strip():
            raise SessionError("ACCOUNT_NOT_CONFIRMED")
        return name
    except SessionError:
        raise
    except Exception:
        # Neither headers nor raw HTTP exception text belongs in the UI/log.
        raise SessionError("ACCOUNT_VERIFICATION_FAILED_SESSION_KEPT") from None


class SessionStore:
    def __init__(self, directory=None, verifier=None):
        self.directory = Path(directory) if directory is not None else default_directory()
        self.path = self.directory / "session.json"
        self._verify = verifier or verify_account
        self._lock = RLock()
        self._generation = 0

    @staticmethod
    def validate(record):
        if not isinstance(record, dict) or record.get("format") != 1:
            raise SessionError("INVALID_SESSION")
        if type(record.get("authuser")) is not int or not 0 <= record["authuser"] <= 9:
            raise SessionError("INVALID_SESSION")
        cookies = record.get("cookies")
        if not isinstance(cookies, dict) or not 1 <= len(cookies) <= len(browser_login.COOKIE_NAMES):
            raise SessionError("INVALID_SESSION")
        for name, cookie in cookies.items():
            if name not in browser_login.COOKIE_NAMES or not isinstance(cookie, dict):
                raise SessionError("INVALID_SESSION")
            value = cookie.get("value")
            if not isinstance(value, str) or not value or any(c in value for c in "\r\n\t;"):
                raise SessionError("INVALID_SESSION")
            domain, path = cookie.get("domain"), cookie.get("path")
            if not isinstance(domain, str) or domain not in (".youtube.com", ".music.youtube.com", "music.youtube.com"):
                raise SessionError("INVALID_SESSION_SCOPE")
            if not isinstance(path, str) or any(c in path for c in "\r\n\t") or not path.startswith("/"):
                raise SessionError("INVALID_SESSION_SCOPE")
            if not "/youtubei/v1/".startswith(path.rstrip("/") + "/"):
                raise SessionError("INVALID_SESSION_SCOPE")
            if type(cookie.get("expires")) is not int or cookie["expires"] < 0 or type(cookie.get("secure")) is not bool:
                raise SessionError("INVALID_SESSION")
        return record

    def _load(self):
        try:
            metadata = self.path.lstat()
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_mode & 0o077 or metadata.st_uid != os.getuid():
                raise SessionError("SESSION_FILE_NOT_PRIVATE")
            if metadata.st_size > 512 * 1024:
                raise SessionError("INVALID_SESSION")
            record = self.validate(json.loads(self.path.read_text()))
            if not isinstance(record.get("account_name"), str) or not record["account_name"]:
                raise SessionError("INVALID_SESSION")
            cookie_values(record)
            return record
        except FileNotFoundError:
            raise SessionError("NO_SAVED_SESSION") from None
        except (OSError, ValueError, TypeError):
            raise SessionError("SESSION_READ_FAILED") from None

    def _save(self, record):
        self.directory.mkdir(parents=True, mode=0o700, exist_ok=True)
        if self.directory.is_symlink() or self.directory.stat().st_uid != os.getuid():
            raise SessionError("SESSION_DIRECTORY_NOT_PRIVATE")
        self.directory.chmod(0o700)
        with private_auth_temporary("session", root=self.directory.parent / "auth-temporary") as directory:
            descriptor, temporary = tempfile.mkstemp(prefix=".session-", dir=directory)
            with os.fdopen(descriptor, "w", encoding="utf-8") as output:
                json.dump(record, output, ensure_ascii=False)
                output.write("\n")
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, self.path)

    def import_browser(self, *, home=None, authuser=0, cancelled=None):
        home = Path(home) if home is not None else Path.home()
        return self._import_paths([home / relative for relative in browser_login.BROWSER_DATABASES],
                                  authuser=authuser, cancelled=cancelled)

    def import_webview(self, *, home=None, authuser=0, cancelled=None):
        """Import only this application's own WebView, with no system-browser fallback."""
        try:
            paths = browser_login.protect_own_profile(home)
        except (OSError, browser_login.LoginProbeError):
            raise SessionError("COOKIE_FILE_NOT_PRIVATE") from None
        return self._import_paths(paths, authuser=authuser, cancelled=cancelled)

    def _import_paths(self, paths, *, authuser, cancelled):
        def check():
            if cancelled is not None and cancelled():
                raise ImportCancelled("IMPORT_CANCELLED")
        check()
        with self._lock:
            generation = self._generation
        found = None
        for path in paths:
            if not path.is_file():
                continue
            try:
                cookies = browser_login.read_session(path, include_scope=True)
                if cookies.get("__Secure-3PAPISID"):
                    found = cookies
                    break
            except (OSError, browser_login.LoginProbeError, browser_login.sqlite3.Error):
                continue
        if found is None:
            raise SessionError("NO_USABLE_BROWSER_SESSION")
        check()
        record = self.validate({"format": 1, "authuser": authuser, "cookies": found})
        cookie_values(record)
        name = self._verify(record)
        if not isinstance(name, str) or not name.strip():
            raise SessionError("ACCOUNT_NOT_CONFIRMED")
        record.update(account_name=name, imported_at=int(time.time()))
        with self._lock:
            check()
            if generation != self._generation:
                raise ImportCancelled("IMPORT_CANCELLED")
            self._save(record)
            self._generation += 1
        return {"credentials_saved": True, "account_verified": True, "account_name": name,
                "status": "IMPORTED_AND_VERIFIED"}

    def cancel_import(self):
        with self._lock:
            self._generation += 1

    def check_saved(self):
        with self._lock:
            record, generation = self._load(), self._generation
        name = self._verify(record)
        with self._lock:
            if generation != self._generation:
                raise ImportCancelled("CHECK_CANCELLED")
        return {"credentials_saved": True, "account_verified": True, "account_name": name,
                "status": "SAVED_SESSION_VERIFIED"}

    @contextmanager
    def api(self, *, cancelled=None):
        with self._lock:
            record = self._load()
        with api_for(record, cancelled=cancelled) as api:
            yield api

    @contextmanager
    def playback_credentials(self):
        """Scoped temporary Netscape jar for yt-dlp; never broad Cookie headers."""
        with self._lock:
            record = self._load()
        live = cookie_values(record)
        with private_auth_temporary("playback", root=self.directory.parent / "auth-temporary") as temporary:
            path = Path(temporary) / "cookies.txt"
            descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(descriptor)
            jar = http.cookiejar.MozillaCookieJar(str(path))
            for name in live:
                cookie = record["cookies"][name]
                domain = cookie["domain"]
                jar.set_cookie(http.cookiejar.Cookie(
                    version=0, name=name, value=cookie["value"], port=None, port_specified=False,
                    domain=domain, domain_specified=domain.startswith("."), domain_initial_dot=domain.startswith("."),
                    path=cookie["path"], path_specified=True, secure=cookie["secure"],
                    expires=cookie["expires"] or None, discard=not cookie["expires"],
                    comment=None, comment_url=None, rest={}, rfc2109=False,
                ))
            jar.save(ignore_discard=True)
            from ytmusicapi.helpers import initialize_headers
            yield {"cookie_file": str(path), "auth_headers": {"User-Agent": initialize_headers()["user-agent"]}}

    def logout(self):
        with self._lock:
            self._generation += 1
            self.path.unlink(missing_ok=True)
        return {"credentials_saved": False, "account_verified": False, "status": "SIGNED_OUT_OF_APP"}
