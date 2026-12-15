#!/usr/bin/env python3
"""Prepare the ARM64 RPM payload on the build host; no phone venv or host pip."""

import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import struct
import tempfile
import tarfile
import sys
import urllib.request
import zipfile

from setup_device_runtime import (DENO_VERSION, DENO_ARCHIVE_SHA256, YTDLP_VERSION,
                                  check_deno_release_checksum, unpack_deno)

ROOT = Path(__file__).resolve().parents[1]
# Pure Python wheels. Optional native yt-dlp extras are not needed for AAC audio.
PACKAGES = {
    "yt-dlp": YTDLP_VERSION, "yt-dlp-ejs": "0.8.0", "ytmusicapi": "1.12.3",
    "requests": "2.34.2", "urllib3": "2.8.0", "certifi": "2026.10.23",
    "charset-normalizer": "3.5.2", "idna": "3.20",
}

CAST_PACKAGES = {"PyChromecast":"14.1.1", "zeroconf":"0.154.0", "protobuf":"7.36.2", "casttube":"0.2.1", "ifaddr":"0.2.0"}
PACKAGES.update(CAST_PACKAGES)


def add_zeroconf_source(output, data, version):
    # Upstream ships C accelerators but retains complete pure-Python sources.
    # Avoid shipping host ELF or requiring a Cython compiler on the phone.
    prefix="zeroconf-"+version+"/"
    with tarfile.open(fileobj=io.BytesIO(data),mode="r:gz") as archive:
        for member in archive.getmembers():
            name=safe_name(member.name)
            if not member.isfile():continue
            if name.startswith(prefix+"src/zeroconf/") and (name.endswith((".py",".pyi")) or name.endswith("py.typed")):
                output.writestr("python/"+name[len(prefix+"src/"):],archive.extractfile(member).read())
            elif name==prefix+"PKG-INFO":
                output.writestr("python/zeroconf-"+version+".dist-info/METADATA",archive.extractfile(member).read())
            elif name.startswith(prefix) and Path(name).name.startswith("COPYING"):
                output.writestr("licenses/zeroconf/"+Path(name).name,archive.extractfile(member).read())


def runtime_current(path):
    try:
        with zipfile.ZipFile(path) as bundle:info=json.loads(bundle.read("runtime-info.json"))
        return (info.get("deno", {}).get("version") == DENO_VERSION
                and info.get("deno", {}).get("archive_sha256") == DENO_ARCHIVE_SHA256
                and all(info.get("packages",{}).get(name,{}).get("version")==version for name,version in PACKAGES.items()))
    except (OSError,ValueError,KeyError,zipfile.BadZipFile):return False



def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def safe_name(name):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name or not name:
        raise ValueError("Unsafe archive path")
    return str(path)


def add_wheel(output, data):
    with zipfile.ZipFile(io.BytesIO(data)) as wheel:
        for member in wheel.infolist():
            name = safe_name(member.filename)
            if member.is_dir():
                continue
            # Wheel shared data (man pages, shell completions) is not importable.
            # Preserve .dist-info including all bundled licenses and metadata.
            if any(part.endswith(".data") for part in PurePosixPath(name).parts):
                continue
            if name.endswith((".so", ".pyd", ".pth")):
                raise ValueError("Expected a pure Python wheel without startup hooks")
            output.writestr("python/" + name, wheel.read(member))


def validate_deno(data):
    # ELF64 little endian, EM_AARCH64. Never try to execute ARM64 on the host.
    if len(data) < 20 or data[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", data, 18)[0] != 183:
        raise ValueError("Deno is not a Linux ARM64 executable")


def main(update=False):
    directory = ROOT / "vendor"
    directory.mkdir(exist_ok=True)
    manifest = {"architecture": "aarch64", "python": "3.11", "packages": {}}
    existing = directory / "runtime.zip"
    if update and existing.is_file():
        with zipfile.ZipFile(existing) as previous:manifest=json.loads(previous.read("runtime-info.json"))
        # Adding new packages is incremental; replacing old versions rebuilds the
        # bundle so obsolete files and duplicate ZIP members cannot survive.
        if (manifest.get("deno", {}).get("version") != DENO_VERSION
                or manifest.get("deno", {}).get("archive_sha256") != DENO_ARCHIVE_SHA256
                or any(name in manifest.get("packages", {}) and manifest["packages"][name]["version"] != version
                       for name, version in PACKAGES.items())):
            update=False
            manifest={"architecture":"aarch64", "python":"3.11", "packages":{}}
    else:update=False
    with tempfile.TemporaryDirectory(prefix="prepare-", dir=str(directory)) as temporary:
        stage = Path(temporary)
        candidate = stage / "runtime.zip"
        with zipfile.ZipFile(candidate, "w", compression=zipfile.ZIP_DEFLATED) as output:
            if update:
                with zipfile.ZipFile(existing) as previous:
                    for entry in previous.infolist():
                        if entry.filename!="runtime-info.json":output.writestr(entry,previous.read(entry))
            for name, version in PACKAGES.items():
                if update and manifest.get("packages",{}).get(name,{}).get("version")==version:continue
                print("Preparing {} {}…".format(name, version), flush=True)
                metadata = json.loads(fetch("https://pypi.org/pypi/{}/{}/json".format(name, version)))
                wheels = [item for item in metadata["urls"] if item["filename"].endswith("-none-any.whl")]
                if name=="zeroconf":
                    wheels=[item for item in metadata["urls"] if item["packagetype"]=="sdist"]
                if len(wheels) != 1:
                    raise ValueError("Expected exactly one portable source for " + name)
                wheel = wheels[0]
                data = fetch(wheel["url"])
                digest = hashlib.sha256(data).hexdigest()
                if digest != wheel["digests"]["sha256"]:
                    raise ValueError("Wheel SHA-256 mismatch: " + name)
                if name=="zeroconf":add_zeroconf_source(output,data,version)
                else:add_wheel(output, data)
                manifest["packages"][name] = {"version": version, "file": wheel["filename"], "sha256": digest}
            if not update:
                print("Preparing Deno {} for ARM64…".format(DENO_VERSION), flush=True)
                url = "https://github.com/denoland/deno/releases/download/v{}/deno-aarch64-unknown-linux-gnu.zip".format(DENO_VERSION)
                archive = stage / "deno.zip"
                archive.write_bytes(fetch(url))
                checksum = check_deno_release_checksum(fetch(url + ".sha256sum").decode("ascii"))
                deno = stage / "deno"
                unpack_deno(archive, checksum, deno)
                data = deno.read_bytes()
                validate_deno(data)
                output.writestr("bin/deno", data)
                manifest["deno"] = {"version": DENO_VERSION, "archive_sha256": checksum.split()[0]}
                license_url = "https://raw.githubusercontent.com/denoland/deno/v{}/LICENSE.md".format(DENO_VERSION)
                output.writestr("licenses/DENO-LICENSE.md", fetch(license_url))
            output.writestr("runtime-info.json", json.dumps(manifest, indent=2) + "\n")
        os.replace(candidate, directory / "runtime.zip")
    print("RPM payload ready: vendor/runtime.zip (no phone changes)")


if __name__ == "__main__":
    if "--check" in sys.argv:sys.exit(0 if runtime_current(ROOT/"vendor/runtime.zip") else 1)
    main(update="--update" in sys.argv)
