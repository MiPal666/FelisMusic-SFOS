import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    objectName: isUploads ? "felismusic-uploads" : "felismusic-" + category
    property var originTarget: null
    property var backend
    property string category
    readonly property bool isUploads: category.indexOf("upload_") === 0
    property string sortOrder: category === "liked" ? "" : "recently_added"
    property var likedDefault: []
    property var likedSortOrders: ({})
    readonly property bool sortable: ["songs", "albums", "artists", "liked", "upload_songs", "upload_albums", "upload_artists", "profiles", "podcasts"].indexOf(category) >= 0
    readonly property var sortOptions: [
        {key: category === "liked" ? "" : "recently_added",
         title: (category === "liked" || category === "profiles") ? qsTr("YTM default") : qsTr("Recently added")},
        {key: "a_to_z", title: qsTr("A–Z")},
        {key: "z_to_a", title: qsTr("Z–A")}
    ]
    readonly property bool songList: category === "songs" || category === "liked" || category === "history" || category === "upload_songs"
    readonly property string pageTitle: category === "upload_songs" ? qsTr("Uploaded songs")
                                     : category === "upload_albums" ? qsTr("Uploaded albums")
                                     : category === "upload_artists" ? qsTr("Uploaded artists")
                                     : category === "profiles" ? qsTr("Profiles")
                                     : category === "podcasts" ? qsTr("Podcasts")
                                     : category === "songs" ? qsTr("Songs")
                                     : category === "liked" ? qsTr("Liked Music")
                                     : category === "history" ? qsTr("History")
                                     : category === "mixes" ? qsTr("Mixes for you")
                                     : category === "albums" ? qsTr("Albums") : qsTr("Artists")
    property var selection: []
    property bool selectingSongs: false
    property var selectedSongIndices: []
    property int selectionSaveRequest: -1
    property int sourcePlaybackRequest: -1
    property int request: -1
    property bool busy: false
    property bool loaded: false
    property int ratingsAtRequest: -1
    property bool catalogDirty: false
    property string errorText: ""
    readonly property real cutoutDepth: Screen.hasCutouts ? Math.max(0, Screen.topCutout.y + Screen.topCutout.height) : 0
    readonly property real safeTopInset: orientation === Orientation.Portrait ? cutoutDepth : 0
    readonly property real safeLeftInset: orientation === Orientation.Landscape ? cutoutDepth : 0
    readonly property real safeRightInset: orientation === Orientation.LandscapeInverted ? cutoutDepth : 0
    readonly property real safeBottomInset: orientation === Orientation.PortraitInverted ? cutoutDepth : 0
    readonly property bool selectionActionsReady: songList && backend.ready && backend.canRateSongs
        && loaded && !busy && !errorText.length && !backend.mixBusy
        && selection.some(function(song) { return song.playable })
    allowedOrientations: Orientation.All

    SourceFocus {
        id: sourceFocus
        backend: page.backend
        target: page.originTarget
        context: page.originContext()
        listView: list
        active: page.status === PageStatus.Active
        items: page.selection
        loaded: page.loaded
        loading: page.busy
        hasMore: page.busy
        failed: !!page.errorText.length
    }

    function originContext() {
        return {destination: isUploads ? "uploads" : category, category: category, order: sortOrder, title: pageTitle}
    }

    function cancelSourcePlayback() {
        if (sourcePlaybackRequest >= 0 && sourcePlaybackRequest === backend._mixRequest && backend.mixBusy)
            backend.cancelMix()
        sourcePlaybackRequest = -1
    }

    function startSourcePlayback(action) {
        if (["liked", "songs"].indexOf(category) < 0 || !selectionActionsReady || selectingSongs)
            return false
        if (action === "shuffle") {
            if (!backend.shuffleCollection(selection, category === "liked" ? "LM" : "", pageTitle, originContext()))
                return false
            pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: page.backend})
            return true
        }
        if (action !== "mix" || category !== "liked" || !backend.startCollectionMix("LL", pageTitle, "liked", originContext()))
            return false
        sourcePlaybackRequest = backend._mixRequest
        return true
    }

    function changeUploadSection(key) {
        if (!isUploads || ["upload_songs", "upload_albums", "upload_artists"].indexOf(key) < 0 || key === category)
            return
        cancelSourcePlayback()
        category = key
        sortOrder = "recently_added"
        reload()
        list.positionViewAtBeginning()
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
        var songs = selection
        for (var i = 0; i < songs.length; ++i) {
            if (songs[i].playable)
                indices.push(i)
        }
        selectionSaveRequest = -1
        selectedSongIndices = indices
    }

    function selectedSongs() {
        if (!selectingSongs || !selectionActionsReady)
            return []
        var songs = []
        for (var i = 0; i < selection.length; ++i)
            if (selectedSongIndices.indexOf(i) >= 0)
                songs.push(backend.sourceSong(selection[i], originContext(), i))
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

    onSelectionChanged: clearSongSelection()
    onCategoryChanged: clearSongSelection()
    onSelectionActionsReadyChanged: {
        if (!selectionActionsReady)
            clearSongSelection()
    }

    function reload() {
        cancelSourcePlayback()
        catalogDirty = false
        busy = true
        loaded = false
        errorText = ""
        rows.clear()
        selection = []
        likedDefault = []
        likedSortOrders = ({})
        ratingsAtRequest = backend._ratingRequest
        request = sortable && category !== "liked" ? backend.loadCatalog(category, sortOrder) : backend.loadCatalog(category)
        if (request < 0) {
            busy = false
            errorText = qsTr("Sign in to open this list.")
        }
    }
    function changeSort(order) {
        if (!sortable || busy || sortOptions.every(function(option) { return option.key !== order })
                || sortOrder === order)
            return
        cancelSourcePlayback()
        if (category === "liked" && (!loaded || errorText.length || !likedSortOrders.a_to_z))
            return
        clearSongSelection()
        sortOrder = order
        if (category === "liked")
            applyLikedSort()
        else
            reload()
        list.positionViewAtBeginning()
    }

    function applyLikedSort() {
        if (category !== "liked" || busy || errorText.length || !likedSortOrders.a_to_z)
            return
        clearSongSelection()
        selection = sortOrder ? likedSortOrders[sortOrder].map(function(index) {
            return likedDefault[index]
        }) : likedDefault.slice()
        rows.clear()
        for (var i = 0; i < selection.length; ++i)
            rows.append(selection[i])
    }

    function cancelPending() {
        if (busy && !backend.sourceMatches("catalog", request)) {
            backend.cancelPage("catalog", request)
            request = -1
            busy = false
            loaded = false
        }
    }
    ListModel { id: rows }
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
        clip: true
        model: rows
        BrowseMenu {
            likedMusicLayout: page.category === "liked"
            songLibraryLayout: page.category === "songs"
            refreshBeforeSort: ["albums", "artists"].indexOf(page.category) >= 0
            uniformSpacing: ["songs", "albums", "artists", "mixes"].indexOf(page.category) >= 0
            backend: page.backend
            showSort: page.sortable && !page.isUploads && page.category !== "profiles" && page.category !== "podcasts" && !page.selectingSongs
            sortEnabled: backend.ready && backend.canRateSongs && !page.busy
                && (page.category !== "liked" || (page.loaded && !page.errorText.length
                    && !!page.likedSortOrders.a_to_z))
            onSortRequested: { if (list.headerItem) list.headerItem.openSort() }
            showSourcePlayback: ["liked", "songs"].indexOf(page.category) >= 0 && !page.selectingSongs
            sourceShuffleEnabled: page.selectionActionsReady
            showSourceMix: page.category === "liked"
            sourceMixEnabled: page.selectionActionsReady
            sourceShuffleText: page.category === "liked" ? qsTr("Shuffle liked music") : qsTr("Shuffle songs")
            sourceMixText: qsTr("Start liked music mix")
            onSourcePlaybackRequested: page.startSourcePlayback(action)
            showCollectionActions: page.category === "upload_songs" && !page.selectingSongs
            collectionReady: page.selectionActionsReady
            showSaveCollection: page.category === "upload_songs" && backend.canRateSongs && !page.selectingSongs
            saveCollectionEnabled: page.selectionActionsReady && !backend.playlistSave.pending
            onCollectionAction: {
                if (!page.selectionActionsReady) return
                if (action === "save") {
                    if (backend.beginPlaylistSelection(page.selection, page.pageTitle, true))
                        pageStack.push(Qt.resolvedUrl("SavePlaylistPage.qml"), {backend: page.backend})
                } else if (backend.playCollectionAction(action, page.selection, "", page.pageTitle, "", page.originContext())) {
                    pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: page.backend})
                }
            }
            showSelectSongs: page.songList && backend.canRateSongs && !page.selectingSongs
            selectSongsEnabled: page.selectionActionsReady
            onSelectSongsRequested: {
                if (page.selectionActionsReady)
                    page.selectingSongs = true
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
            showRefresh: true
            refreshEnabled: !page.busy
            onRefreshRequested: page.reload()
        }
        header: StableListHeader {
            active: page.status === PageStatus.Active
            function openSort() { sortChoice.open() }
            function closeSort() { sortChoice.close() }
            view: list
            width: list.width
            PageHeader {
                title: page.isUploads ? qsTr("Uploads") : page.pageTitle
                description: page.sortable ? page.sortOptions.filter(function(option) {
                    return option.key === page.sortOrder
                })[0].title : ""
            }
            InlineChoice {
                id: sortChoice
                width: parent.width
                showButton: false
                selectedKey: page.sortOrder
                options: page.sortOptions
                onOpening: list.positionViewAtBeginning()
                onChosen: page.changeSort(key)
            }
            InlineChoice {
                id: uploadSection
                width: parent.width
                visible: page.isUploads
                enabled: backend.ready && backend.canRateSongs
                label: qsTr("Section")
                selectedKey: page.category
                options: [
                    {key: "upload_albums", title: qsTr("Albums")},
                    {key: "upload_artists", title: qsTr("Artists")},
                    {key: "upload_songs", title: qsTr("Songs")}
                ]
                onOpening: { uploadSort.close(); page.forceActiveFocus(); list.positionViewAtBeginning() }
                onChosen: page.changeUploadSection(key)
            }
            InlineChoice {
                id: uploadSort
                width: parent.width
                visible: page.isUploads || page.category === "profiles" || page.category === "podcasts"
                enabled: backend.ready && backend.canRateSongs && !page.busy && !backend.mixBusy
                label: qsTr("Sort by")
                selectedKey: page.sortOrder
                options: page.sortOptions
                onOpening: { uploadSection.close(); page.forceActiveFocus(); list.positionViewAtBeginning() }
                onChosen: page.changeSort(key)
            }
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
                visible: page.busy && rows.count > 0
                text: page.songList ? qsTr("Loading the rest… You can already play.") : qsTr("Loading the rest…")
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                size: BusyIndicatorSize.Small
                running: page.busy || (page.sourcePlaybackRequest === backend._mixRequest && backend.mixBusy)
                visible: running
            }
            ListCount {
                kind: page.category
                count: rows.count
                partial: page.busy || !!page.errorText.length
                visible: page.loaded || rows.count > 0 || page.errorText.length > 0
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: page.errorText || backend.errorMessage
                visible: text.length > 0
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.highlightColor
            }
        }
        ViewPlaceholder {
            enabled: page.loaded && !page.busy && !page.errorText.length && rows.count === 0
            text: page.category === "profiles" ? qsTr("No profiles in your library.")
                : page.category === "podcasts" ? qsTr("No podcasts in your library.")
                : page.isUploads ? qsTr("No uploads in this section.")
                : page.category === "history" ? qsTr("No listening history yet.")
                : page.category === "mixes" ? qsTr("No personalized mixes available.")
                : page.category === "liked" ? qsTr("No liked songs yet.")
                : page.category === "songs" ? qsTr("No songs in your library.")
                : page.category === "albums" ? qsTr("No albums in your library.") : qsTr("No artists in your library.")
        }
        delegate: ListItem {
            id: row
            width: list.width
            contentHeight: Theme.itemSizeMedium + (page.songList ? Theme.paddingSmall : 0)
            property var songData: ({kind: model.kind || "song", videoId: model.videoId, title: model.title, subtitle: model.subtitle,
                                     thumbnail: model.thumbnail, duration: model.duration, album: model.album,
                                     albumId: model.albumId, artistLinksJson: model.artistLinksJson,
                                     likeStatus: model.likeStatus, playable: model.playable})
            enabled: !page.songList || model.playable
            opacity: enabled ? 1 : Theme.opacityLow
            readonly property bool artistRow: !page.songList && model.kind === "artist"
            readonly property bool albumRow: !page.songList && ["album", "upload_album"].indexOf(model.kind) >= 0
            readonly property bool selectedSong: page.selectingSongs && page.selectedSongIndices.indexOf(index) >= 0
            highlighted: sourceFocus.highlightedIndex === index || down || menuOpen || (page.selectingSongs ? selectedSong
                : page.songList && !!model.videoId && backend.currentSong.videoId === model.videoId)
            menu: page.selectingSongs || row.albumRow || row.artistRow ? null : page.songList ? songMenu : (page.isUploads || page.category === "profiles" || page.category === "podcasts") ? collectionMenu : null
            Component { id: songMenu; TrackActions { backend: page.backend; song: backend.sourceSong(row.songData, page.originContext(), index) } }
            Component { id: collectionMenu; CollectionActions { backend: page.backend; item: rows.get(index) } }
            onPressAndHold: {
                if (!page.selectingSongs) {
                    if (row.albumRow) albumActions.show(model)
                    else if (row.artistRow) artistActions.show(model)
                }
            }
            onClicked: {
                if (page.selectingSongs) {
                    page.toggleSongSelection(index)
                } else if (page.songList) {
                    if (backend.startQueue(page.selection, index, "", page.pageTitle, false, page.originContext())) {
                        backend.bindSource("catalog", page.request, page.busy, false, page.category === "upload_songs")
                        pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: page.backend})
                    }
                } else if (page.isUploads || page.category === "profiles" || page.category === "podcasts") {
                    backend.openResultRequested(rows.get(index))
                } else if (page.category === "mixes") {
                    pageStack.push(Qt.resolvedUrl("PlaylistPage.qml"), {
                        backend: page.backend, playlistId: model.browseId, title: model.title
                    })
                } else {
                    pageStack.push(Qt.resolvedUrl("ContentPage.qml"), {
                        backend: page.backend, kind: model.kind, browseId: model.browseId, title: model.title
                    })
                }
            }
            MoreButton {
                id: rowMore
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                visible: !page.selectingSongs && (row.albumRow || row.artistRow || !!row.menu)
                onClicked: {
                    if (row.albumRow) albumActions.show(model)
                    else if (row.artistRow) artistActions.show(model)
                    else row.openMenu()
                }
            }
            Label {
                id: selectionMark
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                visible: page.selectingSongs && model.playable
                text: row.selectedSong ? "✓" : "○"
                color: row.selectedSong ? Theme.highlightColor : Theme.secondaryColor
            }
            Image {
                id: artwork
                x: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                width: Theme.itemSizeSmall
                height: width
                source: model.thumbnail
                asynchronous: true
                fillMode: Image.PreserveAspectCrop
            }
            Column {
                anchors.left: artwork.right
                anchors.leftMargin: Theme.paddingMedium
                anchors.right: selectionMark.visible ? selectionMark.left : rowMore.visible ? rowMore.left : parent.right
                anchors.rightMargin: selectionMark.visible || rowMore.visible ? Theme.paddingMedium : Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                SongTitle {
                    width: parent.width
                    text: model.title || qsTr("Untitled")
                    color: row.highlighted ? Theme.highlightColor : Theme.primaryColor
                    liked: page.songList && backend.ratingFor(row.songData) === "LIKE"
                }
                Label {
                    width: parent.width
                    text: model.subtitle + (page.songList && model.duration ? " · " + model.duration
                                           : model.year ? " · " + model.year : "")
                    visible: text.length > 0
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
    ArtistCollectionMenu { id: artistActions; backend: page.backend; owner: page }
    AlbumCollectionMenu { id: albumActions; backend: page.backend; owner: page }
    PlaybackBar { id: player; width: parent.width; anchors.bottom: parent.bottom; backend: page.backend }
    Connections {
        target: backend
        onSourcePlaybackStarted: {
            if (request !== page.sourcePlaybackRequest) return
            page.sourcePlaybackRequest = -1
            pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: page.backend})
        }
        onPlaylistSaveChanged: {
            if (page.selectionSaveRequest === backend._playlistSaveRequest
                    && (backend.playlistSave.outcome === "verified" || backend.playlistSave.outcome === "created"))
                page.clearSongSelection()
        }
        onLikedRevisionChanged: {
            if (page.category !== "liked" || !backend.canRateSongs)
                return
            page.catalogDirty = true
            if (page.status === PageStatus.Active)
                page.reload()
        }
        onSongLibraryRevisionChanged: {
            if (page.category !== "songs" || !backend.canRateSongs)
                return
            page.catalogDirty = true
            if (page.status === PageStatus.Active)
                page.reload()
        }
        onAlbumLibraryRevisionChanged: {
            if (page.category !== "albums" || !backend.canRateSongs)
                return
            page.catalogDirty = true
            if (page.status === PageStatus.Active)
                page.reload()
        }
        onArtistSubscriptionRevisionChanged: {
            if (page.category !== "artists" || !backend.canRateSongs)
                return
            page.catalogDirty = true
            if (page.status === PageStatus.Active)
                page.reload()
        }
        onCatalogReady: {
            if (result.request !== page.request) return
            if (page.category === "liked") backend.rememberLikedRatings(result.items, page.ratingsAtRequest)
            if (result.replace === true) {
                page.clearSongSelection()
                page.selection = []
                rows.clear()
            }
            page.selection = page.selection.concat(result.items)
            for (var i = 0; i < result.items.length; ++i) rows.append(result.items[i])
            page.busy = result.more === true
            page.loaded = true
            if (page.category === "liked" && !page.busy && result.sortOrders) {
                page.likedDefault = page.selection.slice()
                page.likedSortOrders = result.sortOrders
                if (page.sortOrder)
                    page.applyLikedSort()
            }
        }
        onCatalogFailed: {
            if (result.request !== page.request) return
            page.busy = false
            page.errorText = rows.count > 0 ? qsTr("Only part of the list was loaded. Use Refresh to try again.")
                : qsTr("Could not load this list. Check the connection and sign-in.")
        }
    }
    onStatusChanged: {
        if (status === PageStatus.Active && ((catalogDirty && backend.canRateSongs)
                || (!loaded && !busy && !errorText.length))) reload()
        if (status === PageStatus.Deactivating) { cancelSourcePlayback(); cancelPending() }
    }
    Component.onDestruction: { cancelSourcePlayback(); cancelPending(); backend.closeBrowseView("catalog", request) }
    Connections {
        target: page
        onStatusChanged: {
            if (page.status !== PageStatus.Active && list.headerItem)
                list.headerItem.closeSort()
        }
    }

    Connections {
        target: page
        onStatusChanged: {
            if (page.status !== PageStatus.Deactivating || !list.contentItem) return
            var delegates = list.contentItem.children
            for (var i = 0; i < delegates.length; ++i)
                if (typeof delegates[i].closeMenu === "function") delegates[i].closeMenu()
        }
    }

}
