import QtQuick 2.6
import Sailfish.Silica 1.0
import "pages"
import "cover"
import "Navigation.js" as Navigation

ApplicationWindow {
    id: app
    allowedOrientations: defaultAllowedOrientations
    Backend { id: bridge }
    SystemPlayer { backend: bridge }
    Rectangle {
        parent: app.contentItem
        anchors.centerIn: parent
        z: 1000
        width: Math.min(parent.width - 2 * Theme.horizontalPageMargin, Theme.itemSizeHuge * 3)
        height: linkNotice.height + 2 * Theme.paddingLarge
        radius: Theme.paddingSmall
        color: Theme.highlightDimmerColor
        visible: bridge.linkMessage.length > 0
        Label {
            id: linkNotice
            x: Theme.paddingLarge
            width: parent.width - 2 * x
            anchors.verticalCenter: parent.verticalCenter
            text: bridge.linkMessage
            wrapMode: Text.Wrap
            horizontalAlignment: Text.AlignHCenter
            color: Theme.primaryColor
        }
    }
    initialPage: Component { MainPage { backend: bridge } }
    cover: Component { CoverPage { backend: bridge } }

    function navigate(destination) {
        var routes = {library: "MainPage.qml", search: "SearchPage.qml",
                      queue: "QueuePage.qml", account: "AccountPage.qml", navigation: "NavigationPage.qml",
                      about: "AboutPage.qml", uploads: "CatalogPage.qml", playlists: "LibraryPage.qml",
                      songs: "CatalogPage.qml", albums: "CatalogPage.qml", artists: "CatalogPage.qml",
                      profiles: "CatalogPage.qml", podcasts: "CatalogPage.qml", liked: "CatalogPage.qml", history: "CatalogPage.qml", mixes: "CatalogPage.qml"}
        if (!routes.hasOwnProperty(destination))
            return false
        if (!Navigation.available(destination, bridge))
            return false
        var existing = pageStack.find(function(candidate) {
            return candidate.objectName === "felismusic-" + destination
        })
        if (existing) {
            // A new visit refreshes Likes, including changes outside this app.
            // Returning from Info/save with an ordinary pop keeps its selection.
            if (destination === "liked" && existing !== pageStack.currentPage)
                existing.catalogDirty = true
            if (existing !== pageStack.currentPage)
                pageStack.pop(existing)
            return true
        }
        var properties = {backend: bridge}
        if (["songs", "albums", "artists", "liked", "history", "mixes", "profiles", "podcasts"].indexOf(destination) >= 0)
            properties.category = destination
        if (destination === "uploads") properties.category = "upload_albums"
        if (destination === "navigation") {
            var current = pageStack.currentPage ? pageStack.currentPage.objectName : ""
            properties.currentDestination = current.indexOf("felismusic-") === 0 ? current.slice(11) : ""
        }
        var target = Qt.resolvedUrl("pages/" + routes[destination])
        var root = pageStack.find(function(candidate) {
            return candidate.objectName === "felismusic-library"
        })
        if (destination !== "navigation" && destination !== "account" && destination !== "about"
                && root && pageStack.currentPage !== root)
            pageStack.replaceAbove(root, target, properties)
        else
            pageStack.push(target, properties)
        return true
    }

    function openResult(item) {
        if (!item || !bridge.ready)
            return false
        if (item.kind === "playlist" && item.playlistId) {
            pageStack.push(Qt.resolvedUrl("pages/PlaylistPage.qml"), {
                backend: bridge, playlistId: item.playlistId, title: item.title || ""
            })
            return true
        }
        if (["album", "artist", "upload_album", "upload_artist", "podcast", "profile"].indexOf(item.kind) < 0)
            return false
        var id = item.kind === "podcast" ? item.playlistId || item.browseId : item.browseId
        if (!id) return false
        var properties = {backend: bridge, kind: item.kind, browseId: id, title: item.title || ""}
        if (item.kind === "profile") properties.section = "auto"
        if (item.kind === "upload_artist") properties.suppliedRadioId = item.radioId || ""
        pageStack.push(Qt.resolvedUrl("pages/ContentPage.qml"), properties)
        return true
    }

    Connections {
        target: bridge
        onNavigateRequested: app.navigate(destination)
        onOpenResultRequested: app.openResult(item)
    }
}
