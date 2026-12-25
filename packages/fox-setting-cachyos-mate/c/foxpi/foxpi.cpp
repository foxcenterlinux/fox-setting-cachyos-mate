// Fox — CachyOS Package Installer в нашата тема: подменя Look.qml (добавя тема FoxGlass)
// и пуска прозрачен прозорец, за да мине матовото стъкло на Compiz. Зарежда се с LD_PRELOAD.
#include <QtCore/QResource>
#include <QtCore/QString>
#include <QtCore/QFile>
#include <QtQuick/QQuickWindow>
#include <dlfcn.h>
#include <cstdio>
#include <cstdlib>

static bool gotovo = false;

bool qRegisterResourceData(int v, const unsigned char *t, const unsigned char *n, const unsigned char *d)
{
    using F = bool (*)(int, const unsigned char *, const unsigned char *, const unsigned char *);
    static F real = (F) dlsym(RTLD_NEXT, "_Z21qRegisterResourceDataiPKhS0_S0_");
    if (!gotovo) {
        gotovo = true;   // нашият файл се записва пръв — при търсене печели той
        QResource::registerResource(QString::fromUtf16(FOXRCC));
        QQuickWindow::setDefaultAlphaBuffer(true);
    }
    bool r = real(v, t, n, d);
    if (getenv("FOXPI_DBG")) {
        QFile f(QStringLiteral(":/qt/qml/CachyOS/PackageInstaller/Look.qml"));
        f.open(QIODevice::ReadOnly);
        fprintf(stderr, "foxpi: look=%d fox=%d\n", (int) f.size(), (int) f.readAll().contains("foxglass"));
    }
    return r;
}
