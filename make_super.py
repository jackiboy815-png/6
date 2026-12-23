#!/usr/bin/env python3
"""3D-Block-Story "In dieser Stadt bekommt jeder mit 13 eine Superkraft" (9:16, Wort-für-Wort-Untertitel).

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx PIPER_SPEED=1.0 python3 make_super.py  ->  superkraft_9x16.mp4
Eigene Stimme: stimme_super/01.m4a ... (eine Datei pro gesprochener Zeile).
Nur die Stimmen (ohne Musik und Geräusche): NUR_STIMME=1 OUT=superkraft_nur_stimme_9x16.mp4 python3 make_super.py
"""
import multiprocessing as mp
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw

import blk_super_scenes as S
from blk3d import H, W
from make_arche import calm, epic, happy, tension
from px_audio import SR, add, hp, make_voices, norm, nz, resample, reverb, sine, timeline
from toon_engine import back, font

LINES = [
    ("hook", "In dieser Stadt bekommt jeder an seinem dreizehnten Geburtstag eine Superkraft.", "erz"),
    ("lea", "Meine Schwester Lea kann fliegen.", "erz"),
    ("ben", "Mein bester Freund Ben wird unsichtbar, wenn er niest.", "erz"),
    ("ben", "Hatschi!", "ben"),
    ("ich", "Und ich? Ich kann mit Tauben reden.", "erz"),
    ("lachen", "Die ganze Schule hat gelacht.", "erz"),
    ("lachen", "Hahaha!", "kinder"),
    ("lachen", "Sogar die Tauben.", "erz"),
    ("boese", "Doch dann kam ein Mann mit einer seltsamen Maschine.", "erz"),
    ("saugen", "Er saugte allen die Superkräfte weg. Einem nach dem anderen.", "erz"),
    ("fallen", "Lea fiel vom Himmel. Zum Glück direkt in den Brunnen.", "erz"),
    ("allein", "Am Ende hatte nur noch einer seine Kraft. Ich. Wer will schon mit Tauben reden?", "erz"),
    ("fragen", "Also fragte ich die Tauben: Habt ihr gesehen, wo er hin ist?", "erz"),
    ("taube", "Gurr. Wir sehen alles. Er ist im alten Kraftwerk.", "taube"),
    ("schwarm", "Und dann kamen sie. Alle Tauben der Stadt. Tausende.", "erz"),
    ("sieg", "Die Maschine ging kaputt. Und alle bekamen ihre Kräfte zurück.", "erz"),
    ("ende", "Seitdem lacht keiner mehr über mich. Und die Tauben kriegen jeden Tag Pommes.", "erz"),
    ("outro", "Welche Superkraft hättest du gern? Schreib's in die Kommentare!", "erz"),
]
SCENES = dict(hook=S.Hook, lea=S.Lea, ben=S.Ben, ich=S.Ich, lachen=S.Lachen, boese=S.Boese, saugen=S.Saugen,
              fallen=S.Fallen, allein=S.Allein, fragen=S.Fragen, taube=S.Taube, schwarm=S.Schwarm, sieg=S.Sieg,
              ende=S.Ende, outro=S.Outro)
GAPS = {name: 0.35 for name in SCENES}
GAPS.update(taube=0.45, schwarm=0.45, outro=0.5)
CAP_COL = {"erz": (255, 232, 60), "ben": (170, 226, 255), "kinder": (255, 170, 200), "taube": (210, 200, 255)}
F_WORD = font(118, "Black")


# ---------------------------------------------------------------- Stimmen
def fx_erz(x, own):
    return norm(reverb(x if own else resample(x, 1.08), 0.12), 0.92)


def fx_ben(x, own):
    return norm(reverb(x if own else resample(x, 1.16), 0.1), 0.95)


def fx_kinder(x, own):
    y = x if own else resample(x, 1.22)
    z = np.zeros(len(y) + 2400)
    z[:len(y)] += y
    y2 = y if own else resample(x, 1.3)
    z[1200:1200 + len(y2)] += 0.7 * y2
    return norm(reverb(z, 0.2), 0.9)


def fx_taube(x, own):
    y = x if own else resample(x, 1.32)
    tt = np.arange(len(y)) / SR
    return norm(reverb(y * (1 + 0.28 * np.sin(2 * np.pi * 24 * tt)), 0.15), 0.92)


FX = dict(erz=fx_erz, ben=fx_ben, kinder=fx_kinder, taube=fx_taube)


# ---------------------------------------------------------------- Untertitel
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
    k = 1.0
    if idx > 0:
        k = min(k, (t - sc.s) / 0.16)
    if idx + 1 < len(objs):
        k = min(k, (sc.e - t) / 0.16)
    k = min(k, t / 0.2 + 0.5, (dur - t) / 0.6)
    if k < 1:
        img = Image.fromarray((np.asarray(img, np.float32) * max(0.0, k)).astype(np.uint8))
    caption(img, t, ws)
    return np.asarray(img).tobytes()


# ---------------------------------------------------------------- Ton
def lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, mode="same")


def whoosh(dur, smooth=20):
    n = int(dur * SR)
    return lowpass(np.random.randn(n), smooth) * np.sin(np.pi * np.linspace(0, 1, n)) ** 2 * 4


def coo(n=2, f0=330.0):
    """Taubengurren: tiefe, wabernde Töne."""
    parts = []
    for i in range(n):
        tt = np.arange(int(0.32 * SR)) / SR
        f = f0 * (1 + 0.08 * np.sin(2 * np.pi * 9 * tt)) * (1.0 - 0.15 * i)
        env = np.sin(np.pi * tt / tt[-1]) ** 1.5
        parts.append(np.sin(2 * np.pi * np.cumsum(f) / SR) * env * (1 + 0.5 * np.sin(2 * np.pi * 30 * tt)))
        parts.append(np.zeros(int(0.06 * SR)))
    return np.concatenate(parts) * 0.6


def boom():
    tt = np.arange(int(1.6 * SR)) / SR
    f = 70 * np.exp(-tt * 2) + 30
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 2.2) + lowpass(np.random.randn(len(tt)), 6) * np.exp(-tt * 5) * 1.5


def zap(f0=400.0, f1=1600.0, dur=0.25):
    tt = np.arange(int(dur * SR)) / SR
    f = f0 + (f1 - f0) * tt / dur
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 8)


def flaps(dur, rate=11.0, seed=3):
    rng = np.random.RandomState(seed)
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return lowpass(rng.randn(n), 10) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * rate * tt))) * 3


def sfx(objs, out, dur):
    st = {type(o).__name__: o for o in objs}

    def span(name):
        return st[name].s, st[name].e

    def at(name, u):
        s, e = span(name)
        return s + (e - s) * u

    s, e = span("Hook")
    add(out, whoosh(e - s, 40) * 0.6, s, 0.5)
    for k in range(3):
        add(out, whoosh(0.7, 12), s + 0.4 + k * 1.3, 0.35)
    s, e = span("Lea")
    add(out, whoosh(e - s, 25), s, 0.5)
    o = st["Ben"]
    ts = o.line_t("ben") or at("Ben", 0.75)
    add(out, lowpass(np.random.randn(int(0.4 * SR)), 4) * np.exp(-np.arange(int(0.4 * SR)) / SR * 9) * 1.2, ts + 0.35,
        0.45)
    for j, f in enumerate((1175, 1568, 2093)):
        add(out, sine(f, 0.4, 7), ts + 0.4 + j * 0.06, 0.08)
    add(out, coo(2), at("Ich", 0.5), 0.45)
    s, e = span("Lachen")
    for k in range(4):
        add(out, coo(3, 360 + 20 * k), at("Lachen", 0.55) + k * 0.25, 0.25)
    s, e = span("Boese")
    k = s
    while k < e:
        add(out, sine(70, 0.18, 18) + lowpass(np.random.randn(int(0.18 * SR)), 30) * 0.5, k, 0.35)
        k += 0.5
    tt = np.arange(int((e - s) * SR)) / SR
    add(out, np.sin(2 * np.pi * 55 * tt) * np.clip(tt / 1.0, 0, 1) * 0.6, s, 0.25)
    s, e = span("Saugen")
    n = int((e - s) * SR)
    add(out, lowpass(np.random.randn(n), 8) * np.linspace(0.3, 1.0, n) * 2.5, s, 0.3)
    for k in range(8):
        add(out, zap(300 + 80 * k, 1500 + 100 * k), s + 0.3 + k * 0.45, 0.18)
    s, e = span("Fallen")
    tt = np.arange(int(1.6 * SR)) / SR
    add(out, np.sin(2 * np.pi * np.cumsum(1500 - 900 * tt / tt[-1]) / SR) * 0.5, at("Fallen", 0.08), 0.18)
    add(out, lowpass(np.random.randn(int(0.8 * SR)), 5) * np.exp(-np.arange(int(0.8 * SR)) / SR * 5) * 2.0,
        at("Fallen", 0.58), 0.5)
    add(out, flaps(1.2, 9), at("Allein", 0.3), 0.25)
    add(out, coo(2, 300), at("Fragen", 0.7), 0.35)
    add(out, coo(1, 320), st["Taube"].s + 0.15, 0.45)
    s, e = span("Schwarm")
    n = int((e - s) * SR)
    add(out, flaps(e - s, 13, 5) * np.linspace(0.3, 1.0, n), s, 0.45)
    s, e = span("Sieg")
    n = int((at("Sieg", 0.45) - s) * SR)
    add(out, flaps(n / SR, 14, 7), s, 0.35)
    add(out, boom(), at("Sieg", 0.45), 0.9)
    for j, f in enumerate((784, 988, 1175, 1568, 1976, 2349)):
        add(out, sine(f, 0.8, 4), at("Sieg", 0.5) + j * 0.08, 0.12)
    s, e = span("Ende")
    for k in range(5):
        add(out, coo(1, 300 + 30 * k), s + 0.3 + k * 0.7, 0.2)
        add(out, hp(nz(0.05, 60), 3), s + 0.5 + k * 0.7, 0.25)


def music(objs, segs, dur):
    st = {type(o).__name__: o for o in objs}
    mus = np.zeros(int(SR * dur) + SR)
    happy(mus, st["Hook"].s + 0.1, st["Boese"].s, bpm=116, vol=0.09, drums=True)
    tension(mus, st["Boese"].s, st["Schwarm"].s)
    epic(mus, st["Schwarm"].s, st["Ende"].s, bpm=126)
    happy(mus, st["Ende"].s, dur - 0.4, bpm=116, vol=0.08, drums=True)
    duck = np.ones(len(mus))
    for sg in segs:
        if sg["text"]:
            duck[int(sg["s"] * SR):int((sg["e"] + 0.2) * SR)] = 0.6
    return mus * np.convolve(duck, np.ones(4000) / 4000, mode="same")


def build_audio(segs, objs, voices, dur, path):
    n = int(SR * dur)
    out = np.zeros(n)
    if os.environ.get("NUR_STIMME") != "1":          # NUR_STIMME=1: keine Musik, keine Geräusche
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
    segs, objs, dur = timeline(LINES, voices, SCENES, gaps=GAPS, leads={n: 0.35 for n in SCENES}, tail=1.0)
    for o in objs:
        o.lines = [sg for sg in segs if o.s - 0.01 <= sg["s"] < o.e]
    return segs, objs, dur


def main():
    random.seed(13)
    np.random.seed(13)
    voices = make_voices(LINES, FX, "_tmp_super", own_dir="stimme_super")
    segs, objs, dur = plan(voices)
    print(f"Länge: {dur:.1f} s", flush=True)
    for o in objs:
        print(f"  {type(o).__name__:10s} {o.s:6.2f} - {o.e:6.2f}", flush=True)
    wav = "_tmp_super_audio.wav"
    build_audio(segs, objs, voices, dur, wav)
    _G.update(objs=objs, ws=words(segs), dur=dur)
    out = os.environ.get("OUT", "superkraft_9x16.mp4")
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
