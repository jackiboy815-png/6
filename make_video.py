#!/usr/bin/env python3
"""Erzeugt ein TikTok-Video im "In dieser Stadt..."-Stil (1080x1920, 30 fps).

Benutzung:  python3 make_video.py   ->  in_dieser_stadt.mp4
Benötigt:   Python 3, numpy, Pillow, ffmpeg
"""
import math
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 30
DUR = 18.0
N = int(FPS * DUR)
SR = 44100
OUT = "in_dieser_stadt.mp4"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

random.seed(7)
np.random.seed(7)

# ---------------------------------------------------------------- Szenen-Text
# (start, ende, text, stil)
CAPTIONS = [
    (0.3, 3.2, "In dieser Stadt\nhaben alle nachts Angst.", "big"),
    (3.4, 6.0, "Nach 23 Uhr\ngeht niemand mehr raus.", "big"),
    (6.2, 8.8, "Man sagt, wer nachts\nallein unterwegs ist…", "big"),
    (9.0, 11.2, "…hört plötzlich Schritte.", "big"),
    (11.4, 12.6, "Schlurf.\nSchlurf.", "big"),
    (13.1, 16.0, "„WEISST DU EIGENTLICH,\nWIE SPÄT ES IST?!“", "scream"),
    (16.0, 18.0, "Die Legende: Mama\nmit Hausschuh", "small"),
]
SCARE_T = 13.0  # Zeitpunkt des Jumpscares

# ---------------------------------------------------------------- Hintergrund


def gradient_sky():
    y = np.linspace(0, 1, H)[:, None]
    top = np.array([4, 6, 18])
    bot = np.array([28, 22, 48])
    sky = top + (bot - top) * (y ** 1.4)[..., None]
    sky = np.repeat(sky, W, axis=1)
    return sky.astype(np.float32)


def build_city():
    sky = gradient_sky()
    img = Image.fromarray(sky.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    # Sterne
    for _ in range(220):
        x, yy = random.randrange(W), random.randrange(int(H * 0.55))
        b = random.randint(80, 200)
        d.point((x, yy), fill=(b, b, b + 20))
    # Mond
    moon = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    md = ImageDraw.Draw(moon)
    mx, my, mr = 780, 330, 95
    for r in range(260, mr, -6):
        a = int(18 * (1 - (r - mr) / (260 - mr)))
        md.ellipse((mx - r, my - r, mx + r, my + r), fill=(200, 200, 255, a))
    md.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(225, 225, 235, 255))
    md.ellipse((mx - mr + 40, my - mr - 15, mx + mr + 40, my + mr - 15), fill=(0, 0, 0, 0))
    img = Image.alpha_composite(img.convert("RGBA"), moon)
    d = ImageDraw.Draw(img)

    windows = []  # (x0,y0,x1,y1) für flackernde Fenster
    # hintere Reihe
    x = -20
    while x < W:
        bw = random.randint(70, 150)
        bh = random.randint(450, 900)
        top = int(H * 0.78) - bh
        d.rectangle((x, top, x + bw, H), fill=(14, 13, 26))
        x += bw + random.randint(-10, 8)
    # vordere Reihe mit Fenstern
    x = -30
    while x < W:
        bw = random.randint(120, 230)
        bh = random.randint(350, 750)
        top = int(H * 0.86) - bh
        d.rectangle((x, top, x + bw, H), fill=(7, 7, 14))
        if random.random() < 0.4:  # Antenne
            ax = x + bw // 2
            d.line((ax, top, ax, top - 60), fill=(7, 7, 14), width=4)
        for wy in range(top + 25, int(H * 0.84), 48):
            for wx in range(x + 18, x + bw - 25, 38):
                if random.random() < 0.18:
                    windows.append((wx, wy, wx + 20, wy + 28))
                    d.rectangle((wx, wy, wx + 20, wy + 28), fill=(255, 196, 90))
                else:
                    d.rectangle((wx, wy, wx + 20, wy + 28), fill=(16, 16, 28))
        x += bw + random.randint(0, 15)
    # Straße
    d.rectangle((0, int(H * 0.86), W, H), fill=(10, 10, 14))
    for sx in range(0, W, 140):
        d.rectangle((sx, int(H * 0.93), sx + 70, int(H * 0.935)), fill=(60, 60, 60))
    # Laterne
    lx = 210
    d.rectangle((lx - 7, int(H * 0.52), lx + 7, int(H * 0.87)), fill=(20, 20, 24))
    d.line((lx, int(H * 0.52), lx + 90, int(H * 0.52)), fill=(20, 20, 24), width=10)
    return img.convert("RGB"), windows, (lx + 90, int(H * 0.52) + 12)


CITY, WINDOWS, LAMP = build_city()
CITY_NP = np.asarray(CITY).astype(np.float32)

# Lichtkegel der Laterne vorberechnen
yy, xx = np.mgrid[0:H, 0:W]
lx, ly = LAMP
cone_dx = np.abs(xx - lx)
cone_w = np.clip((yy - ly) * 0.55, 1, None)
cone = np.where(yy > ly, np.clip(1 - cone_dx / cone_w, 0, 1) * np.clip(1 - (yy - ly) / (H - ly), 0.25, 1), 0)
glow = np.exp(-((xx - lx) ** 2 + (yy - ly) ** 2) / (2 * 45 ** 2))
LIGHT = (cone * 0.55 + glow * 1.2).astype(np.float32)[..., None] * np.array([255, 210, 130], np.float32)

# Vignette
r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
VIGNETTE = np.clip(1.15 - 0.55 * r ** 2, 0, 1).astype(np.float32)[..., None]

# Nebel-Textur (breit, scrollt)
fog_small = np.random.rand(40, 120).astype(np.float32)
FOG = np.asarray(Image.fromarray((fog_small * 255).astype(np.uint8)).resize((W * 2, 600), Image.BICUBIC)
                 .filter(ImageFilter.GaussianBlur(40))).astype(np.float32) / 255.0
FOG *= np.sin(np.linspace(0, np.pi, FOG.shape[0]))[:, None] ** 2
del xx, yy

# Silhouette (eigene Figur: Person im Bademantel mit Hausschuh)


def silhouette(scale):
    s = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    cx, base = W // 2, int(H * 0.90)
    k = scale
    def P(x, y):
        return (cx + x * k, base - y * k)
    # Körper / Bademantel
    d.polygon([P(-150, 0), P(150, 0), P(110, 520), P(-110, 520)], fill=(0, 0, 0, 255))
    # Schultern
    d.ellipse([P(-150, 640)[0], P(0, 640)[1], P(150, 0)[0], P(0, 430)[1]], fill=(0, 0, 0, 255))
    # Kopf
    d.ellipse([P(-80, 0)[0], P(0, 820)[1], P(80, 0)[0], P(0, 640)[1]], fill=(0, 0, 0, 255))
    # Lockenwickler
    for i, ox in enumerate((-60, -20, 20, 60)):
        d.ellipse([P(ox - 22, 0)[0], P(0, 860 - abs(ox) * 0.4)[1], P(ox + 22, 0)[0], P(0, 815 - abs(ox) * 0.4)[1]],
                  fill=(0, 0, 0, 255))
    # erhobener Arm mit Hausschuh
    d.line([P(120, 560), P(250, 700), P(280, 860)], fill=(0, 0, 0, 255), width=int(55 * k))
    d.ellipse([P(220, 0)[0], P(0, 1010)[1], P(345, 0)[0], P(0, 850)[1]], fill=(0, 0, 0, 255))
    # leuchtende Augen
    for ex in (-30, 30):
        x0, y0 = P(ex - 14, 745)
        x1, y1 = P(ex + 14, 725)
        d.ellipse([x0, y0, x1, y1], fill=(255, 40, 30, 255))
    return s


def font(path, size):
    return ImageFont.truetype(path, size)


F_BIG = font(FONT_B, 72)
F_SCREAM = font(FONT_B, 76)
F_SMALL = font(FONT_B, 62)
F_UI = font(FONT_R, 34)
F_UI_B = font(FONT_B, 36)


def draw_caption(img, text, style, alpha, t):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = {"big": F_BIG, "scream": F_SCREAM, "small": F_SMALL}[style]
    lines = text.split("\n")
    lh = f.size + 22
    total = lh * len(lines)
    y0 = int(H * 0.30) - total // 2 if style != "small" else int(H * 0.62)
    shake = (random.randint(-12, 12), random.randint(-12, 12)) if style == "scream" else (0, 0)
    for i, line in enumerate(lines):
        tw = d.textlength(line, font=f)
        x = (W - tw) / 2 + shake[0]
        y = y0 + i * lh + shake[1]
        if style == "small":
            pad = 16
            d.rounded_rectangle((x - pad, y - 8, x + tw + pad, y + f.size + 14), 14,
                                fill=(255, 255, 255, int(235 * alpha)))
            d.text((x, y), line, font=f, fill=(0, 0, 0, int(255 * alpha)))
        else:
            col = (255, 40, 40) if style == "scream" else (255, 255, 255)
            d.text((x, y), line, font=f, fill=col + (int(255 * alpha),),
                   stroke_width=6, stroke_fill=(0, 0, 0, int(255 * alpha)))
    return Image.alpha_composite(img, layer)


def caption_alpha(t, s, e):
    if t < s or t > e:
        return 0.0
    return min(1.0, (t - s) / 0.25, (e - t) / 0.25)


def render_frame(i):
    t = i / FPS
    # langsamer Zoom-In
    z = 1.0 + 0.06 * (t / DUR)
    if t >= SCARE_T:
        z += 0.08 * math.exp(-(t - SCARE_T) * 3)
    frame = CITY_NP.copy()

    # Laternen-Flackern
    flick = 1.0
    if 4 < t < 13:
        flick = 0.0 if (int(t * 13) % 17 in (0, 3) or (9 < t < 11 and int(t * 20) % 5 == 0)) else 1.0
    if 11.0 < t < SCARE_T:
        flick = 0.0  # Licht aus vor dem Jumpscare
    frame += LIGHT * flick

    # Fenster gehen nach und nach aus
    off_frac = min(1.0, max(0.0, (t - 2.5) / 8.0))
    nwin = len(WINDOWS)
    for k, (x0, y0, x1, y1) in enumerate(WINDOWS):
        if k / max(1, nwin) < off_frac:
            frame[y0:y1, x0:x1] = (16, 16, 28)

    # Nebel
    off = int((t * 40) % W)
    fog = FOG[:, off:off + W]
    fy = H - fog.shape[0] - 60
    frame[fy:fy + fog.shape[0]] += (fog[..., None] * np.array([70, 70, 95], np.float32)) * 0.8

    # Dunkler werdend
    darken = 1.0 - 0.35 * min(1.0, t / 12.0)
    frame *= VIGNETTE * darken

    # Filmkorn
    grain = np.random.normal(0, 9, (H // 4, W // 4, 1)).astype(np.float32)
    frame += np.repeat(np.repeat(grain, 4, 0), 4, 1)

    img = Image.fromarray(frame.clip(0, 255).astype(np.uint8)).convert("RGBA")

    # Silhouette nach dem Jumpscare
    if t >= SCARE_T - 0.05:
        sc = 1.0 + min(1.0, (t - SCARE_T) * 6) * 0.35
        sil = silhouette(sc)
        img = Image.alpha_composite(img, sil)
    elif 9.0 < t < 11.0 and int(t * 6) % 3 == 0:
        # kurzer Schatten-Blitz in der Ferne
        sil = silhouette(0.35)
        img = Image.alpha_composite(img, sil)

    # Zoom
    if z != 1.0:
        cw, ch = int(W / z), int(H / z)
        x0, y0 = (W - cw) // 2, (H - ch) // 2
        img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR)

    # roter Blitz beim Scare
    if SCARE_T <= t < SCARE_T + 0.35:
        a = int(160 * (1 - (t - SCARE_T) / 0.35))
        img = Image.alpha_composite(img, Image.new("RGBA", (W, H), (200, 0, 0, a)))

    for s, e, text, style in CAPTIONS:
        a = caption_alpha(t, s, e)
        if a > 0:
            img = draw_caption(img, text, style, a, t)

    return img.convert("RGB")


# ---------------------------------------------------------------- Audio


def make_audio(path):
    n = int(SR * DUR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float64)
    # Drone
    env = np.clip(t / 2, 0, 1)
    for f, a in ((55, 0.22), (55 * 1.5 * 1.006, 0.08), (82.4 * 0.997, 0.10), (110.6, 0.05)):
        out += a * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.13 * t)) * env
    # Rauschen-Wind
    noise = np.random.randn(n)
    k = np.ones(400) / 400
    wind = np.convolve(noise, k, mode="same")
    out += wind * 0.9 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * t))
    # Herzschlag (beschleunigt)
    beat_t = 1.0
    while beat_t < SCARE_T - 0.2:
        bpm = 60 + 70 * (beat_t / SCARE_T)
        for dt, amp in ((0, 0.7), (0.16, 0.45)):
            s = int((beat_t + dt) * SR)
            L = int(0.12 * SR)
            if s + L < n:
                tt = np.arange(L) / SR
                out[s:s + L] += amp * np.sin(2 * np.pi * 48 * tt) * np.exp(-tt * 30)
        beat_t += 60 / bpm
    # Schritte "Schlurf"
    for st in (9.2, 9.9, 10.6, 11.4, 12.0, 12.6):
        s = int(st * SR)
        L = int(0.28 * SR)
        nn = np.random.randn(L) * np.hanning(L)
        nn = np.convolve(nn, np.ones(8) / 8, mode="same")
        out[s:s + L] += nn * 0.35 * (0.6 + st / 20)
    # Stille kurz vor Scare
    sil = (t > SCARE_T - 0.4) & (t < SCARE_T)
    out[sil] *= 0.08
    # Jumpscare-Sting
    s = int(SCARE_T * SR)
    L = int(1.6 * SR)
    tt = np.arange(L) / SR
    sting = np.zeros(L)
    for f in (311, 330, 466, 622, 659, 988):
        sting += np.sin(2 * np.pi * f * tt * (1 - 0.05 * tt))
    sting = sting / 6 + 0.6 * np.random.randn(L)
    sting *= np.exp(-tt * 2.2)
    out[s:s + L] += sting * 0.9
    # Comedy-"Plopp" bei der Auflösung
    s = int(16.0 * SR)
    L = int(0.25 * SR)
    tt = np.arange(L) / SR
    out[s:s + L] += 0.5 * np.sin(2 * np.pi * (900 - 2400 * tt) * tt) * np.exp(-tt * 12)
    # Fade out
    out *= np.clip((DUR - t) / 0.8, 0, 1)
    out = np.tanh(out * 1.2) * 0.85
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    make_audio("_audio.wav")
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "_audio.wav",
           "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(N):
        p.stdin.write(render_frame(i).tobytes())
        if i % 60 == 0:
            print(f"Frame {i}/{N}", flush=True)
    p.stdin.close()
    p.wait()
    import os
    os.remove("_audio.wav")
    print("Fertig:", OUT)


if __name__ == "__main__":
    main()
