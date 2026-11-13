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
    readonly property string playlistId: target.playlistId || ""
    readonly property string title: target.title || ""
    readonly property bool matches: request >= 0 && request === backend._playlistRequest
        && backend._playlistLibraryId === playlistId.replace(/^VL/, "")
    readonly property bool finitePlaylist: !/^(VL)?RD/.test(playlistId)
    readonly property var libraryControls: matches && backend.canRateSongs ? backend.playlistLibraryControls : null
    readonly property bool canEdit: matches && backend.canRateSongs && !!backend.playlistEditor
    readonly property bool collectionComplete: matches && backend.playlistLoaded && !backend.playlistBusy
        && !backend.playlistHasMore && !backend.playlistError.length
    readonly property bool collectionReady: collectionComplete && !backend.mixBusy
        && backend.playlistViewItems.some(function(song) { return song.playable })
    readonly property string summaryText: matches ? Summary.text(backend.playlistHeader,
        backend.playlistLoaded ? backend.playlistViewItems : null,
        collectionComplete && finitePlaylist, true, !finitePlaylist) : ""
    readonly property bool selectingSongs: false
    readonly property bool opened: collectionPanel.opened
    DelayedAction { id: destructiveAction; owner: actions.owner }
    function originContext() { return {destination:"playlist",playlistId:playlistId,title:title,generated:!finitePlaylist} }
    function show(item) {
        if (!backend.ready || !item || !item.playlistId) return
        if (request >= 0) backend.closeBrowseView("playlist", request)
        // Copy the ListModel row; model resets must not invalidate the target.
        target = {playlistId:item.playlistId,title:item.title || "",thumbnail:item.thumbnail || ""}
        request = backend.loadPlaylist(playlistId, title)
        collectionPanel.show()
    }
    function close() { collectionPanel.close() }
    CollectionActionPanel {
        id: collectionPanel
        collectionKind: actions.finitePlaylist ? "playlist" : "mix"
        backend: actions.backend
        orientation: actions.owner ? actions.owner.orientation : Orientation.Portrait
        title: actions.title
        statusText: actions.matches ? backend.playlistError || (backend.playlistBusy ? qsTr("Loading playlist actions…") : "") : ""
        collectionInformation: actions.selectingSongs ? null : ({kind: "playlist", playlistId: actions.playlistId,
            title: actions.matches ? backend.playlistTitle || actions.title : actions.title, thumbnail: actions.matches ? backend.playlistHeader.thumbnail || "" : actions.target.thumbnail || "",
            summaryText: actions.summaryText, description: actions.matches
                ? (backend.playlistEditor ? backend.playlistEditor.description : backend.playlistHeader.description || "") : ""})
        publicLink: actions.selectingSongs ? "" : backend.publicLink({kind: "playlist", playlistId: actions.playlistId})
        showCollectionActions: actions.finitePlaylist && !actions.selectingSongs
        collectionReady: actions.collectionReady
        showSaveCollection: actions.finitePlaylist && backend.canRateSongs && !actions.selectingSongs
        saveCollectionEnabled: actions.collectionReady && !backend.playlistSave.pending
        collectionMixId: actions.playlistId
        libraryActionText: actions.selectingSongs ? "" : actions.canEdit ? qsTranslate("PlaylistPage", "Edit playlist…") : actions.libraryControls
            ? (actions.libraryControls.inLibrary ? qsTranslate("PlaylistPage", "Remove playlist from library") : qsTranslate("PlaylistPage", "Add playlist to library")) : ""
        libraryActionEnabled: actions.canEdit ? !backend.playlistBusy && !backend.playlistEdit.pending
            && !backend.playlistDelete.pending
            : !backend.playlistLibraryTarget.length
        showDeletePlaylist: actions.canEdit && !actions.selectingSongs
        deletePlaylistEnabled: !backend.playlistBusy && !backend.playlistHasMore && !backend.playlistError.length
            && !backend.playlistDelete.pending && !backend.playlistMove.pending && !backend.playlistRemove.pending
            && !backend.playlistEdit.pending && !destructiveAction.active
        onDeletePlaylistRequested: {
            if (backend.beginPlaylistDelete(actions.request))
                pageStack.push(Qt.resolvedUrl("pages/DeletePlaylistPage.qml"), {
                    backend: actions.backend, sourcePage: actions.owner
                })
        }
        onLibraryActionRequested: {
            if (actions.canEdit) {
                if (backend.beginPlaylistEdit(actions.request))
                    pageStack.push(Qt.resolvedUrl("pages/EditPlaylistPage.qml"), {backend: actions.backend})
            } else {
                var request = actions.request
                var controls = actions.libraryControls
                var apply = function() {
                    if (actions.request === request && actions.libraryControls === controls)
                        backend.changePlaylistLibrary(request)
                }
                if (controls && controls.inLibrary)
                    destructiveAction.run(qsTranslate("PlaylistPage", "Removing playlist from library"), apply)
                else
                    apply()
            }
        }
        onCollectionAction: {
            if (action === "save") {
                if (actions.collectionReady && backend.beginPlaylistSelection(backend.playlistSnapshot(), backend.playlistTitle, true))
                    pageStack.push(Qt.resolvedUrl("pages/SavePlaylistPage.qml"), {backend: actions.backend})
            } else if (actions.collectionReady && backend.playCollectionAction(action, backend.playlistSnapshot(),
                    actions.playlistId, backend.playlistTitle, actions.playlistId, actions.originContext()))
                pageStack.push(Qt.resolvedUrl("pages/QueuePage.qml"), {backend: backend})
        }
    }
    Connections {
        target: actions.owner
        onStatusChanged: { if (actions.owner.status !== PageStatus.Active) actions.close() }
    }
    Component.onDestruction: { if (request >= 0) backend.closeBrowseView("playlist", request) }
}
