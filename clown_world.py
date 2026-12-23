#!/usr/bin/env python3
"""Schauplätze für "Pipo" (Pixel-Art). Jede Funktion liefert (Grund-Bild, Leucht-Ebene, Infos)."""
import random

from PIL import Image, ImageDraw

from clown_sprites import mini_pipo
from px_engine import VH, px_text, px_width


def _new(ww, col):
    base = Image.new("RGB", (ww, VH), col)
    em = Image.new("RGBA", (ww, VH), (0, 0, 0, 0))
    return base, em, ImageDraw.Draw(base), ImageDraw.Draw(em)


def _floor(d, ww, y0, a, b, tw=8, th=4):
    for yy in range(y0, VH, th):
        for xx in range(0, ww, tw):
            d.rectangle([xx, yy, xx + tw - 1, yy + th - 1], fill=a if ((xx // tw) + (yy // th)) % 2 else b)


def aussen():
    ww = 420
    base, em, d, e = _new(ww, (0, 0, 0))
    rnd = random.Random(1)
    for y in range(VH):
        f = y / VH
        d.line([(0, y), (ww, y)], fill=(int(12 + 30 * f), int(14 + 24 * f), int(34 + 40 * f)))
    for _ in range(70):
        b = rnd.choice((120, 170, 230))
        e.point((rnd.randrange(ww), rnd.randrange(70)), fill=(b, b, b, 255))
    e.ellipse([330, 10, 344, 24], fill=(230, 230, 220, 255))
    for tx in (20, 70, 150):
        d.rectangle([tx - 2, 96, tx + 2, 134], fill=(30, 22, 18))
        d.ellipse([tx - 20, 54, tx + 20, 104], fill=(14, 26, 20))
    bx0 = 210
    d.rectangle([bx0, 36, ww, 134], fill=(72, 66, 84))
    for _ in range(40):
        x, y = rnd.randint(bx0, ww), rnd.randint(40, 130)
        d.rectangle([x, y, x + rnd.randint(2, 8), y + rnd.randint(4, 14)], fill=(60, 54, 70))
    d.rectangle([bx0 - 4, 30, ww, 36], fill=(46, 40, 54))
    px_text(d, 236, 18, "KINDERLAND", (126, 116, 86), 2)
    d.rectangle([236 + 4 * 8, 18, 236 + 4 * 8 + 6, 28], fill=(12, 14, 34))   # ein Buchstabe fehlt
    for wx in (230, 262, 348, 382):
        d.rectangle([wx, 56, wx + 20, 84], fill=(20, 20, 26))
        for k in range(3):
            d.rectangle([wx - 2, 60 + k * 9, wx + 22, 63 + k * 9], fill=(110, 78, 50))
    d.rectangle([296, 92, 326, 134], fill=(8, 8, 10))
    d.rectangle([296, 92, 309, 134], fill=(60, 70, 90))
    d.line([(318, 92), (326, 126)], fill=(60, 70, 90), width=3)
    px_text(d, 297, 85, "EINGANG", (150, 150, 140))
    for gx, col in ((236, (200, 60, 160)), (360, (60, 200, 220)), (392, (230, 200, 40))):
        for k in range(6):
            d.line([(gx + k * 3, 104 + (k % 2) * 6), (gx + k * 3 + 4, 100 + (k % 3) * 5)], fill=col)
    d.rectangle([0, 134, ww, VH], fill=(34, 40, 30))
    for xx in range(0, ww, 3):
        d.line([(xx, 134), (xx + rnd.randint(-1, 1), 130 + rnd.randint(0, 3))], fill=(40, 60, 36))
    d.rectangle([0, 146, ww, 152], fill=(70, 66, 60))
    for xx in range(0, 200, 4):
        if not 118 <= xx <= 136:
            d.line([(xx, 96), (xx + 4, 134)], fill=(120, 124, 130))
            d.line([(xx + 4, 96), (xx, 134)], fill=(120, 124, 130))
    d.line([(0, 96), (200, 96)], fill=(150, 150, 156), width=2)
    for px_ in (0, 60, 116, 140, 198):
        d.rectangle([px_, 92, px_ + 1, 134], fill=(150, 150, 156))
    d.rectangle([34, 104, 70, 120], fill=(230, 230, 220))
    px_text(d, 37, 106, "BETRETEN", (200, 30, 30))
    px_text(d, 37, 113, "VERBOTEN", (200, 30, 30))
    return base, em, dict(ww=ww, neon=(258, 4), door=(296, 326), hole=127)


def halle():
    ww = 360
    base, em, d, e = _new(ww, (62, 54, 70))
    d.rectangle([0, 0, ww, 16], fill=(28, 26, 32))
    rnd = random.Random(2)
    for x in range(0, ww, 20):
        d.rectangle([x, 14, x + 18, 16], fill=(44, 40, 48))
        if rnd.random() < 0.3:
            d.rectangle([x + 2, 16, x + 12, 20], fill=(20, 18, 22))
            d.line([(x + 6, 16), (x + 4 + rnd.randint(0, 6), 40)], fill=(30, 30, 30))
    for i, col in enumerate(((150, 60, 60), (160, 140, 50), (60, 120, 70), (60, 80, 150))):
        d.rectangle([0, 56 + i * 3, ww, 58 + i * 3], fill=col)
    _floor(d, ww, 130, (72, 62, 54), (60, 52, 46))
    d.rectangle([40, 84, 110, 130], fill=(112, 82, 60))
    d.rectangle([48, 60, 102, 84], fill=(24, 24, 30))
    for k in range(6):
        d.line([(50 + k * 9, 60), (50 + k * 9, 84)], fill=(140, 140, 146))
    px_text(d, 64, 50, "KASSE", (230, 220, 200))
    for px_ in (140, 200):
        d.rectangle([px_, 26, px_ + 30, 76], fill=(230, 210, 120))
        d.rectangle([px_ + 2, 28, px_ + 28, 74], fill=(90, 160, 210))
        mini_pipo(d, px_ + 15, 46, 2)
        px_text(d, px_ + 7, 66, "PIPO", (230, 40, 40))
    for tx in (250, 262, 274):
        d.rectangle([tx, 104, tx + 2, 130], fill=(150, 150, 160))
        d.line([(tx, 110), (tx + 10, 110)], fill=(150, 150, 160), width=2)
    e.rectangle([330, 22, 346, 30], fill=(40, 200, 96, 255))
    return base, em, dict(ww=ww, standee=310)


def spielhalle():
    ww = 480
    base, em, d, e = _new(ww, (40, 40, 60))
    d.rectangle([0, 0, ww, 10], fill=(22, 22, 30))
    for cx in range(30, ww, 120):
        d.ellipse([cx, 20, cx + 40, 34], fill=(64, 66, 90))
    for i, col in enumerate(((120, 50, 50), (130, 110, 40), (50, 100, 60), (50, 70, 120))):
        d.arc([100 - i * 4, 30 - i * 4, 220 + i * 4, 150 + i * 4], 180, 360, fill=col, width=3)
    for lx in range(60, ww, 110):
        d.line([(lx, 10), (lx, 24)], fill=(30, 30, 30))
        d.rectangle([lx - 5, 24, lx + 5, 27], fill=(70, 70, 80))
    for x in (30, 80, 130, 180):
        d.rectangle([x, 50, x + 3, 136], fill=(200, 50, 50))
    for y, col in ((50, (230, 190, 40)), (88, (60, 110, 200))):
        d.rectangle([30, y, 183, y + 4], fill=col)
    for x in range(34, 180, 6):
        d.line([(x, 92), (x + 6, 130)], fill=(70, 70, 80))
        d.line([(x + 6, 92), (x, 130)], fill=(70, 70, 80))
    d.arc([150, 60, 250, 170], 270, 360, fill=(60, 110, 200), width=7)
    px_text(d, 250, 40, "SPIEL MIT MIR", (170, 20, 24), 2)
    _floor(d, ww, 136, (70, 50, 70), (56, 40, 56), 12, 6)
    x0, x1 = 290, 450
    rb = random.Random(3)
    for _ in range(900):
        bx, by = rb.randint(x0 + 2, x1 - 3), rb.randint(118, 138)
        d.rectangle([bx, by, bx + 1, by + 1],
                    fill=rb.choice(((200, 40, 40), (230, 200, 40), (50, 100, 210), (60, 170, 80))))
    d.rectangle([x0, 112, x0 + 4, 140], fill=(40, 70, 160))
    d.rectangle([x1, 112, x1 + 4, 140], fill=(40, 70, 160))
    d.rectangle([x0, 138, x1 + 4, 142], fill=(40, 70, 160))
    return base, em, dict(ww=ww, pit=(x0, x1, 118))


def flur():
    ww = 420
    base, em, d, e = _new(ww, (84, 70, 96))
    rnd = random.Random(4)
    d.rectangle([0, 0, ww, 14], fill=(30, 26, 34))
    for _ in range(60):
        x, y = rnd.randint(0, ww), rnd.randint(18, 84)
        col = rnd.choice(((150, 80, 80), (150, 140, 70), (80, 130, 90), (90, 100, 160)))
        d.ellipse([x, y, x + 6, y + 8], fill=col)
        d.line([(x + 3, y + 8), (x + 3, y + 14)], fill=(60, 50, 60))
    d.rectangle([0, 90, ww, 132], fill=(96, 56, 92))
    d.line([(0, 90), (ww, 90)], fill=(130, 90, 120), width=2)
    _floor(d, ww, 134, (78, 40, 50), (66, 34, 44), 10, 5)
    doors = {}
    for name, x, col in (("PARTY", 70, (230, 190, 40)), ("PARTY 2", 170, (230, 190, 40)), ("BURO", 280, (90, 160, 210)),
                         ("TECHNIK", 360, (150, 150, 150))):
        d.rectangle([x - 2, 76, x + 24, 134], fill=col)
        d.rectangle([x, 78, x + 22, 134], fill=(110, 74, 52))
        d.point((x + 19, 108), fill=(220, 200, 120))
        px_text(d, x + 11 - px_width(name) // 2, 70, name, (240, 240, 230))
        doors[name] = x + 11
    for ex in (130, 330):
        e.rectangle([ex, 20, ex + 14, 27], fill=(40, 200, 96, 255))
    return base, em, dict(ww=ww, doors=doors, lamps=list(range(40, ww, 100)))


def party():
    ww = 180
    base, em, d, e = _new(ww, (92, 72, 112))
    d.rectangle([0, 0, ww, 10], fill=(40, 32, 46))
    for k in range(12):
        x = 30 + k * 11
        d.polygon([(x, 14), (x + 9, 14), (x + 4, 24)], fill=((200, 60, 60), (230, 200, 40), (60, 120, 210))[k % 3])
    d.line([(26, 14), (164, 14)], fill=(220, 220, 220))
    px_text(d, 58, 27, "ALLES GUTE", (240, 230, 210))
    for i in range(3):
        for j in range(2):
            x, y = 28 + i * 15, 44 + j * 18
            d.rectangle([x, y, x + 12, y + 14], fill=(236, 236, 230))
            d.rectangle([x + 1, y + 1, x + 11, y + 9], fill=(60, 60, 70))
    d.rectangle([4, 60, 20, 130], fill=(110, 74, 52))
    d.rectangle([160, 60, 176, 130], fill=(110, 74, 52))
    px_text(d, 155, 52, "AUS", (60, 220, 110))
    _floor(d, ww, 130, (90, 70, 60), (80, 62, 54))
    d.rectangle([30, 104, 150, 108], fill=(226, 226, 220))
    for x in (34, 146):
        d.rectangle([x, 109, x + 2, 130], fill=(90, 90, 96))
    for x in (44, 66, 112, 134):
        d.polygon([(x - 4, 103), (x + 4, 103), (x, 94)], fill=((230, 200, 40), (60, 120, 210))[(x // 10) % 2])
    d.rectangle([80, 94, 100, 103], fill=(200, 170, 150))
    d.rectangle([80, 94, 100, 96], fill=(120, 140, 90))
    for x in (84, 90, 96):
        d.rectangle([x, 89, x, 93], fill=(230, 230, 230))
    for bx, col in ((24, (150, 50, 50)), (158, (50, 70, 140))):
        d.ellipse([bx, 120, bx + 10, 130], fill=col)
    return base, em, dict(ww=ww, candles=[(84, 88), (90, 88), (96, 88)])


def buero():
    ww = 180
    base, em, d, e = _new(ww, (52, 62, 58))
    d.rectangle([0, 0, ww, 10], fill=(28, 30, 30))
    _floor(d, ww, 128, (58, 54, 50), (50, 46, 44))
    d.rectangle([8, 34, 40, 72], fill=(220, 212, 180))
    px_text(d, 10, 36, "ZEITUNG", (40, 40, 40))
    for k in range(6):
        d.line([(10, 46 + k * 4), (38, 46 + k * 4)], fill=(150, 140, 120))
    d.rectangle([36, 100, 150, 104], fill=(110, 80, 56))
    for x in (40, 144):
        d.rectangle([x, 105, x + 2, 128], fill=(80, 60, 44))
    screens = []
    for i in range(2):
        for j in range(2):
            x, y = 58 + i * 34, 52 + j * 24
            d.rectangle([x, y, x + 30, y + 22], fill=(40, 40, 44))
            screens.append((x + 3, y + 3, x + 27, y + 18))
    d.line([(136, 100), (136, 84), (128, 78)], fill=(30, 30, 30), width=2)
    d.ellipse([124, 74, 130, 80], fill=(60, 60, 64))
    d.rectangle([152, 70, 176, 128], fill=(90, 96, 100))
    for y in (80, 96, 112):
        d.line([(156, y), (172, y)], fill=(60, 64, 68))
    return base, em, dict(ww=ww, screens=screens)


def buehne():
    ww = 260
    base, em, d, e = _new(ww, (40, 30, 40))
    for x in range(70, 250, 8):
        d.rectangle([x, 20, x + 7, 108], fill=(140, 20, 30) if (x // 8) % 2 else (112, 14, 24))
    d.rectangle([66, 12, 254, 20], fill=(90, 10, 20))
    px_text(d, 96, 2, "PIPO SHOW", (230, 200, 60), 2)
    d.rectangle([62, 108, 258, 118], fill=(120, 84, 54))
    d.line([(62, 108), (258, 108)], fill=(160, 120, 80))
    _floor(d, ww, 120, (54, 44, 50), (46, 38, 44))
    for cx in (100, 140, 200, 230):
        d.rectangle([cx, 140, cx + 8, 141], fill=(150, 60, 60))
        d.rectangle([cx + 6, 132, cx + 7, 141], fill=(150, 60, 60))
    d.rectangle([12, 60, 38, 96], fill=(120, 124, 128))
    d.rectangle([14, 62, 36, 94], fill=(90, 94, 98))
    px_text(d, 15, 53, "STROM", (240, 200, 60))
    d.polygon([(18, 64), (24, 64), (21, 70)], fill=(240, 200, 40))
    d.rectangle([120, 98, 160, 101], fill=(226, 226, 220))
    for x in (122, 157):
        d.rectangle([x, 102, x + 1, 108], fill=(90, 90, 96))
    for bx, col in ((84, (200, 50, 50)), (236, (60, 110, 210)), (244, (230, 200, 40))):
        d.ellipse([bx, 40, bx + 9, 50], fill=col)
        d.line([(bx + 4, 50), (bx + 4, 106)], fill=(200, 200, 200))
    bulbs = [(x, 0) for x in range(92, 172, 8)] + [(x, 13) for x in range(92, 172, 8)]
    return base, em, dict(ww=ww, switch=(25, 78), bulbs=bulbs, stage=108, table=140)


def zimmer():
    ww = 180
    base, em, d, e = _new(ww, (54, 58, 96))
    d.rectangle([0, 120, ww, VH], fill=(86, 64, 52))
    d.rectangle([8, 26, 30, 56], fill=(30, 60, 160))
    d.polygon([(13, 32), (25, 32), (25, 42), (19, 48), (13, 42)], fill=(255, 214, 0))
    px_text(d, 16, 35, "FC", (30, 60, 160))
    d.rectangle([140, 18, 174, 64], fill=(170, 168, 160))
    e.rectangle([142, 20, 172, 62], fill=(22, 30, 66, 255))
    e.ellipse([156, 26, 164, 34], fill=(230, 230, 220, 255))
    d.rectangle([40, 100, 136, 104], fill=(122, 92, 62))
    for x in (44, 130):
        d.rectangle([x, 105, x + 2, 128], fill=(90, 70, 50))
    d.rectangle([52, 44, 124, 96], fill=(30, 30, 36))
    d.rectangle([84, 96, 92, 100], fill=(30, 30, 36))
    return base, em, dict(ww=ww, screen=(55, 47, 121, 93))
