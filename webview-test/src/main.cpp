#include <sailfishapp.h>
#include <QGuiApplication>
#include <QQuickView>
#include <QScopedPointer>
#include <QStandardPaths>
#include <QDir>
#include <QFile>
#include <QDebug>
#include <QUrl>

int main(int argc, char *argv[])
{
    QScopedPointer<QGuiApplication> app(SailfishApp::application(argc, argv));
    app->setOrganizationName(QStringLiteral("cz.feliscatus"));
    app->setApplicationName(QStringLiteral("felismusic"));
    // Let the platform select the paths whitelisted for this Sailjail identity.
    const QStandardPaths::StandardLocation locations[] = {
        QStandardPaths::AppConfigLocation, QStandardPaths::AppDataLocation,
        QStandardPaths::CacheLocation
    };
    for (QStandardPaths::StandardLocation location : locations) {
        const QString path = QStandardPaths::writableLocation(location);
        if (!QDir().mkpath(path))
            return 1;
        QFile::setPermissions(path, QFile::ReadOwner | QFile::WriteOwner | QFile::ExeOwner);
        qDebug() << "FelisMusic app directory:" << path;
    }
    QScopedPointer<QQuickView> view(SailfishApp::createView());
    view->setSource(QUrl(QStringLiteral("file:///usr/share/harbour-felismusic-webview-test/qml/harbour-felismusic-webview-test.qml")));
    if (view->status() == QQuickView::Error)
        return 1;
    view->show();
    return app->exec();
}
