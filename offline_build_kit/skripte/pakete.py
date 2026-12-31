"""Gemeinsame Angaben des Offline-Build-Kits: Paketlisten, Ordner, kleine Helfer (nur Standardbibliothek)."""
import os
import sys

KIT_VERSION = "1.0.1"
PROGRAMM = "Virtueller-Chemiebaukasten-MK1"
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY_VERSIONEN = ("3.11", "3.12", "3.13")
SYSTEM = os.environ.get("KIT_SYSTEM") or ("mac" if sys.platform == "darwin" else "windows")   # KIT_SYSTEM nur zum Testen

# Fuer alle Python-Versionen und beide Systeme gleich
GEMEINSAM = ["PySide6-Essentials==6.12.1", "shiboken6==6.12.1", "pyinstaller==6.22.3", "pyinstaller-hooks-contrib==2026.11",
             "altgraph==0.17.5", "packaging==26.4", "setuptools==84.2.1"]
# PyInstaller braucht je System eigene Helfer. pip wuerde beim Laden nach dem falschen System gehen, daher ausdruecklich.
JE_SYSTEM = {"windows": ["pefile==2024.8.26", "pywin32-ctypes==0.2.3"], "mac": ["macholib==1.16.4"]}
# Diese Pakete gibt es je Python-Version einzeln (muss zu requirements.txt im Projekt passen).
JE_VERSION = {
    "3.11": ["numpy==2.4.6", "moderngl==5.13.0"],
    "3.12": ["numpy==2.5.3", "moderngl==5.13.0"],
    "3.13": ["numpy==2.5.3", "moderngl==5.13.0"],
}
PLATTFORM = {"windows": ["win_amd64"], "mac": ["macosx_14_0_arm64", "macosx_14_0_universal2", "macosx_11_0_arm64", "macosx_10_13_universal2"]}


def fuer_alle(system):
    """Pakete, die nicht von der Python-Version abhaengen."""
    return GEMEINSAM + JE_SYSTEM[system]


def liste(version, system):
    return fuer_alle(system) + JE_VERSION[version]


def paketordner(system=SYSTEM):
    return os.path.join(KIT, "pakete_" + system)


def arbeitsordner():
    """Ordner fuer Venv und Build. Auf dem Mac ausserhalb des Kits: iCloud haengt sonst Zusatzdaten an die Dateien, und
    die App laesst sich nicht signieren. Unter Windows weicht das Kit nur bei sehr langen Pfaden aus (Grenze 260 Zeichen)."""
    if SYSTEM == "mac":
        return os.path.join(os.path.expanduser("~"), "Library", "Caches", "ChemiebaukastenKit")
    o = os.path.join(KIT, "arbeit")
    if os.name == "nt" and len(o) > 90:
        o = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "ChemiebaukastenKit")
    return o


def venv_python():
    v = os.path.join(arbeitsordner(), "venv")
    return os.path.join(v, "Scripts", "python.exe") if os.name == "nt" else os.path.join(v, "bin", "python")


def sage(text=""):
    """Ausgabe, die auch in alten Windows-Konsolen nicht an Umlauten scheitert."""
    try:
        print(text, flush=True)
    except UnicodeEncodeError:
        print(text.encode("ascii", "replace").decode("ascii"), flush=True)


def ueberschrift(text):
    sage()
    sage("=" * 70)
    sage(" " + text)
    sage("=" * 70)


def abbruch(*zeilen):
    sage()
    sage("FEHLER: " + zeilen[0])
    for z in zeilen[1:]:
        sage("  " + z)
    sys.exit(1)
