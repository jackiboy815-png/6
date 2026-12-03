#!/usr/bin/env python3
"""Szenen für "100 Tage auf einer einsamen Insel", Teil 2 (Tag 77 bis Ende)."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import toon_animals as an
import toon_insel_props as ip
import toon_people as tp
import toon_props as pr
from px_audio import add, nz, sine
from toon_engine import H, OL, W, Tz, back, ease, lin, mix, otext, put
from toon_insel_scenes import DAY, IX, WY, counter, island, sea
from toon_scenes import clouds, sky

HX, HY = IX - 600, WY + 60     # Kopf der Schildkröte (Endposition)
LIFT = -140


def turtle(img, t, lift=LIFT, hy=HY, eyes="open", mouth="smile", paddle=1.0, dx=0):
    """Kopf + Flosse (vor sea() zeichnen), danach die Insel auf dem Panzer."""
    put(img, ip.flipper(), IX - 420 + dx, WY + 20 + lift * 0.2, rot=18 * math.sin(t * 2.4) * paddle)
    put(img, ip.flipper(), IX + 380 + dx, WY + 30 + lift * 0.2, rot=180 - 18 * math.sin(t * 2.4 + 1) * paddle)
    put(img, ip.kopf(eyes, mouth), HX + dx, hy + 6 * math.sin(t * 2), sc=0.95)
    island(img, t, IX + dx, lift=lift)


# ================================================================ Tag 77: Sturm
class Tag77(Tz):
    def setup(self):
        self.t_brumm = self.s + (self.e - self.s) * 0.55

    def flash(self, t):
        return (t * 2.3) % 1 < 0.08 and int(t * 2.3) % 3 == 0

    def frame(self, t):
        img = sky((40, 44, 64), (90, 96, 116))
        clouds(img, t, dark=True, speed=220)
        sh = 6 * math.sin(t * 50) if t > self.t_brumm else 0
        island(img, t, sway=12, shake=sh)
        img = sea(img, t, amp=36, top=(50, 90, 140), bottom=(15, 30, 70), foam=(220, 230, 240))
        put(img, tp.ich("stand", 0, "o", eyes="wide"), IX + 60 + sh, WY - 30, sc=0.75)
        put(img, ip.krabbe(0, sad=True), IX - 60 + sh, WY - 22, sc=0.6)
        d = ImageDraw.Draw(img)
        rnd = random.Random(int(t * 30))
        for _ in range(170):
            x, y = rnd.randrange(W + 200) - 100, rnd.randrange(H)
            d.line([(x, y), (x - 18, y + 40)], fill=(200, 210, 230), width=3)
        if self.flash(t):
            bx = 300 + (int(t * 2.3) * 523) % 1300
            d.line([(bx, 0), (bx + 40, 140), (bx - 20, 200), (bx + 30, 360)], fill=(255, 240, 120), width=14)
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 110)))
        return img

    def camera(self, t):
        return (1.0, W / 2, H / 2, 9 if t > self.t_brumm else 2)

    def overlay(self, img, t):
        counter(img, 77, t, self.s + 0.1)
        if t > self.t_brumm:
            k = max(0.01, back((t - self.t_brumm) / 0.4))
            otext(img, W / 2 + 200, 300, "BRRRMMMM…", 110, (255, 214, 60), sc=k, rot=4 * math.sin(t * 12))

    def cues(self, out):
        n = int((self.e - self.s) * 44100)
        add(out, np.convolve(np.random.randn(n), np.ones(8) / 8, mode="same") * 0.6, self.s, 0.3)
        k = self.s
        while k < self.e:
            if self.flash(k):
                add(out, nz(1.4, 2.5, 40) * 4, k, 0.7)
                k += 0.5
            k += 0.02
        tt = np.arange(int((self.e - self.t_brumm) * 44100)) / 44100
        add(out, np.sin(2 * np.pi * 38 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * tt)), self.t_brumm, 0.9)


# ================================================================ Tag 99: Flaschenpost
class Tag99(Tz):
    def setup(self):
        self.t_throw = self.s + (self.e - self.s) * 0.35
        self.t_land = self.t_throw + 0.8

    def frame(self, t):
        img = sky((96, 70, 140), (252, 170, 110))
        ImageDraw.Draw(img).ellipse([1360, 520, 1620, 780], fill=(255, 176, 80))
        island(img, t)
        img = sea(img, t, top=(90, 110, 170), bottom=(30, 40, 90), foam=(255, 220, 180))
        throwing = self.t_throw - 0.2 < t < self.t_throw + 0.5
        put(img, tp.ich("point" if throwing else "stand", 0, "worried"), IX + 200, WY - 30, sc=0.75)
        if self.t_throw <= t < self.t_land:
            k = (t - self.t_throw) / 0.8
            bx, by = IX + 300 + 360 * k, WY - 160 - 220 * math.sin(math.pi * k) + 160 * k
            put(img, ip.flasche(), bx, by, rot=-360 * k)
        elif t >= self.t_land:
            bx = IX + 660 + (t - self.t_land) * 70
            put(img, ip.flasche(), bx, WY - 4 + 6 * math.sin(t * 2), rot=10 * math.sin(t * 1.5))
        return img

    def overlay(self, img, t):
        counter(img, 99, t, self.s + 0.1)

    def cues(self, out):
        tt = np.arange(int(0.4 * 44100)) / 44100
        add(out, np.random.randn(len(tt)) * np.sin(np.pi * tt / 0.4) * 0.5, self.t_throw, 0.5)
        add(out, nz(0.4, 9, 6), self.t_land, 0.6)


# ================================================================ Tag 100: Die Insel lebt
class Tag100(Tz):
    def setup(self):
        g = [s for s, e in self.segs] + [self.e] * 3
        self.t_rise = self.s + 0.6
        self.t_open = self.segs[0][1] - 0.3 if self.segs else self.s + 2
        self.t_talk = self.segs[1] if len(self.segs) > 1 else (self.e, self.e)
        self.t_happy = g[2]

    def frame(self, t):
        img = sky(*DAY)
        put(img, pr.sonne(), 1650, 160, rot=t * 10)
        clouds(img, t)
        k = ease((t - self.t_rise) / 2.6)
        lift = LIFT * k
        hy = WY + 420 - (WY + 420 - HY) * ease((t - self.t_rise - 0.4) / 2.0)
        talking = self.t_talk[0] < t < self.t_talk[1]
        turtle(img, t, lift=lift, hy=hy, eyes="open" if t > self.t_open else "closed",
               mouth="open" if talking and int(t * 8) % 2 else "smile", paddle=k)
        if t < self.t_rise + 2.0:
            d = ImageDraw.Draw(img)
            rnd = random.Random(int(t * 8))
            for _ in range(14):
                bx, by, r = HX + rnd.uniform(-160, 160), WY - rnd.uniform(0, 40), rnd.uniform(6, 16)
                d.ellipse([bx - r, by - r, bx + r, by + r], outline=(240, 250, 255), width=4)
        img = sea(img, t)
        happy = t > self.t_happy
        put(img, tp.ich("cheer" if happy else "stand", int(t * 4) % 2, "open" if happy else "o",
                        eyes="happy" if happy else "wide"), IX + 120, WY - 30 + lift, sc=0.75)
        put(img, ip.krabbe(int(t * 3) % 2 if happy else 0), IX + 280, WY - 22 + lift, sc=0.6)
        return img

    def camera(self, t):
        sh = 7 if self.t_rise < t < self.t_rise + 2.4 else 0
        return (1.06 - 0.06 * ease(self.u(t)), W / 2, H / 2 + 20, sh)

    def overlay(self, img, t):
        counter(img, 100, t, self.s + 0.1)
        if self.t_open < t < self.t_open + 2.2:
            k = max(0.01, back((t - self.t_open) / 0.4))
            otext(img, W / 2 + 160, 250, "DIE INSEL LEBT!", 120, (255, 214, 60), sc=k, rot=-3)

    def cues(self, out):
        tt = np.arange(int(2.8 * 44100)) / 44100
        add(out, np.sin(2 * np.pi * (34 + 10 * tt) * tt) * np.clip(tt, 0, 1), self.t_rise, 0.9)
        add(out, nz(2.6, 1.5, 40) * 2, self.t_rise, 0.5)
        for j, f in enumerate((523, 659, 784, 1047, 1319)):
            add(out, sine(f, 1.4, 2), self.t_open + j * 0.09, 0.08)


# ================================================================ Heimfahrt
class Heim(Tz):
    def frame(self, t):
        u = self.u(t)
        img = sky(*DAY)
        put(img, pr.sonne(), 1650, 160, rot=t * 10)
        clouds(img, t, speed=160)
        cx = lin(u, 0.4, 1.0, -900, 80)
        for i in range(9):
            put(img, pr.hochhaus(150, 240 + (i * 71) % 200, mix((150, 170, 200), (220, 180, 160), (i % 3) / 2), 0.0, i),
                cx + i * 120, WY + 4, sc=0.6)
        turtle(img, t, lift=LIFT + 8 * math.sin(t * 2))
        img = sea(img, t * 2.2)
        d = ImageDraw.Draw(img)
        for k in range(5):
            x = 1500 + k * 90 + ((t * 300) % 90)
            d.line([(x, WY + 10 + k * 14), (x + 60, WY + 10 + k * 14)], fill=(240, 250, 255), width=6)
        put(img, tp.ich("cheer", int(t * 4) % 2, "open", eyes="happy"), IX - 120, WY - 30 + LIFT, sc=0.75)
        put(img, ip.krabbe(int(t * 3) % 2), HX + 10, HY - 330, sc=0.55)
        for j in range(2):
            ph = ((t - self.s) / 2.2 + j * 0.5) % 1
            if ph < 0.6:
                k = ph / 0.6
                put(img, an.delfin(), 1300 - 420 * k + j * 160, WY + 20 - 200 * math.sin(math.pi * k), sc=0.9,
                    rot=-40 + 80 * k, flip=True)
        return img

    def overlay(self, img, t):
        k = max(0.01, back((t - self.s - 0.2) / 0.4))
        otext(img, W / 2, 170, "AB NACH HAUSE!", 120, (255, 214, 60), sc=k, rot=2 * math.sin(t * 3))

    def cues(self, out):
        n = int((self.e - self.s) * 44100)
        add(out, np.convolve(np.random.randn(n), np.ones(30) / 30, mode="same") * 2.5, self.s, 0.25)


# ================================================================ Zuhause
class Zuhause(Tz):
    def setup(self):
        self.t_mama = self.segs[1] if len(self.segs) > 1 else (self.e - 2, self.e)

    def frame(self, t):
        img = sky((120, 90, 150), (252, 180, 120))
        for i in range(10):
            put(img, pr.hochhaus(150, 300 + (i * 83) % 220, mix((150, 140, 180), (220, 170, 150), (i % 3) / 2), 0.5, i),
                i * 140 - 60, 700, sc=0.9)
        turtle(img, t, lift=LIFT + 6 * math.sin(t * 2), hy=HY, dx=330)
        img = sea(img, t, top=(90, 120, 180), bottom=(30, 50, 110), foam=(255, 230, 200))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 690, 520, 730], fill=(170, 116, 66), outline=OL, width=5)
        for x in range(30, 520, 90):
            d.rectangle([x, 730, x + 22, 860], fill=(140, 88, 46), outline=OL, width=4)
        for i, (shirt, hair) in enumerate((((90, 140, 200), (50, 35, 25)), ((230, 180, 60), (200, 160, 90)),
                                           ((120, 180, 110), (90, 60, 30)))):
            put(img, tp.person(shirt, hair, panic=True, frame=int(t * 4 + i) % 2), 60 + i * 110, 700, sc=0.7)
        put(img, tp.person((236, 110, 150), (60, 30, 20)), 400, 700, sc=0.85)
        mama_done = t > self.t_mama[1]
        put(img, tp.ich("scratch" if mama_done else "stand", 0, "worried" if mama_done else "smile",
                        eyes="wide" if mama_done else "open"), 500, 700, sc=0.75)
        return img

    def overlay(self, img, t):
        if self.t_mama[0] < t:
            k = max(0.01, back((t - self.t_mama[0]) / 0.3))
            otext(img, 400, 380, "!!", 110, (255, 80, 70), sc=k, rot=-8)

    def cues(self, out):
        n = int(2.5 * 44100)
        add(out, np.convolve(np.random.randn(n), np.ones(20) / 20, mode="same") * 3 * np.exp(-np.arange(n) / 44100),
            self.s + 0.2, 0.4)
        add(out, sine(392, 0.4, 3), self.t_mama[1] + 0.1, 0.25)
        add(out, sine(330, 0.9, 2), self.t_mama[1] + 0.5, 0.25)


# ================================================================ Abspann
class Outro(Tz):
    def frame(self, t):
        img = sky(*DAY)
        clouds(img, t)
        put(img, ip.flipper(), IX - 420 * 0.7, WY + 10, sc=0.7, rot=14 * math.sin(t * 2))
        put(img, ip.kopf("open", "smile"), IX - 420, WY + 50, sc=0.67)
        island(img, t, lift=-100, sc=0.7)
        img = sea(img, t)
        put(img, ip.krabbe(int(t * 3) % 2), IX - 410, WY - 210, sc=0.45)
        put(img, tp.ich("cheer", int(t * 4) % 2, "open", eyes="happy"), IX + 60, WY - 130, sc=0.55)
        return img

    def overlay(self, img, t):
        k = max(0.01, back((t - self.s) / 0.5))
        otext(img, W / 2, 170, "WAS WÜRDEST DU", 110, sc=k)
        otext(img, W / 2, 300, "MITNEHMEN?", 140, (255, 214, 60), sc=k, rot=-2)
        otext(img, W / 2, 462, "Nur EINE Sache!", 70, (255, 255, 255), stroke=8, sc=k)
