#!/usr/bin/env python3
"""World for "Hushvale - No Screaming" (blocky 3D, yellow-headed characters, warm sunset).

Layout: main street along x (z = 0), cottages on both sides, the town sign at the west end, the noise meter and
the railroad crossing (tracks along z at x = RX) at the east end. The train comes from +z.
"""
import math
import random

import numpy as np

from blk3d import Geo, box, face_quad, nrm, rot_x, rot_y, rot_z, xf
from blk_garden import beam, orient
from blk_super import append, tri
from blk_world import tree

RX = 120.0                                   # railroad x
METER = (108.0, 0.0, 8.5)                    # noise meter pole (north sidewalk near the crossing)
SIGN = (-34.0, 0.0, 10.5)                    # town sign (north roadside, faces the street going east)
SIGN_YAW = -2.35                             # sign front faces south-west
YEL = (246, 206, 62)
YEL_D = (222, 180, 46)
GRASS = ((96, 176, 74), (104, 184, 80), (90, 168, 70))

# ---------------------------------------------------------------- 5x7 pixel font
_F = {
    "A": ".###.#...##...#######...##...##...#", "B": "####.#...##...#####.#...##...#####.",
    "C": ".###.#...##....#....#....#...#.###.", "D": "####.#...##...##...##...##...#####.",
    "E": "######....#....####.#....#....#####", "F": "######....#....####.#....#....#....",
    "G": ".###.#...##....#.####...##...#.####", "H": "#...##...##...#######...##...##...#",
    "I": ".###...#....#....#....#....#...###.", "J": "..###...#....#....#....#.#..#..##..",
    "K": "#...##..#.#.#..##...#.#..#..#.#...#", "L": "#....#....#....#....#....#....#####",
    "M": "#...###.###.#.##.#.##...##...##...#", "N": "#...##...###..##.#.##..###...##...#",
    "O": ".###.#...##...##...##...##...#.###.", "P": "####.#...##...#####.#....#....#....",
    "Q": ".###.#...##...##...##.#.##..#..##.#", "R": "####.#...##...#####.#.#..#..#.#...#",
    "S": ".#####....#.....###.....#....#####.", "T": "#####..#....#....#....#....#....#..",
    "U": "#...##...##...##...##...##...#.###.", "V": "#...##...##...##...##...#.#.#...#..",
    "W": "#...##...##...##.#.##.#.##.#..#.#..", "X": "#...##...#.#.#...#...#.#.#...##...#",
    "Y": "#...##...#.#.#...#....#....#....#..", "Z": "#####....#...#...#...#...#....#####",
    ".": "..............................##...", "!": "..#....#....#....#....#.........#..",
    "-": "................###................", "'": "..#....#...#.......................",
    " ": "." * 35, "?": ".###.#...#....#...#...#.........#..", ",": ".....................##....#...#...",
}
_F["–"] = _F["-"]


def text_on(g, parent, center, n, lines, off=0.06):
    """Pixel-font text as decals on a vertical face. center: face center; n: outward unit normal.
    lines: [(text, pixel_size, y_offset_from_center, color)], centered horizontally. Reads correctly from outside."""
    n = nrm(np.asarray(n, np.float32))
    up = np.array([0, 1, 0], np.float32)
    right = np.cross(up, n)
    c = np.asarray(center, np.float32) + n * off
    for text, px, yc, col in lines:
        width = len(text) * 6 * px - px
        x0 = -width / 2
        quads = []
        for ci, ch in enumerate(text.upper()):
            gl = _F.get(ch, _F[" "])
            for r in range(7):
                row = gl[r * 5:(r + 1) * 5]
                k = 0
                while k < 5:
                    if row[k] == "#":
                        j = k
                        while j < 5 and row[j] == "#":
                            j += 1
                        a0, a1 = x0 + (ci * 6 + k) * px, x0 + (ci * 6 + j) * px
                        b1 = yc + 3.5 * px - r * px
                        b0 = b1 - px
                        quads.append(np.array([c + right * a0 + up * b0, c + right * a1 + up * b0,
                                               c + right * a1 + up * b1, c + right * a0 + up * b1], np.float32))
                        k = j
                    else:
                        k += 1
        if quads:
            g.add(quads, col, parent=parent)


# ---------------------------------------------------------------- characters
def _arm_R(side, pitch, yaw):
    """side -1: arm at local -x (the character's right), +1: at +x (left). yaw > 0 swings inward."""
    return rot_y(yaw if side < 0 else -yaw) @ rot_x(-pitch)


def face_decals(g, front, parent, mouth="smile", eyes="open"):
    dk, red = (28, 24, 24), (200, 60, 70)

    def d(quads, col):
        g.add([face_quad(front, *q, off=0.03) for q in quads], col, parent=parent)

    if eyes == "closed":
        d([(0.28, 0.42, 0.6, 0.64), (0.58, 0.72, 0.6, 0.64)], dk)
    elif eyes == "happy":
        d([(0.28, 0.33, 0.6, 0.66), (0.33, 0.37, 0.66, 0.7), (0.37, 0.42, 0.6, 0.66),
           (0.58, 0.63, 0.6, 0.66), (0.63, 0.67, 0.66, 0.7), (0.67, 0.72, 0.6, 0.66)], dk)
    elif eyes == "wide":
        d([(0.27, 0.43, 0.5, 0.8), (0.57, 0.73, 0.5, 0.8)], (250, 250, 250))
        d([(0.31, 0.39, 0.56, 0.72), (0.61, 0.69, 0.56, 0.72)], dk)
    else:
        d([(0.31, 0.39, 0.55, 0.75), (0.61, 0.69, 0.55, 0.75)], dk)
    if mouth == "smile":
        d([(0.38, 0.62, 0.24, 0.29), (0.33, 0.38, 0.27, 0.36), (0.62, 0.67, 0.27, 0.36)], dk)
    elif mouth == "flat":
        d([(0.38, 0.62, 0.28, 0.32)], dk)
    elif mouth == "sad":
        d([(0.38, 0.62, 0.3, 0.35), (0.33, 0.38, 0.22, 0.31), (0.62, 0.67, 0.22, 0.31)], dk)
    elif mouth == "o":
        d([(0.44, 0.56, 0.2, 0.34)], dk)
    elif mouth == "open":
        d([(0.38, 0.62, 0.16, 0.36)], dk)
        d([(0.43, 0.57, 0.17, 0.24)], red)
    elif mouth == "laugh":
        d([(0.34, 0.66, 0.15, 0.36)], dk)
        d([(0.36, 0.64, 0.31, 0.35)], (250, 250, 250))
        d([(0.42, 0.58, 0.16, 0.23)], red)
    elif mouth == "scream":
        d([(0.26, 0.74, 0.04, 0.44)], dk)
        d([(0.29, 0.71, 0.38, 0.43)], (250, 250, 250))
        d([(0.36, 0.64, 0.05, 0.18)], red)
    elif mouth == "puff":
        d([(0.44, 0.56, 0.26, 0.29)], dk)


def blocky(g, x, y, z, heading, shirt, pants, hair=None, scale=1.0, walk=0.0, r_arm=(0.0, 0.0), l_arm=(0.0, 0.0),
           look_up=0.0, mouth="smile", eyes="open", bow=None, star=None, cap=None, police=False, cheeks=0.0,
           ily=None, hold=None, long_hair=False, lean=0.0, mustache=False):
    """Yellow-headed blocky character (about 5.4 units tall at scale 1, faces +z before heading).
    hold: (side, color) - a pillow in that hand. ily: side of the hand showing the 'I love you' sign."""
    M = rot_y(heading) @ rot_x(lean)
    T = np.array([x, y, z], np.float32)

    def W(q, R=None, piv=(0, 0, 0)):
        q = np.asarray(q, np.float32)
        if R is not None:
            q = xf(q, R, pivot=piv)
        return xf(q * scale, M, T)

    sw = math.sin(walk) * 0.7 if walk else 0.0
    g.add(W(box(-1.0, 0, -0.5, 0, 2, 0.5), rot_x(sw), (0, 2, 0)), pants)
    g.add(W(box(0, 0, -0.5, 1.0, 2, 0.5), rot_x(-sw), (0, 2, 0)), pants)
    body = W(box(-1.0, 2, -0.5, 1.0, 4, 0.5))
    sb = g.add(body, shirt)
    if star:
        cx, cy = 0.5, 0.55
        pts = []
        for k in range(10):
            a = math.pi / 2 + k * math.pi / 5
            r = 0.26 if k % 2 == 0 else 0.11
            pts.append((cx + r * math.cos(a) * 0.95, cy + r * math.sin(a)))
        f = body[4]
        quads = []
        for k in range(10):
            (a0, c0), (a1, c1) = pts[k], pts[(k + 1) % 10]
            P = lambda a, c: f[0] + (f[3] - f[0]) * a + (f[1] - f[0]) * c + nrm(np.cross(f[1] - f[0], f[2] - f[0])) * 0.03
            quads.append(orient([P(cx, cy), P(a0, c0), P(a1, c1), P(a1, c1)], nrm(np.cross(f[1] - f[0], f[2] - f[0]))))
        g.add(quads, star, parent=sb + 4)
    if police:
        g.add([face_quad(body[4], 0.62, 0.8, 0.55, 0.75, off=0.03)], (240, 200, 60), parent=sb + 4)
        g.add([face_quad(body[4], 0.0, 1.0, 0.0, 0.12, off=0.03)], (30, 30, 34), parent=sb + 4)
    for side, (p, yw) in ((-1, r_arm), (1, l_arm)):
        x0, x1 = (-2.0, -1.0) if side < 0 else (1.0, 2.0)
        piv = ((x0 + x1) / 2, 3.8, 0.0)
        R = _arm_R(side, p, yw)
        g.add(W(box(x0, 2, -0.5, x1, 4, 0.5), R, piv), shirt)
        g.add(W(box(x0 + 0.05, 1.55, -0.45, x1 - 0.05, 2.0, 0.45), R, piv), YEL)
        if ily == side:
            for fx0, fx1, fy0, fy1 in ((-0.4, -0.18, 0.95, 1.6), (0.18, 0.4, 0.95, 1.6)):
                a, b = (x0 + x1) / 2 + fx0, (x0 + x1) / 2 + fx1
                g.add(W(box(a, fy0, -0.12, b, fy1, 0.12), R, piv), YEL)
            tx = x1 if side < 0 else x0
            g.add(W(box(min(tx, tx + side * 0.55), 1.7, -0.12, max(tx, tx + side * 0.55), 1.9, 0.12), R, piv), YEL)
        holds = [hold] if hold and not isinstance(hold[0], tuple) else (hold or [])
        for hs, hc in holds:
            if hs == side:
                g.add(W(box(x0 - 0.5, 0.9, -0.9, x1 + 0.5, 1.7, 0.9), R, piv), hc)
    HR = rot_x(-look_up)
    hp = (0, 4.0, 0)
    head = W(box(-0.7, 4.0, -0.64, 0.7, 5.35, 0.64), HR, hp)
    s0 = g.add(head, YEL)
    face_decals(g, head[4], s0 + 4, mouth, eyes)
    if cheeks > 0.01:
        for sx in (-1, 1):
            a, b = sorted((sx * 0.6, sx * (0.6 + 0.3 * cheeks)))
            g.add(W(box(a, 4.2, 0.0, b, 4.8, 0.62), HR, hp), YEL_D)
        g.add(W(box(-0.5, 4.22, 0.62, 0.5, 4.78, 0.62 + 0.22 * cheeks), HR, hp), YEL)
    if mustache:
        g.add([face_quad(head[4], 0.34, 0.66, 0.36, 0.43, off=0.04)], (60, 40, 30), parent=s0 + 4)
    if hair:
        g.add(W(box(-0.76, 5.2, -0.7, 0.76, 5.62, 0.7), HR, hp), hair)
        g.add(W(box(-0.76, 4.4 if not long_hair else 3.6, -0.72, 0.76, 5.25, -0.5), HR, hp), hair)
        for sx in (-1, 1):
            a, b = sorted((sx * 0.7, sx * 0.78))
            g.add(W(box(a, 4.6 if not long_hair else 3.9, -0.7, b, 5.3, 0.25), HR, hp), hair)
        g.add([face_quad(head[4], 0.0, 1.0, 0.86, 1.0, off=0.03)], hair, parent=s0 + 4)
    if bow:
        for q in (box(0.05, 5.55, -0.16, 0.6, 6.05, 0.16), box(-0.6, 5.55, -0.16, -0.05, 6.05, 0.16),
                  box(-0.14, 5.62, -0.2, 0.14, 5.98, 0.2)):
            g.add(W(xf(q, rot_z(-0.25), pivot=(0, 5.6, 0)) + np.array([0.25, 0, 0], np.float32), HR, hp), bow)
    if cap:
        capb = W(box(-0.78, 5.25, -0.72, 0.78, 5.85, 0.72), HR, hp)
        s1 = g.add(capb, cap)
        g.add(W(box(-0.7, 5.25, 0.7, 0.7, 5.36, 1.35), HR, hp), cap)
        if police:
            g.add([face_quad(capb[4], 0.4, 0.6, 0.2, 0.8, off=0.05)], (240, 200, 60), parent=s1 + 4)


# ---------------------------------------------------------------- props
def cottage(g, x, z, w=10.0, d=8.0, h=6.0, wall=(240, 120, 110), roof=(90, 60, 110), facing=-1, rnd=None):
    """Cottage with a gabled roof; front (door) faces -z if facing=-1 else +z."""
    b = box(x - w / 2, 0, z - d / 2, x + w / 2, h, z + d / 2)
    s = g.add(b, wall)
    fr = 5 if facing < 0 else 4
    g.add([face_quad(b[fr], 0.42, 0.58, 0.0, 0.55, off=0.04)], (110, 70, 50), parent=s + fr)
    g.add([face_quad(b[fr], 0.12, 0.32, 0.45, 0.78, off=0.04), face_quad(b[fr], 0.68, 0.88, 0.45, 0.78, off=0.04)],
          (255, 220, 140), parent=s + fr)
    for f in (2, 3):
        g.add([face_quad(b[f], 0.35, 0.65, 0.45, 0.78, off=0.04)], (255, 220, 140), parent=s + f)
    rh = h + w * 0.32
    a0, a1 = (x - w / 2 - 0.6, h, z - d / 2 - 0.6), (x + w / 2 + 0.6, h, z - d / 2 - 0.6)
    b0, b1 = (x - w / 2 - 0.6, h, z + d / 2 + 0.6), (x + w / 2 + 0.6, h, z + d / 2 + 0.6)
    r0, r1 = (x - w / 2 - 0.6, rh, z), (x + w / 2 + 0.6, rh, z)
    g.add([orient([a0, a1, r1, r0], (0, 0.6, -1)), orient([b0, b1, r1, r0], (0, 0.6, 1))], roof)
    g.add([orient([a0, r0, b0, b0], (-1, 0, 0)), orient([a1, r1, b1, b1], (1, 0, 0))], wall)
    g.add(box(x + w * 0.22, h + 1.0, z - 1.0, x + w * 0.22 + 1.2, rh + 0.6, z + 0.2), (150, 90, 80))


def lamp_post(g, x, z, lit=False):
    g.add(box(x - 0.15, 0, z - 0.15, x + 0.15, 6.2, z + 0.15), (60, 60, 70))
    g.add(box(x - 0.5, 6.2, z - 0.5, x + 0.5, 6.9, z + 0.5), (255, 226, 150) if lit else (230, 220, 200), emis=lit)
    g.add(box(x - 0.6, 6.9, z - 0.6, x + 0.6, 7.1, z + 0.6), (60, 60, 70))


def sign(g, crossed=0.0):
    """Town sign 'HUSHVALE / NO / SCREAMING.' (portrait format); crossed > 0: red X over the rule and a new board
    'SCREAM IF YOU MUST.' below it."""
    x, _, z = SIGN
    M = rot_y(SIGN_YAW)
    T = np.array([x, 0, z], np.float32)

    def W(q):
        return xf(q, M, T)

    for px in (-4.0, 4.0):
        g.add(W(box(px - 0.3, 0, -0.85, px + 0.3, 13.0, -0.3)), (120, 90, 70))
    board = W(box(-5.2, 4.2, -0.25, 5.2, 13.4, 0.25))
    s = g.add(board, (40, 130, 96))
    n = M @ np.array([0, 0, 1], np.float32)
    cen = (board[4][0] + board[4][2]) / 2
    g.add([face_quad(board[4], 0.04, 0.96, 0.03, 0.97, off=0.03)], (252, 246, 228), parent=s + 4)
    text_on(g, s + 4, cen, n, [("HUSHVALE", 0.19, 2.75, (40, 130, 96)), ("NO", 0.26, 0.05, (210, 46, 60)),
                               ("SCREAMING.", 0.15, -2.4, (210, 46, 60))], off=0.05)
    if crossed > 0:
        k = crossed
        for sgn in (1, -1):
            a = np.array([-4.6 * k, (-1.25 - 2.3 * k * sgn), 0.0], np.float32) + np.array([0, 0, 0], np.float32)
            bb = np.array([4.6 * k, (-1.25 + 2.3 * k * sgn), 0.0], np.float32)
            dvec = nrm(bb - a)
            pvec = np.array([-dvec[1], dvec[0], 0.0], np.float32) * 0.32
            cc = np.array([0, 8.8, 0.36], np.float32)
            q = np.array([cc + a - pvec, cc + bb - pvec, cc + bb + pvec, cc + a + pvec], np.float32)
            g.add([W(np.array([orient(q, (0, 0, 1))]))[0]], (220, 36, 48))
        nb = W(box(-4.8, 0.9, 0.35, 4.8, 4.0, 0.55))
        s2 = g.add(nb, (255, 226, 90))
        cen2 = (nb[4][0] + nb[4][2]) / 2
        text_on(g, s2 + 4, cen2, n, [("SCREAM IF", 0.15, 0.7, (200, 36, 60)), ("YOU MUST.", 0.15, -0.7, (200, 36, 60))])


def noise_meter(g, level=0.0, broken=0.0, t=0.0):
    """Pole with a box display: six bars (green..red) lit up to 'level' (0..1). broken: flying pieces handled outside."""
    x, _, z = METER
    g.add(box(x - 0.2, 0, z - 0.2, x + 0.2, 6.6, z + 0.2), (90, 94, 104))
    if broken > 0:
        return
    b = box(x - 1.4, 6.6, z - 0.5, x + 1.4, 9.0, z + 0.5)
    s = g.add(b, (60, 64, 76))
    cols = [(70, 220, 90), (70, 220, 90), (250, 220, 60), (250, 170, 50), (240, 60, 50), (240, 60, 50)]
    for f in (5, 4):
        for i, c in enumerate(cols):
            on = level > (i + 0.5) / 6
            a = 0.08 + i * 0.145
            g.add([face_quad(b[f], a, a + 0.11, 0.25, 0.85, off=0.04)], c if on else tuple(v // 4 for v in c),
                  emis=on, parent=s + f)
    lab = box(x - 1.2, 5.6, z - 0.55, x + 1.2, 6.4, z + 0.55)
    s2 = g.add(lab, (250, 244, 226))
    for f, nvec in ((5, (0, 0, -1)), (4, (0, 0, 1))):
        cen = (lab[f][0] + lab[f][2]) / 2
        text_on(g, s2 + f, cen, nvec, [("QUIET", 0.1, 0.0, (200, 50, 60))])


def meter_debris(g, bills, k, seed=3):
    """Exploding meter: pieces fly out, sparks, smoke (k 0..1)."""
    x, _, z = METER
    rnd = random.Random(seed)
    for _ in range(14):
        d = np.array([rnd.uniform(-1, 1), rnd.uniform(0.2, 1.4), rnd.uniform(-1, 1)], np.float32)
        p = np.array([x, 7.8, z], np.float32) + d * 9 * k + np.array([0, -14 * k * k, 0], np.float32)
        if p[1] < 0.2:
            p[1] = 0.2
        s = rnd.uniform(0.25, 0.5)
        col = rnd.choice(((60, 64, 76), (240, 60, 50), (70, 220, 90), (250, 220, 60)))
        g.add(xf(box(-s, -s, -s, s, s, s), rot_x(k * rnd.uniform(4, 12)) @ rot_y(k * rnd.uniform(3, 9)), t=p), col)
    for _ in range(30):
        d = np.array([rnd.uniform(-1, 1), rnd.uniform(-0.3, 1.2), rnd.uniform(-1, 1)], np.float32)
        p = np.array([x, 7.8, z], np.float32) + d * 6 * k
        bills.append((tuple(p), 0.12 + 0.1 * (1 - k), (255, 230, 120), True))
    for _ in range(12):
        d = np.array([rnd.uniform(-1, 1), rnd.uniform(0.3, 1.0), rnd.uniform(-1, 1)], np.float32)
        p = np.array([x, 7.8, z], np.float32) + d * 3 * k + np.array([0, 3 * k, 0], np.float32)
        bills.append((tuple(p), 0.6 + 1.2 * k, (120, 120, 130), False))


def railroad(g, lights_on=False):
    """Tracks along z at x = RX, crossing with the main street, crossing signals (lights off)."""
    rnd = random.Random(2)
    for zz in np.arange(-400, 400, 1.3):
        g.add([[(RX - 1.6, 0.06, zz), (RX - 1.6, 0.06, zz + 0.55), (RX + 1.6, 0.06, zz + 0.55),
                (RX + 1.6, 0.06, zz)]], (120, 86, 60) if rnd.random() < 0.8 else (104, 74, 52))
    g.add([[(RX - 2.2, 0.03, -400), (RX - 2.2, 0.03, 400), (RX + 2.2, 0.03, 400), (RX + 2.2, 0.03, -400)]],
          (150, 136, 120), ground=True)
    for rx in (RX - 0.75, RX + 0.75):
        for z0 in np.arange(-400, 400, 40):
            g.add(box(rx - 0.09, 0.06, z0, rx + 0.09, 0.3, z0 + 40), (176, 180, 190))
    for sx, sz in ((RX - 3.6, 6.8), (RX + 3.6, -6.8)):
        g.add(box(sx - 0.15, 0, sz - 0.15, sx + 0.15, 5.8, sz + 0.15), (230, 230, 236))
        for a in (0.62, -0.62):
            q = xf(box(-1.6, -0.18, -0.06, 1.6, 0.18, 0.06), rot_z(a), t=(sx, 5.2, sz - 0.25 * np.sign(sz)))
            g.add(q, (250, 250, 250))
        g.add(box(sx - 0.9, 3.4, sz - 0.2, sx + 0.9, 4.0, sz + 0.2), (40, 40, 44))
        for lx in (-0.5, 0.5):
            on = lights_on
            g.add(box(sx + lx - 0.28, 3.42, sz - 0.3, sx + lx + 0.28, 3.98, sz + 0.3),
                  (255, 60, 50) if on else (90, 30, 30), emis=on)


def train(g, z_front, x=RX):
    """Blocky train heading toward -z; z_front is the nose position."""
    zf = z_front
    body = (220, 60, 50)
    g.add(box(x - 1.8, 0.9, zf + 0.0, x + 1.8, 4.6, zf + 14.0), body)
    g.add(box(x - 1.85, 2.2, zf - 0.05, x + 1.85, 2.8, zf + 14.0), (250, 210, 60))
    g.add(box(x - 1.6, 4.6, zf + 6.0, x + 1.6, 6.0, zf + 13.0), (200, 50, 44))
    g.add(box(x - 1.9, 6.0, zf + 5.8, x + 1.9, 6.3, zf + 13.2), (60, 60, 66))
    f = box(x - 1.8, 0.9, zf, x + 1.8, 4.6, zf + 14.0)
    s = g.add(f[5:6], body)
    g.add([face_quad(f[5], 0.3, 0.7, 0.62, 0.9, off=0.04)], (120, 170, 220), parent=s)
    g.add(box(x - 0.5, 3.6, zf - 0.3, x + 0.5, 4.3, zf), (255, 250, 220), emis=True)
    g.add([orient([(x - 1.8, 0.9, zf), (x + 1.8, 0.9, zf), (x + 1.8, 0.2, zf - 1.4), (x - 1.8, 0.2, zf - 1.4)],
                  (0, 0.6, -1))], (60, 60, 66))
    for k in range(4):
        z0 = zf + 15.0 + k * 13.0
        col = ((60, 110, 190), (240, 170, 50), (90, 170, 110), (160, 90, 180))[k]
        g.add(box(x - 1.8, 0.9, z0, x + 1.8, 4.4, z0 + 12.0), col)
        g.add(box(x - 1.85, 2.5, z0 + 1.0, x + 1.85, 3.5, z0 + 11.0), (250, 240, 200), emis=False)
    for k in range(10):
        z0 = zf + 1.5 + k * 6.2
        for sx in (-1, 1):
            g.add(box(x + sx * 1.9 - 0.15, 0.2, z0, x + sx * 1.9 + 0.15, 1.2, z0 + 1.2), (30, 30, 34))
    return (x, 3.95, zf - 0.35)


def feather(g, p, t, s=1.0):
    """Small yellow feather (two quads, flutters)."""
    p = np.asarray(p, np.float32)
    R = rot_z(0.6 * math.sin(t * 5)) @ rot_y(t * 2.0) @ rot_x(0.3 * math.sin(t * 3.3))
    pts = [np.array(v, np.float32) * s for v in ((0, 0, -0.9), (0.28, 0, -0.2), (0.2, 0, 0.6), (0, 0, 0.9),
                                                  (-0.2, 0, 0.6), (-0.28, 0, -0.2))]
    pts = [R @ v + p for v in pts]
    up = R @ np.array([0, 1, 0], np.float32)
    for sgn in (1, -1):
        quads = [orient([pts[0], pts[1], pts[2], pts[3]], up * sgn), orient([pts[0], pts[3], pts[4], pts[5]], up * sgn)]
        g.add(quads, (255, 214, 40) if sgn > 0 else (240, 190, 30))
    g.add(beam(pts[0], pts[3] + (pts[3] - pts[0]) * 0.15, 0.05), (250, 240, 200))


def table(g, x, z, w=6.0, d=3.4, h=2.6, col=(196, 140, 90)):
    g.add(box(x - w / 2, h - 0.3, z - d / 2, x + w / 2, h, z + d / 2), col)
    for sx in (-1, 1):
        for sz in (-1, 1):
            g.add(box(x + sx * (w / 2 - 0.5) - 0.2, 0, z + sz * (d / 2 - 0.4) - 0.2, x + sx * (w / 2 - 0.5) + 0.2,
                      h - 0.3, z + sz * (d / 2 - 0.4) + 0.2), tuple(int(c * 0.8) for c in col))


def pizza(g, x, y, z, r=1.4, slices_gone=0):
    crust, cheese, pep = (220, 160, 80), (255, 210, 90), (200, 50, 40)
    n = 8
    pts = [(x + r * math.cos(k * 2 * math.pi / n), z + r * math.sin(k * 2 * math.pi / n)) for k in range(n)]
    for k in range(slices_gone, n):
        (x0, z0), (x1, z1) = pts[k], pts[(k + 1) % n]
        g.add([tri((x, y + 0.08, z), (x0, y + 0.08, z0), (x1, y + 0.08, z1))], cheese)
        g.add(beam((x0, y + 0.1, z0), (x1, y + 0.1, z1), 0.25, 0.22), crust)
        mx, mz = x + (x0 + x1 - 2 * x) * 0.32, z + (z0 + z1 - 2 * z) * 0.32
        g.add([[(mx - 0.14, y + 0.1, mz - 0.14), (mx - 0.14, y + 0.1, mz + 0.14), (mx + 0.14, y + 0.1, mz + 0.14),
                (mx + 0.14, y + 0.1, mz - 0.14)]], pep)
    g.add(box(x - r - 0.2, y - 0.02, z - r - 0.2, x + r + 0.2, y + 0.05, z + r + 0.2), (180, 140, 100))


def cake(g, x, y, z, t=0.0, bills=None):
    g.add(box(x - 0.9, y, z - 0.9, x + 0.9, y + 0.8, z + 0.9), (250, 170, 200))
    g.add(box(x - 0.6, y + 0.8, z - 0.6, x + 0.6, y + 1.3, z + 0.6), (255, 245, 240))
    for k in range(5):
        cx, cz = x - 0.4 + k * 0.2, z + (0.2 if k % 2 else -0.2)
        g.add(box(cx - 0.04, y + 1.3, cz - 0.04, cx + 0.04, y + 1.65, cz + 0.04), (120, 180, 255))
        if bills is not None:
            bills.append(((cx, y + 1.75 + 0.02 * math.sin(t * 15 + k), cz), 0.07, (255, 210, 90), True))


def ground_and_street(seed=6):
    rnd = random.Random(seed)
    g = Geo()
    T = 40.0
    for i in range(-10, 12):
        for j in range(-10, 10):
            x0, z0 = i * T, j * T
            g.add([[(x0, 0, z0), (x0, 0, z0 + T), (x0 + T, 0, z0 + T), (x0 + T, 0, z0)]], rnd.choice(GRASS),
                  ground=True)
    top = g.n
    g.add([[(-400, 0.02, -5), (-400, 0.02, 5), (470, 0.02, 5), (470, 0.02, -5)]], (78, 78, 88), ground=True)
    for sz in (-1, 1):
        g.add([[(-400, 0.04, sz * 5), (-400, 0.04, sz * 7.5), (470, 0.04, sz * 7.5), (470, 0.04, sz * 5)][::(1 if sz > 0 else -1)]],
              (196, 186, 176), ground=True)
    lines = []
    for k in np.arange(-400, 470, 8):
        lines.append([(k, 0.05, -0.2), (k, 0.05, 0.2), (k + 4, 0.05, 0.2), (k + 4, 0.05, -0.2)])
    g.add(lines, (250, 230, 120), parent=top)
    return g


def town(seed=8):
    """Static town: ground, street, cottages, trees, lamps, railroad, and fields beyond."""
    rnd = random.Random(seed)
    g = ground_and_street()
    walls = [(240, 120, 110), (110, 200, 210), (250, 210, 90), (150, 210, 130), (240, 160, 200), (130, 160, 240),
             (250, 170, 110)]
    roofs = [(90, 60, 110), (180, 70, 60), (60, 90, 140), (120, 70, 50)]
    for side in (-1, 1):
        x = -110.0
        while x < 100:
            w = rnd.uniform(9, 13)
            if not (side > 0 and -52 < x + w and x < -18):
                cottage(g, x + w / 2, side * rnd.uniform(15, 18), w, rnd.uniform(7, 9), rnd.uniform(5, 7.5),
                        rnd.choice(walls), rnd.choice(roofs), facing=-side, rnd=rnd)
            if rnd.random() < 0.7:
                tree(g, x + w + 1.5, side * rnd.uniform(10, 12), s=rnd.uniform(0.8, 1.1))
            x += w + rnd.uniform(4, 7)
    for x in np.arange(-100, 110, 24):
        for sz in (-1, 1):
            lx = x + (6 if sz > 0 else 18)
            if sz > 0 and -48 < lx < -20:
                continue
            lamp_post(g, lx, sz * 6.8)
    for _ in range(60):
        x, z = rnd.uniform(130, 420), rnd.uniform(-300, 300)
        tree(g, x, z, s=rnd.uniform(1.0, 1.6))
    for _ in range(50):
        x, z = rnd.uniform(-380, 100), rnd.choice((-1, 1)) * rnd.uniform(40, 300)
        tree(g, x, z, s=rnd.uniform(1.0, 1.6))
    railroad(g)
    return g.arrays()


_TOWN = None


def town_cached():
    global _TOWN
    if _TOWN is None:
        _TOWN = town()
    return _TOWN
