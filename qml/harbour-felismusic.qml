import QtQuick 2.6
import Sailfish.Silica 1.0
import "pages"
import "cover"

ApplicationWindow {
    id: app
    allowedOrientations: defaultAllowedOrientations
    Backend { id: bridge }
    initialPage: Component { MainPage { backend: bridge } }
    cover: Component { CoverPage { backend: bridge } }

    function navigate(destination) {
        var routes = {library: "MainPage.qml", search: "SearchPage.qml",
                      queue: "QueuePage.qml", account: "AccountPage.qml", navigation: "NavigationPage.qml",
                      liked: "CatalogPage.qml", history: "CatalogPage.qml", mixes: "CatalogPage.qml"}
        if (!routes.hasOwnProperty(destination))
            return false
        if (destination === "queue" && bridge.queue.count === 0)
            return false
        if (destination === "search" && (!bridge.ready || bridge.accountBusy))
            return false
        if (["liked", "history", "mixes"].indexOf(destination) >= 0 && (!bridge.ready || bridge.accountBusy || !bridge.accountName.length))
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
        if (["liked", "history", "mixes"].indexOf(destination) >= 0)
            properties.category = destination
        if (destination === "navigation") {
            var current = pageStack.currentPage ? pageStack.currentPage.objectName : ""
            properties.currentDestination = current.indexOf("felismusic-") === 0 ? current.slice(11) : ""
        }
        var target = Qt.resolvedUrl("pages/" + routes[destination])
        if (pageStack.currentPage && pageStack.currentPage.objectName === "felismusic-navigation")
            pageStack.replace(target, properties)
        else
            pageStack.push(target, properties)
        return true
    }

    Connections {
        target: bridge
        onNavigateRequested: app.navigate(destination)
    }
}
