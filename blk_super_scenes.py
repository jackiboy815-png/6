#!/usr/bin/env python3
"""Szenen für "In dieser Stadt bekommt jeder mit 13 eine Superkraft" (3D-Block-Stil, Hochformat)."""
import math
import random

import numpy as np

import blk_garden as G
import blk_super as S
from blk3d import Cam, Geo, merge, person, render, sky
from toon_engine import back, ease

DAY = ((88, 160, 238), (205, 228, 250))
GLOOM = ((112, 120, 142), (186, 190, 204))
GOLD = ((92, 118, 204), (255, 198, 146))
S.KIDS.update({"k1": ((80, 180, 90), (50, 50, 60), (150, 100, 70), (20, 15, 10)),
               "k2": ((240, 140, 60), (60, 60, 90), (246, 200, 160), (120, 70, 40))})


def mixc(a, b, k):
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


def lerp3(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def clip01(x):
    return min(1.0, max(0.0, x))


class SShot:
    keys = [(0, (200, 120, 200), (0, 0, 0)), (1, (200, 120, 200), (0, 0, 0))]
    fov = 62.0
    sky0, sky1 = DAY, DAY
    clouds = True
    sun = 1.0
    light = (0.45, 0.85, 0.3)
    amb, diff = 0.5, 0.55
    hard_in = False

    def __init__(self, s, e, segs, **kw):
        self.s, self.e, self.segs = s, e, segs
        self.lines = []

    def u(self, t):
        return clip01((t - self.s) / max(1e-3, self.e - self.s))

    def line_t(self, who):
        """Start der ersten Zeile von 'who' in dieser Szene (oder None)."""
        for sg in self.lines:
            if sg["who"] == who:
                return sg["s"]
        return None

    def talking(self, t, who):
        return any(sg["who"] == who and sg["s"] <= t <= sg["e"] for sg in self.lines)

    def camera(self, u):
        ks = self.keys
        for (u0, p0, t0), (u1, p1, t1) in zip(ks, ks[1:]):
            if u <= u1:
                k = ease((u - u0) / max(1e-3, u1 - u0))
                return lerp3(p0, p1, k), lerp3(t0, t1, k)
        return ks[-1][1], ks[-1][2]

    def extra(self, g, t, u, bills, glows):
        pass

    def frame(self, t):
        u = self.u(t)
        pos, tgt = self.camera(u)
        cam = Cam(pos, tgt, self.fov)
        city, land = S.world()
        A = merge(city, land)
        g = Geo()
        bills, glows = [], []
        self.extra(g, t, u, bills, glows)
        dyn = g.arrays()
        if dyn is not None:
            A = merge(A, dyn)
        if self.clouds:
            bills += G.cloud_set("ring", t)
        if self.sun:
            G.sun(bills, glows, self.sun)
        k = ease(u)
        top, bot = mixc(self.sky0[0], self.sky1[0], k), mixc(self.sky0[1], self.sky1[1], k)
        fog = mixc(bot, (205, 225, 245), 0.3)
        return render(A, cam, sky(top, bot), light=self.light, amb=self.amb, diff=self.diff, fog=fog, fog_near=250,
                      fog_far=1600, bills=bills, glows=glows, occ=(0, 900))


def trail(bills, path, t, col, n=8, dt=0.05, start=1):
    for k in range(start, n + 1):
        p = path(t - k * dt)
        bills.append((tuple(p), 0.26 * (1 - k / (n + 1)) + 0.05, col, True))


def heading_of(path, t):
    a, b = np.asarray(path(t - 0.03)), np.asarray(path(t + 0.03))
    d = b - a
    return math.atan2(d[0], d[2])


# ================================================================ 1 Haken
class Hook(SShot):
    def lead(self, t):
        return np.array([-15.0 + 2.0 * math.sin(t * 1.3), 22.0 + 2.5 * math.sin(t * 1.9), -72.0 + 24.0 * (t - self.s)])

    def camera(self, u):
        p = self.lead(self.s + u * (self.e - self.s))
        return tuple(p + np.array([-2.5, 3.2, -9.5])), tuple(p + np.array([0.0, 0.5, 6.0]))

    def paths(self):
        return [(self.lead, "lea", (150, 60, 200), (255, 200, 255)),
                (lambda t: self.lead(t) + np.array([7.0 * math.sin(t * 2.2), 7.0 + 2 * math.sin(t * 2), 16.0]), "k1",
                 (220, 50, 50), (255, 220, 120)),
                (lambda t: self.lead(t) + np.array([-6.0 - 2 * math.sin(t * 1.7), 12.0, 30.0]), "k2",
                 (40, 160, 90), (190, 255, 200))]

    def extra(self, g, t, u, bills, glows):
        for i, (path, who, cape, tc) in enumerate(self.paths()):
            p = path(t)
            S.flyer(g, *p, heading_of(path, t), who, t, cape=cape, roll=0.25 * math.sin(t * 2 + i))
            if i > 0:
                trail(bills, path, t, tc)


# ================================================================ 2 Lea fliegt
class Lea(SShot):
    def path(self, t):
        u = self.u(t)
        return np.array([-62 + 100 * u, 28 + 4 * math.sin(math.pi * u), -15.0])

    def camera(self, u):
        p = self.path(self.s + u * (self.e - self.s))
        return tuple(p + np.array([-7.0, 2.5, -8.0])), tuple(p + np.array([1.5, 0.3, 0.0]))

    def extra(self, g, t, u, bills, glows):
        p = self.path(t)
        roll = 2 * math.pi * ease((u - 0.3) / 0.45)
        S.flyer(g, *p, math.pi / 2, "lea", t, roll=roll)
        trail(bills, self.path, t, (255, 200, 255), n=10)


# ================================================================ 3 Ben niest
class Ben(SShot):
    keys = [(0, (-4.0, 4.2, -2.0), (-6.0, 3.0, 9.0)), (1, (-4.6, 4.0, 0.5), (-6.0, 3.0, 9.0))]

    def extra(self, g, t, u, bills, glows):
        ts = self.line_t("ben") or (self.s + 0.75 * (self.e - self.s))
        x, z = -6.0, 9.0
        if t < ts:
            pre = clip01((t - ts + 0.6) / 0.6)
            S.kid(g, "ben", x, z, math.pi, look_up=0.35 * pre)
        else:
            k = (t - ts) / 0.6
            if k < 0.35:
                S.kid(g, "ben", x, z, math.pi, look_up=-0.45)
            S.clothes(g, x, z, math.pi, wave=0.5 + 0.2 * math.sin(t * 8) if k > 1.2 else 0.0)
            S.poof(bills, (x, 4.2, z), k, n=24)


# ================================================================ 4 Ich kann mit Tauben reden
class Ich(SShot):
    fov = 55.0
    keys = [(0, (-5.0, 3.4, -17.0), (2.6, 2.3, -6.9)), (1, (-4.0, 3.2, -15.4), (2.6, 2.2, -6.9))]

    def extra(self, g, t, u, bills, glows):
        bx, bz = 3.6, -7.6
        S.kid(g, "ich", bx, bz, math.atan2(-2.6, 2.2), look_up=-0.1)
        turn = ease((u - 0.35) / 0.15)
        talk = 0.5 + 0.5 * math.sin(t * 22) if 0.5 < u < 0.75 else 0.0
        S.pigeon(g, 1.0, 1.1, -5.6, 0.7 + 1.5 * turn, s=1.15, beak=talk, bob=math.sin(t * 6) * 0.5)


# ================================================================ 5 Alle lachen
class Lachen(SShot):
    keys = [(0, (-30.0, 5.5, 12.5), (-30.0, 7.5, 30.0)), (1, (-30.0, 6.5, 14.5), (-30.0, 8.5, 30.0))]

    def extra(self, g, t, u, bills, glows):
        rnd = random.Random(5)
        S.kid(g, "ich", -30.0, 25.0, math.pi, look_up=-0.35)
        for i, x in enumerate((-37.5, -35.0, -25.0, -22.5, -33.0, -27.0)):
            z = 23.0 + rnd.uniform(-1.5, 1.5) + (2.5 if i >= 4 else 0.0)
            hop = 0.25 * abs(math.sin(t * 9 + i))
            person(g, x, hop, z, math.atan2(-30.0 - x, 25.0 - z) + 0.3 * math.sin(t * 7 + i), S.ADULTS[i % 6],
                   skin=S.SKINS[i % 4], hair=S.HAIRS[i % 5], arms_up=0.12 + 0.1 * math.sin(t * 14 + i), scale=0.8,
                   look_up=0.35)
        for i in range(7):
            S.pigeon(g, -37.0 + i * 2.2, 13.8, 30.4, math.pi, s=0.9, laugh=t + i * 0.3, beak=0.6)


# ================================================================ 6 Der Mann mit der Maschine
class Boese(SShot):
    sky0, sky1 = DAY, GLOOM
    sun = 0.4
    keys = [(0, (-22.0, 2.4, -12.5), (-45.0, 4.0, -15.0)), (1, (-24.0, 2.2, -12.5), (-40.0, 4.5, -15.0))]

    def extra(self, g, t, u, bills, glows):
        x = -78 + 40 * u
        S.machine(g, x + 4.5, -15.0, math.pi / 2, glow=0.15, t=t)
        S.villain(g, x, -15.0, math.pi / 2, walk=t * 6)


# ================================================================ 7 Er saugt die Kräfte ab
VICTIMS = [((-6.0, 0.0, 4.0), 0), ((5.5, 0.0, 5.5), 1), ((8.0, 0.0, -2.0), 2), ((-8.5, 0.0, -3.0), 3),
           ((2.0, 0.0, 8.5), 4)]


class Saugen(SShot):
    sky0 = sky1 = GLOOM
    sun = 0.3
    keys = [(0, (15.0, 9.0, 15.0), (-2.0, 4.0, -8.0)), (1, (12.0, 7.5, 12.0), (-2.0, 4.0, -9.0))]
    MX, MZ = -2.0, -15.5

    def extra(self, g, t, u, bills, glows):
        mouth = S.machine(g, self.MX, self.MZ, 0.0, glow=0.2 + 0.8 * u, t=t)
        S.villain(g, self.MX - 3.0, self.MZ - 1.0, 0.3, arms_up=0.3)
        for i, ((x, y, z), c) in enumerate(VICTIMS):
            sag = ease((u - 0.1 * i) / 0.4)
            person(g, x, y, z, math.atan2(self.MX - x, self.MZ - z), S.ADULTS[(i + 2) % 6], skin=S.SKINS[i % 4],
                   hair=S.HAIRS[i % 5], look_up=-0.45 * sag, arms_up=0.1 * (1 - sag), scale=0.85)
            k = clip01((u - 0.08 * i) / 0.25)
            S.orb_stream(bills, glows, (x, 4.6, z), mouth, t, k=k * (1 - ease((u - 0.85) / 0.15)),
                         col=S.ORB_COLS[c], seed=i)
        ly = 13.0 + 1.0 * math.sin(t * 2)
        S.flyer(g, 0.0, ly, 0.0, 0.6, "lea", t, pitch=0.5, arms_up=0.2)
        S.orb_stream(bills, glows, (0.0, ly + 1.0, 0.0), mouth, t, k=clip01((u - 0.4) / 0.3),
                     col=(255, 150, 255), seed=9, arc=3.0)


# ================================================================ 8 Lea fällt in den Brunnen
class Fallen(SShot):
    sky0, sky1 = GLOOM, GLOOM
    sun = 0.3
    keys = [(0, (11.0, 3.0, -12.0), (2.8, 26.0, 1.0)), (0.45, (11.0, 3.0, -12.0), (2.8, 10.0, 1.0)),
            (1, (9.0, 3.6, -10.5), (2.8, 1.5, 1.0))]

    def extra(self, g, t, u, bills, glows):
        k = clip01((u - 0.08) / 0.5)
        if k < 1:
            y = 38 - 37 * k * k
            S.flyer(g, 2.8, y, 1.0, 0.0, "lea", t, pitch=0.6 + 6 * k, flail=1.0, arms_up=0.6)
        else:
            S.kid(g, "lea", 2.8, 1.0, math.pi * 0.85, y=-1.7, arms_up=0.15 + 0.1 * math.sin(t * 6), look_up=0.1)
        S.splash(bills, (2.8, 1.0, 1.0), (u - 0.58) / 0.3)
        S.fountain_spray(bills, t)


# ================================================================ 9 Nur ich hatte meine Kraft noch
class Allein(SShot):
    sky0, sky1 = GLOOM, GLOOM
    sun = 0.3
    keys = [(0, (2.0, 5.0, -24.0), (0.0, 4.0, -8.0)), (1, (1.2, 4.4, -18.5), (0.0, 3.6, -8.0))]

    def extra(self, g, t, u, bills, glows):
        S.kid(g, "ich", 0.0, -8.0, math.pi, arms_up=0.12 if u > 0.65 else 0.0)
        S.kid(g, "lea", 2.8, 1.0, math.pi * 0.85, y=-1.7, look_up=-0.3)
        S.clothes(g, -4.5, -6.5, math.pi * 0.8)
        for i, ((x, y, z), c) in enumerate(VICTIMS[:4]):
            person(g, x * 1.3, 0, z * 1.3 - 4, math.pi + 0.4 * (i - 1.5), S.ADULTS[(i + 2) % 6], skin=S.SKINS[i % 4],
                   hair=S.HAIRS[i % 5], look_up=-0.45, scale=0.85)
        k = ease((u - 0.3) / 0.35)
        sx, sy, sz = 0.85, 3.25, -8.0
        px, py, pz = 6.0 + (sx - 6.0) * k, 9.0 + (sy - 9.0) * k, -14.0 + (sz + 14.0) * k
        S.pigeon(g, px, py, pz, -2.4 if k < 1 else math.pi, s=0.85, flap=t * 18 if k < 1 else None)
        S.fountain_spray(bills, t)


# ================================================================ 10 Ich frage die Tauben
SPOTS = [(-1.6, -10.8, 0.2), (0.0, -11.4, 0.0), (1.6, -10.6, -0.3), (-0.8, -12.6, 0.1), (1.0, -12.8, 0.0)]


class Fragen(SShot):
    sky0, sky1 = GLOOM, GLOOM
    sun = 0.3
    keys = [(0, (6.2, 1.8, -13.6), (-0.4, 2.4, -9.2)), (1, (5.4, 1.7, -13.0), (-0.4, 2.4, -9.2))]

    def extra(self, g, t, u, bills, glows):
        S.kid(g, "ich", 0.0, -8.0, math.pi, look_up=-0.5)
        for i, (x, z, h) in enumerate(SPOTS):
            S.pigeon(g, x, 0.0, z, h, s=0.9, bob=math.sin(t * 5 + i) * 0.6, look=0.2 * math.sin(t * 2 + i))


# ================================================================ 11 Die Taube antwortet
class Taube(SShot):
    sky0, sky1 = GLOOM, GLOOM
    sun = 0.3
    fov = 50.0
    keys = [(0, (2.6, 2.0, -8.6), (0.0, 1.35, -11.4)), (1, (2.2, 1.9, -9.1), (0.0, 1.35, -11.4))]

    def extra(self, g, t, u, bills, glows):
        talk = self.talking(t, "taube")
        for i, (x, z, h) in enumerate(SPOTS):
            if i == 1:
                S.pigeon(g, x, 0.0, z, 0.35, s=0.9, beak=(0.5 + 0.5 * math.sin(t * 24)) if talk else 0.0,
                         bob=0.3 * math.sin(t * 4), look=0.3)
            else:
                S.pigeon(g, x, 0.0, z, h, s=0.9, bob=math.sin(t * 5 + i) * 0.6)


# ================================================================ 12 Der Schwarm
class Schwarm(SShot):
    keys = [(0, (-70.0, 70.0, -96.0), (20.0, 20.0, 30.0)), (1, (-58.0, 84.0, -84.0), (40.0, 18.0, 46.0))]

    def extra(self, g, t, u, bills, glows):
        k = ease(u / 0.6)

        def center(v):
            v = v * (0.3 + 0.7 * k)
            a = np.array([-20.0, 22.0, -20.0])
            b = np.array([62.0, 26.0, 62.0])
            return a + (b - a) * v + np.array([0, 30 * math.sin(math.pi * v), 0])
        S.flock(bills, t, int(300 + 500 * k), center, spread=16 + 10 * k, rad=0.75)
        rnd = random.Random(3)
        for i in range(12):
            v = (u * 0.8 + i / 12) % 1.0
            p = np.array([-60 + 40 * v + rnd.uniform(-8, 8), 58 + rnd.uniform(-6, 6) + 10 * v,
                          -70 + 50 * v + rnd.uniform(-8, 8)])
            S.pigeon(g, *p, math.atan2(40, 50), s=1.1, flap=t * 16 + i, pitch=-0.2)


# ================================================================ 13 Die Maschine geht kaputt
class Sieg(SShot):
    keys = [(0, (43.0, 7.5, 33.0), (46.0, 4.5, 60.0)), (1, (42.5, 9.0, 30.0), (45.0, 7.0, 56.0))]
    MX, MZ = 44.5, 61.0

    def extra(self, g, t, u, bills, glows):
        boom = clip01((u - 0.45) / 0.08)
        if boom < 1:
            mouth = S.machine(g, self.MX, self.MZ, -math.pi / 2, glow=1.0, t=t, broken=1.0)
        rnd = random.Random(7)
        for i in range(160 if boom < 1 else 60):
            a = rnd.uniform(0, 2 * math.pi) + t * rnd.uniform(1.5, 3.0)
            r = rnd.uniform(2.5, 9.0) * (1 + 2 * boom)
            bills.append(((self.MX + r * math.cos(a), rnd.uniform(0.5, 9.0) + 6 * boom, self.MZ + r * math.sin(a)),
                          0.55, (84, 88, 104), False))
        if 0 < boom:
            kk = clip01((u - 0.45) / 0.5)
            for i in range(40):
                a, el = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.3, 1.2)
                d = 60 * kk
                p = (self.MX + math.cos(a) * math.cos(el) * d, 3 + math.sin(el) * d, self.MZ + math.sin(a) * math.cos(el) * d)
                c = S.ORB_COLS[i % 5]
                bills.append((p, 0.6, c, True))
                if i % 6 == 0:
                    glows.append((p, 0.8, c, 30))
            if boom < 1 or u < 0.6:
                glows.append(((self.MX, 3.0, self.MZ), 4.0, (255, 240, 200), 130 * (1 - clip01((u - 0.45) / 0.07))))
        vx = self.MX - 3.0 if u < 0.5 else self.MX - 3.0 - 6.0 * (u - 0.5) * 8
        vz = self.MZ - 2.0 - (30.0 * (u - 0.5) if u > 0.5 else 0.0)
        S.villain(g, vx, vz, -math.pi / 2 if u < 0.5 else math.atan2(-48.0, -30.0), walk=t * 14 if u > 0.5 else 0.0,
                  arms_up=0.9 if u > 0.5 else 0.2)
        for i in range(8 if u > 0.5 else 0):
            S.pigeon(g, vx + 2 * math.sin(t * 3 + i), 7.5 + math.sin(t * 5 + i), vz + 2 * math.cos(t * 3 + i) + 1,
                     math.pi, s=0.9, flap=t * 18 + i)


# ================================================================ 14 Pommes für die Tauben
class Ende(SShot):
    sky0, sky1 = DAY, GOLD

    def camera(self, u):
        a = -0.5 + 0.9 * ease(u)
        return (13 * math.sin(a), 6.0, -8.0 - 13 * math.cos(a)), (0.0, 3.0, -8.0)

    def extra(self, g, t, u, bills, glows):
        S.kid(g, "ich", 0.0, -8.0, math.pi, arms_up=0.25 + 0.1 * math.sin(t * 4))
        S.fries(g, 1.3, 2.6, -8.9, s=0.8)
        S.clothes(g, -3.5, -7.0, math.pi * 0.9, wave=0.6 + 0.2 * math.sin(t * 7))
        rnd = random.Random(11)
        for i in range(26):
            a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(2.8, 7.5)
            x, z = r * math.sin(a), -8.0 - 1.0 + r * math.cos(a) * 0.8
            if math.hypot(x + 3.5, z + 7.0) < 1.8:
                continue
            S.pigeon(g, x, 0.0, z, math.atan2(-x, -8.0 - z), s=0.75, bob=math.sin(t * 8 + i), beak=0.3)
        for i in range(6):
            fx, fz = rnd.uniform(-5, 5), -8.0 + rnd.uniform(-6, 2)
            bills.append(((fx, 0.1, fz), 0.12, (250, 210, 70), False))
        a = t * 0.8
        S.flyer(g, 12 * math.cos(a), 15 + 2 * math.sin(t * 2), -8 + 12 * math.sin(a), a + math.pi, "lea", t)


# ================================================================ 15 Abspann
class Outro(SShot):
    sky0 = sky1 = GOLD

    def camera(self, u):
        a = 0.6 + 0.6 * ease(u)
        return (125 * math.sin(a), 62.0, -125 * math.cos(a)), (0.0, 24.0, 0.0)

    def extra(self, g, t, u, bills, glows):
        S.flock(bills, t, 300, lambda v: (55 * math.cos(v * 6.28 + t * 0.5), 44 + 6 * math.sin(v * 12),
                                          55 * math.sin(v * 6.28 + t * 0.5)), spread=6, rad=1.2)
        a = t * 0.5
        S.flyer(g, 40 * math.cos(a + 0.4), 50, 40 * math.sin(a + 0.4), -a, "lea", t)
