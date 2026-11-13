import QtQuick 2.6
import Sailfish.Silica 1.0

PullDownMenu {
    id: menu
    property var backend
    property string publicLink: ""
    property var collectionInformation: null
    property string currentDestination: ""
    property bool likedMusicLayout: false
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

    // Compute each separator from the preceding visible action. Hidden groups
    // contribute no gaps; ordinary rows and group boundaries are consistent.
    readonly property var actionItems: [
        outputAction, clearAction, sortAction, refreshAction,
        likedAllAction, likedSelectAction, likedSortAction, likedMixAction,
        likedShuffleAction, libraryAction, deleteAction, sourceShuffleAction,
        sourceMixAction, collectionShuffleAction, collectionMixAction, collectionNextAction,
        collectionEndAction, selectAction, saveCollectionAction, selectedNextAction,
        selectedEndAction, saveSelectedAction, removeSelectedAction, selectAllAction,
        infoAction, copyLinkAction, openLinkAction, navigateAction
    ]
    function gapBefore(index) {
        var current = actionItems[index]
        if (!current || !current.visible) return 0
        for (var i = index - 1; i >= 0; --i) {
            var previous = actionItems[i]
            if (previous && previous.visible)
                return previous.actionGroup === current.actionGroup ? Theme.paddingMedium : Theme.paddingLarge
        }
        return 0
    }

    MenuItem {
        id: outputAction
        property string actionGroup: "system"
        height: visible ? implicitHeight : 0
        text: qsTr("Outputs")
        enabled: backend.ready
        onClicked: backend.navigateRequested("outputs")
    }
    Item { width: parent.width; height: menu.gapBefore(1); visible: height > 0 }
    MenuItem {
        id: clearAction
        property string actionGroup: "destructive"
        height: visible ? implicitHeight : 0
        text: qsTr("Clear queue")
        visible: menu.showClearQueue
        enabled: menu.backend.queue.count > 0
        onClicked: menu.clearQueueRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(2); visible: height > 0 }
    MenuItem {
        id: sortAction
        property string actionGroup: "browse"
        text: qsTr("Sort by…")
        visible: !menu.likedMusicLayout && (menu.showSort)
        height: visible ? implicitHeight : 0
        enabled: menu.sortEnabled
        onClicked: menu.sortRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(3); visible: height > 0 }
    MenuItem {
        id: refreshAction
        property string actionGroup: "browse"
        height: visible ? implicitHeight : 0
        text: qsTr("Refresh")
        visible: menu.showRefresh
        enabled: menu.refreshEnabled
        onClicked: menu.refreshRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(4); visible: height > 0 }
    MenuItem {
        id: likedAllAction
        property string actionGroup: "selection"
        text: qsTr("Select all songs")
        visible: menu.likedMusicLayout && (menu.showSelectAllSongs)
        height: visible ? implicitHeight : 0
        enabled: menu.selectAllSongsEnabled
        onClicked: menu.selectAllSongsRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(5); visible: height > 0 }
    MenuItem {
        id: likedSelectAction
        property string actionGroup: "selection"
        text: qsTr("Select songs")
        visible: menu.likedMusicLayout && (menu.showSelectSongs)
        height: visible ? implicitHeight : 0
        enabled: menu.selectSongsEnabled
        onClicked: menu.selectSongsRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(6); visible: height > 0 }
    MenuItem {
        id: likedSortAction
        property string actionGroup: "browse"
        text: qsTr("Sort by…")
        visible: menu.likedMusicLayout && (menu.showSort)
        height: visible ? implicitHeight : 0
        enabled: menu.sortEnabled
        onClicked: menu.sortRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(7); visible: height > 0 }
    MenuItem {
        id: likedMixAction
        property string actionGroup: "playback"
        text: menu.sourceMixText
        visible: menu.likedMusicLayout && (menu.showSourcePlayback && menu.showSourceMix)
        height: visible ? implicitHeight : 0
        enabled: menu.sourceMixEnabled
        onClicked: menu.sourcePlaybackRequested("mix")
    }
    Item { width: parent.width; height: menu.gapBefore(8); visible: height > 0 }
    MenuItem {
        id: likedShuffleAction
        property string actionGroup: "playback"
        text: menu.sourceShuffleText
        visible: menu.likedMusicLayout && (menu.showSourcePlayback && menu.showSourceShuffle)
        height: visible ? implicitHeight : 0
        enabled: menu.sourceShuffleEnabled
        onClicked: menu.sourcePlaybackRequested("shuffle")
    }
    Item { width: parent.width; height: menu.gapBefore(9); visible: height > 0 }
    MenuItem {
        id: libraryAction
        property string actionGroup: "library"
        height: visible ? implicitHeight : 0
        text: menu.libraryActionText
        visible: text.length > 0
        enabled: menu.libraryActionEnabled
        onClicked: menu.libraryActionRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(10); visible: height > 0 }
    MenuItem {
        id: deleteAction
        property string actionGroup: "destructive"
        text: qsTr("Delete playlist…")
        visible: menu.showDeletePlaylist
        height: visible ? implicitHeight : 0
        enabled: menu.deletePlaylistEnabled
        onClicked: menu.deletePlaylistRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(11); visible: height > 0 }
    MenuItem {
        id: sourceShuffleAction
        property string actionGroup: "playback"
        text: menu.sourceShuffleText
        visible: !menu.likedMusicLayout && (menu.showSourcePlayback && menu.showSourceShuffle)
        height: visible ? implicitHeight : 0
        enabled: menu.sourceShuffleEnabled
        onClicked: menu.sourcePlaybackRequested("shuffle")
    }
    Item { width: parent.width; height: menu.gapBefore(12); visible: height > 0 }
    MenuItem {
        id: sourceMixAction
        property string actionGroup: "playback"
        text: menu.sourceMixText
        visible: !menu.likedMusicLayout && (menu.showSourcePlayback && menu.showSourceMix)
        height: visible ? implicitHeight : 0
        enabled: menu.sourceMixEnabled
        onClicked: menu.sourcePlaybackRequested("mix")
    }
    Item { width: parent.width; height: menu.gapBefore(13); visible: height > 0 }
    MenuItem {
        id: collectionShuffleAction
        property string actionGroup: "playback"
        height: visible ? implicitHeight : 0
        text: qsTr("Shuffle collection")
        visible: menu.showCollectionActions
        enabled: menu.collectionReady
        onClicked: menu.collectionAction("shuffle")
    }
    Item { width: parent.width; height: menu.gapBefore(14); visible: height > 0 }
    MenuItem {
        id: collectionMixAction
        property string actionGroup: "playback"
        height: visible ? implicitHeight : 0
        text: qsTr("Start collection mix")
        visible: menu.showCollectionActions && menu.collectionMixId.length > 0
        enabled: menu.collectionReady
        onClicked: menu.collectionAction("mix")
    }
    Item { width: parent.width; height: menu.gapBefore(15); visible: height > 0 }
    MenuItem {
        id: collectionNextAction
        property string actionGroup: "enqueue"
        height: visible ? implicitHeight : 0
        text: qsTr("Play collection next")
        visible: menu.showCollectionActions
        enabled: menu.collectionReady
        onClicked: menu.collectionAction("next")
    }
    Item { width: parent.width; height: menu.gapBefore(16); visible: height > 0 }
    MenuItem {
        id: collectionEndAction
        property string actionGroup: "enqueue"
        height: visible ? implicitHeight : 0
        text: qsTr("Add collection to end of queue")
        visible: menu.showCollectionActions
        enabled: menu.collectionReady
        onClicked: menu.collectionAction("end")
    }
    Item { width: parent.width; height: menu.gapBefore(17); visible: height > 0 }
    MenuItem {
        id: selectAction
        property string actionGroup: "selection"
        text: qsTr("Select songs")
        visible: !menu.likedMusicLayout && (menu.showSelectSongs)
        height: visible ? implicitHeight : 0
        enabled: menu.selectSongsEnabled
        onClicked: menu.selectSongsRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(18); visible: height > 0 }
    MenuItem {
        id: saveCollectionAction
        property string actionGroup: "save"
        text: qsTr("Save collection to playlist…")
        visible: menu.showSaveCollection
        height: visible ? implicitHeight : 0
        enabled: menu.saveCollectionEnabled
        onClicked: menu.collectionAction("save")
    }
    Item { width: parent.width; height: menu.gapBefore(19); visible: height > 0 }
    MenuItem {
        id: selectedNextAction
        property string actionGroup: "enqueue"
        text: qsTr("Play selected songs next")
        visible: menu.showSelectionQueueActions
        height: visible ? implicitHeight : 0
        enabled: menu.selectionQueueEnabled
        onClicked: menu.selectionQueueRequested(true)
    }
    Item { width: parent.width; height: menu.gapBefore(20); visible: height > 0 }
    MenuItem {
        id: selectedEndAction
        property string actionGroup: "enqueue"
        text: qsTr("Add selected songs to end of queue")
        visible: menu.showSelectionQueueActions
        height: visible ? implicitHeight : 0
        enabled: menu.selectionQueueEnabled
        onClicked: menu.selectionQueueRequested(false)
    }
    Item { width: parent.width; height: menu.gapBefore(21); visible: height > 0 }
    MenuItem {
        id: saveSelectedAction
        property string actionGroup: "save"
        text: qsTr("Save selected songs to playlist…")
        visible: menu.showSelectionSave
        height: visible ? implicitHeight : 0
        enabled: menu.selectionSaveEnabled
        onClicked: menu.selectionSaveRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(22); visible: height > 0 }
    MenuItem {
        id: removeSelectedAction
        property string actionGroup: "destructive"
        text: qsTr("Remove selected from playlist…")
        visible: menu.showSelectionRemove
        height: visible ? implicitHeight : 0
        enabled: menu.selectionRemoveEnabled
        onClicked: menu.selectionRemoveRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(23); visible: height > 0 }
    MenuItem {
        id: selectAllAction
        property string actionGroup: "selection"
        text: qsTr("Select all songs")
        visible: !menu.likedMusicLayout && (menu.showSelectAllSongs)
        height: visible ? implicitHeight : 0
        enabled: menu.selectAllSongsEnabled
        onClicked: menu.selectAllSongsRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(24); visible: height > 0 }
    MenuItem {
        id: infoAction
        property string actionGroup: "information"
        text: qsTr("Information")
        visible: !!menu.collectionInformation
        height: visible ? implicitHeight : 0
        onClicked: pageStack.push(Qt.resolvedUrl("pages/CollectionInfoPage.qml"), {
            backend: menu.backend, information: menu.collectionInformation
        })
    }
    Item { width: parent.width; height: menu.gapBefore(25); visible: height > 0 }
    MenuItem {
        id: copyLinkAction
        property string actionGroup: "share"
        text: qsTr("Copy link")
        visible: menu.publicLink.length > 0
        height: visible ? implicitHeight : 0
        onClicked: menu.backend.copyPublicLink(menu.publicLink)
    }
    Item { width: parent.width; height: menu.gapBefore(26); visible: height > 0 }
    MenuItem {
        id: openLinkAction
        property string actionGroup: "share"
        text: qsTr("Open link in browser")
        visible: menu.publicLink.length > 0
        height: visible ? implicitHeight : 0
        onClicked: menu.backend.openPublicLink(menu.publicLink)
    }
    Item { width: parent.width; height: menu.gapBefore(27); visible: height > 0 }
    MenuItem {
        id: navigateAction
        property string actionGroup: "navigation"
        height: visible ? implicitHeight : 0
        text: qsTr("Go to…")
        onClicked: menu.backend.navigateRequested("navigation")
    }
}
