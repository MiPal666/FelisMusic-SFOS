import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."
import "../SearchOptions.js" as SearchOptions

Page {
    id: page
    PageWatermark { }
    objectName: "felismusic-search"
    property var originTarget: null
    property var backend
    property bool selectingSongs: false
    property var selectedSongIndices: []
    property int selectionSaveRequest: -1
    property bool reloadOriginSearch: false
    property string queryText: ""
    property string searchFilter: backend.searchResultType
    property string searchScope: backend.searchResultScope
    readonly property real cutoutDepth: Screen.hasCutouts ? Math.max(0, Screen.topCutout.y + Screen.topCutout.height) : 0
    readonly property real safeTopInset: orientation === Orientation.Portrait ? cutoutDepth : 0
    readonly property real safeLeftInset: orientation === Orientation.Landscape ? cutoutDepth : 0
    readonly property real safeRightInset: orientation === Orientation.LandscapeInverted ? cutoutDepth : 0
    readonly property real safeBottomInset: orientation === Orientation.PortraitInverted ? cutoutDepth : 0
    readonly property bool selectionActionsReady: backend.ready && backend.canRateSongs
        && !backend.searchBusy && backend.searchResultType === searchFilter && backend.searchResultScope === searchScope
        && backend.hasSearched && !backend.errorMessage.length && !backend.mixBusy && backend.searchResults.count > 0
        && backend.searchSnapshot().some(function(item) { return item.playable })
    allowedOrientations: Orientation.All

    SourceFocus {
        id: sourceFocus
        backend: page.backend
        target: page.originTarget
        context: page.originContext()
        listView: list
        active: page.status === PageStatus.Active
        items: backend.searchSnapshot()
        revision: backend.searchResults.count
        loaded: backend.hasSearched
        loading: backend.searchBusy
        hasMore: false
        failed: backend.hasSearched && !backend.searchBusy && backend.searchResults.count === 0 && !!backend.errorMessage.length
    }

    function originContext() {
        return {destination: "search", query: backend.searchResultQuery, filter: backend.searchResultType, scope: backend.searchResultScope, title: qsTr("Search")}
    }

    function chooseSearchType(key) {
        if (SearchOptions.types(searchScope).indexOf(key) < 0)
            return
        clearSongSelection()
        searchFilter = key
    }

    function chooseSearchScope(key) {
        if (["catalog", "library", "uploads"].indexOf(key) < 0 || (key !== "catalog" && !backend.canRateSongs))
            return
        clearSongSelection()
        searchScope = key
        if (SearchOptions.types(key).indexOf(searchFilter) < 0)
            searchFilter = "all"
    }

    function selectedSearchFilter() {
        return SearchOptions.types(searchScope).indexOf(searchFilter) >= 0 ? searchFilter : "all"
    }

    function clearSongSelection() {
        selectingSongs = false
        selectedSongIndices = []
        selectionSaveRequest = -1
    }

    function toggleSongSelection(index) {
        if (!selectingSongs || !selectionActionsReady || index < 0 || index >= backend.searchResults.count
                || !backend.searchResults.get(index).playable)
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
        for (var i = 0; i < backend.searchResults.count; ++i) {
            if (backend.searchResults.get(i).playable)
                indices.push(i)
        }
        selectionSaveRequest = -1
        selectedSongIndices = indices
    }

    function selectedSongs() {
        if (!selectingSongs || !selectionActionsReady)
            return []
        var songs = []
        for (var i = 0; i < backend.searchResults.count; ++i) {
            if (selectedSongIndices.indexOf(i) >= 0 && backend.searchResults.get(i).playable)
                songs.push(backend.sourceSong(backend.searchResults.get(i), originContext(), i))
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

    function playResult(index) {
        var snapshot = backend.searchSnapshot()
        if (index < 0 || index >= snapshot.length || !snapshot[index].playable)
            return false
        var target = snapshot.slice(0, index).filter(function(item) { return item.playable }).length
        var songs = snapshot.map(function(item, row) { return backend.sourceSong(item, page.originContext(), row) })
            .filter(function(item) { return item.playable })
        if (!backend.startQueue(songs, target, "", qsTr("Search")))
            return false
        pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: page.backend})
        return true
    }

    onSearchFilterChanged: clearSongSelection()
    onSearchScopeChanged: clearSongSelection()
    onSelectionActionsReadyChanged: { if (!selectionActionsReady) clearSongSelection() }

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
        model: backend.searchResults
        clip: true
        BrowseMenu {
            backend: page.backend
            currentDestination: "search"
            showSelectSongs: page.selectionActionsReady && !page.selectingSongs
            selectSongsEnabled: page.selectionActionsReady
            onSelectSongsRequested: { page.forceActiveFocus(); page.selectingSongs = true }
            showSelectAllSongs: page.selectionActionsReady
            selectAllSongsEnabled: page.selectionActionsReady
            onSelectAllSongsRequested: page.selectAllSongs()
            showSelectionQueueActions: page.selectingSongs
            selectionQueueEnabled: page.selectionActionsReady && page.selectedSongIndices.length > 0
            onSelectionQueueRequested: page.enqueueSelectedSongs(next)
            showSelectionSave: page.selectingSongs
            selectionSaveEnabled: page.selectionActionsReady && page.selectedSongIndices.length > 0
                && !backend.playlistSave.pending && page.selectedSongs().every(function(song) { return song.kind !== "episode" })
            onSelectionSaveRequested: {
                if (page.beginSelectedSongsSave())
                    pageStack.push(Qt.resolvedUrl("SavePlaylistPage.qml"), {backend: page.backend})
            }
        }
        header: StableListHeader {
            active: page.status === PageStatus.Active
            view: list
            width: list.width
            spacing: Theme.paddingSmall
            PageHeader { title: qsTr("Search") }
            InlineChoice {
                id: scopeChoice
                width: parent.width
                label: qsTr("Search in")
                selectedKey: page.searchScope
                options: [
                    {key: "catalog", title: SearchOptions.scopeTitle("catalog")},
                    {key: "library", title: SearchOptions.scopeTitle("library"), enabled: backend.canRateSongs},
                    {key: "uploads", title: SearchOptions.scopeTitle("uploads"), enabled: backend.canRateSongs}
                ]
                onOpening: { typeChoice.close(); page.forceActiveFocus(); list.positionViewAtBeginning() }
                onChosen: page.chooseSearchScope(key)
            }
            InlineChoice {
                id: typeChoice
                width: parent.width
                label: qsTr("Search for")
                visible: page.searchScope !== "uploads"
                selectedKey: page.selectedSearchFilter()
                options: SearchOptions.filterOptions(page.searchScope)
                onOpening: { scopeChoice.close(); page.forceActiveFocus(); list.positionViewAtBeginning() }
                onChosen: page.chooseSearchType(key)
            }
            TextField {
                width: parent.width
                enabled: backend.ready
                text: page.queryText
                onTextChanged: page.queryText = text
                placeholderText: qsTr("Search YouTube Music")
                label: qsTr("Search text")
                EnterKey.iconSource: "image://theme/icon-m-search"
                EnterKey.enabled: backend.ready && !backend.searchBusy && text.trim().length > 0
                    && (page.searchScope === "catalog" || backend.canRateSongs)
                EnterKey.onClicked: {
                    focus = false
                    backend.search(text, page.selectedSearchFilter(), page.searchScope)
                }
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Search")
                enabled: backend.ready && !backend.searchBusy && page.queryText.trim().length > 0
                    && (page.searchScope === "catalog" || backend.canRateSongs)
                onClicked: {
                    page.forceActiveFocus()
                    backend.search(page.queryText, page.selectedSearchFilter(), page.searchScope)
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
            ListCount {
                kind: backend.searchResultType
                sourceModel: backend.searchResults
                partial: backend.searchBusy || !!backend.errorMessage.length
                visible: backend.hasSearched && (!backend.searchBusy || list.count > 0)
            }
            SectionHeader {
                text: SearchOptions.typeTitle(backend.searchResultType) + " · " + SearchOptions.scopeTitle(backend.searchResultScope)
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
                visible: backend.hasSearched && !backend.searchBusy && list.count === 0 && backend.errorMessage.length === 0
                text: qsTr("No results found.")
                color: Theme.secondaryColor
                font.pixelSize: Theme.fontSizeSmall
            }
        }
        delegate: ListItem {
            id: resultRow
            width: list.width
            contentHeight: Theme.itemSizeMedium + Theme.paddingSmall
            readonly property var item: backend.searchResults.get(index)
            readonly property bool selectedSong: page.selectingSongs && page.selectedSongIndices.indexOf(index) >= 0
            enabled: !page.selectingSongs || model.playable
            opacity: enabled ? 1 : Theme.opacityLow
            highlighted: sourceFocus.highlightedIndex === index || down || menuOpen || (page.selectingSongs ? selectedSong
                : model.playable && backend.currentSong.videoId === model.videoId)
            menu: page.selectingSongs ? null : model.playable ? trackMenu : collectionMenu
            Component { id: trackMenu; TrackActions { backend: page.backend; song: backend.sourceSong(resultRow.item, page.originContext(), index) } }
            Component { id: collectionMenu; CollectionActions { backend: page.backend; item: resultRow.item } }
            onClicked: {
                if (page.selectingSongs) page.toggleSongSelection(index)
                else if (model.playable) page.playResult(index)
                else backend.openResultRequested(resultRow.item)
            }
            MoreButton {
                id: rowMore
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                visible: !page.selectingSongs && !!resultRow.menu
                onClicked: resultRow.openMenu()
            }
            Label {
                id: selectionMark
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                visible: page.selectingSongs && model.playable
                text: resultRow.selectedSong ? "✓" : "○"
                color: resultRow.selectedSong ? Theme.highlightColor : Theme.secondaryColor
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
                anchors.right: selectionMark.visible ? selectionMark.left : rowMore.visible ? rowMore.left : parent.right
                anchors.rightMargin: selectionMark.visible || rowMore.visible ? Theme.paddingMedium : Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                SongTitle {
                    width: parent.width
                    text: model.title
                    color: resultRow.highlighted ? Theme.highlightColor : Theme.primaryColor
                    liked: model.playable && backend.ratingFor(resultRow.item) === "LIKE"
                }
                Label {
                    width: parent.width
                    text: SearchOptions.typeTitle(model.kind) + (model.subtitle ? " · " + model.subtitle : "")
                        + (model.duration ? " · " + model.duration : model.year ? " · " + model.year : "")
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
    PlaybackBar { id: player; width: parent.width; anchors.bottom: parent.bottom; backend: page.backend }
    Connections {
        target: backend
        onSearchBusyChanged: { if (backend.searchBusy) page.clearSongSelection() }
        onSearchResultTypeChanged: { page.searchFilter = backend.searchResultType; page.clearSongSelection() }
        onSearchResultScopeChanged: { page.searchScope = backend.searchResultScope; page.clearSongSelection() }
        onPlaylistSaveChanged: {
            if (page.selectionSaveRequest === backend._playlistSaveRequest
                    && (backend.playlistSave.outcome === "verified" || backend.playlistSave.outcome === "created"))
                page.clearSongSelection()
        }
    }
    Component.onCompleted: {
        if (reloadOriginSearch) backend.search(queryText, selectedSearchFilter(), searchScope)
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
