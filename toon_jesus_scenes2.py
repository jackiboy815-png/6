#!/usr/bin/env python3
"""Szenen 9-16 für "Jesus und der Sturm": Schlaf, Wecken, Aufstehen, "Schweig!", Stille, Frage, Staunen, Abspann."""
import math
import random

from PIL import ImageDraw

import toon_jesus as J
from toon_engine import ease, otext, put
from toon_jesus_scenes import (NIGHT, STORM, VH, VS, VW, W_NIGHT, W_STORM, boat, boat_on, clip01, flash, group, gunwale,
                               lightning, mixs, moon, rain, sky, stars, storm_clouds, water, waves, wind_lines, zzz)


def stern(img, t, sb, x, y, rot, sleeper_eyes="closed", extra=(), sleeper=True, wet=0.6):
    """Heck des Bootes in Großaufnahme (Rumpf + schlafender Jesus + weitere Figuren)."""
    items = []
    for sp, lx, ly in extra:
        items.append((sp, lx * sb, ly * sb, {}))
    if sleeper:
        items.append((J.sleeper(s=sb * 0.78, eyes=sleeper_eyes, mouth="smile"), 790 * sb, 492 * sb, {}))
    items.append((J.hull(s=sb, wet=wet), 500 * sb, 600 * sb, {}))
    g = group(items, 1000 * sb, 760 * sb, 500 * sb, 600 * sb)
    put(img, g, x, y, rot=rot)


# ================================================================ 9 "Und Jesus? Der schlief."
class Schlaf(VS):
    def frame(self, t):
        img = sky(*STORM)
        storm_clouds(img, t, y=40)
        yt = waves(t, 1060, 90, 1.6)
        img = water(img, yt, W_STORM, foam_w=0)
        rot = 3.5 * math.sin(t * 1.7)
        stern(img, t, 2.6, -330, 1560 + 20 * math.sin(t * 1.7), rot)
        img = water(img, waves(t, 1640, 40, 1.6), W_STORM, foam_w=12)
        zzz(img, 650, 1030, t)
        rain(img, t, n=170)
        return img

    def camera(self, t):
        return (1.0 + 0.06 * ease(self.u(t)), VW / 2, VH / 2, 3)


# ================================================================ 10 Wecken
class Wecken(VS):
    def frame(self, t):
        u = self.u(t)
        img = sky(*STORM)
        storm_clouds(img, t, y=40)
        yt = waves(t, 1000, 100, 1.7)
        img = water(img, yt, W_STORM, foam_w=0)
        shake = 8 * math.sin(t * 24) if u < 0.75 else 0.0
        awake = u > 0.78
        m = self.talk(t, "andreas")
        extra = [(J.figure("andreas", "forward", "shout" if m == "talk" else "open", "wide", wind=0.9, wet=True,
                           s=1.3 * 0.95), 560 + shake / 1.3, 690),
                 (J.figure("johannes", "forward", "worried", "wide", wind=0.9, wet=True, s=1.3 * 0.95), 440, 690)]
        stern(img, t, 1.3, 260, 1420 + 14 * math.sin(t * 1.7), 2.5 * math.sin(t * 1.7),
              sleeper_eyes="open" if awake else "closed", extra=extra)
        img = water(img, waves(t, 1500, 50, 1.7), W_STORM, foam_w=12)
        rain(img, t, n=200)
        wind_lines(img, t, n=5)
        return img

    def camera(self, t):
        return (1.0, VW / 2, VH / 2, 6)


# ================================================================ 11 Jesus steht auf
class Aufstehen(VS):
    BOLTS = (0.6, 2.4)

    def frame(self, t):
        u, tt = self.u(t), t - self.s
        img = sky(*STORM)
        storm_clouds(img, t, y=40)
        L = lightning(tt, self.BOLTS)
        if L > 0.05:
            put(img, J.bolt(11 + int(tt)), 180 + 600 * (int(tt) % 2), 60, sc=1.3)
        yt = waves(t, 1080, 110, 1.8)
        img = water(img, yt, W_STORM, foam_w=0)
        rise = ease(u / 0.35)
        jy = 1380 - 120 * rise
        extra = [(J.figure("jesus", "down", "smile", "open", wind=1.0, s=2.1 * 0.95), 700, 690 - 110 * rise)]
        stern(img, t, 2.1, -100, jy + 260 + 14 * math.sin(t * 1.7), 2.0 * math.sin(t * 1.7), extra=extra,
              sleeper=False)
        img = water(img, waves(t, 1700, 50, 1.8), W_STORM, foam_w=12)
        rain(img, t, n=220)
        wind_lines(img, t)
        return flash(img, L)

    def camera(self, t):
        return (1.0 + 0.08 * ease(self.u(t)), VW / 2 + 60, VH / 2 - 80, 6)


# ================================================================ 12 "Schweig! Sei still!"
class Befehl(VS):
    def frame(self, t):
        u = self.u(t)
        img = sky(*STORM)
        storm_clouds(img, t, y=40)
        yt = waves(t, 1180, 120, 1.9)
        img = water(img, yt, W_STORM, foam_w=12)
        m = self.talk(t, "jesus_laut")
        put(img, J.upper("jesus", "command", "open" if m == "talk" else "smile", "open", wind=1.0, s=2.2), 470, 1920)
        gunwale(img, 1540, 3 * math.sin(t * 1.9))
        rain(img, t, n=int(260 * (1 - 0.5 * clip01((u - 0.75) / 0.25))))
        wind_lines(img, t, n=8)
        return img

    def camera(self, t):
        u = self.u(t)
        return (1.0 + 0.1 * ease(u), VW / 2 - 40, VH / 2 - 60, 10 * (1 - ease((u - 0.8) / 0.2)))


# ================================================================ 13 Stille
class Stille(VS):
    def frame(self, t):
        u = self.u(t)
        k = ease(u / 0.16)
        img = sky(*mixs(STORM, NIGHT, k))
        stars(img, k)
        moon(img, 780, 360, 76, k)
        if k < 1:
            storm_clouds(img, t, 1 - k, y=40 - 600 * k)
        amp = 110 * (1 - k) + 1.5
        yt = waves(t, 1080, amp, 1.0)
        img = water(img, yt, W_NIGHT, foam=(200, 210, 240), foam_w=int(10 * (1 - k)) + 2)
        d = ImageDraw.Draw(img, "RGBA")
        for j in range(14):
            y = 1110 + j * 30
            w = (70 - j * 3) * k + 10 * math.sin(t * 1.5 + j)
            d.line([(780 - w, y), (780 + w, y)], fill=(250, 246, 220, int(150 * k)), width=6)
        yb = waves(t, 1210, amp * 0.8 + 1.0, 1.0)
        y, rot = boat_on(yb, 520)
        crew = {"petrus": ("hold", "o", "wide"), "andreas": ("down", "o", "wide"),
                "johannes": ("cheeks", "o", "wide"), "jakobus": ("down", "o", "wide"),
                "jesus": ("down", "smile", "open")}
        boat(img, 520, y, rot * (1 - k), 0.95, crew, sail=0.0, wet=0.5, t=t)
        img = water(img, yb + 22, W_NIGHT, foam=(200, 210, 240), foam_w=4)
        return img

    def camera(self, t):
        return (1.0 + 0.04 * ease(self.u(t)), VW / 2, VH / 2, 0)


def night_bg(t):
    img = sky(*NIGHT)
    stars(img, 1.0)
    moon(img, 800, 330, 70)
    img = water(img, waves(t, 1250, 2.0, 0.7), W_NIGHT, foam=(200, 210, 240), foam_w=3)
    d = ImageDraw.Draw(img, "RGBA")
    for j in range(8):
        y = 1290 + j * 42 + 6 * math.sin(t * 1.3 + j)
        w = 46 - j * 3 + 10 * math.sin(t * 1.7 + j * 2)
        xo = 8 * math.sin(t * 1.1 + j)
        d.line([(800 - w + xo, y), (800 + w + xo, y)], fill=(250, 246, 220, 80), width=5)
    return img


# ================================================================ 14 "Warum habt ihr solche Angst?"
class Frage(VS):
    def frame(self, t):
        img = night_bg(t)
        m = self.talk(t, "jesus") or "smile"
        put(img, J.upper("jesus", "open", m, "open", s=2.3), 540, 1920)
        gunwale(img, 1520)
        return img

    def camera(self, t):
        return (1.0 + 0.05 * ease(self.u(t)), VW / 2, VH / 2 + 40, 0)


# ================================================================ 15 Staunen
class Staunen(VS):
    def frame(self, t):
        u = self.u(t)
        img = night_bg(t)
        look = u > 0.15
        put(img, J.upper("petrus", "down", "o", "sideR" if look else "wide", s=1.9), 290, 1920)
        put(img, J.upper("johannes", "cheeks", "o", "sideL" if look else "wide", s=1.9), 800, 1920)
        gunwale(img, 1520)
        return img

    def camera(self, t):
        return (1.0 + 0.04 * ease(self.u(t)), VW / 2, VH / 2 + 80, 0)


# ================================================================ 16 Abspann: Morgendämmerung
DAWN = ((58, 70, 140), (252, 186, 150))
W_DAWN = ((170, 150, 190), (40, 50, 100))


class Outro(VS):
    def frame(self, t):
        u = self.u(t)
        k = ease(u)
        img = sky(*mixs(NIGHT, DAWN, k))
        stars(img, 1 - k)
        put(img, J.hills((96, 90, 120), (130, 112, 140)), 0, 1040)
        img = water(img, waves(t, 1040, 3.0, 0.7), mixs(W_NIGHT, W_DAWN, k), foam=(230, 210, 220), foam_w=3)
        yb = waves(t, 1210, 6, 0.7)
        x = 440 + 140 * u
        y, rot = boat_on(yb, x)
        crew = {"petrus": ("hold", "smile", "open"), "andreas": ("down", "smile", "happy"),
                "johannes": ("down", "smile", "open"), "jakobus": ("row", "smile", "open"),
                "jesus": ("down", "smile", "open")}
        boat(img, x, y, rot, 0.92, crew, sail=1.0, t=t)
        img = water(img, yb + 22, mixs(W_NIGHT, W_DAWN, k), foam=(230, 210, 220), foam_w=5)
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(3):
            bx = (200 + i * 140 + t * 60) % (VW + 200) - 100
            by = 520 + 40 * i + 10 * math.sin(t * 3 + i)
            d.line([(bx - 22, by), (bx, by + 10), (bx + 22, by)], fill=(40, 40, 60, 220), width=5)
        return img

    def overlay(self, img, t):
        k = clip01((t - self.s - 0.4) / 0.6)
        if k > 0:
            otext(img, VW / 2, 250, "Markus 4,35–41", 70, (255, 248, 230), stroke=8, sc=max(0.01, ease(k)))

    def camera(self, t):
        return (1.0, VW / 2, VH / 2, 0)
