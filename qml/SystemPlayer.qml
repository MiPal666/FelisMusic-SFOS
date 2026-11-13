import QtQuick 2.6
import Amber.Mpris 1.0

Item {
    id: integration
    property var backend
    property int trackRevision: 0
    readonly property bool hasTrack: !!backend.currentSong.videoId
    readonly property bool waiting: backend.outputBusy || backend.preparing || backend.waitingForRadio || backend.waitingForSource
    readonly property string trackId: hasTrack
        ? "/cz/feliscatus/felismusic/track/t" + trackRevision
        : "/org/mpris/MediaPlayer2/TrackList/NoTrack"

    function play() {
        backend.remotePlay()
    }

    function pause() {
        backend.remotePause()
    }

    function playPause() {
        if (backend.playing || waiting)
            pause()
        else
            play()
    }

    function seekTo(id, milliseconds, relative) {
        if (!hasTrack || !backend.ready || waiting || !backend.hasSource || !backend.seekable
                || id !== trackId || !isFinite(milliseconds))
            return
        var target = Math.max(0, relative ? backend.position + milliseconds : milliseconds)
        if (!relative && target > backend.duration)
            return
        if (relative && target > backend.duration && backend.canNext) {
            backend.next()
            return
        }
        target = Math.min(target, backend.duration)
        backend.seek(target)
    }

    MprisPlayer {
        id: mpris
        serviceName: "harbour_felismusic"
        identity: "FelisMusic"
        desktopEntry: "harbour-felismusic"
        volume: backend.outputVolume
        onVolumeRequested: backend.setOutputVolume(volume)
        canControl: true
        canQuit: false
        canRaise: false
        canPlay: backend.ready && integration.hasTrack && !integration.waiting && !backend.mixBusy
        canPause: backend.ready && integration.hasTrack && (backend.playing || integration.waiting)
        canGoNext: backend.ready && backend.canNext && !backend.preparing && !backend.mixBusy
        canGoPrevious: backend.ready && backend.queueIndex >= 0 && !backend.preparing && !backend.mixBusy
        canSeek: backend.ready && backend.hasSource && backend.seekable && !integration.waiting
        playbackStatus: backend.playing || integration.waiting ? Mpris.Playing
            : backend.paused ? Mpris.Paused : Mpris.Stopped
        // Amber uses milliseconds; its D-Bus layer converts to MPRIS microseconds.
        onPositionRequested: mpris.position = backend.position
        metaData.trackId: integration.trackId
        metaData.title: integration.hasTrack ? (backend.currentSong.title || "") : ""
        metaData.contributingArtist: integration.hasTrack && backend.currentSong.subtitle
            ? [backend.currentSong.subtitle] : []
        metaData.albumTitle: integration.hasTrack ? (backend.currentSong.album || "") : ""
        metaData.artUrl: integration.hasTrack ? (backend.currentSong.thumbnail || "") : ""
        metaData.duration: integration.hasTrack ? Math.max(0, backend.duration) : 0
        onPlayRequested: integration.play()
        onPauseRequested: integration.pause()
        onPlayPauseRequested: integration.playPause()
        onStopRequested: backend.stop()
        onNextRequested: { if (canGoNext) backend.next() }
        onPreviousRequested: { if (canGoPrevious) backend.previous() }
        onSeekRequested: integration.seekTo(integration.trackId, offset, true)
        onSetPositionRequested: integration.seekTo(trackId, position, false)
    }

    Connections {
        target: backend
        onCurrentSongChanged: integration.trackRevision += 1
        onPlaybackSeeked: mpris.seeked(milliseconds)
    }
}
