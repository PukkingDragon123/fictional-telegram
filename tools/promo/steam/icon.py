#!/usr/bin/env python3
"""Steam game icon: a golden Sabertooth Salmon (the game's own fish sprite, leap frame) bursting out of the
pond at sunset, wearing Reynard's top hat (the game's own hat sprite). Everything is composed on a small
pixel grid and scaled by whole numbers only.

  python3 tools/promo/steam/icon.py tools/promo/steam/sprites steam/art/icon

<fish dir> holds the sprites exported from the game (fishSprites.fishIconURL / sprites.spriteURL at scale 1):
  sabertooth_golden_f4.png, bluegill_golden_f4.png, spr_tophat.png
Writes: icon-1024.png, icon-512.png, icon-256.png, icon-32.png, icon-184-community.jpg, icon.ico (16..256)
"""
import math
import os
import sys
import numpy as np
from PIL import Image

FISH_DIR, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def hx(s):
    s = s.lstrip('#')
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)] + [255], np.uint8)


INK = hx('#0a0610')
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def load(name):
    return np.array(Image.open(os.path.join(FISH_DIR, name)).convert('RGBA'))


def crop(a):
    ys, xs = np.nonzero(a[..., 3] > 0)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def scale2x(a):
    """EPX / Scale2x: keeps pixel-art edges sharp so a rotation afterwards stays clean (RotSprite-style)."""
    h, w = a.shape[:2]
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode='edge')
    E = p[1:-1, 1:-1]
    B, H, D, F = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    eq = lambda x, y: np.all(x == y, axis=-1)
    c = (~eq(B, H)) & (~eq(D, F))
    o = np.zeros((h * 2, w * 2, 4), a.dtype)
    e0 = np.where((c & eq(D, B))[..., None], D, E)
    e1 = np.where((c & eq(B, F))[..., None], F, E)
    e2 = np.where((c & eq(D, H))[..., None], D, E)
    e3 = np.where((c & eq(H, F))[..., None], F, E)
    o[0::2, 0::2], o[0::2, 1::2], o[1::2, 0::2], o[1::2, 1::2] = e0, e1, e2, e3
    return o


def rotsprite(a, deg):
    """Scale2x x3 -> rotate nearest -> sample every 8th pixel: a pixel-art rotation without mush."""
    big = scale2x(scale2x(scale2x(a)))
    pad = int(max(big.shape[:2]) * 0.5)
    big = np.pad(big, ((pad, pad), (pad, pad), (0, 0)))
    im = Image.fromarray(big, 'RGBA').rotate(deg, resample=Image.NEAREST, expand=True)
    r = np.array(im)[4::8, 4::8]
    r[r[..., 3] < 128] = 0
    r[..., 3] = np.where(r[..., 3] > 0, 255, 0)
    return crop(r)


def paste(dst, src, x, y):
    h, w = src.shape[:2]
    x0, y0 = max(0, -x), max(0, -y)
    x1, y1 = min(w, dst.shape[1] - x), min(h, dst.shape[0] - y)
    s = src[y0:y1, x0:x1]
    m = s[..., 3] > 0
    d = dst[y + y0:y + y1, x + x0:x + x1]
    d[m] = s[m]


def outline(sprite, color, r=1):
    """A hard pixel outline round the sprite's silhouette (4-connected, r steps)."""
    a = np.pad(sprite, ((r, r), (r, r), (0, 0)))
    m = a[..., 3] > 0
    g = m.copy()
    for _ in range(r):
        n = g.copy()
        n[1:] |= g[:-1]; n[:-1] |= g[1:]; n[:, 1:] |= g[:, :-1]; n[:, :-1] |= g[:, 1:]
        g = n
    out = a.copy()
    out[g & ~m] = color
    return out


def disc(n, cx, cy, r):
    yy, xx = np.mgrid[0:n, 0:n]
    return (xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2 <= r * r


def rounded(n, rad):
    yy, xx = np.mgrid[0:n, 0:n]
    cx = np.clip(xx + 0.5, rad, n - rad)
    cy = np.clip(yy + 0.5, rad, n - rad)
    return (xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2 <= rad * rad


def build(n, fish_name, angle, fish_xy, hat_at=None, hat_tilt=-8, detail=True, full_bleed=False, burst=(0.5, 0.42), rays=18, sticker=True, rim=True):
    C = np.zeros((n, n, 4), np.uint8)
    yy, xx = np.mgrid[0:n, 0:n]
    horizon = int(n * 0.66)
    # a royal-blue sunburst behind the fish: hard alternating rays, a Bayer-dithered darker rim (no gradient)
    th = BAYER4[yy % 4, xx % 4]
    bx, by = n * burst[0], n * burst[1]
    ang = np.arctan2(yy + 0.5 - by, xx + 0.5 - bx)
    dist = np.sqrt((xx + 0.5 - bx) ** 2 + (yy + 0.5 - by) ** 2) / n
    ray = (np.floor((ang + math.pi) / (2 * math.pi) * rays) % 2).astype(bool)
    C[:] = hx('#24489e')
    C[ray] = hx('#3060c0')
    far = dist > 0.42 + 0.12 * th
    C[far & ~ray] = hx('#1a3478')
    C[far & ray] = hx('#22408c')
    far2 = dist > 0.62 + 0.12 * th
    C[far2] = hx('#142a62')
    core = dist < 0.16 + 0.05 * th
    C[core] = hx('#4a7ad8')
    horizon = int(n * 0.70)
    sx, sy = bx, by
    # the pond: deep teal bands, wave glints, a sun path of broken light
    water = ['#2a8aa0', '#1c6a88', '#145070', '#0e3a5a']
    wy = (yy - horizon) / max(1, n - horizon)
    wk = np.clip(wy * len(water), 0, len(water) - 1)
    wl = np.floor(wk).astype(int)
    wi = np.clip(np.where((wk - wl) > th, wl + 1, wl), 0, len(water) - 1)
    wpal = np.stack([hx(c) for c in water])
    under = yy >= horizon
    C[under] = wpal[wi][under]
    C[horizon] = hx('#8ae0e8')
    for row in range(horizon + 2, n, max(2, n // 16)):
        for x in range(n):
            if (x * 7 + row * 3) % 11 < 3:
                C[row, x] = hx('#4ab0c4')
    if detail:  # sun glints on the water under the sun
        for row in range(horizon + 1, n, 2):
            span = int((row - horizon) * 0.45 + n * 0.05)
            for x in range(int(sx - span), int(sx + span)):
                if 0 <= x < n and (x * 5 + row * 7) % 9 < 2:
                    C[row, x] = hx('#ffe0a0')
    # the fish (game sprite, leap frame) with Reynard's top hat (game sprite) on its head, rotated together
    fish = crop(load(fish_name))
    if hat_at:
        hat = crop(load('spr_tophat.png'))
        H, W = hat.shape[:2]
        top = H - hat_at[1]
        comb = np.zeros((fish.shape[0] + top, max(fish.shape[1], hat_at[0] + W), 4), np.uint8)
        paste(comb, fish, 0, top)
        hat_r = rotsprite(hat, hat_tilt)
        paste(comb, hat_r, hat_at[0] - (hat_r.shape[1] - W) // 2, 0 - (hat_r.shape[0] - H) // 2 + 1)
        fish = crop(comb)
    fish = rotsprite(fish, angle) if angle else fish
    fish = outline(fish, INK, 1)
    if sticker:
        fish = outline(fish, hx('#fff4d8'), 1)
    fx, fy = int(n * fish_xy[0] - fish.shape[1] / 2), int(n * fish_xy[1] - fish.shape[0] / 2)
    # splash crown + droplets where the fish left the water (hard white/cyan pixel clusters)
    cxs = int(n * 0.34)
    ring = (np.abs(((xx + 0.5 - cxs) / (n * 0.2)) ** 2 + ((yy + 0.5 - horizon - 1) / (n * 0.045)) ** 2 - 1) < 0.28) & (yy >= horizon - 1)
    C[ring] = hx('#d8f8ff')
    drops = [(-0.16, -0.10, 2), (-0.12, -0.17, 1), (-0.07, -0.08, 2), (0.0, -0.14, 1), (-0.2, -0.04, 1), (0.05, -0.05, 2), (0.09, -0.11, 1), (-0.24, -0.12, 1)]
    for dx, dy, s in drops:
        px, py = int(cxs + dx * n), int(horizon + dy * n)
        s = max(1, s * n // 64)
        C[py:py + s, px:px + s] = hx('#ffffff')
        if detail:
            C[py + s:py + s + max(1, s // 2), px:px + s] = hx('#8ae0e8')
    # crown spikes
    for i, (dx, hgt) in enumerate([(-0.18, 0.05), (-0.11, 0.08), (-0.03, 0.06), (0.05, 0.08), (0.12, 0.05)]):
        x0 = int(cxs + dx * n)
        h = int(hgt * n)
        w = max(1, n // 64)
        C[horizon - h:horizon, x0:x0 + w] = hx('#ffffff')
        C[horizon - h:horizon - h + w, x0 - w:x0 + 2 * w] = hx('#d8f8ff')
    paste(C, fish, fx, fy)
    # sparkles round the golden fish (4-point pixel stars)
    for (sx2, sy2, r) in ([(0.84, 0.14, 2), (0.15, 0.30, 1), (0.88, 0.50, 1), (0.30, 0.10, 1)] if detail else [(0.84, 0.16, 1)]):
        cx, cy = int(n * sx2), int(n * sy2)
        r = r * max(1, n // 64)
        w = max(1, n // 64)
        C[cy - r - w:cy + r + w + 1, cx:cx + w] = hx('#ffffff')
        C[cy:cy + w, cx - r - w:cx + r + w + 1] = hx('#ffffff')
        C[cy:cy + w, cx:cx + w] = hx('#ffe070')
    # the badge: rounded tile, gold rim inside a heavy ink frame
    if not rim:
        return C
    rad = n * 0.19
    inner = rounded(n, rad)
    b = max(1, n // 32)
    rim = inner & ~np.pad(rounded(n - 2 * b, rad - b), b)
    rim2 = np.pad(rounded(n - 2 * b, rad - b), b) & ~np.pad(rounded(n - 4 * b, rad - 2 * b), 2 * b)
    rim3 = np.pad(rounded(n - 4 * b, rad - 2 * b), 2 * b) & ~np.pad(rounded(n - 6 * b, rad - 3 * b), 3 * b)
    C[rim] = INK
    C[rim2] = hx('#f8c848')
    C[rim2 & (yy > n / 2)] = hx('#c88a28')
    C[rim3] = INK
    if not full_bleed:
        C[~inner] = 0
    else:
        C[~inner] = hx('#1a0c26')
    return C


def up(a, k):
    return np.repeat(np.repeat(a, k, 0), k, 1)


# 64 x 64 art (x4 = 256, x8 = 512, x16 = 1024); a separate 32 x 32 piece with the small bluegill for the tiny sizes
A64 = build(64, 'sabertooth_golden_f4.png', 14, (0.5, 0.42), hat_at=(33, 4), hat_tilt=-10)
A64full = build(64, 'sabertooth_golden_f4.png', 14, (0.5, 0.42), hat_at=(33, 4), hat_tilt=-10, full_bleed=True)
A32 = build(32, 'bluegill_golden_f4.png', 12, (0.5, 0.45), detail=False, rays=12)
A62sq = build(62, 'sabertooth_golden_f4.png', 14, (0.5, 0.42), hat_at=(33, 4), hat_tilt=-10, rim=False)  # x3 = 186, trimmed to 184 (square app icon, no rim)

for k, name in [(16, 'icon-1024.png'), (8, 'icon-512.png'), (4, 'icon-256.png')]:
    Image.fromarray(up(A64, k), 'RGBA').save(os.path.join(OUT, name))
Image.fromarray(up(A64full, 4), 'RGBA').save(os.path.join(OUT, 'icon-256-square.png'))
Image.fromarray(A32, 'RGBA').save(os.path.join(OUT, 'icon-32.png'))
Image.fromarray(up(A32, 2), 'RGBA').save(os.path.join(OUT, 'icon-64.png'))
Image.fromarray(A64, 'RGBA').save(os.path.join(OUT, 'icon-64-art.png'))
Image.fromarray(up(A62sq, 3)[1:-1, 1:-1, :3], 'RGB').save(os.path.join(OUT, 'community-icon-184.jpg'), quality=95, subsampling=0)
# Windows .ico: 16 / 24 / 32 / 48 from the small art (nearest), 64 / 128 / 256 from the big art
ico_imgs = {16: Image.fromarray(A32, 'RGBA').resize((16, 16), Image.NEAREST), 32: Image.fromarray(A32, 'RGBA'),
            48: Image.fromarray(A32, 'RGBA').resize((48, 48), Image.NEAREST), 64: Image.fromarray(A64, 'RGBA'),
            128: Image.fromarray(up(A64, 2), 'RGBA'), 256: Image.fromarray(up(A64, 4), 'RGBA')}
big = ico_imgs[256]
big.save(os.path.join(OUT, 'icon.ico'), format='ICO', sizes=[(s, s) for s in sorted(ico_imgs)], append_images=[ico_imgs[s] for s in sorted(ico_imgs) if s != 256])
# a 32-only .ico as asked (client icon)
Image.fromarray(A32, 'RGBA').save(os.path.join(OUT, 'icon-32.ico'), format='ICO', sizes=[(32, 32)])
print('icons ->', OUT)
# macOS .icns from the 1024 master (Pillow writes every size the format holds)
try:
    Image.fromarray(up(A64, 16), 'RGBA').save(os.path.join(OUT, 'icon.icns'))
except Exception as e:  # noqa: BLE001
    print('icns skipped:', e)
