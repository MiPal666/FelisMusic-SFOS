.pragma library

// Plain snapshots: browsing/refreshing a playlist cannot mutate playback order.
function snapshot(songs) {
    var copy = []
    for (var i = 0; i < songs.length; ++i) {
        var song = songs[i]
        var videoId = String(song.videoId || "")
        copy.push({
            videoId: videoId,
            kind: String(song.kind || "song"),
            originJson: String(song.originJson || ""),
            title: String(song.title || ""),
            subtitle: String(song.subtitle || ""),
            thumbnail: String(song.thumbnail || ""),
            duration: String(song.duration || ""),
            album: String(song.album || ""),
            albumId: String(song.albumId || ""),
            artistLinksJson: String(song.artistLinksJson || "[]"),
            likeStatus: String(song.likeStatus || "UNKNOWN"),
            playable: song.playable !== false && /^[A-Za-z0-9_-]{11}$/.test(videoId)
        })
    }
    return copy
}

// Context is small immutable navigation data, never an entire N-song snapshot
// copied onto each of N occurrences. Generated recommendations have no exact row.
function withOrigin(songs, context, offset) {
    var copy = snapshot(songs)
    context = context || {destination: "manual", generated: true}
    offset = offset || 0
    for (var i = 0; i < copy.length; ++i) {
        if (!copy[i].originJson)
            copy[i].originJson = JSON.stringify({context: context, index: context.generated ? -1 : offset + i,
                videoId: String(songs[i].playlistVideoId || songs[i].videoId || ""),
                setVideoId: String(songs[i].setVideoId || "")})
    }
    return copy
}

function playableAt(songs, index) {
    return index >= 0 && index < songs.length && index === Math.floor(index) && songs[index].playable
}

function adjacent(songs, index, direction) {
    if (!playableAt(songs, index) || (direction !== 1 && direction !== -1))
        return -1
    for (var i = index + direction; i >= 0 && i < songs.length; i += direction) {
        if (songs[i].playable)
            return i
    }
    return -1
}

// A stopped, failed or replaced source must never advance the queue.
function afterEnd(songs, index, armed, source, activeSource, order, repeatMode) {
    if (!armed || !source || source !== activeSource)
        return -1
    if (repeatMode === 2)
        return playableAt(songs, index) ? index : -1
    if (order)
        return step(order, index, 1, repeatMode === 1)
    return adjacent(songs, index, 1)
}

function makeOrder(songs, current, shuffle, random) {
    if (!playableAt(songs, current))
        return []
    var order = []
    for (var i = 0; i < songs.length; ++i) {
        if (songs[i].playable && (!shuffle || i !== current))
            order.push(i)
    }
    if (shuffle) {
        random = random || Math.random
        for (var j = order.length - 1; j > 0; --j) {
            var k = Math.floor(random() * (j + 1))
            var temporary = order[j]
            order[j] = order[k]
            order[k] = temporary
        }
        order.unshift(current)
    }
    return order
}

function step(order, current, direction, wrap) {
    var position = order.indexOf(current)
    if (position < 0 || (direction !== 1 && direction !== -1))
        return -1
    var next = position + direction
    if (wrap)
        next = (next + order.length) % order.length
    return next >= 0 && next < order.length ? order[next] : -1
}

function displayOrder(songs, order, shuffle) {
    if (shuffle) {
        var result = order.slice()
        // Unavailable rows remain visible after the playable shuffle sequence.
        for (var i = 0; i < songs.length; ++i) {
            if (!songs[i].playable)
                result.push(i)
        }
        return result
    }
    var original = []
    for (var j = 0; j < songs.length; ++j)
        original.push(j)
    return original
}

// Editing a queue must not restart playback or redraw the shuffle permutation.
function insertSong(songs, order, current, song, next, shuffle) {
    return insertSongs(songs, order, current, [song], next, shuffle)
}

function insertSongs(songs, order, current, additions, next, shuffle) {
    var added = snapshot(additions).filter(function(song) { return song.playable })
    if (!added.length)
        return null
    var copy = snapshot(songs)
    if (!copy.length || (current < 0 && !order.length)) {
        var firstAdded = copy.length
        copy = copy.concat(added)
        return {songs: copy, order: makeOrder(copy, firstAdded, false), current: firstAdded}
    }
    if (!playableAt(copy, current) || order.indexOf(current) < 0)
        return null
    var addedIndex = next ? current + 1 : copy.length
    copy = copy.slice(0, addedIndex).concat(added, copy.slice(addedIndex))
    var updatedOrder
    if (shuffle) {
        updatedOrder = order.map(function(index) {
            return index >= addedIndex ? index + added.length : index
        })
        var position = next ? updatedOrder.indexOf(current) + 1 : updatedOrder.length
        var block = added.map(function(song, offset) { return addedIndex + offset })
        updatedOrder = updatedOrder.slice(0, position).concat(block, updatedOrder.slice(position))
    } else {
        updatedOrder = makeOrder(copy, current, false)
    }
    return {songs: copy, order: updatedOrder, current: current}
}

function appendRadio(songs, order, recommendations) {
    var copy = snapshot(songs)
    var updatedOrder = order.slice()
    var seen = {}
    for (var i = 0; i < copy.length; ++i)
        seen["$" + copy[i].videoId] = true
    var candidates = snapshot(recommendations)
    var added = 0
    for (var j = 0; j < candidates.length; ++j) {
        var song = candidates[j]
        if (!song.playable || seen["$" + song.videoId])
            continue
        seen["$" + song.videoId] = true
        updatedOrder.push(copy.length)
        copy.push(song)
        added += 1
    }
    return {songs: copy, order: updatedOrder, added: added}
}
