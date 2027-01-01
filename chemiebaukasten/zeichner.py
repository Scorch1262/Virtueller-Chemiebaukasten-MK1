"""Zeichnet die Laborwelt mit OpenGL 3.3: Glas, Flüssigkeiten als Volumen, Blasen, Flammen, Dampf, Schaum."""
from __future__ import annotations

import math

import moderngl
import numpy as np
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen

from . import netz as nz
from . import schattierung as S
from .geraete import KORK_HOEHE, KORKRING, RUEHRFISCH, STOFFE, TYPEN
from .netz import drehe, skaliere, verschiebe
from .reaktionen import ALKALI
from .stoffe import FEST, GASE

FEST_FORMAT = "16f4 4f4 4f4/i"
GLASARTEN = ("glas", "milchglas")


class Lader:
    """Holt die OpenGL-Funktionen über Qt, damit Fenster und Zeichner sicher denselben Treiber nutzen."""

    def __init__(self, kontext):
        self.k = kontext

    def load_opengl_function(self, name):
        a = self.k.getProcAddress(name.encode())
        return int(a) if a else 0

    load = load_opengl_function

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def release(self):
        pass


def vao(ctx, programm, teile, index=None):
    """Vertex-Array nur mit den Eingaben, die der Treiber behalten hat.

    Viele Treiber entfernen beim Übersetzen Eingaben, die das Bild nicht beeinflussen. ModernGL bricht dann mit einem KeyError ab,
    deshalb werden solche Eingaben hier übersprungen."""
    neu = []
    for puffer, format_, *namen in teile:
        felder, _, takt = format_.partition("/")
        aus, da = [], []
        for f in felder.split():
            if not f.endswith("x"):
                n = namen.pop(0)
                if n in programm:
                    da.append(n)
                else:
                    f = f"{4 * int(f[:-2])}x"
            aus.append(f)
        if da:
            neu.append((puffer, " ".join(aus) + ("/" + takt if takt else ""), *da))
    return ctx.vertex_array(programm, neu, index)


def f4(M):
    """Matrix spaltenweise für OpenGL."""
    return np.asarray(M, np.float32).T.tobytes()


def linear(c):
    return tuple(max(x, 0.0) ** 2.2 for x in c)


def perspektive(fov, asp, n, f):
    t = 1 / math.tan(fov / 2)
    return np.array([[t / asp, 0, 0, 0], [0, t, 0, 0], [0, 0, (f + n) / (n - f), 2 * f * n / (n - f)], [0, 0, -1, 0]])


def blick(auge, ziel):
    v = ziel - auge
    v = v / np.linalg.norm(v)
    r = np.cross(v, [0, 1, 0])
    r /= np.linalg.norm(r)
    o = np.cross(r, v)
    M = np.eye(4)
    M[0, :3], M[1, :3], M[2, :3] = r, o, -v
    M[:3, 3] = -M[:3, :3] @ auge
    return M, r, o


class Kamera:
    def __init__(self):
        self.ziel = np.array([0.0, 13.0, 0.0])
        self.abstand, self.gier, self.nick = 92.0, 0.0, 0.26
        self.fov = math.radians(32)

    def auge(self):
        c = math.cos(self.nick)
        return self.ziel + self.abstand * np.array([math.sin(self.gier) * c, math.sin(self.nick), math.cos(self.gier) * c])

    def matrizen(self, asp):
        a = self.auge()
        a[1] = max(a[1], 1.0)
        V, r, o = blick(a, self.ziel)
        n, f = 4.0, 420.0
        return perspektive(self.fov, asp, n, f) @ V, a, r, o, (n, f)


class GMesh:
    """Netz auf der Grafikkarte, mit eigenem Instanzpuffer für feste Teile."""

    def __init__(self, z, netz, instanzen=True):
        self.netz = netz
        c = z.ctx
        d = np.hstack([netz.V, netz.N]).astype(np.float32)
        self.vbo = c.buffer(d.tobytes())
        self.ibo = c.buffer(netz.F.astype(np.uint32).tobytes())
        self.z = z
        self.zahl = netz.F.size
        self.platz = 0
        self.inst = None
        self.v_fest = self.v_schatten = self.v_glas = self.v_glas_s = None

    def instanzen(self, daten):
        n = len(daten)
        if n > self.platz:
            for x in (self.inst, self.v_fest, self.v_schatten):
                if x is not None:
                    x.release()
            self.platz = max(4, int(n * 1.6))
            self.inst = self.z.ctx.buffer(reserve=self.platz * 96, dynamic=True)
            self.v_fest = vao(self.z.ctx, self.z.p_fest, [(self.vbo, "3f4 3f4", "in_pos", "in_norm"), (self.inst, FEST_FORMAT, "i_M", "i_farbe", "i_art")], self.ibo)
            self.v_schatten = vao(self.z.ctx, self.z.p_schatten, [(self.vbo, "3f4 12x", "in_pos"), (self.inst, "16f4 32x/i", "i_M")], self.ibo)
        self.inst.write(daten.astype(np.float32).tobytes())

    def glas(self):
        if self.v_glas is None:
            self.v_glas = vao(self.z.ctx, self.z.p_glas, [(self.vbo, "3f4 3f4", "in_pos", "in_norm")], self.ibo)
        return self.v_glas

    def frei(self):
        for x in (self.v_fest, self.v_schatten, self.v_glas, self.inst, self.vbo, self.ibo):
            if x is not None:
                x.release()


class GForm:
    """Innenraum eines Gefäßes auf der Grafikkarte: Hüllnetz und Radiusprofil."""

    def __init__(self, z, form):
        p = [(max(r * 0.997, 0), y) for r, y in form.profil]
        p.append((0, form.y1))
        m = nz.drehkoerper(p, 48)
        self.vbo = z.ctx.buffer(np.hstack([m.V, m.N]).astype(np.float32).tobytes())
        self.ibo = z.ctx.buffer(m.F.astype(np.uint32).tobytes())
        self.vao = vao(z.ctx, z.p_fl, [(self.vbo, "3f4 3f4", "in_pos", "in_norm")], self.ibo)
        self.tex = z.ctx.texture((256, 1), 1, form.r.astype(np.float32).tobytes(), dtype="f4")
        self.tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.tex.repeat_x = self.tex.repeat_y = False


class Zeichner:
    def __init__(self, kontext):
        self.ctx = c = moderngl.create_context(require=330, context=Lader(kontext))
        self.info = c.info
        self.p_fest = c.program(S.FEST_V, S.FEST_F)
        self.p_schatten = c.program(S.SCHATTEN_V, S.SCHATTEN_F)
        self.p_raum = c.program(S.RAUM_V, S.RAUM_F)
        self.p_glas = c.program(S.GLAS_V, S.GLAS_F)
        self.p_fl = c.program(S.FLUESSIG_V, S.FLUESSIG_F)
        self.p_punkt = c.program(S.PUNKT_V, S.PUNKT_F)
        self.p_flamme = c.program(S.FLAMME_V, S.FLAMME_F)
        self.p_bild = c.program(S.BILD_V, S.BILD_F)
        self.p_glut = c.program(S.VOLL_V, S.GLUT_F)
        self.p_ende = c.program(S.VOLL_V, S.ENDE_F)
        self.netze = {}
        self.formen = {}
        self.bilder = {}
        self.felder = {}
        self.schlaeuche = {}
        self.schlauch_wahl = None
        self.g_pumpe = [nz.quader(5.0, 4.6, 2.8, 0.3).bewegt(verschiebe(0, 2.3, 0)), nz.zylinder(1.15, 0, 0.35, 28, fase=0.08).bewegt(drehe("x", math.pi / 2)),
                        nz.quader(1.9, 0.34, 0.3, 0.08).bewegt(verschiebe(0, 0, 0.40))]
        self.g_klemme = nz.quader(0.7, 1.5, 1.25, 0.15)
        self.fbo = None
        self.groesse = (0, 0)
        self.samples = 4
        self.schritte = 44
        self.hell = 1.0
        self.sonne = np.array([-0.52, 0.78, 0.46])
        self.sonne = self.sonne / np.linalg.norm(self.sonne)
        q = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], np.float32).tobytes())
        self.quad = q
        self.v_glut = vao(c, self.p_glut, [(q, "2f4", "in_eck")])
        self.v_ende = vao(c, self.p_ende, [(q, "2f4", "in_eck")])
        self.pinst = c.buffer(reserve=48 * 8000, dynamic=True)
        self.v_punkt = vao(c, self.p_punkt, [(q, "2f4", "in_eck"), (self.pinst, "4f4 4f4 4f4/i", "i_ort", "i_farbe", "i_art")])
        t = 66.0, 36.0
        platte = nz.quader(2 * t[0], 3.0, 2 * t[1], 0.4).bewegt(verschiebe(0, -1.5, 0))
        self.tisch = self._raumnetz(platte.V, platte.F)
        w = np.array([(-420, -90, -95), (420, -90, -95), (420, 260, -95), (-420, 260, -95)], np.float32)
        self.wand = self._raumnetz(w, np.array([(0, 1, 2), (0, 2, 3)]))
        self.sm = c.framebuffer(depth_attachment=self._schattentex(2048))
        self.smg = c.framebuffer(depth_attachment=self._schattentex(1024))
        fl = nz.zylinder(5.5, 0, 13.0, 40)
        self.g_flamme = vao(c, self.p_flamme, [(c.buffer(np.hstack([fl.V, fl.N]).tobytes()), "3f4 3f4", "in_pos", "in_norm")], c.buffer(fl.F.tobytes()))
        self.g_steine = [nz.stein(i) for i in range(5)]
        self.g_granalien = [nz.stein(i + 20, 0.5, False) for i in range(5)]
        self.g_kristalle = [nz.kristall(i) for i in range(5)]
        self.g_band, self.g_nagel, self.g_draht = nz.band(), nz.nagel(), nz.draht()
        self.g_perle, self.g_kugel = nz.kugel(1.0, 18, 10).bewegt(skaliere(1, 0.7, 1)), nz.kugel(1.0, 14, 8)
        self.g_wuerfel = nz.quader(2.2, 2.0, 2.2, 0.35)
        self.g_glied = nz.zylinder(1.0, 0, 1.0, 10)
        self.scherbenformen = [_scherbe(i) for i in range(5)]
        self.scherben_vao = None
        self.g_stab = nz.zylinder(0.36, 0, 1.0, 20, fase=0.05)
        self.g_wasserbild = nz.drehkoerper([(0.72, 1.75), (1.26, 2.1), (1.45, 2.6), (1.45, 17.4), (1.26, 17.9), (0.72, 18.3), (0.70, 18.3), (0.70, 1.75), (0.72, 1.75)], 32)
        self.lampe = (np.array([0, 10.0, 0, 20.0]), np.zeros(3))
        self.t_klein = c.texture((1, 1), 4)
        self.hoechstens = c.max_samples if self._tiefe_kopierbar() else 0

    # ------------------------------------------------------------------ Hilfen
    def _tiefe_kopierbar(self):
        """Kann der Treiber Tiefe aus einem geglätteten Bild auslesen? Ohne das wären Flüssigkeiten unsichtbar."""
        c = self.ctx
        n = min(4, c.max_samples)
        if n < 2:
            return False
        a = c.framebuffer([c.renderbuffer((8, 8), 4, samples=n, dtype="f2")], c.depth_renderbuffer((8, 8), samples=n))
        b = c.framebuffer([c.texture((8, 8), 4, dtype="f2")], c.depth_texture((8, 8)))
        b.clear(0, 0, 0, 0, depth=1.0)
        a.clear(0.5, 0.25, 0, 1, depth=0.25)
        c.copy_framebuffer(b, a)
        try:
            t = np.frombuffer(b.read(attachment=-1, components=1, dtype="f4"), np.float32)
            return c.error == "GL_NO_ERROR" and bool(np.all(np.abs(t - 0.25) < 0.01))
        except Exception:
            return False

    def _schattentex(self, n):
        t = self.ctx.depth_texture((n, n))
        t.compare_func = "<="
        t.filter = (moderngl.LINEAR, moderngl.LINEAR)
        t.repeat_x = t.repeat_y = False
        return t

    def _raumnetz(self, V, F):
        return vao(self.ctx, self.p_raum, [(self.ctx.buffer(np.asarray(V, np.float32).tobytes()), "3f4", "in_pos")],
                                     self.ctx.buffer(np.asarray(F, np.uint32).tobytes()))

    def netz(self, m):
        g = self.netze.get(id(m))
        if g is None:
            g = self.netze[id(m)] = GMesh(self, m)
        return g

    def form(self, f):
        g = self.formen.get(id(f))
        if g is None:
            g = self.formen[id(f)] = GForm(self, f)
        return g

    @staticmethod
    def setze(p, **k):
        for n, v in k.items():
            if n in p:
                u = p[n]
                if isinstance(v, bytes):
                    u.write(v)
                else:
                    u.value = v

    def _puffer(self, w, h):
        if self.fbo is not None and self.groesse == (w, h):
            return
        c = self.ctx
        if self.fbo is not None:
            for x in self._alles:
                x.release()
        self.groesse = (w, h)
        s = min(self.samples, self.hoechstens)
        f = c.renderbuffer((w, h), 4, samples=s, dtype="f2")
        d = c.depth_renderbuffer((w, h), samples=s)
        self.fbo = c.framebuffer([f], d)
        self.t_szene = c.texture((w, h), 4, dtype="f2")
        self.t_tiefe = c.depth_texture((w, h))
        self.t_tiefe.compare_func = ""
        self.t_tiefe.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.t_szene.filter = (moderngl.LINEAR, moderngl.LINEAR)
        for t in (self.t_szene, self.t_tiefe):
            t.repeat_x = t.repeat_y = False
        self.szene = c.framebuffer([self.t_szene], self.t_tiefe)
        self.glut = []
        self._alles = [f, d, self.fbo, self.t_szene, self.t_tiefe, self.szene]
        for teiler in (4, 16):
            q = (max(w // teiler, 1), max(h // teiler, 1))
            ts = []
            for _ in range(2):
                t = c.texture(q, 4, dtype="f2")
                t.filter = (moderngl.LINEAR, moderngl.LINEAR)
                t.repeat_x = t.repeat_y = False
                b = c.framebuffer([t])
                ts.append((t, b))
                self._alles += [t, b]
            self.glut.append(ts)

    # ------------------------------------------------------------------ bewegliche Teile
    def knoten(self, g, name):
        w = g.werte
        if name == "klemme":
            return verschiebe(0, w["hoehe"], 0)
        if name in ("backe1", "backe2"):
            k = g.kinder[0] if g.kinder else None
            r = 1.5
            if k is not None:
                y = k.typ.stecker["klemme"][1, 3]
                r = float(k.typ.form.radius(y)) + 0.17 if k.typ.form is not None else 1.62
            return verschiebe(11.0, w["hoehe"], 0) @ skaliere(max(r, 0.6) if k is not None else 1.9)
        if name == "hahn":
            y = {"buerette": 5.2, "scheide": 5.0, "tropf": 8.4}[g.typ.key]
            return verschiebe(0, y, 0) @ drehe("z", math.pi / 2 * (1 - w.get("hahn", 0)))
        if name == "kolben":
            return verschiebe(0.45 + min(sum(g.gas.values()), 100.0) * 0.1243, 0, 0)
        if name == "saeule":
            return verschiebe(0, 1.1, 0) @ skaliere(1, 1.0 + (np.clip(g.t_ist, -10, 160) + 10) / 170 * 16.0, 1)
        return np.eye(4)

    def fest(self, netz, M, stoff=None, farbe=None, metall=0.0, rau=0.5, leuchten=0.0, muster=0.0, saat=0.0):
        """Merkt ein deckendes Teil für dieses Bild vor."""
        if stoff is not None:
            farbe, metall, rau, l2 = STOFFE[stoff]
            leuchten = leuchten or 0.0
            muster = 3.0 if stoff == "holz" else muster
            if stoff == "anzeige":
                farbe = (0.02, 0.02, 0.02)
        d = np.empty(24, np.float32)
        d[:16] = np.asarray(M, np.float32).T.ravel()
        d[16:19] = linear(farbe)
        d[19] = leuchten
        d[20:24] = metall, rau, muster, saat
        self.liste.setdefault(id(netz), (netz, []))[1].append(d)

    def feste(self, netz, D):
        """Viele gleiche Teile auf einmal (n×24)."""
        self.liste.setdefault(id(netz), (netz, []))[1].append(D)

    # ------------------------------------------------------------------ Sammeln
    def _sammle(self, labor):
        self.liste, self.glaeser, self.gefaesse, self.flammen, self.punkte0, self.punkte1 = {}, [], [], [], [], []
        self.bildteile, self.rohre = [], []
        self.lampe = (np.array([0, 10.0, 0, 20.0]), np.zeros(3))
        for g in labor.geraete:
            self._geraet(labor, g, g.M, 1.0)
        for r in labor.requisiten:
            if r[0] == "gefaess":
                self._geraet(labor, r[1], r[1].M, r[2])
            elif r[0] == "teil":
                _a, typ, M, farbe, sicht, fuell = r
                for t in typ.teile:
                    if t.stoff == "glas":
                        self.glaeser.append((t.netz, M, dict(sicht=sicht), None))
                    elif t.stoff == "fuellung":
                        if fuell > 0.03:
                            if typ.key == "pipette":
                                self.fest(t.netz, M @ skaliere(1, 0.35 + 0.65 * fuell, 1), farbe=np.clip(np.array(farbe) * 0.9 + 0.03, 0, 1), rau=0.3)
                            else:
                                q = fuell ** (1 / 3)
                                self.fest(t.netz, M @ skaliere(q), farbe=farbe, rau=0.9, muster=5.0)
                    elif sicht > 0.25:
                        self.fest(t.netz, M, t.stoff)
            elif r[0] == "span":
                _a, typ, M, flamme, sicht, glut = r
                if sicht > 0.25:
                    for t in typ.teile:
                        self.fest(t.netz, M, t.stoff, leuchten=0.0)
                    if glut > 0:
                        self.fest(self.g_kugel, M @ verschiebe(0, 0.2, 0) @ skaliere(0.2 * min(glut, 1.4)), farbe=(1, 0.45, 0.12), leuchten=6.0 * glut)
                if flamme > 0 and sicht > 0.4:
                    self.flammen.append((verschiebe(M[:3, 3] + [0, 0.1, 0]) @ skaliere(0.55 * flamme ** 0.5), (5.0 * flamme ** 0.5, 0.0, 0.0, 1.2 * sicht), (0, 0, 0, 0), 0.0))
                    self._licht(M[:3, 3] + [0, 1.5, 0], 14, np.array([1.0, 0.6, 0.25]) * 1.2 * flamme)
        for g in labor.geraete:
            if g.ziel is not None:
                self._leitung(labor, g)
        for s in labor.schlaeuche:
            self._schlauch(labor, s)
        if labor.bild_nr % 90 == 0:                       # Netze entfernter Schläuche freigeben
            da = {s.nr for s in labor.schlaeuche}
            for k in [k for k in self.schlaeuche if k[0] == "x" and k[1] not in da]:
                self.netze.pop(id(self.schlaeuche[k][1]), None)
                self.schlaeuche.pop(k)
        self._straehle(labor)
        for ort, alter, gross, farbe in labor.feuerbaelle:
            q = alter / 1.1
            sk = gross * (0.5 + 2.1 * math.sqrt(q))
            st = 1.7 * (1 - q) ** 1.4
            self.flammen.append((verschiebe(ort) @ skaliere(sk * 1.5, sk * 0.9, sk * 1.5), (7.5, 0.0, 0.0, st), farbe, 0.0))
            self._licht(np.asarray(ort) + [0, 4, 0], 70, (np.array(farbe[:3]) * farbe[3] + np.array([1.0, 0.62, 0.28]) * (1 - farbe[3])) * 5.0 * st)
        P = labor.partikel.aktive()
        if len(P):
            q = np.zeros((len(P), 12), np.float32)
            q[:, :3], q[:, 3], q[:, 4:7], q[:, 7] = P[:, :3], P[:, 6], P[:, 10:13], P[:, 13]
            q[:, 4:7] = np.maximum(q[:, 4:7], 0) ** 2.2
            q[:, 8], q[:, 9] = P[:, 9], P[:, 7] / np.maximum(P[:, 8], 1e-6)
            q[:, 10] = (np.arange(len(P)) * 0.6180339) % 1
            art = P[:, 9]
            q[art == 2, 11] = np.clip(np.abs(P[art == 2, 4]) / 900, 0, 0.5)
            zu = (art == 3) | (art == 4)
            schaum = art == 4
            jung = np.clip(P[schaum, 7] / 0.35, 0.35, 1) * np.clip((P[schaum, 8] - P[schaum, 7]) / 3.0, 0, 1)
            q[schaum, 3] *= jung
            q[art == 8, 11] = 1.1
            self.punkte0.append(q[zu])
            self.punkte1.append(q[~zu])

    def _licht(self, ort, weite, farbe):
        if np.sum(farbe) > np.sum(self.lampe[1]):
            self.lampe = (np.array([*ort, weite]), np.asarray(farbe, float))

    def _geraet(self, labor, g, M, sicht):
        typ = g.typ
        nebel = g.bild.kondens if g.bild is not None else 0.0
        nass = min(1.0, g.werte.get("nass", 0.0)) if typ.key == "kuehler" else (min(1.0, max(0.0, (g.t_ist - 45) / 30)) if typ.key == "aufsatz" else 0.0)
        glut = 0.0
        if g.inhalt is not None and typ.porzellan and g.inhalt.t > 420:
            glut = min(((g.inhalt.t - 420) / 500) ** 2 * 1.6, 4.0)
        for t in typ.teile:
            K = self.knoten(g, t.knoten) if t.knoten else None
            Mt = M if K is None else (M @ K)
            if t.stoff in GLASARTEN:
                spiegel = g.inhalt.spiegel if g.inhalt is not None else 0.0
                self.glaeser.append((t.netz, Mt, dict(sicht=sicht, nebel=nebel * 0.8, nass=nass, milch=0.55 if t.stoff == "milchglas" else 0.0, spiegel=spiegel), g))
            elif t.stoff == "porzellan":
                self.fest(t.netz, Mt, "porzellan", leuchten=0.0) if glut <= 0 else self.fest(t.netz, Mt, farbe=(1.0, 0.45 + 0.1 * min(glut, 1), 0.28), rau=0.5, leuchten=glut)
            elif t.knoten == "perle":
                l = g.eltern is not None and g.eltern.werte.get("gas", 0) > 0.05
                self.fest(t.netz, Mt, farbe=(1, 0.8, 0.6), leuchten=2.0 if l else 0.0)
            elif t.knoten == "platte":
                h = max(0.0, (g.t_ist - 120) / 260)
                self.fest(t.netz, Mt, farbe=(0.92, 0.92 - 0.30 * h, 0.92 - 0.45 * h), rau=0.25, leuchten=0.35 * h)
            else:
                self.fest(t.netz, Mt, t.stoff)
        if typ.rundboden and M[1, 1] > 0.99 and g.hand is None and (g.eltern is None or (typ.key and g.eltern.typ.anschluesse[g.platz].art == "flaeche" and g.eltern.typ.key != "dreifuss")) \
                and g.werte.get("heben", 0) < 0.01:
            self.fest(KORKRING, M @ verschiebe(0, 0.85 - KORK_HOEHE, 0), "kork")
        if typ.skala or getattr(g, "etikett", None):
            self.bildteile.append((g, M, sicht))
        for t in typ.teile:
            if t.stoff == "anzeige":
                self.bildteile.append((g, M, "anzeige", t))
        if typ.key == "brenner" and g.werte["gas"] > 0.02:
            gas, luft = g.werte["gas"], g.werte["luft"]
            f, s = labor.flammenfarbe(g)
            H = (4.5 + 5.5 * gas) * (1.25 - 0.25 * luft)
            deckel = g.werte.get("treffer", 0.0)
            deckel = deckel if 1.0 < deckel < H * 1.5 else 0.0
            if g.eltern is not None and g.eltern.typ.key == "dreifuss":
                deckel = 5.2
            zuck = 1 + 0.05 * math.sin(labor.zeit * 23) + 0.04 * math.sin(labor.zeit * 37)
            self.flammen.append((M @ verschiebe(0, 10.1, 0), (H * zuck, luft, deckel, 1.0), (*f, s), 1.0))
            lf = np.array([0.35, 0.55, 1.3]) * luft + np.array([1.5, 0.8, 0.3]) * (1 - luft)
            if s > 0:
                lf = lf * 0.4 + np.array(f) * 2.0 * s
            self._licht(M[:3, 3] + [0, 14, 0], 22, lf * gas * zuck)
        if typ.key == "kuehler" and g.werte["wasser"] > 0.05:
            self.glaeser.append((self.g_wasserbild, M, dict(ton=(0.12, 0.42, 0.66, 0.20), nass=0.35), g))
        if typ.key == "stativ":                           # Arm bis zu den Klemmbacken
            r = self.knoten(g, "backe1")[0, 0]
            self.fest(self.g_glied, M @ verschiebe(8.0, g.werte["hoehe"], 0) @ drehe("z", -math.pi / 2) @ skaliere(0.34, max(11.0 - r * 1.05 - 8.0, 0.2), 0.5), "dunkel")
        if typ.key == "kuehler" and g.eltern is not None:  # Kühlwasserschläuche hängen zum Tisch und laufen nach hinten weg
            for j, (y, farbe) in enumerate(((3.2, "blau"), (16.8, "rot"))):
                a, d = (M @ np.array([0, y, -2.7, 1.0]))[:3], -M[:3, 2]
                b = a + d * 2.2 + np.array([0, -0.8, 0])
                tief = np.array([b[0] + (4 if j == 0 else 2), 0.45, b[2] - 2.0])
                netz = self._rohr(("w", g.nr, j), [a, a + d * 1.2, b, (b + tief) / 2 - [0, 0, 1.2], tief, tief + [6, 0, -9], tief + [10, 0, -34]], 0.42, 60)
                self.fest(netz, np.eye(4), farbe)
        if g.inhalt is not None:
            self._inhalt(labor, g, M, sicht)

    def _inhalt(self, labor, g, M, sicht):
        i, b, form = g.inhalt, g.bild, g.typ.form
        v = i.volumen()
        if i.brennt > 0:
            self.fest(self.g_kugel, M @ verschiebe(0, form.y0 + 0.7, 0) @ skaliere(0.4), farbe=(1, 1, 0.95), leuchten=40.0 * i.brennt)
            self._licht((M @ [0, form.y0 + 3, 0, 1])[:3], 60, np.array([3.2, 3.2, 3.0]) * i.brennt)
        if i.leuchten > 0.01:
            self._licht((M @ [0, form.y0 + 3, 0, 1])[:3], 16, np.array([0.10, 0.45, 1.5]) * 1.5 * i.leuchten)
        self._flammen_im_gefaess(labor, g, M)
        if b.saeule > 0.1:                                # Kohlesäule aus Zucker und Schwefelsäure
            n = max(2, int(b.saeule / 0.55))
            for k in range(n):
                q = k / n
                r = form.rand * (0.92 - 0.20 * q * q) * (0.92 + 0.16 * math.sin(k * 2.4 + g.nr))
                self.fest(self.g_steine[k % 5], M @ verschiebe(0.10 * q * k * math.sin(g.nr * 1.7), form.y1 - 0.4 + b.saeule * q, 0.07 * q * k * math.cos(g.nr * 2.1)) @ drehe("y", k * 2.1) @ drehe("x", 0.25 * math.sin(k * 5.1)) @ skaliere(r, 1.25, r),
                          farbe=(0.10, 0.098, 0.10), rau=0.95, muster=5.0, saat=k * 0.7)
        if i.leer() and not b.stuecke and b.schaum <= 0 and not b.kopf:
            return
        for s in b.stuecke:
            self._stueck(g, M, s)
        if b.wirbel > 0.01 and v > 3:
            self.fest(RUEHRFISCH, M @ verschiebe(0, form.y0 + 0.36, 0) @ drehe("y", b.winkel), "weiss")
        elif g.eltern is not None and g.eltern.typ.key == "heizplatte" and v > 3 and form.rmax > 1.8:
            self.fest(RUEHRFISCH, M @ verschiebe(0, form.y0 + 0.36, 0) @ drehe("y", b.winkel), "weiss")
        self._triebe(b, M)
        self._kristalle(g, b, M, form)
        self.gefaesse.append((g, M, sicht))

    def _flammen_im_gefaess(self, labor, g, M):
        """Brennender Inhalt, Gasflamme an der Öffnung, brennende Metallkugeln auf dem Wasser."""
        i, b, form = g.inhalt, g.bild, g.typ.form
        zuck = 1 + 0.06 * math.sin(labor.zeit * 19 + g.nr) + 0.05 * math.sin(labor.zeit * 31 + 2 * g.nr)
        T = np.eye(4)                                     # Flammen stehen immer senkrecht
        if i.glut > 0.05:
            self._licht((M @ [0, form.y0 + 2, 0, 1])[:3], 24, np.array([1.6, 0.55, 0.14]) * 1.5 * i.glut)

        def lohe(ort, weite, l):
            """Flamme aus mehreren Zungen, je breiter die Fläche, desto mehr."""
            hoch, luft, farbe, st = l
            st = max(0.0, min(1.0, st))
            n = 1 if weite < 1.0 else min(7, 2 + int(weite * 1.3))
            for k in range(n):
                w, ph = k * 2.399 + g.nr, k * 1.7 + g.nr
                q = 0.0 if n == 1 else weite * 0.62 * math.sqrt(k / max(n - 1, 1))
                h = hoch * (1 - 0.38 * (q / max(weite, 0.1))) * (1 + 0.13 * math.sin(labor.zeit * (7 + k) + ph) + 0.07 * math.sin(labor.zeit * (17 + 2 * k) + 2 * ph))
                T[:3, 3] = np.asarray(ort) + [q * math.cos(w), -0.05, q * math.sin(w)]
                br = weite / 0.95 if n == 1 else max(0.62, weite * 0.62)
                y = max(0.5, h / 11.0)
                self.flammen.append((T @ skaliere(br, y, br), (min(h / y, 12.0) * zuck, luft, 0.0, st * (1.0 if n == 1 else 0.62) * (1 - 0.45 * luft)), farbe, 0.0))
            f = np.array([1.5, 0.8, 0.32]) * (1 - luft) + np.array([0.25, 0.4, 1.0]) * luft
            f = f * (1 - farbe[3]) + np.array(farbe[:3]) * 1.5 * farbe[3]
            self._licht(np.asarray(ort) + [0, 1 + hoch * 0.5, 0], 16 + 1.2 * hoch, f * st * min(0.95, 0.25 + hoch * 0.055))
        if i.lohe is not None:
            v = i.volumen() + i.v_stuecke()
            y = form.hoehe(min(v if v > 0.5 else i.v_fest_fein(), form.voll * 0.98))
            r = min(float(form.radius(y)), max(form.rand, 0.5)) * 0.86
            lohe((M @ np.array([0, y, 0, 1.0]))[:3], max(r if i.feuer > 0 else min(r, 1.7), 0.45), i.lohe)
        if b.mundflamme is not None:
            lohe(g.mund() - [0, 0.2, 0], max(min(form.rand * 0.8, 1.2), 0.4), b.mundflamme)
        for s in b.stuecke:
            if s.stoff in i.auf_wasser:
                a = getattr(s, "anteil", 1.0)
                lohe((M @ np.array([*s.pos, 1.0]))[:3], max(s.groesse * a * 1.3, 0.50), [2.6 + 3.0 * i.auf_wasser[s.stoff] * a, 0.25, (*ALKALI[s.stoff][6], 1.0), 0.62])

    def _stueck(self, g, M, s):
        f = FEST[s.stoff]
        a = getattr(s, "anteil", 1.0)
        if a <= 0.02:
            return
        farbe, metall, rau, muster, leuchten = f.farbe, 0.0, 0.45, 0.0, 0.0
        art = f.stueck
        L = np.eye(4)
        L[:3, :3], L[:3, 3] = s.dreh, s.pos
        bel = g.inhalt.belag.get(s.stoff)
        k = s.groesse * a
        if art in ("granalie", "band", "nagel", "draht", "klumpen", "folie"):
            metall, rau = 1.0, 0.36
            if bel is not None:
                x = min(1.0, bel[1] / 2.5e-3)
                ziel = {"Cu": (0.62, 0.27, 0.13), "Ag": (0.70, 0.71, 0.73), "Pb": (0.36, 0.37, 0.40), "Sn": (0.62, 0.63, 0.65)}.get(bel[0], (0.32, 0.32, 0.33))
                farbe = tuple(p * (1 - x) + q * x for p, q in zip(farbe, ziel))
                metall, muster = 1 - 0.75 * x, 1.0 if x > 0.12 else 0.0
        if art == "granalie":
            netz, K = self.g_granalien[s.form], skaliere(k)
        elif art == "klumpen":                            # Alkalimetalle schmelzen auf dem Wasser zur Kugel
            if s.stoff in g.inhalt.auf_wasser or f.dichte < 1 and g.inhalt.v_wasser() > 1:
                netz, K, rau = self.g_kugel, skaliere(k, k * 0.85, k), 0.22
            else:
                netz, K, rau, metall = self.g_steine[s.form], skaliere(k), 0.5, 0.6
        elif art == "folie":
            netz, K, rau = self.g_steine[s.form], skaliere(k * 1.15, k * 0.7, k), 0.24
        elif art == "brocken":
            netz, K, muster, rau = self.g_steine[s.form], skaliere(k), 2.0, 0.6
        elif art == "band":
            netz, K = self.g_band, skaliere(max(a, 0.3), max(a, 0.25), max(a, 0.3))
        elif art == "nagel":
            netz, K = self.g_nagel, skaliere(a ** 1.5, 1, a ** 1.5)
        elif art == "draht":
            netz, K = self.g_draht, np.eye(4)
        elif art == "kristall":
            netz, K, rau = self.g_kristalle[s.form], skaliere(k), 0.12
            if s.stoff in ("CuSO4k",):
                leuchten = 0.05
        elif art == "perle":
            netz, K, rau = self.g_perle, skaliere(k), 0.35
        elif art == "wuerfel":
            netz, K, rau = self.g_wuerfel, skaliere(k), 0.08
            self.glaeser.append((netz, M @ L @ K, dict(ton=(0.85, 0.95, 1.0, 0.42)), g))
            return
        else:
            return
        self.fest(netz, M @ L @ K, farbe=farbe, metall=metall, rau=rau, muster=muster, saat=s.phase, leuchten=leuchten)

    def _glieder(self, M, A, B, ra, rb, farbe, metall, rau, muster):
        """Zylinderglieder zwischen den Punkten A und B als Instanzen."""
        n = len(A)
        d = B - A
        l = np.maximum(np.linalg.norm(d, axis=1), 1e-5)
        y = d / l[:, None]
        h = np.where(np.abs(y[:, 2:3]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]])
        x = np.cross(y, h)
        x /= np.linalg.norm(x, axis=1, keepdims=True)
        z = np.cross(x, y)
        R = M[:3, :3]
        D = np.zeros((n, 24), np.float32)
        D[:, 0:3] = (x * ra[:, None]) @ R.T
        D[:, 4:7] = (y * (l * 1.06)[:, None]) @ R.T
        D[:, 8:11] = (z * ra[:, None]) @ R.T
        D[:, 12:15] = A @ R.T + M[:3, 3]
        D[:, 15] = 1
        D[:, 16:19] = np.maximum(farbe, 0) ** 2.2
        D[:, 20:24] = metall, rau, muster, 0
        D[:, 23] = np.arange(n) * 0.37 % 1
        self.feste(self.g_glied, D)

    def _triebe(self, b, M):
        if not b.triebe:
            return
        A, B, R, F = {}, {}, {}, {}
        kugeln = []
        for t in b.triebe:
            if t.laenge <= 0.01:
                continue
            if t.art == "knolle":
                kugeln.append((*(t.pfad[0] * (1 - t.laenge) + t.pfad[1] * t.laenge), t.radius * (0.3 + 0.7 * t.laenge), *t.farbe))
                continue
            n = len(t.pfad)
            x = t.laenge * (n - 1)
            k = int(x)
            P = t.pfad[:k + 1]
            if k < n - 1:
                P = np.vstack([P, t.pfad[k] + (t.pfad[k + 1] - t.pfad[k]) * (x - k)])
            if len(P) < 2:
                continue
            m = len(P) - 1
            r = t.radius * np.linspace(1.0, 0.45 if t.art == "roehre" else 0.25, n)[:m]
            if t.art == "roehre":
                r = r * (1 + 0.18 * np.sin(np.arange(m) * 1.9 + t.radius * 90))
            A.setdefault(t.art, []).append(P[:-1])
            B.setdefault(t.art, []).append(P[1:])
            R.setdefault(t.art, []).append(r)
            F.setdefault(t.art, []).append(np.repeat([t.farbe], m, 0))
        for art in A:
            me, ra, mu = {"roehre": (0.0, 0.55, 4.0), "nadel": (0.75, 0.30, 0.0), "kristallnadel": (0.0, 0.15, 0.0)}[art]
            r = np.concatenate(R[art])
            self._glieder(M, np.concatenate(A[art]), np.concatenate(B[art]), r, r, np.concatenate(F[art]), me, ra, mu)
        if kugeln:
            q = np.array(kugeln, np.float32)
            D = np.zeros((len(q), 24), np.float32)
            for j in range(3):
                D[:, j * 4:j * 4 + 3] = q[:, 3:4] * M[:3, j]
            D[:, 12:15] = q[:, :3] @ M[:3, :3].T + M[:3, 3]
            D[:, 15] = 1
            D[:, 16:19] = np.maximum(q[:, 4:7], 0) ** 2.2
            D[:, 20:23] = 0.35, 0.6, 4.0
            D[:, 23] = np.arange(len(q)) * 0.37 % 1
            self.feste(self.g_kugel, D)

    def _kristalle(self, g, b, M, form):
        for k, liste in b.kristalle.items():
            if not liste:
                continue
            f = FEST[k]
            mol = g.inhalt.auskristallisiert.get(k, 0.0)
            gr = min(0.62, 0.16 + 0.30 * (mol * f.M / max(len(liste), 1) / 0.3) ** (1 / 3))
            hs = form.hoehe(g.inhalt.v_fest_fein() * 0.5)
            nadel = k == "KNO3"
            for x, z, s, w, n, art, da in liste:
                q = gr * s * da
                K = skaliere(q * 0.35, q * 3.0, q * 0.35) if nadel else skaliere(q)
                self.fest(self.g_kristalle[art], M @ verschiebe(x, hs + q * 0.4, z) @ drehe("y", w) @ drehe("z", n * (1.6 if nadel else 1)) @ K, farbe=f.farbe, rau=0.1, saat=w)

    # ------------------------------------------------------------------ Schläuche, Kabel, Strahlen
    def _rohr(self, schluessel, punkte, radius, n=40, seiten=12):
        k = tuple(np.round(np.asarray(punkte).ravel(), 1))
        alt = self.schlaeuche.get(schluessel)
        if alt is None or alt[0] != k:
            if alt is not None and id(alt[1]) in self.netze:
                self.netze.pop(id(alt[1])).frei()
            P = nz.kurve(punkte, n)
            P[:, 1] = np.maximum(P[:, 1], radius + 0.03)  # liegt auf dem Tisch auf
            alt = self.schlaeuche[schluessel] = (k, nz.rohr(P, radius, seiten))
        return alt[1]

    def _strang(self, schluessel, punkte, radius, seiten=12):
        """Rohr entlang fertiger Punkte, wird nur bei Änderung neu gebaut."""
        k = (np.round(radius, 2).tobytes(), tuple(np.round(np.asarray(punkte)[::3].ravel(), 2)), len(punkte))
        alt = self.schlaeuche.get(schluessel)
        if alt is None or alt[0] != k:
            if alt is not None and id(alt[1]) in self.netze:
                self.netze.pop(id(alt[1])).frei()
            alt = self.schlaeuche[schluessel] = (k, nz.rohr(punkte, radius, seiten))
        return alt[1]

    def _schlauch(self, labor, s):
        """Schlauch mit Glasrohren, Füllung und Marken, die zeigen, wohin es strömt."""
        P, bogen, na, nb, (A, pa), (B, pb), h = s.pfad(labor)
        for e, M, p, n in ((s.a, A, pa, 0), (s.b, B, pb, 1)):
            if e.art == "rohr":
                self.glaeser.append((self._strang(("x", s.nr, "g", n), p, 0.28), M, dict(milch=0.05), e.g))
            elif e.art == "lang" and p[0][1] < p[1][1] - 0.05:
                self.glaeser.append((self._strang(("x", s.nr, "g", n), p[:2], 0.28), M, dict(milch=0.05), e.gefaess or e.g))
        L, mitte = bogen[-1], h[len(h) // 2].copy()
        V, u = verschiebe(mitte), bogen / bogen[-1]
        gewaehlt = s is self.schlauch_wahl
        self.glaeser.append((self._strang(("x", s.nr, "s"), h - mitte, 0.42), V, dict(ton=(1.0, 0.60, 0.08, 0.30) if gewaehlt else (0.80, 0.66, 0.46, 0.24)), s))
        voll = s.u1 - s.u0 > 0.004
        if voll:                                          # Flüssigkeitspfropfen
            q = np.linspace(s.u0, s.u1, max(4, int((s.u1 - s.u0) * 70)))
            K = np.c_[np.interp(q, u, P[:, 0]), np.interp(q, u, P[:, 1]), np.interp(q, u, P[:, 2])]
            f = np.exp(-np.array(s.inhalt.gussfarbe()) * 1.3) * np.array([0.62, 0.74, 0.80])
            tf, tr, _m = s.inhalt.trueb()
            x = min(1.0, tr * 300)
            f = f * (1 - x) + np.array(tf) * 0.8 * x
            dick = np.where((q >= u[na - 1]) & (q <= u[-nb]), 0.33, 0.23)      # im Schlauch ist mehr Platz als im Glasrohr
            self.fest(self._strang(("x", s.nr, "f"), K, dick, 10), np.eye(4), farbe=tuple(np.clip(f, 0.015, 1)), rau=0.12)
        ab = np.zeros(3)
        for k, x in s.gas.items():
            if k in GASE:
                ab += np.array(GASE[k][3]) * x
        if ab.sum() > 0.04 and s.u1 - s.u0 < 0.6:         # farbiges Gas im Schlauch
            x = min(1.0, float(ab.sum()) * 2.2)
            f = np.exp(-ab / ab.sum() * 1.9) * 0.9 * x + np.array([0.50, 0.44, 0.36]) * (1 - x)
            self.fest(self._strang(("x", s.nr, "n"), h, 0.26, 8), np.eye(4), farbe=tuple(np.clip(f, 0.02, 1)), rau=0.6)
        if abs(s.fluss) > 0.012:                          # wandernde Marken
            n = int(L / 3.4)
            w = (np.arange(n) * (L / n) + s.lauf) % L / L
            w = w[(w > s.u0) & (w < s.u1)] if voll else w[(w > u[na - 1]) & (w < u[-nb])]
            if len(w):
                D = np.zeros((len(w), 24), np.float32)
                r = 0.36 if voll else 0.21
                r = np.where((w >= u[na - 1]) & (w <= u[-nb]), r, 0.25)
                D[:, 0] = D[:, 5] = D[:, 10] = r
                D[:, 12], D[:, 13], D[:, 14] = np.interp(w, u, P[:, 0]), np.interp(w, u, P[:, 1]), np.interp(w, u, P[:, 2])
                D[:, 15] = 1
                D[:, 16:19] = (0.75, 0.85, 0.92) if voll else (0.10, 0.75, 0.62)
                D[:, 19] = 0.05 if voll else 0.9
                D[:, 21] = 0.3
                self.feste(self.g_kugel, D)
        d = h[len(h) // 2 + 2] - h[len(h) // 2 - 2]
        d[1] = 0
        d = d / max(float(np.linalg.norm(d)), 1e-6) if np.linalg.norm(d) > 1e-3 else np.array([1.0, 0, 0])
        R = np.eye(4)
        R[:3, 0], R[:3, 1], R[:3, 2] = d, (0, 1, 0), np.cross(d, (0, 1, 0))
        if s.pumpe > 0:                                   # Schlauchpumpe auf dem Tisch
            T = verschiebe(mitte[0], 0, mitte[2]) @ R
            self.fest(self.g_pumpe[0], T, "grau")
            self.fest(self.g_pumpe[1], T @ verschiebe(0, mitte[1] + 0.95, 1.52) @ drehe("z", -s.lauf * 0.45), "teal")
            self.fest(self.g_pumpe[2], T @ verschiebe(0, mitte[1] + 0.95, 1.52) @ drehe("z", -s.lauf * 0.45), "dunkel")
        if s.klemme < 0.98:                               # Schraubklemme
            p = h[len(h) // 4]
            d2 = h[len(h) // 4 + 1] - h[len(h) // 4 - 1]
            self.fest(self.g_klemme, verschiebe(p) @ richte_x(d2) @ skaliere(1, 0.55 + 0.45 * s.klemme, 1), "stahl" if s.klemme > 0.02 else "amber")

    def _leitung(self, labor, g):
        z = g.ziel
        if g.typ.key == "netzgeraet" and z.inhalt is not None:
            f = z.typ.form
            r = min(0.55 * f.rmax, 2.2)
            for s, farbe in ((-1, "blau"), (1, "rot")):
                L = f.y1 + 1.6 - (f.y0 + 0.7)
                T = z.M @ verschiebe(s * r, f.y0 + 0.7, 0)
                self.fest(self.g_stab, T @ skaliere(1, L, 1), "graphit")
                kopf = (T @ np.array([0, L, 0, 1.0]))[:3]
                self.fest(self.g_kugel, verschiebe(kopf) @ skaliere(0.55, 0.45, 0.55), farbe)
                if s < 0 and g.kathode > 1e-6:
                    t = min(1.0, g.kathode / 1.5e-3)
                    H = f.hoehe(z.inhalt.volumen()) - f.y0 - 0.7
                    c = (0.72, 0.34, 0.20) if getattr(g, "kathode_art", "Cu") == "Cu" else (0.8, 0.8, 0.82)
                    self.fest(self.g_stab, T @ skaliere(1.05 + 0.5 * t, max(H, 0.1), 1.05 + 0.5 * t), farbe=c, metall=0.5, rau=0.6, muster=1.0)
                p = (g.M @ np.array([-3.0 if s < 0 else 0.4, 1.9, 5.2, 1.0]))[:3]
                v = g.M[:3, 2]
                q = (p + v * 5) * 0.62 + kopf * 0.38
                q[1] = 0.3
                hin = q - kopf
                hin[1] = 0
                hin /= max(np.linalg.norm(hin), 1e-6)
                netz = self._rohr(("k", g.nr, s), [p, p + v * 2.6 - [0, 0.7, 0], q, kopf + hin * 3.4 + [0, 0.4, 0], kopf + hin * 1.2 + [0, 1.6, 0], kopf], 0.20, 60, 8)
                self.fest(netz, np.eye(4), farbe)
            self.fest(self.g_glied, z.M @ verschiebe(-r - 0.9, f.y1 + 0.7, 0) @ drehe("z", -math.pi / 2) @ skaliere(0.32, 2 * r + 1.8, 0.5), "dunkel")

    def _straehle(self, labor):
        for k, s in labor.straehle.items():
            t0 = 0.0 if s.ende < 0 else s.ende
            fall = math.sqrt(2 * max(s.ort[1] - s.ziel_y, 0.05) / 981.0)
            t1 = min(fall, s.anfang)
            if t1 - t0 < 0.004:
                continue
            t = np.linspace(t0, t1, 22)
            P = s.ort + s.v * t[:, None] - np.array([0, 490.5, 0]) * (t ** 2)[:, None]
            tempo = np.sqrt(np.sum(s.v ** 2) + (981 * t) ** 2)
            r = s.radius * np.sqrt(np.maximum(tempo[0], 12.0) / np.maximum(tempo, 12.0) * 1.0)
            r = np.maximum(r, 0.055) * (1 + 0.14 * np.sin(t * 160 - labor.zeit * 60) * np.linspace(0.1, 1, len(t)))
            d = np.linalg.norm(np.diff(P, axis=0), axis=1)
            if d.min() < 1e-4:
                P[:, 1] -= np.linspace(0, 0.02, len(P))
            m = nz.rohr(P, r, 12)
            a = np.array(s.farbe) * 2.0
            f = np.exp(-a * 0.55)
            deck = float(np.clip(0.30 + (1 - f.min()) * 0.62 + min(s.trueb * 30, 0.6), 0, 0.94))
            if s.trueb > 1e-4:
                x = min(1.0, s.trueb * 25)
                f = f * (1 - x) + np.array(linear(s.trueb_farbe)) * x
            self.rohre.append((m, tuple(f), deck))

    # ------------------------------------------------------------------ Bilder auf Geräten
    def _textur(self, bild):
        b = bild.convertToFormat(QImage.Format_RGBA8888).flipped(Qt.Vertical) if hasattr(bild, "flipped") else bild.convertToFormat(QImage.Format_RGBA8888).mirrored(False, True)
        w, h = b.width(), b.height()
        roh = np.frombuffer(b.constBits(), np.uint8).reshape(h, b.bytesPerLine())[:, :w * 4]
        t = self.ctx.texture((w, h), 4, np.ascontiguousarray(roh).tobytes())
        t.build_mipmaps()
        t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        t.anisotropy = 8.0
        t.repeat_x = t.repeat_y = False
        return t

    def _sektor(self, radius, y0, y1, breite, mitte=math.pi / 2, n=16, m=40):
        """Ausschnitt eines Drehkörpers mit Texturkoordinaten; radius ist eine Funktion von y."""
        ys = np.linspace(y0, y1, m)
        V, N, U = [], [], []
        for y in ys:
            r = radius(y)
            w = breite / max(r, 0.3)
            ww = mitte + np.linspace(0.5, -0.5, n) * min(w, 2.6)
            V.append(np.c_[r * np.cos(ww), np.full(n, y), r * np.sin(ww)])
            N.append(np.c_[np.cos(ww), np.zeros(n), np.sin(ww)])
            U.append(np.c_[np.linspace(0, 1, n), np.full(n, (y - y0) / (y1 - y0))])
        i = (np.arange(m - 1)[:, None] * n + np.arange(n - 1)).ravel()
        F = np.r_[np.c_[i, i + 1, i + n], np.c_[i + 1, i + n + 1, i + n]]
        return np.concatenate(V), np.concatenate(N), np.concatenate(U), F

    def _bild_vao(self, V, N, U, F):
        d = np.hstack([V, N, U]).astype(np.float32)
        return vao(self.ctx, self.p_bild, [(self.ctx.buffer(d.tobytes()), "3f4 3f4 2f4", "in_pos", "in_norm", "in_uv")], self.ctx.buffer(F.astype(np.uint32).tobytes()))

    def skala(self, typ):
        s = self.bilder.get(typ.key)
        if s is not None:
            return s
        haupt, teil, von, bis = typ.skala
        kp = typ.key == "kolbenprober"
        if kp:
            def hoehe(ml):
                return 0.45 + ml * 0.1243

            def radius(_y):
                return 1.775
            wand = 0.0
        else:
            f = typ.form
            wand = 0.18 if typ.rundboden else 0.17
            if typ.key == "buerette":                     # Bürette zählt von oben nach unten
                def hoehe(ml):
                    return f.hoehe(typ.nenn - ml)
            else:
                hoehe = f.hoehe

            def radius(y):
                return float(f.radius(y)) + wand
        schmal = typ.key in ("buerette", "zylinder", "kolbenprober")
        breite = 1.5 if schmal else 3.4
        y0, y1 = sorted((hoehe(von), hoehe(bis)))
        y0, y1 = y0 - 0.5, y1 + (1.6 if not schmal else 0.8)
        ppc = min(64.0, 2600 / (y1 - y0)) if schmal else 72.0
        W, H = int(breite * ppc), int((y1 - y0) * ppc)
        b = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
        b.fill(0)
        p = QPainter(b)
        p.setRenderHint(QPainter.Antialiasing)
        c = QColor(250, 250, 250, 235)
        schrift = QFont("Arial")
        schrift.setBold(True)

        def yp(ml):
            return H - (hoehe(ml) - y0) * ppc
        ml = von
        while ml <= bis + 1e-6:
            gross = any(abs(ml - h) < 1e-6 for h in haupt)
            mittel = schmal and abs(ml / teil / 5 - round(ml / teil / 5)) < 1e-6
            l = 0.62 if gross else 0.42 if mittel else 0.26
            p.setPen(QPen(c, ppc * (0.045 if gross else 0.03)))
            y = yp(ml)
            x0 = 0.04 * W if schmal else 0.50 * W
            p.drawLine(int(x0), int(y), int(x0 + l * W * (0.75 if schmal else 0.55)), int(y))
            if gross and not (typ.key == "mess250"):
                schrift.setPixelSize(int(ppc * (0.42 if schmal else 0.56)))
                p.setFont(schrift)
                p.setPen(c)
                r = QRectF(0.52 * W, y - ppc * 0.4, 0.48 * W, ppc * 0.8) if schmal else QRectF(0, y - ppc * 0.5, 0.45 * W, ppc)
                p.drawText(r, Qt.AlignVCenter | (Qt.AlignLeft if schmal else Qt.AlignRight), f"{ml:g}")
            ml += teil
        if not schmal:
            schrift.setPixelSize(int(ppc * 0.5))
            p.setFont(schrift)
            p.setPen(c)
            if typ.key == "mess250":
                p.drawText(QRectF(0, yp(250) - 2.0 * ppc, W, ppc), Qt.AlignCenter, "250 ml")
            else:
                p.drawText(QRectF(0, 0, W, 1.0 * ppc), Qt.AlignCenter, f"{typ.nenn:g} ml")
        p.end()
        V, N, U, F = self._sektor(radius, y0, y1, breite, math.pi / 2 if not kp else math.radians(140))
        if kp:
            Q = verschiebe(-7.5, 6.6, 0) @ drehe("z", -math.pi / 2)
            V, N = V @ Q[:3, :3].T + Q[:3, 3], N @ Q[:3, :3].T
        s = self.bilder[typ.key] = (self._bild_vao(V, N, U, F), self._textur(b))
        return s

    def etikett(self, g):
        k = ("etikett", g.typ.key, g.etikett)
        s = self.bilder.get(k)
        if s is None:
            f = g.typ.form
            r = f.rmax + 0.18
            h = f.y1 * 0.42
            breite = min(r * 2.3, 6.0)
            ppc = 72
            W, H = int(breite * ppc), int(h * ppc)
            b = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
            b.fill(QColor(244, 242, 235))
            p = QPainter(b)
            p.setRenderHint(QPainter.Antialiasing)
            p.fillRect(0, 0, W, int(H * 0.12), QColor("#35D0BA"))
            fo = QFont("Arial")
            fo.setBold(True)
            for text, y, hh, q in ((g.etikett[0], 0.16, 0.46, 0.34), (g.etikett[1], 0.62, 0.32, 0.17)):
                z = int(H * q)
                fo.setPixelSize(max(z, 6))
                p.setFont(fo)
                while p.fontMetrics().horizontalAdvance(text) > W * 0.92 and z > 6:
                    z -= 1
                    fo.setPixelSize(z)
                    p.setFont(fo)
                p.setPen(QColor(25, 28, 33))
                p.drawText(QRectF(0, H * y, W, H * hh), Qt.AlignCenter, text)
            p.end()
            s = self.bilder[k] = (self._bild_vao(*self._sektor(lambda y: r, f.y0 + 0.9, f.y0 + 0.9 + h, breite)), self._textur(b))
        return s

    def display(self, labor, g, teil):
        k = ("anzeige", g.nr)
        text = labor.anzeige(g)
        s = self.bilder.get(k)
        if s is not None and s[2] == text:
            return s
        V = teil.netz.V
        a, e = V.min(0), V.max(0)
        W, H = int((e[0] - a[0]) * 60), int((e[1] - a[1]) * 60)
        b = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
        b.fill(QColor(8, 11, 14))
        p = QPainter(b)
        p.setRenderHint(QPainter.Antialiasing)
        fo = QFont("Consolas")
        fo.setStyleHint(QFont.Monospace)
        fo.setBold(True)
        z = int(H * 0.52)
        zeilen = text.split("  ") if "  " in text else [text]
        if len(zeilen) > 1:
            z = int(H * 0.36)
        fo.setPixelSize(z)
        p.setFont(fo)
        while max(p.fontMetrics().horizontalAdvance(t) for t in zeilen) > W * 0.90 and z > 6:
            z -= 1
            fo.setPixelSize(z)
            p.setFont(fo)
        for i, t in enumerate(zeilen):
            p.setPen(QColor("#FFB84D") if i == 0 else QColor("#35D0BA"))
            p.drawText(QRectF(0, H * i / len(zeilen), W, H / len(zeilen)), Qt.AlignCenter, t)
        p.end()
        if s is not None:
            s[1].release()
            feld = s[0]
        else:
            z = e[2] + 0.015
            m = 0.12
            P = np.array([(a[0] + m, a[1] + m, z), (e[0] - m, a[1] + m, z), (a[0] + m, e[1] - m, z), (e[0] - m, e[1] - m, z)])
            feld = self._bild_vao(P, np.repeat([[0, 0, 1.0]], 4, 0), np.array([(0, 0), (1, 0), (0, 1), (1, 1.0)]), np.array([(0, 1, 2), (1, 3, 2)]))
        s = self.bilder[k] = (feld, self._textur(b), text)
        return s

    # ------------------------------------------------------------------ Bild zeichnen
    def zeichne(self, labor, kamera, ziel_fbo, w, h, frei=False):
        """Zeichnet die Welt in ziel_fbo (w×h Pixel). frei: nur die Geräte mit durchsichtigem Hintergrund."""
        c = self.ctx
        skal = getattr(self, "skalierung", 1.0)
        W, H = max(int(w * skal), 16), max(int(h * skal), 16)
        self._puffer(W, H)
        self._sammle(labor)
        VP, auge, rechts, hoch, nf = kamera.matrizen(w / h)
        self.VP, self.auge = VP, auge
        VPi = np.linalg.inv(VP)
        lp, lf = self.lampe
        if labor.knall > 0:
            lf = lf + np.array([1.2, 1.5, 2.2]) * labor.knall * 3
        gem = dict(uAuge=tuple(auge), uSonne=tuple(self.sonne), uHell=self.hell, uLampe=tuple(lp), uLampeF=tuple(lf), uZeit=labor.zeit % 1000.0, uVP=f4(VP),
                   uRes=(float(W), float(H)))
        for p in (self.p_fest, self.p_raum, self.p_glas, self.p_fl, self.p_punkt, self.p_flamme):
            self.setze(p, **gem)
        # Instanzen hochladen
        lager = []
        for netz, d in self.liste.values():
            D = np.vstack([x if x.ndim == 2 else x[None] for x in d])
            g = self.netz(netz)
            g.instanzen(D)
            lager.append((g, len(D)))
        # Schatten
        c.enable_only(c.DEPTH_TEST | c.CULL_FACE)
        c.depth_func = "<"
        c.front_face = "ccw"
        Vs, _r, _o = blick(np.array([0, 14.0, 0]) + self.sonne * 150, np.array([0, 14.0, 0]))
        O = np.diag([1 / 74.0, 1 / 58.0, -1 / 110.0, 1.0])
        O[2, 3] = -(150.0) / 110.0
        SM = O @ Vs
        self.p_schatten["uVP"].write(f4(SM))
        self.sm.use()
        self.sm.clear(depth=1.0)
        c.cull_face = "front"
        for g, n in lager:
            g.v_schatten.render(instances=n)
        self.smg.use()
        self.smg.clear(depth=1.0)
        c.disable(c.CULL_FACE)
        for netz, M, _k, _g in self.glaeser:
            g = self.netz(netz)
            if g.v_glas_s is None:
                g.v_glas_s = (c.buffer(reserve=64, dynamic=True),)
                g.v_glas_s += (vao(c, self.p_schatten, [(g.vbo, "3f4 12x", "in_pos"), (g.v_glas_s[0], "16f4/i", "i_M")], g.ibo),)
            g.v_glas_s[0].write(f4(M))
            g.v_glas_s[1].render(instances=1)
        self.sm.depth_attachment.use(4)
        self.smg.depth_attachment.use(5)
        for p in (self.p_fest, self.p_raum):
            self.setze(p, uSchatten=4, uSchattenG=5, uSM=f4(SM))
        # deckende Teile
        self.fbo.use()
        c.viewport = (0, 0, W, H)
        self.fbo.clear(0, 0, 0, 0.0, depth=1.0)
        c.enable_only(c.DEPTH_TEST | c.CULL_FACE)
        c.cull_face = "back"
        c.depth_func = "<="
        if not frei:
            pf = labor.pfuetzen[:12]
            ort = np.zeros((12, 4), np.float32)
            fa = np.zeros((12, 3), np.float32)
            for i, (x, z, ml, f) in enumerate(pf):
                ort[i] = x, z, min(0.35 + 1.35 * math.sqrt(ml), 14), 0
                fa[i] = np.asarray(f)
            self.setze(self.p_raum, uPf=ort.tobytes(), uPfF=fa.tobytes(), uPfN=len(pf), uTeil=0)
            self.tisch.render()
            c.disable(c.CULL_FACE)
            self.setze(self.p_raum, uTeil=1)
            self.wand.render()
        c.disable(c.CULL_FACE)
        for g, n in lager:
            g.v_fest.render(instances=n)
        self.setze(self.p_punkt, uRechts=tuple(rechts), uHoch=tuple(hoch), uNF=nf, uTiefe=1, uGang=0)
        self._punkte(self.punkte0)
        # Bilder auf Geräten, die leuchten
        c.copy_framebuffer(self.szene, self.fbo)
        # durchsichtig, von hinten nach vorn
        for g, M, sicht, *t in self.bildteile:
            if sicht == "anzeige":
                s = self.display(labor, g, t[0])
                s[1].use(0)
                self.setze(self.p_bild, uM=f4(M), uVP=f4(VP), uBild=0, uAuge=tuple(auge), uHell=self.hell, uSicht=1.0, uArt=1)
                s[0].render()
        gruppen = {}
        for netz, M, k, g in self.glaeser:
            gruppen.setdefault(id(g) if g is not None else id(M), [M[:3, 3] + M[:3, 1] * 5, [], None, None])[1].append((netz, M, k))
        for g, M, sicht in self.gefaesse:
            e = gruppen.setdefault(id(g), [M[:3, 3] + M[:3, 1] * 5, [], None, None])
            e[2] = (g, M, sicht)
        for g, M, sicht, *t in self.bildteile:
            if sicht != "anzeige":
                e = gruppen.setdefault(id(g), [M[:3, 3] + M[:3, 1] * 5, [], None, None])
                e[3] = (g, M, sicht)
        vor = rechts * 0 + np.cross(hoch, rechts)
        ordnung = sorted(gruppen.values(), key=lambda e: -float((e[0] - auge) @ vor))
        # ineinander stehende Gefäße: das innere nach dem äußeren
        gezeichnet = []
        self.t_szene.use(0)
        self.t_tiefe.use(1)
        c.blend_equation = moderngl.FUNC_ADD
        for _o, glas, gef, bild in ordnung:
            c.enable_only(c.DEPTH_TEST | c.BLEND)
            self.fbo.depth_mask = False
            c.blend_func = c.ONE, c.ONE_MINUS_SRC_ALPHA
            box = self._feld(glas, gef, VP)
            if gef is not None and any(b[0] < box[2] and b[2] > box[0] and b[1] < box[3] and b[3] > box[1] for b in gezeichnet):
                c.copy_framebuffer(self.szene, self.fbo)  # was schon dahinter steht, scheint durch die Flüssigkeit
                self.fbo.use()
            c.enable(c.CULL_FACE)
            c.cull_face = "front"
            self._glas(glas, gef)
            if gef is not None:
                self._fluessigkeit(labor, *gef, VP, VPi, auge, W, H)
            c.cull_face = "back"
            c.enable(c.CULL_FACE)
            self._glas(glas, gef, True)
            if bild is not None:
                g, M, sicht = bild
                c.disable(c.CULL_FACE)
                if getattr(g, "etikett", None):
                    s, art = self.etikett(g), 2
                else:
                    s, art = self.skala(g.typ), 0
                s[1].use(2)
                self.setze(self.p_bild, uM=f4(M), uVP=f4(VP), uBild=2, uAuge=tuple(auge), uHell=self.hell, uSicht=float(sicht), uArt=art)
                s[0].render()
            gezeichnet.append(box)
        # Strahlen
        c.enable_only(c.DEPTH_TEST | c.BLEND | c.CULL_FACE)
        c.blend_func = c.ONE, c.ONE_MINUS_SRC_ALPHA
        for m, f, deck in self.rohre:
            d = np.hstack([m.V, m.N]).astype(np.float32)
            vbo, ibo = c.buffer(d.tobytes()), c.buffer(m.F.tobytes())
            v = vao(c, self.p_glas, [(vbo, "3f4 3f4", "in_pos", "in_norm")], ibo)
            self._glas_werte(np.eye(4), dict(ton=(*f, deck)))
            v.render()
            for x in (v, vbo, ibo):
                x.release()
        self._scherben(labor)
        # Flammen
        c.copy_framebuffer(self.szene, self.fbo)
        self.fbo.use()
        c.enable_only(c.BLEND | c.CULL_FACE)
        c.blend_func = c.ONE, c.ONE
        self.t_tiefe.use(1)
        for M, fl, fa, kern in self.flammen:
            self.setze(self.p_flamme, uKern=float(kern), uM=f4(M), uMi=f4(np.linalg.inv(M)), uFl=tuple(float(x) for x in fl), uFaerb=tuple(float(x) for x in fa), uTiefe=1, uVPi=f4(VPi))
            self.g_flamme.render()
        # Dampf, Funken, Tropfen
        c.enable_only(c.DEPTH_TEST | c.BLEND)
        c.blend_func = c.ONE, c.ONE_MINUS_SRC_ALPHA
        self.setze(self.p_punkt, uGang=1)
        self._punkte(self.punkte1)
        self.fbo.depth_mask = True
        c.copy_framebuffer(self.szene, self.fbo)
        self._nachbearbeiten(labor, ziel_fbo, w, h, frei)

    def _scherben(self, labor):
        """Alle Glasscherben als ein Netz, neu gebaut nur solange sie fliegen."""
        c = self.ctx
        if not labor.scherben:
            return
        kenn = (id(labor), labor.scherben_stand, len(labor.scherben))
        if self.scherben_vao is None or self.scherben_vao[0] != kenn:
            if self.scherben_vao is not None:
                for x in self.scherben_vao[1:]:
                    x.release()
            D = []
            for p, _v, R, _a, k, form, _r in labor.scherben:
                V, N = self.scherbenformen[form]
                D.append(np.hstack([V * k @ R.T + p, N @ R.T]))
            vbo = c.buffer(np.vstack(D).astype(np.float32).tobytes())
            self.scherben_vao = (kenn, vbo, vao(c, self.p_glas, [(vbo, "3f4 3f4", "in_pos", "in_norm")]))
        c.disable(c.CULL_FACE)
        self._glas_werte(np.eye(4), dict(ton=(0.55, 0.66, 0.68, 0.16)))
        self.scherben_vao[2].render()
        c.enable(c.CULL_FACE)

    def _feld(self, glas, gef, VP):
        """Bildausschnitt einer Gerätegruppe in Bildschirmkoordinaten."""
        P = []
        for netz, M, _k in glas:
            a, b = netz.V.min(0), netz.V.max(0)
            e = np.array([(x, y, z, 1.0) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
            P.append(e @ M.T)
        if not P:
            f = gef[0].typ.form
            r = f.rmax
            e = np.array([(x, y, z, 1.0) for x in (-r, r) for y in (f.y0, f.y1) for z in (-r, r)])
            P.append(e @ gef[1].T)
        q = np.vstack(P) @ VP.T
        q = q[:, :2] / np.maximum(q[:, 3:4], 0.1)
        return (*q.min(0), *q.max(0))

    def _glas_werte(self, M, k, ebene=(0, 1, 0, -1e9), nassbis=(0, 1, 0, -1e9)):
        self.setze(self.p_glas, uM=f4(M), uTon=tuple(float(x) for x in k.get("ton", (0, 0, 0, 0))), uNebel=float(k.get("nebel", 0)), uNass=float(k.get("nass", 0)),
                   uSpiegel=float(k.get("spiegel", 0)), uMilch=float(k.get("milch", 0)), uSicht=float(k.get("sicht", 1)), uGlut=float(k.get("glut", 0)), uEbene=ebene, uNassbis=nassbis)

    def _glas(self, glas, gef, vorn=False):
        ebene = (0.0, 1.0, 0.0, -1e9)
        if gef is not None and gef[0].inhalt.spiegel > 0.01:
            o = gef[0].oben_lokal()
            ebene = (*[float(x) for x in o], float(gef[0].typ.form.hoehe(max(gef[0].inhalt.volumen(), 8.0)) + 0.4))
        nassbis = trocken = (0.0, 1.0, 0.0, -1e9)
        if vorn and gef is not None and gef[0].inhalt.spiegel < 0.01:
            i, o = gef[0].inhalt, gef[0].oben_lokal()
            v = i.volumen() + i.v_stuecke() if i.volumen() > 0.3 else i.v_fest_fein()
            if v > 0.3:
                nassbis = (*[float(x) for x in o], float(gef[0].typ.form.pegel(min(v, gef[0].typ.form.voll), o)))
        for netz, M, k in glas:
            self._glas_werte(M, k, ebene, nassbis if nassbis is not trocken and np.allclose(M, gef[1]) else trocken)
            self.netz(netz).glas().render()

    def _punkte(self, liste):
        D = [x for x in liste if len(x)]
        if not D:
            return
        D = np.vstack(D)[:8000]
        self.pinst.write(D.astype(np.float32).tobytes())
        self.v_punkt.render(moderngl.TRIANGLE_STRIP, instances=len(D))

    def _fluessigkeit(self, labor, g, M, sicht, VP, VPi, auge, W, H):
        i, b, form = g.inhalt, g.bild, g.typ.form
        c = self.ctx
        o = g.oben_lokal() if g.hand is None or True else np.array([0, 1.0, 0])
        v = i.volumen()
        vs = i.v_stuecke()
        vw, vo, vu = i.v_wasser(), i.v_oel(), i.v_schwer()
        satz_ml = i.v_fest_fein() * (1 - i.schwebe) if v > 0.5 else i.v_fest_fein()
        voll = form.voll
        p = lambda ml: form.pegel(min(ml, voll), o)       # noqa: E731
        unten = p(0.0) - 0.01
        h_satz = p(satz_ml) if satz_ml > 0.004 else unten
        nass = v > 0.05
        h_u = p(vu + vs + satz_ml * 0.35) if vu > 0.05 else unten - 1.0
        h_w = p(vw + vu + vs + satz_ml * 0.35) if vw > 0.05 else h_u if vu > 0.05 else (p(vs + satz_ml * 0.35) if vo > 0.05 else unten)
        if i.emulsion > 0.4:
            h_w, h_u = p(v + vs), unten - 1.0
        h_o = p(v + vs + satz_ml * 0.35) if nass else unten
        h_s = p(min(v + vs + b.schaum, voll * 0.999)) if b.schaum > 0.5 else h_o
        if not nass and satz_ml <= 0.004 and b.schaum < 0.1:
            h_w = h_o = h_s = unten
        gasf = np.zeros(3)
        anteil = 0.0
        for k, x in b.kopf.items():
            if sum(GASE[k][3]) > 0:
                gasf += np.array(GASE[k][3]) * x
                anteil += x
        # Farbige Gase sind schwerer als Luft: Sie liegen als Schicht über der Flüssigkeit, die mit der Menge nach oben wächst
        dicht = min(1.0, max(0.55, anteil))
        gas_oben = 1e3
        if anteil > 1e-4:
            gasf *= dicht / anteil
            frei = max(voll - v - vs, 0.0)
            gas_oben = p(min(v + vs + b.schaum + frei * min(1.0, anteil / dicht), voll)) + 2.6 * max(0.0, anteil / dicht - 0.75) * 4
        nebel = 0.55 * i.siedet if form.rand < 2 else 0.12 * i.siedet
        if not nass and satz_ml <= 0.004 and b.schaum < 0.1 and gasf.sum() < 1e-4 and nebel < 0.01:
            return
        ft, dichte, _ = i.trueb()
        feld = self.felder.get(g.nr if g.nr > 0 else id(g))
        st = b.stroem
        if feld is not None and feld[0].size != (st.nx, st.nx, st.ny):
            feld[0].release()
            feld = None
        if feld is None:
            t = c.texture3d((st.nx, st.nx, st.ny), 4, dtype="f2")
            t.filter = (moderngl.LINEAR, moderngl.LINEAR)
            t.repeat_x = t.repeat_y = t.repeat_z = False
            feld = self.felder[g.nr if g.nr > 0 else id(g)] = [t, None]
            st.neu = True
        if st.neu or feld[1] is not st:
            if st.hoch == 0.0:
                st.pegel(form.hoehe(max(v, 0.3)))
                st.fuellen(i.farbe(), i.schwebe)
            feld[0].write(st.textur())
            feld[1] = st
        feld[0].use(3)
        self.t_szene.use(0)
        self.t_tiefe.use(1)
        G = self.form(form)
        G.tex.use(2)
        m = M @ np.array([0, (form.y0 + min(form.hoehe(max(v, 1)), form.y1)) / 2, 0, 1.0])
        w = VP @ m
        skal = form.rmax / math.tan(math.radians(16)) / max(w[3], 1.0) / 2 * 0.72
        tr = min(dichte * 1000 * 0.42, 60.0)              # g/ml -> Streuung je cm
        glitzer = max([FEST[k].glitzer for k in i.n if k in FEST and FEST[k].form != "stueck"] or [0.0])
        self.setze(self.p_fl, uM=f4(M), uMi=f4(np.linalg.inv(M)), uVPi=f4(VPi), uSchritte=self.schritte, uSzene=0, uTiefe=1, uProfil=2, uFeld=3, uY0=float(form.y0), uY1=float(form.y1), uR=float(form.rmax),
                   uFeldH=float(getattr(st, "H", 1.0)), uOben=tuple(float(x) for x in o), uLagen=(float(h_satz), float(h_w), float(max(h_o, h_w)), float(max(h_s, h_o, h_w))),
                   uWelle=float(b.welle), uWirbel=float(b.wirbel), uTrueb=float(tr), uEmulsion=float(i.emulsion if vo + vu > 0.05 else 0), uSchwer=float(h_u), uGasO=float(gas_oben), uSchwerF=i.schwerfarbe(), uLeucht=float(i.leuchten), uSiede=float(i.siedet), uGasNebel=float(nebel),
                   uSicht=float(sicht), uGlitzer=float(glitzer), uTruebF=linear(ft), uSatzF=linear(ft), uOel=i.oelfarbe(), uSatzGlut=float(min(1.0, i.glut)), uSchaumF=linear(b.schaum_farbe), uGasF=tuple(float(x) for x in gasf), uSkal=float(skal))
        c.enable(c.CULL_FACE)
        c.cull_face = "back"
        c.disable(c.BLEND)
        G.vao.render()
        c.enable(c.BLEND)
        # Blasen des Gefäßes, durch die Flüssigkeit davor abgedunkelt
        if len(b.blasen) or len(b.film):
            q = b.blasen
            if len(b.film):                               # Bläschen, die an der Oberfläche sitzen
                fi = b.film
                gr = fi[:, 2] * np.clip((fi[:, 4] - fi[:, 3]) / 0.08, 0.3, 1.0)
                q = np.vstack([q, np.c_[fi[:, 0], np.full(len(fi), h_o / max(o[1], 0.3) + 0.02) - (fi[:, 0] * o[0] + fi[:, 1] * o[2]) / max(o[1], 0.3), fi[:, 1], gr, np.zeros(len(fi))].astype(np.float32)])
            P = q[:, :3] @ M[:3, :3].T + M[:3, 3]
            d = (auge - P) @ M[:3, :3]
            d /= np.linalg.norm(d, axis=1, keepdims=True)
            a = d[:, 0] ** 2 + d[:, 2] ** 2 + 1e-6
            bb = q[:, 0] * d[:, 0] + q[:, 2] * d[:, 2]
            rr = form.radius(q[:, 1])
            weg = (-bb + np.sqrt(np.maximum(bb * bb - a * (q[:, 0] ** 2 + q[:, 2] ** 2 - rr ** 2), 0))) / a
            ab = np.array(i.farbe()) * 2.0
            D = np.zeros((len(q), 12), np.float32)
            D[:, :3], D[:, 3] = P, q[:, 3]
            D[:, 4:7] = np.exp(-np.outer(weg, ab))
            D[:, 7] = np.exp(-weg * tr * i.schwebe) * sicht
            D[:, 8] = 6
            D[:, 10] = (np.arange(len(q)) * 0.618) % 1
            self.setze(self.p_punkt, uGang=1)
            c.disable(c.CULL_FACE)
            self._punkte([D])
        if glitzer > 0.3 and i.schwebe > 0.02 and dichte > 1e-5:   # goldene Plättchen blitzen auf
            n = int(min(260, 60 + dichte * 1e5) * glitzer * min(1.0, i.schwebe * 3))
            P0 = form.punkte[(np.arange(n) * 11) % 3000].copy()
            hh = max(form.hoehe(v) - form.y0, 0.1)
            P0[:, 1] = form.y0 + (((np.arange(n) * 0.754877) % 1) * hh - labor.zeit * 0.9 * (0.6 + (np.arange(n) * 0.37 % 1))) % hh
            k = np.minimum(1, form.radius(P0[:, 1]) * 0.94 / np.maximum(np.hypot(P0[:, 0], P0[:, 2]), 1e-3))
            P0[:, 0] *= k
            P0[:, 2] *= k
            fun = np.maximum(np.sin(labor.zeit * (3 + (np.arange(n) * 0.53 % 1) * 5) + np.arange(n) * 2.4), 0) ** 6
            D = np.zeros((n, 12), np.float32)
            D[:, :3] = P0 @ M[:3, :3].T + M[:3, 3]
            D[:, 3] = 0.05 + 0.07 * fun
            D[:, 4:7] = np.array(linear(ft)) * (0.5 + 4.0 * fun[:, None])
            D[:, 8] = 1
            D[:, 7] = 1
            self.setze(self.p_punkt, uGang=1)
            c.disable(c.CULL_FACE)
            c.blend_func = c.ONE, c.ONE
            self._punkte([D])
            c.blend_func = c.ONE, c.ONE_MINUS_SRC_ALPHA

    def _nachbearbeiten(self, labor, ziel, w, h, frei):
        c = self.ctx
        c.disable(c.DEPTH_TEST | c.BLEND | c.CULL_FACE)
        quelle = self.t_szene
        for n, ts in enumerate(self.glut):
            (ta, ba), (tb, bb) = ts
            q = ta.size
            bb.use()
            quelle.use(0)
            self.setze(self.p_glut, uBild=0, uSchritt=(1.0 / q[0], 0.0), uSchwelle=1.15 if n == 0 else 0.0)
            self.v_glut.render(moderngl.TRIANGLE_STRIP)
            ba.use()
            tb.use(0)
            self.setze(self.p_glut, uSchritt=(0.0, 1.0 / q[1]), uSchwelle=0.0)
            self.v_glut.render(moderngl.TRIANGLE_STRIP)
            quelle = ta
        ziel.use()
        c.viewport = (0, 0, w, h)
        self.t_szene.use(0)
        self.glut[0][0][0].use(1)
        self.glut[1][0][0].use(2)
        self.setze(self.p_ende, uBild=0, uGlut1=1, uGlut2=2, uBlitz=float(labor.blitz * 0.5 + labor.knall * 0.4), uFrei=1 if frei else 0)
        self.v_ende.render(moderngl.TRIANGLE_STRIP)
        self.t_klein.write(b"\0" * 4, alignment=4)        # Zeilenausrichtung zurückstellen, sonst verschiebt Qt seine Schrift

    def vergiss(self, nummern):
        """Strömungstexturen gelöschter Geräte freigeben."""
        for k in [k for k in self.felder if k not in nummern]:
            self.felder.pop(k)[0].release()
        for k in [k for k in self.bilder if isinstance(k, tuple) and k[0] == "anzeige" and k[1] not in nummern]:
            self.bilder.pop(k)[1].release()


def richte_x(d):
    """Drehung, die die x-Achse in Richtung d legt."""
    x = np.asarray(d, float) / max(float(np.linalg.norm(d)), 1e-9)
    z = np.cross(x, (0, 1, 0)) if abs(x[1]) < 0.95 else np.cross(x, (0, 0, 1))
    z /= np.linalg.norm(z)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = x, np.cross(z, x), z
    return M


__all__ = ["Zeichner", "Kamera", "TYPEN"]


def _scherbe(saat):
    """Dünnes, unregelmäßiges Glasstück als Dreiecksliste (Punkte, Normalen)."""
    z = np.random.default_rng(saat + 3)
    n = 4 + saat % 3
    w = np.sort(np.linspace(0, 2 * math.pi, n, endpoint=False) + z.uniform(-0.5, 0.5, n))
    r = z.uniform(0.55, 1.15, n)
    O = np.c_[r * np.cos(w), np.full(n, 0.05), r * np.sin(w)]
    U = O * [1, -1, 1]
    V, N = [], []
    for i in range(n):
        j = (i + 1) % n
        for d in ((O[0], O[j], O[i]), (U[0], U[i], U[j]), (O[i], O[j], U[j]), (O[i], U[j], U[i])):
            f = np.cross(d[1] - d[0], d[2] - d[0])
            l = np.linalg.norm(f)
            if l > 1e-6:
                V += d
                N += [f / l] * 3
    return np.array(V), np.array(N)
