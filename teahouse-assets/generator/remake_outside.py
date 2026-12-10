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
BED = 218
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
            span = 18 if k < 2 else 12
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
    for i in range(n):                                    # the body along the base
        t = i / (n - 1)
        hump = math.sin(math.pi * (0.06 + 0.88 * t)) ** 0.8
        r = 6 + hump * height * rng.uniform(0.36, 0.5)
        puffs.append((cx - width / 2 + t * width + rng.uniform(-4, 4), base - r * 0.5 + rng.uniform(-2, 1), r))
    m_ = max(4, int(width / 16))
    for i in range(m_):                                   # towers: smaller puffs heaped on top
        t = (i + rng.uniform(0.2, 0.8)) / m_
        hump = math.sin(math.pi * t) ** 1.3
        x = cx - width * 0.36 + t * width * 0.66
        r = height * rng.uniform(0.2, 0.3) + 3
        puffs.append((x, base - height * (0.35 + 0.6 * hump) + rng.uniform(-3, 3), r))
    for i in range(int(width / 9)):                       # cauliflower bumps along the top
        t = rng.uniform(0.08, 0.92)
        x = cx - width / 2 + t * width
        hump = math.sin(math.pi * t) ** 1.1
        r = rng.uniform(4, 7.5)
        puffs.append((x, base - height * hump * rng.uniform(0.55, 0.95) - 1, r))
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


def _ridges(peaks, seed, Zc, spur_every=(12, 22), spur_len=(14, 26), flank=0.8, jag=3.0, subs=0.6):
    """Ridge lines of a range in the (x, z) ground plane: a crest across the tile through the
    hand-placed peaks [(x, height)], spurs running down from it toward us, and sub-spurs off them.
    Returns segments [(x0, z0, h0, x1, z1, h1)]."""
    rng = random.Random(seed)
    xs = np.arange(0, W + 1, 4)

    def crest_h(x):
        best = 0.0
        for (px, ph) in peaks:
            d = abs((x - px + W / 2) % W - W / 2)
            best = max(best, ph - d * flank * rng_fl[(px, ph)])
        return best
    rng_fl = {p_: rng.uniform(0.6, 1.25) for p_ in peaks}
    hs = [crest_h(x) + rng.uniform(-jag, jag) for x in xs]
    hs[-1] = hs[0]
    zc = [Zc + 3 * math.sin(x * 2 * math.pi / W * 5 + seed) + rng.uniform(-1, 1) for x in xs]
    zc[-1] = zc[0]
    segs = []
    for i in range(len(xs) - 1):
        segs.append((xs[i], zc[i], hs[i], xs[i + 1], zc[i + 1], hs[i + 1]))
    x = rng.uniform(0, 10)
    while x < W:
        i = int(x / 4)
        h0 = hs[i] * rng.uniform(0.85, 0.98)
        z0 = zc[i]
        ln = rng.uniform(*spur_len)
        lean = rng.choice((-1, 1)) * rng.uniform(0.2, 1.1)
        n = 4
        px_, pz_, ph_ = x, z0, h0
        for k in range(1, n + 1):
            t = k / n
            nx_ = x + lean * ln * t * 1.6 + rng.uniform(-2, 2)
            nz_ = z0 + ln * t
            nh_ = h0 * (1 - 0.82 * t ** 0.9)
            segs.append((px_, pz_, ph_, nx_, nz_, nh_))
            if k == 2 and rng.random() < subs:                       # a sub-spur off this one
                sl = ln * rng.uniform(0.35, 0.55)
                sd = -lean if rng.random() < 0.6 else lean
                segs.append((nx_, nz_, nh_, nx_ + sd * sl * 1.8, nz_ + sl, nh_ * 0.35))
            px_, pz_, ph_ = nx_, nz_, nh_
        x += rng.uniform(*spur_every)
    return segs


def _ridge_field(Z, segs, slope=1.3, zs=2.2, with_d=False):
    """Height = the highest ridge minus slope x distance to it: faces fall away from every ridge
    line, so each spur has a sunlit side and a shaded side."""
    zz, xx = np.mgrid[0:Z, 0:W].astype(float)
    Tz = np.zeros((Z, W))
    Dm = np.full((Z, W), 99.0)
    for (x0, z0, h0, x1, z1, h1) in segs:
        dx, dz = x1 - x0, (z1 - z0) * zs
        L2 = dx * dx + dz * dz + 1e-9
        ex = (xx - x0 + W / 2) % W - W / 2
        ez = (zz - z0) * zs
        t = np.clip((ex * dx + ez * dz) / L2, 0, 1)
        d = np.hypot(ex - t * dx, ez - t * dz)
        Tz = np.maximum(Tz, h0 + (h1 - h0) * t - slope * d)
        Dm = np.minimum(Dm, d)
    if with_d:
        return np.clip(Tz, 0, None), Dm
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


FAR_PEAKS = [(40, 84), (150, 66), (262, 92), (380, 62), (476, 78), (600, 56), (722, 96), (850, 64),
             (962, 82), (1075, 60), (1182, 88)]
MID_PEAKS = [(20, 40), (112, 30), (212, 46), (330, 34), (432, 42), (540, 30), (652, 38), (772, 46),
             (892, 32), (1002, 44), (1110, 34), (1212, 40)]
HILL_PEAKS = [(60, 16), (220, 12), (360, 18), (520, 13), (660, 17), (820, 12), (960, 18), (1120, 14)]


def _tones(lit, cuts):
    return sum((lit > c).astype(int) for c in cuts)


def _cloud_shadows(a, mask, seed, n=4):
    """Shadows of the clouds lying across the ranges: soft-shaped patches one step darker, with a
    crisp edge."""
    rng = random.Random(seed)
    yy, xx = np.mgrid[0:H, 0:W]
    sh = np.zeros((H, W), bool)
    for _ in range(n):
        cx, cy = rng.uniform(0, W), rng.uniform(112, 148)
        rx, ry = rng.uniform(40, 80), rng.uniform(7, 13)
        dx = ((xx - cx + W / 2) % W - W / 2) / rx
        dy = (yy - cy) / ry
        wob = 0.22 * (fbm(xx, yy * 2, 40, seed + 13, octaves=2) - 0.5)
        sh |= dx * dx + dy * dy < 1 + wob
    return sh & mask


def _darker(a, m, n=1):
    """Step pixels down their own ramp."""
    if not m.any():
        return
    from pixel import LOOKUP, RAMPS
    ys, xs = np.nonzero(m)
    cache = {}
    for y, x in zip(ys, xs):
        key = tuple(int(v) for v in a[y, x, :3])
        if key not in cache:
            hit = LOOKUP.get(key)
            cache[key] = RAMPS[hit[0]][max(0, hit[1] - n)] if hit else key
        a[y, x, :3] = cache[key]


def mountains():
    a = empty()
    yy, xx = np.mgrid[0:H, 0:W]
    # far: high and pale with distance; snow on the peaks, running down the ridges in long fingers
    T1, D1 = _ridge_field(60, _ridges(FAR_PEAKS, 21, 16), slope=1.25, with_d=True)
    y1 = np.linspace(163, 167, 60)
    zb1 = _voxel(T1, y1, H, W)
    lit1, h1, z1 = _shade_range(T1, zb1, y1)
    d1 = D1[z1, xx]
    m1 = zb1 >= 0
    t1 = _tones(lit1, (0.05, 0.35, 0.62))
    a[m1, :3] = ramp_arr(('haze0', 'haze1', 'haze2', 'haze3'))[t1[m1]]
    a[m1, 3] = 255
    ragged = 8 * (fbm(xx, yy * 2, 48, 8, octaves=2) - 0.5)
    snowline = 54 + 8 * fbm(xx, xx * 0, 7, 4) + ragged - 16 * np.clip(1 - d1 / 5, 0, 1)
    snow = m1 & (h1 > snowline) & (lit1 > -0.3)
    st = _tones(lit1, (0.0, 0.3, 0.58))
    a[snow, :3] = ramp_arr(('haze2', 'cloud1', 'cloud2', 'cloud3'))[st[snow]]
    # middle: nearer, bluer and darker, no snow
    T2 = _ridge_field(50, _ridges(MID_PEAKS, 33, 14, spur_every=(10, 18), spur_len=(10, 20), flank=0.55), slope=1.0)
    y2 = np.linspace(158, 164, 50)
    zb2 = _voxel(T2, y2, H, W)
    lit2, h2, _ = _shade_range(T2, zb2, y2)
    m2 = zb2 >= 0
    t2 = _tones(lit2, (0.05, 0.33, 0.6))
    a[m2, :3] = ramp_arr(('indigo3', 'haze0', 'sky1', 'haze1'))[t2[m2]]
    a[m2, 3] = 255
    # the green foothills: a patchwork of meadows, fields and woods, hedges between them
    T3 = _ridge_field(40, _ridges(HILL_PEAKS, 47, 12, spur_every=(16, 30), spur_len=(8, 16), flank=0.2, jag=1.0,
                                  subs=0.2), slope=0.6)
    y3 = np.linspace(154, 160, 40)
    zb3 = _voxel(T3, y3, H, W)
    lit3, h3, z3 = _shade_range(T3, zb3, y3)
    m3 = zb3 >= 0
    t3 = _tones(lit3, (0.08, 0.35, 0.6))
    rng = random.Random(48)
    seeds = np.array([(rng.uniform(0, W), rng.uniform(0, 40)) for _ in range(150)])
    kinds = np.array([rng.choice((0, 0, 1, 2, 2)) for _ in range(len(seeds))])     # 0 meadow 1 field 2 wood
    ex = (xx[..., None] - seeds[None, None, :, 0] + W / 2) % W - W / 2
    ez = (z3[..., None] - seeds[None, None, :, 1]) * 9.0
    cell = np.argmin(ex * ex + ez * ez, -1)
    kind = kinds[cell]
    tt = np.where(kind == 1, np.minimum(3, t3 + 1), np.where(kind == 2, np.maximum(0, t3 - 1), t3))
    hedge = m3 & ((cell != np.roll(cell, 1, 1)) | (cell != np.roll(cell, 1, 0)))
    tt = np.where(hedge, 0, tt)
    a[m3, :3] = ramp_arr(('teal1', 'teal2', 'jade3', 'jade4'))[tt[m3]]
    # woods: small round crowns, lit top left, scattered through them
    cr = random.Random(49)
    ys_, xs_ = np.nonzero(m3 & (kind == 2))
    for i in cr.sample(range(len(ys_)), len(ys_) // 9):
        y, x = ys_[i], xs_[i]
        for (dx, dy, c) in ((0, 0, 'jade3'), (1, 0, 'teal2'), (0, 1, 'teal1'), (1, 1, 'teal0')):
            if 0 <= y + dy < H and m3[y + dy, (x + dx) % W]:
                a[y + dy, (x + dx) % W, :3] = PAL[c]
    a[m3, 3] = 255
    # cloud shadows over all three
    _darker(a, _cloud_shadows(a, (m1 | m2 | m3) & ~snow, 61, n=5), 1)
    _darker(a, _cloud_shadows(a, snow, 61, n=5), 1)
    a[HORIZON + 1:, :, 3] = 0
    return a


# ---------------------------------------------------------------- 03 lake
NL = 12
WATER_PAL = ['water0', 'water1', 'water2', 'haze0', 'haze1', 'haze2', 'haze3', 'sky0', 'sky1', 'sky2', 'sky3',
             'sky4', 'cloud1', 'cloud2', 'cloud3', 'teal0', 'teal1', 'teal2', 'teal3', 'indigo1', 'indigo2',
             'indigo3', 'jade2', 'jade3']


def _quant(rgbf, names):
    pal = np.array([PAL[n] for n in names], float)
    d = ((rgbf[..., None, :] - pal[None, None, :, :]) ** 2).sum(-1)
    return pal[d.argmin(-1)].astype(np.uint8)


def _step_rgb(c, n):
    from pixel import LOOKUP, RAMPS
    hit = LOOKUP.get(tuple(int(v) for v in c))
    if not hit:
        return tuple(int(v) for v in c)
    return RAMPS[hit[0]][max(0, min(len(RAMPS[hit[0]]) - 1, hit[1] + n))]


def lake(above):
    """above: the sky, clouds and mountains composited (H, W, 4). NL frames of the water."""
    src = above[..., :3].astype(float)
    rows = H - HORIZON
    rng = np.random.RandomState(5)
    # ripple bands: rows grouped into bands that slide together (taller bands nearer the shore)
    band_of = np.zeros(rows, int)
    d, b = 0, 0
    while d < rows:
        hgt = 1 + int(d / 14)
        band_of[d:d + hgt] = b
        d += hgt
        b += 1
    ph = rng.uniform(0, 6.28, b + 1)
    sp = rng.choice([1, 1, 2], b + 1)
    deep = np.array(PAL['water0'], float) * 0.55 + np.array(PAL['teal1'], float) * 0.45
    mid = np.array(PAL['water1'], float) * 0.7 + np.array(PAL['teal2'], float) * 0.3
    xs = np.arange(W)
    # hand-placed ripple strokes: light ones on the crests, dark ones in the troughs below them
    strokes = []
    r2 = random.Random(9)
    for _ in range(1500):
        dd = int(r2.random() ** 1.3 * (rows - 2)) + 1
        ln = r2.randint(2, 4) + int(dd * r2.uniform(0.12, 0.3))
        strokes.append((dd, r2.uniform(0, W), ln, r2.uniform(0, 6.28), r2.random() < 0.62))
    out = []
    for f in range(NL):
        t = 2 * math.pi * f / NL
        a = empty()
        dd = np.arange(1, rows + 1)
        amp = 0.4 + dd * 0.05
        bnd = band_of
        dx = np.round(amp * np.sin(ph[bnd] + sp[bnd] * t) + 0.5 * np.sin(dd * 0.7 + t)).astype(int)
        sy = np.clip(HORIZON - dd, 0, HORIZON - 1)
        sx = (xs[None, :] + dx[:, None]) % W
        refl = src[sy[:, None], sx]
        fres = np.clip(0.92 - dd / 50.0, 0.3, 0.92)[:, None, None]
        wcol = (mid * np.clip(1 - dd / 40.0, 0, 1)[:, None] + deep * np.clip(dd / 40.0, 0, 1)[:, None])[:, None, :]
        rgbf = refl * fres * 0.9 + wcol * (1 - fres * 0.9)
        q = _quant(rgbf, WATER_PAL)
        a[HORIZON:, :, :3] = q
        a[HORIZON:, :, 3] = 255
        # strokes, drifting a little and breathing in length over the loop
        for (sd, sx0, ln, sph, light) in strokes:
            y = HORIZON + sd
            if y >= H:
                continue
            L_ = max(1, int(round(ln * (0.65 + 0.35 * math.sin(t + sph)))))
            x0 = int(sx0 + 1.5 * math.sin(t + sph * 1.3))
            for k in range(L_):
                X = (x0 + k) % W
                c = a[y, X, :3]
                if light:
                    a[y, X, :3] = _step_rgb(c, 2 if sd < 12 else 1)
                else:
                    a[y, X, :3] = _step_rgb(c, -1)
        # glints that come and go near the far shore
        g = random.Random(100 + f)
        for _ in range(70):
            X = g.randrange(W)
            y = HORIZON + 2 + int(g.random() ** 2 * 26)
            a[y, X, :3] = PAL['white']
            if g.random() < 0.3:
                a[y, (X + 1) % W, :3] = PAL['cloud3']
                a[y, (X - 1) % W, :3] = PAL['cloud3']
        a[HORIZON, :, :3] = PAL['haze3']                       # the far shore's bright line on the water
        out.append(a)
    return out


# ---------------------------------------------------------------- 05 hills: wooded points along the near bank
HILL_RAMP = ('leaf0', 'teal1', 'jade2', 'jade3', 'jade4', 'jade5')
BANK_RAMP = ('leaf0', 'leaf1', 'jade2', 'leaf2', 'jade3', 'leaf3')
# (centre x, half-width, waterline y, height of the wood above the water)
POINTS = [(60, 64, 187, 13), (226, 34, 182, 8), (704, 60, 187, 12), (924, 70, 186, 12), (1132, 44, 183, 9)]


def _stamp_rgb(a, t, x, y, base, ramp):
    """Stamp a tone template into an RGBA array (x wraps)."""
    rgbs = ramp_arr(ramp)
    n = len(ramp)
    for yy in range(t.h):
        Y = y - t.ay + yy
        if not 0 <= Y < a.shape[0]:
            continue
        for xx in range(t.w):
            if t.mask[yy, xx]:
                o = t.off[yy, xx]
                k = 0 if o <= -9 else int(np.clip(base + o, 0, n - 1))
                X = (x - t.ax + xx) % a.shape[1]
                a[Y, X, :3] = rgbs[k]
                a[Y, X, 3] = 255


def _stamp_col(a, t, x, y):
    for yy in range(t.h):
        Y = y - t.ay + yy
        if not 0 <= Y < a.shape[0]:
            continue
        for xx in range(t.w):
            if t.mask[yy, xx]:
                X = (x - t.ax + xx) % a.shape[1]
                a[Y, X, :3] = t.cols[yy, xx]
                a[Y, X, 3] = 255


def hills():
    land = empty()
    rng = random.Random(31)
    far_t = A.FAR + [t.flipped() for t in A.FAR]
    con_t = A.FAR_CONIFER + [t.flipped() for t in A.FAR_CONIFER]
    reed_r = ('leaf0', 'teal1', 'jade2', 'leaf2', 'jade3', 'leaf3')
    for (cx, hw, wl, th) in POINTS:
        # the wood as one mound, blocked in with its deep shade down to the bank
        tops = {}
        for x in range(int(cx - hw), int(cx + hw) + 1):
            u = (x - cx) / hw
            top = wl - 2 - int(round(th * max(0.0, 1 - u * u) ** 0.85))
            tops[x] = top
            for y in range(top + 2, wl - 1):
                land[y, x % W, :3] = PAL[HILL_RAMP[1] if y < wl - 4 else HILL_RAMP[0]]
                land[y, x % W, 3] = 255
        # crowns packed over it, rows from the top of the mound down to the front, lit from the left
        y = min(tops.values())
        while y < wl - 3:
            x = cx - hw + rng.uniform(0, 4)
            while x < cx + hw:
                xi = int(x)
                if xi in tops and tops[xi] <= y:
                    u = (x - cx) / hw
                    front = (y - min(tops.values())) / max(1, wl - 3 - min(tops.values()))
                    if tops[xi] >= y - 2 and rng.random() < 0.22 and front < 0.6:
                        t = rng.choice(con_t)
                        yy = y - 3
                    else:
                        t = rng.choice(far_t)
                        yy = y + rng.randint(-1, 1)
                    base = 2 + (1 if front < 0.35 else 0) + (1 if u < -0.3 else 0) - (1 if u > 0.45 else 0)
                    base += rng.choice((0, 0, 0, 1, -1))
                    _stamp_rgb(land, t, xi, yy, base, HILL_RAMP)
                    x += t.w * rng.uniform(0.5, 0.75)
                else:
                    x += 2
            y += rng.randint(3, 4)
        # the bank: a strip of grass and stones at the water, reeds at the ends
        for x in range(int(cx - hw * 0.98), int(cx + hw * 0.98) + 1):
            land[wl - 1, x % W, :3] = PAL[BANK_RAMP[3] if (x // 5 + int(cx)) % 4 else BANK_RAMP[4]]
            land[wl, x % W, :3] = PAL['wood1']
            land[wl - 1:wl + 1, x % W, 3] = 255
        for _ in range(int(hw / 30) + 1):
            x = int(cx + rng.uniform(-hw * 0.9, hw * 0.9))
            for k in range(rng.randint(1, 3)):
                _stamp_col(land, rng.choice(A.STONES), x + k * rng.randint(4, 7), wl)
        for side in (-1, 1):
            for _ in range(rng.randint(1, 3)):
                x = int(cx + side * rng.uniform(hw * 0.7, hw * 0.98))
                _stamp_rgb(land, rng.choice(A.TUFT_S), x, wl - 2, 3, reed_r)
    land = AP.despeckle(land)
    land = _wrap_selout(land)
    # reflections: each point mirrored in the water under it, darker, broken into bands by ripples
    out = land.copy()
    rr = random.Random(32)
    for (cx, hw, wl, th) in POINTS:
        for d in range(1, H - wl):
            sy = wl - d
            if sy < 0 or d > th + 8:
                break
            shift = int(round((0.4 + d * 0.1) * math.sin(d * 1.1 + cx)))
            gaps = [(rr.uniform(cx - hw, cx + hw), rr.uniform(2, 6 + d * 0.4)) for _ in range(1 + d // 6)]
            for x in range(int(cx - hw - 12), int(cx + hw + 13)):
                X = x % W
                sx = (x + shift) % W
                if land[sy, sx, 3] and not out[wl + d, X, 3]:
                    if any(g0 <= x < g0 + gl for g0, gl in gaps):
                        continue                                       # a ripple breaks it here
                    c = land[sy, sx, :3]
                    out[wl + d, X, :3] = _step_rgb(_step_rgb(c, -1), -1 if d > 3 else 0)
                    out[wl + d, X, 3] = 255
    return out


# ---------------------------------------------------------------- 06 garden
F_GARDEN = T.F
LAWN = ('leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5')
REED_R = ('leaf0', 'leaf1', 'jade2', 'leaf2', 'leaf3', 'leaf4')


def _blit(dst, src, x, y):
    """Opaque pixels of src onto dst at (x, y); x wraps round the tile."""
    h, w = src.shape[:2]
    for yy in range(h):
        Y = y + yy
        if not 0 <= Y < dst.shape[0]:
            continue
        row = src[yy]
        m = row[:, 3] > 0
        if not m.any():
            continue
        xs = (x + np.nonzero(m)[0]) % dst.shape[1]
        dst[Y, xs] = row[m]


def _sheared(t, f, ph, amp, nf, gust):
    """A template swayed for frame f: each row slides by a whole pixel amount growing to the top."""
    sw = amp * (0.45 * math.sin(2 * math.pi * f / nf + ph) + 0.8 * math.sin(2 * math.pi * f / nf + gust))
    rows = []
    for r in range(t.h):
        k = ((t.h - 1 - r) / max(1, t.h - 1)) ** 2
        rows.append(int(round(sw * k)))
    return rows


def _stamp_sway(a, t, x, y, base, ramp, rows=None):
    """Stamp a tone (or colour) template with per-row shifts; anchor = bottom centre at (x, y)."""
    rgbs = ramp_arr(ramp) if ramp is not None else None
    n = len(ramp) if ramp is not None else 0
    for yy in range(t.h):
        Y = y - (t.h - 1) + yy
        if not 0 <= Y < a.shape[0]:
            continue
        dx = rows[yy] if rows else 0
        for xx in range(t.w):
            if t.mask[yy, xx]:
                X = (x - t.w // 2 + xx + dx) % a.shape[1]
                if t.cols is not None:
                    a[Y, X, :3] = t.cols[yy, xx]
                else:
                    o = t.off[yy, xx]
                    a[Y, X, :3] = rgbs[0 if o <= -9 else int(np.clip(base + o, 0, n - 1))]
                a[Y, X, 3] = 255


def ground_profile():
    rng = random.Random(41)
    xs = np.arange(W)
    n = np.zeros(W)
    for k, amp in ((2, 1.0), (5, 0.5), (12, 0.25)):
        n += amp * np.sin(2 * np.pi * k * xs / W + rng.random() * 6.28)
    return np.round(GROUND - 1.5 - n * 1.6).astype(int)


def lawn(prof):
    """The lawn: rolling swathes of light and shade, hand-drawn tufts all over, drifts of small
    wildflowers, and the lake edge with stones, sedge and reeds. Static, but for the reeds."""
    a = empty()
    yy, xx = np.mgrid[0:H, 0:W]
    below = yy >= prof[None, :]
    swathe = fbm(xx, yy * 2.5, 7, 71, octaves=2)
    tone = np.where(swathe > 0.56, 3, 2)
    tone = np.where(yy < prof[None, :] + 2, 3, tone)
    a[below, :3] = ramp_arr(LAWN)[tone[below]]
    a[below, 3] = 255
    rng = random.Random(72)
    ts = A.TUFT_S + [t.flipped() for t in A.TUFT_S]
    tm = A.TUFT_M + [t.flipped() for t in A.TUFT_M]
    # tufts in rows, small far off, a little bigger nearer; each takes the tone of the swathe it grows in
    y = int(prof.min()) + 3
    while y < H:
        x = rng.uniform(0, 6)
        sp = 5 if y < GROUND + 16 else 7
        while x < W:
            xi = int(x) % W
            if y >= prof[xi] + 3:
                t = rng.choice(ts if y < GROUND + 26 else tm)
                base = int(tone[y, xi]) + rng.choice((0, 0, 0, 1, -1))
                _stamp_sway(a, t, xi, y, base, LAWN)
            x += sp * rng.uniform(0.6, 1.3)
        y += 3 if y < GROUND + 20 else 5
    # wildflower drifts: where a slow noise is high, small flowers scattered thick
    drift = fbm(xx, yy * 3, 11, 73, octaves=2)
    for _ in range(1400):
        x, y = rng.randrange(W), rng.randrange(GROUND + 2, H)
        if y < prof[x] + 3 or drift[y, x] < 0.58:
            continue
        kind = (A.BUTTERCUP if drift[y, x] > 0.66 else [A.CLOVER, A.DAISY[2]])
        _stamp_sway(a, rng.choice(kind), x, y, 0, None)
    return a


def shore(prof, f, nf):
    """The lake edge: a line of pebbles and stones, sedge and reeds swaying (cattails in clumps)."""
    a = empty()
    rng = random.Random(74)
    run, c = 0, 'wood1'
    for x in range(W):                                          # the wet edge: mud, pebbles, grass hanging over
        if run <= 0:
            run = rng.randint(3, 14)
            c = rng.choice(('wood1', 'wood1', 'leaf1', 'stone2', 'wood2', None))
        run -= 1
        y = prof[x]
        if c:
            a[y - 1, x, :3] = PAL[c]
            a[y - 1, x, 3] = 255
            if c == 'stone2' and x % 3 == 0:
                a[y - 2, x, :3] = PAL['stone3']
                a[y - 2, x, 3] = 255
    for _ in range(90):
        x = rng.randrange(W)
        _stamp_sway(a, rng.choice(A.STONES), x, prof[x], 0, None)
    reeds = A.REED + [t.flipped() for t in A.REED]
    x = rng.uniform(0, 30)
    while x < W:
        n = rng.randint(1, 4)
        for k in range(n):
            xi = int(x + k * rng.uniform(3, 6)) % W
            t = rng.choice(reeds)
            rows = _sheared(t, f, rng.uniform(0, 6.3), 1.2, nf, -2 * math.pi * xi / (W / 4))
            _stamp_sway(a, t, xi, prof[xi] + 1, rng.choice((2, 3, 3)), REED_R, rows)
            if rng.random() < 0.3:
                _stamp_sway(a, A.CATTAIL, xi + rows[0] + 1, prof[xi] - t.h + 3, 0, None)
        x += rng.uniform(40, 120)
    return a


# The room 2 window (scene x 800-1120, camera at 640) looks onto garden x ~378-698: a birch and the
# willow frame it at the sides, and the middle stays open onto the meadow, the lake and the mountains.
GARDEN_BACK = [('oak', 21, 0.6, 40), ('cypress', 22, 0.7, 228), ('oak', 23, 0.56, 318), ('zelkova', 24, 0.56, 800),
               ('cypress', 25, 0.66, 1010), ('oak', 26, 0.6, 1140)]
GARDEN_FRONT = [('black_pine', 2, 0.92, 122), ('zelkova', 3, 0.78, 282), ('birch', 9, 0.8, 405),
                ('willow', 7, 0.95, 716), ('oak', 4, 0.95, 912), ('cypress', 11, 0.88, 1065), ('birch', 19, 0.78, 1205)]
BUSHES = [(11, 336, 40, 24, 'hyd'), (12, 790, 34, 20, 'green'), (13, 1080, 36, 20, 'green'), (14, 640, 22, 12, 'green'),
          (15, 40, 40, 24, 'hyd'), (16, 1230, 30, 18, 'green'), (17, 446, 26, 14, 'hyd')]


def _haze(a, steps=1, only=('leaf', 'jade', 'teal', 'alien')):
    """Aerial perspective for the back row: its greens a step paler (bark and outline stay)."""
    m = a[..., 3] > 0
    from pixel import LOOKUP, RAMPS
    out = a.copy()
    cache = {}
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        key = tuple(int(v) for v in a[y, x, :3])
        if key not in cache:
            hit = LOOKUP.get(key)
            cache[key] = RAMPS[hit[0]][min(len(RAMPS[hit[0]]) - 1, hit[1] + steps)] if hit and hit[0] in only else key
        out[y, x, :3] = cache[key]
    return out


def garden():
    """F_GARDEN frames of the garden."""
    prof = ground_profile()
    base = lawn(prof)
    gust = lambda x: -2 * math.pi * x / (W / 4.0)
    sprites = []                                               # (frames, x, y, order)
    for (kind, sd, k, x) in GARDEN_BACK:
        tr = T.back_tree(kind, sd, k)
        frs = [_haze(fr, 1) for fr in tr.frames(wind_phase=gust(x), wind=0.7)]
        sprites.append((frs, x - tr.base[0], prof[x % W] + 1 - tr.base[1], -1000 - tr.h, tr))
    for (kind, sd, k, x) in GARDEN_FRONT:
        tr = getattr(T, kind)(sd, k)
        frs = tr.frames(wind_phase=gust(x), wind=1.0)
        sprites.append((frs, x - tr.base[0], prof[x % W] + 3 - tr.base[1], -tr.h, tr))
    for (sd, x, w, h, kind) in BUSHES:
        tr = T.hydrangea(sd, w, h) if kind == 'hyd' else T.shrub(sd, w, h)
        frs = tr.frames(wind_phase=gust(x), wind=0.8)
        sprites.append((frs, x - w // 2, prof[x % W] + 4 - h, 0, tr))
    sprites.sort(key=lambda s_: s_[3])
    # shadows the trees cast on the lawn, falling to the right, away from the light
    for (frs, x, y, order, tr) in sprites:
        if order == 0:
            continue
        fx = x + tr.base[0]
        gy = prof[fx % W] + 2
        rx = tr.R[0] * (0.7 if order > -1000 else 0.5)
        for yy_ in range(gy, min(H, gy + 9)):
            for xx_ in range(int(fx - rx * 0.4), int(fx + rx * 1.3)):
                u = (xx_ - fx - rx * 0.45) / (rx * 0.85)
                v = (yy_ - gy - 3) / 5.0
                if u * u + v * v < 1 and base[yy_, xx_ % W, 3]:
                    base[yy_, xx_ % W, :3] = _step_rgb(base[yy_, xx_ % W, :3], -1)
    frames = []
    for f in range(F_GARDEN):
        a = base.copy()
        for (frs, x, y, order, tr) in sprites:
            _blit(a, frs[f], x, y)
        sh = shore(prof, f, F_GARDEN)
        _blit(a, sh, 0, 0)
        frames.append(a)
    # butterflies and dragonflies, and now and then a green leaf coming down (the pack's own)
    import grove
    import life
    cvs = []
    for a in frames:
        c = Canvas(W, H, wrap=True)
        c.a = a
        cvs.append(c)
    boxes = [(x, y, fr[0].shape[1], fr[0].shape[0] * 0.6, False) for (fr, x, y, o, tr) in sprites if o < 0]
    life.garden_fall(cvs, boxes, lambda x: prof[int(x) % W] + 3, 'summer')
    grove.garden_life(cvs, random.Random(43), GROUND)
    return [c.a for c in cvs]


# ---------------------------------------------------------------- 07 the bed under the window
F_BED = 8
BED_R = ('ink', 'leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5')


def _stem(a, x, y0, h, rows_fn, tone, ramp, leaf_at=()):
    """A flower stem from (x, y0) up h px, swaying with rows_fn(height fraction) -> dx."""
    rgbs = ramp_arr(ramp)
    pts = []
    for j in range(h):
        t = j / max(1, h - 1)
        X = (x + rows_fn(t)) % W
        Y = y0 - j
        a[Y, X, :3] = rgbs[tone]
        a[Y, X, 3] = 255
        pts.append((X, Y))
    for (frac, side) in leaf_at:
        X, Y = pts[int(frac * (h - 1))]
        lt = A.WILLOW_LEAF[0 if side > 0 else 1]
        for yy in range(lt.h):
            for xx in range(lt.w):
                if lt.mask[yy, xx]:
                    o = lt.off[yy, xx]
                    a[Y - 1 + yy, (X + side + xx - (0 if side > 0 else 1)) % W, :3] = rgbs[int(np.clip(tone + 1 + o, 0, 6))]
                    a[Y - 1 + yy, (X + side + xx - (0 if side > 0 else 1)) % W, 3] = 255
    return pts[-1]


def bed():
    """F_BED frames: the bed just outside the glass."""
    rng = random.Random(51)
    items = []
    tm = A.TUFT_M + [t.flipped() for t in A.TUFT_M]
    tl = A.TUFT_L + [t.flipped() for t in A.TUFT_L]
    ro = A.ROSETTE + [t.flipped() for t in A.ROSETTE]
    fe = A.FERN + [t.flipped() for t in A.FERN]
    tx_ = A.TUFT_XL + [t.flipped() for t in A.TUFT_XL]
    tt_ = A.TUFT_TALL + [t.flipped() for t in A.TUFT_TALL]
    # drifts: stretches of the bed where one flower grows thick
    kinds = ['daisy', 'cosmos', 'bell', 'lavender', 'daisy', 'buttercup', 'cosmos', 'daisy', 'bell']
    drifts = []
    x = 0.0
    while x < W:
        drifts.append((x, x + rng.uniform(30, 80), rng.choice(kinds)))
        x += rng.uniform(55, 120)

    def drift_at(x):
        for (a0, a1, k) in drifts:
            if a0 <= x < a1:
                return k
        return None
    # rows back to front: (y offset, spacing, tone, what grows there)
    for (yo, spc, tone, row) in ((-3, 6, 2, 'tall'), (0, 6, 3, 'mid'), (4, 7, 3, 'mid'), (8, 8, 4, 'low')):
        x = rng.uniform(0, spc)
        while x < W:
            y = BED + yo + rng.randint(-1, 1)
            gust = -2 * math.pi * x / (W / 4.0)
            ph = rng.uniform(0, 6.3)
            k = drift_at(x)
            r = rng.random()
            if row == 'tall':
                if r < 0.07:
                    items.append(('flower', x, y, 'susuki', tone, ph, gust, rng.randint(18, 26)))
                elif r < 0.13:
                    items.append(('flower', x, y, 'foxtail', tone, ph, gust, rng.randint(14, 22)))
                else:
                    items.append(('tpl', x, y, rng.choice(tt_ if r < 0.3 else (tx_ if r < 0.65 else tl)), tone, ph, gust, 0))
            elif k and r < (0.45 if row == 'mid' else 0.2):
                hh = rng.randint(16, 30) if row == 'mid' else rng.randint(9, 16)
                items.append(('flower', x, y, k, tone, ph, gust, hh))
            elif r < 0.62:
                q = rng.random()
                pick = (tt_ if q < 0.3 else tl) if row == 'mid' and q < 0.65 else tm
                items.append(('tpl', x, y, rng.choice(pick), tone, ph, gust, 0))
            elif r < 0.8:
                items.append(('tpl', x, y, rng.choice(fe), tone, ph, gust, 0))
            else:
                items.append(('tpl', x, y, rng.choice(ro), tone, ph, gust, 0))
            x += spc * rng.uniform(0.55, 1.15)
    items.sort(key=lambda it: it[2])
    # the ground under the bed: dark grass, tufts all over it
    ground = empty()
    ground[BED + 1:, :, :3] = PAL['leaf1']
    ground[BED + 1:, :, 3] = 255
    gr = random.Random(52)
    for y in range(BED + 6, H, 6):
        x = gr.uniform(0, 8)
        while x < W:
            _stamp_sway(ground, gr.choice(tm), int(x), y, 2, BED_R)
            x += gr.uniform(6, 11)
    frames = []
    for f in range(F_BED):
        a = ground.copy()
        for (kind, x, y, what, tone, ph, gust, hh) in items:
            if kind == 'tpl':
                rows = _sheared(what, f, ph, 1.3, F_BED, gust)
                _stamp_sway(a, what, int(x), y, tone, BED_R, rows)
                continue
            sw = 1.6 * (0.45 * math.sin(2 * math.pi * f / F_BED + ph) + 0.8 * math.sin(2 * math.pi * f / F_BED + gust))
            fn = lambda t, sw=sw: int(round(sw * t * t))
            if what == 'susuki':
                _stamp_sway(a, A.TUFT_L[int(ph) % 4], int(x), y, tone, BED_R, _sheared(A.TUFT_L[int(ph) % 4], f, ph, 1.3, F_BED, gust))
                for k in range(2):
                    tx, ty = _stem(a, int(x) - 2 + 4 * k, y - 3, hh + 6 + k * 3, fn, 4, BED_R)
                    _stamp_sway(a, A.SUSUKI, tx + int(round(sw * 0.6)), ty + A.SUSUKI.h - 1, 0, None)
                continue
            leafs = ((0.35, 1), (0.6, -1)) if what != 'lavender' else ((0.3, 1),)
            tx, ty = _stem(a, int(x), y - 1, hh, fn, 2 if hh < 12 else 3, BED_R, leafs if hh > 9 else ())
            head = {'daisy': A.DAISY_L[int(ph * 3) % 2] if hh > 18 else A.DAISY[int(ph) % 2],
                    'bell': A.BELL_L if hh > 20 else A.BELL[int(ph) % 2],
                    'cosmos': A.COSMOS_L[int(ph * 3) % 2] if hh > 18 else A.COSMOS[int(ph) % 2],
                    'lavender': A.LAVENDER, 'buttercup': A.BUTTERCUP[0], 'foxtail': A.FOXTAIL}[what]
            _stamp_sway(a, head, tx, ty + head.h // 2, 0, None)
        a = AP.despeckle(a)
        frames.append(_wrap_selout(a))
    return frames


# ---------------------------------------------------------------- 08 wind: dandelion seeds and gusts
F_WIND = 24
SEED_T = [A._t('''
.a.
aba
.c.
''', legend={'a': 'white', 'b': 'cloud2', 'c': 'cloud1'}), A._t('''
a.a
.b.
.c.
''', legend={'a': 'cloud3', 'b': 'white', 'c': 'cloud1'}), A._t('''
aa
bc
''', legend={'a': 'white', 'b': 'cloud2', 'c': 'cloud1'})]


def wind():
    import life
    rng = random.Random(61)
    frames = [empty() for _ in range(F_WIND)]
    for i in range(46):
        x0, y0 = rng.uniform(0, W), rng.uniform(40, 220)
        fall, drift, amp = rng.uniform(16, 40), rng.uniform(60, 140), rng.uniform(2, 6)
        ph0, sw = rng.randrange(F_WIND), rng.uniform(0, 6.3)
        for f in range(F_WIND):
            u = ((f - ph0) % F_WIND) / F_WIND
            x = x0 + drift * u + amp * math.sin(4 * math.pi * u + sw)
            y = y0 + fall * u - 6 * math.sin(math.pi * u)
            t = SEED_T[(f // 3 + i) % 3 if 0.1 < u < 0.9 else 2]
            al = 255 if 0.1 < u < 0.9 else 120
            for yy in range(t.h):
                for xx in range(t.w):
                    if t.mask[yy, xx]:
                        Y, X = int(y) + yy, (int(x) + xx) % W
                        if 0 <= Y < H:
                            frames[f][Y, X, :3] = t.cols[yy, xx]
                            frames[f][Y, X, 3] = al
    cvs = []
    for a in frames:
        c = Canvas(W, H, wrap=True)
        c.a = a
        cvs.append(c)
    life.wind_streaks(cvs, 'summer')
    return [c.a for c in cvs]


# ---------------------------------------------------------------- 04 life on the lake and birds over it
FPS_LIFE = 12
NLIFE, NBIRD = 96, 144
LAKE_Y, LAKE_H = 148, 64
BIRDS_Y, BIRDS_H = 24, 128


def _koi_tpl(kind, beat, d):
    legend = A.KOI_KINDS[kind]
    t = A.Tpl(A.KOI_FRAMES[beat], legend=legend)
    return t if d > 0 else t.flipped()


def _put(a, t, x, y, al=255, under=False):
    """Colour template at (x, y) (its anchor), x wraps; `under` keeps what is already there."""
    for yy in range(t.h):
        Y = int(y) - t.ay + yy
        if not 0 <= Y < a.shape[0]:
            continue
        for xx in range(t.w):
            if t.mask[yy, xx]:
                X = (int(x) - t.ax + xx) % a.shape[1]
                if under and a[Y, X, 3]:
                    continue
                a[Y, X, :3] = t.cols[yy, xx]
                a[Y, X, 3] = al


def _px(a, x, y, c, al=255, under=False):
    X, Y = int(x) % a.shape[1], int(y)
    if al <= 0:
        return
    if 0 <= Y < a.shape[0] and not (under and a[Y, X, 3]):
        a[Y, X, :3] = PAL[c]
        a[Y, X, 3] = al


def lake_life():
    """Koi and carp gliding under the surface, now and then one jumping, two pairs of mandarin
    ducks paddling with their wakes. NLIFE frames, a band (0, LAKE_Y, W, LAKE_H)."""
    frames = [np.zeros((LAKE_H, W, 4), np.uint8) for _ in range(NLIFE)]
    rng = random.Random(12)
    for i in range(28):
        cx, cy = rng.uniform(0, W), rng.uniform(8, 38)
        rx, ry = rng.uniform(16, 46), rng.uniform(2, 5)
        ph, dirn = rng.uniform(0, 6.3), rng.choice((1, -1))
        kind = rng.choice(('kohaku', 'kohaku', 'sanke', 'ogon', 'carp', 'carp'))
        for f in range(NLIFE):
            t = dirn * 2 * math.pi * f / NLIFE + ph
            x, y = cx + rx * math.cos(t), cy + ry * math.sin(t)
            d = 1 if -dirn * math.sin(t) > 0 else -1
            beat = (f // 2 + i) % 3
            al = 150 if kind == 'carp' else 200
            _put(frames[f], _koi_tpl(kind, beat, d), x, y, al)
    # a fish jumping: an arc out of the water and back, splashes and rings
    body = ('white', 'cloud3', 'cloud2', 'stone3', 'stone2')
    yy, xx = np.mgrid[0:LAKE_H, 0:W]
    for i in range(10):
        jx, jy = (i + rng.uniform(0.1, 0.9)) * W / 10, rng.uniform(14, 36)
        t0, d = rng.randrange(NLIFE), rng.choice((1, -1))
        span, high = rng.uniform(12, 18), rng.uniform(9, 13)
        for k in range(30):
            a = frames[(t0 + k) % NLIFE]
            if k < 9:
                u = k / 8.0
                x = jx + d * u * span
                y = jy - high * 4 * u * (1 - u)
                tilt = 1 if u > 0.55 else (-1 if u < 0.45 else 0)
                for q in range(5):
                    _px(a, x - q * d, y + (q * tilt) // 2, body[q])
                    if q in (1, 2):
                        _px(a, x - q * d, y + (q * tilt) // 2 + 1, 'fire3' if i % 2 else 'stone2')
                _px(a, x - 5 * d, y + (5 * tilt) // 2 - 1, body[4])
                _px(a, x - 5 * d, y + (5 * tilt) // 2 + 1, body[4])
            if k in (0, 1, 2, 8, 9, 10):
                sx = jx if k < 4 else jx + d * span
                kk = k if k < 4 else k - 8
                for q in range(-3, 4):
                    _px(a, sx + q, jy - max(0, (3 - abs(q)) * (2 - kk)) - 1, 'white' if abs(q) < 2 else 'cloud3')
            if k >= 2:
                for (sx, k0) in ((jx, 2), (jx + d * span, 10)):
                    if k >= k0:
                        rr = 1.5 + (k - k0) * 0.9
                        al = int(220 * (1 - (k - k0) / 20.0))
                        if al > 0:
                            dx_ = ((xx - sx + W / 2) % W - W / 2) / rr
                            m = np.abs(np.hypot(dx_, (yy - jy) / (rr * 0.3)) - 1) < 0.1
                            m &= a[..., 3] == 0
                            a[m & (dx_ < 0)] = (*PAL['cloud2'], al)
                            a[m & (dx_ >= 0)] = (*PAL['haze3'], al)
    # mandarin ducks: drake and duck, side by side, their wakes spreading behind
    for i in range(2):
        cx, cy = rng.uniform(0, W), rng.uniform(16, 32)
        rx, ry = rng.uniform(50, 90), rng.uniform(3, 6)
        for f in range(NLIFE):
            t = 2 * math.pi * f / NLIFE + i * 2
            for k, lag in enumerate((0.0, 0.12)):
                tt = t - lag
                x, y = cx + rx * math.cos(tt), cy + ry * math.sin(tt) + k * 2
                d = -1 if math.sin(tt) > 0 else 1
                a = frames[f]
                bob = 1 if (f // 6 + k) % 2 else 0
                for j in range(1, 10):                               # the V of the wake
                    al = max(0, 170 - j * 16)
                    _px(a, x - (j + 3) * d, y + 1 + j // 2, 'cloud2' if j < 4 else 'haze3', al, under=True)
                    _px(a, x - (j + 3) * d, y + 1 - j // 4, 'haze3', al - 30, under=True)
                t_ = A.DRAKE if k == 0 else A.DUCK
                _put(a, t_ if d > 0 else t_.flipped(), x, y - 2 + bob)
                for q in range(-3, 3):                                 # the dark line where it sits in the water
                    _px(a, x + q, y + 1 + bob, 'water0', 200)
    return frames, (0, LAKE_Y)


BIRD_COL = dict(sparrow=('wood2', 'wood1', 'wood0', 'wood0'), swallow=('indigo1', 'indigo0', 'indigo0', 'ink'),
                egret=('white', 'cloud2', 'cloud1', 'cloud3'))


def _bird(a, x, y, pose, kind, poses):
    rows = poses[pose]
    w_, d_, t_, b_ = BIRD_COL[kind]
    ox, oy = len(rows[0]) // 2, len(rows) // 2
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch != '.':
                _px(a, x + c - ox, y + r - oy, {'w': w_, 'd': d_, 't': t_, 'b': b_}[ch])


def _flock(frames, rng, kind, n, x0, y0, spread, poses, path=None, beat=6, glide=False, shape='cloud', big=False):
    N = len(frames)
    if shape == 'line':
        offs = [(-k * spread + rng.uniform(-2, 2), rng.uniform(-2, 2) + k * 0.6) for k in range(n)]
    else:
        offs = []
        gap = 9 if big else 6
        tries = 0
        while len(offs) < n and tries < n * 200:
            tries += 1
            o = (rng.gauss(0, spread), rng.gauss(0, spread * 0.45))
            if all((o[0] - q[0]) ** 2 + ((o[1] - q[1]) * 1.6) ** 2 >= gap * gap for q in offs):
                offs.append(o)
    cyc = ['up', 'high', 'level', 'down', 'level', 'high']
    gl = ['high', 'high', 'high', 'level', 'level', 'high']
    ph = [rng.randrange(beat * 6) for _ in range(n)]
    wob = [(rng.uniform(0, 6.3), rng.uniform(0.6, 1.8)) for _ in range(n)]
    for f in range(N):
        if path:
            cx, cy = path(f)
        else:
            cx = x0 + W * f / N
            cy = y0 + 4 * math.sin(2 * math.pi * f / N * 2 + x0)
        br = 1 + 0.18 * math.sin(2 * math.pi * f / N * 3 + x0)
        for k, (dx, dy) in enumerate(offs):
            w0, wa = wob[k]
            x = cx + dx * (br if shape == 'cloud' else 1) + wa * math.sin(2 * math.pi * f / 24 + w0)
            y = cy + dy * (br if shape == 'cloud' else 1) + wa * 0.7 * math.cos(2 * math.pi * f / 36 + w0)
            seq = gl if glide else cyc
            _bird(frames[f], x, y, seq[((f + ph[k]) // max(1, beat // 2)) % 6], kind, poses)


def birds():
    """Swallows wheeling low over the water, small birds crossing, a line of egrets gliding by.
    NBIRD frames, a band (0, BIRDS_Y, W, BIRDS_H)."""
    frames = [np.zeros((BIRDS_H, W, 4), np.uint8) for _ in range(NBIRD)]
    rng = random.Random(2)

    def wheel(cx, cy, rx, ry, turns=1, phase=0.0):
        return lambda f: (cx + rx * math.sin(2 * math.pi * f / NBIRD * turns + phase),
                          cy + ry * math.sin(4 * math.pi * f / NBIRD * turns + phase) * 0.6)
    for k in range(3):
        _flock(frames, rng, 'swallow', rng.randint(6, 9), 0, 0, 12, A.SWALLOW,
               path=wheel(k * W / 3 + 100, BIRDS_H - 34, rng.uniform(60, 110), 12, turns=2, phase=k * 2), beat=4)
    _flock(frames, rng, 'egret', 6, W * 0.15, 46, 13, A.BIRD_BIG, beat=10, glide=True, shape='line', big=True)
    for k in range(2):
        _flock(frames, rng, 'sparrow', rng.randint(10, 16), k * W / 2 + 300, rng.uniform(24, 50), 13, A.BIRD_SMALL)
    return frames, (0, BIRDS_Y)


# ---------------------------------------------------------------- all of it
def all_layers():
    """(name, frames (RGBA arrays), parallax, fps or None[, (x, y) crop]) back to front."""
    import time
    t = time.time()
    sk, cl, mt = sky(), clouds(), mountains()
    above = sk.copy()
    for L in (cl, mt):
        m = L[..., 3] > 0
        above[m] = L[m]
    water = lake(above)
    fish, fo = lake_life()
    bd, bo = birds()
    print('  far layers %.1fs' % (time.time() - t))
    hl = hills()
    gd = garden()
    print('  garden %.1fs' % (time.time() - t))
    fl = bed()
    wd = wind()
    print('  all %.1fs' % (time.time() - t))
    return [('00_sky', [sk], 0.04, None), ('01_clouds', [cl], 0.08, None), ('02_mountains', [mt], 0.12, None),
            ('03_lake', water, 0.12, 6), ('04_lake_life', fish, 0.12, FPS_LIFE, fo),
            ('04_birds', bd, 0.14, FPS_LIFE, bo), ('05_hills_trees', [hl], 0.22, None),
            ('06_garden_trees', gd, 0.34, 6), ('07_flowers_close', fl, 0.62, 6), ('08_wind', wd, 0.75, 6)]


def grid_sheet(frames, max_w=4096):
    h, w = frames[0].shape[:2]
    cols = max(1, min(len(frames), max_w // w))
    rows = int(math.ceil(len(frames) / cols))
    sh = np.zeros((rows * h, cols * w, 4), np.uint8)
    for i, fr in enumerate(frames):
        r, c = divmod(i, cols)
        sh[r * h:(r + 1) * h, c * w:(c + 1) * w] = fr
    return sh, cols


def export(layers, out=OUT):
    d = os.path.join(out, 'layers', 'outside')
    os.makedirs(d, exist_ok=True)
    os.makedirs(os.path.join(out, 'parts'), exist_ok=True)
    recs = []
    for name, frames, par, fps, *off in layers:
        Image.fromarray(frames[0]).save(os.path.join(d, name + '.png'), optimize=True)
        rec = dict(name=name, file='layers/outside/%s.png' % name, parallax=par, tile_width=W, frames=len(frames),
                   w=int(frames[0].shape[1]), h=int(frames[0].shape[0]))
        if off:
            rec.update(x=off[0][0], y=off[0][1])
        if len(frames) > 1:
            sh, cols = grid_sheet(frames)
            Image.fromarray(sh).save(os.path.join(d, name + '_sheet.png'), optimize=True)
            rec.update(sheet='layers/outside/%s_sheet.png' % name, fps=fps, sheet_cols=cols, sheet_columns=cols)
        recs.append(rec)
    note = ('The window view, remade at the pack resolution: each layer tiles every 1280 px and is 360 tall; draw at '
            'screen_x = -camera_x * parallax, repeated every tile_width. Cropped layers (x, y, w, h) sit at (x, y) '
            'inside each tile. Sheets are grids: frames left to right, sheet_cols to a row, rows top to bottom. '
            'Summer only. Built by generator/remake_outside.py.')
    with open(os.path.join(out, 'parts', 'outside.json'), 'w') as fh:
        json.dump(dict(part='outside', note=note, layers=recs), fh, indent=1)
    return recs


# ---------------------------------------------------------------- checking: old against new
def _old_layers():
    """The pack's current window view, frame 0 of each layer: [(name, rgba, parallax, (x, y))]."""
    sc = json.load(open(os.path.join(ROOT, 'scene.json')))
    out = []
    for r in sc['layers']:
        if not r['file'].startswith('layers/outside/'):
            continue
        a = np.array(Image.open(os.path.join(ROOT, r['file'])).convert('RGBA'))
        out.append((r['name'], a, r['parallax'], (r.get('x', 0), r.get('y', 0))))
    return out


def _new_layers(layers, f=0):
    out = []
    for name, frames, par, fps, *off in layers:
        fr = frames[min(f, len(frames) - 1)] if fps != FPS_LIFE else frames[(f * 2) % len(frames)]
        out.append((name, fr, par, off[0] if off else (0, 0)))
    return out


def view(ls, cam_x, width=640, shell=True):
    """What the camera at cam_x sees: the outside layers in parallax, then the room shell over them."""
    cv = Image.new('RGBA', (width, H), (0, 0, 0, 255))
    for name, a, par, (ox, oy) in ls:
        im = Image.fromarray(a)
        origin = int(round(-cam_x * par)) % W - W
        x = origin
        while x < width:
            cv.alpha_composite(im, (x + ox, oy)) if x + ox >= 0 else cv.paste(im, (x + ox, oy), im)
            x += W
    if shell:
        sh = Image.open(os.path.join(ROOT, 'layers', 'room', '10_room_shell.png')).convert('RGBA')
        cv.alpha_composite(sh.crop((cam_x, 0, cam_x + width, H)))
    return cv


def compare(layers, out=OUT):
    d = os.path.join(out, 'preview', 'outside')
    os.makedirs(d, exist_ok=True)
    old = _old_layers()
    new = _new_layers(layers)
    S = 3

    def pair(a, b, path, gap=6):
        w_, h_ = a.size
        im = Image.new('RGBA', (w_ * S, (h_ * 2) * S + gap), (24, 20, 28, 255))
        im.paste(a.resize((w_ * S, h_ * S), Image.NEAREST), (0, 0))
        im.paste(b.resize((w_ * S, h_ * S), Image.NEAREST), (0, h_ * S + gap))
        im.save(path)
    # through the windows: the seating room, the bedroom's moon window
    for cam, tag, box in ((640, 'room2_window', (120, 40, 520, 230)), (1920, 'room4_moon', (150, 50, 330, 210))):
        a = view(old, cam).crop(box)
        b = view(new, cam).crop(box)
        pair(a, b, os.path.join(d, 'compare_%s_3x.png' % tag))
    # the whole view without the room, old over new, in two halves
    for i in range(2):
        a = view(old, 0, W, shell=False).crop((i * 640, 0, i * 640 + 640, 240))
        b = view(new, 0, W, shell=False).crop((i * 640, 0, i * 640 + 640, 240))
        pair(a, b, os.path.join(d, 'compare_view_%d_3x.png' % i))
    # layer by layer (a strip of each, on a neutral ground)
    strips = {'02_mountains': (60, 160), '05_hills_trees': (150, 200), '06_garden_trees': (20, 200),
              '07_flowers_close': (170, 230), '01_clouds': (60, 150)}
    om = {n: a for n, a, _, _ in old}
    nm = {n: a for n, a, _, _ in new}
    for name, (y0, y1) in strips.items():
        for x0 in (0, 640):
            a = Image.new('RGBA', (640, y1 - y0), (110, 150, 190, 255))
            b = a.copy()
            a.alpha_composite(Image.fromarray(om[name][y0:y1, x0:x0 + 640]))
            b.alpha_composite(Image.fromarray(nm[name][y0:y1, x0:x0 + 640]))
            pair(a, b, os.path.join(d, 'compare_%s_%d_3x.png' % (name, x0)))
    # the seating room window over one second of animation
    frs = []
    for f in range(12):
        frs.append(view(_new_layers(layers, f), 640).crop((120, 40, 520, 230)).resize((800, 380), Image.NEAREST)
                   .convert('RGB'))
    frs[0].save(os.path.join(d, 'window_life_new.gif'), save_all=True, append_images=frs[1:], duration=166, loop=0)


def main():
    layers = all_layers()
    recs = export(layers)
    for r in recs:
        print('  %-18s %dx%d  frames %3d  parallax %.2f%s' % (r['name'], r['w'], r['h'], r['frames'], r['parallax'],
                                                           '  at (%d, %d)' % (r['x'], r['y']) if 'x' in r else ''))
    if '--no-compare' not in sys.argv:
        compare(layers)


if __name__ == '__main__':
    main()
