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
    readonly property real cutoutDepth: Screen.hasCutouts ? Math.max(0, Screen.topCutout.y + Screen.topCutout.height) : 0
    readonly property real safeTopInset: orientation === Orientation.Portrait ? cutoutDepth : 0
    readonly property real safeLeftInset: orientation === Orientation.Landscape ? cutoutDepth : 0
    readonly property real safeRightInset: orientation === Orientation.LandscapeInverted ? cutoutDepth : 0
    readonly property real safeBottomInset: orientation === Orientation.PortraitInverted ? cutoutDepth : 0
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
        anchors.topMargin: page.safeTopInset
        anchors.left: parent.left
        anchors.leftMargin: page.safeLeftInset
        anchors.right: parent.right
        anchors.rightMargin: page.safeRightInset
        anchors.bottom: player.top
        anchors.bottomMargin: page.safeBottomInset
        clip: true
        model: backend.playlists
        BrowseMenu {
            backend: page.backend
            refreshBeforeSort: true
            showSort: true
            sortEnabled: backend.canRateSongs && !backend.libraryBusy
            onSortRequested: { if (list.headerItem) list.headerItem.openSort() }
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
            active: page.status === PageStatus.Active
            function openSort() { sortChoice.open() }
            function closeSort() { sortChoice.close() }
            view: list
            width: list.width
            PageHeader {
                title: qsTr("Playlists")
                description: page.sortOptions.filter(function(option) { return option.key === page.sortOrder })[0].title
            }
            InlineChoice {
                id: sortChoice
                width: parent.width
                showButton: false
                label: qsTr("Sort by")
                selectedKey: page.sortOrder
                options: page.sortOptions
                onOpening: list.positionViewAtBeginning()
                onChosen: page.changeSort(key)
            }
            ListCount {
                kind: "playlists"
                count: backend.playlists.count
                partial: backend.libraryBusy || !!backend.libraryError.length
                visible: backend.libraryLoaded || backend.playlists.count > 0 || !!backend.libraryError.length
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: backend.libraryBusy && backend.playlists.count > 0
                text: qsTr("Loading the rest…")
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
            onPressAndHold: playlistActions.show(model)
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
            MoreButton {
                id: playlistMore
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                onClicked: playlistActions.show(model)
            }
            Label {
                anchors.left: artwork.right
                anchors.leftMargin: Theme.paddingMedium
                anchors.right: playlistMore.left
                anchors.rightMargin: Theme.paddingMedium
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
    Connections {
        target: page
        onStatusChanged: {
            if (page.status !== PageStatus.Active && list.headerItem)
                list.headerItem.closeSort()
        }
    }

    PlaylistCollectionMenu { id: playlistActions; backend: page.backend; owner: page }

}
