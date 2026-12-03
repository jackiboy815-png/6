#!/usr/bin/env python3
"""Cartoon-Engine (16:9): weich gezeichnete Figuren (2x gerendert, verkleinert), Wasser, Texte, Bildaufbau."""
import math
import multiprocessing as mp
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H, FPS = 1920, 1080, 30
OL = (34, 38, 56)
FONT_DIR = "/usr/share/fonts/opentype/inter/"


def font(size, w="Black"):
    return ImageFont.truetype(FONT_DIR + f"InterDisplay-{w}.otf", int(size))


# ---------------------------------------------------------------- Zeichnen mit doppelter Auflösung
class Pen:
    """Zeichnet in eine 2x-Fläche; alle Koordinaten in Ziel-Pixeln."""

    def __init__(self, img, k=2):
        self.d = ImageDraw.Draw(img)
        self.k = k

    def P(self, pts):
        return [(x * self.k, y * self.k) for x, y in pts]

    def B(self, x0, y0, x1, y1):
        return [min(x0, x1) * self.k, min(y0, y1) * self.k, max(x0, x1) * self.k, max(y0, y1) * self.k]

    def ell(self, x0, y0, x1, y1, fill, w=4, ol=OL):
        self.d.ellipse(self.B(x0, y0, x1, y1), fill=fill, outline=ol if w else None, width=int(w * self.k))

    def rect(self, x0, y0, x1, y1, fill, w=4, r=0, ol=OL):
        self.d.rounded_rectangle(self.B(x0, y0, x1, y1), radius=r * self.k, fill=fill,
                                 outline=ol if w else None, width=int(w * self.k))

    def poly(self, pts, fill, w=4, ol=OL):
        self.d.polygon(self.P(pts), fill=fill)
        if w:
            self.d.line(self.P(pts + [pts[0]]), fill=ol, width=int(w * self.k), joint="curve")

    def line(self, pts, col=OL, w=4):
        self.d.line(self.P(pts), fill=col, width=int(w * self.k), joint="curve")

    def arc(self, x0, y0, x1, y1, a0, a1, col=OL, w=4):
        self.d.arc(self.B(x0, y0, x1, y1), a0, a1, fill=col, width=int(w * self.k))

    def text(self, x, y, s, size, fill, w="Black", stroke=0, anchor="mm"):
        self.d.text((x * self.k, y * self.k), s, font=font(size * self.k, w), fill=fill, anchor=anchor,
                    stroke_width=int(stroke * self.k), stroke_fill=OL)


class Spr:
    def __init__(self, img, ax, ay):
        self.img, self.ax, self.ay = img, ax, ay


_SPR = {}


def sprite(key, w, h, ax, ay, fn):
    """Erzeugt (und merkt sich) ein Sprite: fn(pen) zeichnet in w x h, Anker (ax, ay)."""
    if key not in _SPR:
        big = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
        fn(Pen(big, 2))
        _SPR[key] = Spr(big.resize((w, h), Image.LANCZOS), ax, ay)
    return _SPR[key]


def paste(dst, src, x, y):
    """alpha_composite mit beliebiger (auch negativer) Position."""
    x, y = int(round(x)), int(round(y))
    sx0, sy0 = max(0, -x), max(0, -y)
    dx0, dy0 = max(0, x), max(0, y)
    w = min(src.width - sx0, dst.width - dx0)
    h = min(src.height - sy0, dst.height - dy0)
    if w > 0 and h > 0:
        dst.alpha_composite(src.crop((sx0, sy0, sx0 + w, sy0 + h)), (dx0, dy0))


def put(dst, spr, x, y, rot=0.0, sc=1.0, sx=1.0, sy=1.0, alpha=1.0, flip=False):
    img, ax, ay = spr.img, spr.ax, spr.ay
    if flip:
        img = ImageOps.mirror(img)
        ax = img.width - ax
    fx, fy = sc * sx, sc * sy
    if abs(fx - 1) > 1e-3 or abs(fy - 1) > 1e-3:
        img = img.resize((max(1, int(img.width * fx)), max(1, int(img.height * fy))), Image.BICUBIC)
        ax, ay = ax * fx, ay * fy
    if abs(rot) > 0.05:
        R = int(math.hypot(max(ax, img.width - ax), max(ay, img.height - ay))) + 2
        cv = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0))
        cv.paste(img, (int(R - ax), int(R - ay)))
        img = cv.rotate(rot, resample=Image.BICUBIC)
        ax = ay = R
    if alpha < 0.999:
        img = img.copy()
        img.putalpha(img.split()[3].point(lambda v: int(v * max(0.0, alpha))))
    paste(dst, img, x - ax, y - ay)


# ---------------------------------------------------------------- Hilfen
def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def back(u):
    u = min(1.0, max(0.0, u))
    c = 1.70158
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def lin(t, t0, t1, a, b):
    k = min(1.0, max(0.0, (t - t0) / max(1e-3, t1 - t0)))
    return a + (b - a) * k


def mix(c1, c2, k):
    return tuple(int(a + (b - a) * k) for a, b in zip(c1, c2))


def vgrad(w, h, top, bottom):
    y = np.linspace(0, 1, h)[:, None, None]
    arr = np.array(top, np.float32) + (np.array(bottom, np.float32) - np.array(top, np.float32)) * y
    return Image.fromarray(np.repeat(arr, w, axis=1).astype(np.uint8)).convert("RGBA")


_YY = np.arange(H, dtype=np.float32)[:, None]


def water(img, ytop, top, bottom, foam=(240, 250, 255), foam_w=10):
    """Wasser als Höhenlinie ytop[x] (weiche Kante), mit Schaumkante. img: RGBA, wird ersetzt."""
    arr = np.asarray(img, np.float32)[..., :3]
    m = np.clip(_YY - ytop[None, :] + 0.5, 0, 1)
    depth = np.clip((_YY - ytop[None, :]) / 500.0, 0, 1)[..., None]
    col = np.array(top, np.float32) + (np.array(bottom, np.float32) - np.array(top, np.float32)) * depth
    arr = arr * (1 - m[..., None]) + col * m[..., None]
    if foam_w:
        f = np.clip(1 - np.abs(_YY - ytop[None, :] - foam_w / 2) / (foam_w / 2), 0, 1)
        arr = arr * (1 - f[..., None]) + np.array(foam, np.float32) * f[..., None]
    out = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
    return out


def otext(img, x, y, s, size, fill=(255, 255, 255), w="Black", stroke=10, anchor="mm", rot=0.0, sc=1.0):
    """Cartoon-Text mit dicker Kontur; optional gedreht/skaliert (über ein Sprite)."""
    f = font(size, w)
    d0 = ImageDraw.Draw(img)
    if not rot and abs(sc - 1) < 1e-3:
        d0.text((x + 6, y + 8), s, font=f, fill=(0, 0, 0, 90), anchor=anchor, stroke_width=stroke,
                stroke_fill=(0, 0, 0, 90))
        d0.text((x, y), s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=OL)
        return
    bb = d0.textbbox((0, 0), s, font=f, anchor="lt", stroke_width=stroke)
    tw, th = bb[2] - bb[0] + 20, bb[3] - bb[1] + 20
    t = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((10 - bb[0], 10 - bb[1]), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=OL)
    put(img, Spr(t, tw / 2, th / 2), x, y, rot=rot, sc=sc)


# ---------------------------------------------------------------- Szenen-Basis + Bildaufbau
class Tz:
    def __init__(self, s, e, segs, **kw):
        self.s, self.e, self.segs, self.kw = s, e, segs, kw
        self.setup()

    def setup(self):
        pass

    def u(self, t):
        return (t - self.s) / max(1e-3, self.e - self.s)

    def frame(self, t):
        return Image.new("RGBA", (W, H), (0, 0, 0, 255))

    def camera(self, t):
        return None   # (zoom, cx, cy, shake_px)

    def overlay(self, img, t):
        pass

    def cues(self, out):
        pass


_DIST = None


def iris(img, r):
    global _DIST
    if _DIST is None:
        yy, xx = np.mgrid[0:H, 0:W]
        _DIST = np.sqrt((xx - W / 2) ** 2 + (yy - H / 2) ** 2).astype(np.float32)
    a = np.clip(_DIST - r, 0, 1)[..., None]
    arr = np.asarray(img, np.float32)
    arr[..., :3] = arr[..., :3] * (1 - a) + np.array([20, 22, 34], np.float32) * a
    return Image.fromarray(arr.astype(np.uint8))


SUB_COL = {}


def subtitles(img, t, segs):
    cur = None
    for sg in segs:
        if sg["text"] and sg["s"] - 0.05 <= t <= sg["e"] + 0.35:
            cur = sg
    if not cur or cur["who"] == "none":
        return
    d = ImageDraw.Draw(img)
    f = font(50, "ExtraBold")
    words, lines, line = cur["text"].split(), [], ""
    for w_ in words:
        test = (line + " " + w_).strip()
        if d.textlength(test, font=f) < W * 0.72:
            line = test
        else:
            lines.append(line)
            line = w_
    lines.append(line)
    col = SUB_COL.get(cur["who"], (255, 255, 255))
    y0 = H - 70 - 62 * (len(lines) - 1)
    for i, ln in enumerate(lines[:3]):
        d.text((W / 2, y0 + i * 62), ln, font=f, fill=col, anchor="mm", stroke_width=8, stroke_fill=OL)


def compose(t, segs, objs, dur):
    idx = 0
    for i, o in enumerate(objs):
        if o.s <= t:
            idx = i
    sc = objs[idx]
    img = sc.frame(t)
    cam = sc.camera(t)
    if cam:
        z, cx, cy, sh = cam
        if sh:
            cx += np.random.uniform(-sh, sh)
            cy += np.random.uniform(-sh, sh)
        a = 1 / z
        img = img.transform((W, H), Image.AFFINE, (a, 0, cx - a * W / 2, 0, a, cy - a * H / 2), Image.BICUBIC)
    sc.overlay(img, t)
    r_full = math.hypot(W, H) / 2 + 2
    k = 1.0
    if idx > 0 and not getattr(sc, "hard_in", False):
        k = min(k, (t - sc.s) / 0.35)
    if idx + 1 < len(objs) and not getattr(objs[idx + 1], "hard_in", False):
        k = min(k, (sc.e - t) / 0.35)
    if idx == len(objs) - 1:
        k = min(k, (dur - t) / 0.6)
    if k < 1:
        img = iris(img, r_full * ease(max(0.0, k)))
    subtitles(img, t, segs)
    return np.asarray(img.convert("RGB"))


_G = {}


def _work(i):
    return compose(i / FPS, _G["segs"], _G["objs"], _G["dur"]).tobytes()


def render_video(segs, objs, dur, wav, out, crf=20, procs=4):
    _G.update(segs=segs, objs=objs, dur=dur)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(dur * FPS)
    with mp.get_context("fork").Pool(procs) as pool:
        for buf in pool.imap(_work, range(n), chunksize=6):
            p.stdin.write(buf)
    p.stdin.close()
    p.wait()


def make_vertical(src, out):
    """9:16-Version für TikTok: Bild mittig, unscharfer Hintergrund."""
    vf = ("[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
          "boxblur=30:3,eq=brightness=-0.15[bg];[b]scale=1080:-2[fg];[bg][fg]overlay=0:(H-h)/2")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-filter_complex", vf, "-c:v", "libx264",
                    "-preset", "medium", "-crf", "22", "-c:a", "copy", "-movflags", "+faststart", out], check=True)
