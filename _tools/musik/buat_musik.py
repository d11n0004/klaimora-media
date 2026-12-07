"""Generator musik original Klaimora (bebas hak cipta, dibuat dengan sintesis numpy).
Pakai: python3 buat_musik.py  -> musik-upbeat.mp3, musik-tegang.mp3, musik-lofi.mp3 (32 detik, 48 kHz).
"""
import numpy as np, subprocess, pathlib
from scipy.signal import lfilter, butter

SR = 48000
DUR = 32.0
OUT = pathlib.Path(__file__).resolve().parent
rng = np.random.default_rng(7)

def n2f(n):  # MIDI -> Hz
    return 440.0 * 2 ** ((n - 69) / 12)

def env(n, a=0.01, d=0.1, s=0.6, r=0.2):
    t = np.arange(n) / SR
    e = np.ones(n) * s
    ia, idd = int(a * SR), int((a + d) * SR)
    e[:ia] = np.linspace(0, 1, max(ia, 1))[:len(e[:ia])]
    if idd > ia:
        e[ia:idd] = np.linspace(1, s, idd - ia)[:len(e[ia:idd])]
    ir = int(r * SR)
    if ir < n:
        e[-ir:] *= np.linspace(1, 0, ir)
    return e

def tone(freq, dur, kind="sine", **ek):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == "sine":
        w = np.sin(2 * np.pi * freq * t)
    elif kind == "tri":
        w = 2 / np.pi * np.arcsin(np.sin(2 * np.pi * freq * t))
    elif kind == "pluck":
        w = sum(np.sin(2 * np.pi * freq * k * t) / k ** 1.6 for k in range(1, 6)) * np.exp(-t * 6)
    elif kind == "epiano":
        w = (np.sin(2 * np.pi * freq * t + 0.8 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * 3))) * np.exp(-t * 1.6)
    elif kind == "pad":
        w = sum(np.sin(2 * np.pi * freq * (1 + dt) * t) for dt in (-0.004, 0, 0.004)) / 3
    return w * env(n, **ek)

def lp(x, fc, order=2):
    b, a = butter(order, fc / (SR / 2), "low"); return lfilter(b, a, x)

def hp(x, fc, order=2):
    b, a = butter(order, fc / (SR / 2), "high"); return lfilter(b, a, x)

def kick(n=0.35):
    t = np.arange(int(n * SR)) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)

def snare(n=0.22):
    t = np.arange(int(n * SR)) / SR
    return (hp(rng.standard_normal(len(t)), 1500) * 0.7 + np.sin(2 * np.pi * 190 * t) * 0.4) * np.exp(-t * 18)

def hat(n=0.06, open_=False):
    t = np.arange(int((0.25 if open_ else n) * SR)) / SR
    return hp(rng.standard_normal(len(t)), 7000) * np.exp(-t * (14 if open_ else 60))

def tick(n=0.05):
    t = np.arange(int(n * SR)) / SR
    return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 120)

def place(buf, x, at, g=1.0):
    i = int(at * SR)
    if i >= len(buf): return
    x = x[: len(buf) - i]; buf[i:i + len(x)] += x * g

def master(mix, name):
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.89
    fade = int(1.5 * SR); mix[-fade:] *= np.linspace(1, 0, fade); mix[: int(0.05 * SR)] *= np.linspace(0, 1, int(0.05 * SR))
    st = np.stack([mix, np.roll(mix, int(0.012 * SR)) * 0.96 + mix * 0.04], 1)
    pcm = (st * 32767).astype(np.int16).tobytes()
    out = OUT / f"musik-{name}.mp3"
    subprocess.run(["ffmpeg", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-c:a", "libmp3lame", "-b:a", "192k", str(out)],
                   input=pcm, check=True, capture_output=True)
    print("ok", out.name)

def reverb(x, g=0.25):
    y = x.copy()
    for d, a in [(0.029, .5), (0.037, .45), (0.053, .4), (0.079, .3), (0.113, .2)]:
        k = int(d * SR); y[k:] += x[:-k] * a * g
    return y

N = int(DUR * SR)

# 1) UPBEAT — 116 bpm, mayor, drum + bass + pluck arpeggio
def upbeat():
    bpm = 116; b = 60 / bpm; bar = 4 * b
    prog = [(60, [0, 4, 7]), (67, [0, 4, 7]), (69, [0, 3, 7]), (65, [0, 4, 7])]  # C G Am F
    mus, drm = np.zeros(N), np.zeros(N)
    t0 = 0.0; i = 0
    while t0 < DUR:
        root, iv = prog[i % 4]
        place(mus, tone(n2f(root - 24), bar * 0.95, "tri", a=0.01, d=0.2, s=0.7, r=0.1), t0, 0.55)
        for s in range(8):
            nn = root + iv[[0, 1, 2, 1, 0, 2, 1, 2][s]] + (12 if s in (2, 5) else 0)
            place(mus, tone(n2f(nn), b * 0.5, "pluck", a=0.003, d=0.1, s=0.5, r=0.08), t0 + s * b / 2, 0.32)
        for q in range(4):
            place(drm, kick(), t0 + q * b, 0.9 if q in (0, 2) else 0.55)
            if q in (1, 3): place(drm, lp(snare(), 6000), t0 + q * b, 0.32)
            for e8 in range(2): place(drm, lp(hat(), 11000), t0 + q * b + e8 * b / 2, 0.08)
        if i % 4 == 3: place(drm, lp(hat(open_=True), 11000), t0 + 3.5 * b, 0.08)
        t0 += bar; i += 1
    master(reverb(mus, 0.2) + drm, "upbeat")

# 2) TEGANG — 100 bpm, minor, detak jam + pulsa bass, ringan (bukan horor)
def tegang():
    bpm = 100; b = 60 / bpm; bar = 4 * b
    prog = [(57, [0, 3, 7]), (53, [0, 4, 7]), (55, [0, 4, 7]), (52, [0, 4, 7])]  # Am F G E
    mus, drm = np.zeros(N), np.zeros(N)
    t0 = 0.0; i = 0
    while t0 < DUR:
        root, iv = prog[i % 4]
        place(mus, sum(tone(n2f(root + k), bar, "pad", a=0.4, d=0.3, s=0.7, r=0.5) for k in iv) / 3, t0, 0.35)
        for s in range(8):
            place(mus, tone(n2f(root - 12), b * 0.4, "tri", a=0.005, d=0.08, s=0.4, r=0.05), t0 + s * b / 2, 0.45)
        for q in range(4):
            place(drm, tick(), t0 + q * b, 0.35)
            place(drm, tick() * 0.6, t0 + q * b + b / 2, 0.2)
        place(drm, kick(), t0, 0.7); place(drm, kick(), t0 + 2 * b, 0.5)
        if i % 2 == 1:
            for s, k in enumerate([0, 3, 7, 12]):
                place(mus, tone(n2f(root + 12 + k), b * 0.45, "pluck", a=0.003, d=0.1, s=0.4, r=0.1), t0 + 2 * b + s * b / 2, 0.22)
        t0 += bar; i += 1
    master(reverb(mus, 0.3) + drm, "tegang")

# 3) LOFI — 76 bpm, akord 7, e-piano, drum lembut swing, kresek vinyl
def lofi():
    bpm = 76; b = 60 / bpm; bar = 4 * b
    prog = [(62, [0, 3, 7, 10]), (67, [0, 4, 7, 10]), (60, [0, 4, 7, 11]), (57, [0, 3, 7, 10])]  # Dm7 G7 Cmaj7 Am7
    mus, drm = np.zeros(N), np.zeros(N)
    t0 = 0.0; i = 0
    while t0 < DUR:
        root, iv = prog[i % 4]
        for hit, ln in [(0, 1.5), (1.75, 2.0)]:
            for j, k in enumerate(iv):
                place(mus, tone(n2f(root + k), b * ln, "epiano", a=0.005, d=0.3, s=0.5, r=0.3), t0 + hit * b + j * 0.012, 0.22)
        place(mus, tone(n2f(root - 24), bar * 0.9, "sine", a=0.02, d=0.3, s=0.7, r=0.2), t0, 0.5)
        sw = 0.62
        for q in range(4):
            if q in (0, 2): place(drm, lp(kick(), 2000), t0 + q * b, 0.8)
            if q in (1, 3): place(drm, lp(snare(), 3500), t0 + q * b, 0.4)
            place(drm, lp(hat(), 9000), t0 + q * b, 0.12); place(drm, lp(hat(), 9000), t0 + q * b + b * sw, 0.09)
        t0 += bar; i += 1
    crackle = np.zeros(N)
    for at in rng.uniform(0, DUR, 260): place(crackle, hp(rng.standard_normal(80), 3000) * np.hanning(80), at, rng.uniform(0.02, 0.07))
    hiss = lp(rng.standard_normal(N), 5000) * 0.005
    master(lp(reverb(mus, 0.25), 5000) + drm + crackle + hiss, "lofi")

if __name__ == "__main__":
    upbeat(); tegang(); lofi()
