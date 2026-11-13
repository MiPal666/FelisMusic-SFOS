.pragma library

function tr(value) { return qsTranslate("CollectionSummary", value) }
function metadata(item) {
    var header = {}
    try { header = JSON.parse(item.summaryJson || "{}") } catch (error) {}
    if (!header || typeof header !== "object" || Array.isArray(header)) header = {}
    header.creator = header.creator || item.subtitle || ""
    header.year = /^\d{4}$/.test(String(header.year || item.year || "")) ? String(header.year || item.year) : ""
    return header
}
function seconds(value) {
    if (typeof value !== "string" || !/^\d+(?::[0-5]\d){1,2}$/.test(value)) return null
    var parts = value.split(":")
    var result = 0
    for (var i = 0; i < parts.length; ++i) result = result * 60 + Number(parts[i])
    return isFinite(result) && result > 0 ? result : null
}
function duration(value) {
    var hours = Math.floor(value / 3600), minutes = Math.floor(value / 60) % 60, rest = value % 60
    function pad(n) { return n < 10 ? "0" + n : String(n) }
    return (hours ? hours + ":" : "") + pad(hours ? minutes : Math.floor(value / 60)) + ":" + pad(rest)
}
function text(header, items, complete, songs, dynamic, namedCount) {
    header = header || {}
    var parts = [header.creator || "", header.year || ""].filter(function(s) { return s.length > 0 })
    var total = songs && typeof header.total === "number" && header.total >= 0 ? header.total : null
    var available = items ? items.filter(function(row) { return row.playable !== false }) : []
    if (items) {
        if (namedCount && (!songs || !complete || dynamic)) {
            parts.push(namedCount)
        } else if (!complete || dynamic) {
            parts.push(total !== null && total >= items.length && !dynamic
                ? tr("Loaded: %1 of %2").arg(items.length).arg(total) : tr("Loaded: %1").arg(items.length))
        } else if (songs && (available.length < items.length || (total !== null && total > items.length))) {
            parts.push(tr("Available songs: %1 of %2").arg(available.length).arg(Math.max(total || 0, items.length)))
        } else {
            parts.push((songs ? tr("Songs: %1") : tr("Items: %1")).arg(items.length))
        }
    } else if (total !== null && !dynamic) parts.push(tr("Total songs: %1").arg(total))
    var length = dynamic || !songs ? "" : header.duration || ""
    var partialLength = false
    if (complete && songs && available.length && !dynamic) {
        var lengths = available.map(function(row) { return seconds(row.duration) })
        if (lengths.every(function(n) { return n !== null })) {
            length = duration(lengths.reduce(function(sum, n) { return sum + n }, 0))
            partialLength = available.length < items.length || (total !== null && total > items.length)
        }
    }
    if (length) parts.push((partialLength ? tr("Available duration: %1") : tr("Duration: %1")).arg(length))
    return parts.join(" · ")
}
