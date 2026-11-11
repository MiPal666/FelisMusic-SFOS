import QtQuick 2.6
import Sailfish.Silica 1.0

RemorsePopup {
    id: confirmation
    property var owner

    function run(message, action) {
        if (!owner || owner.status !== PageStatus.Active)
            return
        if (active)
            cancel()
        execute(message, function() {
            if (owner && owner.status === PageStatus.Active)
                action()
        }, 5000)
    }

    Connections {
        target: confirmation.owner
        onStatusChanged: {
            if (confirmation.owner.status !== PageStatus.Active && confirmation.active)
                confirmation.cancel()
        }
    }
    Component.onDestruction: {
        if (active)
            cancel()
    }
}
