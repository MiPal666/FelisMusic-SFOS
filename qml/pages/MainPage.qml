import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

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
        BrowseMenu {
            backend: page.backend
            currentDestination: "library"
        }
        Column {
            id: content
            width: parent.width
            spacing: Theme.paddingSmall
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
            BackgroundItem {
                id: playlistsItem
                width: parent.width
                height: Theme.itemSizeMedium
                enabled: backend.ready && !backend.accountBusy && backend.accountName.length > 0
                opacity: enabled ? 1 : Theme.opacityLow
                onClicked: pageStack.push(Qt.resolvedUrl("LibraryPage.qml"), {backend: backend})
                Icon {
                    id: sectionIcon
                    x: Theme.horizontalPageMargin
                    anchors.verticalCenter: parent.verticalCenter
                    source: "image://theme/icon-m-music"
                    color: playlistsItem.highlighted ? Theme.highlightColor : Theme.primaryColor
                }
                Label {
                    anchors.left: sectionIcon.right
                    anchors.leftMargin: Theme.paddingLarge
                    anchors.right: parent.right
                    anchors.rightMargin: Theme.horizontalPageMargin
                    anchors.verticalCenter: parent.verticalCenter
                    text: qsTr("Playlists")
                    color: playlistsItem.highlighted ? Theme.highlightColor : Theme.primaryColor
                    truncationMode: TruncationMode.Fade
                }
            }
            Repeater {
                model: [{category: "songs", title: qsTr("Songs")},
                        {category: "albums", title: qsTr("Albums")}, {category: "artists", title: qsTr("Artists")}]
                BackgroundItem {
                    id: categoryItem
                    width: parent.width
                    height: Theme.itemSizeMedium
                    enabled: backend.ready && !backend.accountBusy && backend.accountName.length > 0
                    opacity: enabled ? 1 : Theme.opacityLow
                    onClicked: pageStack.push(Qt.resolvedUrl("CatalogPage.qml"), {
                        backend: page.backend, category: modelData.category
                    })
                    Icon {
                        id: categoryIcon
                        x: Theme.horizontalPageMargin
                        anchors.verticalCenter: parent.verticalCenter
                        source: "image://theme/icon-m-music"
                        color: categoryItem.highlighted ? Theme.highlightColor : Theme.primaryColor
                    }
                    Label {
                        anchors.left: categoryIcon.right
                        anchors.leftMargin: Theme.paddingLarge
                        anchors.right: parent.right
                        anchors.rightMargin: Theme.horizontalPageMargin
                        anchors.verticalCenter: parent.verticalCenter
                        text: modelData.title
                        color: categoryItem.highlighted ? Theme.highlightColor : Theme.primaryColor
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
