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
    initialPage: Component { MainPage { backend: bridge } }
    cover: Component { CoverPage { backend: bridge } }

    function navigate(destination) {
        var routes = {library: "MainPage.qml", search: "SearchPage.qml",
                      queue: "QueuePage.qml", account: "AccountPage.qml", navigation: "NavigationPage.qml",
                      about: "AboutPage.qml", playlists: "LibraryPage.qml",
                      songs: "CatalogPage.qml", albums: "CatalogPage.qml", artists: "CatalogPage.qml",
                      liked: "CatalogPage.qml", history: "CatalogPage.qml", mixes: "CatalogPage.qml"}
        if (!routes.hasOwnProperty(destination))
            return false
        if (!Navigation.available(destination, bridge))
            return false
        var existing = pageStack.find(function(candidate) {
            return candidate.objectName === "felismusic-" + destination
        })
        if (existing) {
            if (existing !== pageStack.currentPage)
                pageStack.pop(existing)
            return true
        }
        var properties = {backend: bridge}
        if (["songs", "albums", "artists", "liked", "history", "mixes"].indexOf(destination) >= 0)
            properties.category = destination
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

    Connections {
        target: bridge
        onNavigateRequested: app.navigate(destination)
    }
}
