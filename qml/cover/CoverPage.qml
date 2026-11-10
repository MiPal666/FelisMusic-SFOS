import QtQuick 2.6
import Sailfish.Silica 1.0

CoverBackground {
    property var backend
    Column {
        anchors.centerIn: parent
        width: parent.width - 2 * Theme.paddingMedium
        spacing: Theme.paddingMedium
        Label {
            width: parent.width
            text: "FelisMusic"
            horizontalAlignment: Text.AlignHCenter
            color: Theme.highlightColor
        }
        Label {
            width: parent.width
            text: backend.currentSong.title || qsTr("Search and play")
            horizontalAlignment: Text.AlignHCenter
            font.pixelSize: Theme.fontSizeSmall
            wrapMode: Text.Wrap
            maximumLineCount: 3
        }
    }
    CoverActionList {
        enabled: backend.ready && !!backend.currentSong.videoId && !backend.preparing
        CoverAction {
            iconSource: (backend.playing || backend.waitingForRadio || backend.waitingForSource) ? "image://theme/icon-cover-pause" : "image://theme/icon-cover-play"
            onTriggered: backend.togglePlayback()
        }
        CoverAction {
            iconSource: "image://theme/icon-cover-cancel"
            onTriggered: backend.stop()
        }
    }
}
