#!/usr/bin/env python3
"""Create a disposable per-user development runtime on the Sailfish phone."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import venv
import zipfile


DENO_VERSION = "2.9.9"
DENO_ARCHIVE_SHA256 = "038787cef2029b4c8260abfea17bbfd7b7af2d62e023d4d629d0006848c36df1"
YTDLP_VERSION = "2026.11.23"
PACKAGES = (f"yt-dlp[default]=={YTDLP_VERSION}", "ytmusicapi==1.12.3")
BASE = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "cz.feliscatus/felismusic/runtime"


def run(arguments, **kwargs):
    return subprocess.run(arguments, check=True, timeout=900, **kwargs)


def download(url, destination):
    with urllib.request.urlopen(url, timeout=60) as response:
        with destination.open("wb") as target:
            shutil.copyfileobj(response, target)


def check_deno_release_checksum(checksum_text):
    fields = checksum_text.split()
    if not fields or fields[0].lower() != DENO_ARCHIVE_SHA256:
        raise ValueError("Deno checksum differs from pinned release digest")
    return DENO_ARCHIVE_SHA256


def unpack_deno(archive, checksum_text, destination):
    """Verify before extracting; never execute an unchecked download."""
    fields = checksum_text.split()
    if not fields or not re.fullmatch(r"[0-9a-fA-F]{64}", fields[0]):
        raise ValueError("Invalid Deno SHA-256 checksum file")
    digest = hashlib.sha256()
    with archive.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != fields[0].lower():
        raise ValueError("Deno SHA-256 mismatch; installation stopped")
    with zipfile.ZipFile(archive) as bundle:
        # Extract exactly one expected file; never use extractall().
        with bundle.open("deno") as source, destination.open("wb") as target:
            shutil.copyfileobj(source, target)
    destination.chmod(0o700)


def prepare_venv(packages):
    environment = BASE / "venv"
    print("Preparing development venv (system GI bindings remain accessible)...", flush=True)
    venv.EnvBuilder(with_pip=True, system_site_packages=True).create(str(environment))
    python = str(environment / "bin/python3")
    run([
        python, "-m", "pip", "--isolated", "--require-virtualenv",
        "--disable-pip-version-check", "install", "--only-binary=:all:",
        "--index-url", "https://pypi.org/simple", *packages,
    ])
    return python


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--login-only", action="store_true", help="Prepare only ytmusicapi; no Deno or audio dependencies")
    args = parser.parse_args()
    if platform.machine() != "aarch64" or sys.version_info < (3, 11):
        raise RuntimeError("Run this script on the aarch64 phone with Python 3.11+")
    if os.geteuid() == 0:
        raise RuntimeError("Run as defaultuser, not root")

    os.umask(0o077)
    BASE.mkdir(parents=True, exist_ok=True)
    if args.login_only:
        python = prepare_venv(("ytmusicapi==1.12.3",))
        run([python, "-B", "-c", "import requests, ytmusicapi; print('Login libraries ready')"])
        print("Login runtime ready: {}".format(BASE), flush=True)
        return
    deno_dir = BASE / "bin"
    deno_dir.mkdir(exist_ok=True)
    deno = deno_dir / "deno"
    expected = "deno {} ".format(DENO_VERSION)
    installed = ""
    if deno.is_file():
        result = subprocess.run(
            [str(deno), "--version"], text=True, capture_output=True, timeout=20,
        )
        if result.returncode == 0:
            installed = result.stdout
    if not installed.startswith(expected):
        print("Downloading and checking Deno {} (Linux ARM64)...".format(DENO_VERSION), flush=True)
        asset = "deno-aarch64-unknown-linux-gnu.zip"
        url = "https://github.com/denoland/deno/releases/download/v{}/{}".format(DENO_VERSION, asset)
        with tempfile.TemporaryDirectory(prefix="deno-", dir=str(BASE)) as temporary:
            stage = Path(temporary)
            checksum = stage / "checksum"
            archive = stage / asset
            download(url + ".sha256sum", checksum)
            download(url, archive)
            candidate = stage / "deno"
            unpack_deno(archive, check_deno_release_checksum(checksum.read_text()), candidate)
            result = run([str(candidate), "--version"], text=True, capture_output=True)
            if not result.stdout.startswith(expected):
                raise RuntimeError("Downloaded Deno returned an unexpected version")
            os.replace(candidate, deno)
    run([str(deno), "--version"])

    python = prepare_venv(PACKAGES)
    # Check imports inside the new runtime, including Gst and EJS.
    check = """
import json, sys
from importlib.metadata import version
import requests, yt_dlp, ytmusicapi, gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst
print(json.dumps({
    'python': sys.version.split()[0],
    'versions': {name: version(name) for name in ('yt-dlp', 'yt-dlp-ejs', 'ytmusicapi', 'requests')},
    'gstreamer': Gst.version_string()
}, indent=2))
"""
    result = run([python, "-B", "-c", check], text=True, capture_output=True)
    # Retain only the small runtime manifest, never account/session data.
    manifest = json.loads(result.stdout)
    manifest["deno"] = DENO_VERSION
    (BASE / "runtime-info.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(result.stdout, end="")
    print("Runtime ready: {}".format(BASE), flush=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        print("Setup failed (exit {}): {}".format(error.returncode, error.stderr or "see output above"), file=sys.stderr)
        sys.exit(1)
    except Exception as error:
        print("Setup failed: {}: {}".format(type(error).__name__, error), file=sys.stderr)
        sys.exit(1)
