#!/usr/bin/env python3
"""Fußballverein-Serie – Tag 3: Blau-Gelb gewinnt, 25 Mitglieder, erstes Spiel gegen FC Jacke.

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx PIPER_SPEED=0.95 python3 make_verein3.py  ->  verein_tag3.mp4
Eigene Stimme: verein3/01.m4a ... (eine Aufnahme pro Zeile in LINES).
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import make_verein as mv
import make_verein2 as m2
from make_verein import (BG, FI, H, RED, SR, W, WHITE, YELLOW, Sc, add, ball, card, ease_back, jersey, person,
                         shield, step, text_c, tone)

BLAU = (30, 60, 160)
GEGNER = "FC Jacke"
G_COL, G_COL2 = (200, 40, 40), WHITE  # Farben des Gegners (anpassen, falls anders)
MITGLIEDER = 25

LINES = [
    ("hook", "Tag drei. Heute spielen wir unser allererstes Spiel."),
    ("farben", "Aber zuerst: Ihr habt abgestimmt. Unsere Vereinsfarben sind Blau-Gelb!"),
    ("fans", "Und wir haben schon fünfundzwanzig Mitglieder. Danke an jeden Einzelnen von euch!"),
    ("vs", "Und jetzt wird es ernst. Unser erster Gegner: der F C Jacke."),
    ("anpfiff", "Anpfiff! Elf gegen elf. Das erste Spiel in der Geschichte des F C Hausbuch."),
    ("cliff", "Wie ist es ausgegangen? Tippt das Ergebnis in die Kommentare. Die Auflösung gibt es an Tag vier."),
]


class Hook(Sc):
    def frame(self, t):
        dt = t - self.s
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        k = ease_back(dt / 0.35)
        size = int(300 * (2.0 - k)) if dt < 0.35 else 300
        text_c(d, 380 - (size - 300) * 0.5, "TAG 3", FI(size), YELLOW, 14)
        if dt > 0.4:
            text_c(d, 740, "UNSER ERSTES", FI(100), WHITE, 8)
            text_c(d, 860, "SPIEL!", FI(170), WHITE, 10)
        if dt > 0.9:
            k2 = ease_back((dt - 0.9) / 0.3)
            layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(layer).rounded_rectangle([200, 1100, 880, 1210], 30, fill=RED + (255,))
            img = Image.alpha_composite(img, layer)
            d = ImageDraw.Draw(img)
            text_c(d, 1115, f"VS {GEGNER.upper()}", FI(66 * k2), WHITE, 0)
        ball(d, -100 + dt * 700, 1320 - abs(math.sin(dt * 5)) * 100, 60, dt * 8)
        return img

    def cues(self, out):
        add(out, tone(60, 0.5, 6), self.s + 0.3, 1.0)
        add(out, tone(80, 0.3, 10), self.s + 0.95, 0.8)


class Farben(Sc):
    def frame(self, t):
        dt = t - self.s
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        text_c(d, 170, "IHR HABT GEWÄHLT:", FI(86), WHITE, 8)
        k = ease_back(dt / 0.5)
        bob = math.sin(t * 3) * 10
        jersey(d, 540, 700 + bob, 330 * k, BLAU, "1")
        d.rectangle([540 - 165 * k, 700 + bob - 198 * k, 540 + 165 * k, 700 + bob - 165 * k], fill=YELLOW)
        if k > 0.9:
            text_c(d, 990, "BLAU-GELB", FI(140), YELLOW, 10, BLAU)
            text_c(d, 1170, "GEWINNT!", FI(90), WHITE, 8)
        m2.confetti(d, t, self.s + 0.4, seed=3)
        return img

    def cues(self, out):
        for j, f in enumerate((523, 659, 784, 1047)):
            add(out, tone(f, 0.6, 4, "sq"), self.s + 0.4 + j * 0.08, 0.15)


class Fans(Sc):
    def frame(self, t):
        u = self.u(t)
        img = Image.new("RGB", (W, H), (25, 30, 45)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for r in range(5):
            y = 760 + r * 140
            d.rectangle([0, y + 85, W, y + 140], fill=(50, 55, 75))
        seats = [(95 + c * 128 + (r % 2) * 40, 760 + r * 140 + 85) for r in range(5) for c in range(8)][:MITGLIEDER]
        n = int(MITGLIEDER * min(1, max(0, (u - 0.1) / 0.55)))
        for i, (x, y) in enumerate(seats[:n]):
            c = dict(body=BLAU if i % 2 else YELLOW, skin=[(230, 190, 160), (190, 140, 100), (140, 95, 70)][i % 3],
                     hair=(40, 30, 20), pants=(30, 30, 40), hairstyle=["short", "long", "bun"][i % 3])
            jump = abs(math.sin(t * 6 + i)) * 12 if n == MITGLIEDER else 0
            person(d, x, y - jump, 140, c, facing=0, mouth="o" if n == MITGLIEDER else "smile",
                   arms={-1: (x - 28, y - 130 - jump), 1: (x + 28, y - 130 - jump)} if n == MITGLIEDER else None)
        img = card(img, [140, 160, 940, 640], 235)
        d = ImageDraw.Draw(img)
        text_c(d, 190, "MITGLIEDER", FI(76, "ExtraBold"), WHITE, 0)
        text_c(d, 280, str(n), FI(230), YELLOW, 0)
        # Fortschritt bis 50
        d.rounded_rectangle([200, 560, 880, 600], 20, fill=(60, 60, 70))
        d.rounded_rectangle([200, 560, 200 + 680 * n / 50, 600], 20, fill=YELLOW)
        d.text((200, 500), "Nächstes Ziel: 50", font=FI(40, "Bold"), fill=(200, 200, 200))
        return img

    def cues(self, out):
        L = int((self.e - self.s) * SR)
        tt = np.arange(L) / SR
        crowd = np.convolve(np.random.randn(L), np.ones(30) / 30, mode="same")
        add(out, crowd * np.clip((tt - 0.3) / (L / SR * 0.6), 0, 1) ** 1.5 * 3, self.s, 0.5)


class VS(Sc):
    def frame(self, t):
        dt = t - self.s
        img = Image.new("RGB", (W, H), (15, 18, 30)).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.polygon([(0, 0), (W, 0), (W, 640), (0, 1000)], fill=(25, 45, 110))
        d.polygon([(0, 1000), (W, 640), (W, H), (0, H)], fill=(110, 25, 30))
        text_c(d, 130, "MATCHDAY", FI(110), YELLOW, 8)
        k1 = ease_back(dt / 0.4)
        x1 = -300 + (300 + 300) * k1
        shield(d, x1, 500, 170, BLAU, YELLOW)
        text_c(d, 390, "FC", FI(84), WHITE, 0, x=x1)
        text_c(d, 500, "HAUSBUCH", FI(48), YELLOW, 4, (10, 20, 60), x=x1)
        k2 = ease_back((dt - 0.5) / 0.4)
        x2 = W + 300 - (300 + 300) * k2
        shield(d, x2, 1120, 170, G_COL, G_COL2)
        text_c(d, 1010, "FC", FI(84), WHITE, 0, x=x2)
        text_c(d, 1120, GEGNER.split()[-1].upper(), FI(60), WHITE, 4, (60, 0, 0), x=x2)
        if dt > 0.9:
            k3 = ease_back((dt - 0.9) / 0.3)
            text_c(d, 700, "VS", FI(200 * k3), WHITE, 12)
        return img

    def cues(self, out):
        add(out, np.random.randn(int(0.3 * SR)) * np.linspace(0, 1, int(0.3 * SR)) ** 2, self.s, 0.3)
        add(out, np.random.randn(int(0.3 * SR)) * np.linspace(0, 1, int(0.3 * SR)) ** 2, self.s + 0.5, 0.3)
        add(out, tone(45, 1.2, 3), self.s + 0.95, 1.3)
        add(out, step(0.4, 2) * np.linspace(1, 0, int(0.4 * SR)), self.s + 0.95, 0.4)


def tactic_pitch():
    img = Image.new("RGB", (W, H), (34, 139, 64))
    d = ImageDraw.Draw(img)
    for i in range(0, H, 160):
        if (i // 160) % 2:
            d.rectangle([0, i, W, i + 160], fill=(30, 125, 58))
    c = (235, 245, 235)
    d.rectangle([60, 330, W - 60, 1380], outline=c, width=7)
    d.line([(60, 855), (W - 60, 855)], fill=c, width=7)
    d.ellipse([540 - 120, 855 - 120, 540 + 120, 855 + 120], outline=c, width=7)
    d.rectangle([340, 330, 740, 500], outline=c, width=7)
    d.rectangle([340, 1210, 740, 1380], outline=c, width=7)
    d.rectangle([450, 310, 630, 330], fill=WHITE)
    d.rectangle([450, 1380, 630, 1400], fill=WHITE)
    return img


TPITCH = tactic_pitch()
POS = [(540, 1340), (200, 1200), (420, 1230), (660, 1230), (880, 1200), (200, 1040), (420, 1070), (660, 1070),
       (880, 1040), (420, 930), (660, 930)]


class Anpfiff(Sc):
    def __init__(self, *a):
        super().__init__(*a)
        self.t_pfiff = self.seg[0] + 0.4

    def frame(self, t):
        img = TPITCH.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        dt = max(0.0, t - self.t_pfiff)
        live = t > self.t_pfiff
        for team, col, num_col, flip in ((0, BLAU, YELLOW, False), (1, G_COL, G_COL2, True)):
            for i, (x, y) in enumerate(POS):
                if flip:
                    x, y = W - x, 1710 - y
                if live:
                    x += math.sin(dt * 1.3 + i * 1.7 + team) * 50
                    y += math.cos(dt * 1.1 + i * 2.3 + team) * 35 + (-1 if team == 0 else 1) * min(dt, 3) * 20
                d.ellipse([x - 32, y - 32, x + 32, y + 32], fill=col, outline=num_col, width=5)
                f = FI(30)
                d.text((x - d.textlength(str(i + 1), font=f) / 2, y - 18), str(i + 1), font=f, fill=num_col)
        # Ball läuft zwischen blauen Spielern hin und her
        if live:
            path = [(540, 855), (420, 930), (660, 1070), (880, 1040), (660, 930), (540, 700), (420, 600)]
            seg_len = 1.0
            k = dt / seg_len
            i = int(k) % (len(path) - 1)
            f = k - int(k)
            bx = path[i][0] + (path[i + 1][0] - path[i][0]) * f
            by = path[i][1] + (path[i + 1][1] - path[i][1]) * f
        else:
            bx, by = 540, 855
        ball(d, bx, by, 24, t * 8)
        # Anzeigetafel
        img = card(img, [90, 140, 990, 300], 245, (10, 10, 14))
        d = ImageDraw.Draw(img)
        shield(d, 170, 220, 42, BLAU, YELLOW)
        shield(d, 910, 220, 42, G_COL, G_COL2)
        d.text((240, 180), "HAU", font=FI(64), fill=WHITE)
        d.text((W - 240 - d.textlength("JAC", font=FI(64)), 180), "JAC", font=FI(64), fill=WHITE)
        text_c(d, 170, "0 : 0", FI(84), YELLOW, 0)
        secs = int(dt * 40)
        clock = f"{secs // 60:02d}:{secs % 60:02d}"
        img = card(img, [430, 300, 650, 360], 245, (200, 30, 40))
        d = ImageDraw.Draw(img)
        text_c(d, 302, clock, FI(44), WHITE, 0)
        if self.t_pfiff < t < self.t_pfiff + 1.2:
            k = ease_back((t - self.t_pfiff) / 0.3)
            text_c(d, 760, "ANPFIFF!", FI(150 * k), YELLOW, 10)
        return img

    def cues(self, out):
        L = int(1.0 * SR)
        tt = np.arange(L) / SR
        whistle = np.sin(2 * np.pi * (3000 + 150 * np.sin(2 * np.pi * 30 * tt)) * tt) * np.clip(1 - tt, 0, 1) ** 0.5
        add(out, whistle * np.hanning(L) ** 0.3, self.t_pfiff, 0.35)
        L = int((self.e - self.t_pfiff) * SR)
        crowd = np.convolve(np.random.randn(L), np.ones(30) / 30, mode="same") * 2
        add(out, crowd, self.t_pfiff, 0.45)
        k = self.t_pfiff + 1.0
        while k < self.e:
            add(out, tone(180, 0.06, 40) + np.random.randn(int(0.06 * SR)) * 0.2, k, 0.4)
            k += 1.0


class Cliff(Sc):
    def frame(self, t):
        dt = t - self.s
        img = TPITCH.copy().convert("RGBA")
        img = Image.blend(img, Image.new("RGBA", (W, H), (0, 0, 0, 255)), 0.6)
        d = ImageDraw.Draw(img)
        text_c(d, 200, "ENDSTAND?", FI(120), YELLOW, 10)
        img = card(img, [90, 450, 990, 800], 245, (10, 10, 14))
        d = ImageDraw.Draw(img)
        shield(d, 210, 625, 90, BLAU, YELLOW)
        shield(d, 870, 625, 90, G_COL, G_COL2)
        sh = random.randint(-6, 6) if int(dt * 4) % 2 else 0
        text_c(d, 545, "? : ?", FI(170), WHITE, 0, x=540 + sh)
        text_c(d, 880, "Dein Tipp", FI(90), WHITE, 8)
        text_c(d, 990, "→ Kommentare", FI(90), YELLOW, 8)
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle([240, 1160, 840, 1290], 40, fill=(254, 44, 85, 255))
        img = Image.alpha_composite(img, layer)
        d = ImageDraw.Draw(img)
        text_c(d, 1185, "Auflösung: TAG 4", FI(64), WHITE, 0)
        return img

    def cues(self, out):
        add(out, tone(40, 1.5, 2), self.s + 0.2, 1.0)


def main():
    mv.LINES = LINES
    mv.SCENES = dict(hook=Hook, farben=Farben, fans=Fans, vs=VS, anpfiff=Anpfiff, cliff=Cliff)
    mv.OUT = "verein_tag3.mp4"
    mv.VOICE_DIR = "verein3"
    orig_wrap = mv.wrap

    def wrap_sub(d, text, f, maxw):
        text = text.replace("F C ", "FC ").replace("fünfundzwanzig", "25")
        return orig_wrap(d, text, f, maxw)

    mv.wrap = wrap_sub
    mv.main()


if __name__ == "__main__":
    main()
