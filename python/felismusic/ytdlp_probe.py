"""Fixed child-process probe; launched by the RPM-owned native executable."""

import sys
from pathlib import Path


def main():
    if len(sys.argv) != 5:
        return 2
    candidate, packages, deno, version = sys.argv[1:]
    sys.path[:0] = [candidate, packages]
    try:
        from yt_dlp import YoutubeDL
        from yt_dlp.version import __version__
        from yt_dlp.extractor.youtube._base import INNERTUBE_CLIENTS
        from yt_dlp.utils._jsruntime import DenoJsRuntime
        from yt_dlp_ejs.yt import solver
    except Exception:
        return 10
    try:
        if (__version__ != version or not callable(YoutubeDL)
                or Path(sys.modules["yt_dlp"].__file__).resolve().parent.parent != Path(candidate).resolve()):
            return 11
        if (not Path(solver.__file__).resolve().is_relative_to(Path(candidate).resolve() / "yt_dlp_ejs")
                or not (solver.core() and solver.lib())):
            return 12
        runtime = DenoJsRuntime(deno).info
        if not (runtime and runtime.supported):
            return 13
    except Exception:
        return 14
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
