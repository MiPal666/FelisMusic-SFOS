import QtQuick 2.6
import Sailfish.Silica 1.0

Row {
    property var backend
    spacing: Theme.paddingMedium
    IconButton {
        icon.source: "image://theme/icon-m-previous"
        enabled: backend.ready && backend.queueIndex >= 0
        onClicked: backend.previous()
    }
    IconButton {
        icon.source: (backend.playing || backend.waitingForRadio || backend.waitingForSource) ? "image://theme/icon-m-pause" : "image://theme/icon-m-play"
        enabled: backend.ready && backend.queueIndex >= 0 && !backend.preparing
        onClicked: backend.togglePlayback()
    }
    IconButton {
        icon.source: "image://theme/icon-m-next"
        enabled: backend.ready && backend.canNext
        onClicked: backend.next()
    }
    IconButton {
        icon.source: "image://theme/icon-m-stop"
        enabled: backend.ready && backend.queueIndex >= 0
        onClicked: backend.stop()
    }
}
