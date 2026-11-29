#!/usr/bin/env python3
"""2D-Cartoon "Die Zeit-Waschmaschine" (16:9 + 9:16-Version).

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx PIPER_SPEED=1.0 python3 make_zeit.py
    -> zeit_16x9.mp4 (YouTube) und zeit_9x16.mp4 (TikTok)
Eigene Stimme: stimme_zeit/01.m4a ... (eine Datei pro gesprochener Zeile).
"""
import os
import random
import wave

import numpy as np

import toon_engine as te
import toon_zeit_scenes as a
import toon_zeit_scenes2 as b
from make_arche import calm, epic, happy, note
from px_audio import SR, add, make_voices, norm, resample, reverb, sqw, timeline

LINES = [
    ("hook", "Ich habe eine Zeitmaschine gebaut.", "ich"),
    ("hook", "Aus einer Waschmaschine.", "ich"),
    ("garage", "Morgen schreiben wir einen Mathetest. Und ich habe nichts gelernt.", "ich"),
    ("garage", "Also wollte ich in die Zukunft reisen und mir die Lösungen holen.", "ich"),
    ("reise1", "", None),
    ("dino", "Erster Versuch: falsche Richtung. 65 Millionen Jahre zurück.", "ich"),
    ("dino", "", None),
    ("reise2", "", None),
    ("ritter", "Zweiter Versuch: Mittelalter. Die Ritter hielten mich für einen Zauberer.", "ich"),
    ("ritter", "Ergreift den Zauberer!", "koenig"),
    ("ritter", "", None),
    ("reise3", "", None),
    ("zukunft", "Dritter Versuch: das Jahr 3000. Fliegende Autos, Roboter und ein alter Mann im roten Hoodie.", "ich"),
    ("zukunft", "Das war ich. Nur in alt.", "ich"),
    ("altich", "Ich weiß, warum du hier bist. Die Lösungen bekommst du nicht.", "alt"),
    ("altich", "Aber ein Tipp: Aufgabe 3 ist 42.", "alt"),
    ("reise4", "", None),
    ("schaum", "Zurück in der Garage ist die Waschmaschine explodiert. Überall Schaum.", "ich"),
    ("test", "Beim Mathetest dann: Aufgabe 3. 42. Richtig!", "ich"),
    ("test", "Alle anderen Aufgaben: falsch. Note: 4 minus.", "ich"),
    ("outro", "In welche Zeit würdest du reisen? Schreib's in die Kommentare!", "ich"),
]
SPOKEN = {
    "Erster Versuch: falsche Richtung. 65 Millionen Jahre zurück.":
        "Erster Versuch: falsche Richtung. Fünfundsechzig Millionen Jahre zurück.",
    "Dritter Versuch: das Jahr 3000. Fliegende Autos, Roboter und ein alter Mann im roten Hoodie.":
        "Dritter Versuch: das Jahr dreitausend. Fliegende Autos, Roboter und ein alter Mann im roten Hoodie.",
    "Aber ein Tipp: Aufgabe 3 ist 42.": "Aber ein Tipp: Aufgabe drei ist zweiundvierzig.",
    "Beim Mathetest dann: Aufgabe 3. 42. Richtig!": "Beim Mathetest dann: Aufgabe drei. Zweiundvierzig. Richtig!",
    "Alle anderen Aufgaben: falsch. Note: 4 minus.": "Alle anderen Aufgaben: falsch. Note: vier minus.",
}
CARD = {"reise1": 2.2, "reise2": 2.0, "reise3": 2.0, "reise4": 2.0, "dino": 2.8, "ritter": 1.8}
SCENES = dict(hook=a.Hook, garage=a.Garage, reise1=a.Reise1, dino=a.Dino, reise2=a.Reise2, ritter=a.Ritter,
              reise3=a.Reise3, zukunft=b.Zukunft, altich=b.AltIch, reise4=a.Reise4, schaum=b.Schaum, test=b.Test,
              outro=b.Outro)
te.SUB_COL.update({"koenig": (255, 220, 140), "alt": (210, 214, 255)})


def fx_ich(x, own):
    return norm(reverb(x if own else resample(x, 1.06), 0.2), 0.9)


def fx_koenig(x, own):
    return norm(reverb(x if own else resample(x, 0.85), 0.9), 0.95)


def fx_alt(x, own):
    y = x if own else resample(x, 0.82)
    y = y * (1 + 0.15 * np.sin(2 * np.pi * 6 * np.arange(len(y)) / SR))
    return norm(reverb(y, 0.4), 0.9)


FX = dict(ich=fx_ich, koenig=fx_koenig, alt=fx_alt)


def synth(out, t0, t1, bpm=120):
    """Zukunfts-Arpeggio (Rechteckwellen)."""
    step, t, i = 15 / bpm, t0, 0
    prog = ((57, 60, 64, 69), (53, 57, 60, 65), (48, 52, 55, 60), (55, 59, 62, 67))
    while t < t1:
        ch = prog[(i // 16) % 4]
        add(out, sqw(note(ch[i % 4] + 12), step * 1.5, 0.25, 8), t, 0.03)
        if i % 8 == 0:
            add(out, sqw(note(ch[0] - 12), step * 6, 0.5, 2), t, 0.04)
        t += step
        i += 1


def music(segs, objs, dur):
    mus = np.zeros(int(SR * dur) + SR)
    st = {type(o).__name__: o for o in objs}
    happy(mus, st["Hook"].segs[1][0], st["Reise1"].s)
    epic(mus, st["Dino"].s, st["Reise2"].s)
    happy(mus, st["Ritter"].s, st["Reise3"].s, bpm=120, prog=("C", "F", "G", "C"))
    synth(mus, st["Zukunft"].s, st["Reise4"].s)
    calm(mus, st["Test"].s, st["Outro"].s)
    happy(mus, st["Outro"].s, dur - 0.4, bpm=116, vol=0.09, drums=False)
    duck = np.ones(len(mus))
    for sg in segs:
        if sg["text"]:
            duck[int(sg["s"] * SR):int((sg["e"] + 0.2) * SR)] = 0.55
    return mus * np.convolve(duck, np.ones(4000) / 4000, mode="same")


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
    return timeline(LINES, voices, SCENES, card_dur=CARD, tail=0.8)


def main():
    random.seed(6)
    np.random.seed(6)
    voices = make_voices(LINES, FX, "_tmp_zeit", own_dir="stimme_zeit", spoken=SPOKEN)
    segs, objs, dur = plan(voices)
    print(f"Länge: {dur:.1f} s", flush=True)
    wav = "_tmp_zeit_audio.wav"
    build_audio(segs, objs, voices, dur, wav)
    te.render_video(segs, objs, dur, wav, "zeit_16x9.mp4")
    te.make_vertical("zeit_16x9.mp4", "zeit_9x16.mp4")
    os.remove(wav)
    print("Fertig: zeit_16x9.mp4, zeit_9x16.mp4", flush=True)


if __name__ == "__main__":
    main()
