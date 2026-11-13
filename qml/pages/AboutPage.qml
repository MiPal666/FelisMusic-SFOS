import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    objectName: "felismusic-about"
    property var backend
    allowedOrientations: Orientation.All
    SilicaFlickable {
        anchors.fill: parent
        contentHeight: content.height
        BrowseMenu { backend: page.backend; currentDestination: "about" }
        Column {
            id: content
            width: parent.width
            spacing: Theme.paddingLarge
            PageHeader { title: qsTr("About") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: "FelisMusic " + fcmVersion
                wrapMode: Text.Wrap
                color: Theme.highlightColor
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("YouTube Music player for Sailfish OS")
                wrapMode: Text.Wrap
            }
            DetailItem { label: qsTr("License"); value: "GPL-3.0-or-later" }
        }
        VerticalScrollDecorator { }
    }
}
