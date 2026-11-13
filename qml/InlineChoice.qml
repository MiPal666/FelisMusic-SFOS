import QtQuick 2.6
import Sailfish.Silica 1.0

Item {
    id: choice
    property bool showButton: true
    property string label
    property string selectedKey
    property var options: []
    signal chosen(string key)
    signal opening()
    function close() { menu.close() }
    function open() { choice.opening(); menu.open(choice) }
    implicitHeight: button.height + (menu.parent === choice ? menu.height : 0)
    height: visible ? implicitHeight : 0
    onOptionsChanged: { if (menu.active) menu.close() }
    Item {
        id: button
        width: parent.width
        height: choice.showButton ? valueButton.height : 0
        ValueButton {
            id: valueButton
            width: parent.width
            visible: choice.showButton
            label: choice.label
            value: {
                var selected = choice.options.filter(function(option) { return option.key === choice.selectedKey })
                return (selected.length ? selected[0].title : "") + " ▾"
            }
            onClicked: {
                choice.opening()
                if (menu.active) menu.close()
                else menu.open(choice)
            }
        }
    }
    ContextMenu {
        id: menu
        Repeater {
            model: choice.options
            MenuItem {
                text: modelData.title
                enabled: modelData.enabled !== false
                onClicked: choice.chosen(modelData.key)
            }
        }
    }
}
