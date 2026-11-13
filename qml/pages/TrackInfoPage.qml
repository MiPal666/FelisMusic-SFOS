import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    DelayedAction { id: destructiveAction; owner: page }
    property var backend
    property var information: ({})
    readonly property var sourceReturnTarget: backend.sourceTarget(information)
    readonly property bool ratingSupported: ["song", "video", "upload_song"].indexOf(information.kind || "song") >= 0
    readonly property var ratingLookup: backend.ratingLookups[information.videoId] || ({})
    readonly property string rating: backend.ratingFor(information)
    readonly property bool ratingTarget: backend.ratingAction.videoId === information.videoId
    readonly property var libraryAction: backend.songLibraryAction
    readonly property bool libraryTarget: libraryAction.videoId === information.videoId
    readonly property bool librarySupported: ["upload_song", "episode"].indexOf(information.kind) < 0
    readonly property bool libraryAvailable: libraryTarget && typeof libraryAction.inLibrary === "boolean"
    allowedOrientations: Orientation.All

    function ratingText(status) {
        if (status === "LIKE") return qsTr("Liked")
        if (status === "DISLIKE") return qsTr("Disliked")
        if (status === "INDIFFERENT") return qsTr("Not rated")
        return qsTr("Not checked")
    }

    onStatusChanged: {
        if (status === PageStatus.Active) {
            backend.loadRating(information)
            backend.loadSongLibrary(information)
        }
    }

    Connections {
        target: backend
        onSongLibraryActionChanged: {
            if (page.status === PageStatus.Active && backend.songLibraryAction.videoId !== page.information.videoId
                    && !backend.songLibraryAction.writing)
                backend.loadSongLibrary(page.information)
        }
    }

    SilicaFlickable {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: player.top
        contentHeight: content.height
        BrowseMenu {
            publicLink: backend.publicLink(page.information)
            backend: page.backend
        }
        Column {
            id: content
            width: parent.width
            spacing: Theme.paddingMedium
            PageHeader { title: qsTr("Song information") }
            Image {
                anchors.horizontalCenter: parent.horizontalCenter
                width: Math.min(page.width / 3, Theme.itemSizeExtraLarge * 2)
                height: source.toString().length > 0 ? width : 0
                source: information.thumbnail || ""
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: !!page.sourceReturnTarget
                enabled: backend.ready
                text: qsTr("Go to source")
                onClicked: backend.returnToSource(page.sourceReturnTarget)
            }
            DetailItem { label: qsTr("Title"); value: information.title || qsTr("Untitled song") }
            DetailItem { label: qsTr("Artist"); value: information.subtitle || qsTr("Unknown") }
            DetailItem { label: qsTr("Album"); value: information.album || qsTr("Unknown") }
            DetailItem { label: qsTr("Duration"); value: information.duration || qsTr("Unknown") }
            DetailItem { label: qsTr("Rating"); value: page.ratingText(page.rating) }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: page.rating === "UNKNOWN" && !!(page.ratingLookup.pending || page.ratingLookup.failed)
                text: page.ratingLookup.pending ? qsTr("Checking rating…") : qsTr("Could not check the rating.")
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.highlightColor
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: page.rating === "UNKNOWN" && !!page.ratingLookup.failed
                enabled: backend.canRateSongs && !backend.ratingAction.pending
                text: qsTr("Retry rating check")
                onClicked: backend.loadRating(information, true)
            }
            Repeater {
                model: [
                    {rating: "LIKE", title: qsTr("Like song")},
                    {rating: "DISLIKE", title: qsTr("Dislike song")},
                    {rating: "INDIFFERENT", title: qsTr("Clear rating")}
                ]
                Button {
                    anchors.horizontalCenter: parent.horizontalCenter
                    visible: page.ratingSupported && backend.canRateSongs && !!information.playable
                    enabled: !backend.ratingAction.pending && page.rating !== modelData.rating
                    text: modelData.title
                    onClicked: {
                        var song = information
                        var rating = modelData.rating
                        if (rating === "INDIFFERENT")
                            destructiveAction.run(qsTr("Clearing rating"), function() { backend.rateSong(song, rating) })
                        else
                            backend.rateSong(song, rating)
                    }
                }
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: page.ratingTarget && !!(backend.ratingAction.pending || backend.ratingAction.failed)
                text: backend.ratingAction.pending ? qsTr("Saving rating…") : qsTr("Could not save the rating.")
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.highlightColor
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: page.librarySupported && backend.canRateSongs && !!information.playable && !page.libraryAvailable
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                text: page.libraryAction.writing ? qsTr("Saving library change…")
                      : !page.libraryTarget || page.libraryAction.pending ? qsTr("Checking library…")
                      : page.libraryAction.unverified ? qsTr("Could not verify the library change.")
                      : page.libraryAction.failed ? qsTr("Could not check the library.")
                      : qsTr("Library action is unavailable for this song.")
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: page.librarySupported && backend.canRateSongs && page.libraryTarget && !page.libraryAction.pending
                         && (page.libraryAvailable || !!page.libraryAction.failed)
                text: !page.libraryAvailable ? qsTr("Check library again")
                    : page.libraryAction.inLibrary ? qsTr("Remove from library") : qsTr("Add to library")
                onClicked: {
                    if (!page.libraryAvailable) {
                        backend.loadSongLibrary(information)
                    } else if (page.libraryAction.inLibrary) {
                        var state = backend.songLibraryAction
                        var song = information
                        destructiveAction.run(qsTr("Removing song from library"), function() {
                            if (backend.songLibraryAction === state)
                                backend.changeSongLibrary(song)
                        })
                    } else {
                        backend.changeSongLibrary(information)
                    }
                }
            }
            DetailItem {
                visible: information.queuePosition > 0
                label: qsTr("Queue position")
                value: (information.queuePosition || 0) + " / " + (information.queueCount || 0)
            }
            DetailItem {
                visible: information.queuePosition > 0
                label: qsTr("Queue title")
                value: information.queueTitle || qsTr("Queue")
            }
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
