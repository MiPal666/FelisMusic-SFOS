# FelisMusic SFOS – maintenance 1.0.4-1

Base: v1.0.3 / 119c672. Branch: maintenance/1.0.4.
Release approved by Michal on 2026-12-15.

## Audit disposition

| Finding | Implementation / remaining verification |
| --- | --- |
| MUSIC-01 | Secrets bridge and journal migration; host regression and native Secrets verification required. |
| MUSIC-02 | Restrictive process umask and own cookie DB/sidecar permissions; verify on device. |
| MUSIC-03 | Deferred logout and stale Gecko preferences recovery; verify native WebView. |
| MUSIC-04 | Deno 2.9.9, protobuf 7.36.2, exact-version OSV check; review live results and test Cast/solver. |
| MUSIC-05 | Same-host HTTPS redirects for in-app PyPI downloads. |
| MUSIC-06 | Owner-only auth scratch files, crash recovery; pre-1.0.4 scratch files in the old temporary location are not blindly removed. |
| MUSIC-07 | Bounded PyPI metadata. |
| MUSIC-08 | Keep two verified copies, never prune a locked in-use copy; retain legacy copies. |
| MUSIC-09 | Check extracted update file hashes before importing code. This is local corruption detection, not a signature against a same-UID attacker. |

## Host release gates

Run in a separate checkout on the build host:

```sh
python3 -B tools/prepare_vendor.py --update
PYTHONPATH="$PWD/vendor/runtime.zip/python" python3 -B -c 'import os,zipfile,json,ytmusicapi; z=zipfile.ZipFile("vendor/runtime.zip"); assert json.loads(z.read("runtime-info.json"))["packages"]["ytmusicapi"]["version"] == "1.12.3"; assert "python/ytmusicapi-1.12.3.dist-info/METADATA" in z.namelist(); assert ytmusicapi.__file__.startswith(os.path.abspath("vendor/runtime.zip") + "/python/"); print(ytmusicapi.__file__)'
PYTHONPATH="$PWD/vendor/runtime.zip/python" python3 -B -m unittest discover -s tests -v
python3 -B tools/audit_vendor.py
bash tools/build-rpm.sh --release
sha256sum RPMS/harbour-felismusic-1.0.4-1.aarch64.rpm
```

Prepare the payload before running tests: parser fixtures depend on the exact
bundled ytmusicapi version, not the host distribution's installed version.
Stop and investigate any regression, OSV match or incomplete audit before building
the release candidate. Qt tests may be skipped if the host Qt dependencies are
missing; record skips. OSV checks exact Python versions from the payload manifest,
not Deno, Sailfish OS libraries or package contents independently. Verify actual
installed package versions and binary architecture. Record the original 1.0.3-1
RPM hash and keep it available for rollback.

## Device release gates

Install only the SHA-256-verified candidate, with FelisMusic closed. Use the existing
Sailjail policy (with the new Secrets permission). Verify installed RPM integrity,
version in About, existing account migration without requiring a new sign-in,
readback after restart, library/search, playlist actions, Direct/InnerTube and
yt-dlp fallback, Deno execution and Bluetooth/MPRIS, Cast discovery/playback and
speaker-group volume. Verify in-app yt-dlp update, restart and RPM fallback;
if no newer stable release is available record that limitation. Inspect permissions
and existence of session files only, never dump cookies, credentials or signed URLs.

Test sign-out and fresh Google sign-in, including a 2FA challenge if used by the
account, only after confirming migrated-session playback. Check the stale
preferences recovery and relaunch behaviour without intentionally deleting a live
Gecko profile. No cache or unrelated application data should be lost.

## Rollback

A downgrade to 1.0.3 is not a reverse migration of Secrets. Before a planned
rollback, sign out in 1.0.4 and close it; on its next start let deferred cleanup
finish, then close again before installing 1.0.3. Re-authenticate in the older
version if necessary. A subsequent re-upgrade may also require fresh sign-in:
the secure state or logout tombstone deliberately takes precedence over any
legacy plaintext. Never delete the secure journal manually to try to recover a
session; doing so could orphan stored secrets. If the candidate will not start,
use the verified previous RPM and report the failure before further cleanup.

Update failures log only a fixed stage, exception class and numeric status codes
(`FelisMusic yt-dlp update.failed`). No raw URL, exception message, subprocess
command or subprocess stderr is logged. A terminal-only probe is not a substitute
for testing the installed application under Sailjail.

Device diagnosis confirmed ENOENT for /usr/bin/python3 inside Sailjail. The
native launcher now provides a fixed --validate-ytdlp mode using libpython
and an isolated interpreter (-I -B) before initializing Qt or Secrets. No
Sailjail permission change. Probe exit codes: 10 import, 11 version/origin,
12 solver, 13 Deno, 14 unexpected validation error. Verify the actual installed
launcher under Sailjail; host tests alone cannot establish sandbox compatibility.

Device test on 2026-12-15 (build 1.0.4-3): in-app yt-dlp update succeeded
under Sailjail; after reopening, the next update check reported the latest
version. Temporary expanded diagnostics removed; minimal failure record retained.
Final release RPM and remaining account/rollback gates still require verification.

## Release verification (2026-12-15)

- Initial full host suite: 596 tests passed with the bundled dependency path.
- Updater-specific suite after the native launcher fix: 14 tests passed.
- Final full-suite output was not supplied in the conversation; do not infer a
  separately recorded 600/600 result.
- OSV: no advisories returned for the 13 bundled Python package versions checked.
- Device: migration, restart, search, library, history, mixes, Bluetooth, Cast,
  updater installation and current-version check, sign-out and new sign-in passed.
- Cookie database mode 0600; auth directory 0700, secure journal and lock 0600;
  legacy session.json absent. After sign-out and restart, .mozilla and reset marker absent.
- Downgrade to 1.0.3-1 and return to 1.0.4-1 reported functional. Passwordless
  reauthentication during rollback was observed; its cause was not established.
- Tested binary source: 1b589e95274a3bfd849624308983819e59381a06. Release documentation updated separately;
  retain the tested RPM rather than rebuilding just to update documentation.
- Tested final RPM SHA256: 63b5adccafd2a0fbd1b5b73d0712e41c4d22eef5534b0559ba8003915d5ffd06
- Rollback RPM SHA256: 4d9347d12bb899404ac92ff6b41e1bb0281920683f43a2b75a44c518d02bc602
