#!/usr/bin/env python3
"""Section headers for the Steam 'About this game' text: a wooden plank sign per feature, the title in Alagard
(the game's pixel title font, rasterised on its own 16 px grid, no anti-aliasing) and the game's own icons and
fish sprites sitting on the plank. Drawn on a 308 x 54 art grid, x2 = 616 x 108 px (the description column).

  python3 tools/promo/steam/headers.py [out dir, default steam/art/headers]
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pix
from pix import hx, BAYER4, INK

HERE = pix.HERE
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '../../../steam/art/headers')
FONT = ImageFont.truetype(os.path.join(HERE, '../../../src/assets/fonts/alagard.ttf'), 16)
SPR = os.path.join(HERE, 'sprites')
W, H = 308, 54
WOOD = [hx(c) for c in ('#4a2a16', '#6b3f22', '#8a5530', '#a86a3c', '#c8874c', '#e0a868')]


def sprite(name):
    a = np.array(Image.open(os.path.join(SPR, name + '.png')).convert('RGBA'))
    a[..., 3] = np.where(a[..., 3] > 127, 255, 0)
    return pix.trim(a)


def text_mask(s):
    im = Image.new('1', (W * 2, 24), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = '1'
    d.text((2, 2), s, font=FONT, fill=1)
    m = np.array(im, bool)
    ys, xs = np.nonzero(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def plank(seed, w=W, h=42, y0=8):
    """a hand-cut board: ragged ends, grain streaks and knots, a lit top edge and a shadowed bottom, nails"""
    rng = np.random.default_rng(seed)
    A = np.zeros((H, w, 4), np.uint8)
    yy, xx = np.mgrid[0:H, 0:w]
    # ragged ends: each row's start/end jitters by a pixel or two (a sawn, slightly chipped board)
    l = 6 + np.clip(np.round(np.cumsum(rng.integers(-1, 2, h)) * 0.5), -2, 2).astype(int)
    r = w - 7 - np.clip(np.round(np.cumsum(rng.integers(-1, 2, h)) * 0.5), -2, 2).astype(int)
    body = np.zeros((H, w), bool)
    for j in range(h):
        body[y0 + j, l[j]:r[j]] = True
    # wood: mid tone, grain streaks (long runs of the darker tone), dithered light band
    base = np.full((H, w), 2)
    for _ in range(26):
        y = y0 + rng.integers(2, h - 3)
        x = rng.integers(0, w - 30)
        ln = rng.integers(20, 90)
        base[y, x:x + ln] = 1
        if rng.random() < 0.5:
            base[y + 1, x + ln // 3:x + ln // 3 + ln // 3] = 1
    for _ in range(18):
        y = y0 + rng.integers(2, h - 3)
        x = rng.integers(0, w - 20)
        base[y, x:x + rng.integers(8, 40)] = 3
    band = (yy >= y0 + 3) & (yy <= y0 + 9) & (BAYER4[yy % 4, xx % 4] < 0.5)
    base[band & (base == 2)] = 3
    # knots: a dark eye with a lighter ring
    for _ in range(3):
        kx, ky = rng.integers(30, w - 30), y0 + rng.integers(8, h - 8)
        for dx, dy, t in [(0, 0, 0), (1, 0, 0), (-1, 0, 1), (2, 0, 1), (0, -1, 1), (1, -1, 1), (0, 1, 1), (1, 1, 1), (-2, 0, 3), (3, 0, 3)]:
            base[ky + dy, kx + dx] = t
    # top edge light, bottom two rows shadow
    base[y0] = 4
    base[y0 + 1][base[y0 + 1] == 2] = 3
    base[y0 + h - 2] = 1
    base[y0 + h - 1] = 0
    cols = np.stack(WOOD)
    A[..., :3] = cols[np.clip(base, 0, 5)]
    A[..., 3] = np.where(body, 255, 0)
    # ink outline round the board
    m = body
    o = pix.dilate(m, 1) & ~m
    A[o, :3] = INK
    A[o, 3] = 255
    # a hard drop shadow under the board (one flat ink tone, 2 px down)
    sh = np.zeros_like(m)
    sh[2:] = (m | o)[:-2]
    sh &= ~(m | o)
    A[sh, :3] = hx('#1a0c10')
    A[sh, 3] = 255
    # nails: iron heads with a glint
    for nx in (l[h // 2] + 5, r[h // 2] - 7):
        for ny in (y0 + 7, y0 + h - 9):
            A[ny:ny + 3, nx:nx + 3, :3] = hx('#3a3a46')
            A[ny, nx:nx + 2, :3] = hx('#8a8aa0')
            A[ny + 2, nx:nx + 3, :3] = hx('#1a1a22')
            A[ny + 1, nx + 1, :3] = hx('#c8c8dc')
    return A, (l, r, y0, h)


def title(A, s, cy, x0=None, x1=None):
    m = text_mask(s)
    m = np.repeat(np.repeat(m, 2, 0), 2, 1)  # the title at 2 art px a font pixel: big, still on a whole-number grid
    th, tw = m.shape
    x0 = 0 if x0 is None else x0
    x1 = W if x1 is None else x1
    x = x0 + (x1 - x0 - tw) // 2
    y = cy - th // 2
    big = np.zeros(A.shape[:2], bool)
    big[y:y + th, x:x + tw] = m
    sh = np.zeros_like(big)
    sh[2:, 1:] = big[:-2, :-1]
    o = pix.dilate(big, 1) & ~big
    A[sh & ~big, :3] = hx('#2a140a')
    A[o, :3] = INK
    yy = np.arange(A.shape[0])[:, None] * np.ones((1, A.shape[1]))
    rel = (yy - y) / max(1, th)
    gold = np.where(rel[..., None] < 0.45, np.array(hx('#ffe27a')), np.array(hx('#f0a830')))
    A[big, :3] = gold[big]
    # a glint: two bright pixels on the first letters' tops
    A[big & (rel < 0.15) & (BAYER4[(yy.astype(int)) % 4, np.arange(A.shape[1])[None, :] % 4] < 0.2), :3] = hx('#fff8d0')
    return x, x + tw


SECTIONS = [
    ('feed', 'FEED THE BEARS', ['ic_tophat'], ['ic_food'], 11),
    ('breed', 'BREED', ['ic_egg', 'ic_heart'], ['fish_bluegill_golden_0', 'fish_bluegill_rainbow_0'], 12),
    ('build', 'BUILD', ['ic_hammer'], ['ic_lodge'], 13),
    ('research', 'RESEARCH', ['ic_flask'], ['ic_magnifier'], 14),
    ('digdive', 'DIG & DIVE', ['ic_shovel', 'ic_bone'], ['fish_bluegill_golden_0', 'ic_drop'], 15),
    ('flintsteel', 'FLINT & STEEL', ['ic_hammer'], ['ic_gear'], 16),
    ('school', 'CLASS IS IN', ['ic_book'], ['ic_pen'], 17),
    ('fish', 'SO MANY FISH', ['fish_goldfish_normal_0'], ['fish_pumpkinseed_normal_0'], 18),
]

os.makedirs(OUT, exist_ok=True)
for key, text, left, right, seed in SECTIONS:
    A, (l, r, y0, h) = plank(seed)
    x0, x1 = title(A, text, y0 + h // 2 - 1)
    # icons / fish sit on the plank's ends: left group grows inward from the left nails, right from the right
    def place(names, side):
        # as many of the icons as fit between the board's end nails and the title
        room = (x0 - 6) - (l[h // 2] + 10) if side < 0 else (r[h // 2] - 10) - (x1 + 6)
        sp, used = [], 0
        for n in names:
            s = sprite(n)
            if used + s.shape[1] + 2 > room:
                break
            sp.append(s)
            used += s.shape[1] + 2
        cx = (l[h // 2] + 10 + x0 - 6) // 2 if side < 0 else (x1 + 6 + r[h // 2] - 10) // 2
        x = cx - used // 2
        for s in sp:
            y = y0 + h // 2 - s.shape[0] // 2 - 1
            pix.paste(A, pix.halo(s, solid=1, flat=0, dith=0)[0], x - 1, y - 1)
            x += s.shape[1] + 2
    place(left, -1)
    place(right, 1)
    out = Image.fromarray(pix.up(A, 2), 'RGBA')
    p = os.path.join(OUT, f'header_{key}_616.png')
    out.save(p, optimize=True)
    print('wrote', os.path.relpath(p), out.size, f'{os.path.getsize(p) / 1024:.0f} KB')
