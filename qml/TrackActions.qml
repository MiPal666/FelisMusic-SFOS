import QtQuick 2.6
import Sailfish.Silica 1.0

ContextMenu {
    id: actions
    property var backend
    property var song
    property string publicLink: ""
    property var sourceReturnTarget: null
    closeOnActivation: false
    property bool artistsExpanded: false
    onSongChanged: artistsExpanded = false
    onActiveChanged: {
        if (active) {
            publicLink = backend.publicLink(actions.song)
            sourceReturnTarget = backend.sourceTarget(actions.song)
        } else {
            artistsExpanded = false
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

    // Plain flags only: no bindings to neighbouring MenuItem objects.
    readonly property bool hasAlbum: !!song && /^(MPRE|FEmusic_library_privately_owned_release_detail)[A-Za-z0-9_-]+$/.test(song.albumId || "")
    readonly property bool canSaveSong: backend.canRateSongs && !!song && song.playable !== false && song.kind !== "episode"
    readonly property bool hasMix: !!song && ["upload_song", "episode"].indexOf(song.kind) < 0

    function openArtist(index) {
        if (!backend.ready || index < 0 || index >= navigationArtists.length) return
        var artist = navigationArtists[index]
        close()
        backend.openResultRequested({
            kind: artist.id.indexOf("FEmusic_library_privately_owned_artist") === 0 ? "upload_artist" : "artist",
            browseId: artist.id, title: artist.name
        })
    }

    // Keep native, equal-height rows, including when conditional actions vanish.
    MenuItem {
        text: qsTr("Information")
        visible: true
        height: visible ? Theme.itemSizeSmall : 0
        onClicked: {
            actions.close()
            pageStack.push(Qt.resolvedUrl("pages/TrackInfoPage.qml"), {backend: actions.backend, information: backend.trackInformation(actions.song, actions.sourceIndex)})
        }
    }
    MenuItem {
        text: qsTr("Open album")
        visible: actions.hasAlbum
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.hasAlbum && backend.ready
        onClicked: {
            actions.close()
            backend.openResultRequested({kind: actions.song.kind === "upload_song" ? "upload_album" : "album", browseId: actions.song.albumId, title: actions.song.album || ""})
        }
    }
    MenuItem {
        text: actions.navigationArtists.length > 1 ? qsTr("Choose artist…") + (actions.artistsExpanded ? " ▴" : " ▾") : qsTr("Open artist")
        visible: actions.navigationArtists.length > 0
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.navigationArtists.length > 0 && backend.ready
        onClicked: {
            if (actions.navigationArtists.length === 1) actions.openArtist(0)
            else actions.artistsExpanded = !actions.artistsExpanded
        }
    }
    // Repeater inserts MenuItems directly into the native ContextMenu column;
    // Silica activates direct MenuItem children, not items inside a nested Column.
    Repeater {
        model: actions.navigationArtists.length > 1 ? actions.navigationArtists : []
        MenuItem {
            text: "↳ " + modelData.name
            visible: actions.artistsExpanded
            height: visible ? Theme.itemSizeSmall : 0
            enabled: backend.ready
            onClicked: actions.openArtist(index)
        }
    }
    MenuItem {
        text: qsTr("Start mix")
        visible: actions.hasMix
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.hasMix && backend.ready && !backend.mixBusy && actions.song.playable !== false
        onClicked: {
            actions.close()
            if (backend.startMix(actions.song) && !actions.fromQueue)
                pageStack.push(Qt.resolvedUrl("pages/QueuePage.qml"), {backend: actions.backend})
        }
    }
    MenuItem {
        text: qsTr("Remove from playlist")
        visible: actions.canRemoveFromPlaylist
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.canRemoveFromPlaylist && actions.playlistRemovalEnabled
        onClicked: {
            actions.close()
            actions.playlistRemovalRequested()
        }
    }
    MenuItem {
        text: qsTr("Add to playlist…")
        visible: actions.canSaveSong
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.canSaveSong && !backend.playlistSave.pending
        onClicked: {
            actions.close()
            if (backend.beginPlaylistSave(actions.song))
                pageStack.push(Qt.resolvedUrl("pages/SavePlaylistPage.qml"), {backend: actions.backend})
        }
    }
    MenuItem {
        text: qsTr("Move up in playlist")
        visible: actions.canMoveInPlaylist
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.canMoveInPlaylist && actions.playlistMoveUpEnabled
        onClicked: {
            actions.close()
            actions.playlistMoveRequested(-1)
        }
    }
    MenuItem {
        text: qsTr("Move down in playlist")
        visible: actions.canMoveInPlaylist
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.canMoveInPlaylist && actions.playlistMoveDownEnabled
        onClicked: {
            actions.close()
            actions.playlistMoveRequested(1)
        }
    }
    MenuItem {
        text: qsTr("Play next")
        visible: true
        height: visible ? Theme.itemSizeSmall : 0
        enabled: backend.ready && !!actions.song && actions.song.playable !== false
        onClicked: {
            actions.close()
            backend.enqueueSong(actions.song, true)
        }
    }
    MenuItem {
        text: qsTr("Add to end of queue")
        visible: true
        height: visible ? Theme.itemSizeSmall : 0
        enabled: backend.ready && !!actions.song && actions.song.playable !== false
        onClicked: {
            actions.close()
            backend.enqueueSong(actions.song, false)
        }
    }
    MenuItem {
        text: qsTr("Move up in queue")
        visible: actions.fromQueue
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.fromQueue && backend.canMoveQueueItem(actions.sourceIndex, -1)
        onClicked: {
            actions.close()
            backend.moveQueueItem(actions.sourceIndex, -1)
        }
    }
    MenuItem {
        text: qsTr("Move down in queue")
        visible: actions.fromQueue
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.fromQueue && backend.canMoveQueueItem(actions.sourceIndex, 1)
        onClicked: {
            actions.close()
            backend.moveQueueItem(actions.sourceIndex, 1)
        }
    }
    MenuItem {
        text: qsTr("Remove from queue")
        visible: actions.fromQueue
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.fromQueue && backend.canRemoveQueueItem(actions.sourceIndex)
        onClicked: {
            actions.close()
            actions.queueRemovalRequested(actions.sourceIndex)
        }
    }
    MenuItem {
        text: qsTr("Go to source")
        visible: actions.fromQueue && !!actions.sourceReturnTarget
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.fromQueue && !!actions.sourceReturnTarget && backend.ready
        onClicked: {
            actions.close()
            backend.returnToSource(actions.sourceReturnTarget)
        }
    }
    MenuItem {
        text: qsTr("Copy link")
        visible: actions.publicLink.length > 0
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.publicLink.length > 0
        onClicked: {
            actions.close()
            backend.copyPublicLink(actions.publicLink)
        }
    }
    MenuItem {
        text: qsTr("Open link in browser")
        visible: actions.publicLink.length > 0
        height: visible ? Theme.itemSizeSmall : 0
        enabled: actions.publicLink.length > 0
        onClicked: {
            actions.close()
            backend.openPublicLink(actions.publicLink)
        }
    }
}
