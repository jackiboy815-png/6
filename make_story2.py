#!/usr/bin/env python3
"""Story 2: "In dieser Stadt haben alle nachts Angst" – Lea und Frau Kowalski.

Mehrere gezeichnete Szenen mit Menschen, Erzählerstimme (Piper), Effekte und Musik.

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx python3 make_story2.py   ->  lea_story.mp4
Ohne PIPER_MODEL entsteht das Video ohne Stimme (nur Untertitel).
Eigene Aufnahmen: stimme2/01.wav ... (eine Datei pro Zeile in STORY).
"""
import math
import os
import random
import shutil
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import make_video as base
import make_story as ms

W, H, FPS, SR = 1080, 1920, 30, 44100
OUT = "lea_story.mp4"


def F(size, bold=True):
    return ImageFont.truetype(base.FONT_B if bold else base.FONT_R, size)


# ------------------------------------------------------------------ Geschichte
# (Szene, Sprechtext, Stimme, Untertitel-Stil)
STORY = [
    ("stadt", "In dieser Stadt haben alle nachts Angst.", "erz", "normal"),
    ("strasse", "Kurz vor Mitternacht rennen alle nach Hause. Die Rollläden gehen runter. Keiner will der Letzte sein.", "erz", "normal"),
    ("bus", "Lea war neu hier. Sie hielt das alles für ein dummes Gerücht.", "erz", "normal"),
    ("handy", "Dann kam die Nachricht: Ihr letzter Bus fällt aus.", "erz", "normal"),
    ("fenster", "Also lief sie zu Fuß. In den Fenstern standen Leute und starrten sie an. Dann zogen alle gleichzeitig die Vorhänge zu.", "erz", "normal"),
    ("dunkel", "Um Punkt Mitternacht gingen die Laternen aus.", "erz", "normal"),
    ("dunkel", "Hallo? Ist da jemand?", "lea", "lea"),
    ("dunkel", "Hinter ihr ging eine Taschenlampe an.", "erz", "normal"),
    ("rennen", "Lea rannte. Die Schritte hinter ihr wurden immer schneller.", "erz", "normal"),
    ("tuer", "Sie war fast zu Hause. Der Schlüssel klemmte. Dann packte eine Hand ihre Schulter.", "erz", "normal"),
    ("reveal", "Kind! Du bist ja ganz dünn! Komm rein, ich hab noch Gulasch!", "oma", "scream"),
    ("kueche", "Das war Frau Kowalski. Sie kocht jeden Abend für zwanzig Leute. Und sie wohnt allein.", "erz", "normal"),
    ("kueche", "Lea kam um vier Uhr morgens nach Hause. Nach sechs Tellern. Und Nachtisch.", "erz", "normal"),
    ("ende", "Darum hat in dieser Stadt jeder nachts Angst. Geht nachts nicht raus.", "erz", "end"),
]

# ------------------------------------------------------------------ Licht
QW, QH = W // 4, H // 4
_qy, _qx = np.mgrid[0:QH, 0:QW].astype(np.float32) * 4


def newq(amb):
    q = np.zeros((QH, QW, 3), np.float32)
    q[:] = amb
    return q


def L_blob(q, x, y, sig, col, I):
    q += (I * np.exp(-((_qx - x) ** 2 + (_qy - y) ** 2) / (2 * sig * sig)))[..., None] * (np.array(col, np.float32) / 255)


def L_cone(q, x, y, col, I, spread=0.55, length=900):
    dy = _qy - y
    w = np.maximum(dy * spread, 1)
    m = np.where(dy > 0, np.clip(1 - np.abs(_qx - x) / w, 0, 1) * np.clip(1 - dy / length, 0, 1), 0)
    q += (I * m)[..., None] * (np.array(col, np.float32) / 255)


def L_beam(q, x, y, dx, dy, col, I, length=1000, spread=0.35):
    n = math.hypot(dx, dy)
    dx, dy = dx / n, dy / n
    px, py = _qx - x, _qy - y
    along = px * dx + py * dy
    perp = np.abs(-px * dy + py * dx)
    w = np.maximum(along * spread, 1)
    m = np.where(along > 0, np.clip(1 - perp / w, 0, 1) * np.clip(1 - along / length, 0, 1), 0)
    q += (I * m)[..., None] * (np.array(col, np.float32) / 255)


def up(q):
    return np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(q[..., c])).resize((W, H), Image.BILINEAR))
                     for c in range(3)], -1)


def lit(img, q, emis=None):
    arr = np.asarray(img, np.float32) * up(q)
    out = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
    if emis is not None:
        out = Image.alpha_composite(out, emis)
    return out


NIGHT = (0.30, 0.34, 0.52)
WARM = (255, 205, 130)

# ------------------------------------------------------------------ Menschen

LEA = dict(body=(40, 150, 160), pants=(45, 50, 80), skin=(232, 190, 160), hair=(95, 58, 32),
           hairstyle="long", shoes=(235, 235, 235))
OMA = dict(body=(125, 65, 140), pants=(80, 55, 70), skirt=True, skin=(238, 205, 185), hair=(205, 205, 212),
           hairstyle="bun", shoes=(60, 40, 40), glasses=True, apron=(235, 230, 215))
PASSANTEN = [
    dict(body=(170, 60, 50), pants=(40, 40, 50), skin=(200, 150, 115), hair=(30, 25, 20), hairstyle="short"),
    dict(body=(200, 170, 60), pants=(60, 60, 70), skin=(140, 95, 70), hair=(20, 15, 10), hairstyle="short"),
    dict(body=(80, 90, 160), pants=(30, 30, 35), skin=(235, 200, 175), hair=(180, 140, 70), hairstyle="long",
         skirt=True),
    dict(body=(60, 110, 70), pants=(70, 60, 50), skin=(225, 180, 150), hair=(110, 110, 115), hairstyle="short"),
    dict(body=(150, 80, 120), pants=(40, 40, 60), skin=(180, 130, 100), hair=(40, 30, 25), hairstyle="bun"),
]


def shade(c, f):
    return tuple(int(max(0, min(255, v * f))) for v in c)


def silhouette_colors(col=(8, 8, 12)):
    return dict(body=col, pants=col, skin=col, hair=col, hairstyle="short", shoes=col)


def person(d, x, feet, h, c, facing=0, walk=0.0, stride=1.0, arms=None, mouth="smile", eyes="open",
           look=0.0, back=False):
    """Stilisierte Figur. facing: 0 = frontal, 1 = nach rechts, -1 = nach links."""
    arms = arms or {}
    r = h * 0.085
    if stride > 0 and facing != 0:
        feet -= abs(math.sin(walk)) * h * 0.025 * stride
    hy = feet - h + r
    neck = hy + r * 0.95
    hip = feet - h * 0.47
    sw = h * (0.12 if facing == 0 else 0.08)
    lw, aw = max(2, int(h * 0.07)), max(2, int(h * 0.055))
    sk, hair, body = c["skin"], c["hair"], c["body"]
    pants, shoes = c.get("pants", (40, 40, 60)), c.get("shoes", (30, 30, 30))
    s = math.sin(walk) * h * 0.12 * stride

    def leg(x0, x1):
        d.line([(x0, hip), (x1, feet - lw * 0.3)], fill=pants if not c.get("skirt") else shade(sk, 0.9), width=lw)
        fx = x1 + facing * lw * 0.4
        d.ellipse([fx - lw * 0.85, feet - lw * 0.6, fx + lw * 0.85, feet + lw * 0.25], fill=shoes)

    def arm(side):
        sx = x + side * sw * 0.9 if facing == 0 else x - facing * sw * 0.1
        sy = neck + h * 0.07
        if side in arms:
            ex, ey = arms[side]
        elif facing == 0:
            ex, ey = sx + side * h * 0.035, sy + h * 0.29
        else:
            sgn = 1 if side > 0 else -1
            ex, ey = sx + sgn * s * 0.9, sy + h * 0.27 - abs(s) * 0.25
        col = body if not (facing != 0 and side < 0) else shade(body, 0.8)
        d.line([(sx, sy), (ex, ey)], fill=col, width=aw)
        d.ellipse([ex - aw * 0.65, ey - aw * 0.65, ex + aw * 0.65, ey + aw * 0.65], fill=sk)

    # langes Haar hinter dem Körper
    if c.get("hairstyle") == "long":
        off = -facing * r * 0.35
        d.rounded_rectangle([x - r * 1.12 + off, hy - r * 1.05, x + r * 1.12 + off, hy + r * 2.3],
                            radius=int(r * 0.8), fill=hair)
    if facing != 0:
        arm(-1)
    if facing == 0:
        leg(x - h * 0.05, x - h * 0.05 + s * 0.1)
        leg(x + h * 0.05, x + h * 0.05 - s * 0.1)
    else:
        leg(x, x - s)
        leg(x, x + s)
    if c.get("skirt"):
        d.polygon([(x - sw, hip - h * 0.02), (x + sw, hip - h * 0.02), (x + sw * 1.35, feet - h * 0.2),
                   (x - sw * 1.35, feet - h * 0.2)], fill=pants)
    d.rounded_rectangle([x - sw, neck, x + sw, hip + h * 0.04], radius=int(h * 0.05), fill=body)
    if c.get("apron") and not back:
        d.rounded_rectangle([x - sw * 0.75, neck + h * 0.14, x + sw * 0.75, feet - h * 0.22], radius=int(h * 0.03),
                            fill=c["apron"])
    if facing == 0:
        arm(-1)
        arm(1)
    else:
        arm(1)
    # Kopf
    d.ellipse([x - r, hy - r, x + r, hy + r], fill=hair if back else sk)
    if not back:
        hx = x - facing * r * 0.15
        d.chord([hx - r * 1.08, hy - r * 1.12, hx + r * 1.08, hy + r * 0.7], 180, 360, fill=hair)
        if facing != 0:
            d.pieslice([x - r * 1.05, hy - r * 1.05, x + r * 1.05, hy + r * 1.05],
                       90 if facing > 0 else -90, 270 if facing > 0 else 90, fill=hair)
    if c.get("hairstyle") == "bun":
        d.ellipse([x - r * 0.45, hy - r * 1.75, x + r * 0.45, hy - r * 0.85], fill=hair)
    if back:
        return dict(head=(x, hy, r), neck=(x, neck), sw=sw, hand_y=neck + h * 0.36)
    # Gesicht
    dark = (25, 20, 25)
    if facing == 0:
        eye_xy = [(x - r * 0.38 + look * r * 0.12, hy + r * 0.08), (x + r * 0.38 + look * r * 0.12, hy + r * 0.08)]
        mx = x
    else:
        eye_xy = [(x + facing * r * 0.5, hy + r * 0.02)]
        mx = x + facing * r * 0.55
        d.polygon([(x + facing * r * 0.93, hy - r * 0.05), (x + facing * r * 1.18, hy + r * 0.28),
                   (x + facing * r * 0.93, hy + r * 0.33)], fill=sk)
    for ex, ey in eye_xy:
        if eyes == "wide":
            d.ellipse([ex - r * 0.2, ey - r * 0.2, ex + r * 0.2, ey + r * 0.2], fill=(250, 250, 250))
            d.ellipse([ex - r * 0.09 + look * r * 0.08, ey - r * 0.09, ex + r * 0.09 + look * r * 0.08, ey + r * 0.09],
                      fill=dark)
        elif eyes == "tired":
            d.line([(ex - r * 0.16, ey), (ex + r * 0.16, ey + r * 0.04)], fill=dark, width=max(1, int(r * 0.08)))
        elif eyes == "glow":
            d.ellipse([ex - r * 0.12, ey - r * 0.07, ex + r * 0.12, ey + r * 0.07], fill=(255, 255, 240))
        else:
            d.ellipse([ex - r * 0.11, ey - r * 0.11, ex + r * 0.11, ey + r * 0.11], fill=dark)
        if c.get("glasses"):
            d.ellipse([ex - r * 0.28, ey - r * 0.25, ex + r * 0.28, ey + r * 0.25], outline=(60, 50, 50),
                      width=max(1, int(r * 0.06)))
    my = hy + r * 0.55
    if mouth == "o":
        d.ellipse([mx - r * 0.13, my - r * 0.15, mx + r * 0.13, my + r * 0.15], fill=(90, 30, 35))
    elif mouth == "big":
        d.ellipse([mx - r * 0.3, my - r * 0.25, mx + r * 0.3, my + r * 0.3], fill=(90, 25, 30))
    elif mouth == "flat":
        d.line([(mx - r * 0.2, my), (mx + r * 0.2, my)], fill=(120, 60, 60), width=max(1, int(r * 0.07)))
    elif mouth == "smile":
        d.arc([mx - r * 0.3, my - r * 0.3, mx + r * 0.3, my + r * 0.15], 20, 160, fill=(120, 50, 50),
              width=max(1, int(r * 0.08)))
    return dict(head=(x, hy, r), neck=(x, neck), sw=sw, hand_y=neck + h * 0.36)


# ------------------------------------------------------------------ Straßen-Hintergrund
PAL = [(125, 70, 58), (150, 135, 105), (95, 105, 125), (130, 110, 140), (110, 125, 105), (140, 95, 75)]
SIDE = 1450


def street_bg(width, seed, lit_ratio=0.4, lamps=(), moon=True):
    rnd = random.Random(seed)
    img = Image.new("RGB", (width, H))
    d = ImageDraw.Draw(img)
    for y in range(0, 760, 4):
        f = y / 760
        d.rectangle([0, y, width, y + 4], fill=(int(45 + 25 * f), int(50 + 25 * f), int(95 + 35 * f)))
    emis = Image.new("RGBA", (width, H), (0, 0, 0, 0))
    e = ImageDraw.Draw(emis)
    for _ in range(int(60 * width / W)):
        sx, sy = rnd.randrange(width), rnd.randrange(400)
        b = rnd.randint(90, 200)
        e.point((sx, sy), fill=(b, b, b + 30, 255))
    if moon:
        mx, my = int(width * 0.78), 150
        for rr in range(180, 60, -8):
            e.ellipse([mx - rr, my - rr, mx + rr, my + rr], fill=(190, 200, 255, int(14 * (1 - (rr - 60) / 120))))
        e.ellipse([mx - 60, my - 60, mx + 60, my + 60], fill=(230, 230, 240, 255))
    windows = []
    x = -40
    while x < width:
        bw = rnd.randint(380, 540)
        top = rnd.randint(200, 430)
        col = rnd.choice(PAL)
        d.rectangle([x, top, x + bw, SIDE], fill=col)
        d.rectangle([x - 10, top - 32, x + bw + 10, top], fill=shade(col, 0.65))
        ncol = max(1, (bw - 60) // 190)
        gap = (bw - ncol * 120) / (ncol + 1)
        for ry in range(top + 90, SIDE - 330, 240):
            for k in range(ncol):
                wx = int(x + gap + k * (120 + gap))
                rect = (wx, ry, wx + 120, ry + 170)
                d.rectangle([wx - 9, ry - 9, wx + 129, ry + 179], fill=shade(col, 0.78))
                d.rectangle(rect, fill=(32, 38, 58))
                d.line([(wx + 60, ry), (wx + 60, ry + 170)], fill=(70, 62, 55), width=5)
                d.line([(wx, ry + 70), (wx + 120, ry + 70)], fill=(70, 62, 55), width=5)
                d.rectangle([wx - 14, ry + 172, wx + 134, ry + 184], fill=shade(col, 0.6))
                windows.append([rect, rnd.random() < lit_ratio])
        dx = int(x + bw / 2 - 70)
        d.rectangle([dx - 12, SIDE - 272, dx + 152, SIDE], fill=shade(col, 0.6))
        d.rectangle([dx, SIDE - 260, dx + 140, SIDE], fill=(70, 45, 32))
        d.ellipse([dx + 112, SIDE - 140, dx + 124, SIDE - 128], fill=(190, 160, 80))
        x += bw
    d.rectangle([0, SIDE, width, SIDE + 170], fill=(118, 118, 124))
    for tx in range(0, width + 60, 120):
        d.line([(tx, SIDE), (tx - 30, SIDE + 170)], fill=(98, 98, 104), width=3)
    d.rectangle([0, SIDE + 170, width, SIDE + 186], fill=(155, 155, 158))
    d.rectangle([0, SIDE + 186, width, H], fill=(58, 58, 64))
    for sx in range(0, width, 260):
        d.rectangle([sx, 1805, sx + 130, 1818], fill=(185, 185, 175))
    lamp_list = []
    for lx in lamps:
        d.rectangle([lx - 9, 760, lx + 9, SIDE + 120], fill=(42, 42, 48))
        d.line([(lx, 772), (lx + 80, 772)], fill=(42, 42, 48), width=14)
        d.polygon([(lx + 48, 772), (lx + 112, 772), (lx + 96, 802), (lx + 64, 802)], fill=(52, 52, 58))
        lamp_list.append((lx + 80, 806))
    return img, emis, windows, lamp_list


def draw_lit_window(e, rect, col=(255, 205, 120)):
    x0, y0, x1, y1 = rect
    e.rectangle(rect, fill=col + (255,))
    e.rectangle([x0, y1 - 50, x1, y1], fill=shade(col, 0.85) + (255,))
    e.line([(x0 + 60, y0), (x0 + 60, y1)], fill=(90, 70, 50, 255), width=5)
    e.line([(x0, y0 + 70), (x1, y0 + 70)], fill=(90, 70, 50, 255), width=5)


def lamp_light(q, lamps, on=None):
    for i, (bx, by) in enumerate(lamps):
        if on is None or on[i]:
            L_cone(q, bx, by, (255, 210, 140), 1.1)
            L_blob(q, bx, by, 70, (255, 220, 160), 1.3)


def lamp_bulbs(e, lamps, on=None):
    for i, (bx, by) in enumerate(lamps):
        if on is None or on[i]:
            for rr in range(70, 10, -10):
                e.ellipse([bx - rr, by - rr * 0.6, bx + rr, by + rr * 0.6], fill=(255, 225, 160, int(30 * (1 - rr / 70))))
            e.ellipse([bx - 18, by - 8, bx + 18, by + 8], fill=(255, 240, 200, 255))


# ------------------------------------------------------------------ Szenen
class Scene:
    def __init__(self, start, end, segs):
        self.s, self.e, self.segs = start, end, segs

    def u(self, t):
        return (t - self.s) / max(0.01, self.e - self.s)

    cam = (1.0, 1.06, 0.5, 0.5, 0.5, 0.5)  # z0, z1, cx0, cx1, cy0, cy1


class Stadt(Scene):
    def frame(self, t):
        u = self.u(t)
        fr = base.CITY_NP + base.LIGHT
        nwin = len(base.WINDOWS)
        for k, (x0, y0, x1, y1) in enumerate(base.WINDOWS):
            if k / nwin < u * 0.5:
                fr[y0:y1, x0:x1] = (16, 16, 28)
        img = Image.fromarray(fr.clip(0, 255).astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img)
        sil = silhouette_colors((14, 14, 20))
        for i, (x0, v, h) in enumerate(((100, 160, 150), (950, -210, 140), (420, 120, 135))):
            x = x0 + v * (t - self.s)
            person(d, x, 1700 + i * 12, h, sil, facing=1 if v > 0 else -1, walk=(t - self.s) * 9 + i, stride=1.2)
        return img


class Strasse(Scene):
    cam = (1.0, 1.05, 0.5, 0.5, 0.55, 0.5)

    def __init__(self, *a):
        super().__init__(*a)
        self.bg, self.emis, self.win, self.lamps = street_bg(W, 11, 0.75, lamps=(120, 860))
        rnd = random.Random(2)
        self.close_t = [self.s + (0.15 + 0.75 * rnd.random()) * (self.e - self.s) for _ in self.win]
        self.walkers = []
        for i, c in enumerate(PASSANTEN):
            v = rnd.choice((-1, 1)) * rnd.uniform(260, 380)
            x0 = -150 if v > 0 else W + 150
            x0 += -v * rnd.uniform(0, 1.6)
            self.walkers.append((x0, v, 560 + rnd.randint(-40, 40), 1600 + rnd.randint(-20, 60), c, rnd.random() * 6))
        self.walkers.sort(key=lambda w: w[3])

    def frame(self, t):
        img = self.bg.copy()
        e = self.emis.copy()
        ed = ImageDraw.Draw(e)
        q = newq(NIGHT)
        for (rect, is_lit), tc in zip(self.win, self.close_t):
            if not is_lit:
                continue
            f = np.clip((t - tc) / 0.7, 0, 1)
            if f < 1:
                draw_lit_window(ed, rect)
                L_blob(q, (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2, 100, WARM, 0.35 * (1 - f))
            x0, y0, x1, y1 = rect
            sy = y0 + (y1 - y0) * f
            if f > 0:
                ed.rectangle([x0 - 4, y0 - 4, x1 + 4, sy], fill=(52, 52, 60, 255))
                for ly in range(int(y0), int(sy), 14):
                    ed.line([(x0 - 4, ly), (x1 + 4, ly)], fill=(36, 36, 42, 255), width=3)
        lamp_light(q, self.lamps)
        lamp_bulbs(ed, self.lamps)
        d = ImageDraw.Draw(img)
        for x0, v, h, feet, c, ph in self.walkers:
            x = (x0 + v * (t - self.s) + 250) % (W + 500) - 250
            if -200 < x < W + 200:
                person(d, x, feet, h, c, facing=1 if v > 0 else -1, walk=(t - self.s) * 11 + ph, stride=1.3,
                       mouth="flat")
        return lit(img, q, e)


class Bus(Scene):
    cam = (1.08, 1.0, 0.5, 0.5, 0.6, 0.55)

    def __init__(self, *a):
        super().__init__(*a)
        self.bg, self.emis, self.win, _ = street_bg(W, 21, 0.0, lamps=())
        d = ImageDraw.Draw(self.bg)
        e = ImageDraw.Draw(self.emis)
        # Wartehäuschen
        d.rectangle([120, 690, 960, 740], fill=(70, 75, 85))
        for px in (140, 940):
            d.rectangle([px - 8, 740, px + 8, 1560], fill=(90, 95, 105))
        d.rectangle([150, 760, 930, 1420], fill=(70, 90, 110))
        d.rectangle([380, 1290, 900, 1320], fill=(100, 80, 60))
        for lx in (420, 860):
            d.rectangle([lx - 8, 1320, lx + 8, 1420], fill=(60, 60, 65))
        # Werbe-Leuchtkasten
        e.rectangle([170, 790, 360, 1240], fill=(240, 235, 210, 255))
        e.rectangle([185, 805, 345, 1225], fill=(40, 70, 120, 255))
        e.text((205, 950), "Schlaf\ngut.", font=F(46), fill=(255, 255, 255, 255))
        # Haltestellenschild
        d.rectangle([995, 520, 1009, 1560], fill=(90, 95, 105))
        e.ellipse([950, 470, 1054, 574], fill=(250, 210, 40, 255))
        e.ellipse([962, 482, 1042, 562], fill=(30, 130, 70, 255))
        e.text((972, 494), "H", font=F(56), fill=(250, 210, 40, 255))
        e.rectangle([920, 590, 1070, 650], fill=(20, 20, 25, 255))
        e.text((935, 597), "N7", font=F(46), fill=(255, 255, 255, 255))
        # Röhre im Dach
        e.rectangle([220, 742, 860, 752], fill=(220, 240, 255, 255))

    def frame(self, t):
        u = self.u(t)
        img = self.bg.copy()
        e = self.emis.copy()
        ed = ImageDraw.Draw(e)
        q = newq(NIGHT)
        L_blob(q, 540, 900, 380, (210, 230, 255), 0.9)
        L_blob(q, 265, 1000, 200, (200, 220, 255), 0.4)
        # Anzeige
        ed.rectangle([520, 770, 780, 830], fill=(10, 10, 10, 255))
        txt = "N7  23:58" if u < 0.7 or int(t * 4) % 2 else "N7  --:--"
        ed.text((532, 778), txt, font=F(38), fill=(255, 150, 30, 255))
        d = ImageDraw.Draw(img)
        sway = math.sin(t * 1.3) * 6
        x, feet, h = 600 + sway, 1580, 660
        r = h * 0.085
        hand = (x + 25, feet - h + r * 2 + h * 0.22)
        info = person(d, x, feet, h, LEA, facing=0, arms={1: hand, -1: (x - 30, hand[1] + 10)}, mouth="flat",
                      look=0.0)
        # Handy in der Hand
        ed.rounded_rectangle([hand[0] - 26, hand[1] - 50, hand[0] + 22, hand[1] + 30], 6, fill=(140, 190, 255, 255))
        L_blob(q, hand[0], hand[1] - 60, 110, (150, 200, 255), 0.6)
        return lit(img, q, e)


class Handy(Scene):
    cam = (1.0, 1.08, 0.5, 0.5, 0.5, 0.45)

    def __init__(self, *a):
        super().__init__(*a)
        self.bg = Image.new("RGB", (W, H), (20, 22, 35))
        bok = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        b = ImageDraw.Draw(bok)
        rnd = random.Random(5)
        for _ in range(28):
            x, y, r = rnd.randrange(W), rnd.randrange(H), rnd.randint(30, 110)
            col = rnd.choice(((255, 190, 100), (255, 120, 80), (140, 170, 255)))
            b.ellipse([x - r, y - r, x + r, y + r], fill=col + (rnd.randint(40, 110),))
        self.bokeh = bok.filter(ImageFilter.GaussianBlur(14))
        d = ImageDraw.Draw(self.bg)
        sk = LEA["skin"]
        d.ellipse([150, 1450, 930, 2300], fill=sk)
        d.rounded_rectangle([250, 560, 830, 1720], 60, fill=(15, 15, 18))
        d.rounded_rectangle([170, 1250, 300, 1520], 60, fill=shade(sk, 0.95))
        for i, fy in enumerate((900, 1020, 1140, 1260)):
            d.rounded_rectangle([800, fy, 890, fy + 100], 45, fill=shade(sk, 0.92 - i * 0.02))
        d.rectangle([0, 1720, W, H], fill=(48, 55, 75))
        d.rounded_rectangle([140, 1650, 940, H + 40], 120, fill=LEA["body"])

    def frame(self, t):
        u = self.u(t)
        img = self.bg.copy()
        q = newq((0.35, 0.37, 0.5))
        L_blob(q, 540, 1100, 520, (170, 190, 255), 1.1)
        out = lit(img, q, self.bokeh)
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        x0, y0, x1, y1 = 275, 590, 805, 1690
        for yy in range(y0, y1, 6):
            f = (yy - y0) / (y1 - y0)
            ed.rectangle([x0, yy, x1, yy + 6], fill=(int(70 - 50 * f), int(40 - 25 * f), int(110 - 70 * f), 255))
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).rounded_rectangle([x0, y0, x1, y1], 46, fill=255)
        n2 = u > 0.62
        tm = "23:59" if n2 else "23:58"
        tw = ed.textlength(tm, font=F(150))
        ed.text(((x0 + x1 - tw) / 2, 680), tm, font=F(150), fill=(255, 255, 255, 255))
        dt = "Freitag, 13. Dezember"
        ed.text(((x0 + x1 - ed.textlength(dt, font=F(36, False))) / 2, 860), dt, font=F(36, False),
                fill=(220, 220, 240, 255))
        ed.text((x1 - 110, y0 + 24), "3%", font=F(30), fill=(255, 80, 80, 255))

        def card(y, app, text, k):
            sl = np.clip(k * 8, 0, 1)
            y = y - (1 - sl) * 120
            a = int(235 * sl)
            ed.rounded_rectangle([x0 + 22, y, x1 - 22, y + 175], 30, fill=(245, 245, 250, a))
            ed.text((x0 + 50, y + 22), app, font=F(28), fill=(110, 110, 120, a))
            ed.text((x1 - 120, y + 22), "jetzt", font=F(28, False), fill=(110, 110, 120, a))
            ed.multiline_text((x0 + 50, y + 64), text, font=F(31), fill=(10, 10, 15, a), spacing=6)

        if u > 0.22:
            card(980, "STADTBUS", "Linie N7: Fahrt fällt aus.\nGute Nacht!", u - 0.22)
        if n2:
            card(1180, "MAMA", "Wo bist du?? Es ist\ngleich Mitternacht!!", u - 0.62)
        scr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        scr.paste(e, (0, 0), mask)
        return Image.alpha_composite(out, scr)


class Fenster(Scene):
    cam = (1.0, 1.0, 0.5, 0.5, 0.5, 0.5)

    def __init__(self, *a):
        super().__init__(*a)
        self.bg, self.emis, self.win, self.lamps = street_bg(W, 31, 0.0, lamps=(900,))
        rnd = random.Random(3)
        self.watch = [w for w in self.win if w[0][1] < 1150 and rnd.random() < 0.7]
        self.ct = [0.78 + rnd.uniform(-0.03, 0.03) for _ in self.watch]

    def frame(self, t):
        u = self.u(t)
        img = self.bg.copy()
        e = self.emis.copy()
        ed = ImageDraw.Draw(e)
        q = newq(NIGHT)
        lamp_light(q, self.lamps)
        lamp_bulbs(ed, self.lamps)
        lea_x = 120 + 620 * u
        appear = np.clip((u - 0.25) / 0.15, 0, 1)
        for (rect, _), ct in zip(self.watch, self.ct):
            x0, y0, x1, y1 = rect
            draw_lit_window(ed, rect, (255, 195, 110))
            L_blob(q, (x0 + x1) / 2, (y0 + y1) / 2, 100, WARM, 0.35)
            if appear > 0:
                cx = (x0 + x1) / 2
                a = int(255 * appear)
                ed.ellipse([cx - 28, y0 + 38, cx + 28, y0 + 98], fill=(25, 18, 20, a))
                ed.rounded_rectangle([cx - 52, y0 + 98, cx + 52, y1 + 20], 30, fill=(25, 18, 20, a))
                look = np.clip((lea_x - cx) / 400, -1, 1) * 8
                for ex in (-11, 11):
                    ed.ellipse([cx + ex - 5 + look, y0 + 62, cx + ex + 5 + look, y0 + 70], fill=(255, 255, 240, a))
            f = np.clip((u - ct) / 0.05, 0, 1)
            if f > 0:
                wc = (x1 - x0) / 2 * f
                ed.rectangle([x0, y0, x0 + wc, y1], fill=(170, 55, 45, 255))
                ed.rectangle([x1 - wc, y0, x1, y1], fill=(170, 55, 45, 255))
                for k in range(int(x0), int(x0 + wc), 16):
                    ed.line([(k, y0), (k, y1)], fill=(130, 40, 35, 255), width=4)
                for k in range(int(x1 - wc), int(x1), 16):
                    ed.line([(k, y0), (k, y1)], fill=(130, 40, 35, 255), width=4)
        d = ImageDraw.Draw(img)
        person(d, lea_x, 1600, 620, LEA, facing=1, walk=(t - self.s) * 7, stride=0.9, mouth="flat")
        return lit(img, q, e)


class Dunkel(Scene):
    cam = (1.0, 1.12, 0.5, 0.5, 0.6, 0.62)

    def __init__(self, *a):
        super().__init__(*a)
        self.bg, self.emis, self.win, self.lamps = street_bg(W, 41, 0.0, lamps=(60, 500, 940))
        s0, e0 = self.segs[0]
        self.off = [s0 + (e0 - s0) * f for f in (0.35, 0.6, 0.85)]
        self.flash = self.segs[2][0] + 0.6

    def frame(self, t):
        img = self.bg.copy()
        e = self.emis.copy()
        ed = ImageDraw.Draw(e)
        on = [t < o or (t - o < 0.25 and int(t * 30) % 3 == 0) for o in self.off]
        dark = sum(not o for o in on) / 3
        amb = tuple(v * (1 - 0.55 * dark) for v in NIGHT)
        q = newq(amb)
        lamp_light(q, self.lamps, on)
        lamp_bulbs(ed, self.lamps, on)
        d = ImageDraw.Draw(img)
        look = math.sin((t - self.segs[1][0]) * 3) if t > self.segs[1][0] else 0
        person(d, 540, 1620, 700, LEA, facing=0, mouth="o" if t > self.segs[1][0] else "flat",
               eyes="wide" if dark > 0.9 else "open", look=look, arms={-1: (470, 1270), 1: (610, 1270)})
        if t > self.flash:
            k = np.clip((t - self.flash) / 0.15, 0, 1)
            fx, fy = 210, 1260
            person(ed, 200, 1520, 600, silhouette_colors(), facing=1, mouth=None, eyes="glow",
                   arms={1: (fx, fy)})
            for rr in range(120, 0, -12):
                ed.ellipse([fx - rr, fy - rr, fx + rr, fy + rr], fill=(255, 255, 230, int(k * 40 * (1 - rr / 120))))
            ed.ellipse([fx - 18, fy - 18, fx + 18, fy + 18], fill=(255, 255, 245, int(255 * k)))
            L_beam(q, fx, fy, 330, 200, (255, 250, 220), 1.4 * k, length=900, spread=0.45)
        return lit(img, q, e)


class Rennen(Scene):
    cam = (1.12, 1.12, 0.5, 0.5, 0.62, 0.62)

    def __init__(self, *a):
        super().__init__(*a)
        self.bg, self.emis, _, _ = street_bg(W * 4, 51, 0.08, lamps=())

    def frame(self, t):
        dt = t - self.s
        off = int(dt * 420) % (W * 3)
        img = self.bg.crop((off, 0, off + W, H))
        e = self.emis.crop((off, 0, off + W, H))
        q = newq(tuple(v * 0.45 for v in NIGHT))
        ed = ImageDraw.Draw(e)
        d = ImageDraw.Draw(img)
        lx = 720 + math.sin(dt * 2) * 15
        person(d, lx, 1620, 640, LEA, facing=1, walk=dt * 15, stride=1.8, mouth="o", eyes="wide")
        px = 90 + 140 * self.u(t)
        bob = abs(math.sin(dt * 15)) * 10
        fx, fy = px + 60, 1290 - bob
        person(ed, px, 1600 - bob * 0.3, 620, silhouette_colors(), facing=1, walk=dt * 15 + 1, stride=1.6,
               mouth=None, eyes="glow", arms={1: (fx, fy)})
        for rr in range(110, 0, -11):
            ed.ellipse([fx - rr, fy - rr, fx + rr, fy + rr], fill=(255, 255, 230, int(40 * (1 - rr / 110))))
        ed.ellipse([fx - 16, fy - 16, fx + 16, fy + 16], fill=(255, 255, 245, 255))
        L_beam(q, fx, fy, 600, 120, (255, 250, 220), 1.5, length=1000, spread=0.4)
        return lit(img, q, e)


class Tuer(Scene):
    cam = (1.0, 1.1, 0.5, 0.45, 0.5, 0.45)

    def __init__(self, *a):
        super().__init__(*a)
        img = Image.new("RGB", (W, H), (110, 62, 50))
        d = ImageDraw.Draw(img)
        for by in range(0, H, 60):
            o = 0 if (by // 60) % 2 else 60
            for bx in range(-o, W, 120):
                d.rectangle([bx + 3, by + 3, bx + 117, by + 57], fill=(120 + (bx * 7 + by) % 20, 68, 54))
        d.rectangle([270, 380, 810, 1760], fill=(80, 70, 65))
        d.rectangle([300, 410, 780, 1760], fill=(105, 66, 38))
        for py in (460, 1000):
            d.rectangle([350, py, 730, py + 460], outline=(80, 48, 26), width=12)
        d.ellipse([700, 1060, 740, 1100], fill=(200, 170, 70))
        d.rectangle([712, 1110, 728, 1160], fill=(40, 30, 20))
        d.rounded_rectangle([490, 300, 590, 370], 10, fill=(190, 160, 80))
        d.text((507, 304), "13", font=F(54), fill=(60, 40, 20))
        d.rectangle([850, 1000, 990, 1240], fill=(170, 170, 175))
        for i, n in enumerate(("Kowalski", "Schmidt", "Lea")):
            d.rectangle([862, 1015 + i * 72, 978, 1070 + i * 72], fill=(235, 235, 225))
            d.text((870, 1028 + i * 72), n, font=F(24), fill=(30, 30, 30))
        d.rectangle([0, 1760, W, H], fill=(70, 70, 75))
        self.bg = img
        self.grab = self.segs[0][1] - 1.1

    def frame(self, t):
        img = self.bg.copy()
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        q = newq((0.25, 0.27, 0.42))
        fl = 0.55 + 0.45 * (int(t * 9) % 7 != 0)
        L_blob(q, 540, 250, 360, (255, 210, 150), 0.9 * fl)
        ed.ellipse([500, 190, 580, 240], fill=(255, 220, 160, int(255 * fl)))
        g = np.clip((t - self.grab) / 0.35, 0, 1)
        flash = np.clip((t - (self.grab - 1.5)) / 1.5, 0, 1)
        L_blob(q, -100, 1100, 600, (255, 250, 230), 1.2 * flash)
        d = ImageDraw.Draw(img)
        jig = math.sin(t * 40) * 6
        info = person(d, 560, 2050, 1200, LEA, facing=0, back=True, arms={1: (715 + jig, 1135)})
        ed.polygon([(700 + jig, 1130), (735 + jig, 1120), (740 + jig, 1145)], fill=(230, 230, 240, 255))
        out = lit(img, q, e)
        if g > 0:
            a = ImageDraw.Draw(out)
            sx, sy = 560 - info["sw"] + 20, info["neck"][1] + 40
            hx = -150 + (sx + 150) * g
            a.line([(-60, sy + 160), (hx, sy)], fill=shade(OMA["body"], 0.55), width=110)
            a.ellipse([hx - 55, sy - 45, hx + 65, sy + 45], fill=shade(OMA["skin"], 0.6))
            for k in range(4):
                fx = hx + 40 + k * 22
                a.rounded_rectangle([fx - 10, sy - 30, fx + 10, sy + 50], 10, fill=shade(OMA["skin"], 0.55))
        return out


class Reveal(Scene):
    cam = (1.15, 1.0, 0.5, 0.5, 0.5, 0.5)

    def frame(self, t):
        dt = t - self.s
        img = Image.new("RGB", (W, H), (40, 38, 50))
        d = ImageDraw.Draw(img)
        c = OMA
        cx, cy, r = 540, 930, 250
        d.rounded_rectangle([90, cy + r * 0.8, 990, H + 100], 220, fill=c["body"])
        d.rounded_rectangle([300, cy + r * 1.3, 780, H + 100], 40, fill=c["apron"])
        d.ellipse([cx - r * 0.5, cy - r * 1.75, cx + r * 0.5, cy - r * 0.8], fill=c["hair"])
        d.ellipse([cx - r, cy - r, cx + r, cy + r * 1.1], fill=c["skin"])
        d.chord([cx - r * 1.1, cy - r * 1.15, cx + r * 1.1, cy + r * 0.5], 180, 360, fill=c["hair"])
        for ex in (-1, 1):
            x = cx + ex * r * 0.4
            d.ellipse([x - 50, cy - 10, x + 50, cy + 70], fill=(250, 250, 250))
            d.ellipse([x - 18, cy + 12, x + 18, cy + 48], fill=(30, 25, 25))
            d.ellipse([x - 70, cy - 25, x + 70, cy + 85], outline=(60, 50, 50), width=10)
            d.line([(x - 60, cy - 60 - ex * 12), (x + 60, cy - 60 + ex * 12)], fill=shade(c["hair"], 0.6), width=14)
        d.line([(cx - 20, cy + 30), (cx + 20, cy + 30)], fill=(60, 50, 50), width=10)
        mo = 60 + 40 * abs(math.sin(dt * 9))
        d.ellipse([cx - 110, cy + 140, cx + 110, cy + 140 + mo * 1.6], fill=(110, 30, 35))
        d.ellipse([cx - 70, cy + 140 + mo * 1.6 - 40, cx + 70, cy + 140 + mo * 1.6], fill=(190, 80, 90))
        # Teller Gulasch
        d.ellipse([620, 1500, 1060, 1640], fill=(245, 245, 245))
        d.ellipse([670, 1515, 1010, 1615], fill=(140, 60, 30))
        for k in range(6):
            d.ellipse([700 + k * 50, 1540 + (k % 2) * 20, 740 + k * 50, 1575 + (k % 2) * 20], fill=(110, 45, 20))
        d.ellipse([700, 1580, 800, 1680], fill=c["skin"])
        # Taschenlampe
        d.rounded_rectangle([230, 1380, 330, 1700], 20, fill=(50, 50, 60))
        d.ellipse([200, 1620, 320, 1740], fill=c["skin"])
        q = newq((0.35, 0.33, 0.45))
        L_blob(q, 280, 1350, 300, (255, 245, 220), 1.6)
        L_beam(q, 280, 1380, 0.4, -1, (255, 245, 220), 1.2, length=1400, spread=0.55)
        out = lit(img, q)
        e = ImageDraw.Draw(out)
        for k in range(3):
            sx = 760 + k * 70
            pts = [(sx + 18 * math.sin(dt * 4 + yy / 30 + k), 1480 - yy) for yy in range(0, 260, 20)]
            e.line(pts, fill=(255, 255, 255, 90), width=8)
        e.ellipse([240, 1340, 320, 1400], fill=(255, 255, 240))
        return out


class Kueche(Scene):
    cam = (1.0, 1.06, 0.5, 0.5, 0.5, 0.55)

    def __init__(self, *a):
        super().__init__(*a)
        img = Image.new("RGB", (W, H), (205, 175, 125))
        d = ImageDraw.Draw(img)
        for sx in range(0, W, 70):
            d.rectangle([sx, 0, sx + 30, 1300], fill=(195, 162, 112))
        d.rectangle([60, 560, 400, 1010], fill=(250, 250, 245))
        d.rectangle([80, 580, 380, 990], fill=(25, 35, 70))
        d.ellipse([280, 620, 340, 680], fill=(235, 235, 240))
        d.line([(230, 580), (230, 990)], fill=(250, 250, 245), width=10)
        d.line([(80, 785), (380, 785)], fill=(250, 250, 245), width=10)
        for k in list(range(3)) + list(range(9, 12)):
            d.rectangle([40 + k * 30, 540, 52 + k * 30, 1040], fill=(190, 60, 60))
        d.line([(540, 0), (540, 430)], fill=(40, 40, 40), width=6)
        d.polygon([(440, 520), (640, 520), (590, 430), (490, 430)], fill=(60, 120, 80))
        d.rectangle([0, 1300, W, H], fill=(120, 80, 50))
        self.bg = img

    def frame(self, t):
        u = self.u(t)
        img = self.bg.copy()
        d = ImageDraw.Draw(img)
        # Uhr: 00:30 -> 04:00
        mins = 30 + u * 210
        cx, cy, r = 620, 700, 95
        d.ellipse([cx - r - 10, cy - r - 10, cx + r + 10, cy + r + 10], fill=(90, 60, 40))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(250, 250, 240))
        for k in range(12):
            a = k * math.pi / 6
            d.line([(cx + math.sin(a) * r * 0.82, cy - math.cos(a) * r * 0.82),
                    (cx + math.sin(a) * r * 0.95, cy - math.cos(a) * r * 0.95)], fill=(40, 40, 40), width=6)
        ha, ma = (mins / 60) / 12 * 2 * math.pi, (mins % 60) / 60 * 2 * math.pi
        d.line([(cx, cy), (cx + math.sin(ha) * r * 0.5, cy - math.cos(ha) * r * 0.5)], fill=(30, 30, 30), width=12)
        d.line([(cx, cy), (cx + math.sin(ma) * r * 0.8, cy - math.cos(ma) * r * 0.8)], fill=(30, 30, 30), width=7)
        # Lea sitzt
        person(d, 380, 1820, 1000, LEA, facing=0, eyes="tired", mouth="o" if int(t * 3) % 2 else "flat",
               arms={-1: (300, 1330), 1: (470, 1320)})
        # Frau Kowalski
        sway = math.sin(t * 2) * 10
        pot = (700 + sway, 1180)
        person(d, 820, 1820, 1100, OMA, facing=0, mouth="smile", arms={-1: pot, 1: (960, 1150)})
        d.rounded_rectangle([pot[0] - 120, pot[1] - 30, pot[0] + 60, pot[1] + 110], 20, fill=(150, 150, 160))
        d.rectangle([pot[0] - 130, pot[1] - 40, pot[0] + 70, pot[1] - 20], fill=(120, 120, 130))
        d.line([(960, 1150), (900 + sway, 1000)], fill=(140, 140, 150), width=10)
        d.ellipse([880 + sway, 975, 930 + sway, 1010], fill=(140, 140, 150))
        # Tisch + Teller
        d.rectangle([0, 1330, W, H], fill=(245, 245, 245))
        for gx in range(0, W, 90):
            for gy in range(1330, H, 90):
                if (gx // 90 + gy // 90) % 2 == 0:
                    d.rectangle([gx, gy, gx + 90, gy + 90], fill=(205, 50, 55))
        n = min(6, 1 + int(u * 7.5))
        for k in range(n):
            y = 1420 - k * 26
            d.ellipse([220, y, 560, y + 70], fill=(250, 250, 250), outline=(170, 170, 180), width=4)
        d.ellipse([255, 1420 - (n - 1) * 26 + 12, 525, 1420 - (n - 1) * 26 + 58], fill=(140, 65, 35))
        q = newq((0.85, 0.78, 0.66))
        L_blob(q, 540, 600, 600, (255, 220, 160), 0.6)
        out = lit(img, q)
        e = ImageDraw.Draw(out)
        for k in range(3):
            sx = pot[0] - 80 + k * 50
            pts = [(sx + 14 * math.sin(t * 4 + yy / 25 + k), pot[1] - 50 - yy) for yy in range(0, 200, 20)]
            e.line(pts, fill=(255, 255, 255, 110), width=7)
        e.ellipse([505, 505, 575, 545], fill=(255, 240, 200))
        return out


class Ende(Scene):
    cam = (1.15, 1.0, 0.5, 0.5, 0.45, 0.5)

    def __init__(self, *a):
        super().__init__(*a)
        self.bg, self.emis, self.win, _ = street_bg(W, 61, 0.0, lamps=())
        self.kw = min(self.win, key=lambda w: abs((w[0][0] + w[0][2]) / 2 - 540) + abs(w[0][1] - 1100))[0]

    def frame(self, t):
        img = self.bg.copy()
        e = self.emis.copy()
        ed = ImageDraw.Draw(e)
        q = newq(tuple(v * 0.7 for v in NIGHT))
        x0, y0, x1, y1 = self.kw
        draw_lit_window(ed, self.kw, (255, 200, 110))
        L_blob(q, (x0 + x1) / 2, (y0 + y1) / 2, 140, WARM, 0.6)
        cx = (x0 + x1) / 2
        ed.ellipse([cx - 14, y0 + 14, cx + 14, y0 + 40], fill=(30, 20, 25, 255))
        ed.ellipse([cx - 26, y0 + 34, cx + 26, y0 + 90], fill=(30, 20, 25, 255))
        ed.rounded_rectangle([cx - 50, y0 + 90, cx + 50, y1], 26, fill=(30, 20, 25, 255))
        wave_ = math.sin(t * 6) * 18
        ed.line([(cx + 40, y0 + 110), (cx + 70 + wave_, y0 + 40)], fill=(30, 20, 25, 255), width=16)
        ed.ellipse([cx + 55 + wave_, y0 + 10, cx + 95 + wave_, y0 + 45], fill=(30, 20, 25, 255))
        return lit(img, q, e)


SCENES = dict(stadt=Stadt, strasse=Strasse, bus=Bus, handy=Handy, fenster=Fenster, dunkel=Dunkel,
              rennen=Rennen, tuer=Tuer, reveal=Reveal, kueche=Kueche, ende=Ende)

# ------------------------------------------------------------------ Stimme


def speak_text(text):
    return text


AUDIO_EXT = (".wav", ".m4a", ".mp3", ".ogg", ".opus", ".aac", ".webm", ".mp4", ".flac", ".amr", ".3gp")


def find_own(i):
    """Sucht stimme2/01.* in beliebigem Audioformat."""
    for ext in AUDIO_EXT:
        p = f"stimme2/{i + 1:02d}{ext}"
        if os.path.exists(p):
            return p
    return None


def load_any(path):
    """Lädt jede Audiodatei (Umwandlung per ffmpeg, Stille am Anfang/Ende wird entfernt)."""
    tmp = f"_tmp_voice/own_{os.path.basename(path)}.wav"
    trim = "silenceremove=start_periods=1:start_threshold=-45dB,areverse," \
           "silenceremove=start_periods=1:start_threshold=-45dB,areverse,loudnorm"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(SR),
                    "-af", trim, tmp], check=True)
    return ms.load_wav(tmp)


def get_voices():
    os.makedirs("_tmp_voice", exist_ok=True)
    own = [find_own(i) for i in range(len(STORY))]
    if any(own):
        missing = [i + 1 for i, p in enumerate(own) if p is None]
        if missing:
            print("Achtung, diese Aufnahmen fehlen:", ", ".join(f"{m:02d}" for m in missing))
        lines = [load_any(p) if p else None for p in own]
        if missing and ms.tts_piper("Test", "_tmp_voice/t.wav"):
            for i in range(len(STORY)):
                if lines[i] is None:  # Lücken mit Piper füllen
                    ms.tts_piper(STORY[i][1], f"_tmp_voice/{i:02d}.wav")
                    lines[i] = ms.load_wav(f"_tmp_voice/{i:02d}.wav")
        return lines, "eigene Aufnahmen"
    if ms.tts_piper("Test", "_tmp_voice/t.wav"):
        out = []
        for i, (_, text, _, _) in enumerate(STORY):
            p = f"_tmp_voice/{i:02d}.wav"
            ms.tts_piper(speak_text(text), p)
            out.append(ms.load_wav(p))
        return out, "Piper"
    return [None] * len(STORY), None


def resample(x, rate):
    return np.interp(np.arange(0, len(x) - 1, rate), np.arange(len(x)), x)


def reverb(x, amt=1.0):
    y = np.concatenate([x, np.zeros(int(SR * 0.5))])
    dry = y.copy()
    for dl, a in ((0.06, 0.3), (0.11, 0.2), (0.19, 0.12), (0.31, 0.06)):
        k = int(dl * SR)
        y[k:] += a * amt * dry[:-k]
    return y


OWN_VOICE = False


def voice_fx(x, who):
    if x is None:
        return None
    if OWN_VOICE:  # echte Stimmen nur mit leichtem Hall
        x = reverb(x, 0.6 if who != "oma" else 0.3)
        return x / max(1e-6, np.abs(x).max()) * 0.9
    if who == "erz":
        x = reverb(resample(x, 0.94), 0.8)
    elif who == "lea":
        x = reverb(resample(x, 1.22), 1.3)
    elif who == "oma":
        x = resample(x, 1.15)
        x = np.tanh(x / max(1e-6, np.abs(x).max()) * 3.0)
        x = reverb(x, 0.5)
    return x / max(1e-6, np.abs(x).max()) * (0.95 if who == "oma" else 0.8)


# ------------------------------------------------------------------ Zeitplan


def timeline(voices):
    segs, t, prev = [], 0.5, None
    for (scene, text, who, style), v in zip(STORY, voices):
        d = len(v) / SR - 0.45 if v is not None else max(1.6, len(text) / 15)
        if prev is not None and scene != prev:
            t += 0.5
        if scene == "reveal":
            t += 0.5
        segs.append([scene, t, t + d, text, who, style])
        t += d + 0.35
        prev = scene
    dur = t + 1.5
    scenes = []
    names = []
    for sg in segs:
        if not names or names[-1] != sg[0]:
            names.append(sg[0])
    for i, n in enumerate(names):
        ss = [s for s in segs if s[0] == n]
        start = 0.0 if i == 0 else ss[0][1] - (0.2 if n == "reveal" else 0.45)
        scenes.append([n, start, [(s[1], s[2]) for s in ss]])
    for i, sc in enumerate(scenes):
        end = scenes[i + 1][1] if i + 1 < len(scenes) else dur
        sc.insert(2, end)
    objs = [(n, SCENES[n](s, e, sg)) for n, s, e, sg in scenes]
    return segs, objs, dur


# ------------------------------------------------------------------ Untertitel
F_SUB, F_SCREAM = F(58), F(74)


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        test = (cur + " " + w).strip()
        if d.textlength(test, font=f) <= maxw:
            cur = test
        else:
            lines.append(cur)
            cur = w
    return lines + ([cur] if cur else [])


def draw_sub(img, text, style, alpha):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if style == "scream":
        text = text.upper()
    f = F_SCREAM if style == "scream" else F_SUB
    lines = wrap(d, text, f, W - 130)
    lh = f.size + 18
    y0 = 250 if style != "end" else 760
    sx, sy = (random.randint(-10, 10), random.randint(-10, 10)) if style == "scream" else (0, 0)
    a = int(255 * alpha)
    col = {"normal": (255, 255, 255), "lea": (255, 220, 70), "scream": (255, 45, 45), "end": (0, 0, 0)}[style]
    for i, line in enumerate(lines):
        tw = d.textlength(line, font=f)
        x, y = (W - tw) / 2 + sx, y0 + i * lh + sy
        if style == "end":
            d.rounded_rectangle((x - 16, y - 6, x + tw + 16, y + f.size + 14), 14, fill=(255, 255, 255, int(235 * alpha)))
            d.text((x, y), line, font=f, fill=col + (a,))
        else:
            d.text((x, y), line, font=f, fill=col + (a,), stroke_width=6, stroke_fill=(0, 0, 0, a))
    return Image.alpha_composite(img, layer)


# ------------------------------------------------------------------ Rendern


def camera(img, sc, t):
    z0, z1, cx0, cx1, cy0, cy1 = sc.cam
    u = np.clip(sc.u(t), 0, 1)
    k = u * u * (3 - 2 * u)
    z = z0 + (z1 - z0) * k
    cx, cy = cx0 + (cx1 - cx0) * k, cy0 + (cy1 - cy0) * k
    if isinstance(sc, Reveal) and t - sc.s < 0.8:
        z *= 1 + 0.04 * math.sin((t - sc.s) * 60) * (1 - (t - sc.s) / 0.8)
    if abs(z - 1) < 1e-3:
        return img
    cw, ch = W / z, H / z
    x0 = np.clip(cx * W - cw / 2, 0, W - cw)
    y0 = np.clip(cy * H - ch / 2, 0, H - ch)
    return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)


def render(t, segs, objs, dur):
    idx = max(i for i, (_, o) in enumerate(objs) if o.s <= t or i == 0)
    name, sc = objs[idx]
    img = sc.frame(t).convert("RGBA")
    img = camera(img, sc, t)
    arr = np.asarray(img.convert("RGB"), np.float32) * base.VIGNETTE
    grain = np.random.normal(0, 6, (H // 4, W // 4, 1)).astype(np.float32)
    arr += np.repeat(np.repeat(grain, 4, 0), 4, 1)
    # Übergänge
    fade = 1.0
    if name != "reveal":
        fade = min(1.0, (t - sc.s) / 0.35) if idx > 0 else min(1.0, t / 0.6)
    nxt = objs[idx + 1] if idx + 1 < len(objs) else None
    if nxt is None:
        fade = min(fade, (dur - t) / 0.8)
    elif nxt[0] != "reveal":
        fade = min(fade, (sc.e - t) / 0.3)
    arr *= max(0.0, fade)
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
    if name == "reveal" and t - sc.s < 0.35:
        img = Image.alpha_composite(img, Image.new("RGBA", (W, H), (220, 0, 0, int(170 * (1 - (t - sc.s) / 0.35)))))
    for _, s, e, text, who, style in segs:
        if s - 0.1 <= t <= e + 0.3:
            a = max(0.0, min(1.0, (t - s + 0.1) / 0.2, (e + 0.3 - t) / 0.2))
            img = draw_sub(img, text, style, a)
    return img.convert("RGB")


# ------------------------------------------------------------------ Ton


def tone(f, L, decay=6.0, kind="sin"):
    tt = np.arange(int(L * SR)) / SR
    w = np.sin(2 * np.pi * f * tt) if kind == "sin" else np.sign(np.sin(2 * np.pi * f * tt)) * 0.5
    return w * np.exp(-tt * decay)


def add(out, x, at, gain=1.0):
    s = int(at * SR)
    if s >= len(out) or s < 0:
        return
    L = min(len(x), len(out) - s)
    out[s:s + L] += x[:L] * gain


def step(L=0.22, bright=8):
    n = int(L * SR)
    return np.convolve(np.random.randn(n) * np.hanning(n), np.ones(bright) / bright, mode="same")


def build_audio(segs, objs, voices, dur, path):
    n = int(SR * dur)
    t = np.arange(n) / SR
    out = np.zeros(n)
    S = {name: o for name, o in objs}
    kue_s = S["kueche"].s
    end_s = S["ende"].s
    # Nacht-Drone bis zur Küche
    env = np.clip(t / 2, 0, 1) * np.clip((kue_s - t) / 0.5, 0, 1)
    env += np.clip((t - end_s) / 1.0, 0, 1) * 0.6
    for f, a in ((55, 0.14), (82.4 * 0.997, 0.07), (110.6, 0.035)):
        out += a * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.13 * t)) * env
    wind = np.convolve(np.random.randn(n), np.ones(400) / 400, mode="same")
    out += wind * 0.6 * env
    # Straße: hektische Schritte + Rollläden
    st = S["strasse"]
    k = st.s
    while k < st.e:
        add(out, step(0.12, 6), k, 0.18)
        k += random.uniform(0.12, 0.3)
    for tc in sorted(st.close_t)[::2]:
        L = 0.7
        tt = np.arange(int(L * SR)) / SR
        r = np.random.randn(len(tt)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 22 * tt))) * np.exp(-tt * 3)
        add(out, r, tc, 0.12)
    # Handy-Benachrichtigungen
    h = S["handy"]
    for u in (0.22, 0.62):
        at = h.s + u * (h.e - h.s)
        add(out, tone(1320, 0.4, 9) + tone(1760, 0.4, 9) * 0.6, at, 0.35)
        add(out, tone(1760, 0.4, 9), at + 0.12, 0.3)
    # Fenster: Vorhänge
    fe = S["fenster"]
    add(out, step(0.5, 40), fe.s + 0.78 * (fe.e - fe.s), 0.6)
    # Laternen klacken aus
    dk = S["dunkel"]
    for o in dk.off:
        add(out, tone(90, 0.3, 25), o, 0.7)
        add(out, step(0.05, 2), o, 0.35)
    add(out, step(0.04, 1), dk.flash, 0.8)  # Klick der Taschenlampe
    # Herzschlag ab Dunkel bis Reveal
    rv = S["reveal"]
    bt = dk.s
    while bt < rv.s - 0.7:
        bpm = 70 + 90 * (bt - dk.s) / (rv.s - dk.s)
        add(out, tone(48, 0.12, 30), bt, 0.6)
        add(out, tone(48, 0.12, 30), bt + 0.15, 0.4)
        bt += 60 / bpm
    # Rennen: zwei Schrittfolgen
    rn = S["rennen"]
    for off, g in ((0.0, 0.35), (0.11, 0.3)):
        k = rn.s + off
        while k < rn.e:
            add(out, step(0.1, 5), k, g)
            k += 0.21
    # Tür: Schlüssel klimpern, dann Stille
    tu = S["tuer"]
    k = tu.s + 0.5
    while k < tu.grab:
        add(out, sum(tone(f, 0.15, 25) for f in (3100, 4200, 5300)) / 3, k + random.uniform(0, 0.1), 0.15)
        k += 0.33
    m = (t > tu.grab + 0.1) & (t < rv.s)
    out[m] *= 0.1
    # Jumpscare
    L = int(1.4 * SR)
    tt = np.arange(L) / SR
    sting = sum(np.sin(2 * np.pi * f * tt * (1 - 0.05 * tt)) for f in (311, 330, 466, 622, 659, 988)) / 6
    add(out, (sting + 0.5 * np.random.randn(L)) * np.exp(-tt * 2.5), rv.s, 0.6)
    # Küche: fröhliche Polka
    beat = 0.25
    chords = [(130.8, (261.6, 329.6, 392.0)), (98.0, (246.9, 293.7, 392.0))]
    k, i = kue_s, 0
    while k < end_s - 0.2:
        b, ch = chords[(i // 8) % 2]
        if i % 2 == 0:
            add(out, tone(b if i % 4 == 0 else b * 1.5, 0.22, 10, "sq"), k, 0.18)
        else:
            for f in ch:
                add(out, tone(f, 0.15, 14, "sq"), k, 0.06)
        if i % 4 == 0:
            mel = (523.3, 587.3, 659.3, 587.3, 523.3, 659.3, 784.0, 659.3)[(i // 4) % 8]
            add(out, tone(mel, 0.45, 5), k, 0.1)
        k += beat
        i += 1
    ku = S["kueche"]
    for j in range(1, 6):
        add(out, tone(2400, 0.3, 18) + tone(3600, 0.3, 22) * 0.5, ku.s + (j / 7.5) * (ku.e - ku.s), 0.25)
    add(out, 0.6 * np.sin(2 * np.pi * (900 - 2400 * np.arange(int(0.25 * SR)) / SR) * np.arange(int(0.25 * SR)) / SR)
        * np.exp(-np.arange(int(0.25 * SR)) / SR * 12), end_s + 0.3, 0.6)

    out *= 0.45
    for (_, s, _, _, who, _), v in zip(segs, voices):
        add(out, voice_fx(v, who) if v is not None else np.zeros(1), s, 1.0)
    out *= np.clip((dur - t) / 0.8, 0, 1)
    out = np.tanh(out * 1.1) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def main():
    random.seed(1)
    np.random.seed(1)
    global OWN_VOICE
    voices, src = get_voices()
    OWN_VOICE = src == "eigene Aufnahmen"
    print("Stimme:", src or "keine (nur Untertitel)")
    segs, objs, dur = timeline(voices)
    print(f"Länge: {dur:.1f} s")
    build_audio(segs, objs, voices, dur, "_story2_audio.wav")
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "_story2_audio.wav",
           "-c:v", "libx264", "-preset", "medium", "-crf", "28", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nf = int(dur * FPS)
    for i in range(nf):
        p.stdin.write(render(i / FPS, segs, objs, dur).tobytes())
        if i % 150 == 0:
            print(f"Frame {i}/{nf}", flush=True)
    p.stdin.close()
    p.wait()
    os.remove("_story2_audio.wav")
    shutil.rmtree("_tmp_voice", ignore_errors=True)
    print("Fertig:", OUT)


if __name__ == "__main__":
    main()
