import QtQuick 2.6
import Sailfish.Silica 1.0
import "Navigation.js" as Navigation

Item {
    id: panel
    property var backend
    property bool opened: false
    property int orientation: Orientation.Portrait
    property string currentDestination: ""
    readonly property var destinations: Navigation.entries().concat([{destination: "library", title: qsTr("Library")}])
    readonly property real cutoutDepth: Screen.hasCutouts ? Math.max(0, Screen.topCutout.y + Screen.topCutout.height) : 0
    anchors.fill: parent
    visible: opened
    z: 600

    function show(current) {
        currentDestination = current
        grid.contentY = 0
        opened = true
    }
    function close() { opened = false }
    function choose(destination) {
        if (!Navigation.available(destination, backend)) return
        close()
        backend.navigateRequested(destination)
    }

    Rectangle { anchors.fill: parent; color: "#80000000" }
    MouseArea { anchors.fill: parent; onClicked: panel.close() }
    Item {
        id: safeArea
        anchors.fill: parent
        anchors.topMargin: panel.orientation === Orientation.Portrait ? panel.cutoutDepth : 0
        anchors.leftMargin: panel.orientation === Orientation.Landscape ? panel.cutoutDepth : 0
        anchors.rightMargin: panel.orientation === Orientation.LandscapeInverted ? panel.cutoutDepth : 0
        anchors.bottomMargin: panel.orientation === Orientation.PortraitInverted ? panel.cutoutDepth : 0
        Rectangle {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            height: Math.min(safeArea.height * 0.8,
                title.height + footer.height + 2 * Theme.paddingLarge + Math.ceil(panel.destinations.length / 2) * grid.cellHeight)
            color: Theme.highlightDimmerColor
            MouseArea { anchors.fill: parent }
            Label {
                id: title
                x: Theme.horizontalPageMargin
                y: Theme.paddingLarge
                width: parent.width - 2 * x
                text: qsTr("Go to")
                font.pixelSize: Theme.fontSizeLarge
                color: Theme.highlightColor
            }
            SilicaGridView {
                id: grid
                anchors.top: title.bottom
                anchors.topMargin: Theme.paddingMedium
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: footer.top
                clip: true
                cellWidth: width / 2
                cellHeight: Math.max(Theme.itemSizeMedium, Theme.fontSizeSmall * 2.6 + 2 * Theme.paddingMedium)
                model: panel.destinations
                delegate: BackgroundItem {
                    id: target
                    width: grid.cellWidth
                    height: grid.cellHeight
                    enabled: Navigation.available(modelData.destination, panel.backend)
                    highlighted: down || modelData.destination === panel.currentDestination
                    opacity: enabled ? 1 : Theme.opacityLow
                    onClicked: panel.choose(modelData.destination)
                    Image {
                        id: symbol
                        x: Theme.paddingMedium
                        width: Theme.iconSizeSmall
                        height: width
                        anchors.verticalCenter: parent.verticalCenter
                        source: Qt.resolvedUrl("images/" + modelData.destination + ".svg")
                        sourceSize.width: Math.ceil(width)
                        sourceSize.height: Math.ceil(height)
                    }
                    Label {
                        x: symbol.x + symbol.width + Theme.paddingMedium
                        width: parent.width - x - Theme.paddingMedium
                        anchors.verticalCenter: parent.verticalCenter
                        text: modelData.title
                        font.pixelSize: Theme.fontSizeSmall
                        color: target.highlighted ? Theme.highlightColor : Theme.primaryColor
                        wrapMode: Text.WordWrap
                        maximumLineCount: 2
                        elide: Text.ElideRight
                    }
                }
                VerticalScrollDecorator { }
            }
            Item {
                id: footer
                height: closeButton.height + Theme.paddingLarge
                width: parent.width
                anchors.bottom: parent.bottom
                Button {
                    id: closeButton
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: qsTr("Close")
                    onClicked: panel.close()
                }
            }
        }
    }
}
