import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    objectName: "felismusic-search"
    property var backend
    property bool selectingSongs: false
    property var selectedSongIndices: []
    property int selectionSaveRequest: -1
    property int searchTypeIndex: backend.searchShowsPlaylists ? 1 : 0
    readonly property bool selectionActionsReady: backend.ready && backend.canRateSongs
        && !backend.searchBusy && !backend.searchShowsPlaylists && searchTypeIndex === 0
        && backend.hasSearched && !backend.errorMessage.length && !backend.mixBusy && backend.songs.count > 0
    allowedOrientations: Orientation.All

    function clearSongSelection() {
        selectingSongs = false
        selectedSongIndices = []
        selectionSaveRequest = -1
    }

    function toggleSongSelection(index) {
        if (!selectingSongs || !selectionActionsReady)
            return
        selectionSaveRequest = -1
        selectedSongIndices = selectedSongIndices.indexOf(index) < 0
            ? selectedSongIndices.concat(index)
            : selectedSongIndices.filter(function(selected) { return selected !== index })
    }

    function selectAllSongs() {
        if (!selectionActionsReady)
            return
        selectingSongs = true
        var indices = []
        for (var i = 0; i < backend.songs.count; ++i) {
            if (backend.songs.get(i).playable)
                indices.push(i)
        }
        selectionSaveRequest = -1
        selectedSongIndices = indices
    }

    function selectedSongs() {
        if (!selectingSongs || !selectionActionsReady)
            return []
        var songs = []
        for (var i = 0; i < backend.songs.count; ++i) {
            if (selectedSongIndices.indexOf(i) >= 0)
                songs.push(backend.songs.get(i))
        }
        return songs
    }

    function beginSelectedSongsSave() {
        var songs = selectedSongs()
        if (!songs.length)
            return false
        var opened = backend.beginPlaylistSelection(songs, qsTr("Selected songs: %1").arg(songs.length), songs.length > 1)
        if (opened)
            selectionSaveRequest = backend._playlistSaveRequest
        return opened
    }

    function enqueueSelectedSongs(next) {
        var songs = selectedSongs()
        if (songs.length && backend.enqueueSongs(songs, next))
            clearSongSelection()
    }

    onSelectionActionsReadyChanged: {
        if (!selectionActionsReady)
            clearSongSelection()
    }
    onSearchTypeIndexChanged: clearSongSelection()

    SilicaListView {
        id: list
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: selectionBar.top
        model: backend.searchShowsPlaylists ? backend.searchPlaylists : backend.songs
        clip: true
        BrowseMenu {
            backend: page.backend
            currentDestination: "search"
            showSelectSongs: !backend.searchShowsPlaylists && page.searchTypeIndex === 0
                && backend.canRateSongs && !page.selectingSongs
            selectSongsEnabled: page.selectionActionsReady
            onSelectSongsRequested: {
                if (page.selectionActionsReady) {
                    page.forceActiveFocus()
                    page.selectingSongs = true
                }
            }
            showSelectAllSongs: page.selectingSongs || showSelectSongs
            selectAllSongsEnabled: page.selectionActionsReady
            onSelectAllSongsRequested: page.selectAllSongs()
            showSelectionQueueActions: page.selectingSongs
            selectionQueueEnabled: page.selectionActionsReady && page.selectedSongIndices.length > 0
            onSelectionQueueRequested: page.enqueueSelectedSongs(next)
            showSelectionSave: page.selectingSongs
            selectionSaveEnabled: page.selectionActionsReady && page.selectedSongIndices.length > 0
                && !backend.playlistSave.pending
            onSelectionSaveRequested: {
                if (page.beginSelectedSongsSave())
                    pageStack.push(Qt.resolvedUrl("SavePlaylistPage.qml"), {backend: page.backend})
            }
        }
        header: Column {
            width: list.width
            spacing: Theme.paddingSmall
            PageHeader { title: qsTr("Search") }
            ComboBox {
                id: searchType
                width: parent.width
                currentIndex: page.searchTypeIndex
                label: qsTr("Search for")
                onCurrentIndexChanged: page.searchTypeIndex = currentIndex
                menu: ContextMenu {
                    MenuItem { text: qsTr("Songs") }
                    MenuItem { text: qsTr("Playlists"); enabled: backend.canRateSongs }
                }
            }
            TextField {
                id: query
                width: parent.width
                enabled: backend.ready
                placeholderText: searchType.currentIndex === 1 ? qsTr("Search playlists") : qsTr("Search songs")
                label: searchType.currentIndex === 1 ? qsTr("Playlist name") : qsTr("Song or artist")
                EnterKey.iconSource: "image://theme/icon-m-search"
                EnterKey.enabled: !backend.searchBusy && text.trim().length > 0
                    && (searchType.currentIndex !== 1 || backend.canRateSongs)
                EnterKey.onClicked: {
                    focus = false
                    backend.search(text, searchType.currentIndex === 1)
                }
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Search")
                enabled: backend.ready && !backend.searchBusy && query.text.trim().length > 0
                    && (searchType.currentIndex !== 1 || backend.canRateSongs)
                onClicked: {
                    query.focus = false
                    backend.search(query.text, searchType.currentIndex === 1)
                }
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                running: backend.searchBusy || backend.preparing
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
            SectionHeader { text: backend.searchShowsPlaylists ? qsTr("Playlists") : qsTr("Songs") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: page.selectingSongs
                text: qsTr("Tap songs to select them. Actions are in the pull-down menu.")
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: backend.hasSearched && !backend.searchBusy && list.count === 0 && backend.errorMessage.length === 0
                text: backend.searchShowsPlaylists ? qsTr("No playlists found.") : qsTr("No songs found.")
                color: Theme.secondaryColor
                font.pixelSize: Theme.fontSizeSmall
            }
        }
        delegate: ListItem {
            id: songItem
            width: list.width
            contentHeight: Theme.itemSizeMedium + Theme.paddingSmall
            readonly property bool selectedSong: page.selectingSongs && page.selectedSongIndices.indexOf(index) >= 0
            highlighted: down || menuOpen || (page.selectingSongs ? selectedSong
                : !backend.searchShowsPlaylists && backend.currentSong.videoId === model.videoId)
            property var songData: backend.searchShowsPlaylists ? ({}) : ({videoId: model.videoId, title: model.title,
                                     subtitle: model.subtitle, thumbnail: model.thumbnail,
                                     duration: model.duration, album: model.album,
                                     likeStatus: model.likeStatus, albumId: model.albumId,
                                     artistLinksJson: model.artistLinksJson, playable: true})
            menu: backend.searchShowsPlaylists || page.selectingSongs ? null : songMenu
            Component {
                id: songMenu
                TrackActions { backend: page.backend; song: songItem.songData }
            }
            onClicked: {
                if (page.selectingSongs)
                    page.toggleSongSelection(index)
                else if (backend.searchShowsPlaylists)
                    pageStack.push(Qt.resolvedUrl("PlaylistPage.qml"), {
                        backend: backend, playlistId: model.playlistId, title: model.title
                    })
                else if (backend.playSong(songItem.songData))
                    pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: backend})
            }
            Label {
                id: selectionMark
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                visible: page.selectingSongs
                text: songItem.selectedSong ? "✓" : "○"
                color: songItem.selectedSong ? Theme.highlightColor : Theme.secondaryColor
            }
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
            Column {
                anchors.left: artwork.right
                anchors.leftMargin: Theme.paddingMedium
                anchors.right: selectionMark.visible ? selectionMark.left : parent.right
                anchors.rightMargin: selectionMark.visible ? Theme.paddingMedium : Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                SongTitle {
                    width: parent.width
                    text: model.title
                    color: songItem.highlighted ? Theme.highlightColor : Theme.primaryColor
                    liked: !backend.searchShowsPlaylists && backend.ratingFor(songItem.songData) === "LIKE"
                }
                Label {
                    width: parent.width
                    visible: !backend.searchShowsPlaylists
                    text: visible ? model.subtitle + (model.duration ? " · " + model.duration : "") : ""
                    font.pixelSize: Theme.fontSizeExtraSmall
                    color: Theme.secondaryColor
                    truncationMode: TruncationMode.Fade
                }
            }
        }
        VerticalScrollDecorator { }
    }
    Column {
        id: selectionBar
        width: parent.width
        anchors.bottom: player.top
        height: visible ? implicitHeight : 0
        visible: page.selectingSongs
        spacing: Theme.paddingSmall
        Label {
            anchors.horizontalCenter: parent.horizontalCenter
            text: qsTr("Selected songs: %1").arg(page.selectedSongIndices.length)
            color: Theme.highlightColor
            font.pixelSize: Theme.fontSizeSmall
        }
        Button {
            anchors.horizontalCenter: parent.horizontalCenter
            text: qsTr("Cancel selection")
            onClicked: page.clearSongSelection()
        }
    }
    PlaybackBar {
        id: player
        width: parent.width
        anchors.bottom: parent.bottom
        backend: page.backend
    }
    Connections {
        target: backend
        onSearchBusyChanged: {
            if (backend.searchBusy)
                page.clearSongSelection()
        }
        onSearchShowsPlaylistsChanged: {
            page.searchTypeIndex = backend.searchShowsPlaylists ? 1 : 0
            page.clearSongSelection()
        }
        onPlaylistSaveChanged: {
            if (page.selectionSaveRequest === backend._playlistSaveRequest
                    && (backend.playlistSave.outcome === "verified" || backend.playlistSave.outcome === "created"))
                page.clearSongSelection()
        }
    }
}
