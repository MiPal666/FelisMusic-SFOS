import QtQuick 2.6
import Sailfish.Silica 1.0

Row {
    id: modes
    property var backend
    height: Theme.itemSizeMedium

    BackgroundItem {
        width: modes.width / 2
        height: modes.height
        highlighted: down || backend.shuffleEnabled
        onClicked: backend.setShuffleEnabled(!backend.shuffleEnabled)
        Icon {
            id: shuffleIcon
            x: Theme.horizontalPageMargin
            anchors.verticalCenter: parent.verticalCenter
            source: "image://theme/icon-m-shuffle"
            color: backend.shuffleEnabled ? Theme.highlightColor : Theme.secondaryColor
        }
        Label {
            anchors.left: shuffleIcon.right
            anchors.leftMargin: Theme.paddingSmall
            anchors.right: parent.right
            anchors.rightMargin: Theme.paddingSmall
            anchors.verticalCenter: parent.verticalCenter
            text: qsTr("Shuffle")
            font.pixelSize: Theme.fontSizeSmall
            color: backend.shuffleEnabled ? Theme.highlightColor : Theme.secondaryColor
            truncationMode: TruncationMode.Fade
        }
    }
    BackgroundItem {
        width: modes.width / 2
        height: modes.height
        highlighted: down || backend.repeatMode !== 0
        onClicked: backend.setRepeatMode((backend.repeatMode + 1) % 3)
        Icon {
            id: repeatIcon
            x: Theme.paddingSmall
            anchors.verticalCenter: parent.verticalCenter
            source: backend.repeatMode === 2 ? "image://theme/icon-m-repeat-single" : "image://theme/icon-m-repeat"
            color: backend.repeatMode !== 0 ? Theme.highlightColor : Theme.secondaryColor
        }
        Label {
            anchors.left: repeatIcon.right
            anchors.leftMargin: Theme.paddingSmall
            anchors.right: parent.right
            anchors.rightMargin: Theme.horizontalPageMargin
            anchors.verticalCenter: parent.verticalCenter
            text: backend.repeatMode === 0 ? qsTr("Repeat off") : (backend.repeatMode === 1 ? qsTr("Repeat queue") : qsTr("Repeat song"))
            font.pixelSize: Theme.fontSizeSmall
            color: backend.repeatMode !== 0 ? Theme.highlightColor : Theme.secondaryColor
            truncationMode: TruncationMode.Fade
        }
    }
}
