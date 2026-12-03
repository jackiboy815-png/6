#!/usr/bin/env python3
"""Cartoon-Menschen für "Die Arche": ich, Nachbar, FC-Hausbuch-Kinder, Passanten, Nachrichtensprecherin."""
from toon_engine import OL, sprite

SKIN = (250, 212, 178)
HAIR = (112, 70, 40)
HOOD, HOODs = (222, 62, 52), (178, 44, 40)
JEANS = (62, 96, 168)
WHITE = (248, 248, 248)


def limb(p, pts, col, w=20):
    p.line(pts, OL, w + 8)
    p.line(pts, col, w)


def hand(p, x, y, col=SKIN, r=13):
    p.ell(x - r, y - r, x + r, y + r, col)


def face(p, cx, cy, mouth="smile", eyes="open"):
    """Gesicht mit großen Cartoon-Augen; (cx, cy) = Mitte zwischen den Augen."""
    for sx in (-1, 1):
        ex = cx + sx * 24
        if eyes == "happy":
            p.arc(ex - 14, cy - 8, ex + 14, cy + 16, 200, 340, OL, 5)
        else:
            big = 1.25 if eyes == "wide" else 1.0
            p.ell(ex - 15 * big, cy - 18 * big, ex + 15 * big, cy + 18 * big, WHITE, 4)
            p.ell(ex - 7, cy - 6, ex + 7, cy + 8, (30, 30, 40), 0)
            p.ell(ex - 3, cy - 4, ex + 2, cy + 1, WHITE, 0)
        p.line([(ex - 14, cy - 26 - (6 if eyes == "wide" else 0)), (ex + 12, cy - 30 - (6 if eyes == "wide" else 0))],
               OL, 5)
    for sx in (-1, 1):
        p.ell(cx + sx * 44 - 10, cy + 18, cx + sx * 44 + 10, cy + 30, (250, 168, 160), 0)
    my = cy + 36
    if mouth == "open":
        p.poly([(cx - 22, my - 4), (cx + 22, my - 4), (cx + 14, my + 18), (cx - 14, my + 18)], (120, 30, 40), 4)
        p.ell(cx - 9, my + 6, cx + 9, my + 17, (230, 100, 110), 0)
    elif mouth == "o":
        p.ell(cx - 9, my - 2, cx + 9, my + 16, (120, 30, 40), 4)
    elif mouth == "worried":
        p.line([(cx - 18, my + 8), (cx - 6, my + 2), (cx + 6, my + 8), (cx + 18, my + 2)], OL, 5)
    else:
        p.arc(cx - 22, my - 16, cx + 22, my + 12, 20, 160, OL, 6)


def ich(pose="stand", frame=0, mouth="smile", hat=False, eyes="open"):
    """Der Erzähler: Junge im roten Hoodie. pose: stand/hammer/cheer/point/clip/scratch."""
    def fn(p):
        c = 110
        p.rect(c - 34, 226, c - 8, 280, JEANS, r=8)
        p.rect(c + 8, 226, c + 34, 280, JEANS, r=8)
        p.ell(c - 46, 268, c - 2, 292, WHITE)
        p.ell(c + 2, 268, c + 46, 292, WHITE)
        p.line([(c - 38, 281), (c - 12, 281)], HOOD, 4)
        p.line([(c + 12, 281), (c + 38, 281)], HOOD, 4)
        left_down = pose in ("stand", "hammer", "point", "scratch")
        if left_down:
            limb(p, [(c - 44, 166), (c - 62, 222)], HOOD)
            hand(p, c - 64, 228)
        p.rect(c - 52, 150, c + 52, 242, HOOD, r=30)
        p.line([(c - 26, 206), (c + 26, 206)], HOODs, 4)
        p.line([(c - 12, 158), (c - 14, 184)], WHITE, 3)
        p.line([(c + 12, 158), (c + 14, 184)], WHITE, 3)
        if pose == "stand":
            limb(p, [(c + 44, 166), (c + 62, 222)], HOOD)
            hand(p, c + 64, 228)
        elif pose == "hammer":
            if frame == 0:
                limb(p, [(c + 44, 166), (c + 86, 92)], HOOD)
                p.line([(c + 88, 92), (c + 66, 36)], (130, 86, 50), 10)
                p.poly([(c + 46, 26), (c + 86, 18), (c + 90, 34), (c + 50, 44)], (150, 156, 168), 4)
                hand(p, c + 88, 92)
            else:
                limb(p, [(c + 44, 166), (c + 98, 196)], HOOD)
                p.line([(c + 100, 196), (c + 152, 182)], (130, 86, 50), 10)
                p.poly([(c + 142, 160), (c + 160, 156), (c + 168, 200), (c + 150, 204)], (150, 156, 168), 4)
                hand(p, c + 100, 196)
        elif pose == "cheer":
            for sx in (-1, 1):
                limb(p, [(c + sx * 44, 166), (c + sx * 82, 74 + frame * 8)], HOOD)
                hand(p, c + sx * 84, 70 + frame * 8)
        elif pose == "point":
            limb(p, [(c + 44, 170), (c + 124, 164)], HOOD)
            hand(p, c + 130, 164)
        elif pose == "clip":
            p.rect(c - 34, 168, c + 34, 248, (150, 104, 60), r=6)
            p.rect(c - 26, 178, c + 26, 240, WHITE, 3)
            for k in range(3):
                p.line([(c - 18, 192 + k * 16), (c - 12, 198 + k * 16), (c - 2, 186 + k * 16)], (60, 170, 80), 4)
                p.line([(c + 4, 194 + k * 16), (c + 20, 194 + k * 16)], (150, 150, 160), 3)
            for sx in (-1, 1):
                limb(p, [(c + sx * 44, 166), (c + sx * 36, 206)], HOOD)
                hand(p, c + sx * 34, 210)
        elif pose == "scratch":
            limb(p, [(c + 44, 166), (c + 78, 120), (c + 56, 70)], HOOD)
            hand(p, c + 54, 66)
        for sx in (-1, 1):
            p.ell(c + sx * 62 - 10, 88, c + sx * 62 + 10, 112, SKIN)
        p.ell(c - 62, 40, c + 62, 160, SKIN)
        p.poly([(c - 62, 92), (c - 60, 54), (c - 40, 30), (c - 20, 42), (c, 22), (c + 22, 38), (c + 44, 26),
                (c + 60, 52), (c + 62, 92), (c + 44, 64), (c + 4, 58), (c - 40, 66)], HAIR)
        if hat:
            p.poly([(c - 66, 76), (c - 60, 40), (c - 30, 18), (c + 30, 18), (c + 60, 40), (c + 66, 76)],
                   (250, 200, 30), 4)
            p.rect(c - 74, 70, c + 74, 82, (240, 186, 20), r=6)
            p.line([(c, 20), (c, 70)], (220, 160, 10), 6)
        face(p, c, 104, mouth, eyes)
    return sprite(("ich", pose, frame, mouth, hat, eyes), 300, 300, 110, 292, fn)


def nachbar(pose="stand", mouth="smile"):
    """Glatzköpfiger Nachbar mit Schnurrbart. pose: stand/laugh/ask."""
    def fn(p):
        c = 110
        for sx in (-1, 1):
            p.rect(c + sx * 22 - 13, 226, c + sx * 22 + 13, 280, (110, 84, 60), r=6)
            p.ell(c + sx * 24 - 22, 270, c + sx * 24 + 22, 292, (70, 50, 40))
        p.rect(c - 60, 146, c + 60, 244, (84, 136, 96), r=36)
        for k in range(4):
            p.ell(c - 4, 166 + k * 18, c + 4, 174 + k * 18, (230, 220, 180), 2)
        if pose == "laugh":
            for sx in (-1, 1):
                limb(p, [(c + sx * 52, 168), (c + sx * 40, 214)], (84, 136, 96))
                hand(p, c + sx * 30, 216)
        elif pose == "ask":
            for sx in (-1, 1):
                limb(p, [(c + sx * 52, 168), (c + sx * 14, 196)], (84, 136, 96))
            hand(p, c, 196, r=16)
        else:
            for sx in (-1, 1):
                limb(p, [(c + sx * 52, 168), (c + sx * 70, 224)], (84, 136, 96))
                hand(p, c + sx * 72, 230)
        for sx in (-1, 1):
            p.ell(c + sx * 60 - 16, 80, c + sx * 60 + 16, 116, (205, 205, 210))
        p.ell(c - 60, 36, c + 60, 156, (246, 200, 170))
        p.ell(c - 30, 46, c - 6, 60, (255, 236, 220), 0)
        eyes = "happy" if pose == "laugh" else ("wide" if pose == "ask" else "open")
        for sx in (-1, 1):
            ex = c + sx * 24
            if eyes == "happy":
                p.arc(ex - 12, 88, ex + 12, 110, 200, 340, OL, 5)
            else:
                p.ell(ex - 8, 90, ex + 8, 108, (30, 30, 40), 0)
            p.ell(ex - 18, 82, ex + 18, 116, None, 4)
        p.line([(c - 6, 98), (c + 6, 98)], OL, 4)
        if pose == "ask":
            for sx in (-1, 1):
                p.line([(c + sx * 10, 74), (c + sx * 34, 68)], OL, 5)
        p.ell(c - 14, 104, c + 14, 128, (238, 160, 140), 4)
        if mouth == "open" or pose == "laugh":
            p.poly([(c - 26, 132), (c + 26, 132), (c + 16, 152), (c - 16, 152)], (120, 30, 40), 4)
        elif mouth == "o":
            p.ell(c - 8, 134, c + 8, 150, (120, 30, 40), 4)
        p.poly([(c - 40, 128), (c - 10, 120), (c, 126), (c + 10, 120), (c + 40, 128), (c + 26, 138), (c, 132),
                (c - 26, 138)], (240, 240, 244), 4)
    return sprite(("nachbar", pose, mouth), 220, 300, 110, 292, fn)


def kid(skin=(240, 200, 165), hair=(60, 40, 25), num="7", frame=0, cheer=False):
    """FC-Hausbuch-Kind im blau-gelben Trikot."""
    def fn(p):
        c = 80
        sw = (0, 6, 0, -6)[frame % 4]
        for sx in (-1, 1):
            p.rect(c + sx * 16 - 9, 150, c + sx * 16 + 9, 196, (245, 210, 30), r=5)
            p.ell(c + sx * 18 - 15 + sx * sw, 190, c + sx * 18 + 15 + sx * sw, 206, (30, 30, 36))
        p.rect(c - 34, 134, c + 34, 160, WHITE, r=6)
        for sx in (-1, 1):
            if cheer:
                limb(p, [(c + sx * 30, 104), (c + sx * 58, 50 + frame % 2 * 6)], (30, 60, 160), 14)
                hand(p, c + sx * 60, 46 + frame % 2 * 6, skin, 10)
            else:
                limb(p, [(c + sx * 30, 104), (c + sx * 40, 144 + sx * sw)], (30, 60, 160), 14)
                hand(p, c + sx * 41, 150 + sx * sw, skin, 10)
        p.rect(c - 38, 92, c + 38, 142, (30, 60, 160), r=20)
        p.poly([(c - 14, 92), (c + 14, 92), (c, 104)], (245, 210, 30), 3)
        p.text(c, 122, num, 26, (245, 210, 30), stroke=2)
        p.ell(c - 44, 12, c + 44, 96, skin)
        p.poly([(c - 44, 52), (c - 40, 22), (c - 14, 8), (c + 18, 8), (c + 40, 22), (c + 44, 52), (c + 20, 32),
                (c - 22, 34)], hair)
        for sx in (-1, 1):
            p.ell(c + sx * 17 - 7, 46, c + sx * 17 + 7, 62, WHITE, 3)
            p.ell(c + sx * 17 - 3, 51, c + sx * 17 + 3, 58, (30, 30, 40), 0)
        p.arc(c - 16, 58, c + 16, 80, 20, 160, OL, 4)
    return sprite(("kid", skin, hair, num, frame, cheer), 160, 214, 80, 206, fn)


def person(shirt=(90, 140, 200), hair=(50, 35, 25), skin=(236, 196, 160), panic=False, frame=0):
    """Passant (Erwachsener)."""
    def fn(p):
        c = 85
        for sx in (-1, 1):
            p.rect(c + sx * 18 - 11, 206, c + sx * 18 + 11, 276, (60, 60, 80), r=6)
            p.ell(c + sx * 20 - 18, 266, c + sx * 20 + 18, 284, (40, 36, 40))
        for sx in (-1, 1):
            if panic:
                limb(p, [(c + sx * 40, 130), (c + sx * 66, 70 + (frame % 2) * 10)], shirt, 16)
                hand(p, c + sx * 68, 66 + (frame % 2) * 10, skin, 11)
            else:
                limb(p, [(c + sx * 40, 130), (c + sx * 50, 196)], shirt, 16)
                hand(p, c + sx * 51, 202, skin, 11)
        p.rect(c - 46, 118, c + 46, 216, shirt, r=24)
        p.ell(c - 42, 24, c + 42, 120, skin)
        p.poly([(c - 42, 70), (c - 38, 34), (c - 10, 18), (c + 20, 20), (c + 40, 36), (c + 42, 70), (c + 24, 44),
                (c - 20, 46)], hair)
        for sx in (-1, 1):
            p.ell(c + sx * 16 - 8, 60, c + sx * 16 + 8, 80, WHITE, 3)
            p.ell(c + sx * 16 - 3, 66, c + sx * 16 + 3, 74, (30, 30, 40), 0)
        if panic:
            p.ell(c - 9, 88, c + 9, 106, (120, 30, 40), 4)
        else:
            p.arc(c - 16, 80, c + 16, 102, 20, 160, OL, 4)
    return sprite(("person", shirt, hair, skin, panic, frame), 170, 292, 85, 284, fn)


def sprecherin():
    """Nachrichtensprecherin (Brustbild) für den TV-Kasten."""
    def fn(p):
        c = 130
        p.rect(c - 80, 130, c + 80, 200, (200, 40, 50), r=30)
        p.poly([(c - 20, 130), (c + 20, 130), (c, 170)], WHITE, 3)
        p.ell(c - 58, 20, c + 58, 110, (60, 40, 40))
        p.ell(c - 44, 28, c + 44, 128, (238, 198, 168))
        p.poly([(c - 50, 70), (c - 44, 30), (c, 16), (c + 44, 30), (c + 50, 70), (c + 30, 40), (c - 30, 40)],
               (60, 40, 40))
        for sx in (-1, 1):
            p.ell(c + sx * 16 - 7, 66, c + sx * 16 + 7, 82, WHITE, 3)
            p.ell(c + sx * 16 - 3, 70, c + sx * 16 + 3, 78, (30, 30, 40), 0)
        p.ell(c - 10, 96, c + 10, 112, (150, 40, 50), 3)
        p.rect(0, 176, 260, 200, (90, 70, 60), 0)
    return sprite(("sprecherin",), 260, 200, 130, 200, fn)
