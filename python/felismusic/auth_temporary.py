"""Owner-only, crash-recoverable authentication scratch space on Linux."""

from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile

from .paths import config_directory


_TEMP_NAME = re.compile(r"(?:login|playback|session)-[a-z0-9_]{8}")


def auth_temp_root():
    return config_directory() / "auth-temporary"


def open_directory(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(descriptor)
        if info.st_uid != os.getuid() or not stat.S_ISDIR(info.st_mode):
            raise OSError("Authentication directory has unexpected owner/type")
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def same_directory(path, descriptor):
    try:
        current = path.lstat()
    except FileNotFoundError:
        return False
    opened = os.fstat(descriptor)
    return (current.st_dev, current.st_ino) == (opened.st_dev, opened.st_ino)


def clean_locked_root(root):
    # Caller holds the root lock, excluding the creation/locking window.
    for path in root.iterdir():
        if not _TEMP_NAME.fullmatch(path.name):
            continue
        try:
            descriptor = open_directory(path)
        except OSError:
            continue
        try:
            if os.fstat(descriptor).st_mode & 0o077:
                continue
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                continue  # another process/thread still needs the file
            if same_directory(path, descriptor):
                shutil.rmtree(path)
        finally:
            os.close(descriptor)


def cleanup_stale_auth(root=None):
    root = Path(root) if root is not None else auth_temp_root()
    try:
        descriptor = open_directory(root)
    except FileNotFoundError:
        return
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        os.fchmod(descriptor, 0o700)
        clean_locked_root(root)
    finally:
        os.close(descriptor)


@contextmanager
def private_auth_temporary(kind, *, root=None):
    if kind not in {"login", "playback", "session"}:
        raise ValueError("Invalid authentication temporary type")
    root = Path(root) if root is not None else auth_temp_root()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    root_fd = open_directory(root)
    descriptor = None
    directory = None
    try:
        fcntl.flock(root_fd, fcntl.LOCK_EX)
        os.fchmod(root_fd, 0o700)
        clean_locked_root(root)
        directory = Path(tempfile.mkdtemp(prefix=kind + "-", dir=root))
        descriptor = open_directory(directory)
        fcntl.flock(descriptor, fcntl.LOCK_EX)
    except BaseException:
        try:
            if directory is not None:
                shutil.rmtree(directory)
        finally:
            if descriptor is not None:
                os.close(descriptor)
        raise
    finally:
        os.close(root_fd)
    try:
        yield directory
    finally:
        try:
            if same_directory(directory, descriptor):
                shutil.rmtree(directory)
        except FileNotFoundError:
            pass
        finally:
            os.close(descriptor)
