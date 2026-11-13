import QtQuick 2.6
import Sailfish.Silica 1.0
import Sailfish.WebView 1.0
import Sailfish.WebEngine 1.0
import ".."

WebViewPage {
    id: page
    PageWatermark { }
    property var backend
    property bool initialLoadStarted: false
    property bool completed: false
    property bool handoff: false
    readonly property string loginUrl: "https://accounts.google.com/ServiceLogin?service=youtube&continue="
        + encodeURIComponent("https://music.youtube.com/")
    property int attempts: 0
    property real webScale: 1.5
    property string statusText: qsTr("Sign in with Google. FelisMusic will return when your account is verified.")
    allowedOrientations: Orientation.All

    function finishSignIn() {
        if (completed) return
        completed = true
        browser.stop()
        browser.url = "about:blank"
        // ApplicationWindow returns to Library after the stack is idle.
        // Do not pop here: it would briefly reveal Account and race that route.
    }

    function startInitialLoad() {
        if (initialLoadStarted || !WebEngine.initialized)
            return
        applyWebScale()
        initialLoadStarted = true
        browser.url = loginUrl
    }

    function applyWebScale() {
        // Scale Gecko CSS pixels, including hit testing and page layout.
        // A QML Item.scale would only magnify/crop the rendered surface.
        WebEngineSettings.pixelRatio = Theme.pixelRatio * webScale
    }

    onWebScaleChanged: {
        if (initialLoadStarted)
            applyWebScale()
    }

    function verify() {
        if (!completed && !backend.loginBusy) {
            attempts += 1
            statusText = qsTr("Verifying account…")
            backend.verifyWebview()
        }
    }

    function returnedFromGoogle(url) {
        // The return URL only starts the existing cookie/API verification. Never
        // read the Google form or treat the redirect as an authenticated account.
        if (completed || handoff || !initialLoadStarted
                || !/^https:\/\/music\.youtube\.com(?:\/|$)/.test(String(url))) return
        handoff = true
        attempts = 0
        statusText = qsTr("Verifying account…")
        browser.stop()
    }

    function retryVerification() {
        attempts = 0
        verify()
    }

    function returnToGoogle() {
        if (completed) return
        backend.cancelLogin()
        handoff = false
        attempts = 0
        statusText = qsTr("Sign in with Google. FelisMusic will return when your account is verified.")
        browser.url = loginUrl
    }

    Timer {
        interval: 2000
        repeat: true
        running: page.status === PageStatus.Active && page.handoff && !page.completed && page.attempts < 12
        onTriggered: page.verify()
    }
    SilicaFlickable {
        id: loginControls
        width: parent.width
        height: toolbar.height
        contentHeight: toolbar.height
        BrowseMenu { backend: page.backend }
        Column {
            id: toolbar
            width: parent.width
            spacing: Theme.paddingSmall
            PageHeader { title: qsTr("Sign in") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                text: page.statusText
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
            }
            ComboBox {
                visible: !page.handoff
                width: parent.width
                label: qsTr("Web size")
                currentIndex: 2
                menu: ContextMenu {
                    MenuItem { text: "100 %" }
                    MenuItem { text: "125 %" }
                    MenuItem { text: "150 %" }
                }
                onCurrentIndexChanged: {
                    if (currentIndex >= 0 && currentIndex <= 2)
                        page.webScale = [1.0, 1.25, 1.5][currentIndex]
                }
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: backend.loginBusy ? qsTr("Verifying account…") : qsTr("Check sign-in")
                visible: page.handoff
                enabled: !backend.loginBusy
                onClicked: page.retryVerification()
            }
        }
    }
    WebView {
        id: browser
        anchors.top: loginControls.bottom
        anchors.topMargin: Theme.paddingSmall
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        visible: !page.handoff && !page.completed
        onUrlChanged: page.returnedFromGoogle(url)
        privateMode: false
        desktopMode: false
        downloadsEnabled: false
        Component.onCompleted: page.startInitialLoad()
    }
    Column {
        anchors.top: loginControls.bottom
        anchors.topMargin: Theme.paddingLarge
        width: parent.width
        visible: page.handoff && !page.completed
        spacing: Theme.paddingLarge
        BusyIndicator {
            anchors.horizontalCenter: parent.horizontalCenter
            size: BusyIndicatorSize.Large
            running: backend.loginBusy || page.attempts < 12
        }
        Label {
            x: Theme.horizontalPageMargin
            width: parent.width - 2 * x
            text: qsTr("Finishing sign-in. Your Google account is checked before it is saved.")
            wrapMode: Text.Wrap
            font.pixelSize: Theme.fontSizeSmall
            color: Theme.secondaryColor
        }
        Button {
            anchors.horizontalCenter: parent.horizontalCenter
            text: qsTr("Return to Google sign-in")
            onClicked: page.returnToGoogle()
        }
    }
    Connections {
        target: WebEngine
        onInitialized: page.startInitialLoad()
    }
    Connections {
        target: backend
        onLoginSucceeded: page.finishSignIn()
        onLoginFailed: {
            page.statusText = page.handoff && page.attempts < 12
                ? qsTr("Finishing sign-in…")
                : qsTr("Account not verified yet. Try checking again or return to Google sign-in.")
        }
    }
    onStatusChanged: {
        if (status === PageStatus.Deactivating && !completed)
            backend.cancelLogin()
    }
    Component.onDestruction: {
        if (!completed)
            backend.cancelLogin()
    }
}
