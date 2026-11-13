import QtQuick 2.6
import Sailfish.Silica 1.0

CoverBackground {
    id: cover
    property var backend
    readonly property string artworkUrl: String(backend.currentSong.thumbnail || "").trim()

    Item {
        id: content
        anchors.fill: parent
        anchors.margins: Theme.paddingMedium
        // Reserve the system action strip at both cover sizes.
        anchors.bottomMargin: Math.max(Theme.itemSizeSmall,
            cover.coverActionArea ? cover.coverActionArea.height : 0) + Theme.paddingMedium
        Label {
            id: appName
            anchors.top: parent.top
            width: parent.width
            text: "FelisMusic"
            horizontalAlignment: Text.AlignHCenter
            font.pixelSize: Theme.fontSizeExtraSmall
            color: Theme.highlightColor
        }
        Item {
            id: artworkFrame
            anchors.top: appName.bottom
            anchors.topMargin: Theme.paddingSmall
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.max(0, Math.min(parent.width,
                parent.height - appName.height - captions.height - 2 * Theme.paddingSmall))
            height: width
            Image {
                id: logo
                objectName: "coverLogo"
                anchors.fill: parent
                source: Qt.resolvedUrl("harbour-felismusic.png")
                fillMode: Image.PreserveAspectFit
                visible: artwork.status !== Image.Ready
            }
            Image {
                id: artwork
                objectName: "coverArtwork"
                anchors.fill: parent
                source: cover.artworkUrl
                sourceSize.width: Math.ceil(width)
                sourceSize.height: Math.ceil(height)
                asynchronous: true
                fillMode: Image.PreserveAspectCrop
                visible: status === Image.Ready
            }
        }
        Column {
            id: captions
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            spacing: Theme.paddingSmall
            Label {
                objectName: "coverTrackTitle"
                width: parent.width
                text: backend.currentSong.title || qsTr("Search and play")
                horizontalAlignment: Text.AlignHCenter
                font.pixelSize: Theme.fontSizeSmall
                wrapMode: Text.Wrap
                elide: Text.ElideRight
                maximumLineCount: 2
            }
            Label {
                width: parent.width
                text: backend.currentSong.subtitle || ""
                visible: text.length > 0
                height: visible ? implicitHeight : 0
                horizontalAlignment: Text.AlignHCenter
                font.pixelSize: Theme.fontSizeExtraSmall
                truncationMode: TruncationMode.Fade
                color: Theme.secondaryColor
            }
        }
    }
    CoverActionList {
        enabled: backend.ready && !!backend.currentSong.videoId && !backend.preparing
        CoverAction {
            iconSource: (backend.playing || backend.waitingForRadio || backend.waitingForSource) ? "image://theme/icon-cover-pause" : "image://theme/icon-cover-play"
            onTriggered: backend.togglePlayback()
        }
        CoverAction {
            iconSource: backend.castSelected
                ? (backend.outputs.muted ? Qt.resolvedUrl("muted.svg") : Qt.resolvedUrl("sound.svg"))
                : "image://theme/icon-cover-cancel"
            onTriggered: {
                if (!backend.castSelected) backend.stop()
                else if (!backend.outputs.busy && !backend.outputs.disconnected)
                    backend.outputs.setMuted(!backend.outputs.muted)
            }
        }
    }
}
