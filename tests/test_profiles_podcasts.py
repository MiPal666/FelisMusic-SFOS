"""Library identity, progressive reads, saved/new episode endpoints and profile caches."""
from contextlib import contextmanager
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from test_replay import ROOT,qml_function
import test_search_profile_parser as fixtures
sys.path.insert(0,str(ROOT/'python'))
sys.path.insert(0,str(ROOT/'vendor/runtime.zip')+'/python')
from felismusic import profiles,browsing,search_details
from felismusic.controller import Controller
A,B='abcdefghijk','12345678901'


class LibraryProfilePodcastTests(unittest.TestCase):
    def test_profile_library_first_page_precedes_next_request_and_keeps_issued_filter(self):
        api=Mock();api._send_request.side_effect=[fixtures.landing(),
            fixtures.page([{'musicShelfRenderer':{'contents':[fixtures.profile_row('Zulu','UCz')],
                'continuations':[{'nextContinuationData':{'continuation':'NEXT'}}]}}]),
            {'continuationContents':{'musicShelfContinuation':{'contents':[fixtures.profile_row('Zulu','UCz'),fixtures.profile_row('Alpha','UCa')]}}}]
        reader=browsing.catalog_pages(api,'profiles',lambda:False)
        first=next(reader);self.assertEqual(api._send_request.call_count,2)
        self.assertEqual(first['items'][0]['kind'],'profile');self.assertEqual(first['items'][0]['title'],'Zulu')
        self.assertTrue(first['more']);last=next(reader);self.assertFalse(last['more'])
        self.assertEqual([x['browseId'] for x in last['items']],['UCa'])
        self.assertEqual(api._send_request.call_args_list[1].args,('browse',{'browseId':profiles.PROFILE_FILTER,'params':'SERVER_PARAMS'}))
        self.assertEqual(api._send_request.call_args_list[2].args,('browse',{'continuation':'NEXT'}))
        api.get_library_channels.assert_not_called();api.get_library_artists.assert_not_called()
    def test_profile_sort_replaces_accumulated_cards_with_stable_desktop_order(self):
        pages=[([{'artist':'Zulu','browseId':'UCz'}],True),([{'artist':'Alpha','browseId':'UCa'}],False)]
        with patch('felismusic.profiles.library_profile_pages',return_value=iter(pages)):
            results=list(browsing.catalog_pages(Mock(),'profiles',lambda:False,order='a_to_z'))
        self.assertTrue(results[0]['replace']);self.assertEqual([x['title'] for x in results[-1]['items']],['Alpha','Zulu'])
    def test_profile_later_failure_does_not_erase_published_prefix(self):
        def pages(api):
            yield [{'artist':'User','browseId':'UCuser'}],True
            raise RuntimeError('private response')
        with patch('felismusic.profiles.library_profile_pages',pages):
            reader=browsing.catalog_pages(Mock(),'profiles',lambda:False)
            self.assertEqual(next(reader)['items'][0]['title'],'User')
            with self.assertRaises(RuntimeError):next(reader)
    def test_podcast_cards_preserve_saved_new_and_normal_identifiers_and_dedup(self):
        pager=Mock();pager.next_page.side_effect=[([
            {'title':'Saved','browseId':'VLSE','podcastId':'SE'},
            {'title':'New','browseId':'VLRDPN','podcastId':'RDPN'},
            {'title':'Show','browseId':'MPSPPLshow','podcastId':'PLshow','channel':{'name':'Author'}}],True),
            ([{'title':'Show','browseId':'MPSPPLshow','podcastId':'PLshow'}],False)]
        with patch('felismusic.paging.LibraryCollectionPages',return_value=pager) as factory:
            reader=browsing.catalog_pages(Mock(),'podcasts',lambda:False,order='z_to_a')
            first=next(reader);self.assertEqual(pager.next_page.call_count,1)
            self.assertEqual([x['playlistId'] for x in first['items']],['SE','RDPN','PLshow'])
            self.assertTrue(all(x['kind']=='podcast' for x in first['items']))
            self.assertEqual(next(reader)['items'],[])
            factory.assert_called_once_with(unittest.mock.ANY,'podcasts',order='z_to_a')
    def test_actual_podcast_library_parser_keeps_initial_and_continuation_ids(self):
        from ytmusicapi import YTMusic
        def card(title,bid):
            return {'musicTwoRowItemRenderer':{'title':{'runs':[{'text':title,'navigationEndpoint':{'browseEndpoint':{'browseId':bid}}}]},
                                               'subtitle':{'runs':[{'text':'Auto playlist'}]}}}
        api=YTMusic.__new__(YTMusic);api._check_auth=Mock()
        api._send_request=Mock(side_effect=[fixtures.page([{'gridRenderer':{
            'items':[{},card('Saved','VLSE')],'continuations':[{'nextContinuationData':{'continuation':'NEXT'}}]}}]),
            {'continuationContents':{'gridContinuation':{'items':[card('New','VLRDPN'),card('Show','MPSPPLshow')]}}}])
        reader=browsing.catalog_pages(api,'podcasts',lambda:False,order='a_to_z')
        first=next(reader);self.assertEqual(api._send_request.call_count,1)
        self.assertEqual([x['playlistId'] for x in first['items']],['SE'])
        last=next(reader);self.assertEqual([x['playlistId'] for x in last['items']],['RDPN','PLshow'])
        first_call,last_call=api._send_request.call_args_list
        self.assertEqual(first_call.args[1]['browseId'],'FEmusic_library_non_music_audio_list')
        self.assertEqual(first_call.args[1],last_call.args[1]);self.assertIn('continuation=NEXT',last_call.args[2])

    def test_catalog_podcast_order_error_does_not_access_api(self):
        api=Mock()
        with self.assertRaises(ValueError):list(browsing.catalog_pages(api,'podcasts',lambda:False,order='bad'))
        self.assertEqual(api.mock_calls,[])
    def test_episode_details_use_the_exact_endpoint_for_every_collection(self):
        for bid,method,rows,args,kwargs in [('VLSE','get_saved_episodes','tracks',(),{'limit':None}),
            ('VLRDPN','get_episodes_playlist','episodes',('RDPN',),{}),
            ('MPSPPLshow','get_podcast','episodes',('PLshow',),{'limit':None})]:
            for raw in ([],[{'videoId':A,'resultType':'episode','title':'Episode'}]):
                with self.subTest(bid=bid,empty=not raw):
                    api=Mock();getattr(api,method).return_value={'title':'Collection','thumbnails':[{'url':'cover'}],rows:raw}
                    result=list(search_details.pages(api,'podcast',bid,'songs',lambda:False))[0]
                    getattr(api,method).assert_called_once_with(*args,**kwargs)
                    self.assertEqual(len(result['items']),len(raw))
                    if raw:self.assertEqual(result['items'][0]['thumbnail'],'cover')
                    api.get_library_podcasts.assert_not_called();api.get_playlist.assert_not_called()
    def test_personal_episode_collections_require_authentication_without_anonymous_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            calls=[];api=Mock();api.get_saved_episodes.return_value={'tracks':[]};api.get_episodes_playlist.return_value={'episodes':[]}
            @contextmanager
            def personal(**kwargs):calls.append(kwargs);yield api
            store=SimpleNamespace(api=personal,path=Path(temp)/'session',cancel_import=lambda:None)
            store.has_saved = store.path.exists
            events=[];c=Controller(lambda event,data:events.append((event,data)),store=store,cache=Path(temp)/'cache')
            try:
                with patch.object(c,'_api',side_effect=AssertionError('anonymous fallback')):
                    for i,bid in enumerate(('VLSE','VLRDPN'),1):
                        c.load_content('podcast',bid,'songs',i)
                        for thread in list(c._threads):thread.join(2);self.assertFalse(thread.is_alive())
                self.assertEqual(len(calls),2);self.assertEqual([e for e,_ in events],['content_ready','content_ready'])
            finally:c.shutdown()


@unittest.skipUnless(shutil.which('node'),'Node required')
class ProfileCacheTests(unittest.TestCase):
    def check_js(self,body):
        functions='\n'.join(qml_function(n,'qml/pages/ContentPage.qml') for n in (
            'rememberProfileSection','clearProfileSections','selectProfileSection','clearSongSelection'))
        script=r'''
const assert=require('node:assert/strict'),vm=require('node:vm');
const calls=[],rows=[];
const state={collectionHeader:{},kind:'profile',section:'videos',sectionKeys:['videos','playlists'],request:7,busy:false,loaded:true,
 profileSections:{},selection:[{videoId:'abcdefghijk',kind:'video'}],hasMore:true,manualMore:true,errorText:'',
 selectingSongs:true,selectedSongIndices:[0],selectionSaveRequest:0,
 backend:{ready:true,cancelPage(lane,request){calls.push([lane,request])}},
 list:{positionViewAtBeginning(){}},rows:{clear(){rows.length=0},append(row){rows.push(row)}},
 reload(keepProfiles){calls.push(['load',state.section,keepProfiles]);state.request=8;state.selection=[];state.loaded=false;state.busy=true;state.hasMore=false;state.errorText='';}
};vm.createContext(state);vm.runInContext(CODE,state);
'''.replace('CODE',json.dumps(functions))+body
        result=subprocess.run(['node','-e',script],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
    def test_switch_retains_loaded_video_prefix_cursor_and_playlist_rows_without_refetch(self):
        self.check_js('''
assert.equal(state.selectProfileSection('playlists'),true);
assert.deepEqual(calls,[['load','playlists',true]]);assert.equal(state.selectingSongs,false);
state.selection=[{playlistId:'PLone'}];state.loaded=true;state.busy=false;state.manualMore=true;state.hasMore=false;
assert.equal(state.selectProfileSection('videos'),true);
assert.equal(state.request,7);assert.equal(state.hasMore,true);assert.equal(state.selection[0].videoId,'abcdefghijk');
assert.equal(state.selectProfileSection('playlists'),true);
assert.equal(state.request,8);assert.equal(state.hasMore,false);assert.equal(state.selection[0].playlistId,'PLone');
assert.equal(calls.length,1);
''')
    def test_cache_cleanup_cancels_parked_readers_but_leaves_current_reader_to_owner(self):
        self.check_js('''
state.profileSections={videos:{request:7},playlists:{request:8}};state.request=8;
state.clearProfileSections();assert.deepEqual(calls,[['content',7]]);
assert.equal(Object.keys(state.profileSections).length,0);
''')
    def test_busy_invalid_and_duplicate_section_choices_do_not_touch_cache_or_readers(self):
        self.check_js('''
assert.equal(state.selectProfileSection('wrong'),false);assert.equal(state.selectProfileSection('videos'),false);
state.busy=true;assert.equal(state.selectProfileSection('playlists'),false);state.busy=false;
state.backend.ready=false;assert.equal(state.selectProfileSection('playlists'),false);
assert.equal(calls.length,0);assert.equal(state.request,7);
''')
    def test_retry_state_survives_switching_sections(self):
        self.check_js('''
state.errorText='Retry';state.selectProfileSection('playlists');state.busy=false;state.loaded=true;
state.selection=[{playlistId:'PLone'}];state.selectProfileSection('videos');
assert.equal(state.request,7);assert.equal(state.errorText,'Retry');assert.equal(state.hasMore,true);assert.equal(state.manualMore,true);
''')


class ProfileCacheQtTests(unittest.TestCase):
    def test_loaded_sections_and_cursors_survive_switching_in_real_qt_models(self):
        import importlib.util
        import os
        if not importlib.util.find_spec('PyQt5'):self.skipTest('Qt 5 bindings required')
        functions='\n'.join(qml_function(n,'qml/pages/ContentPage.qml') for n in (
            'rememberProfileSection','clearProfileSections','selectProfileSection','clearSongSelection'))
        qml='''import QtQuick 2.6
Item {
 id: page
 property string kind: 'profile'
 property string section: 'videos'
 property var sectionKeys: ['videos','playlists']
 property int request: 7
 property bool busy: false
 property bool loaded: true
 property bool hasMore: true
 property bool manualMore: true
 property string errorText: ''
 property var selection: [{key:'video'}]
 property var collectionHeader: ({})
 property var profileSections: ({})
 property bool selectingSongs: true
 property var selectedSongIndices: [0]
 property int selectionSaveRequest: 0
 property int loads: 0
 property int cancelled: 0
 property bool passed: false
 property QtObject backend: QtObject {
  property bool ready: true
  function cancelPage(lane,request){page.cancelled++}
 }
 Item { id: list; function positionViewAtBeginning(){} }
 ListModel { id: rows }
 function reload(keepProfiles){loads++;request=8;selection=[];busy=true;loaded=false}
 FUNCTIONS
 Component.onCompleted: {
  if (!selectProfileSection('playlists') || loads!==1) throw Error('First section load')
  selection=[{key:'playlist'}];busy=false;loaded=true;hasMore=false;manualMore=true
  if (!selectProfileSection('videos') || request!==7 || !hasMore || rows.get(0).key!=='video') throw Error('Video cursor lost')
  if (!selectProfileSection('playlists') || request!==8 || hasMore || rows.get(0).key!=='playlist') throw Error('Playlist snapshot lost')
  if (loads!==1 || selectingSongs) throw Error('Unexpected reload or stale selection')
  clearProfileSections()
  if (cancelled!==1) throw Error('Parked reader not released')
  passed=true
 }
}
'''.replace('FUNCTIONS',functions)
        script='''import sys
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlEngine,QQmlComponent
app=QGuiApplication([]);engine=QQmlEngine();warnings=[]
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
c=QQmlComponent(engine);c.setData(sys.stdin.read().encode(),QUrl('file:///tmp/profile-cache.qml'))
p=c.create();assert p is not None,[e.toString() for e in c.errors()]
app.processEvents();assert p.property('passed');assert not warnings,warnings
'''
        result=subprocess.run([sys.executable,'-c',script],input=qml,capture_output=True,text=True,
                              env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
