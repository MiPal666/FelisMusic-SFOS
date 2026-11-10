#!/usr/bin/env python3
"""Build the phone session test from the real application modules, without secrets."""

from pathlib import Path
import zipfile


def build():
    root = Path(__file__).resolve().parents[1]
    output = root / "dist/felismusic-login-test.pyz"
    output.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        bundle.write(root / "tools/session_cli.py", "__main__.py")
        for name in ("__init__.py", "browser_login.py", "session.py", "paths.py"):
            bundle.write(root / "python/felismusic" / name, "felismusic/" + name)
        bundle.write(root / "LICENSE", "LICENSE")
    print(output)


if __name__ == "__main__":
    build()
