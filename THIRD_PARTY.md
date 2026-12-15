# Third-party components

FelisMusic itself is GPL-3.0-or-later; see [LICENSE](LICENSE) and
[COPYRIGHT](COPYRIGHT). Dependencies keep their own licenses. The following
inventory describes the dependencies bundled in the ARM64 RPM.
The full component license files, including additional notices, are authoritative.

| Component | Bundled version | License declared by upstream |
| --- | --- | --- |
| [yt-dlp](https://pypi.org/project/yt-dlp/2026.11.23/) | 2026.11.23 | Unlicense |
| [yt-dlp-ejs](https://pypi.org/project/yt-dlp-ejs/0.8.0/) | 0.8.0 | Unlicense AND MIT AND ISC |
| [ytmusicapi](https://pypi.org/project/ytmusicapi/1.12.3/) | 1.12.3 | MIT |
| [requests](https://pypi.org/project/requests/2.34.2/) | 2.34.2 | Apache-2.0 |
| [urllib3](https://pypi.org/project/urllib3/2.8.0/) | 2.8.0 | MIT |
| [certifi](https://pypi.org/project/certifi/2026.10.23/) | 2026.10.23 | MPL-2.0 |
| [charset-normalizer](https://pypi.org/project/charset-normalizer/3.5.2/) | 3.5.2 | MIT |
| [idna](https://pypi.org/project/idna/3.20/) | 3.20 | BSD-3-Clause |
| [PyChromecast](https://pypi.org/project/PyChromecast/14.1.1/) | 14.1.1 | MIT |
| [zeroconf](https://pypi.org/project/zeroconf/0.154.0/) | 0.154.0 | LGPL-2.1-or-later |
| [protobuf](https://pypi.org/project/protobuf/7.36.2/) | 7.36.2 | 3-Clause BSD License |
| [casttube](https://pypi.org/project/casttube/0.2.1/) | 0.2.1 | MIT |
| [ifaddr](https://pypi.org/project/ifaddr/0.2.0/) | 0.2.0 | MIT |
| [Deno](https://github.com/denoland/deno/tree/v2.9.9) | 2.9.9 | MIT (see bundled DENO-LICENSE.md) |

The RPM preserves Python wheel metadata and license/NOTICE files in
`/usr/share/harbour-felismusic/vendor/python/*dist-info/`. Zeroconf’s source
license is in `vendor/licenses/zeroconf/`; Deno’s is in
`vendor/licenses/DENO-LICENSE.md`, relative to that application directory.
Deno and dependencies may carry additional notices in their license files.

The package versions and download hashes for the prepared 1.0.0 payload are
recorded in [docs/DEPENDENCIES-1.0.0.json](docs/DEPENDENCIES-1.0.0.json).
The installed payload also contains `vendor/runtime-info.json`. The build helper
pins versions and checks downloaded archives against their published SHA-256
values; it does not install packages into the host Python environment.
`vendor/` is generated and excluded from Git.

Sailfish Silica, Qt, PyOtherSide, GStreamer and the other system runtime libraries
are supplied by Sailfish OS rather than bundled in this repository. They remain
subject to their respective licenses. Track artwork and catalogue metadata
are provided by YouTube Music and their respective rights holders.

## Corresponding upstream sources

The component links above identify the exact versions used. PyPI source
archives are available from each project’s download page; the build uses the
pure Python distribution (or source for zeroconf). Deno’s link identifies its
source tag. Changes to FelisMusic’s runtime dependencies should update this
inventory and retain all upstream license notices.

## Maintenance audit (2026-12-15)

The Python package pins in `tools/prepare_vendor.py` and the Deno pin in
`tools/setup_device_runtime.py` are the source inventory. Audit the actual
built `vendor/runtime-info.json` before release, not the historical 1.0.0
manifest. OSV/PyPI matching and upstream advisories are complementary; a
clean database response is not proof of absence of vulnerabilities.

* urllib3 2.8.0 is the fixed release for [CVE-2026-97688](https://nvd.nist.gov/vuln/detail/CVE-2026-97688).
* protobuf 6.33.5 fixes the original [CVE-2026-0994](https://github.com/advisories/GHSA-7gcm-g887-7qv7).
  A further JSON depth-enforcement issue was [reported](https://github.com/protocolbuffers/protobuf/issues/26432)
  and [fixed upstream](https://github.com/protocolbuffers/protobuf/pull/27007).
  The fix is included in [v36.0](https://github.com/protocolbuffers/protobuf/releases/tag/v36.0).
  Pin Python protobuf 7.36.2, which provides a pure-Python wheel for Python 3.11.
  PyChromecast 14.1.1 declares protobuf>=4.25.1; real Cast compatibility must still be tested.
* Deno 2.9.9 is an available [2.9-series update](https://github.com/denoland/deno/releases/tag/v2.9.9).
  Pin 2.9.9 within the maintained 2.9 line, and check its ARM64 release archive
  against the pinned GitHub release digest as well as the published checksum.
  Verify the binary and JavaScript challenge solver on the phone.
* zeroconf 0.154.0 is newer than the fixes for [CVE-2026-47180](https://github.com/advisories/GHSA-9pgc-3ccv-5297) (0.149.5) and [CVE-2026-48045](https://github.com/advisories/GHSA-9663-mqmp-p9mm) (0.149.12).
* The vendor cache rejects a missing or mismatched Deno version or archive digest.

Full live database matching for the complete built payload, and native
ARM64/Secrets/Gecko/Cast smoke testing, remain release gates. Other dependency
pins are unchanged pending exact-version advisory matching.

Run `python3 -B tools/audit_vendor.py` on the build host after preparing
`vendor/runtime.zip`. Exit 0 means no matching OSV records, 1 means findings
requiring review, 2 means the check was incomplete. This queries Python packages
only, not Deno or system dependencies. It sends package names and versions only.
