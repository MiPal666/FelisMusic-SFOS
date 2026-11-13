import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    property var backend
    property var sourcePage
    readonly property bool editing: backend.canRateSongs
        && !backend.playlistCreation.pending && !backend.playlistCreation.locked
    allowedOrientations: Orientation.All

    SilicaFlickable {
        BrowseMenu { backend: page.backend }
        anchors.fill: parent
        contentHeight: form.height + Theme.paddingLarge

        Column {
            id: form
            width: parent.width
            spacing: Theme.paddingMedium

            PageHeader {
                title: qsTr("New playlist")
                description: backend.playlistCreation.songTitle || ""
            }
            TextField {
                id: nameField
                width: parent.width
                enabled: page.editing
                label: qsTr("Playlist name")
                placeholderText: label
                errorHighlight: /[<>]/.test(text)
            }
            ComboBox {
                id: visibilityBox
                width: parent.width
                enabled: page.editing
                label: qsTr("Visibility")
                currentIndex: 0
                menu: ContextMenu {
                    MenuItem { text: qsTr("Private") }
                    MenuItem { text: qsTr("Unlisted") }
                    MenuItem { text: qsTr("Public") }
                }
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Create playlist")
                enabled: page.editing && nameField.text.trim().length > 0
                    && !nameField.errorHighlight && visibilityBox.currentIndex >= 0
                onClicked: {
                    nameField.focus = false
                    backend.createPlaylist(nameField.text, ["PRIVATE", "UNLISTED", "PUBLIC"][visibilityBox.currentIndex])
                }
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                running: backend.playlistCreation.pending === true
                visible: running
                size: BusyIndicatorSize.Small
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: nameField.errorHighlight ? qsTr("Use a name without < or >.") : (backend.playlistCreation.message || "")
                visible: text.length > 0
                wrapMode: Text.Wrap
                color: Theme.highlightColor
            }
        }
        VerticalScrollDecorator { }
    }

    Connections {
        target: backend
        onPlaylistCreationChanged: {
            var result = backend.playlistCreation
            if (!result.completed || pageStack.currentPage !== page)
                return
            if (result.playlist && page.sourcePage) {
                pageStack.replaceAbove(page.sourcePage, Qt.resolvedUrl("PlaylistPage.qml"), {
                    backend: page.backend, playlistId: result.playlist.playlistId, title: result.playlist.title,
                    expectedSongs: result.expectedSongs
                })
            } else {
                pageStack.pop()
            }
        }
    }
}
