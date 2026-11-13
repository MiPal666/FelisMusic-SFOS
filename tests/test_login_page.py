"""Production mobile login transitions; no Google form or cookie interception."""
import json
import shutil
import subprocess
import unittest
from test_replay import qml_function


@unittest.skipUnless(shutil.which('node'), 'Node required for the QML JS harness')
class LoginPageTests(unittest.TestCase):
    def check_js(self, assertions):
        methods='\n'.join(qml_function(name,'qml/pages/LoginPage.qml') for name in (
            'startInitialLoad','applyWebScale','verify','returnedFromGoogle',
            'retryVerification','returnToGoogle','finishSignIn'))
        setup=r'''
const vm=require('node:vm'),assert=require('node:assert/strict');
const calls=[];
const state={initialLoadStarted:false,completed:false,handoff:false,attempts:0,webScale:1.5,
 statusText:'',loginUrl:'https://accounts.google.com/ServiceLogin?service=youtube&continue='+encodeURIComponent('https://music.youtube.com/'),
 WebEngine:{initialized:true},WebEngineSettings:{},Theme:{pixelRatio:2},qsTr:s=>s,
 browser:{url:'about:blank',stop(){calls.push('stop-web')}},
 backend:{loginBusy:false,verifyWebview(){calls.push('verify');this.loginBusy=true},cancelLogin(){calls.push('cancel');this.loginBusy=false}}};
state.page=state;vm.createContext(state);
'''
        script=setup+'\nvm.runInContext('+json.dumps(methods)+',state);\n'+assertions
        result=subprocess.run(['node','-e',script],text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_starts_google_login_once_after_engine_initialization(self):
        self.check_js('''
state.WebEngine.initialized=false;state.startInitialLoad();assert.equal(state.browser.url,'about:blank');
state.WebEngine.initialized=true;state.startInitialLoad();
const url=new URL(state.browser.url);
assert.equal(url.origin,'https://accounts.google.com');assert.equal(url.pathname,'/ServiceLogin');
assert.equal(url.searchParams.get('service'),'youtube');
assert.equal(url.searchParams.get('continue'),'https://music.youtube.com/');
assert.equal(state.WebEngineSettings.pixelRatio,3);
state.browser.url='https://accounts.google.com/challenge';state.startInitialLoad();
assert.equal(state.browser.url,'https://accounts.google.com/challenge');
''')

    def test_return_hides_and_stops_ytm_without_claiming_account_is_verified(self):
        self.check_js('''
state.startInitialLoad();state.returnedFromGoogle('https://music.youtube.com/?authuser=0');
assert.equal(state.handoff,true);assert.equal(state.completed,false);
assert.deepEqual(calls,['stop-web']); // No cookies/API success is inferred from the URL.
state.verify();assert.deepEqual(calls,['stop-web','verify']);
assert.equal(state.attempts,1);assert.equal(state.completed,false);
state.returnedFromGoogle('https://music.youtube.com/library');
assert.equal(state.attempts,1);assert.equal(calls.filter(v=>v==='stop-web').length,1);
''')

    def test_google_challenges_and_lookalike_urls_never_trigger_handoff(self):
        self.check_js('''
state.startInitialLoad();
for (const url of ['https://accounts.google.com/challenge','http://music.youtube.com/',
 'https://music.youtube.com.evil.invalid/','https://music.youtube.com@evil.invalid/',
 'https://evil.invalid/?next=https://music.youtube.com/']) {
 state.returnedFromGoogle(url);assert.equal(state.handoff,false);
}
assert.deepEqual(calls,[]);
''')

    def test_busy_and_completed_state_reject_duplicate_verification(self):
        self.check_js('''
state.startInitialLoad();state.returnedFromGoogle('https://music.youtube.com/');
state.verify();state.verify();assert.equal(state.attempts,1);
state.backend.loginBusy=false;state.completed=true;state.verify();
state.returnedFromGoogle('https://music.youtube.com/');
assert.equal(state.attempts,1);assert.equal(calls.filter(v=>v==='verify').length,1);
''')

    def test_native_retry_does_not_reload_the_full_music_website(self):
        self.check_js('''
state.startInitialLoad();state.returnedFromGoogle('https://music.youtube.com/');
state.attempts=12;const url=state.browser.url;
state.retryVerification();assert.equal(state.attempts,1);
assert.equal(state.browser.url,url);assert.equal(state.handoff,true);
assert.equal(calls.at(-1),'verify');assert.equal(state.completed,false);
''')

    def test_return_to_google_cancels_old_verification_before_new_navigation(self):
        self.check_js('''
state.startInitialLoad();state.returnedFromGoogle('https://music.youtube.com/');state.verify();
state.returnToGoogle();assert.equal(calls.at(-1),'cancel');
assert.equal(state.browser.url,state.loginUrl);assert.equal(state.handoff,false);
assert.equal(state.attempts,0);assert.equal(state.backend.loginBusy,false);
state.completed=true;const count=calls.length;state.returnToGoogle();assert.equal(calls.length,count);
''')

    def test_success_clears_webview_without_competing_page_pop_or_cancellation(self):
        self.check_js('''
state.startInitialLoad();state.finishSignIn();
assert.equal(state.completed,true);assert.equal(state.browser.url,'about:blank');
assert.equal(calls.filter(v=>v==='stop-web').length,1);
state.finishSignIn();assert.equal(calls.filter(v=>v==='stop-web').length,1);
state.verify();state.returnToGoogle();assert.equal(calls.includes('cancel'),false);
''')
