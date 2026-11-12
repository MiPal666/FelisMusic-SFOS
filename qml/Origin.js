.pragma library

function route(context) {
    if (!context || typeof context !== "object") return null
    var c = context, p = {}, page = ""
    if (c.destination === "playlist" && /^[A-Za-z0-9_-]{1,200}$/.test(c.playlistId || "")) {
        page = "PlaylistPage.qml"; p = {playlistId: c.playlistId, title: c.title || ""}
    } else if (c.destination === "content"
            && ["album", "artist", "upload_album", "upload_artist", "podcast", "profile"].indexOf(c.kind) >= 0
            && /^[A-Za-z0-9_-]{1,200}$/.test(c.browseId || "")) {
        var validId = c.kind === "album" ? /^MPRE[A-Za-z0-9_-]+$/.test(c.browseId)
            : c.kind === "artist" || c.kind === "profile" ? /^(MPLA)?UC[A-Za-z0-9_-]+$/.test(c.browseId)
            : c.kind === "upload_album" ? /^FEmusic_library_privately_owned_release_detail[A-Za-z0-9_-]+$/.test(c.browseId)
            : c.kind === "upload_artist" ? /^FEmusic_library_privately_owned_artist[A-Za-z0-9_-]+$/.test(c.browseId) : true
        if (!validId || ["default", "a_to_z", "z_to_a", "newest", "oldest"].indexOf(c.order || "default") < 0) return null
        var sections = c.kind === "profile" ? ["videos", "playlists", "auto"] : ["library", "songs", "albums", "singles"]
        if (c.section && sections.indexOf(c.section) < 0) return null
        page = "ContentPage.qml"; p = {kind: c.kind, browseId: c.browseId, title: c.title || ""}
        p.section = c.section || (c.kind === "profile" ? "auto" : "songs")
        p.sectionOrders = {}; p.sectionOrders[p.section === "library" ? "songs" : p.section] = c.order || "default"
    } else if (["songs", "liked", "history", "uploads"].indexOf(c.destination) >= 0) {
        var category = c.destination === "uploads" ? c.category : c.destination
        if (["songs", "liked", "history", "upload_songs"].indexOf(category) < 0) return null
        if (["", "default", "recently_added", "a_to_z", "z_to_a"].indexOf(c.order || "") < 0) return null
        page = "CatalogPage.qml"; p = {category: category, sortOrder: c.order || (category === "liked" ? "" : "recently_added")}
    } else if (c.destination === "search" && typeof c.query === "string" && c.query.trim().length
            && ["catalog", "library", "uploads"].indexOf(c.scope) >= 0
            && ["all", "songs", "videos", "albums", "artists", "playlists", "profiles", "podcasts", "episodes"].indexOf(c.filter) >= 0) {
        page = "SearchPage.qml"; p = {queryText: c.query, searchFilter: c.filter, searchScope: c.scope}
    } else return null
    return {page: page, properties: p}
}

function key(context) {
    var r = route(context)
    if (!r) return ""
    var p = r.properties
    if (r.page === "PlaylistPage.qml") return "playlist:" + p.playlistId.replace(/^VL/, "")
    if (r.page === "ContentPage.qml") return JSON.stringify([p.kind, p.browseId, p.section, p.sectionOrders[p.section === "library" ? "songs" : p.section]])
    if (r.page === "CatalogPage.qml") return JSON.stringify([p.category, p.sortOrder])
    return JSON.stringify([p.queryText, p.searchScope, p.searchFilter])
}

function target(song) {
    if (!song || !song.originJson) return null
    try {
        var origin = JSON.parse(song.originJson)
        if (!route(origin.context)) return null
        return {context: origin.context, index: origin.index,
            videoId: origin.videoId || song.videoId || "", setVideoId: origin.setVideoId || "",
            title: song.title || "", subtitle: song.subtitle || "", duration: song.duration || ""}
    } catch (error) { return null }
}

function find(items, target, more) {
    var matches = []
    for (var i = 0; i < items.length; ++i) {
        var row = items[i], id = row.playlistVideoId || row.videoId || ""
        if (target.setVideoId) {
            if (row.setVideoId === target.setVideoId && id === target.videoId) matches.push(i)
        } else if (id && id === target.videoId) matches.push(i)
    }
    if (matches.length === 1) return {status: "found", index: matches[0]}
    if (matches.length > 1 && !target.setVideoId) {
        var exact = matches.filter(function(index) {
            var row = items[index]
            return row.title === target.title && (row.subtitle || "") === target.subtitle
                && (row.duration || "") === target.duration
        })
        if (exact.length === 1) return {status: "found", index: exact[0]}
    }
    return {status: matches.length > 1 ? "ambiguous" : more ? "pending" : "missing", index: -1}
}
