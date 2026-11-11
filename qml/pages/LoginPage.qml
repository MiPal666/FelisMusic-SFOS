import QtQuick 2.6
import Sailfish.Silica 1.0
import Sailfish.WebView 1.0
import Sailfish.WebEngine 1.0
import ".."

WebViewPage {
    id: page
    property var backend
    property bool initialLoadStarted: false
    property bool completed: false
    property int attempts: 0
    property real webScale: 1.5
    property string statusText: qsTr("Sign in with Google. FelisMusic will return when your account is verified.")
    allowedOrientations: Orientation.All

    function startInitialLoad() {
        if (initialLoadStarted || !WebEngine.initialized)
            return
        applyWebScale()
        initialLoadStarted = true
        browser.url = "https://music.youtube.com/"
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

    // URL is a hint to check, never proof of a signed-in account.
    Timer {
        interval: 5000
        repeat: true
        running: page.status === PageStatus.Active && !page.completed && page.attempts < 12
        onTriggered: {
            if (!browser.loading && /^https:\/\/music\.youtube\.com(?:\/|$)/.test(String(browser.url)))
                page.verify()
        }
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
                enabled: !backend.loginBusy
                onClicked: page.verify()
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
        privateMode: false
        desktopMode: false
        downloadsEnabled: false
        Component.onCompleted: page.startInitialLoad()
    }
    Connections {
        target: WebEngine
        onInitialized: page.startInitialLoad()
    }
    Connections {
        target: backend
        onLoginSucceeded: {
            page.completed = true
            browser.url = "about:blank"
            pageStack.pop()
        }
        onLoginFailed: {
            page.statusText = qsTr("Account not verified yet. Finish sign-in or tap Check sign-in to retry.")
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
