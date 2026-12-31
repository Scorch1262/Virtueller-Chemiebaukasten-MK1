"""Dreiecksnetze: Drehkörper, Rohre, Quader, Steine. Einheit cm, y zeigt nach oben."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class Netz:
    V: np.ndarray                         # Punkte
    N: np.ndarray                         # Normalen
    F: np.ndarray                         # Dreiecke
    U: np.ndarray = None                  # Texturkoordinaten

    def bewegt(self, M):
        R = M[:3, :3]
        N = self.N @ np.linalg.inv(R)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        return Netz(self.V @ R.T + M[:3, 3], N, self.F, self.U)


def vereint(netze):
    v, n, f, o = [], [], [], 0
    for m in netze:
        v.append(m.V)
        n.append(m.N)
        f.append(m.F + o)
        o += len(m.V)
    return Netz(np.concatenate(v), np.concatenate(n), np.concatenate(f))


# ---------------------------------------------------------------------- Matrizen
def verschiebe(x, y=None, z=None):
    M = np.eye(4)
    M[:3, 3] = x if y is None else (x, y, z)
    return M


def drehe(achse, winkel):
    """Drehung um 'x', 'y', 'z' oder einen Vektor, Winkel in Bogenmaß."""
    a = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[achse] if isinstance(achse, str) else achse
    a = np.asarray(a, float) / np.linalg.norm(a)
    c, s = math.cos(winkel), math.sin(winkel)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    M = np.eye(4)
    M[:3, :3] = np.eye(3) * c + s * K + (1 - c) * np.outer(a, a)
    return M


def skaliere(x, y=None, z=None):
    return np.diag([x, x if y is None else y, x if z is None else z, 1.0])


def richte_y(p, d):
    """Matrix mit Ursprung p, deren y-Achse in Richtung d zeigt."""
    y = np.asarray(d, float) / np.linalg.norm(d)
    h = np.array([0, 0, 1.0]) if abs(y[2]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(y, h)
    x /= np.linalg.norm(x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, np.cross(x, y), p
    return M


# ---------------------------------------------------------------------- Drehkörper
def runden(punkte):
    """Profil aus (r, y) oder (r, y, Rundungsradius): Ecken mit Rundung werden zu Bögen."""
    p = [tuple(q) + (0,) * (3 - len(q)) for q in punkte]
    aus = []
    for i, (r, y, rad) in enumerate(p):
        if rad <= 0 or i in (0, len(p) - 1):
            aus.append((r, y))
            continue
        a, m, b = np.array(p[i - 1][:2]), np.array([r, y]), np.array(p[i + 1][:2])
        da, db = a - m, b - m
        la, lb = np.linalg.norm(da), np.linalg.norm(db)
        t = min(rad, la * 0.49 if i > 1 else la * 0.98, lb * 0.49 if i < len(p) - 2 else lb * 0.98)
        s, e = m + da / la * t, m + db / lb * t
        for k in np.linspace(0, 1, 9):
            aus.append(tuple((1 - k) ** 2 * s + 2 * k * (1 - k) * m + k * k * e))
    return aus


def drehkoerper(profil, n=56, kante=38.0):
    """Dreht ein Profil (r, y) um die y-Achse. Die Normalen zeigen beim Durchlaufen des Profils nach rechts (außen,
    wenn das Profil von unten nach oben läuft). Knicke über 'kante' Grad bleiben scharf."""
    p = np.array([q[:2] for q in profil], float)
    p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-6]]
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    sn = np.c_[d[:, 1], -d[:, 0]]                         # Normale je Abschnitt in (r, y)
    ringe, paare = [], []                                 # (r, y, nr, ny), Verbindungen
    k0 = math.cos(math.radians(kante))
    for i in range(len(p)):
        if i == 0 or i == len(p) - 1:
            ringe.append((*p[i], *sn[0 if i == 0 else -1]))
        elif sn[i - 1] @ sn[i] > k0:
            m = sn[i - 1] + sn[i]
            ringe.append((*p[i], *(m / np.linalg.norm(m))))
        else:
            ringe.append((*p[i], *sn[i - 1]))
            ringe.append((*p[i], *sn[i]))
            paare.append(len(ringe) - 2)                  # keine Fläche zwischen den beiden Ringen
    R = np.array(ringe)
    w = np.linspace(0, 2 * math.pi, n + 1)
    c, s = np.cos(w), np.sin(w)
    V = np.stack([R[:, 0:1] * c, np.repeat(R[:, 1:2], n + 1, 1), R[:, 0:1] * s], -1).reshape(-1, 3)
    N = np.stack([R[:, 2:3] * c, np.repeat(R[:, 3:4], n + 1, 1), R[:, 2:3] * s], -1).reshape(-1, 3)
    F = []
    j = np.arange(n)
    for i in range(len(R) - 1):
        if i in paare:
            continue
        a, b = i * (n + 1) + j, (i + 1) * (n + 1) + j
        if R[i, 0] > 1e-6:
            F.append(np.c_[a, b, a + 1])
        if R[i + 1, 0] > 1e-6:
            F.append(np.c_[a + 1, b, b + 1])
    U = np.stack([np.repeat((w / (2 * math.pi))[None], len(R), 0), np.repeat(R[:, 1:2], n + 1, 1)], -1).reshape(-1, 2)
    return Netz(V.astype(np.float32), N.astype(np.float32), np.concatenate(F).astype(np.uint32), U.astype(np.float32))


def zylinder(r, y0, y1, n=40, r1=None, fase=0.0):
    r1 = r if r1 is None else r1
    f = min(fase, abs(y1 - y0) * 0.45, r * 0.45)
    if f > 0:
        return drehkoerper([(0, y0), (r - f, y0), (r, y0 + f), (r1, y1 - f), (r1 - f, y1), (0, y1)], n, 50)
    return drehkoerper([(0, y0), (r, y0), (r1, y1), (0, y1)], n)


def ring(r_innen, r_aussen, y0, y1, n=48):
    return drehkoerper([(r_innen, y0), (r_aussen, y0), (r_aussen, y1), (r_innen, y1), (r_innen, y0)], n)


def torus(R, r, n=48, m=12):
    w = np.linspace(-math.pi, math.pi, m + 1)
    return drehkoerper([(R + r * math.cos(a), r * math.sin(a)) for a in w], n, 80)


def kugel(r=1.0, n=24, m=14):
    w = np.linspace(-math.pi / 2, math.pi / 2, m + 1)
    return drehkoerper([(max(r * math.cos(a), 0), r * math.sin(a)) for a in w], n, 80)


def quader(b, h, t, r=0.25, n=4):
    """Quader mit gerundeten Kanten, Mitte im Ursprung, h ist die Höhe."""
    hb = np.array([b, h, t]) / 2
    r = min(r, hb.min() * 0.98)
    V, N, F, o = [], [], [], 0
    s = np.linspace(-1, 1, 2 * n + 2)                     # je Richtung: Rundung, Fläche, Rundung
    g = np.where(s < 0, -1.0, 1.0)
    w = np.clip(np.tan((np.abs(s) * (n + 0.5) - 0.5) / n * math.pi / 4), 0, 1)
    for achse in range(3):
        for vz in (-1, 1):
            u, v = (achse + 1) % 3, (achse + 2) % 3
            A, B = np.meshgrid(np.arange(len(s)), np.arange(len(s)), indexing="ij")
            P = np.zeros((*A.shape, 3))
            D = np.zeros((*A.shape, 3))
            D[..., achse] = vz
            D[..., u] = g[A] * w[A]
            D[..., v] = g[B] * w[B]
            D /= np.linalg.norm(D, axis=-1, keepdims=True)
            P[..., achse] = vz * (hb[achse] - r)
            P[..., u] = g[A] * (hb[u] - r)
            P[..., v] = g[B] * (hb[v] - r)
            P += D * r
            m = len(s)
            i = (np.arange(m - 1)[:, None] * m + np.arange(m - 1)).ravel()
            f = np.r_[np.c_[i, i + m, i + 1], np.c_[i + 1, i + m, i + m + 1]]
            if vz < 0:
                f = f[:, ::-1]
            V.append(P.reshape(-1, 3))
            N.append(D.reshape(-1, 3))
            F.append(f + o)
            o += m * m
    return Netz(np.concatenate(V).astype(np.float32), np.concatenate(N).astype(np.float32), np.concatenate(F).astype(np.uint32))


# ---------------------------------------------------------------------- Rohre entlang einer Kurve
def kurve(punkte, n=40):
    """Glatte Catmull-Rom-Kurve durch die Punkte."""
    p = np.asarray(punkte, float)
    if len(p) < 3:
        return p[0] + (p[-1] - p[0]) * np.linspace(0, 1, 2)[:, None]
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    aus = []
    je = max(2, n // (len(p) - 1))
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, je, endpoint=False)[:, None]
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        aus.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(aus + [p[-1:]])


def rohr(pfad, radius, n=14, deckel=True):
    """Rohr mit Radius (Zahl oder Feld je Punkt) entlang eines Pfads."""
    P = np.asarray(pfad, float)
    r = np.broadcast_to(np.asarray(radius, float), (len(P),))
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    h = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0])
    X = np.zeros_like(P)
    x = np.cross(T[0], h)
    x /= np.linalg.norm(x)
    for i in range(len(P)):
        x = x - T[i] * (x @ T[i])
        x /= max(np.linalg.norm(x), 1e-9)
        X[i] = x
    Y = np.cross(T, X)
    w = np.linspace(0, 2 * math.pi, n + 1)
    D = X[:, None] * np.cos(w)[None, :, None] + Y[:, None] * np.sin(w)[None, :, None]
    V = (P[:, None] + D * r[:, None, None]).reshape(-1, 3)
    N = D.reshape(-1, 3)
    j = np.arange(n)
    F = []
    for i in range(len(P) - 1):
        a, b = i * (n + 1) + j, (i + 1) * (n + 1) + j
        F += [np.c_[a, a + 1, b], np.c_[a + 1, b + 1, b]]
    if deckel:
        for i, vz in ((0, -1), (len(P) - 1, 1)):
            o = len(V)
            V = np.vstack([V, P[i:i + 1], P[i] + D[i] * r[i]])
            N = np.vstack([N, np.repeat((T[i] * vz)[None], n + 2, 0)])
            f = np.c_[np.full(n, o), o + 1 + j, o + 2 + j]
            F.append(f if vz > 0 else f[:, ::-1])
    return Netz(V.astype(np.float32), N.astype(np.float32), np.concatenate(F).astype(np.uint32))


# ---------------------------------------------------------------------- Steine, Kristalle
def _ikosaeder(stufen=2):
    t = (1 + 5 ** 0.5) / 2
    V = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1),
                  (-t, 0, -1), (-t, 0, 1)], float)
    F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
                  (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    V /= np.linalg.norm(V, axis=1, keepdims=True)
    for _ in range(stufen):
        K = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1)
        K, inv = np.unique(K, axis=0, return_inverse=True)
        inv = inv.ravel()
        m = V[K].mean(1)
        m /= np.linalg.norm(m, axis=1, keepdims=True)
        a, b, c = np.split(inv + len(V), 3)
        V = np.vstack([V, m])
        F = np.r_[np.c_[F[:, 0], a, c], np.c_[F[:, 1], b, a], np.c_[F[:, 2], c, b], np.c_[a, b, c]]
    return V, F


def flach(V, F):
    """Netz mit ebenen Facetten."""
    P = V[F]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return Netz(P.reshape(-1, 3).astype(np.float32), np.repeat(n, 3, 0).astype(np.float32),
                np.arange(len(F) * 3, dtype=np.uint32).reshape(-1, 3))


def glatt(V, F):
    P = V[F]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    N = np.zeros_like(V)
    for i in range(3):
        np.add.at(N, F[:, i], n)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    return Netz(V.astype(np.float32), N.astype(np.float32), F.astype(np.uint32))


def stein(saat=0, rau=0.28, eckig=True):
    """Unregelmäßiger Brocken mit etwa Radius 1."""
    z = np.random.default_rng(saat)
    V, F = _ikosaeder(2)
    for _ in range(7 if eckig else 0):                    # Ebenen abschneiden
        d = z.normal(size=3)
        d /= np.linalg.norm(d)
        h = z.uniform(0.62, 0.85)
        s = V @ d
        V = V - np.outer(np.maximum(s - h, 0), d)
    A = z.normal(size=(5, 3)) * 1.6
    V = V * (1 + rau * 0.5 * np.sin(V @ A.T + z.uniform(0, 6, 5)).mean(1))[:, None]
    V = V * z.uniform(0.75, 1.15, 3)
    return flach(V, F) if eckig else glatt(V, F)


def kristall(saat=0):
    """Schräges Prisma mit Spitzen, wie Kupfersulfat."""
    z = np.random.default_rng(saat)
    n = 6
    w = np.linspace(0, 2 * math.pi, n, endpoint=False) + z.uniform(-0.15, 0.15, n)
    r = z.uniform(0.6, 0.95, n)
    u = np.c_[r * np.cos(w), np.full(n, -0.5) + z.uniform(-.12, .12, n), 0.7 * r * np.sin(w)]
    o = u + np.array([0.25, 1.0, 0.1])
    V = np.vstack([u, o, u.mean(0) - [0, 0.25, 0], o.mean(0) + [0, 0.25, 0]])
    F = []
    for i in range(n):
        k = (i + 1) % n
        F += [(i, i + n, k), (k, i + n, k + n), (2 * n, i, k), (2 * n + 1, k + n, i + n)]
    return flach(V, np.array(F))


def band(windungen=2.2, saat=0):
    """Gewelltes Metallband, etwa 2 cm lang."""
    t = np.linspace(0, 1, 60)
    w = t * 2 * math.pi * windungen
    r = 0.32 + 0.18 * t
    P = np.c_[r * np.cos(w), (t - 0.5) * 0.9, r * np.sin(w)]
    q = np.array([0, 0.16, 0.0])
    A, B = P - q, P + q
    N = np.c_[np.cos(w), 0 * t, np.sin(w)]
    d = N * 0.012
    V = np.vstack([A + d, B + d, A - d, B - d])
    n = len(t)
    i = np.arange(n - 1)
    F = np.r_[np.c_[i, i + n, i + 1], np.c_[i + 1, i + n, i + n + 1],
              np.c_[i, i + 1, i + n] + 2 * n, np.c_[i + 1, i + n + 1, i + n] + 2 * n]
    return Netz(V.astype(np.float32), np.vstack([N, N, -N, -N]).astype(np.float32), F.astype(np.uint32))


def nagel():
    """Eisennagel, 5 cm lang, stehend."""
    return drehkoerper([(0, 0), (0.16, 0.5), (0.16, 4.85), (0.38, 4.88), (0.38, 5.0), (0, 5.02)], 20)


def draht():
    """Wendel aus Kupferdraht mit geradem Schaft, 6 cm hoch."""
    t = np.linspace(0, 1, 90)
    w = t * 2 * math.pi * 5
    P = np.c_[0.55 * np.cos(w), 0.4 + 2.6 * t, 0.55 * np.sin(w)]
    oben = np.array([[0.4, 3.3, 0.0], [0.12, 3.8, 0.0], [0, 4.6, 0], [0, 6.4, 0]])
    return rohr(np.vstack([P, oben]), 0.075, 8)
