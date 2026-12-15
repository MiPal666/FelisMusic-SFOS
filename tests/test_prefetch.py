"""Prefetch file ownership, in-flight handoff and cancellation regressions."""
from contextlib import contextmanager
from pathlib import Path
import sys
import tempfile
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from felismusic.audio import PreparedAudio
from felismusic.controller import Controller

A, B, C = 'ojvldIzbaMo', 'abcdefghijk', '12345678901'


class PrefetchTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.messages, self.calls = [], []
        self.started, self.gate, self.ready = Event(), Event(), Event()
        self.store = SimpleNamespace(path=self.root/'session.json',
                                     cancel_import=Mock(), logout=Mock())
        self.store.has_saved = self.store.path.exists
        def send(event, data):
            self.messages.append((event,data))
            if event == 'audio_ready':
                self.ready.set()
        self.controller = Controller(send, store=self.store, cache=self.root/'cache',
                                     prepare=self.prepare)

    def prepare(self, video_id, directory, **kwargs):
        self.calls.append((video_id, kwargs))
        path = directory / ('test-%s-%s.m4a' % (video_id, len(self.calls)))
        path.write_bytes(b'complete audio')
        return PreparedAudio(path,'direct')

    def delayed(self, video_id, directory, **kwargs):
        self.started.set()
        if not self.gate.wait(3):
            raise RuntimeError('Test gate timed out')
        # Deliberately ignores cancellation: controller must still clean a late result.
        return self.prepare(video_id,directory,**kwargs)

    def join(self):
        with self.controller._lock:
            threads=list(self.controller._threads)
        for thread in threads:
            thread.join(3)
            self.assertFalse(thread.is_alive())

    def tearDown(self):
        self.gate.set()
        self.controller.shutdown()
        self.join()
        self.temporary.cleanup()

    def test_ready_prefetch_is_transferred_without_second_download_until_release(self):
        self.controller.prefetch(A)
        self.join()
        job=self.controller._prefetch
        path=job.result.path
        self.assertTrue(path.exists())
        self.assertFalse(self.messages)
        self.controller.play(A,1)
        self.assertTrue(self.ready.wait(2))
        self.join()
        self.assertEqual(len(self.calls),1)
        self.assertEqual(self.messages[0],('audio_ready',{'request':1,'uri':path.as_uri(),'prefetched':True}))
        self.assertIsNone(self.controller._prefetch)
        self.assertTrue(path.exists())
        self.controller.release(path.as_uri())
        self.assertFalse(path.exists())

    def test_pending_prefetch_is_claimed_and_awaited_not_downloaded_twice(self):
        self.controller.prepare=self.delayed
        self.controller.prefetch(A)
        self.assertTrue(self.started.wait(2))
        self.controller.play(A,1)
        self.assertIsNone(self.controller._prefetch)
        self.assertFalse(self.messages)
        self.gate.set()
        self.join()
        self.assertEqual(len(self.calls),1)
        self.assertTrue(self.messages[0][1]['prefetched'])

    def test_stop_discards_late_unclaimed_download(self):
        self.controller.prepare=self.delayed
        self.controller.prefetch(A)
        self.assertTrue(self.started.wait(2))
        self.controller.stop()
        self.gate.set()
        self.join()
        self.assertFalse(self.messages)
        self.assertFalse(list(self.controller.cache.glob('*.m4a')))

    def test_stop_discards_late_claimed_download_without_audio_ready(self):
        self.controller.prepare=self.delayed
        self.controller.prefetch(A)
        self.assertTrue(self.started.wait(2))
        self.controller.play(A,1)
        self.controller.stop()
        self.gate.set()
        self.join()
        self.assertFalse(self.messages)
        self.assertFalse(list(self.controller.cache.glob('*.m4a')))

    def test_target_change_cleans_old_file_but_never_current_audio(self):
        current=self.root/'current.m4a'
        current.write_bytes(b'playing')
        self.controller._files[current.as_uri()]=current
        self.controller.prefetch(A)
        self.join()
        old=self.controller._prefetch.result.path
        self.controller.prefetch(B)
        self.join()
        self.assertFalse(old.exists())
        self.assertTrue(current.exists())
        self.assertEqual(self.controller._prefetch.video_id,B)
        self.assertEqual(len(list(self.controller.cache.glob('*.m4a'))),1)

    def test_old_pending_target_cannot_replace_new_cache_slot(self):
        def prepare(video_id,*args,**kwargs):
            return self.delayed(video_id,*args,**kwargs) if video_id==A else self.prepare(video_id,*args,**kwargs)
        self.controller.prepare=prepare
        self.controller.prefetch(A)
        self.assertTrue(self.started.wait(2))
        self.controller.prefetch(B)
        self.gate.set()
        self.join()
        self.assertEqual(self.controller._prefetch.video_id,B)
        self.assertEqual(len(list(self.controller.cache.glob('*.m4a'))),1)
        self.controller.play(B,1)
        self.join()
        self.assertTrue(self.messages[0][1]['prefetched'])

    def test_same_target_updates_do_not_repeat_failed_prefetch_foreground_can_retry(self):
        def prepare(video_id,*args,**kwargs):
            if not self.calls:
                self.calls.append((video_id,{}))
                raise RuntimeError('synthetic URL must not be exposed')
            return self.prepare(video_id,*args,**kwargs)
        self.controller.prepare=prepare
        self.controller.prefetch(A)
        self.join()
        self.controller.prefetch(A)
        self.join()
        self.assertEqual(len(self.calls),1)
        self.assertFalse(self.messages)
        self.controller.play(A,1)
        self.join()
        self.assertEqual(len(self.calls),2)
        self.assertFalse(self.messages[0][1]['prefetched'])

    def test_unrelated_foreground_selection_discards_cached_target(self):
        self.controller.prefetch(A)
        self.join()
        cached=self.controller._prefetch.result.path
        self.controller.play(B,1)
        self.join()
        self.assertFalse(cached.exists())
        self.assertFalse(self.messages[0][1]['prefetched'])
        self.assertEqual([x[0] for x in self.calls],[A,B])

    def test_stop_logout_shutdown_and_empty_target_remove_ready_cache(self):
        for action in [lambda:self.controller.prefetch(''),self.controller.stop,
                       self.controller.logout,self.controller.shutdown]:
            self.controller.prefetch(A)
            self.join()
            path=self.controller._prefetch.result.path
            with patch('felismusic.controller.request_reset'):
                action()
            self.assertIsNone(self.controller._prefetch)
            self.assertFalse(path.exists())

    def test_same_scoped_credentials_and_deno_used_for_prefetch_and_foreground(self):
        self.store.path.write_text('synthetic placeholder')
        @contextmanager
        def credentials():
            yield {'cookie_file':'scoped-cookie-file','auth_headers':{'User-Agent':'test'}}
        self.store.playback_credentials=credentials
        self.controller.prefetch(A)
        self.join()
        self.controller.play(B,1)
        self.join()
        for _,kwargs in self.calls:
            self.assertEqual(kwargs['cookie_file'],'scoped-cookie-file')
            self.assertEqual(kwargs['auth_headers'],{'User-Agent':'test'})
            self.assertEqual(kwargs['deno_path'],self.controller.runtime/'bin/deno')

    def test_credential_cleanup_error_does_not_leak_completed_file(self):
        self.store.path.write_text('synthetic placeholder')
        @contextmanager
        def credentials():
            yield {}
            raise RuntimeError('cleanup failed')
        self.store.playback_credentials=credentials
        self.controller.prefetch(A)
        self.join()
        self.assertFalse(list(self.controller.cache.glob('*.m4a')))
        self.assertIsNone(self.controller._prefetch.result)

    def test_prefetch_release_cannot_delete_a_file_not_yet_owned_by_qml(self):
        self.controller.prefetch(A)
        self.join()
        path=self.controller._prefetch.result.path
        self.controller.release(path.as_uri())
        self.assertTrue(path.exists())
        self.controller.prefetch('')
        self.assertFalse(path.exists())
