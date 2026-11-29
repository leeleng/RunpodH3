"""Synthesises the soundtrack for engine_flythrough.mp4 purely from code.
Engine thumps are synced to the same crank-angle / firing-order maths the video uses."""
import math
import wave
import numpy as np

SR = 44100
DUR = 5.0
N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(7)
L = np.zeros(N)
R = np.zeros(N)


def add(sig, pan=0.0, gain=1.0, start=0.0):
    """Mix a mono signal into the stereo bus at `start` seconds, pan -1..1."""
    i = int(start * SR)
    n = min(len(sig), N - i)
    if n <= 0:
        return
    l = math.cos((pan + 1) * math.pi / 4)
    r = math.sin((pan + 1) * math.pi / 4)
    L[i:i + n] += sig[:n] * gain * l
    R[i:i + n] += sig[:n] * gain * r


def lowpass(x, fc):
    """Zero-phase brick-ish low-pass via FFT."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x))


def bandpass(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= (1 / (1 + (lo / np.maximum(f, 1)) ** 4)) * (1 / (1 + (f / hi) ** 4))
    return np.fft.irfft(X, len(x))


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ---------------- engine: one thump per firing, same maths as the video ----------------
FIRE_OFF = [0, 3 * math.pi, math.pi, 2 * math.pi]   # firing order 1-3-4-2
fires = []
for off in FIRE_OFF:
    k = 0
    while True:
        target = 4 * math.pi * k - off          # theta(t) + off = 4*pi*k
        k += 1
        if target < 0:
            continue
        # theta(t) = 5t + 2.4 t^2
        tt = (-5 + math.sqrt(25 + 4 * 2.4 * target)) / (2 * 2.4)
        if tt >= DUR:
            break
        fires.append(tt)
fires.sort()

for ft in fires:
    d = 0.22
    n = int(d * SR)
    tt = np.arange(n) / SR
    sweep = 130 - 85 * (tt / d)                       # falling pitch = piston punch
    body = np.sin(2 * math.pi * np.cumsum(sweep) / SR) * np.exp(-tt / 0.07)
    crack = lowpass(rng.standard_normal(n), 1800) * np.exp(-tt / 0.018)
    g = 0.55 + 0.45 * (ft / DUR)
    add(body * 0.9 + crack * 0.5, pan=rng.uniform(-0.3, 0.3), gain=g, start=ft)

# idle rumble that rises with the revs
f0 = 38 + 70 * (t / DUR) ** 1.5
ph = 2 * math.pi * np.cumsum(f0) / SR
rumble = sum(np.sin(h * ph) / h for h in (1, 2, 3, 5))
rumble = lowpass(rumble, 500) * (0.10 + 0.12 * (t / DUR))
add(rumble, gain=1.0)

# ---------------- camera whooshes ----------------
def whoosh(centre, width, pan_from, pan_to, gain, band=(400, 5000)):
    env = np.exp(-((t - centre) / width) ** 2)
    noise = bandpass(rng.standard_normal(N), *band)
    sig = noise * env
    pan = np.linspace(pan_from, pan_to, N)
    l = np.cos((pan + 1) * math.pi / 4)
    r = np.sin((pan + 1) * math.pi / 4)
    L[:] += sig * gain * l
    R[:] += sig * gain * r

whoosh(0.9, 0.22, -0.7, 0.2, 0.30)
whoosh(1.9, 0.25, -0.2, 0.6, 0.28)
whoosh(2.9, 0.22, 0.4, -0.5, 0.25)
whoosh(3.5, 0.30, -0.3, 0.3, 0.35, band=(200, 3500))

# ---------------- riser + ignition boom (title hits at ~3.9s) ----------------
rs, re = 2.6, 3.9
m = (t >= rs) & (t < re)
u = np.zeros(N); u[m] = (t[m] - rs) / (re - rs)
sweep_f = 180 * (1 + 7 * u ** 2)
riser = np.sin(2 * math.pi * np.cumsum(sweep_f) / SR) * u ** 2 * m
riser += bandpass(rng.standard_normal(N), 1500, 9000) * u ** 3 * m * 0.9
add(riser, gain=0.25)

bn = int(1.1 * SR)
tb = np.arange(bn) / SR
boom = np.sin(2 * math.pi * np.cumsum(90 - 60 * np.minimum(tb / 0.6, 1)) / SR) * np.exp(-tb / 0.35)
boom += lowpass(rng.standard_normal(bn), 900) * np.exp(-tb / 0.12) * 0.8
add(boom, gain=0.9, start=3.9)

# ---------------- music: Am - F - C - G pad, bass and plucks ----------------
def midi(n):
    return 440 * 2 ** ((n - 69) / 12)

CHORDS = [  # (root, third, fifth) in midi
    (57, 60, 64),   # Am
    (53, 57, 60),   # F
    (48, 52, 55),   # C
    (55, 59, 62),   # G
    (57, 60, 64),   # Am
]
BEAT = 0.5      # 120 bpm
pad = np.zeros(N)
for ci, chord in enumerate(CHORDS):
    s, e = ci * 1.0, ci * 1.0 + 1.4
    env = np.zeros(N)
    mm = (t >= s) & (t < e)
    local = t[mm] - s
    env[mm] = np.minimum(local / 0.25, 1) * np.exp(-np.maximum(local - 0.9, 0) / 0.15)
    for note in chord:
        for det in (-0.07, 0.0, 0.07):
            f = midi(note + 12) * 2 ** (det / 12)
            pad += env * (np.sin(2 * math.pi * f * t) + 0.35 * np.sin(4 * math.pi * f * t))
pad = lowpass(pad, 2200) * 0.018
add(pad, pan=-0.15, gain=1.0)
add(np.roll(pad, int(0.012 * SR)), pan=0.15, gain=1.0)

# bass: eighth notes on the chord root
for ci, chord in enumerate(CHORDS[:5]):
    for k in range(2):
        st = ci * 1.0 + k * 0.5
        nn = int(0.4 * SR)
        tb2 = np.arange(nn) / SR
        f = midi(chord[0] - 12)
        sig = (np.sin(2 * math.pi * f * tb2) + 0.4 * np.sin(4 * math.pi * f * tb2)) * np.exp(-tb2 / 0.22)
        add(sig * 0.35, gain=1.0, start=st)

# arpeggio plucks, enter at 1.0s, brighter after the boom
for step in range(int(DUR / 0.25)):
    st = step * 0.25
    if st < 1.0:
        continue
    chord = CHORDS[min(int(st), 4)]
    note = chord[(step % 3)] + 24 + (12 if step % 8 >= 4 else 0)
    nn = int(0.35 * SR)
    tb3 = np.arange(nn) / SR
    f = midi(note)
    sig = (np.sin(2 * math.pi * f * tb3) + 0.3 * np.sin(6 * math.pi * f * tb3)) * np.exp(-tb3 / 0.1)
    add(sig * (0.12 if st < 3.9 else 0.2), pan=-0.5 if step % 2 else 0.5, start=st)

# big final chord with the title hit
for note in (45, 57, 60, 64, 69):
    nn = int(1.1 * SR)
    tb4 = np.arange(nn) / SR
    f = midi(note)
    sig = (np.sin(2 * math.pi * f * tb4) + 0.4 * np.sin(4 * math.pi * f * tb4)) * np.exp(-tb4 / 0.6)
    add(sig * 0.1, start=3.9)

# ---------------- master ----------------
fade = smooth(t / 0.3) * (1 - smooth((t - 4.6) / 0.4))
L *= fade
R *= fade
peak = max(np.abs(L).max(), np.abs(R).max())
scale = 0.7 / peak
out = np.stack([L, R], axis=1) * scale
pcm = (np.clip(out, -1, 1) * 32767).astype('<i2')

with wave.open('soundtrack.wav', 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print('firings:', len(fires), 'peak before norm:', round(float(peak), 2))
