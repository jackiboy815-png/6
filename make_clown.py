#!/usr/bin/env python3
"""Horror-Serie "Pipo – Das Kinderland" im 2D-Pixel-Spielstil, 5 Parts.

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx python3 make_clown.py 1 2 3 4 5   ->  pipo_part1.mp4 ... pipo_part5.mp4
Eigene Stimmen: stimme_pipo1/01.m4a ... (eine Datei pro gesprochener Zeile des jeweiligen Parts).
"""
import sys

import numpy as np

import clown_scenes_a as A
import clown_scenes_b as B
import clown_scenes_c as C
import px_engine as pe
from px_audio import SR, add, crush, hp, norm, render_part, resample, reverb

NAMES = {"erz": ("ERZÄHLER", (255, 255, 255)), "ben": ("BEN", (130, 220, 130)), "mo": ("MO", (130, 180, 255)),
         "clown": ("PIPO", (255, 90, 90)), "sfx": ("???", (255, 210, 60)), "radio": ("LAUTSPRECHER", (190, 190, 255))}
pe.SHAKY.update({"clown", "sfx", "radio"})

PARTS = {
    1: ("Der Eingang", [
        ("titel", "", None),
        ("aussen", "In dieser Stadt haben alle nachts Angst. Vor allem vor dem alten Kinderland am Stadtrand.", "erz"),
        ("aussen", "Es wurde vor zwanzig Jahren geschlossen. Niemand weiß genau, warum.", "erz"),
        ("aussen2", "Ben und Mo wollten das perfekte Lostplace-Video drehen. Also kletterten sie nachts über den Zaun.", "erz"),
        ("aussen2", "Komm schon, das wird viral!", "mo"),
        ("halle", "In der Eingangshalle roch es nach altem Popcorn. Überall hingen Plakate von Pipo, dem Maskottchen.", "erz"),
        ("halle", "*TRÖÖÖT*", "sfx"),
        ("halle", "Hast du das gehört?", "ben"),
        ("halle", "Bestimmt nur der Wind.", "mo"),
        ("kamera", "Später sah Ben sich die Aufnahme an.", "erz"),
        ("kamera", "Hinter ihnen stand jemand. Mit einem riesigen Lächeln. Genau da, wo vorher der Pappaufsteller war.", "erz"),
        ("folgt", "", None),
    ]),
    2: ("Das Bällebad", [
        ("titel", "", None),
        ("halle2", "Ben und Mo gingen tiefer ins Kinderland. Der Pappaufsteller von Pipo war weg. Aber das fiel ihnen nicht auf.", "erz"),
        ("spielhalle", "Sie kamen in die große Spielhalle. Rutschen, Klettergerüste und ein riesiges Bällebad.", "erz"),
        ("spielhalle", "Plötzlich rollte ein Ball aus der Dunkelheit. Direkt vor Mos Füße.", "erz"),
        ("spielhalle", "Haha, sehr witzig, Ben.", "mo"),
        ("spielhalle", "Das war ich nicht.", "ben"),
        ("wand", "Mo leuchtete an die Wand. Dort stand in roter Farbe: Spiel mit mir.", "erz"),
        ("baelle", "Dann bewegte sich etwas im Bällebad. Etwas Großes. Und es kam direkt auf sie zu.", "erz"),
        ("baelle", "*TRÖÖÖT*", "sfx"),
        ("folgt", "", None),
    ]),
    3: ("Die Party", [
        ("titel", "", None),
        ("flur", "Ben und Mo rannten aus der Spielhalle in einen langen Flur.", "erz"),
        ("flur", "Da rein, schnell!", "ben"),
        ("party", "Sie versteckten sich im Partyraum. Auf dem Tisch stand eine alte Geburtstagstorte. Die Kerzen brannten.", "erz"),
        ("fotos", "An der Wand hingen Fotos von Kindergeburtstagen. Auf jedem Foto stand Pipo hinter den Kindern.", "erz"),
        ("fotos", "Auf dem letzten Foto waren Ben und Mo. Von heute Nacht.", "erz"),
        ("party2", "Zeit für die Party!", "clown"),
        ("party2", "Die Jungs rissen die Hintertür auf und rannten, so schnell sie konnten.", "erz"),
        ("allein", "Aber als Ben sich umdrehte, war Mo verschwunden.", "erz"),
        ("folgt", "", None),
    ]),
    4: ("Die Durchsage", [
        ("titel", "", None),
        ("allein4", "Ben war allein. Seine Taschenlampe flackerte. Dann knackte es in den alten Lautsprechern.", "erz"),
        ("allein4", "Ben, hilf mir! Ich bin auf der Bühne!", "radio"),
        ("buero", "Ben fand das alte Büro. An der Wand hing eine Zeitung.", "erz"),
        ("zeitung", "Kinderland geschlossen. Das Maskottchen Pipo ist seit der letzten Party spurlos verschwunden.", "erz"),
        ("monitore", "Auf einem der Monitore sah er Mo. Er saß auf der Bühne. Und neben ihm saß Pipo.", "erz"),
        ("monitore", "Pipo schaute direkt in die Kamera. Und winkte.", "erz"),
        ("monitore", "Dann zeigte der letzte Monitor das Büro. Von hinten. Direkt hinter Ben stand jemand.", "erz"),
        ("schreck", "*TRÖÖÖT*", "sfx"),
        ("folgt", "", None),
    ]),
    5: ("Licht an", [
        ("titel", "", None),
        ("jagd", "Ben rannte, so schnell er konnte. Hinter ihm klatschten riesige Clownsschuhe über den Boden.", "erz"),
        ("buehne", "Auf der Bühne saß Mo. Starr, mit einem Partyhut auf dem Kopf.", "erz"),
        ("buehne", "Ben! Er hasst Licht! Der Hauptschalter!", "mo"),
        ("schalter", "Ben sprang zum Stromkasten und riss den Hebel mit aller Kraft nach unten.", "erz"),
        ("licht", "Neiiin!", "clown"),
        ("licht", "Alle Lichter gingen an. Pipo war verschwunden. Nur sein leeres Kostüm lag auf dem Boden.", "erz"),
        ("zuhause", "Am nächsten Tag luden die Jungs ihr Video hoch. Eine Million Aufrufe.", "erz"),
        ("kommentar", "Doch ein Kommentar ließ sie nie wieder ruhig schlafen.", "erz"),
        ("kommentar", "Wer ist der Clown, der am Ende hinter euch steht?", "erz"),
        ("letztes", "*TRÖÖÖT*", "sfx"),
        ("folgt", "", None),
    ]),
}
SPOKEN = {"Neiiin!": "Nein! Nein!"}

SCENES = dict(aussen=A.Aussen, aussen2=A.Aussen2, halle=A.Halle, halle2=A.Halle2, kamera=A.Kamera,
              spielhalle=A.Spielhalle, wand=A.Wand, baelle=A.Baelle, flur=B.Flur, party=B.Party, fotos=B.Fotos,
              party2=B.Party2, allein=B.Allein, allein4=B.Allein4, buero=B.Buero, zeitung=B.Zeitung,
              monitore=B.Monitore, schreck=B.Schreck, jagd=C.Jagd, buehne=C.Buehne, schalter=C.Schalter,
              licht=C.Licht, zuhause=C.Zuhause, kommentar=C.Kommentar, letztes=C.Letztes)


# ---------------------------------------------------------------- Stimmen
def fx_erz(x, own):
    return norm(reverb(x if own else resample(x, 0.93), 0.7), 0.85)


def fx_ben(x, own):
    return norm(reverb(x if own else resample(x, 1.18), 0.3), 0.85)


def fx_mo(x, own):
    return norm(reverb(x if own else resample(x, 1.07), 0.3), 0.85)


def fx_clown(x, own):
    y = x if own else resample(x, 1.25)
    t = np.arange(len(y)) / SR
    y = y * (1 + 0.3 * np.sin(2 * np.pi * 6 * t)) + 0.35 * y * np.sin(2 * np.pi * 65 * t)
    return norm(reverb(crush(y, 2, 40), 0.9), 0.95)


def fx_radio(x, own):
    y = hp(x if own else resample(x, 1.07), 8)
    y = np.convolve(y, np.ones(4) / 4, mode="same")
    y = crush(y, 3, 20) + np.random.randn(len(y)) * 0.01
    return norm(reverb(y, 0.5), 0.8)


FX = dict(erz=fx_erz, ben=fx_ben, mo=fx_mo, clown=fx_clown, radio=fx_radio)

# Spieluhr-Melodie (eigene Komposition, a-Moll-Walzer), leicht verstimmt
MELODY = [880, 659, 523, 659, 494, 659, 415, 659, 440, 523, 659, 880, 784, 698, 659, 587]


def ambience(out, objs, dur):
    n = len(out)
    t = np.arange(n) / SR
    env = np.clip(t / 2, 0, 1)
    out += 0.025 * np.sign(np.sin(2 * np.pi * 41.2 * t)) * env
    out += 0.03 * np.sin(2 * np.pi * 43.6 * t) * env
    out += np.convolve(np.random.randn(n), np.ones(400) / 400, mode="same") * 0.5
    k, i = 0.8, 0
    while k < dur - 1:
        f = MELODY[i % len(MELODY)] * (1 + 0.012 * np.sin(i * 1.7))
        tt = np.arange(int(0.9 * SR)) / SR
        add(out, np.sin(2 * np.pi * f * tt) * np.exp(-tt * 5) + 0.3 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 9),
            k, 0.045)
        k += 0.42
        i += 1


def make(part):
    name, lines = PARTS[part]
    T = type("Titel", (A.Karte,), dict(part=part, name=name, kind="titel"))
    Fo = type("Folgt", (A.Karte,), dict(part=part, name=name, kind="folgt"))
    scenes = dict(SCENES, titel=T, folgt=Fo)
    out = f"pipo_part{part}.mp4"
    dur = render_part(lines, scenes, NAMES, out, FX, ambience, top=f"PIPO · PART {part}",
                      own_dir=f"stimme_pipo{part}", gaps={"schreck": 0.15, "licht": 0.15},
                      leads={"schreck": 0.0, "licht": 0.0}, seed=part, spoken=SPOKEN)
    print(f"Fertig: {out} ({dur:.1f} s)", flush=True)


if __name__ == "__main__":
    for a in sys.argv[1:] or ["1", "2", "3", "4", "5"]:
        make(int(a))
