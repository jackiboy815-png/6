#!/usr/bin/env python3
"""Szenen 9-17 für "Unsere Stadt fing an zu schweben"."""
import math
import random

import blk_world as bw
from blk3d import person
from blk_scenes import ADULTS, DAY, NIGHT, SPACE, Shot, kid
from toon_engine import ease


def schnee(t, cx, cz, bills, n=180, seed=2):
    rnd = random.Random(seed)
    for _ in range(n):
        x, z = cx + rnd.uniform(-45, 45), cz + rnd.uniform(-45, 45)
        y = (rnd.uniform(0, 50) - t * 7) % 50
        bills.append(((x + math.sin(t + x) * 1.5, y, z), rnd.uniform(0.12, 0.3), (250, 250, 255), True))


class Kalt(Shot):
    clouds_dark = True
    alt = (980.0, 1000.0)
    keys = [(0, (10, 5, -11), (-12, 5, -15)), (1, (4, 4.5, -13), (-12, 6, -15))]
    lights = (1.0, 1.0)
    sky0, sky1 = NIGHT, SPACE
    stars = (0.8, 1.2)
    glow = 2.0

    def extra(self, g, t, u, alt, bills, glows):
        for i in range(4):
            j = math.sin(t * 40 + i) * 0.08
            kid(g, i, -12 + (i % 2) * 2 + j, -18.5 + i * 2.2, math.pi / 2, arms_up=0.12)
        schnee(t, -5, -15, bills)


class Idee(Shot):
    clouds_dark = True
    alt = (1000.0, 1000.0)
    keys = [(0, (-2, 7.5, -8), (-10, 4.5, -15)), (1, (-4, 6.5, -10), (-10, 5, -15))]
    lights = (1.0, 1.0)
    sky0, sky1 = SPACE, SPACE
    stars = (1.2, 1.2)
    glow = 2.0

    def extra(self, g, t, u, alt, bills, glows):
        for i in range(4):
            a = i * math.pi / 2 + 0.4
            x, z = -10 + 2.4 * math.cos(a), -15 + 2.4 * math.sin(a)
            kid(g, i, x, z, math.atan2(-math.cos(a), -math.sin(a)), arms_up=0.3 if u > 0.5 else 0.0)
        if u > 0.45:
            k = ease((u - 0.45) / 0.15)
            bills.append(((-10, 9.0, -15), 0.35 * k, (255, 230, 120), True))
            glows.append(((-10, 9.0, -15), 0.4, (255, 220, 120), 50 * k))
        schnee(t, -10, -15, bills, 120)


class Rennen(Shot):
    clouds_dark = True
    alt = (1000.0, 1000.0)
    lights = (1.0, 1.0)
    sky0, sky1 = SPACE, SPACE
    stars = (1.2, 1.2)
    glow = 2.0

    def zk(self, u):
        return -60 + 104 * u

    def camera(self, u):
        z = self.zk(u)
        return (45.0, 6.0, z - 15), (45.0, 4.5, z + 12)

    def extra(self, g, t, u, alt, bills, glows):
        z = self.zk(u)
        for i in range(4):
            kid(g, i, 43 + (i % 2) * 3.2, z - (i // 2) * 3 - i * 0.6, 0.0, walk=t * 12 + i * 1.3)
        on = int(t * 2) % 2
        for cx in (62.0, 68.0):
            if on:
                bills.append(((cx, 35.4, 60.0), 0.7, (255, 40, 40), True))
                glows.append(((cx, 35.4, 60.0), 0.8, (255, 60, 60), 70))


class Hebel(Shot):
    clouds_dark = True
    alt = (1000.0, 1000.0)
    keys = [(0, (43, 6.5, 68), (50.6, 3.5, 60)), (1, (44.5, 6, 66.5), (50.6, 3.5, 60))]
    lights = (1.0, 1.0)
    sky0, sky1 = SPACE, SPACE
    stars = (1.2, 1.2)
    glow = 2.0

    def extra(self, g, t, u, alt, bills, glows):
        down = ease((u - 0.5) / 0.25)
        kid(g, 0, 48.3, 59.0, math.pi / 2, arms_up=0.75 - 0.45 * down)
        kid(g, 1, 44.0, 63.5, math.pi * 0.7, look_up=0.2)
        bw.hebel(g, down)
        if down > 0.95 and u < 0.9:
            rnd = random.Random(int(t * 20))
            for _ in range(14):
                p = (50.0 + rnd.uniform(-1.5, 0.3), 3.5 + rnd.uniform(-1.5, 2.5), 60 + rnd.uniform(-2, 2))
                bills.append((p, 0.12, (255, 240, 140), True))
            glows.append(((50.0, 4.0, 60.0), 1.5, (255, 230, 140), 140))


class Dunkel(Shot):
    clouds_dark = True
    alt = (1000.0, 1000.0)
    keys = [(0, (260, 120, 250), (0, 5, 0)), (1, (230, 80, 280), (0, 0, 0))]
    sky0, sky1 = SPACE, SPACE
    stars = (1.2, 1.4)

    def frame(self, t):
        k = ease((self.u(t) - 0.12) / 0.35)
        self.lights = (1 - k, 1 - k)
        self.glow = 2.0 - 1.7 * k
        return super().frame(t)


class Sinken(Shot):
    clouds_dark = True
    alt = (260.0, 0.0)
    sky0, sky1 = SPACE, NIGHT
    stars = (1.2, 1.0)
    glow = 0.3

    def alt_at(self, u):
        return 260 * (1 - ease(u / 0.92))

    def camera(self, u):
        a = self.alt_at(u)
        return (330.0, 150.0 - a, 300.0), (0.0, 30.0 - a * 0.6, 0.0)

    def extra(self, g, t, u, alt, bills, glows):
        if u > 0.85:
            rnd = random.Random(int(t * 8))
            for _ in range(60):
                a = rnd.uniform(0, 2 * math.pi)
                r = bw.HS * rnd.uniform(0.95, 1.3)
                bills.append(((r * math.cos(a), rnd.uniform(0, 14) * (1 - (u - 0.85) * 4), r * math.sin(a)),
                              rnd.uniform(3, 7), (140, 130, 120), False))


def dachleute(g, bills, glows, t, n=12):
    roofs = sorted(bw.ROOFS, key=lambda r: -r[1])[:n]
    for i, (x, y, z, s) in enumerate(roofs):
        person(g, x, y, z, i * 1.3, ADULTS[i % 6], look_up=0.5, scale=0.9)
        cp = (x + 1.6 * math.sin(i * 1.3), y + 3.0, z + 1.6 * math.cos(i * 1.3))
        fl = 0.9 + 0.1 * math.sin(t * 13 + i)
        bills.append((cp, 0.35 * fl, (255, 200, 90), True))
        glows.append((cp, 1.4, (255, 180, 80), 70 * fl))


class Regel(Shot):
    clouds_dark = True
    alt = (0.0, 0.0)
    keys = [(0, (150, 80, 160), (0, 15, 0)), (1, (110, 60, 130), (0, 20, 0))]
    sky0, sky1 = NIGHT, NIGHT
    stars = (1.2, 1.4)

    def extra(self, g, t, u, alt, bills, glows):
        dachleute(g, bills, glows, t)


class Sterne(Shot):
    clouds_dark = True
    alt = (0.0, 0.0)
    sky0, sky1 = NIGHT, SPACE
    stars = (1.4, 2.4)

    def setup(self):
        x, y, z, s = sorted(bw.ROOFS, key=lambda r: -r[1])[0]
        self.roof = (x, y, z)

    def camera(self, u):
        x, y, z = self.roof
        k = ease(u)
        return (x + 9 - 3 * k, y + 5 + 2 * k, z + 9 - 3 * k), (x - 40 * k, y + 3 + 140 * k, z - 50 * k)

    def extra(self, g, t, u, alt, bills, glows):
        x, y, z = self.roof
        for i in range(4):
            kid(g, i, x - 3 + i * 2, z + (i % 2), math.pi * 0.25, y=y, look_up=0.8)
        dachleute(g, bills, glows, t, 8)
        if 0.5 < u < 0.8:
            k = (u - 0.5) / 0.3
            p = (x - 300 + 500 * k, y + 380 - 120 * k, z - 420)
            bills.append((p, 2.2, (255, 255, 255), True))
            glows.append((p, 6, (220, 230, 255), 120))


class Outro(Shot):
    keys = [(0, (300, 140, 280), (0, 10, 0)), (1, (340, 110, 220), (0, 5, 0))]
    sky0, sky1 = ((70, 60, 130), (250, 170, 120)), DAY

    def alt_at(self, u):
        return 4 * math.sin(math.pi * min(1.0, max(0.0, (u - 0.8) / 0.15)))
