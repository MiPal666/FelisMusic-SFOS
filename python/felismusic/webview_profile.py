"""Defer logout profile deletion until the next process, before Gecko starts."""

from pathlib import Path
import shutil

from .paths import config_directory, cache_directory


def request_reset():
    directory = config_directory()
    directory.mkdir(parents=True, mode=0o700, exist_ok=True)
    marker = directory / "reset-webview"
    marker.touch(mode=0o600)


def finish_pending_reset():
    marker = config_directory() / "reset-webview"
    if not marker.exists():
        return
    # Only the app's own Gecko profile; audio and other Felis apps are untouched.
    profile = cache_directory() / ".mozilla"
    if profile.is_symlink():
        profile.unlink()
    elif profile.exists():
        shutil.rmtree(profile)
    for name in ("cookies.sqlite", "cookies.sqlite-wal", "cookies.sqlite-shm"):
        (cache_directory() / name).unlink(missing_ok=True)
    marker.unlink()  # Keep the marker if cleanup fails, and refuse initialization.
