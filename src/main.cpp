#include <sailfishapp.h>
#include "felismusic_version.h"
#include "sessionsecrets.h"
#include <QCoreApplication>
#include <QGuiApplication>
#include <QQuickView>
#include <QQmlContext>
#include <QLocale>
#include <QTranslator>
#include <QUrl>
#include <QScopedPointer>
#include <sys/stat.h>

int main(int argc, char *argv[])
{
    // Keep newly created Gecko databases and application files owner-only.
    ::umask(0077);
    QScopedPointer<QGuiApplication> app(SailfishApp::application(argc, argv));
    app->setApplicationName(QStringLiteral("felismusic"));
    app->setOrganizationName(QStringLiteral("cz.feliscatus"));
    app->setApplicationVersion(QStringLiteral(FELISMUSIC_VERSION));
    // The installation directory follows the RPM name, independently of the
    // Qt settings identity (cz.feliscatus/felismusic).
    const QUrl resources(QStringLiteral("file:///usr/share/harbour-felismusic/"));
    QTranslator translation;
    translation.load(resources.resolved(QUrl(QStringLiteral("translations/harbour-felismusic-")
                     + QLocale::system().name().left(2) + QStringLiteral(".qm"))).toLocalFile());
    app->installTranslator(&translation);
    SessionSecrets secrets;
    QObject::connect(app.data(), &QCoreApplication::aboutToQuit,
                     &secrets, &SessionSecrets::shutdown);
    QScopedPointer<QQuickView> view(SailfishApp::createView());
    view->rootContext()->setContextProperty(QStringLiteral("pythonImportPath"),
        resources.resolved(QUrl(QStringLiteral("python"))).toLocalFile());
    view->rootContext()->setContextProperty(QStringLiteral("fcmVersion"), app->applicationVersion());
    view->setSource(resources.resolved(QUrl(QStringLiteral("qml/harbour-felismusic.qml"))));
    if (view->status() == QQuickView::Error)
        return 1;
    view->show();
    return app->exec();
}
