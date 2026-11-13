import QtQuick 2.6
import Sailfish.Silica 1.0
import "Summary.js" as Summary

Item {
    id: actions
    anchors.fill: parent
    z: 600
    property var backend
    property var owner
    property var target: ({})
    property int request: -1
    property var songs: []
    property var header: ({})
    property string audioPlaylistId: ""
    property var controls: null
    property bool controlsUpdated: false
    property bool loading: false
    property bool loaded: false
    property string errorText: ""
    property string libraryError: ""
    readonly property bool opened: panel.opened
    readonly property bool matches: request >= 0 && request === backend._contentRequest
    readonly property bool collectionReady: matches && loaded && !loading && !errorText.length
        && !backend.mixBusy && songs.some(function(song) { return song.playable })
    readonly property string summaryText: Summary.text(header, loaded ? songs : null,
        loaded && !loading && !errorText.length, true, false)
    DelayedAction { id: removal; owner: actions.owner }

    function originContext() {
        return {destination:"content",kind:target.kind,browseId:target.browseId,
                section:"songs",order:"default",title:target.title}
    }
    function show(item) {
        if (!backend.ready || !item || ["album", "upload_album"].indexOf(item.kind) < 0 || !item.browseId) return
        if (removal.active) removal.cancel()
        if (request >= 0) backend.closeBrowseView("content", request)
        // Never retain ListModel.get() wrappers in reactive display bindings.
        target = {kind:item.kind,browseId:item.browseId,title:item.title || "",
                  thumbnail:item.thumbnail || "",subtitle:item.subtitle || "",year:item.year || ""}
        songs = []; header = ({}); controls = null; controlsUpdated = false
        audioPlaylistId = ""; errorText = ""; libraryError = ""; loaded = false; loading = true
        request = backend.loadContent(target.kind, target.browseId, "songs")
        panel.show()
    }
    function close() { panel.close() }
    function receive(result) {
        if (!matches || result.request !== request) return
        songs = songs.concat(result.items || [])
        header = result.header || ({})
        audioPlaylistId = result.audioPlaylistId || ""
        if (!controlsUpdated) controls = result.albumLibrary || null
        var copy = {}
        Object.keys(target).forEach(function(key) { copy[key] = target[key] })
        copy.title = result.title || target.title
        copy.thumbnail = result.thumbnail || target.thumbnail
        target = copy
        loaded = true
        loading = result.more === true
    }
    CollectionActionPanel {
        id: panel
        backend: actions.backend
        orientation: actions.owner ? actions.owner.orientation : Orientation.Portrait
        title: actions.target.title || ""
        collectionKind: actions.target.kind || "album"
        statusText: actions.errorText || actions.libraryError || (actions.loading ? qsTr("Loading album actions…") : "")
        publicLink: backend.publicLink(actions.target)
        collectionInformation: ({kind:actions.target.kind,browseId:actions.target.browseId,
            title:actions.target.title,thumbnail:actions.target.thumbnail,
            subtitle:actions.header.creator || actions.target.subtitle || "",
            year:actions.header.year || actions.target.year || "",summaryText:actions.summaryText,
            description:actions.header.description || ""})
        showCollectionActions: true
        collectionReady: actions.collectionReady
        collectionMixId: actions.audioPlaylistId
        showSaveCollection: backend.canRateSongs
        saveCollectionEnabled: actions.collectionReady && !backend.playlistSave.pending
        libraryActionText: actions.target.kind === "album" && actions.controls && backend.canRateSongs
            ? (actions.controls.inLibrary ? qsTranslate("ContentPage", "Remove album from library")
                                         : qsTranslate("ContentPage", "Add album to library")) : ""
        libraryActionEnabled: actions.matches && !actions.loading && !backend.albumLibraryTarget.length && !removal.active
        onLibraryActionRequested: {
            var targetId = actions.target.browseId
            var controls = actions.controls
            var apply = function() {
                if (actions.matches && actions.target.browseId === targetId && actions.controls === controls)
                    backend.changeAlbumLibrary(targetId, controls)
            }
            if (controls && controls.inLibrary)
                removal.run(qsTranslate("ContentPage", "Removing album from library"), apply)
            else apply()
        }
        onCollectionAction: {
            if (!actions.collectionReady) return
            if (action === "save") {
                if (backend.beginPlaylistSelection(actions.songs, actions.target.title, true))
                    pageStack.push(Qt.resolvedUrl("pages/SavePlaylistPage.qml"), {backend:actions.backend})
            } else if (backend.playCollectionAction(action, actions.songs, "", actions.target.title,
                    actions.audioPlaylistId, actions.originContext()))
                pageStack.push(Qt.resolvedUrl("pages/QueuePage.qml"), {backend:actions.backend})
        }
    }
    Connections {
        target: actions.backend
        onContentReady: actions.receive(result)
        onContentFailed: {
            if (!actions.matches || result.request !== actions.request) return
            actions.loading = false
            actions.errorText = qsTr("Could not load album actions. Try opening the album again.")
        }
        onAlbumLibraryFinished: {
            if (result.browseId !== actions.target.browseId) return
            actions.controlsUpdated = true
            actions.controls = failed ? null : result.controls
            actions.libraryError = failed ? qsTr("Could not verify the album in your library. Open its menu again to check its status.") : ""
            if (failed && actions.owner && actions.owner.status === PageStatus.Active)
                panel.show()
        }
    }
    Connections {
        target: actions.owner
        onStatusChanged: { if (actions.owner.status !== PageStatus.Active) actions.close() }
    }
    Component.onDestruction: { if (request >= 0) backend.closeBrowseView("content", request) }
}
