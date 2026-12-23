#!/usr/bin/env python3
"""Horror-Serie "Der 13. Stock" – 5 Parts als einzelne TikTok-Videos.

Benutzung:
    PIPER_MODEL=/pfad/de-thorsten-low.onnx python3 make_serie.py 1 2 3 4 5
    -> serie_part1.mp4 ... serie_part5.mp4
"""
import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import make_story as ms
import make_story2 as s2
import make_story3 as s3
from make_story2 import F, L_beam, L_blob, Scene, add, lit, newq, person, resample, reverb, shade, step, tone, wrap
import make_video as base

W, H, FPS, SR = 1080, 1920, 30, 44100

MIA = dict(body=(205, 160, 40), pants=(40, 45, 70), skin=(215, 172, 140), hair=(18, 15, 18), hairstyle="long",
           shoes=(230, 230, 230))
VATER = dict(body=(80, 100, 130), pants=(50, 50, 55), skin=(220, 180, 150), hair=(90, 70, 50), hairstyle="short",
             glasses=True, shoes=(40, 30, 25))
BRANDT = dict(body=(110, 85, 60), pants=(60, 55, 50), skin=(225, 190, 170), hair=(205, 205, 210), hairstyle="short",
              glasses=True, shoes=(30, 25, 20))

# ------------------------------------------------------------------ Drehbuch
# (Szene, Text, Stimme, Stil)   Text "" = Karte ohne Sprache
PARTS = {
    1: ("Der Knopf", [
        ("titel", "", None, None),
        ("hochhaus", "In dieser Stadt haben alle nachts Angst. Vor allem vor dem Hochhaus in der Lindenstraße.", "erz", "normal"),
        ("hochhaus", "Es hat zwölf Stockwerke. Aber jeder hier weiß: Nachts sind es dreizehn.", "erz", "normal"),
        ("flur_brandt", "Mia war gerade mit ihrem Vater eingezogen. Am ersten Tag sprach sie der Nachbar an. Herr Brandt.", "erz", "normal"),
        ("flur_brandt", "Mädchen. Fahr nachts niemals mit dem Aufzug. Niemals um drei Uhr dreiunddreißig.", "brandt", "brandt"),
        ("aufzug1", "Zwei Wochen später kam Mia spät nach Hause. Sie war müde. Sie nahm den Aufzug.", "erz", "normal"),
        ("panel", "Sie drückte die Sieben. Aber das Licht sprang auf einen Knopf, den es vorher nicht gab.", "erz", "normal"),
        ("aufzug1b", "Die Anzeige zählte nach oben. Zehn. Elf. Zwölf.", "erz", "normal"),
        ("aufzug1b", "Dreizehn.", "erz", "whisper"),
        ("folgt", "", None, None),
    ]),
    2: ("Der Flur", [
        ("titel", "", None, None),
        ("aufzug2", "Mia stand im Aufzug. Die Anzeige zeigte eine Dreizehn. Dann gingen die Türen auf.", "erz", "normal"),
        ("korridor13", "Vor ihr lag ein Flur. Er sah aus wie ihrer. Aber an jeder Tür stand dieselbe Nummer.", "erz", "normal"),
        ("korridor13", "Hallo? Ist hier jemand?", "mia", "mia"),
        ("handy13", "Ihr Handy hatte keinen Empfang. Die Uhr zeigte drei Uhr dreiunddreißig. Und sie lief nicht weiter.", "erz", "normal"),
        ("korridor13b", "Am Ende des Flurs stand eine Tür offen. Dahinter war ihre eigene Wohnung.", "erz", "normal"),
        ("wohnung", "Auf dem Sofa saß jemand. Mit dem Rücken zu ihr. Lange schwarze Haare. Gelber Pullover. Genau wie ihrer.", "erz", "normal"),
        ("wohnung", "Dann sagte die Person, ohne sich umzudrehen:", "erz", "normal"),
        ("wohnung", "Du bist spät, Mia.", "andere", "andere"),
        ("folgt", "", None, None),
    ]),
    3: ("Die Andere", [
        ("titel", "", None, None),
        ("andere_close", "Sie drehte sich um. Es war Mias Gesicht. Aber ihre Augen waren vollkommen schwarz.", "erz", "normal"),
        ("andere_close", "Ich hab so lange gewartet. Jetzt bin ich dran.", "andere", "andere"),
        ("aufzug3", "Mia rannte zurück zum Aufzug. Sie hämmerte auf den Knopf. Die Türen schlossen sich langsam.", "erz", "normal"),
        ("aufzug3", "Kurz bevor sie zu waren, schob sich eine Hand dazwischen. Dann wurde alles schwarz.", "erz", "normal"),
        ("kueche", "Mia wachte in ihrem Bett auf. Alles nur ein Traum? Sie ging in die Küche.", "erz", "normal"),
        ("kueche", "Na, gut geschlafen? Du warst heute Nacht ja schon wach. Wir haben um vier zusammen gefrühstückt.", "vater", "vater"),
        ("spiegel", "Mia hatte nicht gefrühstückt. Im Badezimmer sah sie in den Spiegel. Ihr Spiegelbild lächelte. Mia lächelte nicht.", "erz", "normal"),
        ("folgt", "", None, None),
    ]),
    4: ("Herr Brandt", [
        ("titel", "", None, None),
        ("brandt_whg", "Mia klingelte bei Herrn Brandt. Seine Wohnung war voll mit alten Zeitungsartikeln.", "erz", "normal"),
        ("zeitung", "Zweitausend. Lisa Brandt, sechzehn, verschwunden im Hochhaus Lindenstraße.", "erz", "normal"),
        ("zeitung", "Zweitausenddreizehn. Jonas Kern, vierzehn, verschwunden.", "erz", "normal"),
        ("zeitung", "Alle dreizehn Jahre. Und jetzt ist zweitausendsechsundzwanzig.", "erz", "normal"),
        ("brandt_whg2", "Meine Lisa kam nach drei Tagen zurück. Aber es war nicht mehr sie. Die Andere nimmt deinen Platz ein.", "brandt", "brandt"),
        ("brandt_whg2", "Es gibt nur einen Weg. Lock sie um drei Uhr dreiunddreißig in den Aufzug. Und drück die Dreizehn.", "brandt", "brandt"),
        ("spion4", "Da klingelte es an der Tür. Mia schaute durch den Spion.", "erz", "normal"),
        ("spion4", "Draußen stand sie selbst. Und winkte.", "erz", "normal"),
        ("folgt", "", None, None),
    ]),
    5: ("3:33", [
        ("titel", "", None, None),
        ("hochhaus5", "Die Andere wollte Mias Leben. Heute Nacht würde Mia es sich zurückholen.", "erz", "normal"),
        ("flur_final", "Um drei Uhr zweiunddreißig stand Mia im Flur. Am anderen Ende stand die Andere. Sie lächelte.", "erz", "normal"),
        ("flur_final", "Du kannst nicht gewinnen. Ich weiß alles, was du weißt.", "andere", "andere"),
        ("falle", "Mia rannte in den Aufzug. Die Andere folgte ihr. Genau wie Mia es geplant hatte.", "erz", "normal"),
        ("falle", "In letzter Sekunde sprang Mia hinaus und drückte von außen die Dreizehn.", "erz", "normal"),
        ("falle", "Neiiin!", "andere_schrei", "scream"),
        ("hochhaus5b", "Die Anzeige zählte nach oben bis dreizehn. Dann war es still.", "erz", "normal"),
        ("kueche5", "Guten Morgen, Mia. Alles in Ordnung?", "vater", "vater"),
        ("kueche5", "Mia nickte und lächelte. Alles war wieder normal.", "erz", "normal"),
        ("final_face", "Nur eine Frage bleibt: Welche Mia ist aus dem Aufzug gestiegen?", "erz", "normal"),
        ("folgt", "", None, None),
    ]),
}
CARD_DUR = {"titel": 2.6, "folgt": 3.2}


# ------------------------------------------------------------------ Hilfen
def black_eyes(d, info, k=1.0):
    x, hy, r = info["head"]
    for sgn in (-1, 1):
        ex, ey = x + sgn * r * 0.38, hy + r * 0.08
        d.ellipse([ex - r * 0.2, ey - r * 0.17, ex + r * 0.2, ey + r * 0.19], fill=(3, 3, 3))
        d.ellipse([ex - r * 0.05, ey - r * 0.08, ex + r * 0.02, ey - r * 0.01], fill=(200, 200, 200))


def portrait(d, cx, cy, r, c, eyes="normal", smile=0.0):
    """Großes Gesicht (Mia / die Andere)."""
    d.rounded_rectangle([cx - r * 1.25, cy - r * 1.1, cx + r * 1.25, cy + r * 2.6], radius=int(r * 0.9), fill=c["hair"])
    d.rounded_rectangle([cx - r * 1.5, cy + r * 1.15, cx + r * 1.5, cy + r * 4], radius=int(r * 0.6), fill=c["body"])
    d.ellipse([cx - r, cy - r, cx + r, cy + r * 1.15], fill=c["skin"])
    d.chord([cx - r * 1.08, cy - r * 1.15, cx + r * 1.08, cy + r * 0.35], 180, 360, fill=c["hair"])
    d.polygon([(cx - r * 1.05, cy - r * 0.4), (cx - r * 0.2, cy - r * 0.45), (cx - r * 0.9, cy + r * 0.2)], fill=c["hair"])
    for sgn in (-1, 1):
        ex, ey = cx + sgn * r * 0.4, cy + r * 0.1
        if eyes == "black":
            d.ellipse([ex - r * 0.24, ey - r * 0.17, ex + r * 0.24, ey + r * 0.2], fill=(3, 3, 3))
            d.ellipse([ex - r * 0.06, ey - r * 0.08, ex + r * 0.01, ey - r * 0.02], fill=(220, 220, 220))
        else:
            d.ellipse([ex - r * 0.2, ey - r * 0.12, ex + r * 0.2, ey + r * 0.14], fill=(250, 250, 250))
            d.ellipse([ex - r * 0.09, ey - r * 0.08, ex + r * 0.09, ey + r * 0.1], fill=(60, 40, 25))
        d.line([(ex - r * 0.25, ey - r * 0.3), (ex + r * 0.25, ey - r * 0.3 - sgn * r * 0.04)], fill=shade(c["hair"], 1),
               width=max(3, int(r * 0.07)))
    d.line([(cx, cy + r * 0.3), (cx - r * 0.07, cy + r * 0.5), (cx + r * 0.05, cy + r * 0.52)], fill=shade(c["skin"], 0.75),
           width=max(2, int(r * 0.04)))
    mw = r * (0.28 + 0.35 * smile)
    my = cy + r * 0.72
    if smile > 0.5:
        d.chord([cx - mw, my - r * 0.18, cx + mw, my + r * 0.25 * smile], 0, 180, fill=(70, 15, 20))
        for k in range(int(6 + 6 * smile)):
            x = cx - mw * 0.85 + k * (mw * 1.7 / (6 + 6 * smile))
            d.rectangle([x, my + r * 0.02, x + mw * 0.11, my + r * 0.09], fill=(240, 235, 220))
    else:
        d.arc([cx - mw, my - r * 0.2, cx + mw, my + r * 0.15], 15, 165, fill=(130, 55, 55), width=max(3, int(r * 0.06)))


def glow_rect(e, box, col, a=255):
    e.rectangle(box, fill=col + (a,))


# ------------------------------------------------------------------ Szenen
class Karte(Scene):
    part = 1
    kind = "titel"

    def frame(self, t):
        dt = t - self.s
        img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        d = ImageDraw.Draw(img)
        fl = 1 if int(t * 13) % 7 else 0.3
        if self.kind == "titel":
            f = F(120)
            for i, line in enumerate(("DER 13.", "STOCK")):
                tw = d.textlength(line, font=f)
                d.text(((W - tw) / 2 + random.randint(-4, 4), 640 + i * 140), line, font=f,
                       fill=(int(220 * fl), 20, 20), stroke_width=4, stroke_fill=(60, 0, 0))
            sub = f"PART {self.part}"
            f2 = F(80)
            d.text(((W - d.textlength(sub, font=f2)) / 2, 1000), sub, font=f2, fill=(240, 240, 240))
            name = PARTS[self.part][0]
            f3 = F(56, False)
            d.text(((W - d.textlength(name, font=f3)) / 2, 1110), f"„{name}“", font=f3, fill=(170, 170, 170))
        else:
            last = self.part == 5
            txt = "ENDE…?" if last else f"PART {self.part + 1}"
            f = F(120)
            d.text(((W - d.textlength(txt, font=f)) / 2, 780), txt, font=f, fill=(int(220 * fl), 20, 20),
                   stroke_width=4, stroke_fill=(60, 0, 0))
            if not last:
                f2 = F(70)
                d.text(((W - d.textlength("FOLGT…", font=f2)) / 2, 940), "FOLGT…", font=f2, fill=(230, 230, 230))
            f3 = F(44, False)
            hint = "Folge mir, um nichts zu verpassen" if not last else "Antworte nie, wenn der Aufzug ruft."
            d.text(((W - d.textlength(hint, font=f3)) / 2, 1120), hint, font=f3, fill=(150, 150, 150))
        return img

    def cues(self, out):
        add(out, tone(36, 2.5, 1.5), self.s + 0.1, 1.0)
        L = int(0.8 * SR)
        add(out, np.random.randn(L) * np.linspace(0, 1, L) ** 2 * 0.4, self.s - 0.6 if self.s > 1 else 0, 0.6)


class Hochhaus(Scene):
    cam = (1.0, 1.12, 0.5, 0.5, 0.45, 0.35)
    mode = "p1"  # p1: 13. Stock erscheint; p5: 13. Stock da; p5b: zählt hoch, dann weg

    def __init__(self, *a):
        super().__init__(*a)
        rnd = random.Random(13)
        img = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(img)
        for y in range(0, H, 4):
            f = y / H
            d.rectangle([0, y, W, y + 4], fill=(int(40 + 30 * f), int(45 + 30 * f), int(85 + 40 * f)))
        for k in range(6):
            x0 = k * 200 - 60
            hh = rnd.randint(500, 900)
            d.rectangle([x0, 1800 - hh, x0 + 190, 1800], fill=(25, 27, 40))
        d.rectangle([240, 450, 840, 1800], fill=(95, 92, 98))
        d.rectangle([230, 430, 850, 455], fill=(70, 68, 72))
        self.wins = []
        for fl in range(12):
            y = 1650 - fl * 100
            for k in range(5):
                x = 275 + k * 112
                d.rectangle([x, y, x + 70, y + 60], fill=(30, 33, 48))
                self.wins.append(((x, y, x + 70, y + 60), rnd.random() < 0.35))
        d.rectangle([470, 1700, 610, 1800], fill=(60, 45, 35))
        d.rectangle([0, 1800, W, H], fill=(45, 45, 50))
        d.rectangle([450, 1650, 630, 1690], fill=(30, 50, 110))
        d.text((462, 1652), "Lindenstr. 13", font=F(26), fill=(240, 240, 240))
        self.bg = img
        if self.mode == "p1":
            s1 = self.segs[1]
            self.t13 = s1[0] + (s1[1] - s1[0]) * 0.75
        else:
            self.t13 = -1

    def frame(self, t):
        img = self.bg.copy()
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        for (box, on) in self.wins:
            if on and self.mode == "p1":
                glow_rect(ed, box, (255, 205, 120))
        ed.ellipse([820, 140, 920, 240], fill=(230, 230, 240, 255))
        q = newq((0.4, 0.42, 0.6))
        show = t > self.t13
        if self.mode == "p5b":
            s0, e0 = self.segs[0]
            show = t < s0 + (e0 - s0) * 0.65
        if show:
            d = ImageDraw.Draw(img)
            d.rectangle([240, 340, 840, 455], fill=(60, 55, 58))
            d.rectangle([230, 320, 850, 345], fill=(50, 45, 48))
            fl = 1.0 if int(t * 11) % 6 else 0.4
            for k in range(5):
                x = 275 + k * 112
                glow_rect(ed, (x, 365, x + 70, 425), (int(230 * fl), 20, 25))
            L_blob(q, 540, 390, 300, (255, 40, 40), 0.9 * fl)
        if self.mode == "p5b":
            s0, e0 = self.segs[0]
            k = np.clip((t - s0) / ((e0 - s0) * 0.6), 0, 1)
            fl_no = 1 + int(k * 12)
            if show:
                ed.rectangle([880, 300, 1060, 420], fill=(10, 10, 10, 255))
                ed.text((900, 310), f"{fl_no:>2}", font=F(90), fill=(255, 40, 40, 255))
        return lit(img, q, e)

    def cues(self, out):
        if self.mode == "p1":
            add(out, tone(32, 3.0, 1.2), self.t13, 1.2)
            L = int(1.4 * SR)
            tt = np.arange(L) / SR
            st = sum(np.sin(2 * np.pi * f * tt) for f in (311, 329, 466)) / 3
            add(out, st * np.exp(-tt * 2), self.t13, 0.35)
        if self.mode == "p5b":
            s0, e0 = self.segs[0]
            for i in range(13):
                add(out, tone(880, 0.08, 30), s0 + (e0 - s0) * 0.6 * i / 12, 0.2)
            add(out, tone(1047, 1.0, 4) + tone(1319, 1.0, 4), s0 + (e0 - s0) * 0.62, 0.3)


class Hochhaus5(Hochhaus):
    mode = "p5"


class Hochhaus5b(Hochhaus):
    mode = "p5b"
    cam = (1.15, 1.0, 0.5, 0.5, 0.3, 0.4)


# ---- Flur / Korridor
VP_BOX = (400, 650, 680, 1100)


def corridor(mode, t, doors_open=False):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = VP_BOX
    if mode == "13":
        wall, floor, ceil, door = (105, 118, 98), (60, 50, 40), (120, 120, 112), (80, 55, 40)
    else:
        wall, floor, ceil, door = (165, 158, 140), (115, 92, 70), (185, 185, 178), (115, 78, 52)
    d.polygon([(0, 0), (x0, y0), (x0, y1), (0, H)], fill=wall)
    d.polygon([(W, 0), (x1, y0), (x1, y1), (W, H)], fill=shade(wall, 0.92))
    d.polygon([(0, H), (x0, y1), (x1, y1), (W, H)], fill=floor)
    d.polygon([(0, 0), (x0, y0), (x1, y0), (W, 0)], fill=ceil)
    d.rectangle(VP_BOX, fill=shade(wall, 0.8))
    # Endtür
    d.rectangle([490, 800, 590, 1100], fill=(255, 210, 140) if doors_open else door)
    for side in (-1, 1):
        for dz in (0.12, 0.45, 0.7):
            def P(z, v):
                if side < 0:
                    x = z * x0
                    yt, yb = z * y0, H + z * (y1 - H)
                else:
                    x = W - z * (W - x1)
                    yt, yb = z * y0, H + z * (y1 - H)
                return (x, yt + (yb - yt) * v)
            za, zb = dz, dz + 0.12
            poly = [P(za, 0.3), P(zb, 0.3), P(zb, 1.0), P(za, 1.0)]
            d.polygon(poly, fill=door)
            px, py = P(za + 0.06, 0.36)
            sz = int(40 * (1 - za * 0.8))
            num = "13" if mode == "13" else {0.12: "7A", 0.45: "7C", 0.7: "7E"}[dz].replace("A", "A" if side < 0 else "B")
            d.rectangle([px - sz, py - sz * 0.5, px + sz, py + sz * 0.6], fill=(200, 175, 90))
            d.text((px - sz * 0.8, py - sz * 0.5), num, font=F(max(10, sz)), fill=(40, 30, 20))
    if mode == "13":
        rnd = random.Random(2)
        for _ in range(30):
            z = rnd.uniform(0.05, 0.9)
            side = rnd.choice((-1, 1))
            x = z * x0 if side < 0 else W - z * (W - x1)
            y = rnd.uniform(z * y0 + 50, H + z * (y1 - H) - 50)
            r = rnd.randint(15, 70) * (1 - z * 0.7)
            d.ellipse([x - r, y - r * 1.4, x + r, y + r * 1.4], fill=shade(wall, 0.6))
    return img


class Korridor(Scene):
    mode = "normal"
    cam = (1.0, 1.08, 0.5, 0.5, 0.55, 0.52)

    def lights(self, t, ed, q):
        fl = 1.0
        if self.mode == "13":
            fl = 0.15 if (int(t * 9) % 7 == 0 or random.random() < 0.05) else 1.0
        for z in (0.15, 0.5, 0.8):
            y = z * VP_BOX[1] * 0.9 + 30
            w = 160 * (1 - z * 0.7)
            ed.rectangle([540 - w, y, 540 + w, y + 18 * (1 - z * 0.6)], fill=(240, 240, 225, int(255 * fl)))
            L_blob(q, 540, y + 200, 380 * (1 - z * 0.5), (240, 240, 220) if self.mode != "13" else (200, 255, 200),
                   0.7 * fl)
        if self.mode == "13":
            L_blob(q, 540, 900, 600, (255, 30, 30), 0.25)
        return fl

    def base(self, t, open_door=False):
        img = corridor(self.mode, t, open_door)
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        q = newq((0.45, 0.45, 0.48) if self.mode != "13" else (0.32, 0.36, 0.33))
        self.lights(t, ImageDraw.Draw(e), q)
        return img, e, q


class FlurBrandt(Korridor):
    cam = (1.0, 1.1, 0.5, 0.55, 0.6, 0.6)

    def frame(self, t):
        img, e, q = self.base(t)
        d = ImageDraw.Draw(img)
        talk = self.segs[1][0] <= t <= self.segs[1][1]
        person(d, 300, 1850, 1000, MIA, facing=0, mouth="flat", look=0.6)
        person(d, 790, 1830, 960, BRANDT, facing=0, mouth="o" if talk and int(t * 6) % 2 else "flat", look=-0.6,
               arms={1: (880, 1180)} if talk else None)
        return lit(img, q, e)


class Korridor13(Korridor):
    mode = "13"

    def frame(self, t):
        img, e, q = self.base(t)
        d = ImageDraw.Draw(img)
        u = self.u(t)
        person(d, 540, 2050 - 250 * u, 1150 - 300 * u, MIA, facing=0, back=True)
        return lit(img, q, e)


class Korridor13b(Korridor):
    mode = "13"
    cam = (1.0, 1.5, 0.5, 0.5, 0.52, 0.5)

    def frame(self, t):
        img, e, q = self.base(t, open_door=True)
        L_blob(q, 540, 950, 200, (255, 210, 140), 1.0)
        ImageDraw.Draw(e).rectangle([490, 800, 590, 1100], fill=(255, 210, 140, 255))
        return lit(img, q, e)


class FlurFinal(Korridor):
    mode = "13"
    cam = (1.0, 1.15, 0.5, 0.5, 0.55, 0.5)

    def frame(self, t):
        img, e, q = self.base(t)
        d = ImageDraw.Draw(img)
        u = self.u(t)
        info = person(d, 540, 1150 + 120 * u, 380 + 120 * u, MIA, facing=0, mouth="smile", eyes="wide")
        black_eyes(d, info)
        person(d, 300, 2100, 1200, MIA, facing=0, back=True)
        return lit(img, q, e)


# ---- Aufzug innen
class Aufzug(Scene):
    cam = (1.0, 1.06, 0.5, 0.5, 0.5, 0.5)
    variant = "p1"

    def display(self, t):
        return "E"

    def door_open(self, t):
        return 0.0

    def frame(self, t):
        img = Image.new("RGB", (W, H), (150, 152, 158))
        d = ImageDraw.Draw(img)
        for x in range(0, W, 18):
            v = 140 + (x * 37) % 25
            d.line([(x, 0), (x, H)], fill=(v, v + 2, v + 6), width=8)
        d.rectangle([0, 1750, W, H], fill=(70, 70, 75))
        f = self.door_open(t)
        d.rectangle([290, 590, 790, 1710], fill=(90, 90, 95))
        opening = None
        if f > 0:
            ow = 240 * f
            opening = (int(540 - ow), 600, int(540 + ow), 1700)
            view = corridor("13", t).resize((W // 2, H // 2)).crop((W // 4 - 250, H // 4 - 300, W // 4 + 250, H // 4 + 300))
            view = view.resize((opening[2] - opening[0] + 1, 1100)) if opening[2] > opening[0] else None
            if view:
                arr = np.asarray(view, np.float32) * np.array([0.5, 0.35, 0.35])
                img.paste(Image.fromarray(arr.astype(np.uint8)), (opening[0], 600))
        for side in (-1, 1):
            x_in = 540 + side * 240 * f
            box = [x_in, 600, 540 + side * 245, 1700] if side > 0 else [540 - 245, 600, x_in, 1700]
            box = [min(box[0], box[2]), 600, max(box[0], box[2]), 1700]
            if box[2] - box[0] > 2:
                d.rectangle(box, fill=(175, 178, 185), outline=(110, 110, 115), width=4)
        d.rectangle([840, 880, 980, 1320], fill=(120, 122, 128))
        for i in range(12):
            bx, by = 875 + (i % 2) * 70, 1280 - (i // 2) * 65
            d.ellipse([bx - 22, by - 22, bx + 22, by + 22], fill=(200, 200, 205))
            d.text((bx - 12, by - 14), str(i + 1), font=F(22), fill=(40, 40, 40))
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        ed.rectangle([430, 470, 650, 570], fill=(8, 8, 8, 255))
        disp = self.display(t)
        ed.text((540 - ed.textlength(disp, font=F(80)) / 2, 478), disp, font=F(80),
                fill=(255, 40, 40, 255) if disp == "13" else (255, 140, 30, 255))
        fl = self.flicker(t)
        ed.rectangle([200, 40, 880, 70], fill=(240, 245, 255, int(255 * fl)))
        self.people(img, ImageDraw.Draw(img), t)
        q = newq((0.35, 0.36, 0.4))
        L_blob(q, 540, 300, 900, (235, 240, 255), 0.9 * fl)
        if f > 0:
            L_blob(q, 540, 1100, 300, (255, 40, 40), 0.6 * f)
        return lit(img, q, e)

    def flicker(self, t):
        return 1.0

    def people(self, img, d, t):
        person(d, 160, 1820, 1050, MIA, facing=0, mouth="flat", look=0.5)

    def cues(self, out):
        n = int((self.e - self.s) * SR)
        tt = np.arange(n) / SR
        hum = 0.05 * np.sin(2 * np.pi * 100 * tt) + 0.03 * np.convolve(np.random.randn(n), np.ones(50) / 50, mode="same")
        add(out, hum, self.s, 1.0)


class Aufzug1(Aufzug):
    def display(self, t):
        u = self.u(t)
        return "E" if u < 0.4 else ("1" if u < 0.6 else ("2" if u < 0.8 else "3"))


class Aufzug1b(Aufzug):
    def __init__(self, *a):
        super().__init__(*a)
        s0, e0 = self.segs[0]
        self.ticks = [(s0 + (e0 - s0) * f, n) for f, n in ((0.0, "9"), (0.3, "10"), (0.55, "11"), (0.8, "12"))]
        self.ticks.append((self.segs[1][0], "13"))
        self.t_open = self.segs[1][0] + 0.8

    def display(self, t):
        cur = "8"
        for tt, n in self.ticks:
            if t >= tt:
                cur = n
        return cur

    def door_open(self, t):
        return float(np.clip((t - self.t_open) / 2.0, 0, 0.35))

    def flicker(self, t):
        return 0.3 if t > self.segs[1][0] and int(t * 10) % 4 == 0 else 1.0

    def people(self, img, d, t):
        person(d, 160, 1820, 1050, MIA, facing=0, mouth="o" if t > self.segs[1][0] else "flat", eyes="wide",
               look=0.6)

    def cues(self, out):
        super().cues(out)
        for tt, n in self.ticks:
            add(out, tone(880 if n != "13" else 440, 0.12, 20), tt, 0.25)
        add(out, tone(523, 1.5, 3) + tone(554, 1.5, 3), self.t_open, 0.3)
        add(out, step(1.2, 60), self.t_open, 0.5)


class Aufzug2(Aufzug1b):
    def __init__(self, *a):
        Scene.__init__(self, *a)
        self.ticks = [(0, "13")]
        self.t_open = self.s + 1.5

    def door_open(self, t):
        return float(np.clip((t - self.t_open) / 2.5, 0, 1))

    def flicker(self, t):
        return 1.0

    def people(self, img, d, t):
        person(d, 160, 1820, 1050, MIA, facing=0, mouth="o", eyes="wide", look=0.6)


class Aufzug3(Aufzug):
    def __init__(self, *a):
        super().__init__(*a)
        self.t_hand = self.segs[1][0] + 1.0
        self.t_black = self.segs[1][1] - 1.0

    def display(self, t):
        return "13"

    def door_open(self, t):
        if t < self.t_hand:
            return float(1 - np.clip((t - self.s - 1.0) / (self.t_hand - self.s - 1.0), 0, 0.85))
        return 0.15 + 0.05 * math.sin(t * 7)

    def flicker(self, t):
        return 0.2 if int(t * 12) % 3 == 0 else 1.0

    def people(self, img, d, t):
        person(d, 160, 1820, 1050, MIA, facing=0, mouth="o", eyes="wide", look=0.8,
               arms={1: (300, 1100 + 30 * math.sin(t * 20))})
        if t > self.t_hand:
            k = np.clip((t - self.t_hand) / 0.3, 0, 1)
            for i in range(4):
                y = 1000 + i * 45
                d.line([(540 - 60, y), (540 - 60 + 110 * k, y + 10)], fill=(170, 172, 160), width=26)

    def frame(self, t):
        img = super().frame(t)
        if t > self.t_black:
            arr = np.asarray(img).astype(np.float32) * max(0, 1 - (t - self.t_black) / 0.3)
            img = Image.fromarray(arr.astype(np.uint8))
        return img

    def cues(self, out):
        super().cues(out)
        for k in range(6):
            add(out, tone(70, 0.2, 20) + 0.5 * tone(140, 0.2, 25), self.s + 0.8 + k * 0.35, 0.7)
        add(out, tone(30, 2.0, 2), self.t_hand, 1.2)
        st = np.random.randn(int(1.0 * SR)) * np.exp(-np.arange(int(1.0 * SR)) / SR * 3)
        add(out, st, self.t_hand, 0.5)


# ---- Aufzug von außen (Finale)
class Falle(Scene):
    cam = (1.0, 1.05, 0.5, 0.5, 0.5, 0.5)

    def __init__(self, *a):
        super().__init__(*a)
        (a0, a1), (b0, b1), (c0, c1) = self.segs
        self.t_in = (a0, a1)
        self.t_out = b0 + (b1 - b0) * 0.35
        self.t_press = b0 + (b1 - b0) * 0.65
        self.t_close = self.t_press + 0.2

    def frame(self, t):
        img = Image.new("RGB", (W, H), (140, 135, 125))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 1700, W, H], fill=(70, 60, 50))
        d.rectangle([300, 680, 780, 1700], fill=(80, 80, 85))
        f = 1.0 if t < self.t_close else float(1 - np.clip((t - self.t_close) / 2.0, 0, 1))
        ow = 230 * f
        inside = Image.new("RGB", (int(2 * ow) + 1, 1000), (60, 62, 70))
        if ow > 5:
            idr = ImageDraw.Draw(inside)
            iw = inside.width
            a0, a1 = self.t_in
            if t > a0 + (a1 - a0) * 0.6:
                shout = t > self.segs[2][0]
                info = person(idr, iw / 2 - (0 if t > self.t_out else 60), 980, 820, MIA, facing=0,
                              mouth="big" if shout else "smile", eyes="wide")
                black_eyes(idr, info)
            img.paste(inside, (int(540 - ow), 700))
        for side in (-1, 1):
            x_in = 540 + side * ow
            box = [min(x_in, 540 + side * 235), 700, max(x_in, 540 + side * 235), 1700]
            if box[2] - box[0] > 2:
                d.rectangle(box, fill=(175, 178, 185), outline=(110, 110, 115), width=4)
        d.rectangle([920, 1080, 1000, 1220], fill=(170, 170, 175))
        a0, a1 = self.t_in
        k_in = np.clip((t - a0) / ((a1 - a0) * 0.6), 0, 1)
        if t < a0 + (a1 - a0) * 0.6:
            mx = 900 - 360 * k_in
            person(d, mx, 1850, 1000, MIA, facing=-1, walk=t * 14, stride=1.6, mouth="o")
            ax = 120 + 300 * k_in
            info = person(d, ax, 1820, 960, MIA, facing=1, walk=t * 10, stride=1.2, mouth="smile")
        elif t > self.t_out:
            ko = np.clip((t - self.t_out) / 0.5, 0, 1)
            mx = 560 + 260 * ko
            arms = {1: (960, 1150)} if t > self.t_press else None
            person(d, mx, 1860, 1020, MIA, facing=0, mouth="o", eyes="wide", look=-0.8, arms=arms)
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        ed.rectangle([430, 560, 650, 650], fill=(8, 8, 8, 255))
        ed.text((470, 565), "7", font=F(76), fill=(255, 140, 30, 255))
        if t > self.t_press:
            ed.ellipse([940, 1110, 980, 1150], fill=(255, 40, 40, 255))
        q = newq((0.4, 0.4, 0.42))
        fl = 0.25 if int(t * 9) % 5 == 0 else 1.0
        L_blob(q, 540, 200, 900, (235, 240, 220), 0.8 * fl)
        if t > self.t_press:
            L_blob(q, 960, 1130, 150, (255, 40, 40), 0.8)
        return lit(img, q, e)

    def cues(self, out):
        a0, a1 = self.t_in
        k = a0
        while k < a0 + (a1 - a0) * 0.6:
            add(out, step(0.1, 5), k, 0.35)
            k += 0.2
        add(out, step(0.3, 10), self.t_out, 0.6)
        add(out, tone(1800, 0.06, 60), self.t_press, 0.4)
        add(out, step(2.0, 80), self.t_close, 0.6)
        add(out, tone(60, 0.6, 6) + step(0.6, 3)[:int(0.6 * SR)] * 0.3, self.t_close + 2.0, 1.0)


# ---- Panel
class Panel(Scene):
    cam = (1.0, 1.1, 0.5, 0.5, 0.5, 0.5)

    def __init__(self, *a):
        super().__init__(*a)
        s0, e0 = self.segs[0]
        self.t_press = s0 + 1.2
        self.t_jump = s0 + (e0 - s0) * 0.55

    def frame(self, t):
        img = Image.new("RGB", (W, H), (155, 157, 162))
        d = ImageDraw.Draw(img)
        for y in range(0, H, 10):
            v = 150 + (y * 13) % 18
            d.line([(0, y), (W, y)], fill=(v, v + 2, v + 6), width=6)
        d.rounded_rectangle([240, 580, 840, 1860], 30, fill=(125, 127, 133))
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        lit7 = self.t_press < t < self.t_jump
        for i in range(12):
            bx, by = 410 + (i % 2) * 260, 1760 - (i // 2) * 180
            d.ellipse([bx - 80, by - 80, bx + 80, by + 80], fill=(90, 90, 95))
            d.ellipse([bx - 68, by - 68, bx + 68, by + 68], fill=(210, 210, 215))
            col = (255, 160, 40, 255) if (i == 6 and lit7) else None
            if col:
                ed.ellipse([bx - 68, by - 68, bx + 68, by + 68], outline=col, width=12)
            tx = str(i + 1)
            d.text((bx - d.textlength(tx, font=F(64)) / 2, by - 38), tx, font=F(64), fill=(40, 40, 45))
        q = newq((0.45, 0.45, 0.5))
        L_blob(q, 540, 0, 900, (235, 240, 255), 0.7)
        if t > self.t_jump:
            k = np.clip((t - self.t_jump) / 0.4, 0, 1)
            bx, by = 540, 690
            d.ellipse([bx - 80, by - 80, bx + 80, by + 80], fill=(70, 20, 20))
            fl = 1.0 if int(t * 8) % 5 else 0.6
            ed.ellipse([bx - 68, by - 68, bx + 68, by + 68], fill=(int(230 * fl), 25, 25, int(255 * k)))
            ed.text((bx - 40, by - 38), "13", font=F(64), fill=(255, 230, 230, int(255 * k)))
            L_blob(q, bx, by, 300, (255, 30, 30), 1.2 * k * fl)
        if self.t_press - 0.8 < t < self.t_press + 1.2:
            k = 1 - abs(t - self.t_press) / 0.8 if t < self.t_press else 1 - (t - self.t_press) / 1.2
            k = max(0, k)
            fx, fy = 410, 1760 - 3 * 180
            fx = 410
            d.rounded_rectangle([fx - 45, fy + 20 + (1 - k) * 600, fx + 45, H + 200], 45, fill=MIA["skin"])
        return lit(img, q, e)

    def cues(self, out):
        add(out, tone(1500, 0.05, 60), self.t_press, 0.4)
        L = int(2.5 * SR)
        tt = np.arange(L) / SR
        st = (np.sin(2 * np.pi * 220 * tt) + np.sin(2 * np.pi * 233 * tt)) * np.exp(-tt * 0.8) * 0.5
        add(out, st, self.t_jump, 0.5)
        add(out, tone(30, 2.0, 1.5), self.t_jump, 1.0)


# ---- Handy ohne Netz
class Handy13(Scene):
    cam = (1.0, 1.1, 0.5, 0.5, 0.5, 0.45)

    def __init__(self, *a):
        super().__init__(*a)
        hb = s2.Handy(self.s, self.e, self.segs)
        self.bg, self.bokeh = hb.bg, hb.bokeh

    def frame(self, t):
        q = newq((0.25, 0.27, 0.35))
        L_blob(q, 540, 1100, 520, (255, 150, 150), 1.0)
        out = lit(self.bg.copy(), q)
        x0, y0, x1, y1 = 275, 590, 805, 1690
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        ed.rectangle([x0, y0, x1, y1], fill=(25, 8, 10, 255))
        ed.text((x0 + 30, y0 + 22), "Kein Netz", font=F(30), fill=(255, 90, 90, 255))
        ed.text((x1 - 90, y0 + 22), "13%", font=F(28), fill=(220, 220, 220, 255))
        tm = "03:33"
        ed.text(((x0 + x1 - ed.textlength(tm, font=F(160))) / 2, 700), tm, font=F(160), fill=(255, 255, 255, 255))
        sec = ":00"
        ed.text(((x0 + x1 - ed.textlength(sec, font=F(60))) / 2, 880), sec, font=F(60), fill=(255, 120, 120, 255))
        ed.rounded_rectangle([x0 + 22, 1050, x1 - 22, 1210], 30, fill=(240, 240, 245, 230))
        ed.text((x0 + 50, 1070), "SYSTEM", font=F(26), fill=(120, 120, 130, 255))
        ed.multiline_text((x0 + 50, 1110), "Keine Verbindung.\nNur Notrufe möglich.", font=F(32), fill=(10, 10, 15, 255))
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).rounded_rectangle([x0, y0, x1, y1], 46, fill=255)
        scr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        scr.paste(e, (0, 0), mask)
        return Image.alpha_composite(out, scr)

    def cues(self, out):
        k = self.s + 0.3
        i = 0
        while k < self.e - 1.5 and i < 5:
            add(out, tone(3000, 0.03, 100), k, 0.3)
            k += 1.0
            i += 1


# ---- Wohnung mit Sofa
class Wohnung(Scene):
    cam = (1.0, 1.12, 0.5, 0.5, 0.55, 0.45)

    def __init__(self, *a):
        super().__init__(*a)
        self.t_turn = self.segs[2][1] - 0.2

    def frame(self, t):
        img = Image.new("RGB", (W, H), (60, 66, 92))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 1450, W, H], fill=(80, 60, 45))
        d.rectangle([70, 450, 330, 820], fill=(150, 150, 160))
        d.rectangle([85, 465, 315, 805], fill=(20, 25, 50))
        d.rectangle([650, 700, 1000, 1150], fill=(25, 25, 28))
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        noise = (np.random.rand(105, 80) * 200).astype(np.uint8)
        tv = Image.fromarray(noise).resize((320, 420), Image.NEAREST).convert("RGBA")
        e.paste(tv, (665, 715))
        sofa_y = 1250
        turned = t > self.t_turn
        if not turned:
            person(d, 470, 1600, 820, MIA, facing=0, back=True)
        else:
            info = person(d, 470, 1600, 820, MIA, facing=0, mouth="smile")
            black_eyes(d, info)
        d.rounded_rectangle([150, sofa_y, 800, 1560], 50, fill=(95, 45, 50))
        d.rounded_rectangle([110, sofa_y + 120, 200, 1620], 30, fill=(85, 40, 45))
        d.rounded_rectangle([760, sofa_y + 120, 850, 1620], 30, fill=(85, 40, 45))
        q = newq((0.25, 0.27, 0.4))
        fl = 0.8 + 0.4 * random.random()
        L_blob(q, 820, 930, 600, (190, 210, 255), 0.9 * fl)
        return lit(img, q, e)

    def cues(self, out):
        n = int((self.e - self.s) * SR)
        add(out, np.random.randn(n) * 0.03, self.s, 1.0)
        add(out, tone(30, 2.0, 1.5), self.t_turn, 1.0)
        L = int(1.2 * SR)
        tt = np.arange(L) / SR
        add(out, sum(np.sin(2 * np.pi * f * tt) for f in (277, 293, 415)) / 3 * np.exp(-tt * 2.5), self.t_turn, 0.4)


class AndereClose(Scene):
    cam = (1.0, 1.15, 0.5, 0.5, 0.5, 0.45)

    def frame(self, t):
        u = self.u(t)
        img = Image.new("RGB", (W, H), (40, 44, 64))
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        portrait(d, 540, 900, 330, MIA, eyes="black", smile=min(1.0, 0.2 + u * 1.2))
        layer = layer.rotate(-8 * u + math.sin(t * 2) * 2, center=(540, 900), resample=Image.BICUBIC)
        img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
        q = newq((0.3, 0.32, 0.45))
        L_blob(q, 820, 800, 600, (190, 210, 255), 0.9)
        return lit(img, q)

    def cues(self, out):
        L = int(1.6 * SR)
        tt = np.arange(L) / SR
        st = sum(np.sin(2 * np.pi * f * tt * (1 + 0.05 * tt)) for f in (233, 247, 349, 370, 494)) / 5
        add(out, np.tanh((st + 0.6 * np.random.randn(L)) * 2) * np.exp(-tt * 2), self.s + 0.1, 0.6)


class Kueche(Scene):
    cam = (1.0, 1.06, 0.5, 0.5, 0.5, 0.5)
    final = False

    def frame(self, t):
        img = Image.new("RGB", (W, H), (230, 220, 185))
        d = ImageDraw.Draw(img)
        d.rectangle([560, 300, 1000, 900], fill=(250, 250, 250))
        d.rectangle([580, 320, 980, 880], fill=(170, 210, 240))
        d.ellipse([650, 600, 900, 880], fill=(90, 150, 80))
        d.line([(780, 320), (780, 880)], fill=(250, 250, 250), width=12)
        d.rectangle([0, 1500, W, H], fill=(170, 130, 90))
        talking = any(s <= t <= e for (s, e), (_, _, who, _) in zip(self.segs, self.lines) if who == "vater")
        person(d, 790, 1880, 1000, VATER, facing=0, mouth="o" if talking and int(t * 6) % 2 else "smile",
               look=-0.6, arms={-1: (700, 1430), 1: (880, 1430)})
        info = person(d, 290, 1900, 1060, MIA, facing=0, mouth="smile" if self.final else "flat", look=0.6)
        if self.final and int(t * 30) % 60 == 0:
            black_eyes(d, info)
        d.rectangle([520, 1450, W, 1520], fill=(245, 245, 245))
        d.rectangle([600, 1520, 620, H], fill=(200, 200, 200))
        d.rounded_rectangle([640, 1370, 700, 1450], 10, fill=(200, 60, 60))
        q = newq((0.95, 0.93, 0.88))
        L_blob(q, 780, 600, 600, (255, 250, 230), 0.4)
        return lit(img, q)

    def cues(self, out):
        for k in range(6):
            at = self.s + 0.5 + k * (self.e - self.s) / 6
            L = int(0.12 * SR)
            tt = np.arange(L) / SR
            add(out, np.sin(2 * np.pi * (3000 + 1500 * np.sin(tt * 60)) * tt) * np.hanning(L), at, 0.08)


class Kueche5(Kueche):
    final = True


class Spiegel(Scene):
    cam = (1.0, 1.15, 0.5, 0.5, 0.5, 0.4)

    def frame(self, t):
        u = self.u(t)
        img = Image.new("RGB", (W, H), (200, 215, 220))
        d = ImageDraw.Draw(img)
        for x in range(0, W, 90):
            d.line([(x, 0), (x, H)], fill=(170, 185, 190), width=4)
        for y in range(0, H, 90):
            d.line([(0, y), (W, y)], fill=(170, 185, 190), width=4)
        d.rectangle([220, 280, 860, 1200], fill=(150, 150, 155))
        mirror = Image.new("RGB", (620, 900), (120, 135, 140))
        md = ImageDraw.Draw(mirror)
        for x in range(0, 620, 70):
            md.line([(x, 0), (x, 900)], fill=(100, 115, 120), width=3)
        smile = u > 0.55
        info = person(md, 310, 1450, 1250, MIA, facing=0, mouth="smile" if smile else "flat")
        if u > 0.85 and int(t * 20) % 7 == 0:
            black_eyes(md, info)
        img.paste(mirror, (230, 290))
        d.rectangle([150, 1250, 930, 1400], fill=(240, 240, 245))
        person(d, 540, 2500, 1400, MIA, facing=0, back=True)
        q = newq((0.55, 0.58, 0.62))
        fl = 0.5 if (u > 0.5 and int(t * 10) % 6 == 0) else 1.0
        L_blob(q, 540, 150, 800, (255, 250, 235), 0.6 * fl)
        return lit(img, q)

    def cues(self, out):
        for k in range(5):
            add(out, tone(1400 + k * 50, 0.2, 25), self.s + 0.7 + k * 1.3, 0.2)
        at = self.s + (self.e - self.s) * 0.55
        add(out, tone(32, 2.0, 1.5), at, 1.0)


class BrandtWhg(Scene):
    cam = (1.0, 1.08, 0.5, 0.5, 0.5, 0.5)
    talking = False

    def __init__(self, *a):
        super().__init__(*a)
        rnd = random.Random(21)
        img = Image.new("RGB", (W, H), (70, 85, 70))
        d = ImageDraw.Draw(img)
        pins = []
        for _ in range(26):
            w, h = rnd.randint(130, 220), rnd.randint(150, 240)
            x, y = rnd.randint(-40, W - 100), rnd.randint(150, 1150)
            card = Image.new("RGBA", (w, h), (225, 215, 180, 255))
            cd = ImageDraw.Draw(card)
            cd.text((10, 8), "VERMISST", font=F(int(w / 7)), fill=(30, 30, 30))
            cd.rectangle([10, 40, w // 2, h // 2 + 20], fill=(150, 145, 130))
            for k in range(6):
                cd.line([(w // 2 + 10, 45 + k * 18), (w - 10, 45 + k * 18)], fill=(120, 115, 100), width=4)
            card = card.rotate(rnd.uniform(-10, 10), expand=True)
            img.paste(card, (x, y), card)
            pins.append((x + 30, y + 15))
        for i in range(len(pins) - 1):
            if rnd.random() < 0.5:
                d.line([pins[i], pins[rnd.randrange(len(pins))]], fill=(200, 30, 30), width=3)
        d.rectangle([0, 1500, W, H], fill=(70, 50, 40))
        self.bg = img

    def frame(self, t):
        img = self.bg.copy()
        d = ImageDraw.Draw(img)
        talk = self.talking and int(t * 6) % 2
        person(d, 260, 1880, 1050, MIA, facing=0, mouth="flat", eyes="wide" if self.talking else "open", look=0.7)
        d.rounded_rectangle([560, 1150, 1040, 1800], 60, fill=(110, 60, 40))
        person(d, 800, 1720, 950, BRANDT, facing=0, mouth="o" if talk else "flat", look=-0.5,
               arms={-1: (700, 1420), 1: (900, 1420)})
        d.rounded_rectangle([540, 1380, 640, 1800], 40, fill=(100, 55, 38))
        d.rounded_rectangle([960, 1380, 1060, 1800], 40, fill=(100, 55, 38))
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        ed.polygon([(460, 1000), (560, 1000), (540, 920), (480, 920)], fill=(255, 210, 140, 255))
        q = newq((0.3, 0.32, 0.36))
        L_blob(q, 510, 1050, 600, (255, 210, 140), 1.0)
        return lit(img, q, e)


class BrandtWhg2(BrandtWhg):
    talking = True


class Zeitung(Scene):
    cam = (1.05, 1.2, 0.5, 0.5, 0.5, 0.5)

    def frame(self, t):
        img = Image.new("RGB", (W, H), (40, 45, 40))
        idx = 0 if t < self.segs[1][0] else 1
        third = t > self.segs[-1][0] + 1.0
        data = [("2000", "Lisa Brandt (16)", MIA | dict(hair=(150, 100, 50))),
                ("2013", "Jonas Kern (14)", dict(VATER, hair=(40, 30, 20), glasses=False, body=(60, 120, 60)))][idx]
        paper = Image.new("RGB", (900, 1250), (225, 212, 170))
        pd = ImageDraw.Draw(paper)
        pd.text((40, 30), "STADTANZEIGER", font=F(70), fill=(30, 30, 30))
        pd.line([(40, 120), (860, 120)], fill=(30, 30, 30), width=5)
        pd.text((40, 150), "VERMISST", font=F(110), fill=(20, 20, 20))
        pd.text((640, 40), data[0], font=F(70), fill=(140, 20, 20))
        pd.rectangle([40, 300, 420, 760], fill=(170, 165, 150))
        person(pd, 230, 1150, 900, data[2], facing=0, mouth="flat")
        pd.rectangle([40, 760, 420, 1250], fill=(225, 212, 170))
        pd.text((450, 310), data[1], font=F(40), fill=(20, 20, 20))
        pd.multiline_text((450, 380), "zuletzt gesehen im\nHochhaus Linden-\nstraße 13, gegen\n3:33 Uhr nachts.\nDie Polizei bittet\num Hinweise.",
                          font=F(34, False), fill=(40, 40, 40), spacing=12)
        for k in range(10):
            pd.line([(40, 820 + k * 40), (860, 820 + k * 40)], fill=(150, 140, 110), width=10)
        arr = np.asarray(paper, np.float32)
        arr *= 0.85 + 0.15 * np.random.RandomState(idx).rand(*arr.shape[:2])[..., None]
        paper = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).rotate(2 - idx * 4, expand=True, fillcolor=(40, 45, 40))
        paper = paper.resize((int(paper.width * 0.82), int(paper.height * 0.82)))
        img.paste(paper, (100, 560))
        if third:
            d = ImageDraw.Draw(img)
            k = np.clip((t - (self.segs[-1][0] + 1.0)) / 0.3, 0, 1)
            d.rounded_rectangle([150, 1520, 930, 1730], 20, outline=(200, 20, 20), width=12)
            d.text((195, 1545), "2026 ???", font=F(130), fill=(int(200 * k), 20, 20))
        q = newq((0.6, 0.6, 0.55))
        L_blob(q, 540, 700, 700, (255, 220, 160), 0.6)
        return lit(img, q)

    def cues(self, out):
        for at in (self.s + 0.2, self.segs[1][0] - 0.2):
            add(out, step(0.5, 3) * 0.6, at, 0.5)
        add(out, tone(32, 2.0, 1.5), self.segs[-1][0] + 1.0, 1.0)


class Spion4(Scene):
    N = 960

    def __init__(self, *a):
        super().__init__(*a)
        self.fy, self.fx, self.fr = s3.make_fisheye(self.N)
        self.t_show = self.segs[1][0] - 0.2

    def frame(self, t):
        n = self.N
        img = corridor("normal", t).resize((n, int(n * H / W))).crop((0, 300, n, 300 + n))
        if t > self.t_show:
            fig = Image.new("RGBA", (n, n), (0, 0, 0, 0))
            fd = ImageDraw.Draw(fig)
            wave_ = math.sin(t * 7) * 60
            info = person(fd, n / 2, n * 1.3, n * 1.0, MIA, facing=0, mouth="smile",
                          arms={1: (n / 2 + 260 + wave_, n * 0.25)})
            black_eyes(fd, info)
            img.paste(fig, (0, 0), fig)
        arr = np.asarray(img, np.float32)[self.fy, self.fx]
        arr *= (np.clip(1.15 - self.fr ** 2 * 0.9, 0, 1) * 0.8)[..., None]
        out = Image.new("RGB", (W, H), (0, 0, 0))
        mask = Image.new("L", (n, n), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, n, n], fill=255)
        out.paste(Image.fromarray(arr.clip(0, 255).astype(np.uint8)), ((W - n) // 2, (H - n) // 2 + 80),
                  mask.filter(ImageFilter.GaussianBlur(10)))
        return out.convert("RGBA")

    def cues(self, out):
        add(out, tone(1200, 0.6, 4) + tone(950, 0.6, 4), self.s + 0.3, 0.3)
        bt = self.s + 1.0
        while bt < self.e:
            add(out, tone(48, 0.12, 30), bt, 0.7)
            add(out, tone(48, 0.12, 30), bt + 0.15, 0.45)
            bt += 0.55
        add(out, tone(30, 2.0, 1.5), self.t_show, 1.1)


class FinalFace(Scene):
    cam = (1.0, 1.3, 0.5, 0.5, 0.5, 0.45)

    def frame(self, t):
        img = Image.new("RGB", (W, H), (200, 195, 170))
        d = ImageDraw.Draw(img)
        black = t > self.e - 0.8
        portrait(d, 540, 900, 330, MIA, eyes="black" if black else "normal", smile=0.4 if not black else 1.0)
        q = newq((0.85, 0.83, 0.78))
        return lit(img, q)

    def cues(self, out):
        L = int(1.5 * SR)
        tt = np.arange(L) / SR
        st = sum(np.sin(2 * np.pi * f * tt) for f in (233, 247, 370, 494)) / 4
        add(out, np.tanh((st + 0.7 * np.random.randn(L)) * 2) * np.exp(-tt * 2), self.e - 0.8, 0.7)


SCENES = dict(hochhaus=Hochhaus, hochhaus5=Hochhaus5, hochhaus5b=Hochhaus5b, flur_brandt=FlurBrandt,
              korridor13=Korridor13, korridor13b=Korridor13b, flur_final=FlurFinal, aufzug1=Aufzug1,
              aufzug1b=Aufzug1b, aufzug2=Aufzug2, aufzug3=Aufzug3, falle=Falle, panel=Panel, handy13=Handy13,
              wohnung=Wohnung, andere_close=AndereClose, kueche=Kueche, kueche5=Kueche5, spiegel=Spiegel,
              brandt_whg=BrandtWhg, brandt_whg2=BrandtWhg2, zeitung=Zeitung, spion4=Spion4,
              final_face=FinalFace, titel=Karte, folgt=Karte)
GLITCH = ("andere_close", "wohnung", "aufzug3", "spion4", "falle", "final_face", "titel", "folgt")


# ------------------------------------------------------------------ Stimmen
def voice_fx(x, who):
    tt = lambda n: np.arange(n) / SR
    if who == "erz":
        x = reverb(resample(x, 0.9), 0.9)
    elif who == "mia":
        x = reverb(resample(x, 1.22), 0.7)
    elif who in ("andere", "andere_schrei"):
        y = resample(x, 1.22)
        y = y + 0.6 * np.roll(y, 600) * np.sin(2 * np.pi * 31 * tt(len(y)))
        y = np.tanh(y / max(1e-6, np.abs(y).max()) * (2.0 if who == "andere" else 5.0))
        x = reverb(y, 1.3)
    elif who == "brandt":
        y = resample(x, 0.86)
        y = y * (1 + 0.18 * np.sin(2 * np.pi * 5.5 * tt(len(y))))
        x = reverb(y, 0.5)
    elif who == "vater":
        x = reverb(resample(x, 1.02), 0.35)
    peak = 1.0 if who == "andere_schrei" else 0.85
    return x / max(1e-6, np.abs(x).max()) * peak


def make_voices(lines, part):
    tmp = f"_tmp_voice_p{part}"
    os.makedirs(tmp, exist_ok=True)
    ok = ms.tts_piper("Test", f"{tmp}/t.wav")
    out = []
    for i, (_, text, who, _) in enumerate(lines):
        if not text or not ok:
            out.append(None)
            continue
        spoken = text.replace("Neiiin!", "Nein! Nein!")
        p = f"{tmp}/l{i:02d}.wav"
        ms.tts_piper(spoken, p)
        out.append(voice_fx(ms.load_wav(p), who))
    return out


# ------------------------------------------------------------------ Zeitplan / Rendern
def timeline(part, voices):
    lines = PARTS[part][1]
    segs, t, prev = [], 0.0, None
    for (scene, text, who, style), v in zip(lines, voices):
        if not text:
            d = CARD_DUR[scene]
        else:
            d = len(v) / SR - 0.55 if v is not None else max(1.4, len(text) / 15)
        if prev is not None and scene != prev and text:
            t += 0.45
        segs.append([scene, t, t + d, text, who, style])
        t += d + (0.35 if text else 0.0)
        prev = scene
    dur = t + 0.3
    groups = []
    for i, sg in enumerate(segs):
        if not groups or groups[-1][0] != sg[0]:
            groups.append([sg[0], sg[1] if not groups else sg[1] - (0.4 if sg[3] else 0), [], []])
        groups[-1][2].append((sg[1], sg[2]))
        groups[-1][3].append(lines[i])
    objs = []
    for i, (n, start, sg, ln) in enumerate(groups):
        end = groups[i + 1][1] if i + 1 < len(groups) else dur
        cls = SCENES[n]
        if cls is Karte:
            o = Karte(start, end, sg)
            o.part, o.kind = part, n
        else:
            o = cls.__new__(cls)
            o.lines = ln
            o.__init__(start, end, sg)
        objs.append((n, o))
    return segs, objs, dur


SUBCOL = {"normal": (235, 235, 235), "mia": (255, 215, 90), "andere": (255, 80, 80), "brandt": (160, 200, 255),
          "vater": (170, 235, 170), "whisper": (255, 60, 60), "scream": (255, 30, 30)}


SUB_REPLACE = [("drei Uhr dreiunddreißig", "3:33"), ("drei Uhr zweiunddreißig", "3:32"),
               ("Zweitausenddreizehn", "2013"), ("zweitausendsechsundzwanzig", "2026"),
               ("Zweitausend.", "2000."), ("Lisa Brandt, sechzehn", "Lisa Brandt (16)"),
               ("Jonas Kern, vierzehn", "Jonas Kern (14)")]


def draw_sub(img, text, style, alpha):
    for a, b in SUB_REPLACE:
        text = text.replace(a, b)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if style == "scream":
        text = text.upper()
    f = F(110) if style in ("scream", "whisper") else F(56)
    lines = wrap(d, text, f, W - 130)
    lh = f.size + 16
    sx, sy = (random.randint(-10, 10), random.randint(-10, 10)) if style in ("scream", "andere") else (0, 0)
    a = int(255 * alpha)
    for i, line in enumerate(lines):
        tw = d.textlength(line, font=f)
        d.text(((W - tw) / 2 + sx, 250 + i * lh + sy), line, font=f, fill=SUBCOL[style] + (a,), stroke_width=6,
               stroke_fill=(0, 0, 0, a))
    return Image.alpha_composite(img, layer)


def render(t, segs, objs, dur):
    idx = max(i for i, (_, o) in enumerate(objs) if o.s <= t or i == 0)
    name, sc = objs[idx]
    img = sc.frame(t).convert("RGBA")
    if name not in ("titel", "folgt"):
        img = s2.camera(img, sc, t)
    arr = np.asarray(img.convert("RGB"), np.float32)
    g = arr.mean(axis=2, keepdims=True)
    arr = arr * 0.6 + g * 0.4
    arr *= np.array([0.93, 1.0, 0.92], np.float32)
    arr *= base.VIGNETTE ** 1.3
    grain = np.random.normal(0, 10, (H // 3, W // 3, 1)).astype(np.float32)
    arr += np.repeat(np.repeat(grain, 3, 0), 3, 1)[:H, :W]
    if name in GLITCH and random.random() < 0.08:
        for _ in range(random.randint(2, 5)):
            y = random.randint(0, H - 80)
            h = random.randint(10, 70)
            arr[y:y + h] = np.roll(arr[y:y + h], random.randint(-70, 70), axis=1)
            arr[y:y + h, :, 0] *= 1.4
    fade = min(1.0, (t - sc.s) / 0.35) if idx > 0 else min(1.0, t / 0.5)
    if idx + 1 < len(objs):
        fade = min(fade, (sc.e - t) / 0.3)
    else:
        fade = min(fade, (dur - t) / 0.6)
    arr *= max(0.0, fade)
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
    for _, s, e, text, who, style in segs:
        if text and s - 0.1 <= t <= e + 0.3:
            a = max(0.0, min(1.0, (t - s + 0.1) / 0.2, (e + 0.3 - t) / 0.2))
            img = draw_sub(img, text, style, a)
    return img.convert("RGB")


def build_audio(segs, objs, voices, dur, path):
    n = int(SR * dur)
    t = np.arange(n) / SR
    out = np.zeros(n)
    env = np.clip(t / 2, 0, 1)
    for f, a in ((41.2, 0.15), (43.65, 0.12), (82.4, 0.05), (87.3, 0.04)):
        out += a * np.sin(2 * np.pi * f * t + 0.4 * np.sin(2 * np.pi * 0.07 * t)) * env
    out += np.convolve(np.random.randn(n), np.ones(500) / 500, mode="same") * 0.6 * env
    for name, o in objs:
        if hasattr(o, "cues"):
            o.cues(out)
    out *= 0.55
    for (_, s, _, text, who, _), v in zip(segs, voices):
        if v is not None:
            add(out, v, s, 1.0)
    out *= np.clip((dur - t) / 0.6, 0, 1)
    out = np.tanh(out * 1.1) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def make_part(part):
    random.seed(part)
    np.random.seed(part)
    voices = make_voices(PARTS[part][1], part)
    segs, objs, dur = timeline(part, voices)
    out = f"serie_part{part}.mp4"
    print(f"Part {part}: {dur:.1f} s", flush=True)
    wav = f"_story_serie{part}_audio.wav"
    build_audio(segs, objs, voices, dur, wav)
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "30", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        p.stdin.write(render(i / FPS, segs, objs, dur).tobytes())
    p.stdin.close()
    p.wait()
    os.remove(wav)
    import shutil
    shutil.rmtree(f"_tmp_voice_p{part}", ignore_errors=True)
    print("Fertig:", out, flush=True)


if __name__ == "__main__":
    for a in sys.argv[1:] or ["1", "2", "3", "4", "5"]:
        make_part(int(a))
