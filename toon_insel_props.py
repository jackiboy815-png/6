#!/usr/bin/env python3
"""Requisiten für "100 Tage auf einer einsamen Insel" (Cartoon, 16:9)."""
import math

from toon_engine import OL, sprite

SAND, SANDd = (244, 216, 150), (222, 188, 120)
GRASS = (108, 186, 84)
SHELL, SHELLd = (112, 128, 70), (84, 98, 52)
TURTLE, TURTLEd = (120, 190, 110), (92, 156, 84)
WOOD, WOODd = (176, 116, 64), (140, 88, 46)
WHITE = (248, 248, 248)


def insel():
    """Insel = Panzer einer Riesenschildkröte (unter dem Sand). Anker: Mitte auf der Wasserlinie."""
    def fn(p):
        p.ell(30, 170, 970, 560, SHELL, 6)
        for row, y in enumerate(range(230, 520, 70)):
            for x in range(80 + (row % 2) * 60, 940, 120):
                if ((x - 500) / 420) ** 2 + ((y - 365) / 160) ** 2 > 1:
                    continue
                pts = [(x + 34 * math.cos(a), y + 30 * math.sin(a)) for a in [k * math.pi / 3 for k in range(6)]]
                p.poly(pts, SHELLd, 4)
        p.ell(70, 120, 930, 420, SAND, 6)
        for (x, y, w) in ((250, 150, 150), (520, 128, 200), (760, 160, 130)):
            p.ell(x - w / 2, y - 18, x + w / 2, y + 22, GRASS, 4)
        for x in (150, 300, 690, 850):
            pts = [(x + 22 * math.cos(a), 330 + 18 * math.sin(a)) for a in [k * math.pi / 3 for k in range(6)]]
            p.poly(pts, SAND, 2, ol=SANDd)
        for (x, y, r) in ((180, 260, 14), (820, 250, 18), (600, 300, 10)):
            p.ell(x - r, y - r * 0.7, x + r, y + r * 0.7, (170, 170, 176), 4)
    return sprite(("insel",), 1000, 560, 500, 380, fn)


def palme(lean=1.0):
    def fn(p):
        pts = [(140 + 40 * lean * (k / 8) ** 1.6, 410 - k * 44) for k in range(9)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            p.line([(x0, y0), (x1, y1)], OL, 34)
            p.line([(x0, y0), (x1, y1)], (186, 130, 74), 26)
            p.line([(x0 - 10, y0 - 6), (x0 + 10, y0 - 6)], (150, 100, 56), 4)
        tx, ty = pts[-1]
        for a in (-160, -125, -90, -55, -20, 15):
            r = math.radians(a)
            ex, ey = tx + 150 * math.cos(r), ty + 150 * math.sin(r) + 70
            mx, my = tx + 80 * math.cos(r), ty + 80 * math.sin(r) - 10
            p.poly([(tx, ty), (mx, my - 18), (ex, ey), (mx, my + 14)], (80, 170, 80), 4)
        for dx in (-14, 12):
            p.ell(tx + dx - 14, ty + 4, tx + dx + 14, ty + 32, (130, 86, 50), 4)
    return sprite(("palme", lean), 360, 440, 140, 420, fn)


def huette():
    def fn(p):
        for x in (40, 250):
            p.rect(x, 100, x + 16, 228, WOOD, 4, r=4)
        p.rect(40, 120, 266, 228, (206, 164, 104), 5, r=6)
        p.rect(118, 150, 186, 228, (90, 60, 40), 4, r=10)
        p.poly([(0, 130), (153, 6), (306, 130)], (214, 186, 90), 6)
        for k in range(13):
            x = 14 + k * 23
            p.line([(x, 124), (x + 4, 146)], (170, 140, 60), 6)
    return sprite(("huette",), 310, 236, 153, 228, fn)


def feuer(frame=0):
    def fn(p):
        p.line([(20, 96), (120, 70)], OL, 20)
        p.line([(20, 96), (120, 70)], WOODd, 12)
        p.line([(20, 70), (120, 96)], OL, 20)
        p.line([(20, 70), (120, 96)], WOOD, 12)
        h = (0, 12, 6)[frame % 3]
        p.poly([(40, 80), (54, 30 - h), (70, 56), (82, 16 - h), (96, 52), (106, 34), (110, 80)], (250, 140, 40), 4)
        p.poly([(56, 80), (68, 50 - h // 2), (80, 64), (92, 46), (98, 80)], (255, 220, 80), 0)
    return sprite(("feuer", frame), 140, 104, 70, 96, fn)


def rauch():
    def fn(p):
        for (x, y, r) in ((60, 110, 40), (110, 80, 50), (160, 110, 42), (110, 130, 44)):
            p.ell(x - r, y - r, x + r, y + r, (120, 120, 130), 5)
        for (x, y, r) in ((60, 110, 36), (110, 80, 46), (160, 110, 38), (110, 130, 40)):
            p.ell(x - r, y - r, x + r, y + r, (120, 120, 130), 0)
    return sprite(("rauch",), 220, 180, 110, 110, fn)


def floss():
    def fn(p):
        p.line([(160, 150), (160, 20)], OL, 12)
        p.line([(160, 150), (160, 20)], WOODd, 6)
        p.poly([(166, 26), (250, 110), (166, 110)], WHITE, 5)
        for k in range(6):
            p.rect(20 + k * 46, 140, 62 + k * 46, 176, WOOD if k % 2 else (196, 140, 84), 4, r=16)
        p.line([(30, 152), (300, 152)], (200, 180, 120), 4)
    return sprite(("floss",), 330, 186, 165, 160, fn)


def krabbe(frame=0, sad=False):
    """Klaus, die Krabbe."""
    def fn(p):
        col = (236, 90, 60)
        for sx in (-1, 1):
            for k in range(3):
                x0 = 100 + sx * (40 + k * 12)
                p.line([(100 + sx * 30, 110), (x0 + sx * 20, 120 - k * 4), (x0 + sx * 30, 144)], OL, 9)
                p.line([(100 + sx * 30, 110), (x0 + sx * 20, 120 - k * 4), (x0 + sx * 30, 144)], col, 4)
        up = frame % 2
        for sx in (-1, 1):
            cy = 50 - (24 if (up and sx > 0) else 0)
            p.line([(100 + sx * 40, 100), (100 + sx * 66, cy + 30)], OL, 14)
            p.line([(100 + sx * 40, 100), (100 + sx * 66, cy + 30)], col, 8)
            p.ell(100 + sx * 66 - 22, cy - 6, 100 + sx * 66 + 22, cy + 34, col, 5)
            p.poly([(100 + sx * 66 - 4, cy - 2), (100 + sx * 66 + sx * 30, cy - 14), (100 + sx * 66 + sx * 8, cy + 12)],
                   col, 4)
        p.ell(40, 70, 160, 134, col, 6)
        for sx in (-1, 1):
            p.line([(100 + sx * 18, 76), (100 + sx * 22, 40)], OL, 6)
            p.ell(100 + sx * 22 - 12, 22, 100 + sx * 22 + 12, 48, WHITE, 4)
            p.ell(100 + sx * 22 - 4, 30, 100 + sx * 22 + 5, 42, (30, 30, 40), 0)
            p.line([(100 + sx * 10, 16 + (8 if sad else 0)), (100 + sx * 34, 12 + (0 if sad else 8))], OL, 5)
        if sad:
            p.arc(84, 104, 116, 124, 200, 340, OL, 5)
        else:
            p.arc(80, 92, 120, 118, 20, 160, OL, 5)
    return sprite(("krabbe", frame, sad), 200, 150, 100, 144, fn)


def flosse():
    def fn(p):
        p.poly([(10, 110), (70, 6), (90, 40), (110, 110)], (110, 120, 136), 5)
        p.line([(0, 112), (130, 112)], WHITE, 8)
    return sprite(("flosse",), 130, 120, 60, 110, fn)


def flasche():
    def fn(p):
        p.rect(20, 40, 100, 70, (90, 170, 110), 5, r=14)
        p.rect(96, 46, 122, 64, (90, 170, 110), 4, r=6)
        p.rect(120, 48, 132, 62, (170, 120, 70), 3, r=3)
        p.rect(36, 46, 84, 64, WHITE, 3, r=4)
        p.text(60, 55, "HILFE", 12, (200, 40, 40))
    return sprite(("flasche",), 140, 100, 70, 60, fn)


def boot(frame=0):
    def fn(p):
        p.line([(150, 150), (150, 20)], OL, 10)
        p.line([(150, 150), (150, 20)], WOODd, 5)
        p.poly([(156, 24), (230, 130), (156, 130)], (240, 90, 80), 5)
        p.poly([(20, 140), (280, 140), (250, 196), (50, 196)], (90, 140, 200), 6)
        p.line([(36, 160), (264, 160)], WHITE, 6)
    return sprite(("boot", frame), 300, 204, 150, 190, fn)


def kopf(eyes="open", mouth="smile"):
    """Kopf der Riesenschildkröte (Insel)."""
    def fn(p):
        p.poly([(150, 360), (130, 240), (170, 200), (280, 200), (320, 250), (300, 360)], TURTLE, 6)
        for y in (250, 290, 330):
            p.arc(150, y - 20, 300, y + 20, 200, 340, TURTLEd, 4)
        p.ell(60, 40, 400, 260, TURTLE, 6)
        for sx in (-1, 1):
            ex = 230 + sx * 80
            if eyes == "closed":
                p.arc(ex - 40, 110, ex + 40, 150, 10, 170, OL, 7)
            else:
                p.ell(ex - 46, 76, ex + 46, 172, WHITE, 6)
                p.ell(ex - 20, 110, ex + 18, 156, (40, 30, 30), 0)
                p.ell(ex - 10, 116, ex + 2, 128, WHITE, 0)
                p.arc(ex - 50, 60, ex + 50, 110, 200, 340, TURTLEd, 8)
        for sx in (-1, 1):
            p.ell(230 + sx * 140 - 24, 170, 230 + sx * 140 + 24, 196, (240, 160, 150), 0)
        if mouth == "open":
            p.poly([(170, 196), (290, 196), (270, 238), (190, 238)], (110, 40, 40), 5)
            p.ell(205, 212, 255, 236, (230, 110, 120), 0)
        else:
            p.arc(160, 160, 300, 226, 20, 160, OL, 7)
    return sprite(("kopf", eyes, mouth), 460, 372, 230, 360, fn)


def flipper():
    def fn(p):
        p.poly([(10, 40), (120, 10), (240, 30), (260, 60), (140, 80), (20, 70)], TURTLE, 6)
        for x in (80, 140, 200):
            p.line([(x, 32), (x + 10, 62)], TURTLEd, 4)
    return sprite(("flipper",), 270, 90, 30, 50, fn)


def leuchtturm():
    def fn(p):
        p.ell(10, 220, 190, 290, (150, 150, 160), 5)
        p.poly([(70, 230), (130, 230), (118, 60), (82, 60)], WHITE, 5)
        for y in (110, 170):
            p.poly([(76 - (y - 60) * 0.0, y), (124, y), (126, y + 26), (74, y + 26)], (220, 60, 60), 0)
        p.rect(74, 30, 126, 62, (255, 220, 90), 5, r=4)
        p.poly([(68, 32), (100, 4), (132, 32)], (220, 60, 60), 5)
    return sprite(("leuchtturm",), 200, 296, 100, 270, fn)


def banane():
    def fn(p):
        p.poly([(10, 30), (40, 56), (90, 60), (120, 40), (112, 30), (80, 44), (44, 40), (20, 20)], (250, 220, 70), 5)
        p.line([(10, 30), (4, 22)], (110, 80, 40), 6)
    return sprite(("banane",), 130, 70, 65, 40, fn)


def tageszaehler(n):
    """Holzschild mit dem Tageszähler."""
    def fn(p):
        p.rect(100, 220, 120, 300, WOODd, 4)
        p.rect(10, 10, 210, 230, (196, 140, 84), 7, r=16)
        for y in (60, 110, 160):
            p.line([(18, y), (202, y + 6)], WOODd, 4)
        p.text(110, 50, "TAG", 40, WHITE, stroke=4)
        p.text(110, 140, str(n), 96 if n < 100 else 78, (255, 214, 60) if n == 100 else WHITE, stroke=6)
        p.text(110, 206, "von 100", 26, (250, 236, 210), stroke=3)
    return sprite(("tageszaehler", n), 220, 304, 110, 150, fn)
