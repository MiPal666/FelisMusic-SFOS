"""Changing RPM build identity must recompile an incremental build's version."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
QMAKE=shutil.which('qmake6') or shutil.which('qmake')


@unittest.skipUnless(QMAKE and shutil.which('make') and shutil.which('g++'), 'Host qmake/make/C++ needed')
class BuildVersionTests(unittest.TestCase):
    def test_incremental_build_refreshes_version_without_touching_cpp_source(self):
        lines=(ROOT/'harbour-felismusic.pro').read_text().splitlines()
        start=next(i for i,l in enumerate(lines) if l.startswith('isEmpty(FELISMUSIC_VERSION)'))
        end=next(i for i,l in enumerate(lines) if l.startswith('INCLUDEPATH += $$OUT_PWD'))
        with tempfile.TemporaryDirectory(prefix='felismusic-version-') as temp:
            directory=Path(temp)
            (directory/'src').mkdir()
            shutil.copyfile(ROOT/'src/felismusic_version.h.in',directory/'src/felismusic_version.h.in')
            (directory/'main.cpp').write_text('#include <cstdio>\n#include "felismusic_version.h"\nint main(){puts(FELISMUSIC_VERSION);}\n')
            before=(directory/'main.cpp').stat().st_mtime_ns
            (directory/'version.pro').write_text('TEMPLATE = app\nTARGET = version-check\nCONFIG -= qt app_bundle\nSOURCES = main.cpp\n'+'\n'.join(lines[start:end+1])+'\n')
            for version in ['0.1.0-18','0.1.0-19']:
                for cmd in [[QMAKE,'version.pro','FELISMUSIC_VERSION='+version],['make']]:
                    result=subprocess.run(cmd,cwd=directory,capture_output=True,text=True,timeout=30)
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                result=subprocess.run([str(directory/'version-check')],capture_output=True,text=True,timeout=5)
                self.assertEqual(result.stdout.strip(),version)
            self.assertEqual((directory/'main.cpp').stat().st_mtime_ns,before)
