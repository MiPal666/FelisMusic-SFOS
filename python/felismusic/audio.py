"""Direct audio first, yt-dlp fallback; independent of QML and the audio device.

The caller owns the completed cache file and must delete it when no longer needed.
Cancellation is an application decision and must never trigger another download.
"""

from dataclasses import dataclass
import os
from pathlib import Path
import re
import tempfile
from uuid import uuid4

from .direct_audio import download_audio


class PreparationCancelled(Exception):
    """The request was superseded, stopped or the application is shutting down."""


@dataclass(frozen=True)
class PreparedAudio:
    path: Path
    method: str

    @property
    def uri(self):
        return self.path.resolve().as_uri()


class _QuietLogger:
    # yt-dlp can put signed URLs in exception/log text. Leave detailed account
    # diagnostics to a separate opt-in facility, not the player status stream.
    def debug(self, message):
        pass

    info = warning = error = debug


def prepare_audio(video_id, directory, *, cancelled=None, log=None,
                  deno_path=None, cookie_file=None, auth_headers=None):
    """Return a complete local file or raise; run off the UI thread.

    cookie_file and auth_headers are an integration seam for future Sailfish
    sign-in. No browser cookies are discovered or read implicitly by this module.
    """
    if not isinstance(video_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        raise ValueError("Invalid video ID")
    log = log or (lambda message: None)

    def check(_progress=None):
        if cancelled is not None and cancelled():
            raise PreparationCancelled()

    check()
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = None
    try:
        try:
            log("direct.begin")
            path = Path(download_audio(video_id, directory, check_cancelled=check))
            check()
            if not path.is_file() or path.stat().st_size == 0:
                raise RuntimeError("Direct path produced no complete audio")
            log("direct.ready")
            return PreparedAudio(path, "direct")
        except PreparationCancelled:
            raise
        except Exception as error:
            # Catch a cancellation wrapped by an underlying network library too.
            check()
            if path is not None:
                path.unlink(missing_ok=True)
                path = None
            log("direct.fallback: {}".format(type(error).__name__))

        check()
        from yt_dlp import YoutubeDL
        # All partial files (including DASH fragments) stay in this request's
        # private directory, so errors and cancellations cannot pollute the cache.
        with tempfile.TemporaryDirectory(prefix="yt-dlp-", dir=str(directory)) as temporary:
            options = {
                "format": "140/bestaudio[ext=m4a]/bestaudio",
                "outtmpl": str(Path(temporary) / "audio.%(ext)s"),
                "noplaylist": True,
                "quiet": True,
                "noprogress": True,
                "logger": _QuietLogger(),
                "socket_timeout": 10,
                "retries": 2,
                "fragment_retries": 2,
                "cachedir": str(directory / "yt-dlp-cache"),
                "progress_hooks": [check],
            }
            if deno_path is not None:
                options["js_runtimes"] = {"deno": {"path": str(deno_path)}}
            if cookie_file is not None:
                options["cookiefile"] = str(cookie_file)
            if auth_headers is not None:
                options["http_headers"] = dict(auth_headers)
            log("yt-dlp.begin")
            with YoutubeDL(options) as downloader:
                info = downloader.extract_info(
                    "https://music.youtube.com/watch?v=" + video_id, download=True,
                )
                check()
                downloads = info.get("requested_downloads") or []
                source = Path((downloads[0].get("filepath") if downloads else None)
                              or downloader.prepare_filename(info)).resolve()
                if source.parent != Path(temporary).resolve():
                    raise RuntimeError("Unexpected download path")
                if not source.is_file() or source.stat().st_size == 0:
                    raise RuntimeError("yt-dlp produced no complete audio")
                check()
            # Cookie write-back and downloader cleanup have finished before publish.
            check()
            suffix = source.suffix.lower()
            if suffix not in (".m4a", ".webm", ".opus", ".ogg", ".mp3"):
                raise RuntimeError("Unexpected audio format")
            path = directory / ("audio-" + uuid4().hex + suffix)
            os.replace(source, path)
            check()
        log("yt-dlp.ready")
        return PreparedAudio(path, "yt-dlp")
    except BaseException:
        if path is not None:
            path.unlink(missing_ok=True)
        # Preserve cancellation if yt-dlp wrapped a progress-hook exception.
        check()
        raise


class StreamResolutionError(ValueError):
    """A fixed diagnostic reason; no URL or credentials in the error."""
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def resolve_stream(video_id, *, cancelled=None, deno_path=None, cookie_file=None,
                   auth_headers=None, direct=True):
    """Desktop Cast stream path: URL only, never proxy a local cache file."""
    from .direct_audio import resolve_cast_url
    from .cast_diagnostics import record, record_failure
    from urllib.parse import urlsplit
    def check():
        if cancelled and cancelled(): raise PreparationCancelled()
    if not isinstance(video_id,str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}",video_id):
        raise StreamResolutionError("invalid_video_id")
    check()
    if direct:
        try:
            url=resolve_cast_url(video_id);check()
            return url,"audio/mp4"
        except PreparationCancelled: raise
        except Exception as error:
            check()
            record_failure('stream.direct_failed', error)
    from yt_dlp import YoutubeDL
    options={"format":"140/bestaudio[ext=m4a]/bestaudio","quiet":True,"no_warnings":True,
             "noplaylist":True,"skip_download":True,"socket_timeout":10,"retries":1,
             "logger":_QuietLogger()}
    if deno_path is not None: options["js_runtimes"]={"deno":{"path":str(deno_path)}}
    if cookie_file is not None: options["cookiefile"]=str(cookie_file)
    if auth_headers is not None: options["http_headers"]=dict(auth_headers)
    record('stream.ytdlp_begin')
    with YoutubeDL(options) as ydl:
        info=ydl.extract_info("https://music.youtube.com/watch?v="+video_id,download=False)
        check()
        record('stream.ytdlp_extracted')
        url=info.get("url") or ""
        if not url:
            raise StreamResolutionError("missing_stream_url")
        if not isinstance(url,str):
            raise StreamResolutionError("invalid_stream_url")
        try:
            parsed=urlsplit(url)
            host=parsed.hostname or ""
            port=parsed.port
        except ValueError:
            raise StreamResolutionError("invalid_stream_url") from None
        if parsed.scheme!="https":
            raise StreamResolutionError("unsupported_stream_scheme")
        if (not host or parsed.username is not None or parsed.password is not None
                or any(ord(character) <= 32 or ord(character) == 127 for character in url)
                or (port is not None and not 1 <= port <= 65535)):
            raise StreamResolutionError("invalid_stream_url")
        # This URL comes from the trusted YouTube extractor for our validated
        # video ID, not from user input. Like Desktop, accept the returned media
        # CDN instead of assuming all fallback formats use googlevideo.com.
        # Keep the signed URL unchanged; the receiver still confirms the LOAD.
        mime={"mp3":"audio/mpeg","webm":"audio/webm","opus":"audio/ogg","ogg":"audio/ogg"}.get(info.get("ext"),"audio/mp4")
    check()
    return url,mime
