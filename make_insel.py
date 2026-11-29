#!/usr/bin/env python3
"""2D-Cartoon "100 Tage auf einer einsamen Insel" (16:9 + 9:16-Version).

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx PIPER_SPEED=1.0 python3 make_insel.py
    -> insel_16x9.mp4 (YouTube) und insel_9x16.mp4 (TikTok)
Eigene Stimme: stimme_insel/01.m4a ... (eine Datei pro gesprochener Zeile).
"""
import os
import random
import wave

import numpy as np

import toon_engine as te
import toon_insel_scenes as a
import toon_insel_scenes2 as b
from make_arche import calm, hat, kick, note
from px_audio import SR, add, make_voices, norm, resample, reverb, timeline

LINES = [
    ("hook", "Ich war hundert Tage auf einer einsamen Insel.", "ich"),
    ("hook", "Aber mit dieser Insel stimmte etwas nicht.", "ich"),
    ("tag1", "Tag eins. Mein Boot ist gesunken. Gerettet habe ich nur mich und eine Banane.", "ich"),
    ("tag7", "Am Tag sieben hatte ich eine Hütte gebaut. Und Feuer gemacht. Fast.", "ich"),
    ("tag20", "Am Tag zwanzig fand ich einen Freund. Eine Krabbe. Ich nannte ihn Klaus.", "ich"),
    ("tag35", "Am Tag fünfunddreißig passierte etwas Seltsames. Über Nacht war der Leuchtturm auf die andere Seite gewandert.", "ich"),
    ("tag50", "Am Tag fünfzig baute ich ein Floß. Es hielt genau drei Minuten.", "ich"),
    ("tag77", "Am Tag siebenundsiebzig kam ein riesiger Sturm. Und die ganze Insel hat gebrummt.", "ich"),
    ("tag99", "Am Tag neunundneunzig schickte ich eine Flaschenpost. Hilfe, holt mich hier raus!", "ich"),
    ("tag100", "Und am Tag hundert machte die Insel die Augen auf.", "ich"),
    ("tag100", "Na endlich bist du wach! Wo soll's denn hingehen?", "kroete"),
    ("tag100", "Ich hatte hundert Tage auf einer Riesenschildkröte gewohnt!", "ich"),
    ("heim", "Also bin ich auf ihr nach Hause geritten. Mit Klaus natürlich.", "ich"),
    ("heim", "", None),
    ("zuhause", "Ich war hundert Tage weg. Und was sagt meine Mutter?", "ich"),
    ("zuhause", "Du bist zu spät zum Abendessen!", "mama"),
    ("outro", "Was würdest du auf eine einsame Insel mitnehmen? Nur eine Sache! Schreib's in die Kommentare!", "ich"),
]
CARD = {"heim": 2.4}
SCENES = dict(hook=a.Hook, tag1=a.Tag1, tag7=a.Tag7, tag20=a.Tag20, tag35=a.Tag35, tag50=a.Tag50,
              tag77=b.Tag77, tag99=b.Tag99, tag100=b.Tag100, heim=b.Heim, zuhause=b.Zuhause, outro=b.Outro)
te.SUB_COL.update({"kroete": (170, 240, 160), "mama": (255, 196, 224)})


def fx_ich(x, own):
    return norm(reverb(x if own else resample(x, 1.06), 0.2), 0.9)


def fx_kroete(x, own):
    y = x if own else resample(x, 0.78)
    return norm(reverb(y + 0.3 * np.roll(y, 900), 0.5), 0.9)


def fx_mama(x, own):
    return norm(reverb(x if own else resample(x, 1.3), 0.2), 0.9)


FX = dict(ich=fx_ich, kroete=fx_kroete, mama=fx_mama)


# ---------------------------------------------------------------- Musik (eigene Komposition)
def steel(f, dur=0.6):
    t = np.arange(int(dur * SR)) / SR
    return ((np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) * np.exp(-4 * t)
             + 0.3 * np.sin(2 * np.pi * 3.95 * f * t) * np.exp(-8 * t)) * np.exp(-5 * t) * (1 - np.exp(-t * 200)))


TROP = {"C": [60, 64, 67], "F": [53, 57, 60], "G": [55, 59, 62], "Am": [57, 60, 64]}


def calypso(out, t0, t1, bpm=112, vol=0.1, drums=True):
    step, t, i = 30 / bpm, t0, 0
    prog = ("C", "F", "G", "C")
    mel = (72, 76, 79, 76, 77, 74, 76, 72)
    while t < t1:
        ch = TROP[prog[(i // 8) % 4]]
        pos = i % 8
        if pos in (0, 3, 4, 6):
            add(out, steel(note(ch[(0, 2, 1, 2)[(0, 3, 4, 6).index(pos)]] + 12)), t, vol)
        if pos == 0:
            add(out, steel(note(mel[(i // 8) % 8]), 0.9), t, vol * 0.8)
        if pos in (0, 4):
            add(out, steel(note(ch[0] - 12 + (7 if pos == 4 else 0)), 0.5) * 0.9, t, vol * 1.2)
        if drums:
            add(out, hat(), t, vol * 0.35)
            if pos in (0, 3, 6):
                add(out, steel(2400, 0.05) * 0.4, t, vol * 0.5)
            if pos == 0:
                add(out, kick(), t, vol * 1.2)
        t += step
        i += 1


def mystery(out, t0, t1):
    n = int((t1 - t0) * SR)
    tt = np.arange(n) / SR
    env = np.clip(tt / 1.0, 0, 1) * np.clip((t1 - t0 - tt) / 1.0, 0, 1)
    add(out, (np.sin(2 * np.pi * 110 * tt) + 0.7 * np.sin(2 * np.pi * 130.8 * tt) + 0.4 * np.sin(2 * np.pi * 155.6 * tt))
        * env, t0, 0.035)
    k = t0 + 0.5
    for m in (76, 72, 75, 71, 74):
        if k > t1:
            break
        add(out, steel(note(m), 1.2), k, 0.05)
        k += 1.1


def wonder(out, t0, t1):
    k = t0
    for ch in ((60, 64, 67), (64, 67, 71), (65, 69, 72), (67, 71, 74), (72, 76, 79)):
        if k > t1:
            break
        for m in ch:
            add(out, steel(note(m), 1.6) * 0.8, k, 0.06)
            add(out, steel(note(m + 12), 1.2) * 0.4, k + 0.05, 0.05)
        k += 1.0


def music(segs, objs, dur):
    mus = np.zeros(int(SR * dur) + SR)
    st = {type(o).__name__: o for o in objs}
    mystery(mus, 0.0, st["Tag1"].s)
    calypso(mus, st["Tag1"].s, st["Tag35"].s)
    mystery(mus, st["Tag35"].s, st["Tag50"].s)
    calm(mus, st["Tag99"].s, st["Tag100"].s)
    wonder(mus, st["Tag100"].s + 1.5, st["Heim"].s)
    calypso(mus, st["Heim"].s, st["Zuhause"].s, bpm=124, vol=0.12)
    calypso(mus, st["Zuhause"].s, dur - 0.4, bpm=112, vol=0.08, drums=False)
    duck = np.ones(len(mus))
    for sg in segs:
        if sg["text"]:
            duck[int(sg["s"] * SR):int((sg["e"] + 0.2) * SR)] = 0.55
    return mus * np.convolve(duck, np.ones(4000) / 4000, mode="same")


def build_audio(segs, objs, voices, dur, path):
    n = int(SR * dur)
    out = np.zeros(n)
    t = np.arange(n) / SR
    out += np.convolve(np.random.randn(n), np.ones(60) / 60, mode="same") * 1.6 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.12 * t))
    for o in objs:
        o.cues(out)
    out += music(segs, objs, dur)[:n]
    out *= 0.7
    for sg, v in zip(segs, voices):
        if v is not None:
            add(out, v, sg["s"], 1.0)
    out *= np.clip((dur - t) / 0.6, 0, 1)
    out = np.tanh(out * 1.1) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def plan(voices):
    return timeline(LINES, voices, SCENES, card_dur=CARD, gaps={"heim": 0.4}, tail=0.8)


def main():
    random.seed(5)
    np.random.seed(5)
    voices = make_voices(LINES, FX, "_tmp_insel", own_dir="stimme_insel")
    segs, objs, dur = plan(voices)
    print(f"Länge: {dur:.1f} s", flush=True)
    wav = "_tmp_insel_audio.wav"
    build_audio(segs, objs, voices, dur, wav)
    te.render_video(segs, objs, dur, wav, "insel_16x9.mp4")
    te.make_vertical("insel_16x9.mp4", "insel_9x16.mp4")
    os.remove(wav)
    print("Fertig: insel_16x9.mp4, insel_9x16.mp4", flush=True)


if __name__ == "__main__":
    main()
