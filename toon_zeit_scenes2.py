#!/usr/bin/env python3
"""Szenen für "Die Zeit-Waschmaschine", Teil 2: Zukunft, altes Ich, Schaum, Mathetest, Abspann."""
import math
import random

import numpy as np
from PIL import ImageDraw

import toon_people as tp
import toon_zeit_props as zp
from px_audio import add, nz, sine
from toon_engine import H, W, Tz, back, lin, otext, put, sprite
from toon_zeit_scenes import bg, bubble, machine, tunnel

CARS = [((240, 90, 90), 200, 380), ((90, 200, 240), 330, -300), ((250, 200, 60), 470, 240), ((180, 110, 240), 140, -420)]


def skyline(img):
    rnd = random.Random(7)
    for i in range(11):
        h = rnd.randint(360, 640)
        col = rnd.choice(((120, 140, 220), (90, 110, 190), (150, 120, 220), (90, 170, 200)))
        put(img, zp.zukunftshaus(160, h, col, i), 80 + i * 180, 880, sc=0.9)


def cars(img, t):
    for col, y, v in CARS:
        x = (t * v) % (W + 600) - 300 if v > 0 else W + 300 - (t * -v) % (W + 600)
        put(img, zp.flugauto(col), x, y + 12 * math.sin(t * 2 + y), flip=v < 0)


# ================================================================ Zukunft
class Zukunft(Tz):
    hard_in = True

    def setup(self):
        self.t_old = self.segs[0][1] - 1.6
        self.t_me = self.segs[1][0] if len(self.segs) > 1 else self.e - 1.5

    def frame(self, t):
        img = bg("zukunft")
        skyline(img)
        cars(img, t)
        machine(img, 300, 1020, 1.0, t)
        put(img, zp.roboter(int(t * 3) % 2), 1650, 900 + 20 * math.sin(t * 2), sc=0.9)
        put(img, tp.ich("stand", 0, "o", eyes="wide"), 660, 1040, sc=0.9)
        if t > self.t_old:
            x = lin(t, self.t_old, self.t_old + 1.6, 2150, 1260)
            put(img, zp.alt_ich(), x, 1040 - abs(math.sin(t * 6)) * 8 * (x > 1270), sc=0.95)
        return img

    def overlay(self, img, t):
        if t > self.t_me:
            otext(img, 760, 640, "?!", 130, (255, 214, 60), sc=max(0.01, back((t - self.t_me) / 0.3)))

    def cues(self, out):
        k = self.s + 0.3
        while k < self.e:
            n = int(0.8 * 44100)
            tt = np.arange(n) / 44100
            add(out, np.sin(2 * np.pi * (300 + 200 * tt) * tt) * np.sin(np.pi * tt / 0.8) * 0.3, k, 0.25)
            k += 1.7
        add(out, sine(1000, 0.1, 20), self.t_me, 0.2)


class AltIch(Tz):
    def setup(self):
        self.t_tip = (self.segs[1][0] + 1.2) if len(self.segs) > 1 else self.e - 1.5

    def frame(self, t):
        img = bg("zukunft")
        skyline(img)
        cars(img, t)
        talking = any(s <= t <= e for s, e in self.segs)
        put(img, tp.ich("stand", 0, "smile" if t < self.t_tip else "open", eyes="open" if t < self.t_tip else "happy"),
            600, 1080, sc=1.25)
        put(img, zp.alt_ich("open" if talking and int(t * 8) % 2 else "smile"), 1320, 1080, sc=1.25)
        return img

    def overlay(self, img, t):
        if t > self.t_tip:
            k = max(0.01, back((t - self.t_tip) / 0.4))
            otext(img, W / 2, 200, "AUFGABE 3 = 42", 140, (255, 214, 60), sc=k, rot=-3)

    def cues(self, out):
        for j, f in enumerate((523, 659, 784, 1047)):
            add(out, sine(f, 0.8, 4), self.t_tip + j * 0.08, 0.12)


# ================================================================ Schaum
def blase(r):
    r = max(6, int(r // 6 * 6))

    def fn(p):
        p.ell(4, 4, 2 * r + 4, 2 * r + 4, (250, 252, 255), 4, ol=(150, 170, 200))
        p.ell(r * 0.5, r * 0.45, r * 0.9, r * 0.8, (255, 255, 255), 0)
    return sprite(("blase", r), 2 * r + 8, 2 * r + 8, r + 4, r + 4, fn)


class Schaum(Tz):
    hard_in = True

    def frame(self, t):
        img = bg("garage")
        u = self.u(t)
        machine(img, 960, 1010, 1.3, t, glow=False, shake=10 * (1 - u * 0.5))
        put(img, tp.ich("stand", 0, "o", eyes="wide"), 1420, 1040, sc=0.95)
        rnd = random.Random(3)
        n = int(30 + 260 * u)
        for i in range(n):
            born = i / 290 * (self.e - self.s)
            age = (t - self.s) - born
            if age < 0:
                continue
            ang = rnd.uniform(0, 2 * math.pi)
            spd = rnd.uniform(120, 520)
            x = 960 + math.cos(ang) * spd * min(age, 2.5)
            y = 790 + math.sin(ang) * spd * 0.6 * min(age, 2.5) + age * 30
            r = min(90, 14 + age * rnd.uniform(14, 34))
            put(img, blase(r), x, min(y, H - r * 0.6))
        return img

    def overlay(self, img, t):
        otext(img, 960, 260, "BLUBB!", 150, (140, 200, 255), sc=max(0.01, back((t - self.s - 0.3) / 0.4)),
              rot=5 * math.sin(t * 8))

    def cues(self, out):
        n = int((self.e - self.s) * 44100)
        add(out, np.convolve(np.random.randn(n), np.ones(40) / 40, mode="same") * 3, self.s, 0.4)
        k = self.s
        while k < self.e:
            tt = np.arange(int(0.12 * 44100)) / 44100
            add(out, np.sin(2 * np.pi * (400 + 800 * tt / 0.12) * tt) * np.exp(-tt * 20), k, 0.12)
            k += random.uniform(0.05, 0.2)


# ================================================================ Mathetest
def klasse():
    def fn(p):
        p.rect(0, 0, W, 820, (240, 228, 200), 0)
        p.rect(0, 820, W, H, (184, 142, 100), 0)
        p.rect(460, 100, 1460, 520, (130, 96, 60), 8, r=10)
        p.rect(480, 120, 1440, 500, (44, 86, 64), 0)
        p.text(960, 200, "MATHETEST", 90, (236, 236, 226), stroke=0)
        for i, s in enumerate(("1)  17 x 23 = ?", "2)  √144 = ?", "3)  6 x 7 = ?", "4)  100 : 8 = ?")):
            p.text(700 + (i % 2) * 520, 320 + (i // 2) * 100, s, 44, (220, 230, 220), w="Bold", stroke=0)
        p.ell(1600, 120, 1720, 240, (250, 250, 250), 6)
        p.line([(1660, 180), (1660, 140)], (40, 44, 56), 6)
        p.line([(1660, 180), (1690, 190)], (40, 44, 56), 6)
        p.rect(1560, 300, 1860, 620, (200, 230, 250), 8, r=6)
        p.line([(1710, 300), (1710, 620)], (40, 44, 56), 6)
    return sprite(("bg_klasse",), W, H, 0, 0, fn)


class Test(Tz):
    def setup(self):
        self.t2 = self.segs[1][0] if len(self.segs) > 1 else self.e - 2.5

    def frame(self, t):
        img = klasse().img.copy()
        put(img, tp.person((120, 110, 160), (90, 90, 96)), 300, 860, sc=0.95)
        for x, (skin, hair, num) in ((420, ((180, 130, 95), (20, 15, 10), "7")), (1500, ((240, 200, 165), (60, 40, 25), "10"))):
            put(img, tp.kid(skin, hair, num), x, 1000, sc=0.9)
        put(img, tp.ich("clip", 0, "open" if t < self.t2 else "worried", eyes="happy" if t < self.t2 else "wide"),
            960, 1080, sc=1.0)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([700, 960, 1220, 1080], 12, fill=(176, 120, 70), outline=(34, 38, 56), width=6)
        if t < self.t2:
            put(img, bubble([("42!", (60, 170, 80))], 300, 200), 1090, 700,
                sc=max(0.01, back((t - self.s - 0.6) / 0.4)))
        else:
            k = back((t - self.t2) / 0.5)
            put(img, zp.testblatt(2), W / 2, 1400 - 870 * k, sc=1.25, rot=-4)
        return img

    def cues(self, out):
        k = self.s + 0.3
        while k < self.t2:
            add(out, nz(0.05, 50, 2), k, 0.1)
            k += 0.15
        add(out, sine(330, 0.5, 4), self.t2 + 0.6, 0.3)
        add(out, sine(262, 1.0, 2), self.t2 + 1.0, 0.3)


# ================================================================ Abspann
class Outro(Tz):
    def frame(self, t):
        img = tunnel(t * 0.5, (40, 30, 120), (90, 160, 230), (250, 210, 120))
        for i, (spr, sc) in enumerate(((zp.dino(int(t * 3) % 2), 0.55), (zp.ritter(), 0.75), (zp.roboter(int(t * 3) % 2), 0.9))):
            x = 420 + i * 540
            y = 980 + 20 * math.sin(t * 2 + i)
            d = ImageDraw.Draw(img)
            d.ellipse([x - 200, y - 330, x + 200, y + 40], fill=((250, 210, 150), (200, 220, 250), (180, 240, 220))[i],
                      outline=(34, 38, 56), width=8)
            put(img, spr, x, y, sc=sc, flip=(i == 0))
        return img

    def overlay(self, img, t):
        k = max(0.01, back((t - self.s) / 0.5))
        otext(img, W / 2, 160, "IN WELCHE ZEIT", 110, sc=k)
        otext(img, W / 2, 290, "WÜRDEST DU REISEN?", 120, (255, 214, 60), sc=k, rot=-2)
