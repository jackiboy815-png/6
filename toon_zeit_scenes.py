#!/usr/bin/env python3
"""Szenen für "Die Zeit-Waschmaschine", Teil 1: Hintergründe, Hook, Garage, Zeitreise, Dino, Ritter."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import toon_insel_props as ip
import toon_people as tp
import toon_props as pr
import toon_zeit_props as zp
from px_audio import add, nz, sine
from toon_engine import H, OL, W, Tz, back, ease, lin, otext, put, sprite
from toon_scenes import clouds, sky


# ---------------------------------------------------------------- Hintergründe (einmal gezeichnet)
def garage():
    def fn(p):
        p.rect(0, 0, W, 820, (150, 162, 184), 0)
        for y in range(40, 800, 60):
            off = 0 if (y // 60) % 2 else 60
            for x in range(-60 + off, W, 120):
                p.rect(x, y, x + 116, y + 56, (142, 154, 176), 0, r=4)
        p.rect(0, 820, W, H, (128, 130, 138), 0)
        p.ell(300, 900, 520, 950, (110, 112, 120), 0)
        p.rect(1380, 120, 1640, 330, (250, 190, 120), 8, r=6)
        p.line([(1510, 120), (1510, 330)], OL, 8)
        p.rect(60, 160, 520, 430, (200, 170, 120), 6, r=6)
        for (x, y) in ((110, 220), (190, 260), (270, 230), (360, 280), (440, 220)):
            p.ell(x - 10, y - 10, x + 10, y + 10, (60, 64, 80), 0)
        p.line([(110, 230), (130, 330)], OL, 10)
        p.poly([(100, 330), (160, 320), (160, 350), (100, 360)], (150, 156, 168), 4)
        p.line([(270, 240), (270, 380)], (150, 156, 168), 12)
        p.ell(250, 370, 290, 400, None, 6)
        p.rect(340, 290, 400, 390, (200, 60, 60), 5, r=6)
        for (x, y, w, h, c) in ((620, 380, 170, 100, (176, 116, 64)), (640, 300, 130, 80, (196, 140, 84)),
                                (1700, 640, 160, 180, (60, 120, 200)), (1720, 560, 120, 80, (230, 200, 60))):
            p.rect(x, y, x + w, y + h, c, 5, r=6)
        p.rect(560, 480, 880, 500, (150, 100, 56), 5)
        p.ell(1700, 320, 1820, 440, None, 10)
        p.ell(1860, 320, 1980, 440, None, 10)
        p.line([(1760, 380), (1820, 300), (1900, 300), (1920, 380)], OL, 10)
    return sprite(("bg_garage",), W, H, 0, 0, fn)


def urzeit():
    def fn(p):
        p.rect(0, 0, W, H, (250, 196, 140), 0)
        p.rect(0, 0, W, 300, (240, 160, 120), 0)
        p.rect(0, 820, W, H, (120, 150, 70), 0)
        for x in range(0, W, 90):
            p.ell(x - 30, 800, x + 70, 850, (100, 130, 60), 0)
    return sprite(("bg_urzeit",), W, H, 0, 0, fn)


def burg():
    def fn(p):
        p.rect(0, 0, W, H, (140, 200, 250), 0)
        p.rect(0, 840, W, H, (170, 150, 110), 0)
        p.rect(0, 380, W, 850, (176, 176, 186), 6)
        for y in range(400, 850, 56):
            off = 0 if (y // 56) % 2 else 70
            for x in range(-70 + off, W, 140):
                p.rect(x + 4, y + 4, x + 136, y + 52, (186, 186, 196), 3, r=4)
        for x in range(0, W, 120):
            p.rect(x, 330, x + 70, 390, (176, 176, 186), 6)
        for tx in (240, 1680):
            p.rect(tx - 130, 200, tx + 130, 850, (166, 166, 178), 7)
            p.poly([(tx - 160, 210), (tx, 20), (tx + 160, 210)], (70, 110, 190), 7)
            p.line([(tx, 20), (tx, -40)], OL, 6)
            p.poly([(tx + 2, -36), (tx + 80, -18), (tx + 2, 0)], (230, 60, 60), 5)
            p.rect(tx - 34, 300, tx + 34, 380, (60, 50, 50), 5, r=30)
        p.rect(830, 560, 1090, 850, (130, 90, 56), 7, r=120)
        for x in range(860, 1080, 40):
            p.line([(x, 590), (x, 850)], (100, 66, 40), 5)
    return sprite(("bg_burg",), W, H, 0, 0, fn)


def zukunft():
    def fn(p):
        for y in range(0, 860, 20):
            k = y / 860
            p.rect(0, y, W, y + 20, (int(70 + 40 * k), int(40 + 120 * k), int(140 + 60 * k)), 0)
        p.rect(0, 860, W, H, (70, 80, 110), 0)
        for y in (900, 960, 1020):
            p.line([(0, y), (W, y)], (120, 255, 230), 4)
    return sprite(("bg_zukunft",), W, H, 0, 0, fn)


def bg(name):
    return {"garage": garage, "urzeit": urzeit, "burg": burg, "zukunft": zukunft}[name]().img.copy()


# ---------------------------------------------------------------- Helfer
def machine(img, x, y, sc, t, glow=False, rot=0.0, alpha=1.0, shake=0.0, center=False):
    """(x, y) = Unterkante Mitte, oder mit center=True die Bildmitte der Maschine (dreht sich um die Mitte)."""
    x += random.uniform(-shake, shake)
    a = math.radians(rot)
    if center:
        cy = -202 * sc
        x, y = x - cy * math.sin(a), y - cy * math.cos(a)
    put(img, zp.maschine(glow, int(t * 5) % 3), x, y, sc=sc, rot=rot, alpha=alpha)
    dy = -(404 - zp.DOOR[1]) * sc
    put(img, zp.strudel(glow), x + dy * math.sin(a), y + dy * math.cos(a), sc=sc, rot=-t * (400 if glow else 90),
        alpha=alpha)


def bubble(lines, w=420, h=240):
    def fn(p):
        for (x, y, r) in ((40, h - 20, 12), (80, h - 54, 18)):
            p.ell(x - r, y - r, x + r, y + r, (255, 255, 255), 5)
        p.ell(90, 10, w - 10, h - 70, (255, 255, 255), 6)
        for i, (txt, col) in enumerate(lines):
            p.text((w + 80) / 2, 70 + i * 62, txt, 50, col, stroke=0)
    return sprite(("bubble", tuple(lines), w, h), w, h, 40, h - 20, fn)


_TY, _TX = np.mgrid[0:270, 0:480].astype(np.float32)
_TH = np.arctan2(_TY - 135, _TX - 240)
_TR = np.log(np.hypot(_TY - 135, _TX - 240) + 1)
_TG = np.clip(1 - np.hypot(_TY - 135, _TX - 240) / 260, 0, 1)[..., None]


def tunnel(t, c1, c2, c3):
    k = (np.sin(5 * _TH + 6 * _TR - t * 9) * 0.5 + 0.5)[..., None]
    k2 = (np.sin(3 * _TH - 4 * _TR + t * 5) * 0.5 + 0.5)[..., None]
    arr = np.array(c1, np.float32) * (1 - k) + np.array(c2, np.float32) * k
    arr = arr * (1 - 0.45 * k2) + np.array(c3, np.float32) * 0.45 * k2
    arr = arr + 255 * _TG ** 3 * 0.8
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR).convert("RGBA")


# ================================================================ Hook
class Hook(Tz):
    def setup(self):
        self.t1 = self.segs[1][0] if len(self.segs) > 1 else self.e - 1.5

    def frame(self, t):
        img = bg("garage")
        machine(img, 820, 1010, 1.45, t, glow=True, shake=3)
        d = ImageDraw.Draw(img)
        rnd = random.Random(int(t * 10))
        for _ in range(4):
            x0, y0 = 820 + rnd.uniform(-260, 260), 1010 - rnd.uniform(200, 560)
            pts = [(x0, y0)]
            for _ in range(4):
                pts.append((pts[-1][0] + rnd.uniform(-40, 40), pts[-1][1] + rnd.uniform(-50, 50)))
            d.line(pts, fill=(140, 220, 255), width=6)
        put(img, tp.ich("point", 0, "open", eyes="happy"), 1350, 1040, sc=0.95, flip=True)
        return img

    def overlay(self, img, t):
        if t < self.t1:
            k = max(0.01, back((t - self.s) / 0.45))
            otext(img, W / 2, 150, "ICH HABE EINE ZEITMASCHINE GEBAUT", 96, sc=k)
        else:
            k = max(0.01, back((t - self.t1) / 0.4))
            otext(img, W / 2, 150, "ICH HABE EINE ZEITMASCHINE GEBAUT", 96)
            otext(img, W / 2, 290, "AUS EINER WASCHMASCHINE!", 120, (255, 214, 60), sc=k, rot=-3)

    def cues(self, out):
        n = int((self.e - self.s) * 44100)
        tt = np.arange(n) / 44100
        add(out, np.sin(2 * np.pi * 60 * tt) * 0.4 + np.random.randn(n) * 0.05, self.s, 0.3)
        add(out, sine(40, 1.5, 2), self.t1, 0.8)


# ================================================================ Garage
class Garage(Tz):
    def setup(self):
        self.t1 = self.segs[1][0] if len(self.segs) > 1 else self.e - 2

    def frame(self, t):
        img = bg("garage")
        go = t > self.t1
        machine(img, 1260, 1010, 1.2, t, glow=go and t > self.e - 1.2, shake=4 if t > self.e - 1.2 else 0)
        put(img, tp.ich("point" if go else "stand", 0, "smile" if go else "worried", eyes="open" if go else "wide"),
            700, 1040, sc=0.95)
        if not go:
            put(img, bubble([("MATHETEST", (40, 44, 56)), ("MORGEN!", (230, 60, 60))]), 780, 640,
                sc=max(0.01, back((t - self.s - 0.3) / 0.4)))
            d = ImageDraw.Draw(img)
            for i in range(3):
                ph = (t * 1.2 + i / 3) % 1
                x, y = 620 + i * 70, 760 + ph * 80
                d.ellipse([x - 10, y - 16, x + 10, y + 10], fill=(140, 200, 255), outline=OL, width=4)
        return img

    def overlay(self, img, t):
        if t > self.t1 + 0.5:
            otext(img, 1260, 330, "ZIEL: ZUKUNFT", 70, (120, 255, 160), sc=max(0.01, back((t - self.t1 - 0.5) / 0.3)))

    def cues(self, out):
        for k in range(3):
            add(out, sine(1200, 0.06, 40), self.t1 + 0.5 + k * 0.18, 0.2)
        n = int(1.2 * 44100)
        tt = np.arange(n) / 44100
        add(out, np.sin(2 * np.pi * (80 + 300 * tt) * tt) * tt, self.e - 1.2, 0.5)


# ================================================================ Zeitreise (Tunnel)
class Reise(Tz):
    year, cols = "2026", ((40, 30, 120), (120, 60, 200), (60, 200, 255))
    hard_in = True

    def frame(self, t):
        img = tunnel(t, *self.cols)
        u = self.u(t)
        sc = 0.9 + 0.15 * math.sin(t * 7)
        machine(img, W / 2, H / 2 + 60, sc, t, glow=True, rot=(t - self.s) * 260, center=True)
        return img

    def overlay(self, img, t):
        u = self.u(t)
        if u < 0.65:
            rnd = random.Random(int(t * 20))
            s = "".join(str(rnd.randint(0, 9)) for _ in range(4))
            otext(img, W / 2, 140, s, 120, (255, 255, 255), rot=rnd.uniform(-5, 5))
        else:
            otext(img, W / 2, 140, self.year, 110, (255, 214, 60), sc=max(0.01, back((u - 0.65) / 0.15)))

    def cues(self, out):
        n = int((self.e - self.s) * 44100)
        tt = np.arange(n) / 44100
        sw = np.sin(2 * np.pi * np.cumsum(200 + 900 * tt / tt[-1]) / 44100)
        add(out, sw * np.sin(np.pi * tt / tt[-1]) * 0.5 + np.random.randn(n) * 0.15 * np.sin(np.pi * tt / tt[-1]),
            self.s, 0.6)
        add(out, sine(60, 0.6, 5), self.e - 0.3, 0.8)


class Reise1(Reise):
    year, cols = "65.000.000 v. Chr.", ((30, 90, 40), (230, 140, 40), (250, 230, 120))


class Reise2(Reise):
    year, cols = "Jahr 1250", ((80, 40, 30), (190, 50, 60), (250, 210, 90))


class Reise3(Reise):
    year, cols = "Jahr 3000", ((20, 20, 70), (60, 200, 220), (220, 120, 255))


class Reise4(Reise):
    year, cols = "Zurück: 2026", ((40, 30, 120), (120, 60, 200), (60, 200, 255))


# ================================================================ Dinos
class Dino(Tz):
    hard_in = True

    def setup(self):
        self.t_roar = self.s + (self.e - self.s) * 0.45
        self.t_run = self.t_roar + 0.8

    def frame(self, t):
        img = bg("urzeit")
        put(img, zp.vulkan(), 1500, 830, sc=1.2)
        for i in range(4):
            ph = (t * 0.4 + i * 0.25) % 1
            put(img, pr.wolke(160 + i * 20, True), 1500 + 40 * math.sin(i + t), 300 - ph * 300, alpha=1 - ph)
        put(img, zp.flugsaurier(int(t * 4) % 2), (t - self.s) * 260 % 2400 - 200, 200 + 30 * math.sin(t * 2))
        for x, h in ((80, 300), (520, 240), (1100, 280)):
            put(img, zp.farn(h), x, 850)
        put(img, ip.palme(-1.0), 1780, 860, sc=1.1)
        machine(img, 330, 1020, 1.0, t, glow=t > self.e - 0.8)
        dx = lin(t, self.s + 0.6, self.t_roar, 2300, 1320)
        roar = self.t_roar < t < self.t_roar + 1.2
        put(img, zp.dino(int(t * 5) % 2 if t < self.t_roar else 0, roar), dx + max(0.0, (t - self.t_run)) * -420,
            1040, sc=1.25)
        if t < self.t_run:
            put(img, tp.ich("stand", 0, "o" if t > self.t_roar else "smile", eyes="wide" if t > self.t_roar else "open"),
                720, 1040, sc=0.9)
        else:
            x = lin(t, self.t_run, self.t_run + 1.0, 720, 360)
            a = 1 - max(0.0, (t - self.t_run - 0.9) / 0.3)
            put(img, tp.ich("cheer", int(t * 8) % 2, "open", eyes="wide"), x, 1040 - abs(math.sin(t * 14)) * 20,
                sc=0.9, alpha=a)
        return img

    def camera(self, t):
        roar = self.t_roar < t < self.t_roar + 1.2
        return (1.0, W / 2, H / 2, 16 if roar else 0)

    def overlay(self, img, t):
        if self.t_roar < t < self.t_roar + 1.4:
            otext(img, 1150, 300, "ROAAAR!", 150, (255, 90, 70), sc=max(0.01, back((t - self.t_roar) / 0.3)),
                  rot=random.uniform(-4, 4))

    def cues(self, out):
        k = self.s + 0.6
        while k < self.t_roar:
            add(out, sine(45, 0.4, 6), k, 0.9)
            k += 0.5
        n = int(1.3 * 44100)
        tt = np.arange(n) / 44100
        r = np.sin(2 * np.pi * (120 - 60 * tt) * tt) * (1 + np.random.randn(n) * 0.4) * np.exp(-tt * 1.5)
        add(out, np.tanh(r * 2), self.t_roar, 0.8)


# ================================================================ Ritter
class Ritter(Tz):
    hard_in = True

    def setup(self):
        self.t_king = self.segs[1][0] if len(self.segs) > 1 else self.e - 2
        self.t_charge = self.segs[1][1] if len(self.segs) > 1 else self.e - 1

    def frame(self, t):
        img = bg("burg")
        clouds(img, t)
        machine(img, 300, 1020, 1.0, t, glow=t > self.e - 0.7)
        talking = self.t_king < t < self.t_charge
        put(img, zp.koenig("open" if talking and int(t * 8) % 2 else "smile"), 1600, 1010, sc=1.05)
        for i, kx in enumerate((1050, 1260)):
            if t < self.t_charge:
                put(img, zp.ritter(), kx, 1030, rot=-14 if t < self.t_king else 0, sy=0.9 if t < self.t_king else 1.0)
            else:
                x = kx - (t - self.t_charge) * 700
                put(img, zp.ritter(int(t * 8) % 2, charge=True), x, 1030 - abs(math.sin(t * 12 + i)) * 12, flip=True)
        if t < self.t_charge + 0.3:
            put(img, tp.ich("cheer" if t < self.t_king else "stand", int(t * 3) % 2,
                            "open" if t < self.t_king else "o", eyes="happy" if t < self.t_king else "wide"),
                600, 1040, sc=0.9)
        else:
            x = lin(t, self.t_charge + 0.3, self.t_charge + 0.9, 600, 330)
            put(img, tp.ich("cheer", int(t * 8) % 2, "open", eyes="wide"), x, 1040, sc=0.9,
                alpha=1 - max(0.0, (t - self.t_charge - 0.8) / 0.3))
        return img

    def overlay(self, img, t):
        if t < self.t_king:
            otext(img, 1150, 360, "Ein ZAUBERER!", 80, (255, 214, 60), stroke=8,
                  sc=max(0.01, back((t - self.s - 1.0) / 0.4)))

    def cues(self, out):
        for j, f in enumerate((392, 523, 659, 784)):
            add(out, sine(f, 0.5, 4), self.s + 0.4 + j * 0.12, 0.15)
        k = self.t_charge
        while k < self.e:
            add(out, nz(0.08, 30, 3), k, 0.4)
            add(out, sine(2400, 0.05, 50), k + 0.05, 0.08)
            k += 0.18
