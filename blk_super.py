#!/usr/bin/env python3
"""Welt für "In dieser Stadt bekommt jeder mit 13 eine Superkraft" (3D-Block-Stil).

Stadt mit Brunnen-Platz, Park, Schule und altem Kraftwerk; fliegende Kinder mit Umhang, ein unsichtbarer Freund
(nur Kleidung), Tauben, ein Bösewicht mit Zylinder und seine Kraftsauger-Maschine.
"""
import math
import random

import numpy as np

from blk3d import Geo, box, face_quad, person, rot_x, rot_y, rot_z, xf
from blk_garden import COLS, FL, beam, house, land_far, orient
from blk_world import HS, ROADS, RW_, tree

PLAZA, PARK, SCHOOL, PLANT = (0, 0), (30, -30), (-30, 30), (62, 62)
GATE = (50.4, 0.0, 61.0)                     # Tor des Kraftwerks (Westseite)
KIDS = {"ich": ((220, 60, 50), (40, 50, 90), (250, 210, 160), (70, 45, 30)),
        "ben": ((60, 140, 220), (60, 60, 70), (200, 150, 110), (30, 20, 15)),
        "lea": ((250, 200, 40), (70, 90, 150), (250, 220, 180), (220, 180, 90))}
ADULTS = [(200, 90, 120), (90, 110, 160), (230, 230, 235), (120, 160, 90), (160, 120, 200), (240, 160, 80)]
SKINS = [(250, 214, 180), (224, 172, 130), (170, 120, 84), (246, 200, 160)]
HAIRS = [(60, 40, 28), (30, 22, 16), (200, 160, 90), (120, 70, 40), (210, 210, 214)]
PIG, PIG_D, PIG_H = (150, 154, 168), (106, 110, 128), (128, 132, 150)
NECK, BEAK, FEET = (92, 150, 132), (236, 178, 96), (228, 112, 124)


# ---------------------------------------------------------------- Hilfen
def append(g, arrays, R=None, T=(0.0, 0.0, 0.0), pivot=(0.0, 0.0, 0.0)):
    """Fertige Flächen (aus einem anderen Geo) gedreht/verschoben in g übernehmen."""
    if arrays is None:
        return
    V, C, E, Gd, P, Tt = arrays
    V = V - np.asarray(pivot, np.float32)
    if R is not None:
        V = V @ np.asarray(R, np.float32).T
    V = V + np.asarray(T, np.float32)
    P2 = P.copy()
    P2[P2 >= 0] += g.n
    g.V.append(V.astype(np.float32))
    g.C.append(C)
    g.E.append(E)
    g.G.append(Gd)
    g.P.append(P2)
    g.T.append(Tt)
    g.n += len(V)


def tri(a, b, c, up=(0, 1, 0)):
    return orient([a, b, c, c], up)


# ---------------------------------------------------------------- Stadt
def fountain(g, x=0.0, z=0.0, r=5.5):
    stone, water = (214, 208, 196), (96, 176, 236)
    pts = [(x + r * math.cos(k * math.pi / 4), z + r * math.sin(k * math.pi / 4)) for k in range(8)]
    for k in range(8):
        (x0, z0), (x1, z1) = pts[k], pts[(k + 1) % 8]
        g.add(beam((x0, 0.55, z0), (x1, 0.55, z1), 0.9, 1.1), stone)
    for k in range(8):
        (x0, z0), (x1, z1) = pts[k], pts[(k + 1) % 8]
        g.add([tri((x, 0.75, z), (x0 * 0.92 + x * 0.08, 0.75, z0 * 0.92 + z * 0.08),
                   (x1 * 0.92 + x * 0.08, 0.75, z1 * 0.92 + z * 0.08))], water)
    g.add(box(x - 0.6, 0.75, z - 0.6, x + 0.6, 2.8, z + 0.6), stone)
    g.add(box(x - 1.5, 2.8, z - 1.5, x + 1.5, 3.2, z + 1.5), stone)
    g.add(box(x - 1.3, 3.2, z - 1.3, x + 1.3, 3.25, z + 1.3), water)


def fountain_spray(bills, t, x=0.0, z=0.0, n=40, seed=5):
    rnd = random.Random(seed)
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        ph = (t * 0.8 + i / n) % 1.0
        r = 1.4 + 2.6 * ph
        y = 3.3 + 2.2 * math.sin(math.pi * ph)
        bills.append(((x + r * math.cos(a), y, z + r * math.sin(a)), 0.16, (190, 226, 255), False))


def bench(g, x, z, heading=0.0):
    M = rot_y(heading)
    wood, iron = (176, 120, 70), (60, 60, 66)
    for q, col in ((box(-2.0, 1.1, -0.5, 2.0, 1.35, 0.5), wood), (box(-2.0, 1.35, -0.6, 2.0, 2.4, -0.45), wood),
                   (box(-1.9, 0, -0.4, -1.7, 1.1, 0.4), iron), (box(1.7, 0, -0.4, 1.9, 1.1, 0.4), iron)):
        g.add(xf(q, M, (x, 0, z)), col)


def kraftwerk(g):
    """Altes Kraftwerk: rostige Halle, zwei verblasste Schornsteine, kaputte Fenster, Tor zur Straße."""
    x, z = PLANT
    hall = box(x - 11, 0, z - 9, x + 9, 13, z + 9)
    s = g.add(hall, (166, 112, 92))
    g.add(box(x - 11.5, 13, z - 9.5, x + 9.5, 14, z + 9.5), (120, 84, 70))
    rnd = random.Random(8)
    for f in (2, 3, 4, 5):
        quads = []
        for k in range(5):
            a = 0.08 + k * 0.18
            quads.append(face_quad(hall[f], a, a + 0.1, 0.55, 0.8))
        g.add(quads, (52, 60, 70), parent=s + f)
        g.add([face_quad(hall[f], 0.08 + rnd.randrange(5) * 0.18 + 0.03, 0.08 + 0.07, 0.6, 0.7, off=0.06)],
              (220, 230, 236), parent=s + f)
    g.add([face_quad(hall[3], 0.38, 0.62, 0.0, 0.42)], (40, 36, 40), parent=s + 3)
    for cx in (x + 1, x + 6):
        for k in range(6):
            col = (186, 96, 86) if k % 2 == 0 else (214, 206, 196)
            g.add(box(cx - 1.6, 14 + k * 4, z - 1.6, cx + 1.6, 18 + k * 4, z + 1.6), col)
    g.add(box(x - 13, 0, z - 9, x - 12.6, 3.2, z + 9), (120, 120, 128))


def super_city(seed=21):
    """Statische Stadt (Platte oben bei y=0) ohne Plattenränder (sitzt bündig im Land)."""
    rnd = random.Random(seed)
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
    edges = [-HS] + [v for r in ROADS for v in (r - RW_ / 2, r + RW_ / 2)] + [HS]
    blocks = [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2)]

    def deco(x0, z0, x1, z1, col):
        g.add([[(x0, 0.05, z0), (x0, 0.05, z1), (x1, 0.05, z1), (x1, 0.05, z0)]], col, parent=top)

    for bx0, bx1 in blocks:
        for bz0, bz1 in blocks:
            cx, cz = (bx0 + bx1) / 2, (bz0 + bz1) / 2
            key = (round(cx), round(cz))
            if key == PLAZA:
                deco(bx0 + 1, bz0 + 1, bx1 - 1, bz1 - 1, (214, 204, 186))
                deco(bx0 + 3, bz0 + 3, bx1 - 3, bz1 - 3, (226, 218, 202))
                fountain(g, cx, cz)
                bench(g, cx, cz + 9.0, math.pi)
                bench(g, cx - 9.0, cz, -math.pi / 2)
                continue
            if key == PARK:
                deco(bx0 + 1, bz0 + 1, bx1 - 1, bz1 - 1, (100, 186, 90))
                for (tx, tz) in ((-6, -6), (6, -7), (-7, 6), (7, 5), (0, 8)):
                    tree(g, cx + tx, cz + tz)
                continue
            if key == SCHOOL:
                deco(bx0 + 1, bz0 + 1, bx1 - 1, bz0 + 10, (150, 162, 184))
                house(g, dict(x0=bx0 + 2, z0=bz0 + 11, x1=bx1 - 2, z1=bz1 - 2, col=(238, 206, 120), seed=77), 3)
                g.add(box(bx0 + 4, 0, bz0 + 2, bx0 + 4.4, 4.5, bz0 + 2.4), (90, 90, 96))
                g.add(box(bx0 + 3.6, 4.5, bz0 + 2.0, bx0 + 4.8, 5.6, bz0 + 2.2), (240, 240, 244))
                continue
            if key == PLANT:
                kraftwerk(g)
                continue
            dist = math.hypot(cx, cz)
            fmax = int(14 - dist * 0.08)
            k = rnd.choice((1, 2, 2, 4))
            spots = [(bx0 + 2, bz0 + 2, bx1 - 2, bz1 - 2)] if k == 1 else (
                [(bx0 + 2, bz0 + 2, (bx0 + bx1) / 2 - 1, bz1 - 2), ((bx0 + bx1) / 2 + 1, bz0 + 2, bx1 - 2, bz1 - 2)]
                if k == 2 else
                [(a, c, b_, d) for (a, b_) in ((bx0 + 2, (bx0 + bx1) / 2 - 1), ((bx0 + bx1) / 2 + 1, bx1 - 2))
                 for (c, d) in ((bz0 + 2, (bz0 + bz1) / 2 - 1), ((bz0 + bz1) / 2 + 1, bz1 - 2))])
            for (a, c, b_, d) in spots:
                B = dict(x0=a, z0=c, x1=b_, z1=d, col=rnd.choice(COLS), seed=rnd.randrange(1 << 20))
                house(g, B, rnd.randint(3, max(4, fmax)))
    return g.arrays()


# ---------------------------------------------------------------- Figuren
def kid(g, who, x, z, heading, walk=0.0, arms_up=0.0, look_up=0.0, y=0.0, pony=None):
    shirt, pants, skin, hair = KIDS[who]
    person(g, x, y, z, heading, shirt, pants, skin, hair, walk=walk, arms_up=arms_up, scale=0.8, look_up=look_up)
    if who == "lea" if pony is None else pony:
        M = rot_y(heading)
        g.add(xf(box(-0.25, 4.2, -1.0, 0.25, 5.0, -0.62) * 0.8, M, (x, y, z)), hair)


def cape_quads(wave=0.0, col=(150, 60, 200)):
    g = Geo()
    a, b = (-0.95, 4.0, -0.56), (0.95, 4.0, -0.56)
    c, d = (1.15, 0.9, -0.62 - wave), (-1.15, 0.9, -0.62 - wave)
    g.add([orient([a, b, c, d], (0, 0, -1)), orient([a, b, c, d], (0, 0, 1))], col)
    return g.arrays()


def flyer(g, x, y, z, heading, who="lea", t=0.0, pitch=1.3, roll=0.0, cape=(150, 60, 200), scale=0.8,
          arms_up=1.0, flail=0.0):
    """Fliegendes Kind mit Umhang (Superman-Haltung). heading: Flugrichtung. flail: zappeln beim Fallen."""
    shirt, pants, skin, hair = KIDS[who]
    tmp = Geo()
    person(tmp, 0, 0, 0, 0.0, shirt, pants, skin, hair, arms_up=arms_up + 0.25 * flail * math.sin(t * 20),
           walk=(t * 14 if flail else 0.0), scale=scale)
    if who == "lea":
        tmp.add(box(-0.25, 4.2, -1.0, 0.25, 5.0, -0.62) * scale, hair)
    append(tmp, cape_quads(0.3 * math.sin(t * 13) + (0.6 if flail else 0.2), cape), R=np.eye(3) * scale)
    R = rot_y(heading) @ rot_z(roll) @ rot_x(pitch)
    append(g, tmp.arrays(), R=R, T=(x, y, z), pivot=(0, 2.6 * scale, 0))


def clothes(g, x, z, heading, who="ben", walk=0.0, scale=0.8, cap=True, y=0.0, wave=0.0):
    """Unsichtbarer Freund: nur Kleidung (Hose, Pulli, Mütze) - kein Kopf, keine Hände."""
    shirt, pants, _, _ = KIDS[who]
    sw = math.sin(walk) * 0.7 if walk else 0.0
    parts = [(box(-1.0, 0, -0.5, 0, 2, 0.5), pants, rot_x(sw), (0, 2, 0)),
             (box(0, 0, -0.5, 1.0, 2, 0.5), pants, rot_x(-sw), (0, 2, 0)),
             (box(-1.0, 2, -0.5, 1.0, 4, 0.5), shirt, None, (0, 0, 0)),
             (box(-2.0, 2, -0.5, -1.0, 4, 0.5), shirt, rot_x(-sw - wave * 2.8), (0, 3.8, 0)),
             (box(1.0, 2, -0.5, 2.0, 4, 0.5), shirt, rot_x(sw), (0, 3.8, 0))]
    M = rot_y(heading)
    T = (x, y, z)
    for q, col, R, piv in parts:
        g.add(xf(xf(q, R, pivot=piv) * scale, M, T), col)
    g.add(xf(box(-0.95, 3.85, -0.45, 0.95, 4.05, 0.45) * scale, M, T), (40, 44, 60))
    if cap:
        g.add(xf(box(-0.72, 5.05, -0.72, 0.72, 5.5, 0.72) * scale, M, T), (230, 70, 60))
        g.add(xf(box(-0.6, 5.05, 0.7, 0.6, 5.15, 1.3) * scale, M, T), (230, 70, 60))


def villain(g, x, z, heading, walk=0.0, arms_up=0.0, scale=1.0, y=0.0):
    """Mann im schwarzen Mantel mit Zylinder und Sonnenbrille."""
    person(g, x, y, z, heading, (40, 40, 50), (30, 30, 36), (236, 226, 214), (20, 20, 24), walk=walk,
           arms_up=arms_up, scale=scale)
    M = rot_y(heading)
    T = (x, y, z)
    for q, col in ((box(-0.72, 5.3, -0.72, 0.72, 6.9, 0.72), (26, 26, 30)),
                   (box(-0.75, 5.4, -0.75, 0.75, 5.65, 0.75), (160, 40, 50)),
                   (box(-1.1, 5.28, -1.1, 1.1, 5.42, 1.1), (26, 26, 30)),
                   (box(-0.62, 4.72, 0.64, 0.62, 4.95, 0.72), (14, 14, 18)),
                   (box(-1.08, 0.9, -0.58, 1.08, 2.1, 0.58), (40, 40, 50))):
        g.add(xf(q * scale, M, T), col)


def machine(g, x, z, heading, glow=0.3, t=0.0, broken=0.0):
    """Kraftsauger: Kasten auf Rädern, leuchtender Tank, Trichter nach vorn (+z). Gibt Trichter-Mitte zurück."""
    M = rot_y(heading)
    T = np.array([x, 0, z], np.float32)
    shake = (0.15 * math.sin(t * 50) if broken > 0 else 0.0)

    def W(q):
        return xf(q, M, T + np.array([shake, 0, 0], np.float32))

    g.add(W(box(-1.6, 0.8, -1.3, 1.6, 3.2, 1.3)), (96, 84, 128))
    for wx in (-1.5, 1.2):
        for wz in (-1.0, 0.7):
            g.add(W(box(wx, 0, wz, wx + 0.3, 1.0, wz + 0.3 + 0.0)), (30, 30, 34))
    gl = max(0.0, min(1.0, glow))
    g.add(W(box(-0.9, 3.2, -0.9, 0.9, 5.6, 0.9)), (int(60 + 160 * gl), int(200 + 40 * gl), 255), emis=True)
    g.add(W(box(-1.05, 5.6, -1.05, 1.05, 5.95, 1.05)), (150, 150, 160))
    on = int(t * 4) % 2
    g.add(W(box(1.6, 2.4, -0.4, 1.7, 2.8, 0.0)), (255, 60, 60) if on else (90, 20, 20), emis=bool(on))
    g.add(W(box(1.6, 1.8, -0.4, 1.7, 2.2, 0.0)), (60, 255, 120) if not on else (20, 90, 40), emis=not on)
    lo = [np.array(p, np.float32) for p in ((-0.7, 1.4, 1.3), (0.7, 1.4, 1.3), (0.7, 2.8, 1.3), (-0.7, 2.8, 1.3))]
    hi = [np.array(p, np.float32) for p in ((-1.6, 0.8, 3.4), (1.6, 0.8, 3.4), (1.6, 3.4, 3.4), (-1.6, 3.4, 3.4))]
    c0 = np.array([0, 2.1, 2.3], np.float32)
    for i in range(4):
        q = [lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]]
        mid = sum(q) / 4
        g.add([W(np.array([orient(q, mid - c0)]))[0]], (176, 176, 188))
        g.add([W(np.array([orient(q, c0 - mid)]))[0]], (40, 36, 52))
    g.add(W(beam((-1.3, 3.0, -1.3), (-1.3, 4.4, -2.6), 0.25)), (60, 60, 66))
    return (M @ np.array([0, 2.1, 3.0], np.float32)) + T


def pigeon(g, x, y, z, heading, s=1.0, flap=None, bob=0.0, beak=0.0, look=0.0, pitch=0.0, laugh=0.0):
    """Klötzchen-Taube (sitzend ca. 1,6 hoch, schaut nach +z). flap: Flügelschlag-Phase (fliegt) oder None."""
    M = rot_y(heading) @ rot_x(pitch)
    T = np.array([x, y + (0.15 * abs(math.sin(laugh * 9)) if laugh else 0.0), z], np.float32)

    def W(q, R=None, piv=(0, 0, 0)):
        q = np.asarray(q, np.float32)
        if R is not None:
            q = xf(q, R, pivot=piv)
        return xf(q * s, M, T)

    g.add(W(box(-0.38, 0.35, -0.6, 0.38, 1.0, 0.45)), PIG)
    g.add(W(box(-0.28, 0.5, -1.1, 0.28, 0.66, -0.55)), PIG_D)
    bz = 0.18 * bob
    HR = rot_y(look)
    hp = (0, 1.2, 0.5 + bz)
    g.add(W(box(-0.3, 0.8, 0.2 + bz * 0.5, 0.3, 1.25, 0.62 + bz * 0.5)), NECK)
    head = W(box(-0.24, 1.18, 0.3 + bz, 0.24, 1.58, 0.8 + bz), HR, hp)
    s0 = g.add(head, PIG_H)
    for f in (2, 3):
        g.add([face_quad(head[f], 0.5, 0.78, 0.45, 0.78)], (240, 150, 50), parent=s0 + f)
        g.add([face_quad(head[f], 0.58, 0.7, 0.52, 0.7)], (16, 16, 20), parent=s0 + f)
    g.add(W(box(-0.07, 1.36, 0.8 + bz, 0.07, 1.45, 1.02 + bz), HR, hp), BEAK)
    g.add(W(box(-0.08, 1.42, 0.76 + bz, 0.08, 1.5, 0.86 + bz), HR, hp), (238, 238, 240))
    low = xf(box(-0.06, 1.3, 0.8 + bz, 0.06, 1.36, 0.98 + bz), rot_x(beak * 0.7), pivot=(0, 1.36, 0.8 + bz))
    g.add(W(low, HR, hp), (210, 150, 80))
    for sx in (-1, 1):
        if flap is None:
            a, b = sorted((sx * 0.36, sx * 0.42))
            g.add(W(box(a, 0.5, -0.5, b, 0.98, 0.32)), PIG_D)
            a, b = sorted((sx * 0.08, sx * 0.2))
            g.add(W(box(a, 0, 0.0, b, 0.36, 0.12)), FEET)
        else:
            ang = sx * (0.9 * math.sin(flap))
            a, b = sorted((sx * 0.3, sx * 1.7))
            g.add(W(box(a, 0.88, -0.4, b, 0.98, 0.32), rot_z(ang), (sx * 0.3, 0.93, 0)), PIG_D)


def fries(g, x, y, z, s=1.0):
    g.add(box(x - 0.6 * s, y, z - 0.4 * s, x + 0.6 * s, y + 1.1 * s, z + 0.4 * s), (220, 40, 40))
    rnd = random.Random(3)
    for _ in range(7):
        fx, fz = x + rnd.uniform(-0.45, 0.45) * s, z + rnd.uniform(-0.28, 0.28) * s
        g.add(box(fx - 0.08 * s, y + 0.6 * s, fz - 0.08 * s, fx + 0.08 * s, y + rnd.uniform(1.4, 1.9) * s,
                  fz + 0.08 * s), (250, 210, 70))


# ---------------------------------------------------------------- Effekte
ORB_COLS = [(255, 90, 90), (90, 200, 255), (255, 220, 70), (160, 110, 255), (90, 240, 140)]


def orb_stream(bills, glows, src, dst, t, k=1.0, col=(90, 200, 255), n=8, seed=1, arc=6.0):
    """Leuchtkugeln fliegen von src (z. B. Kopf) nach dst (Trichter)."""
    rnd = random.Random(seed)
    src, dst = np.asarray(src, np.float32), np.asarray(dst, np.float32)
    for i in range(n):
        ph = (t * 0.9 + i / n + rnd.random() * 0.1) % 1.0
        if ph > k:
            continue
        p = src + (dst - src) * ph + np.array([0, arc * math.sin(math.pi * ph), 0], np.float32)
        r = 0.22 + 0.16 * math.sin(math.pi * ph)
        bills.append((tuple(p), r, col, True))


def poof(bills, c, k, seed=2, n=18, col=(240, 244, 250)):
    """Rauchwölkchen (k 0..1)."""
    if not 0 < k < 1:
        return
    rnd = random.Random(seed)
    for _ in range(n):
        d = np.array([rnd.uniform(-1, 1), rnd.uniform(-0.3, 1), rnd.uniform(-1, 1)], np.float32)
        p = np.asarray(c, np.float32) + d * 2.2 * k
        bills.append((tuple(p), 0.8 * (1 - k) + 0.25, col, False))


def splash(bills, c, k, seed=4, n=40):
    if not 0 < k < 1:
        return
    rnd = random.Random(seed)
    for _ in range(n):
        a, sp = rnd.uniform(0, 2 * math.pi), rnd.uniform(2, 6)
        up = rnd.uniform(4, 10)
        p = (c[0] + math.cos(a) * sp * k, c[1] + up * k - 12 * k * k, c[2] + math.sin(a) * sp * k)
        bills.append((p, 0.3 + 0.2 * (1 - k), (170, 214, 255), False))


def flock(bills, t, n, centers, spread=30.0, seed=6, col=(84, 88, 104), rad=0.6):
    """Taubenschwarm als Punkte entlang einer Bahn: centers(u) -> Mittelpunkt, u = Phase je Taube."""
    rnd = random.Random(seed)
    for i in range(n):
        u = rnd.random()
        off = np.array([rnd.gauss(0, 1), rnd.gauss(0, 0.5), rnd.gauss(0, 1)], np.float32) * spread
        c = np.asarray(centers(u), np.float32)
        wob = np.array([math.sin(t * 3 + i), math.sin(t * 5 + i * 1.3) * 0.5, math.cos(t * 3 + i)], np.float32)
        bills.append((tuple(c + off + wob), rad * (0.8 + 0.4 * rnd.random()), col, False))


CITY = None
LAND = None


def world():
    global CITY, LAND
    if CITY is None:
        CITY, LAND = super_city(), land_far()
    return CITY, LAND
