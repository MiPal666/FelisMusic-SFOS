"""Album/artist content, full lists and exact library artist pagination."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
sys.path.insert(0, str(ROOT / 'vendor/runtime.zip') + '/python')
from felismusic import browsing, library

A,B='ojvldIzbaMo','abcdefghijk'


class BrowsingTests(unittest.TestCase):
    def test_artist_sort_orders_preserve_ties_and_keep_unknown_years_last(self):
        rows = [{'title':'Zulu','year':'2000'}, {'title':'Unknown'},
                {'title':'Alpha','year':'2025'}, {'title':'STRASSE','subtitle':'A','year':'2025'},
                {'title':'Straße','subtitle':'A','year':'invalid'}]
        orders = browsing.artist_sort_orders(rows, releases=True)
        self.assertEqual(orders['newest'], [2,3,0,1,4])
        self.assertEqual(orders['oldest'], [0,2,3,1,4])
        self.assertEqual(orders['a_to_z'], [2,3,4,1,0])
        self.assertEqual(orders['z_to_a'], [0,1,3,4,2])
        self.assertNotIn('newest', browsing.artist_sort_orders(rows))
        self.assertEqual(rows[0]['title'], 'Zulu')

    def test_artist_sort_maps_wait_for_complete_content(self):
        rows = [{'videoId':'same','title':'Z'}, {'videoId':'same','title':'A'}]
        with patch('felismusic.browsing._content_pages', return_value=iter([
                {'items': rows[:1], 'more': True}, {'items': rows[1:], 'more': False}])):
            pages = list(browsing.content_pages(Mock(), 'artist', 'UCtest', 'songs', lambda: False))
        self.assertNotIn('sortOrders', pages[0])
        self.assertEqual(pages[1]['sortOrders']['a_to_z'], [1,0])
        self.assertEqual(pages[0]['items'] + pages[1]['items'], rows)

    def test_liked_sort_indices_arrive_only_on_completion_and_keep_occurrences(self):
        songs = [{'videoId': 'same', 'title': 'Zulu', 'subtitle': ''},
                 {'videoId': 'same', 'title': 'Straße', 'subtitle': 'B'},
                 {'videoId': 'other', 'title': 'STRASSE', 'subtitle': 'A'},
                 {'videoId': 'same', 'title': 'Straße', 'subtitle': 'B'}]
        with patch('felismusic.browsing.playlist_pages', return_value=iter([
                {'songs': songs[:2], 'more': True}, {'songs': songs[2:], 'more': False}])):
            pages = list(browsing.catalog_pages(Mock(), 'liked', lambda: False))
        self.assertNotIn('sortOrders', pages[0])
        self.assertEqual(pages[1]['sortOrders']['a_to_z'], [2, 1, 3, 0])
        self.assertEqual(pages[1]['sortOrders']['z_to_a'], [0, 1, 3, 2])
        self.assertEqual(pages[0]['items'] + pages[1]['items'], songs)

    def test_playlist_sort_stream_preserves_ids_and_stable_unicode_names(self):
        raw = [({'playlistId': 'PLz', 'title': 'Zulu'}),
               ({'playlistId': 'PLa', 'title': 'Alpha'}),
               ({'playlistId': 'PLs', 'title': 'Straße'}),
               ({'playlistId': 'PLss', 'title': 'STRASSE'})]
        for order, expected in [('', ['PLz', 'PLa', 'PLs', 'PLss']),
                                ('a_to_z', ['PLa', 'PLs', 'PLss', 'PLz']),
                                ('z_to_a', ['PLz', 'PLs', 'PLss', 'PLa'])]:
            with self.subTest(order=order), patch('felismusic.paging.LibraryCollectionPages') as factory:
                factory.return_value.next_page.side_effect = [(raw[:1], True), (raw[1:] + raw[:1], False)]
                pages = browsing.library_pages(Mock(), lambda: False, order=order)
                first = next(pages)
                self.assertEqual([x['playlistId'] for x in first['playlists']], ['PLz'])
                self.assertTrue(first['more'])
                last = next(pages)
                rows = last['playlists'] if order else first['playlists'] + last['playlists']
                self.assertEqual([x['playlistId'] for x in rows], expected)
                self.assertEqual(last.get('replace', False), bool(order))
                self.assertFalse(last['more'])

    def test_invalid_playlist_sort_makes_no_request(self):
        with patch('felismusic.paging.LibraryCollectionPages') as factory:
            with self.assertRaises(ValueError):
                list(browsing.library_pages(Mock(), lambda: False, order='recently_added'))
            factory.assert_not_called()

    def test_album_tracks_inherit_cover_album_id_and_artists_keep_unavailable_rows(self):
        api=Mock()
        api.get_album.return_value={'title':'Album','artists':[{'name':'Main','id':'UCmain'}],
            'thumbnails':[{'url':'https://example.test/album'}], 'year':'2026',
            'tracks':[{'videoId':A,'title':'Track','album':'Album'},
                      {'videoId':B,'isAvailable':False}]}
        result=browsing.content(api,'album','MPREalbum','songs',lambda:False)
        self.assertEqual(result['title'],'Album')
        track=result['items'][0]
        self.assertEqual(track['albumId'],'MPREalbum')
        self.assertEqual(track['thumbnail'],'https://example.test/album')
        self.assertEqual(track['subtitle'],'Main')
        self.assertEqual(json.loads(track['artistLinksJson']),[{'id':'UCmain','name':'Main'}])
        self.assertFalse(result['items'][1]['playable'])
        api.get_album.assert_called_once_with('MPREalbum')

    def test_album_membership_uses_the_matching_header_toggle_in_the_same_read(self):
        from ytmusicapi.parsers.albums import (
            TWO_COLUMN_RENDERER, TAB_CONTENT, SECTION_LIST_ITEM, RESPONSIVE_HEADER,
        )

        target = 'OLAKalbum'
        toggle = {'isToggled': False}
        for key, status in [('defaultServiceEndpoint', 'LIKE'), ('toggledServiceEndpoint', 'INDIFFERENT')]:
            toggle[key] = {'likeEndpoint': {'status': status, 'target': {'playlistId': target}}}
        button = {'toggleButtonRenderer': toggle}
        header = {'buttons': [button]}
        response = header
        for key in reversed([*TWO_COLUMN_RENDERER, *TAB_CONTENT, *SECTION_LIST_ITEM, *RESPONSIVE_HEADER]):
            response = [None] * key + [response] if isinstance(key, int) else {key: response}

        class AlbumAPI:
            _send_request = Mock(return_value=response)

            def get_album(self, browse_id):
                self._send_request('browse', {'browseId': browse_id})
                return {'audioPlaylistId': target, 'likeStatus': 'LIKE', 'tracks': [{'videoId': A}]}

        api = AlbumAPI()
        send = api._send_request
        for saved in (False, True):
            toggle['isToggled'] = saved
            album = browsing.content(api, 'album', 'MPREalbum', 'songs', lambda: False)
            self.assertEqual(album['albumLibrary'], {'playlistId': target, 'inLibrary': saved})
            self.assertEqual(album['items'][0]['videoId'], A)
        self.assertIs(api._send_request, send)
        self.assertEqual(send.call_count, 2)

        self.assertIsNone(browsing.album_library_controls(response, 'OLAKother'))
        header['buttons'].append(button)
        self.assertIsNone(browsing.album_library_controls(response, target))
        header['buttons'].pop()
        del toggle['isToggled']
        self.assertIsNone(browsing.album_library_controls(response, target))

    def test_library_catalog_reads_all_albums_and_artists(self):
        api=Mock()
        api.get_library_albums.return_value=[{'browseId':'MPREone','title':'One'}, {'browseId':'MPREone'}]
        api.get_library_artists.return_value=[{'browseId':'MPLAUCmain','artist':'Main'}]
        self.assertEqual(len(browsing.catalog(api,'albums')),1)
        self.assertEqual(browsing.catalog(api,'artists')[0]['title'],'Main')
        api.get_library_albums.assert_called_once_with(limit=None)
        api.get_library_artists.assert_called_once_with(limit=None)

    def test_artist_catalog_uses_full_playlist_instead_of_preview(self):
        api=Mock()
        api.get_artist.return_value={'name':'Main','songs':{
            'results':[{'videoId':A,'title':'Preview'}], 'browseId':'VLsongs'}}
        api.get_playlist.return_value={'tracks':[{'videoId':B,'title':'Full'}, {'videoId':B,'title':'Duplicate'}]}
        result=browsing.content(api,'artist','UCmain','songs',lambda:False)
        api.get_playlist.assert_called_once_with('VLsongs',limit=None)
        self.assertEqual([x['title'] for x in result['items']],['Full','Duplicate'])
        self.assertEqual(json.loads(result['items'][0]['artistLinksJson'])[0]['id'],'UCmain')

    def test_artist_album_and_single_pointers_load_complete_lists(self):
        api=Mock()
        api.get_artist.return_value={'name':'Main','albums':{'browseId':'UCmain','params':'albums'},
                                    'singles':{'browseId':'UCmain','params':'singles'}}
        api.get_artist_albums.return_value=[{'browseId':'MPREfull','title':'Full'}]
        for section in ['albums','singles']:
            result=browsing.content(api,'artist','UCmain',section,lambda:False)
            self.assertEqual(result['items'][0]['kind'],'album')
        self.assertEqual([c.args for c in api.get_artist_albums.call_args_list],[('UCmain','albums'),('UCmain','singles')])
        self.assertTrue(all(c.kwargs=={'limit':None} for c in api.get_artist_albums.call_args_list))

    def test_artist_sections_keep_subscription_state_from_the_artist_header(self):
        api = Mock()
        api.get_artist.return_value = {"name": "Artist", "channelId": "UCchannel", "subscribed": False}
        for section in ("songs", "albums", "singles", "library"):
            with patch("felismusic.paging.LibraryArtistSongPages") as pager:
                pager.return_value.next_page.return_value = ([], False)
                pages = list(browsing.content_pages(api, "artist", "MPLAUCbrowse", section, lambda: False))
            self.assertEqual(pages[0]["artistSubscription"], {"channelId": "UCchannel", "subscribed": False})
        del api.get_artist.return_value["subscribed"]
        self.assertIsNone(browsing.content(api, "artist", "UCbrowse", "albums", lambda: False)["artistSubscription"])

    def test_library_artist_scope_is_not_silently_catalog(self):
        api=Mock()
        api.get_artist.return_value={'name':'Main','songs':{'browseId':'VLcatalog'}}
        with patch('felismusic.browsing.library_artist_songs',return_value=[{'videoId':A}]) as read:
            result=browsing.content(api,'artist','MPLAUCmain','library',lambda:False)
        self.assertEqual(read.call_args.args[1],'MPLAUCmain')
        api.get_playlist.assert_not_called()
        self.assertEqual(result['items'][0]['videoId'],A)
        self.assertEqual(json.loads(result['items'][0]['artistLinksJson'])[0]['id'],'UCmain')

    def test_cancellation_after_artist_header_stops_subsequent_section_query(self):
        api=Mock()
        cancelled=False
        def load(*args):
            nonlocal cancelled
            cancelled=True
            return {'name':'Main','songs':{'browseId':'VLsongs'}}
        api.get_artist.side_effect=load
        with self.assertRaises(browsing.BrowseCancelled):
            browsing.content(api,'artist','UCmain','songs',lambda:cancelled)
        api.get_playlist.assert_not_called()

    def test_invalid_targets_and_library_scope_are_rejected_before_network(self):
        for kind,target,section in [('album','https://example.test','songs'),
                                    ('artist','UCmain','library'),('artist','UCmain','bad')]:
            api=Mock()
            with self.assertRaises(ValueError):
                browsing.content(api,kind,target,section,lambda:False)
            api.get_album.assert_not_called()
            api.get_artist.assert_not_called()

    def test_multi_artist_targets_are_valid_distinct_and_guest_links_not_invented(self):
        raw={'videoId':A,'album':{'id':'MPREalbum','name':'Album'},'artists':[
            {'id':'UCmain','name':'Main'},{'id':'UCguest','name':'Guest'},
            {'id':'UCmain','name':'Main'},{'id':'https://example.test','name':'Invalid'}]}
        track=library.song(raw)
        self.assertEqual([x['id'] for x in json.loads(track['artistLinksJson'])],['UCmain','UCguest'])
        self.assertEqual(track['albumId'],'MPREalbum')
        unknown=library.song({'videoId':B,'artists':[{'name':'Guest'}]},artists=[{'name':'Main','id':'UCmain'}])
        self.assertEqual(json.loads(unknown['artistLinksJson']),[])
        self.assertEqual(unknown['subtitle'],'Guest')


    def test_saved_songs_use_own_endpoint_keep_order_duplicates_and_metadata(self):
        api=Mock()
        api.get_library_songs.return_value=[
            {'videoId':A,'title':'First','album':{'name':'Album','id':'MPREalbum'},
             'artists':[{'id':'UCmain','name':'Main'}],'thumbnail':[{'url':'https://example.test/cover'}]},
            {'videoId':B,'isAvailable':False},
            {'videoId':A,'title':'Duplicate'},
        ]
        rows=browsing.catalog(api,'songs')
        api.get_library_songs.assert_called_once_with(limit=None)
        api.get_liked_songs.assert_not_called()
        self.assertEqual([r['title'] for r in rows],['First','','Duplicate'])
        self.assertFalse(rows[1]['playable'])
        self.assertEqual(rows[0]['albumId'],'MPREalbum')
        self.assertEqual(rows[0]['thumbnail'],'https://example.test/cover')
        self.assertEqual(json.loads(rows[0]['artistLinksJson'])[0]['id'],'UCmain')

    def test_liked_music_uses_full_liked_playlist_and_does_not_mutate_response(self):
        api=Mock()
        raw={'videoId':A,'title':'Liked'}
        api.get_liked_songs.return_value={'tracks':[raw,{'videoId':A,'title':'Again'}]}
        rows=browsing.catalog(api,'liked')
        api.get_liked_songs.assert_called_once_with(limit=None)
        api.get_library_songs.assert_not_called()
        self.assertEqual([r['title'] for r in rows],['Liked','Again'])
        self.assertTrue(all(r['likeStatus']=='LIKE' for r in rows))
        self.assertNotIn('likeStatus',raw)

    def test_empty_saved_and_liked_lists_are_successful_empty_models(self):
        api=Mock()
        api.get_library_songs.return_value=[]
        api.get_liked_songs.return_value={'tracks':[]}
        self.assertEqual(browsing.catalog(api,'songs'),[])
        self.assertEqual(browsing.catalog(api,'liked'),[])


class LibraryArtistPagesTests(unittest.TestCase):
    def call_pages(self,responses,cancelled=lambda:False):
        api=Mock()
        api._send_request.side_effect=responses
        # Real parsers from the exact bundled runtime; avoid changing other tests' imports.
        with patch.object(sys,'path',[str(ROOT/'vendor/runtime.zip')+'/python']+sys.path), patch.dict(sys.modules):
            result=browsing.library_artist_songs(api,'MPLAUCmain',cancelled)
        return result,api

    @staticmethod
    def song(video):
        return {'musicResponsiveListItemRenderer':{
            'flexColumns':[{'musicResponsiveListItemFlexColumnRenderer':{'text':{'runs':[
                {'text':video,'navigationEndpoint':{'watchEndpoint':{'videoId':video}}}]}}}],
            'overlay':{'musicItemThumbnailOverlayRenderer':{'content':{'musicPlayButtonRenderer':{
                'playNavigationEndpoint':{'watchEndpoint':{'videoId':video}}}}}}}}

    @staticmethod
    def shelf(rows,token=None):
        result={'contents':rows}
        if token: result['continuations']=[{'nextContinuationData':{'continuation':token}}]
        return result

    @staticmethod
    def initial(shelf):
        return {'contents':{'singleColumnBrowseResultsRenderer':{'tabs':[{'tabRenderer':{'content':{
            'sectionListRenderer':{'contents':[{'musicShelfRenderer':shelf}]}}}}]}}}

    def test_exact_id_continuations_empty_middle_page_and_duplicates(self):
        rows,api=self.call_pages([
            self.initial(self.shelf([self.song(A),self.song(A)],'one')),
            {'continuationContents':{'musicShelfContinuation':self.shelf([],'two')}},
            {'continuationContents':{'musicShelfContinuation':self.shelf([self.song(B)])}},
        ])
        self.assertEqual([x['videoId'] for x in rows],[A,A,B])
        self.assertTrue(all(c.args[1]=={'browseId':'MPLAUCmain'} for c in api._send_request.call_args_list))
        self.assertIn('continuation=one',api._send_request.call_args_list[1].args[2])

    def test_repeated_continuation_and_malformed_shelf_fail(self):
        with self.assertRaisesRegex(RuntimeError,'Repeated'):
            self.call_pages([self.initial(self.shelf([],'one')),
                {'continuationContents':{'musicShelfContinuation':self.shelf([],'one')}}])
        with self.assertRaises((RuntimeError, KeyError)):
            self.call_pages([{}])

    def test_empty_library_and_cancelled_read(self):
        self.assertEqual(self.call_pages([self.initial(self.shelf([]))])[0],[])
        with self.assertRaises(browsing.BrowseCancelled):
            self.call_pages([],lambda:True)
