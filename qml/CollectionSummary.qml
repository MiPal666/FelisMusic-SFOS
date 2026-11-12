import QtQuick 2.6
import Sailfish.Silica 1.0
import "Summary.js" as Summary

Label {
    property var header: ({})
    property var items: null
    property bool complete: false
    property bool songs: true
    property bool dynamic: false
    property int revision: 0
    x: Theme.horizontalPageMargin
    width: parent.width - 2 * x
    text: { revision; return Summary.text(header, items, complete, songs, dynamic) }
    textFormat: Text.PlainText
    visible: text.length > 0
    height: visible ? implicitHeight : 0
    wrapMode: Text.Wrap
    font.pixelSize: Theme.fontSizeSmall
    color: Theme.secondaryColor
}
