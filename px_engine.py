#!/usr/bin/env python3
"""Pixel-2D-Engine für Horror-Videos im Retro-Spiel-Look: Grafik, Licht, Text, Bildaufbau."""
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
IW, IH, PX = 180, 320, 6          # Spiel-Auflösung, 6x hochskaliert
VY, VW, VH = 40, 180, 160         # Spiel-Fenster im Hochformat
TW, TH = 360, 640                 # Text-Ebene, 3x hochskaliert
UNI = "/usr/share/fonts/opentype/unifont/unifont.otf"
FU = ImageFont.truetype(UNI, 16)
FU2 = ImageFont.truetype(UNI, 32)

# ---------------------------------------------------------------- 3x5-Pixelschrift (Schilder im Spiel)
_G = dict(
    A="010101111101101", B="110101110101110", C="011100100100011", D="110101101101110",
    E="111100110100111", F="111100110100100", G="011100101101011", H="101101111101101",
    I="111010010010111", J="001001001101010", K="101101110101101", L="100100100100111",
    M="101111111101101", N="110101101101101", O="010101101101010", P="110101110100100",
    Q="010101101110011", R="110101110101101", S="011100010001110", T="111010010010010",
    U="101101101101111", V="101101101101010", W="101101111111101", X="101101010101101",
    Y="101101010010010", Z="111001010100111")
_G.update({"0": "111101101101111", "1": "010110010010111", "2": "110001010100111", "3": "110001010001110",
           "4": "101101111001001", "5": "111100110001110", "6": "011100111101111", "7": "111001010010010",
           "8": "111101111101111", "9": "111101111001110", ",": "000000000010100", "!": "010010010000010",
           ".": "000000000000010", ":": "000010000010000", "?": "110001010000010", "-": "000000111000000"})


def px_text(d, x, y, txt, col, sc=1, sp=1):
    txt = txt.upper().replace("Ä", "A").replace("Ö", "O").replace("Ü", "U").replace("ß", "SS")
    cx = x
    for ch in txt:
        g = _G.get(ch)
        if g:
            for i, v in enumerate(g):
                if v == "1":
                    r, c = divmod(i, 3)
                    d.rectangle([cx + c * sc, y + r * sc, cx + c * sc + sc - 1, y + r * sc + sc - 1], fill=col)
        cx += (3 + sp) * sc
    return cx


def px_width(txt, sc=1, sp=1):
    return len(txt) * (3 + sp) * sc - sp * sc


# ---------------------------------------------------------------- Sprites
def outline(im, col=(12, 10, 16, 255)):
    a = im.split()[3].point(lambda v: 255 if v else 0)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(Image.new("RGBA", im.size, col), (0, 0), a.filter(ImageFilter.MaxFilter(3)))
    out.alpha_composite(im)
    return out


def _mx(p, w):
    return (w - 1 - p[0], p[1])


def place(base, em, spr, x, y, flip=False, alpha=1.0, eye_col=(255, 255, 255, 255)):
    """Setzt ein Sprite (img, ax, ay, extras) mit dem Ankerpunkt auf (x, y). Augen leuchten im Dunkeln."""
    img, ax, ay, ex = spr
    if flip:
        img = ImageOps.mirror(img)
        w = img.width
        ax = w - 1 - ax
        ex = {k: ([_mx(p, w) for p in v] if isinstance(v, list) else _mx(v, w)) for k, v in ex.items()}
    if alpha < 1:
        img = img.copy()
        img.putalpha(img.split()[3].point(lambda v: int(v * alpha)))
    ox, oy = int(round(x - ax)), int(round(y - ay))
    base.paste(img, (ox, oy), img)
    res = {k: ([(ox + p[0], oy + p[1]) for p in v] if isinstance(v, list) else (ox + v[0], oy + v[1]))
           for k, v in ex.items()}
    if em is not None and "eyes" in res and alpha > 0.3:
        e = ImageDraw.Draw(em)
        for p in res["eyes"]:
            e.point(p, fill=eye_col)
    return res


# ---------------------------------------------------------------- Licht
YY, XX = np.mgrid[0:VH, 0:VW].astype(np.float32)


def Lmap(amb):
    L = np.empty((VH, VW, 3), np.float32)
    L[:] = np.array(amb, np.float32)
    return L


def _c(col):
    return np.array(col, np.float32) / 255


def L_point(L, x, y, r, col, I):
    L += (I * np.exp(-((XX - x) ** 2 + (YY - y) ** 2) / (2 * r * r)))[..., None] * _c(col)


def L_cone(L, x, y, dirx, length, half, col, I, aim=0.0):
    """Taschenlampen-Kegel nach rechts (dirx=1) oder links (dirx=-1); aim < 0 leuchtet schräg nach oben."""
    dx = (XX - x) * dirx
    dy = YY - y
    dist = np.sqrt(dx * dx + dy * dy) + 1e-3
    ang = np.abs(np.arctan2(dy, dx) - aim)
    m = np.clip(1 - ang / half, 0, 1) ** 0.6 * np.clip(1 - dist / length, 0, 1) ** 0.8
    L += (I * m)[..., None] * _c(col)


def L_down(L, x, y, length, spread, col, I):
    dy = YY - y
    w = np.maximum(dy * spread, 1)
    m = (dy > 0) * np.clip(1 - np.abs(XX - x) / w, 0, 1) * np.clip(1 - dy / length, 0, 1)
    L += (I * m)[..., None] * _c(col)


def shade(base_img, L, em_img=None):
    arr = np.asarray(base_img.convert("RGB"), np.float32) * L
    if em_img is not None:
        e = np.asarray(em_img, np.float32)
        a = e[..., 3:4] / 255
        arr = arr * (1 - a) + e[..., :3] * a
    return arr


_B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.5
_BT = np.tile(_B4, (IH // 4, IW // 4))[..., None]


def dither(a, levels=10):
    st = 255 / (levels - 1)
    return np.clip(np.floor(a / st + 0.5 + _BT) * st, 0, 255)


# ---------------------------------------------------------------- Text-Ebene (360x640, Unifont)
def otext(d, xy, txt, font=FU, fill=(255, 255, 255), ol=(0, 0, 0)):
    x, y = xy
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        d.text((x + dx, y + dy), txt, font=font, fill=ol)
    d.text((x, y), txt, font=font, fill=fill)


def ctext(d, y, txt, font=FU, fill=(255, 255, 255), ol=(0, 0, 0), cx=TW / 2):
    otext(d, (int(cx - d.textlength(txt, font=font) / 2), y), txt, font, fill, ol)


def tbox(d, x0, y0, x1, y1, border=(255, 255, 255), fill=(0, 0, 0)):
    d.rectangle([x0, y0, x1, y1], fill=fill)
    d.rectangle([x0, y0, x1, y1], outline=border, width=2)


def tri(d, x, y, s, col, down=True):
    if down:
        d.polygon([(x - s, y - s // 2), (x + s, y - s // 2), (x, y + s // 2 + 1)], fill=col)
    else:
        d.polygon([(x - s // 2, y - s), (x - s // 2, y + s), (x + s // 2 + 1, y)], fill=col)


def wrap_px(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        test = (cur + " " + w).strip()
        if d.textlength(test, font=font) <= maxw:
            cur = test
        else:
            lines.append(cur)
            cur = w
    return lines + ([cur] if cur else [])


def v2t(x, y):
    """Spiel-Fenster-Koordinate -> Text-Ebene."""
    return int(2 * x), int(2 * (VY + y))


def battery(d, n):
    x0, y0 = 312, 84
    d.rectangle([x0, y0, x0 + 32, y0 + 14], fill=(0, 0, 0), outline=(255, 255, 255), width=2)
    d.rectangle([x0 + 33, y0 + 4, x0 + 35, y0 + 10], fill=(255, 255, 255))
    col = (90, 220, 110) if n > 2 else ((240, 200, 60) if n == 2 else (230, 60, 60))
    for k in range(min(4, n)):
        d.rectangle([x0 + 3 + k * 7, y0 + 3, x0 + 8 + k * 7, y0 + 11], fill=col)


def rec_overlay(d, t):
    """Kamera-Sucher (Found-Footage-Look) über dem Spiel-Fenster."""
    x0, y0, x1, y1 = 10, 88, 350, 392
    for (x, y, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line([(x, y), (x + 22 * sx, y)], fill=(255, 255, 255), width=2)
        d.line([(x, y), (x, y + 22 * sy)], fill=(255, 255, 255), width=2)
    if int(t * 2) % 2:
        d.ellipse([22, 100, 32, 110], fill=(230, 30, 30))
    otext(d, (38, 96), "REC", FU, (255, 255, 255))
    s = int(t * 1) + 2 * 3600 + 13 * 60
    otext(d, (250, 370), f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}", FU, (255, 255, 255))


SHAKY = set()


def draw_dialog(d, t, segs, names):
    cur = None
    for sg in segs:
        if sg["text"] and sg["s"] <= t:
            cur = sg
    if cur is None:
        return
    label, col = names[cur["who"]]
    x0, y0, x1, y1 = 8, 414, 351, 520
    tbox(d, x0, y0, x1, y1)
    lines = wrap_px(d, cur["text"], FU, x1 - x0 - 22)
    total = max(1, sum(len(ln) for ln in lines))
    k = min(1.0, max(0.0, (t - cur["s"]) / max(0.3, (cur["e"] - cur["s"]) * 0.92)))
    n = int(total * k)
    y = y0 + 10
    for ln in lines[:5]:
        if n <= 0:
            break
        jit = random.randint(-1, 1) if cur["who"] in SHAKY else 0
        d.text((x0 + 12 + jit, y), ln[:n], font=FU, fill=col)
        n -= len(ln)
        y += 18
    tw = d.textlength(label, font=FU)
    tbox(d, 16, 398, 16 + tw + 14, 418, border=col)
    d.text((23, 400), label, font=FU, fill=col)
    if k >= 1 and int(t * 3) % 2:
        tri(d, x1 - 16, y1 - 12, 5, (255, 255, 255))


# ---------------------------------------------------------------- Szenen-Basis + Bildaufbau
class Sz:
    hard_in = False

    def __init__(self, s, e, segs, **kw):
        self.s, self.e, self.segs, self.kw = s, e, segs, kw
        self.setup()

    def setup(self):
        pass

    def u(self, t):
        return (t - self.s) / max(0.01, self.e - self.s)

    def view(self, t):
        return np.zeros((VH, VW, 3), np.float32)

    def hud(self, d, t):
        pass

    def cues(self, out):
        pass

    def goal(self, t):
        return None

    def batt(self, t):
        return None

    def shake(self, t):
        return 0

    def hide_dialog(self, t):
        return False

    def rec(self, t):
        return False


_SCAN = None


def _scan():
    global _SCAN
    if _SCAN is None:
        a = np.zeros((H, W, 4), np.uint8)
        rows = np.arange(VY * PX, (VY + VH) * PX)
        a[rows[rows % PX == PX - 1], :, 3] = 46
        _SCAN = Image.fromarray(a, "RGBA")
    return _SCAN


def compose(t, segs, objs, dur, names, top=""):
    idx = 0
    for i, o in enumerate(objs):
        if o.s <= t:
            idx = i
    sc = objs[idx]
    v = sc.view(t)
    f = 1.0
    if idx > 0 and not sc.hard_in:
        f = min(f, (t - sc.s) / 0.4)
    if idx + 1 < len(objs) and not objs[idx + 1].hard_in:
        f = min(f, (sc.e - t) / 0.4)
    if idx == len(objs) - 1:
        f = min(f, (dur - t) / 0.8)
    f = round(max(0.0, min(1.0, f)) * 4) / 4
    low = np.zeros((IH, IW, 3), np.float32)
    low[VY:VY + VH] = v * f
    low[VY - 2] = (60, 60, 70)
    low[VY + VH + 1] = (60, 60, 70)
    big = Image.fromarray(dither(low).astype(np.uint8)).resize((W, H), Image.NEAREST).convert("RGBA")
    big.alpha_composite(_scan())
    tl = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    d = ImageDraw.Draw(tl)
    d.fontmode = "1"
    if top:
        ctext(d, 50, top, FU, (150, 150, 165))
    if f > 0:
        g = sc.goal(t)
        if g:
            otext(d, (8, 84), g, FU, (255, 255, 255))
        b = sc.batt(t)
        if b is not None:
            battery(d, b)
        if sc.rec(t):
            rec_overlay(d, t)
        sc.hud(d, t)
    if not sc.hide_dialog(t):
        draw_dialog(d, t, segs, names)
    big.alpha_composite(tl.resize((W, H), Image.NEAREST))
    arr = np.asarray(big.convert("RGB"))
    s = sc.shake(t)
    if s:
        arr = np.roll(arr, (random.randint(-s, s) * PX, random.randint(-s, s) * PX), (0, 1))
    return arr
