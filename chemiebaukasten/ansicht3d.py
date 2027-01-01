"""3D-Ansicht: zeigt die Laborwelt und nimmt Maus, Tastatur und Ziehen entgegen."""
from __future__ import annotations

import gc
import math
import time

import numpy as np
from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QOpenGLContext, QPainter, QPen, QSurfaceFormat
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from . import grafik, leitung
from . import thema as T
from .bausteine import MIME
from .geraete import TYPEN
from .labor import TISCH, Labor
from .stoffe import CHEMIKALIEN, GASE, GIFTIG
from .zeichner import Kamera, Zeichner


def oberflaechenformat():
    f = QSurfaceFormat()
    f.setVersion(3, 3)
    f.setProfile(QSurfaceFormat.CoreProfile)
    f.setDepthBufferSize(24)
    f.setSwapInterval(1)
    return f


QUALITAET = {"sparsam": (0.40, 16, 0), "niedrig": (0.62, 26, 2), "mittel": (0.85, 38, 4), "hoch": (1.0, 60, 4)}   # Auflösung, Schritte, Kantenglättung


class Ansicht3D(QOpenGLWidget):
    gewaehlt = Signal(object)
    vor_aenderung = Signal()
    stoff_abgelegt = Signal(str, object, QPointF)        # Chemikalie, Gerät, Ort im Fenster
    stoff_auf_tisch = Signal(str, float, float)          # Chemikalie auf freie Stelle gezogen
    leer_gewaehlt = Signal(float, float)                 # freie Stelle statt eines Geräts angeklickt
    umfuellen_wunsch = Signal(object, object, QPointF)
    ziel_gewaehlt = Signal(object)                       # Gerät oder None (abgebrochen)
    hinweis = Signal(str)
    fehler = Signal(str)
    takt = Signal(float)
    schlauch_abgelegt = Signal(object)                   # Gerät, an dem der Schlauch beginnt, oder None

    def __init__(self, eltern=None):
        super().__init__(eltern)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setMinimumSize(420, 320)
        self.setFocusPolicy(Qt.StrongFocus)
        self.labor = Labor()
        self.kam = Kamera()
        self.kam_ziel = None
        self.zeichner = None
        self.kaputt = False
        self.auswahl = None
        self.unter_maus = None
        self.modus = None                                 # None oder Text: Ziel für eine Aktion wählen
        self.modus_filter, self.modus_leer, self.modus_warum = None, False, None
        self.schlauch = None                              # ausgewählter Schlauch
        self._schlauch_maus = None
        self.gase_zeigen = True
        self.tempo, self.pause = 1.0, False
        self.licht, self.licht_ziel = 1.0, 1.0
        self.schilder = True
        self.qualitaet = "automatisch"
        self._auto = "niedrig" if grafik.zustand["software"] else "hoch"
        self.grund = ""                                   # Fehler beim Einrichten der 3D-Ansicht
        self._uhr = QElapsedTimer()
        self._uhr.start()
        self._druck = None
        self._zieh = None                                 # (Gerät, Versatz x, z)
        self._rast = None                                 # (Eltern, Platz)
        self._ueber = None
        self._abwurf = None                               # Gerät oder Stoff, der gerade hineingezogen wird
        self.fps = 60.0
        self._langsam = 0.0
        self.schrittzeit = 0.0
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)

    # ------------------------------------------------------------------ Takt
    def setze_labor(self, labor):
        self.labor = labor
        labor.gase_zeigen = self.gase_zeigen
        self.schlauch = self._schlauch_maus = None
        self.auswahl = self.unter_maus = self._zieh = self._rast = self._ueber = None
        if self.zeichner is not None:
            self.makeCurrent()
            self.zeichner.vergiss(set())
            self.doneCurrent()
        self.gewaehlt.emit(None)

    def _tick(self):
        if not self.isVisible():
            self._uhr.restart()
            return
        dt = self._uhr.restart() / 1000.0
        if dt > 0:
            self.fps += (1 / max(dt, 1e-3) - self.fps) * 0.05
        self._qualitaet_regeln(dt)
        rest = min(max(dt, 0.004), 0.4)                   # langsames Bild: mehrere kleine Schritte, damit die Laborzeit mitkommt
        dt = min(rest, 0.05)
        self.licht += (self.licht_ziel - self.licht) * min(1.0, dt * 3)
        if self.kam_ziel is not None:
            z, a, g, n = self.kam_ziel
            f = min(1.0, dt * 4)
            self.kam.ziel = self.kam.ziel + (z - self.kam.ziel) * f
            self.kam.abstand += (a - self.kam.abstand) * f
            self.kam.gier += (g - self.kam.gier) * f
            self.kam.nick += (n - self.kam.nick) * f
            if abs(a - self.kam.abstand) < 0.05 and np.abs(z - self.kam.ziel).max() < 0.02:
                self.kam_ziel = None
        if not self.pause:
            t = time.perf_counter()
            while rest > 1e-3:
                dt = min(rest, 0.05)
                rest -= dt
                self.labor.schritt(dt, self.tempo)
                self.takt.emit(dt)
            self.schrittzeit += ((time.perf_counter() - t) * 1000 - self.schrittzeit) * 0.05
        else:
            self.labor.lagen()
            self.takt.emit(0.0)
        self.update()

    def _qualitaet_regeln(self, dt):
        """Automatik: Läuft das Bild zu langsam, sinken Auflösung und Genauigkeit."""
        if self.qualitaet != "automatisch":
            return
        self._langsam = self._langsam + dt if self.fps < 24 else max(0.0, self._langsam - dt)
        if self._langsam > 4.0:
            self._langsam = 0.0
            self._auto = {"hoch": "mittel", "mittel": "niedrig"}.get(self._auto, "sparsam" if self.fps < 10 else self._auto)

    def schliessen(self):
        """Grafikspeicher freigeben, solange der OpenGL-Kontext noch lebt."""
        self._timer.stop()
        if self.zeichner is not None:
            self.makeCurrent()
            self.zeichner.ctx.finish()
            self.zeichner = None
            self.kaputt = True
            gc.collect()
            self.doneCurrent()

    def flug(self, kamera):
        """Kamera weich bewegen: (Ziel, Abstand, Drehung, Neigung)."""
        z, a, g, n = kamera
        g = g + 2 * math.pi * round((self.kam.gier - g) / (2 * math.pi))
        self.kam_ziel = (np.array(z, float), float(a), float(g), float(n))

    # ------------------------------------------------------------------ OpenGL
    def initializeGL(self):
        try:
            self.zeichner = Zeichner(QOpenGLContext.currentContext())
        except Exception as e:                            # zu alter Treiber oder ein Fehler beim Einrichten
            self.zeichner = None
            self.kaputt = True
            text = self.grund = f"{type(e).__name__}: {e}"
            QTimer.singleShot(0, lambda: self.fehler.emit(text))

    def paintGL(self):
        if self.zeichner is None:
            p = QPainter(self)
            p.fillRect(self.rect(), QColor(T.FELD))
            if not self.isVisible():
                p.end()
                return
            p.setPen(QColor(T.GEDAEMPFT))
            p.drawText(self.rect(), Qt.AlignCenter, "Keine 3D-Darstellung möglich")
            p.end()
            return
        z = self.zeichner
        q = self._auto if self.qualitaet == "automatisch" else self.qualitaet
        skal, z.schritte, samples = QUALITAET[q]
        r = self.devicePixelRatioF()
        w, h = max(int(self.width() * r), 1), max(int(self.height() * r), 1)
        z.skalierung = min(1.0, skal * (1.5 / r if r > 1.5 else 1.0))
        if samples != z.samples:
            z.samples, z.groesse = samples, (0, 0)
        z.hell = self.licht
        z.schlauch_wahl = self.schlauch
        z.zeichne(self.labor, self.kam, z.ctx.detect_framebuffer(self.defaultFramebufferObject()), w, h)
        z.ctx.enable_only(z.ctx.NOTHING)
        if self.labor.bild_nr % 120 == 0:
            z.vergiss({g.nr for g in self.labor.geraete} | {id(getattr(a, "q", None)) for a in self.labor.ablaeufe})
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        self._ueberlagern(p)
        p.end()

    # ------------------------------------------------------------------ Rechnen
    def bildpunkt(self, P):
        """Weltpunkt -> Fensterkoordinaten, oder None hinter der Kamera."""
        VP = self.zeichner.VP if self.zeichner is not None and hasattr(self.zeichner, "VP") else self.kam.matrizen(self.width() / max(self.height(), 1))[0]
        q = VP @ np.array([*P, 1.0])
        if q[3] < 0.1:
            return None
        return QPointF((q[0] / q[3] + 1) / 2 * self.width(), (1 - q[1] / q[3]) / 2 * self.height())

    def strahl(self, pos):
        VP, auge, *_ = self.kam.matrizen(self.width() / max(self.height(), 1))
        x, y = pos.x() / self.width() * 2 - 1, 1 - pos.y() / self.height() * 2
        q = np.linalg.inv(VP) @ np.array([x, y, 0.9, 1.0])
        d = q[:3] / q[3] - auge
        return auge, d / np.linalg.norm(d)

    def tischpunkt(self, pos, y=0.0):
        a, d = self.strahl(pos)
        if d[1] > -1e-3:
            return None
        t = (y - a[1]) / d[1]
        p = a + d * t
        return float(p[0]), float(p[2])

    def _freier_tisch(self, pos):
        """Tischpunkt unter der Maus oder None, wenn sie neben den Tisch zeigt."""
        p = self.tischpunkt(pos)
        return p if p is not None and abs(p[0]) < TISCH[0] and abs(p[1]) < TISCH[1] else None

    def treffer(self, pos, ohne=()):
        """Vorderstes Gerät unter dem Mauszeiger."""
        a, d = self.strahl(pos)
        best, tb = None, 1e9
        self._treffer_t = 1e9
        for g in self.labor.geraete:
            if g in ohne:
                continue
            for p, q, r in g.typ.treffer:
                A = (g.M @ np.array([*p, 1.0]))[:3]
                B = (g.M @ np.array([*q, 1.0]))[:3]
                u, w = B - A, A - a
                uu, ud, uw, dw = u @ u, u @ d, u @ w, d @ w
                n = uu - ud * ud
                s = float(np.clip((ud * dw - uw) / n, 0, 1)) if n > 1e-9 else 0.0
                t = s * ud + dw
                if t < 1:
                    continue
                dist = np.linalg.norm(A + u * s - a - d * t)
                rr = r + 0.15
                if dist < rr:
                    tt = t - math.sqrt(rr * rr - dist * dist) + (2.0 if g.typ.key in ("dreifuss", "heizplatte", "staender", "stativ") else 0.0)
                    if tt < tb:
                        best, tb = g, tt
        self._treffer_t = tb
        if best is None:                                  # Arm und Klemme des Stativs
            for g in self.labor.geraete:
                if g.typ.key == "stativ" and g not in ohne:
                    A = (g.M @ np.array([0, g.werte["hoehe"], 0, 1.0]))[:3]
                    p = self.bildpunkt(A)
                    if p is not None and (p - pos).manhattanLength() < 24:
                        return g
        return best

    def schlauch_treffer(self, pos):
        """Schlauch unter dem Mauszeiger, sofern kein Gerät davor steht. Nach treffer() aufrufen."""
        if self.zeichner is None or not hasattr(self.zeichner, "VP"):
            return None
        best, weit = None, 9.0
        for s in self.labor.schlaeuche:
            h = s.pfad(self.labor)[6]
            q = np.c_[h, np.ones(len(h))] @ self.zeichner.VP.T
            if (q[:, 3] < 0.1).any():
                continue
            X = np.c_[(q[:, 0] / q[:, 3] + 1) / 2 * self.width(), (1 - q[:, 1] / q[:, 3]) / 2 * self.height()]
            m = np.array([pos.x(), pos.y()])
            A, D = X[:-1], np.diff(X, axis=0)
            u = np.clip(((m - A) * D).sum(1) / np.maximum((D * D).sum(1), 1e-9), 0, 1)
            e = np.linalg.norm(A + D * u[:, None] - m, axis=1)
            i = int(np.argmin(e))
            if e[i] < weit and np.linalg.norm(h[i] - self.kam.auge()) < self._treffer_t + 0.5:
                best, weit = s, float(e[i])
        return best

    def _familie(self, g):
        aus = [g]
        for k in g.kinder:
            aus += self._familie(k)
        return aus

    def _rasten(self, pos, kandidaten, ohne=()):
        """Nächster passender Anschluss am Mauszeiger. Bei Platten, Ständern und Stativen reicht es, auf das Gerät zu zeigen."""
        best, weit = None, 1e9
        unter = self.treffer(pos, ohne)
        for e, i, P in kandidaten:
            q = self.bildpunkt(P)
            if q is None:
                continue
            d = math.hypot(q.x() - pos.x(), q.y() - pos.y())
            grenze = 44.0
            if e.typ.anschluesse[i].art in ("flaeche", "unten"):
                R = self.bildpunkt(P + np.array([4.5, 0, 0]))
                grenze = max(grenze, abs(R.x() - q.x()) if R is not None else 0)
            if e is unter and e.typ.anschluesse[i].art in ("flaeche", "unten", "klemme", "halter", "flamme"):
                grenze = 1e4
            if d < grenze and d < weit:
                best, weit = (e, i), d
        return best

    # ------------------------------------------------------------------ Maus
    def mousePressEvent(self, e):
        self.setFocus()
        pos = e.position()
        self._druck = (pos, e.button(), e.modifiers())
        self._bewegt = False
        self.kam_ziel = None
        if e.button() == Qt.LeftButton:
            g = self.treffer(pos)
            if self.modus is not None:
                if g is not None and (self.modus_filter is None or self.modus_filter(g)):
                    self.modus = None
                    self.ziel_gewaehlt.emit(g)
                elif g is None and self.modus_leer and self._freier_tisch(pos) is not None:
                    self.modus = None
                    self.leer_gewaehlt.emit(*self._freier_tisch(pos))
                elif g is not None:
                    self.hinweis.emit((self.modus_warum(g) if self.modus_warum is not None else "Dieses Gerät passt hier nicht") + ". Esc bricht ab.")
                self._druck = None
                return
            s = self.schlauch_treffer(pos)
            if s is not None:
                self.waehle_schlauch(s)
                self._druck = None
                return
            self.waehle(g)
            if g is not None and g.hand is None:
                x, z = self.tischpunkt(pos) or (0, 0)
                M = g.matrix()
                self._zieh = [g, float(M[0, 3]) - x, float(M[2, 3]) - z, pos]

    def waehle(self, g):
        if g is not self.auswahl or self.schlauch is not None:
            self.schlauch = None
            self.auswahl = g
            self.gewaehlt.emit(g)

    def waehle_schlauch(self, s):
        self.auswahl, self.schlauch = None, s
        self.gewaehlt.emit(None)

    def mouseMoveEvent(self, e):
        pos = e.position()
        if self._druck is None:
            alt, self.unter_maus = (self.unter_maus, self._schlauch_maus), self.treffer(pos)
            self._schlauch_maus = self.schlauch_treffer(pos) if self.labor.schlaeuche and not self.modus else None
            if self._schlauch_maus is not None:
                self.unter_maus = None
            if alt != (self.unter_maus, self._schlauch_maus) or self.modus:
                self.setCursor(Qt.PointingHandCursor if self.unter_maus is not None or self._schlauch_maus is not None else Qt.CrossCursor if self.modus else Qt.ArrowCursor)
            return
        p0, knopf, tasten = self._druck
        d = pos - p0
        if not self._bewegt and d.manhattanLength() < 5:
            return
        if knopf == Qt.LeftButton and self._zieh is not None:
            self._ziehen(pos)
            self._bewegt = True
            return
        self._bewegt = True
        if knopf == Qt.MiddleButton or (tasten & Qt.ShiftModifier):
            _VP, _a, r, o, _n = self.kam.matrizen(self.width() / max(self.height(), 1))
            f = self.kam.abstand * math.tan(self.kam.fov / 2) * 2 / self.height()
            self.kam.ziel = self.kam.ziel - r * d.x() * f + o * d.y() * f
            self.kam.ziel = np.clip(self.kam.ziel, [-60, 0, -40], [60, 60, 40])
        else:
            self.kam.gier -= d.x() * 0.006
            self.kam.nick = float(np.clip(self.kam.nick + d.y() * 0.005, 0.0, 1.45))
        self._druck = (pos, knopf, tasten)

    def _ziehen(self, pos):
        g, vx, vz, _p = self._zieh
        if not self._bewegt:
            self.vor_aenderung.emit()
            self._kand = self.labor.passende(g)
            self._war = (g.eltern, g.platz)
            if g.eltern is not None:
                M = g.M
                self.labor.loesen(g)
                g.x, g.z = float(M[0, 3]), float(M[2, 3])
                x, z = self.tischpunkt(pos) or (g.x, g.z)
                self._zieh[1] = self._zieh[2] = vx = vz = 0.0
                self._kand = self.labor.passende(g)
        self._rast = self._rasten(pos, self._kand, self._familie(g))
        self._ueber = None
        g.hand = None
        p = self.tischpunkt(pos)
        if p is not None:
            r = min(g.typ.radius, 8)
            g.x = float(np.clip(p[0] + vx, -TISCH[0] + r, TISCH[0] - r))
            g.z = float(np.clip(p[1] + vz, -TISCH[1] + r, TISCH[1] - r))
        if self._rast is not None:
            e, i = self._rast
            g.eltern, g.platz = e, i                      # nur zur Vorschau: noch nicht in e.kinder eingetragen
            g.hand = g.matrix()
            g.eltern, g.platz = None, -1
        elif g.inhalt is not None and g.inhalt.volumen() > 0.3:
            z = self.treffer(pos, self._familie(g))
            if z is not None and z.inhalt is not None:
                self._ueber = z

    def mouseReleaseEvent(self, e):
        if self._zieh is not None and self._bewegt:
            g = self._zieh[0]
            g.hand = None
            if self._rast is not None:
                self.labor.verbinden(g, *self._rast)
                self.hinweis.emit(f"{g.name} sitzt auf: {self._rast[0].name}")
            elif self._ueber is not None:
                z = self._ueber
                g.x, g.z = self.labor.freier_platz(g.typ, z.wurzel().x - 11, z.wurzel().z + 2)
                self.umfuellen_wunsch.emit(g, z, e.position())
            else:
                self._ausrichten(g)
            self.gewaehlt.emit(g)
        elif self._druck is not None and self._zieh is None and not self._bewegt and self._druck[1] == Qt.LeftButton:
            self.waehle(None)
        self._druck = self._zieh = self._rast = self._ueber = None
        self._bewegt = False

    def _ausrichten(self, g):
        """Unter Ausläufen und über Brennern rasten Gefäße genau ein."""
        l = self.labor
        l.lagen()
        if g.inhalt is not None:
            for q in l.geraete:
                if q.typ.hahn is None or q.eltern is None and q.typ.key != "vorstoss" or q in self._familie(g):
                    continue
                o = (q.M @ np.array([*q.typ.hahn, 1.0]))[:3]
                if math.hypot(o[0] - g.x, o[2] - g.z) < 3.6 and o[1] > g.typ.form.y1 * 0.8:
                    g.x, g.z = float(o[0]), float(o[2])
                    self.hinweis.emit(f"Unter {q.name} ausgerichtet")
                    return
        if g.typ.key in ("brenner", "heizplatte", "dreifuss"):
            for q in l.geraete:
                if q.inhalt is not None and q.eltern is not None and q.M[1, 3] > 6 and math.hypot(q.M[0, 3] - g.x, q.M[2, 3] - g.z) < 3.6:
                    g.x, g.z = float(q.M[0, 3]), float(q.M[2, 3])
                    return

    def wheelEvent(self, e):
        self.kam_ziel = None
        self.kam.abstand = float(np.clip(self.kam.abstand * 0.999 ** e.angleDelta().y(), 14, 210))

    def mouseDoubleClickEvent(self, e):
        g = self.treffer(e.position())
        if g is not None:
            self.nah_heran(g)
        self._druck = self._zieh = None

    def nah_heran(self, g):
        if g.typ.form is not None:
            m = (g.M @ np.array([0, (g.typ.form.y0 + g.typ.form.y1) / 2, 0, 1.0]))[:3]
            a = max(g.typ.form.y1 - g.typ.form.y0, g.typ.form.rmax * 2) * 2.6 + 6
        else:
            P = np.array([(g.M @ np.array([*q, 1.0]))[:3] for k in g.typ.treffer for q in k[:2]])
            m, a = P.mean(0), np.ptp(P, axis=0).max() * 2.0 + 24
        self.flug((m, float(np.clip(a, 20, 130)), self.kam.gier, float(np.clip(self.kam.nick, 0.08, 0.5))))

    # ------------------------------------------------------------------ Ziehen aus den Listen
    def dragEnterEvent(self, e):
        if e.mimeData().hasFormat(MIME):
            e.acceptProposedAction()
            self._abwurf = bytes(e.mimeData().data(MIME)).decode()
            self._geist = None

    def dragMoveEvent(self, e):
        art, key = self._abwurf.split(":", 1)
        pos = e.position()
        if art == "stoff":
            g = self.treffer(pos)
            sonst = "kolbenprober" if CHEMIKALIEN[key].art == "gas" else "magnesia"
            self._ueber = g if g is not None and (g.inhalt is not None or g.typ.key == sonst) else None
        elif key == "schlauch":
            g = self.treffer(pos)
            self._ueber = g if g is not None and leitung.anschluesse(self.labor, g) else None
        else:
            if self._geist is None:
                self._geist = self.labor.neu(key)
                self._kand = self.labor.passende(self._geist)
            g = self._geist
            self._rast = self._rasten(pos, self._kand, (g,))
            g.hand = None
            p = self.tischpunkt(pos)
            if p is not None:
                g.x, g.z = float(np.clip(p[0], -TISCH[0] + 4, TISCH[0] - 4)), float(np.clip(p[1], -TISCH[1] + 4, TISCH[1] - 4))
            if self._rast is not None:
                g.eltern, g.platz = self._rast
                g.hand = g.matrix()
                g.eltern, g.platz = None, -1
        e.acceptProposedAction()

    def dragLeaveEvent(self, _e):
        if getattr(self, "_geist", None) is not None:
            self.labor.entferne(self._geist)
        self._geist = self._abwurf = self._rast = self._ueber = None

    def dropEvent(self, e):
        art, key = self._abwurf.split(":", 1)
        if key == "schlauch":
            self.schlauch_abgelegt.emit(self._ueber)
        elif art == "stoff":
            if self._ueber is not None:
                self.waehle(self._ueber)
                self.stoff_abgelegt.emit(key, self._ueber, e.position())
            elif self.treffer(e.position()) is None and self._freier_tisch(e.position()) is not None:
                self.stoff_auf_tisch.emit(key, *self._freier_tisch(e.position()))
            else:
                self.hinweis.emit(f"{CHEMIKALIEN[key].name} bitte auf ein Gefäß oder eine freie Stelle ziehen")
        elif self._geist is not None:
            g = self._geist
            g.hand = None
            self.labor.geraete.remove(g)                  # Stand ohne das neue Gerät für „Rückgängig“
            self.vor_aenderung.emit()
            self.labor.geraete.append(g)
            if self._rast is not None:
                self.labor.verbinden(g, *self._rast)
            else:
                g.x, g.z = self.labor.freier_platz(g.typ, g.x, g.z) if self._im_weg(g) else (g.x, g.z)
                self._ausrichten(g)
            self.waehle(g)
        self._geist = self._abwurf = self._rast = self._ueber = None
        e.acceptProposedAction()
        self.setFocus()

    def _im_weg(self, g):
        return any(q is not g and q.eltern is None and math.hypot(q.x - g.x, q.z - g.z) < (q.typ.radius + g.typ.radius) * 0.92 for q in self.labor.geraete)

    # ------------------------------------------------------------------ Überlagerung
    def _kasten(self, g):
        """Rechteck um ein Gerät im Fenster."""
        P = []
        for t in g.typ.teile:
            a, b = t.netz.V.min(0), t.netz.V.max(0)
            M = g.M @ self.zeichner.knoten(g, t.knoten) if t.knoten else g.M
            for x in (a[0], b[0]):
                for y in (a[1], b[1]):
                    for z in (a[2], b[2]):
                        P.append((M @ np.array([x, y, z, 1.0]))[:3])
        q = np.c_[np.array(P), np.ones(len(P))] @ self.zeichner.VP.T
        if (q[:, 3] < 0.1).any():
            return None
        x, y = (q[:, 0] / q[:, 3] + 1) / 2 * self.width(), (1 - q[:, 1] / q[:, 3]) / 2 * self.height()
        return QRectF(QPointF(x.min(), y.min()), QPointF(x.max(), y.max()))

    def _schild(self, p, x, y, zeilen, farbe=T.LINIE2, mitte=True):
        fo = QFont(self.font())
        fo.setPointSizeF(8.2)
        fett = QFont(fo)
        fett.setBold(True)
        b = max(QFontMetrics(fett if i == 0 else fo).horizontalAdvance(z) for i, z in enumerate(zeilen)) + 16
        h = 15 * len(zeilen) + 8
        r = QRectF(x - (b / 2 if mitte else 0), y - h, b, h)
        r.moveLeft(min(max(r.left(), 12), self.width() - b - 12))
        r.moveTop(max(r.top(), 12))
        p.setPen(QPen(QColor(farbe), 1))
        p.setBrush(T.farbe(T.KARTE, 226))
        p.drawRoundedRect(r, 4, 4)
        for i, z in enumerate(zeilen):
            p.setFont(fett if i == 0 else fo)
            p.setPen(QColor(T.TEXT if i == 0 else T.GEDAEMPFT))
            p.drawText(QRectF(r.left() + 8, r.top() + 4 + 15 * i, b - 16, 15), Qt.AlignVCenter | (Qt.AlignHCenter if mitte else Qt.AlignLeft), z)

    def kurztext(self, g):
        """Name und Messwerte für das Schild."""
        z = [g.name]
        if g.inhalt is not None and (g.inhalt.volumen() > 0.2 or g.inhalt.masse() > 0.01):
            i = g.inhalt
            t = f"{T.zahl(i.volumen(), 1 if i.volumen() < 100 else 0)} ml · {T.zahl(i.t, 0)} °C" if i.volumen() > 0.2 else f"{T.zahl(i.masse(), 2)} g · {T.zahl(i.t, 0)} °C"
            if i.v_wasser() > 1:
                t += f" · pH {T.zahl(max(-1.0, min(15.0, i.ph())), 1)}"
            z.append(t)
            d = g.werte.get("druck", 0.0)
            if abs(d) > 0.02:
                z.append(f"{'Überdruck' if d > 0 else 'Unterdruck'} {T.zahl(abs(d) * 1.013, 2)} bar")
        elif g.typ.key == "kolbenprober":
            z.append(f"{T.zahl(sum(g.gas.values()), 0)} ml Gas")
        elif g.typ.key in ("thermometer", "waage", "heizplatte", "netzgeraet", "phmeter"):
            z.append(self.labor.anzeige(g))
        return z

    def _gase(self, p):
        """Formeln, die über Gasquellen aufsteigen, und die Gasmenge neben der Öffnung."""
        if not self.gase_zeigen:
            return
        fo = QFont(self.font())
        fo.setBold(True)
        fo.setPointSizeF(10.5)
        p.setFont(fo)
        for ort, _v, alter, leben, text, giftig in self.labor.gaszeichen:
            q = self.bildpunkt(ort)
            if q is None:
                continue
            a = int(235 * min(1.0, alter / 0.25) * min(1.0, (leben - alter) / 0.9))
            r = QRectF(q.x() - 40, q.y() - 10, 80, 20)
            for dx, dy in ((1, 1), (-1, 0), (0, -1)):
                p.setPen(T.farbe(T.FELD, a // 2))
                p.drawText(r.translated(dx, dy), Qt.AlignCenter, text)
            p.setPen(T.farbe(T.ROT if giftig else T.TEXT, a))
            p.drawText(r, Qt.AlignCenter, text)
        if not self.schilder:
            return
        for g in self.labor.geraete:
            if g.bild is None or not g.bild.abgabe or g is self.unter_maus:
                continue
            z = sorted(((r * 60, k) for k, r in g.bild.abgabe.items() if r * 60 >= 1.0), reverse=True)[:2]
            if not z:
                continue
            f = g.typ.form
            q = self.bildpunkt(g.mund() + self.zeichner_rechts() * (max(f.rand, 1.0) + 1.0) + np.array([0, -0.6, 0]))
            if q is not None:
                self._schild(p, q.x(), q.y(), [f"{GASE[k][1]} ↑ {T.zahl(r, 0)} ml/min" for r, k in z], T.ROT if any(k in GIFTIG for _r, k in z) else T.TEAL, mitte=False)

    def zeichner_rechts(self):
        return np.array([math.cos(self.kam.gier), 0.0, -math.sin(self.kam.gier)])

    def _ueberlagern(self, p):
        W, H = self.width(), self.height()
        T.hud_ecken(p, QRectF(9, 9, W - 18, H - 18))
        if self.schilder:
            for g in self.labor.geraete:
                if g.typ.key == "thermometer" and g.eltern is not None and g is not self.unter_maus:
                    q = self.bildpunkt((g.M @ np.array([0, 20.6, 0, 1.0]))[:3])
                    if q is not None:
                        self._schild(p, q.x(), q.y(), [self.labor.anzeige(g)], T.AMBER)
        self._gase(p)
        if self._schlauch_maus is not None and self._druck is None and self.schilder and self._schlauch_maus in self.labor.schlaeuche:
            s = self._schlauch_maus
            h = s.pfad(self.labor)[6]
            q = self.bildpunkt(h[len(h) // 2])
            if q is not None:
                self._schild(p, q.x(), q.y() - 12, ["Schlauch", s.status(self.labor)])
        if self.auswahl is not None and self.auswahl in self.labor.geraete:
            r = self._kasten(self.auswahl)
            if r is not None:
                T.hud_ecken(p, r.adjusted(-7, -7, 7, 7), min(12, r.width() / 3), T.AMBER, 1.8)
        for g, f in ((self._ueber, T.TEAL), (self.unter_maus if self.modus else None, T.TEAL)):
            if g is not None and g in self.labor.geraete:
                r = self._kasten(g)
                if r is not None:
                    p.setPen(QPen(QColor(f), 2, Qt.DashLine))
                    p.setBrush(T.farbe(f, 26))
                    p.drawRoundedRect(r.adjusted(-6, -6, 6, 6), 6, 6)
                    if self._zieh is not None:
                        self._schild(p, r.center().x(), r.top() - 12, ["Loslassen zum Umfüllen"], f)
                    elif self._abwurf:
                        self._schild(p, r.center().x(), r.top() - 12, ["Schlauch beginnt hier" if self._abwurf == "geraet:schlauch" else f"{CHEMIKALIEN[self._abwurf.split(':')[1]].name} in {g.name}"], f)
        if (self._zieh is not None and self._bewegt) or (self._abwurf or "").startswith("geraet"):
            for e, i, P in getattr(self, "_kand", ()):    # freie Anschlüsse zeigen
                q = self.bildpunkt(P)
                if q is None:
                    continue
                an = self._rast == (e, i)
                p.setPen(QPen(QColor(T.AMBER if an else T.TEAL), 2.4 if an else 1.4))
                p.setBrush(T.farbe(T.AMBER if an else T.TEAL, 90 if an else 30))
                p.drawEllipse(q, 9 if an else 6, 9 if an else 6)
                if an:
                    self._schild(p, q.x(), q.y() - 16, [e.typ.anschluesse[i].name + " · " + e.name], T.AMBER)
        elif self.unter_maus is not None and self._druck is None and self.unter_maus in self.labor.geraete and self.schilder:
            r = self._kasten(self.unter_maus)
            if r is not None:
                self._schild(p, r.center().x(), r.top() - 10, self.kurztext(self.unter_maus))
        if self.modus:
            self._schild(p, W / 2, 48, [self.modus, "Esc bricht ab"], T.TEAL)
        gift, feuer, gesperrt = self.labor.gefahren()
        y = 52 + (46 if self.modus else 0)
        if gift or feuer:
            z = ["⚠ " + " · ".join((["Feuer"] if feuer else []) + (["Giftiges Gas"] if gift else []))]
            if gift:
                z.append(", ".join(f"{GASE[k][0]} ({GASE[k][1]})" for k in gift))
            self._schild(p, W / 2, y, z, T.ROT)
            y += 15 * len(z) + 16
        if gesperrt:
            self._schild(p, W / 2, y, ["⚠ Reaktion gesperrt", *gesperrt[:3]], T.ROT)
        if not self.labor.geraete and not self._abwurf:
            fo = QFont(self.font())
            fo.setPointSizeF(12)
            p.setFont(fo)
            p.setPen(QColor(T.TEXT))
            p.drawText(QRectF(0, H * 0.40, W, 26), Qt.AlignCenter, "Der Labortisch ist leer")
            fo.setPointSizeF(9.5)
            p.setFont(fo)
            p.setPen(QColor(T.GEDAEMPFT))
            p.drawText(QRectF(0, H * 0.40 + 28, W, 22), Qt.AlignCenter, "Links einen Versuch aufbauen oder Glasgeräte hierher ziehen")
        if self.pause:
            self._schild(p, W / 2, H - 22, ["Pause"], T.AMBER)


__all__ = ["Ansicht3D", "oberflaechenformat", "TYPEN"]
