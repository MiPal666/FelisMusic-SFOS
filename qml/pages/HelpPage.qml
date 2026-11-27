import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    objectName: "felismusic-help"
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
        BrowseMenu { backend: page.backend; currentDestination: "help" }
        Column {
            id: content
            width: parent.width
            spacing: Theme.paddingLarge
            PageHeader { title: qsTr("Help"); description: "FelisMusic " + fcmVersion }
            SectionHeader { text: qsTr("Sign in") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("On the Account page, choose Sign in and finish signing in with Google. After verification, Library opens automatically. Your saved sign-in is checked at the next launch. Search is also available without signing in.")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            SectionHeader { text: qsTr("Find your way") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("Pull down from the top for page actions, Refresh and Go to… Use Go to… to switch sections. Tap the three dots beside a song or collection, or hold its row, to open its actions. Swipe back to return.")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            SectionHeader { text: qsTr("Playback and queue") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("Tap a song to play from that point in the list. Tap the song title in the bottom player to open Queue. There you can seek, change shuffle or repeat, and rearrange or remove queued songs. Go to source opens the original list when available.")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            SectionHeader { text: qsTr("Playlists and selection") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("Use a song’s menu to add it to a playlist, play it next or add it to the end of Queue. To work with several songs, choose Select songs or Select all in the pull-down menu. Editing and deletion are available for playlists you own.")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            SectionHeader { text: qsTr("Search and uploaded music") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("In Search, choose the catalogue, library or uploaded music and then the result type. Uploaded music contains the songs you previously uploaded to YouTube Music. Named counts show how many results have loaded; a partial-list message means loading did not finish.")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            SectionHeader { text: qsTr("Mixes") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("Mixes for you contains recommendations from YouTube Music. Start mix in a song or collection menu creates a mix from that source. Dynamic mixes can add more recommendations as you listen.")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            SectionHeader { text: qsTr("Sound output and Cast") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("Open Sound output to choose this phone, a Cast speaker or a speaker group. Cast devices must be reachable on the same network; Refresh searches again. The speaker icon in the bottom player opens volume controls; hold it to mute. On the phone, system volume also applies. With Cast, use the in-app controls for receiver volume.")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            SectionHeader { text: qsTr("Updating yt-dlp") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("If songs fail to play, open About → Update yt-dlp. When the app says the new version is ready, close and reopen FelisMusic to use the update.")
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            SectionHeader { text: qsTr("If something goes wrong") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: qsTr("Check your connection and try Refresh on the affected page. Some YouTube Music results have no artist link, or an artist offers only albums and singles. To report a problem, include the build from About, exact steps, phone/OS, phone or Cast output, and a screenshot or relevant log. Do not share passwords or sign-in cookies.")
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
