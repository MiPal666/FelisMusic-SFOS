import QtQuick 2.6
import Sailfish.Silica 1.0
import "ListCounts.js" as Counts

Label {
    id: counter
    property string kind: ""
    property int count: 0
    property bool partial: false
    property var sourceModel: null
    property var totals: ({})
    x: Theme.horizontalPageMargin
    width: parent.width - 2 * x
    text: sourceModel ? Counts.describe(totals, partial, kind) : Counts.one(kind, count, partial)
    textFormat: Text.PlainText
    height: visible ? implicitHeight : 0
    wrapMode: Text.Wrap
    font.pixelSize: Theme.fontSizeExtraSmall
    color: Theme.secondaryColor

    // Read roles imperatively, outside bindings, and keep only aggregate numbers.
    onSourceModelChanged: refresh.restart()
    Component.onCompleted: refresh.restart()
    Connections {
        target: counter.sourceModel
        onCountChanged: refresh.restart()
    }
    Timer {
        id: refresh
        interval: 0
        onTriggered: counter.totals = Counts.fromModel(counter.sourceModel)
    }
}
