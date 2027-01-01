"""Erzeugt die Bilder für das README in docs/. Nötig: Pillow und OpenGL. Aufruf: python tools/bilder_bauen.py"""
import os
import sys
import time

import numpy as np
from PIL import Image
from PySide6.QtCore import QCoreApplication, QEventLoop, QLocale, QPoint, QPointF, QRectF, QSettings, QSizeF
from PySide6.QtGui import QPainter, QSurfaceFormat
from PySide6.QtWidgets import QApplication, QWidget

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HIER)
from chemiebaukasten.ansicht3d import oberflaechenformat  # noqa: E402
from chemiebaukasten.fenster import Hauptfenster  # noqa: E402
from chemiebaukasten.labor import Labor  # noqa: E402
from chemiebaukasten.thema import QSS  # noqa: E402
from chemiebaukasten.versuche import NACH_KEY, Spieler  # noqa: E402
from chemiebaukasten.zeichner import Kamera  # noqa: E402

AUS = os.path.join(HIER, "docs")
os.makedirs(AUS, exist_ok=True)
QSurfaceFormat.setDefaultFormat(oberflaechenformat())
QLocale.setDefault(QLocale(QLocale.German, QLocale.Germany))
QCoreApplication.setOrganizationName("Chemiebaukasten-Bilder")
QCoreApplication.setApplicationName("Bilder")
app = QApplication(sys.argv[:1])
app.setStyle("Fusion")
app.setStyleSheet(QSS)
QSettings().clear()
f = Hauptfenster(laden=False)
f.autosichern = False
f.resize(1560, 940)
f.show()
s = f.sicht


def warte(sek):
    t = time.time()
    while time.time() - t < sek:
        app.processEvents(QEventLoop.AllEvents, 20)
        time.sleep(0.002)


def vor(sek, tempo=1.0):
    for _ in range(int(sek * 30)):
        s.labor.schritt(1 / 30, tempo)
        f._takt(1 / 30)


def foto(name):
    s.qualitaet = "hoch"
    s.kam_ziel, k = None, s.kam_ziel
    if k is not None:
        s.kam.ziel, s.kam.abstand, s.kam.gier, s.kam.nick = k
    s.fps = 60.0
    warte(1.5)
    s.fps = 60.0
    f._auffrischen()
    f.l_zeit.setText(f.l_zeit.text().split("   ")[0])     # Bildrate dieses Rechners sagt nichts aus
    s.unter_maus = None
    b = f.grab()
    p = QPainter(b)
    p.drawImage(QRectF(QPointF(s.mapTo(f, QPoint(0, 0))), QSizeF(s.size())), s.grabFramebuffer())
    for c in s.children():
        if isinstance(c, QWidget) and c.isVisible():
            p.drawPixmap(s.mapTo(f, c.pos()), c.grab())
    p.end()
    b.save(os.path.join(AUS, name))
    s.qualitaet = "niedrig"
    print(name)


def bild(labor, kam, w, h, hell=1.0):
    s.makeCurrent()
    z = s.zeichner
    z.schritte, z.samples, z.skalierung, z.hell, z.groesse = 60, 4, 1.0, hell, (0, 0)
    t = z.ctx.texture((w, h), 4)
    fb = z.ctx.framebuffer([t])
    k = Kamera()
    k.ziel, k.abstand, k.gier, k.nick = np.array(kam[0], float), kam[1], kam[2], kam[3]
    z.zeichne(labor, k, fb, w, h)
    d = np.frombuffer(fb.read(components=4), np.uint8).reshape(h, w, 4)[::-1, :, :3].copy()
    fb.release()
    t.release()
    z.groesse = (0, 0)
    s.doneCurrent()
    return Image.fromarray(d)


def spiele(key, schritt, mehr):
    l = Labor()
    q = Spieler(NACH_KEY[key], l)
    q.auto, tempo, t, rest = True, 1.0, 0.0, None
    while t < 400:
        if q.tempo is not None:
            tempo, q.tempo = q.tempo, None
        l.schritt(1 / 30, tempo)
        q.takt(1 / 30)
        t += 1 / 30
        if q.nr >= schritt and rest is None:
            q.auto, rest = False, mehr
        if rest is not None:
            rest -= 1 / 30
            if rest <= 0:
                break
    return l


s.qualitaet = "niedrig"
warte(0.5)
# 1. Destillation im Fenster
f.versuch_bauen(NACH_KEY["destillation"])
for d, t in ((2, 1), (2, 1), (12, 10), (9, 5)):
    f._schritt()
    vor(d, t)
foto("uebersicht.png")
# 2. Titration mit Kurve
f.versuch_bauen(NACH_KEY["titration"])
for d, t in ((7, 1), (6, 1), (6, 2), (6, 3), (3, 1), (5, 3)):
    f._schritt()
    vor(d, t)
foto("titration.png")
# 3. eigener Aufbau mit Gerätekatalog und Mengenfenster
f.neu()
for k in ("heizplatte", "becher250", "erlen250", "stativ", "scheide"):
    f.geraet_dazu(k)
l = s.labor
h, b, e, st, sch = l.geraete
h.x, h.z, e.x, e.z, st.x, st.z = -10, 0, 9, 7, 7, -8
st.werte["hoehe"] = 34.0
l.verbinden(b, h, 0)
from chemiebaukasten.stoffe import CHEMIKALIEN, chemikalie_portion  # noqa: E402
b.inhalt.zugeben(chemikalie_portion("cuso4l", 140, 0.5))
e.inhalt.zugeben(chemikalie_portion("wasser", 90))
e.inhalt.zugeben(chemikalie_portion("fecl3l", 12, 0.1))
sch.inhalt.zugeben(chemikalie_portion("wasser", 90))
sch.inhalt.zugeben(chemikalie_portion("tinte", 0.5))
sch.inhalt.zugeben(chemikalie_portion("oel", 60))
f.stapel.setCurrentIndex(2)
f.reiter.button(2).setChecked(True)
s.waehle(e)
s.flug(((2, 13, 0), 76, 0.1, 0.22))
warte(1.5)
f.stoff_fragen("kscn", e, s.bildpunkt(e.mund()))
foto("aufbau.png")
f.popup.schliessen()
# 3b. gesperrte Mischung
f.neu()
for k in ("abdampf", "becher250", "erlen250"):
    f.geraet_dazu(k)
l = s.labor
for g, x, stoffe in zip(l.geraete, (-15, 0, 15), ((("zucker", 6), ("kno3", 8)), (("wasser", 100), ("tinte", 0.5)), (("cuso4l", 90, 0.5),))):
    g.x, g.z = x, 0
    for z in stoffe:
        g.inhalt.zugeben(chemikalie_portion(*z))
vor(3)
f.stapel.setCurrentIndex(2)
f.reiter.button(2).setChecked(True)
s.waehle(l.geraete[0])
s.flug(((-2, 8, 0), 84, 0.0, 0.24))
warte(1.5)
foto("gesperrt.png")
# 3c. Stoffe über die Formel
from chemiebaukasten.formel import suche  # noqa: E402
from chemiebaukasten.labor import Schuetteln, zugabe  # noqa: E402
f.neu()
l = s.labor
a, b, c = l.neu("becher250", -17, 2), l.neu("erlen250", 0, 0), l.neu("becher250", 17, 2)
l.lagen()
for g, formel, menge, *q in ((a, "I2", 0.3), (a, "KI", 3), (a, "H2O", 80), (a, "CHCl3", 70), (b, "Ca(OH)2", 130), (c, "H2O", 120)):
    k = suche(formel).treffer
    zugabe(l, g, next((x for x in k if CHEMIKALIEN[x].art == "loesung"), k[0]) if formel == "Ca(OH)2" else k[0], menge)
vor(30)
l.ablaeufe.append(Schuetteln(a))
vor(16)
zugabe(l, b, suche("CO2").treffer[0], 400)
vor(4.3)
f.such.setText("Ni(NO3)2*6H2O")
f.stapel.setCurrentIndex(2)
f.reiter.button(2).setChecked(True)
s.waehle(c)
s.flug(((3, 10, 0), 92, 0.0, 0.17))
f.b_pause.setChecked(True)
f.pause_um()
warte(1.5)
f.stoff_geklickt(suche("Ni(NO3)2*6H2O").treffer[0])
foto("formel.png")
f.popup.schliessen()
f.b_pause.setChecked(False)
f.pause_um()
f.such.clear()
if "--nur-formel" in sys.argv:
    os._exit(0)


# 3d. Gase und Schläuche
def rein(l, g, *stoffe):
    from chemiebaukasten.stoffe import FEST
    for k, m, *c in stoffe:
        q = chemikalie_portion(k, m, *c)
        st = next(iter(q))
        if st in FEST and FEST[st].form == "stueck":
            l.stuecke_einwerfen(g, st, q[st])
        else:
            l.einbringen(g, q)


f.neu()
l = s.labor
a, b, c = l.neu("becher250", -17, 2), l.neu("erlen250", 0, 0), l.neu("becher250", 17, 2)
l.lagen()
rein(l, a, ("naclo", 60), ("hcl", 50, 3.0))
rein(l, b, ("hcl", 80, 3.0), ("zink", 6))
rein(l, c, ("hcl", 80, 3.0), ("marmor", 10))
f.stapel.setCurrentIndex(1)
f.reiter.button(1).setChecked(True)
s.waehle(b)
s.flug(((0, 11.5, 0), 78, 0.0, 0.17))
warte(1.0)
vor(7)
foto("gase.png")
f.neu()
l = s.labor
k, w, b, u = l.neu("erlen250", -31, 0), l.neu("erlen250", -14, 0), l.neu("becher250", 2, 0), l.neu("becher600", 28, 0)
g, d = l.neu("gasab"), l.neu("doppel")
rein(l, k, ("hcl", 80, 2.0), ("marmor", 14))
rein(l, w, ("wasser", 190), ("tinte", 1))
u.werte["heben"] = 9.0
l.stecke(d, w)
l.stecke(g, k)
l.lagen()
s1, s2, s3 = l.schlauch(d, b, "lang"), l.schlauch(g, d, art_b="kurz"), l.schlauch(b, u)
vor(9)
s3.pumpe = 4.0
s.waehle_schlauch(s3)
from PySide6.QtWidgets import QScrollArea  # noqa: E402
for r in f.stapel.widget(1).findChildren(QScrollArea):
    r.verticalScrollBar().setValue(f.geraete_felder[1][0].y() - 4)
s.flug(((-1, 11, 0), 100, 0.0, 0.17))
warte(1.0)
vor(5)
foto("schlauch.png")
if "--nur-gase" in sys.argv:
    os._exit(0)
# 4. Übersicht der Versuche
tafel = [("garten", 5, 18, None, 1), ("elefant", 2, 5.5, None, 1), ("luminol", 2, 5, None, 0.04), ("silberbaum", 2, 22, None, 1), ("flammen", 6, 1.5, ((1, 14, 0), 40, 0.0, 0.08), 0.45),
         ("goldregen", 2, 7, ((10, 6.5, 1), 26, 0.05, 0.14), 1), ("elektrolyse", 1, 9, None, 1), ("waermekissen", 2, 9, ((0, 10, -2), 26, 0, 0.2), 1), ("rotkohl", 2, 3, None, 1)]
B = []
for key, nr, mehr, kam, hell in tafel:
    B.append(bild(spiele(key, nr, mehr), kam or NACH_KEY[key].kamera, 960, 720, hell).resize((480, 360), Image.LANCZOS))
    print(key)
W = Image.new("RGB", (480 * 3 + 16, 360 * 3 + 16), (20, 23, 28))
for i, x in enumerate(B):
    W.paste(x, ((i % 3) * 488, (i // 3) * 368))
W.save(os.path.join(AUS, "versuche.png"), optimize=True)
# 5. Übersicht freier Reaktionen
from chemiebaukasten import reaktionen  # noqa: E402
from chemiebaukasten.stoffe import FEST  # noqa: E402


def frei(gefaesse, sek, zuende=None, danach=0.0, halt=None):
    """Tisch mit fertigen Mischungen: [(Gerät, x, z, [(Stoff, Menge, Konz.)], Temperatur)]."""
    l = Labor()
    for typ, x, z, stoffe, *t0 in gefaesse:
        g = l.neu(typ, x, z)
        for k, m, *c in stoffe:
            p = chemikalie_portion(k, m, *c)
            st = next(iter(p))
            if st in FEST and FEST[st].form == "stueck":
                l.stuecke_einwerfen(g, st, p[st])
            else:
                g.inhalt.zugeben(p)
        if t0:
            g.inhalt.t = t0[0]
    for _ in range(int(sek * 30)):
        l.schritt(1 / 30)
        if halt and halt(l):
            break
    if zuende:
        for g in l.geraete:
            reaktionen.zuenden(g.inhalt, zuende)
    for _ in range(int(danach * 30)):
        l.schritt(1 / 30)
    return l


frei_tafel = [
    (frei([("becher250", 0, 0, [("hno3", 40, 14.0), ("kupfer", 6)])], 2.6), ((0, 7, 0), 36, 0.0, 0.2)),
    (frei([("becher250", 0, 0, [("zucker", 40), ("h2so4k", 40)])], 20), ((0, 9.5, 0), 44, 0.0, 0.22)),
    (frei([("tiegel", 0, 0, [("fe2o3", 8), ("alup", 2.7)], 950)], 0.35), ((0, 7, 0), 40, 0.0, 0.25)),
    (frei([("schale", 0, 0, [("wasser", 150), ("pp", 2), ("kalium", 0.25)])], 1.3), ((0, 4.5, 0), 28, 0.0, 0.38)),
    (frei([("abdampf", x, 0, [("ethanol", 30)] + ([(k, 1)] if k else [])) for x, k in ((-11, "srcl2"), (0, None), (11, "cucl2"))], 0.8, 800, 1.2), ((0, 6, 0), 44, 0.0, 0.25)),
    (frei([("becher600", 0, 0, [("wasser", 300), ("natrium", 5)])], 30, None, 0.16, lambda l: l.feuerbaelle), ((0, 9, 0), 58, 0.0, 0.26)),
    (frei([("erlen250", -7, 0, [("iods", 6)], 190), ("abdampf", 9, 0, [("alup", 1), ("iods", 9)], 120)], 2.2), ((0, 6.5, 0), 42, 0.0, 0.26)),
    (frei([("erlen250", 0, 0, [("naclo", 60, 1.8), ("hcl", 30, 3.0)])], 4), ((0, 7.5, 0), 40, 0.0, 0.18)),
    (frei([("abdampf", 0, 0, [("nh4cr", 12)])], 0.2, 800, 3.5), ((0, 6, 0), 36, 0.0, 0.42))]
W = Image.new("RGB", (480 * 3 + 16, 360 * 3 + 16), (20, 23, 28))
for i, (l, kam) in enumerate(frei_tafel):
    W.paste(bild(l, kam, 960, 720).resize((480, 360), Image.LANCZOS), ((i % 3) * 488, (i // 3) * 368))
W.save(os.path.join(AUS, "reaktionen.png"), optimize=True)
print("reaktionen.png")
if "--nur-reaktionen" in sys.argv:
    os._exit(0)
# 6. Animation: Gießen, Fällung, Schaum
R = []
l = Labor()
a, b = l.neu("becher250", -13, 0), l.neu("becher250", 4, 0)
a.inhalt.zugeben(chemikalie_portion("cuso4l", 150, 0.5))
b.inhalt.zugeben(chemikalie_portion("naoh", 90, 1.0))
from chemiebaukasten.labor import umfuellen  # noqa: E402
umfuellen(l, a, b, 80)
for i in range(150):
    l.schritt(1 / 30)
    if i % 3 == 0:
        R.append(bild(l, ((-2, 9.5, 0), 50, 0.1, 0.18), 880, 560).resize((440, 280), Image.LANCZOS))
l = Labor()
q = Spieler(NACH_KEY["elefant"], l)
for _ in range(2):
    q.weiter()
    for _ in range(210):
        l.schritt(1 / 30)
        q.takt(1 / 30)
q.weiter()
for i in range(200):
    l.schritt(1 / 30)
    if i >= 30 and i % 3 == 0:
        R.append(bild(l, ((0, 14, 0), 76, 0.15, 0.18), 880, 560).resize((440, 280), Image.LANCZOS))
pal = Image.new("RGB", (440 * 4, 280))
for i in range(4):
    pal.paste(R[int((i + 0.5) * len(R) / 4)], (440 * i, 0))
pal = pal.quantize(160, method=Image.Quantize.MEDIANCUT)
R = [x.quantize(palette=pal, dither=Image.Dither.NONE) for x in R]
R[0].save(os.path.join(AUS, "animation.gif"), save_all=True, append_images=R[1:], duration=100, loop=0, optimize=True)
print("fertig")
sys.stdout.flush()
os._exit(0)
