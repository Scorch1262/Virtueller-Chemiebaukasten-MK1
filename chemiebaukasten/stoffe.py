"""Stoffdaten: gelöste Teilchen, Feststoffe, Gase und die Chemikalien aus dem Regal.

Farben gelöster Stoffe sind Absorptionen (rot, grün, blau) je mol/l und cm. Die Farbe im Glas ergibt sich daraus wie in echt aus
Konzentration und Schichtdicke. Stoffmengen stehen in mol, Volumen in ml, Längen in cm."""
from __future__ import annotations

from dataclasses import dataclass, field

HOCH = str.maketrans("0123456789+-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻")


@dataclass(frozen=True)
class Teilchen:
    """Gelöster Stoff oder Flüssigkeit."""
    name: str
    formel: str
    M: float
    ladung: int = 0
    farbe: tuple = (0.0, 0.0, 0.0)
    fluessig: float = 0.0                 # Dichte in g/ml, nur bei Flüssigkeiten


T = Teilchen
TEILCHEN = {
    # Flüssigkeiten
    "H2O": T("Wasser", "H₂O", 18.015, fluessig=0.997),
    "EtOH": T("Ethanol", "C₂H₅OH", 46.07, fluessig=0.789),
    "Oel": T("Speiseöl", "Öl", 880.0, fluessig=0.92),
    "Glyc": T("Glycerin", "C₃H₈O₃", 92.09, fluessig=1.26),
    "Bzn": T("Waschbenzin", "C₇H₁₆", 100.2, fluessig=0.684),
    "H2SO4": T("Schwefelsäure (konzentriert)", "H₂SO₄", 98.08, fluessig=1.84),
    # Kationen
    "Na": T("Natrium-Ionen", "Na⁺", 22.99, 1),
    "K": T("Kalium-Ionen", "K⁺", 39.10, 1),
    "Li": T("Lithium-Ionen", "Li⁺", 6.94, 1),
    "Mg": T("Magnesium-Ionen", "Mg²⁺", 24.31, 2),
    "Ca": T("Calcium-Ionen", "Ca²⁺", 40.08, 2),
    "Sr": T("Strontium-Ionen", "Sr²⁺", 87.62, 2),
    "Ba": T("Barium-Ionen", "Ba²⁺", 137.33, 2),
    "Al": T("Aluminium-Ionen", "Al³⁺", 26.98, 3),
    "Zn": T("Zink-Ionen", "Zn²⁺", 65.38, 2),
    "Fe2": T("Eisen(II)-Ionen", "Fe²⁺", 55.85, 2, (0.55, 0.06, 0.32)),
    "Fe3": T("Eisen(III)-Ionen", "Fe³⁺", 55.85, 3, (0.35, 2.2, 14.0)),
    "Cu": T("Kupfer(II)-Ionen", "Cu²⁺", 63.55, 2, (2.6, 0.55, 0.05)),
    "Co": T("Cobalt(II)-Ionen", "Co²⁺", 58.93, 2, (0.30, 3.2, 1.7)),
    "Ni": T("Nickel(II)-Ionen", "Ni²⁺", 58.69, 2, (2.2, 0.25, 1.7)),
    "Mn": T("Mangan(II)-Ionen", "Mn²⁺", 54.94, 2, (0.0, 0.03, 0.02)),
    "Ag": T("Silber-Ionen", "Ag⁺", 107.87, 1),
    "Pb": T("Blei(II)-Ionen", "Pb²⁺", 207.2, 2),
    "NH3": T("Ammoniak", "NH₃", 17.03, 0),
    "Cr3": T("Chrom(III)-Ionen", "Cr³⁺", 52.0, 3, (9.0, 2.6, 7.5)),
    "Sn2": T("Zinn(II)-Ionen", "Sn²⁺", 118.7, 2),
    "Sn4": T("Zinn(IV)-Ionen", "Sn⁴⁺", 118.7, 4),
    # Anionen (bei schwachen Säuren zählt die Gesamtmenge, die Aufteilung folgt aus dem pH-Wert)
    "Cl": T("Chlorid-Ionen", "Cl⁻", 35.45, -1),
    "I": T("Iodid-Ionen", "I⁻", 126.9, -1),
    "NO3": T("Nitrat-Ionen", "NO₃⁻", 62.0, -1),
    "SO4": T("Sulfat-Ionen", "SO₄²⁻", 96.06, -2),
    "Ac": T("Acetat", "CH₃COO⁻", 59.04, -1),
    "CO3": T("Carbonat", "CO₃²⁻", 60.01, -2),
    "Cit": T("Citrat", "C₆H₅O₇³⁻", 189.1, -3),
    "SiO3": T("Silicat", "SiO₃²⁻", 76.08, -2),
    "SCN": T("Thiocyanat-Ionen", "SCN⁻", 58.08, -1),
    "FeCN4": T("Hexacyanoferrat(II)", "[Fe(CN)₆]⁴⁻", 211.95, -4, (0.05, 0.4, 5.0)),
    "FeCN3": T("Hexacyanoferrat(III)", "[Fe(CN)₆]³⁻", 211.95, -3, (2.0, 30.0, 900.0)),
    "MnO4": T("Permanganat-Ionen", "MnO₄⁻", 118.94, -1, (430.0, 2100.0, 620.0)),
    "S2O3": T("Thiosulfat-Ionen", "S₂O₃²⁻", 112.13, -2),
    "S4O6": T("Tetrathionat-Ionen", "S₄O₆²⁻", 224.26, -2),
    "Br": T("Bromid-Ionen", "Br⁻", 79.9, -1),
    "S2": T("Sulfid", "S²⁻", 32.07, -2),
    "SO3": T("Sulfit", "SO₃²⁻", 80.06, -2),
    "PO4": T("Phosphat", "PO₄³⁻", 94.97, -3),
    "C2O4": T("Oxalat", "C₂O₄²⁻", 88.02, -2),
    "CrO4": T("Chromat", "CrO₄²⁻", 115.99, -2, (0.0, 3.0, 420.0)),
    "ClO": T("Hypochlorit", "ClO⁻", 51.45, -1, (0.0, 0.02, 0.35)),
    "Nit": T("Nitrit-Ionen", "NO₂⁻", 46.01, -1, (0.0, 0.05, 1.2)),
    "AgTS": T("Dithiosulfatoargentat", "[Ag(S₂O₃)₂]³⁻", 332.1, -3),
    "Glucs": T("Gluconat", "C₆H₁₁O₇⁻", 195.1, -1),
    "For": T("Formiat", "HCOO⁻", 45.02, -1),
    "Asc": T("Ascorbat", "C₆H₆O₆²⁻", 174.1, -2),
    "Benz": T("Benzoat", "C₆H₅COO⁻", 121.1, -1),
    # Neutrales
    "H2O2": T("Wasserstoffperoxid", "H₂O₂", 34.01),
    "I2": T("Iod", "I₂", 253.8, 0, (22.0, 170.0, 620.0)),
    "Glc": T("Glucose", "C₆H₁₂O₆", 180.16),
    "Sac": T("Saccharose", "C₁₂H₂₂O₁₁", 342.3),
    "Urea": T("Harnstoff", "CO(NH₂)₂", 60.06),
    "Dha": T("Dehydroascorbinsäure", "C₆H₆O₆", 174.1),
    "Br2": T("Brom", "Br₂", 159.8, 0, (1.0, 22.0, 165.0)),
    "Cl2aq": T("Chlor (gelöst)", "Cl₂", 70.9, 0, (0.6, 0.5, 9.0)),
    "NH2Cl": T("Chloramin", "NH₂Cl", 51.48),
    "EtAc": T("Essigsäureethylester", "CH₃COOC₂H₅", 88.11),
    "Staerke": T("Stärke", "Stärke", 162.1),
    "Tensid": T("Spülmittel", "Tensid", 288.4),
    "O2aq": T("gelöster Sauerstoff", "O₂", 32.0),
    "MBox": T("Methylenblau", "MB (blau)", 319.9, 0, (21000.0, 6200.0, 900.0)),
    "MBred": T("Leukomethylenblau", "MB (farblos)", 320.9, 0, (120.0, 60.0, 40.0)),
    "Luminol": T("Luminol", "C₈H₇N₃O₂", 177.16, 0, (0.0, 0.3, 4.0)),
    "Ink": T("Tinte", "Tinte", 300.0, 0, (24000.0, 11000.0, 1500.0)),
    "Rot": T("Lebensmittelrot", "Farbstoff", 604.0, 0, (700.0, 16000.0, 13000.0)),
}

# Schwache Säuren und Basen: Ladung der ganz deprotonierten Form, pKs-Werte aufsteigend
SCHWACH = {
    "SO4": (-2, (1.99,)), "Ac": (-1, (4.76,)), "CO3": (-2, (6.35, 10.33)), "Cit": (-3, (3.13, 4.76, 6.40)),
    "NH3": (0, (9.25,)), "SiO3": (-2, (9.8, 13.2)),
    "SO3": (-2, (1.85, 7.20)), "S2": (-2, (7.0, 12.9)), "PO4": (-3, (2.15, 7.20, 12.35)), "C2O4": (-2, (1.25, 4.27)), "CrO4": (-2, (6.5,)),
    "ClO": (-1, (7.53,)), "Nit": (-1, (3.25,)),
    "For": (-1, (3.75,)), "Asc": (-2, (4.17, 11.57)), "Benz": (-1, (4.20,)),
}
# Metall-Ionen, die OH⁻ binden: Ladung, [(Zahl der OH, lg β)]
HYDROXO = {
    "Fe3": (3, ((1, 11.8), (2, 22.3))), "Al": (3, ((1, 9.0), (2, 17.9), (4, 33.0))), "Zn": (2, ((1, 4.4), (4, 17.7))),
    "Cu": (2, ((1, 6.3),)), "Pb": (2, ((1, 6.3), (3, 13.9))),
    "Cr3": (3, ((1, 10.0), (2, 18.3), (4, 29.9))), "Sn2": (2, ((1, 10.6), (2, 20.9), (3, 25.4))), "Sn4": (4, ((4, 55.0),)),
    "Fe2": (2, ((1, 4.5),)), "Co": (2, ((1, 4.3),)), "Ni": (2, ((1, 4.1),)), "Mn": (2, ((1, 3.4),)),
}


@dataclass(frozen=True)
class Feststoff:
    """Fester Stoff mit Löslichkeit. ionen: Teilchen je Formeleinheit, oh: OH⁻ je Formeleinheit."""
    name: str
    formel: str
    M: float
    farbe: tuple                          # sichtbare Farbe (sRGB 0..1)
    form: str                             # 'pulver', 'niederschlag', 'kristall', 'stueck'
    ionen: dict = field(default_factory=dict)
    oh: int = 0
    wasser: int = 0                       # Kristallwasser
    pKL: float = None                     # Löslichkeitsprodukt bei schwer löslichen Salzen
    dpK: float = 0.0                      # Änderung von pKL je 100 K (negativ = wärmer löst besser)
    s20: float = None                     # g wasserfreies bzw. angegebenes Salz je 100 ml bei 20 °C
    s100: float = None
    dH: float = 0.0                       # Lösungswärme kJ/mol (positiv = kühlt ab)
    k: float = 0.25                       # Lösegeschwindigkeit 1/s
    kf: float = 4.0                       # Fällgeschwindigkeit 1/s
    keim: float = 1.0                     # nötige Übersättigung zum Auskristallisieren
    dichte: float = 2.2
    sinkt: float = 14.0                   # Absetzzeit in s
    glitzer: float = 0.0
    gleichung: str = ""
    text: str = ""
    stueck: str = ""                      # Aussehen bei Stücken


F = Feststoff
WEISS = (0.95, 0.95, 0.93)
FEST = {
    # schwer lösliche Niederschläge
    "AgCl": F("Silberchlorid", "AgCl", 143.3, (0.94, 0.94, 0.95), "niederschlag", {"Ag": 1, "Cl": 1}, pKL=9.7, dichte=5.6, sinkt=10,
              gleichung="Ag⁺ + Cl⁻ → AgCl↓", text="Weißer, käsiger Niederschlag: der klassische Nachweis für Chlorid."),
    "AgI": F("Silberiodid", "AgI", 234.8, (0.93, 0.90, 0.55), "niederschlag", {"Ag": 1, "I": 1}, pKL=16.1, dichte=5.7, sinkt=12,
             gleichung="Ag⁺ + I⁻ → AgI↓", text="Gelber Niederschlag: Nachweis für Iodid."),
    "BaSO4": F("Bariumsulfat", "BaSO₄", 233.4, (0.97, 0.97, 0.97), "niederschlag", {"Ba": 1, "SO4": 1}, pKL=9.96, dichte=4.5, sinkt=22,
               gleichung="Ba²⁺ + SO₄²⁻ → BaSO₄↓", text="Feiner weißer Niederschlag: Nachweis für Sulfat."),
    "CaCO3": F("Calciumcarbonat (Fällung)", "CaCO₃", 100.1, (0.96, 0.96, 0.94), "niederschlag", {"Ca": 1, "CO3": 1}, pKL=8.35, dichte=2.7,
               sinkt=26, gleichung="Ca²⁺ + CO₃²⁻ → CaCO₃↓", text="Die Lösung wird milchig trüb: Kalk fällt aus."),
    "BaCO3": F("Bariumcarbonat", "BaCO₃", 197.3, WEISS, "niederschlag", {"Ba": 1, "CO3": 1}, pKL=8.3, dichte=4.3,
               gleichung="Ba²⁺ + CO₃²⁻ → BaCO₃↓", text="Weißer Niederschlag aus Bariumcarbonat."),
    "CuOH2": F("Kupfer(II)-hydroxid", "Cu(OH)₂", 97.6, (0.30, 0.62, 0.86), "niederschlag", {"Cu": 1}, oh=2, pKL=19.3, keim=3.5, dichte=1.9, sinkt=18,
               gleichung="Cu²⁺ + 2 OH⁻ → Cu(OH)₂↓", text="Hellblauer, flockiger Niederschlag. Beim Erhitzen wird er schwarz."),
    "FeOH3": F("Eisen(III)-hydroxid", "Fe(OH)₃", 106.9, (0.62, 0.27, 0.10), "niederschlag", {"Fe3": 1}, oh=3, pKL=37.5, dichte=2.0, sinkt=18,
               gleichung="Fe³⁺ + 3 OH⁻ → Fe(OH)₃↓", text="Rostbrauner, flockiger Niederschlag."),
    "FeOH2": F("Eisen(II)-hydroxid", "Fe(OH)₂", 89.9, (0.42, 0.56, 0.45), "niederschlag", {"Fe2": 1}, oh=2, pKL=15.1, dichte=2.0, sinkt=18,
               gleichung="Fe²⁺ + 2 OH⁻ → Fe(OH)₂↓", text="Graugrüner Niederschlag, der an der Luft langsam braun wird."),
    "MgOH2": F("Magnesiumhydroxid", "Mg(OH)₂", 58.3, (0.95, 0.96, 0.97), "niederschlag", {"Mg": 1}, oh=2, pKL=11.2, dichte=1.9, sinkt=25,
               gleichung="Mg²⁺ + 2 OH⁻ → Mg(OH)₂↓", text="Weißer, gallertartiger Niederschlag."),
    "AlOH3": F("Aluminiumhydroxid", "Al(OH)₃", 78.0, (0.94, 0.95, 0.97), "niederschlag", {"Al": 1}, oh=3, pKL=32.5, dichte=1.6, sinkt=30,
               gleichung="Al³⁺ + 3 OH⁻ → Al(OH)₃↓",
               text="Weißer Niederschlag. Mit viel Lauge löst er sich wieder auf, er ist amphoter."),
    "ZnOH2": F("Zinkhydroxid", "Zn(OH)₂", 99.4, (0.95, 0.95, 0.95), "niederschlag", {"Zn": 1}, oh=2, pKL=16.5, dichte=1.8, sinkt=25,
               gleichung="Zn²⁺ + 2 OH⁻ → Zn(OH)₂↓", text="Weißer Niederschlag, der sich in viel Lauge wieder löst."),
    "CoOH2": F("Cobalt(II)-hydroxid", "Co(OH)₂", 92.9, (0.35, 0.45, 0.80), "niederschlag", {"Co": 1}, oh=2, pKL=14.9, dichte=2.2,
               gleichung="Co²⁺ + 2 OH⁻ → Co(OH)₂↓", text="Blauer Niederschlag."),
    "NiOH2": F("Nickel(II)-hydroxid", "Ni(OH)₂", 92.7, (0.52, 0.80, 0.55), "niederschlag", {"Ni": 1}, oh=2, pKL=15.2, dichte=2.2,
               gleichung="Ni²⁺ + 2 OH⁻ → Ni(OH)₂↓", text="Apfelgrüner Niederschlag."),
    "PbI2": F("Blei(II)-iodid", "PbI₂", 461.0, (0.98, 0.78, 0.10), "niederschlag", {"Pb": 1, "I": 2}, pKL=8.1, dpK=-4.2, dH=63, dichte=6.2,
              sinkt=9, k=0.5, kf=1.4, glitzer=1.0, gleichung="Pb²⁺ + 2 I⁻ → PbI₂↓",
              text="Goldgelber Niederschlag. In der Hitze löst er sich, beim Abkühlen fallen goldene Plättchen aus: der Goldregen."),
    "PbSO4": F("Blei(II)-sulfat", "PbSO₄", 303.3, WEISS, "niederschlag", {"Pb": 1, "SO4": 1}, pKL=7.7, dichte=6.2,
               gleichung="Pb²⁺ + SO₄²⁻ → PbSO₄↓", text="Schwerer weißer Niederschlag."),
    "PbCl2": F("Blei(II)-chlorid", "PbCl₂", 278.1, WEISS, "niederschlag", {"Pb": 1, "Cl": 2}, pKL=4.8, dpK=-2.0, dichte=5.8, glitzer=0.4,
               gleichung="Pb²⁺ + 2 Cl⁻ → PbCl₂↓", text="Weiße Nadeln, in heißem Wasser löslich."),
    "CaSO4": F("Gips", "CaSO₄·2H₂O", 172.2, WEISS, "niederschlag", {"Ca": 1, "SO4": 1}, wasser=2, pKL=4.4, keim=2.0, kf=0.6, dichte=2.3,
               gleichung="Ca²⁺ + SO₄²⁻ + 2 H₂O → CaSO₄·2H₂O↓", text="Gips kristallisiert in feinen Nadeln."),
    "CaOH2": F("Calciumhydroxid", "Ca(OH)₂", 74.1, WEISS, "pulver", {"Ca": 1}, oh=2, pKL=4.95, dpK=0.6, dH=-17, k=0.25, kf=0.8, keim=1.6,
               dichte=2.2, sinkt=30, gleichung="Ca(OH)₂ ⇌ Ca²⁺ + 2 OH⁻",
               text="Löst sich nur wenig, die klare Lösung heißt Kalkwasser."),
    "PB": F("Berliner Blau", "Fe₄[Fe(CN)₆]₃", 859.2, (0.03, 0.10, 0.42), "niederschlag", {"Fe3": 4, "FeCN4": 3}, pKL=84.5, dichte=1.8,
            sinkt=60, gleichung="4 Fe³⁺ + 3 [Fe(CN)₆]⁴⁻ → Fe₄[Fe(CN)₆]₃↓", text="Tiefblaues Pigment: Nachweis für Eisen(III)."),
    "Cu2FeCN": F("Kupferhexacyanoferrat", "Cu₂[Fe(CN)₆]", 339.0, (0.50, 0.16, 0.10), "niederschlag", {"Cu": 2, "FeCN4": 1}, pKL=15.9,
                 dichte=1.8, sinkt=40, gleichung="2 Cu²⁺ + [Fe(CN)₆]⁴⁻ → Cu₂[Fe(CN)₆]↓", text="Rotbrauner Niederschlag: Nachweis für Kupfer."),
    # Metallsilicate (chemischer Garten, sonst als Flocken)
    "MSil": F("Metallsilicat", "MSiO₃", 130.0, (0.70, 0.76, 0.78), "niederschlag", dichte=2.4, sinkt=30,
              gleichung="M²⁺ + SiO₃²⁻ → MSiO₃↓", text="Unlösliches Metallsilicat."),
    "MSilT": F("Metallsilicat (Röhren)", "MSiO₃", 130.0, (0.70, 0.76, 0.78), "stueck", dichte=2.4),
    # ohne Lösungsgleichgewicht
    "CuO": F("Kupfer(II)-oxid", "CuO", 79.5, (0.06, 0.05, 0.05), "niederschlag", dichte=6.3, sinkt=8,
             gleichung="Cu(OH)₂ → CuO + H₂O", text="Beim Erhitzen spaltet Kupferhydroxid Wasser ab und wird schwarz."),
    "MnO2": F("Mangandioxid", "MnO₂", 86.9, (0.07, 0.06, 0.06), "pulver", dichte=5.0, sinkt=7),
    "S": F("Schwefel (kolloidal)", "S", 32.07, (0.95, 0.92, 0.62), "niederschlag", dichte=2.0, sinkt=220,
           gleichung="S₂O₃²⁻ + 2 H⁺ → S↓ + SO₂ + H₂O", text="Feinster Schwefel trübt die Lösung nach und nach gelblich."),
    "Cu_p": F("Kupfer (Schwamm)", "Cu", 63.55, (0.72, 0.34, 0.20), "niederschlag", dichte=8.9, sinkt=2.5),
    "Ag_p": F("Silber (Kristalle)", "Ag", 107.9, (0.82, 0.83, 0.85), "niederschlag", dichte=10.5, sinkt=2.5, glitzer=0.7),
    # weitere schwer lösliche Salze
    "MgCO3": F("Magnesiumcarbonat", "MgCO₃", 84.3, WEISS, "niederschlag", {"Mg": 1, "CO3": 1}, pKL=7.0,
              gleichung="Mg²⁺ + CO₃²⁻ → MgCO₃↓", text="Weißer Niederschlag."),
    "SrCO3": F("Strontiumcarbonat", "SrCO₃", 147.6, WEISS, "niederschlag", {"Sr": 1, "CO3": 1}, pKL=9.25, dichte=3.7,
              gleichung="Sr²⁺ + CO₃²⁻ → SrCO₃↓", text="Weißer Niederschlag."),
    "MnCO3": F("Mangan(II)-carbonat", "MnCO₃", 114.9, (0.93, 0.84, 0.8), "niederschlag", {"Mn": 1, "CO3": 1}, pKL=10.6, dichte=3.1,
              gleichung="Mn²⁺ + CO₃²⁻ → MnCO₃↓", text="Fast weißer, leicht rosa Niederschlag."),
    "FeCO3": F("Eisen(II)-carbonat", "FeCO₃", 115.9, (0.66, 0.7, 0.6), "niederschlag", {"Fe2": 1, "CO3": 1}, pKL=10.5, dichte=3.0,
              gleichung="Fe²⁺ + CO₃²⁻ → FeCO₃↓", text="Graugrüner Niederschlag, der an der Luft braun wird."),
    "CoCO3": F("Cobalt(II)-carbonat", "CoCO₃", 118.9, (0.72, 0.42, 0.62), "niederschlag", {"Co": 1, "CO3": 1}, pKL=10.0, dichte=3.0,
              gleichung="Co²⁺ + CO₃²⁻ → CoCO₃↓", text="Rotvioletter Niederschlag."),
    "NiCO3": F("Nickel(II)-carbonat", "NiCO₃", 118.7, (0.58, 0.82, 0.58), "niederschlag", {"Ni": 1, "CO3": 1}, pKL=8.2, dichte=3.0,
              gleichung="Ni²⁺ + CO₃²⁻ → NiCO₃↓", text="Hellgrüner Niederschlag."),
    "CuCO3": F("Kupfer(II)-carbonat", "CuCO₃", 123.6, (0.32, 0.7, 0.66), "niederschlag", {"Cu": 1, "CO3": 1}, pKL=9.6, dichte=2.6,
              gleichung="Cu²⁺ + CO₃²⁻ → CuCO₃↓", text="Blaugrüner Niederschlag, wie Patina auf Kupferdächern."),
    "ZnCO3": F("Zinkcarbonat", "ZnCO₃", 125.4, WEISS, "niederschlag", {"Zn": 1, "CO3": 1}, pKL=10.8, dichte=3.0,
              gleichung="Zn²⁺ + CO₃²⁻ → ZnCO₃↓", text="Weißer Niederschlag."),
    "PbCO3": F("Blei(II)-carbonat", "PbCO₃", 267.2, WEISS, "niederschlag", {"Pb": 1, "CO3": 1}, pKL=13.1, dichte=6.0, sinkt=10,
              gleichung="Pb²⁺ + CO₃²⁻ → PbCO₃↓", text="Schwerer weißer Niederschlag, früher als Bleiweiß verwendet."),
    "Ag2CO3": F("Silbercarbonat", "Ag₂CO₃", 275.7, (0.9, 0.87, 0.62), "niederschlag", {"Ag": 2, "CO3": 1}, pKL=11.1, dichte=6.0, sinkt=11,
              gleichung="2 Ag⁺ + CO₃²⁻ → Ag₂CO₃↓", text="Blassgelber Niederschlag."),
    "CuS": F("Kupfer(II)-sulfid", "CuS", 95.6, (0.06, 0.055, 0.06), "niederschlag", {"Cu": 1, "S2": 1}, pKL=36.0, dichte=4.6,
              gleichung="Cu²⁺ + S²⁻ → CuS↓", text="Schwarzer Niederschlag, auch in Säure unlöslich."),
    "PbS": F("Blei(II)-sulfid", "PbS", 239.3, (0.06, 0.055, 0.06), "niederschlag", {"Pb": 1, "S2": 1}, pKL=28.0, dichte=7.5, sinkt=10,
              gleichung="Pb²⁺ + S²⁻ → PbS↓", text="Schwarzer Niederschlag: Nachweis für Sulfid."),
    "Ag2S": F("Silbersulfid", "Ag₂S", 247.8, (0.06, 0.055, 0.06), "niederschlag", {"Ag": 2, "S2": 1}, pKL=49.0, dichte=7.2, sinkt=10,
              gleichung="2 Ag⁺ + S²⁻ → Ag₂S↓", text="Schwarzer Niederschlag, derselbe Stoff lässt Silberbesteck anlaufen."),
    "ZnS": F("Zinksulfid", "ZnS", 97.5, WEISS, "niederschlag", {"Zn": 1, "S2": 1}, pKL=24.0, dichte=4.0,
              gleichung="Zn²⁺ + S²⁻ → ZnS↓", text="Weißer Niederschlag, der sich in starker Säure löst."),
    "FeS": F("Eisen(II)-sulfid", "FeS", 87.9, (0.06, 0.055, 0.06), "niederschlag", {"Fe2": 1, "S2": 1}, pKL=18.0, dichte=4.8, k=0.05,
              gleichung="Fe²⁺ + S²⁻ → FeS↓", text="Schwarzer Niederschlag. Mit Säure entsteht daraus Schwefelwasserstoff."),
    "MnS": F("Mangan(II)-sulfid", "MnS", 87.0, (0.9, 0.7, 0.6), "niederschlag", {"Mn": 1, "S2": 1}, pKL=13.0, dichte=4.0,
              gleichung="Mn²⁺ + S²⁻ → MnS↓", text="Fleischfarbener Niederschlag: Nachweis für Mangan."),
    "NiS": F("Nickel(II)-sulfid", "NiS", 90.8, (0.06, 0.055, 0.06), "niederschlag", {"Ni": 1, "S2": 1}, pKL=21.0, dichte=5.4,
              gleichung="Ni²⁺ + S²⁻ → NiS↓", text="Schwarzer Niederschlag."),
    "CoS": F("Cobalt(II)-sulfid", "CoS", 91.0, (0.06, 0.055, 0.06), "niederschlag", {"Co": 1, "S2": 1}, pKL=21.0, dichte=5.4,
              gleichung="Co²⁺ + S²⁻ → CoS↓", text="Schwarzer Niederschlag."),
    "SnS": F("Zinn(II)-sulfid", "SnS", 150.8, (0.24, 0.14, 0.08), "niederschlag", {"Sn2": 1, "S2": 1}, pKL=26.0, dichte=5.2,
              gleichung="Sn²⁺ + S²⁻ → SnS↓", text="Dunkelbrauner Niederschlag."),
    "CaPO4": F("Calciumphosphat", "Ca₃(PO₄)₂", 310.2, WEISS, "niederschlag", {"Ca": 3, "PO4": 2}, pKL=28.7, dichte=3.1,
              gleichung="3 Ca²⁺ + 2 PO₄³⁻ → Ca₃(PO₄)₂↓", text="Weißer Niederschlag, der Baustoff von Knochen und Zähnen."),
    "AgPO4": F("Silberphosphat", "Ag₃PO₄", 418.6, (0.94, 0.82, 0.22), "niederschlag", {"Ag": 3, "PO4": 1}, pKL=16.05, dichte=6.4, sinkt=11,
              gleichung="3 Ag⁺ + PO₄³⁻ → Ag₃PO₄↓", text="Gelber Niederschlag: Nachweis für Phosphat."),
    "FePO4": F("Eisen(III)-phosphat", "FePO₄", 150.8, (0.93, 0.88, 0.74), "niederschlag", {"Fe3": 1, "PO4": 1}, pKL=21.9, dichte=2.9,
              gleichung="Fe³⁺ + PO₄³⁻ → FePO₄↓", text="Gelblich weißer Niederschlag. So holt die Kläranlage Phosphat aus dem Wasser."),
    "Fe2PO4": F("Eisen(II)-phosphat", "Fe₃(PO₄)₂", 357.5, (0.62, 0.72, 0.78), "niederschlag", {"Fe2": 3, "PO4": 2}, pKL=36.0, dichte=2.7,
              gleichung="3 Fe²⁺ + 2 PO₄³⁻ → Fe₃(PO₄)₂↓", text="Blaugrauer Niederschlag."),
    "AlPO4": F("Aluminiumphosphat", "AlPO₄", 122.0, WEISS, "niederschlag", {"Al": 1, "PO4": 1}, pKL=20.0, dichte=2.6,
              gleichung="Al³⁺ + PO₄³⁻ → AlPO₄↓", text="Weißer Niederschlag."),
    "MgPO4": F("Magnesiumphosphat", "Mg₃(PO₄)₂", 262.9, WEISS, "niederschlag", {"Mg": 3, "PO4": 2}, pKL=24.0, dichte=2.2,
              gleichung="3 Mg²⁺ + 2 PO₄³⁻ → Mg₃(PO₄)₂↓", text="Weißer Niederschlag."),
    "ZnPO4": F("Zinkphosphat", "Zn₃(PO₄)₂", 386.1, WEISS, "niederschlag", {"Zn": 3, "PO4": 2}, pKL=32.0, dichte=3.9,
              gleichung="3 Zn²⁺ + 2 PO₄³⁻ → Zn₃(PO₄)₂↓", text="Weißer Niederschlag."),
    "CuPO4": F("Kupfer(II)-phosphat", "Cu₃(PO₄)₂", 380.6, (0.42, 0.74, 0.86), "niederschlag", {"Cu": 3, "PO4": 2}, pKL=36.9, dichte=2.8,
              gleichung="3 Cu²⁺ + 2 PO₄³⁻ → Cu₃(PO₄)₂↓", text="Hellblauer Niederschlag."),
    "PbPO4": F("Blei(II)-phosphat", "Pb₃(PO₄)₂", 811.5, WEISS, "niederschlag", {"Pb": 3, "PO4": 2}, pKL=42.0, dichte=6.9, sinkt=10,
              gleichung="3 Pb²⁺ + 2 PO₄³⁻ → Pb₃(PO₄)₂↓", text="Weißer Niederschlag."),
    "BaPO4": F("Bariumphosphat", "Ba₃(PO₄)₂", 601.9, WEISS, "niederschlag", {"Ba": 3, "PO4": 2}, pKL=22.5, dichte=4.1,
              gleichung="3 Ba²⁺ + 2 PO₄³⁻ → Ba₃(PO₄)₂↓", text="Weißer Niederschlag."),
    "SrPO4": F("Strontiumphosphat", "Sr₃(PO₄)₂", 452.8, WEISS, "niederschlag", {"Sr": 3, "PO4": 2}, pKL=27.4, dichte=3.6,
              gleichung="3 Sr²⁺ + 2 PO₄³⁻ → Sr₃(PO₄)₂↓", text="Weißer Niederschlag."),
    "CoPO4": F("Cobalt(II)-phosphat", "Co₃(PO₄)₂", 366.7, (0.52, 0.28, 0.7), "niederschlag", {"Co": 3, "PO4": 2}, pKL=34.7, dichte=2.8,
              gleichung="3 Co²⁺ + 2 PO₄³⁻ → Co₃(PO₄)₂↓", text="Violetter Niederschlag, als Pigment Cobaltviolett bekannt."),
    "NiPO4": F("Nickel(II)-phosphat", "Ni₃(PO₄)₂", 366.0, (0.6, 0.84, 0.56), "niederschlag", {"Ni": 3, "PO4": 2}, pKL=30.3, dichte=2.8,
              gleichung="3 Ni²⁺ + 2 PO₄³⁻ → Ni₃(PO₄)₂↓", text="Hellgrüner Niederschlag."),
    "MnPO4": F("Mangan(II)-phosphat", "Mn₃(PO₄)₂", 354.8, (0.94, 0.86, 0.84), "niederschlag", {"Mn": 3, "PO4": 2}, pKL=28.0, dichte=2.8,
              gleichung="3 Mn²⁺ + 2 PO₄³⁻ → Mn₃(PO₄)₂↓", text="Fast weißer Niederschlag."),
    "CrPO4": F("Chrom(III)-phosphat", "CrPO₄", 147.0, (0.46, 0.62, 0.5), "niederschlag", {"Cr3": 1, "PO4": 1}, pKL=22.6, dichte=2.6,
              gleichung="Cr³⁺ + PO₄³⁻ → CrPO₄↓", text="Graugrüner Niederschlag."),
    "AgBr": F("Silberbromid", "AgBr", 187.8, (0.93, 0.9, 0.72), "niederschlag", {"Ag": 1, "Br": 1}, pKL=12.3, dichte=6.5, sinkt=11,
              gleichung="Ag⁺ + Br⁻ → AgBr↓", text="Blassgelber Niederschlag: Nachweis für Bromid. Er steckt in Fotofilmen."),
    "PbBr2": F("Blei(II)-bromid", "PbBr₂", 367.0, WEISS, "niederschlag", {"Pb": 1, "Br": 2}, pKL=5.2, dpK=-2.0, dichte=6.6, glitzer=0.3,
              gleichung="Pb²⁺ + 2 Br⁻ → PbBr₂↓", text="Weißer Niederschlag, der sich in heißem Wasser löst."),
    "AgSCN": F("Silberthiocyanat", "AgSCN", 165.9, WEISS, "niederschlag", {"Ag": 1, "SCN": 1}, pKL=12.0, dichte=3.8,
              gleichung="Ag⁺ + SCN⁻ → AgSCN↓", text="Weißer Niederschlag."),
    "SrSO4": F("Strontiumsulfat", "SrSO₄", 183.7, WEISS, "niederschlag", {"Sr": 1, "SO4": 1}, pKL=6.5, dichte=4.0,
              gleichung="Sr²⁺ + SO₄²⁻ → SrSO₄↓", text="Weißer Niederschlag."),
    "Ag2SO4": F("Silbersulfat", "Ag₂SO₄", 311.8, WEISS, "niederschlag", {"Ag": 2, "SO4": 1}, pKL=4.9, dichte=5.4,
              gleichung="2 Ag⁺ + SO₄²⁻ → Ag₂SO₄↓", text="Weißer Niederschlag, nur in konzentrierten Lösungen."),
    "BaSO3": F("Bariumsulfit", "BaSO₃", 217.4, WEISS, "niederschlag", {"Ba": 1, "SO3": 1}, pKL=9.3, dichte=4.4,
              gleichung="Ba²⁺ + SO₃²⁻ → BaSO₃↓", text="Weißer Niederschlag, der sich in Säure wieder löst."),
    "CaSO3": F("Calciumsulfit", "CaSO₃", 120.2, WEISS, "niederschlag", {"Ca": 1, "SO3": 1}, pKL=6.8, dichte=2.6,
              gleichung="Ca²⁺ + SO₃²⁻ → CaSO₃↓", text="Weißer Niederschlag."),
    "PbSO3": F("Blei(II)-sulfit", "PbSO₃", 287.3, WEISS, "niederschlag", {"Pb": 1, "SO3": 1}, pKL=11.0, dichte=6.0,
              gleichung="Pb²⁺ + SO₃²⁻ → PbSO₃↓", text="Weißer Niederschlag."),
    "BaCrO4": F("Bariumchromat", "BaCrO₄", 253.3, (0.96, 0.86, 0.24), "niederschlag", {"Ba": 1, "CrO4": 1}, pKL=9.9, dichte=4.5,
              gleichung="Ba²⁺ + CrO₄²⁻ → BaCrO₄↓", text="Gelber Niederschlag: Nachweis für Barium."),
    "PbCrO4": F("Blei(II)-chromat", "PbCrO₄", 323.2, (1.0, 0.72, 0.04), "niederschlag", {"Pb": 1, "CrO4": 1}, pKL=12.6, dichte=6.1, sinkt=11,
              gleichung="Pb²⁺ + CrO₄²⁻ → PbCrO₄↓", text="Leuchtend gelber Niederschlag, das frühere Postgelb."),
    "Ag2CrO4": F("Silberchromat", "Ag₂CrO₄", 331.7, (0.5, 0.11, 0.06), "niederschlag", {"Ag": 2, "CrO4": 1}, pKL=11.9, dichte=5.6, sinkt=11,
              gleichung="2 Ag⁺ + CrO₄²⁻ → Ag₂CrO₄↓", text="Rotbrauner Niederschlag."),
    "CaOx": F("Calciumoxalat", "CaC₂O₄·H₂O", 146.1, WEISS, "niederschlag", {"Ca": 1, "C2O4": 1}, pKL=8.6, wasser=1, dichte=2.2,
              gleichung="Ca²⁺ + C₂O₄²⁻ + H₂O → CaC₂O₄·H₂O↓", text="Feiner weißer Niederschlag: Nachweis für Calcium."),
    "BaOx": F("Bariumoxalat", "BaC₂O₄", 225.4, WEISS, "niederschlag", {"Ba": 1, "C2O4": 1}, pKL=6.8, dichte=2.7,
              gleichung="Ba²⁺ + C₂O₄²⁻ → BaC₂O₄↓", text="Weißer Niederschlag."),
    "SrOx": F("Strontiumoxalat", "SrC₂O₄", 175.6, WEISS, "niederschlag", {"Sr": 1, "C2O4": 1}, pKL=6.8, dichte=2.6,
              gleichung="Sr²⁺ + C₂O₄²⁻ → SrC₂O₄↓", text="Weißer Niederschlag."),
    "PbOx": F("Blei(II)-oxalat", "PbC₂O₄", 295.2, WEISS, "niederschlag", {"Pb": 1, "C2O4": 1}, pKL=9.1, dichte=5.3,
              gleichung="Pb²⁺ + C₂O₄²⁻ → PbC₂O₄↓", text="Weißer Niederschlag."),
    "CuOx": F("Kupfer(II)-oxalat", "CuC₂O₄", 151.6, (0.56, 0.78, 0.88), "niederschlag", {"Cu": 1, "C2O4": 1}, pKL=9.0, dichte=2.4,
              gleichung="Cu²⁺ + C₂O₄²⁻ → CuC₂O₄↓", text="Hellblauer Niederschlag."),
    "ZnOx": F("Zinkoxalat", "ZnC₂O₄", 153.4, WEISS, "niederschlag", {"Zn": 1, "C2O4": 1}, pKL=8.9, dichte=2.5,
              gleichung="Zn²⁺ + C₂O₄²⁻ → ZnC₂O₄↓", text="Weißer Niederschlag."),
    "FeOx": F("Eisen(II)-oxalat", "FeC₂O₄", 143.9, (0.94, 0.82, 0.3), "niederschlag", {"Fe2": 1, "C2O4": 1}, pKL=6.7, dichte=2.3,
              gleichung="Fe²⁺ + C₂O₄²⁻ → FeC₂O₄↓", text="Gelber Niederschlag."),
    "AgOx": F("Silberoxalat", "Ag₂C₂O₄", 303.8, WEISS, "niederschlag", {"Ag": 2, "C2O4": 1}, pKL=11.3, dichte=5.0,
              gleichung="2 Ag⁺ + C₂O₄²⁻ → Ag₂C₂O₄↓", text="Weißer Niederschlag."),
    "MnOH2": F("Mangan(II)-hydroxid", "Mn(OH)₂", 89.0, (0.9, 0.84, 0.78), "niederschlag", {"Mn": 1}, oh=2, pKL=12.7, dichte=2.2, sinkt=20,
              gleichung="Mn²⁺ + 2 OH⁻ → Mn(OH)₂↓", text="Fast weißer Niederschlag, der an der Luft schnell braun wird."),
    "CrOH3": F("Chrom(III)-hydroxid", "Cr(OH)₃", 103.0, (0.4, 0.55, 0.5), "niederschlag", {"Cr3": 1}, oh=3, pKL=30.2, dichte=2.0, sinkt=22,
              gleichung="Cr³⁺ + 3 OH⁻ → Cr(OH)₃↓", text="Graugrüner Niederschlag. In viel Lauge löst er sich wieder."),
    "PbOH2": F("Blei(II)-hydroxid", "Pb(OH)₂", 241.2, WEISS, "niederschlag", {"Pb": 1}, oh=2, pKL=15.0, dichte=4.5, sinkt=14,
              gleichung="Pb²⁺ + 2 OH⁻ → Pb(OH)₂↓", text="Weißer Niederschlag, der sich in viel Lauge löst."),
    "SnOH2": F("Zinn(II)-hydroxid", "Sn(OH)₂", 152.7, WEISS, "niederschlag", {"Sn2": 1}, oh=2, pKL=26.3, dichte=2.6,
              gleichung="Sn²⁺ + 2 OH⁻ → Sn(OH)₂↓", text="Weißer Niederschlag, der sich in viel Lauge löst."),
    "Ag2O": F("Silberoxid", "Ag₂O", 231.7, (0.22, 0.15, 0.1), "niederschlag", {"Ag": 2}, oh=2, pKL=15.4, wasser=-1, dichte=7.1, sinkt=12,
              gleichung="2 Ag⁺ + 2 OH⁻ → Ag₂O↓ + H₂O", text="Dunkelbrauner Niederschlag. Mit Ammoniak löst er sich zum Tollens-Reagenz."),
    "ZnFeCN": F("Zinkhexacyanoferrat", "Zn₂[Fe(CN)₆]", 342.7, WEISS, "niederschlag", {"Zn": 2, "FeCN4": 1}, pKL=15.4, dichte=1.9,
              gleichung="2 Zn²⁺ + [Fe(CN)₆]⁴⁻ → Zn₂[Fe(CN)₆]↓", text="Weißer Niederschlag."),
    "AgFeCN": F("Silberhexacyanoferrat", "Ag₄[Fe(CN)₆]", 643.4, WEISS, "niederschlag", {"Ag": 4, "FeCN4": 1}, pKL=40.8, dichte=3.0,
              gleichung="4 Ag⁺ + [Fe(CN)₆]⁴⁻ → Ag₄[Fe(CN)₆]↓", text="Weißer Niederschlag."),
    "CuI": F("Kupfer(I)-iodid", "CuI", 190.5, (0.90, 0.86, 0.76), "niederschlag", dichte=5.6),
    "Cu2O": F("Kupfer(I)-oxid", "Cu₂O", 143.1, (0.74, 0.22, 0.08), "niederschlag", dichte=6.0, sinkt=14),
    # Pulver, Oxide und Nichtmetalle
    "Fe_p": F("Eisenpulver", "Fe", 55.85, (0.30, 0.30, 0.32), "pulver", dichte=7.87, sinkt=3),
    "Al_p": F("Aluminiumpulver", "Al", 26.98, (0.70, 0.71, 0.73), "pulver", dichte=2.7, sinkt=9, glitzer=0.2),
    "Zn_p": F("Zinkpulver", "Zn", 65.38, (0.50, 0.53, 0.57), "pulver", dichte=7.1, sinkt=3),
    "Mg_p": F("Magnesiumpulver", "Mg", 24.31, (0.62, 0.63, 0.66), "pulver", dichte=1.74, sinkt=10),
    "Pb_p": F("Blei (Schwamm)", "Pb", 207.2, (0.30, 0.31, 0.34), "niederschlag", dichte=11.3, sinkt=2.5),
    "Sn_p": F("Zinn (Kristalle)", "Sn", 118.7, (0.66, 0.67, 0.69), "niederschlag", dichte=7.3, sinkt=3, glitzer=0.4),
    "Ni_p": F("Nickel (Pulver)", "Ni", 58.69, (0.34, 0.34, 0.33), "niederschlag", dichte=8.9, sinkt=3),
    "Co_p": F("Cobalt (Pulver)", "Co", 58.93, (0.33, 0.34, 0.37), "niederschlag", dichte=8.9, sinkt=3),
    "Mn_p": F("Mangan", "Mn", 54.94, (0.42, 0.42, 0.42), "pulver", dichte=7.2, sinkt=3),
    "Cr_p": F("Chrom", "Cr", 52.0, (0.62, 0.64, 0.68), "pulver", dichte=7.2, sinkt=3),
    "S_p": F("Schwefelpulver", "S", 32.07, (0.93, 0.83, 0.16), "pulver", dichte=2.07, sinkt=25),
    "C_p": F("Kohlenstoff", "C", 12.01, (0.045, 0.045, 0.05), "pulver", dichte=1.6, sinkt=20),
    "I2_s": F("Iodkristalle", "I₂", 253.8, (0.13, 0.10, 0.18), "kristall", dichte=4.9, sinkt=5, glitzer=0.5),
    "Fe2O3": F("Eisen(III)-oxid", "Fe₂O₃", 159.7, (0.55, 0.17, 0.09), "pulver", dichte=5.2, sinkt=9),
    "Fe3O4": F("Eisen(II,III)-oxid", "Fe₃O₄", 231.5, (0.10, 0.09, 0.10), "pulver", dichte=5.2, sinkt=6),
    "ZnO": F("Zinkoxid", "ZnO", 81.4, WEISS, "pulver", dichte=5.6, sinkt=12),
    "PbO": F("Blei(II)-oxid", "PbO", 223.2, (0.88, 0.62, 0.18), "pulver", dichte=9.5, sinkt=5),
    "CaO": F("Calciumoxid (Branntkalk)", "CaO", 56.1, WEISS, "pulver", dichte=3.3, sinkt=15),
    "Al2O3": F("Aluminiumoxid", "Al₂O₃", 102.0, WEISS, "pulver", dichte=3.9, sinkt=12),
    "SnO2": F("Zinn(IV)-oxid", "SnO₂", 150.7, WEISS, "pulver", dichte=6.9, sinkt=10),
    "Cr2O3": F("Chrom(III)-oxid", "Cr₂O₃", 152.0, (0.24, 0.40, 0.20), "pulver", dichte=0.7, sinkt=12),
    "Mn2O3": F("Mangan(III)-oxid", "Mn₂O₃", 157.9, (0.12, 0.08, 0.07), "pulver", dichte=2.0, sinkt=8),
    "Na2O2": F("Natriumperoxid", "Na₂O₂", 78.0, (0.94, 0.92, 0.74), "pulver", dichte=2.8),
    "KO2": F("Kaliumhyperoxid", "KO₂", 71.1, (0.93, 0.66, 0.20), "pulver", dichte=2.1),
    "Li2O": F("Lithiumoxid", "Li₂O", 29.9, WEISS, "pulver", dichte=2.0),
    "Al2S3": F("Aluminiumsulfid", "Al₂S₃", 150.2, (0.72, 0.70, 0.58), "pulver", dichte=2.0),
    "MgS": F("Magnesiumsulfid", "MgS", 56.4, (0.82, 0.74, 0.70), "pulver", dichte=2.7),
    "K2MnO4": F("Kaliummanganat", "K₂MnO₄", 197.1, (0.05, 0.20, 0.10), "pulver", dichte=2.7),
    "CaC2": F("Calciumcarbid", "CaC₂", 64.1, (0.42, 0.41, 0.40), "stueck", dichte=2.2, stueck="brocken"),
    # weitere Metalle als Stücke
    "Al_s": F("Aluminiumfolie", "Al", 26.98, (0.80, 0.81, 0.83), "stueck", dichte=2.7, stueck="folie"),
    "Li_s": F("Lithium", "Li", 6.94, (0.62, 0.62, 0.64), "stueck", dichte=0.53, stueck="klumpen"),
    "Na_s": F("Natrium", "Na", 22.99, (0.78, 0.78, 0.76), "stueck", dichte=0.97, stueck="klumpen"),
    "K_s": F("Kalium", "K", 39.10, (0.66, 0.68, 0.74), "stueck", dichte=0.86, stueck="klumpen"),
    "Ca_s": F("Calcium", "Ca", 40.08, (0.62, 0.61, 0.58), "stueck", dichte=1.55, stueck="klumpen"),
    "Sn_s": F("Zinngranalien", "Sn", 118.7, (0.76, 0.76, 0.77), "stueck", dichte=7.3, stueck="granalie"),
    "Pb_s": F("Bleigranalien", "Pb", 207.2, (0.34, 0.35, 0.39), "stueck", dichte=11.3, stueck="granalie"),
    "Ag_s": F("Silbergranalien", "Ag", 107.9, (0.90, 0.90, 0.90), "stueck", dichte=10.5, stueck="granalie"),
    "MgO": F("Magnesiumoxid", "MgO", 40.3, (0.96, 0.96, 0.96), "pulver", dichte=3.6, sinkt=10,
             gleichung="2 Mg + O₂ → 2 MgO", text="Magnesium verbrennt mit gleißend weißem Licht zu weißem Magnesiumoxid."),
    # lösliche Salze und Feststoffe
    "NaCl": F("Natriumchlorid", "NaCl", 58.44, (0.96, 0.96, 0.97), "kristall", {"Na": 1, "Cl": 1}, s20=35.9, s100=39.1, dH=3.9, keim=1.05, kf=0.12,
              glitzer=0.3),
    "KNO3": F("Kaliumnitrat", "KNO₃", 101.1, (0.96, 0.96, 0.97), "kristall", {"K": 1, "NO3": 1}, s20=31.6, s100=245.0, dH=34.9, keim=1.15, kf=0.3,
              glitzer=0.6, text="Kaliumnitrat kristallisiert beim Abkühlen in langen Nadeln."),
    "CuSO4H": F("Kupfersulfat-Pentahydrat", "CuSO₄·5H₂O", 249.7, (0.10, 0.36, 0.86), "kristall", {"Cu": 1, "SO4": 1}, wasser=5, s20=32.0, s100=114.0,
                dH=11.5, keim=1.12, kf=0.2, glitzer=0.6, text="Blaue Kristalle, sie enthalten Kristallwasser."),
    "CuSO4w": F("Kupfersulfat wasserfrei", "CuSO₄", 159.6, (0.88, 0.90, 0.90), "pulver", {"Cu": 1, "SO4": 1}, s20=20.0, s100=75.0, dH=-66.0,
                k=0.01, kf=0.0, gleichung="CuSO₄·5H₂O → CuSO₄ + 5 H₂O↑",
                text="Beim Erhitzen entweicht das Kristallwasser, das blaue Salz wird weiß. Mit Wasser wird es wieder blau und heiß."),
    "NaOHs": F("Natriumhydroxid", "NaOH", 40.0, (0.97, 0.97, 0.98), "stueck", {"Na": 1}, oh=1, s20=109.0, s100=340.0, dH=-44.5, k=0.10, kf=0.1,
               keim=1.2, dichte=2.1, stueck="perle"),
    "Na2CO3": F("Natriumcarbonat (Soda)", "Na₂CO₃", 106.0, WEISS, "pulver", {"Na": 2, "CO3": 1}, s20=21.5, s100=45.0, dH=-26.7, keim=1.2, kf=0.2),
    "NaHCO3": F("Natriumhydrogencarbonat (Natron)", "NaHCO₃", 84.0, WEISS, "pulver", {"Na": 1, "CO3": 1}, oh=-1, s20=9.6, s100=23.6, dH=18.7, kf=0.2, keim=1.1),
    "CitH3": F("Citronensäure", "C₆H₈O₇", 192.1, WEISS, "kristall", {"Cit": 1}, oh=-3, s20=147.0, s100=526.0, dH=22.0, kf=0.0),
    "CaCl2": F("Calciumchlorid wasserfrei", "CaCl₂", 111.0, WEISS, "pulver", {"Ca": 1, "Cl": 2}, s20=74.5, s100=159.0, dH=-81.3, kf=0.05, keim=1.4,
               k=0.35),
    "NH4Cl": F("Ammoniumchlorid", "NH₄Cl", 53.5, WEISS, "pulver", {"NH3": 1, "Cl": 1}, oh=-1, s20=37.2, s100=77.3, dH=14.8, kf=0.2, keim=1.1, k=0.4),
    "KMnO4": F("Kaliumpermanganat", "KMnO₄", 158.0, (0.16, 0.03, 0.18), "kristall", {"K": 1, "MnO4": 1}, s20=6.4, s100=25.0, dH=43.6, kf=0.1,
               keim=1.1, k=0.05, glitzer=0.8),
    "KI": F("Kaliumiodid", "KI", 166.0, WEISS, "kristall", {"K": 1, "I": 1}, s20=144.0, s100=208.0, dH=20.3, kf=0.1, keim=1.1, k=0.4),
    "FeCl3": F("Eisen(III)-chlorid", "FeCl₃·6H₂O", 270.3, (0.80, 0.50, 0.12), "stueck", {"Fe3": 1, "Cl": 3}, wasser=6, s20=92.0, s100=300.0, dH=-10,
               kf=0.0, k=0.12, stueck="kristall"),
    "FeSO4": F("Eisen(II)-sulfat", "FeSO₄·7H₂O", 278.0, (0.55, 0.76, 0.66), "kristall", {"Fe2": 1, "SO4": 1}, wasser=7, s20=26.6, s100=48.0, dH=16,
               kf=0.1, keim=1.1),
    "CoCl2": F("Cobalt(II)-chlorid", "CoCl₂·6H₂O", 237.9, (0.72, 0.10, 0.28), "stueck", {"Co": 1, "Cl": 2}, wasser=6, s20=52.9, s100=105.0, dH=14,
               kf=0.1, keim=1.2, k=0.12, stueck="kristall"),
    "NiSO4": F("Nickel(II)-sulfat", "NiSO₄·6H₂O", 262.8, (0.10, 0.62, 0.40), "stueck", {"Ni": 1, "SO4": 1}, wasser=6, s20=44.0, s100=77.0, dH=4,
               kf=0.1, keim=1.2, k=0.12, stueck="kristall"),
    "CuSO4k": F("Kupfersulfat-Kristalle", "CuSO₄·5H₂O", 249.7, (0.08, 0.32, 0.86), "stueck", {"Cu": 1, "SO4": 1}, wasser=5, s20=32.0, s100=114.0,
                dH=11.5, kf=0.0, k=0.05, glitzer=0.6, stueck="kristall"),
    "CaCl2k": F("Calciumchlorid-Stücke", "CaCl₂·6H₂O", 219.1, (0.92, 0.94, 0.96), "stueck", {"Ca": 1, "Cl": 2}, wasser=6, s20=147.0, s100=300.0,
                dH=15.0, kf=0.0, k=0.12, stueck="kristall"),
    "MgSO4": F("Magnesiumsulfat (Bittersalz)", "MgSO₄·7H₂O", 246.5, WEISS, "kristall", {"Mg": 1, "SO4": 1}, wasser=7, s20=71.0, s100=150.0, dH=16,
               kf=0.15, keim=1.1, glitzer=0.4),
    "AlK": F("Alaun", "KAl(SO₄)₂·12H₂O", 474.4, (0.95, 0.96, 0.98), "kristall", {"K": 1, "Al": 1, "SO4": 2}, wasser=12, s20=11.4, s100=250.0,
             dH=42, kf=0.2, keim=1.12, glitzer=0.6),
    "Na2SO4": F("Natriumsulfat", "Na₂SO₄", 142.0, WEISS, "pulver", {"Na": 2, "SO4": 1}, s20=19.5, s100=42.5, dH=-2.4, kf=0.1, keim=1.2),
    "NaAc": F("Natriumacetat-Trihydrat", "CH₃COONa·3H₂O", 136.1, (0.96, 0.97, 0.98), "kristall", {"Na": 1, "Ac": 1}, wasser=3, s20=76.0, s100=900.0,
              dH=36.0, kf=0.5, keim=99.0, k=0.35, glitzer=0.6, gleichung="Na⁺ + CH₃COO⁻ + 3 H₂O → CH₃COONa·3H₂O",
              text="Die übersättigte Lösung erstarrt am Impfkristall schlagartig und wird heiß: das Prinzip des Taschenwärmers."),
    "LiCl": F("Lithiumchlorid", "LiCl", 42.4, WEISS, "pulver", {"Li": 1, "Cl": 1}, s20=83.0, s100=128.0, dH=-37, kf=0.0),
    "SrCl2": F("Strontiumchlorid", "SrCl₂·6H₂O", 266.6, WEISS, "pulver", {"Sr": 1, "Cl": 2}, wasser=6, s20=106.0, s100=206.0, dH=20, kf=0.0),
    "KCl": F("Kaliumchlorid", "KCl", 74.6, WEISS, "pulver", {"K": 1, "Cl": 1}, s20=34.0, s100=56.7, dH=17.2, kf=0.1, keim=1.1),
    "BaCl2": F("Bariumchlorid", "BaCl₂·2H₂O", 244.3, WEISS, "pulver", {"Ba": 1, "Cl": 2}, wasser=2, s20=35.8, s100=58.0, dH=20, kf=0.1, keim=1.2),
    "Glc_s": F("Traubenzucker", "C₆H₁₂O₆", 180.2, WEISS, "pulver", {"Glc": 1}, s20=90.0, s100=400.0, dH=11, kf=0.0),
    "Lum_s": F("Luminol", "C₈H₇N₃O₂", 177.2, (0.93, 0.89, 0.66), "pulver", {"Luminol": 1}, s20=1.0, s100=3.0, dH=0, kf=0.0),
    # weitere lösliche Salze
    "NaNO3": F("Natriumnitrat", "NaNO₃", 85.0, WEISS, "pulver", {"Na": 1, "NO3": 1}, s20=88, s100=180, dH=20.5, kf=0.1, keim=1.2),
    "K2SO4": F("Kaliumsulfat", "K₂SO₄", 174.3, WEISS, "pulver", {"K": 2, "SO4": 1}, s20=11.1, s100=24.1, dH=23.8, kf=0.1, keim=1.2),
    "NaBr": F("Natriumbromid", "NaBr", 102.9, WEISS, "pulver", {"Na": 1, "Br": 1}, s20=90.5, s100=121, dH=-0.6, kf=0.1, keim=1.2),
    "KBr": F("Kaliumbromid", "KBr", 119.0, WEISS, "pulver", {"K": 1, "Br": 1}, s20=65, s100=103, dH=19.9, kf=0.1, keim=1.2),
    "NaI": F("Natriumiodid", "NaI", 149.9, WEISS, "pulver", {"Na": 1, "I": 1}, s20=179, s100=302, dH=-7.5, kf=0.1, keim=1.2),
    "Na2SO3": F("Natriumsulfit", "Na₂SO₃", 126.0, WEISS, "pulver", {"Na": 2, "SO3": 1}, s20=27, s100=28, dH=-11, kf=0.1, keim=1.2),
    "Na2S": F("Natriumsulfid", "Na₂S", 78.0, (0.9, 0.86, 0.66), "pulver", {"Na": 2, "S2": 1}, s20=18.6, s100=39, dH=-63, kf=0.1, keim=1.2),
    "Na3PO4": F("Natriumphosphat", "Na₃PO₄", 163.9, WEISS, "pulver", {"Na": 3, "PO4": 1}, s20=12.1, s100=94, dH=-64, kf=0.1, keim=1.2),
    "Na2Ox": F("Natriumoxalat", "Na₂C₂O₄", 134.0, WEISS, "pulver", {"Na": 2, "C2O4": 1}, s20=3.4, s100=6.3, dH=16, kf=0.1, keim=1.2),
    "K2CrO4": F("Kaliumchromat", "K₂CrO₄", 194.2, (0.98, 0.86, 0.12), "kristall", {"K": 2, "CrO4": 1}, s20=63, s100=79, dH=19, kf=0.1, keim=1.2),
    "K2Cr2O7": F("Kaliumdichromat", "K₂Cr₂O₇", 294.2, (0.95, 0.34, 0.03), "kristall", {"K": 2, "CrO4": 2}, s20=12.3, s100=94, dH=72, kf=0.1, keim=1.2, oh=-2, wasser=-1, glitzer=0.4),
    "NH4Cr": F("Ammoniumdichromat", "(NH₄)₂Cr₂O₇", 252.1, (0.93, 0.36, 0.05), "kristall", {"NH3": 2, "CrO4": 2}, s20=36, s100=156, dH=54, kf=0.1, keim=1.2, oh=-4, wasser=-1, glitzer=0.4, dichte=2.1),
    "NaNO2": F("Natriumnitrit", "NaNO₂", 69.0, (0.95, 0.93, 0.82), "pulver", {"Na": 1, "Nit": 1}, s20=82, s100=163, dH=14, kf=0.1, keim=1.2),
    "KNO2": F("Kaliumnitrit", "KNO₂", 85.1, (0.95, 0.93, 0.82), "pulver", {"K": 1, "Nit": 1}, s20=306, s100=413, dH=13, kf=0.1, keim=1.2),
    "NaHSO4": F("Natriumhydrogensulfat", "NaHSO₄", 120.1, WEISS, "pulver", {"Na": 1, "SO4": 1}, s20=40, s100=100, dH=-7, kf=0.1, keim=1.2, oh=-1),
    "ZnSO4": F("Zinksulfat", "ZnSO₄·7H₂O", 287.5, WEISS, "kristall", {"Zn": 1, "SO4": 1}, s20=96, s100=200, dH=17, kf=0.1, keim=1.2, wasser=7),
    "ZnCl2": F("Zinkchlorid", "ZnCl₂", 136.3, WEISS, "pulver", {"Zn": 1, "Cl": 2}, s20=395, s100=614, dH=-73, kf=0.1, keim=1.2),
    "ZnNO3": F("Zinknitrat", "Zn(NO₃)₂·6H₂O", 297.5, WEISS, "pulver", {"Zn": 1, "NO3": 2}, s20=200, s100=500, dH=20, kf=0.1, keim=1.2, wasser=6),
    "ZnI2": F("Zinkiodid", "ZnI₂", 319.2, (0.93, 0.91, 0.84), "pulver", {"Zn": 1, "I": 2}, s20=432, s100=510, dH=-48, kf=0.1, keim=1.2),
    "AlCl3": F("Aluminiumchlorid", "AlCl₃", 133.3, (0.94, 0.93, 0.84), "pulver", {"Al": 1, "Cl": 3}, s20=46, s100=49, dH=-329, kf=0.1, keim=1.2),
    "AlI3": F("Aluminiumiodid", "AlI₃", 407.7, (0.9, 0.86, 0.78), "pulver", {"Al": 1, "I": 3}, s20=200, s100=300, dH=-385, kf=0.1, keim=1.2),
    "MgCl2": F("Magnesiumchlorid", "MgCl₂·6H₂O", 203.3, WEISS, "pulver", {"Mg": 1, "Cl": 2}, s20=167, s100=367, dH=-12, kf=0.1, keim=1.2, wasser=6),
    "MgI2": F("Magnesiumiodid", "MgI₂", 278.1, WEISS, "pulver", {"Mg": 1, "I": 2}, s20=148, s100=190, dH=-213, kf=0.1, keim=1.2),
    "FeCl2": F("Eisen(II)-chlorid", "FeCl₂·4H₂O", 198.8, (0.6, 0.76, 0.62), "pulver", {"Fe2": 1, "Cl": 2}, s20=160, s100=300, dH=-17, kf=0.1, keim=1.2, wasser=4),
    "FeCl3w": F("Eisen(III)-chlorid wasserfrei", "FeCl₃", 162.2, (0.16, 0.13, 0.1), "pulver", {"Fe3": 1, "Cl": 3}, s20=92, s100=536, dH=-130, kf=0.1, keim=1.2),
    "CuCl2": F("Kupfer(II)-chlorid", "CuCl₂·2H₂O", 170.5, (0.2, 0.62, 0.6), "kristall", {"Cu": 1, "Cl": 2}, s20=110, s100=192, dH=-5, kf=0.1, keim=1.2, wasser=2),
    "CuNO3": F("Kupfer(II)-nitrat", "Cu(NO₃)₂·3H₂O", 241.6, (0.12, 0.36, 0.8), "kristall", {"Cu": 1, "NO3": 2}, s20=267, s100=900, dH=10, kf=0.1, keim=1.2, wasser=3),
    "AgNO3s": F("Silbernitrat", "AgNO₃", 169.9, WEISS, "kristall", {"Ag": 1, "NO3": 1}, s20=216, s100=733, dH=22.6, kf=0.1, keim=1.2),
    "PbNO3s": F("Blei(II)-nitrat", "Pb(NO₃)₂", 331.2, WEISS, "kristall", {"Pb": 1, "NO3": 2}, s20=54, s100=127, dH=37.7, kf=0.1, keim=1.2),
    "SnCl2": F("Zinn(II)-chlorid", "SnCl₂·2H₂O", 225.6, WEISS, "pulver", {"Sn2": 1, "Cl": 2}, s20=84, s100=270, dH=1, kf=0.1, keim=1.2, wasser=2),
    "MnSO4": F("Mangan(II)-sulfat", "MnSO₄·H₂O", 169.0, (0.94, 0.78, 0.78), "pulver", {"Mn": 1, "SO4": 1}, s20=70, s100=80, dH=-20, kf=0.1, keim=1.2, wasser=1),
    "CrK": F("Chromalaun", "KCr(SO₄)₂·12H₂O", 499.4, (0.24, 0.1, 0.28), "kristall", {"K": 1, "Cr3": 1, "SO4": 2}, s20=24.4, s100=50, dH=56, kf=0.1, keim=1.2, wasser=12, glitzer=0.6),
    "K2CO3": F("Kaliumcarbonat (Pottasche)", "K₂CO₃", 138.2, WEISS, "pulver", {"K": 2, "CO3": 1}, s20=111, s100=156, dH=-31, kf=0.1, keim=1.2),
    "OxH2": F("Oxalsäure", "H₂C₂O₄·2H₂O", 126.1, WEISS, "pulver", {"C2O4": 1}, s20=13, s100=120, dH=52, kf=0.1, keim=1.2, oh=-2, wasser=2),
    "KSCNs": F("Kaliumthiocyanat", "KSCN", 97.2, WEISS, "pulver", {"K": 1, "SCN": 1}, s20=217, s100=670, dH=24, kf=0.1, keim=1.2),
    "CaNO3": F("Calciumnitrat", "Ca(NO₃)₂·4H₂O", 236.1, WEISS, "pulver", {"Ca": 1, "NO3": 2}, s20=430, s100=1000, dH=33, kf=0.1, keim=1.2, wasser=4),
    "BaNO3": F("Bariumnitrat", "Ba(NO₃)₂", 261.3, WEISS, "pulver", {"Ba": 1, "NO3": 2}, s20=9.0, s100=34, dH=40, kf=0.1, keim=1.2),
    "KOHs": F("Kaliumhydroxid", "KOH", 56.1, (0.97, 0.97, 0.98), "stueck", {"K": 1}, oh=1, s20=112.0, s100=178.0, dH=-57.6, k=0.10, kf=0.1,
              keim=1.2, dichte=2.0, stueck="perle"),
    "BaOH2": F("Bariumhydroxid-Octahydrat", "Ba(OH)₂·8H₂O", 315.5, WEISS, "pulver", {"Ba": 1}, oh=2, wasser=8, s20=7.4, s100=200.0, dH=54, kf=0.1,
               keim=1.2),
    "CoCl2w": F("Cobalt(II)-chlorid wasserfrei", "CoCl₂", 129.8, (0.16, 0.34, 0.80), "pulver", {"Co": 1, "Cl": 2}, s20=52.9, s100=105.0, dH=-79, kf=0.0),
    # Metalle und Stücke
    "Zn_s": F("Zinkgranalien", "Zn", 65.38, (0.60, 0.63, 0.67), "stueck", dichte=7.1, stueck="granalie"),
    "Mg_s": F("Magnesiumband", "Mg", 24.31, (0.72, 0.73, 0.75), "stueck", dichte=1.74, stueck="band"),
    "Fe_s": F("Eisennagel", "Fe", 55.85, (0.46, 0.47, 0.49), "stueck", dichte=7.87, stueck="nagel"),
    "Cu_s": F("Kupferdraht", "Cu", 63.55, (0.78, 0.40, 0.24), "stueck", dichte=8.96, stueck="draht"),
    "Marmor": F("Marmorstücke", "CaCO₃", 100.1, (0.90, 0.88, 0.85), "stueck", dichte=2.7, stueck="brocken"),
    "Eis": F("Eiswürfel", "H₂O (fest)", 18.015, (0.80, 0.90, 0.96), "stueck", dichte=0.917, stueck="wuerfel"),
}

GASE = {                                  # Name, Formel, Dichte g/l, Farbe des Gases (Absorption)
    "Luft": ("Luft", "N₂/O₂", 1.19, (0, 0, 0)),
    "H2": ("Wasserstoff", "H₂", 0.083, (0, 0, 0)),
    "O2": ("Sauerstoff", "O₂", 1.31, (0, 0, 0)),
    "CO2": ("Kohlenstoffdioxid", "CO₂", 1.81, (0, 0, 0)),
    "SO2": ("Schwefeldioxid", "SO₂", 2.63, (0, 0, 0)),
    "NH3g": ("Ammoniak", "NH₃", 0.70, (0, 0, 0)),
    "Cl2": ("Chlor", "Cl₂", 2.9, (0.16, 0.05, 0.60)),
    "NO2": ("Stickstoffdioxid", "NO₂", 1.9, (0.10, 0.55, 1.60)),
    "NO": ("Stickstoffmonooxid", "NO", 1.23, (0, 0, 0)),
    "Br2g": ("Bromdampf", "Br₂", 6.5, (0.16, 0.85, 2.20)),
    "I2g": ("Ioddampf", "I₂", 10.4, (0.90, 1.90, 0.45)),
    "HCl": ("Chlorwasserstoff", "HCl", 1.49, (0, 0, 0)),
    "H2S": ("Schwefelwasserstoff", "H₂S", 1.39, (0, 0, 0)),
    "NH2Clg": ("Chloramin", "NH₂Cl", 2.1, (0, 0, 0)),
    "C2H2": ("Acetylen", "C₂H₂", 1.06, (0, 0, 0)),
    "CO": ("Kohlenstoffmonooxid", "CO", 1.14, (0, 0, 0)),
    "N2": ("Stickstoff", "N₂", 1.14, (0, 0, 0)),
    "EtOHg": ("Ethanoldampf", "C₂H₅OH", 1.88, (0, 0, 0)),
    "Bzng": ("Benzindampf", "C₇H₁₆", 4.1, (0, 0, 0)),
}

# Gase, vor denen das Labor warnt
GIFTIG = {
    "Cl2": "giftig und ätzend für die Lunge", "SO2": "giftig, stechender Geruch", "NO2": "sehr giftig, wirkt oft erst nach Stunden",
    "NO": "giftig, wird an der Luft zu braunem Stickstoffdioxid", "H2S": "sehr giftig, riecht nach faulen Eiern", "HCl": "ätzend, stechender Geruch",
    "NH3g": "giftig, stechender Geruch", "Br2g": "sehr giftig und ätzend", "I2g": "reizend", "NH2Clg": "giftig und reizend", "CO": "giftig und geruchlos",
}
# Brennbare Gase: Zündgrenzen in Luft (Anteile), Sauerstoffbedarf je mol, Verbrennungswärme kJ/mol, Gleichung
BRENNGAS = {
    "H2": (0.04, 0.76, 0.5, 286, "2 H₂ + O₂ → 2 H₂O"), "C2H2": (0.025, 0.82, 2.5, 1300, "2 C₂H₂ + 5 O₂ → 4 CO₂ + 2 H₂O"),
    "CO": (0.12, 0.75, 0.5, 283, "2 CO + O₂ → 2 CO₂"), "H2S": (0.04, 0.46, 1.5, 519, "2 H₂S + 3 O₂ → 2 SO₂ + 2 H₂O"),
    "EtOHg": (0.033, 0.19, 3.0, 1367, "C₂H₅OH + 3 O₂ → 2 CO₂ + 3 H₂O"), "Bzng": (0.011, 0.067, 11.0, 4817, "C₇H₁₆ + 11 O₂ → 7 CO₂ + 8 H₂O"),
}

# Indikatoren: Absorption je cm bei 1 ml Lösung in 100 ml, Stützstellen über dem pH-Wert
INDIKATOREN = {
    "PP": ("Phenolphthalein", [(8.0, (0, 0, 0)), (8.7, (.01, .06, .03)), (9.4, (.02, .34, .14)), (10.2, (.03, .62, .25)), (12.8, (.03, .60, .24)),
                               (13.8, (0, .05, .03))]),
    "BTB": ("Bromthymolblau", [(5.8, (.02, .07, .62)), (6.6, (.10, .06, .50)), (7.1, (.34, .08, .30)), (7.7, (.60, .22, .06)), (9, (.70, .27, .03))]),
    "MO": ("Methylorange", [(3.0, (.01, .55, .42)), (3.7, (.01, .30, .52)), (4.5, (.01, .10, .62))]),
    "LM": ("Lackmus", [(4.5, (.03, .42, .30)), (6.5, (.22, .40, .16)), (8.3, (.52, .32, .05))]),
    "UI": ("Universalindikator", [(1, (.02, .60, .55)), (3, (.02, .42, .58)), (4.5, (.02, .22, .60)), (6, (.05, .07, .60)), (7, (.35, .05, .45)),
                                  (8.5, (.55, .12, .18)), (10, (.62, .32, .04)), (12, (.42, .60, .05))]),
    "RK": ("Rotkohlsaft", [(1.5, (.02, .56, .34)), (3, (.03, .46, .22)), (5, (.16, .44, .13)), (7, (.38, .42, .08)), (8.3, (.52, .28, .06)),
                           (9.5, (.55, .14, .12)), (11, (.42, .08, .24)), (12.3, (.24, .06, .42)), (13.2, (.05, .10, .55))]),
}

FLAMMEN = {                               # Flammenfärbung: Farbe und Name des Elements
    "Li": ((1.0, 0.10, 0.16), "karminrot"), "Na": ((1.0, 0.62, 0.08), "gelb"), "K": ((0.72, 0.42, 1.0), "violett"),
    "Ca": ((1.0, 0.34, 0.10), "ziegelrot"), "Sr": ((1.0, 0.06, 0.08), "tiefrot"), "Ba": ((0.55, 1.0, 0.25), "fahlgrün"),
    "Cu": ((0.10, 1.0, 0.55), "blaugrün"),
}


@dataclass(frozen=True)
class Chemikalie:
    """Flasche oder Dose im Regal. teile: mol je Liter bei 1 mol/l (Lösung), je ml (rein) oder je Gramm (fest)."""
    name: str
    formel: str
    art: str                              # 'loesung', 'fluessig', 'fest', 'tropfen'
    gruppe: str
    teile: dict
    menge: float                          # vorgeschlagene Menge (ml oder g)
    maximum: float
    konz: tuple = ()                      # wählbare Konzentrationen in mol/l
    vorgabe: float = 1.0
    gefahr: str = ""
    text: str = ""
    dichte: float = 1.0
    wasser: float = 1.0                   # Wasseranteil je ml bei Lösungen


C = Chemikalie
_g = lambda k, x=1.0: {k: x / FEST[k].M}                  # noqa: E731  Feststoff je Gramm
CHEMIKALIEN = {
    "wasser": C("Wasser (destilliert)", "H₂O", "fluessig", "Haushalt", {"H2O": 0.0553}, 100, 500),
    # Säuren und Basen
    "hcl": C("Salzsäure", "HCl", "loesung", "Säuren & Basen", {"Cl": 1}, 20, 250, (0.1, 1.0, 3.0, 12.0), 1.0, "ätzend",
             "Starke Säure. Löst unedle Metalle unter Wasserstoffbildung und Kalk unter Aufschäumen. 12 mol/l ist konzentriert und raucht."),
    "h2so4": C("Schwefelsäure, verdünnt", "H₂SO₄", "loesung", "Säuren & Basen", {"SO4": 1}, 20, 250, (0.05, 0.5, 1.0), 0.5, "ätzend"),
    "h2so4k": C("Schwefelsäure, konzentriert", "H₂SO₄", "fluessig", "Säuren & Basen", {"H2SO4": 0.01663, "SO4": 0.00137, "H2O": 0.0041}, 10, 200, gefahr="stark ätzend",
                dichte=1.84, text="Zieht Wasser an sich und wird dabei sehr heiß. Immer die Säure ins Wasser geben, nie umgekehrt."),
    "hno3": C("Salpetersäure", "HNO₃", "loesung", "Säuren & Basen", {"NO3": 1}, 20, 200, (0.1, 2.0, 14.0), 2.0, "ätzend, brandfördernd",
              "Löst auch Kupfer und Silber. Konzentriert (14 mol/l) entsteht dabei braunes Stickstoffdioxid."),
    "h3po4": C("Phosphorsäure", "H₃PO₄", "loesung", "Säuren & Basen", {"PO4": 1}, 20, 200, (0.1, 1.0, 5.0), 1.0, "ätzend", "Mittelstarke Säure."),
    "essig": C("Essigsäure", "CH₃COOH", "loesung", "Säuren & Basen", {"Ac": 1}, 50, 250, (0.1, 0.85, 2.0), 0.85, "reizend",
               "Schwache Säure. 0,85 mol/l entspricht Haushaltsessig."),
    "citro": C("Citronensäure", "C₆H₈O₇", "fest", "Säuren & Basen", _g("CitH3"), 5, 50, gefahr="reizt die Augen"),
    "oxals": C("Oxalsäure", "H₂C₂O₄·2H₂O", "fest", "Säuren & Basen", _g("OxH2"), 1, 20, gefahr="gesundheitsschädlich", text="Entfärbt warmes Permanganat."),
    "naoh": C("Natronlauge", "NaOH", "loesung", "Säuren & Basen", {"Na": 1}, 20, 250, (0.1, 1.0, 3.0, 8.0), 1.0, "ätzend"),
    "naohs": C("Natriumhydroxid-Plätzchen", "NaOH", "fest", "Säuren & Basen", _g("NaOHs"), 4, 40, gefahr="stark ätzend",
               text="Löst sich unter starker Erwärmung."),
    "koh": C("Kaliumhydroxid-Plätzchen", "KOH", "fest", "Säuren & Basen", _g("KOHs"), 4, 40, gefahr="stark ätzend", text="Löst sich unter starker Erwärmung."),
    "nh3": C("Ammoniakwasser", "NH₃", "loesung", "Säuren & Basen", {"NH3": 1}, 20, 200, (0.1, 2.0, 6.0, 13.0), 2.0, "ätzend, stechender Geruch"),
    "kalkw": C("Kalkwasser", "Ca(OH)₂", "loesung", "Säuren & Basen", {"Ca": 1}, 100, 250, (0.02,), 0.02, "reizend",
               "Klare Lösung, wird mit CO₂ milchig trüb."),
    "kalk": C("Calciumhydroxid", "Ca(OH)₂", "fest", "Säuren & Basen", _g("CaOH2"), 2, 30, gefahr="reizend"),
    "cao": C("Calciumoxid (Branntkalk)", "CaO", "fest", "Säuren & Basen", _g("CaO"), 8, 60, gefahr="ätzend", text="Wird mit Wasser kochend heiß."),
    "baoh2": C("Bariumhydroxid", "Ba(OH)₂·8H₂O", "fest", "Säuren & Basen", _g("BaOH2"), 16, 60, gefahr="giftig, ätzend",
               text="Wird mit Ammoniumchlorid eiskalt."),
    # Salzlösungen
    "cuso4l": C("Kupfersulfat-Lösung", "CuSO₄", "loesung", "Lösungen", {"Cu": 1, "SO4": 1}, 50, 250, (0.1, 0.5, 1.0), 0.5, "umweltgefährlich"),
    "agno3": C("Silbernitrat-Lösung", "AgNO₃", "loesung", "Lösungen", {"Ag": 1, "NO3": 1}, 20, 200, (0.05, 0.1, 0.5), 0.1,
               "ätzend, färbt Haut schwarz"),
    "bacl2l": C("Bariumchlorid-Lösung", "BaCl₂", "loesung", "Lösungen", {"Ba": 1, "Cl": 2}, 20, 200, (0.1, 0.5), 0.1, "giftig"),
    "pbno3": C("Bleinitrat-Lösung", "Pb(NO₃)₂", "loesung", "Lösungen", {"Pb": 1, "NO3": 2}, 20, 200, (0.02, 0.1), 0.02, "giftig"),
    "kil": C("Kaliumiodid-Lösung", "KI", "loesung", "Lösungen", {"K": 1, "I": 1}, 20, 200, (0.04, 0.2, 1.0), 0.2),
    "fecl3l": C("Eisen(III)-chlorid-Lösung", "FeCl₃", "loesung", "Lösungen", {"Fe3": 1, "Cl": 3}, 20, 200, (0.01, 0.1, 0.5), 0.1, "ätzend"),
    "kscn": C("Kaliumthiocyanat-Lösung", "KSCN", "loesung", "Lösungen", {"K": 1, "SCN": 1}, 10, 100, (0.01, 0.1), 0.1, "gesundheitsschädlich",
              "Färbt Eisen(III) blutrot."),
    "kfecn4": C("Gelbes Blutlaugensalz", "K₄[Fe(CN)₆]", "loesung", "Lösungen", {"K": 4, "FeCN4": 1}, 10, 100, (0.05,), 0.05,
                text="Bildet mit Eisen(III) Berliner Blau."),
    "kfecn3": C("Rotes Blutlaugensalz", "K₃[Fe(CN)₆]", "loesung", "Lösungen", {"K": 3, "FeCN3": 1}, 5, 100, (0.02,), 0.02),
    "thio": C("Natriumthiosulfat-Lösung", "Na₂S₂O₃", "loesung", "Lösungen", {"Na": 2, "S2O3": 1}, 20, 200, (0.05, 0.1, 0.3), 0.1),
    "wasserglas": C("Wasserglas (verdünnt)", "Na₂SiO₃", "loesung", "Lösungen", {"Na": 2, "SiO3": 1}, 200, 500, (1.5,), 1.5, "ätzend",
                    "Aus Salzkristallen wachsen darin farbige Röhren: der chemische Garten."),
    "naclo": C("Chlorreiniger (Natriumhypochlorit)", "NaClO", "loesung", "Lösungen", {"Na": 2.2, "Cl": 1.1, "ClO": 1}, 20, 200, (0.1, 0.7, 1.8), 0.7,
               "ätzend, nie mit Säure mischen", "Bleicht Farbstoffe. Mit Säure entsteht giftiges Chlorgas."),
    "chlorw": C("Chlorwasser", "Cl₂", "loesung", "Lösungen", {"Cl2aq": 1}, 20, 200, (0.05,), 0.05, "giftig, reizend"),
    "bromw": C("Bromwasser", "Br₂", "loesung", "Lösungen", {"Br2": 1}, 20, 200, (0.02, 0.15), 0.02, "giftig, ätzend"),
    "na2s": C("Natriumsulfid-Lösung", "Na₂S", "loesung", "Lösungen", {"Na": 2, "S2": 1}, 10, 100, (0.1, 0.5), 0.1, "ätzend, giftig",
              "Fällt die meisten Schwermetalle als farbige Sulfide. Mit Säure entsteht giftiger Schwefelwasserstoff."),
    "soda_l": C("Soda-Lösung", "Na₂CO₃", "loesung", "Lösungen", {"Na": 2, "CO3": 1}, 20, 200, (0.1, 1.0), 0.1, "reizt die Augen"),
    "nacll": C("Kochsalzlösung", "NaCl", "loesung", "Lösungen", {"Na": 1, "Cl": 1}, 20, 200, (0.1, 1.0), 0.1),
    "na2so4l": C("Natriumsulfat-Lösung", "Na₂SO₄", "loesung", "Lösungen", {"Na": 2, "SO4": 1}, 100, 400, (0.1, 0.5), 0.5),
    "tollens": C("Tollens-Reagenz", "[Ag(NH₃)₂]⁺", "loesung", "Lösungen", {"Ag": 1, "NO3": 1, "NH3": 3.4, "Na": 0.5}, 10, 60, (0.1,), 0.1,
                 "ätzend, immer frisch verwenden", "Ammoniakalische Silberlösung für den Silberspiegel."),
    # Salze
    "nacl": C("Kochsalz", "NaCl", "fest", "Salze", _g("NaCl"), 5, 100),
    "kno3": C("Kaliumnitrat", "KNO₃", "fest", "Salze", _g("KNO3"), 30, 150, gefahr="brandfördernd",
              text="Heiß sehr gut, kalt schlecht löslich: kristallisiert beim Abkühlen."),
    "cuso4": C("Kupfersulfat", "CuSO₄·5H₂O", "fest", "Salze", _g("CuSO4H"), 5, 80, gefahr="umweltgefährlich"),
    "cuso4k": C("Kupfersulfat-Kristalle", "CuSO₄·5H₂O", "fest", "Salze", _g("CuSO4k"), 2, 30, gefahr="umweltgefährlich"),
    "natron": C("Natron", "NaHCO₃", "fest", "Salze", _g("NaHCO3"), 5, 60, text="Schäumt mit Säuren auf."),
    "soda": C("Soda", "Na₂CO₃", "fest", "Salze", _g("Na2CO3"), 5, 60, gefahr="reizt die Augen"),
    "cacl2": C("Calciumchlorid", "CaCl₂", "fest", "Salze", _g("CaCl2"), 10, 80, gefahr="reizt die Augen", text="Löst sich unter Erwärmung."),
    "nh4cl": C("Ammoniumchlorid", "NH₄Cl", "fest", "Salze", _g("NH4Cl"), 15, 80, gefahr="gesundheitsschädlich", text="Löst sich unter Abkühlung."),
    "naac": C("Natriumacetat-Trihydrat", "CH₃COONa·3H₂O", "fest", "Salze", _g("NaAc"), 80, 200,
              text="Bleibt nach dem Abkühlen übersättigt und erstarrt am Impfkristall."),
    "alaun": C("Alaun", "KAl(SO₄)₂·12H₂O", "fest", "Salze", _g("AlK"), 20, 100),
    "bitter": C("Bittersalz", "MgSO₄·7H₂O", "fest", "Salze", _g("MgSO4"), 10, 100),
    "kmno4": C("Kaliumpermanganat", "KMnO₄", "fest", "Salze", _g("KMnO4"), 0.05, 2, gefahr="brandfördernd",
               text="Schon ein Körnchen zieht violette Schlieren."),
    "ki": C("Kaliumiodid", "KI", "fest", "Salze", _g("KI"), 2, 30, text="Katalysiert den Zerfall von Wasserstoffperoxid."),
    "fecl3": C("Eisen(III)-chlorid", "FeCl₃·6H₂O", "fest", "Salze", _g("FeCl3"), 2, 20, gefahr="ätzend"),
    "feso4": C("Eisen(II)-sulfat", "FeSO₄·7H₂O", "fest", "Salze", _g("FeSO4"), 3, 40, gefahr="gesundheitsschädlich"),
    "cocl2": C("Cobalt(II)-chlorid", "CoCl₂·6H₂O", "fest", "Salze", _g("CoCl2"), 2, 20, gefahr="giftig, krebserzeugend"),
    "niso4": C("Nickel(II)-sulfat", "NiSO₄·6H₂O", "fest", "Salze", _g("NiSO4"), 2, 20, gefahr="giftig, krebserzeugend"),
    "cacl2k": C("Calciumchlorid-Stücke", "CaCl₂·6H₂O", "fest", "Salze", _g("CaCl2k"), 2, 20, gefahr="reizt die Augen"),
    "licl": C("Lithiumchlorid", "LiCl", "fest", "Salze", _g("LiCl"), 1, 20, gefahr="gesundheitsschädlich", text="Färbt die Flamme karminrot."),
    "srcl2": C("Strontiumchlorid", "SrCl₂·6H₂O", "fest", "Salze", _g("SrCl2"), 1, 20, gefahr="reizt die Augen", text="Färbt die Flamme tiefrot."),
    "kcl": C("Kaliumchlorid", "KCl", "fest", "Salze", _g("KCl"), 1, 50, text="Färbt die Flamme violett."),
    "bacl2": C("Bariumchlorid", "BaCl₂·2H₂O", "fest", "Salze", _g("BaCl2"), 1, 20, gefahr="giftig", text="Färbt die Flamme fahlgrün."),
    "kbr": C("Kaliumbromid", "KBr", "fest", "Salze", _g("KBr"), 2, 30, gefahr="reizt die Augen"),
    "pottasche": C("Pottasche", "K₂CO₃", "fest", "Salze", _g("K2CO3"), 5, 60, gefahr="reizt die Augen"),
    "napo4": C("Natriumphosphat", "Na₃PO₄", "fest", "Salze", _g("Na3PO4"), 2, 30, gefahr="ätzend"),
    "naso3": C("Natriumsulfit", "Na₂SO₃", "fest", "Salze", _g("Na2SO3"), 2, 30, text="Reduktionsmittel. Mit Säure entsteht Schwefeldioxid."),
    "nano2": C("Natriumnitrit", "NaNO₂", "fest", "Salze", _g("NaNO2"), 2, 20, gefahr="giftig, brandfördernd", text="Mit Säure entstehen braune nitrose Gase."),
    "kcro4": C("Kaliumchromat", "K₂CrO₄", "fest", "Salze", _g("K2CrO4"), 1, 20, gefahr="giftig, krebserzeugend", text="Gelb. Mit Säure wird daraus oranges Dichromat."),
    "kcr2o7": C("Kaliumdichromat", "K₂Cr₂O₇", "fest", "Salze", _g("K2Cr2O7"), 1, 20, gefahr="giftig, krebserzeugend, brandfördernd",
                text="Orange. Wird beim Oxidieren grün."),
    "nh4cr": C("Ammoniumdichromat", "(NH₄)₂Cr₂O₇", "fest", "Salze", _g("NH4Cr"), 8, 40, gefahr="giftig, krebserzeugend, entzündbar",
               text="Zersetzt sich nach dem Zünden wie ein kleiner Vulkan."),
    "crk": C("Chromalaun", "KCr(SO₄)₂·12H₂O", "fest", "Salze", _g("CrK"), 3, 30),
    "mnso4": C("Mangan(II)-sulfat", "MnSO₄·H₂O", "fest", "Salze", _g("MnSO4"), 2, 20, gefahr="gesundheitsschädlich"),
    "znso4": C("Zinksulfat", "ZnSO₄·7H₂O", "fest", "Salze", _g("ZnSO4"), 3, 40, gefahr="gesundheitsschädlich"),
    "sncl2": C("Zinn(II)-chlorid", "SnCl₂·2H₂O", "fest", "Salze", _g("SnCl2"), 2, 20, gefahr="ätzend", text="Reduktionsmittel."),
    "cucl2": C("Kupfer(II)-chlorid", "CuCl₂·2H₂O", "fest", "Salze", _g("CuCl2"), 2, 30, gefahr="gesundheitsschädlich"),
    "cuno3": C("Kupfer(II)-nitrat", "Cu(NO₃)₂·3H₂O", "fest", "Salze", _g("CuNO3"), 2, 30, gefahr="brandfördernd", text="Gibt beim Erhitzen braunes Gas ab."),
    "pbno3s": C("Bleinitrat", "Pb(NO₃)₂", "fest", "Salze", _g("PbNO3s"), 2, 20, gefahr="giftig, brandfördernd"),
    # Metalle und Stücke
    "zink": C("Zinkgranalien", "Zn", "fest", "Metalle & Stücke", _g("Zn_s"), 5, 40),
    "mg": C("Magnesiumband", "Mg", "fest", "Metalle & Stücke", _g("Mg_s"), 0.3, 3, gefahr="leicht entzündbar"),
    "mgp": C("Magnesiumpulver", "Mg", "fest", "Metalle & Stücke", _g("Mg_p"), 1, 10, gefahr="leicht entzündbar"),
    "alu": C("Aluminiumfolie", "Al", "fest", "Metalle & Stücke", _g("Al_s"), 1, 10, text="Löst sich in Lauge und in Salzsäure."),
    "alup": C("Aluminiumpulver", "Al", "fest", "Metalle & Stücke", _g("Al_p"), 1, 20, gefahr="leicht entzündbar"),
    "zinkp": C("Zinkpulver", "Zn", "fest", "Metalle & Stücke", _g("Zn_p"), 3, 20, gefahr="entzündbar"),
    "eisenp": C("Eisenpulver", "Fe", "fest", "Metalle & Stücke", _g("Fe_p"), 5, 30, gefahr="entzündbar"),
    "nagel": C("Eisennägel", "Fe", "fest", "Metalle & Stücke", _g("Fe_s"), 6, 30),
    "kupfer": C("Kupferdraht", "Cu", "fest", "Metalle & Stücke", _g("Cu_s"), 4, 20),
    "kupferp": C("Kupferpulver", "Cu", "fest", "Metalle & Stücke", _g("Cu_p"), 3, 20),
    "zinn": C("Zinngranalien", "Sn", "fest", "Metalle & Stücke", _g("Sn_s"), 4, 20),
    "blei": C("Bleigranalien", "Pb", "fest", "Metalle & Stücke", _g("Pb_s"), 6, 30, gefahr="giftig"),
    "silber": C("Silbergranalien", "Ag", "fest", "Metalle & Stücke", _g("Ag_s"), 3, 15),
    "natrium": C("Natrium", "Na", "fest", "Metalle & Stücke", _g("Na_s"), 0.2, 5, gefahr="reagiert heftig mit Wasser",
                 text="Schwimmt zischend auf dem Wasser. Größere Stücke verpuffen."),
    "kalium": C("Kalium", "K", "fest", "Metalle & Stücke", _g("K_s"), 0.2, 5, gefahr="entzündet sich mit Wasser",
                text="Brennt auf dem Wasser mit violetter Flamme und zerspringt."),
    "lithium": C("Lithium", "Li", "fest", "Metalle & Stücke", _g("Li_s"), 0.1, 3, gefahr="reagiert mit Wasser"),
    "calcium": C("Calcium", "Ca", "fest", "Metalle & Stücke", _g("Ca_s"), 0.5, 5, gefahr="reagiert mit Wasser"),
    "carbid": C("Calciumcarbid", "CaC₂", "fest", "Metalle & Stücke", _g("CaC2"), 3, 20, gefahr="reagiert mit Wasser",
                text="Entwickelt mit Wasser das Brenngas Acetylen."),
    "marmor": C("Marmorstücke", "CaCO₃", "fest", "Metalle & Stücke", _g("Marmor"), 8, 60),
    "mno2": C("Mangandioxid", "MnO₂", "fest", "Metalle & Stücke", _g("MnO2"), 0.5, 10, gefahr="gesundheitsschädlich",
              text="Katalysator: zersetzt Wasserstoffperoxid, ohne sich zu verbrauchen."),
    "eis": C("Eiswürfel", "H₂O", "fest", "Metalle & Stücke", _g("Eis"), 40, 200),
    # Oxide und Nichtmetalle
    "schwefel": C("Schwefelpulver", "S", "fest", "Oxide & Nichtmetalle", _g("S_p"), 3, 30, gefahr="entzündbar", text="Verbrennt mit blauer Flamme."),
    "kohle": C("Aktivkohle", "C", "fest", "Oxide & Nichtmetalle", _g("C_p"), 1, 20, text="Reduziert heiße Metalloxide."),
    "iods": C("Iodkristalle", "I₂", "fest", "Oxide & Nichtmetalle", _g("I2_s"), 1, 15, gefahr="gesundheitsschädlich",
              text="Wird beim Erwärmen zu violettem Dampf."),
    "cuo": C("Kupfer(II)-oxid", "CuO", "fest", "Oxide & Nichtmetalle", _g("CuO"), 3, 30, gefahr="umweltgefährlich"),
    "fe2o3": C("Eisen(III)-oxid", "Fe₂O₃", "fest", "Oxide & Nichtmetalle", _g("Fe2O3"), 5, 30),
    "zno": C("Zinkoxid", "ZnO", "fest", "Oxide & Nichtmetalle", _g("ZnO"), 2, 30, gefahr="umweltgefährlich"),
    "pbo": C("Blei(II)-oxid", "PbO", "fest", "Oxide & Nichtmetalle", _g("PbO"), 3, 20, gefahr="giftig"),
    # Indikatoren und Farbstoffe
    "pp": C("Phenolphthalein", "Indikator", "tropfen", "Indikatoren & Farben", {"PP": 1}, 1, 10, text="Farblos, ab pH 8,2 pink."),
    "btb": C("Bromthymolblau", "Indikator", "tropfen", "Indikatoren & Farben", {"BTB": 1}, 1, 10, text="Sauer gelb, neutral grün, basisch blau."),
    "mo": C("Methylorange", "Indikator", "tropfen", "Indikatoren & Farben", {"MO": 1}, 1, 10, text="Unter pH 3,1 rot, über 4,4 gelb."),
    "lackmus": C("Lackmus", "Indikator", "tropfen", "Indikatoren & Farben", {"LM": 1}, 1, 10, text="Sauer rot, basisch blau."),
    "unitest": C("Universalindikator", "Indikator", "tropfen", "Indikatoren & Farben", {"UI": 1}, 1, 10, text="Zeigt den pH-Wert als Regenbogenfarbe."),
    "rotkohl": C("Rotkohlsaft", "Indikator", "tropfen", "Indikatoren & Farben", {"RK": 1}, 3, 40, text="Der Indikator aus der Küche: rot bis gelbgrün."),
    "mb": C("Methylenblau", "C₁₆H₁₈ClN₃S", "tropfen", "Indikatoren & Farben", {"MBox": 3.1e-6}, 1, 10),
    "tinte": C("Blaue Tinte", "Farbstoff", "tropfen", "Indikatoren & Farben", {"Ink": 4e-6}, 1, 10, text="Macht Strömungen im Glas sichtbar."),
    "rot": C("Lebensmittelfarbe rot", "Farbstoff", "tropfen", "Indikatoren & Farben", {"Rot": 6e-6}, 1, 10),
    "staerke": C("Stärkelösung", "Stärke", "tropfen", "Indikatoren & Farben", {"Staerke": 6e-5}, 3, 40, text="Wird mit Iod tiefblau."),
    "iod": C("Iod-Kaliumiodid-Lösung", "I₂/KI", "loesung", "Indikatoren & Farben", {"I2": 1, "K": 2, "I": 2}, 2, 50, (0.05,), 0.05, "gesundheitsschädlich"),
    # Haushalt und Organisches
    "h2o2": C("Wasserstoffperoxid", "H₂O₂", "loesung", "Haushalt", {"H2O2": 1}, 30, 200, (0.9, 3.0, 9.8), 3.0, "ätzend, brandfördernd",
              "0,9 mol/l entspricht 3 %, 9,8 mol/l sind 30 %."),
    "ethanol": C("Ethanol", "C₂H₅OH", "fluessig", "Haushalt", {"EtOH": 0.01713}, 50, 300, gefahr="leicht entzündbar", dichte=0.789),
    "benzin": C("Waschbenzin", "C₇H₁₆", "fluessig", "Haushalt", {"Bzn": 0.684 / 100.2}, 30, 200, gefahr="leicht entzündbar", dichte=0.684,
                text="Schwimmt auf Wasser und holt Iod und Brom aus der Lösung."),
    "glycerin": C("Glycerin", "C₃H₈O₃", "fluessig", "Haushalt", {"Glyc": 1.26 / 92.09}, 5, 100, dichte=1.26, text="Zähe, süße Flüssigkeit."),
    "oel": C("Speiseöl", "Öl", "fluessig", "Haushalt", {"Oel": 0.92 / 880}, 50, 200, dichte=0.92, text="Mischt sich nicht mit Wasser."),
    "spueli": C("Spülmittel", "Tensid", "tropfen", "Haushalt", {"Tensid": 5e-4}, 3, 30, text="Hält Gasblasen fest und bildet Schaum."),
    "zucker": C("Traubenzucker", "C₆H₁₂O₆", "fest", "Haushalt", _g("Glc_s"), 3, 60),
    "luminol": C("Luminol-Lösung", "C₈H₇N₃O₂", "loesung", "Haushalt", {"Luminol": 1, "Na": 25}, 50, 200, (0.005,), 0.005, "ätzend (Lauge)",
                 "Alkalische Lösung, leuchtet mit Wasserstoffperoxid und Blutlaugensalz blau."),
}
GRUPPEN = ["Haushalt", "Säuren & Basen", "Lösungen", "Salze", "Metalle & Stücke", "Oxide & Nichtmetalle", "Indikatoren & Farben"]


def chemikalie_portion(schluessel, menge, konz=None):
    """Zusammensetzung einer Portion in mol. menge in ml (flüssig) oder g (fest)."""
    c = CHEMIKALIEN[schluessel]
    if c.art == "loesung":
        k = c.vorgabe if konz is None else konz
        p = {s: v * k * menge / 1000 for s, v in c.teile.items()}
        p["H2O"] = p.get("H2O", 0.0) + 0.0553 * menge * max(0.6, 1 - 0.018 * k)
    elif c.art == "tropfen":
        p = {s: v * menge for s, v in c.teile.items()}
        p["H2O"] = 0.0553 * menge
    else:
        p = {s: v * menge for s, v in c.teile.items()}
    return p


def einheit(schluessel):
    """Einheit der Mengenangabe: g für Festes, ml für Flüssiges und Gase."""
    return "g" if CHEMIKALIEN[schluessel].art == "fest" else "ml"
