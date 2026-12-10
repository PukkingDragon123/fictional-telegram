"""The view through the windows, remade: the same layers, size and parallax as outside.py
(1280 x 360, each tiling every 1280 px), drawn bolder, clearer and by hand. Summer only.

    00_sky            a clean banded summer sky (ordered dither only where two bands meet) and a few
                      hand-drawn wisps of cirrus
    01_clouds         cumulus built of lit puffs: a sunlit cap, a shaded belly, a flat base, a crisp
                      line wherever one puff lies over another
    02_mountains      three ranges rendered from height fields: pale snowy peaks far off, with ridges,
                      gullies and snow catching the light; a bluer middle range; green foothills with
                      fields, hedges and woods; cloud shadows lying across them
    03_lake           (12 frames) a mirror of the sky and mountains, broken by ripples into clean
                      bands, hand-placed ripple strokes drifting toward the shore, glints
    04_lake_life      (96 frames) koi and carp gliding, a fish jumping, mandarin ducks with their wakes
    04_birds          (144 frames) swallows wheeling, small birds crossing, a line of egrets
    05_hills_trees    wooded points and islets along the near bank: crowns of hand-drawn far trees,
                      grassy banks, shore stones, reeds and their reflections
    06_garden_trees   (16 frames) the garden: oaks, a zelkova, a black pine, a weeping willow,
                      birches and hinoki cypresses built leaf cluster by leaf cluster
                      (remake_outside_trees), a hazed back row, hydrangea and green shrubs, the lawn
                      of hand-drawn tufts with wildflower drifts, the lake edge with stones and reeds,
                      butterflies and dragonflies
    07_flowers_close  (8 frames) the bed under the window: hand-drawn grass tufts, ferns, rosettes,
                      daisies, bellflowers, cosmos, lavender, buttercups and pampas, swaying
    08_wind           (24 frames) dandelion seeds and gusts

Everything is from pixel.RAMPS; every object gets ash_palette.selout and despeckle.

    python3 remake_outside.py            # layers -> remake/layers/outside/, remake/parts/outside.json,
                                         # comparisons -> remake/preview/outside/
"""
import json
import math
import os
import random
import sys

import numba
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixel import PAL, Canvas  # noqa: E402
import ash_palette as AP  # noqa: E402
import remake_outside_art as A  # noqa: E402
import remake_outside_trees as T  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(ROOT, 'remake')
W, H = 1280, 360
HORIZON = 150
GROUND = 190
BED = 214
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def rgb(name):
    return np.array(PAL[name], np.uint8)


def ramp_arr(names):
    return np.array([PAL[c] for c in names], np.uint8)


def empty(h=H, w=W):
    return np.zeros((h, w, 4), np.uint8)


# ---------------------------------------------------------------- tileable noise
def vnoise(x, y, period, seed):
    """Smooth value noise at float coords (x wraps every `period` lattice cells)."""
    rs = np.random.RandomState(seed)
    ny = int(np.max(y)) + 3 if np.size(y) else 3
    lat = rs.rand(int(period), max(ny, 3))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    x0, x1 = xi % period, (xi + 1) % period
    yi = np.clip(yi, 0, lat.shape[1] - 2)
    a, b = lat[x0, yi], lat[x1, yi]
    c, d = lat[x0, yi + 1], lat[x1, yi + 1]
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def fbm(xx, yy, cells, seed, octaves=4, gain=0.5, ridged=False):
    """fBm over pixel coords; `cells` lattice cells across the 1280 px tile at the first octave."""
    out = np.zeros(np.shape(xx), float)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = cells * (2 ** o)
        n = vnoise(xx * c / W, yy * c / W, c, seed + o * 17)
        if ridged:
            n = (1 - np.abs(2 * n - 1)) ** 2
        out += amp * n
        tot += amp
        amp *= gain
    return out / tot


# ---------------------------------------------------------------- 00 sky
SKY_BANDS = [('sky0', 0), ('sky1', 40), ('sky2', 84), ('sky3', 118), ('sky4', 142)]


def sky():
    """Flat bands of the sky ramp, handed over to each other with a short ordered dither."""
    a = empty()
    a[..., 3] = 255
    yy, xx = np.mgrid[0:H, 0:W]
    v = np.zeros(H)
    for y in range(H):
        k = 0
        for i, (_, y0) in enumerate(SKY_BANDS):
            if y >= y0:
                k = i
        v[y] = k
        if k + 1 < len(SKY_BANDS):                      # the last few rows before the next band
            y1 = SKY_BANDS[k + 1][1]
            span = 10 if k < 2 else 8
            if y > y1 - span:
                v[y] = k + (y - (y1 - span)) / span
    lo = np.floor(v).astype(int)
    fr = v - lo
    k = lo[:, None] + (fr[:, None] > BAYER[yy % 4, xx % 4] + 1 / 32)
    k = np.clip(k, 0, 4)
    a[..., :3] = ramp_arr([c for c, _ in SKY_BANDS])[k]
    # cirrus: a few long, thin wisps drawn by hand as tapered strokes, a brighter core in the middle
    wisps = [(60, 46, 120, 0.06, 2), (300, 30, 90, -0.04, 1), (420, 70, 150, 0.03, 2), (690, 38, 70, 0.0, 1),
             (820, 58, 130, -0.05, 2), (1010, 26, 100, 0.04, 1), (1130, 80, 110, 0.02, 2), (560, 96, 60, 0.0, 1)]
    for (x0, y0, ln, tilt, th) in wisps:
        for i in range(ln):
            t = i / (ln - 1)
            w_ = math.sin(math.pi * t) ** 0.7
            y = y0 + tilt * i + 1.5 * math.sin(t * 5.0 + x0)
            band = int(v[int(y)])
            core = min(4, band + 2) if w_ > 0.6 and th > 1 else min(4, band + 1)
            X = (x0 + i) % W
            if w_ > 0.15 and (i * 7 + x0) % 11 != 0:
                a[int(y), X, :3] = PAL['sky%d' % min(4, band + 1)]
            if w_ > 0.45:
                a[int(y) + 1, X, :3] = PAL['sky%d' % core]
            if w_ > 0.75 and th > 1:
                a[int(y) + 2, X, :3] = PAL['sky%d' % min(4, band + 1)]
    return a


# ---------------------------------------------------------------- 01 clouds
CLOUD_RAMP = ('haze2', 'cloud1', 'cloud2', 'cloud3')


def _cumulus(a, rng, cx, base, width, height, seed):
    """A cumulus as one mass: a union of puffs whose heights merge into one lumpy dome, lit from
    the upper left and cut into a few clean tones - a sunlit cap, a grey shaded side, a flat base
    in shade - with a shadow crescent where a high puff swells over a lower one."""
    puffs = []
    n = max(5, int(width / 13))
    for i in range(n):
        t = i / (n - 1)
        hump = math.sin(math.pi * (0.06 + 0.88 * t)) ** 0.8
        r = 6 + hump * height * rng.uniform(0.42, 0.58)
        puffs.append((cx - width / 2 + t * width + rng.uniform(-4, 4), base - r * 0.5 + rng.uniform(-2, 1), r))
    for _ in range(max(2, n // 2)):
        x = cx + rng.uniform(-width * 0.3, width * 0.24)
        r = height * rng.uniform(0.3, 0.46)
        puffs.append((x, base - height * rng.uniform(0.6, 0.92), r))
    x0 = int(cx - width / 2 - height)
    x1 = int(cx + width / 2 + height)
    y0 = int(base - height * 1.7)
    hh, ww = base + 1 - y0, x1 - x0
    yy, xx = np.mgrid[0:hh, 0:ww]
    X, Y = xx + x0 + 0.5, yy + y0 + 0.5
    hgt = np.full((hh, ww), -1.0)
    top_id = np.full((hh, ww), -1)
    for i, (px, py, r) in enumerate(puffs):
        d2 = ((X - px) ** 2 + (Y - py) ** 2) / (r * r)
        hz = np.where(d2 <= 1, np.sqrt(np.clip(1 - d2, 0, 1)) * r + (base - py) * 0.35, -1.0)
        win = hz > hgt
        hgt = np.where(win, hz, hgt)
        top_id = np.where(win, i, top_id)
    m = (hgt >= 0) & (Y < base)
    # light from the merged height (smoothed a little so the mass reads, not every ball)
    hs = hgt.copy()
    hs[~m] = 0
    k = np.ones(3) / 3
    for _ in range(2):
        hs = np.apply_along_axis(lambda r_: np.convolve(r_, k, 'same'), 1, hs)
        hs = np.apply_along_axis(lambda r_: np.convolve(r_, k, 'same'), 0, hs)
    gy, gx = np.gradient(hs)
    nrm = np.stack([-gx, -gy, np.full_like(gx, 1.4)], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    L = np.array([-0.55, -0.7, 0.45])
    L /= np.linalg.norm(L)
    lit = nrm @ L
    lit = lit - 0.5 * np.clip((Y - (base - 8)) / 8, 0, 1)            # the base in shade
    tone = np.where(lit > 0.5, 3, np.where(lit > 0.26, 2, np.where(lit > -0.05, 1, 0)))
    # crescents: where a puff meets a lower one in front of it, the lower one is shaded at the seam
    seam = np.zeros_like(m)
    seam[1:, :] |= (top_id[1:, :] != top_id[:-1, :]) & (hgt[:-1, :] > hgt[1:, :] + 1.5)
    seam[:, 1:] |= (top_id[:, 1:] != top_id[:, :-1]) & (hgt[:, :-1] > hgt[:, 1:] + 1.5)
    tone = np.where(seam & m, np.maximum(1, tone - 1), tone)
    # a flat base: the bottom row in the darkest tone
    bottom = m & ~np.roll(m, -1, 0)
    tone = np.where(bottom & (Y > base - 3), 0, tone)
    rgbs = ramp_arr(CLOUD_RAMP)
    for X_ in range(ww):
        col = (x0 + X_) % W
        mm = m[:, X_]
        a[y0:y0 + hh][mm, col, :3] = rgbs[tone[mm, X_]]
        a[y0:y0 + hh][mm, col, 3] = 255


def clouds():
    a = empty()
    rng = random.Random(11)
    for i, (x, base, w, h) in enumerate(((150, 136, 180, 64), (470, 108, 96, 30), (706, 142, 136, 44),
                                         (985, 138, 210, 72), (1196, 96, 84, 26))):
        _cumulus(a, rng, x, base, w, h, i)
    a = AP.despeckle(a)
    return _wrap_selout(a, lit_steps=1)


def _wrap_selout(a, steps=2, lit_steps=1):
    """selout on a layer that wraps round: pad with the other end, outline, crop."""
    pad = 8
    b = np.concatenate([a[:, -pad:], a, a[:, :pad]], axis=1)
    b = AP.selout(b, steps=steps, lit_steps=lit_steps)
    return b[:, pad:-pad]


# ---------------------------------------------------------------- 02 mountains
@numba.njit(cache=True)
def _voxel(Tz, y_of_z, Hh, Ww):
    """Render a height field Tz[z, x] (z 0 far .. Z-1 near) as seen from the front: near to far,
    each depth sample fills the column up to where nearer ground already hid it.
    Returns zbuf[y, x] = depth index that shows there (-1 none)."""
    Z = Tz.shape[0]
    zbuf = np.full((Hh, Ww), -1, np.int32)
    for x in range(Ww):
        ymin = Hh
        for z in range(Z - 1, -1, -1):
            y = int(y_of_z[z] - Tz[z, x])
            if y < 0:
                y = 0
            if y < ymin:
                for yy in range(y, ymin):
                    zbuf[yy, x] = z
                ymin = y
    return zbuf


def _peaks_field(Z, peaks, seed, gully=6.0, gcells=22, round_=0.0, massif=0.4, subs=2, warp=5.0):
    """A height field made of hand-placed peaks: each a pyramid (faces meeting in sharp ridges, turned a
    little) or, with round_, a softer dome, with a few lower sub-peaks on its flanks so spurs run down
    from it; a continuous massif joins them into one range; ridged noise cuts gullies into the faces
    and a gentle warp keeps the faces from being flat planes. peaks: [(x, z, height, half-width x,
    half-depth z, turn)]."""
    rng = random.Random(seed)
    zz, xx = np.mgrid[0:Z, 0:W].astype(float)
    wx_ = xx + warp * (fbm(xx, zz * 4, 16, seed + 9, octaves=2) - 0.5) * 2
    Tz = np.zeros((Z, W))
    allp = []
    for (px, pz, ph, wx, wz, rot) in peaks:
        allp.append((px, pz, ph, wx, wz, rot))
        for _ in range(subs):
            side = rng.choice((-1, 1))
            allp.append((px + side * wx * rng.uniform(0.35, 0.6), pz + rng.uniform(-wz * 0.3, wz * 0.4),
                         ph * rng.uniform(0.45, 0.68), wx * rng.uniform(0.4, 0.55), wz * rng.uniform(0.5, 0.7),
                         rot + rng.uniform(-0.5, 0.5)))
    for (px, pz, ph, wx, wz, rot) in allp:
        dx = (wx_ - px + W / 2) % W - W / 2
        dz = zz - pz
        c, s_ = math.cos(rot), math.sin(rot)
        u, v = (dx * c - dz * s_ * 3) / wx, (dx * s_ / 3 + dz * c) / wz
        pyr = 1 - (np.abs(u) + np.abs(v))
        dome = 1 - (u * u + v * v)
        f = np.clip(pyr * (1 - round_) + dome * round_, 0, None) ** 1.1
        Tz = np.maximum(Tz, ph * f)
    if massif:
        mh = np.mean([p[2] for p in peaks]) * massif * (0.7 + 0.6 * fbm(xx, zz * 0, 9, seed + 4, octaves=2))
        mz = np.mean([p[1] for p in peaks])
        mw = np.mean([p[4] for p in peaks]) * 1.1
        Tz = np.maximum(Tz, mh * np.clip(1 - np.abs(zz - mz) / mw, 0, None))
    g = fbm(wx_, zz * 5, gcells, seed, octaves=3, gain=0.45, ridged=True)
    Tz = Tz - gully * (1 - g) * np.clip(Tz / 25, 0, 1)
    return np.clip(Tz, 0, None)


def _shade_range(Tz, zbuf, y_of_z, light=(-0.75, 0.55, 0.35)):
    """Per pixel light from the height field's normal (x across, z toward us, up)."""
    gx = (np.roll(Tz, -1, 1) - np.roll(Tz, 1, 1)) / 2
    gz = np.gradient(Tz, axis=0)
    n = np.stack([-gx, np.full_like(Tz, 1.0), gz * 0.6], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    L = np.array(light)
    L /= np.linalg.norm(L)
    lit = n @ L
    zb = np.where(zbuf >= 0, zbuf, 0)
    xs = np.broadcast_to(np.arange(W)[None, :], zbuf.shape)
    return lit[zb, xs], Tz[zb, xs], zb


FAR_PEAKS = [(40, 40, 86, 70, 30, 0.2), (150, 30, 70, 60, 26, -0.3), (262, 44, 92, 80, 30, 0.1),
             (380, 34, 64, 56, 24, 0.4), (470, 42, 78, 66, 30, -0.2), (600, 36, 58, 60, 24, 0.3),
             (720, 44, 96, 84, 32, 0.0), (850, 32, 66, 60, 26, -0.4), (960, 40, 82, 70, 28, 0.25),
             (1075, 36, 62, 58, 26, -0.1), (1180, 42, 88, 76, 30, 0.35)]
MID_PEAKS = [(20, 34, 40, 64, 20, 0.3), (110, 30, 30, 50, 18, -0.2), (210, 36, 46, 70, 22, 0.1),
             (330, 30, 34, 56, 18, 0.4), (430, 34, 42, 64, 22, -0.3), (540, 32, 30, 52, 18, 0.2),
             (650, 36, 38, 60, 20, -0.1), (770, 30, 46, 72, 22, 0.3), (890, 34, 32, 52, 18, -0.2),
             (1000, 32, 44, 66, 20, 0.1), (1110, 36, 34, 56, 18, -0.4), (1210, 30, 40, 60, 20, 0.2)]
HILL_PEAKS = [(60, 30, 16, 90, 18, 0.0), (220, 26, 12, 70, 16, 0.2), (360, 30, 18, 100, 18, -0.1),
              (520, 28, 13, 80, 16, 0.3), (660, 30, 17, 96, 18, 0.0), (820, 26, 12, 70, 16, -0.2),
              (960, 30, 18, 100, 18, 0.1), (1120, 28, 14, 84, 16, 0.2)]


def _tones(lit, cuts):
    return sum((lit > c).astype(int) for c in cuts)


def mountains():
    a = empty()
    yy, xx = np.mgrid[0:H, 0:W]
    out = []
    # far: high and pale with distance; snow on the peaks, bright where it faces the light
    T1 = _peaks_field(60, FAR_PEAKS, 21, gully=7, gcells=18)
    y1 = np.linspace(163, 167, 60)
    zb1 = _voxel(T1, y1, H, W)
    lit1, h1, _ = _shade_range(T1, zb1, y1)
    m1 = zb1 >= 0
    t1 = _tones(lit1, (0.05, 0.35, 0.62))
    a[m1, :3] = ramp_arr(('haze0', 'haze1', 'haze2', 'haze3'))[t1[m1]]
    a[m1, 3] = 255
    snowline = 50 + 8 * fbm(xx, xx * 0, 7, 4) + 9 * (fbm(xx, yy * 3, 30, 8) - 0.5)
    snow = m1 & (h1 > snowline) & (lit1 > -0.25)
    st = _tones(lit1, (0.0, 0.3, 0.58))
    a[snow, :3] = ramp_arr(('haze2', 'cloud1', 'cloud2', 'cloud3'))[st[snow]]
    # middle: nearer, bluer and darker, no snow
    T2 = _peaks_field(50, MID_PEAKS, 33, gully=4, gcells=24, round_=0.35)
    y2 = np.linspace(158, 164, 50)
    zb2 = _voxel(T2, y2, H, W)
    lit2, h2, _ = _shade_range(T2, zb2, y2)
    m2 = zb2 >= 0
    t2 = _tones(lit2, (0.05, 0.33, 0.6))
    a[m2, :3] = ramp_arr(('indigo3', 'haze0', 'sky1', 'haze1'))[t2[m2]]
    a[m2, 3] = 255
    # the green foothills
    T3 = _peaks_field(40, HILL_PEAKS, 47, gully=2, gcells=30, round_=0.8, subs=1, massif=0.5)
    y3 = np.linspace(154, 160, 40)
    zb3 = _voxel(T3, y3, H, W)
    lit3, h3, z3 = _shade_range(T3, zb3, y3)
    m3 = zb3 >= 0
    t3 = _tones(lit3, (0.08, 0.35, 0.6))
    a[m3, :3] = ramp_arr(('teal1', 'teal2', 'jade3', 'jade4'))[t3[m3]]
    a[m3, 3] = 255
    a[HORIZON + 1:, :, 3] = 0
    return a
