#!/usr/bin/env python3
"""Szenen für "Unsere Stadt fing an zu schweben" (3D-Block-Stil, Hochformat)."""
import math
import random

import numpy as np

import blk_world as bw
from blk3d import Cam, Geo, box, merge, person, render, sky
from toon_engine import ease

STADT, FELS, LAND = bw.stadt(), bw.fels(), bw.land()
FELS_MAXY = FELS[0][..., 1].max(1)
KIDS = [((220, 60, 50), (40, 50, 90), (250, 210, 160), (70, 45, 30)),
        ((60, 140, 220), (60, 60, 70), (200, 150, 110), (30, 20, 15)),
        ((250, 200, 40), (70, 90, 150), (250, 220, 180), (220, 180, 90)),
        ((80, 180, 90), (50, 50, 60), (150, 100, 70), (20, 15, 10))]
ADULTS = [(200, 90, 120), (90, 110, 160), (230, 230, 235), (120, 160, 90), (160, 120, 200), (240, 160, 80)]
DAY = ((88, 160, 238), (205, 228, 250))
DUSK = ((60, 50, 110), (250, 150, 110))
NIGHT = ((8, 10, 30), (30, 40, 80))
SPACE = ((2, 2, 12), (16, 22, 56))


def mixc(a, b, k):
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


def lerp3(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def kid(g, i, x, z, heading, walk=0.0, arms_up=0.0, look_up=0.0, y=0.0):
    shirt, pants, skin, hair = KIDS[i]
    person(g, x, y, z, heading, shirt, pants, skin, hair, walk=walk, arms_up=arms_up, scale=0.8, look_up=look_up)


class Shot:
    """Eine Kameraeinstellung. Unterklassen setzen Parameter und zeichnen Zusätze in extra()."""
    alt = (0.0, 0.0)
    keys = [(0, (300, 120, 300), (0, 0, 0)), (1, (300, 120, 300), (0, 0, 0))]
    fov = 62
    lights = (0.0, 0.0)
    sky0, sky1 = DAY, DAY
    stars = (0.0, 0.0)
    clouds_dark = False
    hard_in = False

    def __init__(self, s, e, segs, **kw):
        self.s, self.e, self.segs = s, e, segs
        self.setup()

    def setup(self):
        pass

    def u(self, t):
        return min(1.0, max(0.0, (t - self.s) / max(1e-3, self.e - self.s)))

    def camera(self, u):
        ks = self.keys
        for (u0, p0, t0), (u1, p1, t1) in zip(ks, ks[1:]):
            if u <= u1:
                k = ease((u - u0) / max(1e-3, u1 - u0))
                return lerp3(p0, p1, k), lerp3(t0, t1, k)
        return ks[-1][1], ks[-1][2]

    def alt_at(self, u):
        return self.alt[0] + (self.alt[1] - self.alt[0]) * ease(u)

    def extra(self, g, t, u, alt, bills, glows):
        pass

    def frame(self, t):
        u = self.u(t)
        alt = self.alt_at(u)
        pos, tgt = self.camera(u)
        cam = Cam(pos, tgt, self.fov)
        k = ease(u)
        top, bot = mixc(self.sky0[0], self.sky1[0], k), mixc(self.sky0[1], self.sky1[1], k)
        st = self.stars[0] + (self.stars[1] - self.stars[0]) * k
        g = Geo()
        bills, glows = [], []
        self.extra(g, t, u, alt, bills, glows)
        A = STADT
        if alt > 0.5:
            F = FELS
            if pos[1] > -alt:
                keep = FELS_MAXY > -alt
                F = [a[keep] for a in FELS]
            A = merge(A, F)
            if alt > 125 or pos[1] < -alt:
                cg = Geo()
                gl = getattr(self, "glow", 1.0)
                bw.kristall(cg, -116, t * 0.6, glow=gl)
                A = merge(A, cg.arrays())
                glows.append(((0, -116, 0), 3.5, (180, 90, 255), 35 * gl))
        dyn = g.arrays()
        if dyn is not None:
            A = merge(A, dyn)
        if alt < 2500:
            Ls = list(LAND)
            Ls[0] = LAND[0] + np.array([0, -alt, 0], np.float32)
            A = merge(A, Ls)
        bills += bw.wolken(alt, t, dark=self.clouds_dark)
        lum = sum(top) / 3 / 255
        fog = mixc(bot, (200, 220, 240), 0.3)
        lights = self.lights[0] + (self.lights[1] - self.lights[0]) * k
        img = render(A, cam, sky(top, bot, st), amb=0.35 + 0.25 * min(1, lum * 2), diff=0.6 * min(1, lum * 2.5) + 0.05,
                     fog=fog, lights_on=lights, bills=bills, glows=glows, occ=(0, bw.HS))
        return img


# ================================================================ 1-8
class Hook(Shot):
    alt = (0.0, 40.0)
    keys = [(0, (330, 150, 260), (0, 10, 0)), (1, (250, 110, 340), (0, 0, 0))]

    def extra(self, g, t, u, alt, bills, glows):
        rnd = random.Random(int(t * 10))
        if 0.05 < u < 0.7:
            for _ in range(40):
                a = rnd.uniform(0, 2 * math.pi)
                r = bw.HS * rnd.uniform(1.0, 1.25)
                bills.append(((r * math.cos(a), -alt + rnd.uniform(0, 12), r * math.sin(a)), rnd.uniform(3, 8),
                              (170, 150, 120), False))


class Steigen(Shot):
    alt = (40.0, 700.0)
    keys = [(0, (260, 10, 280), (0, -10, 0)), (1, (300, -60, 260), (0, -30, 0))]

    def alt_at(self, u):
        return 40 + 660 * u ** 2.2


class Flugzeug(Shot):
    alt = (700.0, 700.0)
    keys = [(0, (200, -150, 190), (0, -140, 0)), (1, (160, -170, 220), (0, -150, 0))]

    def extra(self, g, t, u, alt, bills, glows):
        bw.flugzeug(g, -420 + 840 * u, -205, 30)


def polizei(g, x, z, t):
    g.add(box(x - 4, 0.6, z - 1.6, x + 4, 2.4, z + 1.6), (240, 242, 246))
    g.add(box(x - 2, 2.4, z - 1.4, x + 1.6, 3.6, z + 1.4), (230, 232, 238))
    g.add(box(x - 4.05, 1.3, z - 1.65, x + 4.05, 1.8, z + 1.65), (50, 100, 200))
    on = int(t * 6) % 2
    g.add(box(x - 0.9, 3.6, z - 1.0, x, 4.1, z + 1.0), (255, 40, 40) if on else (90, 20, 20), emis=bool(on))
    g.add(box(x, 3.6, z - 1.0, x + 0.9, 4.1, z + 1.0), (40, 80, 255) if not on else (20, 30, 90), emis=not on)
    for dx in (-2.6, 2.6):
        for dz in (-1.7, 1.7):
            g.add(box(x + dx - 0.7, 0, z + dz - 0.3, x + dx + 0.7, 1.2, z + dz + 0.3), (30, 30, 34))


class Strasse(Shot):
    alt = (700.0, 700.0)
    keys = [(0, (-70, 7, -15), (0, 14, -15)), (1, (-58, 6, -15), (0, 16, -15))]

    def extra(self, g, t, u, alt, bills, glows):
        rnd = random.Random(3)
        for i in range(9):
            x, z = rnd.uniform(-40, -5), -15 + rnd.uniform(-3.5, 3.5)
            person(g, x, 0, z, rnd.uniform(-1, 1) - math.pi / 2, ADULTS[i % 6], look_up=0.6)
        cx = -10 + 30 * u
        polizei(g, cx, -17, t)
        glows.append(((cx, 4, -17), 1.5, (255, 60, 60) if int(t * 6) % 2 else (60, 90, 255), 60))


class Freunde(Shot):
    alt = (700.0, 700.0)
    keys = [(0, (-12, 5.5, -13), (-36, 4, -15)), (1, (-16, 5, -14), (-34, 4, -15))]

    def extra(self, g, t, u, alt, bills, glows):
        for i in range(4):
            x = -44 + 14 * u + (i % 2) * 2.5
            kid(g, i, x, -15 + (i - 1.5) * 2.2, math.pi / 2, walk=t * 7 + i)


class Rand(Shot):
    alt = (700.0, 700.0)
    keys = [(0, (55, 12, -15), (100, -24, -15)), (1, (58, 11.5, -15), (104, -40, -15))]

    def extra(self, g, t, u, alt, bills, glows):
        for i in range(4):
            kid(g, i, 73.0 - (i % 2) * 1.5, -18.3 + i * 2.2, math.pi / 2, look_up=-0.5)


class Kristall(Shot):
    alt = (700.0, 700.0)
    keys = [(0, (110, -170, 80), (0, -100, 0)), (1, (60, -180, 110), (0, -110, 0))]
    glow = 1.4


class Lichter(Shot):
    alt = (700.0, 980.0)
    keys = [(0, (240, 140, 230), (0, 10, 0)), (0.6, (260, 60, 260), (0, -10, 0)), (1, (300, -70, 250), (0, -40, 0))]
    lights = (0.0, 1.0)
    sky0, sky1 = DUSK, NIGHT
    clouds_dark = True
    stars = (0.0, 0.7)

    def setup(self):
        self.glow = 1.0

    def frame(self, t):
        self.glow = 0.8 + 1.4 * self.u(t)
        return super().frame(t)
