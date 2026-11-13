import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    DelayedAction { id: destructiveAction; owner: page }
    property var backend
    property var sourcePage
    readonly property var deletion: backend.playlistDelete
    allowedOrientations: Orientation.All

    SilicaFlickable {
        BrowseMenu { backend: page.backend }
        anchors.fill: parent
        contentHeight: form.height + Theme.paddingLarge
        Column {
            id: form
            width: parent.width
            spacing: Theme.paddingLarge

            PageHeader {
                title: qsTr("Delete playlist")
                description: page.deletion.title || ""
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                wrapMode: Text.Wrap
                text: page.deletion.outcome === "uncertain"
                    ? qsTr("Deletion could not be confirmed. You can check again without repeating it.")
                    : page.deletion.outcome === "read_error"
                      ? qsTr("Could not verify the name or ownership. Return to the playlist and refresh it.")
                      : qsTr("This permanently deletes the playlist from YouTube Music.")
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: page.deletion.outcome === "uncertain" ? qsTr("Check again") : qsTr("Delete playlist")
                enabled: backend.canRateSongs && !page.deletion.pending
                    && (!page.deletion.outcome || page.deletion.outcome === "uncertain")
                onClicked: {
                    if (page.deletion.outcome === "uncertain") {
                        backend.confirmPlaylistDelete()
                        return
                    }
                    var target = page.deletion
                    destructiveAction.run(qsTr("Deleting playlist"), function() {
                        if (backend.playlistDelete === target)
                            backend.confirmPlaylistDelete()
                    })
                }
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                running: page.deletion.pending === true
                visible: running
                size: BusyIndicatorSize.Small
            }
        }
    }
    Connections {
        target: backend
        onPlaylistDeleteChanged: {
            if (page.deletion.outcome === "deleted" && pageStack.currentPage === page)
                pageStack.pop(page.sourcePage)
        }
    }
}
