"""Repair the app's own Gecko profile before its first WebView is loaded."""

import fcntl
import os
from pathlib import Path
import shutil
import stat

from .paths import config_directory, cache_directory, data_directory


_PREFS_MARKER = "__PREFS_WRITTEN__"


def check_root(root, *, create=False):
    if create:
        root.mkdir(parents=True, mode=0o700, exist_ok=True)
    try:
        info = root.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise OSError("Unexpected WebView application directory")
    return True


def acquire_profile_lock():
    """Only one maintenance-aware process may use/reset this profile."""
    directory = config_directory()
    check_root(directory, create=True)
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        info = os.fstat(descriptor)
        if info.st_uid != os.getuid():
            raise OSError("Unexpected WebView lock owner")
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def request_reset():
    directory = config_directory()
    check_root(directory, create=True)
    marker = directory / "reset-webview"
    descriptor = os.open(marker, os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
            raise OSError("Invalid WebView reset marker")
        os.fchmod(descriptor, 0o600)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def finish_pending_reset(on_logout=None):
    """Run before loading LoginPage, and leave the marker on partial failure."""
    config = config_directory()
    cache = cache_directory()
    data = data_directory()
    for root in (config, cache, data):
        check_root(root)
    marker = config / "reset-webview"
    prefs = data / _PREFS_MARKER
    profile = cache / ".mozilla"
    try:
        info = marker.lstat()
    except FileNotFoundError:
        # Gecko stores its preferences marker separately from the cache profile.
        # If the user cleared the cache, do not delete the saved app session.
        if not profile.is_dir() or profile.is_symlink():
            prefs.unlink(missing_ok=True)
        return
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
        raise OSError("Invalid WebView reset marker")
    if on_logout is not None:
        # Complete logout even if the previous process died after marking it.
        on_logout()
    # Explicit logout only: remove our profile, never a symlink target.
    if profile.is_symlink() or (profile.exists() and not profile.is_dir()):
        profile.unlink()
    elif profile.exists():
        shutil.rmtree(profile)
    for name in ("cookies.sqlite", "cookies.sqlite-wal", "cookies.sqlite-shm", "cookies.sqlite-journal"):
        (cache / name).unlink(missing_ok=True)
    prefs.unlink(missing_ok=True)
    marker.unlink()
