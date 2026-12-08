"""Edit decision list. Times in seconds. Output 1080x1920 @30fps, 60.0s. Beat = 0.625s (96 BPM).
cx/cy keyframes are in SOURCE pixel coords keyed by SOURCE time (Sony 1920x1080; DJI decoded at 1404x2496).
speed: list of (rel_out_time, speed) breakpoints.  smap: speech-sync piecewise map [(out_t, src_t), ...].
"""
BEAT = 0.625

# --- speech excerpts: (out_start, src_start, src_end) segments; audio and synced visuals share these maps
SPEECH = {
    'A': ('C0013', [(0.25, 1.15, 2.80), (2.00, 3.25, 4.25), (3.10, 4.55, 5.30), (4.00, 5.75, 6.85)]),
    'B': ('C0013', [(15.50, 7.55, 10.95), (19.00, 11.75, 13.62)]),
    'C': ('C0015', [(21.75, 0.25, 1.65), (23.25, 2.45, 10.15)]),
    'D': ('C0015', [(33.35, 16.90, 17.75)]),
}

def smap_of(key):
    return [(o, s) for (o, s, e) in SPEECH[key][1]]

SHOTS = [
    # ---------------- HOOK 0-5
    dict(t0=0.000, t1=1.250, clip='C0029', src=3.3, speed=[(0, 0.6)], cx=[(3.3, 1550)], zoom=[(0, 1.05), (1.25, 1.12)]),
    dict(t0=0.950, t1=2.500, clip='C0006', src=0.8, speed=[(0, 0.6)], cx=[(0.8, 1085), (2.0, 1110)], zoom=[(0, 1.0), (1.55, 1.06)], trans_in='mask'),
    dict(t0=2.500, t1=5.000, clip='C0013', smap=smap_of('A'), cx=[(2.0, 920), (4.0, 960), (6.0, 900)], zoom=[(0, 1.15), (2.5, 1.28)], cy=[(0, 470)]),
    # ---------------- BUILD 5-15
    dict(t0=5.000, t1=7.500, clip='DJI_0659', src=2.0, speed=[(0, 1.0), (1.9, 1.0), (2.5, 2.2)], zoom=[(0, 1.0), (2.5, 1.10)]),
    dict(t0=7.500, t1=8.750, clip='DJI_0658', src=3.5, speed=[(0, 1.0)], zoom=[(0, 1.12), (1.25, 1.18)], cy=[(0, 1350)]),
    dict(t0=8.750, t1=10.000, clip='C0018', src=2.5, speed=[(0, 0.6)], cx=[(2.5, 1000), (3.3, 970)], zoom=[(0, 1.3), (1.25, 1.36)], cy=[(0, 430)]),
    dict(t0=10.000, t1=11.250, clip='DJI_0661', src=5.2, speed=[(0, 1.6), (0.45, 0.5), (1.25, 0.5)], zoom=[(0, 1.15), (1.25, 1.22)], cy=[(0, 1150)]),
    dict(t0=11.250, t1=13.750, clip='DJI_0664', src=0.3, speed=[(0, 0.8)], zoom=[(0, 1.0), (2.5, 1.10)]),
    dict(t0=13.750, t1=14.375, clip='C0007', src=0.8, speed=[(0, 0.8)], cx=[(0.8, 1200)], zoom=[(0, 1.12)], cy=[(0, 500)]),
    dict(t0=14.375, t1=15.000, clip='DJI_0660', src=1.0, speed=[(0, 1.0)], zoom=[(0, 1.2), (0.625, 1.3)], cy=[(0, 1500)]),
    # ---------------- MISSION 15-35
    dict(t0=15.000, t1=17.500, clip='C0026', src=7.6, speed=[(0, 1.0), (1.0, 1.0), (1.3, 0.5), (2.5, 0.5)], cx=[(7.6, 1250), (8.6, 1330), (9.6, 1420)], zoom=[(0, 1.05), (2.5, 1.12)], cy=[(0, 470)]),
    dict(t0=17.500, t1=18.750, clip='C0013', smap=smap_of('B'), cx=[(9.0, 1000), (10.5, 960)], zoom=[(0, 1.25), (1.25, 1.3)], cy=[(0, 420)]),
    dict(t0=18.750, t1=20.000, clip='DJI_0678', src=2.0, speed=[(0, 0.8)], zoom=[(0, 1.18), (1.25, 1.1)], cy=[(0, 1150)]),
    dict(t0=20.000, t1=21.250, clip='C0005', src=5.0, speed=[(0, 0.6)], cx=[(5.0, 860)], zoom=[(0, 1.22), (1.25, 1.28)], cy=[(0, 450)]),
    dict(t0=21.250, t1=22.500, clip='DJI_0673', src=0.5, speed=[(0, 1.0)], zoom=[(0, 1.15), (1.25, 1.2)], cy=[(0, 1150)]),
    dict(t0=22.500, t1=23.125, clip='C0015', smap=smap_of('C'), cx=[(0, 880)], zoom=[(0, 1.3)], cy=[(0, 560)]),
    dict(t0=23.125, t1=24.375, clip='DJI_0681', src=4.0, speed=[(0, 1.0)], zoom=[(0, 1.12), (1.25, 1.2)], cy=[(0, 1400)]),
    dict(t0=24.375, t1=25.625, clip='C0029', src=0.8, speed=[(0, 0.7)], cx=[(0.8, 1100), (1.8, 1000)], zoom=[(0, 1.0), (1.25, 1.06)]),
    dict(t0=25.625, t1=26.875, clip='C0015', smap=smap_of('C'), cx=[(0, 875)], zoom=[(0, 1.38), (1.25, 1.42)], cy=[(0, 520)]),
    dict(t0=26.875, t1=28.125, clip='DJI_0676', src=2.0, speed=[(0, 1.0)], zoom=[(0, 1.15), (1.25, 1.2)], cy=[(0, 1100)]),
    dict(t0=28.125, t1=29.375, clip='C0027', src=3.6, speed=[(0, 0.8)], cx=[(3.6, 960), (4.6, 1120)], zoom=[(0, 1.05)], cy=[(0, 480)]),
    dict(t0=29.375, t1=30.625, clip='C0015', smap=smap_of('C'), cx=[(0, 900)], zoom=[(0, 1.12), (1.25, 1.18)], cy=[(0, 560)]),
    dict(t0=30.625, t1=31.875, clip='DJI_0677', src=0.4, speed=[(0, 0.8)], zoom=[(0, 1.1), (1.25, 1.16)], cy=[(0, 1250)]),
    dict(t0=31.875, t1=33.125, clip='DJI_0680', src=2.0, speed=[(0, 1.0)], zoom=[(0, 1.15), (1.25, 1.22)], cy=[(0, 1450)]),
    dict(t0=33.125, t1=34.375, clip='C0015', smap=smap_of('D'), cx=[(0, 870)], zoom=[(0, 1.35), (1.25, 1.5)], cy=[(0, 470)]),
    dict(t0=34.375, t1=35.000, clip='C0006', src=2.4, speed=[(0, 1.0)], cx=[(2.4, 1150)], zoom=[(0, 1.0), (0.625, 1.35)], cy=[(0, 560)]),
    # ---------------- CLIMAX 35-50
    dict(t0=35.000, t1=36.250, clip='DJI_0672', src=4.0, speed=[(0, 0.8)], zoom=[(0, 1.05), (1.25, 1.12)], cy=[(0, 1250)]),
    dict(t0=36.250, t1=36.875, clip='C0021', src=0.6, speed=[(0, 1.0)], cx=[(0.6, 1040)], zoom=[(0, 1.12)], cy=[(0, 560)]),
    dict(t0=36.875, t1=37.500, clip='C0022', src=4.2, speed=[(0, 1.0)], cx=[(4.2, 900)], zoom=[(0, 1.12)], cy=[(0, 540)]),
    dict(t0=37.500, t1=38.125, clip='DJI_0662', src=9.0, speed=[(0, 1.0)], zoom=[(0, 1.2)], cy=[(0, 1300)]),
    dict(t0=38.125, t1=39.375, clip='C0009', src=3.0, speed=[(0, 0.7)], cx=[(3.0, 980)], zoom=[(0, 1.18), (1.25, 1.24)], cy=[(0, 470)]),
    dict(t0=39.375, t1=40.000, clip='C0023', src=2.6, speed=[(0, 1.0)], cx=[(2.6, 1040), (3.3, 1100)], zoom=[(0, 1.1)], cy=[(0, 560)]),
    dict(t0=40.000, t1=40.625, clip='C0024', src=0.8, speed=[(0, 1.0)], cx=[(0.8, 860)], zoom=[(0, 1.1)], cy=[(0, 540)]),
    dict(t0=40.625, t1=41.250, clip='DJI_0679', src=6.0, speed=[(0, 1.0)], zoom=[(0, 1.15)], cy=[(0, 1300)]),
    dict(t0=41.250, t1=42.500, clip='C0025', src=1.2, speed=[(0, 0.8)], cx=[(1.2, 960)], zoom=[(0, 1.05), (1.25, 1.1)], cy=[(0, 560)]),
    dict(t0=42.500, t1=43.125, clip='C0030', src=4.3, speed=[(0, 1.0)], cx=[(4.3, 960)], zoom=[(0, 1.15)], cy=[(0, 600)]),
    dict(t0=43.125, t1=43.750, clip='DJI_0661', src=14.5, speed=[(0, 1.0)], zoom=[(0, 1.2)], cy=[(0, 1300)]),
    dict(t0=43.750, t1=45.000, clip='C0001', src=5.5, speed=[(0, 0.8)], cx=[(5.5, 950), (6.5, 1000)], zoom=[(0, 1.08)], cy=[(0, 600)]),
    dict(t0=45.000, t1=45.625, clip='C0009', src=6.0, speed=[(0, 1.0)], cx=[(6.0, 1050)], zoom=[(0, 1.15)], cy=[(0, 560)]),
    dict(t0=45.625, t1=46.250, clip='DJI_0666', src=1.0, speed=[(0, 1.2)], zoom=[(0, 1.05)]),
    dict(t0=46.250, t1=47.500, clip='C0028', src=1.0, speed=[(0, 0.6), (0.9, 0.6), (1.25, 2.0)], cx=[(1.0, 1000), (2.0, 1100)], zoom=[(0, 1.05)], cy=[(0, 520)]),
    dict(t0=47.500, t1=48.750, clip='DJI_0674', src=1.5, speed=[(0, 1.0)], zoom=[(0, 1.12), (1.25, 1.2)], cy=[(0, 1150)]),
    dict(t0=48.750, t1=49.375, clip='C0029', src=6.0, speed=[(0, 0.8)], cx=[(6.0, 1500)], zoom=[(0, 1.05), (0.625, 1.15)]),
    # 49.375-50.000: black (musical stop)
    # ---------------- LEGACY 50-60
    dict(t0=50.000, t1=53.750, clip='DJI_0681', src=10.5, speed=[(0, 0.8)], zoom=[(0, 1.0), (3.75, 1.14)], cy=[(0, 1350)]),
    dict(t0=53.550, t1=55.000, clip='C0005', src=5.2, speed=[(0, 0.5)], cx=[(5.2, 860)], zoom=[(0, 1.28), (1.45, 1.34)], cy=[(0, 440)], trans_in='dissolve'),
    dict(t0=55.000, t1=60.000, clip='DJI_0678', src=4.5, speed=[(0, 0.6)], zoom=[(0, 1.25), (5.0, 1.1)], cy=[(0, 1100)], fx='endcard'),
]

WHIPS = {7.500: 1, 10.000: -1, 18.750: 1, 26.875: -1, 31.875: 1, 38.125: -1, 41.250: 1, 45.625: -1, 47.500: 1}
PUNCHES = [8.750, 13.750, 24.375, 30.625, 36.250, 43.125]
FLASHES = {5.0: 0.35, 15.0: 0.5, 35.0: 0.6, 40.0: 0.25, 45.0: 0.25, 50.0: 0.7, 55.0: 0.3}
BLACK = [(49.375, 50.0)]

TITLES = [
    # (text, font, size, tracking, t_in, t_out, y_center)
    ('ONE NATION.', 'Anton', 150, 10, 11.40, 13.70, 900),
    ('ONE SPIRIT.', 'Anton', 150, 10, 30.70, 32.90, 900),
    ('ONE MISSION.', 'Anton', 150, 10, 35.05, 37.40, 900),
]
LOWER = [
    # small info text, factual (from the event's LED screen)
    ('8 DISEMBER 2026   |   WORLD TRADE CENTRE KUALA LUMPUR', 'Oswald-Medium', 30, 5, 5.25, 7.35, 300),
    ("YB DATO' SERI DIRAJA DR. ZAMBRY ABD KADIR", 'Oswald-Medium', 30, 3, 17.55, 20.40, 300),
    ('MENTERI PENDIDIKAN TINGGI', 'Oswald-Light', 26, 6, 17.65, 20.40, 345),
]
SUBS = [
    # (t_in, t_out, malay, english)
    (0.25, 1.95, 'Di belakangnya tertulis ini,', 'Written on the back is this —'),
    (2.00, 5.10, 'iaitulah negara Malaysia kita.', 'our nation, Malaysia.'),
    (15.50, 18.90, 'Dan itulah yang saudara-saudari bawa', 'And that is what you carry'),
    (19.00, 20.85, 'untuk saudara berjuang dalam sukan ini nanti.', 'as you fight in these Games.'),
    (21.75, 23.15, 'Saudara-saudari semua,', 'All of you'),
    (23.25, 27.30, 'akan mengembalikan Malaysia di tempat yang pertama', 'will bring Malaysia back to first place'),
    (27.30, 30.95, 'dalam AUG pada kali ini.', 'at AUG this time.'),
    (33.35, 34.30, 'Boleh?', 'Can you?'),
]
