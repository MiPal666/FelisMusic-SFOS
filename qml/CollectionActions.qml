import QtQuick 2.6
import Sailfish.Silica 1.0

ContextMenu {
    id: actions
    property var backend
    property var item
    MenuItem {
        text: qsTr("Open")
        enabled: backend.ready
        onClicked: backend.openResultRequested(actions.item)
    }
    Item { width: parent.width; height: Theme.paddingLarge }
    MenuItem {
        text: qsTr("Information")
        onClicked: pageStack.push(Qt.resolvedUrl("pages/CollectionInfoPage.qml"), {
            backend: actions.backend, information: actions.item
        })
    }
}
