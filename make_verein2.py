#!/usr/bin/env python3
"""Fußballverein-Serie – Tag 2: Der Name steht (FC Hausbuch) + 11 neue Spieler.

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx PIPER_SPEED=0.95 python3 make_verein2.py  ->  verein_tag2.mp4
Eigene Stimme: verein2/01.m4a ... (eine Aufnahme pro Zeile in LINES).
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import make_verein as mv
from make_verein import (BG, DARK, FI, GREEN, H, RED, SR, W, WHITE, YELLOW, Sc, add, ball, card, ease_back, jersey,
                         person, shield, step, text_c, tone)

VEREIN = "FC Hausbuch"
CLUB_COL = (30, 60, 160)

LINES = [
    ("hook", "Tag zwei. Wir haben einen Namen. Und eine Nachricht, mit der ich nicht gerechnet habe."),
    ("reveal", "Ihr habt entschieden. Unser Verein heißt ab heute: F C Hausbuch!"),
    ("kader", "Und jetzt haltet euch fest: Elf neue Spieler haben sich gemeldet. Wir haben eine komplette Mannschaft!"),
    ("plan", "Eigentlich war das erst für Tag zwanzig geplant. Wir sind viel schneller als gedacht."),
    ("farben", "Jetzt brauchen wir Vereinsfarben. Blau-Gelb oder Rot-Schwarz? Stimmt in den Kommentaren ab."),
    ("outro", "Folgt dem F C Hausbuch und werdet Mitglied. Morgen ist Tag drei."),
]
SUBS = {"F C Hausbuch": "FC Hausbuch"}


def confetti(d, t, t0, n=120, seed=1):
    rnd = random.Random(seed)
    dt = t - t0
    if dt < 0:
        return
    cols = [YELLOW, (255, 80, 80), (80, 160, 255), WHITE, (90, 220, 120)]
    for i in range(n):
        x0 = rnd.uniform(0, W)
        vy = rnd.uniform(300, 700)
        x = x0 + math.sin(dt * rnd.uniform(2, 5) + i) * 40
        y = -50 + vy * dt - rnd.uniform(0, 400)
        if 0 < y < H:
            a = dt * rnd.uniform(3, 8)
            s = rnd.uniform(10, 20)
            pts = [(x + math.cos(a + k * math.pi / 2) * s, y + math.sin(a + k * math.pi / 2) * s * 0.5) for k in range(4)]
            d.polygon(pts, fill=rnd.choice(cols))


class Hook(Sc):
    def frame(self, t):
        dt = t - self.s
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        k = ease_back(dt / 0.35)
        size = int(300 * (2.0 - k)) if dt < 0.35 else 300
        text_c(d, 420 - (size - 300) * 0.5, "TAG 2", FI(max(40, size)), YELLOW, 14)
        if dt > 0.4:
            text_c(d, 780, "Wir haben", FI(84), WHITE, 7)
            text_c(d, 885, "EINEN NAMEN!", FI(104), WHITE, 8)
        if dt > 1.0:
            k2 = ease_back((dt - 1.0) / 0.3)
            layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(layer).rounded_rectangle([230, 1050, 850, 1160], 30, fill=RED + (255,))
            img = Image.alpha_composite(img, layer)
            d = ImageDraw.Draw(img)
            text_c(d, 1066, "+ KRASSE NEWS", FI(int(66 * k2) + 1), WHITE, 0)
        return img

    def cues(self, out):
        add(out, tone(60, 0.5, 6), self.s + 0.3, 1.0)
        add(out, tone(80, 0.3, 10), self.s + 1.05, 0.8)


class Reveal(Sc):
    def __init__(self, *a):
        super().__init__(*a)
        s, e = self.seg
        self.t_rev = s + (e - s) * 0.62

    def frame(self, t):
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        text_c(d, 170, "UNSER NAME:", FI(96), YELLOW, 8)
        if t < self.t_rev:
            sh = int(math.sin(t * 40) * 6 * min(1, (t - self.s) / 2))
            shield(d, 540 + sh, 700, 260, (60, 60, 70), (150, 150, 150))
            text_c(d, 640, "???", FI(170), WHITE, 0)
        else:
            k = ease_back((t - self.t_rev) / 0.4)
            shield(d, 540, 700, 260 * k, CLUB_COL, YELLOW)
            if k > 0.6:
                text_c(d, 520, "FC", FI(140), WHITE, 0)
                f = FI(92)
                text_c(d, 690, "HAUSBUCH", f, YELLOW, 6, (10, 20, 60))
                ball(d, 540, 900, 50, t * 2)
            confetti(d, t, self.t_rev)
        return img

    def cues(self, out):
        L = int((self.t_rev - self.s) * SR)
        tt = np.arange(L) / SR
        roll = np.random.randn(L) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 16 * tt))) * (tt / tt[-1]) ** 1.5
        add(out, np.convolve(roll, np.ones(20) / 20, mode="same"), self.s, 0.6)
        for j, f in enumerate((523, 659, 784, 1047)):
            add(out, tone(f, 0.6, 4, "sq"), self.t_rev + j * 0.08, 0.15)
        L = int(2.5 * SR)
        tt = np.arange(L) / SR
        crowd = np.convolve(np.random.randn(L), np.ones(30) / 30, mode="same") * np.exp(-tt * 0.8) * 3
        add(out, crowd, self.t_rev, 0.5)


# 4-4-2 (Torwart unten)
FORMATION = [(540, 1240), (200, 1040), (420, 1080), (660, 1080), (880, 1040), (200, 800), (420, 840), (660, 840),
             (880, 800), (420, 590), (660, 590)]


class Kader(Sc):
    def frame(self, t):
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        s, e = self.seg
        t0 = s + (e - s) * 0.4
        span = (e - s) * 0.5
        n = int(np.clip((t - t0) / span * 11, 0, 11))
        if t > e - 0.3:
            n = 11
        img = card(img, [140, 150, 940, 400], 230)
        d = ImageDraw.Draw(img)
        text_c(d, 175, "KOMPLETT!" if n == 11 else "SPIELER", FI(70, "ExtraBold"), YELLOW if n == 11 else WHITE, 0)
        col = (90, 230, 120) if n == 11 else (YELLOW if n else RED)
        sh = random.randint(-5, 5) if 0 < n < 11 else 0
        text_c(d, 255, f"{n} / 11", FI(120), col, 0, x=540 + sh)
        for i in range(n):
            x, y = FORMATION[i]
            ti = t0 + i * span / 11
            k = ease_back((t - ti) / 0.25)
            h = 210 * k
            c = dict(body=CLUB_COL if i else (40, 160, 70), pants=WHITE, skin=[(230, 190, 160), (190, 140, 100),
                                                                                (140, 95, 70)][i % 3],
                     hair=(40, 30, 20), hairstyle=["short", "short", "long"][i % 3], shoes=(20, 20, 20))
            jump = abs(math.sin(t * 7 + i)) * 15 if n == 11 else 0
            person(d, x, y - jump, max(10, h), c, facing=0, mouth="smile")
            if k > 0.8:
                num = str(i + 1)
                f = FI(30)
                d.text((x - d.textlength(num, font=f) / 2, y - jump - h * 0.62), num, font=f, fill=WHITE)
        return img

    def cues(self, out):
        s, e = self.seg
        t0 = s + (e - s) * 0.4
        span = (e - s) * 0.5
        for i in range(11):
            add(out, tone(440 * 2 ** (i / 12), 0.15, 14), t0 + i * span / 11, 0.25)
        add(out, tone(1047, 0.8, 4) + tone(1319, 0.8, 4), t0 + span, 0.25)


class Plan(Sc):
    STEPS = [("Name", "Tag 2", True), ("11 Spieler", "Tag 20", True), ("Farben", "Tag 3", False),
             ("Logo", "Tag 5", False), ("Trikots", "Tag 10", False), ("Erstes Spiel", "bald?!", False)]

    def frame(self, t):
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        text_c(d, 170, "DER PLAN", FI(110), YELLOW, 9)
        for i, (lab, day, done) in enumerate(self.STEPS):
            y = 400 + i * 160
            ti = self.s + 0.2 + i * 0.25
            if t < ti:
                continue
            k = ease_back((t - ti) / 0.3)
            img = card(img, [120, y, 120 + 840 * k, y + 130], 225)
            d = ImageDraw.Draw(img)
            if k < 0.9:
                continue
            d.text((170, y + 28), lab, font=FI(64), fill=WHITE)
            if done:
                d.ellipse([820, y + 20, 910, y + 110], fill=(60, 200, 100))
                d.line([(843, y + 66), (860, y + 86), (890, y + 42)], fill=WHITE, width=12)
                if lab == "11 Spieler":
                    tw = d.textlength(day, font=FI(44, "Bold"))
                    d.text((790 - tw, y + 42), day, font=FI(44, "Bold"), fill=(170, 170, 170))
                    d.line([(790 - tw, y + 70), (790, y + 70)], fill=RED, width=6)
                    d.text((790 - tw - 170, y + 42), "Tag 2!", font=FI(44, "Bold"), fill=(90, 230, 120))
            else:
                tw = d.textlength(day, font=FI(44, "Bold"))
                d.text((900 - tw, y + 42), day, font=FI(44, "Bold"), fill=YELLOW)
        return img

    def cues(self, out):
        for i in range(len(self.STEPS)):
            add(out, step(0.15, 2) * np.linspace(1, 0, int(0.15 * SR)), self.s + 0.2 + i * 0.25, 0.3)


class Farben(Sc):
    def frame(self, t):
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        text_c(d, 170, "VEREINSFARBEN?", FI(96), YELLOW, 8)
        opts = [("BLAU-GELB", (30, 60, 160), YELLOW, "1"), ("ROT-SCHWARZ", (200, 30, 40), (20, 20, 20), "2")]
        for i, (name, c1, c2, nr) in enumerate(opts):
            x = 290 + i * 500
            ti = self.s + 0.3 + i * 0.4
            if t < ti:
                continue
            k = ease_back((t - ti) / 0.3)
            img = card(img, [x - 230, 380, x + 230, 1200], 225)
            d = ImageDraw.Draw(img)
            bob = math.sin(t * 3 + i) * 10
            jersey(d, x, 650 + bob, 190 * k, c1, nr)
            d.rectangle([x - 95 * k, 650 + bob - 114 * k, x + 95 * k, 650 + bob - 95 * k], fill=c2)
            f = FI(56)
            tw = d.textlength(name, font=f)
            d.text((x - tw / 2, 900), name, font=f, fill=WHITE)
            f2 = FI(48, "Bold")
            lab = f"Kommentiere „{nr}“"
            d.text((x - d.textlength(lab, font=f2) / 2, 1010), lab, font=f2, fill=YELLOW)
        text_c(d, 1260, "VS", FI(100), WHITE, 8)
        return img


class Outro(Sc):
    def frame(self, t):
        dt = t - self.s
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        shield(d, 540, 470, 190, CLUB_COL, YELLOW)
        text_c(d, 345, "FC", FI(100), WHITE, 0)
        text_c(d, 480, "HAUSBUCH", FI(66), YELLOW, 5, (10, 20, 60))
        text_c(d, 760, "WERDE MITGLIED", FI(96), WHITE, 8)
        pulse = 1 + 0.06 * math.sin(dt * 8)
        bw, bh = 520 * pulse, 140 * pulse
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle([540 - bw / 2, 1010 - bh / 2, 540 + bw / 2, 1010 + bh / 2], 40,
                                                fill=(254, 44, 85, 255))
        img = Image.alpha_composite(img, layer)
        d = ImageDraw.Draw(img)
        text_c(d, 1010 - 45 * pulse, "+ FOLGEN", FI(int(80 * pulse)), WHITE, 0)
        text_c(d, 1170, "Morgen: TAG 3", FI(64, "Bold"), WHITE, 6)
        return img


def main():
    mv.LINES = LINES
    mv.SCENES = dict(hook=Hook, reveal=Reveal, kader=Kader, plan=Plan, farben=Farben, outro=Outro)
    mv.OUT = "verein_tag2.mp4"
    mv.VOICE_DIR = "verein2"
    orig_wrap = mv.wrap

    def wrap_sub(d, text, f, maxw):
        for a, b in SUBS.items():
            text = text.replace(a, b)
        return orig_wrap(d, text, f, maxw)

    mv.wrap = wrap_sub
    mv.main()


if __name__ == "__main__":
    main()
