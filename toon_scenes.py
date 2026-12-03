#!/usr/bin/env python3
"""Szenen für "Die Arche", Teil 1: Hintergründe, Hook, Tag 10, Bauen, Tiere, Freunde, Warnung."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import toon_animals as an
import toon_people as tp
import toon_props as pr
from px_audio import add, nz, sine, sqw
from toon_engine import OL, H, W, Tz, back, ease, font, lin, mix, otext, paste, put, vgrad

DAY = ((92, 172, 240), (196, 228, 250))
NIGHT = ((12, 16, 44), (44, 54, 96))
STORM = ((50, 56, 76), (110, 116, 134))
_BG = {}
ARK_X, ARK_Y, ARK_S = 1240, 930, 1.55
RAMP = [(-180, 1010), (150, 1010), (682, 640)]


def cached(key, fn):
    if key not in _BG:
        _BG[key] = fn()
    return _BG[key]


def garten():
    def fn():
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for (x, r, col) in ((300, 520, (120, 186, 110)), (1100, 640, (104, 172, 98)), (1800, 500, (120, 186, 110))):
            d.ellipse([x - r, 760, x + r, 760 + 2 * r], fill=col)
        put(img, pr.haus(300, 330, (236, 214, 170), (170, 70, 60)), 1770, 862)
        put(img, pr.baum(320), 1500, 864)
        put(img, pr.baum(260), 520, 864)
        for x in range(-40, W, 600):
            put(img, pr.zaun(600), x, 862)
        d.rectangle([0, 860, W, H], fill=(112, 190, 84))
        for y in range(880, H, 46):
            d.rectangle([0, y, W, y + 20], fill=(104, 180, 78))
        put(img, pr.haus(360, 420, (250, 230, 200), (60, 110, 170)), 90, 1030)
        return img
    return cached("garten", fn)


def sky(top, bottom):
    key = ("sky", top, bottom)
    if key not in _BG and len(_BG) > 40:
        _BG.pop(next(k for k in _BG if k[0] == "sky"), None)
    return cached(key, lambda: vgrad(W, H, top, bottom)).copy()


def along(path, d):
    """Punkt auf einem Polygonzug nach Strecke d (None, wenn am Ende)."""
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if d <= seg:
            k = d / seg
            return x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
        d -= seg
    return None


def ramp(img):
    d = ImageDraw.Draw(img)
    (x0, y0), (x1, y1) = RAMP[1], RAMP[2]
    d.line([(x0 - 30, y0 + 10), (x1, y1 + 14)], fill=OL, width=34)
    d.line([(x0 - 30, y0 + 10), (x1, y1 + 14)], fill=(196, 140, 84), width=24)
    for k in range(1, 9):
        x, y = x0 - 30 + (x1 - x0 + 30) * k / 9, y0 + 10 + (y1 - y0 + 4) * k / 9
        d.line([(x - 10, y - 4), (x + 10, y + 6)], fill=(150, 100, 56), width=5)


def ark(img, stage=5, lit=False, x=ARK_X, y=ARK_Y, sc=ARK_S, rot=0.0):
    d = ImageDraw.Draw(img)
    if rot == 0 and sc == ARK_S:
        for bx in (980, 1480):
            d.rounded_rectangle([bx - 30, 880, bx + 30, 940], 6, fill=(150, 100, 56), outline=OL, width=5)
    put(img, pr.arche(stage, lit), x, y, sc=sc, rot=rot)


def cal(img, n, t, t_change=None, label=None):
    """Countdown-Kalender oben links, klappt beim Wechsel kurz zusammen."""
    sy = 1.0
    if t_change is not None and 0 <= t - t_change < 0.3:
        sy = abs(math.cos((t - t_change) / 0.3 * math.pi))
    put(img, pr.kalender(n, label), 170, 190, sc=0.85, sy=max(0.05, sy), rot=-4)


def clouds(img, t, dark=False, speed=20):
    for i, (x, y, w) in enumerate(((200, 150, 260), (760, 100, 200), (1300, 180, 300), (1750, 120, 220))):
        xx = (x + t * speed * (1 + i * 0.3)) % (W + 400) - 200
        put(img, pr.wolke(w, dark), xx, y)


# ================================================================ Hook
class Hook(Tz):
    def setup(self):
        self.t1 = self.segs[1][0] if len(self.segs) > 1 else self.e - 2

    def frame(self, t):
        img = sky((120, 190, 245), (220, 238, 252))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 700, W, H], fill=(60, 140, 210))
        for k in range(8):
            y = 720 + k * 46
            d.line([(0, y), (W, y)], fill=(80, 160, 225), width=4)
        k = lin(t, self.s, self.t1, 0.18, 0.32)
        put(img, pr.welle(), 1500, 720, sc=k)
        d.polygon([(0, 700), (760, 700), (980, H), (0, H)], fill=(240, 214, 150))
        for i, x in enumerate(range(-40, 700, 150)):
            put(img, pr.hochhaus(140, 300 + (i * 97) % 220, mix((150, 170, 200), (220, 180, 160), (i % 3) / 2),
                                 0.0, i), x, 706)
        if t >= self.t1:
            kk = back((t - self.t1) / 0.5)
            put(img, pr.arche(5), 1000, 1060, sc=0.95 * kk)
            put(img, tp.ich("cheer", int(t * 4) % 2, "open", hat=True, eyes="happy"), 1040, 840, sc=0.5 * kk)
        return img

    def camera(self, t):
        return (1.0 + 0.04 * ease(self.u(t)), W / 2, H / 2, 0)

    def overlay(self, img, t):
        if t < self.t1:
            k = back((t - self.s) / 0.45)
            otext(img, W / 2, 260, "IN 10 TAGEN", 120, sc=max(0.01, k))
            otext(img, W / 2, 400, "KOMMT EIN TSUNAMI!", 130, (255, 80, 70), sc=max(0.01, k), rot=-2)
        else:
            k = back((t - self.t1) / 0.4)
            otext(img, W / 2, 200, "ALSO HABE ICH EINE", 100, sc=max(0.01, k))
            otext(img, W / 2, 330, "ARCHE GEBAUT", 140, (255, 214, 60), sc=max(0.01, k), rot=2)

    def cues(self, out):
        add(out, sine(40, 2.0, 1.5), self.s + 0.05, 1.0)
        add(out, nz(1.2, 3, 30), self.s + 0.05, 0.6)
        add(out, sine(220, 0.4, 6), self.t1, 0.0)
        tt = np.arange(int(0.35 * 44100)) / 44100
        add(out, np.sin(2 * np.pi * (300 + 900 * tt) * tt) * np.exp(-tt * 6), self.t1 + 0.05, 0.5)


# ================================================================ Tag 10
class Tag10(Tz):
    def setup(self):
        self.t_n = self.segs[1][0] if len(self.segs) > 1 else self.e
        self.t_sad = self.segs[2][0] if len(self.segs) > 2 else self.e

    def frame(self, t):
        img = sky(*DAY)
        put(img, pr.sonne(), 1650, 150, rot=t * 10)
        clouds(img, t)
        rise = ease((t - self.t_n + 0.4) / 0.5) if t > self.t_n - 0.4 else 0
        laugh = t > self.t_n + 0.2
        put(img, tp.nachbar("laugh" if laugh else "stand"), 1260, 1040 - 280 * rise, sc=0.9)
        paste(img, garten(), 0, 0)
        put(img, pr.schrott(), 1080, 1010, sc=1.25)
        sad = t > self.t_sad
        put(img, tp.ich("hammer", 0, "worried" if sad else "smile", hat=True), 640, 1020, sc=0.85,
            sy=1 + 0.02 * math.sin(t * 6))
        if laugh:
            for i in range(3):
                ph = (t * 0.8 + i / 3) % 1
                otext(img, 1300 + 90 * math.sin(i * 2.1 + t), 560 - ph * 260, "HA", 60 + i * 10,
                      (255, 255, 255), stroke=7, rot=(-10 + i * 10))
        return img

    def overlay(self, img, t):
        cal(img, 10, t, self.s + 0.1)

    def cues(self, out):
        for k in range(6):
            add(out, sine(2600 + 300 * (k % 3), 0.12, 20), self.s + 0.5 + k * 0.7, 0.05)
        t = self.t_n + 0.25
        while t < self.t_sad + 0.8:
            for j in range(3):
                tt = np.arange(int(0.13 * 44100)) / 44100
                f = 230 - j * 20
                v = np.sin(2 * np.pi * f * tt) * np.sin(np.pi * tt / 0.13) + 0.3 * np.random.randn(len(tt))
                add(out, v * 0.5, t + j * 0.17, 0.35)
            t += 1.1


# ================================================================ Bauen (Zeitraffer)
class Bauen(Tz):
    PERIOD = 2.4

    def phase(self, t):
        return ((t - self.s) / self.PERIOD) % 1.0

    def night(self, t):
        ph = self.phase(t)
        return max(0.0, min(1.0, (abs(ph - 0.75) < 0.25) * (1 - abs(ph - 0.75) / 0.25) * 1.6))

    def frame(self, t):
        n = self.night(t)
        img = sky(mix(DAY[0], NIGHT[0], n), mix(DAY[1], NIGHT[1], n))
        ph = self.phase(t)
        a = ph * 2 * math.pi
        put(img, pr.sonne(), W / 2 - 800 * math.cos(a), 900 - 700 * math.sin(a), sc=0.8)
        put(img, pr.mond(), W / 2 + 800 * math.cos(a), 900 + 700 * math.sin(a))
        clouds(img, t, speed=160)
        paste(img, garten(), 0, 0)
        stage = min(4, int(lin(t, self.s + 0.2, self.e - 0.6, 0, 4.99)))
        ark(img, max(0, stage), lit=n > 0.4 and stage >= 4)
        hit = int(t * 6) % 2
        put(img, tp.ich("hammer", hit, "open" if hit else "smile", hat=True), 520, 1020, sc=0.85)
        if hit:
            otext(img, 640, 820, "BONK!", 54, (255, 214, 60), stroke=7, rot=random.Random(int(t * 6)).uniform(-15, 15))
        if n > 0:
            ov = Image.new("RGBA", (W, H), (10, 16, 50, int(130 * n)))
            img.alpha_composite(ov)
        return img

    def overlay(self, img, t):
        k = lin(t, self.s, self.e, 0, 2.999)
        n = 9 - int(k)
        cal(img, n, t, self.s + int(k) * (self.e - self.s) / 3)

    def cues(self, out):
        k = self.s
        while k < self.e:
            add(out, sine(180, 0.08, 40), k, 0.5)
            add(out, nz(0.04, 60, 2), k, 0.4)
            k += 1 / 3


# ================================================================ Tiere
PARADE = [("katze", (240, 150, 60)), ("katze", (110, 110, 120)), ("hund", (176, 116, 70)), ("hund", (230, 220, 200)),
          ("huhn", None), ("huhn", None), ("hamster", None), ("hamster", None), ("giraffe", None), ("giraffe", None)]


def animal(kind, col, frame):
    if kind == "katze":
        return an.katze(frame, col)
    if kind == "hund":
        return an.hund(frame, col)
    return getattr(an, kind)(frame)


class Tiere(Tz):
    def setup(self):
        self.t0 = self.s + 0.4
        self.gap = (self.e - self.t0 - 2.2) / len(PARADE)

    def frame(self, t):
        img = sky(*DAY)
        put(img, pr.sonne(), 1650, 150, rot=t * 10)
        clouds(img, t)
        paste(img, garten(), 0, 0)
        ark(img, 4)
        ramp(img)
        total = sum(math.hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(RAMP, RAMP[1:]))
        for i, (kind, col) in reversed(list(enumerate(PARADE))):
            dist = (t - self.t0 - i * self.gap) * 420
            if dist < 0 or dist > total + 40:
                continue
            pos = along(RAMP, min(dist, total))
            if pos is None:
                continue
            a = 1 - max(0.0, (dist - total + 60) / 100)
            sc = 0.8 if kind == "giraffe" else 1.0
            put(img, animal(kind, col, int(dist / 40) % 2), pos[0], pos[1], sc=sc, alpha=a)
        put(img, tp.ich("clip", 0, "smile", hat=True), 420, 1060, sc=0.8)
        return img

    def overlay(self, img, t):
        cal(img, 6, t, self.s + 0.1)

    def cues(self, out):
        for i in range(len(PARADE)):
            at = self.t0 + i * self.gap + 1.6
            tt = np.arange(int(0.25 * 44100)) / 44100
            add(out, np.sin(2 * np.pi * (300 + 600 * tt / 0.25) * tt) * np.exp(-tt * 8), at, 0.25)


# ================================================================ Freunde
KIDS = [((240, 200, 165), (60, 40, 25), "1"), ((180, 130, 95), (20, 15, 10), "7"), ((230, 190, 160), (200, 160, 80), "9"),
        ((150, 105, 75), (30, 20, 15), "4"), ((245, 210, 180), (120, 60, 30), "10"), ((200, 150, 110), (40, 30, 20), "3"),
        ((236, 196, 160), (90, 60, 30), "8"), ((170, 120, 85), (20, 15, 10), "11")]


class Freunde(Tz):
    def setup(self):
        self.t_pizza = self.segs[1][0] if len(self.segs) > 1 else self.e - 2

    def frame(self, t):
        img = sky(*DAY)
        put(img, pr.sonne(), 1650, 150, rot=t * 10)
        clouds(img, t)
        paste(img, garten(), 0, 0)
        ark(img, 4)
        ramp(img)
        total = sum(math.hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(RAMP, RAMP[1:]))
        lead = None
        for i, (skin, hair, num) in reversed(list(enumerate(KIDS))):
            dist = (t - self.s - 0.3 - i * 0.45) * 380
            if dist < 0 or dist > total + 40:
                continue
            pos = along(RAMP, min(dist, total))
            a = 1 - max(0.0, (dist - total + 60) / 100)
            put(img, tp.kid(skin, hair, num, int(dist / 30) % 4), pos[0], pos[1], sc=0.85, alpha=a)
            if i == 0:
                lead = (pos, a)
        if lead and lead[1] > 0.5:
            (x, y), _ = lead
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([x - 150, y - 300, x + 20, y - 236], 10, fill=(30, 60, 160), outline=OL, width=5)
            d.text((x - 65, y - 268), "FC HAUSBUCH", font=font(30), fill=(245, 210, 30), anchor="mm")
        for j in range(2):
            dist = (t - self.t_pizza - j * 0.9) * 300
            if 0 <= dist <= total + 40:
                pos = along(RAMP, min(dist, total))
                a = 1 - max(0.0, (dist - total + 60) / 100)
                put(img, pr.kuehlschrank(), pos[0], pos[1] - abs(math.sin(t * 8)) * 8, sc=0.9, alpha=a)
        put(img, tp.ich("cheer", int(t * 4) % 2, "open", hat=True, eyes="happy"), 420, 1060, sc=0.8)
        return img

    def overlay(self, img, t):
        cal(img, 3, t, self.s + 0.1)

    def cues(self, out):
        k = self.s + 0.3
        while k < self.s + 0.3 + len(KIDS) * 0.45 + 1.4:
            add(out, nz(0.05, 50, 2), k, 0.2)
            k += 0.22
        for j in range(2):
            add(out, sine(70, 0.3, 10), self.t_pizza + j * 0.9 + 1.6, 0.7)


# ================================================================ Warnung
CROWD = [((90, 140, 200), (50, 35, 25)), ((230, 180, 60), (200, 160, 90)), ((200, 90, 120), (30, 20, 15)),
         ((120, 180, 110), (90, 60, 30)), ((240, 240, 240), (60, 40, 30)), ((160, 110, 200), (20, 15, 10))]


class Warnung(Tz):
    def setup(self):
        g = [s for s, e in self.segs]
        self.t_run, self.t_ask, self.t_ok = (g + [self.e] * 4)[1:4]

    def frame(self, t):
        img = sky(*STORM)
        clouds(img, t, dark=True, speed=90)
        paste(img, garten(), 0, 0)
        ark(img, 5, lit=True)
        ramp(img)
        total = sum(math.hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(RAMP, RAMP[1:]))
        for i, (shirt, hair) in enumerate(CROWD):
            dist = (t - self.t_run - i * 0.35) * 520
            if 0 <= dist <= total + 40:
                pos = along(RAMP, min(dist, total))
                a = 1 - max(0.0, (dist - total + 60) / 100)
                put(img, tp.person(shirt, hair, panic=True, frame=int(t * 6) % 2), pos[0], pos[1], sc=0.75, alpha=a)
        if t > self.t_ask - 0.6:
            if t < self.t_ok + 0.8:
                put(img, tp.nachbar("ask", "o"), 150, 1040, sc=0.8)
            else:
                dist = (t - self.t_ok - 0.8) * 420
                pos = along(RAMP[1:], min(dist, total - 330))
                if pos:
                    put(img, tp.nachbar("stand"), pos[0], pos[1], sc=0.8, alpha=1 - max(0.0, (dist - 500) / 100))
        pose = "point" if t > self.t_ok else "stand"
        put(img, tp.ich(pose, 0, "smile" if t > self.t_ok else "o", hat=True), 520, 1050, sc=0.8)
        d = ImageDraw.Draw(img)
        rnd = random.Random(int(t * 30))
        for _ in range(140):
            x, y = rnd.randrange(W + 200) - 100, rnd.randrange(H)
            d.line([(x, y), (x - 14, y + 34)], fill=(200, 210, 230, 120), width=2)
        return img

    def overlay(self, img, t):
        cal(img, 1, t, self.s + 0.1)
        if t < self.t_run + 0.5:
            x0, y0 = 520, 70
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([x0, y0, x0 + 600, y0 + 380], 26, fill=(40, 40, 50), outline=OL, width=8)
            d.rectangle([x0 + 24, y0 + 24, x0 + 576, y0 + 330], fill=(70, 110, 170))
            put(img, tp.sprecherin(), x0 + 300, y0 + 330, sc=1.2)
            band = Image.new("RGBA", (552, 58), (210, 30, 30, 255))
            bd = ImageDraw.Draw(band)
            tick = "EILMELDUNG +++ TSUNAMI-WARNUNG +++ "
            f = font(34)
            off = (t * 260) % bd.textlength(tick, font=f)
            bd.text((6 - off, 10), tick * 3, font=f, fill=(255, 255, 255))
            img.alpha_composite(band, (x0 + 24, y0 + 272))
            d.rounded_rectangle([x0 + 40, y0 + 40, x0 + 140, y0 + 84], 8, fill=(210, 30, 30))
            d.text((x0 + 90, y0 + 62), "LIVE", font=font(30), fill=(255, 255, 255), anchor="mm")

    def cues(self, out):
        n = int((self.t_run + 1.0 - self.s) * 44100)
        tt = np.arange(n) / 44100
        f = 700 + 180 * np.sin(2 * np.pi * 0.6 * tt)
        add(out, np.sin(2 * np.pi * np.cumsum(f) / 44100) * 0.25, self.s, 0.6)
        add(out, np.convolve(np.random.randn(int((self.e - self.s) * 44100)), np.ones(30) / 30, mode="same") * 2.0,
            self.s, 0.25)
        add(out, sine(38, 2.5, 1.2) + 0.0, self.s + 0.2, 0.7)
