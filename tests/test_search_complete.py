"""Typed search contracts and detail endpoints, without account or network."""
from contextlib import contextmanager
import json
from pathlib import Path
import sys
import tempfile
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
sys.path.insert(0,str(ROOT/'vendor/runtime.zip')+'/python')
from felismusic import searching, search_details, library
from felismusic.controller import Controller

A='abcdefghijk'
B='12345678901'
UA=library.UPLOAD_ALBUM+'_album'
UI=library.UPLOAD_ARTIST+'_artist'


class SearchModelsTests(unittest.TestCase):
    def test_all_catalog_filters_and_scope_coercion(self):
        api=Mock();api.search.return_value=[]
        for mode in searching.CATALOG_FILTERS:
            with self.subTest(mode=mode):
                searching.search(api,'query',mode)
                expected={'limit':20}
                if mode!='all':expected['filter']=mode
                api.search.assert_called_with('query',**expected)
        for mode in searching.CATALOG_FILTERS:
            actual, kwargs=searching.options(mode,'library')
            self.assertEqual(actual,mode if mode in searching.LIBRARY_FILTERS else 'all')
            self.assertEqual(kwargs.get('scope'),'library')
            self.assertEqual(kwargs.get('filter'),None if actual=='all' else actual)
            actual, kwargs=searching.options(mode,'uploads')
            self.assertEqual((actual,kwargs),('all',{'limit':20,'scope':'uploads'}))
        for mode,scope in [('songs','bad'),('bad','catalog')]:
            with self.assertRaises(ValueError):searching.search(api,'q',mode,scope)

    def test_mixed_rows_uniform_roles_and_typed_routes(self):
        raw=[{'videoId':A,'title':'Song','resultType':'song'},
             {'videoId':B,'title':'Video','resultType':'video'},
             {'browseId':'MPREalbum','title':'Album','artist':'Artist','resultType':'album'},
             {'browseId':'UCartist','artist':'Artist','resultType':'artist'},
             {'playlistId':'PLlist','title':'List','resultType':'playlist'},
             {'browseId':'UCprofile','title':'User','resultType':'profile'},
             {'browseId':'MPSPshow','title':'Show','resultType':'podcast'},
             {'videoId':A,'title':'Episode','resultType':'episode'}]
        rows=[searching.normalize(x) for x in raw]
        self.assertEqual([x['kind'] for x in rows],['song','video','album','artist','playlist','profile','podcast','episode'])
        self.assertTrue(all(set(row)==set(rows[0]) for row in rows))
        self.assertEqual(rows[2]['title'],'Album')
        self.assertEqual(rows[6]['playlistId'],'show')
        self.assertEqual([row['playable'] for row in rows],[True,True,False,False,False,False,False,True])

    def test_upload_identity_and_private_links_survive_normalizing_and_queue_data(self):
        for data in ({'entityId':'private'}, {'album':{'id':UA,'name':'Album'}}, {'artists':[{'id':UI,'name':'Artist'}]}):
            row=searching.normalize(dict(videoId=A,title='Upload',**data))
            self.assertEqual(row['kind'],'upload_song')
        row=searching.normalize({'videoId':A,'album':{'id':UA},'artists':[{'id':UI,'name':'Artist'}]},scope='uploads')
        self.assertEqual(row['albumId'],UA)
        self.assertEqual(json.loads(row['artistLinksJson'])[0]['id'],UI)
        for ident,kind in ((UA,'upload_album'),(UI,'upload_artist')):
            self.assertEqual(searching.normalize({'browseId':ident,'title':'Private','resultType':'album'})['kind'],kind)

    def test_invalid_or_unavailable_results_are_not_actionable(self):
        for row in ({},None,{'videoId':'invalid'},{'videoId':A,'isAvailable':False},
                    {'resultType':'album','browseId':'UCwrong'}, {'resultType':'profile','browseId':'MPREwrong'},
                    {'resultType':'podcast','browseId':'https://wrong.test'}):
            with self.subTest(row=row):self.assertIsNone(searching.normalize(row))

    def test_upload_album_endpoint_metadata_and_private_artist_fallback(self):
        api=Mock()
        with patch.object(search_details,'load_upload_album',return_value={
            'title':'Private album','artists':[{'name':'Artist','id':UI}],
            'thumbnails':[{'url':'cover'}],'tracks':[{'videoId':A,'title':'Track'}]}) as load:
            page=list(search_details.pages(api,'upload_album',UA,'songs',lambda:False))[0]
        load.assert_called_once_with(api,UA)
        song=page['items'][0]
        self.assertEqual((song['albumId'],song['album'],song['thumbnail'],song['kind']),(UA,'Private album','cover','upload_song'))
        self.assertEqual(json.loads(song['artistLinksJson'])[0]['id'],UI)
        api.get_album.assert_not_called()

    def test_upload_artist_uses_private_endpoint_and_optional_radio_can_fail(self):
        api=Mock();api.get_library_upload_artist.return_value=[{'videoId':A,'title':'Z','artists':[{'id':UI,'name':'Artist'}]}, {'videoId':B,'title':'A'}]
        api.get_library_upload_artists.side_effect=RuntimeError('offline metadata')
        page=list(search_details.pages(api,'upload_artist',UI,'songs',lambda:False))[0]
        api.get_library_upload_artist.assert_called_once_with(UI,limit=None)
        self.assertEqual(page['sortOrders']['a_to_z'],[1,0]);self.assertEqual(page['audioPlaylistId'],'')
        self.assertTrue(all(row['kind']=='upload_song' for row in page['items']))
        self.assertEqual(json.loads(page['items'][1]['artistLinksJson'])[0]['id'],UI)
        api.get_artist.assert_not_called()

    def test_podcast_endpoint_distinctions_and_episode_artwork(self):
        for ident,method,key in [('MPSPshow','get_podcast','episodes'),('SE','get_saved_episodes','tracks'),('RDPN','get_episodes_playlist','episodes')]:
            with self.subTest(ident=ident):
                api=Mock();getattr(api,method).return_value={'title':'Show','thumbnails':[{'url':'cover'}],key:[{'videoId':A,'title':'Episode','resultType':'episode'}]}
                page=list(search_details.pages(api,'podcast',ident,'songs',lambda:False))[0]
                args=() if ident=='SE' else ('show' if ident=='MPSPshow' else ident,)
                kwargs={} if ident=='RDPN' else {'limit':None}
                getattr(api,method).assert_called_once_with(*args,**kwargs)
                self.assertEqual(page['items'][0]['kind'],'episode');self.assertEqual(page['items'][0]['thumbnail'],'cover')
                api.get_playlist.assert_not_called()

    def test_profile_sections_lazy_dedup_and_retry_preserve_prefix(self):
        api=Mock()
        data={'name':'User','videos':{'params':'V'},'playlists':{'results':[{'playlistId':'PLlist','title':'Playlist'}]}}
        with patch.object(search_details,'load_profile',return_value=data), patch.object(search_details,'load_profile_page',side_effect=[
            ([{'videoId':A,'title':'First'}],{'params':'V','started':True,'complete':False,'token':'next'}),
            RuntimeError('PRIVATE_RESPONSE'),
            ([{'videoId':A},{'videoId':B,'title':'Next'}],{'complete':True})]) as load:
            reader=search_details.pages(api,'profile','UCuser','auto',lambda:False)
            first=next(reader);self.assertEqual(load.call_count,1);self.assertEqual(first['section'],'videos');self.assertTrue(first['more'])
            error=next(reader);self.assertTrue(error['failed']);self.assertEqual(error['items'],[])
            last=next(reader);self.assertFalse(last['more']);self.assertEqual([x['videoId'] for x in last['items']],[B])
            self.assertEqual(load.call_args_list[1].args[3],load.call_args_list[2].args[3])
            with self.assertRaises(StopIteration):next(reader)
        with patch.object(search_details,'load_profile',return_value=data):
            page=list(search_details.pages(api,'profile','UCuser','playlists',lambda:False))[0]
            self.assertEqual(page['items'][0]['kind'],'playlist');self.assertFalse(page['more'])


class SearchControllerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.events=[];self.published=Event()
        self.api=Mock();self.api.search.return_value=[]
        self.auth=[]
        @contextmanager
        def context(**kwargs):
            self.auth.append(kwargs);yield self.api
        self.store=SimpleNamespace(path=Path(self.temp.name)/'session',api=context,cancel_import=lambda:None)
        self.store.has_saved = self.store.path.exists
        def send(event,data):self.events.append((event,data));self.published.set()
        self.c=Controller(send,store=self.store,cache=Path(self.temp.name)/'cache')
    def join(self):
        for thread in list(self.c._threads):
            thread.join(2);self.assertFalse(thread.is_alive())
    def tearDown(self):
        self.c.shutdown();self.join();self.temp.cleanup()
    def test_private_search_never_uses_anonymous_fallback_and_errors_are_short(self):
        with patch.object(self.c,'_api',side_effect=AssertionError('anonymous path')):
            self.c.search('mine',1,'all','uploads');self.join()
        self.assertEqual(len(self.auth),1);self.assertEqual(self.events[0][0],'search_ready')
        self.api.search.side_effect=RuntimeError('secret token')
        self.c.search('mine',2,'all','uploads');self.join()
        self.assertEqual(self.events[-1],('search_error',{'request':2}))
    def test_invalid_scope_does_not_create_api(self):
        with patch.object(self.c,'_api') as public:
            self.c.search('q',1,'all','bad');self.join();public.assert_not_called()
        self.assertFalse(self.auth)
    def test_profile_manual_reader_survives_nested_content_and_cleans_up(self):
        def pages(api,cancelled):
            yield {'items':[{'title':'First'}],'manual':True,'more':True}
            yield {'items':[{'title':'Second'}],'manual':True,'more':False}
        self.c._start_browse('content',1,pages)
        self.assertTrue(self.published.wait(2));self.assertIn('content:1',self.c._browse_pinned)
        self.published.clear()
        self.c._start_browse('content',2,lambda api,cancelled:iter([{'items':[],'more':False}]))
        self.assertTrue(self.published.wait(2))
        self.assertEqual(len([d for e,d in self.events if d['request']==1]),1)
        self.c.request_more('content',1);self.join()
        self.assertEqual([d['items'][0]['title'] for e,d in self.events if d['request']==1],['First','Second'])
        self.assertFalse(self.c._browse_pinned);self.assertFalse(self.c._browse_next)
    def test_cancel_parked_profile_releases_reader(self):
        self.c._start_browse('content',1,lambda api,cancelled:iter([{'items':[],'manual':True,'more':True}]))
        self.assertTrue(self.published.wait(2));self.c.cancel_browse('content',1);self.join()
        self.assertFalse(self.c._browse_pinned);self.assertFalse(self.c._browse_next)
