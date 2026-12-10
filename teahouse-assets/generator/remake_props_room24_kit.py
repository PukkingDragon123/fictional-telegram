"""Remake kit for the room-2 (seating) and room-4 (bedroom) props.

Shared by remake_props_room2*.py and remake_props_room4*.py. Everything here draws at the pack's own
pixel density (640x360 per room); nothing is scaled. Colours come from pixel.RAMPS.

What it gives the prop modules:
  - a registry (@rprop) keyed to the prop records of teahouse-assets/scene.json, so every remade prop
    keeps the size and position it has today
  - light: masks shaded as solids from the upper left (domes, cylinders, bevels), quantised to a ramp
    with tone clusters (no noise), ordered dither only where asked on big soft gradients
  - materials: real wood grain (woodgrain.levels) on bevelled boards, nails, chips, cloth weave
  - finishing: ash_palette.selout (a darker shade of the touching colour, softer on the lit side) and
    ash_palette.despeckle
  - baked shadows like the pack's (contact under standing things, a drop shadow on the wall behind
    hanging things), semi-transparent so the prop can be dragged anywhere
"""
import json
import math
import os
import numpy as np
from PIL import Image

import pixel
from pixel import Canvas, PAL, RAMPS, LOOKUP
import ash_palette as AP
import shade as SH
import woodgrain as WG

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.join(ROOT, 'remake')
SHADOW = (24, 12, 22)
LIGHT = np.array([-0.5, -0.72, 0.55])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47

_SCENE = None


def scene_records():
    global _SCENE
    if _SCENE is None:
        with open(os.path.join(ROOT, 'scene.json')) as f:
            _SCENE = {p['name']: p for p in json.load(f)['props']}
    return _SCENE


def old_record(name):
    return scene_records()[name]


def old_frame0(name):
    rec = old_record(name)
    return np.array(Image.open(os.path.join(ROOT, rec['file'])).convert('RGBA'))


def solid_bbox(a, thr=255):
    m = a[..., 3] >= thr
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


# ---------------------------------------------------------------- registry
REMAKE = {}


def rprop(name, shadow='auto', anchor='tl', fps=None, pad=(0, 0)):
    """Register a remade prop. The function returns a frame list (Canvas or RGBA arrays) or a dict
    mood -> frames. shadow: 'contact' | 'drop' | 'drop_far' | 'none' | 'auto' (from the old prop);
    anchor: how the art lines up with the old art's solid bbox ('tl', 'bc', 'bl', 'br', 'tc', 'none')."""
    def deco(fn):
        REMAKE[name] = dict(name=name, fn=fn, shadow=shadow, anchor=anchor, fps=fps, pad=pad)
        return fn
    return deco


# ---------------------------------------------------------------- colours
def rgb(c):
    if isinstance(c, str):
        if c in PAL:
            return PAL[c]
        import re
        mm = re.match(r'([a-z]+)(\d+)$', c)               # a tone past the end of its ramp: clamp it
        if mm and mm.group(1) in RAMPS:
            cols = RAMPS[mm.group(1)]
            return cols[max(0, min(len(cols) - 1, int(mm.group(2))))]
        return PAL[c]
    return tuple(int(v) for v in c[:3])


def ramp_rgb(names):
    return np.array([rgb(n) for n in names], np.uint8)


def R(name, lo=0, hi=None):
    cols = RAMPS[name]
    hi = len(cols) if hi is None else hi
    return [f'{name}{i}' for i in range(lo, hi)]


def step(c, n):
    return pixel.step(rgb(c), n)


# ---------------------------------------------------------------- canvases
def new(w, h):
    return np.zeros((h, w, 4), np.uint8)


def put(a, x, y, c, alpha=255):
    x, y = int(round(x)), int(round(y))
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        if c is None:
            a[y, x] = 0
        else:
            a[y, x, :3] = rgb(c)
            a[y, x, 3] = alpha


def get(a, x, y):
    x, y = int(x), int(y)
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        return tuple(int(v) for v in a[y, x])
    return (0, 0, 0, 0)


def fill(a, m, c, ox=0, oy=0):
    """Fill mask m (placed at ox, oy) with colour c."""
    h, w = m.shape
    H, W = a.shape[:2]
    x0, y0, x1, y1 = max(0, ox), max(0, oy), min(W, ox + w), min(H, oy + h)
    if x1 <= x0 or y1 <= y0:
        return
    sub = m[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    reg = a[y0:y1, x0:x1]
    if c is None:
        reg[sub] = 0
    else:
        reg[sub, :3] = rgb(c)
        reg[sub, 3] = 255


def paste(a, b, ox=0, oy=0, only_solid=False):
    """Blit RGBA b onto a at (ox, oy); opaque pixels replace, partial alpha blends."""
    h, w = b.shape[:2]
    H, W = a.shape[:2]
    x0, y0, x1, y1 = max(0, ox), max(0, oy), min(W, ox + w), min(H, oy + h)
    if x1 <= x0 or y1 <= y0:
        return a
    s = b[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    d = a[y0:y1, x0:x1]
    full = s[..., 3] == 255
    d[full] = s[full]
    if not only_solid:
        part = (s[..., 3] > 0) & ~full
        if part.any():
            sa = s[..., 3:4].astype(np.float32) / 255.0
            da = d[..., 3:4].astype(np.float32) / 255.0
            oa = sa + da * (1 - sa)
            oc = (s[..., :3] * sa + d[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
            d[part, :3] = np.clip(oc[part], 0, 255).astype(np.uint8)
            d[part, 3] = np.clip(oa[part, 0] * 255, 0, 255).astype(np.uint8)
    return a


def line(a, x0, y0, x1, y1, c):
    cv = Canvas(1, 1)
    cv.a = a
    cv.w, cv.h = a.shape[1], a.shape[0]
    cv.line(x0, y0, x1, y1, c)


def as_canvas(a):
    cv = Canvas(a.shape[1], a.shape[0])
    cv.a = a
    return cv


def solid(a):
    return a[..., 3] == 255


# ---------------------------------------------------------------- masks
def grid(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    return xx + 0.5, yy + 0.5


def ell(w, h, cx, cy, rx, ry):
    X, Y = grid(w, h)
    return ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2 <= 1.0


def poly(w, h, pts):
    c = Canvas(w, h)
    c.poly([(int(round(x)), int(round(y))) for x, y in pts], 'white')
    return c.a[..., 3] > 0


def rect(w, h, x, y, rw, rh):
    m = np.zeros((h, w), bool)
    m[max(0, y):max(0, y + rh), max(0, x):max(0, x + rw)] = True
    return m


def capsule(w, h, pts, r0, r1=None, n=10):
    """Tapered stroke through points (Catmull-Rom), as a mask; also returns samples (x, y, r)."""
    r1 = r0 if r1 is None else r1
    p = [pts[0]] + list(pts) + [pts[-1]]
    samples = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = (np.array(q, float) for q in p[i - 1:i + 3])
        for k in range(n):
            t = k / n
            samples.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    samples.append(np.array(pts[-1], float))
    X, Y = grid(w, h)
    m = np.zeros((h, w), bool)
    L = len(samples)
    out = []
    for i, (x, y) in enumerate(samples):
        r = r0 + (r1 - r0) * i / max(1, L - 1)
        bb = (int(x - r - 2), int(y - r - 2), int(x + r + 3), int(y + r + 3))
        xs0, ys0, xs1, ys1 = max(0, bb[0]), max(0, bb[1]), min(w, bb[2]), min(h, bb[3])
        if xs1 > xs0 and ys1 > ys0:
            m[ys0:ys1, xs0:xs1] |= (X[ys0:ys1, xs0:xs1] - x) ** 2 + (Y[ys0:ys1, xs0:xs1] - y) ** 2 <= r * r
        out.append((x, y, r))
    return m, out


def shift(m, dx, dy):
    """out[y, x] = m[y - dy, x - dx] (moves the mask by dx, dy)."""
    out = np.zeros_like(m)
    h, w = m.shape
    ys0, ys1 = max(0, dy), min(h, h + dy)
    xs0, xs1 = max(0, dx), min(w, w + dx)
    if ys1 > ys0 and xs1 > xs0:
        out[ys0:ys1, xs0:xs1] = m[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out


def edge_in(m, dx, dy):
    """Pixels of m whose neighbour at (+dx, +dy) is outside m."""
    return m & ~shift(m, -dx, -dy)


def dilate(m, n=1):
    for _ in range(n):
        m = m | shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)
    return m


def erode(m, n=1):
    for _ in range(n):
        m = m & shift(m, 1, 0) & shift(m, -1, 0) & shift(m, 0, 1) & shift(m, 0, -1)
    return m


# ---------------------------------------------------------------- light
def quant(v, n, cuts=None):
    if cuts is None:
        cuts = [(i + 1) / n for i in range(n - 1)]
    idx = np.zeros(v.shape, int)
    for c in cuts:
        idx += (v > c).astype(int)
    return np.clip(idx, 0, n - 1)


def dome_normals(m, R=None, profile='round', blur=2):
    hf = SH.height(m, R, profile)
    if blur:
        hf = SH._blur(hf, blur) * m + hf * 0
    return SH.normals(hf)


def lambert(n, light=LIGHT, amb=0.18, kd=0.92):
    return amb + kd * np.clip(n @ light, 0, 1)


def specular(n, power=30, light=LIGHT):
    hv = light + np.array([0, 0, 1.0])
    hv /= np.linalg.norm(hv)
    return np.clip(n @ hv, 0, 1) ** power


def cyl_normals_v(w, h, cx, hw, slope=None):
    """Normals of a vertical cylinder (axis down the image) centred cx with half-width hw (arrays per row ok)."""
    X, Y = grid(w, h)
    cx = np.broadcast_to(np.asarray(cx, float).reshape(-1, 1) if np.ndim(cx) else cx, (h, w))
    hw = np.broadcast_to(np.asarray(hw, float).reshape(-1, 1) if np.ndim(hw) else hw, (h, w))
    u = np.clip((X - cx) / np.maximum(hw, 1e-6), -0.999, 0.999)
    nz = np.sqrt(1 - u * u)
    sl = 0 if slope is None else np.broadcast_to(np.asarray(slope, float).reshape(-1, 1), (h, w))
    n = np.dstack([u, -sl * nz, nz])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def cyl_normals_h(w, h, cy, hh):
    X, Y = grid(w, h)
    cy = np.broadcast_to(np.asarray(cy, float).reshape(1, -1) if np.ndim(cy) else cy, (h, w))
    hh = np.broadcast_to(np.asarray(hh, float).reshape(1, -1) if np.ndim(hh) else hh, (h, w))
    u = np.clip((Y - cy) / np.maximum(hh, 1e-6), -0.999, 0.999)
    nz = np.sqrt(1 - u * u)
    n = np.dstack([np.zeros_like(u), u, nz])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def paint_v(a, m, v, ramp, ox=0, oy=0, cuts=None, dither=0.0, spec=None, spec_thr=0.8, spec_cols=None, clean=True):
    """Paint mask m (at ox, oy) with light values v (0..1) snapped to ramp (dark -> light). dither adds
    a 4x4 ordered dither of that amplitude (only for big soft gradients). spec: specular array; pixels
    above spec_thr take spec_cols[0] (and above the midpoint to 1, spec_cols[1])."""
    h, w = m.shape
    v = np.array(v, float)
    if dither:
        Y, X = np.mgrid[0:h, 0:w]
        v = v + BAYER4[(Y + oy) % 4, (X + ox) % 4] * dither
    n = len(ramp)
    idx = quant(v, n, cuts)
    pal = ramp_rgb(ramp)
    col = pal[idx]
    if clean:                                   # tone clusters, not noise: lone tones join their neighbours
        idx = _clean_idx(idx, m)
        col = pal[idx]
    if spec is not None and spec_cols:
        s1 = spec > spec_thr
        col[s1] = rgb(spec_cols[0])
        if len(spec_cols) > 1:
            s2 = spec > (spec_thr + 1) / 2
            col[s2] = rgb(spec_cols[1])
    H, W = a.shape[:2]
    x0, y0, x1, y1 = max(0, ox), max(0, oy), min(W, ox + w), min(H, oy + h)
    if x1 <= x0 or y1 <= y0:
        return idx
    sub = m[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    reg = a[y0:y1, x0:x1]
    reg[sub, :3] = col[y0 - oy:y1 - oy, x0 - ox:x1 - ox][sub]
    reg[sub, 3] = 255
    return idx


def _clean_idx(idx, m, passes=1):
    idx = idx.copy()
    h, w = idx.shape
    for _ in range(passes):
        P = np.pad(np.where(m, idx, -1), 1, constant_values=-1)
        nb = [P[1:-1, 2:], P[1:-1, :-2], P[2:, 1:-1], P[:-2, 1:-1]]
        same = np.zeros((h, w), bool)
        for q in nb:
            same |= q == idx
        lone = m & ~same
        ys, xs = np.nonzero(lone)
        for y, x in zip(ys, xs):
            ks = [int(q[y, x]) for q in nb if q[y, x] >= 0]
            if len(ks) >= 3:
                best = max(set(ks), key=ks.count)
                if ks.count(best) >= 2:
                    idx[y, x] = best
    return idx


def dome(a, m, ramp, ox=0, oy=0, R=None, profile='round', amb=0.18, kd=0.92, cuts=None, tex=None,
         dither=0.0, spec_pow=0, spec_thr=0.8, spec_cols=None, ao=0.0, light=LIGHT):
    """Shade a silhouette as a rounded solid lit from the upper left."""
    n = dome_normals(m, R, profile)
    v = lambert(n, light, amb, kd)
    if ao:
        h = m.shape[0]
        ys = np.arange(h)[:, None] / max(1, h - 1)
        v = v - ao * ys ** 2
    if tex is not None:
        v = v + tex
    sp = specular(n, spec_pow, light) if spec_pow else None
    return paint_v(a, m, v, ramp, ox, oy, cuts, dither, sp, spec_thr, spec_cols)


def lathe(w, h, prof, ramp, amb=0.16, kd=0.95, cuts=None, spec_pow=0, spec_thr=0.8, spec_cols=None, tex=None,
          rim_dark=0.1, wobble=0.35, seed=0):
    """A turned object (pot, cup, bottle): prof(t) -> half width for t 0..1 top to bottom. Returns (rgba, mask)."""
    a = new(w, h)
    cx = w / 2
    hw = np.array([prof(y / max(1, h - 1)) for y in range(h)])
    sl = np.gradient(hw)
    wl = wobble * np.sin(np.arange(h) * 0.37 + seed)
    wr = wobble * np.sin(np.arange(h) * 0.29 + seed * 1.7)
    xl, xr = cx - hw - wl, cx + hw + wr
    ccx, chw = (xl + xr) / 2, (xr - xl) / 2
    X, Y = grid(w, h)
    m = (X >= xl[:, None]) & (X <= xr[:, None]) & (hw[:, None] > 0.3)
    n = cyl_normals_v(w, h, ccx, chw, sl)
    v = lambert(n, LIGHT, amb, kd)
    u = np.abs((X - ccx[:, None]) / np.maximum(chw[:, None], 1e-6))
    v = v - rim_dark * (u > 0.9)
    if tex is not None:
        v = v + tex
    sp = specular(n, spec_pow) if spec_pow else None
    paint_v(a, m, v, ramp, 0, 0, cuts, 0.0, sp, spec_thr, spec_cols)
    return a, m


# ---------------------------------------------------------------- wood
def wood(a, m, ox, oy, along='h', base=3, ramp='wood', seed=1.0, ring=3.0, knots=True, contrast=1.0,
         shade=None, lo=1, hi=None, width=None):
    """Grain a mask: ramp[base + grain level + shade] per pixel. shade: int array (same shape as m) of
    extra tone steps (bevels, AO)."""
    h, w = m.shape
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    if along == 'h':
        lv = WG.levels(X + ox + seed * 37.0, Y, seed, width or h, ring, knots and w > 20, contrast)
    else:
        lv = WG.levels(Y + oy + seed * 37.0, X, seed, width or w, ring, knots and h > 20, contrast)
    cols = RAMPS[ramp]
    hi = len(cols) - 1 if hi is None else hi
    idx = base + lv + (0 if shade is None else shade)
    idx = np.clip(idx, lo, hi)
    pal = np.array(cols, np.uint8)
    H, W = a.shape[:2]
    x0, y0, x1, y1 = max(0, ox), max(0, oy), min(W, ox + w), min(H, oy + h)
    if x1 <= x0 or y1 <= y0:
        return
    sub = m[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    reg = a[y0:y1, x0:x1]
    reg[sub, :3] = pal[idx[y0 - oy:y1 - oy, x0 - ox:x1 - ox]][sub]
    reg[sub, 3] = 255


def board(a, x, y, w, h, along='h', base=3, ramp='wood', seed=1.0, bevel=1, ao_bottom=0, chips=0, rng=None,
          knots=True, ring=3.0, lit_edge=True, contrast=1.0, mask=None):
    """A bevelled board: grain, a lit top/left edge, a shaded bottom/right edge, a dark crisp line where it
    meets what is behind (left to selout), optional chips knocked out of the arrises."""
    m = np.ones((h, w), bool) if mask is None else mask.copy()
    sh = np.zeros((h, w), int)
    if bevel:
        top = edge_in(m, 0, -1)
        left = edge_in(m, -1, 0)
        bot = edge_in(m, 0, 1)
        right = edge_in(m, 1, 0)
        if lit_edge:
            sh[top] += 2
            sh[left & ~top] += 1
        sh[bot] -= 2
        sh[right & ~bot] -= 1
        if bevel > 1:
            sh[edge_in(m & ~top, 0, -1) & ~top] += 1
            sh[edge_in(m & ~bot, 0, 1) & ~bot] -= 1
    if ao_bottom:
        Y = np.arange(h)[:, None] * np.ones((1, w))
        sh -= (Y >= h - ao_bottom).astype(int)
    wood(a, m, x, y, along, base, ramp, seed, ring, knots, contrast, sh)
    if chips and rng is not None:
        for _ in range(chips):
            side = rng.choice(('t', 'b', 'l', 'r'))
            if side in ('t', 'b'):
                cx = rng.randint(2, max(3, w - 4))
                cw = rng.randint(2, 4)
                yy = 0 if side == 't' else h - 1
                for i in range(cw):
                    if side == 't':
                        put(a, x + cx + i, y, None if i in (0, cw - 1) else RAMPS[ramp][min(6, base + 1)])
                        put(a, x + cx + i, y + 1, RAMPS[ramp][max(0, base - 1)] if 0 < i < cw - 1 else None)
                    else:
                        put(a, x + cx + i, y + h - 1, None)
                        if 0 < i < cw - 1:
                            put(a, x + cx + i, y + h - 2, RAMPS[ramp][max(0, base - 2)])
            else:
                cy = rng.randint(2, max(3, h - 4))
                ch = rng.randint(2, 4)
                for i in range(ch):
                    if side == 'l':
                        put(a, x, y + cy + i, None)
                        if 0 < i < ch - 1:
                            put(a, x + 1, y + cy + i, RAMPS[ramp][min(6, base + 1)])
                    else:
                        put(a, x + w - 1, y + cy + i, None)
                        if 0 < i < ch - 1:
                            put(a, x + w - 2, y + cy + i, RAMPS[ramp][max(0, base - 2)])
    return m


def nail(a, x, y, kind='iron'):
    """A small forged nail head: dark rim, lit top-left, a rust smudge under it."""
    if kind == 'iron':
        put(a, x, y, 'stone3'); put(a, x + 1, y, 'stone1'); put(a, x, y + 1, 'stone1'); put(a, x + 1, y + 1, 'stone0')
    elif kind == 'brass':
        put(a, x, y, 'gold4'); put(a, x + 1, y, 'gold2'); put(a, x, y + 1, 'gold2'); put(a, x + 1, y + 1, 'gold0')
    else:
        put(a, x, y, 'stone2'); put(a, x, y + 1, 'stone0')


def darken_mask(a, m, n=1, ox=0, oy=0, keep=None):
    """Step every masked pixel n tones along its own ramp (negative = darker)."""
    h, w = m.shape
    H, W = a.shape[:2]
    ys, xs = np.nonzero(m)
    cache = {}
    for y, x in zip(ys, xs):
        Y, X = y + oy, x + ox
        if 0 <= Y < H and 0 <= X < W and a[Y, X, 3] == 255:
            c = tuple(int(v) for v in a[Y, X, :3])
            if keep and c in keep:
                continue
            if c not in cache:
                cache[c] = pixel.step(c, n)
            a[Y, X, :3] = cache[c]


def tone(a, x, y, n):
    """Step one pixel n tones along its ramp."""
    x, y = int(x), int(y)
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1] and a[y, x, 3] == 255:
        a[y, x, :3] = pixel.step(tuple(int(v) for v in a[y, x, :3]), n)


# ---------------------------------------------------------------- finishing
def finish(a, steps=2, lit_steps=1, speck=False, corners=False):
    """Despeckle stray pixels, then a selective outline (a darker shade of the touching colour, softer on
    the lit top-left). Needs a 1 px transparent margin round the art."""
    if speck:
        a = AP.despeckle(a)
    return AP.selout(a, steps=steps, lit_steps=lit_steps, corners=corners)


def inner_lines(a, m, c=None, n=-2, ox=0, oy=0):
    """A crisp edge line where a part meets what is behind it inside the sprite: the part's own colour
    stepped darker along its bottom/right border."""
    darken_mask(a, edge_in(m, 0, 1) | edge_in(m, 1, 0), n, ox, oy)


# ---------------------------------------------------------------- shadows (baked, like the pack's)
def contact_shadow(out, art_mask, strength=1.0, rows=2, grow=2.5, ry=None):
    a = art_mask
    rws = np.nonzero(a.any(axis=1))[0]
    if len(rws) == 0:
        return
    rb = rws[-1]
    foot = a[max(0, rb - rows):rb + 1].any(axis=0)
    xs = np.nonzero(foot)[0]
    x0, x1 = xs[0], xs[-1]
    cx = (x0 + x1) / 2 + 0.5
    rx = (x1 - x0) / 2 + grow
    ry = ry or max(1.6, min(5.0, rx * 0.17))
    H, W = out.shape[:2]
    X, Y = grid(W, H)
    d = ((X - cx) / rx) ** 2 + ((Y - (rb + 0.5)) / ry) ** 2
    al = np.where(d < 0.45, 125, np.where(d < 0.8, 85, np.where(d <= 1, 50, 0))) * strength
    sh = new(W, H)
    sh[..., :3] = SHADOW
    sh[..., 3] = al.astype(np.uint8)
    sh[out[..., 3] == 255] = 0
    base = out.copy()
    out[:] = 0
    paste(out, sh)
    paste(out, base)


def drop_shadow(out, art_mask, dx=3, dy=3, alpha=62, soft=True):
    H, W = out.shape[:2]
    m = shift(art_mask, dx, dy)
    sh = new(W, H)
    sh[..., :3] = SHADOW
    sh[m, 3] = alpha
    if soft:                              # a lighter penumbra one pixel further out
        pen = dilate(m) & ~m & shift(dilate(art_mask), dx + 1, dy + 1)
        sh[pen & ~m, 3] = alpha // 2
    sh[out[..., 3] == 255] = 0
    base = out.copy()
    out[:] = 0
    paste(out, sh)
    paste(out, base)


def auto_shadow(name):
    rec = old_record(name)
    a = old_frame0(name)
    semi = a[..., 3][(a[..., 3] > 0) & (a[..., 3] < 255)]
    if len(semi) == 0:
        return 'none'
    s = set(semi.tolist())
    if s <= {50, 85, 125}:
        return 'contact'
    if s == {62}:
        return 'drop'
    if rec['layer'] == 'ceiling':
        return 'halo'
    return 'none'


def place(name, frames, shadow='auto', anchor='tl', pad=(0, 0)):
    """Fit remade frames into the old record's exact canvas: line the art's solid bbox up with the old one
    (anchor), then bake the shadow. Returns a list of RGBA arrays (record w x h)."""
    rec = old_record(name)
    W, H = rec['w'], rec['h']
    old = old_frame0(name)
    obb = solid_bbox(old)
    arrs = [f.a if isinstance(f, Canvas) else f for f in frames]
    abb = solid_bbox(arrs[0])
    if shadow == 'auto':
        shadow = auto_shadow(name)
    if anchor == 'none' or obb is None or abb is None:
        dx, dy = 0, 0
    else:
        ox0, oy0, ox1, oy1 = obb
        ax0, ay0, ax1, ay1 = abb
        if anchor == 'tl':
            dx, dy = ox0 - ax0, oy0 - ay0
        elif anchor == 'bc':
            dx, dy = int(round((ox0 + ox1) / 2 - (ax0 + ax1) / 2)), oy1 - ay1
        elif anchor == 'bl':
            dx, dy = ox0 - ax0, oy1 - ay1
        elif anchor == 'br':
            dx, dy = ox1 - ax1, oy1 - ay1
        elif anchor == 'tc':
            dx, dy = int(round((ox0 + ox1) / 2 - (ax0 + ax1) / 2)), oy0 - ay0
        else:
            raise ValueError(anchor)
    dx += pad[0]
    dy += pad[1]
    out = []
    for fa in arrs:
        o = new(W, H)
        paste(o, fa, dx, dy)
        m = o[..., 3] == 255
        if shadow == 'contact':
            contact_shadow(o, m)
        elif shadow == 'drop':
            drop_shadow(o, m)
        elif shadow == 'drop_far':
            drop_shadow(o, m, 5, 6, 48)
        out.append(o)
    return out


# ---------------------------------------------------------------- export
def sheet(frames):
    h, w = frames[0].shape[:2]
    s = new(w * len(frames), h)
    for i, f in enumerate(frames):
        s[:, i * w:(i + 1) * w] = f
    return s


def save_png(a, rel, scale=1):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = Image.fromarray(a, 'RGBA')
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    im.save(path)
    return 'remake/' + rel.replace(os.sep, '/')


def export(name, frames_or_anims):
    """Save frame 0, the sheet(s) and the 3x copies; return the scene record."""
    rec0 = old_record(name)
    d = f'room{rec0["room"]}'
    rec = dict(name=name, room=rec0['room'], layer=rec0['layer'], x=rec0['x'], y=rec0['y'])
    if isinstance(frames_or_anims, dict):
        anims = frames_or_anims
        frames = next(iter(anims.values()))
    else:
        anims = None
        frames = frames_or_anims
    h, w = frames[0].shape[:2]
    rec.update(w=w, h=h, draggable=rec0['draggable'], placed_by_default=rec0['placed_by_default'])
    rec['file'] = save_png(frames[0], f'props/{d}/{name}.png')
    save_png(frames[0], f'props_3x/{d}/{name}.png', 3)
    if len(frames) > 1:
        rec['frames'] = len(frames)
        rec['fps'] = rec0.get('fps')
        rec['sheet'] = save_png(sheet(frames), f'props/{d}/{name}_sheet.png')
        rec['sheet_cols'] = len(frames)
        save_png(sheet(frames), f'props_3x/{d}/{name}_sheet.png', 3)
    if anims:
        rec['anims'] = {}
        for an, fr in anims.items():
            old = (rec0.get('anims') or {}).get(an, {})
            rec['anims'][an] = dict(frames=len(fr), fps=old.get('fps', rec0.get('fps')),
                                    sheet=save_png(sheet(fr), f'props/{d}/{name}_{an}_sheet.png'), sheet_cols=len(fr))
            save_png(sheet(fr), f'props_3x/{d}/{name}_{an}_sheet.png', 3)
    rec['desc'] = rec0['desc']
    for k in ('on_click',):
        if k in rec0:
            rec[k] = rec0[k]
    return rec


# ---------------------------------------------------------------- foliage
def foliage(a, lobes, ramp, rng, leaf_len=(3, 5), leaf_w=1.5, spacing=2.6, kind='leaf', cuts=None, amb=0.14,
            under=0.35, edge_out=True, ox=0, oy=0, flowers=None, flower_p=0.0, up_bias=0.6):
    """A pixel artist's leaf clump: the mass of lobes lit as one form from the upper left (its underside in
    its own shade), then leaf (or needle-fan) shapes laid over it dark to light, so lit leaves sit on top
    and the outer ones break the silhouette. lobes: (cx, cy, rx, ry). Returns the mass mask."""
    from leaves import leaf_stamp, needle_stamp
    H, W = a.shape[:2]
    m = np.zeros((H, W), bool)
    for (cx, cy, rx, ry) in lobes:
        m |= ell(W, H, cx, cy, rx, ry)
    if not m.any():
        return m
    n = dome_normals(m, R=max(2.5, min(min(r[2], r[3]) for r in lobes) * 0.9), profile='round', blur=2)
    v = lambert(n, amb=amb)
    ys, xs = np.nonzero(m)
    y0, y1 = ys.min(), ys.max()
    Y = np.arange(H)[:, None] * np.ones((1, W))
    for (cx, cy, rx, ry) in lobes:                                    # each lobe's underside in shade
        inl = ell(W, H, cx, cy, rx, ry)
        v = v - under * inl * np.clip((Y - cy) / ry, 0, 1) ** 1.6
    nr = len(ramp)
    cuts = cuts or [0.18 + 0.72 * (i + 1) / nr for i in range(nr - 1)]
    base = np.clip(v - 0.12, 0, 1)
    paint_v(a, m, base, list(ramp)[:max(2, nr - 1)], cuts=cuts[:max(1, nr - 2)])
    pal = ramp_rgb(ramp)
    pts = []
    for gy in np.arange(y0 - 1, y1 + 2, spacing * 0.8):
        for gx in np.arange(xs.min() - 1, xs.max() + 2, spacing):
            x = gx + rng.uniform(-0.8, 0.8) + (spacing / 2 if int(gy / spacing) % 2 else 0)
            y = gy + rng.uniform(-0.6, 0.6)
            xi, yi = int(x), int(y)
            if not (0 <= xi < W and 0 <= yi < H) or not m[yi, xi]:
                continue
            # leaves point outward from the nearest lobe centre, a little upward
            best = min(lobes, key=lambda L: ((x - L[0]) / L[2]) ** 2 + ((y - L[1]) / L[3]) ** 2)
            ang = math.atan2((y - best[1]) - up_bias * best[3], (x - best[0]) + 1e-3)
            ang += rng.uniform(-0.5, 0.5)
            pts.append((float(v[yi, xi]) + rng.uniform(-0.04, 0.04), x, y, ang))
    pts.sort()
    for lv, x, y, ang in pts:
        L = rng.randint(leaf_len[0], leaf_len[1])
        cells = needle_stamp(ang, L) if kind == 'needle' else leaf_stamp(ang, L, leaf_w)
        for (dx, dy, sd) in cells:
            X, Y_ = int(x) + dx, int(y) + dy
            if not (0 <= X < W and 0 <= Y_ < H):
                continue
            if not m[Y_, X] and not edge_out:
                continue
            lvv = lv + (0.1 if sd > 0 else (-0.02 if sd == 0 else -0.1))
            k = int(sum(lvv > c for c in cuts))
            a[Y_, X, :3] = pal[min(nr - 1, k)]
            a[Y_, X, 3] = 255
        if flowers and rng.random() < flower_p and lv > 0.5:
            fl = flowers
            put(a, x, y - 1, fl[0]); put(a, x + 1, y - 1, fl[1]); put(a, x, y, fl[1])
    return m
