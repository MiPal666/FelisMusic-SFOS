import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."
import "../SearchOptions.js" as SearchOptions

Page {
    id: page
    property var backend
    property var information: ({})
    allowedOrientations: Orientation.All
    SilicaFlickable {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: player.top
        contentHeight: content.height
        BrowseMenu {
            publicLink: backend.publicLink(page.information)
            backend: page.backend
        }
        Column {
            id: content
            width: parent.width
            spacing: Theme.paddingLarge
            PageHeader { title: qsTr("Information") }
            Image {
                anchors.horizontalCenter: parent.horizontalCenter
                width: Theme.itemSizeHuge
                height: source.toString().length ? width : 0
                source: page.information.thumbnail || ""
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
            }
            DetailItem { label: qsTr("Title"); value: page.information.title || "" }
            DetailItem { label: qsTr("Type"); value: SearchOptions.typeTitle(page.information.kind || "") }
            DetailItem { label: qsTr("Artist / author"); value: page.information.subtitle || "" }
            DetailItem { visible: !!page.information.year; label: qsTr("Year"); value: page.information.year || "" }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Open")
                enabled: backend.ready
                onClicked: backend.openResultRequested(page.information)
            }
        }
        VerticalScrollDecorator { }
    }
    PlaybackBar { id: player; width: parent.width; anchors.bottom: parent.bottom; backend: page.backend }
}
