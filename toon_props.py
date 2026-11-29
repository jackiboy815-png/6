#!/usr/bin/env python3
"""Requisiten für "Die Arche": Arche (Bauphasen), Welle, Häuser, Fernsehturm, Natur, Schrott, Kalender."""
import math

from toon_engine import OL, sprite

WOOD, WOODd, WOODl = (176, 116, 64), (140, 88, 46), (204, 146, 88)
WHITE = (248, 248, 248)
HULL = [(30, 270), (750, 270), (712, 390), (650, 452), (130, 452), (66, 390)]


def _edge(y):
    """Linke/rechte Rumpfkante auf Höhe y."""
    def lerp(a, b):
        (x0, y0), (x1, y1) = a, b
        return x0 + (x1 - x0) * (y - y0) / max(1e-3, (y1 - y0))
    if y <= 390:
        return lerp((30, 270), (66, 390)), lerp((750, 270), (712, 390))
    return lerp((66, 390), (130, 452)), lerp((712, 390), (650, 452))


def arche(stage=5, lit=False):
    """Seitenansicht. stage 0: Kiel, 1: Spanten, 2: halber Rumpf, 3: Rumpf, 4+: fertig mit Aufbauten."""
    def fn(p):
        if stage >= 4:
            p.line([(660, 270), (660, 96)], WOODd, 9)
            p.rect(612, 40, 708, 92, None, 5, r=4)
            for x in range(628, 700, 16):
                p.line([(x, 42), (x, 90)], (120, 124, 134), 3)
            p.line([(612, 66), (708, 66)], (120, 124, 134), 3)
            for x in (624, 696):
                p.ell(x - 7, 92, x + 7, 106, (60, 60, 70), 3)
            p.rect(230, 150, 560, 272, (244, 226, 180), 5, r=6)
            for x in (256, 330):
                glass = (255, 220, 110) if lit else (150, 200, 240)
                p.rect(x, 178, x + 46, 222, glass, 4, r=4)
                p.line([(x + 23, 178), (x + 23, 222)], OL, 3)
            p.rect(500, 178, 546, 222, (255, 220, 110) if lit else (150, 200, 240), 4, r=4)
            p.rect(418, 190, 474, 272, (90, 150, 96), 5, r=4)
            p.ell(460, 228, 470, 238, (250, 210, 60), 2)
            p.poly([(206, 158), (395, 70), (584, 158)], (206, 64, 54), 5)
            p.line([(395, 70), (395, 12)], OL, 5)
            p.poly([(397, 14), (458, 28), (397, 44)], (250, 206, 40), 4)
            p.rect(60, 222, 182, 272, WHITE, 5, r=22)
            p.rect(70, 230, 172, 244, (90, 170, 230), 0, r=6)
            p.ell(140, 212, 162, 232, (250, 210, 40), 3)
            p.ell(156, 214, 168, 224, (250, 210, 40), 3)
            p.poly([(166, 220), (176, 222), (166, 226)], (240, 130, 40), 2)
        if stage == 0:
            p.line([(130, 452), (650, 452)], WOODd, 18)
            p.line([(66, 390), (130, 452)], WOODd, 14)
            p.line([(712, 390), (650, 452)], WOODd, 14)
            return
        if stage == 1:
            for x in range(100, 700, 50):
                p.line([(x, 270), (x, 452 if 130 <= x <= 650 else 400)], WOOD, 10)
            p.line([(30, 270), (750, 270)], WOODd, 10)
            p.line([(130, 452), (650, 452)], WOODd, 18)
            return
        top = 270 if stage >= 3 else 360
        pts = [(x, max(y, top)) for x, y in HULL]
        p.poly(pts, WOOD, 6)
        y = top + 30
        while y < 452:
            l, r = _edge(y)
            p.line([(l + 4, y), (r - 4, y)], WOODd, 4)
            y += 30
        if stage == 2:
            for x in range(100, 700, 50):
                p.line([(x, 270), (x, 360)], WOOD, 10)
            return
        p.line([(30, 270), (750, 270)], WOODl, 10)
        for x in range(170, 640, 90):
            p.ell(x - 18, 340, x + 18, 376, (60, 110, 170) if not lit else (255, 220, 110), 5)
        p.text(580, 418, "DIE ARCHE", 30, WHITE, stroke=3)
        if stage >= 4:
            for x in (210, 340, 470):
                p.ell(x - 26, 272, x + 26, 324, (40, 40, 46), 4)
                p.ell(x - 13, 285, x + 13, 311, WOOD, 3)
    return sprite(("arche", stage, lit), 780, 470, 390, 460, fn)


def welle():
    """Riesige Cartoon-Tsunami-Welle mit wütenden Augen (läuft nach links)."""
    def fn(p):
        body = [(0, 1100), (80, 980), (170, 820), (240, 640), (270, 500), (262, 420), (230, 380), (180, 372),
                (140, 360), (150, 300), (200, 220), (290, 150), (400, 105), (520, 90), (680, 120), (840, 220),
                (1000, 380), (1160, 600), (1300, 860), (1400, 1100)]
        p.poly(body, (28, 96, 176), 8)
        p.poly([(250, 1100), (300, 860), (330, 640), (360, 470), (440, 300), (560, 200), (700, 190), (860, 300),
                (1010, 480), (1140, 700), (1260, 1100)], (48, 132, 210), 0)
        p.poly([(420, 1100), (440, 860), (470, 640), (520, 470), (600, 360), (720, 320), (860, 420), (980, 600),
                (1080, 860), (1120, 1100)], (78, 166, 230), 0)
        path = [(140, 360), (150, 300), (200, 220), (290, 150), (400, 105), (520, 90), (680, 120), (800, 190)]
        for i in range(len(path) - 1):
            (x0, y0), (x1, y1) = path[i], path[i + 1]
            for k in range(3):
                x, y = x0 + (x1 - x0) * k / 3, y0 + (y1 - y0) * k / 3
                r = 34 + 14 * math.sin(i * 1.7 + k)
                p.ell(x - r, y - r * 0.8, x + r, y + r * 0.8, WHITE, 6)
        for (x, y, r) in ((120, 400, 14), (100, 440, 9), (150, 470, 11), (90, 330, 10), (60, 380, 7)):
            p.ell(x - r, y - r, x + r, y + r, WHITE, 4)
        for sx, x in ((-1, 560), (1, 720)):
            p.ell(x - 52, 380, x + 52, 470, WHITE, 7)
            p.ell(x - 40 - 12, 404, x - 4, 452, (24, 30, 50), 0)
            p.line([(x - 66, 360 + (-8 if sx < 0 else 26)), (x + 60, 360 + (26 if sx < 0 else -8))], OL, 22)
        p.arc(560, 520, 760, 620, 200, 340, OL, 14)
    return sprite(("welle",), 1400, 1100, 700, 1100, fn)


def haus(w=220, h=260, col=(240, 200, 150), roof=(180, 70, 60), lit=False, door=True):
    def fn(p):
        p.rect(10, 70, w - 10, h - 4, col, 5)
        p.poly([(0, 80), (w / 2, 4), (w, 80)], roof, 5)
        win = (255, 214, 100) if lit else (150, 200, 240)
        for x in (30, w - 78):
            p.rect(x, 110, x + 48, 160, win, 4, r=4)
            p.line([(x + 24, 110), (x + 24, 160)], OL, 3)
        if door:
            p.rect(w / 2 - 24, h - 74, w / 2 + 24, h - 4, (150, 96, 60), 4, r=6)
    return sprite(("haus", w, h, col, roof, lit, door), w, h, w // 2, h - 2, fn)


def hochhaus(w=160, h=420, col=(150, 170, 200), lit=0.0, seed=1):
    def fn(p):
        p.rect(6, 6, w - 6, h - 2, col, 5, r=4)
        k = seed
        for y in range(30, h - 40, 46):
            for x in range(22, w - 30, 40):
                k = (k * 1103515245 + 12345) % 2 ** 31
                on = (k % 100) / 100 < lit
                p.rect(x, y, x + 24, y + 28, (255, 214, 100) if on else (90, 110, 150), 3, r=2)
    return sprite(("hochhaus", w, h, col, lit, seed), w, h, w // 2, h - 2, fn)


def turm():
    """Fernsehturm (für das Ende)."""
    def fn(p):
        p.poly([(110, 900), (150, 900), (138, 330), (122, 330)], (190, 194, 204), 5)
        p.ell(70, 220, 190, 340, (210, 214, 224), 6)
        p.line([(72, 280), (188, 280)], OL, 4)
        p.rect(118, 120, 142, 226, (230, 232, 240), 5, r=4)
        p.line([(130, 120), (130, 20)], (220, 60, 60), 8)
        p.line([(130, 60), (130, 40)], WHITE, 8)
    return sprite(("turm",), 260, 904, 130, 900, fn)


def sonne():
    def fn(p):
        for i in range(12):
            a = i * math.pi / 6
            p.line([(90 + 62 * math.cos(a), 90 + 62 * math.sin(a)), (90 + 84 * math.cos(a), 90 + 84 * math.sin(a))],
                   (255, 200, 40), 10)
        p.ell(40, 40, 140, 140, (255, 214, 60), 5)
        for sx in (-1, 1):
            p.arc(90 + sx * 18 - 9, 78, 90 + sx * 18 + 9, 94, 200, 340, OL, 4)
        p.arc(72, 92, 108, 118, 20, 160, OL, 4)
    return sprite(("sonne",), 180, 180, 90, 90, fn)


def mond():
    def fn(p):
        p.ell(10, 10, 110, 110, (250, 240, 200), 5)
        for (x, y, r) in ((40, 40, 10), (70, 70, 14), (76, 34, 7)):
            p.ell(x - r, y - r, x + r, y + r, (226, 214, 170), 0)
    return sprite(("mond",), 120, 120, 60, 60, fn)


def wolke(w=260, dark=False):
    def fn(p):
        col = (120, 126, 146) if dark else WHITE
        f = w / 260
        for (x, y, r) in ((70, 82, 44), (130, 62, 56), (192, 80, 42)):
            p.ell((x - r) * f, (y - r) * f, (x + r) * f, (y + r) * f, col, 5)
        p.rect(30 * f, 76 * f, 232 * f, 126 * f, col, 5, r=int(24 * f))
        for (x, y, r) in ((70, 82, 40), (130, 62, 52), (192, 80, 38)):
            p.ell((x - r) * f, (y - r) * f, (x + r) * f, (y + r) * f, col, 0)
        p.rect(34 * f, 80 * f, 228 * f, 122 * f, col, 0, r=int(20 * f))
    return sprite(("wolke", w, dark), w, int(w * 0.52), w // 2, int(w * 0.5), fn)


def zaun(w=600):
    def fn(p):
        p.rect(0, 40, w, 52, WOOD, 4)
        p.rect(0, 110, w, 122, WOOD, 4)
        for x in range(6, w, 34):
            p.poly([(x, 24), (x + 13, 6), (x + 26, 24), (x + 26, 170), (x, 170)], WOODl, 4)
    return sprite(("zaun", w), w, 174, 0, 170, fn)


def schrott():
    """Haufen Bretter, Badewanne, alte Tür, Reifen, Einkaufswagen."""
    def fn(p):
        p.rect(150, 40, 214, 200, (90, 150, 96), 5, r=4)
        p.ell(196, 116, 206, 126, (250, 210, 60), 2)
        for i, (x0, y0, x1, y1) in enumerate(((10, 150, 240, 176), (30, 126, 260, 150), (0, 172, 220, 196))):
            p.poly([(x0, y0), (x1, y0 - 8), (x1, y1 - 8), (x0, y1)], (WOOD, WOODl, WOODd)[i], 4)
        p.rect(230, 120, 360, 196, WHITE, 5, r=26)
        for x in (250, 340):
            p.rect(x - 4, 194, x + 4, 206, (200, 200, 210), 3)
        for x, y in ((380, 160), (380, 122)):
            p.ell(x, y, x + 60, y + 40, (40, 40, 46), 5)
            p.ell(x + 18, y + 12, x + 42, y + 28, (90, 90, 100), 3)
        p.rect(450, 90, 560, 170, None, 5, r=4)
        for x in range(466, 556, 16):
            p.line([(x, 92), (x, 168)], (120, 124, 134), 3)
        p.line([(450, 130), (560, 130)], (120, 124, 134), 3)
        p.line([(560, 92), (590, 70)], OL, 6)
        for x in (466, 546):
            p.ell(x - 9, 174, x + 9, 192, (60, 60, 70), 3)
    return sprite(("schrott",), 600, 210, 300, 206, fn)


def kuehlschrank():
    def fn(p):
        p.rect(10, 70, 130, 280, WHITE, 5, r=14)
        p.line([(10, 150), (130, 150)], OL, 4)
        p.rect(110, 90, 118, 130, (180, 184, 194), 3, r=3)
        p.rect(110, 170, 118, 230, (180, 184, 194), 3, r=3)
        for i in range(3):
            y = 54 - i * 22
            p.rect(0 + i * 4, y, 140 - i * 4, y + 20, (226, 160, 80), 4, r=3)
            p.text(70, y + 10, "PIZZA", 13, (190, 40, 40))
    return sprite(("kuehlschrank",), 140, 284, 70, 280, fn)


def kalender(n, label=None):
    """Abreißkalender mit dem Countdown."""
    def fn(p):
        p.rect(10, 10, 250, 290, WHITE, 6, r=18)
        p.rect(10, 10, 250, 82, (220, 50, 50), 6, r=18)
        p.rect(14, 60, 246, 84, (220, 50, 50), 0)
        p.text(130, 46, "TSUNAMI IN", 26, WHITE, stroke=0)
        for x in (60, 200):
            p.ell(x - 10, 2, x + 10, 24, (90, 90, 100), 4)
        col = (220, 50, 50) if n <= 1 else OL
        p.text(130, 172, str(n), 130, col, stroke=0)
        p.text(130, 258, label or ("TAG" if n == 1 else "TAGEN"), 34, (90, 90, 110), stroke=0)
    return sprite(("kalender", n, label), 260, 300, 130, 150, fn)


def regenbogen():
    def fn(p):
        cols = ((230, 60, 60), (250, 150, 40), (250, 220, 60), (90, 190, 90), (70, 140, 220), (130, 90, 200))
        for i, c in enumerate(cols):
            r = 600 - i * 26
            p.arc(700 - r, 640 - r, 700 + r, 640 + r, 180, 360, c, 28)
    return sprite(("regenbogen",), 1400, 660, 700, 640, fn)


def moewe():
    def fn(p):
        p.line([(4, 20), (20, 8), (32, 18), (44, 8), (60, 20)], OL, 6)
    return sprite(("moewe",), 64, 28, 32, 14, fn)


def baum(h=300):
    def fn(p):
        p.rect(h * 0.42, h * 0.5, h * 0.58, h - 4, (140, 92, 54), 4, r=6)
        for (x, y, r) in ((0.5, 0.3, 0.26), (0.3, 0.42, 0.2), (0.7, 0.42, 0.2)):
            p.ell((x - r) * h, (y - r) * h, (x + r) * h, (y + r) * h, (90, 170, 80), 5)
    return sprite(("baum", h), h, h, h // 2, h - 4, fn)
