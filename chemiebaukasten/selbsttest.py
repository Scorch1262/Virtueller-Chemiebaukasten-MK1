"""Selbsttest für die fertige exe und Mac-App: rechnet Versuche durch, öffnet das Fenster und zeichnet ein Bild."""
import os
import sys
import tempfile
import time
import traceback


def pruefen(schreibe):
    import numpy as np

    from . import APP_NAME, DATEI_NAME, __version__
    from .chemie import Inhalt
    from .labor import Labor
    from .stoffe import chemikalie_portion
    from .versuche import VERSUCHE, starte

    fehler = []

    def soll(name, ok, wert=""):
        schreibe(f"[{'OK' if ok else 'FEHLER'}] {name} {wert}")
        if not ok:
            fehler.append(name)

    schreibe(f"{APP_NAME} v{__version__} · Python {sys.version.split()[0]} · {sys.platform}")
    t0 = time.time()

    def misch(*z):
        i = Inhalt()
        for s, m, *k in z:
            i.zugeben(chemikalie_portion(s, m, *k))
        return i
    for name, i, ph in (("Salzsäure 0,1 mol/l", misch(("hcl", 100, 0.1)), 1.0), ("Essigsäure 0,1 mol/l", misch(("essig", 100, 0.1)), 2.9),
                        ("Ammoniak 0,1 mol/l", misch(("nh3", 100, 0.1)), 11.1), ("Natronlauge 0,1 mol/l", misch(("naoh", 100, 0.1)), 13.0)):
        soll(f"pH {name}", abs(i.ph() - ph) < 0.15, f"{i.ph():.2f}")

    def spiele(key, grenze=240):
        s = starte(key)
        s.auto, tempo, t = True, 1.0, 0.0
        while (s.auto or s.laeuft) and t < grenze:
            if s.tempo is not None:
                tempo, s.tempo = s.tempo, None
            s.labor.schritt(1 / 30, tempo)
            s.takt(1 / 30)
            t += 1 / 30
        return s
    s = spiele("titration")
    v = np.array([(q[5], q[2]) for q in s.g["becher"].verlauf if q[2] is not None])
    d = np.diff(v[:, 1])
    um = v[int(np.argmax(np.where(v[1:, 0] > 5, d, 0))), 0]
    soll("Titration: Umschlag bei 20 ml", abs(um - 20) < 0.8, f"{um:.1f} ml")
    s = spiele("destillation")
    i = s.g["vorlage"].inhalt
    anteil = i["EtOH"] * 58.4 / max(i.volumen(), 1e-6)
    soll("Destillation: Ethanol reichert sich an", i.volumen() > 20 and anteil > 0.6, f"{i.volumen():.0f} ml, {anteil * 100:.0f} %")
    soll("Destillation: Farbstoff bleibt im Kolben", i["Rot"] < 1e-12)
    s = spiele("wasserstoff")
    soll("Gas im Kolbenprober nachgewiesen", any("Knallgas" in j["titel"] for j in s.labor.journal))
    s = spiele("elefant")
    soll("Schaum quillt über", len(s.labor.partikel.aktive()) > 60, f"{len(s.labor.partikel.aktive())} Flocken")
    # freie Reaktionen außerhalb der Versuche
    from . import reaktionen
    from .labor import zugabe

    def frei(z, sek):
        i = misch(*z)
        for _ in range(int(sek * 15)):
            i.schritt(1 / 15)
            i.heizen(0, 1 / 15)
        return i
    soll("Freie Reaktion: Kupfer in Salpetersäure", frei([("kupfer", 4), ("hno3", 30, 14.0)], 20)["Cu"] > 0.02)
    soll("Freie Reaktion: Chlorreiniger und Säure", "chlorgas" in frei([("naclo", 40, 0.7), ("hcl", 20, 1.0)], 3).gemeldet)
    i = frei([("eisenp", 5), ("schwefel", 3)], 1)
    reaktionen.zuenden(i)
    for _ in range(300):
        i.schritt(1 / 15)
    soll("Freie Reaktion: Eisen und Schwefel", i["FeS"] > 0.06)
    # Gase und Schläuche
    l = Labor()
    a, b = l.neu("becher600", -11), l.neu("becher600", 10)
    a.werte["heben"] = 12.0
    a.inhalt.zugeben(chemikalie_portion("wasser", 300))
    l.lagen()
    h = l.schlauch(a, b)
    h.ansaugen(l)
    for _ in range(240):
        l.schritt(1 / 30)
    soll("Schlauch: Heber läuft", 40 < b.inhalt.volumen() < 150 and abs(a.inhalt.volumen() + b.inhalt.volumen() + h.inhalt.volumen() - 300) < 2, f"{b.inhalt.volumen():.0f} ml")
    l = Labor()
    a = l.neu("becher250")
    a.inhalt.zugeben(chemikalie_portion("hcl", 80, 3.0))
    l.stuecke_einwerfen(a, "Zn_s", 0.08)
    for _ in range(240):
        l.schritt(1 / 30)
    soll("Wasserstoff wird angezeigt", a.bild.abgabe.get("H2", 0) > 0.3 and bool(l.gaszeichen), f"{a.bild.abgabe.get('H2', 0) * 60:.0f} ml/min")
    zu = reaktionen.sperre(frei([("kno3", 5), ("schwefel", 2)], 1))
    soll("Gesperrte Mischung mit Begründung und Warnhinweis", zu is not None and bool(zu[0].grund and zu[0].warnung))
    # Stoffe über die Formel
    from . import formel
    from .stoffe import CHEMIKALIEN
    wasser = formel.suche("H2O")
    soll("Formel H2O", bool(wasser.treffer) and CHEMIKALIEN[wasser.treffer[0]].name.startswith("Wasser") and abs(wasser.formel.masse - 18.02) < 0.01, f"{wasser.formel.masse:.2f} g/mol")
    salz = next(k for k in formel.suche("Co(NO3)2").treffer if CHEMIKALIEN[k].art == "fest")
    soll("Formel Co(NO3)2 aus Ionen", frei([(salz, 2), ("wasser", 50)], 40)["Co"] > 0.005)
    soll("Unbekannte Formel als eigener Stoff", not formel.suche("XeF4").treffer and formel.eigener_stoff("XeF4", "Probe") in CHEMIKALIEN)
    knall = Labor()
    g = knall.neu("becher250")
    zugabe(knall, g, "wasser", 120)
    zugabe(knall, g, "natrium", 5)
    for _ in range(1200):
        knall.schritt(1 / 30)
        if g not in knall.geraete:
            break
    soll("Zu viel Natrium zerreißt das Glas", len(knall.scherben) > 10)
    d = s.labor.als_dict()
    l = Labor()
    l.aus_dict(d)
    soll("Speichern und Laden", len(l.geraete) == len(s.labor.geraete) and abs(l.geraete[0].inhalt.masse() - s.labor.geraete[0].inhalt.masse()) < 0.01)

    from PySide6.QtCore import QCoreApplication, QEvent, QEventLoop, QObject
    from PySide6.QtGui import QSurfaceFormat
    from PySide6.QtWidgets import QApplication, QWidget

    from . import grafik
    from . import thema as T
    from .ansicht3d import oberflaechenformat
    from .fenster import Hauptfenster
    from .geraete import TYPEN
    fehlt = [t.key for t in TYPEN.values() if t.gruppe and not os.path.isfile(T.asset("vorschau", t.key + ".png"))]
    soll("Bilder liegen bei", not fehlt and os.path.isfile(T.asset("icon.png")), " ".join(fehlt))
    soll("Lizenztexte liegen bei", os.path.isfile(os.path.join(T.datenordner(), "LIZENZEN.md")) and os.path.isfile(os.path.join(T.datenordner(), "lizenzen", "LGPL-3.0.txt")))
    schreibe(f"[INFO] Grafiktreiber: {grafik.zustand['gefunden'] or 'nicht vorab geprüft'}{' → Software-Grafik' if grafik.zustand['software'] else ''}")
    if QApplication.instance() is None:
        QSurfaceFormat.setDefaultFormat(oberflaechenformat())
        QCoreApplication.setOrganizationName("Chemiebaukasten-Selbsttest")
        QCoreApplication.setApplicationName(DATEI_NAME)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setStyle("Fusion")
    app.setStyleSheet(T.QSS)

    class Fensterzaehler(QObject):
        """Merkt sich alles, was beim Aufbau als eigenes Fenster erscheint."""
        zahl = 0

        def eventFilter(self, o, e):
            if e.type() == QEvent.Show and isinstance(o, QWidget) and o.isWindow():
                self.zahl += 1
            return False
    zaehler = Fensterzaehler()
    app.installEventFilter(zaehler)
    f = Hauptfenster(laden=False)
    app.removeEventFilter(zaehler)
    soll("Kein Fensterflackern beim Start", zaehler.zahl == 0, str(zaehler.zahl) if zaehler.zahl else "")
    f.autosichern = False
    f.sicht.qualitaet = "niedrig"
    f.sicht.fehler.disconnect()
    f.resize(1280, 800)
    f.show()

    def warte(sek):
        t = time.time()
        while time.time() - t < sek:
            app.processEvents(QEventLoop.AllEvents, 20)
            time.sleep(0.005)
    f.versuch_bauen(VERSUCHE[0])
    f._schritt()
    warte(6.0 if grafik.zustand["software"] else 2.0)
    soll("Fenster geöffnet", f.isVisible() and f.k_versuch.isVisibleTo(f) and len(f.labor.geraete) == 5)
    f.versuch_bauen(next(v for v in VERSUCHE if v.key == "heber"))
    f._schritt()
    warte(4.0 if grafik.zustand["software"] else 1.5)
    f.sicht.waehle_schlauch(f.labor.schlaeuche[0])
    soll("Schlauch auswählbar und einstellbar", f.l_schlauch is not None and bool(f.l_schlauch.text()))
    f.entfernen()
    soll("Schlauch entfernt", not f.labor.schlaeuche)
    f.zurueck()
    f.zurueck()
    f.versuch_bauen(VERSUCHE[3])
    f.zurueck()
    soll("Rückgängig", len(f.labor.geraete) == 5)
    n = len(f.labor.geraete)
    f.such.setText("KBr")
    f.stoff_auf_tisch(f.formelkasten.erg.treffer[0], -30, 8)
    soll("Formelfeld stellt ein Gefäß hin", len(f.labor.geraete) == n + 1 and f.popup is not None)
    f.abbrechen()
    f.zurueck()
    f.such.clear()
    if f.sicht.zeichner is None:
        # Unter Windows springt die Software-Grafik ein, dort muss immer ein Bild da sein. Sonst zählt nur ein zu alter Treiber nicht als Fehler.
        grund = f.sicht.grund
        soll("3D-Ansicht startet", sys.platform != "win32" and (not grund or "Requested OpenGL version" in grund), grafik.erklaere(grund)[1].replace("\n", " · ") if grund else "ohne OpenGL-Fenster nicht prüfbar")
    else:
        z = f.sicht.zeichner
        schreibe(f"[INFO] Grafik: {z.info['GL_RENDERER']} · OpenGL {z.info['GL_VERSION']} · Kantenglättung {z.hoechstens}×")
        b = f.sicht.grabFramebuffer()
        p = [b.pixelColor(int(b.width() * x), int(b.height() * y)) for x in np.linspace(0.05, 0.95, 25) for y in np.linspace(0.05, 0.95, 25)]
        h = np.array([(q.red(), q.green(), q.blue()) for q in p], float)
        soll("3D-Bild gezeichnet", h.mean() > 12 and h.std() > 8, f"Helligkeit {h.mean():.0f}, Streuung {h.std():.0f}")
        l = f.labor
        l.scherben, l.scherben_stand, l.feuerbaelle = knall.scherben, knall.scherben_stand, [[np.array([0.0, 6.0, 0.0]), 0.1, 1.0, (1.0, 0.6, 0.1, 0.5)]]
        g = l.neu("abdampf", 20, 6)
        g.inhalt.zugeben(chemikalie_portion("ethanol", 30))
        reaktionen.zuenden(g.inhalt)
        warte(4.0 if grafik.zustand["software"] else 0.6)
        soll("Feuer und Scherben gezeichnet", g.inhalt.feuer > 0 and z.scherben_vao is not None)
        soll("Keine OpenGL-Fehler", z.ctx.error == "GL_NO_ERROR")
    f.close()
    warte(0.2)
    schreibe(f"Dauer {time.time() - t0:.0f} s · {'ALLES IN ORDNUNG' if not fehler else str(len(fehler)) + ' FEHLER'}")
    return fehler


def laufen(datei=None):
    zeilen = []
    pfad = os.path.abspath(datei) if datei else None

    def schreibe(t):
        zeilen.append(t)
        try:
            print(t, flush=True)
        except (UnicodeEncodeError, AttributeError, OSError, ValueError):
            pass
        if pfad:
            with open(pfad, "w", encoding="utf-8") as f:
                f.write("\n".join(zeilen) + "\n")
    if pfad is None and sys.stdout is None:
        pfad = os.path.join(tempfile.gettempdir(), "chemiebaukasten_selbsttest.log")
    try:
        code = 1 if pruefen(schreibe) else 0
    except Exception:
        schreibe(traceback.format_exc())
        code = 1
    sys.stdout and sys.stdout.flush()
    os._exit(code)                                       # ohne Umweg über das Aufräumen der Grafiktreiber
