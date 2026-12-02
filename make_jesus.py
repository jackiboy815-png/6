#!/usr/bin/env python3
"""2D-Cartoon "Jesus und der Sturm" (Markus 4,35-41), erzählt von Petrus. Hochformat 9:16 für TikTok.

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx PIPER_SPEED=1.0 python3 make_jesus.py  ->  jesus_sturm_9x16.mp4
Eigene Stimme: stimme_jesus/01.m4a ... (eine Datei pro gesprochener Zeile).
"""
import math
import multiprocessing as mp
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw

import toon_jesus_scenes as A
import toon_jesus_scenes2 as B
from make_arche import calm, happy, tension
from px_audio import SR, add, hp, make_voices, norm, nz, resample, reverb, sine, timeline
from toon_engine import back, ease, font

VW, VH = A.VW, A.VH
LINES = [
    ("hook", "Ich war mit Jesus im Boot, als der schlimmste Sturm meines Lebens kam.", "erz"),
    ("ufer", "Es war Abend am See Genezareth. Den ganzen Tag hatte Jesus zu den Menschen gesprochen.", "erz"),
    ("aufbruch", "Lasst uns ans andere Ufer fahren.", "jesus"),
    ("abfahrt", "Also stiegen wir ins Boot. Jesus war so müde, dass er hinten im Boot auf einem Kissen einschlief.",
     "erz"),
    ("sturm", "Doch mitten auf dem See kam plötzlich ein gewaltiger Sturm.", "erz"),
    ("wellen", "Die Wellen schlugen ins Boot. Es lief immer voller Wasser.", "erz"),
    ("petrus", "Ich bin Fischer. Ich kenne diesen See. Aber so einen Sturm hatte ich noch nie erlebt.", "erz"),
    ("andreas", "Wir gehen unter!", "andreas"),
    ("schlaf", "Und Jesus? Der schlief.", "erz"),
    ("wecken", "Meister! Ist es dir egal, dass wir untergehen?", "andreas"),
    ("aufstehen", "Da stand Jesus auf. Er bedrohte den Wind und sprach zum See:", "erz"),
    ("befehl", "Schweig! Sei still!", "jesus_laut"),
    ("stille", "Und auf einmal war alles still. Kein Wind. Keine Wellen. Der See war glatt wie ein Spiegel.", "erz"),
    ("frage", "Warum habt ihr solche Angst? Habt ihr noch keinen Glauben?", "jesus"),
    ("staunen", "Wir schauten uns an und flüsterten:", "erz"),
    ("staunen", "Wer ist dieser Mann, dass ihm sogar Wind und Wellen gehorchen?", "juenger"),
    ("outro", "Diese Geschichte steht in der Bibel, bei Markus im vierten Kapitel. Welche Geschichte über Jesus soll "
              "ich als Nächstes machen? Schreib's in die Kommentare!", "erz"),
]
SCENES = dict(hook=A.Hook, ufer=A.Ufer, aufbruch=A.Aufbruch, abfahrt=A.Abfahrt, sturm=A.Sturm, wellen=A.Wellen,
              petrus=A.Petrus, andreas=A.Andreas, schlaf=B.Schlaf, wecken=B.Wecken, aufstehen=B.Aufstehen,
              befehl=B.Befehl, stille=B.Stille, frage=B.Frage, staunen=B.Staunen, outro=B.Outro)
GAPS = {"andreas": 0.3, "schlaf": 0.5, "befehl": 0.4, "stille": 1.3, "outro": 0.8}
HARD = ("andreas", "befehl", "stille")
CAP_COL = {"erz": (255, 232, 60), "jesus": (255, 255, 255), "jesus_laut": (255, 255, 255),
           "andreas": (170, 226, 255), "juenger": (170, 226, 255)}
CAP_Y = 1450
F_WORD = font(112, "Black")


# ---------------------------------------------------------------- Stimmen
def fx_erz(x, own):
    return norm(reverb(x if own else resample(x, 0.97), 0.15), 0.92)


def fx_jesus(x, own):
    return norm(reverb(x if own else resample(x, 0.93), 0.3), 0.9)


def fx_jesus_laut(x, own):
    return norm(reverb(reverb(x if own else resample(x, 0.93), 0.6), 0.4), 0.98)


def fx_andreas(x, own):
    return norm(reverb(x if own else resample(x, 1.06), 0.1), 0.95)


def fx_juenger(x, own):
    y = x if own else resample(x, 1.03)
    return norm(reverb(hp(y, 3) * 0.6 + 0.4 * y, 0.35), 0.6)


FX = dict(erz=fx_erz, jesus=fx_jesus, jesus_laut=fx_jesus_laut, andreas=fx_andreas, juenger=fx_juenger)


# ---------------------------------------------------------------- Untertitel (Wort für Wort, Farbe je Sprecher)
def clean(w):
    return w.strip(".,;:…") or w


def words(segs):
    out = []
    for sg in segs:
        if not sg["text"]:
            continue
        ws = sg["text"].split()
        total = sum(len(w) + 1 for w in ws)
        acc = 0
        for w in ws:
            t0 = sg["s"] + (sg["e"] - sg["s"]) * acc / total
            acc += len(w) + 1
            out.append((t0, sg["s"] + (sg["e"] - sg["s"]) * acc / total, clean(w), sg["who"]))
    return out


def caption(img, t, ws):
    cur = None
    for w in ws:
        if w[0] <= t < w[1] + 0.12:
            cur = w
    if cur is None:
        return
    k = back(min(1.0, (t - cur[0]) / 0.12))
    sc = 1.25 - 0.25 * k
    s = cur[2]
    d0 = ImageDraw.Draw(img)
    bb = d0.textbbox((0, 0), s, font=F_WORD, stroke_width=14)
    tw, th = bb[2] - bb[0] + 20, bb[3] - bb[1] + 20
    tl = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(tl).text((10 - bb[0], 10 - bb[1]), s, font=F_WORD, fill=CAP_COL.get(cur[3], (255, 232, 60)),
                            stroke_width=14, stroke_fill=(10, 10, 14))
    sc *= min(1.0, 1000 / tw)
    if abs(sc - 1) > 0.01:
        tl = tl.resize((max(1, int(tw * sc)), max(1, int(th * sc))), Image.BICUBIC)
    img.paste(tl, (int(VW / 2 - tl.width / 2), int(CAP_Y - tl.height / 2)), tl)


# ---------------------------------------------------------------- Bildaufbau
_DIST = None


def iris(img, r):
    global _DIST
    if _DIST is None:
        yy, xx = np.mgrid[0:VH, 0:VW]
        _DIST = np.sqrt((xx - VW / 2) ** 2 + (yy - VH / 2) ** 2).astype(np.float32)
    a = np.clip(_DIST - r, 0, 1)[..., None]
    arr = np.asarray(img, np.float32)
    arr = arr * (1 - a) + np.array([16, 18, 30], np.float32) * a
    return Image.fromarray(arr.astype(np.uint8))


_G = {}


def compose(t):
    objs, ws, dur = _G["objs"], _G["ws"], _G["dur"]
    idx = 0
    for i, o in enumerate(objs):
        if o.s <= t:
            idx = i
    sc = objs[idx]
    img = sc.frame(t)
    cam = sc.camera(t)
    if cam:
        z, cx, cy, sh = cam
        dx, dy = abs(cx - VW / 2) + sh, abs(cy - VH / 2) + sh
        z = max(z, VW / (VW - 2 * dx), VH / (VH - 2 * dy))      # nie schwarze Ränder
        if sh:
            rnd = random.Random(int(t * 30))
            cx += rnd.uniform(-sh, sh)
            cy += rnd.uniform(-sh, sh)
        a = 1 / z
        img = img.transform((VW, VH), Image.AFFINE, (a, 0, cx - a * VW / 2, 0, a, cy - a * VH / 2), Image.BICUBIC)
    sc.overlay(img, t)
    img = img.convert("RGB")
    r_full = math.hypot(VW, VH) / 2 + 2
    k = 1.0
    if idx > 0 and not getattr(sc, "hard_in", False):
        k = min(k, (t - sc.s) / 0.3)
    if idx + 1 < len(objs) and not getattr(objs[idx + 1], "hard_in", False):
        k = min(k, (sc.e - t) / 0.3)
    if idx == len(objs) - 1:
        k = min(k, (dur - t) / 0.7)
    if k < 1:
        img = iris(img, r_full * ease(max(0.0, k)))
    caption(img, t, ws)
    return np.asarray(img).tobytes()


# ---------------------------------------------------------------- Ton
def lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, mode="same")


def storm_noise(dur, seed=1):
    rng = np.random.RandomState(seed)
    n = int(dur * SR)
    tt = np.arange(n) / SR
    wind = lowpass(rng.randn(n), 120) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.23 * tt) * np.sin(2 * np.pi * 0.11 * tt + 1))
    rainn = hp(rng.randn(n), 3) * 0.12
    wav = lowpass(rng.randn(n), 40) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.45 * tt) ** 2)
    return wind * 9 + rainn + wav * 4


def lapping(dur, seed=2, amt=1.0):
    rng = np.random.RandomState(seed)
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return lowpass(rng.randn(n), 60) * (0.4 + 0.6 * np.sin(2 * np.pi * 0.35 * tt) ** 4) * 3 * amt


def thunder(seed=3):
    rng = np.random.RandomState(seed)
    n = int(3.0 * SR)
    tt = np.arange(n) / SR
    rumble = lowpass(rng.randn(n), 300) * np.exp(-tt * 1.1) * 12
    crack = hp(rng.randn(int(0.25 * SR)), 2) * np.exp(-np.arange(int(0.25 * SR)) / SR * 14) * 1.2
    rumble[:len(crack)] += crack
    return rumble


def creak():
    tt = np.arange(int(0.5 * SR)) / SR
    f = 180 + 60 * np.sin(2 * np.pi * 3 * tt)
    return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.sin(np.pi * tt / tt[-1]) * 0.15


def sfx(objs, out, dur):
    st = {type(o).__name__: o for o in objs}

    def span(name):
        return st[name].s, st[name].e

    # ruhiges Wasser, Möwen, Stimmengemurmel am Ufer
    s, e = span("Ufer")
    add(out, lapping(st["Sturm"].s - s), s, 0.5)
    add(out, lowpass(np.random.randn(int((e - s) * SR)), 30) * 1.2, s, 0.25)
    for k in range(3):
        f0 = 1500 + 300 * k
        tt = np.arange(int(0.35 * SR)) / SR
        add(out, np.sin(2 * np.pi * (f0 - 500 * tt) * tt) * np.exp(-tt * 6), s + 0.8 + k * 1.3, 0.08)
    s, e = span("Abfahrt")
    for k in range(int((e - s) / 1.6)):
        add(out, creak(), s + 0.4 + k * 1.6, 0.5)
    # Sturm: vom Haken, dann vom Aufziehen bis zum "Schweig!"
    s, e = span("Hook")
    add(out, storm_noise(e - s, 5) * np.clip(np.arange(int((e - s) * SR)) / (0.1 * SR), 0, 1), s, 0.22)
    s0 = st["Sturm"].s
    s1 = st["Stille"].s + 0.25
    n = int((s1 - s0) * SR)
    env = np.clip(np.arange(n) / ((st["Sturm"].e - s0) * 0.8 * SR), 0, 1)
    env[-int(0.25 * SR):] *= np.linspace(1, 0, int(0.25 * SR))
    add(out, storm_noise(s1 - s0, 7) * env, s0, 0.22)
    # Donner zu jedem Blitz
    for name in ("Hook", "Wellen", "Aufstehen"):
        o = st[name]
        for tb in o.BOLTS:
            add(out, thunder(int(tb * 10)), o.s + tb, 0.6)
    add(out, thunder(11), st["Petrus"].s + 1.2, 0.5)
    add(out, thunder(12), st["Andreas"].s + 0.3, 0.5)
    s, e = span("Wellen")
    for k in range(3):
        add(out, lowpass(np.random.randn(int(0.8 * SR)), 8) * np.exp(-np.arange(int(0.8 * SR)) / SR * 4) * 2,
            s + 0.5 + k * 1.4, 0.5)
    # Stille: ein Tropfen, sanftes Plätschern
    s, e = span("Stille")
    tt = np.arange(int(0.4 * SR)) / SR
    add(out, np.sin(2 * np.pi * (1200 + 900 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 18), s + 1.0, 0.2)
    add(out, lapping(st["Outro"].e - s - 1.2, 9, 0.6), s + 1.2, 0.35)
    # Morgen: Vögel
    s, e = span("Outro")
    for k in range(5):
        tt = np.arange(int(0.18 * SR)) / SR
        add(out, np.sin(2 * np.pi * (2600 + 800 * np.sin(tt * 60)) * tt) * np.exp(-tt * 12), s + 1.0 + k * 0.9, 0.05)


def pad(out, t0, t1, chords=((60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)), vol=0.035):
    t, i = t0, 0
    while t < t1:
        dur = min(3.2, t1 - t)
        tt = np.arange(int(dur * SR)) / SR
        env = np.clip(tt / 1.0, 0, 1) * np.clip((dur - tt) / 1.0, 0, 1)
        for m in chords[i % len(chords)]:
            f = 440 * 2 ** ((m - 69) / 12)
            add(out, (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 2.003 * tt)) * env, t, vol)
        t += 3.0
        i += 1


def music(objs, segs, dur):
    st = {type(o).__name__: o for o in objs}
    mus = np.zeros(int(SR * dur) + SR)
    tension(mus, st["Hook"].s, st["Ufer"].s)
    calm(mus, st["Ufer"].s, st["Sturm"].s)
    tension(mus, st["Sturm"].s, st["Stille"].s)
    pad(mus, st["Stille"].s + 1.0, st["Outro"].s + 0.5)
    happy(mus, st["Outro"].s, dur - 0.4, bpm=96, vol=0.07, drums=False)
    duck = np.ones(len(mus))
    for sg in segs:
        if sg["text"]:
            duck[int(sg["s"] * SR):int((sg["e"] + 0.2) * SR)] = 0.6
    return mus * np.convolve(duck, np.ones(4000) / 4000, mode="same")


def build_audio(segs, objs, voices, dur, path):
    n = int(SR * dur)
    out = np.zeros(n)
    sfx(objs, out, dur)
    out += music(objs, segs, dur)[:n]
    out *= 0.7
    for sg, v in zip(segs, voices):
        if v is not None:
            add(out, v, sg["s"], 1.0)
    t = np.arange(n) / SR
    out *= np.clip((dur - t) / 0.7, 0, 1)
    out = np.tanh(out * 1.1) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def plan(voices):
    segs, objs, dur = timeline(LINES, voices, SCENES, gaps=GAPS, leads={}, tail=1.2)
    for o in objs:
        o.lines = [sg for sg in segs if o.s - 0.01 <= sg["s"] < o.e]
        o.hard_in = any(type(o) is SCENES[h] for h in HARD)
    return segs, objs, dur


def main():
    random.seed(12)
    np.random.seed(12)
    voices = make_voices(LINES, FX, "_tmp_jesus", own_dir="stimme_jesus")
    segs, objs, dur = plan(voices)
    print(f"Länge: {dur:.1f} s", flush=True)
    for o in objs:
        print(f"  {type(o).__name__:10s} {o.s:6.2f} - {o.e:6.2f}", flush=True)
    wav = "_tmp_jesus_audio.wav"
    build_audio(segs, objs, voices, dur, wav)
    _G.update(objs=objs, ws=words(segs), dur=dur)
    out = os.environ.get("OUT", "jesus_sturm_9x16.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", "30",
           "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with mp.get_context("fork").Pool(4) as pool:
        for buf in pool.imap(compose, [i / 30 for i in range(int(dur * 30))], chunksize=4):
            p.stdin.write(buf)
    p.stdin.close()
    p.wait()
    os.remove(wav)
    print("Fertig:", out, flush=True)


if __name__ == "__main__":
    main()
