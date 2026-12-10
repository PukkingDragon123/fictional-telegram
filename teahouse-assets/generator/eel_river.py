"""(docstring written at the end)"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

import pixel
import ash_palette as AP

W, H = 640, 360
TW = 1280
N = 32                    # every animated plane loops in N frames
FPS = 16
SPEED = 10.0              # camera pan, px per second at rate 1
SUN = (96, -30)           # the sun, up and to the left, just off the top of the screen
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'eel_river', 'scene')
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

# ---------------------------------------------------------------- palette
# Ramps run dark -> light and hue-shift: shadows lean blue-violet, lights lean warm.
RAMPS = {
    'ersky':   [(58, 112, 176), (78, 140, 202), (108, 170, 222), (146, 198, 236), (186, 222, 242), (222, 238, 244),
                (244, 246, 236)],
    'ercloud': [(140, 160, 196), (182, 198, 224), (220, 230, 242), (246, 248, 246)],
    'ermtn':   [(58, 72, 112), (72, 90, 132), (92, 112, 152), (118, 140, 176), (150, 170, 200), (184, 202, 224),
                (214, 226, 238)],
    'erridge': [(30, 56, 72), (40, 72, 84), (54, 90, 98), (72, 112, 114), (98, 136, 134), (130, 164, 158)],
    'erstone': [(22, 22, 34), (34, 34, 48), (50, 50, 64), (70, 68, 82), (94, 90, 102), (122, 116, 124),
                (152, 144, 146), (184, 174, 168), (214, 204, 190), (238, 230, 212)],
    'erslate': [(18, 24, 34), (28, 36, 50), (40, 52, 66), (56, 70, 84), (76, 92, 104), (100, 116, 126),
                (128, 142, 148), (160, 172, 172), (192, 200, 194), (222, 226, 214)],
    'erwet':   [(14, 18, 28), (20, 28, 40), (28, 40, 52), (40, 54, 66), (56, 72, 82), (78, 96, 104), (106, 126, 130)],
    'ermoss':  [(16, 34, 30), (24, 50, 34), (34, 70, 38), (50, 92, 42), (76, 116, 46), (110, 142, 56),
                (150, 170, 78), (190, 198, 108)],
    'erleaf':  [(12, 30, 32), (18, 48, 40), (28, 70, 46), (42, 96, 52), (68, 126, 58), (106, 158, 70),
                (154, 190, 96), (200, 220, 130)],
    'erpine':  [(10, 24, 30), (16, 38, 38), (24, 56, 46), (38, 78, 54), (58, 102, 62), (88, 130, 74),
                (128, 160, 92)],
    'erbark':  [(28, 18, 26), (44, 28, 32), (66, 40, 40), (92, 58, 50), (120, 80, 62), (152, 106, 80),
                (186, 140, 104), (214, 176, 136)],
    'ermaple': [(66, 14, 32), (104, 22, 36), (148, 36, 40), (192, 58, 44), (226, 96, 54), (246, 144, 78),
                (252, 196, 118)],
    'erwater': [(8, 26, 38), (10, 40, 50), (12, 56, 62), (16, 74, 74), (22, 94, 86), (32, 118, 100),
                (52, 144, 118), (86, 174, 142), (134, 204, 172), (184, 230, 206)],
    'erfoam':  [(96, 150, 160), (142, 192, 196), (190, 226, 224), (228, 246, 240), (252, 255, 250)],
    'ershrine': [(34, 36, 40), (54, 56, 56), (78, 80, 76), (106, 108, 96), (136, 138, 120), (168, 168, 146),
                 (200, 198, 176), (226, 224, 204)],
    'errope':  [(64, 46, 24), (102, 78, 36), (142, 112, 56), (184, 152, 86), (218, 194, 126), (242, 228, 174)],
    'erpaper': [(136, 140, 156), (184, 188, 200), (224, 226, 230), (250, 250, 246)],
    'erbead':  [(54, 12, 22), (100, 22, 30), (156, 40, 40), (208, 80, 58), (240, 140, 100)],
    'eramber': [(84, 40, 20), (140, 74, 28), (196, 122, 44), (236, 176, 76), (252, 226, 150)],
    'erjade':  [(16, 52, 50), (26, 84, 70), (44, 122, 92), (82, 164, 116), (142, 204, 156)],
    'ersoil':  [(26, 20, 24), (40, 30, 32), (58, 44, 42), (80, 62, 54), (106, 84, 68), (136, 110, 86),
                (168, 140, 108)],
    'erpink':  [(120, 40, 76), (176, 70, 108), (226, 120, 150), (248, 178, 196), (252, 226, 232)],
    'eryellow': [(150, 96, 20), (210, 150, 36), (244, 204, 70), (252, 238, 150)],
    'erviolet': [(56, 40, 96), (90, 66, 146), (130, 104, 196), (180, 160, 232)],
    'erwhite': [(150, 156, 170), (200, 204, 212), (236, 238, 238), (255, 255, 252)],
    'erdfly':  [(16, 40, 80), (24, 74, 140), (40, 124, 196), (92, 186, 232), (180, 232, 250)],
    'ermist':  [(150, 176, 186), (178, 200, 206), (204, 222, 224), (226, 238, 236), (244, 250, 246)],
    'erlight': [(255, 236, 190), (255, 246, 214), (255, 252, 236)],
}
for _r, _cols in RAMPS.items():
    pixel.RAMPS[_r] = _cols
    for _i, _c in enumerate(_cols):
        pixel.PAL[f'{_r}{_i}'] = _c
        pixel.LOOKUP[_c] = (_r, _i)


def R(name):
    return np.array(RAMPS[name], np.uint8)


def C(name, i):
    r = RAMPS[name]
    return r[int(max(0, min(len(r) - 1, i)))]


LIGHT = np.array([-0.56, -0.66, 0.50])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


# ---------------------------------------------------------------- small helpers
def h2(*a):
    """A stable hash of ints/floats to 0..1."""
    v = 0.0
    for i, x in enumerate(a):
        v += math.sin(x * (12.9898 + 7.13 * i) + 78.233 * (i + 1)) * 43758.5453
    return v - math.floor(v)


def hgrid(x, y, s=0.0):
    """Hash per integer pixel (numpy arrays) to 0..1."""
    v = np.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453
    return v - np.floor(v)


def vnoise(x, y, s=0.0):
    from grove import noise
    return noise(x, y, s)


def tnoise(x, y, sx, sy, seed):
    """Value noise that tiles across TW."""
    x = np.asarray(x, np.float64)
    w = (x % TW) / TW
    v = np.asarray(y, np.float64) / sy
    return vnoise(x / sx, v, seed) * (1 - w) + vnoise((x - TW) / sx, v, seed) * w


def blank(h, w):
    return np.zeros((h, w, 4), np.uint8)


def put(a, x, y, c, alpha=255):
    x, y = int(x), int(y)
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        a[y, x, :3] = c
        a[y, x, 3] = alpha


def putw(a, x, y, c, alpha=255):
    """put, wrapping x across the tile."""
    x, y = int(x) % a.shape[1], int(y)
    if 0 <= y < a.shape[0]:
        a[y, x, :3] = c
        a[y, x, 3] = alpha


def paste(dst, src, x, y, wrap=True, under=False):
    """Alpha-over src (RGBA, hard alpha) onto dst at (x, y); wraps across dst's width (the tile)."""
    h, w = src.shape[:2]
    x, y = int(round(x)), int(round(y))
    ys0, ys1 = max(0, y), min(dst.shape[0], y + h)
    if ys0 >= ys1:
        return
    TWd = dst.shape[1]
    for k in ((0, -TWd, TWd) if wrap else (0,)):
        x0 = x + k
        xs0, xs1 = max(0, x0), min(TWd, x0 + w)
        if xs0 >= xs1:
            continue
        blk = src[ys0 - y:ys1 - y, xs0 - x0:xs1 - x0]
        d = dst[ys0:ys1, xs0:xs1]
        m = blk[..., 3] > 0
        if under:
            m &= d[..., 3] == 0
        if (blk[..., 3][m] < 255).any():
            al = blk[..., 3:4].astype(np.float32) / 255.0
            mix = (d[..., :3] * (1 - al) + blk[..., :3] * al + 0.5).astype(np.uint8)
            d[..., :3][m] = np.where(d[..., 3:4][m] > 0, mix[m], blk[..., :3][m])
            d[..., 3][m] = np.maximum(d[..., 3][m], blk[..., 3][m])
        else:
            d[m] = blk[m]


def line(a, x0, y0, x1, y1, c, wrap=False):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n):
        t = i / max(1, n - 1)
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        (putw if wrap else put)(a, round(x), round(y), c)


def spline(pts, n=None):
    """Catmull-Rom through pts -> dense (x, y) list."""
    pts = [np.array(p, float) for p in pts]
    pts = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        seg = n or max(2, int(np.linalg.norm(p2 - p1) * 2))
        for k in range(seg):
            t = k / seg
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-2])
    return np.array(out)


def outline(a, steps=2, lit_steps=1):
    return AP.selout(a, steps=steps, lit_steps=lit_steps)


def clean(a, passes=1):
    return AP.despeckle(a, passes)


def quant_pal(rgb, pal, dither=0.0, yy=None, xx=None):
    """Nearest colour of pal (K, 3) for each pixel of rgb (..., 3) float; optional ordered dither."""
    pal = np.asarray(pal, np.float32)
    if dither and yy is not None:
        rgb = rgb + (BAYER[yy % 4, xx % 4] - 0.5)[..., None] * dither
    flat = rgb.reshape(-1, 3).astype(np.float32)
    out = np.empty(flat.shape[0], np.int32)
    for s in range(0, flat.shape[0], 200000):
        d = ((flat[s:s + 200000, None, :] - pal[None]) ** 2).sum(-1)
        out[s:s + 200000] = d.argmin(-1)
    return pal[out].reshape(rgb.shape).astype(np.uint8)


def pal_of(*names, lo=0, hi=99):
    cols = []
    for n in names:
        r = RAMPS[n]
        cols += r[lo:min(hi, len(r))]
    return np.array(cols, np.float32)


# ---------------------------------------------------------------- rocks: faceted solids
def facets(lumps, w, h, ox, oy, tilt=0.55):
    """Render a union of faceted lumps (each a convex solid: planes tangent to an ellipsoid) seen
    from a little above. Returns z (-inf outside), normal (h, w, 3), facet id (h, w)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    Z = np.full((h, w), -np.inf)
    NRM = np.zeros((h, w, 3))
    FID = np.full((h, w), -1, np.int32)
    ca, sa = math.cos(tilt), math.sin(tilt)
    fid0 = 0
    for L in lumps:
        rng = np.random.RandomState(L.get('seed', 0))
        cx, cy, cz = L['c']
        rx, ry, rz = L['r']
        k = L.get('n', 18)
        ns = []
        for i in range(k):
            z = 1 - 2 * (i + 0.5) / k
            r = math.sqrt(max(0.0, 1 - z * z))
            phi = i * 2.39996 + rng.uniform(-0.5, 0.5)
            v = np.array([r * math.cos(phi), r * math.sin(phi), z]) + rng.normal(0, 0.18, 3)
            ns.append(v / np.linalg.norm(v))
        for extra in L.get('planes', []):           # extra world-space planes: (normal, d as a fraction of the radius)
            v = np.array(extra[0], float)
            ns.append(v / np.linalg.norm(v))
        planes = []
        nx_ = len(ns) - len(L.get('planes', []))
        for i, n in enumerate(ns):
            d = math.sqrt((rx * n[0]) ** 2 + (ry * n[1]) ** 2 + (rz * n[2]) ** 2)
            if i < nx_:
                d *= 1 - L.get('jit', 0.1) * rng.rand()
            else:
                d *= L['planes'][i - nx_][1]
            nv = np.array([n[0], n[1] * ca + n[2] * sa, -n[1] * sa + n[2] * ca])
            planes.append((nv, d))
        X = xx - (ox + cx) + 0.5
        Y = yy - (oy + cy) + 0.5
        ztop = np.full((h, w), np.inf)
        zbot = np.full((h, w), -np.inf)
        side = np.ones((h, w), bool)
        top_id = np.full((h, w), -1, np.int32)
        for i, (nv, d) in enumerate(planes):
            if nv[2] > 1e-3:
                zt = (d - nv[0] * X - nv[1] * Y) / nv[2]
                m = zt < ztop
                ztop = np.where(m, zt, ztop)
                top_id = np.where(m, i, top_id)
            elif nv[2] < -1e-3:
                zb = (d - nv[0] * X - nv[1] * Y) / nv[2]
                zbot = np.maximum(zbot, zb)
            else:
                side &= nv[0] * X + nv[1] * Y <= d
        inside = (ztop > zbot) & side & np.isfinite(ztop)
        zt = ztop + cz
        upd = inside & (zt > Z)
        Z[upd] = zt[upd]
        nvs = np.array([p[0] for p in planes])
        NRM[upd] = nvs[top_id[upd]]
        FID[upd] = fid0 + top_id[upd]
        fid0 += len(planes)
    return Z, NRM, FID


def rock_sprite(lumps, w, h, ox, oy, ramp='erstone', seed=0, moss=0.5, cracks=3, wet_y=None, wet_h=6,
                lichen=0.5, tilt=0.55, moss_ramp='ermoss', cut_y=None, strata=0.0, dark=0, drips=True,
                light=None):
    """A boulder as pixel art: flat lit planes (one tone per facet, lit top-left), a light rim on the
    ridges that face the sun, cracks (dark line, lit lip), lichen, moss cushions on the faces that look
    up, a dark wet band with glints above the waterline (wet_y: per-column waterline or a number), cut
    at cut_y (per-column, the waterline's front arc). Returns RGBA (h, w) with a selective outline."""
    rng = random.Random(seed)
    Z, NRM, FID = facets(lumps, w, h, ox, oy, tilt)
    m = np.isfinite(Z)
    a = blank(h, w)
    if not m.any():
        return a
    ramp_c = R(ramp)
    nr = len(ramp_c)
    Lv = LIGHT if light is None else light
    lam = np.clip(NRM @ Lv, 0, 1)
    up = np.clip(-NRM[..., 1], 0, 1)
    fill = np.clip(NRM @ np.array([0.62, 0.35, 0.7]), 0, 1)       # cool bounce from the water, lower right
    ys, xs = np.nonzero(m)
    top, bot = ys.min(), ys.max()
    hgt = max(1, bot - top)
    # one tone per facet: from its mean light, darker toward the foot of the rock
    idx = np.zeros((h, w), np.int32)
    lo, hi = 1, nr - 2
    for f in np.unique(FID[m]):
        sel = FID == f
        I = 0.08 + 0.7 * lam[sel].mean() + 0.18 * up[sel].mean() + 0.16 * fill[sel].mean()
        cyf = (np.nonzero(sel)[0].mean() - top) / hgt
        I -= 0.16 * max(0.0, cyf - 0.55) / 0.45
        idx[sel] = int(round(lo + np.clip(I, 0, 1) * (hi - lo))) - dark
    idx = np.clip(idx, 0, nr - 1)
    # ridges: the lit facet's edge against a darker facet below/right of it catches the light
    for dy, dx in ((1, 0), (0, 1), (1, 1)):
        nb = np.roll(np.roll(idx, -dy, 0), -dx, 1)
        nf = np.roll(np.roll(FID, -dy, 0), -dx, 1)
        nm = np.roll(np.roll(m, -dy, 0), -dx, 1)
        ridge = m & nm & (nf != FID) & (idx > nb + 1) & (idx >= nr // 2)
        idx[ridge] = np.minimum(idx[ridge] + 1, nr - 1)
    # the sunlit rim along the top-left of the silhouette
    rim = m & (~np.roll(m, 1, 0) | ~np.roll(m, 1, 1)) & (lam > 0.45)
    idx[rim] = np.minimum(idx[rim] + 1, nr - 1)
    # strata: faint bedding lines across big rocks
    if strata:
        for k in range(int(strata)):
            y0 = top + int(hgt * (0.25 + 0.55 * rng.random()))
            ph = rng.uniform(0, 6)
            for x in range(w):
                y = int(round(y0 + 2.2 * math.sin(x * 0.07 + ph) + (x - w / 2) * 0.06))
                if 0 < y < h - 1 and m[y, x] and m[y + 1, x] and rng.random() < 0.85:
                    idx[y, x] = max(0, idx[y, x] - 1)
                    if lam[y + 1, x] > 0.3:
                        idx[y + 1, x] = min(nr - 1, idx[y + 1, x] + 1)
    a[m, :3] = ramp_c[idx[m]]
    a[m, 3] = 255
    # cracks: a wandering dark line, its lower lip catching the light
    for _ in range(cracks):
        for _try in range(20):
            i = rng.randrange(len(ys))
            y, x = ys[i], xs[i]
            if y < top + hgt * 0.7 and lam[y, x] > 0.2:
                break
        ln = rng.randint(5, 16)
        dxr = rng.choice((-1, 1)) * rng.uniform(0.2, 0.9)
        fx, fy = float(x), float(y)
        for s in range(ln):
            X, Y = int(round(fx)), int(round(fy))
            if not (0 <= Y < h - 1 and 0 <= X < w - 1) or not m[Y, X]:
                break
            a[Y, X, :3] = ramp_c[max(0, idx[Y, X] - 3)]
            if m[Y + 1, X + 1] and lam[Y + 1, X + 1] > 0.25 and rng.random() < 0.7:
                a[Y + 1, X + 1, :3] = ramp_c[min(nr - 1, idx[Y + 1, X + 1] + 1)]
            fy += 1.0
            fx += dxr + rng.uniform(-0.6, 0.6)
            if rng.random() < 0.12:
                dxr = -dxr
    # lichen: small pale rosettes on the lit faces
    if lichen:
        for _ in range(int(len(ys) / 140 * lichen)):
            i = rng.randrange(len(ys))
            y, x = ys[i], xs[i]
            if lam[y, x] < 0.5 or up[y, x] < 0.1:
                continue
            c1 = C('ershrine', 6) if rng.random() < 0.6 else C('eryellow', 1)
            c0 = C('ershrine', 4) if c1 == C('ershrine', 6) else C('eramber', 1)
            for ddx, ddy, cc in ((0, 0, c1), (1, 0, c1), (0, 1, c0), (-1, 0, c0) if rng.random() < 0.5 else (0, 0, c1)):
                if 0 <= y + ddy < h and 0 <= x + ddx < w and m[y + ddy, x + ddx]:
                    a[y + ddy, x + ddx, :3] = cc
    # moss cushions on the faces that look up
    if moss > 0:
        mossify(a, m, NRM, lam, seed + 7, moss, moss_ramp, top, hgt, drips=drips)
    # the wet band: darker, glossy, with glints, rising in streaks above the waterline
    if wet_y is not None:
        wy = np.broadcast_to(np.asarray(wet_y, float), (w,)) if np.ndim(wet_y) == 0 else np.asarray(wet_y, float)
        wet = R('erwet')
        for x in range(w):
            if not m[:, x].any():
                continue
            wh = wet_h[x] if np.ndim(wet_h) else wet_h
            streak = wh + (3 if h2(seed, x // 2) > 0.7 else 0) + (2 if h2(seed + 1, x // 3) > 0.6 else 0)
            y0 = int(wy[x] - streak)
            for y in range(max(0, y0), min(h, int(wy[x]) + 1)):
                if m[y, x]:
                    k = int(np.clip(round(idx[y, x] * 0.62) - (1 if y > wy[x] - 3 else 0), 0, len(wet) - 1))
                    a[y, x, :3] = wet[k]
                    if lam[y, x] > 0.55 and h2(seed + 2, x, y) > 0.86 and y < wy[x] - 1:
                        a[y, x, :3] = C('erfoam', 3)
    if cut_y is not None:
        cy = np.broadcast_to(np.asarray(cut_y, float), (w,)) if np.ndim(cut_y) == 0 else np.asarray(cut_y, float)
        yy = np.arange(h)[:, None]
        a[yy > cy[None, :]] = 0
    a = outline(a)
    a = clean(a)
    return a


def mossify(a, m, NRM, lam, seed, amount, ramp, top, hgt, drips=True, zone=None):
    """Moss on the faces that look up, as a pixel artist paints it: overlapping round cushions laid
    back to front, each lit at its top left, dark at its bottom right, standing a little proud of the
    rock's silhouette; a contact shadow under them and a few strands hanging down the steep faces."""
    h, w = m.shape
    rng = random.Random(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    up = -NRM[..., 1]
    if zone is None:
        n = vnoise(xx / 8.0, yy / 5.0, seed) * 0.75 + vnoise(xx / 3.5, yy / 2.5, seed + 1) * 0.25
        zone = m & (up * 1.1 + n * 0.8 - 0.55 > (1 - amount) * 0.95)
        zone = ndi.binary_opening(zone, np.ones((2, 2))) & m
    if not zone.any():
        return
    mr = R(ramp)
    nm = len(mr)
    zy, zx = np.nonzero(zone)
    order = list(range(len(zy)))
    rng.shuffle(order)
    taken = np.zeros((h, w), bool)
    clumps = []
    for i in order:
        y, x = zy[i], zx[i]
        if taken[y, x]:
            continue
        rx = rng.uniform(1.8, 4.2)
        ry = rx * rng.uniform(0.55, 0.8)
        clumps.append((y + rng.uniform(-0.5, 0.5), x + rng.uniform(-0.5, 0.5), rx, ry))
        y0, y1 = max(0, int(y - ry * 0.8)), min(h, int(y + ry * 0.8) + 1)
        x0, x1 = max(0, int(x - rx * 0.8)), min(w, int(x + rx * 0.8) + 1)
        taken[y0:y1, x0:x1] = True
    clumps.sort()
    cover = np.zeros((h, w), bool)
    out_idx = np.zeros((h, w), np.int32)
    for (cy, cx, rx, ry) in clumps:
        y0, y1 = max(0, int(cy - ry - 1)), min(h, int(cy + ry + 2))
        x0, x1 = max(0, int(cx - rx - 1)), min(w, int(cx + rx + 2))
        Y, X = np.mgrid[y0:y1, x0:x1]
        u, v = (X + 0.5 - cx) / rx, (Y + 0.5 - cy) / ry
        e = u * u + v * v <= 1
        if not e.any():
            continue
        yc, xc = int(min(h - 1, max(0, cy))), int(min(w - 1, max(0, cx)))
        base = 1.6 + 2.8 * float(lam[yc, xc]) if m[yc, xc] else 2.6
        d = -(u * 0.6 + v * 0.8)                                  # toward the light
        t = np.where(d > 0.5, base + 2, np.where(d > 0.1, base + 1, np.where(d < -0.55, base - 1.5, base)))
        t = np.where((d < -0.75), base - 2.2, t)
        sel = e
        out_idx[y0:y1, x0:x1][sel] = np.round(t[sel]).astype(int)
        cover[y0:y1, x0:x1] |= sel
    cover &= ndi.binary_dilation(m, np.ones((3, 3)))             # never far off the rock
    # the clump just behind shows a dark seam where the front one overlaps it
    out_idx = np.clip(out_idx, 0, nm - 1)
    # contact shadow on the rock under the moss
    sh = (np.roll(cover, 1, 0) | np.roll(np.roll(cover, 1, 0), 1, 1)) & ~cover & m
    a[sh, :3] = (a[sh, :3].astype(np.int32) * 0.72).astype(np.uint8)
    a[cover, :3] = mr[out_idx[cover]]
    a[cover, 3] = 255
    # sparks of sunlit tips, and spore stalks
    for (cy, cx, rx, ry) in clumps:
        if rng.random() < 0.08:
            X, Y = int(cx - rx * 0.4), int(cy - ry * 0.7)
            if 0 <= X < w and 0 <= Y < h and cover[Y, X]:
                a[Y, X, :3] = mr[nm - 1]
        if rng.random() < 0.035 and cy < top + hgt * 0.5:
            X, Y = int(cx), int(cy - ry)
            ln = rng.randint(2, 4)
            for k in range(1, ln + 1):
                put(a, X, Y - k, C('eramber', 2 if k < ln else 3))
            put(a, X, Y - ln - 1, C('eramber', 1))
    if drips:
        for x in range(w):
            col = np.nonzero(cover[:, x])[0]
            if not len(col) or h2(seed + 5, x) < 0.8:
                continue
            y = col[-1]
            ln = 1 + int(h2(seed + 6, x) * 6)
            for k in range(1, ln + 1):
                if y + k < h and m[y + k, x]:
                    a[y + k, x, :3] = mr[max(0, 2 - k // 3)]


# ---------------------------------------------------------------- quick look
def look(a, path, k=3, bg=(40, 60, 70)):
    im = np.zeros(a.shape[:2] + (3,), np.uint8)
    im[:] = bg
    al = a[..., 3:4] / 255.0
    im = (im * (1 - al) + a[..., :3] * al).astype(np.uint8)
    Image.fromarray(im).resize((im.shape[1] * k, im.shape[0] * k), Image.NEAREST).save(path)


# ---------------------------------------------------------------- the river's layout (river-plane coordinates)
FALLS_X = 652             # the waterfall's centre
FALLS_TOP = 84            # its lip
FALLS_LEDGE = 128         # the shelf the first drop lands on
POOL_BACK = 184           # where it meets the pool
POOL = (440, 872)         # the deep pool's extent along the river
EEL_POOL = (522, 270, 260)          # clear water for the guardian: x, waterline y, width
FISH_JUMP = (1112, 252)             # a gap in the right-hand rapids for a leaping fish
Y0, Y1 = 170, 346                    # rows the flow is solved over
KY = 2.4                             # one screen row of water is KY px of depth (the view looks down at ~25 deg)


def bump(x, a, b, edge):
    """1 inside [a, b], 0 outside, cosine shoulders `edge` wide (x may be an array; no wrap)."""
    x = np.asarray(x, float)
    lo = np.clip((x - (a - edge)) / edge, 0, 1)
    hi = np.clip(((b + edge) - x) / edge, 0, 1)
    s = lambda t: 0.5 - 0.5 * np.cos(np.pi * t)
    return s(lo) * s(hi)


def wbump(x, a, b, edge):
    """bump() on the tile, wrapping."""
    x = np.asarray(x, float) % TW
    return np.maximum.reduce([bump(x + k, a, b, edge) for k in (-TW, 0, TW)])


def far_y(x):
    x = np.asarray(x, float)
    t = 2 * np.pi * x / TW
    y = 196 + 3.2 * np.sin(2 * t + 0.5) + 2.0 * np.sin(5 * t + 1.3) + 1.2 * np.sin(11 * t + 0.2)
    p = bump(x, 500, 800, 70)
    return y * (1 - p) + (POOL_BACK + 3 * np.sin(x * 0.05)) * p


def near_y(x):
    x = np.asarray(x, float)
    t = 2 * np.pi * x / TW
    y = 312 + 4.0 * np.sin(3 * t + 2.0) + 2.0 * np.sin(7 * t + 0.4) + 1.0 * np.sin(13 * t)
    p = bump(x, 470, 850, 60)
    return y * (1 - p) + (337 + 1.5 * np.sin(x * 0.04)) * p


def rapids(x):
    """How much of a rapid the river is at x (0 calm .. 1 white water)."""
    return np.maximum(wbump(x, 960, 1290, 60) * 1.0, wbump(x, 150, 340, 50) * 0.75)


def pool_k(x):
    return bump(np.asarray(x, float) % TW, POOL[0] + 30, POOL[1] - 30, 70)


# rocks standing in the water: x, waterline y, half-width at the waterline, height above it, seed, kind
RIVER_ROCKS = [
    # right-hand rapids (they run on over the tile's seam into the left-hand ones)
    dict(x=1000, y=262, rx=33, h=44, seed=101, kind='boulder', ramp='erstone', moss=0.65),
    dict(x=1058, y=226, rx=21, h=27, seed=102, kind='boulder', ramp='erslate', moss=0.45),
    dict(x=1180, y=284, rx=40, h=54, seed=103, kind='boulder', ramp='erstone', moss=0.75),
    dict(x=1224, y=232, rx=17, h=22, seed=104, kind='boulder', ramp='erslate', moss=0.4),
    dict(x=1128, y=208, rx=13, h=14, seed=105, kind='boulder', ramp='erstone', moss=0.3),
    dict(x=982, y=216, rx=9, h=9, seed=106, kind='pebble', ramp='erslate', moss=0.2),
    dict(x=1086, y=298, rx=11, h=10, seed=107, kind='pebble', ramp='erstone', moss=0.3),
    dict(x=1146, y=240, rx=7, h=6, seed=108, kind='pebble', ramp='erslate', moss=0.0),
    dict(x=40, y=252, rx=29, h=38, seed=109, kind='boulder', ramp='erslate', moss=0.6),
    dict(x=98, y=214, rx=15, h=17, seed=110, kind='boulder', ramp='erstone', moss=0.5),
    dict(x=14, y=294, rx=10, h=9, seed=111, kind='pebble', ramp='erstone', moss=0.2),
    dict(x=82, y=284, rx=8, h=7, seed=112, kind='pebble', ramp='erslate', moss=0.0),
    dict(x=124, y=246, rx=8, h=7, seed=113, kind='pebble', ramp='erstone', moss=0.0),
    # the stepping stones, from the near bank to the far one
    dict(x=330, y=302, rx=14, h=8, seed=121, kind='step', ramp='erstone', moss=0.35),
    dict(x=302, y=286, rx=13, h=8, seed=122, kind='step', ramp='erslate', moss=0.3),
    dict(x=275, y=270, rx=12, h=7, seed=123, kind='step', ramp='erstone', moss=0.4),
    dict(x=247, y=255, rx=12, h=7, seed=124, kind='step', ramp='erstone', moss=0.3),
    dict(x=221, y=240, rx=11, h=6, seed=125, kind='step', ramp='erslate', moss=0.35),
    dict(x=196, y=226, rx=10, h=6, seed=126, kind='step', ramp='erstone', moss=0.3),
    dict(x=172, y=212, rx=10, h=5, seed=127, kind='step', ramp='erstone', moss=0.4),
    dict(x=362, y=236, rx=18, h=20, seed=128, kind='boulder', ramp='erstone', moss=0.55),
    dict(x=146, y=284, rx=20, h=22, seed=129, kind='boulder', ramp='erslate', moss=0.5),
    # the sacred pair at the pool's outflow, joined by the rope
    dict(x=396, y=244, rx=17, h=62, seed=131, kind='tall', ramp='erstone', moss=0.5),
    dict(x=452, y=268, rx=14, h=40, seed=132, kind='tall', ramp='erslate', moss=0.45),
    # round the pool's edges (the middle is left clear for the guardian)
    dict(x=488, y=318, rx=16, h=16, seed=141, kind='boulder', ramp='erstone', moss=0.5),
    dict(x=842, y=224, rx=20, h=24, seed=142, kind='boulder', ramp='erslate', moss=0.6),
    dict(x=820, y=318, rx=12, h=10, seed=143, kind='pebble', ramp='erstone', moss=0.3),
]


def rock_ry(r):
    return r['rx'] * (0.42 if r['kind'] != 'step' else 0.5)


# ---------------------------------------------------------------- the flow: a stream function round the rocks
def solve_flow():
    """Depth-averaged potential flow down the river (right to left), solved on the pixel grid with the
    banks and every rock as walls. Returns dict of fields over rows Y0..Y1: psi (0 far bank .. 1 near
    bank), u/v (screen px per frame), speed, depth, water mask, tau (travel time, frames, wrapped per
    lane to a whole number of loops)."""
    import scipy.sparse as sp
    import scipy.sparse.linalg as spl
    ny = Y1 - Y0
    yy, xx = np.mgrid[Y0:Y1, 0:TW].astype(float)
    fy = far_y(np.arange(TW))[None, :]
    nyl = near_y(np.arange(TW))[None, :]
    water = (yy >= np.floor(fy)) & (yy <= np.ceil(nyl))
    q = np.clip((yy - fy) / (nyl - fy), 0, 1)
    rk = rapids(np.arange(TW))[None, :]
    pk = pool_k(np.arange(TW))[None, :]
    depth = (0.3 + 0.7 * np.sin(np.pi * q) ** 0.7) * (1.0 - 0.45 * rk + 3.2 * pk)
    depth = np.maximum(depth, 0.12)
    rockm = np.zeros_like(water)
    rock_ids = np.full(water.shape, -1)
    for i, r in enumerate(RIVER_ROCKS):
        ry = rock_ry(r)
        for k in (-TW, 0, TW):
            m = ((xx - r['x'] - k) / (r['rx'] + 0.5)) ** 2 + ((yy - r['y']) / (ry + 0.5)) ** 2 <= 1
            rockm |= m
            rock_ids[m] = i
    rockm &= water

    def solve(fixed_rock_vals):
        fixed = ~water | (rockm if fixed_rock_vals is not None else np.zeros_like(rockm))
        val = np.where(yy < fy, 0.0, 1.0)
        if fixed_rock_vals is not None:
            for i, v in fixed_rock_vals.items():
                val[(rock_ids == i) & rockm] = v
        unk = ~fixed
        idx = -np.ones(water.shape, np.int64)
        idx[unk] = np.arange(unk.sum())
        n = unk.sum()
        rows, cols, data = [], [], []
        b = np.zeros(n)
        diag = np.zeros(n)
        ys, xs = np.nonzero(unk)
        me = idx[ys, xs]
        for dy, dx, wgt in ((0, 1, 1.0), (0, -1, 1.0), (1, 0, 1 / KY ** 2), (-1, 0, 1 / KY ** 2)):
            y2 = ys + dy
            x2 = (xs + dx) % TW
            inb = (y2 >= 0) & (y2 < ny)
            y2c = np.clip(y2, 0, ny - 1)
            hf = 0.5 * (depth[ys, xs] + depth[y2c, x2])
            c = wgt / hf
            c = np.where(inb, c, 0.0)
            diag += c
            nb_unk = inb & unk[y2c, x2]
            rows.append(me[nb_unk]); cols.append(idx[y2c[nb_unk], x2[nb_unk]]); data.append(-c[nb_unk])
            nb_fix = inb & ~unk[y2c, x2]
            np.add.at(b, me[nb_fix], c[nb_fix] * val[y2c[nb_fix], x2[nb_fix]])
        rows.append(np.arange(n)); cols.append(np.arange(n)); data.append(diag)
        A = sp.csr_matrix((np.concatenate(data), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
        sol = spl.spsolve(A, b)
        psi = val.copy()
        psi[unk] = sol
        return psi

    psi0 = solve(None)
    vals = {}
    for i, r in enumerate(RIVER_ROCKS):
        yi = int(round(r['y'])) - Y0
        vals[i] = float(psi0[np.clip(yi, 0, ny - 1), int(r['x']) % TW])
    psi = solve(vals)
    # velocities: v = Q/h * rot(grad psi); in screen px per frame
    Q = 300.0
    gx = (np.roll(psi, -1, 1) - np.roll(psi, 1, 1)) * 0.5
    gs = np.gradient(psi, axis=0) / KY
    u = -Q / depth * gs                     # along x (negative: flowing left)
    v = Q / depth * gx / KY                 # down the screen
    wet = water & ~rockm
    u = np.where(wet, u, 0)
    v = np.where(wet, v, 0)
    speed = np.hypot(u, v * KY)
    return dict(psi=psi, u=u, v=v, speed=speed, depth=depth, water=water, rock=rockm, wet=wet, q=q,
                rock_ids=rock_ids, rk=np.broadcast_to(rk, psi.shape), pk=np.broadcast_to(pk, psi.shape),
                yy=yy.astype(int), xx=xx.astype(int))


def travel_time(F, loop=N):
    """Travel time down each streamline, swept column by column from the right edge of the tile, in
    frames. Every streamline's crossing of the tile is then scaled to the same whole number of loops
    (a smooth factor across the river), so whatever rides on it closes over the tile's seam and over
    the loop. Also carries foam: shed by rocks and by white water, it rides down its streamline,
    thinning out."""
    psi, u, wet = F['psi'], F['u'], F['wet']
    ny = psi.shape[0]
    nl = 768
    lv = (np.arange(nl) + 0.5) / nl
    tau_l = np.zeros((TW, nl))
    foam_l = np.zeros((TW, nl))
    acc = np.zeros(nl)
    fo = np.zeros(nl)
    rows = np.arange(ny, dtype=float)
    src_rock = ndi.binary_dilation(F['rock'], np.ones((3, 5))) & F['wet']
    rk = F['rk']
    cols = []
    for x in range(TW):
        mono = np.maximum.accumulate(psi[:, x])
        s_of = np.interp(lv, mono + np.arange(ny) * 1e-9, rows)
        cols.append(np.clip(np.round(s_of).astype(int), 0, ny - 1))
    for sweep in range(2):
        for x in range(TW - 1, -1, -1):
            si = cols[x]
            sp_ = np.abs(u[si, x])
            dt = np.where(wet[si, x], 1.0 / np.maximum(sp_, 0.3), 1.0)
            src = src_rock[si, x] * 1.0 + np.clip(rk[si, x] * (sp_ - 1.5) / 1.2, 0, 1) * 0.5
            fo = np.maximum(fo * np.exp(-dt / 26.0), src)
            if sweep == 0:
                acc = acc + dt
                tau_l[x] = acc
                foam_l[x] = fo
            else:
                foam_l[x] = np.maximum(foam_l[x], fo)
    total = tau_l[0]
    T0 = max(1, round(np.median(total) / loop)) * loop
    tau_l = tau_l * (T0 / total)[None, :]
    pi = np.clip((psi * nl).astype(int), 0, nl - 1)
    xs = np.broadcast_to(np.arange(TW)[None, :], psi.shape)
    F['tau'] = np.where(wet, tau_l[xs, pi], 0)
    F['foam'] = np.where(wet, foam_l[xs, pi], 0)
    F['T0'] = T0
    return F


def ploop_noise(na, nb, ca, cb, seed, octaves=((1.0, 1), (0.45, 2))):
    """Smooth value noise on an (na, nb) grid, periodic along b (cb cells per period), ca cells along a."""
    rng = np.random.RandomState(seed)
    out = np.zeros((na, nb))
    tot = 0
    for amp, mult in octaves:
        ga, gb = ca * mult + 2, cb * mult
        G = rng.rand(ga, gb)
        A = np.arange(na) / na * (ga - 2)
        B = np.arange(nb) / nb * gb
        a0 = np.floor(A).astype(int)
        b0 = np.floor(B).astype(int)
        fa = A - a0
        fb = B - b0
        sa = fa * fa * (3 - 2 * fa)
        sb = fb * fb * (3 - 2 * fb)
        g00 = G[a0][:, b0 % gb]
        g10 = G[a0 + 1][:, b0 % gb]
        g01 = G[a0][:, (b0 + 1) % gb]
        g11 = G[a0 + 1][:, (b0 + 1) % gb]
        v = (g00 * (1 - sa)[:, None] + g10 * sa[:, None]) * (1 - sb)[None, :] + \
            (g01 * (1 - sa)[:, None] + g11 * sa[:, None]) * sb[None, :]
        out += amp * v
        tot += amp
    return out / tot


def lane_tables(lanes, seed=5, loop=N, res=8):
    """For each lane: the current lines that pass along it over one loop of travel time (res slots per
    frame). 0 nothing, 1 a light line, 2 a bright one."""
    rng = random.Random(seed)
    L = loop * res
    lut = np.zeros((lanes, L), np.int16)
    for j in range(lanes):
        if rng.random() < 0.35:
            continue
        p = rng.randrange(L)
        for _ in range(rng.choice((1, 1, 2))):
            ln = rng.randint(int(res * 2.5), int(res * 7.0))
            code = 1 if rng.random() < 0.72 else 2
            for k in range(ln):
                lut[j, (p + k) % L] = code
            p += ln + rng.randint(res * 4, res * 10)
    return lut


def water_base(F):
    """The still colour of the water, as erwater indices: flowing bands that follow the streamlines,
    dark under the far bank, glassy light where it mirrors the bright gorge, deep emerald in the pool,
    light over the shallows by the near bank, pale in the rapids."""
    psi, q, rk, pk = F['psi'], F['q'], F['rk'], F['pk']
    yy, xx = F['yy'], F['xx']
    fy = far_y(np.arange(TW))[None, :]
    ny_ = near_y(np.arange(TW))[None, :]
    dfar = yy - fy
    dnear = ny_ - yy
    band = 0.55 * np.sin(2 * np.pi * (psi * 7.0 + 0.18 * np.sin(xx * 0.012 + psi * 3)))
    v = 4.3 + band
    v += 1.5 * np.exp(-((psi - 0.12) / 0.11) ** 2) * (1 - pk)                 # the glassy far side
    v += 1.3 * np.clip((q - 0.8) / 0.2, 0, 1)                                  # shallows
    v += 1.1 * rk * np.clip(F['speed'] / 4.0, 0, 1)                            # aerated
    v -= 2.2 * pk * np.clip(np.sin(np.pi * q) * 1.4, 0, 1)                     # the deep pool
    v = np.where(dfar < 2.5, 2.0, np.where(dfar < 5, np.minimum(v, 3.0), v))  # shade under the far bank
    return np.clip(np.floor(v + 0.5), 0, 9).astype(np.int32)


def shallows_bed(F, seed=9):
    """Stones on the bed, seen through the shallow water by the near bank: (mask_dark, mask_light)."""
    rng = random.Random(seed)
    yy, xx = F['yy'], F['xx']
    ny_ = near_y(np.arange(TW))
    dk = np.zeros(F['psi'].shape, bool)
    lt = np.zeros_like(dk)
    for _ in range(520):
        x = rng.uniform(0, TW)
        d = rng.uniform(1, 16) ** 1.0
        y = ny_[int(x) % TW] - d
        rx = rng.uniform(1.5, 4.5) * (0.6 + 0.4 * (1 - d / 16))
        ry = rx * 0.5
        y0, y1 = int(y - ry - 1), int(y + ry + 2)
        x0, x1 = int(x - rx - 1), int(x + rx + 2)
        for Y in range(y0, y1):
            for X in range(x0, x1):
                e = ((X + 0.5 - x) / rx) ** 2 + ((Y + 0.5 - y) / ry) ** 2
                if e <= 1 and Y0 <= Y < Y1:
                    xi = X % TW
                    if (Y + 0.5 - y) / ry < -0.3 and (X + 0.5 - x) / rx < 0.3:
                        lt[Y - Y0, xi] = True
                    else:
                        dk[Y - Y0, xi] = True
    return dk & F['wet'], lt & F['wet'] & ~dk


def water_frames(F, seed=11):
    """The river, N frames: still bands, then current lines and patches of foam that ride down the
    streamlines at the water's own speed (so they stream round the rocks), foam gathering on the
    crests of the standing waves in the rapids, lapping lines at the banks, glints. Returns RGBA frames
    over rows Y0..Y1 (tile width)."""
    psi, tau, speed, foam = F['psi'], F['tau'], F['speed'], F['foam']
    wet, rk, pk = F['wet'], F['rk'], F['pk']
    yy, xx = F['yy'], F['xx']
    lanes = 64
    res = 8
    lut = lane_tables(lanes, seed, res=res)
    WR = R('erwater').astype(np.int32)
    FR = R('erfoam')
    base = water_base(F)
    bed_dk, bed_lt = shallows_bed(F)
    base = np.where(bed_dk, np.maximum(base - 1, 2), base)
    base = np.where(bed_lt, np.minimum(base + 1, 8), base)
    lane = np.clip((psi * lanes).astype(int), 0, lanes - 1)
    gpsi = np.abs(np.gradient(psi, axis=0)) + 1e-6
    dist = np.abs(psi - (lane + 0.5) / lanes) / gpsi
    thin = dist < 0.5
    fy = far_y(np.arange(TW))[None, :]
    ny_ = near_y(np.arange(TW))[None, :]
    dfar = yy - fy
    dnear = ny_ - yy
    white = rk * np.clip((speed - 1.9) / 1.4, 0, 1)
    foamk = np.clip(np.maximum(foam * 0.85, white * 0.55), 0, 1) * wet
    # the foam pattern: blobs drawn out along the flow, periodic in travel time
    NA, NB = 480, N * 8
    tex = ploop_noise(NA, NB, 24, 6, seed + 3, octaves=((1.0, 1), (0.5, 2), (0.2, 4)))
    ai = np.clip((psi * NA).astype(int), 0, NA - 1)
    # standing waves: foam gathers on crests fixed in space, in staggered trains across the rapids
    grp = np.clip((psi * 14).astype(int), 0, 13)
    off = np.array([h2(seed, g) for g in range(14)])[grp]
    Sw = 7.0
    crest = np.cos(2 * np.pi * (tau / Sw + off)) * np.clip(white * 1.3, 0, 1)
    trough = wet & (crest < -0.55) & (white > 0.3)
    glint_zone = wet & (((psi > 0.03) & (psi < 0.32) & (pk < 0.5)) | (white > 0.35)) & (dfar > 3)
    frames = []
    for f in range(N):
        idx = base.copy()
        idx = np.where(trough, np.maximum(idx - 1, 1), idx)
        slot = (((tau - f) % N) * res).astype(int) % (N * res)
        code = lut[lane, slot]
        moving = speed > 0.5
        idx = np.where(thin & moving & (code == 1), np.minimum(idx + 1, 9), idx)
        idx = np.where(thin & moving & (code == 2), np.minimum(idx + 2, 9), idx)
        rgb = WR[idx]
        fv = tex[ai, slot]
        thr = 1.0 - foamk * 0.5 - np.clip(crest, 0, 1) * 0.1
        fm = wet & (fv > thr)
        fm = ndi.binary_opening(fm, np.ones((2, 3))) | (wet & (fv > thr + 0.16))
        fm = ndi.binary_closing(fm, np.ones((1, 3))) & wet
        core = fm & (fv > thr + 0.1)
        core = ndi.binary_opening(core, np.ones((1, 2)))
        top = core & ~np.roll(core, 1, 0)
        calm = (white < 0.15)[..., None]
        rgb = np.where(fm[..., None], np.where(calm, FR[1], FR[2]), rgb)
        rgb = np.where(core[..., None], np.where(calm, FR[2], FR[3]), rgb)
        rgb = np.where(top[..., None], np.where(calm, FR[3], FR[4]), rgb)
        under = np.roll(fm, 1, 0) & ~fm & wet
        rgb = np.where(under[..., None], WR[np.maximum(idx - 1, 1)], rgb)
        # lapping lines along the banks
        lap_f = (dfar >= 2.5) & (dfar < 3.5) & (((tau - f) % 8) < 5)
        lap_n = (dnear >= 0) & (dnear < 1.2) & ((((tau - f) * 0.7) % 6) < 3.6)
        rgb = np.where(lap_f[..., None], WR[6], rgb)
        rgb = np.where(lap_n[..., None], FR[3], rgb)
        # glints: short sparks that live a few frames
        gx = xx // 2
        life = np.floor((f + hgrid(gx, yy, seed + 7) * N) / 3)
        gl = glint_zone & (hgrid(gx, yy, life + seed) > 0.985) & ~fm
        rgb = np.where(gl[..., None], FR[4], rgb)
        a = np.zeros(psi.shape + (4,), np.uint8)
        a[..., :3] = rgb
        a[..., 3] = np.where(F['water'], 255, 0)
        frames.append(a)
    return frames


# ---------------------------------------------------------------- plants
def fern(size, seed, ramp='erleaf', spread=1.0, droop=1.0, n=None, dark=0):
    """A fern: fronds arching up and out of a crown and bending over at the tip; each a dark rachis
    with leaflets either side, swept toward the tip and shortening there; back fronds deeper in
    shade, the leaflets' upper sides catching the light."""
    rng = random.Random(seed)
    w = int(size * 3.0) + 10
    h = int(size * 1.3) + 8
    a = blank(h, w)
    bx, by = w / 2, h - 3
    rr = R(ramp)
    nr = len(rr)
    n = n or rng.randint(5, 8)
    fronds = []
    for i in range(n):
        ang = (-1 + 2 * (i + rng.uniform(0.25, 0.75)) / n) * 0.95 * spread
        L = size * rng.uniform(0.8, 1.1) * (1 - 0.15 * abs(ang))
        fronds.append((rng.random(), ang, L))
    fronds.sort()
    lmax = 1.0 + size / 11.0
    for depth, ang, L in fronds:
        tone = int(round(1.5 + depth * 3.0)) - dark
        sgn_out = 1 if ang >= 0 else -1
        th = ang
        x, y = bx, by
        pts = [(x, y, th)]
        steps = int(L)
        for k in range(steps):
            t = k / steps
            th += sgn_out * (1.5 * droop / steps) * max(0.0, t - 0.35) * 2.6
            x += math.sin(th)
            y -= math.cos(th)
            pts.append((x, y, th))
        for k, (x, y, th) in enumerate(pts):
            t = k / max(1, len(pts) - 1)
            if t > 0.12 and k % 2 == 0:
                pl = max(1, int(round(lmax * math.sin(math.pi * min(1.0, 0.15 + t * 0.95)) * (1.05 - 0.4 * t))))
                tx, ty = math.sin(th), -math.cos(th)
                for sd in (-1, 1):
                    nx, ny = -ty * sd, tx * sd
                    upper = ny < 0 or (abs(ny) < 0.3 and nx * sgn_out < 0)
                    for j in range(1, pl + 1):
                        px = x + nx * j + tx * j * 0.55
                        py = y + ny * j + ty * j * 0.55
                        c = tone + (1 if upper else -1) + (1 if (upper and j == pl) else 0)
                        put(a, round(px), round(py), rr[min(nr - 1, max(0, c))])
        for k, (x, y, th) in enumerate(pts[1:]):
            put(a, round(x), round(y), rr[max(0, tone - 1)])
    a = outline(a)
    return clean(a)


def tuft(hgt, seed, ramp='erleaf', n=None, lean=0.0, spread=1.0, tone=3):
    """A grass tuft: curved blades from one base, lighter toward the tips that catch the sun."""
    rng = random.Random(seed)
    w = int(hgt * 2.0) + 6
    a = blank(hgt + 3, w)
    rr = R(ramp)
    n = n or rng.randint(7, 13)
    bx = w / 2
    blades = sorted([(rng.random(), rng.uniform(-0.95, 0.95) * spread + lean) for _ in range(n)])
    for depth, ang in blades:
        L = hgt * rng.uniform(0.5, 1.0) * (1 - 0.3 * abs(ang))
        bend = (0.5 + rng.random()) * (1 if ang >= 0 else -1) * 0.04
        t0 = tone - 1 + int(depth * 2.5)
        x, y, th = bx + rng.uniform(-1.5, 1.5), hgt + 1.0, ang * 0.7
        for k in range(int(L)):
            t = k / L
            c = rr[min(len(rr) - 1, max(0, t0 + (1 if t > 0.5 else 0) + (1 if t > 0.82 else 0)))]
            put(a, round(x), round(y), c)
            th += bend * (1 + 3 * t)
            x += math.sin(th)
            y -= math.cos(th)
    return a


def flowers(a, mask_top, seed, kinds=('daisy', 'pink', 'bell', 'yellow'), n=20, wrap=True):
    """Small flowers on short stems, growing from where mask_top says there is ground: list of (x, y)."""
    rng = random.Random(seed)
    for _ in range(n):
        if not mask_top:
            return
        x, y = rng.choice(mask_top)
        kind = rng.choice(kinds)
        st = rng.randint(2, 5)
        p = putw if wrap else put
        for k in range(st):
            p(a, x, y - k, C('erleaf', 3 if k else 2))
        if rng.random() < 0.5:
            p(a, x - 1, y - st // 2, C('erleaf', 4))
        hy = y - st
        if kind == 'daisy':
            for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                p(a, x + dx, hy + dy, C('erwhite', 3 if dy <= 0 else 1))
            p(a, x, hy, C('eryellow', 2))
        elif kind == 'pink':
            p(a, x, hy, C('erpink', 3)); p(a, x + 1, hy, C('erpink', 2)); p(a, x, hy - 1, C('erpink', 4))
            p(a, x + 1, hy - 1, C('erpink', 3))
        elif kind == 'bell':
            p(a, x, hy, C('erviolet', 2)); p(a, x, hy + 1, C('erviolet', 1)); p(a, x + 1, hy, C('erviolet', 3))
        else:
            p(a, x, hy, C('eryellow', 3)); p(a, x + 1, hy, C('eryellow', 2)); p(a, x, hy - 1, C('eryellow', 3))


# ---------------------------------------------------------------- the rocks in the river
def river_rock(r):
    """One rock standing in the river: its sprite (cut along the front arc of its waterline, wet and dark
    above it, splashed higher on the upstream side) and the sprite's top-left in the tile."""
    rx, h, seed, kind = r['rx'], r['h'], r['seed'], r['kind']
    ryf = rock_ry(r)
    wc = int(rx * 2.8) + 12
    hc = int(h * 1.6 + ryf + 18)
    ox = wc / 2
    by = hc - int(ryf) - 5                     # the waterline's centre row in the sprite
    rng = random.Random(seed)
    if kind == 'step':
        lumps = [dict(c=(0, h * 0.45, 0), r=(rx * 1.12, h * 2.0, rx * 0.8), n=26, seed=seed, jit=0.06,
                      planes=[((0, -1, 0), 0.5)])]
    elif kind == 'tall':
        lumps = [dict(c=(0, -h * 0.25, 0), r=(rx * 1.05, h * 0.78, rx * 0.8), n=28, seed=seed, jit=0.08),
                 dict(c=(rx * 0.22, -h * 0.72, rx * 0.1), r=(rx * 0.72, h * 0.34, rx * 0.6), n=18, seed=seed + 1,
                      jit=0.1)]
    elif kind == 'pebble':
        lumps = [dict(c=(0, h * 0.25, 0), r=(rx * 1.1, h * 1.25, rx * 0.8), n=18, seed=seed, jit=0.08)]
    else:
        lumps = [dict(c=(0, h * 0.12, 0), r=(rx * 1.04, h * 1.12, rx * 0.8), n=36, seed=seed, jit=0.07)]
        if rx > 18:
            lumps.append(dict(c=(rx * rng.uniform(-0.45, 0.45), -h * 0.45, -rx * 0.2),
                              r=(rx * 0.6, h * 0.5, rx * 0.5), n=22, seed=seed + 1, jit=0.1))
    xs = np.arange(wc) + 0.5 - ox
    arc = by + ryf * np.sqrt(np.clip(1 - (xs / rx) ** 2, 0, 1))
    arc = np.where(np.abs(xs) < rx, arc, by)
    wet_h = np.where(xs > 0, 5 + 3 * np.clip(xs / rx, 0, 1), 4).astype(int)
    if kind == 'step':
        wet_h = wet_h - 1
    a = rock_sprite(lumps, wc, hc, ox, by, ramp=r['ramp'], seed=seed, moss=r['moss'], cracks=2 + (rx > 20) * 2,
                    wet_y=arc, wet_h=wet_h, cut_y=arc + 0.5, strata=(1 if kind != 'pebble' else 0), lichen=0.6)
    return a, int(round(r['x'] - ox)), int(round(r['y'] - by))


# ---------------------------------------------------------------- the far bank and the waterfall's cliff
def bank_top(x):
    x = np.asarray(x, float)
    t = 2 * np.pi * x / TW
    return 162 + 5 * np.sin(2 * t + 1.0) + 3 * np.sin(5 * t + 0.3) + 2 * np.sin(11 * t + 2.0) + 1.2 * np.sin(23 * t)


def soil_bank(seed=3):
    """The earth of the far bank between its grassy brow and the water: dark under the overhang, with
    bedding lines and embedded stones."""
    a = blank(H, TW)
    rng = random.Random(seed)
    xs = np.arange(TW)
    top = np.round(bank_top(xs)).astype(int)
    bot = np.round(far_y(xs)).astype(int) + 8
    so = R('ersoil')
    for x in xs:
        for y in range(top[x], min(H, bot[x])):
            d = (y - top[x]) / max(1, bot[x] - top[x])
            k = 4 if d < 0.08 else (3 if d < 0.3 else (2 if d < 0.65 else 1))
            if (y + int(3 * math.sin(x * 0.05))) % 7 == 0 and d > 0.1:
                k -= 1
            a[y, x, :3] = so[max(0, k)]
            a[y, x, 3] = 255
    # stones set in the earth
    for _ in range(140):
        x = rng.uniform(0, TW)
        y = rng.uniform(top[int(x)] + 4, far_y(x) - 1)
        rr = rng.uniform(1.5, 3.5)
        for Y in range(int(y - rr), int(y + rr) + 1):
            for X in range(int(x - rr * 1.4), int(x + rr * 1.4) + 1):
                if ((X - x) / (rr * 1.4)) ** 2 + ((Y - y) / rr) ** 2 <= 1 and 0 <= Y < H:
                    k = 5 if (Y < y - rr * 0.3 and X < x) else (3 if Y > y + rr * 0.3 else 4)
                    putw(a, X, Y, C('erstone', k))
    return a


def falls_cliff():
    """The waterfall's cliff: ledges of bedded rock stacked either side of a notch, the lip the river
    pours over, a shelf it lands on, the dark wet wall behind the lower drop, and shoulders of mossy
    rock either side. Returns (sprite, x0, y0) in the bank plane."""
    x0, y0, wc, hc = 540, 40, 236, 160
    L = []

    def lump(cx, cy, rx, ry, rz, seed, n=28, cz=0.0, top=None, jit=0.08):
        d = dict(c=(cx - x0, cy - y0, cz), r=(rx, ry, rz), n=n, seed=seed, jit=jit)
        if top:
            d['planes'] = [((0, -1, 0), top)]
        L.append(d)
    lump(598, 90, 42, 28, 30, 201, top=0.8)
    lump(578, 122, 30, 22, 28, 202, top=0.85)
    lump(604, 62, 26, 18, 22, 203, top=0.85, cz=-8)
    lump(712, 86, 44, 30, 30, 204, top=0.8)
    lump(734, 120, 30, 24, 28, 205, top=0.85)
    lump(700, 58, 28, 18, 22, 206, top=0.85, cz=-8)
    lump(652, 96, 30, 11, 26, 207, top=0.62, cz=-4)
    lump(652, 136, 50, 9, 30, 208, top=0.55, cz=2)
    lump(652, 162, 52, 26, 20, 209, cz=-14)
    lump(596, 166, 30, 24, 28, 210, top=0.85)
    lump(710, 164, 34, 26, 30, 211, top=0.85)
    lump(624, 186, 18, 9, 16, 212, cz=6)
    lump(688, 186, 20, 9, 16, 213, cz=6)
    lump(566, 146, 22, 16, 22, 214)
    lump(742, 146, 22, 16, 22, 215)
    wet_y = np.full(wc, POOL_BACK - y0 + 2.0)
    a = rock_sprite(L, wc, hc, 0, 0, ramp='erslate', seed=220, moss=0.62, cracks=10, wet_y=wet_y, wet_h=8,
                    strata=4, lichen=0.5)
    # behind the falling water the rock is soaked: darker, glossy
    yy, xx = np.mgrid[0:hc, 0:wc]
    wetz = (np.abs(xx + x0 - FALLS_X) < 40 + (yy + y0 - 84) * 0.25) & (yy + y0 > 80) & (a[..., 3] > 0)
    ramp = R('erslate')
    wr = R('erwet')
    lut = {tuple(c): i for i, c in enumerate(RAMPS['erslate'])}
    for y, x in zip(*np.nonzero(wetz)):
        k = lut.get(tuple(int(v) for v in a[y, x, :3]))
        if k is not None:
            a[y, x, :3] = wr[int(np.clip(round(k * 0.6), 0, len(wr) - 1))]
    return a, x0, y0


def bank_plane(seed=31):
    """The far bank (behind the water): earth, a row of boulders at the waterline, stones up the slope,
    the waterfall's cliff, ferns, grass and flowers along the brow, roots hanging to the water."""
    rng = random.Random(seed)
    a = soil_bank(seed)
    xs = np.arange(TW)
    # rocks up the slope and along the waterline
    placed = []
    x = 0.0
    while x < TW:
        rx = rng.uniform(7, 20)
        if 548 < x < 760:
            x += rx
            continue
        h = rx * rng.uniform(0.7, 1.2)
        wl = far_y(x) + rng.uniform(1, 4)
        placed.append((wl, x, rx, h))
        if rng.random() < 0.45:
            r2 = rng.uniform(5, 11)
            placed.append((bank_top(x) + rng.uniform(6, 16), x + rng.uniform(-6, 6), r2, r2 * 0.9))
        x += rx * rng.uniform(1.3, 2.4)
    placed.sort()
    for i, (wl, x, rx, h) in enumerate(placed):
        rr = dict(x=x, y=wl, rx=rx, h=h, seed=400 + i, kind='boulder' if rx > 9 else 'pebble',
                  ramp=rng.choice(('erstone', 'erslate')), moss=rng.uniform(0.4, 0.75))
        spr, sx, sy = river_rock(rr)
        paste(a, spr, sx, sy)
    cl, cx, cy = falls_cliff()
    paste(a, cl, cx, cy)
    return a
