"""Private upload navigation, progressive shelves, finite watch order and actions."""
from contextlib import contextmanager
from pathlib import Path
import sys
import tempfile
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from test_replay import ROOT, qml_function
import test_source_playback as _source_support
sys.path.insert(0,str(ROOT/'python'))
sys.path.insert(0,str(ROOT/'vendor/runtime.zip')+'/python')
from felismusic import browsing, library, searching
from felismusic.controller import Controller

A,B='abcdefghijk','12345678901'
ARTIST=library.UPLOAD_ARTIST+'_a'
ALBUM=library.UPLOAD_ALBUM+'_b'
RADIO='MLPAprivate'


class UploadSectionModels(unittest.TestCase):
    def test_uploaded_songs_progressive_server_order_duplicate_and_private_link_contract(self):
        first={'videoId':A,'title':'First','album':{'id':ALBUM},'artists':[{'id':ARTIST,'name':'Artist'}]}
        pager=Mock();pager.next_page.side_effect=[([first,first],True),([{'videoId':B,'title':'Last'}],False)]
        with patch('felismusic.paging.UploadSongPages',return_value=pager) as factory:
            reader=browsing.catalog_pages(Mock(),'upload_songs',lambda:False,order='z_to_a')
            page=next(reader);self.assertEqual(pager.next_page.call_count,1);self.assertTrue(page['more'])
            self.assertEqual([x['kind'] for x in page['items']],['upload_song','upload_song'])
            self.assertEqual([x['albumId'] for x in page['items']],[ALBUM,ALBUM])
            self.assertFalse(next(reader)['more']);factory.assert_called_once_with(unittest.mock.ANY,order='z_to_a')
    def test_uploaded_collection_types_radio_and_dedup_preserve_private_ids(self):
        for category,ident,kind in [('upload_albums',ALBUM,'upload_album'),('upload_artists',ARTIST,'upload_artist')]:
            pager=Mock();row={'browseId':ident,'title':'Title','artist':'Artist','radioId':RADIO}
            pager.next_page.side_effect=[([row],True),([row],False)]
            with self.subTest(category=category),patch('felismusic.paging.LibraryCollectionPages',return_value=pager) as factory:
                pages=list(browsing.catalog_pages(Mock(),category,lambda:False,order='a_to_z'))
                factory.assert_called_once_with(unittest.mock.ANY,category,order='a_to_z')
                self.assertEqual(pages[0]['items'][0]['kind'],kind);self.assertEqual(pages[1]['items'],[])
                if kind=='upload_artist':self.assertEqual(pages[0]['items'][0]['radioId'],RADIO)
    def test_finite_artist_mix_uses_issued_id_without_shuffle_or_catalog_reseed(self):
        pager=Mock();pager.next_page.side_effect=[([{'videoId':A},{'videoId':A}],True),([{'videoId':B},{'videoId':A}],False)]
        api=Mock()
        with patch('felismusic.paging.WatchPages',return_value=pager) as factory:
            reader=browsing.upload_artist_mix_pages(api,RADIO,ARTIST,'Artist',lambda:False)
            first=next(reader);self.assertEqual(pager.next_page.call_count,1)
            last=next(reader);self.assertFalse(last['more'])
            factory.assert_called_once_with(api,RADIO,shuffle=False,limit=None)
            rows=first['items']+last['items'];self.assertEqual([x['videoId'] for x in rows],[A,A,B,A])
            self.assertTrue(all(x['kind']=='upload_song' and ARTIST in x['artistLinksJson'] for x in rows))
        api.get_watch_playlist.assert_not_called();api.get_artist.assert_not_called()
    def test_empty_initial_mix_is_not_success_and_cancellation_stops_pages(self):
        for raw in ([([],False)],[([],True),([],True),([],True)]):
            pager=Mock();pager.next_page.side_effect=raw
            with patch('felismusic.paging.WatchPages',return_value=pager),self.assertRaises(ValueError):
                list(browsing.upload_artist_mix_pages(Mock(),RADIO,ARTIST,'Artist',lambda:False))
        with patch('felismusic.paging.WatchPages') as factory,self.assertRaises(browsing.BrowseCancelled):
            list(browsing.upload_artist_mix_pages(Mock(),RADIO,ARTIST,'Artist',lambda:True))
        factory.return_value.next_page.assert_not_called()
    def test_upload_sort_rejects_unsupported_order_before_any_request(self):
        api=Mock()
        with self.assertRaises(ValueError):list(browsing.catalog_pages(api,'upload_songs',lambda:False,order='newest'))
        self.assertEqual(api.mock_calls,[])

    def test_artist_card_radio_metadata_avoids_refetching_the_artist_list(self):
        from felismusic.search_details import pages
        api=Mock();api.get_library_upload_artist.return_value=[{'videoId':A,'artists':[{'id':ARTIST,'name':'Artist'}]}]
        result=list(pages(api,'upload_artist',ARTIST,'songs',lambda:False,radio_id=RADIO))[0]
        self.assertEqual(result['audioPlaylistId'],RADIO)
        api.get_library_upload_artists.assert_not_called()



class UploadSectionController(unittest.TestCase):
    def test_finite_uploaded_mix_reader_is_private_pinned_and_cancellable(self):
        with tempfile.TemporaryDirectory() as temp:
            published,release=Event(),Event();events=[];auth=[]
            @contextmanager
            def api(**kwargs):auth.append(kwargs);yield object()
            store=SimpleNamespace(api=api,path=Path(temp)/'session',cancel_import=lambda:None)
            store.has_saved = store.path.exists
            def send(event,data):events.append((event,data));published.set()
            c=Controller(send,store=store,cache=Path(temp)/'cache')
            def pages(*args):
                yield {'items':[{'videoId':A}],'more':True}
                if not release.wait(2):raise AssertionError('gate timed out')
                yield {'items':[{'videoId':B}],'more':False}
            try:
                with patch('felismusic.controller.browsing.upload_artist_mix_pages',pages),patch.object(c,'_api',side_effect=AssertionError('anonymous')):
                    c.load_upload_mix(RADIO,ARTIST,'Artist',4)
                    self.assertTrue(published.wait(2));self.assertIn('upload_mix:4',c._browse_pinned)
                    self.assertEqual(events[0][0],'upload_mix_ready');self.assertEqual(len(auth),1)
                    c.cancel_browse('upload_mix',4);release.set()
                    for thread in list(c._threads):thread.join(2);self.assertFalse(thread.is_alive())
                    self.assertEqual(len(events),1);self.assertFalse(c._browse_pinned)
            finally:release.set();c.shutdown()


class UploadSectionQml(unittest.TestCase):
    run_js=_source_support.SourceQmlTests.run_js
    def functions(self):
        return '\n'.join(qml_function(n) for n in (
            'startUploadArtistMix','applyUploadMix','uploadMixFailed','sourceMatches','bindSource','appendSource',
            'releaseSource','sourceFailed','enqueueSongs'))
    def test_private_mix_keeps_old_audio_until_success_then_appends_occurrences_around_manual_rows(self):
        self.run_js('''
state._sourceLane='';state._sourceRequest=-1;state._playlistRequest=0;
assert.equal(state.startUploadArtistMix('MLPAprivate',ARTIST,'Artist'),true);
assert.equal(state.queueTitle,'Old');assert.equal(state.repeatMode,2);assert.equal(state.hasSource,true);
assert.equal(calls.at(-1)[0],'felismusic.controller.load_upload_mix');
const request=state._mixRequest;
state.applyUploadMix({request,items:[{videoId:'abcdefghijk',kind:'upload_song',title:'First'},
 {videoId:'abcdefghijk',kind:'upload_song',title:'Repeat'}],more:true});
assert.equal(state.radioActive,false);assert.equal(state.shuffleEnabled,false);assert.equal(state.repeatMode,0);
assert.equal(state.sourceLoading,true);assert.equal(state.sourceUploaded,true);assert.equal(started.length,1);
state.enqueueSongs([{videoId:'00000000000',kind:'song',title:'Manual'}],false);
assert.equal(state.sourceLoading,true);assert.equal(state._sourceLane,'upload_mix');
state.applyUploadMix({request,items:[{videoId:'12345678901',kind:'upload_song'},
 {videoId:'abcdefghijk',kind:'upload_song'}],more:false});
assert.deepEqual(rows.map(x=>x.videoId),['abcdefghijk','abcdefghijk','00000000000','12345678901','abcdefghijk']);
assert.equal(state.sourceLoading,false);assert.equal(state.radioActive,false);
'''.replace('ARTIST',repr(ARTIST)),self.functions())
    def test_pending_mix_cancel_and_first_error_preserve_old_queue_and_repeat(self):
        self.run_js('''
state._sourceLane='';state._sourceRequest=-1;
state.canRateSongs=false;assert.equal(state.startUploadArtistMix('MLPAprivate',ARTIST,'Artist'),false);state.canRateSongs=true;
assert.equal(state.startUploadArtistMix('https://wrong',ARTIST,'Artist'),false);
state.startUploadArtistMix('MLPAprivate',ARTIST,'Artist');const old=state._mixRequest;
state.cancelMix();
assert.ok(calls.some(x=>x[0]==='felismusic.controller.cancel_browse' && x[1][0]==='upload_mix' && x[1][1]===old));
state.applyUploadMix({request:old,items:[{videoId:'abcdefghijk'}],more:false});
assert.equal(state.queueTitle,'Old');assert.equal(started.length,0);
state.startUploadArtistMix('MLPAprivate',ARTIST,'Artist');state.uploadMixFailed({request:state._mixRequest});
assert.equal(state.queueTitle,'Old');assert.equal(state.repeatMode,2);assert.equal(state.hasSource,true);
assert.equal(state.mixBusy,false);assert.ok(state.errorMessage.length>0);
'''.replace('ARTIST',repr(ARTIST)),self.functions())
    def test_continuation_failure_keeps_loaded_tracks_and_does_not_start_catalog_radio(self):
        self.run_js('''
state._sourceLane='';state._sourceRequest=-1;
state.startUploadArtistMix('MLPAprivate',ARTIST,'Artist');const request=state._mixRequest;
state.applyUploadMix({request,items:[{videoId:'abcdefghijk',kind:'upload_song'}],more:true});
state.uploadMixFailed({request});assert.equal(rows.length,1);assert.equal(state.sourceLoading,false);
assert.ok(state.sourceMessage.length>0);assert.equal(state.radioActive,false);assert.equal(started.length,1);
'''.replace('ARTIST',repr(ARTIST)),self.functions())
    def test_uploaded_source_navigation_guard_and_section_change(self):
        extra=qml_function('changeUploadSection','qml/pages/CatalogPage.qml')+'\n'+qml_function('startSourcePlayback','qml/pages/ContentPage.qml')
        self.run_js('''
state.backend=state;state.page=state;state.isUploads=true;state.category='upload_songs';state.sortOrder='a_to_z';
let loaded=0;state.reload=()=>loaded++;state.cancelSourcePlayback=()=>{};state.list={positionViewAtBeginning(){}};
state.changeUploadSection('upload_albums');assert.equal(state.category,'upload_albums');assert.equal(state.sortOrder,'recently_added');
assert.equal(loaded,1);state.changeUploadSection('wrong');assert.equal(loaded,1);
state.kind='upload_artist';state.uploadMixReady=true;state.audioPlaylistId='MLPAprivate';state.browseId=ARTIST;state.displayTitle='Artist';
assert.equal(state.startSourcePlayback('mix'),true);assert.equal(state.sourcePlaybackRequest,state._mixRequest);
assert.equal(calls.at(-1)[0],'felismusic.controller.load_upload_mix');
'''.replace('ARTIST',repr(ARTIST)),self.functions()+'\n'+extra)
