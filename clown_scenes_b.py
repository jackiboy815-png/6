#!/usr/bin/env python3
"""Szenen für "Pipo", Teil B: Part 3 (Die Party) und Part 4 (Die Durchsage)."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import clown_sprites as cs
from clown_scenes_a import Welt, lin
from px_audio import add, heartbeat, horn, hp, nz, sine, sqw, steps, sting
from px_engine import FU, FU2, VH, VW, L_point, Lmap, Sz, otext, px_text, shade, wrap_px


def candles(t, em, L, info, cam=0):
    e = ImageDraw.Draw(em)
    for k, (x, y) in enumerate(info["candles"]):
        h = 1 + (int(t * 12 + k * 3) % 3 == 0)
        e.rectangle([x - cam, y - h, x - cam, y], fill=(255, 190, 70, 255))
    L_point(L, 90 - cam, 86, 24, (255, 170, 80), 0.9 + 0.15 * math.sin(t * 17))


def tiny_kid(d, x, y, col, hat=True):
    d.rectangle([x, y, x + 1, y + 1], fill=(230, 186, 150))
    d.rectangle([x - 1, y + 2, x + 2, y + 5], fill=col)
    if hat:
        d.point((x, y - 1), fill=(240, 210, 40))


def small(spr, f=0.5):
    img = spr[0]
    return img.resize((max(1, int(img.width * f)), max(1, int(img.height * f))), Image.NEAREST)


# ================================================================ PART 3
class Flur(Welt):
    builder = "flur"
    amb = (0.05, 0.05, 0.08)
    battery_n = 2

    def pos(self, t):
        return lin(t, self.s, self.e - 0.3, -20, self.info["doors"]["PARTY"] - 6)

    def cam(self, t):
        return self.pos(t) - 70

    def draw(self, t, base, em, L, cam):
        x = self.pos(t)
        a = 1 - min(1, max(0, (t - (self.e - 0.7)) / 0.4))
        fr = int(t * 9) % 4
        self.kid(base, em, L, cs.BEN, x - cam, 142, "run", fr, "cam", scared=True, alpha=a)
        self.kid(base, em, L, cs.MO, x + 18 - cam, 142, "run", fr + 2, "torch", scared=True, alpha=a)
        for ex in (137, 337):
            L_point(L, ex - cam, 24, 16, (40, 200, 96), 0.5)

    def cues(self, out):
        steps(out, self.s, self.e - 0.3, 0.16, 0.35)
        heartbeat(out, self.s, self.e, 110, 140, 0.5)


class Party(Welt):
    builder = "party"
    amb = (0.06, 0.05, 0.08)
    battery_n = 2

    def draw(self, t, base, em, L, cam):
        candles(t, em, L, self.info)
        self.kid(base, em, L, cs.BEN, 30, 142, "idle", 0, "cam", I=0.7)
        self.kid(base, em, L, cs.MO, 46, 142, "idle", 0, "torch", aim=0.12)

    def cues(self, out):
        heartbeat(out, self.s, self.e, 90, 100, 0.35)
        k = self.s + 0.3
        while k < self.e:
            add(out, nz(0.5, 4, 40), k, 0.15)
            k += 1.4


class Fotos(Sz):
    def setup(self):
        self.t_last = self.segs[1][0] if len(self.segs) > 1 else self.e - 2

    def view(self, t):
        img = Image.new("RGB", (VW, VH), (92, 72, 112))
        d = ImageDraw.Draw(img)
        rnd = random.Random(5)
        spots = [(14 + i * 54, 10 + j * 74) for j in range(2) for i in range(3)]
        for n, (x, y) in enumerate(spots):
            last = n == 5
            if last and t < self.t_last:
                d.rectangle([x, y, x + 46, y + 58], fill=(70, 54, 88))
                continue
            d.rectangle([x, y, x + 46, y + 58], fill=(238, 236, 228))
            d.rectangle([x + 3, y + 3, x + 43, y + 43], fill=(60, 52, 70) if not last else (30, 30, 40))
            if last:
                cs.mini_pipo(d, x + 23, y + 16, 2)
                d.rectangle([x + 12, y + 30, x + 15, y + 42], fill=cs.BEN["top"])
                d.rectangle([x + 12, y + 27, x + 15, y + 29], fill=cs.BEN["cap"])
                d.rectangle([x + 29, y + 30, x + 32, y + 42], fill=cs.MO["top"])
                d.rectangle([x + 29, y + 26, x + 32, y + 29], fill=cs.MO["hair"])
                px_text(d, x + 13, y + 48, "HEUTE", (200, 30, 30))
            else:
                cs.mini_pipo(d, x + 23, y + 14, 1)
                for k in range(3):
                    tiny_kid(d, x + 9 + k * 12, y + 30 + rnd.randint(-2, 2),
                             rnd.choice(((200, 60, 60), (60, 120, 210), (60, 170, 80), (230, 200, 40))))
                px_text(d, x + 11, y + 48, "2006", (60, 60, 70))
        L = Lmap((0.16, 0.15, 0.2))
        if t < self.t_last:
            sx = 30 + (t - self.s) / max(0.1, self.t_last - self.s) * 100
            sy = 40 + 30 * math.sin((t - self.s) * 1.3)
        else:
            sx, sy = spots[5][0] + 23, spots[5][1] + 26
        L_point(L, sx, sy, 34, (255, 240, 205), 1.6)
        return shade(img, L)

    def cues(self, out):
        sting(out, self.t_last + 0.3, 0.55)


class Party2(Welt):
    builder = "party"
    amb = (0.06, 0.05, 0.08)
    battery_n = 2

    def init(self):
        self.t_run = self.segs[1][0] if len(self.segs) > 1 else self.e - 2

    def draw(self, t, base, em, L, cam):
        candles(t, em, L, self.info)
        a = min(1.0, (t - self.s) / 0.6)
        talk = t < self.segs[0][1]
        px = lin(t, self.s, self.s + 1.2, 14, 30)
        self.clown(base, em, px, 140, alpha=a, arms="reach", mouth="open" if talk and int(t * 8) % 2 else "smile",
                   walk=True, frame=int(t * 6))
        if t < self.t_run:
            self.kid(base, em, L, cs.BEN, 112, 142, "idle", 0, "cam", flip=True, scared=True)
            self.kid(base, em, L, cs.MO, 128, 142, "idle", 0, "torch", flip=True, scared=True)
        else:
            x = lin(t, self.t_run, self.t_run + 1.2, 112, 172)
            ab = 1 - min(1, max(0, (x - 160) / 10))
            fr = int(t * 9) % 4
            self.kid(base, em, L, cs.BEN, x, 142, "run", fr, "cam", scared=True, alpha=ab)
            self.kid(base, em, L, cs.MO, x + 14, 142, "run", fr + 2, "torch", scared=True, alpha=ab)

    def shake(self, t):
        return 1 if self.s < t < self.s + 0.5 else 0

    def cues(self, out):
        horn(self.s + 0.15, out, 0.7)
        sting(out, self.s + 0.15, 0.5)
        steps(out, self.t_run, self.t_run + 1.2, 0.15, 0.35)
        add(out, sqw(70, 0.3, 0.5, 12), self.t_run + 1.3, 0.5)


class Allein(Welt):
    builder = "flur"
    amb = (0.04, 0.04, 0.07)
    battery_n = 1
    radio = False

    def init(self):
        self.t_turn = self.s + 1.4

    def cam(self, t):
        return 160

    def torch_on(self, t):
        return int(t * 13) % 9 not in (0, 4)

    def draw(self, t, base, em, L, cam):
        if self.radio:
            d = ImageDraw.Draw(base)
            d.rectangle([306 - cam, 30, 322 - cam, 42], fill=(50, 50, 56))
            for k in range(4):
                d.line([(308 - cam, 32 + k * 3), (320 - cam, 32 + k * 3)], fill=(30, 30, 34))
            if len(self.segs) > 1 and self.segs[1][0] < t < self.segs[1][1] + 0.3:
                ImageDraw.Draw(em).point((320 - cam, 31), fill=(255, 40, 40, 255))
                L_point(L, 314 - cam, 36, 10, (255, 60, 60), 0.4)
        self.kid(base, em, L, cs.BEN, 240 - cam, 142, "idle", 0, "torch", flip=t > self.t_turn,
                 scared=t > self.t_turn, I=1.6 if self.torch_on(t) else 0.05)
        for ex in (137, 337):
            L_point(L, ex - cam, 24, 16, (40, 200, 96), 0.45)

    def cues(self, out):
        k = self.s
        while k < self.e:
            if self.torch_on(k) != self.torch_on(k + 0.08):
                add(out, sqw(2000, 0.02, 0.5, 100), k, 0.08)
            k += 0.08
        if self.radio and len(self.segs) > 1:
            s1, e1 = self.segs[1]
            add(out, nz(e1 - s1 + 0.6, 0, 1) * 0.12, s1 - 0.3, 1.0)
            add(out, sqw(1800, 0.06, 0.5, 30), s1 - 0.35, 0.2)


class Allein4(Allein):
    radio = True


# ================================================================ PART 4
class Buero(Welt):
    builder = "buero"
    amb = (0.05, 0.06, 0.06)
    battery_n = 1

    def draw(self, t, base, em, L, cam):
        e = ImageDraw.Draw(em)
        rnd = random.Random(int(t * 20))
        for (x0, y0, x1, y1) in self.info["screens"]:
            for _ in range(60):
                g = rnd.randint(40, 170)
                e.point((rnd.randint(x0, x1), rnd.randint(y0, y1)), fill=(g, g, g, 255))
        L_point(L, 90, 76, 34, (170, 190, 200), 0.5)
        x = lin(t, self.s, self.s + 2.0, -10, 22)
        self.kid(base, em, L, cs.BEN, x, 142, "walk" if x < 22 else "idle", int(x / 6) % 4, "torch", aim=0.2)

    def cues(self, out):
        add(out, nz(self.e - self.s, 0, 1) * 0.03, self.s, 1.0)
        steps(out, self.s, self.s + 2.0, 0.33, 0.25)


class Zeitung(Sz):
    def view(self, t):
        img = Image.new("RGB", (VW, VH), (40, 44, 42))
        d = ImageDraw.Draw(img)
        d.rectangle([10, 6, 170, 154], fill=(222, 210, 172))
        px_text(d, 18, 10, "STADTANZEIGER", (40, 40, 40), 2)
        d.line([(16, 24), (164, 24)], fill=(40, 40, 40), width=2)
        px_text(d, 120, 28, "12.11.2006", (90, 80, 60))
        d.rectangle([16, 92, 70, 146], fill=(150, 146, 136))
        cs.mini_pipo(d, 43, 118, 3)
        for k in range(10):
            d.line([(78, 96 + k * 5), (164, 96 + k * 5)], fill=(160, 150, 120))
        L = Lmap((0.35, 0.34, 0.32))
        L_point(L, 90 + 20 * math.sin(t * 0.7), 70, 70, (255, 240, 205), 1.0 if int(t * 11) % 13 else 0.3)
        return shade(img, L)

    def hud(self, d, t):
        d.text((40, 152), "KINDERLAND", font=FU2, fill=(20, 20, 20))
        d.text((40, 188), "GESCHLOSSEN", font=FU2, fill=(20, 20, 20))
        for i, ln in enumerate(wrap_px(d, "Maskottchen Pipo seit der letzten Party spurlos verschwunden", FU, 260)):
            d.text((40, 232 + i * 18), ln, font=FU, fill=(60, 50, 40))

    def cues(self, out):
        add(out, hp(nz(0.5, 6)), self.s + 0.1, 0.3)


class Monitore(Sz):
    def setup(self):
        self.t_wave = self.segs[1][0] if len(self.segs) > 1 else self.e
        self.t_cam4 = self.segs[2][0] if len(self.segs) > 2 else self.e

    def screen(self, n, t):
        w, h = 70, 54
        im = Image.new("RGB", (w, h), (20, 24, 22))
        d = ImageDraw.Draw(im)
        if n == 0:
            for x in range(0, w, 6):
                d.rectangle([x, 4, x + 5, 36], fill=(120, 20, 30) if (x // 6) % 2 else (90, 14, 24))
            d.rectangle([0, 36, w, 40], fill=(110, 80, 50))
            mo = small(cs.boy(cs.MO, "idle", 0, None))
            im.paste(mo, (16, 36 - mo.height + 1), mo)
            d.polygon([(19, 36 - mo.height + 3), (24, 36 - mo.height + 3), (21, 36 - mo.height - 2)], fill=(240, 210, 40))
            pp = small(cs.pipo(arms="wave" if t > self.t_wave else "down", frame=int(t * 4)))
            im.paste(pp, (36, 37 - pp.height + 1), pp)
        elif n == 1:
            rnd = random.Random(1)
            for _ in range(200):
                x, y = rnd.randint(4, 66), rnd.randint(34, 50)
                d.point((x, y), fill=rnd.choice(((200, 40, 40), (230, 200, 40), (50, 100, 210))))
        elif n == 2:
            d.rectangle([28, 10, 42, 44], fill=(110, 74, 52))
        elif t < self.t_cam4:
            rnd = random.Random(int(t * 24))
            for _ in range(700):
                g = rnd.randint(30, 200)
                d.point((rnd.randrange(w), rnd.randrange(h)), fill=(g, g, g))
        else:
            d.rectangle([0, 44, w, h], fill=(50, 46, 44))
            d.rectangle([20, 18, 56, 22], fill=(110, 80, 56))
            bn = small(cs.boy(cs.BEN, "idle", 0, "torch"))
            im.paste(bn, (24, 45 - bn.height + 1), bn)
            pp = small(cs.pipo(arms="reach", mouth="open"))
            im.paste(pp, (2, 46 - pp.height + 1), pp)
        g = np.asarray(im, np.float32).mean(axis=2, keepdims=True)
        arr = g * np.array([0.65, 1.0, 0.7], np.float32)
        arr[::2] *= 0.75
        return arr

    def view(self, t):
        img = np.zeros((VH, VW, 3), np.float32) + 14
        for n in range(4):
            x, y = 8 + (n % 2) * 86, 10 + (n // 2) * 74
            img[y - 4:y + 58, x - 4:x + 74] = (52, 52, 56)
            img[y:y + 54, x:x + 70] = self.screen(n, t) * 1.2
        return img

    def hud(self, d, t):
        for n in range(4):
            x, y = 8 + (n % 2) * 86, 10 + (n // 2) * 74
            otext(d, (2 * x + 6, 2 * (40 + y) + 4), f"CAM {n + 1}", FU, (220, 255, 220))
            if int(t * 2) % 2:
                d.ellipse([2 * x + 122, 2 * (40 + y) + 8, 2 * x + 130, 2 * (40 + y) + 16], fill=(230, 30, 30))

    def cues(self, out):
        add(out, nz(self.e - self.s, 0, 1) * 0.04, self.s, 1.0)
        add(out, sine(60, self.e - self.s, 0) * 0.04, self.s, 1.0)
        sting(out, self.t_wave + 0.4, 0.35)
        heartbeat(out, self.t_cam4, self.e, 110, 150, 0.6)
        sting(out, self.t_cam4 + 0.3, 0.6)


class Schreck(Sz):
    hard_in = True

    def view(self, t):
        dt = t - self.s
        if dt > 1.4:
            return np.zeros((VH, VW, 3), np.float32)
        k = min(1.0, dt / 0.25)
        arr = cs.pipo_face(t, k, open_=min(1.0, 0.4 + dt * 2))
        if dt < 0.3:
            arr = arr * np.array([1.4, 0.6, 0.6], np.float32)
        return arr

    def shake(self, t):
        return 3 if t - self.s < 0.9 else 0

    def cues(self, out):
        horn(self.s, out, 1.0)
        add(out, nz(1.0, 3), self.s, 0.9)
        add(out, sqw(110, 1.0, 0.5, 2.5), self.s, 0.35)
        add(out, sqw(117, 1.0, 0.5, 2.5), self.s, 0.3)
        add(out, sqw(233, 0.8, 0.3, 3), self.s, 0.25)
