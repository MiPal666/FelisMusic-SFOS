import QtQuick 2.6
import Sailfish.Silica 1.0

IconButton {
    property var backend
    enabled: backend.ready
    icon.source: backend.outputs.muted ? Qt.resolvedUrl("cover/muted.svg") : Qt.resolvedUrl("cover/sound.svg")
    onClicked: backend.soundControlsRequested()
    onPressAndHold: {
        if (!backend.outputs.busy && !backend.outputs.disconnected)
            backend.outputs.setMuted(!backend.outputs.muted)
    }
}
