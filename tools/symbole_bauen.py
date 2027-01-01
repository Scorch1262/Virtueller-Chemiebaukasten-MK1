"""Zeichnet Programmsymbol, Auswahlpfeil und die Vorschaubilder der Geräte nach assets/.

Nötig: Pillow und ein OpenGL-fähiger Rechner. Aufruf: python tools/symbole_bauen.py"""
import os
import sys

import numpy as np
from PIL import Image
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QOffscreenSurface, QOpenGLContext, QPainter, QPainterPath, QPen, QSurfaceFormat

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HIER)
AUS = os.path.join(HIER, "assets")
NUR = set(sys.argv[2:]) if sys.argv[1:2] == ["--nur"] else set()      # z. B. --nur doppel schlauch
TEAL, AMBER, KARTE, LINIE = "#35D0BA", "#FFB84D", "#181C22", "#343B46"


def symbol(n):
    im = QImage(n, n, QImage.Format_ARGB32)
    im.fill(Qt.transparent)
    p = QPainter(im)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(n / 512, n / 512)
    klein = n < 40
    p.setPen(QPen(QColor(LINIE), 8))
    p.setBrush(QColor(KARTE))
    p.drawRoundedRect(QRectF(24, 24, 464, 464), 96, 96)
    if not klein:
        p.setPen(QPen(QColor(TEAL), 12, Qt.SolidLine, Qt.SquareCap))
        for x, y, dx, dy in ((84, 84, 1, 1), (428, 84, -1, 1), (84, 428, 1, -1), (428, 428, -1, -1)):
            p.drawLine(QPointF(x, y), QPointF(x + dx * 42, y))
            p.drawLine(QPointF(x, y), QPointF(x, y + dy * 42))
    # Erlenmeyerkolben
    k = QPainterPath(QPointF(218, 112))
    k.lineTo(218, 206)
    k.lineTo(126, 372)
    k.quadTo(QPointF(110, 412), QPointF(154, 412))
    k.lineTo(358, 412)
    k.quadTo(QPointF(402, 412), QPointF(386, 372))
    k.lineTo(294, 206)
    k.lineTo(294, 112)
    f = QPainterPath()
    f.addRect(QRectF(80, 296, 352, 130))
    voll = QPainterPath(k)
    voll.closeSubpath()
    g = QLinearGradient(0, 296, 0, 412)
    g.setColorAt(0, QColor("#FFC873"))
    g.setColorAt(1, QColor("#F08A24"))
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawPath(voll.intersected(f))
    p.setBrush(QColor(255, 255, 255, 170))
    if not klein:
        for x, y, r in ((214, 356, 13), (286, 336, 9), (258, 382, 8), (312, 378, 11), (250, 262, 10), (272, 228, 7)):
            p.drawEllipse(QPointF(x, y), r, r)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#E6ECF2"), 30 if klein else 20, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(k)
    p.drawLine(QPointF(196, 108), QPointF(316, 108))
    p.end()
    return im


def pil(q):
    q = q.convertToFormat(QImage.Format_RGBA8888)
    return Image.frombytes("RGBA", (q.width(), q.height()), bytes(q.constBits()), "raw", "RGBA", q.bytesPerLine())


def symbole():
    gross = pil(symbol(1024))
    gross.resize((512, 512), Image.LANCZOS).save(os.path.join(AUS, "icon.png"))
    gr = [16, 24, 32, 48, 64, 128, 256]
    b = [pil(symbol(g if g < 40 else g * 2)).resize((g, g), Image.LANCZOS) for g in gr]
    b[-1].save(os.path.join(AUS, "icon.ico"), sizes=[(g, g) for g in gr], append_images=b[:-1])
    gross.save(os.path.join(AUS, "icon.icns"))
    pf = QImage(36, 24, QImage.Format_ARGB32)
    pf.fill(Qt.transparent)
    p = QPainter(pf)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("#8A93A0"), 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolyline([QPointF(5, 6), QPointF(18, 18), QPointF(31, 6)])
    p.end()
    pf.save(os.path.join(AUS, "pfeil.png"))


def vorschau():
    from chemiebaukasten.geraete import TYPEN
    from chemiebaukasten.labor import Labor
    from chemiebaukasten.netz import drehe
    from chemiebaukasten.stoffe import chemikalie_portion
    from chemiebaukasten.zeichner import Kamera, Zeichner
    fl = QOffscreenSurface()
    fl.create()
    ko = QOpenGLContext()
    if not ko.create() or not ko.makeCurrent(fl):
        raise SystemExit("Kein OpenGL verfügbar")
    z = Zeichner(ko)
    z.schritte = 56
    z.hell = 1.3
    n = 480
    fuellung = {"becher100": ("cuso4l", 60, 0.1), "becher250": ("iod", 6, 0.05), "becher600": ("tinte", 1.2, None), "erlen100": ("rot", 1, None), "erlen250": ("fecl3l", 110, 0.01),
                "erlen500": ("cuso4l", 260, 0.1), "rund250": ("rot", 2, None), "rund500": ("fecl3l", 230, 0.01), "dreihals": ("tinte", 1, None), "reagenz": ("cuso4l", 14, 0.5),
                "zylinder": ("rot", 1.2, None), "mess250": ("kmno4", 0.02, None), "schale": ("cuso4l", 110, 0.1), "buerette": ("tinte", 0.4, None), "scheide": ("tinte", 0.6, None),
                "tropf": ("rot", 0.6, None)}
    wasser = {"becher250": 130, "becher600": 330, "erlen100": 60, "rund250": 130, "dreihals": 220, "zylinder": 70, "mess250": 246, "buerette": 40, "scheide": 90, "tropf": 60}
    for t in TYPEN.values():
        if not t.gruppe or NUR and t.key not in NUR:
            continue
        l = Labor()
        g = l.neu(t.key)
        if t.key in ("buerette", "scheide", "reagenz", "kuehler", "trichter", "thermometer", "phmeter", "tropf", "gasab", "doppel", "schlauch", "stopfen", "aufsatz", "vorstoss"):
            g.hand = drehe("z", {"buerette": -0.62, "thermometer": -0.7, "phmeter": -0.6, "reagenz": -0.45, "kuehler": -0.95}.get(t.key, 0.0))
        if t.key in wasser:
            g.inhalt.zugeben(chemikalie_portion("wasser", wasser[t.key]))
        if t.key in fuellung:
            k, m, c = fuellung[t.key]
            g.inhalt.zugeben(chemikalie_portion(k, m, c))
        if t.key == "scheide":
            g.inhalt.zugeben(chemikalie_portion("oel", 70))
        if t.key == "mess250":
            for _ in range(400):
                g.inhalt.schritt(0.5)
        if t.key == "brenner":
            g.werte.update(gas=0.7, luft=0.9)
        if t.key == "kolbenprober":
            g.gas = {"H2": 45.0}
        for _ in range(3):
            l.schritt(1 / 30)
        P = np.vstack([(np.c_[x.netz.V, np.ones(len(x.netz.V))] @ (g.M @ z.knoten(g, x.knoten) if x.knoten else g.M).T)[:, :3] for x in t.teile
                       if not (t.key == "brenner" and x.stoff == "amber" and x.netz.V[:, 0].min() < -5)])
        if t.key == "brenner":
            P = np.vstack([P, [[0, 18, 0]]])
        if t.key == "stativ":
            P = np.vstack([P[P[:, 1] < 40], [[0, 38, 0]]])
        kam = Kamera()
        kam.gier, kam.nick = 0.42 if t.key not in ("becher100", "becher250", "becher600", "kolbenprober", "staender", "kuehler", "zylinder", "erlen100", "erlen250", "erlen500", "buerette") else 0.12, 0.24
        kam.ziel = (P.min(0) + P.max(0)) / 2
        VP, *_ = kam.matrizen(1.0)
        q = np.c_[P, np.ones(len(P))] @ VP.T
        kam.abstand *= float(np.abs(q[:, :2] / q[:, 3:4]).max()) / 0.90
        VP, *_ = kam.matrizen(1.0)
        q = np.c_[P, np.ones(len(P))] @ VP.T
        kam.abstand *= float(np.abs(q[:, :2] / q[:, 3:4]).max()) / 0.92
        tex = z.ctx.texture((n, n), 4)
        fb = z.ctx.framebuffer([tex])
        z.zeichne(l, kam, fb, n, n, frei=True)
        d = np.frombuffer(fb.read(components=4), np.uint8).reshape(n, n, 4)[::-1].astype(float)
        a = np.maximum(d[..., 3:4], 1) / 255
        d[..., :3] = np.clip(d[..., :3] / np.maximum(a, 0.02), 0, 255)
        Image.fromarray(d.astype(np.uint8), "RGBA").resize((160, 160), Image.LANCZOS).save(os.path.join(AUS, "vorschau", t.key + ".png"), optimize=True)
        tex.release()
        fb.release()
        z.vergiss(set())
    os._exit(0)


if __name__ == "__main__":
    f = QSurfaceFormat()
    f.setVersion(3, 3)
    f.setProfile(QSurfaceFormat.CoreProfile)
    QSurfaceFormat.setDefaultFormat(f)
    app = QGuiApplication(sys.argv[:1])
    os.makedirs(os.path.join(AUS, "vorschau"), exist_ok=True)
    symbole()
    vorschau()
