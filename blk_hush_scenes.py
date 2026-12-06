#!/usr/bin/env python3
"""Scenes for "Hushvale - No Screaming" (blocky 3D, warm sunset, slow camera pushes)."""
import math
import random

import numpy as np

import blk_hush as Hs
from PIL import Image

from blk3d import RH, RW, Cam, Geo, box, merge, render
from toon_engine import ease

# sky: (top, middle, horizon) - the warm band sits around the horizon
SUNSET = ((58, 46, 132), (236, 104, 128), (255, 186, 104))
DUSK = ((36, 28, 92), (200, 72, 110), (255, 150, 84))
MORNING = ((104, 160, 238), (190, 214, 246), (255, 222, 186))
SUN_W = (-640.0, 58.0, -560.0)
SUN_E = (700.0, 170.0, -520.0)
L_SUNSET = (-0.55, 0.5, -0.65)
L_MORNING = (0.5, 0.6, -0.62)
_SKY = {}


def sky3(c, horizon=0.52):
    """Three-stop sky: top -> middle (at 70 % of the way to the horizon) -> horizon colour (and below)."""
    key = (c, round(horizon, 2))
    if key not in _SKY:
        if len(_SKY) > 20:
            _SKY.clear()
        y = np.linspace(0, 1, RH, dtype=np.float32)
        top, mid, hor = (np.array(v, np.float32) for v in c)
        h1 = horizon * 0.7
        col = np.empty((RH, 3), np.float32)
        a = y < h1
        col[a] = top + (mid - top) * (y[a] / h1)[:, None]
        col[~a] = mid + (hor - mid) * np.clip((y[~a] - h1) / max(1e-3, horizon - h1), 0, 1)[:, None]
        arr = np.repeat(col[:, None, :], RW, axis=1)
        _SKY[key] = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    return _SKY[key]


def grade(img, sat=1.28, warm=(1.06, 1.0, 0.9), lift=1.04):
    """Warm, saturated look."""
    a = np.asarray(img, np.float32)
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    a = lum[..., None] + (a - lum[..., None]) * sat
    a = a * np.array(warm, np.float32) * lift
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))
RX = Hs.RX
MX, _, MZ = Hs.METER

MIA = dict(shirt=(150, 80, 220), pants=(60, 90, 170), hair=(96, 56, 34), bow=(255, 90, 170), star=(255, 236, 120),
           long_hair=True, scale=0.85)
LEO = dict(shirt=(240, 96, 60), pants=(60, 150, 100), hair=(170, 110, 60), cap=(50, 120, 230), scale=0.62)
COP = dict(shirt=(40, 64, 140), pants=(30, 40, 84), cap=(30, 44, 96), police=True, mustache=True, scale=1.0)
FOLK = [((90, 200, 210), (60, 60, 80), (60, 40, 30)), ((250, 200, 60), (80, 70, 120), (40, 30, 30)),
        ((120, 200, 120), (70, 60, 50), (200, 150, 80)), ((240, 120, 160), (50, 60, 110), (30, 20, 20)),
        ((250, 150, 70), (60, 80, 70), (120, 80, 50))]
HANDS_ON_MOUTH = (1.9, 1.03)


def mixc(a, b, k):
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


def lerp3(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def clip01(x):
    return min(1.0, max(0.0, x))


def char(g, spec, x, z, heading, y=0.0, **kw):
    d = dict(spec)
    d.update(kw)
    Hs.blocky(g, x, y, z, heading, **d)


def folk(g, i, x, z, heading, **kw):
    shirt, pants, hair = FOLK[i % len(FOLK)]
    Hs.blocky(g, x, kw.pop("y", 0.0), z, heading, shirt, pants, hair=hair, **kw)


class HShot:
    keys = [(0, (0, 10, -30), (0, 4, 0)), (1, (0, 10, -30), (0, 4, 0))]
    fov = 55.0
    sky0 = sky1 = SUNSET
    sun = SUN_W
    light = L_SUNSET
    amb, diff = 0.64, 0.5
    lamps = False
    rail_lights = False

    def __init__(self, s, e, segs, **kw):
        self.s, self.e, self.segs = s, e, segs
        self.lines = []

    def u(self, t):
        return clip01((t - self.s) / max(1e-3, self.e - self.s))

    def line(self, who, idx=0):
        ls = [sg for sg in self.lines if sg["who"] == who]
        return ls[idx] if len(ls) > idx else None

    def camera(self, u):
        ks = self.keys
        for (u0, p0, t0), (u1, p1, t1) in zip(ks, ks[1:]):
            if u <= u1:
                k = ease((u - u0) / max(1e-3, u1 - u0))
                return lerp3(p0, p1, k), lerp3(t0, t1, k)
        return ks[-1][1], ks[-1][2]

    def extra(self, g, t, u, bills, glows):
        pass

    def shake(self, t):
        return 0.0

    def frame(self, t):
        u = self.u(t)
        pos, tgt = self.camera(u)
        sh = self.shake(t)
        if sh:
            rnd = random.Random(int(t * 30))
            pos = tuple(p + rnd.uniform(-sh, sh) for p in pos)
        cam = Cam(pos, tgt, self.fov)
        A = Hs.town_cached()
        g = Geo()
        bills, glows = [], []
        self.extra(g, t, u, bills, glows)
        dyn = g.arrays()
        if dyn is not None:
            A = merge(A, dyn)
        if self.sun:
            bills.append((self.sun, 42.0, (255, 236, 180), True))
            glows.append((self.sun, 90.0, (255, 190, 120), 0.6, (255, 236, 180)))
        k = round(ease(u) * 8) / 8
        cols = tuple(mixc(a, b, k) for a, b in zip(self.sky0, self.sky1))
        tanp = (tgt[1] - pos[1]) / max(1.0, math.hypot(tgt[0] - pos[0], tgt[2] - pos[2]))
        horizon = 0.5 + tanp / (2 * math.tan(math.radians(self.fov) / 2))
        fog = mixc(cols[2], (255, 200, 160), 0.2)
        img = render(A, cam, sky3(cols, min(0.75, max(0.3, horizon))), light=self.light, amb=self.amb,
                     diff=self.diff, fog=fog, fog_near=160, fog_far=850, bills=bills, glows=glows, occ=(0, 900))
        return grade(img)


# ================================================================ 1 Hook: the sign
class Hook(HShot):
    keys = [(0, (-51.5, 5.0, -5.5), (-34.0, 3.6, 10.5)), (1, (-47.0, 5.4, -1.5), (-34.0, 4.4, 10.5))]

    def extra(self, g, t, u, bills, glows):
        Hs.sign(g)
        folk(g, 1, -6.0 - 3.0 * u, -6.2, -math.pi / 2, walk=t * 5, r_arm=HANDS_ON_MOUTH, l_arm=HANDS_ON_MOUTH)


# ================================================================ 2 The rule: police + meter, silent birthday
PARTY = (-8.0, -34.0)


class Rule(HShot):
    CUT = 0.48

    def setcut(self):
        if self.lines:
            ln = self.lines[0]
            tc = ln["s"] + 0.12 * (ln["e"] - ln["s"])
            self.CUT = clip01((tc - self.s) / max(1e-3, self.e - self.s))

    def camera(self, u):
        if u < self.CUT:
            k = ease(u / self.CUT)
            return lerp3((97.0, 3.6, -3.0), (100.0, 3.9, -0.5), k), (108.0, 4.8, 8.0)
        k = ease((u - self.CUT) / (1 - self.CUT))
        px, pz = PARTY
        return lerp3((px + 0.4, 5.4, pz - 14.0), (px + 0.3, 4.8, pz - 10.5), k), (px, 3.4, pz + 1.0)

    def extra(self, g, t, u, bills, glows):
        if u < self.CUT:
            Hs.noise_meter(g, level=0.12 + 0.04 * math.sin(t * 3))
            char(g, COP, MX - 2.2, MZ + 0.6, math.pi * 0.9, mouth="flat", r_arm=(0.15, 0.0))
            for i in range(3):
                x = 110.5 + i * 2.4 - 5.0 * u
                Hs.blocky(g, x, 0, 6.2 - (i % 2) * 0.8, -math.pi / 2 - 0.3, FOLK[i + 1][0], FOLK[i + 1][1],
                          hair=FOLK[i + 1][2], scale=0.65, walk=t * 6 + i, r_arm=HANDS_ON_MOUTH, l_arm=HANDS_ON_MOUTH,
                          eyes="wide")
            return
        px, pz = PARTY
        Hs.table(g, px, pz, 6.0, 3.4, 2.4, (240, 240, 245))
        Hs.cake(g, px, 2.4, pz, t, bills)
        for k, (dx, dz, h) in enumerate(((-3.6, 0.0, math.pi / 2), (3.6, 0.0, -math.pi / 2), (-1.4, 2.6, math.pi),
                                         (1.4, 2.6, math.pi), (0.0, -2.6, 0.0))):
            clap = 0.35 + 0.35 * (0.5 + 0.5 * math.sin(t * 9 + k))
            shirt, pants, hair = FOLK[k]
            Hs.blocky(g, px + dx, 0, pz + dz, h, shirt, pants, hair=hair, scale=0.62, r_arm=(1.35, clap),
                      l_arm=(1.35, clap), hold=((-1, (250, 250, 255)), (1, (250, 250, 255))), mouth="smile",
                      eyes="happy")
        for k, col in enumerate(((255, 80, 80), (80, 180, 255), (255, 210, 60), (160, 100, 240))):
            bx, bz = px - 4.5 + (k % 2) * 9.0, pz + (2.0 if k < 2 else -2.0)
            g.add(box(bx - 0.03, 0, bz - 0.03, bx + 0.03, 6.0, bz + 0.03), (240, 240, 240))
            bills.append(((bx, 6.6 + 0.15 * math.sin(t * 2 + k), bz), 0.75, col, False))
        for sx in (-5.5, 5.5):
            g.add(box(px + sx - 0.12, 0, pz + 4.0 - 0.12, px + sx + 0.12, 6.0, pz + 4.0 + 0.12), (120, 90, 70))
        ban = box(px - 5.5, 4.6, pz + 3.9, px + 5.5, 5.9, pz + 4.1)
        s = g.add(ban, (250, 120, 160))
        Hs.text_on(g, s + 5, (ban[5][0] + ban[5][2]) / 2, (0, 0, -1), [("HAPPY BIRTHDAY", 0.11, 0.0, (255, 255, 255))])


# ================================================================ 3 Me: Mia, the loudest voice
class Me(HShot):
    fov = 42.0
    keys = [(0, (1.6, 4.1, -12.5), (0.0, 3.6, -3.0)), (1, (1.1, 4.0, -9.0), (0.0, 3.9, -3.0))]

    def extra(self, g, t, u, bills, glows):
        swallow = u > 0.5
        k = ease((u - 0.5) / 0.15)
        char(g, MIA, 0.0, -3.0, math.pi, mouth="puff" if swallow else "open", eyes="closed" if swallow else "open",
             cheeks=k, r_arm=(0.35 * (1 - k), 0.0), l_arm=(0.35 * (1 - k), 0.0), look_up=0.12 * (1 - k))


# ================================================================ 4 Friend: pizza, silent laughs, hand signs
TABLE = (30.0, 34.0)


class Friend(HShot):
    fov = 46.0
    keys = [(0, (30.4, 4.6, 26.0), (30.0, 3.4, 35.5)), (1, (30.2, 4.3, 28.0), (30.0, 3.4, 35.5))]

    def extra(self, g, t, u, bills, glows):
        tx, tz = TABLE
        Hs.table(g, tx, tz, 6.0, 3.4, 2.4, (200, 140, 90))
        Hs.pizza(g, tx, 2.4, tz, 1.3, slices_gone=2)
        sign = u > 0.6
        bounce = 0.0 if sign else 0.12 * abs(math.sin(t * 10))
        char(g, MIA, tx - 1.4, tz + 2.4, math.pi - 0.45, y=bounce, mouth="smile" if sign else "laugh", eyes="happy",
             r_arm=(2.7, 0.15) if sign else (0.4, 0.0), l_arm=(0.25, 0.0), ily=-1 if sign else None)
        char(g, LEO, tx + 1.5, tz + 2.2, math.pi + 0.5, y=bounce * 1.2, mouth="smile" if sign else "laugh",
             eyes="happy", l_arm=(2.7, 0.15) if sign else (1.9, 1.03), r_arm=(0.3, 0.0), ily=1 if sign else None)


# ================================================================ 5 Crossing: Leo chases a feather
class Crossing(HShot):
    sky0, sky1 = SUNSET, DUSK
    keys = [(0, (104.0, 2.6, -4.0), (115.0, 2.2, 5.5)), (1, (108.0, 2.4, -2.0), (119.0, 2.0, 6.0))]

    def leo_x(self, u):
        return 109.0 + 11.5 * ease(u / 0.85)

    def extra(self, g, t, u, bills, glows):
        Hs.noise_meter(g, level=0.12)
        char(g, COP, MX - 2.2, MZ + 0.8, math.pi * 0.9, mouth="flat")
        lx = self.leo_x(u)
        char(g, LEO, lx, 5.6, math.pi / 2, walk=t * 12 if u < 0.85 else 0.0, look_up=0.35, r_arm=(0.6, 0.0),
             l_arm=(2.4, 0.2))
        fx = lx + 2.2 + 0.6 * math.sin(t * 2)
        Hs.feather(g, (fx, 2.6 + 0.6 * math.sin(t * 3.1), 6.0 + 0.4 * math.sin(t * 2.3)), t, s=1.3)
        char(g, MIA, 104.5, 4.0, math.pi / 2 + 0.3, mouth="smile")
        for i, (x, z) in enumerate(((101.0, 7.2), (99.0, 6.4), (113.0, -6.4))):
            folk(g, i, x, z, math.pi / 2 if z > 0 else -math.pi / 2, scale=0.95, mouth="flat")
        if u > 0.75:
            k = (u - 0.75) / 0.25
            p = (RX, 3.9, 420.0 - 40 * k)
            bills.append((p, 0.9, (255, 250, 220), True))
            glows.append((p, 4.0, (255, 240, 200), 0.9 * k))


# ================================================================ 6 Silence: the train light grows, nobody screams
class Silence(HShot):
    sky0 = sky1 = DUSK

    def tz(self, t):
        u = self.u(t)
        return 380.0 - 250.0 * u

    def part(self, u):
        return 0 if u < 0.32 else (1 if u < 0.58 else (2 if u < 0.8 else 3))

    def camera(self, u):
        p = self.part(u)
        if p in (0, 3):
            k = u / 0.32 if p == 0 else (u - 0.8) / 0.2
            return lerp3((RX + 3.0, 1.3, -6.0), (RX + 2.4, 1.4, -3.0), ease(k)), (RX - 0.3, 2.6, 60.0)
        if p == 1:
            k = (u - 0.32) / 0.26
            return lerp3((105.2, 4.2, -3.0), (105.0, 4.1, -1.2), ease(k)), (104.5, 3.7, 4.0)
        k = (u - 0.58) / 0.22
        return lerp3((MX - 4.0, 6.0, MZ - 9.0), (MX - 3.0, 6.4, MZ - 6.5), ease(k)), (MX, 4.6, MZ)

    def shake(self, t):
        return 0.04 if self.part(self.u(t)) in (0, 3) else 0.0

    def extra(self, g, t, u, bills, glows):
        Hs.noise_meter(g, level=0.45 + 0.55 * clip01((u - 0.5) / 0.3))
        if u > 0.58:
            glows.append(((MX, 7.8, MZ - 0.6), 1.6, (255, 60, 50), 0.7 + 0.25 * math.sin(t * 12)))
        char(g, COP, MX - 2.2, MZ + 0.8, math.pi * 0.9, mouth="o", eyes="wide")
        char(g, LEO, RX + 0.3, 6.0, math.pi * 0.15, look_up=-0.25, r_arm=(1.2, 0.3), l_arm=(1.2, 0.3), mouth="smile")
        Hs.feather(g, (RX + 0.5, 1.4, 6.9), t * 0.3, s=0.8)
        tr = 0.03 * math.sin(t * 40)
        hands = (HANDS_ON_MOUTH[0] + tr, HANDS_ON_MOUTH[1] + tr) if u > 0.36 else (0.3, 0.0)
        char(g, MIA, 104.5, 4.0, math.pi / 2 + 0.3, mouth="o", eyes="wide", r_arm=hands, l_arm=hands)
        for i, (x, z) in enumerate(((101.0, 7.2), (99.0, 6.4), (113.0, -6.4))):
            folk(g, i, x, z, math.pi / 2 if z > 0 else -math.pi / 2, scale=0.95, mouth="o", eyes="wide",
                 r_arm=HANDS_ON_MOUTH if i == 1 else (0.0, 0.0), l_arm=HANDS_ON_MOUTH if i == 1 else (0.0, 0.0))
        zf = self.tz(t)
        head = Hs.train(g, zf)
        glows.append((head, 2.0 + 0.01 * (400 - zf), (255, 244, 210), 1.2, (255, 250, 220)))


# ================================================================ 7 Scream
class Scream(HShot):
    sky0 = sky1 = DUSK
    fov = 46.0
    light = (0.55, 0.55, -0.6)

    def t_scream(self):
        ln = self.line("scream")
        return ln["s"] if ln else self.s + 0.4 * (self.e - self.s)

    def camera(self, u):
        t = self.s + u * (self.e - self.s)
        ts = self.t_scream()
        a, b = (109.6, 4.6, 1.8), (108.5, 4.45, 2.35)
        if t < ts:
            k = ease((t - self.s) / max(0.1, ts - self.s))
            return lerp3(a, b, k), (104.5, 4.0, 4.0)
        if t < ts + 1.3:
            return b, (104.5, 4.0, 4.0)
        k = ease((t - ts - 1.3) / 1.6)
        return lerp3(b, (98.5, 6.8, -2.5), k), lerp3((104.5, 4.0, 4.0), (118.0, 3.0, 6.5), k)

    def shake(self, t):
        ts = self.t_scream()
        return 0.12 * max(0.0, 1 - (t - ts) / 2.5) if t >= ts else 0.0

    def extra(self, g, t, u, bills, glows):
        ts = self.t_scream()
        screaming = t >= ts
        drop = ease((t - (ts - 0.6)) / 0.5)
        hands = (HANDS_ON_MOUTH[0] * (1 - drop) + 0.5 * drop, HANDS_ON_MOUTH[1] * (1 - drop))
        char(g, MIA, 104.5, 4.0, math.pi / 2 + 0.3, mouth="scream" if screaming else ("o" if drop < 0.5 else "flat"),
             eyes="wide" if screaming else "open", r_arm=hands if not screaming else (0.6, -0.2),
             l_arm=hands if not screaming else (0.6, -0.2), lean=0.2 if screaming else 0.0)
        if screaming:
            k = (t - ts) % 0.6 / 0.6
            for j in range(26):
                a = j * 2 * math.pi / 26
                r = 2.0 + 9.0 * k
                bills.append(((104.5 + 1.2 + math.cos(a) * r * 0.3, 4.4 + math.sin(a) * r * 0.5,
                               4.0 + 0.7 + math.cos(a) * r * 0.4), 0.18 * (1 - k) + 0.05, (255, 255, 240), True))
        char(g, LEO, RX + 0.3, 6.0, math.pi * 0.15, look_up=-0.25, r_arm=(1.2, 0.3), l_arm=(1.2, 0.3))
        Hs.noise_meter(g, level=1.0)
        glows.append(((MX, 7.8, MZ - 0.6), 1.6, (255, 60, 50), 0.9))
        zf = 130.0 - 60.0 * u
        head = Hs.train(g, zf)
        glows.append((head, 3.5, (255, 244, 210), 1.2, (255, 250, 220)))


# ================================================================ 8 Save: Leo jumps back, the train passes
class Save(HShot):
    sky0 = sky1 = DUSK
    keys = [(0, (98.0, 6.0, -15.0), (117.0, 3.0, 5.0)), (1, (100.0, 5.4, -12.0), (116.0, 3.0, 5.0))]

    def extra(self, g, t, u, bills, glows):
        tt = t - self.s
        j = clip01(tt / 0.7)
        lx = RX + 0.3 - 5.5 * ease(j)
        ly = 2.2 * math.sin(math.pi * j)
        char(g, LEO, lx, 6.0, -math.pi / 2 if j < 1 else math.pi * 0.8, y=ly, r_arm=(2.6, 0.0), l_arm=(2.6, 0.0),
             mouth="o", eyes="wide")
        zf = 90.0 - 95.0 * tt
        if zf > -170:
            Hs.train(g, zf)
        kb = (tt - 0.35) / 1.4
        if kb < 0:
            Hs.noise_meter(g, level=1.0)
        else:
            Hs.noise_meter(g, broken=1.0)
            if kb < 1:
                Hs.meter_debris(g, bills, kb)
                if kb < 0.25:
                    glows.append(((MX, 7.8, MZ), 3.0, (255, 220, 150), 1.6 * (1 - kb / 0.25)))
        char(g, COP, MX - 2.2, MZ + 0.8, math.pi * 0.9, mouth="o", eyes="wide")
        hug = ease((u - 0.55) / 0.2)
        char(g, MIA, 104.5 + 6.5 * hug, 4.0 + 1.6 * hug, math.pi / 2 + 0.3 * (1 - hug), mouth="o" if hug < 1 else "smile",
             walk=t * 10 if 0 < hug < 1 else 0.0, r_arm=(1.4 * hug, 0.6 * hug), l_arm=(1.4 * hug, 0.6 * hug))
        for i, (x, z) in enumerate(((101.0, 7.2), (99.0, 6.4), (113.0, -6.4))):
            folk(g, i, x, z, math.pi / 2 if z > 0 else -math.pi / 2, scale=0.95, mouth="o", eyes="wide")


# ================================================================ 9 Ending: next morning
class Ending(HShot):
    sky0, sky1 = MORNING, MORNING
    sun = SUN_E
    light = (-0.35, 0.62, -0.7)
    fov = 62.0
    CUT = 0.55

    def camera(self, u):
        if u < self.CUT:
            k = ease(u / self.CUT)
            return lerp3((-50.0, 5.4, -8.0), (-47.0, 5.2, -5.0), k), (-32.6, 2.6, 9.2)
        k = ease((u - self.CUT) / (1 - self.CUT))
        return lerp3((-35.5, 4.6, -2.6), (-34.2, 4.4, -1.4), k), (-28.0, 3.6, 4.0)

    def extra(self, g, t, u, bills, glows):
        Hs.sign(g, crossed=1.0)
        laugh = u > 0.45
        char(g, MIA, -28.4, 4.9, -math.pi * 0.69, mouth="laugh" if laugh else "smile", eyes="happy",
             l_arm=(2.6, 0.1) if laugh else (0.3, 0.0), r_arm=(0.9, 0.5))
        char(g, LEO, -27.4, 2.9, -math.pi * 0.69, mouth="laugh" if laugh else "smile", eyes="happy",
             l_arm=(0.9, 0.5), r_arm=(2.6, 0.1) if laugh else (0.3, 0.0))
        for k in range(5):
            ph = (t * 0.25 + k / 5) % 1.0
            bills.append(((-29.0 + 2 * math.sin(k * 2 + t), 5.0 + 6 * ph, 4.5 + k * 0.4), 0.16, (255, 255, 255), True))
