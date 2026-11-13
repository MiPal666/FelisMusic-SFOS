"""Desktop link policy, offline actions and no playback/account side effects."""
import json
import shutil
import subprocess
import unittest

from test_replay import ROOT, qml_function


@unittest.skipUnless(shutil.which('node'), 'Node required')
class PublicLinksTests(unittest.TestCase):
    def check_js(self, assertions):
        functions = '\n'.join(qml_function(name) for name in ('publicLink', 'copyPublicLink', 'openPublicLink'))
        setup = r'''
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const links=vm.createContext({});vm.runInContext(fs.readFileSync(process.argv[1],'utf8').replace('.pragma library',''),links);
const copied=[],opened=[],timers=[];
const state={PublicLinks:links,Clipboard:{set text(value){copied.push(value)}},
 Qt:{openUrlExternally(value){opened.push(value);return true}},
 qsTr:s=>s,linkMessage:'',linkMessageTimer:{restart(){timers.push(true)}},
 ready:false,playing:true,position:42000,accountName:'Account',selectedSongIndices:[2],
 _queueSnapshot:[{videoId:'abcdefghijk'},{videoId:'12345678901'},{videoId:'abcdefghijk'}],
 py:{call(){throw Error('Sharing must not call the API')}},
 stop(){throw Error('Sharing must not stop audio')},
 prepareSong(){throw Error('Sharing must not start audio')}
};vm.createContext(state);
'''
        result = subprocess.run(['node', '-e', setup + '\nvm.runInContext(' + json.dumps(functions)
                                 + ',state);\n' + assertions, str(ROOT / 'qml/PublicLinks.js')],
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_entity_links_and_library_aliases_match_desktop(self):
        self.check_js('''
const cases=[
 [{kind:'song',videoId:'track_123-45'},'watch?v=track_123-45'],
 [{kind:'video',videoId:'video_123-45'},'watch?v=video_123-45'],
 [{kind:'album',browseId:'MPREbalbum',playlistId:'OLAK5uyother'},'browse/MPREbalbum'],
 [{kind:'single',browseId:'MPREbsingle'},'browse/MPREbsingle'],
 [{kind:'ep',browseId:'MPREbep'},'browse/MPREbep'],
 [{kind:'artist',browseId:'MPLAUCartist'},'channel/UCartist'],
 [{kind:'artist',browseId:'UCartist'},'channel/UCartist'],
 [{kind:'playlist',playlistId:'VLPLlist'},'playlist?list=PLlist'],
 [{kind:'playlist',playlistId:'OLAK5uyalbum'},'playlist?list=OLAK5uyalbum']
];
for(const [item,path] of cases) assert.equal(state.publicLink(item),'https://music.youtube.com/'+path);
assert.equal(opened.length,0);assert.equal(copied.length,0);
''')

    def test_private_uploads_special_collections_and_missing_ids_are_hidden(self):
        self.check_js('''
for(const item of [null,{},
 {kind:'upload_song',videoId:'private'},{kind:'upload_album',browseId:'MPREbprivate'},
 {kind:'upload_artist',browseId:'UCprivate'},{kind:'song',videoId:'private',entityId:'private'},
 {kind:'song',videoId:'private',album:{id:'FEmusic_library_privately_owned_release_detailX'}},
 {kind:'song',videoId:'private',albumId:'FEmusic_library_privately_owned_release_detailX'},
 {kind:'artist',browseId:'FEmusic_library_privately_owned_artistX'},
 {kind:'playlist',playlistId:'LM'},{kind:'playlist',playlistId:'LL'},
 {kind:'playlist',playlistId:'VLSE'},{kind:'playlist',playlistId:'RDMix'},
 {kind:'playlist',playlistId:'PLlist',dynamicMix:true},
 {kind:'dynamic_mix',playlistId:'PLlist'},{kind:'profile',browseId:'UCprofile'},
 {kind:'podcast',playlistId:'PLpodcast'},{kind:'episode',videoId:'abcdefghijk'},
 {kind:'song'},{kind:'song',videoId:'X&list=private'},{kind:'album',browseId:'MPREb../private'}
]) assert.equal(state.publicLink(item),'',JSON.stringify(item));
''')

    def test_invalid_urls_never_reach_clipboard_or_browser(self):
        self.check_js(r'''
for(const url of ['',null,42,'https://evil.example/watch?v=X','javascript:alert(1)',
 'https://music.youtube.com.evil.example/watch?v=X','https://music.youtube.com/watch?v=X#private',
 'https://music.youtube.com/watch?v=X&token=private','https://music.youtube.com/playlist?list=LM',
 'https://music.youtube.com/watch?v=X\n','https://music.youtube.com/watch?v=X\r',
 'https://music.youtube.com/watch?v='+ 'A'.repeat(513)
]) {
 assert.equal(state.copyPublicLink(url),false,String(url));
 assert.equal(state.openPublicLink(url),false,String(url));
}
assert.equal(copied.length,0);assert.equal(opened.length,0);assert.equal(timers.length,0);
''')

    def test_offline_copy_open_capture_entity_and_preserve_playback_and_account(self):
        self.check_js('''
const item={kind:'song',videoId:'12345678901'},url=state.publicLink(item);
item.videoId='abcdefghijk';
const queue=state._queueSnapshot,current=queue[0];
assert.equal(state.copyPublicLink(url),true);assert.equal(state.linkMessage,'Link copied');
assert.equal(state.openPublicLink(url),true);
assert.deepEqual(copied,['https://music.youtube.com/watch?v=12345678901']);assert.deepEqual(opened,copied);
assert.equal(state._queueSnapshot,queue);assert.equal(state._queueSnapshot[0],current);
assert.equal(state.playing,true);assert.equal(state.position,42000);assert.equal(state.ready,false);
assert.equal(state.accountName,'Account');assert.deepEqual(state.selectedSongIndices,[2]);
''')

    def test_clipboard_and_browser_failures_do_not_report_success(self):
        self.check_js('''
const url=state.publicLink({kind:'album',browseId:'MPREalbum'});
state.Clipboard={set text(value){throw Error('Unavailable')}};
assert.equal(state.copyPublicLink(url),false);assert.equal(state.linkMessage,'Could not copy the link.');
state.Qt.openUrlExternally=()=>false;
assert.equal(state.openPublicLink(url),false);assert.equal(state.linkMessage,'Could not open the link.');
assert.equal(timers.length,2);
''')

    def test_all_entity_surfaces_and_package_include_sharing(self):
        for file in ('TrackActions.qml', 'CollectionActions.qml', 'BrowseMenu.qml'):
            source = (ROOT / 'qml' / file).read_text()
            self.assertIn('qsTr("Copy link")', source)
            self.assertIn('qsTr("Open link in browser")', source)
            self.assertIn('copyPublicLink(', source)
            self.assertIn('openPublicLink(', source)
            if file != 'BrowseMenu.qml':
                self.assertIn('height: visible ? Theme.paddingLarge : 0', source)
            # BrowseMenu uses the shared, Qt-tested visibility-aware gap rule.
        for file in ('ContentPage.qml', 'TrackInfoPage.qml', 'CollectionInfoPage.qml'):
            self.assertIn('publicLink:', (ROOT / 'qml/pages' / file).read_text())
        self.assertIn('publicLink:', (ROOT / 'qml/PlaylistCollectionMenu.qml').read_text())
        self.assertIn('qml_root.files += qml/PublicLinks.js', (ROOT / 'harbour-felismusic.pro').read_text())
