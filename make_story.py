#!/usr/bin/env python3
"""Story-Version von "In dieser Stadt..." mit Erzählerstimme.

Benutzung:  python3 make_story.py   ->  in_dieser_stadt_story.mp4

Stimme (wird in dieser Reihenfolge gesucht):
  1. Eigene Aufnahmen: stimme/01.wav, stimme/02.wav, ... (eine Datei pro Satz unten)
  2. Piper-TTS:  pip install piper-tts  + deutsches Stimmmodell, Pfad per
                 Umgebungsvariable PIPER_MODEL=/pfad/de_DE-thorsten-medium.onnx
  3. espeak-ng (falls installiert, klingt roboterhaft)
  4. Keine Stimme -> nur Untertitel, Musik und Effekte
"""
import math
import os
import random
import shutil
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import make_video as base  # Stadt, Licht, Nebel, Silhouette

W, H, FPS, SR = base.W, base.H, base.FPS, 44100
OUT = "in_dieser_stadt_story.mp4"

# (Sprechtext, Stil)  Stil: normal | scream | end
STORY = [
    ("In dieser Stadt haben alle nachts Angst.", "normal"),
    ("Seit Jahren erzählt man sich dieselbe Geschichte.", "normal"),
    ("Jede Nacht, genau um dreiundzwanzig Uhr siebenundvierzig, gehen die Lichter aus. Eins nach dem anderen.", "normal"),
    ("Wer dann noch draußen ist, hört ein leises Geräusch. Schlurf. Schlurf.", "normal"),
    ("Letzte Woche wollte Jonas das nicht glauben. Er blieb einfach länger draußen.", "normal"),
    ("Um dreiundzwanzig Uhr sechsundvierzig vibrierte sein Handy. Zwölf verpasste Anrufe.", "normal"),
    ("Um dreiundzwanzig Uhr siebenundvierzig flackerte die Laterne. Dann wurde es dunkel.", "normal"),
    ("Die Schritte kamen näher. Schlurf. Schlurf. Und dann stand sie direkt hinter ihm.", "normal"),
    ("WEISST DU EIGENTLICH, WIE SPÄT ES IST?!", "scream"),
    ("Jonas hat seitdem Hausarrest. Geht nachts nicht raus.", "end"),
]
# Untertitel dürfen Ziffern zeigen, die Stimme liest Wörter
SUB_REPLACE = {
    "dreiundzwanzig Uhr siebenundvierzig": "23:47",
    "dreiundzwanzig Uhr sechsundvierzig": "23:46",
}
GAP = 0.45  # Pause zwischen Sätzen
SCARE_IDX = 8

# ---------------------------------------------------------------- Stimme


def load_wav(path):
    with wave.open(path, "rb") as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype={1: np.int8, 2: np.int16, 4: np.int32}[sw])
    x = data.astype(np.float64).reshape(-1, ch).mean(axis=1) / float(2 ** (8 * sw - 1))
    if sr != SR:  # einfache Resampling-Interpolation
        n = int(len(x) * SR / sr)
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
    return x


def tts_piper(text, path):
    model = os.environ.get("PIPER_MODEL")
    if not model or not os.path.exists(model):
        return False
    try:
        from piper import PiperVoice
    except ImportError:
        return False
    global _PIPER
    if _PIPER is None:
        _PIPER = PiperVoice.load(model)
    voice = _PIPER
    with wave.open(path, "wb") as wf:
        if hasattr(voice, "synthesize_wav"):
            try:
                from piper import SynthesisConfig
                cfg = SynthesisConfig(length_scale=float(os.environ.get("PIPER_SPEED", "1.15")))
                voice.synthesize_wav(text, wf, syn_config=cfg)
            except ImportError:
                voice.synthesize_wav(text, wf)
        else:
            voice.synthesize(text, wf)
    return True


_PIPER = None


def speak_text(text, style):
    """Text so umformen, dass die Stimme ihn gut vorliest (kein Buchstabieren)."""
    if style == "scream":
        return "Weißt du eigentlich, wie spät es ist?!"
    return text


def tts_espeak(text, path):
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        return False
    subprocess.run([exe, "-v", "de", "-s", "140", "-p", "30", "-w", path, text], check=True)
    return True


def get_voice_lines():
    """Liefert Liste von Audio-Arrays (oder None) und den Namen der Quelle."""
    os.makedirs("_tmp_voice", exist_ok=True)
    own = [f"stimme/{i + 1:02d}.wav" for i in range(len(STORY))]
    if all(os.path.exists(p) for p in own):
        return [load_wav(p) for p in own], "eigene Aufnahmen"
    for name, fn in (("Piper", tts_piper), ("espeak-ng", tts_espeak)):
        p = "_tmp_voice/test.wav"
        if fn("Test", p):
            lines = []
            for i, (text, style) in enumerate(STORY):
                p = f"_tmp_voice/{i:02d}.wav"
                fn(speak_text(text, style), p)
                lines.append(load_wav(p))
            return lines, name
    return [None] * len(STORY), None


def spooky(x, scream=False):
    """Etwas tiefer + Hall, damit die Stimme unheimlich klingt."""
    if x is None:
        return None
    if not scream:
        rate = 0.93  # leicht tiefer und langsamer
        x = np.interp(np.arange(0, len(x) - 1, rate), np.arange(len(x)), x)
    else:
        # höher, schneller und übersteuert -> klingt wie Schreien
        x = np.interp(np.arange(0, len(x) - 1, 1.12), np.arange(len(x)), x)
        x = np.tanh(x / max(1e-6, np.abs(x).max()) * 4.0)
    y = np.concatenate([x, np.zeros(int(SR * 0.6))])
    dry = y.copy()
    for d, a in ((0.07, 0.35), (0.13, 0.25), (0.23, 0.15), (0.37, 0.08)):
        k = int(d * SR)
        y[k:] += a * dry[:-k]
    y /= max(1e-6, np.abs(y).max())
    return y * (1.0 if scream else 0.8)


def est_duration(text):
    return max(1.6, len(text) / 15.0)


# ---------------------------------------------------------------- Zeitplan


def build_timeline(voices):
    segs, t = [], 0.6
    for (text, style), v in zip(STORY, voices):
        d = len(v) / SR - 0.5 if v is not None else est_duration(text)
        if style == "scream":
            t += 0.6  # Stille vor dem Jumpscare
        segs.append((t, t + d, text, style))
        t += d + GAP
    return segs, t + 1.5


# ---------------------------------------------------------------- Untertitel

F_SUB = ImageFont.truetype(base.FONT_B, 60)
F_SCREAM = ImageFont.truetype(base.FONT_B, 82)
F_CLOCK = ImageFont.truetype(base.FONT_B, 54)


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        test = (cur + " " + w).strip()
        if d.textlength(test, font=f) <= maxw:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_sub(img, text, style, alpha):
    for k, v in SUB_REPLACE.items():
        text = text.replace(k, v)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = F_SCREAM if style == "scream" else F_SUB
    lines = wrap(d, text, f, W - 140)
    lh = f.size + 20
    y0 = int(H * 0.27) - lh * len(lines) // 2 if style == "scream" else int(H * 0.66)
    sx, sy = (random.randint(-12, 12), random.randint(-12, 12)) if style == "scream" else (0, 0)
    a = int(255 * alpha)
    for i, line in enumerate(lines):
        tw = d.textlength(line, font=f)
        x, y = (W - tw) / 2 + sx, y0 + i * lh + sy
        if style == "end":
            d.rounded_rectangle((x - 16, y - 6, x + tw + 16, y + f.size + 14), 14, fill=(255, 255, 255, int(235 * alpha)))
            d.text((x, y), line, font=f, fill=(0, 0, 0, a))
        else:
            col = (255, 40, 40) if style == "scream" else (255, 255, 255)
            d.text((x, y), line, font=f, fill=col + (a,), stroke_width=6, stroke_fill=(0, 0, 0, a))
    return Image.alpha_composite(img, layer)


# ---------------------------------------------------------------- Bild


def render(t, segs, dur):
    seg_s = [s for s, *_ in segs]
    scare = seg_s[SCARE_IDX]
    lights_start, lights_end = seg_s[2], seg_s[4]
    flicker_start, dark_start = seg_s[5], seg_s[6] + 2.0
    steps_start = seg_s[7]

    z = 1.0 + 0.07 * (t / dur)
    if t >= scare:
        z += 0.08 * math.exp(-(t - scare) * 3)
    frame = base.CITY_NP.copy()

    flick = 1.0
    if flicker_start < t < dark_start:
        flick = 0.0 if int(t * 13) % 17 in (0, 3, 9) else 1.0
    if dark_start <= t < scare:
        flick = 0.0
    frame += base.LIGHT * flick

    off_frac = np.clip((t - lights_start) / max(0.1, lights_end - lights_start), 0, 1)
    nwin = len(base.WINDOWS)
    for k, (x0, y0, x1, y1) in enumerate(base.WINDOWS):
        if k / nwin < off_frac:
            frame[y0:y1, x0:x1] = (16, 16, 28)

    off = int((t * 40) % W)
    fog = base.FOG[:, off:off + W]
    fy = H - fog.shape[0] - 60
    frame[fy:fy + fog.shape[0]] += fog[..., None] * np.array([70, 70, 95], np.float32) * 0.8
    frame *= base.VIGNETTE * (1.0 - 0.4 * min(1.0, t / scare))
    grain = np.random.normal(0, 9, (H // 4, W // 4, 1)).astype(np.float32)
    frame += np.repeat(np.repeat(grain, 4, 0), 4, 1)
    img = Image.fromarray(frame.clip(0, 255).astype(np.uint8)).convert("RGBA")

    # Uhr oben links ab Jonas' Szene
    if seg_s[5] - 0.2 < t < scare:
        clock = "23:46" if t < seg_s[6] else "23:47"
        d = ImageDraw.Draw(img)
        d.text((60, 260), clock, font=F_CLOCK, fill=(255, 60, 60, 255), stroke_width=4, stroke_fill=(0, 0, 0, 255))

    if t >= scare - 0.05:
        img = Image.alpha_composite(img, base.silhouette(1.0 + min(1.0, (t - scare) * 6) * 0.35))
    elif steps_start < t < scare and int(t * 5) % 4 == 0:
        sc = 0.3 + 0.4 * (t - steps_start) / (scare - steps_start)
        img = Image.alpha_composite(img, base.silhouette(sc))

    if z != 1.0:
        cw, ch = int(W / z), int(H / z)
        x0, y0 = (W - cw) // 2, (H - ch) // 2
        img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR)
    if scare <= t < scare + 0.35:
        img = Image.alpha_composite(img, Image.new("RGBA", (W, H), (200, 0, 0, int(160 * (1 - (t - scare) / 0.35)))))

    for s, e, text, style in segs:
        if s - 0.1 <= t <= e + 0.3:
            a = min(1.0, (t - s + 0.1) / 0.2, (e + 0.3 - t) / 0.2)
            img = draw_sub(img, text, style, max(0.0, a))
    return img.convert("RGB")


# ---------------------------------------------------------------- Ton


def build_audio(segs, voices, dur, path):
    n = int(SR * dur)
    t = np.arange(n) / SR
    out = np.zeros(n)
    scare = segs[SCARE_IDX][0]
    env = np.clip(t / 2, 0, 1)
    for f, a in ((55, 0.16), (82.4 * 0.997, 0.08), (110.6, 0.04)):
        out += a * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.13 * t)) * env
    wind = np.convolve(np.random.randn(n), np.ones(400) / 400, mode="same")
    out += wind * 0.7 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * t))
    # Herzschlag ab Jonas' Szene, immer schneller
    bt, hb0 = segs[4][0], segs[4][0]
    while bt < scare - 0.6:
        bpm = 60 + 80 * (bt - hb0) / (scare - hb0)
        for dt, amp in ((0, 0.6), (0.16, 0.4)):
            s, L = int((bt + dt) * SR), int(0.12 * SR)
            tt = np.arange(L) / SR
            out[s:s + L] += amp * np.sin(2 * np.pi * 48 * tt) * np.exp(-tt * 30)
        bt += 60 / bpm
    # Schritte in Satz 4 und 8
    for idx, cnt in ((3, 3), (7, 6)):
        s0, e0 = segs[idx][0], segs[idx][1]
        for k in range(cnt):
            st = s0 + (e0 - s0) * (0.35 + 0.6 * k / cnt)
            s, L = int(st * SR), int(0.28 * SR)
            nn = np.convolve(np.random.randn(L) * np.hanning(L), np.ones(8) / 8, mode="same")
            out[s:s + L] += nn * (0.25 + 0.05 * k)
    # Handy-Vibration
    s = int((segs[5][0] + 0.3) * SR)
    for k in range(3):
        L = int(0.35 * SR)
        tt = np.arange(L) / SR
        out[s:s + L] += 0.25 * np.sign(np.sin(2 * np.pi * 150 * tt)) * np.hanning(L)
        s += int(0.55 * SR)
    # Stille vor Scare
    m = (t > scare - 0.6) & (t < scare)
    out[m] *= 0.05
    # Sting
    s, L = int(scare * SR), int(1.6 * SR)
    tt = np.arange(L) / SR
    sting = sum(np.sin(2 * np.pi * f * tt * (1 - 0.05 * tt)) for f in (311, 330, 466, 622, 659, 988)) / 6
    sting = (sting + 0.6 * np.random.randn(L)) * np.exp(-tt * 2.2)
    out[s:s + L] += sting * 0.7
    # Plopp zum Ende
    s, L = int(segs[-1][0] * SR), int(0.25 * SR)
    tt = np.arange(L) / SR
    out[s:s + L] += 0.45 * np.sin(2 * np.pi * (900 - 2400 * tt) * tt) * np.exp(-tt * 12)

    out *= 0.35  # Musik leiser unter der Stimme
    for (s0, _, _, style), v in zip(segs, voices):
        v = spooky(v, scream=(style == "scream"))
        if v is None:
            continue
        s = int(s0 * SR)
        L = min(len(v), n - s)
        out[s:s + L] += v[:L] * (1.1 if style == "scream" else 0.95)
    out *= np.clip((dur - t) / 0.8, 0, 1)
    out = np.tanh(out * 1.1) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def main():
    raw, source = get_voice_lines()
    voices = raw
    print("Stimme:", source or "keine (nur Untertitel)")
    segs, dur = build_timeline(voices)
    print(f"Länge: {dur:.1f} s")
    build_audio(segs, voices, dur, "_story_audio.wav")
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "_story_audio.wav",
           "-c:v", "libx264", "-preset", "medium", "-crf", "30", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nf = int(dur * FPS)
    for i in range(nf):
        p.stdin.write(render(i / FPS, segs, dur).tobytes())
        if i % 150 == 0:
            print(f"Frame {i}/{nf}", flush=True)
    p.stdin.close()
    p.wait()
    os.remove("_story_audio.wav")
    shutil.rmtree("_tmp_voice", ignore_errors=True)
    print("Fertig:", OUT)


if __name__ == "__main__":
    main()
