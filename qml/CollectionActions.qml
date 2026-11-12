import QtQuick 2.6
import Sailfish.Silica 1.0

ContextMenu {
    id: actions
    property var backend
    property var item
    property string publicLink: ""
    onActiveChanged: { if (active) publicLink = backend.publicLink(actions.item) }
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
    Item {
        width: parent.width
        visible: actions.publicLink.length > 0
        height: visible ? Theme.paddingLarge : 0
    }
    MenuItem {
        text: qsTr("Copy link")
        visible: actions.publicLink.length > 0
        height: visible ? implicitHeight : 0
        onClicked: backend.copyPublicLink(actions.publicLink)
    }
    Item {
        width: parent.width
        visible: actions.publicLink.length > 0
        height: visible ? Theme.paddingLarge : 0
    }
    MenuItem {
        text: qsTr("Open link in browser")
        visible: actions.publicLink.length > 0
        height: visible ? implicitHeight : 0
        onClicked: backend.openPublicLink(actions.publicLink)
    }
}
