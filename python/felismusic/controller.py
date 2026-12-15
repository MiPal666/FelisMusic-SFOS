"""Background application operations; QML owns the platform audio player."""

from collections import Counter
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass, field
from pathlib import Path
import re
from threading import Event, RLock, Thread
from time import sleep

from .audio import prepare_audio, PreparationCancelled
from .session import SessionStore, SessionError, ImportCancelled
from .paths import cache_directory, data_directory
from .webview_profile import acquire_profile_lock, finish_pending_reset, request_reset
from .auth_temporary import cleanup_stale_auth
from . import library as library_models
from . import browsing, artist_compat
from . import searching, ytdlp_update, browser_login


_ARTIST_SUBSCRIPTION_VERIFY_DELAYS = (0.0, 0.5, 1.5, 3.0, 5.0, 5.0)
_PLAYLIST_SAVE_VERIFY_DELAYS = (0.0, 0.5, 1.5)
_PLAYLIST_DELETE_VERIFY_DELAYS = (0.0, 0.5, 1.5)


def normalize_songs(items, kind="song"):
    return [dict(track, kind=kind) for track in map(library_models.song, items) if track["playable"]]


def _valid_playlist_videos(video_ids):
    return isinstance(video_ids, list) and bool(video_ids) and all(
        isinstance(video_id, str) and re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id) for video_id in video_ids
    )


@dataclass
class _Prefetch:
    video_id: str
    cancel: Event = field(default_factory=Event)
    done: Event = field(default_factory=Event)
    result: object = None


class Controller:
    def __init__(self, send, *, store=None, runtime=None, cache=None, prepare=None):
        self.send = send
        self.store = store or SessionStore()
        self.runtime = Path(runtime) if runtime else Path(__file__).resolve().parents[2] / "vendor"
        self.prepare = prepare or prepare_audio
        self.cache = Path(cache) if cache is not None else cache_directory() / "audio"
        self.cache.mkdir(parents=True, mode=0o700, exist_ok=True)
        self.cache.chmod(0o700)
        self._lock = RLock()
        self._closed = False
        self.ytdlp_version = ""
        self._ytdlp_phase = "idle"
        self._play_cancel = Event()
        self._artist_subscription_cancel = Event()
        self._playlist_create_pending = False
        self._playlist_moves = {}
        self._playlist_deletions = {}
        self._tokens = {lane: 0 for lane in ("search", "account", "play", "library", "playlist",
                                            "mix", "refill", "catalog", "content", "rating", "song_library",
                                            "album_library", "playlist_library", "artist_subscription",
                                            "playlist_create", "playlist_save", "playlist_edit", "playlist_remove",
                                            "playlist_move", "playlist_delete")}
        self._browse_pinned = set()
        self._browse_next = {}
        self._files = {}
        self._outputs = None
        self._prefetch = None
        self._threads = set()

    def _current(self, lane, token):
        with self._lock:
            return not self._closed and self._tokens.get(lane) == token

    def _emit(self, lane, token, event, payload):
        with self._lock:
            if self._current(lane, token):
                self.send(event, payload)
                return True
        return False

    def _start(self, lane, operation, *, always_run=False):
        with self._lock:
            if self._closed:
                return False
            self._tokens[lane] = self._tokens.get(lane, 0) + 1
            token = self._tokens[lane]
            def worker():
                try:
                    if always_run or self._current(lane, token):
                        operation(token)
                finally:
                    with self._lock:
                        self._threads.discard(thread)
                        if ":" in lane:
                            self._tokens.pop(lane, None)
                            self._browse_pinned.discard(lane)
                            self._browse_next.pop(lane, None)
            thread = Thread(target=worker, name="felismusic-" + lane, daemon=True)
            self._threads.add(thread)
            thread.start()
            return True

    @contextmanager
    def _api(self, *, cancelled=None):
        if self.store.has_saved():
            with self.store.api(**({"cancelled": cancelled} if cancelled else {})) as api:
                yield api
        else:
            import requests
            from ytmusicapi import YTMusic
            with requests.Session() as session:
                request = session.request
                def checked_request(*args, **kwargs):
                    if cancelled:
                        browsing.check(cancelled)
                    kwargs.setdefault("timeout", 20)
                    return request(*args, **kwargs)
                session.request = checked_request
                yield YTMusic(requests_session=session)

    def search(self, query, request_id, search_filter="songs", search_scope=None):
        query = str(query).strip()
        def work(token):
            try:
                scope = search_scope or "catalog"
                searching.options(search_filter, scope)
                # Library/uploads must never silently fall back to anonymous catalog search.
                context = self.store.api() if scope in ("library", "uploads") else self._api()
                with context as api:
                    if search_scope is None and search_filter in ("songs", "playlists", "albums", "artists", "videos"):
                        items = api.search(query, filter=search_filter, limit=20)
                        if search_filter in ("albums", "artists"):
                            result = {"collections": library_models.collections(items, "album" if search_filter == "albums" else "artist")}
                        else:
                            result = ({"playlists": browsing.playlist_search_results(items)} if search_filter == "playlists"
                                      else {"songs": normalize_songs(items, kind="video" if search_filter == "videos" else "song")})
                    else:
                        result = searching.search(api, query, search_filter, scope)
                self._emit("search", token, "search_ready", dict(result, request=request_id))
            except Exception:
                self._emit("search", token, "search_error", {"request": request_id})
        if query:
            self._start("search", work)

    def check_account(self):
        def work(token):
            try:
                result = self.store.check_saved()
                self._emit("account", token, "account_ready", result)
            except SessionError as error:
                self._emit("account", token, "account_error", {"code": str(error)})
            except Exception:
                self._emit("account", token, "account_error", {"code": "CHECK_FAILED"})
        self._start("account", work)

    def load_library(self, request_id, order=None):
        reader = browsing.library_pages if not order else (
            lambda api, cancelled: browsing.library_pages(api, cancelled, order=order))
        self._start_browse("library", request_id, reader)

    def create_playlist(self, title, privacy, request_id, video_ids=None):
        title = title.strip() if isinstance(title, str) else ""
        lane = "playlist_create"

        def work(token):
            result = {"request": request_id}
            attempted = False
            event = "playlist_create_error"
            try:
                if not title or "<" in title or ">" in title or privacy not in ("PRIVATE", "UNLISTED", "PUBLIC"):
                    raise ValueError("Invalid playlist details")
                if video_ids is not None and not _valid_playlist_videos(video_ids):
                    raise ValueError("Invalid songs")
                songs = list(dict.fromkeys(video_ids)) if video_ids is not None else None
                cancelled = lambda: not self._current(lane, token)
                with self.store.api(cancelled=cancelled) as api:
                    browsing.check(cancelled)
                    attempted = True
                    options = {"video_ids": songs} if songs is not None else {}
                    playlist_id = api.create_playlist(title, "", privacy_status=privacy, **options)
                    if not library_models.valid_playlist_id(playlist_id):
                        raise ValueError("Playlist creation unconfirmed")
                    event = "playlist_create_ready"
                    result["playlist"] = {"playlistId": playlist_id, "title": title, "thumbnail": ""}
                    if songs is not None:
                        minimum = dict.fromkeys(songs, 1)
                        result["verified"] = self._verify_playlist_songs(api, playlist_id.removeprefix("VL"), minimum, cancelled)
                        result["minimum"] = minimum
            except Exception:
                result["uncertain"] = attempted
            with self._lock:
                if self._current(lane, token):
                    self._playlist_create_pending = False
                    self._emit(lane, token, event, result)

        with self._lock:
            if self._closed or self._playlist_create_pending:
                return
            self._playlist_create_pending = True
            self._start(lane, work)

    def playlist_save_targets(self, request_id):
        lane = "playlist_save"

        def work(token):
            result = {"request": request_id, "outcome": "targets_error"}
            try:
                with self.store.api(cancelled=lambda: not self._current(lane, token)) as api:
                    rows = api.get_library_playlists(limit=None)
                targets = library_models.playlists(
                    dict(row, playlistId=browsing.bookmarkable_playlist_id(row.get("playlistId")))
                    for row in rows or [] if row.get("owned") is True
                )
                targets.sort(key=lambda row: row["title"].casefold())
                result.update(outcome="targets", targets=targets)
            except Exception:
                pass
            self._emit(lane, token, "playlist_save_result", result)

        self._start(lane, work)

    @staticmethod
    def _owned_playlist_counts(api, playlist_id):
        data = api.get_playlist(playlist_id, limit=None)
        if not browsing.is_owned_playlist(data, playlist_id):
            return None
        return Counter(track.get("videoId") for track in data["tracks"])

    def _verify_playlist_songs(self, api, playlist_id, minimum, cancelled):
        for delay in _PLAYLIST_SAVE_VERIFY_DELAYS:
            sleep(delay)
            if cancelled():
                return False
            try:
                counts = self._owned_playlist_counts(api, playlist_id)
            except Exception:
                continue
            if counts is not None and all(counts[video_id] >= count for video_id, count in minimum.items()):
                return True
        return False

    def save_playlist_songs(self, playlist_id, video_ids, duplicates, request_id, minimum=None):
        lane = "playlist_save"
        playlist_id = browsing.bookmarkable_playlist_id(playlist_id)

        def work(token):
            result = {"request": request_id, "playlistId": playlist_id, "outcome": "read_error"}
            cancelled = lambda: not self._current(lane, token)
            expected = minimum
            try:
                if (not playlist_id or not _valid_playlist_videos(video_ids)
                        or not isinstance(duplicates, bool)
                        or (expected is not None and (not isinstance(expected, dict) or not expected
                            or any(video_id not in video_ids or type(count) is not int or count < 1
                                   for video_id, count in expected.items())))):
                    raise ValueError("Invalid playlist save target")
                if expected is not None:
                    result.update(outcome="acknowledged", minimum=expected)
                with self.store.api(cancelled=cancelled) as api:
                    if expected is None:
                        counts = self._owned_playlist_counts(api, playlist_id)
                        if counts is None:
                            result["outcome"] = "not_owned"
                            return
                        songs = video_ids if duplicates else [video_id for video_id in dict.fromkeys(video_ids) if not counts[video_id]]
                        if not songs:
                            result["outcome"] = "duplicate"
                        else:
                            browsing.check(cancelled)
                            result["outcome"] = "uncertain"
                            response = api.add_playlist_items(playlist_id, videoIds=songs, duplicates=duplicates)
                            status = response.get("status") if isinstance(response, dict) else response
                            if status == "STATUS_SUCCEEDED":
                                expected = {video_id: counts[video_id] + count for video_id, count in Counter(songs).items()}
                                result.update(changed=True, added=len(songs), skipped=len(video_ids) - len(songs))
                    if expected is not None:
                        result.update(outcome="acknowledged", minimum=expected)
                        if self._verify_playlist_songs(api, playlist_id, expected, cancelled):
                            result["outcome"] = "verified"
            except Exception:
                pass
            finally:
                self._emit(lane, token, "playlist_save_result", result)

        self._start(lane, work)

    def edit_playlist(self, playlist_id, title, description, privacy, request_id):
        lane = "playlist_edit"
        playlist_id = browsing.bookmarkable_playlist_id(playlist_id)
        title = title.strip() if isinstance(title, str) else ""

        def work(token):
            result = {"request": request_id, "playlistId": playlist_id, "outcome": "read_error"}
            cancelled = lambda: not self._current(lane, token)
            try:
                if (not playlist_id or not title or not isinstance(description, str)
                        or any(char in title + description for char in "<>")
                        or privacy not in ("PRIVATE", "UNLISTED", "PUBLIC")):
                    raise ValueError("Invalid playlist details")
                with self.store.api(cancelled=cancelled) as api:
                    if not browsing.is_owned_playlist(api.get_playlist(playlist_id, limit=1), playlist_id):
                        result["outcome"] = "not_owned"
                    else:
                        browsing.check(cancelled)
                        result["outcome"] = "uncertain"
                        if description:
                            response = api.edit_playlist(playlist_id, title=title, description=description, privacyStatus=privacy)
                        else:
                            # ytmusicapi omits the action for an empty description.
                            response = api._send_request("browse/edit_playlist", {
                                "playlistId": playlist_id,
                                "actions": [
                                    {"action": "ACTION_SET_PLAYLIST_NAME", "playlistName": title},
                                    {"action": "ACTION_SET_PLAYLIST_DESCRIPTION", "playlistDescription": ""},
                                    {"action": "ACTION_SET_PLAYLIST_PRIVACY", "playlistPrivacy": privacy},
                                ],
                            })
                        status = response.get("status") if isinstance(response, dict) else response
                        if status == "STATUS_SUCCEEDED":
                            result.update(outcome="saved", details={"title": title, "description": description,
                                                                    "privacy": privacy})
            except Exception:
                pass
            self._emit(lane, token, "playlist_edit_result", result)

        self._start(lane, work)

    def remove_playlist_songs(self, playlist_id, items, request_id):
        lane = "playlist_remove"
        playlist_id = browsing.bookmarkable_playlist_id(playlist_id)

        def work(token):
            result = {"request": request_id, "playlistId": playlist_id, "outcome": "read_error"}
            cancelled = lambda: not self._current(lane, token)
            try:
                if not playlist_id or not isinstance(items, list) or not items or not all(
                    isinstance(item, dict) and all(isinstance(item.get(key), str) and item[key].strip()
                                                   for key in ("videoId", "setVideoId"))
                    for item in items
                ):
                    raise ValueError("Invalid playlist occurrence")
                selected_ids = {item["setVideoId"] for item in items}
                if len(selected_ids) != len(items):
                    raise ValueError("Duplicate playlist occurrence")
                with self.store.api(cancelled=cancelled) as api:
                    data = api.get_playlist(playlist_id, limit=None)
                    if not browsing.is_owned_playlist(data, playlist_id):
                        raise ValueError("Playlist is not owned")
                    by_id = {}
                    for track in data["tracks"]:
                        by_id.setdefault(track.get("setVideoId"), []).append(track)
                    present = []
                    for item in items:
                        matches = by_id.get(item["setVideoId"], [])
                        if matches:
                            if len(matches) != 1 or matches[0].get("videoId") != item["videoId"]:
                                raise ValueError("Playlist occurrence mismatch")
                            present.append({key: item[key] for key in ("videoId", "setVideoId")})
                    if not present:
                        result["outcome"] = "missing"
                    else:
                        browsing.check(cancelled)
                        result["outcome"] = "uncertain"
                        response = api.remove_playlist_items(playlist_id, present)
                        status = response.get("status") if isinstance(response, dict) else response
                        if status == "STATUS_SUCCEEDED":
                            result["outcome"] = "removed"
            except Exception:
                pass
            self._emit(lane, token, "playlist_remove_result", result)

        self._start(lane, work)

    @staticmethod
    def _move_before(order, selected, before):
        if order.count(selected) == 1 and order.count(before) == 1 and selected != before:
            order.remove(selected)
            order.insert(order.index(before), selected)

    def _project_playlist_order(self, playlist_id, order, cancelled):
        with self._lock:
            browsing.check(cancelled)
            moves = self._playlist_moves.get(playlist_id, [])
            observed = max((i for i, (_, _, expected) in enumerate(moves) if expected == order), default=-1)
            pending = moves[observed + 1:]
            if pending:
                self._playlist_moves[playlist_id] = pending
            else:
                self._playlist_moves.pop(playlist_id, None)
        projected = order[:]
        for selected, before, _ in pending:
            self._move_before(projected, selected, before)
        return projected

    def move_playlist_song(self, playlist_id, item, neighbor, direction, removed, request_id):
        lane = "playlist_move"
        playlist_id = browsing.bookmarkable_playlist_id(playlist_id)

        def work(token):
            result = {"request": request_id, "playlistId": playlist_id, "outcome": "read_error"}
            cancelled = lambda: not self._current(lane, token)
            try:
                if not playlist_id or type(direction) is not int or direction not in (-1, 1):
                    raise ValueError("Invalid playlist move")
                with self.store.api(cancelled=cancelled) as api:
                    data = api.get_playlist(playlist_id, limit=None)
                    if not browsing.is_owned_playlist(data, playlist_id):
                        raise ValueError("Playlist is not owned")
                    tracks = data["tracks"]
                    for row in (item, neighbor):
                        matches = [track for track in tracks if track.get("setVideoId") == row["setVideoId"]]
                        if (not row["setVideoId"] or len(matches) != 1
                                or (matches[0].get("videoId") or "") != row["videoId"]):
                            raise ValueError("Occurrence mismatch")
                    raw = [track.get("setVideoId") or "" for track in tracks]
                    order = self._project_playlist_order(playlist_id, raw, cancelled)
                    visible = [occurrence for occurrence in order if occurrence not in removed]
                    index = visible.index(item["setVideoId"])
                    adjacent = index + direction
                    if not 0 <= adjacent < len(visible) or visible[adjacent] != neighbor["setVideoId"]:
                        raise ValueError("Playlist order changed")
                    # To swap adjacent rows, move the later row before the earlier one.
                    selected, before = (visible[index], visible[adjacent]) if direction < 0 else (visible[adjacent], visible[index])
                    browsing.check(cancelled)
                    result["outcome"] = "uncertain"
                    response = api.edit_playlist(playlist_id, moveItem=(selected, before))
                    status = response.get("status") if isinstance(response, dict) else response
                    if status == "STATUS_SUCCEEDED":
                        self._move_before(order, selected, before)
                        with self._lock:
                            if self._current(lane, token):
                                self._playlist_moves.setdefault(playlist_id, []).append((selected, before, order))
                        result.update(outcome="moved", order=order)
            except Exception:
                pass
            self._emit(lane, token, "playlist_move_result", result)

        self._start(lane, work)

    @staticmethod
    def _playlist_library_ids(api, cancelled):
        from .paging import LibraryCollectionPages

        ids = set()
        for rows, _ in browsing.read_pages(LibraryCollectionPages(api, "playlists", strict=True), cancelled):
            for row in rows:
                playlist_id = row.get("playlistId")
                if not library_models.valid_playlist_id(playlist_id):
                    raise ValueError("Missing library playlist ID")
                ids.add(playlist_id.removeprefix("VL"))
        return ids

    def _verify_playlist_deletion(self, api, playlist_id, previously_listed, cancelled):
        from ytmusicapi.exceptions import YTMusicServerError

        for delay in _PLAYLIST_DELETE_VERIFY_DELAYS:
            sleep(delay)
            browsing.check(cancelled)
            try:
                if playlist_id in self._playlist_library_ids(api, cancelled):
                    continue
                if previously_listed:
                    return True
                try:
                    api.get_playlist(playlist_id, limit=1)
                except YTMusicServerError as error:
                    if str(error).startswith("Server returned HTTP 404:"):
                        return True
            except Exception:
                continue
        return False

    def delete_playlist(self, playlist_id, title, request_id, recheck=False):
        lane = "playlist_delete"
        playlist_id = browsing.bookmarkable_playlist_id(playlist_id)

        def work(token):
            result = {"request": request_id, "playlistId": playlist_id, "outcome": "read_error"}
            cancelled = lambda: not self._current(lane, token)
            try:
                if not playlist_id or not title:
                    raise ValueError("Invalid playlist")
                with self._lock:
                    browsing.check(cancelled)
                    pending = self._playlist_deletions.get(playlist_id)
                if pending == "deleted":
                    result["outcome"] = "deleted"
                elif pending is not None or not recheck:
                    if pending is not None:
                        result["outcome"] = "uncertain"
                    with self.store.api(cancelled=cancelled) as api:
                        if pending is None:
                            data = api.get_playlist(playlist_id, limit=1)
                            if not browsing.is_owned_playlist(data, playlist_id) or data.get("title") != title:
                                raise ValueError("Playlist title or ownership changed")
                            try:
                                pending = playlist_id in self._playlist_library_ids(api, cancelled)
                            except Exception:
                                pending = False
                            with self._lock:
                                browsing.check(cancelled)
                                self._playlist_deletions[playlist_id] = pending
                            result["outcome"] = "uncertain"
                            try:
                                response = api.delete_playlist(playlist_id)
                                status = response.get("status") if isinstance(response, dict) else response
                                if status == "STATUS_SUCCEEDED":
                                    result["outcome"] = "deleted"
                            except Exception:
                                pass
                        if result["outcome"] != "deleted" and self._verify_playlist_deletion(api, playlist_id, pending, cancelled):
                            result["outcome"] = "deleted"
                    if result["outcome"] == "deleted":
                        with self._lock:
                            if self._current(lane, token):
                                self._playlist_deletions[playlist_id] = "deleted"
                                self._playlist_moves.pop(playlist_id, None)
            except Exception:
                pass
            self._emit(lane, token, "playlist_delete_result", result)

        self._start(lane, work)

    def _start_browse(self, lane, request_id, read, *, personal=True, diagnostic=None):
        key = f"{lane}:{request_id}"
        # A playing partial source owns its reader independently of navigation.
        with self._lock:
            for old in list(self._tokens):
                if old.startswith(lane + ":") and old not in self._browse_pinned:
                    self._tokens[old] += 1
                    if old in self._browse_next:
                        self._browse_next[old].set()
        def work(token):
            cancelled = lambda: not self._current(key, token)
            advance = Event()
            with self._lock:
                self._browse_next[key] = advance
            try:
                context = self.store.api(cancelled=cancelled) if personal else self._api(cancelled=cancelled)
                with ExitStack() as stack:
                    if diagnostic is not None:
                        from .artist_diagnostics import stage
                        stack.enter_context(stage('request', **diagnostic))
                    api = stack.enter_context(context)
                    for page in read(api, cancelled):
                        if (page.get("manual") or lane == "upload_mix") and page.get("more"):
                            self.pin_browse(lane, request_id)
                        event = lane + ("_error" if page.get("failed") else "_ready")
                        if not self._emit(key, token, event, dict(page, request=request_id)):
                            break
                        if (page.get("dynamic") or page.get("manual")) and page.get("more"):
                            # A generated watch stream can be unbounded. Keep
                            # its authenticated reader/cursor, but fetch another
                            # page only for an explicit UI/playback request.
                            while not advance.wait(0.2):
                                browsing.check(cancelled)
                            advance.clear()
                            browsing.check(cancelled)
            except Exception:
                self._emit(key, token, lane + "_error", {"request": request_id})
        self._start(key, work)

    def pin_browse(self, lane, request_id, pinned=True):
        key = f"{lane}:{request_id}"
        with self._lock:
            if pinned and key in self._tokens:
                self._browse_pinned.add(key)
            else:
                self._browse_pinned.discard(key)

    def load_playlist(self, playlist_id, request_id):
        def read(api, cancelled):
            if not library_models.valid_playlist_id(playlist_id):
                raise ValueError("Invalid playlist ID")
            if browsing.is_dynamic_playlist(playlist_id):
                return browsing.dynamic_mix_pages(api, playlist_id, cancelled)
            return self._playlist_pages(api, playlist_id, cancelled)
        self._start_browse("playlist", request_id, read)

    def _playlist_pages(self, api, playlist_id, cancelled):
        target = browsing.bookmarkable_playlist_id(playlist_id)
        order = []
        for page in browsing.playlist_pages(api, playlist_id, cancelled):
            if page.get("playlistEditor"):
                order.extend(song["setVideoId"] for song in page["songs"])
                if not page.get("more"):
                    projected = self._project_playlist_order(target, order, cancelled)
                    if projected != order:
                        page = dict(page, playlistOrder=projected)
            yield page

    def request_more(self, lane, request_id):
        if lane not in ("playlist", "content"):
            return
        with self._lock:
            advance = self._browse_next.get(f"{lane}:{request_id}")
            if advance:
                advance.set()

    def cancel_browse(self, lane, request_id=None):
        if lane not in ("library", "playlist", "mix", "refill", "catalog", "content", "upload_mix"):
            return
        with self._lock:
            for key in list(self._tokens):
                if (request_id is None and (key == lane or key.startswith(lane + ":"))
                        or request_id is not None and key == f"{lane}:{request_id}"):
                    self._tokens[key] += 1
                    self._browse_pinned.discard(key)
                    if key in self._browse_next:
                        self._browse_next[key].set()

    def load_catalog(self, category, request_id, order=None):
        options = {"order": order} if order is not None else {}
        self._start_browse("catalog", request_id,
                           lambda api, cancelled: browsing.catalog_pages(api, category, cancelled, **options),
                           diagnostic={"category": category, "order": order}
                           if category == "upload_artists" else None)

    def load_content(self, kind, browse_id, section, request_id, radio_id=None):
        self._start_browse("content", request_id,
                           lambda api, cancelled: browsing.content_pages(api, kind, browse_id, section, cancelled,
                               **({"radio_id": radio_id} if radio_id is not None and kind == "upload_artist" else {})),
                           personal=kind.startswith("upload_") or (kind == "podcast" and searching.podcast_id({"browseId": browse_id}) in ("SE", "RDPN")),
                           diagnostic={"artist_id": browse_id, "section": section, "kind": kind}
                           if kind in ("artist", "upload_artist") else None)

    def load_mix(self, video_id, request_id):
        self._load_radio(video_id, request_id, "mix")

    def load_collection_mix(self, playlist_id, request_id):
        def work(token):
            try:
                if not library_models.valid_playlist_id(playlist_id):
                    raise ValueError("Invalid collection ID")
                source = playlist_id.removeprefix("VL")
                if not source or (source.startswith("RD") and not source.startswith("RDAMPL")):
                    raise ValueError("Invalid collection mix source")
                radio_id = source if source.startswith("RDAMPL") else "RDAMPL" + source
                cancelled = lambda: not self._current("mix", token)
                context = self.store.api(cancelled=cancelled) if radio_id == "RDAMPLLL" else self._api(cancelled=cancelled)
                with context as api:
                    data = api.get_watch_playlist(playlistId=radio_id, limit=100, radio=True)
                    songs = library_models.radio_tracks(data, None)
                    if not songs:
                        raise ValueError("Empty collection mix")
                self._emit("mix", token, "mix_ready", {
                    "request": request_id, "songs": songs, "collection": True})
            except Exception:
                self._emit("mix", token, "mix_error", {"request": request_id})
        self._start("mix", work)

    def load_upload_mix(self, radio_id, browse_id, title, request_id):
        self._start_browse("upload_mix", request_id,
            lambda api, cancelled: browsing.upload_artist_mix_pages(api, radio_id, browse_id, title, cancelled))

    def load_artist_mix(self, radio_id, request_id):
        """Use the artist's issued radio ID unchanged, never RDAMPL or a track seed."""
        def work(token):
            cancelled = lambda: not self._current("mix", token)
            try:
                if not library_models.valid_playlist_id(radio_id):
                    raise ValueError("Invalid artist radio ID")
                with self._api(cancelled=cancelled) as api:
                    data = api.get_watch_playlist(playlistId=radio_id, limit=100)
                    songs = library_models.radio_tracks(data, None)
                if not songs:
                    raise ValueError("Empty artist mix")
                self._emit("mix", token, "mix_ready", {
                    "request": request_id, "songs": songs, "collection": True})
            except Exception:
                self._emit("mix", token, "mix_error", {"request": request_id})
        self._start("mix", work)

    def load_artist_shuffle(self, browse_id, order, request_id):
        """SFOS loads artist sections lazily; fetch public songs when another tab is shown."""
        def work(token):
            cancelled = lambda: not self._current("mix", token)
            try:
                if not library_models.valid_collection_id("artist", browse_id) or order not in ("default", "a_to_z", "z_to_a"):
                    raise ValueError("Invalid artist shuffle source")
                songs, orders = [], {}
                with self._api(cancelled=cancelled) as api:
                    for page in browsing.content_pages(api, "artist", browse_id.removeprefix("MPLA"), "songs", cancelled):
                        browsing.check(cancelled)
                        songs.extend(page["items"])
                        orders = page.get("sortOrders") or orders
                if order != "default":
                    songs = [songs[i] for i in orders[order]]
                if not any(song["playable"] for song in songs):
                    raise ValueError("Empty artist songs")
                self._emit("mix", token, "mix_ready", {
                    "request": request_id, "songs": songs, "collection": True, "shuffle": True})
            except Exception:
                self._emit("mix", token, "mix_error", {"request": request_id})
        self._start("mix", work)

    def refill_mix(self, video_id, request_id):
        self._load_radio(video_id, request_id, "refill")

    def _load_radio(self, video_id, request_id, lane):
        def work(token):
            try:
                if not isinstance(video_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
                    raise ValueError("Invalid mix seed")
                with self._api() as api:
                    data = api.get_watch_playlist(videoId=video_id, limit=100, radio=True)
                    songs = library_models.radio_tracks(data, video_id)
                self._emit(lane, token, lane + "_ready", {"request": request_id, "songs": songs})
            except Exception:
                self._emit(lane, token, lane + "_error", {"request": request_id})
        self._start(lane, work)

    def _cancel_rating_reads(self):
        # Caller holds _lock during account changes; readers use independent
        # lanes so inspecting another song cannot cancel the playing song probe.
        for lane in list(self._tokens):
            if lane.startswith("rating_probe:"):
                self._tokens[lane] += 1

    def song_rating(self, video_id, request_id):
        lane = "rating_probe:" + str(request_id)
        def work(token):
            result = {"request": request_id, "videoId": video_id}
            try:
                if not isinstance(video_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
                    raise ValueError("Invalid song ID")
                with self.store.api(cancelled=lambda: not self._current(lane, token)) as api:
                    data = api.get_watch_playlist(videoId=video_id, limit=1)
                # Do not infer 'not rated' from missing tracks/network failures.
                # An exact returned track without likeStatus means INDIFFERENT.
                song = next(item for item in (data.get("tracks") or [])
                            if item.get("videoId") == video_id)
                status = str(song.get("likeStatus") or "INDIFFERENT").upper()
                if status not in ("LIKE", "DISLIKE", "INDIFFERENT"):
                    raise ValueError("Unknown rating status")
                self._emit(lane, token, "song_rating_ready", dict(result, rating=status))
            except Exception:
                self._emit(lane, token, "song_rating_error", result)
        self._start(lane, work)

    def rate_song(self, video_id, rating, request_id):
        def work(token):
            result = {"request": request_id, "videoId": video_id}
            try:
                if not isinstance(video_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
                    raise ValueError("Invalid song ID")
                if rating not in ("LIKE", "DISLIKE", "INDIFFERENT"):
                    raise ValueError("Invalid rating")
                with self.store.api(cancelled=lambda: not self._current("rating", token)) as api:
                    response = api.rate_song(video_id, rating)
                if isinstance(response, dict) and response.get("status", "STATUS_SUCCEEDED") != "STATUS_SUCCEEDED":
                    raise ValueError("Rating was not confirmed")
                self._emit("rating", token, "rating_ready", dict(result, rating=rating))
            except Exception:
                self._emit("rating", token, "rating_error", result)

        self._start("rating", work)

    def song_library(self, video_id, album_id, request_id, wanted=None):
        def work(token):
            result = {"request": request_id, "videoId": video_id}
            attempted = False
            try:
                if not isinstance(video_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
                    raise ValueError("Invalid song ID")
                if wanted is not None and not isinstance(wanted, bool):
                    raise ValueError("Invalid library action")
                with self.store.api(cancelled=lambda: not self._current("song_library", token)) as api:
                    controls = browsing.song_library_controls(api, video_id, album_id)
                    if controls is None:
                        if wanted is not None:
                            raise ValueError("Library controls unavailable")
                        self._emit("song_library", token, "song_library_ready", result)
                        return
                    in_library, feedback_token = controls
                    if wanted is not None and in_library != wanted:
                        attempted = True
                        api.edit_song_library_status(feedbackTokens=[feedback_token])
                        confirmed = browsing.song_library_controls(api, video_id, album_id)
                        if confirmed is None or confirmed[0] != wanted:
                            raise ValueError("Library change unverified")
                        in_library = confirmed[0]
                self._emit("song_library", token, "song_library_ready",
                           dict(result, inLibrary=in_library, refresh=wanted is not None))
            except Exception:
                self._emit("song_library", token, "song_library_error", dict(result, refresh=attempted))

        self._start("song_library", work)

    def album_library(self, browse_id, playlist_id, request_id, wanted):
        def read(api):
            return browsing.load_catalog_album(api, browse_id)[1]

        target = browse_id if library_models.valid_collection_id("album", browse_id) else ""
        self._change_collection_library("album_library", {"browseId": target}, playlist_id,
                                        request_id, wanted, read)

    def playlist_library(self, playlist_id, request_id, wanted):
        target = browsing.bookmarkable_playlist_id(playlist_id)
        self._change_collection_library("playlist_library", {"playlistId": target}, target,
                                        request_id, wanted, lambda api: browsing.read_playlist_library(api, target))

    def _change_collection_library(self, lane, identity, playlist_id, request_id, wanted, read):
        def work(token):
            result = dict(identity, request=request_id)
            attempted = False
            try:
                if (not all(identity.values())
                        or not library_models.valid_playlist_id(playlist_id) or not isinstance(wanted, bool)):
                    raise ValueError("Invalid collection library action")
                with self.store.api(cancelled=lambda: not self._current(lane, token)) as api:
                    controls = read(api)
                    if controls is None or controls["playlistId"] != playlist_id:
                        raise ValueError("Collection library controls unavailable")
                    if controls["inLibrary"] != wanted:
                        attempted = True
                        response = api.rate_playlist(playlist_id, "LIKE" if wanted else "INDIFFERENT")
                        if isinstance(response, dict) and response.get("status", "STATUS_SUCCEEDED") != "STATUS_SUCCEEDED":
                            raise ValueError("Collection library change rejected")
                        controls = read(api)
                        if controls is None or controls["playlistId"] != playlist_id or controls["inLibrary"] != wanted:
                            raise ValueError("Collection library change unverified")
                self._emit(lane, token, lane + "_ready", dict(result, controls=controls, refresh=True))
            except Exception:
                self._emit(lane, token, lane + "_error", dict(result, refresh=attempted))

        self._start(lane, work)

    def artist_subscription(self, browse_id, channel_id, request_id, wanted):
        lane = "artist_subscription"
        cancel = Event()
        target = browse_id.removeprefix("MPLA") if library_models.valid_collection_id("artist", browse_id) else ""

        def work(token):
            result = {"request": request_id, "browseId": target, "channelId": channel_id}
            attempted = False
            try:
                if (not target or not library_models.valid_playlist_id(channel_id)
                        or not channel_id.startswith("UC") or not isinstance(wanted, bool)):
                    raise ValueError("Invalid artist subscription action")
                with self.store.api(cancelled=cancel.is_set) as api:
                    controls = browsing.artist_subscription_controls(artist_compat.get_artist(api, target))
                    if not controls or controls["channelId"] != channel_id:
                        raise ValueError("Artist subscription controls unavailable")
                    if controls["subscribed"] != wanted:
                        browsing.check(cancel.is_set)
                        attempted = True
                        response = (api.subscribe_artist(channel_id) if wanted
                                    else api.unsubscribe_artists([channel_id]))
                        if isinstance(response, dict) and response.get("status", "STATUS_SUCCEEDED") != "STATUS_SUCCEEDED":
                            raise ValueError("Artist subscription change rejected")
                        controls = self._verify_artist_subscription(api, target, channel_id, wanted, cancel)
                self._emit(lane, token, lane + "_ready", dict(result, controls=controls, refresh=True))
            except Exception:
                self._emit(lane, token, lane + "_error", dict(result, refresh=attempted))

        with self._lock:
            self._artist_subscription_cancel.set()
            self._artist_subscription_cancel = cancel
            self._start(lane, work)

    @staticmethod
    def _verify_artist_subscription(api, browse_id, channel_id, wanted, cancel):
        # YouTube Music can acknowledge the write before browse reflects it.
        for delay in _ARTIST_SUBSCRIPTION_VERIFY_DELAYS:
            if cancel.wait(delay):
                raise browsing.BrowseCancelled()
            try:
                controls = browsing.artist_subscription_controls(artist_compat.get_artist(api, browse_id))
            except Exception:
                continue
            if controls and controls["channelId"] != channel_id:
                raise ValueError("Artist subscription channel changed")
            if controls and controls["subscribed"] == wanted:
                return controls
        raise ValueError("Artist subscription change unverified")

    def import_webview(self, request_id):
        if self._outputs is not None:self._outputs.close();self._outputs=None
        with self._lock:
            self._tokens["rating"] += 1
            self._cancel_rating_reads()
            self._tokens["song_library"] += 1
            self._tokens["album_library"] += 1
            self._tokens["playlist_library"] += 1
            self._tokens["playlist_create"] += 1
            self._tokens["playlist_save"] += 1
            self._tokens["playlist_edit"] += 1
            self._tokens["playlist_remove"] += 1
            self._tokens["playlist_move"] += 1
            self._playlist_moves.clear()
            self._tokens["playlist_delete"] += 1
            self._playlist_deletions.clear()
            self._playlist_create_pending = False
            self._tokens["artist_subscription"] += 1
            self._artist_subscription_cancel.set()
        self.cancel_browse("library")
        self.cancel_browse("playlist")
        self.cancel_browse("mix")
        self.cancel_browse("refill")
        self.cancel_browse("catalog")
        self.cancel_browse("content")
        self.cancel_prefetch()
        self.store.cancel_import()
        def work(token):
            try:
                result = self.store.import_webview(cancelled=lambda: not self._current("account", token))
                self._emit("account", token, "login_ready", dict(result, request=request_id))
            except ImportCancelled:
                pass
            except SessionError as error:
                self._emit("account", token, "login_error", {"code": str(error), "request": request_id})
            except Exception:
                self._emit("account", token, "login_error", {"code": "IMPORT_FAILED", "request": request_id})
        self._start("account", work)

    def cancel_login(self):
        with self._lock:
            self._tokens["account"] += 1
        self.store.cancel_import()

    def _prepare_track(self, video_id, cancelled):
        # Foreground and speculative work use identical auth/direct/fallback paths.
        if cancelled():
            raise PreparationCancelled()
        result = None
        try:
            with ExitStack() as resources:
                credentials = {}
                try:
                    if self.store.has_saved():
                        credentials = resources.enter_context(self.store.playback_credentials())
                except SessionError:
                    pass
                result = self.prepare(video_id, self.cache, cancelled=cancelled,
                                    deno_path=self.runtime / "bin/deno", **credentials)
            return result
        except BaseException:
            if result is not None:
                result.path.unlink(missing_ok=True)
            raise

    def update_ytdlp(self):
        def work(token):
            try:
                version = ytdlp_update.install_update(
                    self.runtime, data_directory() / "yt-dlp", self.ytdlp_version,
                    lambda: not self._current("ytdlp", token))
                phase = "restart" if version else "current"
            except Exception:
                version, phase = None, "failed"
            with self._lock:
                if self._current("ytdlp", token):
                    self._ytdlp_phase = phase
                    self.send("ytdlp_update", {"phase": phase, "version": version or self.ytdlp_version})

        with self._lock:
            if self.ytdlp_version and not self._closed and self._ytdlp_phase not in ("updating", "restart"):
                self._ytdlp_phase = "updating"
                self._start("ytdlp", work)

    def _discard_prefetch(self, job):
        if job is None:
            return
        with self._lock:
            job.cancel.set()
            result, job.result = job.result, None
        if result is not None:
            result.path.unlink(missing_ok=True)

    def cancel_prefetch(self):
        with self._lock:
            job, self._prefetch = self._prefetch, None
        self._discard_prefetch(job)

    def _output_event(self, event, payload):
        with self._lock:
            if not self._closed:self.send(event,payload)

    def _resolve_stream(self, video_id, cancelled, direct=True):
        from .audio import resolve_stream
        from .cast_diagnostics import record
        record('stream.credentials_begin')
        with ExitStack() as resources:
            credentials = {}
            try:
                if self.store.has_saved():
                    credentials = resources.enter_context(self.store.playback_credentials())
            except SessionError:
                pass
            record('stream.credentials_ready')
            return resolve_stream(video_id,cancelled=cancelled,deno_path=self.runtime/"bin/deno",direct=direct,**credentials)

    def outputs(self):
        with self._lock:
            if self._closed:return None
            if self._outputs is None:
                from .cast import CastManager
                import logging
                logger=logging.getLogger("pychromecast")
                logger.addHandler(logging.NullHandler());logger.propagate=False
                self._outputs=CastManager(self._output_event,self._resolve_stream,
                    lambda vid:self._resolve_stream(vid,lambda:False,direct=False))
            return self._outputs

    def scan_outputs(self):
        manager=self.outputs()
        if manager:manager.refresh()

    def select_output(self, device_id, song, request_id):
        manager=self.outputs()
        if not manager:return
        if device_id=="local":
            def prepare(cancelled):
                result=self._prepare_track(song["videoId"],cancelled)
                with self._lock:
                    if cancelled():result.path.unlink(missing_ok=True);raise PreparationCancelled()
                    self._files[result.uri]=result.path
                return result
            manager.return_local(request_id,prepare if song.get("videoId") else None,self.release)
        else:manager.select(device_id,song,request_id)

    def commit_output(self, request_id, position, paused, active, play_request):
        if self._outputs:self._outputs.commit(request_id,position,paused,active,play_request)

    def local_output_ready(self, request_id):
        if self._outputs:self._outputs.local_ready(request_id)

    def abort_output(self, request_id):
        if self._outputs:self._outputs.abort(request_id)

    def cast_play(self, song, request_id):
        self.stop(cancel_refill=False)
        manager=self.outputs()
        if manager:manager.play(song,request_id)

    def cast_command(self, name, value=None):
        if self._outputs:self._outputs.command(name,value)

    def prefetch(self, video_id):
        if self._outputs is not None and self._outputs.active:
            self._outputs.prefetch(video_id)
            return
        with self._lock:
            if self._closed:
                return
            if self._prefetch is not None and self._prefetch.video_id == video_id:
                return  # Includes a failed attempt: do not retry on every UI update.
            self.cancel_prefetch()
            if not isinstance(video_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
                return
            job = _Prefetch(video_id)
            self._prefetch = job
            def worker():
                result = None
                try:
                    result = self._prepare_track(video_id, lambda: job.cancel.is_set() or self._closed)
                    with self._lock:
                        if not job.cancel.is_set() and not self._closed:
                            job.result, result = result, None
                except Exception:
                    # Speculative failure must not stop the current song or show
                    # a playback error. A foreground request can try normally.
                    pass
                finally:
                    if result is not None:
                        result.path.unlink(missing_ok=True)
                    job.done.set()
                    with self._lock:
                        self._threads.discard(thread)
            # Always run finally/done, including cancellation before thread start.
            thread = Thread(target=worker, name="felismusic-prefetch", daemon=True)
            self._threads.add(thread)
            thread.start()

    def stop(self, *, cancel_refill=True):
        if self._outputs is not None:self._outputs.stop()
        with self._lock:
            self._play_cancel.set()
            self._tokens["play"] += 1
            self._tokens["mix"] += 1
            if cancel_refill:
                self._tokens["refill"] += 1
        self.cancel_prefetch()

    def play(self, video_id, request_id):
        with self._lock:
            job = self._prefetch
            if job is not None and job.video_id == video_id:
                self._prefetch = None  # Transfer ownership before stop cancels the slot.
            else:
                job = None
        # A normal track transition must not discard an in-flight radio refill.
        self.stop(cancel_refill=False)
        cancel = Event()
        with self._lock:
            self._play_cancel = cancel
        def work(token):
            result = None
            prefetched = False
            def cancelled():
                return cancel.is_set() or not self._current("play", token)
            try:
                if job is not None:
                    # Handoff a still-running download rather than starting a duplicate.
                    while not job.done.wait(0.1):
                        if cancelled():
                            raise PreparationCancelled()
                    with self._lock:
                        result, job.result = job.result, None
                    prefetched = result is not None
                if cancelled():
                    raise PreparationCancelled()
                if result is None:
                    result = self._prepare_track(video_id, cancelled)
                with self._lock:
                    if cancelled():
                        return
                    uri = result.uri
                    self._files[uri] = result.path
                    self.send("audio_ready", {"request": request_id, "uri": uri,
                                              "prefetched": prefetched})
                    result = None  # QML owns this completed file until release().
            except PreparationCancelled:
                pass
            except Exception:
                self._emit("play", token, "audio_error", {"request": request_id})
            finally:
                self._discard_prefetch(job)
                if result is not None:
                    result.path.unlink(missing_ok=True)
        if not self._start("play", work, always_run=True):
            self._discard_prefetch(job)

    def release(self, uri):
        with self._lock:
            path = self._files.pop(str(uri), None)
        if path is not None:
            path.unlink(missing_ok=True)

    def logout(self):
        self.stop()
        if self._outputs is not None:self._outputs.close();self._outputs=None
        with self._lock:
            self._tokens["account"] += 1
            self._tokens["search"] += 1
            self._tokens["rating"] += 1
            self._cancel_rating_reads()
            self._tokens["song_library"] += 1
            self._tokens["album_library"] += 1
            self._tokens["playlist_library"] += 1
            self._tokens["playlist_create"] += 1
            self._tokens["playlist_save"] += 1
            self._tokens["playlist_edit"] += 1
            self._tokens["playlist_remove"] += 1
            self._tokens["playlist_move"] += 1
            self._playlist_moves.clear()
            self._tokens["playlist_delete"] += 1
            self._playlist_deletions.clear()
            self._playlist_create_pending = False
            self._tokens["artist_subscription"] += 1
            self._artist_subscription_cancel.set()
            self._tokens["library"] += 1
            self._tokens["playlist"] += 1
            self._tokens["catalog"] += 1
            self._tokens["content"] += 1
            self._tokens["mix"] += 1
            for key in list(self._tokens):
                if ":" in key:
                    self._tokens[key] += 1
            self._browse_pinned.clear()
        try:
            # The WebEngine may still hold open files. Reset its own profile
            # on next process start, before QML imports the WebEngine module.
            request_reset()
            self.store.logout()
            self.send("signed_out", {})
        except Exception:
            self.send("account_error", {"code": "LOGOUT_FAILED"})

    def shutdown(self):
        if self._outputs is not None:self._outputs.close();self._outputs=None
        with self._lock:
            self._closed = True
            self._play_cancel.set()
            self._artist_subscription_cancel.set()
            files = list(self._files.values())
            self._files.clear()
        self.cancel_prefetch()
        self.store.cancel_import()
        for path in files:
            path.unlink(missing_ok=True)


_controller = None
_profile_lock = None


def initialize():
    global _controller, _profile_lock
    if _controller is not None:
        return {"ready": True, "ytdlp_version": _controller.ytdlp_version}
    import sys
    import os
    sys.dont_write_bytecode = True
    # Deno otherwise tries ~/.cache/deno, outside our Sailjail namespace.
    os.environ["DENO_DIR"] = str(cache_directory() / "deno")
    os.environ["DENO_NO_UPDATE_CHECK"] = "1"
    runtime = Path(__file__).resolve().parents[2] / "vendor"
    packages = runtime / "python"
    if not packages.is_dir() or not (runtime / "bin/deno").is_file():
        return {"ready": False}
    # No home venv, pip, .pth execution or startup downloads.
    sys.path.insert(0, str(packages))
    descriptor = None
    try:
        descriptor = acquire_profile_lock()
        cleanup_stale_auth()
        store = SessionStore()
        finish_pending_reset(store.logout)
        browser_login.protect_own_profile()
        import ytmusicapi
        version = ytdlp_update.load_version(packages, data_directory() / "yt-dlp")
    except (ImportError, OSError, StopIteration, ValueError, SessionError, browser_login.LoginProbeError):
        if descriptor is not None:
            os.close(descriptor)
        return {"ready": False}
    _profile_lock = descriptor  # retain until process exit, including Gecko shutdown
    import pyotherside
    _controller = Controller(pyotherside.send, runtime=runtime, store=store)
    _controller.ytdlp_version = version
    pyotherside.atexit(_controller.shutdown)
    return {"ready": True, "ytdlp_version": version}


def update_ytdlp():
    _controller.update_ytdlp()


def search(query, request_id, search_filter="songs", search_scope=None):
    _controller.search(query, request_id, search_filter, search_scope)


def load_library(request_id, order=None):
    _controller.load_library(request_id, order)


def create_playlist(title, privacy, request_id, video_ids=None):
    _controller.create_playlist(title, privacy, request_id, video_ids)


def playlist_save_targets(request_id):
    _controller.playlist_save_targets(request_id)


def save_playlist_songs(playlist_id, video_ids, duplicates, request_id, minimum=None):
    _controller.save_playlist_songs(playlist_id, video_ids, duplicates, request_id, minimum)


def edit_playlist(playlist_id, title, description, privacy, request_id):
    _controller.edit_playlist(playlist_id, title, description, privacy, request_id)


def remove_playlist_songs(playlist_id, items, request_id):
    _controller.remove_playlist_songs(playlist_id, items, request_id)


def move_playlist_song(playlist_id, item, neighbor, direction, removed, request_id):
    _controller.move_playlist_song(playlist_id, item, neighbor, direction, removed, request_id)


def delete_playlist(playlist_id, title, request_id, recheck=False):
    _controller.delete_playlist(playlist_id, title, request_id, recheck)


def load_playlist(playlist_id, request_id):
    _controller.load_playlist(playlist_id, request_id)


def load_catalog(category, request_id, order=None):
    _controller.load_catalog(category, request_id, order)


def load_content(kind, browse_id, section, request_id, radio_id=None):
    _controller.load_content(kind, browse_id, section, request_id, radio_id)


def load_mix(video_id, request_id):
    _controller.load_mix(video_id, request_id)


def load_collection_mix(playlist_id, request_id):
    _controller.load_collection_mix(playlist_id, request_id)


def refill_mix(video_id, request_id):
    _controller.refill_mix(video_id, request_id)


def request_more(lane, request_id):
    _controller.request_more(lane, request_id)


def pin_browse(lane, request_id, pinned=True):
    _controller.pin_browse(lane, request_id, pinned)


def cancel_browse(lane, request_id=None):
    _controller.cancel_browse(lane, request_id)


def play(video_id, request_id):
    _controller.play(video_id, request_id)


def prefetch(video_id):
    _controller.prefetch(video_id)


def stop():
    _controller.stop()


def release(uri):
    _controller.release(uri)


def song_rating(video_id, request_id):
    _controller.song_rating(video_id, request_id)


def rate_song(video_id, rating, request_id):
    _controller.rate_song(video_id, rating, request_id)


def song_library(video_id, album_id, request_id, wanted=None):
    _controller.song_library(video_id, album_id, request_id, wanted)


def album_library(browse_id, playlist_id, request_id, wanted):
    _controller.album_library(browse_id, playlist_id, request_id, wanted)


def playlist_library(playlist_id, request_id, wanted):
    _controller.playlist_library(playlist_id, request_id, wanted)


def artist_subscription(browse_id, channel_id, request_id, wanted):
    _controller.artist_subscription(browse_id, channel_id, request_id, wanted)


def check_account():
    _controller.check_account()


def import_webview(request_id):
    _controller.import_webview(request_id)


def cancel_login():
    _controller.cancel_login()


def logout():
    _controller.logout()


def scan_outputs():
    _controller.scan_outputs()


def select_output(device_id, song, request_id):
    _controller.select_output(device_id, song, request_id)


def commit_output(request_id, position, paused, active, play_request):
    _controller.commit_output(request_id, position, paused, active, play_request)


def local_output_ready(request_id):
    _controller.local_output_ready(request_id)


def cast_play(song, request_id):
    _controller.cast_play(song, request_id)


def cast_command(name, value=None):
    _controller.cast_command(name, value)


def shutdown():
    if _controller is not None:
        _controller.shutdown()


def load_artist_mix(radio_id, request_id):
    _controller.load_artist_mix(radio_id, request_id)


def load_artist_shuffle(browse_id, order, request_id):
    _controller.load_artist_shuffle(browse_id, order, request_id)


def load_upload_mix(radio_id, browse_id, title, request_id):
    _controller.load_upload_mix(radio_id, browse_id, title, request_id)


def abort_output(request_id):
    _controller.abort_output(request_id)
