import QtQuick 2.6

// ListView keeps rows anchored when its header grows. At the beginning this
// otherwise pushes the title above the viewport. Preserve that top position
// only; a reader further down the list keeps Qt's normal row anchoring.
Column {
    id: header
    property bool active: true
    onActiveChanged: { if (!active) settle.stop() }
    Component.onDestruction: { initialized = false; settle.stop() }
    property var view
    property real previousHeight: height
    property bool initialized: false
    onHeightChanged: {
        if (initialized && active && view && !view.moving
                && view.contentY <= header.y + height - previousHeight + 1) {
            settle.restart()
        }
        previousHeight = height
    }
    Component.onCompleted: {
        previousHeight = height
        initialized = true
    }
    Timer {
        id: settle
        interval: 0
        onTriggered: {
            if (header.initialized && header.active && header.view && !header.view.moving)
                header.view.positionViewAtBeginning()
        }
    }
}
