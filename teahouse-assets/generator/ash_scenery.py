"""The Ashwood forest round the lumber hut, built from the finished Ashwood flora.

The hut's clearing and yard sit in the same forest as the rest of Ashwood: the trees, ferns, grass,
flowers, mistberry brambles, silence root, fungi, moss, rocks, deadwood and leaf litter are the
sprites in ashwood_forest/flora (index.json, sheets with anchors), placed by hand. Far rows are hazed
toward the mist (and snapped back onto the palette), mist bands drift between them, everything that
stands on the ground throws a soft shadow (ash_forest.cast_shadow, baked into the ground as ramp steps)
and the sun comes through the fog in shafts from the upper left.

Trees sway on 16 frames, plants on 8: a forest layer is 16 frames at 8 fps (plants take frame i % 8).
"""
import json
import math
import os

import numpy as np
from PIL import Image

import pixel
from pixel import PAL, RAMPS, LOOKUP, step
import ash_palette as AP

HERE = os.path.dirname(os.path.abspath(__file__))
FLORA = os.path.join(HERE, '..', 'ashwood_forest', 'flora')
W, H = 640, 360
NF = 16                      # frames of a forest layer
FFPS = 8
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

_INDEX = {e['name']: e for e in json.load(open(os.path.join(FLORA, 'index.json')))}
_CACHE = {}

# the palette every pixel is snapped back onto after hazing
_RAMPS_OK = ['mist', 'ash', 'ashleaf', 'spirit', 'mistberry', 'silroot', 'ashsoil', 'char', 'lamp', 'stone']
PAL_ARR = np.array([c for r in _RAMPS_OK for c in RAMPS[r]], np.int32)
_SNAP = {}


def snap_rgb(rgb):
    """Nearest palette colour for each pixel of an (..., 3) array."""
    flat = rgb.reshape(-1, 3).astype(np.int32)
    keys = (flat[:, 0] << 16) | (flat[:, 1] << 8) | flat[:, 2]
    uk, inv = np.unique(keys, return_inverse=True)
    out = np.zeros((len(uk), 3), np.uint8)
    for i, k in enumerate(uk):
        k = int(k)
        if k not in _SNAP:
            c = np.array([(k >> 16) & 255, (k >> 8) & 255, k & 255], np.int32)
            d = ((PAL_ARR - c) ** 2).sum(1)
            _SNAP[k] = PAL_ARR[int(d.argmin())].astype(np.uint8)
        out[i] = _SNAP[k]
    return out[inv.reshape(-1)].reshape(rgb.shape)


def flora(name):
    """A flora sprite: dict(frames=[RGBA arrays], anchor=(x, y), w, h, n)."""
    if name in _CACHE:
        return _CACHE[name]
    e = _INDEX[name]
    d = os.path.join(FLORA, os.path.dirname(e['path']))
    sheet = np.asarray(Image.open(os.path.join(d, name + '_sheet.png')).convert('RGBA'))
    w, h, cols = e['w'], e['h'], e.get('sheet_cols', 1)
    frames = []
    for i in range(e['frames']):
        r, c = divmod(i, cols)
        frames.append(sheet[r * h:(r + 1) * h, c * w:(c + 1) * w].copy())
    s = dict(frames=frames, anchor=tuple(e['anchor']), w=w, h=h, n=len(frames), name=name)
    _CACHE[name] = s
    return s


def hazed(name, k, flip=False):
    """A flora sprite pulled k of the way toward the mist (aerial perspective), snapped to the palette."""
    key = (name, round(k, 3), flip)
    if key in _CACHE:
        return _CACHE[key]
    s = flora(name)
    tow = np.array(RAMPS['mist'][4], np.float32)
    frames = []
    for a in s['frames']:
        b = a.copy()
        if k > 0:
            m = b[..., 3] > 0
            mixed = np.clip(b[..., :3].astype(np.float32) * (1 - k) + tow * k + 0.5, 0, 255).astype(np.uint8)
            b[..., :3] = np.where(m[..., None], snap_rgb(mixed), b[..., :3])
        if flip:
            b = b[:, ::-1].copy()
        frames.append(b)
    ax, ay = s['anchor']
    out = dict(s, frames=frames, anchor=(s['w'] - 1 - ax if flip else ax, ay))
    _CACHE[key] = out
    return out


def put(dst, a, x, y):
    """Alpha-over (0/255 alpha, or stepped alpha) of RGBA a onto RGBA dst at top-left (x, y)."""
    h, w = a.shape[:2]
    x, y = int(x), int(y)
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    blk = a[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    full = blk[..., 3] == 255
    d[full] = blk[full]
    part = (blk[..., 3] > 0) & ~full
    if part.any():
        al = blk[part][:, 3:4].astype(np.float32) / 255.0
        dd = d[part].astype(np.float32)
        empty = dd[:, 3] == 0
        rgb = np.where(empty[:, None], blk[part][:, :3], blk[part][:, :3] * al + dd[:, :3] * (1 - al))
        alpha = np.where(empty, blk[part][:, 3], np.maximum(dd[:, 3], blk[part][:, 3]))
        d[part] = np.concatenate([rgb, alpha[:, None]], 1).astype(np.uint8)


def place(dst, spr, fx, fy, f=0):
    """Put a flora sprite (or one of mine with an anchor) with its anchor at (fx, fy)."""
    a = spr['frames'][f % len(spr['frames'])]
    ax, ay = spr['anchor']
    put(dst, a, fx - ax, fy - ay)


def sprite_of(canvas_or_array, anchor=None):
    """Wrap one of my painted sprites (Canvas or array) as a one-frame placeable sprite."""
    a = canvas_or_array.a if hasattr(canvas_or_array, 'a') else canvas_or_array
    h, w = a.shape[:2]
    return dict(frames=[a], anchor=anchor or (w // 2, h - 1), w=w, h=h, n=1)


# ---------------------------------------------------------------- shadows, baked into what they fall on
def shadow_mask(spr, length=0.3, shear=0.55, f=0):
    """The soft shadow a sprite throws (ash_forest.cast_shadow) as a strength map, with its offset."""
    import ash_forest as AF
    key = ('sh', spr.get('name', id(spr)), length, shear)
    if key in _CACHE and spr.get('name'):
        return _CACHE[key]
    a, ox, oy = AF.cast_shadow(spr['frames'][f], spr['anchor'], length=length, shear=shear, strength=1.0)
    m = a[..., 3].astype(np.float32) / 255.0
    out = (m, ox, oy)
    if spr.get('name'):
        _CACHE[key] = out
    return out


def darken(dst, m, x, y, cuts=(0.2, 0.62)):
    """Step dst's pixels down its own ramps where the mask m (0..1) is above the cuts: one step over
    the first, two over the second (palette-true shade)."""
    h, w = m.shape
    x, y = int(x), int(y)
    for yy, xx in zip(*np.nonzero(m > cuts[0])):
        Y, X = y + yy, x + xx
        if 0 <= Y < dst.shape[0] and 0 <= X < dst.shape[1] and dst[Y, X, 3]:
            n = -2 if m[yy, xx] > cuts[1] else -1
            dst[Y, X, :3] = step(tuple(int(v) for v in dst[Y, X, :3]), n)


def cast(ground, spr, fx, fy, length=0.3, shear=0.55):
    m, ox, oy = shadow_mask(spr, length, shear)
    darken(ground, m, fx + ox, fy + oy)


def contact(ground, x0, x1, y, depth=3):
    """Ambient occlusion along the line where something sits on the ground."""
    for yy in range(y - 1, y + depth):
        for xx in range(int(x0), int(x1)):
            if 0 <= yy < ground.shape[0] and 0 <= xx < ground.shape[1] and ground[yy, xx, 3]:
                if yy < y + depth - 1 or (xx + yy) % 2 == 0:
                    ground[yy, xx, :3] = step(tuple(int(v) for v in ground[yy, xx, :3]), -1)


# ---------------------------------------------------------------- the misty sky and the forest rows
def sky(sun=(70, -30)):
    """Pale mist, brighter toward the sun in the upper left, in clean bands."""
    a = np.zeros((H, W, 4), np.uint8)
    ramp = RAMPS['mist']
    for y in range(H):
        for x in range(W):
            d = math.hypot((x - sun[0]) / 1.6, y - sun[1])
            v = 6.2 - d / 120.0 + 0.2 * math.sin(x / 47.0 + y / 31.0)
            b = int(math.floor(v))
            if v - b > 0.86 and (x + y) % 2 == 0:
                b += 1
            a[y, x, :3] = ramp[max(2, min(6, b))]
            a[y, x, 3] = 255
    return a


def tree_row(dst, names, feet_y, xs, k, f, flips=()):
    """A row of trees (far or near), hazed by k, their feet on feet_y (+ a little each), frame f."""
    for i, x in enumerate(xs):
        nm = names[i % len(names)]
        spr = hazed(nm, k, flip=i in flips)
        place(dst, spr, x, feet_y + (i * 7) % 5, f % spr['n'])


def mist_floor(dst, y0, y1, tone_idx, seed=0.0):
    """A bank of mist lying along the foot of a row: a wavy top edge, a checker row at the edge."""
    for x in range(W):
        top = y0 + 3 * math.sin(x / 37.0 + seed) + 2 * math.sin(x / 13.0 + seed * 2)
        for y in range(int(top), y1):
            if 0 <= y < H and (y > top + 1 or (x + y) % 2 == 0):
                dst[y, x, :3] = RAMPS['mist'][tone_idx]
                dst[y, x, 3] = 255


def mist_band_frames(bands, n=96):
    """Bands of fog drifting across in front of the far rows (stepped alpha), one width per loop."""
    frames = []
    for f in range(n):
        a = np.zeros((H, W, 4), np.uint8)
        for (yc, hh, speed, tone_idx, alpha, seed) in bands:
            off = f * W * speed / n
            for x in range(W):
                u = (x + off) / W * 2 * math.pi
                thick = hh * (0.55 + 0.25 * math.sin(u * 2 + seed) + 0.2 * math.sin(u * 5 + seed * 3))
                top = yc - thick / 2 + 2 * math.sin(u * 3 + seed)
                for y in range(int(top), int(top + thick)):
                    if 0 <= y < H:
                        t = (y - top) / max(1.0, thick)
                        core = 0.25 < t < 0.75
                        if core or (x + y) % 2 == 0:
                            a[y, x, :3] = RAMPS['mist'][tone_idx]
                            a[y, x, 3] = alpha if core else alpha * 2 // 3
        frames.append(a)
    return frames


def sun_shafts(origin=(40, -40), angles=(0.82, 0.95, 1.08, 1.2), widths=(18, 10, 24, 12), reach=330, alpha=(46, 26)):
    """Soft shafts of sun through the fog from the upper left: long tapering wedges, two steps of
    alpha (stronger in the core), the mist's palest colour."""
    a = np.zeros((H, W, 4), np.uint8)
    ox, oy = origin
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = xx - ox, yy - oy
    dist = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    for th, wd in zip(angles, widths):
        across = np.abs(np.sin(ang - th)) * dist
        half = wd * (0.4 + 0.6 * dist / reach)
        fade = np.clip(1 - dist / reach, 0, 1)
        core = (across < half * 0.45) & (np.cos(ang - th) > 0) & (fade > 0.15)
        edge = (across < half) & (np.cos(ang - th) > 0) & (fade > 0.05) & ~core
        a[core, :3] = RAMPS['mist'][6]
        a[core, 3] = np.maximum(a[core, 3], (alpha[0] * np.clip(fade[core] * 1.5, 0, 1)).astype(np.uint8))
        e = edge & ((xx + yy) % 2 == 0)
        a[e, :3] = RAMPS['mist'][6]
        a[e, 3] = np.maximum(a[e, 3], alpha[1])
    return a


# ---------------------------------------------------------------- the forest floor
def floor_base(y_top, dst=None, seed=0.0):
    """Ash-grey forest soil: darker toward you, broad soft swathes in clean tones (no dither)."""
    a = dst if dst is not None else np.zeros((H, W, 4), np.uint8)
    ramp = RAMPS['ashsoil']
    for y in range(y_top, H):
        t = (y - y_top) / max(1, H - y_top)
        for x in range(W):
            v = 4.35 - 1.5 * t + 0.35 * math.sin(x / 53.0 + y / 29.0 + seed) + 0.22 * math.sin(x / 19.0 - y / 11.0 + seed)
            a[y, x, :3] = ramp[max(1, min(6, int(math.floor(v))))]
            a[y, x, 3] = 255
    return a


LITTER = ['leaf_litter_a', 'leaf_litter_b', 'leaf_litter_violet', 'twig_litter_a', 'twig_litter_b']


def litter(dst, y_top, density, avoid=None, seed=3):
    """Leaf and twig litter over the floor on a jittered grid, thicker where density() says (drifts
    against things, thin on the path), each piece a flora decal."""
    import random
    rng = random.Random(seed)
    sprs = [flora(n) for n in LITTER]
    gy = y_top + 2
    row = 0
    while gy < H + 4:
        step_x = 15 + row % 3 * 2
        gx = -10 + (row % 2) * 8
        while gx < W + 10:
            x = gx + rng.randint(-5, 5)
            y = gy + rng.randint(-2, 2)
            if rng.random() < density(x, y) and not (avoid and avoid(x, y)):
                k = rng.random()
                s = sprs[0] if k < 0.38 else sprs[1] if k < 0.62 else sprs[3] if k < 0.78 else sprs[4] if k < 0.9 else sprs[2]
                place(dst, s, x, y)
            gx += step_x
        gy += 7 + (row % 2)
        row += 1
