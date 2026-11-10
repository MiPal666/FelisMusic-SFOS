import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    objectName: ["liked", "history", "mixes"].indexOf(category) >= 0 ? "felismusic-" + category : ""
    property var backend
    property string category
    readonly property bool songList: category === "songs" || category === "liked" || category === "history"
    readonly property string pageTitle: category === "songs" ? qsTr("Songs")
                                     : category === "liked" ? qsTr("Liked Music")
                                     : category === "history" ? qsTr("History")
                                     : category === "mixes" ? qsTr("Mixes for you")
                                     : category === "albums" ? qsTr("Albums") : qsTr("Artists")
    property var selection: []
    property int request: -1
    property bool busy: false
    property bool loaded: false
    property bool catalogDirty: false
    property string errorText: ""
    allowedOrientations: Orientation.All

    function reload() {
        catalogDirty = false
        busy = true
        loaded = false
        errorText = ""
        rows.clear()
        selection = []
        request = backend.loadCatalog(category)
        if (request < 0) {
            busy = false
            errorText = qsTr("Sign in to open this list.")
        }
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
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: player.top
        clip: true
        model: rows
        BrowseMenu {
            backend: page.backend
            showRefresh: true
            refreshEnabled: !page.busy
            onRefreshRequested: page.reload()
        }
        header: Column {
            width: list.width
            PageHeader { title: page.pageTitle }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: page.busy && rows.count > 0
                text: (page.songList ? qsTr("%1 items loaded · Loading the rest… You can already play.")
                      : qsTr("%1 items loaded · Loading the rest…")).arg(rows.count)
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                size: BusyIndicatorSize.Small
                running: page.busy
                visible: running
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: page.errorText
                visible: text.length > 0
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.highlightColor
            }
        }
        ViewPlaceholder {
            enabled: page.loaded && !page.busy && !page.errorText.length && rows.count === 0
            text: page.category === "history" ? qsTr("No listening history yet.")
                : page.category === "mixes" ? qsTr("No personalized mixes available.")
                : page.category === "liked" ? qsTr("No liked songs yet.")
                : page.category === "songs" ? qsTr("No songs in your library.")
                : page.category === "albums" ? qsTr("No albums in your library.") : qsTr("No artists in your library.")
        }
        delegate: ListItem {
            id: row
            width: list.width
            contentHeight: Theme.itemSizeMedium + (page.songList ? Theme.paddingSmall : 0)
            property var songData: ({videoId: model.videoId, title: model.title, subtitle: model.subtitle,
                                     thumbnail: model.thumbnail, duration: model.duration, album: model.album,
                                     albumId: model.albumId, artistLinksJson: model.artistLinksJson,
                                     likeStatus: model.likeStatus, playable: model.playable})
            enabled: !page.songList || model.playable
            opacity: enabled ? 1 : Theme.opacityLow
            highlighted: down || menuOpen || (page.songList && !!model.videoId && backend.currentSong.videoId === model.videoId)
            menu: page.songList ? songMenu : null
            Component { id: songMenu; TrackActions { backend: page.backend; song: row.songData } }
            onClicked: {
                if (page.songList) {
                    if (backend.startQueue(page.selection, index, "", page.pageTitle)) {
                        backend.bindSource("catalog", page.request, page.busy)
                        pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: page.backend})
                    }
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
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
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
    PlaybackBar { id: player; width: parent.width; anchors.bottom: parent.bottom; backend: page.backend }
    Connections {
        target: backend
        onSongRatingsChanged: {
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
            page.selection = page.selection.concat(result.items)
            for (var i = 0; i < result.items.length; ++i) rows.append(result.items[i])
            page.busy = result.more === true
            page.loaded = true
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
        if (status === PageStatus.Deactivating) cancelPending()
    }
    Component.onDestruction: cancelPending()
}
