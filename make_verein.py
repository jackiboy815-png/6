#!/usr/bin/env python3
"""Fußballverein-Serie – Tag 1: "Ich gründe einen Fußballverein" (0 Follower).

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx PIPER_SPEED=0.95 python3 make_verein.py  ->  verein_tag1.mp4
Eigene Stimme: verein/01.m4a ... (eine Aufnahme pro Zeile in LINES, beliebiges Format).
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
from make_story2 import add, person, resample, step, tone, wrap

W, H, FPS, SR = 1080, 1920, 30, 44100
OUT = "verein_tag1.mp4"
VOICE_DIR = "verein"
FD = "/usr/share/fonts/opentype/inter/"


def FI(size, w="Black", italic=False):
    return ImageFont.truetype(FD + f"InterDisplay-{w}{'Italic' if italic else ''}.otf", max(1, int(size)))


GREEN, DARK, YELLOW, WHITE, RED = (34, 139, 64), (12, 30, 20), (255, 214, 0), (255, 255, 255), (235, 50, 50)
ICH = dict(body=(240, 240, 240), pants=(20, 20, 30), skin=(225, 185, 150), hair=(60, 40, 25), hairstyle="short",
           shoes=(250, 200, 0))

# (Szene, Sprechtext)
LINES = [
    ("hook", "Tag eins. Ich gründe meinen eigenen Fußballverein. Von null."),
    ("stats", "Ich habe null Follower. Null Spieler. Null Euro. Und genau einen Ball."),
    ("plan", "Mein Plan: Jeden Tag ein Video. Erst ein Name, dann ein Logo, Trikots, elf Spieler. Und irgendwann unser erstes echtes Spiel."),
    ("fans", "Und das Beste: Jeder Follower wird Vereinsmitglied. Ihr entscheidet alles mit."),
    ("name", "Als erstes brauchen wir einen Namen. Schreibt eure Ideen in die Kommentare. Der beste Name gewinnt."),
    ("outro", "Folg mir und werde Mitglied Nummer eins. Morgen ist Tag zwei."),
]


# ------------------------------------------------------------------ Grafik-Helfer
def pitch_bg():
    img = Image.new("RGB", (W, H), GREEN)
    d = ImageDraw.Draw(img)
    for i in range(0, H, 160):
        if (i // 160) % 2:
            d.rectangle([0, i, W, i + 160], fill=(30, 125, 58))
    lw = 8
    d.rectangle([60, 80, W - 60, H - 80], outline=(235, 245, 235), width=lw)
    d.line([(60, H // 2), (W - 60, H // 2)], fill=(235, 245, 235), width=lw)
    d.ellipse([W // 2 - 180, H // 2 - 180, W // 2 + 180, H // 2 + 180], outline=(235, 245, 235), width=lw)
    d.rectangle([W // 2 - 260, 80, W // 2 + 260, 380], outline=(235, 245, 235), width=lw)
    d.rectangle([W // 2 - 260, H - 380, W // 2 + 260, H - 80], outline=(235, 245, 235), width=lw)
    arr = np.asarray(img, np.float32) * 0.55
    return Image.fromarray(arr.astype(np.uint8))


BG = pitch_bg()


def ball(d, cx, cy, r, rot=0.0):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=(20, 20, 20), width=max(2, int(r * 0.06)))
    pts = [(cx + math.cos(rot + k * 2 * math.pi / 5) * r * 0.35, cy + math.sin(rot + k * 2 * math.pi / 5) * r * 0.35)
           for k in range(5)]
    d.polygon(pts, fill=(20, 20, 20))
    for k in range(5):
        a = rot + k * 2 * math.pi / 5
        x, y = cx + math.cos(a) * r * 0.85, cy + math.sin(a) * r * 0.85
        d.line([pts[k], (x, y)], fill=(20, 20, 20), width=max(2, int(r * 0.05)))
        d.ellipse([x - r * 0.18, y - r * 0.18, x + r * 0.18, y + r * 0.18], fill=(20, 20, 20))


def text_c(d, y, txt, f, fill=WHITE, stroke=8, sfill=(0, 0, 0), x=None):
    tw = d.textlength(txt, font=f)
    d.text(((W - tw) / 2 if x is None else x - tw / 2, y), txt, font=f, fill=fill, stroke_width=stroke,
           stroke_fill=sfill)


def ease_back(u):
    u = min(1.0, max(0.0, u))
    c = 1.70158
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def card(img, box, alpha=230, col=(10, 25, 15)):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(box, 36, fill=col + (alpha,), outline=(255, 255, 255, 60), width=3)
    return Image.alpha_composite(img, layer)


def shield(d, cx, cy, s, col=(30, 60, 160), col2=YELLOW):
    pts = [(cx - s, cy - s * 1.1), (cx + s, cy - s * 1.1), (cx + s, cy + s * 0.2), (cx, cy + s * 1.25),
           (cx - s, cy + s * 0.2)]
    d.polygon(pts, fill=col2)
    s2_ = s * 0.86
    pts2 = [(cx - s2_, cy - s2_ * 1.1), (cx + s2_, cy - s2_ * 1.1), (cx + s2_, cy + s2_ * 0.2), (cx, cy + s2_ * 1.25),
            (cx - s2_, cy + s2_ * 0.2)]
    d.polygon(pts2, fill=col)


def jersey(d, cx, cy, s, col=(30, 60, 160), num="1"):
    d.polygon([(cx - s * 0.5, cy - s * 0.6), (cx - s * 0.95, cy - s * 0.3), (cx - s * 0.75, cy),
               (cx - s * 0.5, cy - s * 0.15), (cx - s * 0.5, cy + s * 0.7), (cx + s * 0.5, cy + s * 0.7),
               (cx + s * 0.5, cy - s * 0.15), (cx + s * 0.75, cy), (cx + s * 0.95, cy - s * 0.3),
               (cx + s * 0.5, cy - s * 0.6), (cx + s * 0.2, cy - s * 0.6), (cx, cy - s * 0.45),
               (cx - s * 0.2, cy - s * 0.6)], fill=col)
    f = FI(int(s * 0.6))
    tw = d.textlength(num, font=f)
    d.text((cx - tw / 2, cy - s * 0.3), num, font=f, fill=WHITE)


# ------------------------------------------------------------------ Szenen
class Sc:
    def __init__(self, s, e, seg):
        self.s, self.e, self.seg = s, e, seg

    def u(self, t):
        return (t - self.s) / max(0.01, self.e - self.s)

    def cues(self, out):
        pass


class Hook(Sc):
    def frame(self, t):
        dt = t - self.s
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        k = ease_back(dt / 0.35)
        size = int(300 * (2.0 - k) if dt < 0.35 else 300)
        f = FI(max(40, size))
        text_c(d, 420 - (size - 300) * 0.5, "TAG 1", f, YELLOW, 14)
        if dt > 0.4:
            text_c(d, 760, "Ich gründe einen", FI(78), WHITE, 7)
            text_c(d, 860, "FUSSBALLVEREIN", FI(96), WHITE, 8)
        if dt > 0.9:
            k2 = ease_back((dt - 0.9) / 0.3)
            f3 = FI(int(70 * k2) + 1)
            layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer)
            ld.rounded_rectangle([290, 1010, 790, 1120], 30, fill=RED + (255,))
            img = Image.alpha_composite(img, layer)
            d = ImageDraw.Draw(img)
            text_c(d, 1025, "VON NULL", f3, WHITE, 0)
        bx = -100 + dt * 700
        ball(d, bx, 1300 - abs(math.sin(dt * 5)) * 120, 70, dt * 8)
        return img

    def cues(self, out):
        add(out, tone(60, 0.5, 6) + step(0.5, 3)[:int(0.5 * SR)] * 0.3, self.s + 0.3, 1.0)
        add(out, tone(80, 0.3, 10), self.s + 0.95, 0.8)


class Stats(Sc):
    def frame(self, t):
        u = self.u(t)
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        text_c(d, 200, "MEIN START:", FI(90), YELLOW, 8)
        rows = [("Follower", "0"), ("Spieler", "0"), ("Budget", "0 €"), ("Bälle", "1")]
        for i, (lab, val) in enumerate(rows):
            ti = self.s + 0.3 + i * (self.e - self.s - 1.0) / 4
            if t < ti:
                continue
            k = ease_back((t - ti) / 0.3)
            x0 = W + 50 - (W - 90) * k
            y = 420 + i * 230
            img = card(img, [x0, y, x0 + 900, y + 190])
            d = ImageDraw.Draw(img)
            if lab == "Follower":
                d.ellipse([x0 + 50, y + 40, x0 + 110, y + 100], fill=WHITE)
                d.chord([x0 + 30, y + 100, x0 + 130, y + 200], 180, 360, fill=WHITE)
            elif lab == "Spieler":
                jersey(d, x0 + 85, y + 100, 80, (90, 90, 90), "?")
            elif lab == "Budget":
                d.text((x0 + 45, y + 35), "€", font=FI(110), fill=YELLOW)
            else:
                ball(d, x0 + 85, y + 95, 55, t * 3)
            d.text((x0 + 180, y + 50), lab, font=FI(70, "Bold"), fill=WHITE)
            col = RED if val.startswith("0") else (90, 230, 120)
            sh = random.randint(-4, 4) if (t - ti) < 0.5 and val.startswith("0") else 0
            tw = d.textlength(val, font=FI(110))
            d.text((x0 + 860 - tw + sh, y + 30), val, font=FI(110), fill=col)
        return img

    def cues(self, out):
        for i in range(4):
            ti = self.s + 0.3 + i * (self.e - self.s - 1.0) / 4
            add(out, step(0.25, 2) * np.linspace(1, 0, int(0.25 * SR)), ti, 0.4)
            add(out, tone(220 if i < 3 else 880, 0.25, 12, "sq"), ti + 0.15, 0.25)


class Plan(Sc):
    STEPS = [("Name", "Tag 2"), ("Logo", "Tag 5"), ("Trikots", "Tag 10"), ("11 Spieler", "Tag 20"),
             ("Erstes Spiel", "Tag 30"), ("Kreisliga?!", "Ziel")]

    def frame(self, t):
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        text_c(d, 170, "DER PLAN", FI(110), YELLOW, 9)
        n = len(self.STEPS)
        span = self.e - self.s - 1.2
        xs = [300 if i % 2 == 0 else 780 for i in range(n)]
        ys = [400 + i * 172 for i in range(n)]
        for i in range(n - 1):
            d.line([(xs[i], ys[i] + 60), (xs[i + 1], ys[i + 1] + 60)], fill=(255, 255, 255), width=8)
        shown = 0
        for i, (lab, day) in enumerate(self.STEPS):
            ti = self.s + 0.3 + i * span / n
            if t < ti:
                continue
            shown = i
            k = ease_back((t - ti) / 0.3)
            x, y = xs[i], ys[i] + 60
            r = 58 * k
            last = i == n - 1
            d.ellipse([x - r, y - r, x + r, y + r], fill=YELLOW if last else WHITE, outline=(0, 0, 0), width=5)
            if last:
                d.polygon([(x - 26, y - 30), (x + 26, y - 30), (x + 18, y + 5), (x - 18, y + 5)], fill=(200, 140, 0))
                d.rectangle([x - 6, y + 5, x + 6, y + 22], fill=(200, 140, 0))
                d.rectangle([x - 20, y + 22, x + 20, y + 32], fill=(200, 140, 0))
            else:
                ft = FI(44)
                tw = d.textlength(str(i + 1), font=ft)
                d.text((x - tw / 2, y - 28), str(i + 1), font=ft, fill=(0, 0, 0))
            lx = x + (90 if i % 2 == 0 else -90)
            f1, f2 = FI(58), FI(40, "Bold")
            if i % 2 == 0:
                d.text((lx, y - 50), lab, font=f1, fill=WHITE, stroke_width=5, stroke_fill=(0, 0, 0))
                d.text((lx, y + 12), day, font=f2, fill=YELLOW, stroke_width=4, stroke_fill=(0, 0, 0))
            else:
                d.text((lx - d.textlength(lab, font=f1), y - 50), lab, font=f1, fill=WHITE, stroke_width=5,
                       stroke_fill=(0, 0, 0))
                d.text((lx - d.textlength(day, font=f2), y + 12), day, font=f2, fill=YELLOW, stroke_width=4,
                       stroke_fill=(0, 0, 0))
        ball(d, xs[shown] + 20, ys[shown] + 140, 32, t * 6)
        return img

    def cues(self, out):
        n = len(self.STEPS)
        span = self.e - self.s - 1.2
        for i in range(n):
            add(out, tone(523 * (2 ** (i / 12 * 2)), 0.25, 10), self.s + 0.3 + i * span / n, 0.25)


class Fans(Sc):
    def frame(self, t):
        u = self.u(t)
        img = Image.new("RGB", (W, H), (25, 30, 45)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for r in range(7):
            y = 700 + r * 150
            d.rectangle([0, y + 90, W, y + 150], fill=(50, 55, 75))
        rnd = random.Random(1)
        seats = [(80 + c * 130 + (r % 2) * 65, 700 + r * 150 + 90) for r in range(7) for c in range(8)]
        rnd.shuffle(seats)
        nfill = int(len(seats) * min(1, max(0, (u - 0.25) / 0.6)) ** 1.5)
        cols = [(200, 60, 60), (60, 120, 220), (240, 200, 40), (60, 180, 90), (230, 230, 230), (160, 80, 180)]
        for i, (x, y) in enumerate(seats[:nfill]):
            c = dict(body=cols[i % len(cols)], skin=[(230, 190, 160), (190, 140, 100), (140, 95, 70)][i % 3],
                     hair=(40, 30, 20), pants=(30, 30, 40), hairstyle=["short", "long", "bun"][i % 3])
            jump = abs(math.sin(t * 6 + i)) * 12 if u > 0.7 else 0
            person(d, x, y - jump, 150, c, facing=0, mouth="o" if u > 0.7 else "smile",
                   arms={-1: (x - 30, y - 140 - jump), 1: (x + 30, y - 140 - jump)} if u > 0.7 else None)
        img = card(img, [80, 160, 1000, 620], 235, (10, 25, 15))
        d = ImageDraw.Draw(img)
        text_c(d, 200, "1 FOLLOWER", FI(110), YELLOW, 0)
        text_c(d, 330, "=", FI(90), WHITE, 0)
        text_c(d, 440, "1 MITGLIED", FI(110), YELLOW, 0)
        return img

    def cues(self, out):
        L = int((self.e - self.s) * SR)
        tt = np.arange(L) / SR
        crowd = np.convolve(np.random.randn(L), np.ones(30) / 30, mode="same")
        crowd *= np.clip((tt - 0.5) / (self.e - self.s - 0.5), 0, 1) ** 1.5 * 3
        add(out, crowd, self.s, 0.5)


class Name(Sc):
    IDEEN = ["FC Bolzplatz", "Dynamo Dorf", "SV Null Follower", "Kreisliga Kickers", "Real Nachbarschaft",
             "Borussia Sofa"]

    def frame(self, t):
        dt = t - self.s
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        text_c(d, 170, "WIE HEISSEN WIR?", FI(92), YELLOW, 8)
        wob = math.sin(t * 3) * 4
        shield(d, 540, 620 + wob, 220)
        text_c(d, 470 + wob, "FC", FI(120), WHITE, 0)
        text_c(d, 620 + wob, "???", FI(140), YELLOW, 0)
        i = int(dt * 1.2) % len(self.IDEEN)
        idea = self.IDEEN[i]
        k = ease_back((dt * 1.2) % 1 / 0.25)
        img = card(img, [110, 1000, 970, 1180], 235, (255, 255, 255))
        d = ImageDraw.Draw(img)
        d.text((150, 1030), "z.B.", font=FI(40, "Bold"), fill=(120, 120, 120))
        f = FI(int(72 * min(1.0, k)) + 1)
        tw = d.textlength(idea, font=f)
        d.text((540 - tw / 2 + 40, 1050), idea, font=f, fill=(20, 20, 20))
        img = card(img, [190, 1230, 890, 1350], 240, (40, 40, 45))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([225, 1255, 300, 1320], 14, fill=WHITE)
        d.polygon([(240, 1318), (262, 1318), (240, 1338)], fill=WHITE)
        d.text((320, 1260), "Deine Idee → Kommentare", font=FI(46, "Bold"), fill=WHITE)
        return img

    def cues(self, out):
        k = self.s
        while k < self.e:
            add(out, tone(1200, 0.08, 40), k, 0.25)
            k += 1 / 1.2


class Outro(Sc):
    def frame(self, t):
        dt = t - self.s
        img = BG.copy().convert("RGBA")
        d = ImageDraw.Draw(img)
        text_c(d, 260, "WERDE", FI(110), WHITE, 8)
        text_c(d, 390, "MITGLIED #1", FI(130), YELLOW, 10)
        jersey(d, 540, 820, 260, (30, 60, 160), "1")
        pulse = 1 + 0.06 * math.sin(dt * 8)
        bw, bh = 520 * pulse, 140 * pulse
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle([540 - bw / 2, 1120 - bh / 2, 540 + bw / 2, 1120 + bh / 2], 40,
                                                fill=(254, 44, 85, 255))
        img = Image.alpha_composite(img, layer)
        d = ImageDraw.Draw(img)
        text_c(d, 1120 - 45 * pulse, "+ FOLGEN", FI(int(80 * pulse)), WHITE, 0)
        text_c(d, 1260, "Morgen: TAG 2", FI(64, "Bold"), WHITE, 6)
        return img


SCENES = dict(hook=Hook, stats=Stats, plan=Plan, fans=Fans, name=Name, outro=Outro)


# ------------------------------------------------------------------ Stimme + Ablauf
def get_voices():
    tmp = "_tmp_voice_verein"
    os.makedirs(tmp, exist_ok=True)
    out = []
    ok = None
    for i, (_, text) in enumerate(LINES):
        own = next((f"{VOICE_DIR}/{i + 1:02d}{e}" for e in s2.AUDIO_EXT
                    if os.path.exists(f"{VOICE_DIR}/{i + 1:02d}{e}")), None)
        if own:
            x = s2.load_any(own) if os.path.isdir("_tmp_voice") else None
            if x is None:
                os.makedirs("_tmp_voice", exist_ok=True)
                x = s2.load_any(own)
            out.append(x / max(1e-6, np.abs(x).max()) * 0.9)
            continue
        if ok is None:
            ok = ms.tts_piper("Test", f"{tmp}/t.wav")
        if not ok:
            out.append(None)
            continue
        ms.tts_piper(text, f"{tmp}/{i:02d}.wav")
        x = resample(ms.load_wav(f"{tmp}/{i:02d}.wav"), 1.04)
        out.append(x / max(1e-6, np.abs(x).max()) * 0.9)
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree("_tmp_voice", ignore_errors=True)
    return out


def timeline(voices):
    segs, t = [], 0.15
    for (sc, text), v in zip(LINES, voices):
        d = len(v) / SR if v is not None else len(text) / 14
        segs.append((sc, t, t + d, text))
        t += d + 0.45
    dur = t + 1.2
    objs = []
    for i, (sc, s, e, text) in enumerate(segs):
        start = 0.0 if i == 0 else s - 0.25
        end = segs[i + 1][1] - 0.25 if i + 1 < len(segs) else dur
        objs.append(SCENES[sc](start, end, (s, e)))
    return segs, objs, dur


F_SUB = FI(54, "ExtraBold")


def render(t, segs, objs, dur):
    sc = next((o for o in objs if o.s <= t < o.e), objs[-1])
    img = sc.frame(t)
    dt = t - sc.s
    if dt < 0.18 and sc is not objs[0]:  # Wisch-Übergang
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        x = W * (1 - dt / 0.18)
        ImageDraw.Draw(layer).polygon([(x - 300, 0), (x + 200, 0), (x - 100, H), (x - 600, H)], fill=YELLOW + (255,))
        img = Image.alpha_composite(img, layer)
    for sc_, s, e, text in segs:
        if s - 0.05 <= t <= e + 0.2:
            d = ImageDraw.Draw(img)
            lines = wrap(d, text, F_SUB, W - 140)[:4]
            img = card(img, [40, 1410, W - 40, 1430 + len(lines) * 66 + 20], 170, (0, 0, 0))
            d = ImageDraw.Draw(img)
            for i, line in enumerate(lines):
                tw = d.textlength(line, font=F_SUB)
                d.text(((W - tw) / 2, 1430 + i * 66), line, font=F_SUB, fill=WHITE, stroke_width=6,
                       stroke_fill=(0, 0, 0))
    return img.convert("RGB")


def build_audio(segs, objs, voices, dur, path):
    n = int(SR * dur)
    out = np.zeros(n)
    # Beat 120 BPM
    beat = 0.5
    k, i = 0.0, 0
    bass = (55, 55, 65.4, 49)
    while k < dur - 0.5:
        if i % 2 == 0:
            add(out, tone(55, 0.25, 14), k, 0.6)
            add(out, tone(110, 0.08, 40), k, 0.25)
        else:
            add(out, np.convolve(np.random.randn(int(0.15 * SR)), np.ones(3) / 3, mode="same")
                * np.exp(-np.arange(int(0.15 * SR)) / SR * 25), k, 0.25)
        hh = np.random.randn(int(0.04 * SR))
        hh = (hh - np.convolve(hh, np.ones(3) / 3, mode="same")) * np.exp(-np.arange(len(hh)) / SR * 80)
        add(out, hh, k + beat / 2, 0.2)
        add(out, tone(bass[(i // 4) % 4], 0.45, 4, "sq"), k, 0.12)
        k += beat
        i += 1
    for o in objs:
        add(out, np.random.randn(int(0.25 * SR)) * np.linspace(0, 1, int(0.25 * SR)) ** 2, o.s - 0.2, 0.15)
        o.cues(out)
    out *= 0.45
    for (_, s, _, _), v in zip(segs, voices):
        if v is not None:
            add(out, v, s, 1.0)
    t = np.arange(n) / SR
    out *= np.clip((dur - t) / 0.6, 0, 1)
    out = np.tanh(out * 1.1) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def main():
    random.seed(1)
    np.random.seed(1)
    voices = get_voices()
    segs, objs, dur = timeline(voices)
    print(f"Länge: {dur:.1f} s, Stimme: {'ja' if any(v is not None for v in voices) else 'nein'}")
    wav = "_story_verein_audio.wav"
    build_audio(segs, objs, voices, dur, wav)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "23",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        p.stdin.write(render(i / FPS, segs, objs, dur).tobytes())
    p.stdin.close()
    p.wait()
    os.remove(wav)
    print("Fertig:", OUT)


if __name__ == "__main__":
    main()
