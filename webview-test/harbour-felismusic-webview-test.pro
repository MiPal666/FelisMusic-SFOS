TARGET = harbour-felismusic-webview-test
CONFIG += sailfishapp_no_deploy_qml sailfishapp c++11
SOURCES += src/main.cpp
qml_root.files = qml/harbour-felismusic-webview-test.qml
qml_root.path = /usr/share/$${TARGET}/qml
INSTALLS += qml_root
SAILFISHAPP_ICONS = 86x86 108x108 128x128 172x172
DISTFILES += harbour-felismusic-webview-test.desktop \
             qml/harbour-felismusic-webview-test.qml \
             rpm/harbour-felismusic-webview-test.spec LICENSE
