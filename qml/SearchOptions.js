.pragma library

function types(scope) {
    if (scope === "uploads") return ["all"]
    if (scope === "library") return ["all", "songs", "albums", "artists"]
    return ["all", "songs", "videos", "albums", "artists", "playlists", "profiles", "podcasts", "episodes"]
}

function typeTitle(type) {
    var titles = {
        all: qsTranslate("SearchOptions", "All"), songs: qsTranslate("SearchOptions", "Songs"),
        videos: qsTranslate("SearchOptions", "Videos"), albums: qsTranslate("SearchOptions", "Albums"),
        artists: qsTranslate("SearchOptions", "Artists"), playlists: qsTranslate("SearchOptions", "Playlists"),
        profiles: qsTranslate("SearchOptions", "Profiles"), podcasts: qsTranslate("SearchOptions", "Podcasts"),
        episodes: qsTranslate("SearchOptions", "Episodes"), song: qsTranslate("SearchOptions", "Song"),
        video: qsTranslate("SearchOptions", "Video"), album: qsTranslate("SearchOptions", "Album"),
        artist: qsTranslate("SearchOptions", "Artist"), playlist: qsTranslate("SearchOptions", "Playlist"),
        profile: qsTranslate("SearchOptions", "Profile"), podcast: qsTranslate("SearchOptions", "Podcast"),
        episode: qsTranslate("SearchOptions", "Episode"), upload_song: qsTranslate("SearchOptions", "Uploaded song"),
        upload_album: qsTranslate("SearchOptions", "Uploaded album"), upload_artist: qsTranslate("SearchOptions", "Uploaded artist")
    }
    return titles[type] || type
}

function scopeTitle(scope) {
    if (scope === "library") return qsTranslate("SearchOptions", "Library")
    if (scope === "uploads") return qsTranslate("SearchOptions", "Uploads")
    return qsTranslate("SearchOptions", "YT Music catalog")
}

function filterOptions(scope) {
    return types(scope).map(function(type) { return {key: type, title: typeTitle(type)} })
}
