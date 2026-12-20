"""Painting toolkit for the tea master's ledger (recipe_book.py).

Everything is painted at the game's native density (640x360 screen, shown at 3x). Forms are built as
masks + height fields, lit from the upper left and snapped to hue-shifted ramps (dark -> light, shadows
lean purple/red, lights lean yellow), then outlined with ash_palette.selout and cleaned with despeckle,
the way the rest of the teahouse is painted.

    import recipe_book_paint as P
    a = P.canvas(w, h)                       # RGBA uint8
    P.put(a, mask, P.shade(hf, mask, 'leath', lo=1, hi=6))
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import pixel
import ash_palette as AP
import shade as SH

# --------------------------------------------------------------------------------------- palette
BOOK_RAMPS = {
    # oxblood calf leather, plum in the shadows, saddle-tan where it is rubbed
    'leath':  [(22, 10, 16), (38, 16, 22), (56, 22, 26), (76, 30, 30), (98, 40, 34), (122, 54, 40),
               (148, 74, 50), (172, 100, 66), (196, 132, 92)],
    # rubbed suede / worn leather edges
    'suede':  [(70, 40, 34), (102, 62, 44), (134, 88, 58), (164, 118, 78), (192, 150, 104)],
    # old laid paper, warm cream with a grey-violet shadow end
    # the ledger's pages: a finer ramp of warm cream, so the painted tone can move in small steps
    'paper':  [(150, 116, 92), (176, 144, 110), (198, 168, 128), (213, 187, 144), (223, 201, 157),
               (231, 213, 170), (238, 223, 183), (244, 233, 197), (249, 241, 212)],
    'parch':  [(92, 72, 66), (124, 100, 84), (156, 128, 100), (186, 158, 120), (208, 184, 140),
               (226, 206, 162), (238, 224, 186), (248, 238, 208)],
    # brass fittings and gilt
    'brass':  [(36, 24, 22), (64, 42, 28), (102, 70, 36), (146, 104, 46), (190, 146, 62), (226, 190, 96),
               (248, 228, 160), (255, 250, 222)],
    'verd':   [(34, 62, 60), (56, 98, 86), (88, 136, 112), (132, 172, 142)],
    # iron-gall ink: blue-black when wet, sepia brown as it ages
    'sepia':  [(18, 14, 24), (34, 24, 32), (52, 36, 38), (74, 52, 46), (100, 74, 58), (128, 100, 76)],
    # vermilion rubric ink and the red ribbon silk
    'rubric': [(70, 18, 24), (112, 28, 30), (156, 44, 38), (196, 70, 48), (226, 112, 74), (244, 158, 112)],
    'wax':    [(48, 8, 18), (82, 14, 24), (120, 22, 30), (160, 34, 36), (198, 58, 48), (230, 104, 78),
               (250, 160, 130)],
    'graph':  [(84, 80, 88), (110, 106, 112), (138, 134, 136), (164, 160, 158)],
    # tea / foxing stains
    'fox':    [(110, 66, 44), (138, 92, 58), (164, 120, 80), (188, 148, 102)],
    # marbled endpaper inks
    'marbi':  [(20, 26, 52), (30, 44, 82), (46, 68, 114), (78, 102, 146), (122, 144, 178)],
    'marbo':  [(96, 50, 26), (150, 90, 36), (196, 136, 58), (228, 180, 96)],
    # cloth tabs
    'linen':  [(60, 46, 46), (96, 78, 70), (136, 116, 98), (176, 158, 130), (210, 196, 166)],
    # ---- ingredients
    'sencha': [(10, 28, 26), (18, 46, 36), (28, 68, 44), (44, 94, 50), (70, 124, 56), (108, 156, 66),
               (156, 190, 90), (204, 222, 136)],
    'matcha': [(24, 48, 26), (40, 80, 34), (64, 116, 40), (96, 152, 48), (136, 186, 62), (178, 214, 94),
               (216, 236, 146)],
    'roast':  [(34, 16, 14), (58, 28, 20), (88, 44, 28), (120, 64, 36), (154, 90, 48), (186, 122, 68),
               (214, 158, 98), (236, 196, 140)],
    'redtea': [(18, 8, 10), (36, 14, 14), (58, 22, 18), (84, 34, 22), (114, 50, 28), (148, 74, 34)],
    'tip':    [(120, 70, 24), (170, 112, 36), (214, 160, 60), (240, 204, 110), (252, 234, 170)],
    'oolong': [(12, 30, 30), (20, 50, 42), (34, 74, 52), (54, 100, 60), (84, 130, 70), (124, 162, 86),
               (172, 196, 118)],
    'brick':  [(30, 16, 14), (52, 28, 20), (78, 44, 28), (104, 62, 36), (132, 84, 48), (160, 110, 64),
               (188, 140, 86)],
    'osman':  [(110, 40, 12), (168, 72, 18), (216, 112, 28), (242, 154, 46), (252, 196, 90), (255, 230, 158)],
    'goji':   [(70, 10, 18), (118, 20, 22), (168, 34, 26), (210, 62, 34), (238, 104, 52), (252, 160, 98),
               (255, 214, 170)],
    'honey':  [(74, 30, 10), (120, 56, 14), (172, 92, 18), (214, 134, 28), (240, 178, 52), (252, 216, 104),
               (255, 244, 190)],
    'comb':   [(118, 82, 34), (166, 124, 54), (206, 168, 84), (232, 206, 126), (248, 234, 176)],
    'mint':   [(8, 36, 34), (14, 60, 48), (24, 90, 62), (40, 124, 74), (70, 158, 84), (116, 192, 104),
               (172, 222, 140)],
    'basil':  [(12, 34, 20), (22, 58, 26), (36, 88, 32), (58, 120, 38), (92, 154, 46), (140, 188, 68)],
    'ghost':  [(70, 76, 98), (104, 110, 132), (146, 150, 170), (186, 188, 204), (218, 220, 230), (244, 244, 248)],
    'lcap':   [(96, 38, 18), (156, 70, 24), (210, 118, 36), (244, 170, 62), (255, 216, 120), (255, 246, 200)],
    'twig':   [(40, 26, 24), (66, 44, 34), (96, 66, 46), (128, 92, 62), (160, 122, 84)],
    'jasm':   [(110, 112, 128), (156, 158, 170), (204, 204, 210), (234, 232, 230), (252, 250, 244)],
}


def register():
    for r, cols in BOOK_RAMPS.items():
        pixel.RAMPS[r] = cols
        for i, c in enumerate(cols):
            pixel.PAL[f'{r}{i}'] = c
            pixel.LOOKUP.setdefault(c, (r, i))


register()


def R(name):
    return np.array(pixel.RAMPS[name], np.uint8)


def C(name, i):
    cols = pixel.RAMPS[name]
    return cols[max(0, min(len(cols) - 1, int(i)))]


LIGHT = np.array([-0.55, -0.68, 0.72])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47


# --------------------------------------------------------------------------------------- canvas
def canvas(w, h):
    return np.zeros((h, w, 4), np.uint8)


def put(a, mask, rgb):
    """Write rgb (tuple or HxWx3 array) where mask is set."""
    if isinstance(rgb, tuple) or (isinstance(rgb, np.ndarray) and rgb.ndim == 1):
        a[mask, :3] = rgb[:3]
    else:
        a[mask, :3] = rgb[mask]
    a[mask, 3] = 255


def alpha(a):
    return a[..., 3] > 0


def paste(dst, src, x, y):
    """Opaque-over paste of an RGBA array (clipped)."""
    h, w = src.shape[:2]
    H, W = dst.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    m = s[..., 3] > 0
    d[m] = s[m]


def save(a, path, scale=1):
    im = Image.fromarray(a, 'RGBA')
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    im.save(path, optimize=True)


def grid(w, h):
    yy, xx = np.mgrid[0:h, 0:w]
    return xx + 0.5, yy + 0.5


# --------------------------------------------------------------------------------------- noise
def vnoise(w, h, cell, rng, oct=1, gain=0.5):
    """Smooth value noise in [-1, 1] (bicubic-ish fade), `oct` octaves."""
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    c = float(cell)
    for _ in range(oct):
        gw, gh = int(w / c) + 3, int(h / c) + 3
        g = np.array([[rng.uniform(-1, 1) for _ in range(gw)] for _ in range(gh)])
        xs = np.arange(w) / c + rng.uniform(0, 1)
        ys = np.arange(h) / c + rng.uniform(0, 1)
        xi, yi = xs.astype(int), ys.astype(int)
        xf, yf = xs - xi, ys - yi
        xf = xf * xf * (3 - 2 * xf)
        yf = yf * yf * (3 - 2 * yf)
        a = g[yi][:, xi]
        b = g[yi][:, xi + 1]
        cc = g[yi + 1][:, xi]
        d = g[yi + 1][:, xi + 1]
        top = a + (b - a) * xf[None, :]
        bot = cc + (d - cc) * xf[None, :]
        out += amp * (top + (bot - top) * yf[:, None])
        tot += amp
        amp *= gain
        c = max(1.0, c / 2)
    return out / tot


def quant(v, ramp, lo=0, hi=None, dither=0.0, ox=0, oy=0):
    """Map v in [0,1] to ramp colours lo..hi (inclusive). dither > 0 adds ordered dither on the steps."""
    cols = R(ramp)
    hi = len(cols) - 1 if hi is None else hi
    h, w = v.shape
    vv = v
    if dither:
        yy, xx = np.mgrid[0:h, 0:w]
        vv = v + BAYER4[(yy + oy) % 4, (xx + ox) % 4] * dither / max(1, hi - lo)
    idx = np.clip(np.floor(lo + vv * (hi - lo + 1)), lo, hi).astype(int)
    return cols[idx], idx


# --------------------------------------------------------------------------------------- shapes
def dist_in(mask):
    return SH.distance(mask)


def dome(mask, R_=None, profile='round'):
    return SH.height(mask, R_, profile)


def normals(hf):
    gy, gx = np.gradient(hf)
    n = np.dstack([-gx, -gy, np.ones_like(hf)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n


def lit(hf, light=LIGHT, amb=0.18, kd=0.95, spec_pow=0, n=None):
    n = normals(hf) if n is None else n
    d = np.clip(n @ light, 0, 1)
    v = amb + kd * d
    if spec_pow:
        hv = light + np.array([0, 0, 1.0])
        hv /= np.linalg.norm(hv)
        s = np.clip(n @ hv, 0, 1) ** spec_pow
        return v, s
    return v


def poly(w, h, pts):
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in pts], fill=255)
    return np.array(im) > 0


def ellipse(w, h, cx, cy, rx, ry, rot=0.0):
    X, Y = grid(w, h)
    dx, dy = X - cx, Y - cy
    c, s = math.cos(rot), math.sin(rot)
    u = (dx * c + dy * s) / max(rx, 0.3)
    v = (-dx * s + dy * c) / max(ry, 0.3)
    return u * u + v * v <= 1.0


def bez(p0, p1, p2, p3=None, n=64):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2 = np.array(p0, float), np.array(p1, float), np.array(p2, float)
    if p3 is None:
        return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
    p3 = np.array(p3, float)
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3


def resample(pts, step=0.5):
    """Resample a polyline to roughly even spacing."""
    pts = np.asarray(pts, float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    L = np.concatenate([[0], np.cumsum(seg)])
    n = max(2, int(L[-1] / step) + 1)
    s = np.linspace(0, L[-1], n)
    x = np.interp(s, L, pts[:, 0])
    y = np.interp(s, L, pts[:, 1])
    return np.stack([x, y], 1)


def tube(w, h, pts, r0, r1=None, rfun=None):
    """A tapered tube along a polyline. Returns (mask, across, along):
    across in [-1,1] (signed position across the tube), along in [0,1]."""
    pts = resample(pts, 0.35)
    r1 = r0 if r1 is None else r1
    n = len(pts)
    t = np.linspace(0, 1, n)
    rad = rfun(t) if rfun is not None else r0 + (r1 - r0) * t
    X, Y = grid(w, h)
    best = np.full((h, w), 1e9)
    across = np.zeros((h, w))
    along = np.zeros((h, w))
    tang = np.gradient(pts, axis=0)
    tang /= np.maximum(1e-6, np.linalg.norm(tang, axis=1, keepdims=True))
    x0, y0 = int(max(0, pts[:, 0].min() - rad.max() - 2)), int(max(0, pts[:, 1].min() - rad.max() - 2))
    x1, y1 = int(min(w, pts[:, 0].max() + rad.max() + 3)), int(min(h, pts[:, 1].max() + rad.max() + 3))
    if x0 >= x1 or y0 >= y1:
        return np.zeros((h, w), bool), across, along
    Xs, Ys = X[y0:y1, x0:x1], Y[y0:y1, x0:x1]
    sb = best[y0:y1, x0:x1]
    sa = across[y0:y1, x0:x1]
    sl = along[y0:y1, x0:x1]
    for i in range(n):
        dx, dy = Xs - pts[i, 0], Ys - pts[i, 1]
        d = np.hypot(dx, dy) / max(rad[i], 0.35)
        m = d < sb
        sb[m] = d[m]
        cr = (dx * (-tang[i, 1]) + dy * tang[i, 0]) / max(rad[i], 0.35)
        sa[m] = cr[m]
        sl[m] = t[i]
    mask = best <= 1.0
    return mask, np.clip(across, -1, 1), along


def tube_shade(across, along, mask, light=LIGHT, twist=0.0, tilt=None):
    """Cylinder lighting across a tube: normal tilts with `across`."""
    nz = np.sqrt(np.clip(1 - across ** 2, 0, 1))
    # the across direction is the tube's normal in screen space; use the screen gradient of across
    gy, gx = np.gradient(across)
    gl = np.maximum(1e-6, np.hypot(gx, gy))
    nx, ny = gx / gl * across, gy / gl * across
    v = nx * light[0] + ny * light[1] + nz * light[2]
    return np.where(mask, v, 0)


def stroke(w, h, pts, width=1.0):
    """Thin anti-alias-free polyline mask of a given width (1 = single pixel line)."""
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    pts = [(float(x), float(y)) for x, y in pts]
    if width <= 1.01:
        d.line(pts, fill=255, width=1)
    else:
        d.line(pts, fill=255, width=int(round(width)), joint='curve')
    return np.array(im) > 0


def line_px(a, x0, y0, x1, y1, rgb):
    """Bresenham line straight into an RGBA array."""
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    H, W = a.shape[:2]
    while True:
        if 0 <= x0 < W and 0 <= y0 < H:
            a[y0, x0, :3] = rgb[:3]
            a[y0, x0, 3] = 255
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def polyline_px(a, pts, rgb, gaps=None, rng=None):
    pts = [(int(round(x)), int(round(y))) for x, y in pts]
    for i in range(len(pts) - 1):
        if gaps and rng and rng.random() < gaps:
            continue
        line_px(a, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], rgb)


def edge_of(mask):
    """Pixels of the mask that touch the outside (4-neighbour)."""
    p = np.pad(mask, 1)
    inner = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return mask & ~inner


def edge_dir(mask, dx, dy):
    """Edge pixels whose neighbour at (dx, dy) is outside."""
    h, w = mask.shape
    sh = np.zeros_like(mask)
    ys0, ys1 = max(0, -dy), h - max(0, dy)
    xs0, xs1 = max(0, -dx), w - max(0, dx)
    sh[ys0:ys1, xs0:xs1] = mask[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx]
    return mask & ~sh


def shift(m, dx, dy):
    h, w = m.shape[:2]
    out = np.zeros_like(m)
    ys0, ys1 = max(0, dy), h + min(0, dy)
    xs0, xs1 = max(0, dx), w + min(0, dx)
    out[ys0:ys1, xs0:xs1] = m[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out


def dilate(m, n=1, diag=True):
    out = m.copy()
    for _ in range(n):
        o = out.copy()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) + (((1, 1), (-1, 1), (1, -1), (-1, -1)) if diag else ()):
            o |= shift(out, dx, dy)
        out = o
    return out


def erode(m, n=1):
    return ~dilate(~m, n, diag=False)


def step_rgb(rgb, n):
    hit = pixel.LOOKUP.get(tuple(int(v) for v in rgb[:3]))
    if not hit:
        return tuple(int(v) for v in rgb[:3])
    r, i = hit
    cols = pixel.RAMPS[r]
    return cols[max(0, min(len(cols) - 1, i + n))]


def shift_ramp(a, mask, n):
    """Step every pixel under mask n places along its own ramp."""
    ys, xs = np.nonzero(mask & alpha(a))
    cache = {}
    for y, x in zip(ys, xs):
        k = tuple(int(v) for v in a[y, x, :3])
        if k not in cache:
            cache[k] = step_rgb(k, n)
        a[y, x, :3] = cache[k]


def inner_outline(a, mask, dark=2, lit=0, light=(-1, -1)):
    """Darken the boundary of a part (its own ramp, `dark` steps) except where it faces the light,
    where it is stepped `lit` (negative = lighter rim)."""
    e = edge_of(mask)
    lit_side = (edge_dir(mask, light[0], 0) | edge_dir(mask, 0, light[1])) & e
    shift_ramp(a, e & ~lit_side, -dark)
    if lit:
        shift_ramp(a, lit_side, -lit)


def finish(a, steps=2, lit_steps=1, speck=1):
    a = AP.despeckle(a, speck) if speck else a
    return AP.selout(a, steps, lit_steps)


def cast_shadow(a, dx=2, dy=2, ramp='parch', idx=3, mask_into=None):
    """A flat drop shadow under the sprite (returned as its own RGBA layer)."""
    m = shift(alpha(a), dx, dy) & ~alpha(a)
    out = np.zeros_like(a)
    put(out, m, C(ramp, idx))
    return out


def dark_wash(a, mask, n=1, pattern=None):
    """Shadow onto painted paper: step down the ramp (dithered half tone if pattern='half')."""
    if pattern == 'half':
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        mask = mask & ((xx + yy) % 2 == 0)
    shift_ramp(a, mask, -n)


def rng_of(*keys):
    s = 0
    for k in keys:
        for ch in str(k):
            s = (s * 131 + ord(ch)) % 2147483647
    return random.Random(s)
