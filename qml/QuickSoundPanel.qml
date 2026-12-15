import QtQuick 2.6
import Sailfish.Silica 1.0

Item {
    id: panel
    property var backend
    property bool opened: false
    property int orientation: Orientation.Portrait
    readonly property real cutoutDepth: Screen.hasCutouts ? Math.max(0, Screen.topCutout.y + Screen.topCutout.height) : 0
    anchors.fill: parent
    visible: opened
    z: 500
    function close() { opened = false }
    Rectangle { anchors.fill: parent; color: "#80000000" }
    MouseArea { anchors.fill: parent; onClicked: panel.close() }
    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.leftMargin: panel.orientation === Orientation.Landscape ? panel.cutoutDepth : 0
        anchors.rightMargin: panel.orientation === Orientation.LandscapeInverted ? panel.cutoutDepth : 0
        anchors.bottomMargin: panel.orientation === Orientation.PortraitInverted ? panel.cutoutDepth : 0
        height: controls.height + Theme.paddingLarge * 2
        color: Theme.highlightDimmerColor
        MouseArea { anchors.fill: parent } // Taps inside never reach the underlying player.
        Column {
            id: controls
            width: parent.width
            y: Theme.paddingLarge
            ValueButton {
                width: parent.width
                label: qsTr("Sound output")
                value: panel.backend.outputs.name
                onClicked: { panel.close(); panel.backend.navigateRequested("outputs") }
            }
            SyncedVolumeSlider {
                id: volumeSlider
                width: parent.width
                reportedVolume: panel.backend.outputs.volume
                volumeKnown: panel.backend.outputs.volumeKnown
                outputToken: panel.backend.outputs.deviceId + ":" + panel.backend.outputs.request
                label: qsTr("Volume")
                enabled: !panel.backend.outputs.busy && !panel.backend.outputs.disconnected && volumeKnown
                onVolumeRequested: panel.backend.outputs.setVolume(level)
            }
            TextSwitch {
                text: qsTr("Mute")
                checked: panel.backend.outputs.muted
                automaticCheck: false
                enabled: !panel.backend.outputs.busy && !panel.backend.outputs.disconnected
                onClicked: panel.backend.outputs.setMuted(!panel.backend.outputs.muted)
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Close")
                onClicked: panel.close()
            }
        }
    }
}
