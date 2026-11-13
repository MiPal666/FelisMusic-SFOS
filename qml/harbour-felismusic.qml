import QtQuick 2.6
import Sailfish.Silica 1.0
import "pages"
import "cover"
import "Navigation.js" as Navigation
import "Origin.js" as Origin

ApplicationWindow {
    id: app
    allowedOrientations: defaultAllowedOrientations
    property bool startupAccountRoutePending: true
    property bool loginHomeRoutePending: false

    // Wait for both account verification and native page-stack transitions.
    // A saved valid account never visits Account during an ordinary launch.
    function applyAccountRoute() {
        if (!bridge.ready || bridge.accountBusy || pageStack.busy || !pageStack.currentPage)
            return
        if (loginHomeRoutePending) {
            loginHomeRoutePending = false
            startupAccountRoutePending = false
            if (bridge.accountName.length > 0) app.navigate("library")
        } else if (startupAccountRoutePending) {
            startupAccountRoutePending = false
            if (!bridge.accountName.length) app.navigate("account")
        }
    }
    Timer {
        id: accountRoute
        interval: 0
        onTriggered: app.applyAccountRoute()
    }
    Component.onCompleted: accountRoute.restart()
    Connections {
        target: pageStack
        onBusyChanged: accountRoute.restart()
        onCurrentPageChanged: accountRoute.restart()
    }
    Backend { id: bridge }
    SystemPlayer { backend: bridge }
    QuickSoundPanel {
        id: quickSound
        parent: app.contentItem
        backend: bridge
        orientation: pageStack.currentPage ? pageStack.currentPage.orientation : Orientation.Portrait
    }
    NavigationPanel {
        id: navigationPanel
        parent: app.contentItem
        backend: bridge
        orientation: app.orientation
    }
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
        if (destination === "navigation") {
            quickSound.close()
            var current = pageStack.currentPage ? pageStack.currentPage.objectName : ""
            navigationPanel.show(current.indexOf("felismusic-") === 0 ? current.slice(11) : "")
            Qt.inputMethod.hide()
            return true
        }
        navigationPanel.close()
        var routes = {library: "MainPage.qml", search: "SearchPage.qml",
                      queue: "QueuePage.qml", account: "AccountPage.qml", navigation: "NavigationPage.qml",
                      help: "HelpPage.qml", outputs: "OutputsPage.qml", about: "AboutPage.qml", uploads: "CatalogPage.qml", playlists: "LibraryPage.qml",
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
        if (destination !== "navigation" && destination !== "account" && destination !== "about" && destination !== "help"
                && root && pageStack.currentPage !== root)
            pageStack.replaceAbove(root, target, properties)
        else
            pageStack.push(target, properties)
        return true
    }

    function restoreSource(target) {
        var route = target ? Origin.route(target.context) : null
        if (!bridge.ready || !route) return false
        var key = Origin.key(target.context)
        var existing = pageStack.find(function(candidate) {
            return typeof candidate.originContext === "function" && Origin.key(candidate.originContext()) === key
        })
        if (existing) {
            if (route.page === "PlaylistPage.qml" && target.context.generated && /^(VL)?RD/.test(target.context.playlistId) && existing.request !== bridge._playlistRequest)
                target.reloadedMix = true
            if (route.page === "SearchPage.qml") {
                existing.queryText = target.context.query
                existing.searchFilter = target.context.filter
                existing.searchScope = target.context.scope
            }
            existing.originTarget = target
            existing.clearSongSelection()
            if (existing !== pageStack.currentPage) pageStack.pop(existing)
            return true
        }
        var properties = route.properties
        properties.backend = bridge
        properties.originTarget = target
        if (route.page === "PlaylistPage.qml") {
            properties.originReuse = bridge.playlistLoaded && bridge._playlistLibraryId === properties.playlistId.replace(/^VL/, "")
            target.reloadedMix = target.context.generated && /^(VL)?RD/.test(properties.playlistId) && !properties.originReuse
        }
        if (route.page === "SearchPage.qml") {
            properties.reloadOriginSearch = !bridge.hasSearched || bridge.searchBusy || key !== Origin.key({destination: "search",
                query: bridge.searchResultQuery, filter: bridge.searchResultType, scope: bridge.searchResultScope})
        }
        pageStack.push(Qt.resolvedUrl("pages/" + route.page), properties)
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
        onReadyChanged: accountRoute.restart()
        onAccountBusyChanged: accountRoute.restart()
        onLoginSucceeded: {
            app.loginHomeRoutePending = true
            accountRoute.restart()
        }
        onSoundControlsRequested: {
            navigationPanel.close()
            quickSound.opened = !quickSound.opened
            if (quickSound.opened) Qt.inputMethod.hide()
        }
        onNavigateRequested: { quickSound.close(); app.navigate(destination) }
        onOpenResultRequested: app.openResult(item)
        onSourceReturnRequested: app.restoreSource(origin)
    }
}
