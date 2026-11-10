"""User directories shared by the Qt and Sailjail application identity."""

import os
from pathlib import Path


IDENTITY = Path("cz.feliscatus/felismusic")


def config_directory():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / IDENTITY


def data_directory():
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / IDENTITY


def cache_directory():
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / IDENTITY
