"""Cast transport and handoff races, without contacting any receiver."""
from pathlib import Path
from threading import Event
from time import monotonic, sleep
from types import SimpleNamespace as NS
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from felismusic.cast import CastManager
from felismusic.cast_transport import CastController
from felismusic.cast_discovery import device_rows
from felismusic.audio import PreparedAudio, PreparationCancelled
from felismusic.direct_audio import DirectCastURL

SONG = dict(videoId='ojvldIzbaMo', title='Title', subtitle='Artist', thumbnail='https://art.invalid/a')


class Receiver:
    def __init__(self, name, events, kind='audio'):
        self.name = name
        self.events = events
        self.cast_info = NS(friendly_name=name, cast_type=kind)
        self.status = NS(volume_level=.4, volume_muted=False)
        self.media_controller = Media(self)
        self.closed = False
    def wait(self, timeout): pass
    def register_connection_listener(self, listener):
        self.listener = listener
        listener.new_connection_status(NS(status='CONNECTED'))
    def disconnect(self, timeout=1): self.closed = True
    def set_volume(self, value): self.status.volume_level = value
    def set_volume_muted(self, value): self.status.volume_muted = value


class Media:
    def __init__(self, receiver):
        self.receiver = receiver
        self.status = NS(content_id=None, media_session_id=None, player_state='IDLE', idle_reason=None,
                         current_time=0, adjusted_current_time=0, duration=180)
        self.fail_load = False
        self.fail_stop = False
        self.block = None
    def play_media(self, url, mime, **kwargs):
        self.receiver.events.append((self.receiver.name, 'load', url, kwargs))
        if self.block: self.block.wait(3)
        if self.fail_load:
            kwargs['callback_function'](False, {'type': 'LOAD_FAILED'})
            return
        self.status.content_id = url
        self.status.media_session_id = 1
        self.status.player_state = 'PLAYING' if kwargs['autoplay'] else 'PAUSED'
        self.status.adjusted_current_time = kwargs['current_time']
        kwargs['callback_function'](True, {'type': 'MEDIA_STATUS'})
    def stop(self, **kwargs):
        self.receiver.events.append((self.receiver.name, 'stop'))
        if self.fail_stop: raise RuntimeError('private')
        self.status.player_state = 'IDLE'
        self.status.media_session_id = None
        self.status.idle_reason = 'CANCELLED'
    def pause(self): self.status.player_state = 'PAUSED'
    def play(self): self.status.player_state = 'PLAYING'
    def seek(self, position, **kwargs): self.status.adjusted_current_time = position
    def launch(self, **kwargs):
        self.receiver.events.append((self.receiver.name, 'launch'))
        kwargs['callback_function'](True, {})


class Discovery:
    def __init__(self, callback, receivers): self.callback = callback; self.receivers = receivers
    def start(self): pass
    def close(self): pass
    def refresh(self): self.callback([], False)
    def resolve(self, device_id): return self.receivers[device_id]


class CastTests(unittest.TestCase):
    def setUp(self):
        self.events = []; self.updates = []; self.gates = []
        self.a = Receiver('A', self.events)
        self.b = Receiver('B', self.events)
        self.resolve = Mock(side_effect=lambda vid, cancelled: ('https://audio.invalid/'+vid, 'audio/mp4'))
        self.manager = CastManager(lambda *args: self.updates.append(args), self.resolve, None,
            discovery_factory=lambda cb: Discovery(cb, {'a': self.a, 'b': self.b}))
    def tearDown(self):
        for gate in self.gates: gate.set()
        self.manager.close()
        self.manager.io.shutdown(wait=True)
    def until(self, condition):
        deadline = monotonic()+3
        while not condition() and monotonic()<deadline: sleep(.01)
        self.assertTrue(condition(), self.updates)
    def received(self, name, request=None):
        return [data for event, data in self.updates if event == name and (request is None or data.get('request') == request)]
    def select(self, device='a', request=1, active=True, paused=False):
        self.manager.select(device, SONG, request)
        self.until(lambda: self.received('cast_candidate', request))
        self.manager.commit(request, 42000, paused, active, 7)
        self.until(lambda: self.received('output_selected', request) or self.received('output_error', request))
    def flush(self): self.manager.io.submit(lambda: None).result(timeout=3)

    def test_handoff_preserves_position_pause_and_metadata(self):
        self.select(paused=True)
        self.assertEqual(self.manager.snapshot()['position'], 42000)
        self.assertEqual(self.manager.snapshot()['state'], 'PAUSED')
        load = next(e for e in self.events if e[1] == 'load')
        self.assertEqual(load[3]['title'], 'Title')
        self.assertEqual(load[3]['metadata']['artist'], 'Artist')
        self.assertEqual(load[3]['thumb'], SONG['thumbnail'])

    def test_idle_selection_does_not_start_audio(self):
        self.select(active=False)
        self.assertFalse(self.manager.snapshot()['hasSource'])
        self.assertFalse([e for e in self.events if e[1] == 'load'])

    def test_group_stops_before_independent_member_launch_and_load(self):
        self.a.cast_info.cast_type = 'group'
        self.select()
        self.events.clear()
        self.select('b', 2, paused=True)
        self.assertEqual([(e[0],e[1]) for e in self.events], [('A','stop'),('B','launch'),('B','load')])
        self.assertTrue(self.a.closed)

    def test_failed_target_load_stops_target_before_source_recovery(self):
        self.select(); self.events.clear(); self.b.media_controller.fail_load = True
        self.b.media_controller.status.media_session_id = 9
        self.select('b', 2)
        self.assertIs(self.manager.output.cast, self.a)
        self.assertTrue(self.received('output_error', 2)[-1]['recovered'])
        self.assertLess(self.events.index(('B','stop')), next(i for i,e in enumerate(self.events) if e[:2]==('A','load')))
        self.assertTrue(self.b.closed)

    def test_unconfirmed_target_stop_never_restarts_source_in_parallel(self):
        self.select(); self.events.clear()
        self.b.media_controller.fail_load = True
        self.b.media_controller.status.media_session_id = 9
        self.b.media_controller.fail_stop = True
        self.select('b', 2)
        self.assertFalse(self.received('output_error', 2)[-1]['recovered'])
        self.assertFalse([e for e in self.events if e[:2]==('A','load')])

    def test_failed_source_stop_never_loads_target(self):
        self.select(); self.a.media_controller.fail_stop=True
        self.select('b', 2)
        self.assertFalse([e for e in self.events if e[:2]==('B','load')])

    def test_stop_during_url_preparation_rejects_late_candidate(self):
        gate=Event(); entered=Event(); self.gates.append(gate)
        def resolve(*args): entered.set();gate.wait(3);return 'https://audio.invalid/a','audio/mp4'
        self.resolve.side_effect=resolve
        self.manager.select('a', SONG, 1); self.assertTrue(entered.wait(2))
        self.manager.stop(); gate.set()
        self.until(lambda:self.a.closed)
        self.assertFalse(self.received('cast_candidate'))
        self.assertIsNone(self.manager.output)

    def test_stop_during_load_never_adopts_target(self):
        gate=Event();self.gates.append(gate);self.a.media_controller.block=gate
        self.manager.select('a', SONG, 1)
        self.until(lambda:self.received('cast_candidate'))
        self.manager.commit(1,0,False,True,7)
        self.until(lambda:bool(self.events))
        self.manager.stop();gate.set();self.flush()
        self.assertIsNone(self.manager.output)
        self.assertFalse(self.received('output_selected'))
        self.assertTrue(self.a.closed)
        self.assertEqual(self.a.media_controller.status.player_state,'IDLE')

    def test_play_stop_seek_volume_and_mute(self):
        self.select()
        self.manager.command('pause');self.flush()
        self.assertEqual(self.manager.snapshot()['state'],'PAUSED')
        self.manager.command('seek',12345)
        self.manager.command('volume',2)
        self.manager.command('mute',True);self.flush()
        status=self.manager.snapshot()
        self.assertEqual(status['position'],12345)
        self.assertEqual(status['volume'],1)
        self.assertTrue(status['muted'])
        self.manager.stop();self.flush()
        self.assertFalse(self.manager.snapshot()['hasSource'])
        self.assertTrue(self.manager.active)

    def test_stop_invalidates_queued_commands(self):
        self.select();gate=Event();self.gates.append(gate)
        self.manager.io.submit(lambda:gate.wait(3))
        self.manager.command('volume',.9);self.manager.command('play')
        self.manager.stop();gate.set();self.flush()
        self.assertEqual(self.a.status.volume_level,.4)
        self.assertEqual(self.manager.snapshot()['state'],'IDLE')

    def test_prefetched_stream_is_reused(self):
        self.manager.prefetch(SONG['videoId'])
        self.until(lambda:SONG['videoId'] in self.manager.cache)
        self.select()
        self.assertEqual(self.resolve.call_count,1)

    def test_receiver_loss_latches_and_never_starts_local(self):
        self.select()
        self.a.listener.new_connection_status(NS(status='LOST'))
        self.until(lambda:self.received('cast_lost'))
        self.assertTrue(self.manager.active)
        self.assertFalse(self.received('local_candidate'))
        self.a.listener.new_connection_status(NS(status='CONNECTED'))
        with self.assertRaises(RuntimeError):self.manager.snapshot()

    def test_finished_event_is_once_and_matches_loaded_url(self):
        self.select()
        status=self.a.media_controller.status
        status.player_state='IDLE';status.idle_reason='FINISHED';status.content_id='unrelated'
        self.assertFalse(self.manager.snapshot()['finished'])
        status.content_id=self.manager.url
        self.until(lambda:self.received('cast_ended'))
        sleep(.6)
        self.assertEqual(len(self.received('cast_ended')),1)

    def test_return_prepares_before_pausing_then_transfers_ownership(self):
        self.select()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'track.m4a';path.write_bytes(b'audio')
            def prepare(cancelled):
                self.assertEqual(self.a.media_controller.status.player_state,'PLAYING')
                return PreparedAudio(path,'test')
            self.manager.return_local(2,prepare)
            self.until(lambda:self.received('local_candidate',2))
            result=self.received('local_candidate',2)[-1]
            self.assertEqual(result['position'],42000)
            self.assertFalse(result['paused'])
            self.assertEqual(self.a.media_controller.status.player_state,'PAUSED')
            self.manager.local_ready(2)
            self.until(lambda:self.a.closed)
            self.assertFalse(self.manager.active)
            self.assertTrue(path.exists())

    def test_local_preparation_failure_keeps_cast_playing(self):
        self.select()
        def failed(cancelled):raise RuntimeError('private URL')
        self.manager.return_local(2,failed)
        self.until(lambda:self.received('output_error',2))
        self.assertEqual(self.a.media_controller.status.player_state,'PLAYING')
        self.assertNotIn('private',repr(self.updates))

    def test_cancelled_return_deletes_late_local_file(self):
        self.select();gate=Event();entered=Event();self.gates.append(gate)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'track.m4a';path.write_bytes(b'audio')
            def prepare(cancelled):entered.set();gate.wait(3);return PreparedAudio(path,'test')
            self.manager.return_local(2,prepare);self.assertTrue(entered.wait(2))
            self.manager.stop();gate.set()
            self.until(lambda:not path.exists())
            self.assertFalse(self.received('local_candidate'))

    def test_empty_cast_can_return_without_resolving_track(self):
        self.manager.select('a',{},1)
        self.until(lambda:self.received('cast_candidate',1))
        self.manager.commit(1,0,False,False,0)
        self.until(lambda:self.received('output_selected',1))
        self.manager.return_local(2,None)
        self.assertTrue(self.received('local_selected',2))
        self.assertFalse(self.manager.active)
        self.resolve.assert_not_called()

    def test_local_decoder_failure_resumes_previous_cast(self):
        self.select()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'track.m4a';path.write_bytes(b'audio')
            self.manager.return_local(2,lambda cancelled:PreparedAudio(path,'test'))
            self.until(lambda:self.received('local_candidate',2))
            self.manager.abort(2);self.flush()
            self.assertEqual(self.a.media_controller.status.player_state,'PLAYING')
            self.assertTrue(self.manager.active)

    def test_lost_receiver_return_keeps_local_candidate_paused(self):
        self.select()
        self.manager.last_status=self.manager.snapshot()
        self.manager.lost=True
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"track.m4a";path.write_bytes(b"audio")
            self.manager.return_local(2,lambda cancelled:PreparedAudio(path,"test"))
            self.until(lambda:self.received("local_candidate",2))
            result=self.received("local_candidate",2)[-1]
            self.assertFalse(result["active"])
            self.assertTrue(result["paused"])
            self.assertEqual(result["position"],42000)

    def test_shutdown_waits_for_late_load_before_stopping_receiver(self):
        self.select();gate=Event();self.gates.append(gate)
        self.a.media_controller.block=gate;self.events.clear()
        self.manager.play(dict(SONG,videoId="aaaaaaaaaaa"),8)
        self.until(lambda:any(e[1]=="load" for e in self.events))
        self.manager.close();gate.set();self.manager.io.shutdown(wait=True)
        self.assertEqual(self.a.media_controller.status.player_state,"IDLE")
        self.assertTrue(self.a.closed)
        self.assertFalse(self.received("cast_play_ready",8))

    def test_late_old_poll_failure_cannot_disconnect_new_output(self):
        self.select();gate=Event();entered=Event();self.gates.append(gate)
        original=self.manager.snapshot
        def snapshot():
            if self.manager.output.cast is self.a:
                entered.set();gate.wait(3);raise RuntimeError("old connection")
            return original()
        self.manager.snapshot=snapshot
        self.assertTrue(entered.wait(2))
        self.select("b",2)
        gate.set()
        self.until(lambda:any(data.get("deviceId")=="b" for data in self.received("cast_status")))
        self.assertFalse(self.manager.lost)
        self.assertFalse(self.received("cast_lost"))

    def test_direct_failure_can_handoff_using_ytdlp_on_another_https_cdn(self):
        from felismusic.audio import resolve_stream
        from felismusic.direct_audio import DirectAudioError
        url='https://media.example.invalid/audio?token=PRIVATE_TOKEN'
        class Downloader:
            def __init__(self,options):pass
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def extract_info(self,*args,**kwargs):return {'url':url,'ext':'m4a'}
        self.manager.resolve=lambda vid,cancelled:resolve_stream(vid,cancelled=cancelled)
        import types
        with patch('felismusic.direct_audio.resolve_cast_url',side_effect=DirectAudioError('No plain audio URLs')), \
             patch.dict(sys.modules,{'yt_dlp':types.SimpleNamespace(YoutubeDL=Downloader)}):
            self.manager.select('a',SONG,1)
            self.until(lambda:self.received('cast_candidate',1) or self.received('output_error',1))
            self.assertTrue(self.received('cast_candidate',1),'Fallback URL must not be rejected solely by its CDN hostname')
            self.manager.commit(1,42000,True,True,7)
            self.until(lambda:self.received('output_selected',1) or self.received('output_error',1))
        self.assertTrue(self.received('output_selected',1))
        self.assertEqual(self.manager.url,url)
        self.assertEqual(self.manager.snapshot()['state'],'PAUSED')
        self.assertEqual(self.manager.snapshot()['position'],42000)

    def test_idle_selected_cast_can_start_new_playlist_with_fallback_cdn(self):
        from felismusic.audio import resolve_stream
        from felismusic.direct_audio import DirectAudioError
        import types
        self.select()
        selected=self.manager.output
        self.manager.stop();self.flush()  # End-of-queue Stop retains receiver.
        self.assertTrue(self.manager.active)
        url='https://media.example.invalid/next?signature=PRIVATE_TOKEN'
        class Downloader:
            def __init__(self,options):pass
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def extract_info(self,*args,**kwargs):return {'url':url,'ext':'m4a'}
        self.manager.resolve=lambda vid,cancelled:resolve_stream(vid,cancelled=cancelled)
        with patch('felismusic.direct_audio.resolve_cast_url',side_effect=DirectAudioError('No plain audio URLs')), \
             patch.dict(sys.modules,{'yt_dlp':types.SimpleNamespace(YoutubeDL=Downloader)}):
            self.manager.play(dict(SONG,videoId='bbbbbbbbbbb'),8)
            self.until(lambda:self.received('cast_play_ready',8) or self.received('cast_play_error',8))
        self.assertTrue(self.received('cast_play_ready',8))
        self.assertIs(self.manager.output,selected)
        self.assertEqual(self.manager.url,url)
        self.assertEqual(self.manager.snapshot()['state'],'PLAYING')
        self.assertEqual(self.manager.snapshot()['position'],0)
        self.assertFalse(self.a.closed)


class TransportTests(unittest.TestCase):
    def test_rejected_direct_url_uses_fallback_and_exposes_actual_url(self):
        receiver=Receiver('A',[])
        media=receiver.media_controller
        original=media.play_media
        def load(url,mime,**kwargs):
            if isinstance(url,DirectCastURL):kwargs['callback_function'](False,{'type':'LOAD_FAILED'})
            else:original(url,mime,**kwargs)
        media.play_media=load
        fallback=Mock(return_value=('https://fallback.invalid/a','audio/mp4'))
        transport=CastController(media,fallback=fallback)
        transport.play_media_at(DirectCastURL('https://direct.invalid/a',SONG['videoId']),'audio/mp4',position=42,paused=True)
        transport.block_until_active(timeout=.5)
        self.assertEqual(transport.pending[2],'https://fallback.invalid/a')
        self.assertEqual(media.status.player_state,'PAUSED')
        self.assertEqual(media.status.adjusted_current_time,42)
        fallback.assert_called_once_with(SONG['videoId'])

    def test_cancellation_never_loads_fallback(self):
        receiver=Receiver('A',[]);fallback=Mock()
        transport=CastController(receiver.media_controller,fallback=fallback)
        transport.play_media_at(DirectCastURL('https://direct.invalid/a',SONG['videoId']),'audio/mp4')
        with self.assertRaises(PreparationCancelled):transport.block_until_active(cancelled=lambda:True)
        fallback.assert_not_called()

    def test_discovery_filters_speakers_groups_and_keeps_duplicate_names(self):
        rows=device_rows([NS(uuid=key,friendly_name='Same',cast_type=kind) for key,kind in [('b','group'),('a','audio'),('c','cast')]])
        self.assertEqual([r['id'] for r in rows],['a','b'])

    def test_diagnostic_records_state_without_stream_or_track_secrets(self):
        import io
        from contextlib import redirect_stderr
        receiver=Receiver('Private receiver',[])
        transport=CastController(receiver.media_controller)
        captured=io.StringIO()
        with redirect_stderr(captured):
            transport.play_media_at('https://secret.invalid/media?token=private','audio/mp4',title='Private title')
            transport.block_until_active(timeout=.5)
        log=captured.getvalue()
        self.assertIn('load.confirmed',log)
        self.assertIn('"content_matches": true',log)
        self.assertNotIn('secret.invalid',log)
        self.assertNotIn('token',log)
        self.assertNotIn('Private',log)

    def test_diagnostic_value_error_reports_source_not_secret_message(self):
        import io
        from contextlib import redirect_stderr
        from felismusic.cast_diagnostics import record_failure
        def rejected():raise ValueError('https://private.invalid/?token=PRIVATE_TOKEN')
        captured=io.StringIO()
        with redirect_stderr(captured):
            try:rejected()
            except ValueError as error:record_failure('stream.failed',error)
        log=captured.getvalue()
        self.assertIn('"error_type": "ValueError"',log)
        self.assertIn('test_cast.rejected:',log)
        self.assertNotIn('PRIVATE_TOKEN',log)
        self.assertNotIn('private.invalid',log)
