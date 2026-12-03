#!/usr/bin/env python3
"""Welt für "In this town, the houses grow": wachsende Stadt, Uhrturm mit Aufzug, Blumentopf-Zimmer, Riesen-Mädchen.

Koordinaten wie in blk_world: Stadtplatte oben bei y=0, halbe Breite HS=75, Uhrturm in der Mitte.
Die "Täuschung" (Land bis zum Horizont, blauer Himmel) und die Wahrheit (die Stadt steht in einem Blumentopf
in einem Kinderzimmer) teilen sich dieselbe Stadt.
"""
import math
import random

import numpy as np

from blk3d import Geo, box, face_quad, nrm, rot_x, rot_y, rot_z, xf
from blk_world import HS, PARK, ROADS, RW_, tree
from toon_engine import back

FL = 4.0                                            # Stockwerkshöhe
N_NOW = 30                                          # "heute" = Nacht 30
SUN = np.array([405.0, 765.0, 270.0], np.float32)   # die Sonne ... ist eine Lampe
MOON = (-520.0, 760.0, -820.0)
POT_IN, POT_OUT = 415.0, 440.0
POT_Y0, POT_Y1 = -500.0, 70.0                       # Zimmerboden, Topfrand
GS = 330.0                                          # Maßstab des Mädchens
GIRL = (0.0, POT_Y0, 640.0)                         # Fußpunkt, sie schaut nach -z
MY_BLOCK, STAIR_BLOCK = (-30, 30), (30, 62)
COLS = [(150, 190, 230), (232, 232, 238), (240, 190, 200), (240, 220, 150), (184, 190, 202), (120, 190, 200),
        (200, 170, 230), (250, 200, 160), (170, 214, 160), (246, 170, 140)]
GREENS = ((110, 186, 88), (100, 176, 82), (120, 194, 96), (106, 182, 92))
WIN = (70, 92, 124)
STONE, STONE_D = (222, 206, 172), (168, 150, 122)
SHIRT, PANTS, SKIN, HAIR = (150, 96, 210), (60, 72, 140), (252, 214, 184), (112, 70, 40)
TERRA, TERRA_D = (206, 114, 74), (184, 98, 62)
CAN, CAN_D = (80, 172, 132), (52, 120, 92)
STEEL, GRIP = (206, 212, 222), (226, 62, 74)


def tower_h(n):
    return 120.0 + 6.0 * n


# ---------------------------------------------------------------- Hilfen
def orient(q, out):
    """Fläche so ausrichten, dass ihre Normale grob in Richtung out zeigt."""
    q = np.asarray(q, np.float32)
    n = np.cross(q[1] - q[0], q[2] - q[0])
    if np.dot(n, np.asarray(out, np.float32)) < 0:
        q = q[[1, 0, 2, 3]] if np.allclose(q[2], q[3]) else q[::-1]
    return q


def cuboid(cen, ax, ay, az):
    """Quader aus Mittelpunkt und drei Halbachsen (beliebig gedreht), Normalen nach außen."""
    cen = np.asarray(cen, np.float32)
    ax, ay, az = (np.asarray(v, np.float32) for v in (ax, ay, az))
    out = []
    for a, b, c in ((ax, ay, az), (ay, az, ax), (az, ax, ay)):
        for s in (1.0, -1.0):
            fc = cen + s * a
            out.append(orient([fc - b - c, fc + b - c, fc + b + c, fc - b + c], s * a))
    return np.array(out)


def beam(p0, p1, w, h=None):
    """Balken von p0 nach p1 mit Querschnitt w x h."""
    p0, p1 = np.asarray(p0, np.float32), np.asarray(p1, np.float32)
    d = p1 - p0
    L = float(np.linalg.norm(d))
    a = d / L
    up = np.array([0, 1, 0], np.float32) if abs(a[1]) < 0.95 else np.array([1, 0, 0], np.float32)
    b = nrm(np.cross(a, up))
    c = np.cross(b, a)
    return cuboid((p0 + p1) / 2, a * L / 2, b * w / 2, c * (w if h is None else h) / 2)


def face_basis(face):
    v0, v1, v2, v3 = (np.asarray(v, np.float32) for v in face)
    n = nrm(np.cross(v1 - v0, v2 - v0))
    up = np.array([0, 1, 0], np.float32)
    return v0, v3, n, up, np.cross(up, n)


def clock(g, face, parent, cy, r, hh=10.0, mm=10.0):
    """Zifferblatt mit Rahmen, Marken und Zeigern mittig auf einer senkrechten Fläche (Höhe cy)."""
    v0, v3, n, up, right = face_basis(face)
    c = (v0 + v3) / 2
    c = np.array([c[0], cy, c[2]], np.float32) + n * 0.05

    def R(a0, a1, b0, b1):
        return np.array([c + right * a0 + up * b0, c + right * a1 + up * b0, c + right * a1 + up * b1,
                         c + right * a0 + up * b1])

    g.add([R(-r - 0.8, r + 0.8, -r - 0.8, r + 0.8)], (70, 58, 46), parent=parent)
    g.add([R(-r, r, -r, r)], (250, 246, 232), parent=parent)
    marks = []
    for k in range(12):
        a = k * math.pi / 6
        mx, my = math.sin(a) * r * 0.8, math.cos(a) * r * 0.8
        s = r * (0.1 if k % 3 else 0.16)
        marks.append(R(mx - s, mx + s, my - s, my + s))
    g.add(marks, (70, 58, 46), parent=parent)
    for ang, L, w in (((hh % 12) / 12 * 2 * math.pi, r * 0.55, r * 0.2), ((mm % 60) / 60 * 2 * math.pi, r * 0.85, r * 0.13)):
        d = math.cos(ang) * up + math.sin(ang) * right
        p = np.cross(d, n)
        tail = r * 0.15
        g.add([np.array([c - p * w / 2 - d * tail, c + p * w / 2 - d * tail, c + p * w / 2 + d * L,
                         c - p * w / 2 + d * L])], (34, 30, 32), parent=parent)


def windows(g, face, parent, w, h, nf, seed, fid):
    """Fensterreihen (vektorisiert) auf einer Hausseite: nf Stockwerke, Spalten nach Breite w."""
    if nf <= 0:
        return
    cols = max(1, int(w // 4))
    v0, v1, v2, v3 = (np.asarray(v, np.float32) for v in face)
    u, v = v3 - v0, v1 - v0
    nn = nrm(np.cross(v1 - v0, v2 - v0)) * 0.04
    A, Rr = np.meshgrid((np.arange(cols) + 0.25) / cols, np.arange(nf))
    Ci = np.broadcast_to(np.arange(cols), A.shape)
    C, D, B = (Rr * FL + 1.4) / h, (Rr * FL + 3.4) / h, A + 0.5 / cols

    def P(x, y):
        return v0 + u * x[..., None] + v * y[..., None] + nn

    Q = np.stack([P(A, C), P(A, D), P(B, D), P(B, C)], -2).reshape(-1, 4, 3)
    thr = np.abs(np.sin(seed * 0.0137 + fid * 7.77 + Rr * 12.9898 + Ci * 78.233) * 43758.5453) % 1.0
    g.add(Q, WIN, parent=parent, thr=thr.ravel())


# ---------------------------------------------------------------- Stadt-Grundriss
def _layout(seed=11):
    rnd = random.Random(seed)
    edges = [-HS] + [v for r in ROADS for v in (r - RW_ / 2, r + RW_ / 2)] + [HS]
    blocks = [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2)]
    out = []

    def add(x0, z0, x1, z1, birth, col=None, tag=None):
        out.append(dict(x0=x0, z0=z0, x1=x1, z1=z1, col=col or rnd.choice(COLS), birth=birth,
                        seed=rnd.randrange(1 << 20), ph=rnd.random(), tag=tag))

    for bx0, bx1 in blocks:
        for bz0, bz1 in blocks:
            cx, cz = (bx0 + bx1) / 2, (bz0 + bz1) / 2
            key = (round(cx), round(cz))
            if abs(cx) < 5 and abs(cz) < 5:
                continue
            if abs(cx - PARK[0]) < 5 and abs(cz - PARK[1]) < 5:
                continue
            base = -16 + 30 * min(1.0, math.hypot(cx, cz) / 88)
            k = 2 if key == MY_BLOCK else 1 if key == STAIR_BLOCK else rnd.choice((1, 1, 2, 2, 4))
            if k == 1:
                if key == STAIR_BLOCK:
                    add(bx0 + 2, bz0 + 2, bx1 - 2, bz1 - 2, -9.0, (232, 232, 238), "stairs")
                else:
                    add(bx0 + 2, bz0 + 2, bx1 - 2, bz1 - 2, round(base - 2 + rnd.uniform(-4, 4)))
            elif k == 2:
                mx = (bx0 + bx1) / 2
                if key == MY_BLOCK:
                    add(bx0 + 2, bz0 + 2, mx - 1, bz1 - 2, -1.0, (250, 200, 160), "mine")
                else:
                    add(bx0 + 2, bz0 + 2, mx - 1, bz1 - 2, round(base + rnd.uniform(-4, 4)))
                add(mx + 1, bz0 + 2, bx1 - 2, bz1 - 2, round(base + rnd.uniform(-4, 4)))
            else:
                mx, mz = (bx0 + bx1) / 2, (bz0 + bz1) / 2
                for (a, b_, c, d) in ((bx0 + 2, mx - 1, bz0 + 2, mz - 1), (mx + 1, bx1 - 2, bz0 + 2, mz - 1),
                                      (bx0 + 2, mx - 1, mz + 1, bz1 - 2), (mx + 1, bx1 - 2, mz + 1, bz1 - 2)):
                    add(a, c, b_, d, round(base + 4 + rnd.uniform(-4, 4)))
    return out


LAYOUT = _layout()
BY_TAG = {B["tag"]: B for B in LAYOUT if B["tag"]}


def floors(B, n, jit=0.0):
    return max(0.0, n - jit * B["ph"] - B["birth"])


def shown(F):
    """Stockwerke mit 'Plopp': das neue Stockwerk schießt mit kleinem Überschwingen hoch."""
    f = math.floor(F)
    k = F - f
    return f + (back(min(1.0, k / 0.3)) if k > 1e-6 else 0.0)


def house_h(B, n, jit=0.0):
    return FL * shown(floors(B, n, jit)) + 1.0


def house(g, B, F):
    Fd = shown(F)
    if Fd < 0.03:
        return
    x0, z0, x1, z1 = B["x0"], B["z0"], B["x1"], B["z1"]
    h = FL * Fd + 1.0
    b = box(x0, 0, z0, x1, h, z1)
    s = g.add(b, B["col"])
    g.add(box(x0 - 0.3, h, z0 - 0.3, x1 + 0.3, h + 0.8, z1 + 0.3), tuple(int(c * 0.8) for c in B["col"]))
    nf = int(Fd + 0.25)
    for f in (2, 3, 4, 5):
        windows(g, b[f], s + f, (x1 - x0) if f in (4, 5) else (z1 - z0), h, nf, B["seed"], f)


def clock_tower(g, n, clock_t=(10.0, 10.0)):
    H = tower_h(n)
    top = H - 26.0
    g.add(box(-10, 0, -10, 10, 4, 7.0), STONE_D)
    y, k = 5.0, 0
    g.add(box(-7, 4, -7, 7, 5, 7), STONE_D)
    while y < top - 0.01:
        y1 = min(top, y + 24.0)
        b = box(-7, y, -7, 7, y1, 7)
        s = g.add(b, STONE)
        if y1 - y > 14:
            for f in (2, 3, 5):
                if k == 1:
                    clock(g, b[f], s + f, (y + y1) / 2, 4.6, *clock_t)
                else:
                    g.add([face_quad(b[f], 0.44, 0.56, 0.3, 0.75)], (70, 74, 92), parent=s + f)
        for x in (-3.8, 3.3):          # Aufzugsschienen an der +z-Seite
            g.add(box(x, y, 7.0, x + 0.5, y1, 7.7), (120, 124, 134))
        if y1 < top - 0.01:
            g.add(box(-7.6, y1 - 0.6, -7.6, 7.6, y1 + 0.6, 7.6), STONE_D)
        y, k = y1, k + 1
    g.add(box(-8.6, top - 1.0, -8.6, 8.6, top + 0.5, 8.6), STONE_D)
    b = box(-8, top + 0.5, -8, 8, H, 8)
    s = g.add(b, STONE)
    for f in (2, 3, 4, 5):
        clock(g, b[f], s + f, (top + 0.5 + H) / 2, 6.2, *clock_t)
    g.add(box(-9.2, H, -9.2, 9.2, H + 1.4, 9.2), STONE_D)
    tip = np.array([0, H + 24, 0], np.float32)
    cs = [np.array(p, np.float32) for p in ((-9, H + 1.4, -9), (9, H + 1.4, -9), (9, H + 1.4, 9), (-9, H + 1.4, 9))]
    for i in range(4):
        a, b2 = cs[i], cs[(i + 1) % 4]
        g.add([orient([a, b2, tip, tip], (a + b2) / 2 - np.array([0, H, 0], np.float32))],
              (70, 112, 164) if i % 2 else (62, 100, 152))
    g.add(box(-0.5, H + 23, -0.5, 0.5, H + 33, 0.5), (226, 192, 80))


def city(n, jit=0.0, clock_t=(10.0, 10.0), nfun=None):
    """Stadt bei 'Nacht' n. nfun(B) gibt (falls gesetzt) jedem Haus seine eigene Nacht (versetztes Ploppen)."""
    rnd = random.Random(5)
    g = Geo()
    plate = box(-HS, -6, -HS, HS, 0, HS)
    top = g.add(plate[:1], (120, 124, 132), ground=True)
    roads, lines = [], []
    for r in ROADS:
        roads.append([(r - RW_ / 2, 0, -HS), (r - RW_ / 2, 0, HS), (r + RW_ / 2, 0, HS), (r + RW_ / 2, 0, -HS)])
        roads.append([(-HS, 0, r - RW_ / 2), (-HS, 0, r + RW_ / 2), (HS, 0, r + RW_ / 2), (HS, 0, r - RW_ / 2)])
        for k in np.arange(-HS + 4, HS, 10):
            lines.append([(r - 0.3, 0, k), (r - 0.3, 0, k + 4), (r + 0.3, 0, k + 4), (r + 0.3, 0, k)])
    g.add(np.array(roads) + np.array([0, 0.02, 0]), (70, 72, 80), parent=top)
    g.add(np.array(lines) + np.array([0, 0.04, 0]), (240, 220, 120), parent=top)
    px, pz = PARK
    g.add([[(px - 10, 0.05, pz - 10), (px - 10, 0.05, pz + 10), (px + 10, 0.05, pz + 10), (px + 10, 0.05, pz - 10)]],
          (100, 186, 90), parent=top)
    for _ in range(5):
        tree(g, px + rnd.uniform(-7, 7), pz + rnd.uniform(-7, 7))
    for B in LAYOUT:
        house(g, B, floors(B, nfun(B) if nfun else n, jit))
    clock_tower(g, n, clock_t)
    return g.arrays()


_CITY = {}


def city_cached(n):
    key = round(float(n), 3)
    if key not in _CITY:
        _CITY[key] = city(key)
    return _CITY[key]


def height_grid(n, res=0.5):
    """Höhenkarte der Dächer (für die Taschenlampen-Smileys)."""
    m = int(2 * HS / res)
    Hg = np.zeros((m, m), np.float32)

    def fill(x0, z0, x1, z1, h):
        i0, i1 = int((x0 + HS) / res), int(math.ceil((x1 + HS) / res))
        j0, j1 = int((z0 + HS) / res), int(math.ceil((z1 + HS) / res))
        Hg[i0:i1, j0:j1] = np.maximum(Hg[i0:i1, j0:j1], h)

    for B in LAYOUT:
        fill(B["x0"], B["z0"], B["x1"], B["z1"], house_h(B, n) + 0.8)
    fill(-8, -8, 8, 8, tower_h(n) + 1.4)
    return Hg, res


def roof_hit(E, P0, n):
    """Strahl vom Auge E zu Bodenpunkten P0 (N,3): erster Treffer auf Dach/Straße."""
    Hg, res = height_grid(n)
    E = np.asarray(E, np.float32)
    P0 = np.asarray(P0, np.float32)
    ts = np.linspace(0.5, 1.0, 3000, dtype=np.float32)
    P = E[None, None] + (P0 - E)[:, None] * ts[None, :, None]
    i = np.clip(((P[..., 0] + HS) / res).astype(int), 0, Hg.shape[0] - 1)
    j = np.clip(((P[..., 2] + HS) / res).astype(int), 0, Hg.shape[1] - 1)
    inside = (np.abs(P[..., 0]) < HS) & (np.abs(P[..., 2]) < HS)
    hit = (P[..., 1] <= Hg[i, j]) & inside | (P[..., 1] <= 0)
    first = np.argmax(hit, axis=1)
    return P[np.arange(len(P0)), first]


# ---------------------------------------------------------------- Land (Täuschung) und Topf (Wahrheit)
def _ground(g, rnd, R, T, cols):
    for x0, z0, x1, z1 in ((-R, HS, R, R), (-R, -R, R, -HS), (HS, -HS, R, HS), (-R, -HS, -HS, HS)):
        nx, nz = max(1, round((x1 - x0) / T)), max(1, round((z1 - z0) / T))
        for i in range(nx):
            for j in range(nz):
                a0, a1 = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
                b0, b1 = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
                g.add([[(a0, 0, b0), (a0, 0, b1), (a1, 0, b1), (a1, 0, b0)]], rnd.choice(cols), ground=True)


def land_far(seed=3):
    rnd = random.Random(seed)
    g = Geo()
    _ground(g, rnd, 900, 60, GREENS + ((200, 190, 110),))
    for _ in range(150):
        x, z = rnd.uniform(-860, 860), rnd.uniform(-860, 860)
        if abs(x) < HS + 7 and abs(z) < HS + 7:
            continue
        tree(g, x, z, s=rnd.uniform(1.0, 1.8))
    return g.arrays()


FLOWERS = ((-300.0, -290.0, 190.0, (250, 250, 250)), (318.0, -250.0, 225.0, (250, 150, 190)),
           (-310.0, 300.0, 205.0, (250, 210, 80)), (300.0, 320.0, 175.0, (250, 250, 250)))


def flower(g, x, z, hgt, col):
    top = np.array([x + 8, hgt, z + 4], np.float32)
    g.add(beam((x, 0, z), top, 7), (86, 160, 70))
    for sgn in (1, -1):
        base = np.array([x, hgt * 0.35, z], np.float32)
        tipp = base + np.array([sgn * 46, 22, 10], np.float32)
        g.add(cuboid((base + tipp) / 2, (tipp - base) / 2, (0, 1.2, 0), (0, 0, 9)), (96, 176, 78))
    for k in range(10):
        a = k * 2 * math.pi / 10
        d = np.array([math.cos(a), 0, math.sin(a)], np.float32)
        q = np.array([-math.sin(a), 0, math.cos(a)], np.float32)
        g.add(cuboid(top + d * 20 + np.array([0, 1.0, 0]), d * 13, (0, 1.4, 0), q * 6), col)
    g.add(box(top[0] - 9, top[1] - 2, top[2] - 9, top[0] + 9, top[1] + 4, top[2] + 9), (250, 196, 50))


def pot(g):
    I, O, Y1 = POT_IN, POT_OUT, POT_Y1
    for q in (box(-O, 0, I, O, Y1, O), box(-O, 0, -O, O, Y1, -I), box(I, 0, -I, O, Y1, I), box(-O, 0, -I, -I, Y1, I)):
        g.add(q, TERRA)
    full = box(-O, POT_Y0, -O, O, 0, O)
    g.add(full[2:6], TERRA_D)
    B = O + 14
    for q, drop in ((box(-B, Y1 - 30, O, B, Y1, B), 5), (box(-B, Y1 - 30, -B, B, Y1, -O), 4),
                    (box(O, Y1 - 30, -O, B, Y1, O), 3), (box(-B, Y1 - 30, -O, -O, Y1, O), 2)):
        g.add(np.delete(q, drop, axis=0), TERRA)


def room(g, day=True):
    """Kinderzimmer: Dielenboden, Wände, Fenster, Bild."""
    T = 250.0
    for i in range(-12, 12):
        for j in range(-13, 8):
            x0, z0 = i * T, j * T
            if -POT_OUT <= x0 and x0 + T <= POT_OUT and -POT_OUT <= z0 and z0 + T <= POT_OUT:
                continue
            col = (188, 140, 96) if i % 2 else (174, 128, 86)
            if (i * 7 + j * 3) % 5 == 0:
                col = tuple(c - 10 for c in col)
            g.add([[(x0, POT_Y0, z0), (x0, POT_Y0, z0 + T), (x0 + T, POT_Y0, z0 + T), (x0 + T, POT_Y0, z0)]], col,
                  ground=True)
    wall = (240, 224, 198) if day else (60, 62, 92)
    X0, X1, Y0, Y1, Z1, Z0 = -3000.0, 3000.0, POT_Y0, 3600.0, 1800.0, -3250.0
    back_ = box(X0, Y0, Z1, X1, Y1, Z1 + 50)[5:6]
    s = g.add(back_, wall)
    fx = lambda x: (x - X0) / (X1 - X0)
    fy = lambda y: (y - Y0) / (Y1 - Y0)
    stripe = tuple(int(c * 0.94) for c in wall)
    g.add([face_quad(back_[0], fx(x), fx(x + 110), 0, 1, off=0.5) for x in np.arange(X0 + 60, X1, 300)], stripe,
          parent=s)
    g.add([face_quad(back_[0], 0, 1, 0, fy(Y0 + 90), off=0.8)], (250, 250, 250) if day else (90, 92, 120), parent=s)
    # Fenster
    wx0, wx1, wy0, wy1 = 900.0, 2200.0, 250.0, 2100.0
    g.add([face_quad(back_[0], fx(wx0 - 260), fx(wx0 - 40), fy(wy0 - 60), fy(wy1 + 120), off=1.0),
           face_quad(back_[0], fx(wx1 + 40), fx(wx1 + 260), fy(wy0 - 60), fy(wy1 + 120), off=1.0)],
          (240, 140, 160) if day else (110, 60, 90), parent=s)
    g.add([face_quad(back_[0], fx(wx0), fx(wx1), fy(wy0), fy(wy1), off=1.0)], (250, 250, 252), parent=s)
    pane = (176, 218, 252) if day else (18, 26, 64)
    m = 40.0
    xs = (wx0 + m, (wx0 + wx1) / 2 - m / 2, (wx0 + wx1) / 2 + m / 2, wx1 - m)
    ys = (wy0 + m, (wy0 + wy1) / 2 - m / 2, (wy0 + wy1) / 2 + m / 2, wy1 - m)
    g.add([face_quad(back_[0], fx(xs[a]), fx(xs[a + 1]), fy(ys[b]), fy(ys[b + 1]), off=1.2)
           for a in (0, 2) for b in (0, 2)], pane, emis=True, parent=s)
    # Kinderbild: Haus mit Sonne
    bx0, by0 = -1700.0, 900.0
    g.add([face_quad(back_[0], fx(bx0 - 30), fx(bx0 + 630), fy(by0 - 30), fy(by0 + 530), off=1.0)], (150, 100, 60),
          parent=s)
    g.add([face_quad(back_[0], fx(bx0), fx(bx0 + 600), fy(by0), fy(by0 + 500), off=1.2)], (252, 252, 248), parent=s)
    g.add([face_quad(back_[0], fx(bx0 + 150), fx(bx0 + 350), fy(by0 + 60), fy(by0 + 260), off=1.4)], (230, 80, 70),
          parent=s)
    g.add([face_quad(back_[0], fx(bx0 + 130), fx(bx0 + 370), fy(by0 + 260), fy(by0 + 330), off=1.4)], (90, 70, 60),
          parent=s)
    g.add([face_quad(back_[0], fx(bx0 + 430), fx(bx0 + 540), fy(by0 + 350), fy(by0 + 460), off=1.4)], (250, 200, 40),
          parent=s)
    for q, col in ((box(X0 - 50, Y0, Z0, X0, Y1, Z1)[2:3], wall), (box(X1, Y0, Z0, X1 + 50, Y1, Z1)[3:4], wall),
                   (box(X0, Y0, Z0 - 50, X1, Y1, Z0)[4:5], wall),
                   (box(X0, Y1, Z0, X1, Y1 + 50, Z1)[1:2], (250, 246, 236) if day else (40, 42, 70))):
        g.add(q, col)


def lamp(g, on=True):
    """Stehlampe: die 'Sonne' der Stadt."""
    x, z = 700.0, 420.0
    g.add(box(x - 70, POT_Y0, z - 70, x + 70, POT_Y0 + 24, z + 70), (60, 60, 66))
    g.add(box(x - 10, POT_Y0 + 24, z - 10, x + 10, 0, z + 10), (70, 70, 78))
    g.add(box(x - 10, 0, z - 10, x + 10, 960, z + 10), (70, 70, 78))
    top = np.array([x, 960, z], np.float32)
    g.add(beam(top, SUN + np.array([0, 90, 0], np.float32), 16), (70, 70, 78))
    y0, y1, r0, r1 = SUN[1] - 34, SUN[1] + 78, 96.0, 46.0
    cx, cz = SUN[0], SUN[2]
    lo = [np.array(p, np.float32) for p in ((cx - r0, y0, cz - r0), (cx + r0, y0, cz - r0), (cx + r0, y0, cz + r0),
                                            (cx - r0, y0, cz + r0))]
    hi = [np.array(p, np.float32) for p in ((cx - r1, y1, cz - r1), (cx + r1, y1, cz - r1), (cx + r1, y1, cz + r1),
                                            (cx - r1, y1, cz + r1))]
    c0 = np.array([cx, (y0 + y1) / 2, cz], np.float32)
    for i in range(4):
        q = [lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]]
        mid = sum(q) / 4
        g.add([orient(q, mid - c0)], (64, 120, 96))
        g.add([orient(q, c0 - mid)], (255, 236, 180) if on else (120, 116, 100), emis=on)
    g.add([orient(hi, (0, 1, 0))], (64, 120, 96))


def pot_world(day=True):
    rnd = random.Random(5)
    g = Geo()
    _ground(g, rnd, POT_IN, 52, GREENS)
    for _ in range(48):
        x, z = rnd.uniform(-POT_IN + 24, POT_IN - 24), rnd.uniform(-POT_IN + 24, POT_IN - 24)
        if abs(x) < HS + 8 and abs(z) < HS + 8 or math.hypot(x + 100, z + 185) < 75:
            continue
        tree(g, x, z, s=rnd.uniform(1.2, 2.2))
    for x, z, hgt, col in FLOWERS:
        flower(g, x, z, hgt, col)
    pot(g)
    room(g, day)
    lamp(g, on=day)
    return g.arrays()


# ---------------------------------------------------------------- das Mädchen
def giant_head(g, Wf, blink=0.0, smile=0.0, iris=(0.0, 0.0), mouth_o=0.0):
    """Kopf in Figur-Koordinaten (Kopf von y=4 bis 5,3, Gesicht +z); Wf bildet nach Welt ab."""
    head = Wf(box(-0.65, 4.0, -0.65, 0.65, 5.3, 0.65))
    s = g.add(head, SKIN)
    g.add(Wf(box(-0.72, 5.28, -0.72, 0.72, 5.62, 0.72)), HAIR)
    for sx in (-1, 1):
        a, b = sorted((sx * 0.65, sx * 0.98))
        g.add(Wf(box(a, 4.3, -0.22, b, 5.0, 0.22)), HAIR)
        a, b = sorted((sx * 0.75, sx * 0.9))
        g.add(Wf(box(a, 4.12, -0.14, b, 4.3, 0.14)), (230, 70, 120))
    front, left, right_, backf = head[4], head[2], head[3], head[5]

    def dec(face, par, quads, col):
        g.add([face_quad(face, *q) for q in quads], col, parent=par)

    dec(front, s + 4, [(0, 1, 0.8, 1.0)], HAIR)                               # Pony
    dec(front, s + 4, [(0.0, 0.1, 0.55, 0.8), (0.9, 1.0, 0.55, 0.8)], HAIR)
    for f, par in ((left, s + 2), (right_, s + 3)):
        dec(f, par, [(0, 1, 0.55, 1.0), (0.0, 0.45, 0.2, 0.55)], HAIR)
    dec(backf, s + 5, [(0, 1, 0.15, 1.0)], HAIR)
    for ex in (0.28, 0.72):
        w, h, c0 = 0.16, 0.19, 0.45
        dec(front, s + 4, [(ex - w / 2, ex + w / 2, c0, c0 + h)], (250, 250, 252))
        ix, iy = ex + iris[0] * 0.03, c0 + 0.035 + iris[1] * 0.025
        dec(front, s + 4, [(ix - 0.055, ix + 0.055, iy, iy + 0.12)], (70, 130, 214))
        dec(front, s + 4, [(ix - 0.028, ix + 0.028, iy + 0.025, iy + 0.085)], (18, 18, 28))
        dec(front, s + 4, [(ix - 0.04, ix - 0.012, iy + 0.07, iy + 0.1)], (255, 255, 255))
        if blink > 0.01:
            dec(front, s + 4, [(ex - w / 2 - 0.012, ex + w / 2 + 0.012, c0 + h + 0.012 - (h + 0.03) * blink,
                                c0 + h + 0.012)], SKIN)
        dec(front, s + 4, [(ex - w / 2, ex + w / 2, c0 + h + 0.04, c0 + h + 0.07)], HAIR)
    dec(front, s + 4, [(0.08, 0.2, 0.33, 0.4), (0.8, 0.92, 0.33, 0.4)], (250, 168, 172))
    mc = (130, 44, 56)
    if mouth_o > 0.05:
        dec(front, s + 4, [(0.5 - 0.06 * mouth_o, 0.5 + 0.06 * mouth_o, 0.3 - 0.1 * mouth_o, 0.3)], mc)
    else:
        sm = smile
        dec(front, s + 4, [(0.4, 0.6, 0.24 - 0.04 * sm, 0.28 - 0.03 * sm)], mc)
        if sm > 0.05:
            dec(front, s + 4, [(0.4 - 0.07 * sm, 0.41, 0.24 - 0.01 * sm, 0.28 + 0.04 * sm),
                               (0.59, 0.6 + 0.07 * sm, 0.24 - 0.01 * sm, 0.28 + 0.04 * sm)], mc)


def girl(g, look=0.35, r_arm=(0.0, 0.0), l_arm=(0.0, 0.0), blink=0.0, smile=0.0, iris=(0.0, 0.0), mouth_o=0.0,
         pos=GIRL, S=GS, heading=math.pi):
    """Riesen-Mädchen (Figur-Maßstab S). Arme: (Heben, Einschwenken). Gibt Griffpunkte der Hände zurück."""
    M = rot_y(heading)
    T = np.asarray(pos, np.float32)

    def W(q):
        return xf(np.asarray(q, np.float32) * S, M, T)

    ys = (0.0 - T[1]) / S                      # Beine an der Erdoberfläche (y=0) teilen: Verdeckungstest
    cuts = (0.0, ys, 2.0) if 0.05 < ys < 1.95 else (0.0, 2.0)
    for a, b in zip(cuts, cuts[1:]):
        g.add(W(box(-1.0, a, -0.5, 0, b, 0.5)), PANTS)
        g.add(W(box(0, a, -0.5, 1.0, b, 0.5)), PANTS)
    g.add(W(box(-1.0, 2, -0.5, 1.0, 4, 0.5)), SHIRT)
    hands = {}
    for side, (p, yw) in (("r", r_arm), ("l", l_arm)):
        x0, x1 = (-2.0, -1.0) if side == "r" else (1.0, 2.0)
        piv = np.array([(x0 + x1) / 2, 3.8, 0.0], np.float32)
        R = rot_y(yw if side == "r" else -yw) @ rot_x(-p)
        g.add(W(xf(box(x0, 2, -0.5, x1, 4, 0.5), R, pivot=piv)), SHIRT)
        g.add(W(xf(box(x0, 1.6, -0.5, x1, 2.0, 0.5), R, pivot=piv)), SKIN)
        grip = piv + R @ np.array([0, -2.0, 0], np.float32)
        hands[side] = (W(grip[None])[0], M @ R)
    HR = rot_x(look)
    giant_head(g, lambda q: W(xf(q, HR, pivot=(0, 4.0, 0))), blink, smile, iris, mouth_o)
    hands["eye"] = W(xf(np.array([[0, 4.71, 0.66]], np.float32), HR, pivot=(0, 4.0, 0)))[0]
    return hands


def head_only(g, center, S=GS, heading=math.pi, look=0.0, **kw):
    """Nur der Kopf (Mitte bei center), z. B. wenn sie sich ganz nah herunterbeugt."""
    M = rot_y(heading) @ rot_x(look)
    c = np.asarray(center, np.float32)
    giant_head(g, lambda q: xf((np.asarray(q, np.float32) - np.array([0, 4.65, 0], np.float32)) * S, M, c), **kw)


# ---------------------------------------------------------------- Requisiten
def watering_can(g, grip, yaw, tilt=0.0, S=72.0):
    """Gießkanne, am Griff (oben) bei grip gehalten. Tülle zeigt nach yaw. Gibt Brause-Position und Richtung."""
    M = rot_y(yaw) @ rot_z(-tilt)
    hold = np.array([0.0, 2.7, 0.0], np.float32)
    T = np.asarray(grip, np.float32) - M @ hold * S

    def W(q):
        return xf(np.asarray(q, np.float32) * S, M, T)

    g.add(W(box(-1.1, 0, -0.7, 1.1, 1.7, 0.7)), CAN)
    g.add(W(box(-1.16, 1.7, -0.76, 1.16, 1.86, 0.76)), CAN_D)
    g.add(W(box(-0.75, 1.86, -0.12, -0.55, 2.8, 0.12)), CAN_D)
    g.add(W(box(0.55, 1.86, -0.12, 0.75, 2.8, 0.12)), CAN_D)
    g.add(W(box(-0.75, 2.6, -0.12, 0.75, 2.8, 0.12)), CAN_D)
    p0, p1 = np.array([1.0, 0.5, 0], np.float32), np.array([2.9, 1.9, 0], np.float32)
    g.add(W(beam(p0, p1, 0.26)), CAN)
    d = nrm(p1 - p0)
    g.add(W(beam(p1 - d * 0.05, p1 + d * 0.3, 0.6)), (200, 206, 214))
    rose = W((p1 + d * 0.32)[None])[0]
    return rose, M @ d


def water(bills, rose, d, t, n=90, speed=170.0, grav=420.0, spread=0.22, floor_y=0.0, rad=3.2, seed=4):
    """Wasserstrahl aus der Brause (Kugel-Tröpfchen auf Wurfparabeln)."""
    rnd = random.Random(seed)
    rose = np.asarray(rose, np.float32)
    for i in range(n):
        dv = nrm(np.asarray(d, np.float32) + np.array([rnd.uniform(-spread, spread), rnd.uniform(-spread, spread),
                                                       rnd.uniform(-spread, spread)], np.float32))
        v = dv * speed * rnd.uniform(0.8, 1.1)
        a, b, c = 0.5 * grav, -v[1], floor_y - rose[1]
        T = (-b + math.sqrt(max(0.0, b * b - 4 * a * c))) / (2 * a)
        tau = ((t * 0.9 + i / n) % 1.0) * T
        p = rose + v * tau + np.array([0, -0.5 * grav * tau * tau, 0], np.float32)
        bills.append((tuple(p), rad * rnd.uniform(0.7, 1.2), (150, 196, 255), False))


def scissors(g, pivot, M, S=64.0, open_=0.6):
    """Schere: Drehpunkt pivot, Klingen entlang lokal -y, Griffe +y."""
    def W(q):
        return xf(np.asarray(q, np.float32) * S, M, pivot)

    for sgn in (1.0, -1.0):
        R = rot_z(sgn * open_ / 2)
        zo = 0.07 * sgn
        top = [(-0.2, 0.25), (0.22, 0.25), (0.05, -3.2), (-0.02, -3.2)]
        pts_hi = [np.array([x, y, zo + 0.05], np.float32) for x, y in top]
        pts_lo = [np.array([x, y, zo - 0.05], np.float32) for x, y in top]
        cen = np.array([0, -1.5, zo], np.float32)
        faces = [orient(pts_hi, (0, 0, 1)), orient(pts_lo[::-1], (0, 0, -1))]
        for i in range(4):
            q = [pts_hi[i], pts_hi[(i + 1) % 4], pts_lo[(i + 1) % 4], pts_lo[i]]
            faces.append(orient(q, sum(q) / 4 - cen))
        g.add(W(xf(np.array(faces), R)), STEEL)
        hx = -0.55 * sgn
        ring = [box(hx - 0.5, 0.5, zo - 0.09, hx + 0.5, 0.68, zo + 0.09), box(hx - 0.5, 1.32, zo - 0.09, hx + 0.5, 1.5, zo + 0.09),
                box(hx - 0.5, 0.5, zo - 0.09, hx - 0.32, 1.5, zo + 0.09), box(hx + 0.32, 0.5, zo - 0.09, hx + 0.5, 1.5, zo + 0.09),
                box(min(0.0, hx * 0.4), 0.2, zo - 0.07, max(0.0, hx * 0.4), 0.55, zo + 0.07)]
        for q in ring:
            g.add(W(xf(q, R)), GRIP)
    g.add(W(box(-0.13, -0.13, -0.2, 0.13, 0.13, 0.2)), (60, 60, 66))


def cabin(g, ey, door=0.0, kids=True, kid_fn=None, kid_walk=0.0):
    """Aufzugskabine am Uhrturm (Boden bei ey), Türen gleiten auseinander (door 0..1)."""
    C, C2, IN = (196, 58, 58), (214, 74, 70), (232, 222, 206)
    y = ey
    g.add(box(-3.2, y - 0.4, 7.7, 3.2, y, 13.0), (92, 92, 102))
    g.add(box(-3.2, y + 6.4, 7.7, 3.2, y + 6.8, 13.0), (92, 92, 102))
    g.add(box(-3.2, y, 7.7, 3.2, y + 6.4, 7.95), IN)
    g.add(box(-3.5, y - 0.4, 7.7, -3.2, y + 6.8, 13.0), C)
    g.add(box(3.2, y - 0.4, 7.7, 3.5, y + 6.8, 13.0), C)
    g.add(box(-0.8, y + 6.25, 11.0, 0.8, y + 6.4, 12.0), (255, 250, 232), emis=True)
    for side in (-1, 1):
        off = side * 3.05 * door
        x0, x1 = ((-3.0, 0.0) if side < 0 else (0.0, 3.0))
        x0, x1 = x0 + off, x1 + off
        z0, z1 = 12.75, 13.0
        g.add(box(x0, y, z0, x1, y + 3.0, z1), C2)
        g.add(box(x0, y + 5.3, z0, x1, y + 6.4, z1), C2)
        g.add(box(x0, y + 3.0, z0, x0 + 0.45, y + 5.3, z1), C2)
        g.add(box(x1 - 0.45, y + 3.0, z0, x1, y + 5.3, z1), C2)
    if kids and kid_fn:
        kid_fn(g, 0, -1.3, 10.6, 0.0, walk=kid_walk, y=y)
        kid_fn(g, 2, 1.3, 10.6, 0.0, walk=kid_walk, y=y)


def stairs(g, B, k0, k1, run=2.6):
    """Zickzack-Außentreppe an der +z-Seite von Haus B (Stockwerke k0..k1)."""
    x0, x1, z = B["x0"] + 1.0, B["x1"] - 1.0, B["z1"]
    L = x1 - x0 - 4.0
    grey, dark = (156, 156, 164), (92, 92, 100)
    for k in range(max(0, k0), k1):
        y0 = k * FL
        dirn = 1 if k % 2 == 0 else -1
        xs = x0 + 2.0 if dirn > 0 else x1 - 2.0
        for j in range(10):
            yt = y0 + (j + 1) * 0.4
            xa, xb = xs + dirn * j * L / 10, xs + dirn * (j + 1) * L / 10
            g.add(box(min(xa, xb), yt - 0.3, z, max(xa, xb), yt, z + run), grey)
        xe = x1 - 2.0 if dirn > 0 else x0
        g.add(box(xe, y0 + 3.7, z, xe + 2.0, y0 + 4.0, z + run), grey)
        g.add(beam((xs, y0 + 1.2, z + run - 0.1), (xs + dirn * L, y0 + 5.2, z + run - 0.1), 0.16), dark)
        for j in (0, 5, 10):
            px = xs + dirn * j * L / 10
            g.add(box(px - 0.08, y0 + j * 0.4, z + run - 0.18, px + 0.08, y0 + j * 0.4 + 1.2, z + run - 0.02), dark)


def stair_pos(B, s, lane=1.3):
    """Position auf der Treppe: s = Stockwerk (Bruchteil = Weg auf dem Lauf)."""
    x0, x1, z = B["x0"] + 1.0, B["x1"] - 1.0, B["z1"]
    L = x1 - x0 - 4.0
    k = int(math.floor(s))
    f = s - k
    dirn = 1 if k % 2 == 0 else -1
    xs = x0 + 2.0 if dirn > 0 else x1 - 2.0
    return (xs + dirn * f * L, k * FL + 4.0 * f, z + lane), (math.pi / 2 if dirn > 0 else -math.pi / 2)


# ---------------------------------------------------------------- Himmel, Wolken, Regen
def cloud_set(kind, t, seed=7, dark=1.0):
    rnd = random.Random(seed)
    specs = {"ring": ((70, 12, 230, 200.0), (26, 300, 900, 215.0)),
             "sea": ((230, 14, 650, 198.0), (50, 650, 1050, 204.0)),
             "pot": ((22, 130, 340, 205.0),)}[kind]
    out = []
    for cnt, r0, r1, hgt in specs:
        for _ in range(cnt):
            a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(r0, r1)
            cx, cz = r * math.cos(a) + t * 2.5, r * math.sin(a)
            for _ in range(rnd.randint(3, 6)):
                dy = rnd.uniform(-5, 9)
                col = tuple(int(c * dark) for c in ((236, 240, 248) if dy < 0 else (252, 253, 255)))
                out.append(((cx + rnd.uniform(-22, 22), hgt + dy, cz + rnd.uniform(-22, 22)), rnd.uniform(10, 21),
                            col, False))
    return out


def sun(bills, glows, strong=1.0):
    bills.append((tuple(SUN), 30.0, (255, 250, 226), True))
    glows.append((tuple(SUN), 55.0, (255, 232, 170), 80 * strong, (255, 250, 226)))


def moon(bills, glows):
    bills.append((MOON, 32.0, (236, 236, 218), True))
    glows.append((MOON, 70.0, (180, 190, 230), 40, (236, 236, 218)))


def rain(bills, t, cx=0.0, cz=0.0, r=70.0, top=230.0, n=380, seed=3, speed=120.0, rad=0.3, col=(170, 202, 255)):
    rnd = random.Random(seed)
    for _ in range(n):
        a, rr = rnd.uniform(0, 2 * math.pi), r * math.sqrt(rnd.random())
        x, z = cx + rr * math.cos(a), cz + rr * math.sin(a)
        y = top - ((t * speed / top + rnd.random()) % 1.0) * top
        for k in range(4):
            bills.append(((x, y + k * rad * 2.2, z), rad, col, False))


SMILEY_EYE = None


def smiley_ground():
    """Smiley als Bodenpunkte (aus Sicht des Mädchens: oben = -z, rechts = +x). Der Uhrturm ist die Nase."""
    pts = []
    for k in range(64):
        a = k * 2 * math.pi / 64
        pts.append((62 * math.cos(a), 62 * math.sin(a)))
    for ex in (-22.0, 22.0):
        for k in range(7):
            a = k * 2 * math.pi / 7
            pts.append((ex + 4.5 * math.cos(a), 22 + 6 * math.sin(a)))
        pts.append((ex, 22.0))
    for k in range(25):
        a = math.radians(-155 + 130 * k / 24)
        pts.append((38 * math.cos(a), -2 + 34 * math.sin(a)))
    return np.array([(x, 0.0, -y) for x, y in pts], np.float32)
