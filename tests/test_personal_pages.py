"""History/home sources and on-demand generated mix ownership."""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'vendor/runtime.zip') + '/python')
from felismusic import browsing
from felismusic.controller import Controller

A, B = 'ojvldIzbaMo', 'abcdefghijk'


class PersonalSourceTests(unittest.TestCase):
    def test_history_preserves_order_duplicates_unavailable_metadata_and_artwork(self):
        api=Mock()
        api.get_history.return_value=[{'videoId':A,'title':'First','thumbnails':[{'url':'https://example.test/a'}],
            'album':{'id':'MPREalbum','name':'Album'},'artists':[{'id':'UCmain','name':'Main'}]},
            {'videoId':B,'isAvailable':False},{'videoId':A,'title':'Again'}]
        pages=list(browsing.catalog_pages(api,'history',lambda:False))
        rows=pages[0]['items']
        self.assertFalse(pages[0]['more'])
        self.assertEqual([row['videoId'] for row in rows],[A,'',A])
        self.assertEqual(rows[0]['albumId'],'MPREalbum')
        self.assertEqual(rows[0]['thumbnail'],'https://example.test/a')
        self.assertIn('UCmain',rows[0]['artistLinksJson'])
        self.assertFalse(rows[1]['playable'])
        api.get_history.assert_called_once_with()
        self.assertEqual(len(pages),1)

    def test_mixes_use_home_id_family_not_translated_titles_and_dedup_ids(self):
        api=Mock()
        raw={'playlistId':'RDTMAKone','title':'Localized name','thumbnails':[{'url':'https://example.test/mix'}]}
        snapshot=deepcopy(raw)
        api.get_home.return_value=[{'title':'Not called Mixes for you','contents':[raw,
            {'playlistId':'PLordinary','title':'My Supermix'}, {'browseId':'VLRDTMAKtwo','title':'Two'},
            {'playlistId':'RDAMVMseed','title':'Radio'},'malformed']},
            {'contents':[raw,{'playlistId':'https://example.test/private'}]},None,{'contents':None}]
        pages=list(browsing.catalog_pages(api,'mixes',lambda:False))
        self.assertEqual([x['browseId'] for x in pages[0]['items']],['RDTMAKone','RDTMAKtwo'])
        self.assertEqual(pages[0]['items'][0]['thumbnail'],'https://example.test/mix')
        self.assertTrue(all(x['kind']=='mix' for x in pages[0]['items']))
        self.assertEqual(raw,snapshot)
        api.get_home.assert_called_once_with(limit=20)

    def test_empty_personal_sources_and_cancel_before_read(self):
        api=Mock();api.get_home.return_value=[];api.get_history.return_value=[]
        for category in ('history','mixes'):
            self.assertEqual(list(browsing.catalog_pages(api,category,lambda:False)),[{'items':[],'more':False}])
        api.get_history.reset_mock()
        with self.assertRaises(browsing.BrowseCancelled):
            list(browsing.catalog_pages(api,'history',lambda:True))
        api.get_history.assert_not_called()

    def test_dynamic_ids_are_distinct_from_finite_playlists(self):
        for pid in ('RDTMAKone','VLRDTMAKone','RDAMPLPLone','RDAMVMseed','RDEMartist'):
            self.assertTrue(browsing.is_dynamic_playlist(pid))
        for pid in ('PLone','LM','LL','OLAKalbum','',None):
            self.assertFalse(browsing.is_dynamic_playlist(pid))

    def test_mix_preview_skips_empty_initial_blocks_but_is_bounded(self):
        from felismusic import paging
        pager=Mock();pager.next_page.side_effect=[([],True),([],True),([{'videoId':A}],True),([{'videoId':B}],False)]
        with patch.object(paging,'WatchPages',return_value=pager) as factory:
            pages=browsing.dynamic_mix_pages(object(),'VLRDTMAKone',lambda:False)
            first=next(pages)
            self.assertEqual(first['songs'][0]['videoId'],A)
            self.assertTrue(first['dynamic']);self.assertTrue(first['more'])
            self.assertEqual(pager.next_page.call_count,3)
            self.assertFalse(next(pages)['more'])
            factory.assert_called_once_with(unittest.mock.ANY,'RDTMAKone',shuffle=False)
        pager.next_page.side_effect=[([],True)]*3
        with patch.object(paging,'WatchPages',return_value=pager), self.assertRaises(RuntimeError):
            next(browsing.dynamic_mix_pages(object(),'RDTMAKone',lambda:False))

    def test_dynamic_retry_retains_exact_cursor_after_request_failure(self):
        from felismusic.paging import WatchPages
        from ytmusicapi import YTMusic
        import test_paging
        fixture=test_paging.WatchPagesTests
        api=YTMusic.__new__(YTMusic)
        api._send_request=Mock(side_effect=[fixture.first(fixture.panel([fixture.track(A)],'one',True)),
            TimeoutError('private URL'),
            {'continuationContents':{'playlistPanelContinuation':fixture.panel([fixture.track(B)])}}])
        pages=browsing.dynamic_mix_pages(api,'RDTMAKone',lambda:False)
        self.assertEqual(next(pages)['songs'][0]['videoId'],A)
        failed=next(pages)
        self.assertTrue(failed['retryable']);self.assertTrue(failed['failed'])
        final=next(pages)
        self.assertFalse(final['more']);self.assertEqual(final['songs'][0]['videoId'],B)
        calls=api._send_request.call_args_list
        self.assertEqual(calls[1].args,calls[2].args)
        self.assertIn('continuation=one',calls[2].args[2])

    def test_repeated_or_malformed_cursor_does_not_yield_retryable_failure(self):
        from ytmusicapi import YTMusic
        import test_paging
        fixture=test_paging.WatchPagesTests
        for response in ({},{'continuationContents':{'playlistPanelContinuation':fixture.panel([fixture.track(B)],'one',True)}}):
            api=YTMusic.__new__(YTMusic)
            api._send_request=Mock(side_effect=[fixture.first(fixture.panel([fixture.track(A)],'one',True)),response])
            pages=browsing.dynamic_mix_pages(api,'RDTMAKone',lambda:False)
            next(pages)
            with self.assertRaises((KeyError,RuntimeError)):
                next(pages)


class OnDemandMixControllerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.messages=[];self.first=Event();self.second=Event();self.api=Mock()
        @contextmanager
        def api(**kwargs):
            yield self.api
        self.store=SimpleNamespace(api=api,path=Path(self.temp.name)/'session',cancel_import=lambda:None,logout=lambda:None)
        self.store.has_saved = self.store.path.exists
        def send(event,data):
            self.messages.append((event,data));self.first.set()
            if len(self.messages)>=2:self.second.set()
        self.controller=Controller(send,store=self.store,cache=Path(self.temp.name)/'cache')
        self.reads=[]
        def pages(api,pid,cancelled):
            self.reads.append(1)
            yield {'title':'','songs':[{'videoId':A}], 'more':True,'dynamic':True}
            self.reads.append(2)
            yield {'title':'','songs':[{'videoId':B}], 'more':False,'dynamic':True}
        self.patcher=patch('felismusic.controller.browsing.dynamic_mix_pages',pages)
        self.patcher.start()

    def join(self):
        with self.controller._lock:
            threads=list(self.controller._threads)
        for thread in threads:
            thread.join(2);self.assertFalse(thread.is_alive())

    def tearDown(self):
        self.controller.shutdown();self.join();self.patcher.stop();self.temp.cleanup()

    def load(self):
        self.controller.load_playlist('RDTMAKone',1)
        self.assertTrue(self.first.wait(2))
        self.assertEqual(self.reads,[1])

    def test_no_eager_continuation_then_exact_requested_next_batch(self):
        self.load()
        # The reader is suspended, independent of elapsed network speed.
        self.assertFalse(self.second.wait(0.05))
        self.controller.request_more('playlist',0)
        self.assertFalse(self.second.wait(0.05))
        self.controller.request_more('playlist',1)
        self.assertTrue(self.second.wait(2));self.join()
        self.assertEqual(self.reads,[1,2])
        self.assertEqual([data['request'] for _,data in self.messages],[1,1])
        self.assertFalse(self.controller._browse_next)

    def test_cancel_dormant_stream_wakes_and_closes_without_fetching(self):
        self.load();self.controller.cancel_browse('playlist',1);self.join()
        self.assertEqual(self.reads,[1]);self.assertEqual(len(self.messages),1)
        self.assertFalse(self.controller._browse_next)

    def test_bound_old_mix_survives_new_finite_playlist(self):
        self.load();self.controller.pin_browse('playlist',1)
        def finite(api,pid,cancelled):
            yield {'title':'Finite','songs':[],'more':False}
        with patch('felismusic.controller.browsing.playlist_pages',finite):
            self.controller.load_playlist('PLfinite',2)
            self.assertTrue(self.second.wait(2))
            self.controller.request_more('playlist',1);self.join()
        self.assertEqual(self.reads,[1,2])
        self.assertEqual([data['request'] for _,data in self.messages].count(1),2)

    def test_logout_suppresses_dormant_mix_without_extra_request(self):
        self.load()
        with patch('felismusic.controller.request_reset'):
            self.controller.logout()
        self.join()
        self.assertEqual(self.reads,[1])
        self.assertEqual(self.messages[-1],('signed_out',{}))

    def test_personal_catalog_failure_is_sanitized_without_anonymous_fallback(self):
        self.api.get_history.side_effect=RuntimeError('private URL')
        self.controller._api=Mock(side_effect=AssertionError('No anonymous personal reads'))
        self.controller.load_catalog('history',7);self.assertTrue(self.first.wait(2));self.join()
        self.assertEqual(self.messages,[('catalog_error',{'request':7})])
        self.controller._api.assert_not_called()

    def test_retryable_error_waits_for_explicit_request_and_keeps_reader(self):
        final=Event()
        def pages(api,pid,cancelled):
            yield {'title':'','songs':[{'videoId':A}],'more':True,'dynamic':True}
            yield {'dynamic':True,'more':True,'failed':True,'retryable':True}
            final.set()
            yield {'title':'','songs':[{'videoId':B}],'more':False,'dynamic':True}
        with patch('felismusic.controller.browsing.dynamic_mix_pages',pages):
            self.controller.load_playlist('RDTMAKone',1)
            self.assertTrue(self.first.wait(2))
            self.controller.request_more('playlist',1)
            self.assertTrue(self.second.wait(2))
            self.assertEqual(self.messages[-1][0],'playlist_error')
            self.assertFalse(final.wait(0.05))
            self.controller.request_more('playlist',1)
            self.assertTrue(final.wait(2));self.join()
            self.assertEqual([event for event,_ in self.messages],['playlist_ready','playlist_error','playlist_ready'])
            self.assertFalse(self.controller._browse_next)
