"""Startdatei von Virtueller Chemiebaukasten MK1.

Aufruf:  Virtueller-Chemiebaukasten-MK1 [Datei.labor] [--software] [--selbsttest [Protokolldatei]]"""
import os
import sys


def fehler_mitschreiben(ordner):
    """Unerwartete Fehler landen in fehler.log im Datenordner, die exe hat keine Konsole."""
    import traceback

    def haken(art, wert, spur):
        text = "".join(traceback.format_exception(art, wert, spur))
        try:
            os.makedirs(ordner, exist_ok=True)
            p = os.path.join(ordner, "fehler.log")
            if os.path.exists(p) and os.path.getsize(p) > 500_000:
                os.remove(p)
            with open(p, "a", encoding="utf-8") as f:
                f.write(text + "\n")
        except OSError:
            pass
        if sys.stderr is not None:
            sys.stderr.write(text)
    sys.excepthook = haken


def main():
    if "--software" in sys.argv:
        os.environ["QT_OPENGL"] = "software"
    if "--selbsttest" in sys.argv:
        from chemiebaukasten.selbsttest import laufen
        i = sys.argv.index("--selbsttest")
        return laufen(sys.argv[i + 1] if len(sys.argv) > i + 1 else None)

    from PySide6.QtCore import QCoreApplication, QLocale, QStandardPaths, Qt
    from PySide6.QtGui import QSurfaceFormat
    from PySide6.QtWidgets import QApplication

    from chemiebaukasten import DATEI_NAME, __version__
    from chemiebaukasten.ansicht3d import oberflaechenformat
    from chemiebaukasten.fenster import Hauptfenster, dunkle_titelleiste
    from chemiebaukasten.thema import QSS
    from chemiebaukasten.umzug import uebernehmen

    if "--software" in sys.argv:
        QCoreApplication.setAttribute(Qt.AA_UseSoftwareOpenGL)
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Chemiebaukasten.MK1")
    QSurfaceFormat.setDefaultFormat(oberflaechenformat())
    QCoreApplication.setOrganizationName("Virtueller-Chemiebaukasten")
    QCoreApplication.setApplicationName(DATEI_NAME)
    QCoreApplication.setApplicationVersion(__version__)
    QLocale.setDefault(QLocale(QLocale.German, QLocale.Germany))
    app = QApplication(sys.argv)
    uebernehmen()
    fehler_mitschreiben(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    app.setStyleSheet(QSS)
    dateien = [a for a in sys.argv[1:] if a.lower().endswith(".labor") and os.path.exists(a)]
    f = Hauptfenster(laden=not dateien)
    f.show()
    dunkle_titelleiste(f)
    if dateien:
        f.lade_datei(dateien[0])
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
