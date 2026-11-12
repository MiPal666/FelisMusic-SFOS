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
    property int searchTypeIndex: Math.max(0, ["songs", "playlists", "albums", "artists", "videos"].indexOf(backend.searchResultType))
    readonly property real cutoutDepth: Screen.hasCutouts ? Math.max(0, Screen.topCutout.y + Screen.topCutout.height) : 0
    readonly property real safeTopInset: orientation === Orientation.Portrait ? cutoutDepth : 0
    readonly property real safeLeftInset: orientation === Orientation.Landscape ? cutoutDepth : 0
    readonly property real safeRightInset: orientation === Orientation.LandscapeInverted ? cutoutDepth : 0
    readonly property real safeBottomInset: orientation === Orientation.PortraitInverted ? cutoutDepth : 0
    readonly property bool selectionActionsReady: backend.ready && backend.canRateSongs
        && !backend.searchBusy && !backend.searchShowsPlaylists
        && ((backend.searchResultType === "songs" && searchTypeIndex === 0)
            || (backend.searchResultType === "videos" && searchTypeIndex === 4))
        && backend.hasSearched && !backend.errorMessage.length && !backend.mixBusy && backend.songs.count > 0
    allowedOrientations: Orientation.All

    function searchTypeLabel() {
        return [qsTr("Songs"), qsTr("Playlists"), qsTr("Albums"), qsTr("Artists"), qsTr("Videos")][searchTypeIndex] || qsTr("Songs")
    }

    function chooseSearchType(key) {
        var index = ["songs", "playlists", "albums", "artists", "videos"].indexOf(key)
        if (index < 0 || (key === "playlists" && !backend.canRateSongs))
            return
        clearSongSelection()
        searchTypeIndex = index
    }

    function selectedSearchFilter() {
        return ["songs", "playlists", "albums", "artists", "videos"][searchTypeIndex] || "songs"
    }

    function resultTitle() {
        if (backend.searchResultType === "videos") return qsTr("Videos")
        if (backend.searchResultType === "albums") return qsTr("Albums")
        if (backend.searchResultType === "artists") return qsTr("Artists")
        return backend.searchShowsPlaylists ? qsTr("Playlists") : qsTr("Songs")
    }

    function openCollection(item) {
        if (!backend.searchShowsCollections)
            return
        pageStack.push(Qt.resolvedUrl("ContentPage.qml"), {
            backend: page.backend, kind: backend.searchResultType === "albums" ? "album" : "artist",
            browseId: item.browseId, title: item.title
        })
    }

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
        anchors.topMargin: page.safeTopInset
        anchors.left: parent.left
        anchors.leftMargin: page.safeLeftInset
        anchors.right: parent.right
        anchors.rightMargin: page.safeRightInset
        anchors.bottom: selectionBar.top
        anchors.bottomMargin: page.safeBottomInset
        model: backend.searchShowsCollections ? backend.searchCollections
             : backend.searchShowsPlaylists ? backend.searchPlaylists : backend.songs
        clip: true
        BrowseMenu {
            backend: page.backend
            currentDestination: "search"
            showSelectSongs: ((backend.searchResultType === "songs" && page.searchTypeIndex === 0)
                || (backend.searchResultType === "videos" && page.searchTypeIndex === 4)) && !backend.searchShowsPlaylists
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
            Item {
                id: typeHost
                width: parent.width
                // ContextMenu is bottom-anchored to its host. Growing the host
                // puts every option below the button, without ComboBox recentering.
                height: typeButton.height + (typeMenu.parent === typeHost ? typeMenu.height : 0)
                ValueButton {
                    id: typeButton
                    width: parent.width
                    label: qsTr("Search for")
                    value: page.searchTypeLabel() + " ▾"
                    onClicked: {
                        page.forceActiveFocus()
                        if (typeMenu.active)
                            typeMenu.close()
                        else {
                            list.positionViewAtBeginning()
                            typeMenu.open(typeHost)
                        }
                    }
                }
                ContextMenu {
                    id: typeMenu
                    MenuItem { text: qsTr("Songs"); onClicked: page.chooseSearchType("songs") }
                    MenuItem {
                        text: qsTr("Playlists")
                        enabled: backend.canRateSongs
                        onClicked: page.chooseSearchType("playlists")
                    }
                    MenuItem { text: qsTr("Albums"); onClicked: page.chooseSearchType("albums") }
                    MenuItem { text: qsTr("Artists"); onClicked: page.chooseSearchType("artists") }
                    MenuItem { text: qsTr("Videos"); onClicked: page.chooseSearchType("videos") }
                }
            }
            TextField {
                id: query
                width: parent.width
                enabled: backend.ready
                placeholderText: page.searchTypeIndex === 4 ? qsTr("Search videos")
                    : page.searchTypeIndex === 2 ? qsTr("Search albums")
                    : page.searchTypeIndex === 3 ? qsTr("Search artists")
                    : page.searchTypeIndex === 1 ? qsTr("Search playlists") : qsTr("Search songs")
                label: page.searchTypeIndex === 4 ? qsTr("Video or artist")
                    : page.searchTypeIndex === 2 ? qsTr("Album name")
                    : page.searchTypeIndex === 3 ? qsTr("Artist name")
                    : page.searchTypeIndex === 1 ? qsTr("Playlist name") : qsTr("Song or artist")
                EnterKey.iconSource: "image://theme/icon-m-search"
                EnterKey.enabled: !backend.searchBusy && text.trim().length > 0
                    && (page.searchTypeIndex !== 1 || backend.canRateSongs)
                EnterKey.onClicked: {
                    focus = false
                    backend.search(text, page.selectedSearchFilter())
                }
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Search")
                enabled: backend.ready && !backend.searchBusy && query.text.trim().length > 0
                    && (page.searchTypeIndex !== 1 || backend.canRateSongs)
                onClicked: {
                    query.focus = false
                    backend.search(query.text, page.selectedSearchFilter())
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
            SectionHeader { text: page.resultTitle() }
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
                text: backend.searchResultType === "videos" ? qsTr("No videos found.")
                    : backend.searchResultType === "albums" ? qsTr("No albums found.")
                    : backend.searchResultType === "artists" ? qsTr("No artists found.")
                    : backend.searchShowsPlaylists ? qsTr("No playlists found.") : qsTr("No songs found.")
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
                : !backend.searchShowsCollections && !backend.searchShowsPlaylists && backend.currentSong.videoId === model.videoId)
            property var songData: backend.searchShowsCollections || backend.searchShowsPlaylists ? ({}) : ({videoId: model.videoId, title: model.title,
                                     subtitle: model.subtitle, thumbnail: model.thumbnail,
                                     duration: model.duration, album: model.album,
                                     likeStatus: model.likeStatus, albumId: model.albumId,
                                     artistLinksJson: model.artistLinksJson, playable: true})
            menu: backend.searchShowsCollections || backend.searchShowsPlaylists || page.selectingSongs ? null : songMenu
            Component {
                id: songMenu
                TrackActions { backend: page.backend; song: songItem.songData }
            }
            onClicked: {
                if (page.selectingSongs)
                    page.toggleSongSelection(index)
                else if (backend.searchShowsCollections)
                    page.openCollection(model)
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
                    liked: !backend.searchShowsCollections && !backend.searchShowsPlaylists && backend.ratingFor(songItem.songData) === "LIKE"
                }
                Label {
                    width: parent.width
                    visible: !backend.searchShowsPlaylists
                    text: visible ? model.subtitle + (backend.searchShowsCollections
                        ? (model.year ? " · " + model.year : "")
                        : (model.duration ? " · " + model.duration : "")) : ""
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
        onSearchResultTypeChanged: {
            page.searchTypeIndex = Math.max(0, ["songs", "playlists", "albums", "artists", "videos"].indexOf(backend.searchResultType))
            page.clearSongSelection()
        }
        onPlaylistSaveChanged: {
            if (page.selectionSaveRequest === backend._playlistSaveRequest
                    && (backend.playlistSave.outcome === "verified" || backend.playlistSave.outcome === "created"))
                page.clearSongSelection()
        }
    }
}
