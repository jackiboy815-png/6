#!/usr/bin/env python3
"""Szenen 1-8 für "Jesus und der Sturm" (2D-Cartoon, Hochformat 1080x1920) + gemeinsame Hilfen."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import toon_jesus as J
from toon_engine import Spr, Tz, back, ease, lin, mix, otext, put, vgrad

VW, VH = J.VW, J.VH
WY = 1150                                   # Wasserlinie (Weitwinkel)
_YY = np.arange(VH, dtype=np.float32)[:, None]
XS = np.arange(VW, dtype=np.float32)
_BG = {}

SUNSET = ((92, 72, 150), (252, 172, 120))
DUSK = ((34, 40, 92), (186, 128, 150))
STORM = ((22, 26, 42), (64, 70, 92))
NIGHT = ((8, 12, 36), (38, 48, 96))
W_SUNSET = ((236, 150, 110), (60, 66, 120))
W_DUSK = ((92, 96, 150), (22, 30, 70))
W_STORM = ((52, 84, 120), (10, 22, 46))
W_NIGHT = ((40, 58, 108), (8, 14, 40))


def clip01(x):
    return min(1.0, max(0.0, x))


def sky(top, bottom):
    key = (tuple(top), tuple(bottom))
    if key not in _BG:
        if len(_BG) > 60:
            _BG.clear()
        _BG[key] = vgrad(VW, VH, top, bottom)
    return _BG[key].copy()


def mixs(a, b, k):
    return mix(a[0], b[0], k), mix(a[1], b[1], k)


def water(img, ytop, cols, foam=(236, 246, 255), foam_w=10, depth=700.0):
    """See unterhalb der Linie ytop[x] (weiche Kante, Schaumkante). Rechnet nur ab der höchsten Welle."""
    top, bottom = cols
    y0 = max(0, int(ytop.min()) - foam_w - 2)
    arr = np.asarray(img).copy()
    sub = arr[y0:, :, :3].astype(np.float32)
    yy = _YY[y0:]
    m = np.clip(yy - ytop[None, :] + 0.5, 0, 1)[..., None]
    dk = np.clip((yy - ytop[None, :]) / depth, 0, 1)[..., None]
    col = np.array(top, np.float32) + (np.array(bottom, np.float32) - np.array(top, np.float32)) * dk
    sub = sub * (1 - m) + col * m
    if foam_w:
        f = np.clip(1 - np.abs(yy - ytop[None, :] - foam_w / 2) / (foam_w / 2), 0, 1)[..., None]
        sub = sub * (1 - f) + np.array(foam, np.float32) * f
    arr[y0:, :, :3] = sub.clip(0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def waves(t, base=WY, amp=10.0, speed=1.0):
    return (base + amp * np.sin(XS / 170 + t * 1.9 * speed) + amp * 0.55 * np.sin(XS / 71 - t * 3.1 * speed)
            + amp * 0.25 * np.sin(XS / 29 + t * 5.0 * speed))


def group(items, w, h, ax, ay):
    cv = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    for sp, x, y, kw in items:
        put(cv, sp, x, y, **kw)
    return Spr(cv, ax, ay)


def boat(img, x, y, rot, sb=0.8, crew=None, sail=1.0, flap=0.0, wet=0.0, sleeper=True, sleeper_eyes="closed",
         wind=0.0, t=0.0):
    """Boot mit Mannschaft. crew: {name: (pose, mouth, eyes)}; Jesus schläft hinten (sleeper=True)."""
    crew = crew or {}
    pos = {"petrus": 200, "andreas": 330, "johannes": 450, "jakobus": 565}
    items = [(J.rig(sail, flap, s=sb), 490 * sb, 600 * sb, {})]
    for name, (pose, mouth, eyes) in crew.items():
        if name == "jesus":
            continue
        bob = 3 * math.sin(t * 5 + pos[name])
        items.append((J.figure(name, pose, mouth, eyes, wind=wind, wet=wet > 0.3, s=sb * 0.95,
                               bucket=(pose == "forward" and name == "johannes")),
                      pos[name] * sb, (690 + bob) * sb, {}))
    if "jesus" in crew:
        pose, mouth, eyes = crew["jesus"]
        items.append((J.figure("jesus", pose, mouth, eyes, wind=wind, s=sb * 0.95), 770 * sb, 690 * sb, {}))
    elif sleeper:
        items.append((J.sleeper(s=sb * 0.78, eyes=sleeper_eyes), 790 * sb, 492 * sb, {}))
    items.append((J.hull(s=sb, wet=wet), 500 * sb, 600 * sb, {}))
    g = group(items, 1000 * sb, 760 * sb, 500 * sb, 600 * sb)
    put(img, g, x, y, rot=rot)


def boat_on(ytop, x, span=170):
    a, b = int(max(0, x - span)), int(min(VW - 1, x + span))
    slope = (ytop[b] - ytop[a]) / max(1, b - a)
    return float(ytop[int(min(VW - 1, max(0, x)))]), -math.degrees(math.atan(slope))


def rain(img, t, n=260, ang=0.32, length=70, col=(196, 210, 236, 150), seed=2):
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(seed)
    for _ in range(n):
        x0, y0, sp = rnd.uniform(-200, VW + 200), rnd.uniform(0, VH), rnd.uniform(1800, 2600)
        y = (y0 + t * sp) % (VH + 200) - 100
        x = (x0 + t * sp * ang) % (VW + 400) - 200
        d.line([(x, y), (x - length * ang, y - length)], fill=col, width=3)


def wind_lines(img, t, n=7, seed=4, alpha=110, y0=200, y1=1100):
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(seed)
    for _ in range(n):
        yb, sp, L = rnd.uniform(y0, y1), rnd.uniform(900, 1400), rnd.uniform(160, 300)
        x = (rnd.uniform(0, VW) + t * sp) % (VW + 600) - 300
        pts = [(x - L + k * L / 8, yb + 10 * math.sin(k * 0.8 + t * 6)) for k in range(9)]
        d.line(pts, fill=(235, 240, 250, alpha), width=5)


def storm_clouds(img, t, k=1.0, y=120):
    for i, (x, yy, w) in enumerate(((140, 0, 620), (620, 60, 700), (980, -20, 560), (360, 180, 520), (860, 220, 600))):
        xx = x + 60 * math.sin(t * 0.4 + i) + (1 - k) * (-900 if i % 2 == 0 else 900)
        put(img, J.cloud(w, dark=True), xx, y + yy)


def flash(img, amt):
    if amt <= 0.01:
        return img
    arr = np.asarray(img).astype(np.float32)
    arr[..., :3] = arr[..., :3] * (1 - amt) + 255 * amt
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")


def lightning(t, times, dur=0.16):
    """Blitz-Stärke zur Zeit t (Liste von Blitzzeitpunkten)."""
    out = 0.0
    for tb in times:
        if 0 <= t - tb < dur:
            k = (t - tb) / dur
            out = max(out, (1 - k) * (0.6 if int((t - tb) * 30) % 2 == 0 else 0.35))
    return out


def zzz(img, x, y, t):
    for i in range(3):
        ph = (t * 0.6 + i / 3) % 1.0
        otext(img, x + 40 * ph + i * 6, y - 160 * ph, "Z", int(40 + 34 * ph), (250, 250, 255), stroke=6,
              rot=10 * math.sin(t * 2 + i))


def stars(img, k=1.0):
    if k <= 0.01:
        return img
    if "stars" not in _BG:
        _BG["stars"] = J.stars_layer()
    st = _BG["stars"]
    if k < 0.99:
        st = st.copy()
        st.putalpha(st.split()[3].point(lambda v: int(v * k)))
    img.alpha_composite(st)
    return img


def moon(img, x, y, r=70, k=1.0):
    d = ImageDraw.Draw(img, "RGBA")
    a = int(255 * k)
    for gr, ga in ((r * 2.2, 26), (r * 1.6, 40)):
        d.ellipse([x - gr, y - gr, x + gr, y + gr], fill=(250, 246, 220, int(ga * k)))
    d.ellipse([x - r, y - r, x + r, y + r], fill=(252, 248, 226, a), outline=(34, 38, 56, a), width=5)
    for (dx, dy, cr) in ((-22, -16, 14), (18, 20, 18), (24, -26, 9)):
        d.ellipse([x + dx - cr, y + dy - cr, x + dx + cr, y + dy + cr], fill=(232, 226, 196, a))


def gunwale(img, y, rot=0.0, inner=(92, 62, 38)):
    """Bootskante im Vordergrund (Nahaufnahmen im Boot): Bordwand + Innenseite bis zum Bildrand."""
    d = ImageDraw.Draw(img)
    sl = math.tan(math.radians(rot))
    yl, yr = y + sl * 600, y - sl * 600
    d.polygon([(-60, yl), (VW + 60, yr), (VW + 60, VH + 10), (-60, VH + 10)], fill=inner)
    for k in range(1, 5):
        d.line([(-60, yl + 70 + k * 90), (VW + 60, yr + 70 + k * 90)], fill=(76, 50, 30), width=5)
    d.polygon([(-60, yl), (VW + 60, yr), (VW + 60, yr + 70), (-60, yl + 70)], fill=J.WOOD, outline=(34, 38, 56))
    d.line([(-60, yl + 8), (VW + 60, yr + 8)], fill=J.WOOD_L, width=12)
    d.line([(-60, yl), (VW + 60, yr)], fill=(34, 38, 56), width=6)
    d.line([(-60, yl + 70), (VW + 60, yr + 70)], fill=(34, 38, 56), width=6)


class VS(Tz):
    """Szene im Hochformat; Kamera: (zoom, cx, cy, wackeln)."""

    def frame(self, t):
        return Image.new("RGBA", (VW, VH), (0, 0, 0, 255))

    def camera(self, t):
        return None

    def talk(self, t, who):
        """Mund auf/zu, solange 'who' spricht (self.lines setzt make_jesus.py)."""
        for sg in getattr(self, "lines", []):
            if sg["who"] == who and sg["s"] <= t <= sg["e"]:
                return "talk" if int(t * 7) % 2 == 0 else "smile"
        return None


# ================================================================ 1 Haken: Sturm
class Hook(VS):
    BOLTS = (0.55, 1.9, 3.1)

    def frame(self, t):
        tt = t - self.s
        img = sky(*STORM)
        storm_clouds(img, t)
        L = lightning(tt, self.BOLTS)
        if L > 0.05:
            put(img, J.bolt(int(tt * 3) + 2), 300 + 420 * (int(tt * 3) % 2), 120, sc=1.2)
        yt = waves(t, WY - 40, 85, 1.6)
        img = water(img, yt - 120, W_STORM, foam_w=0)
        y, rot = boat_on(yt, 540)
        crew = {"petrus": ("hold", "worried", "wide"), "andreas": ("scared", "shout", "wide"),
                "johannes": ("forward", "worried", "wide"), "jakobus": ("scared", "o", "wide")}
        boat(img, 540, y - 10, rot * 0.8, 0.95, crew, sail=0.0, flap=0, wet=0.6, wind=0.8, t=t)
        img = water(img, yt + 24, W_STORM, foam_w=14)
        rain(img, t)
        wind_lines(img, t)
        return flash(img, L)

    def camera(self, t):
        return (1.04, VW / 2, VH / 2, 8)


# ================================================================ 2 Ufer am Abend
def shore_bg(t):
    img = sky(*SUNSET)
    d = ImageDraw.Draw(img, "RGBA")
    for gr, ga in ((250, 36), (180, 56)):
        d.ellipse([540 - gr, 880 - gr, 540 + gr, 880 + gr], fill=(255, 214, 140, ga))
    d.ellipse([540 - 112, 880 - 112, 540 + 112, 880 + 112], fill=(255, 200, 104))
    put(img, J.hills((132, 112, 120), (168, 132, 140)), 0, 980)
    yt = waves(t, 980, 4, 0.6)
    img = water(img, yt, W_SUNSET, foam=(255, 220, 170), foam_w=4)
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(9):
        y = 1000 + k * 34
        w = 170 - k * 8 + 20 * math.sin(t * 2 + k)
        d.line([(540 - w, y), (540 + w, y)], fill=(255, 214, 140, 150), width=8)
    return img


class Ufer(VS):
    def frame(self, t):
        img = shore_bg(t)
        d = ImageDraw.Draw(img)
        d.polygon([(0, 1290), (1080, 1230), (1080, 1920), (0, 1920)], fill=(222, 190, 130), outline=(34, 38, 56))
        put(img, J.hull(s=0.42), 220, 1236 + 4 * math.sin(t * 1.5), rot=2)
        put(img, J.rig(0.0, s=0.42), 216, 1232 + 4 * math.sin(t * 1.5), rot=2)
        mouth = "talk" if int(t * 6) % 3 else "smile"
        put(img, J.figure("jesus", "teach", mouth, "open", s=1.0), 720, 1330)
        rnd = random.Random(5)
        cols = [(170, 120, 80), (120, 96, 150), (200, 160, 90), (110, 140, 110), (180, 90, 70), (150, 130, 110)]
        for row, (y, n, sc) in enumerate(((1560, 6, 0.95), (1720, 5, 1.15), (1900, 4, 1.35))):
            for i in range(n):
                x = (i + 0.5) * VW / n + rnd.uniform(-40, 40)
                kid = rnd.random() < 0.2
                put(img, J.villager_back(rnd.choice(cols), rnd.choice(((236, 226, 206), (210, 196, 170), (190, 170, 150))),
                                         kid=kid), x, y + 2 * math.sin(t * 2 + i), sc=sc)
        return img

    def camera(self, t):
        return (1.0 + 0.04 * ease(self.u(t)), VW / 2, VH / 2 - 40, 0)


# ================================================================ 3 "Lasst uns ans andere Ufer fahren"
class Aufbruch(VS):
    def frame(self, t):
        img = shore_bg(t)
        m = self.talk(t, "jesus") or "smile"
        put(img, J.upper("jesus", "teach" if m == "talk" else "open", m, "open", s=2.3), 540, 1920)
        return img

    def camera(self, t):
        return (1.0 + 0.05 * ease(self.u(t)), VW / 2, VH / 2 + 60, 0)


# ================================================================ 4 Abfahrt, Jesus schläft ein
class Abfahrt(VS):
    def frame(self, t):
        u = self.u(t)
        img = sky(*DUSK)
        stars(img, 0.3 + 0.4 * u)
        put(img, J.hills((70, 66, 110), (96, 86, 130)), 0, 1010)
        yt = waves(t, 1010, 6, 0.8)
        img = water(img, yt, W_DUSK, foam=(210, 200, 230), foam_w=4)
        yb = waves(t, 1200, 10, 0.8)
        x = 520 + 30 * u
        y, rot = boat_on(yb, x)
        crew = {"petrus": ("hold", "smile", "open"), "andreas": ("row", "smile", "open"),
                "johannes": ("down", "smile", "happy"), "jakobus": ("row", "smile", "open")}
        boat(img, x, y, rot, 0.95, crew, sail=1.0, flap=0.05 * math.sin(t * 3), t=t)
        img = water(img, yb + 22, W_DUSK, foam=(210, 200, 230), foam_w=6)
        if u > 0.35:
            zzz(img, x + (790 - 500) * 0.95 - 60, y - 230, t)
        return img

    def camera(self, t):
        return (1.0 + 0.06 * ease(self.u(t)), VW / 2 + 40 * ease(self.u(t)), VH / 2, 0)


# ================================================================ 5 Der Sturm zieht auf
class Sturm(VS):
    def frame(self, t):
        u = self.u(t)
        k = ease(u / 0.7)
        img = sky(*mixs(DUSK, STORM, k))
        stars(img, 0.6 * (1 - k))
        storm_clouds(img, t, k)
        amp = 8 + 60 * k
        yt = waves(t, 1050, amp * 0.6, 1.0 + k)
        img = water(img, yt, mixs(W_DUSK, W_STORM, k), foam_w=6)
        yb = waves(t, 1200, amp, 1.0 + k)
        y, rot = boat_on(yb, 540)
        worried = u > 0.4
        crew = {"petrus": ("hold", "worried" if worried else "smile", "open"),
                "andreas": ("row", "worried" if worried else "smile", "wide" if worried else "open"),
                "johannes": ("down", "o" if worried else "smile", "wide" if worried else "open"),
                "jakobus": ("row", "worried" if worried else "smile", "open")}
        boat(img, 540, y, rot, 0.95, crew, sail=1.0 - 0.6 * k, flap=k * math.sin(t * 9), wind=k * 0.8, t=t)
        img = water(img, yb + 22, mixs(W_DUSK, W_STORM, k), foam_w=10)
        if k > 0.3:
            rain(img, t, n=int(240 * k))
        wind_lines(img, t, n=int(3 + 6 * k), alpha=int(60 + 60 * k))
        return img

    def camera(self, t):
        return (1.02, VW / 2, VH / 2, 4 * ease(self.u(t)))


# ================================================================ 6 Die Wellen schlagen ins Boot
class Wellen(VS):
    BOLTS = (0.9, 2.6)

    def frame(self, t):
        u, tt = self.u(t), t - self.s
        img = sky(*STORM)
        storm_clouds(img, t)
        L = lightning(tt, self.BOLTS)
        if L > 0.05:
            put(img, J.bolt(7 + int(tt)), 760, 100, sc=1.3)
        yt = waves(t, 980, 110, 1.8)
        img = water(img, yt, W_STORM, foam_w=0)
        yb = waves(t, 1190, 120, 1.8)
        y, rot = boat_on(yb, 540)
        crew = {"petrus": ("hold", "worried", "wide"), "andreas": ("forward", "shout", "wide"),
                "johannes": ("forward", "worried", "wide"), "jakobus": ("scared", "o", "wide")}
        sink = 30 * u
        boat(img, 540, y + sink, rot * 1.1, 0.95, crew, sail=0.0, wet=0.4 + 0.6 * u, wind=0.9, t=t)
        img = water(img, yb + 24, W_STORM, foam_w=14)
        d = ImageDraw.Draw(img, "RGBA")
        rnd = random.Random(int(t * 12))
        cr = int(np.argmin(yb))
        for _ in range(30):
            px, py = cr + rnd.uniform(-120, 120), yb[cr] + rnd.uniform(-160, 40)
            r = rnd.uniform(8, 22)
            d.ellipse([px - r, py - r, px + r, py + r], fill=(236, 246, 255, 220))
        rain(img, t)
        wind_lines(img, t)
        return flash(img, L)

    def camera(self, t):
        return (1.05, VW / 2, VH / 2, 10)


# ================================================================ 7 Petrus (Nahaufnahme)
def storm_close(t, tt, bolts=()):
    img = sky(*STORM)
    storm_clouds(img, t, y=60)
    yt = waves(t, 1250, 120, 1.8)
    img = water(img, yt, W_STORM, foam_w=12)
    return img, lightning(tt, bolts)


class Petrus(VS):
    def frame(self, t):
        img, L = storm_close(t, t - self.s, (1.2,))
        m = self.talk(t, "erz") or "worried"
        put(img, J.upper("petrus", "hold", "talk" if m == "talk" else "worried", "wide", wind=0.9, wet=True, s=2.4),
            540 + 8 * math.sin(t * 3), 1920)
        gunwale(img, 1500, 3 * math.sin(t * 1.7))
        rain(img, t, n=200)
        return flash(img, L)

    def camera(self, t):
        return (1.0, VW / 2, VH / 2, 6)


# ================================================================ 8 Andreas: "Wir gehen unter!"
class Andreas(VS):
    def frame(self, t):
        img, L = storm_close(t, t - self.s, (0.3,))
        put(img, J.upper("andreas", "scared", "shout", "wide", wind=1.0, wet=True, s=2.4), 540, 1920 + 8 * math.sin(t * 9))
        gunwale(img, 1520, 4 * math.sin(t * 2.1))
        rain(img, t, n=240)
        return flash(img, L)

    def camera(self, t):
        return (1.0 + 0.08 * ease(self.u(t) / 0.3), VW / 2, VH / 2 - 120, 12)
