# Desktop audio resolver

`felismusic/direct_audio.py` is copied unchanged from FelisMusic Desktop 1.0.1:

- Repository: https://github.com/MiPal666/FelisMusic-Desktop
- Commit: `b9887b3`
- Path: `desktop/felismusic_gui/direct_audio.py`
- License: GPL-3.0-or-later, see `../LICENSE`.

`felismusic/audio.py` is the Sailfish preparation adapter. It preserves the direct
download → yt-dlp fallback sequence and cancellation semantics without importing
the desktop UI, Cast discovery or the desktop GStreamer controller.

The controller supplies scoped temporary cookies from the verified app session
for the yt-dlp fallback. The direct public-catalogue path stays anonymous.
The caller chooses the audio device/player and owns completed cache files.

# Desktop library artist paging

`browsing.library_artist_songs` adapts `LibraryArtistSongPages` from
`desktop/felismusic_gui/paging.py` in the same Desktop repository (GPL-3.0-or-later).
It retains the exact MPLA library shelf, consumes continuation pages and rejects
repeated continuation tokens. Imports stay inside the function so pure models
and the controller remain usable without the bundled runtime on the test host.

# Desktop search, profiles and uploads

`felismusic/search_adapter.py`, `profiles.py` and `uploads.py` are copied from
`desktop/felismusic_gui/search.py`, `profiles.py` and `uploads.py` in the local
Desktop 1.0.1 checkout at implementation time (2026-11-12), GPL-3.0-or-later.
The corresponding parser regressions are adapted in `tests/test_search_*parser.py`
and `test_search_upload_links.py`. They preserve server-selected Library tabs,
profile section/cursor validation and private artist links from upload albums.

`searching.py` and `search_details.py` adapt Desktop backend normalization, scope
restrictions and detail endpoint choices to uniform Silica model roles. Profile
continuations are parked between explicit requests; failures retain the previous
cursor and rows for retry. These modules do not import Desktop Qt or Cast code.

# Uploaded library shelves and finite artist mixes (build 71)

`UploadSongPages` in `paging.py` is copied from Desktop
`desktop/felismusic_gui/paging.py` (local 1.0.1 checkout, 2026-11-12,
GPL-3.0-or-later), with pure parser regressions adapted as
`tests/test_upload_song_parser.py`. The existing collection pager is extended
with private album/artist endpoints. `browsing.upload_artist_mix_pages` adapts
Desktop `startUploadArtistMix` to a finite, progressive, occurrence-preserving
WatchPages reader. This is distinct from deduplicated, unbounded catalog radio.

# Library profiles and podcasts (build 72)

The copied `profiles.load_library_profiles` reader is split into progressive
`library_profile_pages` and a compatibility complete-list wrapper. Server filter
identity/params, parser validation and continuation guards remain unchanged.
The existing collection pager adds upstream `get_library_podcasts` and
`parse_podcast` for its grid continuation pages. No alternate channel endpoint
or invented search/library filter is used.

# Artist carousel compatibility (SFOS build 100)

`felismusic/artist_compat.py` is a local adapter for bundled ytmusicapi 1.12.3.
`ytmusicapi/parsers/i18n.py:parse_channel_contents` requires
`musicCarouselShelfRenderer.header.musicCarouselShelfBasicHeaderRenderer.title`
for every carousel; phone diagnostic 99 confirmed KeyError on missing header.
A copied client/parser excludes only carousels without a header from category
classification. It does not modify the upstream distribution, original response,
shared parser or other parsing rules. Untitled carousel contents cannot be
classified by this upstream parser and are omitted; named categories and songs
are preserved. Four tests exercise actual bundled get_artist/Parser. Remove or
reassess the adapter when upgrading ytmusicapi, using the regression fixture.
Desktop has the same reported issue; porting awaits successful SFOS phone QA.
