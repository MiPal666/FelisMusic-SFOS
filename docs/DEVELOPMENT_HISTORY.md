Historical development notes; see the current [README](../README.md) for installation and supported use.

# FelisMusic development history (through 0.1.0-114)

Desktop behavior and its source/test locations are mapped in
[DESKTOP_REFERENCE.md](../DESKTOP_REFERENCE.md). Consult the current Desktop
implementation before adding the corresponding Sailfish feature; project
instructions in [AGENTS.md](../AGENTS.md) preserve this workflow.
Current feature coverage and remaining differences are listed in
[DESKTOP_PARITY.md](../DESKTOP_PARITY.md).

Current build **0.1.0-114** fills three missing Czech Search-page translations:
“Search YouTube Music”, “Search text” and “No results found.” No search logic or
list layout changes. Michal reports no functional issues during everyday RC1
use and withdrew the cover mute report as a misunderstanding. Long titles
remain unchanged pending any separate UI decision. Michal installed and checked build 114 on the phone; the Czech texts are approved.
He agreed to keep the current long-title layout.

Build **0.1.0-113** supplies the RC1 About page and concise native help
in English/Czech. About includes the app icon, RC1 label, exact build identity,
author/license, help and the author’s GitHub projects. Help covers sign-in,
menus, playback/queue, playlists/selection, search/uploads, mixes, sound/Cast and
useful bug reports. Both pages use safe cutout margins and keep the player
accessible. RC1 is a test label; the RPM retains its exact 0.1.0 build identity.
Diagnostic verbosity is unchanged. Michal approved the About/help pages on the phone and is starting everyday
RC1 usage testing. All 557 tests, QML checks and 571 Czech translations passed.

Build **0.1.0-112** opens Account after the initial saved-session check
when signed out. A verified saved account stays on Library. Successful Google
sign-in returns directly to the existing Library root after the native page
stack settles; Login clears/stops its WebView without a competing pop to Account.
Cancel and verification failures do not trigger the success route; existing
verification retry controls are retained. Search remains accessible without an
account. Michal confirmed build 112 works on the phone. All 557 automated tests and
QML syntax checks passed.

Build **0.1.0-111** clips the Outputs viewport to its safe cutout bounds,
matching the list pages and preventing the pull-down background from filling
the top inset. The Outputs pull-down contains Refresh and Go to…, with uniform
spacing; its redundant Outputs action is hidden only on that destination.
Michal confirmed the top edge and pull-down on the phone in build 111.
All 551 tests and QML syntax checks passed.

Build **0.1.0-110** adds named loaded-list counts throughout the native
UI: playlists, all catalogue/upload sections, search, collection details, queue,
save targets and audio outputs. Mixed search/queue totals distinguish songs,
videos, albums, artists, profiles, playlists, podcasts and episodes. Incomplete
loads show “Loaded …”; existing complete song/available-song/duration summaries
are reused. Static navigation/action choices are not downloaded lists. Counts
read model roles imperatively and retain only aggregate numbers. Michal checked the loaded-list counts throughout the app on the phone and
approved build 110. All 550 automated tests, QML syntax and translations passed.

Build **0.1.0-109** fixes uploaded artist pagination ending with a
continuation shelf without `contents`. Phone diagnostics confirmed 225 rows
before that failure. As in upstream/Desktop, this path accepts alternative
`items` or an empty terminal shelf; it never infers completion from the count.
Server errors, missing continuation blocks and malformed data still fail.
Other categories and strict reads remain unchanged. Michal confirmed on the phone:
225 artists loaded; the sixth empty page finishes normally without the warning.

Build **0.1.0-108** targets the clarified issue: the uploaded Artists
list, not one artist's tracks. Its header shows the loaded artist count after
completion/failure. Safe `FelisMusic Artist` records show each collection page,
parsed totals, deduplicated model totals and response-shape flags. Failures
remain visible; no speculative completion fallback is added. Tests cover a real
200+25 artist parser sequence and a third-page failure retaining the 225 total.
Phone diagnosis is pending; compare this list's count with Desktop's 225 artists.

Build **0.1.0-107** extends safe artist diagnostics to uploaded artist
reads. Request/session, private artist fetch, normalization, optional radio
metadata and sorting can now be distinguished in terminal output. Authentication
remains mandatory and optional metadata failures still preserve song playback.
This diagnoses the reported uploaded-artist failure; its cause is not yet known
or fixed. Use the existing `FelisMusic Artist` terminal filter.

Build **0.1.0-106** gives Mixes for you and open dynamic mixes uniform
pull-down spacing, including song-selection actions. Ordering, mix playback and
refilling are unchanged. Michal verified and approved build 106 on the phone.

Build **0.1.0-105** moves public artist actions to right-aligned ⋯
buttons in the Artists list; long press opens the same overlay. Row taps still
open artist content and the detail header action button is removed. Mix,
shuffle, subscription countdowns, information and sharing retain their existing
behavior. Request guards preserve library artist identity and reject stale
loads/playback notifications. Uploaded artist menus remain separate. Build 104
was accepted on the phone; Michal also verified 105 and approved the combined
104–105 commit.

Build **0.1.0-104** aligns Artists list/detail pull-downs with the
approved menu rule: Outputs, Refresh, then remaining actions. Visible entries
have uniform spacing, including selection mode and uploaded artist details.
Data sorting, artist sections and playback behavior are unchanged. Phone
validation is pending.

Build **0.1.0-103** puts Outputs first, Refresh second, then Sort
and Go to in the Albums list. Open album pull-downs now use uniform gaps,
including selection actions. Build 102's temporary refresh-before-output option
is removed. Michal confirmed the album action menus work in 102; 103 visual
validation was completed and approved by Michal for the combined 102–103 commit.

Build **0.1.0-102** orders the library Albums pull-down as Refresh,
Outputs, Sort and Go to, with equal spacing. Album rows now have right-aligned
⋯ actions directly in the list, including uploaded albums. The detail header
button is removed. A request-guarded reader loads existing album actions without
opening a detail page, retains source navigation and library-removal countdowns,
and reports loading/verification failures. Qt coverage checks stale responses,
action payloads, permissions and menu order; phone validation is pending.

Build **0.1.0-101** orders the library Songs pull-down as Outputs,
Refresh, Select all, Select songs, Sort, Shuffle and Go to, with uniform gaps
between visible entries. Collection action labels now name playlists, albums,
mixes or the actual song/video/episode content. Complete translated phrases
preserve Czech grammar. Action behavior remains unchanged; Qt tests cover menu
order, selection spacing, entity labels and compiled Czech translations.
Michal verified and approved build 101 on the phone.

Build **0.1.0-100** fixes artist reads failing on an untitled carousel:
ytmusicapi 1.12.3 requires every carousel's header while classifying sections.
A local client/parser copy excludes only carousels missing that header from
category parsing. Songs, titled sections and subscription/radio metadata remain
intact; other failures still propagate. No global monkey patch or extra request
is used. Tests reproduce the exact missing-key path with the bundled parser.
Michal confirmed build 100 works on the phone. Bruno Mars/G Sony expose
albums/singles without a song section in his observed YTM results. Desktop
has the same reported parser issue and will be handled separately.

Build **0.1.0-99** extends the artist diagnostic with the parser
caller and expected key path. The first phone record confirmed a KeyError
inside get_artist, before song pagination, but the missing key was still
unknown. No response values or exception messages are logged. Loading is
unchanged; the exact cause still needs the new phone record. Use BusyBox
`grep 'FelisMusic Artist'` without GNU's unsupported `--line-buffered` option.

Build **0.1.0-98** adds targeted `FelisMusic Artist` terminal records
for request/session entry, artist fetch, metadata and numbered song pages.
Failure records contain only error type and code location, without exception
messages, response bodies, URLs or credentials. Loading behavior and errors
remain unchanged. This diagnoses the reported Bruno Mars/G Sony failures;
the cause is still unconfirmed. Michal accepted the shared menu in build 97.

Build **0.1.0-97** reorders the shared track menu with Information
first, album/artist/mix next, playlist actions, adjacent play-next/add-to-end
actions, queue edits, source return and sharing. Native rows have uniform
height in every visibility state. Multiple artists expand inside the menu;
a single artist opens directly. Existing permissions, removal countdowns and
action arguments are preserved. Automated Qt coverage exercises order,
conditional rows, signals and artist selection; phone validation is pending.

Build **0.1.0-96** fixes playlist snapshots leaking live ListModel.get()
objects into display bindings. Qt 5.6 symbols identified ModelNodeMetaObject
initialization and a duration-role notification while bindings were being
destroyed. Playlist display data now consists of plain copies refreshed once
per load batch, verified removal or reorder; clear paths invalidate the cache.
Occurrence IDs remain intact. Validation: 507 tests and QML syntax checks.
Michal repeated the original phone reproduction and further playlist/menu
navigation without a crash and approved the fix in 96.
Build 95 did not resolve it; its menu-spacing theory was insufficient.

Build **0.1.0-95** replaces pull-down spacing bindings between live
MenuItem objects with a plain boolean/group layout. GDB on 94 captured the
pure-virtual failure during QML binding destruction inside native Silica;
the exact offending expression is not identified by that trace. Removing the
cross-item dependencies targets this lifetime hazard, but requires the same
phone reproduction before declaring the crash fixed. Validation: 505 tests,
including ancestor-hide and child-detach/destruction tests; QML syntax checked.
Playlist ⋯ buttons are now at the right edge, aligned with track menus.

Build **0.1.0-94** fixes header-component scope errors in sorting and
collection information. All pull-down sorting uses inline choices. Playlist
collection actions now open from ⋯ beside the covers in the playlist library,
without opening a playlist page or replacing the playing queue. Actions wait
for complete data and reject stale requests. Pending header positioning stops
on page deactivation; native row menus close before page removal.

Validation: 503 tests, QML syntax and 468 Czech translations. Michal reported a
repeatable native pure-virtual crash in 93 when returning to the Library hub
after Cast playback and a track menu. The scope bugs are established; the native
crash remains unproven on the host. Build 94 needs the exact phone reproduction
sequence; if it persists, a native backtrace is needed. Build 93 is not approved.

Build **0.1.0-93** adds visible ⋯ buttons to existing track/collection
context menus; holding a row still opens the same menu. Whole-collection actions
on detail pages move to a scrollable, cutout-safe panel beside the title, leaving
a shorter pull-down for page and selection actions. Playlist-library sorting now
opens inline, with Refresh before Sort. Original action guards and removal
countdowns remain. Validation: 499 tests, QML syntax and 467 Czech translations;
phone layout/gesture test pending. Michal approved 92 on the phone.

Build **0.1.0-92** marks enabled shuffle/repeat through icon and text
highlight color without a persistent rectangular background. Press feedback,
repeat-single icon and mode switching stay unchanged. QML syntax checked;
phone visual test pending. Michal approved build 91 on the phone.

Build **0.1.0-91** keeps list titles visible when progressive-loading
notices change the header height, while preserving the position of readers who
have scrolled down. Liked Music now orders its menu as output, refresh, select
all, select songs, sort, start mix, shuffle, navigation. Other menu layouts retain
their order. Validation: 495 tests and QML syntax checks; phone layout test pending.
Michal's 90 Cast test successfully continued with another playlist after idle;
console diagnostics remain enabled for intermittent failures.

Build **0.1.0-90** fixes the captured Cast failure after a direct-resolver
failure: authenticated yt-dlp returned a stream URL, but SFOS rejected it solely
because its host did not end in googlevideo.com. Like Desktop, the fallback now
uses the extractor-returned HTTPS media URL without assuming one CDN. URL shape,
nonempty host, port, no embedded credentials/control characters and receiver
load confirmation remain checked; signed URLs are preserved and not logged.

A cross-layer regression fails before the fix and passes afterwards. It also
covers starting a new playlist on an idle retained Cast connection, plus pause/
position transfer and privacy. Validation: 493 tests. Michal’s retained-receiver/new-playlist test of 90 passed. This explains the recorded unexpected_stream_host failure;
it does not establish that inactivity caused it or rule out other Cast errors.
Liked Music design changes follow in 91.

Build **0.1.0-89** shares the approved faint logo watermark across
native pages and simplifies the common pull-down: no version heading or Account
entry; version stays in About and Account on the Library hub. Sound output now
has the correct Czech translation in BrowseMenu. Menu gaps follow visible action
groups consistently, without empty or doubled separators.

Go to… opens a two-column overlay with all thirteen destinations, white icons,
current-section highlighting and existing availability rules. Opening/dismissing
it leaves the underlying page and stack intact. The scrollable panel is capped
at 80% of the cutout-safe viewport and closes on selection, outside tap or Close.
Quick sound and navigation overlays are mutually exclusive. Validation: 490 tests,
41 QML syntax checks and 466 translations; real Jolla layout/gesture review pending.
The unresolved Cast issue and its diagnostics remain recorded separately.

Build **0.1.0-88** distinguishes Cast stream-resolution ValueErrors by
fixed reason codes and the final source module/function/line. Stage markers
separate credential setup, direct resolution and yt-dlp extraction. No exception
messages, URLs, cookies or frame locals are logged. The reported error occurs
after connecting to the receiver but before loading media; its underlying cause
is still open. This build refines diagnostics rather than claiming a repair.
Capture another failure on the phone with:
`sailjail /usr/bin/harbour-felismusic 2>&1 | grep 'FelisMusic Cast'`.
Validation: 489 tests. Michal accepted the Library design in 87; it is unchanged.

Build **0.1.0-87** applies the agreed first Library hub design:
20% larger menu text, larger rows, twelve consistent white navigation icons and
a faint 7% opacity application-logo watermark. Existing destination order and
availability are preserved. The Library pull-down is About / Help / Account /
Sound output; Help currently contains a placeholder page.

Validation: 16 navigation tests, affected QML syntax, QtSvg rendering of all
12 icons and 462 finished translations. Phone review of text size, icon spacing
and watermark readability is pending. Other pages and sign-in page ordering are
left for separately approved design steps.

Build **0.1.0-86** opens Google sign-in directly instead of first
loading the full YouTube Music application. On returning to the exact YTM origin,
the web view is hidden/stopped and native account verification takes over.
Google forms and second-factor steps remain in the web view. The redirect alone
never counts as success: the existing own-profile import, live account/library
verification and atomic session save remain unchanged. Native retry and return
to Google are available if verification does not finish.

Automated checks: 485 tests, QML syntax and 459 finished translations. Michal
tested and accepted the new sign-in presentation on the Jolla. He deferred the
page order before/after sign-in for later UI changes. Detailed restart/session
persistence validation remains part of the final RC checks.

Build **0.1.0-85** completes Cast outputs, application/receiver volume
and mute, quick sound controls, and filtered Cast diagnostics (builds 82–85).
Michal confirmed all attempted output switches in 85 on the Jolla with no displayed
error. The earlier timeout could not be reproduced; its cause remains unconfirmed.
Build 85 added diagnostics rather than changing the playback algorithm.

Diagnostic records use the `FelisMusic Cast` prefix and exclude stream URLs,
tokens, device/track names, exception text and media payloads. If the timeout
returns, close the existing app and run on the phone:
`sailjail /usr/bin/harbour-felismusic 2>&1 | grep 'FelisMusic Cast'`.
Automated checks: 479 tests. Next is Michal’s controls/design review, resulting
UI adjustments and the final RC validation.

Build **0.1.0-84** fixes a Cast status update that depended on
Object.assign during handoffs. It now copies the retained transport state using
older JS primitives; a regression test fails before and passes after the change
with Object.assign unavailable. The Czech generic-operation error is also moved
to the correct Backend translation context and checked with QTranslator.
Michal accepted 83's sound controls; verification that 84 removes the observed
handoff message is still pending. No extra lock-screen volume UI or hardware-key
interception is added. Automated checks: 478 tests.

Build **0.1.0-83** adds quick sound controls to the compact player and
Queue transport: tap the speaker for volume/mute and a direct output-selection
link, or hold it to toggle mute immediately. The overlay is available on the
Library home page too. Outputs now has its own compact player with the usual
Queue shortcut; its Czech label is **Zvukový výstup**.

The cover retains two actions: Play/Pause plus mute/unmute on Cast, or the
existing Stop locally. Phone volume keys do not change Cast volume in Michal’s
82 test. That test generally worked; one Pracovna handoff failed then succeeded
without restarting anything, with no confirmed cause yet.

An initialized app now reports a Python-call exception as a failed operation,
not as proof that the whole application connection is dead. The generic notice
expires after 12 seconds without clearing a newer error. This is not a diagnosis
or proven fix of the original exception. Initialization errors retain the restart
instruction. Automated checks: 477 tests; device validation of 83 remains pending.

Build **0.1.0-82** adds **Outputs** in the Library pull-down and the
shared page menu. Opening Outputs starts opt-in discovery of Cast audio receivers
and speaker groups. Select a receiver or **This phone** to transfer the current
song, position and pause state. Discovery alone never launches a receiver.
Stop keeps the selected output; a new application launch starts on the phone.

Cast uses direct stream URLs, authenticated yt-dlp fallback and URL prefetch,
not downloaded files served by the phone. Queue navigation, repeat, source
continuation and MPRIS playback controls share the existing queue. Commands run
in the background with generation checks; stale loads, commands and end events
cannot revive stopped playback. A failed handoff keeps or restores the previous
output when confirmed safe. Unconfirmed target cleanup does not restart another
output automatically. Connection loss stops automatic progression and never
starts the phone speaker on its own. Returning to the phone prepares local audio
while Cast continues, then transfers playback after the native decoder is ready.

The Outputs slider/mute controls per-application gain locally and actual receiver
volume/mute on Cast. The phone system volume still affects local playback.
MPRIS Volume requests use the same routing. Hardware volume keys controlling Cast
have **not** been verified and depend on the system forwarding those requests;
they are not intercepted globally.

The build script adds pinned portable Cast dependencies to an older runtime bundle
automatically. No phone pip/venv is required. Isolated imports also verify the
bundled pure-Python zeroconf and protobuf, without host native extensions.
Automated checks are recorded in MIGRATION.md; **build 82 still needs an RPM
build and real Jolla/receiver/group tests**. Suggested phone checks:

1. Outputs discovery, individual receiver and group selection; refresh and cancel.
2. Transfer a playing and paused song at a known position, including group → member.
3. Next/previous, seek, Stop/restart, repeat one/all and mix continuation on Cast.
4. Receiver slider/mute, phone application slider/mute, MPRIS/headset controls;
   separately check what the physical phone volume keys control.
5. Return to the phone while playing/paused/stopped; a stopped/lost output must
   not unexpectedly start the phone speaker.
6. Stop during switching, missing receiver/Wi-Fi loss, explicit selection after
   recovery, and closing the application during a pending load.

Build **0.1.0-81** adds Go to source to queue track menus and track
Information. Each occurrence retains its own origin, including manually inserted
songs. Matching pages are reused; otherwise the collection, section, sorting or
search query/scope/filter is reopened. A located row is scrolled into view and
briefly highlighted without restarting playback or replacing the queue.

Playlist occurrence IDs prevent confusing identical songs after edits. Missing
or ambiguous occurrences show a message. A retained playlist/mix reuses its exact
reader; a reloaded dynamic mix warns that it may differ. Other sources use live
lists, not the Desktop's full historical snapshot graph. Profile lookup is
bounded to five automatic continuation requests; manual loading can continue.

Build 81 passes 443 tests, real Qt focus/pagination checks, syntax of all 34 QML
files and compilation of 428 finished translations. Michal confirmed build 81
working on the Jolla. Cast and volume follow in build 82.

Build **0.1.0-80** adds current-song artwork to the Lipstick cover,
retained during playback, pause and Stop. The bundled FelisMusic logo appears
before a song is selected, while artwork loads, when no cover URL is returned
and after an image error. A later valid cover replaces the fallback normally.
Title/artist remain readable above the existing Play/Pause and Stop actions.

The fallback reuses the existing application PNG, installed alongside the cover.
Build 80 passes 435 tests, including real Qt image loading/error recovery and
layout bindings at several sizes, plus QML syntax checks. Michal confirmed
build 80 working on the Jolla.

Build **0.1.0-79** adds collection summaries to album/playlist details
and Information: creator, valid year, loaded/total or available track counts,
known duration, collection artwork and description. Partial lists and dynamic
mixes do not claim a complete duration. Completed lists sum known playable
occurrence lengths, including duplicates; missing lengths use only supplied
collection metadata. Confirmed playlist removal updates counts and duration.
Artist/profile/podcast sections show their current item counts.

Metadata uses existing reads; Information does not fetch a collection just for
its summary. Build 79 passes 433 tests, 33 QML/Python syntax checks and 420
finished translations. Michal confirmed build 79 working on the Jolla. Cast and
volume are deferred until after the remaining cover work, as requested.

Build **0.1.0-78** preserves selected playlist occurrences while a
removal is pending and after a read error or ambiguous write outcome. Actions
remain locked during the request; an uncertain write cannot be retried until
Refresh. Successful removal clears selection through the model's row changes.
Explicit cancellation, refresh and account changes still invalidate selection.

Failure testing is automated as requested: read/status errors, timeouts both
before and after server-side application, stale results, cancellation and real
Qt 5 selection bindings. All 422 tests pass. RPM/device execution is separate
from these simulated failures; no manual network-failure test is required.

Build **0.1.0-77** fixes rating actions for uploaded songs, matching
Desktop's explicit upload_song support. Like, Dislike, Clear rating and unknown
rating lookups are independent of private-library/public-link restrictions.
This corrects the accidental exclusion in build 76. All 417 tests and changed
QML syntax checks pass. Michal confirmed builds 76 and 77 working on the Jolla;
they are ready for a combined commit.

Build **0.1.0-76** resolves unknown ratings in the background for the
playing song and Information pages, using the authenticated watch endpoint.
Independent reads cannot replace a newer rating write or cross an account reset.
Failures stay unknown and offer a retry in Information. Confirmed ratings update
all queue occurrences and the shared display cache without changing playback.

Liked Music refreshes after confirmed writes and a new navigation visit. Rating
reads do not trigger list refreshes; ordinary returns from saving preserve the
selection. Fresh liked pages reconcile external changes while rejecting pages
older than a local write. Uploaded-song rating support is corrected in 77; explicit episodes have no rating actions.

Build 76 passes 416 tests, including real Qt 5 rating bindings/ListModel updates,
all 32 QML/Python syntax checks and 411 finished translations. Michal confirmed
build 76 and the uploaded-song correction in 77 working on the Jolla.

Build **0.1.0-75** adds Copy link / Open link in browser to track and
collection menus, their Information pages and supported collection details.
Canonical public song/video, album, artist and regular playlist links follow
Desktop rules. Uploads, personal mixes and unsupported entity types have no
sharing actions. Copying works offline and never changes playlist visibility,
the playback queue or the account. A brief message confirms clipboard copying.

Build 75 passes 404 tests, all 32 QML syntax checks and Czech translation
compilation (408 finished). Michal confirmed build 75 working on the Jolla.

Build **0.1.0-74** preserves progressive source readers when songs are
inserted into the playback queue. Dynamic mixes retain the same cursor and
source occurrences; ordinary radio recommendations still deduplicate. Queue
moves/removals reject pending radio replies and allow a fresh refill. Closing
the source page retains its active reader until the queue releases it.

Queue occurrences now retain immutable source context and original row indices,
including mixed search results and manual inserts. Generated recommendations
have no exact source row. This is groundwork for a later Go to source action,
not the full Desktop snapshot graph or a new navigation control.

Build 74 passes 398 tests, all 32 QML syntax checks and a real Qt 5 ListModel
origin/occurrence-field check. Michal confirmed build 74 working on the Jolla.

Build **0.1.0-73** orders Uploads sections as Albums / Artists / Songs
and opens Albums by default. Michal confirmed both build 72 and this navigation
adjustment working on the Jolla. The adjustment passes 14 navigation tests and
QML syntax checks; the Profiles/Podcasts block passes 391 automated tests.

Build **0.1.0-72** enables Library Profiles and Podcasts in the home hub
and Go to menu, with progressive lists, native cutout-safe sorting, Open and
Information menus. Profiles use the server-issued Library Profiles filter,
not the artist or podcast-channel API. Their Videos/Playlists tabs retain loaded
rows, cursors and retry state across switches and nested navigation. Refresh or
page destruction releases parked readers. Video selection and saving the loaded
video section to a playlist are supported.

Podcasts retain the server-provided Saved Episodes (SE), New Episodes (RDPN) and
ordinary podcast collections, each using its own detail endpoint. Personal
collections require authentication. Existing playback, queue, selection and Info
actions apply according to the actual row type. This follows the Desktop GUI's
read/navigation scope; public-link sharing remains a separate block.

Build 72 passes 391 automated tests, QML/Python syntax and Czech translation
compilation. Michal confirmed build 72 working on the Jolla.

Build **0.1.0-71** adds the Uploads library section to the home hub and
Go to menu. Its native cutout-safe pickers switch Songs/Albums/Artists and server
sorting. Private lists load progressively; loaded songs can already play while
complete-list actions wait for the remaining pages. Uploaded rows retain private
album/artist navigation, information/rating, selection, queue and playlist actions,
and local shuffle. Artist cards pass their issued mix IDs into the detail.

Uploaded artist mixes use a finite private WatchPages order, preserving duplicates
and manual queue insertions through continuation. They do not request catalog
radio recommendations. Existing playback stays intact until the first usable
page arrives; subsequent pages append without restarting playback. Stop while
a started queue is loading prevents automatic resume. Build 71 passes 378 tests,
QML/Python syntax and Czech translation checks. Michal accepted build 71 as
working on the Jolla, including Uploads search. Device coverage is limited by
the data and optional actions YTM exposes for uploaded music.

Build **0.1.0-70** adds artist radio, Liked Music radio and direct
shuffle actions for artists, Liked Music and library Songs. Artist radio uses
the issued radio ID unchanged; Liked radio uses authenticated RDAMPLLL. Shuffle
preserves duplicate occurrences and uses complete finite song lists. Artist
shuffle uses public artist songs even when started from Albums/Singles or the
library section; on SFOS those songs are fetched lazily if another section is
shown. Other source lists are shuffled locally without new API calls.

Pending generated playback leaves existing audio/queue/repeat intact. On success,
shuffle starts with repeat off; radio starts with shuffle/repeat off and retains
automatic refill. Leaving the source page or changing playback cancels the
pending result. New menu actions have conditional spacing. Build 70 passes 361
automated tests and syntax/translation checks. Michal installed build 70 on the
Jolla and confirmed the functions he tried working; this is not a claim of
exhaustive device coverage.

Build **0.1.0-69** replaces the artist/profile section choice page with
the same native expanding menu used by Search. Content safe insets respect the
JP2026 cutout in every orientation. Other sort/choice pages remain unchanged.
Michal confirmed the entire build 69 working on the Jolla, including the Search block from 68.

Build **0.1.0-68** completes typed Search in one batch. Catalog supports
All, Songs, Videos, Albums, Artists, Playlists, Profiles, Podcasts and Episodes.
Library supports All/Songs/Albums/Artists; Uploads searches all private types.
Private scopes require sign-in. Both native option menus expand below their
controls within the cutout-safe viewport.

Mixed results route to typed details, including profile videos/playlists,
podcast episodes and private upload albums/artists. Audio rows retain their type
in the queue and expose supported track actions; collections offer Open and
Information. Selection skips collection rows and preserves repeated songs.
Tapping audio starts the playable search results from that occurrence.
Profiles load additional pages manually, retaining their cursor and rows on retry.
The standalone Library sections for Profiles/Podcasts are added in build 72
and Uploads in build 71. Public-link sharing remains pending. These are not implicitly completed by Search.

Build 69 passes 344 automated tests, QML syntax checks and Czech translation
compilation. Michal built the RPM and confirmed the entire build working on the
Jolla. The local SDK build attempt here could not access its Docker engine.

Build **0.1.0-66** restores an in-page native search-type menu,
using Silica ValueButton/ContextMenu expanding below the control. Search
viewport insets reserve the display cutout area by orientation. The query
is retained. Targeted Qt geometry tests cover expanded/closed host sizes
and safe viewport bounds; actual JP2026 rendering still needs verification.

Build **0.1.0-65** replaces the search-type popup with a button
opening a separate scrollable choice page. Michal confirmed search functionality
in 64, but the first popup item was obscured by the JP2026 cutout. The fix
preserves the query and keeps Playlists disabled when signed out. Device layout
validation is pending.

Build **0.1.0-64** adds catalog search for Albums and
Artists alongside Songs and Playlists. Collection results open their existing
native detail pages; song selection remains limited to song results. Stale
responses cannot replace a newer search, and account changes clear all result
models. Build 64 awaits phone testing. Videos, other entity types and library/
Uploads scopes remain in the original plan.

Build **0.1.0-63** adds local artist-section sorting,
including newest/oldest for albums and singles, with unknown years last.
Sort choices persist per section and sorting waits for complete loading.
The original Desktop feature plan remains in scope; RC does not implicitly
defer the outstanding search, mixes, Uploads, Profiles, Podcasts or outputs.

Build **0.1.0-62** adds native Amber.Mpris metadata and playback
controls (Play/Pause, Stop, Next/Previous and seek). Build 61 passed Michal's
phone test. Lock-screen UI, Sailjail transport and Bluetooth headset buttons
from 62 were confirmed working by Michal alongside artist sorting in build 63. The bridge does not expose volume,
shuffle/repeat changes or application activation/quit. Cover improvements
remain a separate step. Older build notes below describe historical states.

Native Silica port of FelisMusic Desktop. The earlier 0.1.0-2 prototype passed
phone tests for search, audible local playback, pause/resume, seek, cover actions,
locked-screen playback, cancellation and cleanup on exit. Google sign-in in an
independent sandboxed Sailfish WebView also passed, including persistent cookies
and account/library verification by the native Python API.

Development build **0.1.0-4** combines those pieces. It requests
`Internet;Audio;WebView` in Sailjail, uses its own sign-in WebView, and bundles
Python dependencies and Linux ARM64 Deno inside the RPM. The SDK build and combined phone test passed: after tapping Check sign-in, the
verified account returned automatically to the native UI, remained signed in
after a complete app restart, and search, audible playback, pause and Stop worked
in Sailjail. Logout/profile reset also passed: after logout and restart the native UI was
signed out and Google required fresh authentication. Automatic periodic sign-in
detection, phone restart, and forced yt-dlp/Deno fallback still need validation.

Build **0.1.0-5** adjusts the login WebView to the display density,
starts at 150% and offers 100/125/150% sizes. It keeps the existing user agent
and explicitly uses mobile mode. Michal confirmed that 150% is comfortable to read, fresh sign-in completed
successfully, and audible playback works after sign-in.

Build **0.1.0-6** adds **Library** to the pull-down menu
for signed-in accounts, with the full playlist list and native playlist contents.
A compact bar on both pages provides pause/resume and Stop. Unavailable rows remain visible and disabled. Refresh,
empty playlists and separate load errors are supported. Michal confirmed the SDK build, playlist list, sampled track order,
audible playback, pause, Stop, seek and opening different playlists on the phone.

Build **0.1.0-7** adds a playback queue. Tapping a playlist song takes a
snapshot of the playlist and starts at that row, continuing in order after each
track. Next/Previous skip unavailable rows; after three seconds Previous restarts
the current track, otherwise it selects the preceding track. With repeat off, the queue does not
wrap at the end. A search result creates a single-song queue.

Selecting a playlist/search song opens the queue automatically in build 9.
Tap the title in the compact bar (or **Queue** in the home/search menu) to reopen it. The current row is highlighted by position, including duplicate songs.
Transport buttons and seek stay visible at the bottom. Stop retains the queue
and selected song; **Clear queue** stops playback and removes the queue. Browsing
or refreshing other playlists leaves it intact. A playback error stops rather
than automatically advancing through the list. Cover pause and Stop are retained.
The SDK build and phone test passed: opening the queue, Next/Previous, automatic
continuation after a track ends, and Stop were confirmed by Michal. No gapless
playback or prefetch is promised. Queue persistence and editing are pending.

Build **0.1.0-8** adds **Shuffle** and three repeat modes (off → queue →
song → off) on the search player and queue page. Shuffle keeps the current song
and creates one fixed permutation of all playable positions; duplicates remain
distinct. The queue shows that planned order, with unavailable rows at the end.
Previous retraces it. Disabling shuffle restores playlist order without stopping
the song. Repeat queue cycles through the existing order; it does not reshuffle
each cycle. Repeat song was intended to replay the downloaded local file; manual Next ignores repeat-song mode and selects the next row if any.
Modes remain selected when starting/clearing queues in this app session and reset
to off on app restart. Stop and errors still suppress automatic playback. This
build passed SDK compilation and phone checks for shuffle, repeat queue,
repeat off and Stop. Repeat song failed on the phone: the queue stayed on the
right song but playback did not restart.

Build **0.1.0-9** makes the library the home page, with a visible **Playlists**
section. **Search** opens a separate results page from the pull-down menu on the
home, playlists, playlist and queue pages. A compact playback bar remains on
browsing pages. Selecting a song in a playlist or search automatically opens the
queue; the back gesture returns to the source page. Queue rows now show artwork
with a music-icon fallback, keeping the current position highlighted.

Repeat of a completed song now clears and reopens the same retained local URI
on the next event-loop turn instead of seeking inside EndOfMedia. No resolver or
download runs for this replay. Stop, errors and track changes cancel pending
replays. Offline tests cover reopening and cancellation; actual repeat playback
and navigation passed Michal's SDK build and all five requested phone checks,
including repeat-song and Stop; the navigation feels more intuitive.

Login behavior is unchanged. The desktop launch command opens
`https://music.youtube.com/library` in an isolated external browser profile;
SFOS currently opens `https://music.youtube.com/` in its own WebView. Neither
implementation defines a custom Google sign-in form. Revisiting that entry
point is deferred.

Build **0.1.0-10** moves the account name into the top header with Library as
its subtitle, removing the separate account row and redundant section heading.
The pull-down menu shows a noninteractive **FelisMusic 0.1.0-10** label.
The displayed version comes from RPM version-release via qmake and Qt's
applicationVersion; builds outside RPM default to `development` unless supplied
with `FELISMUSIC_VERSION`. QML syntax and host version-macro compilation passed;
SDK compilation and phone layout confirmation for build 10 are pending.

Build **0.1.0-11** follows the clarified header layout: a small account name
on the left and the standard **Library** title on the right, on one line.
Long account names fade within the available space without overlapping the title.
The pull-down still shows the full RPM build version. Michal confirmed the
remaining build-10 changes and subsequently confirmed installed build 11 and
its corrected header as working. No build log was provided for build 11.

Build **0.1.0-12** adds **Play next** and **Add to end of queue** to a
press-and-hold menu on search and playlist songs. A short tap retains the existing
play/replace behavior. Enqueuing keeps the browsing page open, does not interrupt
playing/paused/preparing audio and does not resume playback after Stop. With an
empty queue it selects the added song, waiting for Play. Existing shuffle order
is retained; Play next inserts directly after the current position and append
adds at the end of the play order. Duplicate tracks remain distinct. Repeated
Play next choices put the latest selection immediately after the current song.
Editing changes the queue title to **Queue** because it is now a custom list.
All 87 offline tests, QML syntax and Czech translation coverage checks passed;
SDK build and all five requested phone checks for the new context menus/actions
passed, as confirmed by Michal.

Build **0.1.0-13** adds **Queue** to the pull-down menus of the playlist list
and playlist detail, matching home and search. It is enabled for a nonempty
queue, including after Stop. QML syntax checks passed; SDK build and phone validation of
this small navigation change passed, as confirmed by Michal.

Build **0.1.0-14** adds a shared song context menu to search, playlist and
queue rows, including **Information** and **Start mix**. Information opens a
native page with artwork and available title, artists, album, duration and
rating metadata. Queue entries include a snapshot of their displayed position
and queue title. Missing metadata is labelled unknown/not checked; rating is
read-only at this stage.

Mix uses the desktop radio request (`get_watch_playlist`, seed video ID,
`limit=100`, `radio=True`), keeps the selected seed first and filters unavailable
and duplicate recommendations. Existing playback continues while loading;
failure keeps the queue. When the seed is already loaded, its playback/pause
state and position are retained. Otherwise the seed starts after success.
A successful mix disables shuffle and repeat. Stop, manual queue/track/mode
changes, leaving the queue while loading, logout and newer requests invalidate
pending mix results.

This build loads **one radio block**; automatic radio refill is still pending.
At the end it stops unless repeat is enabled. This is not yet the desktop's
continuously replenished radio. All 98 offline tests, QML syntax and Czech
translation coverage checks passed. SDK compilation, actual YTM mix responses,
shared context menus and the information page still need phone validation.

Build **0.1.0-15** fixes missing mix artwork reported during the build-14
phone test (the other tested functions passed). The bundled watch/radio parser
returns `thumbnail`, whereas search/library commonly use `thumbnails`. Track
normalization now accepts both keys and URL/list/dictionary forms, matching the
desktop handling. The existing queue and information page receive the artwork
without additional API requests. All 100 tests passed, including radio artwork
through normalization, queue rows and information snapshots. The SDK build
passed and Michal confirmed mix artwork in both the queue and Information
on the phone.

Build **0.1.0-16** adds continuous radio refill. With at most five playable
positions remaining, one background request uses the last planned song as the
next seed. New, unique playable recommendations are appended without resetting
playback, pause, shuffle history or the visible queue's existing rows. Artwork
and other metadata are retained. If the last song finishes before refill returns,
the player waits and starts the first new track on success. Repeat-song/queue
still take precedence over waiting.

Failures or blocks with no new IDs preserve the queue and retry after 30 seconds.
The queue displays loading/waiting/retry messages. Stop cancels pending refill
and automatic waiting; the pause control while waiting also cancels it. A stale
reply cannot restart playback. Manual Play re-arms radio after Stop. Normal
track transitions leave refill running; manual queue edits, new mixes and mode
changes invalidate its previous result. Browsing away does not stop continuous
radio. A new normal playback queue or Clear queue leaves radio mode.

All 112 tests, QML syntax and Czech translation checks passed. SDK compilation
and actual radio-refill behavior on the phone remain to be verified.

Build **0.1.0-17** prefetches the next playable song's complete audio file
while the current song is loaded, including while paused. It follows the actual
shuffle/repeat queue order and updates its target after queue edits and radio
refill. Only one next-track slot is retained. Repeat-song and a single-track
repeat queue reuse the current local file without speculative downloading.

Foreground and prefetch use identical direct-first preparation with the existing
yt-dlp/Deno fallback and scoped credentials. Play takes ownership of a completed
prefetch or waits for its already-running download instead of downloading it
twice. A failed prefetch stays silent and foreground playback can retry normally.
Changing targets cancels/deletes the old speculative file; Stop, logout, account
import and shutdown cancel pending work. Late cancelled results are deleted and
cannot start playback. Normal track changes preserve the radio metadata refill.

All 128 tests and QML syntax checks passed. Michal reported build-16 refill as
working; SDK compilation and faster transitions for build 17 need phone checks.
This prefetches one complete next song; initial playback/arbitrary jumps may
still wait for download. It does not promise gapless playback or streaming.

Build **0.1.0-18** adds **Albums** and **Artists** to the library, with full
personal lists and native content pages. Albums preserve track order and inherit
missing artwork/album/artist context. Artist sections show Songs, Albums and
Singles; library artist IDs additionally default to **In your library** using
the exact MPLA shelf. Public song/album pointers load full lists, not just preview
rows. Browse pages own their models so nested navigation preserves earlier pages.
Pending reads cancel on departure; a late older result cannot replace a new page.

Song menus now include **Open album** and **Open artist**, or **Choose artist…**
for multiple valid artist IDs. Links are retained through search, playlists,
radio and queue snapshots. Invalid/missing IDs do not produce menu actions.
The same song actions (queue insertion, Information, Mix) work on new song lists.
Browsing keeps current playback intact. Whole-album/artist mix/shuffle, library
editing, subscriptions and uploads remain future actions.

All 147 tests, QML syntax and Czech translation checks passed. SDK build and
phone verification of these pages remain pending. Michal tested installed build
17 but could not confirm a consistent prefetch improvement (gaps vary); this will
be observed during normal use and is not marked as a verified speedup.

Build **0.1.0-19** outlines/tints the artist section selector and adds a down
arrow, plus spacing between Open album and Open artist. New playback queues
reset shuffle and repeat to off. Enqueuing into an existing queue preserves its
modes; an empty queue starts with modes off. Skipping within a queue is unchanged.

The displayed version now comes from a generated qmake header included by C++,
so incremental builds must recompile it when RPM version-release changes. The
previous Makefile had version 18 but the retained binary still contained version
10. A real host incremental qmake/make regression checks consecutive versions
without touching the C++ source. All 151 tests and QML syntax checks passed;
SDK build and phone confirmation of these adjustments are pending.

Successful RPM build logs no longer need to be sent; report build failures and
phone-test results. The album section in build 18 was confirmed working, with
these usability and mode/version issues identified during testing.

Build **0.1.0-20** replaces the inline artist section menu with a native
button and a dedicated section picker page. The standard PageHeader reserves
space for the display cutout, so section choices appear below it. The current
section is highlighted; selection returns to the artist and Back leaves the
section unchanged. Michal confirmed the other build-19 changes, but reported
that its inline selector could open upward under the JP2026 cutout. QML syntax,
translation coverage and installation-list checks passed; SDK/phone verification
of the new picker remains pending.

Build **0.1.0-21** adds a shared browse pull-down with **Go to…**, **Search**
and **Queue**, followed by each page's own actions. The new navigation page lists
the currently implemented main destinations: Search, Library and Queue. Future
Liked Music, History and personalized Mixes will be added with working content.
Library remains the start page; sign-in and short section selection stay separate.

Main navigation and the compact player's Queue link reuse an existing matching
page instead of stacking copies, keeping that page's state and removing pages
above it. A newly opened destination replaces the navigation picker, so Back
returns to the source instead of the picker. Starting playback from a list still
opens its queue as before, preserving Back to that selected source. No changes
to playback, prefetch or radio refill are included. All 157 tests, QML syntax
and Czech translation coverage passed; SDK/phone navigation tests are pending.

Build **0.1.0-22** adjusts the shared menu order. From the top: version,
Account, any page-specific actions, Search, Go to… . Go to is therefore always
closest to the content. The redundant direct Queue menu item is removed;
Queue remains in Go to and the compact player. Explicit refresh/clear options
keep page actions above Search/Go to on every browse page.

Account opens a reusable native page with account status/name and the existing
Sign in or Sign out and close flow, according to sign-in state. Opening Account
does not change authentication or playback. WebView success returns to Account.
All 158 tests, QML syntax and translation coverage passed; SDK/phone checks for
menu ordering and account flows are pending.

Build **0.1.0-23** adds **Songs** to Library and **Liked Music** to Go to… .
Saved library songs and the liked playlist are separate authenticated sources,
loaded with `limit=None`. Their native lists retain order, duplicates, artwork,
metadata/navigation IDs and unavailable rows. Missing rating on a liked-playlist
row defaults to LIKE based on membership; no rating writes are performed.

A tap starts a queue at the selected song. Hold offers the shared track actions,
including queue insertion, Information, album/artist navigation and Mix. Refresh,
empty states and safe errors are supported. Browsing leaves current playback
intact. Liked Music has a reusable navigation destination preserving its page
state; it is blocked without an available signed-in account.

This build includes the previously requested removal of duplicate direct Search
from the pull-down: Search is now only in Go to… . All 166 tests, QML syntax
and Czech translation coverage passed. Michal confirmed build 23 works on the
phone. History and personalized Mixes for you remain planned.

Build **0.1.0-24** ports Desktop's incremental list reads. Playlists, Liked
Music, saved songs, artist song shelves (library and public catalogue), and
library playlist/album/artist overviews publish their first server page
immediately. Subsequent pages append in the background, with a loaded-item count
and a visible loading message. Already loaded songs are playable and retain
artwork, navigation IDs, duplicates and unavailable occurrences.

Starting playback from a partial song list binds its remaining pages to that
queue. The reader survives navigation and another browse request. New batches
append without restarting audio, changing position or rebuilding existing queue
rows. At the end of the prefix playback waits for the next playable occurrence;
repeat-all waits for completion before wrapping. Stop prevents late auto-resume;
a new queue, mix or manual queue insertion detaches the old source. A failed
continuation keeps the prefix and explicitly reports an incomplete list; Refresh
restarts the read. Album detail is a single API response; artist album/single
release shelves still use the existing complete read.

190 offline tests, QML syntax and Czech translation coverage passed. Michal
confirmed incremental loading in build 24 works on the phone. This is a
functional acceptance, not a claim that every edge case below was device-tested.

Build **0.1.0-25** adds **History** and **Mixes for you** to Go to… . Both
require the personal session and reuse their own navigation pages. History keeps
API order, repeated listening occurrences, unavailable rows and metadata, with
the existing track actions and playback from the selected row. Refresh rereads
the source; empty lists and safe errors have separate states.

Personalized mixes use Desktop's `get_home(limit=20)` and RDTMAK ID family,
independent of translated headings or titles. Opening a mix uses Desktop's
WatchPages continuation adapter with `shuffle=False`, retaining the generated
order. All RD playlist IDs (including VL-prefixed IDs) take this path, while
finite playlists retain their existing browse pagination.

A dynamic mix reads one playable preview, then waits. Playback requests another
page when at most five playable songs remain; the mix page also offers Load more
songs. Loaded counts grow without restarting audio, and reaching the prefix end
waits for the next batch. Stop prevents late auto-resume and further automatic
requests. Bound readers survive browsing another playlist; cancelled/replaced
unbound readers and orphaned old bound readers are cleaned up. A failed
continuation keeps the prefix and asks for Refresh; unlike Desktop, dynamic
continuation failures do not yet retry automatically after 30 seconds.

212 offline tests, QML syntax and Czech translation coverage passed. SDK and
phone verification for 25 are pending. Final navigation reorganization remains
postponed until the functional scope has been tried in normal use.

Build **0.1.0-26** removes the normal Load more songs button from mix detail;
no manual loading action is added to the pull-down. Continuation during playback
remains automatic. Only after a recoverable continuation failure does Queue show
Retry loading more songs. The existing authenticated reader and exact cursor
are retained, so retry appends to the same queue instead of recreating the mix.
Request failures may retry; malformed responses/repeated cursors still require
Refresh. Automatic attempts pause after a generated-stream request failure until
an explicit retry. The same Queue action can trigger the existing song-radio
refill immediately after a refill problem; its existing 30-second retry remains.
Retry after Stop never restarts playback. History is unchanged.

Michal confirmed build 25 works on the phone. Build 26 passed 219 offline tests,
QML syntax and Czech translation coverage; SDK/phone verification for 26 remains
pending. Next planned functional block is collection actions, after this fix is
verified.

Build **0.1.0-27** adds Shuffle, Mix, Play next and Add to end of queue to the
pull-down on album and finite playlist details. Actions become available when
the complete collection has loaded. Shuffle keeps duplicate occurrences and
uses local order. Mix uses the collection's YouTube Music playlist ID. Enqueue
inserts playable tracks as one ordered block and keeps the current audio and
playback modes. On an empty queue, enqueue selects the first track for playback
on demand.

223 offline tests passed. On the phone, try all four actions from an album and
a playlist. Check that an album without a playlist ID still supports shuffle and
enqueue, and that incomplete playlists cannot be used as whole collections.

Build **0.1.0-28** adds Like, Dislike and Clear rating to song Information for
signed-in users. The display updates after a successful YouTube Music response.
Liked Music reloads on return to the page after a confirmed change.

226 offline tests passed. On the phone, open song Information, try all three
ratings and check membership in Liked Music. Try a failed write and confirm
that the previous rating stays visible.

Build **0.1.0-29** shows a small heart next to liked songs in track lists and
the queue. The marker updates when YouTube Music confirms a rating change.

Build **0.1.0-30** adds Add to library and Remove from library to song
Information. The app checks the song’s library state before and after a write.
Library → Songs reloads on return after a write or when its result is uncertain.

Build **0.1.0-31** adds Add album to library and Remove album from library to
the album detail pull-down menu when the signed-in album provides a verified
library control. Library → Albums reloads from YouTube Music on return.

Build **0.1.0-32** adds playlist search and lets signed-in users add or remove
foreign playlists using the playlist detail pull-down menu. Library → Playlists
reloads after a change. The action is available only when YouTube Music
provides a matching library control for that playlist.

Build **0.1.0-33** adds Subscribe and Unsubscribe to the artist detail
pull-down menu for signed-in users. The app verifies the subscription for
the artist's channel and reloads Library → Artists.

Build **0.1.0-34** adds Move up and Move down to the queue track menu.
Moves preserve the current playback position and update the next track.
When shuffle is on, moves apply to the shuffled sequence.

Build **0.1.0-35** adds Remove from queue to the queue track menu. A playing
or paused track is removed at the end of playback, when another track starts,
or when playback stops.

Build **0.1.0-36** adds New playlist to the Library → Playlists pull-down
menu. Choose a name and visibility to create an empty playlist.

Build **0.1.0-37** adds a track menu action to save one song to an existing
owned playlist, with an option to allow a duplicate occurrence.

Build **0.1.0-38** adds New playlist to the track's playlist picker to create
a playlist with the selected song in a single request.

Build **0.1.0-39** opens the new playlist directly after creating it from a song.

Build **0.1.0-40** adds Edit playlist to the owned playlist's pull-down
menu to change its name, description, and visibility.

Build **0.1.0-41** can remove one occurrence from an owned playlist.
The active playback queue remains a separate copy.

Build **0.1.0-49** groups all selected-song actions in the pull-down menu.
The selection bar shows the count and Cancel selection.

Build **0.1.0-50** adds song selection to fully loaded albums. Selected
occurrences can be queued or saved to a playlist in album order using
the same pull-down actions.

Build **0.1.0-51** extends selection to fully loaded artist song lists,
including the artist's library songs. Switching sections clears the selection.

Build **0.1.0-52** adds selection and the same queue/playlist actions to
library Songs, Liked Music and History after loading completes.

Build **0.1.0-53** extends selection to song search results. New searches
and search-type changes clear the selection.

Build **0.1.0-54** fixes search selection menu visibility by keeping the
search-type state on the page, accessible outside the list header.

Build **0.1.0-61** adds local sorting to Liked Music: YTM default, A–Z
and Z–A. Sorting requires a complete list and then works without fetching
again. Stable occurrence indices preserve duplicates and the original YTM
order; selection clears while the playback queue stays unchanged. Refresh
applies the chosen sort after the last page. Build 60 passed phone validation;
build 61 also passed Michal’s phone test.

Build **0.1.0-60** adds playlist-list sorting: YTM default, A–Z and Z–A.
Alphabetical order uses local Unicode case folding and retains progressive
loading, sorting the loaded prefix after each batch. Equal names retain YTM
order (Desktop also uses subtitles). Newly created cards stay visible until
confirmed by the server. Playlist contents and playback order are unchanged.
Phone validation is pending.

Build **0.1.0-59** adds server-side sorting for library Songs, Albums and
Artists: Recently added, A–Z and Z–A, matching Desktop library choices.
The pull-down opens a sort chooser; the header shows the active order.
Changing order clears selection and reloads pages without reordering playback.
Sorting waits until loading finishes. Playlists, liked music and artist details
remain separate follow-up work. Michal confirmed builds 58 and 59 working on the phone.

Build **0.1.0-58** turns Library into a compact, scrollable hub for all
sections. Profiles, Podcasts and Uploads are disabled placeholders. The Go to
page shares the same order and includes Library. New direct section transitions
replace intermediate pages above Library, while existing destinations are reused.
The home pull-down contains Account and About, with the full version in About.
Build 57 passed Michal's phone test; build 58 awaits phone layout/navigation checks.

Build **0.1.0-57** exposes **Select all** directly above Go to in every
supported list menu, entering selection mode automatically. Destructive UI
actions now use a cancellable five-second remorse countdown, including queue
removal/clear, playlist deletion, library removal, unsubscribe, rating reset and
sign-out. Leaving the page cancels the countdown; queue changes invalidate a
pending removal. Phone validation is pending.

Build **0.1.0-56** adds **Select all** to the pull-down menu in selection mode
on every supported song list. It preserves duplicate occurrences and displayed
order, skips unavailable rows, and selects only the loaded prefix of dynamic
mixes. Finite collections still require complete loading. Phone validation is pending.

Build **0.1.0-55** adds selection to loaded dynamic mix previews and the
playback queue, including shuffled queues. Structural model changes clear
the selection. Automatic queue scrolling pauses while selecting.

Build **0.1.0-42** can move a track occurrence one position up or down in an
owned playlist. The active playback queue keeps its own order.

Build **0.1.0-43** adds Delete playlist to an owned playlist's pull-down menu
with a separate confirmation page.

Build **0.1.0-44** saves a loaded album or finite playlist to an existing
or new owned playlist from the collection's pull-down menu.

Build **0.1.0-45** adds **Select songs** to a loaded finite playlist. Taps
toggle individual rows. The selection bar saves them in playlist order
to an existing or new owned playlist.

Build **0.1.0-46** adds two pull-down actions for selected songs. They insert
the selection after the current track or at the end of the queue in playlist
order, without starting or interrupting playback.

Build **0.1.0-48** removes multiple selected occurrences from an owned
playlist with a cancellable countdown and a single verified-status write.
The active playback queue remains a separate copy.

## Build

Close FelisMusic completely before upgrading. Run in the development host terminal:

```bash
bash /home/michal/src/FelisMusic-SFOS/tools/build-rpm.sh
```

On the first build, `tools/prepare_vendor.py` downloads pinned pure Python wheels
from PyPI and Deno 2.9.0 from its official release, checking published SHA-256
values. It creates `vendor/runtime.zip` atomically, without pip, a phone venv or
phone writes. Subsequent builds reuse it. Run `python3 -B tools/prepare_vendor.py`
explicitly to refresh that payload. Version and download hashes are included in
`runtime-info.json` inside the RPM. This is a development payload, not yet a
reviewed release dependency lock.

The SDK installs each payload file separately into
`/usr/share/harbour-felismusic/vendor`, preserving wheel metadata/licenses.
Optional native yt-dlp extras are omitted; the fallback uses requests and EJS
with bundled Deno. Direct playback remains the first choice. Deno execution and
fallback inside Sailjail must be checked on the phone.

SDK default target: `SailfishOS-5.1.0.11-aarch64.default`. Override with
`FELISMUSIC_SDK_TARGET` or `FELISMUSIC_SFDK`. Output:
`RPMS/harbour-felismusic-0.1.0-67.aarch64.rpm`.

## Device check

The separate `harbour-felismusic-webview-test` RPM must be uninstalled first;
it intentionally used the same application identity. Its cached WebView session
may be reused during development. No session or runtime is silently migrated
from the earlier `harbour-felismusic` namespace.

Launch from Lipstick, or explicitly in the sandbox from the phone SSH terminal:

```bash
sailjail /usr/bin/harbour-felismusic
```

1. Confirm the player starts without any development venv.
2. Pull down **Sign in**, then sign in normally with Google. The application
   checks its own WebView cookies and verifies the account with Google before
   saving anything and returning to the native page. URL changes alone do not
   count as authentication. Checks run every five seconds, at most 12 times per
   page; **Check sign-in** retries manually if needed.
3. Search and play a song; check pause, seek, Stop and cover controls.
4. Close and reopen the app: the saved app session is checked without reading
   cookies from any browser.
5. Back out while sign-in is being checked: no late result should reopen or
   update the closed login page.
6. **Sign out and close** removes the saved app session and exits. On next start,
   before Gecko starts, only the app's own WebView profile is removed. A new
   sign-in must require Google authentication. No system browser is touched.

Do not send passwords, cookies or full sign-in URLs in logs.

| Content | User directory |
| --- | --- |
| Settings and private app session | `~/.config/cz.feliscatus/felismusic` |
| Persistent app data | `~/.local/share/cz.feliscatus/felismusic` |
| Audio cache and own WebView profile | `~/.cache/cz.feliscatus/felismusic` |

Session directory mode is 0700 and session file mode 0600. XDG roots are
respected. The application does not install or download dependencies at startup.

## Automatic mix continuation device check for 0.1.0-26

1. Open a personalized mix. There must be no Load more songs button in its
   content or pull-down. Start near the end of the preview and confirm Queue
   still loads the next batch automatically.
2. Interrupt connectivity before the next generated-stream continuation.
   Loaded rows stay; once the failed request returns, Queue offers Retry loading
   more songs. Restore connectivity and retry: continue the same queue without
   replacing its existing rows or restarting current audio.
3. Stop while waiting, then retry after recovery. New rows may append but audio
   must remain stopped. A different selected queue must ignore late old replies.
4. Try a refill failure in a mix created from one song too. Queue's retry action
   should use that radio's existing refill path without restarting its seed.
5. History behavior stays unchanged. Menu version must be **0.1.0-26**.

## History and personalized mixes device check for 0.1.0-25

1. Go to → History: compare with Desktop, scroll, inspect covers/Information and
   album/artist navigation, start from a middle row and test Play next/Add to end
   and Start mix. Refresh should update the history without altering playback.
2. Go to → Mixes for you: compare personalized mix cards with Desktop. Open one;
   the first songs should appear without fetching an entire unbounded stream.
   Load more songs should append one further batch while retaining existing rows.
3. Start a mix near the end of its preview. Queue should automatically grow and
   continue playing, retaining the generated server order. Stop during a pending
   continuation must prevent late autoplay. A new song/queue/mix must win over
   obsolete responses.
4. While a personalized mix plays, browse another playlist or History. The old
   playing mix must keep its own cursor and queue. Also refresh/reopen a mix and
   verify the wrong preview is never appended to the playing queue.
5. Check empty History/mix results if available, offline loading and a failed
   continuation. Preserve loaded rows, show an error and offer Refresh; do not
   claim an incomplete preview is a fully loaded mix. Ordinary finite playlists
   must still load progressively as in 24. Menu version must be **0.1.0-25**.

## Incremental list device check for 0.1.0-24

1. Open a long playlist, Library → Songs and Go to → Liked Music. The first
   rows must appear while the count/loading message remains visible. Scroll and
   open Information before loading finishes; artwork and track actions must work.
2. Start a song before completion. In Queue the count must grow without an audio
   restart or position jump. Duplicate occurrences remain separate; unavailable
   rows remain visible and disabled. Switch to another list during playback and
   verify the original queue keeps receiving its own remaining rows.
3. Start near the end of the prefix if possible. Playback must wait for the next
   page and continue at its first playable song. Stop while waiting must prevent
   late auto-resume. A new playlist or Mix must reject the old source's pages.
4. Interrupt the network after some rows arrive. Keep the prefix, display an
   incomplete-list error and allow Refresh after restoring connectivity. Also
   check empty lists and rapid Back/Refresh/navigation for stale responses.
5. Check both artist song sections and long playlist/album/artist library
   overviews. The account/version menu must show **0.1.0-24**.

## Saved/liked songs device check for 0.1.0-23

1. Open Library → Songs. Compare saved songs/order with desktop, open Information
   and sample artwork/album/artist navigation. Tap a middle row and verify queue
   order and automatic continuation. Unavailable rows must remain disabled.
2. Open Go to → Liked Music. Compare with the liked playlist, sample rating in
   Information and start playback. Check Play next/Add to end/Mix from both lists.
3. Refresh and revisit each list from other pages; switching or late responses
   must not replace the wrong page or alter current playback. Go to → Liked Music
   should reuse its existing page and keep its position.
4. Test an empty list if available and a failed/offline Refresh. Failure must
   show a retryable error, not a successful empty list. Sign-in is required for
   both personal sources.
5. Pull down on several pages: direct Search must be gone, Go to… remains the
   first choice from the bottom, Account/version and page actions remain intact.

## Menu/account device check for 0.1.0-22

1. Pull down on Library, Search, Queue, playlist and album/artist pages. Go to…
   must be first from the bottom, Search just above it, and page actions above
   those. Account must be near the top under the version. No direct Queue row.
2. Open Queue from Go to and from the compact player. Refresh and Clear queue
   must retain their previous behavior. Repeated Account navigation must not
   stack copies or stop music.
3. Open Account: verify the saved name and Sign out and close. After logout and
   restart, open Account → Sign in, complete WebView verification, confirm return
   to native Account with the verified name. Check cancelling login too.

## Shared navigation device check for 0.1.0-21

1. Check Go to/Search/Queue in Library, playlist lists/details, album/artist
   lists/details, track Information and Queue. Page actions must remain available.
2. Open Go to → Search, search, open an album and use the menu to return to
   Search. The previous query/results/position should remain. Go to → Library
   should return to the existing home, keeping the current playback.
3. Repeatedly enter Queue through menus and the compact bar: navigation must
   reuse the existing page. Back from a new destination selected in Go to must
   not show the navigation picker again. Back from the picker without choosing
   must return to its source.
4. A short song tap must still open playback and Back must return to its list.
   Browsing must preserve pause/Stop, prefetch and radio. Empty Queue and Search
   before backend readiness/account completion must remain disabled.
5. Check JP2026 cutout/rotation, main-menu version/account actions, Refresh and
   Clear queue. Future unsupported sections must not appear as dead buttons.

## Album/artist device check for 0.1.0-18

1. Open Library → Albums and Artists. Check saved items, artwork and titles;
   open an album, sample its order, play a track and return from the queue.
2. Open an artist; for library artists compare **In your library** with **Songs**.
   Switch to Albums and Singles, open an album and return: the artist's section,
   list and scroll must remain. Check empty sections and Refresh.
3. Hold songs in search, playlist, mix and queue. Open album/artist when available;
   with multiple artists select the intended artist. Returning must keep the
   original page and the playing queue. Guest credits must not route to a wrong artist.
4. Use song queue actions, Information and Mix from album/artist song lists.
   Verify that simply browsing does not replace the queue or interrupt music.
5. Leave while loading, open a different detail, then return. A stale response
   must not overwrite another page. Test network failure and Refresh recovery;
   logout/relogin must not retain another account's pending library response.

## Audio prefetch device check for 0.1.0-17

1. Start a playlist/mix song, allow time to download the next song, then seek
   close to the end. Check that continuation is faster and the right row plays.
   Repeat with manual Next and shuffle enabled. The initial song still downloads.
2. After the next audio has had time to prefetch, disconnect the network and
   press Next: the prepared song should play from its local file. Reconnect for
   following downloads. A previous/arbitrary song need not be cached.
3. Add a different **Play next** song or switch shuffle/repeat while playing.
   Allow preparation time and verify the newly intended next song is used.
   Repeat-song must still replay the existing file; repeat-queue wraps correctly.
4. Press Next quickly before prefetch finishes, then Stop. The download may
   finish its current network step, but no late playback may start. Restart Play.
5. Pause, browse and allow prefetch to finish: audio must stay paused. Try a
   failed next-track request: current playback must survive. Repeat app close
   while prefetching and check a fresh launch.
6. Recheck continuous radio refill, waiting at its end and cancellation by Stop.
   Download speed and actual Qt/GStreamer transitions determine any remaining gap.

## Continuous radio device check for 0.1.0-16

1. Create a mix, note its count and jump to one of the last six tracks. Wait a
   few seconds: loading should appear, new rows should append, and the current
   song/position should continue. Check covers and information on new rows.
2. Repeat near the new end, including while paused and with shuffle enabled.
   The appended tracks must not duplicate IDs already in the queue; existing
   order/history and pause must remain unchanged.
3. Jump to the last available song and seek near its end. If refill has not
   completed, it should wait then continue with the first new song. No repeat
   of the finished song is expected with repeat off.
4. Interrupt the network during refill. Existing audio/queue must remain; retry
   is no earlier than 30 seconds. Restore the connection and verify recovery.
5. During loading or waiting press Stop (also try pause while waiting), then
   restore the network: nothing may start. Play should resume the selected track
   and permit radio refill again. Try clearing/new queue and a new mix as well.
6. Browse away during refill and check playback continues. Recheck repeat-song,
   repeat-queue, manual Play next/append, Next/Previous and the normal queue end.

## Information and mix device check for 0.1.0-14

1. Hold a song in search, playlist and queue. Open **Information**, check artwork
   and available metadata, then return without interrupting playback. In shuffle
   check queue position; missing album/rating should be labelled unknown/not checked.
2. Start **Mix** from a different song: the old music must keep playing while
   loading, then the new seed must start first followed by radio recommendations.
   Inspect the queue, skip tracks and let a track finish to check continuation.
3. Start a mix from the currently playing song and from the paused current song:
   the file/position and play/pause state must remain. Repeat/shuffle reset to off.
4. Stop or leave the queue while creating a mix. An old response must not start
   music later. Also try a manual next/queue edit while loading and a failed
   request: the previous queue must survive failure. No WebView is involved.
5. Recheck Play next/Add to end from all three context menus, repeat and Stop.
   One radio block is loaded; continuous refill is not included yet.

## Queue insertion device check for 0.1.0-12

1. Play a playlist song. Search for a different track, hold it and choose
   **Play next**: audio must continue and the search page must remain open.
   Open the queue from the compact bar, confirm artwork and the inserted row;
   Next and natural completion must both select it.
2. Repeat with a playlist row and **Add to end of queue**. Verify duplicates
   remain separate and the current song does not restart.
3. Enable shuffle and repeat both actions. Check the added positions and that
   the previous shuffle order/history is retained. Disable shuffle and check
   the normal order. Try repeated Play next selections.
4. Add during pause, preparation and after Stop: playback state must stay the
   same. Check repeat-song/queue too. Unavailable playlist rows must stay disabled.
5. Clear the queue, add via either menu: it must select the song without playing
   until Play. A short tap must still replace the queue and open it.

## Navigation and repeat device check for 0.1.0-9

1. Launch with a saved account: the home page must say **Library**, show the
   account and **Playlists**, and load no WebView. Open playlists and a playlist.
2. Tap a song: the queue must open automatically with artwork and the selected
   row highlighted. Back must return to the same playlist and scroll position.
3. Open **Search** from the pull-down, search and play a result: open its
   single-song queue with artwork. Back returns to the results. Reopen the queue
   using the compact bar; pause, seek, Next/Previous and Stop must still work.
4. Enable **Repeat song**, seek near the end and let it finish at least twice:
   the same song must audibly restart. Check with shuffle on and off, and with
   a single-song queue. Also check pause/resume after the restart.
5. Stop near the end or while replay is restarting; nothing may restart later.
   Change tracks near the end and verify the old track cannot come back.
6. Recheck repeat queue, repeat off and the end of a one-song repeat queue.
   Check portrait/landscape, missing artwork, and that controls remain reachable.

## Shuffle/repeat device check for 0.1.0-8

1. Start a playlist song, open the queue, enable **Shuffle**. The current song
   must keep playing and remain highlighted; the displayed order must change.
2. Step Next/Previous within the first three seconds and check that the same
   order is retraced. Previous after three seconds restarts the current song.
3. Switch shuffle off: restore playlist order, keeping the current song. Try
   switching modes while a song is still being prepared too.
4. Tap the repeat control to **Repeat song**, seek near the end, let it finish:
   it must replay. Next must still skip manually when another row exists.
5. Choose **Repeat queue**, play the final available row, seek near its end:
   playback must return to the first row. With repeat off, it must stop.
6. Stop near the end with either repeat mode enabled: nothing must restart.
   Check a single-song queue and **Clear queue** as well.

## Queue checks already passed on 0.1.0-7

1. Start in the middle of a playlist. Open **Queue** by tapping the compact bar's
   title. Check the selected row and full order; duplicates remain distinct.
2. Check Next/Previous, pause/resume and seek. Previous after three seconds
   restarts the current song. Seek near the end and let it finish naturally:
   the next available row should start. The final playable row must stop.
3. Browse/refresh another playlist without starting it: the queue must remain
   unchanged. Starting a song in that playlist replaces the queue deliberately.
4. Press Stop near the end or during preparation. No late source or end event
   may start another song. Play after Stop retries the selected queue row.
5. **Clear queue** must stop and show an empty queue. A search selection then
   creates a single-song queue. Check cover pause/Stop as well.

No playlists are edited. Full lists are fetched on background threads. Cancelling
stops subsequent continuation requests after the current HTTP call completes or
times out; it is not an immediate interruption of a running socket operation.

## Scope and next steps

Native search, playlist/album/artist browsing, track information, seed radio
with refill, playback queue, shuffle/repeat and one-track audio prefetch are
implemented. Prefetch's consistent speed benefit remains unconfirmed on the
phone. Build 20's section picker was accepted as working and clearer.

Desktop functional parity remains the goal, with mobile Silica navigation.
The proposed UI map in MIGRATION.md preserves Library as the start page and
covers the desktop's main sections (Search, Library, Liked Music, History,
Mixes for you, Queue), visible library categories, sorting, collection actions,
consistent item context menus, output/account/info entries and the compact player.
This is a recorded proposal, not an implemented new navigation system.

Next work includes library Songs, Liked Music, History, personalized Mixes for
you (distinct from seed radio), Profiles, Podcasts and Uploads. Sorting,
ratings/library/subscription changes, playlist management, whole-collection
queue/mix/shuffle, queue editing/persistence, public links, multi-selection,
MPRIS/Bluetooth, Cast and automatic cookie rotation are also pending. Add real
working sections progressively; do not show placeholder actions. The exact
concrete desktop-action checklist and phone results are in MIGRATION.md.

The release candidate must be tested from a clean app installation and profile,
without inherited test cookies or development runtime: installation, first
launch, sign-in, automatic takeover, library/playback, app and phone restarts,
logout and fresh sign-in. Current development profile reuse is not that test.

## Source and offline tests

- `python/felismusic/direct_audio.py`: unchanged Desktop 1.0.1 resolver.
- `audio.py`: direct download, authenticated yt-dlp fallback and cancellation.
- `browser_login.py`, `session.py`: scoped cookies, verification and private storage.
- `controller.py`: background operations and stale-result suppression.
- `webview_profile.py`: deferred own-profile reset on logout.
- `qml/`, `src/`, `rpm/`: Silica UI, Qt Multimedia playback and packaging.
- `tools/`: build scripts, dependency payload preparation and standalone probes.
- `MIGRATION.md`: development history and verified phone results (Czech).

```bash
python3 -B -m unittest discover -s tests -v
```

Queue-helper tests use the host Node executable when available; the phone uses
Qt JavaScript and does not require Node.

License: GPL-3.0-or-later. See `LICENSE`, `python/UPSTREAM.md` and the bundled
third-party package licenses.
