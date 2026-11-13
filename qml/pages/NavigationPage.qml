import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."
import "../Navigation.js" as Navigation

Page {
    id: page
    PageWatermark { }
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
        model: Navigation.entries().concat([{destination: "library", title: qsTr("Library")}])
        header: PageHeader { title: qsTr("Go to") }
        delegate: BackgroundItem {
            id: row
            width: list.width
            height: Theme.itemSizeSmall
            enabled: Navigation.available(modelData.destination, page.backend)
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
