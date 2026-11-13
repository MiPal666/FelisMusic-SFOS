import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    property var backend
    property var artists: []
    allowedOrientations: Orientation.All
    SilicaListView {
        id: list
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: player.top
        model: page.artists
        header: Column {
            width: list.width
            PageHeader { title: qsTr("Choose artist") }
            ListCount { kind: "artists"; count: page.artists.length }
        }
        BrowseMenu {
            backend: page.backend
        }
        delegate: BackgroundItem {
            width: list.width
            onClicked: pageStack.replace(Qt.resolvedUrl("ContentPage.qml"), {
                backend: page.backend, kind: modelData.id.indexOf("FEmusic_library_privately_owned_artist") === 0 ? "upload_artist" : "artist", browseId: modelData.id, title: modelData.name
            })
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                anchors.verticalCenter: parent.verticalCenter
                text: modelData.name || qsTr("Artist")
                truncationMode: TruncationMode.Fade
            }
        }
        VerticalScrollDecorator { }
    }
    PlaybackBar { id: player; width: parent.width; anchors.bottom: parent.bottom; backend: page.backend }
}
