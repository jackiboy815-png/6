#!/usr/bin/env python3
"""Szenen für "Pipo", Teil A: Grundlagen, Titelkarten und Szenen für Part 1 und 2."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import clown_sprites as cs
import clown_world as cw
from px_audio import add, heartbeat, horn, hp, nz, sine, sqw, steps, sting
from px_engine import FU, FU2, VH, VW, L_cone, L_point, Lmap, Sz, ctext, otext, place, px_text, px_width, shade

_CACHE = {}
TORCH, CAMLIGHT = (255, 240, 205), (220, 230, 255)


def world(name):
    if name not in _CACHE:
        _CACHE[name] = getattr(cw, name)()
    return _CACHE[name]


def lin(t, t0, t1, a, b):
    k = min(1.0, max(0.0, (t - t0) / max(0.01, t1 - t0)))
    return a + (b - a) * k


def zoom(arr, cx, cy, z):
    if z <= 1.01:
        return arr
    w, h = VW / z, VH / z
    x0 = min(max(cx - w / 2, 0), VW - w)
    y0 = min(max(cy - h / 2, 0), VH - h)
    xs = (x0 + np.arange(VW) / z).astype(int)
    ys = (y0 + np.arange(VH) / z).astype(int)
    return arr[ys][:, xs]


def corners(d, t, label):
    x0, y0, x1, y1 = 10, 88, 350, 392
    for (x, y, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line([(x, y), (x + 22 * sx, y)], fill=(255, 255, 255), width=2)
        d.line([(x, y), (x, y + 22 * sy)], fill=(255, 255, 255), width=2)
    otext(d, (24, 96), label, FU, (255, 255, 255))
    s = int(t) + 2 * 3600 + 13 * 60
    otext(d, (250, 370), f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}", FU, (255, 255, 255))


class Welt(Sz):
    builder = None
    amb = (0.08, 0.08, 0.11)
    goal_txt = None
    battery_n = None

    def setup(self):
        self.base0, self.em0, self.info = world(self.builder)
        self.ww = self.info["ww"]
        self.init()

    def init(self):
        pass

    def cam(self, t):
        return 0

    def draw(self, t, base, em, L, cam):
        pass

    def post(self, t, arr):
        return arr

    def view(self, t):
        cam = int(np.clip(self.cam(t), 0, self.ww - VW))
        base = self.base0.crop((cam, 0, cam + VW, VH))
        em = self.em0.crop((cam, 0, cam + VW, VH))
        L = Lmap(self.amb)
        self.draw(t, base, em, L, cam)
        return self.post(t, shade(base, L, em))

    def goal(self, t):
        return self.goal_txt

    def batt(self, t):
        return self.battery_n

    def kid(self, base, em, L, st, x, y, mode="walk", frame=0, item="torch", flip=False, scared=False, I=1.6,
            aim=0.0, alpha=1.0, ln=120):
        res = place(base, em, cs.boy(st, mode, frame, item, scared), x, y, flip, alpha)
        d = -1 if flip else 1
        if "beam" in res and I > 0 and alpha > 0.2:
            bx, by = res["beam"]
            if item == "cam":
                L_cone(L, bx, by, d, ln * 0.8, 0.45, CAMLIGHT, I * 0.7, aim)
                ImageDraw.Draw(em).point(res["rec"], fill=(255, 40, 40, 255))
            else:
                L_cone(L, bx, by, d, ln, 0.32, TORCH, I, aim)
        L_point(L, x, y - 18, 13, (255, 230, 200), 0.35 * alpha)
        return res

    def clown(self, base, em, x, y, alpha=1.0, glow=True, **kw):
        return place(base, em if glow else None, cs.pipo(**kw), x, y, alpha=alpha, eye_col=cs.YELLOW_EYE)


class Karte(Sz):
    part, name, kind = 1, "", "titel"

    def view(self, t):
        img = Image.new("RGB", (VW, VH), (4, 2, 6))
        d = ImageDraw.Draw(img)
        if self.kind == "titel":
            w = px_width("PIPO", 6)
            fl = 1.0 if int(t * 9) % 11 else 0.4
            px_text(d, (VW - w) // 2, 14, "PIPO", (int(230 * fl), 36, 40), 6)
            rnd = random.Random(7)
            for _ in range(8):
                x = (VW - w) // 2 + rnd.randint(0, w)
                d.line([(x, 44), (x, 44 + min(rnd.randint(3, 14), int((t - self.s) * rnd.uniform(4, 12))))],
                       fill=(170, 20, 26))
            px_text(d, (VW - px_width("DAS KINDERLAND")) // 2, 62, "DAS KINDERLAND", (200, 196, 186))
            cs.mini_pipo(d, 90, 96, 3)
        elif int(t * 1.5) % 4 != 3:
            for ex in (82, 97):
                d.rectangle([ex, 70, ex + 1, 71], fill=(255, 230, 60))
        return np.asarray(img, np.float32)

    def hud(self, d, t):
        if self.kind == "titel":
            ctext(d, 318, f"PART {self.part}", FU2, (255, 255, 255))
            ctext(d, 358, f"„{self.name}“", FU, (170, 170, 180))
        else:
            last = self.part == 5
            ctext(d, 130, "ENDE…?" if last else f"PART {self.part + 1}", FU2, (230, 40, 40))
            if not last:
                ctext(d, 172, "FOLGT…", FU2, (255, 255, 255))
            ctext(d, 330, "Antworte nie, wenn ein Clown hupt." if last else "Folge für den nächsten Part",
                  FU, (160, 160, 170))

    def hide_dialog(self, t):
        return True

    def cues(self, out):
        add(out, sine(36, 2.5, 1.5), self.s + 0.1, 1.0)
        horn(self.s + (0.7 if self.kind == "titel" else 1.0), out, 0.35)


# ================================================================ PART 1
class Aussen(Welt):
    builder = "aussen"
    amb = (0.42, 0.45, 0.72)

    def cam(self, t):
        return lin(t, self.s, self.e, 0, 240)

    def neon(self, t, em, L, cam):
        nx, ny = self.info["neon"]
        on = int(t * 7) % 9 not in (0, 4)
        px_text(ImageDraw.Draw(em), nx - cam, ny, "PIPO" if on else "PI", (255, 60, 170, 255), 2)
        L_point(L, nx - cam + 15, ny + 6, 30, (255, 80, 180), 0.8 if on else 0.3)

    def draw(self, t, base, em, L, cam):
        self.neon(t, em, L, cam)


class Aussen2(Aussen):
    amb = (0.36, 0.38, 0.64)
    goal_txt = "ZIEL: Ein virales Video drehen"

    def pos(self, t):
        return lin(t, self.s + 0.2, self.e - 0.2, 10, 318)

    def cam(self, t):
        return self.pos(t) - 80

    def draw(self, t, base, em, L, cam):
        self.neon(t, em, L, cam)
        x = self.pos(t)
        a = 1 - min(1, max(0, (x - 300) / 14))
        fr = int(x / 6) % 4
        self.kid(base, em, L, cs.BEN, x - cam, 150, "walk", fr + 1, "cam", alpha=a)
        self.kid(base, em, L, cs.MO, x + 15 - cam, 150, "walk", fr, "torch", alpha=a)

    def cues(self, out):
        steps(out, self.s + 0.2, self.e - 0.3, 0.3, 0.18)


class Halle(Welt):
    builder = "halle"
    amb = (0.06, 0.06, 0.09)
    battery_n = 4
    goal_txt = "ZIEL: Ein virales Video drehen"
    standee = True

    def init(self):
        self.t_horn = self.segs[1][0] if len(self.segs) > 1 else 1e9
        self.t1 = min(self.t_horn - 0.2, self.e)
        self.x0, self.x1 = (-10, 250) if self.standee else (230, 360)

    def pos(self, t):
        return lin(t, self.s, self.t1, self.x0, self.x1)

    def cam(self, t):
        return self.pos(t) - 50

    def draw(self, t, base, em, L, cam):
        x = self.pos(t)
        moving = t < self.t1
        fr = int(x / 6) % 4 if moving else 0
        sx = self.info["standee"] - cam
        ImageDraw.Draw(base).rectangle([sx - 6, 128, sx + 6, 131], fill=(80, 60, 44))
        if self.standee:
            self.clown(base, em, sx, 130, glow=False, arms="wave")
        scared = t > self.t_horn
        turn_b = t > self.t_horn + 0.4
        turn_m = len(self.segs) > 3 and t > self.segs[3][0]
        mode = "walk" if moving else "idle"
        self.kid(base, em, L, cs.BEN, x - cam, 134, mode, fr + 1, "cam", flip=turn_b, scared=scared)
        self.kid(base, em, L, cs.MO, x + 16 - cam, 134, mode, fr, "torch", flip=turn_m, scared=scared and not turn_m)
        L_point(L, 338 - cam, 26, 16, (40, 200, 96), 0.5)

    def cues(self, out):
        steps(out, self.s, self.t1, 0.32, 0.25)
        if self.t_horn < 1e8:
            horn(self.t_horn + 0.05, out, 0.6)
            heartbeat(out, self.t_horn + 0.6, self.e, 80, 110, 0.4)


class Halle2(Halle):
    standee = False
    battery_n = 3


class Kamera(Welt):
    builder = "halle"
    amb = (0.05, 0.05, 0.08)

    def init(self):
        self.t_zoom = self.segs[1][0] if len(self.segs) > 1 else self.s + 2

    def cam(self, t):
        return 200

    def draw(self, t, base, em, L, cam):
        ImageDraw.Draw(base).rectangle([310 - cam - 6, 128, 310 - cam + 6, 131], fill=(80, 60, 44))
        self.clown(base, em, 310 - cam, 130, alpha=0.9, arms="down", tilt=1 if t > self.t_zoom + 1 else 0)
        x = lin(t, self.s, self.e, 24, 64)
        self.kid(base, em, L, cs.MO, x, 136, "walk", int(x / 6) % 4, "torch")
        L_cone(L, -6, 110, 1, 170, 0.45, CAMLIGHT, 0.9)

    def post(self, t, arr):
        k = min(1.0, max(0.0, (t - self.t_zoom) / 2.2))
        k = k * k * (3 - 2 * k)
        arr = zoom(arr, 90 + (110 - 90) * k, 80 + (88 - 80) * k, 1 + 2.2 * k)
        if random.random() < 0.25:
            y = random.randint(0, VH - 4)
            arr = arr.copy()
            arr[y:y + random.randint(1, 4)] += 60
        return arr

    def hud(self, d, t):
        corners(d, t, "▶ WIEDERGABE")

    def cues(self, out):
        add(out, nz(self.e - self.s, 0, 1) * 0.04, self.s, 1.0)
        sting(out, self.t_zoom + 1.6, 0.6)


# ================================================================ PART 2
class Spielhalle(Welt):
    builder = "spielhalle"
    amb = (0.05, 0.05, 0.08)
    battery_n = 3
    goal_txt = "ZIEL: Ein virales Video drehen"

    def init(self):
        self.t_stop = self.segs[0][1]
        self.t_ball = self.segs[1][0] + 0.3
        self.t_scared = self.segs[3][0] if len(self.segs) > 3 else 1e9

    def pos(self, t):
        return lin(t, self.s, self.t_stop, 0, 190)

    def cam(self, t):
        return self.pos(t) - 50

    def draw(self, t, base, em, L, cam):
        x = self.pos(t)
        moving = t < self.t_stop
        fr = int(x / 6) % 4 if moving else 0
        if t > self.t_ball:
            k = min(1.0, (t - self.t_ball) / 2.4)
            bx = 330 + (x + 32 - 330) * (1 - (1 - k) ** 2)
            by = 136 - abs(math.sin(k * 9)) * 10 * (1 - k)
            ImageDraw.Draw(base).ellipse([bx - cam - 2, by - 4, bx - cam + 2, by], fill=(210, 40, 40))
        sc = t > self.t_scared
        mode = "walk" if moving else "idle"
        self.kid(base, em, L, cs.BEN, x - cam, 138, mode, fr + 1, "cam", scared=sc)
        self.kid(base, em, L, cs.MO, x + 16 - cam, 138, mode, fr, "torch", scared=sc)

    def cues(self, out):
        steps(out, self.s, self.t_stop, 0.32, 0.25)
        for k in range(6):
            add(out, sine(140, 0.12, 25), self.t_ball + 0.25 * k + 0.05 * k * k, 0.4 * (1 - k / 7))


class Wand(Welt):
    builder = "spielhalle"
    amb = (0.04, 0.04, 0.07)
    battery_n = 3

    def cam(self, t):
        return lin(t, self.s, self.s + 1.5, 150, 200)

    def draw(self, t, base, em, L, cam):
        aim = lin(t, self.s + 0.2, self.s + 1.4, 0.0, -0.55)
        self.kid(base, em, L, cs.BEN, 198 - cam, 138, "idle", 0, "cam", scared=True, I=0.8)
        self.kid(base, em, L, cs.MO, 214 - cam, 138, "idle", 0, "torch", aim=aim, ln=170, I=2.0)
        k = min(1.0, max(0.0, (t - self.s - 1.0) / 0.5))
        L_point(L, 300 - cam, 45, 34, TORCH, 1.3 * k)

    def cues(self, out):
        sting(out, self.s + 1.4, 0.5)


class Baelle(Welt):
    builder = "spielhalle"
    amb = (0.04, 0.04, 0.07)
    battery_n = 2

    def init(self):
        self.t_horn = self.segs[1][0] if len(self.segs) > 1 else self.e - 1.5

    def cam(self, t):
        return 268

    def bulge_x(self, t):
        return lin(t, self.s + 0.4, self.t_horn - 0.2, 440, 322)

    def draw(self, t, base, em, L, cam):
        d = ImageDraw.Draw(base)
        bx = self.bulge_x(t) - cam
        rnd = random.Random(int(t * 12))
        cols = ((200, 40, 40), (230, 200, 40), (50, 100, 210), (60, 170, 80))
        for _ in range(70):
            dx = rnd.uniform(-14, 14)
            hgt = max(0, 9 - abs(dx) / 1.6)
            y = 118 - rnd.uniform(0, hgt)
            d.rectangle([bx + dx, y, bx + dx + 1, y + 1], fill=rnd.choice(cols))
        if t > self.t_horn:
            k = min(1.0, (t - self.t_horn) / 0.5)
            gx, gy = bx, 118 - 26 * k
            if gy + 6 <= 120:
                d.rectangle([gx - 2, gy + 6, gx + 2, 120], fill=cs.SUIT1)
            d.ellipse([gx - 4, gy, gx + 4, gy + 7], fill=cs.GLOVE)
            d.rectangle([gx + 4, gy + 1, gx + 7, gy + 4], fill=(30, 30, 30))
            d.polygon([(gx + 7, gy + 2), (gx + 12, gy - 1), (gx + 12, gy + 7), (gx + 7, gy + 4)], fill=(214, 170, 60))
            e = ImageDraw.Draw(em)
            for ex in (bx - 12, bx - 7):
                e.point((ex, 117), fill=cs.YELLOW_EYE)
        self.kid(base, em, L, cs.BEN, 6, 140, "idle", 0, "cam", scared=True, I=0.9)
        self.kid(base, em, L, cs.MO, 22, 140, "idle", 0, "torch", scared=t > self.t_horn, aim=0.12, ln=150)

    def shake(self, t):
        return 1 if self.t_horn < t < self.t_horn + 0.6 else 0

    def cues(self, out):
        k = self.s + 0.4
        while k < self.t_horn:
            add(out, hp(nz(0.12, 20)), k, 0.25)
            k += 0.14
        horn(self.t_horn + 0.3, out, 0.7)
        sting(out, self.t_horn + 0.3, 0.5)
