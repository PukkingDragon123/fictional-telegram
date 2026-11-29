#!/usr/bin/env python3
"""Steam store + library capsules from the steam.mjs renders (tools/promo/steam/renders):

  python3 tools/promo/steam/compose.py [out dir, default steam/art]

The key art and the 3D logo are both real game renders at 2 screen px a pixel; they are composed on the art
grid and scaled up by whole numbers, so every output is exact-size, crisp pixel art.
"""
import os
import sys
import numpy as np
import pix
from pix import art, logo, halo, paste_halo, up, save, dither_mix, hx, BAYER4

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(pix.HERE, '../../../steam/art')
ST, LIB = os.path.join(OUT, 'store'), os.path.join(OUT, 'library')


def fade_falls(L, rows=18):
    """the logo's waterfall keeps falling to the bottom of its render: let it break up into spray (Bayer fade)"""
    H, W = L.shape[:2]
    cols = np.nonzero(L[-1, :, 3] > 0)[0]
    if not len(cols):
        return L
    xs = np.zeros(W, bool)
    for c in cols:
        xs[max(0, c - 3):c + 4] = True
    L = L.copy()
    for k in range(rows):
        y = H - rows + k
        t = (k + 1) / (rows + 1)
        for x in np.nonzero(xs)[0]:
            if BAYER4[y % 4, x % 4] < t:
                L[y, x] = 0
    return pix.trim(L)


def put_logo(A, name, cx, top, s=2, rings=(1, 2, 3), keep=1.0):
    """the logo centred on art column cx, its top at art row `top` (halo included); keep < 1 drops the
    rock underside (the island's lower part) where height is short"""
    L = fade_falls(logo(name, s))
    if keep < 1:
        L = L[:int(L.shape[0] * keep)]
    spr, dk = halo(L, solid=rings[0], flat=rings[1], dith=rings[2])
    x = int(round(cx - spr.shape[1] / 2))
    paste_halo(A, spr, dk, x, top)
    return x, top, spr.shape[1], spr.shape[0]


def capsule(key, logo_name, size, cx, top, path, s=2, post=None, keep=1.0):
    A = art(key + '.png', 2)
    if post:
        A = post(A)
    box = put_logo(A, logo_name, cx, top, s, keep=keep) if logo_name else None
    save(A, path, size, k=2)
    return box


# ---- store
capsule('keyMain', 'logoMain', (1232, 706), 300, 2, os.path.join(ST, 'main_capsule_1232x706.png'), keep=0.8)
capsule('keyHeader', 'logoHdr', (920, 430), 128, 3, os.path.join(ST, 'header_capsule_920x430.png'), keep=0.8)
capsule('keyVert', 'logoVert', (748, 896), 187, 6, os.path.join(ST, 'vertical_capsule_748x896.png'))

# small capsule 462 x 174: the logo nearly fills it (rendered at 1 px a pixel so it can be big and still crisp),
# over the key art pond (2 px a pixel) cropped behind it
A = up(art('keyHeader.png', 2), 2)[128:128 + 174, 229:229 + 462].copy()
A = dither_mix(A, hx('#1a0c26'), 0.35, levels=3)
L = fade_falls(logo('logoSmall', 1), rows=10)
# keep the letters + the water channel, let the rock underside go (it would only shrink the title)
L = L[:int(L.shape[0] * 0.80)]
spr, dk = halo(L, solid=2, flat=2, dith=4)
sc = min((174 - 2) / spr.shape[0], (462 - 4) / spr.shape[1])
print('small capsule logo', L.shape, 'fits at', round(sc, 2))
paste_halo(A, spr, dk, (462 - spr.shape[1]) // 2, (174 - spr.shape[0]) // 2 + 1)
save(A, os.path.join(ST, 'small_capsule_462x174.png'), (462, 174))

# page background 1438 x 810: ambient, no logo: the hero render, pushed back into the dark with flat dithered
# levels (Steam lays its own fade template on top)
H = art('keyHero.png', 2)  # 960 x 310 art
bg = np.zeros((405, 719, 3), np.uint8)
crop = H[:, 120:120 + 719]
bg[:] = hx('#120a1c')
bg[405 - 310:] = crop
yy = np.arange(405)[:, None] * np.ones((1, 719))
bg[:95] = dither_mix(np.broadcast_to(np.array(crop[0:1].mean(1)[0], np.uint8), (95, 719, 3)).copy(), hx('#120a1c'), np.clip(1 - yy[:95] / 95, 0, 1), 4)
bg = dither_mix(bg, hx('#120a1c'), 0.55, levels=4)
save(bg, os.path.join(ST, 'page_background_1438x810.png'), (1438, 810), k=2)

# ---- library
capsule('keyLibCap', 'logoLibCap', (600, 900), 150, 8, os.path.join(LIB, 'library_capsule_600x900.png'))
capsule('keyHeader', 'logoHdr', (920, 430), 128, 3, os.path.join(LIB, 'library_header_920x430.png'), keep=0.8)
# hero 3840 x 1240: the 1920 x 620 render (2 px a pixel) x 2 = 4 screen px a pixel; no text, no logo
Hh = art('keyHero.png', 2)
save(Hh, os.path.join(LIB, 'library_hero_3840x1240.png'), (3840, 1240), k=4)
# logo: transparent PNG, exactly 1280 wide (art 640 x <=360 at 2 px), the logo centred
L = fade_falls(logo('logoLib', 2))
spr, dk = halo(L, solid=1, flat=0, dith=0)
assert spr.shape[1] <= 640 and spr.shape[0] <= 360, spr.shape
canvas = np.zeros((360, 640, 4), np.uint8)  # 1280 x 720: both of the spec's sizes at once, the logo centred
pix.paste(canvas, spr, (640 - spr.shape[1]) // 2, (360 - spr.shape[0]) // 2)
save(canvas, os.path.join(LIB, 'library_logo_1280x720.png'), (1280, 720), k=2)
