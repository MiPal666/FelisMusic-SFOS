import QtQuick 2.6
import Sailfish.Silica 1.0

PullDownMenu {
    id: menu
    property var backend
    property string publicLink: ""
    property var collectionInformation: null
    property string currentDestination: ""
    property bool showSort: false
    property bool sortEnabled: false
    signal sortRequested()
    property bool showRefresh: false
    property bool refreshEnabled: true
    property bool showClearQueue: false
    property bool showSourcePlayback: false
    property bool showSourceShuffle: true
    property bool sourceShuffleEnabled: false
    property bool showSourceMix: false
    property bool sourceMixEnabled: false
    property string sourceShuffleText: qsTr("Shuffle songs")
    property string sourceMixText: qsTr("Start mix")
    signal sourcePlaybackRequested(string action)
    property bool showCollectionActions: false
    property bool collectionReady: false
    property bool showSaveCollection: false
    property bool saveCollectionEnabled: false
    property bool showSelectSongs: false
    property bool selectSongsEnabled: false
    property bool showSelectAllSongs: false
    property bool selectAllSongsEnabled: false
    property bool showSelectionQueueActions: false
    property bool selectionQueueEnabled: false
    property bool showSelectionSave: false
    property bool selectionSaveEnabled: false
    property bool showSelectionRemove: false
    property bool selectionRemoveEnabled: false
    property string collectionMixId: ""
    property string libraryActionText: ""
    property bool libraryActionEnabled: false
    property bool showDeletePlaylist: false
    property bool deletePlaylistEnabled: false
    signal collectionAction(string action)
    signal libraryActionRequested()
    signal deletePlaylistRequested()
    signal selectSongsRequested()
    signal selectAllSongsRequested()
    signal selectionQueueRequested(bool next)
    signal selectionSaveRequested()
    signal selectionRemoveRequested()
    signal refreshRequested()
    signal clearQueueRequested()

    MenuLabel { text: "FelisMusic " + fcmVersion }
    MenuItem {
        text: qsTr("Outputs")
        enabled: backend.ready
        onClicked: backend.navigateRequested("outputs")
    }
    MenuItem {
        text: qsTr("Account")
        enabled: menu.currentDestination !== "account"
        onClicked: menu.backend.navigateRequested("account")
    }
    Item { width: parent.width; height: Theme.paddingLarge }
    MenuItem {
        text: qsTr("Clear queue")
        visible: menu.showClearQueue
        enabled: menu.backend.queue.count > 0
        onClicked: menu.clearQueueRequested()
    }
    MenuItem {
        text: qsTr("Sort by…")
        visible: menu.showSort
        height: visible ? implicitHeight : 0
        enabled: menu.sortEnabled
        onClicked: menu.sortRequested()
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: menu.showSort && (menu.showRefresh || menu.libraryActionText.length > 0
            || menu.showCollectionActions || menu.showSelectSongs)
    }
    MenuItem {
        text: qsTr("Refresh")
        visible: menu.showRefresh
        enabled: menu.refreshEnabled
        onClicked: menu.refreshRequested()
    }
    MenuItem {
        text: menu.libraryActionText
        visible: text.length > 0
        enabled: menu.libraryActionEnabled
        onClicked: menu.libraryActionRequested()
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: menu.showDeletePlaylist
    }
    MenuItem {
        text: qsTr("Delete playlist…")
        visible: menu.showDeletePlaylist
        height: visible ? implicitHeight : 0
        enabled: menu.deletePlaylistEnabled
        onClicked: menu.deletePlaylistRequested()
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: menu.showDeletePlaylist
    }
    MenuItem {
        text: menu.sourceShuffleText
        visible: menu.showSourcePlayback && menu.showSourceShuffle
        height: visible ? implicitHeight : 0
        enabled: menu.sourceShuffleEnabled
        onClicked: menu.sourcePlaybackRequested("shuffle")
    }
    Item {
        width: parent.width
        visible: menu.showSourcePlayback && menu.showSourceShuffle && menu.showSourceMix
        height: visible ? Theme.paddingLarge : 0
    }
    MenuItem {
        text: menu.sourceMixText
        visible: menu.showSourcePlayback && menu.showSourceMix
        height: visible ? implicitHeight : 0
        enabled: menu.sourceMixEnabled
        onClicked: menu.sourcePlaybackRequested("mix")
    }
    Item {
        width: parent.width
        visible: menu.showSourcePlayback && (menu.showCollectionActions || !(menu.showSaveCollection || menu.showSelectSongs || menu.showSelectionQueueActions))
        height: visible ? Theme.paddingLarge : 0
    }
    MenuItem {
        text: qsTr("Shuffle collection")
        visible: menu.showCollectionActions
        enabled: menu.collectionReady
        onClicked: menu.collectionAction("shuffle")
    }
    MenuItem {
        text: qsTr("Start collection mix")
        visible: menu.showCollectionActions && menu.collectionMixId.length > 0
        enabled: menu.collectionReady
        onClicked: menu.collectionAction("mix")
    }
    MenuItem {
        text: qsTr("Play collection next")
        visible: menu.showCollectionActions
        enabled: menu.collectionReady
        onClicked: menu.collectionAction("next")
    }
    MenuItem {
        text: qsTr("Add collection to end of queue")
        visible: menu.showCollectionActions
        enabled: menu.collectionReady
        onClicked: menu.collectionAction("end")
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: menu.showSaveCollection || menu.showSelectSongs || menu.showSelectionQueueActions
    }
    MenuItem {
        text: qsTr("Select songs")
        visible: menu.showSelectSongs
        height: visible ? implicitHeight : 0
        enabled: menu.selectSongsEnabled
        onClicked: menu.selectSongsRequested()
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: menu.showSelectSongs && menu.showSaveCollection
    }
    MenuItem {
        text: qsTr("Save collection to playlist…")
        visible: menu.showSaveCollection
        height: visible ? implicitHeight : 0
        enabled: menu.saveCollectionEnabled
        onClicked: menu.collectionAction("save")
    }
    MenuItem {
        text: qsTr("Play selected songs next")
        visible: menu.showSelectionQueueActions
        height: visible ? implicitHeight : 0
        enabled: menu.selectionQueueEnabled
        onClicked: menu.selectionQueueRequested(true)
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: menu.showSelectionQueueActions
    }
    MenuItem {
        text: qsTr("Add selected songs to end of queue")
        visible: menu.showSelectionQueueActions
        height: visible ? implicitHeight : 0
        enabled: menu.selectionQueueEnabled
        onClicked: menu.selectionQueueRequested(false)
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: menu.showSelectionQueueActions && menu.showSelectionSave
    }
    MenuItem {
        text: qsTr("Save selected songs to playlist…")
        visible: menu.showSelectionSave
        height: visible ? implicitHeight : 0
        enabled: menu.selectionSaveEnabled
        onClicked: menu.selectionSaveRequested()
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: (menu.showSelectionQueueActions || menu.showSelectionSave) && menu.showSelectionRemove
    }
    MenuItem {
        text: qsTr("Remove selected from playlist…")
        visible: menu.showSelectionRemove
        height: visible ? implicitHeight : 0
        enabled: menu.selectionRemoveEnabled
        onClicked: menu.selectionRemoveRequested()
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: menu.showSaveCollection || menu.showSelectSongs || menu.showSelectionQueueActions
    }
    MenuItem {
        text: qsTr("Select all songs")
        visible: menu.showSelectAllSongs
        height: visible ? implicitHeight : 0
        enabled: menu.selectAllSongsEnabled
        onClicked: menu.selectAllSongsRequested()
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: menu.showSelectAllSongs
    }
    Item {
        width: parent.width
        visible: (menu.publicLink.length > 0 || !!menu.collectionInformation) && !menu.showSelectAllSongs
            && !(menu.showSaveCollection || menu.showSelectSongs || menu.showSelectionQueueActions)
            && !(menu.showSourcePlayback && !menu.showCollectionActions)
        height: visible ? Theme.paddingLarge : 0
    }
    MenuItem {
        text: qsTr("Information")
        visible: !!menu.collectionInformation
        height: visible ? implicitHeight : 0
        onClicked: pageStack.push(Qt.resolvedUrl("pages/CollectionInfoPage.qml"), {
            backend: menu.backend, information: menu.collectionInformation
        })
    }
    Item {
        width: parent.width
        visible: !!menu.collectionInformation && menu.publicLink.length > 0
        height: visible ? Theme.paddingLarge : 0
    }
    MenuItem {
        text: qsTr("Copy link")
        visible: menu.publicLink.length > 0
        height: visible ? implicitHeight : 0
        onClicked: menu.backend.copyPublicLink(menu.publicLink)
    }
    Item {
        width: parent.width
        visible: menu.publicLink.length > 0
        height: visible ? Theme.paddingLarge : 0
    }
    MenuItem {
        text: qsTr("Open link in browser")
        visible: menu.publicLink.length > 0
        height: visible ? implicitHeight : 0
        onClicked: menu.backend.openPublicLink(menu.publicLink)
    }
    Item {
        width: parent.width
        visible: menu.publicLink.length > 0 || !!menu.collectionInformation
        height: visible ? Theme.paddingLarge : 0
    }
    MenuItem {
        text: qsTr("Go to…")
        onClicked: menu.backend.navigateRequested("navigation")
    }
}
