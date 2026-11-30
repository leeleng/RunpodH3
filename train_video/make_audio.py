"""Soundtrack for the 60 s train ride, synthesised from code. Chuffs and rail clicks are locked to the
same distance function S(t) that drives the wheels in index.html."""
import math, wave
import numpy as np

SR, DUR = 44100, 60.0
N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(11)
L = np.zeros(N); R = np.zeros(N)
SPEED, ACC, PERIOD = 16.0, 3.0, 60.0
S = lambda tt: SPEED * tt + ACC * PERIOD / (2 * math.pi) * (1 - np.cos(2 * math.pi * tt / PERIOD))
V = lambda tt: SPEED + ACC * np.sin(2 * math.pi * tt / PERIOD)

def add(sig, start, pan=0.0, gain=1.0):
    i = int(start * SR)
    if i >= N or i < 0: return
    n = min(len(sig), N - i)
    a = (pan + 1) * math.pi / 4
    L[i:i + n] += sig[:n] * gain * math.cos(a); R[i:i + n] += sig[:n] * gain * math.sin(a)

def spec(x, f):
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * f(fr), len(x))
lowpass = lambda x, fc: spec(x, lambda f: 1 / (1 + (f / fc) ** 4))
bandpass = lambda x, lo, hi: spec(x, lambda f: (1 / (1 + (lo / np.maximum(f, 1)) ** 4)) / (1 + (f / hi) ** 4))
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))

# ---- per-shot mix (chuff, clack, wind, music)
CUTS = [0, 8, 15.5, 23, 31, 39, 47, 54, 60]
MIX = [  # chuff, clack, wind, music
    (0.55, 0.35, 0.25, 1.0),   # aerial
    (0.9, 0.3, 0.2, 0.7),      # trackside pass-by
    (0.8, 0.95, 0.2, 0.7),     # side tracking
    (1.0, 0.5, 0.6, 0.9),      # front POV
    (0.55, 0.7, 0.4, 1.0),     # rear chase
    (0.4, 0.3, 0.5, 1.0),      # night drone
    (1.0, 0.9, 0.2, 0.7),      # wheel level
    (0.5, 0.3, 0.3, 1.1),      # pull back
]
def curve(col):
    pts_t, pts_v = [], []
    for k in range(8):
        pts_t += [CUTS[k] + 0.25, CUTS[k + 1] - 0.25]; pts_v += [MIX[k][col]] * 2
    return np.interp(t, pts_t, pts_v)
g_chuff, g_clack, g_wind, g_music = curve(0), curve(1), curve(2), curve(3)
# pass-by swell around t = 14.4 (loco passes the trackside camera)
g_pass = np.exp(-((t - 14.4) / 1.4) ** 2)

# ---- chuffs: 4 per driving-wheel revolution
phi = S(t) / 0.95
ph4 = phi * 4 / (2 * math.pi)
ev = np.where(np.diff(np.floor(ph4)) > 0)[0] / SR
for k, et in enumerate(ev):
    d = 0.16; n = int(d * SR); tt = np.arange(n) / SR
    thump = np.sin(2 * math.pi * np.cumsum(95 - 55 * tt / d) / SR) * np.exp(-tt / 0.045)
    hiss = lowpass(bandpass(rng.standard_normal(n), 300, 4500), 5000) * np.exp(-tt / 0.06)
    accent = 1.0 if k % 4 == 0 else 0.7
    i = min(int(et * SR), N - 1)
    gain = (0.5 * g_chuff[i] * (1 + 0.8 * g_pass[i])) * accent
    add(thump * 0.9 + hiss * 0.7, et, pan=rng.uniform(-0.2, 0.2), gain=gain)

# ---- rail joints: every 12 m, one click per axle of a 2-axle bogie pair
sj = np.arange(0, S(np.array([DUR]))[0], 12.0)
tj = np.interp(sj, S(t), t)
for st in tj:
    for off in (0.0, 1.8, 10.0, 11.8):           # axle spacing -> da-dum, da-dum
        ct = st + off / float(V(np.array([st]))[0])
        if ct >= DUR - 0.1: continue
        n = int(0.09 * SR); tt = np.arange(n) / SR
        click = (np.sin(2 * math.pi * 1800 * tt) * np.exp(-tt / 0.006) + bandpass(rng.standard_normal(n), 800, 6000) * np.exp(-tt / 0.012) * 0.8)
        i = min(int(ct * SR), N - 1)
        add(click, ct, pan=rng.uniform(-0.5, 0.5), gain=0.16 * g_clack[i] * (1 + 0.8 * g_pass[i]))

# ---- wind / rushing air (speed-dependent)
wind = bandpass(rng.standard_normal(N), 120, 1800)
add(wind * (0.06 + 0.0025 * V(t)) * g_wind, 0, 0, 1.0)

# ---- steam whistle (two-tone chord with vibrato)
def whistle(start, dur, gain):
    n = int(dur * SR); tt = np.arange(n) / SR
    env = sm(tt / 0.12) * (1 - sm((tt - (dur - 0.5)) / 0.5))
    vib = 1 + 0.006 * np.sin(2 * math.pi * 5.5 * tt)
    sig = 0
    for f in (392.0, 466.2, 587.3):
        ph = 2 * math.pi * np.cumsum(f * vib) / SR
        sig = sig + np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
    sig = sig * env * 0.22 + bandpass(rng.standard_normal(n), 2000, 7000) * env * 0.05
    add(sig, start, 0, gain)
whistle(11.2, 2.6, 0.55)
whistle(27.5, 3.6, 0.5)

# ---- music: slow, cinematic. Dm - Bb - F - C - Dm - Bb - Gm - A
midi = lambda n: 440 * 2 ** ((n - 69) / 12)
CH = [(50, 53, 57), (46, 50, 53), (53, 57, 60), (48, 52, 55), (50, 53, 57), (46, 50, 53), (43, 46, 50), (45, 49, 52)]
mus = np.zeros(N)
for ci, ch in enumerate(CH):
    s0, e0 = ci * 7.5, ci * 7.5 + 8.6
    m = (t >= s0) & (t < e0); lt = t[m] - s0
    env = np.zeros(N); env[m] = sm(lt / 2.0) * (1 - sm((lt - 6.6) / 2.0))
    for note in ch:
        for det in (-0.09, -0.03, 0.03, 0.09):
            f = midi(note + 12) * 2 ** (det / 12)
            mus += env * (np.sin(2 * math.pi * f * t) + 0.5 * np.sin(4 * math.pi * f * t) + 0.25 * np.sin(6 * math.pi * f * t))
    fb = midi(ch[0] - 12)
    mus += env * 2.5 * (np.sin(2 * math.pi * fb * t) + 0.3 * np.sin(4 * math.pi * fb * t))
# pad brightens as the piece builds
bright = np.interp(t, [0, 30, 54, 60], [900, 2200, 3400, 1400])
mus_lp = lowpass(mus, 1800) * 0.5 + lowpass(mus, 4000) * 0.5 * (t / DUR)
mus = mus_lp * 0.011
# piano-like arpeggio, enters at 8 s
for step in range(int(DUR / 0.5)):
    st = step * 0.5
    if st < 8 or st > 56: continue
    ch = CH[min(int(st / 7.5), 7)]
    note = ch[[0, 1, 2, 1, 2, 1, 0, 2][step % 8]] + 24 + (12 if step % 16 == 15 else 0)
    n = int(1.6 * SR); tt = np.arange(n) / SR; f = midi(note)
    sig = (np.sin(2 * math.pi * f * tt) + 0.35 * np.sin(4 * math.pi * f * tt) + 0.12 * np.sin(6 * math.pi * f * tt)) * np.exp(-tt / 0.55) * sm(tt / 0.004)
    add(sig * 0.07, st, pan=-0.4 if step % 2 else 0.4, gain=1.0 * (0.7 + 0.5 * st / DUR))
# melody on high strings (long notes)
MEL = [(15.0, 74, 3.5), (18.7, 72, 3.5), (22.5, 69, 3.5), (26.2, 70, 3.8), (30.0, 74, 3.5), (33.7, 76, 3.5), (37.5, 77, 3.5), (41.2, 76, 3.5),
       (45.0, 74, 3.5), (48.7, 72, 3.5), (52.5, 69, 6.0)]
for st, note, d in MEL:
    n = int(d * SR); tt = np.arange(n) / SR
    env = sm(tt / 0.9) * (1 - sm((tt - (d - 1.2)) / 1.2)); f = midi(note) * (1 + 0.004 * np.sin(2 * math.pi * 5 * tt))
    ph = 2 * math.pi * np.cumsum(f) / SR
    sig = (np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)) * env
    add(lowpass(sig, 3500) * 0.045, st, pan=0.1, gain=1.0)

# reverb (stereo convolution with decaying noise)
IR = int(3.0 * SR); ti = np.arange(IR) / SR
def reverb(x):
    out = []
    for _ in range(2):
        ir = rng.standard_normal(IR) * np.exp(-ti / 0.9); ir = lowpass(ir, 5000)
        nfft = 1 << (len(x) + IR - 1).bit_length()
        out.append(np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(x)])
    return out
mL, mR = reverb(mus)
musL = mus * 0.6 + mL * 0.22; musR = mus * 0.6 + mR * 0.22
L += musL * g_music; R += musR * g_music
# arps/melody pass through a tiny reverb send too: use the chunk already mixed in L/R
# ---- master
fade = sm(t / 1.2) * (1 - sm((t - 58.8) / 1.2))
L *= fade; R *= fade
peak = max(np.abs(L).max(), np.abs(R).max()); sc = 0.72 / peak
out = (np.clip(np.stack([L, R], 1) * sc, -1, 1) * 32767).astype('<i2')
with wave.open('soundtrack.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
print('chuffs', len(ev), 'joints', len(tj), 'peak', round(float(peak), 2))
