import QtQuick 2.6

// Owns output switching; queue identity and source continuation stay in Backend.
Item {
    id: control
    property var backend
    property var python
    property var localAudio
    property bool castSelected: false
    property string deviceId: "local"
    property string name: qsTr("This phone")
    property var status: ({state: "IDLE", hasSource: false, volume: 1, muted: false})
    property var devices: []
    property bool scanning: false
    property bool discoveryFailed: false
    property bool busy: false
    property int request: 0
    property bool resumeLocal: false
    property bool disconnected: false
    property var localCandidate: null
    property real localVolume: 1
    property bool localMuted: false
    readonly property bool volumeKnown: !castSelected || (typeof status.volume === "number" && isFinite(status.volume) && status.volume >= 0 && status.volume <= 1)
    readonly property real volume: castSelected ? (volumeKnown ? status.volume : 0) : localVolume
    readonly property bool muted: castSelected ? !!status.muted : localMuted

    function reset() {
        castSelected = false
        deviceId = "local"
        name = qsTr("This phone")
        status = {state: "IDLE", hasSource: false, volume: 1, muted: false}
        disconnected = false
        busy = false
        request += 1
        devices = []
        scanning = false
    }
    function command(action, value) {
        python.call("felismusic.controller.cast_command", [action, value === undefined ? null : value])
    }
    function setVolume(value) {
        if (busy || disconnected || !volumeKnown || !isFinite(value)) return
        value = Math.max(0, Math.min(1, value))
        if (castSelected) command("volume", value)
        else localVolume = value
    }
    function setMuted(value) {
        if (busy || disconnected) return
        if (castSelected) command("mute", value)
        else localMuted = value
    }
    function refresh() {
        if (!backend.ready) return
        scanning = true
        discoveryFailed = false
        python.call("felismusic.controller.scan_outputs", [])
    }
    function select(id) {
        if (!backend.ready || busy || backend.preparing || backend.mixBusy
                || backend.waitingForRadio || backend.waitingForSource || (id === deviceId && !disconnected)) return
        request += 1
        busy = true
        resumeLocal = false
        backend.errorMessage = ""
        python.call("felismusic.controller.select_output", [id, backend.currentSong, request])
    }
    function cancelSwitch() {
        if (!busy) return
        busy = false
        request += 1
        resumeLocal = false
        if (localCandidate) {
            localAudio.stop()
            localAudio.source = ""
            python.call("felismusic.controller.release", [localCandidate.uri])
            localCandidate = null
        }
        python.call("felismusic.controller.stop", [])
    }
    function finishLocal() {
        var candidate = localCandidate
        if (!candidate || !busy || candidate.request !== request) return
        if (candidate.position > 0 && !localAudio.seekable) return
        localCandidate = null
        localAudio.seek(candidate.position)
        backend._uri = candidate.uri
        backend._autoAdvance = true
        backend._radioArmed = backend.radioActive
        castSelected = false
        deviceId = "local"
        name = qsTr("This phone")
        disconnected = false
        busy = false
        python.call("felismusic.controller.local_output_ready", [request])
        if (candidate.active && !candidate.paused) localAudio.play()
        else localAudio.pause()
        backend.playbackSeeked(candidate.position)
        backend.syncPrefetch()
    }
    function localFailed() {
        if (!localCandidate) return
        if (localCandidate) {
            localAudio.stop()
            localAudio.source = ""
            python.call("felismusic.controller.release", [localCandidate.uri])
            localCandidate = null
        }
        busy = false
        python.call("felismusic.controller.abort_output", [request])
        backend.errorMessage = qsTr("Could not change output. The previous output was kept.")
    }
    function registerHandlers() {
        python.setHandler("cast_devices", function(result) {
            devices = result.items
            scanning = result.scanning
            discoveryFailed = result.error
        })
        python.setHandler("cast_candidate", function(result) {
            if (!busy || result.request !== request) return
            var position = backend.position
            var paused = backend.paused
            var active = backend.hasSource
            resumeLocal = !castSelected && backend.playing
            if (resumeLocal) localAudio.pause()
            python.call("felismusic.controller.commit_output", [request, position, paused, active, backend._playRequest])
        })
        python.setHandler("output_selected", function(result) {
            if (!busy || result.request !== request) return
            status = {state: result.active ? (result.paused ? "PAUSED" : "PLAYING") : "IDLE",
                hasSource: result.active, position: result.position, duration: backend.duration,
                volume: result.volume, muted: result.muted}
            castSelected = true
            disconnected = false
            deviceId = result.deviceId
            name = result.name
            localAudio.stop()
            localAudio.source = ""
            if (backend._uri.length) python.call("felismusic.controller.release", [backend._uri])
            backend._uri = ""
            busy = false
            resumeLocal = false
            backend.syncPrefetch()
        })
        python.setHandler("output_error", function(result) {
            if (!busy || result.request !== request) return
            busy = false
            if (resumeLocal) localAudio.play()
            resumeLocal = false
            if (castSelected && !result.recovered) {
                disconnected = true
                status = {state: "IDLE", hasSource: false, volume: volumeKnown ? volume : null, muted: muted}
                backend._autoAdvance = false
            }
            backend.errorMessage = result.recovered
                ? qsTr("Could not change output. The previous output was kept.")
                : qsTr("Could not change output. Playback was stopped.")
        })
        python.setHandler("output_cancelled", function(result) {
            if (busy && result.request === request) {
                busy = false
                resumeLocal = false
                if (localCandidate) {
                    localAudio.stop()
                    localAudio.source = ""
                    python.call("felismusic.controller.release", [localCandidate.uri])
                    localCandidate = null
                }
            }
        })
        python.setHandler("local_selected", function(result) {
            if (!busy || result.request !== request) return
            castSelected = false
            deviceId = "local"
            name = qsTr("This phone")
            disconnected = false
            busy = false
        })
        python.setHandler("local_candidate", function(result) {
            if (!busy || result.request !== request) {
                python.call("felismusic.controller.release", [result.uri])
                return
            }
            localCandidate = result
            localAudio.source = result.uri
        })
        python.setHandler("cast_play_ready", function(result) {
            if (!castSelected || result.request !== backend._playRequest) return
            backend.preparing = false
            backend._autoAdvance = true
            backend._radioArmed = backend.radioActive
            status = {state: "PLAYING", hasSource: true, position: 0, duration: 0, volume: volumeKnown ? volume : null, muted: muted}
            backend.syncPrefetch()
        })
        python.setHandler("cast_play_error", function(result) {
            if (!castSelected || result.request !== backend._playRequest) return
            backend.preparing = false
            backend._autoAdvance = false
            backend._radioArmed = false
            status = {state: "IDLE", hasSource: false, volume: volumeKnown ? volume : null, muted: muted}
            backend.errorMessage = qsTr("Could not play on the selected Cast output.")
        })
        python.setHandler("cast_status", function(result) {
            if (!castSelected || result.deviceId !== deviceId || disconnected) return
            if (result.request === backend._playRequest && !backend.preparing && !busy) status = result
            else {
                // The phone's older JS engine need not provide Object.assign.
                var updated = {}
                Object.keys(status).forEach(function(key) { updated[key] = status[key] })
                updated.volume = result.volume
                updated.muted = result.muted
                status = updated
            }
        })
        python.setHandler("cast_ended", function(result) {
            if (castSelected && result.request === backend._playRequest && !backend.preparing && !busy)
                backend.handleEnd()
        })
        python.setHandler("cast_stopped", function() {
            status = {state: "IDLE", hasSource: false, volume: volumeKnown ? volume : null, muted: muted}
        })
        python.setHandler("cast_lost", function() {
            if (!castSelected) return
            disconnected = true
            backend.preparing = false
            backend._autoAdvance = false
            backend._radioArmed = false
            status = {state: "IDLE", hasSource: false, volume: volumeKnown ? volume : null, muted: muted}
            backend.errorMessage = qsTr("Cast connection lost. Select an output to continue.")
        })
        python.setHandler("cast_command_error", function() {
            backend.errorMessage = qsTr("The Cast command failed. Check the output connection.")
        })
    }
    Connections {
        target: backend
        onPreparingChanged: { if (backend.preparing && control.busy) control.cancelSwitch() }
    }
    Timer {
        interval: 30000
        running: !!control.localCandidate
        onTriggered: control.localFailed()
    }
}
