"""Desktop search scopes and typed results adapted to native Sailfish rows.

Uses the upstream Desktop tab/profile/upload adapters, with no Qt dependency.
"""
import json
from . import library
from .search_adapter import search_music

CATALOG_FILTERS = ('all', 'songs', 'playlists', 'albums', 'artists', 'videos', 'profiles', 'podcasts', 'episodes')
LIBRARY_FILTERS = ('all', 'songs', 'albums', 'artists')
AUDIO_KINDS = ('song', 'video', 'upload_song', 'episode')
FORCED = {'songs':'song', 'videos':'video', 'albums':'album', 'artists':'artist',
          'playlists':'playlist', 'profiles':'profile', 'podcasts':'podcast', 'episodes':'episode'}


def options(search_filter, scope):
    if scope not in ('catalog', 'library', 'uploads') or search_filter not in CATALOG_FILTERS:
        raise ValueError('Invalid search scope or filter')
    if scope == 'uploads' or scope == 'library' and search_filter not in LIBRARY_FILTERS:
        search_filter = 'all'
    kwargs = {'limit': 20}
    if search_filter != 'all':
        kwargs['filter'] = search_filter
    if scope != 'catalog':
        kwargs['scope'] = scope
    return search_filter, kwargs


def podcast_id(item):
    value = item.get('podcastId') or item.get('playlistId') or item.get('browseId') or ''
    if isinstance(value, str):
        value = value.removeprefix('MPSP').removeprefix('VL')
    return value if library.valid_playlist_id(value) else ''


def normalize(item, forced='', scope='catalog'):
    if not isinstance(item, dict):
        return None
    browse_id = item.get('browseId') or ''
    if library.valid_collection_id('upload_album', browse_id):
        kind = 'upload_album'
    elif library.valid_collection_id('upload_artist', browse_id):
        kind = 'upload_artist'
    elif item.get('videoId'):
        private_album = (item.get('album') or {}).get('id', '') if isinstance(item.get('album'), dict) else ''
        private_artist = any(library.valid_collection_id('upload_artist', a.get('id', ''))
                             for a in library.artist_items(item.get('artists')))
        uploaded = scope == 'uploads' or item.get('entityId') or private_artist or library.valid_collection_id('upload_album', private_album)
        kind = 'upload_song' if uploaded else forced or item.get('resultType') or 'song'
    else:
        kind = forced or item.get('resultType') or str(item.get('category') or '').lower()
    kind = {'single':'album', 'ep':'album', 'channel':'profile', 'albums':'album', 'artists':'artist',
            'playlists':'playlist', 'songs':'song', 'videos':'video', 'podcasts':'podcast', 'episodes':'episode'}.get(kind, kind)
    row = dict(library.song({}, kind=kind), playlistId='', radioId='')
    if item.get('videoId'):
        if kind not in AUDIO_KINDS:
            kind = 'song'
        row.update(library.song(item, kind=kind))
        if not row['playable']:
            return None
    elif kind in ('album', 'artist', 'upload_album', 'upload_artist', 'profile'):
        valid = (library.valid_collection_id('artist', browse_id) if kind == 'profile'
                 else library.valid_collection_id(kind, browse_id))
        if not valid:
            return None
        title = (item.get('artist') or item.get('name') or item.get('title')) if kind in ('artist', 'upload_artist', 'profile') else item.get('title') or item.get('name')
        row.update(browseId=browse_id, title=str(title or ''),
                   subtitle=library.artist_names(item.get('artists')), year=str(item.get('year') or ''),
                   thumbnail=library.thumbnail(item.get('thumbnails')) or library.thumbnail(item.get('thumbnail')))
    elif kind in ('podcast', 'playlist') or item.get('playlistId'):
        pid = podcast_id(item) if kind == 'podcast' else (item.get('playlistId') or browse_id.removeprefix('VL'))
        if not library.valid_playlist_id(pid):
            return None
        kind = 'podcast' if kind == 'podcast' or pid in ('SE', 'RDPN') else 'playlist'
        channel = item.get('channel') or item.get('author') or {}
        row.update(kind=kind, playlistId=pid, browseId=browse_id,
                   title=str(item.get('title') or item.get('name') or ''),
                   subtitle=str(channel.get('name') or '') if isinstance(channel, dict) else str(channel),
                   thumbnail=library.thumbnail(item.get('thumbnails')) or library.thumbnail(item.get('thumbnail')))
    else:
        return None
    if kind == 'upload_artist':
        candidate = item.get('radioId') or ''
        row['radioId'] = candidate.strip() if isinstance(candidate, str) and library.valid_playlist_id(candidate.strip()) else ''
    if kind not in AUDIO_KINDS:
        row['summaryJson'] = json.dumps(library.collection_header(item, album=kind in ('album', 'upload_album')), ensure_ascii=False)
    return row


def search(api, query, search_filter='all', scope='catalog'):
    search_filter, kwargs = options(search_filter, scope)
    raw = search_music(api, query, **kwargs) or []
    items = []
    for item in raw:
        row = normalize(item, FORCED.get(search_filter, ''), scope)
        if row is not None:
            items.append(row)
    return {'items': items, 'filter': search_filter, 'scope': scope}
