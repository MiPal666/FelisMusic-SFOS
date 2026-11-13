import QtQuick 2.6
import Sailfish.Silica 1.0
import "CollectionLabels.js" as CollectionLabels

Item {
    id: panel
    property bool opened: false
    property int orientation: Orientation.Portrait
    property string title: ""
    property string statusText: ""
    property var backend
    property string publicLink: ""
    property var collectionInformation: null
    property string collectionKind: "songs"
    property bool showSourcePlayback: false
    property bool showSourceShuffle: true
    property bool sourceShuffleEnabled: false
    property bool showSourceMix: false
    property bool sourceMixEnabled: false
    property string sourceShuffleText: qsTranslate("BrowseMenu", "Shuffle songs")
    property string sourceMixText: qsTranslate("BrowseMenu", "Start mix")
    property bool showCollectionActions: false
    property bool collectionReady: false
    property bool showSaveCollection: false
    property bool saveCollectionEnabled: false
    property string collectionMixId: ""
    property string libraryActionText: ""
    property bool libraryActionEnabled: false
    property bool showDeletePlaylist: false
    property bool deletePlaylistEnabled: false
    signal sourcePlaybackRequested(string action)
    signal collectionAction(string action)
    signal libraryActionRequested()
    signal deletePlaylistRequested()
    readonly property real cutoutDepth: Screen.hasCutouts ? Math.max(0, Screen.topCutout.y + Screen.topCutout.height) : 0
    anchors.fill: parent
    visible: opened
    z: 600
    function show() { actionList.contentY = 0; opened = true }
    function close() { opened = false }
    function choose(key) {
        var action = actions.filter(function(item) { return item.key === key })[0]
        if (!action || !action.enabled) return
        close()
        if (key.indexOf("source:") === 0) sourcePlaybackRequested(key.slice(7))
        else if (key === "library") libraryActionRequested()
        else if (key === "delete") deletePlaylistRequested()
        else if (key === "info") pageStack.push(Qt.resolvedUrl("pages/CollectionInfoPage.qml"), {
            backend: backend, information: collectionInformation
        })
        else if (key === "copy") backend.copyPublicLink(publicLink)
        else if (key === "open") backend.openPublicLink(publicLink)
        else collectionAction(key)
    }
    readonly property var actions: {
        var result = []
        function add(key, text, group, visible, enabled) {
            if (visible) result.push({key:key, text:text, group:group, enabled:!!enabled})
        }
        add("source:mix", sourceMixText, "playback", showSourcePlayback && showSourceMix, sourceMixEnabled)
        add("mix", CollectionLabels.text(panel.collectionKind, "mix"), "playback", showCollectionActions && collectionMixId.length > 0, collectionReady)
        add("source:shuffle", sourceShuffleText, "playback", showSourcePlayback && showSourceShuffle, sourceShuffleEnabled)
        add("shuffle", CollectionLabels.text(panel.collectionKind, "shuffle"), "playback", showCollectionActions, collectionReady)
        add("next", CollectionLabels.text(panel.collectionKind, "next"), "enqueue", showCollectionActions, collectionReady)
        add("end", CollectionLabels.text(panel.collectionKind, "end"), "enqueue", showCollectionActions, collectionReady)
        add("save", CollectionLabels.text(panel.collectionKind, "save"), "save", showSaveCollection, saveCollectionEnabled)
        add("info", qsTranslate("BrowseMenu", "Information"), "info", !!collectionInformation, true)
        add("copy", qsTranslate("BrowseMenu", "Copy link"), "share", publicLink.length > 0, true)
        add("open", qsTranslate("BrowseMenu", "Open link in browser"), "share", publicLink.length > 0, true)
        add("library", libraryActionText, "library", libraryActionText.length > 0, libraryActionEnabled)
        add("delete", qsTranslate("BrowseMenu", "Delete playlist…"), "destructive", showDeletePlaylist, deletePlaylistEnabled)
        return result
    }
    Rectangle { anchors.fill: parent; color: "#80000000" }
    MouseArea { anchors.fill: parent; onClicked: panel.close() }
    Item {
        id: safeArea
        anchors.fill: parent
        anchors.topMargin: panel.orientation === Orientation.Portrait ? panel.cutoutDepth : 0
        anchors.leftMargin: panel.orientation === Orientation.Landscape ? panel.cutoutDepth : 0
        anchors.rightMargin: panel.orientation === Orientation.LandscapeInverted ? panel.cutoutDepth : 0
        anchors.bottomMargin: panel.orientation === Orientation.PortraitInverted ? panel.cutoutDepth : 0
        Rectangle {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            height: Math.min(safeArea.height * 0.8,
                title.height + status.height + footer.height + 2 * Theme.paddingLarge + actionList.contentHeight)
            color: Theme.highlightDimmerColor
            MouseArea { anchors.fill: parent }
            Label {
                id: title
                x: Theme.horizontalPageMargin
                y: Theme.paddingLarge
                width: parent.width - 2 * x
                text: panel.title
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
                font.pixelSize: Theme.fontSizeLarge
                color: Theme.highlightColor
            }
            Label {
                id: status
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                anchors.top: title.bottom
                text: panel.statusText
                height: visible ? implicitHeight : 0
                visible: text.length > 0
                wrapMode: Text.WordWrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.secondaryColor
            }
            SilicaListView {
                id: actionList
                anchors.top: status.bottom
                anchors.topMargin: Theme.paddingMedium
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: footer.top
                clip: true
                model: panel.actions
                delegate: BackgroundItem {
                    width: actionList.width
                    height: Math.max(Theme.itemSizeSmall, actionLabel.implicitHeight + 2 * Theme.paddingMedium)
                        + (index > 0 && panel.actions[index - 1].group !== modelData.group ? Theme.paddingLarge : Theme.paddingMedium)
                    enabled: modelData.enabled
                    opacity: enabled ? 1 : Theme.opacityLow
                    onClicked: panel.choose(modelData.key)
                    Label {
                        id: actionLabel
                        x: Theme.horizontalPageMargin
                        width: parent.width - 2 * x
                        anchors.verticalCenter: parent.verticalCenter
                        text: modelData.text
                        font.pixelSize: Theme.fontSizeSmall
                        color: parent.down ? Theme.highlightColor : Theme.primaryColor
                        wrapMode: Text.WordWrap
                    }
                }
                VerticalScrollDecorator { }
            }
            Item {
                id: footer
                height: closeButton.height + Theme.paddingLarge
                width: parent.width
                anchors.bottom: parent.bottom
                Button {
                    id: closeButton
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: qsTranslate("NavigationPanel", "Close")
                    onClicked: panel.close()
                }
            }
        }
    }
}
