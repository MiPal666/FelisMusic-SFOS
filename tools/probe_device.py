#!/usr/bin/env python3
"""Read-only environment inventory; no network, credentials or file writes."""

import importlib.util
import json
import platform
import re
import shutil
import subprocess
import sys


def collect():
    modules = {}
    for name in ("ytmusicapi", "yt_dlp", "requests", "gi", "pyotherside", "dbus"):
        try:
            modules[name] = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError, AttributeError):
            modules[name] = False

    report = {
        "python": platform.python_version(),
        "architecture": platform.machine(),
        "modules_present_not_import_tested": modules,
        "executables": {
            name: shutil.which(name)
            for name in ("python3", "deno", "node", "nodejs", "qjs", "yt-dlp", "gst-inspect-1.0", "rpm")
        },
    }
    try:
        from importlib import metadata
        versions = {}
        for name in ("ytmusicapi", "yt-dlp", "requests"):
            try:
                versions[name] = metadata.version(name)
            except metadata.PackageNotFoundError:
                versions[name] = None
        report["python_distribution_versions"] = versions
    except ImportError:
        report["python_distribution_versions"] = "importlib.metadata unavailable"

    rpm = report["executables"]["rpm"]
    if rpm:
        try:
            result = subprocess.run(
                [rpm, "-qa", "--qf", "%{NAME} %{VERSION}-%{RELEASE} %{ARCH}\\n"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                universal_newlines=True, timeout=30,
            )
            if result.returncode:
                report["rpm_query"] = "failed (exit {})".format(result.returncode)
            else:
                relevant = re.compile(
                    r"^(sailfish-release|sailfishsilica|libsailfishapp|"
                    r"python3(?:[0-9]*)(?: |-(?:base|libs|gobject|pyotherside|dbus|requests|yt-dlp|ytmusicapi)(?: |-))|"
                    r"pyotherside|qt5.*(multimedia|declarative)|"
                    r"gstreamer|deno|nodejs|yt-dlp)", re.IGNORECASE,
                )
                report["relevant_packages"] = sorted(
                    line for line in result.stdout.splitlines() if relevant.search(line)
                )
        except (OSError, subprocess.TimeoutExpired) as error:
            report["rpm_query"] = type(error).__name__
    return report


if __name__ == "__main__":
    json.dump(collect(), sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
