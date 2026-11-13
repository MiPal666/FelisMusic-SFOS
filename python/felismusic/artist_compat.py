"""Local ytmusicapi 1.12.3 compatibility for untitled artist carousels."""
from copy import copy

from . import artist_diagnostics


def get_artist(api, browse_id):
    # Do not patch the library class or the shared authenticated API/parser:
    # independent reads may be running in other controller threads.
    client = copy(api)
    parser = copy(api.parser)
    parse = parser.parse_channel_contents

    def parse_sections(results):
        filtered = []
        skipped = 0
        for row in results:
            shelf = row.get('musicCarouselShelfRenderer')
            if isinstance(shelf, dict) and 'header' not in shelf:
                # The upstream category parser requires a title to distinguish
                # albums/singles/etc. An untitled carousel is not that section;
                # retain all titled sections and let other parsing errors surface.
                skipped += 1
            else:
                filtered.append(row)
        if skipped:
            artist_diagnostics.record('artist.untitled_carousels', artist_id=browse_id, count=skipped)
        return parse(filtered)

    parser.parse_channel_contents = parse_sections
    client.parser = parser
    return client.get_artist(browse_id)
