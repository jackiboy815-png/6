#!/usr/bin/env python3
"""Figuren und Requisiten für den 2D-Cartoon "Jesus und der Sturm" (Hochformat 1080x1920).

Alle Figuren lassen sich in jeder Größe scharf zeichnen (Parameter s), weil das Sprite direkt
in der Zielgröße (doppelt aufgelöst) gemalt wird.
"""
import math

from PIL import Image

from toon_engine import OL, Pen, Spr

VW, VH = 1080, 1920
SKIN = (238, 196, 156)
SKIN_D = (214, 168, 128)
WHITE = (250, 250, 250)

#                 Gewand            Gürtel           Haar             Bart (None = kein Bart)
JESUS = dict(robe=(246, 240, 226), belt=(200, 170, 110), hair=(104, 70, 44), beard=(104, 70, 44),
             sash=(60, 106, 188), skin=SKIN, long=True)
PETRUS = dict(robe=(150, 104, 70), belt=(96, 66, 44), hair=(120, 112, 104), beard=(150, 144, 136),
              sash=None, skin=(226, 180, 140), long=False, bald=True)
ANDREAS = dict(robe=(96, 142, 92), belt=(70, 96, 60), hair=(70, 46, 30), beard=(70, 46, 30), sash=None,
               skin=(232, 188, 146), long=False)
JOHANNES = dict(robe=(196, 76, 64), belt=(140, 50, 44), hair=(48, 34, 26), beard=None, sash=None,
                skin=(240, 200, 160), long=False)
JAKOBUS = dict(robe=(96, 122, 168), belt=(66, 84, 120), hair=(36, 30, 28), beard=(36, 30, 28), sash=None,
               skin=(222, 176, 136), long=False)
CREW = {"jesus": JESUS, "petrus": PETRUS, "andreas": ANDREAS, "johannes": JOHANNES, "jakobus": JAKOBUS}

_S = {}


def spr(key, w, h, ax, ay, fn, s=1.0):
    """Sprite in Größe s (w, h, Anker in s=1-Koordinaten), doppelt aufgelöst gemalt."""
    key = key + (round(s, 3),)
    if key not in _S:
        if len(_S) > 900:
            _S.clear()
        big = Image.new("RGBA", (max(2, int(w * 2 * s)), max(2, int(h * 2 * s))), (0, 0, 0, 0))
        fn(Pen(big, 2 * s))
        _S[key] = Spr(big.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS), ax * s, ay * s)
    return _S[key]


def limb(p, pts, col, w=24):
    p.line(pts, OL, w + 8)
    p.line(pts, col, w)


def hand(p, x, y, col=SKIN, r=13):
    p.ell(x - r, y - r, x + r, y + r, col)


# ---------------------------------------------------------------- Gesicht
def face(p, cx, cy, c, mouth="smile", eyes="open", wet=False):
    """Erwachsenen-Gesicht; (cx, cy) = Mitte zwischen den Augen."""
    for sx in (-1, 1):
        ex = cx + sx * 20
        if eyes == "closed":
            p.arc(ex - 11, cy - 6, ex + 11, cy + 10, 20, 160, OL, 4)
        elif eyes == "happy":
            p.arc(ex - 11, cy - 4, ex + 11, cy + 14, 200, 340, OL, 4)
        else:
            k = 1.3 if eyes == "wide" else 1.0
            p.ell(ex - 10 * k, cy - 12 * k, ex + 10 * k, cy + 12 * k, WHITE, 3)
            dx = 3 if eyes == "sideR" else (-3 if eyes == "sideL" else 0)
            p.ell(ex - 5 + dx, cy - 4, ex + 5 + dx, cy + 7, (40, 30, 28), 0)
            p.ell(ex - 2 + dx, cy - 2, ex + 1 + dx, cy + 1, WHITE, 0)
        lift = 6 if eyes in ("wide",) else 0
        if eyes == "angry":
            p.line([(ex - 12 * sx, cy - 24), (ex + 10 * sx, cy - 16)], OL, 5)
        else:
            p.line([(ex - 11, cy - 20 - lift), (ex + 11, cy - 22 - lift)], c.get("hair", OL), 5)
    p.arc(cx - 7, cy + 2, cx + 7, cy + 20, 300, 60, SKIN_D, 4)
    my = cy + 34
    beard = c.get("beard")
    if beard:
        p.poly([(cx - 44, cy + 6), (cx - 40, cy + 40), (cx - 22, cy + 62), (cx, cy + 70), (cx + 22, cy + 62),
                (cx + 40, cy + 40), (cx + 44, cy + 6), (cx + 30, cy + 30), (cx + 12, cy + 24), (cx, cy + 26),
                (cx - 12, cy + 24), (cx - 30, cy + 30)], beard, 4)
    if mouth == "open":
        p.poly([(cx - 16, my - 6), (cx + 16, my - 6), (cx + 10, my + 12), (cx - 10, my + 12)], (110, 30, 36), 3)
    elif mouth == "shout":
        p.ell(cx - 15, my - 9, cx + 15, my + 17, (110, 30, 36), 3)
        p.ell(cx - 8, my + 4, cx + 8, my + 14, (220, 100, 110), 0)
    elif mouth == "o":
        p.ell(cx - 7, my - 6, cx + 7, my + 10, (110, 30, 36), 3)
    elif mouth == "worried":
        p.line([(cx - 14, my + 4), (cx - 4, my - 1), (cx + 4, my + 3), (cx + 14, my - 2)], OL, 4)
    elif mouth == "talk":
        p.ell(cx - 11, my - 5, cx + 11, my + 7, (110, 30, 36), 3)
    else:
        p.arc(cx - 15, my - 12, cx + 15, my + 8, 20, 160, OL, 5)
    if wet:
        for (x, y) in ((cx - 40, cy - 34), (cx + 36, cy - 30), (cx + 46, cy + 10)):
            p.poly([(x, y - 10), (x + 6, y + 2), (x, y + 7), (x - 6, y + 2)], (150, 200, 255), 2)


def head(p, cx, cy, c, mouth="smile", eyes="open", wind=0.0, wet=False):
    """Kopf mit Haaren (Mitte des Kopfes bei cx, cy). wind > 0: Haare wehen nach rechts."""
    hair = c["hair"]
    w = wind * 30
    if c.get("long"):
        p.poly([(cx - 58, cy - 20), (cx - 62 + w * 0.3, cy + 40), (cx - 54 + w, cy + 92), (cx - 20, cy + 70),
                (cx + 20, cy + 70), (cx + 54 + w, cy + 92), (cx + 64 + w * 0.6, cy + 40), (cx + 58, cy - 20)],
               hair, 4)
    p.ell(cx - 52, cy - 58, cx + 52, cy + 62, c["skin"])
    for sx in (-1, 1):
        p.ell(cx + sx * 52 - 9, cy - 4, cx + sx * 52 + 9, cy + 22, c["skin"], 4)
    if c.get("bald"):
        p.poly([(cx - 54, cy + 6), (cx - 52, cy - 22), (cx - 38, cy - 34), (cx - 30, cy - 10), (cx - 42, cy + 10)],
               hair, 3)
        p.poly([(cx + 54, cy + 6), (cx + 52, cy - 22), (cx + 38, cy - 34), (cx + 30, cy - 10), (cx + 42, cy + 10)],
               hair, 3)
        p.arc(cx - 26, cy - 50, cx + 6, cy - 34, 200, 330, (250, 226, 200), 4)
    elif c.get("long"):
        p.poly([(cx - 54, cy - 6), (cx - 50, cy - 40), (cx - 20, cy - 62), (cx + 20, cy - 62), (cx + 50, cy - 40),
                (cx + 54, cy - 6), (cx + 30, cy - 34), (cx + 4, cy - 44), (cx - 4, cy - 44), (cx - 30, cy - 34)],
               hair, 4)
    else:
        p.poly([(cx - 54, cy - 2), (cx - 52, cy - 38), (cx - 24, cy - 62), (cx + 24, cy - 62), (cx + 52, cy - 38),
                (cx + 54, cy - 2), (cx + 36, cy - 30), (cx, cy - 36), (cx - 36, cy - 30)], hair, 4)
    face(p, cx, cy + 4, c, mouth, eyes, wet)


# ---------------------------------------------------------------- ganze Figur
ARMS = {
    "down": (((76, 196), (66, 250), (64, 300)), ((184, 196), (194, 250), (196, 300))),
    "teach": (((76, 196), (66, 250), (64, 300)), ((184, 196), (226, 170), (236, 116))),
    "command": (((76, 196), (60, 250), (58, 296)), ((184, 196), (240, 150), (290, 104))),
    "scared": (((76, 196), (34, 160), (40, 106)), ((184, 196), (226, 160), (220, 106))),
    "forward": (((76, 196), (110, 244), (150, 254)), ((184, 196), (220, 240), (252, 246))),
    "row": (((76, 196), (150, 250), (196, 262)), ((184, 196), (226, 250), (246, 268))),
    "open": (((76, 196), (40, 236), (24, 270)), ((184, 196), (220, 236), (236, 270))),
    "point": (((76, 196), (66, 250), (64, 300)), ((184, 196), (236, 196), (286, 188))),
    "hold": (((76, 196), (54, 240), (40, 240)), ((184, 196), (206, 240), (220, 240))),
    "cheeks": (((76, 196), (60, 190), (86, 138)), ((184, 196), (200, 190), (174, 138))),
}


def figure(who, pose="down", mouth="smile", eyes="open", wind=0.0, wet=False, s=1.0, bucket=False):
    """Erwachsene Figur in Vorderansicht (Gewand bis zu den Füßen). Anker: Füße Mitte."""
    c = CREW[who]

    def fn(p):
        cx = 130
        w = wind * 30
        p.ell(cx - 54, 396, cx - 8, 414, (120, 86, 56))
        p.ell(cx + 8, 396, cx + 54, 414, (120, 86, 56))
        (la, ra) = ARMS[pose]
        robe = c["robe"]
        p.poly([(cx - 52, 182), (cx + 52, 182), (cx + 72 + w, 402), (cx - 72 + w * 0.6, 402)], robe, 5)
        p.line([(cx - 20 + w * 0.2, 290), (cx - 30 + w * 0.5, 398)], tuple(int(v * 0.86) for v in robe), 4)
        p.line([(cx + 22 + w * 0.3, 290), (cx + 34 + w * 0.7, 398)], tuple(int(v * 0.86) for v in robe), 4)
        p.rect(cx - 58, 262, cx + 58, 282, c["belt"], 4, r=6)
        if c.get("sash"):
            p.poly([(cx + 40, 182), (cx + 58, 196), (cx - 38, 292), (cx - 56, 280)], c["sash"], 4)
            p.poly([(cx - 52, 282), (cx - 30, 282), (cx - 44 + w * 0.5, 360), (cx - 64 + w * 0.5, 352)], c["sash"],
                   4)
        p.ell(cx - 22, 152, cx + 22, 196, c["skin"], 4)
        for arm, side in ((la, -1), (ra, 1)):
            limb(p, list(arm), robe, 30)
            hand(p, arm[-1][0], arm[-1][1], c["skin"], 14)
        if bucket:
            hx = (la[-1][0] + ra[-1][0]) / 2
            p.poly([(hx - 34, 244), (hx + 34, 244), (hx + 26, 300), (hx - 26, 300)], (150, 110, 70), 4)
            p.line([(hx - 30, 262), (hx + 30, 262)], (110, 80, 50), 4)
            p.ell(hx - 30, 236, hx + 30, 252, (110, 170, 230), 3)
        head(p, cx, 104, c, mouth, eyes, wind, wet)
        if pose == "command":
            p.line([(296, 96), (302, 84)], OL, 4)
    return spr(("fig", who, pose, mouth, eyes, round(wind, 2), wet, bucket), 330, 420, 130, 410, fn, s)


def upper(who, pose="down", mouth="smile", eyes="open", wind=0.0, wet=False, s=1.0):
    """Brustbild (für Nahaufnahmen): Kopf + Oberkörper, Anker unten Mitte."""
    c = CREW[who]

    def fn(p):
        cx = 170
        robe = c["robe"]
        w = wind * 30
        p.poly([(cx - 118, 524), (cx - 104, 300), (cx - 92, 220), (cx - 52, 190), (cx + 52, 190), (cx + 92, 220),
                (cx + 104 + w, 300), (cx + 118 + w, 524)], robe, 5)
        p.line([(cx - 60, 330), (cx - 70, 524)], tuple(int(v * 0.88) for v in robe), 4)
        p.line([(cx + 64, 330), (cx + 76, 524)], tuple(int(v * 0.88) for v in robe), 4)
        if c.get("sash"):
            p.poly([(cx + 34, 192), (cx + 60, 200), (cx - 66, 420), (cx - 96, 404)], c["sash"], 4)
        p.ell(cx - 24, 160, cx + 24, 204, c["skin"], 4)
        (la, ra) = ARMS[pose]
        if pose not in ("down",):
            for arm in (la, ra):
                pts = [(x + 40, y + 8) for x, y in arm]
                if pose == "teach" and arm is la or pose in ("command", "point") and arm is la:
                    continue
                limb(p, pts, robe, 30)
                hand(p, pts[-1][0], pts[-1][1], c["skin"], 14)
        head(p, cx, 110, c, mouth, eyes, wind, wet)
    return spr(("up", who, pose, mouth, eyes, round(wind, 2), wet), 340, 520, 170, 520, fn, s)


def sleeper(s=1.0, eyes="closed", mouth="smile"):
    """Jesus schläft hinten im Boot auf einem Kissen (liegend, Kopf links)."""
    c = JESUS

    def fn(p):
        p.rect(10, 70, 120, 126, (226, 214, 180), 5, r=24)
        p.line([(30, 84), (100, 84)], (200, 186, 150), 3)
        p.poly([(90, 104), (130, 78), (330, 80), (356, 110), (330, 134), (100, 134)], c["robe"], 5)
        p.poly([(150, 80), (176, 80), (148, 134), (122, 134)], c["sash"], 4)
        p.ell(320, 108, 352, 132, (120, 86, 56))
        p.poly([(24, 52), (18, 92), (40, 122), (104, 118), (112, 70), (80, 40)], c["hair"], 4)
        p.ell(30, 30, 118, 118, c["skin"])
        p.poly([(36, 56), (50, 30), (94, 24), (116, 50), (100, 44), (60, 44)], c["hair"], 3)
        p.poly([(40, 86), (50, 112), (80, 124), (108, 108), (112, 84), (92, 98), (74, 100), (58, 96)], c["beard"], 3)
        for ex in (62, 92):
            if eyes == "closed":
                p.arc(ex - 9, 62, ex + 9, 76, 20, 160, OL, 4)
            else:
                p.ell(ex - 8, 58, ex + 8, 76, WHITE, 3)
                p.ell(ex - 4, 63, ex + 4, 72, (40, 30, 28), 0)
        if mouth == "smile":
            p.arc(64, 84, 92, 100, 20, 160, OL, 4)
        else:
            p.ell(70, 86, 84, 98, (110, 30, 36), 3)
    return spr(("sleep", eyes, mouth), 370, 150, 185, 140, fn, s)


def villager_back(robe=(170, 120, 80), cloth=(230, 220, 200), s=1.0, kid=False):
    """Zuhörer von hinten (am Ufer)."""
    def fn(p):
        cx = 80
        top = 120 if kid else 70
        p.poly([(cx - 46, top + 70), (cx + 46, top + 70), (cx + 60, 300), (cx - 60, 300)], robe, 5)
        p.ell(cx - 44, top, cx + 44, top + 88, (200, 160, 120) if kid else cloth, 5)
        if not kid:
            p.poly([(cx - 44, top + 40), (cx - 50, top + 100), (cx + 50, top + 100), (cx + 44, top + 40)], cloth, 4)
            p.line([(cx - 44, top + 34), (cx + 44, top + 34)], tuple(int(v * 0.8) for v in robe), 6)
        else:
            p.ell(cx - 44, top, cx + 44, top + 70, (60, 40, 28), 4)
    return spr(("vback", robe, cloth, kid), 160, 304, 80, 300, fn, s)


# ---------------------------------------------------------------- Boot
WOOD, WOOD_D, WOOD_L = (160, 106, 62), (118, 76, 44), (196, 140, 86)
SAIL = (240, 232, 210)


def hull(s=1.0, wet=0.0):
    """Holzboot (Seitenansicht), Bug links, Heck rechts. Anker: Wasserlinie Mitte (480, 240)."""
    def fn(p):
        top = [(40, 96), (140, 140), (300, 158), (480, 162), (660, 158), (800, 140), (900, 90)]
        bot = [(880, 150), (820, 220), (660, 258), (480, 268), (300, 258), (140, 220), (70, 150)]
        p.poly(top + bot, WOOD, 6)
        for k in (1, 2, 3):
            pts = [(x + (6 * k if x < 480 else -6 * k), y + 28 * k) for x, y in top[1:-1]]
            p.line(pts, WOOD_D, 4)
        p.line(top, WOOD_L, 10)
        p.line(top, OL, 3)
        for x in (220, 480, 740):
            p.ell(x - 9, 176, x + 9, 194, WOOD_D, 3)
        if wet > 0:
            p.poly([(150, 228), (300, 254), (480, 262), (660, 254), (810, 224), (800, 238), (660, 266), (480, 276),
                    (300, 266), (160, 240)], (96, 66, 40), 0)
        p.poly([(24, 92), (40, 96), (70, 150), (50, 140)], WOOD_D, 4)
    return spr(("hull", round(wet, 1)), 940, 300, 480, 240, fn, s)


def rig(sail=1.0, flap=0.0, s=1.0):
    """Mast mit Segel. sail 0 = eingeholt, 1 = gesetzt; flap = Flattern im Sturm."""
    def fn(p):
        p.line([(470, 230), (470, 10)], OL, 16)
        p.line([(470, 230), (470, 10)], WOOD_D, 10)
        p.line([(470, 40), (760, 70)], OL, 10)
        p.line([(470, 40), (760, 70)], WOOD_D, 5)
        p.line([(470, 12), (120, 150)], (90, 80, 70), 3)
        p.line([(470, 12), (860, 120)], (90, 80, 70), 3)
        if sail > 0.05:
            b = 60 * sail
            f = flap * 40
            pts = [(478, 44), (760, 72), (740 + f, 72 + 120 * sail), (600 + f * 1.5, 74 + 150 * sail + b * 0.2),
                   (478, 74 + 140 * sail)]
            p.poly(pts, SAIL, 5)
            p.line([(560, 60), (548 + f, 64 + 140 * sail)], (220, 210, 186), 3)
            p.line([(650, 66), (636 + f * 1.3, 70 + 140 * sail)], (220, 210, 186), 3)
        else:
            p.rect(476, 40, 760, 62, SAIL, 4, r=10)
    return spr(("rig", round(sail, 2), round(flap, 2)), 940, 240, 480, 230, fn, s)


def cushion(s=1.0):
    def fn(p):
        p.rect(4, 8, 116, 56, (226, 214, 180), 5, r=24)
    return spr(("cushion",), 120, 64, 60, 56, fn, s)


# ---------------------------------------------------------------- Himmel und Wetter
def stars_layer(n=140, seed=3):
    import random
    rnd = random.Random(seed)
    img = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
    p = Pen(img, 1)
    for _ in range(n):
        x, y = rnd.uniform(0, VW), rnd.uniform(0, VH * 0.5)
        r = rnd.choice((1.5, 2, 2.5, 3.5))
        p.ell(x - r, y - r, x + r, y + r, (255, 250, 220), 0)
    return img


def cloud(w=420, dark=False, s=1.0):
    def fn(p):
        col = (70, 74, 92) if dark else (250, 246, 240)
        sh = (52, 54, 70) if dark else (226, 220, 214)
        f = w / 420
        blobs = ((90, 120, 70), (190, 90, 92), (300, 110, 76), (360, 140, 54))
        for (x, y, r) in blobs:
            p.ell((x - r) * f, (y - r) * f, (x + r) * f, (y + r) * f, col, 5)
        p.rect(40 * f, 120 * f, 400 * f, 196 * f, col, 5, r=int(36 * f))
        for (x, y, r) in blobs:
            p.ell((x - r + 4) * f, (y - r + 4) * f, (x + r - 4) * f, (y + r - 4) * f, col, 0)
        p.rect(44 * f, 124 * f, 396 * f, 192 * f, col, 0, r=int(32 * f))
        p.rect(60 * f, 170 * f, 380 * f, 190 * f, sh, 0, r=int(10 * f))
    return spr(("cloud", w, dark), w, int(w * 0.5), w // 2, int(w * 0.46), fn, s)


def bolt(seed=1, s=1.0):
    import random

    def fn(p):
        rnd = random.Random(seed)
        x, y = 60, 0
        pts = [(x, y)]
        while y < 560:
            y += rnd.uniform(50, 90)
            x += rnd.uniform(-46, 46)
            pts.append((x, y))
        left = [(px - 10, py) for px, py in pts]
        right = [(px + 10, py) for px, py in pts][::-1]
        p.poly(left + right, (255, 250, 200), 5)
    return spr(("bolt", seed), 140, 600, 60, 0, fn, s)


def hills(col=(150, 140, 110), far=(176, 164, 136)):
    """Hügel am anderen Ufer (für Abendszenen)."""
    def fn(p):
        p.poly([(0, 120), (160, 50), (330, 96), (520, 30), (700, 90), (880, 40), (1080, 100), (1080, 200), (0, 200)],
               far, 0)
        p.poly([(0, 160), (220, 100), (420, 150), (640, 96), (860, 150), (1080, 120), (1080, 200), (0, 200)], col, 0)
    return spr(("hills", col, far), 1080, 200, 0, 200, fn)
