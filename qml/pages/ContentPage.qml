import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    DelayedAction { id: destructiveAction; owner: page }
    property var backend
    property string kind
    property string browseId
    property string title: ""
    property string section: kind === "artist" && browseId.indexOf("MPLAUC") === 0 ? "library" : "songs"
    property int request: -1
    property bool busy: false
    property bool loaded: false
    property string errorText: ""
    property string displayTitle: title
    property string subtitle: ""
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
    readonly property bool sortReady: kind === "artist" && loaded && !busy
        && !errorText.length && !!sortOrders.a_to_z
    property bool selectingSongs: false
    property var selectedSongIndices: []
    property int selectionSaveRequest: -1
    property string audioPlaylistId: ""
    property var collectionControls: null
    property bool collectionControlsUpdated: false
    property bool collectionActionFailed: false
    readonly property bool collectionActionPending: kind === "album"
        ? backend.albumLibraryTarget === browseId : matchesArtistSubscription(backend.artistSubscriptionTarget)
    readonly property bool songList: kind === "album" || (kind === "artist" && (section === "songs" || section === "library"))
    readonly property bool songsReady: songList && loaded && !busy
        && !errorText.length && backend.ready && !backend.mixBusy
        && selection.some(function(song) { return song.playable })
    readonly property bool collectionReady: kind === "album" && songsReady
    readonly property bool selectionActionsReady: songsReady && backend.canRateSongs
    readonly property bool releases: section === "albums" || section === "singles"
    readonly property var sectionKeys: browseId.indexOf("MPLAUC") === 0 ? ["library", "songs", "albums", "singles"] : ["songs", "albums", "singles"]
    allowedOrientations: Orientation.All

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
        return selection.filter(function(song, index) { return selectedSongIndices.indexOf(index) >= 0 })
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
        if (key === "library") return qsTr("In your library")
        if (key === "albums") return qsTr("Albums")
        if (key === "singles") return qsTr("Singles")
        return qsTr("Songs")
    }
    function reload() {
        busy = true
        loaded = false
        errorText = ""
        rows.clear()
        selection = []
        defaultRows = []
        sortOrders = ({})
        audioPlaylistId = ""
        collectionControls = null
        collectionControlsUpdated = false
        collectionActionFailed = false
        request = backend.loadContent(kind, browseId, section)
        if (request < 0) busy = false
    }
    function changeSort(order) {
        if (!sortReady || order === sortOrder
                || sortOptions.every(function(option) { return option.key !== order }))
            return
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
        if (busy && !backend.sourceMatches("content", request)) {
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
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: selectionBar.top
        model: rows
        clip: true
        BrowseMenu {
            backend: page.backend
            showSort: page.kind === "artist" && !page.selectingSongs
            sortEnabled: page.sortReady
            onSortRequested: {
                var chooser = pageStack.push(Qt.resolvedUrl("SectionChoicePage.qml"), {
                    backend: page.backend, title: qsTr("Sort by"),
                    sections: page.sortOptions, currentSection: page.sortOrder
                })
                chooser.sectionChosen.connect(function(key) { page.changeSort(key) })
            }
            showCollectionActions: page.kind === "album" && !page.selectingSongs
            collectionReady: page.collectionReady
            showSaveCollection: page.kind === "album" && backend.canRateSongs && !page.selectingSongs
            saveCollectionEnabled: page.collectionReady && !backend.playlistSave.pending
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
                && !backend.playlistSave.pending
            onSelectionSaveRequested: {
                if (page.beginSelectedSongsSave())
                    pageStack.push(Qt.resolvedUrl("SavePlaylistPage.qml"), {backend: page.backend})
            }
            collectionMixId: page.audioPlaylistId
            libraryActionText: {
                if (page.selectingSongs || !page.collectionControls || !backend.canRateSongs)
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
                        "", page.displayTitle, page.audioPlaylistId))
                    pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: backend})
            }
            showRefresh: true
            refreshEnabled: !page.busy && !page.collectionActionPending
            onRefreshRequested: page.reload()
        }
        header: Column {
            width: list.width
            spacing: Theme.paddingSmall
            PageHeader {
                title: page.displayTitle || (page.kind === "album" ? qsTr("Album") : qsTr("Artist"))
                description: page.kind === "artist" ? page.sortOptions.filter(function(option) {
                    return option.key === page.sortOrder
                })[0].title : ""
            }
            Image {
                anchors.horizontalCenter: parent.horizontalCenter
                width: Theme.itemSizeLarge
                height: page.artworkUrl.length ? width : 0
                source: page.artworkUrl
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: page.subtitle
                visible: text.length > 0
                color: Theme.secondaryColor
                font.pixelSize: Theme.fontSizeSmall
                wrapMode: Text.Wrap
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width - 2 * Theme.horizontalPageMargin
                visible: page.kind === "artist"
                enabled: backend.ready
                text: qsTr("Section: %1").arg(page.sectionTitle(page.section)) + " ▾"
                onClicked: {
                    var options = []
                    for (var i = 0; i < page.sectionKeys.length; ++i) {
                        var key = page.sectionKeys[i]
                        options.push({key: key, title: page.sectionTitle(key)})
                    }
                    var chooser = pageStack.push(Qt.resolvedUrl("SectionChoicePage.qml"), {
                        backend: page.backend,
                        sections: options, currentSection: page.section
                    })
                    chooser.sectionChosen.connect(function(key) {
                        if (key !== page.section) {
                            page.section = key
                            page.reload()
                        }
                    })
                }
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: page.busy && rows.count > 0
                text: qsTr("%1 items loaded · Loading the rest… You can already play.").arg(rows.count)
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                running: page.busy || page.collectionActionPending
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
            SectionHeader { text: page.kind === "artist" ? page.sectionTitle(page.section) : qsTr("Songs") }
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
            property bool isSong: model.kind === "song"
            property var songData: ({videoId: model.videoId, title: model.title, subtitle: model.subtitle,
                                     thumbnail: model.thumbnail, duration: model.duration, album: model.album,
                                     albumId: model.albumId, artistLinksJson: model.artistLinksJson,
                                     likeStatus: model.likeStatus, playable: model.playable})
            enabled: !isSong || model.playable
            opacity: enabled ? 1 : Theme.opacityLow
            readonly property bool selectedSong: page.selectingSongs && page.selectedSongIndices.indexOf(index) >= 0
            highlighted: down || menuOpen || (page.selectingSongs ? selectedSong
                : isSong && model.videoId.length > 0 && backend.currentSong.videoId === model.videoId)
            menu: isSong && !page.selectingSongs ? trackMenu : null
            Component { id: trackMenu; TrackActions { backend: page.backend; song: row.songData } }
            onClicked: {
                if (page.selectingSongs) {
                    page.toggleSongSelection(index)
                } else if (isSong) {
                    if (backend.startQueue(page.selection, index, "", page.displayTitle)) {
                        backend.bindSource("content", page.request, page.busy)
                        pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: page.backend})
                    }
                } else {
                    pageStack.push(Qt.resolvedUrl("ContentPage.qml"), {
                        backend: page.backend, kind: model.kind, browseId: model.browseId, title: model.title
                    })
                }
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
                anchors.right: selectionMark.visible ? selectionMark.left : parent.right
                anchors.rightMargin: selectionMark.visible ? Theme.paddingMedium : Theme.horizontalPageMargin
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
            if (!page.collectionControlsUpdated)
                page.collectionControls = result.artistSubscription || result.albumLibrary || null
            page.subtitle = result.subtitle + (result.year ? " · " + result.year : "")
            page.loaded = true
            page.busy = result.more === true
            if (page.kind === "artist" && !page.busy && result.sortOrders) {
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
            page.errorText = rows.count > 0 ? qsTr("Only part of the list was loaded. Use Refresh to try again.")
                : qsTr("Could not load this page. Check the connection and try Refresh.")
        }
    }
    onStatusChanged: {
        if (status === PageStatus.Active && !loaded && !busy && !errorText.length) reload()
        if (status === PageStatus.Deactivating) cancelPending()
    }
    Component.onDestruction: cancelPending()
}
