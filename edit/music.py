"""Original hybrid-orchestral trailer score, fully synthesized (no samples, no third-party audio).
96 BPM -> beat 0.625s, bar 2.5s. Sections: hook 0-5, build 5-15, mission 15-35, climax 35-50, legacy 50-60.
Outputs stems so the final mix can duck music under speech."""
import numpy as np, json, sys
from scipy import signal
from scipy.io import wavfile

SR = 48000
DUR = 61.0
N = int(SR * DUR)
BPM = 96
BEAT = 60 / BPM
BAR = 4 * BEAT
S16 = BEAT / 4
rng = np.random.default_rng(7)
OUT = sys.argv[1]

def z(): return np.zeros((N, 2))
def t_(n): return np.arange(n) / SR
def midi(m): return 440 * 2 ** ((m - 69) / 12)

def place(buf, x, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N: return
    if x.ndim == 1:
        l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
        x = np.stack([x * l * 1.414, x * r * 1.414], 1)
    n = min(len(x), N - i)
    buf[i:i + n] += x[:n] * gain

def lp(x, fc, order=2):
    sos = signal.butter(order, min(fc, SR / 2 * 0.95), 'low', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0)
def hp(x, fc, order=2):
    sos = signal.butter(order, fc, 'high', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0)
def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, min(hi, SR / 2 * 0.95)], 'band', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0)

def sweep_lp(x, f0, f1, block=256):
    """time-varying lowpass (exponential sweep f0->f1) by block processing with carried state"""
    out = np.zeros_like(x); n = len(x); zi = None
    nb = int(np.ceil(n / block))
    for b in range(nb):
        f = f0 * (f1 / f0) ** (b / max(1, nb - 1))
        sos = signal.butter(2, min(f, SR * 0.45), 'low', fs=SR, output='sos')
        if zi is None: zi = np.zeros((sos.shape[0], 2) + x.shape[1:])
        seg = x[b * block:(b + 1) * block]
        out[b * block:(b + 1) * block], zi = signal.sosfilt(sos, seg, axis=0, zi=zi)
    return out

def saw(f, n, detune_cents=0.0, phase=None):
    f = f * 2 ** (detune_cents / 1200)
    ph = (phase if phase is not None else rng.random()) + np.cumsum(np.full(n, f) if np.isscalar(f) else f) / SR
    return 2 * (ph % 1.0) - 1

def ensemble(freq, n, voices=7, spread=14):
    L = np.zeros(n); R = np.zeros(n)
    for v in range(voices):
        c = (v - (voices - 1) / 2) / ((voices - 1) / 2) * spread
        s = saw(freq, n, c)
        p = (v / (voices - 1)) * 2 - 1
        L += s * np.cos((p + 1) * np.pi / 4); R += s * np.sin((p + 1) * np.pi / 4)
    return np.stack([L, R], 1) / voices

def env(n, a, d, s, r, hold=None):
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    hold_n = n - a_n - d_n - r_n if hold is None else int(hold * SR)
    hold_n = max(0, hold_n)
    e = np.concatenate([np.linspace(0, 1, max(1, a_n)), np.linspace(1, s, max(1, d_n)), np.full(hold_n, s), np.linspace(s, 0, max(1, r_n))])
    return np.pad(e, (0, max(0, n - len(e))))[:n]

# ---------------- instruments ----------------
def taiko(big=1.0, pitch=1.0):
    n = int(1.6 * SR); t = t_(n)
    f = (62 + 95 * np.exp(-t * 28)) * pitch
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * (3.2 / big))
    over = np.sin(2 * np.pi * np.cumsum(f * 2.3) / SR) * np.exp(-t * 14) * 0.3
    skin = bp(rng.standard_normal(n), 200, 2500) * np.exp(-t * 40) * 0.9
    x = np.tanh((body + over + skin) * 1.6)
    return x

def small_tom(pitch=1.0):
    n = int(0.6 * SR); t = t_(n)
    f = (140 + 120 * np.exp(-t * 35)) * pitch
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) + bp(rng.standard_normal(n), 400, 4000) * np.exp(-t * 50) * 0.5
    return np.tanh(x * 1.3)

def sub_boom(length=3.5, f0=58, f1=28):
    n = int(length * SR); t = t_(n)
    f = f1 + (f0 - f1) * np.exp(-t * 3)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * (2.2 / length * 2))
    click = bp(rng.standard_normal(n), 60, 3000) * np.exp(-t * 30) * 0.8
    return np.tanh((x * 1.4 + click) * 1.5) * 0.9

def impact(length=4.0):
    """cinematic hit: sub boom + metallic noise crash + low taiko"""
    n = int(length * SR); t = t_(n)
    boom = np.pad(sub_boom(length), (0, 0))
    crash = hp(rng.standard_normal(n), 1800) * np.exp(-t * 2.0) * 0.25
    metal = sum(np.sin(2 * np.pi * f * t + rng.random() * 6) * np.exp(-t * (1.5 + k)) for k, f in enumerate([311, 467, 733, 1291])) * 0.08
    tk = taiko(1.5, 0.8)
    tk = np.pad(tk, (0, max(0, n - len(tk))))[:n]
    x = boom + crash + metal + tk * 0.7
    return x

def snare_hit():
    n = int(0.8 * SR); t = t_(n)
    nz = bp(rng.standard_normal(n), 300, 7000) * np.exp(-t * 10)
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 25) * 0.6
    clap = sum(np.roll(bp(rng.standard_normal(n), 900, 5000) * np.exp(-t * 60), int(k * 0.011 * SR)) for k in range(3)) * 0.5
    return np.tanh((nz + tone + clap) * 1.4) * 0.8

def tick():
    n = int(0.08 * SR); t = t_(n)
    return hp(rng.standard_normal(n), 5000) * np.exp(-t * 90)

def braam(root_midi, length, bright=1.0):
    n = int(length * SR)
    x = np.zeros((n, 2))
    for m, g in [(root_midi, 1.0), (root_midi + 12, 0.7), (root_midi + 7, 0.5), (root_midi - 12, 0.6)]:
        x += ensemble(midi(m), n, 5, 18) * g
    x = sweep_lp(x, 120, 2200 * bright)
    x = np.tanh(x * 2.5) * 0.5
    e = env(n, 0.04, 0.6, 0.55, length * 0.5)
    return x * e[:, None]

def string_pad(notes, length, att=0.6, rel=1.2, cutoff=2600):
    n = int(length * SR)
    x = np.zeros((n, 2))
    for m in notes:
        x += ensemble(midi(m), n, 7, 12)
    x = lp(x, cutoff, 2)
    vib = 1 + 0.05 * np.sin(2 * np.pi * 5.2 * t_(n))
    return x * env(n, att, 0.3, 0.9, rel)[:, None] * vib[:, None] / max(1, len(notes)) ** 0.6

def staccato(m, length=0.14, cutoff=3200):
    n = int(length * SR)
    x = ensemble(midi(m), n, 5, 10) + ensemble(midi(m + 12), n, 3, 8) * 0.4
    x = lp(x, cutoff, 2)
    return x * env(n, 0.005, 0.05, 0.5, 0.06)[:, None]

def choir(notes, length, att=1.0, rel=2.0):
    n = int(length * SR)
    src = np.zeros((n, 2))
    for m in notes:
        src += ensemble(midi(m), n, 6, 20)
    out = np.zeros_like(src)
    for f, g, bw in [(730, 1.0, 90), (1090, 0.5, 110), (2440, 0.25, 160)]:  # "ah" formants
        out += bp(src, f - bw, f + bw) * g
    out = out * env(n, att, 0.5, 0.9, rel)[:, None]
    return out * 1.6 / max(1, len(notes)) ** 0.6

def brass(m, length, att=0.12):
    n = int(length * SR)
    x = ensemble(midi(m), n, 4, 8) + ensemble(midi(m - 12), n, 3, 6) * 0.6
    e = env(n, att, 0.25, 0.8, 0.5)
    x = sweep_lp(x * e[:, None], 600, 2400)
    vib = 1 + 0.04 * np.sin(2 * np.pi * 5 * t_(n)) * np.clip(t_(n) - 0.4, 0, 1)
    return np.tanh(x * 2.0 * vib[:, None]) * 0.5

def riser(length, f0=200, f1=6000):
    n = int(length * SR); t = t_(n)
    nz = rng.standard_normal((n, 2))
    nz = sweep_lp(nz, f0, f1, 512)
    ramp = (t / length) ** 2.2
    tone_f = 80 * (12 ** (t / length))
    tone = np.sin(2 * np.pi * np.cumsum(tone_f) / SR) * 0.25
    x = nz * 0.6 + tone[:, None]
    return x * ramp[:, None]

def reverse_swell(length):
    x = impact(length)[::-1]
    return x * np.linspace(0, 1, len(x)) ** 1.5

def whoosh(length=0.6):
    n = int(length * SR); t = t_(n)
    nz = rng.standard_normal((n, 2))
    x = np.zeros_like(nz)
    # bandpass sweep up then down
    blocks = 24
    for b in range(blocks):
        s, e = b * n // blocks, (b + 1) * n // blocks
        ph = b / (blocks - 1)
        fc = 300 + 4000 * np.sin(np.pi * ph) ** 2
        x[s:e] = bp(nz[s:e], fc * 0.6, fc * 1.6)
    return x * np.sin(np.pi * t / length)[:, None] ** 2 * 0.9

# ---------------- reverb ----------------
def make_ir(length=2.8, damp=3.0):
    n = int(length * SR); t = t_(n)
    ir = rng.standard_normal((n, 2)) * np.exp(-t * damp)[:, None]
    ir = lp(ir, 6000)
    ir[:int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))[:, None]
    return ir / np.sqrt((ir ** 2).sum(0))

IR = make_ir()
def verb(x, wet):
    y = np.stack([signal.fftconvolve(x[:, c], IR[:, c])[:N] for c in range(2)], 1)
    return x * (1 - wet * 0.3) + y * wet * 3.0

# ---------------- score ----------------
drums = z(); strings = z(); low = z(); fx = z(); hits = z()
# chord roots (D minor): Dm, Bb, F, C  -> midi D2=38, Bb1=34, F2=41, C2=36
prog = [(38, [62, 65, 69]), (34, [62, 65, 70]), (41, [60, 65, 69]), (36, [60, 64, 67])]
def chord_at(bar): return prog[bar % 4]

# HOOK 0-5: impact at 0, braam, low drone, reverse swell into 5
place(hits, impact(5.0), 0.0, 1.0)
place(low, braam(26, 4.6, 0.8), 0.02, 0.9)
place(strings, string_pad([50, 57, 62], 5.0, att=1.5, rel=1.5, cutoff=1500), 0.0, 0.5)
place(fx, reverse_swell(1.25), 5.0 - 1.25, 0.5)
place(fx, riser(2.5, 300, 5000), 2.5, 0.35)

# BUILD 5-15 (bars 2..5): ticking pulse, staccato ostinato low, taiko on 1, growing
for bar in range(2, 6):
    t0 = bar * BAR
    root, ch = chord_at(bar - 2)
    k = (bar - 2) / 3  # 0..1 intensity
    place(low, string_pad([root, root + 12], BAR + 0.3, att=0.2, rel=0.4, cutoff=900), t0, 0.7)
    place(strings, string_pad(ch, BAR + 0.5, att=0.8, rel=0.8, cutoff=1800 + 1500 * k), t0, 0.35 + 0.25 * k)
    pat = [0, 0, 12, 0, 7, 0, 12, 7] * 2
    for i in range(16):
        place(strings, staccato(root + 12 + pat[i], cutoff=1500 + 2500 * k), t0 + i * S16, 0.22 + 0.25 * k, pan=(-0.3 if i % 2 else 0.3))
        place(drums, tick(), t0 + i * S16, 0.10 + 0.1 * k * (i % 2 == 0), pan=0.5 * (-1) ** i)
    place(drums, taiko(1.2), t0, 0.9)
    place(drums, taiko(1.0, 1.1), t0 + 2 * BEAT, 0.55 + 0.3 * k)
    if bar >= 4:
        place(drums, taiko(0.8, 1.2), t0 + 3 * BEAT + 2 * S16, 0.5)
        place(drums, small_tom(), t0 + 1.5 * BEAT, 0.35)
place(fx, riser(BAR, 250, 9000), 15.0 - BAR, 0.55)
# fill into 15
for i in range(8):
    place(drums, small_tom(1 + i * 0.04), 15.0 - BEAT * 2 + i * S16, 0.3 + i * 0.06, pan=0.4 * (-1) ** i)

# MISSION 15-35 (bars 6..13): full rhythm
for bar in range(6, 14):
    t0 = bar * BAR
    root, ch = chord_at(bar - 6)
    k = (bar - 6) / 7
    place(hits, sub_boom(2.0), t0, 0.55)
    place(low, braam(root - 12 + 12, BAR + 0.2, 0.6 + 0.4 * k), t0, 0.35 + 0.15 * k)
    place(strings, string_pad(ch + [ch[0] + 12], BAR + 0.6, att=0.4, rel=0.8, cutoff=2600 + 1500 * k), t0, 0.45)
    pat = [0, 12, 7, 12, 0, 12, 7, 15] * 2
    for i in range(16):
        place(strings, staccato(root + 24 + pat[i] - 12, cutoff=3500), t0 + i * S16, 0.30 + 0.1 * k, pan=(-0.35 if i % 2 else 0.35))
        place(drums, tick(), t0 + i * S16, 0.12 if i % 2 else 0.2, pan=0.5 * (-1) ** i)
    for s16, g, p in [(0, 1.0, 1.0), (3, 0.5, 1.15), (6, 0.7, 1.05), (8, 0.95, 1.0), (10, 0.55, 1.2), (11, 0.5, 1.25), (14, 0.7, 1.1)]:
        place(drums, taiko(1.0, p), t0 + s16 * S16, g * (0.8 + 0.2 * k))
    place(drums, snare_hit(), t0 + BEAT, 0.45 + 0.15 * k)
    place(drums, snare_hit(), t0 + 3 * BEAT, 0.45 + 0.15 * k)
    if bar % 2 == 1:
        for i in range(4):
            place(drums, small_tom(1.1 + 0.05 * i), t0 + 3 * BEAT + i * S16, 0.45, pan=0.3 * (-1) ** i)
place(fx, riser(2 * BAR, 200, 10000), 35.0 - 2 * BAR, 0.6)
place(fx, reverse_swell(1.25), 35.0 - 1.25, 0.55)

# CLIMAX 35-50 (bars 14..19): everything, choir, double-time drums, brass theme
theme = [(0, 74, 1.5), (1.5, 72, 0.5), (2, 69, 2.0), (4, 70, 1.5), (5.5, 69, 0.5), (6, 65, 2.0),
         (8, 69, 1.5), (9.5, 72, 0.5), (10, 77, 2.0), (12, 76, 2.0), (14, 74, 2.0)]  # in beats
for bar in range(14, 20):
    t0 = bar * BAR
    root, ch = chord_at(bar - 14)
    place(hits, impact(2.4) if bar in (14, 16, 18) else sub_boom(2.0), t0, 0.8 if bar in (14, 16, 18) else 0.6)
    place(low, braam(root, BAR + 0.2, 1.2), t0, 0.5)
    place(strings, string_pad(ch + [ch[0] + 12, ch[1] + 12], BAR + 0.6, att=0.15, rel=0.8, cutoff=4200), t0, 0.5)
    place(strings, choir(ch, BAR + 0.8, att=0.3, rel=1.0), t0, 0.55)
    pat = [0, 12, 7, 12, 3, 12, 7, 15] * 2
    for i in range(16):
        place(strings, staccato(root + 24 + pat[i] - 12, cutoff=4500), t0 + i * S16, 0.36, pan=(-0.4 if i % 2 else 0.4))
        place(drums, tick(), t0 + i * S16, 0.22, pan=0.5 * (-1) ** i)
        if i % 2 == 1:
            place(drums, small_tom(1.0 + 0.1 * (i % 4)), t0 + i * S16, 0.28, pan=0.35 * (-1) ** (i // 2))
    for s16 in [0, 2, 4, 6, 8, 10, 12, 13, 14, 15]:
        place(drums, taiko(1.0, 1.0 + 0.03 * (s16 % 3)), t0 + s16 * S16, 0.9 if s16 % 4 == 0 else 0.6)
    place(drums, snare_hit(), t0 + BEAT, 0.6)
    place(drums, snare_hit(), t0 + 3 * BEAT, 0.6)
for b, m, d in theme:
    tb = 14 * BAR + b * BEAT
    place(strings, brass(m - 12, d * BEAT + 0.2), tb, 0.55, pan=-0.15)
    place(strings, brass(m, d * BEAT + 0.2), tb, 0.25, pan=0.15)
# stop-time before legacy: cut everything 1 beat before 50 -> handled with gate below
place(fx, reverse_swell(BEAT * 1.6), 50.0 - BEAT * 1.6, 0.7)

# LEGACY 50-60: drop, anthem chords Bb -> C -> D major, drums carry through to a final hit at 57.5 that rings to 60
place(hits, impact(6.0), 50.0, 1.0)
for (st, ln, ch, root) in [(50.0, 2.5, [58, 62, 65, 70], 34), (52.5, 2.5, [60, 64, 67, 72], 36), (55.0, 2.5, [62, 65, 69, 74], 38), (57.5, 2.6, [62, 66, 69, 74], 38)]:
    last = st == 57.5
    place(strings, string_pad(ch + [ch[0] + 12], ln + 0.6, att=0.12 if last else 0.25, rel=0.5, cutoff=4200), st, 0.65)
    place(strings, choir(ch, ln + 0.6, att=0.15 if last else 0.4, rel=0.5), st, 0.65)
    place(low, braam(root, ln + 0.4, 1.1 if last else 0.9), st, 0.45)
for b, m, d in [(0, 74, 2), (2, 77, 1), (3, 76, 1), (4, 74, 4), (8, 76, 2), (10, 77, 2), (12, 78, 4)]:
    place(strings, brass(m - 12, d * BEAT + 0.3), 50.0 + b * BEAT, 0.5)
    place(strings, brass(m, d * BEAT + 0.3), 50.0 + b * BEAT, 0.2)
for bar in range(20, 23):          # 50 - 57.5: drums keep driving, growing
    t0 = bar * BAR; k = (bar - 20) / 2
    root = [34, 36, 38][bar - 20]
    for s16 in [0, 6, 8, 14] if bar == 20 else [0, 3, 6, 8, 10, 12, 14]:
        place(drums, taiko(1.1, 1.0), t0 + s16 * S16, 0.55 + 0.3 * k)
    place(drums, snare_hit(), t0 + BEAT, 0.35 + 0.25 * k)
    place(drums, snare_hit(), t0 + 3 * BEAT, 0.35 + 0.25 * k)
    for i in range(16):
        place(strings, staccato(root + 24 + [0, 12, 7, 12][i % 4] - 12, cutoff=4000), t0 + i * S16, 0.22 + 0.12 * k, pan=(-0.4 if i % 2 else 0.4))
        place(drums, tick(), t0 + i * S16, 0.15, pan=0.5 * (-1) ** i)
    if bar > 20: place(hits, sub_boom(2.0), t0, 0.6)
for i in range(8):                  # fill into the final hit
    place(drums, small_tom(1 + i * 0.05), 57.5 - BEAT * 2 + i * S16, 0.35 + i * 0.07, pan=0.4 * (-1) ** i)
place(fx, reverse_swell(BEAT * 2), 57.5 - BEAT * 2, 0.45)
place(hits, impact(3.0), 57.5, 1.0)
place(drums, taiko(2.0, 0.8), 57.5, 0.9)

# ---------------- mix ----------------
gate = np.ones(N)
g0, g1 = int((50.0 - BEAT) * SR), int(50.0 * SR)
gate[g0:g1] = 0.0  # hard stop for one beat (silence before the drop)
gate[g0:g0 + int(0.02 * SR)] = np.linspace(1, 0, int(0.02 * SR))
drums = verb(drums, 0.18) * gate[:, None]
strings = verb(strings, 0.35) * gate[:, None]
low = verb(low, 0.2) * gate[:, None]
hits = verb(hits, 0.25)
fx = verb(fx, 0.3)
# fx (reverse swell) is allowed through the gate on purpose

def norm(x, peak): return x / (np.abs(x).max() + 1e-9) * peak
mix = drums * 0.9 + strings * 0.8 + low * 0.7 + hits * 1.0 + fx * 0.8
mix = hp(mix, 25)
mix = np.tanh(mix / (np.abs(mix).max() + 1e-9) * 1.8) / np.tanh(1.8)
# final fade
fo0, fo1 = int(59.55 * SR), int(60.0 * SR)
mix[fo0:fo1] *= np.linspace(1, 0, fo1 - fo0)[:, None]
mix[fo1:] = 0
mix = mix[:int(60 * SR)]
mix = norm(mix, 0.89)
wavfile.write(OUT, SR, (mix * 32767).astype(np.int16))
grid = {'bpm': BPM, 'beat': BEAT, 'bar': BAR, 'sections': {'hook': 0, 'build': 5, 'mission': 15, 'climax': 35, 'legacy': 50},
        'stop': 50 - BEAT}
json.dump(grid, open(OUT.replace('.wav', '.json'), 'w'))
print('ok', mix.shape)
