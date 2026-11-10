import QtQuick 2.6
import Sailfish.Silica 1.0

Row {
    id: heading
    property alias text: title.text
    property alias color: title.color
    property bool liked: false
    spacing: Theme.paddingSmall

    Label {
        id: title
        width: Math.min(implicitWidth, Math.max(0, heading.width
                        - (heart.visible ? heart.implicitWidth + heading.spacing : 0)))
        truncationMode: TruncationMode.Fade
    }
    Label {
        id: heart
        anchors.verticalCenter: title.verticalCenter
        visible: heading.liked
        text: "♥"
        font.pixelSize: Theme.fontSizeExtraSmall
        color: Theme.highlightColor
    }
}
