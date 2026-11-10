#!/usr/bin/env python3
"""Check Python tooling and actual GStreamer bindings without playing audio."""

import importlib.util
import json
import shutil
import subprocess
import sys


GST_PROBE = """
import json
import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst
Gst.init(None)
print(json.dumps({
    'version': Gst.version_string(),
    'elements': {name: Gst.ElementFactory.find(name) is not None for name in (
        'playbin', 'pulsesink', 'souphttpsrc', 'uridecodebin',
        'avdec_aac', 'faad', 'opusdec', 'vorbisdec', 'qtdemux', 'matroskademux'
    )}
}))
"""


def collect():
    report = {
        "python_tooling": {
            name: importlib.util.find_spec(name) is not None
            for name in ("pip", "ensurepip", "venv", "ssl", "sqlite3", "ctypes")
        },
        "transfer_tools": {
            name: shutil.which(name) for name in ("curl", "wget", "tar", "unzip")
        },
    }
    try:
        import ssl
        context = ssl.create_default_context()
        report["tls"] = {
            "library": ssl.OPENSSL_VERSION,
            "trusted_certificates": context.cert_store_stats(),
        }
    except Exception as error:
        report["tls"] = {"error": type(error).__name__}

    try:
        result = subprocess.run(
            [sys.executable, "-B", "-c", GST_PROBE],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True, timeout=20,
        )
        if result.returncode:
            report["gstreamer"] = {
                "exit_code": result.returncode,
                "error": result.stderr.strip()[-2000:],
            }
        else:
            report["gstreamer"] = json.loads(result.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        report["gstreamer"] = {"error": type(error).__name__}
    return report


if __name__ == "__main__":
    json.dump(collect(), sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
