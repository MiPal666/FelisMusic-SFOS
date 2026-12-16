# FelisMusic for Sailfish OS

**English** | [Čeština](README.cs.md)

![FelisMusic icon](icons/172x172/harbour-felismusic.png)

**Your YouTube Music library on Sailfish OS, with Chromecast Audio and Google
Cast speaker groups.** FelisMusic is a native Silica app for listening on your
phone, Bluetooth headphones or a Cast receiver.

## Features

- Search the YouTube Music catalogue, your library and uploaded music.
- Browse liked songs, playlists, albums, artists, mixes, profiles, podcasts and history.
- Create and edit your own playlists; add, remove and reorder songs.
- Manage the playback queue, shuffle and repeat; start mixes and recommendations.
- Like or dislike the current song from the queue. Tap the active rating again to clear it.
- Switch between phone playback and Cast speakers or speaker groups.
- Control playback from the app cover, lock screen and Bluetooth media controls.
- Native pull-down and context menus, Google sign-in, English and Czech UI.

## Install via Harpoon

Open [Harpoon](https://github.com/JuhaniLehtimaeki/Harpoon), choose **Scan QR code** and scan the code below to add the application and receive future updates from GitHub Releases. Alternatively, add the [repository URL](https://github.com/MiPal666/FelisMusic-SFOS) manually.

<img src="docs/harpoon-qr.svg" alt="Harpoon QR code for FelisMusic-SFOS" width="246">

## Install 1.0.4-1

Download `harbour-felismusic-1.0.4-1.aarch64.rpm` from
[Releases](https://github.com/MiPal666/FelisMusic-SFOS/releases).
Close the running app, open the RPM on your phone and confirm installation.
Alternatively, in the directory containing the downloaded RPM:

```sh
sudo pkcon install-local harbour-felismusic-1.0.4-1.aarch64.rpm
```

The current package targets **aarch64**. Development builds were tested on the
**Jolla Phone 2026 with Sailfish OS 5.2.0.22**, including local/Cast playback,
Bluetooth controls and saved sign-in. Other devices and older Sailfish versions
have not been verified. Python 3.11 or newer and the required Sailfish components
are installed through RPM dependencies. Python application libraries and ARM64
Deno are bundled; no phone virtual environment or manual pip installation is needed.

## First start

1. When signed out, FelisMusic opens **Account**. Choose **Sign in** and finish Google sign-in.
2. Once the account is verified, the app opens **Library**. Saved sign-in is checked on later launches.

Starting with 1.0.4, the saved session is migrated to device-protected Sailfish Secrets;
the old plaintext file is removed only after a verified write. The WebView profile
remains separate. Before a planned downgrade, sign out in 1.0.4. Version 1.0.3
cannot read Secrets; expect to sign in again after downgrading or re-upgrading.
3. Pull down for page actions and **Go to…**. Open **Help** from the Library menu for the short guide.
4. Tap a song to play; tap its title in the bottom player to open **Queue**.
5. Use **Sound output** to choose this phone or a Cast speaker/group on the same network.

Search is also available without signing in. Personal library operations require
a verified account. Service availability and playable content depend on YouTube Music.

## Update yt-dlp

Open **About → Update yt-dlp** to check for a newer stable version. About shows
the version currently in use. After a successful download, close and reopen
FelisMusic to use the update. If the version is already current or the update
fails, the app reports the result and continues using its current version.

At startup, FelisMusic compares the installed RPM and downloaded versions
locally and uses the newest copy that passes integrity and import checks.
For identical versions it uses the RPM copy. Updates downloaded before 1.0.4
have no integrity manifest and are not loaded; use Update yt-dlp to download
a verified copy again. The two newest verified copies and any in-use copies
are retained; legacy copies remain available for rollback to an older RPM.
Updates are stored in the app's data directory and require no
administrator access.

## Notes

- Long titles fade at the end of a list row; automatic scrolling is not enabled.
- Some artists have albums/singles but no songs section, or some results lack an artist link.
- On the phone, both application and system volume apply. For Cast volume use the app controls.
- Uploaded music means music already uploaded to YouTube Music; the app does not upload files.
- This is an independent client, not an official Google or YouTube application.

## Feedback

[Report an issue](https://github.com/MiPal666/FelisMusic-SFOS/issues) with the
version/build from **About**, your phone and Sailfish version, exact steps,
expected/actual behaviour, and whether playback is local or Cast. Screenshots
and relevant logs help; do not post passwords, session files, cookies or stream URLs.

## Build from source

Install the Sailfish SDK with an aarch64 target, then from the repository root:

```sh
bash tools/build-rpm.sh
```

The default SDK target is `SailfishOS-5.1.0.11-aarch64.default`; override it with
`FELISMUSIC_SDK_TARGET`. Set `FELISMUSIC_SFDK` if `sfdk` is not in its default SDK
location. The helper prepares pinned runtime dependencies on the build host
(network access to PyPI and upstream Deno releases is needed initially), then
increments the RPM `Release` in the spec before building the package under
`RPMS/`. A failed SDK build still uses that number.
For a release build that uses the version and release from the spec as written,
run `bash tools/build-rpm.sh --release`.
See [THIRD_PARTY.md](THIRD_PARTY.md) for the payload
inventory. Generated runtime files are not committed to Git.

For host-side regression tests (Python/Node; Qt tests also need PyQt5 and Qt tools):

```sh
python3 -m unittest discover -s tests
```

Development documentation: [migration notes](MIGRATION.md),
[desktop reference](DESKTOP_REFERENCE.md), [feature comparison](DESKTOP_PARITY.md),
and [historical build diary](docs/DEVELOPMENT_HISTORY.md).
[Desktop version](https://github.com/MiPal666/FelisMusic-Desktop) is a separate project.

## License

Copyright © 2026 Michal Kasík (MiPal666). FelisMusic is licensed under
**GPL-3.0-or-later**; see [LICENSE](LICENSE) and [COPYRIGHT](COPYRIGHT).
Bundled dependencies retain their own licenses; see [THIRD_PARTY.md](THIRD_PARTY.md).
