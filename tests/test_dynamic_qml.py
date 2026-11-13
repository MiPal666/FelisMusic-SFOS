"""Actual QML scheduling for a generated mix; no eager/unbounded continuation."""
import json
import shutil
import subprocess
import unittest
from test_replay import ROOT, qml_function


@unittest.skipUnless(shutil.which('node'), 'Node required')
class DynamicSchedulingTests(unittest.TestCase):
    def check_js(self, assertions):
        functions='\n'.join(qml_function(name) for name in ('sourceMatches','requestPlaylistMore',
            'enqueueSong','enqueueSongs','removeQueueOccurrence','maybeSourceMore','sourceFailed','retryMixContinuation','appendSource','releaseSource','handleEnd','stop','cancelRefill','playQueueIndex'))
        setup=r'''
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const queue=vm.createContext({});
vm.runInContext(fs.readFileSync(process.argv[1],'utf8').replace(/^\.pragma library\s*\n/,''),queue);
const calls=[];
const state={castSelected:false,outputBusy:false,queueTitle:"Mix",queueSourceId:"RDmix",shuffleEnabled:false,rebuildQueueView(){state._queueViewOrder=state._playOrder.slice()},sourceViewClosed:false,_sourceContext:{destination:"playlist",playlistId:"RDmix",generated:true},_sourceOffset:10,Queue:queue,qsTr:s=>s,ready:true,sourceLoading:true,sourceDynamic:true,sourceFetching:false,sourceRetryAvailable:false,
 waitingForSource:false,_sourceLane:'playlist',_sourceRequest:7,_playlistRequest:7,
 playlistDynamic:true,playlistHasMore:true,playlistBusy:false,preparing:false,_autoAdvance:true,
 _queueSnapshot:queue.snapshot(Array.from({length:10},(_,i)=>({videoId:String(i).padStart(11,'0')}))),
 _playOrder:Array.from({length:10},(_,i)=>i),_queueViewOrder:Array.from({length:10},(_,i)=>i),
 queueIndex:0,queueRemovalPending:false,repeatMode:0,_uri:'file:///song',audio:{source:'file:///song'},
 radioActive:false,_radioArmed:false,_refillRequest:0,refillBusy:false,waitingForRadio:false,
 _refillNextAt:0,radioMessage:'',mixBusy:false,_playRequest:5,sourceMessage:'',
 py:{call(method,args){calls.push([method,args]);}},
 clearSource(){state._autoAdvance=false;state._uri='';},
 prepareSong(song){calls.push(['play',song.videoId]);},appendQueueRow(){},syncPrefetch(){},
 maybeRefill(){calls.push(['radio-retry']);},restartCompletedSource(){calls.push(['replay']);}
};vm.createContext(state);
'''
        result=subprocess.run([shutil.which('node'),'-e',setup+'\nvm.runInContext('+json.dumps(functions)+',state);\n'+assertions,
                               str(ROOT/'qml/Queue.js')],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_insert_keeps_exact_mix_cursor_and_duplicate_continuation(self):
        self.check_js("""
state.queueIndex=9;state.maybeSourceMore();
assert.equal(state.sourceFetching,true);
state.enqueueSong({videoId:'abcdefghijk',title:'Manual'},false);
assert.equal(state.sourceLoading,true);assert.equal(state.sourceFetching,true);
state.appendSource('playlist',{request:7,songs:[{videoId:'00000000000'},{videoId:'abcdefghijk'}],more:true,dynamic:true});
assert.equal(state._queueSnapshot.length,13);
assert.equal(state._queueSnapshot[10].title,'Manual');
assert.equal(state._queueSnapshot[11].videoId,'00000000000');
assert.equal(state._queueSnapshot[12].videoId,'abcdefghijk');
assert.equal(state._sourceRequest,7);
assert.equal(JSON.parse(state._queueSnapshot[11].originJson).index,-1);
assert.equal(calls.filter(x=>x[0]==='felismusic.controller.request_more').length,1);
assert.equal(calls.some(x=>x[0]==='felismusic.controller.cancel_browse' && x[1][0]==='playlist'),false);
assert.equal(calls.filter(x=>x[0]==='play').length,0);
""")

    def test_near_end_requests_once_while_preview_preparing_and_stopped_do_not(self):
        self.check_js('''
state.maybeSourceMore();assert.equal(calls.length,0);
state.queueIndex=8;state.preparing=true;state.maybeSourceMore();assert.equal(calls.length,0);
state.preparing=false;state._autoAdvance=false;state.maybeSourceMore();assert.equal(calls.length,0);
state._autoAdvance=true;state.maybeSourceMore();state.maybeSourceMore();
assert.equal(calls.length,1);assert.equal(calls[0][0],'felismusic.controller.request_more');
assert.equal(JSON.stringify(calls[0][1]),'["playlist",7]');
assert.equal(state.sourceFetching,true);assert.equal(state.playlistBusy,true);
''')

    def test_end_waits_and_uses_bound_request_even_with_new_playlist_on_screen(self):
        self.check_js('''
state._playlistRequest=8;state.queueIndex=9;
state.handleEnd();assert.equal(state.waitingForSource,true);
assert.equal(calls[0][1][1],7);assert.equal(state.playlistBusy,false);
state.appendSource('playlist',{request:7,songs:[{videoId:'abcdefghijk'}],more:true,dynamic:true});
assert.equal(state.queueIndex,10);assert.equal(state.waitingForSource,false);
assert.equal(state.sourceFetching,false);assert.equal(calls.filter(x=>x[0]==='play').length,1);
''')

    def test_stop_keeps_arriving_rows_but_prevents_resume_and_additional_fetch(self):
        self.check_js('''
state.queueIndex=9;state.handleEnd();state.stop();
state.appendSource('playlist',{request:7,songs:[{videoId:'abcdefghijk'}],more:true,dynamic:true});
state.maybeSourceMore();
assert.equal(state._queueSnapshot.length,11);assert.equal(state.waitingForSource,false);
assert.equal(calls.filter(x=>x[0]==='play').length,0);
assert.equal(calls.filter(x=>x[0]==='felismusic.controller.request_more').length,1);
''')

    def test_switching_queue_releases_orphaned_reader_without_cancelling_visible_reader(self):
        self.check_js('''
state._playlistRequest=8;state.releaseSource();
assert.equal(state.sourceLoading,false);assert.equal(state.sourceDynamic,false);
assert.equal(calls.filter(x=>x[0]==='felismusic.controller.cancel_browse').length,1);
assert.equal(calls[1][1][1],7);
calls.length=0;state._sourceLane='playlist';state._sourceRequest=8;state.releaseSource();
assert.equal(calls.length,1);assert.equal(calls[0][0],'felismusic.controller.pin_browse');
''')

    def test_finite_sources_and_finished_dynamic_source_never_request_more(self):
        self.check_js('''
state.queueIndex=9;state.sourceDynamic=false;state.maybeSourceMore();assert.equal(calls.length,0);
state.sourceDynamic=true;state.sourceLoading=false;state.playlistHasMore=false;
state.requestPlaylistMore(7);state.maybeSourceMore();assert.equal(calls.length,0);
''')

    def test_retry_appears_only_after_recoverable_failure_and_preserves_waiting(self):
        self.check_js('''
state.queueIndex=9;state.handleEnd();
state.sourceFailed('playlist',{request:7,retryable:true});state.playlistBusy=false;
assert.equal(state.sourceRetryAvailable,true);assert.equal(state.waitingForSource,true);
state.maybeSourceMore();assert.equal(calls.filter(x=>x[0]==='felismusic.controller.request_more').length,1);
state.retryMixContinuation();state.retryMixContinuation();
assert.equal(calls.filter(x=>x[0]==='felismusic.controller.request_more').length,2);
assert.equal(state.sourceFetching,true);assert.equal(state.sourceRetryAvailable,false);
state.appendSource('playlist',{request:7,songs:[{videoId:'abcdefghijk'}],more:true,dynamic:true});
assert.equal(state.queueIndex,10);assert.equal(state.sourceMessage,'');
assert.equal(calls.filter(x=>x[0]==='play').length,1);
''')

    def test_manual_retry_after_stop_does_not_resume_audio(self):
        self.check_js('''
state.queueIndex=9;state.handleEnd();
state.sourceFailed('playlist',{request:7,retryable:true});state.playlistBusy=false;
state.stop();state.retryMixContinuation();
state.appendSource('playlist',{request:7,songs:[{videoId:'abcdefghijk'}],more:false,dynamic:true});
assert.equal(state._queueSnapshot.length,11);assert.equal(state.waitingForSource,false);
assert.equal(calls.filter(x=>x[0]==='play').length,0);
''')

    def test_malformed_continuation_is_not_offered_as_retryable(self):
        self.check_js('''
state.sourceFailed('playlist',{request:6,retryable:true});
assert.equal(state.sourceRetryAvailable,false);
state.sourceFailed('playlist',{request:7,retryable:false});
assert.equal(state.sourceRetryAvailable,false);assert.equal(state.sourceLoading,false);
state.retryMixContinuation();assert.equal(calls.length,0);
''')

    def test_song_radio_manual_retry_uses_existing_queue_and_requires_problem(self):
        self.check_js('''
state.retryMixContinuation();assert.equal(calls.length,0);
state.radioActive=true;state._radioArmed=true;state.radioMessage='Network error';
state._refillNextAt=999999;state.retryMixContinuation();
assert.equal(state._refillNextAt,0);assert.equal(calls[0][0],'radio-retry');
state._radioArmed=false;state.retryMixContinuation();assert.equal(calls.length,1);
''')
