import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    property var backend
    property string selectedId: ""
    readonly property var saveState: backend.playlistSave
    readonly property bool creating: backend.playlistCreation.pending === true && !!backend.playlistCreation.videoIds
    readonly property bool editing: backend.canRateSongs && !saveState.pending && !saveState.locked && !creating
    allowedOrientations: Orientation.All

    function statusText() {
        switch (saveState.outcome) {
        case "targets_error": return qsTr("Could not load your playlists.")
        case "read_error": return qsTr("Could not read the playlist. Try again.")
        case "not_owned": return qsTr("You can no longer edit this playlist.")
        case "duplicate": return saveState.collection ? qsTr("All selected songs are already in the playlist.")
            : qsTr("This song is already in the playlist.")
        case "verified": return !saveState.collection ? qsTr("Song added to the playlist.")
            : saveState.added === undefined ? qsTr("Playlist contents verified.")
            : qsTr("Added: %1. Skipped duplicates: %2.").arg(saveState.added).arg(saveState.skipped)
        case "acknowledged": return qsTr("YouTube Music accepted the addition. The playlist contents could not yet be verified.")
        case "uncertain": return qsTr("Could not confirm the addition. Check the playlist before trying again.")
        case "created": return saveState.collection ? qsTr("Playlist created with the selected songs.")
            : qsTr("Playlist created with the selected song.")
        case "created_acknowledged": return qsTr("Playlist created. Its contents could not yet be verified.")
        default: return saveState.message || ""
        }
    }

    SilicaListView {
        BrowseMenu { backend: page.backend }
        id: list
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: controls.top
        model: page.saveState.targets || []
        clip: true
        header: Column {
            width: list.width
            spacing: Theme.paddingLarge
            PageHeader {
                title: qsTr("Add to playlist")
                description: page.saveState.title || ""
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("New playlist…")
                enabled: page.editing && !!page.saveState.videoIds && !backend.playlistCreation.pending
                onClicked: {
                    if (backend.beginPlaylistCreation(true)) {
                        page.selectedId = ""
                        pageStack.push(Qt.resolvedUrl("CreatePlaylistPage.qml"), {
                            backend: page.backend, sourcePage: pageStack.previousPage(page)
                        })
                    }
                }
            }
            ListCount {
                kind: "playlists"
                count: list.count
                partial: page.saveState.pending || page.saveState.outcome === "targets_error"
                visible: list.count > 0 || page.saveState.outcome === "targets"
            }
            Item { width: parent.width; height: Theme.paddingSmall }
        }
        delegate: BackgroundItem {
            id: row
            width: list.width
            enabled: page.editing
            highlighted: down || modelData.playlistId === page.selectedId
            onClicked: page.selectedId = modelData.playlistId
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                anchors.verticalCenter: parent.verticalCenter
                text: modelData.title || qsTr("Untitled playlist")
                color: row.highlighted ? Theme.highlightColor : Theme.primaryColor
                truncationMode: TruncationMode.Fade
            }
        }
        ViewPlaceholder {
            enabled: !page.saveState.pending && page.saveState.outcome === "targets" && list.count === 0
            text: qsTr("No playlists you own.")
        }
        VerticalScrollDecorator { }
    }

    Column {
        id: controls
        width: parent.width
        anchors.bottom: parent.bottom
        spacing: Theme.paddingSmall
        TextSwitch {
            id: duplicates
            text: qsTr("Allow duplicates")
            visible: list.count > 0
            enabled: page.editing
        }
        Button {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: list.count > 0 || !!page.saveState.minimum
            enabled: backend.canRateSongs && !page.saveState.pending
                && (!!page.saveState.minimum || (page.editing && !!page.selectedId))
            text: page.saveState.minimum ? qsTr("Check playlist again")
                : page.saveState.collection ? qsTr("Add songs") : qsTr("Add song")
            onClicked: backend.savePlaylistSongs(page.saveState.minimum ? page.saveState.playlistId : page.selectedId,
                                                duplicates.checked, !!page.saveState.minimum)
        }
        BusyIndicator {
            anchors.horizontalCenter: parent.horizontalCenter
            running: page.saveState.pending === true || page.creating
            visible: running
            size: BusyIndicatorSize.Small
        }
        Label {
            x: Theme.horizontalPageMargin
            width: parent.width - 2 * x
            text: page.statusText()
            visible: text.length > 0
            wrapMode: Text.Wrap
            color: Theme.highlightColor
        }
        Item { width: parent.width; height: Theme.paddingMedium }
    }
}
