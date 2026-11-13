import QtQuick 2.6
import Sailfish.Silica 1.0

BackgroundItem {
    id: button
    width: Theme.itemSizeSmall
    height: Theme.itemSizeSmall
    Accessible.name: qsTr("More actions")
    Row {
        anchors.centerIn: parent
        spacing: Theme.paddingSmall / 2
        Repeater {
            model: 3
            Rectangle {
                width: Math.max(3, Theme.iconSizeSmall / 7)
                height: width
                radius: width / 2
                color: button.down ? Theme.highlightColor : Theme.primaryColor
            }
        }
    }
}
