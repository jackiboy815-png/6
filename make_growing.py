#!/usr/bin/env python3
"""3D-Block-Story (Englisch) "In this town, the houses grow" (9:16, Wort-für-Wort-Untertitel).

Benutzung:
    PIPER_MODEL=/pfad/en-us-ryan-medium.onnx PIPER_SPEED=1.0 python3 make_growing.py  ->  growing_town_9x16.mp4
Eigene Stimme: stimme_growing/01.m4a ... (eine Datei pro Zeile).
"""
import math
import multiprocessing as mp
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw

import blk_garden as G
import blk_garden_scenes as S
from blk3d import H, W
from make_arche import calm, epic, happy, tension
from px_audio import SR, add, hp, make_voices, norm, nz, reverb, sine, timeline
from toon_engine import back, ease, font

LINES = [
    ("hook", "In this town, the houses grow.", "erz"),
    ("night", "Every single night, every house gets one floor taller.", "erz"),
    ("legs", "Nobody knows why. But trust me, everyone here has really strong legs.", "erz"),
    ("myhouse", "My house started with two floors. Now it has thirty-one.", "erz"),
    ("tower", "And the old clock tower? It's so tall, it disappears into the clouds.", "erz"),
    ("rain", "Oh, and sometimes, on perfectly sunny days, it rains. But only on our town.", "erz"),
    ("friend", "So my best friend Mia and I decided to find out what's up there.", "erz"),
    ("elevator", "We took the elevator. Floor one hundred. Floor five hundred. Floor one thousand.", "erz"),
    ("above", "We went right through the clouds. And then, the doors opened.", "erz"),
    ("eye", "And right in front of us... was a giant eye.", "erz"),
    ("reveal", "Our sun was a lamp. Our town was in a flower pot. And we were her plants.", "erz"),
    ("water", "Every night, she waters us. That's why we grow.", "erz"),
    ("scissors", "But one evening, she came back. With scissors. And the tallest plant was our clock tower.", "erz"),
    ("lights", "We had to show her that we're alive. So everyone climbed onto the roofs, with every flashlight we had.",
     "erz"),
    ("smiley", "And together, we made the biggest smiley in the world.", "erz"),
    ("smile", "She saw it. She put the scissors away. And she smiled back.", "erz"),
    ("ending", "So in this town, nobody ever complains about the rain.", "erz"),
    ("outro", "Would you live in a town that grows? Tell me in the comments!", "erz"),
]
SCENES = dict(hook=S.Hook, night=S.Night, legs=S.Legs, myhouse=S.MyHouse, tower=S.Tower, rain=S.Rain,
              friend=S.Friend, elevator=S.Elevator, above=S.Above, eye=S.Eye, reveal=S.Reveal, water=S.Water,
              scissors=S.Scissors, lights=S.Lights, smiley=S.Smiley, smile=S.Smile, ending=S.Ending, outro=S.Outro)
GAPS = {"eye": 0.9, "reveal": 1.1, "smiley": 0.7, "ending": 0.8}
F_WORD = font(118, "Black")


def fx_erz(x, own):
    return norm(reverb(x, 0.12), 0.92)


FX = dict(erz=fx_erz)


# ---------------------------------------------------------------- Wort-Untertitel
def clean(w):
    return w.strip(".,;:…").replace("...", "") or w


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
            out.append((t0, sg["s"] + (sg["e"] - sg["s"]) * acc / total, clean(w)))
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
    ImageDraw.Draw(tl).text((10 - bb[0], 10 - bb[1]), s, font=F_WORD, fill=(255, 232, 60), stroke_width=14,
                            stroke_fill=(10, 10, 14))
    fit = min(1.0, 1000 / tw)
    sc *= fit
    if abs(sc - 1) > 0.01:
        tl = tl.resize((max(1, int(tw * sc)), max(1, int(th * sc))), Image.BICUBIC)
    img.paste(tl, (int(W / 2 - tl.width / 2), int(1260 - tl.height / 2)), tl)


# ---------------------------------------------------------------- Bildaufbau
_G = {}


def compose(t):
    objs, ws, dur = _G["objs"], _G["ws"], _G["dur"]
    idx = 0
    for i, o in enumerate(objs):
        if o.s <= t:
            idx = i
    sc = objs[idx]
    img = sc.frame(t).convert("RGB")
    if hasattr(sc, "overlay"):
        sc.overlay(img, t)
    k = 1.0
    if idx > 0:
        k = min(k, (t - sc.s) / 0.22)
    if idx + 1 < len(objs):
        k = min(k, (sc.e - t) / 0.22)
    k = min(k, t / 0.3 + 0.35, (dur - t) / 0.6)
    if k < 1:
        img = Image.fromarray((np.asarray(img, np.float32) * max(0.0, k)).astype(np.uint8))
    caption(img, t, ws)
    return np.asarray(img).tobytes()


# ---------------------------------------------------------------- Ton
def bloop(f0=320.0, f1=980.0, dur=0.11):
    t = np.arange(int(dur * SR)) / SR
    f = f0 + (f1 - f0) * t / dur
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 20) * np.clip(t / 0.004, 0, 1)


def snip():
    n = hp(nz(0.05, 70), 4)
    t = np.arange(int(0.25 * SR)) / SR
    ring = (np.sin(2 * np.pi * 3150 * t) + 0.6 * np.sin(2 * np.pi * 4720 * t)) * np.exp(-t * 26) * 0.5
    out = ring.copy()
    out[:len(n)] += n * 0.9
    return out


def ding():
    t = np.arange(int(1.3 * SR)) / SR
    return (np.sin(2 * np.pi * 1318.5 * t) + 0.4 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t * 3.2)


def click():
    return hp(nz(0.012, 300), 2)


def whoosh(dur, smooth=30):
    n = int(dur * SR)
    return nz(dur, 0, smooth) * np.sin(np.pi * np.linspace(0, 1, n)) ** 2 * 3.0


def boom():
    t = np.arange(int(2.4 * SR)) / SR
    f = 62 * np.exp(-t * 1.4) + 27
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.3)


def thump(f=85.0, dur=0.14):
    t = np.arange(int(dur * SR)) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 30) + nz(dur, 60, 6) * 0.3


def rainfall(dur, seed=1):
    rng = np.random.RandomState(seed)
    n = int(dur * SR)
    x = hp(rng.randn(n), 3) * 0.18
    for _ in range(int(dur * 60)):
        k = rng.randint(0, max(1, n - 400))
        x[k:k + 300] += hp(rng.randn(300), 2) * np.exp(-np.arange(300) / 40) * rng.uniform(0.1, 0.35)
    env = np.clip(np.arange(n) / (0.4 * SR), 0, 1) * np.clip((n - np.arange(n)) / (0.4 * SR), 0, 1)
    return x * env


def sfx(objs, out, dur):
    st = {type(o).__name__: o for o in objs}
    rnd = random.Random(3)

    def span(name):
        o = st[name]
        return o.s, o.e

    def at(name, u):
        s, e = span(name)
        return s + (e - s) * u

    # Haken: Häuser ploppen hoch
    s, e = span("Hook")
    for i in range(26):
        u = 0.04 + 0.8 * i / 25
        add(out, bloop(260 + 14 * i, 700 + 20 * i), at("Hook", u), 0.22)
    add(out, whoosh(e - s, 60) * 0.25, s, 0.5)
    # Nacht: Grillen + versetztes Ploppen
    s, e = span("Night")
    k = s + 0.2
    while k < e:
        for j in range(3):
            add(out, sine(4300, 0.035, 60), k + j * 0.07, 0.05)
        k += 0.9
    for B in G.LAYOUT:
        add(out, bloop(rnd.uniform(240, 420), rnd.uniform(700, 1100)), at("Night", 0.08 + 0.62 * B["ph"]), 0.12)
    # Treppe: schwere Schritte, schnelle Oma-Schritte, Schnaufen
    s, e = span("Legs")
    k = s
    while k < e:
        add(out, thump(70, 0.18), k, 0.5)
        k += 0.45
    k = s + 0.1
    while k < e:
        add(out, thump(140, 0.07), k, 0.25)
        k += 0.15
    k = s + 0.3
    while k < e:
        n = int(0.35 * SR)
        add(out, nz(0.35, 0, 40) * np.sin(np.pi * np.linspace(0, 1, n)) * 1.5, k, 0.35)
        k += 0.7
    # Mein Haus: 29 Stockwerke ploppen
    grid = np.linspace(0, 1, 2001)
    eg = np.array([ease(x) for x in grid])
    for f in range(1, 30):
        x = float(np.interp(f / 29, eg, grid))
        add(out, bloop(300 + 12 * f, 800 + 25 * f, 0.09), at("MyHouse", 0.4 + 0.5 * x), 0.2)
    # Turm: Wind
    s, e = span("Tower")
    add(out, whoosh(e - s, 200) * 0.6, s, 0.5)
    # Regen bei Sonnenschein
    s, e = span("Rain")
    add(out, rainfall(e - s), s, 1.0)
    for j in range(4):
        add(out, sine(2600 + 300 * j, 0.08, 20), s + 0.5 + j * 0.7, 0.06)
    # Freunde: Schritte
    s, e = span("Friend")
    k = s
    while k < at("Friend", 0.85):
        add(out, thump(160, 0.06), k, 0.22)
        k += 0.24
    # Aufzug: Ding, Motor, Wind
    s, e = span("Elevator")
    add(out, ding(), s + 0.05, 0.3)
    t0 = at("Elevator", 0.08)
    n = int((e - t0) * SR)
    tt = np.arange(n) / SR
    f = 70 + 40 * tt / max(1e-3, tt[-1])
    motor = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR))
    add(out, motor * np.clip(tt / 0.4, 0, 1) * 0.5, t0, 0.35)
    add(out, whoosh(e - t0, 120) * 0.3, t0, 0.5)
    # Oben: durch die Wolken, Ding, Türen
    s, e = span("Above")
    add(out, whoosh(at("Above", 0.4) - s, 25), s, 0.5)
    add(out, ding(), at("Above", 0.47), 0.35)
    d0 = at("Above", 0.55)
    n = int(0.9 * SR)
    add(out, nz(0.9, 0, 12) * np.sin(np.pi * np.linspace(0, 1, n)) * 0.8, d0, 0.4)
    # Auge: Bumm + Zwinkern
    s, e = span("Eye")
    add(out, boom(), at("Eye", 0.33), 0.9)
    add(out, whoosh(0.25, 8) * 0.5, at("Eye", 0.72), 0.4)
    # Enthüllung: großes Zoom-Rauschen
    s, e = span("Reveal")
    add(out, whoosh(min(4.0, e - s), 50), s, 0.5)
    add(out, boom() * 0.6, s + 0.1, 0.5)
    # Gießen: Wasser + Ploppen
    s, e = span("Water")
    w0 = at("Water", 0.12)
    add(out, rainfall(e - w0, 5) * 1.3, w0, 1.0)
    for B in G.LAYOUT:
        add(out, bloop(rnd.uniform(260, 420), rnd.uniform(760, 1100)), at("Water", 0.28 + 0.5 * B["ph"]), 0.1)
    # Schere: schnipp, schnapp
    s, e = span("Scissors")
    u0 = 0.45
    tt = at("Scissors", u0)
    k = math.ceil((tt * 9.0 - 1.5 * math.pi) / (2 * math.pi))
    while True:
        tc = (1.5 * math.pi + 2 * math.pi * k) / 9.0
        if tc > e:
            break
        if tc >= tt:
            add(out, snip(), tc, 0.55)
        k += 1
    # Taschenlampen: Klicks
    for i, u in enumerate(S.LIGHT_ON):
        if i % 3 == 0:
            add(out, click(), at("Lights", u), 0.35)
    # Smiley: Glitzer-Arpeggio
    s, e = span("Smiley")
    for j, f in enumerate((784, 988, 1175, 1568, 1976)):
        add(out, sine(f, 1.2, 3) * 0.5, s + 0.3 + j * 0.09, 0.12)
    # Lächeln: warmer Akkord
    s, e = span("Smile")
    for f in (523.25, 659.25, 783.99):
        tt2 = np.arange(int(2.2 * SR)) / SR
        add(out, np.sin(2 * np.pi * f * tt2) * np.clip(tt2 / 0.3, 0, 1) * np.exp(-tt2 * 1.2), at("Smile", 0.6), 0.06)
    # Ende: Regen aus der Gießkanne
    s, e = span("Ending")
    add(out, rainfall(e - s, 7), s, 0.9)


def music(objs, segs, dur):
    st = {type(o).__name__: o for o in objs}
    mus = np.zeros(int(SR * dur) + SR)
    happy(mus, st["Hook"].s + 0.2, st["Elevator"].s, bpm=104, vol=0.08, drums=True)
    tension(mus, st["Elevator"].s, st["Reveal"].s)
    epic(mus, st["Reveal"].s, st["Water"].s, bpm=104)
    calm(mus, st["Water"].s, st["Scissors"].s)
    tension(mus, st["Scissors"].s, st["Smiley"].s)
    calm(mus, st["Smiley"].s, st["Ending"].s)
    happy(mus, st["Ending"].s, dur - 0.4, bpm=110, vol=0.08, drums=False)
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
    out *= np.clip((dur - t) / 0.6, 0, 1)
    out = np.tanh(out * 1.1) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def plan(voices):
    return timeline(LINES, voices, SCENES, gaps=GAPS, leads={}, tail=1.0)


def main():
    random.seed(7)
    np.random.seed(7)
    voices = make_voices(LINES, FX, "_tmp_growing", own_dir="stimme_growing")
    segs, objs, dur = plan(voices)
    print(f"Länge: {dur:.1f} s", flush=True)
    for o in objs:
        print(f"  {type(o).__name__:10s} {o.s:6.2f} - {o.e:6.2f}", flush=True)
    wav = "_tmp_growing_audio.wav"
    build_audio(segs, objs, voices, dur, wav)
    _G.update(objs=objs, ws=words(segs), dur=dur)
    out = os.environ.get("OUT", "growing_town_9x16.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30",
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
