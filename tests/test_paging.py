"""Page adapter checks using installed ytmusicapi continuation/song parsers."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import Mock, patch
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "vendor/runtime.zip") + "/python")
from ytmusicapi import YTMusic
from felismusic.paging import PlaylistPages, LibrarySongPages, LibraryCollectionPages
import test_browsing
from ytmusicapi.parsers.playlists import parse_playlist_items


def token(value):
    return {'continuationItemRenderer': {'continuationEndpoint': {'continuationCommand': {'token': value}}}}


def song(vid):
    return {'musicResponsiveListItemRenderer': {
        'flexColumns': [{'musicResponsiveListItemFlexColumnRenderer': {'text': {'runs': [
            {'text': vid, 'navigationEndpoint': {'watchEndpoint': {'videoId': vid}}}]}}}],
        'overlay': {'musicItemThumbnailOverlayRenderer': {'content': {'musicPlayButtonRenderer': {
            'playNavigationEndpoint': {'watchEndpoint': {'videoId': vid}}}}}}}}


def initial(contents):
    return {'contents': {'twoColumnBrowseResultsRenderer': {'secondaryContents': {
        'sectionListRenderer': {'contents': [{'musicPlaylistShelfRenderer': {'contents': contents}}]}}}}}


def continuation(contents):
    return {'onResponseReceivedActions': [{'appendContinuationItemsAction': {'continuationItems': contents}}]}


def empty_owned_playlist():
    """Empty YTM shelves omit contents entirely (observed on a real playlist)."""
    response = initial([])
    renderer = response['contents']['twoColumnBrowseResultsRenderer']
    renderer['secondaryContents']['sectionListRenderer']['contents'] = [
        {'musicPlaylistShelfRenderer': {'playlistId': 'PLempty', 'emptyState': {}}}]
    renderer['tabs'] = [{'tabRenderer': {'content': {'sectionListRenderer': {'contents': [{
        'musicEditablePlaylistDetailHeaderRenderer': {
            'playlistId': 'PLempty',
            'editHeader': {'musicPlaylistEditHeaderRenderer': {'privacy': 'PRIVATE'}},
            'header': {'musicResponsiveHeaderRenderer': {
                'title': {'runs': [{'text': 'Empty'}]}, 'subtitle': {'runs': []},
                'secondSubtitle': {'runs': [{'text': '0 songs'}]}}}}}]}}}}]
    return response


class Client:
    def __init__(self, responses):
        self._send_request = Mock(side_effect=deepcopy(responses))
        self._check_auth = Mock()
        self.session = object()
        self.calls = []

    def get_playlist(self, pid, limit):
        self.calls.append((pid, limit, self.session))
        response = self._send_request('browse', {'browseId': 'VL' + pid}, '')
        contents = response['contents']['twoColumnBrowseResultsRenderer']['secondaryContents']['sectionListRenderer']['contents'][0]['musicPlaylistShelfRenderer']['contents']
        return {'tracks': parse_playlist_items(contents)}


class PlaylistPagesTests(TestCase):
    def test_foreign_playlist_bookmark_comes_from_first_page_with_exact_target(self):
        response = initial([song('A'), token('next')])
        target = 'PLforeign'
        toggle = {'isToggled': True}
        for key, status in [('defaultServiceEndpoint', 'LIKE'), ('toggledServiceEndpoint', 'INDIFFERENT')]:
            toggle[key] = {'likeEndpoint': {'status': status, 'target': {'playlistId': target}}}
        header = {'title': {'runs': [{'text': 'Foreign'}]}, 'subtitle': {'runs': []},
                  'buttons': [{'toggleButtonRenderer': toggle}, {'musicPlayButtonRenderer': {
                      'playNavigationEndpoint': {'watchEndpoint': {'playlistId': target}}}}]}
        response['contents']['twoColumnBrowseResultsRenderer']['tabs'] = [{'tabRenderer': {'content': {
            'sectionListRenderer': {'contents': [{'musicResponsiveHeaderRenderer': header}]}}}}]
        api = YTMusic.__new__(YTMusic)
        api._send_request = Mock(side_effect=[response, continuation([song('B')])])
        pages = PlaylistPages(api, 'VL' + target)
        self.assertTrue(pages.next_page()[1])
        self.assertEqual(pages.metadata['id'], target)
        self.assertEqual(pages.metadata['playlistLibrary'], {'playlistId': target, 'inLibrary': True})
        api._send_request.assert_called_once()
        self.assertFalse(pages.next_page()[1])
        self.assertTrue(pages.metadata['playlistLibrary']['inLibrary'])

    def test_playlist_bookmark_excludes_owned_special_and_mismatched_playlists(self):
        from felismusic.browsing import playlist_library_controls

        with patch('felismusic.browsing.album_library_controls') as parse:
            for target in ('LM', 'SE', 'HL', 'RDmix', 'OLAKalbum', 'MLprivate', 'VL'):
                self.assertIsNone(playlist_library_controls({}, target, {'owned': False}))
            for owned in (True, None):
                self.assertIsNone(playlist_library_controls({}, 'PLforeign', {'owned': owned}))
            self.assertIsNone(playlist_library_controls({}, 'PLforeign', {'owned': False, 'id': 'PLother'}))
            parse.assert_not_called()

    def test_installed_parser_empty_owned_shelf_without_contents(self):
        api = YTMusic.__new__(YTMusic)
        api._send_request = Mock(return_value=empty_owned_playlist())
        pages = PlaylistPages(api, 'PLempty')
        self.assertEqual(pages.next_page(), ([], False))
        self.assertEqual(pages.metadata['title'], 'Empty')
        self.assertTrue(pages.metadata['owned'])
        self.assertEqual(pages.metadata['privacy'], 'PRIVATE')
        self.assertEqual(pages.metadata['trackCount'], 0)
        self.assertEqual(pages.next_page(), ([], False))
        api._send_request.assert_called_once_with('browse', {'browseId': 'VLPLempty'}, '')
        from felismusic.browsing import playlist_pages
        detail, = playlist_pages(api, 'VLPLempty', lambda: False)
        self.assertEqual(detail['playlistEditor'], {'title': 'Empty', 'description': '', 'privacy': 'PRIVATE'})

    def test_missing_shelf_still_fails(self):
        response = empty_owned_playlist()
        response['contents']['twoColumnBrowseResultsRenderer']['secondaryContents'][
            'sectionListRenderer']['contents'] = []
        api = YTMusic.__new__(YTMusic)
        api._send_request = Mock(return_value=response)
        with self.assertRaises(Exception):
            PlaylistPages(api, 'PLempty').next_page()

    def test_exact_cursors_one_request_per_page_and_shared_client_unchanged(self):
        api = Client([initial([song('A'), token('one')]),
                      continuation([song('B'), token('two')]), continuation([song('A')])])
        request = api._send_request
        pages = PlaylistPages(api, 'LM', liked=True)
        self.assertEqual(pages.next_page()[1], True)
        self.assertEqual(api.calls, [('LM', 0, api.session)])
        self.assertIs(api._send_request, request)
        self.assertEqual(api._send_request.call_count, 1)
        tracks, more = pages.next_page()
        self.assertEqual([x['videoId'] for x in tracks], ['B']); self.assertTrue(more)
        tracks, more = pages.next_page()
        self.assertEqual([x['videoId'] for x in tracks], ['A']); self.assertFalse(more)
        self.assertEqual(pages.next_page(), ([], False))
        self.assertEqual(api._send_request.call_count, 3)
        self.assertEqual(api._send_request.call_args_list[1].args, ('browse', {'continuation': 'one'}))
        self.assertEqual(api._send_request.call_args_list[2].args, ('browse', {'continuation': 'two'}))
        api._check_auth.assert_called_once()

    def test_empty_and_single_page_finish_without_extra_request(self):
        for contents in ([], [song('A')]):
            api = Client([initial(contents)])
            pages = PlaylistPages(api, 'PLtest')
            tracks, more = pages.next_page()
            self.assertEqual(len(tracks), len(contents)); self.assertFalse(more)
            self.assertEqual(pages.next_page(), ([], False))
            self.assertEqual(api._send_request.call_count, 1)
            api._check_auth.assert_not_called()

    def test_repeated_cursor_rejected_instead_of_infinite_loop(self):
        api = Client([initial([song('A'), token('same')]), continuation([song('B'), token('same')])])
        pages = PlaylistPages(api, 'PLtest'); pages.next_page()
        with self.assertRaises(RuntimeError): pages.next_page()
        self.assertEqual(api._send_request.call_count, 2)

    def test_malformed_response_is_error_not_successful_truncation(self):
        api = Client([initial([song('A'), token('next')]), {}])
        pages = PlaylistPages(api, 'PLtest'); pages.next_page()
        with self.assertRaises(Exception): pages.next_page()
        self.assertEqual(pages.token, 'next')

    def test_error_keeps_cursor_for_retry(self):
        api = Client([initial([song('A'), token('next')]), TimeoutError(), continuation([song('B')])])
        pages = PlaylistPages(api, 'PLtest'); pages.next_page()
        with self.assertRaises(TimeoutError): pages.next_page()
        self.assertEqual(pages.next_page()[0][0]['videoId'], 'B')

    def test_installed_public_playlist_method_really_stops_after_first_shelf(self):
        response = initial([song('A'), token('next')])
        renderer = response['contents']['twoColumnBrowseResultsRenderer']
        renderer['tabs'] = [{'tabRenderer': {'content': {'sectionListRenderer': {'contents': [
            {'musicResponsiveHeaderRenderer': {'subtitle': {'runs': []}}}]}}}}]
        api = YTMusic.__new__(YTMusic)
        api._send_request = Mock(return_value=response)
        api._check_auth = Mock()
        pages = PlaylistPages(api, 'LM', liked=True)
        with patch('ytmusicapi.mixins.playlists.parse_playlist_header_meta', return_value={'title': 'Liked'}):
            tracks, more = pages.next_page()
        self.assertTrue(more)
        self.assertEqual(tracks[0]['videoId'], 'A')
        self.assertEqual(pages.metadata['title'], 'Liked')
        self.assertNotIn('tracks', pages.metadata)
        api._send_request.assert_called_once_with('browse', {'browseId': 'VLLM'}, '')



class LibraryPagesTests(TestCase):
    def api(self, responses):
        api = YTMusic.__new__(YTMusic)
        api._check_auth = Mock()
        api._send_request = Mock(side_effect=deepcopy(responses))
        return api

    def test_library_songs_real_first_parser_and_continuations_keep_occurrences(self):
        api = self.api([test_browsing.LibraryArtistPagesTests.initial(test_browsing.LibraryArtistPagesTests.shelf([{'mix': {}}, song('A'), song('A')], 'one')),
                       {'continuationContents': {'musicShelfContinuation': test_browsing.LibraryArtistPagesTests.shelf([song('B')])}}])
        send = api._send_request
        pager = LibrarySongPages(api)
        tracks, more = pager.next_page()
        self.assertTrue(more)
        self.assertEqual([x['videoId'] for x in tracks], ['A', 'A'])
        self.assertEqual(send.call_count, 1)
        self.assertIs(api._send_request, send)
        tracks, more = pager.next_page()
        self.assertFalse(more)
        self.assertEqual(tracks[0]['videoId'], 'B')
        self.assertEqual(send.call_args_list[0].args[1], send.call_args_list[1].args[1])
        self.assertIn('continuation=one', send.call_args_list[1].args[2])

    def test_collection_parsers_empty_middle_page_and_repeated_cursor(self):
        for category in ('playlists', 'albums', 'artists', 'upload_albums', 'upload_artists', 'podcasts'):
            grid = category not in ('artists', 'upload_artists')
            shelf = {'items' if grid else 'contents': [],
                     'continuations': [{'nextContinuationData': {'continuation': 'one'}}]}
            initial = test_browsing.LibraryArtistPagesTests.initial(shelf)
            renderer = initial['contents']['singleColumnBrowseResultsRenderer']['tabs'][0]['tabRenderer']['content']['sectionListRenderer']['contents'][0]
            if grid:
                renderer['gridRenderer'] = renderer.pop('musicShelfRenderer')
            cursor = 'gridContinuation' if grid else 'musicShelfContinuation'
            api = self.api([initial, {'continuationContents': {cursor: shelf}}])
            pager = LibraryCollectionPages(api, category)
            self.assertEqual(pager.next_page(), ([], True))
            self.assertEqual(api._send_request.call_count, 1)
            with self.assertRaises(RuntimeError):
                pager.next_page()
            self.assertIn('continuation=one', api._send_request.call_args.args[2])

    def test_strict_playlist_library_rejects_missing_or_unparsed_grid(self):
        with self.assertRaises((ValueError, KeyError)):
            LibraryCollectionPages(self.api([{}]), "playlists", strict=True).next_page()
        initial = test_browsing.LibraryArtistPagesTests.initial({"items": [{}, {"unknown": {}}]})
        section = initial["contents"]["singleColumnBrowseResultsRenderer"]["tabs"][0]["tabRenderer"]["content"]["sectionListRenderer"]
        renderer = section["contents"][0]
        renderer["gridRenderer"] = renderer.pop("musicShelfRenderer")
        with self.assertRaises(ValueError):
            LibraryCollectionPages(self.api([initial]), "playlists", strict=True).next_page()
        renderer["gridRenderer"]["items"] = [{}]
        self.assertEqual(LibraryCollectionPages(self.api([initial]), "playlists", strict=True).next_page(), ([], False))
        renderer["gridRenderer"]["items"] = [{"musicTwoRowItemRenderer": {"title": {"runs": [
            {"navigationEndpoint": {"browseEndpoint": {"browseId": "VLPLmine"}}},
        ]}}}]
        self.assertEqual(LibraryCollectionPages(self.api([initial]), "playlists", strict=True).next_page(),
                         ([{"playlistId": "PLmine"}], False))

    def test_song_middle_page_is_not_treated_as_completion(self):
        api = self.api([test_browsing.LibraryArtistPagesTests.initial(test_browsing.LibraryArtistPagesTests.shelf([{'mix': {}}, song('A')], 'one')),
                       {'continuationContents': {'musicShelfContinuation': test_browsing.LibraryArtistPagesTests.shelf([], 'two')}},
                       {'continuationContents': {'musicShelfContinuation': test_browsing.LibraryArtistPagesTests.shelf([song('B')])}}])
        pager = LibrarySongPages(api)
        pager.next_page()
        self.assertEqual(pager.next_page(), ([], True))
        self.assertFalse(pager.next_page()[1])

    def test_cancel_before_continuation_makes_no_extra_network_call(self):
        from felismusic.browsing import playlist_pages, BrowseCancelled
        api = Client([initial([song('ojvldIzbaMo'), token('next')])])
        cancelled = False
        pages = playlist_pages(api, 'LM', lambda: cancelled, liked=True)
        first = next(pages)
        self.assertTrue(first['more'])
        self.assertEqual(first['songs'][0]['likeStatus'], 'LIKE')
        cancelled = True
        with self.assertRaises(BrowseCancelled):
            next(pages)
        self.assertEqual(api._send_request.call_count, 1)


class StreamNormalizationTests(TestCase):
    def test_library_artist_pages_keep_header_artists_and_exact_scope(self):
        from felismusic.browsing import content_pages
        fixture = test_browsing.LibraryArtistPagesTests
        api = Mock()
        api.get_artist.return_value = {'name': 'Main', 'thumbnails': [{'url': 'https://example.test/art'}]}
        api._send_request.side_effect = [fixture.initial(fixture.shelf([song('ojvldIzbaMo')], 'one')),
            {'continuationContents': {'musicShelfContinuation': fixture.shelf([song('abcdefghijk')])}}]
        pages = content_pages(api, 'artist', 'MPLAUCmain', 'library', lambda: False)
        first = next(pages)
        self.assertTrue(first['more'])
        self.assertEqual(api._send_request.call_count, 1)
        self.assertEqual(first['items'][0]['subtitle'], 'Main')
        last = next(pages)
        self.assertFalse(last['more'])
        self.assertEqual(last['thumbnail'], 'https://example.test/art')
        self.assertTrue(all(call.args[1]['browseId'] == 'MPLAUCmain' for call in api._send_request.call_args_list))

    def test_collection_pages_normalize_and_deduplicate_across_batches(self):
        from felismusic.browsing import catalog_pages
        fixture = test_browsing.LibraryArtistPagesTests
        def album(bid):
            return {'musicTwoRowItemRenderer': {'title': {'runs': [{'text': bid,
                'navigationEndpoint': {'browseEndpoint': {'browseId': bid}}}]}, 'subtitle': {}}}
        first = fixture.initial({'items': [album('MPREone')],
            'continuations': [{'nextContinuationData': {'continuation': 'one'}}]})
        renderer = first['contents']['singleColumnBrowseResultsRenderer']['tabs'][0]['tabRenderer']['content']['sectionListRenderer']['contents'][0]
        renderer['gridRenderer'] = renderer.pop('musicShelfRenderer')
        api = YTMusic.__new__(YTMusic)
        api._check_auth = Mock()
        api._send_request = Mock(side_effect=[first, {'continuationContents': {'gridContinuation': {
            'items': [album('MPREone'), album('MPREtwo')]}}}])
        pages = list(catalog_pages(api, 'albums', lambda: False))
        self.assertEqual([len(page['items']) for page in pages], [1, 1])
        self.assertEqual(pages[1]['items'][0]['browseId'], 'MPREtwo')

    def test_sorted_album_pages_keep_order_parameters_in_continuation(self):
        from felismusic.browsing import catalog_pages
        fixture = test_browsing.LibraryArtistPagesTests
        for order in ('recently_added', 'a_to_z', 'z_to_a'):
            with self.subTest(order=order):
                first = fixture.initial({'items': [], 'continuations': [
                    {'nextContinuationData': {'continuation': 'next'}}]})
                renderer = first['contents']['singleColumnBrowseResultsRenderer']['tabs'][0]['tabRenderer']['content']['sectionListRenderer']['contents'][0]
                renderer['gridRenderer'] = renderer.pop('musicShelfRenderer')
                api = YTMusic.__new__(YTMusic)
                api._check_auth = Mock()
                api._send_request = Mock(side_effect=[first, {'continuationContents': {'gridContinuation': {'items': []}}}])
                pages = list(catalog_pages(api, 'albums', lambda: False, order=order))
                self.assertEqual([p['more'] for p in pages], [True, False])
                calls = api._send_request.call_args_list
                self.assertTrue(calls[0].args[1].get('params'))
                self.assertEqual(calls[0].args[1], calls[1].args[1])

    def test_catalog_rejects_unknown_or_unsupported_sort_before_network(self):
        from felismusic.browsing import catalog_pages
        api = Mock()
        for category, order in [('songs', 'bad'), ('liked', 'a_to_z'), ('history', 'z_to_a')]:
            with self.assertRaises(ValueError):
                list(catalog_pages(api, category, lambda: False, order=order))
        self.assertEqual(api.mock_calls, [])


class WatchPagesTests(TestCase):
    @staticmethod
    def track(vid):
        return {'playlistPanelVideoRenderer': {'videoId': vid, 'title': {'runs': [{'text': vid}]},
            'menu': {'menuRenderer': {'items': []}}, 'longBylineText': {'runs': []}}}

    @staticmethod
    def panel(contents, cursor=None, radio=False):
        result = {'contents': contents}
        if cursor:
            result['continuations'] = [{'nextRadioContinuationData' if radio else 'nextContinuationData': {'continuation': cursor}}]
        return result

    @staticmethod
    def first(panel):
        return {'contents': {'singleColumnMusicWatchNextResultsRenderer': {'tabbedRenderer': {
            'watchNextTabbedResultsRenderer': {'tabs': [{'tabRenderer': {'content': {
                'musicQueueRenderer': {'content': {'playlistPanelRenderer': panel}}}}}]}}}}}

    def client(self, responses):
        api = YTMusic.__new__(YTMusic)
        api._send_request = Mock(side_effect=responses)
        return api

    def test_real_initial_parser_and_exact_continuations_for_playlist_album_and_liked(self):
        from felismusic.paging import WatchPages
        for pid in ('PLsource', 'OLAKalbum', 'LL'):
            radio = pid == 'LL'
            api = self.client([self.first(self.panel([self.track('A')], 'one', radio)),
                {'continuationContents': {'playlistPanelContinuation': self.panel([self.track('B')], 'two', radio)}},
                {'continuationContents': {'playlistPanelContinuation': self.panel([self.track('A')])}}])
            request = api._send_request
            pager = WatchPages(api, pid)
            self.assertEqual(pager.next_page()[0][0]['videoId'], 'A')
            self.assertEqual(request.call_count, 1)
            self.assertIs(api._send_request, request)
            self.assertEqual(pager.next_page()[0][0]['videoId'], 'B')
            tracks, more = pager.next_page()
            self.assertEqual(tracks[0]['videoId'], 'A'); self.assertFalse(more)
            self.assertEqual(pager.next_page(), ([], False))
            calls = request.call_args_list
            body = calls[0].args[1]
            self.assertEqual(body['playlistId'], pid)
            self.assertEqual(body['params'], 'wAEB8gECKAE%3D')
            self.assertEqual(calls[1].args, ('next', body, '&ctoken=one&continuation=one'))
            self.assertEqual(calls[2].args, ('next', body, '&ctoken=two&continuation=two'))

    def test_artist_id_uses_original_body_without_extra_shuffle_params(self):
        from felismusic.paging import WatchPages
        api = self.client([self.first(self.panel([self.track('A')], 'one', True)),
            {'continuationContents': {'playlistPanelContinuation': self.panel([self.track('B')])}}])
        pager = WatchPages(api, 'RDAartist', shuffle=False)
        pager.next_page(); pager.next_page()
        self.assertNotIn('params', api._send_request.call_args_list[0].args[1])
        self.assertEqual(api._send_request.call_args.args[2], '&ctoken=one&continuation=one')

    def test_repeated_cursor_and_malformed_response_are_errors(self):
        from felismusic.paging import WatchPages
        for response in ({}, {'continuationContents': {'playlistPanelContinuation': self.panel([self.track('B')], 'one')}}):
            api = self.client([self.first(self.panel([self.track('A')], 'one')), response])
            pager = WatchPages(api, 'PLsource'); pager.next_page()
            with self.assertRaises(Exception): pager.next_page()

    def test_empty_page_with_continuation_is_not_treated_as_end(self):
        from felismusic.paging import WatchPages
        api = self.client([self.first(self.panel([self.track('A')], 'one')),
            {'continuationContents': {'playlistPanelContinuation': self.panel([], 'two')}}])
        pager = WatchPages(api, 'PLsource'); pager.next_page()
        self.assertEqual(pager.next_page(), ([], True))

    def test_known_target_bounds_radio_style_tokens_without_cutting_occurrences(self):
        from felismusic.paging import WatchPages
        api = self.client([self.first(self.panel([self.track('A')], 'one', True)),
            {'continuationContents': {'playlistPanelContinuation': self.panel([self.track('B'), self.track('A')], 'two', True)}}])
        pager = WatchPages(api, 'LL', limit=2)
        self.assertTrue(pager.next_page()[1])
        tracks, more = pager.next_page()
        self.assertFalse(more); self.assertEqual([x['videoId'] for x in tracks], ['B', 'A'])
        self.assertEqual(pager.next_page(), ([], False))
        self.assertEqual(api._send_request.call_count, 2)

