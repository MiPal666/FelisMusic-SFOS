import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    objectName: "felismusic-navigation"
    property var backend
    property string currentDestination: ""
    allowedOrientations: Orientation.All

    SilicaListView {
        id: list
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: player.top
        model: [{destination: "search", title: qsTr("Search")},
                {destination: "library", title: qsTr("Library")},
                {destination: "liked", title: qsTr("Liked Music")},
                {destination: "history", title: qsTr("History")},
                {destination: "mixes", title: qsTr("Mixes for you")},
                {destination: "queue", title: qsTr("Queue")}]
        header: PageHeader { title: qsTr("Go to") }
        delegate: BackgroundItem {
            id: row
            width: list.width
            height: Theme.itemSizeMedium
            enabled: modelData.destination === "library"
                  || (modelData.destination === "queue" ? backend.queue.count > 0
                      : backend.ready && !backend.accountBusy
                        && (["liked", "history", "mixes"].indexOf(modelData.destination) < 0 || backend.accountName.length > 0))
            highlighted: down || modelData.destination === page.currentDestination
            opacity: enabled ? 1 : Theme.opacityLow
            onClicked: backend.navigateRequested(modelData.destination)
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                anchors.verticalCenter: parent.verticalCenter
                text: modelData.title
                color: row.highlighted ? Theme.highlightColor : Theme.primaryColor
                truncationMode: TruncationMode.Fade
            }
        }
        VerticalScrollDecorator { }
    }
    PlaybackBar { id: player; width: parent.width; anchors.bottom: parent.bottom; backend: page.backend }
}
