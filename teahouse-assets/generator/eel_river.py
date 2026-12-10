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
    'ermoss':  [(18, 36, 30), (26, 54, 34), (38, 76, 38), (58, 102, 40), (90, 130, 46), (132, 160, 60),
                (180, 192, 92), (214, 218, 132)],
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
            streak = wet_h + (3 if h2(seed, x // 2) > 0.7 else 0) + (2 if h2(seed + 1, x // 3) > 0.6 else 0)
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
        base = 2.0 + 3.0 * float(lam[yc, xc]) if m[yc, xc] else 3.0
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
