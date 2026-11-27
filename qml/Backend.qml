import QtQuick 2.6
import Sailfish.Silica 1.0
import QtMultimedia 5.6
import io.thp.pyotherside 1.5
import "Queue.js" as Queue
import "PublicLinks.js" as PublicLinks
import "Origin.js" as Origin

Item {
    id: backend
    signal soundControlsRequested()
    signal playbackSeeked(int milliseconds)
    signal loginSucceeded()
    signal loginFailed()
    signal navigateRequested(string destination)
    signal openResultRequested(var item)
    signal sourcePlaybackStarted(int request)
    signal sourceReturnRequested(var origin)
    property bool sourceUploaded: false
    property bool sourceViewClosed: false
    property var _sourceContext: ({})
    property int _sourceOffset: 0
    property var radioOrigin: ({})
    signal catalogReady(var result)
    signal catalogFailed(var result)
    signal contentReady(var result)
    signal contentFailed(var result)
    signal albumLibraryFinished(var result, bool failed)
    signal playlistItemsChanged(string playlistId)
    signal playlistDeleted(string playlistId)
    signal artistSubscriptionFinished(var result, bool failed)
    property int _catalogRequest: 0
    property int _contentRequest: 0
    property string _sourceLane: ""
    property int _sourceRequest: -1
    property bool sourceDynamic: false
    property bool sourceRetryAvailable: false
    readonly property bool canRetryMix: (sourceRetryAvailable && !sourceFetching)
        || (radioActive && _radioArmed && !refillBusy && radioMessage.length > 0)
    property bool sourceFetching: false
    property bool sourceLoading: false
    property bool waitingForSource: false
    property string sourceMessage: ""
    property bool loginBusy: false
    property int _loginRequest: 0
    property bool ready: false
    property string ytdlpVersion: ""
    property string ytdlpUpdatePhase: "idle"
    property string pendingYtdlpVersion: ""
    readonly property bool canUpdateYtdlp: ready && ytdlpVersion !== ""
        && ytdlpUpdatePhase !== "updating" && ytdlpUpdatePhase !== "restart"

    function updateYtdlp() {
        if (!canUpdateYtdlp) return
        ytdlpUpdatePhase = "updating"
        py.call("felismusic.controller.update_ytdlp", [])
    }
    property bool accountBusy: true
    property bool searchBusy: false
    property bool hasSearched: false
    property bool preparing: false
    property bool mixBusy: false
    property int _mixRequest: 0
    property var _mixSeed: ({})
    property bool radioActive: false
    property bool refillBusy: false
    property bool waitingForRadio: false
    property string radioMessage: ""
    property bool _radioArmed: false
    property int _refillRequest: 0
    property double _refillNextAt: 0
    property var songRatings: ({})
    property var songLibraryAction: ({})
    property int songLibraryRevision: 0
    property int _songLibraryRequest: 0
    property string albumLibraryTarget: ""
    property int albumLibraryRevision: 0
    property int _albumLibraryRequest: 0
    property string playlistLibraryTarget: ""
    property int playlistLibraryRevision: 0
    property var playlistLibraryControls: null
    property bool playlistLibraryFailed: false
    property bool _playlistLibraryChecked: false
    property string _playlistLibraryId: ""
    property int _playlistLibraryRequest: 0
    property var playlistCreation: ({})
    property int _playlistCreateRequest: 0
    property var _pendingCreatedPlaylists: []
    property var playlistSave: ({})
    property int _playlistSaveRequest: 0
    property var playlistEditor: null
    property var playlistEdit: ({})
    property int _playlistEditRequest: 0
    property var playlistRemove: ({})
    property int _playlistRemoveRequest: 0
    property var _removedPlaylistRows: ({})
    property var playlistMove: ({})
    property int _playlistMoveRequest: 0
    property var playlistDelete: ({})
    property int _playlistDeleteRequest: 0
    property var _deletedPlaylists: []
    property var artistSubscriptionTarget: null
    property int artistSubscriptionRevision: 0
    property int _artistSubscriptionRequest: 0
    property var ratingAction: ({})
    property int _ratingRequest: 0
    property int _ratingLookupRequest: 0
    property var ratingLookups: ({})
    property int likedRevision: 0
    onCurrentSongChanged: loadRating(currentSong)
    onCanRateSongsChanged: { if (canRateSongs) loadRating(currentSong) }
    readonly property bool canRateSongs: ready && !accountBusy && accountName.length > 0
    property string accountName: ""
    property string errorMessage: ""
    property var currentSong: ({})
    property var _queueSnapshot: []
    property var _playOrder: []
    property var _queueViewOrder: []
    property bool shuffleEnabled: false
    // 0: off, 1: entire queue, 2: current song (automatic completion only).
    property int repeatMode: 0
    property int queueIndex: -1
    property bool queueRemovalPending: false
    readonly property int queueViewIndex: _queueViewOrder.indexOf(queueIndex)
    readonly property bool canMoveQueue: ready && !preparing && !mixBusy
        && !waitingForSource && !waitingForRadio && _queueViewOrder.length > 0
    property string queueTitle: ""
    property string queueSourceId: ""
    property alias queue: queueResults
    readonly property int _nextQueueIndex: Queue.step(_playOrder, queueIndex, 1, repeatMode === 1 && !sourceLoading)
    readonly property bool canNext: _nextQueueIndex >= 0 && (!queueRemovalPending || _nextQueueIndex !== queueIndex)
    property bool _autoAdvance: false
    property bool libraryBusy: false
    property bool playlistHasMore: false
    property bool playlistDynamic: false
    property bool playlistBusy: false
    property bool libraryLoaded: false
    property bool playlistLoaded: false
    property string libraryError: ""
    property string playlistError: ""
    property string playlistTitle: ""
    property var playlistHeader: ({})
    property int _libraryRequest: 0
    property int _playlistRequest: 0
    property alias playlists: libraryResults
    property alias playlistSongs: playlistResults
    // Display bindings must never retain QObject wrappers returned by get().
    // Refresh this plain cache imperatively after a complete model mutation.
    property var playlistViewItems: []
    property alias songs: results
    property alias searchPlaylists: playlistSearchResults
    property bool searchShowsPlaylists: false
    property string searchResultType: "all"
    property string searchResultScope: "catalog"
    property string searchResultQuery: ""
    property alias searchResults: allSearchResults
    readonly property bool searchShowsCollections: searchResultType === "albums" || searchResultType === "artists"
    property alias searchCollections: collectionSearchResults
    property alias outputs: outputControl
    readonly property bool outputBusy: outputControl.busy
    readonly property bool castSelected: outputControl.castSelected
    readonly property bool paused: castSelected ? outputControl.status.state === "PAUSED" : audio.playbackState === Audio.PausedState
    readonly property bool playing: castSelected ? outputControl.status.state === "PLAYING" : audio.playbackState === Audio.PlayingState
    readonly property bool hasSource: castSelected ? !!outputControl.status.hasSource : audio.source.toString().length > 0
    readonly property int position: castSelected ? (outputControl.status.position || 0) : audio.position
    readonly property int duration: castSelected ? (outputControl.status.duration || 0) : audio.duration
    readonly property bool seekable: castSelected ? hasSource && duration > 0 : audio.seekable
    readonly property real outputVolume: outputControl.volume
    function setOutputVolume(value) { outputControl.setVolume(value) }
    OutputControl { id: outputControl; backend: outputControl.parent; python: py; localAudio: audio }

    property int _searchRequest: 0
    property int _playRequest: 0
    property string _uri: ""

    ListModel { id: results }
    ListModel { id: playlistSearchResults }
    ListModel { id: collectionSearchResults }
    ListModel { id: allSearchResults }
    ListModel { id: libraryResults }
    ListModel { id: playlistResults }
    ListModel { id: queueResults }

    function loadLibrary(order) {
        if (!ready || !accountName.length)
            return
        _libraryRequest += 1
        libraryError = ""
        libraryResults.clear()
        for (var i = 0; i < _pendingCreatedPlaylists.length; ++i)
            libraryResults.append(_pendingCreatedPlaylists[i])
        libraryLoaded = false
        libraryBusy = true
        var args = [_libraryRequest]
        if (order !== undefined)
            args.push(order)
        py.call("felismusic.controller.load_library", args)
        return _libraryRequest
    }

    function libraryPlaylistRow(playlistId) {
        var id = playlistId.replace(/^VL/, "")
        for (var i = 0; i < libraryResults.count; ++i) {
            if (libraryResults.get(i).playlistId.replace(/^VL/, "") === id)
                return i
        }
        return -1
    }

    function isPlaylistDeleted(playlistId) {
        return _deletedPlaylists.indexOf(playlistId.replace(/^VL/, "")) >= 0
    }

    function applyLibraryPage(result) {
        if (result.request !== _libraryRequest)
            return
        if (result.replace === true) {
            libraryResults.clear()
            for (var pendingIndex = 0; pendingIndex < _pendingCreatedPlaylists.length; ++pendingIndex)
                libraryResults.append(_pendingCreatedPlaylists[pendingIndex])
        }
        for (var i = 0; i < result.playlists.length; ++i) {
            var playlist = result.playlists[i]
            if (isPlaylistDeleted(playlist.playlistId))
                continue
            var id = playlist.playlistId.replace(/^VL/, "")
            var pending = _pendingCreatedPlaylists.filter(function(card) {
                return card.playlistId.replace(/^VL/, "") !== id
            })
            if (pending.length !== _pendingCreatedPlaylists.length) {
                _pendingCreatedPlaylists = pending
                var row = libraryPlaylistRow(id)
                if (row >= 0)
                    libraryResults.remove(row, 1)
            }
            libraryResults.append(playlist)
        }
        libraryBusy = result.more === true
        libraryLoaded = true
    }

    function beginPlaylistCreation(withSong) {
        if (!canRateSongs || playlistCreation.pending)
            return false
        if (withSong) {
            if (playlistSave.pending || playlistSave.locked || !playlistSave.videoIds)
                return false
            playlistCreation = {videoIds: playlistSave.videoIds, songTitle: playlistSave.title,
                                saveRequest: _playlistSaveRequest}
        } else {
            playlistCreation = ({})
        }
        return true
    }

    function createPlaylist(title, privacy) {
        title = title.trim()
        var flow = playlistCreation
        if (!canRateSongs || playlistCreation.pending || playlistCreation.locked
                || !title.length || /[<>]/.test(title)
                || ["PRIVATE", "UNLISTED", "PUBLIC"].indexOf(privacy) < 0
                || (flow.videoIds && (flow.saveRequest !== _playlistSaveRequest || playlistSave.pending || playlistSave.locked)))
            return
        _playlistCreateRequest += 1
        playlistCreation = {pending: true, videoIds: flow.videoIds, songTitle: flow.songTitle, saveRequest: flow.saveRequest}
        var args = [title, privacy, _playlistCreateRequest]
        if (flow.videoIds)
            args.push(flow.videoIds)
        py.call("felismusic.controller.create_playlist", args)
    }

    function finishPlaylistCreation(result) {
        var flow = playlistCreation
        if (result.request !== _playlistCreateRequest || !flow.pending)
            return
        var fromSave = !!flow.videoIds && flow.saveRequest === _playlistSaveRequest
        if (result.playlist) {
            if (libraryPlaylistRow(result.playlist.playlistId) < 0) {
                _pendingCreatedPlaylists = [result.playlist].concat(_pendingCreatedPlaylists)
                libraryResults.insert(0, result.playlist)
            }
            playlistLibraryRevision += 1
            if (fromSave) {
                playlistSave = {title: flow.songTitle, videoIds: flow.videoIds, collection: playlistSave.collection,
                                targets: playlistSave.targets, locked: true,
                                playlistId: result.playlist.playlistId.replace(/^VL/, ""),
                                outcome: result.verified ? "created" : "created_acknowledged",
                                minimum: result.verified ? null : result.minimum}
            }
            playlistCreation = {completed: true, locked: true, playlist: fromSave ? result.playlist : null,
                                expectedSongs: fromSave && !result.verified ? result.minimum : null}
        } else {
            var message = result.uncertain
                ? qsTr("Could not confirm playlist creation. Check your playlists before trying again.")
                : qsTr("Could not start playlist creation. Check the connection and sign-in.")
            if (result.uncertain) {
                if (fromSave)
                    playlistSave = {title: flow.songTitle, targets: playlistSave.targets, locked: true, message: message}
                playlistLibraryRevision += 1
            }
            playlistCreation = {locked: result.uncertain, message: message, videoIds: flow.videoIds,
                                songTitle: flow.songTitle, saveRequest: flow.saveRequest}
        }
    }

    function beginPlaylistSave(song) {
        return !!song && beginPlaylistSelection([song], song.title, false)
    }

    function beginPlaylistSelection(songs, title, collection) {
        if (songs.some(function(song) { return song.kind === "episode" }))
            return false
        if (!canRateSongs || playlistSave.pending || (playlistCreation.pending && playlistCreation.videoIds))
            return false
        var videoIds = songs.filter(function(song) {
            return song.playable !== false && /^[A-Za-z0-9_-]{11}$/.test(song.videoId || "")
        }).map(function(song) { return song.videoId })
        if (!videoIds.length)
            return false
        playlistSave = {title: title, videoIds: videoIds, collection: collection, targets: [], pending: true}
        _playlistSaveRequest += 1
        py.call("felismusic.controller.playlist_save_targets", [_playlistSaveRequest])
        return true
    }

    function savePlaylistSongs(playlistId, duplicates, recheck) {
        var state = playlistSave
        if (!canRateSongs || state.pending || isPlaylistDeleted(playlistId)
                || (playlistDelete.pending && playlistDelete.playlistId === playlistId)
                || (playlistRemove.pending && playlistRemove.playlistId === playlistId)
                || (playlistCreation.pending && playlistCreation.videoIds)
                || (recheck ? !state.minimum || state.playlistId !== playlistId
                : state.locked || !state.targets || !state.targets.some(function(item) { return item.playlistId === playlistId })))
            return
        _playlistSaveRequest += 1
        playlistSave = {title: state.title, videoIds: state.videoIds, collection: state.collection,
                        targets: state.targets, pending: true, locked: state.locked, playlistId: playlistId,
                        minimum: state.minimum, added: state.added, skipped: state.skipped}
        var args = [playlistId, state.videoIds, duplicates, _playlistSaveRequest]
        if (recheck)
            args.push(state.minimum)
        py.call("felismusic.controller.save_playlist_songs", args)
    }

    function finishPlaylistSave(result) {
        var state = playlistSave
        if (result.request !== _playlistSaveRequest || !state.pending)
            return
        var outcome = result.outcome
        var locked = state.locked || ["verified", "acknowledged", "uncertain", "duplicate"].indexOf(outcome) >= 0
        var targets = result.targets || state.targets
        if (outcome === "targets") {
            // Confirmed creations can take a moment to appear in the library shelf.
            targets = _pendingCreatedPlaylists.map(function(item) {
                return {playlistId: item.playlistId.replace(/^VL/, ""), title: item.title}
            }).filter(function(item) {
                return !result.targets.some(function(target) { return target.playlistId === item.playlistId })
            }).concat(result.targets).filter(function(item) { return !isPlaylistDeleted(item.playlistId) })
        }
        playlistSave = {title: state.title, videoIds: state.videoIds, collection: state.collection,
                        targets: targets, locked: locked, outcome: outcome, playlistId: result.playlistId,
                        minimum: outcome === "acknowledged" ? result.minimum : null,
                        added: result.added === undefined ? state.added : result.added,
                        skipped: result.skipped === undefined ? state.skipped : result.skipped}
        if (result.changed || outcome === "verified" || outcome === "uncertain")
            playlistItemsChanged(result.playlistId)
    }

    function loadPlaylist(playlistId, title) {
        if (!ready || !accountName.length || isPlaylistDeleted(playlistId))
            return -1
        _playlistRequest += 1
        _playlistLibraryId = playlistId.replace(/^VL/, "")
        if (!playlistRemove.pending && playlistRemove.playlistId === _playlistLibraryId)
            playlistRemove = ({})
        if (!playlistMove.pending && playlistMove.playlistId === _playlistLibraryId)
            playlistMove = ({})
        playlistLibraryControls = null
        playlistLibraryFailed = false
        playlistEditor = null
        _playlistLibraryChecked = false
        playlistTitle = title
        playlistHeader = ({})
        playlistHasMore = false
        playlistDynamic = false
        playlistViewItems = []
        playlistResults.clear()
        playlistLoaded = false
        playlistError = ""
        playlistBusy = true
        py.call("felismusic.controller.load_playlist", [playlistId, _playlistRequest])
        return _playlistRequest
    }

    function canRemovePlaylistSongs(request, items) {
        if (!canRateSongs || request !== _playlistRequest || !playlistEditor || playlistBusy
                || playlistRemove.pending || playlistMove.pending || playlistDelete.pending || !items.length
                || (playlistSave.pending && playlistSave.playlistId === _playlistLibraryId)
                || (playlistMove.outcome === "uncertain" && playlistMove.playlistId === _playlistLibraryId)
                || (playlistRemove.outcome === "uncertain" && playlistRemove.playlistId === _playlistLibraryId))
            return false
        var rows = {}
        playlistSnapshot().forEach(function(song) {
            var key = "$" + song.setVideoId
            rows[key] = key in rows ? null : song.playlistVideoId
        })
        return items.every(function(item) {
            var key = "$" + item.setVideoId
            if (!item.videoId || !item.setVideoId || rows[key] !== item.videoId)
                return false
            delete rows[key]
            return true
        })
    }

    function removePlaylistSongs(request, items) {
        if (!canRemovePlaylistSongs(request, items))
            return
        _playlistRemoveRequest += 1
        playlistRemove = {pending: true, playlistId: _playlistLibraryId,
                          setVideoIds: items.map(function(item) { return item.setVideoId })}
        py.call("felismusic.controller.remove_playlist_songs", [_playlistLibraryId, items, _playlistRemoveRequest])
    }

    function finishPlaylistRemoval(result) {
        if (result.request !== _playlistRemoveRequest || !playlistRemove.pending
                || result.playlistId !== playlistRemove.playlistId)
            return
        var setVideoIds = playlistRemove.setVideoIds
        playlistRemove = {playlistId: result.playlistId, outcome: result.outcome}
        if (result.outcome !== "removed" && result.outcome !== "missing")
            return
        var key = "$" + result.playlistId
        var removed = _removedPlaylistRows[key] || []
        _removedPlaylistRows[key] = removed.concat(setVideoIds)
        if (queueSourceId.replace(/^VL/, "") === result.playlistId)
            queueSourceId = ""
        if (_playlistLibraryId === result.playlistId) {
            var previousCount = playlistResults.count
            for (var i = playlistResults.count - 1; i >= 0; --i) {
                if (setVideoIds.indexOf(playlistResults.get(i).setVideoId) >= 0)
                    playlistResults.remove(i, 1)
            }
            refreshPlaylistViewItems()
            var delta = previousCount - playlistResults.count
            if (delta > 0) {
                var header = {}
                Object.keys(playlistHeader).forEach(function(key) { header[key] = playlistHeader[key] })
                if (typeof header.total === "number") header.total = Math.max(playlistResults.count, header.total - delta)
                header.duration = "" // Old server duration no longer describes this collection.
                playlistHeader = header
            }
        }
    }

    function appendPlaylistRows(songs) {
        var removed = _removedPlaylistRows["$" + _playlistLibraryId] || []
        for (var i = 0; i < songs.length; ++i) {
            if (removed.indexOf(songs[i].setVideoId) < 0)
                playlistResults.append(songs[i])
        }
        refreshPlaylistViewItems()
    }

    function canMovePlaylistSong(request, index, direction) {
        var neighbor = index + direction
        return canRateSongs && request === _playlistRequest && !!playlistEditor && !playlistBusy && !playlistHasMore
            && !playlistError.length
            && !playlistRemove.pending && !playlistMove.pending && !playlistDelete.pending
            && !(playlistMove.outcome === "uncertain" && playlistMove.playlistId === _playlistLibraryId)
            && !(playlistRemove.outcome === "uncertain" && playlistRemove.playlistId === _playlistLibraryId)
            && (direction === -1 || direction === 1) && index >= 0 && index < playlistResults.count
            && neighbor >= 0 && neighbor < playlistResults.count
            && !!playlistViewItems[index] && !!playlistViewItems[neighbor]
            && !!playlistViewItems[index].setVideoId && !!playlistViewItems[neighbor].setVideoId
    }

    function movePlaylistSong(request, index, direction) {
        if (!canMovePlaylistSong(request, index, direction))
            return
        var row = playlistResults.get(index)
        var neighbor = playlistResults.get(index + direction)
        _playlistMoveRequest += 1
        playlistMove = {pending: true, playlistId: _playlistLibraryId}
        py.call("felismusic.controller.move_playlist_song", [_playlistLibraryId,
                {setVideoId: row.setVideoId, videoId: row.playlistVideoId},
                {setVideoId: neighbor.setVideoId, videoId: neighbor.playlistVideoId},
                direction, _removedPlaylistRows["$" + _playlistLibraryId] || [], _playlistMoveRequest])
    }

    function applyPlaylistOrder(order) {
        var removed = _removedPlaylistRows["$" + _playlistLibraryId] || []
        var visible = order.filter(function(item) { return removed.indexOf(item) < 0 })
        if (visible.length !== playlistResults.count)
            return false
        var counts = {}
        for (var i = 0; i < playlistResults.count; ++i) {
            var key = "$" + playlistResults.get(i).setVideoId
            counts[key] = (counts[key] || 0) + 1
        }
        for (var j = 0; j < visible.length; ++j) {
            var wanted = "$" + visible[j]
            if (!counts[wanted])
                return false
            counts[wanted] -= 1
        }
        for (var at = 0; at < visible.length; ++at) {
            var from = at
            while (playlistResults.get(from).setVideoId !== visible[at])
                from += 1
            if (from !== at)
                playlistResults.move(from, at, 1)
        }
        refreshPlaylistViewItems()
        return true
    }

    function finishPlaylistMove(result) {
        if (result.request !== _playlistMoveRequest || !playlistMove.pending || result.playlistId !== playlistMove.playlistId)
            return
        playlistMove = {playlistId: result.playlistId, outcome: result.outcome}
        if (result.outcome !== "moved")
            return
        if (queueSourceId.replace(/^VL/, "") === result.playlistId)
            queueSourceId = ""
        if (_playlistLibraryId !== result.playlistId || !applyPlaylistOrder(result.order))
            playlistItemsChanged(result.playlistId)
    }

    function beginPlaylistEdit(request) {
        if (!canRateSongs || request !== _playlistRequest || !playlistEditor || playlistBusy || playlistEdit.pending || playlistDelete.pending)
            return false
        playlistEdit = {playlistId: _playlistLibraryId, details: playlistEditor}
        return true
    }

    function beginPlaylistDelete(request) {
        if (!canRateSongs || request !== _playlistRequest || !playlistEditor || !playlistEditor.title
                || playlistBusy || playlistHasMore || playlistError.length || playlistDelete.pending
                || playlistMove.pending || playlistRemove.pending || playlistEdit.pending
                || (playlistSave.pending && playlistSave.playlistId === _playlistLibraryId)
                || isPlaylistDeleted(_playlistLibraryId))
            return false
        if (playlistDelete.playlistId !== _playlistLibraryId || playlistDelete.outcome !== "uncertain")
            playlistDelete = {playlistId: _playlistLibraryId, title: playlistEditor.title}
        return true
    }

    function confirmPlaylistDelete() {
        var state = playlistDelete
        if (!canRateSongs || !state.playlistId || state.pending || state.outcome === "deleted")
            return
        var recheck = state.outcome === "uncertain"
        if (state.outcome && !recheck)
            return
        _playlistDeleteRequest += 1
        playlistDelete = {playlistId: state.playlistId, title: state.title, pending: true}
        py.call("felismusic.controller.delete_playlist", [state.playlistId, state.title, _playlistDeleteRequest, recheck])
    }

    function finishPlaylistDelete(result) {
        var state = playlistDelete
        if (result.request !== _playlistDeleteRequest || !state.pending || result.playlistId !== state.playlistId)
            return
        var target = result.playlistId
        if (result.outcome === "deleted") {
            _deletedPlaylists = _deletedPlaylists.concat(target)
            _pendingCreatedPlaylists = _pendingCreatedPlaylists.filter(function(row) { return !isPlaylistDeleted(row.playlistId) })
            delete _removedPlaylistRows["$" + target]
            var row = libraryPlaylistRow(target)
            if (row >= 0)
                libraryResults.remove(row, 1)
            for (var i = playlistSearchResults.count - 1; i >= 0; --i) {
                if (isPlaylistDeleted(playlistSearchResults.get(i).playlistId))
                    playlistSearchResults.remove(i, 1)
            }
            if (playlistSave.targets) {
                var save = playlistSave
                var updated = {}
                Object.keys(save).forEach(function(key) { updated[key] = save[key] })
                updated.targets = save.targets.filter(function(item) { return !isPlaylistDeleted(item.playlistId) })
                playlistSave = updated
            }
            if (_playlistLibraryId === target) {
                playlistEditor = null
                playlistViewItems = []
                playlistResults.clear()
            }
            if (queueSourceId.replace(/^VL/, "") === target)
                queueSourceId = ""
        }
        playlistDelete = {playlistId: target, title: state.title, outcome: result.outcome}
        if (result.outcome === "deleted")
            playlistDeleted(target)
    }

    function savePlaylistEdit(title, description, privacy) {
        var edit = playlistEdit
        title = title.trim()
        if (!canRateSongs || !edit.playlistId || edit.pending || edit.locked
                || !title.length || /[<>]/.test(title + description)
                || ["PRIVATE", "UNLISTED", "PUBLIC"].indexOf(privacy) < 0)
            return
        _playlistEditRequest += 1
        playlistEdit = {playlistId: edit.playlistId, details: edit.details, pending: true}
        py.call("felismusic.controller.edit_playlist", [edit.playlistId, title, description, privacy, _playlistEditRequest])
    }

    function finishPlaylistEdit(result) {
        var edit = playlistEdit
        if (result.request !== _playlistEditRequest || result.playlistId !== edit.playlistId || !edit.pending)
            return
        var saved = result.outcome === "saved"
        if (saved) {
            if (_playlistLibraryId === result.playlistId) {
                playlistEditor = result.details
                playlistTitle = result.details.title
            }
            var row = libraryPlaylistRow(result.playlistId)
            if (row >= 0)
                libraryResults.setProperty(row, "title", result.details.title)
            _pendingCreatedPlaylists = _pendingCreatedPlaylists.map(function(item) {
                return item.playlistId.replace(/^VL/, "") === result.playlistId
                    ? {playlistId: item.playlistId, title: result.details.title, thumbnail: item.thumbnail}
                    : item
            })
        }
        playlistEdit = {playlistId: edit.playlistId, details: saved ? result.details : edit.details,
                        outcome: result.outcome, locked: saved || result.outcome === "uncertain"}
    }

    function cancelBrowse(lane, request) {
        if (sourceMatches(lane, request)) return
        if (request !== undefined && request !== (lane === "library" ? _libraryRequest : _playlistRequest))
            return
        if (lane === "library") {
            _libraryRequest += 1
            libraryBusy = false
        } else {
            _playlistRequest += 1
            playlistBusy = false
        }
        if (ready)
            py.call("felismusic.controller.cancel_browse", [lane, request === undefined ? null : request])
    }

    function clearLibrary() {
        cancelPage("catalog", _catalogRequest)
        cancelPage("content", _contentRequest)
        cancelBrowse("library")
        cancelBrowse("playlist")
        libraryResults.clear()
        playlistViewItems = []
        playlistResults.clear()
        libraryLoaded = false
        playlistLoaded = false
        playlistHasMore = false
        playlistDynamic = false
        libraryError = ""
        playlistError = ""
        playlistTitle = ""
    }

    function loadCatalog(category, order) {
        if (!ready || !accountName.length)
            return -1
        _catalogRequest += 1
        var args = [category, _catalogRequest]
        if (order !== undefined)
            args.push(order)
        py.call("felismusic.controller.load_catalog", args)
        return _catalogRequest
    }

    function loadContent(kind, browseId, section, radioId) {
        if (!ready)
            return -1
        _contentRequest += 1
        var args = [kind, browseId, section, _contentRequest]
        if (kind === "upload_artist" && radioId) args.push(radioId)
        py.call("felismusic.controller.load_content", args)
        return _contentRequest
    }

    function cancelPage(lane, request) {
        if (sourceMatches(lane, request)) return
        if (request < 0)
            return
        if (lane === "catalog" && request === _catalogRequest)
            _catalogRequest += 1
        else if (lane === "content" && request === _contentRequest)
            _contentRequest += 1
        else if (lane !== "content")
            return
        if (ready)
            py.call("felismusic.controller.cancel_browse", [lane, request === undefined ? null : request])
    }

    function clearSource() {
        _autoAdvance = false
        replay.stop()
        audio.stop()
        audio.source = ""
        if (_uri.length > 0 && ready)
            py.call("felismusic.controller.release", [_uri])
        _uri = ""
    }

    function searchSnapshot() {
        var items = []
        for (var i = 0; i < allSearchResults.count; ++i) {
            var copy = {}
            var row = allSearchResults.get(i)
            Object.keys(row).forEach(function(key) { copy[key] = row[key] })
            items.push(copy)
        }
        return items
    }

    function search(query, filter, scope) {
        var type = typeof filter === "string" ? filter : filter ? "playlists" : "songs"
        scope = scope || "catalog"
        if (!ready || query.trim().length === 0
                || ["catalog", "library", "uploads"].indexOf(scope) < 0
                || (scope !== "catalog" && !canRateSongs)
                || ["all", "songs", "playlists", "albums", "artists", "videos", "profiles", "podcasts", "episodes"].indexOf(type) < 0)
            return
        if (scope === "uploads" || (scope === "library" && ["all", "songs", "albums", "artists"].indexOf(type) < 0))
            type = "all"
        if (searchResultType !== type || searchResultScope !== scope) {
            results.clear()
            playlistSearchResults.clear()
            collectionSearchResults.clear()
            allSearchResults.clear()
        }
        searchResultQuery = query.trim()
        searchResultType = type
        searchResultScope = scope
        searchShowsPlaylists = type === "playlists"
        errorMessage = ""
        searchBusy = true
        hasSearched = true
        _searchRequest += 1
        py.call("felismusic.controller.search", [query, _searchRequest, type, scope])
    }

    function finishSearch(result) {
        if (result.request !== _searchRequest)
            return
        if (result.items) {
            allSearchResults.clear()
            for (var row = 0; row < result.items.length; ++row) {
                var item = result.items[row]
                if (item.kind !== "playlist" || !isPlaylistDeleted(item.playlistId))
                    allSearchResults.append(item)
            }
        } else {
            // Compatibility with an already-running older Python request.
            var model = searchShowsCollections ? collectionSearchResults : searchShowsPlaylists ? playlistSearchResults : results
            var items = searchShowsCollections ? result.collections : searchShowsPlaylists ? result.playlists : result.songs
            model.clear()
            for (var i = 0; i < items.length; ++i) {
                if (!searchShowsPlaylists || !isPlaylistDeleted(items[i].playlistId))
                    model.append(items[i])
            }
        }
        searchBusy = false
    }

    function loadMoreContent(request) {
        if (ready && request >= 0)
            py.call("felismusic.controller.request_more", ["content", request])
    }

    property string linkMessage: ""
    Timer { id: linkMessageTimer; interval: 3000; onTriggered: backend.linkMessage = "" }

    function publicLink(item) {
        return PublicLinks.link(item)
    }

    function copyPublicLink(url) {
        if (!PublicLinks.valid(url)) return false
        try {
            Clipboard.text = url
            linkMessage = qsTr("Link copied")
            linkMessageTimer.restart()
            return true
        } catch (error) {
            linkMessage = qsTr("Could not copy the link.")
            linkMessageTimer.restart()
            return false
        }
    }

    function openPublicLink(url) {
        if (!PublicLinks.valid(url)) return false
        if (Qt.openUrlExternally(url)) return true
        linkMessage = qsTr("Could not open the link.")
        linkMessageTimer.restart()
        return false
    }

    function sourceTarget(song) {
        return Origin.target(song)
    }

    function returnToSource(target) {
        if (!ready || !target || !Origin.route(target.context)) return false
        sourceReturnRequested(target)
        return true
    }

    function sourceNotice(message) {
        linkMessage = message
        linkMessageTimer.restart()
    }

    function sourceSong(song, context, index) {
        var copy = {}
        Object.keys(song).forEach(function(key) { copy[key] = song[key] })
        copy.originJson = Queue.withOrigin([song], context, index)[0].originJson
        return copy
    }

    function playSong(song) {
        return startQueue([song], 0, "", "")
    }

    function refreshPlaylistViewItems() {
        var items = []
        for (var i = 0; i < playlistResults.count; ++i) {
            var row = playlistResults.get(i)
            var copy = {}
            Object.keys(row).forEach(function(key) { copy[key] = row[key] })
            items.push(copy)
        }
        playlistViewItems = items
    }

    function playlistSnapshot() {
        return playlistViewItems.slice()
    }

    function playPlaylist(index, playlistId) {
        if (!startQueue(playlistSnapshot(), index, playlistId, playlistTitle, false,
                {destination: "playlist", playlistId: playlistId, title: playlistTitle, generated: playlistDynamic})) return false
        bindSource("playlist", _playlistRequest, playlistHasMore, playlistDynamic)
        return true
    }

    function playCollectionAction(action, songs, sourceId, title, mixId, origin) {
        if (!ready || mixBusy || !songs.some(function(song) { return song.playable }))
            return false
        if (action === "shuffle")
            return shuffleCollection(songs, sourceId, title, origin)
        if (action === "mix")
            return startCollectionMix(mixId, title, "collection", origin)
        if (action === "next" || action === "end")
            return enqueueSongs(songs, action === "next", origin)
        return false
    }

    function shuffleCollection(songs, sourceId, title, origin) {
        var copy = Queue.snapshot(songs)
        var indices = []
        for (var i = 0; i < copy.length; ++i)
            if (copy[i].playable) indices.push(i)
        if (!indices.length)
            return false
        var first = indices[Math.floor(Math.random() * indices.length)]
        return startQueue(copy, first, sourceId, title, true, origin)
    }

    function startQueue(songs, index, sourceId, title, shuffle, origin) {
        var copy = Queue.withOrigin(songs, origin || {destination: sourceId ? "playlist" : "manual", playlistId: sourceId, title: title}, 0)
        if (!ready || !Queue.playableAt(copy, index))
            return false
        releaseSource()
        stop()
        radioActive = false
        shuffleEnabled = shuffle === true
        repeatMode = 0
        _queueSnapshot = copy
        _playOrder = Queue.makeOrder(copy, index, shuffleEnabled)
        rebuildQueueView()
        queueSourceId = sourceId
        queueTitle = title
        playQueueIndex(index)
        return true
    }

    function sourceMatches(lane, request) {
        return sourceLoading && _sourceLane === lane && _sourceRequest === request
    }

    function bindSource(lane, request, more, dynamic, uploaded) {
        sourceRetryAvailable = false
        sourceViewClosed = false
        sourceUploaded = uploaded === true || lane === "upload_mix"
        sourceDynamic = dynamic === true
        sourceFetching = sourceDynamic && lane === "playlist" && request === _playlistRequest && playlistBusy
        _sourceLane = lane
        _sourceRequest = request
        sourceLoading = more
        _sourceOffset = _queueSnapshot.length
        try { _sourceContext = JSON.parse(_queueSnapshot.length ? _queueSnapshot[0].originJson : "{}").context || {} }
        catch (error) { _sourceContext = {} }
        sourceMessage = ""
        if (more) py.call("felismusic.controller.pin_browse", [lane, request, true])
    }

    function closeBrowseView(lane, request) {
        if (sourceMatches(lane, request)) {
            sourceViewClosed = true
            return
        }
        if (lane === "playlist" || lane === "library") cancelBrowse(lane, request)
        else cancelPage(lane, request)
    }

    function releaseSource() {
        if (_sourceLane.length && ready) {
            py.call("felismusic.controller.pin_browse", [_sourceLane, _sourceRequest, false])
            // The old dynamic reader can outlive its destroyed source page.
            // A more recent playlist view has its own independent reader.
            if (sourceViewClosed || _sourceLane === "upload_mix"
                    || (_sourceLane === "playlist" && _sourceRequest !== _playlistRequest)
                    || (_sourceLane === "catalog" && _sourceRequest !== _catalogRequest)
                    || (_sourceLane === "content" && _sourceRequest !== _contentRequest))
                py.call("felismusic.controller.cancel_browse", [_sourceLane, _sourceRequest])
        }
        _sourceLane = ""
        sourceViewClosed = false
        _sourceContext = ({})
        _sourceOffset = 0
        sourceUploaded = false
        _sourceRequest = -1
        sourceLoading = false
        sourceDynamic = false
        sourceRetryAvailable = false
        sourceFetching = false
        waitingForSource = false
        sourceMessage = ""
    }

    function appendSource(lane, result) {
        if (!sourceMatches(lane, result.request)) return
        // Preserve occurrences, unavailable rows and source indices. This is
        // source pagination, unlike radio's deduplicated recommendations.
        var additions = Queue.withOrigin(result.items || result.songs || [], _sourceContext, _sourceOffset)
        _sourceOffset += additions.length
        var songs = _queueSnapshot.slice(0)
        var order = _playOrder.slice(0)
        var view = _queueViewOrder.slice(0)
        for (var i = 0; i < additions.length; ++i) {
            var index = songs.length
            songs.push(additions[i])
            if (additions[i].playable) order.push(index)
            view.push(index)
        }
        var previous = _queueSnapshot.length
        _queueSnapshot = songs
        _playOrder = order
        _queueViewOrder = view
        for (var j = previous; j < songs.length; ++j) appendQueueRow(j)
        sourceFetching = false
        sourceRetryAvailable = false
        sourceMessage = ""
        sourceLoading = result.more === true
        if (!sourceLoading)
            py.call("felismusic.controller.pin_browse", [lane, result.request, false])
        if (waitingForSource) {
            var next = Queue.step(_playOrder, queueIndex, 1, !sourceLoading && repeatMode === 1)
            if (next >= 0 && (!queueRemovalPending || next !== queueIndex)) {
                waitingForSource = false
                playQueueIndex(next)
            } else if (!sourceLoading) {
                waitingForSource = false
                stop()
            }
        }
        syncPrefetch()
    }

    function sourceFailed(lane, result) {
        if (!sourceMatches(lane, result.request)) return
        sourceFetching = false
        sourceRetryAvailable = sourceDynamic && result.retryable === true
        if (sourceRetryAvailable) {
            sourceMessage = qsTr("Could not load more songs. You can retry this mix without restarting it.")
            return
        }
        sourceLoading = false
        if (waitingForSource && queueRemovalPending)
            stop()
        waitingForSource = false
        sourceMessage = qsTr("Only part of the list was loaded. Return to the list and Refresh to try again.")
    }

    function requestPlaylistMore(request) {
        var bound = sourceMatches("playlist", request) && sourceDynamic
        var visible = request === _playlistRequest && playlistDynamic && playlistHasMore
        if ((!bound && !visible) || (bound && sourceFetching) || (visible && playlistBusy))
            return
        if (bound) {
            sourceFetching = true
            sourceRetryAvailable = false
            sourceMessage = ""
        }
        if (visible) {
            playlistBusy = true
            playlistError = ""
        }
        py.call("felismusic.controller.request_more", ["playlist", request])
    }

    function maybeSourceMore() {
        if (!sourceLoading || !sourceDynamic || sourceFetching || sourceRetryAvailable || preparing
                || (!_autoAdvance && !waitingForSource)) return
        if (_playOrder.length - _playOrder.indexOf(queueIndex) - 1 <= 5)
            requestPlaylistMore(_sourceRequest)
    }

    function retryMixContinuation() {
        if (sourceRetryAvailable && !sourceFetching) {
            requestPlaylistMore(_sourceRequest)
        } else if (radioActive && _radioArmed && !refillBusy && radioMessage.length > 0) {
            _refillNextAt = 0
            maybeRefill()
        }
    }

    function rebuildQueueView() {
        queueResults.clear()
        var order = Queue.displayOrder(_queueSnapshot, _playOrder, shuffleEnabled)
        for (var i = 0; i < order.length; ++i) {
            var sourceIndex = order[i]
            appendQueueRow(sourceIndex)
        }
        _queueViewOrder = order
    }

    function appendQueueRow(sourceIndex) {
        var song = _queueSnapshot[sourceIndex]
        queueResults.append({originJson: song.originJson || "", kind: song.kind || "song", videoId: song.videoId, title: song.title, subtitle: song.subtitle,
                             thumbnail: song.thumbnail, duration: song.duration,
                             album: song.album, likeStatus: song.likeStatus,
                             albumId: song.albumId, artistLinksJson: song.artistLinksJson,
                             playable: song.playable, sourceIndex: sourceIndex})
    }

    function syncPrefetch() {
        // During a transition Python owns the pending handoff; do not cancel it.
        if (!ready || preparing || !hasSource || !_autoAdvance)
            return
        var index = repeatMode === 2 && !queueRemovalPending ? -1
            : Queue.step(_playOrder, queueIndex, 1, repeatMode === 1 && !sourceLoading)
        var videoId = index >= 0 && index !== queueIndex ? _queueSnapshot[index].videoId : ""
        py.call("felismusic.controller.prefetch", [videoId])
    }

    function enqueueSong(song, next, origin) {
        return enqueueSongs([song], next, origin)
    }

    function canMoveQueueItem(sourceIndex, direction) {
        if (!canMoveQueue || (direction !== -1 && direction !== 1))
            return false
        var from = _queueViewOrder.indexOf(sourceIndex)
        var to = from + direction
        return from >= 0 && to >= 0 && to < _queueViewOrder.length
            && (!shuffleEnabled || (Queue.playableAt(_queueSnapshot, sourceIndex)
                && Queue.playableAt(_queueSnapshot, _queueViewOrder[to])))
    }

    function moveQueueItem(sourceIndex, direction) {
        if (!canMoveQueueItem(sourceIndex, direction))
            return false
        if (refillBusy) cancelRefill()
        var from = _queueViewOrder.indexOf(sourceIndex)
        var to = from + direction
        var neighbor = _queueViewOrder[to]
        if (shuffleEnabled) {
            var order = _playOrder.slice()
            var neighborPosition = order.indexOf(neighbor)
            order[order.indexOf(sourceIndex)] = neighbor
            order[neighborPosition] = sourceIndex
            _playOrder = order
            var view = _queueViewOrder.slice()
            view[from] = neighbor
            view[to] = sourceIndex
            _queueViewOrder = view
            queueResults.move(from, to, 1)
        } else {
            var songs = _queueSnapshot.slice()
            var current = songs[queueIndex]
            songs[sourceIndex] = songs[neighbor]
            songs[neighbor] = _queueSnapshot[sourceIndex]
            _queueSnapshot = songs
            queueIndex = songs.indexOf(current)
            _playOrder = Queue.makeOrder(songs, queueIndex, false)
            // Positions no longer map to rows of the original playlist.
            queueSourceId = ""
            queueResults.move(from, to, 1)
            queueResults.setProperty(from, "sourceIndex", sourceIndex)
            queueResults.setProperty(to, "sourceIndex", neighbor)
        }
        syncPrefetch()
        return true
    }

    function canRemoveQueueItem(sourceIndex) {
        return canMoveQueue && _queueViewOrder.indexOf(sourceIndex) >= 0
            && (!queueRemovalPending || sourceIndex !== queueIndex)
    }

    function removeQueueItem(sourceIndex) {
        if (!canRemoveQueueItem(sourceIndex))
            return false
        if (sourceIndex === queueIndex && (hasSource || _uri.length))
            queueRemovalPending = true
        else
            removeQueueOccurrence(sourceIndex)
        syncPrefetch()
        return true
    }

    function removeQueueOccurrence(sourceIndex, selection) {
        if (refillBusy) cancelRefill()
        var removingCurrent = sourceIndex === queueIndex
        if (selection === undefined) {
            selection = queueIndex
            if (removingCurrent) {
                selection = Queue.step(_playOrder, queueIndex, 1, repeatMode === 1 && !sourceLoading)
                if (selection < 0 || selection === sourceIndex)
                    selection = Queue.step(_playOrder, queueIndex, -1, false)
            }
        }
        function remap(index) { return index > sourceIndex ? index - 1 : index }
        function remaining(index) { return index !== sourceIndex }
        var row = _queueViewOrder.indexOf(sourceIndex)
        _queueSnapshot = _queueSnapshot.slice(0, sourceIndex).concat(_queueSnapshot.slice(sourceIndex + 1))
        _playOrder = _playOrder.filter(remaining).map(remap)
        _queueViewOrder = _queueViewOrder.filter(remaining).map(remap)
        queueResults.remove(row, 1)
        for (var i = 0; i < _queueViewOrder.length; ++i) {
            if (_queueViewOrder[i] >= sourceIndex)
                queueResults.setProperty(i, "sourceIndex", _queueViewOrder[i])
        }
        queueSourceId = ""
        queueIndex = remap(selection)
        if (removingCurrent) {
            queueRemovalPending = false
            currentSong = queueIndex >= 0 ? _queueSnapshot[queueIndex] : ({})
        }
    }

    function enqueueSongs(songs, next, origin) {
        if (!ready)
            return false
        var updated = Queue.insertSongs(_queueSnapshot, _playOrder, queueIndex,
                                        Queue.withOrigin(songs, origin, 0), next, shuffleEnabled)
        if (!updated)
            return false
        var discardFinished = queueRemovalPending && (waitingForRadio || waitingForSource)
        cancelRefill()
        if (mixBusy)
            cancelMix()
        var wasEmpty = queueIndex < 0
        _queueSnapshot = updated.songs
        _playOrder = updated.order
        queueIndex = updated.current
        // After an edit this is a custom queue, not an index map of a playlist.
        queueSourceId = ""
        queueTitle = qsTr("Queue")
        if (wasEmpty) {
            shuffleEnabled = false
            repeatMode = 0
            currentSong = _queueSnapshot[queueIndex]
        }
        rebuildQueueView()
        if (discardFinished)
            removeQueueOccurrence(queueIndex)
        syncPrefetch()
        return true
    }

    function setShuffleEnabled(enabled) {
        enabled = !!enabled
        if (shuffleEnabled === enabled)
            return
        if (waitingForRadio && queueRemovalPending)
            stop()
        else
            cancelRefill()
        if (mixBusy)
            cancelMix()
        shuffleEnabled = enabled
        _playOrder = Queue.makeOrder(_queueSnapshot, queueIndex, shuffleEnabled)
        rebuildQueueView()
        syncPrefetch()
    }

    function setRepeatMode(mode) {
        if (waitingForRadio && queueRemovalPending)
            stop()
        else
            cancelRefill()
        if (mixBusy)
            cancelMix()
        if (mode === 0 || mode === 1 || mode === 2)
            repeatMode = mode
        syncPrefetch()
    }

    function playQueueIndex(index) {
        if (!ready || !Queue.playableAt(_queueSnapshot, index))
            return
        if (queueRemovalPending) {
            if (index === queueIndex)
                return
            removeQueueOccurrence(queueIndex, index)
            index = queueIndex
        }
        waitingForSource = false
        waitingForRadio = false
        queueIndex = index
        prepareSong(_queueSnapshot[index])
    }

    function next() {
        if (canNext)
            playQueueIndex(_nextQueueIndex)
    }

    function previous() {
        if (hasSource && seekable && position > 3000) {
            seek(0)
            return
        }
        var index = Queue.step(_playOrder, queueIndex, -1, repeatMode === 1)
        playQueueIndex(index >= 0 ? index : queueIndex)
    }

    function clearQueue() {
        releaseSource()
        stop()
        radioActive = false
        _queueSnapshot = []
        _playOrder = []
        _queueViewOrder = []
        queueResults.clear()
        queueIndex = -1
        queueTitle = ""
        queueSourceId = ""
        currentSong = ({})
    }

    function prepareSong(song) {
        if (!ready)
            return
        if (mixBusy)
            cancelMix()
        errorMessage = ""
        _playRequest += 1
        clearSource()
        currentSong = Queue.snapshot([song])[0]
        preparing = true
        if (castSelected)
            py.call("felismusic.controller.cast_play", [currentSong, _playRequest])
        else
            py.call("felismusic.controller.play", [song.videoId, _playRequest])
    }

    function stop() {
        waitingForSource = false
        _radioArmed = false
        cancelRefill()
        if (mixBusy)
            cancelMix()
        _autoAdvance = false
        _playRequest += 1
        preparing = false
        if (ready)
            py.call("felismusic.controller.stop", [])
        clearSource()
        if (queueRemovalPending)
            removeQueueOccurrence(queueIndex)
    }

    // MPRIS Play and Pause are separate, idempotent commands.
    function remotePlay() {
        if (ready && !outputBusy && !mixBusy && !preparing && !waitingForRadio && !waitingForSource && !playing)
            togglePlayback()
    }

    function remotePause() {
        if (!ready)
            return
        if (outputBusy || preparing || waitingForRadio || waitingForSource)
            stop()
        else if (playing) {
            if (castSelected) outputControl.command("pause")
            else audio.pause()
        }
    }

    function togglePlayback() {
        if (outputBusy) return
        if (waitingForRadio || waitingForSource) {
            stop()
            return
        }
        if (preparing)
            return
        if (playing) {
            if (castSelected) outputControl.command("pause")
            else audio.pause()
        } else if (hasSource) {
            if (castSelected) outputControl.command("play")
            else audio.play()
        }
        else if (currentSong.videoId)
            playQueueIndex(queueIndex)
    }

    function seek(milliseconds) {
        if (!outputBusy && seekable) {
            var target = Math.round(milliseconds)
            if (castSelected) outputControl.command("seek", target)
            else audio.seek(target)
            playbackSeeked(target)
        }
    }

    function ratingFor(song) {
        if (!song || ["song", "video", "upload_song"].indexOf(song.kind || "song") < 0) return "UNKNOWN"
        var rating = songRatings[song.videoId] || song.likeStatus || "UNKNOWN"
        return ["LIKE", "DISLIKE", "INDIFFERENT"].indexOf(rating) >= 0 ? rating : "UNKNOWN"
    }

    function forgetRatingLookup(videoId) {
        var lookups = {}
        Object.keys(ratingLookups).forEach(function(id) {
            if (id !== videoId) lookups[id] = ratingLookups[id]
        })
        ratingLookups = lookups
    }

    function loadRating(song, retry) {
        if (!canRateSongs || !song || song.playable === false || !song.videoId
                || ["song", "video", "upload_song"].indexOf(song.kind || "song") < 0
                || !/^[A-Za-z0-9_-]{11}$/.test(song.videoId)
                || ratingFor(song) !== "UNKNOWN"
                || (ratingAction.pending && ratingAction.videoId === song.videoId)) return false
        var old = ratingLookups[song.videoId]
        if (old && (old.pending || !retry)) return false
        var lookups = {}
        Object.keys(ratingLookups).forEach(function(id) { lookups[id] = ratingLookups[id] })
        _ratingLookupRequest += 1
        lookups[song.videoId] = {request: _ratingLookupRequest, pending: true}
        ratingLookups = lookups
        py.call("felismusic.controller.song_rating", [song.videoId, _ratingLookupRequest])
        return true
    }

    function applySongRating(videoId, rating) {
        var changes = {}
        changes[videoId] = rating
        applySongRatings(changes)
    }

    function applySongRatings(changes) {
        var lookups = {}
        Object.keys(ratingLookups).forEach(function(id) {
            if (!changes[id]) lookups[id] = ratingLookups[id]
        })
        ratingLookups = lookups
        var updated = {}
        Object.keys(songRatings).forEach(function(id) { updated[id] = songRatings[id] })
        Object.keys(changes).forEach(function(id) { updated[id] = changes[id] })
        songRatings = updated
        // Keep occurrence identities/order and audio untouched. Views use
        // ratingFor's session cache even when a later page contains stale data.
        for (var i = 0; i < _queueSnapshot.length; ++i) {
            var rating = changes[_queueSnapshot[i].videoId]
            if (rating) _queueSnapshot[i].likeStatus = rating
        }
        for (var row = 0; row < queueResults.count; ++row) {
            var value = changes[queueResults.get(row).videoId]
            if (value) queueResults.setProperty(row, "likeStatus", value)
        }
        if (changes[currentSong.videoId]) {
            var song = Queue.snapshot([currentSong])[0]
            song.likeStatus = changes[currentSong.videoId]
            currentSong = song
        }
    }

    function rememberLikedRatings(items, writeRequest) {
        // A fresh visit can reflect changes made outside FelisMusic, but a
        // page requested before a local write cannot replace that write.
        if (!canRateSongs || writeRequest !== _ratingRequest) return
        var changes = {}
        for (var i = 0; i < items.length; ++i) {
            var song = items[i]
            if (ratingAction.pending && ratingAction.videoId === song.videoId) continue
            if (["LIKE", "DISLIKE", "INDIFFERENT"].indexOf(song.likeStatus) >= 0)
                changes[song.videoId] = song.likeStatus
        }
        if (Object.keys(changes).length) applySongRatings(changes)
    }

    function finishRatingLookup(result, failed) {
        var lookup = ratingLookups[result.videoId]
        if (!canRateSongs || !lookup || !lookup.pending || lookup.request !== result.request) return
        if (["LIKE", "DISLIKE", "INDIFFERENT"].indexOf(result.rating) < 0) failed = true
        var lookups = {}
        Object.keys(ratingLookups).forEach(function(id) { lookups[id] = ratingLookups[id] })
        lookups[result.videoId] = {request: result.request, failed: failed}
        ratingLookups = lookups
        if (!failed) applySongRating(result.videoId, result.rating)
    }

    function toggleCurrentSongRating(wanted) {
        if (!canRateSongs || ratingAction.pending || !currentSong || !currentSong.playable
                || ["LIKE", "DISLIKE"].indexOf(wanted) < 0)
            return
        // Freeze the target at the click; completion must never rate the next song.
        var song = Queue.snapshot([currentSong])[0]
        var previous = ratingFor(song)
        if (previous === "UNKNOWN") return
        rateSong(song, previous === wanted ? "INDIFFERENT" : wanted)
    }

    function rateSong(song, rating) {
        if (!canRateSongs || ratingAction.pending || !song || !song.playable
                || ["song", "video", "upload_song"].indexOf(song.kind || "song") < 0
                || !/^[A-Za-z0-9_-]{11}$/.test(song.videoId || "")
                || ["LIKE", "DISLIKE", "INDIFFERENT"].indexOf(rating) < 0)
            return
        // A read started before this write must never overwrite its outcome.
        forgetRatingLookup(song.videoId)
        _ratingRequest += 1
        ratingAction = {videoId: song.videoId, pending: true}
        py.call("felismusic.controller.rate_song", [song.videoId, rating, _ratingRequest])
    }

    function finishRating(result, failed) {
        if (!ratingAction.pending || result.request !== _ratingRequest
                || result.videoId !== ratingAction.videoId)
            return
        if (["LIKE", "DISLIKE", "INDIFFERENT"].indexOf(result.rating) < 0) failed = true
        if (!failed) {
            applySongRating(result.videoId, result.rating)
            likedRevision += 1
        }
        ratingAction = {videoId: result.videoId, failed: failed}
    }

    function loadSongLibrary(song) {
        if (song && ["upload_song", "episode"].indexOf(song.kind) >= 0)
            return
        if (!canRateSongs || !song.playable || songLibraryAction.writing
                || (songLibraryAction.pending && songLibraryAction.videoId === song.videoId))
            return
        _songLibraryRequest += 1
        songLibraryAction = {videoId: song.videoId, pending: true}
        py.call("felismusic.controller.song_library", [song.videoId, song.albumId, _songLibraryRequest])
    }

    function changeSongLibrary(song) {
        if (!canRateSongs || songLibraryAction.videoId !== song.videoId
                || songLibraryAction.pending || typeof songLibraryAction.inLibrary !== "boolean")
            return
        var wanted = !songLibraryAction.inLibrary
        _songLibraryRequest += 1
        songLibraryAction = {videoId: song.videoId, pending: true, writing: true}
        py.call("felismusic.controller.song_library", [song.videoId, song.albumId, _songLibraryRequest, wanted])
    }

    function finishSongLibrary(result, failed) {
        if (result.request !== _songLibraryRequest || result.videoId !== songLibraryAction.videoId)
            return
        songLibraryAction = {videoId: result.videoId, inLibrary: result.inLibrary,
                             failed: failed, unverified: failed && result.refresh}
        if (result.refresh)
            songLibraryRevision += 1
    }

    function changeAlbumLibrary(browseId, controls) {
        if (!canRateSongs || albumLibraryTarget.length || !controls || !controls.playlistId
                || typeof controls.inLibrary !== "boolean")
            return
        _albumLibraryRequest += 1
        albumLibraryTarget = browseId
        py.call("felismusic.controller.album_library",
                [browseId, controls.playlistId, _albumLibraryRequest, !controls.inLibrary])
    }

    function finishAlbumLibrary(result, failed) {
        if (result.request !== _albumLibraryRequest)
            return
        albumLibraryTarget = ""
        albumLibraryFinished(result, failed)
        if (result.refresh)
            albumLibraryRevision += 1
    }

    function changePlaylistLibrary(request) {
        var controls = playlistLibraryControls
        if (!canRateSongs || request !== _playlistRequest || playlistLibraryTarget.length
                || !controls || controls.playlistId !== _playlistLibraryId || typeof controls.inLibrary !== "boolean")
            return
        _playlistLibraryRequest += 1
        playlistLibraryTarget = controls.playlistId
        py.call("felismusic.controller.playlist_library",
                [playlistLibraryTarget, _playlistLibraryRequest, !controls.inLibrary])
    }

    function finishPlaylistLibrary(result, failed) {
        if (result.request !== _playlistLibraryRequest || result.playlistId !== playlistLibraryTarget)
            return
        playlistLibraryTarget = ""
        if (_playlistLibraryId === result.playlistId) {
            _playlistLibraryChecked = true
            playlistLibraryControls = failed ? null : result.controls
            playlistLibraryFailed = failed
        }
        if (result.refresh)
            playlistLibraryRevision += 1
    }

    function changeArtistSubscription(browseId, controls) {
        if (!canRateSongs || artistSubscriptionTarget || !controls || !controls.channelId
                || typeof controls.subscribed !== "boolean")
            return
        _artistSubscriptionRequest += 1
        artistSubscriptionTarget = {browseId: browseId.replace(/^MPLA/, ""), channelId: controls.channelId}
        py.call("felismusic.controller.artist_subscription",
                [browseId, controls.channelId, _artistSubscriptionRequest, !controls.subscribed])
    }

    function finishArtistSubscription(result, failed) {
        if (result.request !== _artistSubscriptionRequest)
            return
        artistSubscriptionTarget = null
        artistSubscriptionFinished(result, failed)
        if (result.refresh)
            artistSubscriptionRevision += 1
    }

    function resetSongAccountState() {
        _ratingRequest += 1
        _ratingLookupRequest += 1
        ratingLookups = ({})
        ratingAction = ({})
        songRatings = ({})
        _songLibraryRequest += 1
        songLibraryAction = ({})
        _albumLibraryRequest += 1
        albumLibraryTarget = ""
        _playlistLibraryRequest += 1
        playlistLibraryTarget = ""
        playlistLibraryControls = null
        playlistLibraryFailed = false
        _playlistLibraryChecked = true
        _artistSubscriptionRequest += 1
        artistSubscriptionTarget = null
        _playlistCreateRequest += 1
        playlistCreation = ({})
        _pendingCreatedPlaylists = []
        _playlistSaveRequest += 1
        playlistSave = ({})
        playlistEditor = null
        _playlistEditRequest += 1
        playlistEdit = ({})
        _playlistRemoveRequest += 1
        playlistRemove = ({})
        _removedPlaylistRows = ({})
        _playlistMoveRequest += 1
        playlistMove = ({})
        _playlistDeleteRequest += 1
        playlistDelete = ({})
        _deletedPlaylists = []
    }

    function beginLogin() {
        clearQueue()
        clearLibrary()
        _searchRequest += 1
        searchBusy = false
        hasSearched = false
        searchResultQuery = ""
        results.clear()
        playlistSearchResults.clear()
        collectionSearchResults.clear()
        allSearchResults.clear()
        currentSong = ({})
        accountBusy = true
        resetSongAccountState()
        errorMessage = ""
    }

    function verifyWebview() {
        if (!ready || loginBusy)
            return
        loginBusy = true
        _loginRequest += 1
        py.call("felismusic.controller.import_webview", [_loginRequest])
    }

    function cancelLogin() {
        _loginRequest += 1
        loginBusy = false
        accountBusy = false
        if (ready)
            py.call("felismusic.controller.cancel_login", [])
    }

    function logout() {
        clearQueue()
        clearLibrary()
        _searchRequest += 1
        searchBusy = false
        hasSearched = false
        searchResultQuery = ""
        results.clear()
        playlistSearchResults.clear()
        collectionSearchResults.clear()
        allSearchResults.clear()
        accountBusy = true
        resetSongAccountState()
        errorMessage = ""
        py.call("felismusic.controller.logout", [])
    }

    function timestamp(milliseconds) {
        var seconds = Math.max(0, Math.floor(milliseconds / 1000))
        var remainder = seconds % 60
        return Math.floor(seconds / 60) + ":" + (remainder < 10 ? "0" : "") + remainder
    }

    function trackInformation(song, sourceIndex) {
        var info = Queue.snapshot([song])[0]
        info.queuePosition = sourceIndex >= 0 ? _queueViewOrder.indexOf(sourceIndex) + 1 : 0
        info.queueCount = sourceIndex >= 0 ? _queueSnapshot.length : 0
        info.queueTitle = sourceIndex >= 0 ? queueTitle : ""
        if (sourceIndex >= 0 && sourceIndex === queueIndex && duration > 0)
            info.duration = timestamp(duration)
        return info
    }

    function cancelMix() {
        if (ready && mixBusy && _mixSeed.upload === true)
            py.call("felismusic.controller.cancel_browse", ["upload_mix", _mixRequest])
        _mixRequest += 1
        mixBusy = false
        if (ready)
            py.call("felismusic.controller.cancel_browse", ["mix"])
    }

    function startMix(song) {
        if (song && ["upload_song", "episode"].indexOf(song.kind) >= 0)
            return false
        var seed = Queue.snapshot([song])[0]
        if (!ready || !seed.playable)
            return false
        if (waitingForRadio && queueRemovalPending)
            stop()
        else
            cancelRefill()
        _mixRequest += 1
        _mixSeed = seed
        mixBusy = true
        errorMessage = ""
        py.call("felismusic.controller.load_mix", [seed.videoId, _mixRequest])
        return true
    }

    function startCollectionMix(playlistId, title, sourceKind, origin) {
        if (!ready || mixBusy || !/^[A-Za-z0-9_-]{1,200}$/.test(playlistId))
            return false
        if (waitingForRadio && queueRemovalPending)
            stop()
        else
            cancelRefill()
        _mixRequest += 1
        _mixSeed = {title: title, origin: origin, notify: sourceKind === "artist" || sourceKind === "liked"}
        mixBusy = true
        errorMessage = ""
        py.call(sourceKind === "artist" ? "felismusic.controller.load_artist_mix"
                                       : "felismusic.controller.load_collection_mix", [playlistId, _mixRequest])
        return true
    }

    function startUploadArtistMix(radioId, browseId, title) {
        if (!ready || !canRateSongs || mixBusy || !/^[A-Za-z0-9_-]{1,200}$/.test(radioId)
                || !/^FEmusic_library_privately_owned_artist[A-Za-z0-9_-]+$/.test(browseId))
            return false
        if (waitingForRadio && queueRemovalPending) stop()
        else cancelRefill()
        _mixRequest += 1
        _mixSeed = {title: title, radioId: radioId, browseId: browseId, upload: true}
        mixBusy = true
        errorMessage = ""
        py.call("felismusic.controller.load_upload_mix", [radioId, browseId, title, _mixRequest])
        return true
    }

    function applyUploadMix(result) {
        if (mixBusy && result.request === _mixRequest && _mixSeed.upload === true) {
            var title = _mixSeed.title
            var radioId = _mixSeed.radioId
            var songs = Queue.snapshot(result.items)
            var first = songs.findIndex(function(song) { return song.playable })
            if (first < 0) return
            mixBusy = false
            if (startQueue(songs, first, radioId, qsTr("Mix: %1").arg(title), false,
                    {destination: "content", kind: "upload_artist", browseId: _mixSeed.browseId, title: title, generated: true})) {
                bindSource("upload_mix", result.request, result.more, false, true)
                sourcePlaybackStarted(result.request)
            }
        } else {
            appendSource("upload_mix", result)
        }
    }

    function uploadMixFailed(result) {
        if (mixBusy && result.request === _mixRequest && _mixSeed.upload === true) {
            mixBusy = false
            errorMessage = qsTr("Could not load uploaded artist mix. Check the connection and try again.")
        } else {
            sourceFailed("upload_mix", result)
        }
    }

    function startArtistShuffle(browseId, title, order) {
        if (!ready || mixBusy || !/^(UC|MPLAUC)[A-Za-z0-9_-]+$/.test(browseId)
                || ["default", "a_to_z", "z_to_a"].indexOf(order) < 0)
            return false
        if (waitingForRadio && queueRemovalPending) stop()
        else cancelRefill()
        _mixRequest += 1
        _mixSeed = {title: title, notify: true, origin: {destination: "content", kind: "artist",
            browseId: browseId.replace(/^MPLA/, ""), section: "songs", order: order, title: title}}
        mixBusy = true
        errorMessage = ""
        py.call("felismusic.controller.load_artist_shuffle", [browseId, order, _mixRequest])
        return true
    }

    function applyMix(result) {
        if (!mixBusy || result.request !== _mixRequest)
            return
        var notify = _mixSeed.notify === true
        if (result.shuffle === true) {
            mixBusy = false
            if (shuffleCollection(result.songs, "", _mixSeed.title, _mixSeed.origin) && notify)
                sourcePlaybackStarted(result.request)
            return
        }
        mixBusy = false
        releaseSource()
        cancelRefill()
        var keepAudio = !result.collection && currentSong.videoId === _mixSeed.videoId && hasSource
        var seed = keepAudio ? currentSong : _mixSeed
        var context = {destination: "mix", seedVideoId: seed.videoId || "", title: seed.title || ""}
        var sourceOrigin = _mixSeed.origin
        if (!sourceOrigin && seed.originJson) {
            try { sourceOrigin = JSON.parse(seed.originJson).context } catch (error) {}
        }
        if (sourceOrigin) Object.keys(sourceOrigin).forEach(function(key) { context[key] = sourceOrigin[key] })
        context.generated = true
        radioOrigin = context
        var songs = Queue.withOrigin(result.collection ? result.songs : [seed].concat(result.songs), context, 0)
        if (!keepAudio)
            stop()
        queueRemovalPending = false
        shuffleEnabled = false
        repeatMode = 0
        _queueSnapshot = songs
        _playOrder = Queue.makeOrder(songs, 0, false)
        queueIndex = 0
        queueSourceId = ""
        queueTitle = qsTr("Mix: %1").arg(seed.title || qsTr("Untitled song"))
        currentSong = songs[0]
        radioActive = true
        _radioArmed = keepAudio
        rebuildQueueView()
        if (!keepAudio)
            playQueueIndex(0)
        else
            syncPrefetch()
        if (notify) sourcePlaybackStarted(result.request)
    }

    function cancelRefill() {
        _refillRequest += 1
        refillBusy = false
        waitingForRadio = false
        _refillNextAt = 0
        radioMessage = ""
        if (ready)
            py.call("felismusic.controller.cancel_browse", ["refill"])
    }

    function maybeRefill() {
        if (!ready || !radioActive || !_radioArmed || mixBusy || refillBusy
                || (!hasSource && !preparing && !waitingForRadio)
                || Date.now() < _refillNextAt)
            return false
        var position = _playOrder.indexOf(queueIndex)
        if (position < 0 || _playOrder.length - position - 1 > 5)
            return false
        var last = _playOrder[_playOrder.length - 1]
        if (!Queue.playableAt(_queueSnapshot, last))
            return false
        _refillRequest += 1
        refillBusy = true
        radioMessage = ""
        py.call("felismusic.controller.refill_mix", [_queueSnapshot[last].videoId, _refillRequest])
        return true
    }

    function refillFailed(request) {
        if (!refillBusy || request !== _refillRequest)
            return
        refillBusy = false
        _refillNextAt = Date.now() + 30000
        radioMessage = qsTr("No new recommendations yet. Retrying in 30 seconds.")
    }

    function applyRefill(result) {
        if (!refillBusy || result.request !== _refillRequest || !radioActive || !_radioArmed)
            return
        var updated = Queue.appendRadio(_queueSnapshot, _playOrder, Queue.withOrigin(result.songs, radioOrigin, 0))
        if (!updated.added) {
            refillFailed(result.request)
            return
        }
        refillBusy = false
        _refillNextAt = 0
        radioMessage = ""
        var oldView = _queueViewOrder
        _queueSnapshot = updated.songs
        _playOrder = updated.order
        var view = Queue.displayOrder(_queueSnapshot, _playOrder, shuffleEnabled)
        var samePrefix = true
        for (var i = 0; i < oldView.length; ++i) {
            if (oldView[i] !== view[i])
                samePrefix = false
        }
        if (samePrefix) {
            // Keep existing delegates/scroll position and any open context menu.
            for (var j = oldView.length; j < view.length; ++j)
                appendQueueRow(view[j])
            _queueViewOrder = view
        } else {
            rebuildQueueView()
        }
        if (waitingForRadio) {
            waitingForRadio = false
            var nextIndex = Queue.step(_playOrder, queueIndex, 1, false)
            if (nextIndex >= 0)
                playQueueIndex(nextIndex)
        }
        syncPrefetch()
    }

    function handleEnd() {
        if (!_autoAdvance || (!castSelected && (!_uri.length || audio.source.toString() !== _uri)))
            return
        var mode = (sourceLoading && repeatMode === 1) || (queueRemovalPending && repeatMode === 2) ? 0 : repeatMode
        var index = Queue.afterEnd(_queueSnapshot, queueIndex, _autoAdvance,
                                  castSelected ? "cast" : audio.source.toString(), castSelected ? "cast" : _uri, _playOrder, mode)
        if (queueRemovalPending && index === queueIndex)
            index = -1
        _autoAdvance = false
        if (index === queueIndex && index >= 0) {
            if (castSelected) prepareSong(currentSong)
            else restartCompletedSource()
        }
        else if (index >= 0)
            playQueueIndex(index)
        else if (sourceLoading) {
            clearSource()
            waitingForSource = true
            maybeSourceMore()
        } else if (radioActive && _radioArmed && (repeatMode === 0 || queueRemovalPending)) {
            clearSource()
            waitingForRadio = true
            maybeRefill()
        } else {
            stop()
        }
    }

    Timer {
        interval: 1000
        repeat: true
        running: backend.radioActive && backend._radioArmed
        onTriggered: backend.maybeRefill()
    }

    Timer {
        interval: 1000
        repeat: true
        running: backend.sourceLoading && backend.sourceDynamic
        onTriggered: backend.maybeSourceMore()
    }

    function restartCompletedSource() {
        // Some Qt/GStreamer backends stay at EndOfMedia after seek(0)/play().
        // Reopen the same retained local file on the next event-loop turn.
        _autoAdvance = false
        replay.request = _playRequest
        replay.uri = _uri
        audio.stop()
        audio.source = ""
        replay.restart()
    }

    function finishReplay() {
        var request = replay.request
        if (request !== _playRequest || !replay.uri.length || replay.uri !== _uri)
            return
        _autoAdvance = true
        audio.source = replay.uri
        if (request === _playRequest && _autoAdvance)
            audio.play()
    }

    Timer {
        id: replay
        property int request: -1
        property string uri: ""
        interval: 0
        onTriggered: backend.finishReplay()
    }

    Audio {
        id: audio
        autoPlay: false
        volume: outputControl.localVolume
        muted: outputControl.localMuted
        onSeekableChanged: { if (seekable && outputControl.localCandidate) outputControl.finishLocal() }
        onDurationChanged: { if (outputControl.localCandidate) outputControl.finishLocal() }
        onStatusChanged: {
            if (outputControl.localCandidate && (status === Audio.Loaded || status === Audio.Buffered))
                outputControl.finishLocal()
            if (!backend.castSelected && !outputControl.busy && status === Audio.EndOfMedia)
                backend.handleEnd()
        }
        onError: {
            if (outputControl.localCandidate) { outputControl.localFailed(); return }
            backend.stop()
            backend.errorMessage = qsTr("Could not play this track.")
        }
    }

    Timer {
        id: bridgeNotice
        objectName: "bridge-operation-notice"
        property string message: ""
        interval: 12000
        onTriggered: { if (backend.errorMessage === message) backend.errorMessage = "" }
    }

    Python {
        id: py
        onError: {
            backend.accountBusy = false
            backend.searchBusy = false
            backend.libraryBusy = false
            backend.playlistBusy = false
            backend.mixBusy = false
            backend._radioArmed = false
            backend.refillBusy = false
            backend.waitingForRadio = false
            backend.catalogFailed({request: backend._catalogRequest})
            backend.contentFailed({request: backend._contentRequest})
            backend.preparing = false
            // A Python call can fail while the bridge and other operations still
            // work. Reserve the restart instruction for failed initialization.
            backend.errorMessage = backend.ready
                ? qsTr("An application operation failed. Try the action again.")
                : qsTr("Application connection failed. Restart FelisMusic.")
            if (backend.ready) {
                bridgeNotice.message = backend.errorMessage
                bridgeNotice.restart()
            }
        }
        Component.onCompleted: {
            outputControl.registerHandlers()
            setHandler("login_ready", function(result) {
                if (result.request !== backend._loginRequest)
                    return
                outputControl.reset()
                backend.loginBusy = false
                backend.accountBusy = false
                backend.accountName = result.account_name
                backend.errorMessage = ""
                backend.loginSucceeded()
            })
            setHandler("login_error", function(result) {
                if (result.request !== backend._loginRequest)
                    return
                backend.loginBusy = false
                backend.loginFailed()
            })
            setHandler("account_ready", function(result) {
                backend.accountBusy = false
                backend.accountName = result.account_name
            })
            setHandler("account_error", function(result) {
                backend.accountBusy = false
                if (result.code === "NO_SAVED_SESSION") {
                    backend.accountName = ""
                } else if (result.code === "NO_USABLE_BROWSER_SESSION") {
                    backend.errorMessage = qsTr("Sign in to YouTube Music using the menu.")
                } else {
                    backend.errorMessage = qsTr("Could not verify the account. Saved sign-in was kept.")
                }
            })
            setHandler("signed_out", function(result) {
                backend.accountBusy = false
                backend.accountName = ""
                backend.currentSong = ({})
                // Exit Gecko before deleting its profile on the next launch.
                Qt.quit()
            })
            setHandler("library_ready", function(result) { backend.applyLibraryPage(result) })
            setHandler("playlist_create_ready", function(result) { backend.finishPlaylistCreation(result) })
            setHandler("playlist_create_error", function(result) { backend.finishPlaylistCreation(result) })
            setHandler("playlist_save_result", function(result) { backend.finishPlaylistSave(result) })
            setHandler("playlist_edit_result", function(result) { backend.finishPlaylistEdit(result) })
            setHandler("playlist_remove_result", function(result) { backend.finishPlaylistRemoval(result) })
            setHandler("playlist_move_result", function(result) { backend.finishPlaylistMove(result) })
            setHandler("playlist_delete_result", function(result) { backend.finishPlaylistDelete(result) })
            setHandler("catalog_ready", function(result) {
                backend.appendSource("catalog", result)
                backend.catalogReady(result)
            })
            setHandler("catalog_error", function(result) {
                backend.sourceFailed("catalog", result)
                backend.catalogFailed(result)
            })
            setHandler("upload_mix_ready", function(result) { backend.applyUploadMix(result) })
            setHandler("upload_mix_error", function(result) { backend.uploadMixFailed(result) })
            setHandler("content_ready", function(result) {
                backend.appendSource("content", result)
                backend.contentReady(result)
            })
            setHandler("content_error", function(result) {
                backend.sourceFailed("content", result)
                backend.contentFailed(result)
            })
            setHandler("library_error", function(result) {
                if (result.request === backend._libraryRequest) {
                    backend.libraryBusy = false
                    backend.libraryError = libraryResults.count > 0
                        ? qsTr("Only part of the list was loaded. Return to the list and Refresh to try again.")
                        : qsTr("Could not load playlists. Check the connection and sign-in.")
                }
            })
            setHandler("playlist_ready", function(result) {
                backend.appendSource("playlist", result)
                if (result.request !== backend._playlistRequest || backend.isPlaylistDeleted(backend._playlistLibraryId))
                    return
                if (!backend._playlistLibraryChecked) {
                    backend._playlistLibraryChecked = true
                    backend.playlistLibraryControls = result.playlistLibrary || null
                    backend.playlistEditor = result.playlistEditor || null
                }
                backend.playlistHeader = result.header || backend.playlistHeader
                backend.appendPlaylistRows(result.songs)
                if (result.playlistOrder && backend.applyPlaylistOrder(result.playlistOrder)
                        && backend.queueSourceId.replace(/^VL/, "") === backend._playlistLibraryId)
                    backend.queueSourceId = ""
                if (result.title.length)
                    backend.playlistTitle = result.title
                backend.playlistError = ""
                backend.playlistDynamic = result.dynamic === true
                backend.playlistHasMore = result.more === true
                backend.playlistBusy = result.more === true && !backend.playlistDynamic
                backend.playlistLoaded = true
            })
            setHandler("playlist_error", function(result) {
                backend.sourceFailed("playlist", result)
                if (result.request === backend._playlistRequest) {
                    backend.playlistBusy = false
                    backend.playlistHasMore = result.retryable === true
                    backend.playlistError = result.retryable === true
                        ? qsTr("Could not load more songs. Retry from the queue, or use Refresh here.")
                        : playlistResults.count > 0 ? qsTr("Only part of the list was loaded. Return to the list and Refresh to try again.")
                        : qsTr("Could not load this playlist. Check the connection and sign-in.")
                }
            })
            setHandler("search_ready", function(result) { backend.finishSearch(result) })
            setHandler("song_library_ready", function(result) { backend.finishSongLibrary(result, false) })
            setHandler("song_library_error", function(result) { backend.finishSongLibrary(result, true) })
            setHandler("album_library_ready", function(result) { backend.finishAlbumLibrary(result, false) })
            setHandler("album_library_error", function(result) { backend.finishAlbumLibrary(result, true) })
            setHandler("playlist_library_ready", function(result) { backend.finishPlaylistLibrary(result, false) })
            setHandler("playlist_library_error", function(result) { backend.finishPlaylistLibrary(result, true) })
            setHandler("artist_subscription_ready", function(result) { backend.finishArtistSubscription(result, false) })
            setHandler("artist_subscription_error", function(result) { backend.finishArtistSubscription(result, true) })
            setHandler("song_rating_ready", function(result) { backend.finishRatingLookup(result, false) })
            setHandler("song_rating_error", function(result) { backend.finishRatingLookup(result, true) })
            setHandler("rating_ready", function(result) { backend.finishRating(result, false) })
            setHandler("rating_error", function(result) { backend.finishRating(result, true) })
            setHandler("mix_ready", function(result) { backend.applyMix(result) })
            setHandler("refill_ready", function(result) { backend.applyRefill(result) })
            setHandler("refill_error", function(result) { backend.refillFailed(result.request) })
            setHandler("mix_error", function(result) {
                if (result.request !== backend._mixRequest || !backend.mixBusy)
                    return
                backend.mixBusy = false
                backend.errorMessage = qsTr("Could not create the mix. Your queue was kept.")
            })
            setHandler("search_error", function(result) {
                if (result.request === backend._searchRequest) {
                    backend.searchBusy = false
                    backend.errorMessage = qsTr("Search failed. Check the connection and sign-in.")
                }
            })
            setHandler("audio_ready", function(result) {
                if (result.request !== backend._playRequest) {
                    py.call("felismusic.controller.release", [result.uri])
                    return
                }
                backend._uri = result.uri
                backend._autoAdvance = true
                backend._radioArmed = backend.radioActive
                audio.source = result.uri
                if (result.request !== backend._playRequest)
                    return
                backend.preparing = false
                audio.play()
                backend.syncPrefetch()
            })
            setHandler("audio_error", function(result) {
                if (result.request === backend._playRequest) {
                    backend._autoAdvance = false
                    backend._radioArmed = false
                    backend.cancelRefill()
                    backend.preparing = false
                    backend.errorMessage = qsTr("Could not prepare this track. Check the connection and sign-in.")
                }
            })
            setHandler("ytdlp_update", function(result) {
                backend.pendingYtdlpVersion = result.phase === "restart" ? result.version : ""
                backend.ytdlpUpdatePhase = result.phase
            })
            addImportPath(pythonImportPath)
            importModule("felismusic.controller", function() {
                py.call("felismusic.controller.initialize", [], function(result) {
                    backend.ready = result.ready
                    if (backend.ready) {
                        backend.ytdlpVersion = result.ytdlp_version
                        py.call("felismusic.controller.check_account", [])
                    } else {
                        backend.accountBusy = false
                        backend.errorMessage = qsTr("Playback components are not installed.")
                    }
                })
            })
        }
    }
    Component.onDestruction: {
        if (ready) {
            audio.stop()
            audio.source = ""
            py.call_sync("felismusic.controller.shutdown", [])
        }
    }
}
