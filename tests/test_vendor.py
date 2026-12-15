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

    def test_zeroconf_source_keeps_python_and_license_without_host_extensions(self):
        import tarfile
        from prepare_vendor import add_zeroconf_source
        source=io.BytesIO()
        with tarfile.open(fileobj=source,mode='w:gz') as archive:
            for name in ('src/zeroconf/__init__.py','src/zeroconf/core.so','COPYING','PKG-INFO'):
                member=tarfile.TarInfo('zeroconf-1/'+name);member.size=4
                archive.addfile(member,io.BytesIO(b'data'))
        target=io.BytesIO()
        with zipfile.ZipFile(target,'w') as archive:add_zeroconf_source(archive,source.getvalue(),'1')
        with zipfile.ZipFile(target) as archive:
            self.assertIn('python/zeroconf/__init__.py',archive.namelist())
            self.assertIn('licenses/zeroconf/COPYING',archive.namelist())
            self.assertFalse(any(name.endswith('.so') for name in archive.namelist()))

    def test_runtime_manifest_detects_missing_cast_dependencies(self):
        import json
        from prepare_vendor import DENO_VERSION, DENO_ARCHIVE_SHA256, PACKAGES, runtime_current
        with tempfile.TemporaryDirectory() as folder:
            bundle=Path(folder)/'runtime.zip'
            packages={name:{'version':version} for name,version in PACKAGES.items()}
            for complete in (False,True):
                data=dict(packages)
                if not complete:data.pop('PyChromecast')
                with zipfile.ZipFile(bundle,'w') as archive:archive.writestr('runtime-info.json',json.dumps({'packages':data, 'deno':{'version':DENO_VERSION, 'archive_sha256':DENO_ARCHIVE_SHA256}}))
                self.assertEqual(runtime_current(bundle),complete)

    def test_runtime_manifest_detects_missing_or_stale_deno(self):
        import json
        from prepare_vendor import DENO_VERSION, DENO_ARCHIVE_SHA256, PACKAGES, runtime_current
        with tempfile.TemporaryDirectory() as folder:
            bundle = Path(folder) / "runtime.zip"
            packages = {name: {"version": version} for name, version in PACKAGES.items()}
            for deno in ({}, {"version": "0.0.0"}, {"version": DENO_VERSION},
                         {"version": DENO_VERSION, "archive_sha256": "0" * 64},
                         {"version": DENO_VERSION, "archive_sha256": DENO_ARCHIVE_SHA256}):
                with zipfile.ZipFile(bundle, "w") as archive:
                    archive.writestr("runtime-info.json", json.dumps({"packages": packages, "deno": deno}))
                self.assertEqual(runtime_current(bundle),
                                 deno == {"version": DENO_VERSION, "archive_sha256": DENO_ARCHIVE_SHA256})
