#!/usr/bin/env python3
"""Pixel-Figuren für die Serie "Pipo": Ben, Mo und der Clown Pipo."""
import math

import numpy as np
from PIL import Image, ImageDraw

from px_engine import VH, VW, outline

BEN = dict(skin=(232, 182, 146), hair=(120, 74, 36), top=(70, 140, 70), tops=(48, 100, 48), pants=(60, 80, 130),
           pantss=(44, 58, 96), shoe=(236, 236, 236), cap=(210, 40, 40), h=0)
MO = dict(skin=(176, 120, 84), hair=(24, 18, 16), top=(50, 90, 170), tops=(36, 64, 124), pants=(44, 44, 50),
          pantss=(30, 30, 34), shoe=(250, 250, 250), cap=None, h=2)

FACE, NOSE, HAIRG = (238, 238, 228), (222, 34, 34), (70, 190, 90)
HAT1, HAT2 = (250, 210, 40), (60, 110, 220)
SUIT1, SUIT2 = (130, 60, 160), (240, 200, 40)
GLOVE, SHOE, RED, DARK = (245, 245, 245), (210, 30, 30), (205, 30, 40), (20, 10, 14)
YELLOW_EYE = (255, 230, 60, 255)


def boy(st, mode="walk", frame=0, item="torch", scared=False):
    """Junge von der Seite (blickt nach rechts). mode: idle/walk/run, item: torch/cam/None/up."""
    im = Image.new("RGBA", (26, 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, fy = 10, 42
    run = mode == "run"
    s, bob = 0, 0
    if mode in ("walk", "run"):
        s = (2, 0, -2, 0)[frame % 4] * (2 if run else 1)
        bob = frame % 2
    T = fy - 35 - st["h"] + bob
    hip = fy - 12
    ex = {}

    def leg(dx, col, shoe):
        d.rectangle([c - 1 + dx // 2, hip, c + dx // 2, hip + 4], fill=col)
        d.rectangle([c - 1 + dx, hip + 5, c + dx, fy - 2], fill=col)
        d.rectangle([c - 1 + dx, fy - 1, c + 1 + dx, fy], fill=shoe)

    leg(-s, st["pantss"], tuple(int(v * 0.8) for v in st["shoe"]))
    sw = -s // 2
    d.rectangle([c - 3, T + 14, c - 2, T + 18], fill=st["tops"])
    d.rectangle([c - 3 + sw, T + 19, c - 2 + sw, T + 21], fill=st["tops"])
    d.rectangle([c - 3, T + 12, c + 2, hip], fill=st["top"])
    d.line([(c - 3, T + 12), (c - 3, hip)], fill=st["tops"])
    d.line([(c - 1, hip - 3), (c + 2, hip - 3)], fill=st["tops"])
    if st["cap"] is None:
        d.rectangle([c - 4, T + 10, c - 3, T + 14], fill=st["tops"])
    leg(s, st["pants"], st["shoe"])
    d.rectangle([c - 3, T + 4, c + 2, T + 10], fill=st["skin"])
    if st["cap"] is not None:
        d.rectangle([c - 3, T + 4, c - 2, T + 7], fill=st["hair"])
        d.rectangle([c - 3, T + 1, c + 2, T + 4], fill=st["cap"])
        d.rectangle([c + 3, T + 4, c + 5, T + 4], fill=st["cap"])
    else:
        d.rectangle([c - 4, T + 1, c + 2, T + 4], fill=st["hair"])
        d.rectangle([c - 4, T + 1, c - 2, T + 8], fill=st["hair"])
        for k in range(4):
            d.point((c - 3 + k * 2, T), fill=st["hair"])
    d.point((c + 1, T + 7), fill=(28, 22, 30))
    if scared:
        d.point((c + 1, T + 6), fill=(255, 255, 255))
        d.rectangle([c + 1, T + 9, c + 2, T + 9], fill=(110, 30, 30))
    if item == "torch":
        ay = T + 15 + (bob if run else 0)
        d.rectangle([c, ay - 1, c + 4, ay], fill=st["top"])
        d.rectangle([c + 5, ay - 1, c + 5, ay], fill=st["skin"])
        d.rectangle([c + 6, ay - 1, c + 9, ay], fill=(170, 170, 182))
        d.rectangle([c + 10, ay - 2, c + 10, ay + 1], fill=(255, 248, 200))
        ex["beam"] = (c + 11, ay - 0.5)
    elif item == "cam":
        d.rectangle([c, T + 13, c + 3, T + 14], fill=st["top"])
        d.rectangle([c + 4, T + 10, c + 8, T + 14], fill=(40, 40, 46))
        d.rectangle([c + 9, T + 11, c + 9, T + 13], fill=(200, 220, 255))
        d.point((c + 5, T + 10), fill=(255, 40, 40))
        ex["beam"] = (c + 10, T + 12)
        ex["rec"] = (c + 5, T + 10)
    elif item == "up":
        d.rectangle([c + 1, T + 5, c + 2, T + 13], fill=st["top"])
        d.rectangle([c + 1, T + 3, c + 2, T + 4], fill=st["skin"])
    else:
        d.rectangle([c + 1, T + 14, c + 2, T + 20], fill=st["top"])
        d.rectangle([c + 1, T + 21, c + 2, T + 21], fill=st["skin"])
    return outline(im), c, fy, ex


def _check(d, box, sq, a=SUIT1, b=SUIT2):
    x0, y0, x1, y1 = box
    for y in range(y0, y1 + 1, sq):
        for x in range(x0, x1 + 1, sq):
            d.rectangle([x, y, min(x + sq - 1, x1), min(y + sq - 1, y1)], fill=a if ((x - x0) // sq + (y - y0) // sq) % 2 else b)


def pipo(arms="down", mouth="smile", tilt=0, frame=0, walk=False):
    """Pipo von vorne. arms: down/wave/reach/horn, mouth: smile/open."""
    im = Image.new("RGBA", (40, 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, fy = 20, 67
    lift = (frame % 2) if walk else 0
    d.ellipse([c - 11, fy - 3 - lift, c - 2, fy - lift], fill=SHOE)
    d.ellipse([c + 2, fy - 3 - (1 - lift if walk else 0), c + 11, fy - (1 - lift if walk else 0)], fill=SHOE)
    _check(d, (c - 6, fy - 16, c - 1, fy - 4), 2)
    _check(d, (c + 1, fy - 16, c + 6, fy - 4), 2)
    _check(d, (c - 8, fy - 36, c + 8, fy - 16), 3)
    for by in (fy - 32, fy - 26, fy - 20):
        d.rectangle([c - 1, by, c, by + 1], fill=GLOVE)

    def glove(x, y):
        d.ellipse([x - 3, y - 3, x + 2, y + 2], fill=GLOVE)

    if arms in ("down", "horn", "wave"):
        _check(d, (c - 11, fy - 35, c - 9, fy - 20), 2)
        glove(c - 10, fy - 18)
    if arms == "down":
        _check(d, (c + 9, fy - 35, c + 11, fy - 20), 2)
        glove(c + 10, fy - 18)
    elif arms == "horn":
        _check(d, (c + 9, fy - 35, c + 11, fy - 24), 2)
        glove(c + 12, fy - 22)
        d.rectangle([c + 14, fy - 24, c + 16, fy - 20], fill=(30, 30, 30))
        d.polygon([(c + 16, fy - 23), (c + 20, fy - 26), (c + 20, fy - 17), (c + 16, fy - 21)], fill=(214, 170, 60))
    elif arms == "wave":
        wx = (frame % 2) * 2
        d.rectangle([c + 9, fy - 46, c + 11, fy - 35], fill=SUIT1)
        glove(c + 11 + wx, fy - 49)
    elif arms == "reach":
        for sgn in (-1, 1):
            xa, xb = sorted((c + sgn * 9, c + sgn * 17))
            d.rectangle([xa, fy - 35, xb, fy - 33], fill=SUIT1)
            glove(c + sgn * 18, fy - 34)
    d.polygon([(c - 6, fy - 39), (c, fy - 36), (c - 6, fy - 33)], fill=RED)
    d.polygon([(c + 6, fy - 39), (c, fy - 36), (c + 6, fy - 33)], fill=RED)
    hx = c + tilt
    d.ellipse([hx - 11, fy - 53, hx - 5, fy - 44], fill=HAIRG)
    d.ellipse([hx + 4, fy - 53, hx + 10, fy - 44], fill=HAIRG)
    d.ellipse([hx - 7, fy - 54, hx + 6, fy - 38], fill=FACE)
    d.polygon([(hx - 5, fy - 52), (hx + 5, fy - 52), (hx + 3 + tilt, fy - 64)], fill=HAT1)
    d.line([(hx - 3, fy - 55), (hx + 4, fy - 55)], fill=HAT2, width=2)
    d.line([(hx - 1, fy - 59), (hx + 3, fy - 59)], fill=HAT2, width=2)
    d.ellipse([hx + 1 + tilt, fy - 66, hx + 5 + tilt, fy - 62], fill=GLOVE)
    eyes = []
    for ex_ in (hx - 3, hx + 2):
        d.polygon([(ex_, fy - 50), (ex_ + 2, fy - 47), (ex_, fy - 44), (ex_ - 2, fy - 47)], fill=DARK)
        eyes.append((ex_, fy - 47))
    d.ellipse([hx - 2, fy - 46, hx + 1, fy - 43], fill=NOSE)
    if mouth == "open":
        d.ellipse([hx - 4, fy - 43, hx + 3, fy - 38], fill=DARK)
        for k in range(4):
            d.point((hx - 3 + k * 2, fy - 42), fill=GLOVE)
        d.arc([hx - 7, fy - 47, hx + 6, fy - 38], 10, 170, fill=RED, width=2)
    else:
        d.arc([hx - 7, fy - 49, hx + 6, fy - 39], 15, 165, fill=RED, width=2)
        d.line([(hx - 4, fy - 41), (hx + 3, fy - 41)], fill=DARK)
    return outline(im), c, fy, {"eyes": eyes}


def pipo_face(t, k=1.0, open_=1.0, glow=1.0):
    """Großaufnahme (Jumpscare), füllt das Spiel-Fenster."""
    im = Image.new("RGB", (VW, VH), (10, 4, 8))
    d = ImageDraw.Draw(im)
    cx, cy, s = 90, 92, 0.75 + 0.35 * k
    S = lambda v: v * s
    d.ellipse([cx - S(95), cy - S(70), cx - S(40), cy + S(10)], fill=HAIRG)
    d.ellipse([cx + S(40), cy - S(70), cx + S(95), cy + S(10)], fill=HAIRG)
    d.ellipse([cx - S(62), cy - S(78), cx + S(62), cy + S(72)], fill=FACE)
    d.polygon([(cx - S(40), cy - S(70)), (cx + S(40), cy - S(70)), (cx + S(18), cy - S(130))], fill=HAT1)
    for ey in (S(85), S(105)):
        d.line([(cx - S(30), cy - ey), (cx + S(30), cy - ey)], fill=HAT2, width=max(2, int(S(6))))
    for sgn in (-1, 1):
        ex = cx + sgn * S(26)
        d.polygon([(ex, cy - S(46)), (ex + S(16), cy - S(22)), (ex, cy + S(2)), (ex - S(16), cy - S(22))], fill=DARK)
        g = int(255 * glow * (0.8 + 0.2 * math.sin(t * 20)))
        d.ellipse([ex - S(4), cy - S(26), ex + S(4), cy - S(18)], fill=(g, int(g * 0.9), 40))
    d.ellipse([cx - S(12), cy - S(12), cx + S(12), cy + S(12)], fill=NOSE)
    mh = S(18 + 40 * open_)
    d.ellipse([cx - S(44), cy + S(14), cx + S(44), cy + S(14) + mh], fill=DARK)
    n = 9
    for i in range(n):
        x = cx - S(38) + i * S(76) / n
        d.polygon([(x, cy + S(18)), (x + S(8), cy + S(18)), (x + S(4), cy + S(30))], fill=GLOVE)
        d.polygon([(x, cy + S(10) + mh), (x + S(8), cy + S(10) + mh), (x + S(4), cy + mh - S(2))], fill=GLOVE)
    d.arc([cx - S(60), cy - S(10), cx + S(60), cy + S(24) + mh], 10, 170, fill=RED, width=max(3, int(S(8))))
    return np.asarray(im, np.float32)


def costume_heap():
    im = Image.new("RGBA", (44, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    _check(d, (4, 8, 36, 13), 3)
    d.ellipse([2, 10, 12, 15], fill=SHOE)
    d.ellipse([30, 10, 41, 15], fill=SHOE)
    d.polygon([(16, 9), (24, 9), (22, 1)], fill=HAT1)
    d.ellipse([10, 6, 15, 11], fill=HAIRG)
    return outline(im), 22, 15, {}


def mini_pipo(d, x, y, s=1):
    """Kleines Pipo-Gesicht für Plakate und Fotos (ca. 10x12 px bei s=1)."""
    d.ellipse([x - 5 * s, y - 2 * s, x - 2 * s, y + 3 * s], fill=HAIRG)
    d.ellipse([x + 2 * s, y - 2 * s, x + 5 * s, y + 3 * s], fill=HAIRG)
    d.ellipse([x - 3 * s, y - 3 * s, x + 3 * s, y + 4 * s], fill=FACE)
    d.polygon([(x - 2 * s, y - 3 * s), (x + 2 * s, y - 3 * s), (x + s, y - 8 * s)], fill=HAT1)
    d.point((x - s, y), fill=DARK)
    d.point((x + s, y), fill=DARK)
    d.rectangle([x, y + s, x, y + s], fill=NOSE)
    d.line([(x - 2 * s, y + 2 * s), (x + 2 * s, y + 2 * s)], fill=RED)
