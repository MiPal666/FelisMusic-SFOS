import QtQuick 2.6
import Sailfish.Silica 1.0

Row {
    id: transport
    property var backend
    readonly property real availableWidth: parent ? Math.max(0, parent.width - 2 * Theme.horizontalPageMargin) : 0
    readonly property real buttonWidth: Math.min(Theme.itemSizeMedium, Math.max(0, (availableWidth - 6 * spacing) / 7))
    readonly property real controlIconSize: Math.min(Theme.iconSizeMedium, buttonWidth)
    readonly property string rating: backend.ratingFor(backend.currentSong)
    readonly property bool ratingEnabled: backend.canRateSongs && !backend.ratingAction.pending
        && backend.queueIndex >= 0 && !!backend.currentSong.playable && rating !== "UNKNOWN"
    spacing: Math.min(Theme.paddingMedium, availableWidth / 42)

    SoundButton {
        id: soundButton
        objectName: "queue-sound"
        width: transport.buttonWidth
        icon.width: transport.controlIconSize
        icon.height: transport.controlIconSize
        icon.color: soundButton.pressed ? Theme.highlightColor : Theme.secondaryColor
        backend: transport.backend
    }
    IconButton {
        objectName: "queue-like"
        width: transport.buttonWidth
        icon.width: transport.controlIconSize
        icon.height: transport.controlIconSize
        icon.source: Qt.resolvedUrl("images/thumb-up.svg")
        icon.color: transport.rating === "LIKE" ? Theme.highlightColor : Theme.secondaryColor
        enabled: transport.ratingEnabled
        Accessible.name: transport.rating === "LIKE" ? qsTr("Clear rating") : qsTr("Like song")
        onClicked: backend.toggleCurrentSongRating("LIKE")
    }
    IconButton {
        objectName: "queue-previous"
        width: transport.buttonWidth
        icon.width: transport.controlIconSize
        icon.height: transport.controlIconSize
        icon.source: "image://theme/icon-m-previous"
        enabled: backend.ready && backend.queueIndex >= 0
        onClicked: backend.previous()
    }
    IconButton {
        objectName: "queue-play-pause"
        width: transport.buttonWidth
        icon.width: transport.controlIconSize
        icon.height: transport.controlIconSize
        icon.source: (backend.playing || backend.waitingForRadio || backend.waitingForSource) ? "image://theme/icon-m-pause" : "image://theme/icon-m-play"
        enabled: backend.ready && backend.queueIndex >= 0 && !backend.preparing && !backend.outputBusy
        onClicked: backend.togglePlayback()
    }
    IconButton {
        objectName: "queue-next"
        width: transport.buttonWidth
        icon.width: transport.controlIconSize
        icon.height: transport.controlIconSize
        icon.source: "image://theme/icon-m-next"
        enabled: backend.ready && backend.canNext
        onClicked: backend.next()
    }
    IconButton {
        objectName: "queue-stop"
        width: transport.buttonWidth
        icon.width: transport.controlIconSize
        icon.height: transport.controlIconSize
        icon.source: "image://theme/icon-m-stop"
        enabled: backend.ready && backend.queueIndex >= 0
        onClicked: backend.stop()
    }
    IconButton {
        objectName: "queue-dislike"
        width: transport.buttonWidth
        icon.width: transport.controlIconSize
        icon.height: transport.controlIconSize
        icon.source: Qt.resolvedUrl("images/thumb-down.svg")
        icon.color: transport.rating === "DISLIKE" ? Theme.highlightColor : Theme.secondaryColor
        enabled: transport.ratingEnabled
        Accessible.name: transport.rating === "DISLIKE" ? qsTr("Clear rating") : qsTr("Dislike song")
        onClicked: backend.toggleCurrentSongRating("DISLIKE")
    }
}
