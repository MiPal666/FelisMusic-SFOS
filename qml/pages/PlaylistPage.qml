import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    property bool originReuse: false
    property int request: -1
    DelayedAction { id: destructiveAction; owner: page }
    property var originTarget: null
    property var backend
    property string playlistId
    property string title
    property var expectedSongs: null
    property bool tracksDirty: false
    property bool selectingSongs: false
    property var selectedSongIndices: []
    property int selectionSaveRequest: -1
    readonly property bool finitePlaylist: !/^(VL)?RD/.test(playlistId)
    readonly property var libraryControls: request === backend._playlistRequest && backend.canRateSongs
        ? backend.playlistLibraryControls : null
    readonly property bool canEdit: request === backend._playlistRequest && backend.canRateSongs && !!backend.playlistEditor
    readonly property var removal: backend.playlistRemove.playlistId === playlistId.replace(/^VL/, "")
        ? backend.playlistRemove : ({})
    readonly property var moveState: backend.playlistMove.playlistId === playlistId.replace(/^VL/, "")
        ? backend.playlistMove : ({})
    readonly property bool collectionReady: finitePlaylist && request === backend._playlistRequest
        && backend.ready && backend.playlistLoaded && !backend.playlistBusy && !backend.playlistHasMore
        && !backend.playlistError.length && !backend.mixBusy
        && backend.playlistSnapshot().some(function(song) { return song.playable })
    // A pending removal locks actions, not the occurrence selection itself.
    readonly property bool selectionReady: request === backend._playlistRequest && backend.canRateSongs
        && backend.playlistLoaded && !backend.mixBusy
        && (finitePlaylist ? !backend.playlistBusy && !backend.playlistHasMore && !backend.playlistError.length
                           : backend.playlistDynamic)
        && backend.playlistSnapshot().some(function(song) { return song.playable })
        && !moveState.pending && !backend.playlistDelete.pending
    readonly property bool selectionActionsReady: selectionReady && !removal.pending && !removeRemorse.active
    readonly property var selectedRemovalItems: canEdit && selectedSongIndices.length > 1
        ? selectedSongs().map(function(song) { return {videoId: song.playlistVideoId, setVideoId: song.setVideoId} })
        : []
    readonly property bool showCreationHint: !!expectedSongs && request === backend._playlistRequest
        && backend.playlistLoaded && !backend.playlistBusy && !backend.playlistError.length
        && !hasExpectedSongs()
    allowedOrientations: Orientation.All

    RemorsePopup { id: removeRemorse }

    SourceFocus {
        id: sourceFocus
        backend: page.backend
        target: page.originTarget
        context: page.originContext()
        listView: list
        items: backend.playlistSnapshot()
        revision: backend.playlistSongs.count
        active: page.status === PageStatus.Active && page.request === backend._playlistRequest
            && backend._playlistLibraryId === page.playlistId.replace(/^VL/, "")
        loaded: backend.playlistLoaded
        loading: backend.playlistBusy
        hasMore: backend.playlistHasMore
        failed: !!backend.playlistError.length
    }

    function originContext() {
        return {destination: "playlist", playlistId: playlistId, title: title || backend.playlistTitle, generated: !finitePlaylist}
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
        var songs = backend.playlistSnapshot()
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
        var source = backend.playlistSnapshot()
        var songs = []
        for (var i = 0; i < source.length; ++i)
            if (selectedSongIndices.indexOf(i) >= 0)
                songs.push(backend.sourceSong(source[i], originContext(), i))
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

    onSelectionReadyChanged: {
        if (!selectionReady && selectingSongs)
            clearSongSelection()
    }

    function hasExpectedSongs() {
        var counts = {}
        var songs = backend.playlistSnapshot()
        for (var i = 0; i < songs.length; ++i) {
            var id = "$" + songs[i].playlistVideoId
            counts[id] = (counts[id] || 0) + 1
        }
        return Object.keys(expectedSongs).every(function(id) { return counts["$" + id] >= expectedSongs[id] })
    }
    Timer {
        id: leaveDeleted
        interval: 0
        onTriggered: {
            if (pageStack.currentPage === page && backend.isPlaylistDeleted(page.playlistId))
                pageStack.pop()
        }
    }

    function confirmRemoval(items, message) {
        if (removeRemorse.active || !backend.canRemovePlaylistSongs(request, items))
            return
        var requestAtSelection = request
        var selection = selectedSongIndices
        removeRemorse.execute(message, function() {
            if (items.length === 1 || selection === selectedSongIndices)
                backend.removePlaylistSongs(requestAtSelection, items)
        })
    }

    SilicaListView {
        id: list
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: selectionBar.top
        clip: true
        model: backend.playlistSongs
        BrowseMenu {
            collectionInformation: page.selectingSongs ? null : ({kind: "playlist", playlistId: page.playlistId,
                title: backend.playlistTitle || page.title, thumbnail: backend.playlistHeader.thumbnail || "",
                summaryText: collectionSummary.text, description: backend.playlistEditor
                    ? backend.playlistEditor.description : backend.playlistHeader.description || ""})
            publicLink: page.selectingSongs ? "" : backend.publicLink({kind: "playlist", playlistId: page.playlistId})
            backend: page.backend
            showCollectionActions: page.finitePlaylist && !page.selectingSongs
            collectionReady: page.collectionReady
            showSaveCollection: page.finitePlaylist && backend.canRateSongs && !page.selectingSongs
            saveCollectionEnabled: page.collectionReady && !backend.playlistSave.pending
            showSelectSongs: backend.canRateSongs && !page.selectingSongs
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
            showSelectionRemove: page.selectingSongs && page.canEdit
            selectionRemoveEnabled: page.selectionActionsReady
                && backend.canRemovePlaylistSongs(page.request, page.selectedRemovalItems)
            onSelectionRemoveRequested: page.confirmRemoval(page.selectedRemovalItems,
                qsTr("Removing selected songs (%1)").arg(page.selectedRemovalItems.length))
            collectionMixId: page.playlistId
            libraryActionText: page.selectingSongs ? "" : page.canEdit ? qsTr("Edit playlist…") : page.libraryControls
                ? (page.libraryControls.inLibrary ? qsTr("Remove playlist from library") : qsTr("Add playlist to library")) : ""
            libraryActionEnabled: page.canEdit ? !backend.playlistBusy && !backend.playlistEdit.pending
                && !backend.playlistDelete.pending
                : !backend.playlistLibraryTarget.length
            showDeletePlaylist: page.canEdit && !page.selectingSongs
            deletePlaylistEnabled: !backend.playlistBusy && !backend.playlistHasMore && !backend.playlistError.length
                && !backend.playlistDelete.pending && !backend.playlistMove.pending && !backend.playlistRemove.pending
                && !backend.playlistEdit.pending && !removeRemorse.active
            onDeletePlaylistRequested: {
                if (backend.beginPlaylistDelete(page.request))
                    pageStack.push(Qt.resolvedUrl("DeletePlaylistPage.qml"), {
                        backend: page.backend, sourcePage: pageStack.previousPage(page)
                    })
            }
            onLibraryActionRequested: {
                if (page.canEdit) {
                    if (backend.beginPlaylistEdit(page.request))
                        pageStack.push(Qt.resolvedUrl("EditPlaylistPage.qml"), {backend: page.backend})
                } else {
                    var request = page.request
                    var controls = page.libraryControls
                    var apply = function() {
                        if (page.request === request && page.libraryControls === controls)
                            backend.changePlaylistLibrary(request)
                    }
                    if (controls && controls.inLibrary)
                        destructiveAction.run(qsTr("Removing playlist from library"), apply)
                    else
                        apply()
                }
            }
            onCollectionAction: {
                if (action === "save") {
                    if (page.collectionReady && backend.beginPlaylistSelection(backend.playlistSnapshot(), backend.playlistTitle, true))
                        pageStack.push(Qt.resolvedUrl("SavePlaylistPage.qml"), {backend: page.backend})
                } else if (page.collectionReady && backend.playCollectionAction(action, backend.playlistSnapshot(),
                        page.playlistId, backend.playlistTitle, page.playlistId, page.originContext()))
                    pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: backend})
            }
            showRefresh: true
            refreshEnabled: !backend.playlistBusy && !page.moveState.pending && !page.removal.pending && !removeRemorse.active
            onRefreshRequested: page.request = backend.loadPlaylist(page.playlistId, page.title)
        }
        header: StableListHeader {
            view: list
            width: list.width
            PageHeader { title: backend.playlistTitle || page.title || qsTr("Playlist") }
            CollectionSummary {
                id: collectionSummary
                header: backend.playlistHeader
                items: backend.playlistLoaded ? backend.playlistSnapshot() : null
                revision: backend.playlistSongs.count
                complete: backend.playlistLoaded && !backend.playlistHasMore && !backend.playlistBusy
                    && !backend.playlistError.length && !backend.playlistDynamic
                dynamic: backend.playlistDynamic
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: page.selectingSongs ? qsTr("Tap songs to select them. Actions are in the pull-down menu.")
                    : qsTr("Tap a song to play from here.")
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: backend.playlistBusy && backend.playlistSongs.count > 0
                text: qsTr("%1 items loaded · Loading the rest… You can already play.").arg(backend.playlistSongs.count)
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: backend.playlistDynamic && backend.playlistLoaded && !backend.playlistError.length
                text: backend.playlistHasMore
                    ? qsTr("This mix continues automatically as you listen.")
                    : qsTr("All available songs in this mix have been loaded.")
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                size: BusyIndicatorSize.Small
                running: backend.playlistBusy
                    || page.removal.pending === true
                    || page.moveState.pending === true
                    || backend.playlistLibraryTarget === page.playlistId.replace(/^VL/, "")
                visible: running
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: page.request === backend._playlistRequest && backend.playlistLibraryFailed
                    ? qsTr("Could not verify the playlist in your library. Use Refresh to check its status.")
                    : page.removal.outcome === "uncertain" ? qsTr("Could not confirm removal. Refresh the playlist to check its contents.")
                    : page.removal.outcome === "read_error" ? qsTr("Could not verify the playlist item or its ownership.")
                    : page.moveState.outcome === "uncertain" ? qsTr("Could not confirm the move. Refresh the playlist to check its order.")
                    : page.moveState.outcome === "read_error" ? qsTr("Could not verify the playlist order. Refresh and try again.")
                    : backend.playlistError || backend.errorMessage
                    || (page.showCreationHint ? qsTr("The playlist was created. Use Refresh to check its contents.") : "")
                visible: text.length > 0
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.highlightColor
            }
        }
        ViewPlaceholder {
            enabled: backend.playlistLoaded && !backend.playlistBusy && !backend.playlistError.length
                && list.count === 0 && !page.showCreationHint
            text: qsTr("This playlist is empty.")
        }
        delegate: ListItem {
            id: row
            width: list.width
            contentHeight: Theme.itemSizeMedium + Theme.paddingSmall
            enabled: model.playable || (!page.selectingSongs && (removable || movable))
            opacity: model.playable ? 1.0 : Theme.opacityLow
            readonly property bool removable: page.canEdit && !!model.playlistVideoId && !!model.setVideoId
            readonly property bool movable: page.canEdit && list.count > 1 && !!model.setVideoId
            readonly property int playlistIndex: index
            readonly property bool selectedSong: page.selectingSongs && page.selectedSongIndices.indexOf(index) >= 0
            highlighted: sourceFocus.highlightedIndex === index || down || menuOpen || (page.selectingSongs ? selectedSong : backend.queueSourceId === page.playlistId
                         ? backend.queueIndex === index
                         : (!!model.videoId && backend.currentSong.videoId === model.videoId))
            property var songData: ({kind: model.kind || "song", videoId: model.videoId, title: model.title,
                                     subtitle: model.subtitle, thumbnail: model.thumbnail,
                                     duration: model.duration, album: model.album,
                                     likeStatus: model.likeStatus, albumId: model.albumId,
                                     artistLinksJson: model.artistLinksJson, playable: model.playable,
                                     playlistVideoId: model.playlistVideoId, setVideoId: model.setVideoId})
            menu: page.selectingSongs ? null : songMenu
            Component {
                id: songMenu
                TrackActions {
                    backend: page.backend
                    song: backend.sourceSong(row.songData, page.originContext(), index)
                    canRemoveFromPlaylist: row.removable
                    playlistRemovalEnabled: !removeRemorse.active && !backend.playlistBusy && !backend.playlistRemove.pending
                        && !backend.playlistMove.pending && page.removal.outcome !== "uncertain"
                        && page.moveState.outcome !== "uncertain"
                    onPlaylistRemovalRequested: page.confirmRemoval(
                        [{videoId: model.playlistVideoId, setVideoId: model.setVideoId}], qsTr("Removing from playlist"))
                    canMoveInPlaylist: row.movable
                    playlistMoveUpEnabled: !removeRemorse.active && backend.canMovePlaylistSong(page.request, row.playlistIndex, -1)
                    playlistMoveDownEnabled: !removeRemorse.active && backend.canMovePlaylistSong(page.request, row.playlistIndex, 1)
                    onPlaylistMoveRequested: backend.movePlaylistSong(page.request, row.playlistIndex, direction)
                }
            }
            onClicked: {
                if (page.selectingSongs)
                    page.toggleSongSelection(index)
                else if (model.playable && backend.playPlaylist(index, page.playlistId))
                    pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: backend})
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
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
            }
            Column {
                anchors.left: artwork.right
                anchors.leftMargin: Theme.paddingMedium
                anchors.right: selectionMark.visible ? selectionMark.left : parent.right
                anchors.rightMargin: selectionMark.visible ? Theme.paddingMedium : Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                SongTitle {
                    width: parent.width
                    text: model.title || (model.playable ? qsTr("Untitled song") : qsTr("Unavailable song"))
                    color: row.highlighted ? Theme.highlightColor : Theme.primaryColor
                    liked: backend.ratingFor(row.songData) === "LIKE"
                }
                Label {
                    width: parent.width
                    text: model.playable ? model.subtitle + (model.duration ? " · " + model.duration : "") : qsTr("Unavailable song")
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
            onClicked: {
                if (removeRemorse.active)
                    removeRemorse.cancel()
                page.clearSongSelection()
            }
        }
    }
    PlaybackBar {
        id: player
        width: parent.width
        anchors.bottom: parent.bottom
        backend: page.backend
    }
    onStatusChanged: {
        if (status === PageStatus.Deactivating && removeRemorse.active)
            removeRemorse.cancel()
        if (status === PageStatus.Active && backend.isPlaylistDeleted(playlistId)) {
            leaveDeleted.restart()
        } else if (status === PageStatus.Active && request >= 0 && (tracksDirty || request !== backend._playlistRequest)) {
            tracksDirty = false
            request = backend.loadPlaylist(playlistId, title)
        }
    }
    Connections {
        target: backend.playlistSongs
        onModelReset: page.clearSongSelection()
        onRowsInserted: page.clearSongSelection()
        onRowsRemoved: page.clearSongSelection()
        onRowsMoved: page.clearSongSelection()
    }
    Connections {
        target: backend
        onPlaylistSaveChanged: {
            if (page.selectionSaveRequest === backend._playlistSaveRequest
                    && (backend.playlistSave.outcome === "verified" || backend.playlistSave.outcome === "created"))
                page.clearSongSelection()
        }
        onPlaylistDeleted: {
            if (page.status === PageStatus.Active && backend.isPlaylistDeleted(page.playlistId))
                leaveDeleted.restart()
        }
        onPlaylistItemsChanged: {
            if (page.playlistId.replace(/^VL/, "") !== playlistId)
                return
            if (page.status === PageStatus.Active)
                page.request = backend.loadPlaylist(page.playlistId, page.title)
            else
                page.tracksDirty = true
        }
        onPlaylistLoadedChanged: {
            if (page.expectedSongs && backend.playlistLoaded && page.request === backend._playlistRequest && page.hasExpectedSongs())
                page.expectedSongs = null
        }
    }
    Component.onCompleted: {
        if (originReuse && backend.playlistLoaded && backend._playlistLibraryId === playlistId.replace(/^VL/, "")) {
            request = backend._playlistRequest
            if (backend.sourceMatches("playlist", request)) backend.sourceViewClosed = false
        } else request = backend.loadPlaylist(playlistId, title)
    }
    Component.onDestruction: backend.closeBrowseView("playlist", request)
}
