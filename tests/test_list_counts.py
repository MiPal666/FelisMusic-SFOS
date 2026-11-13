"""Named list totals, progressive states and model teardown on actual Qt5."""
import importlib.util
import unittest
import test_navigation_panel as navigation


@unittest.skipUnless(importlib.util.find_spec('PyQt5'), 'Qt5 bindings required')
class ListCountsTests(unittest.TestCase):
    run_qml = navigation.NavigationPanelTests.run_qml

    def test_mixed_results_refresh_replace_remove_and_keep_no_model_objects(self):
        self.run_qml('''
 ListModel { id: rows }
 ListCount { id: count; sourceModel:rows; kind:"songs"; partial:true }
 Timer {
  interval:20;running:true;repeat:true;property int phase:0
  onTriggered: {
   if(phase===0) {
    check(count.text==="Loaded songs: 0","empty progressive result")
    rows.append({kind:"song"});rows.append({kind:"upload_song"});rows.append({kind:"video"})
    rows.append({kind:"artist"});rows.append({kind:"episode"});rows.append({kind:"song"})
   }
   if(phase===1) {
    check(count.text==="Loaded songs: 3 · Loaded videos: 1 · Loaded artists: 1 · Loaded episodes: 1",count.text)
    count.partial=false
    check(count.text==="Songs: 3 · Videos: 1 · Artists: 1 · Episodes: 1",count.text)
    var old=count.totals;rows.clear();rows.append({kind:"upload_album"})
    check(old.songs===3,"plain aggregate survives model clear")
   }
   if(phase===2) {check(count.text==="Albums: 1",count.text);rows.remove(0)}
   if(phase===3) {
    check(count.text==="Songs: 0",count.text)
    count.sourceModel=null;count.kind="playlists";count.count=7
    check(count.text==="Playlists: 7",count.text)
    stop();passed=true
   }
   phase++
  }
 }
''')

    def test_czech_counts_cover_all_catalog_types_and_partial_zero(self):
        self.run_qml('''
 ListCount {id:count;count:225;kind:"upload_artists"}
 Component.onCompleted: {
  check(count.text==="Interpreti: 225",count.text)
  count.partial=true;check(count.text==="Načteno interpretů: 225",count.text)
  count.partial=false
  var kinds=["songs","liked","history","upload_songs","albums","upload_albums","singles","playlists","mixes","profiles","podcasts","episodes","videos","outputs"]
  var titles=["Skladby","Skladby","Skladby","Skladby","Alba","Alba","Singly","Playlisty","Mixy","Profily","Podcasty","Epizody","Videa","Zvukové výstupy"]
  for(var i=0;i<kinds.length;i++) {
   count.kind=kinds[i];check(count.text===titles[i]+": 225",count.text)
  }
  count.count=0;count.kind="all";check(count.text==="Výsledky: 0",count.text)
  passed=true
 }
''',translate=True)

    def test_detail_summary_names_releases_episodes_and_preserves_song_availability(self):
        self.run_qml('''
 CollectionSummary {id:summary;itemKind:"albums";songs:false;items:[{},{}];complete:true}
 Component.onCompleted: {
  check(summary.text==="Alba: 2",summary.text)
  summary.itemKind="singles";check(summary.text==="Singly: 2",summary.text)
  summary.itemKind="episodes";summary.complete=false
  check(summary.text==="Načteno epizod: 2",summary.text)
  summary.itemKind="songs";summary.songs=true;summary.header={total:4}
  check(summary.text==="Načteno skladeb: 2 / 4",summary.text)
  summary.items=[{playable:true,duration:"1:00"},{playable:false,duration:"1:00"}]
  summary.complete=true
  check(summary.text.indexOf("Dostupné skladby: 1 z 4")>=0,summary.text)
  passed=true
 }
''',translate=True)
