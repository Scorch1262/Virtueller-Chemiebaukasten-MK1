"""Glasgeräte und Laborgeräte: Form, Innenraum, Anschlüsse und Aussehen. Einheit cm, 1 cm³ = 1 ml."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import netz as nz
from .netz import drehe, richte_y, runden, verschiebe

HALS = 1.25                               # Innenradius der Schliffhälse
NEIGUNG = math.radians(24)                # Gefälle des Kühlers

# Aussehen: Farbe, metallisch, rau, leuchtend
STOFFE = {
    "stahl": ((0.62, 0.64, 0.67), 1.0, 0.32, 0), "dunkel": ((0.055, 0.062, 0.075), 0.0, 0.55, 0), "gummi": ((0.10, 0.10, 0.11), 0.0, 0.8, 0),
    "rotgummi": ((0.48, 0.11, 0.07), 0.0, 0.7, 0), "schlauch": ((0.78, 0.62, 0.42), 0.0, 0.45, 0), "porzellan": ((0.88, 0.88, 0.86), 0.0, 0.18, 0), "keramik": ((0.82, 0.82, 0.80), 0.0, 0.7, 0),
    "messing": ((0.80, 0.60, 0.28), 1.0, 0.3, 0), "teal": ((0.05, 0.50, 0.44), 0.0, 0.4, 0), "amber": ((0.95, 0.52, 0.10), 0.0, 0.4, 0),
    "grau": ((0.24, 0.26, 0.29), 0.0, 0.5, 0), "hell": ((0.62, 0.64, 0.66), 0.0, 0.45, 0), "holz": ((0.50, 0.32, 0.17), 0.0, 0.65, 0),
    "kork": ((0.62, 0.42, 0.24), 0.0, 0.9, 0), "graphit": ((0.09, 0.09, 0.10), 0.3, 0.5, 0), "rot": ((0.75, 0.07, 0.06), 0.0, 0.4, 0),
    "blau": ((0.06, 0.17, 0.60), 0.0, 0.4, 0), "weiss": ((0.92, 0.92, 0.92), 0.0, 0.35, 0), "papier": ((0.93, 0.92, 0.88), 0.0, 0.95, 0),
    "anzeige": ((0.02, 0.02, 0.02), 0.0, 0.2, 1.0), "gluehstab": ((0.85, 0.84, 0.80), 0.0, 0.8, 0),
}


class Form:
    """Innenraum eines Gefäßes als Drehkörper: Volumen, Füllhöhe, Pegel bei Schräglage."""

    def __init__(self, profil):
        p = np.array([q[:2] for q in profil], float)
        self.profil = [tuple(q) for q in p]
        self.y0, self.y1 = p[0, 1], p[-1, 1]
        self.y = np.linspace(self.y0, self.y1, 256)
        ys, idx = np.unique(p[:, 1], return_index=True)
        # bei waagerechten Böden zählt der äußere Punkt
        rs = np.array([p[np.abs(p[:, 1] - y) < 1e-9, 0].max() for y in ys])
        self.r = np.interp(self.y, ys, rs)
        a = math.pi * self.r ** 2
        self.v = np.r_[0, np.cumsum((a[1:] + a[:-1]) / 2 * np.diff(self.y))]
        self.voll = float(self.v[-1])
        self.rmax = float(self.r.max())
        self.rand = float(self.r[-1])
        n = 3000                                          # gleichmäßig verteilte Punkte im Innenraum
        i = np.arange(n) + 0.5
        yy = np.interp(i / n, self.v / self.voll, self.y)
        rr = np.interp(yy, self.y, self.r) * np.sqrt((i * 0.754877666) % 1)
        ww = i * 2.399963
        self.punkte = np.c_[rr * np.cos(ww), yy, rr * np.sin(ww)]

    def hoehe(self, ml):
        """Füllhöhe im aufrechten Gefäß."""
        return float(np.interp(ml, self.v, self.y))

    def volumen_bis(self, y):
        return float(np.interp(y, self.y, self.v))

    def radius(self, y):
        return np.interp(y, self.y, self.r)

    def pegel(self, ml, oben):
        """Abstand der Oberfläche vom Ursprung entlang der Senkrechten 'oben' (im Gefäß gemessen)."""
        if oben[1] > 0.9995:
            return self.hoehe(ml) * oben[1]
        h = self.punkte @ oben
        k = int(np.clip(ml / self.voll, 0, 1) * (len(h) - 1))
        return float(np.partition(h, k)[k])

    def rand_tief(self, oben):
        """Höhe des tiefsten Randpunkts entlang 'oben'."""
        q = math.sqrt(max(0.0, 1 - oben[1] ** 2))
        return float(self.y1 * oben[1] - self.rand * q)


@dataclass
class Teil:
    netz: nz.Netz
    stoff: str                            # Schlüssel in STOFFE oder 'glas', 'milchglas', 'gummischlauch'
    knoten: str = ""                      # beweglicher Teil, sonst leer


@dataclass
class Anschluss:
    """Stelle, an der ein anderes Gerät sitzt. Die y-Achse von M zeigt aus dem Gerät heraus."""
    art: str
    M: np.ndarray
    name: str = ""
    knoten: str = ""


@dataclass
class Typ:
    key: str
    name: str
    gruppe: str                           # einer aus GERAETE_GRUPPEN, leer: nicht in der Liste
    teile: list
    treffer: list                         # Kapseln (a, b, Radius) zum Anklicken
    form: Form = None
    nenn: float = 0.0                     # Nennvolumen in ml
    anschluesse: list = field(default_factory=list)
    stecker: dict = field(default_factory=dict)   # Anschlussart -> Matrix des eigenen Steckpunkts
    radius: float = 4.0                   # Platzbedarf auf dem Tisch
    text: str = ""
    huelle: float = 60.0                  # Wärmekapazität J/K
    hitzefest: bool = True
    porzellan: bool = False
    steht: bool = True
    rundboden: bool = False
    skala: tuple = None                   # (Hauptstriche in ml, Teilung in ml, von, bis)
    werte: dict = field(default_factory=dict)     # Startwerte der Einstellungen
    hahn: np.ndarray = None               # Auslaufpunkt
    kuehlung: float = 0.35                # Wärmeverlust W/K


def glaswand(innen, wand, boden=None, rand=0.0):
    """Glaskörper aus dem Innenprofil: außen hoch, über den Rand, innen wieder hinunter."""
    p = np.array(innen, float)
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    n = np.c_[d[:, 1], -d[:, 0]]
    a = p + n * wand
    a[0] = (0, p[0, 1] - (boden or wand))
    if boden:
        tief = a[:, 1] < p[0, 1]
        a[tief, 1] = np.minimum(a[tief, 1], np.interp(a[tief, 0], [0, a[tief, 0].max()], [p[0, 1] - boden] * 2))
    a[:, 0] = np.maximum(a[:, 0], 0)
    r, y = p[-1]
    w = wand + rand
    lippe = [(r + w * (0.5 + 0.5 * math.cos(t)), y + w * 0.5 * math.sin(t)) for t in np.linspace(0.0, math.pi, 7)]
    return [tuple(q) for q in a[:-1]] + lippe + [tuple(q) for q in p[::-1]]


def _schnabel(m, y_ab, r, weite=0.55):
    """Ausguss am Rand in Richtung +x."""
    V = m.V.copy()
    w = np.arctan2(V[:, 2], V[:, 0])
    h = np.clip((V[:, 1] - y_ab) / 1.0, 0, 1) ** 2
    f = np.exp(-(w / 0.22) ** 2) * h * (np.hypot(V[:, 0], V[:, 2]) > r * 0.8)
    V[:, 0] += weite * f
    m.V = V
    return m


def _tiefer(profil, dy):
    return [(r, y + dy) for r, y in profil]


def _gefaess(key, name, innen, wand, boden=None, nenn=0, rand=0.0, schnabel=False, glas="glas", gruppe="Glasgeräte", **kw):
    innen = runden(innen)
    f = Form(innen)
    m = nz.drehkoerper(glaswand(innen, wand, boden, rand), 64)
    if schnabel:
        m = _schnabel(m, f.y1 - 1.0, f.rand)
    ra = f.rmax + wand
    treffer = kw.pop("treffer", [((0, min(ra, f.y1 / 2), 0), (0, max(f.y1 - ra * 0.5, f.y1 / 2 + 0.1), 0), ra)])
    kl = kw.pop("klemme", None)
    stecker = {"flaeche": verschiebe(0, 0, 0)} if kw.get("steht", True) else {}
    if kl:
        stecker["klemme"] = verschiebe(0, kl, 0)
    stecker.update(kw.pop("stecker", {}))
    ans = kw.pop("anschluesse", [])
    return Typ(key, name, gruppe, [Teil(m, glas)] + kw.pop("mehr", []), treffer, f, nenn, ans, stecker, kw.pop("radius", ra), **kw)


def _hals(y, x=0.0, z=0.0, richtung=(0, 1, 0)):
    return Anschluss("ns", richte_y((x, y, z), richtung), "Schliff")


def _sonden(f, tief=1.0):
    r = min(max(f.rand - 0.55, 0.0), 2.6)
    return [Anschluss("sonde", verschiebe(math.cos(w) * r, f.y0 + tief, math.sin(w) * r), "Sonde") for w in (2.4, 3.9)]


def _hahn(y, spitze):
    """Glashahn mit Küken; der Griff ist beweglich."""
    return [Teil(nz.drehkoerper([(0.16, spitze), (0.34, spitze + 1.2), (0.42, y - 0.8), (0.6, y - 0.5), (0.6, y + 0.5), (0.42, y + 0.9),
                                 (0.15, y + 0.9), (0.12, spitze), (0.16, spitze)], 24), "glas"),
            Teil(nz.zylinder(0.36, -1.1, 1.1, 20, 0.30).bewegt(verschiebe(0, y, 0) @ drehe("x", math.pi / 2)), "weiss"),
            Teil(nz.quader(0.38, 2.3, 0.35, 0.14).bewegt(verschiebe(0, 0, 1.25)), "teal", "hahn")]


def baue():
    t = {}

    def dazu(x):
        t[x.key] = x
        return x

    # ---------------------------------------------------------------- Bechergläser
    for ml, r, h in ((100, 2.45, 7.0), (250, 3.35, 9.3), (600, 4.4, 12.4)):
        innen = [(0, 0.25), (r, 0.25, 0.7), (r, h - 0.35), (r + 0.16, h)]
        f = Form(runden(innen))
        dazu(_gefaess(f"becher{ml}", f"Becherglas {ml} ml", innen, 0.16, 0.24, ml, 0.05, True, huelle=ml * 0.22 + 25,
                      anschluesse=_sonden(f) + ([Anschluss("bad", verschiebe(-0.9 if r < 4 else 1.2, 0.55, -0.9), "Wasserbad")] if r > 3 else []),
                      skala=({100: (25, 50, 75), 250: (50, 100, 150, 200), 600: (100, 200, 300, 400, 500)}[ml], {100: 5, 250: 10, 600: 20}[ml],
                             {100: 10, 250: 20, 600: 40}[ml], {100: 80, 250: 200, 600: 500}[ml]),
                      kuehlung=0.10 + ml * 0.0009, text="Zum Mischen, Lösen und Erwärmen. Mit Ausguss."))
    # ---------------------------------------------------------------- Erlenmeyerkolben
    for ml, r, y in ((100, 3.15, 6.4), (250, 4.45, 9.6), (500, 5.75, 12.4)):
        innen = [(0, 0.25), (r, 0.25, 0.8), (HALS, y, 1.4), (HALS, y + 3.2), (HALS + 0.12, y + 3.5)]
        f = Form(runden(innen))
        dazu(_gefaess(f"erlen{ml}", f"Erlenmeyerkolben {ml} ml", innen, 0.16, 0.24, ml, 0.10, huelle=ml * 0.2 + 30, klemme=y + 1.6,
                      anschluesse=[_hals(y + 3.5)] + _sonden(f)[:1], kuehlung=0.10 + ml * 0.0007,
                      skala=({100: (50, 75, 100), 250: (50, 100, 150, 200), 500: (100, 200, 300, 400)}[ml], {100: 25, 250: 50, 500: 100}[ml],
                             {100: 25, 250: 50, 500: 100}[ml], {100: 100, 250: 200, 500: 400}[ml]),
                      treffer=[((0, r * 0.5, 0), (0, y * 0.45, 0), r), ((0, y * 0.6, 0), (0, y + 3.2, 0), 1.6)],
                      text="Schwenkt sich gut, ohne zu spritzen. Der Schliff nimmt Stopfen, Trichter und Tropftrichter auf."))
    # ---------------------------------------------------------------- Rundkolben
    for ml, R in ((250, 4.0), (500, 5.05)):
        w0 = math.asin(HALS / R)
        bogen = [(R * math.sin(a), R - R * math.cos(a) + 0.2) for a in np.linspace(0, math.pi - w0 - 0.12, 40)]
        yh = bogen[-1][1]
        innen = [(r, y) for r, y in bogen] + [(HALS, yh + 0.55, 0.4), (HALS, yh + 4.2), (HALS + 0.1, yh + 4.5)]
        f = Form(runden(innen))
        dazu(_gefaess(f"rund{ml}", f"Rundkolben {ml} ml", innen, 0.18, None, ml, 0.10, huelle=ml * 0.2 + 30, klemme=yh + 2.6, rundboden=True,
                      anschluesse=[_hals(yh + 4.5)] + _sonden(f, 1.6)[:1], kuehlung=0.10 + ml * 0.0006,
                      treffer=[((0, R, 0), (0, R + 0.1, 0), R), ((0, yh, 0), (0, yh + 4.3, 0), 1.6)],
                      text="Für Destillationen. Auf dem Tisch steht er in einem Korkring."))
    R = 5.05
    w0 = math.asin(HALS / R)
    bogen = [(R * math.sin(a), R - R * math.cos(a) + 0.2) for a in np.linspace(0, math.pi - w0 - 0.12, 40)]
    yh = bogen[-1][1]
    innen = bogen + [(HALS, yh + 0.55, 0.4), (HALS, yh + 4.2), (HALS + 0.1, yh + 4.5)]
    f = Form(runden(innen))
    seiten, an = [], []
    for vz in (-1, 1):
        d = np.array([vz * math.sin(0.75), math.cos(0.75), 0])
        p0 = np.array([0, R + 0.2, 0]) + d * (R - 0.25)
        seiten.append(Teil(nz.drehkoerper([(HALS + 0.17, 0), (HALS + 0.17, 4.0), (HALS + 0.3, 4.3), (HALS + 0.05, 4.35), (HALS, 4.0), (HALS, 0.3),
                                           ], 40).bewegt(richte_y(p0, d)), "glas"))
        an.append(Anschluss("ns", richte_y(p0 + d * 4.35, d), "Seitenhals"))
    dazu(_gefaess("dreihals", "Dreihalskolben 500 ml", innen, 0.18, None, 500, 0.10, huelle=135, klemme=yh + 2.6, rundboden=True, mehr=seiten,
                  anschluesse=[_hals(yh + 4.5)] + an + _sonden(f, 1.6)[:1], kuehlung=0.4, radius=6.0,
                  treffer=[((0, R, 0), (0, R + 0.1, 0), R), ((0, yh, 0), (0, yh + 4.3, 0), 1.6), ((3.2, 9, 0), (6, 11.6, 0), 1.5), ((-3.2, 9, 0), (-6, 11.6, 0), 1.5)],
                  text="Drei Schliffe: zum Beispiel Kühler, Tropftrichter und Gasableitung gleichzeitig."))
    # ---------------------------------------------------------------- Reagenzglas, Messgeräte
    r = 0.8
    innen = [(r * math.sin(a), 0.12 + r - r * math.cos(a)) for a in np.linspace(0, math.pi / 2, 14)] + [(r, 15.2), (r + 0.12, 15.5)]
    dazu(_gefaess("reagenz", "Reagenzglas", innen, 0.10, None, 25, 0.06, huelle=12, klemme=12.5, steht=False, radius=1.2, kuehlung=0.10,
                  treffer=[((0, 1, 0), (0, 14.8, 0), 1.0)], stecker={"halter": verschiebe(0, 0, 0), "bad": verschiebe(0, 0, 0)},
                  text="Für kleine Proben. Gehört in den Reagenzglasständer, in eine Klemme oder ins Wasserbad."))
    r = 1.36
    innen = [(0, 1.0), (r, 1.0, 0.3), (r, 21.4), (r + 0.1, 21.8)]
    fuss = nz.drehkoerper([(0, 0), (3.1, 0), (3.1, 0.35), (1.4, 0.75), (0.9, 0.9), (0, 0.9)], 6, 20)
    dazu(_gefaess("zylinder", "Messzylinder 100 ml", innen, 0.14, 0.15, 100, 0.05, True, huelle=45, klemme=15, hitzefest=False, mehr=[Teil(fuss, "teal")],
                  radius=3.1, skala=(tuple(range(10, 101, 10)), 1, 5, 100), treffer=[((0, 1.5, 0), (0, 21, 0), 1.6), ((0, 0.4, 0), (0, 0.5, 0), 3.0)],
                  text="Zum Abmessen von Flüssigkeiten."))
    innen = [(0, 0.2), (3.4, 0.2, 0.8), (4.08, 3.8, 2.6), (0.85, 8.4, 2.0), (0.75, 9.6), (0.75, 18.6), (0.92, 19.0)]
    dazu(_gefaess("mess250", "Messkolben 250 ml", innen, 0.15, 0.2, 250, 0.06, huelle=80, klemme=14, hitzefest=False,
                  treffer=[((0, 3.5, 0), (0, 4.5, 0), 4.0), ((0, 8, 0), (0, 18.5, 0), 1.0)], skala=((250,), 250, 250, 250),
                  text="Für Lösungen mit genauer Konzentration."))
    # ---------------------------------------------------------------- Schalen
    innen = [(0, 0.2), (4.7, 0.2, 0.6), (4.7, 4.8), (4.8, 5.0)]
    f = Form(runden(innen))
    dazu(_gefaess("schale", "Kristallisierschale", innen, 0.16, 0.18, 300, 0.05, huelle=90, anschluesse=_sonden(f) + [Anschluss("bad", verschiebe(1.6, 0.5, -1.0), "Wasserbad")],
                  kuehlung=0.5, text="Weite, flache Schale zum Auskristallisieren oder als Kühlbad."))
    innen = [(0, 0.35), (1.2, 0.4, 0.6), (3.4, 2.0, 1.6), (4.0, 3.2), (4.15, 3.35)]
    f = Form(runden(innen))
    dazu(_gefaess("abdampf", "Abdampfschale", innen, 0.22, 0.3, 70, 0.05, glas="porzellan", huelle=26, porzellan=True, kuehlung=0.30, klemme=2.6,
                  anschluesse=_sonden(f, 0.4)[:1], text="Porzellanschale zum Eindampfen und starken Erhitzen."))
    innen = [(0, 0.3), (1.1, 0.35, 0.4), (1.9, 2.6), (2.0, 3.4), (2.05, 3.5)]
    dazu(_gefaess("tiegel", "Porzellantiegel", innen, 0.18, 0.25, 25, 0.05, glas="porzellan", huelle=13, porzellan=True, kuehlung=0.13, klemme=2.6,
                  text="Für sehr hohe Temperaturen."))
    # ---------------------------------------------------------------- Bürette, Trichter
    r = 0.73
    innen = [(0.1, 6.4), (0.2, 6.9), (r, 7.9, 0.5), (r, 40.2), (r + 0.1, 40.5)]
    dazu(_gefaess("buerette", "Bürette 50 ml", innen, 0.13, None, 50, 0.05, huelle=40, klemme=26, steht=False, radius=1.2, mehr=_hahn(5.2, 0.0), hahn=np.array([0, 0.0, 0]),
                  skala=(tuple(range(0, 51, 5)), 1, 0, 50), werte={"hahn": 0.0}, hitzefest=False, treffer=[((0, 0.5, 0), (0, 40, 0), 1.1)],
                  text="Tropft genau abgemessen. Hahn rechts einstellen, für Titrationen."))
    innen = [(0.12, 6.2), (0.5, 6.9, 0.3), (3.05, 11.0, 1.8), (3.75, 14.5, 2.8), (1.7, 18.0, 1.2), (HALS, 18.6), (HALS, 20.2), (HALS + 0.1, 20.5)]
    dazu(_gefaess("scheide", "Scheidetrichter 250 ml", innen, 0.16, None, 250, 0.08, huelle=70, klemme=19.2, steht=False, radius=4.0, mehr=_hahn(5.0, 0.0),
                  hahn=np.array([0, 0.0, 0]), werte={"hahn": 0.0}, hitzefest=False, treffer=[((0, 9, 0), (0, 15, 0), 3.5), ((0, 0.4, 0), (0, 20, 0), 1.4)],
                  text="Trennt Flüssigkeiten, die sich nicht mischen: unten ablassen, bis die Grenze kommt."))
    innen = [(0.12, 9.6), (0.4, 10.1, 0.3), (1.9, 11.4, 0.8), (1.9, 20.5, 0.9), (HALS, 21.8), (HALS, 23.3), (HALS + 0.1, 23.6)]
    kern = nz.drehkoerper([(0.35, -2.2), (HALS - 0.18, -2.1), (HALS - 0.02, 0.0), (HALS + 0.18, 0.25), (0.8, 1.6), (0.5, 3.4), (0.5, 7.6),
                           (0.3, 7.6), (0.3, 2.6), (0.45, 0.8), (0.3, -2.2), (0.35, -2.2)], 36)
    dazu(_gefaess("tropf", "Tropftrichter 100 ml", innen, 0.14, None, 95, 0.08, huelle=45, klemme=16, steht=False, radius=2.2,
                  mehr=_hahn(8.4, 6.4)[1:] + [Teil(kern, "glas"), Teil(nz.drehkoerper([(0.15, 7.6), (0.5, 7.6), (0.6, 7.9), (0.6, 8.9), (0.42, 9.6), (0.12, 9.6), (0.12, 7.6)], 24), "glas")],
                  stecker={"ns": verschiebe(0, 0, 0)}, hahn=np.array([0, -2.3, 0]), werte={"hahn": 0.0}, hitzefest=False,
                  treffer=[((0, 11, 0), (0, 21, 0), 2.0), ((0, 0, 0), (0, 11, 0), 1.1)],
                  text="Sitzt auf dem Schliff und lässt eine Flüssigkeit langsam in den Kolben tropfen."))
    innen = [(0.22, 0.0), (0.22, 0.4), (3.9, 6.6), (3.95, 7.1)]
    wand = nz.drehkoerper([(0.32, -6.2), (0.36, -5.8), (0.38, -0.3), (0.55, 0.1), (4.02, 6.55), (4.1, 7.1), (3.95, 7.15), (3.88, 6.65), (0.26, 0.5),
                           (0.22, -5.8), (0.32, -6.2)], 56)
    papier = nz.drehkoerper([(0.05, 0.55), (3.45, 6.2), (3.40, 6.22), (0.0, 0.62)], 48)
    dazu(Typ("trichter", "Trichter mit Filterpapier", "Glasgeräte", [Teil(wand, "glas"), Teil(papier, "papier")], [((0, 2, 0), (0, 5.5, 0), 3.0), ((0, -6, 0), (0, 1, 0), 0.7)],
             Form(runden(innen)), 70, [], {"ns": verschiebe(0, 1.6, 0), "klemme": verschiebe(0, 4.0, 0)}, 4.1,
             "Hält Niederschläge zurück, das klare Filtrat läuft durch.", 40, False, steht=False, werte={"hahn": 1.0}, hahn=np.array([0, -6.3, 0])))
    # ---------------------------------------------------------------- Destillation
    cw, sw = math.cos(NEIGUNG), math.sin(NEIGUNG)
    d_ab = np.array([cw, -sw, 0.0])                       # Fließrichtung im Kühler
    p_arm = np.array([0, 6.2, 0]) + d_ab * 5.6
    auf = nz.drehkoerper([(0.75, -2.2), (HALS - 0.18, -2.1), (HALS - 0.02, 0.0), (HALS + 0.2, 0.25), (HALS + 0.1, 0.6), (0.95, 1.2), (0.95, 9.0),
                          (1.05, 9.3), (0.75, 9.35), (0.80, 9.0), (0.80, 0.9), (0.95, 0.0), (0.75, -2.2)], 40)
    arm = nz.drehkoerper([(0.55, 0.5), (0.55, 3.8), (HALS + 0.05, 4.3), (HALS + 0.1, 5.6), (HALS - 0.05, 5.6), (HALS - 0.1, 4.4), (0.42, 3.9), (0.42, 0.5), (0.55, 0.5)],
                         32).bewegt(richte_y((0, 6.2, 0), d_ab))
    dazu(Typ("aufsatz", "Destillieraufsatz", "Glasgeräte", [Teil(auf, "glas"), Teil(arm, "glas")], [((0, 0, 0), (0, 9, 0), 1.2), ((0, 6.2, 0), tuple(p_arm), 1.2)],
             None, 0, [Anschluss("thermo", verschiebe(0, 5.4, 0), "Thermometer"), Anschluss("kuehler", richte_y(p_arm, -d_ab), "Kühler")],
             {"ns": verschiebe(0, 0, 0)}, 3, "Leitet den Dampf aus dem Kolben in den Kühler. Oben sitzt das Thermometer.", steht=False))
    L = 21.0
    innenrohr = nz.drehkoerper([(0.42, -2.0), (HALS - 0.2, -1.9), (HALS - 0.05, 0.0), (0.72, 0.8), (0.62, 1.6), (0.62, L - 2.6), (0.9, L - 1.9), (HALS - 0.2, L - 1.6),
                                (HALS - 0.12, L + 1.0), (0.9, L + 1.0), (0.85, L - 1.5), (0.5, L - 2.4), (0.5, 1.4), (0.42, -2.0)], 36)
    mantel = nz.drehkoerper([(0.7, 1.5), (1.35, 1.9), (1.6, 2.5), (1.6, L - 3.5), (1.35, L - 2.9), (0.7, L - 2.5), (0.7, L - 2.62), (1.28, L - 3.0),
                             (1.48, L - 3.55), (1.48, 2.55), (1.28, 2.02), (0.7, 1.62)], 44)
    oliven = [Teil(nz.rohr([(0, y, -1.4), (0, y, -2.5), (0, y, -3.1)], [0.36, 0.36, 0.3], 14, False), "glas") for y in (3.2, L - 4.2)]
    M_oben = verschiebe(0, L + 0.8, 0)
    ein = np.array([-4.4, 6.4, 0.0])                      # Eingang des Vorstoßes, zeigt in Kühlerrichtung
    M_ein = richte_y(ein, d_ab)
    M_aus = np.eye(4)                                     # so gedreht, dass der Auslauf senkrecht nach unten zeigt
    M_aus[:3, :3] = richte_y((0, 0, 0), -d_ab)[:3, :3].T @ M_ein[:3, :3]
    dazu(Typ("kuehler", "Liebigkühler", "Glasgeräte", [Teil(innenrohr, "glas"), Teil(mantel, "glas")] + oliven, [((0, 0, 0), (0, L, 0), 1.7)], None, 0,
             [Anschluss("kuehler_aus", M_aus, "Vorstoß"), Anschluss("ns_oben", M_oben, "oben")],
             {"kuehler": M_oben, "ns": verschiebe(0, 0, 0), "klemme": verschiebe(0, L * 0.62, 0)}, 3,
             "Kühlwasser im Mantel lässt Dampf zu Flüssigkeit kondensieren. Senkrecht auf dem Kolben arbeitet er als Rückflusskühler.", steht=False, werte={"wasser": 1.0}))
    # Vorstoß: Eingang schräg (Kühlerrichtung), Ausgang senkrecht nach unten im Ursprung
    bahn = nz.kurve([ein, ein + d_ab * 1.6, ein + d_ab * 3.2 + np.array([0.0, -0.15, 0]), (-0.35, 3.6, 0), (0, 1.6, 0), (0, 0, 0)], 40)
    q = np.linspace(0, 1, len(bahn))
    vr = nz.rohr(bahn, np.interp(q, [0, 0.16, 0.30, 1], [1.38, 1.38, 0.55, 0.42]), 24, False)
    vi = nz.rohr(bahn, np.interp(q, [0, 0.16, 0.30, 1], [1.22, 1.22, 0.42, 0.30]), 24, False)
    vi = nz.Netz(vi.V, -vi.N, vi.F[:, ::-1])
    dazu(Typ("vorstoss", "Vorstoß", "Glasgeräte", [Teil(nz.vereint([vr, vi]), "glas")], [(tuple(ein), (-1, 4.2, 0), 1.3), ((-0.6, 4, 0), (0, 0, 0), 0.8)], None, 0, [],
             {"kuehler_aus": M_ein}, 2, "Führt das Destillat vom Kühler nach unten in die Vorlage.", steht=False, hahn=np.array([0, -0.1, 0])))
    # ---------------------------------------------------------------- Gas
    stopfen = nz.drehkoerper([(0, -2.0), (1.05, -2.0), (1.42, 1.0), (1.32, 1.1), (0, 1.1)], 36, 50)
    gr = nz.rohr(nz.kurve([(0, -2.6, 0), (0, 1, 0), (0, 3.6, 0), (0.35, 4.6, 0), (1.4, 5.0, 0), (3.4, 5.0, 0)], 40), 0.32, 16)
    dazu(Typ("gasab", "Stopfen mit Gasableitung", "Gas & Schläuche", [Teil(stopfen, "rotgummi"), Teil(gr, "glas")], [((0, -1, 0), (0, 4.5, 0), 1.4), ((0, 5, 0), (3.4, 5, 0), 0.8)],
             None, 0, [], {"ns": verschiebe(0, 0, 0)}, 2, "Verschließt den Kolben. Ein Schlauch leitet das Gas in ein anderes Gefäß oder in den Kolbenprober.", steht=False))
    kurz = nz.rohr(nz.kurve([(0.55, -2.6, 0), (0.55, 1, 0), (0.55, 3.6, 0), (0.9, 4.6, 0), (1.95, 5.0, 0), (3.45, 5.0, 0)], 40), 0.28, 14)
    lang = nz.rohr(nz.kurve([(-0.55, -2.6, 0), (-0.55, 1, 0), (-0.55, 4.2, 0), (-0.9, 5.2, 0), (-1.95, 5.6, 0), (-3.45, 5.6, 0)], 40), 0.28, 14)
    dazu(Typ("doppel", "Stopfen mit zwei Glasrohren", "Gas & Schläuche", [Teil(stopfen, "rotgummi"), Teil(kurz, "glas"), Teil(lang, "glas")],
             [((0, -1, 0), (0, 4.8, 0), 1.4), ((0.5, 5, 0), (3.4, 5, 0), 0.7), ((-0.5, 5.6, 0), (-3.4, 5.6, 0), 0.7)], None, 0, [], {"ns": verschiebe(0, 0, 0)}, 3.5,
             "Waschflaschen-Aufsatz: Ein Rohr reicht bis in die Flüssigkeit, das andere endet im Gasraum. So lässt sich Gas durch eine Flüssigkeit leiten oder Flüssigkeit mit Gasdruck überdrücken.", steht=False))
    bogen = nz.kurve([(-7.2, 7.2, 0), (-5.6, 8.6, 0), (-1.5, 6.0, 0.6), (2.6, 3.4, 0), (4.4, 7.8, -0.6), (6.4, 8.6, 0), (7.2, 7.2, 0)], 60)
    enden = [Teil(nz.drehkoerper([(0.18, 0), (0.30, 0), (0.30, 7.4), (0.18, 7.4), (0.18, 0)], 16).bewegt(verschiebe(x, 0, 0)), "glas") for x in (-7.2, 7.2)]
    dazu(Typ("schlauch", "Schlauch mit Glasrohren", "Gas & Schläuche", enden + [Teil(nz.rohr(bogen, 0.44, 14), "schlauch")], [((-7, 7, 0), (7, 7, 0), 1.0)], None, 0, [], {}, 7,
             "Verbindet zwei Gefäße und leitet Gas oder Flüssigkeit hinüber. Anklicken, dann erst das eine und danach das andere Gefäß wählen."))
    dazu(Typ("stopfen", "Gummistopfen", "Gas & Schläuche", [Teil(stopfen, "rotgummi")], [((0, -1, 0), (0, 0.8, 0), 1.4)], None, 0, [], {"ns": verschiebe(0, 0, 0)}, 1.5,
             "Verschließt einen Schliff.", steht=False))
    zyl = nz.drehkoerper([(0.35, -1.6), (0.35, 0.0), (1.76, 0.3), (1.76, 15.2), (2.2, 15.3), (2.2, 15.6), (1.6, 15.6), (1.6, 0.45), (0.2, 0.1), (0.2, -1.6), (0.35, -1.6)], 44)
    kolb = nz.drehkoerper([(0, 0.0), (1.57, 0.0), (1.57, 2.6), (1.45, 2.7), (0.5, 2.9), (0.5, 15.8), (1.5, 15.9), (1.5, 16.4), (0, 16.4)], 40, 45)
    Q = verschiebe(-7.5, 6.6, 0) @ drehe("z", -math.pi / 2)
    fuesse = [Teil(nz.quader(0.8, 5.2, 4.2, 0.2).bewegt(verschiebe(x, 2.6, 0)), "teal") for x in (-5.4, 5.2)]
    dazu(Typ("kolbenprober", "Kolbenprober 100 ml", "Gas & Schläuche",
             [Teil(zyl.bewegt(Q), "glas"), Teil(kolb.bewegt(Q), "milchglas", "kolben"), Teil(nz.quader(14.5, 0.7, 5.6, 0.25).bewegt(verschiebe(0, 0.35, 0)), "grau")] + fuesse,
             [((-8, 6.6, 0), (8, 6.6, 0), 2.0), ((-6, 1, 0), (6, 1, 0), 2.2)], None, 100, [], {"flaeche": verschiebe(0, 0, 0)}, 8.5,
             "Fängt Gas auf und misst sein Volumen: Der Stempel wandert nach rechts.", skala=(tuple(range(0, 101, 10)), 2, 0, 100)))
    # ---------------------------------------------------------------- Aufbau
    dazu(Typ("stativ", "Stativ mit Klemme", "Aufbau",
             [Teil(nz.quader(15, 1.2, 9.5, 0.35).bewegt(verschiebe(-5.6, 0.6, 0)), "grau"), Teil(nz.zylinder(0.62, 1, 58, 24, fase=0.15), "stahl"),
              Teil(nz.quader(2.5, 2.6, 2.1, 0.35), "dunkel", "klemme"), Teil(nz.zylinder(0.42, 0, 7.2, 16).bewegt(drehe("z", -math.pi / 2)), "stahl", "klemme"),
              Teil(nz.zylinder(0.3, 0.9, 2.6, 12).bewegt(drehe("x", math.pi / 2)), "stahl", "klemme"), Teil(nz.quader(0.4, 0.8, 2.0, 0.15).bewegt(verschiebe(0, 0, 2.7)), "stahl", "klemme"),
              Teil(nz.quader(1.6, 1.5, 1.5, 0.3).bewegt(verschiebe(7.4, 0, 0)), "dunkel", "klemme"), Teil(_backe(), "stahl", "backe1"), Teil(_backe(True), "stahl", "backe2")],
             [((0, 1, 0), (0, 57, 0), 1.0), ((-12, 0.6, 0), (1.5, 0.6, 0), 3.0)], None, 0, [Anschluss("klemme", verschiebe(11.0, 0, 0), "Klemme", "klemme")],
             {"boden": verschiebe(0, 0, 0)}, 5, "Hält Kolben, Büretten und Kühler in der gewünschten Höhe.", werte={"hoehe": 30.0}))
    loecher = [(-9 + 3.6 * i, 0) for i in range(6)]
    gestell = [Teil(nz.quader(23, 0.9, 5.6, 0.2).bewegt(verschiebe(0, 0.45, 0)), "holz"), Teil(nz.quader(0.9, 9.4, 5.6, 0.2).bewegt(verschiebe(-11.1, 4.7, 0)), "holz"),
               Teil(nz.quader(0.9, 9.4, 5.6, 0.2).bewegt(verschiebe(11.1, 4.7, 0)), "holz")]
    # Lochbrett aus Streifen: vorn, hinten und Stege zwischen den Gläsern
    gestell += [Teil(nz.quader(22, 0.7, 1.55, 0.15).bewegt(verschiebe(0, 8.6, z)), "holz") for z in (-1.95, 1.95)]
    gestell += [Teil(nz.quader(b, 0.7, 2.5, 0.12).bewegt(verschiebe(x, 8.6, 0)), "holz") for x, b in
                [(-10.65, 1.0), (10.55, 1.2)] + [(-7.2 + 3.6 * i, 1.45) for i in range(5)]]
    dazu(Typ("staender", "Reagenzglasständer", "Aufbau", gestell, [((-11, 1, 0), (11, 1, 0), 2.6), ((-11, 8.6, 0), (11, 8.6, 0), 1.8)], None, 0,
             [Anschluss("halter", verschiebe(x, 0.95, z), f"Platz {i + 1}") for i, (x, z) in enumerate(loecher)], {"boden": verschiebe(0, 0, 0)}, 11,
             "Platz für sechs Reagenzgläser."))
    beine = [Teil(nz.rohr([(5.0 * math.cos(w), 15.0, 5.0 * math.sin(w)), (6.6 * math.cos(w), 0.0, 6.6 * math.sin(w))], 0.32, 12), "stahl") for w in (0.5, 2.6, 4.7)]
    draht = [Teil(nz.quader(12.4, 0.10, 0.10, 0.04).bewegt(verschiebe(0, 15.45, z)), "stahl") for z in np.linspace(-6.0, 6.0, 15)] + \
            [Teil(nz.quader(0.10, 0.10, 12.4, 0.04).bewegt(verschiebe(x, 15.50, 0)), "stahl") for x in np.linspace(-6.0, 6.0, 15)]
    ringe = [Teil(nz.torus(5.1, 0.32, 56, 12).bewegt(verschiebe(0, 15.05, 0)), "stahl")]
    dazu(Typ("dreifuss", "Dreifuß mit Keramiknetz", "Aufbau", beine + ringe + [Teil(nz.vereint([d.netz for d in draht]), "stahl"),
                                                                             Teil(nz.zylinder(4.3, 15.42, 15.66, 48, fase=0.08), "keramik")],
             [((0, 15.3, 0), (0, 15.5, 0), 6.0), ((6, 3, 3), (5, 14, 2.4), 1.0), ((-5.6, 3, 3), (-4.4, 14, 2.6), 1.0), ((0, 3, -6.5), (0, 14, -5), 1.0)], None, 0,
             [Anschluss("flaeche", verschiebe(0, 15.68, 0), "Netz"), Anschluss("unten", verschiebe(0, 0, 0), "unter dem Dreifuß")], {"boden": verschiebe(0, 0, 0)}, 7,
             "Darunter passt der Bunsenbrenner, das Netz verteilt die Hitze."))
    # ---------------------------------------------------------------- Wärme und Strom
    br = [Teil(nz.drehkoerper([(0, 0), (3.3, 0), (3.3, 0.5), (2.6, 0.9), (0.9, 1.5), (0.9, 2.4), (0, 2.4)], 44), "grau"), Teil(nz.zylinder(0.78, 2.3, 9.8, 32, 0.74), "stahl"),
          Teil(nz.zylinder(1.0, 2.9, 4.3, 32, fase=0.1), "messing", "luft"), Teil(nz.drehkoerper([(0.74, 9.6), (0.92, 9.7), (0.92, 10.1), (0.62, 10.1), (0.62, 9.0)], 32), "stahl"),
          Teil(nz.rohr([(-0.6, 1.7, 0), (-3.9, 1.7, 0)], 0.38, 14), "messing"), Teil(nz.zylinder(0.55, 0, 1.0, 20, fase=0.1).bewegt(verschiebe(-2.4, 1.9, 0)), "amber"),
          Teil(nz.rohr(nz.kurve([(-3.4, 1.7, 0), (-6, 1.6, 0.2), (-8.5, 0.5, 1.5), (-11, 0.45, 5), (-15, 0.45, 7)], 40), 0.52, 14), "amber")]
    dazu(Typ("brenner", "Bunsenbrenner", "Wärme & Strom", br, [((0, 1, 0), (0, 10, 0), 1.6), ((0, 0.6, 0), (0, 0.7, 0), 3.4)], None, 0,
             [Anschluss("flamme", verschiebe(0, 13.4, 0), "Flamme")], {"boden": verschiebe(0, 0, 0), "unten": verschiebe(0, 0, 0)}, 3.6,
             "Gas und Luftzufuhr einstellbar: leuchtend gelb ohne Luft, rauschend blau und heiß mit Luft.", werte={"gas": 0.0, "luft": 0.8}))
    dazu(Typ("heizplatte", "Heizplatte mit Magnetrührer", "Wärme & Strom",
             [Teil(nz.quader(15, 5.6, 17, 0.8).bewegt(verschiebe(0, 3.2, 1.0)), "hell"), Teil(nz.zylinder(6.7, 5.9, 6.9, 64, fase=0.12), "weiss", "platte"),
              Teil(nz.quader(14, 0.5, 16, 0.2).bewegt(verschiebe(0, 0.35, 1.0)), "gummi")] +
             [Teil(nz.zylinder(1.0, 0, 1.0, 32, fase=0.12).bewegt(verschiebe(x, 2.4, 9.4) @ drehe("x", math.pi / 2)), "dunkel") for x in (-5.0, 5.0)] +
             [Teil(nz.quader(5.4, 2.2, 0.3, 0.1).bewegt(verschiebe(0, 2.6, 9.5)), "anzeige", "anzeige")],
             [((0, 3, 0), (0, 3.4, 0), 7.5), ((-5, 3, 8), (5, 3, 8), 2.4)], None, 0, [Anschluss("flaeche", verschiebe(0, 6.92, 0), "Platte")], {"boden": verschiebe(0, 0, 0)}, 9,
             "Heizt geregelt bis 350 °C und rührt mit einem Magnetstäbchen.", werte={"soll": 0.0, "drehzahl": 0.0}))
    dazu(Typ("netzgeraet", "Netzgerät mit Elektroden", "Wärme & Strom",
             [Teil(nz.quader(13, 7.5, 9, 0.5).bewegt(verschiebe(0, 4.0, 0)), "dunkel"), Teil(nz.quader(6.2, 2.4, 0.3, 0.1).bewegt(verschiebe(-2.4, 5.4, 4.5)), "anzeige", "anzeige"),
              Teil(nz.zylinder(0.9, 0, 0.9, 28, fase=0.1).bewegt(verschiebe(4.3, 5.4, 4.5) @ drehe("x", math.pi / 2)), "grau"),
              Teil(nz.zylinder(0.5, 0, 0.9, 20, fase=0.08).bewegt(verschiebe(-3.0, 1.9, 4.5) @ drehe("x", math.pi / 2)), "blau"),
              Teil(nz.zylinder(0.5, 0, 0.9, 20, fase=0.08).bewegt(verschiebe(0.4, 1.9, 4.5) @ drehe("x", math.pi / 2)), "rot")],
             [((-4, 4, 0), (4, 4, 0), 4.6)], None, 0, [], {"boden": verschiebe(0, 0, 0)}, 7.5,
             "Gleichstrom für die Elektrolyse. Mit einem Becherglas verbinden, dann hängen zwei Graphitelektroden darin.", werte={"volt": 0.0}))
    dazu(Typ("magnesia", "Magnesiastäbchen", "Wärme & Strom",
             [Teil(nz.rohr([(0, 0, 0), (6.4, 3.2, 0)], 0.13, 10), "gluehstab"), Teil(nz.rohr([(5.6, 2.8, 0), (12.6, 6.3, 0)], 0.42, 14), "holz"),
              Teil(nz.kugel(0.24, 14, 8), "gluehstab", "perle")], [((0, 0, 0), (12.6, 6.3, 0), 0.9)], None, 0, [], {"flamme": verschiebe(0, 0, 0)}, 3,
             "Für die Flammenfärbung: Salz auf das Stäbchen geben und in die Brennerflamme halten.", steht=False))
    # ---------------------------------------------------------------- Messen
    therm = nz.drehkoerper([(0, 0), (0.24, 0.08), (0.36, 0.45), (0.30, 1.2), (0.30, 19.6), (0.2, 19.9), (0, 20.0)], 20, 60)
    dazu(Typ("thermometer", "Thermometer", "Messen", [Teil(therm, "glas"), Teil(nz.zylinder(0.24, 0.2, 1.15, 16, 0.10, 0.08), "rot"),
                                                       Teil(nz.zylinder(0.075, 0, 1.0, 10).bewegt(verschiebe(0, 0, 0)), "rot", "saeule"),
                                                       Teil(nz.quader(0.34, 16.5, 0.03, 0.01).bewegt(verschiebe(0, 10.4, -0.12)), "weiss")],
             [((0, 0, 0), (0, 20, 0), 0.7)], None, 0, [], {"sonde": verschiebe(0, 0, 0), "thermo": verschiebe(0, 0, 0)}, 1.5,
             "In ein Gefäß stellen oder oben in den Destillieraufsatz stecken.", steht=False))
    dazu(Typ("phmeter", "pH-Meter", "Messen", [Teil(nz.zylinder(0.42, 0.3, 11, 24, fase=0.1), "dunkel"), Teil(nz.kugel(0.38, 18, 10).bewegt(verschiebe(0, 0.35, 0)), "glas"),
                                               Teil(nz.quader(2.9, 6.2, 1.5, 0.35).bewegt(verschiebe(0, 13.6, 0)), "teal"),
                                               Teil(nz.quader(2.3, 1.7, 0.2, 0.05).bewegt(verschiebe(0, 14.9, 0.72)), "anzeige", "anzeige")],
             [((0, 0, 0), (0, 11, 0), 0.7), ((0, 12, 0), (0, 15.4, 0), 1.6)], None, 0, [], {"sonde": verschiebe(0, 0, 0)}, 1.8, "Misst den pH-Wert der Lösung.", steht=False))
    dazu(Typ("waage", "Laborwaage", "Messen", [Teil(nz.quader(15, 3.4, 18, 0.7).bewegt(verschiebe(0, 1.9, 0.8)), "hell"), Teil(nz.zylinder(5.4, 3.9, 4.3, 56, fase=0.1), "stahl"),
                                               Teil(nz.zylinder(1.6, 3.5, 3.95, 24), "dunkel"),
                                               Teil(nz.quader(7.4, 2.0, 0.3, 0.1).bewegt(verschiebe(0, 2.2, 9.75)), "anzeige", "anzeige")],
             [((0, 2, 0), (0, 2.4, 0), 7.2), ((-5, 2, 8), (5, 2, 8), 2.0)], None, 0, [Anschluss("flaeche", verschiebe(0, 4.32, 0), "Waagschale")], {"boden": verschiebe(0, 0, 0)}, 9,
             "Zeigt die Masse auf 0,01 g an.", werte={"tara": 0.0}))
    # ---------------------------------------------------------------- Hilfsmittel (erscheinen nur beim Zugeben)
    for key, r, h in (("flasche_s", 1.7, 5.0), ("flasche_m", 2.5, 7.4), ("flasche_l", 3.6, 9.6), ("flasche_x", 4.5, 11.6)):
        innen = [(0, 0.25), (r, 0.25, 0.5), (r, h, r * 0.55), (1.0, h + r * 0.55, 0.4), (1.0, h + r * 0.55 + 1.6), (1.1, h + r * 0.55 + 1.8)]
        dazu(_gefaess(key, "Vorratsflasche", innen, 0.16, 0.22, 0, 0.14, huelle=1, gruppe=""))
    pip = nz.drehkoerper([(0.06, 0), (0.12, 0.02), (0.34, 3.0), (0.34, 11.0), (0.24, 11.0), (0.24, 3.0), (0.06, 0)], 20)
    dazu(Typ("pipette", "Pipette", "", [Teil(pip, "glas"), Teil(nz.drehkoerper([(0, 10.6), (0.42, 10.6), (0.42, 11.6), (0.72, 12.6), (0.72, 14.0), (0.4, 15.0), (0, 15.1)], 24, 60), "rotgummi"),
                                        Teil(nz.drehkoerper([(0.0, 0.1), (0.05, 0.1), (0.235, 3.0), (0.235, 7.5), (0, 7.5)], 16), "fuellung", "fuellung")], [], None, steht=False))
    blatt = nz.drehkoerper([(0, -0.62), (0.75, -0.42), (1.12, 0.0), (1.05, 0.02), (0.70, -0.34), (0, -0.54)], 32).bewegt(nz.skaliere(1.5, 1, 1))
    haufen = nz.drehkoerper([(0.0, -0.45), (0.95, -0.12), (0.72, 0.16), (0.38, 0.40), (0, 0.50)], 28, 60).bewegt(nz.skaliere(1.42, 1, 0.95))
    dazu(Typ("loeffel", "Löffel", "", [Teil(blatt, "stahl"), Teil(nz.rohr(nz.kurve([(-1.5, 0.02, 0), (-3.5, 0.5, 0), (-8, 1.1, 0), (-14, 1.4, 0)], 24), 0.22, 12), "stahl"),
                                       Teil(haufen, "fuellung", "fuellung")], [], None, steht=False))
    lanze = nz.drehkoerper([(0.07, 0), (0.15, 0.02), (0.20, 0.6), (0.20, 24.0), (0.13, 24.0), (0.13, 0.6), (0.07, 0)], 20)
    dazu(Typ("lanze", "Gasrohr", "", [Teil(lanze, "glas"), Teil(nz.rohr(nz.kurve([(0, 22.6, 0), (0, 25.5, 0), (-2.2, 29.0, -1.0), (-8.0, 31.5, -4.0), (-18.0, 33.0, -10.0)], 36), 0.34, 14), "rotgummi")], [], None, steht=False))
    span = nz.quader(0.34, 13.0, 0.22, 0.05).bewegt(verschiebe(0, 6.5, 0))
    dazu(Typ("span", "Holzspan", "", [Teil(span, "holz"), Teil(nz.quader(0.36, 1.1, 0.24, 0.08).bewegt(verschiebe(0, 0.5, 0)), "graphit")], [], None, steht=False))
    return t


def _backe(unten=False):
    """Eine Hälfte der Klemme, für Radius 1 gebaut; wird auf das Gerät skaliert."""
    w = np.linspace(0.35, math.pi - 0.25, 16)
    vz = -1 if unten else 1
    P = np.c_[-np.cos(w) * 1.13, 0 * w, vz * np.sin(w) * 1.13]
    return nz.rohr(P, 0.13, 10)


TYPEN = baue()
GERAETE_GRUPPEN = ["Glasgeräte", "Gas & Schläuche", "Aufbau", "Wärme & Strom", "Messen"]
KORKRING = nz.torus(2.7, 0.85, 48, 14)                    # Unterlage für Rundkolben
KORK_HOEHE = 0.95
RUEHRFISCH = nz.rohr([(-1.25, 0, 0), (-1.1, 0, 0), (1.1, 0, 0), (1.25, 0, 0)], [0.12, 0.3, 0.3, 0.12], 14)
