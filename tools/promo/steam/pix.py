"""Pixel helpers for the Steam art compositor (compose.py, gifs.py, headers.py).

Everything is composed on the ART grid (one array cell = one game pixel) and scaled up by whole numbers at
the end, so every edge stays hard. Renders from steam.mjs come at 2 screen px a pixel; `art()` finds the
grid offset and samples one value per pixel. No smooth gradients: shading is flat levels or Bayer dither.
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REN = os.path.join(HERE, 'renders')
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
INK = (10, 6, 16)


def hx(s):
    s = s.lstrip('#')
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def load(path):
    return np.array(Image.open(path if os.path.isabs(path) else os.path.join(REN, path)).convert('RGB'))


def grid_offset(a, s):
    best = None
    for oy in range(s):
        for ox in range(s):
            b = a[oy:, ox:].astype(int)
            H, W = b.shape[0] // s * s, b.shape[1] // s * s
            b = b[:H, :W].reshape(H // s, s, W // s, s, 3)
            d = (b.max((1, 3)) - b.min((1, 3))).max(-1)
            v = (d > 4).mean()
            if best is None or v < best[0]:
                best = (v, oy, ox)
    return best[1], best[2]


def art(src, s=2):
    """screen render -> art grid (RGB), sampled at the render's own pixel grid"""
    a = load(src) if isinstance(src, str) else src
    if s == 1:
        return a.copy()
    oy, ox = grid_offset(a, s)
    out = a[oy::s, ox::s]
    # the size the art grid should have so up(out, s) == the render size
    H, W = -(-a.shape[0] // s), -(-a.shape[1] // s)
    out = np.pad(out, ((0, max(0, H - out.shape[0])), (0, max(0, W - out.shape[1])), (0, 0)), mode='edge')[:H, :W]
    return out


def logo(name, s=2, crop=True):
    """the 3D logo, rendered on two key colours (name.png magenta, name_g.png green) -> RGBA art grid.
    alpha = 1 - |A - B| / |kA - kB|: see-through water and spray matte cleanly; alpha is then made binary."""
    A = art(name + '.png', s).astype(float)
    B = art(name + '_g.png', s).astype(float)
    kA, kB = A[0, 0].copy(), B[0, 0].copy()
    dk = np.linalg.norm(kA - kB)
    alpha = 1 - np.clip(np.linalg.norm(A - B, axis=-1) / dk, 0, 1)
    a = np.clip(alpha, 1e-3, 1)[..., None]
    col = np.clip((A - (1 - a) * kA) / a, 0, 255)
    out = np.zeros(A.shape[:2] + (4,), np.uint8)
    keep = alpha > 0.5
    out[..., :3] = col.astype(np.uint8)
    out[..., 3] = np.where(keep, 255, 0)
    out[~keep] = 0
    return trim(out) if crop else out


def trim(rgba):
    ys, xs = np.nonzero(rgba[..., 3] > 0)
    return rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def dilate(m, r=1):
    g = m.copy()
    for _ in range(r):
        n = g.copy()
        n[1:] |= g[:-1]; n[:-1] |= g[1:]; n[:, 1:] |= g[:, :-1]; n[:, :-1] |= g[:, 1:]
        g = n
    return g


def halo(rgba, ink=INK, solid=1, flat=2, dith=3, flat_k=0.42, pad=None):
    """the logo's outline: `solid` px of ink, then `flat` px of a flat 58 % darken, then `dith` px of a
    checker-dithered darken. Returns (sprite padded, darken map 0..1) for paste_halo."""
    p = pad if pad is not None else solid + flat + dith
    a = np.pad(rgba, ((p, p), (p, p), (0, 0)))
    m = a[..., 3] > 0
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    dark = np.zeros(m.shape)
    r1 = dilate(m, solid)
    r2 = dilate(r1, flat)
    r3 = dilate(r2, dith)
    dark[r3 & ~r2 & ((xx + yy) % 2 == 0)] = 1 - flat_k
    dark[r2 & ~r1] = 1 - flat_k
    a[r1 & ~m, :3] = ink
    a[r1 & ~m, 3] = 255
    return a, dark


def paste_halo(dst, spr, dark, x, y):
    """darken under the halo map, then paste the sprite (x, y = top-left of the padded sprite)"""
    h, w = spr.shape[:2]
    x0, y0 = max(0, -x), max(0, -y)
    x1, y1 = min(w, dst.shape[1] - x), min(h, dst.shape[0] - y)
    reg = dst[y + y0:y + y1, x + x0:x + x1].astype(float)
    dk = dark[y0:y1, x0:x1][..., None]
    reg = reg * (1 - dk) + np.array(INK) * dk
    s = spr[y0:y1, x0:x1]
    m = s[..., 3] > 0
    reg[m] = s[m, :3]
    dst[y + y0:y + y1, x + x0:x + x1] = reg.astype(np.uint8)


def paste(dst, src, x, y):
    h, w = src.shape[:2]
    x0, y0 = max(0, -x), max(0, -y)
    x1, y1 = min(w, dst.shape[1] - x), min(h, dst.shape[0] - y)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0:y1, x0:x1]
    m = s[..., 3] > 0 if s.shape[-1] == 4 else np.ones(s.shape[:2], bool)
    dst[y + y0:y + y1, x + x0:x + x1][m] = s[m, :dst.shape[-1]]


def up(a, k):
    return np.repeat(np.repeat(a, k, 0), k, 1)


def save(a, path, size=None, k=1, fmt=None):
    im = Image.fromarray(up(a, k) if k > 1 else a)
    if size:
        assert im.size == tuple(size), (path, im.size, size)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if path.endswith('.jpg'):
        im.convert('RGB').save(path, quality=95, subsampling=0)
    else:
        im.save(path, optimize=True)
    print('wrote', os.path.relpath(path), im.size, f'{os.path.getsize(path) / 1024:.0f} KB')


def dither_mix(a, color, amount, levels=4):
    """blend towards `color` by `amount` (0..1, array or scalar), quantised to `levels` steps with Bayer
    dither between steps (no smooth gradient)"""
    H, W = a.shape[:2]
    amt = np.broadcast_to(np.asarray(amount, float), (H, W))
    th = BAYER4[np.arange(H)[:, None] % 4, np.arange(W)[None, :] % 4]
    q = np.floor(amt * levels + th) / levels
    q = np.clip(q, 0, 1)[..., None]
    return (a.astype(float) * (1 - q) + np.array(color, float) * q).astype(np.uint8)
