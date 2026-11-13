import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    objectName: "felismusic-account"
    DelayedAction { id: destructiveAction; owner: page }
    property var backend
    allowedOrientations: Orientation.All

    SilicaFlickable {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: player.top
        contentHeight: content.height
        BrowseMenu { backend: page.backend; currentDestination: "account" }
        Column {
            id: content
            width: parent.width
            spacing: Theme.paddingLarge
            PageHeader { title: qsTr("Account") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: backend.accountBusy ? qsTr("Checking account…") : (backend.accountName || qsTr("Not signed in"))
                wrapMode: Text.Wrap
                color: Theme.highlightColor
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                size: BusyIndicatorSize.Small
                running: backend.accountBusy
                visible: running
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: backend.errorMessage
                visible: text.length > 0
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.highlightColor
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Sign in")
                visible: !backend.accountName.length
                enabled: backend.ready && !backend.accountBusy
                onClicked: {
                    backend.beginLogin()
                    pageStack.push(Qt.resolvedUrl("LoginPage.qml"), {backend: page.backend})
                }
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Sign out and close")
                visible: backend.accountName.length > 0
                enabled: backend.ready && !backend.accountBusy
                onClicked: destructiveAction.run(qsTr("Signing out"), function() { backend.logout() })
            }
        }
        VerticalScrollDecorator { }
    }
    PlaybackBar { id: player; width: parent.width; anchors.bottom: parent.bottom; backend: page.backend }
}
