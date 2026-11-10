"""RPM payload is portable Python plus ARM64 Deno, never host executables."""

import io
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from prepare_vendor import add_wheel, validate_deno
from install_vendor import install


class VendorTests(unittest.TestCase):
    def wheel(self, name, content=b"data"):
        result = io.BytesIO()
        with zipfile.ZipFile(result, "w") as archive:
            archive.writestr(name, content)
        return result.getvalue()

    def test_rejects_path_escape_and_startup_hook(self):
        for name in ("../escape.py", "/escape.py", "module.pth", "module.so"):
            with self.subTest(name=name), zipfile.ZipFile(io.BytesIO(), "w") as output:
                with self.assertRaises(ValueError):
                    add_wheel(output, self.wheel(name))

    def test_arm_binary_is_checked_without_executing_it(self):
        data = bytearray(64)
        data[:6] = b"\x7fELF\x02\x01"
        struct.pack_into("<H", data, 18, 183)
        validate_deno(data)
        struct.pack_into("<H", data, 18, 62)  # x86_64 host binary
        with self.assertRaises(ValueError):
            validate_deno(data)

    def test_install_retains_licenses_and_sets_executable_mode(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "payload.zip"
            with zipfile.ZipFile(archive, "w") as output:
                add_wheel(output, self.wheel("example-1.dist-info/licenses/LICENSE"))
                output.writestr("bin/deno", b"synthetic")
            install(archive, root / "installed")
            self.assertTrue((root / "installed/python/example-1.dist-info/licenses/LICENSE").exists())
            self.assertEqual((root / "installed/bin/deno").stat().st_mode & 0o777, 0o755)
