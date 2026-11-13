"""Artist failure stage and safe terminal records; no service responses logged."""
import contextlib
import io
import json
import unittest
from unittest.mock import Mock, patch
import test_browsing
from felismusic import artist_diagnostics as diagnostics, browsing


class ArtistDiagnosticsTests(unittest.TestCase):
    def records(self, stream):
        return [(line.split(' ', 3)[2], json.loads(line.split(' ', 3)[3]))
                for line in stream.getvalue().splitlines()]

    def test_get_artist_failure_has_stage_origin_and_no_exception_message(self):
        api=Mock();api.get_artist.side_effect=KeyError('SECRET_COOKIE_OR_RESPONSE')
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream), self.assertRaises(KeyError):
            list(browsing.content_pages(api, 'artist', 'UCtest', 'songs', lambda: False))
        records=dict(self.records(stream))
        self.assertIn('artist.failed',records)
        self.assertNotIn('songs.page.begin',records)
        self.assertEqual(records['artist.failed']['error_type'],'KeyError')
        self.assertIn('origin',records['artist.failed'])
        self.assertNotIn('SECRET_COOKIE_OR_RESPONSE', stream.getvalue())

    def test_metadata_failure_is_distinct_from_service_read(self):
        api=Mock();api.get_artist.return_value={}
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream), patch.object(browsing,'artist_metadata',side_effect=TypeError('secret')), self.assertRaises(TypeError):
            list(browsing.content_pages(api,'artist','UCtest','songs',lambda:False))
        records=dict(self.records(stream))
        self.assertIn('artist.ready',records)
        self.assertIn('metadata.failed',records)
        self.assertNotIn('artist.failed',records)

    def test_continuation_failure_keeps_first_batch_and_identifies_page(self):
        api=Mock();api.get_artist.return_value={'name':'Test','songs':{'browseId':'PLtest'}}
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream), patch('felismusic.paging.PlaylistPages') as factory:
            factory.return_value.next_page.side_effect=[([{'videoId':test_browsing.A,'title':'One'}],True),RuntimeError('private response')]
            pages=browsing.content_pages(api,'artist','UCtest','songs',lambda:False)
            first=next(pages)
            self.assertEqual(first['items'][0]['title'],'One')
            self.assertTrue(first['more'])
            with self.assertRaises(RuntimeError):next(pages)
        records=dict(self.records(stream))
        self.assertEqual(records['songs.batch']['count'],1)
        self.assertEqual(records['songs.page.failed']['page'],2)
        self.assertIn('metadata.ready',records)
        self.assertNotIn('private response',stream.getvalue())

    def test_cancellation_is_not_failure_and_fields_are_filtered(self):
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream):
            with self.assertRaises(browsing.BrowseCancelled):
                with diagnostics.stage('content',artist_id='UCtest',section='songs'):
                    raise browsing.BrowseCancelled()
            diagnostics.record('probe',artist_id='https://private.invalid/?cookie=secret',
                               section='songs',response='SECRET',count=3,more=True)
        records=dict(self.records(stream))
        self.assertIn('content.cancelled',records)
        self.assertNotIn('content.failed',records)
        self.assertEqual(records['probe'],{'section':'songs','count':3,'more':True})
        self.assertNotIn('secret',stream.getvalue())

    def test_non_artist_reads_produce_no_artist_diagnostics(self):
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream), patch.object(browsing,'_content_pages',return_value=iter([{'items':[],'more':False}])):
            self.assertEqual(len(list(browsing.content_pages(Mock(),'album','MPREtest','songs',lambda:False))),1)
        self.assertEqual(stream.getvalue(),'')

    def test_session_failure_is_logged_before_artist_call_and_ui_error_is_preserved(self):
        import tempfile
        from pathlib import Path
        from felismusic.controller import Controller
        @contextlib.contextmanager
        def unavailable(**kwargs):
            raise RuntimeError('SECRET_SESSION')
            yield
        stream=io.StringIO()
        with tempfile.TemporaryDirectory() as directory:
            controller=Controller(Mock(),cache=Path(directory))
            controller._start=lambda key,work:work(1)
            controller._api=unavailable
            controller._emit=Mock()
            with contextlib.redirect_stderr(stream):
                controller.load_content('artist','UCtest','songs',42)
            controller._emit.assert_called_once_with('content:42',1,'content_error',{'request':42})
        records=dict(self.records(stream))
        self.assertIn('request.failed',records)
        self.assertNotIn('artist.begin',records)
        self.assertNotIn('SECRET_SESSION',stream.getvalue())

    def test_real_nav_reports_expected_key_path_and_caller_without_response(self):
        from ytmusicapi.navigation import nav
        api=Mock()
        def parse_artist(artist_id):
            return nav({'contents': {'private': 'SECRET_RESPONSE'}},
                       ['contents','singleColumnBrowseResultsRenderer','tabs',0])
        api.get_artist.side_effect=parse_artist
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream), self.assertRaises(KeyError):
            list(browsing.content_pages(api,'artist','UCtest','songs',lambda:False))
        failure=dict(self.records(stream))['artist.failed']
        self.assertEqual(failure['missing_key'],'singleColumnBrowseResultsRenderer')
        self.assertEqual(failure['lookup_path'],['contents','singleColumnBrowseResultsRenderer','tabs',0])
        self.assertIn('parse_artist:',failure['caller'])
        self.assertNotIn('SECRET_RESPONSE',stream.getvalue())
        self.assertNotIn('private',stream.getvalue())

    def test_lookup_diagnostic_rejects_payload_shaped_values(self):
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream):
            diagnostics.record('probe',lookup_path=['contents','https://secret.invalid'],
                               missing_key='secret cookie',caller='bad location /secret')
        self.assertEqual(dict(self.records(stream))['probe'],{})

    def test_upload_artist_api_failure_reports_exact_navigation_path(self):
        from ytmusicapi.navigation import nav
        from felismusic import search_details, library
        artist=library.UPLOAD_ARTIST+'_test'
        api=Mock()
        def read_artist(*args,**kwargs):
            return nav({'contents':{}},['contents','singleColumnBrowseResultsRenderer'])
        api.get_library_upload_artist.side_effect=read_artist
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream),self.assertRaises(KeyError):
            list(search_details.pages(api,'upload_artist',artist,'songs',lambda:False))
        failure=dict(self.records(stream))['upload.artist.failed']
        self.assertEqual(failure['lookup_path'],['contents','singleColumnBrowseResultsRenderer'])
        self.assertEqual(failure['missing_key'],'singleColumnBrowseResultsRenderer')
        self.assertNotIn('upload.normalize.begin',dict(self.records(stream)))

    def test_upload_optional_radio_failure_keeps_songs_and_normalization_is_distinct(self):
        from felismusic import search_details, library
        artist=library.UPLOAD_ARTIST+'_test'
        api=Mock();api.get_library_upload_artist.return_value=[{'videoId':test_browsing.A,'title':'One'}]
        api.get_library_upload_artists.side_effect=RuntimeError('SECRET_OPTIONAL_METADATA')
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream):
            result=list(search_details.pages(api,'upload_artist',artist,'songs',lambda:False))[0]
        self.assertEqual(result['items'][0]['title'],'One')
        self.assertEqual(result['items'][0]['kind'],'upload_song')
        records=dict(self.records(stream))
        self.assertIn('upload.radio.failed',records)
        self.assertIn('upload.normalize.ready',records)
        self.assertIn('upload.sort.ready',records)
        self.assertEqual(records['upload.batch']['count'],1)
        self.assertNotIn('SECRET_OPTIONAL_METADATA',stream.getvalue())
        api.get_library_upload_artist.return_value=[None]
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream),self.assertRaises(AttributeError):
            list(search_details.pages(api,'upload_artist',artist,'songs',lambda:False))
        records=dict(self.records(stream))
        self.assertIn('upload.artist.ready',records)
        self.assertIn('upload.normalize.failed',records)

    def test_upload_controller_enables_request_diagnostics_and_keeps_private_session(self):
        from felismusic.controller import Controller
        controller=Controller.__new__(Controller)
        controller._start_browse=Mock()
        controller.load_content('upload_artist','FEmusic_library_privately_owned_artist_test','songs',12)
        args,kwargs=controller._start_browse.call_args
        self.assertTrue(kwargs['personal'])
        self.assertEqual(kwargs['diagnostic']['kind'],'upload_artist')
        self.assertEqual(args[:2],('content',12))
