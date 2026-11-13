.pragma library

// Full translated phrases preserve grammatical cases (e.g. album / alba).
function text(kind, action) {
    if (kind === "upload_album") kind = "album"
    if (kind === "upload_artist") kind = "artist"
    if (kind === "profile") kind = "videos"
    switch (kind) {
    case "playlist":
        switch (action) {
        case "shuffle": return qsTranslate("CollectionLabels", "Shuffle playlist")
        case "mix": return qsTranslate("CollectionLabels", "Start playlist mix")
        case "next": return qsTranslate("CollectionLabels", "Play playlist next")
        case "end": return qsTranslate("CollectionLabels", "Add playlist to end of queue")
        case "save": return qsTranslate("CollectionLabels", "Save playlist to playlist…")
        }
        break
    case "album":
        switch (action) {
        case "shuffle": return qsTranslate("CollectionLabels", "Shuffle album")
        case "mix": return qsTranslate("CollectionLabels", "Start album mix")
        case "next": return qsTranslate("CollectionLabels", "Play album next")
        case "end": return qsTranslate("CollectionLabels", "Add album to end of queue")
        case "save": return qsTranslate("CollectionLabels", "Save album to playlist…")
        }
        break
    case "mix":
        switch (action) {
        case "shuffle": return qsTranslate("CollectionLabels", "Shuffle mix")
        case "mix": return qsTranslate("CollectionLabels", "Start mix")
        case "next": return qsTranslate("CollectionLabels", "Play mix next")
        case "end": return qsTranslate("CollectionLabels", "Add mix to end of queue")
        case "save": return qsTranslate("CollectionLabels", "Save mix to playlist…")
        }
        break
    case "artist":
        switch (action) {
        case "shuffle": return qsTranslate("CollectionLabels", "Shuffle artist songs")
        case "mix": return qsTranslate("CollectionLabels", "Start artist mix")
        case "next": return qsTranslate("CollectionLabels", "Play artist songs next")
        case "end": return qsTranslate("CollectionLabels", "Add artist songs to end of queue")
        case "save": return qsTranslate("CollectionLabels", "Save artist songs to playlist…")
        }
        break
    case "podcast":
        switch (action) {
        case "shuffle": return qsTranslate("CollectionLabels", "Shuffle podcast episodes")
        case "mix": return qsTranslate("CollectionLabels", "Start podcast mix")
        case "next": return qsTranslate("CollectionLabels", "Play podcast next")
        case "end": return qsTranslate("CollectionLabels", "Add podcast to end of queue")
        case "save": return qsTranslate("CollectionLabels", "Save podcast to playlist…")
        }
        break
    case "videos":
        switch (action) {
        case "shuffle": return qsTranslate("CollectionLabels", "Shuffle videos")
        case "mix": return qsTranslate("CollectionLabels", "Start video mix")
        case "next": return qsTranslate("CollectionLabels", "Play videos next")
        case "end": return qsTranslate("CollectionLabels", "Add videos to end of queue")
        case "save": return qsTranslate("CollectionLabels", "Save videos to playlist…")
        }
        break
    default:
        switch (action) {
        case "shuffle": return qsTranslate("CollectionLabels", "Shuffle songs")
        case "mix": return qsTranslate("CollectionLabels", "Start mix")
        case "next": return qsTranslate("CollectionLabels", "Play songs next")
        case "end": return qsTranslate("CollectionLabels", "Add songs to end of queue")
        case "save": return qsTranslate("CollectionLabels", "Save songs to playlist…")
        }
        break
    }
    return ""
}
