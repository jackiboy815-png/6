#!/usr/bin/env python3
"""Szenen für "Die Arche", Teil 2: Welle, Surfen, Sonnenuntergang, Fernsehturm, Abspann."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import toon_animals as an
import toon_people as tp
import toon_props as pr
from px_audio import add, nz, sine, sqw
from toon_engine import OL, H, W, Tz, back, ease, lin, mix, otext, put, water
from toon_scenes import STORM, DAY, cal, clouds, sky

XS = np.arange(W, dtype=np.float32)


def ark_pt(x, y, sc, rot, lx, ly):
    """Punkt (lx, ly) im Arche-Sprite -> Bildschirm, passend zur Drehung von put()."""
    dx, dy = (lx - 390) * sc, (ly - 460) * sc
    a = math.radians(rot)
    return x + dx * math.cos(a) + dy * math.sin(a), y - dx * math.sin(a) + dy * math.cos(a)


def crew(img, x, y, sc, rot, t, who="party"):
    """Arche mit Giraffen im Dach und Leuten an Deck."""
    for lx in (350, 440):
        gx, gy = ark_pt(x, y, sc, rot, lx, 268)
        put(img, an.giraffe(0), gx, gy, sc=sc * 0.9, rot=rot)
    put(img, pr.arche(5), x, y, sc=sc, rot=rot)
    pos = [(140, 272, "ich"), (610, 272, "k1"), (730, 272, "k2")]
    for lx, ly, k in pos:
        px, py = ark_pt(x, y, sc, rot, lx, ly)
        f = int(t * 4) % 2
        if k == "ich":
            spr = tp.ich("scratch" if who == "scratch" else "cheer", f, "worried" if who == "scratch" else "open",
                         hat=True, eyes="wide" if who == "scratch" else "happy")
            put(img, spr, px, py, sc=sc * 0.8, rot=rot)
        else:
            skin, hair, num = (((180, 130, 95), (20, 15, 10), "7") if k == "k1" else ((240, 200, 165), (60, 40, 25), "10"))
            put(img, tp.kid(skin, hair, num, f, cheer=who != "scratch"), px, py, sc=sc * 0.8, rot=rot)


class Welle(Tz):
    def wl(self, t):
        return lin(t, self.s + 1.0, self.e - 0.3, 1120, 720)

    def frame(self, t):
        img = sky((36, 40, 60), (96, 100, 120))
        clouds(img, t, dark=True, speed=160)
        for i in range(12):
            put(img, pr.hochhaus(140, 260 + (i * 83) % 200, mix((120, 130, 150), (150, 120, 120), (i % 3) / 2), 0.1, i),
                i * 170 - 40, 880, sc=0.7)
        ImageDraw.Draw(img).rectangle([0, 870, W, H], fill=(92, 150, 80))
        u = ease(self.u(t) / 0.8)
        put(img, pr.welle(), 2500 - 1150 * u, 1260, sc=0.9 + 0.45 * u)
        wl = self.wl(t)
        ytop = wl + 14 * np.sin(XS / 90 + t * 4) + 10 * np.sin(XS / 37 - t * 6)
        if wl < 1100:
            img = water(img, ytop, (80, 156, 226), (20, 60, 140))
        ay = min(940.0, float(ytop[700]) + 30)
        rot = 6 * math.sin(t * 3) * (wl < 960)
        crew(img, 700, ay, 0.62, rot, t, "party" if wl < 960 else "scratch")
        return img

    def camera(self, t):
        return (1.0 + 0.05 * self.u(t), W / 2, H / 2, 14 * ease(self.u(t)))

    def overlay(self, img, t):
        cal(img, 0, t, self.s + 0.1, label="HEUTE!")

    def cues(self, out):
        n = int((self.e - self.s + 1.5) * 44100)
        x = np.convolve(np.random.randn(n), np.ones(60) / 60, mode="same")
        add(out, x * np.linspace(0.2, 1.0, n) * 6, self.s, 0.6)
        k = self.s + 0.3
        while k < self.e:
            add(out, sine(55, 0.5, 5), k, 0.9)
            k += 0.55


class Surfen(Tz):
    def frame(self, t):
        u = self.u(t)
        img = sky(mix((50, 56, 80), (110, 170, 230), u), mix((110, 116, 134), (200, 225, 245), u))
        clouds(img, t, dark=u < 0.5, speed=260)
        for i in range(12):
            x = (i * 230 - (t - self.s) * 520) % 2760 - 300
            put(img, pr.hochhaus(160, 340 + (i * 97) % 260, mix((150, 170, 200), (220, 180, 160), (i % 3) / 2), 0.2, i),
                x, 960, sc=0.9)
        ytop = 760 + 40 * np.sin(XS / 160 - t * 5) + 16 * np.sin(XS / 53 + t * 7)
        img = water(img, ytop, (70, 150, 220), (16, 56, 130), foam_w=14)
        put(img, pr.welle(), 1640, 1380, sc=1.15, rot=4)
        x, y = 820 + 40 * math.sin(t * 1.3), 700 + 26 * math.sin(t * 2.6)
        rot = 12 + 4 * math.sin(t * 2)
        crew(img, x, y, 0.72, rot, t)
        d = ImageDraw.Draw(img)
        rnd = random.Random(int(t * 15))
        for _ in range(26):
            px, py = x + 260 + rnd.uniform(-60, 220), y - 40 + rnd.uniform(-160, 120)
            r = rnd.uniform(5, 16)
            d.ellipse([px - r, py - r, px + r, py + r], fill=(245, 250, 255), outline=OL, width=3)
        return img

    def camera(self, t):
        return (1.0, W / 2, H / 2, 6)

    def overlay(self, img, t):
        k = back((t - self.s - 0.2) / 0.4)
        otext(img, W / 2, 180, "WOOOOOO!", 150, (255, 214, 60), sc=max(0.01, k), rot=4 * math.sin(t * 6))

    def cues(self, out):
        n = int((self.e - self.s) * 44100)
        x = np.convolve(np.random.randn(n), np.ones(20) / 20, mode="same")
        mod = 0.6 + 0.4 * np.sin(2 * np.pi * 3 * np.arange(n) / 44100)
        add(out, x * mod * 4, self.s, 0.35)


class Ende(Tz):
    def frame(self, t):
        img = sky((76, 52, 124), (252, 156, 96))
        put(img, pr.regenbogen(), 980, 760, sc=1.05, alpha=0.55)
        d = ImageDraw.Draw(img)
        d.ellipse([1180, 560, 1500, 880], fill=(255, 170, 70))
        for i in range(3):
            put(img, pr.moewe(), (300 + i * 260 + (t - self.s) * 70) % 2100 - 100, 200 + i * 60 + 10 * math.sin(t * 2 + i))
        ytop = 740 + 6 * np.sin(XS / 70 + t * 2) + 4 * np.sin(XS / 31 - t * 3)
        img = water(img, ytop, (90, 110, 170), (30, 40, 90), foam=(255, 220, 180), foam_w=6)
        d = ImageDraw.Draw(img)
        for k in range(6):
            y = 780 + k * 46
            d.line([(1200 + k * 10, y), (1480 - k * 10, y)], fill=(255, 190, 110), width=6)
        crew(img, 720, 770 + 10 * math.sin(t * 1.6), 0.8, 2 * math.sin(t * 1.2), t)
        for j in range(2):
            ph = ((t - self.s) / 2.4 + j * 0.5) % 1
            if ph < 0.6:
                k = ph / 0.6
                put(img, an.delfin(), 1250 + 360 * k + j * 140, 760 - 220 * math.sin(math.pi * k), sc=0.9,
                    rot=40 - 80 * k)
        return img

    def cues(self, out):
        for j in range(8):
            add(out, sine(1800 + 300 * (j % 3), 0.15, 18), self.s + 0.4 + j * 0.9, 0.06)
        for j in range(4):
            add(out, nz(0.4, 8, 20), self.s + 0.8 + j * 1.2, 0.2)


class Turm(Tz):
    def setup(self):
        self.t_q = self.segs[1][0] if len(self.segs) > 1 else self.e - 2

    def frame(self, t):
        img = sky(*DAY)
        put(img, pr.sonne(), 1700, 150, rot=t * 10)
        clouds(img, t)
        for i in range(14):
            put(img, pr.hochhaus(150, 240 + (i * 71) % 220, mix((150, 170, 200), (220, 180, 160), (i % 3) / 2), 0.0, i),
                i * 150 - 30, 1090, sc=0.8)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 1040, W, H], fill=(110, 116, 126))
        for x in range(60, W, 300):
            d.ellipse([x, 1050, x + 160, 1072], fill=(140, 180, 220))
        put(img, pr.turm(), 960, 1180)
        rot = 5 * math.sin((t - self.s) * 1.5)
        crew(img, 960, 506, 0.42, rot, t, "scratch")
        for i in range(3):
            bx = (500 + i * 200 + (t - self.s) * 90) % 2100 - 100
            put(img, pr.moewe(), bx, 260 + 30 * i, sc=0.8)
        return img

    def camera(self, t):
        k = ease((t - self.s - 0.3) / max(0.5, (self.t_q - self.s) - 0.4))
        return (2.6 - 1.6 * k, 960, 420 + 120 * k, 0)

    def overlay(self, img, t):
        if t > self.t_q:
            k = back((t - self.t_q) / 0.4)
            otext(img, 1210, 300, "?", 180, (255, 255, 255), sc=max(0.01, k), rot=10 * math.sin(t * 3))

    def cues(self, out):
        tt = np.arange(int(0.5 * 44100)) / 44100
        add(out, np.sin(2 * np.pi * (500 - 300 * tt) * tt) * np.exp(-tt * 4), self.t_q + 0.1, 0.4)


class Outro(Tz):
    def frame(self, t):
        img = sky((110, 190, 250), (230, 244, 255))
        d = ImageDraw.Draw(img)
        rnd = random.Random(3)
        for i in range(90):
            x = rnd.uniform(0, W)
            y = (rnd.uniform(-H, H) + (t - self.s) * rnd.uniform(160, 320)) % (H + 60) - 30
            c = rnd.choice(((240, 80, 80), (250, 200, 50), (80, 160, 240), (90, 200, 110), (200, 110, 220)))
            a = (t * 3 + i) % 6.28
            d.polygon([(x + 12 * math.cos(a), y + 6 * math.sin(a)), (x - 12 * math.cos(a), y - 6 * math.sin(a)),
                       (x - 10 * math.cos(a) + 5, y - 6 * math.sin(a) + 8)], fill=c)
        put(img, pr.kuehlschrank(), 420, 880, rot=6 * math.sin(t * 2))
        put(img, an.katze(int(t * 4) % 2), 1500, 860, sc=1.4)
        put(img, tp.ich("cheer", int(t * 4) % 2, "open", hat=True, eyes="happy"), 960, 900, sc=0.9)
        return img

    def overlay(self, img, t):
        k = back((t - self.s) / 0.5)
        otext(img, W / 2, 190, "WAS HÄTTEST DU", 110, sc=max(0.01, k))
        otext(img, W / 2, 320, "MITGENOMMEN?", 130, (255, 214, 60), sc=max(0.01, k), rot=-2)
