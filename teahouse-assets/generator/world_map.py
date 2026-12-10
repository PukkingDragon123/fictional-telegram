"""The world map of Florenia: a storybook map of the whole land, 1280x720 (2x2 game screens).

Seen from above with a slight tilt, as in a hand-painted storybook or a lovingly made game
world map: the ground is flat on the screen, and everything that stands up (mountains, the
volcano, trees, houses, towers) is drawn as a little painted picture standing on its foot, so you
see its south face and it hides what is behind it. One sun, high in the upper left: west faces
warm and lit, east faces cool and violet-blue, soft long shadows to the lower right.

Layout (from the user's sketch, left to right, top to bottom):
  the volcano (huge, top left, lava spilling through a notch in its crater, smoke); the northern
  range of snow peaks with the eel cave at its foot, where the eel river starts thin, drops over a
  waterfall and joins the great river; the great river from a spring under the north-east peaks,
  widening as it winds south-west over the plain to its estuary in the bay; the curving ridge of
  round wooded mountains beside the volcano; the tea house by its lake west of the river, with tea
  rows, an orchard, the mill and the farm; Ketropolis on the east bank (the old walled town round
  its market square and clock tower, suburbs fading into patchwork farms, the works and timber
  yards on its east side); the iron road curving down from its tunnel past the station to the
  harbour; the Ashwood at the right edge (grey-violet dead spirit trees in mist, the tribe's camp,
  the felled ground where Ketropolis is logging); the coast along the bottom with its beaches,
  cliffs, the bay and the coastal bay village with its piers and lighthouse. Two regions cut off
  at the left edge stay "???" under cloud.

How it is painted:
  * like a gouache: the ground, water and every big form are painted in RGB with soft colour
    mixes (sunlit areas warm, shadows cool), glazes for light, shadow and mist, and brush strokes
    that follow the forms (line-integral convolution of noise along a direction field: grass
    along the lie of the land, water along the current or the coast, rock down the slopes);
  * each painted layer is snapped to the nearest pack colour (pixel.RAMPS + the ash_palette
    ramps, CIELAB), lone pixels are folded into their neighbours so brushwork stays and
    salt-and-pepper goes, and the crisp accents (rails, bridges, flowers, windows) are drawn on
    top straight in palette indices: no colour outside the pack is ever written;
  * outlines are inked by hand: wobbly, heavier on the shadow side, a warm rim of light inside
    the lit edge; rivers, roads, fields and walls are drawn along wobbly splines, never a ruler;
  * the fog of war is a painted bank of flat-bottomed billows per region, brushed in horizontal
    dabs, that peels back from the region's landmark when it is revealed.

Layers written to teahouse-assets/world_map/ (all 1280x720 RGBA unless noted):
  terrain.png, water/water_00..15.png (16 f, 8 fps), life/life_00..95.png (96 f, 12 fps),
  cloud_shadows.png and clouds.png (tile in x; scroll them), fog/fog_<region>.png,
  fog/reveal_<region>.png (16-frame grid cropped to the region box), regions.png (mask),
  regions.json, labels.png + labels/label_<region>.png, frame.png (parchment border), map.html,
  world_map.json (the manifest) and preview/.

    python3 world_map.py            # rebuild everything
"""
import base64
import io
import json
import math
import os
import random

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from numba import njit
from scipy.spatial import cKDTree
from skimage.color import rgb2lab
import zlib

import pixel
import ash_palette as AP  # noqa: F401  (registers the Ashwood ramps in pixel.RAMPS)
import menu_ui

W, H = 1280, 720
K = 0.72                       # tilt: screen px lifted per px of height
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'world_map')

# ====================================================================== palette (indexed)
# A few extra ramps for the map, each strung together from colours already in the pack's ramps
# (no new colours): hue-shifted rock with cool shadows and warm lights, and snow.
_P = pixel.PAL
LOCAL_RAMPS = {
    'rock': [_P['stone0'], _P['stone1'], _P['stone2'], _P['ashsoil4'], _P['ashsoil5'], _P['ashsoil6'],
             _P['paper4']],
    'snow': [_P['stone2'], _P['cloud0'], _P['cloud1'], _P['cloud2'], _P['cloud3']],
    'basalt': [_P['char0'], _P['char1'], _P['ash1'], _P['ash2'], _P['ash3'], _P['ash4'], _P['ash5']],
    'glow': [_P['blood1'], _P['blood2'], _P['fire2'], _P['fire3'], _P['fire4'], _P['fire5']],
    'fog': [_P['mist0'], _P['cloud0'], _P['cloud1'], _P['cloud2'], _P['cloud3']],
}
NAMES, PALARR, RAMP_OF = [], [], []
PI = {}
ALL_RAMPS = dict(pixel.RAMPS)
ALL_RAMPS.update(LOCAL_RAMPS)
for _r, _cols in ALL_RAMPS.items():
    for _i, _c in enumerate(_cols):
        PI[f'{_r}{_i}'] = len(NAMES)
        NAMES.append(f'{_r}{_i}')
        PALARR.append(_c)
        RAMP_OF.append((_r, _i))
PALARR = np.array(PALARR, np.uint8)
NP = len(NAMES)
STEPS = 5                       # step table covers -5..+5
STEP = np.zeros((NP, 2 * STEPS + 1), np.int16)
for _k, (_r, _i) in enumerate(RAMP_OF):
    _n = len(ALL_RAMPS[_r])
    for _s in range(-STEPS, STEPS + 1):
        STEP[_k, _s + STEPS] = PI[f'{_r}{max(0, min(_n - 1, _i + _s))}']
DARKEST = np.array([PI[f'{r}0'] for r, _ in RAMP_OF], np.int16)


def ci(name):
    return PI[name]


def stepi(idx, n):
    """Step palette indices (array or int) n along their ramps (n array or int)."""
    n = np.clip(n, -STEPS, STEPS)
    return STEP[idx, n + STEPS]


def rgba_of(idx):
    """Index image (-1 = transparent) -> RGBA uint8."""
    out = np.zeros(idx.shape + (4,), np.uint8)
    m = idx >= 0
    out[m, :3] = PALARR[idx[m]]
    out[m, 3] = 255
    return out


# ====================================================================== small utilities
def rng_of(seed):
    return np.random.default_rng(seed)


def noise(shape, sigma, seed, octaves=1):
    """Smooth value noise in [-1, 1] (gaussian-filtered white noise, a few octaves)."""
    r = rng_of(seed)
    out = np.zeros(shape)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = ndi.gaussian_filter(r.standard_normal(shape), sigma / (2 ** o), mode='wrap')
        n /= (n.std() + 1e-9)
        out += amp * n
        tot += amp
        amp *= 0.5
    out /= tot
    return np.clip(out / 2.2, -1, 1)


def catmull(pts, per=12, closed=False):
    """Catmull-Rom spline through pts -> dense (N,2) array."""
    p = np.asarray(pts, float)
    if closed:
        p = np.vstack([p[-1:], p, p[:2]])
    else:
        p = np.vstack([p[:1] * 2 - p[1:2], p, p[-1:] * 2 - p[-2:-1]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        seg = max(2, int(np.hypot(*(p2 - p1)) / 2)) if per is None else per
        for t in np.linspace(0, 1, seg, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(p[-2])
    return np.array(out)


def resample(line, spacing=1.0):
    """Polyline -> points every `spacing` px along it, plus arc length param t in [0,1]."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
    n = max(2, int(d[-1] / spacing))
    s = np.linspace(0, d[-1], n)
    x = np.interp(s, d, line[:, 0])
    y = np.interp(s, d, line[:, 1])
    return np.stack([x, y], 1), s / max(d[-1], 1e-9)


def poly_mask(pts, shape=(H, W)):
    from PIL import ImageDraw
    im = Image.new('L', (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon([tuple(map(float, p)) for p in pts], fill=1)
    return np.array(im, bool)


def line_field(line, widths=None, shape=(H, W)):
    """Distance to a polyline and the arc parameter / width of the nearest point (EDT based)."""
    pts, t = resample(np.asarray(line, float), 0.5)
    img = np.ones(shape, bool)
    tt = np.full(shape, -1.0)
    xi = np.clip(np.round(pts[:, 0]).astype(int), 0, shape[1] - 1)
    yi = np.clip(np.round(pts[:, 1]).astype(int), 0, shape[0] - 1)
    ok = (pts[:, 0] >= -0.5) & (pts[:, 0] < shape[1] - 0.5) & (pts[:, 1] >= -0.5) & (pts[:, 1] < shape[0] - 0.5)
    img[yi[ok], xi[ok]] = False
    tt[yi[ok], xi[ok]] = t[ok]
    dist, (iy, ix) = ndi.distance_transform_edt(img, return_indices=True)
    return dist, tt[iy, ix]


def poisson(mask, r, seed, k=12, limit=None):
    """Blue-noise points inside a bool mask (Bridson), min distance r."""
    rng = random.Random(seed)
    h, w = mask.shape
    cell = r / math.sqrt(2)
    gw, gh = int(w / cell) + 1, int(h / cell) + 1
    grid = -np.ones((gh, gw), int)
    pts = []
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return []
    order = list(range(len(xs)))
    rng.shuffle(order)
    seeds = order[:max(1, len(order) // int(max(1, r * r * 6)))]

    def ok(px, py):
        if not (0 <= px < w and 0 <= py < h) or not mask[int(py), int(px)]:
            return False
        gx, gy = int(px / cell), int(py / cell)
        for yy in range(max(0, gy - 2), min(gh, gy + 3)):
            for xx in range(max(0, gx - 2), min(gw, gx + 3)):
                j = grid[yy, xx]
                if j >= 0 and (pts[j][0] - px) ** 2 + (pts[j][1] - py) ** 2 < r * r:
                    return False
        return True

    def add(px, py):
        grid[int(py / cell), int(px / cell)] = len(pts)
        pts.append((px, py))
        return len(pts) - 1

    for si in seeds:
        px, py = xs[si] + rng.random(), ys[si] + rng.random()
        if not ok(px, py):
            continue
        active = [add(px, py)]
        while active:
            ai = rng.randrange(len(active))
            bx, by = pts[active[ai]]
            for _ in range(k):
                a = rng.random() * 2 * math.pi
                d = r * (1 + rng.random())
                nx, ny = bx + d * math.cos(a), by + d * math.sin(a)
                if ok(nx, ny):
                    active.append(add(nx, ny))
                    break
            else:
                active.pop(ai)
            if limit and len(pts) >= limit:
                return pts
    return pts


def dilate(m, r=1):
    if r <= 0:
        return m
    st = np.ones((2 * r + 1, 2 * r + 1), bool)
    return ndi.binary_dilation(m, st)


def erode(m, r=1):
    st = np.ones((2 * r + 1, 2 * r + 1), bool)
    return ndi.binary_erosion(m, st)


def edge_of(m):
    """Pixels of m that touch a non-m 4-neighbour."""
    e = np.zeros_like(m)
    e[1:] |= m[1:] & ~m[:-1]
    e[:-1] |= m[:-1] & ~m[1:]
    e[:, 1:] |= m[:, 1:] & ~m[:, :-1]
    e[:, :-1] |= m[:, :-1] & ~m[:, 1:]
    return e


def shifted(m, dy, dx, fill=False):
    out = np.full_like(m, fill)
    h, w = m.shape[:2]
    ys0, ys1 = max(0, dy), h + min(0, dy)
    xs0, xs1 = max(0, dx), w + min(0, dx)
    out[ys0:ys1, xs0:xs1] = m[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out


def clean_mask(m, r=1):
    """Open then close: removes 1-px spurs and pin-holes so a shape reads as a clean cluster."""
    st = ndi.generate_binary_structure(2, 1)
    m = ndi.binary_opening(m, st, iterations=r)
    return ndi.binary_closing(m, st, iterations=r)


def despeckle_idx(idx, mask=None, passes=1):
    """Index-image version of ash_palette.despeckle: a lone pixel takes its neighbours' colour."""
    a = idx.copy()
    h, w = a.shape
    for _ in range(passes):
        nb = [shifted(a, dy, dx, -2) for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))]
        same = np.zeros(a.shape, bool)
        for n in nb:
            same |= (n == a)
        lone = ~same & (a >= 0)
        if mask is not None:
            lone &= mask
        ys, xs = np.nonzero(lone)
        for y, x in zip(ys, xs):
            ks = [int(n[y, x]) for n in nb if n[y, x] >= 0]
            if len(ks) >= 3:
                best = max(set(ks), key=ks.count)
                if ks.count(best) >= 2:
                    a[y, x] = best
    return a


# ====================================================================== small helpers (kept)
WATER_N, WATER_FPS = 16, 8
LIFE_N, LIFE_FPS = 96, 12


def put(G, x, y, c, mask=None):
    x, y = int(x), int(y)
    if 0 <= x < G.shape[1] and 0 <= y < G.shape[0] and (mask is None or mask[y, x]):
        G[y, x] = c


def outline_idx(spr, steps=2, lit_steps=1, corners=False):
    """Selective outline round an index sprite: each new edge pixel is the touching colour stepped
    down its own ramp; softer on the lit (upper-left) side. Leave a 1 px clear margin."""
    a = spr
    al = a >= 0
    out = a.copy()
    nb = [(0, 1), (0, -1), (1, 0), (-1, 0)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if corners else [])
    for dy, dx in nb:
        src = shifted(a, -dy, -dx, -1)       # the neighbour at (y+dy, x+dx)
        todo = (src >= 0) & ~al & (out < 0)
        if not todo.any():
            continue
        lit = (dy, dx) in ((1, 0), (0, 1), (1, 1))
        out[todo] = stepi(src[todo], -(lit_steps if lit else steps))
    return out


def _new(w, h):
    return np.full((h, w), -1, np.int16)


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


SMOKE_TONES = {   # lit, mid, shade
    'tea': ('cloud3', 'cloud2', 'cloud1'), 'chimney': ('cloud2', 'cloud1', 'cloud0'),
    'hut': ('cloud3', 'cloud2', 'cloud1'), 'stack': ('smoke2', 'smoke1', 'smoke0'),
    'volcano': ('cloud1', 'smoke2', 'smoke1'), 'steam': ('cloud3', 'cloud3', 'cloud2'),
    'train': ('cloud3', 'cloud2', 'cloud1'), 'fire': ('smoke2', 'smoke1', 'smoke0'),
}


def puff(out, cx, cy, r, tones, dis=0.0, glow=0.0):
    """One smoke puff: lit top-left, shaded below, eaten away by an ordered dither as it fades."""
    x0, x1 = int(cx - r - 1), int(cx + r + 2)
    y0, y1 = int(cy - r - 1), int(cy + r + 2)
    xs0, ys0, xs1, ys1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if xs0 >= xs1 or ys0 >= ys1:
        return
    Y, X = np.mgrid[ys0:ys1, xs0:xs1]
    dx, dy = (X + 0.5 - cx) / max(r, 0.6), (Y + 0.5 - cy) / max(r, 0.6)
    d2 = dx * dx + dy * dy
    m = d2 <= 1.0
    if dis > 0:
        m &= BAYER[Y % 4, X % 4] >= dis
    l = -dx * 0.6 - dy * 0.7
    c = np.where(l > 0.25, ci(tones[0]), np.where(l > -0.35, ci(tones[1]), ci(tones[2])))
    if glow > 0:
        c = np.where((dy > 0.2) & (BAYER[Y % 4, X % 4] < glow), ci('glow2'), c)
    sub = out[ys0:ys1, xs0:xs1]
    if r >= 2.2 and dis < 0.3:
        rim = (d2 > 1.0) & (d2 <= (1 + 1.3 / r) ** 2) & ((dx + dy) > -0.2)
        sub[rim] = stepi(ci(tones[2]), -1)
    sub[m] = c[m]


def smoke_column(out, f, x, y, kind, seed, n=LIFE_N):
    rnd = random.Random(seed)
    if kind == 'volcano':
        T, L, rise, wind, r0, r1 = 12, 96, 1.25, 0.42, 4.0, 13.0
    elif kind == 'stack':
        T, L, rise, wind, r0, r1 = 12, 44, 0.6, 0.4, 1.6, 4.2
    elif kind == 'steam':
        T, L, rise, wind, r0, r1 = 16, 24, 0.4, 0.15, 1.0, 2.4
    elif kind == 'train':
        T, L, rise, wind, r0, r1 = 4, 16, 0.5, 0.3, 1.0, 3.0
    else:
        T, L, rise, wind, r0, r1 = 16, 32, 0.45, 0.3, 1.0, 2.6
    ph = rnd.randrange(T)
    tones = SMOKE_TONES.get(kind, SMOKE_TONES['chimney'])
    ages = sorted(((f - k * T - ph) % n, k) for k in range(n // T))[::-1]
    for age, k in ages:
        if age >= L:
            continue
        a = age / L
        pr = random.Random(seed * 7919 + k)
        sz = pr.uniform(0.7, 1.3)
        lat = pr.uniform(-1, 1) * (5.0 if kind == 'volcano' else 0.8)
        rs = pr.uniform(0.8, 1.15)
        wob = math.sin(age * 0.18 + k * 1.7) * (0.6 + a * 2.5)
        px = x + lat * (0.4 + a) + wind * age * (0.4 + 1.2 * a) + wob
        py = y - rise * rs * age * (1 - 0.3 * a)
        r = (r0 + (r1 - r0) * math.sqrt(min(a, 0.7) / 0.7)) * sz
        if a > 0.7:
            r *= 1 - (a - 0.7) / 0.3 * 0.55
        dis = max(0.0, (a - 0.82) / 0.18)
        glow = 0.5 * max(0.0, 1 - age / 10) if kind == 'volcano' else 0.0
        puff(out, px, py, r, tones, dis * 1.05, glow)
        if kind in ('volcano', 'stack') and r > 3:
            for j in range(3 if kind == 'volcano' else 2):
                ang = pr.uniform(-2.7, -0.4) + 0.15 * math.sin(age * 0.1 + j)
                rr_ = r * pr.uniform(0.42, 0.58)
                puff(out, px + math.cos(ang) * r * 0.62, py + math.sin(ang) * r * 0.55, rr_, tones, dis * 1.05)


def draw_px(out, pts, c):
    for (x, y) in pts:
        put(out, x, y, c)


BIRD = {0: [(-2, -1), (-1, 0), (0, 0), (1, 0), (2, -1)], 1: [(-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0)],
        2: [(-2, 1), (-1, 0), (0, 0), (1, 0), (2, 1)], 3: [(-1, -1), (0, 0), (1, -1)]}


# ====================================================================== geometry (from the sketch)
COAST = [(-12, 598), (40, 603), (100, 613), (160, 623), (205, 633), (262, 643), (318, 655),
         (372, 657), (412, 642), (444, 620), (484, 602), (532, 594), (582, 599), (622, 614),
         (652, 636), (690, 652), (742, 655), (792, 646), (842, 641), (892, 649), (936, 660),
         (968, 650), (994, 632), (1026, 628), (1058, 642), (1104, 660), (1158, 668), (1214, 656),
         (1292, 640)]
# stretches of coast that are cliffs (x ranges), the rest is beach
CLIFFS = [(-20, 120), (962, 1072), (1150, 1300)]

# the great river: a spring at the foot of the north-east peaks, down through the hills, joined by
# the eel river, meandering south-west over the plain to its estuary in the bay
GREAT_RIVER = [(890, 52), (878, 68), (860, 82), (834, 96), (806, 108), (780, 122), (756, 138),
               (730, 154), (708, 172), (692, 194), (680, 216), (670, 238), (661, 260), (653, 281),
               (650, 300), (653, 322), (646, 344), (630, 361), (610, 375), (594, 392), (572, 403),
               (546, 405), (524, 413), (508, 429), (490, 444), (466, 451), (444, 459), (427, 473),
               (410, 489), (387, 498), (363, 507), (342, 522), (320, 537), (300, 552), (286, 570),
               (275, 590), (262, 605), (252, 622), (246, 642), (241, 668)]
# width (px) against arc length in px from the spring; the eel river joins at the junction
GR_WIDTH_UP = [(0, 1.4), (40, 2.4), (140, 4.0), (300, 5.6), (380, 6.2)]
GR_WIDTH_DOWN = [(0, 8.4), (200, 10.0), (420, 12.0), (560, 13.5), (620, 16.0)]

EEL_RIVER = [(431, 152), (438, 164), (452, 176), (472, 184), (494, 188), (512, 193), (520, 199),
             (524, 214), (536, 226), (558, 236), (584, 249), (608, 265), (628, 280), (643, 293),
             (652, 300)]
EEL_WIDTH = [(0.0, 1.8), (0.3, 2.6), (0.45, 3.0), (0.55, 3.6), (1.0, 5.4)]
FALLS = (522, 199, 522, 214)            # the eel river's waterfall: top (x, y) -> foot (x, y)
LEDGE = [(470, 204), (492, 196), (512, 200), (532, 199), (556, 196), (580, 206)]

# the tea house's lake (fed by a brook from the foothills) and the stream from it to the river
LAKE = (206, 424, 44, 21)               # cx, cy, rx, ry
BROOK = [(184, 352), (190, 366), (196, 380), (201, 394), (205, 408)]
STREAM = [(246, 428), (262, 434), (282, 440), (306, 444), (330, 449), (352, 455), (374, 463),
          (396, 472), (414, 479), (424, 478)]

TEAHOUSE = (206, 470)                   # ground position of the house's front centre
MILL = (318, 447)
WINDMILL = (538, 528)
FARM = (494, 376)
PASTURE = [(500, 362), (552, 356), (562, 384), (510, 392)]
STONES = (392, 352)
SHRINE = (270, 520)
SHELTER = (246, 330)                    # the volcano's winter refuge by the hot springs
CAVE = (431, 146)
LIGHTHOUSE = (1018, 624)
TUNNEL = (1106, 122)
STATION = (1078, 436)
CAMP = (1236, 404)                      # the Ashwood tribe's clearing
LOGGING = (1150, 300)

VOLCANO = dict(cx=122, cy=188, R=156, H=150, crater=22)

# mountains: (x, base y, height, half width, kind)  'snow' peak, 'rock' peak, 'round' dome, 'hill'
MOUNTAINS = [
    # the northern range behind the cave: a back row of big peaks, a front row, then foothills
    (24, 70, 78, 40, 'snow'), (92, 60, 66, 34, 'snow'), (168, 72, 84, 42, 'snow'),
    (220, 96, 64, 36, 'snow'), (262, 116, 74, 40, 'snow'), (306, 98, 92, 46, 'snow'), (356, 94, 98, 48, 'snow'),
    (414, 108, 104, 50, 'snow'), (474, 96, 90, 46, 'snow'), (530, 108, 82, 44, 'snow'),
    (588, 96, 96, 48, 'snow'), (644, 110, 78, 42, 'snow'), (702, 94, 88, 46, 'snow'),
    (760, 70, 72, 40, 'snow'), (818, 74, 70, 38, 'snow'),
    (284, 150, 50, 34, 'rock'), (334, 146, 60, 38, 'rock'), (382, 156, 48, 32, 'rock'),
    (480, 150, 54, 36, 'rock'), (568, 156, 56, 36, 'rock'), (622, 160, 48, 32, 'rock'),
    (672, 152, 52, 34, 'rock'), (724, 130, 48, 32, 'rock'),
    (308, 176, 28, 24, 'hill'), (356, 180, 24, 22, 'hill'), (606, 182, 24, 22, 'hill'),
    (654, 180, 26, 24, 'hill'), (704, 166, 26, 24, 'hill'), (552, 180, 22, 20, 'hill'),
    # east of the river: the range the iron road tunnels through
    (874, 62, 66, 36, 'snow'), (942, 80, 80, 44, 'snow'), (1000, 64, 74, 40, 'snow'),
    (1056, 88, 82, 44, 'snow'), (1162, 74, 78, 42, 'snow'), (1222, 92, 72, 40, 'snow'),
    (1274, 72, 66, 36, 'snow'), (1110, 126, 62, 36, 'rock'),
    (904, 112, 44, 30, 'rock'), (970, 128, 50, 32, 'rock'), (1030, 134, 46, 30, 'rock'),
    (1170, 134, 48, 30, 'rock'), (1228, 140, 42, 28, 'rock'),
    # the curving ridge of round mountains beside the volcano (the sketch's arches)
    (300, 300, 50, 40, 'round'), (346, 270, 60, 44, 'round'), (402, 252, 58, 44, 'round'),
    (458, 262, 54, 42, 'round'), (510, 284, 46, 38, 'round'), (554, 310, 36, 32, 'round'),
    (330, 330, 30, 28, 'round'), (424, 318, 32, 30, 'round'), (486, 326, 26, 26, 'round'),
    (376, 310, 36, 32, 'round'),
    # foothills behind the tea house lake
    (136, 382, 30, 30, 'round'), (186, 372, 36, 32, 'round'), (244, 384, 26, 26, 'round'),
    (96, 400, 22, 24, 'round'),
    # wooded hills north of Ketropolis
    (790, 196, 20, 34, 'hill'), (868, 172, 26, 38, 'hill'), (946, 172, 28, 38, 'hill'),
    (1004, 214, 20, 32, 'hill'),
    # hills in the west (under the fog)
    (40, 470, 22, 34, 'hill'), (72, 536, 16, 28, 'hill'),
]

# Ketropolis: the walled old town round the market square, suburbs, farms and the works
CITY = [(652, 300), (700, 286), (770, 288), (840, 300), (906, 294), (980, 310), (1040, 332),
        (1052, 402), (1046, 480), (1020, 538), (950, 560), (870, 566), (800, 556), (730, 540),
        (682, 512), (646, 474), (628, 438), (640, 400), (652, 352)]
TOWN = (852, 424, 112, 82)              # the old town wall: centre, radii
SQUARE = (852, 430, 20, 13)             # the market square
CLOCK = (852, 412)
TEMPLE = (900, 382)
GATES = {'w': (744, 442), 's': (830, 504), 'e': (962, 436), 'n': (860, 343)}
WORKS = [(968, 330), (1040, 340), (1060, 410), (1052, 470), (990, 480), (972, 400)]
CITY_MILL = (654, 352)                  # the watermill on the great river

# roads (points, kind): 'road' 4 px cart road, 'path' 2 px footpath. Every one ends at a place,
# a junction, a bridge or the map edge.
ROADS = [
    # tea house -> over the stream -> the great river bridge -> Ketropolis west gate
    ([(212, 478), (240, 484), (272, 490), (304, 496), (336, 499), (364, 498), (390, 494),
      (410, 488), (428, 480), (452, 470), (482, 461), (516, 455), (552, 450), (590, 447),
      (628, 445), (668, 444), (706, 443), (744, 442)], 'road'),
    # Ketropolis south gate -> the coastal bay village
    ([(830, 504), (824, 530), (812, 556), (798, 580), (786, 604), (780, 622)], 'road'),
    # Ketropolis east gate -> the station -> north along the iron road to the logging camp
    ([(962, 436), (990, 438), (1020, 440), (1052, 440), (1074, 440)], 'road'),
    ([(1074, 440), (1088, 420), (1094, 396), (1108, 372), (1124, 346), (1140, 322),
      (1150, 306)], 'road'),
    # the village east along the shore to the lighthouse
    ([(780, 622), (812, 620), (846, 616), (880, 620), (914, 626), (944, 628), (972, 620),
      (996, 616), (1012, 620)], 'path'),
    # tea house round the lake and up to the volcano's refuge
    ([(200, 466), (172, 458), (152, 446), (144, 428), (150, 408), (168, 394), (192, 386),
      (214, 372), (230, 356), (242, 340)], 'path'),
    # Ketropolis north gate -> along the river -> over the eel river -> up to the cave
    ([(860, 343), (842, 322), (808, 304), (770, 296), (734, 290), (704, 284), (680, 272),
      (668, 258)], 'path'),
    ([(668, 258), (646, 250), (622, 246), (598, 238), (572, 226), (548, 214), (534, 206),
      (510, 206), (488, 200), (466, 190), (450, 176), (442, 164), (438, 158)], 'path'),
    # tea house to the beach and its jetty
    ([(214, 484), (220, 510), (214, 540), (206, 570), (202, 600), (204, 616)], 'path'),
    # tea house west into the unknown
    ([(152, 446), (118, 456), (84, 464), (48, 472), (12, 478), (-6, 480)], 'path'),
    # the farm lane: from the road over the field to the windmill
    ([(552, 450), (546, 470), (542, 492), (540, 516)], 'path'),
    # the farm lane north: from the tea house road over the stream, up the west bank to the farm
    ([(390, 494), (396, 480), (404, 462), (418, 444), (436, 426), (456, 408), (474, 394),
      (490, 384)], 'path'),
    # the shore path from the river mouth round the bay to the village
    ([(268, 622), (300, 640), (338, 646), (376, 646), (408, 632), (440, 612), (476, 596),
      (520, 588), (566, 590), (606, 600), (640, 616), (672, 634), (708, 640), (744, 636),
      (780, 622)], 'path'),
    # the mill lane from the tea house road
    ([(304, 496), (308, 476), (314, 458)], 'path'),
]

# the iron road: out of the tunnel, curving south past the depot and the station, then west to
# the harbour
RAIL = [(1106, 120), (1100, 150), (1090, 186), (1084, 224), (1088, 262), (1100, 298),
        (1110, 334), (1108, 372), (1096, 408), (1088, 440), (1090, 476), (1088, 512),
        (1074, 548), (1052, 578), (1024, 598), (996, 608), (966, 612)]

# region rough polygons (refined against the river, coast and sea, then cleaned)
REGION_POLY = {
    'volcano': [(-2, -2), (250, -2), (266, 100), (258, 196), (274, 300), (262, 352), (180, 372),
                (110, 352), (-2, 352)],
    'cave': [(250, -2), (720, -2), (742, 60), (690, 140), (600, 164), (520, 180), (440, 186),
             (360, 182), (300, 196), (258, 196), (266, 100)],
    'eel_river': [(258, 196), (300, 196), (360, 182), (440, 186), (520, 180), (600, 164),
                  (690, 140), (660, 250), (612, 340), (540, 352), (450, 346), (370, 364),
                  (300, 376), (262, 352), (274, 300)],
    'tea_house': [(110, 352), (180, 372), (262, 352), (300, 376), (370, 364), (450, 346),
                  (540, 352), (612, 340), (560, 420), (420, 500), (320, 580), (262, 640),
                  (160, 628), (112, 580)],
    'ra': [(-2, 352), (110, 352), (112, 580), (-2, 580)],
    'ning': [(-2, 580), (112, 580), (160, 628), (262, 640), (250, 722), (-2, 722)],
    'ketropolis': [(742, 60), (760, -2), (1060, -2), (1060, 574), (960, 586), (820, 584),
                   (720, 560), (640, 522), (560, 520), (520, 470), (612, 340), (660, 250),
                   (690, 140)],
    'coastal_bay_village': [(420, 590), (470, 520), (560, 520), (640, 522), (720, 560),
                            (820, 584), (960, 586), (1060, 574), (1060, 640), (1040, 690),
                            (900, 700), (700, 692), (600, 650), (480, 640)],
    'iron_roads': [(1060, -2), (1172, -2), (1172, 660), (1060, 640)],
    'ashwood': [(1172, -2), (1282, -2), (1282, 722), (1150, 722), (1172, 660)],
}

REGIONS = [
    # id, name, state, landmark
    ('tea_house', 'Tea House', 'discovered', TEAHOUSE),
    ('great_river', 'Great River', 'discovered', (566, 409)),
    ('bay', 'Bay', 'discovered', (520, 650)),
    ('ketropolis', 'Ketropolis', 'partial', (852, 424)),
    ('coastal_bay_village', 'Coastal Bay Village', 'partial', (840, 628)),
    ('iron_roads', 'Iron Roads', 'partial', (1090, 330)),
    ('volcano', 'Volcano', 'hidden', (118, 70)),
    ('cave', 'Cave', 'hidden', CAVE),
    ('eel_river', 'Eel River', 'hidden', (522, 206)),
    ('ashwood', 'Ashwood Forest', 'hidden', CAMP),
    ('ra', '???', 'hidden', (52, 460)),
    ('ning', '???', 'hidden', (90, 660)),
]
REGION_IDS = [r[0] for r in REGIONS]


def interp_w(table, t):
    ts, ws = zip(*table)
    return np.interp(t, ts, ws)




# ====================================================================== the paint box
# The map is painted like a gouache: in RGB, with soft colour mixes, glazes of light and shadow
# and brush strokes that follow the forms (line-integral convolution of noise along a direction
# field). Each painted layer is then snapped to the nearest pack colour (CIELAB), lone pixels are
# folded into their neighbours, and the crisp accents are drawn on top straight in palette
# indices. No colour outside the pack is ever written.
def P(name):
    return PALARR[PI[name]].astype(np.float32)


def cols(*names):
    return [P(n) for n in names]


QEXCLUDE = ('alien', 'scarlet', 'gloss', 'pong', 'night', 'ink')
_QPAL = {}
LABPAL = rgb2lab(PALARR[None].astype(float) / 255)[0]


def _qpal(only=None, exclude=QEXCLUDE):
    idx, seen = [], set()
    for k, (r, i) in enumerate(RAMP_OF):
        if r in LOCAL_RAMPS or (only is None and r in exclude) or (only is not None and r not in only):
            continue
        c = tuple(int(v) for v in PALARR[k])
        if c in seen:
            continue
        seen.add(c)
        idx.append(k)
    idx = np.array(idx, np.int16)
    return idx, cKDTree(LABPAL[idx])


def quantize(rgb, only=None):
    """RGB (any shape ..x3, 0..255) -> nearest pack colour index (CIELAB)."""
    key = tuple(only) if only else None
    if key not in _QPAL:
        _QPAL[key] = _qpal(only)
    idx, tree = _QPAL[key]
    sh = rgb.shape[:-1]
    lab = rgb2lab(np.clip(rgb, 0, 255).reshape(-1, 1, 3) / 255.0).reshape(-1, 3)
    _, i = tree.query(lab)
    return idx[i].reshape(sh)


def despeckle(a, mask=None, passes=2):
    """A pixel that shares its colour with none of its 4 neighbours takes the nearest-coloured
    neighbour's colour: brushwork stays, salt-and-pepper goes."""
    a = a.copy()
    for _ in range(passes):
        nb = np.stack([shifted(a, dy, dx, -1) for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))])
        lone = ~(nb == a[None]).any(0) & (a >= 0)
        if mask is not None:
            lone &= mask
        if not lone.any():
            break
        ys, xs = np.nonzero(lone)
        cand = nb[:, ys, xs]
        d = ((LABPAL[np.maximum(cand, 0)] - LABPAL[a[ys, xs]][None]) ** 2).sum(-1)
        d[cand < 0] = 1e9
        a[ys, xs] = cand[np.argmin(d, 0), np.arange(len(ys))]
    return a


def ramp(stops, v):
    """Paint along a list of RGB stops by v in [0, 1] (array) -> (..., 3)."""
    st = np.array(stops, np.float32)
    v = np.clip(v, 0, 1) * (len(st) - 1)
    i = np.minimum(v.astype(int), len(st) - 2)
    f = (v - i)[..., None]
    return st[i] * (1 - f) + st[i + 1] * f


def mix(a, b, t):
    t = np.asarray(t, np.float32)
    if t.ndim and t.shape[-1:] != (3,):
        t = t[..., None]
    return a * (1 - t) + b * t


def glaze(rgb, mask_alpha, col):
    """Lay a transparent wash of col over rgb, alpha per pixel."""
    a = np.clip(mask_alpha, 0, 1)[..., None]
    return rgb * (1 - a) + np.asarray(col, np.float32) * a


SHADOW_TINT = np.array([0.50, 0.55, 0.80], np.float32)   # shadows go cool and violet-blue


def shade_glaze(rgb, a):
    """A soft cast shadow: multiply toward cool blue-violet by a (0..1)."""
    a = np.clip(a, 0, 1)[..., None]
    return rgb * (1 - a + a * SHADOW_TINT)


@njit(cache=True)
def _lic(tex, vx, vy, L):
    h, w = tex.shape
    out = np.empty((h, w))
    for y in range(h):
        for x in range(w):
            s = tex[y, x]
            n = 1.0
            for d in range(2):
                sg = 1.0 if d == 0 else -1.0
                px = x + 0.5
                py = y + 0.5
                for k in range(L):
                    ix = int(px)
                    iy = int(py)
                    px += sg * vx[iy, ix]
                    py += sg * vy[iy, ix]
                    if px < 0 or py < 0 or px >= w or py >= h:
                        break
                    s += tex[int(py), int(px)]
                    n += 1.0
            out[y, x] = s / n
    return out


def strokes(vx, vy, L=4, seed=0, chunk=1):
    """Brush-stroke texture (zero mean, unit std): noise smeared along the direction field."""
    h, w = vx.shape
    r = rng_of(seed)
    tex = r.random(((h + chunk - 1) // chunk, (w + chunk - 1) // chunk))
    if chunk > 1:
        tex = np.repeat(np.repeat(tex, chunk, 0), chunk, 1)
    tex = tex[:h, :w]
    s = _lic(np.ascontiguousarray(tex), np.ascontiguousarray(vx, dtype=np.float64),
             np.ascontiguousarray(vy, dtype=np.float64), L)
    return (s - s.mean()) / (s.std() + 1e-9)


def dir_field(theta):
    return np.cos(theta), np.sin(theta)


def norm_field(vx, vy, fx=1.0, fy=0.0):
    n = np.hypot(vx, vy)
    small = n < 1e-6
    vx = np.where(small, fx, vx / np.maximum(n, 1e-9))
    vy = np.where(small, fy, vy / np.maximum(n, 1e-9))
    return vx, vy


def dabs(mask, rate, seed):
    """Random sparse dab positions inside a mask."""
    r = rng_of(seed)
    return mask & (r.random(mask.shape) < rate)


_GLZ = {}


def glaze_table(col, a):
    """Index -> index after a wash of col at alpha a (for glazing already-quantised art)."""
    key = (tuple(np.asarray(col, int)), round(a, 3))
    if key not in _GLZ:
        m = PALARR.astype(np.float32) * (1 - a) + np.asarray(col, np.float32) * a
        _GLZ[key] = quantize(m[None])[0].astype(np.int16)
    return _GLZ[key]


_SHT = {}


def shade_table(a):
    if a not in _SHT:
        m = PALARR.astype(np.float32) * (1 - a + a * SHADOW_TINT)
        _SHT[a] = quantize(m[None])[0].astype(np.int16)
    return _SHT[a]


# ====================================================================== lines and masks
def wobble_line(pts, seed, amp=0.6, sigma=10, spacing=0.5, per=None):
    """A hand-drawn line: Catmull-Rom through pts, then nudged sideways by a slow random wobble."""
    line = catmull(pts, per=per)
    line, _ = resample(line, spacing)
    tan = np.gradient(line, axis=0)
    tan /= np.hypot(tan[:, 0], tan[:, 1])[:, None] + 1e-9
    nrm = np.stack([-tan[:, 1], tan[:, 0]], 1)
    wv = ndi.gaussian_filter1d(rng_of(seed).normal(0, 1, len(line)), sigma)
    wv *= amp / (wv.std() + 1e-9)
    return line + nrm * wv[:, None]


def line_info(line, shape=(H, W), smooth=20):
    """Distance to a polyline with, per pixel, the nearest sample's index; plus per-sample arc
    length, unit tangent and signed curvature."""
    pts, t = resample(np.asarray(line, float), 0.5)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    s = np.r_[0, np.cumsum(seg)]
    sp = ndi.gaussian_filter1d(pts, 4, axis=0, mode='nearest')
    d1 = np.gradient(sp, axis=0)
    d2 = np.gradient(d1, axis=0)
    sp_n = np.hypot(d1[:, 0], d1[:, 1]) + 1e-9
    tan = d1 / sp_n[:, None]
    curv = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / sp_n ** 3
    curv = ndi.gaussian_filter1d(curv, smooth, mode='nearest')
    img = np.ones(shape, bool)
    ki = np.full(shape, -1, np.int32)
    xi = np.round(pts[:, 0] - 0.5).astype(int)
    yi = np.round(pts[:, 1] - 0.5).astype(int)
    ok = (xi >= 0) & (xi < shape[1]) & (yi >= 0) & (yi < shape[0])
    img[yi[ok], xi[ok]] = False
    ki[yi[ok], xi[ok]] = np.nonzero(ok)[0]
    dist, (iy, ix) = ndi.distance_transform_edt(img, return_indices=True)
    return dict(d=dist, i=ki[iy, ix], pts=pts, s=s, tan=tan, curv=curv, len=s[-1])


def side_of(info, yy, xx):
    """+1 / -1: which side of the line each pixel lies on (left of the tangent = +1)."""
    i = info['i']
    p = info['pts'][i]
    tg = info['tan'][i]
    cr = tg[..., 0] * (yy + 0.5 - p[..., 1]) - tg[..., 1] * (xx + 0.5 - p[..., 0])
    return np.where(cr >= 0, 1.0, -1.0)


def build_masks():
    """Sea, rivers, lake, land, roads and the distance fields everything else is laid out with."""
    M = {}
    yy, xx = np.mgrid[0:H, 0:W]
    M['yy'], M['xx'] = yy, xx
    coast = catmull(COAST, per=24)
    coast, _ = resample(coast, 1.0)
    wob = ndi.gaussian_filter1d(rng_of(3).normal(0, 1, len(coast)), 5)
    wob = wob / wob.std() * 1.6 + ndi.gaussian_filter1d(rng_of(4).normal(0, 1, len(coast)), 1.5) * 0.9
    coast[:, 1] += wob
    sea = poly_mask(list(map(tuple, coast)) + [(1300, 740), (-20, 740)])
    M['coast_line'] = coast
    # the great river: thin at its spring, wider downstream, much wider again once the eel river
    # has joined, opening into an estuary
    gl = wobble_line(GREAT_RIVER, 11, amp=0.7)
    gi = line_info(gl)
    s = gi['s']
    j = int(np.argmin(np.hypot(gi['pts'][:, 0] - 650, gi['pts'][:, 1] - 300)))
    sj = s[j]
    wv = np.where(s < sj, interp_w(GR_WIDTH_UP, s), interp_w(GR_WIDTH_DOWN, s - sj))
    wv = ndi.gaussian_filter1d(wv, 8, mode='nearest')
    wv += np.clip(s - (s[-1] - 46), 0, None) * 0.42          # the estuary flares
    gi['w'] = wv
    gw = wv[gi['i']] * (1 + 0.07 * noise((H, W), 10, 12))
    river = gi['d'] < gw / 2
    el = wobble_line(EEL_RIVER, 13, amp=0.45)
    ei = line_info(el)
    ei['w'] = interp_w(EEL_WIDTH, ei['s'] / ei['len'])
    eel = ei['d'] < ei['w'][ei['i']] / 2 + 0.05
    bl = wobble_line(BROOK, 14, amp=0.4)
    bi = line_info(bl)
    bi['w'] = np.linspace(1.4, 2.2, len(bi['s']))
    brook = bi['d'] < bi['w'][bi['i']] / 2
    sl = wobble_line(STREAM, 15, amp=0.5)
    si = line_info(sl)
    si['w'] = np.linspace(2.8, 3.6, len(si['s']))
    stream = si['d'] < si['w'][si['i']] / 2
    cx, cy, rx, ry = LAKE
    ang = np.arctan2(yy - cy, xx - cx)
    rr = np.hypot((xx - cx) / rx, (yy - cy) / ry)
    lake = rr < 1 + 0.10 * np.sin(3 * ang + 1.2) + 0.06 * np.sin(5 * ang + 0.3) + 0.03 * noise((H, W), 4, 16)
    lake = clean_mask(lake, 1)
    river &= ~sea | (gi['d'] < 3)
    water = sea | river | eel | stream | lake | brook
    water = clean_mask(water, 1) | sea | brook
    M.update(sea=sea, river=river & water, eel=eel & water, stream=stream & water, lake=lake,
             brook=brook, water=water, land=~water, GI=gi, EI=ei, SI=si, BI=bi,
             gr_d=gi['d'], gr_t=gi['s'][gi['i']] / gi['len'], gr_w=gw, eel_d=ei['d'],
             eel_t=ei['s'][ei['i']] / ei['len'], st_d=si['d'])
    M['sea_d'] = ndi.distance_transform_edt(~sea)
    M['coast_d'] = ndi.distance_transform_edt(sea)
    M['water_d'] = ndi.distance_transform_edt(~water)
    M['city'] = poly_mask(CITY) & ~water
    cliff = np.zeros((H, W), bool)
    for a, b in CLIFFS:
        cliff |= (xx >= a) & (xx < b)
    M['cliff_zone'] = cliff
    # roads: wobbly centre lines, the width breathing a little
    road = np.zeros((H, W), bool)
    rk = np.zeros((H, W), np.int8)
    rlines = []
    for n, (pts, kind) in enumerate(ROADS):
        ln = wobble_line(pts, 40 + n, amp=0.55, sigma=8)
        inf = line_info(ln, smooth=6)
        wd = (3.6 if kind == 'road' else 2.0) + (0.5 if kind == 'road' else 0.35) * noise((H, W), 6, 50 + n)
        m = inf['d'] < wd / 2
        road |= m
        rk[m & (rk < (2 if kind == 'road' else 1))] = 2 if kind == 'road' else 1
        rlines.append((ln, kind, inf))
    M['road'] = road & ~water
    M['road_on_water'] = road & water
    M['road_kind'] = rk
    M['roads'] = rlines
    rl = wobble_line(RAIL, 60, amp=0.25, sigma=16)
    M['rail'] = line_info(rl, smooth=10)
    M['rail_d'] = M['rail']['d']
    return M


# ====================================================================== painting the ground
GRASS_WARM = ['sage2', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5', 'gold4']
GRASS_COOL = ['nleaf2', 'jade1', 'jade2', 'jade3', 'leaf3', 'leaf4', 'leaf5']
ALPINE = ['stone1', 'sage2', 'sage3', 'sage4', 'sage5', 'sage6', 'paper4']
ASHG = ['ash1', 'ashleaf1', 'ashleaf2', 'ashleaf3', 'ashleaf4', 'ashleaf5', 'mist5']
VOLC = ['char1', 'ash1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5', 'paper3']
SAND = ['hinoki0', 'hinoki1', 'hinoki2', 'hinoki3', 'hinoki4', 'hinoki5', 'paper4']
DIRT = ['wood1', 'wood2', 'wood3', 'hinoki1', 'hinoki2', 'hinoki3', 'hinoki4']
ROADC = ['wood2', 'wood3', 'hinoki1', 'hinoki2', 'hinoki3', 'hinoki4', 'hinoki5']
ROCK = ['indigo1', 'stone1', 'stone2', 'ashsoil4', 'stone3', 'ashsoil5', 'paper3', 'paper4']
SEA = ['indigo1', 'indigo2', 'sky0', 'sky1', 'sky2', 'teal3', 'sky3', 'sky4']
RIVER = ['water0', 'water1', 'sky1', 'water2', 'sky2', 'teal3', 'sky3', 'sky4']
CROP_TYPES = {   # crop: (ramp, base value, furrow period, furrow depth)
    'wheat': (['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], 0.62, 3.0, 0.16),
    'barley': (['hinoki1', 'hinoki2', 'hinoki3', 'hinoki4', 'hinoki5'], 0.60, 3.0, 0.14),
    'green': (['jade1', 'leaf2', 'leaf3', 'leaf4', 'leaf5'], 0.56, 3.0, 0.18),
    'plough': (['wood1', 'wood2', 'wood3', 'wood4', 'copper3'], 0.50, 2.6, 0.30),
    'lavender': (['indigo2', 'purp1', 'purp2', 'lilac2', 'lilac3'], 0.56, 3.0, 0.26),
    'cabbage': (['nleaf3', 'jade2', 'jade3', 'teal3', 'jade4'], 0.52, 3.4, 0.30),
    'tea': (['nleaf3', 'jade1', 'jade2', 'jade3', 'jade4'], 0.48, 4.0, 0.34),
    'meadow': (['leaf2', 'leaf3', 'leaf4', 'leaf5', 'gold4'], 0.52, 6.0, 0.05),
}
# hand-laid fields round the tea house and the farm: (polygon, crop, furrow angle in degrees)
FIELDS = [
    ([(234, 506), (296, 510), (300, 532), (288, 552), (236, 548)], 'tea', 8),
    ([(226, 554), (284, 556), (272, 584), (228, 588)], 'tea', 4),
    ([(124, 480), (196, 484), (196, 520), (128, 516)], 'orchard', 0),
    ([(122, 524), (196, 526), (192, 566), (130, 560)], 'wheat', -20),
]


def warp_mask(m, amp, sigma, seed):
    """Nudge a mask's outline by a smooth random displacement (a hand-cut edge)."""
    wx = amp * noise(m.shape, sigma, seed)
    wy = amp * noise(m.shape, sigma, seed + 1)
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    sy = np.clip(np.round(yy + wy).astype(int), 0, m.shape[0] - 1)
    sx = np.clip(np.round(xx + wx).astype(int), 0, m.shape[1] - 1)
    return m[sy, sx]


def poly_field(pts, seed):
    """A field outline drawn by hand: straight-ish sides that wobble a little."""
    return warp_mask(poly_mask(pts), 1.4, 4, seed)


def patchwork(M, zone, spacing, seed, kinds):
    """Fields that fill a stretch of farmland edge to edge, like a quilt: the land is shared
    out among scattered seed points (each field the ground nearest its seed), so neighbours
    meet along shared, slightly crooked boundaries where the hedgerows grow."""
    pts = poisson(zone, spacing, seed)
    if not pts:
        return []
    seeds = np.zeros((H, W), bool)
    for x, y in pts:
        seeds[int(y), int(x)] = True
    lab = np.full((H, W), -1, np.int32)
    _, (iy, ix) = ndi.distance_transform_edt(~seeds, return_indices=True)
    pid = np.full((H, W), -1, np.int32)
    for k, (x, y) in enumerate(pts):
        pid[int(y), int(x)] = k
    lab[zone] = pid[iy[zone], ix[zone]]
    lab = np.where(zone, warp_mask(lab, 2.0, 6, seed + 1), -1)
    r = random.Random(seed)
    out = []
    for k in range(len(pts)):
        m = erode(lab == k, 1)
        if m.sum() < 60:
            continue
        out.append((m, r.choice(kinds), r.uniform(-80, 80)))
    return out


def city_fields(M):
    """Patchwork farmland round Ketropolis outside the wall, on the shore plain, and on the
    farm plains either side of the Great River."""
    yy, xx = M['yy'], M['xx']
    cx, cy, rx, ry = TOWN
    e = np.hypot((xx - cx) / rx, (yy - cy) / ry)
    zone = M['land'] & (e > 1.32) & (e < 2.25) & ~M['road'] & (M['water_d'] > 5)
    zone &= poly_mask([(640, 470), (660, 520), (720, 560), (800, 572), (900, 576), (1000, 572),
                       (1040, 540), (1060, 500), (1060, 470), (980, 470), (940, 520), (860, 540),
                       (760, 520), (700, 480)]) | poly_mask([(700, 300), (780, 290), (860, 300),
                                                             (940, 300), (952, 330), (900, 336),
                                                             (800, 330), (720, 340), (690, 330)])
    zone &= (xx < 1060) & (M['sea_d'] > 16)
    out = patchwork(M, zone, 24, 77, ['wheat', 'barley', 'green', 'plough', 'cabbage', 'wheat',
                                      'meadow', 'lavender', 'green'])
    # the west farm plains
    keep = M['land'] & ~dilate(M['road'], 1) & (M['water_d'] > 4) & (M['sea_d'] > 14)
    for (px, py, pr) in (MILL + (18,), FARM + (26,), WINDMILL + (20,), SHRINE + (18,), STONES + (24,),
                         TEAHOUSE + (30,)):
        keep &= np.hypot(xx - px, yy - py) > pr
    keep &= ~poly_mask(PASTURE)
    w1 = warp_mask(poly_mask([(262, 372), (340, 362), (420, 366), (478, 398), (468, 424), (436, 438),
                              (404, 452), (352, 446), (300, 438), (262, 424)]), 5, 10, 781)
    w2 = warp_mask(poly_mask([(344, 540), (396, 510), (468, 466), (560, 460), (690, 464), (694, 510),
                              (636, 540), (560, 556), (470, 566), (404, 590), (352, 594)]), 5, 10, 782)
    w2 &= ~poly_mask([(574, 414), (628, 410), (646, 440), (604, 450), (576, 442)])
    kinds = ['wheat', 'barley', 'green', 'plough', 'meadow', 'wheat', 'cabbage', 'green', 'barley']
    out += patchwork(M, w1 & keep, 22, 783, kinds)
    out += patchwork(M, w2 & keep, 23, 784, kinds + ['lavender'])
    return out


def paint_field(rgb, m, crop, ang, seed, light):
    yy, xx = np.nonzero(m)
    stops, v0, per, depth = CROP_TYPES[crop]
    a = math.radians(ang)
    proj = xx * math.cos(a + math.pi / 2) + yy * math.sin(a + math.pi / 2)
    rows = np.sin(2 * math.pi * proj / per)
    r = rng_of(seed)
    v = v0 + depth * np.where(rows > 0.2, 0.5, np.where(rows < -0.4, -0.6, 0)) + 0.12 * light[yy, xx]
    v += r.normal(0, 0.03) + 0.05 * (r.random(len(xx)) < 0.04)
    rgb[yy, xx] = ramp(cols(*stops), v)
    return proj


def ground_light(M):
    """The low rolling of the land, lit from the upper left: -1 (facing away) .. 1 (facing the sun)."""
    hgt = 9 * noise((H, W), 30, 301, octaves=2) - 16 * np.exp(-M['water_d'] / 22)
    for (x, by, hh, hw, kind) in MOUNTAINS:
        if kind in ('round', 'hill'):
            hgt += hh * 0.5 * np.exp(-(((M['xx'] - x) / (hw * 1.3)) ** 2 + ((M['yy'] - by + hh * 0.2) / (hw * 0.9)) ** 2))
    gy, gx = np.gradient(ndi.gaussian_filter(hgt, 2))
    return np.clip((gx + gy) * 0.7 * 2.2, -1, 1), hgt


def paint_land(M):
    """The painted ground: meadows, highland, volcanic ash, the Ashwood's grey earth, beaches,
    cliffs and fields, with brush strokes, before any water, road or sprite."""
    yy, xx = M['yy'], M['xx']
    land = M['land']
    light, hgt = ground_light(M)
    M['light'] = light
    gy, gx = np.gradient(ndi.gaussian_filter(hgt, 3))
    # grass strokes follow the lie of the land (along the contours), leaning like "/" on the flat
    th = -0.62 + 0.42 * noise((H, W), 40, 399) + 0.25 * np.clip(light, -1, 1)
    vx, vy = dir_field(th)
    M['grass_dir'] = (vx, vy)
    s1 = strokes(vx, vy, 3, 401)
    s2 = strokes(vx, vy, 5, 402, chunk=2)
    lo = noise((H, W), 50, 403, octaves=2)
    mid = noise((H, W), 14, 404)
    hue = np.clip(0.78 + 0.7 * noise((H, W), 60, 405, octaves=2), 0.3, 1)
    v = 0.56 + 0.09 * light + 0.05 * lo + 0.03 * mid + 0.035 * s2 + 0.025 * s1
    v += np.where(s1 > 1.8, 0.06, 0) - np.where(s1 < -1.9, 0.06, 0)
    hue = np.clip(hue - 0.35 * np.clip(-light, 0, 1), 0, 1)
    rgb = mix(ramp(cols(*GRASS_COOL), v), ramp(cols(*GRASS_WARM), v), hue)
    # the highland at the foot of the northern ranges: alpine grass and scree
    hi_e = 150 + 26 * noise((W,), 30, 406)[None, :] - 22 * np.clip((xx - 790) / 60, 0, 1) - 10 * np.clip((xx - 880) / 60, 0, 1)
    hl_t = np.clip((hi_e - yy) / 30, 0, 1) * np.clip((xx - 228 + 20 * noise((H, W), 20, 417)) / 40, 0, 1)
    alp = ramp(cols(*ALPINE), v + 0.04)
    rgb = mix(rgb, alp, hl_t * 0.38)
    # volcanic ash round the volcano's foot, warm where the old flows ran
    vd = np.hypot((xx - 122) / 210, (yy - 300) / 86)
    vt = np.clip((1.12 - vd) / 0.35, 0, 1) * (1 + 0.25 * noise((H, W), 12, 407))
    vt = np.clip(vt, 0, 1)
    vol = ramp(cols(*VOLC), v - 0.06)
    rgb = mix(rgb, vol, vt)
    M['ash_soil'] = vt
    # the Ashwood: grey-violet earth, a sickly band where it meets the green
    edge_x = 1164 + 16 * noise((H,), 40, 408)[:, None] + 6 * noise((H, W), 6, 409)
    at = np.clip((xx - edge_x) / 22, 0, 1)
    ashg = ramp(cols(*ASHG), v * 0.78 - 0.06)
    violet = np.clip(noise((H, W), 26, 410), 0, 1)
    ashg = mix(ashg, P('lilac1'), violet * 0.35)
    sick = ramp(cols('ashsoil2', 'sage2', 'sage3', 'sage4', 'sage5', 'sage6'), v)
    band = np.clip(1 - np.abs(xx - edge_x + 6) / 16, 0, 1)
    rgb = mix(rgb, sick, band * 0.85)
    rgb = mix(rgb, ashg, at)
    M['ashwood'] = at > 0.5
    M['ash_t'] = at
    # fields
    flds = []
    for k, (poly, crop, ang) in enumerate(FIELDS):
        m = poly_field(poly, 500 + k) & land & ~M['road']
        flds.append((m, crop, ang))
    flds += city_fields(M)
    fm = np.zeros((H, W), bool)
    for k, (m, crop, ang) in enumerate(flds):
        m = m & ~fm
        if crop == 'orchard':
            v2 = v + 0.06
            rgb[m] = ramp(cols(*GRASS_WARM), v2[m])
        else:
            paint_field(rgb, m, crop, ang, 600 + k, light)
        fm |= m
    M['fields'] = flds
    M['field_mask'] = fm
    # hedgerows round the fields: a dark wobbly band with bushy dabs
    hedge = dilate(fm, 1) & ~fm & land & ~M['road']
    hedge &= noise((H, W), 5, 411) > -0.55
    rgb[hedge] = ramp(cols('nleaf2', 'jade1', 'leaf1', 'leaf2'), 0.35 + 0.25 * light[hedge] + 0.2 * mid[hedge])
    M['hedge'] = hedge
    # beaches and cliffs on the coast
    sea_d = M['sea_d']
    bw = 4.5 + 3.0 * noise((W,), 24, 412)[None, :]
    beach = land & (sea_d <= bw) & ~M['cliff_zone']
    sv = 0.70 - 0.35 * np.clip(1 - sea_d / 2.2, 0, 1) + 0.05 * s2 + 0.08 * lo
    rgb[beach] = ramp(cols(*SAND), sv[beach])
    # a soft dune edge where the sand meets the grass
    dune = land & ~beach & (sea_d <= bw + 2) & ~M['cliff_zone']
    rgb[dune] = mix(rgb[dune], ramp(cols(*SAND), sv[dune] + 0.05), 0.5)
    M['beach'] = beach
    # cliff faces: where the sea lies just below, the land drops in a south-facing rock face
    vdn = np.full((H, W), 99, np.int32)
    run = np.full(W, 99, np.int32)
    sea = M['sea']
    for y in range(H - 1, -1, -1):
        run = np.where(sea[y], 0, np.minimum(run + 1, 99))
        vdn[y] = run
    fh = (6 + 3 * noise((W,), 10, 413)[None, :]).astype(int)
    face = land & M['cliff_zone'] & (vdn <= fh) & (vdn >= 1)
    ft = vdn / np.maximum(fh, 1)                         # 1 at the top lip .. 0 at the sea
    vs = strokes(np.zeros((H, W)), np.ones((H, W)), 3, 414)
    strata = np.sin((yy + 2 * noise((H, W), 8, 415)) * 1.3) > 0.75
    cv = 0.28 + 0.38 * ft + 0.10 * vs + 0.05 * light - 0.10 * strata
    cv += np.where(noise((H, W), 4, 416) > 0.4, 0.08, 0)
    rgb[face] = ramp(cols(*ROCK), cv[face])
    lip = land & shifted(face, 1, 0) & ~face
    rgb[lip] = rgb[lip] * 0.7
    M['cliff_face'] = face
    M['cliff_lip'] = lip
    M['strokes'] = (s1, s2)
    M['v_ground'] = v
    return rgb


# ====================================================================== water
def paint_water(M, rgb):
    """Glazed water: depth from the shore, strokes along the current or along the coast, bank
    faces under the north banks and their shadow on the water, sand bars on the inner bends."""
    yy, xx = M['yy'], M['xx']
    sea, water = M['sea'], M['water']
    cd = M['coast_d']
    gy, gx = np.gradient(ndi.gaussian_filter(cd, 3))
    vx, vy = norm_field(-gy, gx)
    far = np.clip((cd - 8) / 16, 0, 1)
    vx, vy = norm_field(vx * (1 - far) + far, vy * (1 - far))
    sw = strokes(vx, vy, 7, 420, chunk=2)
    sf = strokes(vx, vy, 4, 421)
    lo = noise((H, W), 40, 422, octaves=2)
    cliffy = ndi.gaussian_filter(M['cliff_zone'].astype(float), 12)
    depth = np.clip(cd / (64 - 34 * cliffy), 0, 1) ** 0.65
    v = 0.80 - 0.52 * depth + 0.05 * lo + 0.05 * sw + 0.03 * sf
    v += np.where(sw > 1.6, 0.06, 0) - np.where(sw < -1.7, 0.05, 0)
    sea_rgb = ramp(cols(*SEA), v)
    # turquoise over the sandy shallows
    shallow = np.clip(1 - cd / 9, 0, 1) * (1 - cliffy)
    sea_rgb = mix(sea_rgb, P('teal3'), shallow * 0.45)
    # the river's silt plume fanning into the bay
    plume = np.exp(-(((xx - 246) / 46) ** 2 + ((yy - 672) / 26) ** 2)) * (1 + 0.4 * noise((H, W), 6, 423))
    sea_rgb = mix(sea_rgb, P('teal3') * 0.6 + P('hinoki3') * 0.4, np.clip(plume, 0, 1) * 0.5)
    rgb[sea] = sea_rgb[sea]
    # rivers, streams, the lake
    for key, info, minv in (('river', M['GI'], 0.32), ('eel', M['EI'], 0.40), ('stream', M['SI'], 0.46),
                            ('brook', M['BI'], 0.52)):
        m = M[key] & ~sea
        if not m.any():
            continue
        i = info['i']
        tg = info['tan'][i]
        s = strokes(tg[..., 0], tg[..., 1], 6, 430 + len(key), chunk=1)
        wpx = info['w'][i]
        rel = np.clip(info['d'] / np.maximum(wpx / 2, 0.5), 0, 1)
        deep = np.clip((wpx - 2) / 12, 0, 1)
        rv = minv + 0.42 * rel ** 1.4 + (1 - deep) * 0.18 + 0.05 * s + 0.03 * lo
        rv += np.where(s > 1.7, 0.08, 0)
        rgb[m] = ramp(cols(*RIVER), rv)[m]
    lake = M['lake']
    ld = ndi.distance_transform_edt(lake)
    tg = noise((H, W), 8, 440)
    s = strokes(np.ones((H, W)), 0.25 * tg, 6, 441)
    lv = 0.74 - 0.46 * np.clip(ld / 13, 0, 1) + 0.04 * s + 0.04 * lo
    rgb[lake] = ramp(cols(*RIVER), lv)[lake]
    # sand bars on the inside of the great river's bends, wider where it bends harder
    gi = M['GI']
    side = side_of(gi, yy, xx)
    k = gi['curv'][gi['i']]
    gw2 = M['gr_w'] / 2
    bwid = np.clip(np.abs(k) * 300 - 0.6, 0, 4.5) * (gi['w'][gi['i']] > 5)
    bar = (side * k > 0) & (gi['d'] > gw2 - 1.2) & (gi['d'] < gw2 + bwid * 0.8) & (bwid > 0.8) & ~sea
    bar &= (gi['d'] > gw2 - 0.2) | M['river']
    bar = clean_mask(bar, 1)
    sv = 0.62 + 0.18 * np.clip((gi['d'] - gw2) / 3, -1, 1) + 0.05 * M['strokes'][1]
    rgb[bar] = ramp(cols(*SAND), sv)[bar]
    M['sandbar'] = bar
    for key in ('river', 'water'):
        M[key] = M[key] & ~bar
    M['land'] = ~M['water']
    # the estuary: two reedy sand islands split the mouth
    isl = np.zeros((H, W), bool)
    for (ix, iy, ax, ay, ang) in ((256, 614, 4.6, 2.2, 1.1), (244, 632, 3.8, 2.0, 1.25)):
        ca, sa = math.cos(ang), math.sin(ang)
        u = ((xx - ix) * ca + (yy - iy) * sa) / ax
        w_ = (-(xx - ix) * sa + (yy - iy) * ca) / ay
        isl |= u * u + w_ * w_ < 1
    rgb[isl] = ramp(cols(*SAND), 0.58 + 0.2 * (yy[isl] < shifted(isl, 1, 0)[isl]))
    M['islands'] = isl
    M['water'] &= ~isl
    M['river'] &= ~isl
    M['land'] = ~M['water']
    water = M['water']
    land = M['land']
    # north banks: a short earth face under the grass, a shadow line on the water below it
    up1 = shifted(land, 1, 0, False)      # the pixel above is land
    up2 = shifted(land, 2, 0, False)
    inland = water & ~sea
    wide = (M['river'] & (M['gr_w'] > 4)) | M['lake'] | (M['eel'] & (M['eel_d'] < 9) & (M['EI']['w'][M['EI']['i']] > 3.6))
    face1 = inland & up1 & wide
    face2 = inland & up2 & ~up1 & (M['gr_w'] > 7) & (M['gr_d'] < M['gr_w'])
    bank = face1 | face2
    rgb[face1] = ramp(cols(*DIRT), 0.30 + 0.12 * M['strokes'][0][face1])
    rgb[face2] = ramp(cols(*DIRT), 0.16 + 0.05 * M['strokes'][0][face2])
    shd = inland & ~bank & (shifted(bank, 1, 0, False) | shifted(land, 1, 1, False) | shifted(land, 0, 1, False))
    rgb[shd] = rgb[shd] * np.array([0.72, 0.76, 0.86])
    # south banks: a bright lapping edge on the water
    low = water & shifted(land, -1, 0, False) & ~bank
    rgb[low] = mix(rgb[low], P('sky4'), 0.35)
    M['bank_face'] = bank
    # the shoreline of the sea: wet sand, a soft line of foam, rocks at the cliff feet
    wet = sea & (cd <= 1.5) & ~shifted(M['cliff_face'], 1, 0, False)
    rgb[wet] = mix(rgb[wet], P('cloud2'), 0.45)
    return rgb


def paint_roads(M, rgb):
    """Dirt roads and footpaths: worn wheel ruts, a pale crown, edges frayed into the grass."""
    yy, xx = M['yy'], M['xx']
    land = M['land']
    lo = noise((H, W), 9, 450)
    for n, (ln, kind, inf) in enumerate(M['roads']):
        i = inf['i']
        tg = inf['tan'][i]
        s = strokes(tg[..., 0], tg[..., 1], 5, 451 + n)
        wd = (4.6 if kind == 'road' else 2.8) + (0.5 if kind == 'road' else 0.35) * noise((H, W), 6, 50 + n)
        d = inf['d']
        m = (d < wd / 2) & land
        if not m.any():
            continue
        rel = d / (wd / 2)
        v = 0.68 - 0.22 * rel ** 2 + 0.05 * s + 0.04 * lo + 0.06 * M['light']
        if kind == 'road':
            sd = side_of(inf, yy, xx) * d
            rut = np.abs(np.abs(sd) - 1.1) < 0.45
            v = v - 0.10 * rut
        col = ramp(cols(*ROADC), v)
        # frayed edges: the outermost ring is half grass, broken by tufts
        edge = m & (rel > 0.72) & (lo + 0.5 * s > 0.25)
        col = np.where(edge[..., None], mix(rgb, col, 0.45), col)
        rgb[m] = col[m]
        # a thin darker edge under the road on the shadow side
        dark = ~m & land & dilate(m, 1) & (side_of(inf, yy, xx) * (tg[..., 0] - tg[..., 1]) < 0) & (d < wd / 2 + 1.2)
        rgb[dark] = rgb[dark] * 0.86
    return rgb


# ====================================================================== sprites
class Spr:
    """A painted sprite: an index image (-1 clear) placed with its ground anchor at (x, y).
    key orders drawing (back to front); shadow = how far its soft shadow reaches."""

    def __init__(self, idx, ax, ay, x, y, key=None, shadow=0.0, sh_alpha=0.5):
        self.idx, self.ax, self.ay, self.x, self.y = idx, ax, ay, x, y
        self.key = y if key is None else key
        self.shadow = shadow
        self.sh_alpha = sh_alpha

    @property
    def box(self):
        x0 = int(round(self.x - self.ax))
        y0 = int(round(self.y - self.ay))
        return x0, y0, x0 + self.idx.shape[1], y0 + self.idx.shape[0]


def stamp_spr(S, sp, mask=None):
    x0, y0, x1, y1 = sp.box
    xs0, ys0, xs1, ys1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if xs0 >= xs1 or ys0 >= ys1:
        return
    sub = sp.idx[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
    dst = S[ys0:ys1, xs0:xs1]
    m = sub >= 0
    if mask is not None:
        m &= mask[ys0:ys1, xs0:xs1]
    dst[m] = sub[m]


def spr_alpha(sp):
    a = np.zeros((H, W), bool)
    x0, y0, x1, y1 = sp.box
    xs0, ys0, xs1, ys1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if xs0 < xs1 and ys0 < ys1:
        a[ys0:ys1, xs0:xs1] = sp.idx[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0] >= 0
    return a


def ink_outline(idx, al, ink, bottom_open=None, thick_right=True, seed=0, rim=None, rim_mask=None):
    """Hand-inked outline inside a sprite's silhouette: 1 px, 2 px along the shadow (right and
    lower) side where the pen pressed harder; optionally a warm rim light inside the lit edge."""
    out = idx.copy()
    l_ = shifted(al, 0, 1)      # neighbour to the left is inside
    r_ = shifted(al, 0, -1)
    u_ = shifted(al, 1, 0)
    d_ = shifted(al, -1, 0)
    edge = al & ~(l_ & r_ & u_ & d_)
    if bottom_open is not None:
        edge &= ~(bottom_open & ~d_)
    if thick_right:
        h, w = al.shape
        press = noise((h, w), 3, seed) > -0.35
        r2 = al & ~shifted(al, 0, -2) & press
        d2 = al & ~shifted(al, -2, 0) & press & (shifted(al, 0, -1) | True)
        if bottom_open is not None:
            d2 &= ~bottom_open
        edge |= r2 | (d2 & ~r_)
    out[edge] = ink
    if rim is not None:
        inner = al & ~edge & (shifted(edge, 0, 1) | shifted(edge, 1, 0) | shifted(edge, 1, 1))
        if rim_mask is not None:
            inner &= rim_mask
        out[inner] = rim[out[inner]]
    return out


ROCK_LIT = ['stone1', 'stone2', 'ashsoil4', 'stone3', 'ashsoil5', 'silroot3', 'paper3', 'paper4']
ROCK_SHD = ['indigo0', 'indigo1', 'stone1', 'indigo2', 'stone2', 'indigo3', 'lilac2']
SNOW_LIT = ['mist3', 'mist4', 'mist5', 'mist6', 'cloud3']
SNOW_SHD = ['indigo2', 'indigo3', 'haze2', 'mistberry4', 'haze3', 'lilac3']
DOME_WARM = ['jade1', 'leaf2', 'leaf3', 'leaf4', 'leaf5', 'gold4']
DOME_COOL = ['indigo1', 'nleaf2', 'jade1', 'jade2', 'jade3', 'jade4']


def _line_px(pts):
    out = []
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for t in np.linspace(0, 1, n):
            out.append((int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))))
    seen, res = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            res.append(p)
    return res


def paint_peak(hh, hw, kind, seed):
    """A rock or snow massif: a main summit with lesser ones on its shoulders, a wobbly hand-cut
    skyline, ridges splitting the warm sunlit faces from the cool shadow faces, down-slope
    brushwork, gullies, hatching on the shadow side, a ragged snow cap, an ink outline and a rim
    of light on the lit edges."""
    r = random.Random(seed)
    far = kind == 'far'
    pad = 5
    w = int(2 * hw * 1.3 + 2 * pad)
    h = int(hh + pad + 7)
    cx = w / 2
    by = h - 5.0
    summits = [(cx + r.uniform(-0.12, 0.12) * hw, hh, hw * r.uniform(0.85, 1.1), hw * r.uniform(0.85, 1.1))]
    for k in range(r.choice((0, 1, 1, 2)) if not far else r.choice((0, 1))):
        side = r.choice((-1, 1))
        shh = hh * r.uniform(0.42, 0.72)
        sx = cx + side * hw * r.uniform(0.38, 0.7)
        summits.append((sx, shh, shh * hw / hh * r.uniform(0.9, 1.25), shh * hw / hh * r.uniform(0.9, 1.25)))
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    xs = np.arange(w) + 0.5
    top = np.full(w, 1e9)
    for (sx, shh, hl, hr) in summits:
        d = xs - sx
        frac = np.where(d < 0, -d / hl, d / hr)
        prof = by - shh * np.clip(1 - frac, 0, 1) ** r.uniform(1.0, 1.3)
        top = np.minimum(top, prof)
    jag = noise((w,), 1.3, seed + 1) * 1.2 + noise((w,), 5, seed + 2) * 1.8
    top = top + jag * (top < by - 3)
    u = (X - cx) / (hw * 1.25)
    base_y = by + 2.5 * np.clip(1 - u * u, 0, 1)
    al = (Y >= top[None, :]) & (Y <= base_y)
    # which summit's faces a pixel belongs to, and its ridge
    best = np.full((h, w), 1e9)
    lit = np.zeros((h, w), bool)
    q = np.zeros((h, w))
    apx = np.zeros((h, w))
    apy = np.zeros((h, w))
    for k, (sx, shh, hl, hr) in enumerate(summits):
        ay_ = by - shh
        tt = np.clip((Y - ay_) / shh, 0, 1)
        rg = sx + hr * r.uniform(0.08, 0.3) * tt + noise((h,), 3, seed + 20 + k)[:, None] * 1.1 * (tt > 0.08)
        score = np.abs(X - sx) / shh
        own = score < best
        best = np.where(own, score, best)
        lk = X < rg
        lit = np.where(own, lk, lit)
        q = np.where(own, np.where(lk, (rg - X) / hl, (X - rg) / hr), q)
        apx = np.where(own, sx, apx)
        apy = np.where(own, ay_, apy)
    q = np.clip(q, 0, 1)
    t = np.clip((Y - (by - hh)) / hh, 0, 1)
    vx, vy = norm_field((X - apx) * 0.6, Y - apy + 0.01)
    st = strokes(vx, vy, 4, seed + 6)
    v_l = 0.50 + 0.14 * q + 0.14 * (1 - t) + 0.07 * st
    v_s = 0.30 + 0.16 * q + 0.06 * (1 - t) + 0.06 * st
    hatch = (np.mod(1.6 * X - Y + 2 * noise((h, w), 3, seed + 7), 4.0) < 1.0) & (st > -0.6)
    v_s = v_s - 0.08 * hatch
    rgb = np.where(lit[..., None], ramp(cols(*ROCK_LIT), v_l), ramp(cols(*ROCK_SHD), v_s))
    # gullies: dark strokes down the lit faces with a lit lip, pale ones on the shadow faces
    for (sx, shh, hl, hr) in summits:
        ay_ = by - shh
        for k in range(r.randint(1, 3)):
            for face in (-1, 1):
                t0 = r.uniform(0.15, 0.5)
                y0 = ay_ + t0 * shh
                x0 = sx + face * r.uniform(1, 4)
                ln = (by - y0) * r.uniform(0.3, 0.65)
                pts = [(x0, y0)]
                for j in range(1, 6):
                    f = j / 5
                    pts.append((x0 + face * ln * (0.45 * f + 0.1 * f * f) + r.uniform(-0.8, 0.8), y0 + ln * f))
                for (px, py) in _line_px(pts):
                    if 0 <= px < w and 0 <= py < h and al[py, px]:
                        if lit[py, px]:
                            rgb[py, px] = ramp(cols(*ROCK_LIT), v_l[py, px] - 0.22)
                            if px - 1 >= 0 and lit[py, px - 1]:
                                rgb[py, px - 1] = ramp(cols(*ROCK_LIT), v_l[py, px - 1] + 0.12)
                        else:
                            rgb[py, px] = ramp(cols(*ROCK_SHD), v_s[py, px] + 0.13)
    if kind in ('snow', 'far'):
        ts = r.uniform(0.30, 0.42) if kind == 'snow' else r.uniform(0.38, 0.5)
        sy = by - hh * (1 - ts) + 2.0 * noise((w,), 2.5, seed + 8) + 1.0 * noise((w,), 1, seed + 9)
        for k in range(r.randint(4, 7)):
            gx = r.uniform(cx - hw * 0.9, cx + hw * 0.9)
            gl = hh * r.uniform(0.06, 0.18)
            gw = r.uniform(1.5, 3.5)
            sy = sy + gl * np.clip(1 - np.abs(np.arange(w) - gx) / gw, 0, 1)
        snow = al & (Y <= sy[None, :])
        sv_l = 0.62 + 0.25 * q + 0.10 * st
        sv_s = 0.42 + 0.25 * q + 0.08 * st
        srgb = np.where(lit[..., None], ramp(cols(*SNOW_LIT), sv_l), ramp(cols(*SNOW_SHD), sv_s))
        rgb = np.where(snow[..., None], srgb, rgb)
        lip = al & ~snow & shifted(snow, 1, 0) & lit
        rgb[lip] = rgb[lip] * 0.8
    else:
        snow = np.zeros_like(al)
    foot = np.clip((Y - (by - 0.24 * hh)) / (0.24 * hh), 0, 1) * al
    grass = np.where(lit[..., None], ramp(cols(*ALPINE), 0.55 + 0.1 * st),
                     ramp(cols('indigo1', 'nleaf2', 'jade1', 'jade2'), 0.45 + 0.1 * st))
    rgb = mix(rgb, grass, foot * 0.7)
    if far:
        rgb = mix(rgb, P('haze2') * 0.5 + P('indigo3') * 0.5, 0.5)
    idx = quantize(rgb).astype(np.int16)
    idx[~al] = -1
    bottom = Y > by - 1.5
    rim = glaze_table(P('gold4'), 0.4)
    ink = ci('indigo2') if far else ci('indigo0')
    idx = ink_outline(idx, al, ink, bottom_open=bottom, seed=seed + 10, rim=None if far else rim,
                      rim_mask=lit & ~snow, thick_right=not far)
    if not far:
        srim = al & snow & lit & ~(idx == ink) & (shifted(idx == ink, 0, 1) | shifted(idx == ink, 1, 0))
        idx[srim] = ci('cloud3')
    return idx, cx, by


def paint_dome(hh, hw, kind, seed, trees=True):
    """A round green mountain or hill: a lumpy dome, warm on the sunlit left, cool and blue-green
    on the right, brushed along its contours, wooded with painted crowns on its lower slopes."""
    r = random.Random(seed)
    pad = 4
    w = int(2 * hw + 2 * pad + 4)
    h = int(hh + pad + 8)
    cx = w / 2
    by = h - 5.0
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    xs = np.arange(w)
    u1 = (xs - cx) / hw
    top = by - hh * np.clip(1 - u1 * u1, 0, 1) ** 0.62
    for k in range(r.randint(2, 4)):
        bu, br, bh_ = r.uniform(-0.7, 0.6), r.uniform(0.15, 0.35), hh * r.uniform(0.05, 0.12)
        top -= bh_ * np.clip(1 - ((u1 - bu) / br) ** 2, 0, 1) * (np.abs(u1) < 1)
    top += noise((w,), 1.5, seed + 1) * 0.6
    u = (X - cx) / hw
    base_y = by + 2 * np.clip(1 - u * u, 0, 1)
    al = (Y >= top[None, :]) & (Y <= base_y) & (np.abs(u) < 1)
    span = np.maximum(base_y - top[None, :], 1)
    wv = 1 - np.clip((Y - top[None, :]) / span, 0, 1)        # 1 at the top edge, 0 at the foot
    lam = -0.62 * u + 0.40 * wv
    vx, vy = norm_field(np.ones_like(u), 0.9 * u * (1 - wv * 0.5))
    st = strokes(vx, vy, 4, seed + 2)
    v = 0.52 + 0.30 * lam + 0.06 * st + 0.03 * noise((h, w), 6, seed + 3)
    cool = np.clip(0.45 + 0.9 * u - 0.3 * wv, 0, 1)
    rgb = mix(ramp(cols(*DOME_WARM), v), ramp(cols(*DOME_COOL), v), cool)
    if kind == 'round':
        # bare rock showing through near the summit
        rk = al & (wv > 0.72) & (noise((h, w), 3, seed + 4) > 0.25)
        rgb[rk] = mix(rgb[rk], ramp(cols(*ROCK_LIT), 0.5 + 0.2 * lam[rk]), 0.6)
    # painted woods on the lower slopes
    if trees:
        dens = (noise((h, w), 7, seed + 5) > (-0.1 if kind == 'round' else 0.25)) & (wv < 0.72) & (wv > 0.06)
        spots = poisson(al & dens, 3.6, seed + 6)
        spots.sort(key=lambda p: p[1])
        for (px, py) in spots:
            rr = r.uniform(1.6, 2.6)
            x0, x1 = int(px - rr - 2), int(px + rr + 3)
            y0, y1 = int(py - rr - 2), int(py + rr + 3)
            for yy_ in range(max(0, y0), min(h, y1)):
                for xx_ in range(max(0, x0), min(w, x1)):
                    ddx, ddy = (xx_ + 0.5 - px) / rr, (yy_ + 0.5 - py) / (rr * 0.92)
                    d2 = ddx * ddx + ddy * ddy
                    if d2 <= 1.0:
                        l2 = -0.6 * ddx - 0.7 * ddy
                        tv = 0.42 + 0.22 * l2 + 0.18 * lam[min(h - 1, int(py)), min(w - 1, int(px))]
                        c = mix(ramp(cols(*DOME_WARM), tv), ramp(cols(*DOME_COOL), tv), cool[yy_, xx_] * 0.8)
                        rgb[yy_, xx_] = c
                    elif d2 <= 1.0 + 2.4 / rr and ddy > -0.2:
                        rgb[yy_, xx_] = mix(rgb[yy_, xx_], P('nleaf1'), 0.8)
    idx = quantize(rgb).astype(np.int16)
    idx[~al] = -1
    bottom = Y > by - 1.0
    rim = glaze_table(P('gold4'), 0.35)
    idx = ink_outline(idx, al, ci('nleaf1'), bottom_open=bottom, seed=seed + 7, rim=rim, rim_mask=(u < 0.1))
    return idx, cx, by


RANGE_GY0, RANGE_GY1, RANGE_DG = -90.0, 250.0, 0.5
RANGE_L = np.array([-0.72, 0.22, 0.66])
RANGE_L = RANGE_L / np.linalg.norm(RANGE_L)
GRASS_HI = ['nleaf2', 'jade1', 'leaf2', 'leaf3', 'leaf4', 'gold3']
GRASS_LO = ['indigo1', 'nleaf1', 'nleaf2', 'jade1', 'jade2']

# The ranges, peak by peak, laid out by hand: (x, screen y of the front foot, screen y of the
# summit, row) - row 0 the big snowy massifs at the back, 1 the middle peaks, 2 the low green
# front peaks, 3 the far hazy summits peeping between the massifs.
RANGE_PEAKS = [
    # the northern range
    (40, 112, 8, 0), (128, 100, 30, 0), (205, 120, -16, 0), (298, 108, 22, 0), (366, 124, -26, 0),
    (452, 110, 16, 0), (548, 122, -34, 0), (642, 110, 6, 0), (734, 118, -10, 0), (826, 100, 24, 0),
    (92, 140, 64, 1), (252, 146, 56, 1), (410, 140, 64, 1), (498, 150, 72, 1), (600, 146, 50, 1),
    (690, 142, 70, 1),
    (18, 160, 110, 2), (164, 166, 114, 2), (330, 160, 104, 2), (431, 160, 80, 2), (545, 164, 114, 2),
    (634, 166, 120, 2), (690, 154, 108, 2),
    # the eastern range, where the iron road goes under
    (932, 98, 14, 0), (1012, 112, -20, 0), (1098, 104, 14, 0), (1180, 116, -22, 0), (1262, 104, 2, 0),
    (966, 128, 62, 1), (1052, 134, 54, 1), (1150, 130, 68, 1), (1236, 134, 58, 1),
    (1002, 148, 100, 2), (1110, 130, 86, 2), (1200, 150, 106, 2), (1272, 146, 98, 2),
    # far summits behind, peeping through the saddles
    (0, 80, -14, 3), (86, 84, -24, 3), (166, 78, -8, 3), (252, 86, -28, 3), (334, 82, -12, 3),
    (412, 88, -26, 3), (500, 80, -10, 3), (598, 86, -30, 3), (690, 82, -6, 3), (782, 78, -22, 3),
    (874, 76, -4, 3), (972, 82, -20, 3), (1056, 86, -8, 3), (1140, 80, -26, 3), (1222, 84, -10, 3),
    (1290, 80, -18, 3),
]


def peak_faces(rnd, row):
    """A peak's faces as (azimuth, slope): a back face, a broad left and right flank and one or
    two faces turned toward the viewer, every angle and steepness its own, so no two peaks
    match. Far summits are broader still, so they run together into one hazy wall."""
    d = math.radians
    w = 0.65 if row == 3 else 1.0
    wl = 0.7 if row == 2 else 1.0                     # the near foothills spread wide
    faces = [(d(-90 + rnd.uniform(-30, 30)), rnd.uniform(1.5, 2.3) * w),
             (d(180 + rnd.uniform(-28, 22)), rnd.uniform(0.85, 1.6) * w * wl),
             (d(rnd.uniform(-22, 28)), rnd.uniform(0.85, 1.6) * w * wl)]
    if rnd.random() < 0.6:
        faces += [(d(rnd.uniform(32, 78)), rnd.uniform(1.2, 2.1) * w), (d(rnd.uniform(102, 150)), rnd.uniform(1.2, 2.1) * w)]
    else:
        faces += [(d(rnd.uniform(70, 110)), rnd.uniform(1.3, 2.0) * w)]
    return faces


def range_peaks():
    """Every peak as a list of pyramids (the summit and, often, a lower shoulder summit on one
    of its ridges): (x, ground y of the summit, height, faces, concavity, row, peak id)."""
    out = []
    for n, (x, foot, top, row) in enumerate(RANGE_PEAKS):
        rnd = random.Random(5100 + n * 37)
        faces = peak_faces(rnd, row)
        k = max(s * math.sin(a) for a, s in faces)            # how fast it falls toward us
        Hh = (foot - top) / (1 + 1 / k)
        gc = foot - Hh / k
        pr = {0: (0.95, 1.2), 1: (0.85, 1.1), 2: (0.68, 0.88), 3: (0.95, 1.1)}[row]
        p = rnd.uniform(*pr)
        out.append((x, gc, Hh, faces, p, row, n))
        if rnd.random() < 0.65 and row < 3:
            side = rnd.choice((-1, 1))
            f2 = peak_faces(rnd, row)
            h2 = Hh * rnd.uniform(0.5, 0.74)
            out.append((x + side * Hh * rnd.uniform(0.35, 0.6), gc + rnd.uniform(-2, 6), h2, f2,
                        rnd.uniform(*pr), row, n))
    return out


def range_height():
    """Height field of the ranges on a ground grid (x, ground y): each peak a pyramid of flat-ish
    faces meeting in wandering arêtes, slightly concave, joined to its neighbours in V-shaped
    valleys by taking the higher. Also keeps, per cell, which peak and which face won and how
    near an arête it lies (for the snow)."""
    gys = np.arange(RANGE_GY0, RANGE_GY1, RANGE_DG)
    GY, GX = np.meshgrid(gys, np.arange(W, dtype=np.float64), indexing='ij')
    Z = np.zeros(GY.shape)
    OWN = np.full(GY.shape, -1, np.int32)
    FACE = np.zeros(GY.shape, np.int32)
    RID = np.full(GY.shape, 99.0)
    wob = noise(GY.shape, 7, 4401)
    wob2 = noise(GY.shape, 2.5, 4402)
    pk = range_peaks()
    for i, (x, gc, Hh, faces, p, row, n) in enumerate(pk):
        reach = max(Hh / max(0.3, s * abs(math.cos(a))) for a, s in faces) + 6
        x0, x1 = int(max(0, x - reach)), int(min(W, x + reach + 1))
        j0 = int(max(0, (gc - reach - RANGE_GY0) / RANGE_DG))
        j1 = int(min(len(gys), (gc + reach - RANGE_GY0) / RANGE_DG))
        if x0 >= x1 or j0 >= j1:
            continue
        gx, gy = GX[j0:j1, x0:x1], GY[j0:j1, x0:x1]
        terms = np.stack([s * ((gx - x) * math.cos(a) + (gy - gc) * math.sin(a)) for a, s in faces])
        terms = terms + (2.2 * wob[j0:j1, x0:x1] + 0.7 * wob2[j0:j1, x0:x1]) * np.clip(terms / max(Hh, 1), 0, 1) * 3
        srt = np.sort(terms, axis=0)
        m = srt[-1]
        fi = np.argmax(terms, axis=0)
        # spurs and gullies running down from the summit, curving, deepening downhill
        rnd = random.Random(7700 + i)
        t = np.clip(m / max(Hh, 1), 0, 1)
        th = np.arctan2(gy - gc, gx - x)
        nsp = rnd.choice((5, 6, 7, 8, 9))
        mm = np.abs(np.cos(nsp * th / 2 + rnd.uniform(0, 6.3) + 1.3 * wob[j0:j1, x0:x1]
                           + rnd.uniform(-1.6, 1.6) * t))
        carve = 1 - rnd.uniform(0.22, 0.36) * t ** 0.9 * (1 - mm) ** 1.6
        z = Hh * (1 - t) ** p * carve
        sub = Z[j0:j1, x0:x1]
        take = z > sub
        sub[take] = z[take]
        OWN[j0:j1, x0:x1][take] = i
        FACE[j0:j1, x0:x1][take] = i * 8 + fi[take]
        RID[j0:j1, x0:x1][take] = (srt[-1] - srt[-2])[take]
    return gys, Z, OWN, FACE, RID, pk


def render_range(ground=None, seed=4410):
    """Paint the ranges: the height field is drawn row by row from the back to the front (an
    oblique storybook view). Each face is lit from the upper left - warm ochre rock in the sun,
    violet-blue in shade, every face its own slightly different tint - and brushed along its own
    fall line; snowfields of every size lie on the high massifs, running down the arêtes; the low
    front peaks are green to their shoulders and melt into the painted ground; the far summits
    are hazy; a pen line runs round the skyline and every ridge that stands in front of a farther
    slope. Returns the index image, the ground y each pixel stands on (far summits: very
    negative) and its height."""
    gys, Z, OWNg, FACEg, RIDg, pk = range_height()
    dzdx = np.gradient(Z, axis=1)
    dzdg = np.gradient(Z, RANGE_DG, axis=0)
    nrm = np.stack([-dzdx, -dzdg, np.ones_like(Z)], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    lam = nrm @ RANGE_L
    D = np.full((H, W), -1e9)
    LAM = np.zeros((H, W))
    ZZ = np.zeros((H, W))
    GX_ = np.zeros((H, W))
    GG_ = np.zeros((H, W))
    OW = np.full((H, W), -1, np.int32)
    FA = np.zeros((H, W), np.int32)
    RD = np.full((H, W), 99.0)
    cols_ = np.arange(W)
    for j in range(len(gys) - 1):
        z0 = Z[j]
        live = z0 > 1.2
        if not live.any():
            continue
        sy0 = gys[j] - z0
        sy1 = gys[j + 1] - Z[j + 1]
        a = np.floor(sy0).astype(int)
        b = np.maximum(a + 1, np.ceil(sy1).astype(int))
        b = np.minimum(b, a + 40)
        for k in range(int((b - a)[live].max())):
            yy = a + k
            ok = live & (yy < b) & (yy >= 0) & (yy < H)
            xi, yi = cols_[ok], yy[ok]
            D[yi, xi] = gys[j]
            LAM[yi, xi] = lam[j][ok]
            ZZ[yi, xi] = z0[ok]
            GX_[yi, xi] = dzdx[j][ok]
            GG_[yi, xi] = dzdg[j][ok]
            OW[yi, xi] = OWNg[j][ok]
            FA[yi, xi] = FACEg[j][ok]
            RD[yi, xi] = RIDg[j][ok]
    n1 = noise((H, W), 3, seed + 2)
    n2 = noise((H, W), 8, seed + 3)
    al = (D > -1e8) & (ZZ > 2.0 + 1.6 * (n1 + 1))
    prow = np.array([q[5] for q in pk] + [0])[OW]
    pH = np.array([q[2] for q in pk] + [1.0])[OW]
    far = al & (prow == 3)
    D = np.where(far, D - 400, D)
    # every face its own tint, and brushwork along its fall line
    rng = random.Random(seed)
    ftint = np.array([rng.uniform(-0.06, 0.06) for _ in range(len(pk) * 8 + 1)])[np.clip(FA, 0, None)]
    fwarm = np.array([rng.uniform(-0.5, 0.5) for _ in range(len(pk) * 8 + 1)])[np.clip(FA, 0, None)]
    g = np.hypot(GX_, GG_) + 1e-6
    vx, vy = norm_field(-GX_ / g, -GG_ / g + np.minimum(g, 3.0))
    st = strokes(vx, vy, 4, seed + 1)
    lamp = LAM + 0.05 * st + 0.04 * n1 + ftint
    lit = lamp > 0.48
    v_l = np.clip(0.30 + 0.85 * (lamp - 0.48) / 0.52, 0, 1) * 0.72 + 0.2
    v_s = np.clip(0.16 + 0.62 * lamp, 0, 0.74)
    rl = ramp(cols(*ROCK_LIT), v_l)
    rl = mix(rl, rl * np.array([1.06, 1.0, 0.9]), np.clip(fwarm, 0, 1))
    rs = ramp(cols(*ROCK_SHD), v_s)
    rs = mix(rs, ramp(cols('indigo0', 'indigo1', 'lilac1', 'stone2', 'lilac2'), v_s), np.clip(-fwarm, 0, 1) * 0.6)
    rock = np.where(lit[..., None], rl, rs)
    # snowfields: big on some massifs, a cap on others, none on the low peaks; they reach
    # further down along the arêtes and lie thinner on the steepest faces
    rng = random.Random(seed + 7)
    sfrac = np.array([(rng.uniform(0.18, 0.55) if q[5] == 0 else rng.uniform(0.0, 0.22) if q[5] == 1
                       else 0.0 if q[5] == 2 else rng.uniform(0.15, 0.4)) for q in pk] + [0.0])[OW]
    sline = pH * (1 - sfrac) - 9 * np.exp(-RD / 4) - 4 * n2 - 1.5 * st + 3 * np.clip(g - 2.8, 0, 2)
    snow = al & (sfrac > 0.01) & (ZZ > sline)
    sv = np.clip(0.25 + 0.75 * lamp, 0, 1)
    snowc = np.where((lamp > 0.42)[..., None], ramp(cols(*SNOW_LIT), sv), ramp(cols(*SNOW_SHD), sv + 0.15))
    rgb = np.where(snow[..., None], snowc, rock)
    # grass and scrub: the near peaks green to the shoulder, the massifs only at the foot
    tf = np.array([0.0, 0.0, 0.0, 0.0])
    tfrac = np.choose(np.clip(prow, 0, 3), [0.10, 0.30, 0.62, 0.0])
    Yg, Xg = np.mgrid[0:H, 0:W]
    near_cave = np.clip((np.hypot(Xg - CAVE[0], (Yg - CAVE[1]) * 1.4) - 16) / 50, 0.0, 1)
    tz = pH * tfrac * near_cave + 3 + 3 * n2 + 1.5 * st
    gv = np.clip(0.2 + 0.8 * lamp, 0, 1)
    turfc = np.where(lit[..., None], ramp(cols(*GRASS_HI), gv), ramp(cols(*GRASS_LO), gv + 0.1))
    if ground is not None:
        gr = ground * (0.80 + 0.32 * np.clip(lamp, 0, 1))[..., None]
        turfc = mix(turfc, gr, np.clip((7 - ZZ) / 5, 0, 1) * 0.85)
    tb = np.clip((tz + 3 - ZZ) / 7, 0, 1)
    turf = al & ~snow & ~far & (tb > 0)
    rgb = np.where(turf[..., None], mix(rock, turfc, tb), rgb)
    # haze on the far summits
    rgb = mix(rgb, P('haze2') * 0.55 + P('indigo3') * 0.45, far * 0.55)
    rgb = paint_cave_face(rgb, al, ZZ, seed + 30)
    idx = np.full((H, W), -1, np.int16)
    ys, xs = np.nonzero(al)
    idx[ys, xs] = quantize(rgb[ys, xs][:, None, :])[:, 0]
    idx = despeckle(idx, mask=al, passes=1)
    # pen: the skyline, and the crest of every ridge standing in front of a farther slope
    up = shifted(D, 1, 0, -1e9)
    up_al = shifted(al, 1, 0)
    crest = al & up_al & (D - up > 6) & (ZZ > 5)
    sky = al & ~up_al & (ZZ > 5)
    side = al & (~shifted(al, 0, 1) | ~shifted(al, 0, -1)) & (ZZ > 8)
    edge = sky | side
    inkc = np.where(far, ci('indigo2'), ci('indigo0'))
    idx[edge] = inkc[edge]
    cr = crest & (n1 > -0.6)
    idx[cr] = np.where(far[cr], ci('indigo2'), ci('indigo1'))
    rim = glaze_table(P('gold4'), 0.4)
    inner = al & ~edge & ~cr & shifted(edge | cr, 1, 0) & lit & ~snow & ~far
    idx[inner] = rim[idx[inner]]
    sinner = al & ~edge & shifted(edge | cr, 1, 0) & snow & (lamp > 0.42) & ~far
    idx[sinner] = ci('cloud3')
    idx, cm = cave_mouth(idx, seed + 40)
    al = al | cm
    idx[~al] = -1
    return idx, D, ZZ


CAVE_MOUTH = (CAVE[0], CAVE[1] + 10, 12.0, 17.0)      # centre x, floor y, half-width, height


def _cave_cliff(seed):
    """The bare cliff the cave opens in: a buttress at the foot of the range, ragged on top."""
    cx, fy, mw, mh = CAVE_MOUTH
    Y, X = np.mgrid[0:H, 0:W].astype(float)
    e = np.hypot((X - cx - 2) / 32, (Y - (fy - 16)) / 27) + 0.25 * noise((H, W), 3.5, seed)
    return (e < 1) & (Y < fy + 1), e, X, Y


def paint_cave_face(rgb, al, ZZ, seed):
    """Where the eel cave opens, the foot of the range breaks into a bare cliff: blocky rock lit
    from the left and cool on the right, banded with ledges that catch the light, tufts of grass
    and moss on the ledges."""
    cx, fy, mw, mh = CAVE_MOUTH
    cliff, e, X, Y = _cave_cliff(seed)
    cliff &= al
    if not cliff.any():
        return rgb
    u = (X - cx) / 30
    band = (Y + 4.0 * noise((H, W), 8, seed + 1) + 1.6 * noise((H, W), 2.5, seed + 4) + 0.3 * (X - cx)) / 6.0
    fb = band - np.floor(band)
    ledge = fb < 0.18
    under = (fb > 0.18) & (fb < 0.36)
    blocks = noise((H, W), 2.0, seed + 2)
    lam = 0.55 - 0.75 * u + 0.14 * blocks + 0.30 * ledge - 0.30 * under
    c = np.where((lam > 0.5)[..., None], ramp(cols(*ROCK_LIT), np.clip(0.10 + 0.6 * lam, 0, 1)),
                 ramp(cols(*ROCK_SHD), np.clip(0.15 + 0.6 * lam, 0, 1)))
    tuft = ledge & (noise((H, W), 1.3, seed + 3) > 0.45) & (u < 0.5)
    c = np.where(tuft[..., None], ramp(cols(*DOME_WARM), 0.35 + 0.3 * np.clip(lam, 0, 1)), c)
    edgefade = np.clip((1 - e) / 0.15, 0, 1)
    rgb = np.where(cliff[..., None], mix(rgb, c, edgefade), rgb)
    return rgb


def cave_mouth(idx, seed):
    """The mouth of the eel cave in the cliff: a ragged, lopsided dark arch going black inside,
    fangs of rock hanging from its lip, a pen line round it heavier on the shadow side, cracks
    running up the cliff from it, lit stones round its sunny side, the eel river sliding out
    over the threshold."""
    cx, fy, mw, mh = CAVE_MOUTH
    rnd = random.Random(seed)
    Y, X = np.mgrid[0:H, 0:W].astype(float)
    mu = (X - cx + 1.5) / mw
    lean = 0.18 * (X - cx)
    topy = (fy - mh * np.clip(1 - mu * mu, 0, 1) ** 0.5 + 2.6 * noise((W,), 2.5, seed)[None, :]
            + 1.0 * noise((W,), 0.8, seed + 1)[None, :] + lean * 0.3)
    mouth = (np.abs(mu) < 1) & (Y > topy) & (Y <= fy)
    depth = np.clip((Y - topy) / mh, 0, 1)
    inner = np.clip(1 - np.abs(mu), 0, 1)
    v = 0.05 + 0.30 * (1 - inner) * (1 - depth * 0.5) + 0.25 * (Y > fy - 3)
    shade = ['night0', 'night1', 'night2', 'indigo0', 'indigo1']
    vals = np.clip(v, 0, 0.99) * (len(shade) - 1)
    for k, nm in enumerate(shade):
        idx[mouth & (np.floor(vals) == k)] = ci(nm)
    water = mouth & (Y > fy - 2.5) & (np.abs(mu) < 0.75)
    idx[water] = ci('water1')
    idx[water & (np.abs(mu) < 0.35) & (Y > fy - 1.5)] = ci('sky2')
    for fx in (-7, -3, 2, 6):
        x = int(cx + fx + rnd.uniform(-0.6, 0.6))
        col = np.nonzero(mouth[:, x])[0]
        if not len(col):
            continue
        t = col.min()
        for j in range(rnd.randint(2, 4)):
            idx[t + j, x] = ci('stone3') if j == 0 else ci('stone2')
    # cracks: a few broken pen lines running up and out from the arch
    cliff, e, _, _ = _cave_cliff(seed - 10)
    band = (Y + 4.0 * noise((H, W), 8, seed - 10 + 1) + 1.6 * noise((H, W), 2.5, seed - 10 + 4) + 0.3 * (X - cx)) / 6.0
    fb = band - np.floor(band)
    lline = cliff & (fb > 0.36) & (fb < 0.47) & (e < 0.8) & (noise((H, W), 1.5, seed + 5) > -0.1) & ~mouth
    idx[lline] = np.where(X[lline] < cx - 4, ci('stone1'), ci('indigo0'))
    for k in range(6):
        side = -1 if k % 2 == 0 else 1
        x, y = cx + side * rnd.uniform(4, 11), fy - mh * rnd.uniform(0.5, 0.95)
        ang = -math.pi / 2 + side * rnd.uniform(0.2, 0.9)
        for s_ in range(rnd.randint(5, 11)):
            ang += rnd.uniform(-0.4, 0.4)
            x += math.cos(ang)
            y += math.sin(ang)
            xi, yi = int(round(x)), int(round(y))
            if 0 <= xi < W and 0 <= yi < H and cliff[yi, xi] and not mouth[yi, xi] and rnd.random() < 0.85:
                idx[yi, xi] = ci('indigo0') if side > 0 else ci('indigo1')
    ring = (shifted(mouth, -1, 0) | shifted(mouth, 0, 1) | shifted(mouth, 0, -1)) & ~mouth & (Y <= fy)
    ring2 = (shifted(ring, -1, 0) | shifted(ring, 0, 1) | shifted(ring, 0, -1)) & ~mouth & ~ring & (Y <= fy)
    idx[ring & (X < cx - 1)] = ci('night1')
    idx[ring & (X >= cx - 1)] = ci('night0')
    idx[ring2 & (X >= cx + 2)] = ci('night1')
    lit = ring2 & (X < cx + 2) & (Y < fy - 2)
    idx[lit] = ci('paper3')
    idx[lit & (X < cx - 6)] = ci('stone4')
    return idx, mouth | ring | ring2


def boulder(r_, seed, moss=False):
    """A boulder: a lumpy round stone lit from the upper left, inked on its shadow side."""
    rnd = random.Random(seed)
    w, h = int(2 * r_ + 3), int(1.6 * r_ + 3)
    Y, X = np.mgrid[0:h, 0:w].astype(float) + 0.5
    cx, cy = w / 2, h - r_ * 0.8 - 1
    dx, dy = (X - cx) / r_, (Y - cy) / (r_ * 0.8)
    d2 = dx * dx + dy * dy + 0.25 * noise((h, w), 1.2, seed)
    al = d2 < 1
    lam = -0.65 * dx - 0.6 * dy + 0.3 * np.sqrt(np.clip(1 - d2, 0, 1))
    rgb = np.where((lam > 0.15)[..., None], ramp(cols(*ROCK_LIT), np.clip(0.35 + 0.5 * lam, 0, 1)),
                   ramp(cols(*ROCK_SHD), np.clip(0.42 + 0.5 * lam, 0, 1)))
    if moss:
        mm = al & (dy < -0.35 + 0.3 * noise((h, w), 1, seed + 1))
        rgb[mm] = ramp(cols(*DOME_WARM), 0.45 + 0.3 * lam[mm])
    idx = quantize(rgb).astype(np.int16)
    idx[~al] = -1
    idx = ink_outline(idx, al, ci('indigo0'), seed=seed + 2)
    return idx, cx, h - 1


def cave_sprite():
    """What stands in front of the cave mouth: tumbled boulders either side of the eel river and
    the path, and two torches on posts."""
    cx, fy, mw, mh = CAVE_MOUTH
    w, h = 76, 26
    ox, oy = int(cx) - 38, int(fy) - 16
    canvas = np.full((h, w), -1, np.int16)

    def blit(sub, x, y):
        sh, sw = sub.shape
        for yy in range(sh):
            for xx in range(sw):
                if sub[yy, xx] >= 0 and 0 <= y + yy < h and 0 <= x + xx < w:
                    canvas[y + yy, x + xx] = sub[yy, xx]
    rocks = [(-30, 3, 4.5, True), (-24, 6, 3.0, False), (-17, 2, 2.4, False), (-34, 8, 2.2, False),
             (-13, 6, 1.8, False), (16, 1, 2.6, False), (24, 4, 4.0, True), (31, 8, 2.6, False),
             (19, 7, 1.8, False), (-8, 9, 1.6, False)]
    for k, (dx, dy, r_, moss) in sorted(enumerate(rocks), key=lambda q: q[1][1]):
        b, bax, bay = boulder(r_, 5200 + k, moss)
        blit(b, int(cx + dx - bax) - ox, int(fy + dy - bay) - oy)
    for sx in (-19, 19):
        px = int(cx + sx) - ox
        for j in range(9):
            y = int(fy + 1) - j - oy
            canvas[y, px] = ci('wood1') if j < 8 else ci('wood0')
            if j < 8:
                canvas[y, px + 1] = ci('wood0') if j % 3 else ci('indigo0')
        canvas[int(fy + 1) - 9 - oy, px] = ci('lamp3')
        canvas[int(fy + 1) - 10 - oy, px] = ci('lamp4')
    sp = Spr(canvas, 0, 0, ox, oy, key=fy + 6, shadow=5, sh_alpha=0.4)
    return sp


def mountain_sprites(ground=None):
    """The relief as sprites: the painted ranges cut into strips by the ground row they stand
    on (so the cave, forests and hills sort among them), the far crest behind everything, and
    the round green mountains and hills as their own sprites."""
    out = []
    idx, D, ZZ = render_range(ground)
    al = idx >= 0
    farm = al & (D < -200)
    ys, xs = np.nonzero(farm)
    if len(ys):
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = np.where(farm[y0:y1, x0:x1], idx[y0:y1, x0:x1], -1).astype(np.int16)
        sp = Spr(sub, 0, 0, x0, y0, key=-100, shadow=0)
        sp.kind = 1
        out.append(sp)
    near = al & ~farm
    bins = (np.maximum(D, 0) // 6).astype(int)
    for bn in np.unique(bins[near]):
        m = near & (bins == bn)
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = np.where(m[y0:y1, x0:x1], idx[y0:y1, x0:x1], -1).astype(np.int16)
        sp = Spr(sub, 0, 0, x0, y0, key=bn * 6 + 5.5, shadow=8, sh_alpha=0.35)
        sp.kind = 1
        out.append(sp)
    for n, (x, by, hh, hw, kind) in enumerate(MOUNTAINS):
        if kind in ('snow', 'rock'):
            continue
        idx_, ax, ay = paint_dome(hh, hw, kind, 3000 + n * 17)
        sp = Spr(idx_, ax, ay, x, by, key=by, shadow=hh * 0.25, sh_alpha=0.45)
        sp.kind = 2
        out.append(sp)
    return out


VLIT = ['char1', 'ash2', 'ashsoil3', 'ashsoil4', 'copper2', 'ashsoil5', 'hinoki2', 'hinoki3']
VSHD = ['char0', 'gloss1', 'indigo0', 'indigo1', 'mistberry1', 'ashleaf2']
LAVA = ['blood1', 'blood2', 'blood3', 'fire2', 'fire3', 'fire4', 'fire5']
VOLCANO_FLOWS = [   # local (sprite) coordinates of the glowing flows from the crater breach
    [(170, 24), (168, 40), (160, 62), (150, 90), (146, 118), (132, 150), (118, 182), (110, 214), (96, 246)],
    [(172, 26), (178, 46), (188, 72), (200, 104), (206, 134), (220, 168), (232, 200)],
    [(160, 62), (146, 74), (128, 96), (110, 126), (94, 150)],
]
VOLCANO_OLD = [    # cooled black flows from older eruptions, local coordinates
    [(120, 150), (100, 190), (82, 230), (64, 262), (56, 284)],
    [(224, 150), (240, 196), (256, 236), (268, 272)],
]


def paint_volcano():
    """The volcano: a huge lopsided cone with concave flanks, ribbed by gullies that run from the
    jagged crater, lit warm on its west face and cool violet on its east, the crater brimming
    with lava that spills through a notch in the rim in glowing rivulets with dark crusts."""
    w, h = 360, 290
    cx, rim_y, by = 170.0, 18.0, 272.0
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    rows = np.arange(h)
    seed = 900
    tr = np.clip((rows - rim_y) / (by - rim_y), 0, 1)
    rim_hw, base_hw = 36.0, 172.0
    hwr = rim_hw + (base_hw - rim_hw) * tr ** 1.75
    lean = -6 * tr                                  # the cone leans a touch west
    jl = noise((h,), 2, seed + 1) * 1.5 + noise((h,), 8, seed + 2) * 2.5
    jr = noise((h,), 2, seed + 3) * 1.5 + noise((h,), 8, seed + 4) * 2.5
    lx = cx + lean - hwr + jl
    rx = cx + lean + hwr * 0.97 + jr
    u = (X - cx) / base_hw
    base_y = by + 9 * np.clip(1 - u * u, 0, 1)
    al = (Y >= rim_y) & (X >= lx[rows][:, None]) & (X <= rx[rows][:, None]) & (Y <= base_y)
    t = np.clip((Y - rim_y) / (by - rim_y), 0, 1)
    half = np.maximum(rx[rows] - lx[rows], 1)[:, None] / 2
    mid = (lx[rows][:, None] + rx[rows][:, None]) / 2
    q = np.clip((X - mid) / half, -1, 1)            # -1 west edge .. 1 east edge
    ang = np.arcsin(q)
    # ribs: gullies radiating from the crater, irregular
    ph = ang * 11 + 0.9 * noise((h, w), 10, seed + 5) + 0.3 * t * 6
    rib = np.sin(ph)
    lam = -0.85 * q + 0.25 * (1 - t) - 0.22 * np.cos(ph) * (q < 0.3)
    vx, vy = norm_field(q * 0.5, np.ones_like(q))
    st = strokes(vx, vy, 5, seed + 6)
    v = 0.48 + 0.26 * lam + 0.07 * st
    v = v - 0.10 * (rib > 0.80)
    rgb = mix(ramp(cols(*VLIT), v), ramp(cols(*VSHD), 0.55 + 0.3 * lam + 0.06 * st), np.clip(q * 1.6 + 0.1, 0, 1))
    hatch = (np.mod(1.5 * X - Y + noise((h, w), 3, seed + 7) * 2, 4.0) < 1.0) & (q > 0.25) & (st > -0.5)
    rgb[hatch] = rgb[hatch] * 0.80
    # ribs: long gullies from the rim to the foot, a dark groove with a sunlit edge west of it
    rr_ = random.Random(seed + 3)
    for k in range(17):
        sa = -0.92 + 1.84 * k / 16 + rr_.uniform(-0.04, 0.04)
        t_end = rr_.uniform(0.45, 1.0)
        pts = []
        for tt in np.linspace(0.04, t_end, 14):
            yy_ = rim_y + tt * (by - rim_y)
            hw_ = rim_hw + (base_hw - rim_hw) * tt ** 1.75
            pts.append((cx - 6 * tt + hw_ * sa * (0.97 if sa > 0 else 1.0) + rr_.uniform(-0.7, 0.7), yy_))
        for (px, py) in _line_px(pts):
            if 0 <= px < w and 0 <= py < h and al[py, px]:
                lt = q[py, px] < 0.35
                rgb[py, px] = rgb[py, px] * (0.62 if lt else 0.78)
                if lt and px - 1 >= 0 and al[py, px - 1]:
                    rgb[py, px - 1] = np.minimum(rgb[py, px - 1] * 1.22 + 8, 255)
    # the foot: ash fans, then sparse green
    foot = np.clip((t - 0.80) / 0.2, 0, 1)
    rgb = mix(rgb, ramp(cols(*VOLC), 0.45 + 0.2 * lam + 0.08 * st), foot * 0.6)
    # the lava's glow on the upper slopes
    glow = np.exp(-np.clip(Y - rim_y, 0, None) / 26) * np.exp(-(np.abs(X - cx) / 60) ** 2)
    rgb = glaze(rgb, glow * 0.45, P('blood3'))
    # old black flows
    for k, pts in enumerate(VOLCANO_OLD):
        ln = wobble_line(pts, seed + 20 + k, amp=1.2, sigma=6)
        inf = line_info(ln, shape=(h, w), smooth=4)
        wd = 3 + 3 * np.clip(inf['s'][inf['i']] / inf['len'], 0, 1) + noise((h, w), 3, seed + 30 + k) * 1.2
        m = (inf['d'] < wd) & al
        bv = 0.25 + 0.25 * (lam > 0) + 0.12 * st
        rgb[m] = ramp(cols('char0', 'char1', 'char2', 'ash2', 'ash3', 'ash4'), bv)[m]
    # glowing flows: crust edge, red body, bright core
    lava_core = np.zeros((h, w), bool)
    for k, pts in enumerate(VOLCANO_FLOWS):
        ln = wobble_line(pts, seed + 40 + k, amp=1.0, sigma=5)
        inf = line_info(ln, shape=(h, w), smooth=4)
        f = inf['s'][inf['i']] / inf['len']
        wd = (2.8 - 1.4 * f) + 0.5 * noise((h, w), 3, seed + 50 + k)
        d = inf['d']
        crust = (d < wd + 1.2) & al
        body = (d < wd) & al
        core = (d < wd * 0.45) & al & (noise((h, w), 2, seed + 60 + k) > -0.6 + f)
        rgb[crust] = ramp(cols('char0', 'char1', 'blood1'), 0.3 + 0.3 * (1 - f))[crust]
        rgb[body] = ramp(cols(*LAVA), 0.55 - 0.25 * f + 0.1 * st)[body]
        rgb[core] = ramp(cols(*LAVA), 0.92 - 0.2 * f)[core]
        lava_core |= body
    # the crater: the far inner wall lit red, the lava lake, the near rim with its breach
    ex, ey, erx, ery = cx, rim_y + 4, rim_hw + 1, 9.5
    e = ((X - ex) / erx) ** 2 + ((Y - ey) / ery) ** 2
    rimn = noise((h, w), 1.5, seed + 70) * 0.12
    crater = e < 1.0 + rimn
    pit = ((X - ex) / (erx - 6)) ** 2 + ((Y - ey - 1.5) / (ery - 3.5)) ** 2 < 1.0
    wall = crater & ~pit & (Y < ey)
    rgb[wall] = ramp(cols('char0', 'blood0', 'blood1', 'blood2', 'copper2'), 0.3 + 0.5 * np.clip((Y - (ey - ery)) / ery, 0, 1) + 0.1 * st)[wall]
    lv = 0.65 + 0.3 * (1 - np.clip(e / 0.6, 0, 1)) + 0.1 * noise((h, w), 1.5, seed + 71)
    crack = np.abs(noise((h, w), 2.2, seed + 72)) < 0.08
    rgb[pit] = ramp(cols(*LAVA), lv - 0.35 * crack)[pit]
    lip = crater & ~pit & (Y >= ey)
    rgb[lip] = ramp(cols(*VLIT), 0.55 - 0.3 * (X[lip] - cx) / erx + 0.05 * st[lip])
    breach = lip & (np.abs(X - cx) < 5) & (Y > ey + 4)
    rgb[breach] = ramp(cols(*LAVA), 0.85)
    lava_core |= pit | breach
    al |= crater
    # jagged rocks on the rim
    r = random.Random(seed)
    for k in range(9):
        a = r.uniform(math.pi * 1.05, math.pi * 1.95)
        px, py = ex + math.cos(a) * (erx - 1), ey + math.sin(a) * (ery - 1)
        hgt = r.randint(2, 4)
        for j in range(hgt):
            for i_ in range(-(hgt - j) // 2, (hgt - j) // 2 + 1):
                yy_, xx_ = int(py) - j, int(px) + i_
                if 0 <= yy_ < h and 0 <= xx_ < w:
                    rgb[yy_, xx_] = ramp(cols(*VLIT), 0.45 - 0.2 * i_ / max(1, hgt))
                    al[yy_, xx_] = True
    idx = quantize(rgb).astype(np.int16)
    idx[~al] = -1
    bottom = Y > by + 4
    idx = ink_outline(idx, al, ci('char0'), bottom_open=bottom & ~crater, seed=seed + 80,
                      rim=glaze_table(P('fire4'), 0.25), rim_mask=(q < -0.2) & ~crater)
    # the near rim's edge drawn again over the lava, so the lake sits inside the crater
    rim_line = pit & ~shifted(pit, -1, 0) & ~breach
    idx[rim_line & (Y > ey)] = ci('char1')
    return idx, 170 - 0, by, lava_core


def volcano_sprite():
    idx, ax, ay, lava = paint_volcano()
    sp = Spr(idx, ax, ay, 122, 330, key=330, shadow=40, sh_alpha=0.5)
    sp.lava = lava
    return sp


# ====================================================================== the cave




# ====================================================================== trees
LEAF_WARM = ['nleaf2', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5', 'leaf5']
LEAF_COOL = ['nleaf1', 'nleaf2', 'jade1', 'jade2', 'jade3', 'jade4', 'leaf4']
PINE = ['nleaf1', 'nleaf2', 'jade1', 'jade2', 'jade3', 'jade4', 'leaf4']
BLOSSOM = ['bark2', 'pink0', 'pink1', 'pink2', 'pink3', 'pink4', 'cloud3']
AUTUMN = ['bark1', 'copper1', 'copper2', 'copper3', 'gold3', 'gold4']
SPIRIT_W = ['ashleaf2', 'ashleaf3', 'ashleaf4', 'ashleaf5', 'mist5', 'silroot5', 'cloud3']
SPIRIT_LEAF = ['mistberry2', 'lilac1', 'lilac2', 'ashleaf4', 'lilac3', 'lilac4', 'mist6']
LIGHT3 = np.array([-0.55, -0.62, 0.56])
LIGHT3 = LIGHT3 / np.linalg.norm(LIGHT3)


def _crown_rgb(w, h, lobes, warm, cool, seed, dab=0.10):
    """Light a crown made of round lobes (x, y, r) like a little sphere cluster and paint it with
    leafy dabs. Returns rgb, alpha."""
    Y, X = np.mgrid[0:h, 0:w].astype(float) + 0.5
    hgt = np.full((h, w), -1.0)
    nx = np.zeros((h, w))
    ny = np.zeros((h, w))
    for (lx, ly, lr) in lobes:
        dx, dy = (X - lx) / lr, (Y - ly) / (lr * 0.92)
        d2 = dx * dx + dy * dy
        z = np.sqrt(np.clip(1 - d2, 0, 1)) * lr + (h - ly) * 0.15
        take = (d2 < 1) & (z > hgt)
        hgt = np.where(take, z, hgt)
        nx = np.where(take, dx, nx)
        ny = np.where(take, dy, ny)
    al = hgt > -1
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    lam = nx * LIGHT3[0] + ny * LIGHT3[1] + nz * LIGHT3[2]
    r = rng_of(seed)
    dabs_ = (r.random((h, w)) < 0.22)
    dab_v = np.where(dabs_, np.where(r.random((h, w)) < 0.5 + 0.4 * lam, dab, -dab), 0)
    dab_v = ndi.maximum_filter(dab_v, size=(1, 2)) * (dab_v >= 0) + ndi.minimum_filter(dab_v, size=(1, 2)) * (dab_v < 0)
    v = 0.30 + 0.62 * np.clip(lam, -0.2, 1) + dab_v
    t_cool = np.clip(0.75 - 1.2 * lam, 0, 1)
    rgb = mix(ramp(cols(*warm), v), ramp(cols(*cool), v - 0.05), t_cool)
    return rgb, al, lam


def sp_broadleaf(r_, seed, warm=LEAF_WARM, cool=LEAF_COOL, trunk=3, fruit=None, ink='nleaf0'):
    rnd = random.Random(seed)
    w = int(2 * r_ + 6)
    h = int(2 * r_ * 0.95 + trunk + 6)
    cx, cy = w / 2, r_ + 3
    lobes = [(cx, cy, r_)]
    for k in range(rnd.randint(2, 4)):
        a = rnd.uniform(-math.pi, 0.4)
        lr = r_ * rnd.uniform(0.5, 0.72)
        lobes.append((cx + math.cos(a) * r_ * 0.5, cy + math.sin(a) * r_ * 0.45, lr))
    rgb, al, lam = _crown_rgb(w, h, lobes, warm, cool, seed)
    by = int(cy + r_ * 0.85)
    tx = int(cx - 0.5)
    for j in range(trunk + 1):
        yy_ = by + j - 1
        if yy_ < h:
            for i_ in range(2 if r_ >= 4 else 1):
                if not al[yy_, tx + i_] or j > 1:
                    rgb[yy_, tx + i_] = P('wood2') if i_ == 0 else P('wood1')
                    al[yy_, tx + i_] = True
    if fruit is not None:
        for k in range(max(2, int(r_ * 1.4))):
            fx, fy = int(cx + rnd.uniform(-r_ * 0.7, r_ * 0.7)), int(cy + rnd.uniform(-r_ * 0.5, r_ * 0.6))
            if 0 <= fy < h and 0 <= fx < w and al[fy, fx]:
                rgb[fy, fx] = P(fruit)
    idx = quantize(rgb).astype(np.int16)
    idx[~al] = -1
    idx = ink_outline(idx, al, ci(ink), seed=seed, rim=glaze_table(P('gold4'), 0.3),
                      rim_mask=(lam > 0.55))
    return idx, cx, by + trunk


def sp_pine(hh, seed, snowy=False):
    rnd = random.Random(seed)
    wd = max(5, int(hh * 0.62))
    w, h = wd + 5, hh + 5
    cx = w / 2
    rgb = np.zeros((h, w, 3), np.float32)
    al = np.zeros((h, w), bool)
    tiers = 3 if hh < 12 else 4
    top = 2
    base = hh - 1
    for k in range(tiers):
        f0 = k / tiers
        ty0 = top + (base - top) * f0 * 0.85
        ty1 = top + (base - top) * (f0 + 1.0 / tiers) + 1
        half = (wd / 2) * (0.45 + 0.55 * (k + 1) / tiers)
        for yy_ in range(int(ty0), min(h, int(ty1) + 1)):
            tt = max(0.0, (yy_ - ty0) / max(1, ty1 - ty0))
            hw_ = half * tt ** 0.9 + 0.5
            for xx_ in range(w):
                dx = xx_ + 0.5 - cx
                if abs(dx) <= hw_:
                    lit = dx < -0.2
                    v = (0.62 if lit else 0.34) + 0.18 * (1 - tt) * lit - 0.10 * (abs(dx) > hw_ - 1.2) * (not lit)
                    v += 0.06 * (rnd.random() < 0.25)
                    rgb[yy_, xx_] = ramp(cols(*PINE), v)
                    if snowy and tt < 0.35 and lit:
                        rgb[yy_, xx_] = P('cloud2')
                    al[yy_, xx_] = True
    by = base + 2
    for j in range(2):
        rgb[base + j, int(cx - 0.5)] = P('wood1')
        al[base + j, int(cx - 0.5)] = True
    idx = quantize(rgb).astype(np.int16)
    idx[~al] = -1
    idx = ink_outline(idx, al, ci('nleaf0'), seed=seed)
    return idx, cx, by


def sp_willow(r_, seed):
    idx, cx, by = sp_broadleaf(r_, seed, warm=['nleaf2', 'jade1', 'leaf2', 'leaf3', 'leaf4', 'alien3'],
                               cool=LEAF_COOL, trunk=2)
    # drooping strands
    rnd = random.Random(seed)
    h, w = idx.shape
    for k in range(int(r_ * 2)):
        x = int(rnd.uniform(2, w - 2))
        col = np.nonzero(idx[:, x] >= 0)[0]
        if len(col):
            y = col.max()
            for j in range(rnd.randint(1, 3)):
                if y + j < h:
                    idx[y + j, x] = ci('leaf2') if j < 2 else ci('nleaf1')
    return idx, cx, by


def sp_spirit(hh, seed):
    """A dead ash of the Ashwood, standing up out of the withered canopy: a pale silver trunk
    with flared roots, lit on its left, twisting up into two or three bare boughs that fork into
    up-curling twigs, inked on the shadow side, with a few glowing spirit-buds on the tips."""
    rnd = random.Random(seed)
    w, h = int(hh * 1.1) + 6, hh + 4
    cx = w / 2
    V = np.full((h, w), -9.0, np.float32)
    lean = rnd.uniform(-0.10, 0.10)

    def put_px(x, y, v):
        xi, yi = int(round(x)), int(round(y))
        if 0 <= xi < w and 0 <= yi < h:
            V[yi, xi] = max(V[yi, xi], v)

    def bough(x, y, ang, ln, depth):
        steps = max(2, int(ln))
        for s_ in range(steps):
            ang += rnd.uniform(-0.16, 0.16) - 0.06 * math.cos(ang)   # twigs curl upward
            x += math.cos(ang)
            y += math.sin(ang)
            put_px(x, y, 0.80 if math.cos(ang) < 0.2 else 0.58)
        if depth > 0:
            for k in range(rnd.choice((1, 2, 2))):
                bough(x, y, ang + rnd.uniform(-0.75, 0.75), ln * rnd.uniform(0.45, 0.65), depth - 1)
        else:
            tips.append((x, y))

    tips = []
    # the trunk: two pixels wide, lit left, curving with its lean
    x, y = cx - 0.5, h - 3.0
    top = hh * rnd.uniform(0.50, 0.60)
    ang = -math.pi / 2 + lean
    forks = []
    for s_ in range(int(top)):
        ang += rnd.uniform(-0.07, 0.07) - 0.15 * (ang + math.pi / 2 - lean)
        x += math.cos(ang)
        y += math.sin(ang)
        put_px(x, y, 0.92)
        put_px(x + 1, y, 0.55)
        if hh >= 24 and s_ < top * 0.7:
            put_px(x - 1, y, 0.75)
        if s_ > top * 0.45 and rnd.random() < 0.18:
            forks.append((x, y, ang))
    put_px(cx - 2.5, h - 3, 0.7)        # root flare
    put_px(cx + 1.5, h - 3, 0.35)
    put_px(cx + 2.5, h - 2, 0.30)
    for k in range(rnd.choice((2, 3))):
        a = -math.pi / 2 + (-0.85 + 1.7 * (k + rnd.uniform(0.2, 0.8)) / 3)
        bough(x, y, a, hh * rnd.uniform(0.22, 0.32), 2)
    for (fx, fy, fa) in forks[:2]:
        side = rnd.choice((-1, 1))
        bough(fx, fy, fa + side * rnd.uniform(0.7, 1.0), hh * rnd.uniform(0.14, 0.2), 1)
    al = V > -1
    rgb = ramp(cols('ashleaf2', 'ashleaf3', 'ashleaf4', 'ashleaf5', 'ashleaf6', 'silroot4'), np.clip(V, 0, 1))
    idx = quantize(rgb).astype(np.int16)
    idx[~al] = -1
    # ink on the shadow (right) side and under each bough, so the pale wood reads on any ground
    sh = al & ~shifted(al, 0, -1)                # pixel with nothing to its right
    inkm = shifted(sh, 0, 1) & ~al
    inkb = shifted(al, 1, 0) & ~al & (np.mgrid[0:h, 0:w][0] < h - 4)
    idx[inkm | inkb] = ci('night2')
    # spirit buds: a few soft glowing points on the twig tips
    rnd.shuffle(tips)
    for (tx, ty) in tips[:rnd.randint(1, 3)]:
        xi, yi = int(round(tx)), int(round(ty))
        if 1 <= xi < w - 1 and 1 <= yi < h - 1:
            idx[yi, xi] = ci('spirit5')
            for (dx, dy) in ((-1, 0), (1, 0), (0, -1)):
                if idx[yi + dy, xi + dx] < 0:
                    idx[yi + dy, xi + dx] = ci('spirit3')
    return idx, cx, h - 2


def sp_bush(r_, seed, warm=LEAF_WARM, cool=LEAF_COOL, flowers=None):
    rnd = random.Random(seed)
    w, h = int(2 * r_ + 5), int(2 * r_ + 3)
    lobes = [(w / 2 + rnd.uniform(-1, 1) * r_ * 0.5, h - r_ - 1.5, r_ * rnd.uniform(0.7, 1.0)) for _ in range(3)]
    rgb, al, lam = _crown_rgb(w, h, lobes, warm, cool, seed)
    if flowers:
        for k in range(int(r_ * 2)):
            fx, fy = int(rnd.uniform(1, w - 1)), int(rnd.uniform(1, h - 1))
            if al[fy, fx] and lam[fy, fx] > 0.2:
                rgb[fy, fx] = P(rnd.choice(flowers))
    idx = quantize(rgb).astype(np.int16)
    idx[~al] = -1
    idx = ink_outline(idx, al, ci('nleaf0'), seed=seed)
    return idx, w / 2, h - 1


_TREES = {}


def tree_spr(kind, size, var):
    key = (kind, size, var)
    if key not in _TREES:
        s = 7000 + zlib.crc32(repr(key).encode()) % 100000
        if kind == 'oak':
            _TREES[key] = sp_broadleaf(size, s)
        elif kind == 'autumn':
            _TREES[key] = sp_broadleaf(size, s, warm=AUTUMN, cool=['bark0', 'bark1', 'copper1', 'copper2', 'copper3'])
        elif kind == 'blossom':
            _TREES[key] = sp_broadleaf(size, s, warm=BLOSSOM, cool=['bark1', 'pink0', 'pink1', 'pink2', 'purp2'], ink='bark0')
        elif kind == 'fruit':
            _TREES[key] = sp_broadleaf(size, s, trunk=2, fruit=random.Random(s).choice(['red4', 'fire3', 'gold3']))
        elif kind == 'pine':
            _TREES[key] = sp_pine(size, s)
        elif kind == 'snowpine':
            _TREES[key] = sp_pine(size, s, snowy=True)
        elif kind == 'willow':
            _TREES[key] = sp_willow(size, s)
        elif kind == 'spirit':
            _TREES[key] = sp_spirit(size, s)
        elif kind == 'bush':
            _TREES[key] = sp_bush(size, s)
        elif kind == 'flowerbush':
            _TREES[key] = sp_bush(size, s, flowers=['pink3', 'cloud3', 'gold4', 'lilac3'])
        elif kind == 'ashbush':
            _TREES[key] = sp_bush(size, s, warm=SPIRIT_LEAF, cool=['ash1', 'ashleaf1', 'ashleaf2', 'ashleaf3'])
    return _TREES[key]


def tree_at(kind, size, x, y, rnd, key=None, nvar=5):
    idx, ax, ay = tree_spr(kind, size, rnd.randrange(nvar))
    sh = {'pine': 0.55, 'snowpine': 0.5, 'spirit': 0.45}.get(kind, 0.75) * idx.shape[0]
    return Spr(idx, ax, ay, x, y, key=key, shadow=sh, sh_alpha=0.42)


CANOPY = {   # kind: (warm ramp, cool ramp)
    'oak': (LEAF_WARM, LEAF_COOL),
    'pine': (PINE, ['indigo0', 'nleaf0', 'nleaf1', 'nleaf2', 'jade1', 'jade2', 'jade3']),
    'autumn': (AUTUMN, ['bark0', 'bark1', 'copper1', 'copper2', 'copper3']),
    'blossom': (BLOSSOM, ['bark1', 'pink0', 'pink1', 'pink2', 'purp2']),
}
CK = list(CANOPY)


def paint_canopy(crowns, seed, bin_px=6, ink='nleaf0', trunks=('wood2', 'wood1')):
    """A forest painted as one canopy: every crown (round lobes, or a pine's tiered cone) is lit
    from the upper left like a little dome; lower crowns stand in front of higher ones, a dark
    crease where one overlaps another, the clump's outer edge inked heavier on its shadow side,
    trunks peeping out under its lower edge. Returned as horizontal strips (sprites) so the
    mountains and houses can stand in front of or behind each part."""
    Z = np.full((H, W), -1e9, np.float32)
    OW = np.full((H, W), -1, np.int32)
    LAM = np.zeros((H, W), np.float32)
    KD = np.zeros((H, W), np.int8)
    rnd = random.Random(seed)
    for k, (x, y, r_, kind) in enumerate(crowns):
        if kind == 'pine':
            hh, hw = r_ * 2.7, r_ * 1.05
            x0, x1, y0, y1 = int(x - hw - 1), int(x + hw + 2), int(y - hh - 1), int(y + 1)
        else:
            x0, x1, y0, y1 = int(x - r_ * 1.6 - 1), int(x + r_ * 1.6 + 2), int(y - r_ * 2.2 - 1), int(y + 1)
        xs0, ys0, xs1, ys1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if xs0 >= xs1 or ys0 >= ys1:
            continue
        Yl, Xl = np.mgrid[ys0:ys1, xs0:xs1].astype(np.float32) + 0.5
        if kind == 'pine':
            tt = np.clip((Yl - (y - hh)) / hh, 0, 1)
            tiers = 3 if r_ < 3.5 else 4
            ft = np.mod(tt * tiers, 1.0)
            half = hw * (0.35 + 0.65 * tt) * (0.55 + 0.45 * ft) + 0.3
            dx = Xl - x
            inside = (np.abs(dx) < half) & (Yl > y - hh) & (Yl <= y)
            z = (1 - np.abs(dx) / np.maximum(half, 0.5)) * hw * 0.7 + y * 0.8
            lam = -0.9 * dx / np.maximum(half, 0.5) + 0.25 * (1 - ft) - 0.2
        else:
            lobes = [(x, y - r_ * 1.05, r_)]
            for j in range(rnd.randint(1, 3)):
                a = rnd.uniform(-math.pi, 0.3)
                lobes.append((x + math.cos(a) * r_ * 0.55, y - r_ * 1.05 + math.sin(a) * r_ * 0.5, r_ * rnd.uniform(0.5, 0.75)))
            z = np.full(Xl.shape, -1e9, np.float32)
            lam = np.zeros(Xl.shape, np.float32)
            for (lx, ly, lr) in lobes:
                ddx, ddy = (Xl - lx) / lr, (Yl - ly) / (lr * 0.92)
                d2 = ddx * ddx + ddy * ddy
                zz = np.sqrt(np.clip(1 - d2, 0, 1)) * lr + y * 0.8
                tk = (d2 < 1) & (zz > z)
                nz = np.sqrt(np.clip(1 - d2, 0, 1))
                ll = ddx * LIGHT3[0] + ddy * LIGHT3[1] + nz * LIGHT3[2]
                z = np.where(tk, zz, z)
                lam = np.where(tk, ll, lam)
            inside = z > -1e8
        sub = Z[ys0:ys1, xs0:xs1]
        take = inside & (z > sub)
        sub[take] = z[take]
        OW[ys0:ys1, xs0:xs1][take] = k
        LAM[ys0:ys1, xs0:xs1][take] = lam[take]
        KD[ys0:ys1, xs0:xs1][take] = CK.index(kind)
    al = OW >= 0
    if not al.any():
        return [], al
    oy = np.array([c[1] for c in crowns] + [0], np.float32)[OW]
    r = rng_of(seed)
    dab = (r.random((H, W)) < 0.2) * np.where(r.random((H, W)) < 0.5 + 0.4 * LAM, 0.10, -0.10)
    v = 0.30 + 0.60 * np.clip(LAM, -0.25, 1) + dab
    # creases: a crown tucked behind the one below it goes darker along their seam
    below = shifted(OW, -1, 0, -1)
    right = shifted(OW, 0, -1, -1)
    oyb = np.array([c[1] for c in crowns] + [0], np.float32)[below]
    oyr = np.array([c[1] for c in crowns] + [0], np.float32)[right]
    crease = al & (((below != OW) & (below >= 0) & (oyb > oy)) | ((right != OW) & (right >= 0) & (oyr > oy + 1)))
    v = v - 0.22 * crease
    rgb = np.zeros((H, W, 3), np.float32)
    for i, kname in enumerate(CK):
        m = al & (KD == i)
        if not m.any():
            continue
        warm, cool = CANOPY[kname]
        tc = np.clip(0.75 - 1.2 * LAM[m], 0, 1)[:, None]
        rgb[m] = ramp(cols(*warm), v[m]) * (1 - tc) + ramp(cols(*cool), v[m] - 0.05) * tc
    ys, xs = np.nonzero(al)
    idx = np.full((H, W), -1, np.int16)
    idx[ys, xs] = quantize(rgb[ys, xs][:, None, :])[:, 0]
    idx = despeckle(idx, mask=al, passes=1)
    # the clump's edge: ink, heavier on the shadow (right, lower) side; trunks under the lower edge
    idx = ink_outline(idx, al, ci(ink), seed=seed + 1)
    trunk = np.zeros((H, W), bool)
    for k, (x, y, r_, kind) in enumerate(crowns):
        xi, yi = int(x), int(y)
        if 0 <= xi < W and 0 < yi < H - 3 and al[yi - 1, xi] and OW[yi - 1, xi] == k and not al[yi + 1, xi]:
            for j in range(2 if kind != 'pine' else 1):
                if yi + j < H:
                    idx[yi + j, xi] = ci(trunks[0]) if j == 0 else ci(trunks[1])
                    trunk[yi + j, xi] = True
                    OW[yi + j, xi] = k
    al |= trunk
    oy = np.array([c[1] for c in crowns] + [0], np.float32)[OW]
    bins = (oy // bin_px).astype(int)
    out = []
    for b in np.unique(bins[al]):
        m = al & (bins == b)
        ys, xs = np.nonzero(m)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        sub = np.where(m[y0:y1, x0:x1], idx[y0:y1, x0:x1], -1).astype(np.int16)
        sp = Spr(sub, 0, 0, x0, y0, key=b * bin_px + bin_px - 0.5, shadow=7, sh_alpha=0.5)
        out.append(sp)
    return out, al


ASH_PAL = {   # six tones each, dark -> light: deep violet-charcoal belly up to a pale lavender top
    'ash': ['night2', 'ashleaf1', 'ashleaf2', 'ashleaf3', 'ashleaf4', 'ashleaf5'],
    'lavender': ['night2', 'purp0', 'purp1', 'purp2', 'purp3', 'lilac4'],
    'violet': ['night1', 'night2', 'night3', 'night4', 'night5', 'purp2'],
    'slate': ['night1', 'ashleaf0', 'ashleaf1', 'mist0', 'mist1', 'mist3'],
    'dead': ['night0', 'night1', 'ash0', 'night2', 'ash1', 'ashleaf1'],
}
ASH_PAL_K = list(ASH_PAL)


def _ash_clusters(rnd, x, cb, kind, rx, ry):
    """The leaf clusters of one broad, round or dead Ashwood crown, as (x, y, r); cb is the
    crown's lower edge."""
    L = []
    cy = cb - ry
    big = kind != 'dead'
    if kind == 'broad':
        # a broad, flat, spreading crown: a row of clumps under a ragged top
        m = rnd.choice((3, 3, 4))
        for j in range(m):
            fx = -0.62 + 1.24 * j / (m - 1)
            L.append((x + fx * rx * 0.85 + rnd.uniform(-0.4, 0.4), cy + rnd.uniform(0.1, 0.35) * ry,
                      ry * rnd.uniform(0.7, 0.85)))
    else:
        # one big clump and one to three smaller ones round its shoulders
        L.append((x, cy, ry * (1.0 if big else 0.8)))
        for j in range(rnd.randint(1, 3)):
            a = rnd.uniform(-math.pi, 0.3)
            L.append((x + math.cos(a) * rx * 0.55, cy + math.sin(a) * ry * 0.5,
                      ry * rnd.uniform(0.5, 0.72) * (1.0 if big else 0.8)))
    # leaf clusters over the whole crown in staggered rows (each row tucked under the one in
    # front of it, so every clump shows a lit upper rim), poking out past its edge
    step = 2.5 if big else 2.9
    nrow = max(2, int(2 * ry / step) + 1)
    for j in range(nrow):
        fy = -1.0 + 2.0 * (j + 0.5) / nrow
        half = math.sqrt(max(0.0, 1 - fy * fy)) * rx * 1.02
        if kind == 'broad':
            half = rx * 1.02 * math.sqrt(max(0.0, 1 - ((fy - 0.4) / 1.4) ** 2))
        n = max(1, int(2 * half / step + 0.5))
        for i in range(n):
            fx = (i + 0.5 + (0.5 if j % 2 else 0) - 0.25) / n * 2 - 1
            if abs(fx) > 1.05:
                continue
            if not big and rnd.random() < 0.3:
                continue
            L.append((x + fx * half + rnd.uniform(-0.5, 0.5), cy + fy * ry * 0.95 + rnd.uniform(-0.4, 0.4),
                      rnd.uniform(1.45, 1.95) if big else rnd.uniform(1.0, 1.35)))
    # and small tufts along the upper rim: a ragged, feathery edge
    nr = int(math.pi * rx / (1.8 if big else 2.4))
    for j in range(nr):
        a = -math.pi + math.pi * 1.1 * (j + rnd.uniform(0.2, 0.8)) / nr - 0.05
        rr = rnd.uniform(0.85, 1.02)
        L.append((x + math.cos(a) * rx * rr, cy + math.sin(a) * ry * rr * (0.8 if kind == 'broad' else 1.0),
                  rnd.uniform(1.0, 1.4) if big else rnd.uniform(0.8, 1.1)))
    return L


def paint_ash_canopy(crowns, seed, bin_px=6):
    """The Ashwood's withered canopy, crown by crown: broad flat spreading crowns on tall trunks,
    round ones, narrow spires, and a few nearly black dead ones. Each crown is a heap of small
    leaf clusters (so its rim is ragged and feathery, never a smooth pebble), lit from the upper
    left as a whole and cluster by cluster, each in its own colour - ash-grey, lavender,
    violet-grey or slate - with pale lavender on top and deep violet-charcoal underneath. Lower
    crowns stand in front of higher ones with a dark crease between; the ink runs only round the
    shadowed side. Trunks show under the crowns (long ones at the forest's edge).
    crowns: (x, ground y, kind, rx, ry, trunk, palette)."""
    rnd = random.Random(seed)
    Z = np.full((H, W), -1e9, np.float32)
    OW = np.full((H, W), -1, np.int32)
    LAM = np.zeros((H, W), np.float32)
    LCL = np.zeros((H, W), np.float32)
    for k, (x, y, kind, rx, ry, th, pal) in enumerate(crowns):
        cb = y - th
        cy = cb - ry
        x0, x1 = int(x - rx - 3), int(x + rx + 4)
        y0, y1 = int(cb - 2 * ry - 3), int(cb + 2)
        xs0, ys0, xs1, ys1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if xs0 >= xs1 or ys0 >= ys1:
            continue
        Yl, Xl = np.mgrid[ys0:ys1, xs0:xs1].astype(np.float32) + 0.5
        if kind == 'spire':
            # a narrow spire, its sides notched into drooping tiers of feathery boughs
            top = cb - 2 * ry
            tt = np.clip((Yl - top) / (2 * ry), 0, 1)              # 0 at the tip, 1 at the foot
            tiers = max(3, int(2 * ry / 2.4))
            ft = np.mod(tt * tiers + rnd.random(), 1.0)
            lean = rnd.uniform(-0.08, 0.08)
            jit = np.array([rnd.uniform(-0.35, 0.35) for _ in range(ys1 - ys0)], np.float32)[:, None]
            half = rx * tt ** 0.6 * (1.25 - 0.3 * tt) * (0.68 + 0.32 * ft) + 0.45 + jit * tt
            dx = Xl - (x + lean * (cb - Yl))
            sp_in = (np.abs(dx) < half) & (Yl >= top) & (Yl < cb + 0.6)
            z = np.where(sp_in, (1 - np.abs(dx) / np.maximum(half, 0.5)) * rx * 0.7 + y * 0.8, -1e9)
            lam = -0.75 * dx / np.maximum(half, 0.5) + 0.45 * (1 - ft) + 0.12 - 0.25 * tt
            lcl = lam * 0.6
        else:
            # the crown's own form, lit from the upper left, and its leaf clusters
            dxn, dyn = (Xl - x) / rx, (Yl - cy) / ry
            nzc = np.sqrt(np.clip(1 - dxn * dxn - dyn * dyn, 0, 1))
            lam_c = np.clip(dxn, -1, 1) * LIGHT3[0] + np.clip(dyn, -1, 1) * LIGHT3[1] + nzc * LIGHT3[2]
            z = np.full(Xl.shape, -1e9, np.float32)
            lam = lam_c
            lcl = np.zeros(Xl.shape, np.float32)
            for (lx, ly, lr) in _ash_clusters(rnd, x, cb, kind, rx, ry):
                ddx, ddy = (Xl - lx) / lr, (Yl - ly) / (lr * 0.9)
                d2 = ddx * ddx + ddy * ddy
                nz = np.sqrt(np.clip(1 - d2, 0, 1))
                zz = (ly - cy) * 0.35 + nz * 1.2 + y * 0.8 - (lr > 2.2) * 2.0
                tk = (d2 < 1) & (zz > z)
                ll = ddx * LIGHT3[0] + ddy * LIGHT3[1] + nz * LIGHT3[2]
                z = np.where(tk, zz, z)
                lcl = np.where(tk, ll, lcl)
        inside = (z > -1e8) & (Yl < cb + 0.6)
        sub = Z[ys0:ys1, xs0:xs1]
        take = inside & (z > sub)
        sub[take] = z[take]
        OW[ys0:ys1, xs0:xs1][take] = k
        LAM[ys0:ys1, xs0:xs1][take] = lam[take]
        LCL[ys0:ys1, xs0:xs1][take] = lcl[take]
    al = OW >= 0
    if not al.any():
        return [], al
    # a ragged, feathery rim: leaf tips poke out over the top and droop under the belly
    hsh = rng_of(seed + 3).random((H, W))
    up = ~al & shifted(al, -1, 0, False) & (hsh < 0.30)
    dn = ~al & shifted(al, 1, 0, False) & (hsh > 0.72)
    OW[up] = shifted(OW, -1, 0, -1)[up]
    LAM[up] = 0.75
    OW[dn] = shifted(OW, 1, 0, -1)[dn]
    LAM[dn] = -0.45
    al = OW >= 0
    oyv = np.array([c[1] for c in crowns] + [0], np.float32)
    pav = np.array([c[6] for c in crowns] + [0], np.int8)
    oy = oyv[OW]
    # shaded in six flat tones: the crown's dome sets the light, each leaf cluster bends the
    # band edges round itself, so the light breaks into clumps and the shadow is scalloped
    s = 0.55 * LAM + 0.6 * LCL
    s = np.where(up, 0.8, np.where(dn, -0.5, s))
    tone = np.digitize(s, (-0.12, 0.2, 0.48, 0.74, 0.95)).astype(np.int8)
    below = shifted(OW, -1, 0, -1)
    right = shifted(OW, 0, -1, -1)
    crease = al & (((below != OW) & (below >= 0) & (oyv[below] > oy)) |
                   ((right != OW) & (right >= 0) & (oyv[right] > oy + 1)))
    tone = np.clip(tone - crease * 2, 0, 5)
    PAL = pav[OW]
    idx = np.full((H, W), -1, np.int16)
    for i, nm in enumerate(ASH_PAL_K):
        tab = np.array([ci(c) for c in ASH_PAL[nm]], np.int16)
        m = al & (PAL == i)
        idx[m] = tab[tone[m]]
    idx = despeckle(idx, mask=al, passes=1)
    # leaf marks: here and there a dark pocket under a clump with a lit leaf tip above-left of it
    same = (shifted(OW, 1, 0, -1) == OW) & (shifted(OW, -1, 0, -1) == OW) & \
           (shifted(OW, 0, 1, -1) == OW) & (shifted(OW, 0, -1, -1) == OW) & (shifted(OW, 1, 1, -1) == OW)
    hs2 = rng_of(seed + 7).random((H, W))
    pock = al & same & (tone >= 2) & (tone <= 4) & (hs2 < 0.075)
    tip = shifted(pock, -1, -1, False) & al
    for i, nm in enumerate(ASH_PAL_K):
        tab = np.array([ci(c) for c in ASH_PAL[nm]], np.int16)
        m = pock & (PAL == i)
        idx[m] = tab[np.clip(tone[m] - 2, 0, 5)]
        m = tip & (PAL == i)
        idx[m] = tab[np.clip(tone[m] + 1, 0, 5)]
    # ink round the canopy's shadowed side only: the lit upper-left rims stay open and feathery
    inked = ink_outline(idx, al, ci('night0'), seed=seed + 1)
    lit_rim = al & (~shifted(al, 1, 0, False) | ~shifted(al, 0, 1, False)) & shifted(al, -1, 0, False) & shifted(al, 0, -1, False)
    lit_rim &= (s > 0.3)
    idx = np.where(lit_rim | (up & (s > 0.3)), idx, inked)
    # trunks under the crowns: two pixels wide (lit left) under a tall crown, with a fork at the
    # top under a broad one; only where no nearer crown stands in front
    def put(xx_, yy_, col, k):
        if 0 <= yy_ < H and 0 <= xx_ < W and (OW[yy_, xx_] < 0 or oyv[OW[yy_, xx_]] < oyv[k]):
            idx[yy_, xx_] = ci(col)
            OW[yy_, xx_] = k
    for k, (x, y, kind, rx, ry, th, pal) in enumerate(crowns):
        xi, yb = int(x), int(y)
        cb = int(round(y - th))
        wide = th >= 3.5 and kind != 'spire'
        lit = 'ashleaf4' if th >= 5 else 'ashleaf3'
        for yy_ in range(cb, yb + 1):
            if wide:
                put(xi - 1, yy_, lit, k)
                put(xi, yy_, 'night2', k)
            else:
                put(xi, yy_, 'ashleaf2' if yy_ < yb else 'night2', k)
        if wide:
            put(xi - 2, yb, 'ashleaf2', k)          # root flare
            put(xi + 1, yb, 'night1', k)
            if kind == 'broad' and th >= 4:
                put(xi - 2, cb, lit, k)
                put(xi + 1, cb, 'ashleaf2', k)
    al = OW >= 0
    oy = oyv[np.clip(OW, 0, None)]
    bins = (oy // bin_px).astype(int)
    out = []
    for b in np.unique(bins[al]):
        m = al & (bins == b)
        ys, xs = np.nonzero(m)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        sub = np.where(m[y0:y1, x0:x1], idx[y0:y1, x0:x1], -1).astype(np.int16)
        out.append(Spr(sub, 0, 0, x0, y0, key=b * bin_px + bin_px - 0.5, shadow=6, sh_alpha=0.5))
    return out, al


FORESTS = [   # (polygon, mix, spacing, edge softness)
    # wooded hills north of Ketropolis
    ([(744, 160), (820, 140), (900, 150), (980, 150), (1040, 170), (1052, 230), (1010, 268),
      (950, 280), (880, 276), (800, 274), (752, 262), (724, 220)], 'mixed', 4.6),
    # the pine woods along the foot of the northern range
    ([(240, 150), (320, 168), (420, 172), (470, 166), (560, 176), (640, 176), (720, 160), (748, 140),
      (760, 190), (700, 200), (640, 208), (560, 194), (500, 196), (420, 190), (330, 194), (250, 200)], 'pine', 4.4),
    ([(830, 100), (900, 120), (980, 132), (1060, 140), (1090, 150), (1080, 180), (1000, 160),
      (920, 150), (850, 134)], 'pine', 4.6),
    ([(1120, 140), (1160, 150), (1176, 170), (1150, 200), (1120, 190)], 'pine', 4.8),
    # the forest on the round ridge beside the volcano
    ([(262, 250), (320, 220), (380, 206), (450, 210), (520, 236), (580, 270), (600, 320), (560, 350),
      (500, 352), (430, 352), (360, 360), (300, 360), (262, 330)], 'ridge', 4.6),
    # the volcano's skirts: thin pines
    ([(0, 300), (60, 318), (130, 336), (200, 334), (262, 300), (276, 350), (220, 372), (140, 370),
      (60, 360), (0, 352)], 'pine', 7.0),
    # foothills behind the lake
    ([(84, 372), (150, 356), (210, 350), (262, 362), (252, 396), (214, 400), (160, 402), (100, 410)], 'mixed', 5.0),
    # the west woods (under the fog)
    ([(0, 380), (60, 392), (104, 420), (110, 500), (96, 560), (40, 590), (0, 586)], 'mixed', 5.0),
    # a copse by the standing stones and one south of the farm
    ([(360, 332), (406, 326), (420, 344), (396, 360), (364, 352)], 'mixed', 4.6),
    ([(580, 420), (624, 414), (640, 436), (606, 444), (582, 438)], 'mixed', 4.6),
    # woods between the village and the city's south farms
    ([(640, 540), (690, 560), (700, 590), (660, 600), (630, 584)], 'mixed', 4.8),
    ([(1040, 560), (1076, 520), (1110, 540), (1130, 600), (1090, 630), (1050, 610)], 'mixed', 5.0),
]


def forest_mask(M):
    """Forests as one mask: hand-laid polygons with nibbled, noisy edges."""
    m = np.zeros((H, W), bool)
    for k, (poly, kind, sp) in enumerate(FORESTS):
        m |= warp_mask(poly_mask(poly), 6, 10, 800 + k)
    return m


def plant_trees(M, KEY, KIND, blocked):
    """Clumped forests and single trees -> list of Spr. KEY/KIND say which relief sprite (if any)
    covers each pixel: trees on a round mountain are drawn just after it, none on rock peaks."""
    yy, xx = M['yy'], M['xx']
    out = []
    rnd = random.Random(31)
    land = M['land'] & ~M['beach'] & ~M['cliff_face'] & ~M['sandbar']
    free = land & ~blocked & (M['water_d'] > 1.5) & ~dilate(M['road'], 1) & (M['rail_d'] > 5)
    free &= ~(KIND == 1)                       # no trees on rock and snow peaks
    free &= ~(KIND == 3)                       # nor on the volcano
    free &= ~M['field_mask'] | M['hedge']
    dens = noise((H, W), 9, 811)
    crowns = []
    taken = np.zeros((H, W), bool)
    for k, (poly, kind, sp) in enumerate(FORESTS):
        m = warp_mask(poly_mask(poly), 6, 10, 800 + k) & free & (dens > -0.55) & ~(KIND == 2) & ~taken
        taken |= m
        for (x, y) in poisson(m, sp * 0.82, 820 + k):
            yi = int(y)
            if kind == 'pine' or (kind == 'ridge' and rnd.random() < 0.3) or (kind == 'mixed' and rnd.random() < 0.18):
                crowns.append((x, y, rnd.uniform(2.6, 4.2), 'pine'))
            else:
                t = 'autumn' if rnd.random() < 0.012 else ('blossom' if rnd.random() < 0.004 else 'oak')
                crowns.append((x, y, rnd.uniform(2.8, 5.0), t))
    crowns.sort(key=lambda c: c[1])
    strips, can = paint_canopy(crowns, 830)
    out += strips
    M['canopy'] = can
    # the Ashwood: dead spirit ashes, thick, thinning at its edge, cleared round the camp and
    # where Ketropolis has been felling
    at = M['ash_t']
    camp = np.hypot(xx - CAMP[0], (yy - CAMP[1]) * 1.3) < 26
    felled = np.hypot((xx - LOGGING[0]) / 40, (yy - LOGGING[1]) / 50) < 1
    m = land & (at > 0.25) & ~camp & ~felled & ~blocked & (M['sea_d'] > 6) & ~(KIND == 1) & (M['rail_d'] > 8)
    m &= ~dilate(M['road'], 2)
    # a few glades where the mist pools
    clear = np.zeros((H, W), bool)
    for (cx_, cy_, rx_, ry_) in ((1226, 232, 15, 10), (1244, 548, 17, 11), (1206, 628, 13, 9), (1258, 322, 11, 8)):
        clear |= np.hypot((xx - cx_) / rx_, (yy - cy_) / ry_) < 1
    clear = warp_mask(clear, 4, 6, 846) & (at > 0.3)
    m &= ~clear
    M['ash_clear'] = clear | (camp & (at > 0.3))
    # a withered canopy: broad spreading crowns, round ones, spires and a few dead black ones,
    # each in its own grey-violet; at the western edge they stand higher on their pale trunks
    heath = m | clear | ((at > 0.12) & land & ~blocked & ~camp & (M['sea_d'] > 6))
    # the shared generator steps on exactly as it did before the Ashwood had its own, so the
    # trees and bushes outside the wood keep their places
    for (x, y) in poisson(m, 5.4, 840):
        if rnd.random() <= 0.2 + 1.4 * at[int(y), int(x)]:
            rnd.random()
            rnd.random()
    for (x, y) in poisson(heath, 14.0, 841):
        if rnd.random() <= 0.2 + 0.5 * at[int(y), int(x)]:
            rnd.choice((14, 16, 18, 20, 22, 24))
            rnd.randrange(10)
    ar = random.Random(8401)            # the Ashwood draws from its own generator
    ash_crowns = []
    for (x, y) in poisson(m, 4.9, 840):
        t = at[int(y), int(x)]
        if ar.random() > (0.2 + 1.4 * t) * (0.6 if t < 0.55 else 1.0):
            continue                     # thinner at the edge, so the trunks show between
        edge = t < 0.8
        q = ar.random()
        if q < 0.15:
            kind, rx, ry, th = 'broad', ar.uniform(5.0, 7.0), ar.uniform(3.0, 3.8), ar.uniform(3, 5)
        elif q < 0.70:
            kind, rx, th = 'round', ar.uniform(3.4, 4.6), ar.uniform(1, 2.5)
            ry = rx * ar.uniform(0.85, 1.0)
        elif q < 0.88:
            kind, rx, ry, th = 'spire', ar.uniform(2.6, 3.4), ar.uniform(5.5, 8.0), ar.uniform(1, 2)
        else:
            kind, rx, ry, th = 'dead', ar.uniform(2.8, 4.2), ar.uniform(2.4, 3.4), ar.uniform(2, 3.5)
        if edge:
            th += ar.uniform(3, 5) * (1.0 if kind != 'spire' else 0.5) + (2 if t < 0.55 else 0)
        pal = 4 if kind == 'dead' else ar.choice((0, 0, 0, 1, 1, 2, 2, 3, 3))
        ash_crowns.append((x, y, kind, rx, ry, th, pal))
    ash_crowns.sort(key=lambda c: c[1])
    strips, acan = paint_ash_canopy(ash_crowns, 845)
    out += strips
    M['canopy'] = M['canopy'] | acan
    M['ash_canopy'] = acan
    # ...with the pale dead ashes standing up out of it, and a few out on the grey heath
    for (x, y) in poisson(heath, 22.0, 841):
        if ar.random() > 0.4 + 0.5 * at[int(y), int(x)]:
            continue
        out.append(tree_at('spirit', ar.choice((20, 22, 24, 26, 28, 30)), x, y, ar, nvar=12))
    for (x, y) in poisson(camp & land & ~blocked & ~(np.hypot(xx - CAMP[0], (yy - CAMP[1]) * 1.3) < 15), 9, 842):
        out.append(tree_at('ashbush', rnd.choice((2, 3)), x, y, rnd))
    # single trees on the meadows and along the hedges
    lone = free & ~forest_mask(M) & (at < 0.1) & ~M['city'] & (M['ash_soil'] < 0.4)
    for (x, y) in poisson(lone & (dens > 0.2), 26, 850):
        out.append(tree_at(rnd.choice(('oak', 'oak', 'oak', 'autumn')), rnd.choice((3, 4, 5)), x, y, rnd))
    for (x, y) in poisson(M['hedge'] & ~blocked & ~M['city'], 22, 851):
        out.append(tree_at(rnd.choice(('oak', 'bush', 'bush')), rnd.choice((2, 3)), x, y, rnd))
    # willows on the lake shore and along the rivers' slow lower reaches
    bank = land & ~blocked & (M['water_d'] >= 2) & (M['water_d'] < 4) & ~M['sea'] & (M['sea_d'] > 10)
    bank &= (yy > 340) & ~dilate(M['road'], 2) & ~M['city'] & ~M['field_mask'] & (at < 0.1)
    for (x, y) in poisson(bank, 18, 852):
        out.append(tree_at('willow', rnd.choice((3, 4)), x, y, rnd))
    # the volcano's skirts: a few burnt snags among the ash
    return out


def orchard_trees(M, blocked):
    out = []
    rnd = random.Random(55)
    for k, (m, crop, ang) in enumerate(M['fields']):
        if crop != 'orchard':
            continue
        ys, xs = np.nonzero(m)
        for y in range(int(ys.min()) + 4, int(ys.max()), 8):
            for x in range(int(xs.min()) + 4, int(xs.max()), 8):
                xo = x + (4 if (y // 8) % 2 else 0)
                if 0 <= xo < W and m[y, xo] and not blocked[y, xo]:
                    out.append(tree_at('fruit', 3, xo, y, rnd))
    return out


# ====================================================================== buildings (drawn in indices)
def rc(ramp_, i):
    n = len(ALL_RAMPS[ramp_])
    return PI[f'{ramp_}{max(0, min(n - 1, int(i)))}']


ROOFS = {   # roof ramp, mid index
    'tile': ('red', 3), 'terra': ('copper', 2), 'slate': ('indigo', 2), 'teal': ('teal', 1),
    'thatch': ('gold', 2), 'shingle': ('wood', 4), 'moss': ('jade', 2), 'plum': ('bark', 3),
    'grey': ('stone', 2), 'sea': ('sky', 1), 'ochre': ('hinoki', 2),
}
WALLS = {   # wall ramp, lit index
    'plaster': ('paper', 3), 'white': ('silroot', 4), 'timber': ('hinoki', 3), 'stone': ('stone', 3),
    'brick': ('bark', 4), 'pink': ('pink', 3), 'butter': ('gold', 3), 'blue': ('haze', 2),
    'wood': ('wood', 4), 'hide': ('ashsoil', 5),
}


def sp_house(w, rd, wh, roof, wall, seed, style='gable', chimney=None, lit=0.5, door=True, ink='ink1'):
    """A little house seen from the south, the sun over its north-west shoulder: the roof's back
    slope lit, a bright ridge, the front slope in half shade with rows of tiles (or thatch), the
    eave's shadow on the wall, warm lit windows, a door, maybe a chimney; one inked outline.
    Anchor = middle of the front wall's foot."""
    rnd = random.Random(seed)
    rr, rm = ROOFS[roof]
    wr, wm = WALLS[wall]
    top = 3
    Wd, Hd = w + 2, rd + wh + top + 1
    s = _new(Wd, Hd)
    yr = top + max(1, (rd - 1) // 2)
    x0r, x1r = 1, Wd - 2
    for y in range(top, top + rd):
        inset = max(0, yr - y) if style == 'hip' else 0
        for x in range(x0r + inset, x1r + 1 - inset):
            if y < yr:
                i = rm + 1
            elif y == yr:
                i = rm + 2
            else:
                i = rm
            if y == top + rd - 1:
                i = rm - 1
            if style == 'hip' and y < yr and (x - x0r < 2 + inset - 1):
                i = rm + 2
            if roof in ('thatch', 'ochre'):
                if rnd.random() < 0.22 and y != yr:
                    i += rnd.choice((-1, 1))
            elif y > yr and y < top + rd - 1 and (y - yr) % 2 == 0 and (x + y) % 2 == 0:
                i -= 1
            if x >= x1r - max(1, (x1r - x0r) // 5) and y != yr:
                i -= 1
            s[y, x] = rc(rr, i)
    for y in range(top + rd, top + rd + wh):
        for x in range(x0r + 1, x1r):
            i = wm
            if x >= x1r - max(1, (x1r - x0r) // 4):
                i -= 1
            if y == top + rd:
                i -= 1
            s[y, x] = rc(wr, i)
    xs = list(range(x0r + 2, x1r - 1, 3))
    dx = rnd.choice(xs) if (door and xs) else None
    for wy in ([top + rd + 1] if wh < 5 else [top + rd + 1, top + rd + 3]):
        for x in xs:
            if x == dx and wy >= top + rd + wh - 2:
                continue
            on = rnd.random() < lit
            s[wy, x] = ci('lamp4') if on else ci('indigo1')
    if dx is not None:
        for y in range(top + rd + wh - 2, top + rd + wh):
            s[y, dx] = ci('wood1')
    if chimney != -1 and (chimney is not None or rnd.random() < 0.55):
        cxp = int(chimney if chimney is not None else rnd.randint(x0r + 1, x1r - 2))
        for y in (top - 2, top - 1, top):
            s[y, cxp] = ci('bark3')
            s[y, cxp + 1] = ci('bark2')
        s[top - 3 + 1, cxp] = ci('stone1')
        s[top - 3 + 1, cxp + 1] = ci('stone1')
    s = np.pad(s, 1, constant_values=-1)
    al = s >= 0
    out = s.copy()
    out[dilate(al, 1) & ~al] = ci(ink)
    return out, (Wd + 2) / 2, Hd + 1


def house_at(w, rd, wh, roof, wall, x, y, seed, **kw):
    idx, ax, ay = sp_house(w, rd, wh, roof, wall, seed, **kw)
    return Spr(idx, ax, ay, x, y, shadow=rd + wh * 0.8, sh_alpha=0.5)


def art(rows, legend):
    """ASCII sprite: each char a palette name from the legend ('.' clear)."""
    h, w = len(rows), max(len(r) for r in rows)
    s = _new(w, h)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in legend:
                s[y, x] = ci(legend[ch])
    return s


LEG = {
    'k': 'ink1', 'K': 'wood0', 'w': 'wood2', 'W': 'wood3', 'v': 'wood4', 'V': 'wood5',
    's': 'stone1', 'S': 'stone2', 'g': 'stone3', 'G': 'stone4', 'q': 'silroot4', 'Q': 'silroot5',
    'r': 'red2', 'R': 'red3', 'e': 'red4', 'E': 'red5', 'y': 'lamp4', 'Y': 'lamp5', 'o': 'lamp3',
    'p': 'paper3', 'P': 'paper4', 'c': 'cloud2', 'C': 'cloud3', 't': 'teal1', 'T': 'teal2', 'u': 'teal3',
    'b': 'bark3', 'B': 'bark4', 'n': 'indigo1', 'N': 'indigo2', 'm': 'indigo3', 'a': 'gold2',
    'A': 'gold3', 'z': 'gold4', 'h': 'hinoki3', 'H': 'hinoki4', 'j': 'jade2', 'J': 'jade3', 'x': 'sky2',
    'X': 'sky3', 'i': 'pink3', 'I': 'pink4', 'l': 'copper2', 'L': 'copper3', 'f': 'fire3', 'F': 'fire4',
    'd': 'ashsoil4', 'D': 'ashsoil5', 'z2': 'gold4',
}

TEAHOUSE_ART = [
    "............kk..............",
    "...........kTTk.............",
    "..........kTuuTk............",
    ".......kkkTuuuuTkkk.........",
    ".....kkTTTuuuuuuTTTkk.......",
    "...kkTTuuuuuuuuuuuuTTkk.....",
    "..kTTuuuuuuuCuuuuuuuuTTk....",
    ".kuTttttttttttttttttttTuk...",
    "kk.kkkkkkkkkkkkkkkkkkkk.kk..",
    "...kPPPPPPPPPPPPPPPPPpk.....",
    "...kPyyPkPPyyPPkPPyyPpk..i..",
    "..ikPyyPkPPyyPPkPPyyPpki.I..",
    "..IkPPPPkPPPPPPkPPPPPpkI....",
    ".kkTTTTTTTTTTTTTTTTTTTTkk...",
    "kuuuuuuuuuuuuuuuuuuuuuuuuk..",
    ".kttttttttttttttttttttttk...",
    "..kpPPPPPPPPKKKPPPPPPPpk....",
    "..kpyyPPyyPPKoKPPyyPPypk....",
    "..kpyyPPyyPPKoKPPyyPPypk....",
    "..kpPPPPPPPPKoKPPPPPPPpk....",
    ".kWWWWWWWWWWWWWWWWWWWWWWk...",
    ".kwwwwwwwwwwwwwwwwwwwwwwk...",
    "..k.k......k.....k....k.k...",
]


def sp_teahouse():
    s = art(TEAHOUSE_ART, LEG)
    s = np.pad(s, 1, constant_values=-1)
    return s, 13 + 1, len(TEAHOUSE_ART)


MILL_ART = [
    "....kkkkkkk....",
    "...kbbbbbbbk...",
    "..kBBBBBBBBBk..",
    ".kbbbbbbbbbbbk.",
    ".kkkkkkkkkkkkk.",
    "..kppPPPPPppk..",
    "..kpyPPKPPypk..",
    "..kppPPKPPppk..",
    "..kkkkkkkkkkk..",
]
WINDMILL_ART = [
    "...kkk...",
    "..kbBbk..",
    ".kbBBBbk.",
    ".kpPPPpk.",
    ".kpPPPpk.",
    ".kpPyPpk.",
    "kppPPPppk",
    "kppPKPppk",
    "kppPKPppk",
    "kkkkkkkkk",
]
LIGHTHOUSE_ART = [
    "...kk...",
    "..kRRk..",
    ".kkkkkk.",
    ".kyYYyk.",
    ".kkkkkk.",
    "..kCCk..",
    "..kRRk..",
    "..kRrk..",
    ".kCCCck.",
    ".kRRRrk.",
    ".kRRRrk.",
    ".kCCCck.",
    ".kCCCck.",
    "kRRRRrrk",
    "kRRRRrrk",
    "kCCCCcck",
    "kCCKKcck",
    "kkkkkkkk",
]
CLOCK_ART = [
    "....kk....",
    "....kz....",
    "...knNk...",
    "..knNNNk..",
    "..knNNNk..",
    ".knNNNNNk.",
    ".kkkkkkkk.",
    ".kGGGGggk.",
    ".kGCCCggk.",
    ".kCCkCCgk.",
    ".kCkkCCgk.",
    ".kGCCCggk.",
    ".kGGGGggk.",
    ".kGyGGggk.",
    ".kGGGGggk.",
    ".kGGGGggk.",
    ".kGyGGggk.",
    ".kGGGGggk.",
    ".kGGGGggk.",
    "kSSSSSSssk",
    "kGGKKGGggk",
    "kGGKKGGggk",
    "kkkkkkkkkk",
]
TEMPLE_ART = [
    "..........kk..........",
    ".........kzzk.........",
    ".......kkTuuTkk.......",
    "......kTuuuuuuTk......",
    ".....kTuuCuuuuuTk.....",
    ".....kTuuuuuuuuTk.....",
    "....kkttttttttttkk....",
    "...kGGGGGGGGGGGGggk...",
    "..kkkkkkkkkkkkkkkkkk..",
    ".kNNNNNNNNNNNNNNNNNNk.",
    "kmmmmmmmmmmmmmmmmmmmmk",
    "kNNNNNNNNNNNNNNNNNNNnk",
    ".kGqGqGqGqGqGqGqGqGgk.",
    ".kGyGqGyGKKKGyGqGyGgk.",
    ".kGyGqGyGKoKGyGqGyGgk.",
    ".kGGGqGGGKoKGGGqGGGgk.",
    ".kSSSSSSSSSSSSSSSSSsk.",
    "kkkkkkkkkkkkkkkkkkkkkk",
]
STATION_ART = [
    "..kkkkkkkkkkkkkkkkkk..",
    ".kRRRRRRRRRRRRRRRRRRk.",
    "kreReReReReReReReReRek",
    "kkkkkkkkkkkkkkkkkkkkkk",
    ".kPPPPPPPPPPPPPPPPPpk.",
    ".kPyyPPyyPKKPPyyPPypk.",
    ".kPyyPPyyPKoPPyyPPypk.",
    ".kPPPPPPPPKoPPPPPPPpk.",
    "kSSSSSSSSSSSSSSSSSSSsk",
    "kggggggggggggggggggggk",
    "kkkkkkkkkkkkkkkkkkkkkk",
]
TENT_ART = [
    "....k....",
    "...kDk...",
    "..kDDdk..",
    "..kDdddk.",
    ".kDDKddk.",
    ".kDKoKdk.",
    "kDDKoKddk",
    "kkkkkkkkk",
]
TORII_ART = [
    "kRRRRRRRk",
    ".kkkkkkk.",
    ".kRkkkRk.",
    "..R...R..",
    "..R...r..",
    "..R...r..",
    "..k...k..",
]
STALL_COLOURS = [('red4', 'cloud3'), ('sky2', 'cloud3'), ('gold3', 'cloud3'), ('jade3', 'gold4'), ('purp2', 'cloud3')]


def sp_stall(seed):
    rnd = random.Random(seed)
    a, b = STALL_COLOURS[rnd.randrange(len(STALL_COLOURS))]
    s = _new(7, 6)
    for y in range(3):
        for x in range(7):
            s[y, x] = ci(a) if (x // 1) % 2 == 0 else ci(b)
    for x in range(7):
        s[3, x] = ci('ink1') if x in (0, 6) else ci(rnd.choice(('fire3', 'leaf4', 'red4', 'gold3', 'hinoki3')))
    s[4, 0] = s[4, 6] = ci('wood1')
    s = np.pad(s, 1, constant_values=-1)
    al = s >= 0
    out = s.copy()
    out[dilate(al, 1) & ~al & ~shifted(al, -1, 0)] = ci('ink1')
    return out, 4, 6


def sp_logs(n, seed):
    """A stack of felled logs seen end-on: rings of pale wood, bark round them."""
    rnd = random.Random(seed)
    rows = n
    w = rows * 3 + 3
    h = rows * 3 + 2
    s = _new(w, h)
    for r_ in range(rows):
        cnt = rows - r_
        for c in range(cnt):
            x = 1 + c * 3 + r_ * 1.5
            y = h - 3 - r_ * 2.6
            for (dx, dy, col) in ((0, 0, 'hinoki4'), (1, 0, 'hinoki3'), (0, 1, 'hinoki3'), (1, 1, 'wood4')):
                s[int(y + dy), int(x + dx)] = ci(col)
    al = s >= 0
    out = s.copy()
    out[dilate(al, 1) & ~al] = ci('wood1')
    return out, w / 2, h


def sp_chimney(hh):
    s = _new(4, hh + 1)
    for y in range(hh + 1):
        s[y, 0] = ci('ink1')
        s[y, 1] = ci('bark4') if y % 3 else ci('bark3')
        s[y, 2] = ci('bark2')
        s[y, 3] = ci('ink1')
    s[0, 1:3] = ci('stone0')
    s[hh, :] = ci('ink1')
    return s, 2, hh


def sp_tower(r_, hh, roof='slate', seed=0):
    """A round wall tower with a conical roof."""
    w = 2 * r_ + 3
    roof_h = r_ + 3
    h = roof_h + hh + 2
    s = _new(w, h)
    rr, rm = ROOFS[roof]
    cx = w / 2
    for y in range(roof_h):
        half = (y + 1) / roof_h * (r_ + 1)
        for x in range(w):
            dx = x + 0.5 - cx
            if abs(dx) <= half:
                s[y, x] = rc(rr, rm + (1 if dx < -0.3 else -1 if dx > half * 0.4 else 0))
    for y in range(roof_h, roof_h + hh):
        for x in range(1, w - 1):
            dx = x + 0.5 - cx
            if abs(dx) <= r_:
                i = 3 if dx < -r_ * 0.3 else (2 if dx < r_ * 0.4 else 1)
                if (y - roof_h) % 3 == 2 and (x + y // 3) % 2 == 0:
                    i -= 1
                s[y, x] = rc('stone', i)
    s[roof_h + 1, int(cx)] = ci('indigo0')
    s = np.pad(s, 1, constant_values=-1)
    al = s >= 0
    out = ink_outline(s, al, ci('ink1'), thick_right=False)
    out[dilate(al, 1) & ~al] = ci('ink1')
    return out, cx + 1, h


def sp_flagpole(hh, col='red4'):
    s = _new(6, hh + 1)
    for y in range(hh + 1):
        s[y, 0] = ci('wood1')
    for y in range(3):
        for x in range(1, 5):
            s[y, x] = ci(col) if x < 4 - (y == 1) else -1
    return s, 0, hh


def sp_haystack(seed):
    s = art([".kkk.", "kAzAk", "kaAAak", "kaaAak", "kkkkkk"], LEG)
    return s, 3, 5


def sp_signpost(seed):
    s = art(["kkkk", "kHhk", "kkwk", "..w.", "..w."], LEG)
    return s, 2, 5


def sp_stones(seed):
    """A standing stone: grey, mossy, lit on its west side."""
    rnd = random.Random(seed)
    h = rnd.randint(4, 6)
    s = _new(3, h)
    for y in range(h):
        s[y, 0] = ci('stone3')
        s[y, 1] = ci('stone2')
        s[y, 2] = ci('stone1')
    s[0, 2] = -1
    if rnd.random() < 0.6:
        s[h - 1, 0] = ci('jade3')
    s = np.pad(s, 1, constant_values=-1)
    al = s >= 0
    out = s.copy()
    out[dilate(al, 1) & ~al] = ci('indigo0')
    return out, 2, h + 1


def sp_boat(seed, sail=True):
    rnd = random.Random(seed)
    hull = rnd.choice(('wood3', 'red3', 'sky2', 'teal2'))
    rows = ["....C....", "...CCc...", "..CCCcc..", ".kkkkkkk.", "kHHHHHHHk", ".kwwwwwk."] if sail else \
           [".kkkkk.", "kHHHHHk", ".kwwwk."]
    s = art(rows, dict(LEG, H=hull))
    if sail:
        s[0:3, 4] = np.where(s[0:3, 4] >= 0, s[0:3, 4], ci('wood1'))
    return s, s.shape[1] / 2, s.shape[0]


# ====================================================================== ground features
COBBLE = ['stone1', 'stone2', 'ashsoil4', 'stone3', 'paper2', 'paper3', 'paper4']


def paint_falls(M, rgb):
    """The eel river's waterfall: a band of rock across the valley (its south face showing),
    the water pouring over it in white strokes into a foaming pool."""
    yy, xx = M['yy'], M['xx']
    ln = wobble_line(LEDGE, 70, amp=0.5)
    inf = line_info(ln, smooth=6)
    p = inf['pts'][inf['i']]
    below = yy + 0.5 - p[..., 1]
    span = np.clip(1 - np.abs(xx - 525) / 58, 0, 1) ** 0.6
    hgt = 14 * span
    face = (inf['d'] < hgt + 1) & (below > 0) & (below < hgt) & (np.abs(xx - 525) < 58)
    st = strokes(np.zeros((H, W)), np.ones((H, W)), 3, 71)
    ft = 1 - below / np.maximum(hgt, 1)
    strata = np.sin((yy + 2 * noise((H, W), 6, 72)) * 1.2) > 0.7
    v = 0.30 + 0.35 * ft + 0.07 * st - 0.08 * strata + 0.12 * (xx < 525) * ft
    rgb[face] = ramp(cols(*ROCK), v)[face]
    lip = shifted(face, 1, 0) & ~face & (below <= 0.5) & (inf['d'] < 2)
    rgb[lip & M['land']] = rgb[lip & M['land']] * 0.7
    fx0, fy0, fx1, fy1 = FALLS
    fall = (np.abs(xx - fx0 + 0.5 * (yy - fy0) * 0) < 3.2) & (yy >= fy0 - 1) & (yy <= fy1) & (face | M['eel'])
    fv = 0.80 + 0.12 * st + 0.08 * (np.abs(xx - fx0) < 1.5)
    rgb[fall] = ramp(cols('sky2', 'sky3', 'sky4', 'cloud2', 'cloud3'), fv)[fall]
    pool = np.hypot((xx - fx1) / 6.5, (yy - fy1 - 1) / 3.4) < 1
    rgb[pool] = ramp(cols(*RIVER), 0.55 + 0.25 * (np.hypot(xx - fx1, yy - fy1 - 1) > 3.5))[pool]
    foam = pool & (np.hypot((xx - fx1) / 6.5, (yy - fy1 - 1) / 3.4) > 0.7)
    rgb[foam] = P('cloud2')
    M['falls'] = fall
    M['falls_pool'] = pool
    M['water'] |= pool | fall
    M['ledge'] = face
    return rgb


def paint_rail_bed(M, rgb):
    ri = M['rail']
    bed = (ri['d'] < 3.6) & M['land']
    g = noise((H, W), 0.8, 75)
    rgb[bed] = ramp(cols('stone0', 'stone1', 'stone2', 'ashsoil4', 'stone3'), 0.45 + 0.25 * g - 0.12 * (ri['d'] > 2.6))[bed]
    M['rail_bed'] = bed
    return rgb


def plan_city(M):
    """Ketropolis: the wobbly ring of the old wall with its towers and four gates, winding
    streets from the market square out to the gates, a ring lane and alleys between."""
    cx, cy, rx, ry = TOWN
    n = 360
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rr = 1 + 0.045 * noise((n,), 12, 901) * 2
    wall = np.stack([cx + rx * rr * np.cos(a), cy + ry * rr * np.sin(a)], 1)
    inside = poly_mask(list(map(tuple, wall)))
    r = random.Random(902)
    sx, sy, srx, sry = SQUARE
    streets = []
    for k, (gx, gy) in GATES.items():
        ang = math.atan2(gy - sy, gx - sx)
        p0 = (sx + math.cos(ang) * srx * 0.9, sy + math.sin(ang) * sry * 0.9)
        nx_, ny_ = -math.sin(ang), math.cos(ang)
        j1, j2 = r.uniform(-9, 9), r.uniform(-7, 7)
        m1 = (p0[0] + (gx - p0[0]) * 0.35 + nx_ * j1, p0[1] + (gy - p0[1]) * 0.35 + ny_ * j1)
        m2 = (p0[0] + (gx - p0[0]) * 0.7 + nx_ * j2, p0[1] + (gy - p0[1]) * 0.7 + ny_ * j2)
        streets.append((wobble_line([p0, m1, m2, (gx, gy)], 910 + len(streets), amp=0.5), 2.2))
    ring = np.stack([cx + rx * 0.66 * rr * np.cos(a), cy + ry * 0.64 * rr * np.sin(a)], 1)
    streets.append((np.vstack([ring, ring[:1]]), 1.4))
    for k in range(5):
        ang = (k + r.uniform(0.3, 0.7)) * 2 * math.pi / 5 + 0.4
        p0 = (sx + math.cos(ang) * srx * 1.05, sy + math.sin(ang) * sry * 1.05)
        p1 = (cx + rx * 0.66 * math.cos(ang + r.uniform(-0.1, 0.1)), cy + ry * 0.64 * math.sin(ang))
        mid = ((p0[0] + p1[0]) / 2 + r.uniform(-5, 5), (p0[1] + p1[1]) / 2 + r.uniform(-4, 4))
        streets.append((wobble_line([p0, mid, p1], 930 + k, amp=0.4), 1.2))
    # suburb lanes just outside the wall, along the roads out
    for k, (pts, wd) in enumerate([
        ([(744, 442), (726, 430), (712, 410), (708, 384), (716, 360)], 1.2),
        ([(830, 504), (860, 516), (900, 520), (940, 508)], 1.2),
        ([(962, 436), (968, 470), (960, 494)], 1.2),
        ([(860, 343), (900, 336), (940, 344), (968, 364)], 1.2),
        ([(744, 442), (740, 470), (756, 496), (790, 512)], 1.2)]):
        streets.append((wobble_line(pts, 940 + k, amp=0.4), wd))
    smask = np.zeros((H, W), bool)
    infos = []
    for ln, hw_ in streets:
        inf = line_info(ln, smooth=4)
        smask |= inf['d'] < hw_
        infos.append((ln, hw_, inf))
    yy, xx = M['yy'], M['xx']
    square = np.hypot((xx - sx) / srx, (yy - sy) / sry) < 1 + 0.06 * noise((H, W), 3, 905)
    wi = line_info(np.vstack([wall, wall[:1]]), smooth=4)
    return dict(wall=wall, wall_info=wi, inside=inside, streets=infos, smask=smask & ~M['water'],
                square=square)


def paint_city_ground(M, rgb, C):
    yy, xx = M['yy'], M['xx']
    inside = C['inside']
    lo = noise((H, W), 4, 960)
    town = inside & M['land']
    base = mix(ramp(cols(*GRASS_WARM), 0.45 + 0.1 * lo), ramp(cols(*ROADC), 0.5 + 0.1 * lo), 0.55)
    rgb[town] = base[town]
    sm = C['smask'] & M['land']
    cob = (np.mod(xx + (yy // 2) * 1, 3) == 0) | (np.mod(yy, 2) == 0) & (np.mod(xx, 3) == 1)
    v = 0.58 + 0.08 * lo - 0.12 * cob + 0.04 * noise((H, W), 1, 961)
    rgb[sm] = ramp(cols(*COBBLE), v)[sm]
    sq = C['square']
    d = np.hypot((xx - SQUARE[0]) / SQUARE[2], (yy - SQUARE[1]) / SQUARE[3])
    ringp = np.mod(d * 7, 1) < 0.18
    rgb[sq] = ramp(cols(*COBBLE), 0.74 - 0.14 * ringp + 0.05 * lo)[sq]
    edge = dilate(sm | sq, 1) & ~(sm | sq) & town
    rgb[edge] = rgb[edge] * 0.84
    # the works: sooty yards and sawdust east of the wall
    works = poly_mask(WORKS) & M['land']
    sawdust = works & (noise((H, W), 6, 962) > 0.3)
    rgb[works] = mix(rgb[works], ramp(cols('ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5'), 0.5 + 0.2 * lo[works]), 0.8)
    rgb[sawdust] = ramp(cols('hinoki2', 'hinoki3', 'hinoki4'), 0.5 + 0.3 * lo[sawdust])
    M['works'] = works
    return rgb


def wall_sprites(C, M):
    """The town wall as strips: a walk-way on top, a stone face below, towers at intervals,
    gate arches where the streets go through."""
    wi = C['wall_info']
    d = wi['d']
    yy, xx = M['yy'], M['xx']
    p = wi['pts'][wi['i']]
    gate = np.zeros((H, W), bool)
    for (gx, gy) in GATES.values():
        gate |= np.hypot(xx - gx, yy - gy) < 5
    top = (d < 1.6) & ~gate & M['land']
    face = shifted(top, 1, 0) | shifted(top, 2, 0) | shifted(top, 3, 0)
    face &= ~top & ~gate & M['land']
    idx = np.full((H, W), -1, np.int16)
    blk = (np.mod(xx + (yy % 2) * 2, 4) == 0)
    idx[face] = np.where(blk[face], ci('stone1'), ci('stone2'))
    lowest = face & ~shifted(face, -1, 0)
    idx[lowest] = ci('stone1')
    idx[top] = np.where(np.mod(xx[top], 3) == 0, ci('stone3'), ci('stone4'))
    al = idx >= 0
    out = idx.copy()
    out[dilate(al, 1) & ~al & ~gate] = ci('ink1')
    al = out >= 0
    sprites = []
    by = (yy // 4)
    for b in np.unique(by[al]):
        m = al & (by == b)
        ys, xs = np.nonzero(m)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        sub = np.where(m[y0:y1, x0:x1], out[y0:y1, x0:x1], -1).astype(np.int16)
        sprites.append(Spr(sub, 0, 0, x0, y0, key=b * 4 + 3.5, shadow=3, sh_alpha=0.45))
    pts = wi['pts']
    step = 26
    for k in range(0, len(pts), int(step / 0.5)):
        x, y = pts[k]
        if min(math.hypot(x - gx, y - gy) for gx, gy in GATES.values()) < 12:
            continue
        idx_t, ax, ay = sp_tower(3, 6, roof=random.Random(k).choice(('slate', 'tile')), seed=k)
        sprites.append(Spr(idx_t, ax, ay, x, y + 4, shadow=8, sh_alpha=0.5))
    for (gx, gy) in GATES.values():
        for sx_ in (-6, 6):
            idx_t, ax, ay = sp_tower(3, 8, roof='tile')
            sprites.append(Spr(idx_t, ax, ay, gx + sx_, gy + 4, shadow=9, sh_alpha=0.5))
    return sprites


DISTRICT_ROOFS = {
    'core': ['tile', 'tile', 'terra', 'terra', 'slate', 'ochre', 'plum', 'tile'],
    'north': ['slate', 'teal', 'slate', 'tile', 'moss', 'grey'],
    'out': ['thatch', 'shingle', 'tile', 'terra', 'ochre', 'moss'],
    'works': ['grey', 'slate', 'grey'],
    'village': ['sea', 'teal', 'tile', 'slate', 'thatch', 'sea'],
}
DISTRICT_WALLS = {
    'core': ['plaster', 'white', 'timber', 'plaster', 'butter', 'stone', 'pink'],
    'north': ['stone', 'white', 'plaster', 'blue'],
    'out': ['timber', 'plaster', 'wood', 'white'],
    'works': ['brick', 'stone'],
    'village': ['white', 'blue', 'pink', 'butter', 'white', 'plaster'],
}


class Occ:
    def __init__(self, blocked):
        self.m = blocked.copy()

    def free(self, x0, y0, x1, y1):
        if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
            return False
        return not self.m[y0:y1, x0:x1].any()

    def take(self, x0, y0, x1, y1, pad=0):
        self.m[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad] = True


def try_house(occ, out, x, y, w, rd, wh, district, seed, zone=None, lit=0.55):
    r = random.Random(seed)
    hh = rd + wh + 4
    x0, x1 = int(round(x - w / 2 - 1)), int(round(x + w / 2 + 2))
    y0, y1 = int(round(y - hh + 3)), int(round(y + 1))
    if not occ.free(x0, y0 + 3, x1, y1):
        return False
    if zone is not None and not zone[max(0, min(H - 1, y1 - 1)), max(0, min(W - 1, (x0 + x1) // 2))]:
        return False
    roof = r.choice(DISTRICT_ROOFS[district])
    wall = r.choice(DISTRICT_WALLS[district])
    out.append(house_at(w, rd, wh, roof, wall, x, y, seed, style=r.choice(('gable', 'gable', 'hip')), lit=lit))
    occ.take(x0, y0 + 3, x1, y1)
    return True


def build_city(M, C, blocked):
    """Houses lining the streets inside the wall (the bigger, the nearer the square), the
    clock tower over the market square with its stalls, the domed temple, gardens, the
    suburbs, the works with their sheds and chimneys, the watermill."""
    out = []
    yy, xx = M['yy'], M['xx']
    occ = Occ(blocked | dilate(C['smask'], 1) | dilate(C['square'], 2) | (C['wall_info']['d'] < 4)
              | M['water'] | dilate(M['road'], 1))
    sx, sy = SQUARE[:2]
    r = random.Random(970)
    # landmarks first
    cl, ax, ay = art(CLOCK_ART, LEG), 5, len(CLOCK_ART)
    cl = np.pad(cl, 1, constant_values=-1)
    out.append(Spr(cl, ax + 1, ay, CLOCK[0], CLOCK[1] + 2, shadow=26, sh_alpha=0.5))
    occ.take(CLOCK[0] - 7, CLOCK[1] - 24, CLOCK[0] + 7, CLOCK[1] + 3)
    tp = np.pad(art(TEMPLE_ART, LEG), 1, constant_values=-1)
    out.append(Spr(tp, 12, len(TEMPLE_ART) + 1, TEMPLE[0], TEMPLE[1], shadow=16, sh_alpha=0.5))
    occ.take(TEMPLE[0] - 13, TEMPLE[1] - 19, TEMPLE[0] + 13, TEMPLE[1] + 3)
    # stalls round the square
    for k in range(9):
        a = k * 2 * math.pi / 9 + 0.3
        px, py = sx + math.cos(a) * SQUARE[2] * 0.62, sy + math.sin(a) * SQUARE[3] * 0.55 + 2
        if py < sy - 6:
            continue
        s, ax_, ay_ = sp_stall(980 + k)
        out.append(Spr(s, ax_, ay_, px, py, shadow=3, sh_alpha=0.4))
    # houses along the streets
    inner = erode(C['inside'], 3)
    for n, (ln, hw_, inf) in enumerate(C['streets']):
        pts = inf['pts']
        tan = inf['tan']
        k = 0
        while k < len(pts):
            px, py = pts[k]
            dcore = math.hypot((px - sx) / TOWN[2], (py - sy) / TOWN[3])
            core = C['inside'][int(min(H - 1, max(0, py))), int(min(W - 1, max(0, px)))]
            if core:
                w = r.randint(10, 15) if dcore < 0.55 else r.randint(8, 12)
                rd, wh = r.randint(5, 7), r.choice((3, 4, 4, 5))
                district = 'north' if py < sy - 30 and px > sx - 10 else 'core'
                zone = inner
            else:
                w, rd, wh = r.randint(7, 10), r.randint(4, 6), 3
                district, zone = 'out', None
            nx_, ny_ = -tan[k][1], tan[k][0]
            for side in (-1, 1):
                for (w2, rd2, wh2) in ((w, rd, wh), (max(6, w - 3), max(4, rd - 1), wh), (6, 4, 3)):
                    ext = abs(nx_) * (w2 + 2) / 2 + abs(ny_) * (rd2 + wh2 + 1) / 2
                    bx = px + nx_ * side * (hw_ + 1.0 + ext)
                    by_ = py + ny_ * side * (hw_ + 1.0 + ext)
                    if try_house(occ, out, bx, by_ + (rd2 + wh2 + 1) / 2 - 1, w2, rd2, wh2, district,
                                 1000 + n * 977 + k * 3 + side,
                                 zone=zone if zone is not None else (~M['field_mask'] & M['land'])):
                        break
            k += int((w + r.randint(1, 3)) / 0.5)
    # fill the blocks: more houses, else little gardens
    for (x, y) in poisson(inner & ~occ.m, 5, 990):
        ok = False
        for (w2, rd2) in ((r.randint(8, 12), r.randint(5, 6)), (r.randint(6, 8), 4)):
            if try_house(occ, out, x, y, w2, rd2, r.choice((3, 4)), 'north' if y < SQUARE[1] - 30 and x > SQUARE[0] - 10 else 'core',
                         2000 + int(x * 7 + y)):
                ok = True
                break
        if not ok:
            if not occ.m[int(y), int(x)] and r.random() < 0.2:
                out.append(tree_at(r.choice(('oak', 'blossom', 'bush', 'fruit')), r.choice((2, 3)), x, y, r))
                occ.take(int(x) - 2, int(y) - 4, int(x) + 3, int(y) + 1)
    # and a second, tighter pass so the blocks fill up with little houses and back yards
    for (x, y) in poisson(inner & ~occ.m, 3.2, 991):
        if not try_house(occ, out, x, y, r.randint(6, 8), 4, 3, 'north' if y < SQUARE[1] - 30 and x > SQUARE[0] - 10 else 'core',
                         2500 + int(x * 7 + y)):
            if not occ.m[int(y), int(x)] and r.random() < 0.12:
                out.append(tree_at(r.choice(('oak', 'bush', 'fruit')), 2, x, y, r))
                occ.take(int(x) - 2, int(y) - 3, int(x) + 3, int(y) + 1)
    # the works: long sheds with saw-tooth roofs, tall brick chimneys, stacks of logs
    works = M['works']
    for k, (x, y, w) in enumerate(((1000, 372, 30), (1034, 398, 26), (996, 420, 24), (1030, 456, 28),
                                   (990, 466, 22))):
        if try_house(occ, out, x, y, w, 8, 5, 'works', 3000 + k, lit=0.8):
            for c in range(r.randint(1, 2)):
                s, ax_, ay_ = sp_chimney(r.randint(12, 16))
                cxp = x + r.uniform(-w / 3, w / 3)
                out.append(Spr(s, ax_, ay_, cxp, y - 12 + 0.6, key=y + 0.6, shadow=10, sh_alpha=0.45))
                M.setdefault('chimneys', []).append((cxp, y - 12 - ay_ + 0.6))
    for (x, y) in poisson(works & ~occ.m, 17, 995):
        if occ.free(int(x) - 6, int(y) - 7, int(x) + 6, int(y) + 1):
            s, ax_, ay_ = sp_logs(r.choice((2, 3, 3)), int(x * 3 + y))
            out.append(Spr(s, ax_, ay_, x, y, shadow=4, sh_alpha=0.4))
            occ.take(int(x) - 6, int(y) - 7, int(x) + 6, int(y) + 1)
    # the watermill on the river bank
    mx, my = CITY_MILL
    out.append(house_at(12, 6, 4, 'shingle', 'timber', mx + 6, my, 3500, chimney=3, lit=0.9))
    M['wheels'] = [(mx - 2, my - 4, 5)]
    # suburbs: cottages with gardens along the lanes and roads outside the wall
    belt = M['land'] & ~C['inside'] & ~M['field_mask'] & ~M['works'] & M['city']
    for (x, y) in poisson(belt & ~occ.m & (C['wall_info']['d'] < 40), 13, 996):
        if r.random() < 0.55:
            try_house(occ, out, x, y, r.randint(6, 9), r.randint(4, 5), 3, 'out', 4000 + int(x * 5 + y))
        elif not occ.m[int(y), int(x)]:
            out.append(tree_at(r.choice(('oak', 'fruit', 'blossom')), 3, x, y, r))
    return out, occ


VILLAGE_PIERS = [(762, 652, 20), (824, 646, 26), (888, 654, 18)]


def build_village(M, blocked):
    """The coastal bay village: whitewashed cottages with sea-blue roofs along the shore road,
    wooden piers on posts out into the bay, boats tied up, the lighthouse on its headland."""
    out = []
    r = random.Random(1200)
    occ = Occ(blocked | M['water'] | dilate(M['road'], 1) | M['field_mask'])
    zone = M['land'] & (M['sea_d'] > 3) & (M['sea_d'] < 34) & (M['xx'] > 700) & (M['xx'] < 975)
    for (x, y) in sorted(poisson(zone & ~occ.m, 10, 1201), key=lambda p: p[1]):
        try_house(occ, out, x, y, r.randint(7, 10), r.randint(4, 5), 3, 'village', 5000 + int(x * 3 + y), lit=0.7)
    lx, ly = LIGHTHOUSE
    s = np.pad(art(LIGHTHOUSE_ART, LEG), 1, constant_values=-1)
    out.append(Spr(s, 5, len(LIGHTHOUSE_ART) + 1, lx, ly, shadow=22, sh_alpha=0.5))
    out.append(house_at(8, 4, 3, 'tile', 'white', lx - 10, ly + 2, 5900, lit=0.9))
    return out, occ


def place_landmarks(M, blocked):
    """The tea house and its garden, the mill, the farm, the windmill, the shrine, the standing
    stones, the refuge by the hot springs, the logging camp and the Ashwood tribe's camp."""
    out = []
    r = random.Random(1300)
    tx, ty = TEAHOUSE
    s, ax, ay = sp_teahouse()
    out.append(Spr(s, ax, ay, tx, ty, shadow=20, sh_alpha=0.5))
    for (x, y) in ((tx - 20, ty - 2), (tx + 18, ty + 1), (tx - 26, ty + 8), (tx + 24, ty - 10), (tx - 10, ty - 22)):
        out.append(tree_at('blossom', r.choice((4, 5)), x, y, r))
    for (x, y) in ((tx - 8, ty + 6), (tx + 9, ty + 6)):
        out.append(tree_at('flowerbush', 2, x, y, r))
    mx, my = MILL
    s = np.pad(art(MILL_ART, LEG), 1, constant_values=-1)
    out.append(Spr(s, 8, len(MILL_ART) + 1, mx + 4, my - 1, shadow=10, sh_alpha=0.5))
    M['wheels'] = M.get('wheels', []) + [(mx - 5, my - 4, 4)]
    fx, fy = FARM
    out.append(house_at(11, 5, 4, 'thatch', 'timber', fx, fy, 1301, chimney=2, lit=0.8))
    out.append(house_at(14, 6, 5, 'tile', 'brick', fx + 20, fy - 2, 1302, chimney=-1, door=True, lit=0.0))
    for k in range(3):
        s, ax, ay = sp_haystack(k)
        out.append(Spr(s, ax, ay, fx - 12 + k * 6, fy + 10 + (k % 2) * 3, shadow=4, sh_alpha=0.4))
    wx, wy = WINDMILL
    s = np.pad(art(WINDMILL_ART, LEG), 1, constant_values=-1)
    out.append(Spr(s, 5, len(WINDMILL_ART) + 1, wx, wy, shadow=12, sh_alpha=0.5))
    sx, sy = SHRINE
    s = np.pad(art(TORII_ART, LEG), 1, constant_values=-1)
    out.append(Spr(s, 5, len(TORII_ART) + 1, sx, sy + 6, shadow=6, sh_alpha=0.4))
    out.append(house_at(7, 4, 3, 'tile', 'wood', sx, sy - 2, 1303, chimney=-1, lit=0.9))
    for k in range(8):
        a = k * 2 * math.pi / 8
        s, ax, ay = sp_stones(k)
        out.append(Spr(s, ax, ay, STONES[0] + math.cos(a) * 9, STONES[1] + math.sin(a) * 5, shadow=4, sh_alpha=0.45))
    hx, hy = SHELTER
    for k, (dx, dy) in enumerate(((0, 0), (-14, 6), (12, 8))):
        out.append(house_at(8, 4, 3, 'grey', 'stone', hx + dx, hy + dy, 1310 + k, chimney=2, lit=0.95))
    # the logging camp at the Ashwood's edge
    lx, ly = LOGGING
    for k, (dx, dy) in enumerate(((-14, -4), (-4, 10), (12, 2), (-20, 16))):
        s, ax, ay = sp_logs(r.choice((3, 4)), 1320 + k)
        out.append(Spr(s, ax, ay, lx + dx, ly + dy, shadow=5, sh_alpha=0.45))
    out.append(house_at(12, 5, 4, 'grey', 'wood', lx - 22, ly - 12, 1330, chimney=2, lit=0.6))
    # the Ashwood tribe's camp: hide tents round the fire, banners raised against the axes
    cx, cy = CAMP
    for k in range(6):
        a = k * 2 * math.pi / 6 + 0.4
        s = np.pad(art(TENT_ART, LEG), 1, constant_values=-1)
        out.append(Spr(s, 5, len(TENT_ART) + 1, cx + math.cos(a) * 15, cy + math.sin(a) * 9 + 3, shadow=6, sh_alpha=0.45))
    flags = []
    for k, (dx, dy) in enumerate(((-34, -30), (-40, -8), (-36, 16), (-28, 36))):
        flags.append((cx + dx, cy + dy, 14, 'spirit3' if k % 2 else 'lilac3'))
    M['flags'] = flags + [(CLOCK[0], CLOCK[1] - 23, 0, 'red4'), (TEMPLE[0], TEMPLE[1] - 20, 0, 'gold3')]
    for (x, y, hh, col) in flags:
        s, ax, ay = sp_flagpole(hh, col)
        out.append(Spr(s, ax, ay, x, y, shadow=6, sh_alpha=0.35))
    return out


def find_bridges(M):
    """Wherever a road's centre line runs over water, a bridge spans it."""
    water = M['water'] | M['sandbar']
    out = []
    for ln, kind, inf in M['roads']:
        pts = inf['pts']
        wet = np.array([water[int(min(H - 1, max(0, y))), int(min(W - 1, max(0, x)))] for x, y in pts])
        k = 0
        while k < len(wet):
            if wet[k]:
                j = k
                while j < len(wet) and wet[j]:
                    j += 1
                a, b = max(0, k - 6), min(len(pts) - 1, j + 6)
                out.append((pts[a:b + 1], kind))
                k = j
            k += 1
    return out


def draw_bridge(S, pts, kind):
    """A bridge along a run of the road's centre line: stone arches for the cart road, planks
    and a post-and-rail fence for a footpath; its shadow falls on the water to the south-east."""
    pts = np.asarray(pts)
    tan = np.gradient(pts, axis=0)
    tan /= np.hypot(tan[:, 0], tan[:, 1])[:, None] + 1e-9
    hw = 3.2 if kind == 'road' else 2.2
    st = shade_table(0.45)
    deck = {}
    for k, ((x, y), (tx, ty)) in enumerate(zip(pts, tan)):
        nx_, ny_ = -ty, tx
        for o in np.arange(-hw - 1.5, hw + 1.6, 0.5):
            px, py = int(round(x + nx_ * o)), int(round(y + ny_ * o))
            if not (0 <= px < W and 0 <= py < H):
                continue
            if abs(o) > hw:
                if o * (nx_ + ny_) > 0 and (px, py) not in deck:
                    S[py, px] = st[S[py, px]]
                continue
            edge = abs(o) > hw - 0.8
            if kind == 'road':
                c = 'stone2' if edge else ('stone4' if (k // 4) % 2 else 'stone3')
            else:
                c = 'wood1' if edge else ('hinoki2' if (k // 2) % 2 else 'hinoki3')
            deck[(px, py)] = c
    for (px, py), c in deck.items():
        S[py, px] = ci(c)
    # posts / parapet caps
    for k in range(0, len(pts), 4):
        x, y = pts[k]
        nx_, ny_ = -tan[k][1], tan[k][0]
        for o in (-hw, hw):
            px, py = int(round(x + nx_ * o)), int(round(y + ny_ * o))
            if 0 <= px < W and 0 <= py < H:
                S[py, px] = ci('ink1' if kind != 'road' else 'stone1')


def draw_rail(S, M):
    """Sleepers across the curving bed every few pixels, two iron rails with a bright edge."""
    ri = M['rail']
    pts, tan = ri['pts'], ri['tan']
    land = M['land']
    for k in range(0, len(pts), 6):
        x, y = pts[k]
        nx_, ny_ = -tan[k][1], tan[k][0]
        for o in np.arange(-2.6, 2.7, 0.5):
            px, py = int(round(x + nx_ * o)), int(round(y + ny_ * o))
            if 0 <= px < W and 0 <= py < H and land[py, px]:
                S[py, px] = ci('wood2') if abs(o) < 2.2 else ci('wood1')
    for k in range(len(pts)):
        x, y = pts[k]
        nx_, ny_ = -tan[k][1], tan[k][0]
        for o, c in ((-1.5, 'stone1'), (1.5, 'stone1'), (-2.0, 'stone4'), (1.0, 'stone4')):
            px, py = int(round(x + nx_ * o)), int(round(y + ny_ * o))
            if 0 <= px < W and 0 <= py < H and land[py, px]:
                if c == 'stone4' and S[py, px] == ci('stone1'):
                    continue
                S[py, px] = ci(c)
    # a buffer stop where the line ends by the harbour: a red-painted beam on two posts
    x, y = pts[-1]
    nx_, ny_ = -tan[-1][1], tan[-1][0]
    for o in np.arange(-3.0, 3.1, 0.5):
        for b, c in ((0, 'red2'), (1, 'red1')):
            px = int(round(x + nx_ * o - tan[-1][0] * b))
            py = int(round(y + ny_ * o - tan[-1][1] * b))
            if 0 <= px < W and 0 <= py < H:
                S[py, px] = ci(c if abs(o) < 2.6 else 'wood1')


def ground_details(S, M, blocked, seed=1400):
    """The small things that reward a closer look: flowers in the meadows, rocks along the
    upper rivers, reeds at the lake and the slow banks, fences round the pasture, signposts at
    the crossroads, stumps in the felled ground."""
    r = random.Random(seed)
    yy, xx = M['yy'], M['xx']
    meadow = M['land'] & ~blocked & ~M['field_mask'] & ~M['road'] & ~M['beach'] & ~M['city'] \
        & (M['ash_t'] < 0.05) & (M['ash_soil'] < 0.3) & (yy > 330) & ~M['hedge'] & ~M['canopy']
    fl = (noise((H, W), 14, 1401) > 0.15) & meadow
    FLOW = [('pink3', 'pink4'), ('cloud3', 'cloud2'), ('gold4', 'gold3'), ('lilac3', 'lilac4'), ('red4', 'red3')]
    for (x, y) in poisson(fl, 4.5, 1402):
        a, b = FLOW[r.randrange(len(FLOW))]
        for (dx, dy, c) in ((0, 0, a), (1, 1, b), (-1, 1, a))[:r.randint(1, 3)]:
            put(S, x + dx, y + dy, ci(c))
    # rocks along the upper rivers and at the falls
    rk = M['land'] & ~blocked & (M['water_d'] >= 1) & (M['water_d'] < 3) & (yy < 300) & ~M['road']
    for (x, y) in poisson(rk, 9, 1403):
        put(S, x, y, ci('stone3'))
        put(S, x + 1, y, ci('stone2'))
        put(S, x, y + 1, ci('stone1'))
        put(S, x + 1, y + 1, ci('indigo0'))
    # reeds
    rd = (M['water_d'] >= 1) & (M['water_d'] < 2.5) & M['land'] & ~blocked & ~M['road'] & (yy > 330) & ~M['sea_d'].__lt__(8)
    rd &= noise((H, W), 4, 1404) > 0.25
    for (x, y) in poisson(rd, 2.5, 1405):
        put(S, x, y, ci('leaf2'))
        put(S, x, y - 1, ci('leaf3') if r.random() < 0.6 else ci('copper2'))
    # fence round the pasture
    pl = catmull(PASTURE + [PASTURE[0]], per=20)
    pl, _ = resample(pl, 1.0)
    for k, (x, y) in enumerate(pl):
        put(S, x, y, ci('wood2') if k % 3 else ci('wood1'))
        if k % 3 == 0:
            put(S, x, y - 1, ci('wood3'))
    # stumps where the Ashwood has been felled
    felled = np.hypot((xx - LOGGING[0]) / 40, (yy - LOGGING[1]) / 50) < 1
    for (x, y) in poisson(felled & M['land'] & ~blocked, 6, 1406):
        put(S, x, y, ci('hinoki3'))
        put(S, x + 1, y, ci('wood3'))
        put(S, x, y + 1, ci('wood1'))
        put(S, x + 1, y + 1, ci('wood1'))
    # the hot springs below the refuge: steaming turquoise pools ringed with pale rock
    for (x, y, rr_) in ((SHELTER[0] + 2, SHELTER[1] + 18, 4), (SHELTER[0] + 14, SHELTER[1] + 22, 3)):
        for dy in range(-rr_, rr_ + 1):
            for dx in range(-rr_ * 2, rr_ * 2 + 1):
                d = (dx / (rr_ * 1.6)) ** 2 + (dy / rr_) ** 2
                if d < 1:
                    put(S, x + dx, y + dy, ci('teal3') if d < 0.5 else ci('teal2'))
                elif d < 1.5:
                    put(S, x + dx, y + dy, ci('silroot4') if dy < 0 else ci('silroot3'))
    M['springs'] = [(SHELTER[0] + 2, SHELTER[1] + 16), (SHELTER[0] + 14, SHELTER[1] + 20)]


def cast_shadows(sprites, A):
    """Soft long shadows to the lower right of every sprite with a shadow length."""
    for sp in sprites:
        if sp.shadow <= 0:
            continue
        x0, y0, x1, y1 = sp.box
        L = max(2, int(sp.shadow))
        a = sp.idx >= 0
        hh, ww = a.shape
        loc = np.zeros((hh + L, ww + L), np.float32)
        step = max(1, L // 12)
        for k in range(1, L + 1, step):
            dx, dy = int(round(k * 0.85)), int(round(k * 0.42))
            val = sp.sh_alpha * (1 - (k / (L + 1)) ** 1.6)
            sub = loc[dy:dy + hh, dx:dx + ww]
            np.maximum(sub, a * val, out=sub)
        loc[:hh, :ww][a] = 0
        xs0, ys0 = max(0, x0), max(0, y0)
        xs1, ys1 = min(W, x0 + ww + L), min(H, y0 + hh + L)
        if xs0 < xs1 and ys0 < ys1:
            dst = A[ys0:ys1, xs0:xs1]
            np.maximum(dst, loc[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0], out=dst)
    return A


def mist_glaze(S, field, col, levels=(0.14, 0.26, 0.38), seed=0):
    """Mist laid over finished art in up to three soft steps, its edges broken into horizontal
    wisps by a stretched stroke noise, never a hard line."""
    vx, vy = np.ones((H, W)), 0.12 * noise((H, W), 20, seed)
    st = strokes(vx, vy, 9, seed + 1)
    f = field + 0.10 * st
    out = S.copy()
    for k, a in enumerate(levels):
        lo = (k + 1) / (len(levels) + 1)
        m = (f > lo) & (S >= 0)
        if k + 1 < len(levels):
            m &= f <= (k + 2) / (len(levels) + 1)
        out[m] = glaze_table(col, a)[S[m]]
    return out


def compose_terrain():
    """Everything static -> (S, D, M): the painted ground and water, the relief, the forests,
    the towns and every landmark, their shadows, the mist."""
    import time
    t0 = time.time()
    M = build_masks()
    rgb = paint_land(M)
    rgb = paint_water(M, rgb)
    rgb = paint_falls(M, rgb)
    C = plan_city(M)
    rgb = paint_city_ground(M, rgb, C)
    rgb = paint_roads(M, rgb)
    rgb = paint_rail_bed(M, rgb)
    print(f'  ground {time.time() - t0:.1f}s')
    rel = mountain_sprites(rgb)
    vs = volcano_sprite()
    vs.kind = 3
    cs = cave_sprite()
    cs.kind = 4
    rel += [vs, cs]
    KEY = np.full((H, W), -1e9)
    KIND = np.zeros((H, W), np.int8)
    for sp in sorted(rel, key=lambda s: s.key):
        a = spr_alpha(sp)
        KEY[a] = sp.key
        KIND[a] = sp.kind
    M['volcano_lava'] = (vs, vs.lava)
    print(f'  relief {time.time() - t0:.1f}s')
    blocked = (KIND == 1) | (KIND == 3) | (KIND == 4) | M['water'] | M['rail_bed']
    marks = place_landmarks(M, blocked)
    for sp in marks:
        x0, y0, x1, y1 = sp.box
        blocked[max(0, y0):max(0, y1), max(0, x0 - 1):max(0, x1 + 1)] = True
    for (x, y, r_) in ((TEAHOUSE[0], TEAHOUSE[1] - 8, 22), (FARM[0] + 10, FARM[1] - 4, 20), (CAMP[0], CAMP[1], 22),
                       (LOGGING[0], LOGGING[1], 26), (STATION[0], STATION[1], 14), (CAVE[0], CAVE[1] + 14, 22)):
        blocked |= np.hypot(M['xx'] - x, M['yy'] - y) < r_
    city, occ = build_city(M, C, blocked | C['smask'] | M['road'])
    blocked |= occ.m & ~M['road']
    vil, occ2 = build_village(M, blocked)
    blocked |= occ2.m & ~M['road'] & ~M['water']
    walls = wall_sprites(C, M)
    # the station, its platform, the tunnel portal
    st = np.pad(art(STATION_ART, LEG), 1, constant_values=-1)
    extra = [Spr(st, 12, len(STATION_ART) + 1, STATION[0] - 4, STATION[1] + 4, shadow=10, sh_alpha=0.5)]
    port = art(["..kkkkkkk..", ".kgGGGGGgk.", "kgGknnnkGgk", "kGknnnnnkgk", "kGknnnnnkgk", "kgknnnnnkgk"], LEG)
    port = np.pad(port, 1, constant_values=-1)
    tx_, ty_ = M['rail']['pts'][0]
    extra.append(Spr(port, 6, port.shape[0], tx_, ty_ + 6, shadow=4, sh_alpha=0.4))
    # the harbour halt at the line's end: a little goods shed beside the buffer stop
    ex_, ey_ = M['rail']['pts'][-1]
    extra.append(house_at(13, 6, 5, 'slate', 'timber', ex_ - 12, ey_ - 1, 3610, chimney=-1, lit=0.6))
    # fences, signposts and haystacks dotted about
    r = random.Random(1500)
    for (x, y) in ((388, 500), (556, 446), (156, 452), (1070, 446), (776, 616), (664, 262), (744, 450),
                   (212, 492)):
        s, ax, ay = sp_signpost(0)
        extra.append(Spr(s, ax, ay, x, y, shadow=3, sh_alpha=0.35))
    for k, (m, crop, ang) in enumerate(M['fields']):
        if crop in ('wheat', 'barley') and r.random() < 0.5:
            ys, xs = np.nonzero(m)
            j = r.randrange(len(xs))
            s, ax, ay = sp_haystack(k)
            extra.append(Spr(s, ax, ay, xs[j], ys[j], shadow=4, sh_alpha=0.4))
    for sp in extra:
        x0, y0, x1, y1 = sp.box
        blocked[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
    trees = plant_trees(M, KEY, KIND, blocked | dilate(C['smask'], 1) | C['inside'] | M['works']) + orchard_trees(M, blocked)
    print(f'  sprites {time.time() - t0:.1f}s')
    sprites = rel + marks + city + vil + walls + extra + trees
    A = cast_shadows(sprites, np.zeros((H, W), np.float32))
    rgb = shade_glaze(rgb, ndi.gaussian_filter(A, 0.7))
    S = despeckle(quantize(rgb)).astype(np.int16)
    draw_rail(S, M)
    for pts, kind in find_bridges(M):
        draw_bridge(S, pts, kind)
    ground_details(S, M, blocked | dilate(C['smask'], 1) | C['inside'])
    for sp in sorted(sprites, key=lambda s: s.key):
        stamp_spr(S, sp)
    # mist: pooled in the river valleys under the mountains, and drifting through the Ashwood
    yy, xx = M['yy'], M['xx']
    valley = np.exp(-M['water_d'] / 9) * np.clip((340 - yy) / 120, 0, 1) * (M['sea_d'] > 30)
    valley *= np.clip(0.6 + noise((H, W), 18, 1601), 0, 1)
    S = mist_glaze(S, valley * 0.95, P('mist5'), levels=(0.16, 0.28), seed=1602)
    # in the Ashwood the mist pools low: in the gaps between the crowns, under their dark
    # bellies, thickest in the glades, barely over the lit crown tops
    ashm = np.clip(M['ash_t'] * (0.7 + 0.5 * noise((H, W), 16, 1603, octaves=2)), 0, 1)
    ashm = ashm * (1 - ndi.gaussian_filter((KIND == 1).astype(float), 2.0))      # not over the mountains
    acan = M.get('ash_canopy', np.zeros((H, W), bool))
    gap = (M['ash_t'] > 0.2) & ~acan
    gap = gap & ndi.binary_erosion(gap, iterations=1)          # the wider gaps, not every chink
    pool = ndi.gaussian_filter((0.08 + 0.75 * gap + 0.35 * M.get('ash_clear', gap)).astype(float), 1.2)
    S = mist_glaze(S, np.clip(ashm * pool * 1.15, 0, 1), P('lilac4') * 0.55 + P('mist5') * 0.45,
                   levels=(0.14, 0.26, 0.38), seed=1604)
    # a soft violet glow in a few hollows of the Ashwood, where the spirits gather
    hollow = (M['ash_t'] > 0.45) & ~acan & ~dilate(M['road'], 3)
    hollow &= (np.hypot(xx - CAMP[0], yy - CAMP[1]) > 30) & (xx < W - 6) & (yy > 40) & (yy < H - 20)
    hollow &= ndi.gaussian_filter(acan.astype(float), 5) > 0.45        # deep in the wood
    rg = random.Random(1611)
    spots = []
    cand = list(zip(*np.nonzero(hollow)))
    rg.shuffle(cand)
    for (cy_, cx_) in cand:
        if all(math.hypot(cx_ - a, cy_ - b) > 46 for a, b in spots):
            spots.append((cx_ + 0.5, cy_ + 0.5))
    rg.shuffle(spots)
    wob = 1.6 * noise((H, W), 2, 1612)
    for (gx_, gy_) in spots[:8]:
        d = np.hypot(xx - gx_, (yy - gy_) * 1.3) + wob
        for r_, a, c_ in ((12.0, 0.18, 'spirit3'), (7.5, 0.28, 'spirit4'), (4.0, 0.45, 'spirit5')):
            m = (d < r_) & (S >= 0)
            S[m] = glaze_table(P(c_), a)[S[m]]
        gi, gj = int(gy_), int(gx_)
        for (dy, dx) in ((0, 0), (0, -1), (-1, 0), (-1, -1)):
            S[gi + dy, gj + dx] = ci('spirit5')
        for (dy, dx) in ((0, -2), (0, 1), (-2, 0), (-2, -1), (1, 0), (1, -1), (-1, 1), (-1, -2)):
            S[gi + dy, gj + dx] = ci('spirit4')
        for _ in range(rg.randint(2, 4)):           # motes drifting round it
            my, mx = gi + rg.randint(-7, 5), gj + rg.randint(-9, 9)
            if 0 <= my < H and 0 <= mx < W:
                S[my, mx] = ci(rg.choice(('spirit4', 'spirit5', 'spirit3')))
    M['C'] = C
    M['sprites'] = sprites
    M['blocked'] = blocked
    print(f'  terrain {time.time() - t0:.1f}s')
    return S, None, M


# ====================================================================== water (16 frames)
WATER_N, WATER_FPS = 16, 8
LIFE_N, LIFE_FPS = 96, 12


def water_frames(M, S):
    """The water's animation as index overlays: current strokes sliding downstream, crests
    rolling in to the shore and breaking into foam, sun glints twinkling, the waterfall
    pouring, the lava creeping and pulsing."""
    yy, xx = M['yy'], M['xx']
    sea = M['sea']
    rn = noise((H, W), 1.2, 2001)
    brk = noise((H, W), 3.5, 2002)
    # along-stream coordinate and lateral offset for every river pixel
    riv = (M['river'] | M['eel'] | M['stream'] | M['brook']) & ~sea & ~M['bank_face'] & ~M['falls']
    s_al = np.zeros((H, W))
    lat = np.zeros((H, W))
    for key, info, off in (('river', M['GI'], 0), ('eel', M['EI'], 3000), ('stream', M['SI'], 6000),
                           ('brook', M['BI'], 9000)):
        m = M[key] & riv
        s_al[m] = info['s'][info['i'][m]] + off
        lat[m] = (side_of(info, yy, xx) * info['d'])[m]
    cd = M['coast_d']
    band = sea & (cd > 0.5) & (cd < 26)
    r = random.Random(2003)
    glints = [(x, y, r.randrange(16)) for (x, y) in poisson(sea & (cd > 6), 15, 2004)]
    glints += [(x, y, r.randrange(16)) for (x, y) in poisson(M['lake'] | (M['river'] & (M['gr_w'] > 8)), 9, 2005)]
    vs, lava = M['volcano_lava']
    x0, y0, x1, y1 = vs.box
    lav = np.zeros((H, W), bool)
    ys0, xs0 = max(0, y0), max(0, x0)
    lav[ys0:y1, xs0:x1] = lava[ys0 - y0:, xs0 - x0:][:y1 - ys0, :x1 - xs0]
    lav &= S >= 0
    frames = []
    for f in range(WATER_N):
        out = np.full((H, W), -1, np.int16)
        ph = np.mod((s_al - f * 14 / WATER_N) / 14 + 0.31 * np.round(lat) + 0.45 * rn, 1.0)
        streak = riv & (ph < 0.12)
        out[streak] = stepi(S[streak], 2)
        dim = riv & (ph > 0.55) & (ph < 0.6)
        out[dim] = stepi(S[dim], -1)
        # crests rolling in, breaking white near the beach
        ph2 = np.mod((cd + f * 9 / WATER_N) / 9, 1.0)
        crest = band & (ph2 < 0.11) & (brk > -0.25 + cd / 40)
        near = crest & (cd < 5) & ~M['cliff_zone']
        out[crest & ~near] = stepi(S[crest & ~near], 2)
        out[near] = ci('cloud3') if f % 2 == 0 else ci('cloud2')
        foam = sea & (cd <= 1.6) & (np.mod(xx + yy + f * 2, 7) < 4 - (f % 4 == 0))
        out[foam] = ci('cloud3')
        rocks = sea & (cd <= 2.5) & M['cliff_zone'] & (rn > 0.2 - 0.25 * math.sin(f * math.pi / 8))
        out[rocks] = ci('cloud2')
        for (x, y, p) in glints:
            a = (f - p) % 16
            if a < 3:
                put(out, x, y, ci('cloud3'))
                if a == 1:
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        put(out, x + dx, y + dy, ci('sky4'))
        fall = M['falls']
        fph = np.mod((yy - f * 1.0) / 4 + 0.3 * rn, 1) < 0.45
        out[fall & fph] = ci('cloud3')
        pool = M['falls_pool']
        pr = np.hypot((xx - FALLS[2]) / 6.5, (yy - FALLS[3] - 1) / 3.4)
        ring = pool & (np.abs(pr - (0.45 + 0.5 * ((f % 8) / 8))) < 0.12)
        out[ring] = ci('cloud3')
        # the lava creeps down its channels, pulsing
        lph = np.mod((yy - f * 1.5) / 10 + 0.4 * rn, 1.0)
        out[lav & (lph < 0.18)] = ci('fire5')
        out[lav & (lph > 0.5) & (lph < 0.6)] = ci('fire4')
        frames.append(out)
    return frames


# ====================================================================== life (96 frames)
def sp_train_car(L, wdt, ang, body, roof):
    """One car of the train at an angle: a small rotated box, roof lit on its west side."""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = {}
    for u in np.arange(-L / 2, L / 2 + 0.01, 0.5):
        for v in np.arange(-wdt / 2, wdt / 2 + 0.01, 0.5):
            x, y = u * ca - v * sa, u * sa + v * ca
            edge = abs(u) > L / 2 - 0.6 or abs(v) > wdt / 2 - 0.6
            c = 'ink1' if edge else (roof if v * ca + 0 < 0 else body)
            pts[(int(round(x)), int(round(y)))] = c if (int(round(x)), int(round(y))) not in pts or c == 'ink1' else pts[(int(round(x)), int(round(y)))]
    return pts


def life_frames(M, S):
    """Everything that moves, 96 frames at 12 fps: smoke and steam, the volcano's plume, the
    train, boats with their wakes, the windmill's sails, the water wheels, flags, birds, the
    lighthouse beam, the campfire and the cave's torches."""
    r = random.Random(3000)
    frames = []
    rail = M['rail']
    rp, rt = rail['pts'], rail['tan']
    chimneys = M.get('chimneys', [])
    smokes = [(122, 76, 'volcano', 1)] + [(x, y, 'stack', 10 + k) for k, (x, y) in enumerate(chimneys)]
    smokes += [(TEAHOUSE[0] + 6, TEAHOUSE[1] - 23, 'tea', 30), (FARM[0] - 2, FARM[1] - 13, 'chimney', 31),
               (SHELTER[0], SHELTER[1] - 10, 'hut', 32), (SHELTER[0] + 12, SHELTER[1] - 3, 'hut', 33),
               (LOGGING[0] - 20, LOGGING[1] - 24, 'chimney', 34), (CAMP[0], CAMP[1] - 2, 'fire', 35)]
    smokes += [(x, y - 2, 'steam', 40 + k) for k, (x, y) in enumerate(M.get('springs', []))]
    smokes += [(FALLS[2], FALLS[3] + 1, 'steam', 45)]
    for k, sp in enumerate(r.sample([s for s in M['sprites'] if s.idx.shape[1] >= 9 and s.idx.shape[0] >= 10
                                     and 640 < s.x < 1000 and 300 < s.y < 660], 10)):
        x0, y0, x1, y1 = sp.box
        smokes.append((x0 + 3, y0 + 2, 'chimney', 60 + k))
    # boats: (path, speed, sail)
    boats = [([(300, 700), (420, 690), (560, 698), (700, 704), (860, 700)], 1, True),
             ([(760, 676), (700, 690), (620, 694), (520, 684)], 1, False),
             ([(980, 680), (1060, 692), (1160, 690)], 1, False)]
    moored = [(762 + 2, 674), (824 - 3, 674), (888 + 3, 674), (204, 626)]
    flocks = [((-20, 520), (1300, 430), 5), ((1300, 120), (-20, 260), 4), ((300, 700), (700, 560), 3)]
    sheep = [(r.uniform(PASTURE[0][0] + 6, PASTURE[2][0] - 6), r.uniform(PASTURE[1][1] + 6, PASTURE[3][1] - 6)) for _ in range(7)]
    for f in range(LIFE_N):
        out = np.full((H, W), -1, np.int16)
        t = f / LIFE_N
        # boats with wakes
        for k, (path, sp_, sail) in enumerate(boats):
            ln, _ = resample(catmull(path, per=12), 1.0)
            pos = (t + k * 0.37) % 1.0
            i = int(pos * (len(ln) - 1))
            x, y = ln[i]
            dx = ln[min(len(ln) - 1, i + 1)][0] - ln[max(0, i - 1)][0]
            for j in range(1, 7):
                for s_ in (-1, 1):
                    put(out, x - np.sign(dx) * (j + 2), y + 1 + s_ * (j // 2), ci('sky4') if j < 4 else ci('sky3'))
            s, ax, ay = sp_boat(100 + k, sail=sail)
            if dx < 0:
                s = s[:, ::-1]
            stamp_spr(out, Spr(s, ax, ay, x, y + 1))
        for k, (x, y) in enumerate(moored):
            s, ax, ay = sp_boat(200 + k, sail=False)
            bob = 1 if ((f // 12 + k) % 4 == 0) else 0
            stamp_spr(out, Spr(s, ax, ay, x, y + bob))
        # the train: out of the tunnel, down past the station to the harbour
        L = len(rp)
        head = int(((t * 1.25) % 1.0) * (L + 80)) - 20
        for c in range(4):
            j = head - c * 14
            if j < 12 or j >= L:
                continue
            x, y = rp[j]
            ang = math.atan2(rt[j][1], rt[j][0])
            body, roof = (('stone1', 'red3') if c == 0 else (('teal2', 'teal3') if c % 2 else ('red3', 'red4')))
            for (px, py), col in sp_train_car(6, 3, ang, body, roof).items():
                put(out, x + px, y + py, ci(col))
            if c == 0:
                smoke_column(out, f, x - 1, y - 3, 'train', 77)
        # mill wheels turning
        for (wx, wy, wr) in M.get('wheels', []):
            for a in np.linspace(0, 2 * math.pi, 28, endpoint=False):
                put(out, wx + math.cos(a) * wr, wy + math.sin(a) * wr * 0.9, ci('wood1'))
            for k in range(4):
                a = f * 2 * math.pi / 24 + k * math.pi / 4
                for rr in np.arange(0, wr, 0.5):
                    put(out, wx + math.cos(a) * rr, wy + math.sin(a) * rr * 0.9, ci('wood3'))
            put(out, wx, wy + wr, ci('cloud3'))
            put(out, wx + 1, wy + wr + 1, ci('sky4') if f % 2 else ci('cloud2'))
        # the windmill's sails
        hx, hy = WINDMILL[0], WINDMILL[1] - 9
        for k in range(4):
            a = -f * 2 * math.pi / 32 + k * math.pi / 2
            for rr in np.arange(1, 9, 0.5):
                x, y = hx + math.cos(a) * rr, hy + math.sin(a) * rr
                put(out, x, y, ci('wood1'))
                if rr > 3:
                    put(out, x - math.sin(a) * 1.2, y + math.cos(a) * 1.2, ci('cloud2'))
        put(out, hx, hy, ci('wood0'))
        # flags waving
        for (x, y, hh, col) in M.get('flags', []):
            top = y - hh if hh else y
            ph = (f // 3) % 3
            for yy_ in range(3):
                for xx_ in range(1, 6):
                    if xx_ == 5 and (yy_ + ph) % 2:
                        continue
                    put(out, x + xx_, top + yy_ + (1 if (xx_ + ph) % 3 == 0 and yy_ == 2 else 0) - (1 if xx_ > 3 and ph == 1 else 0),
                        ci(col) if yy_ < 2 else stepi(ci(col), -1))
        # smoke and steam
        for (x, y, kind, seed) in smokes:
            smoke_column(out, f, x, y, kind, seed)
        # the lighthouse beam sweeping the bay
        lx, ly = LIGHTHOUSE[0], LIGHTHOUSE[1] - 15
        a = f * 2 * math.pi / 48
        if math.cos(a) * 0 + 1 > 0:
            for rr in range(4, 44, 2):
                for w_ in range(-rr // 8, rr // 8 + 1):
                    if (rr // 2 + w_) % 2 == 0:
                        x = lx + math.cos(a) * rr - math.sin(a) * w_
                        y = ly + math.sin(a) * rr * 0.5 + math.cos(a) * w_ * 0.5
                        put(out, x, y, ci('lamp5') if rr < 20 else ci('lamp4'))
        put(out, lx, ly, ci('lamp5'))
        # the campfire and the cave torches
        cx_, cy_ = CAMP
        fl = r.random()
        for (dx, dy, c) in ((0, 0, 'fire3'), (0, -1, 'fire4'), (-1, 0, 'fire2'), (1, 0, 'fire2'), (0, -2, 'fire5')):
            if dy > -2 or f % 3:
                put(out, cx_ + dx, cy_ + dy + 2, ci(c))
        for tx_ in (CAVE[0] - 19, CAVE[0] + 19):
            put(out, tx_, CAVE[1] + 1, ci('fire4' if f % 4 < 2 else 'fire3'))
            put(out, tx_, CAVE[1], ci('fire5') if f % 6 < 3 else ci('fire4'))
            if f % 5 == 0:
                put(out, tx_ + 1, CAVE[1] - 1, ci('fire3'))
        # eyes in the dark of the eel cave (they blink)
        if (f % 48) not in (20, 21, 40):
            put(out, CAVE[0] - 3, CAVE[1] + 1, ci('spirit5'))
            put(out, CAVE[0] + 2, CAVE[1] + 1, ci('spirit5'))
        # the fountain in the market square
        fx, fy = SQUARE[0], SQUARE[1]
        for (dx, dy, c) in ((-2, 0, 'stone3'), (-1, 0, 'sky3'), (0, 0, 'sky3'), (1, 0, 'sky3'), (2, 0, 'stone3'),
                            (-2, 1, 'stone2'), (-1, 1, 'stone2'), (0, 1, 'stone2'), (1, 1, 'stone2'), (2, 1, 'stone2')):
            put(out, fx + dx, fy + dy, ci(c))
        put(out, fx, fy - 1 - (f % 4 == 0), ci('cloud3'))
        put(out, fx + (1 if f % 2 else -1), fy - 1, ci('sky4'))
        # sheep grazing in the pasture
        for k, (x, y) in enumerate(sheep):
            x2 = x + math.sin(f * 2 * math.pi / LIFE_N + k) * 1.5
            put(out, x2, y, ci('cloud3'))
            put(out, x2 + 1, y, ci('cloud2'))
            put(out, x2, y + 1, ci('cloud1'))
            put(out, x2 + 1, y + 1, ci('cloud1'))
            put(out, x2 + (2 if (f // 8 + k) % 2 else -1), y + ((f // 8 + k) % 3 == 0), ci('ink1'))
        # birds
        for k, ((ax_, ay_), (bx_, by_), n) in enumerate(flocks):
            p = (t + k * 0.3) % 1.0
            for j in range(n):
                x = ax_ + (bx_ - ax_) * p - j * 6 * np.sign(bx_ - ax_) + (j % 2) * 3
                y = ay_ + (by_ - ay_) * p + (j % 3) * 4 - j * 2 + math.sin(p * 20 + j) * 2
                draw_px(out, [(x + dx, y + dy) for dx, dy in BIRD[(f // 2 + j) % 4]],
                        ci('cloud3') if k != 1 else ci('ink1'))
        frames.append(out)
    return frames


# ====================================================================== clouds: painted banks
FOGT = None


def _fog_tex():
    """A horizontal brush-stroke texture shared by every cloud: tone boundaries break into dabs
    that sweep sideways, as if the clouds were laid in with a flat brush."""
    global FOGT
    if FOGT is None:
        vx = np.ones((H, W))
        vy = 0.35 * noise((H, W), 12, 3101)
        FOGT = strokes(vx, vy, 6, 3102)
    return FOGT


def fog_mask(m, i):
    """Where a region's cloud bank lies: its polygon grown a little and its edge set wandering,
    so neighbouring banks overlap in soft, crooked seams instead of meeting along a ruled line."""
    g = dilate(m, 7)
    return warp_mask(g, 11, 22, 3300 + i) | erode(m, 2)


def bank_billows(mask, seed):
    """Billows for a cloud bank that covers mask: rows of broad flat-bottomed heaps, the back
    rows peeping over the front ones, smaller billows round the rim so the bank's edge bulges
    softly over its neighbours. Each billow: (x, y, rx, ry, key, phase)."""
    rnd = random.Random(seed)
    dist = ndi.distance_transform_edt(mask)
    ys, xs = np.nonzero(mask)
    out = []
    for (x, y) in poisson(mask & (dist > 6), 19, seed + 2):
        d = dist[int(y), int(x)]
        rx = max(12, min(rnd.uniform(18, 34), d + 10))
        ry = rx * rnd.uniform(0.62, 0.8)
        key = y + ry * 0.4
        out.append((x, y, rx, ry, key, rnd.uniform(0, 6.28)))
        for j in range(rnd.choice((0, 1, 1, 2))):
            a = rnd.uniform(-2.6, -0.7)
            tr = rx * rnd.uniform(0.4, 0.58)
            out.append((x + math.cos(a) * rx * 0.5, y + math.sin(a) * ry * 0.62, tr, tr * 0.8,
                        key + 0.01 * (j + 1), rnd.uniform(0, 6.28)))
    # rim billows sitting on the border, so the bank bulges softly over it
    for (x, y) in poisson(mask & (dist <= 1.5), 13, seed + 1):
        rx = rnd.uniform(10, 15)
        out.append((x, y, rx, rx * 0.72, y + rx * 0.3, rnd.uniform(0, 6.28)))
    # fill any gap
    for it in range(6):
        cov = render_bank(out, (H, W), cover_only=True)
        gap = mask & ~erode(cov, 1)
        if not gap.any():
            break
        for (x, y) in poisson(gap, 6, seed + 10 + it):
            rx = rnd.uniform(8, 13)
            out.append((x, y, rx, rx * 0.66, y + rx * 0.2, rnd.uniform(0, 6.28)))
    return out


def render_bank(billows, shape, cover_only=False, lift=None):
    """Paint billows back to front: each is lit from the upper left (a bright crown, a cool
    lavender belly under its flat bottom), its tone bands broken into horizontal brush dabs, a
    soft crease where it overlaps the billow behind (along its top only), the whole bank edged
    with a soft blue-grey line that is darker on its shadow side."""
    hh, ww = shape
    idx = np.full(shape, -1, np.int16)
    cov = np.zeros(shape, bool)
    T = _fog_tex()
    F = [ci(f'fog{i}') for i in range(5)]
    Fa = np.array(F, np.int16)
    for k, b in enumerate(sorted(billows, key=lambda q: q[4])):
        x, y, rx, ry = b[0], b[1], b[2], b[3]
        if rx < 1.5:
            continue
        ph = b[5] if len(b) > 5 else 0.0
        bright = b[6] if len(b) > 6 else 0.0
        x0, x1 = int(x - rx - 2), int(x + rx + 3)
        y0, y1 = int(y - ry - 2), int(y + ry + 3)
        xs0, ys0, xs1, ys1 = max(0, x0), max(0, y0), min(ww, x1), min(hh, y1)
        if xs0 >= xs1 or ys0 >= ys1:
            continue
        Y, X = np.mgrid[ys0:ys1, xs0:xs1]
        dx = (X + 0.5 - x) / rx
        dy = (Y + 0.5 - y) / ry
        ang = np.arctan2(dy, dx)
        lump = 1 + 0.06 * np.sin(4 * ang + ph) + 0.035 * np.sin(7 * ang + ph * 2)
        d2 = (dx * dx + dy * dy) / (lump * lump)
        inside = (d2 <= 1.0) & (dy <= 0.72)
        if cover_only:
            cov[ys0:ys1, xs0:xs1] |= inside
            continue
        dyc = np.clip(dy, -1, 0.72)
        nz = np.sqrt(np.clip(1 - dx * dx - dyc * dyc, 0, 1))
        l = -0.50 * dx - 0.72 * dyc + 0.50 * nz + 0.16 * T[ys0:ys1, xs0:xs1] + bright
        tone = np.where(l > 0.74, 4, np.where(l > 0.30, 3, np.where(l > -0.10, 2, 1)))
        tone = np.where(dy > 0.40, np.minimum(tone, 2), tone)
        tone = np.where((dy > 0.55) & (T[ys0:ys1, xs0:xs1] < 0.4), 1, tone)
        sub = idx[ys0:ys1, xs0:xs1]
        crease = (d2 > 1.0) & (d2 <= (1 + 1.8 / rx) ** 2) & (dy < -0.2) & (dx < 0.45) & (dx > -0.8) & (sub >= 0) & (rx > 12)
        sub[crease] = stepi(sub[crease], -1)
        sub[inside] = Fa[tone[inside]]
    if cover_only:
        return cov
    al = idx >= 0
    edge = dilate(al, 1) & ~al
    out = idx.copy()
    lower = edge & (shifted(al, 1, 0) | shifted(al, 0, 1))
    out[edge] = F[1]
    out[lower] = F[0]
    return out


def fog_rgba(idx, shadow_from=None, shadow_alpha=72):
    """Index clouds -> RGBA, with a soft stepped drop shadow cast down-right onto the map."""
    out = rgba_of(idx)
    if shadow_from is not None:
        al = shadow_from >= 0
        sh = shifted(al, 8, 3) & ~al
        sh2 = (shifted(al, 11, 4) & ~al & ~sh)
        out[sh] = (20, 24, 48, shadow_alpha)
        out[sh2] = (20, 24, 48, shadow_alpha // 2)
    return out


REVEAL_N = 16
VEIL_FRAME = 6


def reveal_frames(billows, centre, shape, seed):
    """The bank peels back from the landmark: the billows nearest it roll up and away first,
    the front of the peel lifting (catching the light) and shrinking as it rolls outward, the
    rest following, until the sky is clear. 16 frames."""
    cx, cy = centre
    rnd = random.Random(seed)
    ds = [math.hypot(b[0] - cx, (b[1] - cy) * 1.3) for b in billows]
    dmax = max(ds) + 1e-6
    q = [d / dmax * 0.88 + rnd.uniform(0, 0.12) for d in ds]
    frames = []
    for f in range(REVEAL_N):
        t = f / (REVEAL_N - 1)
        pe = t ** 1.2 * 1.24 - 0.1                     # the peel front
        cur = []
        for b, qq in zip(billows, q):
            x, y, rx, ry, key, ph = b
            g = (qq - pe) / 0.18                      # >1 untouched, 0..1 rolling, <0 gone
            if g <= 0:
                continue
            if g >= 1:
                cur.append(b)
                continue
            d = math.hypot(x - cx, y - cy) + 1e-6
            ux, uy = (x - cx) / d, (y - cy) / d
            roll = 1 - g
            s = g ** 0.7
            nx = x + ux * 14 * roll + 6 * roll
            ny = y + uy * 10 * roll - 5 * roll
            cur.append((nx, ny, rx * s, ry * s, key - 3 * roll, ph, 0.25 * roll))
        frames.append(render_bank(cur, shape))
    return frames


# decorative clouds drifting over the map, and their shadows
DECO_CLOUDS = [(318, 192, 1.4), (660, 118, 1.8), (1196, 512, 1.5), (574, 604, 1.2)]
CLOUD_SHADOW_OFF = (26, 50)


def deco_clouds():
    """A few painted cumulus drifting over the land (they tile in x and scroll), and their soft
    shadows on the ground."""
    bill = []
    r = random.Random(3200)
    for (x, y, s) in DECO_CLOUDS:
        base = [(-1.2, 0.2, 14), (-0.3, 0.4, 18), (0.7, 0.3, 15), (1.5, 0.5, 10)]
        for (u, v, rr) in base:
            rx = rr * s * r.uniform(0.9, 1.1)
            bill.append((x + u * 14 * s, y + v * 6 * s, rx, rx * 0.55, y + v * 6 * s, r.uniform(0, 6)))
        for (u, v, rr) in [(-0.6, -0.5, 11), (0.4, -0.7, 13), (1.0, -0.3, 8)]:
            rx = rr * s * r.uniform(0.9, 1.1)
            bill.append((x + u * 14 * s, y + v * 8 * s, rx, rx * 0.72, y + v * 8 * s - 2, r.uniform(0, 6)))
    idx = render_bank(bill, (H, W))
    clouds = rgba_of(idx)
    al = idx >= 0
    sh = np.zeros((H, W, 4), np.uint8)
    dy, dx = CLOUD_SHADOW_OFF
    m = shifted(al, dy, dx)
    core = erode(m, 3)
    sh[m] = (24, 30, 60, 44)
    sh[core] = (24, 30, 60, 70)
    return clouds, sh


# ====================================================================== regions
def build_regions(M):
    """Partition the map into the regions: rough polygons refined by the river corridor and the
    sea, then cleaned so each region is one piece with a smooth border."""
    yy, xx = M['yy'], M['xx']
    lab = np.full((H, W), -1, np.int16)
    order = {r: i for i, r in enumerate(REGION_IDS)}
    for rid in ('volcano', 'cave', 'eel_river', 'tea_house', 'ra', 'ning', 'ketropolis',
                'coastal_bay_village', 'iron_roads', 'ashwood'):
        m = poly_mask(REGION_POLY[rid]) & (lab < 0)
        lab[m] = order[rid]
    eel = (M['eel_d'] < 22) & (np.hypot(xx - CAVE[0], yy - CAVE[1]) > 26) & (yy > 140)
    lab[eel] = order['eel_river']
    corridor = (M['gr_d'] < 34) & ~M['sea']
    lab[corridor] = order['great_river']
    sea = M['sea']
    lab[sea & (xx < 200)] = order['ning']
    lab[sea & (xx >= 200) & (xx < 1176)] = order['bay']
    lab[sea & (xx >= 1176)] = order['ashwood']
    docks = sea & (xx > 690) & (xx < 1000) & (M['coast_d'] < 26)
    lab[docks] = order['coastal_bay_village']
    lab[sea & (np.hypot(xx - 240, yy - 640) < 22)] = order['great_river']
    # nearest fill, warp the borders so no edge runs ruler-straight, one piece per region, smooth
    miss = lab < 0
    if miss.any():
        _, (iy, ix) = ndi.distance_transform_edt(miss, return_indices=True)
        lab = lab[iy, ix]
    wx = 13 * noise((H, W), 16, 91)
    wy = 13 * noise((H, W), 16, 92)
    sy = np.clip(np.round(yy + wy).astype(int), 0, H - 1)
    sx = np.clip(np.round(xx + wx).astype(int), 0, W - 1)
    keep_tea = lab == order['tea_house']
    lab = lab[sy, sx]
    for _ in range(2):
        for i in range(len(REGION_IDS)):
            comp, n = ndi.label(lab == i)
            if n > 1:
                sizes = ndi.sum(np.ones_like(comp), comp, range(1, n + 1))
                keep = 1 + int(np.argmax(sizes))
                lab[(comp > 0) & (comp != keep)] = -1
        miss = lab < 0
        if miss.any():
            _, (iy, ix) = ndi.distance_transform_edt(miss, return_indices=True)
            lab = lab[iy, ix]
        votes = np.stack([ndi.uniform_filter((lab == i).astype(float), 9) for i in range(len(REGION_IDS))])
        lab = np.argmax(votes, 0).astype(np.int16)
    return lab


def region_polygon(mask, tol=2.0):
    from skimage import measure
    pad = np.pad(mask, 1)
    cs = measure.find_contours(pad.astype(float), 0.5)
    c = max(cs, key=len)
    c = measure.approximate_polygon(c, tol)
    pts = [(round(float(x) - 1 + 0.5, 1), round(float(y) - 1 + 0.5, 1)) for y, x in c]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    return pts


LABEL_POS = {
    'tea_house': (207, 491), 'great_river': (750, 196), 'bay': (548, 694),
    'ketropolis': (852, 326), 'coastal_bay_village': (812, 590), 'iron_roads': (1104, 226),
    'volcano': (122, 248), 'cave': (482, 138), 'eel_river': (548, 234), 'ashwood': (1212, 150),
    'ra': (54, 460), 'ning': (74, 622),
}


def banner(text, unknown=False):
    """A parchment ribbon with folded tails and the name brushed on in the pack's LABEL font."""
    m = menu_ui.label_mask(text)
    th, tw = m.shape
    rows = np.nonzero(m.any(1))[0]
    m = m[:rows.max() + 1]
    th = m.shape[0]
    bw, bh = tw + 10, th + 5
    tail = 5
    W_, H_ = bw + 2 * tail + 2, bh + 5
    s = _new(W_, H_)
    P_ = 'paper' if not unknown else 'ash'
    hi, mid, lo, dk = ((ci('paper4'), ci('paper3'), ci('paper2'), ci('paper1')) if not unknown else
                       (ci('ash6'), ci('ash5'), ci('ash4'), ci('ash3')))
    ink = ci('wood0') if not unknown else ci('ash1')
    # tails: folded behind, lower, with a notch
    for side in (0, 1):
        for y in range(3, bh + 3):
            for x in range(tail + 1):
                xx = 1 + x if side == 0 else W_ - 2 - x
                notch = x == 0 and abs(y - (bh + 6) / 2) < 2
                if notch:
                    continue
                s[y, xx] = dk if y > bh else lo
        # the fold shadow where the tail goes behind the body
        for y in range(bh - 1, bh + 3):
            xx = tail + 1 if side == 0 else W_ - tail - 2
            s[y, xx] = ci('wood1') if not unknown else ci('ash2')
    # body
    x0 = tail + 1
    for y in range(bh):
        for x in range(bw):
            c = mid
            if y == 0 or x == 0:
                c = hi
            if y == bh - 1:
                c = lo
            if x == bw - 1 and y > 0:
                c = lo
            s[y, x0 + x] = c
    # a gentle wave across the ribbon: the middle sags a pixel
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        s[3 + y, x0 + 5 + x] = ink
        if s[4 + y, x0 + 5 + x] == mid and (y + 1 >= th or not m[y + 1, x]):
            s[4 + y, x0 + 5 + x] = lo
    s = np.pad(s, 1, constant_values=-1)
    s = outline_idx(s, steps=3, lit_steps=3)
    out = s.copy()
    al = s >= 0
    edge = dilate(al, 1) & ~al
    out[edge] = ci('wood0') if not unknown else ci('ash0')
    return out


def labels_layer():
    sprites = {}
    layer = np.full((H, W), -1, np.int16)
    for rid, name, state, lm in REGIONS:
        b = banner(name, unknown=(name == '???'))
        x, y = LABEL_POS[rid]
        hh, ww = b.shape
        x0, y0 = int(x - ww // 2), int(y - hh // 2)
        sprites[rid] = (b, x0, y0)
        xs0, ys0 = max(0, x0), max(0, y0)
        xs1, ys1 = min(W, x0 + ww), min(H, y0 + hh)
        sub = b[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
        dst = layer[ys0:ys1, xs0:xs1]
        dst[sub >= 0] = sub[sub >= 0]
    return layer, sprites


# ====================================================================== the parchment frame
def frame_layer():
    """The map screen's border: an old parchment margin with a burnt edge, a double ink rule with
    a chequered scale bar, corner knots, a compass rose and the Florenia cartouche."""
    out = np.full((H, W), -1, np.int16)
    yy, xx = np.mgrid[0:H, 0:W]
    B = 12
    d = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    nz = noise((H, W), 3, 111)
    margin = d < B
    out[margin] = ci('paper3')
    out[margin & (nz > 0.25)] = ci('paper4')
    out[margin & (nz < -0.45)] = ci('paper2')
    out[d < 3] = ci('paper2')
    out[(d < 2)] = ci('wood3')
    out[(d < 1)] = ci('wood1')
    stains = margin & (noise((H, W), 9, 112) > 0.55) & (d > 2)
    out[stains] = stepi(out[stains], -1)
    # the inner rules and the chequered scale bar between them
    out[d == B - 1] = ci('wood1')
    out[d == B - 2] = ci('paper4')
    bar = (d >= B - 5) & (d <= B - 4)
    along = np.where((yy < B) | (yy >= H - B), xx, yy)
    out[bar] = np.where(np.mod(along[bar] // 10, 2) == 0, ci('wood1'), ci('paper4'))
    out[d == B - 6] = ci('wood1')
    out[d == B] = ci('ink0')            # a dark hairline where the map sits under the paper
    # corner knots
    for (cx, cy) in ((B // 2, B // 2), (W - 1 - B // 2, B // 2), (B // 2, H - 1 - B // 2),
                     (W - 1 - B // 2, H - 1 - B // 2)):
        for y in range(-6, 7):
            for x in range(-6, 7):
                r = abs(x) + abs(y)
                if r <= 6:
                    c = 'wood1' if r in (6,) else ('gold3' if r <= 2 else ('gold2' if r <= 4 else 'paper4'))
                    if r == 0:
                        c = 'gold4'
                    put(out, cx + x, cy + y, ci(c))
    # compass rose over the sea in the bottom right
    cx, cy, R = W - 54, H - 52, 20
    for a_i in range(8):
        a = a_i * math.pi / 4 - math.pi / 2
        ln = R if a_i % 2 == 0 else R * 0.55
        wdt = 4 if a_i % 2 == 0 else 2.6
        for t in np.arange(0, ln, 0.25):
            half = wdt * (1 - t / ln)
            for v in np.arange(-half, half + 0.01, 0.25):
                x = cx + math.cos(a) * t - math.sin(a) * v
                y = cy + math.sin(a) * t + math.cos(a) * v
                if a_i == 0:
                    c = 'red4' if v < 0 else 'red2'
                else:
                    c = 'paper4' if v < 0 else 'wood3'
                put(out, round(x), round(y), ci(c))
    for a in np.linspace(0, 2 * math.pi, 80):
        put(out, round(cx + math.cos(a) * 8), round(cy + math.sin(a) * 8), ci('wood1'))
    put(out, cx, cy, ci('gold4'))
    al = out >= 0
    rose = (np.hypot(xx - cx, yy - cy) < R + 3) & al & (d >= B)
    ring = dilate(rose, 1) & ~al
    out[ring] = ci('wood0')
    nm = menu_ui.label_mask('N')
    ys, xs = np.nonzero(nm)
    for y, x in zip(ys, xs):
        put(out, cx - nm.shape[1] // 2 + x, cy - R - 12 + y, ci('wood0'))
    # the cartouche with the name of the land, on the bottom border
    tm = menu_ui.title_mask('Florenia')
    rows = np.nonzero(tm.any(1))[0]
    tm = tm[:rows.max() + 1]
    th, tw = tm.shape
    bw, bh = tw + 22, th + 9
    x0, y0 = W // 2 - bw // 2, H - bh - 3
    car = (xx >= x0) & (xx < x0 + bw) & (yy >= y0) & (yy < y0 + bh)
    cut = ((xx - x0 < 3) | (x0 + bw - 1 - xx < 3)) & ((yy - y0 < 3) | (y0 + bh - 1 - yy < 3))
    car &= ~cut
    out[car] = ci('paper3')
    inner = erode(car, 2)
    out[inner] = ci('paper4')
    out[car & ~erode(car, 1)] = ci('wood1')
    out[inner & ~erode(inner, 1)] = ci('paper2')
    ys, xs = np.nonzero(tm)
    for y, x in zip(ys, xs):
        put(out, x0 + 11 + x, y0 + 5 + y, ci('wood1'))
        if y + 1 < th and not tm[y + 1, x]:
            put(out, x0 + 11 + x, y0 + 6 + y, ci('gold2'))
    for sx in (x0 - 6, x0 + bw + 5):
        for y in range(-3, 4):
            for x in range(-3, 4):
                if abs(x) + abs(y) <= 3:
                    put(out, sx + x, y0 + bh // 2 + y, ci('gold3') if abs(x) + abs(y) < 2 else ci('wood1'))
    rgba = rgba_of(out)
    # a soft shadow of the paper on the map along the inner edge
    sh = (d >= B + 1) & (d <= B + 2) & (rgba[..., 3] == 0)
    rgba[sh] = (20, 12, 18, 70)
    sh2 = (d == B + 3) & (rgba[..., 3] == 0)
    rgba[sh2] = (20, 12, 18, 34)
    return rgba


# ====================================================================== export
def save_png(rgba, path):
    """Save RGBA as an exact indexed PNG when it has <= 256 colours (it always should), else RGBA."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    a = np.ascontiguousarray(rgba)
    flat = a.reshape(-1, 4)
    key = flat.view(np.uint32).ravel()
    uniq, inv = np.unique(key, return_inverse=True)
    if len(uniq) <= 256:
        pal = uniq.view(np.uint8).reshape(-1, 4)
        im = Image.fromarray(inv.reshape(a.shape[:2]).astype(np.uint8), 'P')
        im.putpalette(pal[:, :3].ravel().tolist())
        im.info['transparency'] = bytes(pal[:, 3].tolist())
        im.save(path, optimize=True, transparency=bytes(pal[:, 3].tolist()))
    else:
        Image.fromarray(a, 'RGBA').save(path, optimize=True)


def idx_png(idx, path):
    save_png(rgba_of(idx), path)


REGION_COLORS = [(214, 180, 96), (86, 150, 210), (40, 90, 150), (190, 110, 80), (230, 150, 70),
                 (120, 120, 130), (200, 60, 40), (90, 70, 60), (90, 170, 120), (150, 120, 190),
                 (200, 200, 170), (110, 130, 90)]


def sheet_of(frames, cols=4):
    """Crop a list of full-size index frames to their joint bounds and lay them out in a grid."""
    al = np.zeros((H, W), bool)
    for fr in frames:
        al |= fr >= 0
    ys, xs = np.nonzero(al)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    w, h = x1 - x0, y1 - y0
    rows = (len(frames) + cols - 1) // cols
    sh = np.full((rows * h, cols * w), -1, np.int16)
    for k, fr in enumerate(frames):
        r, c = divmod(k, cols)
        sh[r * h:(r + 1) * h, c * w:(c + 1) * w] = fr[y0:y1, x0:x1]
    return sh, (x0, y0, w, h, cols)


def rebuild(out=OUT, previews=True, page=True):
    """Build every layer of the world map, regions.json, the manifest, the previews and map.html."""
    import time
    t0 = time.time()
    os.makedirs(out, exist_ok=True)
    S, D, M = compose_terrain()
    print(f'terrain {time.time() - t0:.1f}s')
    save_png(rgba_of(S), os.path.join(out, 'terrain.png'))
    wf = water_frames(M, S)
    for f, fr in enumerate(wf):
        idx_png(fr, os.path.join(out, 'water', f'water_{f:02d}.png'))
    lf = life_frames(M, S)
    for f, fr in enumerate(lf):
        idx_png(fr, os.path.join(out, 'life', f'life_{f:02d}.png'))
    print(f'water + life {time.time() - t0:.1f}s')
    clouds, shadows = deco_clouds()
    save_png(clouds, os.path.join(out, 'clouds.png'))
    save_png(shadows, os.path.join(out, 'cloud_shadows.png'))
    # regions, their fog, the reveals
    lab = build_regions(M)
    mask_rgb = np.array(REGION_COLORS, np.uint8)[lab]
    pim = Image.fromarray(lab.astype(np.uint8), 'P')
    pim.putpalette([v for c in REGION_COLORS for v in c])
    pim.save(os.path.join(out, 'regions.png'), optimize=True)
    lab_layer, lab_sprites = labels_layer()
    idx_png(lab_layer, os.path.join(out, 'labels.png'))
    cent_y = {}
    regions = []
    fog_full = {}
    reveal_meta = {}
    for i, (rid, name, state, lm) in enumerate(REGIONS):
        m = lab == i
        ys, xs = np.nonzero(m)
        cy_, cx_ = float(ys.mean()), float(xs.mean())
        cent_y[rid] = cy_
        bill = bank_billows(fog_mask(m, i), 300 + i)
        idx = render_bank(bill, (H, W))
        fog_full[rid] = idx
        save_png(fog_rgba(idx, idx), os.path.join(out, 'fog', f'fog_{rid}.png'))
        frames = reveal_frames(bill, lm, (H, W), seed=i)
        frames[0] = idx
        sh, (x0, y0, w, h, cols) = sheet_of(frames)
        # the reveal frames carry the same drop shadow, thinning as the clouds go
        rgba = rgba_of(sh)
        for k in range(REVEAL_N):
            r_, c_ = divmod(k, cols)
            cell = sh[r_ * h:(r_ + 1) * h, c_ * w:(c_ + 1) * w]
            alpha = int(72 * max(0.0, 1 - k / 9))
            if alpha > 0:
                al = cell >= 0
                s1 = shifted(al, 8, 3) & ~al
                s2 = shifted(al, 11, 4) & ~al & ~s1
                sub = rgba[r_ * h:(r_ + 1) * h, c_ * w:(c_ + 1) * w]
                sub[s1] = (20, 24, 48, alpha)
                sub[s2] = (20, 24, 48, alpha // 2)
        save_png(rgba, os.path.join(out, 'fog', f'reveal_{rid}.png'))
        reveal_meta[rid] = dict(image=f'fog/reveal_{rid}.png', x=x0, y=y0, w=w, h=h, columns=cols,
                                frames=REVEAL_N)
        b, bx, by = lab_sprites[rid]
        idx_png(b, os.path.join(out, 'labels', f'label_{rid}.png'))
        regions.append(dict(
            id=rid, name=name, state=state, discovered=(True if state == 'discovered' else
                                                        'partial' if state == 'partial' else False),
            polygon=[list(p) for p in region_polygon(m)], centre=[round(cx_, 1), round(cy_, 1)],
            landmark=list(lm), mask_index=i, mask_color=list(REGION_COLORS[i]),
            label=dict(image=f'labels/label_{rid}.png', x=bx, y=by, w=int(b.shape[1]), h=int(b.shape[0])),
            fog=f'fog/fog_{rid}.png', reveal=reveal_meta[rid],
            veil_frame=VEIL_FRAME if state == 'partial' else None))
    print(f'regions + fog {time.time() - t0:.1f}s')
    fog_order = sorted(REGION_IDS, key=lambda r: cent_y[r])
    rj = dict(
        map=dict(width=W, height=H, screen=[640, 360], screens=[2, 2]),
        states={'discovered': 'no fog', 'partial': 'half-known: show the reveal at veil_frame (the clouds '
                'have parted round the landmark)', 'hidden': 'thick fog: fog_<id>.png (= reveal frame 0)'},
        reveal=dict(frames=REVEAL_N, fps=12, veil_frame=VEIL_FRAME,
                    note='play frames 0..15 (or veil_frame..15 for a half-known region) at the region box x,y; '
                         'grid sheet, frame k at column k % columns, row k // columns'),
        fog_order=fog_order, mask='regions.png (palette index = mask_index)', regions=regions)
    with open(os.path.join(out, 'regions.json'), 'w') as fh:
        json.dump(rj, fh, indent=1)
    save_png(frame_layer(), os.path.join(out, 'frame.png'))
    manifest = dict(
        name='Florenia world map', size=[W, H], light='upper left', style='painted storybook map, pack palette',
        draw_order=['terrain', 'water', 'cloud_shadows', 'life', 'fog', 'clouds', 'labels', 'frame'],
        layers=dict(
            terrain=dict(image='terrain.png'),
            water=dict(frames=[f'water/water_{f:02d}.png' for f in range(WATER_N)], fps=WATER_FPS),
            life=dict(frames=[f'life/life_{f:02d}.png' for f in range(LIFE_N)], fps=LIFE_FPS),
            cloud_shadows=dict(image='cloud_shadows.png', scroll_px_per_s=[4, 0], wrap_x=True),
            clouds=dict(image='clouds.png', scroll_px_per_s=[4, 0], wrap_x=True),
            fog=dict(regions='regions.json', order=fog_order),
            labels=dict(image='labels.png', per_region='labels/label_<id>.png'),
            frame=dict(image='frame.png')),
        regions='regions.json')
    with open(os.path.join(out, 'world_map.json'), 'w') as fh:
        json.dump(manifest, fh, indent=1)
    if previews:
        make_previews(out, S, M, wf, lf, clouds, shadows, fog_full, rj, lab_layer)
        print(f'previews {time.time() - t0:.1f}s')
    if page:
        build_page(out)
        print(f'page {time.time() - t0:.1f}s')


# ====================================================================== previews
CROPS = {   # landmark crops for the 3x previews (x0, y0, x1, y1)
    'tea_house': (120, 392, 340, 532), 'volcano': (0, 10, 300, 360), 'cave': (330, 50, 560, 230),
    'eel_river': (470, 150, 700, 320), 'great_river': (330, 400, 620, 560),
    'ketropolis': (640, 250, 1060, 570), 'iron_roads': (1030, 80, 1190, 380),
    'ashwood': (1140, 130, 1280, 560), 'coastal_bay_village': (660, 570, 1060, 712),
    'bay': (400, 580, 760, 720),
}


def _rgba_over(base, idx):
    out = base.copy()
    m = idx >= 0
    out[m, :3] = PALARR[idx[m]]
    out[m, 3] = 255
    return out


def _over(base, rgba):
    a = Image.fromarray(base)
    a.alpha_composite(Image.fromarray(rgba))
    return np.array(a)


def _shift_x(rgba, off):
    return np.roll(rgba, off, axis=1)


def _gif(frames, path, ms):
    """Write a GIF with ffmpeg: one palette for the whole loop, no dithering, only the changed
    rectangle stored per frame."""
    import shutil
    import subprocess
    import tempfile
    tmp = tempfile.mkdtemp()
    try:
        for i, f in enumerate(frames):
            Image.fromarray(f).convert('RGB').save(os.path.join(tmp, f'{i:04d}.png'))
        fps = f'{1000 / ms:.4f}'
        pal = os.path.join(tmp, 'pal.png')
        src = ['-framerate', fps, '-i', os.path.join(tmp, '%04d.png')]
        subprocess.run(['ffmpeg', '-v', 'error', '-y'] + src + ['-vf', 'palettegen=max_colors=256:stats_mode=full', pal],
                       check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y'] + src + ['-i', pal, '-lavfi',
                       'paletteuse=dither=none:diff_mode=rectangle', '-loop', '0', path], check=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def make_previews(out, S, M, wf, lf, clouds, shadows, fog_full, rj, lab_layer):
    pv = os.path.join(out, 'preview')
    os.makedirs(pv, exist_ok=True)
    T = rgba_of(S)
    frame = np.array(Image.open(os.path.join(out, 'frame.png')).convert('RGBA'))
    base = _rgba_over(T, wf[0])
    base = _over(base, shadows)
    base = _rgba_over(base, lf[0])
    plain = base.copy()
    # cleared: everything revealed, the clouds drifting over, every banner up
    clear = _over(base, clouds)
    clear = _rgba_over(clear, lab_layer)
    clear = _over(clear, frame)
    Image.fromarray(clear).resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(pv, 'map_clear_2x.png'),
                                                                        optimize=True)
    # the start of a new game: hidden regions under thick fog, half-known ones parted at the centre
    regs = {r['id']: r for r in rj['regions']}
    fog = base.copy()
    for rid in rj['fog_order']:
        r = regs[rid]
        if r['state'] == 'discovered':
            continue
        sheet = np.array(Image.open(os.path.join(out, r['reveal']['image'])).convert('RGBA'))
        k = 0 if r['state'] == 'hidden' else VEIL_FRAME
        x0, y0, w, h, cols = (r['reveal'][q] for q in ('x', 'y', 'w', 'h', 'columns'))
        rr, cc = divmod(k, cols)
        cell = np.zeros((H, W, 4), np.uint8)
        cell[y0:y0 + h, x0:x0 + w] = sheet[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w]
        fog = _over(fog, cell)
    fog = _over(fog, clouds)
    for r in rj['regions']:
        if r['state'] != 'hidden':
            b = np.array(Image.open(os.path.join(out, r['label']['image'])).convert('RGBA'))
            cell = np.zeros((H, W, 4), np.uint8)
            x, y = r['label']['x'], r['label']['y']
            hh, ww = b.shape[:2]
            cell[max(0, y):y + hh, max(0, x):x + ww] = b[max(0, -y):, max(0, -x):][:H - max(0, y), :W - max(0, x)]
            fog = _over(fog, cell)
    fog = _over(fog, frame)
    Image.fromarray(fog).resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(pv, 'map_fog_2x.png'),
                                                                    optimize=True)
    # 3x crops of the landmarks, without clouds or banners
    for k, (x0, y0, x1, y1) in CROPS.items():
        Image.fromarray(plain[y0:y1, x0:x1]).resize(((x1 - x0) * 3, (y1 - y0) * 3), Image.NEAREST).save(
            os.path.join(pv, f'crop_{k}_3x.png'), optimize=True)
    # the animation: one game screen (tea house, river, fields, the bay) at 2x, 8 s at 12 fps
    x0, y0 = 150, 330
    frames = []
    for f in range(LIFE_N):
        a = _rgba_over(T, wf[(f * WATER_FPS // LIFE_FPS) % WATER_N])
        off = (f // 3) % W
        a = _over(a, _shift_x(shadows, off))
        a = _rgba_over(a, lf[f])
        a = _over(a, _shift_x(clouds, off))
        frames.append(np.array(Image.fromarray(a[y0:y0 + 360, x0:x0 + 640]).resize((1280, 720), Image.NEAREST)))
    _gif(frames, os.path.join(pv, 'anim_screen_2x.gif'), 83)
    frames = []
    for f in range(0, LIFE_N, 2):
        a = _rgba_over(T, wf[(f * WATER_FPS // LIFE_FPS) % WATER_N])
        a = _rgba_over(a, lf[f])
        frames.append(a)
    _gif(frames, os.path.join(pv, 'anim_full_1x.gif'), 166)
    # one reveal: the clouds part over the volcano
    r = regs['volcano']
    sheet = np.array(Image.open(os.path.join(out, r['reveal']['image'])).convert('RGBA'))
    x0, y0, w, h, cols = (r['reveal'][q] for q in ('x', 'y', 'w', 'h', 'columns'))
    bx0, by0, bx1, by1 = 0, 0, 420, 400
    frames = []
    seq = [0] * 10 + list(range(REVEAL_N)) + [REVEAL_N - 1] * 14
    for i, k in enumerate(seq):
        f = i % LIFE_N
        a = _rgba_over(T, wf[(f * WATER_FPS // LIFE_FPS) % WATER_N])
        a = _over(a, shadows)
        a = _rgba_over(a, lf[f])
        rr, cc = divmod(k, cols)
        cell = np.zeros((H, W, 4), np.uint8)
        cell[y0:y0 + h, x0:x0 + w] = sheet[rr * h:(rr + 1) * h, cc * w:(cc + 1) * w]
        for rid in rj['fog_order']:
            if rid in ('volcano',) or regs[rid]['state'] == 'discovered':
                continue
            if rid in ('cave', 'eel_river', 'ra'):
                a = _over(a, np.array(Image.open(os.path.join(out, regs[rid]['fog'])).convert('RGBA')))
        a = _over(a, cell)
        frames.append(np.array(Image.fromarray(a[by0:by1, bx0:bx1]).resize(((bx1 - bx0) * 2, (by1 - by0) * 2),
                                                                           Image.NEAREST)))
    _gif(frames, os.path.join(pv, 'reveal_volcano_2x.gif'), 83)


# ====================================================================== the interactive page
PAGE = r'''<title>Florenia Map</title>
<style>
:root {
  color-scheme: dark;
  --bg: #15111a;
  --panel: #221a24;
  --panel-2: #2c2230;
  --line: #4a3a40;
  --ink: #f0e4c2;
  --muted: #b8a88c;
  --accent: #eac660;
  --accent-ink: #26161a;
  --fog: #d4dae6;
  --ok: #7fbf7a;
  --part: #e0a85a;
  --hid: #8a8ca4;
}
@media (prefers-color-scheme: light) {
  :root:not([data-theme="dark"]) {
    --bg: #ece2cb; --panel: #f6efdc; --panel-2: #efe4c8; --line: #c8b48c; --ink: #2a1c18;
    --muted: #6e5a46; --accent: #8a5a1c; --accent-ink: #fff6e0;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--bg); color: var(--ink);
  font: 15px/1.45 ui-rounded, "Trebuchet MS", system-ui, sans-serif;
  padding: 14px max(16px, env(safe-area-inset-right, 0px)) 24px max(16px, env(safe-area-inset-left, 0px));
}
header { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 14px; margin: 0 auto 10px; max-width: 1600px; }
h1 { font-size: 20px; margin: 0; letter-spacing: .02em; }
header p { margin: 0; color: var(--muted); font-size: 13px; }
.bar { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 auto 10px; max-width: 1600px; align-items: center; }
.bar .sp { flex: 1; }
button {
  font: inherit; font-size: 13px; color: var(--ink); background: var(--panel-2); border: 1px solid var(--line);
  border-radius: 6px; padding: 6px 11px; cursor: pointer; min-height: 34px;
}
button:hover { border-color: var(--accent); }
button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
button[aria-pressed="true"] { background: var(--accent); color: var(--accent-ink); border-color: var(--accent); }
.stage {
  position: relative; margin: 0 auto; max-width: 1600px; aspect-ratio: 16 / 9;
  width: min(100%, max(320px, calc((100vh - 150px) * 16 / 9))); overflow: hidden; background: #0c0a10;
  border: 1px solid var(--line); border-radius: 8px; touch-action: none; cursor: grab;
}
.stage.drag { cursor: grabbing; }
.stage canvas {
  position: absolute; left: 0; top: 0; width: 1280px; height: 720px; transform-origin: 0 0;
  image-rendering: pixelated; image-rendering: crisp-edges;
}
.tip {
  position: absolute; pointer-events: none; background: var(--panel); border: 1px solid var(--line);
  color: var(--ink); font-size: 12px; padding: 3px 8px; border-radius: 5px; white-space: nowrap; display: none;
}
.legend { max-width: 1600px; margin: 12px auto 0; display: flex; flex-wrap: wrap; gap: 6px; }
.legend button { display: inline-flex; align-items: center; gap: 7px; }
.dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; background: var(--hid); }
.dot.clear { background: var(--ok); } .dot.partial { background: var(--part); }
.note { max-width: 1600px; margin: 10px auto 0; color: var(--muted); font-size: 12.5px; }
.loading { position: absolute; inset: 0; display: grid; place-items: center; color: var(--muted); }
@media (max-width: 560px) { h1 { font-size: 17px; } button { padding: 6px 9px; } }
</style>
<header>
  <h1>Florenia</h1>
  <p>World map: drag to pan, wheel or buttons to zoom, click a clouded region to clear its fog.</p>
</header>
<div class="bar" role="toolbar" aria-label="Map controls">
  <button id="zfit" aria-pressed="true">Fit</button>
  <button id="z1">1&times;</button>
  <button id="z2">2&times;</button>
  <button id="z3">3&times;</button>
  <span class="sp"></span>
  <button id="labels" aria-pressed="true">Names</button>
  <button id="anim" aria-pressed="true">Animate</button>
  <button id="reveal">Clear all fog</button>
  <button id="reset">Reset fog</button>
</div>
<div class="stage" id="stage">
  <canvas id="map" width="1280" height="720" aria-label="Pixel-art world map of Florenia"></canvas>
  <div class="tip" id="tip"></div>
  <div class="loading" id="loading">Unrolling the map&hellip;</div>
</div>
<div class="legend" id="legend" aria-label="Regions"></div>
<p class="note">Green: discovered. Amber: half-known (the clouds have parted over it). Grey: under cloud. Click a region on the map or its name here to reveal it.</p>
<script>
const D = __DATA__;
const W = 1280, H = 720;
const cv = document.getElementById('map');
const ctx = cv.getContext('2d');
ctx.imageSmoothingEnabled = false;
const stage = document.getElementById('stage');
const tip = document.getElementById('tip');
const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
let reduce = mq.matches;
let animOn = !reduce;
let labelsOn = true;
const I = {};
const load = src => new Promise((ok, bad) => { const im = new Image(); im.onload = () => ok(im); im.onerror = bad; im.src = src; });

async function boot() {
  const jobs = [];
  const put = (k, src) => jobs.push(load(src).then(im => { I[k] = im; }));
  put('terrain', D.img.terrain); put('clouds', D.img.clouds); put('shadows', D.img.shadows); put('frame', D.img.frame);
  I.water = []; I.life = []; I.reveal = {}; I.label = {}; I.hl = {};
  D.img.water.forEach((s, i) => jobs.push(load(s).then(im => { I.water[i] = im; })));
  D.img.life.forEach((s, i) => jobs.push(load(s).then(im => { I.life[i] = im; })));
  for (const r of D.regions) {
    jobs.push(load(D.img.reveal[r.id]).then(im => { I.reveal[r.id] = im; }));
    jobs.push(load(D.img.label[r.id]).then(im => { I.label[r.id] = im; }));
    jobs.push(load(D.img.hl[r.id]).then(im => { I.hl[r.id] = im; }));
  }
  await Promise.all(jobs);
  document.getElementById('loading').remove();
  resetFog(); buildLegend(); fit(); requestAnimationFrame(tick);
}

// ---------------------------------------------------------------- fog state
const S = {};
function initial(r) { return r.state === 'discovered' ? 'clear' : r.state === 'partial' ? 'partial' : 'hidden'; }
function resetFog() { for (const r of D.regions) S[r.id] = { mode: initial(r) }; updateLegend(); dirty = true; }
function reveal(id, now) {
  const s = S[id];
  if (!s || s.mode === 'clear' || s.mode === 'revealing') return;
  if (reduce) { S[id] = { mode: 'clear' }; updateLegend(); dirty = true; return; }
  S[id] = { mode: 'revealing', from: s.mode === 'partial' ? D.veil : 0, t0: now ?? performance.now() };
  updateLegend(); dirty = true;
}
const byId = Object.fromEntries(D.regions.map(r => [r.id, r]));

// ---------------------------------------------------------------- legend
function buildLegend() {
  const el = document.getElementById('legend');
  el.innerHTML = '';
  for (const r of D.regions) {
    const b = document.createElement('button');
    b.dataset.id = r.id;
    b.innerHTML = '<span class="dot"></span><span></span>';
    b.lastChild.textContent = r.name;
    b.addEventListener('click', () => reveal(r.id));
    b.addEventListener('mouseenter', () => { hover = r.id; dirty = true; });
    b.addEventListener('mouseleave', () => { hover = null; dirty = true; });
    b.addEventListener('focus', () => { hover = r.id; dirty = true; });
    b.addEventListener('blur', () => { hover = null; dirty = true; });
    el.appendChild(b);
  }
  updateLegend();
}
function updateLegend() {
  for (const b of document.querySelectorAll('#legend button')) {
    const m = S[b.dataset.id] ? S[b.dataset.id].mode : 'hidden';
    const dot = b.firstChild;
    dot.className = 'dot ' + (m === 'clear' || m === 'revealing' ? 'clear' : m === 'partial' ? 'partial' : '');
    b.setAttribute('aria-label', byId[b.dataset.id].name + ': ' + (m === 'clear' || m === 'revealing' ? 'discovered' : m === 'partial' ? 'half-known, press to reveal' : 'under cloud, press to reveal'));
  }
}

// ---------------------------------------------------------------- drawing
let hover = null, dirty = true, lastKey = '';
function wrapDraw(im, off) {
  ctx.drawImage(im, off, 0);
  if (off > 0) ctx.drawImage(im, off - W, 0);
}
function tick(now) {
  const t = now / 1000;
  const moving = animOn && !reduce;
  const wf = moving ? Math.floor(t * D.waterFps) % D.img.water.length : 0;
  const lf = moving ? Math.floor(t * D.lifeFps) % D.img.life.length : 0;
  const off = moving ? Math.floor(t * 4) % W : 0;
  let revealing = false;
  for (const id in S) if (S[id].mode === 'revealing') revealing = true;
  const key = wf + ':' + lf + ':' + off;
  if (moving || revealing || dirty || key !== lastKey) {
    lastKey = key; dirty = false;
    ctx.clearRect(0, 0, W, H);
    ctx.drawImage(I.terrain, 0, 0);
    ctx.drawImage(I.water[wf], 0, 0);
    wrapDraw(I.shadows, off);
    ctx.drawImage(I.life[lf], 0, 0);
    for (const id of D.fogOrder) {
      const s = S[id], r = byId[id], rv = r.reveal;
      let k = null;
      if (s.mode === 'hidden') k = 0;
      else if (s.mode === 'partial') k = D.veil;
      else if (s.mode === 'revealing') {
        k = s.from + Math.floor((now - s.t0) / 1000 * D.revealFps);
        if (k >= rv.frames) { S[id] = { mode: 'clear' }; k = null; updateLegend(); }
      }
      if (k !== null) {
        const c = k % rv.columns, row = Math.floor(k / rv.columns);
        ctx.drawImage(I.reveal[id], c * rv.w, row * rv.h, rv.w, rv.h, rv.x, rv.y, rv.w, rv.h);
      }
    }
    wrapDraw(I.clouds, off);
    if (hover) ctx.drawImage(I.hl[hover], 0, 0);
    for (const r of D.regions) {
      const m = S[r.id].mode;
      const show = r.id === hover || (labelsOn && (m === 'clear' || m === 'partial'));
      if (show) ctx.drawImage(I.label[r.id], r.label.x, r.label.y);
    }
    ctx.drawImage(I.frame, 0, 0);
  }
  requestAnimationFrame(tick);
}

// ---------------------------------------------------------------- view: fit, zoom, pan
let scale = 1, tx = 0, ty = 0, mode = 'fit';
function fitScale() { return Math.min(stage.clientWidth / W, stage.clientHeight / H); }
function clampPan() {
  const sw = stage.clientWidth, sh = stage.clientHeight, mw = W * scale, mh = H * scale;
  tx = mw <= sw ? (sw - mw) / 2 : Math.min(0, Math.max(sw - mw, tx));
  ty = mh <= sh ? (sh - mh) / 2 : Math.min(0, Math.max(sh - mh, ty));
}
function apply() {
  clampPan();
  cv.style.transform = `translate(${Math.round(tx)}px, ${Math.round(ty)}px) scale(${scale})`;
  for (const [id, m] of [['zfit', 'fit'], ['z1', 1], ['z2', 2], ['z3', 3]])
    document.getElementById(id).setAttribute('aria-pressed', String(mode === m));
}
function zoomTo(s, cx, cy, m) {
  const old = scale;
  cx = cx ?? stage.clientWidth / 2; cy = cy ?? stage.clientHeight / 2;
  const mx = (cx - tx) / old, my = (cy - ty) / old;
  scale = s; mode = m;
  tx = cx - mx * s; ty = cy - my * s;
  apply();
}
function fit() { scale = fitScale(); mode = 'fit'; tx = 0; ty = 0; apply(); }
document.getElementById('zfit').onclick = fit;
document.getElementById('z1').onclick = () => zoomTo(1, null, null, 1);
document.getElementById('z2').onclick = () => zoomTo(2, null, null, 2);
document.getElementById('z3').onclick = () => zoomTo(3, null, null, 3);
window.addEventListener('resize', () => { if (mode === 'fit') fit(); else apply(); });
stage.addEventListener('wheel', e => {
  e.preventDefault();
  const r = stage.getBoundingClientRect();
  const f = e.deltaY < 0 ? 1.25 : 0.8;
  const s = Math.min(4, Math.max(fitScale(), scale * f));
  zoomTo(s, e.clientX - r.left, e.clientY - r.top, Math.abs(s - fitScale()) < 1e-3 ? 'fit' : 'free');
}, { passive: false });

function toMap(e) {
  const r = stage.getBoundingClientRect();
  return [(e.clientX - r.left - tx) / scale, (e.clientY - r.top - ty) / scale];
}
function inPoly(x, y, p) {
  let inside = false;
  for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
    const [xi, yi] = p[i], [xj, yj] = p[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
function regionAt(x, y) {
  if (x < 0 || y < 0 || x >= W || y >= H) return null;
  for (const r of D.regions) if (inPoly(x, y, r.polygon)) return r.id;
  return null;
}
let drag = null;
stage.addEventListener('pointerdown', e => {
  drag = { x: e.clientX, y: e.clientY, tx, ty, moved: false, id: e.pointerId };
  stage.setPointerCapture(e.pointerId);
});
stage.addEventListener('pointermove', e => {
  if (drag && drag.id === e.pointerId) {
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) { drag.moved = true; stage.classList.add('drag'); }
    if (drag.moved) { tx = drag.tx + dx; ty = drag.ty + dy; apply(); }
  }
  const [mx, my] = toMap(e);
  const id = regionAt(mx, my);
  if (id !== hover) { hover = id; dirty = true; }
  if (id && e.pointerType === 'mouse') {
    const r = stage.getBoundingClientRect();
    const m = S[id].mode;
    tip.style.display = 'block';
    tip.textContent = byId[id].name + (m === 'hidden' ? ' \u2014 click to clear the clouds' : m === 'partial' ? ' \u2014 half-known, click to explore' : '');
    tip.style.left = Math.min(r.width - tip.offsetWidth - 6, e.clientX - r.left + 14) + 'px';
    tip.style.top = Math.min(r.height - 28, e.clientY - r.top + 14) + 'px';
  } else tip.style.display = 'none';
});
stage.addEventListener('pointerleave', () => { hover = null; dirty = true; tip.style.display = 'none'; });
stage.addEventListener('pointerup', e => {
  if (drag && !drag.moved) {
    const [mx, my] = toMap(e);
    const id = regionAt(mx, my);
    if (id) reveal(id);
  }
  drag = null; stage.classList.remove('drag');
});

document.getElementById('labels').onclick = e => { labelsOn = !labelsOn; e.currentTarget.setAttribute('aria-pressed', String(labelsOn)); dirty = true; };
const animBtn = document.getElementById('anim');
animBtn.setAttribute('aria-pressed', String(animOn));
animBtn.onclick = () => { animOn = !animOn; animBtn.setAttribute('aria-pressed', String(animOn)); dirty = true; };
mq.addEventListener('change', e => { reduce = e.matches; if (reduce) { animOn = false; animBtn.setAttribute('aria-pressed', 'false'); } dirty = true; });
document.getElementById('reset').onclick = resetFog;
document.getElementById('reveal').onclick = () => { const now = performance.now(); for (const r of D.regions) reveal(r.id, now); };
boot();
</script>
'''


def _uri(path):
    with open(path, 'rb') as fh:
        return 'data:image/png;base64,' + base64.b64encode(fh.read()).decode('ascii')


def _uri_arr(rgba):
    bio = io.BytesIO()
    tmp = os.path.join(OUT, '.tmp_hl.png')
    save_png(rgba, tmp)
    with open(tmp, 'rb') as fh:
        data = fh.read()
    os.remove(tmp)
    return 'data:image/png;base64,' + base64.b64encode(data).decode('ascii')


def build_page(out=OUT):
    """map.html: one self-contained page, every image inlined as a data URI."""
    with open(os.path.join(out, 'regions.json')) as fh:
        rj = json.load(fh)
    lab = np.array(Image.open(os.path.join(out, 'regions.png')))
    img = dict(terrain=_uri(os.path.join(out, 'terrain.png')), clouds=_uri(os.path.join(out, 'clouds.png')),
               shadows=_uri(os.path.join(out, 'cloud_shadows.png')), frame=_uri(os.path.join(out, 'frame.png')),
               water=[_uri(os.path.join(out, 'water', f'water_{f:02d}.png')) for f in range(WATER_N)],
               life=[_uri(os.path.join(out, 'life', f'life_{f:02d}.png')) for f in range(LIFE_N)],
               reveal={}, label={}, hl={})
    regions = []
    for r in rj['regions']:
        img['reveal'][r['id']] = _uri(os.path.join(out, r['reveal']['image']))
        img['label'][r['id']] = _uri(os.path.join(out, r['label']['image']))
        # the hover highlight: a dotted gold line round the region and a faint warm wash
        m = lab == r['mask_index']
        e = m & ~erode(m, 1)
        hl = np.zeros((H, W, 4), np.uint8)
        yy, xx = np.nonzero(e)
        dots = ((xx + yy) // 2) % 2 == 0
        hl[yy[dots], xx[dots]] = (*pixel.PAL['gold4'], 255)
        hl[yy[~dots], xx[~dots]] = (*pixel.PAL['wood1'], 200)
        img['hl'][r['id']] = _uri_arr(hl)
        regions.append(dict(id=r['id'], name=r['name'], state=r['state'], polygon=r['polygon'],
                            label=r['label'], reveal=r['reveal']))
    data = dict(img=img, regions=regions, fogOrder=rj['fog_order'], veil=VEIL_FRAME,
                revealFps=rj['reveal']['fps'], waterFps=WATER_FPS, lifeFps=LIFE_FPS)
    html = PAGE.replace('__DATA__', json.dumps(data, separators=(',', ':')))
    with open(os.path.join(out, 'map.html'), 'w') as fh:
        fh.write(html)
    return len(html)


if __name__ == '__main__':
    rebuild()

