"""Prüft Chemie, Geometrie, Laborwelt und alle geführten Versuche. Aufruf: python -m unittest discover -s tests -v"""
import math
import os
import re
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from chemielabor import netz as nz  # noqa: E402
from chemielabor.chemie import Inhalt, siedepunkt  # noqa: E402
from chemielabor.geraete import TYPEN  # noqa: E402
from chemielabor import reaktionen as rk  # noqa: E402
from chemielabor.labor import Gasprobe, Labor, umfuellen, zugabe  # noqa: E402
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
        keys = list(CHEMIKALIEN)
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
        "brandgemisch": [("kno3", "schwefel"), ("kmno4", "zucker"), ("cuno3", "mgp"), ("nano2", "kohle")], "oxidloesung": [("naclo", "ethanol"), ("bromw", "glycerin")]}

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
                self.assertFalse([j["titel"] for j in l.journal if j["art"] == "sperre"])
                if v.key in self.ERWARTET:
                    self.assertTrue(self.ERWARTET[v.key](s), v.key)


if __name__ == "__main__":
    unittest.main()
