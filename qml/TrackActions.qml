import QtQuick 2.6
import Sailfish.Silica 1.0

ContextMenu {
    id: actions
    property var backend
    property var song
    property string publicLink: ""
    property var sourceReturnTarget: null
    onActiveChanged: {
        if (active) {
            publicLink = backend.publicLink(actions.song)
            sourceReturnTarget = backend.sourceTarget(actions.song)
        }
    }
    property int sourceIndex: -1
    property bool fromQueue: false
    property bool canRemoveFromPlaylist: false
    property bool playlistRemovalEnabled: false
    property bool canMoveInPlaylist: false
    property bool playlistMoveUpEnabled: false
    property bool playlistMoveDownEnabled: false
    signal queueRemovalRequested(int index)
    signal playlistRemovalRequested()
    signal playlistMoveRequested(int direction)
    readonly property var navigationArtists: parseArtists()

    function parseArtists() {
        try {
            var items = JSON.parse(actions.song ? (actions.song.artistLinksJson || "[]") : "[]")
            return Array.isArray(items) ? items : []
        } catch (error) {
            return []
        }
    }

    MenuItem {
        text: qsTr("Move up in queue")
        visible: actions.fromQueue
        height: visible ? implicitHeight : 0
        enabled: visible && backend.canMoveQueueItem(actions.sourceIndex, -1)
        onClicked: backend.moveQueueItem(actions.sourceIndex, -1)
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: actions.fromQueue
    }
    MenuItem {
        text: qsTr("Move down in queue")
        visible: actions.fromQueue
        height: visible ? implicitHeight : 0
        enabled: visible && backend.canMoveQueueItem(actions.sourceIndex, 1)
        onClicked: backend.moveQueueItem(actions.sourceIndex, 1)
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: actions.fromQueue
    }
    MenuItem {
        text: qsTr("Remove from queue")
        visible: actions.fromQueue
        height: visible ? implicitHeight : 0
        enabled: visible && backend.canRemoveQueueItem(actions.sourceIndex)
        onClicked: actions.queueRemovalRequested(actions.sourceIndex)
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: actions.fromQueue
    }
    MenuItem {
        text: qsTr("Play next")
        enabled: backend.ready && !!actions.song && actions.song.playable !== false
        onClicked: backend.enqueueSong(actions.song, true)
    }
    MenuItem {
        text: qsTr("Add to end of queue")
        enabled: backend.ready && !!actions.song && actions.song.playable !== false
        onClicked: backend.enqueueSong(actions.song, false)
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: actions.canMoveInPlaylist || actions.canRemoveFromPlaylist
    }
    MenuItem {
        text: qsTr("Move up in playlist")
        visible: actions.canMoveInPlaylist
        height: visible ? implicitHeight : 0
        enabled: visible && actions.playlistMoveUpEnabled
        onClicked: actions.playlistMoveRequested(-1)
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: actions.canMoveInPlaylist
    }
    MenuItem {
        text: qsTr("Move down in playlist")
        visible: actions.canMoveInPlaylist
        height: visible ? implicitHeight : 0
        enabled: visible && actions.playlistMoveDownEnabled
        onClicked: actions.playlistMoveRequested(1)
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: actions.canMoveInPlaylist && actions.canRemoveFromPlaylist
    }
    MenuItem {
        text: qsTr("Remove from playlist")
        visible: actions.canRemoveFromPlaylist
        height: visible ? implicitHeight : 0
        enabled: visible && actions.playlistRemovalEnabled
        onClicked: actions.playlistRemovalRequested()
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: actions.canMoveInPlaylist || actions.canRemoveFromPlaylist
    }
    MenuItem {
        id: addToPlaylist
        text: qsTr("Add to playlist…")
        visible: backend.canRateSongs && !!actions.song && actions.song.playable !== false && actions.song.kind !== "episode"
        height: visible ? implicitHeight : 0
        enabled: visible && !backend.playlistSave.pending
        onClicked: {
            if (backend.beginPlaylistSave(actions.song))
                pageStack.push(Qt.resolvedUrl("pages/SavePlaylistPage.qml"), {backend: actions.backend})
        }
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: addToPlaylist.visible && (openAlbum.visible || actions.navigationArtists.length > 0)
    }
    MenuItem {
        id: openAlbum
        text: qsTr("Open album")
        visible: !!actions.song && /^(MPRE|FEmusic_library_privately_owned_release_detail)[A-Za-z0-9_-]+$/.test(actions.song.albumId || "")
        height: visible ? implicitHeight : 0
        enabled: backend.ready
        onClicked: backend.openResultRequested({
            kind: actions.song.kind === "upload_song" ? "upload_album" : "album",
            browseId: actions.song.albumId, title: actions.song.album || ""
        })
    }
    Item {
        width: parent.width
        height: visible ? Theme.paddingLarge : 0
        visible: !!actions.song && /^(MPRE|FEmusic_library_privately_owned_release_detail)[A-Za-z0-9_-]+$/.test(actions.song.albumId || "")
                 && actions.navigationArtists.length > 0
    }
    MenuItem {
        text: navigationArtists.length > 1 ? qsTr("Choose artist…") : qsTr("Open artist")
        visible: navigationArtists.length > 0
        height: visible ? implicitHeight : 0
        enabled: backend.ready
        onClicked: {
            if (actions.navigationArtists.length === 1) {
                var artist = actions.navigationArtists[0]
                backend.openResultRequested({
                    kind: artist.id.indexOf("FEmusic_library_privately_owned_artist") === 0 ? "upload_artist" : "artist",
                    browseId: artist.id, title: artist.name
                })
            } else {
                pageStack.push(Qt.resolvedUrl("pages/ArtistChoicePage.qml"), {
                    backend: actions.backend, artists: actions.navigationArtists
                })
            }
        }
    }
    Item {
        width: parent.width
        visible: actions.fromQueue && !!actions.sourceReturnTarget
        height: visible ? Theme.paddingLarge : 0
    }
    MenuItem {
        text: qsTr("Go to source")
        visible: actions.fromQueue && !!actions.sourceReturnTarget
        height: visible ? implicitHeight : 0
        enabled: backend.ready
        onClicked: backend.returnToSource(actions.sourceReturnTarget)
    }
    Item {
        width: parent.width
        visible: actions.fromQueue && !!actions.sourceReturnTarget
        height: visible ? Theme.paddingLarge : 0
    }
    MenuItem {
        text: qsTr("Information")
        onClicked: pageStack.push(Qt.resolvedUrl("pages/TrackInfoPage.qml"), {
            backend: actions.backend,
            information: backend.trackInformation(actions.song, actions.sourceIndex)
        })
    }
    MenuItem {
        text: qsTr("Start mix")
        visible: !!actions.song && ["upload_song", "episode"].indexOf(actions.song.kind) < 0
        height: visible ? implicitHeight : 0
        enabled: backend.ready && !backend.mixBusy && !!actions.song && actions.song.playable !== false
        onClicked: {
            if (backend.startMix(actions.song) && !actions.fromQueue)
                pageStack.push(Qt.resolvedUrl("pages/QueuePage.qml"), {backend: actions.backend})
        }
    }
    Item {
        width: parent.width
        visible: actions.publicLink.length > 0
        height: visible ? Theme.paddingLarge : 0
    }
    MenuItem {
        text: qsTr("Copy link")
        visible: actions.publicLink.length > 0
        height: visible ? implicitHeight : 0
        onClicked: backend.copyPublicLink(actions.publicLink)
    }
    Item {
        width: parent.width
        visible: actions.publicLink.length > 0
        height: visible ? Theme.paddingLarge : 0
    }
    MenuItem {
        text: qsTr("Open link in browser")
        visible: actions.publicLink.length > 0
        height: visible ? implicitHeight : 0
        onClicked: backend.openPublicLink(actions.publicLink)
    }
}
