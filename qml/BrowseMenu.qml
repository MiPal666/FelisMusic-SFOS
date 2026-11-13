import QtQuick 2.6
import Sailfish.Silica 1.0
import "CollectionLabels.js" as CollectionLabels

PullDownMenu {
    id: menu
    property var backend
    property string publicLink: ""
    property var collectionInformation: null
    property string currentDestination: ""
    property bool refreshBeforeSort: false
    property bool uniformSpacing: songLibraryLayout
    property bool songLibraryLayout: false
    readonly property bool selectionFirstLayout: likedMusicLayout || songLibraryLayout
    property string collectionKind: "songs"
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

    // Only logical flags and plain values participate in spacing. Reading
    // sibling MenuItem.visible here couples bindings to objects being deleted
    // by the native pulley. Effective visibility also changes when it closes.
    readonly property var actionLayout: [
        {shown: menu.currentDestination !== "outputs", group: "system"},
        {shown: menu.showClearQueue, group: "destructive"},
        {shown: !menu.selectionFirstLayout && !menu.refreshBeforeSort && menu.showSort, group: "browse"},
        {shown: menu.showRefresh, group: "browse"},
        {shown: menu.selectionFirstLayout && (menu.showSelectAllSongs), group: "selection"},
        {shown: menu.selectionFirstLayout && (menu.showSelectSongs), group: "selection"},
        {shown: (menu.selectionFirstLayout || menu.refreshBeforeSort) && menu.showSort, group: "browse"},
        {shown: menu.selectionFirstLayout && (menu.showSourcePlayback && menu.showSourceMix), group: "playback"},
        {shown: menu.selectionFirstLayout && (menu.showSourcePlayback && menu.showSourceShuffle), group: "playback"},
        {shown: menu.libraryActionText.length > 0, group: "library"},
        {shown: menu.showDeletePlaylist, group: "destructive"},
        {shown: !menu.selectionFirstLayout && (menu.showSourcePlayback && menu.showSourceShuffle), group: "playback"},
        {shown: !menu.selectionFirstLayout && (menu.showSourcePlayback && menu.showSourceMix), group: "playback"},
        {shown: menu.showCollectionActions, group: "playback"},
        {shown: menu.showCollectionActions && menu.collectionMixId.length > 0, group: "playback"},
        {shown: menu.showCollectionActions, group: "enqueue"},
        {shown: menu.showCollectionActions, group: "enqueue"},
        {shown: !menu.selectionFirstLayout && (menu.showSelectSongs), group: "selection"},
        {shown: menu.showSaveCollection, group: "save"},
        {shown: menu.showSelectionQueueActions, group: "enqueue"},
        {shown: menu.showSelectionQueueActions, group: "enqueue"},
        {shown: menu.showSelectionSave, group: "save"},
        {shown: menu.showSelectionRemove, group: "destructive"},
        {shown: !menu.selectionFirstLayout && (menu.showSelectAllSongs), group: "selection"},
        {shown: !!menu.collectionInformation, group: "information"},
        {shown: menu.publicLink.length > 0, group: "share"},
        {shown: menu.publicLink.length > 0, group: "share"},
        {shown: true, group: "navigation"}
    ]
    function gapBefore(index) {
        var current = actionLayout[index]
        if (!current || !current.shown) return 0
        for (var i = index - 1; i >= 0; --i) {
            var previous = actionLayout[i]
            if (previous.shown)
                return menu.uniformSpacing ? Theme.paddingLarge
                    : previous.group === current.group ? Theme.paddingMedium : Theme.paddingLarge
        }
        return 0
    }

    MenuItem {
        id: outputAction
        visible: menu.actionLayout[0].shown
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
        visible: menu.actionLayout[1].shown
        enabled: menu.backend.queue.count > 0
        onClicked: menu.clearQueueRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(2); visible: height > 0 }
    MenuItem {
        id: sortAction
        property string actionGroup: "browse"
        text: qsTr("Sort by…")
        visible: menu.actionLayout[2].shown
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
        visible: menu.actionLayout[3].shown
        enabled: menu.refreshEnabled
        onClicked: menu.refreshRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(4); visible: height > 0 }
    MenuItem {
        id: likedAllAction
        property string actionGroup: "selection"
        text: qsTr("Select all songs")
        visible: menu.actionLayout[4].shown
        height: visible ? implicitHeight : 0
        enabled: menu.selectAllSongsEnabled
        onClicked: menu.selectAllSongsRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(5); visible: height > 0 }
    MenuItem {
        id: likedSelectAction
        property string actionGroup: "selection"
        text: qsTr("Select songs")
        visible: menu.actionLayout[5].shown
        height: visible ? implicitHeight : 0
        enabled: menu.selectSongsEnabled
        onClicked: menu.selectSongsRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(6); visible: height > 0 }
    MenuItem {
        id: likedSortAction
        property string actionGroup: "browse"
        text: qsTr("Sort by…")
        visible: menu.actionLayout[6].shown
        height: visible ? implicitHeight : 0
        enabled: menu.sortEnabled
        onClicked: menu.sortRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(7); visible: height > 0 }
    MenuItem {
        id: likedMixAction
        property string actionGroup: "playback"
        text: menu.sourceMixText
        visible: menu.actionLayout[7].shown
        height: visible ? implicitHeight : 0
        enabled: menu.sourceMixEnabled
        onClicked: menu.sourcePlaybackRequested("mix")
    }
    Item { width: parent.width; height: menu.gapBefore(8); visible: height > 0 }
    MenuItem {
        id: likedShuffleAction
        property string actionGroup: "playback"
        text: menu.sourceShuffleText
        visible: menu.actionLayout[8].shown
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
        visible: menu.actionLayout[9].shown
        enabled: menu.libraryActionEnabled
        onClicked: menu.libraryActionRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(10); visible: height > 0 }
    MenuItem {
        id: deleteAction
        property string actionGroup: "destructive"
        text: qsTr("Delete playlist…")
        visible: menu.actionLayout[10].shown
        height: visible ? implicitHeight : 0
        enabled: menu.deletePlaylistEnabled
        onClicked: menu.deletePlaylistRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(11); visible: height > 0 }
    MenuItem {
        id: sourceShuffleAction
        property string actionGroup: "playback"
        text: menu.sourceShuffleText
        visible: menu.actionLayout[11].shown
        height: visible ? implicitHeight : 0
        enabled: menu.sourceShuffleEnabled
        onClicked: menu.sourcePlaybackRequested("shuffle")
    }
    Item { width: parent.width; height: menu.gapBefore(12); visible: height > 0 }
    MenuItem {
        id: sourceMixAction
        property string actionGroup: "playback"
        text: menu.sourceMixText
        visible: menu.actionLayout[12].shown
        height: visible ? implicitHeight : 0
        enabled: menu.sourceMixEnabled
        onClicked: menu.sourcePlaybackRequested("mix")
    }
    Item { width: parent.width; height: menu.gapBefore(13); visible: height > 0 }
    MenuItem {
        id: collectionShuffleAction
        property string actionGroup: "playback"
        height: visible ? implicitHeight : 0
        text: CollectionLabels.text(menu.collectionKind, "shuffle")
        visible: menu.actionLayout[13].shown
        enabled: menu.collectionReady
        onClicked: menu.collectionAction("shuffle")
    }
    Item { width: parent.width; height: menu.gapBefore(14); visible: height > 0 }
    MenuItem {
        id: collectionMixAction
        property string actionGroup: "playback"
        height: visible ? implicitHeight : 0
        text: CollectionLabels.text(menu.collectionKind, "mix")
        visible: menu.actionLayout[14].shown
        enabled: menu.collectionReady
        onClicked: menu.collectionAction("mix")
    }
    Item { width: parent.width; height: menu.gapBefore(15); visible: height > 0 }
    MenuItem {
        id: collectionNextAction
        property string actionGroup: "enqueue"
        height: visible ? implicitHeight : 0
        text: CollectionLabels.text(menu.collectionKind, "next")
        visible: menu.actionLayout[15].shown
        enabled: menu.collectionReady
        onClicked: menu.collectionAction("next")
    }
    Item { width: parent.width; height: menu.gapBefore(16); visible: height > 0 }
    MenuItem {
        id: collectionEndAction
        property string actionGroup: "enqueue"
        height: visible ? implicitHeight : 0
        text: CollectionLabels.text(menu.collectionKind, "end")
        visible: menu.actionLayout[16].shown
        enabled: menu.collectionReady
        onClicked: menu.collectionAction("end")
    }
    Item { width: parent.width; height: menu.gapBefore(17); visible: height > 0 }
    MenuItem {
        id: selectAction
        property string actionGroup: "selection"
        text: qsTr("Select songs")
        visible: menu.actionLayout[17].shown
        height: visible ? implicitHeight : 0
        enabled: menu.selectSongsEnabled
        onClicked: menu.selectSongsRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(18); visible: height > 0 }
    MenuItem {
        id: saveCollectionAction
        property string actionGroup: "save"
        text: CollectionLabels.text(menu.collectionKind, "save")
        visible: menu.actionLayout[18].shown
        height: visible ? implicitHeight : 0
        enabled: menu.saveCollectionEnabled
        onClicked: menu.collectionAction("save")
    }
    Item { width: parent.width; height: menu.gapBefore(19); visible: height > 0 }
    MenuItem {
        id: selectedNextAction
        property string actionGroup: "enqueue"
        text: qsTr("Play selected songs next")
        visible: menu.actionLayout[19].shown
        height: visible ? implicitHeight : 0
        enabled: menu.selectionQueueEnabled
        onClicked: menu.selectionQueueRequested(true)
    }
    Item { width: parent.width; height: menu.gapBefore(20); visible: height > 0 }
    MenuItem {
        id: selectedEndAction
        property string actionGroup: "enqueue"
        text: qsTr("Add selected songs to end of queue")
        visible: menu.actionLayout[20].shown
        height: visible ? implicitHeight : 0
        enabled: menu.selectionQueueEnabled
        onClicked: menu.selectionQueueRequested(false)
    }
    Item { width: parent.width; height: menu.gapBefore(21); visible: height > 0 }
    MenuItem {
        id: saveSelectedAction
        property string actionGroup: "save"
        text: qsTr("Save selected songs to playlist…")
        visible: menu.actionLayout[21].shown
        height: visible ? implicitHeight : 0
        enabled: menu.selectionSaveEnabled
        onClicked: menu.selectionSaveRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(22); visible: height > 0 }
    MenuItem {
        id: removeSelectedAction
        property string actionGroup: "destructive"
        text: qsTr("Remove selected from playlist…")
        visible: menu.actionLayout[22].shown
        height: visible ? implicitHeight : 0
        enabled: menu.selectionRemoveEnabled
        onClicked: menu.selectionRemoveRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(23); visible: height > 0 }
    MenuItem {
        id: selectAllAction
        property string actionGroup: "selection"
        text: qsTr("Select all songs")
        visible: menu.actionLayout[23].shown
        height: visible ? implicitHeight : 0
        enabled: menu.selectAllSongsEnabled
        onClicked: menu.selectAllSongsRequested()
    }
    Item { width: parent.width; height: menu.gapBefore(24); visible: height > 0 }
    MenuItem {
        id: infoAction
        property string actionGroup: "information"
        text: qsTr("Information")
        visible: menu.actionLayout[24].shown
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
        visible: menu.actionLayout[25].shown
        height: visible ? implicitHeight : 0
        onClicked: menu.backend.copyPublicLink(menu.publicLink)
    }
    Item { width: parent.width; height: menu.gapBefore(26); visible: height > 0 }
    MenuItem {
        id: openLinkAction
        property string actionGroup: "share"
        text: qsTr("Open link in browser")
        visible: menu.actionLayout[26].shown
        height: visible ? implicitHeight : 0
        onClicked: menu.backend.openPublicLink(menu.publicLink)
    }
    Item { width: parent.width; height: menu.gapBefore(27); visible: height > 0 }
    MenuItem {
        id: navigateAction
        visible: menu.actionLayout[27].shown
        property string actionGroup: "navigation"
        height: visible ? implicitHeight : 0
        text: qsTr("Go to…")
        onClicked: menu.backend.navigateRequested("navigation")
    }
}
