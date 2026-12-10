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
    for _ in range(900):
        dd = int(r2.random() ** 1.5 * (rows - 2)) + 1
        ln = r2.randint(2, 4) + int(dd * r2.uniform(0.08, 0.22))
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
        fres = np.clip(0.9 - dd / 60.0, 0.35, 0.9)[:, None, None]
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
POINTS = [(70, 96, 186, 28), (300, 54, 183, 20), (470, 120, 188, 32), (700, 40, 182, 15), (880, 110, 187, 30),
          (1090, 70, 184, 23), (1220, 30, 181, 11)]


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
