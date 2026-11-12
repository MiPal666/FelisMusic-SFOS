import QtQuick 2.6
import "Origin.js" as Origin

Item {
    id: locator
    property var backend
    property var target: null
    property var context: null
    property var items: []
    property var listView
    property bool active: false
    property bool loaded: false
    property bool loading: false
    property bool hasMore: false
    property bool failed: false
    property bool manual: false
    property int revision: 0
    property int highlightedIndex: -1
    property var handled: null
    property int requestedCount: -1
    property int requestedPages: 0
    property bool notified: false
    signal requestMore()
    width: 0
    height: 0

    function schedule() {
        if (handled === target && target && Origin.find(items, target, false).index !== highlightedIndex)
            highlightedIndex = -1
        if (deferred) deferred.restart()
    }
    function locate() {
        if (!target || handled === target || !active) return
        if (context && Origin.key(context) !== Origin.key(target.context)) return
        var result = loaded ? Origin.find(items, target, hasMore || loading) : {status: "pending", index: -1}
        if (result.status === "found") {
            handled = target
            highlightedIndex = result.index
            if (typeof listView.forceLayout === "function") listView.forceLayout()
            listView.positionViewAtIndex(result.index, ListView.Center)
            flash.restart()
            if (target.reloadedMix) backend.sourceNotice(qsTr("The mix was reloaded and may differ from the original."))
            return
        }
        if (failed) {
            if (!notified) backend.sourceNotice(qsTr("Could not load the source. Try loading it again."))
            notified = true
            return
        }
        if (!loaded) return
        if (target.context.generated) {
            handled = target
            backend.sourceNotice(qsTr("Opened the mix source. The recommendation may not be in this list."))
        } else if (result.status === "ambiguous") {
            handled = target
            backend.sourceNotice(qsTr("The source contains several matching copies; an exact occurrence could not be identified."))
        } else if (!hasMore && !loading) {
            handled = target
            backend.sourceNotice(qsTr("The song is no longer in this source."))
        } else if (manual && hasMore && !loading && requestedCount !== items.length) {
            if (requestedPages < 5) {
                requestedCount = items.length
                requestedPages += 1
                requestMore()
            } else if (!notified) {
                notified = true
                backend.sourceNotice(qsTr("The song is outside the loaded part. Load more to continue locating it."))
            }
        }
    }
    onTargetChanged: {
        handled = null
        highlightedIndex = -1
        requestedCount = -1
        requestedPages = 0
        notified = false
        schedule()
    }
    onContextChanged: { highlightedIndex = -1; schedule() }
    onItemsChanged: schedule()
    onRevisionChanged: schedule()
    onActiveChanged: { if (active && deferred) deferred.restart() }
    onLoadedChanged: schedule()
    onLoadingChanged: schedule()
    onHasMoreChanged: schedule()
    onFailedChanged: { if (!failed) notified = false; schedule() }
    Component.onCompleted: schedule()
    Timer { id: deferred; interval: 0; onTriggered: locator.locate() }
    Timer { id: flash; interval: 2500; onTriggered: locator.highlightedIndex = -1 }
}
