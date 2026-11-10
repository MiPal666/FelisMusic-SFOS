"""Run the actual ApplicationWindow navigation with a page-stack double."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest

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
                 'QueuePage.qml':'queue','NavigationPage.qml':'navigation','AccountPage.qml':'account','CatalogPage.qml':'liked'};
    return Object.assign({objectName:'felismusic-'+(url.endsWith('CatalogPage.qml') ? properties.category : names[url.split('/').pop()])},properties);
}
const pageStack={
    get currentPage(){return pages[pages.length-1];},
    find(predicate){return [...pages].reverse().find(predicate)||null;},
    pop(target){calls.push(['pop',target]);pages=pages.slice(0,pages.indexOf(target)+1);},
    push(url,properties){calls.push(['push',url]);const page=newPage(url,properties);pages.push(page);return page;},
    replace(url,properties){calls.push(['replace',url]);const page=newPage(url,properties);pages[pages.length-1]=page;return page;},
};
const state={bridge,pageStack,Qt:{resolvedUrl:url=>url}};
vm.createContext(state);
'''
        result=subprocess.run([NODE,'-e',setup+'\nvm.runInContext('+json.dumps(source[start:end])+',state);\n'+assertions],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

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

    def test_hub_replaces_itself_with_new_destination_preserving_source_page(self):
        self.check_js('''
const detail={objectName:'album-detail',contentY:120};
pages.push(detail);
state.navigate('navigation');
assert.equal(pageStack.currentPage.objectName,'felismusic-navigation');
assert.equal(pages.length,3);
state.navigate('search');
assert.equal(calls[1][0],'replace');
assert.equal(pages.length,3);
assert.equal(pages[1],detail);
assert.equal(pageStack.currentPage.objectName,'felismusic-search');
assert.equal(pages.some(p=>p.objectName==='felismusic-navigation'),false);
''')

    def test_hub_marks_source_section_and_repeated_open_is_noop(self):
        self.check_js('''
pages.push({objectName:'felismusic-search'});
state.navigate('navigation');
assert.equal(pageStack.currentPage.currentDestination,'search');
state.navigate('navigation');
assert.equal(calls.length,1);
assert.equal(pages.length,3);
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
bridge.queue.count=0;
assert.equal(state.navigate('queue'),false);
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
