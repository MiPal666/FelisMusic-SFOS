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
