#!/usr/bin/env python3
"""Szenen für "In this town, the houses grow" (3D-Block-Stil, Hochformat)."""
import math
import random

import numpy as np
from PIL import ImageDraw

import blk_garden as G
from blk3d import Cam, Geo, merge, nrm, person, render, rot_x, sky
from toon_engine import back, ease, font

KIDS = [((220, 60, 50), (40, 50, 90), (250, 210, 160), (70, 45, 30)),
        ((60, 140, 220), (60, 60, 70), (200, 150, 110), (30, 20, 15)),
        ((250, 200, 40), (70, 90, 150), (250, 220, 180), (220, 180, 90)),
        ((80, 180, 90), (50, 50, 60), (150, 100, 70), (20, 15, 10))]
ADULTS = [(200, 90, 120), (90, 110, 160), (230, 230, 235), (120, 160, 90), (160, 120, 200), (240, 160, 80)]
SKINS = [(250, 214, 180), (224, 172, 130), (170, 120, 84), (246, 200, 160)]
HAIRS = [(60, 40, 28), (30, 22, 16), (200, 160, 90), (120, 70, 40), (210, 210, 214)]
DAY = ((88, 160, 238), (205, 228, 250))
MORNING = ((112, 168, 236), (250, 216, 184))
HIGH = ((40, 100, 212), (166, 206, 250))
NIGHT = ((8, 10, 30), (30, 40, 80))
ROOM_D = ((236, 220, 194), (244, 230, 206))
ROOM_E = ((214, 160, 128), (238, 196, 156))
ROOM_N = ((16, 18, 40), (30, 32, 58))
LP = (-0.3, 0.8, -0.5)                      # Licht im Zimmer (von vorn), damit ihr Gesicht hell ist
N2 = G.N_NOW + 1                            # nach dem Gießen: Nacht 31

FAR = G.land_far()
WORLDS = {"far": FAR, "pot": G.pot_world(True), "potn": G.pot_world(False)}
TOP = G.tower_h(G.N_NOW) - 30.0             # Halt des Aufzugs ganz oben
F_NUM = font(76, "Black")


def mixc(a, b, k):
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


def lerp3(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def clip01(x):
    return min(1.0, max(0.0, x))


def kid(g, i, x, z, heading, walk=0.0, arms_up=0.0, look_up=0.0, y=0.0):
    shirt, pants, skin, hair = KIDS[i]
    person(g, x, y, z, heading, shirt, pants, skin, hair, walk=walk, arms_up=arms_up, scale=0.8, look_up=look_up)


def bulb(bills, glows, k=1.0):
    bills.append((tuple(G.SUN), 28.0, (255, 250, 226), True))
    glows.append((tuple(G.SUN), 30.0, (255, 232, 170), 70 * k, (255, 250, 226)))


def frame_from(down, hint=(0.0, 0.0, 1.0)):
    """Drehmatrix, deren lokale -y-Achse in Richtung down zeigt."""
    y = -nrm(np.asarray(down, np.float32))
    x = nrm(np.cross(np.asarray(hint, np.float32), y))
    z = np.cross(x, y)
    return np.stack([x, y, z], 1)


# ---------------------------------------------------------------- Taschenlampen (aus ihrer Sicht ein Smiley)
SMILE_LOOK = 0.6
_E0 = G.girl(Geo(), look=SMILE_LOOK)["eye"]
LIGHT_PTS = G.roof_hit(_E0, G.smiley_ground(), N2)
_r = random.Random(9)
LIGHT_ON = [0.08 + 0.72 * _r.random() for _ in LIGHT_PTS]
LIGHT_LOOK = [(_r.uniform(-0.6, 0.6), _r.randrange(6), _r.randrange(4), _r.randrange(5)) for _ in LIGHT_PTS]


def flashlights(g, bills, glows, u=1.0, people=True, glow_every=3, near=None, rad=0.55, grad=1.3, gI=34):
    for i, p in enumerate(LIGHT_PTS):
        if near is not None and np.linalg.norm(p - near[0]) > near[1]:
            continue
        hd, sc, sk, hr = LIGHT_LOOK[i]
        if people:
            person(g, float(p[0]), float(p[1]), float(p[2]), hd, ADULTS[sc], skin=SKINS[sk], hair=HAIRS[hr],
                   arms_up=0.95, scale=0.8, look_up=0.5)
        if u >= LIGHT_ON[i]:
            fl = clip01((u - LIGHT_ON[i]) / 0.05)
            q = (float(p[0]), float(p[1]) + 4.6, float(p[2]))
            bills.append((q, rad * (0.6 + 0.4 * fl), (255, 246, 206), True))
            if i % glow_every == 0:
                glows.append((q, grad, (255, 226, 150), gI))


# ---------------------------------------------------------------- Grundklasse
class GShot:
    world = "far"
    n = float(G.N_NOW)
    keys = [(0, (300, 120, 300), (0, 0, 0)), (1, (300, 120, 300), (0, 0, 0))]
    fov = 62.0
    lights = (0.0, 0.0)
    sky0, sky1 = DAY, DAY
    stars = (0.0, 0.0)
    clouds = "ring"
    cloud_dark = 1.0
    sun = 1.0
    moon = False
    light = (0.45, 0.85, 0.3)
    amb, diff = 0.5, 0.55

    def __init__(self, s, e, segs, **kw):
        self.s, self.e, self.segs = s, e, segs

    def u(self, t):
        return clip01((t - self.s) / max(1e-3, self.e - self.s))

    def camera(self, u):
        ks = self.keys
        for (u0, p0, t0), (u1, p1, t1) in zip(ks, ks[1:]):
            if u <= u1:
                k = ease((u - u0) / max(1e-3, u1 - u0))
                return lerp3(p0, p1, k), lerp3(t0, t1, k)
        return ks[-1][1], ks[-1][2]

    def fov_at(self, u):
        return self.fov

    def n_at(self, u):
        return self.n

    def nfun(self, u):
        return None

    def clock_at(self, t):
        return None

    def extra(self, g, t, u, bills, glows):
        pass

    def frame(self, t):
        u = self.u(t)
        pos, tgt = self.camera(u)
        cam = Cam(pos, tgt, self.fov_at(u))
        n, nf, ck = self.n_at(u), self.nfun(u), self.clock_at(t)
        if nf is None and ck is None and abs(n - round(n)) < 1e-6:
            A = G.city_cached(n)
        else:
            A = G.city(n, 0.0, ck or (10.0, 10.0), nf)
        A = merge(A, WORLDS[self.world])
        g = Geo()
        bills, glows = [], []
        self.extra(g, t, u, bills, glows)
        dyn = g.arrays()
        if dyn is not None:
            A = merge(A, dyn)
        if self.clouds:
            bills += G.cloud_set(self.clouds, t, dark=self.cloud_dark)
        far = self.world == "far"
        if self.sun:
            if far:
                G.sun(bills, glows, self.sun)
            else:
                bulb(bills, glows, self.sun)
        if self.moon:
            G.moon(bills, glows)
        k = ease(u)
        top, bot = mixc(self.sky0[0], self.sky1[0], k), mixc(self.sky0[1], self.sky1[1], k)
        st = self.stars[0] + (self.stars[1] - self.stars[0]) * k
        if far:
            fog, fn, ff, occ = mixc(bot, (205, 225, 245), 0.3), 250.0, 1600.0, (0.0, 900.0)
        else:
            fog, fn, ff, occ = mixc(top, bot, 0.5), 4000.0, 12000.0, (0.0, G.POT_IN)
        lights = self.lights[0] + (self.lights[1] - self.lights[0]) * k
        return render(A, cam, sky(top, bot, st), light=self.light, amb=self.amb, diff=self.diff, fog=fog, fog_near=fn,
                      fog_far=ff, lights_on=lights, bills=bills, glows=glows, occ=occ)


# ================================================================ Täuschung (blauer Himmel)
class Hook(GShot):
    keys = [(0, (262, 92, 300), (0, 104, 0)), (1, (214, 128, 258), (0, 122, 0))]

    def gn(self, u):
        return 18.0 + 12.0 * ease(min(1.0, u / 0.85))

    def n_at(self, u):
        return self.gn(u)

    def nfun(self, u):
        n = self.gn(u)
        return lambda B: n - 0.5 * B["ph"]

    def clock_at(self, t):
        k = ease(min(1.0, self.u(t) / 0.85))
        return (10.0 + 12 * k, 10.0 + 720 * k)


class Night(GShot):
    sky0 = sky1 = NIGHT
    stars = (1.0, 1.0)
    lights = (0.85, 0.85)
    sun, moon = 0.0, True
    cloud_dark = 0.3
    amb, diff = 0.36, 0.14
    keys = [(0, (-128, 152, -112), (-14, 118, 2)), (1, (-112, 146, -98), (-14, 116, 2))]

    def n_at(self, u):
        return G.N_NOW - 1 + clip01((u - 0.1) / 0.8)

    def nfun(self, u):
        return lambda B: G.N_NOW - 1 + clip01((u - 0.08 - 0.62 * B["ph"]) / 0.2)


class Legs(GShot):
    sky0 = sky1 = MORNING
    B = G.BY_TAG["stairs"]

    def man(self, u):
        return 7.25 + 1.5 * u

    def gran(self, u):
        return 6.1 + 4.4 * u

    def camera(self, u):
        p, _ = G.stair_pos(self.B, self.man(u), 0.8)
        cx = (self.B["x0"] + self.B["x1"]) / 2
        x = cx + 0.3 * (p[0] - cx)
        return (x - 2.0, p[1] + 5.5, p[2] + 22.0), (x + 0.5, p[1] + 2.6, p[2] - 1.0)

    def extra(self, g, t, u, bills, glows):
        k = int(self.man(u))
        G.stairs(g, self.B, k - 3, k + 5)
        p, hd = G.stair_pos(self.B, self.man(u), 0.8)
        person(g, p[0], p[1], p[2], hd, (90, 110, 160), (60, 60, 70), (230, 190, 150), (60, 40, 30), walk=t * 6.0,
               scale=0.85)
        for i in range(3):
            ph = (t * 1.6 + i / 3) % 1.0
            bills.append(((p[0] + (i - 1) * 0.6, p[1] + 5.0 + ph * 1.4, p[2] + 0.5 + ph * 0.8),
                          0.2 * (1 - ph) + 0.06, (110, 180, 255), True))
        q, hq = G.stair_pos(self.B, self.gran(u), 1.9)
        person(g, q[0], q[1], q[2], hq, (240, 150, 190), (120, 90, 140), (250, 214, 184), (222, 222, 228),
               walk=t * 15.0, scale=0.82)


class MyHouse(GShot):
    fov = 78.0
    MINE = G.BY_TAG["mine"]

    def grow(self, u):
        return ease(clip01((u - 0.4) / 0.5))

    def nfun(self, u):
        k = self.grow(u)
        mine = self.MINE
        return lambda B: (1.0 + (G.N_NOW - 1.0) * k) if B is mine else float(G.N_NOW)

    def camera(self, u):
        h = G.house_h(self.MINE, 1.0 + (G.N_NOW - 1.0) * self.grow(u))
        ty = 4.0 + 0.3 * h
        return (-35.4, 1.7, 11.8), (-35.0, ty, 21.0)

    def extra(self, g, t, u, bills, glows):
        kid(g, 0, -35.0, 18.6, 0.0, look_up=0.3 + 0.5 * self.grow(u))


class Tower(GShot):
    sun = 0.0
    keys = [(0, (-72.0, 136.0, 72.0), (0.0, 168.0, 0.0)), (1, (-60.0, 148.0, 60.0), (0.0, 212.0, 0.0))]


class Rain(GShot):
    keys = [(0, (-140, 55, -175), (0, 55, 0)), (1, (-250, 105, -315), (0, 62, 0))]
    sun = 1.3

    def extra(self, g, t, u, bills, glows):
        G.rain(bills, t, r=80, top=200, n=700, rad=0.62, speed=150, col=(96, 140, 226))


class Friend(GShot):
    keys = [(0, (26.0, 3.0, 17.6), (2.0, 6.0, 11.0)), (1, (21.0, 3.4, 17.2), (1.0, 10.0, 12.0))]

    def extra(self, g, t, u, bills, glows):
        G.cabin(g, 0.4, door=1.0, kids=False)
        k = ease(min(1.0, u / 0.85))
        turn = ease((u - 0.8) / 0.15)
        hd = -math.pi / 2 - turn * math.pi / 2
        walk = t * 8 if u < 0.85 else 0.0
        kid(g, 0, 15.0 - 13.5 * k, 15.6, hd, walk=walk, look_up=0.5 * turn)
        kid(g, 2, 16.6 - 13.0 * k, 17.0, hd, walk=walk + 1.2, look_up=0.5 * turn)


def cabin_kids(g, ey, door, spread=1.3, z=10.6, look=0.0):
    G.cabin(g, ey, door, kids=False)
    kid(g, 0, -spread, z, 0.0, y=ey, look_up=look)
    kid(g, 2, spread, z, 0.0, y=ey, look_up=look)


class Elevator(GShot):
    def ey(self, u):
        return 0.4 + 160.0 * ease(clip01((u - 0.08) / 0.92))

    def camera(self, u):
        e = self.ey(u)
        return (5.0, e + 4.6, 18.5), (0.0, e + 2.6 - 4.0 * u, 11.0)

    def extra(self, g, t, u, bills, glows):
        cabin_kids(g, self.ey(u), 1.0 - ease(u / 0.08))

    def overlay(self, img, t):
        s, e = self.segs[0]
        uu = clip01((t - s) / max(1e-3, e - s))
        pts = [(0.0, 0.0), (0.22, 0.0), (0.5, 2.0), (0.75, math.log10(500)), (0.97, 3.0), (1.0, 3.0)]
        lv = float(np.interp(uu, [p[0] for p in pts], [p[1] for p in pts]))
        num = max(1, int(round(10 ** lv)))
        if t < self.s + 0.15:
            return
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = 330, 150, 750, 290
        d.rounded_rectangle((x0, y0, x1, y1), 26, fill=(22, 22, 28), outline=(90, 90, 100), width=5)
        d.polygon([(x0 + 52, y0 + 98), (x0 + 92, y0 + 98), (x0 + 72, y0 + 50)], fill=(255, 120, 60))
        txt = f"{num}"
        bb = d.textbbox((0, 0), txt, font=F_NUM)
        d.text((x1 - 40 - (bb[2] - bb[0]) - bb[0], (y0 + y1) / 2 - (bb[3] - bb[1]) / 2 - bb[1]), txt, font=F_NUM,
               fill=(255, 140, 70))


class Above(GShot):
    sky0, sky1 = DAY, HIGH
    clouds = "sea"

    def ey(self, u):
        return 160.4 + (TOP - 160.4) * ease(min(1.0, u / 0.45))

    def camera(self, u):
        e = self.ey(u)
        return (0.0, e + 5.1, 8.45), (0.0, e + 4.0, 30.0)

    def extra(self, g, t, u, bills, glows):
        cabin_kids(g, self.ey(u), ease((u - 0.55) / 0.25), spread=0.95, z=12.3)


class Eye(GShot):
    sky0 = sky1 = HIGH
    clouds = "sea"
    light = (0.3, 0.6, -0.75)

    def fov_at(self, u):
        return 62.0 - 12.0 * ease(u)

    def camera(self, u):
        return (0.0, TOP + 5.1, 8.45), (0.0, TOP + 4.0, 30.0)

    def extra(self, g, t, u, bills, glows):
        cabin_kids(g, TOP, 1.0, spread=0.95, z=12.3, look=0.25 * ease(u / 0.4))
        drop = 430.0 * (1.0 - back(min(1.0, u / 0.4)))
        bl = math.sin(math.pi * clip01((u - 0.72) / 0.09))
        G.head_only(g, (94.0, TOP + 5.1 - 19.8 + drop, 442.0), blink=bl)


# ================================================================ Wahrheit (Zimmer)
class PotShot(GShot):
    world = "pot"
    sky0 = sky1 = ROOM_D
    clouds = None
    light = LP
    n = float(N2)


class Reveal(PotShot):
    clouds = "pot"
    n = float(G.N_NOW)
    keys = [(0, (-22.0, 302.0, -48.0), (405.0, 765.0, 270.0)), (0.32, (-150.0, 440.0, -520.0), (160.0, 520.0, 260.0)),
            (1, (-760.0, 1280.0, -2750.0), (0.0, 360.0, 260.0))]

    def extra(self, g, t, u, bills, glows):
        G.girl(g, look=0.5, r_arm=(0.12, 0.0), l_arm=(0.12, 0.0), blink=math.sin(math.pi * clip01((u - 0.8) / 0.06)))
        G.watering_can(g, (-640.0, G.POT_Y0 + 2.8 * 72.0, -260.0), 0.6, 0.0)


class Water(PotShot):
    world = "potn"
    sky0 = sky1 = ROOM_N
    lights = (0.8, 0.8)
    sun = 0.0
    amb, diff = 0.34, 0.2
    keys = [(0, (-880.0, 560.0, -1500.0), (0.0, 440.0, 240.0)), (1, (-800.0, 520.0, -1380.0), (0.0, 420.0, 240.0))]

    def n_at(self, u):
        return G.N_NOW + clip01((u - 0.3) / 0.6)

    def nfun(self, u):
        return lambda B: G.N_NOW + clip01((u - 0.28 - 0.5 * B["ph"]) / 0.2)

    def extra(self, g, t, u, bills, glows):
        h = G.girl(g, look=0.55, r_arm=(1.2, 0.5))
        hp = h["r"][0]
        tilt = 0.1 + 0.5 * ease(u / 0.2)
        rose, d = G.watering_can(g, hp, math.atan2(hp[2], -hp[0]), tilt)
        if tilt > 0.35:
            G.water(bills, rose, d, t, n=110)
        bills.append(((1650.0, 1500.0, 1790.0), 110.0, (236, 236, 214), True))


class Scissors(PotShot):
    sky0 = sky1 = ROOM_E
    sun = 0.0
    amb, diff = 0.44, 0.42
    keys = [(0, (-44.0, 196.0, -86.0), (40.0, 410.0, 80.0)), (1, (-38.0, 204.0, -78.0), (38.0, 420.0, 80.0))]

    def arm(self, u):
        k = ease(u / 0.45)
        return (0.75 + 0.42 * k, 0.35 + 0.37 * k)

    def extra(self, g, t, u, bills, glows):
        pos, _ = self.camera(u)
        h = G.girl(g, look=0.45 + 0.1 * ease(u / 0.45), r_arm=self.arm(u))
        op = 0.55 + (0.4 * math.sin(t * 9.0) if u > 0.45 else 0.35)
        hold_scissors(g, h["r"][0], pos, 74.0, op)


def hold_scissors(g, hp, cam_pos, S=74.0, op=0.6):
    """Schere in der Hand: Klingen Richtung Turmspitze, Klingenebene zur Kamera gedreht."""
    spire = np.array([0.0, G.tower_h(N2) + 26.0, 0.0], np.float32)
    d = nrm(spire - hp)
    y = -d
    zc = np.asarray(cam_pos, np.float32) - hp
    z = nrm(zc - y * float(np.dot(zc, y)))
    x = np.cross(y, z)
    M = np.stack([x, y, z], 1)
    G.scissors(g, hp + d * S * 1.0, M, S, op)


def roof_of(cx, cz):
    B = min(G.LAYOUT, key=lambda b: math.hypot((b["x0"] + b["x1"]) / 2 - cx, (b["z0"] + b["z1"]) / 2 - cz))
    return B, G.house_h(B, N2) + 0.8


class Lights(PotShot):
    world = "potn"
    sky0 = sky1 = ROOM_N
    lights = (0.75, 0.45)
    sun = 0.0
    amb, diff = 0.32, 0.18
    keys = [(0, (-120.0, 196.0, -80.0), (0.0, 110.0, 0.0)), (1, (-86.0, 186.0, -104.0), (10.0, 100.0, 10.0))]

    def extra(self, g, t, u, bills, glows):
        pos, _ = self.camera(u)
        h = G.girl(g, look=SMILE_LOOK, r_arm=(1.17, 0.72))
        hold_scissors(g, h["r"][0], pos, 74.0, 0.8)
        flashlights(g, bills, glows, u)


class Smiley(PotShot):
    world = "potn"
    sky0 = sky1 = ROOM_N
    lights = (0.3, 0.05)
    sun = 0.0
    amb, diff = 0.3, 0.16

    def fov_at(self, u):
        return 30.0 - 6.0 * ease(u)

    def camera(self, u):
        return tuple(_E0 + np.array([0.0, 22.0, 18.0], np.float32)), (0.0, 50.0, -4.0)

    def extra(self, g, t, u, bills, glows):
        flashlights(g, bills, glows, 1.0, people=False, rad=1.9, grad=3.0, gI=26)


class Smile(PotShot):
    world = "potn"
    sky0 = sky1 = ROOM_N
    lights = (0.05, 0.05)
    sun = 0.0
    amb, diff = 0.42, 0.2
    RB, RY = roof_of(-30.0, -30.0)

    def camera(self, u):
        B, y = self.RB, self.RY
        cx, cz = (B["x0"] + B["x1"]) / 2, (B["z0"] + B["z1"]) / 2
        return (cx + 2.5, y + 3.2, cz - 6.0), (-5.0, 560.0 + 40 * ease(u), 190.0)

    def extra(self, g, t, u, bills, glows):
        k = ease((u - 0.2) / 0.35)
        h = G.girl(g, look=SMILE_LOOK, r_arm=(1.17 - 1.05 * k, 0.72 - 0.65 * k), smile=ease((u - 0.55) / 0.2),
                   iris=(0.0, -0.6))
        hold_scissors(g, h["r"][0], self.camera(u)[0], 74.0, 0.1)
        B, y = self.RB, self.RY
        cx, cz = (B["x0"] + B["x1"]) / 2, (B["z0"] + B["z1"]) / 2
        for i, dx in ((0, -1.6), (2, 1.6)):
            kid(g, i, cx + dx, cz - 2.0, 0.0, arms_up=0.95, look_up=0.8, y=y)
            q = (cx + dx, y + 4.4, cz - 1.0)
            bills.append((q, 0.3, (255, 246, 206), True))
            glows.append((q, 0.35, (255, 226, 150), 40))
        flashlights(g, bills, glows, 1.0, people=False)


class Ending(PotShot):
    fov = 75.0
    keys = [(0, (-120.0, 6.0, -232.0), (0.0, 200.0, 120.0)), (1, (-114.0, 7.0, -222.0), (0.0, 215.0, 120.0))]

    def extra(self, g, t, u, bills, glows):
        h = G.girl(g, look=0.55, r_arm=(1.2, 0.5), smile=1.0)
        hp = h["r"][0]
        rose, d = G.watering_can(g, hp, math.atan2(hp[2], -hp[0]), 0.55)
        G.rain(bills, t, cx=float(rose[0]) * 0.5, cz=float(rose[2]) * 0.5, r=70, top=float(rose[1]), n=520, rad=0.45,
               speed=170, col=(150, 196, 255))
        rnd = random.Random(4)
        for i in range(9):
            x, z = -106 + rnd.uniform(-8, 8), -200 + rnd.uniform(-4, 6)
            wave = 0.75 + 0.2 * math.sin(t * 6 + i)
            person(g, x, 0, z, rnd.uniform(-0.5, 0.5), ADULTS[i % 6], skin=SKINS[i % 4], hair=HAIRS[i % 5],
                   arms_up=wave, look_up=0.8, scale=0.9)
        kid(g, 0, -112.0, -210.0, 0.3, arms_up=0.8 + 0.15 * math.sin(t * 7), look_up=0.8)
        kid(g, 2, -108.0, -211.0, -0.2, arms_up=0.8 + 0.15 * math.sin(t * 7 + 1), look_up=0.8)


class Outro(PotShot):
    def camera(self, u):
        a = -0.55 + 0.5 * ease(u)
        r = 1650.0 - 250.0 * ease(u)
        return (r * math.sin(a), 820.0, -r * math.cos(a)), (0.0, 420.0, 160.0)

    def extra(self, g, t, u, bills, glows):
        h = G.girl(g, look=0.5, r_arm=(1.2, 0.5), l_arm=(2.5, 0.25 + 0.25 * math.sin(t * 7)), smile=1.0)
        hp = h["r"][0]
        G.watering_can(g, hp, math.atan2(hp[2], -hp[0]), 0.0)
