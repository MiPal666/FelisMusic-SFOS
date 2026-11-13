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
    property int sourcePlaybackRequest: -1
    property var songs: []
    property var header: ({})
    property var controls: null
    property bool controlsUpdated: false
    property string radioId: ""
    property bool hasSongs: false
    property bool loading: false
    property bool loaded: false
    property string errorText: ""
    property string subscriptionError: ""
    readonly property string section: (target.browseId || "").indexOf("MPLAUC") === 0 ? "library" : "songs"
    readonly property bool opened: panel.opened
    readonly property bool matches: request >= 0 && request === backend._contentRequest
    readonly property bool playbackReady: matches && backend.ready && loaded && !loading
        && !errorText.length && !backend.mixBusy
    readonly property bool shuffleReady: playbackReady && (section === "songs"
        ? songs.some(function(song) { return song.playable }) : hasSongs)
    readonly property string summaryText: Summary.text(header, loaded ? songs : null,
        loaded && !loading && !errorText.length, true, false)
    DelayedAction { id: unsubscribe; owner: actions.owner }

    function originContext() {
        return {destination:"content",kind:"artist",browseId:target.browseId,
                section:section,order:"default",title:target.title}
    }
    function show(item) {
        if (!backend.ready || !item || item.kind !== "artist" || !item.browseId) return
        if (unsubscribe.active) unsubscribe.cancel()
        if (request >= 0) backend.closeBrowseView("content", request)
        // A plain copy survives resets of the library's ListModel.
        target = {kind:"artist",browseId:item.browseId,title:item.title || "",thumbnail:item.thumbnail || ""}
        songs = []; header = ({}); controls = null; controlsUpdated = false
        radioId = ""; hasSongs = false; loaded = false; loading = true
        errorText = ""; subscriptionError = ""; sourcePlaybackRequest = -1
        request = backend.loadContent("artist", target.browseId, section)
        panel.show()
    }
    function close() { panel.close() }
    function receive(result) {
        if (!matches || result.request !== request) return
        songs = songs.concat(result.items || [])
        header = result.header || ({})
        radioId = result.radioId || ""
        hasSongs = result.hasSongs === true
        if (!controlsUpdated) controls = result.artistSubscription || null
        target = {kind:"artist",browseId:target.browseId,title:result.title || target.title,
                  thumbnail:result.thumbnail || target.thumbnail}
        loaded = true
        loading = result.more === true
    }
    function startPlayback(action) {
        if (!playbackReady) return
        if (action === "shuffle") {
            if (!shuffleReady) return
            if (section === "songs") {
                if (backend.shuffleCollection(songs, "", target.title, originContext()))
                    pageStack.push(Qt.resolvedUrl("pages/QueuePage.qml"), {backend:actions.backend})
                return
            }
            if (!backend.startArtistShuffle(target.browseId, target.title, "default")) return
        } else if (action !== "mix" || !/^[A-Za-z0-9_-]{1,200}$/.test(radioId)
                || !backend.startCollectionMix(radioId, target.title, "artist", originContext())) return
        sourcePlaybackRequest = backend._mixRequest
    }
    function subscriptionMatches(result) {
        return result.browseId === (target.browseId || "").replace(/^MPLA/, "")
            || (!!controls && result.channelId === controls.channelId)
    }
    CollectionActionPanel {
        id: panel
        backend: actions.backend
        orientation: actions.owner ? actions.owner.orientation : Orientation.Portrait
        title: actions.target.title || ""
        collectionKind: "artist"
        statusText: actions.errorText || actions.subscriptionError
            || (actions.loading ? qsTr("Loading artist actions…") : "")
        publicLink: backend.publicLink(actions.target)
        collectionInformation: ({kind:"artist",browseId:actions.target.browseId,
            title:actions.target.title,thumbnail:actions.target.thumbnail,
            summaryText:actions.summaryText,description:actions.header.description || ""})
        showSourcePlayback: true
        showSourceMix: true
        sourceShuffleText: qsTranslate("ContentPage", "Shuffle artist songs")
        sourceMixText: qsTranslate("ContentPage", "Start artist mix")
        sourceShuffleEnabled: actions.shuffleReady
        sourceMixEnabled: actions.playbackReady && /^[A-Za-z0-9_-]{1,200}$/.test(actions.radioId)
        onSourcePlaybackRequested: actions.startPlayback(action)
        libraryActionText: actions.controls && backend.canRateSongs
            ? (actions.controls.subscribed ? qsTranslate("ContentPage", "Unsubscribe")
                                          : qsTranslate("ContentPage", "Subscribe")) : ""
        libraryActionEnabled: actions.matches && !actions.loading && !backend.artistSubscriptionTarget && !unsubscribe.active
        onLibraryActionRequested: {
            var targetId = actions.target.browseId
            var controls = actions.controls
            var apply = function() {
                if (actions.matches && actions.target.browseId === targetId && actions.controls === controls)
                    backend.changeArtistSubscription(targetId, controls)
            }
            if (controls && controls.subscribed)
                unsubscribe.run(qsTranslate("ContentPage", "Unsubscribing"), apply)
            else apply()
        }
    }
    Connections {
        target: actions.backend
        onContentReady: actions.receive(result)
        onContentFailed: {
            if (!actions.matches || result.request !== actions.request) return
            actions.loading = false
            actions.errorText = qsTr("Could not load artist actions. Try opening the artist menu again.")
        }
        onArtistSubscriptionFinished: {
            if (!actions.subscriptionMatches(result)) return
            actions.controlsUpdated = true
            actions.controls = failed ? null : result.controls
            actions.subscriptionError = failed ? qsTr("Could not verify the subscription. Open the artist menu again to check its status.") : ""
            if (failed && actions.owner && actions.owner.status === PageStatus.Active) panel.show()
        }
        onSourcePlaybackStarted: {
            if (request !== actions.sourcePlaybackRequest) return
            actions.sourcePlaybackRequest = -1
            if (actions.owner && actions.owner.status === PageStatus.Active)
                pageStack.push(Qt.resolvedUrl("pages/QueuePage.qml"), {backend:actions.backend})
        }
    }
    Connections {
        target: actions.owner
        onStatusChanged: { if (actions.owner.status !== PageStatus.Active) actions.close() }
    }
    Component.onDestruction: { if (request >= 0) backend.closeBrowseView("content", request) }
}
