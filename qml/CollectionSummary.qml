import QtQuick 2.6
import Sailfish.Silica 1.0
import "Summary.js" as Summary
import "ListCounts.js" as Counts

Label {
    property var header: ({})
    property var items: null
    property bool complete: false
    property bool songs: true
    property string itemKind: ""
    property bool dynamic: false
    property int revision: 0
    x: Theme.horizontalPageMargin
    width: parent.width - 2 * x
    text: {
        revision
        var named = items && itemKind ? Counts.one(itemKind, items.length, !complete || dynamic) : ""
        if (named && songs && (!complete || dynamic) && !dynamic && typeof header.total === "number" && header.total >= items.length)
            named += " / " + header.total
        return Summary.text(header, items, complete, songs, dynamic, named)
    }
    textFormat: Text.PlainText
    visible: text.length > 0
    height: visible ? implicitHeight : 0
    wrapMode: Text.Wrap
    font.pixelSize: Theme.fontSizeSmall
    color: Theme.secondaryColor
}
