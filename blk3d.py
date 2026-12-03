#!/usr/bin/env python3
"""Mini-3D-Engine im Block-Stil (Hochformat 1080x1920): Flächen, Maler-Algorithmus, Licht, Nebel, Leuchten."""
import math

import numpy as np
from PIL import Image, ImageDraw

W, H = 1080, 1920
RS = 1.5                               # intern größer rendern, dann verkleinern (glatte Kanten)
RW, RH = int(W * RS), int(H * RS)
NEAR = 0.6


def nrm(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


class Cam:
    def __init__(self, pos, target, fov=62.0):
        self.pos = np.asarray(pos, np.float64)
        f = nrm(np.asarray(target, np.float64) - self.pos)
        r = nrm(np.cross(f, [0.0, 1.0, 0.0]))
        self.R = np.stack([r, np.cross(r, f), f])
        self.fl = (RH / 2) / math.tan(math.radians(fov) / 2)

    def cam(self, P):
        return (P - self.pos) @ self.R.T

    def proj(self, C):
        z = np.maximum(C[..., 2], 1e-6)
        return np.stack([RW / 2 + self.fl * C[..., 0] / z, RH / 2 - self.fl * C[..., 1] / z], -1)


# ---------------------------------------------------------------- Geometrie-Sammler
class Geo:
    """Sammelt Flächen: V (F,4,3), Farbe, leuchtend, Boden, Eltern-Fläche (Aufkleber), Fenster-Schwelle."""

    def __init__(self):
        self.V, self.C, self.E, self.G, self.P, self.T = [], [], [], [], [], []
        self.n = 0

    def add(self, quads, col, emis=False, ground=False, parent=-1, thr=-1.0):
        q = np.asarray(quads, np.float32).reshape(-1, 4, 3)
        k = len(q)
        self.V.append(q)
        self.C.append(np.broadcast_to(np.asarray(col, np.float32), (k, 3)))
        self.E.append(np.full(k, emis))
        self.G.append(np.full(k, ground))
        self.P.append(np.full(k, parent) if np.ndim(parent) == 0 else np.asarray(parent))
        self.T.append(np.full(k, thr, np.float32) if np.ndim(thr) == 0 else np.asarray(thr, np.float32))
        start = self.n
        self.n += k
        return start

    def arrays(self):
        if not self.V:
            return None
        return [np.concatenate(a) for a in (self.V, self.C, self.E, self.G, self.P, self.T)]


def merge(static, dyn):
    """Statische + dynamische Flächen zusammenführen (Eltern-Indizes verschieben)."""
    if dyn is None:
        return static
    off = len(static[0])
    P = dyn[4].copy()
    P[P >= 0] += off
    return [np.concatenate([a, b]) for a, b in zip(static, [dyn[0], dyn[1], dyn[2], dyn[3], P, dyn[5]])]


def box(x0, y0, z0, x1, y1, z1):
    """6 Flächen: oben, unten, +x, -x, +z, -z (Normale nach außen)."""
    return np.array([
        [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)],
        [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
        [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
        [(x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (x0, y0, z0)],
        [(x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (x0, y0, z1)],
        [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)]], np.float32)


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float32)


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], np.float32)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], np.float32)


def xf(Q, M=None, t=(0, 0, 0), pivot=(0, 0, 0)):
    Q = np.asarray(Q, np.float32) - np.asarray(pivot, np.float32)
    if M is not None:
        Q = Q @ M.T
    return Q + np.asarray(pivot, np.float32) + np.asarray(t, np.float32)


def face_quad(face, a, b, c, d, off=0.04):
    """Rechteck auf einer Fläche (a..b waagerecht, c..d senkrecht, Anteile 0..1), leicht nach außen versetzt."""
    v0, v1, v2, v3 = face
    u, v = v3 - v0, v1 - v0
    n = nrm(np.cross(v1 - v0, v2 - v0)) * off
    P = lambda x, y: v0 + u * x + v * y + n
    return np.array([P(a, c), P(a, d), P(b, d), P(b, c)], np.float32)


# ---------------------------------------------------------------- Figur (Klötzchen-Mensch)
def person(geo, x, y, z, heading, shirt, pants=(50, 60, 110), skin=(250, 210, 160), hair=(70, 45, 30),
           walk=0.0, arms_up=0.0, scale=1.0, look_up=0.0):
    """Klötzchen-Figur (ca. 5,4 Einheiten groß). walk = Schrittphase (Bogenmaß), 0 = steht."""
    sw = math.sin(walk) * 0.7 if walk else 0.0
    parts = [
        (box(-1.0, 0, -0.5, 0, 2, 0.5), pants, rot_x(sw), (0, 2, 0)),
        (box(0, 0, -0.5, 1.0, 2, 0.5), pants, rot_x(-sw), (0, 2, 0)),
        (box(-1.0, 2, -0.5, 1.0, 4, 0.5), shirt, None, (0, 0, 0)),
        (box(-2.0, 2, -0.5, -1.0, 4, 0.5), shirt, rot_x(-sw - arms_up * 2.8), (0, 3.8, 0)),
        (box(1.0, 2, -0.5, 2.0, 4, 0.5), shirt, rot_x(sw - arms_up * 2.8), (0, 3.8, 0)),
    ]
    M = rot_y(heading)
    T = (x, y, z)
    for q, col, R, piv in parts:
        geo.add(xf(xf(q, R, pivot=piv) * scale, M, T), col)
        if col is shirt and R is not None:
            hand = xf(xf(box(q[0, :, 0].min(), 1.6, -0.5, q[0, :, 0].max(), 2.0, 0.5), R, pivot=piv) * scale, M, T)
            geo.add(hand, skin)
    hq = xf(box(-0.65, 4, -0.65, 0.65, 5.3, 0.65), rot_x(-look_up), pivot=(0, 4, 0))
    head = xf(hq * scale, M, T)
    start = geo.add(head, skin)
    front = head[4]
    geo.add(xf(xf(box(-0.72, 5.0, -0.72, 0.72, 5.45, 0.72), rot_x(-look_up), pivot=(0, 4, 0)) * scale, M, T), hair)
    eyes = [face_quad(front, 0.18, 0.36, 0.5, 0.72), face_quad(front, 0.64, 0.82, 0.5, 0.72),
            face_quad(front, 0.3, 0.7, 0.22, 0.32)]
    geo.add(eyes, (30, 30, 36), parent=start + 4)


# ---------------------------------------------------------------- Rendern
def clip_near(P):
    out = []
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        ia, ib = a[2] >= NEAR, b[2] >= NEAR
        if ia:
            out.append(a)
        if ia != ib:
            k = (NEAR - a[2]) / (b[2] - a[2])
            out.append(a + (b - a) * k)
    return np.array(out)


def hidden(pos, P, occ):
    """Liegt der Punkt P (N,3) hinter der Stadtplatte (Ebene y0, halbe Breite hs) aus Sicht von pos?"""
    y0, hs = occ
    P = np.asarray(P, np.float32).reshape(-1, 3)
    out = np.zeros(len(P), bool)
    side = ((P[:, 1] - y0) * (pos[1] - y0) < 0) | ((np.abs(P[:, 1] - y0) < 0.05) & (pos[1] < y0))
    if side.any():
        tt = (y0 - pos[1]) / (P[side, 1] - pos[1])
        px = pos[0] + tt * (P[side, 0] - pos[0])
        pz = pos[2] + tt * (P[side, 2] - pos[2])
        out[np.nonzero(side)[0]] = (np.abs(px) < hs - 2) & (np.abs(pz) < hs - 2)
    return out


def render(arrays, cam, sky, light=(0.45, 0.85, 0.3), amb=0.48, diff=0.6, fog=(200, 220, 240), fog_near=250.0,
           fog_far=1600.0, lights_on=0.0, lit_col=(255, 214, 120), bills=None, glows=None, occ=None):
    """arrays: aus Geo/merge. sky: PIL-Bild (RW x RH). bills: [(pos(3), radius, farbe, leuchtend)]. glows: [(pos, r, farbe, I)]."""
    img = sky.copy()
    d = ImageDraw.Draw(img)
    V, C, E, G, P, T = arrays
    pos = cam.pos.astype(np.float32)
    cen = V.mean(1)
    N = nrm(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]))
    vis = np.einsum("ij,ij->i", N, pos - cen) > 0
    Vc = cam.cam(V)
    vis &= Vc[..., 2].max(1) > NEAR
    if occ is not None:
        vis &= ~hidden(pos, cen, occ)
    depth = np.linalg.norm(cen - pos, axis=1)
    lam = np.clip(N @ nrm(np.asarray(light, np.float32)), 0, 1)
    col = C * (amb + diff * lam)[:, None]
    win = (T >= 0) & (T < lights_on)
    em = E | win
    col[E] = C[E]
    col[win] = lit_col
    k = (np.clip((depth - fog_near) / (fog_far - fog_near), 0, 1) * (~em))[:, None]
    col = col * (1 - k) + np.asarray(fog, np.float32) * k
    S = cam.proj(Vc)
    front = Vc[..., 2].min(1) >= NEAR
    mnx, mxx, mny, mxy = S[..., 0].min(1), S[..., 0].max(1), S[..., 1].min(1), S[..., 1].max(1)
    onscr = (mxx >= 0) & (mnx <= RW) & (mxy >= 0) & (mny <= RH) & ((mxx - mnx) + (mxy - mny) > 1.5)
    vis &= ~front | onscr
    key = depth.copy()
    key[G] += 1e7
    ch = P >= 0
    key[ch] = key[P[ch]] - 1e-3
    vis[ch] &= vis[P[ch]]
    fi = np.nonzero(vis)[0]
    items = [(key[i], 0, i) for i in fi]
    if bills:
        for j, (bp, r, c, e) in enumerate(bills):
            bc = cam.cam(np.asarray(bp, np.float32)[None])[0]
            if bc[2] > NEAR and not (occ is not None and hidden(pos, [bp], occ)[0]):
                items.append((float(np.linalg.norm(np.asarray(bp) - pos)), 1, j))
    items.sort(key=lambda it: -it[0])
    colu = col.clip(0, 255).astype(np.uint8)
    for _, kind, i in items:
        if kind == 0:
            if front[i]:
                pts = S[i]
            else:
                pc = clip_near(Vc[i])
                if len(pc) < 3:
                    continue
                pts = cam.proj(pc)
            d.polygon([tuple(p) for p in pts], fill=tuple(colu[i]))
        else:
            bp, r, c, e = bills[i]
            bc = cam.cam(np.asarray(bp, np.float32)[None])[0]
            sx, sy = cam.proj(bc)
            rr = cam.fl * r / bc[2]
            if rr < 0.4 or sx + rr < 0 or sx - rr > RW or sy + rr < 0 or sy - rr > RH:
                continue
            if not e:
                kk = min(1.0, max(0.0, (float(np.linalg.norm(np.asarray(bp) - pos)) - fog_near) / (fog_far - fog_near)))
                c = tuple(int(a * (1 - kk) + b * kk) for a, b in zip(c, fog))
            d.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], fill=tuple(int(v) for v in c))
    out = img.resize((W, H), Image.LANCZOS)
    if glows:
        if occ is not None:
            glows = [gl for gl in glows if not hidden(pos, [gl[0]], occ)[0]]
        arr = None
        vg = []
        for gl in glows:
            if len(gl) > 4 and gl[4] is not None:
                if arr is None:
                    arr = np.asarray(out, np.int16)
                gl = _vis_glow(arr, cam, gl)
            vg.append(gl[:4])
        out = add_glow(out, cam, vg)
    return out


def _vis_glow(arr, cam, gl):
    """Leuchten mit Prüffarbe (5. Eintrag): nur so stark, wie die Lichtquelle selbst zu sehen ist."""
    gp, r, c, I, chk = gl
    gc = cam.cam(np.asarray(gp, np.float32)[None])[0]
    if gc[2] <= NEAR:
        return (gp, r, c, 0.0)
    sx, sy = cam.proj(gc) / RS
    x, y = int(sx), int(sy)
    if not (0 <= x < W and 0 <= y < H):
        return (gp, r, c, I)
    a = arr[max(0, y - 3):y + 4, max(0, x - 3):x + 4]
    vis = float((np.abs(a - np.asarray(chk, np.int16)).max(-1) < 18).mean())
    return (gp, r, c, I * vis)


_GY, _GX = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32) * 4


def add_glow(img, cam, glows):
    hh, ww = H // 4, W // 4
    acc = np.zeros((hh, ww, 3), np.float32)
    for gp, r, c, I in glows:
        gc = cam.cam(np.asarray(gp, np.float32)[None])[0]
        if gc[2] <= NEAR:
            continue
        sx, sy = cam.proj(gc) / RS
        rr = max(4.0, cam.fl * r / gc[2] / RS)
        # nur im Umkreis von 3,5 Sigma rechnen (außerhalb < 0,3 %)
        x0, x1 = max(0, int((sx - 3.5 * rr) // 4)), min(ww, int((sx + 3.5 * rr) // 4) + 2)
        y0, y1 = max(0, int((sy - 3.5 * rr) // 4)), min(hh, int((sy + 3.5 * rr) // 4) + 2)
        if x0 >= x1 or y0 >= y1:
            continue
        gx, gy = _GX[y0:y1, x0:x1], _GY[y0:y1, x0:x1]
        acc[y0:y1, x0:x1] += (I * np.exp(-((gx - sx) ** 2 + (gy - sy) ** 2) / (2 * rr * rr)))[..., None] \
            * np.asarray(c, np.float32)
    if not acc.any():
        return img
    big = Image.fromarray(acc.clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    arr = np.asarray(img, np.int16) + np.asarray(big, np.int16)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


_SKY = {}


def sky(top, bottom, stars=0.0, seed=1):
    key = (tuple(top), tuple(bottom), round(stars, 2))
    if key not in _SKY:
        if len(_SKY) > 30:
            _SKY.clear()
        y = np.linspace(0, 1, RH, dtype=np.float32)[:, None, None]
        arr = np.asarray(top, np.float32) + (np.asarray(bottom, np.float32) - np.asarray(top, np.float32)) * y
        arr = np.repeat(arr, RW, axis=1)
        if stars > 0:
            rnd = np.random.RandomState(seed)
            n = int(900 * stars)
            xs, ys = rnd.randint(0, RW, n), rnd.randint(0, int(RH * 0.7), n)
            arr[ys, xs] = 255 * min(1.0, stars)
            arr[np.clip(ys + 1, 0, RH - 1), xs] = 200 * min(1.0, stars)
        _SKY[key] = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    return _SKY[key]
