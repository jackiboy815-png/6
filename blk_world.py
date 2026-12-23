#!/usr/bin/env python3
"""Welt für "Unsere Stadt fing an zu schweben": Stadt auf einer Platte, Felsunterseite, Kristall, Land, Wolken."""
import math
import random

import numpy as np

from blk3d import Geo, box, face_quad, rot_x, rot_y, xf

HS = 75.0                       # halbe Kantenlänge der Stadtplatte
ROADS = (-45.0, -15.0, 15.0, 45.0)
RW_ = 8.0                       # Straßenbreite
PARK = (30.0, -30.0)
PLANT = (60.0, 60.0)
LEVER = (50.6, 3.2, 60.0)       # Hebel an der Westwand des Kraftwerks
PALETTE = [(150, 190, 230), (232, 232, 238), (240, 190, 200), (240, 220, 150), (184, 190, 202), (120, 190, 200),
           (200, 170, 230), (250, 200, 160)]


ROOFS = []


def building(g, rnd, x0, z0, x1, z1, h, col):
    ROOFS.append(((x0 + x1) / 2, h + 0.8, (z0 + z1) / 2, min(x1 - x0, z1 - z0)))
    b = box(x0, 0, z0, x1, h, z1)
    s = g.add(b, col)
    g.add(box(x0 - 0.3, h, z0 - 0.3, x1 + 0.3, h + 0.8, z1 + 0.3), tuple(int(c * 0.8) for c in col))
    floors = max(1, int((h - 2) // 4))
    for f in (2, 3, 4, 5):
        width = (x1 - x0) if f in (4, 5) else (z1 - z0)
        cols = max(1, int(width // 4))
        quads, thr = [], []
        for r in range(floors):
            for c in range(cols):
                a = (c + 0.25) / cols
                quads.append(face_quad(b[f], a, a + 0.5 / cols, (r * 4 + 2) / h, (r * 4 + 4.2) / h))
                thr.append(rnd.random())
        if quads:
            g.add(quads, (70, 92, 124), parent=s + f, thr=np.array(thr))


def tree(g, x, z, y=0.0, s=1.0, col=(80, 170, 80)):
    g.add(box(x - 0.6 * s, y, z - 0.6 * s, x + 0.6 * s, y + 3 * s, z + 0.6 * s), (130, 90, 60))
    g.add(box(x - 2.4 * s, y + 3 * s, z - 2.4 * s, x + 2.4 * s, y + 7.5 * s, z + 2.4 * s), col)
    g.add(box(x - 1.4 * s, y + 7.5 * s, z - 1.4 * s, x + 1.4 * s, y + 9.2 * s, z + 1.4 * s), col)


def stadt(seed=4):
    """Statische Stadt (Platte oben bei y=0)."""
    rnd = random.Random(seed)
    g = Geo()
    plate = box(-HS, -6, -HS, HS, 0, HS)
    top = g.add(plate[:1], (120, 124, 132), ground=True)
    roads = []
    for r in ROADS:
        roads.append([(r - RW_ / 2, 0, -HS), (r - RW_ / 2, 0, HS), (r + RW_ / 2, 0, HS), (r + RW_ / 2, 0, -HS)])
        roads.append([(-HS, 0, r - RW_ / 2), (-HS, 0, r + RW_ / 2), (HS, 0, r + RW_ / 2), (HS, 0, r - RW_ / 2)])
    g.add(np.array(roads) + np.array([0, 0.02, 0]), (70, 72, 80), parent=top)
    lines = []
    for r in ROADS:
        for k in np.arange(-HS + 4, HS, 10):
            lines.append([(r - 0.3, 0, k), (r - 0.3, 0, k + 4), (r + 0.3, 0, k + 4), (r + 0.3, 0, k)])
    g.add(np.array(lines) + np.array([0, 0.04, 0]), (240, 220, 120), parent=top)
    for f in (2, 3, 4, 5):
        g.add(plate[f:f + 1], (110, 86, 64))
    edges = [-HS] + [v for r in ROADS for v in (r - RW_ / 2, r + RW_ / 2)] + [HS]
    blocks = [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2)]
    for (bx0, bx1) in blocks:
        for (bz0, bz1) in blocks:
            cx, cz = (bx0 + bx1) / 2, (bz0 + bz1) / 2
            if abs(cx - PARK[0]) < 5 and abs(cz - PARK[1]) < 5:
                g.add([[(bx0 + 1, 0.05, bz0 + 1), (bx0 + 1, 0.05, bz1 - 1), (bx1 - 1, 0.05, bz1 - 1),
                        (bx1 - 1, 0.05, bz0 + 1)]], (100, 186, 90), parent=top)
                for _ in range(5):
                    tree(g, rnd.uniform(bx0 + 3, bx1 - 3), rnd.uniform(bz0 + 3, bz1 - 3))
                continue
            if abs(cx - PLANT[0]) < 8 and abs(cz - PLANT[1]) < 8:
                kraftwerk(g)
                continue
            dist = math.hypot(cx, cz)
            hmax = 48 - dist * 0.42
            n = rnd.choice((1, 2, 2, 4))
            if n == 1 or dist < 5:
                h = (62 if dist < 5 else rnd.uniform(14, max(16, hmax)))
                building(g, rnd, bx0 + 2, bz0 + 2, bx1 - 2, bz1 - 2, h, rnd.choice(PALETTE))
            elif n == 2:
                mx = (bx0 + bx1) / 2
                for (a, b_) in ((bx0 + 2, mx - 1), (mx + 1, bx1 - 2)):
                    building(g, rnd, a, bz0 + 2, b_, bz1 - 2, rnd.uniform(8, max(10, hmax)), rnd.choice(PALETTE))
            else:
                mx, mz = (bx0 + bx1) / 2, (bz0 + bz1) / 2
                for (a, b_, c, d) in ((bx0 + 2, mx - 1, bz0 + 2, mz - 1), (mx + 1, bx1 - 2, bz0 + 2, mz - 1),
                                      (bx0 + 2, mx - 1, mz + 1, bz1 - 2), (mx + 1, bx1 - 2, mz + 1, bz1 - 2)):
                    building(g, rnd, a, c, b_, d, rnd.uniform(7, max(9, hmax * 0.7)), rnd.choice(PALETTE))
    return g.arrays()


def kraftwerk(g):
    x, z = PLANT
    g.add(box(x - 9, 0, z - 8, x + 12, 11, z + 8), (170, 176, 186))
    g.add(box(x - 9.5, 11, z - 8.5, x + 12.5, 12, z + 8.5), (130, 136, 146))
    for cx in (x + 2, x + 8):
        for k in range(6):
            col = (220, 60, 60) if k % 2 == 0 else (240, 240, 240)
            g.add(box(cx - 1.6, 11 + k * 4, z - 1.6, cx + 1.6, 15 + k * 4, z + 1.6), col)
    lx, ly, lz = LEVER
    g.add(box(lx - 0.6, ly - 2.2, lz - 2.2, lx, ly + 2.2, lz + 2.2), (250, 210, 60))


def hebel(g, down=0.0):
    """Hebelarm (dynamisch): down 0 = oben, 1 = unten."""
    lx, ly, lz = LEVER
    R = rot_z(-0.9 + 1.8 * down)
    arm = xf(box(lx - 0.8, ly, lz - 0.3, lx - 0.2, ly + 3.2, lz + 0.3), R, pivot=(lx - 0.5, ly, lz))
    g.add(arm, (90, 90, 96))
    knob = xf(box(lx - 1.0, ly + 3.0, lz - 0.6, lx, ly + 4.0, lz + 0.6), R, pivot=(lx - 0.5, ly, lz))
    g.add(knob, (220, 40, 40))


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], np.float32)


def fels(seed=2):
    """Felsige Unterseite der schwebenden Stadt (bis y=-108)."""
    rnd = random.Random(seed)
    g = Geo()
    rings = [(-6, HS, (170, 128, 94)), (-30, 64, (160, 130, 104)), (-58, 44, (150, 145, 140)), (-86, 22, (132, 128, 124))]
    n = 12
    pts = []
    for y, r, _ in rings:
        ring = []
        for k in range(n):
            a = k * 2 * math.pi / n + math.pi / n
            rr = r * (1.0 if y == -6 else rnd.uniform(0.85, 1.1)) / max(abs(math.cos(a)), abs(math.sin(a))) \
                if y == -6 else r * rnd.uniform(0.85, 1.1)
            ring.append((rr * math.cos(a), y + (0 if y == -6 else rnd.uniform(-4, 4)), rr * math.sin(a)))
        pts.append(ring)
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = pts[i][k], pts[i][(k + 1) % n]
            c, d = pts[i + 1][(k + 1) % n], pts[i + 1][k]
            base = rings[i + 1][2]
            col = tuple(int(v * rnd.uniform(0.85, 1.1)) for v in base)
            g.add([[a, b, c, d]], col)
    tip = (0, -108, 0)
    for k in range(n):
        a, b = pts[-1][k], pts[-1][(k + 1) % n]
        g.add([[a, b, tip, tip]], (120, 116, 116))
    return g.arrays()


def kristall(g, y, ang, glow=1.0):
    s = 14
    top, bot = (0, y + s * 1.6, 0), (0, y - s * 1.6, 0)
    ring = [(s * math.cos(ang + k * math.pi / 2), y, s * math.sin(ang + k * math.pi / 2)) for k in range(4)]
    shades = [(200, 120, 255), (150, 70, 230), (230, 170, 255), (170, 90, 240)]
    for k in range(4):
        a, b = ring[k], ring[(k + 1) % 4]
        c = tuple(int(v * (0.5 + 0.5 * glow)) for v in shades[k])
        g.add([[top, b, a, a]], c, emis=True)
        g.add([[bot, a, b, b]], tuple(int(v * 0.8) for v in c), emis=True)


def land(seed=3):
    """Landschaft um das Loch der Stadt (Boden bei y=0, wird beim Rendern verschoben)."""
    rnd = random.Random(seed)
    g = Geo()
    T = 60
    for i in range(-15, 15):
        for j in range(-15, 15):
            x0, z0 = i * T, j * T
            if -HS - 1 < x0 + T / 2 < HS + 1 and -HS - 1 < z0 + T / 2 < HS + 1:
                continue
            col = rnd.choice(((110, 186, 88), (100, 176, 82), (120, 194, 96), (200, 190, 110)))
            g.add([[(x0, 0, z0), (x0, 0, z0 + T), (x0 + T, 0, z0 + T), (x0 + T, 0, z0)]], col, ground=True)
    g.add([[(-HS, -40, -HS), (-HS, -40, HS), (HS, -40, HS), (HS, -40, -HS)]], (60, 44, 34), ground=True)
    for _ in range(140):
        x, z = rnd.uniform(-860, 860), rnd.uniform(-860, 860)
        if abs(x) < HS + 6 and abs(z) < HS + 6:
            continue
        tree(g, x, z, s=rnd.uniform(1.0, 1.8))
    return g.arrays()


def flugzeug(g, x, y, z):
    g.add(box(x - 16, y - 2, z - 2, x + 16, y + 2, z + 2), (240, 242, 246))
    g.add(box(x - 3, y - 0.4, z - 16, x + 4, y + 0.4, z + 16), (230, 232, 238))
    g.add(box(x - 16, y + 2, z - 0.4, x - 11, y + 8, z + 0.4), (60, 110, 200))
    g.add(box(x + 16, y - 1.2, z - 1.6, x + 18, y + 1.2, z + 1.6), (60, 110, 200))
    for k in range(8):
        g.add(box(x - 10 + k * 3, y + 0.4, z + 2.0, x - 9 + k * 3, y + 1.4, z + 2.05)[4:5], (60, 80, 110))


def wolken(alt, t, layers=((140, 70), (420, 50), (760, 40)), seed=5, dark=False):
    """Wolken als Kugel-Billboards. layers: (Höhe über Land, Anzahl)."""
    rnd = random.Random(seed)
    out = []
    for h, n in layers:
        for _ in range(n):
            cx, cz = rnd.uniform(-1100, 1100), rnd.uniform(-1100, 1100)
            if abs(cx) < 120 and abs(cz) < 120:
                continue
            cx += t * 6
            for _ in range(rnd.randint(3, 6)):
                col = (140, 144, 160) if dark else (250, 252, 255)
                out.append(((cx + rnd.uniform(-30, 30), h - alt + rnd.uniform(-6, 10), cz + rnd.uniform(-30, 30)),
                            rnd.uniform(14, 30), col, False))
    return out
