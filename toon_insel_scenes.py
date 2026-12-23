#!/usr/bin/env python3
"""Szenen für "100 Tage auf einer einsamen Insel", Teil 1 (Hook bis Tag 50)."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import toon_insel_props as ip
import toon_people as tp
import toon_props as pr
from px_audio import add, nz, sine
from toon_engine import H, W, Tz, back, ease, lin, mix, otext, put, sprite, water
from toon_scenes import clouds, sky

IX, WY = 960, 760
XS = np.arange(W, dtype=np.float32)
DAY = ((110, 190, 250), (220, 240, 255))
NIGHT = ((10, 14, 40), (40, 50, 90))
DAWN = ((250, 170, 130), (255, 222, 170))


def surf(x, ix=IX, wy=WY, lift=0.0, sc=1.0):
    """Höhe der Sandoberfläche (hinterer Rand) über der Insel."""
    k = (x - ix) / (430 * sc)
    return wy + lift - (110 + 150 * math.sqrt(max(0.0, 1 - k * k))) * sc


def sea(img, t, wy=WY, amp=10.0, top=(70, 160, 225), bottom=(20, 70, 150), foam=(240, 250, 255)):
    ytop = wy + amp * np.sin(XS / 80 + t * 2.2) + amp * 0.6 * np.sin(XS / 33 - t * 3.1)
    return water(img, ytop, top, bottom, foam, 8)


def island(img, t, ix=IX, wy=WY, lift=0.0, sc=1.0, hut=True, palm=True, sway=2.0, shake=0.0):
    put(img, ip.insel(), ix + shake, wy + lift, sc=sc)
    if hut:
        put(img, ip.huette(), ix - 230 * sc + shake, wy + lift - 150 * sc, sc=sc * 0.9)
    if palm:
        put(img, ip.palme(), ix + 110 * sc + shake, wy + lift - 140 * sc, sc=sc, rot=sway * math.sin(t * 1.3))


def counter(img, n, t, t0):
    put(img, ip.tageszaehler(n), 170, 210, sc=0.9 * max(0.01, back((t - t0) / 0.45)), rot=-3)


def herz():
    def fn(p):
        p.ell(6, 6, 56, 56, (236, 60, 80), 5)
        p.ell(44, 6, 94, 56, (236, 60, 80), 5)
        p.poly([(10, 42), (50, 92), (90, 42)], (236, 60, 80), 5)
        p.ell(12, 12, 52, 50, (236, 60, 80), 0)
        p.ell(48, 12, 88, 50, (236, 60, 80), 0)
    return sprite(("herz",), 100, 100, 50, 50, fn)


def swimmer(img, x, t):
    """Kopf schaut aus dem Wasser (vor sea() zeichnen)."""
    put(img, tp.ich("stand", 0, "o", eyes="wide"), x, WY + 150 + 6 * math.sin(t * 6), sc=0.75)


# ================================================================ Hook
class Hook(Tz):
    def setup(self):
        self.t1 = self.segs[1][0] if len(self.segs) > 1 else self.e - 2
        self.t_eyes = self.e - 1.6

    def frame(self, t):
        img = sky(*DAY)
        put(img, pr.sonne(), 1650, 160, rot=t * 10)
        clouds(img, t)
        island(img, t, IX, WY, sc=0.6)
        if t > self.t_eyes:
            k = math.sin(min(1.0, (t - self.t_eyes) / 1.2) * math.pi)
            put(img, ip.kopf("open"), IX - 420, WY + 230 - 150 * k, sc=0.6)
        img = sea(img, t)
        for i in range(3):
            put(img, pr.moewe(), (400 + i * 300 + (t - self.s) * 60) % 2100 - 100, 220 + 40 * i)
        return img

    def camera(self, t):
        return (1.0 + 0.08 * ease(self.u(t)), W / 2, H / 2 + 60 * ease(self.u(t)), 0)

    def overlay(self, img, t):
        if t < self.t1:
            k = max(0.01, back((t - self.s) / 0.45))
            otext(img, W / 2, 230, "100 TAGE", 150, (255, 214, 60), sc=k, rot=-2)
            otext(img, W / 2, 370, "AUF EINER EINSAMEN INSEL", 96, sc=k)
        else:
            k = max(0.01, back((t - self.t1) / 0.4))
            otext(img, W / 2, 230, "ABER MIT DER INSEL", 100, sc=k)
            otext(img, W / 2, 360, "STIMMTE WAS NICHT…", 120, (255, 110, 90), sc=k, rot=2)

    def cues(self, out):
        add(out, sine(45, 1.6, 2), self.t_eyes + 0.3, 0.8)
        add(out, sine(90, 1.0, 3), self.t_eyes + 0.3, 0.3)


# ================================================================ Tag 1
class Tag1(Tz):
    def frame(self, t):
        u = self.u(t)
        img = sky(*DAY)
        put(img, pr.sonne(), 1650, 160, rot=t * 10)
        clouds(img, t)
        island(img, t, hut=False)
        if u < 0.5:
            k = u / 0.5
            put(img, ip.boot(), 1640, WY + 10 + 190 * k, rot=-28 * k)
            swimmer(img, lin(u, 0, 0.5, 1560, 1320), t)
        img = sea(img, t)
        if u < 0.5:
            otext(img, 1660, WY - 120 - 60 * ((t * 1.5) % 1), "BLUB", 50, (220, 240, 255), stroke=6)
        else:
            x, y = IX + 230, WY - 30
            put(img, tp.ich("stand", 0, "worried"), x, y, sc=0.75)
            put(img, ip.banane(), x + 64 * 0.75 + 6, y - 64 * 0.75 - 6, rot=20)
        return img

    def overlay(self, img, t):
        counter(img, 1, t, self.s + 0.1)

    def cues(self, out):
        for k in range(5):
            tt = np.arange(int(0.25 * 44100)) / 44100
            add(out, np.sin(2 * np.pi * (500 - 1200 * tt) * tt) * np.exp(-tt * 10), self.s + 0.3 + k * 0.45, 0.25)


# ================================================================ Tag 7
class Tag7(Tz):
    def setup(self):
        self.t_puff = self.segs[0][1] - 0.9

    def frame(self, t):
        img = sky(*DAY)
        put(img, pr.sonne(), 1650, 160, rot=t * 10)
        clouds(img, t)
        island(img, t)
        img = sea(img, t)
        fx, fy = IX + 300, WY - 40
        x, y, sc = IX + 150, WY - 30, 0.75
        if t < self.t_puff:
            if t > self.s + 1.2:
                put(img, ip.feuer(int(t * 8) % 3), fx, fy, sc=0.6 + 0.3 * min(1, (t - self.s - 1.2)))
            put(img, tp.ich("hammer", int(t * 8) % 2, "smile"), x, y, sc=sc)
        else:
            k = min(1.0, (t - self.t_puff) / 0.8)
            put(img, tp.ich("stand", 0, "o", eyes="wide"), x, y, sc=sc)
            for (dx, dy, r) in ((-30, -150, 14), (20, -140, 10), (0, -120, 12)):
                put(img, ip.rauch(), x + dx, y + dy, sc=r / 100)
            put(img, ip.rauch(), fx, fy - 60 - 60 * k, sc=0.5 + 1.3 * k, alpha=1 - 0.5 * k)
        return img

    def overlay(self, img, t):
        counter(img, 7, t, self.s + 0.1)
        if t > self.t_puff:
            otext(img, IX + 300, WY - 330, "PUFF!", 90, (255, 255, 255), sc=max(0.01, back((t - self.t_puff) / 0.3)))

    def cues(self, out):
        k = self.s + 0.3
        while k < self.t_puff:
            add(out, nz(0.06, 40, 4), k, 0.25)
            k += 0.125
        add(out, nz(0.8, 6, 30), self.t_puff, 0.9)
        add(out, sine(60, 0.5, 6), self.t_puff, 0.6)


# ================================================================ Tag 20
class Tag20(Tz):
    def setup(self):
        self.t_arr = self.s + (self.e - self.s) * 0.55

    def frame(self, t):
        img = sky(*DAY)
        put(img, pr.sonne(), 1650, 160, rot=t * 10)
        clouds(img, t)
        island(img, t)
        img = sea(img, t)
        cx = lin(t, self.s + 0.3, self.t_arr, IX + 420, IX + 160)
        walking = t < self.t_arr
        put(img, ip.krabbe(int(t * 3) % 2 if not walking else 0), cx, WY - 20 - (abs(math.sin(t * 10)) * 6 if walking else 0),
            sc=0.75)
        put(img, tp.ich("point" if not walking else "stand", 0, "smile", eyes="happy" if not walking else "open"),
            IX - 60, WY - 30, sc=0.75)
        if not walking:
            k = back((t - self.t_arr) / 0.4)
            put(img, herz(), IX + 70, WY - 300 - 20 * math.sin(t * 3), sc=max(0.01, k))
        return img

    def overlay(self, img, t):
        counter(img, 20, t, self.s + 0.1)
        if t > self.t_arr:
            otext(img, IX + 160, WY - 170, "KLAUS", 52, (255, 255, 255), stroke=7)

    def cues(self, out):
        k = self.s + 0.3
        while k < self.t_arr:
            add(out, sine(3200, 0.03, 80), k, 0.15)
            k += 0.12
        for j, f in enumerate((784, 988, 1175)):
            add(out, sine(f, 0.5, 5), self.t_arr + j * 0.1, 0.12)


# ================================================================ Tag 35
class Tag35(Tz):
    def frame(self, t):
        u = self.u(t)
        k = ease((u - 0.55) / 0.3)
        img = sky(mix(NIGHT[0], DAWN[0], k), mix(NIGHT[1], DAWN[1], k))
        if k < 0.8:
            rnd = random.Random(1)
            d = ImageDraw.Draw(img)
            for _ in range(80):
                x, y = rnd.randrange(W), rnd.randrange(600)
                d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 230))
            put(img, pr.mond(), 1500, 160, alpha=1 - k)
        else:
            put(img, pr.sonne(), 300, 300 - 100 * (k - 0.8) * 5, sc=0.9)
        put(img, ip.leuchtturm(), lin(u, 0.05, 0.6, 1760, 200), WY + 6, sc=0.55)
        island(img, t)
        img = sea(img, t, top=mix((30, 50, 100), (70, 160, 225), k), bottom=mix((10, 20, 50), (20, 70, 150), k))
        if u > 0.7:
            put(img, tp.ich("scratch", 0, "worried", eyes="wide"), IX + 40, WY - 30, sc=0.75)
        if k < 1:
            img.alpha_composite(Image.new("RGBA", (W, H), (10, 14, 40, int(110 * (1 - k)))))
        return img

    def overlay(self, img, t):
        counter(img, 35, t, self.s + 0.1)
        u = self.u(t)
        if u < 0.65:
            for i in range(3):
                ph = (t * 0.7 + i / 3) % 1
                otext(img, IX - 170 + 40 * i + 30 * ph, WY - 260 - 120 * ph, "Z", 40 + 14 * i, (230, 230, 255), stroke=5)
        if u > 0.75:
            otext(img, IX + 160, WY - 330, "?", 140, (255, 255, 255), sc=max(0.01, back((u - 0.75) * 8)))

    def cues(self, out):
        k = self.s + 0.3
        while k < self.s + (self.e - self.s) * 0.62:
            add(out, nz(0.9, 4, 60), k, 0.12)
            k += 1.6
        n = int((self.e - self.s) * 0.55 * 44100)
        tt = np.arange(n) / 44100
        add(out, np.sin(2 * np.pi * (110 + 40 * tt / tt[-1]) * tt) * 0.5 * np.sin(np.pi * tt / tt[-1]), self.s + 0.2, 0.3)


# ================================================================ Tag 50
class Tag50(Tz):
    def setup(self):
        self.t_fin = self.s + (self.e - self.s) * 0.25
        self.t_break = self.s + (self.e - self.s) * 0.55

    def frame(self, t):
        img = sky(*DAY)
        put(img, pr.sonne(), 1650, 160, rot=t * 10)
        clouds(img, t)
        island(img, t, IX - 560, WY, sc=0.8)
        if t >= self.t_break:
            sx = lin(t, self.t_break, self.e - 0.2, 1340, 640)
            swimmer(img, sx, t * 2)
        img = sea(img, t)
        bob = 8 * math.sin(t * 3)
        if t < self.t_break:
            rx = lin(t, self.s, self.t_break, 760, 1340)
            put(img, ip.floss(), rx, WY - 4 + bob, rot=3 * math.sin(t * 2))
            put(img, tp.ich("point", 0, "smile" if t < self.t_fin else "o", eyes="open" if t < self.t_fin else "wide"),
                rx - 40, WY - 24 + bob, sc=0.6)
            if t > self.t_fin:
                a = (t - self.t_fin) * 2.4
                put(img, ip.flosse(), rx + 240 * math.cos(a), WY + 12 + 30 * math.sin(a), flip=math.sin(a) > 0)
        else:
            rnd = random.Random(2)
            d = ImageDraw.Draw(img)
            for i in range(5):
                lx = 1340 + rnd.uniform(-160, 160) + (t - self.t_break) * rnd.uniform(-20, 20)
                y = WY + 2 + 6 * math.sin(t * 2 + i)
                d.rounded_rectangle([lx - 40, y - 10, lx + 40, y + 10], 10, fill=(196, 140, 84), outline=(34, 38, 56),
                                    width=4)
            sx = lin(t, self.t_break, self.e - 0.2, 1340, 640)
            put(img, ip.flosse(), sx + 260 - 60 * math.sin(t * 2), WY + 12)
        return img

    def overlay(self, img, t):
        counter(img, 50, t, self.s + 0.1)
        if t > self.t_break:
            sx = lin(t, self.t_break, self.e - 0.2, 1340, 640)
            otext(img, sx, WY - 200, "!!!", 90, (255, 90, 80), stroke=8, rot=8 * math.sin(t * 9))

    def cues(self, out):
        k, gap = self.t_fin, 0.7
        while k < self.e:
            add(out, sine(70, 0.35, 6), k, 0.6)
            add(out, sine(74, 0.35, 6), k + gap / 2, 0.5)
            k += gap
            gap = max(0.28, gap * 0.92)
        add(out, nz(0.5, 8, 2), self.t_break, 0.7)
