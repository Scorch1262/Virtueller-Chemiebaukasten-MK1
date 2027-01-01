"""Schläuche und Glasrohre: leiten Gas und Flüssigkeit von einem Gefäß in ein anderes.

Ein Schlauch hat zwei Enden. Die Flüssigkeit darin ist ein Pfropfen, der zwischen u0 und u1 steht (0 = Spitze von Ende a, 1 = Spitze von Ende b).
Was ihn bewegt, sind Druck und Höhe: p (Überdruck in cm Wassersäule) plus Höhe des Flüssigkeitsspiegels. Daraus folgen Heber, Überdrücken
durch ein Gas, Waschflasche und das Zurücksteigen beim Abkühlen von selbst.
"""
import math

import numpy as np

from . import netz as nz
from .chemie import Inhalt
from .stoffe import GASE

ATM = 1033.0                              # cm Wassersäule je Atmosphäre
BOHRUNG = 0.06                            # ml je cm Schlauch
STOPFEN_TYPEN = ("gasab", "doppel")
NAMEN = {"kurz": "Gasraum", "lang": "Rohr bis unten", "rohr": "Glasrohr", "kolben": "Kolbenprober"}
KEIN_ROHR = ("trichter", "tropf")


def _bogen(a, ra, b, rb, durchhang, n):
    """Weicher Schlauchbogen von a (Richtung ra) nach b (kommt aus Richtung rb), hängt in der Mitte durch."""
    u = np.linspace(0, 1, n)[:, None]
    l = 1.2 + 0.42 * float(np.linalg.norm(a - b))
    P = a * (1 - u) ** 3 + 3 * (a + ra * l) * u * (1 - u) ** 2 + 3 * (b + rb * l) * u ** 2 * (1 - u) + b * u ** 3
    P[:, 1] -= durchhang * (16 * (u * (1 - u)) ** 2)[:, 0]
    return P


class Ende:
    """Ein Schlauchende. art: 'kurz' und 'lang' führen durch einen Stopfen, 'rohr' steht im offenen Gefäß, 'kolben' am Kolbenprober."""

    def __init__(self, g, art, tief=0.7):
        self.g, self.art, self.tief = g, art, tief

    @property
    def gefaess(self):
        """Gerät, in das dieses Ende führt, oder None, wenn der Stopfen auf dem Tisch liegt."""
        if self.art in ("rohr", "kolben"):
            return self.g
        e = self.g.eltern
        return e if e is not None and e.inhalt is not None else None

    @property
    def taucht_ein(self):
        """Reicht das Rohr nach unten, sodass die Eintauchtiefe einstellbar ist?"""
        return self.art in ("lang", "rohr") and self.gefaess is not None

    def name(self):
        z = self.gefaess
        if self.art == "kolben":
            return self.g.name
        if z is None:
            return f"{self.g.name} (liegt auf dem Tisch)"
        return f"{z.name} ({NAMEN[self.art]})"


class Stand:
    """Was an einem Ende gerade herrscht."""
    __slots__ = ("z", "p", "raum", "taucht", "spitze", "pegel", "frei", "kolben", "flaeche")

    def __init__(self, labor, ende, spitze):
        z = self.z = ende.gefaess
        self.p, self.raum, self.taucht, self.spitze, self.pegel, self.frei, self.kolben, self.flaeche = 0.0, math.inf, False, float(spitze[1]), float(spitze[1]), 0.0, False, 50.0
        if z is None:
            return
        if z.inhalt is None:
            self.kolben = True
            return
        form, v = z.typ.form, z.inhalt.volumen()
        if labor.dicht(z):
            self.p = z.werte.get("druck", 0.0) * ATM
            self.raum = max(form.voll - v, 2.0)
        if ende.taucht_ein and v > 0.05:
            self.pegel = z.pegel_welt()
            lokal = ende.g.M if ende.art == "rohr" else z.M
            y = float((np.linalg.inv(lokal) @ np.array([*spitze, 1.0]))[1])
            self.frei = max(0.0, v + z.inhalt.v_stuecke() - form.volumen_bis(y))
            self.taucht = self.pegel > self.spitze + 0.01 and self.frei > 0.02
            self.flaeche = math.pi * float(form.radius(form.hoehe(v))) ** 2
        if not self.taucht:
            self.pegel = self.spitze

    def tiefe(self):
        return max(0.0, self.pegel - self.spitze) if self.taucht else 0.0


class Schlauch:
    def __init__(self, nr, a, b):
        self.nr, self.a, self.b = nr, a, b
        self.klemme, self.pumpe = 1.0, 0.0
        self.saugt = 0                                    # +1 oder -1: wird gerade angesaugt
        self.saugzeit = 0.0
        self.u0 = self.u1 = 0.0
        self.inhalt = Inhalt(20.0, 0.0)
        self.gas = {}                                     # Gasgemisch im Schlauch (Anteile)
        self.fluss, self.was = 0.0, ""                    # geglättet, ml je Sekunde von a nach b; "gas" oder "fluessig"
        self.lauf = 0.0                                   # Weg der sichtbaren Marken in cm
        self.summe = {"gas": 0.0, "fluessig": 0.0}
        self.warte = [None, None]                         # Flüssigkeit, die in diesem Bild an a oder b austritt
        self.grund = ""
        self.gemeldet = set()
        self.geprueft = {}
        self._pfad = None
        # So behandelt Labor._auslauf den Schlauch wie ein Gefäß mit Auslauf
        self.eltern, self.tropfrest, self.tropfen = None, 0.0, None

    # ------------------------------------------------------------------ Lage im Raum
    def _rohr_lokal(self, labor, ende, anderes):
        """Punkte des Glasrohrs in Koordinaten des Trägers (Gefäß oder Stopfen): Spitze zuerst, zuletzt der Schlauchansatz."""
        if ende.art == "kolben":
            return ende.g.M, np.array([(-7.6, 6.6, 0), (-9.2, 6.6, 0)], float), np.array([-1.0, 0, 0])
        if ende.art == "kurz":
            x = 0.55 if ende.g.typ.key == "doppel" else 0.0
            return ende.g.M, nz.kurve([(x, -2.6, 0), (x, 1, 0), (x, 3.6, 0), (x + 0.35, 4.6, 0), (x + 1.4, 5.0, 0), (x + 2.9, 5.0, 0)], 20), np.array([1.0, 0, 0])
        if ende.art == "lang":
            unten = np.array([-0.55, -2.6, 0.0])
            z = ende.gefaess
            if z is not None:                             # bis zur eingestellten Höhe über dem Gefäßboden verlängern
                T = np.linalg.inv(z.M) @ ende.g.M
                p, d = (T @ np.array([*unten, 1.0]))[:3], T[:3, :3] @ np.array([0, -1.0, 0])
                weit = max(0.0, (p[1] - z.typ.form.y0 - ende.tief) / max(-d[1], 0.2))
                while weit > 0.5:
                    q = p + d * weit
                    if math.hypot(q[0], q[2]) < float(z.typ.form.radius(q[1])) - 0.35:
                        break
                    weit -= 0.25
                unten = unten - [0, weit, 0]
            return ende.g.M, np.vstack([unten[None], nz.kurve([(-0.55, -2.6, 0), (-0.55, 1, 0), (-0.55, 4.2, 0), (-0.9, 5.2, 0), (-1.95, 5.6, 0), (-3.45, 5.6, 0)], 20)]), np.array([-1.0, 0, 0])
        g, f = ende.g, ende.g.typ.form                    # frei eingestelltes Rohr, zum anderen Ende hin gedreht
        z = anderes.gefaess or anderes.g
        d = g.M[:3, :3].T @ (z.M[:3, 3] - g.M[:3, 3])
        w = math.atan2(d[2], d[0]) if math.hypot(d[0], d[2]) > 0.5 else 0.0
        for s in labor.schlaeuche:                        # mehrere Rohre im selben Gefäß stehen nebeneinander
            if s is self:
                break
            for e in (s.a, s.b):
                if e.art == "rohr" and e.g is g:
                    w += 0.75
        y = f.y0 + min(ende.tief, f.y1 - f.y0 - 0.3)
        r = min(f.rand - 0.75 if f.rand > 2.0 else max(f.rand - 0.55, 0.0), float(f.radius(y)) - 0.45)
        r = max(r, 0.0)
        c, s = math.cos(w), math.sin(w)
        oben = f.y1 + 1.5
        q = [(r, y), (r, (y + oben) / 2), (r, oben), (r + 0.3, oben + 0.95), (r + 1.3, oben + 1.3), (r + 2.9, oben + 1.3)]
        return g.M, nz.kurve([(x * c, h, x * s) for x, h in q], 25), np.array([c, 0, s])

    def pfad(self, labor):
        """(Punkte von Spitze a bis Spitze b, Bogenlänge, Punktzahl Rohr a, Punktzahl Rohr b, Netzdaten der Glasrohre)."""
        A, pa, ra = self._rohr_lokal(labor, self.a, self.b)
        B, pb, rb = self._rohr_lokal(labor, self.b, self.a)
        im_weg = [g for g in labor.geraete if g.inhalt is not None and g is not self.a.gefaess and g is not self.b.gefaess]
        k = (self.pumpe > 0, tuple(round(float(x), 1) for g in im_weg for x in g.M[:3, 3]), np.round(A, 2).tobytes(), np.round(B, 2).tobytes(), np.round(pa, 2).tobytes(), np.round(pb, 2).tobytes())
        if self._pfad is not None and self._pfad[0] == k:
            return self._pfad[1]
        wa, wb = pa @ A[:3, :3].T + A[:3, 3], pb @ B[:3, :3].T + B[:3, 3]
        ra, rb = A[:3, :3] @ ra, B[:3, :3] @ rb
        a, b = wa[-1], wb[-1]
        h = min((self._verlauf(a, ra, b, rb, seite) for seite in (0, 6, -6, 11, -11, 16, -16)), key=lambda h: self._im_weg(labor, h)) if im_weg else self._verlauf(a, ra, b, rb, 0)
        h[:, 1] = np.maximum(h[:, 1], 0.45)               # liegt auf dem Tisch auf
        P = np.vstack([wa, h, wb[::-1]])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        aus = (P, s, len(wa), len(wb), (A, pa), (B, pb), h)
        self._pfad = (k, aus)
        return aus

    def _verlauf(self, a, ra, b, rb, seite):
        """Mittellinie des Schlauchs. seite: so viele cm weicht er seitlich aus."""
        weit = float(np.linalg.norm(a - b))
        d = np.array([b[0] - a[0], 0.0, b[2] - a[2]])
        d = d / float(np.linalg.norm(d)) if np.linalg.norm(d) > 0.5 else np.array([1.0, 0, 0])
        quer = np.array([-d[2], 0.0, d[0]])
        if self.pumpe <= 0:
            h = _bogen(a, ra, b, rb, 1.0 + 0.11 * weit, 56)
            return h + quer * seite * (16 * (np.linspace(0, 1, len(h)) * np.linspace(1, 0, len(h))) ** 2)[:, None]
        m = (a + b) / 2 + quer * seite                    # führt durch die Schlauchpumpe auf dem Tisch
        m[1] = 2.2
        return np.vstack([_bogen(a, ra, m, -d, 0.8, 28)[:-1], _bogen(m, d, b, rb, 0.8, 28)])

    def _im_weg(self, labor, h):
        """Wie viele Punkte des Schlauchs in anderen Gefäßen stecken. Die Pumpe braucht zusätzlich Platz auf dem Tisch."""
        n = 0
        for g in labor.geraete:
            if g.inhalt is None:
                continue
            f = g.typ.form
            if g is not self.a.gefaess and g is not self.b.gefaess:
                q = (h - g.M[:3, 3]) @ g.M[:3, :3]
                n += int(((q[:, 1] > f.y0 - 0.5) & (q[:, 1] < f.y1 + 0.5) & (np.hypot(q[:, 0], q[:, 2]) < f.radius(q[:, 1]) + 0.7)).sum())
            if self.pumpe > 0:
                m = h[len(h) // 2]
                n += 12 * (math.hypot(g.M[0, 3] - m[0], g.M[2, 3] - m[2]) < g.typ.radius + 2.6 and g.M[1, 3] < 4)
        return n

    def volumen(self, labor):
        return max(float(self.pfad(labor)[1][-1]) * BOHRUNG, 0.5)

    def spitze(self, labor, seite):
        P = self.pfad(labor)[0]
        return P[0] if seite == 0 else P[-1]

    # ------------------------------------------------------------------ Bewegung
    def schritt(self, labor, dt, tempo):
        h = dt * tempo
        n = max(1, min(8, math.ceil(h / 0.10)))
        bewegt, self._was = 0.0, ""
        for _ in range(n):
            bewegt += self._teil(labor, h / n)
        r = bewegt / max(h, 1e-6)
        self.fluss += (r - self.fluss) * min(1.0, dt * 4)
        if abs(self.fluss) < 0.004 and r == 0:
            self.fluss = 0.0
        if self._was:
            self.was = self._was
        self.lauf += math.copysign(min(26.0, 5 + 3.0 * math.sqrt(abs(self.fluss)) * 2), self.fluss) * dt if abs(self.fluss) > 0.01 else 0.0
        for seite in (0, 1):
            self._abgeben(labor, seite, dt, tempo)

    def _teil(self, labor, h):
        """Ein Rechenschritt von h Sekunden. Rückgabe: bewegte ml, positiv von a nach b."""
        P, _s, *_r = self.pfad(labor)
        A, B = Stand(labor, self.a, P[0]), Stand(labor, self.b, P[-1])
        k, V = self.klemme, self.volumen(labor)
        self.grund = ""
        if k < 0.02:
            self.grund = "Die Klemme ist zu"
            self.saugt = 0
            return 0.0
        if self.u1 - self.u0 < 1e-4:                      # leer: Ein neuer Pfropfen beginnt immer an der Spitze, die zieht
            self.u0 = self.u1 = 0.0
            vor, rueck = (A, B, 0.0, 0.0, 1), (B, A, 0.0, 0.0, -1)
        else:
            vor, rueck = (A, B, self.u0, self.u1, 1), (B, A, 1 - self.u1, 1 - self.u0, -1)
        if self.pumpe > 0:
            self.saugt = 0
            Q, Z, u0, u1, r = vor
            x = self.pumpe * h * k
            if Q.p < -0.8 * ATM:
                self.grund = "Die Pumpe schafft den Unterdruck nicht"
                return 0.0
            return r * self._bewege(labor, Q, Z, u0, u1, x, V, r)
        if self.saugt:
            Q, Z, u0, u1, r = vor if self.saugt > 0 else rueck
            self.saugzeit += h
            if u1 > 0.999 and u1 - u0 > 0.9 or not Q.taucht or self.saugzeit > 8:
                self.saugt = 0
            else:
                return r * self._bewege(labor, Q, Z, u0, u1, V / 1.4 * h, V, r)
        for Q, Z, u0, u1, r in (vor, rueck):
            D, steif, fl = self._antrieb(labor, Q, Z, u0, u1, r, V)
            if D <= 0.03:
                continue
            x = (2.6 if fl else 28.0) * k * k * math.sqrt(D) * h
            x = min(x, 0.7 * D / steif) if steif > 1e-9 else x
            if x < 1e-7:
                continue
            return r * self._bewege(labor, Q, Z, u0, u1, x, V, r)
        return 0.0

    def _hoehe(self, labor, u, r):
        P, s, *_ = self.pfad(labor)
        u = u if r > 0 else 1 - u
        return float(np.interp(u * s[-1], s, P[:, 1]))

    def _antrieb(self, labor, Q, Z, u0, u1, r, V):
        """(treibender Druck in cm Wassersäule von Q nach Z, Gegenkraft je ml, bewegt sich Flüssigkeit?)"""
        leer = u1 - u0 < 1e-4
        steif = (ATM / Q.raum if Q.raum < math.inf else 0.0) + (ATM / Z.raum if Z.raum < math.inf else 0.0)
        if leer and not Q.taucht:                         # nur Gas
            if Q.kolben and sum(Q.z.gas.values()) <= 0:
                return 0.0, steif, False
            return Q.p - Z.p - Z.tiefe(), steif, False
        links = Q.p + (Q.pegel if Q.taucht else Q.spitze if u0 < 1e-3 else self._hoehe(labor, u0, r))
        if u1 > 0.999 and not leer:
            if Z.kolben:
                return 0.0, steif, True
            rechts = Z.p + (Z.pegel if Z.taucht else Z.spitze)
            steif += 1 / Q.flaeche + 1 / Z.flaeche
        else:
            y = self._hoehe(labor, u1, r)
            P, s, *_ = self.pfad(labor)
            gipfel = s[int(np.argmax(P[:, 1]))] / s[-1]
            if Q.taucht and u1 < (gipfel if r > 0 else 1 - gipfel):
                y = max(y, Q.pegel)
            rechts = Z.p + Z.tiefe() + y
            steif += max(0.0, self._hoehe(labor, min(1.0, u1 + 0.03), r) - y) / (0.03 * V)
        return links - rechts, steif, True

    def _bewege(self, labor, Q, Z, u0, u1, x, V, r):
        """Schiebt x ml von Q nach Z. Rückgabe: wirklich bewegte ml."""
        leer = u1 - u0 < 1e-4
        if leer and not Q.taucht:
            g = labor.gas_nehmen(Q.z, x)
            x = sum(g.values())
            if x <= 0:
                self.grund = "Der Kolbenprober ist leer"
                return 0.0
            self._mischen(g, x, V)
            self._gas_geben(labor, Z, x, r)
            self._was = "gas"
            self.summe["gas"] += x
            return x
        if Z.kolben:                                      # Flüssigkeit hält kurz vor dem Kolbenprober an
            x = min(x, (u0 if Q.taucht else 0.0) * V + max(0.0, 0.97 - u1) * V)
            if x < 1e-6:
                self.grund = "Im Kolbenprober lässt sich nur Gas auffangen"
                return 0.0
        self._was = "fluessig"
        if Z.raum < math.inf and Z.p < -2 and self.pumpe <= 0 and not self.saugt and "sog" not in self.gemeldet:
            self.gemeldet.add("sog")
            labor.notiz("Unterdruck zieht Flüssigkeit an", "Im geschlossenen Gefäß herrscht weniger Druck als außen, weil das Gas abkühlt oder sich löst. In echt kann Flüssigkeit so in einen "
                        "heißen Kolben zurücksteigen: zuerst den Schlauch herausnehmen, dann die Hitze abstellen.", Z.z, "warnung")
        if Q.taucht:
            x = min(x, Q.frei)
            i = Q.z.inhalt
            tief = i.volumen() - Q.frei
            p = i.entnehmen(x, "unten" if tief < i.v_schwer() else "wasser" if tief < i.v_schwer() + i.v_wasser() else "oben")
            x = p.volumen()
            if x <= 0:
                return 0.0
            self.inhalt.zugeben(p.n, p.t)
            self.inhalt.schwebe = 1.0
            a = min(x, u0 * V)                            # Gasblase zwischen Spitze und Pfropfen zuerst schließen
            u0 -= a / V
            rest = x - a
            vor = min(rest, (1 - u1) * V)
            u1 += vor / V
            if vor > 0:
                self._gas_geben(labor, Z, vor, r)
            if rest - vor > 0:
                self._fluessig_geben(rest - vor, r)
        else:                                             # Gas schiebt die Flüssigkeit vor sich her
            g = labor.gas_nehmen(Q.z, x)
            x = sum(g.values())
            if x <= 0:
                self.grund = "Der Kolbenprober ist leer"
                return 0.0
            self._mischen(g, x, V)
            vor = min(x, (1 - u1) * V)
            u1 += vor / V
            if vor > 0:
                self._gas_geben(labor, Z, vor, r)
            if x - vor > 0:
                self._fluessig_geben(min(x - vor, (u1 - u0) * V), r)
            u0 += x / V
            if u0 >= u1 - 0.01:
                self._fluessig_geben(1e9, r)
                u0 = u1 = 0.0
        if r > 0:
            self.u0, self.u1 = u0, u1
        else:
            self.u0, self.u1 = 1 - u1, 1 - u0
        self.summe["fluessig"] += x
        return x

    def _mischen(self, g, x, V):
        f = 1 - math.exp(-x / V)
        for k in {*self.gas, *g}:
            self.gas[k] = self.gas.get(k, 0.0) * (1 - f) + g.get(k, 0.0) / x * f

    def _gas_geben(self, labor, Z, x, r):
        g = {k: a * x for k, a in self.gas.items() if a > 1e-5 and k != "Luft"}
        g["Luft"] = max(0.0, x - sum(g.values()))
        ende = self.b if r > 0 else self.a
        if Z.z is not None:
            M = np.linalg.inv(Z.z.M)
            labor.gas_zufuehren(Z.z, g, labor.tempo, ort=(M @ np.array([*self.spitze(labor, 1 if r > 0 else 0), 1.0]))[:3], taucht=Z.taucht)
        else:
            labor.gas_frei_im_raum(ende.g, self.spitze(labor, 1 if r > 0 else 0), g, self)

    def _fluessig_geben(self, ml, r):
        p = self.inhalt.entnehmen(min(ml, self.inhalt.volumen()), "unten")
        k = 1 if r > 0 else 0
        if self.warte[k] is None:
            self.warte[k] = p
        else:
            self.warte[k].zugeben(p.n, p.t)

    def _abgeben(self, labor, seite, dt, tempo):
        """Flüssigkeit, die in diesem Bild angekommen ist, sichtbar ins Ziel geben."""
        p = self.warte[seite]
        if p is None:
            return
        ende = self.b if seite else self.a
        z = ende.gefaess
        ml = p.volumen()
        ort = self.spitze(labor, seite)
        taucht = Stand(labor, ende, ort).taucht if z is not None and z.inhalt is not None else False
        if taucht and ml < 0.25 and abs(self.fluss) > 0.2:
            return                                        # erst sammeln, das spart Rechenzeit
        self.warte[seite] = None
        p.schwebe = 1.0
        if ml <= 0:
            return
        if z is not None and seite not in self.geprueft:  # trifft Neues auf etwas anderes, sagt das Journal, ob etwas passiert
            da = {k for k, x in z.inhalt.n.items() if x > 1e-6} - {"H2O", "O2aq"}
            self.geprueft[seite] = True
            if da and {k for k, x in p.n.items() if x > 1e-6} - da - {"H2O", "O2aq"}:
                labor.pruefe(z)
        if taucht:
            q = (np.linalg.inv(z.M) @ np.array([*ort, 1.0]))[:3]
            labor.einbringen(z, p, ort=(float(q[0]), float(q[2])), tempo=-8.0)
        else:
            labor._auslauf(self, np.array(ort), np.zeros(3), p, ml, dt, ml / max(dt, 1e-6) / max(tempo, 1e-6), z)

    # ------------------------------------------------------------------ Bedienung
    def ansaugen(self, labor):
        """Füllt den Schlauch mit Flüssigkeit. Rückgabe: Text für die Statuszeile."""
        P = self.pfad(labor)[0]
        A, B = Stand(labor, self.a, P[0]), Stand(labor, self.b, P[-1])
        if not A.taucht and not B.taucht:
            return "Kein Rohrende taucht in eine Flüssigkeit"
        if self.klemme < 0.02:
            return "Zuerst die Klemme öffnen"
        self.saugt = 1 if A.taucht and (not B.taucht or A.p + A.pegel >= B.p + B.pegel) else -1
        Q, Z = (A, B) if self.saugt > 0 else (B, A)
        if Z.kolben:
            self.saugt = 0
            return "Im Kolbenprober lässt sich nur Gas auffangen"
        self.saugzeit = 0.0
        ziel = self.b if self.saugt > 0 else self.a
        if Q.p + Q.pegel < Z.p + (Z.pegel if Z.taucht else Z.spitze) + 0.3:
            return "Angesaugt, aber das andere Ende liegt zu hoch: Ein Heber läuft nur abwärts. Gefäß anheben oder Pumpe benutzen."
        return f"Angesaugt: Die Flüssigkeit läuft nach {ziel.name()}"

    def umkehren(self):
        self.a, self.b = self.b, self.a
        self.u0, self.u1 = 1 - self.u1, 1 - self.u0
        self.warte.reverse()
        self.fluss, self.lauf, self.saugt, self._pfad = -self.fluss, -self.lauf, 0, None
        self.geprueft = {}

    def status(self, labor):
        """Kurzer Satz, was im Schlauch gerade passiert und warum vielleicht nichts."""
        f = abs(self.fluss)
        if self.saugt:
            return "Wird angesaugt"
        if f > 0.008:
            ziel = self.b if self.fluss > 0 else self.a
            if self.was == "gas":
                k = max((q for q in self.gas if q != "Luft"), key=self.gas.get, default=None)
                wer = GASE[k][0] if k is not None and self.gas[k] > 0.08 else "Luft"
                menge = f"{f * 60:.0f} ml/min" if f * 60 >= 1 else "unter 1 ml/min"
                return f"{wer} strömt nach {ziel.name()}: {menge}"
            return f"Flüssigkeit läuft nach {ziel.name()}: " + (f"{f:.1f}".replace(".", ",") + " ml/s" if f >= 0.05 else "sehr langsam")
        if self.grund:
            return self.grund
        P = self.pfad(labor)[0]
        A, B = Stand(labor, self.a, P[0]), Stand(labor, self.b, P[-1])
        if self.u1 - self.u0 > 0.98:
            return "Gefüllt, beide Seiten sind im Gleichgewicht"
        if A.taucht or B.taucht:
            zu = A.raum < math.inf or B.raum < math.inf
            return "Ruht. „Ansaugen“ startet einen Heber, die Pumpe fördert auch aufwärts." + (" Gas im geschlossenen Kolben drückt von selbst." if zu else "")
        return "Ruht. Gas strömt, sobald in einem geschlossenen Kolben Druck entsteht, oder mit der Pumpe."

    # ------------------------------------------------------------------ Speichern
    def als_dict(self):
        d = {"a": [self.a.g.nr, self.a.art, round(self.a.tief, 2)], "b": [self.b.g.nr, self.b.art, round(self.b.tief, 2)], "klemme": round(self.klemme, 3), "pumpe": round(self.pumpe, 2)}
        if self.inhalt.n and self.u1 > self.u0:
            d["voll"] = [round(float(self.u0), 4), round(float(self.u1), 4)]
            d["inhalt"] = self.inhalt.als_dict()
        if self.gas:
            d["gas"] = {k: round(float(v), 4) for k, v in self.gas.items()}
        return d

    def aus_dict(self, d):
        self.klemme = min(1.0, max(0.0, float(d.get("klemme", 1.0))))
        self.pumpe = min(10.0, max(0.0, float(d.get("pumpe", 0.0))))
        self.gas = {k: float(v) for k, v in d.get("gas", {}).items() if k in GASE or k == "Luft"}
        if "voll" in d and "inhalt" in d:
            self.u0, self.u1 = (min(1.0, max(0.0, float(u))) for u in d["voll"])
            self.inhalt.aus_dict(d["inhalt"])


def frei(labor, g, art):
    """Ist dieser Anschluss noch ohne Schlauch?"""
    return not any(e.g is g and e.art == art for s in labor.schlaeuche for e in (s.a, s.b))


def anschluesse(labor, g):
    """Mögliche Schlauchenden an einem angeklickten Gerät: Liste (Gerät, Art). Leer, wenn nichts geht."""
    if g.typ.key == "kolbenprober":
        return [(g, "kolben")] if frei(labor, g, "kolben") else []
    if g.typ.key == "gasab":
        return [(g, "kurz")] if frei(labor, g, "kurz") else []
    if g.typ.key == "doppel":
        return [(g, a) for a in ("kurz", "lang") if frei(labor, g, a)]
    if g.inhalt is None or g.typ.key in KEIN_ROHR:
        return []
    aus = [q for k in g.kinder if k.typ.key in STOPFEN_TYPEN for q in anschluesse(labor, k)]
    if aus:
        return aus
    return [(g, "rohr")] if g.hals_kind() is None else []


def warum_nicht(labor, g):
    """Hinweis, warum an dieses Gerät kein Schlauch passt."""
    if g.typ.key in ("gasab", "doppel", "kolbenprober") or any(k.typ.key in STOPFEN_TYPEN for k in g.kinder):
        return "Hier ist schon ein Schlauch angeschlossen"
    if g.inhalt is not None and g.hals_kind() is not None:
        return f"{g.hals_kind().name} verschließt das Gefäß. „Stopfen mit Gasableitung“ oder „Stopfen mit zwei Glasrohren“ verwenden."
    return f"An {g.name} passt kein Schlauch"


def verbinde(labor, g, q, art_a=None, art_b=None):
    """Neuer Schlauch von g nach q. Rückgabe: Schlauch oder ein Text, warum es nicht geht."""
    A, B = anschluesse(labor, g), anschluesse(labor, q)
    A = [x for x in A if art_a in (None, x[1])]
    B = [x for x in B if art_b in (None, x[1])]
    if not A or not B:
        return warum_nicht(labor, g if not A else q)
    a = A[0]
    b = next((x for x in B if x[1] == "lang" and x != a), next((x for x in B if x != a), None))
    if b is None:
        return "Beide Enden sitzen am selben Anschluss"
    s = Schlauch(0, Ende(*a), Ende(*b))
    if s.a.gefaess is not None and s.a.gefaess is s.b.gefaess:
        return "Beide Enden führen in dasselbe Gefäß"
    labor.schlauchnr += 1
    s.nr = labor.schlauchnr
    labor.schlaeuche.append(s)
    for e in (s.a, s.b):
        if sum(x.g is e.g for q in labor.schlaeuche for x in (q.a, q.b)) == 1:
            ausrichten(labor, e.g)
    labor.lagen()
    return s


def ausrichten(labor, g):
    """Dreht einen Stopfen so, dass sein Rohr zum Gerät am anderen Schlauchende zeigt."""
    if g.eltern is None:
        return
    for s in labor.schlaeuche:
        for e, f in ((s.a, s.b), (s.b, s.a)):
            if e.g is g:
                g.dreh = 0.0
                z = f.gefaess or f.g
                M, N = g.matrix(), z.matrix()
                d = M[:3, :3].T @ (N[:3, 3] - M[:3, 3])
                if math.hypot(d[0], d[2]) > 1.0:
                    g.dreh = math.atan2(-d[2], d[0]) + (math.pi if e.art == "lang" else 0.0)
                return


def wechsle(labor, s, seite):
    """Anderes Rohr des Stopfens mit zwei Glasrohren benutzen. Rückgabe: True, wenn es ging."""
    e = s.b if seite else s.a
    if e.g.typ.key != "doppel":
        return False
    art = "lang" if e.art == "kurz" else "kurz"
    if not frei(labor, e.g, art):
        return False
    e.art = art
    s._pfad = None
    return True
