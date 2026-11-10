#!/usr/bin/env python3
"""Diagnostic InnerTube PLAYER path, inspired by FinTune; no account or JS execution.

Reference: sandstorm244/harbour-fintune, eeda872f8f63a3e1381329736c1482ab0e6d588c,
python/innertube.py (request shape). Client metadata comes from installed yt-dlp.
This independent probe downloads a whole temporary audio file, not a streaming proxy.
"""

import time

START = time.monotonic()


def log(message):
    print("[+{:6.2f} s] {}".format(time.monotonic() - START, message), flush=True)


import argparse
from copy import deepcopy
import http.client
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import parse_qs, urlsplit


class Transport:
    def __init__(self):
        self.connections = {}

    def request(self, method, url, headers, body=None):
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.port not in (None, 443):
            raise ValueError("Only HTTPS on port 443 is supported")
        host = parsed.hostname or ""
        if host != "www.youtube.com" and not host.endswith(".googlevideo.com"):
            raise ValueError("Unexpected host")
        connection = self.connections.get(host)
        if connection is None:
            # Use IPv4 for both PLAYER and media: signed URLs can be IP-bound.
            connection = http.client.HTTPSConnection(host, timeout=20, source_address=("0.0.0.0", 0))
            self.connections[host] = connection
        target = parsed.path + ("?" + parsed.query if parsed.query else "")
        connection.request(method, target, body=body, headers=headers)
        return connection.getresponse()

    def close(self):
        for connection in self.connections.values():
            connection.close()


def audio_formats(response):
    selected = []
    for item in (response.get("streamingData") or {}).get("adaptiveFormats", []):
        mime = item.get("mimeType", "")
        url = item.get("url", "")
        if not mime.startswith(("audio/mp4", "audio/webm")) or not url:
            continue
        if item.get("drmFamilies") or item.get("targetDurationSec") or item.get("type") == "FORMAT_STREAM_TYPE_OTF":
            continue
        if "n" in parse_qs(urlsplit(url).query):
            continue  # Needs JS; deliberately outside this diagnostic.
        selected.append(item)
    def score(item):
        track = item.get("audioTrack") or {}
        language = 2 if "original" in track.get("displayName", "").lower() else int(bool(track.get("audioIsDefault")))
        return (language, item.get("itag") == 140, item.get("bitrate", 0))
    return sorted(selected, key=score, reverse=True)


def play(path, seconds, requested):
    import gi
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst
    Gst.init(None)
    player = Gst.ElementFactory.make("playbin", "felismusic-direct-probe")
    sink = Gst.ElementFactory.make("pulsesink", None)
    if player is None or sink is None:
        raise RuntimeError("playbin or pulsesink unavailable")
    player.set_property("audio-sink", sink)
    player.set_property("volume", 0.3)
    player.set_property("uri", path.resolve().as_uri())
    bus = player.get_bus()
    began = None
    deadline = time.monotonic() + 45 + seconds
    try:
        if player.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            raise RuntimeError("Player refused playback")
        while time.monotonic() < deadline:
            message = bus.timed_pop_filtered(100 * Gst.MSECOND, Gst.MessageType.ERROR | Gst.MessageType.EOS)
            if message:
                if message.type == Gst.MessageType.ERROR:
                    error, _ = message.parse_error()
                    raise RuntimeError(error.message)
                if began is None:
                    raise RuntimeError("End of audio before playback advanced")
                return
            valid, position = player.query_position(Gst.Format.TIME)
            if valid and position > 0 and began is None:
                began = time.monotonic()
                log("REQUEST TO PLAYBACK: {:.2f} s; please confirm audible sound".format(began - requested))
            if began is not None and time.monotonic() - began >= seconds:
                return
        raise RuntimeError("Playback timed out")
    finally:
        player.set_state(Gst.State.NULL)
        player.get_state(5 * Gst.SECOND)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video-id", default="ojvldIzbaMo")
    parser.add_argument("--repeat", type=int, choices=range(1, 4), default=2)
    parser.add_argument("--play", action="store_true")
    parser.add_argument("--seconds", type=int, choices=range(1, 31), default=5)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", args.video_id):
        parser.error("Invalid video ID")

    log("Loading client metadata from yt-dlp (no extraction or Deno)...")
    from yt_dlp.extractor.youtube._base import INNERTUBE_CLIENTS
    config = INNERTUBE_CLIENTS["visionos"]
    if config.get("REQUIRE_JS_PLAYER", True) or config.get("REQUIRE_AUTH"):
        raise RuntimeError("Installed visionos config no longer supports this probe")
    client = deepcopy(config["INNERTUBE_CONTEXT"]["client"])
    client.update(hl="en", timeZone="UTC", utcOffsetMinutes=0)
    client.pop("gl", None)
    headers = {
        "Content-Type": "application/json", "Accept-Encoding": "identity",
        "User-Agent": client["userAgent"], "Origin": "https://www.youtube.com",
        "X-YouTube-Client-Name": str(config["INNERTUBE_CONTEXT_CLIENT_NAME"]),
        "X-YouTube-Client-Version": client["clientVersion"],
    }
    transport = Transport()

    def post(endpoint, payload):
        body = json.dumps(dict(payload, context={"client": client})).encode()
        response = transport.request("POST", "https://www.youtube.com/youtubei/v1/" + endpoint + "?prettyPrint=false", headers, body)
        data = response.read(8 * 1024 * 1024 + 1)
        if response.status != 200:
            raise RuntimeError("{} HTTP {}".format(endpoint, response.status))
        if len(data) > 8 * 1024 * 1024:
            raise RuntimeError("Unexpectedly large PLAYER response")
        return json.loads(data)

    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "cz.feliscatus/felismusic/probe-cache"
    cache.mkdir(parents=True, exist_ok=True)
    try:
        for attempt in range(args.repeat):
            requested = time.monotonic()
            log("ATTEMPT {}: {} (new PLAYER request, no resolved-URL cache)".format(attempt + 1, args.video_id))
            if attempt == 0:
                visitor = (post("visitor_id", {}).get("responseContext") or {}).get("visitorData")
                if not visitor:
                    raise RuntimeError("No visitor ID returned")
                headers["X-Goog-Visitor-Id"] = visitor
                log("Visitor ready: {:.2f} s".format(time.monotonic() - requested))
            resolution = time.monotonic()
            response = post("player", {
                "videoId": args.video_id, "contentCheckOk": True, "racyCheckOk": True,
                "playbackContext": {"contentPlaybackContext": {"html5Preference": "HTML5_PREF_WANTS"}},
            })
            log("PLAYER request: {:.2f} s".format(time.monotonic() - resolution))
            status = response.get("playabilityStatus") or {}
            if status.get("status") != "OK":
                raise RuntimeError("PLAYER refused: {}".format(status.get("reason") or status.get("status")))
            details = response.get("videoDetails") or {}
            if details.get("videoId") != args.video_id or details.get("isLive"):
                raise RuntimeError("Unexpected video or live stream")
            candidates = audio_formats(response)
            if not candidates:
                raise RuntimeError("No plain, JS-free audio URLs")
            log("Resolved {}: {} formats, {:.2f} s including visitor".format(details.get("title"), len(candidates), time.monotonic() - requested))
            with tempfile.TemporaryDirectory(prefix="direct-", dir=str(cache)) as temporary:
                path = Path(temporary) / "audio"
                downloaded = False
                families = set()
                for item in candidates:
                    family = item["mimeType"].split(";", 1)[0]
                    if family in families:
                        continue
                    families.add(family)
                    size = int(item.get("contentLength") or 0)
                    if not 0 < size <= 32 * 1024 * 1024:
                        continue
                    transfer = time.monotonic()
                    media = transport.request("GET", item["url"], {
                        "User-Agent": client["userAgent"], "Accept": "*/*",
                        "Accept-Encoding": "identity", "Range": "bytes=0-{}".format(size - 1),
                    })
                    if media.status not in (200, 206):
                        log("Audio itag {} HTTP {}; trying alternate codec".format(item.get("itag"), media.status))
                        media.read()
                        continue
                    count = 0
                    with path.open("wb") as output:
                        while True:
                            chunk = media.read(256 * 1024)
                            if not chunk:
                                break
                            count += len(chunk)
                            if count > size:
                                raise RuntimeError("Audio larger than declared")
                            output.write(chunk)
                    if count != size:
                        raise RuntimeError("Incomplete audio: {} / {} bytes".format(count, size))
                    log("Audio verified: {} bytes, itag {}, transfer {:.2f} s".format(count, item.get("itag"), time.monotonic() - transfer))
                    downloaded = True
                    break
                if not downloaded:
                    raise RuntimeError("Direct audio rejected; diagnostic stops without yt-dlp fallback")
                log("REQUEST TO FILE READY: {:.2f} s".format(time.monotonic() - requested))
                if args.play:
                    play(path, args.seconds, requested)
                log("Sample finished; removing temporary audio.")
    finally:
        transport.close()
    log("Direct probe completed. No account or system packages changed.")


if __name__ == "__main__":
    log("Direct probe started.")
    try:
        main()
    except KeyboardInterrupt:
        log("Interrupted.")
        sys.exit(130)
    except Exception as error:
        # Exception text can contain signed URLs; do not print raw network errors.
        if isinstance(error, (RuntimeError, ValueError)):
            log("FAILED: {}".format(error))
        else:
            log("FAILED: {} (network/transport error; signed URL omitted)".format(type(error).__name__))
        sys.exit(1)
