import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."
import "../SearchOptions.js" as SearchOptions

Page {
    id: page
    PageWatermark { }
    DelayedAction { id: destructiveAction; owner: page }
    property var originTarget: null
    property var backend
    property string kind
    property string browseId
    property string suppliedRadioId: ""
    property string title: ""
    property string section: kind === "profile" ? "auto" : kind === "artist" && browseId.indexOf("MPLAUC") === 0 ? "library" : "songs"
    property int request: -1
    property bool busy: false
    property bool loaded: false
    property bool hasMore: false
    property bool manualMore: false
    property var profileSections: ({})
    property string errorText: ""
    property string displayTitle: title
    property string subtitle: ""
    property var collectionHeader: ({})
    property string artworkUrl: ""
    property var selection: []
    property var defaultRows: []
    property var sortOrders: ({})
    property var sectionOrders: ({})
    readonly property string sortSection: section === "library" ? "songs" : section
    readonly property string sortOrder: sectionOrders[sortSection] || "default"
    readonly property var sortOptions: [
        {key: "default", title: qsTr("YTM default")},
        {key: "a_to_z", title: qsTr("A–Z")},
        {key: "z_to_a", title: qsTr("Z–A")}
    ].concat(releases ? [
        {key: "newest", title: qsTr("Newest")},
        {key: "oldest", title: qsTr("Oldest")}
    ] : [])
    readonly property bool sortReady: (kind === "artist" || kind === "upload_artist") && loaded && !busy
        && !errorText.length && !!sortOrders.a_to_z
    property bool selectingSongs: false
    property var selectedSongIndices: []
    property int selectionSaveRequest: -1
    property int sourcePlaybackRequest: -1
    property string audioPlaylistId: ""
    property string artistRadioId: ""
    property bool artistHasSongs: false
    readonly property bool uploadMixReady: kind === "upload_artist" && loaded && !busy && !errorText.length
        && backend.ready && backend.canRateSongs && !backend.mixBusy && !selectingSongs
        && /^[A-Za-z0-9_-]{1,200}$/.test(audioPlaylistId)
    readonly property bool artistPlaybackReady: kind === "artist" && loaded && !busy && !errorText.length
        && backend.ready && !backend.mixBusy && !selectingSongs
    readonly property bool artistShuffleReady: artistPlaybackReady && (section === "songs"
        ? selection.some(function(song) { return song.playable }) : artistHasSongs)
    property var collectionControls: null
    property bool collectionControlsUpdated: false
    property bool collectionActionFailed: false
    readonly property bool collectionActionPending: kind === "album"
        ? backend.albumLibraryTarget === browseId : matchesArtistSubscription(backend.artistSubscriptionTarget)
    readonly property bool songList: ["album", "upload_album", "upload_artist", "podcast"].indexOf(kind) >= 0
        || (kind === "artist" && (section === "songs" || section === "library"))
        || (kind === "profile" && section === "videos")
    readonly property bool songsReady: songList && loaded && !busy
        && !errorText.length && backend.ready && !backend.mixBusy
        && selection.some(function(song) { return song.playable })
    readonly property bool collectionReady: (["album", "upload_album", "upload_artist", "podcast"].indexOf(kind) >= 0
        || (kind === "profile" && section === "videos")) && songsReady
    readonly property real cutoutDepth: Screen.hasCutouts ? Math.max(0, Screen.topCutout.y + Screen.topCutout.height) : 0
    readonly property real safeTopInset: orientation === Orientation.Portrait ? cutoutDepth : 0
    readonly property real safeLeftInset: orientation === Orientation.Landscape ? cutoutDepth : 0
    readonly property real safeRightInset: orientation === Orientation.LandscapeInverted ? cutoutDepth : 0
    readonly property real safeBottomInset: orientation === Orientation.PortraitInverted ? cutoutDepth : 0
    readonly property bool selectionActionsReady: songsReady && backend.canRateSongs
    readonly property bool releases: section === "albums" || section === "singles"
    readonly property var sectionKeys: kind === "profile" ? ["videos", "playlists"] : browseId.indexOf("MPLAUC") === 0 ? ["library", "songs", "albums", "singles"] : ["songs", "albums", "singles"]
    allowedOrientations: Orientation.All

    SourceFocus {
        id: sourceFocus
        backend: page.backend
        target: page.originTarget
        context: page.originContext()
        listView: list
        active: page.status === PageStatus.Active
        items: page.selection
        loaded: page.loaded
        loading: page.busy
        hasMore: page.hasMore
        failed: !!page.errorText.length
        manual: page.manualMore
        onRequestMore: {
            page.clearSongSelection()
            page.busy = true
            backend.loadMoreContent(page.request)
        }
    }

    function originContext() {
        return {destination: "content", kind: kind, browseId: browseId, section: section, order: sortOrder, title: displayTitle}
    }

    function rememberProfileSection() {
        if (kind !== "profile" || sectionKeys.indexOf(section) < 0 || request < 0 || (!loaded && !manualMore))
            return
        profileSections[section] = {request: request, items: selection.slice(), loaded: loaded,
                                    hasMore: hasMore, manualMore: manualMore, errorText: errorText, header: collectionHeader}
    }

    function clearProfileSections() {
        Object.keys(profileSections).forEach(function(key) {
            if (profileSections[key].request !== request)
                backend.cancelPage("content", profileSections[key].request)
        })
        profileSections = ({})
    }

    function selectProfileSection(key) {
        if (kind !== "profile" || busy || !backend.ready || key === section || sectionKeys.indexOf(key) < 0)
            return false
        rememberProfileSection()
        clearSongSelection()
        var cached = profileSections[key]
        request = -1
        manualMore = false
        section = key
        if (cached) {
            request = cached.request
            selection = cached.items.slice()
            rows.clear()
            for (var i = 0; i < selection.length; ++i) rows.append(selection[i])
            collectionHeader = cached.header || ({})
            loaded = cached.loaded
            hasMore = cached.hasMore
            manualMore = cached.manualMore
            errorText = cached.errorText
            busy = false
        } else {
            reload(true)
        }
        list.positionViewAtBeginning()
        return true
    }

    function cancelSourcePlayback() {
        if (sourcePlaybackRequest >= 0 && sourcePlaybackRequest === backend._mixRequest && backend.mixBusy)
            backend.cancelMix()
        sourcePlaybackRequest = -1
    }

    function startSourcePlayback(action) {
        if (kind === "upload_artist") {
            if (action !== "mix" || !uploadMixReady || !backend.startUploadArtistMix(audioPlaylistId, browseId, displayTitle))
                return false
            sourcePlaybackRequest = backend._mixRequest
            return true
        }
        if (!artistPlaybackReady)
            return false
        if (action === "shuffle") {
            if (!artistShuffleReady) return false
            if (section === "songs" && browseId.indexOf("MPLAUC") !== 0) {
                if (!backend.shuffleCollection(selection, "", displayTitle, originContext())) return false
                pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: page.backend})
                return true
            }
            if (!backend.startArtistShuffle(browseId, displayTitle, sectionOrders.songs || "default"))
                return false
        } else if (action !== "mix" || !/^[A-Za-z0-9_-]{1,200}$/.test(artistRadioId)
                || !backend.startCollectionMix(artistRadioId, displayTitle, "artist", originContext())) {
            return false
        }
        sourcePlaybackRequest = backend._mixRequest
        return true
    }

    function clearSongSelection() {
        selectingSongs = false
        selectedSongIndices = []
        selectionSaveRequest = -1
    }

    function toggleSongSelection(index) {
        if (!selectingSongs || !selectionActionsReady)
            return
        selectionSaveRequest = -1
        selectedSongIndices = selectedSongIndices.indexOf(index) < 0
            ? selectedSongIndices.concat(index)
            : selectedSongIndices.filter(function(selected) { return selected !== index })
    }

    function selectAllSongs() {
        if (!selectionActionsReady)
            return
        selectingSongs = true
        var indices = []
        var songs = selection
        for (var i = 0; i < songs.length; ++i) {
            if (songs[i].playable)
                indices.push(i)
        }
        selectionSaveRequest = -1
        selectedSongIndices = indices
    }

    function selectedSongs() {
        if (!selectingSongs || !selectionActionsReady)
            return []
        var songs = []
        for (var i = 0; i < selection.length; ++i)
            if (selectedSongIndices.indexOf(i) >= 0)
                songs.push(backend.sourceSong(selection[i], originContext(), i))
        return songs
    }

    function beginSelectedSongsSave() {
        var songs = selectedSongs()
        if (!songs.length)
            return false
        var opened = backend.beginPlaylistSelection(songs, qsTr("Selected songs: %1").arg(songs.length), songs.length > 1)
        if (opened)
            selectionSaveRequest = backend._playlistSaveRequest
        return opened
    }

    function enqueueSelectedSongs(next) {
        var songs = selectedSongs()
        if (songs.length && backend.enqueueSongs(songs, next))
            clearSongSelection()
    }

    onSelectionChanged: clearSongSelection()
    onSectionChanged: clearSongSelection()
    onSelectionActionsReadyChanged: {
        if (!selectionActionsReady)
            clearSongSelection()
    }

    function matchesArtistSubscription(target) {
        return kind === "artist" && !!target && (target.browseId === browseId.replace(/^MPLA/, "")
            || (!!collectionControls && collectionControls.channelId === target.channelId))
    }

    function sectionTitle(key) {
        if (key === "videos") return qsTr("Videos")
        if (key === "playlists") return qsTr("Playlists")
        if (key === "library") return qsTr("In your library")
        if (key === "albums") return qsTr("Albums")
        if (key === "singles") return qsTr("Singles")
        return qsTr("Songs")
    }
    function reload(keepProfiles) {
        cancelSourcePlayback()
        if (kind === "profile" && !keepProfiles) clearProfileSections()
        if (manualMore && request >= 0) backend.cancelPage("content", request)
        busy = true
        loaded = false
        hasMore = false
        manualMore = false
        errorText = ""
        rows.clear()
        selection = []
        defaultRows = []
        sortOrders = ({})
        audioPlaylistId = ""
        artistRadioId = ""
        artistHasSongs = false
        collectionHeader = ({})
        collectionControls = null
        collectionControlsUpdated = false
        collectionActionFailed = false
        request = kind === "upload_artist" && suppliedRadioId.length
            ? backend.loadContent(kind, browseId, section, suppliedRadioId)
            : backend.loadContent(kind, browseId, section)
        if (request < 0) busy = false
    }
    function changeSort(order) {
        if (!sortReady || order === sortOrder
                || sortOptions.every(function(option) { return option.key !== order }))
            return
        cancelSourcePlayback()
        var orders = {}
        Object.keys(sectionOrders).forEach(function(key) { orders[key] = sectionOrders[key] })
        orders[sortSection] = order
        sectionOrders = orders
        applySort()
        list.positionViewAtBeginning()
    }

    function applySort() {
        if (!sortReady)
            return
        clearSongSelection()
        selection = sortOrder === "default" ? defaultRows.slice()
            : sortOrders[sortOrder].map(function(index) { return defaultRows[index] })
        rows.clear()
        for (var i = 0; i < selection.length; ++i)
            rows.append(selection[i])
    }

    function cancelPending() {
        if (busy && !manualMore && !backend.sourceMatches("content", request)) {
            backend.cancelPage("content", request)
            request = -1
            busy = false
            loaded = false
        }
    }
    ListModel { id: rows }
    SilicaListView {
        id: list
        anchors.top: parent.top
        anchors.topMargin: page.safeTopInset
        anchors.left: parent.left
        anchors.leftMargin: page.safeLeftInset
        anchors.right: parent.right
        anchors.rightMargin: page.safeRightInset
        anchors.bottom: selectionBar.top
        anchors.bottomMargin: page.safeBottomInset
        model: rows
        clip: true
        BrowseMenu {
            refreshBeforeSort: ["artist", "upload_artist"].indexOf(page.kind) >= 0
            uniformSpacing: ["album", "upload_album", "artist", "upload_artist"].indexOf(page.kind) >= 0
            backend: page.backend
            showSort: (page.kind === "artist" || page.kind === "upload_artist") && !page.selectingSongs
            sortEnabled: page.sortReady
            onSortRequested: { if (list.headerItem) list.headerItem.openSort() }
            showSelectSongs: page.songList && backend.canRateSongs && !page.selectingSongs
            selectSongsEnabled: page.selectionActionsReady
            onSelectSongsRequested: {
                if (page.selectionActionsReady)
                    page.selectingSongs = true
            }
            showSelectAllSongs: page.selectingSongs || showSelectSongs
            selectAllSongsEnabled: page.selectionActionsReady
            onSelectAllSongsRequested: page.selectAllSongs()
            showSelectionQueueActions: page.selectingSongs
            selectionQueueEnabled: page.selectionActionsReady && page.selectedSongIndices.length > 0
            onSelectionQueueRequested: page.enqueueSelectedSongs(next)
            showSelectionSave: page.selectingSongs
            selectionSaveEnabled: page.selectionActionsReady && page.selectedSongIndices.length > 0
                && !backend.playlistSave.pending && page.selectedSongs().every(function(song) { return song.kind !== "episode" })
            onSelectionSaveRequested: {
                if (page.beginSelectedSongsSave())
                    pageStack.push(Qt.resolvedUrl("SavePlaylistPage.qml"), {backend: page.backend})
            }
            showRefresh: true
            refreshEnabled: !page.busy && !page.collectionActionPending
            onRefreshRequested: page.reload()
        }
        header: StableListHeader {
            function openSort() { sortChoice.open() }
            function closeSort() { sortChoice.close() }
            readonly property string summaryText: collectionSummary.text
            active: page.status === PageStatus.Active
            view: list
            width: list.width
            spacing: Theme.paddingSmall
            Item {
                width: parent.width
                height: titleHeader.height
                PageHeader {
                    id: titleHeader
                    width: parent.width - (headerMore.visible ? headerMore.width + Theme.horizontalPageMargin : 0)
                    title: page.displayTitle || SearchOptions.typeTitle(page.kind)
                    description: (page.kind === "artist" || page.kind === "upload_artist") ? page.sortOptions.filter(function(option) {
                        return option.key === page.sortOrder
                    })[0].title : ""
                }
                MoreButton {
                    id: headerMore
                    anchors.right: parent.right
                    anchors.rightMargin: Theme.horizontalPageMargin
                    anchors.verticalCenter: parent.verticalCenter
                    visible: !page.selectingSongs && ["album", "upload_album", "artist"].indexOf(page.kind) < 0
                    onClicked: collectionPanel.show()
                }
            }
            InlineChoice {
                id: sortChoice
                width: parent.width
                showButton: false
                selectedKey: page.sortOrder
                options: page.sortOptions
                onOpening: list.positionViewAtBeginning()
                onChosen: page.changeSort(key)
            }
            Image {
                anchors.horizontalCenter: parent.horizontalCenter
                width: Theme.itemSizeLarge
                height: page.artworkUrl.length ? width : 0
                source: page.artworkUrl
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
            }
            CollectionSummary {
                id: collectionSummary
                header: page.collectionHeader
                items: page.loaded ? page.selection : null
                complete: page.loaded && !page.busy && !page.hasMore && !page.errorText.length
                songs: page.songList && ["profile", "podcast"].indexOf(page.kind) < 0
                itemKind: page.kind === "podcast" ? "episodes" : page.kind === "profile" ? page.section
                    : page.releases ? page.section : "songs"
            }
            InlineChoice {
                width: parent.width
                visible: page.kind === "artist" || page.kind === "profile"
                enabled: backend.ready && !(page.kind === "profile" && page.busy)
                label: qsTr("Section")
                selectedKey: page.section
                options: page.sectionKeys.map(function(key) {
                    return {key: key, title: page.sectionTitle(key)}
                })
                onOpening: { page.forceActiveFocus(); list.positionViewAtBeginning() }
                onChosen: {
                    if (page.kind === "profile") {
                        page.selectProfileSection(key)
                    } else if (key !== page.section && page.sectionKeys.indexOf(key) >= 0) {
                        page.section = key
                        page.reload()
                    }
                }
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: page.busy && rows.count > 0
                text: page.songList ? qsTr("Loading the rest… You can already play.") : qsTr("Loading the rest…")
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                running: page.busy || page.collectionActionPending
                    || (page.sourcePlaybackRequest === backend._mixRequest && backend.mixBusy)
                visible: running
                size: BusyIndicatorSize.Small
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: page.errorText || (page.collectionActionFailed
                    ? (page.kind === "artist" ? qsTr("Could not verify the subscription. Use Refresh to check its status.")
                       : qsTr("Could not verify the album in your library. Use Refresh to check its status."))
                    : backend.errorMessage)
                visible: text.length > 0
                color: Theme.highlightColor
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: page.manualMore && page.hasMore
                enabled: !page.busy && backend.ready
                text: page.errorText.length ? qsTr("Retry loading") : qsTr("Load more")
                onClicked: {
                    page.clearSongSelection()
                    page.busy = true
                    page.errorText = ""
                    backend.loadMoreContent(page.request)
                }
            }
            SectionHeader { text: page.kind === "artist" || page.kind === "profile" ? page.sectionTitle(page.section)
                : page.kind === "podcast" ? qsTr("Episodes") : qsTr("Songs") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: page.selectingSongs
                text: qsTr("Tap songs to select them. Actions are in the pull-down menu.")
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
            }
        }
        ViewPlaceholder {
            enabled: page.loaded && !page.busy && !page.errorText.length && rows.count === 0
            text: qsTr("No items in this section.")
        }
        delegate: ListItem {
            id: row
            width: list.width
            contentHeight: Theme.itemSizeMedium + Theme.paddingSmall
            property bool isSong: model.playable || ["song", "video", "upload_song", "episode"].indexOf(model.kind) >= 0
            property var songData: ({kind: model.kind || "song", videoId: model.videoId, title: model.title, subtitle: model.subtitle,
                                     thumbnail: model.thumbnail, duration: model.duration, album: model.album,
                                     albumId: model.albumId, artistLinksJson: model.artistLinksJson,
                                     likeStatus: model.likeStatus, playable: model.playable})
            enabled: !isSong || model.playable
            opacity: enabled ? 1 : Theme.opacityLow
            readonly property bool selectedSong: page.selectingSongs && page.selectedSongIndices.indexOf(index) >= 0
            highlighted: sourceFocus.highlightedIndex === index || down || menuOpen || (page.selectingSongs ? selectedSong
                : isSong && model.videoId.length > 0 && backend.currentSong.videoId === model.videoId)
            menu: page.selectingSongs ? null : isSong ? trackMenu : collectionMenu
            Component { id: trackMenu; TrackActions { backend: page.backend; song: backend.sourceSong(row.songData, page.originContext(), index) } }
            Component { id: collectionMenu; CollectionActions { backend: page.backend; item: rows.get(index) } }
            onClicked: {
                if (page.selectingSongs) {
                    page.toggleSongSelection(index)
                } else if (isSong) {
                    if (backend.startQueue(page.selection, index, "", page.displayTitle, false, page.originContext())) {
                        if (page.kind !== "profile")
                            backend.bindSource("content", page.request, page.busy)
                        pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: page.backend})
                    }
                } else {
                    backend.openResultRequested(rows.get(index))
                }
            }
            MoreButton {
                id: rowMore
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                visible: !page.selectingSongs && !!row.menu
                onClicked: row.openMenu()
            }
            Label {
                id: selectionMark
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                visible: page.selectingSongs && model.playable
                text: row.selectedSong ? "✓" : "○"
                color: row.selectedSong ? Theme.highlightColor : Theme.secondaryColor
            }
            Image {
                id: artwork
                x: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                width: Theme.itemSizeSmall
                height: width
                source: model.thumbnail
                asynchronous: true
                fillMode: Image.PreserveAspectCrop
            }
            Column {
                anchors.left: artwork.right
                anchors.leftMargin: Theme.paddingMedium
                anchors.right: selectionMark.visible ? selectionMark.left : rowMore.visible ? rowMore.left : parent.right
                anchors.rightMargin: selectionMark.visible || rowMore.visible ? Theme.paddingMedium : Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                SongTitle {
                    width: parent.width
                    text: model.title || qsTr("Untitled")
                    color: row.highlighted ? Theme.highlightColor : Theme.primaryColor
                    liked: row.isSong && backend.ratingFor(row.songData) === "LIKE"
                }
                Label {
                    width: parent.width
                    text: model.subtitle + (row.isSong && model.duration ? " · " + model.duration : "")
                    font.pixelSize: Theme.fontSizeExtraSmall
                    color: Theme.secondaryColor
                    truncationMode: TruncationMode.Fade
                }
            }
        }
        VerticalScrollDecorator { }
    }
    Column {
        id: selectionBar
        width: parent.width
        anchors.bottom: player.top
        height: visible ? implicitHeight : 0
        visible: page.selectingSongs
        spacing: Theme.paddingSmall
        Label {
            anchors.horizontalCenter: parent.horizontalCenter
            text: qsTr("Selected songs: %1").arg(page.selectedSongIndices.length)
            color: Theme.highlightColor
            font.pixelSize: Theme.fontSizeSmall
        }
        Button {
            anchors.horizontalCenter: parent.horizontalCenter
            text: qsTr("Cancel selection")
            onClicked: page.clearSongSelection()
        }
    }
    PlaybackBar { id: player; width: parent.width; anchors.bottom: parent.bottom; backend: page.backend }
    Connections {
        target: backend
        onSourcePlaybackStarted: {
            if (request !== page.sourcePlaybackRequest) return
            page.sourcePlaybackRequest = -1
            pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: page.backend})
        }
        onPlaylistSaveChanged: {
            if (page.selectionSaveRequest === backend._playlistSaveRequest
                    && (backend.playlistSave.outcome === "verified" || backend.playlistSave.outcome === "created"))
                page.clearSongSelection()
        }
        onContentReady: {
            if (result.request !== page.request) return
            page.selection = page.selection.concat(result.items)
            for (var i = 0; i < result.items.length; ++i) rows.append(result.items[i])
            page.displayTitle = result.title || page.title
            page.artworkUrl = result.thumbnail
            page.audioPlaylistId = result.audioPlaylistId || ""
            if (page.kind === "artist") {
                page.artistRadioId = result.radioId || ""
                page.artistHasSongs = result.hasSongs === true
            }
            if (!page.collectionControlsUpdated)
                page.collectionControls = result.artistSubscription || result.albumLibrary || null
            page.subtitle = result.subtitle + (result.year ? " · " + result.year : "")
            page.collectionHeader = result.header || {creator: result.subtitle || "", year: result.year || "", thumbnail: result.thumbnail || ""}
            if (result.section && page.kind === "profile") page.section = result.section
            page.loaded = true
            page.hasMore = result.more === true
            page.manualMore = result.manual === true
            page.busy = page.hasMore && !page.manualMore
            if ((page.kind === "artist" || page.kind === "upload_artist") && !page.busy && result.sortOrders) {
                page.defaultRows = page.selection.slice()
                page.sortOrders = result.sortOrders
                if (page.sortOrder !== "default")
                    page.applySort()
            }
        }
        onAlbumLibraryFinished: {
            if (page.kind !== "album" || result.browseId !== page.browseId) return
            page.collectionControlsUpdated = true
            page.collectionControls = failed ? null : result.controls
            page.collectionActionFailed = failed
        }
        onArtistSubscriptionFinished: {
            if (!page.matchesArtistSubscription(result)) return
            page.collectionControlsUpdated = true
            page.collectionControls = failed ? null : result.controls
            page.collectionActionFailed = failed
        }
        onCanRateSongsChanged: {
            if (!backend.canRateSongs) {
                page.collectionControlsUpdated = true
                page.collectionControls = null
                page.collectionActionFailed = false
            }
        }
        onContentFailed: {
            if (result.request !== page.request) return
            page.busy = false
            if (page.kind === "profile" && result.section) page.section = result.section
            page.manualMore = result.manual === true
            page.hasMore = page.manualMore && result.more === true
            page.errorText = rows.count > 0 ? qsTr("Only part of the list was loaded. Use Refresh to try again.")
                : qsTr("Could not load this page. Check the connection and try Refresh.")
        }
    }
    onStatusChanged: {
        if (status === PageStatus.Active && !loaded && !busy && !errorText.length) reload()
        if (status === PageStatus.Deactivating) { cancelSourcePlayback(); cancelPending() }
    }
    Component.onDestruction: {
        cancelSourcePlayback()
        clearProfileSections()
        if (manualMore) backend.cancelPage("content", request)
        else cancelPending()
        backend.closeBrowseView("content", request)
    }
    CollectionActionPanel {
        id: collectionPanel
        collectionKind: page.kind
        backend: page.backend
        orientation: page.orientation
        title: page.displayTitle
        collectionInformation: page.status !== PageStatus.Active || page.selectingSongs ? null : ({kind: page.kind, browseId: page.browseId,
            title: page.displayTitle, thumbnail: page.artworkUrl, subtitle: page.collectionHeader.creator || "",
            year: page.collectionHeader.year || "", summaryText: list.headerItem ? list.headerItem.summaryText : "",
            description: page.collectionHeader.description || ""})
        publicLink: page.selectingSongs ? "" : backend.publicLink({kind: page.kind, browseId: page.browseId})
        showSourcePlayback: (page.kind === "artist" || page.kind === "upload_artist") && !page.selectingSongs
        showSourceShuffle: page.kind === "artist"
        sourceShuffleEnabled: page.artistShuffleReady
        sourceShuffleText: qsTr("Shuffle artist songs")
        showSourceMix: true
        sourceMixEnabled: page.kind === "upload_artist" ? page.uploadMixReady
            : page.artistPlaybackReady && /^[A-Za-z0-9_-]{1,200}$/.test(page.artistRadioId)
        sourceMixText: page.kind === "upload_artist" ? qsTr("Start uploaded artist mix") : qsTr("Start artist mix")
        onSourcePlaybackRequested: page.startSourcePlayback(action)
        showCollectionActions: ["album", "upload_album", "upload_artist", "podcast"].indexOf(page.kind) >= 0 && !page.selectingSongs
        collectionReady: page.collectionReady
        showSaveCollection: (["album", "upload_album", "upload_artist", "podcast"].indexOf(page.kind) >= 0
            || (page.kind === "profile" && page.section === "videos")) && backend.canRateSongs && !page.selectingSongs
        saveCollectionEnabled: page.collectionReady && page.selection.every(function(song) { return song.kind !== "episode" }) && !backend.playlistSave.pending
        collectionMixId: page.kind === "upload_artist" ? "" : page.audioPlaylistId
        libraryActionText: {
            if (page.selectingSongs || ["album", "artist"].indexOf(page.kind) < 0 || !page.collectionControls || !backend.canRateSongs)
                return ""
            if (page.kind === "artist")
                return page.collectionControls.subscribed ? qsTr("Unsubscribe") : qsTr("Subscribe")
            return page.collectionControls.inLibrary ? qsTr("Remove album from library") : qsTr("Add album to library")
        }
        libraryActionEnabled: !page.busy && (page.kind === "artist"
            ? !backend.artistSubscriptionTarget : !backend.albumLibraryTarget.length)
        onLibraryActionRequested: {
            var controls = page.collectionControls
            var target = page.browseId
            var artist = page.kind === "artist"
            var apply = function() {
                if (page.browseId !== target || page.collectionControls !== controls)
                    return
                if (artist)
                    backend.changeArtistSubscription(target, controls)
                else
                    backend.changeAlbumLibrary(target, controls)
            }
            if (controls && (artist ? controls.subscribed : controls.inLibrary))
                destructiveAction.run(artist ? qsTr("Unsubscribing") : qsTr("Removing album from library"), apply)
            else
                apply()
        }
        onCollectionAction: {
            if (action === "save") {
                if (page.collectionReady && backend.beginPlaylistSelection(page.selection, page.displayTitle, true))
                    pageStack.push(Qt.resolvedUrl("SavePlaylistPage.qml"), {backend: page.backend})
            } else if (page.collectionReady && backend.playCollectionAction(action, page.selection,
                    "", page.displayTitle, page.audioPlaylistId, page.originContext()))
                pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: backend})
        }
    }
    Connections { target: page; onStatusChanged: { if (page.status !== PageStatus.Active) collectionPanel.close() } }
    Connections { target: page; onSelectingSongsChanged: collectionPanel.close() }

    Connections {
        target: page
        onStatusChanged: {
            if (page.status !== PageStatus.Active && list.headerItem)
                list.headerItem.closeSort()
        }
    }

    Connections {
        target: page
        onStatusChanged: {
            if (page.status !== PageStatus.Deactivating || !list.contentItem) return
            var delegates = list.contentItem.children
            for (var i = 0; i < delegates.length; ++i)
                if (typeof delegates[i].closeMenu === "function") delegates[i].closeMenu()
        }
    }

}
