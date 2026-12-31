"""Schritt 1 (Mac, mit Internet): laedt alle Pakete fuer die Windows-exe und fuer die Mac-App."""
import argparse
import glob
import hashlib
import importlib
import os
import re
import subprocess
import sys
import zipfile
from email.parser import HeaderParser

from pakete import JE_VERSION, KIT, KIT_VERSION, PLATTFORM, PY_VERSIONEN, abbruch, fuer_alle, liste, paketordner, sage, ueberschrift


def pip(*args):
    return subprocess.run([sys.executable, "-m", "pip", *args, "--disable-pip-version-check"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          universal_newlines=True)


def ziel(version, plattform):
    t = version.replace(".", "")
    a = []
    for p in plattform:
        a += ["--platform", p]
    return a + ["--python-version", version, "--implementation", "cp", "--abi", "cp" + t, "--abi", "abi3", "--abi", "none", "--only-binary=:all:"]


def normal(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def rad_suchen(raeder, paket, version, fest):
    """Datei zu 'name==1.2.3' fuer eine Python-Version, oder None."""
    name, nr = paket.split("==")
    t = "cp" + version.replace(".", "")
    for f in sorted(glob.glob(os.path.join(raeder, "*.whl"))):
        teile = os.path.basename(f)[:-4].split("-")
        if normal(teile[0]) == normal(name) and teile[1] == nr and (paket in fest or teile[-3] == t):
            return f
    return None


def heil(datei):
    """Laesst sich das Paket vollstaendig lesen?"""
    try:
        with zipfile.ZipFile(datei) as z:
            return z.testzip() is None
    except (zipfile.BadZipFile, OSError, EOFError):
        return False


def markierungsmodul():
    """Name des Moduls, das Bedingungen wie python_version auswertet (steckt in jedem pip)."""
    for name in ("pip._vendor.packaging.markers", "packaging.markers"):
        try:
            importlib.import_module(name)
            return name
        except ImportError:
            pass
    abbruch("In diesem Python fehlt ein Teil von pip.", "Bitte Python von python.org installieren und erneut starten.")


def fehlende(raeder, version, system):
    """Prueft die Abhaengigkeiten aller Pakete so, wie sie auf dem Zielrechner gelten. pip bewertet Bedingungen wie
    "sys_platform" sonst nach dem Rechner, auf dem es gerade laeuft."""
    wurzel = markierungsmodul().rsplit(".", 1)[0]
    Requirement = importlib.import_module(wurzel + ".requirements").Requirement
    SpecifierSet = importlib.import_module(wurzel + ".specifiers").SpecifierSet
    umgebung = {"python_version": version, "python_full_version": version + ".9", "implementation_name": "cpython", "implementation_version": version + ".9",
                "platform_python_implementation": "CPython", "extra": ""}
    if system == "windows":
        umgebung.update(sys_platform="win32", os_name="nt", platform_system="Windows", platform_machine="AMD64", platform_release="10", platform_version="10.0.19045")
    else:
        umgebung.update(sys_platform="darwin", os_name="posix", platform_system="Darwin", platform_machine="arm64", platform_release="23.0.0", platform_version="Darwin")
    probleme, da, wuensche = [], {}, []
    for paket in liste(version, system):
        f = rad_suchen(raeder, paket, version, fuer_alle(system))
        if f is None:
            probleme.append(paket + " fehlt")
            continue
        with zipfile.ZipFile(f) as z:
            meta = next(n for n in z.namelist() if re.match(r"[^/]+\.dist-info/METADATA$", n))
            kopf = HeaderParser().parsestr(z.read(meta).decode("utf-8", "replace"))
        da[normal(kopf["Name"])] = kopf["Version"]
        if kopf["Requires-Python"] and not SpecifierSet(kopf["Requires-Python"]).contains(version + ".9"):
            probleme.append("%s laeuft nicht mit Python %s" % (paket, version))
        wuensche += [(paket, Requirement(r)) for r in kopf.get_all("Requires-Dist") or []]
    for paket, r in wuensche:
        if normal(r.name) == "glcontext":                 # das Programm laedt OpenGL ueber Qt, glcontext wird nicht benutzt
            continue
        if r.marker is not None and not r.marker.evaluate(umgebung):
            continue
        ist = da.get(normal(r.name))
        if ist is None:
            probleme.append("%s braucht %s" % (paket, r.name))
        elif not r.specifier.contains(ist, prereleases=True):
            probleme.append("%s braucht %s %s, geladen ist %s" % (paket, r.name, r.specifier, ist))
    return probleme


def laden(system, versionen, plattform):
    ordner = paketordner(system)
    raeder = os.path.join(ordner, "wheels")
    os.makedirs(raeder, exist_ok=True)
    fest = fuer_alle(system)
    auftraege = [(p, versionen[0]) for p in fest] + [(p, v) for v in versionen for p in JE_VERSION[v]]
    # Alte oder kaputte Dateien entfernen, richtige behalten: ein zweiter Lauf laedt nur, was fehlt
    behalten = {rad_suchen(raeder, p, v, fest) for p, v in auftraege}
    for f in glob.glob(os.path.join(raeder, "*")):
        if f not in behalten or not heil(f):
            os.remove(f)
    for i, (paket, v) in enumerate(auftraege, 1):
        text = "[%2d/%d] %s%s" % (i, len(auftraege), paket, "" if paket in fest else "  (Python %s)" % v)
        if rad_suchen(raeder, paket, v, fest):
            sage(text + "  - schon da")
            continue
        sage(text)
        r = pip("download", paket, "--no-deps", "-d", raeder, *ziel(v, plattform))
        if r.returncode or not rad_suchen(raeder, paket, v, fest):
            sage(r.stdout or "")
            abbruch("%s konnte nicht geladen werden." % paket, "Internetverbindung pruefen und Schritt 1 erneut starten.")
    for f in glob.glob(os.path.join(raeder, "*")):
        if not heil(f):
            abbruch("%s ist beschaedigt." % os.path.basename(f), "Bitte Schritt 1 erneut starten.")
    for v in versionen:
        probleme = fehlende(raeder, v, system)
        if probleme:
            abbruch("Fuer Python %s passt die Paketliste nicht:" % v, *probleme)
        sage("  Python %s: vollstaendig" % v)
    zeilen = []
    for wurzel, _o, dateien in os.walk(ordner):
        for d in dateien:
            if d.startswith(".") or d == "PRUEFSUMMEN.txt":
                continue
            p = os.path.join(wurzel, d)
            h = hashlib.sha256()
            with open(p, "rb") as f:
                for block in iter(lambda: f.read(1 << 20), b""):
                    h.update(block)
            zeilen.append("%s  %d  %s" % (h.hexdigest(), os.path.getsize(p), os.path.relpath(p, ordner).replace(os.sep, "/")))
    with open(os.path.join(ordner, "PRUEFSUMMEN.txt"), "w", newline="\n") as f:
        f.write("\n".join(sorted(zeilen, key=lambda z: z.split("  ")[2])) + "\n")
    return ordner, [z.split("  ")[2] for z in zeilen]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("versionen", nargs="*", help="Python-Versionen des Windows-PCs, z. B. 3.11")
    ap.add_argument("--mac-python", default="", help="Python-Version fuer die Mac-App")
    ap.add_argument("--plattform", action="append", help=argparse.SUPPRESS)      # nur zum Testen des Kits
    a = ap.parse_args()
    versionen = a.versionen or list(PY_VERSIONEN)
    for v in versionen:
        if v not in JE_VERSION:
            abbruch("Python %s wird nicht unterstuetzt." % v, "Moeglich sind: " + ", ".join(PY_VERSIONEN))
    if pip("--version").returncode:
        abbruch("pip fehlt in diesem Python.", "Bitte Python von python.org installieren und erneut starten.")
    ueberschrift("Offline-Build-Kit %s - Schritt 1: Windows-Pakete fuer Python %s" % (KIT_VERSION, ", ".join(versionen)))
    ordner, dateien = laden("windows", versionen, a.plattform or PLATTFORM["windows"])
    paket = os.path.join(KIT, "pakete_windows.zip")
    if os.path.exists(paket):
        os.remove(paket)
    with zipfile.ZipFile(paket, "w", zipfile.ZIP_STORED, allowZip64=True) as z:      # Wheels sind schon gepackt
        for rel in dateien + ["PRUEFSUMMEN.txt"]:
            z.write(os.path.join(ordner, rel.replace("/", os.sep)), rel)
    if a.mac_python in JE_VERSION:
        ueberschrift("Mac-Pakete fuer Python %s" % a.mac_python)
        laden("mac", [a.mac_python], a.plattform or PLATTFORM["mac"])
    ueberschrift("Fertig")
    sage("  Windows: pakete_windows.zip   %.1f MB   (%d Bytes)" % (os.path.getsize(paket) / 1e6, os.path.getsize(paket)))
    sage("    Den ganzen Projektordner (mit offline_build_kit) auf den Windows-PC kopieren. Die Ordner pakete_windows")
    sage("    und pakete_mac muessen nicht mit. Dort Schritt 2 und danach Schritt 3 starten.")
    if a.mac_python in JE_VERSION:
        sage("  Mac: jetzt ohne Internet   bash 4_mac_app_bauen.sh")
    else:
        sage("  Mac-App: uebersprungen, auf diesem Mac fehlt Python 3.11, 3.12 oder 3.13 fuer Apple-Chips.")


if __name__ == "__main__":
    main()
