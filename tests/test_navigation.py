"""Run the actual ApplicationWindow navigation with a page-stack double."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest
from test_replay import qml_function

ROOT=Path(__file__).resolve().parents[1]
NODE=shutil.which('node')


@unittest.skipUnless(NODE,'Node is needed for the QML JS harness')
class NavigationTests(unittest.TestCase):
    def check_js(self,assertions):
        source=(ROOT/'qml/harbour-felismusic.qml').read_text()
        start=source.index('    function navigate(')
        end=start+re.search(r'^    }$',source[start:],re.MULTILINE).end()
        setup=r'''
const assert=require('node:assert/strict'),vm=require('node:vm');
const library={objectName:'felismusic-library',contentY:40};
let pages=[library];
const calls=[];
const bridge={ready:true,accountBusy:false,accountName:'Test',queue:{count:5}};
function newPage(url,properties) {
    const names={'MainPage.qml':'library','SearchPage.qml':'search',
                 'QueuePage.qml':'queue','NavigationPage.qml':'navigation','AccountPage.qml':'account','CatalogPage.qml':'liked','LibraryPage.qml':'playlists','AboutPage.qml':'about','HelpPage.qml':'help'};
    return Object.assign({objectName:'felismusic-'+(url.endsWith('CatalogPage.qml') ? (properties.category.startsWith("upload_") ? "uploads" : properties.category) : names[url.split('/').pop()])},properties);
}
const pageStack={
    get currentPage(){return pages[pages.length-1];},
    find(predicate){return [...pages].reverse().find(predicate)||null;},
    pop(target){calls.push(['pop',target]);pages=pages.slice(0,pages.indexOf(target)+1);},
    push(url,properties){calls.push(['push',url]);const page=newPage(url,properties);pages.push(page);return page;},
    replaceAbove(root,url,properties){calls.push(['replaceAbove',url]);pages=pages.slice(0,pages.indexOf(root)+1);const page=newPage(url,properties);pages.push(page);return page;},
    replace(url,properties){calls.push(['replace',url]);const page=newPage(url,properties);pages[pages.length-1]=page;return page;},
};
const navigationPanel={opened:false,currentDestination:'',show(current){this.opened=true;this.currentDestination=current},close(){this.opened=false}};
const quickSound={close(){}};
const state={startupAccountRoutePending:true,loginHomeRoutePending:false,bridge,pageStack,navigationPanel,quickSound,qsTranslate:(context,text)=>text,Qt:{resolvedUrl:url=>url,inputMethod:{hide(){}}}};
state.app=state;vm.createContext(state);
'''
        setup += '\nvm.runInContext(' + json.dumps(qml_function('applyAccountRoute','qml/harbour-felismusic.qml')) + ',state);\n'
        navigation=(ROOT/'qml/Navigation.js').read_text().replace('.pragma library', '')
        setup += '\nvm.runInContext(' + json.dumps(navigation) + ',state); state.Navigation={available:state.available};\n'
        result=subprocess.run([NODE,'-e',setup+'\nvm.runInContext('+json.dumps(source[start:end])+',state);\n'+assertions],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_signed_out_start_waits_for_account_check_then_opens_account_once(self):
        self.check_js('''
bridge.accountName='';bridge.accountBusy=true;
state.applyAccountRoute();assert.equal(calls.length,0);
bridge.accountBusy=false;pageStack.busy=true;
state.applyAccountRoute();assert.equal(calls.length,0);
pageStack.busy=false;state.applyAccountRoute();
assert.equal(pageStack.currentPage.objectName,'felismusic-account');
assert.equal(state.startupAccountRoutePending,false);
state.applyAccountRoute();assert.equal(calls.length,1);
state.navigate('search');assert.equal(pageStack.currentPage.objectName,'felismusic-search');
state.applyAccountRoute();assert.equal(pageStack.currentPage.objectName,'felismusic-search');
''')

    def test_saved_account_stays_on_library_without_account_flash(self):
        self.check_js('''
bridge.accountBusy=true;state.applyAccountRoute();assert.equal(calls.length,0);
bridge.accountBusy=false;state.applyAccountRoute();
assert.equal(pageStack.currentPage,library);assert.equal(calls.length,0);
assert.equal(state.startupAccountRoutePending,false);
''')

    def test_login_success_returns_to_existing_library_only_after_stack_settles(self):
        self.check_js('''
state.startupAccountRoutePending=false;
pages.push({objectName:'felismusic-account'},{objectName:'login'});
state.loginHomeRoutePending=true;pageStack.busy=true;
state.applyAccountRoute();assert.equal(pages.length,3);
pageStack.busy=false;state.applyAccountRoute();
assert.equal(pageStack.currentPage,library);assert.equal(pages.length,1);
assert.equal(state.loginHomeRoutePending,false);
state.applyAccountRoute();assert.equal(calls.length,1);
''')

    def test_cancel_or_failed_verification_does_not_open_library(self):
        self.check_js('''
bridge.accountName='';state.applyAccountRoute();
const account=pageStack.currentPage;state.applyAccountRoute();
assert.equal(pageStack.currentPage,account);
bridge.accountBusy=true;state.applyAccountRoute();
bridge.accountBusy=false;state.applyAccountRoute();
assert.equal(pageStack.currentPage,account);assert.equal(calls.length,1);
''')

    def test_failed_bridge_initialization_does_not_start_account_navigation(self):
        self.check_js('''
bridge.ready=false;bridge.accountBusy=false;bridge.accountName='';
state.applyAccountRoute();assert.equal(calls.length,0);
assert.equal(state.startupAccountRoutePending,true);
''')

    def test_library_route_restores_existing_root_without_duplicate_or_scroll_reset(self):
        self.check_js('''
pages.push({objectName:'album-detail'});
assert.equal(state.navigate('library'),true);
assert.equal(pages.length,1);
assert.equal(pageStack.currentPage,library);
assert.equal(library.contentY,40);
state.navigate('library');
assert.equal(calls.length,1);
''')

    def test_existing_search_is_reused_with_query_and_scroll(self):
        self.check_js('''
const search={objectName:'felismusic-search',query:'Artist',contentY:800};
pages.push(search,{objectName:'album-detail'});
state.navigate('search');
assert.equal(pages.length,2);
assert.equal(pageStack.currentPage,search);
assert.equal(search.query,'Artist');
assert.equal(search.contentY,800);
assert.equal(calls[0][0],'pop');
''')

    def test_hub_replaces_detail_stack_with_direct_destination(self):
        self.check_js('''
const detail={objectName:'album-detail',contentY:120};
pages.push(detail);
state.navigate('navigation');
assert.equal(pageStack.currentPage,detail);
assert.equal(navigationPanel.opened,true);
assert.equal(pages.length,2);
state.navigate('search');
assert.equal(calls[0][0],'replaceAbove');
assert.equal(pages.length,2);
assert.equal(pages[0],library);
assert.equal(pageStack.currentPage.objectName,'felismusic-search');
assert.equal(pages.some(p=>p.objectName==='felismusic-navigation'),false);
''')

    def test_hub_marks_source_section_and_repeated_open_is_noop(self):
        self.check_js('''
pages.push({objectName:'felismusic-search'});
state.navigate('navigation');
assert.equal(navigationPanel.currentDestination,'search');
state.navigate('navigation');
assert.equal(calls.length,0);
assert.equal(pages.length,2);
assert.equal(navigationPanel.opened,true);
''')

    def test_repeated_queue_access_does_not_grow_stack_or_change_queue(self):
        self.check_js('''
state.navigate('queue');
const queuePage=pageStack.currentPage;
state.navigate('queue');
assert.equal(pages.length,2);
assert.equal(calls.length,1);
pages.push({objectName:'info'});
state.navigate('queue');
assert.equal(pageStack.currentPage,queuePage);
assert.equal(pages.length,2);
assert.equal(bridge.queue.count,5);
''')

    def test_unavailable_or_invalid_destination_leaves_stack_intact(self):
        self.check_js('''
assert.equal(state.navigate('__proto__'),false);
assert.equal(state.navigate('unknown'),false);
bridge.accountName='';
assert.equal(state.navigate('profiles'),false);
assert.equal(state.navigate('podcasts'),false);bridge.accountName='Test';
bridge.accountName='';assert.equal(state.navigate('uploads'),false);bridge.accountName='Test';
bridge.ready=false;
assert.equal(state.navigate('search'),false);
bridge.ready=true;bridge.accountBusy=true;
assert.equal(state.navigate('search'),false);
assert.equal(pages.length,1);
assert.equal(calls.length,0);
''')


    def test_account_is_reused_without_starting_authentication_or_changing_playback(self):
        self.check_js('''
const detail={objectName:'album-detail'};
pages.push(detail);
state.navigate('account');
const account=pageStack.currentPage;
assert.equal(account.objectName,'felismusic-account');
assert.equal(pages[1],detail);
state.navigate('account');
assert.equal(calls.length,1);
pages.push({objectName:'info'});
state.navigate('account');
assert.equal(pageStack.currentPage,account);
assert.equal(pages.length,3);
assert.equal(bridge.queue.count,5);
''')


    def test_liked_destination_sets_category_and_reuses_existing_page(self):
        self.check_js('''
state.navigate('navigation');
state.navigate('liked');
const liked=pageStack.currentPage;
assert.equal(liked.category,'liked');
assert.equal(liked.objectName,'felismusic-liked');
assert.equal(pages.length,2);
liked.contentY=700;
pages.push({objectName:'album-detail'});
state.navigate('liked');
assert.equal(pageStack.currentPage,liked);
assert.equal(liked.contentY,700);
assert.equal(pages.length,2);
''')

    def test_liked_destination_is_blocked_without_verified_ready_account(self):
        self.check_js('''
bridge.accountName='';
assert.equal(state.navigate('liked'),false);
bridge.accountName='Test';bridge.accountBusy=true;
assert.equal(state.navigate('liked'),false);
bridge.accountBusy=false;bridge.ready=false;
assert.equal(state.navigate('liked'),false);
assert.equal(calls.length,0);
''')

    def test_history_and_mixes_use_personal_routes_and_reuse_pages(self):
        self.check_js('''
for (const destination of ['history','mixes']) {
 state.navigate('navigation');state.navigate(destination);
 const selected=pageStack.currentPage;
 assert.equal(selected.category,destination);
 assert.equal(selected.objectName,'felismusic-'+destination);
 selected.contentY=650;pages.push({objectName:'mix-detail'});
 state.navigate(destination);assert.equal(pageStack.currentPage,selected);
 assert.equal(selected.contentY,650);
}
''')

    def test_history_and_mixes_require_ready_verified_account(self):
        self.check_js('''
for (const destination of ['history','mixes']) {
 bridge.accountName='';assert.equal(state.navigate(destination),false);
 bridge.accountName='Test';bridge.accountBusy=true;
 assert.equal(state.navigate(destination),false);
 bridge.accountBusy=false;bridge.ready=false;
 assert.equal(state.navigate(destination),false);
 bridge.ready=true;
}
assert.equal(calls.length,0);
''')

    def test_all_catalog_routes_and_playlists_are_direct_and_bounded(self):
        self.check_js("""
for (let pass=0;pass<3;pass++) {
    for (const destination of ['playlists','songs','albums','artists','mixes','history','search','queue','liked','uploads','profiles','podcasts']) {
        pages.push({objectName:'detail'});
        state.navigate('navigation');
        assert.equal(state.navigate(destination),true);
        assert.equal(pageStack.currentPage.objectName,'felismusic-'+destination);
        assert.equal(pages.length,2);
        assert.equal(pages[0],library);
    }
}
assert.equal(bridge.queue.count,5);
""")

    def test_uploads_navigation_reuses_the_current_section_and_requires_account(self):
        self.check_js("""
assert.equal(state.navigate('uploads'),true);
assert.equal(pages.at(-1).objectName,'felismusic-uploads');
assert.equal(pages.at(-1).category,'upload_albums');
const uploads=pages.at(-1);uploads.category='upload_artists';
pages.push({objectName:'detail'});
assert.equal(state.navigate('uploads'),true);assert.equal(pages.at(-1),uploads);
assert.equal(uploads.category,'upload_artists');
bridge.accountName='';assert.equal(state.navigate('uploads'),false);
""")

    def test_hub_order_and_personal_sections_require_account(self):
        self.check_js("""
assert.deepEqual(Array.from(state.entries(),x=>x.destination),
 ['queue','liked','playlists','songs','albums','artists','mixes','profiles','podcasts','uploads','history','search']);
for (const destination of ['profiles','podcasts'])
 assert.equal(state.available(destination,bridge),true);
bridge.queue.count=0;
assert.equal(state.navigate('queue'),true);
assert.equal(pageStack.currentPage.objectName,'felismusic-queue');
bridge.accountName='';
for (const destination of ['playlists','songs','albums','artists','profiles','podcasts','uploads'])
 assert.equal(state.navigate(destination),false);
assert.equal(state.navigate('about'),true);
""")
    def test_new_liked_visit_marks_cached_list_for_refresh_only_on_navigation(self):
        self.check_js('''
const liked={objectName:'felismusic-liked',catalogDirty:false,selectedSongIndices:[1]};
pages.push(liked);
state.navigate('liked');assert.equal(liked.catalogDirty,false);
pages.push({objectName:'song-info'});
state.navigate('liked');assert.equal(liked.catalogDirty,true);
assert.equal(pageStack.currentPage,liked);
assert.deepEqual(liked.selectedSongIndices,[1]);
''')

    def test_help_available_before_login_preserves_underlying_page(self):
        self.check_js("""
const previous={objectName:'felismusic-account'};pages.push(previous);
bridge.ready=false;bridge.accountBusy=true;bridge.accountName='';
assert.equal(state.navigate('help'),true);
assert.equal(calls.at(-1)[0],'push');
assert.equal(pageStack.currentPage.objectName,'felismusic-help');
assert.equal(pages.at(-2),previous);
state.navigate('help');assert.equal(calls.length,1);
""")
