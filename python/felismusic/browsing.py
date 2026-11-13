"""Album and artist reads, preserving desktop catalogue/library distinctions."""
from copy import copy

from . import library, artist_diagnostics, artist_compat


class BrowseCancelled(Exception):
    pass


def check(cancelled):
    if cancelled():
        raise BrowseCancelled()


def catalog(api, category):
    if category == 'songs':
        return [library.song(item) for item in api.get_library_songs(limit=None)]
    if category == 'liked':
        data = api.get_liked_songs(limit=None)
        return [library.song(dict(item, likeStatus=item.get('likeStatus') or 'LIKE'))
                for item in data.get('tracks') or []]
    if category == 'albums':
        return library.collections(api.get_library_albums(limit=None), 'album')
    if category == 'artists':
        return library.collections(api.get_library_artists(limit=None), 'artist')
    raise ValueError('Unknown library category')


def library_artist_songs(api, browse_id, cancelled):
    # Adapted from Desktop paging.LibraryArtistSongPages. Never strip MPLA here:
    # get_artist strips it internally and would silently show the public catalogue.
    from ytmusicapi.parsers.library import get_library_contents
    from ytmusicapi.parsers.playlists import parse_playlist_items
    from ytmusicapi.navigation import nav
    from ytmusicapi.continuations import get_continuation_params
    body, continuation, seen, tracks = {'browseId': browse_id}, None, set(), []
    while True:
        check(cancelled)
        response = api._send_request('browse', body, continuation) if continuation else api._send_request('browse', body)
        shelf = (nav(response, ['continuationContents', 'musicShelfContinuation']) if continuation
                 else get_library_contents(response, ['musicShelfRenderer']))
        if not isinstance(shelf, dict) or not isinstance(shelf.get('contents'), list):
            raise RuntimeError('Missing library artist shelf')
        tracks.extend(parse_playlist_items(shelf['contents']))
        continuation = get_continuation_params(shelf) if 'continuations' in shelf else None
        if not continuation:
            return tracks
        if continuation in seen:
            raise RuntimeError('Repeated library artist continuation')
        seen.add(continuation)


def _song_library_controls(tracks, video_id):
    for song in tracks:
        if song.get("videoId") != video_id:
            continue
        state = song.get("inLibrary")
        tokens = song.get("feedbackTokens")
        if isinstance(state, bool) and isinstance(tokens, dict):
            token = tokens.get("remove" if state else "add")
            if isinstance(token, str) and token:
                return state, token
    return None


def song_library_controls(api, video_id, album_id):
    data = api.get_watch_playlist(videoId=video_id, limit=1)
    tracks = data.get("tracks") or []
    controls = _song_library_controls(tracks, video_id)
    if controls is not None:
        return controls
    for song in tracks:
        if song.get("videoId") == video_id and isinstance(song.get("album"), dict):
            candidate = song["album"].get("id")
            if library.valid_collection_id("album", candidate):
                album_id = candidate
            break
    if library.valid_collection_id("album", album_id):
        return _song_library_controls(api.get_album(album_id).get("tracks") or [], video_id)
    return None


def album_library_controls(response, playlist_id):
    from ytmusicapi.navigation import nav
    from ytmusicapi.parsers.albums import TWO_COLUMN_RENDERER, TAB_CONTENT, SECTION_LIST_ITEM, RESPONSIVE_HEADER

    if not library.valid_playlist_id(playlist_id):
        return None
    header = nav(response, [*TWO_COLUMN_RENDERER, *TAB_CONTENT, *SECTION_LIST_ITEM, *RESPONSIVE_HEADER], True)
    if not isinstance(header, dict):
        return None
    controls = []
    for button in header.get("buttons") or []:
        toggle = button.get("toggleButtonRenderer") or {}
        toggled = toggle.get("isToggled")
        if not isinstance(toggled, bool):
            continue
        endpoints = [(toggle.get(key) or {}).get("likeEndpoint") or {}
                     for key in ("defaultServiceEndpoint", "toggledServiceEndpoint")]
        if (any((endpoint.get("target") or {}).get("playlistId") != playlist_id for endpoint in endpoints)
                or {endpoint.get("status") for endpoint in endpoints} != {"LIKE", "INDIFFERENT"}):
            continue
        # The endpoints stay fixed. isToggled selects the action currently offered.
        controls.append({"playlistId": playlist_id, "inLibrary": endpoints[int(toggled)]["status"] == "INDIFFERENT"})
    return controls[0] if len(controls) == 1 else None


def bookmarkable_playlist_id(value):
    if not library.valid_playlist_id(value):
        return ""
    playlist_id = value.removeprefix("VL")
    if playlist_id in ("LM", "SE", "HL") or playlist_id.startswith(("RD", "OLAK", "ML")):
        return ""
    return playlist_id


def playlist_search_results(items):
    def candidates():
        for item in items or []:
            browse_id = item.get("browseId")
            playlist_id = item.get("playlistId")
            if not playlist_id and isinstance(browse_id, str) and browse_id.startswith("VL"):
                playlist_id = browse_id
            yield dict(item, playlistId=bookmarkable_playlist_id(playlist_id))

    return library.playlists(candidates())


def playlist_library_controls(response, playlist_id, data):
    playlist_id = bookmarkable_playlist_id(playlist_id)
    if not playlist_id or data.get("owned") is not False:
        return None
    if data.get("id") and bookmarkable_playlist_id(data["id"]) != playlist_id:
        return None
    try:
        return album_library_controls(response, playlist_id)
    except (AttributeError, TypeError):
        return None


def is_owned_playlist(data, playlist_id):
    returned_id = data.get("id")
    return (data.get("owned") is True and bool(playlist_id)
            and (not returned_id or bookmarkable_playlist_id(returned_id) == playlist_id))


def read_playlist_library(api, playlist_id):
    from .paging import PlaylistPages

    pager = PlaylistPages(api, playlist_id)
    pager.next_page()
    return pager.metadata.get("playlistLibrary")


def load_catalog_album(api, browse_id):
    # Keep the explicit control from the same browse read, as on desktop.
    client = copy(api)
    send = api._send_request
    responses = []

    def capture(*args, **kwargs):
        response = send(*args, **kwargs)
        responses.append(response)
        return response

    client._send_request = capture
    data = dict(client.get_album(browse_id))
    controls = None
    if len(responses) == 1:
        try:
            controls = album_library_controls(responses[0], data.get("audioPlaylistId"))
        except (AttributeError, TypeError):
            # An unsupported optional control must not hide the album tracks.
            pass
    return data, controls


def artist_subscription_controls(data):
    channel = data.get("channelId")
    subscribed = data.get("subscribed")
    if (library.valid_playlist_id(channel) and channel.startswith("UC") and len(channel) > 2
            and isinstance(subscribed, bool)):
        return {"channelId": channel, "subscribed": subscribed}
    return None


def artist_metadata(data):
    return {'title': str(data.get('name') or ''), 'subtitle': '', 'year': '',
            'header': library.collection_header(data),
            'thumbnail': library.thumbnail(data.get('thumbnails')) or library.thumbnail(data.get('thumbnail')),
            'artistSubscription': artist_subscription_controls(data),
            'radioId': (data.get('radioId') or '').strip() if isinstance(data.get('radioId'), str) else '',
            'hasSongs': bool((data.get('songs') or {}).get('browseId')
                             or any(library.song(x)['playable'] for x in (data.get('songs') or {}).get('results') or []))}


def _artist_data(api, browse_id):
    with artist_diagnostics.stage('artist', artist_id=browse_id):
        data = artist_compat.get_artist(api, browse_id)
    with artist_diagnostics.stage('metadata', artist_id=browse_id):
        metadata = artist_metadata(data)
    return data, metadata


def content(api, kind, browse_id, section, cancelled):
    if not library.valid_collection_id(kind, browse_id):
        raise ValueError('Invalid browse ID')
    check(cancelled)
    if kind == 'album':
        data, controls = load_catalog_album(api, browse_id)
        art = library.thumbnail(data.get('thumbnails')) or library.thumbnail(data.get('thumbnail'))
        songs = [library.song(item, album_id=browse_id, album_name=str(data.get('title') or ''),
                              album_thumbnail=art, artists=data.get('artists')) for item in data.get('tracks') or []]
        return {'title': str(data.get('title') or ''), 'subtitle': library.artist_names(data.get('artists')),
                'thumbnail': art, 'year': str(data.get('year') or ''), 'items': songs,
                'header': library.collection_header(data, album=True),
                'audioPlaylistId': data.get('audioPlaylistId') or '', 'albumLibrary': controls}
    if section not in ('library', 'songs', 'albums', 'singles') or (section == 'library' and not browse_id.startswith('MPLAUC')):
        raise ValueError('Invalid artist section')
    data, metadata = _artist_data(api, browse_id)
    check(cancelled)
    fallback = [{'id': browse_id.removeprefix('MPLA'), 'name': metadata['title']}]
    if section == 'library':
        raw = library_artist_songs(api, browse_id, cancelled)
    else:
        block = data.get(section) or {}
        raw = block.get('results') or []
        pointer = block.get('browseId')
        if pointer:
            check(cancelled)
            if section == 'songs':
                if not library.valid_playlist_id(pointer):
                    raise ValueError('Invalid artist song shelf')
                raw = api.get_playlist(pointer, limit=None).get('tracks') or []
            elif block.get('params'):
                raw = api.get_artist_albums(pointer, block['params'], limit=None)
    items = (library.collections(raw, 'album') if section in ('albums', 'singles')
             else [library.song(item, artists=fallback) for item in raw])
    return dict(metadata, items=items)


def playlist_pages(api, playlist_id, cancelled, *, liked=False):
    from .paging import PlaylistPages
    pager = PlaylistPages(api, playlist_id, liked=liked)
    for tracks, more in read_pages(pager, cancelled):
        if liked:
            tracks = [dict(item, likeStatus=item.get('likeStatus') or 'LIKE') for item in tracks]
        result = library.playlist(dict(pager.metadata, tracks=tracks))
        editable = None
        target = bookmarkable_playlist_id(playlist_id)
        privacy = pager.metadata.get("privacy")
        if is_owned_playlist(pager.metadata, target) and privacy in ("PRIVATE", "UNLISTED", "PUBLIC"):
            editable = {"title": result["title"], "description": pager.metadata.get("description") or "",
                        "privacy": privacy}
        yield dict(result, more=more, playlistLibrary=pager.metadata.get("playlistLibrary"), playlistEditor=editable)


def read_pages(pager, cancelled):
    while True:
        check(cancelled)
        tracks, more = pager.next_page()
        check(cancelled)
        yield tracks, more
        if not more:
            break


def catalog_pages(api, category, cancelled, order=None):
    if order is not None and (order not in ('recently_added', 'a_to_z', 'z_to_a')
                              or category not in ('songs', 'albums', 'artists', 'upload_songs', 'upload_albums', 'upload_artists', 'profiles', 'podcasts')):
        raise ValueError('Unsupported catalog order')
    check(cancelled)
    if category == 'history':
        check(cancelled)
        yield {'items': [library.song(item) for item in api.get_history() or []], 'more': False}
    elif category == 'mixes':
        yield {'items': personalized_mixes(api), 'more': False}
    elif category == 'liked':
        accumulated = []
        for page in playlist_pages(api, 'LM', cancelled, liked=True):
            accumulated.extend(page['songs'])
            result = {'items': page['songs'], 'more': page['more']}
            if not page['more']:
                key = lambda index: (str(accumulated[index].get('title') or '').casefold(),
                                     str(accumulated[index].get('subtitle') or '').casefold())
                result['sortOrders'] = {
                    'a_to_z': sorted(range(len(accumulated)), key=key),
                    'z_to_a': sorted(range(len(accumulated)), key=key, reverse=True),
                }
            yield result
    elif category == 'profiles':
        from .profiles import library_profile_pages
        from .searching import normalize
        accumulated = []
        for raw, more in library_profile_pages(api):
            check(cancelled)
            fresh = [row for item in raw if (row := normalize(item, 'profile')) is not None]
            if order in ('a_to_z', 'z_to_a'):
                accumulated.extend(fresh)
                ordered = sorted(accumulated, key=lambda x: (x['title'].casefold(), x['subtitle'].casefold()),
                                 reverse=order == 'z_to_a')
                yield {'items': ordered, 'more': more, 'replace': True}
            else:
                yield {'items': fresh, 'more': more}
    elif category in ('songs', 'upload_songs'):
        from .paging import LibrarySongPages, UploadSongPages
        pager = UploadSongPages if category == 'upload_songs' else LibrarySongPages
        for tracks, more in read_pages(pager(api, order=order), cancelled):
            yield {'items': [library.song(item, kind='upload_song' if category == 'upload_songs' else None) for item in tracks], 'more': more}
    else:
        from .paging import LibraryCollectionPages
        seen = set()
        for raw, more in read_pages(LibraryCollectionPages(api, category, order=order), cancelled):
            if category == 'podcasts':
                from .searching import normalize
                items = [row for item in raw if (row := normalize(item, 'podcast')) is not None]
            elif category.startswith('upload_'):
                from .searching import normalize
                items = [row for item in raw if (row := normalize(item, scope='uploads')) is not None]
            else:
                items = library.collections(raw, 'album' if category == 'albums' else 'artist')
            fresh = [item for item in items if (item.get('playlistId') or item['browseId']) not in seen]
            seen.update(item.get('playlistId') or item['browseId'] for item in fresh)
            if category == 'upload_artists':
                artist_diagnostics.record('upload.artists.items', count=len(fresh), total=len(seen), more=more)
            yield {'items': fresh, 'more': more}


def artist_sort_orders(items, releases=False):
    """Stable Desktop artist ordering, returned as occurrence indices."""
    indices = list(range(len(items)))
    key = lambda i: (str(items[i].get('title') or '').casefold(),
                     str(items[i].get('subtitle') or '').casefold())
    orders = {'a_to_z': sorted(indices, key=key),
              'z_to_a': sorted(indices, key=key, reverse=True)}
    if releases:
        dated = [i for i in indices if str(items[i].get('year') or '').isdigit()]
        dated_set = set(dated)
        undated = [i for i in indices if i not in dated_set]
        for name, reverse in [('newest', True), ('oldest', False)]:
            orders[name] = sorted(dated, key=lambda i: int(items[i]['year']), reverse=reverse) + undated
    return orders


def content_pages(api, kind, browse_id, section, cancelled, *, radio_id=None):
    if kind in ('profile', 'podcast', 'upload_album', 'upload_artist'):
        from .search_details import pages
        yield from pages(api, kind, browse_id, section, cancelled, radio_id=radio_id)
        return
    from contextlib import nullcontext
    diagnostic = (artist_diagnostics.stage('content', artist_id=browse_id, section=section)
                  if kind == 'artist' else nullcontext())
    with diagnostic:
        accumulated = []
        for page in _content_pages(api, kind, browse_id, section, cancelled):
            if kind == 'artist':
                accumulated.extend(page['items'])
                if not page.get('more'):
                    page = dict(page, sortOrders=artist_sort_orders(accumulated, section in ('albums', 'singles')))
            yield page


def _content_pages(api, kind, browse_id, section, cancelled):
    if kind != 'artist' or section not in ('library', 'songs'):
        yield dict(content(api, kind, browse_id, section, cancelled), more=False)
        return
    if not library.valid_collection_id(kind, browse_id):
        raise ValueError('Invalid browse ID')
    if section == 'library' and not browse_id.startswith('MPLAUC'):
        raise ValueError('Invalid library artist')
    check(cancelled)
    data, metadata = _artist_data(api, browse_id)
    fallback = [{'id': browse_id.removeprefix('MPLA'), 'name': metadata['title']}]
    from .paging import LibraryArtistSongPages, PlaylistPages
    if section == 'library':
        pager = LibraryArtistSongPages(api, browse_id)
    else:
        block = data.get('songs') or {}
        pointer = block.get('browseId')
        if not pointer:
            yield dict(metadata, items=[library.song(x, artists=fallback) for x in block.get('results') or []], more=False)
            return
        if not library.valid_playlist_id(pointer):
            raise ValueError('Invalid artist song shelf')
        pager = PlaylistPages(api, pointer)
    page_number = 0
    while True:
        check(cancelled)
        page_number += 1
        with artist_diagnostics.stage('songs.page', artist_id=browse_id, section=section, page=page_number):
            tracks, more = pager.next_page()
            check(cancelled)
            items = [library.song(x, artists=fallback) for x in tracks]
        artist_diagnostics.record('songs.batch', artist_id=browse_id, section=section,
                                  page=page_number, count=len(items), more=more)
        yield dict(metadata, items=items, more=more)
        if not more:
            break


def library_pages(api, cancelled, order=None):
    from .paging import LibraryCollectionPages
    if order not in (None, '', 'a_to_z', 'z_to_a'):
        raise ValueError('Unsupported playlist order')
    seen = set()
    accumulated = []
    for raw, more in read_pages(LibraryCollectionPages(api, 'playlists'), cancelled):
        items = library.playlists(raw)
        fresh = [item for item in items if item['playlistId'] not in seen]
        seen.update(item['playlistId'] for item in fresh)
        if order in ('a_to_z', 'z_to_a'):
            accumulated.extend(fresh)
            # Stable sorting preserves YTM order for identical names.
            ordered = sorted(accumulated, key=lambda item: str(item.get('title') or '').casefold(),
                             reverse=order == 'z_to_a')
            yield {'playlists': ordered, 'more': more, 'replace': True}
        else:
            yield {'playlists': fresh, 'more': more}


def is_dynamic_playlist(playlist_id):
    return isinstance(playlist_id, str) and playlist_id.strip().removeprefix('VL').startswith('RD')


def personalized_mixes(api):
    # Same source and ID-based selection as Desktop loadMixes. Localized home
    # headings are deliberately irrelevant; ordinary recommended playlists are
    # not presented as the user's personalized mix family.
    rows, seen = [], set()
    for section in api.get_home(limit=20) or []:
        if not isinstance(section, dict) or not isinstance(section.get('contents'), list):
            continue
        for item in section['contents']:
            if not isinstance(item, dict):
                continue
            playlist_id = item.get('playlistId') or item.get('browseId') or ''
            if isinstance(playlist_id, str) and playlist_id.startswith('VL'):
                playlist_id = playlist_id[2:]
            if (not library.valid_playlist_id(playlist_id) or not playlist_id.startswith('RDTMAK')
                    or playlist_id in seen):
                continue
            seen.add(playlist_id)
            row = library.song({})
            row.update(kind='mix', browseId=playlist_id, title=str(item.get('title') or ''),
                       thumbnail=library.thumbnail(item.get('thumbnails')) or library.thumbnail(item.get('thumbnail')))
            rows.append(row)
    return rows


def dynamic_mix_pages(api, playlist_id, cancelled):
    from .paging import WatchPages
    pager = WatchPages(api, playlist_id.removeprefix('VL'), shuffle=False)
    first = True
    while True:
        check(cancelled)
        try:
            tracks, more = pager.next_page()
        except BrowseCancelled:
            raise
        except Exception:
            # Same retry boundary as Desktop: retry a failed request using the
            # retained cursor, never a malformed response or repeated token.
            if first or getattr(pager, '_phase', '') not in ('initial_request', 'continuation_request'):
                raise
            yield {'dynamic': True, 'more': True, 'failed': True, 'retryable': True}
            continue
        check(cancelled)
        if first:
            for _ in range(2):
                if any(library.song(track)['playable'] for track in tracks) or not more:
                    break
                check(cancelled)
                tracks, more = pager.next_page()
            if more and not any(library.song(track)['playable'] for track in tracks):
                raise RuntimeError('Empty mix preview')
            first = False
        yield dict(library.playlist({'tracks': tracks}), more=more, dynamic=True)
        if not more:
            return


def upload_artist_mix_pages(api, radio_id, browse_id, title, cancelled):
    """Finite server-issued private watch order; preserve every occurrence."""
    from .paging import WatchPages
    if not library.valid_playlist_id(radio_id) or not library.valid_collection_id('upload_artist', browse_id):
        raise ValueError('Invalid uploaded artist mix')
    pager = WatchPages(api, radio_id, shuffle=False, limit=None)
    first, empty = True, 0
    fallback = [{'id': browse_id, 'name': title}]
    for raw, more in read_pages(pager, cancelled):
        items = [library.song(x, kind='upload_song', artists=fallback) for x in raw]
        items = [x for x in items if x['playable']]
        if first and not items:
            empty += 1
            if not more or empty >= 3:
                raise ValueError('Empty uploaded artist mix')
            continue
        first = False
        yield {'items': items, 'more': more}
    if first:
        raise ValueError('Empty uploaded artist mix')
