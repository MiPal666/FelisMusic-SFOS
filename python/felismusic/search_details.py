"""Details needed by typed search, using the Desktop endpoint distinctions."""
from . import library, searching, artist_diagnostics
from .profiles import load_profile, load_profile_page
from .uploads import load_upload_album


def track(item, *, kind=None, album_id='', album_name='', artwork='', artists=None):
    row = library.song(item, kind=kind, album_id=album_id, album_name=album_name,
                       album_thumbnail=artwork, artists=artists)
    return dict(row, playlistId='')


def pages(api, kind, browse_id, section, cancelled, *, radio_id=None):
    from .browsing import check, artist_sort_orders
    check(cancelled)
    if kind in ('upload_album', 'upload_artist'):
        if not library.valid_collection_id(kind, browse_id):
            raise ValueError('Invalid upload browse ID')
        if kind == 'upload_album':
            data = load_upload_album(api, browse_id)
            title = str(data.get('title') or '')
            art = library.thumbnail(data.get('thumbnails'))
            items = [track(x, kind='upload_song', album_id=browse_id, album_name=title, artwork=art,
                           artists=data.get('artists')) for x in data.get('tracks') or []]
            yield dict(title=title, subtitle=library.artist_names(data.get('artists')), thumbnail=art,
                       year=str(data.get('year') or ''), items=items, more=False,
                       header=library.collection_header(data, album=True))
        else:
            with artist_diagnostics.stage('upload.artist', artist_id=browse_id):
                raw = api.get_library_upload_artist(browse_id, limit=None) or []
            check(cancelled)
            with artist_diagnostics.stage('upload.normalize', artist_id=browse_id):
                title = next((str(a.get('name') or '') for item in raw
                              for a in library.artist_items(item.get('artists'))
                              if a.get('id') == browse_id and a.get('name')), '')
                fallback = [{'id': browse_id, 'name': title or 'Artist'}]
                items = [track(x, kind='upload_song', artists=fallback) for x in raw]
            radio = radio_id if library.valid_playlist_id(radio_id) else ''
            if not radio:
                try:
                    with artist_diagnostics.stage('upload.radio', artist_id=browse_id):
                        for artist in api.get_library_upload_artists(limit=None) or []:
                            if artist.get('browseId') == browse_id:
                                candidate = artist.get('radioId') or ''
                                radio = candidate if library.valid_playlist_id(candidate) else ''
                                break
                except Exception:
                    pass  # Optional metadata must not prevent uploaded song playback.
            check(cancelled)
            with artist_diagnostics.stage('upload.sort', artist_id=browse_id):
                orders = artist_sort_orders(items)
            artist_diagnostics.record('upload.batch', artist_id=browse_id, count=len(items), more=False)
            yield dict(title=title, subtitle='', thumbnail='', items=items, more=False,
                       audioPlaylistId=radio, sortOrders=orders)
        return
    if kind == 'podcast':
        pid = searching.podcast_id({'browseId': browse_id})
        if not pid:
            raise ValueError('Invalid podcast ID')
        if pid == 'SE':
            data = api.get_saved_episodes(limit=None)
            raw = data.get('tracks') or []
        elif pid == 'RDPN':
            data = api.get_episodes_playlist(pid)
            raw = data.get('episodes') or []
        else:
            data = api.get_podcast(pid, limit=None)
            raw = data.get('episodes') or []
        art = library.thumbnail(data.get('thumbnails'))
        channel = data.get('author') or data.get('channel') or {}
        subtitle = str(channel.get('name') or '') if isinstance(channel, dict) else str(channel)
        # As on Desktop, explicit episode rows keep their type; generic tracks
        # returned by podcast collection APIs retain the standard song contract.
        items = [track(x, kind=x.get('resultType') or 'song', artwork=art) for x in raw]
        yield dict(title=str(data.get('title') or ''), subtitle=subtitle, thumbnail=art, items=items, more=False, header=library.collection_header(data))
        return
    if kind != 'profile' or not library.valid_collection_id('artist', browse_id):
        raise ValueError('Unsupported detail')
    data = load_profile(api, browse_id)
    blocks = {key: data.get(key) or {} for key in ('videos', 'playlists')}
    if section == 'auto':
        section = 'videos' if blocks['videos'].get('results') or blocks['videos'].get('params') else 'playlists'
    if section not in blocks:
        raise ValueError('Invalid profile section')
    metadata = dict(title=data.get('name') or '', subtitle='', thumbnail=library.thumbnail(data.get('thumbnails')),
                    section=section, sectionKeys=['videos', 'playlists'], header=library.collection_header(data))
    state = {'params': blocks[section].get('params'), 'started':False, 'complete':False}
    seen = set()
    while True:
        check(cancelled)
        if state['params']:
            try:
                raw, next_state = load_profile_page(api, browse_id, section, state)
            except Exception:
                check(cancelled)
                yield dict(metadata, items=[], more=True, manual=True, failed=True)
                continue
            state = next_state
        else:
            raw, state = blocks[section].get('results') or [], dict(state, complete=True)
        rows = []
        for item in raw:
            row = (searching.normalize(item, 'video') if section == 'videos'
                   else searching.normalize(item, 'playlist'))
            if row is None:
                continue
            key = row['videoId'] or row['playlistId']
            if key not in seen:
                seen.add(key)
                rows.append(row)
        more = not state['complete']
        yield dict(metadata, items=rows, more=more, manual=True)
        if not more:
            return
