import QtQuick 2.6
import Sailfish.Silica 1.0
import ".."

Page {
    id: page
    PageWatermark { }
    property var backend
    property string title: qsTr("Choose section")
    property var sections: []
    property string currentSection
    signal sectionChosen(string key)
    allowedOrientations: Orientation.All

    SilicaListView {
        BrowseMenu { backend: page.backend }
        id: list
        anchors.fill: parent
        model: page.sections
        header: PageHeader { title: page.title }
        delegate: BackgroundItem {
            id: row
            width: list.width
            enabled: modelData.enabled !== false
            opacity: enabled ? 1 : Theme.opacityLow
            highlighted: down || modelData.key === page.currentSection
            onClicked: {
                page.sectionChosen(modelData.key)
                pageStack.pop()
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                anchors.verticalCenter: parent.verticalCenter
                text: modelData.title
                color: row.highlighted ? Theme.highlightColor : Theme.primaryColor
                truncationMode: TruncationMode.Fade
            }
        }
        VerticalScrollDecorator { }
    }
}
