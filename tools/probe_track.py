#!/usr/bin/env python3
"""Exercise anonymous YT Music search, audio download and optional short playback."""

import time

PROBE_STARTED = time.monotonic()


def log(message, **kwargs):
    kwargs.setdefault("flush", True)
    print("[+{:7.2f} s] {}".format(time.monotonic() - PROBE_STARTED, message), **kwargs)


if __name__ == "__main__":
    log("Python probe started; loading standard library...")

import argparse
import os
from pathlib import Path
import re
import sys
import tempfile


BASE = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "cz.feliscatus/felismusic/runtime"


def play_sample(path, seconds):
    preparation_started = time.monotonic()
    log("Loading GI/GStreamer...")
    import gi
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst

    Gst.init(None)
    log("GI/GStreamer import + initialization: {:.2f} s".format(time.monotonic() - preparation_started))
    player = Gst.ElementFactory.make("playbin", "felismusic-probe")
    sink = Gst.ElementFactory.make("pulsesink", "felismusic-probe-output")
    if player is None or sink is None:
        raise RuntimeError("GStreamer playbin or pulsesink unavailable")
    player.set_property("audio-sink", sink)
    player.set_property("volume", 0.3)
    player.set_property("uri", path.resolve().as_uri())
    bus = player.get_bus()
    started = None
    deadline = time.monotonic() + 45 + seconds
    log("Playing up to {} seconds at 30% stream volume...".format(seconds))
    try:
        if player.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            raise RuntimeError("GStreamer refused PLAYING state")
        while time.monotonic() < deadline:
            message = bus.timed_pop_filtered(
                200 * Gst.MSECOND, Gst.MessageType.ERROR | Gst.MessageType.EOS
            )
            if message is not None:
                if message.type == Gst.MessageType.ERROR:
                    error, _debug = message.parse_error()
                    raise RuntimeError("GStreamer: {}".format(error.message))
                if started is None:
                    raise RuntimeError("Audio ended without a confirmed playback position")
                log("End of track.")
                return
            valid, position = player.query_position(Gst.Format.TIME)
            if valid and position > 0 and started is None:
                started = time.monotonic()
                log("Audio startup including GI: {:.2f} s".format(started - preparation_started))
                log("TOTAL START TO PLAYBACK: {:.2f} s (Python start to first positive position)".format(started - PROBE_STARTED))
            if started is not None and time.monotonic() - started >= seconds:
                log("Sample finished.")
                return
        raise RuntimeError("Playback timed out")
    finally:
        player.set_state(Gst.State.NULL)
        # Wait for the output to release the temporary file before cleanup.
        player.get_state(5 * Gst.SECOND)


def main():
    log("Standard library loaded; parsing arguments.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", default="Depeche Mode Enjoy the Silence")
    parser.add_argument("--play", action="store_true", help="Play a short sample on the phone")
    parser.add_argument("--seconds", type=int, default=15, choices=range(1, 61), metavar="1..60")
    args = parser.parse_args()

    log("Importing ytmusicapi...")
    import_started = time.monotonic()
    from ytmusicapi import YTMusic
    log("ytmusicapi import: {:.2f} s".format(time.monotonic() - import_started))
    log("Importing yt-dlp...")
    import_started = time.monotonic()
    from yt_dlp import YoutubeDL
    log("yt-dlp import: {:.2f} s".format(time.monotonic() - import_started))

    deno = BASE / "bin/deno"
    if not deno.is_file():
        raise RuntimeError("Development runtime missing; run setup_device_runtime.py first")
    log("Searching YouTube Music anonymously: {}".format(args.query))
    search_started = time.monotonic()
    api = YTMusic()
    matches = api.search(args.query, filter="songs", limit=5)
    log("Search: {:.2f} s".format(time.monotonic() - search_started))
    track = next((item for item in matches if re.fullmatch(r"[A-Za-z0-9_-]{11}", item.get("videoId") or "")), None)
    if track is None:
        raise RuntimeError("Search returned no usable song")
    artists = ", ".join(item.get("name", "") for item in track.get("artists", []))
    log("Selected: {} — {} [{}]".format(artists, track.get("title", ""), track["videoId"]))

    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "cz.feliscatus/felismusic/probe-cache"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="track-", dir=str(cache)) as temporary:
        download_started = None
        last_progress = None

        def progress(status):
            nonlocal last_progress
            if status.get("status") != "downloading" or not status.get("downloaded_bytes"):
                return
            now = time.monotonic()
            if last_progress is None:
                log("First audio bytes: {:.2f} s after download phase began".format(now - download_started))
            if last_progress is None or now - last_progress >= 5:
                log("  Downloaded {:.2f} MiB, elapsed {:.1f} s".format(
                    status["downloaded_bytes"] / (1024 * 1024), now - download_started
                ))
                last_progress = now

        options = {
            "format": "140/bestaudio[ext=m4a]/bestaudio",
            "outtmpl": str(Path(temporary) / "audio.%(ext)s"),
            "js_runtimes": {"deno": {"path": str(deno)}},
            "noplaylist": True,
            "quiet": True,
            "noprogress": True,
            "socket_timeout": 30,
            "retries": 2,
            "fragment_retries": 2,
            "cachedir": False,
            "progress_hooks": [progress],
        }
        log("Creating yt-dlp client...")
        client_started = time.monotonic()
        with YoutubeDL(options) as downloader:
            log("yt-dlp client initialization: {:.2f} s".format(time.monotonic() - client_started))
            log("Resolving audio formats and URLs (YouTube + JavaScript, no account)...")
            extraction_started = time.monotonic()
            # Keep extraction and transfer separate without extracting twice.
            raw = downloader.extract_info(
                "https://music.youtube.com/watch?v=" + track["videoId"],
                download=False, process=False,
            )
            log("YouTube extraction + JS: {:.2f} s".format(time.monotonic() - extraction_started))
            log("Selecting format and downloading temporary audio...")
            download_started = time.monotonic()
            info = downloader.process_ie_result(raw, download=True)
            download_elapsed = time.monotonic() - download_started
            log("Format selection + transfer: {:.2f} s".format(download_elapsed))
            downloads = info.get("requested_downloads") or []
            path = Path((downloads[0].get("filepath") if downloads else None) or downloader.prepare_filename(info))
        if not path.is_file() or path.stat().st_size == 0:
            raise RuntimeError("Downloader produced no audio file")
        log("Downloaded {} bytes ({}, {}).".format(path.stat().st_size, info.get("ext"), info.get("acodec")))
        log("Average rate over download phase: {:.1f} KiB/s".format(
            path.stat().st_size / (1024 * max(download_elapsed, 0.001))
        ))
        if args.play:
            play_sample(path, args.seconds)
    log("Temporary audio removed. Probe completed.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("Probe interrupted; temporary audio cleanup requested.", file=sys.stderr)
        sys.exit(130)
    except Exception as error:
        log("Probe failed: {}: {}".format(type(error).__name__, error), file=sys.stderr)
        sys.exit(1)
