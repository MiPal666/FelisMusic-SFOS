import QtQuick 2.6

Image {
    property real bottomInset: 0
    anchors.right: parent.right
    anchors.verticalCenter: parent.verticalCenter
    width: Math.min(parent.width * 0.82, Math.max(0, parent.height - bottomInset) * 0.75)
    height: width
    source: Qt.resolvedUrl("cover/harbour-felismusic.png")
    fillMode: Image.PreserveAspectFit
    opacity: 0.07
}
