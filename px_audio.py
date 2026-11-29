#!/usr/bin/env python3
"""Pixel-2D-Engine, Teil 2: Sound-Effekte, Stimmen, Zeitplan und Video-Export."""
import os
import random
import shutil
import subprocess
import wave

import numpy as np

import make_story as ms
from make_story2 import add, resample, reverb  # noqa: F401  (add/resample/reverb werden weitergereicht)
import px_engine as pe

SR = 44100
NO_VOICE = {"sfx"}


# ---------------------------------------------------------------- Klang-Bausteine
def sqw(f, dur, duty=0.5, decay=0.0):
    t = np.arange(int(dur * SR)) / SR
    return np.where((t * f) % 1 < duty, 1.0, -1.0) * np.exp(-t * decay)


def sine(f, dur, decay=0.0):
    t = np.arange(int(dur * SR)) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t * decay)


def nz(dur, decay=0.0, smooth=1):
    n = int(dur * SR)
    x = np.random.randn(n)
    if smooth > 1:
        x = np.convolve(x, np.ones(smooth) / smooth, mode="same")
    return x * np.exp(-np.arange(n) / SR * decay)


def hp(x, k=6):
    return x - np.convolve(x, np.ones(k) / k, mode="same")


def crush(x, hold=3, levels=24):
    y = np.repeat(x[::hold], hold)[:len(x)]
    m = max(1e-6, np.abs(y).max())
    return np.round(y / m * levels) / levels * m


def norm(x, peak=0.85):
    return x / max(1e-6, np.abs(x).max()) * peak


def horn(at, out, gain=0.5):
    """Die Clown-Hupe: zwei schräge Rechteck-Töne."""
    add(out, sqw(392, 0.22, 0.35, 3), at, gain * 0.5)
    add(out, sqw(415, 0.22, 0.35, 3), at, gain * 0.4)
    add(out, sqw(349, 0.3, 0.35, 3), at + 0.25, gain * 0.5)
    add(out, sqw(370, 0.3, 0.35, 3), at + 0.25, gain * 0.4)


def heartbeat(out, t0, t1, bpm0=70, bpm1=130, gain=0.6):
    bt = t0
    while bt < t1:
        add(out, sine(50, 0.12, 30), bt, gain)
        add(out, sine(50, 0.12, 30), bt + 0.15, gain * 0.7)
        bt += 60 / (bpm0 + (bpm1 - bpm0) * (bt - t0) / max(0.1, t1 - t0))


def steps(out, t0, t1, every, gain=0.35):
    k = t0
    while k < t1:
        add(out, nz(0.06, 60, 3), k, gain)
        k += every


def sting(out, at, gain=0.6):
    add(out, sqw(55, 1.2, 0.5, 2.5), at, gain * 0.5)
    add(out, sqw(58.3, 1.2, 0.5, 2.5), at, gain * 0.45)
    add(out, sqw(233, 0.8, 0.25, 3), at, gain * 0.25)
    add(out, nz(0.7, 5), at, gain * 0.7)


# ---------------------------------------------------------------- Stimmen
def _load_any(path, tmp):
    out = os.path.join(tmp, "own_" + os.path.basename(path) + ".wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(SR), out], check=True)
    return ms.load_wav(out)


def make_voices(lines, fx, tmp, own_dir=None, spoken=None):
    os.makedirs(tmp, exist_ok=True)
    ok, out, nr = None, [], 0
    for i, (scene, text, who) in enumerate(lines):
        if not text or who in NO_VOICE:
            out.append(None)
            continue
        nr += 1
        own = None
        if own_dir:
            for ext in (".wav", ".m4a", ".mp3", ".ogg", ".opus", ".aac", ".webm", ".mp4"):
                if os.path.exists(f"{own_dir}/{nr:02d}{ext}"):
                    own = f"{own_dir}/{nr:02d}{ext}"
                    break
        if own:
            out.append(fx[who](_load_any(own, tmp), True))
            continue
        if ok is None:
            ok = ms.tts_piper("Test", f"{tmp}/t.wav")
        if not ok:
            out.append(None)
            continue
        p = f"{tmp}/{i:02d}.wav"
        ms.tts_piper((spoken or {}).get(text, text), p)
        out.append(fx[who](ms.load_wav(p), False))
    shutil.rmtree(tmp, ignore_errors=True)
    return out


# ---------------------------------------------------------------- Zeitplan
def timeline(lines, voices, scene_map, card_dur=None, gaps=None, leads=None, tail=1.2):
    card_dur = card_dur or {"titel": 2.6, "folgt": 3.4}
    gaps, leads = gaps or {}, leads or {}
    segs, t, prev = [], 0.0, None
    for (scene, text, who), v in zip(lines, voices):
        if not text:
            d = card_dur.get(scene, 2.0)
        elif v is not None:
            d = len(v) / SR - 0.5
        else:
            d = max(1.3, len(text) / 14)
        if prev is not None and scene != prev and text:
            t += gaps.get(scene, 0.6)
        segs.append(dict(scene=scene, s=t, e=t + d, text=text, who=who))
        t += d + (0.3 if text else 0.0)
        prev = scene
    dur = t + tail
    groups = []
    for sg in segs:
        if not groups or groups[-1][0] != sg["scene"]:
            groups.append([sg["scene"], sg["s"], [], bool(sg["text"])])
        groups[-1][2].append((sg["s"], sg["e"]))
    objs = []
    for i, (n, s, sg, has_text) in enumerate(groups):
        start = 0.0 if i == 0 else (s - leads.get(n, 0.45) if has_text else s)
        end = groups[i + 1][1] - (leads.get(groups[i + 1][0], 0.45) if groups[i + 1][3] else 0) \
            if i + 1 < len(groups) else dur
        spec = scene_map[n]
        cls, kw = (spec, {}) if not isinstance(spec, tuple) else spec
        objs.append(cls(start, end, sg, **kw))
    return segs, objs, dur


# ---------------------------------------------------------------- Export
def build_audio(segs, objs, voices, dur, path, ambience=None):
    n = int(SR * dur)
    out = np.zeros(n)
    if ambience:
        ambience(out, objs, dur)
    for o in objs:
        o.cues(out)
    out *= 0.55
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


def render_part(lines, scene_map, names, out_path, fx, ambience=None, top="", own_dir=None, crf=28,
                gaps=None, leads=None, seed=1, spoken=None):
    random.seed(seed)
    np.random.seed(seed)
    tmp = "_tmp_" + os.path.splitext(os.path.basename(out_path))[0]
    voices = make_voices(lines, fx, tmp, own_dir, spoken)
    segs, objs, dur = timeline(lines, voices, scene_map, gaps=gaps, leads=leads)
    wav = tmp + "_audio.wav"
    build_audio(segs, objs, voices, dur, wav, ambience)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{pe.W}x{pe.H}", "-r", str(pe.FPS), "-i", "-", "-i", wav, "-c:v", "libx264",
           "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
           "-shortest", "-movflags", "+faststart", out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(int(dur * pe.FPS)):
        p.stdin.write(pe.compose(i / pe.FPS, segs, objs, dur, names, top).tobytes())
    p.stdin.close()
    p.wait()
    os.remove(wav)
    return dur
