"""Weitere Stoffe, die nicht im Regal stehen, aber über ihre Formel eingegeben werden können.

Lösungsmittel, Gase, Oxide, Edelmetalle und einige organische Feststoffe. Das Modul trägt sie beim Import in die Tabellen von
stoffe.py, chemie.py und reaktionen.py ein. Werte sind gerundete Literaturwerte bei Raumtemperatur."""
from __future__ import annotations

from . import chemie as ch
from . import reaktionen as rk
from .stoffe import BRENNGAS, FEST, GASE, TEILCHEN, Feststoff, Teilchen

WEISS = (0.93, 0.93, 0.92)

# Schlüssel: Name, Formel, M, Dichte, Lage ('misch', 'oben', 'unten'), Siedepunkt °C, Verdampfungswärme J/mol, Gefahr,
#            Brennbarkeit oder None: (Flammpunkt, Selbstentzündung, Heizwert kJ/mol, Zündgrenzen, O₂ je mol, Dampfanteil bei 20 °C, Luft, Ruß, Gleichung)
FLUESSIGKEITEN = {
    "MeOH": ("Methanol", "CH₃OH", 32.04, 0.791, "misch", 64.7, 35200, "giftig, leicht entzündbar",
             (11, 440, 726, 0.06, 0.36, 1.5, 0.128, 0.95, 0.0, "2 CH₃OH + 3 O₂ → 2 CO₂ + 4 H₂O")),
    "PrOH": ("2-Propanol (Isopropanol)", "C₃H₇OH", 60.10, 0.785, "misch", 82.3, 39900, "leicht entzündbar",
             (12, 399, 2006, 0.02, 0.12, 4.5, 0.043, 0.5, 0.05, "2 C₃H₇OH + 9 O₂ → 6 CO₂ + 8 H₂O")),
    "Aceton": ("Aceton", "CH₃COCH₃", 58.08, 0.784, "misch", 56.1, 29100, "leicht entzündbar, reizt die Augen",
               (-18, 465, 1790, 0.025, 0.13, 4.0, 0.24, 0.15, 0.1, "C₃H₆O + 4 O₂ → 3 CO₂ + 3 H₂O")),
    "Glykol": ("Ethylenglykol", "C₂H₆O₂", 62.07, 1.113, "misch", 197.0, 50500, "gesundheitsschädlich",
               (111, 410, 1190, 0.032, 0.53, 2.5, 0.0001, 0.6, 0.05, "2 C₂H₆O₂ + 5 O₂ → 4 CO₂ + 6 H₂O")),
    "Ether": ("Diethylether", "C₄H₁₀O", 74.12, 0.713, "oben", 34.6, 26500, "extrem entzündbar",
              (-45, 160, 2724, 0.019, 0.36, 6.0, 0.55, 0.1, 0.2, "C₄H₁₀O + 6 O₂ → 4 CO₂ + 5 H₂O")),
    "Hexan": ("Hexan", "C₆H₁₄", 86.18, 0.659, "oben", 68.7, 28900, "leicht entzündbar, gesundheitsschädlich",
              (-22, 225, 4163, 0.011, 0.075, 9.5, 0.16, 0.0, 0.6, "2 C₆H₁₄ + 19 O₂ → 12 CO₂ + 14 H₂O")),
    "Cyclohexan": ("Cyclohexan", "C₆H₁₂", 84.16, 0.779, "oben", 80.7, 30000, "leicht entzündbar",
                   (-20, 245, 3920, 0.013, 0.08, 9.0, 0.10, 0.0, 0.7, "C₆H₁₂ + 9 O₂ → 6 CO₂ + 6 H₂O")),
    "Octan": ("Octan", "C₈H₁₈", 114.2, 0.703, "oben", 125.6, 34400, "leicht entzündbar",
              (13, 206, 5470, 0.008, 0.065, 12.5, 0.014, 0.0, 0.7, "2 C₈H₁₈ + 25 O₂ → 16 CO₂ + 18 H₂O")),
    "Toluol": ("Toluol", "C₇H₈", 92.14, 0.867, "oben", 110.6, 33200, "leicht entzündbar, gesundheitsschädlich",
               (4, 480, 3910, 0.011, 0.071, 9.0, 0.029, 0.0, 1.0, "C₇H₈ + 9 O₂ → 7 CO₂ + 4 H₂O")),
    "Benzol": ("Benzol", "C₆H₆", 78.11, 0.877, "oben", 80.1, 30700, "giftig, krebserzeugend, leicht entzündbar",
               (-11, 498, 3268, 0.012, 0.078, 7.5, 0.10, 0.0, 1.0, "2 C₆H₆ + 15 O₂ → 12 CO₂ + 6 H₂O")),
    "EtAcL": ("Essigsäureethylester", "CH₃COOC₂H₅", 88.11, 0.902, "oben", 77.1, 31900, "leicht entzündbar, reizt die Augen",
              (-4, 426, 2238, 0.02, 0.115, 5.0, 0.098, 0.2, 0.1, "C₄H₈O₂ + 5 O₂ → 4 CO₂ + 4 H₂O")),
    "DCM": ("Dichlormethan", "CH₂Cl₂", 84.93, 1.327, "unten", 39.6, 28100, "gesundheitsschädlich", None),
    "Chloroform": ("Chloroform", "CHCl₃", 119.4, 1.489, "unten", 61.2, 29200, "giftig", None),
    "Tetra": ("Tetrachlormethan", "CCl₄", 153.8, 1.594, "unten", 76.7, 30000, "giftig, schadet der Ozonschicht", None),
}
# Gase: Name, Formel, Dichte g/l, brennbar (untere, obere Zündgrenze, O₂ je mol, kJ/mol, Gleichung) oder None
GASE_WEITERE = {
    "CH4": ("Methan", "CH₄", 0.656, (0.05, 0.15, 2.0, 890, "CH₄ + 2 O₂ → CO₂ + 2 H₂O")),
    "C2H6": ("Ethan", "C₂H₆", 1.23, (0.03, 0.125, 3.5, 1561, "2 C₂H₆ + 7 O₂ → 4 CO₂ + 6 H₂O")),
    "C2H4": ("Ethen", "C₂H₄", 1.15, (0.027, 0.36, 3.0, 1411, "C₂H₄ + 3 O₂ → 2 CO₂ + 2 H₂O")),
    "C3H8": ("Propan", "C₃H₈", 1.81, (0.021, 0.095, 5.0, 2220, "C₃H₈ + 5 O₂ → 3 CO₂ + 4 H₂O")),
    "C4H10": ("Butan", "C₄H₁₀", 2.42, (0.018, 0.084, 6.5, 2877, "2 C₄H₁₀ + 13 O₂ → 8 CO₂ + 10 H₂O")),
    "He": ("Helium", "He", 0.164, None), "Ne": ("Neon", "Ne", 0.83, None), "Ar": ("Argon", "Ar", 1.64, None),
}
F = Feststoff
FEST_WEITERE = {
    "Sac_s": F("Rohrzucker (Saccharose)", "C₁₂H₂₂O₁₁", 342.3, WEISS, "kristall", {"Sac": 1}, s20=202, s100=487, dH=5.4, k=0.15, kf=0.05, keim=1.4, dichte=1.59, glitzer=0.3),
    "Urea_s": F("Harnstoff", "CO(NH₂)₂", 60.06, WEISS, "kristall", {"Urea": 1}, s20=108, s100=733, dH=15.4, kf=0.1, keim=1.2, dichte=1.32),
    "AscH2": F("Ascorbinsäure (Vitamin C)", "C₆H₈O₆", 176.1, WEISS, "pulver", {"Asc": 1}, oh=-2, s20=33, s100=80, dH=20, kf=0.1, keim=1.2, dichte=1.65),
    "BenzH": F("Benzoesäure", "C₆H₅COOH", 122.1, WEISS, "kristall", {"Benz": 1}, oh=-1, s20=0.29, s100=5.6, dH=25, k=0.4, kf=2.0, keim=1.3, dichte=1.27, glitzer=0.6,
               gleichung="C₆H₅COOH (gelöst) ⇌ C₆H₅COOH (fest)", text="Benzoesäure löst sich heiß gut und kalt kaum. Beim Abkühlen fallen glänzende Blättchen aus."),
    "Coff_s": F("Coffein", "C₈H₁₀N₄O₂", 194.2, WEISS, "kristall", {"Coff": 1}, s20=2.2, s100=66, dH=15, k=0.2, kf=0.6, keim=1.3, dichte=1.23, glitzer=0.4),
    "Ass_s": F("Acetylsalicylsäure", "C₉H₈O₄", 180.2, WEISS, "kristall", {"Ass": 1}, s20=0.3, s100=3, dH=25, k=0.05, kf=0.4, keim=1.3, dichte=1.4),
    "Stearin": F("Stearinsäure", "C₁₇H₃₅COOH", 284.5, WEISS, "pulver", dichte=0.94),
    "Naph": F("Naphthalin", "C₁₀H₈", 128.2, WEISS, "kristall", dichte=1.14, glitzer=0.5),
    "SiO2": F("Quarzsand", "SiO₂", 60.08, (0.84, 0.77, 0.62), "pulver", dichte=2.65, sinkt=3),
    "TiO2": F("Titandioxid", "TiO₂", 79.87, (0.97, 0.97, 0.97), "pulver", dichte=4.2, sinkt=20),
    "P4O10": F("Phosphor(V)-oxid", "P₄O₁₀", 283.9, WEISS, "pulver", dichte=2.3),
    "BaO": F("Bariumoxid", "BaO", 153.3, WEISS, "pulver", dichte=5.7), "Na2O": F("Natriumoxid", "Na₂O", 61.98, WEISS, "pulver", dichte=2.3),
    "K2O": F("Kaliumoxid", "K₂O", 94.2, (0.94, 0.92, 0.80), "pulver", dichte=2.3), "NiO": F("Nickel(II)-oxid", "NiO", 74.69, (0.26, 0.42, 0.26), "pulver", dichte=6.7, sinkt=8),
    "CoO": F("Cobalt(II)-oxid", "CoO", 74.93, (0.24, 0.22, 0.24), "pulver", dichte=6.4, sinkt=8),
    "CaF2": F("Calciumfluorid (Flussspat)", "CaF₂", 78.07, (0.80, 0.76, 0.86), "pulver", dichte=3.2, glitzer=0.3),
    "Si_p": F("Silicium", "Si", 28.09, (0.30, 0.32, 0.36), "pulver", dichte=2.33, glitzer=0.4),
    "Au_s": F("Gold", "Au", 197.0, (0.98, 0.74, 0.26), "stueck", dichte=19.3, stueck="granalie"), "Pt_s": F("Platin", "Pt", 195.1, (0.80, 0.80, 0.80), "stueck", dichte=21.5, stueck="granalie"),
    "Ti_s": F("Titan", "Ti", 47.87, (0.55, 0.54, 0.54), "stueck", dichte=4.5, stueck="granalie"), "W_s": F("Wolfram", "W", 183.8, (0.42, 0.42, 0.44), "stueck", dichte=19.3, stueck="granalie"),
}
GEFAHR = {"Coff_s": "gesundheitsschädlich", "Ass_s": "gesundheitsschädlich", "Naph": "gesundheitsschädlich, entzündbar", "P4O10": "stark ätzend, reagiert heftig mit Wasser", "BaO": "giftig, ätzend", "Na2O": "stark ätzend", "K2O": "stark ätzend",
          "NiO": "giftig, krebserzeugend", "CoO": "giftig", "BenzH": "reizt die Augen"}
EDEL = {"Au_s", "Pt_s"}
OHNE = rk.OHNE_REAKTION                   # Stoffe, für die keine Reaktionen mit anderen Stoffen hinterlegt sind


def fluessigkeit(key, name, formel, M, dichte, lage, siede=None, hv=35000, farbe=(0.0, 0.0, 0.0), waerme=None):
    """Neue Flüssigkeit in alle Tabellen eintragen. lage: 'misch', 'oben' oder 'unten'."""
    TEILCHEN[key] = Teilchen(name, formel, M, 0, farbe, fluessig=dichte)
    ch.FLUESSIG.add(key)
    ch.WAERME[key] = waerme or M * 2.0
    {"misch": ch.MISCHBAR, "oben": ch.OBEN, "unten": ch.UNTEN}[lage][key] = M / dichte
    if siede is not None:
        ch.SIEDE[key] = (siede, hv)


def _eintragen():
    for k, (name, formel, M, d, lage, tb, hv, _gef, brand) in FLUESSIGKEITEN.items():
        fluessigkeit(k, name, formel, M, d, lage, tb, hv)
        OHNE.add(k)
        if brand is None:
            rk.HALOGENIERT.add(k)
            continue
        flamm, selbst, dh, ug, og, o2, p20, luft, russ, gl = brand
        rk.ORGANISCH.add(k)
        rk.BRENNFLUESSIG.add(k)
        rk.BRENNSTOFF[k] = (flamm, selbst, dh, M / d, luft, russ, gl, f"{name} brennt" + (" mit blauer, kaum sichtbarer Flamme." if luft > 0.8 else " mit rußender Flamme." if russ > 0.5 else "."))
        g = k + "g"
        GASE[g] = (name + "-Dampf", formel, M / 24.465, (0, 0, 0))
        BRENNGAS[g] = (ug, og, o2, dh, gl)
        rk.DAEMPFE[k] = (g, p20)
    for k, (name, formel, rho, brand) in GASE_WEITERE.items():
        GASE[k] = (name, formel, rho, (0, 0, 0))
        if brand:
            BRENNGAS[k] = brand
    TEILCHEN["Coff"] = Teilchen("Coffein", "C₈H₁₀N₄O₂", 194.2)
    TEILCHEN["Ass"] = Teilchen("Acetylsalicylsäure", "C₉H₈O₄", 180.2)
    FEST.update(FEST_WEITERE)
    rk.ORGANISCH.update({"Sac", "Sac_s", "Urea", "Urea_s", "Asc", "AscH2", "Benz", "BenzH", "Naph", "For", "Coff", "Coff_s", "Ass", "Ass_s", "Stearin"})
    rk.BRENNFEST.update({"Sac_s", "Urea_s", "AscH2", "BenzH", "Naph", "Coff_s", "Ass_s", "Stearin"})
    OHNE.update({"Urea", "Urea_s", "Naph", "Coff", "Coff_s", "Ass", "Ass_s", "Stearin", "SiO2", "TiO2", "CaF2", "Si_p", "Ti_s", "W_s"})
    rk.EDEL.update(EDEL)


_eintragen()
