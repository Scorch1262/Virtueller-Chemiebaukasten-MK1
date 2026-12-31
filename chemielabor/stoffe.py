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
    # Neutrales
    "H2O2": T("Wasserstoffperoxid", "H₂O₂", 34.01),
    "I2": T("Iod", "I₂", 253.8, 0, (22.0, 170.0, 620.0)),
    "Glc": T("Glucose", "C₆H₁₂O₆", 180.16),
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
}
# Metall-Ionen, die OH⁻ binden: Ladung, [(Zahl der OH, lg β)]
HYDROXO = {
    "Fe3": (3, ((1, 11.8), (2, 22.3))), "Al": (3, ((1, 9.0), (2, 17.9), (4, 33.0))), "Zn": (2, ((1, 4.4), (4, 17.7))),
    "Cu": (2, ((1, 6.3),)), "Pb": (2, ((1, 6.3), (3, 13.9))),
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
    "Cl2": ("Chlor", "Cl₂", 2.9, (0.05, 0.02, 0.35)),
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
    "hcl": C("Salzsäure", "HCl", "loesung", "Säuren & Basen", {"Cl": 1}, 20, 250, (0.1, 1.0, 3.0), 1.0, "ätzend",
             "Starke Säure. Löst unedle Metalle unter Wasserstoffbildung und Kalk unter Aufschäumen."),
    "h2so4": C("Schwefelsäure, verdünnt", "H₂SO₄", "loesung", "Säuren & Basen", {"SO4": 1}, 20, 250, (0.05, 0.5, 1.0), 0.5, "ätzend"),
    "essig": C("Essigsäure", "CH₃COOH", "loesung", "Säuren & Basen", {"Ac": 1}, 50, 250, (0.1, 0.85, 2.0), 0.85, "reizend",
               "Schwache Säure. 0,85 mol/l entspricht Haushaltsessig."),
    "citro": C("Citronensäure", "C₆H₈O₇", "fest", "Säuren & Basen", _g("CitH3"), 5, 50, gefahr="reizt die Augen"),
    "naoh": C("Natronlauge", "NaOH", "loesung", "Säuren & Basen", {"Na": 1}, 20, 250, (0.1, 1.0, 3.0), 1.0, "ätzend"),
    "naohs": C("Natriumhydroxid-Plätzchen", "NaOH", "fest", "Säuren & Basen", _g("NaOHs"), 4, 40, gefahr="stark ätzend",
               text="Löst sich unter starker Erwärmung."),
    "nh3": C("Ammoniakwasser", "NH₃", "loesung", "Säuren & Basen", {"NH3": 1}, 20, 200, (0.1, 2.0, 6.0), 2.0, "ätzend, stechender Geruch"),
    "kalkw": C("Kalkwasser", "Ca(OH)₂", "loesung", "Säuren & Basen", {"Ca": 1}, 100, 250, (0.02,), 0.02, "reizend",
               "Klare Lösung, wird mit CO₂ milchig trüb."),
    "kalk": C("Calciumhydroxid", "Ca(OH)₂", "fest", "Säuren & Basen", _g("CaOH2"), 2, 30, gefahr="reizend"),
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
    "soda_l": C("Soda-Lösung", "Na₂CO₃", "loesung", "Lösungen", {"Na": 2, "CO3": 1}, 20, 200, (0.1, 1.0), 0.1, "reizt die Augen"),
    "nacll": C("Kochsalzlösung", "NaCl", "loesung", "Lösungen", {"Na": 1, "Cl": 1}, 20, 200, (0.1, 1.0), 0.1),
    "na2so4l": C("Natriumsulfat-Lösung", "Na₂SO₄", "loesung", "Lösungen", {"Na": 2, "SO4": 1}, 100, 400, (0.1, 0.5), 0.5),
    "tollens": C("Tollens-Reagenz", "[Ag(NH₃)₂]⁺", "loesung", "Lösungen", {"Ag": 1, "NO3": 1, "NH3": 2.6, "Na": 0.6}, 10, 60, (0.1,), 0.1,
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
    # Metalle und Stücke
    "zink": C("Zinkgranalien", "Zn", "fest", "Metalle & Stücke", _g("Zn_s"), 5, 40),
    "mg": C("Magnesiumband", "Mg", "fest", "Metalle & Stücke", _g("Mg_s"), 0.3, 3, gefahr="leicht entzündbar"),
    "nagel": C("Eisennägel", "Fe", "fest", "Metalle & Stücke", _g("Fe_s"), 6, 30),
    "kupfer": C("Kupferdraht", "Cu", "fest", "Metalle & Stücke", _g("Cu_s"), 4, 20),
    "marmor": C("Marmorstücke", "CaCO₃", "fest", "Metalle & Stücke", _g("Marmor"), 8, 60),
    "mno2": C("Mangandioxid", "MnO₂", "fest", "Metalle & Stücke", _g("MnO2"), 0.5, 10, gefahr="gesundheitsschädlich",
              text="Katalysator: zersetzt Wasserstoffperoxid, ohne sich zu verbrauchen."),
    "eis": C("Eiswürfel", "H₂O", "fest", "Metalle & Stücke", _g("Eis"), 40, 200),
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
    "oel": C("Speiseöl", "Öl", "fluessig", "Haushalt", {"Oel": 0.92 / 880}, 50, 200, dichte=0.92, text="Mischt sich nicht mit Wasser."),
    "spueli": C("Spülmittel", "Tensid", "tropfen", "Haushalt", {"Tensid": 5e-4}, 3, 30, text="Hält Gasblasen fest und bildet Schaum."),
    "zucker": C("Traubenzucker", "C₆H₁₂O₆", "fest", "Haushalt", _g("Glc_s"), 3, 60),
    "luminol": C("Luminol-Lösung", "C₈H₇N₃O₂", "loesung", "Haushalt", {"Luminol": 1, "Na": 25}, 50, 200, (0.005,), 0.005, "ätzend (Lauge)",
                 "Alkalische Lösung, leuchtet mit Wasserstoffperoxid und Blutlaugensalz blau."),
}
GRUPPEN = ["Haushalt", "Säuren & Basen", "Lösungen", "Salze", "Metalle & Stücke", "Indikatoren & Farben"]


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
    return "g" if CHEMIKALIEN[schluessel].art == "fest" else "ml"
