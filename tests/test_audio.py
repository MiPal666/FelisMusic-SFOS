"""Cancellation must stop work and clean files, including wrapped yt-dlp errors."""

from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from felismusic import audio


class AudioTests(unittest.TestCase):
    def test_direct_success_skips_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "track.m4a"
            path.write_bytes(b"audio")
            with patch.object(audio, "download_audio", return_value=str(path)), patch.dict(sys.modules, {"yt_dlp": None}):
                result = audio.prepare_audio("ojvldIzbaMo", directory)
            self.assertEqual(result.method, "direct")
            self.assertEqual(result.path.read_bytes(), b"audio")
            self.assertTrue(result.uri.startswith("file://"))

    def test_cancelled_request_never_starts_direct(self):
        with patch.object(audio, "download_audio") as direct:
            with self.assertRaises(audio.PreparationCancelled):
                audio.prepare_audio("ojvldIzbaMo", ".", cancelled=lambda: True)
        direct.assert_not_called()

    def test_cancellation_after_direct_return_removes_file(self):
        cancelled = False
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "track.m4a"
            def direct(*args, **kwargs):
                nonlocal cancelled
                path.write_bytes(b"audio")
                cancelled = True
                return str(path)
            with patch.object(audio, "download_audio", side_effect=direct), patch.dict(sys.modules, {"yt_dlp": None}):
                with self.assertRaises(audio.PreparationCancelled):
                    audio.prepare_audio("ojvldIzbaMo", directory, cancelled=lambda: cancelled)
            self.assertFalse(list(Path(directory).iterdir()))

    def test_direct_cancellation_does_not_start_fallback(self):
        with patch.object(audio, "download_audio", side_effect=audio.PreparationCancelled), patch.dict(sys.modules, {"yt_dlp": None}):
            with tempfile.TemporaryDirectory() as directory:
                with self.assertRaises(audio.PreparationCancelled):
                    audio.prepare_audio("ojvldIzbaMo", directory)

    def fallback(self, action):
        class Downloader:
            def __init__(self, options):
                self.options = options
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def extract_info(self, *args, **kwargs):
                path = Path(self.options["outtmpl"].replace("%(ext)s", "m4a"))
                path.write_bytes(b"fallback audio")
                action(self.options)
                return {"requested_downloads": [{"filepath": str(path)}]}
        return patch.dict(sys.modules, {"yt_dlp": types.SimpleNamespace(YoutubeDL=Downloader)})

    def test_fallback_publishes_complete_file_and_forwards_auth(self):
        def check_options(options):
            self.assertEqual(options["cookiefile"], "/unused/cookies.txt")
            self.assertEqual(options["http_headers"], {"X-Test": "test"})
            self.assertEqual(options["js_runtimes"], {"deno": {"path": "/unused/deno"}})
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(audio, "download_audio", side_effect=RuntimeError), self.fallback(check_options):
                result = audio.prepare_audio("ojvldIzbaMo", directory,
                    cookie_file="/unused/cookies.txt", auth_headers={"X-Test": "test"}, deno_path="/unused/deno")
            self.assertEqual(result.method, "yt-dlp")
            self.assertEqual(result.path.read_bytes(), b"fallback audio")
            self.assertEqual(list(Path(directory).iterdir()), [result.path])

    def test_wrapped_fallback_cancellation_removes_fragments(self):
        cancelled = False
        def interrupt(options):
            nonlocal cancelled
            cancelled = True
            Path(options["outtmpl"].replace("%(ext)s", "webm.part")).write_bytes(b"partial")
            raise RuntimeError("Downloader wrapped cancellation")
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(audio, "download_audio", side_effect=RuntimeError), self.fallback(interrupt):
                with self.assertRaises(audio.PreparationCancelled):
                    audio.prepare_audio("ojvldIzbaMo", directory, cancelled=lambda: cancelled)
            self.assertFalse(list(Path(directory).iterdir()))


if __name__ == "__main__":
    unittest.main()


class CastStreamTests(unittest.TestCase):
    def test_direct_cast_url_is_preserved_for_receiver_fallback(self):
        from felismusic.direct_audio import DirectCastURL
        url=DirectCastURL('https://r.googlevideo.com/a','ojvldIzbaMo')
        with patch('felismusic.direct_audio.resolve_cast_url',return_value=url),patch.dict(sys.modules,{'yt_dlp':None}):
            result=audio.resolve_stream('ojvldIzbaMo')
        self.assertIs(result[0],url)

    def test_authenticated_url_fallback_never_downloads_audio(self):
        seen={}
        class Downloader:
            def __init__(self,options):seen['options']=options
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def extract_info(self,url,download):
                seen['download']=download
                return {'url':'https://r.googlevideo.com/a','ext':'webm'}
        with patch.dict(sys.modules,{'yt_dlp':types.SimpleNamespace(YoutubeDL=Downloader)}):
            result=audio.resolve_stream('ojvldIzbaMo',direct=False,cookie_file='/private/cookies',auth_headers={'Authorization':'private'},deno_path='/runtime/deno')
        self.assertEqual(result,('https://r.googlevideo.com/a','audio/webm'))
        self.assertFalse(seen['download'])
        self.assertEqual(seen['options']['cookiefile'],'/private/cookies')
        self.assertEqual(seen['options']['http_headers'],{'Authorization':'private'})

    def test_cancelled_cast_request_does_not_resolve_or_fallback(self):
        with patch('felismusic.direct_audio.resolve_cast_url') as resolve,patch.dict(sys.modules,{'yt_dlp':None}):
            with self.assertRaises(audio.PreparationCancelled):audio.resolve_stream('ojvldIzbaMo',cancelled=lambda:True)
        resolve.assert_not_called()

    def test_stream_validation_identifies_reason_without_url_in_error(self):
        cases=[('', 'missing_stream_url'),
               ('https://[broken/private-token', 'invalid_stream_url'),
               ('http://r.googlevideo.com/private-token', 'unsupported_stream_scheme'),
               ('https:///private-token', 'invalid_stream_url'),
               ('https://user:private-token@media.example.invalid/audio', 'invalid_stream_url'),
               ('https://media.example.invalid:bad/private-token', 'invalid_stream_url'),
               ('https://media.example.invalid/audio?token=private-token\n', 'invalid_stream_url')]
        for url,reason in cases:
            class Downloader:
                def __init__(self,options):pass
                def __enter__(self):return self
                def __exit__(self,*args):pass
                def extract_info(self,*args,**kwargs):return {'url':url,'ext':'m4a'}
            with self.subTest(reason=reason),patch.dict(sys.modules,{'yt_dlp':types.SimpleNamespace(YoutubeDL=Downloader)}):
                with self.assertRaises(audio.StreamResolutionError) as caught:
                    audio.resolve_stream('ojvldIzbaMo',direct=False)
                self.assertEqual(caught.exception.reason,reason)
                self.assertNotIn('private-token',str(caught.exception))

    def test_invalid_cast_id_is_distinct_from_a_url_validation_failure(self):
        with patch('felismusic.direct_audio.resolve_cast_url') as resolver:
            with self.assertRaises(audio.StreamResolutionError) as caught:
                audio.resolve_stream('invalid')
        self.assertEqual(caught.exception.reason,'invalid_video_id')
        resolver.assert_not_called()

    def test_ytdlp_fallback_preserves_signed_https_url_on_another_cdn(self):
        import io
        from contextlib import redirect_stderr
        from felismusic.direct_audio import DirectAudioError
        url='https://media.example.invalid/audio?signature=PRIVATE_TOKEN&expires=123'
        seen={}
        class Downloader:
            def __init__(self,options):seen['options']=options
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def extract_info(self,source,download):
                seen['download']=download
                return {'url':url,'ext':'m4a'}
        output=io.StringIO()
        with patch('felismusic.direct_audio.resolve_cast_url',side_effect=DirectAudioError('No plain audio URLs')), \
             patch.dict(sys.modules,{'yt_dlp':types.SimpleNamespace(YoutubeDL=Downloader)}),redirect_stderr(output):
            result=audio.resolve_stream('ojvldIzbaMo',cookie_file='/private/cookies',auth_headers={'User-Agent':'test'})
        self.assertEqual(result,(url,'audio/mp4'))
        self.assertFalse(seen['download'])
        self.assertEqual(seen['options']['cookiefile'],'/private/cookies')
        self.assertNotIn('PRIVATE_TOKEN',output.getvalue())
        self.assertNotIn('media.example.invalid',output.getvalue())
