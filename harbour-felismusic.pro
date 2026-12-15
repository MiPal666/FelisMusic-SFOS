TARGET = harbour-felismusic
CONFIG += sailfishapp_no_deploy_qml sailfishapp c++11
SOURCES += src/main.cpp src/sessionsecrets.cpp
HEADERS += src/sessionsecrets.h
CONFIG += link_pkgconfig
PKGCONFIG += sailfishapp sailfishsecrets python3-embed
INCLUDEPATH += /usr/include/Sailfish
# Harden the native launcher without changing its exported Python symbols.
QMAKE_CXXFLAGS += -fstack-protector-strong -fPIC
QMAKE_LFLAGS += -pie -Wl,-z,relro,-z,now -Wl,--export-dynamic
# RPM passes its full version-release as the single source of build identity.
isEmpty(FELISMUSIC_VERSION): FELISMUSIC_VERSION = development
version_header.input = $$PWD/src/felismusic_version.h.in
version_header.output = $$OUT_PWD/felismusic_version.h
QMAKE_SUBSTITUTES += version_header
INCLUDEPATH += $$OUT_PWD

# Individual file installation avoids recursive copy EOVERFLOW on this SDK host.
qml_root.files = qml/DelayedAction.qml qml/SongTitle.qml qml/BrowseMenu.qml qml/TrackActions.qml qml/harbour-felismusic.qml qml/Backend.qml qml/PlaybackBar.qml qml/TransportControls.qml qml/PlaybackModes.qml qml/Queue.js
qml_root.path = /usr/share/$${TARGET}/qml
qml_pages.files = qml/pages/AccountPage.qml qml/pages/NavigationPage.qml qml/pages/SectionChoicePage.qml qml/pages/CatalogPage.qml qml/pages/ContentPage.qml qml/pages/ArtistChoicePage.qml qml/pages/TrackInfoPage.qml qml/pages/SearchPage.qml qml/pages/MainPage.qml qml/pages/LoginPage.qml qml/pages/LibraryPage.qml qml/pages/PlaylistPage.qml qml/pages/QueuePage.qml
qml_pages.path = /usr/share/$${TARGET}/qml/pages
qml_cover.files = qml/cover/CoverPage.qml
qml_cover.path = /usr/share/$${TARGET}/qml/cover
python.files = python/felismusic/paging.py python/felismusic/browsing.py python/felismusic/__init__.py python/felismusic/audio.py \
               python/felismusic/direct_audio.py python/felismusic/browser_login.py \
               python/felismusic/session.py python/felismusic/controller.py python/felismusic/paths.py \
               python/felismusic/webview_profile.py python/felismusic/library.py
python.path = /usr/share/$${TARGET}/python/felismusic
INSTALLS += qml_root qml_pages qml_cover python
SAILFISHAPP_ICONS = 86x86 108x108 128x128 172x172
TRANSLATIONS += translations/harbour-felismusic-cs.ts
DISTFILES += harbour-felismusic.desktop rpm/harbour-felismusic.spec LICENSE README.md
DISTFILES += qml/harbour-felismusic.qml qml/Backend.qml qml/PlaybackBar.qml qml/TransportControls.qml qml/PlaybackModes.qml qml/Queue.js qml/pages/MainPage.qml \
             qml/cover/CoverPage.qml python/felismusic/__init__.py \
             python/felismusic/audio.py python/felismusic/direct_audio.py \
             python/felismusic/browser_login.py python/felismusic/session.py \
             python/felismusic/controller.py python/felismusic/paths.py

DISTFILES += qml/pages/LoginPage.qml python/felismusic/webview_profile.py \
             tools/install_vendor.py tools/prepare_vendor.py

DISTFILES += qml/pages/LibraryPage.qml qml/pages/PlaylistPage.qml python/felismusic/library.py

DISTFILES += qml/pages/QueuePage.qml

DISTFILES += qml/pages/SearchPage.qml

DISTFILES += qml/SongTitle.qml qml/TrackActions.qml qml/pages/TrackInfoPage.qml

DISTFILES += qml/pages/CatalogPage.qml qml/pages/ContentPage.qml qml/pages/ArtistChoicePage.qml python/felismusic/browsing.py

DISTFILES += src/felismusic_version.h.in

DISTFILES += qml/pages/SectionChoicePage.qml

DISTFILES += qml/BrowseMenu.qml qml/pages/NavigationPage.qml

DISTFILES += qml/pages/AccountPage.qml

DISTFILES += python/felismusic/paging.py
qml_pages.files += qml/pages/CreatePlaylistPage.qml qml/pages/SavePlaylistPage.qml qml/pages/EditPlaylistPage.qml
DISTFILES += qml/pages/CreatePlaylistPage.qml qml/pages/SavePlaylistPage.qml qml/pages/EditPlaylistPage.qml
qml_pages.files += qml/pages/DeletePlaylistPage.qml
DISTFILES += qml/pages/DeletePlaylistPage.qml

DISTFILES += qml/DelayedAction.qml

qml_root.files += qml/Navigation.js
qml_pages.files += qml/pages/AboutPage.qml
DISTFILES += qml/Navigation.js qml/pages/AboutPage.qml

qml_root.files += qml/SystemPlayer.qml
DISTFILES += qml/SystemPlayer.qml

# Complete typed search and its collection details.
qml_root.files += qml/InlineChoice.qml qml/CollectionActions.qml qml/SearchOptions.js
qml_pages.files += qml/pages/CollectionInfoPage.qml
python.files += python/felismusic/searching.py python/felismusic/search_details.py python/felismusic/search_adapter.py python/felismusic/profiles.py python/felismusic/uploads.py
DISTFILES += qml/InlineChoice.qml qml/CollectionActions.qml qml/SearchOptions.js qml/pages/CollectionInfoPage.qml python/felismusic/searching.py python/felismusic/search_details.py python/felismusic/search_adapter.py python/felismusic/profiles.py python/felismusic/uploads.py

qml_root.files += qml/PublicLinks.js
DISTFILES += qml/PublicLinks.js

qml_root.files += qml/CollectionSummary.qml qml/Summary.js
DISTFILES += qml/CollectionSummary.qml qml/Summary.js

# Reuse the existing application icon as the cover fallback, also offline.
qml_cover.files += icons/172x172/harbour-felismusic.png

qml_root.files += qml/Origin.js qml/SourceFocus.qml
DISTFILES += qml/Origin.js qml/SourceFocus.qml

# Cast transport and native output controls.
qml_root.files += qml/OutputControl.qml
qml_pages.files += qml/pages/OutputsPage.qml
python.files += python/felismusic/cast.py python/felismusic/cast_discovery.py python/felismusic/cast_transport.py
DISTFILES += qml/OutputControl.qml qml/pages/OutputsPage.qml python/felismusic/cast.py python/felismusic/cast_discovery.py python/felismusic/cast_transport.py

qml_root.files += qml/SoundButton.qml qml/QuickSoundPanel.qml
qml_cover.files += qml/cover/sound.svg qml/cover/muted.svg
DISTFILES += qml/SoundButton.qml qml/QuickSoundPanel.qml qml/cover/sound.svg qml/cover/muted.svg

python.files += python/felismusic/artist_compat.py
DISTFILES += python/felismusic/artist_compat.py
python.files += python/felismusic/artist_diagnostics.py
DISTFILES += python/felismusic/artist_diagnostics.py
python.files += python/felismusic/cast_diagnostics.py
DISTFILES += python/felismusic/cast_diagnostics.py
python.files += python/felismusic/ytdlp_update.py python/felismusic/ytdlp_probe.py
DISTFILES += python/felismusic/ytdlp_update.py python/felismusic/ytdlp_probe.py
python.files += python/felismusic/auth_temporary.py
DISTFILES += python/felismusic/auth_temporary.py
python.files += python/felismusic/secure_session.py
DISTFILES += python/felismusic/secure_session.py
DISTFILES += tools/audit_vendor.py docs/MAINTENANCE-1.0.4.md

# Library hub artwork and placeholder help page.
qml_pages.files += qml/pages/HelpPage.qml
qml_navigation_icons.files = qml/images/queue.svg qml/images/liked.svg qml/images/playlists.svg qml/images/songs.svg qml/images/albums.svg qml/images/artists.svg qml/images/mixes.svg qml/images/profiles.svg qml/images/podcasts.svg qml/images/uploads.svg qml/images/history.svg qml/images/search.svg
qml_navigation_icons.path = /usr/share/$${TARGET}/qml/images
INSTALLS += qml_navigation_icons
DISTFILES += qml/pages/HelpPage.qml $$qml_navigation_icons.files

qml_root.files += qml/PageWatermark.qml qml/NavigationPanel.qml
qml_navigation_icons.files += qml/images/library.svg
DISTFILES += qml/PageWatermark.qml qml/NavigationPanel.qml qml/images/library.svg

qml_root.files += qml/StableListHeader.qml
DISTFILES += qml/StableListHeader.qml

qml_root.files += qml/MoreButton.qml qml/CollectionActionPanel.qml
DISTFILES += qml/MoreButton.qml qml/CollectionActionPanel.qml

qml_root.files += qml/PlaylistCollectionMenu.qml
DISTFILES += qml/PlaylistCollectionMenu.qml

qml_root.files += qml/CollectionLabels.js
DISTFILES += qml/CollectionLabels.js

qml_root.files += qml/AlbumCollectionMenu.qml
DISTFILES += qml/AlbumCollectionMenu.qml

qml_root.files += qml/ArtistCollectionMenu.qml
DISTFILES += qml/ArtistCollectionMenu.qml

qml_root.files += qml/ListCounts.js qml/ListCount.qml
DISTFILES += qml/ListCounts.js qml/ListCount.qml

# Public release documentation, also available to rpmbuild.
DISTFILES += README.cs.md CHANGELOG.md COPYRIGHT THIRD_PARTY.md docs/DEPENDENCIES-1.0.0.json

qml_navigation_icons.files += qml/images/thumb-up.svg qml/images/thumb-down.svg
DISTFILES += qml/images/thumb-up.svg qml/images/thumb-down.svg

qml_root.files += qml/SyncedVolumeSlider.qml
DISTFILES += qml/SyncedVolumeSlider.qml
