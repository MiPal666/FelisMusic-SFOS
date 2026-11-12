.pragma library

function entries() {
    return [
        {destination: "queue", title: qsTranslate("NavigationTargets", "Queue")},
        {destination: "liked", title: qsTranslate("NavigationTargets", "Liked Music")},
        {destination: "playlists", title: qsTranslate("NavigationTargets", "Playlists")},
        {destination: "songs", title: qsTranslate("NavigationTargets", "Songs")},
        {destination: "albums", title: qsTranslate("NavigationTargets", "Albums")},
        {destination: "artists", title: qsTranslate("NavigationTargets", "Artists")},
        {destination: "mixes", title: qsTranslate("NavigationTargets", "Mixes for you")},
        {destination: "profiles", title: qsTranslate("NavigationTargets", "Profiles")},
        {destination: "podcasts", title: qsTranslate("NavigationTargets", "Podcasts")},
        {destination: "uploads", title: qsTranslate("NavigationTargets", "Uploads")},
        {destination: "history", title: qsTranslate("NavigationTargets", "History")},
        {destination: "search", title: qsTranslate("NavigationTargets", "Search")}
    ]
}

function available(destination, backend) {
    if (["profiles", "podcasts"].indexOf(destination) >= 0)
        return false
    if (["library", "navigation", "account", "about", "queue"].indexOf(destination) >= 0)
        return true
    if (!backend.ready || backend.accountBusy)
        return false
    if (destination === "search")
        return true
    return ["liked", "playlists", "songs", "albums", "artists", "mixes", "history", "uploads"].indexOf(destination) >= 0
        && backend.accountName.length > 0
}
