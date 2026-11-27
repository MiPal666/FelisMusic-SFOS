import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    objectName: "felismusic-about"
    property var backend
    readonly property real cutoutDepth: Screen.hasCutouts ? Math.max(0, Screen.topCutout.y + Screen.topCutout.height) : 0
    allowedOrientations: Orientation.All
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
        BrowseMenu { backend: page.backend; currentDestination: "about" }
        Column {
            id: content
            width: parent.width
            spacing: Theme.paddingLarge
            PageHeader { title: qsTr("About") }
            Image {
                anchors.horizontalCenter: parent.horizontalCenter
                width: Math.min(Theme.itemSizeHuge, parent.width - 2 * Theme.horizontalPageMargin)
                height: width
                source: Qt.resolvedUrl("../cover/harbour-felismusic.png")
                fillMode: Image.PreserveAspectFit
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: "FelisMusic"
                horizontalAlignment: Text.AlignHCenter
                font.pixelSize: Theme.fontSizeExtraLarge
                color: Theme.highlightColor
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("Stable release")
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.highlightColor
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("Your music, the Sailfish way.")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
                horizontalAlignment: Text.AlignHCenter
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("A native YouTube Music player for Sailfish OS. Browse your library, manage playlists, discover mixes and listen on your phone or Google Cast speakers.")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            DetailItem { label: qsTr("Build"); value: fcmVersion }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("Created by Michal Kasík (MiPal) with help from Klára (AI).")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            DetailItem { label: qsTr("License"); value: "GPL-3.0-or-later" }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: backend.ytdlpVersion !== ""
                text: qsTr("yt-dlp version in use: %1").arg(backend.ytdlpVersion)
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                enabled: backend.canUpdateYtdlp
                text: qsTr("Update yt-dlp")
                onClicked: backend.updateYtdlp()
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: text !== ""
                text: {
                    switch (backend.ytdlpUpdatePhase) {
                    case "updating":
                        return qsTr("Updating yt-dlp…")
                    case "restart":
                        return qsTr("Version %1 is ready. Close and reopen FelisMusic.").arg(backend.pendingYtdlpVersion)
                    case "current":
                        return qsTr("You already have the latest version (%1).").arg(backend.ytdlpVersion)
                    case "failed":
                        return qsTr("Update failed. FelisMusic is still using version %1.").arg(backend.ytdlpVersion)
                    default:
                        return ""
                    }
                }
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.highlightColor
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("If something goes wrong, please include the build number and the steps that led to it when reporting the issue.")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Quick help")
                onClicked: backend.navigateRequested("help")
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Project on GitHub")
                onClicked: Qt.openUrlExternally("https://github.com/MiPal666/FelisMusic-SFOS")
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Report an issue")
                onClicked: Qt.openUrlExternally("https://github.com/MiPal666/FelisMusic-SFOS/issues")
            }
            SectionHeader { text: qsTr("Built with") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("Qt / Sailfish Silica, PyOtherSide, Python, ytmusicapi, yt-dlp, GStreamer and Google Cast. Thanks to their authors and everyone testing FelisMusic.")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            Item { width: 1; height: Theme.paddingLarge }
        }
        VerticalScrollDecorator { }
    }
    PlaybackBar { id: player; width: parent.width; anchors.bottom: parent.bottom; backend: page.backend }
}
