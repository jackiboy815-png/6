#!/usr/bin/env python3
"""Szenen für "Pipo", Teil C: Part 5 (Licht an) – Verfolgung, Bühne, Hauptschalter, Ende."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import clown_sprites as cs
from clown_scenes_a import Welt, corners, lin, zoom
from px_audio import add, heartbeat, horn, hp, nz, sine, sqw, steps, sting
from px_engine import FU, FU2, VH, VW, L_point, Sz, ctext, otext, place, tbox, wrap_px


def slaps(out, t0, t1, every=0.3, gain=0.5):
    k = t0
    while k < t1:
        add(out, nz(0.08, 40, 2), k, gain)
        add(out, sine(90, 0.1, 30), k, gain * 0.8)
        k += every


class Jagd(Welt):
    builder = "flur"
    amb = (0.05, 0.05, 0.08)
    battery_n = 1

    def pos(self, t):
        return lin(t, self.s, self.e, 10, 400)

    def cam(self, t):
        return self.pos(t) - 120

    def draw(self, t, base, em, L, cam):
        x = self.pos(t)
        gap = lin(t, self.s, self.e, 120, 38)
        self.clown(base, em, x - gap - cam, 142, arms="reach", mouth="open", walk=True, frame=int(t * 8))
        L_point(L, x - gap - cam, 110, 26, (255, 60, 50), 0.55)
        on = int(t * 13) % 7 not in (0, 3)
        self.kid(base, em, L, cs.BEN, x - cam, 142, "run", int(t * 10) % 4, "torch", scared=True,
                 I=1.6 if on else 0.1)
        pulse = 0.5 + 0.5 * math.sin(t * 6)
        L[...] += np.array([0.12, 0.0, 0.0], np.float32) * pulse

    def cues(self, out):
        steps(out, self.s, self.e, 0.15, 0.35)
        slaps(out, self.s + 0.1, self.e, 0.28, 0.55)
        heartbeat(out, self.s, self.e, 140, 160, 0.5)
        horn((self.s + self.e) / 2, out, 0.5)


def party_hat(d, x, top):
    d.polygon([(x - 3, top), (x + 3, top), (x, top - 7)], fill=(240, 210, 40))
    d.point((x, top - 8), fill=(255, 255, 255))


class Buehne(Welt):
    builder = "buehne"
    amb = (0.05, 0.04, 0.06)
    battery_n = 1

    def draw(self, t, base, em, L, cam):
        L_point(L, 140, 90, 26, (255, 210, 160), 0.6)
        self.kid(base, em, L, cs.MO, 146, 108, "idle", 0, None, flip=True)
        party_hat(ImageDraw.Draw(base), 147, 74)
        x = lin(t, self.s, self.segs[0][1], -10, 110)
        mode = "run" if x < 110 else "idle"
        self.kid(base, em, L, cs.BEN, x, 142, mode, int(t * 10) % 4, "torch", aim=-0.2, ln=140)

    def cues(self, out):
        steps(out, self.s, self.segs[0][1], 0.16, 0.3)


class Schalter(Welt):
    builder = "buehne"
    amb = (0.05, 0.04, 0.06)
    battery_n = 1

    def init(self):
        self.t_pull = self.e - 0.9

    def draw(self, t, base, em, L, cam):
        d = ImageDraw.Draw(base)
        down = t > self.t_pull
        sx, sy = self.info["switch"]
        d.rectangle([sx - 1, sy - 12, sx + 1, sy + 12], fill=(60, 60, 64))
        ly = sy + 10 if down else sy - 10
        d.line([(sx, sy), (sx + 4, ly)], fill=(200, 40, 40), width=3)
        if down and t < self.t_pull + 0.4:
            e = ImageDraw.Draw(em)
            for _ in range(10):
                e.point((sx + random.randint(-8, 8), sy + random.randint(-8, 8)), fill=(255, 240, 120, 255))
        px = lin(t, self.s, self.t_pull, 210, 74)
        self.clown(base, em, px, 142, arms="reach", mouth="open", walk=True, frame=int(t * 7))
        self.kid(base, em, L, cs.BEN, 44, 142, "idle", 0, "up", flip=True, scared=True)
        L_point(L, 44, 110, 26, (255, 230, 200), 0.4)
        L_point(L, sx, sy, 18, (255, 220, 120), 0.3 + (1.2 if down else 0))

    def cues(self, out):
        slaps(out, self.s, self.t_pull, 0.3, 0.55)
        heartbeat(out, self.s, self.t_pull, 150, 170, 0.5)
        add(out, sqw(60, 0.4, 0.5, 6), self.t_pull, 0.7)
        add(out, nz(0.4, 8), self.t_pull, 0.6)


class Licht(Welt):
    builder = "buehne"
    amb = (1.0, 0.97, 0.9)
    hard_in = True

    def init(self):
        self.t_gone = self.segs[0][1] + 0.1

    def draw(self, t, base, em, L, cam):
        e = ImageDraw.Draw(em)
        for (x, y) in self.info["bulbs"]:
            e.ellipse([x, y + 1, x + 2, y + 3], fill=(255, 240, 150, 255))
        if t < self.t_gone:
            a = 1.0 if int(t * 14) % 3 else 0.3
            self.clown(base, em, 96 + random.randint(-2, 2), 142, alpha=a, arms="reach", mouth="open",
                       tilt=random.randint(-2, 2))
        else:
            place(base, None, cs.costume_heap(), 96, 143)
        self.kid(base, em, L, cs.BEN, 44, 142, "idle", 0, None, scared=t < self.t_gone)
        self.kid(base, em, L, cs.MO, 146, 108, "idle", 0, None, flip=True)
        party_hat(ImageDraw.Draw(base), 147, 74)

    def post(self, t, arr):
        if t < self.t_gone and random.random() < 0.5:
            y = random.randint(60, 140)
            arr = arr.copy()
            arr[y:y + 6] = np.roll(arr[y:y + 6], random.randint(-12, 12), axis=1)
        return arr

    def shake(self, t):
        return 2 if t < self.t_gone else 0

    def cues(self, out):
        add(out, sqw(60, 0.4, 0.5, 6), self.s, 0.6)
        add(out, sqw(120, self.e - self.s, 0.5, 0) * 0.02, self.s, 1.0)
        add(out, hp(nz(self.t_gone - self.s, 0)), self.s, 0.35)
        for j, f in enumerate((262, 330, 392, 523)):
            add(out, sqw(f, 1.2, 0.25, 2), self.t_gone + 0.2 + j * 0.1, 0.1)


class Zuhause(Welt):
    builder = "zimmer"
    amb = (0.3, 0.3, 0.42)

    def draw(self, t, base, em, L, cam):
        e = ImageDraw.Draw(em)
        x0, y0, x1, y1 = self.info["screen"]
        e.rectangle([x0, y0, x1, y1], fill=(24, 26, 34, 255))
        e.rectangle([x0 + 4, y0 + 4, x0 + 30, y0 + 22], fill=(60, 70, 110, 255))
        cs.mini_pipo(e, x0 + 17, y0 + 13, 1)
        k = min(1.0, (t - self.s) / max(0.5, self.e - self.s - 0.8))
        e.rectangle([x0 + 4, y1 - 6, x0 + 4 + int((x1 - x0 - 8) * k), y1 - 4], fill=(230, 40, 40, 255))
        L_point(L, (x0 + x1) / 2, (y0 + y1) / 2, 40, (170, 190, 255), 0.7)
        self.kid(base, em, L, cs.BEN, 36, 146, "idle", 0, None)
        self.kid(base, em, L, cs.MO, 150, 146, "idle", 0, None, flip=True)

    def hud(self, d, t):
        k = min(1.0, (t - self.s) / max(0.5, self.e - self.s - 0.8))
        n = int(1_000_000 * k * k)
        d.text((176, 182), "KINDERLAND", font=FU, fill=(255, 255, 255))
        d.text((176, 202), f"{n:,}".replace(",", "."), font=FU, fill=(255, 220, 80))
        d.text((176, 222), "Aufrufe", font=FU, fill=(200, 200, 210))

    def cues(self, out):
        k = self.s + 0.4
        while k < self.e - 0.8:
            add(out, sine(1600, 0.05, 40), k, 0.08)
            k += 0.12


class Kommentar(Sz):
    def setup(self):
        self.t_c = self.segs[1][0] if len(self.segs) > 1 else self.e - 2

    def view(self, t):
        img = np.zeros((VH, VW, 3), np.float32) + np.array([22, 24, 30], np.float32)
        img[0:20] = (34, 36, 46)
        return img

    def hud(self, d, t):
        otext(d, (20, 92), "Kommentare  4.812", FU, (255, 255, 255))
        items = [("@nina.xx", "Krass, ich hab Gänsehaut", (90, 170, 230)),
                 ("@kevin_lp", "Part 2 bitte!!", (90, 200, 120))]
        if t > self.t_c:
            items.append(("@kinderland_2006", "Wer ist der Clown, der am Ende hinter euch steht?", (230, 60, 60)))
        y = 130
        for i, (name, txt, col) in enumerate(items):
            last = i == 2
            lines = wrap_px(d, txt, FU, 250)
            h = 26 + 18 * len(lines)
            if last:
                tbox(d, 14, y - 6, 346, y + h, border=(230, 60, 60), fill=(40, 16, 20))
            d.ellipse([22, y, 46, y + 24], fill=col)
            d.text((56, y), name, font=FU, fill=col)
            for j, ln in enumerate(lines):
                d.text((56, y + 20 + j * 18), ln, font=FU, fill=(235, 235, 240))
            y += h + 18
        if t > self.t_c + 1.2:
            otext(d, (56, y - 12), "♥ 12.402", FU, (230, 60, 60))

    def cues(self, out):
        add(out, sine(880, 0.1, 20), self.t_c, 0.2)
        sting(out, self.t_c + 0.4, 0.4)


class Letztes(Welt):
    builder = "aussen"
    amb = (0.55, 0.52, 0.62)

    def init(self):
        self.t0 = self.s

    def cam(self, t):
        return 150

    def draw(self, t, base, em, L, cam):
        x = lin(t, self.s, self.e, 120, 40)
        fr = int(x / 6) % 4
        self.kid(base, em, L, cs.BEN, x, 150, "walk", fr, None, flip=True, I=0)
        self.kid(base, em, L, cs.MO, x + 16, 150, "walk", fr + 1, None, flip=True, I=0)
        self.clown(base, em, 275 - cam, 132, arms="wave", frame=int(t * 3), tilt=1)

    def post(self, t, arr):
        k = min(1.0, max(0.0, (t - self.s - 0.8) / 2.5))
        return zoom(arr, 90 + 35 * k, 80 + 10 * k, 1 + 1.4 * k * k)

    def hud(self, d, t):
        corners(d, t, "▶ LETZTE SEKUNDE")

    def cues(self, out):
        horn(self.s + 1.4, out, 0.45)
