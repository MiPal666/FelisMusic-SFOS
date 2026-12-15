"""Install a private yt-dlp update without changing the running interpreter."""

from email.parser import BytesParser
import fcntl
from hashlib import sha256
from importlib import import_module, invalidate_caches
from importlib.metadata import distributions
from io import BytesIO
import json
import os
import stat
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
from uuid import uuid4
from zipfile import ZipFile


_STABLE_VERSION = r"[0-9]{1,4}(?:\.[0-9]{1,4}){2}"
_UPDATE_DIRECTORY = re.compile(rf"({_STABLE_VERSION})-[0-9a-f]{{32}}")


def version_key(version):
    if not re.fullmatch(_STABLE_VERSION, version):
        raise ValueError("Expected a stable version")
    return tuple(map(int, version.split(".")))


def bundled_version(packages):
    return next(distributions(name="yt-dlp", path=[str(packages)])).version


_MANIFEST = ".felismusic-integrity.json"
_MAX_FILES = 20000
_MAX_CONTENT = 128 * 1024 * 1024
_MAX_MANIFEST = 8 * 1024 * 1024


def private_directory(path, *, create=False):
    if create:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise ValueError("Invalid update directory")
    if create:
        path.chmod(0o700)
    elif info.st_mode & 0o077:
        raise ValueError("Update directory is not private")


def content_hashes(root):
    """Hash the complete extracted tree without importing any Python code."""
    private_directory(root)
    hashes = {}
    total = 0

    def walk_error(error):
        raise error

    for folder, directories, files in os.walk(root, followlinks=False, onerror=walk_error):
        for name in directories + files:
            path = Path(folder) / name
            info = path.lstat()
            if info.st_uid != os.getuid() or info.st_mode & 0o022:
                raise ValueError("Untrusted update permissions")
            if name in directories:
                if not stat.S_ISDIR(info.st_mode):
                    raise ValueError("Unexpected update directory entry")
                continue
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("Unexpected update file")
            relative = path.relative_to(root).as_posix()
            if relative == _MANIFEST:
                continue
            total += info.st_size
            if len(hashes) >= _MAX_FILES or total > _MAX_CONTENT:
                raise ValueError("Extracted update is too large")
            with path.open("rb") as source:
                data = source.read(info.st_size + 1)
            if len(data) != info.st_size:
                raise ValueError("Update changed during verification")
            hashes[relative] = sha256(data).hexdigest()
    return hashes


def seal_update(root):
    root.chmod(0o700)
    hashes = content_hashes(root)
    with (root / _MANIFEST).open("x", encoding="utf-8") as output:
        json.dump(hashes, output, sort_keys=True)


def verify_integrity(root):
    """Detect local corruption; this is not a signature against the owner."""
    try:
        private_directory(root)
        manifest = root / _MANIFEST
        info = manifest.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o022 or info.st_size > _MAX_MANIFEST):
            return False
        with manifest.open("rb") as source:
            data = source.read(_MAX_MANIFEST + 1)
        if len(data) > _MAX_MANIFEST:
            return False
        expected = json.loads(data)
        return isinstance(expected, dict) and bool(expected) and expected == content_hashes(root)
    except (OSError, ValueError, RecursionError):
        return False


# Keep the selected directory locked for the process lifetime: lazy imports
# may still need files long after the initial import.
_active_update_fds = []


def lock_update(path, mode):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(descriptor, mode)
        current = path.lstat()
        opened = os.fstat(descriptor)
        if (current.st_dev, current.st_ino) != (opened.st_dev, opened.st_ino):
            raise OSError("Update directory changed")
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def prune_updates(updates):
    """Keep two verified releases and any in-use/legacy copies."""
    try:
        private_directory(updates)
        candidates = sorted(
            ((version_key(match[1]), path) for path in updates.iterdir()
             if (match := _UPDATE_DIRECTORY.fullmatch(path.name))),
            reverse=True)
    except (OSError, ValueError):
        return
    retained = 0
    for _, path in candidates:
        if not verify_integrity(path):
            # Legacy versions may be needed for rollback to an older RPM.
            continue
        retained += 1
        if retained <= 2:
            continue
        try:
            descriptor = lock_update(path, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            continue
        try:
            if verify_integrity(path):
                shutil.rmtree(path)
        except OSError:
            pass
        finally:
            os.close(descriptor)


def load_version(packages, updates):
    bundled = version_key(bundled_version(packages))
    candidates = []
    try:
        private_directory(updates)
        for path in updates.iterdir():
            match = _UPDATE_DIRECTORY.fullmatch(path.name)
            if match and path.is_dir():
                key = version_key(match[1])
                if key > bundled:
                    candidates.append((key, path))
    except (OSError, ValueError):
        pass

    for key, path in sorted(candidates, reverse=True):
        try:
            descriptor = lock_update(path, fcntl.LOCK_SH)
        except OSError:
            continue
        if not verify_integrity(path):
            os.close(descriptor)
            continue
        finders = sys.meta_path[:]
        sys.path.insert(0, str(path))
        invalidate_caches()
        try:
            module = import_module("yt_dlp")
            version = import_module("yt_dlp.version").__version__
            if (version_key(version) != key or not callable(module.YoutubeDL)
                    or Path(module.__file__).resolve().parent.parent != path.resolve()):
                raise ImportError("Invalid yt-dlp update")
            from yt_dlp.extractor.youtube._base import INNERTUBE_CLIENTS
            from yt_dlp_ejs.yt import solver
            if (not Path(solver.__file__).resolve().is_relative_to(path.resolve() / "yt_dlp_ejs")
                    or not (solver.core() and solver.lib())):
                raise ImportError("Invalid yt-dlp solver update")
            _active_update_fds.append(descriptor)
            return version
        except Exception:
            os.close(descriptor)
            sys.path.remove(str(path))
            sys.meta_path[:] = finders
            for name in list(sys.modules):
                if name.split(".", 1)[0] in {"yt_dlp", "yt_dlp_ejs", "yt_dlp_plugins"}:
                    sys.modules.pop(name, None)

    from yt_dlp.version import __version__
    return __version__


_METADATA_LIMIT = 16 * 1024 * 1024
_PYPI_HOSTS = {"pypi.org", "files.pythonhosted.org"}


def require_https_host(url, host):
    parsed = urlsplit(url)
    if host not in _PYPI_HOSTS or parsed.scheme != "https" or parsed.netloc != host:
        raise ValueError("Unexpected PyPI URL")


class PyPIRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require_https_host(newurl, urlsplit(req.full_url).netloc)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def urlopen(url, *, timeout):
    host = urlsplit(url).netloc
    require_https_host(url, host)
    response = build_opener(PyPIRedirectHandler()).open(url, timeout=timeout)
    try:
        require_https_host(response.geturl(), host)
    except Exception:
        response.close()
        raise
    return response


def release_metadata(project, version=None):
    suffix = "/" + version if version is not None else ""
    with urlopen(f"https://pypi.org/pypi/{project}{suffix}/json", timeout=20) as response:
        data = response.read(_METADATA_LIMIT + 1)
    if len(data) > _METADATA_LIMIT:
        raise ValueError("PyPI metadata is too large")
    return json.loads(data)


def unpack_wheel(release, package, version, target):
    filename = f"{package}-{version}-py3-none-any.whl"
    wheel = next(item for item in release["urls"]
                 if item["filename"] == filename and not item.get("yanked", False))
    url = urlsplit(wheel["url"])
    if url.scheme != "https" or url.netloc != "files.pythonhosted.org":
        raise ValueError("Expected a PyPI wheel URL")
    limit = 32 * 1024 * 1024
    with urlopen(wheel["url"], timeout=25) as response:
        data = response.read(limit + 1)
    if len(data) > limit or sha256(data).hexdigest() != wheel["digests"]["sha256"]:
        raise ValueError("Invalid wheel download")
    metadata = f"{package}-{version}.dist-info"
    with ZipFile(BytesIO(data)) as archive:
        if sum(member.file_size for member in archive.infolist()) > 2 * limit:
            raise ValueError("Wheel is too large")
        for member in archive.infolist():
            path = PurePosixPath(member.filename)
            if path.is_absolute() or ".." in path.parts or not path.parts or "\\" in member.filename:
                raise ValueError("Unsafe wheel path")
            if member.is_dir() or path.parts[0] not in {package, metadata}:
                continue
            destination = target.joinpath(*path.parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, destination.open("xb") as output:
                shutil.copyfileobj(source, output)
    return BytesParser().parsebytes((target / metadata / "METADATA").read_bytes())


def validate_update(candidate, packages, deno, version):
    # Import in a separate process and use the same Python and Deno as on the phone.
    probe = """
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:3]
from yt_dlp import YoutubeDL
from yt_dlp.version import __version__
from yt_dlp.extractor.youtube._base import INNERTUBE_CLIENTS
from yt_dlp.utils._jsruntime import DenoJsRuntime
from yt_dlp_ejs.yt import solver
runtime = DenoJsRuntime(sys.argv[3]).info
if (__version__ != sys.argv[4]
        or Path(sys.modules['yt_dlp'].__file__).resolve().parent.parent != Path(sys.argv[1]).resolve()
        or not Path(solver.__file__).resolve().is_relative_to(Path(sys.argv[1]).resolve() / 'yt_dlp_ejs')
        or not (runtime and runtime.supported and solver.core() and solver.lib())):
    raise SystemExit(1)
"""
    subprocess.run(["/usr/bin/python3", "-I", "-B", "-c", probe,
                    str(candidate), str(packages), str(deno), version],
                   check=True, timeout=30, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# Only fixed stage names, exception types and numeric status codes are logged.
# In particular, never print a URL, exception message, subprocess command or
# stderr: those may contain proxy credentials or other local information.
_SAFE_REASONS = {
    "Expected a stable version": "invalid_version",
    "Unexpected PyPI URL": "unexpected_url",
    "PyPI metadata is too large": "metadata_limit",
    "Expected a PyPI wheel URL": "unexpected_wheel_url",
    "Invalid wheel download": "wheel_hash_or_size",
    "Wheel is too large": "wheel_expanded_size",
    "Unsafe wheel path": "unsafe_wheel_path",
    "Invalid update directory": "invalid_directory",
    "Update directory is not private": "directory_permissions",
    "Untrusted update permissions": "file_permissions",
    "Unexpected update directory entry": "unexpected_directory_entry",
    "Unexpected update file": "unexpected_file",
    "Extracted update is too large": "extracted_size",
    "Update changed during verification": "changed_during_verification",
    "Update changed during validation": "changed_during_validation",
}


def report_failure(stage, error):
    detail = {"stage": stage, "error_type": type(error).__name__}
    if isinstance(error, ValueError) and len(error.args) == 1 and isinstance(error.args[0], str):
        reason = _SAFE_REASONS.get(error.args[0])
        if reason:
            detail["reason"] = reason
    if isinstance(error, HTTPError):
        detail["http_status"] = error.code
    elif isinstance(error, URLError):
        detail["network_error_type"] = type(error.reason).__name__
        if isinstance(getattr(error.reason, "errno", None), int):
            detail["errno"] = error.reason.errno
        if isinstance(getattr(error.reason, "verify_code", None), int):
            detail["verify_code"] = error.reason.verify_code
    elif isinstance(error, subprocess.CalledProcessError):
        detail["exit_code"] = error.returncode
    elif isinstance(error, OSError) and isinstance(error.errno, int):
        detail["errno"] = error.errno
    try:
        print("FelisMusic yt-dlp update.failed " + json.dumps(detail, sort_keys=True),
              file=sys.stderr, flush=True)
    except OSError:
        pass


def install_update(runtime, updates, current, cancelled):
    stage = "yt_dlp_metadata"
    try:
        release = release_metadata("yt-dlp")
        stage = "version_check"
        version = release["info"]["version"]
        if version_key(version) <= version_key(current):
            return None
        stage = "prepare_directory"
        private_directory(updates, create=True)
        packages = runtime / "python"
        with TemporaryDirectory(prefix=".download-", dir=updates) as temporary:
            candidate = Path(temporary) / "package"
            stage = "yt_dlp_wheel"
            metadata = unpack_wheel(release, "yt_dlp", version, candidate)
            stage = "solver_requirement"
            required_ejs = next(
                match[1] for requirement in metadata.get_all("Requires-Dist", [])
                if (match := re.match(r"yt-dlp-ejs\s*==\s*([0-9]+\.[0-9]+\.[0-9]+)\s*(?:;|$)", requirement))
            )
            # Keep the matching solver with the update if an RPM later changes its own.
            stage = "solver_metadata"
            ejs = release_metadata("yt-dlp-ejs", required_ejs)
            stage = "solver_wheel"
            unpack_wheel(ejs, "yt_dlp_ejs", required_ejs, candidate)
            stage = "integrity_seal"
            seal_update(candidate)
            stage = "runtime_probe"
            validate_update(candidate, packages, runtime / "bin/deno", version)
            stage = "integrity_verify"
            if not verify_integrity(candidate):
                raise ValueError("Update changed during validation")
            if not cancelled():
                # Keep published paths immutable for other processes and lazy imports.
                stage = "publish"
                candidate.rename(updates / f"{version}-{uuid4().hex}")
                stage = "prune"
                prune_updates(updates)
                return version
        return None
    except Exception as error:
        report_failure(stage, error)
        raise
