import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    objectName: "felismusic-queue"
    property var backend
    allowedOrientations: Orientation.All

    function showCurrent() {
        if (backend.queueViewIndex >= 0)
            list.positionViewAtIndex(backend.queueViewIndex, ListView.Contain)
    }

    SilicaListView {
        id: list
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: transport.top
        clip: true
        model: backend.queue
        currentIndex: backend.queueViewIndex
        BrowseMenu {
            backend: page.backend
            currentDestination: "queue"
            showClearQueue: true
        }
        header: Column {
            width: list.width
            PageHeader {
                title: qsTr("Queue")
                description: backend.mixBusy ? qsTr("Creating mix…")
                           : backend.waitingForRadio ? qsTr("Waiting for recommendations…")
                           : backend.waitingForSource ? qsTr("Waiting for the rest of the list…")
                           : backend.sourceLoading && (!backend.sourceDynamic || backend.sourceFetching) ? qsTr("%1 items loaded · Loading the rest…").arg(backend.queue.count)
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
            SectionHeader {
                text: backend.queueViewIndex >= 0 ? qsTr("%1 / %2").arg(backend.queueViewIndex + 1).arg(backend.queue.count) : ""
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
            highlighted: down || menuOpen || backend.queueIndex === model.sourceIndex
            property var songData: ({videoId: model.videoId, title: model.title,
                                     subtitle: model.subtitle, thumbnail: model.thumbnail,
                                     duration: model.duration, album: model.album,
                                     likeStatus: model.likeStatus, albumId: model.albumId,
                                     artistLinksJson: model.artistLinksJson, playable: model.playable})
            menu: Component {
                TrackActions {
                    backend: page.backend
                    song: songItem.songData
                    sourceIndex: model.sourceIndex
                    fromQueue: true
                }
            }
            onClicked: {
                if (model.playable)
                    backend.playQueueIndex(model.sourceIndex)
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
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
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
            text: backend.errorMessage || backend.sourceMessage || backend.radioMessage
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
        target: backend
        onQueueViewIndexChanged: {
            if (page.status === PageStatus.Active)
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
}
