"""Small, credential-free models for native playlist pages."""

import re
import json


def thumbnail(items):
    # Search/library usually return `thumbnails`; watch/radio uses `thumbnail`.
    # Both may contain a list, a single URL dictionary, or a direct URL.
    if isinstance(items, str):
        return items.strip()
    if isinstance(items, dict):
        items = [items]
    if not isinstance(items, (list, tuple)):
        return ""
    for item in reversed(items):
        url = item.get("url") if isinstance(item, dict) else item
        if isinstance(url, str) and url.strip():
            return url.strip()
    return ""


def valid_playlist_id(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,200}", value) is not None


UPLOAD_ALBUM = 'FEmusic_library_privately_owned_release_detail'
UPLOAD_ARTIST = 'FEmusic_library_privately_owned_artist'


def valid_collection_id(kind, value):
    if not valid_playlist_id(value):
        return False
    if kind == 'upload_album':
        return value.startswith(UPLOAD_ALBUM) and len(value) > len(UPLOAD_ALBUM)
    if kind == 'upload_artist':
        return value.startswith(UPLOAD_ARTIST) and len(value) > len(UPLOAD_ARTIST)
    return value.startswith("MPRE") if kind == "album" else kind == "artist" and value.startswith(("UC", "MPLAUC"))


def artist_items(value):
    if isinstance(value, str):
        return [{"name": value}]
    if isinstance(value, dict):
        value = [value]
    return [x for x in value if isinstance(x, dict)] if isinstance(value, (list, tuple)) else []


def artist_names(value):
    return ", ".join(str(x.get("name") or "") for x in artist_items(value) if x.get("name"))


def artist_links(value):
    links, seen = [], set()
    for artist in artist_items(value):
        artist_id = artist.get("id")
        if (valid_collection_id("artist", artist_id) or valid_collection_id("upload_artist", artist_id)) and artist_id not in seen:
            seen.add(artist_id)
            links.append({"id": artist_id, "name": str(artist.get("name") or "")})
    return links


def collection_header(data, *, album=False):
    """Desktop header contract: validate metadata, never infer totals from a page."""
    author = data.get("author") or data.get("channel") or ""
    if isinstance(author, dict):
        author = author.get("name") or ""
    creator = artist_names(data.get("artists") or data.get("artist")) if album else author
    year = data.get("year")
    year = str(year).strip() if isinstance(year, (str, int)) and not isinstance(year, bool) else ""
    if len(year) != 4 or not year.isdigit():
        year = ""
    total = data.get("trackCount")
    if isinstance(total, str) and total.isascii() and total.isdigit():
        total = int(total)
    if isinstance(total, bool) or not isinstance(total, int) or total < 0:
        total = None
    return {"creator": creator if isinstance(creator, str) else "", "year": year,
            "total": total, "duration": data.get("duration") if isinstance(data.get("duration"), str) else "",
            "thumbnail": thumbnail(data.get("thumbnails")) or thumbnail(data.get("thumbnail")),
            "description": data.get("description") if isinstance(data.get("description"), str) else ""}


def song(item, *, album_id="", album_name="", album_thumbnail="", artists=None, kind=None):
    video_id = item.get("videoId") or ""
    playable = (isinstance(video_id, str) and re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id) is not None
                and item.get("isAvailable") is not False)
    album = item.get("album") or {}
    target = next((value for value in ((album.get("id") if isinstance(album, dict) else ""),
                                      item.get("albumId"), album_id)
                   if valid_collection_id("album", value) or valid_collection_id("upload_album", value)), "")
    raw_artists = artist_items(item.get("artistLinks") or item.get("artists") or item.get("artist"))
    effective_artists = raw_artists or artist_items(artists)
    links = artist_links(effective_artists)
    if not links and raw_artists:
        # Match names rather than directing guest-only rows to the album's main artist.
        names = {str(x.get("name") or "") for x in raw_artists}
        links = artist_links([x for x in artist_items(artists) if x.get("name") in names])
    uploaded = (item.get("entityId") or valid_collection_id("upload_album", target)
                or any(valid_collection_id("upload_artist", a.get("id")) for a in effective_artists))
    return {"kind": kind or ("upload_song" if uploaded else "song"),
            "summaryJson": "", "browseId": "", "year": "", "videoId": video_id if playable else "", "playable": playable,
            "title": item.get("title") or "", "subtitle": artist_names(effective_artists),
            "thumbnail": thumbnail(item.get("thumbnails")) or thumbnail(item.get("thumbnail")) or album_thumbnail,
            "duration": str(item.get("duration") or item.get("length") or ""),
            "album": (str(album.get("name") or "") if isinstance(album, dict) else str(album)) or album_name,
            "albumId": target,
            "artistLinksJson": json.dumps(links, ensure_ascii=False),
            "likeStatus": str(item.get("likeStatus") or "UNKNOWN")}


def collections(items, kind):
    rows, seen = [], set()
    for item in items or []:
        browse_id = item.get("browseId")
        if not valid_collection_id(kind, browse_id) or browse_id in seen:
            continue
        seen.add(browse_id)
        row = song({})  # Uniform ListModel roles, even when switching artist sections.
        row.update(kind=kind, browseId=browse_id,
                   title=str((item.get("artist") or item.get("name") or item.get("title") or "") if kind == "artist"
                             else item.get("title") or ""),
                   subtitle=artist_names(item.get("artists")) if kind == "album" else "",
                   thumbnail=thumbnail(item.get("thumbnails")) or thumbnail(item.get("thumbnail")),
                   year=str(item.get("year") or ""))
        row["summaryJson"] = json.dumps(collection_header(item, album=kind == "album"), ensure_ascii=False)
        rows.append(row)
    return rows


def radio_tracks(data, seed):
    # Generated radio blocks often repeat the seed and other tracks.
    seen = {seed}
    tracks = []
    for raw in data.get("tracks") or []:
        track = song(raw)
        if track["playable"] and track["videoId"] not in seen:
            seen.add(track["videoId"])
            tracks.append(track)
    if not tracks:
        raise ValueError("No new radio tracks")
    return tracks


def playlists(items):
    result = []
    seen = set()
    for item in items:
        playlist_id = item.get("playlistId")
        if not valid_playlist_id(playlist_id) or playlist_id in seen:
            continue
        seen.add(playlist_id)
        result.append({"playlistId": playlist_id, "title": item.get("title") or "",
                       "thumbnail": thumbnail(item.get("thumbnails"))})
    return result


def playlist(data):
    # Keep unavailable rows and duplicate IDs: both are part of playlist order.
    tracks = [dict(song(item), setVideoId=str(item.get("setVideoId") or ""),
                   playlistVideoId=str(item.get("videoId") or "")) for item in data.get("tracks") or []]
    return {"title": data.get("title") or "", "songs": tracks, "header": collection_header(data)}
