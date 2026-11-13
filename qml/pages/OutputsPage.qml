import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    objectName: "felismusic-outputs"
    property var backend
    readonly property var outputs: backend.outputs
    readonly property real cutoutDepth: Screen.hasCutouts ? Math.max(0, Screen.topCutout.y + Screen.topCutout.height) : 0
    allowedOrientations: Orientation.All
    Component.onCompleted: outputs.refresh()
    SilicaFlickable {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: player.top
        anchors.topMargin: page.orientation === Orientation.Portrait ? page.cutoutDepth : 0
        anchors.leftMargin: page.orientation === Orientation.Landscape ? page.cutoutDepth : 0
        anchors.rightMargin: page.orientation === Orientation.LandscapeInverted ? page.cutoutDepth : 0
        anchors.bottomMargin: page.orientation === Orientation.PortraitInverted ? page.cutoutDepth : 0
        clip: true
        contentHeight: content.height
        BrowseMenu {
            backend: page.backend
            currentDestination: "outputs"
            uniformSpacing: true
            showRefresh: true
            refreshEnabled: !outputs.busy
            onRefreshRequested: outputs.refresh()
        }
        Column {
            id: content
            width: parent.width
            spacing: Theme.paddingMedium
            PageHeader { title: qsTr("Outputs") }
            ListCount {
                kind: "outputs"
                count: outputs.devices.length + 1
                partial: outputs.scanning || outputs.discoveryFailed
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: outputs.busy ? qsTr("Changing output…") : qsTr("Current output: %1").arg(outputs.name)
                color: Theme.highlightColor
                wrapMode: Text.Wrap
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: backend.errorMessage.length > 0
                text: backend.errorMessage
                color: Theme.highlightColor
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
            }
            BackgroundItem {
                width: parent.width
                enabled: !outputs.busy && !backend.preparing
                onClicked: outputs.select("local")
                Label {
                    x: Theme.horizontalPageMargin
                    anchors.verticalCenter: parent.verticalCenter
                    text: (outputs.castSelected ? "" : "✓ ") + qsTr("This phone")
                    color: parent.highlighted ? Theme.highlightColor : Theme.primaryColor
                }
            }
            Repeater {
                model: outputs.devices
                BackgroundItem {
                    width: parent.width
                    enabled: !outputs.busy && !backend.preparing
                    onClicked: outputs.select(modelData.id)
                    Column {
                        x: Theme.horizontalPageMargin
                        width: parent.width - 2 * x
                        anchors.verticalCenter: parent.verticalCenter
                        Label {
                            width: parent.width
                            text: (outputs.deviceId === modelData.id ? "✓ " : "") + modelData.name
                            truncationMode: TruncationMode.Fade
                        }
                        Label {
                            text: modelData.kind === "group" ? qsTr("Speaker group") : qsTr("Cast speaker")
                            font.pixelSize: Theme.fontSizeExtraSmall
                            color: Theme.secondaryColor
                        }
                    }
                }
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                running: outputs.scanning || outputs.busy
                visible: running
                size: BusyIndicatorSize.Small
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: !outputs.scanning && (outputs.discoveryFailed || !outputs.devices.length)
                text: outputs.discoveryFailed ? qsTr("Could not discover Cast devices. Check Wi-Fi and refresh.")
                    : qsTr("No Cast speakers found. Connect to the same network and refresh.")
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: outputs.busy
                text: qsTr("Cancel")
                onClicked: outputs.cancelSwitch()
            }
            SectionHeader { text: qsTr("Volume") }
            Slider {
                width: parent.width
                minimumValue: 0
                maximumValue: 100
                stepSize: 1
                value: Math.round(outputs.volume * 100)
                valueText: Math.round(sliderValue) + " %"
                label: outputs.castSelected ? outputs.name : qsTr("Application volume")
                enabled: !outputs.busy && !outputs.disconnected
                onReleased: outputs.setVolume(value / 100)
            }
            TextSwitch {
                text: qsTr("Mute")
                checked: outputs.muted
                automaticCheck: false
                enabled: !outputs.busy && !outputs.disconnected
                onClicked: outputs.setMuted(!outputs.muted)
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: outputs.castSelected ? qsTr("Volume controls the selected Cast receiver.")
                    : qsTr("This sets the application volume. The phone’s system volume still applies.")
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
                wrapMode: Text.Wrap
            }
            Item { width: 1; height: Theme.paddingLarge }
        }
        VerticalScrollDecorator { }
    }
    PlaybackBar {
        id: player
        width: parent.width
        anchors.bottom: parent.bottom
        backend: page.backend
    }
}
