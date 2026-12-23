#!/usr/bin/env python3
"""3D-Block-Story "Unsere Stadt fing an zu schweben" (9:16, Wort-für-Wort-Untertitel).

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx PIPER_SPEED=1.0 python3 make_schwebe.py  ->  schwebe_9x16.mp4
Eigene Stimme: stimme_schwebe/01.m4a ... (eine Datei pro Zeile).
"""
import math
import multiprocessing as mp
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw

import blk_scenes as A
import blk_scenes2 as B
from blk3d import H, W
from make_arche import calm, epic, happy, tension
from px_audio import SR, add, make_voices, norm, nz, resample, reverb, sine, sqw, timeline
from toon_engine import back, font

LINES = [
    ("hook", "Eines Morgens fing unsere ganze Stadt an zu schweben.", "erz"),
    ("steigen", "Erst ein paar Meter. Dann hundert. Dann tausend.", "erz"),
    ("flugzeug", "Ein Flugzeug flog direkt unter uns hindurch.", "erz"),
    ("strasse", "Die Polizei sagte nur: Bleibt in euren Häusern!", "erz"),
    ("freunde", "Aber meine Freunde und ich wollten wissen, warum.", "erz"),
    ("rand", "Wir liefen bis zum Rand der Stadt und schauten nach unten.", "erz"),
    ("kristall", "Unter der Stadt leuchtete etwas. Ein riesiger lila Kristall.", "erz"),
    ("lichter", "Und jedes Mal, wenn irgendwo ein Licht anging, leuchtete er heller. Und wir stiegen noch höher.", "erz"),
    ("kalt", "Die Luft wurde dünn. Es wurde eiskalt. Und es fing an zu schneien.", "erz"),
    ("idee", "Da hatten wir eine Idee: Wir mussten den ganzen Strom abschalten.", "erz"),
    ("rennen", "Wir rannten zum Kraftwerk am Rand der Stadt.", "erz"),
    ("hebel", "Ich zog den großen Hebel nach unten.", "erz"),
    ("dunkel", "Und alle Lichter gingen aus.", "erz"),
    ("sinken", "Die Stadt sank. Langsam. Ganz langsam. Bis sie wieder genau in ihr Loch passte.", "erz"),
    ("regel", "Seitdem gibt es bei uns eine neue Regel: Jeden Abend um acht ist eine Stunde lang der Strom aus.", "erz"),
    ("sterne", "Und weißt du was? Das ist jetzt die schönste Stunde des Tages.", "erz"),
    ("outro", "Würdest du in einer schwebenden Stadt wohnen? Schreib's in die Kommentare!", "erz"),
]
SCENES = dict(hook=A.Hook, steigen=A.Steigen, flugzeug=A.Flugzeug, strasse=A.Strasse, freunde=A.Freunde,
              rand=A.Rand, kristall=A.Kristall, lichter=A.Lichter, kalt=B.Kalt, idee=B.Idee, rennen=B.Rennen,
              hebel=B.Hebel, dunkel=B.Dunkel, sinken=B.Sinken, regel=B.Regel, sterne=B.Sterne, outro=B.Outro)
F_WORD = font(118, "Black")


def fx_erz(x, own):
    return norm(reverb(x if own else resample(x, 1.04), 0.15), 0.92)


FX = dict(erz=fx_erz)


# ---------------------------------------------------------------- Wort-Untertitel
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
            out.append((t0, sg["s"] + (sg["e"] - sg["s"]) * acc / total, w))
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
        k = min(k, (t - sc.s) / 0.22)
    if idx + 1 < len(objs):
        k = min(k, (sc.e - t) / 0.22)
    k = min(k, t / 0.4, (dur - t) / 0.6)
    if k < 1:
        img = Image.fromarray((np.asarray(img, np.float32) * max(0.0, k)).astype(np.uint8))
    caption(img, t, ws)
    return np.asarray(img).tobytes()


# ---------------------------------------------------------------- Ton
def sfx(objs, out, dur):
    st = {type(o).__name__: o for o in objs}
    n = len(out)
    t = np.arange(n) / SR

    def span(name):
        o = st[name]
        return o.s, o.e

    s, e = span("Hook")
    rum = np.convolve(np.random.randn(int((e - s) * SR)), np.ones(80) / 80, mode="same") * 6
    add(out, rum * np.sin(np.pi * np.linspace(0, 1, len(rum))), s, 0.7)
    for name in ("Steigen", "Flugzeug", "Rand", "Kristall", "Lichter", "Kalt", "Idee", "Rennen", "Hebel"):
        s, e = span(name)
        w = np.convolve(np.random.randn(int((e - s) * SR)), np.ones(200) / 200, mode="same") * 5
        add(out, w, s, 0.5)
    s, e = span("Flugzeug")
    tt = np.arange(int((e - s) * SR)) / SR
    add(out, np.convolve(np.random.randn(len(tt)), np.ones(12) / 12, mode="same") * np.sin(np.pi * tt / tt[-1]) * 3,
        s, 0.5)
    s, e = span("Strasse")
    tt = np.arange(int((e - s) * SR)) / SR
    add(out, np.sin(2 * np.pi * np.cumsum(700 + 200 * np.sign(np.sin(2 * np.pi * 1.5 * tt))) / SR) * 0.3, s, 0.4)
    s, e = span("Kristall")
    tt = np.arange(int((e - s) * SR)) / SR
    add(out, (np.sin(2 * np.pi * 220 * tt) + np.sin(2 * np.pi * 330.5 * tt)) * 0.2 * np.sin(np.pi * tt / tt[-1]), s, 0.5)
    s, e = span("Idee")
    for j, f in enumerate((784, 1047, 1319)):
        add(out, sine(f, 0.6, 5), s + (e - s) * 0.45 + j * 0.07, 0.2)
    s, e = span("Rennen")
    k = s
    while k < e:
        add(out, nz(0.05, 50, 3), k, 0.4)
        k += 0.16
    s, e = span("Hebel")
    add(out, sqw(70, 0.4, 0.5, 8), s + (e - s) * 0.72, 0.8)
    add(out, nz(0.5, 6), s + (e - s) * 0.72, 0.6)
    s, e = span("Dunkel")
    tt = np.arange(int(1.6 * SR)) / SR
    add(out, np.sin(2 * np.pi * np.cumsum(400 * np.exp(-tt * 2.5) + 30) / SR) * np.exp(-tt * 1.2), s + 0.4, 0.5)
    s, e = span("Sinken")
    add(out, sine(36, 2.0, 1.5), e - 1.0, 1.0)
    add(out, nz(1.2, 3, 30) * 2, e - 1.0, 0.6)
    for name in ("Regel", "Sterne"):
        s, e = span(name)
        k = s + 0.3
        while k < e:
            add(out, sine(4200, 0.04, 60), k, 0.05)
            add(out, sine(4200, 0.04, 60), k + 0.08, 0.04)
            k += 0.7


def music(objs, segs, dur):
    st = {type(o).__name__: o for o in objs}
    mus = np.zeros(int(SR * dur) + SR)
    tension(mus, st["Hook"].s, st["Strasse"].s)
    tension(mus, st["Strasse"].s, st["Lichter"].s)
    epic(mus, st["Lichter"].s, st["Dunkel"].s, bpm=120)
    calm(mus, st["Sinken"].s, st["Outro"].s)
    happy(mus, st["Outro"].s, dur - 0.4, bpm=110, vol=0.08, drums=False)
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
    return timeline(LINES, voices, SCENES, gaps={}, leads={}, tail=1.0)


def main():
    random.seed(7)
    np.random.seed(7)
    voices = make_voices(LINES, FX, "_tmp_schwebe", own_dir="stimme_schwebe")
    segs, objs, dur = plan(voices)
    print(f"Länge: {dur:.1f} s", flush=True)
    wav = "_tmp_schwebe_audio.wav"
    build_audio(segs, objs, voices, dur, wav)
    _G.update(objs=objs, ws=words(segs), dur=dur)
    out = "schwebe_9x16.mp4"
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
