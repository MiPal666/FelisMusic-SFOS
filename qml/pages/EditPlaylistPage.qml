import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    property var backend
    readonly property var editState: backend.playlistEdit
    readonly property var privacyValues: ["PRIVATE", "UNLISTED", "PUBLIC"]
    readonly property bool editing: backend.canRateSongs && !!editState.details
        && !editState.pending && !editState.locked
    allowedOrientations: Orientation.All

    SilicaFlickable {
        BrowseMenu { backend: page.backend }
        anchors.fill: parent
        contentHeight: form.height + Theme.paddingLarge

        Column {
            id: form
            width: parent.width
            spacing: Theme.paddingMedium

            PageHeader { title: qsTr("Edit playlist") }
            TextField {
                id: nameField
                width: parent.width
                enabled: page.editing
                label: qsTr("Playlist name")
                placeholderText: label
                errorHighlight: /[<>]/.test(text)
            }
            TextArea {
                id: descriptionField
                width: parent.width
                enabled: page.editing
                label: qsTr("Description")
                placeholderText: label
                errorHighlight: /[<>]/.test(text)
            }
            ComboBox {
                id: visibilityBox
                width: parent.width
                enabled: page.editing
                label: qsTr("Visibility")
                menu: ContextMenu {
                    MenuItem { text: qsTr("Private") }
                    MenuItem { text: qsTr("Unlisted") }
                    MenuItem { text: qsTr("Public") }
                }
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Save changes")
                enabled: page.editing && nameField.text.trim().length > 0 && visibilityBox.currentIndex >= 0
                    && !nameField.errorHighlight && !descriptionField.errorHighlight
                onClicked: {
                    nameField.focus = false
                    descriptionField.focus = false
                    backend.savePlaylistEdit(nameField.text, descriptionField.text, page.privacyValues[visibilityBox.currentIndex])
                }
            }
            BusyIndicator {
                anchors.horizontalCenter: parent.horizontalCenter
                running: page.editState.pending === true
                visible: running
                size: BusyIndicatorSize.Small
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: {
                    if (nameField.errorHighlight || descriptionField.errorHighlight)
                        return qsTr("Use a name and description without < or >.")
                    switch (page.editState.outcome) {
                    case "not_owned": return qsTr("You can no longer edit this playlist.")
                    case "read_error": return qsTr("Could not read the playlist. Try again.")
                    case "uncertain": return qsTr("Could not confirm the changes. Refresh the playlist before trying again.")
                    default: return ""
                    }
                }
                visible: text.length > 0
                wrapMode: Text.Wrap
                color: Theme.highlightColor
            }
        }
        VerticalScrollDecorator { }
    }

    Component.onCompleted: {
        var details = editState.details
        if (details) {
            nameField.text = details.title
            descriptionField.text = details.description
            visibilityBox.currentIndex = privacyValues.indexOf(details.privacy)
        }
    }
    Connections {
        target: backend
        onPlaylistEditChanged: {
            if (page.editState.outcome === "saved" && pageStack.currentPage === page)
                pageStack.pop()
        }
    }
}
