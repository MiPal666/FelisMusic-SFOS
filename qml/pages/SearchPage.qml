import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    objectName: "felismusic-search"
    property var backend
    allowedOrientations: Orientation.All

    SilicaListView {
        id: list
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: player.top
        model: backend.searchShowsPlaylists ? backend.searchPlaylists : backend.songs
        clip: true
        BrowseMenu {
            backend: page.backend
            currentDestination: "search"
        }
        header: Column {
            width: list.width
            spacing: Theme.paddingSmall
            PageHeader { title: qsTr("Search") }
            ComboBox {
                id: searchType
                width: parent.width
                currentIndex: backend.searchShowsPlaylists ? 1 : 0
                label: qsTr("Search for")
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
            highlighted: down || menuOpen || (!backend.searchShowsPlaylists && backend.currentSong.videoId === model.videoId)
            property var songData: backend.searchShowsPlaylists ? ({}) : ({videoId: model.videoId, title: model.title,
                                     subtitle: model.subtitle, thumbnail: model.thumbnail,
                                     duration: model.duration, album: model.album,
                                     likeStatus: model.likeStatus, albumId: model.albumId,
                                     artistLinksJson: model.artistLinksJson, playable: true})
            menu: backend.searchShowsPlaylists ? null : songMenu
            Component {
                id: songMenu
                TrackActions { backend: page.backend; song: songItem.songData }
            }
            onClicked: {
                if (backend.searchShowsPlaylists)
                    pageStack.push(Qt.resolvedUrl("PlaylistPage.qml"), {
                        backend: backend, playlistId: model.playlistId, title: model.title
                    })
                else if (backend.playSong(songItem.songData))
                    pageStack.push(Qt.resolvedUrl("QueuePage.qml"), {backend: backend})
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
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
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
    PlaybackBar {
        id: player
        width: parent.width
        anchors.bottom: parent.bottom
        backend: page.backend
    }
}
