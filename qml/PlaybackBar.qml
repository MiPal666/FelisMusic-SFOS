import QtQuick 2.6
import Sailfish.Silica 1.0

Item {
    id: bar
    property var backend
    height: visible ? Theme.itemSizeMedium : 0
    visible: !!backend.currentSong.title

    BackgroundItem {
        anchors.left: parent.left
        anchors.right: controls.left
        height: parent.height
        onClicked: backend.navigateRequested("queue")
        Column {
            x: Theme.horizontalPageMargin
            width: parent.width - x - Theme.paddingSmall
            anchors.verticalCenter: parent.verticalCenter
            Label {
                width: parent.width
                text: backend.preparing ? qsTr("Preparing audio…") : (backend.currentSong.title || "")
                font.pixelSize: Theme.fontSizeSmall
                truncationMode: TruncationMode.Fade
                color: Theme.highlightColor
            }
            Label {
                width: parent.width
                text: qsTr("Queue · %1 / %2").arg(backend.queueViewIndex + 1).arg(backend.queue.count)
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
            }
        }
    }
    Row {
        id: controls
        anchors.right: parent.right
        anchors.rightMargin: Theme.horizontalPageMargin
        anchors.verticalCenter: parent.verticalCenter
        SoundButton { backend: bar.backend }
        IconButton {
            icon.source: (backend.playing || backend.waitingForRadio || backend.waitingForSource) ? "image://theme/icon-m-pause" : "image://theme/icon-m-play"
            enabled: backend.ready && !backend.preparing && !backend.outputBusy
            onClicked: backend.togglePlayback()
        }
        IconButton {
            icon.source: "image://theme/icon-m-next"
            enabled: backend.ready && backend.canNext
            onClicked: backend.next()
        }
        IconButton {
            icon.source: "image://theme/icon-m-stop"
            onClicked: backend.stop()
        }
    }
}
