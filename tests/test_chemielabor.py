"""Prüft Chemie, Geometrie, Laborwelt und alle geführten Versuche. Aufruf: python -m unittest discover -s tests -v"""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from chemielabor import netz as nz  # noqa: E402
from chemielabor.chemie import Inhalt, siedepunkt  # noqa: E402
from chemielabor.geraete import TYPEN  # noqa: E402
from chemielabor.labor import Labor, umfuellen, zugabe  # noqa: E402
from chemielabor.stoffe import CHEMIKALIEN, FEST, GRUPPEN, TEILCHEN, chemikalie_portion  # noqa: E402
from chemielabor.versuche import VERSUCHE, Spieler  # noqa: E402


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
        for k, c in CHEMIKALIEN.items():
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
        for k, c in CHEMIKALIEN.items():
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

    def test_speichern_und_laden(self):
        for v in VERSUCHE:
            l = Labor()
            Spieler(v, l)
            m = Labor()
            m.aus_dict(l.als_dict())
            self.assertEqual([(g.typ.key, g.eltern.typ.key if g.eltern else None) for g in l.geraete], [(g.typ.key, g.eltern.typ.key if g.eltern else None) for g in m.geraete], v.key)
            m.schritt(1 / 30)


class Versuche(unittest.TestCase):
    ERWARTET = {
        "titration": lambda s: 11.5 < s.g["becher"].inhalt.ph() < 12.6, "destillation": lambda s: s.g["vorlage"].inhalt.volumen() > 25,
        "elefant": lambda s: len(s.labor.partikel.aktive()) > 50, "garten": lambda s: sum(t.art == "roehre" for t in s.g["becher"].bild.triebe) > 40,
        "goldregen": lambda s: s.g["glas"].inhalt["PbI2"] > 4e-5, "wasserstoff": lambda s: any("Knallgas" in j["titel"] for j in s.labor.journal),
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
                if v.key in self.ERWARTET:
                    self.assertTrue(self.ERWARTET[v.key](s), v.key)


if __name__ == "__main__":
    unittest.main()
