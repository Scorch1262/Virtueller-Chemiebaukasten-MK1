"""Chemische Formeln lesen und den passenden Stoff für das Labor finden.

lies() zerlegt eine Formel wie Ca(OH)2 oder CuSO4·5H2O in ihre Atome. suche() vergleicht die Zusammensetzung mit allen Stoffen des
Programms. Salze, Säuren und Laugen aus bekannten Ionen setzt salz() selbst zusammen. Für alles andere legt eigener_stoff() einen
Stoff an, dessen Aussehen der Mensch vorgibt und der an keiner Reaktion teilnimmt."""
from __future__ import annotations

import math
import re
import zlib
from dataclasses import dataclass, field, replace

from . import chemie as ch
from . import reaktionen as rk
from . import weitere as wt
from .stoffe import CHEMIKALIEN, FEST, GASE, GIFTIG, GRUPPEN, SCHWACH, TEILCHEN, Chemikalie, Feststoff, Teilchen

GASVOL = 24465.0
TIEF = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
FLACH = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_E = """H 1.008 Wasserstoff,He 4.003 Helium,Li 6.94 Lithium,Be 9.012 Beryllium,B 10.81 Bor,C 12.01 Kohlenstoff,N 14.01 Stickstoff,O 16.00 Sauerstoff,F 19.00 Fluor,Ne 20.18 Neon,
Na 22.99 Natrium,Mg 24.31 Magnesium,Al 26.98 Aluminium,Si 28.09 Silicium,P 30.97 Phosphor,S 32.06 Schwefel,Cl 35.45 Chlor,Ar 39.95 Argon,K 39.10 Kalium,Ca 40.08 Calcium,Sc 44.96 Scandium,
Ti 47.87 Titan,V 50.94 Vanadium,Cr 52.00 Chrom,Mn 54.94 Mangan,Fe 55.85 Eisen,Co 58.93 Cobalt,Ni 58.69 Nickel,Cu 63.55 Kupfer,Zn 65.38 Zink,Ga 69.72 Gallium,Ge 72.63 Germanium,As 74.92 Arsen,
Se 78.97 Selen,Br 79.90 Brom,Kr 83.80 Krypton,Rb 85.47 Rubidium,Sr 87.62 Strontium,Y 88.91 Yttrium,Zr 91.22 Zirconium,Nb 92.91 Niob,Mo 95.95 Molybdän,Tc 98 Technetium,Ru 101.1 Ruthenium,
Rh 102.9 Rhodium,Pd 106.4 Palladium,Ag 107.9 Silber,Cd 112.4 Cadmium,In 114.8 Indium,Sn 118.7 Zinn,Sb 121.8 Antimon,Te 127.6 Tellur,I 126.9 Iod,Xe 131.3 Xenon,Cs 132.9 Caesium,Ba 137.3 Barium,
La 138.9 Lanthan,Ce 140.1 Cer,Pr 140.9 Praseodym,Nd 144.2 Neodym,Pm 145 Promethium,Sm 150.4 Samarium,Eu 152.0 Europium,Gd 157.3 Gadolinium,Tb 158.9 Terbium,Dy 162.5 Dysprosium,Ho 164.9 Holmium,
Er 167.3 Erbium,Tm 168.9 Thulium,Yb 173.0 Ytterbium,Lu 175.0 Lutetium,Hf 178.5 Hafnium,Ta 180.9 Tantal,W 183.8 Wolfram,Re 186.2 Rhenium,Os 190.2 Osmium,Ir 192.2 Iridium,Pt 195.1 Platin,Au 197.0 Gold,
Hg 200.6 Quecksilber,Tl 204.4 Thallium,Pb 207.2 Blei,Bi 209.0 Bismut,Po 209 Polonium,At 210 Astat,Rn 222 Radon,Fr 223 Francium,Ra 226 Radium,Ac 227 Actinium,Th 232.0 Thorium,Pa 231.0 Protactinium,
U 238.0 Uran,Np 237 Neptunium,Pu 244 Plutonium,Am 243 Americium,Cm 247 Curium,Bk 247 Berkelium,Cf 251 Californium,Es 252 Einsteinium,Fm 257 Fermium,Md 258 Mendelevium,No 259 Nobelium,
Lr 262 Lawrencium,Rf 267 Rutherfordium,Db 268 Dubnium,Sg 269 Seaborgium,Bh 270 Bohrium,Hs 269 Hassium,Mt 278 Meitnerium,Ds 281 Darmstadtium,Rg 282 Roentgenium,Cn 285 Copernicium,Nh 286 Nihonium,
Fl 289 Flerovium,Mc 290 Moscovium,Lv 293 Livermorium,Ts 294 Tenness,Og 294 Oganesson"""
ELEMENTE = {a: (float(b), c) for a, b, c in (x.split() for x in _E.replace("\n", "").split(","))}


class FormelFehler(ValueError):
    """Die Eingabe ist keine Formel; der Text sagt, warum."""


@dataclass
class Formel:
    atome: dict                           # Element -> Anzahl, samt Kristallwasser
    schoen: str                           # mit tiefgestellten Zahlen
    kristallwasser: int = 0
    zustand: str = ""                     # 's', 'l', 'g' oder 'aq', falls angegeben

    @property
    def masse(self):
        return molmasse(self.atome)


def molmasse(atome):
    return sum(ELEMENTE[e][0] * z for e, z in atome.items())


def hill(atome):
    """Eindeutige Schreibweise der Zusammensetzung: C, H, dann alphabetisch."""
    r = [e for e in ("C", "H") if e in atome and "C" in atome]
    r += sorted(e for e in atome if e not in r)
    return "".join(e + (str(atome[e]) if atome[e] != 1 else "") for e in r)


def _summe(a, b, f=1):
    for e, z in b.items():
        a[e] = a.get(e, 0) + z * f
    return a


_ZEICHEN = re.compile(r"([A-Z][a-z]?)|([\(\[\{])|([\)\]\}])|(\d+)|(.)")


def _gruppe(text):
    """Atome eines Formelteils ohne Punkt."""
    stapel, zu, letzte = [({}, "")], {"(": ")", "[": "]", "{": "}"}, None
    for m in _ZEICHEN.finditer(text):
        el, auf, ende, zahl, rest = m.groups()
        if el:
            if el not in ELEMENTE:
                if el[0] in ELEMENTE and len(el) == 2:
                    raise FormelFehler(f"„{el}“ ist kein Element. Achte auf Groß- und Kleinschreibung, zum Beispiel NaCl.")
                raise FormelFehler(f"„{el}“ ist kein Element.")
            letzte = {el: 1}
            _summe(stapel[-1][0], letzte)
        elif auf:
            stapel.append(({}, zu[auf]))
            letzte = None
        elif ende:
            if len(stapel) < 2 or stapel[-1][1] != ende:
                raise FormelFehler(f"Zur Klammer „{ende}“ fehlt die öffnende Klammer.")
            letzte, _ = stapel.pop()
            if not letzte:
                raise FormelFehler("In der Klammer steht nichts.")
            _summe(stapel[-1][0], letzte)
        elif zahl:
            z = int(zahl)
            if letzte is None:
                raise FormelFehler(f"Vor der Zahl {zahl} fehlt ein Element oder eine Klammer.")
            if not 0 < z <= 999:
                raise FormelFehler(f"Die Zahl {zahl} passt nicht in eine Formel.")
            _summe(stapel[-1][0], letzte, z - 1)
            letzte = None
        else:
            raise FormelFehler(f"Das Zeichen „{rest}“ gehört nicht in eine Formel.")
    if len(stapel) > 1:
        raise FormelFehler(f"Die schließende Klammer „{stapel[-1][1]}“ fehlt.")
    return stapel[0][0]


def _saeubern(text):
    t = text.strip().translate(FLACH)
    zustand = ""
    m = re.search(r"\((s|l|g|aq)\)$", t)
    if m:
        zustand, t = m.group(1), t[:m.start()]
    t = re.sub(r"\s+", "", t)
    if len(t) > 80:
        raise FormelFehler("Die Formel ist zu lang.")
    if re.search(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻+^]|[-−]$|\d[-−]$", t):
        raise FormelFehler("Einzelne Ionen gibt es nicht in der Flasche. Gib ein Salz ein, zum Beispiel CuSO4 statt Cu2+.")
    t = re.sub(r"[-–−=≡]", "", t)                          # Bindungsstriche wie in CH3-CH2-OH
    t = re.sub(r"[•∙⋅*×.]", "·", t)
    return t, zustand


def lies(text):
    """Formel zerlegen. Wirft FormelFehler mit einer verständlichen Begründung."""
    t, zustand = _saeubern(text)
    if not t:
        raise FormelFehler("Gib eine Formel ein, zum Beispiel H2O.")
    t = re.sub(r"^\d+(?=[A-Z(\[])", "", t)                 # Zahl vor der Formel ist eine Menge, kein Teil des Stoffs
    atome, teile, kw = {}, [], 0
    for i, teil in enumerate(t.split("·")):
        m = re.match(r"(\d*)(.*)$", teil)
        z = int(m.group(1) or 1)
        if not m.group(2) or not 0 < z <= 99:
            raise FormelFehler("Vor oder nach dem Punkt fehlt etwas.")
        a = _gruppe(m.group(2))
        if i and a == {"H": 2, "O": 1}:
            kw += z
        _summe(atome, a, z)
        teile.append((str(z) if z > 1 else "") + m.group(2).translate(TIEF))
    if sum(atome.values()) > 5000:
        raise FormelFehler("Die Formel hat zu viele Atome.")
    return Formel(atome, "·".join(teile), kw, zustand)


def _kleingeschrieben(text, bekannt, grenze=400):
    """Deutungen einer klein geschriebenen Formel wie „nacl“, die bekannte Stoffe ergeben."""
    t, zustand = _saeubern(text)
    if not re.fullmatch(r"[A-Za-z0-9()\[\]{}·]+", t):
        return []
    t, aus, zahl = t.lower(), [], 0

    def weiter(i, bisher):
        nonlocal zahl
        zahl += 1
        if zahl > grenze * 8 or len(aus) > grenze:
            return
        if i >= len(t):
            aus.append(bisher)
            return
        if not t[i].isalpha():
            weiter(i + 1, bisher + t[i])
            return
        for n in (2, 1):
            e = t[i:i + n].capitalize()
            if len(e) == n and e.isalpha() and e in ELEMENTE:
                weiter(i + n, bisher + e)
    weiter(0, "")
    gut = []
    for a in aus:
        try:
            f = lies(a)
        except FormelFehler:
            continue
        f.zustand = zustand
        if bekannt(f):
            gut.append(f)
    return gut


# ====================================================================== Salze, Säuren und Laugen aus Ionen
KATIONEN = {"Na": "Na", "K": "K", "Li": "Li", "Mg": "Mg", "Ca": "Ca", "Sr": "Sr", "Ba": "Ba", "Al": "Al", "Zn": "Zn", "Cu": "Cu", "Co": "Co", "Ni": "Ni", "Ag": "Ag", "Pb": "Pb", "Fe": ("Fe2", "Fe3"), "Sn": ("Sn2", "Sn4"),
            "Cr": "Cr3", "Mn": "Mn"}
# Anion: Atome, Ladung, Ionen im Programm, OH⁻ und Wasser je Anion, Namensende
ANIONEN = {
    "Cl": ({"Cl": 1}, -1, {"Cl": 1}, 0, 0, "chlorid"), "Br": ({"Br": 1}, -1, {"Br": 1}, 0, 0, "bromid"), "I": ({"I": 1}, -1, {"I": 1}, 0, 0, "iodid"),
    "NO3": ({"N": 1, "O": 3}, -1, {"NO3": 1}, 0, 0, "nitrat"), "NO2": ({"N": 1, "O": 2}, -1, {"Nit": 1}, 0, 0, "nitrit"), "SO4": ({"S": 1, "O": 4}, -2, {"SO4": 1}, 0, 0, "sulfat"),
    "SO3": ({"S": 1, "O": 3}, -2, {"SO3": 1}, 0, 0, "sulfit"), "S2O5": ({"S": 2, "O": 5}, -2, {"SO3": 2}, -2, -1, "disulfit"), "S2O3": ({"S": 2, "O": 3}, -2, {"S2O3": 1}, 0, 0, "thiosulfat"),
    "S": ({"S": 1}, -2, {"S2": 1}, 0, 0, "sulfid"), "CO3": ({"C": 1, "O": 3}, -2, {"CO3": 1}, 0, 0, "carbonat"), "PO4": ({"P": 1, "O": 4}, -3, {"PO4": 1}, 0, 0, "phosphat"),
    "Ac": ({"C": 2, "H": 3, "O": 2}, -1, {"Ac": 1}, 0, 0, "acetat"), "For": ({"C": 1, "H": 1, "O": 2}, -1, {"For": 1}, 0, 0, "formiat"), "Benz": ({"C": 7, "H": 5, "O": 2}, -1, {"Benz": 1}, 0, 0, "benzoat"),
    "Ox": ({"C": 2, "O": 4}, -2, {"C2O4": 1}, 0, 0, "oxalat"), "Cit": ({"C": 6, "H": 5, "O": 7}, -3, {"Cit": 1}, 0, 0, "citrat"), "Glucs": ({"C": 6, "H": 11, "O": 7}, -1, {"Glucs": 1}, 0, 0, "gluconat"),
    "SCN": ({"S": 1, "C": 1, "N": 1}, -1, {"SCN": 1}, 0, 0, "thiocyanat"), "SiO3": ({"Si": 1, "O": 3}, -2, {"SiO3": 1}, 0, 0, "silicat"), "ClO": ({"Cl": 1, "O": 1}, -1, {"ClO": 1}, 0, 0, "hypochlorit"),
    "MnO4": ({"Mn": 1, "O": 4}, -1, {"MnO4": 1}, 0, 0, "permanganat"), "CrO4": ({"Cr": 1, "O": 4}, -2, {"CrO4": 1}, 0, 0, "chromat"), "Cr2O7": ({"Cr": 2, "O": 7}, -2, {"CrO4": 2}, -2, -1, "dichromat"),
    "FeCN4": ({"Fe": 1, "C": 6, "N": 6}, -4, {"FeCN4": 1}, 0, 0, "hexacyanoferrat(II)"), "FeCN3": ({"Fe": 1, "C": 6, "N": 6}, -3, {"FeCN3": 1}, 0, 0, "hexacyanoferrat(III)"),
}
SAEUREN = {"Cl": "Salzsäure", "Br": "Bromwasserstoffsäure", "I": "Iodwasserstoffsäure", "NO3": "Salpetersäure", "NO2": "Salpetrige Säure", "SO4": "Schwefelsäure", "SO3": "Schweflige Säure", "PO4": "Phosphorsäure",
           "Ac": "Essigsäure", "For": "Ameisensäure", "ClO": "Hypochlorige Säure", "SCN": "Thiocyansäure"}
ROEMISCH = {1: "I", 2: "II", 3: "III", 4: "IV"}
WECHSELND = {"Fe2", "Fe3", "Sn2", "Sn4", "Cu", "Co", "Ni", "Mn", "Pb", "Cr3"}
KATNAME = {"Fe2": "Eisen", "Fe3": "Eisen", "Sn2": "Zinn", "Sn4": "Zinn", "Cr3": "Chrom"}
# Löslichkeit in g je 100 ml bei 20 und 100 °C und Lösungswärme in kJ/mol, Richtwerte für die Form in der Formel
LOESLICH = {
    "LiNO3": (70, 234, -2.5), "LiOH": (12.8, 19.1, -23.6), "Li2SO4": (34.8, 31, -29.8), "Li2CO3": (1.33, 0.72, -18), "LiBr": (160, 266, -49), "LiI": (165, 481, -63), "NH4NO3": (192, 871, 25.7), "(NH4)2SO4": (75.4, 103, 6.6),
    "NH4Br": (78, 145, 16.8), "NH4I": (172, 250, 13.7), "NH4SCN": (170, 430, 22.6), "(NH4)2CO3": (32, 60, 26), "NH4HCO3": (21.7, 60, 26), "CH3COONH4": (143, 533, 2.4), "CH3COONa": (46.5, 170, -17.3), "CH3COOK": (256, 400, -15.3),
    "CaBr2": (143, 312, -103), "CaI2": (209, 426, -119), "MgBr2": (101, 125, -186), "MgSO4": (33.7, 50, -91), "Mg(NO3)2": (69.5, 160, -91), "Al(NO3)3": (73.9, 160, -80), "Al2(SO4)3": (36.4, 89, -318), "ZnBr2": (447, 675, -67),
    "FeBr2": (117, 184, -85), "Fe(NO3)3": (87, 180, -60), "Fe2(SO4)3": (44, 80, -120), "CuBr2": (126, 131, -35), "Cu(CH3COO)2": (7.2, 20, -10), "CoSO4": (36.2, 39, -79), "CoBr2": (112, 257, -80), "Co(NO3)2": (97, 300, -50),
    "NiCl2": (64, 88, -83), "Ni(NO3)2": (94, 225, -50), "NiSO4": (37.7, 77, -79), "MnCl2": (73.9, 115, -73), "Mn(NO3)2": (139, 300, -40), "KHCO3": (33.7, 65, 21), "KHSO4": (48.6, 122, 14), "KH2PO4": (22.6, 83.5, 19.6),
    "K2HPO4": (150, 250, -15), "K3PO4": (92, 160, -60), "K2SO3": (107, 112, -8), "K2S": (100, 150, -60), "Na2HPO4": (7.7, 104, -23), "NaH2PO4": (85, 246, -2), "NaHSO3": (42, 60, 5), "Na2S2O5": (65, 82, 5), "NaClO": (80, 100, 0),
    "Na2S2O3": (70, 231, -8), "SrBr2": (102, 222, -72), "Sr(NO3)2": (69.5, 101, 18), "SrI2": (178, 383, -90), "BaBr2": (104, 149, -25), "BaI2": (223, 301, -45), "Sr(OH)2": (0.8, 21.8, -46), "Pb(CH3COO)2": (44, 200, 5),
    "Na2CrO4": (84, 126, -10), "Na2Cr2O7": (183, 415, -5), "NaMnO4": (90, 150, -10), "NaSCN": (139, 225, 7), "K3[Fe(CN)6]": (46, 91, 55), "K4[Fe(CN)6]": (28.9, 77, 45), "Na2SiO3": (22, 91, -30), "HCOONa": (81, 160, 1), "Na3PO4": (12.1, 94, -64),
    "C6H5COONa": (62.8, 72, 1), "Na3C6H5O7": (77, 170, -10), "Cr(NO3)3": (81, 200, -40), "CrCl3": (58, 80, -120), "Cr2(SO4)3": (64, 80, -100), "FeCl2": (62.5, 95, -82), "FeSO4": (26.6, 40, -70), "CoCl2": (52.9, 106, -79),
}
UNBESTAENDIG = {
    "FeI3": "Eisen(III) oxidiert Iodid sofort zu Iod, Eisen(III)-iodid ist nicht beständig. Eisen(II)-iodid hat die Formel FeI2.",
    "CuI2": "Kupfer(II) oxidiert Iodid sofort zu Iod, Kupfer(II)-iodid ist nicht beständig. Kupfer(I)-iodid hat die Formel CuI.",
    "H2CO3": "Kohlensäure gibt es nur gelöst. Leite CO2 in Wasser ein, dann entsteht sie.",
    "AgOH": "Silberhydroxid zerfällt sofort zu Silberoxid, Ag2O.",
}
GLEICHBEDEUTEND = {"NH4OH": ("NH3", "Ammoniumhydroxid ist eine andere Schreibweise für Ammoniakwasser."), "P2O5": ("P4O10", "Phosphor(V)-oxid besteht aus P₄O₁₀-Molekülen."), "S8": ("S", "Schwefel besteht aus S₈-Ringen."),
                   "O": ("O2", "Sauerstoff kommt als O₂ vor."), "N": ("N2", "Stickstoff kommt als N₂ vor."), "H": ("H2", "Wasserstoff kommt als H₂ vor."), "Cl": ("Cl2", "Chlor kommt als Cl₂ vor."), "Br": ("Br2", "Brom kommt als Br₂ vor."),
                   "I": ("I2", "Iod kommt als I₂ vor.")}
_loeslich = {}                            # Hill-Formel -> Werte
_unbest = {}
_gleich = {}


def _farbe_fest(kat, an, kw):
    """Farbe eines Salzes nach seinen Ionen."""
    if "MnO4" in an:
        return (0.10, 0.03, 0.12)
    if "Cr2O7" in an:
        return (0.95, 0.34, 0.03)
    if "CrO4" in an:
        return (0.98, 0.86, 0.12)
    if "FeCN3" in an:
        return (0.70, 0.10, 0.05)
    if "FeCN4" in an:
        return (0.95, 0.88, 0.45)
    if "Cu" in kat:
        return (0.12, 0.10, 0.09) if "Br" in an else (0.10, 0.45, 0.42) if "Ac" in an else (0.15, 0.42, 0.80)
    if "Fe3" in kat:
        return (0.42, 0.16, 0.10) if "Br" in an else (0.86, 0.78, 0.62)
    for k, f in (("Co", (0.72, 0.22, 0.36)), ("Ni", (0.30, 0.66, 0.36)), ("Cr3", (0.26, 0.22, 0.36)), ("Fe2", (0.68, 0.80, 0.68)), ("Mn", (0.94, 0.80, 0.80))):
        if k in kat:
            return f
    return (0.95, 0.94, 0.84) if "NO2" in an or "SCN" in an and "Fe2" in kat else (0.93, 0.93, 0.92)


def _ionen_zerlegen(f):
    """Zerlegt die Zusammensetzung in Kationen, ein Anion, H⁺ und OH⁻. Liefert dict oder None."""
    rest0 = dict(f.atome)
    if f.kristallwasser:
        rest0["H"] = rest0["H"] - 2 * f.kristallwasser
        rest0["O"] = rest0["O"] - f.kristallwasser
        rest0 = {e: z for e, z in rest0.items() if z > 0}
    if any(e not in KATIONEN and e not in ("H", "O", "C", "N", "S", "P", "Cl", "Br", "I", "Si") for e in rest0):
        return None

    def kationen(rest):
        """Alle Deutungen der übrigen Metalle mit ihrer Ladung."""
        wege = [({}, 0)]
        for e, z in rest.items():
            wahl = KATIONEN.get(e)
            if wahl is None:
                return []
            wahl = (wahl,) if isinstance(wahl, str) else wahl
            wege = [({**k, w: z}, q + z * TEILCHEN[w].ladung) for k, q in wege for w in wahl]
        return wege
    for name, (atome, ladung, _i, _o, _w, _n) in [("", ({}, 0, {}, 0, 0, "hydroxid")), *ANIONEN.items()]:
        grenze = min((rest0.get(e, 0) // z for e, z in atome.items()), default=1)
        for a in range(min(grenze, 6), 0, -1):
            rest = {e: z - a * atome.get(e, 0) for e, z in rest0.items()}
            rest = {e: z for e, z in rest.items() if z}
            n_, h_, o_ = rest.pop("N", 0), rest.pop("H", 0), rest.pop("O", 0)
            if h_ < 4 * n_ + 0 or n_ > 6:                 # aller übrige Stickstoff muss Ammonium sein
                continue
            frei = h_ - 4 * n_ - o_                       # H⁺ minus Hydroxid
            if o_ and frei != 0 or frei < 0 or o_ and name:
                continue                                  # basische Salze sind nicht hinterlegt
            for kat, q in kationen(rest):
                if len(kat) > 2 or not kat and not n_ and not frei:
                    continue
                if q + n_ + frei - o_ + a * ladung == 0:
                    return dict(kat=kat, nh4=n_, h=frei, oh=o_, anion=name, zahl=a, kw=f.kristallwasser)
    return None


VORSILBE = {1: "", 2: "di", 3: "tri", 4: "tetra", 5: "penta", 6: "hexa", 7: "hepta", 8: "octa", 9: "nona", 10: "deca", 12: "dodeca", 18: "octadeca"}


def _salzname(z):
    teile = []
    for k in sorted(z["kat"], key=lambda q: KATNAME.get(q, TEILCHEN[q].name)):
        n = KATNAME.get(k) or TEILCHEN[k].name.split("-Ionen")[0].split("(")[0]
        teile.append(n + (f"({ROEMISCH[TEILCHEN[k].ladung]})-" if k in WECHSELND else ""))
    if z["nh4"]:
        teile.append("Ammonium")
    kopf = "".join([teile[0]] + [x.lower() for x in teile[1:]]) if teile else ""
    ende = ANIONEN[z["anion"]][5] if z["anion"] else "hydroxid"
    wasserstoff = VORSILBE.get(z["h"] // z["zahl"], "") + "hydrogen" if z["h"] else ""
    n = kopf + wasserstoff + ende
    if z["kw"]:
        n += "-" + (VORSILBE.get(z["kw"], str(z["kw"])) or "mono").capitalize() + "hydrat"
    return n


def _ist_loeslich(z):
    """Grobe Löslichkeitsregeln für Salze, die nicht in der Liste stehen."""
    kat, an = set(z["kat"]), z["anion"]
    if not an:
        return kat <= {"Na", "K", "Li", "Sr", "Ba"}
    if kat <= {"Na", "K"}:
        return True
    if an in ("NO3", "Ac", "Glucs", "For", "MnO4"):
        return not (an == "For" and "Pb" in kat)
    if an in ("Cl", "Br", "I", "SCN"):
        return not kat & {"Ag", "Pb"}
    if an == "SO4":
        return not kat & {"Ca", "Sr", "Ba", "Pb", "Ag"}
    if kat <= {"Li"}:
        return an not in ("PO4", "CO3", "SiO3", "Ox") or bool(z["h"])
    return an in ("NO2", "ClO", "S2O3") and not kat & {"Ag", "Pb", "Ba", "Cu", "Fe3", "Fe2"}


def _gefahr(ionen, oh=0):
    g = []
    if {"Pb", "Ba", "Ni", "Co", "CrO4", "Nit"} & set(ionen):
        g.append("giftig")
    if {"CrO4", "Ni", "Co"} & set(ionen):
        g.append("krebserzeugend")
    if {"NO3", "Nit", "MnO4", "CrO4"} & set(ionen):
        g.append("brandfördernd")
    if oh > 0 or "ClO" in ionen:
        g.append("ätzend")
    if "Cu" in ionen or "Ag" in ionen or "Zn" in ionen:
        g.append("umweltgefährlich")
    return ", ".join(g)


def salz(f):
    """Baut aus der Formel ein Salz oder eine Lauge aus Ionen. Rückgabe: (Feststoff-Schlüssel oder None, Säure-Schlüssel oder None, Hinweis)."""
    z = _ionen_zerlegen(f)
    if z is None:
        return None, None, ""
    h = hill(f.atome)
    an = ANIONEN.get(z["anion"])
    if not z["kat"] and not z["nh4"]:                     # nur H⁺ und Anion: eine Säure
        if z["anion"] not in SAEUREN or z["zahl"] != 1 or f.kristallwasser:
            return None, None, ""
        key = "z_" + h + "_aq"
        if key not in CHEMIKALIEN:
            CHEMIKALIEN[key] = Chemikalie(SAEUREN[z["anion"]], f.schoen, "loesung", "Formel", dict(an[2]), 20, 200, (0.1, 1.0, 3.0), 1.0, "ätzend")
        return None, key, ""
    if z["anion"] == "ClO" and not z["kat"].keys() & {"Ca", "Li"}:   # Natriumhypochlorit gibt es praktisch nur als Lösung
        if set(z["kat"]) <= {"Na", "K"} and z["kat"] and z["oh"] == z["h"] == 0 and not f.kristallwasser:
            key = "z_" + h + "_aq"
            if key not in CHEMIKALIEN:
                CHEMIKALIEN[key] = Chemikalie(_salzname(z) + "-Lösung", f.schoen, "loesung", "Formel", {**z["kat"], "ClO": z["zahl"]}, 20, 200, (0.1, 0.5, 1.0), 0.5, "ätzend, umweltgefährlich")
            return None, key, ""
        return None, None, ""
    key = "f_" + h
    if key in FEST:
        return key, None, ""
    ionen = dict(z["kat"])
    if z["nh4"]:
        ionen["NH3"] = z["nh4"]
    oh, wasser = z["oh"] - z["h"] - z["nh4"], z["kw"]
    if an:
        for k, m in an[2].items():
            ionen[k] = ionen.get(k, 0) + m * z["zahl"]
        oh += an[3] * z["zahl"]
        wasser += an[4] * z["zahl"]
    ohne = dict(f.atome)
    if z["kw"]:
        _summe(ohne, {"H": 2, "O": 1}, -z["kw"])
        ohne = {e: q for e, q in ohne.items() if q > 0}
    basis = _loeslich.get(hill(ohne))
    vorhanden = next((q for q in FEST.values() if q.ionen == ionen and q.oh == oh and q.pKL is None and q.s20), None)
    hinweis = ""
    if basis is None and vorhanden is not None:           # andere Hydratstufe eines bekannten Salzes
        basis = (vorhanden.s20 / vorhanden.M * molmasse(ohne), vorhanden.s100 / vorhanden.M * molmasse(ohne), vorhanden.dH)
    if basis is None:
        if any(q.ionen == {k: v for k, v in ionen.items()} and q.pKL is not None for q in FEST.values()) or not _ist_loeslich(z):
            return None, None, ""
        basis = (60.0, 120.0, 0.0)
        hinweis = "Löslichkeit geschätzt"
    s20, s100, dH = basis
    if z["kw"]:                                           # Hydrat: mehr Masse je Formeleinheit, wärmt beim Lösen weniger
        r = f.masse / molmasse(ohne)
        s20, s100, dH = s20 * r, s100 * r, dH + 9.0 * z["kw"]
    an_ = {z["anion"]}
    FEST[key] = Feststoff(_salzname(z), f.schoen, round(f.masse, 1), _farbe_fest(set(z["kat"]), an_, z["kw"]), "kristall" if z["kw"] else "pulver", ionen, oh=oh, wasser=wasser, s20=s20, s100=max(s100, s20 * 0.5), dH=dH,
                          kf=0.0 if vorhanden is not None else 0.1, keim=1.2, glitzer=0.3 if z["kw"] else 0.0, text=hinweis)
    if {"NO3", "NO2", "MnO4", "CrO4", "Cr2O7", "ClO"} & an_:
        rk.SALZ_OXID.add(key)
    if {"SCN", "FeCN3", "FeCN4"} & an_:
        rk.CYANID.add(key)
    if {"Ac", "For", "Benz", "Ox", "Cit", "Glucs"} & an_ and "C" in f.atome:
        rk.ORGANISCH.add(key)
        rk.BRENNFEST.add(key)
    return key, None, hinweis


# ====================================================================== Verzeichnis aller Stoffe
NAMEN = {"CaCO3": "Calciumcarbonat-Pulver", "Ni_p": "Nickelpulver", "Co_p": "Cobaltpulver", "Mn_p": "Manganpulver", "Cr_p": "Chrompulver", "Ag_p": "Silberpulver", "Pb_p": "Bleipulver", "Sn_p": "Zinnpulver"}
NICHT_ZEIGEN = {"S", "MSil", "MSilT", "Eis", "Lum_s", "CuSO4k", "CaCl2k"}
DAMPF_GASE = {"EtOHg", "Bzng", "I2g", "Br2g", "NH2Clg"} | {k + "g" for k in wt.FLUESSIGKEITEN}
_index = {}                               # Hill-Formel -> Liste von (Rang, Schlüssel, Kristallwasser)
_namen = []                               # alle Einträge für die Suche nach dem Namen


def _atome(formel):
    try:
        f = lies(re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]*[⁺⁻]$", "", formel))
        return f if f.atome else None
    except FormelFehler:
        return None


def _fest_chemikalie(k, menge=None):
    """Regaleintrag für einen Feststoff und, wenn er löslich ist, für seine Lösung."""
    f = FEST[k]
    name = NAMEN.get(k, f.name)
    key = "z_" + k if not k.startswith("f_") else k
    if key not in CHEMIKALIEN:
        stueck = f.form == "stueck"
        CHEMIKALIEN[key] = Chemikalie(name, f.formel, "fest", "Formel", {k: 1 / f.M}, menge or (4 if stueck else 2 if f.pKL is not None else 5), 60, gefahr=wt.GEFAHR.get(k) or _gefahr(f.ionen, f.oh), text=f.text)
    aus = [key]
    if f.ionen and f.s20 and f.pKL is None and k not in ("CuSO4w",):
        aus.append(_loesung(k))
    return aus


def _loesung(k):
    f = FEST[k]
    key = ("z_" + k if not k.startswith("f_") else k) + "_aq"
    if key not in CHEMIKALIEN:
        c = f.s20 * 10 / f.M
        konz = tuple(x for x in (0.01, 0.1, 0.5, 1.0, 2.0) if x <= 0.85 * c)[-3:] or (float(f"{0.8 * c:.1g}"),)
        name = re.sub(r"-\w+hydrat$|-Kristalle$", "", re.sub(r" \(.*\)$", "", f.name))
        CHEMIKALIEN[key] = Chemikalie(name + "-Lösung", f.formel.split("·")[0], "loesung", "Formel", dict(f.ionen), 50, 250, konz, konz[-1] if konz[-1] <= 0.5 else 0.5 if 0.5 in konz else konz[-1],
                                      _gefahr(f.ionen, f.oh))
    return key


def _gas_chemikalie(k):
    key = "g_" + k
    if key not in CHEMIKALIEN:
        n, formel = GASE[k][:2]
        g = GIFTIG.get(k) or ("hochentzündlich" if k in rk.BRENNGAS else "brandfördernd" if k == "O2" else "")
        CHEMIKALIEN[key] = Chemikalie(n + " (Gas)", formel, "gas", "Formel", {k: 1 / GASVOL}, 100, 500, gefahr=g)
    return key


def _fluessig_chemikalie(k):
    key = "z_" + k
    if key not in CHEMIKALIEN:
        t = TEILCHEN[k]
        lage = "mischt sich mit Wasser" if k in ch.MISCHBAR else "schwimmt auf Wasser" if k in ch.OBEN else "sinkt unter Wasser"
        CHEMIKALIEN[key] = Chemikalie(t.name, t.formel, "fluessig", "Formel", {k: t.fluessig / t.M}, 30, 250, gefahr=wt.FLUESSIGKEITEN[k][7], dichte=t.fluessig, text=lage[0].upper() + lage[1:] + ".")
    return key


def _aufbauen():
    """Verzeichnis einmal anlegen: Regal, Niederschläge und Feststoffe, Flüssigkeiten, Gase."""
    def dazu(rang, key, formel):
        _namen.append(key)
        f = _atome(formel)
        if f is not None:
            _index.setdefault(hill(f.atome), []).append((rang, key, f.kristallwasser))
    for quelle, ziel in ((LOESLICH, _loeslich), (UNBESTAENDIG, _unbest), (GLEICHBEDEUTEND, _gleich)):
        for k, v in quelle.items():
            ziel[hill(lies(k).atome)] = v
    gezeigt = set()
    for key, c in list(CHEMIKALIEN.items()):
        if c.gruppe in GRUPPEN:
            rang = 0 if c.art in ("fest", "fluessig") else 1
            if key in ("hcl", "nh3", "h2so4"):            # hier meint die Formel meist die Lösung
                rang = -1
            dazu(rang, key, c.formel)
            if c.art == "fest":
                k = next(iter(c.teile))
                gezeigt.add(k)
                f = FEST[k]
                if f.ionen and f.s20 and f.pKL is None and f.form != "stueck" and not any(q.art == "loesung" and q.teile == f.ionen for q in CHEMIKALIEN.values()):
                    dazu(2, "loesung:" + k, f.formel)
    for k, f in list(FEST.items()):
        if k not in gezeigt and k not in NICHT_ZEIGEN:
            dazu(3, "fest:" + k, f.formel)
    for k in wt.FLUESSIGKEITEN:
        dazu(0, "fluessig:" + k, TEILCHEN[k].formel)
    for k, g in GASE.items():
        if k not in DAMPF_GASE and k != "Luft":
            dazu(0 if k not in ("HCl", "NH3g") else 1.5, "gas:" + k, g[1])


def _schluessel(eintrag):
    """Verzeichniseintrag -> Schlüssel in CHEMIKALIEN, wird bei Bedarf angelegt."""
    art, _, k = eintrag.partition(":")
    if not k:
        return [eintrag]
    return {"fest": _fest_chemikalie, "loesung": lambda q: [_loesung(q)], "gas": lambda q: [_gas_chemikalie(q)], "fluessig": lambda q: [_fluessig_chemikalie(q)]}[art](k)


@dataclass
class Ergebnis:
    eingabe: str
    formel: Formel = None
    treffer: list = field(default_factory=list)            # Schlüssel in CHEMIKALIEN, der beste zuerst
    meldung: str = ""
    fehler: bool = False


def _einfach(text):
    return text.lower().translate(FLACH)


def suche(text):
    """Stoffe zu einer Formel (oder einem Namen) finden."""
    if not _index:
        _aufbauen()
    e = Ergebnis(text.strip())
    if not e.eingabe:
        return e
    fehler, formeln = "", []
    try:
        formeln = [lies(e.eingabe)]
    except FormelFehler as x:
        fehler = str(x)
    if not formeln or not _bekannt(formeln[0]):
        try:
            klein = _kleingeschrieben(e.eingabe, _bekannt) if e.eingabe[:1].islower() or not formeln else []
        except FormelFehler:
            klein = []
        formeln = klein or formeln
    for f in formeln[:3]:
        _treffer(f, e)
    if formeln:
        e.formel = formeln[0]
    if not e.treffer:                                     # vielleicht ist es ein Name
        q = _einfach(e.eingabe)
        if len(q) >= 3:
            for eintrag in _namen:
                if q in _einfach(_name(eintrag)):
                    e.treffer += [k for k in _schluessel(eintrag) if k not in e.treffer]
            if q == "luft":
                e.treffer.append(_gas_chemikalie("Luft"))
            if e.treffer:
                e.treffer.sort(key=lambda k: (not CHEMIKALIEN[k].name.lower().startswith(q), len(CHEMIKALIEN[k].name)))
                del e.treffer[12:]
                e.formel, e.meldung = None, ""
                return e
    if not e.treffer and not e.meldung:
        if e.formel is not None:
            e.meldung = f"{e.formel.schoen} ist eine gültige Formel, der Stoff ist aber nicht hinterlegt. Du kannst ihn selbst anlegen, dann nimmt er an keiner Reaktion teil."
        else:
            wort = re.fullmatch(r"[A-Za-zÄÖÜäöüß ()-]+", e.eingabe) and (e.eingabe[0].islower() or re.search(r"[a-zäöüß]{3}", e.eingabe))
            e.meldung, e.fehler = f"„{e.eingabe}“ ist weder eine Formel noch ein bekannter Name." if wort else fehler, True
    return e


def _name(eintrag):
    art, _, k = eintrag.partition(":")
    if not k:
        return CHEMIKALIEN[eintrag].name
    return GASE[k][0] if art == "gas" else TEILCHEN[k].name if art == "fluessig" else NAMEN.get(k, FEST[k].name)


def _bekannt(f):
    h = hill(f.atome)
    return h in _index or h in _gleich or h in _unbest or _ionen_zerlegen(f) is not None


def _treffer(f, e):
    h = hill(f.atome)
    if h in _unbest and h not in _index:
        e.meldung = _unbest[h]
        return
    if h in _gleich and h not in _index or h == "S8":
        anders, e.meldung = _gleich[h]
        z = f.zustand
        f = lies(anders)
        f.zustand, h = z, hill(f.atome)
    liste = sorted(_index.get(h, ()), key=lambda q: q[0])
    fund = [k for _r, eintrag, _w in liste for k in _schluessel(eintrag)]
    if not fund or not f.kristallwasser and all(CHEMIKALIEN[k].art == "loesung" for k in fund) and f.zustand != "aq":
        fest, saeure, _ = salz(f)
        if fest:
            fund = _fest_chemikalie(fest) + fund
        elif saeure and not fund:
            fund = [saeure]
    if not f.kristallwasser:                              # auch Hydrate desselben Salzes zeigen
        for liste in _index.values():
            for _r, eintrag, w in liste:
                if w:
                    k = _formel_ohne_wasser(eintrag)
                    if k == h:
                        fund += _schluessel(eintrag)
    if f.zustand:
        art = {"s": ("fest",), "l": ("fluessig",), "g": ("gas",), "aq": ("loesung",)}[f.zustand]
        fund.sort(key=lambda k: CHEMIKALIEN[k].art not in art)
    loesungen = [CHEMIKALIEN[k].teile for k in e.treffer if CHEMIKALIEN[k].art == "loesung"]
    regal = [CHEMIKALIEN[k].teile for k in fund if CHEMIKALIEN[k].art == "loesung" and CHEMIKALIEN[k].gruppe in GRUPPEN]
    for k in dict.fromkeys(fund):
        c = CHEMIKALIEN[k]
        if c.art == "loesung":                            # gleiche Lösung nur einmal, die aus dem Regal hat Vorrang
            if c.teile in loesungen or c.teile in regal and c.gruppe not in GRUPPEN:
                continue
            loesungen.append(c.teile)
        if k not in e.treffer:
            e.treffer.append(k)
    del e.treffer[8:]
    eigene = [k for k, d in EIGENE.items() if d["hill"] == h]
    e.treffer = [k for k in eigene if k not in e.treffer] + e.treffer


_ohne = {}


def _formel_ohne_wasser(eintrag):
    if eintrag not in _ohne:
        art, _, k = eintrag.partition(":")
        formel = CHEMIKALIEN[eintrag].formel if not k else FEST[k].formel if art in ("fest", "loesung") else ""
        f = _atome(formel.split("·")[0]) if formel else None
        _ohne[eintrag] = hill(f.atome) if f else ""
    return _ohne[eintrag]


# ====================================================================== Eigene Stoffe
EIGENE = {}                               # Schlüssel in CHEMIKALIEN -> Angaben
WEG = {}                                  # aus der Liste entfernt
ZUSTAND = {"fest": "fest", "fluessig": "flüssig", "gas": "gasförmig"}


def eigener_stoff(formel, name="", zustand="fest", farbe=(0.93, 0.93, 0.92), loeslich=False, dichte=None):
    """Legt einen Stoff ohne Reaktionen an und liefert seinen Schlüssel. Wirft FormelFehler bei ungültiger Formel."""
    f = lies(formel)
    if zustand not in ZUSTAND:
        raise FormelFehler("Unbekannter Zustand.")
    M = f.masse
    name = " ".join(str(name).split())[:40] or f.schoen
    farbe = tuple(round(min(1.0, max(0.0, float(x))), 3) for x in farbe)[:3]
    if len(farbe) != 3:
        raise FormelFehler("Die Farbe ist ungültig.")
    dichte = float(dichte or (1.0 if zustand == "fluessig" else 2.0))
    dichte = round(min(23.0, max(0.3, dichte if math.isfinite(dichte) else 1.0)), 3)
    loeslich = bool(loeslich) and zustand != "gas"
    d = dict(formel=f.schoen, name=name, zustand=zustand, farbe=list(farbe), loeslich=loeslich, dichte=dichte)
    k = "x_%08x" % zlib.crc32(repr(sorted(d.items())).encode())
    d["hill"] = hill(f.atome)
    if k in EIGENE or k in WEG:
        EIGENE.setdefault(k, d)
        WEG.pop(k, None)
        return k
    text = "Eigener Stoff: Er nimmt im Programm an keiner Reaktion teil."
    absorb = tuple(-math.log(max(x, 0.02)) for x in farbe) if min(farbe) < 0.88 else (0.0, 0.0, 0.0)
    organisch = "C" in f.atome and "H" in f.atome
    if zustand == "gas":
        GASE[k] = (name, f.schoen, M / 24.465, tuple(0.8 * x for x in absorb))
        c = Chemikalie(name + " (Gas)", f.schoen, "gas", "Eigene Stoffe", {k: 1 / GASVOL}, 100, 500, text=text)
    elif zustand == "fluessig":
        lage = "misch" if loeslich else "oben" if dichte < 1.0 else "unten"
        wt.fluessigkeit(k, name, f.schoen, M, dichte, lage, farbe=tuple(0.6 * x * M / dichte / 1000 for x in absorb))
        c = Chemikalie(name, f.schoen, "fluessig", "Eigene Stoffe", {k: dichte / M}, 30, 250, dichte=dichte, text=text)
        if organisch:
            rk.ORGANISCH.add(k)
            rk.BRENNFLUESSIG.add(k)
    else:
        ionen = {}
        if loeslich:
            ionen = {k + "q": 1}
            TEILCHEN[k + "q"] = Teilchen(name, f.schoen, M, 0, tuple(4.0 * x for x in absorb))
            rk.OHNE_REAKTION.add(k + "q")
        FEST[k] = Feststoff(name, f.schoen, M, farbe, "pulver", ionen, s20=30.0 if loeslich else None, s100=60.0 if loeslich else None, kf=0.1, keim=1.2, dichte=dichte)
        c = Chemikalie(name, f.schoen, "fest", "Eigene Stoffe", {k: 1 / M}, 5, 60, text=text)
        if organisch:
            rk.ORGANISCH.update({k, k + "q"} if loeslich else {k})
            rk.BRENNFEST.add(k)
    rk.OHNE_REAKTION.add(k)
    CHEMIKALIEN[k] = c
    EIGENE[k] = d
    return k


def vergiss(k):
    """Eigenen Stoff aus der Liste nehmen. Was schon in Gefäßen ist, bleibt."""
    if k in EIGENE:
        WEG[k] = EIGENE.pop(k)


def benutzt(schluessel):
    """Angaben für die Labor-Datei: alle eigenen Stoffe und die aus Ionen gebauten Salze, die vorkommen."""
    da = {k[:10] for k in schluessel if k.startswith("x_")}
    aus = [{q: v for q, v in d.items() if q != "hill"} for d in [*EIGENE.values(), *(WEG[k] for k in sorted(da & WEG.keys()))]]
    return aus + [{"salz": FEST[k].formel} for k in sorted(schluessel) if k.startswith("f_") and k in FEST]


def registriere(liste):
    """Stoffe aus einer Labor-Datei wieder anlegen. Unbrauchbare Einträge werden übergangen."""
    if not _index:
        _aufbauen()
    for d in liste if isinstance(liste, list) else []:
        try:
            if "salz" in d:
                salz(lies(str(d["salz"])))
            elif len(EIGENE) < 500:
                eigener_stoff(str(d["formel"]), d.get("name", ""), d.get("zustand", "fest"), d.get("farbe", (0.93, 0.93, 0.92)), d.get("loeslich", False), d.get("dichte"))
        except (FormelFehler, KeyError, TypeError, ValueError, AttributeError):
            continue
