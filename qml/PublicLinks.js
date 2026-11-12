.pragma library

// Desktop public_links.py contract: canonical known entities, no API lookups.
function valid(url) {
    return typeof url === "string" && url.length <= 512
        && /^https:\/\/music\.youtube\.com\/(watch\?v=[A-Za-z0-9_-]+|playlist\?list=(PL|OLAK5uy)[A-Za-z0-9_-]+|browse\/MPRE[A-Za-z0-9_-]+|channel\/UC[A-Za-z0-9_-]+)(?![\s\S])/.test(url)
}

function link(item) {
    if (!item || item.dynamicMix || item.entityId)
        return ""
    var kind = item.kind
    var privatePrefix = "FEmusic_library_privately_owned_"
    var albumId = item.albumId || (typeof item.album === "object" && item.album ? item.album.id : "") || ""
    if (String(albumId).indexOf(privatePrefix) === 0)
        return ""
    var path = ""
    if (kind === "song" || kind === "video")
        path = "watch?v=" + (item.videoId || "")
    else if (["album", "single", "ep"].indexOf(kind) >= 0)
        path = "browse/" + (item.browseId || "")
    else if (kind === "artist")
        path = "channel/" + String(item.browseId || "").replace(/^MPLA/, "")
    else if (kind === "playlist")
        path = "playlist?list=" + String(item.playlistId || "").replace(/^VL/, "")
    else
        return ""
    var url = "https://music.youtube.com/" + path
    return valid(url) ? url : ""
}
