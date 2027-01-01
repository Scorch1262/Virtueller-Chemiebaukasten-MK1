"""Die Laborwelt: Geräte auf dem Tisch, Verbindungen, Gießen, Heizen, Gase, Destillation und alle sichtbaren Teilchen."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .chemie import GASVOL, RAUM, Inhalt
from .geraete import KORK_HOEHE, TYPEN
from .netz import drehe, verschiebe
from . import formel, reaktionen
from . import leitung
from .stoffe import BRENNGAS, CHEMIKALIEN, FEST, FLAMMEN, GASE, GIFTIG, chemikalie_portion
from .stroemung import Stroemung

DAMPF = {g for g, _p in reaktionen.DAEMPFE.values()}
LEICHT = {k for k, (flamm, *_r) in reaktionen.BRENNSTOFF.items() if flamm < 0}   # zünden auch auf Abstand

G = 981.0
TISCH = (62.0, 34.0)                      # halbe Breite und Tiefe der Arbeitsfläche
STUECK_MASSE = {"granalie": 0.8, "brocken": 1.9, "band": 0.12, "nagel": 3.0, "draht": 4.0, "kristall": 0.5, "perle": 0.16, "wuerfel": 9.0, "klumpen": 0.35, "folie": 0.25}
STUECK_GROESSE = {"granalie": 0.32, "brocken": 0.52, "band": 1.0, "nagel": 1.0, "draht": 1.0, "kristall": 0.42, "perle": 0.22, "wuerfel": 1.0, "klumpen": 0.44, "folie": 0.42}
GARTEN = {"CuSO4k": (0.35, 0.72, 0.86), "FeCl3": (0.72, 0.36, 0.08), "CoCl2": (0.30, 0.22, 0.72), "NiSO4": (0.35, 0.78, 0.42), "CaCl2k": (0.93, 0.95, 0.96)}


def weich(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


@dataclass
class Stueck:
    """Ein festes Teil im Gefäß: Granalie, Nagel, Kristall, Eiswürfel."""
    stoff: str
    pos: np.ndarray
    dreh: np.ndarray
    groesse: float
    form: int
    ziel_y: float
    v: float = 0.0
    ruht: bool = False
    phase: float = 0.0


@dataclass
class Trieb:
    """Etwas, das wächst: Röhre im chemischen Garten, Silbernadel, Kristallnadel."""
    art: str                              # 'roehre', 'nadel', 'knolle', 'kristallnadel'
    pfad: np.ndarray
    radius: float
    farbe: tuple
    ziel: float = 1.0
    laenge: float = 0.0                   # Anteil 0..1
    tempo: float = 0.1                    # Anteil je Sekunde


class Schaubild:
    """Sichtbarer Zustand eines Gefäßinhalts."""

    def __init__(self, form):
        self.stroem = Stroemung(form)
        self.blasen = np.zeros((0, 5), np.float32)        # x y z Radius Tempo
        self.schaum = 0.0
        self.schaum_farbe = (1.0, 1.0, 1.0)
        self.stuecke = []
        self.triebe = []
        self.kopf = {}                                    # Gasanteile über der Flüssigkeit, Rest ist Luft
        self.schwapp = np.zeros(2)
        self.schwapp_v = np.zeros(2)
        self.kondens = 0.0
        self.dampf = 0.0
        self.wirbel = 0.0
        self.winkel = 0.0
        self.welle = 0.0
        self.kristalle = {}
        self.alt_pos = None
        self.farbe_alt = None
        self.warten, self.gleich = 0.0, None
        self.blasen_rest = 0.0
        self.gasrate = 0.0
        self.kohle = 0.0                                  # ml Kohlenstoffschaum
        self.saeule = 0.0                                 # Höhe der Säule über dem Rand in cm
        self.mundflamme = None                            # brennendes Gas an der Öffnung: [Höhe, Luft, Farbe, Stärke]
        self.schwaden = 0.0
        self.abgabe = {}                                  # Gas -> ml je Sekunde Laborzeit, geglättet
        self.gesamt = {}                                  # Gas -> ml seit Beginn
        self.film = np.zeros((0, 5), np.float32)          # Bläschen an der Oberfläche: x z Radius Alter Leben
        self.zeichenrest = 0.0
        self.luft_alt = None                              # geschlossenes Gefäß: (Gasraum ml, Gastemperatur, Wasserdampf) beim letzten Schritt


class Geraet:
    def __init__(self, typ, nr, x=0.0, z=0.0):
        self.typ, self.nr = typ, nr
        self.x, self.z, self.dreh = x, z, 0.0
        self.eltern, self.platz = None, -1
        self.kinder = []
        self.werte = dict(typ.werte)
        if typ.form is not None and typ.steht:
            self.werte.update(heben=0.0, kipp=0.0)
        self.inhalt = Inhalt(huelle=typ.huelle) if typ.form is not None else None
        self.bild = Schaubild(typ.form) if typ.form is not None else None
        self.hand = None                                  # von einer Animation vorgegebene Lage
        self.ziel = None                                  # Elektroden des Netzgeräts führen zu diesem Gerät
        self.gas = {}                                     # Kolbenprober: Zusammensetzung in ml
        self.t_ist = RAUM                                 # Heizplatte, Thermometer, Aufsatz
        self.zulauf = 0.0                                 # aus der Bürette zugetropfte ml
        self.verlauf = []                                 # (Zeit, T, pH, V, Gas, Zulauf)
        self.salz = {}                                    # Magnesiastäbchen
        self.kondensat = []                               # Kühler: Warteschlange (Restzeit, Portion)
        self.kathode = 0.0                                # abgeschiedenes Kupfer in mol
        self.pruefen = None                               # nach einer Zugabe: [Restzeit, gemeldete Vorgänge]
        self.sperre = None                                # gesperrte Mischung: (Sperre, beteiligte Stoffe)
        self.tropfrest = 0.0
        self.M = np.eye(4)

    @property
    def name(self):
        return self.typ.name

    def wurzel(self):
        g = self
        while g.eltern is not None:
            g = g.eltern
        return g

    def anschluss_matrix(self, i):
        a = self.typ.anschluesse[i]
        return (verschiebe(0, self.werte["hoehe"], 0) @ a.M) if a.knoten == "klemme" else a.M

    def matrix(self):
        if self.hand is not None:
            return self.hand
        kork = verschiebe(0, KORK_HOEHE, 0) if self.typ.rundboden else np.eye(4)
        if self.eltern is not None:
            a = self.eltern.typ.anschluesse[self.platz]
            M = self.eltern.matrix() @ self.eltern.anschluss_matrix(self.platz)
            S = self.typ.stecker.get(a.art)
            if S is None:
                S = np.eye(4)
            if a.art == "flaeche":
                if self.typ.rundboden and self.eltern.typ.key != "dreifuss":
                    M = M @ kork
                return M @ drehe("y", self.dreh)
            return M @ (drehe("y", self.dreh) if a.art in ("klemme", "ns", "sonde", "halter", "bad", "thermo", "unten", "flamme") else np.eye(4)) @ np.linalg.inv(S)
        M = verschiebe(self.x, 0, self.z) @ drehe("y", self.dreh)
        if self.typ.form is not None and self.typ.steht:
            h, k = self.werte.get("heben", 0.0), math.radians(self.werte.get("kipp", 0.0))
            if self.typ.rundboden and h < 0.01 and k == 0:
                M = M @ kork
            if k:
                r = self.typ.form.rmax
                M = M @ verschiebe(r, h, 0) @ drehe("z", -k) @ verschiebe(-r, 0, 0)
            elif h:
                M = M @ verschiebe(0, h, 0)
        elif not self.typ.steht and self.typ.form is None and self.typ.key in ("thermometer", "phmeter"):
            M = M @ verschiebe(0, 0.5, 0) @ drehe("z", -math.pi / 2) if self.typ.key == "thermometer" else M @ verschiebe(0, 0.8, 0) @ drehe("z", -math.pi / 2)
        elif self.typ.key in ("gasab", "doppel", "stopfen", "tropf"):
            M = M @ verschiebe(0, 2.6 if self.typ.key in ("gasab", "doppel") else 2.1, 0)
        elif self.typ.key == "trichter":
            M = M @ verschiebe(0, 7.15, 0) @ drehe("x", math.pi)
        elif self.typ.key == "kuehler":
            M = M @ verschiebe(-10, 1.7, 0) @ drehe("z", -math.pi / 2)
        elif self.typ.key == "aufsatz":
            M = M @ verschiebe(0, 2.2, 0)
        elif self.typ.key in ("buerette", "scheide", "reagenz"):
            M = M @ verschiebe(-8, {"buerette": 1.2, "scheide": 4.0, "reagenz": 1.0}[self.typ.key], 0) @ drehe("z", -math.pi / 2 * 0.97)
        elif self.typ.key == "magnesia":
            M = M @ verschiebe(0, 0.3, 0) @ drehe("z", -0.44)
        return M

    def mund(self):
        """Mitte der Öffnung in Weltkoordinaten."""
        return (self.M @ np.array([0, self.typ.form.y1, 0, 1.0]))[:3]

    def oben_lokal(self):
        """Senkrechte im Gefäß, mit Schwappen."""
        o = self.M[1, :3].copy()
        if self.bild is not None:
            o[0] += self.bild.schwapp[0]
            o[2] += self.bild.schwapp[1]
        return o / np.linalg.norm(o)

    def pegel(self, ml=None):
        return self.typ.form.pegel(self.inhalt.volumen() + self.inhalt.v_stuecke() if ml is None else ml, self.oben_lokal())

    def pegel_welt(self):
        """Höhe der Flüssigkeitsoberfläche über dem Tisch."""
        return float(self.M[1, 3] + self.pegel())

    def kind(self, *keys):
        return next((k for k in self.kinder if k.typ.key in keys), None)

    def hals_kind(self):
        """Was auf dem Hauptschliff sitzt."""
        return next((k for k in self.kinder if self.typ.anschluesse[k.platz].art == "ns" and self.typ.anschluesse[k.platz].name == "Schliff"), None)

    def verschlossen(self):
        """Alle Schliffe dicht (Stopfen oder Tropftrichter ohne Gasableitung)?"""
        ns = [i for i, a in enumerate(self.typ.anschluesse) if a.art == "ns"]
        if not ns:
            return False
        besetzt = {k.platz: k.typ.key for k in self.kinder}
        return all(besetzt.get(i) in ("stopfen", "tropf") for i in ns)


@dataclass
class Strahl:
    """Sichtbarer Flüssigkeitsstrahl von einer Öffnung nach unten."""
    ort: np.ndarray
    v: np.ndarray
    ziel_y: float
    farbe: tuple
    radius: float
    rate: float = 0.0
    trueb: float = 0.0
    trueb_farbe: tuple = (1, 1, 1)
    anfang: float = 0.0                   # Zeit seit Beginn: wie weit der Strahl schon gefallen ist
    ende: float = -1.0                    # Zeit seit dem Abreißen
    lebt: bool = True


class Partikel:
    """Freie Teilchen im Raum: Dampf, Funken, Tropfen, Pulver, Schaumflocken."""
    ART = {"dampf": 0, "funke": 1, "tropfen": 2, "korn": 3, "schaum": 4, "rauch": 5, "schwaden": 7, "schliere": 8}

    def __init__(self, n=6000):
        self.n, self.z = n, np.random.default_rng(1)
        self.d = np.zeros((n, 16), np.float32)            # x y z vx vy vz r alter leben art cr cg cb a ziel_y extra
        self.frei = 0

    def neu(self, art, ort, v, r, leben, farbe, a=1.0, ziel=-1e9, extra=0.0):
        i = self.frei
        self.frei = (i + 1) % self.n
        self.d[i] = (*ort, *v, r, 0, leben, self.ART[art], *farbe, a, ziel, extra)

    def schritt(self, dt):
        d = self.d
        k = np.nonzero(d[:, 8] > 0)[0]
        if not len(k):
            return
        q = d[k]
        q[:, 7] += dt
        art = q[:, 9]
        fall = (art == 2) | (art == 3)
        q[fall, 4] -= G * dt
        fk = art == 1
        q[fk, 4] -= 260 * dt
        ds = (art == 0) | (art == 5)
        if ds.any():
            m = int(ds.sum())
            w = q[ds]
            w[:, 3:6] *= math.exp(-dt * 1.1)
            w[:, 4] += np.where(w[:, 9] == 0, 9.0, 7.0) * dt
            w[:, 3] += self.z.normal(0, 14, m) * dt
            w[:, 5] += self.z.normal(0, 14, m) * dt
            w[:, 6] += (1.1 + 0.2 * w[:, 6]) * dt
            q[ds] = w
        sw = art == 7
        if sw.any():                                      # schwere farbige Gase fließen über den Rand und kriechen über den Tisch
            w = q[sw]
            m = len(w)
            w[:, 3:6] *= math.exp(-dt * 1.6)
            w[:, 4] -= w[:, 15] * dt
            w[:, 3] += self.z.normal(0, 16, m) * dt
            w[:, 5] += self.z.normal(0, 16, m) * dt
            unten = w[:, 1] < w[:, 6] * 0.55
            w[unten, 4] = np.maximum(w[unten, 4], 0)
            a = np.maximum(np.hypot(w[unten, 3], w[unten, 5]), 1e-3)
            schub = np.maximum(7.0 - a, 0) * dt * 2.0
            w[unten, 3] += w[unten, 3] / a * schub
            w[unten, 5] += w[unten, 5] / a * schub
            w[:, 6] += (0.75 + 0.10 * w[:, 6]) * dt
            q[sw] = w
        sl = art == 8
        if sl.any():                                      # farbloses Gas: leichtes steigt auf, schweres sinkt über den Rand
            w = q[sl]
            m = len(w)
            w[:, 3] *= math.exp(-dt * 1.2)
            w[:, 5] *= math.exp(-dt * 1.2)
            w[:, 4] += (w[:, 15] - w[:, 4]) * min(1.0, dt * 1.6)
            w[:, 3] += self.z.normal(0, 13, m) * dt
            w[:, 5] += self.z.normal(0, 13, m) * dt
            unten = w[:, 1] < w[:, 6]
            w[unten, 4] = np.maximum(w[unten, 4], 0)
            w[:, 6] += 0.55 * dt
            q[sl] = w
        sf = art == 4
        if sf.any():                                      # Schaum quillt, rutscht am Glas hinunter und breitet sich aus
            w = q[sf]
            unten = w[:, 1] < w[:, 6] * 0.6 + 0.05
            w[:, 4] -= 62 * dt
            w[:, 3:6] *= math.exp(-dt * 3.0)
            w[unten, 4] = np.maximum(w[unten, 4], 0)
            dx, dz = w[unten, 0] - w[unten, 14], w[unten, 2] - w[unten, 15]
            a = np.maximum(np.hypot(dx, dz), 0.3)         # am Tisch drückt der Nachschub nach außen
            zufall = (w[unten, 6] * 97.0) % 1.0
            schub = 95 * dt * np.exp(-a / 7) * (0.15 + 1.1 * zufall) * (w[unten, 7] < 3.2)
            w[unten, 3:6] *= math.exp(-dt * 2.5)
            w[unten, 3] += dx / a * schub
            w[unten, 5] += dz / a * schub
            w[:, 1] = np.maximum(w[:, 1], w[:, 6] * 0.5)
            q[sf] = w
        q[:, :3] += q[:, 3:6] * dt
        tot = (q[:, 7] > q[:, 8]) | (fall & (q[:, 1] < q[:, 14]))
        q[tot, 8] = 0
        d[k] = q

    def aktive(self):
        return self.d[self.d[:, 8] > 0]


class Labor:
    """Alle Geräte und Vorgänge."""

    def __init__(self):
        self.geraete = []
        self.nr = 0
        self.zeit = 0.0
        self.laborzeit = 0.0
        self.ablaeufe = []
        self.straehle = {}
        self.fallend = []                                 # (Restzeit, Portion, Ziel, Ort lokal, Quelle)
        self.partikel = Partikel()
        self.pfuetzen = []                                # [x, z, ml, Farbe]
        self.schlaeuche = []                              # leitung.Schlauch
        self.schlauchnr = 0
        self.tempo = 1.0
        self.gase_zeigen = True                           # Schlieren und Formeln über Gasquellen
        self.requisiten = []                              # Flasche, Löffel, Pipette während einer Animation
        self.gaszeichen = []                              # aufsteigende Formeln über Gasquellen: [Ort, Tempo, Alter, Leben, Text, giftig]
        self.scherben = []                                # [Ort, Tempo, Drehung, Drehachse, Größe, Form, ruht]
        self.scherben_stand = 0
        self.feuerbaelle = []                             # [Ort, Alter, Größe, Farbe]
        self.journal = []
        self.blitz = 0.0
        self.knall = 0.0
        self.z = np.random.default_rng(7)
        self.bild_nr = 0
        self.messzeit = 0.0

    # ------------------------------------------------------------------ Geräte verwalten
    def neu(self, key, x=0.0, z=0.0):
        self.nr += 1
        g = Geraet(TYPEN[key], self.nr, x, z)
        g.M = g.matrix()
        self.geraete.append(g)
        return g

    def suche(self, nr):
        return next((g for g in self.geraete if g.nr == nr), None)

    def entferne(self, g):
        for k in list(g.kinder):
            self.loesen(k)
        self.loesen(g)
        for a in self.geraete:
            if a.ziel is g:
                a.ziel = None
        if g in self.geraete:
            self.geraete.remove(g)
        self.straehle.pop(g.nr, None)
        self.schlaeuche = [s for s in self.schlaeuche if s.a.g is not g and s.b.g is not g]
        self.ablaeufe = [a for a in self.ablaeufe if g not in getattr(a, "beteiligt", ())]
        for a in self.geraete:
            if a.hand is not None and not any(a in getattr(b, "beteiligt", ()) for b in self.ablaeufe):
                a.hand = None

    def leeren(self):
        nr = self.nr
        self.__init__()
        self.nr = nr

    def belegt(self, eltern, i):
        return any(k.platz == i for k in eltern.kinder)

    def verbinden(self, kind, eltern, i):
        self.loesen(kind)
        kind.eltern, kind.platz = eltern, i
        eltern.kinder.append(kind)
        kind.dreh = 0.0
        if "heben" in kind.werte:
            kind.werte["heben"] = kind.werte["kipp"] = 0.0
        if kind.typ.key in leitung.STOPFEN_TYPEN:
            leitung.ausrichten(self, kind)
        self.lagen()

    def stecke(self, kind, eltern, name=None, art=None):
        """Verbindet mit dem ersten freien passenden Anschluss."""
        for i, a in enumerate(eltern.typ.anschluesse):
            if a.art == "ns" and a.name == "Schliff" and self.schlauch_an(eltern, "rohr") is not None:
                continue
            if a.art in kind.typ.stecker and not self.belegt(eltern, i) and (name is None or a.name == name) and (art is None or a.art == art):
                self.verbinden(kind, eltern, i)
                return True
        return False

    def loesen(self, kind):
        if kind.eltern is None:
            return
        M = kind.matrix()
        kind.eltern.kinder.remove(kind)
        kind.eltern, kind.platz = None, -1
        kind.x, kind.z = float(M[0, 3]), float(M[2, 3])

    # ------------------------------------------------------------------ Schläuche
    def schlauch(self, g, q, art_a=None, art_b=None):
        """Schlauch von g nach q legen. Rückgabe: Schlauch oder ein Text mit dem Grund, warum es nicht geht."""
        return leitung.verbinde(self, g, q, art_a, art_b)

    def schlauch_an(self, g, art=None):
        """Erster Schlauch an diesem Gerät (und Anschluss) oder None."""
        return next((s for s in self.schlaeuche if any(e.g is g and art in (None, e.art) for e in (s.a, s.b))), None)

    def schlaeuche_von(self, g):
        """Alle Schläuche, die an diesem Gefäß oder seinem Stopfen hängen."""
        return [s for s in self.schlaeuche if any(e.g is g or e.g.eltern is g for e in (s.a, s.b))]

    def dicht(self, g):
        """Sitzt auf jedem Schliff etwas, durch das kein Gas frei entweicht?"""
        ns = [i for i, a in enumerate(g.typ.anschluesse) if a.art == "ns"]
        if not ns or not g.kinder:
            return False
        for i in ns:
            k = next((q for q in g.kinder if q.platz == i), None)
            if k is None:
                return False
            if k.typ.key in ("stopfen", "tropf"):
                continue
            if k.typ.key not in leitung.STOPFEN_TYPEN or self.schlauch_an(k, "kurz") is None:
                return False
        return True

    def passende(self, kind):
        """Freie Anschlüsse, auf die das Gerät passt: (Eltern, Nummer, Weltpunkt)."""
        eigene = set()

        def sammle(g):
            eigene.add(g.nr)
            for k in g.kinder:
                sammle(k)
        sammle(kind)
        aus = []
        for g in self.geraete:
            if g.nr in eigene:
                continue
            for i, a in enumerate(g.typ.anschluesse):
                if a.art not in kind.typ.stecker or self.belegt(g, i):
                    continue
                if a.art == "ns" and a.name == "Schliff" and self.schlauch_an(g, "rohr") is not None:
                    continue                              # in der Öffnung steckt schon ein Glasrohr
                if a.art == "flaeche" and kind.typ.key == "kolbenprober":
                    continue
                if a.art in ("sonde", "bad") and g.wurzel().typ.key == kind.typ.key:
                    continue
                M = g.matrix() @ g.anschluss_matrix(i)
                aus.append((g, i, M[:3, 3]))
        return aus

    def lagen(self):
        for g in self.geraete:
            g.M = g.matrix()

    def freier_platz(self, typ, x=0.0, z=4.0):
        """Nächster freier Platz auf dem Tisch."""
        def frei(px, pz):
            for g in self.geraete:
                if g.eltern is None and g.hand is None and math.hypot(g.x - px, g.z - pz) < g.typ.radius + typ.radius + 1.0:
                    return False
            return True
        for r in np.arange(0, 60, 2.5):
            for w in np.linspace(0, 2 * math.pi, max(1, int(r * 2)), endpoint=False):
                px, pz = x + r * math.cos(w), z + r * math.sin(w) * 0.8
                if abs(px) < TISCH[0] - typ.radius and -TISCH[1] + typ.radius < pz < TISCH[1] - typ.radius and frei(px, pz):
                    return float(px), float(pz)
        return x, z

    # ------------------------------------------------------------------ Journal
    def notiz(self, titel, text="", geraet=None, art="info", key="", warnung=""):
        self.journal.append({"zeit": self.laborzeit, "titel": titel, "text": text, "geraet": geraet.name if geraet else "", "art": art, "key": key} | ({"warnung": warnung} if warnung else {}))
        if len(self.journal) > 400:
            del self.journal[:100]

    # ------------------------------------------------------------------ Zugabe in ein Gefäß
    def einbringen(self, g, portion, t=RAUM, ort=(0.0, 0.0), tempo=-26.0, sichtbar=True):
        """Portion (dict oder Inhalt) landet an ort (x, z lokal) im Gefäß g: Chemie und sichtbare Schliere."""
        i, b = g.inhalt, g.bild
        if isinstance(portion, Inhalt):
            t, stoffe = portion.t, portion.n
        else:
            stoffe = portion
        if not stoffe:
            return
        vorher = i.volumen()
        menge = sum(x * 18.0 for k, x in stoffe.items() if k == "H2O") + sum(x * 58 for k, x in stoffe.items() if k == "EtOH")
        lokal, trueb = None, 0.0
        if vorher > 2 and sichtbar and menge > 0.005:
            probe = Inhalt(i.t, 0.0)                      # Farbe an der Einlaufstelle: wenig Lösung mit viel Zugabe
            f = min(1.0, 2.0 * menge / vorher)
            probe.n = {k: x * f for k, x in i.n.items() if k not in FEST}
            probe.zugeben(dict(stoffe), t)
            if any(k in FEST for k in stoffe) or len(probe.n) > 3:
                probe.schritt(0.15)
            lokal = probe.farbe()
            fv, fg = i.trueb()[1], probe.trueb()[1]
            trueb = min(3.0, 1.0 if fg > 1e-4 and fv < 1e-6 else fg / max(fv, 1e-5))
        elif sichtbar and menge <= 0.005:                 # Pulver: gesättigte Schliere unter dem Korn
            geloest = {}
            for k in stoffe:
                fs = FEST.get(k)
                if fs is not None and fs.ionen and fs.s20:
                    for ion, z in fs.ionen.items():
                        geloest[ion] = geloest.get(ion, 0) + z
            if geloest and vorher > 2:
                probe = Inhalt(i.t, 0.0)
                probe.n = {k: x * 0.02 for k, x in i.n.items() if k not in FEST}
                v = max(probe.v_wasser(), 0.1)
                for ion, z in geloest.items():
                    probe.add(ion, z * 0.25 * v / 1000)
                lokal = probe.farbe()
        i.zugeben(stoffe, t)
        if vorher > 1 and menge > 0.005 and "CO3" in i.n:
            p = portion
            if not isinstance(p, Inhalt):
                p = Inhalt(t, 0.0)
                p.n = dict(stoffe)
            reaktionen.aufschaeumen(i, p)
        b.farbe_alt = i.farbe()
        if b.stroem.hoch == 0.0 or vorher < 1.0:
            b.stroem.pegel(g.typ.form.hoehe(max(i.volumen(), 0.2)))
            if vorher < 1.0:
                b.stroem.fuellen(i.farbe(), i.schwebe)
        if lokal is not None:
            r = min(0.42, 0.13 + 0.05 * math.sqrt(max(menge, 0.0)))
            b.stroem.zufluss(ort, lokal, trueb, 0.75 if menge > 0.2 else 0.55, tempo, 0.018 if menge > 0.005 else 0.03, r * g.typ.form.rmax)
        b.welle = min(1.0, b.welle + 0.25 + menge * 0.2)

    def stuecke_einwerfen(self, g, stoff, mol, ort=None):
        """Feste Teile fallen ins Gefäß."""
        f = FEST[stoff]
        gramm = mol * f.M
        je = STUECK_MASSE.get(f.stueck, 1.0)
        n = int(np.clip(round(gramm / je), 1, 16))
        form = g.typ.form
        for k in range(n):
            s = STUECK_GROESSE.get(f.stueck, 0.4)
            if f.stueck in ("brocken", "granalie", "kristall", "perle", "wuerfel", "klumpen", "folie"):
                s *= (gramm / n / je) ** (1 / 3) * self.z.uniform(0.85, 1.15)
            self._stueck(g, stoff, s, form)
        g.inhalt.add(stoff, mol)

    def _stueck(self, g, stoff, s, form):
        f, b = FEST[stoff], g.bild
        rb = float(form.radius(form.y0 + 0.6))
        dreh = np.eye(3)
        if f.stueck in ("nagel", "draht"):
            r = form.rmax
            w = self.z.uniform(0, 2 * math.pi)
            if f.stueck == "nagel":
                a = math.asin(min(0.95, max(0.0, min(2 * rb * 0.8, 4.0) / 5.0)))
                u = min(rb * 0.82, 2.4)
                pos = np.array([math.cos(w) * u, 0, math.sin(w) * u])
                R = drehe("y", -w)[:3, :3] @ drehe("z", a)[:3, :3]
                dreh = R
                if form.y1 - form.y0 > 12 and r < 1.2:
                    dreh, pos = drehe("z", 0.12)[:3, :3], np.array([0.3, 0, 0])
                y = form.y0 + 0.2
            else:
                n = sum(1 for q in b.stuecke if q.stoff == stoff)
                pos = np.array([0.0, 0, 0]) if n == 0 else np.array([math.cos(w) * rb * 0.5, 0, math.sin(w) * rb * 0.5])
                y = form.y0 + 0.1
        else:
            dreh = drehe(self.z.normal(size=3) + 1e-3, self.z.uniform(0, 6))[:3, :3]
            frei = max(rb - s * 1.1, 0.02)
            best = None
            for _ in range(10):
                q, w = frei * math.sqrt(self.z.uniform()), self.z.uniform(0, 2 * math.pi)
                px, pz = q * math.cos(w), q * math.sin(w)
                y = form.y0 + s * 0.75
                r0 = math.hypot(px, pz)
                while float(form.radius(y)) < r0 + s * 0.7 and y < form.y1:
                    y += 0.1
                for o in b.stuecke:
                    if FEST[o.stoff].stueck in ("nagel", "draht"):
                        continue
                    d = math.hypot(o.pos[0] - px, o.pos[2] - pz)
                    e = (o.groesse + s) * 0.85
                    if d < e:
                        y = max(y, o.ziel_y + math.sqrt(max(e * e - d * d, 0)) * 0.9)
                if best is None or y < best[0]:
                    best = (y, px, pz)
            y, px, pz = best
            pos = np.array([px, 0, pz])
        pos[1] = form.y1 + 1.5 + self.z.uniform(0, 1.5)
        b.stuecke.append(Stueck(stoff, pos, dreh, s, int(self.z.integers(0, 5)), y, phase=self.z.uniform(0, 6)))

    # ------------------------------------------------------------------ Hauptschritt
    def schritt(self, dt, tempo=1.0):
        """dt: sichtbare Zeit in s, tempo: Zeitraffer für Chemie, Wärme und Ausfluss."""
        self.zeit += dt
        self.tempo = tempo
        self.laborzeit += dt * tempo
        self.bild_nr += 1
        self.blitz = max(0.0, self.blitz - dt * 3)
        self.knall = max(0.0, self.knall - dt * 2.5)
        self.requisiten = []
        for a in list(self.ablaeufe):
            if a.warten_auf and any(b in self.ablaeufe for b in a.warten_auf):
                continue
            if a.schritt(self, dt, tempo):
                a.ende(self)
                if a in self.ablaeufe:
                    self.ablaeufe.remove(a)
        self.lagen()
        for s in self.straehle.values():
            s.lebt = False
        self._heizquellen(dt, tempo)
        self.bewegt = 0
        for g in list(self.geraete):
            if g not in self.geraete:                     # in diesem Bild zersprungen
                continue
            if g.inhalt is not None:
                self._gefaess(g, dt, tempo)
            else:
                self._geraet(g, dt, tempo)
        for s in list(self.schlaeuche):
            if s in self.schlaeuche:
                s.schritt(self, dt, tempo)
        self._freie_rohre(dt, tempo)
        self._nachbarn(dt, tempo)
        self._scherben_fallen(dt)
        for f in self.feuerbaelle:
            f[1] += dt
        self.feuerbaelle = [f for f in self.feuerbaelle if f[1] < 1.1]
        self._fallendes(dt)
        for k in list(self.straehle):
            s = self.straehle[k]
            s.anfang += dt
            if not s.lebt:
                s.ende = max(0.0, s.ende) + dt
                if s.ende > 0.5:
                    del self.straehle[k]
            else:
                s.ende = -1.0
        self.partikel.schritt(dt)
        for q in self.gaszeichen:
            q[0] = q[0] + q[1] * dt
            q[0][1] = max(q[0][1], 0.8)
            q[2] += dt
        self.gaszeichen = [q for q in self.gaszeichen if q[2] < q[3]]
        self.messzeit += dt
        if self.messzeit > 0.5:
            self.messzeit = 0.0
            self._messen()

    # ------------------------------------------------------------------ Wärme
    def _heizquellen(self, dt, tempo):
        self.waerme = {}
        for g in self.geraete:
            k = g.typ.key
            if k == "brenner" and g.werte["gas"] > 0.02:
                p = (g.M @ np.array([0, 10.1, 0, 1.0]))[:3]
                ziel, best = None, 24.0
                for q in self.geraete:
                    if q.inhalt is None or q is g or q.hand is not None:
                        continue
                    u = q.M[:3, 3]
                    if math.hypot(u[0] - p[0], u[2] - p[2]) < q.typ.form.rmax * 0.75 + 0.8 and -0.5 < u[1] - p[1] < best:
                        ziel, best = q, u[1] - p[1]
                g.werte["treffer"] = float(best) if ziel is not None else 0.0
                self._flamme_zuendet(g, ziel, dt)
                if ziel is not None:
                    w = 560 * g.werte["gas"] * (0.42 + 0.58 * g.werte["luft"]) * math.exp(-max(best - 5, 0) / 9)
                    if ziel.typ.porzellan:
                        w *= 0.85
                    if ziel.typ.form.rmax < 1.2:
                        w *= 0.35
                    self.waerme[ziel.nr] = self.waerme.get(ziel.nr, 0) + w
            elif k == "heizplatte":
                soll = g.werte["soll"]
                p = float(np.clip((soll - g.t_ist) * 45, 0, 950)) if soll > 25 else 0.0
                q = 0.0
                kind = next((c for c in g.kinder if c.inhalt is not None and c.hand is None), None)
                if kind is not None:
                    q = 2.6 * (g.t_ist - kind.inhalt.t)
                    self.waerme[kind.nr] = self.waerme.get(kind.nr, 0) + q
                g.t_ist += (p - q - 1.1 * (g.t_ist - RAUM)) / 620 * dt * tempo
                g.t_ist = float(np.clip(g.t_ist, 5, 380))
        for g in self.geraete:                            # Wasserbad: Wärmeaustausch ineinander stehender Gefäße
            if g.inhalt is not None and g.eltern is not None and g.eltern.inhalt is not None and g.eltern.typ.anschluesse[g.platz].art == "bad":
                q = 3.2 * (g.eltern.inhalt.t - g.inhalt.t)
                self.waerme[g.nr] = self.waerme.get(g.nr, 0) + q
                self.waerme[g.eltern.nr] = self.waerme.get(g.eltern.nr, 0) - q

    # ------------------------------------------------------------------ Gefäße
    def _gefaess(self, g, dt, tempo):
        i, b, form = g.inhalt, g.bild, g.typ.form
        w = self.waerme.get(g.nr, 0.0)
        ruehrer = g.eltern if g.eltern is not None and g.eltern.typ.key == "heizplatte" else None
        soll = ruehrer.werte["drehzahl"] / 1000 if ruehrer is not None and g.hand is None and i.volumen() > 3 else 0.0
        b.wirbel += (soll - b.wirbel) * min(1, dt * 2.0)
        b.winkel += b.wirbel * dt * 42
        i.ruehren = max(b.wirbel, 0.8 if g.hand is not None and getattr(g, "schuettelt", False) else 0.0)
        aufsatz = g.hals_kind()
        i.boeden = 2 if aufsatz is not None and aufsatz.typ.key == "aufsatz" else 1
        # Chemie und Wärme in Teilschritten
        zdt = dt * tempo
        n = max(1, math.ceil(zdt / 0.17))
        i.kopf, i.luftraum, i.offen = b.kopf, max(form.voll - i.volumen() - i.v_stuecke(), 2.0), aufsatz is None
        i.flaeche = math.pi * float(form.radius(form.hoehe(max(i.volumen(), 0.5)))) ** 2
        gase = sum(x > 0.01 for x in b.kopf.values()) > 1     # zwei Gase können miteinander reagieren
        rege = i.aktiv or w or i.brand or i.feuer > 0 or gase or abs(i.t - RAUM) > 0.3
        aktiv = i.n and (rege or self.bild_nr % 6 == g.nr % 6)
        vorher = sum(b.kopf.values())
        farbe_vor = i.farbe() if i.n else None
        if aktiv or not i.n:
            faktor = 1 if rege else 6
            for _ in range(n):
                h = zdt / n * faktor
                if i.n or gase:
                    i.schritt(h, 60.0 if getattr(g, "schuettelt", False) else 1.0)
                i.heizen(w, h, g.typ.kuehlung)
        gas = dict(i.gas)
        i.gas.clear()
        dampf = dict(i.dampf)
        i.dampf.clear()
        for m in i.meldungen:
            self.notiz(m[1], m[2], g, "reaktion", m[0])
        i.meldungen.clear()
        if i.brennt > 0:
            self.blitz = max(self.blitz, i.brennt)
            p = (g.M @ np.array([0, form.y0 + 0.8, 0, 1.0]))[:3]
            for _ in range(2):
                self.partikel.neu("funke", p, self.z.normal(0, 14, 3) + [0, 45, 0], 0.09, 0.7, (1, 0.97, 0.9))
            self.partikel.neu("rauch", p + [0, 1, 0], self.z.normal(0, 2, 3) + [0, 12, 0], 0.6, 3.0, (0.9, 0.9, 0.9), 0.35)
        dunst = dict(i.dunst)
        i.dunst.clear()
        self._gasweg(g, gas, dt, tempo, dunst, sum(b.kopf.values()) - vorher)
        self._gasflamme(g, gas, dt, tempo)
        self._gasabgabe(g, gas, dunst, dt, tempo)
        self._schwaden(g, sum(gas.values()) + sum(dunst.values()), dt)
        self._dampfweg(g, dampf, dt, tempo)
        self._ausfluss(g, dt, tempo)
        self._bewegung(g, dt)
        self._stuecke(g, dt, tempo)
        self._wachsen(g, dt, tempo)
        # Strömungsbild
        v = i.volumen()
        if v > 0.4 and form.rmax > 0.5:
            farbe = i.farbe()
            if b.stroem.hoch == 0.0:
                b.stroem.pegel(form.hoehe(min(v + i.v_stuecke(), form.voll)))
                b.stroem.fuellen(farbe, i.schwebe)
            gleich = None
            basis = b.farbe_alt if b.farbe_alt is not None else farbe_vor
            if basis is not None:
                gleich = np.array(farbe) - np.array(basis)
            b.farbe_alt = farbe
            heiz = min(1.0, w / 350) if w > 0 else 0.0
            schwer = [(x, FEST[k].sinkt) for k, x in i.n.items() if k in FEST and FEST[k].form != "stueck"]
            sinkt = sum(x * s for x, s in schwer) / sum(x for x, _ in schwer) if schwer else 20.0
            # Bei vielen bewegten Gefäßen rechnet jedes nur in jedem zweiten Bild
            b.warten += dt
            b.gleich = gleich if b.gleich is None else b.gleich if gleich is None else b.gleich + gleich
            self.bewegt += not b.stroem.ruhig
            if self.bewegt <= 2 or (self.bild_nr + g.nr) % 2 == 0:
                b.stroem.schritt(b.warten, form.hoehe(min(v + i.v_stuecke(), form.voll)), farbe, i.schwebe, b.wirbel, heiz, sinkt / tempo, 0.02 * (tempo - 1), b.gleich)
                b.warten, b.gleich = 0.0, None
        else:
            b.farbe_alt = None
        if (self.bild_nr + g.nr) % 6 == 0:
            self._sperren(g)
        self._pruefen(g, dt, tempo)
        if i.ereignisse:
            liste = {}
            for art, st, d in i.ereignisse:               # gleichartige Ereignisse der Teilschritte zusammenfassen
                a = liste.get(art)
                liste[art] = (st + a[0] if a and art == "kohle" else max(st, a[0] if a else 0), d)
            i.ereignisse.clear()
            for art, (st, d) in liste.items():
                if g in self.geraete:
                    self._ereignis(g, art, st, d, dt)

    def _bewegung(self, g, dt):
        """Schwappen durch Bewegung, Blasen steigen, Schaum zerfällt, Beschlag."""
        i, b, form = g.inhalt, g.bild, g.typ.form
        p = g.M[:3, 3].copy()
        if b.alt_pos is not None:
            v = (p - b.alt_pos[0]) / dt
            a = np.clip((v - b.alt_pos[1]) / dt, -900, 900)
            R = g.M[:3, :3].T
            al = R @ np.array([a[0], 0, a[2]])
            stoss = np.array([al[0], al[2]]) / G * 0.55
            if np.abs(stoss).max() > 0.01 and i.volumen() > 1:
                b.stroem.anstossen(-al[0] * 0.05, -al[2] * 0.05, dt)
            b.schwapp_v += (stoss * 90 - b.schwapp * 130 - b.schwapp_v * 3.2) * dt
            b.schwapp += b.schwapp_v * dt
            np.clip(b.schwapp, -0.32, 0.32, out=b.schwapp)
            b.alt_pos = (p, v)
        else:
            b.alt_pos = (p, np.zeros(3))
        b.welle *= math.exp(-dt * 1.4)
        v = i.volumen()
        if v < 0.3:
            b.blasen = b.blasen[:0]
        elif len(b.blasen):
            q = b.blasen
            H = form.hoehe(v + i.v_stuecke())
            q[:, 1] += q[:, 4] * dt * (1 + 0.5 * np.minimum(q[:, 3] / 0.15, 2))
            q[:, 0] += self.z.normal(0, 3.0, len(q)) * dt
            q[:, 2] += self.z.normal(0, 3.0, len(q)) * dt
            q[:, 3] *= 1 + 0.12 * dt
            if b.wirbel > 0.02:
                w = b.wirbel * 9 * dt
                q[:, 0], q[:, 2] = q[:, 0] * math.cos(w) - q[:, 2] * math.sin(w), q[:, 0] * math.sin(w) + q[:, 2] * math.cos(w)
            r = np.hypot(q[:, 0], q[:, 2])
            rm = np.maximum(form.radius(q[:, 1]) - q[:, 3], 0.02)
            f = np.where(r > rm, rm / np.maximum(r, 1e-6), 1)
            q[:, 0] *= f
            q[:, 2] *= f
            if self.bild_nr % 2 == 0:
                b.stroem.blasen(q[:, :3], 26.0, dt * 2)
            oben = q[:, 1] > H - q[:, 3] * 0.6
            if oben.any():
                b.welle = min(1.0, b.welle + 0.004 * oben.sum())
                self._oberflaeche(g, q[oben], H)
            b.blasen = q[~oben]
        if len(b.film):
            b.film[:, 3] += dt
            b.film[:, :2] += self.z.normal(0, 1.6, (len(b.film), 2)) * dt + (b.film[:, :2] - b.film[:, :2].mean(0)) * min(0.8 * dt, 0.1)
            r = np.hypot(b.film[:, 0], b.film[:, 1])
            rm = max(0.05, float(form.radius(form.hoehe(v + i.v_stuecke()))) - 0.12)
            b.film[:, :2] *= np.minimum(1.0, rm / np.maximum(r, 1e-6))[:, None]
            b.film = b.film[b.film[:, 3] < b.film[:, 4]] if v > 0.3 else b.film[:0]
        halt = min(1.0, i.c("Tensid") / 0.004)
        b.schaum *= math.exp(-dt / (0.9 + 70 * halt)) if b.kohle < 0.5 else 1.0
        if b.schaum < 0.02:
            b.schaum = 0.0
        nass = 1.0 if i.siedet > 0.05 and b.kohle < 0.5 else 0.0
        b.kondens += (min(1.0, nass + max(0, (i.t - 65) / 60) * (1 if v > 1 and b.kohle < 0.5 else 0)) - b.kondens) * dt * 0.12

    def _oberflaeche(self, g, q, H):
        """Aufgestiegene Blasen sitzen kurz an der Oberfläche und platzen, dabei springen feine Tröpfchen hoch."""
        b, form = g.bild, g.typ.form
        if b.kohle > 0.5:
            return
        n = min(len(q), 260 - len(b.film))
        if n > 0:
            b.film = np.vstack([b.film, np.c_[q[:n, 0] + self.z.normal(0, 0.35, n), q[:n, 2] + self.z.normal(0, 0.35, n), q[:n, 3] * 1.15, np.zeros(n), self.z.uniform(0.15, 1.1, n)].astype(np.float32)])
        if len(q) > 2 and self.z.uniform() < 0.05 * len(q) and form.y1 - H > 0.6:
            p = q[self.z.integers(len(q))]
            f = np.exp(-np.array(g.inhalt.gussfarbe()) * 0.4)
            hoch = min(75.0, 22 * math.sqrt(form.y1 - H))
            self.partikel.neu("tropfen", (g.M @ np.array([p[0], H + 0.05, p[2], 1.0]))[:3], self.z.normal(0, 5, 3) * [1, 0, 1] + [0, self.z.uniform(0.4, 1) * hoch, 0], self.z.uniform(0.03, 0.06), 1.0, f, 0.8,
                              g.M[1, 3] + H)

    def blubbern(self, g, ml, quelle, radius=0.10):
        """Neue Blasen im Gefäß. quelle: 'stuecke', 'ueberall', 'boden' oder ein Punkt (x, y, z)."""
        b, form = g.bild, g.typ.form
        v = g.inhalt.volumen()
        if v < 0.5 or ml <= 0:
            return
        b.blasen_rest += ml
        je = 4.19 * radius ** 3 * 2.2
        n = min(int(b.blasen_rest / je), 16)
        if n <= 0:
            return
        b.blasen_rest = min(b.blasen_rest - n * je, 6 * je)
        if len(b.blasen) > 420:
            return
        H = form.hoehe(v + g.inhalt.v_stuecke())
        if isinstance(quelle, str):
            if quelle == "stuecke":
                s = [q for q in b.stuecke if q.pos[1] < H + 0.3]
                if not s:
                    quelle = "boden"
                else:
                    o = [s[j] for j in self.z.integers(0, len(s), n)]
                    P = np.array([q.pos + self.z.normal(0, 0.5, 3) * q.groesse + (np.array([0, self.z.uniform(0, 3.5), 0]) if FEST[q.stoff].stueck in ("nagel", "draht") else 0)
                                  for q in o])
            if quelle in ("boden", "ueberall"):
                y = form.y0 + 0.15 + (self.z.uniform(0, H - form.y0, n) * 0.9 if quelle == "ueberall" else 0)
                r = form.radius(y) * np.sqrt(self.z.uniform(0, 0.85, n))
                w = self.z.uniform(0, 2 * math.pi, n)
                P = np.c_[r * np.cos(w), np.broadcast_to(y, (n,)), r * np.sin(w)]
        else:
            P = np.asarray(quelle, float) + self.z.normal(0, 0.12, (n, 3))
        rad = radius * np.exp(self.z.normal(0, 0.35, n))
        b.blasen = np.vstack([b.blasen, np.c_[P, rad, 11 + 60 * rad].astype(np.float32)])

    def _gasweg(self, g, gas, dt, tempo, dunst=None, verbraucht=0.0):
        i, b, form = g.inhalt, g.bild, g.typ.form
        ml = sum(gas.values())
        b.gasrate += (ml / max(dt, 1e-6) - b.gasrate) * min(1, dt * 3)
        v = i.volumen()
        if ml > 1e-6:
            haupt = max(gas, key=gas.get)
            fest = b.stuecke if haupt in ("H2", "CO2", "NO", "NO2", "C2H2") else []
            sicht = min(ml, 2.5) if tempo <= 2 else min(ml / tempo * 2, 2.5)
            self.blubbern(g, sicht, "stuecke" if fest else "boden" if i["MnO2"] > 0 else "ueberall", 0.07 if haupt == "H2" else 0.10)
            halt = min(1.0, i.c("Tensid") / 0.004)
            b.schaum += ml * (0.03 + 0.92 * halt)
            m = np.array(i.farbe()) * 0.25
            b.schaum_farbe = tuple(np.exp(-m)) if b.kohle < 0.5 else (0.035, 0.034, 0.036)
        # Schaum läuft über
        ueber = v + i.v_stuecke() + b.schaum - form.voll
        if ueber > 0 and b.kohle > 0.5:                   # die Kohlesäule wächst über den Rand hinaus
            weg = min(ueber, b.schaum)
            b.schaum -= weg
            b.saeule = min(16.0, b.saeule + weg / (math.pi * max(form.rand, 0.6) ** 2 * 0.8))
        elif ueber > 0 and b.schaum > 0 and g.hand is None:
            weg = min(ueber, b.schaum, 900 * dt)
            b.schaum -= ueber if ueber < b.schaum else b.schaum
            mund = g.mund()
            zahl = min(9, 1 + int(weg / 2.2))
            r = max(form.rand, 0.5)
            for _ in range(zahl):
                w = self.z.uniform(0, 2 * math.pi)
                q = math.sqrt(self.z.uniform()) * r * 0.8
                hoch = min(88.0, 10 + weg / dt * 0.15 / r)
                self.partikel.neu("schaum", mund + [q * math.cos(w), 0.1, q * math.sin(w)],
                                  (math.cos(w) * self.z.uniform(1, 9), hoch * self.z.uniform(0.7, 1.15), math.sin(w) * self.z.uniform(1, 9)),
                                  self.z.uniform(0.75, 1.25) * min(1.5, 0.85 + r * 0.2), self.z.uniform(16, 28), b.schaum_farbe, 1.0, mund[0], mund[2])
        if v > form.voll * 1.0001 and g.hand is None:     # Gefäß läuft über
            p = i.entnehmen(v - form.voll * 0.995)
            self.verschuetten(g.mund()[0] + form.rand, g.mund()[2], p)
        # Gasraum über der Flüssigkeit
        luftraum = max(form.voll - v, 2.0)
        for k, x in (dunst or {}).items():                # von der Oberfläche, ohne Blasen
            b.kopf[k] = min(1.0, b.kopf.get(k, 0.0) + x / luftraum)
        for k in GIFTIG:
            self._giftnotiz(g, k, gas.get(k, 0.0) + (dunst or {}).get(k, 0.0))
        dicht = self.dicht(g)
        for k, x in gas.items():
            if not dicht:                                 # im offenen Gefäß verdrängt das neue Gas, was vorher da war
                for a in b.kopf:
                    b.kopf[a] *= max(0.0, 1 - x / luftraum)
            b.kopf[k] = min(1.0, b.kopf.get(k, 0.0) + min(1.0, x / luftraum))
        if dicht:
            self._druck(g, gas | (dunst or {}), ml + sum((dunst or {}).values()), luftraum, verbraucht, dt * tempo)
            return
        b.luft_alt = None
        g.werte["druck"] = 0.0
        if g.kind(*leitung.STOPFEN_TYPEN) is not None:
            return
        offen = 90 if ml < 1e-6 else 400              # Gas entweicht langsam aus dem offenen Gefäß
        brennt = i.feuer > 0 or i.brand or b.mundflamme is not None
        for k in list(b.kopf):
            rho = GASE[k][2]
            tau = offen * (0.25 if rho < 0.5 else 0.6 if rho < 1.1 else 2.0 if k == "CO2" else 1.0) * max(1.0, 2.0 / max(form.rand, 0.4))
            if k in DAMPF:                            # stellt sich nach dem Dampfdruck ein
                tau = 20.0
            if brennt:                                # Auftrieb der Flamme zieht frische Luft nach
                tau = min(tau, 2.0)
            b.kopf[k] *= math.exp(-dt * tempo / tau)
            if b.kopf[k] < 0.002 and gas.get(k, 0.0) + (dunst or {}).get(k, 0.0) <= 0:
                del b.kopf[k]

    def _giftnotiz(self, g, k, ml):
        i = g.inhalt
        if ml > 0 and "gift:" + k not in i.gemeldet:
            q = i.uhr["gift:" + k] = i.uhr.get("gift:" + k, 0.0) + ml
            if q > 4.0:
                i.gemeldet.add("gift:" + k)
                self.notiz(f"Giftiges Gas: {GASE[k][0]}", f"{GASE[k][1]} ist {GIFTIG[k]}. In echt nur im Abzug und nie zu Hause.", g, "warnung")

    def _druck(self, g, gas, ml, luftraum, verbraucht, zdt):
        """Überdruck in einem geschlossenen Gefäß (in Atmosphären): neues Gas, Wärme, Wasserdampf, gelöste Gase, geänderter Gasraum."""
        i, b = g.inhalt, g.bild
        p = 1.0 + g.werte.get("druck", 0.0)
        warm = RAUM + (i.t - RAUM) * 0.7                  # der Gasraum bleibt kühler als die Flüssigkeit
        dampf = math.exp(13.7 - 5120.0 / (273.15 + min(warm + 10.0, 110.0))) * (1.0 if i.v_wasser() > 0.5 else 0.0) if i.t > 30 else 0.0
        if b.luft_alt is not None:
            v0, t0, d0 = b.luft_alt
            if g.kind("tropf") is None:                   # durch den Tropftrichter gleicht sich der Raum aus
                p *= v0 / luftraum
            p = p * (273.15 + warm) / (273.15 + t0) + dampf - d0 + min(verbraucht, 0.0)
        b.luft_alt = (luftraum, warm, dampf)
        p += ml / luftraum
        if i.v_wasser() > 0.5 and i.t < 45:               # lösliche Gase verschwinden im Wasser, dabei entsteht Unterdruck
            for k in list(b.kopf):
                if (k in reaktionen.GAS_LOESEN or k == "CO2") and gas.get(k, 0.0) <= 0:
                    x = b.kopf[k] * luftraum * (1 - math.exp(-zdt * (0.25 if k in ("NH3g", "HCl") else 0.03)))
                    weg = (x - i.gas_einleiten(k, x)) / luftraum
                    b.kopf[k] -= weg
                    p -= weg
        s = self.schlaeuche_von(g)
        if i.siedet > 0.05:
            p = max(p, 1.0)                               # der Dampf füllt den Raum, den das verdampfte Wasser freigibt
            if not any(q.klemme > 0.02 for q in s):
                p += 0.12 * zdt
        g.werte["druck"] = max(-0.97, p - 1.0)
        if g.werte["druck"] > 0.6:
            s = g.kind("stopfen", *leitung.STOPFEN_TYPEN)
            if s is not None:
                g.werte["druck"] = 0.0
                b.luft_alt = None
                self.notiz("Der Stopfen fliegt heraus!", "Der Druck im geschlossenen Gefäß wurde zu groß. Nie ein verschlossenes Gefäß erhitzen oder Gas darin entwickeln.", g, "warnung")
                self.ablaeufe.append(Wegfliegen(s, self))
                b.kopf.clear()

    def gas_nehmen(self, z, ml):
        """Nimmt ml Gas aus dem Gasraum eines Gefäßes, aus dem Kolbenprober oder aus der Luft (z = None)."""
        if z is None:
            return {"Luft": ml}
        if z.inhalt is None:
            da = sum(z.gas.values())
            f = min(1.0, ml / da) if da > 1e-9 else 0.0
            aus = {k: x * f for k, x in z.gas.items()}
            z.gas = {k: x * (1 - f) for k, x in z.gas.items() if x * (1 - f) > 1e-6}
            z.werte.pop("voll", None)
            return {k: x for k, x in aus.items() if x > 0}
        kopf, raum = z.bild.kopf, max(z.typ.form.voll - z.inhalt.volumen(), 2.0)
        p = 1.0 + z.werte.get("druck", 0.0) if self.dicht(z) else 1.0
        aus = {}
        for k in list(kopf):
            a = min(1.0, kopf[k] / max(p, 0.05))
            aus[k] = a * ml
            kopf[k] = max(0.0, kopf[k] - aus[k] / raum)
        s = sum(aus.values())
        if s > ml:
            aus = {k: x * ml / s for k, x in aus.items()}
        aus["Luft"] = max(0.0, ml - sum(aus.values()))
        if self.dicht(z):
            z.werte["druck"] = z.werte.get("druck", 0.0) - ml / raum
        return aus

    def gas_frei_im_raum(self, g, ort, gas, quelle):
        """Gas strömt aus einem Rohrende in den Raum."""
        b = quelle if hasattr(quelle, "zeichenrest") else g
        if not hasattr(b, "zeichenrest"):
            b.zeichenrest = 0.0
        da = {k: x for k, x in gas.items() if k != "Luft" and x > 0}
        if da:
            dt = 1 / 30
            self.gas_zeigen(b, ort, 0.3, {k: x / dt / max(self.tempo, 1.0) for k, x in da.items()}, dt)
            self._farbwolke(ort, da, sum(gas.values()))

    def _farbwolke(self, ort, gas, ml):
        """Farbiges Gas quillt aus einer Rohrspitze."""
        ab = sum(np.array(GASE[k][3]) * x for k, x in gas.items()) / max(ml, 1e-9)
        if float(np.sum(ab)) > 0.03 and self.z.uniform() < 0.5:
            f = np.exp(-ab / float(np.sum(ab)) * 1.75) * 0.80 + 0.06
            self.partikel.neu("schwaden", np.array(ort), self.z.normal(0, 3, 3) + [0, 6, 0], 0.5, self.z.uniform(2.5, 4.5), f, min(0.4, 0.1 + 0.3 * float(np.sum(ab))), 0.0, 12.0)

    def _freie_rohre(self, dt, tempo):
        """Langes Rohr ohne Schlauch: Gasdruck im Kolben spritzt die Flüssigkeit heraus (Spritzflasche)."""
        for g in self.geraete:
            z = g.eltern
            if g.typ.key != "doppel" or z is None or z.inhalt is None or not self.dicht(z) or self.schlauch_an(g, "lang") is not None:
                continue
            o = (g.M @ np.array([-3.45, 5.6, 0, 1.0]))[:3]
            raum = max(z.typ.form.voll - z.inhalt.volumen(), 2.0)
            h = z.werte.get("druck", 0.0) * leitung.ATM
            if z.inhalt.volumen() < 3:                    # Spitze frei: Das Gas entweicht
                if h > 0:
                    self.gas_frei_im_raum(g, o, self.gas_nehmen(z, h / leitung.ATM * raum * 0.5), g)
                continue
            D = h + z.pegel_welt() - o[1]
            if D > 0.05:
                ml = min(3.0 * math.sqrt(D) * dt * tempo, 0.7 * D * raum / leitung.ATM, z.inhalt.volumen())
                p = z.inhalt.entnehmen(ml, "unten")
                self._auslauf(g, o, -g.M[:3, 0] * min(60.0, 8 * math.sqrt(D)), p, ml, dt, ml / max(dt * tempo, 1e-6))

    def _dampfziel(self, g):
        """Gerät, in das der Dampf eines siedenden Kolbens durch den Schlauch gelangt: (offen, Ziel)."""
        for s in self.schlaeuche_von(g):
            for e, f in ((s.a, s.b), (s.b, s.a)):
                if e.gefaess is g and e.art == "kurz":
                    return s.klemme > 0.02, f.gefaess
        return True, None

    def gas_zufuehren(self, z, gas, tempo=1.0, tief=0.9, ort=None, taucht=True):
        """Gas (dict in ml) strömt in ein Gefäß oder einen Kolbenprober. ort: Rohrspitze im Gefäß, taucht: steckt sie in der Flüssigkeit?"""
        ml = sum(gas.values())
        if z.typ.key == "kolbenprober":
            frei = 100.0 - sum(z.gas.values())
            f = min(1.0, max(0.0, frei) / ml) if ml > 0 else 0
            for k, x in gas.items():
                z.gas[k] = z.gas.get(k, 0.0) + x * f
            if frei <= 0.01 and not z.werte.get("voll"):
                z.werte["voll"] = 1
                self.notiz("Kolbenprober voll", "100 ml Gas sind aufgefangen, weiteres Gas entweicht.", z)
        elif z.inhalt is not None:
            form = z.typ.form
            v = z.inhalt.volumen()
            if v > 3 and taucht:
                r = min(0.45 * form.rmax, 1.2)
                self.blubbern(z, min(ml, 2.0) if tempo <= 2 else min(ml / tempo * 2, 2.0), (r, form.y0 + tief, 0) if ort is None else tuple(ort), 0.13)
            raum = max(form.voll - v, 2.0)
            rest = {k: z.inhalt.gas_einleiten(k, x) for k, x in gas.items()} if taucht else dict(gas)
            frisch = min(1.0, sum(rest.values()) / raum)
            if self.dicht(z):
                z.werte["druck"] = z.werte.get("druck", 0.0) + sum(rest.values()) / raum
                frisch = 0.0
            for k in z.bild.kopf:                         # das neue Gas verdrängt, was im Gefäß war
                z.bild.kopf[k] *= 1 - frisch
            for k, x in rest.items():
                if k != "Luft" and x > 0:
                    z.bild.kopf[k] = min(1.0, z.bild.kopf.get(k, 0.0) + x / raum)
                if k in GIFTIG:
                    self._giftnotiz(z, k, x)

    def _dampfweg(self, g, dampf, dt, tempo):
        i, b, form = g.inhalt, g.bild, g.typ.form
        mol = sum(dampf.values())
        auf = g.hals_kind()
        if i.siedet > 0.05 and i.volumen() > 0.5:
            self.blubbern(g, (0.35 + 2.2 * i.siedet) * dt * 30 * 0.12, "boden", 0.17)
            b.welle = min(1.0, b.welle + i.siedet * dt * 3)
        if auf is not None and auf.typ.key == "aufsatz":
            ziel = i.t_dampf if i.siedet > 0.08 else RAUM + (i.t - RAUM) * 0.12
            auf.t_ist += (ziel - auf.t_ist) * (1 - math.exp(-dt * tempo / (9 if ziel > auf.t_ist else 40)))
            kue = auf.kind("kuehler")
            if mol <= 0 or i.siedet <= 0.02:
                return
            if kue is not None and kue.werte["wasser"] > 0.05:
                p = Inhalt(24.0, 0.0)
                p.n = {k: x for k, x in dampf.items() if x > 0}
                kue.kondensat.append([2.5, p])
                kue.werte["nass"] = 1.0
                return
            e = (kue or auf)
            q = (e.M @ (np.array([0, -2.0, 0, 1.0]) if kue else np.array([*(TYPEN["aufsatz"].anschluesse[1].M[:3, 3]), 1.0])))[:3]
            self._dampfwolke(q, mol, dt)
            return
        if auf is not None and auf.typ.key == "kuehler" and auf.werte["wasser"] > 0.05:   # Rückfluss
            if mol > 0:
                p = {k: x for k, x in dampf.items()}
                for k, x in p.items():
                    i.add(k, x)
                auf.werte["nass"] = 1.0
                auf.tropfrest += mol * 18
                if auf.tropfrest > 0.12:
                    auf.tropfrest = 0
                    o = (auf.M @ np.array([0, -2.0, 0, 1.0]))[:3]
                    self.partikel.neu("tropfen", o, (0, 0, 0), 0.16, 2, (0.8, 0.9, 1), 0.6, g.pegel_welt())
            return
        ab = g.kind(*leitung.STOPFEN_TYPEN)
        if ab is not None:
            offen, z = self._dampfziel(g)
            if mol <= 0 or i.siedet <= 0.05:
                return
            if z is not None and z.inhalt is not None and offen:
                z.inhalt.zugeben({k: x for k, x in dampf.items()}, 60)
                z.inhalt.waerme(mol * 40700)
            elif z is None and not self.dicht(g) and g.hals_kind() is ab:
                self._dampfwolke((ab.M @ np.array([3.5, 5.0, 0, 1.0]))[:3], mol, dt)
            else:                                         # staut sich im Kolben und schlägt sich dort nieder
                for k, x in dampf.items():
                    i.add(k, x)
            return
        if mol > 0 and not g.verschlossen():
            b.dampf += mol
            if b.dampf > 2.2e-5:
                n = min(3, int(b.dampf / 2.2e-5))
                b.dampf = 0.0
                m, R = g.mund(), g.M[:3, :3]
                for _ in range(n):
                    w, q = self.z.uniform(0, 6.28), math.sqrt(self.z.uniform()) * form.rand * 0.75
                    self.partikel.neu("dampf", m + R @ np.array([q * math.cos(w), -0.3, q * math.sin(w)]), (self.z.normal(0, 1.5), 7 + 9 * i.siedet, self.z.normal(0, 1.5)),
                                      0.45 + 0.15 * form.rand, self.z.uniform(1.8, 3.2), (1, 1, 1), 0.10 + 0.22 * i.siedet)

    def _dampfwolke(self, ort, mol, dt):
        for _ in range(2):
            self.partikel.neu("dampf", ort, (self.z.normal(6, 2), self.z.normal(2, 2), self.z.normal(0, 2)), 0.5, 2.4, (1, 1, 1), 0.28)

    # ------------------------------------------------------------------ Ausfließen
    def _ausfluss(self, g, dt, tempo):
        i, form = g.inhalt, g.typ.form
        v = i.volumen()
        if v <= 1e-4:
            return
        if g.typ.hahn is not None and g.werte.get("hahn", 0) > 0:
            h = g.werte["hahn"]
            if g.typ.key == "trichter":
                q = 0.5 + 2.2 * math.sqrt(v / 20)
                if i.trueb()[2] > 0.05:
                    q *= 0.45
            else:
                druck = 0.5 + 0.5 * math.sqrt(v / form.voll)
                q = 7.0 * h ** 2.7 * druck
            q *= tempo
            ml = min(q * dt, v)
            p = i.entnehmen(ml, "unten", 0.0 if g.typ.key == "trichter" else 1.0)
            p.schwebe = 0.0 if g.typ.key == "trichter" else p.schwebe
            o = (g.M @ np.array([*g.typ.hahn, 1.0]))[:3]
            self._auslauf(g, o, np.zeros(3), p, ml, dt, q / tempo)
        oben = g.oben_lokal()
        if oben[1] < 0.995 and g.hand is not None or (oben[1] < 0.98):
            hoch, rand = form.pegel(min(v + i.v_stuecke(), form.voll), oben), form.rand_tief(oben)
            if hoch > rand + 0.004:
                d = -np.array([oben[0], 0, oben[2]])
                d /= max(np.linalg.norm(d), 1e-6)
                q = 11.0 * (hoch - rand) ** 1.15 * max(form.rand, 0.6) ** 1.3 * getattr(g, "drossel", 1.0)
                q = min(max(q, 0.6), 70.0)
                ml = min(q * dt, v)
                p = i.entnehmen(ml, "oben")
                if getattr(g, "zaehler", None) is not None:
                    g.zaehler += ml
                lokal = np.array([d[0] * (form.rand + 0.25), form.y1, d[2] * (form.rand + 0.25), 1.0])
                o = (g.M @ lokal)[:3]
                r = (g.M[:3, :3] @ d)
                v0 = np.array([r[0], 0, r[2]])
                v0 = v0 / max(np.linalg.norm(v0), 1e-6) * min(22.0, 4 + q * 0.35)
                self._auslauf(g, o, v0, p, ml, dt, q)

    def empfaenger(self, ort, quelle):
        """Gefäß, dessen Öffnung unter dem Punkt liegt."""
        best, hoch = None, -1.0
        for g in self.geraete:
            if g is quelle or g.inhalt is None:
                continue
            if g.M[1, 1] < 0.7:
                continue
            m = g.mund()
            if m[1] < ort[1] + 0.6 and math.hypot(m[0] - ort[0], m[2] - ort[2]) < g.typ.form.rand + 0.35 and m[1] > hoch:
                best, hoch = g, m[1]
        return best

    def _auslauf(self, g, ort, v0, portion, ml, dt, rate, ziel=None):
        """Portion verlässt die Öffnung: Strahl oder Tropfen, landet nach der Fallzeit im Ziel oder auf dem Tisch."""
        if not portion.n:
            return
        if ziel is None and g.eltern is not None and g.eltern.inhalt is not None and g.eltern.typ.anschluesse[g.platz].art == "ns" and g.typ.key != "doppel":
            ziel = g.eltern
        if ziel is None:
            # Landepunkt am Rand möglicher Ziele: Flugbahn grob auf halber Höhe prüfen
            for t in (0.0, 0.06, 0.12):
                ziel = self.empfaenger(ort + v0 * t - np.array([0, 0.5 * G * t * t * 0.4, 0]), g)
                if ziel is not None:
                    break
        y = ziel.pegel_welt() if ziel is not None and ziel.inhalt.volumen() > 0.3 else (ziel.M[1, 3] + ziel.typ.form.y0 if ziel is not None else 0.03)
        if ziel is not None and ziel.typ.key == "trichter" and ziel.inhalt.volumen() < 1:
            y = ziel.M[1, 3] + 1.5
        t = max(0.02, (-v0[1] * 0 + math.sqrt(2 * max(ort[1] - y, 0.02) / G)))
        land = ort + v0 * t
        lokal = (0.0, 0.0)
        if ziel is not None:
            q = np.linalg.inv(ziel.M) @ np.array([land[0], y, land[2], 1.0])
            r, rm = math.hypot(q[0], q[2]), ziel.typ.form.rmax * 0.8
            f = min(1.0, rm / r) if r > 0 else 1
            lokal = (float(q[0] * f), float(q[2] * f))
        ab, tr, tf = portion.gussfarbe(), 0.0, (1, 1, 1)
        if portion.v_fest_fein() > 0:
            tf, tr, _m = portion.trueb()
        if rate < 1.1:                                    # einzelne Tropfen
            g.tropfen = getattr(g, "tropfen", None) or Inhalt(portion.t, 0.0)
            tp = g.tropfen
            tp.t = portion.t
            for k, x in portion.n.items():
                tp.add(k, x)
            tp.schwebe = 1.0
            g.tropfrest += ml
            gross = 0.06 * max(1.0, ml / dt / 0.9)
            if g.tropfrest >= gross:
                r = 0.23 * min(1.4, (g.tropfrest / 0.06) ** 0.2)
                f = np.exp(-np.array(ab) * 0.6)
                self.partikel.neu("tropfen", ort, v0, r, 3, f, 0.75, y)
                self.fallend.append([t, tp, ziel, lokal, g, land])
                g.tropfrest = 0.0
                g.tropfen = None
            return
        nr = g.nr if isinstance(g, Geraet) else ("schlauch", g.nr)
        s = self.straehle.get(nr)
        if s is None or s.ende >= 0:
            s = self.straehle[nr] = Strahl(ort, v0, y, ab, 0.1)
        s.lebt, s.ort, s.v, s.ziel_y, s.rate = True, ort, v0, y, rate
        s.farbe = tuple(np.array(s.farbe) * 0.8 + np.array(ab) * 0.2)
        s.trueb, s.trueb_farbe = tr, tf
        s.radius += (0.10 + 0.075 * math.sqrt(rate) - s.radius) * 0.2
        self.fallend.append([t, portion, ziel, lokal, g, land])
        if ziel is not None and self.bild_nr % 3 == 0 and ziel.inhalt.volumen() > 1:   # Spritzer und mitgerissene Luft
            self.blubbern(ziel, 0.012 * rate, (lokal[0], ziel.typ.form.hoehe(ziel.inhalt.volumen()) - min(1.2, ziel.typ.form.hoehe(ziel.inhalt.volumen()) - ziel.typ.form.y0 - 0.1), lokal[1]), 0.09)

    def _fallendes(self, dt):
        rest = []
        for e in self.fallend:
            e[0] -= dt
            if e[0] > 0:
                rest.append(e)
                continue
            _t, p, ziel, lokal, quelle, land = e
            if ziel is not None and ziel in self.geraete:
                if isinstance(quelle, Geraet) and quelle.typ.key in ("buerette", "tropf"):
                    ziel.zulauf += p.volumen()
                self.einbringen(ziel, p, ort=lokal, tempo=-30.0 if p.volumen() > 0.2 else -20.0)
            elif ziel is None:
                self.verschuetten(land[0], land[2], p)
        self.fallend = rest

    def verschuetten(self, x, z, portion):
        """Flüssigkeit auf dem Tisch."""
        ml = portion.volumen()
        if ml < 1e-4:
            return
        f = np.array(portion.gussfarbe())
        for q in self.pfuetzen:
            if math.hypot(q[0] - x, q[1] - z) < 2.0 + 1.6 * math.sqrt(q[2]):
                q[3] = (np.array(q[3]) * q[2] + f * ml) / (q[2] + ml)
                q[2] += ml
                return
        if len(self.pfuetzen) < 12:
            self.pfuetzen.append([float(x), float(z), ml, f])
            if ml > 0.01 and not any(j["titel"] == "Etwas ist daneben gegangen" for j in self.journal[-6:]):
                self.notiz("Etwas ist daneben gegangen", "Mit „Aufwischen“ verschwindet die Pfütze.", None, "warnung")

    # ------------------------------------------------------------------ Feuer, Knall, giftige Schwaden
    def pruefe(self, g, gas=None):
        """Nach einer Zugabe von Hand: Falls nichts passiert, sagt das Journal warum."""
        i = g.inhalt
        if i is not None:
            g.pruefen = [3.0, set(i.gemeldet), len([k for k in i.n if k != "O2aq"]), gas]

    def _pruefen(self, g, dt, tempo):
        q, i = g.pruefen, g.inhalt
        if q is None or any(g in a.beteiligt for a in self.ablaeufe) or any(e[2] is g for e in self.fallend):
            return
        q[0] -= dt * min(max(tempo, 1.0), 4.0)
        if q[0] > 0:
            return
        g.pruefen = None
        neu = {k for k in i.gemeldet - q[1] if not k.startswith(("gift:", "sperre:", "anzeige:"))}
        stoffe = [k for k in i.n if k != "O2aq" and (k in FEST or i.n[k] > 1e-7)]
        if g.sperre or i.brand or i.feuer > 0:
            return
        if q[3] is not None:                              # ein Gas wurde eingeleitet
            if not neu:
                self.notiz(*reaktionen.beurteile_gas(i, q[3]), g, "hinweis")
            return
        if len(stoffe) < 2 or q[2] == 0:
            return
        if neu or any(not k.startswith("loesen:") for k in i.aktiv):
            return
        titel, text = reaktionen.beurteile(i)
        self.notiz(titel, text, g, "hinweis")

    def _sperren(self, g):
        """Erkennt gesperrte Mischungen, erklärt sie im Journal und hält Feuer und trockene Reaktionen an."""
        i = g.inhalt
        neu = reaktionen.sperre(i)
        if neu is None:
            g.sperre, i.halt, g.sperre_neu = None, False, None
            return
        if g.sperre is None or g.sperre[0] is not neu[0]:
            # Beim Eingießen gibt es kurze Übergangszustände: erst beim dritten gleichen Befund melden
            letzter, zahl = getattr(g, "sperre_neu", None) or (None, 0)
            g.sperre_neu = (neu[0].key, zahl + 1 if letzter == neu[0].key else 1)
            if g.sperre_neu[1] < 3:
                return
        g.sperre, i.halt = neu, neu[0].feuer
        if i.halt:
            i.gasflamme = None
        if "sperre:" + neu[0].key not in i.gemeldet:
            i.gemeldet.add("sperre:" + neu[0].key)
            self._sperrnotiz("Gesperrt: " + neu[0].titel, g)

    def _sperrnotiz(self, titel, g):
        z, stoffe = g.sperre
        self.notiz(titel, f"Beteiligt: {', '.join(stoffe)}. Warum gesperrt: {z.grund}", g, "sperre", "sperre:" + z.key, z.warnung)

    def _flamme_zuendet(self, brenner, ziel, dt):
        """Der Brenner entzündet brennbare Dämpfe über offenen Gefäßen, bei Benzin auch ein Stück entfernt."""
        o = brenner.M[:3, 3]
        for g in self.geraete:
            if g.inhalt is None or g.hals_kind() is not None or g.inhalt.feuer > 0:
                continue
            i, kopf = g.inhalt, g.bild.kopf
            nah = g is ziel
            if not nah and any(k in LEICHT and x > 1e-3 for k, x in i.n.items()):
                u = g.M[:3, 3]
                nah = math.hypot(u[0] - o[0], u[2] - o[2]) < 15
            if nah and any(kopf.get(k, 0) > BRENNGAS[k][0] * 1.15 for k in BRENNGAS):
                g.werte["zuendzeit"] = g.werte.get("zuendzeit", 0.0) + dt
                if g.werte["zuendzeit"] > 2.5:
                    g.werte["zuendzeit"] = 0.0
                    was = reaktionen.zuenden(i, 500.0)
                    if was:
                        self.notiz("Die Brennerflamme zündet", "Brennbare Dämpfe oder Gase haben die offene Flamme erreicht. In echt erhitzt man sie nur im geschlossenen Aufbau oder auf der Heizplatte.", g, "warnung")

    def _gasflamme(self, g, gas, dt, tempo):
        i, b = g.inhalt, g.bild
        k = i.gasflamme
        if k is None:
            b.mundflamme = None
            return
        rate = gas.get(k, 0.0) / max(dt * tempo, 1e-6)
        b.gasfluss = getattr(b, "gasfluss", rate) + (rate - getattr(b, "gasfluss", rate)) * min(1, dt * 4)
        if b.gasfluss < 0.25 or b.kopf.get(k, 0.0) < 0.3 or g.hals_kind() is not None:
            i.gasflamme = b.mundflamme = None
            return
        farbe = {"H2": (0.7, 0.8, 1.0, 0.25), "H2S": (0.25, 0.4, 1.0, 0.8), "CO": (0.25, 0.45, 1.0, 0.9)}.get(k, (1.0, 0.8, 0.4, 0.0))
        b.mundflamme = [min(12.0, 2.5 + 1.6 * math.sqrt(b.gasfluss)), 0.0 if k == "C2H2" else 0.8, farbe, 1.0]
        if k == "C2H2" and self.bild_nr % 3 == 0:
            self._russ(g.mund() + [0, b.mundflamme[0] * 0.9, 0], 0.8)

    def _russ(self, ort, st):
        self.partikel.neu("rauch", ort + self.z.normal(0, 0.4, 3), self.z.normal(0, 2, 3) + [0, 17, 0], 0.7, self.z.uniform(2.0, 3.4), (0.05, 0.05, 0.055), 0.40 * st)

    def austritt(self, g):
        """Wo Gas das Gefäß verlässt: (Ort, Radius) oder None, wenn alles dicht ist."""
        auf = g.hals_kind()
        if auf is None or auf.typ.key in ("trichter", "thermometer"):
            return g.mund(), g.typ.form.rand
        for k in g.kinder:                                # freies Glasrohr im Stopfen
            if k.typ.key in leitung.STOPFEN_TYPEN and self.schlauch_an(k, "kurz") is None and not self.dicht(g):
                return (k.M @ np.array([3.5, 5.0, 0, 1.0]))[:3], 0.3
        return None

    def _gasabgabe(self, g, gas, dunst, dt, tempo):
        """Entstehende Gase zählen, im Journal erklären und über der Öffnung sichtbar machen."""
        b, i = g.bild, g.inhalt
        zeit = max(dt * tempo, 1e-6)
        for k in {*b.abgabe, *gas, *dunst}:
            if k == "Luft" or k in DAMPF:
                continue
            ml = gas.get(k, 0.0) + dunst.get(k, 0.0)
            r = b.abgabe.get(k, 0.0)
            r += (ml / zeit - r) * min(1.0, dt * 2.0)
            b.gesamt[k] = b.gesamt.get(k, 0.0) + ml
            if ml <= 0 and r < 0.004:
                b.abgabe.pop(k, None)
            else:
                b.abgabe[k] = r
            if b.gesamt[k] > 1.5 and k in reaktionen.GASHINWEIS and "anzeige:" + k not in i.gemeldet:
                i.gemeldet.add("anzeige:" + k)
                self.notiz(f"{GASE[k][0]} entweicht", reaktionen.GASHINWEIS[k], g, "hinweis")
        rate = {k: r for k, r in b.abgabe.items() if r > 0.015}
        aus = self.austritt(g) if rate else None
        if aus is None or i.feuer > 0 or b.mundflamme is not None or i.brand:
            return
        self.gas_zeigen(b, aus[0], aus[1], rate, dt)

    def gas_zeigen(self, b, ort, r, rate, dt, richtung=(0.0, 0.0, 0.0)):
        """Schlieren farbloser Gase und die Formel als aufsteigendes Zeichen. rate: Gas -> ml/s."""
        ges = sum(rate.values())
        if len(self.gaszeichen) > 60 or ges <= 0 or not self.gase_zeigen:
            return
        k = max(rate, key=rate.get)
        rho = GASE[k][2]
        auftrieb = 17.0 if rho < 0.3 else 11.0 if rho < 1.0 else 4.5 if rho < 1.4 else -3.5
        b.zeichenrest += dt * min(1.6, 0.35 + 0.45 * math.sqrt(ges))
        if b.zeichenrest > 1:
            b.zeichenrest = 0.0
            w = self.z.uniform(0, 6.28)
            q = np.array(ort) + [math.cos(w) * r * 0.5, 0.6, math.sin(w) * r * 0.5]
            v = np.array([math.cos(w) * (1.0 if rho < 1.4 else 4.0), 5.5 if rho < 0.3 else 4.0 if rho < 1.4 else 1.0, math.sin(w) * (1.0 if rho < 1.4 else 2.0)]) + np.array(richtung) * 4
            self.gaszeichen.append([q, v, 0.0, 2.6, GASE[k][1], k in GIFTIG])
        if sum(GASE[k][3]) > 0:                           # farbige Gase zeigt _schwaden
            return
        n = self.z.poisson(dt * min(17.0, 3 + 8 * math.sqrt(ges)))
        for _ in range(int(n)):
            w, q = self.z.uniform(0, 6.28), math.sqrt(self.z.uniform()) * r * 0.8
            v = np.array([math.cos(w), 0, math.sin(w)]) * self.z.uniform(0.3, 1.2 if rho < 1.4 else 7.0) + [0, self.z.uniform(4, 9), 0] + np.array(richtung) * 9
            self.partikel.neu("schliere", np.array(ort) + [q * math.cos(w), 0.2, q * math.sin(w)], v, 0.45 + 0.12 * min(r, 3.0), self.z.uniform(1.6, 2.8), (0.80, 0.90, 1.0), 0.34, 0.0, auftrieb)

    def _schwaden(self, g, ml, dt):
        """Farbige Gase quellen sichtbar aus der Öffnung."""
        b, form = g.bild, g.typ.form
        if not b.kopf or g.hals_kind() is not None:
            return
        ab, rho = np.zeros(3), 0.0
        for k, x in b.kopf.items():
            f = GASE[k][3]
            if f[0] + f[1] + f[2] > 0:
                ab += np.array(f) * x
                rho += GASE[k][2] * x
        kraft = float(ab.sum())
        if kraft < 0.02:
            return
        b.schwaden += dt * (1.2 + min(ml / max(dt, 1e-6) * 0.9, 30)) * min(1.0, kraft * 2.2)
        n = min(int(b.schwaden), 4)
        b.schwaden -= n
        if n <= 0:
            return
        f = np.exp(-ab / max(kraft, 1e-6) * 1.75) * 0.80 + 0.06
        mund, R = g.mund(), g.M[:3, :3]
        warm = max(0.0, min(1.0, (g.inhalt.t - 40) / 60))
        for _ in range(n):
            w, q = self.z.uniform(0, 6.28), math.sqrt(self.z.uniform()) * form.rand * 0.8
            aus = R @ np.array([math.cos(w), 0, math.sin(w)])
            v = aus * self.z.uniform(1.5, 5) + [0, self.z.uniform(6, 12) + 9 * warm, 0]
            self.partikel.neu("schwaden", mund + R @ np.array([q * math.cos(w), 0.1, q * math.sin(w)]), v, 0.5 + 0.2 * form.rand, self.z.uniform(3.5, 6.5), f, min(0.42, 0.10 + 0.35 * kraft),
                              0.0, max(0.0, (rho / max(sum(b.kopf.values()), 1e-6) - 1.2) * 9.0) * (1 - 0.7 * warm))

    def _nachbarn(self, dt, tempo):
        """Ammoniak und Chlorwasserstoff aus benachbarten Gefäßen treffen sich in der Luft."""
        hcl = [g for g in self.geraete if g.bild is not None and g.bild.kopf.get("HCl", 0) > 0.004 and g.hals_kind() is None]
        nh3 = [g for g in self.geraete if g.bild is not None and g.bild.kopf.get("NH3g", 0) > 0.004 and g.hals_kind() is None]
        for a in hcl:
            for c in nh3:
                p, q = a.mund(), c.mund()
                if a is c or np.linalg.norm(p - q) > 17:
                    continue
                if self.z.uniform() < dt * 14:
                    self.partikel.neu("rauch", p + (q - p) * self.z.uniform(0.3, 0.7) + self.z.normal(0, 0.8, 3) + [0, 0.6, 0], self.z.normal(0, 1.5, 3) + [0, 2, 0], 0.7, 3.2, (0.97, 0.97, 0.98), 0.30)
                if "salmiaknebel" not in a.inhalt.gemeldet:
                    a.inhalt.gemeldet.add("salmiaknebel")
                    self.notiz("NH₃ + HCl → NH₄Cl", "Über den Gefäßen treffen sich Ammoniak und Chlorwasserstoff und bilden weißen Rauch aus feinsten Ammoniumchlorid-Kristallen.", a, "reaktion")

    def _funken(self, ort, n, farbe, v=40.0, hoch=55.0, r=0.10, leben=0.7):
        for _ in range(n):
            self.partikel.neu("funke", ort, self.z.normal(0, v, 3) + [0, hoch, 0], r * self.z.uniform(0.7, 1.4), leben * self.z.uniform(0.6, 1.3), farbe)

    def _spritzen(self, g, ml, tempo=70.0):
        """Tropfen fliegen aus dem Gefäß und landen als Pfützen auf dem Tisch."""
        i = g.inhalt
        ml = min(ml, 0.4 * i.volumen())
        if ml < 0.2:
            return
        mund = g.mund()
        n = int(np.clip(ml * 3, 6, 26))
        f = np.exp(-np.array(i.gussfarbe()) * 0.5)
        orte = []
        for _ in range(n):
            w = self.z.uniform(0, 6.28)
            v = np.array([math.cos(w) * self.z.uniform(10, tempo * 0.6), self.z.uniform(0.7, 1.4) * tempo, math.sin(w) * self.z.uniform(10, tempo * 0.6)])
            self.partikel.neu("tropfen", mund, v, self.z.uniform(0.12, 0.26), 3, f, 0.8, 0.05)
            orte.append((mund[0] + v[0] * 0.25, mund[2] + v[2] * 0.25, v))
        for k in range(3):
            p = i.entnehmen(ml / 3)
            x, z, v = orte[k]
            fall = (v[1] + math.sqrt(v[1] ** 2 + 2 * G * mund[1])) / G
            self.fallend.append([fall, p, None, (0, 0), g, np.array([mund[0] + v[0] * fall, 0, mund[2] + v[2] * fall])])

    def _warnen(self, d, g):
        """Warnung ins Journal, nicht mehrfach hintereinander."""
        if not any(j["titel"] == d["titel"] and self.laborzeit - j["zeit"] < 20 for j in self.journal[-6:]):
            self.notiz(d["titel"], d["text"], g, "warnung")

    def _ereignis(self, g, art, st, d, dt):
        """Heftige Vorgänge aus der Chemie sichtbar machen."""
        i, b, form = g.inhalt, g.bild, g.typ.form
        mund = g.mund()
        tief = (g.M @ np.array([0, form.y0 + 0.6, 0, 1.0]))[:3]
        eng = form.rand < 0.62 * form.rmax and form.voll > 60
        farbe = d.get("farbe", (1.0, 0.8, 0.5))
        if art == "kohle":
            b.kohle += st
            b.schaum += st
            b.schaum_farbe = (0.035, 0.034, 0.036)
        elif art == "funken":
            if self.bild_nr % 2 == 0:
                self._funken(tief, 1, farbe, 10, 45, 0.05, 0.6)
        elif art == "blitz":
            self.blitz = max(self.blitz, 0.55 * st)
            self._funken(tief, 3, farbe, 22, 75, 0.09)
            self.partikel.neu("rauch", mund, self.z.normal(0, 3, 3) + [0, 20, 0], 0.9, 3.2, (0.9, 0.9, 0.9), 0.35)
        elif art == "thermit":
            self.blitz = max(self.blitz, 0.75)
            self._funken(tief, 6, farbe, 30, 105, 0.10, 0.9)
            if self.bild_nr % 2 == 0:
                self.partikel.neu("rauch", mund, self.z.normal(0, 4, 3) + [0, 26, 0], 1.1, 3.4, (0.92, 0.92, 0.92), 0.40)
            if not g.typ.porzellan:
                b.schmelze = getattr(b, "schmelze", 0.0) + dt
                if b.schmelze > 0.8:
                    self.zerspringen(g, 0.5, "Das Glas hält das nicht aus", "Über 2000 °C heißes Metall schmilzt durch Glas. In echt läuft diese Reaktion nur in feuerfesten Tiegeln über Sand und mit großem Abstand.")
        elif art == "vulkan":
            self._funken(tief + [0, 0.4, 0], 2, farbe, 12, 60, 0.07, 0.9)
            for _ in range(3):
                w = self.z.uniform(0, 6.28)
                v = self.z.uniform(2, 17)
                self.partikel.neu("korn", tief + [0, 0.6, 0], (math.cos(w) * v, self.z.uniform(50, 95), math.sin(w) * v), self.z.uniform(0.06, 0.14), 2.5, (0.20, 0.36, 0.17), 1.0, 0.05)
        elif art == "russ":
            hoch = i.lohe[0] if i.lohe else 5.0
            if self.z.uniform() < dt * 16:
                self._russ(np.array([mund[0], g.pegel_welt() + hoch * 0.85, mund[2]]), st)
        elif art == "nebel":
            if self.z.uniform() < dt * (6 + 20 * st):
                self.partikel.neu("rauch", mund - [0, 0.5, 0], self.z.normal(0, 2, 3) + [0, 6, 0], 0.6, 3.0, farbe, 0.35)
        elif art == "spritzen":
            self._warnen(d, g)
            self._spritzen(g, 3 + 10 * st, 60)
            b.welle = 1.0
            for _ in range(8):
                self.partikel.neu("dampf", mund, self.z.normal(0, 8, 3) + [0, 30, 0], 0.7, 1.8, (1, 1, 1), 0.3)
        elif art == "fettbrand":
            self._warnen(d, g)
            self.knall = 1.0
            self.feuerbaelle.append([mund + [0, 1.0, 0], 0.0, 2.2 + 1.6 * st, (1.0, 0.6, 0.25, 0.0)])
            self._funken(mund, 40, (1.0, 0.55, 0.15), 55, 130, 0.16, 0.9)
            for _ in range(14):
                self._russ(mund + [0, self.z.uniform(8, 26), 0], 0.9)
            self._spritzen(g, 8, 80)
            i.feuer = max(i.feuer, 0.6) if i["Oel"] > 1e-3 else 0.0
        elif art == "verpuffung":
            self._warnen(d, g)
            self.knall = max(self.knall, 0.5 + 0.5 * st)
            self.feuerbaelle.append([(g.M @ np.array([0, form.hoehe(max(i.volumen(), 0.5)), 0, 1.0]))[:3], 0.0, 0.5 + 1.1 * st, (*farbe, 0.9)])
            self._funken(mund, int(14 + 40 * st), farbe, 45, 70, 0.13)
            self._spritzen(g, 4 + 22 * st, 60 + 50 * st)
            for _ in range(8):
                self.partikel.neu("rauch", mund, self.z.normal(0, 9, 3) + [0, 26, 0], 0.9, 2.6, (0.95, 0.95, 0.95), 0.35)
            if st > 0.62 and not g.typ.porzellan:
                self.zerspringen(g, st)
        elif art == "gasknall":
            self._gasknall(g, st, d, eng)

    def _gasknall(self, g, st, d, eng):
        i, b = g.inhalt, g.bild
        mund, gas = g.mund(), d["gas"]
        name = GASE[gas][0]
        blau = gas in ("H2", "CO", "H2S", "EtOHg", "MeOHg", "CH4")
        farbe = (0.6, 0.75, 1.0) if blau else (1.0, 0.75, 0.35)
        self.knall = max(self.knall, 0.45 + 0.55 * st)
        self._funken(mund, int(16 + 24 * st), farbe, 30 + 30 * st, 50, 0.12, 0.4)
        self.feuerbaelle.append([mund, 0.0, 0.35 + 1.0 * st, (*farbe, 0.8 if blau else 0.0)])
        b.kondens = max(b.kondens, 0.7)
        if gas in ("C2H2", "Bzng", "Hexang", "Cyclohexang", "Octang", "Toluolg", "Benzolg"):
            for _ in range(6):
                self._russ(mund + [0, self.z.uniform(2, 8), 0], 0.8)
        if d["rein"]:
            text = f"Das fast reine Gas brennt mit einem leisen „Plopp“ ruhig an der Öffnung ab: {name}."
        else:
            text = f"Mit einem Knall zündet das Gemisch aus {name} und Luft."
        self.notiz("Knallgasprobe positiv" if gas == "H2" else f"{name} entzündet sich", text + " " + d["titel"], g, "reaktion")
        if eng and st > 0.55 and not d["rein"] and not g.typ.porzellan:
            self.zerspringen(g, st, "Das Gefäß zerspringt", "Im engen Kolben findet der Druck keinen Ausweg. Vor jeder Zündung prüft man das Gas in einem kleinen Reagenzglas.")

    def zerspringen(self, g, st=0.7, titel="Das Glas zerspringt", text="Die Wucht zerreißt das Gefäß, der Inhalt läuft aus. „Rückgängig“ stellt den Aufbau wieder her."):
        """Gefäß zerfällt in Scherben, der Inhalt läuft auf den Tisch."""
        form = g.typ.form
        M = g.M.copy()
        i = g.inhalt
        n = int(np.clip(14 + form.voll * 0.05, 16, 44))
        for _ in range(n):
            y = self.z.uniform(form.y0, form.y1)
            w = self.z.uniform(0, 6.28)
            r = float(form.radius(y)) + 0.1
            aus = np.array([math.cos(w), 0, math.sin(w)])
            p = (M @ np.array([r * aus[0], y, r * aus[2], 1.0]))[:3]
            v = M[:3, :3] @ aus * self.z.uniform(25, 60 + 90 * st) + [0, self.z.uniform(20, 60 + 110 * st), 0]
            a = self.z.normal(size=3)
            self.scherben.append([p, v, drehe(a, self.z.uniform(0, 6))[:3, :3], a / np.linalg.norm(a) * self.z.uniform(4, 18), self.z.uniform(0.35, 0.95) * min(1.5, 0.5 + form.rmax * 0.22), int(self.z.integers(0, 5)), False])
        del self.scherben[:-160]
        v = i.volumen()
        if v > 0.2:
            for k in range(3):
                w = self.z.uniform(0, 6.28)
                p = i.entnehmen(v / 3 if k < 2 else i.volumen())
                q = self.z.uniform(1.0, 5.0)
                self.fallend.append([0.12 + 0.05 * k, p, None, (0, 0), None, np.array([M[0, 3] + q * math.cos(w), 0, M[2, 3] + q * math.sin(w)])])
        for stk in g.bild.stuecke[:8]:                    # Stücke liegen als Brocken herum
            self.partikel.neu("korn", (M @ np.array([*stk.pos, 1.0]))[:3], self.z.normal(0, 25, 3) + [0, 30, 0], 0.25, 3, FEST[stk.stoff].farbe, 1.0, 0.1)
        for _ in range(10):
            self.partikel.neu("rauch", (M @ np.array([0, form.y1 * 0.6, 0, 1.0]))[:3], self.z.normal(0, 14, 3) + [0, 16, 0], 0.9, 2.6, (0.9, 0.9, 0.9), 0.3)
        self.knall = max(self.knall, 0.6)
        self.notiz(titel, text, g, "warnung")
        self.scherben_stand += 1
        self.entferne(g)

    def _scherben_fallen(self, dt):
        rege = False
        for s in self.scherben:
            if s[6]:
                continue
            rege = True
            s[1][1] -= G * dt
            s[0] = s[0] + s[1] * dt
            a = s[3] * dt
            w = float(np.linalg.norm(a))
            if w > 1e-6:
                s[2] = drehe(a / w, w)[:3, :3] @ s[2]
            drauf = abs(s[0][0]) < 66 and abs(s[0][2]) < 36
            if s[0][1] < 0.12 and drauf:
                s[0][1] = 0.12
                s[1] = np.array([s[1][0] * 0.55, -s[1][1] * 0.22, s[1][2] * 0.55])
                s[3] = s[3] * 0.5
                if np.linalg.norm(s[1]) < 14:             # legt sich flach hin
                    s[6] = True
                    s[2] = drehe("y", float(self.z.uniform(0, 6)))[:3, :3] @ drehe("x", float(self.z.normal(0, 0.10)))[:3, :3]
            elif s[0][1] < -30:
                s[6] = True
        if rege:
            self.scherben_stand += 1

    def abdecken(self, g):
        titel, text = reaktionen.abdecken(g.inhalt)
        g.bild.mundflamme = None
        self.notiz(titel, text, g, "info")

    def gefahren(self):
        """Kurze Liste laufender Gefahren für die Anzeige im Bild."""
        gift, feuer = {}, False
        for g in self.geraete:
            if g.inhalt is None:
                continue
            feuer |= g.inhalt.feuer > 0 or g.bild.mundflamme is not None or any(reaktionen.REGEL_NACH_KEY[k].art for k in g.inhalt.brand if k in reaktionen.REGEL_NACH_KEY)
            for k, x in g.bild.kopf.items():
                if k in GIFTIG and x * g.inhalt.luftraum > 3 and "gift:" + k in g.inhalt.gemeldet:
                    gift[k] = max(gift.get(k, 0), x)
        return sorted(gift, key=gift.get, reverse=True)[:3], feuer, list(dict.fromkeys(g.sperre[0].titel for g in self.geraete if g.sperre))

    # ------------------------------------------------------------------ Stücke und Wachstum
    def _stuecke(self, g, dt, tempo):
        i, b, form = g.inhalt, g.bild, g.typ.form
        if not b.stuecke:
            return
        H = form.hoehe(i.volumen() + i.v_stuecke()) if i.volumen() > 0.2 else -1.0
        summe = {}
        for s in b.stuecke:
            summe[s.stoff] = summe.get(s.stoff, 0.0) + (s.groesse ** 3 if FEST[s.stoff].stueck not in ("band", "nagel", "draht") else 1.0)
        b.masse0 = getattr(b, "masse0", {})
        for k in summe:
            n = i[k]
            if n > b.masse0.get(k, 0.0):
                b.masse0[k] = n
        for s in b.stuecke:
            f = FEST[s.stoff]
            n0 = b.masse0.get(s.stoff, 1e-9)
            s.anteil = (max(i[s.stoff], 0.0) / max(n0, 1e-12)) ** (1 / 3)
            y = s.pos[1]
            if f.dichte < 0.99 and H > 0:                 # Eis schwimmt
                ziel = max(H - s.groesse * s.anteil * 0.42, form.y0 + s.groesse * 0.5) + 0.05 * math.sin(self.zeit * 2 + s.phase)
                s.v += ((ziel - y) * 60 - s.v * 6) * dt if y < ziel + 2 else -G * dt
                s.pos[1] += s.v * dt
                if s.stoff in reaktionen.ALKALI and y < ziel + 0.6 and i.volumen() > 1:
                    lauf = getattr(s, "lauf", None)
                    if lauf is None:
                        lauf = s.lauf = self.z.normal(0, 6, 2)
                    lauf += self.z.normal(0, 60, 2) * math.sqrt(dt)
                    lauf *= math.exp(-dt * 1.2)
                    s.pos[0] += lauf[0] * dt
                    s.pos[2] += lauf[1] * dt
                    r, rm = math.hypot(s.pos[0], s.pos[2]), max(float(form.radius(H)) - s.groesse * s.anteil * 1.1, 0.05)
                    if r > rm:
                        s.pos[0] *= rm / r
                        s.pos[2] *= rm / r
                        s.lauf = -lauf * 0.7
                    p = (g.M @ np.array([*s.pos, 1.0]))[:3]
                    if self.bild_nr % 3 == 0:
                        self.partikel.neu("dampf", p + [0, 0.3, 0], self.z.normal(0, 2, 3) + [0, 9, 0], 0.4, 1.6, (1, 1, 1), 0.22)
                    if s.stoff in i.auf_wasser and self.bild_nr % 2 == 0:
                        self.partikel.neu("funke", p, self.z.normal(0, 16, 3) + [0, 30, 0], 0.07, 0.5, reaktionen.ALKALI[s.stoff][6])
                    b.welle = min(1.0, b.welle + 1.5 * dt)
                continue
            ziel = s.ziel_y
            if f.stueck == "band" and H > 0 and b.gasrate > 0.4 and i["Mg_s"] > 0:   # Blasen tragen das Magnesiumband
                ziel = form.y0 + 0.4 + (H - form.y0 - 0.8) * (0.55 + 0.45 * math.sin(self.zeit * 1.9 + s.phase))
                s.pos[1] += (ziel - y) * min(1, dt * 1.6)
                s.dreh = drehe("y", dt * 1.4)[:3, :3] @ s.dreh
                s.ruht = False
                continue
            if s.ruht and abs(y - ziel) < 0.02:
                continue
            if y > ziel:
                if y < H:
                    vt = -11.0 - 9 * min(s.groesse, 1)
                    if s.v < vt - 15:
                        b.welle = 1.0
                    s.v += (vt - s.v) * min(1, dt * 14)
                else:
                    s.v -= G * dt
                s.pos[1] = max(ziel, y + s.v * dt)
                if s.pos[1] <= ziel:
                    s.ruht, s.v = True, 0.0
            else:
                s.pos[1] += (ziel - y) * min(1, dt * 5)
        b.stuecke = [s for s in b.stuecke if i[s.stoff] > 1e-7]
        for k in list(b.masse0):
            if not any(s.stoff == k for s in b.stuecke):
                del b.masse0[k]

    def _wachsen(self, g, dt, tempo):
        i, b, form = g.inhalt, g.bild, g.typ.form
        z = self.z
        if i.garten and b.stuecke:
            H = form.hoehe(i.volumen())
            for s in b.stuecke:
                if s.stoff not in GARTEN or not s.ruht:
                    continue
                n = getattr(s, "triebe", 0)
                if n < 5 and z.uniform() < dt * (0.55 - 0.08 * n) * min(tempo, 4):
                    s.triebe = n + 1
                    b.triebe.append(self._roehre(s, form, H))
                    if s.stoff + ":roehre" not in i.gemeldet:
                        i.gemeldet.add(s.stoff + ":roehre")
                        self.notiz("Chemischer Garten: " + FEST[s.stoff].name, "Um den Kristall bildet sich eine Haut aus Metallsilicat. Wasser dringt ein, sie platzt, und eine Röhre wächst nach oben.", g, "reaktion")
        for me, (prod, mol) in i.belag.items():
            s = [q for q in b.stuecke if q.stoff == me]
            if not s:
                continue
            art = "nadel" if prod in ("Ag", "Pb", "Sn") else "knolle"
            da = sum(1 for t in b.triebe if t.art == art)
            soll = min(230 if art == "nadel" else 150, int(mol * (42000 if prod == "Ag" else 26000 if prod in ("Pb", "Sn") else 14000)))
            for _ in range(min(3, soll - da)):
                b.triebe.append(self._nadel(s[int(z.integers(0, len(s)))], prod, form))
        na = i["NaAc"]
        if "NaAc" in i.auskristallisiert and i.auskristallisiert["NaAc"] > 1e-4 and i.volumen() > 1:
            anteil = na / max(na + min(i["Na"], i["Ac"]), 1e-9)
            da = sum(1 for t in b.triebe if t.art == "kristallnadel")
            soll = int(min(1.0, anteil * 9) * 320)
            H = form.hoehe(i.volumen())
            for _ in range(min(14, soll - da)):
                b.triebe.append(self._kristallnadel(form, H, da / 320))
        elif na < 1e-3 and b.triebe:
            b.triebe = [t for t in b.triebe if t.art != "kristallnadel"]
        for k, mol in list(i.auskristallisiert.items()):  # Kristalle am Boden
            if k == "NaAc":
                continue
            liste = b.kristalle.setdefault(k, [])
            soll = min(70, int(mol * FEST[k].M / 0.10)) if mol > 1e-5 else 0
            for _ in range(min(2, soll - len(liste))):
                r = float(form.radius(form.y0 + 0.4)) * math.sqrt(z.uniform()) * 0.9
                w = z.uniform(0, 6.28)
                liste.append([r * math.cos(w), r * math.sin(w), z.uniform(0.7, 1.4), z.uniform(0, 6.28), z.uniform(-0.7, 0.7), int(z.integers(0, 4)), 0.0])
            if len(liste) > soll + 3:
                del liste[soll:]
            for e in liste:
                e[6] += (1 - e[6]) * min(1, dt * 0.5)
        for t in b.triebe:
            if t.laenge < 1:
                t.laenge = min(1.0, t.laenge + t.tempo * dt * min(tempo, 6))
        if b.triebe and i.volumen() < 0.5 and not i.belag and not i["MSilT"]:
            b.triebe.clear()

    def _roehre(self, s, form, H):
        z = self.z
        f = GARTEN[s.stoff]
        hoch = z.uniform(0.45, 0.95) * (H - s.pos[1] - 0.4)
        n = 26
        w = np.cumsum(z.normal(0, 0.24, (n + 4, 2)), 0)
        w = (w[:-4] + w[1:-3] + w[2:-2] + w[3:-1] + w[4:]) / 5 * z.uniform(0.5, 1.0)
        w = w - w[0] + np.linspace(0, 1, n)[:, None] * z.normal(0, 0.9, 2)
        P = np.c_[s.pos[0] + z.normal(0, 0.12) + w[:, 0], s.pos[1] + np.linspace(0, max(hoch, 0.5), n), s.pos[2] + z.normal(0, 0.12) + w[:, 1]]
        r = np.hypot(P[:, 0], P[:, 2])
        rm = np.maximum(form.radius(P[:, 1]) - 0.25, 0.1)
        k = np.minimum(1, rm / np.maximum(r, 1e-6))
        P[:, 0] *= k
        P[:, 2] *= k
        c = tuple(np.clip(np.array(f) * z.uniform(0.85, 1.15), 0, 1))
        return Trieb("roehre", P, z.uniform(0.09, 0.20), c, tempo=z.uniform(0.05, 0.12))

    def _nadel(self, s, prod, form):
        """Silbernadel oder Kupferknolle auf der Oberfläche eines Metallstücks."""
        z = self.z
        art = FEST[s.stoff].stueck
        if art == "nagel":
            u = z.uniform(0.3, 4.9)
            w = z.uniform(0, 6.28)
            p, d = np.array([0.16 * math.cos(w), u, 0.16 * math.sin(w)]), np.array([math.cos(w), z.normal(0, 0.4), math.sin(w)])
        elif art == "draht":
            t = z.uniform(0, 1)
            w0 = t * 2 * math.pi * 5
            w = z.uniform(0, 6.28)
            m = np.array([0.55 * math.cos(w0), 0.4 + 2.6 * t, 0.55 * math.sin(w0)])
            d = np.array([math.cos(w0) * math.cos(w), math.sin(w), math.sin(w0) * math.cos(w)])
            p = m + d * 0.075
        else:
            d = z.normal(size=3)
            d /= np.linalg.norm(d)
            p = d * 0.82 * s.groesse
            p = s.dreh.T @ p
        p = s.pos + s.dreh @ (p if art in ("nagel", "draht") else p)
        d = s.dreh @ d
        d = d / np.linalg.norm(d)
        if prod in ("Cu", "Ni", "Co"):
            f = (0.62 + z.uniform(-.1, .1), 0.26, 0.13) if prod == "Cu" else (0.30, 0.30, 0.31)
            return Trieb("knolle", np.array([p, p + d * z.uniform(0.05, 0.16)]), z.uniform(0.06, 0.13), f, tempo=0.5)
        l = z.uniform(0.35, 1.5)
        n = 7
        P = p + d * np.linspace(0, l, n)[:, None] + np.cumsum(z.normal(0, 0.05, (n, 3)), 0)
        P[:, 1] = np.maximum(P[:, 1], form.y0 + 0.05)
        r = np.hypot(P[:, 0], P[:, 2])
        k = np.minimum(1, np.maximum(form.radius(P[:, 1]) - 0.1, 0.1) / np.maximum(r, 1e-6))
        P[:, 0] *= k
        P[:, 2] *= k
        g = z.uniform(0.72, 0.95) if prod == "Ag" else z.uniform(0.58, 0.75) if prod == "Sn" else z.uniform(0.35, 0.5)
        return Trieb("nadel", P, z.uniform(0.018, 0.045), (g, g, g * 1.03), tempo=z.uniform(0.10, 0.3))

    def _kristallnadel(self, form, H, f):
        z = self.z
        start = np.array([z.normal(0, 0.25), H - 0.2 - f * (H - form.y0) * z.uniform(0.2, 1.0), z.normal(0, 0.25)]) if f < 0.3 else None
        if start is None:
            y = z.uniform(form.y0 + 0.2, H - 0.1)
            r = float(form.radius(y)) * math.sqrt(z.uniform()) * 0.9
            w = z.uniform(0, 6.28)
            start = np.array([r * math.cos(w), y, r * math.sin(w)])
        d = z.normal(size=3)
        d /= np.linalg.norm(d)
        P = start + d * np.linspace(0, z.uniform(1.2, 3.4), 6)[:, None]
        P[:, 1] = np.clip(P[:, 1], form.y0 + 0.05, H)
        r = np.hypot(P[:, 0], P[:, 2])
        k = np.minimum(1, np.maximum(form.radius(P[:, 1]) - 0.08, 0.1) / np.maximum(r, 1e-6))
        P[:, 0] *= k
        P[:, 2] *= k
        return Trieb("kristallnadel", P, z.uniform(0.03, 0.07), (0.94, 0.96, 0.98), tempo=z.uniform(0.7, 1.6))

    # ------------------------------------------------------------------ Geräte ohne Inhalt
    def _geraet(self, g, dt, tempo):
        k = g.typ.key
        if k == "kuehler":
            aus = g.kind("vorstoss")
            q = (aus.M @ np.array([0, -0.1, 0, 1.0]) if aus else g.M @ np.array([0, -2.0, 0, 1.0]))[:3]
            ml = 0.0
            p = None
            rest = []
            for e in g.kondensat:
                e[0] -= dt
                if e[0] <= 0:
                    if p is None:
                        p = e[1]
                    else:
                        for s, x in e[1].n.items():
                            p.add(s, x)
                else:
                    rest.append(e)
            g.kondensat = rest
            if p is not None:
                ml = p.volumen()
                self._auslauf(aus or g, q, np.zeros(3), p, ml, dt, 0.3 if ml / dt < 6 else ml / dt)
            g.werte["nass"] = max(0.0, g.werte.get("nass", 0.0) - dt * 0.05)
        elif k in ("thermometer", "phmeter"):
            e = g.eltern
            t = RAUM
            if e is not None:
                t = e.t_ist if e.typ.key == "aufsatz" else e.inhalt.t if e.inhalt is not None and e.inhalt.masse() > 0.5 else RAUM
            g.t_ist += (t - g.t_ist) * (1 - math.exp(-dt * tempo / 2.5))
        elif k == "aufsatz":
            if g.eltern is None:
                g.t_ist += (RAUM - g.t_ist) * dt * 0.1
        elif k == "netzgeraet":
            self._elektrolyse(g, dt, tempo)
        elif k == "magnesia" and g.salz:
            br = g.eltern
            if br is not None and br.werte.get("gas", 0) > 0.05:
                for s in list(g.salz):
                    g.salz[s] *= math.exp(-dt * tempo / 60)
                    if g.salz[s] < 1e-6:
                        del g.salz[s]
        elif k == "brenner":
            g.werte.setdefault("treffer", 0.0)

    def flammenfarbe(self, brenner):
        """(Farbe, Stärke) der Flammenfärbung."""
        m = brenner.kind("magnesia")
        if m is None or not m.salz:
            return (0, 0, 0), 0.0
        # Natrium überdeckt andere Farben, je Ion andere Leuchtkraft
        kraft = {"Na": 3.0, "Li": 1.6, "Sr": 1.3, "Ca": 1.0, "Cu": 1.2, "Ba": 1.0, "K": 0.35}
        f, s = np.zeros(3), 0.0
        for ion, x in m.salz.items():
            w = kraft.get(ion, 0) * min(1.0, x / 1e-3)
            f += np.array(FLAMMEN[ion][0]) * w
            s += w
        return (tuple(f / s), min(1.0, s)) if s > 0 else ((0, 0, 0), 0.0)

    def _elektrolyse(self, g, dt, tempo):
        z, u = g.ziel, g.werte["volt"]
        g.strom = 0.0
        if z is None or z.inhalt is None or u < 0.5:
            return
        i = z.inhalt
        v = i.v_wasser()
        if v < 8:
            return
        leit = sum(abs(q) * i.c(k) for k, q in (("Na", 1), ("K", 1), ("Cl", 1), ("SO4", 2), ("NO3", 1), ("Cu", 2), ("I", 1), ("Zn", 2), ("Ag", 1), ("Mg", 2), ("Ca", 2), ("Br", 1), ("PO4", 2), ("CO3", 2), ("Ni", 2), ("Pb", 2), ("Sn2", 2), ("Al", 2)))
        sp = i.spezies()
        leit += 4 * sp.H + 3 * sp.OH
        strom = max(0.0, u - 1.7) * min(leit, 2.5) * 0.28
        g.strom = float(min(strom, 5.0))
        if g.strom < 1e-4:
            return
        e = g.strom * dt * tempo / 96485
        r = min(0.55 * z.typ.form.rmax, 2.2)
        H = z.typ.form.hoehe(v)
        punkt = lambda s: np.array([s * r, self.z.uniform(z.typ.form.y0 + 1.1, max(H - 0.4, z.typ.form.y0 + 1.2)), 0])  # noqa: E731
        i.waerme(u * g.strom * dt * tempo * 0.5)
        sicht = 0.09 * g.strom * dt * 30
        if i.c("Cu") > 1e-3 or i.c("Ag") > 1e-3:
            me, zz = ("Ag", 1) if i.c("Ag") > 1e-3 else ("Cu", 2)
            i.add(me, -min(e / zz, i[me]))
            g.kathode += e / zz
            g.kathode_art = me
            i.melde("kathode", 0.6, "Cu²⁺ + 2 e⁻ → Cu" if me == "Cu" else "Ag⁺ + e⁻ → Ag", "An der Kathode (Minuspol) scheidet sich Metall ab.")
        else:
            z.bild.kopf["H2"] = min(1, z.bild.kopf.get("H2", 0) + e / 2 * GASVOL / 300)
            for _ in range(2):
                self.blubbern(z, sicht, punkt(-1) + [0.36 * self.z.choice([-1, 1]), 0, 0.2 * self.z.normal()], 0.055)
            i.melde("kathodeh", 0.6, "Kathode: 2 H₂O + 2 e⁻ → H₂↑ + 2 OH⁻", "Am Minuspol entsteht Wasserstoff, doppelt so viel wie Sauerstoff. Die Lösung wird dort basisch.")
        cl = i.c("Cl")
        if i.c("I") > 5e-3:
            x = min(e / 2, i["I"] / 2)
            i.add("I", -2 * x)
            i.add("I2", x)
            i.melde("anodei", 0.6, "Anode: 2 I⁻ → I₂ + 2 e⁻", "Am Pluspol entsteht Iod, braune Schlieren ziehen durch die Lösung.")
        elif cl > 0.2:
            i.add("Cl", -min(e, i["Cl"]))
            z.bild.kopf["Cl2"] = min(0.8, z.bild.kopf.get("Cl2", 0) + e / 2 * GASVOL / 300)
            self.blubbern(z, sicht * 0.7, punkt(1) + [0.36 * self.z.choice([-1, 1]), 0, 0], 0.07)
            i.melde("anodecl", 0.6, "Anode: 2 Cl⁻ → Cl₂↑ + 2 e⁻", "Am Pluspol entsteht giftiges Chlorgas. In echt gehört dieser Versuch in den Abzug.")
        else:
            z.bild.kopf["O2"] = min(0.8, z.bild.kopf.get("O2", 0) + e / 4 * GASVOL / 300)
            self.blubbern(z, sicht * 0.55, punkt(1) + [0.36 * self.z.choice([-1, 1]), 0, 0.2 * self.z.normal()], 0.075)
            i.melde("anodeo", 0.6, "Anode: 2 H₂O → O₂↑ + 4 H⁺ + 4 e⁻", "Am Pluspol entsteht Sauerstoff. Die Lösung wird dort sauer.")
        if self.bild_nr % 3 == 0:                         # Farbe an den Elektroden (Indikator, Iod)
            for s, ion in ((-1, "Na"), (1, "Cl")):
                p = Inhalt(i.t, 0)
                f = 5.0 / v
                p.n = {k: x * f for k, x in i.n.items() if k not in FEST}
                p.add(ion, 4e-4 * min(1, g.strom))
                if s > 0 and "I2" in i.n:
                    p.add("I2", 2.5e-5)
                z.bild.stroem.zufluss((s * r, 0), p.farbe(), 0, 0.10 + 0.14 * min(1, g.strom), 5.0, -0.002, 0.65, self.z.uniform(z.typ.form.y0 + 0.8, H - 0.3))

    # ------------------------------------------------------------------ Messwerte
    def _messen(self):
        for g in self.geraete:
            if g.inhalt is not None and g.inhalt.n:
                i = g.inhalt
                g.verlauf.append((self.laborzeit, i.t, i.ph() if i.v_wasser() > 0.5 else None, i.volumen(), sum(g.gas.values()), g.zulauf))
            elif g.typ.key == "kolbenprober":
                g.verlauf.append((self.laborzeit, RAUM, None, 0, sum(g.gas.values()), 0))
            elif g.typ.key in ("thermometer", "aufsatz") and g.eltern is not None:
                g.verlauf.append((self.laborzeit, g.t_ist, None, 0, 0, 0))
            if len(g.verlauf) > 2400:
                g.verlauf = g.verlauf[::2]

    def anzeige(self, g):
        """Text für das Display eines Geräts."""
        k = g.typ.key
        de = lambda x, n: f"{x:.{n}f}".replace(".", ",").replace("-", "−")   # noqa: E731
        if k == "waage":
            return de(self.masse(g) - g.werte["tara"], 2) + " g"
        if k == "phmeter":
            i = g.eltern.inhalt if g.eltern is not None else None
            return de(max(-1.0, min(15.0, i.ph())), 2) if i is not None and i.v_wasser() > 2 else "–.––"
        if k == "heizplatte":
            return f"{g.t_ist:.0f} °C  {g.werte['drehzahl']:.0f}/min"
        if k == "netzgeraet":
            return f"{de(g.werte['volt'], 1)} V  {de(getattr(g, 'strom', 0.0), 2)} A"
        if k == "thermometer":
            return de(g.t_ist, 1) + " °C"
        return ""

    def masse(self, g):
        m = 0.0
        for c in g.kinder:
            glas = sum(abs(_volumen(t.netz)) for t in c.typ.teile if t.stoff in ("glas", "porzellan")) * 2.3
            m += glas + (c.inhalt.masse() if c.inhalt is not None else 0) + self.masse(c)
        return m

    # ------------------------------------------------------------------ Speichern
    def als_dict(self):
        aus = []
        for g in self.geraete:
            if not g.typ.gruppe:
                continue
            d = {"nr": g.nr, "typ": g.typ.key, "x": round(g.x, 2), "z": round(g.z, 2), "dreh": round(g.dreh, 3),
                 "werte": {k: round(float(v), 4) for k, v in g.werte.items()}, "zulauf": round(g.zulauf, 3)}
            if g.eltern is not None:
                d["eltern"], d["platz"] = g.eltern.nr, g.platz
            if g.ziel is not None:
                d["ziel"] = g.ziel.nr
            if g.inhalt is not None and (g.inhalt.n or g.inhalt.spiegel or g.inhalt.t != RAUM):
                d["inhalt"] = g.inhalt.als_dict()
                d["stuecke"] = [[s.stoff, *[round(float(x), 3) for x in s.pos], *[round(float(x), 4) for x in s.dreh.ravel()], round(s.groesse, 3), s.form, round(s.ziel_y, 3)]
                                for s in g.bild.stuecke]
                d["masse0"] = {k: float(v) for k, v in getattr(g.bild, "masse0", {}).items()}
                d["kopf"] = {k: round(float(v), 4) for k, v in g.bild.kopf.items()}
            if g.gas:
                d["gas"] = {k: round(float(v), 3) for k, v in g.gas.items()}
            if g.salz:
                d["salz"] = {k: float(v) for k, v in g.salz.items()}
            if g.t_ist != RAUM:
                d["t_ist"] = round(g.t_ist, 2)
            if g.kathode:
                d["kathode"] = g.kathode
            aus.append(d)
        da = {k for g in self.geraete for k in [*(g.inhalt.n if g.inhalt is not None else ()), *(g.bild.kopf if g.inhalt is not None else ()), *g.gas]}
        da |= {k for s in self.schlaeuche for k in (*s.inhalt.n, *s.gas)}
        return {"format": 1, "stoffe": formel.benutzt(da), "geraete": aus, "schlaeuche": [s.als_dict() for s in self.schlaeuche], "laborzeit": round(self.laborzeit, 1), "journal": self.journal[-100:]}

    def aus_dict(self, d):
        self.leeren()
        formel.registriere(d.get("stoffe"))               # eigene und aus Formeln gebaute Stoffe zuerst
        nach = {}
        for e in d.get("geraete", []):
            if e.get("typ") not in TYPEN:
                continue
            g = self.neu(e["typ"], float(e.get("x", 0)), float(e.get("z", 0)))
            g.dreh = float(e.get("dreh", 0))
            g.werte.update({k: float(v) for k, v in e.get("werte", {}).items()})
            g.zulauf = float(e.get("zulauf", 0))
            g.t_ist = float(e.get("t_ist", RAUM))
            g.kathode = float(e.get("kathode", 0))
            g.gas = {k: float(v) for k, v in e.get("gas", {}).items() if k in GASE}
            g.salz = {k: float(v) for k, v in e.get("salz", {}).items() if k in FLAMMEN}
            if g.inhalt is not None and "inhalt" in e:
                g.inhalt.aus_dict(e["inhalt"])
                g.bild.kopf = {k: float(v) for k, v in e.get("kopf", {}).items() if k in GASE}
                for s in e.get("stuecke", []):
                    if s[0] in FEST:
                        g.bild.stuecke.append(Stueck(s[0], np.array(s[1:4], float), np.array(s[4:13], float).reshape(3, 3), float(s[13]), int(s[14]), float(s[15]), ruht=True))
                g.bild.masse0 = {k: float(v) for k, v in e.get("masse0", {}).items()}
                if g.inhalt.volumen() > 0.4:
                    g.bild.stroem.pegel(g.typ.form.hoehe(g.inhalt.volumen()))
                    g.bild.stroem.fuellen(g.inhalt.farbe(), g.inhalt.schwebe)
            nach[e["nr"]] = g
        for e in d.get("geraete", []):
            g = nach.get(e["nr"])
            if g is None:
                continue
            p = nach.get(e.get("eltern"))
            if p is not None and 0 <= e.get("platz", -1) < len(p.typ.anschluesse):
                g.eltern, g.platz = p, int(e["platz"])
                p.kinder.append(g)
            g.ziel = nach.get(e.get("ziel")) if g.typ.key == "netzgeraet" else None
        self.lagen()
        for e in d.get("geraete", []):                    # bis v1.3 stand der Schlauch als Ziel am Stopfen
            g, z = nach.get(e["nr"]), nach.get(e.get("ziel"))
            if g is not None and g.typ.key == "gasab" and z is not None:
                self.schlauch(g, z)
        for e in d.get("schlaeuche", []):
            try:
                (na, aa, ta), (nb, ab, tb) = e["a"], e["b"]
                s = leitung.Schlauch(self.schlauchnr + 1, leitung.Ende(nach[na], str(aa), float(ta)), leitung.Ende(nach[nb], str(ab), float(tb)))
                if aa not in leitung.NAMEN or ab not in leitung.NAMEN:
                    continue
                s.aus_dict(e)
                s.pfad(self)
            except (KeyError, ValueError, TypeError, AttributeError):
                continue                                  # Gerät fehlt oder Eintrag ist beschädigt
            self.schlauchnr += 1
            self.schlaeuche.append(s)
        self.laborzeit = float(d.get("laborzeit", 0))
        self.journal = [j for j in d.get("journal", []) if isinstance(j, dict) and "titel" in j]
        self.lagen()


def _volumen(m):
    P = m.V[m.F].astype(float)
    return float((np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])) / 6).sum())


# ====================================================================== Abläufe
class Ablauf:
    """Kurze Animation. schritt() liefert True, wenn sie fertig ist."""

    def __init__(self, *beteiligt):
        self.beteiligt = list(beteiligt)
        self.warten_auf = []
        self.t = 0.0

    def schritt(self, labor, dt, tempo):
        return True

    def ende(self, labor):
        pass


def lage_gekippt(lippe_welt, richtung, lippe_lokal, winkel):
    """Gefäß so, dass seine Lippe an lippe_welt liegt und es in Richtung (x, z) kippt."""
    gier = -math.atan2(richtung[1], richtung[0])
    return verschiebe(lippe_welt) @ drehe("y", gier) @ drehe("z", -winkel) @ verschiebe(-np.asarray(lippe_lokal, float))


def mische(A, B, f, bogen=0.0):
    """Zwischenlage zweier starrer Bewegungen."""
    M = np.eye(4)
    M[:3, 3] = A[:3, 3] * (1 - f) + B[:3, 3] * f
    M[1, 3] += bogen * math.sin(math.pi * f)
    R = B[:3, :3] @ A[:3, :3].T
    c = max(-1.0, min(1.0, (np.trace(R) - 1) / 2))
    w = math.acos(c)
    if w < 1e-5:
        M[:3, :3] = B[:3, :3]
        return M
    a = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if np.linalg.norm(a) < 1e-9:
        a = np.array([0, 0, 1.0])
    M[:3, :3] = drehe(a, w * f)[:3, :3] @ A[:3, :3]
    return M


class Giessen(Ablauf):
    """Gefäß hebt ab, gießt ml in das Ziel und kehrt zurück."""

    def __init__(self, quelle, ziel, ml, verschwindet=False, start=None):
        super().__init__(quelle, ziel)
        self.q, self.z, self.ml = quelle, ziel, ml
        self.phase, self.w, self.start = 0, 0.0, start
        self.verschwindet = verschwindet
        self.leer = 0.0

    def _pose(self, w):
        f = self.q.typ.form
        m = self.z.mund()
        lippe = (f.rand + (0.45 if self.q.typ.key.startswith(("becher", "zyl")) else 0.15), f.y1, 0)
        ab = np.array([m[0] - self.herkunft[0], m[2] - self.herkunft[2]])
        n = np.linalg.norm(ab)
        r = ab / n if n > 0.5 else np.array([1.0, 0.0])
        if abs(r[1]) > 0.75:                              # von vorn oder hinten sähe man wenig: seitlich gießen
            r = np.array([math.copysign(0.8, r[0] if abs(r[0]) > 0.05 else 1), math.copysign(0.6, r[1])])
        weg = min(0.5, self.z.typ.form.rand * 0.4)
        p = np.array([m[0] - r[0] * weg, m[1] + (2.2 if self.z.typ.form.rand < 1.5 else 1.4), m[2] - r[1] * weg])
        return lage_gekippt(p, r, lippe, w)

    def schritt(self, labor, dt, tempo):
        q = self.q
        if self.z not in labor.geraete or (q not in labor.geraete and not self.verschwindet):
            return True
        self.t += dt
        if self.phase == 0:
            if self.t == dt:
                q.hand = None
                self.A = self.start if self.start is not None else q.matrix()
                self.herkunft = self.A[:3, 3].copy()
                q.zaehler = 0.0
                self.menge0 = q.inhalt.volumen()
                self.ml = min(self.ml, self.menge0)
                self.soll = max(2.5, min(38.0, self.ml / 2.2))
                weit = np.linalg.norm(self._pose(0.0)[:3, 3] - self.A[:3, 3])
                self.dauer = 0.55 + min(1.0, weit / 60)
            f = weich(self.t / self.dauer)
            q.hand = mische(self.A, self._pose(0.12), f, 4.0)
            if self.t >= self.dauer:
                self.phase, self.t, self.w = 1, 0.0, 0.12
        elif self.phase == 1:
            fertig = q.zaehler >= self.ml * 0.985 - 0.02 or q.inhalt.volumen() < 0.02
            if not fertig:
                rate = (q.zaehler - getattr(self, "zv", 0.0)) / dt
                self.zv = q.zaehler
                self.rate = getattr(self, "rate", 0.0) * 0.7 + rate * 0.3
                rest = self.ml - q.zaehler
                soll = min(self.soll, max(2.5, rest * 3))
                if self.rate < 0.05:
                    self.w += 1.5 * dt
                else:
                    self.w += float(np.clip((soll - self.rate) / soll, -1.2, 1.0)) * 0.55 * dt
                q.drossel = min(1.0, max(0.12, rest / 4))
                if self.w > 2.35:
                    self.w = 2.35
                    self.leer += dt
                    if self.leer > 0.7:
                        fertig = True
            if fertig:
                self.phase, self.t, self.wz = 2, 0.0, self.w
                rest = getattr(q, "tropfen", None)        # letzter Tropfen an der Lippe
                if rest is not None and rest.n:
                    labor.einbringen(self.z, rest)
                q.tropfen, q.tropfrest = None, 0.0
                if self.verschwindet and q.inhalt.volumen() > 0:   # Rest in der Schulter der Flasche
                    labor.einbringen(self.z, q.inhalt.entnehmen(1e9))
                q.drossel = 1.0
            q.hand = self._pose(self.w)
        elif self.phase == 2:
            d = 0.35
            q.hand = self._pose(self.wz * (1 - weich(self.t / d)))
            if self.t >= d:
                self.phase, self.t = 3, 0.0
                self.B = q.hand
        else:
            f = weich(self.t / self.dauer)
            q.hand = mische(self.B, self.A, f, 4.0)
            if self.t >= self.dauer:
                return True
        if self.verschwindet:
            labor.lagen()
            q.M = q.hand
            if self.phase == 1:
                labor._ausfluss(q, dt, 1.0)
            labor._bewegung(q, dt)
            v = q.inhalt.volumen()
            if v > 0.4:
                q.bild.stroem.schritt(dt, q.typ.form.hoehe(v), q.inhalt.farbe(), 0)
            labor.requisiten.append(("gefaess", q, self.sichtbar()))
        return False

    def sichtbar(self):
        if self.phase == 0:
            return weich(self.t / 0.3)
        return 1 - weich((self.t - self.dauer + 0.35) / 0.35) if self.phase == 3 else 1.0

    def ende(self, labor):
        self.q.hand = None
        self.q.zaehler = None
        self.q.drossel = 1.0


class Zugeben(Ablauf):
    """Festes mit dem Löffel oder Tropfen mit der Pipette zugeben."""

    def __init__(self, ziel, schluessel, menge, konz=None):
        super().__init__(ziel)
        self.z, self.k, self.menge, self.konz = ziel, schluessel, menge, konz
        self.c = CHEMIKALIEN[schluessel]
        self.portion = chemikalie_portion(schluessel, menge, konz)
        self.pipette = self.c.art != "fest"
        self.da = 0.0
        st = next(iter(self.c.teile)) if not self.pipette else None
        self.stueck = st if st in FEST and FEST[st].form == "stueck" else None
        if self.pipette:
            p = Inhalt()
            p.n = dict(self.portion)
            self.farbe = tuple(np.exp(-np.array(p.gussfarbe()) * 0.45))
            self.n = int(np.clip(menge / 0.12, 3, 14))
            self.dauer = self.n / 7.0
        else:
            self.farbe = FEST[st].farbe if st else (0.9, 0.9, 0.9)
            self.n = 0
            self.dauer = float(np.clip(0.5 + menge / 25, 0.5, 1.8))

    def schritt(self, labor, dt, tempo):
        if self.z not in labor.geraete:
            return True
        self.t += dt
        m = self.z.mund()
        ein, t = 0.45, self.t
        f = weich(t / ein) * (1 - weich((t - ein - self.dauer - 0.25) / 0.4))
        fort = float(np.clip((t - ein) / self.dauer, 0, 1))
        if self.pipette:
            p = m + np.array([0, 1.4 + 9 * (1 - f), 0])
            M = verschiebe(p) @ drehe("z", -0.12)
            labor.requisiten.append(("teil", TYPEN["pipette"], M, self.farbe, f, 1 - 0.75 * fort))
            spitze = M[:3, 3]
        else:
            w = 1.15 * weich((t - ein * 0.7) / 0.3) * (1 - weich((t - ein - self.dauer) / 0.2))
            p = m + np.array([-1.1 - 6 * (1 - f), 2.0 + 5 * (1 - f), 0.0])
            M = verschiebe(p) @ drehe("z", -w)
            labor.requisiten.append(("teil", TYPEN["loeffel"], M, self.farbe, f, 1 - fort))
            spitze = (M @ np.array([1.3, 0.1, 0, 1.0]))[:3]
        if t > ein and self.da < 1 - 1e-9:
            neu = min(1.0, fort)
            if self.pipette:
                neu = math.floor(neu * self.n + 1e-6) / self.n
            d = neu - self.da
            if d > 0:
                self.da = neu
                self._fallen(labor, spitze, d)
        return t > ein + self.dauer + 0.7

    def _fallen(self, labor, ort, anteil):
        z = self.z
        teil = {k: x * anteil for k, x in self.portion.items()}
        if self.stueck:
            if not getattr(self, "geworfen", False):      # Stücke einmal verteilen, sie fallen zeitversetzt
                self.geworfen = True
                labor.stuecke_einwerfen(z, self.stueck, self.portion[self.stueck])
            return
        y = z.pegel_welt() if z.inhalt.volumen() > 0.3 else z.M[1, 3] + z.typ.form.y0 + 0.1
        t = math.sqrt(2 * max(ort[1] - y, 0.1) / G)
        q = np.linalg.inv(z.M) @ np.array([ort[0], y, ort[2], 1.0])
        if self.pipette:
            labor.partikel.neu("tropfen", ort, (0, 0, 0), 0.22, 3, self.farbe, 0.8, y)
            labor.fallend.append([t, _portion(teil), z, (float(q[0]), float(q[2])), None, ort])
            return
        n = int(np.clip(self.menge * anteil * 60, 5, 26))
        for _ in range(n):
            labor.partikel.neu("korn", ort + labor.z.normal(0, 0.22, 3), labor.z.normal(0, 4, 3), labor.z.uniform(0.04, 0.09), 3, self.farbe, 1.0, y)
        labor.fallend.append([t, _portion(teil), z, (float(np.clip(q[0], -.6, .6) * z.typ.form.rmax * 0.8 if z.typ.form.rmax < 1 else q[0]), float(q[2])), None, ort])


def _portion(teile):
    p = Inhalt()
    p.n = {k: x for k, x in teile.items() if x > 0}
    p.schwebe = 1.0
    return p


class Einleiten(Ablauf):
    """Gas aus einem Glasrohr in ein Gefäß oder einen Kolbenprober leiten."""

    def __init__(self, ziel, schluessel, menge):
        super().__init__(ziel)
        self.z, self.menge, self.da = ziel, menge, 0.0
        self.gas = next(iter(CHEMIKALIEN[schluessel].teile))
        self.dauer = float(np.clip(0.8 + menge / 90, 1.0, 5.0))

    def schritt(self, labor, dt, tempo):
        z = self.z
        if z not in labor.geraete:
            return True
        self.t += dt
        ein, t = 0.6, self.t
        f = weich(t / ein) * (1 - weich((t - ein - self.dauer - 0.2) / 0.5))
        tief = 1.0
        if z.inhalt is not None:
            m, form = z.mund(), z.typ.form
            hub = min(m[1] - (z.M[1, 3] + form.y0) - 1.0, 19.0)   # bis knapp über den Boden, soweit das Rohr reicht
            tief = max(0.9, m[1] - z.M[1, 3] - form.y0 - hub)
            M = verschiebe(m + np.array([0, 3.0 - (hub + 3.0) * f, 0]))
            labor.requisiten.append(("teil", TYPEN["lanze"], M, (1, 1, 1), min(1.0, f * 1.6), 0.0))
        fort = float(np.clip((t - ein) / self.dauer, 0, 1))
        d = fort - self.da
        if d > 0:
            self.da = fort
            labor.gas_zufuehren(z, {self.gas: d * self.menge}, 1.0, tief)
        return t > ein + self.dauer + 0.7


class Umstecken(Ablauf):
    """Gerät wandert in einem Bogen an einen anderen Anschluss oder Tischplatz."""

    def __init__(self, g, eltern=None, name=None, ort=None, art=None):
        super().__init__(g)
        self.g, self.e, self.name, self.ort, self.art = g, eltern, name, ort, art

    def schritt(self, labor, dt, tempo):
        g = self.g
        if g not in labor.geraete or (self.e is not None and self.e not in labor.geraete):
            return True
        if self.t == 0:
            g.hand = None
            self.A = g.matrix()
            labor.loesen(g)
            if self.e is not None:
                if not labor.stecke(g, self.e, self.name, self.art):
                    return True
            elif self.ort is not None:
                g.x, g.z = self.ort
            self.dauer = 0.6 + min(1.2, float(np.linalg.norm(g.matrix()[:3, 3] - self.A[:3, 3])) / 50)
        self.t += dt
        g.hand = None
        g.hand = mische(self.A, g.matrix(), weich(self.t / self.dauer), 9.0)
        return self.t >= self.dauer

    def ende(self, labor):
        self.g.hand = None


class Schuetteln(Ablauf):
    def __init__(self, g, dauer=1.8):
        super().__init__(g)
        self.g, self.dauer = g, dauer

    def schritt(self, labor, dt, tempo):
        g = self.g
        if g not in labor.geraete:
            return True
        self.t += dt
        if self.t == dt:
            g.hand = None
            self.A = g.matrix()
        g.schuettelt = 0.25 < self.t < self.dauer - 0.2
        f = weich(self.t / 0.3) * (1 - weich((self.t - self.dauer + 0.3) / 0.3))
        w = self.t * 21
        r = drehe("z", 0.10 * math.sin(w) * f) @ drehe("x", 0.10 * math.cos(w) * f)
        g.hand = verschiebe(1.1 * math.sin(w) * f, 3.0 * f, 1.1 * math.cos(w) * f) @ self.A @ r
        b, i = g.bild, g.inhalt
        if g.schuettelt:
            if i.volumen() > 1:
                b.welle = 1.0
                i.schwebe = max(i.schwebe, min(1.0, i.schwebe + 3 * dt))
                if i.v_oel() + i.v_schwer() > 0.5 and i.v_wasser() > 0.5:
                    i.emulsion = min(1.0, i.emulsion + 1.2 * dt)
                b.schaum += dt * 9 * min(1, i.c("Tensid") / 0.004) * min(1, i.volumen() / 40)
                labor.blubbern(g, 0.1, "ueberall", 0.10)
                frei = b.kopf.get("O2", 0) + 0.21 * max(0.0, 1 - sum(b.kopf.values()))
                i.add("O2aq", max(0.0, (2.6e-4 * frei / 0.21 - i.c("O2aq")) * i.v_wasser() / 1000) * min(1, 4 * dt))
        return self.t > self.dauer

    def ende(self, labor):
        self.g.hand = None
        self.g.schuettelt = False


class Gasprobe(Ablauf):
    """Glimmender oder brennender Holzspan an der Öffnung."""

    def __init__(self, g, brennend):
        super().__init__(g)
        self.g, self.brennend = g, brennend
        self.ergebnis = None

    def schritt(self, labor, dt, tempo):
        g = self.g
        if g not in labor.geraete:
            return True
        self.t += dt
        if g.typ.key == "kolbenprober":
            m = (g.M @ np.array([-9.4, 6.6, 0, 1.0]))[:3]
            ges = max(sum(g.gas.values()), 1e-9)
            kopf = {k: x / ges for k, x in g.gas.items() if k != "Luft"} if ges > 3 else {}
            tief, r = np.array([0.0, 0.2, 0]), 0.5
        else:
            m, kopf, r = g.mund(), g.bild.kopf, g.typ.form.rand
            tief = np.array([0.0, -min(2.2, g.typ.form.y1 - g.typ.form.hoehe(g.inhalt.volumen() + g.bild.schaum) - 0.6), 0])
        f = weich(self.t / 0.7) * (1 - weich((self.t - 2.6) / 0.5))
        p = m + np.array([r * 0.2 + 5 * (1 - f), 4 * (1 - f), 0]) + tief * f
        M = verschiebe(p) @ drehe("z", -0.55)
        glut = 1.0
        if self.ergebnis is None and self.t > 0.75:
            h2, o2, co2 = kopf.get("H2", 0), kopf.get("O2", 0), kopf.get("CO2", 0)
            was = []
            if g.inhalt is not None and self.brennend:
                labor._sperren(g)
            if self.brennend and g.sperre and g.sperre[0].feuer:
                self.ergebnis = "gesperrt"
                labor._sperrnotiz("Anzünden gesperrt: " + g.sperre[0].titel, g)
            elif g.inhalt is not None and self.brennend and co2 < 0.25:
                g.inhalt.kopf, g.inhalt.offen = g.bild.kopf, True
                was = reaktionen.zuenden(g.inhalt)
            if self.ergebnis == "gesperrt":
                pass
            elif was:
                self.ergebnis = "zuendet"
            elif g.inhalt is not None and (g.inhalt.feuer > 0 or g.inhalt.brand):
                self.ergebnis = "brennt schon"
            elif h2 > 0.05 and self.brennend:
                self.ergebnis = "knall"
                labor.knall = 1.0
                pur = h2 > 0.85
                labor.notiz("Knallgasprobe positiv", ("Das reine Gas brennt mit einem leisen „Plopp“ ruhig ab: Wasserstoff." if pur else
                                                      "Mit einem Pfeifen zündet das Gemisch aus Wasserstoff und Luft: Wasserstoff nachgewiesen.") + " 2 H₂ + O₂ → 2 H₂O", g, "reaktion")
                kopf.clear()
                g.gas.clear()
                if g.bild is not None:
                    g.bild.kondens = 0.7
                for _ in range(26):
                    labor.partikel.neu("funke", m, labor.z.normal(0, 38, 3) + [0, 50, 0], 0.12, 0.4, (0.6, 0.75, 1.0))
            elif co2 > 0.2:
                self.ergebnis = "aus"
                labor.notiz("Span erlischt", "Kohlenstoffdioxid verdrängt die Luft und erstickt die Flamme.", g, "reaktion")
                labor.partikel.neu("rauch", p, (0, 8, 0), 0.4, 2.5, (0.7, 0.7, 0.7), 0.4)
            elif any(k.startswith("x_") and x > 0.05 for k, x in kopf.items()):
                self.ergebnis = "nichts"
                labor.notiz("Keine Aussage möglich", "Im Gefäß ist ein selbst angelegtes Gas. Ob es brennt oder die Flamme erstickt, ist nicht hinterlegt.", g, "hinweis")
            elif (1 - min(1.0, sum(kopf.values()))) * 0.21 + o2 < 0.15:
                self.ergebnis = "aus"
                labor.notiz("Span erlischt", f"{GASE[max((k for k in kopf if k != 'O2'), key=kopf.get)][0]} verdrängt die Luft, die Flamme bekommt zu wenig Sauerstoff.", g, "reaktion")
                labor.partikel.neu("rauch", p, (0, 8, 0), 0.4, 2.5, (0.7, 0.7, 0.7), 0.4)
            elif o2 > 0.2 and self.brennend:
                self.ergebnis = "hell"
                labor.notiz("Span brennt viel heller", "Im Gefäß ist viel Sauerstoff, darin verbrennt das Holz schneller und heller.", g, "reaktion")
            elif o2 > 0.12 and not self.brennend:
                self.ergebnis = "hell"
                labor.notiz("Glimmspanprobe positiv", "Der glimmende Span flammt hell auf: Sauerstoff nachgewiesen.", g, "reaktion")
            else:
                self.ergebnis = "nichts"
                if self.brennend and g.inhalt is not None and any(g.inhalt[k] > 1e-3 for k in reaktionen.BRENNSTOFF):
                    labor.notiz("Entzündet sich nicht", "Die Flüssigkeit gibt zu wenig brennbaren Dampf ab: Sie ist zu kalt oder zu stark mit Wasser verdünnt.", g)
                else:
                    labor.notiz("Gasprobe ohne Befund", "Der Span " + ("brennt" if self.brennend else "glimmt") + " unverändert weiter, im Gefäß ist im Wesentlichen Luft.", g)
        flamme = 1.0 if self.brennend else 0.0
        if self.ergebnis == "hell":
            flamme, glut = 1.7, 2.0
        elif self.ergebnis == "aus":
            flamme, glut = 0.0, max(0.0, 1 - (self.t - 0.75) * 4)
        labor.requisiten.append(("span", TYPEN["span"], M, flamme, f, glut))
        return self.t > 3.1


class Wegfliegen(Ablauf):
    """Stopfen fliegt durch Überdruck heraus."""

    def __init__(self, g, labor):
        super().__init__(g)
        self.g = g
        self.M = g.matrix()
        labor.loesen(g)
        self.v = np.array([labor.z.normal(0, 12), 170.0, 10 + abs(labor.z.normal(0, 8))])
        g.hand = self.M
        for _ in range(10):
            labor.partikel.neu("dampf", self.M[:3, 3], labor.z.normal(0, 10, 3) + [0, 40, 0], 0.5, 1.5, (1, 1, 1), 0.25)

    def schritt(self, labor, dt, tempo):
        self.t += dt
        self.v[1] -= G * 0.5 * dt
        M = self.M.copy()
        M[:3, 3] += self.v * dt
        M[:3, :3] = drehe("z", 9 * dt)[:3, :3] @ M[:3, :3]
        self.M = self.g.hand = M
        return M[1, 3] < 1.5

    def ende(self, labor):
        self.g.hand = None
        self.g.x, self.g.z = labor.freier_platz(self.g.typ, float(self.M[0, 3]), float(self.M[2, 3]) + 4)


# ====================================================================== Handlungen für Oberfläche und Versuche
def zugabe(labor, ziel, schluessel, menge, konz=None):
    """Chemikalie mit passender Animation zugeben."""
    c = CHEMIKALIEN[schluessel]
    if c.art == "gas":
        labor.notiz(f"{c.name.replace(' (Gas)', '')} eingeleitet", f"{_zahl(menge)} ml", ziel, "zugabe")
        a = Einleiten(ziel, schluessel, menge)
        a.warten_auf = [b for b in labor.ablaeufe if ziel in b.beteiligt]
        labor.ablaeufe.append(a)
        return a
    if ziel.typ.key == "magnesia":
        p = chemikalie_portion(schluessel, 1.0 if c.art == "fest" else 2.0, konz)
        ionen = {}
        for k, x in p.items():
            f = FEST.get(k)
            for ion, z in (f.ionen.items() if f is not None else [(k, 1)]):
                if ion in FLAMMEN:
                    ionen[ion] = ionen.get(ion, 0) + x * z
        ziel.salz = ionen
        labor.notiz(f"{c.name} am Magnesiastäbchen", ", ".join(f"Flamme {FLAMMEN[i][1]}" for i in ionen) or "Dieses Salz färbt die Flamme nicht.", ziel)
        return None
    labor.notiz(f"{c.name} zugegeben", f"{_zahl(menge)} {'g' if c.art == 'fest' else 'ml'}" + (f", {_zahl(konz or c.vorgabe)} mol/l" if c.art == "loesung" else ""), ziel, "zugabe")
    if c.art == "fest" or c.art == "tropfen" or menge <= 3.0:
        a = Zugeben(ziel, schluessel, menge, konz)
    else:
        key = "flasche_s" if menge <= 32 else "flasche_m" if menge <= 110 else "flasche_l" if menge <= 300 else "flasche_x"
        f = Geraet(TYPEN[key], -1)
        f.inhalt.n = chemikalie_portion(schluessel, menge, konz)
        f.bild.stroem.pegel(f.typ.form.hoehe(menge))
        f.bild.stroem.fuellen(f.inhalt.farbe())
        f.etikett = (c.formel, c.name)
        m = ziel.mund()
        seite = -1.0 if m[0] > -30 else 1.0
        a = Giessen(f, ziel, menge * 2, True, verschiebe(m[0] + seite * 13, m[1] + 2.0, m[2] + 5))
    a.warten_auf = [b for b in labor.ablaeufe if ziel in b.beteiligt]
    labor.ablaeufe.append(a)
    return a


def umfuellen(labor, quelle, ziel, ml):
    a = Giessen(quelle, ziel, ml)
    a.warten_auf = [b for b in labor.ablaeufe if ziel in b.beteiligt or quelle in b.beteiligt]
    labor.notiz("Umgefüllt", f"{_zahl(ml)} ml von {quelle.name} in {ziel.name}", quelle, "zugabe")
    labor.ablaeufe.append(a)
    return a


def _zahl(x):
    s = f"{x:.3g}" if x < 1000 else f"{x:.0f}"
    return s.replace(".", ",")
