import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    objectName: "felismusic-queue"
    DelayedAction { id: destructiveAction; owner: page }
    property var backend
    property bool selectingSongs: false
    property var selectedSongIndices: []
    property int selectionSaveRequest: -1
    readonly property bool currentRatingTarget: backend.ratingAction.videoId === backend.currentSong.videoId
    readonly property var currentRatingLookup: backend.ratingLookups[backend.currentSong.videoId] || ({})
    readonly property string ratingMessage: currentRatingTarget && backend.ratingAction.failed
        ? qsTr("Could not save the rating.")
        : backend.ratingFor(backend.currentSong) === "UNKNOWN" && currentRatingLookup.failed
            ? qsTr("Could not check the rating. Open song information to try again.") : ""

    readonly property bool selectionActionsReady: backend.canRateSongs && !backend.mixBusy && backend.queue.count > 0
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
        for (var i = 0; i < backend.queue.count; ++i) {
            if (backend.queue.get(i).playable)
                indices.push(i)
        }
        selectionSaveRequest = -1
        selectedSongIndices = indices
    }

    function selectedSongs() {
        if (!selectingSongs || !selectionActionsReady)
            return []
        var songs = []
        for (var i = 0; i < backend.queue.count; ++i) {
            if (selectedSongIndices.indexOf(i) >= 0)
                songs.push(backend.queue.get(i))
        }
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

    onSelectionActionsReadyChanged: {
        if (!selectionActionsReady)
            clearSongSelection()
    }

    function confirmQueueAction(index) {
        var snapshot = backend._queueSnapshot
        destructiveAction.run(index < 0 ? qsTr("Clearing queue") : qsTr("Removing song from queue"), function() {
            // A changed source must never remove a different occurrence.
            if (snapshot !== backend._queueSnapshot)
                return
            if (index < 0)
                backend.clearQueue()
            else
                backend.removeQueueItem(index)
        })
    }

    function showCurrent() {
        if (!selectingSongs && backend.queueViewIndex >= 0)
            list.positionViewAtIndex(backend.queueViewIndex, ListView.Contain)
    }

    SilicaListView {
        id: list
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: selectionBar.top
        clip: true
        model: backend.queue
        currentIndex: page.selectingSongs ? -1 : backend.queueViewIndex
        BrowseMenu {
            backend: page.backend
            currentDestination: "queue"
            showClearQueue: true
            onClearQueueRequested: page.confirmQueueAction(-1)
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
        }
        header: StableListHeader {
            active: page.status === PageStatus.Active
            view: list
            width: list.width
            PageHeader {
                title: qsTr("Queue")
                description: backend.mixBusy ? qsTr("Creating mix…")
                           : backend.waitingForRadio ? qsTr("Waiting for recommendations…")
                           : backend.waitingForSource ? qsTr("Waiting for the rest of the list…")
                           : backend.sourceLoading && (!backend.sourceDynamic || backend.sourceFetching) ? qsTr("Loading the rest…")
                           : backend.refillBusy ? qsTr("Loading more recommendations…") : backend.queueTitle
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: backend.currentSong.title || ""
                wrapMode: Text.Wrap
                color: Theme.highlightColor
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: backend.currentSong.subtitle || ""
                font.pixelSize: Theme.fontSizeSmall
                truncationMode: TruncationMode.Fade
                color: Theme.secondaryColor
            }
            ListCount {
                kind: "songs"
                sourceModel: backend.queue
                partial: backend.sourceLoading && !backend.sourceDynamic
            }
            SectionHeader {
                text: backend.queueViewIndex >= 0 ? qsTr("%1 / %2").arg(backend.queueViewIndex + 1).arg(backend.queue.count) : ""
            }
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
            enabled: backend.queue.count === 0
            text: qsTr("The queue is empty.")
        }
        delegate: ListItem {
            id: songItem
            width: list.width
            contentHeight: Theme.itemSizeMedium + Theme.paddingSmall
            opacity: model.playable ? 1 : Theme.opacityLow
            readonly property bool selectedSong: page.selectingSongs && page.selectedSongIndices.indexOf(index) >= 0
            highlighted: down || menuOpen || (page.selectingSongs ? selectedSong : backend.queueIndex === model.sourceIndex)
            property var songData: ({kind: model.kind || "song", videoId: model.videoId, title: model.title,
                                     subtitle: model.subtitle, thumbnail: model.thumbnail, originJson: model.originJson,
                                     duration: model.duration, album: model.album,
                                     likeStatus: model.likeStatus, albumId: model.albumId,
                                     artistLinksJson: model.artistLinksJson, playable: model.playable})
            menu: page.selectingSongs ? null : songMenu
            Component {
                id: songMenu
                TrackActions {
                    backend: page.backend
                    song: songItem.songData
                    sourceIndex: model.sourceIndex
                    fromQueue: true
                    onQueueRemovalRequested: page.confirmQueueAction(index)
                }
            }
            onClicked: {
                if (page.selectingSongs && model.playable)
                    page.toggleSongSelection(index)
                else if (!page.selectingSongs && model.playable)
                    backend.playQueueIndex(model.sourceIndex)
            }
            MoreButton {
                id: rowMore
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                visible: !page.selectingSongs && !!songItem.menu
                onClicked: songItem.openMenu()
            }
            Label {
                id: selectionMark
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                visible: page.selectingSongs && model.playable
                text: songItem.selectedSong ? "✓" : "○"
                color: songItem.selectedSong ? Theme.highlightColor : Theme.secondaryColor
            }
            Rectangle {
                id: artworkFrame
                x: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                width: Theme.itemSizeSmall
                height: width
                color: Theme.rgba(Theme.secondaryColor, 0.1)
                Icon {
                    anchors.centerIn: parent
                    source: "image://theme/icon-m-music"
                    visible: artwork.status !== Image.Ready
                }
                Image {
                    id: artwork
                    anchors.fill: parent
                    source: model.thumbnail
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                }
            }
            Column {
                anchors.left: artworkFrame.right
                anchors.leftMargin: Theme.paddingMedium
                anchors.right: selectionMark.visible ? selectionMark.left : rowMore.visible ? rowMore.left : parent.right
                anchors.rightMargin: selectionMark.visible || rowMore.visible ? Theme.paddingMedium : Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                SongTitle {
                    width: parent.width
                    text: (index + 1) + ". " + (model.title || (model.playable ? qsTr("Untitled song") : qsTr("Unavailable song")))
                    color: songItem.highlighted ? Theme.highlightColor : Theme.primaryColor
                    liked: backend.ratingFor(songItem.songData) === "LIKE"
                }
                Label {
                    width: parent.width
                    text: backend.queueRemovalPending && backend.queueIndex === model.sourceIndex
                        ? qsTr("Will be removed after playback")
                        : model.playable ? model.subtitle + (model.duration ? " · " + model.duration : "")
                        : qsTr("Unavailable song")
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
        anchors.bottom: transport.top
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
    Column {
        id: transport
        width: parent.width
        anchors.bottom: parent.bottom
        PlaybackModes {
            width: parent.width
            backend: page.backend
        }
        TransportControls {
            anchors.horizontalCenter: parent.horizontalCenter
            backend: page.backend
        }
        Slider {
            width: parent.width
            enabled: backend.hasSource && backend.seekable
            minimumValue: 0
            maximumValue: Math.max(1, backend.duration)
            value: backend.position
            valueText: backend.timestamp(value)
            label: backend.timestamp(backend.position) + " / " + backend.timestamp(backend.duration)
            onReleased: {
                backend.seek(value)
                value = Qt.binding(function() { return backend.position })
            }
        }
        BusyIndicator {
            anchors.horizontalCenter: parent.horizontalCenter
            running: backend.preparing || backend.mixBusy || backend.refillBusy
                     || (backend.waitingForRadio && !backend.radioMessage.length)
                     || (backend.waitingForSource && !backend.sourceRetryAvailable) || backend.sourceFetching
            visible: running
            size: BusyIndicatorSize.Small
        }
        Label {
            x: Theme.horizontalPageMargin
            width: parent.width - 2 * x
            visible: text.length > 0
            text: backend.errorMessage || page.ratingMessage || backend.sourceMessage || backend.radioMessage
            color: Theme.highlightColor
            font.pixelSize: Theme.fontSizeSmall
            wrapMode: Text.Wrap
        }
        Button {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: backend.canRetryMix
            enabled: backend.ready
            text: qsTr("Retry loading more songs")
            onClicked: backend.retryMixContinuation()
        }
    }
    Connections {
        target: backend.queue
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
        onQueueViewIndexChanged: {
            if (page.status === PageStatus.Active && !page.selectingSongs)
                followCurrent.restart()
        }
    }
    Timer {
        id: followCurrent
        interval: 0
        onTriggered: page.showCurrent()
    }
    onStatusChanged: {
        if (status === PageStatus.Deactivating && backend.mixBusy)
            backend.cancelMix()
        if (status === PageStatus.Active)
            showCurrent()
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
