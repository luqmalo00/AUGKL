"""Frame-by-frame compositor: reframing, speed ramps, transitions, grade, grain, typography.
usage: render.py <frame_start> <frame_end> <out.mp4>"""
import sys, subprocess, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, '/tmp/claude-0/s/176651119975/scratchpad/scripts')
from edl import SHOTS, WHIPS, PUNCHES, FLASHES, BLACK, TITLES, LOWER, SUBS

BASE = '/tmp/claude-0/s/176651119975/scratchpad'
FPS = 30; W, H = 1080, 1920
DJI_W, DJI_H = 1404, 2496
FONTS = {k: f'{BASE}/fonts/{k}.ttf' for k in ['Anton', 'Oswald-Medium', 'Oswald-Light', 'Oswald-Bold', 'Inter-SemiBold', 'Inter-Regular', 'Inter-ExtraBold', 'Montserrat-Black', 'BebasNeue']}
cv2.setNumThreads(1)
import os
NOTEXT = os.environ.get('NOTEXT') == '1'

def ease(x):  # smoothstep
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

def kf(keys, x):
    """eased interpolation of [(x, v), ...]"""
    if len(keys) == 1 or x <= keys[0][0]: return keys[0][1]
    for (x0, v0), (x1, v1) in zip(keys, keys[1:]):
        if x <= x1: return v0 + (v1 - v0) * ease((x - x0) / (x1 - x0))
    return keys[-1][1]

def lin(keys, x):
    if len(keys) == 1 or x <= keys[0][0]: return keys[0][1]
    for (x0, v0), (x1, v1) in zip(keys, keys[1:]):
        if x <= x1: return v0 + (v1 - v0) * (x - x0) / (x1 - x0)
    return keys[-1][1]

def src_time(shot, t):
    """source time for global output time t"""
    if 'smap' in shot:
        segs = shot['smap']; o, s = segs[0]
        for (oo, ss) in segs:
            if t >= oo: o, s = oo, ss
        return s + (t - o)
    rel = t - shot['t0']
    # integrate speed curve
    n = max(1, int(rel * 240)); acc = 0.0
    for i in range(n):
        acc += lin(shot['speed'], (i + 0.5) * rel / n) * rel / n
    return shot['src'] + acc

def speed_at(shot, t):
    if 'smap' in shot: return 1.0
    return lin(shot['speed'], t - shot['t0'])

class Clip:
    def __init__(self, shot):
        self.shot = shot
        clip = shot['clip']; self.dji = clip.startswith('DJI')
        path = f"{BASE}/raw/{clip}.{'mp4' if self.dji else 'MP4'}"
        t0, t1 = shot['t0'], shot['t1']
        ts = [src_time(shot, t0 + i / FPS) for i in range(int(round((t1 - t0) * FPS)) + 2)]
        self.ss = max(0.0, min(ts) - 0.06); dur = max(ts) - self.ss + 0.15
        self.fps = 30000 / 1001 if self.dji else 50.0
        self.sw, self.sh = (DJI_W, DJI_H) if self.dji else (1920, 1080)
        vf = f'scale={DJI_W}:{DJI_H}:flags=lanczos' if self.dji else 'null'
        cmd = ['ffmpeg', '-v', 'error', '-ss', f'{self.ss:.4f}', '-i', path, '-t', f'{dur:.4f}', '-map', '0:v:0', '-vf', vf,
               '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']
        raw = subprocess.run(cmd, capture_output=True).stdout
        fs = self.sw * self.sh * 3
        self.frames = [np.frombuffer(raw[i * fs:(i + 1) * fs], np.uint8).reshape(self.sh, self.sw, 3) for i in range(len(raw) // fs)]
        # per-shot exposure/white-balance normalisation from a middle frame
        mid = self.frames[len(self.frames) // 2].astype(np.float32) / 255
        small = cv2.resize(mid, (192, int(192 * self.sh / self.sw)))
        lum = small @ np.array([0.0722, 0.7152, 0.2126], np.float32)
        med = float(np.median(lum))
        self.gain = float(np.clip(0.36 / max(med, 1e-3), 0.85, 1.45)) if not self.dji else float(np.clip(0.40 / max(med, 1e-3), 0.85, 1.25))
        m = (lum > 0.15) & (lum < 0.85)
        if m.sum() > 100:
            means = small[m].mean(0); g = means.mean()
            self.wb = (1 + 0.25 * (g / np.maximum(means, 1e-3) - 1)).astype(np.float32)
        else:
            self.wb = np.ones(3, np.float32)

    def frame_at(self, st, blend):
        f = (st - self.ss) * self.fps
        i0 = int(math.floor(f)); fr = f - i0
        n = len(self.frames)
        a = self.frames[min(max(i0, 0), n - 1)]
        if not blend or fr < 0.12 or fr > 0.88:
            return self.frames[min(max(int(round(f)), 0), n - 1)]
        b = self.frames[min(max(i0 + 1, 0), n - 1)]
        return cv2.addWeighted(a, 1 - fr, b, fr, 0)

def render_shot(clip, t, extra_zoom=1.0, extra_tx=0.0):
    shot = clip.shot
    st = src_time(shot, t)
    sp = speed_at(shot, t)
    img = clip.frame_at(st, blend=(sp < 0.95 and not clip.dji) or (clip.dji and sp < 0.9))
    rel = t - shot['t0']
    z = kf(shot.get('zoom', [(0, 1.0)]), rel) * extra_zoom
    ch = clip.sh / z; cw = ch * 9 / 16
    cx = kf(shot['cx'], st) if 'cx' in shot else clip.sw / 2
    cy = kf(shot['cy'], rel) if 'cy' in shot else clip.sh / 2
    cx = min(max(cx, cw / 2), clip.sw - cw / 2); cy = min(max(cy, ch / 2), clip.sh - ch / 2)
    s = H / ch
    M = np.array([[s, 0, -(cx - cw / 2) * s + extra_tx], [0, s, -(cy - ch / 2) * s]], np.float32)
    out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT101)
    if s > 1.25:  # upscaled landscape source: gentle unsharp mask
        bl = cv2.GaussianBlur(out, (0, 0), 1.4)
        out = cv2.addWeighted(out, 1.35, bl, -0.35, 0)
    return out, clip

# ---------------- grade ----------------
def build_curve():
    x = np.linspace(0, 1.6, 4096, dtype=np.float32)
    v = np.clip((x - 0.018) / 0.982, 0, None)
    # highlight shoulder (smooth roll-off above 0.75)
    k = 0.75
    v = np.where(v < k, v, k + (1 - k) * np.tanh((v - k) / (1 - k)))
    s = v * v * (3 - 2 * v)
    v = v + (s - v) * 0.32           # controlled S-curve
    v = np.clip(v, 0, 1) ** 1.04     # slightly deeper blacks
    return v.astype(np.float32)
CURVE = build_curve()
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.28 * (((xx - W / 2) / (W / 2)) ** 2 * 0.6 + ((yy - H / 2) / (H / 2)) ** 2 * 0.8) ** 1.2).clip(0.6, 1)[..., None].astype(np.float32)
SH_TONE = np.array([0.020, 0.004, -0.010], np.float32)   # BGR: cool shadows
HI_TONE = np.array([-0.012, 0.006, 0.020], np.float32)   # BGR: warm highlights
rng = np.random.default_rng(1234)

def grade(img_u8, gain, wb):
    x = img_u8.astype(np.float32) * (1 / 255)
    x *= (wb * gain)[None, None, :]
    idx = np.clip(x * (4095 / 1.6), 0, 4095).astype(np.int32)
    x = CURVE[idx]
    lum = x @ np.array([0.0722, 0.7152, 0.2126], np.float32)
    l3 = lum[..., None]
    x = l3 + (x - l3) * 1.10                      # rich but controlled saturation
    x += (1 - l3) ** 2 * SH_TONE + l3 ** 2 * HI_TONE
    x *= VIG
    g = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    x += (g * 0.022 * (0.35 + l3[..., 0] * (1 - l3[..., 0]) * 2.2))[..., None]
    return np.clip(x * 255, 0, 255).astype(np.uint8)

# ---------------- typography ----------------
_font_cache = {}
def font(name, size):
    k = (name, size)
    if k not in _font_cache: _font_cache[k] = ImageFont.truetype(FONTS[name], size)
    return _font_cache[k]

def text_rgba(text, fname, size, tracking, fill=(255, 255, 255)):
    f = font(fname, size)
    widths = [f.getlength(c) for c in text]
    tw = int(sum(widths) + tracking * (len(text) - 1)) + 40
    asc, desc = f.getmetrics(); th = asc + desc + 40
    im = Image.new('RGBA', (max(tw, 1), th), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 20
    for c, w in zip(text, widths):
        d.text((x, 20), c, font=f, fill=fill + (255,)); x += w + tracking
    return im

def shadowed(im, radius=10, opacity=0.55):
    a = im.split()[-1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(a.point(lambda v: int(v * opacity)))
    sh = sh.filter(ImageFilter.GaussianBlur(radius))
    out = Image.new('RGBA', im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (0, 4)); out.alpha_composite(im)
    return out

def paste(frame, im, cx, cy, alpha):
    if alpha <= 0: return
    arr = np.asarray(im).astype(np.float32)
    h, w = arr.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if xa >= xb or ya >= yb: return
    sub = arr[ya - y0:yb - y0, xa - x0:xb - x0]
    a = sub[..., 3:4] / 255 * alpha
    rgb = sub[..., [2, 1, 0]]
    roi = frame[ya:yb, xa:xb].astype(np.float32)
    frame[ya:yb, xa:xb] = (roi * (1 - a) + rgb * a).astype(np.uint8)

def wrap(text, fname, size, maxw):
    f = font(fname, size); words = text.split(); lines = []; cur = ''
    for w_ in words:
        cand = (cur + ' ' + w_).strip()
        if f.getlength(cand) > maxw and cur: lines.append(cur); cur = w_
        else: cur = cand
    lines.append(cur); return lines

def draw_titles(frame, t):
    for (txt, fn, size, trk, ti, to, y) in TITLES:
        if not (ti <= t <= to): continue
        a_in = ease((t - ti) / 0.22); a_out = 1 - ease((t - (to - 0.25)) / 0.25)
        a = min(a_in, a_out)
        prog = (t - ti) / (to - ti)
        tracking = trk + 10 * prog                        # slow letter-spacing drift
        scale = 1.10 - 0.10 * ease((t - ti) / 0.35) + 0.03 * prog
        im = shadowed(text_rgba(txt, fn, int(size * scale), tracking), 16, 0.6)
        paste(frame, im, W / 2, y, a)
        # thin accent rule under the title
        lw = int(260 * ease((t - ti - 0.1) / 0.4))
        if lw > 2:
            y2 = int(y + size * scale * 0.62)
            seg = frame[y2:y2 + 3, W // 2 - lw // 2:W // 2 + lw // 2].astype(np.float32)
            frame[y2:y2 + 3, W // 2 - lw // 2:W // 2 + lw // 2] = (seg * (1 - a) + 255 * a).astype(np.uint8)
    for (txt, fn, size, trk, ti, to, y) in LOWER:
        if not (ti <= t <= to): continue
        a = min(ease((t - ti) / 0.25), 1 - ease((t - (to - 0.25)) / 0.25))
        im = shadowed(text_rgba(txt, fn, size, trk + 2 * (t - ti)), 8, 0.7)
        paste(frame, im, W / 2, y + 10 * (1 - ease((t - ti) / 0.3)), a)

def draw_subs(frame, t):
    for (ti, to, ms, en) in SUBS:
        if not (ti <= t <= to): continue
        a = min(ease((t - ti) / 0.12), 1 - ease((t - (to - 0.12)) / 0.12))
        lines = wrap(ms, 'Inter-SemiBold', 46, 900)
        y = 1395 - (len(lines) - 1) * 30
        for ln in lines:
            paste(frame, shadowed(text_rgba(ln, 'Inter-SemiBold', 46, 0.5), 7, 0.85), W / 2, y, a); y += 60
        paste(frame, shadowed(text_rgba(en, 'Inter-Regular', 34, 0.5, (225, 225, 225)), 6, 0.85), W / 2, y + 4, a * 0.92)

def draw_endcard(frame, t):
    if t < 55.0: return
    def fade(ti, d=0.45): return ease((t - ti) / d) * (1 - ease((t - 59.0) / 0.8))
    paste(frame, shadowed(text_rgba('ASEAN UNIVERSITY GAMES 2026', 'Oswald-Medium', 50, 6 + 2 * (t - 55)), 10, 0.6), W / 2, 760, fade(55.25))
    sc = 1.06 - 0.06 * ease((t - 55.6) / 0.6)
    paste(frame, shadowed(text_rgba('MALAYSIA', 'Anton', int(200 * sc), 12 + 3 * (t - 55.6)), 20, 0.65), W / 2, 900, fade(55.6, 0.35))
    a = fade(56.3)
    lw = int(420 * ease((t - 56.2) / 0.5))
    if lw > 2:
        seg = frame[1040:1043, W // 2 - lw // 2:W // 2 + lw // 2].astype(np.float32)
        frame[1040:1043, W // 2 - lw // 2:W // 2 + lw // 2] = (seg * (1 - a) + 255 * a).astype(np.uint8)
    y = 1095
    for ln in ['MAJLIS PENYERAHAN BENDERA KONTINJEN MALAYSIA', 'KE ASEAN UNIVERSITY GAMES (AUG) 2026', 'DAN PENYAMPAIAN INSENTIF ATLET']:
        paste(frame, shadowed(text_rgba(ln, 'Oswald-Light', 30, 3), 6, 0.7), W / 2, y, a); y += 44
    paste(frame, shadowed(text_rgba('WORLD TRADE CENTRE KUALA LUMPUR  ·  8 DISEMBER 2026', 'Oswald-Light', 24, 3, (210, 210, 210)), 6, 0.7), W / 2, y + 30, fade(56.7))

# ---------------- main loop ----------------
def main(f0, f1, outp):
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709',
                            '-color_primaries', 'bt709', '-color_trc', 'bt709', outp], stdin=subprocess.PIPE)
    cache = {}
    for fi in range(f0, f1):
        t = fi / FPS
        active = [i for i, s in enumerate(SHOTS) if s['t0'] - 1e-6 <= t < s['t1'] - 1e-6]
        for k in list(cache):
            if k not in active and SHOTS[k]['t1'] < t: del cache[k]
        for i in active:
            if i not in cache: cache[i] = Clip(SHOTS[i])
        frame = None
        if active and not any(a <= t < b for a, b in BLACK):
            layers = []
            for i in active:
                s = SHOTS[i]; ez, tx = 1.0, 0.0
                # punch-in transitions (seamless zoom)
                for pc in PUNCHES:
                    if abs(s['t0'] - pc) < 1e-6 and t - pc < 0.25: ez *= 1 + 0.22 * (1 - ease((t - pc) / 0.25))
                    if abs(s['t1'] - pc) < 1e-6 and pc - t < 0.13: ez *= 1 + 0.18 * ease(1 - (pc - t) / 0.13)
                # impact punch
                for ft, amt in FLASHES.items():
                    if 0 <= t - ft < 0.3: ez *= 1 + 0.07 * amt * (1 - ease((t - ft) / 0.3))
                # whip pans
                blur = 0
                for wc, d in WHIPS.items():
                    if abs(s['t1'] - wc) < 1e-6 and wc - 0.1 <= t < wc:
                        e = ((t - (wc - 0.1)) / 0.1) ** 2; tx = -d * W * 0.55 * e; blur = int(4 + 150 * e)
                    if abs(s['t0'] - wc) < 1e-6 and wc <= t < wc + 0.1:
                        e = (1 - (t - wc) / 0.1) ** 2; tx = d * W * 0.55 * e; blur = int(4 + 150 * e)
                img, c = render_shot(cache[i], t, ez, tx)
                if blur > 4: img = cv2.blur(img, (blur, 1))
                for pc in PUNCHES:
                    if (abs(s['t0'] - pc) < 1e-6 and t - pc < 0.12) or (abs(s['t1'] - pc) < 1e-6 and pc - t < 0.09):
                        img = cv2.addWeighted(img, 0.5, cv2.GaussianBlur(img, (0, 0), 6), 0.5, 0)
                layers.append((s, grade(img, c.gain, c.wb)))
            frame = layers[0][1]
            if len(layers) > 1:
                s2, img2 = layers[1]
                p = (t - s2['t0']) / (layers[0][0]['t1'] - s2['t0'])
                if s2.get('trans_in') == 'mask':
                    # reveal the next shot through the dark foreground silhouettes of the outgoing shot
                    lum = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
                    lum = cv2.GaussianBlur(lum, (0, 0), 9)
                    thr = ease(p) * 1.15
                    m = np.clip((thr - lum) / 0.12, 0, 1)[..., None]
                    frame = (frame * (1 - m) + img2 * m).astype(np.uint8)
                else:
                    frame = cv2.addWeighted(frame, 1 - ease(p), img2, ease(p), 0)
            # flashes
            for ft, amt in FLASHES.items():
                if 0 <= t - ft < 0.25:
                    k = amt * math.exp(-(t - ft) / 0.05)
                    frame = cv2.addWeighted(frame, 1.0, np.full_like(frame, 255), k * 0.6, 0)
            if SHOTS[active[-1]].get('fx') == 'endcard':
                k = ease((t - 55.0) / 1.2)
                dark = (frame.astype(np.float32) * (1 - 0.55 * k)).astype(np.uint8)
                frame = cv2.addWeighted(dark, 1 - 0.6 * k, cv2.GaussianBlur(dark, (0, 0), 8), 0.6 * k, 0)
        else:
            frame = np.zeros((H, W, 3), np.uint8)
        if t < 0.35:  # fade up from black
            frame = (frame.astype(np.float32) * ease(t / 0.35)).astype(np.uint8)
        frame = np.ascontiguousarray(frame)
        if not NOTEXT:
            draw_titles(frame, t); draw_subs(frame, t); draw_endcard(frame, t)
        if t > 59.2:
            frame = (frame.astype(np.float32) * (1 - ease((t - 59.2) / 0.8))).astype(np.uint8)
        enc.stdin.write(frame.tobytes())
        if fi % 60 == 0: print(outp, fi, flush=True)
    enc.stdin.close(); enc.wait()

if __name__ == '__main__':
    main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
