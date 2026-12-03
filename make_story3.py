#!/usr/bin/env python3
"""Story 3 (Horror): "In dieser Stadt haben alle nachts Angst" – Der Rufer.

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx python3 make_story3.py   ->  der_rufer.mp4
Eigene Aufnahmen (beliebiges Format): stimme3/01.m4a ... (eine Datei pro Zeile in STORY).
"""
import math
import os
import random
import shutil
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import make_story as ms
import make_story2 as s2
from make_story2 import (F, L_beam, L_blob, L_cone, Scene, add, lamp_bulbs, lamp_light, lit, newq, person,
                         resample, reverb, shade, step, street_bg, tone, wrap)
import make_video as base

W, H, FPS, SR = 1080, 1920, 30, 44100
OUT = "der_rufer.mp4"
F_HAND = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSansBoldOblique.ttf", 50)
F_HAND_T = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSansBoldOblique.ttf", 80)

# (Szene, Sprechtext, Stimme, Untertitel-Stil)
STORY = [
    ("stadt", "In dieser Stadt haben alle nachts Angst.", "erz", "normal"),
    ("kanal", "Denn unter den Straßen lebt etwas. Die Leute hier nennen es nur: den Rufer.", "erz", "normal"),
    ("kanal", "Er kann jede Stimme nachmachen. Die deiner Mutter. Deines Bruders. Deiner besten Freundin.", "erz", "normal"),
    ("regeln", "An jeder Laterne hängen deshalb drei Regeln.", "erz", "normal"),
    ("regeln", "Eins: Nach Mitternacht öffnest du keine Tür.", "erz", "normal"),
    ("regeln", "Zwei: Antworte niemandem, der deinen Namen ruft.", "erz", "normal"),
    ("regeln", "Drei: Wenn das Licht flackert, dreh dich nicht um.", "erz", "normal"),
    ("zimmer", "Tim war zwölf. In dieser Nacht war er allein. Seine Mutter hatte Nachtschicht im Krankenhaus.", "erz", "normal"),
    ("flur", "Um drei Uhr nachts klopfte es an der Wohnungstür.", "erz", "normal"),
    ("flur", "Tim? Schatz, mach auf. Ich hab meinen Schlüssel vergessen.", "mama", "mama"),
    ("spion", "Tim schaute durch den Türspion. Da stand seine Mutter. Sie lächelte. Aber sie blinzelte nicht.", "erz", "normal"),
    ("handy", "Er schrieb ihr: Mama, bist du vor der Tür? Die Antwort kam sofort.", "erz", "normal"),
    ("handy", "Nein, Schatz. Ich bin noch im Krankenhaus. Wieso?", "erz", "msg"),
    ("flur2", "Tim. Mach. Die Tür. Auf.", "falsch", "mama"),
    ("flur2", "Dann fing das Licht im Flur an zu flackern.", "erz", "normal"),
    ("monster", "Mach auf!", "monster", "scream"),
    ("morgen", "Tim hat die Tür nicht geöffnet. Am Morgen waren tiefe Kratzer im Holz. Von außen.", "erz", "normal"),
    ("fenster", "Seitdem hört er jede Nacht jemanden seinen Namen flüstern.", "erz", "normal"),
    ("fenster", "Tiiim.", "fluester", "whisper"),
    ("ende", "Und wenn heute Nacht jemand deinen Namen ruft: Antworte nicht.", "erz", "end"),
]

TIM = dict(body=(70, 75, 90), pants=(40, 45, 60), skin=(225, 185, 155), hair=(60, 40, 25), hairstyle="short",
           shoes=(200, 200, 200))
MAMA = dict(body=(140, 40, 45), pants=(40, 35, 45), skin=(228, 190, 165), hair=(70, 45, 30), hairstyle="long",
            shoes=(30, 25, 25))
NIGHT = (0.22, 0.27, 0.40)


# ------------------------------------------------------------------ Monster
def monster_face(size, t, open_=1.0, seed=3):
    """Großes Monster-Gesicht auf transparentem Bild (size x size)."""
    rnd = random.Random(seed)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size / 2
    sk = (168, 172, 160)
    # Haare hinten
    for k in range(40):
        x = c + rnd.uniform(-0.48, 0.48) * size
        d.line([(x, size * 0.02), (x + rnd.uniform(-40, 40), size * rnd.uniform(0.7, 1.0))],
               fill=(10, 10, 12, 255), width=rnd.randint(8, 22))
    # Kopf (lang gezogen)
    d.ellipse([c - size * 0.3, size * 0.05, c + size * 0.3, size * 0.98], fill=sk + (255,))
    # Wangenknochen-Schatten
    for sgn in (-1, 1):
        d.ellipse([c + sgn * size * 0.22 - size * 0.1, size * 0.38, c + sgn * size * 0.22 + size * 0.1, size * 0.66],
                  fill=shade(sk, 0.75) + (255,))
    # Augenhöhlen
    for sgn in (-1, 1):
        ex, ey = c + sgn * size * 0.13, size * 0.3
        d.ellipse([ex - size * 0.095, ey - size * 0.07, ex + size * 0.095, ey + size * 0.08], fill=(5, 5, 5, 255))
        g = 0.75 + 0.25 * math.sin(t * 13 + sgn)
        d.ellipse([ex - size * 0.018, ey - size * 0.012, ex + size * 0.018, ey + size * 0.024],
                  fill=(int(255 * g), int(255 * g), int(230 * g), 255))
    # Adern / Risse
    for _ in range(14):
        x, y = c + rnd.uniform(-0.25, 0.25) * size, rnd.uniform(0.1, 0.5) * size
        pts = [(x, y)]
        for _ in range(4):
            x += rnd.uniform(-25, 25)
            y += rnd.uniform(10, 35)
            pts.append((x, y))
        d.line(pts, fill=(90, 95, 90, 255), width=3)
    # Maul
    mw, mh = size * (0.17 + 0.07 * open_), size * (0.08 + 0.3 * open_)
    my = size * 0.5
    d.ellipse([c - mw, my, c + mw, my + mh], fill=(25, 5, 8, 255))
    d.ellipse([c - mw * 0.7, my + mh * 0.3, c + mw * 0.7, my + mh * 0.95], fill=(70, 10, 15, 255))
    n = 11
    for i in range(n):
        x0 = c - mw * 0.92 + i * (mw * 1.84 / n)
        ytop = my + mh * 0.08 + abs(i - n / 2) * mh * 0.018
        d.polygon([(x0, ytop), (x0 + mw * 0.17, ytop), (x0 + mw * 0.085, ytop + mh * 0.25)], fill=(225, 220, 190, 255))
        ybot = my + mh * 0.92 - abs(i - n / 2) * mh * 0.018
        d.polygon([(x0, ybot), (x0 + mw * 0.17, ybot), (x0 + mw * 0.085, ybot - mh * 0.22)], fill=(215, 210, 180, 255))
    return img


def monster_body(d, x, feet, h, t, reach=0.0):
    """Ganzer Körper: dürr, zu lange Arme, gebückt."""
    sk = (150, 155, 145)
    r = h * 0.07
    hx, hy = x + h * 0.08, feet - h + r * 2
    d.line([(x, feet - h * 0.45), (hx - h * 0.02, hy + r)], fill=shade(sk, 0.85), width=int(h * 0.07))
    for sgn in (-1, 1):
        d.line([(x, feet - h * 0.45), (x + sgn * h * 0.08, feet - h * 0.22), (x + sgn * h * 0.05, feet)],
               fill=shade(sk, 0.8), width=int(h * 0.035))
    for sgn in (-1, 1):
        ax = hx + sgn * h * 0.07
        ex = ax + sgn * h * 0.12 + reach * h * 0.25
        d.line([(ax, hy + r * 1.5), (ex, hy + h * 0.25), (ex + reach * h * 0.15, hy + h * 0.55)], fill=sk,
               width=int(h * 0.025))
        fx, fy = ex + reach * h * 0.15, hy + h * 0.55
        for k in range(4):
            d.line([(fx, fy), (fx + (k - 1.5) * h * 0.02, fy + h * 0.09)], fill=sk, width=max(2, int(h * 0.008)))
    d.ellipse([hx - r, hy - r * 1.3, hx + r, hy + r * 1.3], fill=sk)
    for sgn in (-1, 1):
        d.ellipse([hx + sgn * r * 0.4 - r * 0.25, hy - r * 0.3, hx + sgn * r * 0.4 + r * 0.25, hy + r * 0.15],
                  fill=(5, 5, 5))
        d.ellipse([hx + sgn * r * 0.4 - r * 0.07, hy - r * 0.12, hx + sgn * r * 0.4 + r * 0.07, hy + r * 0.0],
                  fill=(255, 255, 230))
    d.ellipse([hx - r * 0.45, hy + r * 0.35, hx + r * 0.45, hy + r * 1.1], fill=(20, 5, 5))


# ------------------------------------------------------------------ Szenen
class Stadt(Scene):
    cam = (1.0, 1.15, 0.5, 0.5, 0.5, 0.62)

    def frame(self, t):
        u = self.u(t)
        fr = base.CITY_NP + base.LIGHT * (0.0 if int(t * 7) % 9 == 0 and u > 0.5 else 1.0)
        nwin = len(base.WINDOWS)
        for k, (x0, y0, x1, y1) in enumerate(base.WINDOWS):
            if k / nwin < 0.3 + u * 0.7:
                fr[y0:y1, x0:x1] = (16, 16, 28)
        return Image.fromarray(fr.clip(0, 255).astype(np.uint8)).convert("RGBA")


class Kanal(Scene):
    cam = (1.0, 1.35, 0.5, 0.5, 0.6, 0.82)

    def __init__(self, *a):
        super().__init__(*a)
        self.bg, self.emis, _, self.lamps = street_bg(W, 71, 0.05, lamps=(820,))
        d = ImageDraw.Draw(self.bg)
        self.g = (540, 1700, 300, 95)
        cx, cy, rx, ry = self.g
        d.ellipse([cx - rx - 20, cy - ry - 10, cx + rx + 20, cy + ry + 10], fill=(70, 70, 75))
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(4, 4, 6))
        self.eyes_t = self.segs[1][0] + 0.3
        self.hand_t = self.segs[1][1] - 1.6

    def frame(self, t):
        img = self.bg.copy()
        e = self.emis.copy()
        ed = ImageDraw.Draw(e)
        on = [not (int(t * 11) % 13 in (0, 5))]
        q = newq(NIGHT)
        lamp_light(q, self.lamps, on)
        lamp_bulbs(ed, self.lamps, on)
        out = lit(img, q, e)
        d = ImageDraw.Draw(out)
        cx, cy, rx, ry = self.g
        if t > self.eyes_t:
            k = np.clip((t - self.eyes_t) / 0.6, 0, 1)
            blink = 0.0 if int((t - self.eyes_t) * 2) % 5 == 4 else 1.0
            for sgn in (-1, 1):
                ex = cx + sgn * 55 + math.sin(t) * 20
                d.ellipse([ex - 22, cy - 8 * blink, ex + 22, cy + 8 * blink], fill=(int(255 * k), int(255 * k), int(200 * k)))
        if t > self.hand_t:
            k = np.clip((t - self.hand_t) / 1.2, 0, 1)
            for i in range(4):
                bx = cx - 90 + i * 55
                L = 60 + 180 * k
                pts = [(bx, cy - 10)]
                for j in range(1, 6):
                    pts.append((bx + math.sin(j * 0.9 + t * 2 + i) * 15 * j * k, cy - 10 - L * j / 5))
                d.line(pts, fill=(160, 165, 150), width=16)
                d.ellipse([pts[-1][0] - 10, pts[-1][1] - 12, pts[-1][0] + 10, pts[-1][1] + 6], fill=(185, 175, 150))
        # Gitter
        for i in range(-5, 6):
            x = cx + i * rx / 6
            hh = ry * math.sqrt(max(0, 1 - (i / 6) ** 2))
            d.line([(x, cy - hh), (x, cy + hh)], fill=(55, 55, 60), width=16)
        d.line([(cx - rx, cy), (cx + rx, cy)], fill=(55, 55, 60), width=14)
        # Dampf
        st = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        for k in range(8):
            ph = (t * 0.35 + k / 8) % 1
            y = cy - ph * 700
            x = cx + math.sin(t + k * 2) * 120 * ph
            r = 60 + ph * 200
            sd.ellipse([x - r, y - r, x + r, y + r], fill=(200, 205, 215, int(55 * (1 - ph))))
        st = st.filter(ImageFilter.GaussianBlur(30))
        return Image.alpha_composite(out, st)


class Regeln(Scene):
    cam = (1.0, 1.1, 0.5, 0.5, 0.5, 0.5)

    def __init__(self, *a):
        super().__init__(*a)
        img = Image.new("RGB", (W, H), (30, 32, 40))
        d = ImageDraw.Draw(img)
        for y in range(0, H, 6):
            v = 26 + int(10 * math.sin(y / 90))
            d.rectangle([0, y, W, y + 6], fill=(v, v + 2, v + 10))
        d.rectangle([380, 0, 700, H], fill=(70, 74, 82))
        d.rectangle([380, 0, 420, H], fill=(95, 100, 110))
        rnd = random.Random(9)
        for _ in range(25):
            y = rnd.randint(0, H)
            d.line([(390 + rnd.randint(0, 280), y), (390 + rnd.randint(0, 280), y + rnd.randint(-40, 40))],
                   fill=(45, 45, 50), width=3)
        self.bg = img
        self.rule_t = [sg[0] for sg in self.segs]

    def frame(self, t):
        img = self.bg.copy()
        note = Image.new("RGBA", (760, 1000), (0, 0, 0, 0))
        nd = ImageDraw.Draw(note)
        nd.rectangle([0, 0, 760, 1000], fill=(232, 226, 205, 255))
        for y in range(120, 1000, 70):
            nd.line([(30, y), (730, y)], fill=(190, 200, 215, 255), width=2)
        nd.rectangle([270, -10, 490, 40], fill=(220, 220, 200, 200))
        nd.text((60, 30), "REGELN!!", font=F_HAND_T, fill=(140, 10, 10, 255))
        rules = ["1. Nach Mitternacht:", "   KEINE Tür öffnen.", "2. Wenn jemand deinen", "   Namen ruft: NICHT", "   antworten.",
                 "3. Wenn das Licht", "   flackert: NICHT", "   umdrehen."]
        groups = [(0, 2), (2, 5), (5, 8)]
        for gi, (a, b) in enumerate(groups):
            if t > self.rule_t[gi + 1] - 0.2:
                k = np.clip((t - self.rule_t[gi + 1] + 0.2) / 0.4, 0, 1)
                for li in range(a, b):
                    nd.text((50, 170 + li * 92), rules[li], font=F_HAND, fill=(20, 20, 30, int(255 * k)))
        for _ in range(3):
            pass
        nd.ellipse([520, 820, 700, 960], fill=(110, 60, 40, 60))
        note = note.rotate(-3, expand=True, resample=Image.BICUBIC)
        img.paste(note, (160, 760), note)
        q = newq((0.32, 0.34, 0.45))
        fl = 0.25 if (int(t * 12) % 11 in (0, 1) and t > self.rule_t[3]) else 1.0
        L_blob(q, 540, 500, 900, (255, 215, 150), 0.9 * fl)
        return lit(img, q)


class Zimmer(Scene):
    cam = (1.12, 1.0, 0.5, 0.5, 0.6, 0.5)

    def __init__(self, *a):
        super().__init__(*a)
        img = Image.new("RGB", (W, H), (60, 70, 105))
        d = ImageDraw.Draw(img)
        d.rectangle([600, 300, 1000, 850], fill=(210, 210, 215))
        d.rectangle([625, 325, 975, 825], fill=(20, 25, 55))
        d.line([(800, 325), (800, 825)], fill=(210, 210, 215), width=12)
        d.rectangle([80, 380, 330, 720], fill=(160, 60, 50))
        d.text((105, 500), "LEVEL\n  99", font=F(56), fill=(240, 220, 120))
        d.rectangle([0, 1500, W, H], fill=(85, 65, 50))
        d.rectangle([60, 1250, 820, 1620], fill=(55, 70, 120))
        d.rectangle([60, 1200, 300, 1300], fill=(230, 230, 235))
        d.rectangle([860, 1330, 1060, 1620], fill=(110, 80, 55))
        self.bg = img
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        for k in range(25):
            x, y = 640 + (k * 53) % 320, 560 + (k * 37) % 250
            ed.rectangle([x, y, x + 12, y + 16], fill=(255, 200, 110, 255))
        ed.ellipse([880, 360, 950, 430], fill=(230, 230, 240, 255))
        ed.rectangle([880, 1270, 1040, 1320], fill=(10, 10, 10, 255))
        ed.text((893, 1272), "00:13", font=F(38), fill=(255, 40, 40, 255))
        ed.polygon([(900, 1150), (1020, 1150), (990, 1060), (930, 1060)], fill=(255, 210, 140, 255))
        self.emis = e

    def frame(self, t):
        img = self.bg.copy()
        d = ImageDraw.Draw(img)
        x, feet, h = 440, 1560, 720
        r = h * 0.085
        hand = (x + 20, feet - h + r * 2 + h * 0.24)
        person(d, x, feet, h, TIM, facing=0, mouth="flat", arms={1: hand, -1: (x - 25, hand[1] + 10)},
               look=math.sin(t * 0.7) * 0.5)
        e = self.emis.copy()
        ed = ImageDraw.Draw(e)
        ed.rounded_rectangle([hand[0] - 26, hand[1] - 48, hand[0] + 22, hand[1] + 30], 6, fill=(150, 200, 255, 255))
        q = newq((0.3, 0.33, 0.5))
        L_blob(q, 960, 1110, 330, (255, 210, 140), 1.0)
        L_blob(q, hand[0], hand[1] - 80, 150, (150, 200, 255), 0.6)
        return lit(img, q, e)


class Flur(Scene):
    """Wohnungsflur von innen: Tür, Lichtspalt, Schatten von Füßen."""
    cam = (1.0, 1.15, 0.5, 0.5, 0.55, 0.6)
    flicker = False
    fingers = False

    def __init__(self, *a):
        super().__init__(*a)
        img = Image.new("RGB", (W, H), (95, 95, 88))
        d = ImageDraw.Draw(img)
        d.polygon([(0, 0), (200, 300), (200, 1600), (0, 1920)], fill=(80, 80, 75))
        d.polygon([(W, 0), (880, 300), (880, 1600), (W, 1920)], fill=(80, 80, 75))
        d.polygon([(0, 1920), (200, 1600), (880, 1600), (W, 1920)], fill=(90, 70, 55))
        d.rectangle([330, 480, 750, 1600], fill=(70, 70, 70))
        d.rectangle([350, 500, 730, 1592], fill=(130, 125, 118))
        d.ellipse([680, 1050, 715, 1085], fill=(180, 180, 175))
        d.ellipse([532, 760, 548, 776], fill=(20, 20, 20))
        d.rectangle([380, 1000, 700, 1006], fill=(110, 105, 100))
        for k in range(4):
            d.rectangle([700, 1110 + k * 6, 720, 1112 + k * 6], fill=(60, 60, 60))
        self.bg = img
        self.knocks = []
        if not self.flicker:
            s0 = self.segs[0][0]
            self.knocks = [s0 + 0.8 + i * 0.32 for i in range(3)] + [s0 + 2.6 + i * 0.32 for i in range(3)]

    def frame(self, t):
        img = self.bg.copy()
        sh = 0
        for k in self.knocks:
            if 0 <= t - k < 0.12:
                sh = 6
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        ed.rectangle([355 + sh, 1588, 725 + sh, 1600], fill=(255, 225, 170, 255))
        for fx in (480, 600):
            ox = math.sin(t * 0.8 + fx) * 6
            ed.rectangle([fx + ox - 40, 1586, fx + ox + 40, 1602], fill=(10, 10, 10, 255))
        if self.fingers:
            k = np.clip((t - self.s - 0.5) / 2.5, 0, 1)
            for i in range(5):
                bx = 420 + i * 60
                L = 220 * k * (0.7 + 0.3 * math.sin(i * 1.7))
                ed.line([(bx, 1600), (bx + math.sin(t * 3 + i) * 15, 1600 + L)], fill=(160, 165, 150, 255), width=14)
        d = ImageDraw.Draw(img)
        if sh:
            img = img.transform(img.size, Image.AFFINE, (1, 0, -sh, 0, 1, 0))
            d = ImageDraw.Draw(img)
        person(d, 230, 2080, 980, TIM, facing=0, back=True)
        amb = (0.35, 0.36, 0.42)
        on = 1.0
        if self.flicker and t > self.segs[1][0]:
            on = 0.15 if int(t * 14) % 5 in (0, 2) or random.random() < 0.15 else 1.0
        q = newq(tuple(v * (0.3 + 0.7 * on) for v in amb))
        L_blob(q, 540, 200, 500, (230, 235, 210), 0.9 * on)
        L_blob(q, 540, 1600, 200, (255, 225, 170), 0.5)
        out = lit(img, q, e)
        if on > 0.5:
            ImageDraw.Draw(out).rectangle([470, 150, 610, 175], fill=(250, 250, 235))
        return out


class Flur2(Flur):
    flicker = True
    fingers = True


def make_fisheye(n):
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    c = n / 2
    dx, dy = (xx - c) / c, (yy - c) / c
    r = np.sqrt(dx * dx + dy * dy)
    k = 1 + 0.45 * r * r
    sx = np.clip(c + dx / k * c, 0, n - 1).astype(np.int32)
    sy = np.clip(c + dy / k * c, 0, n - 1).astype(np.int32)
    return sy, sx, r


class Spion(Scene):
    """Blick durch den Türspion."""
    N = 960
    cam = (1.0, 1.0, 0.5, 0.5, 0.5, 0.5)
    monster = False

    def __init__(self, *a):
        super().__init__(*a)
        self.fy, self.fx, self.fr = make_fisheye(self.N)
        n = self.N
        img = Image.new("RGB", (n, n), (120, 115, 95))
        d = ImageDraw.Draw(img)
        d.polygon([(0, 0), (300, 250), (300, 700), (0, n)], fill=(100, 96, 80))
        d.polygon([(n, 0), (660, 250), (660, 700), (n, n)], fill=(100, 96, 80))
        d.polygon([(0, n), (300, 700), (660, 700), (n, n)], fill=(70, 60, 50))
        d.polygon([(0, 0), (300, 250), (660, 250), (n, 0)], fill=(140, 138, 120))
        d.rectangle([300, 250, 660, 700], fill=(110, 105, 88))
        d.rectangle([420, 330, 540, 700], fill=(70, 50, 35))
        self.bg = img

    def frame(self, t):
        n = self.N
        img = self.bg.copy()
        d = ImageDraw.Draw(img)
        if not self.monster:
            u = self.u(t)
            fig = Image.new("RGBA", (n, n), (0, 0, 0, 0))
            fd = ImageDraw.Draw(fig)
            person(fd, n / 2, n * 1.3, n * 1.0 * (1 + 0.12 * u), MAMA, facing=0, mouth="smile", eyes="wide")
            fig = fig.rotate(-6 * u * u, center=(n / 2, n * 0.42), resample=Image.BICUBIC)
            img.paste(fig, (0, 0), fig)
            amb = 0.75
        else:
            dt = t - self.s
            k = np.clip(dt / 0.25, 0, 1)
            size = int(n * (0.6 + 0.9 * k))
            face = monster_face(size, t, open_=min(1.0, 0.3 + dt * 2))
            img.paste(face, (int(n / 2 - size / 2 + random.randint(-15, 15)), int(n * 0.45 - size * 0.42)), face)
            amb = 0.75 if int(t * 15) % 3 else 0.3
        arr = np.asarray(img, np.float32)
        arr = arr[self.fy, self.fx]
        arr *= (np.clip(1.15 - self.fr ** 2 * 0.9, 0, 1) * amb)[..., None]
        arr *= np.array([0.9, 1.0, 0.85], np.float32)
        out = Image.new("RGB", (W, H), (0, 0, 0))
        view = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
        mask = Image.new("L", (n, n), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, n, n], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(10))
        out.paste(view, ((W - n) // 2, (H - n) // 2 + 80), mask)
        return out.convert("RGBA")


class Monster(Spion):
    monster = True


class Handy(Scene):
    cam = (1.0, 1.08, 0.5, 0.5, 0.5, 0.45)

    def __init__(self, *a):
        super().__init__(*a)
        hb = s2.Handy(self.s, self.e, self.segs)
        self.base_img = hb.bg
        self.bokeh = hb.bokeh
        self.t_sent = self.segs[0][0] + 0.8
        self.t_typing = self.segs[0][1] - 0.6
        self.t_reply = self.segs[1][0] - 0.1

    def frame(self, t):
        q = newq((0.3, 0.32, 0.45))
        L_blob(q, 540, 1100, 520, (170, 190, 255), 1.1)
        out = lit(self.base_img.copy(), q, self.bokeh)
        x0, y0, x1, y1 = 275, 590, 805, 1690
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        ed.rectangle([x0, y0, x1, y1], fill=(16, 18, 24, 255))
        ed.rectangle([x0, y0, x1, y0 + 130], fill=(32, 36, 46, 255))
        ed.ellipse([x0 + 30, y0 + 35, x0 + 100, y0 + 105], fill=(180, 90, 100, 255))
        ed.text((x0 + 120, y0 + 45), "Mama", font=F(40), fill=(255, 255, 255, 255))
        ed.text((x1 - 110, y0 + 20), "03:04", font=F(26), fill=(200, 200, 200, 255))

        def bubble(y, text, mine, k, tm):
            a = int(255 * np.clip(k * 5, 0, 1))
            f = F(30)
            lines = text.split("\n")
            wbox = max(ed.textlength(l, font=f) for l in lines) + 50
            hbox = len(lines) * 40 + 55
            bx = x1 - 25 - wbox if mine else x0 + 25
            ed.rounded_rectangle([bx, y, bx + wbox, y + hbox], 24,
                                 fill=((40, 120, 90) if mine else (50, 54, 66)) + (a,))
            ed.multiline_text((bx + 25, y + 15), text, font=f, fill=(255, 255, 255, a), spacing=10)
            ed.text((bx + wbox - 85, y + hbox - 34), tm, font=F(20, False), fill=(200, 200, 200, a))
            return y + hbox + 25

        y = y0 + 160
        y = bubble(y, "Bin um 6 zuhause.\nMach NIEMANDEM auf!", False, 1, "00:13")
        if t > self.t_sent:
            y = bubble(y, "Mama bist du\nvor der Tür??", True, t - self.t_sent, "03:04")
        if self.t_typing < t < self.t_reply:
            dots = "." * (1 + int(t * 4) % 3)
            y = bubble(y, "schreibt" + dots, False, 1, "")
        if t > self.t_reply:
            bubble(y, "Nein Schatz. Ich bin\nnoch im Krankenhaus.\nWieso?", False, t - self.t_reply, "03:04")
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).rounded_rectangle([x0, y0, x1, y1], 46, fill=255)
        scr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        scr.paste(e, (0, 0), mask)
        return Image.alpha_composite(out, scr)


class Morgen(Scene):
    cam = (1.0, 1.25, 0.5, 0.5, 0.5, 0.48)

    def __init__(self, *a):
        super().__init__(*a)
        img = Image.new("RGB", (W, H), (120, 118, 105))
        d = ImageDraw.Draw(img)
        d.rectangle([250, 300, 830, 1700], fill=(80, 80, 80))
        d.rectangle([275, 325, 805, 1700], fill=(140, 120, 95))
        d.ellipse([740, 1000, 780, 1040], fill=(190, 185, 170))
        d.ellipse([532, 650, 548, 666], fill=(20, 20, 20))
        d.rounded_rectangle([490, 520, 590, 590], 10, fill=(190, 160, 80))
        d.text((503, 524), "3B", font=F(52), fill=(60, 40, 20))
        d.rectangle([0, 1700, W, H], fill=(80, 70, 60))
        d.rectangle([330, 1720, 750, 1830], fill=(90, 50, 40))
        rnd = random.Random(4)
        self.scratch = []
        for g in range(4):
            bx, by = rnd.randint(320, 600), rnd.randint(500, 1100)
            for k in range(4):
                self.scratch.append(((bx + k * 30, by + k * 8), (bx + k * 30 + rnd.randint(60, 140), by + rnd.randint(400, 650))))
        self.bg = img

    def frame(self, t):
        u = self.u(t)
        img = self.bg.copy()
        d = ImageDraw.Draw(img)
        k = np.clip((u - 0.25) / 0.3, 0, 1)
        n = int(len(self.scratch) * k)
        for (a, b) in self.scratch[:n]:
            d.line([a, b], fill=(225, 205, 170), width=10)
            d.line([(a[0] + 4, a[1]), (b[0] + 4, b[1])], fill=(70, 50, 35), width=4)
        q = newq((0.62, 0.68, 0.8))
        L_blob(q, 900, 300, 700, (200, 215, 255), 0.4)
        return lit(img, q)


class Fenster(Scene):
    cam = (1.0, 1.12, 0.5, 0.62, 0.5, 0.4)

    def __init__(self, *a):
        super().__init__(*a)
        z = Zimmer(self.s, self.e, self.segs)
        self.bg, self.emis = z.bg, z.emis
        self.face_t = self.segs[0][0] + 1.0

    def frame(self, t):
        img = self.bg.copy()
        e = self.emis.copy()
        ed = ImageDraw.Draw(e)
        ed.rectangle([880, 1270, 1040, 1320], fill=(10, 10, 10, 255))
        ed.text((893, 1272), "03:00", font=F(38), fill=(255, 40, 40, 255))
        if t > self.face_t:
            k = np.clip((t - self.face_t) / 3.0, 0, 1)
            face = monster_face(360, t, open_=0.15 + 0.3 * k, seed=8)
            fy = int(825 - 300 * k)
            win = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            win.paste(face, (620, fy), face)
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).rectangle([625, 325, 975, 825], fill=255)
            cut = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            cut.paste(win, (0, 0), m)
            arr = np.asarray(cut).astype(np.float32)
            arr[..., :3] *= 0.6
            e = Image.alpha_composite(e, Image.fromarray(arr.astype(np.uint8)))
            ed = ImageDraw.Draw(e)
        ed.line([(800, 325), (800, 825)], fill=(70, 70, 80, 255), width=12)
        d = ImageDraw.Draw(img)
        person(d, 440, 1560, 720, TIM, facing=0, mouth="o", eyes="wide", look=0.6)
        q = newq((0.22, 0.25, 0.4))
        L_blob(q, 960, 1110, 330, (255, 210, 140), 0.6 if int(t * 9) % 7 else 0.1)
        return lit(img, q, e)


class Ende(Scene):
    cam = (1.0, 1.0, 0.5, 0.5, 0.5, 0.5)

    def frame(self, t):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        dt = t - self.s
        if dt > 1.5:
            f = monster_face(300, t, open_=0.05, seed=8)
            a = np.asarray(f).astype(np.float32)
            a[..., :3] *= 0.12 * min(1, (dt - 1.5) / 2)
            f = Image.fromarray(a.astype(np.uint8))
            img.paste(f, (390, 1250), f)
            d = ImageDraw.Draw(img)
            g = min(1, (dt - 1.5) / 2)
            for sgn in (-1, 1):
                ex, ey = 540 + sgn * 39, 1250 + 90
                d.ellipse([ex - 6, ey - 4, ex + 6, ey + 6], fill=(int(255 * g), int(255 * g), int(220 * g)))
        return img


SCENES = dict(stadt=Stadt, kanal=Kanal, regeln=Regeln, zimmer=Zimmer, flur=Flur, flur2=Flur2, spion=Spion,
              monster=Monster, handy=Handy, morgen=Morgen, fenster=Fenster, ende=Ende)

# ------------------------------------------------------------------ Stimmen


def speak_text(text, who):
    return {"Tim. Mach. Die Tür. Auf.": "Tim... Mach... die Tür... auf.", "Tiiim.": "Tiim."}.get(text, text)


def get_voices():
    os.makedirs("_tmp_voice", exist_ok=True)
    own = []
    for i in range(len(STORY)):
        p = None
        for ext in s2.AUDIO_EXT:
            if os.path.exists(f"stimme3/{i + 1:02d}{ext}"):
                p = f"stimme3/{i + 1:02d}{ext}"
                break
        own.append(p)
    lines = [s2.load_any(p) if p else None for p in own]
    used_own = any(own)
    if ms.tts_piper("Test", "_tmp_voice/t.wav"):
        for i, (_, text, who, _) in enumerate(STORY):
            if lines[i] is None:
                ms.tts_piper(speak_text(text, who), f"_tmp_voice/{i:02d}.wav")
                lines[i] = ("tts", ms.load_wav(f"_tmp_voice/{i:02d}.wav"))
    lines = [x if (x is None or isinstance(x, tuple)) else ("own", x) for x in lines]
    src = "eigene Aufnahmen + Piper" if used_own else ("Piper" if any(lines) else None)
    return lines, src


def varispeed(x, rate_fn):
    pos, p = [], 0.0
    while p < len(x) - 1:
        pos.append(p)
        p += rate_fn(p / SR)
    return np.interp(pos, np.arange(len(x)), x)


def voice_fx(item, who):
    if item is None:
        return None
    kind, x = item
    tt = lambda n: np.arange(n) / SR
    if who == "erz":
        x = resample(x, 0.9) if kind == "tts" else x
        x = reverb(x, 0.9)
    elif who == "mama":
        x = resample(x, 1.2) if kind == "tts" else x
        x = reverb(x, 0.8)
    elif who == "falsch":
        x = varispeed(x, lambda s: (1.2 if kind == "tts" else 1.0) * (1 - 0.35 * min(1, s / 2.5))
                      + 0.12 * math.sin(s * 9))
        x = reverb(x, 1.4)
    elif who == "monster":
        y = resample(x, 0.7)
        y = y * (0.6 + 0.4 * np.sin(2 * np.pi * 37 * tt(len(y))))
        hi = resample(x, 1.4)
        hi = np.concatenate([hi, np.zeros(len(y) - len(hi))]) if len(hi) < len(y) else hi[:len(y)]
        y = y + 0.4 * hi
        y = np.tanh(y / max(1e-6, np.abs(y).max()) * 4)
        x = reverb(y, 1.2)
    elif who == "fluester":
        y = resample(x, 0.8)
        env = np.convolve(np.abs(y), np.ones(600) / 600, mode="same")
        noise = np.random.randn(len(y))
        noise = noise - np.convolve(noise, np.ones(6) / 6, mode="same")
        y = 0.35 * y + env * noise * 6
        y = np.concatenate([y, y[::-1] * 0.0])
        x = reverb(y, 1.5)
    peak = {"monster": 1.0, "fluester": 0.7}.get(who, 0.85)
    return x / max(1e-6, np.abs(x).max()) * peak


# ------------------------------------------------------------------ Zeitplan + Rendern


def timeline(voices):
    segs, t, prev = [], 0.5, None
    for (scene, text, who, style), v in zip(STORY, voices):
        d = (len(v[1]) / SR * (1 / 0.9 if who == "erz" and v[0] == "tts" else 1) - 0.4) if v else max(1.4, len(text) / 15)
        if who == "falsch" and v:
            d = len(v[1]) / SR * 1.25
        if who == "monster" and v:
            d = len(v[1]) / SR / 0.7
        if prev is not None and scene != prev:
            t += 0.5
        if scene == "monster":
            t += 0.2
        if scene in ("ende",):
            t += 1.0
        segs.append([scene, t, t + d, text, who, style])
        t += d + 0.35
        prev = scene
    dur = t + 3.0
    names = []
    for sg in segs:
        if not names or names[-1] != sg[0]:
            names.append(sg[0])
    objs = []
    for i, n in enumerate(names):
        ss = [s for s in segs if s[0] == n]
        start = 0.0 if i == 0 else ss[0][1] - (0.05 if n == "monster" else 0.45)
        objs.append([n, start, [(s[1], s[2]) for s in ss]])
    out = []
    for i, (n, start, sg) in enumerate(objs):
        end = objs[i + 1][1] if i + 1 < len(objs) else dur
        out.append((n, SCENES[n](start, end, sg)))
    return segs, out, dur


F_SUB, F_SCREAM, F_END = F(58), F(110), F(64)


def draw_sub(img, text, style, alpha):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if style == "scream":
        text = text.upper()
    f = {"scream": F_SCREAM, "end": F_END}.get(style, F_SUB)
    lines = wrap(d, text, f, W - 130)
    lh = f.size + 18
    y0 = {"end": 760, "scream": 230}.get(style, 250)
    sx, sy = (random.randint(-14, 14), random.randint(-14, 14)) if style in ("scream", "whisper") else (0, 0)
    a = int(255 * alpha)
    col = {"normal": (235, 235, 235), "mama": (255, 170, 170), "msg": (140, 220, 255), "scream": (255, 30, 30),
           "whisper": (190, 200, 190), "end": (220, 20, 20)}[style]
    for i, line in enumerate(lines):
        tw = d.textlength(line, font=f)
        x, y = (W - tw) / 2 + sx, y0 + i * lh + sy
        d.text((x, y), line, font=f, fill=col + (a,), stroke_width=6, stroke_fill=(0, 0, 0, a))
    return Image.alpha_composite(img, layer)


GLITCH_SCENES = ("monster", "flur2", "fenster")


def render(t, segs, objs, dur):
    idx = max(i for i, (_, o) in enumerate(objs) if o.s <= t or i == 0)
    name, sc = objs[idx]
    img = s2.camera(sc.frame(t).convert("RGBA"), sc, t)
    if name == "monster":
        dt = t - sc.s
        z = 1 + 0.06 * math.sin(dt * 70) * max(0, 1 - dt)
        if z != 1:
            cw, ch = W / z, H / z
            img = img.crop((int((W - cw) / 2), int((H - ch) / 2), int((W + cw) / 2), int((H + ch) / 2))).resize((W, H))
    arr = np.asarray(img.convert("RGB"), np.float32)
    # Horror-Look: entsättigt, grünlich, starkes Korn
    g = arr.mean(axis=2, keepdims=True)
    arr = arr * 0.55 + g * 0.45
    arr *= np.array([0.92, 1.0, 0.9], np.float32)
    arr *= base.VIGNETTE ** 1.4
    grain = np.random.normal(0, 11, (H // 3, W // 3, 1)).astype(np.float32)
    arr += np.repeat(np.repeat(grain, 3, 0), 3, 1)[:H, :W]
    if name in GLITCH_SCENES and random.random() < (0.35 if name == "monster" else 0.06):
        for _ in range(random.randint(2, 6)):
            y = random.randint(0, H - 80)
            hgt = random.randint(10, 80)
            arr[y:y + hgt] = np.roll(arr[y:y + hgt], random.randint(-80, 80), axis=1)
            arr[y:y + hgt, :, 0] *= 1.4
    fade = 1.0
    if name != "monster":
        fade = min(1.0, (t - sc.s) / 0.4) if idx > 0 else min(1.0, t / 1.0)
    nxt = objs[idx + 1] if idx + 1 < len(objs) else None
    if nxt is None:
        fade = min(fade, (dur - t) / 1.0)
    elif nxt[0] != "monster":
        fade = min(fade, (sc.e - t) / 0.35)
    arr *= max(0.0, fade)
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
    if name == "monster" and t - sc.s < 0.3:
        img = Image.alpha_composite(img, Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - (t - sc.s) / 0.3)))))
    for _, s, e, text, who, style in segs:
        if s - 0.1 <= t <= e + 0.3:
            a = max(0.0, min(1.0, (t - s + 0.1) / 0.2, (e + 0.3 - t) / 0.2))
            img = draw_sub(img, text, style, a)
    return img.convert("RGB")


# ------------------------------------------------------------------ Ton


def build_audio(segs, objs, voices, dur, path):
    n = int(SR * dur)
    t = np.arange(n) / SR
    out = np.zeros(n)
    S = dict(objs)
    mon = S["monster"]
    # dissonanter Drone, der langsam anschwillt
    swell = np.clip(t / mon.s, 0, 1) ** 1.5
    env = np.clip(t / 3, 0, 1)
    for f, a in ((41.2, 0.2), (43.65, 0.16), (82.4, 0.06), (87.3, 0.05), (174.6, 0.015 + 0.03 * 0)):
        out += a * np.sin(2 * np.pi * f * t + 0.4 * np.sin(2 * np.pi * 0.07 * t)) * env * (0.6 + 0.6 * swell)
    hi = np.sin(2 * np.pi * 1244 * t) * 0.012 * swell * (0.5 + 0.5 * np.sin(2 * np.pi * 0.3 * t))
    out += hi
    wind = np.convolve(np.random.randn(n), np.ones(500) / 500, mode="same")
    out += wind * 0.8 * env
    # Knarzen zufällig
    rnd = random.Random(5)
    for _ in range(int(dur / 6)):
        at = rnd.uniform(3, dur - 3)
        L = int(0.6 * SR)
        tt = np.arange(L) / SR
        f = 70 + 40 * np.sin(2 * np.pi * 3 * tt)
        add(out, np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.hanning(L) * 0.1, at, 0.5)
    # Kanal: tropfen + Atmen
    ka = S["kanal"]
    for k in range(8):
        add(out, tone(1800 + k * 90, 0.15, 30), ka.s + 0.5 + k * (ka.e - ka.s) / 8, 0.15)
    for k in range(3):
        L = int(1.2 * SR)
        br = np.convolve(np.random.randn(L), np.ones(30) / 30, mode="same") * np.hanning(L)
        add(out, br, ka.segs[1][0] + k * 1.6, 0.9)
    # Klopfen
    fl = S["flur"]
    for k in fl.knocks:
        add(out, tone(75, 0.25, 18), k, 1.0)
        add(out, step(0.05, 3), k, 0.5)
    # Herzschlag ab Spion
    sp = S["spion"]
    bt = sp.s
    while bt < mon.s - 0.4:
        bpm = 70 + 80 * (bt - sp.s) / (mon.s - sp.s)
        add(out, tone(48, 0.12, 30), bt, 0.7)
        add(out, tone(48, 0.12, 30), bt + 0.15, 0.45)
        bt += 60 / bpm
    # Handy
    hd = S["handy"]
    add(out, tone(1500, 0.15, 20), hd.t_sent, 0.3)
    add(out, tone(988, 0.35, 10) + tone(1319, 0.35, 10), hd.t_reply, 0.35)
    # Flackern: Brummen
    f2 = S["flur2"]
    m = (t > f2.segs[1][0]) & (t < mon.s)
    out[m] += 0.05 * np.sign(np.sin(2 * np.pi * 50 * t[m])) * (np.random.rand(m.sum()) > 0.3)
    # Kratzen unter der Tür
    for k in range(6):
        L = int(0.4 * SR)
        sc = np.random.randn(L) * np.hanning(L) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 30 * np.arange(L) / SR)))
        add(out, sc, f2.s + 0.6 + k * 0.5, 0.12)
    # Stille vor Jumpscare
    m = (t > mon.s - 0.7) & (t < mon.s)
    out[m] *= 0.03
    # Jumpscare
    L = int(2.0 * SR)
    tt = np.arange(L) / SR
    sting = sum(np.sin(2 * np.pi * f * tt * (1 + 0.08 * tt)) for f in (233, 247, 349, 370, 494, 523, 740)) / 7
    sting = sting + 0.8 * np.random.randn(L)
    sting += 0.8 * np.sin(2 * np.pi * 35 * tt)
    add(out, np.tanh(sting * 2) * np.exp(-tt * 1.6), mon.s, 0.9)
    # Morgen: Kratzspuren-Geräusch
    mo = S["morgen"]
    for k in range(4):
        L = int(0.7 * SR)
        sc = np.random.randn(L) * np.linspace(1, 0.2, L)
        sc = sc - np.convolve(sc, np.ones(4) / 4, mode="same")
        add(out, sc, mo.s + (0.25 + k * 0.08) * (mo.e - mo.s), 0.25)
    # Ende: tiefer Schlag
    en = S["ende"]
    add(out, tone(38, 2.5, 1.5), en.s + 1.5, 1.2)

    out *= 0.5
    for (_, s, _, _, who, _), v in zip(segs, voices):
        x = voice_fx(v, who)
        if x is not None:
            add(out, x, s, 1.0)
    out *= np.clip((dur - t) / 1.0, 0, 1)
    out = np.tanh(out * 1.15) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def main():
    random.seed(3)
    np.random.seed(3)
    voices, src = get_voices()
    print("Stimme:", src or "keine (nur Untertitel)")
    segs, objs, dur = timeline(voices)
    print(f"Länge: {dur:.1f} s")
    build_audio(segs, objs, voices, dur, "_story3_audio.wav")
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "_story3_audio.wav",
           "-c:v", "libx264", "-preset", "medium", "-crf", "30", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nf = int(dur * FPS)
    for i in range(nf):
        p.stdin.write(render(i / FPS, segs, objs, dur).tobytes())
        if i % 150 == 0:
            print(f"Frame {i}/{nf}", flush=True)
    p.stdin.close()
    p.wait()
    os.remove("_story3_audio.wav")
    shutil.rmtree("_tmp_voice", ignore_errors=True)
    print("Fertig:", OUT)


if __name__ == "__main__":
    main()
