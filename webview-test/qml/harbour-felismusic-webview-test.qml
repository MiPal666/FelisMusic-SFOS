import QtQuick 2.6
import Sailfish.Silica 1.0
import Sailfish.WebView 1.0
import Sailfish.WebEngine 1.0

ApplicationWindow {
    allowedOrientations: defaultAllowedOrientations
    initialPage: Component {
        WebViewPage {
            id: page
            allowedOrientations: Orientation.All
            property bool initialLoadStarted: false

            function startInitialLoad() {
                if (initialLoadStarted || !WebEngine.initialized)
                    return
                initialLoadStarted = true
                browser.url = "https://music.youtube.com/"
            }

            Column {
                id: toolbar
                width: parent.width
                spacing: Theme.paddingSmall
                PageHeader { title: "FelisMusic · přihlášení" }
                Label {
                    x: Theme.horizontalPageMargin
                    width: parent.width - 2 * x
                    text: "Přihlas se do YouTube Music. Potom ověř svoji knihovnu a spusť test znovu."
                    wrapMode: Text.Wrap
                    font.pixelSize: Theme.fontSizeExtraSmall
                    color: Theme.secondaryColor
                }
                Row {
                    anchors.horizontalCenter: parent.horizontalCenter
                    spacing: Theme.paddingMedium
                    Button {
                        text: "Zpět"
                        enabled: browser.canGoBack
                        onClicked: browser.goBack()
                    }
                    Button {
                        text: "YouTube Music"
                        onClicked: browser.load("https://music.youtube.com/")
                    }
                }
                Label {
                    x: Theme.horizontalPageMargin
                    width: parent.width - 2 * x
                    // Show only the current host, never a sign-in query/token.
                    text: String(browser.url).split("/")[2] || ""
                    font.pixelSize: Theme.fontSizeExtraSmall
                    color: Theme.secondaryColor
                    truncationMode: TruncationMode.Fade
                }
            }

            WebView {
                id: browser
                anchors.top: toolbar.bottom
                anchors.topMargin: Theme.paddingSmall
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                privateMode: false
                downloadsEnabled: false
                // No script injection, UA spoofing or browser-cookie imports.
                Component.onCompleted: page.startInitialLoad()
            }
            Connections {
                target: WebEngine
                onInitialized: page.startInitialLoad()
            }
        }
    }
    cover: Component {
        CoverBackground {
            Label {
                anchors.centerIn: parent
                width: parent.width - 2 * Theme.paddingMedium
                text: "FelisMusic\nTest přihlášení"
                wrapMode: Text.Wrap
                horizontalAlignment: Text.AlignHCenter
                color: Theme.highlightColor
            }
        }
    }
}
