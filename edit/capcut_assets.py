import sys
sys.path.insert(0, '/tmp/claude-0/s/176651119975/scratchpad/scripts')
import render as R
from edl import TITLES, LOWER, SUBS
from PIL import Image, ImageDraw
OUT = '/tmp/claude-0/s/176651119975/scratchpad/capcut'
W, H = 1080, 1920

def canvas(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))
def put(c, im, cx, cy): c.alpha_composite(im, (int(round(cx - im.width / 2)), int(round(cy - im.height / 2))))
def rule(c, y, w): ImageDraw.Draw(c).rectangle([W // 2 - w // 2, y, W // 2 + w // 2, y + 2], fill=(255, 255, 255, 255))

for i, (txt, fn, size, trk, ti, to, y) in enumerate(TITLES, 1):
    c = canvas(); put(c, R.shadowed(R.text_rgba(txt, fn, size, trk + 5), 16, 0.6), W / 2, y); rule(c, int(y + size * 0.62), 260)
    c.save(f"{OUT}/overlays/0{i}_{txt.strip('.').replace(' ', '_')}.png")
c = canvas()
for (txt, fn, size, trk, ti, to, y) in LOWER: put(c, R.shadowed(R.text_rgba(txt, fn, size, trk + 3), 8, 0.7), W / 2, y)
c.save(f'{OUT}/overlays/04_NameTag_Minister.png')
parts = {
    '05a_EndCard_AUG2026': [(R.shadowed(R.text_rgba('ASEAN UNIVERSITY GAMES 2026', 'Oswald-Medium', 50, 12), 10, 0.6), 760)],
    '05b_EndCard_MALAYSIA': [(R.shadowed(R.text_rgba('MALAYSIA', 'Anton', 200, 18), 20, 0.65), 900)],
    '05c_EndCard_EventTitle': [(R.shadowed(R.text_rgba(l, 'Oswald-Light', 30, 3), 6, 0.7), 1095 + 44 * k) for k, l in enumerate(
        ['MAJLIS PENYERAHAN BENDERA KONTINJEN MALAYSIA', 'KE ASEAN UNIVERSITY GAMES (AUG) 2026', 'DAN PENYAMPAIAN INSENTIF ATLET'])],
    '05d_EndCard_Venue': [(R.shadowed(R.text_rgba('WORLD TRADE CENTRE KUALA LUMPUR  ·  8 DISEMBER 2026', 'Oswald-Light', 24, 3, (210, 210, 210)), 6, 0.7), 1257)],
}
full = canvas()
for name, items in parts.items():
    c = canvas()
    for im, y in items: put(c, im, W / 2, y); put(full, im, W / 2, y)
    if name.startswith('05c'): rule(c, 1040, 420); rule(full, 1040, 420)
    c.save(f'{OUT}/overlays/{name}.png')
full.save(f'{OUT}/overlays/05_EndCard_full.png')

def ts(t):
    ms = int(round(t * 1000)); return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
for fname, fmt in [('Subtitles_Malay+English.srt', lambda m, e: f'{m}\n{e}'), ('Subtitles_Malay.srt', lambda m, e: m), ('Subtitles_English.srt', lambda m, e: e)]:
    with open(f'{OUT}/subtitles/{fname}', 'w', encoding='utf-8') as f:
        for k, (ti, to, m, e) in enumerate(SUBS, 1):
            f.write(f'{k}\n{ts(ti)} --> {ts(to)}\n{fmt(m, e)}\n\n')
print('ok')
