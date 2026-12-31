"""Programm ohne Internet bauen, pruefen und als ZIP ablegen (Schritt 3 unter Windows, Teil von Schritt 4 auf dem Mac)."""
import glob
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

from pakete import KIT, KIT_VERSION, PROGRAMM, SYSTEM, abbruch, arbeitsordner, sage, ueberschrift, venv_python

SPEC = PROGRAMM + ".spec"
NICHT = {".git", "build", "dist", "paket", "offline_build_kit", "__pycache__", ".venv"}


def projekt_holen(ziel):
    """Projekt aus dem umgebenden Ordner oder aus der neuesten Projekt-ZIP nach arbeit/projekt kopieren."""
    if os.path.isdir(ziel):
        shutil.rmtree(ziel)
    eltern = os.path.dirname(KIT)
    if os.path.isfile(os.path.join(eltern, SPEC)):
        sage("Projekt: " + eltern)
        shutil.copytree(eltern, ziel, ignore=lambda o, n: [x for x in n if x in NICHT])
        return ziel
    zips = [z for o in (KIT, eltern) for z in glob.glob(os.path.join(o, "[Cc]hemie-[Ll]abor*.zip"))
            if not re.search(r"-(windows|mac-apple-chip|offline-build-kit)\.zip$", z.lower())]
    if not zips:
        abbruch("Das Projekt wurde nicht gefunden.", "Entweder den ganzen Projektordner mit dem Kit darin kopieren",
                "oder die Projekt-ZIP (%s-v...zip) neben das Kit legen." % PROGRAMM)
    quelle = max(zips, key=os.path.getmtime)
    sage("Projekt: " + quelle)
    with zipfile.ZipFile(quelle) as z:
        z.extractall(ziel)
    for wurzel, _ordner, dateien in os.walk(ziel):
        if SPEC in dateien:
            return wurzel
    abbruch("In der ZIP-Datei fehlt %s - ist es die Projekt-ZIP?" % SPEC)


def ablauf(text, befehl, ordner, protokoll, zeitlimit=1800, umgebung=None):
    sage()
    sage(text + " ...")
    t = time.time()
    with open(protokoll, "ab") as f:
        f.write(("\n===== %s =====\n" % text).encode())
        f.flush()
        try:
            r = subprocess.run(befehl, cwd=ordner, stdout=f, stderr=subprocess.STDOUT, timeout=zeitlimit, env=umgebung).returncode
        except subprocess.TimeoutExpired:
            r = "Zeitlimit"
    sage("  %s (%.0f s)" % ("in Ordnung" if r == 0 else "FEHLGESCHLAGEN: %s" % r, time.time() - t))
    return r


def ende(datei, n=25):
    try:
        with open(datei, encoding="utf-8", errors="replace") as f:
            for z in f.read().splitlines()[-n:]:
                sage("  | " + z)
    except OSError:
        pass


def main():
    mac = SYSTEM == "mac"
    was = "Mac-App" if mac else "exe"
    ueberschrift("Offline-Build-Kit %s - %s bauen" % (KIT_VERSION, was))
    py = venv_python()
    if not os.path.isfile(py):
        abbruch("Die Umgebung fehlt.", "Bitte zuerst 2_win10_pakete_installieren.bat ausfuehren.")
    arbeit = arbeitsordner()
    protokoll = os.path.join(arbeit, "build.log")
    if os.path.exists(protokoll):
        os.remove(protokoll)
    projekt = projekt_holen(os.path.join(arbeit, "projekt"))
    with open(os.path.join(projekt, "chemielabor", "__init__.py"), encoding="utf-8") as f:
        version = re.search(r'__version__ = "([^"]+)"', f.read()).group(1)
    sage("Version: " + version)

    umg = dict(os.environ, PYTHONIOENCODING="utf-8", PYINSTALLER_CONFIG_DIR=os.path.join(arbeit, "pyinstaller"))
    test = os.path.join(arbeit, "selbsttest.log")
    if ablauf("Teste das Programm vor dem Bauen", [py, PROGRAMM + ".py", "--selbsttest", test], projekt, protokoll, 900, umg):
        ende(test)
        ende(protokoll)
        abbruch("Der Selbsttest ist fehlgeschlagen.", "Protokoll: " + protokoll)
    if ablauf("Baue die %s (dauert einige Minuten)" % was, [py, "-m", "PyInstaller", "--noconfirm", "--clean", SPEC], projekt, protokoll, umgebung=umg):
        ende(protokoll)
        abbruch("PyInstaller ist fehlgeschlagen.", "Protokoll: " + protokoll)
    dist = os.path.join(projekt, "dist")
    app = os.path.join(dist, PROGRAMM + ".app")
    if mac and sys.platform == "darwin":
        start = os.path.join(app, "Contents", "MacOS", PROGRAMM)
        if ablauf("Signiere die App", ["codesign", "--force", "--deep", "--sign", "-", app], projekt, protokoll):
            ende(protokoll)
            abbruch("Die App liess sich nicht signieren.", "Einmal mit Internet ausfuehren:  xcode-select --install")
    else:
        start = os.path.join(dist, PROGRAMM + (".exe" if os.name == "nt" else ""))
    if not os.path.isfile(start):
        abbruch("Das fertige Programm fehlt nach dem Bauen.", "Oft hat ein Virenscanner es geloescht. Den Ordner", arbeit,
                "als Ausnahme eintragen und den Schritt erneut starten.")
    if os.path.exists(test):
        os.remove(test)
    if ablauf("Teste das fertige Programm", [start, "--selbsttest", test], arbeit, protokoll, 900, umg):
        ende(test)
        abbruch("Das fertige Programm startet nicht richtig.", "Protokoll: " + protokoll)
    ende(test, 3)

    aus = os.path.join(KIT, "ausgabe")
    os.makedirs(aus, exist_ok=True)
    name = "%s-v%s-%s" % (PROGRAMM, version, "Mac-Apple-Chip" if mac else "Windows")
    ziel = os.path.join(aus, name + ".zip")
    if os.path.exists(ziel):
        os.remove(ziel)
    if mac and sys.platform == "darwin":                  # ditto erhaelt Verknuepfungen und Signatur der App
        ordner = os.path.join(arbeit, name)
        if os.path.isdir(ordner):
            shutil.rmtree(ordner)
        os.makedirs(ordner)
        subprocess.check_call(["ditto", app, os.path.join(ordner, PROGRAMM + ".app")])
        for d in ("README.md", "LIZENZEN.md"):
            shutil.copy2(os.path.join(projekt, d), ordner)
        for o in ("docs", "lizenzen"):
            shutil.copytree(os.path.join(projekt, o), os.path.join(ordner, o))
        subprocess.check_call(["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", ordner, ziel])
        fertig = os.path.join(aus, PROGRAMM + ".app")
        if os.path.isdir(fertig):
            shutil.rmtree(fertig)
        subprocess.check_call(["ditto", app, fertig])
    else:
        fertig = shutil.copy2(start, aus)
        with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(start, name + "/" + os.path.basename(start))
            for d in ("README.md", "LIZENZEN.md"):
                z.write(os.path.join(projekt, d), name + "/" + d)
            for o in ("docs", "lizenzen"):
                for d in sorted(os.listdir(os.path.join(projekt, o))):
                    z.write(os.path.join(projekt, o, d), "%s/%s/%s" % (name, o, d))
    ueberschrift("Fertig")
    sage("  Programm: " + fertig)
    sage("  ZIP:      %s  (%.0f MB)" % (ziel, os.path.getsize(ziel) / 1e6))


if __name__ == "__main__":
    sys.exit(main())
