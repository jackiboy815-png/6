#!/usr/bin/env python3
"""Szenen für "FC BUNES – DAS VEREINSVIDEO" (Comic, Hochformat 1080x1920, 65 Sekunden)."""
import math

from PIL import ImageDraw

import toon_bunes as B
from toon_bunes import VH, VW, DARK, WHITE, YEL, fit_size
from toon_engine import back, ease, otext, put

FEET = 1640                                                     # Standlinie der Figuren auf dem Rasen
CARD_SIZE = min(fit_size(t, 70, 262) for t in ("FLACKERN?", "ANDERES?", "BÄLLE?", "WAS GANZ"))


def clip01(x):
    return min(1.0, max(0.0, x))


def pop(t, t0, dur=0.4):
    """Einschwing-Faktor (0 vor t0, dann mit kleinem Überschwingen auf 1)."""
    return back(clip01((t - t0) / dur)) if t >= t0 else 0.0


def ptext(img, t, t0, x, y, txt, size, fill=WHITE, dur=0.4, rot=0.0):
    """Großer Comic-Schriftzug mit schwarzer Kontur, der mit einem Plopp erscheint."""
    k = pop(t, t0, dur)
    if k > 0.02:
        otext(img, x, y, txt, fit_size(txt, size, 1000), fill, sc=k, rot=rot)


class Scene:
    def __init__(self, s, e, segs=None, **kw):
        self.s, self.e = s, e

    def zoom(self, t, z0, z1, cx0, cy0, cx1, cy1):
        """Langsame Kamerafahrt über die Szene: (Zoom, Mitte x, Mitte y, Wackeln)."""
        k = ease(clip01((t - self.s) / (self.e - self.s)))
        return (z0 + (z1 - z0) * k, cx0 + (cx1 - cx0) * k, cy0 + (cy1 - cy0) * k, 0)

    def camera(self, t):
        return None

    def overlay(self, img, t):
        pass


# ================================================================ 1  Stadion (0–8 s)
class Stadion(Scene):
    def camera(self, t):
        return self.zoom(t, 1.0, 1.3, VW / 2, 960, VW / 2, 700)

    def frame(self, t):
        img = B.arena()
        B.rain(img, t, n=300)
        tl = t - self.s
        if tl > 0.8:
            k = back(clip01((tl - 0.8) / 0.7))
            put(img, B.board("FC BUNES", 640, 170), VW / 2, -230 + (520 + 230) * k)
        return img

    def overlay(self, img, t):
        ptext(img, t, self.s + 3.4, VW / 2, 300, "+1 FOLLOWER", 124, YEL)
        ptext(img, t, self.s + 5.4, VW / 2, 1560, "FOLLOWER WIRD 1", 110)


# ================================================================ 2  Der Verein (8–16 s)
class Verein(Scene):
    def camera(self, t):
        return self.zoom(t, 1.0, 1.12, VW / 2, 900, VW / 2, 820)

    def frame(self, t):
        img = B.arena()
        tl = t - self.s
        B.rain(img, t, n=90)
        k = pop(t, self.s + 0.2, 0.7)
        if k > 0.02:
            wob = 4 * math.sin((tl - 0.9) * 2.2) if tl > 0.9 else 0.0
            put(img, B.logo(), VW / 2, 700, sc=0.82 * k, rot=wob)
        if tl > 0.8:
            B.confetti(img, t, self.s + 0.8)
        k2 = pop(t, self.s + 4.4, 0.45)
        if k2 > 0.02:
            put(img, B.kreis(), VW / 2, 1520, sc=k2)
        return img

    def overlay(self, img, t):
        ptext(img, t, self.s + 1.9, VW / 2, 1210, "FC BUNES –", 104)
        ptext(img, t, self.s + 2.1, VW / 2, 1326, "UNSER VEREIN!", 104, YEL)


# ================================================================ 3  Die Mitglieder (16–28 s)
class Mitglieder(Scene):
    def camera(self, t):
        return self.zoom(t, 1.0, 1.1, VW / 2, 1150, VW / 2, 1080)

    def frame(self, t):
        img = B.arena()
        B.rain(img, t, n=50)
        k = pop(t, self.s + 0.4, 0.5)
        if k > 0.02:
            put(img, B.praesident("speak", "smile"), 250, FEET + 4 * math.sin(t * 4), sc=1.2 * k)
        k = pop(t, self.s + 4.0, 0.5)
        if k > 0.02:
            put(img, B.baecker("hold", "grin", prop="bread"), 540, FEET + 4 * math.sin(t * 4 + 1), sc=1.2 * k)
        k = pop(t, self.s + 8.0, 0.5)
        if k > 0.02:
            for dx, ph in ((-44, 0.0), (44, 2.0)):
                put(img, B.twins(int(t * 4) % 4, True), 834 + dx, FEET + 3 * math.sin(t * 5 + ph), sc=1.5 * k)
        for x, lines, t0 in ((250, ["DER", "PRÄSIDENT"], self.s + 0.9),
                             (540, ["DER", "BÄCKER"], self.s + 4.5),
                             (834, ["DIE", "ZWILLINGE"], self.s + 8.5)):
            kp = pop(t, t0, 0.4)
            if kp > 0.02:
                put(img, B.plate(lines), x, 1110, sc=kp)
        return img


# ================================================================ 4  Der Spieltag (28–36 s)
class Spieltag(Scene):
    def camera(self, t):
        return self.zoom(t, 1.0, 1.12, VW / 2, 960, VW / 2, 900)

    def frame(self, t):
        img = B.arena()
        B.rain(img, t, n=120)
        tl = t - self.s
        k = back(clip01(tl / 0.9))
        y_top = -320 + (480 + 320) * k
        swing = 7 * math.sin(tl * 2.6) * math.exp(-max(0.0, tl - 0.9) * 0.6)
        if y_top > 300:
            ImageDraw.Draw(img).line([(VW / 2, 300), (VW / 2, y_top)], fill=DARK, width=8)
        nv = 0 if tl < 0.9 else (1 if tl < 1.7 else (2 if tl < 2.5 else 3))
        bx = 620 - 270 * clip01((tl - 3.2) / 1.2) if tl > 3.2 else None
        put(img, B.spieltag(nv, bx), VW / 2, y_top, sc=0.92, rot=swing)
        return img


# ================================================================ 5  Profil, Follow, Tickets (36–44 s)
class Profil(Scene):
    BTN = (340, 1075)                                           # Mitte des FOLLOW-Knopfes (Bildkoordinaten)

    def camera(self, t):
        return self.zoom(t, 1.0, 1.06, VW / 2, 960, VW / 2, 900)

    def frame(self, t):
        img = B.arena()
        tl = t - self.s
        B.rain(img, t, n=40)
        on = tl >= 2.7
        k = pop(t, self.s + 0.2, 0.5)
        if k > 0.02:
            put(img, B.profil(on), 340, 900, sc=k)
        m = ease(clip01((tl - 1.0) / 1.4))
        fx = 930 + (self.BTN[0] - 930) * m
        fy = 1720 + (self.BTN[1] - 1720) * m
        press = math.sin((tl - 2.6) / 0.35 * math.pi) if 2.6 <= tl <= 2.95 else 0.0
        if tl > 3.0:
            a = ease(clip01((tl - 3.0) / 0.8))
            fx += 520 * a
            fy += 320 * a
        if 1.0 <= tl <= 3.8:
            put(img, B.finger(), fx, fy, sc=1 - 0.1 * press, rot=40)
        for i, (tx, ty, rr) in enumerate(((880, 1040, -8), (890, 1220, 6), (878, 1400, -4))):
            t0 = self.s + 3.5 + i * 0.12
            kk = back(clip01((t - t0) / 0.45)) if t >= t0 else 0.0
            if kk > 0.02:
                put(img, B.ticket(), 1150 + (tx - 1150) * kk, ty, rot=rr, sc=0.92)
        return img

    def overlay(self, img, t):
        ptext(img, t, self.s + 4.5, VW / 2, 1640, "UNTERSTÜTZT", 92)
        ptext(img, t, self.s + 4.7, VW / 2, 1755, "UNSEREN VEREIN!", 92, YEL)


# ================================================================ 6  Die Vereinskasse (44–52 s)
class Kasse(Scene):
    def camera(self, t):
        return self.zoom(t, 1.0, 1.12, VW / 2, 1000, VW / 2, 1020)

    def frame(self, t):
        img = B.arena()
        tl = t - self.s
        B.rain(img, t, n=340, speed=2100)
        k = pop(t, self.s + 0.1, 0.5)
        if k > 0.02:
            put(img, B.praesident("speak", "worry", "wide"), 380, FEET, sc=k)
        kc = pop(t, self.s + 0.3, 0.5)
        if kc > 0.02:
            put(img, B.raincloud(), 380, 1150, sc=kc)
        if tl >= 2.0:
            f = ease(clip01((tl - 2.0) / 0.4))
            y = -200 + (FEET + 200) * f
            put(img, B.cashbox(tl > 4.0), 800, y)
            if tl > 3.0:
                d = ImageDraw.Draw(img)
                for j in range(8):
                    ph = clip01((tl - 3.0 - j * 0.07) / 1.1)
                    if 0 < ph < 1:
                        cx = 800 + (j - 3.5) * 52 * ph
                        cy = 1590 - 340 * math.sin(math.pi * ph) * (0.7 + 0.3 * (j % 3) / 2)
                        d.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=YEL, outline=DARK, width=4)
        return img

    def overlay(self, img, t):
        ptext(img, t, self.s + 0.5, VW / 2, 360, "AB HEUTE", 110)
        ptext(img, t, self.s + 0.7, VW / 2, 480, "ENTSCHEIDET IHR!", 96, YEL)


# ================================================================ 7  Die Entscheidung (52–60 s)
class Entscheidung(Scene):
    def camera(self, t):
        return self.zoom(t, 1.0, 1.1, VW / 2, 1000, VW / 2, 1080)

    def frame(self, t):
        img = B.arena()
        B.rain(img, t, n=80)
        k = pop(t, self.s + 0.1, 0.5)
        if k > 0.02:
            put(img, B.praesident("up", "smile"), VW / 2, FEET, sc=k)
        for lines, icon, cx, t0 in ((["NEUE", "BÄLLE?"], "ball", 190, self.s + 0.8),
                                     (["TOR", "FLACKERN?"], "goal", 540, self.s + 1.8),
                                     (["WAS GANZ", "ANDERES?"], "q", 890, self.s + 2.8)):
            kk = back(clip01((t - t0) / 0.4)) if t >= t0 else 0.0
            if kk > 0.02:
                put(img, B.qcard(lines, icon, CARD_SIZE), cx, 1000, sx=max(0.04, kk), sy=1.0)
        k3 = pop(t, self.s + 4.6, 0.3)
        if k3 > 0.02:
            put(img, B.star(), 1000, 780, sc=k3, rot=-12)
        return img

    def overlay(self, img, t):
        ptext(img, t, self.s + 4.0, VW / 2, 330, "WAS MACHEN WIR", 92)
        ptext(img, t, self.s + 4.2, VW / 2, 440, "GANZ ANDERS?", 110, YEL)


# ================================================================ 8  Finale (60–65 s)
class Finale(Scene):
    def camera(self, t):
        k = ease(clip01((t - self.s) / 1.6))
        return (1.35 - 0.35 * k, VW / 2, 1450 - 490 * k, 0)

    def frame(self, t):
        img = B.arena()
        B.rain(img, t, n=90)
        B.confetti(img, t, self.s + 0.2)
        k = pop(t, self.s + 0.4, 0.7)
        if k > 0.02:
            put(img, B.logo(), VW / 2, 560, sc=0.9 * k)
        k2 = pop(t, self.s + 0.2, 0.5)
        if k2 > 0.02:
            put(img, B.praesident("wave", "grin", "happy"), VW / 2, FEET, sc=k2)
        return img

    def overlay(self, img, t):
        ptext(img, t, self.s + 1.8, VW / 2, 1010, "FC BUNES – TAG 1", 96, YEL)
        ptext(img, t, self.s + 2.9, VW / 2, 1140, "FOLGE UNS FÜR MEHR!", 92)
