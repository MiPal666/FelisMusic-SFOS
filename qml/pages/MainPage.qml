import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."
import "../Navigation.js" as Navigation

Page {
    id: page
    objectName: "felismusic-library"
    property var backend
    allowedOrientations: Orientation.All

    SilicaFlickable {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: player.top
        contentHeight: content.height
        PullDownMenu {
            MenuItem {
                text: qsTr("About")
                onClicked: backend.navigateRequested("about")
            }
            MenuItem {
                text: qsTr("Outputs")
                enabled: backend.ready
                onClicked: backend.navigateRequested("outputs")
            }
            MenuItem {
                text: qsTr("Account")
                onClicked: backend.navigateRequested("account")
            }
        }
        Column {
            id: content
            width: parent.width
            spacing: 0
            PageHeader {
                id: libraryHeader
                title: qsTr("Library")
                Label {
                    parent: libraryHeader.extraContent
                    width: Math.max(0, parent.width - Theme.paddingMedium)
                    y: libraryHeader.topMargin + (libraryHeader.titleHeight - height) / 2
                    text: backend.accountBusy ? qsTr("Checking account…") : (backend.accountName || qsTr("Not signed in"))
                    font.pixelSize: Theme.fontSizeExtraSmall
                    color: Theme.secondaryColor
                    truncationMode: TruncationMode.Fade
                }
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                running: backend.accountBusy
                visible: running
                size: BusyIndicatorSize.Small
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: backend.errorMessage.length > 0
                text: backend.errorMessage
                color: Theme.highlightColor
                font.pixelSize: Theme.fontSizeSmall
                wrapMode: Text.Wrap
            }
            Repeater {
                model: Navigation.entries()
                BackgroundItem {
                    id: destinationItem
                    width: parent.width
                    height: Theme.itemSizeSmall
                    enabled: Navigation.available(modelData.destination, page.backend)
                    opacity: enabled ? 1 : Theme.opacityLow
                    onClicked: backend.navigateRequested(modelData.destination)
                    Label {
                        x: Theme.horizontalPageMargin
                        width: parent.width - 2 * x
                        anchors.verticalCenter: parent.verticalCenter
                        text: modelData.title
                        color: destinationItem.highlighted ? Theme.highlightColor : Theme.primaryColor
                        truncationMode: TruncationMode.Fade
                    }
                }
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: !backend.accountBusy && !backend.accountName.length
                text: qsTr("Sign in using the menu to open your library.")
                color: Theme.secondaryColor
                font.pixelSize: Theme.fontSizeSmall
                wrapMode: Text.Wrap
            }
        }
        VerticalScrollDecorator { }
    }
    PlaybackBar {
        id: player
        width: parent.width
        anchors.bottom: parent.bottom
        backend: page.backend
    }
}
