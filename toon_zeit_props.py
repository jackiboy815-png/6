#!/usr/bin/env python3
"""Requisiten für "Die Zeit-Waschmaschine" (Cartoon, 16:9)."""
import math

from toon_engine import OL, sprite
from toon_people import HOOD, HOODs, JEANS, SKIN, WHITE, face, hand, limb

DOOR = (150, 236)        # Mitte der Trommeltür im Maschinen-Sprite


def maschine(glow=False, frame=0):
    """Zeit-Waschmaschine (vorne). Anker: unten Mitte."""
    def fn(p):
        p.line([(150, 70), (150, 14)], OL, 6)
        p.arc(96, -14, 204, 44, 180, 360, OL, 6)
        for k in range(5):
            x = 104 + k * 23
            p.line([(150, 14), (x, 16)], OL, 3)
        for i, x in enumerate((60, 100, 200, 240)):
            on = (i + frame) % 2 == 0 or glow
            col = ((255, 80, 80), (255, 220, 60), (90, 220, 120), (90, 170, 255))[i] if on else (120, 120, 130)
            p.ell(x - 12, 52, x + 12, 76, col, 4)
        p.rect(20, 80, 280, 400, WHITE, 6, r=22)
        p.rect(20, 80, 280, 150, (220, 224, 232), 6, r=22)
        p.rect(20, 120, 280, 150, (220, 224, 232), 0)
        p.ell(196, 92, 250, 146, (60, 64, 80), 5)
        a = math.radians(-60 + 120 * (frame % 3) / 2)
        p.line([(223, 119), (223 + 20 * math.sin(a), 119 - 20 * math.cos(a))], (255, 214, 60), 6)
        p.rect(36, 98, 176, 132, (40, 44, 56), 4, r=6)
        p.text(106, 115, "ZEIT 3000", 20, (120, 255, 160), stroke=0)
        p.ell(DOOR[0] - 96, DOOR[1] - 96, DOOR[0] + 96, DOOR[1] + 96, (190, 196, 210), 7)
        p.ell(DOOR[0] - 74, DOOR[1] - 74, DOOR[0] + 74, DOOR[1] + 74, (40, 50, 90), 5)
        p.rect(36, 360, 264, 392, (230, 232, 238), 4, r=8)
        p.text(150, 377, "ZEIT-WASCHMASCHINE", 16, (60, 64, 80), stroke=0)
    return sprite(("maschine", glow, frame), 300, 410, 150, 404, fn)


def strudel(glow=False):
    """Wirbel in der Trommel (wird gedreht)."""
    def fn(p):
        cols = ((120, 220, 255), (200, 120, 255)) if glow else ((90, 120, 200), (60, 80, 150))
        for arm in range(3):
            pts = []
            for k in range(40):
                a = arm * 2 * math.pi / 3 + k * 0.16
                r = 4 + k * 1.75
                pts.append((74 + r * math.cos(a), 74 + r * math.sin(a)))
            p.line(pts, cols[arm % 2], 10)
        p.ell(62, 62, 86, 86, (255, 255, 255) if glow else (150, 170, 220), 0)
    return sprite(("strudel", glow), 148, 148, 74, 74, fn)


def dino(frame=0, roar=False):
    """T-Rex (blickt nach links)."""
    def fn(p):
        g, gd, belly = (110, 190, 90), (80, 150, 66), (220, 230, 150)
        p.poly([(300, 250), (470, 200), (520, 230), (470, 270), (320, 320)], g)
        s = (14, -14)[frame % 2]
        for (x, dx, col) in ((330, -s, gd), (260, s, g)):
            p.poly([(x - 30, 300), (x + 30, 300), (x + 24 + dx, 400), (x + 40 + dx, 430), (x - 20 + dx, 430),
                    (x - 26 + dx, 400)], col)
        p.ell(170, 190, 390, 350, g)
        p.ell(200, 250, 330, 340, belly, 0)
        for (x, y, r) in ((250, 220, 14), (300, 210, 10), (350, 240, 12)):
            p.ell(x - r, y - r, x + r, y + r, gd, 0)
        p.poly([(170, 230), (150, 150), (190, 120), (230, 200)], g)
        p.line([(190, 270), (150, 280), (140, 268)], OL, 14)
        p.line([(190, 270), (150, 280), (140, 268)], g, 8)
        jaw = 34 if roar else 6
        p.poly([(40, 140), (190, 120), (210, 170), (60, 170 + jaw)], g)
        p.poly([(40, 60), (170, 40), (220, 110), (200, 150), (40, 150), (16, 110)], g)
        for x in range(56, 186, 18):
            p.poly([(x, 148), (x + 12, 148), (x + 6, 164)], WHITE, 3)
            p.poly([(x + 6, 166 + jaw), (x + 18, 166 + jaw), (x + 12, 152 + jaw)], WHITE, 3)
        p.ell(110, 64, 150, 104, WHITE, 5)
        p.ell(116, 76, 134, 96, (30, 30, 40), 0)
        p.line([(100, 58), (156, 70)], OL, 8)
        p.ell(30, 92, 44, 104, (40, 60, 40), 0)
    return sprite(("dino", frame, roar), 530, 440, 290, 430, fn)


def flugsaurier(frame=0):
    def fn(p):
        up = frame % 2 == 0
        col = (200, 120, 90)
        wy = 10 if up else 90
        p.poly([(120, 60), (10, wy), (60, 64)], col)
        p.poly([(140, 60), (250, wy), (200, 64)], col)
        p.ell(100, 44, 160, 84, col)
        p.poly([(150, 52), (230, 62), (152, 70)], col)
        p.poly([(110, 50), (80, 36), (112, 60)], col)
        p.ell(144, 54, 154, 64, WHITE, 2)
    return sprite(("flugsaurier", frame), 260, 100, 130, 60, fn)


def vulkan():
    def fn(p):
        p.poly([(0, 400), (210, 60), (330, 60), (540, 400)], (120, 96, 84))
        p.poly([(210, 60), (330, 60), (300, 110), (270, 90), (240, 120)], (250, 120, 40), 5)
        p.poly([(250, 100), (230, 190), (262, 170), (280, 240), (290, 104)], (250, 140, 40), 4)
    return sprite(("vulkan",), 540, 404, 270, 400, fn)


def farn(h=220, col=(70, 150, 70)):
    def fn(p):
        for a in (-70, -45, -20, 0, 20, 45, 70):
            r = math.radians(a - 90)
            ex, ey = h / 2 + h * 0.55 * math.cos(r), h - 6 + h * 0.75 * math.sin(r)
            p.line([(h / 2, h - 6), (ex, ey)], OL, 12)
            p.line([(h / 2, h - 6), (ex, ey)], col, 6)
            for k in range(1, 6):
                mx, my = h / 2 + (ex - h / 2) * k / 6, h - 6 + (ey - h + 6) * k / 6
                p.ell(mx - 12, my - 6, mx + 12, my + 6, col, 3)
    return sprite(("farn", h, col), h, h, h // 2, h - 6, fn)


def ritter(frame=0, charge=False):
    """Ritter in Rüstung (blickt nach rechts)."""
    def fn(p):
        steel, steeld = (190, 196, 208), (140, 146, 160)
        s = (10, -10)[frame % 2] if charge else 0
        for sx in (-1, 1):
            p.rect(110 + sx * 22 - 12 + sx * s, 250, 110 + sx * 22 + 12 + sx * s, 330, steeld, 5, r=6)
        p.rect(60, 150, 160, 262, steel, 6, r=24)
        p.poly([(80, 170), (140, 170), (110, 230)], (200, 50, 50), 4)
        if charge:
            p.line([(130, 200), (330, 186)], OL, 16)
            p.line([(130, 200), (330, 186)], (176, 116, 64), 10)
            p.poly([(330, 176), (370, 186), (330, 196)], steel, 4)
        else:
            p.line([(160, 280), (200, 30)], OL, 14)
            p.line([(160, 280), (200, 30)], (176, 116, 64), 8)
            p.poly([(192, 34), (200, 0), (210, 36)], steel, 4)
        p.rect(30, 170, 80, 250, (60, 90, 170), 5, r=10)
        p.line([(55, 180), (55, 240)], (250, 210, 60), 6)
        p.rect(70, 50, 150, 150, steel, 6, r=34)
        p.rect(84, 92, 146, 104, (40, 44, 56), 0, r=4)
        p.line([(110, 60), (110, 140)], steeld, 4)
        p.poly([(100, 54), (110, 0), (124, 4), (122, 54)], (220, 60, 60), 4)
    return sprite(("ritter", frame, charge), 380, 340, 110, 330, fn)


def koenig(mouth="smile"):
    def fn(p):
        for sx in (-1, 1):
            p.ell(110 + sx * 26 - 20, 268, 110 + sx * 26 + 20, 292, (80, 50, 40))
        p.poly([(40, 280), (60, 150), (160, 150), (180, 280)], (190, 40, 50))
        p.rect(50, 140, 170, 176, WHITE, 5, r=16)
        for x in (70, 100, 130, 156):
            p.ell(x - 3, 152, x + 3, 160, (30, 30, 40), 0)
        limb(p, [(160, 170), (190, 210)], (190, 40, 50), 18)
        p.line([(196, 214), (210, 120)], (240, 200, 60), 8)
        p.ell(198, 104, 222, 128, (250, 210, 60), 4)
        p.ell(50, 40, 170, 150, SKIN)
        p.poly([(56, 110), (164, 110), (150, 170), (110, 186), (70, 170)], (120, 70, 40))
        face(p, 110, 92, mouth)
        p.poly([(54, 50), (60, 10), (82, 34), (110, 4), (138, 34), (160, 10), (166, 50)], (250, 200, 40), 5)
        for x in (82, 110, 138):
            p.ell(x - 6, 36, x + 6, 48, (220, 60, 60), 3)
    return sprite(("koenig", mouth), 230, 300, 110, 292, fn)


def roboter(frame=0):
    def fn(p):
        p.ell(60, 236, 160, 256, (120, 200, 255), 0)
        p.rect(50, 120, 170, 230, (150, 170, 200), 6, r=30)
        p.rect(80, 150, 140, 196, (230, 236, 246), 4, r=8)
        for sx in (-1, 1):
            y = 150 + (12 if (frame % 2) == (sx > 0) else 0)
            limb(p, [(110 + sx * 58, 140), (110 + sx * 82, y + 30)], (150, 170, 200), 14)
            hand(p, 110 + sx * 84, y + 36, (190, 200, 220), 12)
        p.rect(46, 20, 174, 116, (150, 170, 200), 6, r=34)
        p.rect(64, 40, 156, 98, (30, 40, 60), 4, r=18)
        for sx in (-1, 1):
            p.ell(110 + sx * 24 - 10, 58, 110 + sx * 24 + 10, 78, (110, 255, 170), 0)
        p.arc(90, 70, 130, 92, 20, 160, (110, 255, 170), 5)
        p.line([(110, 20), (110, 0)], OL, 5)
        p.ell(102, -8, 118, 8, (255, 80, 80) if frame % 2 else (255, 200, 80), 3)
    return sprite(("roboter", frame), 220, 260, 110, 256, fn)


def flugauto(col=(240, 90, 90)):
    def fn(p):
        p.poly([(10, 70), (30, 80), (10, 90)], (255, 170, 60), 0)
        p.ell(60, 20, 170, 84, (180, 230, 255), 5)
        p.rect(20, 60, 230, 110, col, 6, r=26)
        p.ell(196, 70, 218, 92, (255, 240, 150), 4)
        p.line([(40, 86), (200, 86)], WHITE, 4)
    return sprite(("flugauto", col), 240, 120, 120, 110, fn)


def zukunftshaus(w=180, h=520, col=(120, 140, 220), seed=1):
    def fn(p):
        p.rect(8, 40, w - 8, h - 2, col, 6, r=40)
        p.ell(8, 4, w - 8, 84, col, 6)
        p.rect(14, 44, w - 14, 70, col, 0)
        k = seed
        for y in range(90, h - 40, 52):
            k = (k * 1103515245 + 12345) % 2 ** 31
            p.rect(26, y, w - 26, y + 18, (120, 255, 230) if k % 3 else (255, 200, 120), 3, r=9)
    return sprite(("zukunftshaus", w, h, col, seed), w, h, w // 2, h - 2, fn)


def alt_ich(mouth="smile"):
    """Ich in alt: graue Haare, weißer Bart, Brille, Stock, roter Hoodie."""
    def fn(p):
        c = 110
        p.rect(c - 34, 226, c - 8, 280, JEANS, r=8)
        p.rect(c + 8, 226, c + 34, 280, JEANS, r=8)
        p.ell(c - 46, 268, c - 2, 292, WHITE)
        p.ell(c + 2, 268, c + 46, 292, WHITE)
        limb(p, [(c - 44, 166), (c - 62, 222)], HOOD)
        hand(p, c - 64, 228)
        p.rect(c - 52, 150, c + 52, 242, HOOD, r=30)
        p.line([(c - 26, 206), (c + 26, 206)], HOODs, 4)
        limb(p, [(c + 44, 166), (c + 74, 214)], HOOD)
        p.line([(c + 78, 214), (c + 86, 292)], (120, 80, 50), 9)
        p.arc(c + 70, 196, c + 100, 226, 180, 360, (120, 80, 50), 9)
        hand(p, c + 76, 216)
        for sx in (-1, 1):
            p.ell(c + sx * 62 - 10, 88, c + sx * 62 + 10, 112, SKIN)
        p.ell(c - 62, 40, c + 62, 160, SKIN)
        p.poly([(c - 62, 92), (c - 60, 60), (c - 40, 44), (c - 24, 52), (c - 40, 70), (c - 50, 96)], (210, 210, 216))
        p.poly([(c + 62, 92), (c + 60, 60), (c + 40, 44), (c + 24, 52), (c + 40, 70), (c + 50, 96)], (210, 210, 216))
        face(p, c, 104, mouth)
        p.poly([(c - 52, 128), (c - 30, 136), (c, 132), (c + 30, 136), (c + 52, 128), (c + 40, 190), (c, 206),
                (c - 40, 190)], (236, 236, 240))
        if mouth == "open":
            p.ell(c - 14, 142, c + 14, 160, (120, 30, 40), 4)
        for sx in (-1, 1):
            p.ell(c + sx * 24 - 20, 82, c + sx * 24 + 20, 124, None, 4)
        p.line([(c - 4, 100), (c + 4, 100)], OL, 4)
    return sprite(("alt_ich", mouth), 220, 300, 110, 292, fn)


def testblatt(stage=2):
    """Mathetest. stage 1: nur Aufgaben, 2: korrigiert mit Note."""
    def fn(p):
        p.rect(10, 10, 510, 650, WHITE, 6, r=10)
        p.text(260, 60, "MATHETEST", 46, (40, 44, 56), stroke=0)
        p.line([(40, 96), (480, 96)], (180, 184, 196), 4)
        rows = [("1)  17 x 23 =", "312"), ("2)  √144 =", "14"), ("3)  6 x 7 =", "42"), ("4)  100 : 8 =", "13")]
        for i, (q, a) in enumerate(rows):
            y = 150 + i * 96
            p.text(50, y, q, 34, (60, 64, 80), stroke=0, anchor="lm")
            p.text(300, y, a, 40, (40, 70, 160), w="Bold", stroke=0, anchor="lm")
            if stage >= 2:
                if i == 2:
                    p.line([(400, y), (420, y + 20), (456, y - 24)], (60, 170, 80), 10)
                else:
                    p.line([(404, y - 20), (444, y + 20)], (220, 50, 50), 10)
                    p.line([(444, y - 20), (404, y + 20)], (220, 50, 50), 10)
        if stage >= 2:
            p.ell(330, 500, 480, 630, None, 0)
            p.arc(320, 494, 490, 636, 0, 340, (220, 50, 50), 9)
            p.text(405, 566, "4-", 90, (220, 50, 50), stroke=0)
            p.text(170, 566, "Note:", 50, (220, 50, 50), w="Bold", stroke=0)
    return sprite(("testblatt", stage), 520, 660, 260, 330, fn)
