#!/usr/bin/env python3
"""Comic-Figuren, Stadion, Logo und Requisiten für "FC BUNES – DAS VEREINSVIDEO" (Hochformat 1080x1920)."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import toon_people as tp
from toon_engine import Pen, Spr, font

VW, VH = 1080, 1920
BLUE = (34, 84, 176)
BLUE_D = (20, 54, 122)
YEL = (250, 206, 40)
WHITE = (250, 250, 248)
GREY = (176, 178, 190)
SKIN = (246, 206, 170)
DARK = (34, 38, 56)
CLOUD = (78, 84, 104)
GRASS = (70, 148, 70)
GRASS_L = (84, 170, 84)
SKINS = [(246, 206, 170), (224, 172, 130), (176, 124, 88), (120, 80, 56), (252, 222, 190)]
HAIRS = [(60, 40, 28), (30, 22, 16), (200, 160, 90), (120, 70, 40), (226, 90, 60), (210, 210, 214)]
CONF = [BLUE, YEL, WHITE, (110, 170, 240)]

_S = {}
_ARENA = {}


# ---------------------------------------------------------------- Hilfen
def spr(key, w, h, ax, ay, fn, s=1.0):
    """Sprite in doppelter Auflösung gezeichnet (mit Cache)."""
    k2 = (key, round(s, 3))
    if k2 not in _S:
        if len(_S) > 1500:
            _S.clear()
        big = Image.new("RGBA", (max(2, int(w * 2 * s)), max(2, int(h * 2 * s))), (0, 0, 0, 0))
        fn(Pen(big, 2 * s))
        _S[k2] = Spr(big.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS), ax * s, ay * s)
    return _S[k2]


def fit_size(txt, size, maxw=980, w="Black"):
    """Schriftgröße so verkleinern, dass der Text in maxw passt."""
    size = int(size)
    while size > 20 and font(size, w).getlength(txt) > maxw:
        size -= 2
    return size


def _pent(x, y, rr, ph):
    return [(x + rr * math.cos(ph + k * 2 * math.pi / 5), y + rr * math.sin(ph + k * 2 * math.pi / 5))
            for k in range(5)]


def _draw_ball(p, x, y, r):
    p.ell(x - r, y - r, x + r, y + r, WHITE, max(2, int(r / 10)))
    p.poly(_pent(x, y, r * 0.36, -math.pi / 2), DARK, 0)
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        p.poly(_pent(x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a), r * 0.2, a), DARK, 0)


def limb(p, pts, col, w=28):
    p.line(pts, DARK, w + 8)
    p.line(pts, col, w)


def hand(p, x, y, col=SKIN, r=15):
    p.ell(x - r, y - r, x + r, y + r, col, 4)


# ---------------------------------------------------------------- Gesicht und Körper (Figuren 260x350, Füße bei 130/344)
def face(p, cx, cy, mouth="smile", eyes="big", glasses=False, mdy=0.0, blush=True):
    """Comic-Gesicht mit großen Augen; (cx, cy) = Mitte zwischen den Augen."""
    for sx in (-1, 1):
        ex = cx + sx * 22
        if eyes == "closed":
            p.arc(ex - 11, cy - 4, ex + 11, cy + 12, 20, 160, DARK, 4)
        elif eyes == "happy":
            p.arc(ex - 12, cy - 8, ex + 12, cy + 12, 200, 340, DARK, 5)
        else:
            k = 1.25 if eyes == "wide" else 1.0
            p.ell(ex - 13 * k, cy - 14 * k, ex + 13 * k, cy + 14 * k, WHITE, 3)
            p.ell(ex - 7 * k, cy - 6 * k, ex + 7 * k, cy + 9 * k, (30, 30, 40), 0)
            p.ell(ex - 3, cy - 7, ex + 1, cy - 3, WHITE, 0)
    if glasses:
        for sx in (-1, 1):
            ex = cx + sx * 22
            p.ell(ex - 19, cy - 19, ex + 19, cy + 19, None, 5)
        p.line([(cx - 3, cy - 2), (cx + 3, cy - 2)], DARK, 5)
    if blush:
        for sx in (-1, 1):
            p.ell(cx + sx * 38 - 9, cy + 18, cx + sx * 38 + 9, cy + 30, (250, 150, 150), 0)
    my = cy + 34 + mdy
    if mouth == "smile":
        p.arc(cx - 16, my - 10, cx + 16, my + 10, 15, 165, DARK, 4)
    elif mouth == "grin":
        p.ell(cx - 18, my - 8, cx + 18, my + 14, (120, 34, 44), 4)
        p.rect(cx - 13, my - 6, cx + 13, my + 1, WHITE, 0, r=3)
    elif mouth == "open":
        p.ell(cx - 11, my - 4, cx + 11, my + 12, (120, 34, 44), 3)
    elif mouth == "o":
        p.ell(cx - 7, my - 4, cx + 7, my + 9, (120, 34, 44), 3)
    elif mouth == "shout":
        p.ell(cx - 16, my - 8, cx + 16, my + 18, (120, 34, 44), 4)
        p.ell(cx - 8, my + 6, cx + 8, my + 16, (240, 110, 120), 0)
    elif mouth == "worry":
        p.line([(cx - 14, my + 8), (cx - 5, my + 2), (cx + 5, my + 8), (cx + 14, my + 2)], DARK, 4)
    elif mouth == "flat":
        p.line([(cx - 12, my + 4), (cx + 12, my + 4)], DARK, 4)


ARMS = {
    "stand": ([(70, 190), (54, 238), (50, 262)], [(190, 190), (206, 238), (210, 262)]),
    "wave": ([(70, 190), (54, 238), (50, 262)], [(190, 190), (216, 124), (228, 78)]),
    "up": ([(70, 190), (44, 130), (42, 72)], [(190, 190), (216, 130), (218, 72)]),
    "hold": ([(70, 190), (96, 230), (118, 244)], [(190, 190), (164, 230), (142, 244)]),
    "speak": ([(70, 190), (54, 238), (50, 262)], [(190, 190), (228, 150), (244, 120)]),
}


def draw_arms(p, pose, sleeve):
    L, R = ARMS[pose]
    limb(p, L, sleeve, 28)
    limb(p, R, sleeve, 28)
    hand(p, L[-1][0], L[-1][1])
    hand(p, R[-1][0], R[-1][1])


def legs(p, col, shoe):
    p.rect(86, 262, 126, 330, col, 4, r=8)
    p.rect(134, 262, 174, 330, col, 4, r=8)
    p.ell(68, 322, 128, 344, shoe, 4)
    p.ell(132, 322, 192, 344, shoe, 4)


def praesident(pose="stand", mouth="smile", eyes="big", s=1.0):
    """Der Präsident: Brille, graue Haare, blaue Vereinsjacke mit gelbem Abzeichen."""
    def fn(p):
        legs(p, (52, 58, 80), (40, 36, 44))
        draw_arms(p, pose, BLUE)
        p.rect(64, 170, 196, 272, BLUE, 5, r=26)
        p.poly([(106, 176), (154, 176), (130, 226)], WHITE, 3)
        p.poly([(123, 186), (137, 186), (141, 232), (130, 250), (119, 232)], YEL, 3)
        p.poly([(158, 200), (180, 200), (180, 224), (169, 238), (158, 224)], YEL, 3)
        p.ell(80, 52, 180, 168, SKIN, 4)
        p.poly([(78, 112), (76, 70), (98, 56), (98, 76), (84, 96)], GREY, 3)
        p.poly([(182, 112), (184, 70), (162, 56), (162, 76), (176, 96)], GREY, 3)
        face(p, 130, 104, mouth, eyes, glasses=True)
    return spr(("praes", pose, mouth, eyes), 260, 350, 130, 344, fn, s)


def baecker(pose="stand", mouth="grin", eyes="big", prop=None, s=1.0):
    """Der Bäcker: weiße Jacke, hohe Bäckermütze, Schnurrbart, blau-gelbes Halstuch."""
    def fn(p):
        legs(p, (60, 60, 74), (110, 70, 44))
        draw_arms(p, pose, WHITE)
        p.rect(64, 170, 196, 272, WHITE, 5, r=26)
        for y in (196, 228, 258):
            p.ell(124, y - 5, 136, y + 5, DARK, 0)
        p.poly([(98, 172), (162, 172), (130, 214)], BLUE, 4)
        p.poly([(122, 200), (138, 200), (146, 240), (130, 254), (114, 240)], YEL, 3)
        if prop == "bread":
            p.ell(96, 222, 164, 258, (206, 140, 66), 4)
            for k in range(3):
                p.line([(112 + k * 16, 232), (120 + k * 16, 246)], (160, 96, 40), 3)
        p.ell(80, 52, 180, 168, SKIN, 4)
        p.rect(90, 30, 170, 52, WHITE, 4, r=8)
        p.ell(84, 0, 176, 40, WHITE, 4)
        p.rect(90, 40, 170, 50, BLUE, 0, r=3)
        face(p, 130, 104, mouth, eyes, mdy=14)
        p.poly([(98, 124), (124, 118), (130, 126), (136, 118), (162, 124), (150, 140), (130, 132), (110, 140)],
               (110, 66, 40), 3)
    return spr(("baeck", pose, mouth, eyes, prop), 260, 350, 130, 344, fn, s)


def twins(frame=0, cheer=True):
    """Die Zwillinge: Kinder im blau-gelben Trikot (gleiche Figur, Nummer 7)."""
    return tp.kid((240, 200, 165), (60, 40, 25), "7", frame, cheer=cheer)


def plate(lines, s=1.0):
    """Namensschild (weiß mit schwarzer Kontur), so viele Zeilen wie nötig."""
    size = min(fit_size(t, 52, 250) for t in lines)
    h = 36 + 74 * len(lines)

    def fn(p):
        p.rect(6, 6, 294, h - 6, WHITE, 8, r=26)
        for i, ln in enumerate(lines):
            p.text(150, 40 + i * 74, ln, size, BLUE if i else DARK)
    return spr(("plate", tuple(lines)), 300, h, 150, h / 2, fn, s)


# ---------------------------------------------------------------- Logo, Schilder, Tickets, Karten
def logo(s=1.0):
    """Blau-gelbes Vereinswappen mit Fußball in der Mitte und Band 'FC BUNES'."""
    def fn(p):
        sh = [(30, 30), (610, 30), (610, 380), (320, 690), (30, 380)]
        p.poly(sh, BLUE, 0)
        p.poly([(320, 30), (610, 30), (610, 380), (320, 690)], YEL, 0)
        p.line(sh + [sh[0]], DARK, 16)
        p.line([(320, 30), (320, 690)], DARK, 10)
        _draw_ball(p, 320, 370, 126)
        p.rect(0, 616, 640, 712, BLUE_D, 10, r=24)
        p.text(320, 664, "FC BUNES", 78, YEL)
    return spr(("logo",), 640, 720, 320, 360, fn, s)


def board(text, w=640, h=170, s=1.0):
    """Stadionschild mit gelber Schrift."""
    size = fit_size(text, 112, w - 60)

    def fn(p):
        p.rect(8, 8, w - 8, h - 8, BLUE_D, 10, r=26)
        p.text(w / 2, h / 2, text, size, YEL)
    return spr(("board", text, w, h, size), w, h, w / 2, h / 2, fn, s)


def kreis(s=1.0):
    def fn(p):
        p.rect(6, 10, 514, 120, BLUE_D, 10, r=30)
        p.text(260, 65, "KREISLIGA", fit_size("KREISLIGA", 80, 470), YEL)
    return spr(("kreis",), 520, 130, 260, 65, fn, s)


def spieltag(nv, ball_x=None, s=1.0):
    """Spieltagskarte zum Aufhängen: nv = Anzahl sichtbarer Zeilen, ball_x = Ball (Kartenkoordinaten)."""
    rows = [("SONNTAG", BLUE, 92, 300), ("1. SPIEL", DARK, 84, 470), ("FC BUNES", BLUE, 104, 650)]

    def fn(p):
        p.rect(20, 20, 680, 920, WHITE, 12, r=44, ol=BLUE)
        p.rect(20, 20, 680, 178, BLUE, 12, r=44, ol=BLUE)
        p.text(350, 100, "SPIELTAG", 84, YEL)
        for txt, col, size, y in rows[:nv]:
            p.text(350, y, txt, fit_size(txt, size, 600), col)
        if ball_x is not None:
            _draw_ball(p, ball_x, 800, 58)
    return spr(("spiel", nv, None if ball_x is None else round(ball_x / 8)), 700, 940, 350, 0, fn, s)


def profil(on=False, s=1.0):
    """FC-BUNES-Profil mit FOLLOW-Knopf (on = gedrückt, dann GEFOLGT)."""
    def fn(p):
        p.rect(10, 10, 590, 630, WHITE, 10, r=50, ol=DARK)
        p.rect(10, 10, 590, 180, BLUE, 10, r=50, ol=DARK)
        p.ell(42, 44, 152, 154, WHITE, 6)
        _draw_ball(p, 97, 99, 42)
        p.text(370, 84, "FC BUNES", 74, WHITE)
        p.text(370, 140, "KREISLIGA", 38, YEL)
        p.text(300, 262, "1 FOLLOWER", 60, DARK)
        p.rect(60, 430, 540, 560, YEL if on else BLUE, 8, r=34, ol=DARK)
        if on:
            p.line([(118, 496), (144, 522), (196, 462)], DARK, 12)
            p.text(350, 496, "GEFOLGT", 62, DARK)
        else:
            p.text(300, 496, "FOLLOW", 66, WHITE)
    return spr(("profil", on), 600, 640, 300, 320, fn, s)


def ticket(s=1.0):
    """Gelbes FC-BUNES-Ticket mit ausgeschnittenen Kerben."""
    def fn(p):
        p.rect(8, 8, 352, 152, YEL, 8, r=22, ol=DARK)
        p.ell(-12, 66, 12, 94, (0, 0, 0, 0), 0)
        p.ell(348, 66, 372, 94, (0, 0, 0, 0), 0)
        p.text(180, 62, "FC BUNES", 54, BLUE)
        p.text(180, 116, "EINTRITT · 1", 30, DARK, "ExtraBold")
    return spr(("ticket",), 360, 160, 180, 80, fn, s)


def cashbox(on=False, s=1.0):
    """Vereinskasse mit Display '50 €' (on = Display leuchtet)."""
    def fn(p):
        p.rect(18, 70, 322, 280, BLUE, 8, r=26, ol=DARK)
        p.rect(10, 22, 330, 96, BLUE_D, 8, r=18, ol=DARK)
        p.text(170, 58, "VEREINSKASSE", 30, YEL)
        p.rect(64, 126, 276, 206, (20, 24, 40), 6, r=14, ol=DARK)
        p.text(170, 166, "50 €", 62, (120, 255, 150) if on else (60, 72, 90))
        p.rect(110, 226, 230, 240, DARK, 0, r=6)
    return spr(("cash", on), 340, 290, 170, 280, fn, s)


def qcard(lines, icon, size, s=1.0):
    """Frage-Karte mit Symbol: 'ball', 'goal' oder 'q'."""
    def fn(p):
        p.rect(12, 12, 318, 408, WHITE, 10, r=34, ol=BLUE)
        if icon == "ball":
            _draw_ball(p, 165, 92, 44)
        elif icon == "goal":
            p.rect(102, 60, 228, 126, WHITE, 6, ol=DARK)
            for x in range(118, 228, 18):
                p.line([(x, 66), (x, 120)], GREY, 2)
            for y in range(78, 126, 16):
                p.line([(108, y), (222, y)], GREY, 2)
        else:
            p.ell(115, 40, 215, 140, YEL, 6)
            p.text(165, 92, "?", 96, DARK)
        for i, ln in enumerate(lines):
            p.text(165, 220 + i * 78, ln, size, BLUE)
    return spr(("qcard", tuple(lines), icon, size), 330, 420, 165, 210, fn, s)


def star(s=1.0):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = 80 if k % 2 == 0 else 34
        pts.append((100 + rr * math.cos(a), 100 + rr * math.sin(a)))
    return spr(("star",), 200, 200, 100, 100, lambda p: p.poly(pts, YEL, 8), s)


def finger(s=1.0):
    """Comic-Zeigefinger (Spitze oben, Anker an der Fingerspitze)."""
    def fn(p):
        p.rect(30, 110, 126, 236, SKIN, 5, r=46)
        p.rect(60, 8, 96, 150, SKIN, 5, r=18)
    return spr(("finger",), 192, 240, 78, 14, fn, s)


def raincloud(s=1.0):
    def fn(p):
        for (x, y, r) in ((92, 72, 52), (168, 52, 64), (246, 74, 50)):
            p.ell(x - r, y - r, x + r, y + r, CLOUD, 5)
        p.rect(38, 74, 292, 124, CLOUD, 5, r=24)
    return spr(("rcloud",), 300, 130, 150, 100, fn, s)


# ---------------------------------------------------------------- Stadion (einmal gezeichnet, dann kopiert)
def _make_arena():
    rnd = random.Random(11)
    top, bot = (28, 34, 60), (116, 122, 150)
    y = np.linspace(0, 1, 800, dtype=np.float32)[:, None]
    sky = np.array(top, np.float32) + (np.array(bot, np.float32) - np.array(top, np.float32)) * y
    arr = np.empty((VH, VW, 3), np.float32)
    arr[:800] = sky[:, None, :]
    arr[800:] = np.array(GRASS, np.float32)
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    for x in (120, 960):
        d.rectangle([x - 9, 120, x + 9, 640], fill=(62, 66, 80, 255))
        d.rounded_rectangle([x - 56, 78, x + 56, 130], 12, fill=(78, 84, 104, 255), outline=DARK + (255,), width=4)
        for j in range(5):
            cx = x - 42 + j * 21
            d.ellipse([cx - 9, 92, cx + 9, 110], fill=(255, 246, 206, 255))
    d.polygon([(20, 470), (1060, 470), (1040, 548), (40, 548)], fill=(40, 58, 92, 255), outline=DARK + (255,))
    d.rectangle([40, 548, 1040, 566], fill=YEL + (255,))
    for r in range(20):
        y0 = 566 + r * 19
        y1 = y0 + 17
        base = BLUE if r % 2 == 0 else (60, 112, 204)
        d.rectangle([24 - r * 3, y0, 1056 + r * 3, y1], fill=base + (255,))
        for x in range(30 - r * 3, 1050 + r * 3, 22):
            if rnd.random() < 0.6:
                d.pieslice([x + 1, y0 - 12, x + 17, y0 + 4], 180, 360, fill=rnd.choice(HAIRS) + (255,))
                d.ellipse([x + 1, y0 - 6, x + 17, y0 + 10], fill=rnd.choice(SKINS) + (255,))
            if rnd.random() < 0.12:
                d.rectangle([x + 3, y0 - 18, x + 13, y0 + 2], fill=YEL + (255,))
    for x in range(0, VW, 90):
        d.rectangle([x, 950, x + 45, 976], fill=YEL + (255,))
        d.rectangle([x + 45, 950, x + 90, 976], fill=BLUE + (255,))
    for k, y in enumerate(range(976, VH, 120)):
        if k % 2:
            d.rectangle([0, y, VW, y + 119], fill=GRASS_L + (255,))
    white = (250, 250, 248, 255)
    d.rectangle([50, 1010, 1030, 1880], outline=white, width=8)
    d.line([(50, 1445), (1030, 1445)], fill=white, width=8)
    d.ellipse([540 - 130, 1445 - 130, 540 + 130, 1445 + 130], outline=white, width=8)
    d.rectangle([420, 1000, 660, 1044], outline=white, width=8)
    glow = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for x in (120, 960):
        gd.polygon([(x - 50, 120), (x + 50, 120), (x + 330, 1000), (x - 330, 1000)], fill=(255, 240, 200, 46))
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    return Image.alpha_composite(img, glow)


def arena():
    if "img" not in _ARENA:
        _ARENA["img"] = _make_arena()
    return _ARENA["img"].copy()


# ---------------------------------------------------------------- Regen, Konfetti
def rain(img, t, n=220, seed=3, ang=0.28, length=56, speed=1900.0):
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(seed)
    for _ in range(n):
        x0, y0 = rnd.uniform(-200, VW + 200), rnd.uniform(0, VH)
        sp = speed * rnd.uniform(0.8, 1.2)
        y = (y0 + t * sp) % (VH + 200) - 100
        x = (x0 + t * sp * ang) % (VW + 400) - 200
        d.line([(x, y), (x - length * ang, y - length)], fill=(206, 220, 244, 150), width=3)


def confetti(img, t, t0, n=130, seed=7):
    if t < t0:
        return
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    el = t - t0
    for i in range(n):
        x0 = rnd.uniform(0, VW)
        sp = rnd.uniform(220, 460)
        ph = rnd.uniform(0, 1)
        y = (-80 + el * sp + ph * (VH + 160)) % (VH + 160) - 80
        x = x0 + 46 * math.sin(el * 2.4 + i * 0.7)
        a = el * rnd.uniform(3, 8) + i
        w, h = rnd.uniform(12, 20), rnd.uniform(7, 12)
        corners = []
        for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
            corners.append((x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a)))
        d.polygon(corners, fill=CONF[i % len(CONF)])
