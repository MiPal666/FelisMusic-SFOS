.pragma library

// Only plain numbers leave these helpers; never retain ListModel.get() objects.
function canonical(kind) {
    kind = String(kind || "").replace(/^upload_/, "")
    var aliases = {song:"songs", album:"albums", artist:"artists", playlist:"playlists",
        mix:"mixes", profile:"profiles", podcast:"podcasts", episode:"episodes", video:"videos",
        liked:"songs", history:"songs", library:"songs"}
    return aliases[kind] || kind
}
function one(kind, count, partial) {
    count = Math.max(0, Math.floor(Number(count) || 0))
    switch (canonical(kind)) {
    case "songs": return (partial ? qsTranslate("ListCounts", "Loaded songs: %1") : qsTranslate("ListCounts", "Songs: %1")).arg(count)
    case "albums": return (partial ? qsTranslate("ListCounts", "Loaded albums: %1") : qsTranslate("ListCounts", "Albums: %1")).arg(count)
    case "singles": return (partial ? qsTranslate("ListCounts", "Loaded singles: %1") : qsTranslate("ListCounts", "Singles: %1")).arg(count)
    case "artists": return (partial ? qsTranslate("ListCounts", "Loaded artists: %1") : qsTranslate("ListCounts", "Artists: %1")).arg(count)
    case "playlists": return (partial ? qsTranslate("ListCounts", "Loaded playlists: %1") : qsTranslate("ListCounts", "Playlists: %1")).arg(count)
    case "mixes": return (partial ? qsTranslate("ListCounts", "Loaded mixes: %1") : qsTranslate("ListCounts", "Mixes: %1")).arg(count)
    case "profiles": return (partial ? qsTranslate("ListCounts", "Loaded profiles: %1") : qsTranslate("ListCounts", "Profiles: %1")).arg(count)
    case "podcasts": return (partial ? qsTranslate("ListCounts", "Loaded podcasts: %1") : qsTranslate("ListCounts", "Podcasts: %1")).arg(count)
    case "episodes": return (partial ? qsTranslate("ListCounts", "Loaded episodes: %1") : qsTranslate("ListCounts", "Episodes: %1")).arg(count)
    case "videos": return (partial ? qsTranslate("ListCounts", "Loaded videos: %1") : qsTranslate("ListCounts", "Videos: %1")).arg(count)
    case "outputs": return (partial ? qsTranslate("ListCounts", "Found audio outputs: %1") : qsTranslate("ListCounts", "Audio outputs: %1")).arg(count)
    case "other": return (partial ? qsTranslate("ListCounts", "Loaded other results: %1") : qsTranslate("ListCounts", "Other results: %1")).arg(count)
    default: return (partial ? qsTranslate("ListCounts", "Loaded results: %1") : qsTranslate("ListCounts", "Results: %1")).arg(count)
    }
}
function add(counts, item) {
    var kind = canonical(item.kind || "song")
    if (["songs","albums","singles","artists","playlists","mixes","profiles","podcasts","episodes","videos"].indexOf(kind) < 0) kind = "other"
    counts[kind] = (counts[kind] || 0) + 1
}
function fromModel(model) {
    var counts = {}
    if (model) for (var i = 0; i < model.count; ++i) add(counts, model.get(i))
    return counts
}
function describe(counts, partial, emptyKind) {
    var parts = []
    var order = ["songs","videos","albums","singles","artists","playlists","mixes","profiles","podcasts","episodes","other"]
    order.forEach(function(kind) { if (counts[kind]) parts.push(one(kind, counts[kind], partial)) })
    return parts.length ? parts.join(" · ") : one(emptyKind, 0, partial)
}
