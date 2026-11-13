import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."
import "../SearchOptions.js" as SearchOptions
import "../Summary.js" as Summary

Page {
    id: page
    PageWatermark { }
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
            CollectionSummary {
                header: Summary.metadata(page.information)
                songs: ["album", "upload_album", "playlist"].indexOf(page.information.kind) >= 0
                text: page.information.summaryText || Summary.text(header, null, false, songs, false)
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: page.information.description || Summary.metadata(page.information).description || ""
                textFormat: Text.PlainText
                visible: text.length > 0
                wrapMode: Text.Wrap
                color: Theme.secondaryColor
                font.pixelSize: Theme.fontSizeSmall
            }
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
