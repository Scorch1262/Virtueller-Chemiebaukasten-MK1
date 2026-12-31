"""Das Programm hieß bis v1.3.0 Chemie-Labor-MK1. Beim ersten Start unter dem neuen Namen werden Einstellungen und letzter Stand übernommen."""
import os
import shutil

ALT_FIRMA, ALT_NAME = "Chemie-Labor", "Chemie-Labor-MK1"


def uebernehmen():
    """Kopiert einmalig, die alten Daten bleiben liegen. Rückgabe: Liste dessen, was übernommen wurde."""
    from PySide6.QtCore import QSettings, QStandardPaths
    was = []
    neu, alt = QSettings(), QSettings(QSettings.defaultFormat(), QSettings.UserScope, ALT_FIRMA, ALT_NAME)
    for q in (neu, alt):
        q.setFallbacksEnabled(False)                       # auf dem Mac sonst mit den Einstellungen des Systems vermischt
    if not neu.allKeys():
        for k in alt.allKeys():
            neu.setValue(k, alt.value(k))
            was.append(k)
        neu.sync()
    ziel = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
    if ziel:
        quelle = os.path.join(os.path.dirname(os.path.dirname(ziel)), ALT_FIRMA, ALT_NAME, "letzter_stand.labor")
        stand = os.path.join(ziel, "letzter_stand.labor")
        if os.path.isfile(quelle) and not os.path.exists(stand):
            try:
                os.makedirs(ziel, exist_ok=True)
                shutil.copy2(quelle, stand)
                was.append("letzter_stand.labor")
            except OSError:
                pass
    return was
