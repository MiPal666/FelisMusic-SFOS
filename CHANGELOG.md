# Changelog

## 1.0.3-1

- Bundle yt-dlp 2026.11.23 to fix local playback fallback for tracks that failed
  with “Requested format is not available”.
- About displays the active yt-dlp version and lets users install an update
  between RPM releases. A successful update takes effect after reopening the app.

## 1.0.2-1

- Like or dislike the current song directly from the playback queue. Tap the
  highlighted button again to clear the rating.
- The queue's heart indicator updates when YouTube Music confirms the change.

## 1.0.0

First stable Sailfish OS release, prepared from the phone-tested 0.1.0-114 build.

- Native YouTube Music library, typed search, uploads, profiles and podcasts.
- Playlist editing, song/collection actions, selection and queue management.
- Mixes, shuffle/repeat and source navigation.
- Phone playback and Google Cast speakers/groups with volume controls.
- Cover, lock-screen and Bluetooth media controls.
- Google sign-in, saved sessions and automatic return to Library after sign-in.
- English/Czech interface, named list counts and short in-app help.
- Handles artist pages that offer releases without a songs section.
- Stable About/help text, project/issue links and public project documentation.

Development build history is retained in [docs/DEVELOPMENT_HISTORY.md](docs/DEVELOPMENT_HISTORY.md)
and [MIGRATION.md](MIGRATION.md). Michal approved the 1.0.0-1 phone upgrade,
version display, project links and preserved sign-in on 2026-11-16.
