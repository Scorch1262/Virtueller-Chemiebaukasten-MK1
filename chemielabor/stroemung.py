"""Kleine 3D-Strömungsrechnung je Gefäß: Schlieren beim Eingießen, Wärmeströmung, Rührwirbel, aufsteigende Blasen.

Gitter im Gefäß (x, z waagerecht, y vom Boden bis zur Oberfläche). Je Zelle: Absorption r, g, b, Trübung, Dichteunterschied und
Geschwindigkeit. Verfahren: rückwärts verfolgte Advektion und Druckausgleich (Stam, „Stable Fluids“)."""
from __future__ import annotations

import math

import numpy as np


class Stroemung:
    def __init__(self, form):
        self.form = form
        self.R = form.rmax
        self.nx, self.ny = (18, 26) if form.rmax > 2.0 else (10, 30)   # schmale Gefäße brauchen weniger Zellen
        self.hoch = 0.0                                   # Füllhöhe, für die die Maske gilt
        self.A = np.zeros((self.ny * self.nx * self.nx, 8), np.float32)  # r g b trüb rho vx vy vz
        self.farbe = np.zeros(3, np.float32)
        self.ruhig = True
        self.neu = True                                   # Textur muss neu hochgeladen werden
        self._still = 0.0
        g = (np.arange(self.nx) + 0.5) / self.nx * 2 - 1
        h = (np.arange(self.ny) + 0.5) / self.ny
        self.gy, self.gz, self.gx = (a.ravel().astype(np.float32) for a in np.meshgrid(h, g, g, indexing="ij"))
        self.iy, self.iz, self.ix = (a.ravel().astype(np.float32) for a in np.meshgrid(np.arange(self.ny), np.arange(self.nx), np.arange(self.nx), indexing="ij"))
        self.maske = np.ones(len(self.gx), bool)
        self.nah = np.arange(len(self.gx))
        self.gew = np.ones(self.ny, np.float32) / self.ny
        self.zufall = np.random.default_rng(3)
        self.zeit = 0.0

    def _raster(self, pegel):
        """Maske für die aktuelle Füllhöhe."""
        self.hoch = pegel
        H = max(pegel - self.form.y0, 0.05)
        self.H, self.dy, self.dx = H, H / self.ny, 2 * self.R / self.nx
        r = np.hypot(self.gx, self.gz) * self.R
        ry = self.form.radius(self.form.y0 + self.gy * H)
        self.maske = r < np.maximum(ry, self.dx * 0.8)
        # Zellen außerhalb zeigen den nächsten Punkt innen, sonst wird der Rand dunkel
        f = np.minimum(1.0, np.maximum(ry - 0.55 * self.dx, 0.3 * self.dx) / np.maximum(r, 1e-6))
        jx = np.clip(((self.gx * f + 1) / 2 * self.nx).astype(int), 0, self.nx - 1)
        jz = np.clip(((self.gz * f + 1) / 2 * self.nx).astype(int), 0, self.nx - 1)
        self.nah = np.where(self.maske, np.arange(len(r)), (self.iy.astype(int) * self.nx + jz) * self.nx + jx)
        M = self.maske.reshape(self.ny, self.nx, self.nx)
        self.M = M
        P = np.zeros((self.ny + 2, self.nx + 2, self.nx + 2), bool)
        P[1:-1, 1:-1, 1:-1] = M
        self.nb = [P[1:-1, 1:-1, 2:], P[1:-1, 1:-1, :-2], P[1:-1, 2:, 1:-1], P[1:-1, :-2, 1:-1], P[2:, 1:-1, 1:-1], P[:-2, 1:-1, 1:-1]]
        self.nb = [n & M for n in self.nb]
        self.zahl = np.maximum(sum(n.astype(np.float32) for n in self.nb), 1.0)

    def pegel(self, y):
        if abs(y - self.hoch) > 0.02 * max(self.hoch - self.form.y0, 0.5):
            self._raster(y)

    def fuellen(self, farbe, schwebe=0.0):
        self.A[:] = 0
        self.A[:, :3] = farbe
        self.A[:, 3] = schwebe
        self.farbe[:] = farbe
        self.neu = True

    def zufluss(self, ort, farbe, trueb, staerke, tempo, dichte=0.02, radius=None, y=None):
        """Eingießen an ort (x, z im Gefäß). staerke 0..1: wie stark die Zellen die neue Farbe annehmen."""
        self.wecke()
        r0 = radius or self.R * 0.16
        yy = 1.0 - 1.6 / self.ny if y is None else np.clip((y - self.form.y0) / self.H, 0.02, 0.98)
        d2 = ((self.gx * self.R - ort[0]) ** 2 + (self.gz * self.R - ort[1]) ** 2) / r0 ** 2 + ((self.gy - yy) * self.H / max(r0 * 1.3, self.dy * 1.2)) ** 2
        w = np.exp(-d2) * self.maske
        k = np.nonzero(w > 0.02)[0]
        if not len(k):
            return
        q = (w[k] * staerke).astype(np.float32)[:, None]
        A = self.A
        A[k, :3] += (np.asarray(farbe, np.float32) - A[k, :3]) * q
        A[k, 3] += (max(trueb, A[k, 3].mean()) - A[k, 3]) * q[:, 0]
        A[k, 4] += (dichte - A[k, 4]) * q[:, 0]
        A[k, 6] += (tempo - A[k, 6]) * np.minimum(q[:, 0] * 1.5, 1)
        z = self.zufall.normal(0, abs(tempo) * 0.25, (len(k), 2)).astype(np.float32)
        A[k, 5] += z[:, 0] * q[:, 0]
        A[k, 7] += z[:, 1] * q[:, 0]

    def wecke(self):
        self.ruhig = False
        self._still = 0.0

    def anstossen(self, vx, vz, dt):
        """Schwappen: waagerechter Stoß auf die ganze Füllung, oben stärker."""
        self.wecke()
        f = (self.gy - 0.45).astype(np.float32)
        self.A[:, 5] += vx * f * dt
        self.A[:, 7] += vz * f * dt

    def blasen(self, orte, kraft, dt):
        """Aufsteigende Blasen (n×3, Gefäßkoordinaten) reißen Flüssigkeit mit."""
        if not len(orte):
            return
        self.wecke()
        i = np.clip(((orte[:, 0] / self.R + 1) / 2 * self.nx).astype(int), 0, self.nx - 1)
        k = np.clip(((orte[:, 2] / self.R + 1) / 2 * self.nx).astype(int), 0, self.nx - 1)
        j = np.clip(((orte[:, 1] - self.form.y0) / self.H * self.ny).astype(int), 0, self.ny - 1)
        np.add.at(self.A[:, 6], (j * self.nx + k) * self.nx + i, np.float32(kraft * dt))
        np.clip(self.A[:, 6], -45, 26, out=self.A[:, 6])

    def _adv(self, dt):
        A = self.A
        px = np.clip(self.ix - A[:, 5] * dt / self.dx, 0, self.nx - 1.001)
        pz = np.clip(self.iz - A[:, 7] * dt / self.dx, 0, self.nx - 1.001)
        py = np.clip(self.iy - A[:, 6] * dt / self.dy, 0, self.ny - 1.001)
        x0, y0, z0 = px.astype(np.int32), py.astype(np.int32), pz.astype(np.int32)
        fx, fy, fz = (px - x0)[:, None], (py - y0)[:, None], (pz - z0)[:, None]
        b = (y0 * self.nx + z0) * self.nx + x0
        a00 = A[b] * (1 - fx) + A[b + 1] * fx
        a01 = A[b + self.nx] * (1 - fx) + A[b + self.nx + 1] * fx
        b = b + self.nx * self.nx
        a10 = A[b] * (1 - fx) + A[b + 1] * fx
        a11 = A[b + self.nx] * (1 - fx) + A[b + self.nx + 1] * fx
        self.A = (a00 * (1 - fz) + a01 * fz) * (1 - fy) + (a10 * (1 - fz) + a11 * fz) * fy

    def _druck(self, n=12):
        A, M = self.A, self.M
        S = (self.ny, self.nx, self.nx)
        A[~self.maske, 5:8] = 0
        vx, vy, vz = (A[:, i].reshape(S) for i in (5, 6, 7))
        # Spiegelnde Wände: Geschwindigkeit in Festkörper ist 0
        div = np.zeros(S, np.float32)
        div[:, :, 1:-1] += (vx[:, :, 2:] - vx[:, :, :-2]) / (2 * self.dx)
        div[:, 1:-1, :] += (vz[:, 2:, :] - vz[:, :-2, :]) / (2 * self.dx)
        div[1:-1] += (vy[2:] - vy[:-2]) / (2 * self.dy)
        div[0] += vy[1] / (2 * self.dy)
        div[-1] -= vy[-2] / (2 * self.dy)
        div *= M
        ax, ay = 1 / self.dx ** 2, 1 / self.dy ** 2
        nenner = np.maximum(ax * sum(k.astype(np.float32) for k in self.nb[:4]) + ay * sum(k.astype(np.float32) for k in self.nb[4:]), 1e-6)
        p = np.zeros((self.ny + 2, self.nx + 2, self.nx + 2), np.float32)
        innen = (slice(1, -1),) * 3
        nb = [k.astype(np.float32) for k in self.nb]
        for _ in range(n):
            s = (p[1:-1, 1:-1, 2:] * nb[0] + p[1:-1, 1:-1, :-2] * nb[1] + p[1:-1, 2:, 1:-1] * nb[2] + p[1:-1, :-2, 1:-1] * nb[3]) * ax \
                + (p[2:, 1:-1, 1:-1] * nb[4] + p[:-2, 1:-1, 1:-1] * nb[5]) * ay
            p[innen] = (s - div) / nenner
        q = p[innen]

        def diff(plus, minus, a, b, h):
            return (np.where(plus, a, q) - np.where(minus, b, q)) / (2 * h)
        vx -= diff(self.nb[0], self.nb[1], p[1:-1, 1:-1, 2:], p[1:-1, 1:-1, :-2], self.dx)
        vz -= diff(self.nb[2], self.nb[3], p[1:-1, 2:, 1:-1], p[1:-1, :-2, 1:-1], self.dx)
        vy -= diff(self.nb[4], self.nb[5], p[2:, 1:-1, 1:-1], p[:-2, 1:-1, 1:-1], self.dy)
        vy[-1] = np.minimum(vy[-1], 0)
        vy[0] = np.maximum(vy[0], 0)

    def schritt(self, dt, pegel, farbe, schwebe, ruehren=0.0, waerme=0.0, sinkt=20.0, mischrate=0.0, gleichmaessig=None):
        """farbe: Absorption laut Chemie. gleichmaessig: Farbänderung durch Reaktion im ganzen Gefäß."""
        self.pegel(pegel)
        self.zeit += dt
        farbe = np.asarray(farbe, np.float32)
        A = self.A
        if gleichmaessig is not None and np.abs(gleichmaessig).max() > 1e-7:
            A[:, :3] = np.maximum(A[:, :3] + np.asarray(gleichmaessig, np.float32), 0)
            self.neu = True
        if ruehren > 0.01 or waerme > 0.02:
            self.wecke()
        abw = np.abs(A[:, :3] - farbe).max() if len(A) else 0
        if self.ruhig:
            if abw > 1e-4 or abs(A[:, 3].mean() - schwebe) > 0.004:
                f = min(1.0, dt * (0.5 + mischrate))
                A[:, :3] += (farbe - A[:, :3]) * f
                self._trueb(dt, schwebe, sinkt, 0)
                self.neu = True
            return
        # Kräfte
        A[:, 6] -= A[:, 4] * 900 * dt                     # schwere Schlieren sinken
        A[:, 4] *= math.exp(-dt * 0.5)
        if waerme > 0.02:                                 # erwärmte Flüssigkeit steigt in der Mitte auf
            unten = self.gy < 0.22
            r2 = self.gx ** 2 + self.gz ** 2
            t = self.zeit
            puls = 0.6 + 0.6 * np.sin(self.gx * 5 + t * 1.7) * np.sin(self.gz * 5 - t * 1.3)
            A[:, 4] -= (np.exp(-r2 * 3.5) * unten * waerme * 0.10 * dt * puls).astype(np.float32)
        if ruehren > 0.01:
            r = np.hypot(self.gx, self.gz) + 1e-6
            om = ruehren * 26 * self.R * 0.45
            prof = r * np.exp(-(r * 1.35) ** 2) * 2.4
            unten = 0.55 + 0.45 * np.exp(-self.gy * 2.5)
            f = min(1.0, dt * 5)
            A[:, 5] += ((-self.gz / r * prof * om * unten) - A[:, 5]) * f
            A[:, 7] += ((self.gx / r * prof * om * unten) - A[:, 7]) * f
            A[:, 6] += (ruehren * 9 * np.where(r < 0.45, -1.0, 0.8) * np.sin(np.pi * self.gy)) * f
        v = math.exp(-dt * 0.28)
        A[:, 5:8] *= v
        np.clip(A[:, 5:8], -60, 60, out=A[:, 5:8])
        self._druck()
        self._adv(dt)
        A = self.A
        aussen = ~self.maske
        A[aussen] = A[self.nah[aussen]]
        A[aussen, 5:8] = 0
        tempo = float(np.abs(A[self.maske, 5:8]).mean()) if self.maske.any() else 0.0
        rate = 0.035 + 0.05 * tempo + 1.2 * ruehren + mischrate
        A[:, :3] += (farbe - A[:, :3]) * min(1.0, dt * rate)
        self._trueb(dt, schwebe, sinkt, 0.05 * tempo + 2 * ruehren)
        self.neu = True
        if tempo < 0.12 and abw < 0.01 * max(1.0, float(farbe.max())):
            self._still += dt
            if self._still > 1.0:
                self.ruhig = True
                A[:, 4:8] = 0
        else:
            self._still = 0.0

    def _trueb(self, dt, schwebe, sinkt, misch):
        """Schwebstoffe sinken, oben wird es zuerst klar. Der Mittelwert folgt der Chemie."""
        q = self.A[:, 3].reshape(self.ny, -1)
        c = min(0.9, dt * self.ny / max(sinkt, 0.5) * 0.8)
        q[:-1] += c * (q[1:] - q[:-1])
        q[-1] *= 1 - c
        m = float(q.mean())
        if misch > 0:
            q += (m - q) * min(1.0, misch * dt)
        if m < 1e-5:
            q += schwebe
        else:
            q *= min(max(schwebe / m, 0.0), 1.0 + 6 * dt) if schwebe > m else max(schwebe / m, 1 - 6 * dt)
            if schwebe > m * 1.02:
                q += (schwebe - m) * min(1.0, dt * 1.5)
        np.clip(q, 0, 4, out=q)

    def textur(self):
        """RGBA-Feld (y, z, x) als float16 für die Grafikkarte."""
        self.neu = False
        return self.A[:, :4].astype(np.float16).tobytes()
