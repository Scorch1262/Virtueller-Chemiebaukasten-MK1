"""Prüft Chemie, Geometrie, Laborwelt und alle geführten Versuche. Aufruf: python -m unittest discover -s tests -v"""
import json
import math
import os
import random
import re
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from chemiebaukasten import netz as nz  # noqa: E402
from chemiebaukasten.chemie import Inhalt, siedepunkt  # noqa: E402
from chemiebaukasten.geraete import TYPEN  # noqa: E402
from chemiebaukasten import reaktionen as rk  # noqa: E402
from chemiebaukasten import formel as fo  # noqa: E402
from chemiebaukasten import leitung  # noqa: E402
from chemiebaukasten.labor import Gasprobe, Labor, Schuetteln, umfuellen, zugabe  # noqa: E402
from chemiebaukasten.stoffe import CHEMIKALIEN, FEST, GRUPPEN, TEILCHEN, chemikalie_portion  # noqa: E402
from chemiebaukasten.versuche import VERSUCHE, Spieler  # noqa: E402

REGAL = dict(CHEMIKALIEN)                  # Stoffe im Regal, ohne die später über Formeln angelegten


def misch(*z, t=22.0):
    i = Inhalt()
    for s, m, *k in z:
        i.zugeben(chemikalie_portion(s, m, *k), t)
    return i


def lauf(i, s, dt=1 / 30, watt=0.0):
    gas = {}
    for _ in range(int(s / dt)):
        i.schritt(dt)
        if watt:
            i.heizen(watt, dt)
        for k, x in i.gas.items():
            gas[k] = gas.get(k, 0) + x
        i.gas.clear()
        i.dampf.clear()
    return gas


ATOME = {                                  # Elementbilanz je Teilchen, für die Prüfung der Stoffmengen
    "Cu": ("Cu", "CuOH2", "CuO", "CuSO4H", "CuSO4w", "CuSO4k", "Cu_s", "Cu_p"), "Ag": ("Ag", "AgCl", "AgI"), "Pb": ("Pb", "PbI2"), "Zn": ("Zn", "Zn_s", "ZnOH2"),
    "Ca": ("Ca", "CaCO3", "Marmor", "CaOH2", "CaSO4"), "Fe": ("Fe2", "Fe3", "Fe_s", "FeOH2", "FeOH3"),
}


def menge(i, element):
    return sum(i[k] for k in ATOME[element])


class Stoffe(unittest.TestCase):
    def test_salze_sind_neutral(self):
        for k, f in FEST.items():
            if f.ionen:
                q = sum(TEILCHEN[i].ladung * z for i, z in f.ionen.items()) - f.oh
                self.assertEqual(q, 0, k)

    def test_regal_vollstaendig(self):
        for k, c in REGAL.items():
            self.assertIn(c.gruppe, GRUPPEN)
            self.assertTrue(chemikalie_portion(k, c.menge), k)
            self.assertLessEqual(c.menge, c.maximum)
            if c.konz:
                self.assertIn(c.vorgabe, c.konz)


class Chemie(unittest.TestCase):
    def test_ph_werte(self):
        for z, soll in ((("hcl", 100, 0.1), 1.0), (("hcl", 100, 1.0), 0.0), (("essig", 100, 0.1), 2.88), (("nh3", 100, 0.1), 11.12), (("naoh", 100, 0.1), 13.0),
                        (("soda_l", 100, 0.1), 11.65), (("kalkw", 100, 0.02), 12.6)):
            self.assertAlmostEqual(misch(z).ph(), soll, delta=0.1, msg=str(z))

    def test_neutralisation_waermt(self):
        i = misch(("hcl", 50, 1.0), ("naoh", 50, 1.0))
        self.assertAlmostEqual(i.ph(), 7.0, delta=0.05)
        self.assertTrue(27 < i.t < 30, i.t)

    def test_verduennen_ist_keine_neutralisation(self):
        i = misch(("hcl", 50, 1.0))
        t = i.t
        i.zugeben(chemikalie_portion("wasser", 100))
        self.assertAlmostEqual(i.t, t, delta=0.05)

    def test_kupferhydroxid_und_oxid(self):
        i = misch(("cuso4l", 50, 0.5), ("naoh", 60, 1.0))
        n = menge(i, "Cu")
        lauf(i, 5)
        self.assertGreater(i["CuOH2"], 0.95 * n)
        i.t = 90
        lauf(i, 60)
        self.assertGreater(i["CuO"], 0.8 * n)
        self.assertAlmostEqual(menge(i, "Cu"), n, delta=1e-6 * n + 1e-9)

    def test_ammoniak_komplex(self):
        wenig, viel = misch(("cuso4l", 50, 0.1)), misch(("cuso4l", 50, 0.1), ("nh3", 60, 2.0))
        lauf(viel, 25)
        self.assertGreater(viel.farbe()[0], 5 * wenig.farbe()[0])

    def test_aluminium_ist_amphoter(self):
        i = misch(("alaun", 5), ("wasser", 80))
        lauf(i, 60)
        i.zugeben(chemikalie_portion("naoh", 11, 3.0))
        lauf(i, 4)
        mitte = i["AlOH3"]
        i.zugeben(chemikalie_portion("naoh", 20, 3.0))
        lauf(i, 60)
        self.assertGreater(mitte, 0.008)
        self.assertLess(i["AlOH3"], 0.1 * mitte)

    def test_zink_gibt_wasserstoff(self):
        i = misch(("hcl", 60, 1.0), ("zink", 5))
        zn = menge(i, "Zn")
        g = lauf(i, 60)
        self.assertGreater(g["H2"], 60)
        self.assertAlmostEqual(g["H2"] / 24465, i["Zn"], delta=2e-5)
        self.assertAlmostEqual(menge(i, "Zn"), zn, delta=1e-8)

    def test_kalkwasser(self):
        i = misch(("kalkw", 100, 0.02))
        for _ in range(100):
            i.gas_einleiten("CO2", 0.6)
            lauf(i, 0.1)
        self.assertGreater(i["CaCO3"], 5e-4)

    def test_goldregen(self):
        i = misch(("pbno3", 30, 0.02), ("kil", 30, 0.04), ("wasser", 60))
        lauf(i, 5)
        kalt = i["PbI2"]
        i.t = 90
        lauf(i, 60)
        self.assertGreater(kalt, 3e-4)
        self.assertLess(i["PbI2"], 0.05 * kalt)

    def test_peroxid_zerfall_braucht_katalysator(self):
        self.assertLess(lauf(misch(("h2o2", 40, 3.0)), 20).get("O2", 0), 5)
        self.assertGreater(lauf(misch(("h2o2", 40, 3.0), ("ki", 1)), 40)["O2"], 500)

    def test_siedepunkte(self):
        self.assertAlmostEqual(siedepunkt(0.0), 100.0, delta=0.3)
        self.assertAlmostEqual(siedepunkt(1.0), 78.3, delta=0.4)
        self.assertLess(siedepunkt(0.89), siedepunkt(1.0) + 0.05)      # Azeotrop

    def test_temperatur_steht_beim_sieden(self):
        i = misch(("wasser", 50))
        lauf(i, 60, 0.1, 500)
        self.assertAlmostEqual(i.t, 100, delta=0.5)

    def test_eindampfen_laesst_salz_zurueck(self):
        i = misch(("nacl", 5), ("wasser", 20))
        lauf(i, 500, 0.1, 300)
        self.assertAlmostEqual(i["NaCl"] * 58.44, 5, delta=0.05)
        self.assertLess(i.volumen(), 0.1)

    def test_teilen_erhaelt_menge(self):
        i = misch(("cuso4l", 100, 0.5))
        p = i.entnehmen(30)
        self.assertAlmostEqual(p.volumen(), 30, delta=0.01)
        self.assertAlmostEqual(p["Cu"] + i["Cu"], 0.05, delta=1e-9)
        self.assertAlmostEqual(p.c("Cu"), i.c("Cu"), delta=1e-6)

    def test_oel_schwimmt(self):
        i = misch(("wasser", 50), ("oel", 30))
        self.assertGreater(i.entnehmen(10, "oben").v_oel(), 9.9)
        self.assertLess(i.entnehmen(10, "unten").v_oel(), 1e-9)

    def test_speichern(self):
        i = misch(("cuso4l", 50, 0.5), ("naoh", 20, 1.0))
        lauf(i, 3)
        j = Inhalt()
        j.aus_dict(i.als_dict())
        self.assertAlmostEqual(j.ph(), i.ph(), delta=0.01)
        self.assertAlmostEqual(j.masse(), i.masse(), delta=0.01)


def atome(formel):
    """Zählt Elemente und Ladung einer Formel wie [Fe(CN)₆]⁴⁻ oder CuSO₄·5H₂O."""
    formel = formel.rstrip("↑↓")
    m = re.search("([⁰¹²³⁴⁵⁶⁷⁸⁹]*)([⁺⁻])$", formel)
    q = 0
    if m:
        z = m.group(1).translate(str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789"))
        q = int(z or 1) * (1 if m.group(2) == "⁺" else -1)
        formel = formel[:m.start()]
    aus = {"q": q}
    for teil in formel.translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉[]", "0123456789()")).split("·"):
        f = re.match(r"\d+", teil)
        faktor, teil = int(f.group(0)) if f else 1, teil[f.end():] if f else teil
        stapel = [{}]
        for a, n, auf, zu, m in re.findall(r"([A-Z][a-z]?)(\d*)|(\()|(\))(\d*)", teil):
            if a:
                stapel[-1][a] = stapel[-1].get(a, 0) + int(n or 1)
            elif auf:
                stapel.append({})
            else:
                for k, x in stapel.pop().items():
                    stapel[-1][k] = stapel[-1].get(k, 0) + x * int(m or 1)
        for k, x in stapel[0].items():
            aus[k] = aus.get(k, 0) + faktor * x
    return aus


def ausgeglichen(gleichung):
    seiten = []
    for seite in gleichung.split(" → "):
        summe = {}
        for teil in seite.split(" + "):
            m = re.match(r"(?:(\d+) )?(\S+)$", teil.strip())
            for k, x in atome(m.group(2)).items():
                summe[k] = summe.get(k, 0) + int(m.group(1) or 1) * x
        seiten.append({k: x for k, x in summe.items() if x})
    return seiten[0] == seiten[1], seiten


class FreieReaktionen(unittest.TestCase):
    """Regeln für beliebige Mischungen aus reaktionen.py."""

    def pruefe(self, gleichung):
        ok, seiten = ausgeglichen(gleichung)
        self.assertTrue(ok, f"{gleichung}: {seiten}")

    def test_gleichungen_aus_halbreaktionen_gehen_auf(self):
        n = 0
        for ox, partner in rk.OXIDATION.items():
            for red in partner:
                for ph in (0.0, 13.0):
                    self.pruefe(rk.verbinde(rk.PAARE[ox], rk.PAARE[red], ph)[4])
                    n += 1
        for k, m in rk.METALLE.items():
            for ox in ("NO3k", "NO3v", "Fe3", "Cl2", "Br2", "I2", "MnO4s"):
                self.pruefe(rk.verbinde(rk.PAARE[ox], rk.P({m.ion: 1}, {k: 1}, m.z, m.E), 0.0)[4])
                n += 1
        self.assertGreater(n, 250)

    def test_feste_gleichungen_gehen_auf(self):
        for r in rk.REGELN:
            self.pruefe(r.gl)
        for tafel in (rk.MIT_WASSER, rk.IN_SAEURE, rk.IN_LAUGE):
            for e in tafel.values():
                self.pruefe(e[-2])

    def test_faellungen_gehen_auf(self):
        for k, f in FEST.items():
            if f.pKL is not None and " → " in f.gleichung:
                self.pruefe(f.gleichung)

    def test_paare_quer_durchs_regal(self):
        """Jede siebte Zweiermischung: rechnet stabil, und zu jeder gibt es eine Aussage."""
        keys = list(REGAL)
        paare = [(a, b) for i, a in enumerate(keys) for b in keys[i + 1:]][::7]
        reagiert = 0
        for a, b in paare:
            i = misch(*[(k, min(CHEMIKALIEN[k].menge, 40)) for k in (a, b)])
            for _ in range(24):
                i.schritt(1 / 8)
                i.heizen(0, 1 / 8)
            self.assertTrue(all(math.isfinite(x) and x >= 0 for x in i.n.values()), (a, b))
            self.assertTrue(-60 < i.t < 2300, (a, b, i.t))
            reagiert += any(not m[0].startswith("loesen:") for m in i.meldungen)
            self.assertTrue(all(rk.beurteile(i)), (a, b))
        self.assertGreater(reagiert, len(paare) * 0.13)

    def erwarte(self, zutaten, schluessel, sekunden=20, **k):
        i = misch(*zutaten, **k)
        gas = lauf(i, sekunden, 1 / 15)
        self.assertIn(schluessel, i.gemeldet, (zutaten, i.gemeldet))
        return i, gas

    def test_bekannte_reaktionen(self):
        self.erwarte([("cuso4l", 20, 0.5), ("kil", 30, 1.0)], "redox:CuI:I2")
        i, _ = self.erwarte([("kcr2o7", 1), ("h2so4", 40, 1.0), ("ethanol", 5)], "redox:CrO4:EtOH", 200)
        self.assertGreater(i["Cr3"], 20 * i["CrO4"])
        i, gas = self.erwarte([("kupfer", 4), ("hno3", 30, 14.0)], "loest:NO3k:Cu_s")
        self.assertGreater(gas["NO2"], 500)
        self.erwarte([("nagel", 3), ("hno3", 20, 14.0)], "passiv:Fe_s")
        i, gas = self.erwarte([("alu", 1), ("naoh", 50, 3.0)], "lauge:Al_s", 60)
        self.assertGreater(gas["H2"], 300)
        self.erwarte([("naclo", 40, 0.7), ("hcl", 20, 1.0)], "chlorgas")
        self.erwarte([("naclo", 40, 0.7), ("nh3", 20, 2.0)], "chloramin")
        i, gas = self.erwarte([("wasser", 60), ("carbid", 3)], "wasser:CaC2")
        self.assertGreater(gas["C2H2"], 200)
        i, _ = self.erwarte([("zucker", 20), ("h2so4k", 20)], "kohle", 40)
        self.assertGreater(i["C_p"], 0.4)
        i, _ = self.erwarte([("wasser", 100), ("h2so4k", 20)], "verduennen", 10)
        self.assertTrue(55 < i.t < 90, i.t)
        self.erwarte([("cuso4l", 20, 0.1), ("naoh", 20, 1.0), ("zucker", 3)], "fehling", 40, t=85.0)
        i, _ = self.erwarte([("baoh2", 16), ("nh4cl", 6)], "BaOH2+NH4Cl>BaCl2+NH3g", 30)
        self.assertLess(i.t, 0)

    def test_edle_metalle_reagieren_nicht_mit_salzsaeure(self):
        for m in ("kupfer", "silber"):
            i = misch(("hcl", 50, 3.0), (m, 3))
            self.assertLess(lauf(i, 30, 1 / 15).get("H2", 0), 0.01)
            self.assertIn("edler", rk.beurteile(i)[1])

    def test_feststoffe_brauchen_zuendung(self):
        i = misch(("eisenp", 5), ("schwefel", 3))
        lauf(i, 5, 1 / 15)
        self.assertEqual(i["FeS"], 0)
        self.assertIn("FeS", rk.beurteile(i)[1])
        self.assertTrue(rk.zuenden(i))
        lauf(i, 30, 1 / 15)
        self.assertGreater(i["FeS"], 0.07)

    def test_alkohol_brennt_verduennt_nicht(self):
        i = misch(("ethanol", 20))
        self.assertIn("feuer:EtOH", rk.zuenden(i))
        lauf(i, 20, 1 / 15)
        self.assertLess(i["EtOH"], 0.9 * 20 * 0.01713)
        self.assertEqual(rk.abdecken(i)[0], "Flamme erstickt")
        self.assertEqual(rk.zuenden(misch(("ethanol", 10), ("wasser", 90))), [])

    GESPERRT = {
        "saeure_organisch": [("h2so4k", "ethanol"), ("hno3", "glycerin")], "saeure_oxid": [("h2so4k", "kmno4"), ("h2so4k", "kno3")], "cyan": [("h2so4k", "kfecn4"), ("naclo", "kscn")],
        "ammoniak": [("nh3", "iod"), ("nh3", "bromw")], "peroxid": [("h2o2", "ethanol"), ("h2o2", "citro")], "alkali": [("natrium", "schwefel"), ("kalium", "iods")],
        "brandgemisch": [("kno3", "schwefel"), ("kmno4", "zucker"), ("cuno3", "mgp"), ("nano2", "kohle")], "oxidloesung": [("naclo", "ethanol"), ("bromw", "glycerin")],
        "acetylen": [("cuso4l", "carbid"), ("tollens", "carbid")]}

    def test_jede_sperre_hat_begruendung_und_warnhinweis(self):
        self.assertEqual(set(self.GESPERRT), set(rk.SPERREN))
        for z in rk.SPERREN.values():
            self.assertGreater(len(z.grund), 60, z.key)
            self.assertGreater(len(z.warnung), 40, z.key)
        for key, paare in self.GESPERRT.items():
            for a, b in paare:
                i = misch((a, CHEMIKALIEN[a].menge), (b, CHEMIKALIEN[b].menge))
                lauf(i, 3, 1 / 15)
                zu = rk.sperre(i)
                self.assertIsNotNone(zu, (a, b))
                self.assertEqual(zu[0].key, key, (a, b))
                self.assertGreaterEqual(len(zu[1]), 2, (a, b))
                self.assertIn(zu[0].warnung, rk.beurteile(i)[1])

    def test_berechnete_und_harmlose_mischungen_sind_nicht_gesperrt(self):
        for z in ((("kmno4", 2), ("glycerin", 3)), (("fe2o3", 8), ("alup", 2.7)), (("eisenp", 5), ("schwefel", 3)), (("zucker", 20), ("h2so4k", 20)), (("kcr2o7", 1), ("h2so4", 40, 1.0), ("ethanol", 5)),
                  (("h2o2", 40, 3.0), ("spueli", 5), ("ki", 1)), (("naclo", 40, 0.7), ("spueli", 3)), (("essig", 50, 0.85), ("natron", 5)), (("h2o2", 20, 0.9), ("luminol", 40)), (("natrium", 0.2), ("wasser", 100)),
                  (("bromw", 40, 0.02), ("benzin", 20)), (("kupfer", 4), ("hno3", 30, 14.0))):
            i = misch(*z)
            for _ in range(4):
                lauf(i, 1, 1 / 15)
                self.assertIsNone(rk.sperre(i), z)

    def test_gesperrtes_laesst_sich_nicht_zuenden_oder_erhitzen(self):
        i = misch(("kno3", 5), ("schwefel", 2), ("kohle", 1))
        self.assertEqual(rk.zuenden(i), [])
        vorher = dict(i.n)
        i.t = 500
        lauf(i, 10, 1 / 15, 300)
        self.assertEqual(i.n, vorher)
        self.assertFalse(i.brand)


def erster(formel, art=None):
    """Schlüssel des ersten Treffers zu einer Formel, auf Wunsch mit bestimmtem Zustand."""
    return next(k for k in fo.suche(formel).treffer if art in (None, CHEMIKALIEN[k].art))


class Formeln(unittest.TestCase):
    def test_lesen(self):
        for text, atome, schoen in (("H2O", {"H": 2, "O": 1}, "H₂O"), ("Ca(OH)2", {"Ca": 1, "O": 2, "H": 2}, "Ca(OH)₂"), ("K4[Fe(CN)6]", {"K": 4, "Fe": 1, "C": 6, "N": 6}, "K₄[Fe(CN)₆]"),
                                    ("CuSO4*5H2O", {"Cu": 1, "S": 1, "O": 9, "H": 10}, "CuSO₄·5H₂O"), ("CuSO₄·5H₂O", {"Cu": 1, "S": 1, "O": 9, "H": 10}, "CuSO₄·5H₂O"),
                                    ("CH3-CH2-OH", {"C": 2, "H": 6, "O": 1}, "CH₃CH₂OH"), ("Al2(SO4)3", {"Al": 2, "S": 3, "O": 12}, "Al₂(SO₄)₃"), ("2 H2O", {"H": 2, "O": 1}, "H₂O")):
            f = fo.lies(text)
            self.assertEqual((f.atome, f.schoen), (atome, schoen), text)
        self.assertAlmostEqual(fo.lies("H2O").masse, 18.02, delta=0.01)
        self.assertAlmostEqual(fo.lies("CuSO4*5H2O").masse, 249.7, delta=0.1)
        self.assertEqual(len(fo.ELEMENTE), 118)

    def test_fehler_sind_verstaendlich(self):
        for text, wort in (("Xy2", "Xy"), ("Ca(OH", "schließende"), ("CaOH)2", "öffnende"), ("Cu2+", "Ionen"), ("SO4^2-", "Ionen"), ("Na()", "Klammer"), ("H2O$", "$"), ("H0", "0"), ("", "Formel"), ("H2O*", "Punkt")):
            with self.assertRaises(fo.FormelFehler, msg=text) as e:
                fo.lies(text)
            self.assertIn(wort, str(e.exception), text)

    def test_beliebige_eingaben_stuerzen_nicht_ab(self):
        z = random.Random(3)
        for _ in range(6000):
            text = "".join(z.choice("HCNOSPKBIclaebr()[]·*.0123456789₂+-= ²⁺NaFeCuuoäß/") for _ in range(z.randint(0, 14)))
            e = fo.suche(text)
            self.assertTrue(all(k in CHEMIKALIEN and ":" not in k for k in e.treffer), text)
            self.assertTrue(e.treffer or e.meldung or not text.strip(), text)

    def test_uebliche_formeln_werden_erkannt(self):
        for text, name, art in (("H2O", "Wasser (destilliert)", "fluessig"), ("NaCl", "Kochsalz", "fest"), ("HCl", "Salzsäure", "loesung"), ("NaOH", "Natriumhydroxid-Plätzchen", "fest"), ("C2H5OH", "Ethanol", "fluessig"),
                                ("C2H6O", "Ethanol", "fluessig"), ("CO2", "Kohlenstoffdioxid (Gas)", "gas"), ("O2", "Sauerstoff (Gas)", "gas"), ("AgCl", "Silberchlorid", "fest"), ("CHCl3", "Chloroform", "fluessig"),
                                ("Co(NO3)2", "Cobalt(II)-nitrat", "fest"), ("Fe2(SO4)3", "Eisen(III)-sulfat", "fest"), ("(NH4)2SO4", "Ammoniumsulfat", "fest"), ("KH2PO4", "Kaliumdihydrogenphosphat", "fest"),
                                ("Ni(NO3)2*6H2O", "Nickel(II)-nitrat-Hexahydrat", "fest"), ("HBr", "Bromwasserstoffsäure", "loesung"), ("NaClO", "Chlorreiniger", None), ("Au", "Gold", "fest"), ("CH4", "Methan (Gas)", "gas")):
            k = fo.suche(text).treffer[0]
            if text != "NaClO":
                self.assertEqual((CHEMIKALIEN[k].name, CHEMIKALIEN[k].art), (name, art), text)
            else:
                self.assertIn("ClO", CHEMIKALIEN[k].teile)
        self.assertEqual(CHEMIKALIEN[fo.suche("HCl(g)").treffer[0]].art, "gas")

    def test_kleinschreibung_und_namen(self):
        for a, b in (("h2o", "H2O"), ("nacl", "NaCl"), ("naoh", "NaOH"), ("cuso4", "CuSO4"), ("kmno4", "KMnO4"), ("ca(oh)2", "Ca(OH)2")):
            self.assertEqual(fo.suche(a).treffer[0], fo.suche(b).treffer[0], a)
        self.assertEqual(CHEMIKALIEN[fo.suche("aceton").treffer[0]].formel, "CH₃COCH₃")
        self.assertEqual(CHEMIKALIEN[fo.suche("Speiseöl").treffer[0]].name, "Speiseöl")
        self.assertTrue(fo.suche("hallo").fehler)

    def test_jede_formel_im_regal_findet_ihren_stoff(self):
        for k, c in REGAL.items():
            if fo._atome(c.formel) is not None and not c.formel.endswith(("⁺", "⁻")):
                self.assertIn(k, fo.suche(c.formel).treffer, c.name)

    def test_unbekanntes_wird_nicht_erraten(self):
        for text in ("NaCl2", "KClO4", "Al2(CO3)3", "XeF2"):
            e = fo.suche(text)
            self.assertEqual((e.treffer, e.fehler), ([], False), text)
            self.assertIn("nicht hinterlegt", e.meldung)
        self.assertIn("Iod", fo.suche("FeI3").meldung)

    def test_salze_aus_ionen_sind_neutral_und_haben_die_richtige_masse(self):
        wert = {"Na": (1,), "K": (1,), "Li": (1,), "NH4": (1,), "Ag": (1,), "Al": (3,), "Fe": (2, 3), "Sn": (2, 4), "Cr": (3,)}
        anionen = {"Cl": 1, "Br": 1, "I": 1, "NO3": 1, "SO4": 2, "CO3": 2, "PO4": 3, "OH": 1, "CH3COO": 1, "S": 2, "HCO3": 1, "H2PO4": 1, "MnO4": 1, "CrO4": 2}
        zahl = 0
        for kat in "Na K Li NH4 Mg Ca Sr Ba Al Zn Cu Co Ni Ag Pb Fe Sn Mn Cr".split():
            for q in wert.get(kat, (2,)):
                for an, p in anionen.items():
                    g = math.gcd(q, p)
                    x, y = p // g, q // g
                    text = (f"({kat}){x}" if x > 1 and kat == "NH4" else kat + (str(x) if x > 1 else "")) + (f"({an}){y}" if y > 1 else an)
                    for k in fo.suche(text).treffer:
                        f = FEST.get(next(iter(CHEMIKALIEN[k].teile)))
                        if CHEMIKALIEN[k].art != "fest" or not f.ionen:
                            continue
                        zahl += 1
                        self.assertEqual(sum(TEILCHEN[i].ladung * m for i, m in f.ionen.items()), f.oh, text)
                        m = sum(TEILCHEN[i].M * m for i, m in f.ionen.items()) + f.wasser * 18.016 + (17.008 * f.oh if f.oh > 0 else -1.008 * f.oh)
                        self.assertAlmostEqual(m, f.M, delta=0.4 + 0.003 * f.M, msg=text)
        self.assertGreater(zahl, 180)

    def test_salz_aus_formel_reagiert_wie_seine_ionen(self):
        i = misch((erster("BaBr2", "fest"), 2), ("wasser", 100))
        lauf(i, 60, 1 / 10)
        i.zugeben(chemikalie_portion(erster("(NH4)2SO4", "loesung"), 50))
        lauf(i, 20, 1 / 10)
        self.assertGreater(i["BaSO4"], 1e-3)

    def test_schwere_und_leichte_schicht(self):
        i = misch((erster("CHCl3"), 40), ("wasser", 50), (erster("C6H14"), 30))
        self.assertAlmostEqual(i.volumen(), 120, delta=1)
        self.assertAlmostEqual(i.v_schwer(), 40, delta=0.2)
        unten = i.entnehmen(40, "unten")
        self.assertAlmostEqual(unten.v_schwer(), 40, delta=0.2)
        self.assertLess(unten.v_wasser(), 0.2)
        self.assertAlmostEqual(i.entnehmen(30, "oben").v_oel(), 30, delta=0.2)

    def test_loesungsmittel_sieden_und_verschwinden(self):
        for text, tb in (("CH3COCH3", 56), ("C4H10O", 35), ("CHCl3", 61)):
            i, hoch = misch((erster(text), 30)), 0
            for _ in range(6000):
                i.schritt(0.1)
                i.heizen(60, 0.1)
                i.dampf.clear()
                if i.siedet > 0.1:
                    hoch = max(hoch, i.t)
                if i.volumen() < 0.5:
                    break
            self.assertAlmostEqual(hoch, tb, delta=2.5, msg=text)
            self.assertLess(i.volumen(), 0.5, text)

    def test_neue_stoffe_unterliegen_den_sperren(self):
        for z, key in ((((erster("CH3COCH3"), 20), ("h2o2", 20)), "peroxid"), (((erster("C7H8"), 20), ("hno3", 20, 14.0)), "saeure_organisch"), (((erster("NH4NO3", "fest"), 10), (erster("C6H14"), 5)), "brandgemisch"),
                       (((erster("CHCl3"), 20), ("natrium", 1)), "alkali"), (((erster("K4[Fe(CN)6]", "fest"), 5), ("h2so4k", 10)), "cyan")):
            zu = rk.sperre(misch(*z))
            self.assertIsNotNone(zu, z)
            self.assertEqual(zu[0].key, key, z)

    def test_eigener_stoff(self):
        with self.assertRaises(fo.FormelFehler):
            fo.eigener_stoff("Quatsch")
        fest = fo.eigener_stoff("CsCl", "Salz X", "fest", (0.9, 0.2, 0.2), True, 3.9)
        self.assertEqual(fest, fo.eigener_stoff("CsCl", "Salz X", "fest", (0.9, 0.2, 0.2), True, 3.9))
        self.assertEqual(fo.suche("CsCl").treffer[0], fest)
        i = misch((fest, 5), ("wasser", 100))
        lauf(i, 60, 1 / 10)
        self.assertGreater(i[fest + "q"], 0.02)
        self.assertGreater(i.farbe()[1], i.farbe()[0])      # rot: Grün wird stärker verschluckt
        self.assertEqual(rk.beurteile(i)[0], "Keine Reaktion hinterlegt")
        self.assertIn("nicht, dass die Mischung in echt harmlos ist", rk.beurteile(i)[1])
        organisch = fo.eigener_stoff("C9H20", "", "fluessig", (1, 1, 1), False, 0.72)
        self.assertAlmostEqual(misch((organisch, 20), ("wasser", 50)).v_oel(), 20, delta=0.1)
        self.assertEqual(rk.sperre(misch((organisch, 20), ("kmno4", 5)))[0].key, "brandgemisch")

    def test_gase_einleiten(self):
        def leite(*z):
            l = Labor()
            g = l.neu("erlen250")
            for k, m in z:
                zugabe(l, g, k, m)
                l.pruefe(g, next(iter(CHEMIKALIEN[k].teile)) if CHEMIKALIEN[k].art == "gas" else None)
                for _ in range(330):
                    l.schritt(1 / 30)
            return l, g
        l, g = leite((erster("Ca(OH)2", "loesung"), 100), (erster("CO2"), 200))
        self.assertGreater(g.inhalt["CaCO3"], 1e-4)
        l, g = leite((erster("CH4"), 200))
        self.assertGreater(g.bild.kopf["CH4"], 0.3)
        self.assertTrue(any(j["titel"] == "Methan eingeleitet" for j in l.journal))
        l, g = leite((erster("NH3", "gas"), 200), (erster("HCl", "gas"), 200))
        self.assertGreater(g.inhalt["NH4Cl"], 1e-4)
        self.assertTrue(any("Giftiges Gas" in j["titel"] for j in l.journal))
        l, g = leite((erster("He"), 200))
        l.ablaeufe.append(Gasprobe(g, True))
        for _ in range(60):
            l.schritt(1 / 30)
        self.assertEqual(l.journal[-1]["titel"], "Span erlischt")
        p = l.neu("kolbenprober", 20)
        zugabe(l, p, erster("H2"), 60)
        for _ in range(120):
            l.schritt(1 / 30)
        self.assertAlmostEqual(p.gas["H2"], 60, delta=0.1)

    def test_iod_wandert_in_chloroform(self):
        l = Labor()
        g = l.neu("becher250")
        for k, m in (("iods", 0.2), ("ki", 2), ("wasser", 60), (erster("CHCl3"), 40)):
            zugabe(l, g, k, m)
        for _ in range(900):
            l.schritt(1 / 30)
        l.ablaeufe.append(Schuetteln(g))
        for _ in range(240):
            l.schritt(1 / 30)
        i = g.inhalt
        self.assertGreater(i.schwerfarbe()[1], 5 * i.schwerfarbe()[0] / 3)
        self.assertGreater(i._ausgeschuettelt()[1], 0.8)

    def test_speichern_mit_formelstoffen(self):
        """Eine Datei muss sich auch in einem frisch gestarteten Programm öffnen lassen."""
        l = Labor()
        a, b, c = (l.neu("becher250", x) for x in (-20, 0, 20))
        eigen = fo.eigener_stoff("WC", "Hartmetall", "fest", (0.2, 0.2, 0.25), False, 15.6)
        zugabe(l, a, erster("SrI2", "fest"), 4)
        zugabe(l, b, eigen, 5)
        zugabe(l, c, erster("CH2Cl2"), 30)
        for _ in range(400):
            l.schritt(1 / 30)
        d = json.loads(json.dumps(l.als_dict()))
        code = ("import sys, json; sys.path.insert(0, sys.argv[1]); from chemiebaukasten.labor import Labor; from chemiebaukasten.formel import EIGENE; l = Labor(); l.aus_dict(json.load(sys.stdin)); "
                "print(json.dumps([l.als_dict()['geraete'], len(EIGENE)]))")
        import subprocess
        aus = subprocess.run([sys.executable, "-c", code, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))], input=json.dumps(d), capture_output=True, text=True, encoding="utf-8", check=True)
        geraete, eigene = json.loads(aus.stdout)
        self.assertEqual(geraete, d["geraete"])
        self.assertGreaterEqual(eigene, 1)
        # kaputte Angaben dürfen das Laden nicht verhindern
        Labor().aus_dict({**d, "stoffe": [{"salz": "Quatsch"}, {"formel": 5}, {}, {"formel": "NaCl", "farbe": "rot"}, {"formel": "NaCl", "dichte": "x"}]})
        Labor().aus_dict({**d, "stoffe": "kaputt"})


class Grafikstart(unittest.TestCase):
    """Treiber dürfen unbenutzte Eingaben entfernen, das darf die 3D-Ansicht nicht aufhalten."""

    def test_entfernte_eingaben_werden_uebersprungen(self):
        try:
            from chemiebaukasten.zeichner import vao
        except ImportError:
            self.skipTest("PySide6 oder ModernGL fehlt")

        class Kontext:
            def vertex_array(self, programm, teile, index):
                for _puffer, format_, *namen in teile:
                    for n in namen:
                        programm[n]                          # wie ModernGL: unbekannter Name -> KeyError
                    assert sum(not f.endswith("x") for f in format_.partition("/")[0].split()) == len(namen)
                return teile
        teile = [("a", "3f4 3f4 2f4", "in_pos", "in_norm", "in_uv"), ("b", "16f4 4f4 4f4/i", "i_M", "i_farbe", "i_art")]
        alle = dict.fromkeys(("in_pos", "in_norm", "in_uv", "i_M", "i_farbe", "i_art"), 1)
        self.assertEqual(vao(Kontext(), alle, teile), teile)
        ohne = {k: 1 for k in alle if k not in ("in_norm", "i_M", "i_art")}
        self.assertEqual(vao(Kontext(), ohne, teile), [("a", "3f4 12x 2f4", "in_pos", "in_uv"), ("b", "64x 4f4 16x/i", "i_farbe")])
        self.assertEqual(vao(Kontext(), {"in_pos": 1}, teile), [("a", "3f4 12x 8x", "in_pos")])

    def test_versionsangaben_der_treiber(self):
        from chemiebaukasten import grafik
        for text, soll in (("4.6.0 NVIDIA 561.09 · RTX", (4, 6)), ("4.6.0 - Build 31.0.101.2115", (4, 6)), ("1.1.0 · GDI Generic", (1, 1)), ("3.3 (Core Profile) Mesa", (3, 3)), ("", (0, 0)), ("OpenGL ES 3.0", (0, 0))):
            self.assertEqual(grafik.zahl(text), soll, text)

    def test_meldung_nennt_den_wahren_grund(self):
        from chemiebaukasten import grafik
        self.assertIn("OpenGL 3.3", grafik.erklaere("ValueError: Requested OpenGL version 330, got version 110")[0])
        kopf, mehr = grafik.erklaere("KeyError: 'in_norm'")
        self.assertNotIn("OpenGL 3.3", kopf)
        self.assertIn("in_norm", mehr)


class Umzug(unittest.TestCase):
    """Übernahme der Daten aus der Zeit, als das Programm Chemie-Labor-MK1 hieß."""

    def test_uebernahme(self):
        try:
            from PySide6.QtCore import QCoreApplication, QSettings, QStandardPaths
        except ImportError:
            self.skipTest("PySide6 fehlt")
        import shutil
        import tempfile
        from chemiebaukasten import umzug
        QStandardPaths.setTestModeEnabled(True)
        QSettings.setDefaultFormat(QSettings.IniFormat)
        o = tempfile.mkdtemp()
        QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, o)
        alt_name, alt_firma = umzug.ALT_NAME, umzug.ALT_FIRMA
        QCoreApplication.setOrganizationName("Umzugstest-Neu")
        QCoreApplication.setApplicationName("Programm-Neu")
        umzug.ALT_FIRMA, umzug.ALT_NAME = "Umzugstest-Alt", "Programm-Alt"
        ziel = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        wurzel = os.path.dirname(os.path.dirname(ziel))
        quelle = os.path.join(wurzel, "Umzugstest-Alt", "Programm-Alt")
        alt = QSettings(QSettings.IniFormat, QSettings.UserScope, "Umzugstest-Alt", "Programm-Alt")
        alt.setValue("qualitaet", "hoch")
        alt.sync()
        try:
            os.makedirs(quelle, exist_ok=True)
            with open(os.path.join(quelle, "letzter_stand.labor"), "w", encoding="utf-8") as f:
                f.write("{}")
            self.assertEqual(umzug.uebernehmen(), ["qualitaet", "letzter_stand.labor"])
            self.assertEqual(QSettings().value("qualitaet"), "hoch")
            self.assertTrue(os.path.isfile(os.path.join(ziel, "letzter_stand.labor")))
            self.assertEqual(umzug.uebernehmen(), [])        # nur einmal
        finally:
            umzug.ALT_NAME, umzug.ALT_FIRMA = alt_name, alt_firma
            for n in ("Umzugstest-Alt", "Umzugstest-Neu"):
                shutil.rmtree(os.path.join(wurzel, n), ignore_errors=True)
            shutil.rmtree(o, ignore_errors=True)
            QStandardPaths.setTestModeEnabled(False)


class Geometrie(unittest.TestCase):
    def test_normalen(self):
        for t in TYPEN.values():
            for p in t.teile:
                P = p.netz.V[p.netz.F].astype(float)
                g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
                gut = ((g * p.netz.N[p.netz.F].mean(1)).sum(1) > -1e-7).mean()
                self.assertGreater(gut, 0.97, f"{t.key} {p.stoff}")
                self.assertTrue(np.isfinite(p.netz.V).all())

    def test_nennvolumen_passt(self):
        for t in TYPEN.values():
            if t.form is not None and t.nenn:
                self.assertGreaterEqual(t.form.voll, t.nenn, t.key)
                self.assertLess(t.form.hoehe(t.nenn), t.form.y1, t.key)

    def test_pegel_bei_schraeglage(self):
        f = TYPEN["becher250"].form
        self.assertAlmostEqual(f.pegel(150, np.array([0, 1.0, 0])), f.hoehe(150), delta=1e-6)
        w = math.radians(20)
        self.assertAlmostEqual(f.pegel(150, np.array([math.sin(w), math.cos(w), 0])), f.hoehe(150) * math.cos(w), delta=0.12)

    def test_quader(self):
        m = nz.quader(4, 2, 3, 0.2)
        self.assertAlmostEqual(float(np.ptp(m.V[:, 0])), 4, delta=1e-4)
        self.assertAlmostEqual(float(np.ptp(m.V[:, 1])), 2, delta=1e-4)


class Laborwelt(unittest.TestCase):
    def test_umfuellen_verliert_nichts(self):
        l = Labor()
        a, b = l.neu("becher250", -12, 0), l.neu("erlen250", 8, 0)
        a.inhalt.zugeben(chemikalie_portion("cuso4l", 120, 0.5))
        umfuellen(l, a, b, 70)
        for _ in range(300):
            l.schritt(1 / 30)
        self.assertFalse(l.pfuetzen)
        self.assertAlmostEqual(b.inhalt.volumen(), 70, delta=4)
        self.assertAlmostEqual(a.inhalt["Cu"] + b.inhalt["Cu"], 0.06, delta=1e-6)

    def test_zugabe_aller_chemikalien(self):
        for k, c in REGAL.items():
            l = Labor()
            g = l.neu("becher600")
            m = min(c.menge, 60)
            soll = Inhalt()
            soll.n = chemikalie_portion(k, m)
            zugabe(l, g, k, m)
            for _ in range(260):
                l.schritt(1 / 30)
            self.assertFalse(l.ablaeufe, k)
            self.assertFalse(l.pfuetzen, k)
            self.assertAlmostEqual(g.inhalt.masse(), soll.masse(), delta=0.02 * soll.masse() + 0.02, msg=k)

    def test_steckverbindungen(self):
        l = Labor()
        s, f = l.neu("stativ"), l.neu("rund250")
        self.assertTrue(l.stecke(f, s))
        a = l.neu("aufsatz")
        self.assertTrue(l.stecke(a, f))
        k = l.neu("kuehler")
        self.assertTrue(l.stecke(k, a))
        v = l.neu("vorstoss")
        self.assertTrue(l.stecke(v, k))
        l.lagen()
        self.assertGreater(v.M[1, 1], 0.999)                           # Auslauf zeigt senkrecht nach unten
        l.entferne(f)
        self.assertIsNone(a.eltern)

    def test_kippen_laeuft_aus(self):
        l = Labor()
        g = l.neu("becher100")
        g.inhalt.zugeben(chemikalie_portion("wasser", 80))
        g.werte.update(heben=8.0, kipp=100.0)
        for _ in range(400):
            l.schritt(1 / 30)
        self.assertLess(g.inhalt.volumen(), 5)
        self.assertTrue(l.pfuetzen)

    def test_stopfen_fliegt_bei_druck(self):
        l = Labor()
        g, s = l.neu("erlen250"), l.neu("stopfen")
        g.inhalt.zugeben(chemikalie_portion("hcl", 60, 3.0))
        l.stuecke_einwerfen(g, "Zn_s", 0.15)
        l.stecke(s, g)
        for _ in range(3000):
            l.schritt(1 / 30, 3)
            if s.eltern is None:
                break
        self.assertIsNone(s.eltern)

    def _lauf(self, l, s, bis=None):
        for _ in range(int(s * 30)):
            l.schritt(1 / 30)
            if bis is not None and bis():
                break

    def test_zu_viel_natrium_zerreisst_das_glas(self):
        l = Labor()
        g = l.neu("becher250")
        g.inhalt.zugeben(chemikalie_portion("wasser", 150))
        stand = l.als_dict()
        l.stuecke_einwerfen(g, "Na_s", 5 / 22.99)
        self._lauf(l, 30, lambda: g not in l.geraete)
        self.assertNotIn(g, l.geraete)
        self.assertGreater(len(l.scherben), 10)
        self._lauf(l, 5)
        self.assertTrue(all(s[6] for s in l.scherben))
        self.assertTrue(l.pfuetzen)
        m = Labor()
        m.aus_dict(stand)                                 # „Rückgängig“ stellt das Glas wieder her
        self.assertAlmostEqual(m.geraete[0].inhalt.volumen(), 150, delta=1)

    def test_knallgas_im_kolben(self):
        l = Labor()
        g = l.neu("erlen250")
        g.inhalt.zugeben(chemikalie_portion("wasser", 10))
        g.bild.kopf["H2"] = 0.3
        l.ablaeufe.append(Gasprobe(g, True))
        self._lauf(l, 4)
        self.assertTrue(any("Knallgas" in j["titel"] for j in l.journal))
        self.assertNotIn(g, l.geraete)

    def test_wasser_in_brennendes_oel(self):
        l = Labor()
        g = l.neu("abdampf")
        g.inhalt.zugeben(chemikalie_portion("oel", 50))
        g.inhalt.t = 350
        self._lauf(l, 2)
        self.assertGreater(g.inhalt.feuer, 0)
        zugabe(l, g, "wasser", 3)
        self._lauf(l, 6)
        self.assertTrue(any(j["titel"] == "Fettexplosion" for j in l.journal))

    def test_hinweis_wenn_nichts_passiert(self):
        l = Labor()
        g = l.neu("becher250")
        zugabe(l, g, "nacll", 50, 1.0)
        self._lauf(l, 6)
        zugabe(l, g, "kupfer", 4)
        l.pruefe(g)
        self._lauf(l, 9)
        self.assertEqual([j["titel"] for j in l.journal if j["art"] == "hinweis"], ["Keine Reaktion"])

    def test_gesperrte_mischung_im_labor(self):
        l = Labor()
        g = l.neu("abdampf")
        zugabe(l, g, "ethanol", 20)
        self._lauf(l, 5)
        rk.zuenden(g.inhalt)
        self._lauf(l, 2)
        self.assertGreater(g.inhalt.feuer, 0)
        zugabe(l, g, "kno3", 5)
        l.pruefe(g)
        self._lauf(l, 8)
        q = [j for j in l.journal if j["art"] == "sperre"]
        self.assertEqual(len(q), 1)                       # einmal, nicht bei jedem Bild
        self.assertIn("Warum gesperrt:", q[0]["text"])
        self.assertIn("Kaliumnitrat", q[0]["text"])
        self.assertTrue(q[0]["warnung"])
        self.assertEqual(g.inhalt.feuer, 0)               # das Programm hält an
        self.assertEqual(l.gefahren()[2], [rk.SPERREN["brandgemisch"].titel])
        l.ablaeufe.append(Gasprobe(g, True))
        self._lauf(l, 4)
        self.assertTrue(l.journal[-1]["titel"].startswith("Anzünden gesperrt"))
        self.assertEqual(g.inhalt.feuer, 0)
        m = Labor()
        m.aus_dict(l.als_dict())
        self._lauf(m, 1)
        self.assertIsNotNone(m.geraete[0].sperre)
        self.assertEqual(sum(j["art"] == "sperre" for j in m.journal), 2)

    def test_brennendes_gefaess_speichern(self):
        l = Labor()
        g = l.neu("abdampf")
        g.inhalt.zugeben(chemikalie_portion("ethanol", 40))
        self._lauf(l, 1)
        rk.zuenden(g.inhalt)
        self._lauf(l, 1)
        m = Labor()
        m.aus_dict(l.als_dict())
        self._lauf(m, 1)
        self.assertGreater(m.geraete[0].inhalt.feuer, 0.3)

    def test_speichern_und_laden(self):
        for v in VERSUCHE:
            l = Labor()
            Spieler(v, l)
            m = Labor()
            m.aus_dict(l.als_dict())
            self.assertEqual([(g.typ.key, g.eltern.typ.key if g.eltern else None) for g in l.geraete], [(g.typ.key, g.eltern.typ.key if g.eltern else None) for g in m.geraete], v.key)
            m.schritt(1 / 30)


class GaseSehen(unittest.TestCase):
    """Entstehende Gase müssen im Bild, am Gefäß und im Journal auftauchen."""

    def _mischung(self, *z, sek=40, typ="becher250"):
        l = Labor()
        g = l.neu(typ)
        for s, m, *k in z:
            l.einbringen(g, chemikalie_portion(s, m, *k)) if CHEMIKALIEN[s].art != "fest" or FEST[next(iter(CHEMIKALIEN[s].teile))].form != "stueck" else zugabe(l, g, s, m, *k)
        for _ in range(int(sek * 30)):
            l.schritt(1 / 30)
        return l, g

    def test_chlor_aus_kleinen_mengen(self):
        for z, mindestens in (([("kmno4", 0.05), ("hcl", 20, 1.0)], 0.5), ([("kmno4", 0.5), ("hcl", 20, 12.0)], 40), ([("kcr2o7", 1), ("hcl", 20, 12.0)], 15), ([("naclo", 20), ("hcl", 20, 1.0)], 60)):
            l, g = self._mischung(*z)
            self.assertGreater(g.bild.gesamt.get("Cl2", 0), mindestens, z)
            self.assertGreater(g.bild.kopf.get("Cl2", 0), 0, z)

    def test_zu_schwache_saeure_wird_erklaert(self):
        i = misch(("mno2", 1), ("hcl", 20, 0.1))
        lauf(i, 5)
        self.assertEqual(rk.beurteile(i)[0], "Die Säure ist zu schwach")

    def test_bromdampf_und_ammoniak(self):
        _l, g = self._mischung(("kbr", 5), ("naclo", 20), ("hcl", 20, 1.0))
        self.assertGreater(g.bild.kopf.get("Br2g", 0), 0.02)
        _l, g = self._mischung(("nh4cl", 10), ("naoh", 50, 1.0))
        self.assertGreater(g.bild.gesamt.get("NH3g", 0), 1)

    def test_wasserstoff_wird_angezeigt(self):
        l, g = self._mischung(("hcl", 80, 3.0), ("zink", 5), sek=12)
        self.assertGreater(g.bild.abgabe["H2"], 0.5)
        self.assertTrue(any(q[4] == "H₂" for q in l.gaszeichen))
        self.assertTrue((l.partikel.aktive()[:, 9] == 8).any(), "keine Schlieren")
        self.assertEqual(sum(j["titel"] == "Wasserstoff entweicht" for j in l.journal), 1)
        l.gase_zeigen = False
        for _ in range(200):
            l.schritt(1 / 30)
        self.assertFalse(l.gaszeichen)

    def test_saeure_auf_sodaloesung_schaeumt_sofort(self):
        l = Labor()
        g = l.neu("becher250")
        g.inhalt.zugeben(chemikalie_portion("wasser", 100) | {"Na": 0.1, "CO3": 0.05})
        co3 = g.inhalt["CO3"]
        l.einbringen(g, chemikalie_portion("hcl", 20, 1.0))
        frei = g.inhalt.gas.get("CO2", 0)
        self.assertGreater(frei, 50)
        self.assertAlmostEqual(co3 - g.inhalt["CO3"], frei / 24465, delta=1e-4)

    def test_keine_ungeregelten_uebergaenge_in_der_schattierung(self):
        from chemiebaukasten import schattierung
        for name, text in vars(schattierung).items():
            if isinstance(text, str) and "void main" in text:
                self.assertNotIn("smoothstep(", text, name)


class Schlaeuche(unittest.TestCase):
    def _lauf(self, l, s, tempo=1):
        for _ in range(int(s * 30)):
            l.schritt(1 / 30, tempo)

    def _alles(self, l):
        return (sum(g.inhalt.masse() for g in l.geraete if g.inhalt is not None) + sum(s.inhalt.masse() + sum(w.masse() for w in s.warte if w) for s in l.schlaeuche)
                + sum(e[1].masse() for e in l.fallend))

    def _heber(self, hoch=12.0, ml=300):
        l = Labor()
        a, b = l.neu("becher600", -11), l.neu("becher600", 10)
        a.werte["heben"] = hoch
        a.inhalt.zugeben(chemikalie_portion("wasser", ml))
        l.lagen()
        return l, a, b, l.schlauch(a, b)

    def test_heber(self):
        l, a, b, s = self._heber()
        self._lauf(l, 3)
        self.assertLess(b.inhalt.volumen(), 0.01, "läuft ohne Ansaugen")
        m = self._alles(l)
        self.assertIn("läuft nach", s.ansaugen(l))
        self._lauf(l, 10)
        self.assertGreater(b.inhalt.volumen(), 60)
        self.assertIn("Flüssigkeit", s.status(l))
        self.assertAlmostEqual(self._alles(l), m, delta=0.02)
        a.werte["heben"] = 0.0
        self._lauf(l, 15, 5)
        self.assertAlmostEqual(a.pegel_welt(), b.pegel_welt(), delta=0.25)
        self.assertAlmostEqual(self._alles(l), m, delta=0.05)

    def test_heber_laeuft_nicht_aufwaerts_pumpe_schon(self):
        l, a, b, s = self._heber(0.0)
        b.werte["heben"] = 15.0
        l.lagen()
        self.assertIn("zu hoch", s.ansaugen(l))
        self._lauf(l, 6)
        self.assertLess(b.inhalt.volumen(), 1)
        s.pumpe = 5.0
        self._lauf(l, 24)
        self.assertAlmostEqual(b.inhalt.volumen(), 117, delta=6)
        s.umkehren()
        self._lauf(l, 20)
        self.assertLess(b.inhalt.volumen(), 50)           # bis zur Rohrspitze

    def test_klemme_zu(self):
        l, _a, b, s = self._heber()
        s.klemme = 0.0
        self.assertIn("Klemme", s.ansaugen(l))
        s.pumpe = 5.0
        self._lauf(l, 3)
        self.assertLess(b.inhalt.volumen(), 0.01)
        self.assertIn("Klemme", s.status(l))

    def _gaskolben(self, gramm=14.0, konz=2.0):
        l = Labor()
        k = l.neu("erlen250", -20)
        k.inhalt.zugeben(chemikalie_portion("hcl", 70, konz))
        l.stuecke_einwerfen(k, "Marmor", gramm / FEST["Marmor"].M)
        g = l.neu("gasab")
        l.stecke(g, k)
        return l, k, g

    def test_zugeklemmter_gaskolben_verliert_den_stopfen(self):
        l, k, g = self._gaskolben()
        b = l.neu("becher250", 5)
        l.lagen()
        l.schlauch(k, b).klemme = 0.0
        self._lauf(l, 60, 2)
        self.assertIsNone(g.eltern)
        self.assertTrue(any("Stopfen fliegt" in j["titel"] for j in l.journal))

    def test_gas_drueckt_fluessigkeit_hinueber(self):
        l, k, g = self._gaskolben()
        w, b, d = l.neu("erlen250", 0), l.neu("becher250", 18), l.neu("doppel")
        w.inhalt.zugeben(chemikalie_portion("wasser", 180))
        l.stecke(d, w)
        l.lagen()
        s1, s2 = l.schlauch(d, b, "lang"), l.schlauch(g, d, art_b="kurz")
        self.assertEqual((s1.a.art, s1.b.art, s2.a.art, s2.b.art), ("lang", "rohr", "kurz", "kurz"))
        m = b.inhalt.volumen() + w.inhalt.volumen()
        self._lauf(l, 40, 2)
        self.assertGreater(b.inhalt.volumen(), 130)
        self.assertAlmostEqual(b.inhalt.volumen() + w.inhalt.volumen(), m, delta=8)
        self.assertLess(k.werte["druck"], 0.3)

    def test_waschflasche_und_kolbenprober(self):
        l, k, g = self._gaskolben()
        w, p, d = l.neu("erlen250", 0), l.neu("kolbenprober", 22), l.neu("doppel")
        w.inhalt.zugeben(chemikalie_portion("naoh", 150, 1.0))
        l.stecke(d, w)
        l.lagen()
        s1, s2 = l.schlauch(k, w), l.schlauch(w, p)
        self.assertEqual((s1.b.art, s2.a.art), ("lang", "kurz"))
        self._lauf(l, 20)
        self.assertGreater(w.inhalt["CO3"], 1e-3, "Natronlauge nimmt kein CO₂ auf")
        self.assertLess(p.gas.get("CO2", 0), 25)
        self.assertIsInstance(l.schlauch(g, p), str)      # alle Anschlüsse belegt

    def test_kolbenprober_nimmt_keine_fluessigkeit(self):
        l = Labor()
        a, p = l.neu("becher250", -12), l.neu("kolbenprober", 12)
        a.inhalt.zugeben(chemikalie_portion("wasser", 200))
        l.lagen()
        s = l.schlauch(a, p)
        s.pumpe = 5.0
        self._lauf(l, 5)
        self.assertGreater(a.inhalt.volumen(), 190)
        self.assertIn("nur Gas", s.status(l))

    def test_ammoniak_zieht_wasser_an(self):
        l = Labor()
        k, b, z, d = l.neu("rund500", -8), l.neu("becher600", 9), l.neu("becher100", -22, 8), l.neu("doppel")
        k.werte["heben"] = 12.0
        k.inhalt.zugeben(chemikalie_portion("wasser", 2))
        k.bild.kopf = {"NH3g": 0.95}
        b.inhalt.zugeben(chemikalie_portion("wasser", 450))
        l.stecke(d, k)
        l.lagen()
        l.schlauch(d, b, "lang")
        l.schlauch(d, z, "kurz").klemme = 0.0
        self._lauf(l, 12)
        self.assertGreater(k.inhalt.volumen(), 200)
        self.assertGreater(k.inhalt.ph(), 10.5)
        self.assertTrue(any("Unterdruck" in j["titel"] for j in l.journal))

    def test_verbinden_geht_nur_wo_es_passt(self):
        l = Labor()
        a, b, s, t, r = l.neu("erlen250", -12), l.neu("becher250", 8), l.neu("stopfen"), l.neu("thermometer"), l.neu("gasab")
        l.stecke(s, a)
        self.assertIn("verschließt", l.schlauch(a, b))
        self.assertIn("passt kein Schlauch", l.schlauch(b, t))
        l.loesen(s)
        x = l.schlauch(a, b)
        self.assertIsInstance(x, leitung.Schlauch)
        self.assertFalse([e for e, _i, _p in l.passende(r) if e is a], "in der Öffnung steckt schon ein Rohr")
        self.assertFalse(l.stecke(r, a, "Schliff"))
        self.assertIsInstance(l.schlauch(a, a), str)
        l.entferne(b)
        self.assertFalse(l.schlaeuche)

    def test_speichern_laden_und_alte_dateien(self):
        l, _a, b, s = self._heber()
        s.ansaugen(l)
        self._lauf(l, 4)
        s.klemme, s.a.tief = 0.5, 2.5
        m = Labor()
        m.aus_dict(json.loads(json.dumps(l.als_dict())))
        q = m.schlaeuche[0]
        self.assertEqual((q.a.art, q.klemme, q.a.tief, round(q.u1, 3)), ("rohr", 0.5, 2.5, round(s.u1, 3)))
        v = m.geraete[1].inhalt.volumen()
        self._lauf(m, 4)
        self.assertGreater(m.geraete[1].inhalt.volumen(), v + 5)
        # bis v1.3 stand das Ziel am Stopfen
        l, k, g = self._gaskolben()
        b = l.neu("becher250", 5)
        d = l.als_dict()
        del d["schlaeuche"]
        next(e for e in d["geraete"] if e["typ"] == "gasab")["ziel"] = b.nr
        m = Labor()
        m.aus_dict(d)
        self.assertEqual([(x.a.art, x.b.art, x.b.g.typ.key) for x in m.schlaeuche], [("kurz", "rohr", "becher250")])
        # beschädigte Einträge werden übergangen
        d["schlaeuche"] = [{"a": [999, "kurz", 1], "b": [b.nr, "rohr", 1]}, {"a": 3}, {}]
        m.aus_dict(d)
        self.assertEqual(len(m.schlaeuche), 1)

    def test_alle_gefaesse_lassen_sich_verbinden(self):
        for key, t in TYPEN.items():
            l = Labor()
            a, b = l.neu(key, -14), l.neu("becher600", 14)
            b.inhalt.zugeben(chemikalie_portion("wasser", 300))
            l.lagen()
            if not leitung.anschluesse(l, a):
                self.assertTrue(t.form is None or key in leitung.KEIN_ROHR, key)
                continue
            s = l.schlauch(b, a)
            s.pumpe = 4.0
            for _ in range(60):
                l.schritt(1 / 30)
            P = s.pfad(l)[0]
            self.assertTrue(np.isfinite(P).all(), key)
            if key in ("gasab", "doppel", "schlauch", "kolbenprober"):
                continue
            self.assertGreater(a.inhalt.volumen(), 2, key)
            q = (np.linalg.inv(a.M) @ np.array([*P[-1], 1.0]))[:3]
            self.assertLess(math.hypot(q[0], q[2]), float(a.typ.form.radius(q[1])), key)


class Versuche(unittest.TestCase):
    ERWARTET = {
        "titration": lambda s: 11.5 < s.g["becher"].inhalt.ph() < 12.6, "destillation": lambda s: s.g["vorlage"].inhalt.volumen() > 25,
        "elefant": lambda s: len(s.labor.partikel.aktive()) > 50, "garten": lambda s: sum(t.art == "roehre" for t in s.g["becher"].bild.triebe) > 40,
        "goldregen": lambda s: s.g["glas"].inhalt["PbI2"] > 4e-5, "wasserstoff": lambda s: any("Knallgas" in j["titel"] for j in s.labor.journal),
        "heber": lambda s: abs(s.g["oben"].pegel_welt() - s.g["unten"].pegel_welt()) < 0.3, "ueberdruecken": lambda s: s.g["becher"].inhalt.volumen() > 120,
        "kalkwasser": lambda s: s.g["becher"].inhalt["CaCO3"] > 5e-4, "silberbaum": lambda s: sum(t.art == "nadel" for t in s.g["becher"].bild.triebe) > 80,
        "nagel": lambda s: s.g["becher"].inhalt.belag["Fe_s"][1] > 1e-3, "verkupfern": lambda s: s.g["netz"].kathode > 1e-3, "luminol": lambda s: s.g["becher"].inhalt.leuchten > 0.05,
        "filtration": lambda s: s.g["trichter"].inhalt["CuOH2"] > 5e-3 and s.g["kolben"].inhalt["CuOH2"] < 1e-6, "kristallwasser": lambda s: s.g["schale"].inhalt["CuSO4H"] > 0.03,
        "ioduhr": lambda s: s.g["becher"].inhalt["I2"] > 1e-5, "scheidetrichter": lambda s: s.g["unten"].inhalt.volumen() > 75 and s.g["unten"].inhalt.v_oel() < 2,
        "vulkan": lambda s: any("erlischt" in j["titel"] for j in s.labor.journal), "kristalle": lambda s: s.g["becher"].inhalt["KNO3"] > 0.1,
        "waermekissen": lambda s: s.g["becher"].inhalt.t > 36, "spiegel": lambda s: s.g["glas"].inhalt.spiegel > 0.95, "magnesium": lambda s: s.g["tiegel"].inhalt["MgO"] > 0.012,
    }

    def test_alle_laufen_durch(self):
        for v in VERSUCHE:
            with self.subTest(v.key):
                l = Labor()
                s = Spieler(v, l)
                s.auto, tempo, t = True, 1.0, 0.0
                while (s.auto or s.laeuft) and t < 200:
                    if s.tempo is not None:
                        tempo, s.tempo = s.tempo, None
                    l.schritt(1 / 25, tempo)
                    s.takt(1 / 25)
                    t += 1 / 25
                self.assertLess(t, 120, "dauert zu lange")
                self.assertFalse(l.pfuetzen, "daneben gegangen")
                self.assertFalse([j["titel"] for j in l.journal if j["art"] == "sperre"])
                if v.key in self.ERWARTET:
                    self.assertTrue(self.ERWARTET[v.key](s), v.key)


if __name__ == "__main__":
    unittest.main()
