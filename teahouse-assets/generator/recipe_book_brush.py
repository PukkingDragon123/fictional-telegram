"""Hand-painted treatments for the tea master's ledger: watercolour + ink, hand-ruled lines, painted paper,
broad-nib lettering.

Everything here takes clean, lit pixel art and gives it the hand of a naturalist painting into a ledger:

    watercolour(a, k, seed)   a specimen as a pen-and-wash study: layered washes that pool darker at
                              their wet edges, cauliflower blooms, granulation in the darks, paper left
                              bare for highlights, and a loose sepia contour, heavy on the shadow side,
                              thin and broken where the lamp hits it
    ink_path(a, pts, ...)     a hand-ruled line: wobbles a little, swells where the pen lands, tapers off
    ink_frame(a, x0, y0, x1, y1, ...)   four ruled strokes that cross at the corners
    nib_glyphs()              capitals lettered with a broad nib held flat (~20 degrees), two ink tones
"""
import math
import random

import numpy as np
from PIL import Image

import recipe_book_paint as P

INK_DARK = (40, 28, 32)
INK_MID = (74, 52, 46)
INK_LIGHT = (110, 82, 62)


def _lum(rgb):
    return rgb[..., 0] * 0.3 + rgb[..., 1] * 0.55 + rgb[..., 2] * 0.15


def _blur(f, r=1, n=1):
    for _ in range(n):
        g = f.copy()
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx or dy:
                    g = g + np.roll(np.roll(f, dy, 0), dx, 1)
        f = g / (2 * r + 1) ** 2
    return f


def _nb4(m):
    return np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)


def _noise(W, H, cell, seed, octv=2):
    return P.vnoise(W, H, max(1.2, cell), random.Random(seed), octv)


def _quantize(rgb, m, n):
    """Snap the painted pixels to a small palette of their own (median cut, no dither)."""
    ys, xs = np.nonzero(m)
    if len(ys) < 2:
        return rgb
    strip = rgb[ys, xs].astype(np.uint8)[None]
    im = Image.fromarray(strip, 'RGB').quantize(colors=n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = np.array(im.getpalette()[:3 * n]).reshape(-1, 3)
    out = rgb.copy()
    out[ys, xs] = pal[np.array(im)[0]]
    return out


def watercolour(a, k=1.0, seed=1, ink=True, colours=40, paper=(240, 228, 196), strength=1.0):
    """Pen and wash over a lit sprite (opaque pixels = the subject). k: scale of the brush (1 = plate).
    The drawing keeps its structure; on top of it go the marks of the medium: the colour drifts warmer
    and cooler across each wash, the broad form shading breaks into transparent layers whose wet edges
    pool darker (a hard edge along the terminator), the lamp's highlights are bare paper, pigment
    granulates in the deep shadow, and a loose sepia contour goes on last (bleed() then lets the colour
    run a pixel or two past the line)."""
    a = a.copy()
    H, W = a.shape[:2]
    m = a[..., 3] == 255
    if m.sum() < 4:
        return a
    rgb0 = a[..., :3].astype(float)
    lum0 = _lum(rgb0)
    big = k > 0.7
    rs = np.random.default_rng(seed)
    # take the dither noise out: a pixel that differs a little from most of its same-part neighbours
    # takes their average (the stroke, not the dot)
    acc = np.zeros((H, W, 3)); wt = np.zeros((H, W))
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            sv = np.roll(np.roll(lum0, dy, 0), dx, 1)
            sc = np.roll(np.roll(rgb0, dy, 0), dx, 1)
            w = np.roll(np.roll(m, dy, 0), dx, 1) & (np.abs(sv - lum0) < 22)
            acc += sc * w[..., None]; wt += w
    out = np.where(m[..., None], 0.55 * acc / np.maximum(wt, 1)[..., None] + 0.45 * rgb0, rgb0)
    # hue and value drift across every wash
    hn = _noise(W, H, 20 * k, seed, 2)
    vn = _noise(W, H, 8 * k, seed + 1, 2)
    out[..., 0] *= 1 + 0.06 * hn * strength
    out[..., 2] *= 1 - 0.08 * hn * strength
    out *= (1 + 0.06 * vn * strength)[..., None]
    # broad layers from the heavily blurred value: their boundaries pool darker
    nb = 3 if big else (2 if k > 0.4 else 1)
    ls = _blur(lum0 * m, 1, nb) / np.maximum(_blur(m.astype(float), 1, nb), 1e-3)
    vals = ls[m]
    t_dark, t_light, t_high = np.quantile(vals, 0.3), np.quantile(vals, 0.72), np.quantile(vals, 0.96)
    layer = np.where(m, np.where(ls < t_dark, 2, np.where(ls > t_light, 0, 1)), -1)
    pap = np.array(paper, float)
    lt = m & (layer == 0)
    out[lt] = out[lt] * (1 - 0.22 * strength) + pap * 0.22 * strength
    pool = np.zeros((H, W), bool)
    for L in (1, 2):
        inL = m & (layer >= L)
        pool |= inL & _nb4(m & (layer < L))
    rim = m & _nb4(~m)
    pool &= ~rim & (rs.random((H, W)) < 0.9)
    out[pool] *= np.array([0.84, 0.8, 0.78])
    if k > 0.4:
        # highlights left as bare paper, with a dry-brush edge
        dry = _noise(W, H, 1.5 * max(k, 0.6), seed + 3, 1)
        hi = m & (ls > t_high) & (dry > -0.1) & ~rim
        out[hi] = out[hi] * 0.35 + pap * 0.65
        # blooms in the middle wash: a paler back-run with a darker cauliflower rim
        bn = _noise(W, H, 6.0 * k, seed + 7, 2)
        inside = m & (layer == 1) & ~rim & ~pool
        out[inside & (bn > 0.5)] *= 1.06
        out[inside & (bn > 0.42) & (bn <= 0.5)] *= np.array([0.9, 0.87, 0.85])
        # granulation in the deep wash
        gr = m & (layer == 2) & (rs.random((H, W)) < 0.12) & ~rim
        out[gr] *= 0.85
    out = np.clip(out, 0, 255)
    out = _quantize(out, m, colours)
    a[..., :3] = np.where(m[..., None], out, a[..., :3]).astype(np.uint8)
    if ink:
        a = ink_contour(a, m, k, seed)
    return a


def bleed(a, k=1.0, seed=1, paper=(240, 228, 196)):
    """Colour that ran past the line: a pale tint of the wash just outside the contour, in places (only
    on bare paper, never over the cast shadow)."""
    a = a.copy()
    H, W = a.shape[:2]
    m = a[..., 3] == 255
    free = a[..., 3] == 0
    ring1 = _nb4(m) & free
    ring2 = _nb4(m | ring1) & free & ~ring1
    bn = _noise(W, H, 4.5 * k, seed + 17, 2)
    src = a[..., :3].astype(float)
    near = np.zeros((H, W, 3)); cnt = np.zeros((H, W))
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (2, 0), (-2, 0), (0, 2), (0, -2)):
        sm = np.roll(np.roll(m, dy, 0), dx, 1)
        near += np.roll(np.roll(src, dy, 0), dx, 1) * sm[..., None]; cnt += sm
    tint = near / np.maximum(cnt, 1)[..., None]
    pap = np.array(paper, float)
    for bm, f in ((ring1 & (bn > 0.15) & (cnt > 0), 0.3), (ring2 & (bn > 0.45) & (cnt > 0), 0.17)):
        a[bm, :3] = (tint[bm] * f + pap * (1 - f)).astype(np.uint8)
        a[bm, 3] = 254                   # painted, but not part of the solid subject
    return a


def ink_contour(a, m, k=1.0, seed=1, light=(-1.0, -1.0), inner=True):
    """A loose sepia line round the subject, drawn after the wash: two pixels heavy where the form
    turns from the lamp, a thin broken line on the lit side, now and then a pixel off the wash."""
    a = a.copy()
    H, W = m.shape
    sm = _blur(m.astype(float), 1, 2)
    gy, gx = np.gradient(sm)
    gl = np.maximum(1e-6, np.hypot(gx, gy))
    nx, ny = -gx / gl, -gy / gl                      # outward normal
    away = (nx * -light[0] + ny * -light[1]) / math.hypot(*light)   # > 0: faces away from the lamp
    edge = m & _nb4(~m)
    gap = _noise(W, H, 3.2 * max(k, 0.5), seed + 11, 1)
    wash = a[..., :3].astype(float)
    ink_d = np.array(INK_DARK, float)
    # heavy side
    heavy = edge & (away > -0.15)
    lit = edge & ~heavy
    col = wash * 0.18 + ink_d * 0.82
    a[heavy, :3] = col[heavy].astype(np.uint8)
    if k > 0.4:
        second = m & ~edge & _nb4(heavy) & (away > 0.45) & (gap > -0.35)
        c2 = wash * 0.45 + ink_d * 0.55
        a[second, :3] = c2[second].astype(np.uint8)
        # the lit side: a hair line, lifting off the paper here and there
        thin = lit & (gap < 0.32)
        c3 = wash * 0.45 + np.array(INK_MID, float) * 0.55
        a[thin, :3] = c3[thin].astype(np.uint8)
        # loose: where the pen strayed, the line runs a pixel outside the wash
        stray = (_nb4(lit) & ~m) & (gap > 0.55) & (_noise(W, H, 5 * k, seed + 13, 1) > 0.25)
        a[stray, :3] = np.array(INK_MID, np.uint8)
        a[stray, 3] = 255
    else:
        thin = lit & (gap < 0.2)
        c3 = wash * 0.4 + np.array(INK_MID, float) * 0.6
        a[thin, :3] = c3[thin].astype(np.uint8)
    if inner and k > 0.4:
        # where two parts overlap (a strong step in value), a fine inner line on the darker side
        lum = _lum(a[..., :3].astype(float))
        dx = np.roll(lum, -1, 1) - lum
        dy = np.roll(lum, -1, 0) - lum
        both = m & np.roll(m, -1, 1) & np.roll(m, -1, 0)
        step = both & ((dx > 46) | (dy > 46)) & ~edge & (gap > -0.2)
        c4 = wash * 0.55 + np.array(INK_MID, float) * 0.45
        a[step, :3] = c4[step].astype(np.uint8)
    return a


# ------------------------------------------------------------------------------------ hand-ruled lines
def ink_path(a, pts, rng, col=INK_MID, w0=1.6, w1=1.0, wob=0.45, light=None, ss=4, pressure=None):
    """Draw a pen stroke along pts into a (RGBA, in place): a soft wobble across the line, the width
    swelling where the pen lands (w0) and settling to w1, the last few pixels lifting off. Pixels
    that the stroke only half covers get the lighter ink (light), so the line has weight and tone."""
    H, W = a.shape[:2]
    pts = np.asarray(P.resample(np.asarray(pts, float), 0.5))
    n = len(pts)
    if n < 2:
        return
    tang = np.gradient(pts, axis=0)
    tang /= np.maximum(1e-6, np.linalg.norm(tang, axis=1, keepdims=True))
    nor = np.stack([-tang[:, 1], tang[:, 0]], 1)
    L = n * 0.5
    ph = rng.random() * 10
    s = np.arange(n) * 0.5
    off = wob * (np.sin(s / 23.0 + ph) * 0.75 + np.sin(s / 9.0 + ph * 2) * 0.25)
    u = s / max(1e-6, L)
    if pressure is None:
        width = w1 + (w0 - w1) * np.exp(-s / 4.0) + 0.16 * np.sin(s / 37 + ph) - 0.35 * np.clip((u - 0.93) / 0.07, 0, 1)
    else:
        width = pressure(u)
    cov = np.zeros((H * ss, W * ss), np.float32)
    P2 = (pts + nor * off[:, None]) * ss
    for i in range(n):
        x, y = P2[i]
        rr = max(0.35, width[i] / 2) * ss
        x0, x1 = int(max(0, x - rr - 1)), int(min(W * ss, x + rr + 2))
        y0, y1 = int(max(0, y - rr - 1)), int(min(H * ss, y + rr + 2))
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        cov[y0:y1, x0:x1] = np.maximum(cov[y0:y1, x0:x1], ((xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2 <= rr * rr))
    c = cov.reshape(H, ss, W, ss).mean((1, 3))
    full = c >= 0.5
    half = (c >= 0.2) & ~full
    a[full, :3] = col
    a[full, 3] = 255
    lc = light if light is not None else tuple(int(v) for v in (np.array(col) * 0.5 + np.array((200, 176, 140)) * 0.5))
    a[half & (a[..., 3] < 255), :3] = lc
    a[half & (a[..., 3] < 255), 3] = 255


def ink_frame(a, x0, y0, x1, y1, rng, col=INK_MID, over=2.5, w0=1.5, w1=1.0, wob=0.25):
    """A ruled box: four strokes, each pulled along a straight-edge a little past the corner."""
    o = over
    for (p, q) in (((x0 - o * rng.uniform(.3, 1), y0), (x1 + o * rng.uniform(.3, 1), y0)),
                   ((x1, y0 - o * rng.uniform(.3, 1)), (x1, y1 + o * rng.uniform(.3, 1))),
                   ((x1 + o * rng.uniform(.3, 1), y1), (x0 - o * rng.uniform(.3, 1), y1)),
                   ((x0, y1 + o * rng.uniform(.3, 1)), (x0, y0 - o * rng.uniform(.3, 1)))):
        ink_path(a, [p, q], rng, col, w0, w1, wob)


# ------------------------------------------------------------------------------------ painted paper tone
def wash_field(W, H, rng, strength=1.0):
    """A painted ground: broad uneven washes laid in horizontal strokes, a few slow blooms, the
    edges darker with age. Returns a value field around 0."""
    seed = rng.randrange(1 << 30)
    big = _noise(W, H, 70, seed, 2)
    mid = _noise(W, H, 24, seed + 1, 2)
    X, Y = P.grid(W, H)
    # brush strokes: noise stretched along x
    st = P.vnoise(W, max(2, H // 6), 9, random.Random(seed + 2), 2)
    st = np.array(Image.fromarray(((st + 1) * 127).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(float) / 127 - 1
    f = 0.045 * big + 0.02 * mid + 0.014 * st
    return f * strength


# ------------------------------------------------------------------------------------ broad-nib capitals
def _arc(cx, cy, rx, ry, a0, a1, n=24):
    return [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a)))
            for a in np.linspace(a0, a1, n)]


def _sk():
    """Skeleton strokes of the title capitals (cap height 10, baseline y = 10, x from 0)."""
    A = _arc
    s = {
        'A': (8.6, [[(4.1, 0.2), (0.6, 10)], [(4.1, 0.2), (7.7, 10)], [(2.0, 6.6), (6.2, 6.6)],
                    [(-0.4, 10), (1.8, 10)], [(6.4, 10), (8.8, 10)]]),
        'B': (7.6, [[(1.1, 0), (1.1, 10)], [(0.1, 0), (3.8, 0)] + A(3.8, 2.4, 2.4, 2.4, -90, 90, 14)[1:] + [(1.1, 4.8)],
                    [(1.1, 4.8), (4.4, 4.8)] + A(4.4, 7.4, 2.7, 2.6, -90, 90, 14)[1:] + [(0.1, 10)]]),
        'C': (8.0, [A(4.7, 5.0, 4.1, 5.0, -50, -300, 30), [(7.3, 1.2), (7.4, 3.0)]]),
        'D': (8.4, [[(1.1, 0), (1.1, 10)], [(0.1, 0), (3.4, 0)] + A(3.4, 5.0, 4.4, 5.0, -90, 90, 24)[1:] + [(0.1, 10)]]),
        'E': (7.2, [[(1.1, 0), (1.1, 10)], [(0.1, 0), (6.2, 0), (6.4, 1.7)], [(1.1, 4.9), (4.9, 4.9)],
                    [(0.1, 10), (6.5, 10), (6.7, 8.2)]]),
        'F': (6.8, [[(1.1, 0), (1.1, 10)], [(0.1, 0), (6.2, 0), (6.4, 1.7)], [(1.1, 4.9), (4.7, 4.9)],
                    [(-0.1, 10), (2.5, 10)]]),
        'G': (8.6, [A(4.7, 5.0, 4.1, 5.0, -50, -300, 30), [(7.3, 1.2), (7.4, 3.0)], [(5.0, 6.0), (8.2, 6.0)],
                    [(7.7, 6.0), (7.7, 9.6)]]),
        'H': (8.4, [[(1.1, 0), (1.1, 10)], [(7.1, 0), (7.1, 10)], [(1.1, 5.0), (7.1, 5.0)],
                    [(0.1, 0), (2.1, 0)], [(6.1, 0), (8.1, 0)], [(0.1, 10), (2.1, 10)], [(6.1, 10), (8.1, 10)]]),
        'I': (3.6, [[(1.6, 0), (1.6, 10)], [(0.3, 0), (2.9, 0)], [(0.3, 10), (2.9, 10)]]),
        'J': (5.2, [[(3.6, 0), (3.6, 7.6)] + A(1.9, 7.6, 1.7, 2.4, 0, 150, 10)[1:], [(2.3, 0), (4.9, 0)]]),
        'K': (7.8, [[(1.1, 0), (1.1, 10)], [(6.6, 0.1), (1.4, 5.7)], [(3.0, 4.1), (7.2, 10)],
                    [(0.1, 0), (2.1, 0)], [(5.6, 0), (7.6, 0)], [(0.1, 10), (2.1, 10)], [(6.2, 10), (8.0, 10)]]),
        'L': (6.8, [[(1.1, 0), (1.1, 10)], [(0.1, 10), (6.3, 10), (6.5, 8.3)], [(0.1, 0), (2.4, 0)]]),
        'M': (10.2, [[(0.9, 10), (1.5, 0.2)], [(1.5, 0.2), (5.1, 9.0)], [(5.1, 9.0), (8.7, 0.2)],
                     [(8.7, 0.2), (9.2, 10)], [(-0.1, 10), (1.9, 10)], [(8.2, 10), (10.2, 10)]]),
        'N': (8.4, [[(1.1, 10), (1.1, 0.2)], [(1.1, 0.2), (7.1, 10)], [(7.1, 10), (7.1, 0)],
                    [(-0.1, 10), (2.1, 10)], [(6.1, 0), (8.1, 0)]]),
        'O': (9.2, [A(4.6, 5.0, 4.2, 5.0, 0, 360, 40)]),
        'P': (7.2, [[(1.1, 0), (1.1, 10)], [(0.1, 0), (4.0, 0)] + A(4.0, 2.7, 2.6, 2.7, -90, 90, 14)[1:] + [(1.1, 5.4)],
                    [(-0.1, 10), (2.3, 10)]]),
        'Q': (9.4, [A(4.6, 5.0, 4.2, 5.0, 0, 360, 40), [(4.6, 8.4), (8.8, 11.0)]]),
        'R': (7.8, [[(1.1, 0), (1.1, 10)], [(0.1, 0), (4.0, 0)] + A(4.0, 2.7, 2.6, 2.7, -90, 90, 14)[1:] + [(1.1, 5.4)],
                    [(3.4, 5.4), (7.0, 10), (7.8, 10)], [(-0.1, 10), (2.3, 10)]]),
        'S': (7.4, [[(6.6, 1.6)] + A(4.0, 2.4, 2.8, 2.4, -30, -260, 16)[0:] + A(3.8, 7.4, 3.0, 2.6, -90, 120, 18)[1:]]),
        'T': (8.4, [[(0.2, 1.8), (0.4, 0), (8.0, 0), (8.2, 1.8)], [(4.2, 0), (4.2, 10)], [(2.8, 10), (5.6, 10)]]),
        'U': (8.4, [[(1.1, 0), (1.1, 6.6)] + A(4.1, 6.6, 3.0, 3.4, 180, 0, 16)[1:], [(7.1, 0), (7.1, 10)],
                    [(0.1, 0), (2.1, 0)], [(6.1, 0), (8.1, 0)]]),
        'V': (8.2, [[(0.5, 0), (4.1, 10)], [(4.1, 10), (7.7, 0)], [(-0.3, 0), (1.7, 0)], [(6.6, 0), (8.6, 0)]]),
        'W': (11.0, [[(0.3, 0), (2.9, 10)], [(2.9, 10), (5.5, 2.6)], [(5.5, 2.6), (8.1, 10)], [(8.1, 10), (10.7, 0)],
                     [(-0.5, 0), (1.5, 0)], [(9.6, 0), (11.4, 0)]]),
        'X': (7.8, [[(0.7, 0), (7.1, 10)], [(6.9, 0), (0.9, 10)], [(-0.1, 0), (1.9, 0)], [(6.0, 0), (7.8, 0)],
                    [(-0.1, 10), (1.9, 10)], [(6.1, 10), (8.1, 10)]]),
        'Y': (7.8, [[(0.5, 0), (3.9, 5.2)], [(7.3, 0), (3.9, 5.2)], [(3.9, 5.2), (3.9, 10)], [(2.5, 10), (5.3, 10)],
                    [(-0.3, 0), (1.7, 0)], [(6.3, 0), (8.1, 0)]]),
        'Z': (7.6, [[(0.5, 1.8), (0.6, 0), (6.9, 0)], [(6.9, 0), (0.6, 10)], [(0.6, 10), (7.0, 10), (7.1, 8.2)]]),
        '&': (8.2, [[(7.2, 10), (2.2, 4.3)] + A(3.9, 2.0, 1.9, 2.0, 140, -60, 12)[1:] + [(4.8, 3.6), (1.6, 6.4)]
                    + A(3.6, 8.0, 2.2, 2.0, 200, 40, 12)[1:] + [(7.2, 6.0)]]),
        "'": (2.4, [[(1.3, 0), (1.3, 2.0), (0.6, 3.6)]]),
        '-': (4.6, [[(0.3, 6.0), (4.3, 6.0)]]),
        '?': (6.2, [[(0.7, 2.1)] + A(3.2, 2.4, 2.5, 2.4, 190, 360 + 60, 16)[1:] + [(3.2, 5.4), (3.2, 7.0)], [(3.2, 9.2), (3.2, 10)]]),
    }
    return s


def nib_glyphs(variant=0, ss=8, nib=2.6, angle=20.0, H=12):
    """Render the title capitals with a broad nib: returns {ch: rows}, '#' full ink, '+' the lighter
    edge where the nib only grazed the pixel. The nib is held flat (about 20 degrees), so downstrokes
    come out full width and the crossbars and one diagonal of every V hairline thin. Three variants
    differ in pen angle, pressure and wobble, so a word never repeats a letter exactly."""
    rng = random.Random(97 + variant * 31)
    ang = math.radians(angle + {0: -2, 1: 3, 2: 1}.get(variant, 0))
    n = np.array([math.cos(ang), -math.sin(ang)])
    out = {}
    for ch, (w, strokes) in _sk().items():
        Wc = int(math.ceil(w + 2.6))
        buf = np.zeros((H * ss, Wc * ss), np.float32)
        for st in strokes:
            pts = np.asarray(P.resample(np.asarray(st, float), 0.12))
            L = len(pts)
            ph = rng.random() * 6
            for i, p in enumerate(pts):
                t = i / max(1, L - 1)
                pr = 0.86 + 0.16 * math.sin(math.pi * min(1, t * 1.6)) + (0.12 if t < 0.06 else 0) - 0.08 * max(0, t - 0.9) / 0.1
                wob = 0.12 * math.sin(i * 0.11 + ph) * (0.6, 1.0, 1.3)[variant % 3]
                q = (p + np.array([1.0 + wob, 0.5])) * ss
                half = nib * pr * ss / 2
                for s in np.linspace(-half, half, int(half * 2) + 2):
                    for th in (-0.2, 0, 0.2):
                        x = q[0] + n[0] * s + n[1] * th * ss * 0.5
                        y = q[1] + n[1] * s - n[0] * th * ss * 0.5
                        xi, yi = int(x), int(y)
                        if 0 <= xi < Wc * ss and 0 <= yi < H * ss:
                            buf[yi, xi] = 1
        # close tiny gaps in the supersampled coverage
        for _ in range(2):
            buf = np.maximum(buf, (np.roll(buf, 1, 0) + np.roll(buf, -1, 0) + np.roll(buf, 1, 1) + np.roll(buf, -1, 1)) >= 3)
        c = buf.reshape(H, ss, Wc, ss).mean((1, 3))
        rows = []
        for y in range(H):
            rows.append(''.join('#' if c[y, x] >= 0.52 else ('+' if c[y, x] >= 0.3 else '.') for x in range(Wc)))
        # trim empty columns at the right
        while rows and all(r[-1] == '.' for r in rows) and len(rows[0]) > 2:
            rows = [r[:-1] for r in rows]
        while rows and all(r[0] == '.' for r in rows) and len(rows[0]) > 2:
            rows = [r[1:] for r in rows]
        out[ch] = rows
    out[' '] = ['.' * 4] * H
    return out
