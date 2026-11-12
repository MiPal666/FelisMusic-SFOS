"""Collection metadata and partial/complete summaries follow Desktop contracts."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from test_replay import ROOT, qml_function
sys.path.insert(0,str(ROOT/'python'))
from felismusic import library, browsing, searching, search_details


class CollectionMetadataTests(unittest.TestCase):
    def data(self):
        return dict(title='Album',author={'name':'Owner'},artists=[{'name':'Artist'}],year='2024',
                    trackCount='3',duration='About 4 minutes',description='Plain <text>',
                    thumbnails=[{'url':'collection-cover'}],tracks=[{'videoId':'abcdefghijk','duration':'1:00'}])

    def test_album_creator_differs_from_playlist_owner(self):
        data=self.data()
        album=library.collection_header(data,album=True)
        playlist=library.playlist(data)
        self.assertEqual(album['creator'],'Artist')
        self.assertEqual(playlist['header']['creator'],'Owner')
        self.assertEqual(album['total'],3)
        self.assertEqual(album['thumbnail'],'collection-cover')
        self.assertEqual(album['description'],'Plain <text>')
        self.assertEqual(len(playlist['songs']),1)  # Metadata is not the loaded prefix count.

    def test_invalid_or_missing_metadata_is_not_invented(self):
        for count in (True,False,-1,2.5,'1,000','2 songs',None):
            with self.subTest(count=count):
                header=library.collection_header(dict(trackCount=count,year='Artist',duration=30))
                self.assertIsNone(header['total']);self.assertEqual(header['year'],'');self.assertEqual(header['duration'],'')
        self.assertEqual(library.collection_header(dict(trackCount=0))['total'],0)
        self.assertEqual(library.collection_header(dict(year=2024))['year'],'2024')
        self.assertIsNone(library.collection_header({})['total'])

    def test_album_upload_and_search_info_use_existing_metadata_reads(self):
        api=Mock();data=self.data()
        with patch('felismusic.browsing.load_catalog_album',return_value=(data,None)) as load:
            result=browsing.content(api,'album','MPREalbum','songs',lambda:False)
        self.assertEqual(result['header']['creator'],'Artist');load.assert_called_once()
        with patch('felismusic.search_details.load_upload_album',return_value=data) as load:
            result=list(search_details.pages(api,'upload_album',library.UPLOAD_ALBUM+'X','songs',lambda:False))[0]
        self.assertEqual(result['header']['year'],'2024');load.assert_called_once()
        row=searching.normalize(dict(data,browseId='MPREalbum',resultType='album'))
        self.assertEqual(json.loads(row['summaryJson'])['total'],3)
        self.assertEqual(json.loads(library.collections([dict(data,browseId='MPREalbum')],'album')[0]['summaryJson'])['creator'],'Artist')
        self.assertEqual(api.mock_calls,[])


@unittest.skipUnless(shutil.which('node'),'Node required')
class SummaryTextTests(unittest.TestCase):
    def check_js(self, body):
        setup=r'''
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const ctx=vm.createContext({qsTranslate:(context,s)=>s});
vm.runInContext('String.prototype.arg=function(v){return this.replace(/%[1-9]/,v)}',ctx);
vm.runInContext(fs.readFileSync(process.argv[1],'utf8').replace('.pragma library',''),ctx);
const header={creator:'Artist',year:'2024',total:3,thumbnail:'cover'};
const rows=[{duration:'1:00',playable:true},{duration:'2:00',playable:true},{duration:'1:00',playable:true}];
'''
        result=subprocess.run(['node','-e',setup+body,str(ROOT/'qml/Summary.js')],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_complete_album_counts_duplicate_occurrences_and_duration(self):
        self.check_js("assert.equal(ctx.text(header,rows,true,true,false),'Artist · 2024 · Songs: 3 · Duration: 04:00');")

    def test_progress_error_and_dynamic_never_invent_a_final_duration(self):
        self.check_js('''
assert.equal(ctx.text(header,rows.slice(0,1),false,true,false),'Artist · 2024 · Loaded: 1 of 3');
assert.equal(ctx.text({},rows.slice(0,1),false,true,false),'Loaded: 1');
assert.equal(ctx.text({...header,duration:'10:00'},rows,true,true,true),'Artist · 2024 · Loaded: 3');
assert.equal(ctx.text({},[],true,true,false),'Songs: 0');
assert.equal(ctx.text({},null,false,true,false),'');
''')

    def test_unknown_duration_falls_back_only_to_supplied_collection_value(self):
        self.check_js('''
rows[1].duration='';
assert.equal(ctx.text(header,rows,true,true,false),'Artist · 2024 · Songs: 3');
assert.equal(ctx.text({...header,duration:'About 4 minutes'},rows,true,true,false),'Artist · 2024 · Songs: 3 · Duration: About 4 minutes');
for(const value of ['live','NaN','2:99','0:00','1:20:99']) assert.equal(ctx.seconds(value),null);
assert.equal(ctx.seconds('1:02:03'),3723);
''')

    def test_unavailable_rows_and_missing_source_rows_have_available_duration(self):
        self.check_js('''
rows[1].playable=false;
assert.equal(ctx.text(header,rows,true,true,false),'Artist · 2024 · Available songs: 2 of 3 · Available duration: 02:00');
assert.equal(ctx.text(header,[rows[0]],true,true,false),'Artist · 2024 · Available songs: 1 of 3 · Available duration: 01:00');
assert.equal(ctx.text({},[{playable:false,duration:'1:00'}],true,true,false),'Available songs: 0 of 1');
assert.equal(ctx.text({},[{kind:'album',playable:false}],true,false,false),'Items: 1');
''')

    def test_metadata_only_information_does_not_claim_zero_loaded_items(self):
        self.check_js('''
assert.equal(ctx.text(header,null,false,true,false),'Artist · 2024 · Total songs: 3');
assert.equal(ctx.metadata({summaryJson:'null',year:'Artist'}).year,'');
assert.equal(ctx.metadata({summaryJson:'bad',subtitle:'Author',year:'2024'}).creator,'Author');
''')

    def test_successful_playlist_removal_updates_metadata_and_invalidates_old_duration(self):
        code='\n'.join(qml_function(name) for name in ('playlistSnapshot','canRemovePlaylistSongs','removePlaylistSongs','finishPlaylistRemoval'))
        self.check_js('''
const records=rows.map((r,i)=>({...r,videoId:'abcdefghijk',playlistVideoId:'abcdefghijk',setVideoId:String(i)}));
const state={playlistHeader:{...header,duration:'Old duration'},playlistRemove:{},playlistMove:{},playlistDelete:{},playlistSave:{},
 canRateSongs:true,_playlistRequest:1,_playlistRemoveRequest:0,_playlistLibraryId:'PLmine',playlistEditor:{},playlistBusy:false,
 _removedPlaylistRows:{},queueSourceId:'PLmine',py:{call(){}},playlistResults:{get count(){return records.length},get:i=>records[i],remove:i=>records.splice(i,1)}};
vm.createContext(state);vm.runInContext(CODE,state);
state.removePlaylistSongs(1,[{videoId:'abcdefghijk',setVideoId:'1'}]);
state.finishPlaylistRemoval({request:1,playlistId:'PLmine',outcome:'removed'});
assert.equal(state.playlistHeader.total,2);assert.equal(state.playlistHeader.duration,'');
assert.equal(ctx.text(state.playlistHeader,records,true,true,false),'Artist · 2024 · Songs: 2 · Duration: 02:00');
'''.replace('CODE',json.dumps(code)))

    def test_information_menu_gap_does_not_duplicate_source_or_selection_spacing(self):
        source=(ROOT/'qml/BrowseMenu.qml').read_text()
        before=source[:source.index('        text: qsTr("Information")')]
        block=before[before.rindex('    Item {'):]
        expression=block.split('visible:',1)[1].split('height:',1)[0].strip()
        self.check_js("""
const gap=new Function('menu','return ('+EXPR+')');
const menu={publicLink:'link',collectionInformation:{},showSelectAllSongs:false,
 showSaveCollection:false,showSelectSongs:false,showSelectionQueueActions:false,
 showSourcePlayback:false,showCollectionActions:false};
assert.equal(gap(menu),true);
assert.equal(gap({...menu,showSourcePlayback:true}),false);
assert.equal(gap({...menu,showSelectAllSongs:true}),false);
assert.equal(gap({...menu,showSaveCollection:true}),false);
assert.equal(gap({...menu,showSourcePlayback:true,showCollectionActions:true}),true);
assert.equal(gap({...menu,publicLink:'',collectionInformation:null}),false);
""".replace('EXPR',json.dumps(expression)))


class SummaryQtTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('PyQt5'),'Qt 5 required')
    def test_actual_summary_bindings_follow_progress_completion_and_removal(self):
        import os
        component=(ROOT/'qml/CollectionSummary.qml').read_text().replace('import Sailfish.Silica 1.0\n','').replace('Label {','Text {\n    id: summary',1)
        imports,body=component.split('Text {',1)
        qml=imports+'''Item {
 id: root
 width: 600
 property bool passed: false
 property var playlistResults: rows
 ListModel {id: rows}
 SNAPSHOT
 Text {BODY
 Component.onCompleted: {
  summary.header={creator:'Owner',year:'2024',total:3}
  summary.items=Qt.binding(function(){summary.revision; return root.playlistSnapshot()})
  summary.revision=Qt.binding(function(){return rows.count})
  rows.append({videoId:'abcdefghijk',playable:true,duration:'1:00'})
  if (summary.text!=='Owner · 2024 · Loaded: 1 of 3') throw Error(summary.text)
  rows.append({videoId:'abcdefghijk',playable:true,duration:'1:00'})
  rows.append({videoId:'12345678901',playable:true,duration:'2:00'})
  summary.complete=true
  if (summary.text!=='Owner · 2024 · Songs: 3 · Duration: 04:00') throw Error(summary.text)
  rows.remove(2);summary.header={creator:'Owner',total:2}
  if (summary.text!=='Owner · Songs: 2 · Duration: 02:00') throw Error(summary.text)
  rows.setProperty(0,'duration','')
  summary.header={creator:'Owner',total:2,duration:'Server duration'}
  if (summary.text!=='Owner · Songs: 2 · Duration: Server duration') throw Error(summary.text)
  passed=true
 }
}'''.replace('SNAPSHOT',qml_function('playlistSnapshot')).replace('BODY',body)
        script='''import sys
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtQml import QQmlComponent,QQmlEngine
app=QGuiApplication([]);engine=QQmlEngine();warnings=[]
engine.rootContext().setContextProperty('Theme',dict(horizontalPageMargin=20,fontSizeSmall=14,secondaryColor='gray'))
engine.warnings.connect(lambda errors:warnings.extend(e.toString() for e in errors))
c=QQmlComponent(engine);c.setData(sys.stdin.read().encode(),QUrl.fromLocalFile(sys.argv[1]))
p=c.create();assert p is not None,[e.toString() for e in c.errors()]
app.processEvents();assert p.property('passed'),warnings
assert not warnings,warnings
'''
        result=subprocess.run([sys.executable,'-c',script,str(ROOT/'qml/summary-probe.qml')],input=qml,
            capture_output=True,text=True,env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
