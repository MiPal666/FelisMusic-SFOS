// Python C API must precede Qt headers: Qt defines the slots macro.
#include <Python.h>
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
#include <cstring>

int main(int argc, char *argv[])
{
    // Keep newly created Gecko databases and application files owner-only.
    ::umask(0077);
    // Sailjail exposes our executable but not /usr/bin/python3. Run only
    // the fixed, RPM-owned validation script in a fresh embedded interpreter.
    if (argc > 1 && std::strcmp(argv[1], "--validate-ytdlp") == 0) {
        if (argc != 6)
            return 2;
        char isolated[] = "-I";
        char noBytecode[] = "-B";
        char script[] = "/usr/share/harbour-felismusic/python/felismusic/ytdlp_probe.py";
        char *pythonArgs[] = {argv[0], isolated, noBytecode, script,
                              argv[2], argv[3], argv[4], argv[5], nullptr};
        return Py_BytesMain(8, pythonArgs);
    }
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
