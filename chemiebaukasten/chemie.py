"""Chemie eines Gefäßinhalts: pH-Wert, Lösen und Fällen, Redoxreaktionen, Gase, Wärme, Sieden.

Der Inhalt ist gut durchmischt gerechnet (eine Zusammensetzung je Gefäß), die sichtbaren Schlieren kommen aus stroemung.py.
H⁺ und OH⁻ werden nicht einzeln geführt: Sie ergeben sich aus der Ladungsbilanz aller anderen Teilchen."""
from __future__ import annotations

import math
from dataclasses import dataclass

from .stoffe import FEST, HYDROXO, INDIKATOREN, SCHWACH, TEILCHEN

KW = 1e-14
GASVOL = 24465.0                          # ml je mol bei 25 °C
RAUM = 22.0                               # Raumtemperatur in °C
LADUNG = {k: t.ladung for k, t in TEILCHEN.items() if t.ladung and k not in SCHWACH and k not in HYDROXO}
# Flüssigkeiten mit ml je mol; weitere.py und formel.py ergänzen die Tabellen
FLUESSIG = {"H2O", "EtOH", "Glyc", "H2SO4", "Oel", "Bzn"}
OBEN = {"Oel": 880.0 / 0.92, "Bzn": 100.2 / 0.684}   # schwimmen auf dem Wasser
UNTEN = {}                                # sinken unter das Wasser, zum Beispiel Chloroform
SIEDE = {}                                # Siedepunkt °C und Verdampfungswärme J/mol, soweit nicht einzeln gerechnet
MISCHBAR = {"H2O": 18.07, "EtOH": 58.4, "Glyc": 73.1, "H2SO4": 53.3}   # ml je mol
WAERME = {"H2O": 75.3, "EtOH": 112.0, "Glyc": 221.0, "H2SO4": 139.0, "Oel": 1750.0, "Bzn": 225.0}   # J je mol und K
# Namen der protonierten Formen schwacher Säuren nach Zahl der H⁺
FORMEN = {"CO3": {1: "HCO3", 2: "CO2"}, "NH3": {1: "NH4"}, "Ac": {1: "HAc"}, "SO3": {1: "HSO3", 2: "H2SO3"}, "S2": {1: "HS", 2: "H2S"},
          "ClO": {1: "HClO"}, "Nit": {1: "HNO2"}, "CrO4": {1: "HCrO4"}, "Benz": {1: "BenzH"}}
LN10 = math.log(10)
WASSER_FARBE = (0.0022, 0.0007, 0.0003)

# Protonierungskonstanten der schwachen Säuren als [(Zahl H, lg β)]
_PROT = {}
for _k, (_z, _pk) in SCHWACH.items():
    _s, _l = 0.0, []
    for _j, _p in enumerate(reversed(_pk), 1):
        _s += _p
        _l.append((_j, _s))
    _PROT[_k] = (_z, _l)


@dataclass
class Spezies:
    """Ergebnis der Gleichgewichtsrechnung, Konzentrationen in mol/l."""
    ph: float
    H: float
    OH: float
    frei: dict                            # freie Konzentrationen
    oh_geb: float = 0.0                   # an Metall-Ionen gebundenes OH⁻ in mol/l
    cu_nh3: float = 0.0                   # Anteil des Kupfers im Tetraammin-Komplex


def _exp10(x):
    return math.exp(LN10 * x) if x > -300 else 0.0


def dampfdruck(stoff, t):
    """Dampfdruck in mmHg (Antoine)."""
    if stoff == "EtOH":
        return 10 ** (8.20417 - 1642.89 / (230.3 + t))
    return 10 ** (8.07131 - 1730.63 / (233.426 + t))


def dampf_gleichgewicht(xe, t):
    """Teildrücke (Ethanol, Wasser) über der Mischung mit Ethanol-Anteil xe, mit Van-Laar-Aktivitäten."""
    xw = 1 - xe
    a, b = 1.6798, 0.9227
    if xe <= 0:
        return 0.0, dampfdruck("H2O", t)
    if xw <= 0:
        return dampfdruck("EtOH", t), 0.0
    ge = math.exp(a / (1 + a * xe / (b * xw)) ** 2)
    gw = math.exp(b / (1 + b * xw / (a * xe)) ** 2)
    return xe * ge * dampfdruck("EtOH", t), xw * gw * dampfdruck("H2O", t)


def siedepunkt(xe, druck=760.0):
    lo, hi = 60.0, 130.0
    for _ in range(26):
        m = 0.5 * (lo + hi)
        if sum(dampf_gleichgewicht(xe, m)) > druck:
            hi = m
        else:
            lo = m
    return 0.5 * (lo + hi)


def _interp(tab, x):
    if x <= tab[0][0]:
        return tab[0][1]
    for (x0, a), (x1, b) in zip(tab, tab[1:]):
        if x <= x1:
            f = (x - x0) / (x1 - x0)
            return tuple(p + (q - p) * f for p, q in zip(a, b))
    return tab[-1][1]


def loeslichkeit(f, t):
    """Löslichkeit in mol/l bei t °C aus den Angaben für 20 und 100 °C."""
    g = f.s20 * (f.s100 / f.s20) ** ((min(max(t, 0.0), 110.0) - 20) / 80)
    return g * 10 / f.M


class Inhalt:
    """Alles, was in einem Gefäß ist."""

    def __init__(self, t=RAUM, huelle=60.0):
        self.n = {}                       # mol je Teilchen und Feststoff, Indikatoren in ml Tropflösung
        self.t = t
        self.huelle = huelle              # Wärmekapazität des Gefäßes in J/K
        self.ruehren = 0.0                # 0..1
        self.schwebe = 0.0                # Anteil des feinen Feststoffs, der gerade aufgewirbelt ist
        self.emulsion = 0.0               # Öl fein verteilt, 0..1
        self.nh3_geb = 0.0                # an Kupfer/Silber gebundenes Ammoniak in mol
        self.kopf = {}                    # Gase über dem Inhalt (Anteile), setzt die Laborwelt
        self.luftraum = 200.0             # ml Gasraum
        self.offen = True
        self.brand = {}                   # laufende trockene Reaktionen: Schlüssel -> Fortschritt
        self.feuer = 0.0                  # brennende Flüssigkeit, 0..1
        self.glut = 0.0                   # glühender Feststoff, 0..1
        self.lohe = None                  # sichtbare Flamme: [Höhe, Luft, (r, g, b, a), Stärke]
        self.ereignisse = []              # (Art, Stärke, Angaben) für die Laborwelt
        self.uhr = {}                     # Verzögerungen einzelner Reaktionen
        self.dunst = {}                   # Gas von der Oberfläche in ml, ohne Blasen
        self.flaeche = 20.0               # Flüssigkeitsoberfläche in cm²
        self.gasflamme = None             # Gas, das an der Öffnung brennt
        self.halt = False                 # gesperrte Mischung: Feuer und trockene Reaktionen ruhen
        self.auf_wasser = {}              # brennende Alkalimetalle: Stoff -> Flammenstärke
        self.gas = {}                     # seit dem letzten Abholen entstandenes Gas in ml
        self.dampf = {}                   # verdampft, in mol
        self.aktiv = {}                   # laufende Vorgänge: Schlüssel -> Stärke 0..1
        self.gemeldet = set()
        self.meldungen = []
        self.leuchten = 0.0               # Lichtstärke der Chemolumineszenz
        self.brennt = 0.0                 # Magnesium brennt
        self.spiegel = 0.0                # Silberspiegel an der Wand, 0..1
        self.siedet = 0.0
        self.garten = False               # Wasserglas: Kristalle bilden Röhren statt sich zu lösen
        self.boeden = 1                   # Trennstufen beim Destillieren
        self.t_dampf = t                  # Temperatur des aufsteigenden Dampfs
        self.auskristallisiert = {}       # aus der Lösung gewachsene Kristalle in mol
        self.belag = {}                   # Überzug auf Metallstücken: {'Fe_s': ('Cu', mol)}
        self.zuletzt_fest = None
        self._sp = None
        self._alt = None

    # ------------------------------------------------------------------ Grundgrößen
    def __getitem__(self, k):
        return self.n.get(k, 0.0)

    def add(self, k, x):
        v = self.n.get(k, 0.0) + x
        if v <= 1e-13:
            self.n.pop(k, None)
        else:
            self.n[k] = v
        self._sp = None

    def v_wasser(self):
        """Volumen der wässrigen Phase in ml (gelöste Salze zählen grob mit)."""
        v = geloest = 0.0
        for k, x in self.n.items():
            m = MISCHBAR.get(k)
            if m is not None:
                v += x * m
            elif k in TEILCHEN and k not in FLUESSIG:
                geloest += x
        return v + 12.0 * geloest if v >= 1e-6 else 0.0

    def _nadeln(self, k):
        """Durchwachsene Kristallmasse (Taschenwärmer): wird als Nadeln gezeigt, nicht als Pulver."""
        return k == "NaAc" and self.auskristallisiert.get(k, 0.0) > 1e-4

    def v_oel(self):
        """Volumen der Schicht über dem Wasser in ml."""
        return sum(x * OBEN[k] for k, x in self.n.items() if k in OBEN)

    def v_schwer(self):
        """Volumen der Schicht unter dem Wasser in ml."""
        return sum(x * UNTEN[k] for k, x in self.n.items() if k in UNTEN) if UNTEN else 0.0

    def trocken_loesung(self):
        """Fast kein Wasser in der Flüssigkeit (konzentrierte Schwefelsäure, Glycerin, Alkohol): Salze lösen sich darin nicht."""
        rest = sum(x * (110.0 if k == "H2SO4" else MISCHBAR[k]) for k, x in self.n.items() if k in MISCHBAR and k != "H2O")
        return rest > 0 and rest > 1.9 * self["H2O"] * 18.07

    def v_fest_fein(self):
        """Schüttvolumen von Pulver und Niederschlag in ml."""
        v = 0.0
        for k, x in self.n.items():
            f = FEST.get(k)
            if f is not None and f.form != "stueck" and not self._nadeln(k):
                v += x * f.M / f.dichte * (5.0 if f.form == "niederschlag" else 1.7)
        return v

    def v_stuecke(self):
        return sum(x * FEST[k].M / FEST[k].dichte for k, x in self.n.items() if k in FEST and FEST[k].form == "stueck")

    def volumen(self):
        """Flüssigkeit in ml."""
        return self.v_wasser() + self.v_oel() + self.v_schwer()

    def masse(self):
        m = 0.0
        for k, x in self.n.items():
            if k in TEILCHEN:
                m += x * TEILCHEN[k].M
            elif k in FEST:
                m += x * FEST[k].M
        return m

    def c(self, k):
        v = self.v_wasser()
        return self.n.get(k, 0.0) / v * 1000 if v > 0.05 else 0.0

    def kapazitaet(self):
        """Wärmekapazität in J/K."""
        c = self.huelle
        for k, x in self.n.items():
            if k in WAERME:
                c += x * WAERME[k]
            elif k in FEST:
                c += x * FEST[k].M * (2.1 if k == "Eis" else 0.8)
        return max(c, 4.0)

    def leer(self):
        return not any(x > 1e-9 for x in self.n.values())

    # ------------------------------------------------------------------ Gleichgewicht in der Lösung
    def spezies(self):
        if self._sp is not None:
            return self._sp
        v = self.v_wasser() / 1000
        if v < 5e-5:
            self._sp = Spezies(7.0, 1e-7, 1e-7, {})
            return self._sp
        n = self.n
        fest = sum(n[k] * z for k, z in LADUNG.items() if k in n) / v
        schwach = []
        for k, (z, prot) in _PROT.items():
            if k in n:
                m = n[k] - (self.nh3_geb if k == "NH3" else 0.0)
                if m > 0:
                    schwach.append((k, m / v, z, prot))
        metalle = [(k, n[k] / v, z, b) for k, (z, b) in HYDROXO.items() if k in n]

        def rest(ph):
            h = _exp10(-ph)
            oh = KW / h
            s = fest + h - oh
            for _k, m, z, prot in schwach:
                su, sq = 1.0, 0.0
                for j, lg in prot:
                    b = _exp10(lg - j * ph)
                    su += b
                    sq += j * b
                s += m * (z + sq / su)
            loh = ph - 14.0
            for _k, m, z, bet in metalle:
                su, sq = 1.0, 0.0
                for j, lg in bet:
                    b = _exp10(lg + j * loh)
                    su += b
                    sq += j * b
                s += m * (z - sq / su)
            return s

        lo, hi = -1.2, 15.2
        if self._alt is not None:                        # Startwert vom letzten Mal: spart Schritte
            a, b = max(lo, self._alt - 0.15), min(hi, self._alt + 0.15)
            if rest(a) > 0 > rest(b):
                lo, hi = a, b
        for _ in range(40):
            m = 0.5 * (lo + hi)
            if rest(m) > 0:
                lo = m
            else:
                hi = m
            if hi - lo < 1e-5:
                break
        ph = 0.5 * (lo + hi)
        self._alt = ph
        h, oh = _exp10(-ph), KW * _exp10(ph)
        frei = {k: x / v for k, x in n.items() if k in TEILCHEN}
        for k, m, z, prot in schwach:
            su = 1.0 + sum(_exp10(lg - j * ph) for j, lg in prot)
            frei[k] = m / su                             # ganz deprotonierte Form
            for j, name in FORMEN.get(k, {}).items():
                frei[name] = m * _exp10(prot[j - 1][1] - j * ph) / su
        sp = Spezies(ph, h, oh, frei)
        for k, m, z, bet in metalle:
            b = [(j, _exp10(lg + j * (ph - 14.0))) for j, lg in bet]
            su = 1.0 + sum(x for _j, x in b)
            frei[k] = m / su
            sp.oh_geb += m * sum(j * x for j, x in b) / su
        # Ammin-Komplexe: Kupfer (4 NH3) und Silber (2 NH3)
        if "NH3" in frei and ("Cu" in n or "Ag" in n):
            nh = frei["NH3"]
            cu, ag = n.get("Cu", 0.0) / v, n.get("Ag", 0.0) / v
            geb = self.nh3_geb / v
            f_basisch = frei["NH3"] / max((n["NH3"] - self.nh3_geb) / v, 1e-30)
            ges = (nh + geb * 1.0)
            lo, hi = 0.0, ges
            for _ in range(36):
                x = 0.5 * (lo + hi)                      # freies NH3
                bc, ba = 1.1e12 * x ** 4 + 1.9e4 * x, 1.7e7 * x * x
                if x + 4 * cu * bc / (1 + bc) + 2 * ag * ba / (1 + ba) > ges:
                    hi = x
                else:
                    lo = x
            bc, ba = 1.1e12 * lo ** 4 + 1.9e4 * lo, 1.7e7 * lo * lo
            if cu:
                sp.cu_nh3 = bc / (1 + bc)
                frei["Cu"] = frei["Cu"] / (1 + bc)
            if ag:
                frei["Ag"] = frei["Ag"] / (1 + ba)
            neu = min(4 * cu * bc / (1 + bc) + 2 * ag * ba / (1 + ba), ges) * v
            frei["NH3"] = lo
            if f_basisch < 0.02:
                neu = 0.0
            self.nh3_geb += (neu - self.nh3_geb) * 0.5   # gedämpft, wirkt ab dem nächsten Schritt
        elif "NH3" not in n:
            self.nh3_geb = 0.0
        self._sp = sp
        return sp

    def ph(self):
        return self.spezies().ph

    def wasserstoffionen(self):
        """(n H⁺, n OH⁻) in mol."""
        sp, v = self.spezies(), self.v_wasser() / 1000
        return (sp.H * v, sp.OH * v) if v > 5e-5 else (0.0, 0.0)

    # ------------------------------------------------------------------ Mischen und Teilen
    def zugeben(self, portion, t=RAUM):
        """Mischt eine Portion (dict in mol) hinzu, mit Mischungstemperatur und Neutralisationswärme."""
        if isinstance(portion, Inhalt):
            t, portion = portion.t, portion.n
        p = Inhalt(t, 0.0)
        p.n = {k: x for k, x in portion.items() if x > 0}
        if not p.n:
            return 0.0
        reaktionen.vor_zugabe(self, p)
        h1, o1 = self.wasserstoffionen()
        h2, o2 = p.wasserstoffionen()
        (s1, b1), (s2, b2) = self._puffer(), p._puffer()
        fein = {k for k in p.n if k in FEST and FEST[k].form != "stueck"}
        if fein:
            alt, neu = self.v_fest_fein(), p.v_fest_fein()
            neu_schwebe = 0.75 if self.volumen() + p.volumen() > 3 else 0.0
            self.schwebe = (self.schwebe * alt + neu_schwebe * neu) / max(alt + neu, 1e-12)
        ca, cb = self.kapazitaet(), max(p.kapazitaet() if p.n else 0.0, 1e-9)
        self.t = (self.t * ca + t * cb) / (ca + cb)
        for k, x in p.n.items():
            self.add(k, x)
        h3, o3 = self.wasserstoffionen()
        umsatz = max(h1 + h2 - h3, o1 + o2 - o3, 0.0) if min(h1 + h2, 1) * min(o1 + o2, 1) > 0 else 0.0
        umsatz = min(umsatz, h1 + h2 + s1 + s2, o1 + o2 + b1 + b2)
        if umsatz > 1e-6:
            self.t += umsatz * 57300 / self.kapazitaet()
            if umsatz > 6e-7:
                self.melde("neutral", 1.0, "H⁺ + OH⁻ → H₂O", "Säure und Lauge neutralisieren sich, dabei wird Wärme frei.")
        return umsatz

    def _puffer(self):
        """(gebundene Säure, schwache Base) in mol."""
        sp, v = self.spezies(), self.v_wasser() / 1000
        if v < 5e-5:
            return 0.0, 0.0
        saeure = sum(max(self[k] - sp.frei.get(k, 0.0) * v, 0.0) for k in ("Ac", "Cit", "CO3", "SO4"))
        return saeure, sum(sp.frei.get(k, 0.0) for k in ("CO3", "NH3", "SiO3")) * v

    def entnehmen(self, ml, von="oben", feststoff=1.0):
        """Nimmt ml Flüssigkeit heraus. von: 'oben' (Gießen: Öl zuerst) oder 'unten' (Hahn: Wasser zuerst).
        feststoff: Anteil des aufgewirbelten Feststoffs, der mitkommt."""
        p = Inhalt(self.t, 0.0)
        vw, vo, vs = self.v_wasser(), self.v_oel(), self.v_schwer()
        ges = vw + vo + vs
        if ml <= 0 or ges <= 0:
            return p
        ml = min(ml, ges)
        if self.emulsion > 0.4:
            no, nw, ns = ml * vo / ges, ml * vw / ges, ml * vs / ges
        elif von == "oben":
            no = min(ml, vo)
            nw = min(ml - no, vw)
            ns = ml - no - nw
        elif von == "wasser":                             # Rohrspitze steckt in der wässrigen Schicht
            nw = min(ml, vw)
            no = min(ml - nw, vo)
            ns = ml - nw - no
        else:
            ns = min(ml, vs)
            nw = min(ml - ns, vw)
            no = ml - ns - nw
        fw = nw / vw if vw > 0 else 0.0
        fo = no / vo if vo > 0 else 0.0
        fs = ns / vs if vs > 0 else 0.0
        for k in list(self.n):
            if k in OBEN:
                f = fo
            elif k in UNTEN:
                f = fs
            elif k in FEST:
                f = (fw if vw > 0 else max(fo, fs)) * self.schwebe * feststoff if FEST[k].form != "stueck" else 0.0
            else:
                f = fw if vw > 0 else max(fo, fs)
            if f > 0:
                x = self.n[k] * min(f, 1.0)
                p.add(k, x)
                self.add(k, -x)
        g = self.nh3_geb * fw
        self.nh3_geb -= g
        p.nh3_geb = g
        p.schwebe = 1.0
        return p

    def melde(self, schluessel, staerke, gleichung="", text=""):
        """Vorgang als aktiv markieren, beim ersten Mal eine Meldung für das Laborjournal ablegen."""
        self.aktiv[schluessel] = max(self.aktiv.get(schluessel, 0.0), min(1.0, staerke))
        if schluessel not in self.gemeldet and gleichung and staerke > 0.02:
            self.gemeldet.add(schluessel)
            self.meldungen.append((schluessel, gleichung, text))

    def gas_frei(self, art, mol):
        self.gas[art] = self.gas.get(art, 0.0) + mol * GASVOL

    def waerme(self, joule):
        self.t += joule / self.kapazitaet()

    # ------------------------------------------------------------------ Farbe
    def farbe(self):
        """Absorption der wässrigen Phase je cm (rot, grün, blau)."""
        v = self.v_wasser()
        if v < 0.05:
            return (0.0, 0.0, 0.0)
        sp = self.spezies()
        a = list(WASSER_FARBE)

        def plus(e, c):
            for i in range(3):
                a[i] += e[i] * c
        cl, t = self.c("Cl"), self.t
        zieht = sum(self._ausgeschuettelt())
        for k in self.n:
            tl = TEILCHEN.get(k)
            if tl is None or not any(tl.farbe):
                continue
            c = self.n[k] / v * 1000
            if k in ("I2", "Br2"):
                c *= 1 - zieht
            if k == "CrO4":                               # gelbes Chromat <-> oranges Dichromat
                h = sp.frei.get("HCrO4", 0.0)
                plus((0.2, 120.0, 900.0), h)
                c = max(c - h, 0.0)
            elif k == "Cu" and sp.cu_nh3 > 0:
                plus((36.0, 17.0, 1.6), c * sp.cu_nh3)
                c *= 1 - sp.cu_nh3
            elif k == "Co":
                x = math.exp(0.085 * (t - 62)) * (cl / 1.6) ** 3     # rosa Aquakomplex <-> blauer Chlorokomplex
                b = x / (1 + x)
                plus((48.0, 17.0, 1.2), c * b)
                c *= 1 - b
            elif k == "Fe3" and self["SCN"] > 0:
                f, s, kk = c, self.c("SCN"), 140.0
                q = f + s + 1 / kk
                kpx = 0.5 * (q - math.sqrt(max(q * q - 4 * f * s, 0.0)))
                plus((110.0, 2100.0, 2600.0), kpx)
            elif k == "I2" and self["Staerke"] > 1e-9 and t < 68:
                f = min(1.0, (68 - t) / 14)
                plus((7500.0, 6300.0, 3300.0), min(c, self.c("Staerke") * 3) * f)
            plus(tl.farbe, c)
        for k, (_n, tab) in INDIKATOREN.items():
            if k in self.n:
                plus(_interp(tab, sp.ph), self.n[k] / v * 50)
        return tuple(a)

    def _ausgeschuettelt(self):
        """Anteile von Iod und Brom, die in der oberen und in der unteren unpolaren Schicht stecken."""
        vo, vu = self.v_oel() - self["Oel"] * OBEN["Oel"], self.v_schwer()
        if vo + vu <= 0:
            return 0.0, 0.0
        w = self.v_wasser()
        f = min(1.0, self.emulsion + self.ruehren + self.uhr.get("ausschuetteln", 0.0)) if w > 0.05 else 1.0
        ges = 90 * (vo + vu) + max(w, 0.1)
        return f * 90 * vo / ges, f * 90 * vu / ges

    def _schichtfarbe(self, schicht, v, zieht):
        a = [0.001, 0.001, 0.002]
        for k, x in self.n.items():
            if k in schicht:                              # eigene Farbe der Flüssigkeit
                e, c = TEILCHEN[k].farbe if k != "Oel" else (0.0191, 0.0717, 0.593), x / v * 1000
                for i in range(3):
                    a[i] += e[i] * c
        for k, e in (("I2", (300.0, 900.0, 160.0)), ("Br2", (2.0, 45.0, 210.0))):
            c = self[k] * zieht / v * 1000
            for i in range(3):
                a[i] += e[i] * c * 0.10
        return tuple(a)

    def oelfarbe(self):
        """Absorption der oberen Schicht je cm."""
        v = self.v_oel()
        return self._schichtfarbe(OBEN, v, self._ausgeschuettelt()[0]) if v > 0 else (0.0, 0.0, 0.0)

    def schwerfarbe(self):
        """Absorption der unteren Schicht je cm."""
        v = self.v_schwer()
        return self._schichtfarbe(UNTEN, v, self._ausgeschuettelt()[1]) if v > 0 else (0.0, 0.0, 0.0)

    def gussfarbe(self):
        """Absorption der Schicht mit dem größten Volumen, für Strahl, Tropfen und Pfütze."""
        vw, vo, vs = self.v_wasser(), self.v_oel(), self.v_schwer()
        return self.farbe() if vw >= max(vo, vs) else self.oelfarbe() if vo >= vs else self.schwerfarbe()

    def trueb(self):
        """(Farbe des feinen Feststoffs, g je ml aufgewirbelt, g gesamt)."""
        g, f = 0.0, [0.0, 0.0, 0.0]
        w = 0.0
        for k, x in self.n.items():
            s = FEST.get(k)
            if s is None or s.form == "stueck" or self._nadeln(k):
                continue
            m = x * s.M
            g += m
            deck = m * (6.0 if s.form == "niederschlag" else 1.0) * (3.0 if sum(s.farbe) < 0.9 else 1.0)
            w += deck
            for i in range(3):
                f[i] += deck * s.farbe[i]
        if g <= 0:
            return (0.9, 0.9, 0.9), 0.0, 0.0
        v = max(self.v_wasser(), 0.5)
        return tuple(x / w for x in f), g * self.schwebe / v, g

    # ------------------------------------------------------------------ Zeitschritt
    def schritt(self, dt, sauerstoff=1.0):
        """Rechnet dt Sekunden weiter. sauerstoff: Zutritt von Luftsauerstoff (Schütteln erhöht ihn)."""
        for k in list(self.aktiv):
            self.aktiv[k] -= dt * 0.7
            if self.aktiv[k] <= 0:
                del self.aktiv[k]
        self.leuchten *= math.exp(-dt / 1.5)
        self.brennt = max(0.0, self.brennt - dt * 0.8)
        self.glut = max(0.0, self.glut - dt * 0.35)
        if self.lohe is not None:
            self.lohe[3] -= dt * 1.6
            if self.lohe[3] <= 0:
                self.lohe = None
        if not self.n:
            if self.kopf:                                 # leeres Gefäß, aber Gase darin
                reaktionen.gasraum(self, dt)
            return
        v = self.v_wasser()
        self.garten = v > 5 and self.n.get("SiO3", 0.0) / v > 1.5e-4
        if v > 0.05:
            self._loesen_und_faellen(dt)
            self._reaktionen(dt, sauerstoff)
            reaktionen.nass(self, dt)
            self._entgasen(dt)
        reaktionen.gasraum(self, dt)
        reaktionen.trocken(self, dt)
        reaktionen.feuer(self, dt)
        self._trocken(dt)
        self._eis(dt)
        self._absetzen(dt)
        if self.emulsion > 0:
            self.emulsion = max(0.0, self.emulsion - dt * (0.004 if self["Tensid"] > 1e-4 else 0.05 if self["Oel"] > 0 else 0.14))

    def _iap(self, f, sp):
        p = 1.0
        for k, z in f.ionen.items():
            c = sp.frei.get(k, 0.0)
            if f.oh < 0:
                c = sp.frei.get({"CO3": "HCO3", "NH3": "NH4", "CrO4": "HCrO4", "Benz": "BenzH"}.get(k, k), c)
            if c <= 0:
                return 0.0
            p *= c ** z
        if f.oh > 0:
            p *= sp.OH ** f.oh
        return p

    def _kl(self, k, f):
        t = min(self.t, 105.0)
        if f.pKL is not None:
            return _exp10(-(f.pKL + f.dpK * (t - 25) / 100))
        s = loeslichkeit(f, t)
        p = 1.0
        for z in f.ionen.values():
            p *= (z * s) ** z
        if f.oh > 0:
            p *= (f.oh * s) ** f.oh
        return p

    def _umsetzen(self, k, f, x):
        """x > 0: x mol lösen sich, x < 0: fallen aus."""
        self.add(k, -x)
        for i, z in f.ionen.items():
            self.add(i, z * x)
        self.add("H2O", f.wasser * x)

    def _loesen_und_faellen(self, dt):
        v = self.v_wasser() / 1000
        ruehr = 1 + 3 * self.ruehren
        if v < 3e-4 or self.trocken_loesung():           # fast trocken: hier entscheidet nur noch das Eindampfen
            return
        for k, f in FEST.items():
            if not f.ionen or (self.garten and f.oh > 0 and f.pKL is not None):
                continue
            ns = self.n.get(k, 0.0)
            if ns <= 0:
                if f.kf <= 0 or any(i not in self.n for i in f.ionen):
                    continue
            sp = self.spezies()
            iap, kl = self._iap(f, sp), self._kl(k, f)
            nu = sum(f.ionen.values()) + max(f.oh, 0)
            om = iap / kl
            if om > 1.0 and f.kf > 0 and (ns > 1e-7 or om ** (1 / nu) > max(f.keim, 2.0 if f.pKL else 1.0)):
                lim = min(self.n.get(i, 0.0) / z for i, z in f.ionen.items())
                if f.oh > 0:
                    lim = min(lim, ((sp.OH + sp.oh_geb) * v + 0.5 * min(self["NH3"] + self["CO3"], 1.0)) / f.oh)
                x = lim * (1 - om ** (-1 / nu)) * min(0.6, f.kf * dt)
                if f.keim > 50:
                    x *= min(1.0, 0.15 + ns / max(lim, 1e-9))
                n0 = dict(self.n)
                for _ in range(7):
                    self._umsetzen(k, f, -x)
                    if self._iap(f, self.spezies()) / kl >= 0.98 or x < 1e-12:
                        break
                    self.n = dict(n0)
                    self._sp = None
                    x *= 0.5
                if x <= 0:
                    continue
                self.waerme(x * f.dH * 1000)
                if f.s20 and f.form == "kristall":
                    self.auskristallisiert[k] = self.auskristallisiert.get(k, 0.0) + x
                if x / dt > 1e-7 * v * 1000 or x > 0.002 * lim:
                    self.melde(k, 0.3 + min(0.7, x / dt * 2000), f.gleichung or f"{f.name} ⇌ gelöst", f.text)
                alt = self.v_fest_fein()
                if alt > 0 and f.form != "stueck":
                    a = min(1.0, x / max(sum(m for s, m in self.n.items() if s in FEST and FEST[s].form != "stueck"), 1e-12))
                    self.schwebe += (1 - self.schwebe) * a
            elif om < 1.0 and ns > 0:
                antrieb = 1 - om ** (1 / nu)
                if antrieb < 1e-4:
                    continue
                r = f.k * ruehr * math.exp(0.025 * (self.t - 22)) * (0.4 if f.form == "stueck" else 1.0) * (0.03 if self.garten and f.form == "stueck" else 1.0)
                x = min(ns, r * dt * antrieb * max(ns, 6e-5 / max(f.M / 100, 0.5)))
                n0 = dict(self.n)
                for _ in range(16):
                    self._umsetzen(k, f, x)
                    if self._iap(f, self.spezies()) / kl <= 1.0 or x < 1e-13:
                        break
                    self.n = dict(n0)
                    self._sp = None
                    x *= 0.4
                self.waerme(-x * f.dH * 1000)
                if k in self.auskristallisiert:
                    self.auskristallisiert[k] = max(0.0, self.auskristallisiert[k] - x)
                if f.s20 and x / dt > 2e-6:
                    self.melde("loesen:" + k, 0.4, f"{f.formel} löst sich",
                               f"{f.name} löst sich" + (" und wärmt dabei auf." if f.dH < -12 else " und kühlt dabei ab." if f.dH > 12 else "."))

    def _umsatz(self, x, minus, plus, dH=0.0, grenze=0.5):
        """Reaktion um x mol voranbringen, höchstens den Anteil 'grenze' des knappsten Stoffs."""
        for k, z in minus.items():
            x = min(x, self.n.get(k, 0.0) * grenze / z)
        if x <= 1e-14:
            return 0.0
        for k, z in minus.items():
            self.add(k, -z * x)
        for k, z in plus.items():
            self.add(k, z * x)
        if dH:
            self.waerme(-dH * 1000 * x)
        return x

    def _reaktionen(self, dt, luft):
        n = self.n
        if self["H2SO4"] > 0.5 * self["H2O"]:            # konzentrierte Schwefelsäure: siehe reaktionen.py
            return
        v = self.v_wasser() / 1000
        heiss = math.exp(0.05 * (min(self.t, 105) - 25))
        ruehr = 1 + 2 * self.ruehren
        sp = self.spezies()
        nh = sp.H * v + 0.3 * sum(max(self[k] - sp.frei.get(k, 0) * v, 0) for k in ("Ac", "Cit", "SO4"))

        # Metalle in Säure
        for me, ion, k, name, dh, sym in (("Mg_s", "Mg", 0.55, "Magnesium", -467, "Mg"), ("Zn_s", "Zn", 0.010, "Zink", -153, "Zn"),
                                          ("Fe_s", "Fe2", 0.0018, "Eisen", -89, "Fe")):
            if me in n and sp.H > 2e-4 and not (self.c("NO3") > 0.3 and sp.H > 0.2):
                f = 1.0
                if me in self.belag:                     # Lokalelement: etwas Kupfer beschleunigt
                    f = 2.5
                x = k * (n[me] * 0.02) ** 0.67 * sp.H ** 0.8 * heiss * f * dt
                x = min(x, 0.3 * nh / 2)
                x = self._umsatz(x, {me: 1}, {ion: 1}, dh)
                if x > 0:
                    self.gas_frei("H2", x)
                    self.melde("h2:" + me, x / dt * 4e4, f"{sym} + 2 H⁺ → {sym}²⁺ + H₂↑",
                               f"{name} löst sich in der Säure, dabei steigen Wasserstoffblasen auf.")
        # Marmor in Säure
        if "Marmor" in n and sp.H > 1e-5:
            x = min(0.10 * (n["Marmor"] * 0.05) ** 0.67 * sp.H ** 0.7 * heiss * dt, 0.3 * nh / 2)
            x = self._umsatz(x, {"Marmor": 1}, {"Ca": 1, "CO3": 1}, -15)
            if x > 0:
                self.melde("marmor", x / dt * 4e4, "CaCO₃ + 2 H⁺ → Ca²⁺ + CO₂↑ + H₂O", "Kalk löst sich in der Säure und schäumt durch Kohlenstoffdioxid.")
        # Verdrängung edlerer Metalle
        for me, ion, z, edel, mz, prod, k, dh, gl, tx in (
                ("Fe_s", "Fe2", 1, "Cu", 1, "Cu", 0.020, -150, "Fe + Cu²⁺ → Fe²⁺ + Cu", "Kupfer scheidet sich rotbraun auf dem Eisen ab, Eisen geht in Lösung."),
                ("Zn_s", "Zn", 1, "Cu", 1, "Cu", 0.05, -218, "Zn + Cu²⁺ → Zn²⁺ + Cu", "Das unedlere Zink verdrängt Kupfer aus der Lösung."),
                ("Mg_s", "Mg", 1, "Cu", 1, "Cu", 0.20, -531, "Mg + Cu²⁺ → Mg²⁺ + Cu", "Magnesium verdrängt Kupfer sehr heftig."),
                ("Cu_s", "Cu", 1, "Ag", 2, "Ag", 0.045, -147, "Cu + 2 Ag⁺ → Cu²⁺ + 2 Ag", "Auf dem Kupfer wachsen Silberkristalle, die Lösung wird blau."),
                ("Zn_s", "Zn", 1, "Ag", 2, "Ag", 0.06, -365, "Zn + 2 Ag⁺ → Zn²⁺ + 2 Ag", "Zink verdrängt Silber."),
                ("Zn_s", "Zn", 1, "Pb", 1, "Pb", 0.03, -155, "Zn + Pb²⁺ → Zn²⁺ + Pb", "Auf dem Zink wächst ein Bleibaum."),
                ("Fe_s", "Fe2", 1, "Ag", 2, "Ag", 0.04, -300, "Fe + 2 Ag⁺ → Fe²⁺ + 2 Ag", "Eisen verdrängt Silber.")):
            if me in n and edel in n:
                c = sp.frei.get(edel, 0.0)
                x = self._umsatz(k * (n[me] * 0.02) ** 0.67 * c * heiss * ruehr * dt, {me: z, edel: mz}, {ion: z}, dh, 0.1)
                if x > 0:
                    alt = self.belag.get(me, (prod, 0.0))
                    self.belag[me] = (prod, alt[1] + x * mz)
                    self.melde(f"edel:{me}:{edel}", x / dt * 5e4 + 0.05, gl, tx)
        # Zerfall von Wasserstoffperoxid
        if "H2O2" in n:
            c = self.c("H2O2")
            kat = 0.9 * (self.c("I") + 1.2 * self.c("I2")) + (0.35 * min(self["MnO2"] / v * 1.2, 1.5) * ruehr if "MnO2" in n else 0) \
                + 0.12 * sp.frei.get("Fe3", 0.0) * 5 + 1.5e-6
            if self["I2"] > 0 and self["S2O3"] > 0:
                kat = min(kat, 0.002)
            x = self._umsatz(kat * c * v * heiss * dt / 2, {"H2O2": 2}, {"H2O": 2}, -196, 0.25)
            if x > 0:
                self.gas_frei("O2", x)
                if x / dt > 1e-6:
                    wer = "Iodid" if self.c("I") > 1e-3 else "Mangandioxid" if "MnO2" in n else "Eisen(III)"
                    self.melde("h2o2", x / dt * 3e3, "2 H₂O₂ → 2 H₂O + O₂↑",
                               f"{wer} zersetzt Wasserstoffperoxid katalytisch. Sauerstoff und viel Wärme werden frei.")
            # Iodid wird in saurer Lösung oxidiert (Ioduhr)
            if "I" in n and sp.H > 1e-6:
                k = (0.0115 + 0.6 * min(sp.H, 0.05)) * heiss ** 0.9
                x = self._umsatz(min(k * self.c("I") * c * v * dt, 0.3 * nh / 2), {"I": 2, "H2O2": 1}, {"I2": 1, "H2O": 2}, -280)
                if x > 0:
                    self.melde("iod", x / dt * 1e5, "2 I⁻ + H₂O₂ + 2 H⁺ → I₂ + 2 H₂O", "Wasserstoffperoxid oxidiert Iodid langsam zu Iod.")
        if "I2" in n and "S2O3" in n:
            x = self._umsatz(1.0, {"I2": 1, "S2O3": 2}, {"I": 2, "S4O6": 1}, -20, 0.97 if self["S2O3"] > 2 * self["I2"] else 0.9)
            if x > 0:
                self.melde("iodthio", x / dt * 1e5, "I₂ + 2 S₂O₃²⁻ → 2 I⁻ + S₄O₆²⁻", "Thiosulfat macht Iod sofort wieder zu farblosem Iodid.")
        if "I2" in n and self["Staerke"] > 1e-8 and self.t < 65:
            self.melde("staerke", 0.5, "I₂ + Stärke → blauer Einschluss", "Iod lagert sich in die Stärke ein: tiefblau. Beim Erhitzen verblasst die Farbe.")
        # Thiosulfat zerfällt in Säure
        if "S2O3" in n and sp.H > 2e-3:
            x = self._umsatz(0.045 * self.c("S2O3") * sp.H * heiss ** 1.3 * v * 2.2 * dt, {"S2O3": 1}, {"S": 1, "H2O": 1}, -5)
            if x > 0:
                self.gas_frei("SO2", x)
                self.schwebe = max(self.schwebe, min(1.0, self.schwebe + 0.5 * dt))
                self.melde("schwefel", x / dt * 1e5 + 0.05, FEST["S"].gleichung, FEST["S"].text)
        # Permanganat
        if "MnO4" in n and sp.H > 1e-3:
            if "Fe2" in n:
                x = self._umsatz(min(1.0, nh / 9), {"MnO4": 1, "Fe2": 5}, {"Mn": 1, "Fe3": 5, "H2O": 4}, -600, 0.6)
                if x > 0:
                    self.melde("mnfe", x / dt * 1e5, "MnO₄⁻ + 5 Fe²⁺ + 8 H⁺ → Mn²⁺ + 5 Fe³⁺ + 4 H₂O", "Eisen(II) entfärbt das Permanganat.")
            if "H2O2" in n:
                x = self._umsatz(min(1.0, nh / 7), {"MnO4": 2, "H2O2": 5}, {"Mn": 2, "H2O": 8}, -900, 0.12)
                if x > 0:
                    self.gas_frei("O2", 5 * x)
                    self.melde("mnh2o2", x / dt * 1e5, "2 MnO₄⁻ + 5 H₂O₂ + 6 H⁺ → 2 Mn²⁺ + 5 O₂↑ + 8 H₂O", "Das Violett verschwindet unter Sauerstoffentwicklung.")
        elif "MnO4" in n and "H2O2" in n:
            x = self._umsatz(1.0, {"MnO4": 2, "H2O2": 3}, {"MnO2": 2, "H2O": 2}, -500, 0.1)
            if x > 0:
                self.gas_frei("O2", 3 * x)
                self.melde("mno2", x / dt * 1e5, "2 MnO₄⁻ + 3 H₂O₂ → 2 MnO₂↓ + 3 O₂↑ + 2 H₂O + 2 OH⁻", "Ohne Säure entsteht brauner Braunstein, er zersetzt weiteres Peroxid.")
        # gelöster Sauerstoff
        o2max = 2.6e-4
        co = self["O2aq"] / v
        self.add("O2aq", (o2max - co) * v * min(1.0, dt * 0.0012 * luft))
        if "MBox" in n and "Glc" in n and sp.OH > 0.004:
            k = 0.20 * self.c("Glc") * min(sp.OH, 0.4) ** 0.5 * heiss * (0.0 if self["O2aq"] > 3 * self["MBox"] else 1.0)
            x = self._umsatz(k * n["MBox"] * dt * 3, {"MBox": 1}, {"MBred": 1})
            self.add("O2aq", -min(self["O2aq"], 0.05 * self.c("Glc") * heiss * v * dt * 4e-4 * 60))
            if x > 0:
                self.melde("mbred", 0.4, "Methylenblau + Glucose → Leukomethylenblau", "Traubenzucker entfärbt das Methylenblau. Schütteln bringt Sauerstoff und das Blau zurück.")
        if "MBred" in n and self["O2aq"] > 1e-9:
            x = self._umsatz(6 * dt * n["MBred"], {"MBred": 1, "O2aq": 0.5}, {"MBox": 1}, 0, 0.8)
            if x > 1e-10:
                self.melde("mbox", 0.4, "Leukomethylenblau + O₂ → Methylenblau", "Sauerstoff aus der Luft färbt die Lösung wieder blau.")
        if "FeOH2" in n:
            self._umsatz(0.0006 * luft * n["FeOH2"] * dt, {"FeOH2": 1}, {"FeOH3": 1})
        # Kupferhydroxid -> Kupferoxid
        if "CuOH2" in n and self.t > 62:
            x = self._umsatz(0.0025 * (self.t - 62) * n["CuOH2"] * dt, {"CuOH2": 1}, {"CuO": 1, "H2O": 1})
            if x > 0:
                self.melde("cuo", 0.6, FEST["CuO"].gleichung, FEST["CuO"].text)
        # Chemolumineszenz
        if "Luminol" in n and "H2O2" in n and sp.OH > 1e-3:
            kat = self.c("FeCN3") * 900 + sp.frei.get("Fe3", 0) * 200 + self.c("Cu") * 60
            if kat > 0:
                x = self._umsatz(min(kat, 1.2) * 0.028 * heiss * n["Luminol"] * dt, {"Luminol": 1, "H2O2": 2}, {"H2O": 2})
                self.leuchten = max(self.leuchten, min(1.0, x / dt / v * 9000))
                self.melde("luminol", 1.0, "Luminol + 2 H₂O₂ + 2 OH⁻ → 3-Aminophthalat²⁻ + N₂ + 4 H₂O + Licht",
                           "Chemolumineszenz: Die Energie der Reaktion wird als blaues Licht frei. Licht aus und staunen.")
        # Silberspiegel
        if "Ag" in n and "Glc" in n and sp.OH > 5e-5 and self["NH3"] > 0:
            x = self._umsatz(0.0022 * heiss ** 1.2 * n["Ag"] * dt, {"Ag": 2, "Glc": 1}, {}, 0)
            if x > 0:
                self.spiegel = min(1.0, self.spiegel + 2 * x / 1.2e-4)
                self.melde("spiegel", 0.6, "2 [Ag(NH₃)₂]⁺ + RCHO + 3 OH⁻ → 2 Ag↓ + RCOO⁻ + 4 NH₃ + 2 H₂O",
                           "Traubenzucker reduziert die Silber-Ionen: Metallisches Silber legt sich als Spiegel an die Glaswand.")
        # Silicatflocken (die Röhren im chemischen Garten wachsen in labor.py aus den Kristallen)
        if "SiO3" in n:
            for k in ("Cu", "Co", "Ni", "Fe3", "Fe2", "Ca", "Mg", "Ba", "Pb", "Zn", "Al", "Sr", "Mn", "Cr3", "Sn2", "Ag"):
                if k in n:
                    x = min(n[k], n["SiO3"])
                    x = self._umsatz(x * min(0.6, 2 * dt), {k: 1, "SiO3": 1}, {"MSilT" if self.garten else "MSil": 1}, 0, 0.9)
                    if x > 1e-9:
                        self.melde("silicat", 0.4, "M²⁺ + SiO₃²⁻ → MSiO₃↓", "Metall-Ionen bilden mit Wasserglas schwer lösliche Silicate.")

    def _entgasen(self, dt):
        v = self.v_wasser() / 1000
        if v < 5e-5:
            return
        if "CO3" in self.n:
            c = self.spezies().frei.get("CO2", 0.0)
            satt = max(0.034 * math.exp(-0.028 * (self.t - 25)), 0.002)
            if c > satt:
                x = min((c - satt) * v * min(0.7, dt * (2.2 + 2 * self.ruehren)), self["CO3"] * 0.7)
                self.add("CO3", -x)
                self.gas_frei("CO2", x)
                if x / dt > 1e-6:
                    self.melde("co2", x / dt * 3e3, "HCO₃⁻ + H⁺ → CO₂↑ + H₂O", "Kohlensäure zerfällt, Kohlenstoffdioxid entweicht.")
            else:
                self.add("CO3", -c * v * min(0.5, dt * 0.0004 * (1 + 4 * self.ruehren)))
        if "NH3" in self.n:
            c = self.spezies().frei.get("NH3", 0.0)
            warm = math.exp(0.05 * (self.t - 25))
            offen = max(0.0, 1 - self.kopf.get("NH3g", 0.0) / max(min(1.0, c / 40 * warm), 1e-9))
            x = min(c * v * dt * 1.5e-4 * warm * (1 + 0.5 * max(c - 4, 0)) * offen, 0.2 * self["NH3"])
            self.add("NH3", -x)
            self.dunst["NH3g"] = self.dunst.get("NH3g", 0.0) + x * GASVOL

    def gas_einleiten(self, art, ml):
        """Gas perlt durch die Flüssigkeit. Rückgabe: ml, die oben wieder herauskommen."""
        v = self.v_wasser() / 1000
        if v < 1e-3:
            return ml
        mol = ml / GASVOL
        if art == "CO2":
            sp = self.spezies()
            frei = 0.034 * v + max(0.0, sp.OH * v / 2 - 0)
            platz = max(0.0, frei - sp.frei.get("CO2", 0.0) * v)
            x = min(mol * 0.75, platz * 0.6)
            self.add("CO3", x)
            if x > 1e-9:
                self.melde("co2ein", 0.3, "CO₂ + H₂O ⇌ H₂CO₃", "Kohlenstoffdioxid löst sich und macht das Wasser schwach sauer.")
            return ml - x * GASVOL
        if art == "O2" or art == "Luft":
            self.add("O2aq", min(mol * 0.05, max(0.0, (1.2e-3 if art == "O2" else 2.6e-4) * v - self["O2aq"])))
        ein = reaktionen.GAS_LOESEN.get(art)
        if ein is not None:                               # gut lösliche oder reagierende Gase
            teile, anteil, satt, gl, tx = ein
            stoff = next(iter(teile))
            platz = max(0.0, satt * v - self[stoff] / teile[stoff]) if satt else mol
            x = min(mol * anteil, platz)
            for k, z in teile.items():
                self.add(k, z * x)
            if x > 1e-8:
                self.melde("ein:" + art, 0.4, gl, tx)
            return ml - x * GASVOL
        return ml

    def _trocken(self, dt):
        """Vorgänge ohne Flüssigkeit bei großer Hitze."""
        if "CuSO4w" in self.n and self["H2O"] > 1e-5 and self.t < 100 and self["H2SO4"] < 1e-5:
            self._umsatz(self["CuSO4w"] * min(0.8, 1.2 * dt) + 1e-6, {"H2O": 5, "CuSO4w": 1}, {"CuSO4H": 1}, -78, 0.9)
            self.melde("hydrat", 0.8, "CuSO₄ + 5 H₂O → CuSO₄·5H₂O", "Das weiße Kupfersulfat nimmt Wasser auf, wird blau und heiß. So weist man Wasser nach.")
        if self.volumen() > 0.4:
            return
        for k in ("CuSO4H", "CuSO4k"):
            if k in self.n and self.t > 95:
                x = self.n[k] * min(0.4, dt * 0.0022 * (self.t - 95) ** 0.8)
                x = self._umsatz(x, {k: 1}, {"CuSO4w": 1}, 0, 0.9)
                self.waerme(-x * 230000)
                self.dampf["H2O"] = self.dampf.get("H2O", 0) + 5 * x
                if x > 0:
                    self.melde("entwaessern", 0.7, FEST["CuSO4w"].gleichung, FEST["CuSO4w"].text)
        if "NaHCO3" in self.n and self.t > 110:
            x = self._umsatz(self.n["NaHCO3"] * min(0.3, dt * 0.0015 * (self.t - 110)), {"NaHCO3": 2}, {"Na2CO3": 1}, 0, 0.45)
            self.waerme(-x * 129000)
            self.dampf["H2O"] = self.dampf.get("H2O", 0) + x
            self.gas_frei("CO2", x)
            if x > 0:
                self.melde("natronzerfall", 0.6, "2 NaHCO₃ → Na₂CO₃ + H₂O↑ + CO₂↑", "Natron zersetzt sich beim Erhitzen, darum geht Kuchen auf.")
        for mg, r in (("Mg_s", 0.35), ("Mg_p", 1.4)):
            if mg in self.n and (self.t > 620 or self.brennt > 0):
                co2 = self.kopf.get("CO2", 0.0) > 0.5
                x = self._umsatz(max(self.n[mg] * r, 2e-4) * dt, {mg: 1}, {"MgO": 1} | ({"C_p": 0.5} if co2 else {}), 0, 1.0)
                if x > 0:
                    self.brennt = 1.0
                    self.t = max(self.t, min(self.t + x * 2.5e5 / self.kapazitaet(), 1100))
                    if co2:
                        self.melde("mgco2", 1.0, "2 Mg + CO₂ → 2 MgO + C", "Magnesium brennt sogar in Kohlenstoffdioxid weiter, dabei bleibt schwarzer Kohlenstoff zurück.")
                    else:
                        self.melde("mgbrennt", 1.0, FEST["MgO"].gleichung, FEST["MgO"].text)

    def _eis(self, dt):
        if "Eis" not in self.n or self.t <= 0.05:
            return
        q = (self.t - 0.0) * dt * (9 + 25 * self.ruehren + (30 if self.volumen() > 5 else 0)) * (self.n["Eis"] / 2.0) ** 0.67
        x = min(self.n["Eis"], q / 6010)
        self.add("Eis", -x)
        self.add("H2O", x)
        self.waerme(-x * (6010 + 75.3 * self.t))
        self.melde("eis", 0.4, "H₂O (fest) → H₂O (flüssig)", "Das Eis schmilzt und entzieht der Umgebung Wärme.")

    def _absetzen(self, dt):
        g, sink = 0.0, 0.0
        for k, x in self.n.items():
            f = FEST.get(k)
            if f is not None and f.form != "stueck":
                m = x * f.M
                g += m
                sink += m / f.sinkt
        if g <= 0:
            self.schwebe = 0.0
            return
        if self.volumen() < 0.5:
            self.schwebe = 0.0
            return
        sink /= g
        gas = min(1.0, sum(self.gas.values()) * 0.02 / max(dt, 1e-6) / 10)
        hoch = 1.6 * self.ruehren + 0.25 * gas + 0.5 * self.siedet
        self.schwebe += ((1 - self.schwebe) * hoch - self.schwebe * sink) * min(dt, 0.5)
        self.schwebe = min(1.0, max(0.0, self.schwebe))

    # ------------------------------------------------------------------ Wärme
    def heizen(self, watt, dt, kuehlung=0.35, umgebung=RAUM):
        """Wärmezufuhr und Verlust an die Luft, Verdunsten und Sieden. Dampf landet in self.dampf (mol)."""
        self.siedet = max(0.0, self.siedet - dt * 2)
        c = self.kapazitaet()
        v = self.volumen()
        verlust = kuehlung * (1 + 0.004 * max(self.t - 100, 0))
        self.t += (watt - verlust * (self.t - umgebung)) / c * dt
        nw, ne = self["H2O"], self["EtOH"]
        fluechtig = [k for k in self.n if k in SIEDE] if SIEDE else []
        if nw + ne < 1e-5 and self["Bzn"] <= 0 and not fluechtig:
            return
        xe = ne / max(nw + ne, 1e-9)
        if self["Bzn"] > 0 and self.t > 98:
            x = min(self["Bzn"], (self.t - 98) * c / 31700)
            self.add("Bzn", -x)
            self.waerme(-x * 31700)
            self.kopf["Bzng"] = min(0.6, self.kopf.get("Bzng", 0.0) + x * 24465 / max(self.luftraum, 50))
            self.siedet = max(self.siedet, 0.6)
            self.melde("sieden", 0.6, "flüssig → gasförmig", "Das Benzin siedet bei 98 °C und bildet leicht entzündlichen Dampf.")
        for k in fluechtig:                               # Lösungsmittel aus weitere.py
            tb, hv = SIEDE[k]
            if k in MISCHBAR and tb < 100:                # verdünnt siedet es höher
                tb += (100 - tb) * (1 - self[k] / sum(x for q, x in self.n.items() if q in MISCHBAR)) ** 2
            if self.t > tb:
                x = min(self[k], (self.t - tb) * self.kapazitaet() / hv)
                self.siedet = max(self.siedet, min(1.0, 0.25 + x / dt * 220))
                self.t_dampf = tb
                self.melde("sieden", 0.6, "flüssig → gasförmig", f"{TEILCHEN[k].name} siedet bei {tb:.0f} °C.")
            elif self.t > 28:                             # Verdunsten, Dampfdruck nach Clausius-Clapeyron
                p = 760 * math.exp(-hv / 8.314 * (1 / (self.t + 273.15) - 1 / (tb + 273.15)))
                x = min(self[k] * 0.2, 2.5e-7 * p * dt)
            else:
                continue
            self.add(k, -x)
            self.waerme(-x * hv)
            self.dampf[k] = self.dampf.get(k, 0.0) + x
            if k in MISCHBAR and self._fast_trocken():
                self._eintrocknen()
        nw, ne = self["H2O"], self["EtOH"]
        if self["H2SO4"] > 0.5 * nw:
            if self.t > 100 and nw > 0:                   # etwas Wasser entweicht aus der heißen Säure
                self._verdampfen(0.0, min(nw * 0.1, nw * 0.0004 * (self.t - 100) * dt))
            self.t = min(self.t, 335.0)
            return
        if self.t > 40 and v > 0:                        # Verdunsten
            pe, pw = dampf_gleichgewicht(xe, min(self.t, 105.0))
            r = 2.1e-8 * (1 + 3 * self.siedet) * dt * 12
            xw, xa = min(nw * 0.2, r * pw), min(ne * 0.2, r * pe)
            self._verdampfen(xa, xw)
        if nw + ne < 1e-5:
            return
        tb = self.siedetemperatur()
        if self.t > tb:
            q = (self.t - tb) * self.kapazitaet()
            ye, self.t_dampf = xe, tb
            for _ in range(self.boeden):                 # jede Stufe reichert das Leichtsiedende weiter an
                self.t_dampf = siedepunkt(ye) if _ else tb
                pe, pw = dampf_gleichgewicht(ye, self.t_dampf)
                ye = pe / (pe + pw)
            h = ye * 38600 + (1 - ye) * 40700
            mol = min(q / h, (nw + ne) * 0.5)
            self._verdampfen(min(ne, mol * ye), min(nw, mol * (1 - ye)))
            if nw + ne > 1e-3:
                if self.volumen() >= 0.3 and mol >= q / h * 0.999:   # sonst verdampft weniger, als Wärme da ist (heißes Öl)
                    self.t = tb
                self.t = max(tb, self.t)
                self.siedet = min(1.0, max(self.siedet, mol / dt * 220 + 0.25))
                self.melde("sieden", 0.6, "flüssig → gasförmig",
                           f"Die Flüssigkeit siedet bei {tb:.0f} °C, die Temperatur bleibt stehen, solange sie verdampft.")

    def siedetemperatur(self):
        nw, ne = self["H2O"], self["EtOH"]
        if self["H2SO4"] > 0.5 * nw:                      # konzentrierte Schwefelsäure siedet erst weit über 300 °C
            return 335.0 if self["H2SO4"] > 2 * nw else 180.0
        if self["Glyc"] > nw + ne:
            return 290.0 if self["Glyc"] > 6 * nw else 140.0
        if nw + ne < 1e-6:
            return 1e9
        xe = round(ne / (nw + ne), 4)
        if getattr(self, "_xb", None) != xe:
            self._xb, self._tb = xe, siedepunkt(xe)
        v = max(self.v_wasser() / 1000, 1e-5)            # Siedepunktserhöhung durch gelöste Salze
        geloest = sum(self.n[k] for k in self.n if k in TEILCHEN and TEILCHEN[k].ladung)
        return self._tb + min(0.512 * geloest / v, 12.0)

    def _verdampfen(self, ethanol, wasser):
        if ethanol > 0:
            self.add("EtOH", -ethanol)
            self.dampf["EtOH"] = self.dampf.get("EtOH", 0) + ethanol
        if wasser > 0:
            self.add("H2O", -wasser)
            self.dampf["H2O"] = self.dampf.get("H2O", 0) + wasser
        self.waerme(-(ethanol * 38600 + wasser * 40700))
        # Reste ohne Wasser auskristallisieren lassen
        if self._fast_trocken():
            self._eintrocknen()

    def _fast_trocken(self):
        return all(x < {"H2O": 2e-3, "EtOH": 1e-3}.get(k, 1e-4) for k, x in self.n.items() if k in MISCHBAR)

    def _eintrocknen(self):
        """Letzter Rest Wasser ist weg: gelöste Salze werden fest."""
        lauge = max(sum(x * TEILCHEN[k].ladung for k, x in self.n.items() if k in TEILCHEN), 0.0)   # was die Ionen nicht ausgleichen, ist OH⁻
        salze = [(k, f) for k, f in FEST.items() if f.ionen and f.kf > 0]
        # zuerst schwer lösliche und neutrale Salze, dann saure, zuletzt Hydroxide aus übriger Lauge
        for stufe in (lambda f: f.oh == 0, lambda f: f.oh < 0, lambda f: f.oh > 0):
            for k, f in salze:
                if stufe(f) and all(self.n.get(i, 0) > 0 for i in f.ionen):
                    x = min(self.n[i] / z for i, z in f.ionen.items())
                    if f.oh > 0 and f.pKL is None:
                        x = min(x, lauge / f.oh)
                    if x <= 0:
                        continue
                    self.add(k, x)
                    for i, z in f.ionen.items():
                        self.add(i, -z * x)
        for k in [k for k in self.n if k in TEILCHEN and (k not in FLUESSIG or k in ("H2O", "EtOH"))]:
            del self.n[k]
        self._sp = None

    # ------------------------------------------------------------------ Speichern
    def als_dict(self):
        return {"n": {k: float(f"{x:.6g}") for k, x in self.n.items()}, "t": round(self.t, 2), "schwebe": round(self.schwebe, 3),
                "spiegel": round(self.spiegel, 3), "feuer": round(self.feuer, 2), "brand": sorted(self.brand), "belag": {k: list(v) for k, v in self.belag.items()}, "gemeldet": sorted(self.gemeldet)}

    def aus_dict(self, d):
        self.n = {k: float(x) for k, x in d.get("n", {}).items() if (k in TEILCHEN or k in FEST or k in INDIKATOREN) and x > 0}
        self.t = float(d.get("t", RAUM))
        self.schwebe = float(d.get("schwebe", 0))
        self.spiegel = float(d.get("spiegel", 0))
        self.feuer = float(d.get("feuer", 0))
        self.brand = {str(k): 1.0 for k in d.get("brand", [])}
        self.belag = {k: (v[0], float(v[1])) for k, v in d.get("belag", {}).items()}
        self.gemeldet = set(d.get("gemeldet", []))
        self._sp = self._alt = None


from . import reaktionen  # noqa: E402  braucht Inhalt und die Konstanten von oben
