import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    objectName: "felismusic-playlists"
    property int request: -1
    property int libraryRevision: -1
    property var backend
    property string sortOrder: ""
    readonly property var sortOptions: [
        {key: "", title: qsTr("YTM default")},
        {key: "a_to_z", title: qsTr("A–Z")},
        {key: "z_to_a", title: qsTr("Z–A")}
    ]
    allowedOrientations: Orientation.All

    function reload() {
        libraryRevision = backend.playlistLibraryRevision
        request = backend.loadLibrary(sortOrder)
    }

    function changeSort(order) {
        if (backend.libraryBusy || sortOrder === order
                || sortOptions.every(function(option) { return option.key !== order }))
            return
        sortOrder = order
        reload()
        list.positionViewAtBeginning()
    }

    SilicaListView {
        id: list
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: player.top
        clip: true
        model: backend.playlists
        BrowseMenu {
            backend: page.backend
            showSort: true
            sortEnabled: backend.canRateSongs && !backend.libraryBusy
            onSortRequested: {
                var chooser = pageStack.push(Qt.resolvedUrl("SectionChoicePage.qml"), {
                    backend: page.backend, title: qsTr("Sort by"),
                    sections: page.sortOptions, currentSection: page.sortOrder
                })
                chooser.sectionChosen.connect(function(key) { page.changeSort(key) })
            }
            showRefresh: true
            refreshEnabled: !backend.libraryBusy
            onRefreshRequested: page.reload()
            libraryActionText: backend.canRateSongs ? qsTr("New playlist…") : ""
            libraryActionEnabled: !backend.playlistCreation.pending
            onLibraryActionRequested: {
                if (backend.beginPlaylistCreation())
                    pageStack.push(Qt.resolvedUrl("CreatePlaylistPage.qml"), {backend: page.backend})
            }
        }
        header: StableListHeader {
            view: list
            width: list.width
            PageHeader {
                title: qsTr("Playlists")
                description: page.sortOptions.filter(function(option) { return option.key === page.sortOrder })[0].title
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: backend.libraryBusy && backend.playlists.count > 0
                text: qsTr("%1 items loaded · Loading the rest…").arg(backend.playlists.count)
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                size: BusyIndicatorSize.Small
                running: backend.libraryBusy
                visible: running
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: backend.playlistCreation.message || backend.libraryError || backend.errorMessage
                visible: text.length > 0
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.highlightColor
            }
        }
        ViewPlaceholder {
            enabled: backend.libraryLoaded && !backend.libraryBusy && !backend.libraryError.length && list.count === 0
            text: qsTr("No playlists in your library.")
        }
        delegate: BackgroundItem {
            width: list.width
            height: Theme.itemSizeMedium
            onClicked: pageStack.push(Qt.resolvedUrl("PlaylistPage.qml"), {
                backend: backend, playlistId: model.playlistId, title: model.title
            })
            Image {
                id: artwork
                x: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                width: Theme.itemSizeSmall
                height: width
                source: model.thumbnail
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
            }
            Label {
                anchors.left: artwork.right
                anchors.leftMargin: Theme.paddingMedium
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                text: model.title || qsTr("Untitled playlist")
                truncationMode: TruncationMode.Fade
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
    Connections {
        target: backend
        onPlaylistLibraryRevisionChanged: {
            if (page.status === PageStatus.Active)
                page.reload()
        }
    }
    onStatusChanged: {
        if (status === PageStatus.Active && libraryRevision !== backend.playlistLibraryRevision)
            reload()
    }
    Component.onCompleted: {
        if (libraryRevision < 0)
            reload()
    }
    Component.onDestruction: backend.cancelBrowse("library", request)
}
