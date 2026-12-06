#!/usr/bin/env python3
"""Blocky-3D story "Hushvale - No Screaming" (9:16, one big caption word at a time).

Usage:
    PIPER_MODEL=/path/en-us-lessac-medium.onnx PIPER_SPEED=1.4 python3 make_hush.py
    -> hushvale_9x16.mp4 (voice + music + sound effects) and hushvale_voice_only_9x16.mp4 (voice only)
Own voice: stimme_hush/01.m4a ... (one file per spoken line).
"""
import multiprocessing as mp
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw

import blk_hush_scenes as S
from blk3d import H, W
from make_arche import calm, happy, note, pluck, tension
from px_audio import SR, add, hp, make_voices, norm, nz, resample, reverb, sine, timeline
from toon_engine import back, font

LINES = [
    ("hook", "In my town, screaming is illegal. One scream, and you pay a fine.", "mia"),
    ("hook", "", None),
    ("rule", "Even birthday parties are silent. We clap with pillows.", "mia"),
    ("me", "I'm Mia, and I have the loudest voice in town. I learned to swallow it.", "mia"),
    ("friend", "Leo was my whole world. We even had secret hand signs for 'I love you'.", "mia"),
    ("friend", "", None),
    ("crossing", "One evening Leo ran after a feather. He didn't see the train.", "mia"),
    ("silence", "", None),
    ("silence", "Everyone froze. Nobody dared to scream the warning. The law was louder than the train.", "mia"),
    ("scream", "So I broke the law.", "mia"),
    ("scream", "", None),
    ("scream", "LEO!!!", "scream"),
    ("scream", "", None),
    ("scream", "I screamed with everything I had.", "mia"),
    ("save", "", None),
    ("save", "He made it. Nobody said a word, not even the officer.", "mia"),
    ("ending", "The fine was never collected. And that night, I finally heard my own voice again.", "mia"),
    ("ending", "", None),
]
SPOKEN = {"LEO!!!": "Leo!"}
SCENES = dict(hook=S.Hook, rule=S.Rule, me=S.Me, friend=S.Friend, crossing=S.Crossing, silence=S.Silence,
              scream=S.Scream, save=S.Save, ending=S.Ending)
CARD = {"hook": 1.8, "friend": 1.8, "silence": 2.2, "scream": 0.85, "save": 2.9, "ending": 2.2}
GAPS = {n: 1.5 for n in SCENES}
LEADS = {n: 0.9 for n in SCENES}
LEADS.update(rule=2.2, me=1.2)
F_WORD = font(118, "Black")
F_SCREAM = font(230, "Black")


# ---------------------------------------------------------------- voices
def fx_mia(x, own):
    return norm(reverb(x if own else resample(x, 1.02), 0.1), 0.92)


def fx_scream(x, own):
    y = x if own else resample(x, 1.16)
    y = np.tanh(norm(y, 1.0) * 3.0)
    out = np.zeros(len(y) + int(1.6 * SR))
    for k, a in enumerate((1.0, 0.45, 0.25, 0.13)):
        s = int(k * 0.28 * SR)
        out[s:s + len(y)] += y * a
    return norm(reverb(out, 0.5), 1.0)


FX = dict(mia=fx_mia, scream=fx_scream)


# ---------------------------------------------------------------- captions
def clean(w):
    return w.strip(".,;:…'’") if w not in ("LEO!!!",) else w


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
            t1 = sg["s"] + (sg["e"] - sg["s"]) * acc / total
            if sg["who"] == "scream":
                t1 = sg["e"] + 0.9
            out.append((t0, t1, clean(w) or w, sg["who"]))
    return out


def caption(img, t, ws):
    cur = None
    for w in ws:
        if w[0] <= t < w[1] + 0.12:
            cur = w
    if cur is None:
        return
    scream = cur[3] == "scream"
    f = F_SCREAM if scream else F_WORD
    k = back(min(1.0, (t - cur[0]) / (0.18 if scream else 0.12)))
    sc = (1.6 - 0.6 * k) if scream else (1.25 - 0.25 * k)
    s = cur[2]
    d0 = ImageDraw.Draw(img)
    bb = d0.textbbox((0, 0), s, font=f, stroke_width=18 if scream else 14)
    tw, th = bb[2] - bb[0] + 24, bb[3] - bb[1] + 24
    tl = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(tl).text((12 - bb[0], 12 - bb[1]), s, font=f,
                            fill=(255, 64, 64) if scream else (255, 232, 60), stroke_width=18 if scream else 14,
                            stroke_fill=(10, 10, 14))
    sc *= min(1.0, 1020 / tw)
    if abs(sc - 1) > 0.01:
        tl = tl.resize((max(1, int(tw * sc)), max(1, int(th * sc))), Image.BICUBIC)
    jx = jy = 0
    if scream:
        rnd = random.Random(int(t * 30))
        jx, jy = rnd.uniform(-14, 14), rnd.uniform(-10, 10)
    y = 430 if scream else 1260
    img.paste(tl, (int(W / 2 - tl.width / 2 + jx), int(y - tl.height / 2 + jy)), tl)


# ---------------------------------------------------------------- compose
_G = {}


def compose(t):
    objs, ws, dur, ts = _G["objs"], _G["ws"], _G["dur"], _G["ts"]
    idx = 0
    for i, o in enumerate(objs):
        if o.s <= t:
            idx = i
    sc = objs[idx]
    img = sc.frame(t).convert("RGB")
    k = 1.0
    if idx > 0:
        k = min(k, (t - sc.s) / 0.25)
    if idx + 1 < len(objs):
        k = min(k, (sc.e - t) / 0.25)
    k = min(k, t / 0.5 + 0.2, (dur - t) / 1.2)
    a = None
    if k < 1:
        a = np.asarray(img, np.float32) * max(0.0, k)
    fl = 1.0 - (t - ts) / 0.35 if 0 <= t - ts < 0.35 else 0.0
    if fl > 0:
        a = np.asarray(img, np.float32) if a is None else a
        a = a * (1 - fl) + 255 * fl
    if a is not None:
        img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    caption(img, t, ws)
    return np.asarray(img).tobytes()


# ---------------------------------------------------------------- sound
def lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, mode="same")


def horn(dur=1.4):
    tt = np.arange(int(dur * SR)) / SR
    env = np.clip(tt / 0.05, 0, 1) * np.clip((dur - tt) / 0.15, 0, 1)
    sig = sum(np.sign(np.sin(2 * np.pi * f * tt)) * 0.3 + np.sin(2 * np.pi * f * tt) for f in (277.0, 349.0, 415.0))
    return lowpass(sig, 6) * env * 0.4


def rumble(dur, seed=1):
    rng = np.random.RandomState(seed)
    n = int(dur * SR)
    return lowpass(rng.randn(n), 90) * 8


def clacks(dur, rate=6.0):
    n = int(dur * SR)
    out = np.zeros(n)
    k = 0.0
    while k < dur:
        for d in (0.0, 0.09):
            s = int((k + d) * SR)
            c = lowpass(np.random.randn(int(0.05 * SR)), 3) * np.exp(-np.arange(int(0.05 * SR)) / SR * 70)
            out[s:s + len(c)] += c[:max(0, min(len(c), n - s))]
        k += 1.0 / rate
    return out


def chirp(f0=3200.0):
    tt = np.arange(int(0.12 * SR)) / SR
    f = f0 + 900 * np.sin(tt * 60)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 18)


def music_box(out, t0, t1, vol=0.07, prog=((60, 64, 67, 72), (57, 60, 64, 69), (53, 57, 60, 65), (55, 59, 62, 67))):
    step, t, i = 0.42, t0, 0
    while t < t1:
        ch = prog[(i // 8) % len(prog)]
        add(out, pluck(note(ch[(0, 2, 1, 3, 2, 1, 3, 2)[i % 8]] + 12), 0.9, 4.0), t, vol)
        if i % 8 == 0:
            add(out, pluck(note(ch[0] - 12), 1.6, 1.8), t, vol * 1.2)
        t += step
        i += 1


def sfx(objs, out, dur):
    st = {type(o).__name__: o for o in objs}

    def span(name):
        return st[name].s, st[name].e

    # quiet evening: soft wind + a few birds until the crossing
    s0, s1 = span("Hook")[0], span("Silence")[0]
    add(out, lowpass(np.random.randn(int((s1 - s0) * SR)), 200) * 2.5, s0, 0.25)
    for k in range(int((s1 - s0) / 2.3)):
        add(out, chirp(2800 + 300 * (k % 3)), s0 + 0.8 + k * 2.3, 0.05)
    # pillow claps at the party
    o = st["Rule"]
    tc = o.s + o.CUT * (o.e - o.s)
    k = tc
    while k < o.e:
        add(out, lowpass(np.random.randn(int(0.08 * SR)), 25) * np.exp(-np.arange(int(0.08 * SR)) / SR * 40) * 3,
            k, 0.3)
        k += 2 * np.pi / 9 / 2
    # train: far rumble growing, horn, clacks
    s, e = span("Crossing")
    add(out, rumble(e - s) * np.linspace(0.0, 0.25, int((e - s) * SR)), s, 0.5)
    s, e = span("Silence")
    n = int((e - s) * SR)
    add(out, rumble(e - s, 2) * np.linspace(0.25, 0.9, n), s, 0.5)
    add(out, clacks(e - s, 4.0) * np.linspace(0.1, 0.8, n), s, 0.4)
    add(out, horn(1.3), s + 0.4, 0.35)
    for j in range(int((e - s) / 0.5)):
        f = 1400 + 30 * j
        add(out, sine(f, 0.08, 30), s + j * max(0.12, 0.5 - j * 0.02), 0.06)
    # scream: everything drops away, then echo; train roars past right after
    o = st["Scream"]
    ts = _G["ts"]
    add(out, sine(4200, 1.6, 1.2) * 0.4, ts, 0.06)
    add(out, rumble(o.e - ts + 0.5, 3) * np.linspace(0.3, 1.0, int((o.e - ts + 0.5) * SR)), ts + 0.4, 0.55)
    add(out, horn(1.6), ts + 1.4, 0.5)
    s, e = span("Save")
    n = int(min(3.2, e - s) * SR)
    add(out, rumble(n / SR, 4) * 1.4 * np.clip((n / SR - np.arange(n) / SR) / 1.0, 0, 1), s, 0.6)
    add(out, clacks(n / SR, 9.0) * 1.5, s, 0.5)
    add(out, hp(nz(0.4, 8), 2) * 1.2, s + 0.35 * (e - s) * 0 + 0.35, 0.5)
    # morning birds
    s, e = span("Ending")
    for k in range(int((e - s) / 0.9)):
        add(out, chirp(3000 + 400 * (k % 4)), s + 0.3 + k * 0.9, 0.07)


def music(objs, segs, dur):
    st = {type(o).__name__: o for o in objs}
    mus = np.zeros(int(SR * dur) + SR)
    music_box(mus, st["Hook"].s + 0.3, st["Crossing"].s + 0.5)
    tension(mus, st["Crossing"].s + 0.5, _G["ts"] - 0.2)
    calm(mus, st["Save"].s + 2.4, st["Ending"].s)
    happy(mus, st["Ending"].s, dur - 0.6, bpm=92, vol=0.07, drums=False)
    duck = np.ones(len(mus))
    for sg in segs:
        if sg["text"]:
            duck[int(sg["s"] * SR):int((sg["e"] + 0.2) * SR)] = 0.6
    return mus * np.convolve(duck, np.ones(4000) / 4000, mode="same")


def build_audio(segs, objs, voices, dur, path, voice_only=False):
    n = int(SR * dur)
    out = np.zeros(n)
    if not voice_only:
        sfx(objs, out, dur)
        out += music(objs, segs, dur)[:n]
    out *= 0.7
    for sg, v in zip(segs, voices):
        if v is not None:
            add(out, v, sg["s"], 1.0)
    t = np.arange(n) / SR
    out *= np.clip((dur - t) / 1.2, 0, 1)
    out = np.tanh(out * 1.1) * 0.92
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def plan(voices):
    segs, objs, dur = timeline(LINES, voices, SCENES, card_dur=CARD, gaps=GAPS, leads=LEADS, tail=2.0)
    for o in objs:
        o.lines = [sg for sg in segs if o.s - 0.01 <= sg["s"] < o.e and sg["text"]]
        if hasattr(o, "setcut"):
            o.setcut()
    ts = next(sg["s"] for sg in segs if sg["who"] == "scream")
    return segs, objs, dur, ts


def main():
    random.seed(21)
    np.random.seed(21)
    voices = make_voices(LINES, FX, "_tmp_hush", own_dir="stimme_hush", spoken=SPOKEN)
    segs, objs, dur, ts = plan(voices)
    _G.update(objs=objs, ws=words(segs), dur=dur, ts=ts)
    print(f"Length: {dur:.1f} s", flush=True)
    for o in objs:
        print(f"  {type(o).__name__:10s} {o.s:6.2f} - {o.e:6.2f}", flush=True)
    wav, wav_v = "_tmp_hush_audio.wav", "_tmp_hush_voice.wav"
    build_audio(segs, objs, voices, dur, wav)
    build_audio(segs, objs, voices, dur, wav_v, voice_only=True)
    out = os.environ.get("OUT", "hushvale_9x16.mp4")
    out_v = os.environ.get("OUT_VOICE", "hushvale_voice_only_9x16.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30",
           "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with mp.get_context("fork").Pool(4) as pool:
        for buf in pool.imap(compose, [i / 30 for i in range(int(dur * 30))], chunksize=4):
            p.stdin.write(buf)
    p.stdin.close()
    p.wait()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-i", wav_v, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "volume=2.0dB", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", out_v], check=True)
    os.remove(wav)
    os.remove(wav_v)
    print("Done:", out, out_v, flush=True)


if __name__ == "__main__":
    main()
