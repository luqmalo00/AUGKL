"""Final audio mix: original score + original speech (ducking) + native ambience + transition SFX."""
import sys, subprocess, numpy as np
from scipy import signal
from scipy.io import wavfile
sys.path.insert(0, '/tmp/claude-0/s/176651119975/scratchpad/scripts')
from edl import SHOTS, SPEECH, WHIPS, PUNCHES, BLACK

BASE = '/tmp/claude-0/s/176651119975/scratchpad'
SR = 48000; N = 60 * SR
rng = np.random.default_rng(3)

def load(clip, a, b):
    ext = 'mp4' if clip.startswith('DJI') else 'MP4'
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a:.4f}', '-i', f'{BASE}/raw/{clip}.{ext}', '-t', f'{b - a:.4f}', '-map', '0:a:0',
                          '-ac', '2', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).reshape(-1, 2).astype(np.float32) / 32768

def place(buf, x, t, g=1.0):
    i = int(round(t * SR)); n = min(len(x), N - i)
    if n > 0: buf[i:i + n] += x[:n] * g

def fades(x, fi=0.025, fo=0.025):
    x = x.copy(); a, b = int(fi * SR), int(fo * SR)
    if a: x[:a] *= np.linspace(0, 1, a)[:, None]
    if b: x[-b:] *= np.linspace(1, 0, b)[:, None]
    return x

def sos(kind, f, order=2): return signal.butter(order, f, kind, fs=SR, output='sos')

# ---------- speech ----------
speech = np.zeros((N, 2), np.float32)
speech_on = np.zeros(N, np.float32)
for key, (clip, segs) in SPEECH.items():
    for (o, s, e) in segs:
        x = load(clip, s, e)
        x = signal.sosfilt(sos('high', 95), x, axis=0)
        place(speech, fades(x, 0.03, 0.04), o)
        speech_on[int(o * SR):int((o + e - s) * SR)] = 1
# simple vocal compressor (RMS, 4:1 above threshold), then presence lift
mono = speech.mean(1)
env = np.sqrt(signal.sosfilt(sos('low', 8), mono ** 2).clip(1e-10))
lvl = 20 * np.log10(env + 1e-9); thr = -26
gr = np.where(lvl > thr, (thr - lvl) * (1 - 1 / 4), 0)
speech *= (10 ** (gr / 20))[:, None]
pres = signal.sosfilt(signal.butter(2, [2500, 5000], 'band', fs=SR, output='sos'), speech, axis=0)
speech = speech + pres * 0.25
act = speech_on > 0
speech *= 0.20 / (np.sqrt((speech[act] ** 2).mean()) + 1e-9)   # target speech RMS
mono_speech = speech.mean(1, keepdims=True)
speech = np.repeat(mono_speech, 2, 1)                        # centred dialogue

# ---------- ducking envelope (music down ~-11 dB under speech, 120 ms attack, 350 ms release) ----------
duck_target = np.where(signal.convolve(speech_on, np.ones(int(0.15 * SR)), mode='same') > 0, 10 ** (-11 / 20), 1.0)
duck = np.empty(N, np.float32); g = 1.0
att, rel = np.exp(-1 / (0.12 * SR)), np.exp(-1 / (0.35 * SR))
for i in range(0, N, 64):
    tgt = duck_target[i]
    c = att if tgt < g else rel
    g = tgt + (g - tgt) * c ** 64
    duck[i:i + 64] = g

# ---------- score ----------
sr_, score = wavfile.read(f'{BASE}/audio/score.wav'); score = score.astype(np.float32) / 32768
score = score[:N]
score = signal.sosfilt(sos('high', 30), score, axis=0)
# tame low-mid build-up, keep sub
low_shelf_cut = signal.sosfilt(signal.butter(2, [120, 380], 'band', fs=SR, output='sos'), score, axis=0)
score = score - low_shelf_cut * 0.35
score *= duck[:, None]

# ---------- native ambience per shot (crowd, room tone, applause) ----------
amb = np.zeros((N, 2), np.float32)
for s in SHOTS:
    st = s.get('src', None)
    if st is None:  # speech-sync shots: dialogue track already covers them
        continue
    d = s['t1'] - s['t0']
    x = load(s['clip'], st, st + d + 0.08)
    if len(x) == 0: continue
    x = signal.sosfilt(sos('high', 150), x, axis=0)
    place(amb, fades(x, 0.04, 0.06), s['t0'])
amb *= 0.09 / (np.sqrt((amb ** 2).mean()) + 1e-9)
amb_gain = np.where(signal.convolve(speech_on, np.ones(int(0.3 * SR)), mode='same') > 0, 0.25, 1.0)
amb_gain = signal.sosfilt(sos('low', 6), amb_gain)
amb *= amb_gain[:, None]
for a, b in BLACK: amb[int(a * SR):int(b * SR)] = 0

# ---------- SFX ----------
def whoosh(length=0.5, lo=300, hi=4500):
    n = int(length * SR); t = np.arange(n) / SR
    nz = rng.standard_normal((n, 2)).astype(np.float32); out = np.zeros_like(nz)
    blocks = 20
    for b in range(blocks):
        s0, s1 = b * n // blocks, (b + 1) * n // blocks
        fc = lo + (hi - lo) * np.sin(np.pi * b / (blocks - 1)) ** 2
        out[s0:s1] = signal.sosfilt(signal.butter(2, [fc * 0.6, min(fc * 1.7, 20000)], 'band', fs=SR, output='sos'), nz[s0:s1], axis=0)
    env = np.sin(np.pi * t / length) ** 3
    pan = np.stack([np.linspace(1.2, 0.4, n), np.linspace(0.4, 1.2, n)], 1)
    return out * env[:, None] * pan

sfx = np.zeros((N, 2), np.float32)
for tc in WHIPS: place(sfx, whoosh(0.42), tc - 0.26, 0.07)
for tc in PUNCHES: place(sfx, whoosh(0.30, 600, 7000), tc - 0.2, 0.045)
place(sfx, whoosh(0.7, 200, 3000), 0.75, 0.05)  # mask reveal

mix = score * 0.95 + speech * 1.0 + amb * 0.8 + sfx
mix = np.tanh(mix * 1.1) / 1.1
mix[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))[:, None]
wavfile.write(f'{BASE}/audio/mix_pre.wav', SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
print('mixed')
def db(x): return 20*np.log10(np.sqrt((x**2).mean())+1e-9)
for a,b in [(0.3,5),(15.6,20.8),(21.8,30.9),(33.4,34.2)]:
    i,j=int(a*SR),int(b*SR)
    print(f'{a}-{b}: speech {db(speech[i:j]):.1f} dB  music {db(score[i:j]*0.95):.1f} dB  amb {db(amb[i:j]*0.8):.1f}')
# ---- export stems for the CapCut workfile (same gain as the loudness-normalised master) ----
if len(sys.argv) > 1 and sys.argv[1] == 'stems':
    _, fin = wavfile.read(f'{BASE}/audio/mix.wav'); fin = fin.astype(np.float32) / 32768
    pre = np.clip(mix, -1, 1)
    g = np.sqrt((fin ** 2).mean()) / np.sqrt((pre ** 2).mean())
    _, raw_score = wavfile.read(f'{BASE}/audio/score.wav'); raw_score = raw_score.astype(np.float32)[:N] / 32768
    for name, x in [('2_Dialogue_Minister', speech), ('3_Music_ducked', score * 0.95), ('4_Music_no-ducking', raw_score * 0.95 * np.sqrt((score**2).mean()/((raw_score*duck[:,None])**2).mean())),
                    ('5_Ambience_crowd', amb * 0.8), ('6_SFX_whooshes', sfx)]:
        y = np.clip(x * g, -1, 1)
        wavfile.write(f'{BASE}/capcut/audio/{name}.wav', SR, (y * 32767).astype(np.int16))
    print('stems gain', g)
