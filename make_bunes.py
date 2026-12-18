#!/usr/bin/env python3
"""Comic-Video "FC BUNES – DAS VEREINSVIDEO" (9:16, 65 s): Stadion, Regen, Figuren, Musik und Geräusche.

Benutzung:
    python3 make_bunes.py   ->  fcbunes_9x16.mp4   (ohne Stimme: nur Musik, Geräusche und Schrift)
"""
import multiprocessing as mp
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image

import toon_bunes_scenes as S
from make_arche import happy
from px_audio import SR, add, hp, nz, sine
from toon_bunes import VH, VW

DUR = 65.0
SCHEDULE = [(S.Stadion, 0.0, 8.0), (S.Verein, 8.0, 16.0), (S.Mitglieder, 16.0, 28.0), (S.Spieltag, 28.0, 36.0),
            (S.Profil, 36.0, 44.0), (S.Kasse, 44.0, 52.0), (S.Entscheidung, 52.0, 60.0), (S.Finale, 60.0, 65.0)]
_G = {}


def make_objs():
    return [cls(s, e, []) for cls, s, e in SCHEDULE]


# ---------------------------------------------------------------- Bild
def frame_image(t, objs):
    """Ein fertiges Bild (RGB) zum Zeitpunkt t: Szene zeichnen, Kamera fahren, Schrift darüber."""
    idx = 0
    for i, o in enumerate(objs):
        if o.s <= t:
            idx = i
    sc = objs[idx]
    img = sc.frame(t)
    cam = sc.camera(t)
    if cam:
        z, cx, cy, _ = cam
        a = 1.0 / z
        img = img.transform((VW, VH), Image.AFFINE, (a, 0, cx - a * VW / 2, 0, a, cy - a * VH / 2), Image.BICUBIC)
    sc.overlay(img, t)
    return img.convert("RGB")


def compose(t):
    img = frame_image(t, _G["objs"])
    k = min(1.0, t / 0.3, (DUR - t) / 0.6)
    if k < 1:
        img = Image.fromarray((np.asarray(img, np.float32) * max(0.0, k)).astype(np.uint8))
    return np.asarray(img).tobytes()


# ---------------------------------------------------------------- Geräusche
def lowp(x, k):
    return np.convolve(x, np.ones(k) / k, mode="same")


def ding(f=1318.0, dur=0.9, gain=1.0):
    tt = np.arange(int(dur * SR)) / SR
    return gain * (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 5.5)


def boing(f0=200.0, f1=800.0, dur=0.3):
    tt = np.arange(int(dur * SR)) / SR
    f = f0 + (f1 - f0) * tt / dur
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.clip(tt / 0.01, 0, 1) * np.exp(-tt * 8)


def thump(f=80.0, dur=0.3):
    tt = np.arange(int(dur * SR)) / SR
    fr = f * np.exp(-tt * 9) + 40
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tt * 12)


def swoosh(dur=0.4):
    n = int(dur * SR)
    return lowp(np.random.randn(n), 14) * np.sin(np.pi * np.linspace(0, 1, n)) ** 2 * 4.0


def whistle(dur=0.45, f=2700.0):
    tt = np.arange(int(dur * SR)) / SR
    vib = 1 + 0.025 * np.sin(2 * np.pi * 30 * tt)
    env = np.clip(tt / 0.02, 0, 1) * np.clip((dur - tt) / 0.05, 0, 1)
    return np.sin(2 * np.pi * np.cumsum(f * vib) / SR) * env * 0.5


def cheer(dur=2.0):
    n = int(dur * SR)
    x = hp(lowp(np.random.randn(n), 5), 2)
    i = np.arange(n)
    env = np.clip(i / (0.25 * SR), 0, 1) * np.clip((n - i) / (0.6 * SR), 0, 1)
    return x * env * 2.0


def creak(dur=1.0):
    tt = np.arange(int(dur * SR)) / SR
    f = 200 + 40 * np.sin(2 * np.pi * 4 * tt)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 1.5) * 0.4


def ring(f, dur=1.0):
    tt = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * 2.01 * f * tt)) * np.exp(-tt * 4)


def chord(dur=2.6):
    tt = np.arange(int(dur * SR)) / SR
    return sum(np.sin(2 * np.pi * f * tt) for f in (523.25, 659.25, 783.99, 1046.5)) * np.exp(-tt * 1.1) * 0.25


def pop_click(dur=0.05, decay=60.0):
    return nz(dur, decay, 1)


def tick(dur=0.05):
    return nz(dur, 150.0, 1) * 0.6


def thunder(seed=1, dur=3.0):
    rng = np.random.RandomState(seed)
    n = int(dur * SR)
    tt = np.arange(n) / SR
    rum = lowp(rng.randn(n), 240) * np.exp(-tt * 1.3) * 12
    crack = hp(rng.randn(int(0.2 * SR)), 2) * np.exp(-np.arange(int(0.2 * SR)) / SR * 14) * 1.2
    rum[:len(crack)] += crack
    return rum


def rain_bed(out, t0, t1, gain):
    m = int((t1 - t0) * SR)
    x = hp(np.random.randn(m), 3) * 0.25
    i = np.arange(m)
    e = np.clip(i / (0.4 * SR), 0, 1) * np.clip((m - i) / (0.4 * SR), 0, 1)
    add(out, x * e, t0, gain)


def sfx(out):
    def A(x, t, g):
        add(out, x, t, g)

    # Stadion: Regen, Donner, Schild landet, +1 FOLLOWER
    rain_bed(out, 0.0, 8.0, 0.12)
    A(thunder(1), 0.6, 0.45)
    A(swoosh(0.5), 0.8, 0.35)
    A(thump(70, 0.3), 1.5, 0.7)
    A(ding(1318), 3.4, 0.35)
    A(boing(400, 1200, 0.2), 3.4, 0.25)
    A(ding(1568), 5.4, 0.4)
    A(thunder(2), 5.7, 0.4)
    # Verein: Logo springt, Jubel, Konfetti, Schiedsrichterpfiff
    A(boing(200, 900, 0.35), 8.2, 0.5)
    A(thump(60, 0.4), 8.6, 0.6)
    A(cheer(2.8), 8.4, 0.22)
    for tt in (9.0, 9.15, 9.3, 9.5, 9.7, 10.0):
        A(pop_click(0.05, 60), tt, 0.4)
    A(cheer(3.0), 9.0, 0.3)
    A(ding(1047), 10.2, 0.35)
    A(whistle(0.45), 12.4, 0.5)
    A(whistle(0.45), 12.95, 0.5)
    # Mitglieder: jeder hüpft herein
    A(boing(180, 620, 0.22), 16.4, 0.4)
    A(ding(880), 16.7, 0.3)
    A(boing(200, 700, 0.22), 20.0, 0.4)
    A(ding(988), 20.3, 0.3)
    A(boing(220, 760, 0.22), 24.0, 0.4)
    A(cheer(1.6), 24.1, 0.25)
    A(ding(1175), 24.3, 0.3)
    # Spieltag: Seil knarrt, Anpfiff, Zeilen klingen, Ball rollt
    A(creak(1.0), 28.0, 0.5)
    A(whistle(0.5), 28.4, 0.5)
    A(ding(1175), 28.9, 0.35)
    A(ding(1319), 29.7, 0.35)
    A(ding(1568), 30.5, 0.35)
    A(thump(90, 0.2), 31.2, 0.6)
    for k in range(10):
        A(tick(0.05), 31.2 + k * 0.1, 0.25)
    # Profil: Finger drückt, Ticket fliegen
    A(boing(300, 600, 0.2), 36.2, 0.35)
    A(swoosh(1.4), 37.0, 0.3)
    A(sine(1200, 0.08, 40), 38.6, 0.5)
    A(ding(1760), 38.8, 0.4)
    A(swoosh(0.5), 39.5, 0.35)
    for j in range(3):
        A(boing(600, 1400, 0.1), 39.6 + 0.12 * j, 0.22)
    A(ding(1047), 40.5, 0.35)
    A(ding(1319), 41.0, 0.35)
    # Kasse: Regen, Donner, Kasse landet, Münzen, Ka-Ching
    rain_bed(out, 44.0, 52.0, 0.2)
    A(thunder(3), 44.8, 0.5)
    A(ding(880), 44.5, 0.3)
    A(ding(1047), 44.7, 0.3)
    A(swoosh(0.4), 45.8, 0.3)
    A(thump(60, 0.6), 46.4, 0.9)
    for j in range(8):
        A(sine(2600 + 200 * j, 0.3, 14), 47.0 + 0.1 * j, 0.16)
    A(ring(2093, 0.8), 48.0, 0.35)
    A(ring(2637, 0.9), 48.12, 0.3)
    # Entscheidung: Karten klappen auf, Frage, Stern
    for t0 in (52.8, 53.8, 54.8):
        A(swoosh(0.18), t0, 0.35)
    A(ding(1319), 56.0, 0.4)
    A(ding(1568), 56.2, 0.3)
    for j, f in enumerate((2093, 2637, 3136)):
        A(sine(f, 0.15, 25), 57.5 + 0.07 * j, 0.2)
    # Finale: Jubel, Konfetti, Logo, Abschlusston
    for tt in (60.0, 60.1, 60.2, 60.35, 60.5):
        A(pop_click(0.05, 60), tt, 0.4)
    A(cheer(3.8), 60.5, 0.35)
    A(boing(200, 900, 0.35), 60.5, 0.45)
    A(ding(1047), 61.8, 0.4)
    A(ding(1319), 62.9, 0.4)
    A(whistle(0.6), 63.4, 0.5)
    A(chord(), 63.5, 1.0)


def build_audio(path):
    n = int(SR * (DUR + 0.6))
    out = np.zeros(n)
    sfx(out)
    happy(out, 0.4, 63.4, bpm=122, vol=0.1, drums=True)
    out *= 1.25
    t = np.arange(n) / SR
    out *= np.clip((DUR + 0.5 - t) / 0.5, 0, 1)
    out = np.tanh(out * 1.1) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def main():
    random.seed(12)
    np.random.seed(12)
    _G["objs"] = make_objs()
    wav = "_tmp_bunes_audio.wav"
    build_audio(wav)
    out = os.environ.get("OUT", "fcbunes_9x16.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", "30",
           "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with mp.get_context("fork").Pool(4) as pool:
        for buf in pool.imap(compose, [i / 30 for i in range(int(DUR * 30))], chunksize=4):
            p.stdin.write(buf)
    p.stdin.close()
    p.wait()
    os.remove(wav)
    print("Fertig:", out, flush=True)


if __name__ == "__main__":
    main()
