#!/usr/bin/env python3
"""Monster-Roulette: Glücksrad mit 8 Monstern, 3 Runden + "Pausiere das Video"-Finale.

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx python3 make_roulette.py   ->  monster_roulette.mp4
"""
import math
import os
import random
import shutil
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import make_story as ms
import make_story2 as s2
import make_story3 as s3
from make_story2 import F, add, resample, reverb, step, tone, wrap
import make_video as base

W, H, FPS, SR = 1080, 1920, 30, 44100
OUT = "monster_roulette.mp4"
WHEEL_C = (540, 1080)
WHEEL_R = 470


# ------------------------------------------------------------------ Monster-Bilder
def _d(s):
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img), (lambda x, y: (x * s, y * s))


def m_bett(s, t):
    img, d, P = _d(s)
    d.rectangle([*P(0.02, 0.12), *P(0.98, 0.36)], fill=(120, 80, 50, 255))
    d.rectangle([*P(0.02, 0.05), *P(0.98, 0.16)], fill=(230, 230, 240, 255))
    d.rectangle([*P(0.04, 0.36), *P(0.96, 0.9)], fill=(5, 5, 8, 255))
    for x, y in ((0.25, 0.5), (0.35, 0.47), (0.6, 0.55), (0.72, 0.5), (0.47, 0.7), (0.56, 0.72), (0.2, 0.72)):
        bl = 0.2 if int(t * 3 + x * 10) % 9 == 0 else 1
        d.ellipse([*P(x - 0.035, y - 0.025 * bl), *P(x + 0.035, y + 0.025 * bl)], fill=(255, 220, 40, 255))
    for k in range(4):
        x = 0.3 + k * 0.12
        d.line([P(x, 0.82), P(x - 0.05, 0.98)], fill=(220, 215, 200, 255), width=max(2, s // 40))
    return img


def m_rufer(s, t):
    return s3.monster_face(s, t, open_=0.7)


def m_zahnfee(s, t):
    img, d, P = _d(s)
    f = 0.08 * math.sin(t * 12)
    for sgn in (-1, 1):
        d.ellipse([*P(0.5 + sgn * 0.12 - 0.2, 0.1 + f), *P(0.5 + sgn * 0.42, 0.55)] if sgn > 0 else
                  [*P(0.08, 0.1 + f), *P(0.5 - 0.12 + 0.2, 0.55)], fill=(170, 220, 255, 130))
    d.ellipse([*P(0.27, 0.2), *P(0.73, 0.78)], fill=(235, 230, 225, 255))
    d.polygon([P(0.38, 0.22), P(0.42, 0.1), P(0.5, 0.18), P(0.58, 0.1), P(0.62, 0.22)], fill=(230, 200, 60, 255))
    for x in (0.41, 0.59):
        d.ellipse([*P(x - 0.05, 0.38), *P(x + 0.05, 0.48)], fill=(5, 5, 5, 255))
    d.chord([*P(0.32, 0.45), *P(0.68, 0.72)], 0, 180, fill=(60, 10, 15, 255))
    for k in range(9):
        x = 0.34 + k * 0.035
        d.polygon([P(x, 0.585), P(x + 0.035, 0.585), P(x + 0.0175, 0.64)], fill=(255, 255, 245, 255))
    d.line([P(0.72, 0.72), P(0.92, 0.92)], fill=(150, 150, 160, 255), width=max(2, s // 30))
    d.line([P(0.78, 0.68), P(0.9, 0.95)], fill=(150, 150, 160, 255), width=max(2, s // 30))
    return img


def m_spiegel(s, t):
    img, d, P = _d(s)
    d.ellipse([*P(0.15, 0.03), *P(0.85, 0.97)], fill=(190, 150, 60, 255))
    d.ellipse([*P(0.2, 0.08), *P(0.8, 0.92)], fill=(120, 130, 140, 255))
    d.ellipse([*P(0.36, 0.25), *P(0.64, 0.55)], fill=(20, 22, 28, 255))
    d.rounded_rectangle([*P(0.27, 0.55), *P(0.73, 0.95)], radius=s // 10, fill=(20, 22, 28, 255))
    for x in (0.44, 0.56):
        d.ellipse([*P(x - 0.025, 0.36), *P(x + 0.025, 0.39)], fill=(255, 255, 255, 255))
    d.arc([*P(0.4, 0.36), *P(0.6, 0.5)], 10, 170, fill=(255, 255, 255, 255), width=max(2, s // 50))
    return img


def m_hand(s, t):
    img, d, P = _d(s)
    d.ellipse([*P(0.08, 0.75), *P(0.92, 0.98)], fill=(60, 60, 65, 255))
    d.ellipse([*P(0.13, 0.78), *P(0.87, 0.95)], fill=(5, 5, 5, 255))
    sk = (175, 180, 165, 255)
    d.rounded_rectangle([*P(0.4, 0.45), *P(0.6, 0.86)], radius=s // 20, fill=sk)
    for k in range(5):
        x = 0.36 + k * 0.07
        wig = 0.02 * math.sin(t * 5 + k)
        top = 0.08 + abs(k - 2) * 0.06
        d.line([P(x + 0.03, 0.5), P(x + wig, top + 0.15), P(x + 0.02 + wig, top)], fill=sk, width=max(3, s // 22))
    for x in range(5):
        d.line([P(0.13 + x * 0.18, 0.78), P(0.13 + x * 0.18, 0.95)], fill=(60, 60, 65, 255), width=max(2, s // 40))
    return img


def m_schrank(s, t):
    img, d, P = _d(s)
    d.rectangle([*P(0.15, 0.03), *P(0.85, 0.97)], fill=(105, 70, 45, 255))
    d.rectangle([*P(0.2, 0.08), *P(0.48, 0.92)], fill=(125, 85, 55, 255))
    d.polygon([P(0.52, 0.08), P(0.8, 0.12), P(0.8, 0.88), P(0.52, 0.92)], fill=(5, 5, 5, 255))
    d.polygon([P(0.62, 0.06), P(0.84, 0.0), P(0.84, 1.0), P(0.62, 0.94)], fill=(125, 85, 55, 255))
    for y in (0.35, 0.36):
        pass
    look = 0.01 * math.sin(t * 2)
    for x in (0.555, 0.595):
        d.ellipse([*P(x - 0.015 + look, 0.34), *P(x + 0.015 + look, 0.37)], fill=(240, 240, 220, 255))
    for k in range(4):
        d.rounded_rectangle([*P(0.6, 0.5 + k * 0.035), *P(0.66, 0.525 + k * 0.035)], radius=3,
                            fill=(170, 170, 160, 255))
    return img


def m_puppe(s, t):
    img, d, P = _d(s)
    d.ellipse([*P(0.15, 0.08), *P(0.85, 0.7)], fill=(230, 120, 160, 255))
    d.ellipse([*P(0.25, 0.18), *P(0.75, 0.88)], fill=(245, 230, 220, 255))
    d.ellipse([*P(0.32, 0.4), *P(0.46, 0.52)], fill=(40, 40, 50, 255))
    for a in range(4):
        x0, y0 = 0.39, 0.46
        d.line([P(x0 - 0.05, y0 - 0.05 + a * 0.03), P(x0 + 0.05, y0 - 0.05 + a * 0.03)], fill=(10, 10, 10, 255), width=2)
    d.ellipse([*P(0.55, 0.41), *P(0.67, 0.51)], fill=(250, 250, 250, 255))
    d.ellipse([*P(0.585, 0.44), *P(0.635, 0.49)], fill=(10, 60, 140, 255))
    d.line([P(0.4, 0.68), P(0.6, 0.68)], fill=(140, 30, 40, 255), width=max(2, s // 60))
    for k in range(6):
        x = 0.41 + k * 0.036
        d.line([P(x, 0.65), P(x, 0.71)], fill=(140, 30, 40, 255), width=2)
    d.line([P(0.62, 0.22), P(0.57, 0.33), P(0.63, 0.4)], fill=(90, 80, 80, 255), width=max(2, s // 80))
    d.line([P(0.3, 0.6), P(0.36, 0.75)], fill=(90, 80, 80, 255), width=max(2, s // 80))
    return img


def m_kowalski(s, t):
    img, d, P = _d(s)
    c = s2.OMA
    d.ellipse([*P(0.4, 0.02), *P(0.6, 0.18)], fill=c["hair"] + (255,))
    d.rounded_rectangle([*P(0.15, 0.68), *P(0.85, 1.1)], radius=s // 8, fill=c["body"] + (255,))
    d.ellipse([*P(0.27, 0.12), *P(0.73, 0.72)], fill=c["skin"] + (255,))
    d.chord([*P(0.25, 0.1), *P(0.75, 0.5)], 180, 360, fill=c["hair"] + (255,))
    for x in (0.4, 0.6):
        d.ellipse([*P(x - 0.025, 0.4), *P(x + 0.025, 0.45)], fill=(30, 30, 30, 255))
        d.ellipse([*P(x - 0.07, 0.36), *P(x + 0.07, 0.49)], outline=(60, 50, 50, 255), width=max(2, s // 60))
    d.arc([*P(0.4, 0.46), *P(0.6, 0.62)], 20, 160, fill=(120, 50, 50, 255), width=max(2, s // 50))
    d.line([P(0.85, 0.95), P(0.9, 0.45)], fill=(160, 160, 170, 255), width=max(3, s // 30))
    d.ellipse([*P(0.83, 0.36), *P(0.97, 0.48)], fill=(160, 160, 170, 255))
    return img


MONSTERS = [
    ("Das Ding\nunterm Bett", m_bett, 3, (170, 30, 40)),
    ("Der Rufer", m_rufer, 5, (20, 20, 25)),
    ("Die Zahnfee", m_zahnfee, 4, (90, 30, 110)),
    ("Frau Kowalski", m_kowalski, 6, (200, 150, 30)),
    ("Das\nSpiegel-Ich", m_spiegel, 4, (30, 60, 90)),
    ("Die Kanal-Hand", m_hand, 3, (30, 80, 50)),
    ("Der Schrank-\nMann", m_schrank, 3, (110, 50, 20)),
    ("Die Puppe", m_puppe, 2, (150, 60, 100)),
]
NSEG = len(MONSTERS)
SEG = 360 / NSEG
IDX = {n.replace("\n", " ").replace("- ", "-"): i for i, (n, *_) in enumerate(MONSTERS)}

# ------------------------------------------------------------------ Rad


def build_wheel():
    S = WHEEL_R * 2 + 40
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    R = WHEEL_R
    d.ellipse([c - R - 18, c - R - 18, c + R + 18, c + R + 18], fill=(60, 45, 30, 255))
    for i, (name, fn, lvl, col) in enumerate(MONSTERS):
        a0 = -90 - SEG / 2 + i * SEG  # Segment i zeigt bei Drehwinkel 0 nach oben
        d.pieslice([c - R, c - R, c + R, c + R], a0, a0 + SEG, fill=col + (255,),
                   outline=(230, 200, 120, 255), width=6)
    for i, (name, fn, lvl, col) in enumerate(MONSTERS):
        ang = math.radians(-90 + i * SEG)
        icon = fn(190, 0.0)
        icon = icon.rotate(-(i * SEG), resample=Image.BICUBIC, expand=True)
        x, y = c + math.cos(ang) * R * 0.62, c + math.sin(ang) * R * 0.62
        img.paste(icon, (int(x - icon.width / 2), int(y - icon.height / 2)), icon)
        lab = Image.new("RGBA", (300, 80), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lab)
        txt = name.replace("\n", " ")
        f = F(30 if len(txt) < 14 else 24)
        ld.text((150 - ld.textlength(txt, font=f) / 2, 20), txt, font=f, fill=(255, 255, 255, 255),
                stroke_width=3, stroke_fill=(0, 0, 0, 255))
        lab = lab.rotate(-(i * SEG), resample=Image.BICUBIC, expand=True)
        x, y = c + math.cos(ang) * R * 0.9, c + math.sin(ang) * R * 0.9
        img.paste(lab, (int(x - lab.width / 2), int(y - lab.height / 2)), lab)
    d.ellipse([c - 70, c - 70, c + 70, c + 70], fill=(40, 30, 20, 255), outline=(230, 200, 120, 255), width=8)
    d.text((c - 30, c - 42), "?", font=F(80), fill=(230, 200, 120, 255))
    return img


WHEEL = build_wheel()


def angle_for(idx, turns):
    """Drehwinkel, bei dem Segment idx oben am Zeiger steht."""
    return turns * 360 + (idx * SEG) % 360


# ------------------------------------------------------------------ Ablauf
ROUNDS = [  # (Ziel-Monster, Fake-Stopp davor oder None)
    ("Das Ding unterm Bett", None),
    ("Der Rufer", None),
    ("Frau Kowalski", "Die Zahnfee"),
]
LINES = [
    ("intro", "Monster Roulette. Welches Monster besucht dich heute Nacht?"),
    ("r0", "Das Ding unterm Bett. Es wartet, bis dein Fuß über die Bettkante hängt."),
    ("r1", "Der Rufer. Er ruft dich mit der Stimme deiner Mutter. Antworte nicht."),
    ("r2", "Oh nein. Frau Kowalski. Sie hat Gulasch. Sehr viel Gulasch."),
    ("final", "Jetzt bist du dran. Pausiere das Video und schreib dein Monster in die Kommentare."),
]
DESC = {
    "Das Ding unterm Bett": "Wartet, bis dein Fuß über die Bettkante hängt.",
    "Der Rufer": "Ruft dich mit der Stimme deiner Mutter.",
    "Frau Kowalski": "Hat Gulasch. Sehr viel Gulasch.",
}


def key(i):
    return MONSTERS[i][0].replace("\n", " ").replace("- ", "-")


def get_voices():
    os.makedirs("_tmp_voice", exist_ok=True)
    out = {}
    ok = ms.tts_piper("Test", "_tmp_voice/t.wav")
    for k, text in LINES:
        if ok:
            ms.tts_piper(text, f"_tmp_voice/{k}.wav")
            x = ms.load_wav(f"_tmp_voice/{k}.wav")
            x = reverb(resample(x, 0.92), 0.7)
            out[k] = x / max(1e-6, np.abs(x).max()) * 0.85
        else:
            out[k] = None
    return out


def vlen(v, text):
    return len(v) / SR - 0.4 if v is not None else len(text) / 15


def plan(voices):
    ev = []  # (typ, start, ende, daten)
    t = 0.0
    L = dict(LINES)
    d = vlen(voices["intro"], L["intro"]) + 1.0
    ev.append(("intro", t, t + d, {}))
    t += d
    cur = 0.0
    for r, (target, fake) in enumerate(ROUNDS):
        ti = IDX[target]
        spin = 5.2
        a_end = angle_for(ti, 0)
        turns = int(cur / 360) + 4
        if fake:
            fa = angle_for(IDX[fake], turns)
            while fa < cur + 3 * 360:
                fa += 360
            a_end = fa + ((a_end - fa) % 360 or 360)
            spin_d = dict(a0=cur, a1=fa, a2=a_end, fake=True)
            dur = spin + 1.0 + 1.6
        else:
            a1 = angle_for(ti, turns)
            while a1 < cur + 3 * 360:
                a1 += 360
            spin_d = dict(a0=cur, a1=a1, fake=False)
            a_end = a1
            dur = spin + 0.6
        spin_d.update(r=r, spin=spin)
        ev.append(("spin", t, t + dur, spin_d))
        t += dur
        cur = a_end if not fake else a_end
        dv = vlen(voices[f"r{r}"], L[f"r{r}"]) + 1.6
        ev.append(("reveal", t, t + dv, dict(r=r, m=ti, angle=cur)))
        t += dv
    dv = vlen(voices["final"], L["final"])
    ev.append(("final", t, t + dv + 5.0, dict(angle=cur, vend=t + dv)))
    t += dv + 5.0
    return ev, t


def spin_angle(sd, u_t):
    spin = sd["spin"]
    if u_t < spin:
        u = u_t / spin
        return sd["a0"] + (sd["a1"] - sd["a0"]) * (1 - (1 - u) ** 3.2)
    if not sd["fake"]:
        return sd["a1"]
    k = u_t - spin
    if k < 1.0:
        return sd["a1"] + math.sin(k * 20) * 1.5 * (1 - k)
    k = min(1.0, (k - 1.0) / 1.6)
    return sd["a1"] + (sd["a2"] - sd["a1"]) * (k * k * (3 - 2 * k))


# ------------------------------------------------------------------ Zeichnen
BG = None


def background(t):
    global BG
    if BG is None:
        img = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(img)
        for y in range(0, H, 4):
            f = y / H
            d.rectangle([0, y, W, y + 4], fill=(int(30 + 30 * f), int(8 + 6 * f), int(20 + 20 * f)))
        BG = img
    img = BG.copy().convert("RGBA")
    fog = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fog)
    for k in range(6):
        x = (k * 300 + t * 40) % (W + 600) - 300
        fd.ellipse([x - 300, 1500 + k * 40, x + 300, 1900 + k * 30], fill=(120, 80, 110, 35))
    return Image.alpha_composite(img, fog.filter(ImageFilter.GaussianBlur(40)))


def draw_wheel(img, angle, t, glow=False):
    rot = WHEEL.rotate(angle, resample=Image.BICUBIC)
    cx, cy = WHEEL_C
    img.paste(rot, (cx - rot.width // 2, cy - rot.height // 2), rot)
    d = ImageDraw.Draw(img)
    for k in range(24):
        a = math.radians(k * 15)
        x, y = cx + math.cos(a) * (WHEEL_R + 8), cy + math.sin(a) * (WHEEL_R + 8)
        on = (k + int(t * 8)) % 3 == 0
        col = (255, 230, 120) if on else (120, 90, 50)
        d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=col)
    # Zeiger
    d.polygon([(cx - 45, cy - WHEEL_R - 80), (cx + 45, cy - WHEEL_R - 80), (cx, cy - WHEEL_R + 20)],
              fill=(240, 240, 240), outline=(40, 40, 40))
    if glow:
        d.polygon([(cx - 45, cy - WHEEL_R - 80), (cx + 45, cy - WHEEL_R - 80), (cx, cy - WHEEL_R + 20)],
                  fill=(255, 60, 60))


def title(img, text, y, size=96, col=(255, 40, 40), shake=0):
    d = ImageDraw.Draw(img)
    f = F(size)
    for i, line in enumerate(text.split("\n")):
        tw = d.textlength(line, font=f)
        sx = random.randint(-shake, shake) if shake else 0
        d.text(((W - tw) / 2 + sx, y + i * (size + 14)), line, font=f, fill=col, stroke_width=8,
               stroke_fill=(0, 0, 0))


def skulls(img, n, y, k=1.0):
    d = ImageDraw.Draw(img)
    f = F(80, False)
    total = 5
    x0 = W / 2 - total * 95 / 2
    for i in range(total):
        on = i < min(n, 5) and k * 5 > i
        d.text((x0 + i * 95, y), "☠", font=f, fill=(255, 50, 50) if on else (70, 60, 60))


def reveal_card(img, idx, dt, t):
    name, fn, lvl, col = MONSTERS[idx]
    k = min(1.0, dt / 0.35)
    size = int(680 * (0.6 + 0.4 * (1 - (1 - k) ** 3)))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([540 - 520, 1050 - 520, 540 + 520, 1050 + 520], fill=col + (150,))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(80)))
    m = fn(size, t)
    img.paste(m, (540 - size // 2, 1020 - size // 2 + int(math.sin(t * 2) * 10)), m)
    title(img, name.replace("\n", " ") if len(name) < 20 else name, 380, 84, (255, 255, 255), 3 if lvl >= 5 else 0)
    if lvl > 5:
        title(img, "LEGENDÄR", 1400, 84, (255, 210, 40), 4)
        d = ImageDraw.Draw(img)
        for j in range(14):
            a = j / 14 * 2 * math.pi + t
            r = 470 + 30 * math.sin(t * 4 + j)
            x, y = 540 + math.cos(a) * r, 1020 + math.sin(a) * r
            d.text((x, y), "✦", font=F(46, False), fill=(255, 220, 80))
    skulls(img, lvl, 1640, min(1.0, max(0.0, dt - 0.4) / 0.8))
    d = ImageDraw.Draw(img)
    gl = "GEFAHR:" if lvl <= 5 else "GEFAHR: ÜBERFÜTTERUNG"
    f = F(44)
    d.text(((W - d.textlength(gl, font=f)) / 2, 1570), gl, font=f, fill=(230, 230, 230), stroke_width=4,
           stroke_fill=(0, 0, 0))
    return img


def frame(t, ev, total):
    e = next(x for x in ev if x[1] <= t < x[2]) if t < ev[-1][2] else ev[-1]
    typ, s, en, dd = e
    dt = t - s
    img = background(t)
    if typ == "intro":
        draw_wheel(img, dt * 15, t)
        k = min(1, dt / 0.4)
        title(img, "MONSTER\nROULETTE", int(150 + (1 - k) * -200), 120, (255, 40, 40), 4)
        title(img, "Welches Monster besucht\ndich heute Nacht?", 1640, 52, (255, 255, 255))
    elif typ == "spin":
        a = spin_angle(dd, dt)
        draw_wheel(img, a, t, glow=dt > dd["spin"])
        title(img, f"RUNDE {dd['r'] + 1}", 200, 100, (255, 255, 255))
        if dd["fake"] and dd["spin"] < dt < dd["spin"] + 1.0:
            title(img, "Die Zahnfee…?", 1660, 64, (255, 230, 120))
        if dd["fake"] and dt > dd["spin"] + 1.0:
            title(img, "WARTE…", 1660, 80, (255, 60, 60), 6)
    elif typ == "reveal":
        img = reveal_card(img, dd["m"], dt, t)
        title(img, f"RUNDE {dd['r'] + 1}", 200, 60, (200, 200, 200))
    elif typ == "final":
        if t < dd["vend"]:
            draw_wheel(img, dd["angle"] + dt * 30, t)
            title(img, "JETZT DU!", 180, 110, (255, 230, 80), 4)
            title(img, "Pausiere das Video!", 1660, 64, (255, 255, 255))
        else:
            k = t - dd["vend"]
            i = int(k * 9) % NSEG
            img = reveal_card(img, i, 3.0, t)
            ImageDraw.Draw(img).rectangle([0, 160, W, 330], fill=(0, 0, 0))
            title(img, "STOPP! Dein Monster:", 200, 72, (255, 230, 80))
            title(img, "Schreib's in die Kommentare!", 1780, 50, (255, 255, 255))
    arr = np.asarray(img.convert("RGB"), np.float32) * base.VIGNETTE
    grain = np.random.normal(0, 6, (H // 4, W // 4, 1)).astype(np.float32)
    arr += np.repeat(np.repeat(grain, 4, 0), 4, 1)
    if typ == "reveal" and dt < 0.25:
        arr += 255 * (1 - dt / 0.25) * 0.8
    arr *= min(1.0, t / 0.5, (total - t) / 0.6)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


# ------------------------------------------------------------------ Ton


def build_audio(ev, voices, total, path):
    n = int(SR * total)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f, a in ((49, 0.1), (51.9, 0.08), (98, 0.04)):
        out += a * np.sin(2 * np.pi * f * t) * np.clip(t / 2, 0, 1)
    out += np.convolve(np.random.randn(n), np.ones(500) / 500, mode="same") * 0.5
    click = tone(2200, 0.04, 120) + tone(900, 0.04, 80)
    for typ, s, en, dd in ev:
        if typ == "spin":
            prev = dd["a0"]
            for k in range(1, int((en - s) * 200)):
                tt = k / 200
                a = spin_angle(dd, tt)
                if int((a + SEG / 2) // SEG) != int((prev + SEG / 2) // SEG):
                    add(out, click, s + tt, 0.5)
                prev = a
            # Trommelwirbel in der Auslaufphase
            L = int(dd["spin"] * SR)
            tt = np.arange(L) / SR
            roll = np.random.randn(L) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 18 * tt))) * (tt / dd["spin"]) ** 2
            add(out, np.convolve(roll, np.ones(20) / 20, mode="same"), s, 0.35)
        elif typ == "reveal":
            lvl = MONSTERS[dd["m"]][2]
            L = int(1.5 * SR)
            tt = np.arange(L) / SR
            if lvl > 5:
                for j, f in enumerate((523, 659, 784, 1047)):
                    add(out, tone(f, 0.5, 5, "sq"), s + j * 0.09, 0.15)
                beat, k = 0.25, s + 0.5
                i = 0
                while k < en - 0.2:
                    add(out, tone(130.8 if i % 4 == 0 else 196, 0.2, 10, "sq") if i % 2 == 0 else
                        tone(523, 0.12, 14, "sq"), k, 0.1)
                    k += beat
                    i += 1
            else:
                st = sum(np.sin(2 * np.pi * f * tt * (1 + 0.05 * tt)) for f in (233, 247, 370, 494, 523)) / 5
                add(out, np.tanh((st + 0.6 * np.random.randn(L)) * 2) * np.exp(-tt * 2.2), s, 0.5)
                add(out, tone(40, 1.5, 2), s, 0.9)
        elif typ == "final":
            k = dd["vend"]
            while k < en:
                add(out, click, k, 0.4)
                k += 1 / 9
    out *= 0.6
    starts = {"intro": ev[0][1] + 0.4}
    for typ, s, en, dd in ev:
        if typ == "reveal":
            starts[f"r{dd['r']}"] = s + 0.6
        if typ == "final":
            starts["final"] = s + 0.2
    for k, v in voices.items():
        if v is not None:
            add(out, v, starts[k], 1.0)
    out *= np.clip((total - t) / 0.6, 0, 1)
    out = np.tanh(out * 1.1) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def main():
    random.seed(4)
    np.random.seed(4)
    voices = get_voices()
    ev, total = plan(voices)
    print(f"Länge: {total:.1f} s, Stimme: {'Piper' if voices['intro'] is not None else 'keine'}")
    build_audio(ev, voices, total, "_story_roulette_audio.wav")
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "_story_roulette_audio.wav",
           "-c:v", "libx264", "-preset", "medium", "-crf", "27", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nf = int(total * FPS)
    for i in range(nf):
        p.stdin.write(frame(i / FPS, ev, total).tobytes())
        if i % 150 == 0:
            print(f"Frame {i}/{nf}", flush=True)
    p.stdin.close()
    p.wait()
    os.remove("_story_roulette_audio.wav")
    shutil.rmtree("_tmp_voice", ignore_errors=True)
    print("Fertig:", OUT)


if __name__ == "__main__":
    main()
