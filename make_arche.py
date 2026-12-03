#!/usr/bin/env python3
"""2D-Cartoon "Ich habe eine Arche gebaut – in 10 Tagen kommt ein Tsunami" (16:9 + 9:16-Version).

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx PIPER_SPEED=1.0 python3 make_arche.py
    -> arche_16x9.mp4 (YouTube) und arche_9x16.mp4 (TikTok)
Eigene Stimme: stimme_arche/01.m4a ... (eine Datei pro gesprochener Zeile).
"""
import random
import wave

import numpy as np

import toon_engine as te
import toon_scenes as s1
import toon_scenes2 as s2
from px_audio import SR, add, hp, make_voices, norm, nz, resample, reverb, sine, sqw, timeline

LINES = [
    ("hook", "In zehn Tagen kommt ein Tsunami.", "ich"),
    ("hook", "Also habe ich eine Arche gebaut.", "ich"),
    ("tag10", "Tag zehn. Ich hatte einen Hammer, ein paar alte Bretter und eine Badewanne.", "ich"),
    ("tag10", "Eine Arche? Hier gibt's doch gar kein Meer!", "nachbar"),
    ("tag10", "Alle haben mich ausgelacht.", "ich"),
    ("bauen", "Also habe ich gebaut. Jeden Tag, von morgens bis nachts.", "ich"),
    ("bauen", "", None),
    ("tiere", "Dann brauchte ich Tiere. Von jeder Sorte zwei.", "ich"),
    ("tiere", "Zwei Katzen, zwei Hunde, zwei Hühner und zwei Hamster auf einem Skateboard.", "ich"),
    ("tiere", "", None),
    ("freunde", "Meine Freunde kamen auch. Sogar der ganze FC Hausbuch.", "ich"),
    ("freunde", "Und zwei Kühlschränke voller Pizza. Man weiß ja nie.", "ich"),
    ("warnung", "Achtung! Tsunami-Warnung! Bringen Sie sich sofort in Sicherheit!", "tv"),
    ("warnung", "Plötzlich wollten alle mit. Sogar der Nachbar.", "ich"),
    ("warnung", "Äh, ist da vielleicht noch ein Platz frei?", "nachbar"),
    ("warnung", "Klar. Steig ein!", "ich"),
    ("warnung", "", None),
    ("welle", "Und dann kam die Welle.", "ich"),
    ("welle", "", None),
    ("surfen", "Wir sind quer durch die ganze Stadt gesurft!", "ich"),
    ("surfen", "", None),
    ("ende", "Als die Welle vorbei war, trieben wir ganz ruhig in den Sonnenuntergang. Alle waren gerettet.", "ich"),
    ("ende", "Vierzig Leute, zehn Tiere und null Pizza.", "ich"),
    ("turm", "Am nächsten Morgen war das Wasser weg. Nur ein Problem hatten wir noch.", "ich"),
    ("turm", "Wie kommen wir hier wieder runter?", "ich"),
    ("outro", "Was hättest du auf die Arche mitgenommen? Schreib's in die Kommentare!", "ich"),
]
SPOKEN = {"Meine Freunde kamen auch. Sogar der ganze FC Hausbuch.":
          "Meine Freunde kamen auch. Sogar der ganze F C Hausbuch."}
CARD = {"bauen": 3.5, "tiere": 3.0, "warnung": 1.6, "welle": 2.6, "surfen": 2.2}
SCENES = dict(hook=s1.Hook, tag10=s1.Tag10, bauen=s1.Bauen, tiere=s1.Tiere, freunde=s1.Freunde,
              warnung=s1.Warnung, welle=s2.Welle, surfen=s2.Surfen, ende=s2.Ende, turm=s2.Turm, outro=s2.Outro)
te.SUB_COL.update({"nachbar": (190, 240, 170), "tv": (255, 196, 196)})


# ---------------------------------------------------------------- Stimmen
def fx_ich(x, own):
    return norm(reverb(x if own else resample(x, 1.06), 0.2), 0.9)


def fx_nachbar(x, own):
    y = x if own else resample(x, 0.86)
    y = y * (1 + 0.12 * np.sin(2 * np.pi * 5 * np.arange(len(y)) / SR))
    return norm(reverb(y, 0.25), 0.9)


def fx_tv(x, own):
    y = hp(x if own else resample(x, 1.02), 8)
    y = np.convolve(y, np.ones(3) / 3, mode="same")
    return norm(reverb(y, 0.3), 0.85)


FX = dict(ich=fx_ich, nachbar=fx_nachbar, tv=fx_tv)


# ---------------------------------------------------------------- Musik (eigene Komposition)
def note(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def pluck(f, dur=0.45, decay=6.0):
    t = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) * np.exp(-t * 3)
            + 0.25 * np.sin(6 * np.pi * f * t) * np.exp(-t * 6)) * np.exp(-t * decay)


def kick():
    t = np.arange(int(0.3 * SR)) / SR
    f = 120 * np.exp(-t * 25) + 42
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 10)


def snare():
    t = np.arange(int(0.2 * SR)) / SR
    return np.random.randn(len(t)) * np.exp(-t * 20) * 0.6 + np.sin(2 * np.pi * 180 * t) * np.exp(-t * 25) * 0.5


def hat():
    return hp(nz(0.05, 60)) * 0.8


CH = {"C": [60, 64, 67], "G": [55, 59, 62], "Am": [57, 60, 64], "F": [53, 57, 60]}


def happy(out, t0, t1, bpm=104, vol=0.12, drums=True, prog=("C", "G", "Am", "F")):
    step, t, i = 30 / bpm, t0, 0
    while t < t1:
        ch = CH[prog[(i // 8) % 4]]
        add(out, pluck(note(ch[(0, 1, 2, 1)[i % 4]] + 12)), t, vol)
        if i % 8 == 0:
            add(out, pluck(note(ch[0] - 12), 1.2, 2.5), t, vol * 1.4)
        if drums:
            if i % 4 == 0:
                add(out, kick(), t, vol * 1.6)
            if i % 4 == 2:
                add(out, snare(), t, vol * 0.7)
            add(out, hat(), t, vol * 0.3)
        t += step
        i += 1


def tension(out, t0, t1):
    n = int((t1 - t0) * SR)
    tt = np.arange(n) / SR
    add(out, (np.sin(2 * np.pi * 55 * tt) + 0.6 * np.sin(2 * np.pi * 58.3 * tt)) * np.clip(tt / 1.5, 0, 1), t0, 0.12)
    k, gap = t0, 0.9
    while k < t1:
        add(out, sine(65, 0.6, 5), k, 0.5)
        k += gap
        gap = max(0.3, gap * 0.9)


def epic(out, t0, t1, bpm=140):
    step, t, i = 30 / bpm, t0, 0
    prog = ("Am", "F", "C", "G")
    while t < t1:
        ch = CH[prog[(i // 8) % 4]]
        if i % 2 == 0:
            for m in (ch[0] - 12, ch[0] - 5, ch[0]):
                add(out, sqw(note(m), step * 2, 0.4, 3), t, 0.035)
        if i % 4 == 0:
            add(out, kick(), t, 0.25)
        if i % 4 == 2:
            add(out, snare(), t, 0.2)
        add(out, hat(), t, 0.05)
        t += step
        i += 1


def calm(out, t0, t1):
    t = t0
    for ch in ("C", "Am", "F", "G") * 4:
        if t >= t1:
            break
        dur = min(2.6, t1 - t)
        tt = np.arange(int(dur * SR)) / SR
        env = np.clip(tt / 0.8, 0, 1) * np.clip((dur - tt) / 0.8, 0, 1)
        for m in CH[ch]:
            add(out, (np.sin(2 * np.pi * note(m) * tt) + np.sin(2 * np.pi * note(m) * 1.003 * tt)) * env, t, 0.03)
        t += 2.4


def music(segs, objs, dur):
    mus = np.zeros(int(SR * dur) + SR)
    st = {type(o).__name__: o for o in objs}
    happy(mus, st["Hook"].segs[1][0], st["Warnung"].s)
    tension(mus, st["Warnung"].s, st["Welle"].s)
    epic(mus, st["Welle"].s, st["Ende"].s)
    calm(mus, st["Ende"].s, st["Turm"].s)
    happy(mus, st["Turm"].s, dur - 0.5, bpm=116, vol=0.09, drums=False)
    duck = np.ones(len(mus))
    for sg in segs:
        if sg["text"]:
            a, b = int(sg["s"] * SR), int((sg["e"] + 0.2) * SR)
            duck[a:b] = 0.55
    duck = np.convolve(duck, np.ones(4000) / 4000, mode="same")
    return mus * duck


def build_audio(segs, objs, voices, dur, path):
    n = int(SR * dur)
    out = np.zeros(n)
    for o in objs:
        o.cues(out)
    out += music(segs, objs, dur)[:n]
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
    return timeline(LINES, voices, SCENES, card_dur=CARD, gaps={"surfen": 0.2, "welle": 0.4},
                    leads={"surfen": 0.1}, tail=0.8)


def main():
    random.seed(4)
    np.random.seed(4)
    voices = make_voices(LINES, FX, "_tmp_arche", own_dir="stimme_arche", spoken=SPOKEN)
    segs, objs, dur = plan(voices)
    print(f"Länge: {dur:.1f} s", flush=True)
    wav = "_tmp_arche_audio.wav"
    build_audio(segs, objs, voices, dur, wav)
    te.render_video(segs, objs, dur, wav, "arche_16x9.mp4")
    te.make_vertical("arche_16x9.mp4", "arche_9x16.mp4")
    import os
    os.remove(wav)
    print("Fertig: arche_16x9.mp4, arche_9x16.mp4", flush=True)


if __name__ == "__main__":
    main()
