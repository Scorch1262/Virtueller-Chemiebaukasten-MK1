"""Allgemeine Reaktionslogik für frei kombinierte Stoffe.

chemie.py rechnet pH-Wert, Löslichkeit und die Reaktionen der geführten Versuche. Hier stehen die Regeln, die für beliebige
Mischungen gelten:
  - Redoxreaktionen in Lösung aus Halbreaktionen und Standardpotentialen (Gleichung und Umsatz ergeben sich daraus)
  - Metalle in Säuren, Laugen und Salzlösungen nach der Spannungsreihe, Alkalimetalle in Wasser
  - konzentrierte Schwefelsäure, Oxide in Säure und Lauge, Gase, die entweichen oder sich lösen
  - trockene Reaktionen: Verbrennung, Zersetzung, Metalle mit Schwefel, Iod, Chlor und Metalloxiden
  - brennende Flüssigkeiten und zündfähige Gasgemische
Geschwindigkeiten sind auf gute Sichtbarkeit eingestellt, nicht auf Messwerte. Was hier nicht steht, reagiert im Programm nicht;
beurteile() sagt dann warum. Gefährliche Mischungen, deren Reaktion absichtlich nicht nachgestellt wird, erkennt sperre(): Dazu gibt es
eine allgemeine Begründung und einen Warnhinweis, aber keine Produkte, Mengen oder Bedingungen."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .chemie import MISCHBAR, OBEN, SIEDE, UNTEN
from .stoffe import BRENNGAS, FEST, FLAMMEN, GASE, INDIKATOREN, TEILCHEN

GASVOL = 24465.0
F_KJ = 96.485                             # kJ je mol Elektronen und Volt


def _formel(k):
    return TEILCHEN[k].formel if k in TEILCHEN else FEST[k].formel


def _z(z, f):
    return (f"{z:g} ".replace(".", ",") if z != 1 else "") + f


def _seite(teile, gas=(), wasser=0, h=0, oh=0, pfeile=False):
    s = [_z(z, _formel(k) + ("↓" if pfeile and k in FEST and FEST[k].form == "niederschlag" else "")) for k, z in teile.items()]
    s += [_z(z, "H⁺") for z in (h,) if z > 0] + [_z(z, "OH⁻") for z in (oh,) if z > 0] + [_z(z, "H₂O") for z in (wasser,) if z > 0]
    s += [_z(z, GASE[k][1] + ("↑" if pfeile else "")) for k, z in dict(gas).items()]
    return " + ".join(s)


# ====================================================================== Halbreaktionen
@dataclass(frozen=True)
class Paar:
    """Redoxpaar, geschrieben als Reduktion: ox + h H⁺ + e e⁻ → red + w H₂O."""
    ox: dict
    red: dict
    e: int
    E: float
    h: int = 0
    w: int = 0
    gas_ox: dict = field(default_factory=dict)
    gas_red: dict = field(default_factory=dict)

    def potential(self, ph):
        return self.E - 0.0592 * self.h / self.e * min(max(ph, 0.0), 14.0)


P = Paar
PAARE = {
    "MnO4s": P({"MnO4": 1}, {"Mn": 1}, 5, 1.51, 8, 4), "MnO4n": P({"MnO4": 1}, {"MnO2": 1}, 3, 1.69, 4, 2),
    "CrO4": P({"CrO4": 1}, {"Cr3": 1}, 3, 1.38, 8, 4), "ClO": P({"ClO": 1}, {"Cl": 1}, 2, 1.71, 2, 1),
    "Cl2": P({"Cl2aq": 1}, {"Cl": 2}, 2, 1.36), "Br2": P({"Br2": 1}, {"Br": 2}, 2, 1.07), "I2": P({"I2": 1}, {"I": 2}, 2, 0.54),
    "Fe3": P({"Fe3": 1}, {"Fe2": 1}, 1, 0.77), "H2O2": P({"H2O2": 1}, {}, 2, 1.76, 2, 2), "MnO2": P({"MnO2": 1}, {"Mn": 1}, 2, 1.23, 4, 2),
    "NO3v": P({"NO3": 1}, {}, 3, 0.96, 4, 2, gas_red={"NO": 1}), "NO3k": P({"NO3": 1}, {}, 1, 0.80, 2, 1, gas_red={"NO2": 1}),
    "Nit": P({"Nit": 1}, {}, 1, 1.19, 2, 1, gas_red={"NO": 1}), "CuI": P({"Cu": 1, "I": 1}, {"CuI": 1}, 1, 0.86),
    "Sn4": P({"Sn4": 1}, {"Sn2": 1}, 2, 0.15), "FeCN3": P({"FeCN3": 1}, {"FeCN4": 1}, 1, 0.36),
    # nur als Reduktionsmittel
    "S2O3": P({"S4O6": 1}, {"S2O3": 2}, 2, 0.08), "SO3": P({"SO4": 1}, {"SO3": 1}, 2, -0.10, 2, 1), "S2": P({"S": 1}, {"S2": 1}, 2, -0.45),
    "O2": P({}, {"H2O2": 1}, 2, 0.70, 2, 0, gas_ox={"O2": 1}), "NO2": P({"NO3": 1}, {"Nit": 1}, 2, 0.84, 2, 1),
    "Oxalat": P({}, {"C2O4": 1}, 2, -0.49, gas_ox={"CO2": 2}), "EtOH": P({"Ac": 1}, {"EtOH": 1}, 4, 0.13, 5, 1), "Glc": P({"Glucs": 1}, {"Glc": 1}, 2, -0.05, 3, 1),
    "Asc": P({"Dha": 1}, {"Asc": 1}, 2, 0.08),
}
# Metall-Ion und Metall (Kürzel des Stücks -> Pulver, das sich abscheidet)
ABSCHEIDUNG = {"Ag": ("Ag_p", 1, 0.80), "Cu": ("Cu_p", 2, 0.34), "Pb": ("Pb_p", 2, -0.13), "Sn2": ("Sn_p", 2, -0.14), "Ni": ("Ni_p", 2, -0.26), "Co": ("Co_p", 2, -0.28)}
# Oxidationsmittel -> {Reduktionsmittel: Geschwindigkeit 1/s bei 25 °C}
OXIDATION = {
    "MnO4s": {"Asc": 4.0, "I2": 3.0, "Br2": 0.4, "Cl2": 0.25, "SO3": 5.0, "S2": 4.0, "Sn4": 5.0, "Oxalat": 0.012, "NO2": 2.0, "EtOH": 0.03, "S2O3": 2.0, "Glc": 0.04, "FeCN3": 2.0},
    "MnO4n": {"Asc": 2.0, "I2": 1.0, "SO3": 3.0, "S2": 4.0, "Sn4": 3.0, "NO2": 0.5, "EtOH": 0.008, "S2O3": 1.0, "Glc": 0.05, "MnO2": 0.8, "Fe3": 3.0},
    "CrO4": {"Asc": 1.5, "I2": 0.8, "Fe3": 4.0, "SO3": 3.0, "S2": 3.0, "Sn4": 4.0, "EtOH": 0.03, "O2": 1.2, "Oxalat": 0.006, "NO2": 0.4, "S2O3": 1.0, "Br2": 0.02, "Cl2": 0.02, "Glc": 0.02, "FeCN3": 1.0},
    "ClO": {"Asc": 3.0, "I2": 4.0, "Br2": 0.4, "Fe3": 4.0, "SO3": 4.0, "S2": 4.0, "Sn4": 4.0, "O2": 2.5, "NO2": 0.8, "S2O3": 2.0, "MnO2": 0.8, "CrO4": 0.05, "Glc": 0.02, "FeCN3": 1.0},
    "Cl2": {"Asc": 4.0, "Br2": 4.0, "I2": 5.0, "Fe3": 4.0, "SO3": 5.0, "S2": 4.0, "Sn4": 5.0, "S2O3": 3.0, "O2": 1.5, "NO2": 1.0, "Glc": 0.02, "FeCN3": 2.0},
    "Br2": {"Asc": 4.0, "I2": 5.0, "Fe3": 2.0, "SO3": 5.0, "S2": 4.0, "Sn4": 5.0, "S2O3": 4.0, "Glc": 0.01, "FeCN3": 1.0},
    "I2": {"Asc": 4.0, "SO3": 5.0, "S2": 4.0, "Sn4": 4.0},
    "Fe3": {"Asc": 0.8, "I2": 0.6, "S2": 3.0, "SO3": 0.10, "Sn4": 3.0, "S2O3": 0.35},
    "H2O2": {"Fe3": 1.5, "SO3": 2.0, "S2": 2.0, "Sn4": 2.0, "NO2": 0.5, "CrO4": 0.08, "MnO2": 0.3},
    "MnO2": {"I2": 0.5, "Br2": 0.05, "Cl2": 0.03, "SO3": 0.6, "S2": 0.6, "Oxalat": 0.05, "O2": 0.5, "Sn4": 0.6, "Fe3": 0.4},
    "Nit": {"I2": 1.5, "Fe3": 1.0, "S2": 1.0, "Sn4": 1.0, "S2O3": 0.4},
    "NO3v": {"S2": 0.05}, "NO3k": {"S2": 0.6, "I2": 0.2, "Fe3": 0.5, "SO3": 0.5, "Sn4": 0.6},
    "CuI": {"I2": 4.0}, "FeCN3": {"S2": 1.0, "Sn4": 0.5}, "Sn4": {},
}
SCHON_GERECHNET = {("MnO4s", "Fe3"), ("H2O2", "I2"), ("I2", "S2O3")}      # stehen in chemie.py
OX_TEXT = {
    "MnO4s": "Das violette Permanganat wird in saurer Lösung zu fast farblosem Mangan(II).", "MnO4n": "Ohne genug Säure wird Permanganat nur bis zum braunen Mangandioxid reduziert.",
    "CrO4": "Das orange Dichromat wird zu grünem Chrom(III).", "ClO": "Hypochlorit gibt Sauerstoff ab und wird zu Chlorid.", "Cl2": "Chlor ist das stärkere Oxidationsmittel und wird zu Chlorid.",
    "Br2": "Brom wird zu farblosem Bromid.", "I2": "Das braune Iod wird zu farblosem Iodid.", "Fe3": "Gelbes Eisen(III) wird zu blassgrünem Eisen(II).",
    "H2O2": "Wasserstoffperoxid oxidiert und wird dabei zu Wasser.", "MnO2": "Braunstein löst sich dabei zu Mangan(II).",
    "Nit": "Nitrit wird zu Stickstoffmonooxid, das an der Luft sofort braun wird.", "NO3k": "Konzentrierte Salpetersäure wird zu braunem Stickstoffdioxid.",
    "NO3v": "Salpetersäure wird zu Stickstoffmonooxid, das an der Luft braun wird.", "CuI": "Kupfer(II) oxidiert Iodid zu Iod, dabei fällt helles Kupfer(I)-iodid aus.",
    "FeCN3": "Hexacyanoferrat(III) wird zu Hexacyanoferrat(II).",
}
RED_TEXT = {
    "I2": "Aus Iodid entsteht braunes Iod.", "Br2": "Aus Bromid entsteht oranges Brom.", "Cl2": "Aus Chlorid entsteht giftiges, gelbgrünes Chlorgas.", "O2": "Sauerstoff perlt auf.",
    "S2": "Aus Sulfid scheidet sich gelblicher Schwefel ab.", "Oxalat": "Oxalat zerfällt zu Kohlenstoffdioxid.", "EtOH": "Ethanol wird zu Essigsäure, das Prinzip des alten Alkoholtests.",
    "CrO4": "In der Lauge entsteht gelbes Chromat.", "MnO2": "Es entsteht brauner Braunstein.",
    "Asc": "Vitamin C wird dabei verbraucht. So bestimmt man seine Menge, zum Beispiel in Fruchtsaft.",
}


def _bedingung(key, ph, sp, i):
    """Unter welchen Umständen das Oxidationsmittel in dieser Form reagiert."""
    if key == "MnO4s":
        return ph < 3.5
    if key == "MnO4n":
        return ph >= 3.5
    if key in ("CrO4", "Nit"):
        return ph < 5.5
    if key == "MnO2":
        return ph < 3
    if key == "NO3v":
        return 0.25 < sp.H < 6
    if key == "NO3k":
        return sp.H >= 6
    return True


def _verfuegbar(teile, n):
    return min((n.get(k, 0.0) / z for k, z in teile.items()), default=0.0)


def _saeure(i, sp, v):
    """Verfügbare Säure in mol, auch die an schwache Säuren gebundene."""
    return sp.H * v + sum(max(i[k] - sp.frei.get(k, 0.0) * v, 0.0) for k in ("Ac", "Cit", "SO4", "SO3", "C2O4", "CrO4", "For", "Benz", "Asc")) + 2 * i["PO4"] * (sp.H > 1e-4)


def verbinde(A, B, ph):
    """Setzt zwei Halbreaktionen zusammen: (minus, plus, gas, H⁺ verbraucht, Gleichung, Elektronen)."""
    q = math.gcd(A.e, B.e)
    a, b = B.e // q, A.e // q
    minus, plus, gas = {}, {}, {}
    for d, teile, z in ((minus, A.ox, a), (minus, B.red, b), (plus, A.red, a), (plus, B.ox, b), (gas, A.gas_red, a), (gas, B.gas_ox, b)):
        for k, x in teile.items():
            d[k] = d.get(k, 0) + x * z
    for k in list(minus):                                 # auf beiden Seiten gleich: kürzen
        if k in plus:
            m = min(minus[k], plus[k])
            minus[k] -= m
            plus[k] -= m
            if minus[k] == 0:
                del minus[k]
            if plus[k] == 0:
                del plus[k]
    h, w = a * A.h - b * B.h, a * A.w - b * B.w
    t = math.gcd(*[int(x) for x in [*minus.values(), *plus.values(), *gas.values(), abs(h), abs(w)] if x])
    e = a * A.e
    if t > 1:
        minus, plus, gas = ({k: x // t for k, x in d.items()} for d in (minus, plus, gas))
        h, w, e = h // t, w // t, e / t
    hl, hr, ol, orr, wl, wr = max(h, 0), max(-h, 0), 0, 0, max(-w, 0), max(w, 0)
    if ph > 8:                                            # basisch: mit OH⁻ statt H⁺ schreiben
        ol, orr = hr, hl
        wn = w - h
        hl = hr = 0
        wl, wr = max(-wn, 0), max(wn, 0)
    gl = _seite(minus, wasser=wl, h=hl, oh=ol) + " → " + _seite(plus, gas, wr, hr, orr, True)
    if w > 0:
        plus["H2O"] = plus.get("H2O", 0) + w
    elif w < 0:
        minus["H2O"] = minus.get("H2O", 0) - w
    return minus, plus, gas, h, gl, e


_VERBUNDEN = {}


def _redox(i, dt, sp, v, heiss, ruehr):
    n, ph = i.n, sp.ph
    for ok, partner in OXIDATION.items():
        A = PAARE[ok]
        if not partner or any(k not in n for k in A.ox) or not _bedingung(ok, ph, sp, i):
            continue
        for rk, tempo in partner.items():
            B = PAARE[rk]
            if (ok, rk) in SCHON_GERECHNET or any(k not in n for k in B.red):
                continue
            staerke = 1.0
            if rk == "Cl2":                               # Chlorid gibt Elektronen um so leichter ab, je konzentrierter die Säure ist
                if i.c("Cl") < 0.25 or sp.H < 0.25:
                    continue
                staerke = min(1.0, math.sqrt(i.c("Cl") * sp.H) / 6.0)
            if rk == "CrO4" and ph < 9 or rk == "MnO2" and ok == "H2O2" and ph < 8:
                continue
            if ok == "MnO4n" and rk == "Fe3" and "Fe2" not in n:
                continue
            dE = A.potential(ph) - B.potential(ph) + (0.35 * staerke if rk == "Cl2" else 0.0)    # konzentrierte Salzsäure verschiebt das Potential
            if dE < 0.03:
                continue
            key = (ok, rk, ph > 8)
            if key not in _VERBUNDEN:
                _VERBUNDEN[key] = verbinde(A, B, ph)
            minus, plus, gas, h, gl, e = _VERBUNDEN[key]
            grenze = _verfuegbar(minus, n)
            x = grenze * (1 - math.exp(-tempo * staerke * heiss * ruehr * dt))
            if h > 0 and ph < 8:
                x = min(x, 0.4 * _saeure(i, sp, v) / h)
            if x < 1e-13:
                continue
            x = i._umsatz(x, minus, plus, -min(e * F_KJ * dE, 900.0), 0.98)
            for g, z in gas.items():
                i.gas_frei(g, z * x)
            if "S" in plus:
                i.schwebe = max(i.schwebe, 0.6)
            i.melde(f"redox:{ok}:{rk}", 0.05 + x / dt * 2e3, gl, (OX_TEXT.get(ok, "") + " " + RED_TEXT.get(rk, "")).strip())
            sp = i.spezies()
            ph = sp.ph


# ====================================================================== Metalle
@dataclass(frozen=True)
class Metall:
    name: str
    sym: str
    ion: str
    z: int
    E: float
    k: float                              # Geschwindigkeit in Säure
    fein: bool = False                    # Pulver


M = Metall
METALLE = {
    "Mg_s": M("Magnesium", "Mg", "Mg", 2, -2.37, 0.55), "Mg_p": M("Magnesium", "Mg", "Mg", 2, -2.37, 0.55, True),
    "Al_s": M("Aluminium", "Al", "Al", 3, -1.66, 0.012), "Al_p": M("Aluminium", "Al", "Al", 3, -1.66, 0.012, True),
    "Zn_s": M("Zink", "Zn", "Zn", 2, -0.76, 0.010), "Zn_p": M("Zink", "Zn", "Zn", 2, -0.76, 0.010, True),
    "Mn_p": M("Mangan", "Mn", "Mn", 2, -1.18, 0.05, True), "Cr_p": M("Chrom", "Cr", "Cr3", 3, -0.74, 0.002, True),
    "Fe_s": M("Eisen", "Fe", "Fe2", 2, -0.44, 0.0018), "Fe_p": M("Eisen", "Fe", "Fe2", 2, -0.44, 0.0018, True),
    "Ni_p": M("Nickel", "Ni", "Ni", 2, -0.26, 0.0002, True), "Co_p": M("Cobalt", "Co", "Co", 2, -0.28, 0.0003, True),
    "Sn_s": M("Zinn", "Sn", "Sn2", 2, -0.14, 0.0005), "Sn_p": M("Zinn", "Sn", "Sn2", 2, -0.14, 0.0005, True),
    "Pb_s": M("Blei", "Pb", "Pb", 2, -0.13, 0.0), "Pb_p": M("Blei", "Pb", "Pb", 2, -0.13, 0.0, True),
    "Cu_s": M("Kupfer", "Cu", "Cu", 2, 0.34, 0.0), "Cu_p": M("Kupfer", "Cu", "Cu", 2, 0.34, 0.0, True),
    "Ag_s": M("Silber", "Ag", "Ag", 1, 0.80, 0.0), "Ag_p": M("Silber", "Ag", "Ag", 1, 0.80, 0.0, True),
}
VERDRAENGUNG_ALT = {("Fe_s", "Cu"), ("Zn_s", "Cu"), ("Mg_s", "Cu"), ("Cu_s", "Ag"), ("Zn_s", "Ag"), ("Zn_s", "Pb"), ("Fe_s", "Ag")}   # chemie.py
SAEURE_ALT = {"Mg_s", "Zn_s", "Fe_s"}
HOCH = {1: "⁺", 2: "²⁺", 3: "³⁺", 4: "⁴⁺"}


def _oberflaeche(n, m):
    """Umsatzfaktor aus der Metallmenge: Pulver reagiert viel schneller als Stücke."""
    return (n * 0.02) ** 0.67 * (14.0 if m.fein else 1.0) if n > 0 else 0.0


def _metalle(i, dt, sp, v, heiss, ruehr):
    n = i.n
    da = [(k, m) for k, m in METALLE.items() if k in n]
    if not da:
        return
    h_frei = _saeure(i, sp, v)
    salpeter = i.c("NO3") > 0.3 and sp.H > 0.2
    for k, m in da:
        nk = i[k]
        if nk <= 0:
            continue
        # Oxidhaut auf Aluminium: Säure und Lauge brauchen einen Moment
        aktiv = 1.0
        if m.ion == "Al" and "Al" not in i.belag:
            if sp.H > 0.05 or sp.OH > 0.02 or i.c("Cl") > 0.05 and ("Cu" in n):
                i.uhr[k] = min(1.0, i.uhr.get(k, 0.0) + dt * heiss / (9.0 if not m.fein else 5.0))
            aktiv = i.uhr.get(k, 0.0) ** 3
        # nicht oxidierende Säure: Wasserstoff
        if m.k > 0 and k not in SAEURE_ALT and sp.H > 2e-4 and not salpeter:
            x = min(m.k * _oberflaeche(nk, m) * sp.H ** 0.8 * heiss * aktiv * (2.5 if k in i.belag else 1) * dt, 0.3 * h_frei / m.z)
            x = i._umsatz(x, {k: 1}, {m.ion: 1}, m.z * F_KJ * m.E)
            if x > 0:
                i.gas_frei("H2", x * m.z / 2)
                q = (m.z, 1) if m.z % 2 == 0 else (2 * m.z, 2)
                i.melde("h2:" + k, x / dt * 4e4, f"{_z(q[1], m.sym)} + {q[0]} H⁺ → {_z(q[1], _formel(m.ion))} + {_z(q[0] // 2, 'H₂↑')}",
                        f"{m.name} löst sich in der Säure, dabei steigen Wasserstoffblasen auf.")
        # Lauge löst Aluminium, Zink und Zinn
        if m.ion in ("Al", "Zn", "Sn2") and sp.OH > 0.05:
            r = {"Al": 0.020, "Zn": 0.0012, "Sn2": 0.0002}[m.ion]
            x = min(r * _oberflaeche(nk, m) * sp.OH ** 0.7 * heiss * (aktiv if m.ion == "Al" else 1) * dt, 0.3 * sp.OH * v)
            x = i._umsatz(x, {k: 1}, {m.ion: 1}, -430 if m.ion == "Al" else -120)
            if x > 0:
                i.gas_frei("H2", x * m.z / 2)
                gl = {"Al": "2 Al + 2 OH⁻ + 6 H₂O → 2 [Al(OH)₄]⁻ + 3 H₂↑", "Zn": "Zn + 2 OH⁻ + 2 H₂O → [Zn(OH)₄]²⁻ + H₂↑", "Sn2": "Sn + 2 OH⁻ + 2 H₂O → [Sn(OH)₄]²⁻ + H₂↑"}[m.ion]
                i.melde("lauge:" + k, x / dt * 4e4 + 0.05, gl, f"{m.name} ist amphoter: Auch Lauge löst es auf, dabei entsteht Wasserstoff. Das nutzt Rohrreiniger.")
        # edlere Metalle verdrängen
        for ion, (pulver, z, E) in ABSCHEIDUNG.items():
            if ion not in n or E - m.E < 0.08 or m.ion == ion or (k, ion) in VERDRAENGUNG_ALT:
                continue
            c = sp.frei.get(ion, 0.0)
            q = math.gcd(z, m.z)
            a, b = z // q, m.z // q                       # a Metall + b Ionen
            x = 0.03 * (1 + min(E - m.E, 2.5)) * _oberflaeche(nk, m) * c * heiss * ruehr * aktiv * dt
            if m.fein:
                x = i._umsatz(x, {k: a, ion: b}, {m.ion: a, pulver: b}, -a * m.z * F_KJ * (E - m.E), 0.3)
            else:
                x = i._umsatz(x, {k: a, ion: b}, {m.ion: a}, -a * m.z * F_KJ * (E - m.E), 0.1)
                if x > 0:
                    alt = i.belag.get(k, (pulver[:2], 0.0))
                    i.belag[k] = (alt[0], alt[1] + x * b)
            if x > 0:
                edel = FEST[pulver].formel
                i.melde(f"edel:{k}:{ion}", x / dt * 5e4 + 0.05, f"{_z(a, m.sym)} + {_z(b, _formel(ion))} → {_z(a, _formel(m.ion))} + {_z(b, edel)}",
                        f"{m.name} ist unedler als {TEILCHEN[ion].name.split('(')[0].replace('-Ionen', '')} und verdrängt es aus der Lösung.")
        # Oxidationsmittel lösen das Metall
        for ok, r in (("NO3k", 0.35), ("NO3v", 0.10), ("Fe3", 0.05), ("Cl2", 0.9), ("Br2", 0.9), ("I2", 0.35), ("H2O2", 0.05), ("MnO4s", 0.3)):
            A = PAARE[ok]
            if any(q not in n for q in A.ox) or not _bedingung(ok, sp.ph, sp, i) or ok == "H2O2" and (sp.H < 0.05 or m.E < 0):
                continue
            B = P({m.ion: 1}, {k: 1}, m.z, m.E)
            if A.potential(sp.ph) - m.E < 0.05:
                continue
            if ok == "NO3k" and m.ion in ("Al", "Fe2", "Cr3"):
                i.melde("passiv:" + k, 0.3, f"{m.sym} + konz. HNO₃: Passivierung", f"Die konzentrierte Salpetersäure bildet auf {m.name} sofort eine dichte Oxidhaut. Sie schützt das Metall, es löst sich nicht.")
                continue
            key = (ok, k)
            if key not in _VERBUNDEN:
                _VERBUNDEN[key] = verbinde(A, B, 0.0)
            minus, plus, gas, h, gl, e = _VERBUNDEN[key]
            c = i.c(next(iter(A.ox)))
            x = r * _oberflaeche(nk, m) * c ** 0.7 * heiss * aktiv * dt * (min(sp.H, 14.0) ** 0.5 if ok.startswith("NO3") else 1.0)
            if h > 0:
                x = min(x, 0.3 * h_frei / h)
            x = i._umsatz(x, minus, plus, -min(e * F_KJ * (A.potential(sp.ph) - m.E), 900), 0.3)
            for g, z in gas.items():
                i.gas_frei(g, z * x)
            if x > 0:
                i.melde(f"loest:{ok}:{k}", x / dt * 4e4 + 0.05, gl, f"{m.name} löst sich auf. " + OX_TEXT.get(ok, ""))


# ---------------------------------------------------------------------- Alkali- und Erdalkalimetalle in Wasser
# Tempo, Wärme kJ/mol, Ladung, Flamme ab dieser Menge in mol, Verpuffung ab, Flammenfarbe
ALKALI = {"Li_s": ("Li", 0.05, -222, 1, 0.03, 0.12, (1.0, 0.10, 0.16)), "Na_s": ("Na", 0.16, -184, 1, 0.006, 0.040, (1.0, 0.62, 0.08)),
          "K_s": ("K", 0.30, -196, 1, 0.0002, 0.0075, (0.72, 0.42, 1.0)), "Ca_s": ("Ca", 0.030, -414, 2, 9, 9, (1.0, 0.34, 0.10))}


ALKOHOLE = {"EtOH": ("C₂H₅OH", "C₂H₅O⁻"), "MeOH": ("CH₃OH", "CH₃O⁻"), "PrOH": ("C₃H₇OH", "C₃H₇O⁻")}


def _alkali(i, dt, sp, v):
    for k, (ion, r, dh, z, ab_flamme, ab_knall, farbe) in ALKALI.items():
        if k not in i.n:
            continue
        nk, wasser = i[k], i["H2O"]
        nass = wasser * 18.07 > 0.25 * i.v_wasser()
        alkohol = None if nass else max((q for q in ALKOHOLE if i[q] > 0), key=lambda q: i[q], default=None)
        if not nass and alkohol is None:
            continue
        sauer = 2.2 if sp.H > 0.05 else 1.0
        x = r * (0.12 if not nass else sauer) * (max(nk, 1e-6) / 0.01) ** 0.66 * 0.01 * math.exp(0.02 * (min(i.t, 95) - 22)) * dt
        x = min(x + 1e-7, nk)
        start = i.uhr.setdefault("start:" + k, nk)
        i.add(k, -x)
        i.add(ion, x)
        if nass:
            i.add("H2O", -x * z * 0.0)                    # Wasserverbrauch ist gegenüber der Menge im Glas unbedeutend
        else:
            i.add(alkohol, -min(x * z, i[alkohol] * 0.5))
        i.waerme(-dh * 1000 * x * 0.8)
        i.gas_frei("H2", x * z / 2)
        sym, name = FEST[k].formel, FEST[k].name
        if not nass:
            i.melde("ethanolat:" + k, 0.6, (f"2 {sym} + 2 {ALKOHOLE[alkohol][0]} → 2 {ALKOHOLE[alkohol][1]} + 2 {_formel(ion)} + H₂↑" if z == 1 else
                                              f"{sym} + 2 {ALKOHOLE[alkohol][0]} → 2 {ALKOHOLE[alkohol][1]} + {_formel(ion)} + H₂↑"), f"{name} reagiert mit Alkohol viel ruhiger als mit Wasser.")
            continue
        gl = f"2 {sym} + 2 H₂O → 2 {_formel(ion)} + 2 OH⁻ + H₂↑" if z == 1 else f"{sym} + 2 H₂O → Ca(OH)₂ + H₂↑"
        i.melde("alkali:" + k, 0.9, gl, f"{name} reagiert heftig mit Wasser, es entstehen Lauge und Wasserstoff." if z == 1 else "Calcium sprudelt im Wasser, das Kalkwasser wird trüb.")
        if start > ab_flamme and i.offen:
            i.auf_wasser[k] = min(1.0, 0.35 + nk / 0.012)
            i.melde("alkaliflamme:" + k, 0.9, "2 H₂ + O₂ → 2 H₂O", f"Die Wärme schmilzt das Metall zur Kugel und entzündet den Wasserstoff: Flamme {FLAMMEN[ion][1]}.")
        else:
            i.auf_wasser.pop(k, None)
        if start * sauer > ab_knall and nk < start * 0.72 and not i.uhr.get("knall:" + k):
            i.uhr["knall:" + k] = 1.0
            s = min(1.0, 0.25 + start * sauer / ab_knall * 0.14)
            i.add(k, -0.55 * i[k])
            i.ereignisse.append(("verpuffung", s, dict(farbe=farbe, titel=f"{name} verpufft", text=f"Zu viel {name} auf einmal: Wasserstoff und Metall verpuffen, ätzende Lauge spritzt umher. In echt arbeitet man nur mit erbsengroßen Stücken hinter einer Schutzscheibe.")))
        if i[k] < 1e-7:
            i.auf_wasser.pop(k, None)
            i.uhr.pop("start:" + k, None)
            i.uhr.pop("knall:" + k, None)
    for k in [k for k in i.auf_wasser if k not in i.n]:
        del i.auf_wasser[k]


# ====================================================================== Stoffe, die mit Wasser, Säure oder Lauge reagieren
# fest -> (plus, Gas, Wärme, Tempo, Gleichung, Text)
MIT_WASSER = {
    "CaO": ({"CaOH2": 1}, {}, -65, 0.10, "CaO + H₂O → Ca(OH)₂", "Branntkalk wird gelöscht und dabei kochend heiß."),
    "CaC2": ({"CaOH2": 1}, {"C2H2": 1}, -128, 0.030, "CaC₂ + 2 H₂O → Ca(OH)₂ + C₂H₂↑", "Calciumcarbid entwickelt mit Wasser Acetylen, das früher in Grubenlampen leuchtete. Das Gas ist leicht entzündlich."),
    "Al2S3": ({"AlOH3": 2}, {"H2S": 3}, -200, 0.10, "Al₂S₃ + 6 H₂O → 2 Al(OH)₃ + 3 H₂S↑", "Aluminiumsulfid zerfällt mit Wasser und setzt giftigen Schwefelwasserstoff frei."),
    "MgS": ({"MgOH2": 1}, {"H2S": 1}, -80, 0.05, "MgS + 2 H₂O → Mg(OH)₂ + H₂S↑", "Magnesiumsulfid zerfällt mit Wasser und setzt giftigen Schwefelwasserstoff frei."),
    "Na2O2": ({"Na": 2, "H2O2": 1}, {}, -126, 0.4, "Na₂O₂ + 2 H₂O → 2 Na⁺ + 2 OH⁻ + H₂O₂", "Natriumperoxid löst sich zu Lauge und Wasserstoffperoxid."),
    "KO2": ({"K": 1, "H2O2": 0.5}, {"O2": 0.5}, -70, 0.5, "2 KO₂ + 2 H₂O → 2 K⁺ + 2 OH⁻ + H₂O₂ + O₂↑", "Kaliumhyperoxid gibt mit Wasser Sauerstoff ab."),
    "P4O10": ({"PO4": 4}, {}, -377, 0.25, "P₄O₁₀ + 6 H₂O → 4 H₃PO₄", "Phosphoroxid zieht gierig Wasser an und wird zischend zu Phosphorsäure."),
    "BaO": ({"Ba": 1}, {}, -103, 0.2, "BaO + H₂O → Ba²⁺ + 2 OH⁻", "Bariumoxid löst sich zu Barytwasser."),
    "Na2O": ({"Na": 2}, {}, -240, 0.4, "Na₂O + H₂O → 2 Na⁺ + 2 OH⁻", "Natriumoxid löst sich unter Zischen zu Natronlauge."),
    "K2O": ({"K": 2}, {}, -320, 0.4, "K₂O + H₂O → 2 K⁺ + 2 OH⁻", "Kaliumoxid löst sich unter Zischen zu Kalilauge."),
    "Li2O": ({"Li": 2}, {}, -130, 0.3, "Li₂O + H₂O → 2 Li⁺ + 2 OH⁻", "Lithiumoxid löst sich zu Lauge."),
}
# Oxid -> (plus, H⁺ je Formeleinheit, Tempo, Gleichung)
IN_SAEURE = {
    "CuO": ({"Cu": 1}, 2, 0.10, "CuO + 2 H⁺ → Cu²⁺ + H₂O", "Schwarzes Kupferoxid löst sich, die Lösung wird blau."),
    "ZnO": ({"Zn": 1}, 2, 0.25, "ZnO + 2 H⁺ → Zn²⁺ + H₂O", "Zinkoxid löst sich in der Säure."),
    "MgO": ({"Mg": 1}, 2, 0.25, "MgO + 2 H⁺ → Mg²⁺ + H₂O", "Magnesiumoxid neutralisiert die Säure."),
    "PbO": ({"Pb": 1}, 2, 0.08, "PbO + 2 H⁺ → Pb²⁺ + H₂O", "Bleioxid löst sich in der Säure."),
    "Fe2O3": ({"Fe3": 2}, 6, 0.004, "Fe₂O₃ + 6 H⁺ → 2 Fe³⁺ + 3 H₂O", "Rost löst sich langsam in der Säure, die Lösung wird gelb. So wirken Entroster."),
    "Fe3O4": ({"Fe2": 1, "Fe3": 2}, 8, 0.002, "Fe₃O₄ + 8 H⁺ → Fe²⁺ + 2 Fe³⁺ + 4 H₂O", "Das schwarze Eisenoxid löst sich langsam."),
    "Cu2O": ({"Cu": 1, "Cu_p": 1}, 2, 0.05, "Cu₂O + 2 H⁺ → Cu²⁺ + Cu↓ + H₂O", "Kupfer(I) zerfällt in Säure zu Kupfer(II) und Kupfer."),
    "Mn2O3": ({"Mn": 1, "MnO2": 1}, 2, 0.01, "Mn₂O₃ + 2 H⁺ → Mn²⁺ + MnO₂↓ + H₂O", "Mangan(III) zerfällt in Mangan(II) und Braunstein."),
    "NiO": ({"Ni": 1}, 2, 0.02, "NiO + 2 H⁺ → Ni²⁺ + H₂O", "Nickeloxid löst sich langsam, die Lösung wird grün."),
    "CoO": ({"Co": 1}, 2, 0.03, "CoO + 2 H⁺ → Co²⁺ + H₂O", "Cobaltoxid löst sich, die Lösung wird rosa."),
    "Al2O3": ({"Al": 2}, 6, 0.0004, "Al₂O₃ + 6 H⁺ → 2 Al³⁺ + 3 H₂O", "Aluminiumoxid löst sich nur sehr langsam."),
}
IN_LAUGE = {
    "ZnO": ({"Zn": 1}, 0.03, "ZnO + 2 OH⁻ + H₂O → [Zn(OH)₄]²⁻", "Zinkoxid ist amphoter und löst sich auch in Lauge."),
    "PbO": ({"Pb": 1}, 0.01, "PbO + OH⁻ + H₂O → [Pb(OH)₃]⁻", "Bleioxid löst sich in starker Lauge."),
    "Al2O3": ({"Al": 2}, 0.001, "Al₂O₃ + 2 OH⁻ + 3 H₂O → 2 [Al(OH)₄]⁻", "Aluminiumoxid löst sich langsam in starker Lauge."),
}
# frei gelöst -> (Teilchen, Gas, Sättigung mol/l, Tempo darüber, Tempo darunter, Text)
FLUECHTIG = {
    "H2SO3": ("SO3", "SO2", 1.0, 0.8, 0.006, "SO₃²⁻ + 2 H⁺ → H₂O + SO₂↑", "Aus Sulfit und Säure entweicht stechendes Schwefeldioxid."),
    "H2S": ("S2", "H2S", 0.10, 0.9, 0.05, "S²⁻ + 2 H⁺ → H₂S↑", "Säure setzt aus Sulfid giftigen Schwefelwasserstoff frei, er riecht nach faulen Eiern."),
    "Cl2aq": ("Cl2aq", "Cl2", 0.06, 1.0, 0.020, "Cl₂ (gelöst) → Cl₂↑", "Gelbgrünes, giftiges Chlorgas entweicht und sinkt zu Boden."),
    "Br2": ("Br2", "Br2g", 0.20, 0.5, 0.0030, "Br₂ (gelöst) → Br₂↑", "Brauner, giftiger Bromdampf steigt auf."),
    "NH2Cl": ("NH2Cl", "NH2Clg", 0.05, 0.3, 0.004, "NH₂Cl (gelöst) → NH₂Cl↑", "Giftiges Chloramin entweicht."),
}
GAS_LOESEN = {                            # Gas -> (gelöst, Anteil, Sättigung mol/l, Gleichung, Text) beim Einleiten
    "SO2": ({"SO3": 1}, 0.9, 1.4, "SO₂ + H₂O ⇌ H₂SO₃", "Schwefeldioxid löst sich und macht das Wasser sauer."),
    "NH3g": ({"NH3": 1}, 0.95, 14.0, "NH₃ + H₂O ⇌ NH₄⁺ + OH⁻", "Ammoniak löst sich sehr gut und macht das Wasser basisch."),
    "HCl": ({"Cl": 1}, 0.98, 12.0, "HCl → H⁺ + Cl⁻", "Chlorwasserstoff löst sich gierig, es entsteht Salzsäure."),
    "Cl2": ({"Cl2aq": 1}, 0.7, 0.06, "Cl₂ (Gas) → Cl₂ (gelöst)", "Chlor löst sich zu gelblichem Chlorwasser."),
    "H2S": ({"S2": 1}, 0.6, 0.10, "H₂S ⇌ HS⁻ + H⁺", "Schwefelwasserstoff löst sich als schwache Säure."),
    "NO2": ({"NO3": 0.5, "Nit": 0.5}, 0.8, None, "2 NO₂ + H₂O → HNO₃ + HNO₂", "Stickstoffdioxid löst sich zu Säuren, ein Grund für sauren Regen."),
    "Br2g": ({"Br2": 1}, 0.9, 0.20, "Br₂ (Dampf) → Br₂ (gelöst)", "Bromdampf löst sich braun."),
    "NH2Clg": ({"NH2Cl": 1}, 0.8, 0.10, "NH₂Cl (Gas) → NH₂Cl (gelöst)", "Chloramin löst sich im Wasser."),
}


def _hydrolyse(i, dt, sp, v, heiss):
    n = i.n
    for k, (plus, gas, dh, r, gl, tx) in MIT_WASSER.items():
        if k in n and i["H2O"] > 1e-4:
            x = i._umsatz(r * (0.3 + 0.7 * min(heiss, 6.0)) * (n[k] + 2e-4) * dt, {k: 1}, plus, dh, 0.95)
            if x > 0:
                w = 1 if k in ("CaO", "Li2O", "BaO", "Na2O", "K2O") else 6 if k in ("Al2S3", "P4O10") else 2
                i.add("H2O", -min(w * x, i["H2O"] * 0.5))
                for g, z in gas.items():
                    i.gas_frei(g, z * x)
                i.melde("wasser:" + k, 0.1 + x / dt * 3e3, gl, tx)
    if sp.H > 1e-5:
        for k, (plus, h, r, gl, tx) in IN_SAEURE.items():
            if k in n:
                x = min(r * (n[k] + 1e-4) * min(sp.H, 3.0) ** 0.6 * heiss * dt, 0.4 * _saeure(i, sp, v) / h)
                x = i._umsatz(x, {k: 1}, plus, -30 * h, 0.9)
                if x > 0:
                    i.add("H2O", x * h / 2)
                    i.melde("saeure:" + k, 0.05 + x / dt * 3e3, gl, tx)
    if sp.OH > 0.2:
        for k, (plus, r, gl, tx) in IN_LAUGE.items():
            if k in n:
                x = i._umsatz(min(r * n[k] * sp.OH * heiss * dt, 0.2 * sp.OH * v), {k: 1}, plus, 0, 0.9)
                if x > 0:
                    i.melde("lauge:" + k, 0.05 + x / dt * 3e3, gl, tx)


def _entweichen(i, dt, sp, v, heiss):
    for frei, (teil, gas, satt, schnell, langsam, gl, tx) in FLUECHTIG.items():
        if teil not in i.n:
            continue
        c = sp.frei.get(frei, 0.0)
        if c < 1e-5:
            continue
        s = satt * math.exp(-0.025 * (i.t - 25))
        if c > s:
            x = min((c - s) * v * min(0.8, schnell * dt), 0.7 * i[teil])
            i.add(teil, -x)
            i.gas_frei(gas, x)
            i.melde("gas:" + gas, 0.1 + x / dt * 3e3, gl, tx)
        # Über der Lösung stellt sich ein Gleichgewicht ein: Ist der Gasraum gesättigt, entweicht nichts mehr
        offen = max(0.0, 1 - i.kopf.get(gas, 0.0) / max(min(1.0, c / s), 1e-9))
        x = min(c * v * langsam * heiss * dt * (1 + 3 * i.ruehren) * offen, 0.3 * i[teil])
        i.add(teil, -x)
        i.dunst[gas] = i.dunst.get(gas, 0.0) + x * GASVOL
        if x * GASVOL / dt > 0.05 and c > 0.03:
            i.melde("gas:" + gas, 0.15, gl, tx)
    h, cl = sp.H, i.c("Cl")
    if h * cl > 45:                                       # rauchende Salzsäure
        offen = max(0.0, 1 - i.kopf.get("HCl", 0.0) / min(1.0, 0.2 * (h * cl / 144) ** 2 * heiss))
        x = min(h * cl * 2.2e-6 * v * heiss * dt * 10 * offen, 0.05 * i["Cl"])
        i.add("Cl", -x)
        i.dunst["HCl"] = i.dunst.get("HCl", 0.0) + x * GASVOL
    c = sp.frei.get("HNO2", 0.0)
    if c > 0.004:
        x = i._umsatz(0.10 * c * v * heiss * dt, {"Nit": 2}, {"H2O": 1}, 0, 0.5)
        if x > 0:
            i.gas_frei("NO", x)
            i.gas_frei("NO2", x)
            i.melde("nitros", 0.1 + x / dt * 3e3, "2 HNO₂ → NO↑ + NO₂↑ + H₂O", "Salpetrige Säure zerfällt, braune giftige nitrose Gase entweichen.")


# ====================================================================== Konzentrierte Schwefelsäure
def _schwefelsaeure(i, dt):
    """Verdünnen mit viel Wärme, Verkohlen, Freisetzen flüchtiger Säuren, Auflösen von Metallen."""
    n = i.n
    if "H2SO4" not in n:
        return
    ges = i["H2SO4"] + i["SO4"]
    frei = max(0.0, ges - i["H2O"] / 3.0)                 # so viel bleibt mangels Wasser unverdünnt
    if i["H2SO4"] > frei + 1e-9:
        x = i._umsatz((i["H2SO4"] - frei) * min(0.95, (1.6 + 3 * i.ruehren) * dt), {"H2SO4": 1}, {"SO4": 1}, -73, 1.0)
        if x > 1e-6:
            i.melde("verduennen", 0.3 + x / dt * 100, "H₂SO₄ + H₂O → HSO₄⁻ + H₃O⁺", "Beim Verdünnen wird die Schwefelsäure sehr heiß.")
        if i["H2SO4"] < 1e-7 and frei <= 0:
            i.add("SO4", i["H2SO4"])
            i.n.pop("H2SO4", None)
            i._sp = None
    if i["H2SO4"] < 0.5 * i["H2O"] or i["H2SO4"] < 1e-5:
        return
    heiss = math.exp(0.045 * (min(i.t, 220) - 22))
    for zucker, kohle, wasser in (("Glc_s", 6, 6), ("Sac_s", 12, 11)):   # Zucker verkohlt erst zögernd, dann immer schneller
        if zucker not in n:
            continue
        i.uhr["kohle"] = i.uhr.get("kohle", 0.0) + dt * heiss
        x = i._umsatz(0.16 * n[zucker] * min(1.0, i.uhr["kohle"] / 14.0) ** 2 * min(heiss, 5) * dt, {zucker: 1}, {"C_p": kohle, "H2O": wasser}, -160 * kohle / 6, 0.9)
        if x > 1e-9:
            weg = min(0.5 * wasser * x, i["H2O"] * 0.5)
            i.dampf["H2O"] = i.dampf.get("H2O", 0.0) + weg
            i.add("H2O", -weg)
            i.ereignisse.append(("kohle", x * FEST[zucker].M * 11.5, {}))
            i.gas_frei("SO2", 0.005 * kohle * x)
            i.melde("kohle", 0.2 + x / dt * 500, f"{FEST[zucker].formel} → {kohle} C + {wasser} H₂O (mit konz. H₂SO₄)",
                    "Die Säure entzieht dem Zucker Wasser. Übrig bleibt eine poröse schwarze Säule aus Kohlenstoff, die der Dampf aufbläht.")
    for k in ("CuSO4H", "CuSO4k"):
        if k in n:
            x = i._umsatz(0.05 * n[k] * heiss * dt, {k: 1}, {"CuSO4w": 1, "H2O": 5}, 0, 0.8)
            if x > 0:
                i.melde("entzieht", 0.4, "CuSO₄·5H₂O → CuSO₄ + 5 H₂O", "Die Schwefelsäure entzieht dem blauen Salz das Kristallwasser, es wird weiß.")
    # Salze flüchtiger Säuren
    for k in [k for k in n if k in FEST and FEST[k].ionen and FEST[k].s20]:
        f = FEST[k]
        for anion, gas, gl, tx in (("Cl", "HCl", "Cl⁻ + H₂SO₄ → HSO₄⁻ + HCl↑", "Die schwerflüchtige Schwefelsäure treibt Chlorwasserstoff aus dem Salz."),
                                   ("CO3", "CO2", "CO₃²⁻ + 2 H₂SO₄ → 2 HSO₄⁻ + H₂O + CO₂↑", "Das Carbonat schäumt auf, Kohlenstoffdioxid entweicht."),
                                   ("SO3", "SO2", "SO₃²⁻ + 2 H₂SO₄ → 2 HSO₄⁻ + H₂O + SO₂↑", "Aus dem Sulfit entweicht Schwefeldioxid.")):
            if anion in f.ionen:
                z = f.ionen[anion]
                b = z * (1 if anion == "Cl" else 2)
                x = i._umsatz(0.12 * n.get(k, 0.0) * min(heiss, 5) * dt, {k: 1, "H2SO4": b}, {q: w for q, w in f.ionen.items() if q != anion} | {"SO4": b}, -5, 0.6)
                i.gas_frei(gas, x * z)
                if x > 0:
                    i.melde("treibt:" + gas, 0.1 + x / dt * 3e3, gl, tx)
        for anion, frei_, gas, sy in (("Br", "Br2", "Br2g", "Br"), ("I", "I2", "I2g", "I")):
            if anion in f.ionen:
                z = f.ionen[anion]
                x = i._umsatz(0.10 * n.get(k, 0.0) * min(heiss, 5) * dt, {k: 1, "H2SO4": z}, {q: w for q, w in f.ionen.items() if q != anion} | {frei_: z / 2, "SO4": z / 2, "H2O": z}, -60, 0.6)
                i.gas_frei("SO2", x * z / 2)
                if x > 0:
                    y = min(i[frei_], x * z / 5)
                    i.add(frei_, -y)
                    i.gas_frei(gas, y)
                    i.melde("treibt:" + gas, 0.1 + x / dt * 3e3, f"2 {sy}⁻ + 2 H₂SO₄ → {sy}₂↑ + SO₂↑ + SO₄²⁻ + 2 H₂O", f"Die Schwefelsäure oxidiert das Salz: {'braunes Brom' if sy == 'Br' else 'violettes Iod'} und Schwefeldioxid entweichen.")
    if "Cl" in n:                                         # auch schon gelöstes Chlorid
        x = min(n["Cl"], n["Cl"] * 0.5 * dt + 1e-7)
        i.add("Cl", -x)
        i.gas_frei("HCl", x)
        i.melde("treibt:HCl", 0.3, "Cl⁻ + H₂SO₄ → HSO₄⁻ + HCl↑", "Chlorwasserstoff entweicht und raucht an feuchter Luft.")
    # Metalle und Nichtmetalle: Schwefelsäure wird zu Schwefeldioxid
    for k, m in METALLE.items():
        if k not in n:
            continue
        ab = 170 if m.ion in ("Fe2", "Al", "Cr3") else 130 if m.E > 0 else 60 if m.ion == "Pb" else 15
        if i.t < ab:
            continue
        x = min(0.004 * _oberflaeche(n[k], m) * (1 + (i.t - ab) / 25), 0.2 * n[k]) * dt * (6 if m.E < -0.5 else 1)
        x = i._umsatz(x, {k: 1, "H2SO4": m.z}, {m.ion: 1, "SO4": m.z / 2, "H2O": m.z}, -60 * m.z, 0.4)
        i.gas_frei("SO2", x * m.z / 2)
        if x > 0:
            q = 2 if m.z % 2 else 1
            i.melde("schwefels:" + k, 0.1 + x / dt * 3e3, f"{_z(q, m.sym)} + {q * m.z * 2} H⁺ + {_z(q * m.z // 2, 'SO₄²⁻')} → {_z(q, _formel(m.ion))} + {_z(q * m.z // 2, 'SO₂↑')} + {q * m.z} H₂O",
                    f"Heiße konzentrierte Schwefelsäure löst {'sogar ' if m.E > 0 else ''}{m.name}, dabei entsteht Schwefeldioxid.")
    for k, plus, so2, gl in (("C_p", {"H2O": 2}, 2, "C + 2 H₂SO₄ → CO₂↑ + 2 SO₂↑ + 2 H₂O"), ("S_p", {"H2O": 2}, 3, "S + 2 H₂SO₄ → 3 SO₂↑ + 2 H₂O")):
        if k in n and i.t > 180:
            x = i._umsatz(0.0008 * (i.t - 180) * n[k] * dt, {k: 1, "H2SO4": 2}, plus, -20, 0.4)
            i.gas_frei("SO2", so2 * x)
            if k == "C_p":
                i.gas_frei("CO2", x)
            if x > 0:
                i.melde("schwefels:" + k, 0.4, gl, "Die heiße Säure oxidiert das Nichtmetall.")


# ====================================================================== Weitere Reaktionen in Lösung
def _besondere(i, dt, sp, v, heiss, ruehr):
    n = i.n
    ph = sp.ph
    # Chlor und Hypochlorit wandeln sich je nach pH-Wert ineinander um
    if "ClO" in n and "Cl" in n and ph < 4.5:
        x = i._umsatz(min(3.0 * dt * n["ClO"], 0.4 * _saeure(i, sp, v)), {"ClO": 1, "Cl": 1}, {"Cl2aq": 1, "H2O": 1}, -20, 0.9)
        if x > 0:
            i.melde("chlorgas", 0.2 + x / dt * 3e3, "ClO⁻ + Cl⁻ + 2 H⁺ → Cl₂↑ + H₂O", "Säure setzt aus Chlorreiniger giftiges Chlorgas frei. Deshalb nie Reiniger mischen.")
    if "Cl2aq" in n and sp.OH > 1e-6:
        x = i._umsatz(min(4.0 * dt * n["Cl2aq"], 0.45 * sp.OH * v + 1e-9), {"Cl2aq": 1}, {"Cl": 1, "ClO": 1}, -100, 0.95)
        if x > 0:
            i.melde("disprop", 0.4, "Cl₂ + 2 OH⁻ → Cl⁻ + ClO⁻ + H₂O", "In Lauge zerfällt Chlor zu Chlorid und Hypochlorit, so entsteht Chlorbleiche.")
    for hal, ion, r in (("Br2", "Br", 0.5), ("I2", "I", 0.3)):
        if hal in n and sp.OH > 1e-3 and i.c("NH3") < 0.02:   # Halogenat vereinfacht als Halogenid gerechnet
            x = i._umsatz(r * dt * n[hal] * min(1, sp.OH * 20), {hal: 1}, {ion: 2}, -40, 0.9)
            if x > 0:
                i.melde("entfaerbt:" + hal, 0.4, f"3 {_formel(hal)} + 6 OH⁻ → 5 {_formel(ion)} + {ion}O₃⁻ + 3 H₂O", f"Lauge entfärbt {TEILCHEN[hal].name}: Es zerfällt zu Halogenid und Halogenat.")
    if "ClO" in n and "NH3" in n and ph > 6:
        x = i._umsatz(1.2 * dt * heiss * min(n["ClO"], n["NH3"]), {"ClO": 1, "NH3": 1}, {"NH2Cl": 1, "H2O": 1}, -50, 0.9)
        if x > 0:
            i.melde("chloramin", 0.2 + x / dt * 3e3, "ClO⁻ + NH₃ → NH₂Cl + OH⁻", "Chlorreiniger und Ammoniak bilden giftiges Chloramin. Deshalb nie Reiniger mischen.")
    # Bleichen von Farbstoffen
    ox = i.c("ClO") + i.c("Cl2aq") + 0.3 * i.c("Br2")
    if ox > 1e-4:
        for k in (*INDIKATOREN, "Ink", "Rot", "MBox", "MBred", "Luminol"):
            if k in n:
                i.add(k, -n[k] * (1 - math.exp(-min(ox * 14, 2.5) * heiss * dt)))
                i.melde("bleicht", 0.5, "Farbstoff + ClO⁻/Cl₂ → farblose Produkte", "Das Bleichmittel zerstört den Farbstoff, die Farbe verschwindet endgültig.")
    if "SO3" in n and ph < 6:
        for k in ("RK", "Rot"):
            if k in n:
                i.add(k, -n[k] * (1 - math.exp(-0.25 * dt)))
                i.melde("bleichtso2", 0.4, "Farbstoff + SO₂ → farbloses Addukt", "Schwefeldioxid bleicht Pflanzenfarben.")
    # Eisen(II) und rotes Blutlaugensalz
    if "Fe2" in n and "FeCN3" in n:
        x = i._umsatz(2.0 * dt * min(n["Fe2"], n["FeCN3"]), {"Fe2": 1, "FeCN3": 1}, {"Fe3": 1, "FeCN4": 1}, 0, 0.9)
        if x > 0:
            i.melde("turnbull", 0.5, "Fe²⁺ + [Fe(CN)₆]³⁻ → Fe³⁺ + [Fe(CN)₆]⁴⁻ → Berliner Blau↓", "Rotes Blutlaugensalz weist Eisen(II) nach, es entsteht dasselbe Berliner Blau.")
    # Fixierbad: Thiosulfat löst Silbersalze
    if "S2O3" in n and ph > 3:
        for k, ion in (("AgCl", "Cl"), ("AgBr", "Br"), ("AgSCN", "SCN"), ("Ag", None)):
            if k in n and n["S2O3"] > 1e-7:
                x = i._umsatz(0.5 * ruehr * dt * n[k], {k: 1, "S2O3": 2}, {"AgTS": 1} | ({ion: 1} if ion else {}), 0, 0.8)
                if x > 0:
                    i.melde("fixierbad", 0.4, "Ag⁺ + 2 S₂O₃²⁻ → [Ag(S₂O₃)₂]³⁻", "Thiosulfat bindet Silber als Komplex und löst das Silbersalz auf. So arbeitet das Fixierbad beim Entwickeln von Fotos.")
                if "S2O3" not in n:
                    break
    # Fehling-Probe
    if "Glc" in n and ph > 10.5 and i.t > 45:
        for k in ("CuOH2", "Cu"):
            if k in n:
                x = i._umsatz(0.012 * math.exp(0.05 * (min(i.t, 100) - 60)) * n[k] * dt, {k: 2, "Glc": 1}, {"Cu2O": 1, "Glucs": 1, "H2O": 2}, -100, 0.6)
                if x > 0:
                    i.melde("fehling", 0.2 + x / dt * 3e3, "2 Cu²⁺ + C₆H₁₂O₆ + 5 OH⁻ → Cu₂O↓ + C₆H₁₁O₇⁻ + 3 H₂O", "Traubenzucker reduziert Kupfer(II) in der Wärme zu ziegelrotem Kupfer(I)-oxid: die Fehling-Probe.")
    # Mangan(II)-hydroxid und Eisen(II)-carbonat werden an der Luft braun
    if "MnOH2" in n:
        x = i._umsatz(0.02 * ruehr * n["MnOH2"] * dt, {"MnOH2": 1}, {"MnO2": 1, "H2O": 1})
        if x > 1e-9:
            i.melde("mnluft", 0.2, "2 Mn(OH)₂ + O₂ → 2 MnO₂↓ + 2 H₂O", "Luftsauerstoff färbt das helle Manganhydroxid braun.")
    if "SO3" in n:
        i._umsatz(1.5e-5 * ruehr * n["SO3"] * dt, {"SO3": 1}, {"SO4": 1})
    if "H2O2" in n and "Cu" in n and "NH3" in n:
        x = i._umsatz(0.05 * n["H2O2"] * dt * heiss, {"H2O2": 2}, {"H2O": 2}, -196, 0.3)
        i.gas_frei("O2", x)
        if x > 0:
            i.melde("h2o2cu", 0.3, "2 H₂O₂ → 2 H₂O + O₂↑", "Der Kupferkomplex zersetzt Wasserstoffperoxid katalytisch.")
    # Ester und Seife
    if "EtOH" in n and "Ac" in n and ph < 1.5 and i.t > 40:
        x = i._umsatz(0.0012 * heiss * min(n["EtOH"], sp.frei.get("HAc", 0.0) * v) * dt, {"EtOH": 1, "Ac": 1}, {"EtAc": 1, "H2O": 1}, 0, 0.3)
        if x > 1e-9:
            i.melde("ester", 0.4, "CH₃COOH + C₂H₅OH ⇌ CH₃COOC₂H₅ + H₂O", "Unter Säurekatalyse entsteht Essigsäureethylester, er riecht nach Klebstoff und Früchten.")
    if "Oel" in n and "Na" in n and sp.OH > 0.3 and i.t > 55:
        x = i._umsatz(min(0.004 * heiss * (0.2 + i.ruehren + i.emulsion) * n["Oel"] * dt, 0.3 * sp.OH * v / 3), {"Oel": 1, "Na": 3}, {"Tensid": 3, "Glyc": 1}, -40, 0.5)
        if x > 1e-10:
            i.emulsion = max(i.emulsion, 0.6)
            i.melde("seife", 0.4, "Fett + 3 NaOH → 3 Seife + Glycerin", "Heiße Lauge verseift das Öl. Seife und Glycerin entstehen, die Mischung wird trüb und schäumt.")
    # Iodkristalle lösen sich: wenig in Wasser, gut mit Iodid, in Alkohol und Benzin
    if "I2_s" in n:
        aufnahme = (0.0013 + 0.8 * i.c("I")) * v + sum(i[k] * MISCHBAR[k] for k in ("EtOH", "MeOH", "PrOH", "Aceton") if k in MISCHBAR) / 1000 * 0.9 + _unpolar(i) / 1000 * 0.06
        x = min(n["I2_s"], max(0.0, aufnahme - i["I2"])) * (1 - math.exp(-0.15 * ruehr * dt))
        if x > 1e-10:
            i.add("I2_s", -x)
            i.add("I2", x)
            i.melde("iodloest", 0.3, "I₂ (fest) ⇌ I₂ (gelöst)", "Iod löst sich in Wasser kaum, mit Kaliumiodid, Alkohol oder Benzin aber gut.")
    if (i["I2"] > 0 or i["Br2"] > 0) and _unpolar(i) > 0:
        i.uhr["ausschuetteln"] = min(1.0, i.uhr.get("ausschuetteln", 0.0) + dt * (0.01 + 1.3 * i.ruehren))
        if i.uhr["ausschuetteln"] > 0.3:
            i.melde("extraktion", 0.4, ("I₂" if i["I2"] > i["Br2"] else "Br₂") + " (Wasser) ⇌ " + ("I₂" if i["I2"] > i["Br2"] else "Br₂") + f" ({_loesungsmittel(i)})",
                    f"Das Halogen löst sich viel besser in {_loesungsmittel(i)} und wandert in die {'untere' if i.v_schwer() > 0 else 'obere'} Schicht" + (", Iod wird dabei violett." if i["I2"] > i["Br2"] else "."))
    # Glycerin und Permanganat entzünden sich von selbst
    if "KMnO4" in n and not i.halt and i["Glyc"] > 2e-3 and i["Glyc"] * 73 > 3 * i["H2O"] * 18:
        i.uhr["glyc"] = i.uhr.get("glyc", 0.0) + dt * math.exp(0.05 * (min(i.t, 200) - 22)) / 14.0
        i.melde("glycstart", 0.2, "KMnO₄ + Glycerin: warten …", "Erst passiert nichts. Die Reaktion erwärmt sich selbst, bis sie zündet.")
        if i.uhr["glyc"] > 1:
            x = i._umsatz(0.35 * dt * n["KMnO4"] + 1e-6, {"KMnO4": 1, "Glyc": 0.2857}, {"K2CO3": 0.5, "Mn2O3": 0.5}, 0, 0.9)
            if x > 0:
                i.gas_frei("CO2", 0.357 * x)
                i.dampf["H2O"] = i.dampf.get("H2O", 0.0) + 1.14 * x
                i.t = max(i.t, min(i.t + x * 6.4e5 / i.kapazitaet(), 700))
                i.glut = 1.0
                i.lohe = [7.0 + min(6.0, x / dt * 2000), 0.35, (0.72, 0.42, 1.0, 0.75), 1.0]
                i.melde("glycbrand", 1.0, "14 KMnO₄ + 4 C₃H₅(OH)₃ → 7 K₂CO₃ + 7 Mn₂O₃ + 5 CO₂↑ + 16 H₂O↑", "Das Gemisch entzündet sich ganz ohne Streichholz und brennt mit violetter Flamme.")


def _unpolar(i):
    """ml Lösungsmittel, die sich nicht mit Wasser mischen (ohne Speiseöl)."""
    return i.v_oel() - i["Oel"] * OBEN["Oel"] + i.v_schwer()


def _loesungsmittel(i):
    k = max((k for k in i.n if (k in OBEN or k in UNTEN) and k != "Oel"), key=lambda q: i[q], default="Bzn")
    return "Benzin" if k == "Bzn" else TEILCHEN[k].name


def nass(i, dt):
    """Alle Reaktionen mit Flüssigkeit."""
    n = i.n
    if "I2_s" in n and i.v_wasser() < 0.05 and _unpolar(i) > 0.4:   # Iod in reinem Lösungsmittel
        x = min(n["I2_s"], max(0.0, _unpolar(i) / 1000 * 0.06 - i["I2"])) * (1 - math.exp(-0.15 * (1 + 2 * i.ruehren) * dt))
        if x > 1e-10:
            i.add("I2_s", -x)
            i.add("I2", x)
            i.melde("iodloest", 0.3, "I₂ (fest) ⇌ I₂ (gelöst)", f"Iod löst sich in {_loesungsmittel(i)} mit violetter Farbe.")
    if len(n) < 2 and "H2SO4" not in n:
        return
    _schwefelsaeure(i, dt)
    v = i.v_wasser() / 1000
    if v < 5e-5:
        return
    sp = i.spezies()
    heiss = math.exp(0.05 * (min(i.t, 105) - 25))
    ruehr = 1 + 2 * i.ruehren
    if i["H2SO4"] <= 0.5 * i["H2O"]:
        _alkali(i, dt, sp, v)
        _hydrolyse(i, dt, sp, v, heiss)
        sp = i.spezies()
        _metalle(i, dt, sp, v, heiss, ruehr)
        sp = i.spezies()
        _redox(i, dt, sp, v, heiss, ruehr)
        sp = i.spezies()
    _besondere(i, dt, sp, v, heiss, ruehr)
    _entweichen(i, dt, i.spezies(), v, heiss)


# ====================================================================== Trockene Reaktionen
@dataclass(frozen=True)
class Regel:
    """Reaktion ohne Wasser. Eine selbstlaufende Regel brennt nach dem Zünden durch, die anderen brauchen dauernd Hitze."""
    key: str
    minus: dict
    plus: dict
    T: float                              # Zündtemperatur in °C
    dH: float                             # kJ je Formelumsatz
    tempo: float                          # Anteil je s
    gl: str
    text: str
    gas: dict = field(default_factory=dict)
    dampf: float = 0.0                    # mol Wasserdampf
    selbst: bool = False
    luft: bool = False                    # braucht Sauerstoff aus der Luft
    art: str = ""                         # 'glut', 'blitz', 'flamme', 'thermit', 'vulkan'
    farbe: tuple = (1.0, 0.6, 0.25, 0.0)  # Flamme: Farbe und Stärke der Färbung
    tmax: float = 900.0
    schmelze: float = 0.0                 # mol Wasser, das am Ende flüssig übrig bleibt


R = Regel
REGELN = []


def _regel(minus, plus, T, dH, tempo, text, gas=None, dampf=0.0, luft_o2=0.0, **k):
    gas = gas or {}
    links = " + ".join([_seite(minus)] + ([_z(luft_o2, "O₂")] if luft_o2 else []))
    rechts = " + ".join(x for x in (_seite(plus), _seite({}, gas, pfeile=True), _z(dampf, "H₂O↑") if dampf else "", _z(k["schmelze"], "H₂O") if k.get("schmelze") else "") if x)
    REGELN.append(R("+".join(minus) + ("+O2" if luft_o2 else "") + ">" + "+".join([*plus, *gas]), minus, plus, T, dH, tempo, f"{links} → {rechts}", text, gas, dampf, luft=bool(luft_o2), **k))


def _regeln():
    # Verbrennung an der Luft
    _regel({"S_p": 1}, {}, 240, -297, 0.10, "Schwefel schmilzt und verbrennt mit blauer Flamme zu stechendem Schwefeldioxid.", {"SO2": 1}, luft_o2=1, selbst=True, art="flamme", farbe=(0.18, 0.30, 1.0, 0.9), tmax=420)
    _regel({"C_p": 1}, {}, 420, -394, 0.025, "Kohle glüht und verbrennt zu Kohlenstoffdioxid.", {"CO2": 1}, luft_o2=1, selbst=True, art="glut", tmax=750)
    _regel({"Fe_p": 3}, {"Fe3O4": 1}, 320, -1118, 0.10, "Eisenpulver glimmt durch und sprüht Funken. Weil es Sauerstoff bindet, wird es dabei schwerer.", luft_o2=2, selbst=True, art="glut", tmax=900)
    _regel({"Zn_p": 2}, {"ZnO": 2}, 500, -700, 0.25, "Zinkpulver verbrennt mit blaugrünem Licht zu weißem Zinkoxid.", luft_o2=1, selbst=True, art="blitz", farbe=(0.35, 1.0, 0.75, 0.6), tmax=1000)
    _regel({"Al_p": 4}, {"Al2O3": 2}, 640, -3352, 0.7, "Aluminiumpulver verbrennt mit grellem weißem Licht.", luft_o2=3, selbst=True, art="blitz", farbe=(1, 1, 0.95, 0.8), tmax=1300)
    _regel({"Cu_p": 2}, {"CuO": 2}, 280, -314, 0.02, "Kupfer läuft in der Hitze schwarz an, es entsteht Kupferoxid.", luft_o2=1)
    _regel({"Cu_s": 2}, {"CuO": 2}, 300, -314, 0.0015, "Der Kupferdraht läuft schwarz an.", luft_o2=1)
    _regel({"Pb_s": 2}, {"PbO": 2}, 420, -438, 0.004, "Blei schmilzt und bekommt eine gelbe Oxidhaut.", luft_o2=1)
    _regel({"Sn_s": 1}, {"SnO2": 1}, 420, -581, 0.003, "Zinn schmilzt und wird langsam zu weißem Zinnoxid.", luft_o2=1)
    _regel({"Na_s": 2}, {"Na2O2": 1}, 130, -511, 0.12, "Natrium schmilzt und verbrennt mit gelber Flamme zu Natriumperoxid.", luft_o2=1, selbst=True, art="flamme", farbe=(1.0, 0.62, 0.08, 1.0), tmax=700)
    _regel({"K_s": 1}, {"KO2": 1}, 90, -285, 0.20, "Kalium verbrennt mit violetter Flamme zu Kaliumhyperoxid.", luft_o2=1, selbst=True, art="flamme", farbe=(0.72, 0.42, 1.0, 1.0), tmax=700)
    _regel({"Li_s": 4}, {"Li2O": 2}, 190, -1196, 0.12, "Lithium verbrennt mit roter Flamme zu Lithiumoxid.", luft_o2=1, selbst=True, art="flamme", farbe=(1.0, 0.10, 0.16, 1.0), tmax=900)
    _regel({"Ca_s": 2}, {"CaO": 2}, 400, -1270, 0.12, "Calcium verbrennt mit ziegelroter Flamme zu Calciumoxid.", luft_o2=1, selbst=True, art="flamme", farbe=(1.0, 0.34, 0.10, 1.0), tmax=1000)
    # Metall und Schwefel
    for m, p, a, b, dh, r, art, tx in (("Fe_p", "FeS", 1, 1, -100, 0.14, "glut", "Einmal gezündet, glüht das Gemisch von selbst durch. Aus zwei Elementen wird die Verbindung Eisensulfid."),
                                       ("Zn_p", "ZnS", 1, 1, -206, 1.6, "blitz", "Zink und Schwefel reagieren schlagartig mit grünlichem Blitz und dichtem Rauch."),
                                       ("Mg_p", "MgS", 1, 1, -346, 2.0, "blitz", "Magnesium und Schwefel reagieren blitzartig."), ("Cu_p", "CuS", 1, 1, -53, 0.10, "glut", "Kupfer glüht im Schwefeldampf auf, es entsteht schwarzes Kupfersulfid."),
                                       ("Al_p", "Al2S3", 2, 3, -724, 0.9, "blitz", "Aluminium und Schwefel reagieren grell zu Aluminiumsulfid."), ("Pb_p", "PbS", 1, 1, -100, 0.10, "glut", "Es entsteht schwarzes Bleisulfid.")):
        _regel({m: a, "S_p": b}, {p: 1}, 430, dh, r, tx, selbst=True, art=art, farbe=(0.7, 1.0, 0.7, 0.5) if art == "blitz" else (1.0, 0.6, 0.25, 0.0), tmax=1200 if art == "blitz" else 900)
    # Metall und Iod: Wasser oder Wärme startet
    for m, p, a, b, dh in (("Al_p", "AlI3", 2, 3, -628), ("Zn_p", "ZnI2", 1, 1, -208), ("Mg_p", "MgI2", 1, 1, -364)):
        _regel({m: a, "I2_s": b}, {p: 2 if a == 2 else 1}, 115, dh, 0.35, "Metall und Iod reagieren heftig, die Hitze lässt überschüssiges Iod als violetten Dampf aufsteigen.", selbst=True, art="iod", farbe=(0.8, 0.35, 1.0, 0.8), tmax=700)
    # Metalloxide mit unedleren Metallen und Kohle: Bildungswärme je Sauerstoff entscheidet
    oxide = {"CuO": (1, "Cu_p", 1, -157), "Fe2O3": (3, "Fe_p", 2, -275), "PbO": (1, "Pb_p", 1, -219), "MnO2": (2, "Mn_p", 1, -260), "Cr2O3": (3, "Cr_p", 2, -380), "SnO2": (2, "Sn_p", 1, -290), "ZnO": (1, "Zn_p", 1, -350)}
    mittel = {"Al_p": ("Al2O3", 3, 2, -559, "Aluminium"), "Mg_p": ("MgO", 1, 1, -602, "Magnesium"), "Zn_p": ("ZnO", 1, 1, -350, "Zink"), "Fe_p": ("Fe2O3", 3, 2, -275, "Eisen")}
    for ox, (no, met, nm, ho) in oxide.items():
        for r, (prod, po, pm, hr, name) in mittel.items():
            if hr > ho - 60 or met == r:
                continue
            k = no * po // math.gcd(no, po)               # gleich viel Sauerstoff auf beiden Seiten
            a, b = k // po * pm, k // no
            dh = k * (hr - ho)
            wild = r in ("Al_p", "Mg_p")
            _regel({ox: b, r: a}, {prod: k // po, met: b * nm}, (900 if r == "Al_p" else 700) if wild else 520, dh, 1.1 if wild else 0.10,
                   (f"{name} entreißt dem Oxid den Sauerstoff. Gleißend hell entsteht flüssiges Metall, über 2000 °C heiß (Thermitverfahren)." if wild else
                    f"{name} entzieht dem Oxid den Sauerstoff, das Gemisch glüht durch."), selbst=True, art="thermit" if wild else "glut", farbe=(1.0, 0.85, 0.55, 0.7), tmax=2200 if wild else 950)
        if ox in ("CuO", "PbO", "Fe2O3", "SnO2"):
            T = {"CuO": 450, "PbO": 500, "Fe2O3": 720, "SnO2": 640}[ox]
            _regel({ox: 2 if no % 2 else 1, "C_p": no if no % 2 else no / 2}, {met: 2 * nm if no % 2 else nm}, T, 0, 0.05, "Kohlenstoff reduziert das Metalloxid zum Metall. So arbeiten Hochöfen seit Jahrtausenden.",
                   {"CO2": no if no % 2 else no / 2}, art="glut")
    # Zersetzung in der Hitze
    for m, p, T, dh, r, tx, gas, dampf in (
            ({"CuCO3": 1}, {"CuO": 1}, 200, 45, 0.05, "Das grüne Carbonat wird schwarz und gibt Kohlenstoffdioxid ab.", {"CO2": 1}, 0), ({"CuOH2": 1}, {"CuO": 1}, 80, 50, 0.05, "Das blaue Hydroxid wird schwarz.", {}, 1),
            ({"CaCO3": 1}, {"CaO": 1}, 700, 178, 0.02, "Kalk wird gebrannt, es entsteht Branntkalk.", {"CO2": 1}, 0), ({"Marmor": 1}, {"CaO": 1}, 700, 178, 0.01, "Kalk wird gebrannt, es entsteht Branntkalk.", {"CO2": 1}, 0),
            ({"MgCO3": 1}, {"MgO": 1}, 380, 100, 0.04, "Magnesiumcarbonat wird zu Oxid.", {"CO2": 1}, 0), ({"ZnCO3": 1}, {"ZnO": 1}, 300, 71, 0.04, "Zinkcarbonat wird zu Oxid.", {"CO2": 1}, 0),
            ({"PbCO3": 1}, {"PbO": 1}, 320, 88, 0.04, "Das weiße Bleicarbonat wird gelb.", {"CO2": 1}, 0), ({"FeOH3": 2}, {"Fe2O3": 1}, 220, 70, 0.04, "Eisenhydroxid wird zu rotem Eisenoxid.", {}, 3),
            ({"AlOH3": 2}, {"Al2O3": 1}, 260, 180, 0.03, "Aluminiumhydroxid gibt Wasser ab.", {}, 3), ({"ZnOH2": 1}, {"ZnO": 1}, 130, 60, 0.05, "Zinkhydroxid gibt Wasser ab.", {}, 1),
            ({"MgOH2": 1}, {"MgO": 1}, 340, 81, 0.04, "Magnesiumhydroxid gibt Wasser ab.", {}, 1), ({"CaOH2": 1}, {"CaO": 1}, 540, 109, 0.03, "Löschkalk gibt sein Wasser wieder ab.", {}, 1),
            ({"CrOH3": 2}, {"Cr2O3": 1}, 260, 100, 0.03, "Chromhydroxid wird zu grünem Oxid.", {}, 3), ({"Ag2O": 2}, {"Ag_p": 4}, 280, 62, 0.06, "Silberoxid zerfällt: Zurück bleibt Silber, Sauerstoff entweicht.", {"O2": 1}, 0),
            ({"Ag2CO3": 2}, {"Ag_p": 4}, 260, 160, 0.05, "Silbercarbonat zerfällt bis zum Metall.", {"CO2": 2, "O2": 1}, 0),
            ({"KMnO4": 2}, {"K2MnO4": 1, "MnO2": 1}, 235, 20, 0.05, "Kaliumpermanganat gibt knisternd reinen Sauerstoff ab.", {"O2": 1}, 0), ({"KNO3": 2}, {"KNO2": 2}, 420, 250, 0.03, "Geschmolzener Salpeter gibt Sauerstoff ab.", {"O2": 1}, 0),
            ({"PbNO3s": 2}, {"PbO": 2}, 460, 600, 0.05, "Bleinitrat zerfällt knisternd und gibt braunes Stickstoffdioxid ab.", {"NO2": 4, "O2": 1}, 0),
            ({"CuNO3": 2}, {"CuO": 2}, 180, 420, 0.05, "Kupfernitrat wird schwarz und gibt braunes Stickstoffdioxid ab.", {"NO2": 4, "O2": 1}, 6), ({"ZnNO3": 2}, {"ZnO": 2}, 340, 500, 0.05, "Zinknitrat zerfällt unter braunem Gas.", {"NO2": 4, "O2": 1}, 12),
            ({"AgNO3s": 2}, {"Ag_p": 2}, 440, 310, 0.05, "Silbernitrat zerfällt bis zum Metall.", {"NO2": 2, "O2": 1}, 0),
            ({"NH4Cl": 1}, {}, 330, 176, 0.05, "Ammoniumchlorid zerfällt in zwei Gase, die an kühleren Stellen wieder als weißer Rauch zusammenfinden.", {"NH3g": 1, "HCl": 1}, 0),
            ({"Glc_s": 1}, {"C_p": 6}, 190, 0, 0.03, "Zucker wird braun, dann schwarz: Er spaltet Wasser ab und verkohlt.", {}, 6), ({"CoCl2": 1}, {"CoCl2w": 1}, 110, 300, 0.05, "Das rosa Salz verliert sein Kristallwasser und wird blau.", {}, 6),
            ({"OxH2": 1}, {}, 165, 200, 0.05, "Oxalsäure zerfällt vollständig zu Gasen.", {"CO": 1, "CO2": 1}, 3), ({"FeSO4": 4}, {"Fe2O3": 2}, 500, 1000, 0.03, "Eisensulfat hinterlässt rotes Eisenoxid.", {"SO2": 4, "O2": 1}, 28),
            ({"NaHSO4": 2}, {"Na2SO4": 1}, 320, 100, 0.0, "", {}, 1)):
        if r:
            _regel(m, p, T, dh, r, tx, gas, dampf)
    _regel({"NH4Cr": 1}, {"Cr2O3": 1}, 190, -300, 0.09, "Ein kleiner Vulkan: Glühende Funken fliegen, und grüne Chromoxid-Asche quillt auf ein Vielfaches auf.", {"N2": 1}, 4, selbst=True, art="vulkan", tmax=520)
    # Feste Salze mit festen Basen
    _regel({"BaOH2": 1, "NH4Cl": 2}, {"BaCl2": 1}, -50, 63, 0.10, "Zwei feste Stoffe verflüssigen sich beim Mischen und kühlen auf weit unter null ab. Ammoniak ist zu riechen.", {"NH3g": 2}, schmelze=8)
    _regel({"CaOH2": 1, "NH4Cl": 2}, {"CaCl2": 1}, 60, 80, 0.03, "Die Base verdrängt Ammoniak aus seinem Salz.", {"NH3g": 2}, 2)
    _regel({"NaOHs": 1, "NH4Cl": 1}, {"NaCl": 1}, 40, -10, 0.05, "Die Base verdrängt Ammoniak aus seinem Salz.", {"NH3g": 1}, 1)


_regeln()
REGEL_NACH_KEY = {r.key: r for r in REGELN}
# Metall in Chlorgas: Metall -> (Salz, Cl₂ je Metall, Temperatur, Farbe)
IN_CHLOR = {"Na_s": ("NaCl", 0.5, 60, (1.0, 0.62, 0.08, 1.0)), "K_s": ("KCl", 0.5, 20, (0.72, 0.42, 1.0, 1.0)), "Fe_p": ("FeCl3w", 1.5, 150, (1.0, 0.45, 0.1, 0.3)), "Cu_p": ("CuCl2", 1.0, 150, (0.1, 1.0, 0.55, 0.8)),
            "Al_p": ("AlCl3", 1.5, 150, (1, 1, 0.95, 0.6)), "Zn_p": ("ZnCl2", 1.0, 150, (0.5, 0.9, 0.8, 0.5)), "Mg_p": ("MgCl2", 1.0, 150, (1, 1, 0.95, 0.8))}


def sauerstoff(i):
    """Sauerstoffanteil im Gasraum, 0,21 an der Luft."""
    fremd = min(1.0, sum(x for k, x in i.kopf.items() if k != "O2"))
    o2 = i.kopf.get("O2", 0.0)
    return max(0.0, 1 - fremd - o2) * 0.21 + o2


def _wirkung(i, r, x, dt):
    """Sichtbares zu einer trockenen Reaktion."""
    kraft = min(1.0, x / dt * abs(r.dH) / 6.0)
    if r.art == "glut":
        i.glut = max(i.glut, 0.9)
        if r.luft and "Fe_p" in r.minus:
            i.ereignisse.append(("funken", 0.25, dict(farbe=(1.0, 0.75, 0.35))))
    elif r.art == "flamme":
        i.lohe = [2.5 + 5.0 * kraft, 0.45, r.farbe, 1.0]
        i.glut = max(i.glut, 0.2)
    elif r.art == "blitz":
        i.glut = 1.0
        i.lohe = [5.0 + 7.0 * kraft, 0.1, r.farbe, 1.0]
        i.ereignisse.append(("blitz", 0.5 + 0.5 * kraft, dict(farbe=r.farbe[:3])))
    elif r.art == "thermit":
        i.glut = 1.0
        i.lohe = [8.0 + 6.0 * kraft, 0.0, r.farbe, 1.0]
        i.ereignisse.append(("thermit", 1.0, dict(farbe=(1.0, 0.85, 0.5))))
    elif r.art == "vulkan":
        i.glut = 1.0
        i.ereignisse.append(("vulkan", 1.0, dict(farbe=(1.0, 0.55, 0.15))))
    elif r.art == "iod":
        i.glut = max(i.glut, 0.6)
        i.lohe = [4.0 + 4.0 * kraft, 0.3, r.farbe, 1.0]


def _im_gemisch(n):
    """Feststoffe, die im Gefäß einen Reaktionspartner haben."""
    aus = set()
    for r in REGELN:
        if len(r.minus) > 1 and r.T > 0 and all(n.get(k, 0.0) > 2e-5 for k in r.minus):
            aus.update(r.minus)
    return aus


def trocken(i, dt):
    """Verbrennen, Zersetzen und Reaktionen zwischen Feststoffen."""
    n = i.n
    fluessig = i.volumen() > 0.4
    if fluessig:
        if i.brand:
            i.brand.clear()
            i.melde("geloescht", 0.3, "Glut gelöscht", "Die Flüssigkeit kühlt den Stoff unter seine Zündtemperatur.")
        # Wassertropfen als Starter für Metall und Iod
        if "I2_s" in n and i.v_wasser() < 6:
            for r in REGELN:
                if r.art == "iod" and all(k in n for k in r.minus):
                    i.uhr["iodstart"] = i.uhr.get("iodstart", 0.0) + dt / 4.0
                    if i.uhr["iodstart"] > 1:
                        i.dampf["H2O"] = i.dampf.get("H2O", 0.0) + i["H2O"]
                        i.n.pop("H2O", None)
                        i._sp = None
                        i.brand[r.key] = 1.0
        return
    if "I2_s" in n and i.t > 55:                          # Iod sublimiert
        x = min(n["I2_s"], n["I2_s"] * 0.0006 * (i.t - 50) * dt + 1e-7)
        i.add("I2_s", -x)
        i.dunst["I2g"] = i.dunst.get("I2g", 0.0) + x * GASVOL
        i.melde("sublimation", 0.4, "I₂ (fest) → I₂ (Gas)", "Iod geht ohne zu schmelzen in violetten Dampf über und schlägt sich kalt wieder als Kristalle nieder.")
    if not any(k in FEST for k in n):
        return
    if i.halt or _brandgemisch(n) or n.keys() & ALKALIMETALL and n.keys() & ({"S_p", "I2_s"} | HALOGENIERT):
        i.brand.clear()                                   # gesperrt: auch Erhitzen und Zünden bringen nichts in Gang
        return
    o2 = sauerstoff(i)
    vergeben = _im_gemisch(n)
    schmilzt = False
    for r in REGELN:
        if any(k not in n for k in r.minus):
            i.brand.pop(r.key, None)
            continue
        if r.luft and any(k in vergeben for k in r.minus):    # im Gemisch reagiert der Partner, nicht die Luft
            i.brand.pop(r.key, None)
            continue
        an = r.key in i.brand
        if not an and i.t < r.T:
            continue
        if r.luft and o2 < 0.10:
            if an:
                del i.brand[r.key]
                i.melde("erstickt:" + r.key, 0.3, "Ohne Sauerstoff keine Verbrennung", "Dem Feuer fehlt Sauerstoff, es geht aus.")
            continue
        if r.selbst and not an:
            i.brand[r.key] = 1.0
        f = 1.0
        if not r.selbst and r.T > 0:
            f = min(3.0, 0.15 + (i.t - r.T) / 60.0)
        if r.luft:
            f *= min(3.5, o2 / 0.21) ** 1.2
        lim = _verfuegbar(r.minus, n)
        x = min(lim, lim * (1 - math.exp(-r.tempo * f * dt)) + (2e-6 * dt if r.selbst else 0.0))
        if lim < 2e-7:
            x = lim
        x = i._umsatz(x, r.minus, r.plus, 0, 1.0)
        if x <= 0:
            continue
        q = -r.dH * 1000 * x / i.kapazitaet()
        i.t = max(i.t, min(i.t + q, r.tmax)) if q > 0 else i.t + max(q, -0.25 * max(i.t - r.T, 4.0) if r.T > 0 else -4.0 * dt * 3)
        for g, z in r.gas.items():
            i.gas_frei(g, z * x)
        if r.schmelze:
            schmilzt = lim > 2e-4
            i.uhr["schmelze"] = i.uhr.get("schmelze", 0.0) + r.schmelze * x
        if r.dampf:
            i.dampf["H2O"] = i.dampf.get("H2O", 0.0) + r.dampf * x * (0.15 if r.art == "vulkan" else 1.0)
        if r.art:
            _wirkung(i, r, x, dt)
        if r.art == "iod" and "I2_s" in n:                # die Hitze treibt Iod aus
            y = min(n["I2_s"], 0.25 * x + 0.02 * n["I2_s"] * dt)
            i.add("I2_s", -y)
            i.dunst["I2g"] = i.dunst.get("I2g", 0.0) + y * GASVOL
        i.melde(r.key, 0.2 + x / dt * 1e3, r.gl, r.text)
    if i.uhr.get("schmelze", 0.0) > 0 and not schmilzt:
        i.add("H2O", i.uhr.pop("schmelze"))


def gasraum(i, dt):
    """Reaktionen der Gase über dem Inhalt."""
    k = i.kopf
    n = i.n
    raum = max(i.luftraum, 5.0)
    for s, (gas, p) in DAEMPFE.items():                   # Dämpfe brennbarer Flüssigkeiten
        if n.get(s, 0.0) > 1e-4 and i.feuer <= 0:
            if s in MISCHBAR:
                p *= min(1.0, 1.6 * n[s] / sum(x for q, x in n.items() if q in MISCHBAR and q != "H2SO4"))
            ziel = min(0.6, p * math.exp(0.05 * (min(i.t, 80) - 20)))
            k[gas] = k.get(gas, 0.0) + (ziel - k.get(gas, 0.0)) * min(1.0, dt * 0.3)
    if not k:
        return
    o2 = sauerstoff(i)
    if k.get("NO", 0) > 1e-4 and o2 > 0.02:
        x = min(k["NO"], 2 * o2) * (1 - math.exp(-1.2 * dt))
        k["NO"] -= x
        k["NO2"] = min(1.0, k.get("NO2", 0.0) + x)
        i.melde("noluft", 0.3, "2 NO + O₂ → 2 NO₂", "Farbloses Stickstoffmonooxid wird an der Luft sofort zu braunem Stickstoffdioxid.")
    if k.get("NH3g", 0) > 1e-3 and k.get("HCl", 0) > 1e-3:
        x = min(k["NH3g"], k["HCl"]) * (1 - math.exp(-2 * dt))
        k["NH3g"] -= x
        k["HCl"] -= x
        i.add("NH4Cl", x * raum / GASVOL)
        i.ereignisse.append(("nebel", min(1.0, x / dt * 4), dict(farbe=(0.96, 0.96, 0.97))))
        i.melde("salmiak", 0.6, "NH₃ + HCl → NH₄Cl", "Zwei farblose Gase bilden weißen Rauch aus feinsten Ammoniumchlorid-Kristallen.")
    if k.get("H2S", 0) > 2e-3 and k.get("SO2", 0) > 2e-3:
        x = min(k["H2S"] / 2, k["SO2"]) * (1 - math.exp(-0.8 * dt))
        k["H2S"] -= 2 * x
        k["SO2"] -= x
        i.add("S", 3 * x * raum / GASVOL)
        i.melde("claus", 0.5, "2 H₂S + SO₂ → 3 S↓ + 2 H₂O", "Die beiden giftigen Gase bilden gelben Schwefel, so entschwefelt man Erdgas.")
    if i.volumen() > 0.4:
        return
    red = [(g, k[g]) for g in ("H2", "CO") if k.get(g, 0) > 0.05]
    for g, anteil in red:                                 # heiße Oxide werden vom Gas reduziert
        for ox, (met, z, T) in {"CuO": ("Cu_p", 1, 230), "PbO": ("Pb_p", 1, 320), "Fe2O3": ("Fe_p", 3, 420)}.items():
            if ox in n and i.t > T:
                mol = anteil * raum / GASVOL
                x = min(0.25 * dt * mol / z, 0.2 * n[ox])
                x = i._umsatz(x, {ox: 1}, {met: 1 if ox != "Fe2O3" else 2}, -80, 0.5)
                k[g] = max(0.0, k[g] - x * z * GASVOL / raum)
                if g == "H2":
                    i.dampf["H2O"] = i.dampf.get("H2O", 0.0) + x * z
                i.glut = max(i.glut, 0.35)
                i.melde(f"red:{ox}:{g}", 0.4, f"{FEST[ox].formel} + {_z(z, GASE[g][1])} → {_z(1 if ox != 'Fe2O3' else 2, FEST[met].formel)} + {_z(z, 'H₂O' if g == 'H2' else 'CO₂')}", f"{GASE[g][0]} nimmt dem heißen Oxid den Sauerstoff ab, zurück bleibt das Metall.")
    if k.get("Cl2", 0) > 0.08:
        for met, (salz, cl, T, farbe) in IN_CHLOR.items():
            if met in n and (i.t > T or i.brennt > 0 or i.uhr.get("chlor:" + met)):
                i.uhr["chlor:" + met] = 1.0
                mol = k["Cl2"] * raum / GASVOL
                x = i._umsatz(min(0.9 * dt * mol / cl, 0.5 * n[met]), {met: 1}, {salz: 1}, 0, 0.6)
                k["Cl2"] = max(0.0, k["Cl2"] - x * cl * GASVOL / raum)
                i.t = max(i.t, min(i.t + x * 4e5 / i.kapazitaet(), 700))
                i.glut = 0.8
                i.lohe = [4.0, 0.3, farbe, 1.0]
                i.ereignisse.append(("nebel", 0.5, dict(farbe=(0.62, 0.36, 0.16) if met == "Fe_p" else (0.95, 0.95, 0.95))))
                a = 2 if cl % 1 else 1
                i.melde("chlor:" + met, 0.8, f"{_z(a, FEST[met].formel)} + {_z(int(a * cl), 'Cl₂')} → {_z(a, FEST[salz].formel.split('·')[0])}", f"{FEST[met].name} verbrennt im Chlorgas zu {FEST[salz].name}.")


# ====================================================================== Feuer auf Flüssigkeiten
# Stoff -> (Flammpunkt, Selbstentzündung, kJ/mol, ml je mol, Luftanteil der Flamme, Ruß, Gleichung, Text)
DAEMPFE = {"EtOH": ("EtOHg", 0.058), "Bzn": ("Bzng", 0.046)}      # Flüssigkeit -> Dampf, Anteil in der Luft bei 20 °C
BRENNSTOFF = {
    "Bzn": (-4, 230, 4817, 146.5, 0.0, 0.8, "C₇H₁₆ + 11 O₂ → 7 CO₂ + 8 H₂O", "Benzin brennt hoch, gelb und rußend. Seine Dämpfe sind schwerer als Luft und zünden auch ein Stück entfernt."),
    "Oel": (230, 345, 34800, 956.0, 0.0, 0.6, "Fett + O₂ → CO₂ + H₂O", "Das überhitzte Öl brennt: ein Fettbrand. Niemals mit Wasser löschen, sondern den Deckel auflegen."),
    "EtOH": (15, 420, 1367, 58.4, 0.85, 0.0, "C₂H₅OH + 3 O₂ → 2 CO₂ + 3 H₂O", "Ethanol verbrennt mit blauer, kaum sichtbarer Flamme."),
    "Glyc": (180, 390, 1655, 73.1, 0.4, 0.1, "2 C₃H₈O₃ + 7 O₂ → 6 CO₂ + 8 H₂O", "Heißes Glycerin brennt mit ruhiger Flamme."),
}


def brennbar(i, t=None):
    """Obenauf liegender Brennstoff, der bei dieser Temperatur entzündbar ist, sonst None."""
    t = i.t if t is None else t
    da = [k for k in BRENNSTOFF if k in i.n]
    for k in sorted(da, key=lambda q: q in MISCHBAR):     # obere Schicht zuerst
        if i[k] * BRENNSTOFF[k][3] < 0.15:
            continue
        flamm = BRENNSTOFF[k][0]
        if k in MISCHBAR:
            if i.v_oel() > 0.3:
                continue
            masse = i[k] * TEILCHEN[k].M
            w = masse / max(sum(x * TEILCHEN[q].M for q, x in i.n.items() if q in MISCHBAR), 1e-9)
            if w < (0.33 if i.feuer <= 0 else 0.22):
                continue
            flamm += (1 - w) * 25
        if t >= flamm:
            return k
    return None


def feuer(i, dt):
    if i.halt:
        i.feuer = 0.0
        return
    k = brennbar(i)
    if i.feuer <= 0:
        if k is not None and i.t > BRENNSTOFF[k][1] and i.offen:
            i.feuer = 0.1
            i.melde("selbst:" + k, 0.8, "Selbstentzündung", f"{TEILCHEN[k].name} ist heißer als seine Zündtemperatur und entzündet sich ohne Funken.")
        else:
            return
    o2 = sauerstoff(i) + (0.0 if i.offen else -0.2)
    if k is None or o2 < 0.10:
        i.feuer -= dt * 1.4
        if i.feuer <= 0:
            i.feuer = 0.0
            i.uhr.pop("brennstoff", None)
            if o2 < 0.10 and k is not None:
                i.melde("flamme_erstickt", 0.4, "Feuer erstickt", "Ohne Sauerstoff geht die Flamme aus.")
                i.gemeldet.discard("flamme_erstickt")
        return
    flamm, _selbst, dh, molvol, luft, russ, gl, tx = BRENNSTOFF[k]
    wild = k in OBEN and k != "Oel"
    i.feuer = min(1.0, i.feuer + dt * (1.4 if wild else 0.8))
    ml = 0.010 * i.flaeche * i.feuer * (1.5 if wild else 1.0) * dt * min(2.5, o2 / 0.21)
    x = min(i[k], ml / molvol + 1e-7)
    i.add(k, -x)
    grenze = 380.0 if k in ("Oel", "Glyc") else i.siedetemperatur() - 1 if k == "EtOH" else SIEDE[k][0] - 3 if k in SIEDE else 95.0
    if i.t < grenze:
        i.t = min(grenze, i.t + x * dh * 1000 * 0.05 / i.kapazitaet())
    farbe = (1.0, 0.6, 0.25, 0.0)
    if k in MISCHBAR:                                     # gelöste Salze färben die Flamme
        best = max(((i[q] * (3 if q == "Na" else 1), q) for q in FLAMMEN if i[q] > 1e-5), default=None)
        salz = max(((n_, q) for s, n_ in i.n.items() if s in FEST for q in FEST[s].ionen if q in FLAMMEN), default=None)
        q = best[1] if best else salz[1] if salz else None
        if q:
            farbe = (*FLAMMEN[q][0], 0.9)
    gross = math.sqrt(max(i.flaeche, 1.0) / 20.0)
    i.lohe = [(5.0 + 5.0 * i.feuer) * min(1.8, 0.55 + 0.45 * gross) * (1.35 if wild else 1.0), luft, farbe, i.feuer]
    if russ and k != "EtOH":
        i.ereignisse.append(("russ", russ * i.feuer, {}))
    i.melde("feuer:" + k, 0.9, gl, tx)


def zuenden(i, t_funke=800.0):
    """Offene Flamme am Gefäß. Rückgabe: Liste der gezündeten Vorgänge."""
    zu = sperre(i)
    if zu is not None and zu[0].feuer:
        return []
    aus = []
    k = i.kopf
    o2 = sauerstoff(i)
    raum = max(i.luftraum, 5.0)
    # Gasgemisch
    gase = [(g, k.get(g, 0.0)) for g in BRENNGAS if k.get(g, 0.0) >= BRENNGAS[g][0]]
    if gase:
        g, a = max(gase, key=lambda q: q[1] * BRENNGAS[q[0]][3])
        _u, oben, bedarf, dh, gl = BRENNGAS[g]
        rein = a > oben or o2 < 0.05
        um = min(a, o2 / bedarf)                          # sofort umgesetzter Anteil
        kj = um * raum / GASVOL * dh
        i.gasflamme = g if rein else None
        for q, _a in gase:
            if not rein:
                k.pop(q, None)
        k["CO2"] = min(0.3, k.get("CO2", 0.0) + (um if g not in ("H2", "H2S") else 0.0))
        i.ereignisse.append(("gasknall", 0.12 if rein else min(1.0, 0.15 + kj / 2.2), dict(gas=g, rein=rein, kj=kj, o2=o2, titel=gl)))
        aus.append("gas:" + g)
    # Flüssigkeit
    b = brennbar(i)
    if b is not None and i.offen and o2 > 0.1 and i.feuer <= 0:
        i.feuer = 0.1
        aus.append("feuer:" + b)
    # Feststoffe
    if i.volumen() <= 0.4:
        if ("Mg_s" in i.n or "Mg_p" in i.n and "Mg_p" not in _im_gemisch(i.n)) and i.brennt <= 0 and t_funke > 620:
            i.brennt = 1.0
            aus.append("Mg")
        vergeben = _im_gemisch(i.n)
        for r in REGELN:
            if r.selbst and r.T <= t_funke and r.key not in i.brand and all(q in i.n for q in r.minus) and (not r.luft or o2 > 0.1):
                if r.luft and any(q in vergeben for q in r.minus):
                    continue
                i.brand[r.key] = 1.0
                aus.append(r.key)
    return aus


def abdecken(i):
    """Deckel oder Sand auf ein brennendes Gefäß. Rückgabe: (Titel, Text)."""
    was = i.feuer > 0 or i.gasflamme or any(REGEL_NACH_KEY[k].luft for k in i.brand if k in REGEL_NACH_KEY)
    i.feuer, i.gasflamme = 0.0, None
    for k in [k for k in i.brand if k in REGEL_NACH_KEY and REGEL_NACH_KEY[k].luft]:
        del i.brand[k]
    if i.brand:
        return "Lässt sich nicht ersticken", "Diese Reaktion bringt ihren Sauerstoff selbst mit oder braucht keinen. Abdecken hilft nicht, sie brennt bis zum Ende durch."
    i.t = min(i.t, 210.0) if i["Oel"] > 0 else i.t
    return ("Flamme erstickt", "Ohne Sauerstoff aus der Luft geht das Feuer aus.") if was else ("Hier brennt nichts", "")


def vor_zugabe(i, p):
    """Gefährliche Reihenfolge beim Zugeben: Wasser auf heißes Öl, in konzentrierte Säure, auf brennendes Metall."""
    if "ClO" in i.n or "ClO" in p.n:                      # wo Säure auf Chlorreiniger trifft, entsteht sofort Chlor
        a, b = (i, p) if "ClO" in i.n else (p, i)
        saeure = b.wasserstoffionen()[0] + (b["Ac"] + b["Cit"] if b.ph() < 6 else 0.0)
        x = a._umsatz(min(0.3 * saeure, 0.4 * a["ClO"]), {"ClO": 1, "Cl": 1}, {"Cl2aq": 1, "H2O": 1}, -20, 0.9) if saeure > 1e-6 else 0.0
        if x > 1e-7:
            i.melde("chlorgas", 0.8, "ClO⁻ + Cl⁻ + 2 H⁺ → Cl₂↑ + H₂O", "Säure setzt aus Chlorreiniger giftiges Chlorgas frei. Deshalb nie Reiniger mischen.")
    wasser = p["H2O"] * 18.07
    if i["Oel"] * 956 > 3 and i.t > 130:                  # auch einzelne Tropfen sammeln sich unter dem Öl
        i.uhr["unter_oel"] = i.uhr.get("unter_oel", 0.0) + wasser
        wasser = i.uhr["unter_oel"]
    if wasser < 0.4:
        return
    if i["Oel"] * 956 > 3 and i.t > 130:
        i.uhr["unter_oel"] = 0.0
        brennt = i.feuer > 0 or i.t > 300
        i.ereignisse.append(("fettbrand" if brennt else "spritzen", min(1.0, 0.4 + wasser / 20), dict(
            titel="Fettexplosion" if brennt else "Heißes Öl spritzt", text="Das Wasser sinkt unter das heiße Öl, verdampft schlagartig und reißt brennendes Öl als Feuerball mit. Fettbrände immer abdecken, nie mit Wasser löschen." if brennt else
            "Das Wasser sinkt unter das heiße Öl, verdampft schlagartig und reißt Tropfen mit.")))
        i.add("Oel", -0.45 * i["Oel"])
        i.t = max(100.0, i.t - 90)
    if i["H2SO4"] > 0.03 and i["H2SO4"] > 0.5 * i["H2O"] and p["H2O"] > 3 * p["H2SO4"] and not i.uhr.get("saeurespritz"):
        i.uhr["saeurespritz"] = 1.0
        i.ereignisse.append(("spritzen", min(1.0, 0.3 + i["H2SO4"]), dict(titel="Säure spritzt", text="Wasser in konzentrierte Säure: Es wird örtlich so heiß, dass es sofort siedet und Säure herausschleudert. Erst das Wasser, dann die Säure.")))
    if i.brennt > 0 or any(REGEL_NACH_KEY[k].art == "thermit" or k.startswith("Al_p") for k in i.brand if k in REGEL_NACH_KEY):
        i.ereignisse.append(("verpuffung", 0.6, dict(farbe=(1, 1, 0.92), titel="Wasser auf brennendes Metall", text="Das heiße Metall entreißt dem Wasser den Sauerstoff, der Wasserstoff verpufft sofort. Metallbrände löscht man mit trockenem Sand.")))


# ====================================================================== Gesperrte Mischungen
@dataclass(frozen=True)
class Sperre:
    """Gruppe gefährlicher Mischungen, die das Programm nicht reagieren lässt."""
    key: str
    titel: str
    grund: str
    warnung: str
    feuer: bool = True                    # auch Anzünden und Erhitzen werden angehalten


SPERREN = {q.key: q for q in (
    Sperre("cyan", "Cyan-Verbindung mit starker Säure oder starkem Oxidationsmittel",
           "Dabei können sehr giftige Gase entstehen, die man nicht sicher sieht oder riecht. Das Programm stellt diese Reaktion deshalb nicht nach.",
           "Lebensgefahr beim Einatmen. Nie mischen, nie zusammen erhitzen und Abfälle getrennt sammeln.", False),
    Sperre("ammoniak", "Halogen mit Ammoniak",
           "Aus Iod oder Brom und Ammoniak können giftige und gefährlich instabile Stoffe entstehen. Das Programm stellt diese Reaktion deshalb nicht nach.",
           "Vergiftungs- und Explosionsgefahr. Nie mischen, auch nicht in kleinen Mengen. Auch Chlorreiniger und Ammoniak gehören nie zusammen.", False),
    Sperre("saeure_organisch", "Konzentrierte oder oxidierende Säure mit organischem Stoff",
           "Solche Säuren greifen organische Stoffe an und werden dabei sehr heiß. Die Reaktion kann sich selbst beschleunigen und gefährliche Stoffe bilden, "
           "deshalb ist sie gesperrt.", "Brand- und Explosionsgefahr, schwere Verätzungen, giftige Gase. Nie mischen, auch nicht im Abfallbehälter."),
    Sperre("saeure_oxid", "Konzentrierte Schwefelsäure mit Oxidationsmittel",
           "Die Säure macht aus dem Oxidationsmittel sehr aggressive und teils instabile Stoffe. Der Verlauf lässt sich nicht verlässlich vorhersagen, deshalb ist "
           "die Reaktion gesperrt.", "Explosionsgefahr, schwere Verätzungen, giftige Dämpfe. Nie mischen und nie zusammen lagern."),
    Sperre("peroxid", "Wasserstoffperoxid mit organischem Stoff",
           "Oft passiert zuerst nichts, dann kann die Reaktion plötzlich heftig werden. Außerdem können instabile Stoffe entstehen. Deshalb ist sie gesperrt.",
           "Explosionsgefahr und Verätzungen. Nie mischen, nie erhitzen und nie in geschlossenen Gefäßen aufbewahren."),
    Sperre("alkali", "Alkalimetall mit Schwefel, Iod oder Chlorkohlenwasserstoff",
           "Lithium, Natrium, Kalium und Calcium können mit diesen Stoffen schlagartig und sehr heiß reagieren. Das Programm stellt diese Reaktion deshalb nicht nach.",
           "Brand- und Verpuffungsgefahr. Nie zusammenbringen, verreiben oder erhitzen. Metallbrände nie mit Wasser löschen."),
    Sperre("brandgemisch", "Oxidationsmittel mit brennbarem Stoff",
           "Der eine Stoff liefert den Sauerstoff, mit dem der andere verbrennt. So ein Gemisch braucht keine Luft, lässt sich nicht ersticken und kann sehr heftig "
           "reagieren. Deshalb ist die Reaktion gesperrt.", "Brand- und Explosionsgefahr. Wärme, Funken oder Reibung können genügen. Nie mischen, nie verreiben und getrennt lagern."),
    Sperre("oxidloesung", "Oxidierende Lösung mit organischem Stoff",
           "Was entsteht und wie schnell, hängt stark von Konzentration, Temperatur und Säuregehalt ab. Das Programm kann den Verlauf nicht verlässlich berechnen, "
           "deshalb ist die Reaktion gesperrt.", "Das Gemisch kann sich erhitzen, spritzen oder reizende Gase abgeben. Nicht erwärmen, nicht verschließen, Reste nicht eintrocknen lassen.", False),
    Sperre("acetylen", "Acetylen mit Silber- oder Kupfersalz",
           "Aus Acetylen und manchen Metallsalzen können sehr empfindliche Stoffe entstehen, die schon bei leichter Berührung heftig zerfallen. Deshalb ist die Reaktion gesperrt.",
           "Explosionsgefahr. Acetylen nie mit Silber, Kupfer oder deren Salzen zusammenbringen, auch nicht in Leitungen und Armaturen.", False),
)}
SALZ_OXID = {"KMnO4", "K2Cr2O7", "K2CrO4", "NH4Cr", "KNO3", "NaNO3", "PbNO3s", "CuNO3", "AgNO3s", "ZnNO3", "BaNO3", "CaNO3", "NaNO2", "KNO2", "MnO2", "Na2O2", "KO2"}
BRENNEND = {"S_p", "C_p", "Fe_p", "Al_p", "Zn_p", "Mg_p", "Mg_s", "Cu_p", "Na_s", "K_s", "Li_s", "Ca_s"}
BRENNFLUESSIG = {"EtOH", "Glyc", "Bzn", "Oel", "EtAc"}
BRENNFEST = {"Glc_s", "CitH3", "Lum_s"}   # organische Feststoffe
HALOGENIERT = set()                       # Chloroform und Verwandte
PEROXIDBILDNER = {"Aceton", "Ether", "PrOH"}   # hier gilt die Peroxid-Sperre auch verdünnt
ORGANISCH = BRENNFLUESSIG | {"Glc", "Glc_s", "Cit", "CitH3"}
SCHWACH_ORGANISCH = {"Tensid", "Staerke", "Luminol", "Lum_s"}     # nur in kleinen Mengen und verdünnt im Regal
CYANID = {"FeCN3", "FeCN4", "SCN", "PB", "Cu2FeCN", "ZnFeCN", "AgFeCN", "AgSCN", "KSCNs"}
ALKALIMETALL = {"Na_s", "K_s", "Li_s", "Ca_s"}
# Oxidationsmittel in Lösung -> organische Stoffe, deren Reaktion gerechnet wird oder schon anders gemeldet ist
LOESUNG_OXID = {"MnO4": {"EtOH", "Glc", "Asc"}, "CrO4": {"EtOH", "Glc", "Asc"}, "ClO": {"Glc", "Cit", "Asc"}, "Cl2aq": {"Glc", "Cit", "Asc"}, "Br2": {"Glc", "Bzn", "Asc"}, "Nit": set()}
MERKLICH = 2e-5                           # mol


def _brandgemisch(n):
    """Paare aus festem Oxidationsmittel und Brennstoff, für die keine Reaktion hinterlegt ist."""
    da = [o for o in SALZ_OXID if n.get(o, 0.0) > MERKLICH]
    if not da:
        return []
    stoffe = [k for k in BRENNEND | BRENNFLUESSIG | BRENNFEST if n.get(k, 0.0) > MERKLICH]
    return [(o, b) for o in da for b in stoffe if not (
        (o, b) == ("KMnO4", "Glyc") or o in ("Na2O2", "KO2") and b in ALKALIMETALL or any(o in r.minus and b in r.minus for r in REGELN))]


def sperre(i):
    """(Sperre, beteiligte Stoffe) für eine gesperrte Mischung, sonst None."""
    n = {k: x for k, x in i.n.items() if x > MERKLICH}
    if len(n) < 2 and not i.kopf:
        return None

    def treffer(key, *gruppen):
        namen = []
        for g in gruppen:
            for k in sorted(g, key=lambda q: -n.get(q, 0.0)):
                q = TEILCHEN[k].name if k in TEILCHEN else FEST[k].name
                if q not in namen:
                    namen.append(q)
        return SPERREN[key], namen[:4]
    da = set(n)
    sp, v = i.spezies(), i.v_wasser()
    nass = v > 0.4
    konz = i["H2SO4"] > 0.5 * i["H2O"] and i["H2SO4"] > 1e-4
    oxsauer = nass and "NO3" in n and i.c("NO3") > 0.3 and sp.H > 0.5
    org = da & ORGANISCH
    cyan = da & CYANID
    if cyan and (konz or oxsauer or nass and sp.H > 2):
        return treffer("cyan", cyan, da & {"H2SO4", "Cl", "NO3", "SO4"})
    if cyan & {"SCN", "KSCNs"} and nass and da & {"ClO", "Cl2aq", "Br2", "MnO4", "H2O2"}:
        return treffer("cyan", cyan, da & {"ClO", "Cl2aq", "Br2", "MnO4", "H2O2"})
    halogen = da & {"I2", "I2_s", "Br2"}
    if halogen and (sp.frei.get("NH3", 0.0) > 0.01 and "NH3" in n or i.kopf.get("NH3g", 0.0) > 0.03):
        return treffer("ammoniak", halogen, da & {"NH3"})
    if nass and da & {"Ag", "Cu"} and ("CaC2" in da or i.kopf.get("C2H2", 0.0) > 0.03):
        return SPERREN["acetylen"], ["Acetylen", *(TEILCHEN[k].name for k in ("Ag", "Cu") if k in da)]
    if (konz or oxsauer) and (org - ({"Glc", "Glc_s", "Sac", "Sac_s"} if konz and "NO3" not in n else set()) or konz and da & SCHWACH_ORGANISCH):
        return treffer("saeure_organisch", da & ({"H2SO4", "NO3"} if konz else {"NO3"}), org | da & SCHWACH_ORGANISCH)
    salze = da & (SALZ_OXID | {"MnO4", "CrO4", "Nit", "NO3", "H2O2"})
    if konz and salze:
        return treffer("saeure_oxid", {"H2SO4"}, salze)
    if i.c("H2O2") > (0.05 if da & PEROXIDBILDNER else 1.0) and (org or sp.frei.get("HAc", 0.0) > 0.1):
        return treffer("peroxid", {"H2O2"}, org or {"Ac"})
    ohne_wasser = not nass or i["H2O"] * 18.07 < 0.3 * v
    if ohne_wasser:
        partner = da & ({"S_p", "I2_s"} | HALOGENIERT)
        if da & ALKALIMETALL and partner:
            return treffer("alkali", da & ALKALIMETALL, partner)
        paare = _brandgemisch(n)
        if paare:
            return treffer("brandgemisch", {o for o, _b in paare}, {b for _o, b in paare})
    if nass:
        for ox, gerechnet in LOESUNG_OXID.items():
            rest = org - gerechnet - BRENNFEST
            if ox in n and rest and i.c(ox) > 2e-3 and (ox != "Nit" or sp.ph < 5.5):
                return treffer("oxidloesung", {ox}, rest)
    return None


# ====================================================================== Einschätzung, wenn nichts passiert
OHNE_REAKTION = set()                     # Stoffe ohne hinterlegte Reaktionen, füllen weitere.py und formel.py
EDEL = set()                              # Gold und Platin


# Was man über ein entweichendes, unsichtbares Gas wissen sollte
GASHINWEIS = {
    "H2": "Farblos, geruchlos und viel leichter als Luft: In echt sieht man nur die Blasen. Nachweis mit „Brennender Span“, dann knallt oder brennt es.",
    "O2": "Farblos und geruchlos. Nachweis mit „Glimmender Span“: Er flammt wieder auf.",
    "CO2": "Farblos und schwerer als Luft, es bleibt im Gefäß liegen. Nachweis: in Kalkwasser leiten, es wird trüb. Ein brennender Span erlischt.",
    "N2": "Farblos und geruchlos, es erstickt Flammen.",
    "C2H2": "Farblos und brennbar. Mit „Brennender Span“ brennt es mit rußender Flamme.",
}


def aufschaeumen(i, portion):
    """Säure trifft auf eine Carbonatlösung: An der Einlaufstelle ist sie im Überschuss, dort schäumt es sofort auf."""
    if i["CO3"] < 1e-6 or portion.v_wasser() < 0.02:
        return 0.0
    gebunden = i["CO3"] - i.spezies().frei.get("CO2", 0.0) * i.v_wasser() / 1000      # ohne das nur gelöste Gas
    sp, v = portion.spezies(), portion.v_wasser() / 1000
    x = min(0.35 * _saeure(portion, sp, v), 0.5 * gebunden)
    if x < 2e-6:
        return 0.0
    i.add("CO3", -x)
    i.gas_frei("CO2", x)
    i.melde("co2", 1.0, "HCO₃⁻ + H⁺ → CO₂↑ + H₂O", "Wo die Säure einläuft, zerfällt Kohlensäure sofort und Kohlenstoffdioxid entweicht.")
    return x


def beurteile_gas(i, art):
    """Nach dem Einleiten eines Gases ohne sichtbare Reaktion: Was ist mit ihm geschehen?"""
    name, formel, rho, _f = GASE[art]
    andere = [k for k, x in i.kopf.items() if x > 0.03 and k != art and k not in ("CO2", "N2", "O2", "He", "Ne", "Ar")]
    if art in OHNE_REAKTION:
        return "Keine Reaktion hinterlegt", f"Für {name} kennt das Programm keine Reaktionen. Das heißt nicht, dass der Stoff in echt harmlos ist."
    if andere and art not in ("N2", "He", "Ne", "Ar", "CO2"):
        return "Keine Reaktion hinterlegt", f"{name} und {GASE[andere[0]][0]} vermischen sich im Gasraum. Eine Reaktion zwischen ihnen ist nicht hinterlegt. Das heißt nicht, dass die Mischung in echt harmlos ist."
    if rho < 1.0:
        ort = "Das Gas ist leichter als Luft und steigt aus einem offenen Gefäß schnell heraus."
    elif rho > 1.35:
        ort = "Das Gas ist schwerer als Luft und bleibt eine Weile im Gefäß liegen."
    else:
        ort = "Das Gas ist etwa so schwer wie Luft und vermischt sich nach und nach mit ihr."
    if i.volumen() > 1:
        ort = f"{name} perlt durch die Flüssigkeit, löst sich darin kaum und sammelt sich darüber. " + ort
    if art in BRENNGAS:
        ort += " Es ist brennbar: Mit „Brennender Span“ lässt es sich prüfen."
    return f"{name} eingeleitet", ort


def beurteile(i):
    """(Titel, Text) für eine Mischung, in der gerade nichts abläuft."""
    n = {k for k, x in i.n.items() if x > 1e-8 and k not in ("H2O", "O2aq")}
    sp = i.spezies()
    zu = sperre(i)
    if zu is not None:
        return "Gesperrt: " + zu[0].titel, f"Warum gesperrt: {zu[0].grund} Warnhinweis: {zu[0].warnung}"
    def name(k):
        return TEILCHEN[k].name if k in TEILCHEN else FEST[k].name
    rein = n - {"H2O", "O2aq"}
    k = min(rein) if len(rein) == 1 else ""
    if "H2O" in n and k in OHNE_REAKTION and not k.startswith("x_"):   # Wasser und ein bekanntes Lösungsmittel
        if k in OBEN or k in UNTEN:
            return "Zwei Schichten", f"{name(k)} mischt sich nicht mit Wasser und {'schwimmt oben' if k in OBEN else 'sinkt nach unten'}."
        if k in MISCHBAR:
            return "Mischt sich", f"{name(k)} und Wasser mischen sich vollständig, reagieren aber nicht miteinander."
    edel = n & EDEL
    if edel:
        return "Keine Reaktion", f"{name(min(edel))} ist ein Edelmetall und bleibt unverändert."
    ohne = n & OHNE_REAKTION | (n & {"P4O10"} if "H2O" not in n else set())
    if ohne:
        schicht = " Die Flüssigkeiten bilden zwei Schichten." if i.v_wasser() > 0.4 and i.v_oel() + i.v_schwer() > 0.4 else ""
        return "Keine Reaktion hinterlegt", f"Für {', '.join(sorted(map(name, ohne))[:3])} kennt das Programm keine Reaktion mit den anderen Stoffen.{schicht} Das heißt nicht, dass die Mischung in echt harmlos ist."
    if i.v_wasser() > 0.4 and n & (ORGANISCH | SCHWACH_ORGANISCH) and (n & (SALZ_OXID | set(LOESUNG_OXID) | {"H2O2"}) or sp.H > 0.5):
        if n & {"Br2", "I2"} and _unpolar(i) > 0.3:
            unten = i.v_schwer() > 0
            return "Zwei Schichten", f"{_loesungsmittel(i)} {'liegt unter' if unten else 'schwimmt auf'} dem Wasser. Beim Schütteln wandert das Halogen in die {'untere' if unten else 'obere'} Schicht."
        if "Luminol" in n and "H2O2" in n and sp.OH > 1e-3:
            return "Es fehlt ein Katalysator", "Luminol und Wasserstoffperoxid leuchten erst mit einem Katalysator, zum Beispiel rotem Blutlaugensalz."
        return "Keine rasche Reaktion", "Bei Raumtemperatur ist kurzfristig nichts zu sehen. Langsame Veränderungen über Stunden berechnet das Programm nicht."
    if i.volumen() <= 0.4:
        kann = [r for r in REGELN if all(k in i.n for k in r.minus) and i.t < r.T]
        kann.sort(key=lambda r: (-len(r.minus), r.T))
        if "Mg_s" in n or "Mg_p" in n:
            kann = kann or [REGELN[0]]
            if kann[0] is REGELN[0]:
                return "Kalt passiert nichts", "Erst Zünden mit dem brennenden Span oder starkes Erhitzen startet: 2 Mg + O₂ → 2 MgO"
        if kann:
            r = kann[0]
            wie = "Zünden mit dem brennenden Span" if r.selbst and r.T <= 800 else "die Hitze von brennendem Magnesium" if r.selbst else f"Erhitzen über {r.T:.0f} °C"
            return "Kalt passiert nichts", f"Hier startet erst {wie}: {r.gl}"
        return "Keine Reaktion", "Die Feststoffe liegen nur nebeneinander. Trocken und kalt reagieren sie nicht."
    if sp.H > 0.05 and "Cl" in n and n & {"MnO2", "CrO4"} and "Cl2aq" not in n:
        was = "Braunstein" if "MnO2" in n else "Dichromat"
        return "Die Säure ist zu schwach", f"{was} setzt erst mit konzentrierter Salzsäure (12 mol/l) Chlor frei, beim Erwärmen schneller."
    if "H2SO4" in n and n & {"Cu_s", "Cu_p", "Ag_s", "Ag_p"} and i.t < 120:
        return "Kalt passiert nichts", "Konzentrierte Schwefelsäure greift dieses Metall erst beim Erhitzen an, dann entweicht Schwefeldioxid."
    metall = next((METALLE[k] for k in n if k in METALLE), None)
    if metall is not None:
        if sp.H > 1e-3 and metall.E > 0:
            return "Keine Reaktion", f"{metall.name} ist edler als Wasserstoff und löst sich in dieser Säure nicht. Dafür braucht es eine oxidierende Säure wie Salpetersäure."
        if sp.H > 1e-3 and metall.ion == "Pb":
            return "Keine sichtbare Reaktion", "Blei überzieht sich mit einer schwer löslichen Schicht, die es vor der Säure schützt."
        ion = next((k for k in n if k in ABSCHEIDUNG and ABSCHEIDUNG[k][2] <= metall.E + 0.08), None)
        if ion:
            return "Keine Reaktion", f"{metall.name} ist edler als {TEILCHEN[ion].name.split('(')[0].replace('-Ionen', '')} und kann es nicht verdrängen."
        return "Keine Reaktion", f"{metall.name} und diese Lösung reagieren bei {i.t:.0f} °C nicht merklich miteinander."
    fest = [FEST[k].name for k in n if k in FEST and i.n[k] * FEST[k].M > 0.02]
    if i.v_oel() + i.v_schwer() > 0.4 and i.v_wasser() > 0.4 and not fest:
        return "Zwei Schichten", "Die Flüssigkeiten mischen sich nicht und reagieren nicht miteinander."
    if fest:
        return "Keine weitere Reaktion", f"Ungelöst am Boden: {fest[0]}."
    if n and all(k in TEILCHEN and TEILCHEN[k].ladung or k == "NH3" for k in n):
        return "Keine sichtbare Reaktion", "Alle Ionen bleiben nebeneinander gelöst: Kein Paar bildet einen Niederschlag, ein Gas oder eine schwächere Säure."
    return "Keine sichtbare Reaktion", "Die Stoffe mischen sich, reagieren aber nicht miteinander."
