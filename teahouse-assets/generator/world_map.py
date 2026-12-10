"""The world map of Florenia: a bird's-eye RPG world map, 1280x720 (2x2 game screens).

The land is seen from above with the classic world-map tilt: the ground is flat on the screen, and
everything that has height (mountains, the volcano, trees, houses, towers) is lifted up the screen
by K = 0.72 px per px of height, so you see its south face and it hides what stands behind it.
Light comes from the upper left (west-north-west, high), so west faces are lit, east faces are in
shade, and everything casts a short shadow to the right.

Layout (from the sketch, left to right, top to bottom):
  volcano (top left, glowing lava, smoke) with a curving ridge of round mountains to its right;
  the cave in the mountains at the top centre, where the eel river starts; the great river coming
  from the top centre-right, winding down and to the south-west to its mouth at the bottom left;
  the tea house by its own little lake west of the river, with fields and garden trees and the
  mountains behind; Ketropolis on the east bank (towers, chimneys, industry, parks); the iron
  roads (a railway north to south) right of it; the Ashwood Forest at the right edge (dead silver
  ash, mist, violet glints); the coast along the bottom with the bay and the coastal bay village.
  Two regions cut off at the left edge stay "???" under cloud.

How it is drawn:
  * every colour is a palette entry (pixel.RAMPS + ash_palette ramps). The world is painted as a
    palette-index image; light and shadow step colours along their own ramp, never blend;
  * a height field (hand-placed peaks built from ridge "tents", so their faces read as clean
    facets; a ribbed volcano cone) is lit, its tones quantised, and rendered front-to-back
    column by column into the tilted view with a depth buffer; ridge silhouettes get a dark line;
  * ground marks are placed with blue-noise spacing as tiny stamps (grass tufts, flowers, waves),
    trees and buildings are small hand-shaped sprites with selective outlines, sorted back to front
    and depth-tested against the terrain, each casting a stepped shadow onto the ground;
  * the fog of war is a sea of billowy cumulus puffs per region, lit from the upper left, with a
    reveal where the puffs part from the region's centre and dissolve through an ordered dither.

Layers written to teahouse-assets/world_map/ (all 1280x720 RGBA unless noted):
  terrain.png, water/water_00..15.png (16 f, 8 fps), life/life_00..95.png (96 f, 12 fps),
  cloud_shadows.png and clouds.png (tile in x; scroll them), fog/fog_<region>.png,
  fog/reveal_<region>.png (16-frame strip cropped to the region box), regions.png (mask),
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


# ====================================================================== geometry (from the sketch)
COAST = [(-12, 598), (40, 603), (100, 613), (160, 623), (205, 633), (262, 643), (318, 655),
         (372, 657), (412, 642), (444, 620), (484, 602), (532, 594), (582, 599), (622, 614),
         (652, 636), (690, 652), (742, 655), (792, 646), (842, 641), (892, 649), (936, 660),
         (968, 650), (994, 632), (1026, 628), (1058, 642), (1104, 660), (1158, 668), (1214, 656),
         (1292, 640)]

GREAT_RIVER = [(918, -14), (896, 28), (860, 66), (806, 102), (748, 132), (698, 166), (664, 210),
               (646, 258), (640, 300), (636, 340), (612, 380), (566, 409), (508, 431), (452, 454),
               (402, 481), (358, 511), (318, 543), (284, 574), (260, 602), (244, 630), (238, 662)]
GR_WIDTH = [(0.0, 7.0), (0.25, 9.0), (0.45, 11.0), (0.75, 13.0), (0.93, 15.0), (1.0, 22.0)]

EEL_RIVER = [(431, 150), (452, 170), (486, 186), (526, 200), (562, 220), (594, 246), (619, 270),
             (638, 292)]
EEL_WIDTH = [(0.0, 3.0), (0.4, 4.5), (1.0, 6.0)]

# the tea house's lake and the stream that runs from it to the great river past the mill
LAKE = (206, 424, 44, 21)               # cx, cy, rx, ry
STREAM = [(246, 430), (276, 441), (308, 446), (342, 454), (376, 462), (418, 472)]

TEAHOUSE = (206, 470)                   # ground position of the house's front centre
MILL = (318, 448)
WINDMILL = (538, 528)
FARM = (498, 382)
PASTURE = [(512, 372), (566, 366), (578, 396), (522, 404)]
STONES = (392, 352)
SHRINE = (304, 486)
SHELTER = (246, 330)                    # the volcano's winter refuge by the hot springs
CAVE = (431, 146)
LIGHTHOUSE = (1018, 626)
TUNNEL = (1106, 122)
STATION = (1030, 432)
CAMP = (1236, 404)                      # the Ashwood tribe's clearing
LOGGING = (1150, 300)

VOLCANO = dict(cx=122, cy=188, R=156, H=150, crater=22)

# hand-placed peaks: (x, y, height, radius, style)  'sharp' snowy range, 'round' ridge, 'hill'
PEAKS = [
    # the northern range behind the cave: a back row of big peaks, a front row, then foothills
    (256, 92, 62, 52, 'sharp'), (300, 70, 80, 58, 'sharp'), (352, 62, 86, 60, 'sharp'),
    (410, 78, 94, 62, 'sharp'), (470, 64, 80, 58, 'sharp'), (528, 80, 74, 54, 'sharp'),
    (585, 66, 86, 60, 'sharp'), (642, 84, 70, 52, 'sharp'), (700, 66, 78, 56, 'sharp'),
    (758, 46, 64, 50, 'sharp'), (812, 26, 50, 44, 'sharp'),
    (280, 128, 46, 44, 'sharp'), (330, 118, 54, 46, 'sharp'), (380, 134, 48, 42, 'sharp'),
    (476, 124, 50, 44, 'sharp'), (522, 142, 38, 38, 'sharp'), (566, 128, 52, 44, 'sharp'),
    (620, 136, 44, 42, 'sharp'), (672, 128, 46, 42, 'sharp'), (722, 110, 42, 40, 'sharp'),
    (304, 162, 24, 30, 'sharp'), (352, 168, 22, 28, 'sharp'), (548, 170, 22, 28, 'sharp'),
    (604, 172, 20, 26, 'sharp'), (652, 166, 22, 28, 'sharp'), (706, 152, 22, 28, 'sharp'),
    # east of the river: the range the iron road tunnels through
    (846, 16, 40, 36, 'sharp'), (940, 52, 70, 54, 'sharp'), (998, 36, 64, 50, 'sharp'),
    (1054, 60, 72, 54, 'sharp'), (1114, 80, 70, 52, 'sharp'), (1168, 46, 66, 52, 'sharp'),
    (1222, 64, 62, 50, 'sharp'), (1272, 44, 58, 48, 'sharp'),
    (968, 104, 42, 40, 'sharp'), (1028, 112, 38, 38, 'sharp'), (1168, 112, 40, 38, 'sharp'),
    (1226, 120, 34, 36, 'sharp'), (902, 92, 34, 36, 'sharp'),
    # the curving ridge of round mountains beside the volcano (the sketch's arches)
    (296, 282, 46, 48, 'round'), (344, 246, 58, 52, 'round'), (400, 226, 56, 52, 'round'),
    (458, 238, 52, 50, 'round'), (512, 262, 44, 46, 'round'), (558, 292, 34, 40, 'round'),
    (328, 318, 26, 34, 'round'), (420, 296, 30, 38, 'round'), (484, 306, 24, 34, 'round'),
    (372, 290, 34, 38, 'round'),
    # foothills behind the tea house lake
    (140, 362, 26, 34, 'round'), (192, 350, 32, 38, 'round'), (250, 366, 22, 32, 'round'),
    (96, 384, 18, 30, 'round'), (166, 380, 14, 24, 'round'),
    # wooded hills north of Ketropolis
    (790, 178, 18, 40, 'hill'), (870, 150, 24, 46, 'hill'), (948, 150, 26, 44, 'hill'),
    (1004, 196, 18, 40, 'hill'), (850, 232, 12, 34, 'hill'),
    # hills in the west (under the fog)
    (40, 452, 20, 40, 'hill'), (70, 520, 14, 34, 'hill'),
]
# range spines that tie the peaks together: (polyline, height)
SPINES = [
    ([(262, 304), (298, 268), (348, 240), (402, 222), (458, 234), (512, 258), (556, 290),
      (586, 320)], 30, 'round'),
]

# Ketropolis
CITY = [(652, 300), (700, 286), (770, 288), (840, 300), (906, 294), (980, 310), (1040, 332),
        (1052, 402), (1046, 480), (1020, 538), (950, 560), (870, 566), (800, 556), (730, 540),
        (682, 512), (646, 474), (628, 438), (640, 400), (652, 352)]

# roads: (points, width, kind)
ROADS = [
    # tea house -> stone bridge -> along the east bank -> the city's west gate
    ([(206, 476), (236, 482), (282, 490), (330, 497), (372, 499), (404, 494), (420, 486),
      (446, 474), (480, 462), (526, 452), (574, 446), (620, 440), (652, 436)], 3, 'road'),
    # tea house round the lake and up to the volcano's refuge
    ([(196, 462), (162, 452), (146, 430), (150, 404), (172, 384), (206, 366), (228, 350),
      (242, 338)], 2, 'path'),
    # the city north along the river to the eel river ford, then up to the cave
    ([(660, 320), (662, 296), (650, 278), (632, 266), (606, 252), (580, 238), (552, 222),
      (520, 210), (488, 196), (462, 176), (444, 158)], 2, 'path'),
    # the city south to the coastal bay village
    ([(800, 552), (796, 576), (786, 600), (772, 622), (760, 636)], 3, 'road'),
    # tea house to the beach and its little jetty
    ([(212, 482), (216, 512), (206, 546), (198, 580), (196, 608)], 2, 'path'),
    # tea house west into the unknown
    ([(150, 452), (110, 462), (70, 470), (30, 476), (-6, 480)], 2, 'path'),
    # farm lane to the windmill
    ([(526, 452), (530, 480), (536, 506), (538, 522)], 2, 'path'),
    # the city east to the logging camp at the forest edge
    ([(1040, 400), (1070, 380), (1100, 352), (1130, 326), (1150, 306)], 2, 'road'),
    # the shore path along the bay
    ([(452, 616), (500, 600), (560, 596), (612, 606), (648, 628), (690, 640)], 2, 'path'),
]

# the iron road: from the tunnel south past the city to the harbour
RAIL = [(1106, 118), (1104, 170), (1100, 240), (1098, 320), (1100, 400), (1097, 470),
        (1090, 530), (1072, 576), (1042, 604), (1004, 618), (972, 622)]
RAIL_SPUR = [(1099, 452), (1084, 440), (1062, 434), (1036, 432)]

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
    ('ketropolis', 'Ketropolis', 'partial', (850, 420)),
    ('coastal_bay_village', 'Coastal Bay Village', 'partial', (800, 628)),
    ('iron_roads', 'Iron Roads', 'partial', (1100, 330)),
    ('volcano', 'Volcano', 'hidden', (118, 70)),
    ('cave', 'Cave', 'hidden', CAVE),
    ('eel_river', 'Eel River', 'hidden', (562, 220)),
    ('ashwood', 'Ashwood Forest', 'hidden', CAMP),
    ('ra', '???', 'hidden', (52, 460)),
    ('ning', '???', 'hidden', (90, 660)),
]
REGION_IDS = [r[0] for r in REGIONS]


def interp_w(table, t):
    ts, ws = zip(*table)
    return np.interp(t, ts, ws)


# ====================================================================== masks
def build_masks():
    """Sea, rivers, lake, land and the distance fields everything else is laid out with."""
    M = {}
    yy, xx = np.mgrid[0:H, 0:W]
    M['yy'], M['xx'] = yy, xx
    # the coast: a spline through the sketch points, nudged by a little low noise so it is not smooth
    coast = catmull(COAST, per=24)
    coast, ct = resample(coast, 1.0)
    wob = np.interp(np.arange(len(coast)), np.arange(0, len(coast), 9),
                    rng_of(3).normal(0, 1.4, len(range(0, len(coast), 9))))
    wob = ndi.gaussian_filter1d(wob, 3)
    coast[:, 1] += wob
    sea = poly_mask(list(map(tuple, coast)) + [(1300, 740), (-20, 740)])
    M['coast_line'] = coast
    # the great river and the eel river
    gr_d, gr_t = line_field(catmull(GREAT_RIVER, per=20))
    gr_w = interp_w(GR_WIDTH, gr_t) * (1 + 0.08 * noise((H, W), 14, 11))
    river = gr_d < gr_w / 2
    eel_d, eel_t = line_field(catmull(EEL_RIVER, per=20))
    eel_w = interp_w(EEL_WIDTH, eel_t)
    eel = eel_d < eel_w / 2
    st_d, st_t = line_field(catmull(STREAM, per=16))
    stream = st_d < 1.6
    # the tea house lake (a soft-edged ellipse with a bay on its north shore)
    cx, cy, rx, ry = LAKE
    ang = np.arctan2(yy - cy, xx - cx)
    rr = np.hypot((xx - cx) / rx, (yy - cy) / ry)
    lake = rr < 1 + 0.10 * np.sin(3 * ang + 1.2) + 0.06 * np.sin(5 * ang + 0.3)
    lake = clean_mask(lake, 1)
    water = sea | river | eel | stream | lake
    M.update(sea=sea, river=river, eel=eel, stream=stream, lake=lake, water=water, land=~water,
             gr_d=gr_d, gr_t=gr_t, gr_w=gr_w, eel_d=eel_d, eel_t=eel_t, st_d=st_d)
    M['sea_d'] = ndi.distance_transform_edt(~sea)           # land distance to the sea
    M['coast_d'] = ndi.distance_transform_edt(sea)          # sea distance to land
    M['water_d'] = ndi.distance_transform_edt(~water)
    M['city'] = poly_mask(CITY) & ~water
    # roads
    road = np.zeros((H, W), bool)
    road_kind = np.zeros((H, W), np.int8)
    for pts, wd, kind in ROADS:
        d, _ = line_field(catmull(pts, per=14))
        m = d < wd / 2 + 0.01
        road |= m
        road_kind[m] = 2 if kind == 'road' else 1
    M['road'] = road & ~water
    M['road_kind'] = road_kind
    rd, rt = line_field(catmull(RAIL, per=20))
    sd, _ = line_field(catmull(RAIL_SPUR, per=10))
    M['rail_d'] = np.minimum(rd, sd)
    M['rail_t'] = rt
    return M


# ====================================================================== height field
def _tent_peak(cx, cy, hh, R, style, seed):
    """One mountain built from ridge "tents": a front spur runs from the apex toward the viewer and
    two more run back left and back right, so the peak reads as a pyramid with a lit west face, a
    mid south face and a shaded east face. Erosion gullies run down the rock between them."""
    r = random.Random(seed)
    x0, x1 = int(cx - R - 3), int(cx + R + 4)
    y0, y1 = int(cy - R - 3), int(cy + R + 4)
    Y, X = np.mgrid[y0:y1, x0:x1].astype(float)
    dx, dy = X - cx, Y - cy
    rr = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    if style == 'hill':
        q = np.clip(1 - (rr / R) ** 2, 0, 1)
        sk = 1 + 0.15 * np.cos(th - r.uniform(0, 6.28))
        return x0, y0, hh * q ** 2 * sk
    sharp = style == 'sharp'
    if style == 'round':
        # a rounded hump, leaning a little, with one soft shoulder toward the viewer
        q = np.clip(1 - (rr / R) ** 2, 0, 1)
        ph = r.uniform(0, 6.28)
        h = hh * q ** 1.25 * (1 + 0.10 * np.cos(th - ph))
        a = math.radians(90 + r.uniform(-50, 50))
        along = (dx * math.cos(a) + dy * math.sin(a)) / R
        across = (-dx * math.sin(a) + dy * math.cos(a)) / R
        h = h + hh * 0.12 * np.clip(1 - np.abs(across) * 4, 0, 1) * np.clip(along, 0, 1) * q
        return x0, y0, ndi.gaussian_filter(h, 1.0)
    h = hh * np.clip(1 - rr / R, 0, 1) ** (1.25 if sharp else 1.1) * (0.80 if sharp else 0.9)
    angs = [90 + r.uniform(-38, 38), 205 + r.uniform(-22, 22), 335 + r.uniform(-22, 22)]
    if r.random() < 0.6:
        angs.append(145 + r.uniform(-15, 15) if r.random() < 0.5 else 35 + r.uniform(-15, 15))
    for a in angs:
        a = math.radians(a)
        L = R * r.uniform(0.85, 1.05)
        bend = r.uniform(-0.3, 0.3)
        ts = np.linspace(0, 1, max(8, int(L / 2)))
        ca, sa = math.cos(a), math.sin(a)
        px = cx + ts * L * ca - bend * L * ts * (1 - ts) * sa
        py = cy + ts * L * sa + bend * L * ts * (1 - ts) * ca
        d = np.full(X.shape, 1e9)
        tt = np.zeros(X.shape)
        for k in range(len(ts)):
            dk = (X - px[k]) ** 2 + (Y - py[k]) ** 2
            m = dk < d
            d[m] = dk[m]
            tt[m] = ts[k]
        d = np.sqrt(d)
        prof = hh * (1 - tt) ** (1.15 if sharp else 1.0)
        slope = hh / R * (r.uniform(1.15, 1.45) if sharp else r.uniform(0.9, 1.1))
        h = np.maximum(h, prof - slope * d)
    if sharp:
        # one or two short spurs part-way down the front face: the creases a painter adds
        for _ in range(r.choice((1, 2, 2))):
            a = math.radians(90 + r.uniform(-70, 70))
            st = r.uniform(0.3, 0.5)
            L = R * r.uniform(0.45, 0.6)
            sx, sy = cx + math.cos(a) * R * st * 0.6, cy + math.sin(a) * R * st * 0.6
            ts = np.linspace(0, 1, 14)
            px = sx + ts * L * math.cos(a)
            py = sy + ts * L * math.sin(a)
            d = np.full(X.shape, 1e9)
            tt = np.zeros(X.shape)
            for k in range(len(ts)):
                dk = (X - px[k]) ** 2 + (Y - py[k]) ** 2
                m = dk < d
                d[m] = dk[m]
                tt[m] = ts[k]
            d = np.sqrt(d)
            top = hh * (1 - st) ** 1.15 * 0.92
            h = np.maximum(h, top * (1 - tt) - hh / R * 1.4 * d)
    h = np.clip(h, 0, None)
    if not sharp:
        h = ndi.gaussian_filter(h, 3.4)
    return x0, y0, h


def _spine(pts, hh, R=30):
    d, t = line_field(catmull(pts, per=16))
    return hh * np.clip(1 - d / R, 0, 1) ** 1.3 * (0.8 + 0.2 * np.sin(t * 17.0))


def _paste_max(hf, x0, y0, h):
    hh, ww = h.shape
    xs0, ys0 = max(0, x0), max(0, y0)
    xs1, ys1 = min(W, x0 + ww), min(H, y0 + hh)
    if xs0 >= xs1 or ys0 >= ys1:
        return
    sub = h[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
    hf[ys0:ys1, xs0:xs1] = np.maximum(hf[ys0:ys1, xs0:xs1], sub)


OLD_FLOWS = [   # cooled black lava from older eruptions
    [(140, 207), (152, 224), (160, 246), (170, 270), (176, 292)],
    [(92, 204), (78, 214), (62, 228), (48, 244)],
]
LAVA = [
    # from the crater rim down the cone (world coords): one long flow to the south-west, one short
    # tongue down the front that cools before it reaches the foot
    [(112, 208), (108, 222), (100, 238), (96, 254), (86, 270), (80, 288), (68, 304), (58, 320),
     (50, 334)],
    [(132, 209), (136, 222), (133, 236), (139, 250), (137, 264), (144, 278)],
    [(101, 204), (90, 212), (82, 224), (70, 234), (62, 248), (52, 258)],
]


def build_height(M):
    hf = np.zeros((H, W))
    mat = np.zeros((H, W), np.int8)          # 0 ground, 1 mountain, 2 volcano, 3 hill
    for pts, hh, style in SPINES:
        sp = _spine(pts, hh, 30 if style == 'sharp' else 34)
        if style == 'round':
            sp = ndi.gaussian_filter(sp, 2.0)
        mat[(sp > hf) & (sp > 0.5)] = 1
        hf = np.maximum(hf, sp)
    for i, (x, y, hh, R, style) in enumerate(PEAKS):
        x0, y0, h = _tent_peak(x, y, hh, R, style, 100 + i)
        before = hf.copy()
        _paste_max(hf, x0, y0, h)
        mat[(hf > before + 0.01) & (hf > 0.5)] = 3 if style == 'hill' else 1
    # the volcano: a concave ribbed cone with a crater
    v = VOLCANO
    yy, xx = M['yy'], M['xx']
    dx, dy = xx - v['cx'], yy - v['cy']
    rr = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    q = np.clip(1 - rr / v['R'], 0, 1)
    vh = v['H'] * q ** 1.35
    rim = v['H'] * (1 - v['crater'] / v['R']) ** 1.35
    inner = rr < v['crater']
    vh = np.where(inner, rim - 14 * (1 - (rr / v['crater']) ** 2) ** 0.7, np.minimum(vh, rim + 2.5))
    vh = np.where((rr >= v['crater']) & (rr < v['crater'] + 4), vh + 2.5 * (1 - (rr - v['crater']) / 4), vh)
    # ribs: sharp ridges with V gullies between them (a triangle wave round the cone)
    wander = 0.05 * np.sin(rr / 23.0 + 1.3) + 0.03 * np.sin(rr / 11.0 + 0.7)
    ph = (th + wander) * 13 / (2 * np.pi)
    tri = 1 - 2 * np.abs(ph - np.floor(ph) - 0.5) * 2
    amp = 5.5 * np.clip((rr - v['crater']) / (v['R'] * 0.5), 0, 1) * np.clip(q * 3, 0, 1) * (~inner)
    vh = vh + amp * tri
    # the lava channels are cut a little into the slope
    lava_d = np.full((H, W), 99.0)
    lava_t = np.zeros((H, W))
    for path in LAVA:
        d, t = line_field(catmull(path, per=10))
        m = d < lava_d
        lava_d[m] = d[m]
        lava_t[m] = t[m]
    vh = vh - 2.0 * np.clip(1 - lava_d / 3.0, 0, 1)
    vh = np.clip(vh, 0, None)
    vm = vh > hf
    mat[vm & (vh > 0.5)] = 2
    hf = np.maximum(hf, vh)
    M['lava_d'], M['lava_t'] = lava_d, lava_t
    old_d = np.full((H, W), 99.0)
    for path in OLD_FLOWS:
        d, _ = line_field(catmull(path, per=10))
        old_d = np.minimum(old_d, d)
    M['old_d'] = old_d
    M['volcano_r'] = rr
    # the cliffs along the east coast: a plateau that drops straight into the sea
    sd = M['sea_d']
    zone = np.clip((xx - 1040) / 12, 0, 1) * np.clip((1250 - xx) / 20, 0, 1)
    zone = np.maximum(zone, np.clip((xx - 975) / 8, 0, 1) * np.clip((1036 - xx) / 6, 0, 1))
    cliff_zone = zone > 0
    plateau = 9.0 * zone * np.clip((sd - 0.5) / 1.5, 0, 1) * (1 + 0.15 * noise((H, W), 6, 5))
    plateau *= np.clip(1 - (sd - 18) / 16, 0, 1)
    hf = np.maximum(hf, plateau)
    M['cliff'] = (plateau > 0.5)
    # carve the river valleys, the lake and the sea out of the mountains
    for key, wd, reach in (('gr_d', 6, 26), ('eel_d', 3, 18), ('st_d', 2, 10)):
        f = np.clip((M[key] - wd) / reach, 0, 1) ** 0.9
        hf *= f
    hf *= np.clip(M['sea_d'] / 4.0, 0, 1) ** 0.5 * (~M['cliff']) + M['cliff']
    hf[M['water']] = 0
    hf[M['lake']] = 0
    # the city, roads and fields are flat; the iron road runs in a cutting up to its tunnel
    flat = dilate(M['city'], 4)
    hf[flat] *= 0.0
    hf *= np.where(yy > TUNNEL[1] - 2, np.clip((M['rail_d'] - 3) / 10, 0, 1), 1.0)
    M['h'] = hf
    M['mat'] = mat
    # slope and normal
    gy, gx = np.gradient(hf)
    M['gx'], M['gy'] = gx, gy
    M['slope'] = np.hypot(gx, gy)
    return hf


# ====================================================================== stamps
def stamp(G, x, y, rows, legend, mask=None):
    """Paint a tiny hand-drawn stamp (rows of chars) into an index image at (x, y) = top-left."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            c = legend.get(ch)
            if c is None:
                continue
            xx, yy = int(x) + i, int(y) + j
            if 0 <= xx < G.shape[1] and 0 <= yy < G.shape[0] and (mask is None or mask[yy, xx]):
                G[yy, xx] = c if c >= 0 else stepi(G[yy, xx], c + 100) if c < -50 else G[yy, xx]


def put(G, x, y, c, mask=None):
    x, y = int(x), int(y)
    if 0 <= x < G.shape[1] and 0 <= y < G.shape[0] and (mask is None or mask[y, x]):
        G[y, x] = c


def put_step(G, x, y, n, mask=None):
    x, y = int(x), int(y)
    if 0 <= x < G.shape[1] and 0 <= y < G.shape[0] and (mask is None or mask[y, x]):
        G[y, x] = stepi(G[y, x], n)


TUFTS = [  # '#' = one step darker, '+' = one step lighter
    ['#.#'], ['.+.', '#.#'], ['#.#.#'], ['+.', '#.'], ['.#', '#.'], ['+#'],
]
FLOWER_COLS = ['cloud3', 'gold3', 'pink3', 'purp3', 'gold4', 'pink4', 'red4']


# ====================================================================== ground (world space)
FIELDS = [
    # polygon, kind, stripe angle (deg)   (tea rows, wheat, barley, plough, paddy, cabbages)
    ([(244, 452), (300, 456), (330, 470), (318, 488), (262, 482), (238, 470)], 'tea', 8),
    ([(248, 492), (318, 496), (348, 508), (334, 532), (262, 526), (240, 508)], 'tea', 14),
    ([(132, 486), (194, 488), (200, 520), (180, 540), (130, 530)], 'wheat', 82),
    ([(226, 524), (300, 534), (296, 566), (232, 560), (218, 544)], 'plough', 20),
    ([(110, 538), (172, 544), (186, 572), (156, 590), (108, 580)], 'paddy', 0),
    ([(150, 470), (192, 476), (196, 484), (132, 484)], 'cabbage', 0),
    # farmland between the river and the bay
    ([(460, 486), (520, 474), (528, 502), (470, 516)], 'wheat', 70),
    ([(546, 470), (600, 462), (612, 494), (552, 504)], 'barley', 60),
    ([(470, 524), (526, 512), (530, 548), (486, 560)], 'plough', 40),
    ([(552, 512), (612, 504), (626, 540), (566, 552)], 'wheat', 64),
    ([(430, 548), (470, 538), (486, 570), (446, 580)], 'cabbage', 0),
    ([(612, 556), (660, 550), (676, 584), (630, 594)], 'barley', 50),
    # the west (under the fog)
    ([(20, 410), (80, 418), (78, 446), (18, 440)], 'wheat', 75),
    ([(14, 520), (64, 528), (60, 556), (10, 552)], 'plough', 30),
]


def paint_ground(M):
    """The world seen from straight above, as palette indices (before light and tilt)."""
    yy, xx = M['yy'], M['xx']
    G = np.full((H, W), ci('leaf3'), np.int16)
    land = M['land']
    # meadow tones: big clean patches of sun and shade
    n1 = noise((H, W), 20, 21, 2)
    n2 = noise((H, W), 7, 22)
    light = np.zeros((H, W), bool)
    dark = np.zeros((H, W), bool)
    # drier sage grass toward the volcano and the Ashwood, ash soil in the forest itself
    vr = M['volcano_r']
    dry = (vr < VOLCANO['R'] * 1.15 + 18 * n2)
    sage = np.where(light, ci('sage5'), np.where(dark, ci('sage3'), ci('sage4')))
    G[dry] = sage[dry]
    ash = (xx > 1172 + 10 * noise((H, W), 12, 23)) & (M['h'] < 6) & (yy > 60)
    M['ash'] = ash
    ashg = np.where((n1 + 0.4 * n2) > 0.25, ci('ashsoil2'), np.where((n1 + 0.3 * n2) < -0.35, ci('sage1'),
                                                                     ci('ashsoil1')))
    G[ash] = ashg[ash]
    edge_ash = (xx > 1150 + 10 * noise((H, W), 12, 23)) & ~ash & (M['h'] < 6) & (yy > 60)
    G[edge_ash] = np.where(light, ci('sage3'), ci('sage2'))[edge_ash]
    # fields
    fmask = np.zeros((H, W), bool)
    for poly, kind, ang in FIELDS:
        m = poly_mask(poly) & land
        fmask |= m
        a = math.radians(ang)
        u = (xx * math.cos(a) + yy * math.sin(a))
        if kind == 'tea':          # rows of round tea bushes: lit top, dark gap
            ph = np.mod(u, 4)
            c = np.where(ph < 1, ci('leaf1'), np.where(ph < 2, ci('leaf2'), np.where(ph < 3, ci('leaf3'),
                                                                                       ci('leaf2'))))
            bush = np.mod(xx * math.sin(a) - yy * math.cos(a), 5) < 1
            c = np.where(bush & (ph >= 1) & (ph < 3), ci('leaf2'), c)
        elif kind == 'wheat':
            ph = np.mod(u, 3)
            c = np.where(ph < 1, ci('gold2'), ci('gold3'))
        elif kind == 'barley':
            ph = np.mod(u, 3)
            c = np.where(ph < 1, ci('hinoki2'), ci('hinoki3'))
        elif kind == 'plough':
            ph = np.mod(u, 3)
            c = np.where(ph < 1, ci('wood2'), ci('wood3'))
        elif kind == 'paddy':       # flooded squares with green shoots
            cell = (np.mod(xx + (yy // 9) * 4, 13) == 0) | (np.mod(yy, 9) == 0)
            shoot = (np.mod(xx, 3) == 0) & (np.mod(yy, 2) == 0)
            c = np.where(cell, ci('leaf2'), np.where(shoot, ci('leaf4'), ci('teal3')))
        else:                       # cabbage rows: dots
            dots = (np.mod(xx, 3) == 0) & (np.mod(yy, 3) == 0)
            c = np.where(dots, ci('jade4'), ci('wood3'))
        G[m] = c[m]
        # hedgerow round the field: one darker ring on the outside
        ring = dilate(m, 1) & ~m & land & ~fmask
        G[ring] = ci('leaf1')
    M['fields'] = fmask
    # roads and paths: packed earth, a darker rut on the shade side
    road = M['road']
    G[road] = ci('paper3')
    G[road & (M['road_kind'] == 2)] = ci('paper2')
    redge = dilate(road, 1) & ~road & land & ~fmask
    G[redge] = stepi(G[redge], -1)
    # beaches: sand that widens on the bay, wet sand at the water
    sd = M['sea_d']
    beach_w = 3.5 + 2.5 * (noise((H, W), 10, 31) + 1) + 3 * ((xx > 420) & (xx < 700))
    beach = land & (sd <= beach_w) & ~M['cliff'] & ~M['ash']
    G[beach] = ci('paper4')
    G[beach & (sd <= 1.5)] = ci('paper2')
    G[beach & (sd > 1.5) & (sd <= 2.5)] = ci('paper3')
    dune = beach & (sd > beach_w - 1.2)
    G[dune] = ci('paper3')
    M['beach'] = beach
    # river banks: a soft sandy rim, mud on the shade side
    wd = M['water_d']
    bank = land & (wd <= 1.2) & ~M['sea_d'].__le__(2)
    G[bank] = np.where(M['gx'][bank] >= 0, ci('wood3'), ci('paper3'))
    # water bodies
    cd = M['coast_d']
    sea = M['sea']
    xx, yy = M['xx'], M['yy']
    band = cd + 5.0 * noise((H, W), 13, 41) + 2.0 * noise((H, W), 4, 42)
    seac = np.where(band < 4, ci('teal3'), np.where(band < 11, ci('teal2'), np.where(band < 26, ci('water2'),
                                                                                     np.where(band < 52, ci('water1'),
                                                                                              ci('water0')))))
    seac = despeckle_idx(np.where(sea, seac, -1).astype(np.int16), passes=2)
    G[sea] = seac[sea]
    M['sea_band'] = band
    riv = (M['river'] | M['eel'] | M['stream']) & ~sea
    rcore = riv
    G[rcore] = ci('water1')
    # the river is darker and deeper in the middle, lighter over its shallow edges
    inner = riv & (np.minimum(M['gr_d'], M['eel_d']) < np.where(M['river'], M['gr_w'] * 0.22, 0.8))
    G[inner] = ci('water0')
    shallow = riv & edge_of(riv) & ~dilate(sea, 1)
    G[shallow] = ci('water2')
    # the river mouth: muddy shallows fanning into the sea, sand spits either side
    mouth = sea & (np.hypot(xx - 240, (yy - 640) * 1.4) < 26)
    plume = mouth & (noise((H, W), 4, 43) > -0.3 + np.hypot(xx - 240, (yy - 640) * 1.4) / 30)
    G[plume] = ci('teal2')
    lake = M['lake']
    lk = ndi.distance_transform_edt(lake)
    G[lake] = np.where(lk < 2, ci('teal3'), np.where(lk < 6, ci('teal2'), ci('teal1')))[lake]
    return G


# ====================================================================== light and tilt
LIGHT = np.array([-0.72, -0.22, 0.66])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


@njit(cache=True)
def _cast_shadow(h, lx, ly, rise, maxd):
    """March from every point toward the light; True where the terrain hides the sun."""
    hh, ww = h.shape
    out = np.zeros((hh, ww), np.bool_)
    for y in range(hh):
        for x in range(ww):
            h0 = h[y, x]
            d = 1.0
            while d < maxd:
                sx = x + lx * d
                sy = y + ly * d
                if sx < 0 or sy < 0 or sx >= ww - 1 or sy >= hh - 1:
                    break
                th = h[int(sy), int(sx)]
                if th > h0 + rise * d + 0.6:
                    out[y, x] = True
                    break
                d += 1.0
    return out


@njit(cache=True)
def _project(G, h, k, sub):
    """Front-to-back column render of the height field into the tilted view.
    Returns screen palette indices and the world y each screen pixel shows (depth)."""
    hh, ww = h.shape
    S = np.full((hh, ww), -1, np.int16)
    D = np.full((hh, ww), -1.0)
    for x in range(ww):
        ymin = hh
        n = (hh + 40) * sub
        for i in range(n - 1, -1, -1):
            wy = i / sub
            if wy > hh - 1:
                continue
            y0 = int(wy)
            fy = wy - y0
            y1 = min(y0 + 1, hh - 1)
            hv = h[y0, x] * (1 - fy) + h[y1, x] * fy
            sy = wy - k * hv
            top = int(math.floor(sy + 0.5))
            if top < ymin:
                c = G[min(hh - 1, int(wy + 0.5)), x]
                for s in range(max(top, 0), min(ymin, hh)):
                    S[s, x] = c
                    D[s, x] = wy
                ymin = top
                if ymin <= 0:
                    break
    return S, D


def _sample(F, D, xs):
    """Sample a world field at (x, world y = D) with linear interpolation in y."""
    y0 = np.clip(np.floor(D).astype(int), 0, H - 1)
    y1 = np.clip(y0 + 1, 0, H - 1)
    fy = np.clip(D - y0, 0, 1)
    return F[y0, xs] * (1 - fy) + F[y1, xs] * fy


def render_terrain(M, G):
    """Tilt the world into the map view and paint every screen pixel: the ground from the painted
    world image, the mountains, hills and the volcano by material and stepped light, worked out per
    screen pixel (so steep faces never smear). Returns screen indices and the depth buffer."""
    h = M['h'].astype(np.float64)
    S0, D = _project(G, h, K, 4)
    xs = np.broadcast_to(np.arange(W), (H, W))
    yy, xx = M['yy'], M['xx']
    hs = _sample(h, D, xs)
    gx = _sample(M['gx'], D, xs)
    gy = _sample(M['gy'], D, xs)
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    # pixel-art face light: west faces lit, south faces mid, east faces dark
    L = np.array([-0.82, -0.10, 0.56])
    L /= np.linalg.norm(L)
    lam = nrm @ L
    slope = np.hypot(gx, gy)
    mat = M['mat'][np.clip(np.round(D).astype(int), 0, H - 1), xs]
    nz = _sample(noise((H, W), 4, 51), D, xs)
    nz2 = _sample(noise((H, W), 9, 52), D, xs)
    lap = _sample(ndi.laplace(ndi.gaussian_filter(M['h'], 1.0)), D, xs)
    # which peaks are snowy, and how high each pixel sits on its own peak
    peak_top = np.zeros((H, W))
    sharpz = np.zeros((H, W), bool)
    for (x, y, hh, R, style) in PEAKS:
        if style == 'sharp':
            d = np.hypot(xx - x, yy - y)
            sharpz |= d < R
            if hh >= 48:
                peak_top = np.maximum(peak_top, np.where(d < R, hh, 0))
    sharp_s = _sample(sharpz.astype(float), D, xs) > 0.5
    top_s = _sample(peak_top, D, xs)
    mount = (mat == 1) & (hs > 0.8)
    volc = (mat == 2) & (hs > 0.8)
    hill = (mat == 3) & (hs > 0.5)
    rock = mount & sharp_s & ((slope + 0.25 * nz > 0.55) | (hs > 20 + 6 * nz2))
    snowline = top_s * 0.60 + 3.5 * nz - 6 * np.clip(-lap, 0, 1.2) + 4 * np.clip(lap, 0, 1)
    snow = mount & (top_s > 0) & (hs > snowline) & (hs > 26)
    grass = mount & ~rock & ~snow
    out = S0.copy()
    stp = np.zeros((H, W), np.int16)
    stp[lam > 0.12] = 0
    stp[lam > 0.55] = 1
    stp[lam > 0.80] = 2
    stp[lam <= 0.12] = -1
    stp[lam <= -0.12] = -2
    ridge = (lap < -0.45) & (lam > 0.3)
    crease = (lap > 0.45)
    stp = stp + ridge.astype(np.int16) - crease.astype(np.int16)
    base = np.full((H, W), -1, np.int16)
    base[grass] = ci('leaf2')
    base[grass & (hs > 26 + 5 * nz2) & sharp_s] = ci('sage3')
    stp[grass] = np.clip(stp[grass], -2, 1)
    base[rock] = ci('rock3')
    base[rock & (hs < 14 + 4 * nz2)] = ci('rock2')
    base[snow] = ci('snow3')
    vr = _sample(M['volcano_r'], D, xs)
    base[volc] = ci('basalt4')
    base[volc & (vr > VOLCANO['R'] * 0.80) & (nz2 > -0.25)] = ci('ashsoil4')
    m = base >= 0
    out[m] = stepi(base[m], stp[m])
    # old cooled flows: black ropes of basalt down the cone, a lit edge on their west side
    od = _sample(M['old_d'], D, xs)
    vcone = volc & (vr > VOLCANO['crater'] + 2)
    of = vcone & (od < 1.6 + 0.8 * nz)
    out[of] = stepi(ci('basalt2'), np.where(lam[of] > 0.5, 1, 0).astype(np.int16))
    ofe = vcone & (od >= 1.6 + 0.8 * nz) & (od < 2.6 + 0.8 * nz) & (gx < 0.5)
    out[ofe] = stepi(out[ofe], 1)
    # rib creases cut a darker line; scree: short dark dashes with a lit pixel above them
    cr2 = vcone & (lap > 0.22) & ~of
    out[cr2] = stepi(out[cr2], -1)
    # lava: glowing channels with a dark crust, the rock beside them lit red; the crater holds a pool
    ld = _sample(M['lava_d'], D, xs)
    lt = _sample(M['lava_t'], D, xs)
    on_v = volc | ((vr < VOLCANO['R'] * 1.05) & (hs > 0.2))
    lw = 0.9 + 0.9 * lt                       # the flows widen as they run down
    glow_rock = on_v & (ld < lw + 2.2) & (ld >= lw + 1.0) & (lam > 0.0)
    out[glow_rock] = stepi(out[glow_rock], 1)
    crust = on_v & (ld < lw + 1.0) & (ld >= lw)
    out[crust] = ci('basalt1')
    flow = on_v & (ld < lw)
    hot = np.where(lt < 0.55, 5, np.where(lt < 0.8, 4, 3))
    flow_c = np.where(ld < lw * 0.45, hot, hot - 1)
    out[flow] = stepi(ci('glow0'), flow_c[flow].astype(np.int16))
    M['lava_screen'] = (flow & (ld < lw * 0.7), lt)
    cr = VOLCANO['crater']
    inner = on_v & (vr < cr)
    out[inner] = stepi(ci('basalt2'), np.where(lam[inner] > 0.5, 1, -1).astype(np.int16))
    pool = on_v & (vr < cr * 0.42 * (1 + 0.25 * nz))
    out[pool] = ci('glow4')
    crustp = pool & (_sample(noise((H, W), 1.2, 57), D, xs) > 0.35)
    out[crustp] = ci('glow1')
    pys, pxs = np.nonzero(pool)
    rb = random.Random(5)
    M['crater_bubbles'] = [(int(pxs[i]), int(pys[i]), rb.randrange(8))
                           for i in rb.sample(range(len(pxs)), min(10, len(pxs)))] if len(pxs) else []
    out[on_v & (vr < cr * 0.22)] = ci('glow5')
    rim = on_v & (vr >= cr) & (vr < cr + 1.6)
    out[rim] = stepi(ci('basalt4'), np.where(lam[rim] > 0.4, 2, 0).astype(np.int16))
    # hills keep their grass / fields and only take a gentle light
    st2 = np.zeros((H, W), np.int16)
    st2[lam > 0.70] = 1
    st2[lam < 0.30] = -1
    st2[lam < 0.05] = -2
    hm = hill & ~m
    out[hm] = stepi(S0[hm], st2[hm])
    # cast shadows from the terrain onto the ground (a high sun so they stay short)
    lxy = np.hypot(LIGHT[0], LIGHT[1])
    sh = _cast_shadow(M['h'], LIGHT[0] / lxy, LIGHT[1] / lxy, 1.3, 90.0)
    sh = clean_mask(sh, 1)
    shs = sh[np.clip(np.round(D).astype(int), 0, H - 1), xs] & ~m
    out[shs] = stepi(out[shs], -1)
    # silhouettes: where a near ridge hides a far slope, a dark line on the far side of it
    far_above = shifted(D, 1, 0, -1)
    occl = (D - far_above > 4) & (far_above >= 0)
    line = shifted(occl, -1, 0)
    for dx in (1, -1):
        side = shifted(D, 0, dx, -1)
        occ = (D - side > 5) & (side >= 0)
        line |= shifted(occ, 0, -dx)
    out[line] = stepi(out[line], -1)
    M['screen_h'] = hs
    M['snow_s'], M['rock_s'] = snow, rock
    return out, D


# ====================================================================== sprites (index arrays, -1 clear)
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


def sp_crown(r, ramp, seed, trunk='wood', squash=1.0, lobes=True, base_i=3):
    """A broadleaf tree from above-and-front: a lumpy round crown lit from the upper left, a trunk
    showing under it. Returns (sprite, anchor x, anchor y) with the anchor at the trunk foot."""
    rnd = random.Random(seed)
    th = 1 if r < 3 else 2
    w = int(2 * r + 5)
    hgt = int(2 * r * squash + th + 5)
    s = _new(w, hgt)
    cx, cy = w / 2, r * squash + 2
    yy, xx = np.mgrid[0:hgt, 0:w]
    px, py = xx + 0.5 - cx, (yy + 0.5 - cy) / squash
    ang = np.arctan2(py, px)
    n = rnd.choice((3, 4, 5))
    lob = 1 + (0.13 * np.sin(n * ang + rnd.uniform(0, 6)) if lobes else 0)
    d = np.hypot(px, py) / (r * lob)
    inside = d <= 1.0
    nx, ny = px / (r * 1.0), py / (r * 1.0)
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    l = -0.62 * nx - 0.55 * ny + 0.56 * nz
    b = ci(f'{ramp}{base_i}')
    t = np.zeros(s.shape, np.int16)
    t[l > 0.62] = 1
    t[l < 0.30] = -1
    t[l < 0.02] = -2
    # a few leaf clumps: a darker notch under each one on the lit side reads as separate masses
    for _ in range(max(1, int(r) - 1)):
        a0 = rnd.uniform(-2.6, 0.2)
        rr0 = rnd.uniform(0.2, 0.55) * r
        qx, qy = cx + math.cos(a0) * rr0, cy + math.sin(a0) * rr0 * squash
        m = (np.abs(yy + 0.5 - (qy + 1.2)) < 0.6) & (np.abs(xx + 0.5 - qx) < max(1.0, r * 0.35))
        t[m & inside & (t >= 0)] -= 1
    if r >= 3:
        hx, hy = int(cx - r * 0.35), int(cy - r * 0.45 * squash)
        if 0 <= hy < hgt and 0 <= hx < w and inside[hy, hx]:
            t[hy, hx] = 2
    s[inside] = stepi(b, t[inside])
    # trunk
    ty0 = int(cy + r * squash * 0.75)
    tx = int(cx - 0.5)
    for yy_ in range(ty0, min(hgt - 1, ty0 + th + 1)):
        if s[yy_, tx] < 0:
            s[yy_, tx] = ci(f'{trunk}2')
        if th > 1 and s[yy_, tx + 1] < 0:
            s[yy_, tx + 1] = ci(f'{trunk}1')
    s = outline_idx(s)
    ys, xs_ = np.nonzero(s >= 0)
    return s, tx, int(ys.max())


def sp_conifer(hgt, w, ramp='jade', seed=0, snowy=False, base_i=2):
    """A fir in three-quarter view: stacked tiers, lit on the left, dark on the right."""
    rnd = random.Random(seed)
    W_ = w + 4
    s = _new(W_, hgt + 4)
    cx = W_ // 2
    tiers = max(2, hgt // 3)
    b = ci(f'{ramp}{base_i}')
    for y in range(hgt):
        f = y / max(1, hgt - 1)
        tier_f = (y * tiers / hgt) % 1.0
        half = (0.5 + f * (w / 2 - 0.5)) * (0.72 + 0.28 * tier_f)
        half = max(0.5, half)
        for x in range(W_):
            dx = x + 0.5 - (cx + 0.5)
            if abs(dx) <= half:
                if dx < -half * 0.25:
                    t = 1
                elif dx > half * 0.35:
                    t = -1
                else:
                    t = 0
                if tier_f > 0.82:
                    t -= 1
                s[y + 1, x] = stepi(b, t)
                if snowy and tier_f < 0.25 and dx < 0:
                    s[y + 1, x] = ci('snow4')
    s[hgt + 1, cx] = ci('wood1')
    s = outline_idx(s)
    ys, xs_ = np.nonzero(s >= 0)
    return s, cx, int(ys.max())


def sp_poplar(hgt, seed=0):
    """A tall narrow poplar / cypress for river banks and avenues."""
    w = 3 if hgt < 9 else 4
    s = _new(w + 4, hgt + 4)
    for y in range(hgt):
        f = y / (hgt - 1)
        half = 0.6 + (w / 2 - 0.4) * math.sin(math.pi * min(1, f * 1.15)) ** 0.7
        for x in range(w + 4):
            dx = x + 0.5 - (w + 4) / 2
            if abs(dx) <= half:
                t = 1 if dx < -0.3 else (-1 if dx > 0.6 else 0)
                if y % 3 == 2:
                    t -= 1
                s[y + 1, x] = stepi(ci('leaf2'), t)
    cx = (w + 4) // 2
    s[hgt + 1, cx] = ci('wood1')
    s = outline_idx(s)
    ys, _ = np.nonzero(s >= 0)
    return s, cx, int(ys.max())


def sp_willow(r, seed=0):
    """A weeping willow: a soft dome with hanging strands, pale yellow-green."""
    s, ax, ay = sp_crown(r, 'leaf', seed, squash=0.9, base_i=4)
    rnd = random.Random(seed)
    h_, w_ = s.shape
    s2 = _new(w_, h_ + 3)
    s2[:h_] = s
    for x in range(1, w_ - 1):
        col = np.nonzero(s2[:, x] >= 0)[0]
        if len(col) == 0 or rnd.random() < 0.35:
            continue
        yb = col.max()
        for k in range(rnd.choice((1, 2, 3))):
            if yb + 1 + k < h_ + 3:
                s2[yb + 1 + k, x] = ci('leaf3') if x < w_ / 2 else ci('leaf2')
    ys, _ = np.nonzero(s2 >= 0)
    return outline_idx(np.where(s2 == stepi(ci('leaf4'), -2), s2, s2)), ax, int(ys.max())


def sp_deadash(hgt, seed=0, spirit=False):
    """A dead ash of the Ashwood: a pale silver trunk two pixels wide (lit left, shaded right) that
    splits into a few bold bare limbs, a small cap of ashen leaves on the limb tips, and on a few
    trees a last violet leaf or a split showing the violet heartwood."""
    rnd = random.Random(seed)
    w = hgt + 4
    s = _new(w, hgt + 3)
    cx = w // 2 - 1
    base = hgt + 1
    trunk = rnd.randint(int(hgt * 0.40), int(hgt * 0.55))
    for y in range(base - trunk, base + 1):
        s[y, cx] = ci('ash5')
        s[y, cx + 1] = ci('ash3')
    s[base, cx - 1] = ci('ash4')
    s[base, cx + 2] = ci('ash2')
    top = base - trunk
    nl = rnd.choice((2, 3, 3))
    tips = []
    for k in range(nl):
        side = (-1 if k == 0 else 1 if k == 1 else rnd.choice((-1, 1)))
        L = rnd.randint(int(hgt * 0.45), int(hgt * 0.65))
        x, y = cx + (0 if side < 0 else 1) + 0.0, float(top)
        dx = side * rnd.uniform(0.45, 0.8)
        for i in range(L):
            y -= 1
            x += dx * (1.0 if i < L * 0.6 else 0.5)
            xi, yi = int(round(x)), int(round(y))
            if 0 <= yi < s.shape[0] and 0 <= xi < w:
                s[yi, xi] = ci('ash5') if side < 0 else ci('ash4')
            if i == int(L * 0.55) and rnd.random() < 0.7:          # a fork
                fx, fy = x, y
                for j in range(rnd.randint(2, 3)):
                    fy -= 1
                    fx -= side * 0.6
                    fxi, fyi = int(round(fx)), int(round(fy))
                    if 0 <= fyi < s.shape[0] and 0 <= fxi < w:
                        s[fyi, fxi] = ci('ash4')
                tips.append((int(round(fx)), int(round(fy))))
        tips.append((int(round(x)), int(round(y))))
    for (x, y) in tips:
        if rnd.random() < 0.75:
            for (dx, dy) in ((0, 0), (-1, 0), (0, -1), (1, 0)):
                xi, yi = x + dx, y + dy
                if 0 <= yi < s.shape[0] and 0 <= xi < w and rnd.random() < 0.85:
                    s[yi, xi] = ci('ashleaf4') if dx <= 0 and dy <= 0 else ci('ashleaf2')
    if spirit:
        if rnd.random() < 0.5:
            x, y = tips[rnd.randrange(len(tips))]
            if 0 <= y < s.shape[0] and 0 <= x < w:
                s[y, x] = ci('spirit4')
                if y + 1 < s.shape[0]:
                    s[y + 1, x] = ci('spirit2')
        else:
            for y in range(base - trunk + 1, base - 1):
                s[y, cx + 1] = ci('spirit2') if y % 2 else ci('spirit3')
    s = np.pad(s, 1, constant_values=-1)
    s = outline_idx(s, steps=3, lit_steps=2)
    ys, _ = np.nonzero(s >= 0)
    return s, cx + 1, int(ys.max())


def sp_mist(w, h, seed=0):
    """A long low wisp of mist between the trunks: a pale solid core that tapers at both ends, its
    upper and lower hems a half-tone checker so the trees show through."""
    rnd = random.Random(seed)
    s = _new(w, h)
    ph1, ph2 = rnd.uniform(0, 6), rnd.uniform(0, 6)
    for x in range(w):
        u = 2 * (x + 0.5) / w - 1
        t = (h - 1) * (1 - u * u) ** 0.7 * (0.8 + 0.2 * math.sin(x * 0.45 + ph1))
        c = (h - 1) / 2 + 0.6 * math.sin(x * 0.18 + ph2)
        for y in range(h):
            d = abs(y + 0.5 - c)
            if d < t / 2 - 0.5:
                s[y, x] = ci('mist4') if y + 0.5 < c else ci('mist3')
            elif d < t / 2 + 0.8 and (x + y) % 2 == 0:
                s[y, x] = ci('mist3') if y + 0.5 < c else ci('mist2')
    return s


def sp_boulder(r, seed=0):
    """A rock lying in the grass: lit cap, shaded flank."""
    rnd = random.Random(seed)
    w, hh = 2 * r + 3, r + 4
    s = _new(w, hh)
    for y in range(hh):
        for x in range(w):
            dx = (x + 0.5 - w / 2) / (r + 0.3)
            dy = (y + 0.5 - (hh - 2) / 1.0) / (r * 0.8 + 0.4)
            if dx * dx + dy * dy <= 1 and y < hh - 1:
                t = 1 if (dx < -0.1 and dy < 0.1) else (-1 if dx > 0.3 or dy > 0.5 else 0)
                s[y, x] = stepi(ci('rock3'), t)
    s = outline_idx(s)
    ys, _ = np.nonzero(s >= 0)
    return s, w // 2, int(ys.max())


def sp_shrub(r, ramp='leaf', seed=0, base_i=3):
    s, ax, ay = sp_crown(r, ramp, seed, squash=0.75, base_i=base_i)
    # no trunk: drop the lowest trunk rows
    return s, ax, ay - 1


class Painter:
    """Draws sprites into the screen image back to front, hidden where the terrain is in front."""

    def __init__(self, S, D, M):
        self.S, self.D, self.M = S, D, M
        self.items = []          # (depth, order, kind, payload)
        self.shadow = np.zeros((H, W), np.int8)
        self.occupied = np.zeros((H, W), bool)   # world footprint already taken by something

    def screen_pos(self, x, y):
        hh = self.M['h'][int(np.clip(y, 0, H - 1)), int(np.clip(x, 0, W - 1))]
        return x, y - K * hh

    def add(self, spr, ax, ay, x, y, depth=None, shadow=None, lift=0.0, z=0):
        sx, sy = self.screen_pos(x, y)
        self.items.append((y if depth is None else depth, z, len(self.items), spr, ax, ay, sx,
                           sy - lift))
        if shadow is not None:
            rx, ry, ox, oy, st = shadow
            self.add_shadow(sx + ox, sy + oy, rx, ry, st)

    def add_shadow(self, cx, cy, rx, ry, st=1):
        x0, x1 = int(cx - rx - 1), int(cx + rx + 2)
        y0, y1 = int(cy - ry - 1), int(cy + ry + 2)
        x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x0c >= x1c or y0c >= y1c:
            return
        yy, xx = np.mgrid[y0c:y1c, x0c:x1c]
        m = ((xx + 0.5 - cx) / max(rx, 0.5)) ** 2 + ((yy + 0.5 - cy) / max(ry, 0.5)) ** 2 <= 1
        sub = self.shadow[y0c:y1c, x0c:x1c]
        sub[m] = np.maximum(sub[m], st)

    def add_shadow_mask(self, m, st=1):
        self.shadow[m] = np.maximum(self.shadow[m], st)

    def flush_shadows(self, protect=None):
        m = self.shadow > 0
        if protect is not None:
            m &= ~protect
        self.S[m] = stepi(self.S[m], -self.shadow[m].astype(np.int16))
        self.shadow[:] = 0

    def draw(self):
        self.items.sort(key=lambda t: (t[1], t[0], t[2]))
        S, D = self.S, self.D
        for depth, z, _, spr, ax, ay, sx, sy in self.items:
            x0 = int(round(sx)) - ax
            y0 = int(round(sy)) - ay
            hh, ww = spr.shape
            xs0, ys0 = max(0, x0), max(0, y0)
            xs1, ys1 = min(W, x0 + ww), min(H, y0 + hh)
            if xs0 >= xs1 or ys0 >= ys1:
                continue
            sub = spr[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
            m = sub >= 0
            if z == 0:
                m &= D[ys0:ys1, xs0:xs1] <= depth + 2.5
            S[ys0:ys1, xs0:xs1][m] = sub[m]
        self.items = []


# ====================================================================== trees
_SPR = {}


def tree(kind, size, var):
    key = (kind, size, var)
    if key not in _SPR:
        sd = hash(key) & 0xffff
        if kind == 'oak':
            _SPR[key] = sp_crown(size, 'leaf', sd, base_i=3)
        elif kind == 'oakd':
            _SPR[key] = sp_crown(size, 'leaf', sd, base_i=2)
        elif kind == 'olive':
            _SPR[key] = sp_crown(size, 'sage', sd, base_i=4)
        elif kind == 'birch':
            _SPR[key] = sp_crown(size, 'leaf', sd, trunk='cloud', base_i=4)
        elif kind == 'cherry':
            _SPR[key] = sp_crown(size, 'pink', sd, trunk='bark', base_i=2)
        elif kind == 'maple':
            _SPR[key] = sp_crown(size, 'red', sd, trunk='bark', base_i=3)
        elif kind == 'pine':
            _SPR[key] = sp_conifer(int(size * 2.4), int(size * 1.6) | 1, 'jade', sd)
        elif kind == 'spruce':
            _SPR[key] = sp_conifer(int(size * 2.6), int(size * 1.5) | 1, 'jade', sd, base_i=1)
        elif kind == 'snowpine':
            _SPR[key] = sp_conifer(int(size * 2.4), int(size * 1.6) | 1, 'jade', sd, snowy=True, base_i=1)
        elif kind == 'poplar':
            _SPR[key] = sp_poplar(int(size), sd)
        elif kind == 'willow':
            _SPR[key] = sp_willow(size, sd)
        elif kind == 'deadash':
            _SPR[key] = sp_deadash(int(size), sd, spirit=False)
        elif kind == 'spiritash':
            _SPR[key] = sp_deadash(int(size), sd, spirit=True)
        elif kind == 'shrub':
            _SPR[key] = sp_shrub(size, 'leaf', sd, base_i=3)
        elif kind == 'sageshrub':
            _SPR[key] = sp_shrub(size, 'sage', sd, base_i=3)
        elif kind == 'boulder':
            _SPR[key] = sp_boulder(size, sd)
    return _SPR[key]


def put_tree(P, kind, size, x, y, rnd):
    spr, ax, ay = tree(kind, size, rnd.randrange(6))
    w = spr.shape[1]
    if kind in ('pine', 'spruce', 'snowpine', 'poplar'):
        sh = (w * 0.42, 1.4, w * 0.5, 0.0, 1)
    elif kind == 'boulder':
        sh = (size, 0.8, size * 0.7, 0.0, 1)
    elif kind in ('deadash', 'spiritash'):
        sh = (w * 0.35, 1.0, w * 0.35, 0.0, 1)
    else:
        sh = (size * 1.0 + 0.6, size * 0.55 + 0.6, size * 0.85, 0.2, 1)
    P.add(spr, ax, ay, x, y, shadow=sh)
    P.occupied[int(np.clip(y, 0, H - 1)), int(np.clip(x, 0, W - 1))] = True


def site_mask(M):
    """Places that keep their ground clear: the landmarks and their yards."""
    yy, xx = M['yy'], M['xx']
    m = np.zeros((H, W), bool)
    for (x, y), r in ((TEAHOUSE, 16), (MILL, 9), (WINDMILL, 9), (SHELTER, 16), (CAVE, 14), (FARM, 14),
                      (STONES, 9), (SHRINE, 5),
                      (LIGHTHOUSE, 10), (TUNNEL, 8), (STATION, 14), (CAMP, 18), (LOGGING, 6)):
        m |= np.hypot(xx - x, (yy - y) * 1.2) < r
    return m


def plant_trees(M, P):
    yy, xx = M['yy'], M['xx']
    h, mat = M['h'], M['mat']
    rnd = random.Random(7)
    sites = site_mask(M)
    M['sites'] = sites
    forbid = (M['water'] | dilate(M['road'], 1) | M['fields'] | dilate(M['city'], 3) | M['beach']
              | (M['rail_d'] < 10) | sites | dilate(M['water'], 1) | M['cliff'])
    forbid |= M['volcano_r'] < VOLCANO['R'] * 0.86
    M['forbid'] = forbid
    n1 = noise((H, W), 16, 61)
    n2 = noise((H, W), 6, 62)
    species = noise((H, W), 22, 63)
    used = np.zeros((H, W), bool)

    def zone(mask, r, chooser, seed):
        pts = poisson(mask & ~forbid & ~used, r, seed)
        for (x, y) in pts:
            k = chooser(int(x), int(y))
            if k is None:
                continue
            kind, size = k
            put_tree(P, kind, size, x, y, rnd)
        zm = dilate(mask & ~forbid, 1)
        used[zm] = True

    # 1. the north woods above Ketropolis (the sketch's trees), oaks with stands of pine
    north = poly_mask([(676, 196), (720, 150), (800, 136), (880, 116), (930, 118), (1000, 140),
                       (1056, 150), (1060, 306), (1010, 318), (960, 304), (900, 296), (840, 300),
                       (776, 290), (708, 288), (668, 262)])
    north &= (n1 + 0.4 * n2 > -0.55)
    clear = np.hypot(xx - 1000, yy - 290) < 26          # the edge the city is felling
    north &= ~clear
    M['felled'] = clear & ~forbid

    def ch_north(x, y):
        if species[y, x] > 0.25:
            return ('pine', rnd.choice((3, 3.5, 4)))
        if species[y, x] < -0.45:
            return ('oakd', rnd.choice((3, 3.5, 4)))
        return ('oak', rnd.choice((3, 3.5, 4, 4.5)))
    zone(north, 5.2, ch_north, 101)

    # 2. conifers on the lower slopes of the northern ranges and round their feet
    mtn = (mat == 1) & (h > 0.5)
    sharpz = np.zeros((H, W), bool)
    for (x, y, hh, R, style) in PEAKS:
        if style == 'sharp':
            sharpz |= np.hypot(xx - x, yy - y) < R
    foot = dilate(mtn & sharpz, 10) & (h < 18) & ~(mtn & (M['slope'] > 0.9))
    foot &= (n1 + 0.5 * n2 > -0.35)

    def ch_foot(x, y):
        if h[y, x] > 12:
            return ('snowpine' if rnd.random() < 0.15 else 'spruce', rnd.choice((3, 3.5)))
        return ('pine' if species[y, x] > -0.3 else 'spruce', rnd.choice((3, 3.5, 4)))
    zone(foot & (yy < 210), 5.0, ch_foot, 102)

    # 3. the round ridge: wooded flanks, open grassy tops
    ridge = (mat == 1) & ~sharpz & (h > 0.5) & (yy > 180) & ((h < 30) | (n2 > -0.1))
    ridge |= dilate((mat == 1) & ~sharpz & (h > 0.5), 6) & (h < 1) & (yy > 180) & (yy < 360)
    ridge &= (n1 + 0.5 * n2 > -0.4)

    def ch_ridge(x, y):
        if species[y, x] > 0.0 or h[y, x] > 20:
            return ('pine', rnd.choice((3, 3.5, 4)))
        return ('oak', rnd.choice((3, 3.5, 4)))
    zone(ridge, 5.4, ch_ridge, 103)

    # 4. the west woods (under the fog) and coastal pines in the far south-west
    west = poly_mask([(-4, 352), (60, 360), (100, 380), (112, 430), (96, 470), (104, 540),
                      (80, 590), (-4, 590)]) & (n1 + 0.5 * n2 > -0.25)
    zone(west, 5.0, lambda x, y: ('oak', rnd.choice((3, 3.5, 4))) if species[y, x] < 0.3
         else ('pine', 3.5), 104)
    swc = poly_mask([(-4, 588), (90, 600), (150, 616), (120, 640), (-4, 640)]) & (n2 > -0.4)
    zone(swc, 6.0, lambda x, y: ('pine', rnd.choice((3, 3.5))), 105)

    # 5. the Ashwood: dead silver ash standing apart, low mist lying between the trunks
    ashz = M['ash'] & ~(np.hypot(xx - CAMP[0], (yy - CAMP[1]) * 1.2) < 22) & (h < 6)
    ashz &= ~((yy > 646) & (M['sea_d'] < 6))

    def ch_ash(x, y):
        if rnd.random() < 0.12:
            return ('spiritash', rnd.choice((11, 12, 13)))
        if rnd.random() < 0.06:
            return ('sageshrub', 2.5)
        return ('deadash', rnd.choice((10, 11, 12, 13, 14)))
    zone(ashz, 9.5, ch_ash, 106)
    for i, (x, y) in enumerate(poisson(M['ash'] & (yy > 110) & (yy < 640), 20, 113)):
        mw, mh = rnd.randint(24, 46), rnd.randint(5, 8)
        P.add(sp_mist(mw, mh, i), mw // 2, mh - 1, x, y + 2, depth=y + 2)
    # the forest edge thins out into the iron road strip
    ashedge = (xx > 1150) & ~M['ash'] & (n2 > 0.1) & (yy > 150)
    zone(ashedge, 11.0, lambda x, y: ('deadash', rnd.choice((9, 10))), 107)

    # 6. river banks: poplars and willows in a loose line, never on roads or in the city
    for key, line, wfun, every in (('gr', GREAT_RIVER, lambda t: interp_w(GR_WIDTH, t), 15),
                                   ('eel', EEL_RIVER, lambda t: interp_w(EEL_WIDTH, t), 13)):
        pts, ts = resample(catmull(line, per=20), every)
        for i, ((x, y), t) in enumerate(zip(pts, ts)):
            if i + 1 >= len(pts):
                break
            dx, dy = pts[i + 1] - pts[i]
            ln = math.hypot(dx, dy) + 1e-9
            nx, ny = -dy / ln, dx / ln
            side = 1 if (i % 2) else -1
            off = wfun(t) / 2 + 3 + rnd.uniform(0, 2)
            tx, ty = x + nx * off * side, y + ny * off * side
            ix, iy = int(tx), int(ty)
            if not (0 <= ix < W and 0 <= iy < H) or forbid[iy, ix] or used[iy, ix] or rnd.random() < 0.25:
                continue
            if M['h'][iy, ix] > 6:
                continue
            kind = rnd.choice(('poplar', 'willow', 'oak')) if key == 'gr' else rnd.choice(('willow', 'oak', 'shrub'))
            size = {'poplar': rnd.choice((8, 9, 10)), 'willow': 3.5, 'oak': 3, 'shrub': 2}[kind]
            put_tree(P, kind, size, tx, ty, rnd)

    # 7. groves on the open meadows: a few trees together, never one lone dot
    open_m = M['land'] & ~forbid & ~used & (h < 1.5) & ~M['ash'] & (yy > 160)
    centres = poisson(open_m & (n1 > -0.2), 34, 108)
    for (cx, cy) in centres:
        if rnd.random() < 0.35:
            continue
        kind = rnd.choice(('oak', 'oak', 'oakd', 'pine', 'olive', 'birch'))
        for _ in range(rnd.randint(3, 7)):
            x, y = cx + rnd.gauss(0, 5), cy + rnd.gauss(0, 3.5)
            ix, iy = int(x), int(y)
            if 0 <= ix < W and 0 <= iy < H and open_m[iy, ix] and not P.occupied[max(0, iy - 2):iy + 3, max(0, ix - 2):ix + 3].any():
                put_tree(P, kind, rnd.choice((2.5, 3, 3.5)), x, y, rnd)
        used[int(cy) - 8:int(cy) + 8, int(cx) - 10:int(cx) + 10] = True

    # 8. hedgerow trees along the field edges
    hedge = dilate(M['fields'], 1) & ~M['fields'] & ~forbid
    for (x, y) in poisson(hedge, 11, 109):
        if rnd.random() < 0.55:
            put_tree(P, rnd.choice(('oak', 'shrub', 'poplar')), rnd.choice((2.5, 3)) if rnd.random() < 0.7 else 7,
                     x, y, rnd)

    # 9. the volcano's lower skirt: a few burnt snags and hardy pines
    skirt = (M['volcano_r'] > VOLCANO['R'] * 0.86) & (M['volcano_r'] < VOLCANO['R'] * 1.08) & (n2 > 0.2)
    zone(skirt, 9.0, lambda x, y: ('boulder', rnd.choice((2, 3))) if rnd.random() < 0.6 else ('pine', 3), 110)

    # 10. the iron road strip: scattered pines
    strip = (xx > 1062) & (xx < 1170) & (yy > 140) & (yy < 640) & (n1 > 0.1) & ~M['ash']
    zone(strip, 10.0, lambda x, y: ('pine', rnd.choice((3, 3.5))), 111)
    # stumps where the city has been felling the north woods and the Ashwood's edge
    stumps = (M['felled'] | (np.hypot(xx - LOGGING[0], yy - LOGGING[1]) < 22)) & ~forbid
    for (x, y) in poisson(stumps, 7, 112):
        P.add(STUMP, 1, 2, x, y, shadow=(1.5, 0.8, 1.2, 0, 1))
    M['stumps'] = stumps
    return used


STUMP = np.array([[-1, -1, -1, -1], [-1, 0, 0, -1], [-1, 0, 0, -1], [-1, -1, -1, -1]], np.int16)
STUMP[1, 1], STUMP[1, 2] = ci('hinoki2'), ci('hinoki1')
STUMP[2, 1], STUMP[2, 2] = ci('wood2'), ci('wood1')


# ====================================================================== ground marks (world space)
def mark(G, x, y, rows, legend, ok=None):
    """Tiny hand stamp: legend maps a char to ('s', n) (step the ground n) or ('c', index)."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch not in legend:
                continue
            xx, yy = int(x) + i, int(y) + j
            if not (0 <= xx < W and 0 <= yy < H) or (ok is not None and not ok[yy, xx]):
                continue
            kind, v = legend[ch]
            G[yy, xx] = stepi(G[yy, xx], v) if kind == 's' else v


TUFT_ROWS = [['#.#'], ['.+.', '#.#'], ['#.#.#'], ['+', '#'], ['.#', '#.'], ['#+#'], ['#..#']]
TUFT_LEG = {'#': ('s', -1), '+': ('s', 1)}
WAVE_ROWS = [['+..+', '.++.'], ['+...+', '.+++.'], ['+++'], ['+..+.', '.++..'], ['.++', '+..']]


def ground_marks(M, G):
    """Grass tufts, flower patches, pebbles, river flow lines, bank light, reeds, waves, lilies."""
    yy, xx = M['yy'], M['xx']
    rnd = random.Random(31)
    h = M['h']
    meadow = (M['land'] & ~M['road'] & ~M['fields'] & ~M['beach'] & ~M['city'] & (h < 1.5) & ~M['built']
              & ~dilate(M['water'], 1) & ~M['ash'] & (M['volcano_r'] > VOLCANO['R'] * 0.95))
    n1 = noise((H, W), 18, 71)
    # grass tufts: blue-noise spaced, thicker in some stretches, none in others
    for (x, y) in poisson(meadow, 6.5, 72):
        if n1[int(y), int(x)] < -0.25 and rnd.random() < 0.7:
            continue
        mark(G, x, y, rnd.choice(TUFT_ROWS), TUFT_LEG, meadow)
    # flower patches: a few specks of one colour together, a darker pixel under each
    flowers = meadow & (n1 > 0.25)
    for (cx, cy) in poisson(flowers, 22, 73):
        if rnd.random() < 0.4:
            continue
        col = ci(rnd.choice(FLOWER_COLS))
        for _ in range(rnd.randint(3, 6)):
            x, y = int(cx + rnd.gauss(0, 1.3)), int(cy + rnd.gauss(0, 0.9))
            if 0 <= x < W and 0 <= y < H - 1 and flowers[y, x]:
                G[y, x] = col
                if flowers[y + 1, x] and rnd.random() < 0.6:
                    G[y + 1, x] = stepi(G[y + 1, x], -1)
    # the Ashwood floor: fallen grey leaves and sage tufts; dry grass round the volcano
    ash = M['ash'] & M['land']
    for (x, y) in poisson(ash, 5, 74):
        mark(G, x, y, rnd.choice(TUFT_ROWS), {'#': ('s', -1), '+': ('s', 1)}, ash)
    # beach pebbles and shells
    for (x, y) in poisson(M['beach'], 9, 75):
        if rnd.random() < 0.5:
            put(G, x, y, ci(rnd.choice(('paper2', 'stone3', 'paper4', 'pink4'))))
    # rivers: the shaded bank throws a dark edge on the water, the far side a light shallow
    riv = M['river'] | M['eel'] | M['stream']
    land = M['land']
    from_ul = riv & (shifted(land, 1, 0) | shifted(land, 0, 1))       # land above / left
    from_dr = riv & (shifted(land, -1, 0) | shifted(land, 0, -1)) & ~from_ul
    G[from_ul] = ci('water0')
    G[from_dr] = ci('teal3')
    # flow lines: short light dashes riding the current
    for line, wfun, mask in ((GREAT_RIVER, lambda t: interp_w(GR_WIDTH, t), M['river']),
                             (EEL_RIVER, lambda t: interp_w(EEL_WIDTH, t), M['eel'])):
        pts, ts = resample(catmull(line, per=20), 1.0)
        i = 0
        k = 0
        while i < len(pts) - 6:
            wv = wfun(ts[i])
            dx, dy = pts[min(i + 3, len(pts) - 1)] - pts[i]
            ln = math.hypot(dx, dy) + 1e-9
            nx, ny = -dy / ln, dx / ln
            off = (((k * 7) % 5) / 4 - 0.5) * wv * 0.45
            L = rnd.randint(3, 6)
            for j in range(L):
                x, y = pts[i + j] + np.array([nx, ny]) * off
                if 0 <= int(x) < W and 0 <= int(y) < H and mask[int(y), int(x)] and not from_ul[int(y), int(x)]:
                    G[int(y), int(x)] = ci('water2')
            i += rnd.randint(8, 14)
            k += 1
    # reeds on the banks: little clumps of upright blades with a brown head
    bank = (land & dilate(riv | M['lake'], 1) & ~riv & ~M['lake'] & ~M['road'] & ~M['city'] & ~M['sea']
            & ~M['built'])
    for (x, y) in poisson(bank, 7, 76):
        if rnd.random() < 0.45:
            continue
        for k in range(rnd.randint(2, 4)):
            bx, by = int(x) + k - 1, int(y)
            hgt = rnd.choice((2, 2, 3))
            for j in range(hgt):
                if 0 <= bx < W and 0 <= by - j < H:
                    G[by - j, bx] = ci('leaf4') if j == hgt - 1 else ci('leaf2')
            if rnd.random() < 0.4 and 0 <= by - hgt < H and 0 <= bx < W:
                G[by - hgt, bx] = ci('wood3')
    # lily pads and a few flowers on the tea house lake
    lake = M['lake'] & erode(M['lake'], 2)
    for (x, y) in poisson(lake & (xx < LAKE[0] + 10), 6, 77):
        if rnd.random() < 0.5:
            continue
        mark(G, x, y, ['.##', '###', '##.'][:rnd.choice((2, 3))], {'#': ('c', ci('jade3'))}, lake)
        put(G, x + 1, y, ci('jade4'))
        if rnd.random() < 0.5:
            put(G, x + 2, y + 1, ci('pink3'))
    # waves on the open sea: little light swells, spaced out, sparser near the shore
    sea = M['sea'] & (M['coast_d'] > 7)
    band = M['sea_band']
    for (x, y) in poisson(sea, 11, 78):
        if band[int(y), int(x)] < 14 and rnd.random() < 0.6:
            continue
        mark(G, x, y, rnd.choice(WAVE_ROWS), {'+': ('s', 1)}, sea)
    # foam: a broken white line just off the beach, with wet sand behind it
    cd = M['coast_d']
    fo = M['sea'] & (cd <= 1.5) & (noise((H, W), 3, 79) > -0.35) & ~M['cliff']
    G[fo] = ci('cloud3')
    fo2 = M['sea'] & (cd > 1.5) & (cd <= 2.5) & (noise((H, W), 2, 80) > 0.45)
    G[fo2] = ci('cloud2')
    return G


# ====================================================================== hand-drawn landmark sprites
LEG = {
    'k': 'ink0', 'K': 'ink1',
    'Q': 'stone4', 'R': 'stone3', 'r': 'stone2', 'q': 'stone1', 'x': 'stone0',
    'm': 'leaf3', 'M': 'leaf4',
    'C': 'stone3', 'c': 'stone2',
    'j': 'jade3', 'J': 'jade4',
    'P': 'wood2', 'p': 'wood1', 'F': 'wood4', 'f': 'wood3', 'b': 'wood5', 'B': 'wood6',
    'W': 'red3', 'w': 'red2', 'v': 'red1', 'X': 'red4',
    'o': 'gold4', 'g': 'gold3', 'G': 'gold4', 'y': 'gold2',
    'n': 'indigo3', 'N': 'indigo2',
    'e': 'paper4', 'E': 'paper3', 'u': 'paper2', 'U': 'paper1', 'Z': 'cloud3',
    'h': 'hinoki3', 'H': 'hinoki4', 'i': 'hinoki2', 'I': 'hinoki5',
    'a': 'ash5', 'A': 'ash6', 's': 'ash3', 'S': 'ash2', 'd': 'ash1',
    'l': 'lamp3', 'L': 'lamp4', 't': 'lamp2',
    'z': 'spirit3',
    'T': 'teal3', 'O': 'teal2',
    '1': 'rock1', '2': 'rock2', '3': 'rock3', '4': 'rock4', '5': 'rock5',
    '0': 'char0', '9': 'char1',
    '6': 'copper3', '7': 'copper2', '8': 'copper4',
}


def art(rows, legend=None, outline=False):
    leg = dict(LEG)
    if legend:
        leg.update(legend)
    w = max(len(r) for r in rows)
    for r in rows:
        assert len(r) == w, (len(r), w, r)
    s = _new(w, len(rows))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in leg and leg[ch] is not None:
                s[y, x] = ci(leg[ch])
    if outline:
        s = outline_idx(np.pad(s, 1, constant_values=-1))
    return s


TEAHOUSE_ART = [
    "....kkk....................",
    "...kQcck...................",
    "...kCcck...................",
    "...kCcck..kkkkkkkkkkkkkk...",
    "..kkCcckkjJJJJJJjjjjjjjjk..",
    ".kQQRRRRRRRRRRRRRRRRRrrrqk.",
    ".kQRRRRmRRRRRRRRRRRRrrrqqk.",
    "kQRRRmmmRRRRRRRRRRRRrrrqqqk",
    "kQRRRRRRRRRRRRRRmmRRrrqqqqk",
    "jkkkkkkkkkkkkkkkkkkkkkkkkkj",
    ".kPWooWWPnNNnPgGgGgGPwwvPk.",
    ".kPWooWWPnZNnPGgGgGgPwwvPk.",
    ".kPWWWWWPNnnNPPPPPPPPwwvPk.",
    ".kFFFFFFFFFFFFFFFFFFFFFFFk.",
    ".kfffffffffffffffffffffffk.",
    "..kkkkkkkkkkkkkkkkkkkkkkk..",
]

def sp_teahouse():
    """The old tea house: a dark tiled hip roof with a jade ridge and upturned eaves, moss on the
    tiles, a stone chimney, red lacquered walls between dark posts, a round window, the indigo noren
    at the door, the long lattice window glowing, a paper lantern, and the engawa along the front."""
    w, h = 39, 25
    s = _new(w, h)
    C = ci
    top, eave = 5, 13
    for y in range(top, eave + 1):
        f = (y - top) / (eave - top)
        xl, xr = round(12 - 10 * f), round(26 + 10 * f)
        hip = round(1 + 5 * f)
        for x in range(xl, xr + 1):
            if x < xl + hip:
                c = C('stone4') if x - xl < 1 + f * 2 else C('stone3')
            elif x > xr - hip:
                c = C('stone1') if xr - x < 1 + f * 2 else C('stone2')
            else:
                c = C('stone3') if (y - top) % 2 == 0 else C('stone2')
                if (y - top) % 2 == 1 and (x + y) % 4 == 0:
                    c = C('stone1')
            s[y, x] = c
    for x in range(11, 28):                                   # the ridge with its jade cap
        s[top - 1, x] = C('jade4') if x < 19 else C('jade3')
        s[top - 2, x] = C('jade2') if x in (11, 27) else -1
    s[top - 2, 11], s[top - 2, 27] = C('jade4'), C('jade3')
    s[top - 3, 11], s[top - 3, 27] = C('jade3'), C('jade2')
    for x in range(1, w - 1):                                  # the eave line, tips turned up
        s[eave + 1, x] = C('ink1')
    s[eave, 0], s[eave - 1, 0] = C('jade4'), C('jade3')
    s[eave, w - 1], s[eave - 1, w - 1] = C('jade3'), C('jade2')
    for (mx, my) in ((14, 7), (15, 7), (14, 8), (22, 10), (23, 10), (24, 11), (8, 11), (9, 11), (30, 12)):
        s[my, mx] = C('leaf3') if (mx + my) % 3 else C('leaf4')
    for y in range(0, top + 3):                                # the stone chimney
        s[y, 7] = C('stone4')
        s[y, 8] = C('stone3')
        s[y, 9] = C('stone2')
        if y % 3 == 2:
            s[y, 7:10] = C('stone3'), C('stone2'), C('stone1')
    s[0, 7:10] = C('ink1')
    wy0, wy1 = eave + 2, eave + 8                              # the walls
    for y in range(wy0, wy1 + 1):
        for x in range(3, w - 3):
            c = C('red3') if x < 12 else (C('red2') if x < 30 else C('red1'))
            if y == wy0:
                c = C('red1')
            s[y, x] = c
    for px in (3, 10, 17, 25, 32, w - 4):
        for y in range(wy0, wy1 + 1):
            s[y, px] = C('wood1') if px > 20 else C('wood2')
    for (dx, dy) in ((5, 2), (6, 2), (7, 2), (5, 3), (7, 3), (5, 4), (6, 4), (7, 4)):   # round window
        s[wy0 + dy, dx] = C('wood1')
    s[wy0 + 3, 6] = C('gold4')
    for y in range(wy0 + 1, wy1 + 1):                          # the noren over the door
        for x in range(12, 16):
            s[y, x] = (C('indigo3') if x < 14 else C('indigo2')) if y < wy0 + 5 else C('ink1')
    s[wy0 + 2, 13] = C('cloud3')
    for y in range(wy0 + 2, wy0 + 6):                          # the lattice window, lit from inside
        for x in range(19, 24):
            s[y, x] = C('gold4') if (x + y) % 2 else C('gold3')
            if x == 21 or y == wy0 + 3:
                s[y, x] = C('wood1')
    for y in range(wy0 + 2, wy0 + 5):
        for x in range(27, 30):
            s[y, x] = C('gold3') if y != wy0 + 3 else C('wood1')
    s[wy0 + 1, 17], s[wy0 + 2, 17] = C('red4'), C('fire4')    # the lantern on the post
    s[wy0 + 3, 17] = C('red2')
    for x in range(2, w - 2):                                  # the engawa and its stone step
        s[wy1 + 1, x] = C('wood4') if x < w - 6 else C('wood3')
        s[wy1 + 2, x] = C('wood2')
    for x in range(12, 17):
        s[wy1 + 3, x] = C('stone3') if x < 15 else C('stone2')
    s = np.pad(s, 1, constant_values=-1)
    s = outline_idx(s)
    ys, _ = np.nonzero(s >= 0)
    return s, w // 2 + 1, int(ys.max())


MILL_ART = [
    "...kkkkkkkk..",
    "..kHHHHhhhik.",
    ".kHHHHHhhhiik",
    "kHHHHHhhhhiik",
    "kkkkkkkkkkkkk",
    ".kbFFPfFfPpk.",
    ".kbFoPfFfPpk.",
    ".kbFFPfnnPpk.",
    ".kkkkkkkkkkk.",
]

WINDMILL_ART = [
    "...kkk...",
    "..kWWwk..",
    ".kWWWwvk.",
    "kkkkkkkkk",
    ".kZeeEuk.",
    ".kZeeEuk.",
    ".kZeoEuk.",
    ".kZeeEuk.",
    "kZZeeEEuk",
    "kZeennEuk",
    "kZeennEuk",
    "kkkkkkkkk",
]

LIGHTHOUSE_ART = [
    "...kk...",
    "..kWwk..",
    ".kGLLtk.",
    ".kLLLtk.",
    "kkkkkkkk",
    ".kZeEuk.",
    ".kWWwvk.",
    ".kZeEuk.",
    ".kZeEuk.",
    ".kWWwvk.",
    ".kZeEuk.",
    "kZZeEEuk",
    "kWWWwwvk",
    "kZZenEuk",
    "kkkkkkkk",
]

HUT_ART = [
    "...kkk...",
    "..kHHik..",
    ".kHHHiik.",
    "kHHHhhiik",
    "kkkkkkkkk",
    ".kRRrXqk.",
    ".kRRrXqk.",
    "..kkkkk..",
]

TENT_ART = [     # an Ashwood tribe hut: grey hide over a frame of poles, warm light at the door
    "...p.p...",
    "...kpk...",
    "..kAask..",
    "..kAassk.",
    ".kAAassSk",
    ".kAAlLsSk",
    "kAAalLtSdk"[:9],
    "kkkkkkkkk",
]

SAWMILL_ART = [
    ".kk.............",
    ".kck............",
    ".kck.kkkkkkkkkk.",
    "kkckkiiiiiiiiiik",
    "kiiiiiiiiiiiiiik",
    "kIIIIIIIIIIhhhhk",
    "kkkkkkkkkkkkkkkk",
    ".kbfPfbfPfbfPpk.",
    ".kbfPfnnnPfbPpk.",
    ".kkkkkkkkkkkkkk.",
]

def sp_cave():
    """The cave: a rock outcrop at the foot of the mountain, faceted and lit from the upper left,
    with a dark arched mouth, a lit rim, teeth of rock hanging from the arch, and the eel river
    spilling out over a lip of white water."""
    w, h = 38, 24
    s = _new(w, h)
    yy, xx = np.mgrid[0:h, 0:w]

    def ell(cx, cy, rx, ry):
        return ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= 1
    m = (ell(19, 14, 17, 11) | ell(9, 17, 9, 7) | ell(30, 16, 8, 8) | ell(15, 8, 8, 6)) & (yy < h - 1)
    nx = (xx + 0.5 - 19) / 17
    ny = (yy + 0.5 - 13) / 12
    face = np.floor((np.arctan2(ny, nx) + np.pi) / (np.pi / 4)).astype(int)
    l = -0.8 * nx - 0.5 * ny + 0.1 * np.where(face % 2 == 0, 1, -1)
    t = np.where(l > 0.45, 2, np.where(l > 0.1, 1, np.where(l > -0.3, 0, -1)))
    t = np.where((yy % 4 == 2) & ((xx + yy // 4 * 3) % 7 < 4), t - 1, t)
    s[m] = stepi(ci('rock3'), t[m].astype(np.int16))
    arch = ell(19, 23, 8.5, 12) & (yy < h - 1)
    rimo = ell(19, 23, 10, 13.5) & ~arch & m
    s[rimo] = np.where(xx[rimo] < 19, ci('rock5'), ci('rock2'))
    s[arch] = ci('char0')
    inner = arch & ~ell(19, 23.5, 7.5, 11)
    s[inner] = ci('char1')
    for (x, y) in ((15, 13), (17, 12), (21, 12), (23, 13), (16, 14), (22, 14)):
        s[y, x] = ci('rock3') if x < 19 else ci('rock2')
    for x in range(12, 27):
        if arch[h - 2, x] or arch[h - 3, x]:
            s[h - 2, x] = ci('water1') if 13 < x < 25 else ci('water0')
            s[h - 3, x] = ci('char0') if s[h - 3, x] == ci('char0') else s[h - 3, x]
    for x in range(14, 25):
        s[h - 2, x] = ci('cloud3') if x % 3 else ci('water2')
    s = np.pad(s, 1, constant_values=-1)
    s = outline_idx(s, steps=3, lit_steps=2)
    ys, _ = np.nonzero(s >= 0)
    return s, 20, int(ys.max())

PORTAL_ART = [
    "...kkkkkkkkkkkkk...",
    ".kk5444443333222kk.",
    "k5443000000000022k1",
    "k5430000000000002k1",
    "k5430000000000002k1",
    "k5430000000000002k1",
    "k5430000000000002k1",
    "k4430000000000002kk",
]

TORII_ART = [
    "kkkkkkk",
    "XXXXXXv",
    ".X...v.",
    ".X...v.",
]

SHRINE_STONE = [".k.", "kRk", "kRk"]


def place_art(P, rows, x, y, legend=None, shadow=True, outline=False, ax=None, z=0, depth=None):
    s = art(rows, legend, outline)
    hh, ww = s.shape
    ax = ww // 2 if ax is None else ax
    sh = (ww * 0.5, max(1.5, ww * 0.18), ww * 0.45, -0.5, 1) if shadow else None
    P.add(s, ax, hh - 1, x, y, shadow=sh, z=z, depth=depth)
    return s


# ====================================================================== buildings (3/4 boxes)
ROOFS = {
    'slate': ('stone', 2), 'blue': ('indigo', 2), 'tile': ('red', 3), 'terra': ('copper', 3),
    'grey': ('stone', 3),
    'green': ('jade', 2), 'thatch': ('hinoki', 3), 'dark': ('stone', 2), 'tar': ('ash', 2),
}
WALLS = {
    'brick': ('red', 2), 'plaster': ('paper', 3), 'white': ('paper', 4), 'stone': ('stone', 3),
    'wood': ('wood', 3), 'ochre': ('hinoki', 3), 'grey': ('ash', 4), 'copper': ('copper', 2),
}


def sp_building(w, d, hgt, roof='slate', wall='brick', style='gable', seed=0, lit=0.5, chimney=0,
                windows='rows'):
    """A building in three-quarter view: the roof (its footprint, w x d) lifted by the wall height,
    the south wall (hgt rows) below it with windows; lit edge on the left, dark on the right.
    Anchor = bottom-left of the wall."""
    rnd = random.Random(seed)
    rr, ri = ROOFS[roof]
    wr, wi = WALLS[wall]
    ch = chimney
    top = ch + 1
    hh = top + d + hgt + 1
    s = _new(w + 2, hh + 1)
    R = lambda k: ci(f'{rr}{max(0, min(len(ALL_RAMPS[rr]) - 1, ri + k))}')
    Wc = lambda k: ci(f'{wr}{max(0, min(len(ALL_RAMPS[wr]) - 1, wi + k))}')
    x0 = 1
    # roof
    for y in range(d):
        for x in range(w):
            if style == 'gable':           # ridge along x: back slope lit, front slope mid
                ridge = d // 2 - 1 if d > 3 else 0
                if y < ridge:
                    c = R(1)
                elif y == ridge:
                    c = R(2)
                else:
                    c = R(0) if (y - ridge) % 2 else R(-0 if x % 3 else -1) if d > 5 else R(0)
            elif style == 'gable_y':       # ridge along y: west half lit, east half dark
                c = R(1) if x < w // 2 else (R(2) if x == w // 2 else R(-1))
            elif style == 'hip':
                if y < d // 2 and x >= y and x < w - y:
                    c = R(1)
                elif x < min(y, d - 1 - y) + 1 and x < w // 2:
                    c = R(2)
                elif w - 1 - x < min(y, d - 1 - y) + 1:
                    c = R(-1)
                else:
                    c = R(0)
            elif style == 'saw':           # sawtooth factory roof
                c = R(1) if (y % 3) == 0 else (R(-1) if (y % 3) == 2 else R(0))
            elif style == 'dome':
                cx_, cy_ = (w - 1) / 2, (d - 1) / 2
                dd = math.hypot((x - cx_) / (w / 2), (y - cy_) / (d / 2))
                if dd > 1.05:
                    continue
                c = R(2) if (x < cx_ - 1 and y < cy_) else (R(-1) if x > cx_ + 1 else R(0))
            else:                          # flat roof with a parapet
                edge = x == 0 or y == 0 or x == w - 1 or y == d - 1
                c = R(1) if edge and (x == 0 or y == 0) else (R(-1) if edge else R(0))
            s[top + y, x0 + x] = c
    # roof details on flat roofs: a vent or water tank
    if style == 'flat' and w >= 5 and d >= 4 and rnd.random() < 0.6:
        tx, ty = x0 + rnd.randint(1, w - 3), top + rnd.randint(1, d - 3)
        s[ty, tx] = R(2)
        s[ty + 1, tx] = R(-2)
    # wall
    wy0 = top + d
    for y in range(hgt):
        for x in range(w):
            c = Wc(0)
            if x == 0:
                c = Wc(1)
            elif x == w - 1:
                c = Wc(-1)
            if y == 0:
                c = Wc(-1) if x < w - 1 else Wc(-2)    # the shadow under the eaves
            s[wy0 + y, x0 + x] = c
    # windows
    if windows and hgt >= 3:
        if windows == 'rows':
            for y in range(2, hgt - 1, 2):
                for x in range(1, w - 1, 2):
                    if rnd.random() < 0.82:
                        s[wy0 + y, x0 + x] = ci('gold4') if rnd.random() < lit * 0.6 else ci('indigo1')
        elif windows == 'strip':
            for x in range(1, w - 1, 2):
                for y in range(2, hgt - 1):
                    if (y + x // 2) % 3 != 0:
                        s[wy0 + y, x0 + x] = ci('gold3') if rnd.random() < lit * 0.5 else ci('indigo1')
        elif windows == 'house':
            if w >= 4:
                s[wy0 + hgt - 2, x0 + w // 2] = ci('wood1')
                s[wy0 + hgt - 3, x0 + w // 2] = ci('wood1') if hgt > 3 else s[wy0 + hgt - 3, x0 + w // 2]
            for x in (1, w - 2):
                if 0 < x < w - 1 and x != w // 2 and hgt > 3:
                    s[wy0 + 1 + (hgt > 4), x0 + x] = ci('gold4') if rnd.random() < lit else ci('indigo1')
    if chimney:
        cx = x0 + (1 if rnd.random() < 0.5 else w - 2)
        cy = top + max(0, d // 2 - 1)
        for y in range(cy - ch, cy + 1):
            s[y, cx] = ci(f'{wr}{wi}') if wall == 'brick' else ci('stone2')
        s[cy - ch, cx] = ci('ink1')
    s = outline_idx(s)
    ys, _ = np.nonzero(s >= 0)
    meta = {'chimney': (cx - 1, cy - ch - 1) if chimney else None}
    return s, 1, int(ys.max()), meta


# ====================================================================== places painted into the ground
def _along(line, spacing=1.0):
    pts, t = resample(catmull(line, per=16), spacing)
    d = np.gradient(pts, axis=0)
    n = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    tang = d / n
    nrm = np.stack([-tang[:, 1], tang[:, 0]], 1)
    return pts, tang, nrm, t


def paint_bridge(M, G, a, b, half=2.5, kind='stone'):
    """A bridge deck from a to b over water: deck, parapets, the south face with arches, a shadow."""
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    tg = (b - a) / L
    nr = np.array([-tg[1], tg[0]])
    yy, xx = M['yy'], M['xx']
    rel = np.stack([xx - a[0], yy - a[1]], -1)
    u = rel @ tg
    v = rel @ nr
    deck = (u >= 0) & (u <= L) & (np.abs(v) <= half)
    par = (u >= 0) & (u <= L) & (np.abs(v) > half) & (np.abs(v) <= half + 1)
    if kind == 'stone':
        G[deck] = np.where(np.mod(np.floor(u[deck]), 3) == 0, ci('stone3'), ci('stone4'))
        G[par] = ci('stone2')
        top = par & ((v * np.sign(nr[1] if nr[1] != 0 else 1)) < 0)
        G[top] = ci('stone4')
    else:
        G[deck] = np.where(np.mod(np.floor(u[deck]), 2) == 0, ci('wood4'), ci('wood3'))
        G[par] = ci('wood2')
    body = deck | par
    face = shifted(body, 1, 0) & ~body
    face2 = shifted(body, 2, 0) & ~body & ~face
    G[face] = ci('stone2') if kind == 'stone' else ci('wood1')
    arches = face2 & M['water'] & (np.mod(np.floor(u), 6) < 3)
    G[face2 & ~arches & M['water']] = ci('stone1') if kind == 'stone' else ci('wood1')
    G[arches] = ci('water0')
    sh = (shifted(body, 3, 1) | shifted(body, 4, 2)) & ~body & ~face & ~face2 & M['water']
    G[sh] = stepi(G[sh], -1)
    M['built'] |= dilate(body, 1)


def paint_places(M, G):
    """Rail bed, bridges, docks, hot springs, clearings and yards, painted flat into the world."""
    yy, xx = M['yy'], M['xx']
    rnd = random.Random(41)
    M['built'] = np.zeros((H, W), bool)
    life = M.setdefault('life', {})
    # --- the iron roads: a double track on a wide ballast bed, a single spur to the station
    for line, tracks, bed in ((RAIL, (-3.5, 3.5), 7.0), (RAIL_SPUR, (0.0,), 3.0)):
        pts, tang, nrm, t = _along(line, 0.5)
        for i, ((x, y), (nx, ny)) in enumerate(zip(pts, nrm)):
            for off in np.arange(-bed, bed + 0.01, 0.5):
                px, py = int(round(x + nx * off)), int(round(y + ny * off))
                if not (0 <= px < W and 0 <= py < H) or M['water'][py, px]:
                    continue
                if abs(off) > bed - 0.6:
                    G[py, px] = ci('stone3') if off * nx < 0 else ci('stone1')
                else:
                    G[py, px] = ci('stone2') if (px * 3 + py) % 5 else ci('stone1')
        for c0 in tracks:
            for i in range(0, len(pts), 4):
                x, y = pts[i]
                nx, ny = nrm[i]
                for off in np.arange(c0 - 2.0, c0 + 2.01, 0.5):
                    px, py = int(round(x + nx * off)), int(round(y + ny * off))
                    if 0 <= px < W and 0 <= py < H:
                        G[py, px] = ci('wood1')
            for i, ((x, y), (nx, ny)) in enumerate(zip(pts, nrm)):
                for off, c in ((c0 - 1.2, 'stone4'), (c0 + 1.2, 'stone3')):
                    px, py = int(round(x + nx * off)), int(round(y + ny * off))
                    if 0 <= px < W and 0 <= py < H:
                        G[py, px] = ci(c)
    M['built'] |= M['rail_d'] < 8
    rl = resample(catmull(RAIL, per=16), 1.0)[0]
    tg = np.gradient(rl, axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
    life['rail'] = rl + np.stack([-tg[:, 1], tg[:, 0]], 1) * 3.5
    # --- bridges where roads and paths cross water
    for pts_, wd, kind in ROADS:
        line, _ = resample(catmull(pts_, per=14), 0.5)
        wet = np.array([M['water'][int(np.clip(y, 0, H - 1)), int(np.clip(x, 0, W - 1))]
                        and not M['sea'][int(np.clip(y, 0, H - 1)), int(np.clip(x, 0, W - 1))]
                        for x, y in line])
        if not wet.any():
            continue
        idx = np.nonzero(wet)[0]
        runs = np.split(idx, np.nonzero(np.diff(idx) > 2)[0] + 1)
        for r_ in runs:
            i0, i1 = max(0, r_[0] - 6), min(len(line) - 1, r_[-1] + 6)
            paint_bridge(M, G, line[i0], line[i1], half=2.0 if kind == 'road' else 1.5,
                         kind='stone' if kind == 'road' else 'wood')
    # --- the tea house: a stepping-stone path to a little jetty on its lake
    for i, (x, y) in enumerate([(208, 452), (209, 449), (207, 446)]):
        G[y, x:x + 2] = ci('stone3')
    jet = (np.abs(xx - 212) <= 1) & (yy >= 438) & (yy <= 446)
    G[jet] = np.where(np.mod(yy[jet], 2) == 0, ci('wood4'), ci('wood3'))
    G[jet & (xx == 213)] = ci('wood2')
    M['built'] |= jet
    # the yard in front of the house: raked gravel
    yard = (np.hypot(xx - TEAHOUSE[0], (yy - TEAHOUSE[1] - 4) * 2.4) < 12) & M['land']
    G[yard] = np.where(np.mod(yy[yard], 2) == 0, ci('paper3'), ci('paper2'))
    M['built'] |= yard
    # --- the volcano's refuge: hot spring pools ringed with stones
    pools = []
    for (px, py, rx, ry) in ((262, 338, 5, 3), (272, 345, 4, 2.6), (252, 347, 3.5, 2.2)):
        m = ((xx - px) / rx) ** 2 + ((yy - py) / ry) ** 2 <= 1
        ring = dilate(m, 1) & ~m
        G[ring] = np.where(xx[ring] < px, ci('stone4'), ci('stone2'))
        G[m] = ci('teal3')
        G[m & (((xx - px + 1) / rx) ** 2 + ((yy - py + 1) / ry) ** 2 <= 0.3)] = ci('cloud2')
        M['built'] |= dilate(m, 2)
        pools.append((px, py))
    life['steam'] = pools
    yard = np.hypot(xx - SHELTER[0], (yy - SHELTER[1]) * 1.5) < 12
    G[yard & ~M['built']] = ci('ashsoil4')
    M['built'] |= yard
    # --- docks of the coastal bay village, a fishing jetty at the tea house beach
    docks = []
    for (x, y0, L, head) in ((742, 650, 22, True), (802, 642, 26, True), (858, 644, 18, False),
                             (196, 606, 10, False), (980, 646, 12, False)):
        deck = (xx >= x - 1) & (xx <= x + 1) & (yy >= y0) & (yy <= y0 + L)
        if head:
            deck |= (xx >= x - 5) & (xx <= x + 5) & (yy >= y0 + L - 2) & (yy <= y0 + L)
        G[deck] = np.where(np.mod(yy[deck], 2) == 0, ci('wood4'), ci('wood3'))
        G[deck & (xx == x + 1)] = ci('wood2')
        posts = shifted(deck, 1, 0) & ~deck & M['sea']
        G[posts] = np.where(np.mod(xx[posts], 3) == 0, ci('wood1'), stepi(G[posts], -1))
        sh = (shifted(deck, 2, 2) | shifted(deck, 1, 2)) & ~deck & M['sea'] & ~posts
        G[sh] = stepi(G[sh], -1)
        M['built'] |= deck
        docks.append((x, y0, L, head))
    life['docks'] = docks
    # --- clearings: the Ashwood camp, the sawmill yard, the station platform, the felled edge
    camp = (np.hypot(xx - CAMP[0], (yy - CAMP[1]) * 1.25) < 17) & M['land']
    G[camp] = ci('ashsoil3')
    G[camp & (np.hypot(xx - CAMP[0], (yy - CAMP[1]) * 1.25) < 4)] = ci('ashsoil2')
    M['built'] |= camp
    saw = (np.hypot(xx - LOGGING[0], (yy - LOGGING[1]) * 1.4) < 12) & M['land']
    G[saw] = np.where(np.mod(xx[saw] + yy[saw], 5) == 0, ci('wood3'), ci('paper2'))
    M['built'] |= saw
    plat = (xx >= STATION[0] - 14) & (xx <= STATION[0] + 30) & (yy >= STATION[1] - 6) & (yy <= STATION[1] - 3)
    G[plat] = ci('stone4')
    G[plat & (yy == STATION[1] - 3)] = ci('stone2')
    M['built'] |= plat
    # the farmstead: a fenced pasture, a trodden yard
    past = poly_mask(PASTURE) & M['land']
    fence = dilate(past, 1) & ~past
    G[fence] = np.where(np.mod(xx[fence] + yy[fence], 3) == 0, ci('wood1'), ci('wood3'))
    G[past] = np.where(np.mod(xx[past] * 5 + yy[past] * 3, 9) == 0, ci('leaf4'), ci('leaf3'))
    farmyard = (np.hypot(xx - FARM[0], (yy - FARM[1]) * 1.6) < 11) & M['land'] & ~past
    G[farmyard] = ci('paper2')
    M['built'] |= fence | past | farmyard
    M['pasture'] = past
    return G


# ====================================================================== Ketropolis
CITY_EW = [(312, 4), (340, 4), (368, 4), (398, 4), (432, 6), (462, 4), (492, 4), (522, 4)]
CITY_NS = [(690, 3), (724, 3), (758, 3), (792, 3), (822, 3), (852, 5), (884, 3), (914, 3), (946, 3),
           (980, 3), (1014, 3)]
PLAZA = (852, 432, 18, 13)
PARK = [(782, 474), (814, 474), (814, 502), (782, 502)]
HALL = (880, 392)
CLOCK = (852, 414)


def plan_city(M, G):
    """Streets, quay, plaza and park painted into the ground; the blocks cut into building lots."""
    yy, xx = M['yy'], M['xx']
    city = M['city']
    streets = np.zeros((H, W), bool)
    for y, w in CITY_EW:
        streets |= (np.abs(yy - y) < w / 2 + 0.01) & city
    for x, w in CITY_NS:
        streets |= (np.abs(xx - x) < w / 2 + 0.01) & city
    # the diagonal old road from the west gate to the plaza, and the quay along the river
    d, _ = line_field([(640, 438), (700, 436), (760, 432), (852, 432)])
    streets |= (d < 2.1) & city
    quay = city & (M['water_d'] < 6)
    edge = city & ~erode(city, 3)
    px0, py0, prx, pry = PLAZA
    plaza = (np.abs(xx - px0) <= prx) & (np.abs(yy - py0) <= pry) & city
    park = poly_mask(PARK) & city
    ed = ndi.distance_transform_edt(city)
    core = city & (ed + 9 * noise((H, W), 10, 55) > 12)
    paved = core & ((np.hypot(xx - PLAZA[0], (yy - PLAZA[1]) * 1.25) < 62) | (xx > 944))
    G[paved] = ci('stone3')
    yards = core & ~paved
    G[yards] = np.where(np.mod(xx[yards] * 7 + yy[yards] * 3, 13) == 0, ci('leaf2'), ci('leaf3'))
    grid = streets.copy()
    streets &= (ed + 6 * noise((H, W), 6, 56) > 3) & dilate(core, 3)
    G[streets | quay] = ci('stone4')
    G[(streets | quay) & (np.mod(xx + 2 * yy, 7) == 0)] = ci('stone3')
    G[plaza] = np.where(np.mod(xx[plaza] // 3 + yy[plaza] // 3, 2) == 0, ci('paper3'), ci('paper4'))
    G[park] = ci('leaf3')
    G[park & (np.mod(xx * 3 + yy * 5, 11) == 0)] = ci('leaf2')
    pond = (((xx - 796) / 6.0) ** 2 + ((yy - 490) / 3.5) ** 2 <= 1) & park
    G[pond] = ci('teal2')
    G[dilate(pond, 1) & ~pond & park] = ci('stone4')
    blocks = city & ~grid & ~quay & ~plaza & ~park & ~edge
    M['city_core'] = core
    lab, n = ndi.label(blocks)
    rnd = random.Random(51)
    lots = []
    for i in range(1, n + 1):
        ys, xs_ = np.nonzero(lab == i)
        if len(xs_) < 24:
            continue
        bx0, bx1, by0, by1 = xs_.min(), xs_.max() + 1, ys.min(), ys.max() + 1
        rows = [(by0, by1)] if by1 - by0 < 14 else [(by0, (by0 + by1) // 2), ((by0 + by1) // 2 + 1, by1)]
        for ry0, ry1 in rows:
            x = bx0
            while x < bx1 - 3:
                near = math.hypot(x - PLAZA[0], (ry0 - PLAZA[1]) * 1.25) < 60
                lw = rnd.randint(9, 15) if near else (rnd.randint(4, 7) if x < 772 else rnd.randint(6, 11))
                if bx1 - (x + lw) < 5:
                    lw = bx1 - x
                lx0, lx1 = x, x + lw
                sub = lab[ry0:ry1, lx0:lx1] == i
                if sub.mean() > 0.85:
                    lots.append((lx0, ry0, lx1 - lx0, ry1 - ry0))
                x += lw + (1 if rnd.random() < 0.25 else 0)
    M['built'] |= city
    M['city_streets'] = streets | quay
    M['city_edge'] = edge
    return {'lots': lots, 'park': park, 'plaza': plaza, 'edge': edge,
            'edge_d': ndi.distance_transform_edt(city)}


def build_city(M, P, plan):
    rnd = random.Random(52)
    life = M.setdefault('life', {})
    smoke, lights = [], []
    nz = noise((H, W), 25, 53)
    cxc, cyc = PLAZA[0], PLAZA[1]
    for (x0, y0, w, d) in plan['lots']:
        cx, cy = x0 + w / 2, y0 + d / 2
        dist = math.hypot(cx - cxc, (cy - cyc) * 1.25)
        if abs(cx - HALL[0]) < 16 and abs(cy - HALL[1]) < 14:
            continue
        if abs(cx - CLOCK[0]) < 6 and abs(cy - CLOCK[1]) < 8:
            continue
        bd = max(3, d - 1)
        # how far out: the outskirts thin into gardens and building plots
        rim = ndi.distance_transform_edt if False else None
        outer = plan['edge_d'][int(cy), int(cx)] + 8 * nz[int(cy), int(cx)]
        if not M['city_core'][int(cy), int(cx)] or (outer < 20 and rnd.random() < 0.45):
            if rnd.random() < 0.5 and M['city_core'][int(cy), int(cx)] is not None and rnd.random() < 0.5:
                hgt = rnd.randint(2, 3)
                spr, ax, ay, meta = sp_building(min(w, 6), max(3, bd - 2), hgt, 'terra', 'white', 'gable',
                                                rnd.randrange(999), windows='house')
                P.add(spr, ax, ay, x0 - 0.5, y0 + d - 0.5, depth=y0 + d)
                P.add_shadow(x0 + min(w, 6) + 1, y0 + d - 2, 1.6, 1.8, 1)
                continue
            if rnd.random() < 0.55:
                put_tree(P, rnd.choice(('oak', 'oak', 'cherry')), 3, cx, y0 + d - 1, rnd)
                if w > 7:
                    put_tree(P, 'shrub', 2, cx + 3, y0 + d - 2, rnd)
            else:
                plot = _new(w + 2, d + 2)
                plot[1:-1, 1:-1] = ci('wood3')
                plot[1:-1:2, 1:-1] = ci('wood2')
                P.add(plot, 1, d, x0 - 0.5, y0 + d - 0.5, depth=y0, z=0)
            continue
        if (cx > 948 and rnd.random() < 0.14) or (772 <= cx <= 948 and dist > 50 and rnd.random() < 0.16):
            if cx > 948:
                yard = _new(w + 2, d + 2)
                yard[1:-1, 1:-1] = ci('paper2')
                for k in range(rnd.randint(2, 4)):
                    xx_, yy_ = rnd.randint(1, w - 1), rnd.randint(1, max(1, d - 2))
                    yard[yy_, xx_] = ci('wood4')
                    yard[yy_ + 1, xx_] = ci('wood2')
                P.add(yard, 1, d, x0 - 0.5, y0 + d - 0.5, depth=y0)
            else:
                for k in range(rnd.randint(1, 2)):
                    put_tree(P, rnd.choice(('oak', 'cherry', 'oak', 'birch')), 3, x0 + 2 + k * 4, y0 + d - 2, rnd)
            continue
        if cx > 948:                                             # industry by the iron road
            if rnd.random() < 0.6:
                hgt = rnd.randint(4, 6)
                spr, ax, ay, meta = sp_building(w, bd, hgt, 'tar', 'brick', 'saw', rnd.randrange(999),
                                                lit=0.25, windows='rows')
            else:
                hgt = rnd.randint(4, 5)
                spr, ax, ay, meta = sp_building(w, bd, hgt, 'dark', 'wood', 'gable', rnd.randrange(999),
                                                lit=0.1)
            if rnd.random() < 0.30:
                sx, sy = x0 + w - 2, y0 + d - 1
                stack_h = rnd.randint(14, 22)
                stk = _new(5, stack_h + 3)
                for yy_ in range(1, stack_h + 2):
                    stk[yy_, 1] = ci('red3')
                    stk[yy_, 2] = ci('red2')
                    stk[yy_, 3] = ci('red1')
                    if yy_ % 5 == 0:
                        stk[yy_, 1:4] = ci('red4'), ci('red3'), ci('red2')
                stk[1, 1:4] = ci('ink1')
                stk = outline_idx(stk)
                P.add(stk, 2, stack_h + 2, sx, sy + 0.5, shadow=(1.2, stack_h * 0.08 + 0.6, 3.0, 0, 1))
                smoke.append((sx, sy - stack_h - 1, 'stack'))
        elif dist < 44 + 10 * nz[int(cy), int(cx)]:             # the centre: towers
            hgt = int(np.clip(40 - dist * 0.5 + rnd.randint(-6, 6), 14, 42))
            bd = max(4, bd - rnd.randint(0, 2))
            spr, ax, ay, meta = sp_building(w, bd, hgt, rnd.choice(('grey', 'grey', 'slate', 'dark', 'green')),
                                            rnd.choice(('stone', 'white', 'plaster')),
                                            rnd.choice(('flat', 'flat', 'hip')), rnd.randrange(999), lit=0.6,
                                            windows='strip' if rnd.random() < 0.5 else 'rows')
        elif cx < 772:                                           # the old town by the river
            hgt = rnd.randint(2, 4)
            spr, ax, ay, meta = sp_building(w, min(7, bd - rnd.randint(0, 2)), hgt,
                                            rnd.choice(('terra', 'terra', 'terra', 'tile')),
                                            rnd.choice(('plaster', 'white')), rnd.choice(('gable', 'gable', 'gable_y')),
                                            rnd.randrange(999), lit=0.5, windows='house',
                                            chimney=2 if rnd.random() < 0.3 else 0)
        else:                                                    # terraces round the centre
            hgt = rnd.randint(4, 8) if dist < 80 else rnd.randint(3, 5)
            bd = max(3, bd - rnd.choice((0, 0, 1, 2, 3)))
            spr, ax, ay, meta = sp_building(w, bd, hgt, rnd.choice(('slate', 'slate', 'dark', 'terra', 'blue')),
                                            rnd.choice(('plaster', 'plaster', 'brick', 'white')),
                                            rnd.choice(('gable', 'gable', 'hip')), rnd.randrange(999),
                                            lit=0.45, windows='rows',
                                            chimney=3 if rnd.random() < 0.3 else 0)
        sb = 0 if cx > 948 else rnd.choice((0, 0, 1, 1, 2))      # a little setback: no rigid rows
        P.add(spr, ax, ay, x0 - 0.5, y0 + d - 0.5 - sb, depth=y0 + d - sb,
              shadow=None)
        P.add_shadow(x0 + w + hgt * 0.22, y0 + d - 1 - sb - hgt * 0.05, hgt * 0.24 + 0.5, d * 0.45 + 0.5, 1)
        if meta.get('chimney'):
            ccx, ccy = meta['chimney']
            smoke.append((x0 - 1 + ccx + 0.5, y0 + d - 1 - (ay - ccy), 'chimney'))
    # the plaza: a clock tower with a copper spire and a fountain
    ct = art([
        "..k..",
        ".kJk.",
        ".kjk.",
        "kJjjk",
        "kRRrk",
        "kReqk",
        "kRrrk",
        "kRRrk",
        "kRgrk",
        "kRRrk",
        "kRgrk",
        "kRRrk",
        "kRRrk",
        "kRgrk",
        "kRRrk",
        "kRRqk",
        "kkkkk"])
    P.add(ct, 2, ct.shape[0] - 1, CLOCK[0], CLOCK[1], shadow=(2, 1.2, 5, 0, 1))
    ft = art([".kkk.", "kTOTk", "kOZOk", ".kkk."], outline=False)
    P.add(ft, 2, 3, PLAZA[0], PLAZA[1] + 2)
    life['fountain'] = (PLAZA[0], PLAZA[1])
    # the great hall with its green dome
    hall, ax, ay, _ = sp_building(22, 12, 12, 'dark', 'white', 'hip', 3, lit=0.7, windows='strip')
    P.add(hall, ax, ay, HALL[0] - 11, HALL[1] + 8, depth=HALL[1] + 8)
    dome, dax, day, _ = sp_building(10, 8, 3, 'green', 'white', 'dome', 4, windows=None)
    P.add(dome, dax, day, HALL[0] - 5, HALL[1] - 6, depth=HALL[1] + 8.5)
    P.add_shadow(HALL[0] + 16, HALL[1] + 4, 6, 5, 1)
    # park trees and avenue trees
    for (x, y) in poisson(plan['park'] & ~dilate(np.zeros((H, W), bool), 0), 6, 54):
        if math.hypot(x - 796, (y - 490) * 1.7) > 9:
            put_tree(P, rnd.choice(('oak', 'oak', 'cherry', 'poplar')), rnd.choice((3, 3.5)) if True else 8, x, y, rnd)
    for x in range(700, 1000, 9):
        for y in (428, 437):
            if M['city'][y, x] and not (abs(x - PLAZA[0]) < PLAZA[2] + 3):
                put_tree(P, 'shrub', 2, x, y, rnd)
    # cranes and scaffolds where the city is still growing (north and east edges)
    crane = art([
        "kkkkkkkkkkkk",
        "kGGgGGgGGgyk",
        "kkkkkkkkkkkk",
        "......kGk...",
        "......kgk...",
        "......kGk...",
        "......kgk...",
        "......kGk...",
        "......kgk...",
        "......kGk...",
        "......kgk...",
        "......kGk...",
        "......kgk...",
        "......kGk...",
        ".....kRRrk..",
        ".....kkkkk.."])
    for (x, y) in ((744, 296), (944, 304), (1032, 350), (676, 488)):
        P.add(crane, 7, crane.shape[0] - 1, x, y, shadow=(2.5, 1.0, 6, 0, 1))
    scaf = art([
        "kpkpkpk",
        "pPpPpPp",
        "kPkfkPk",
        "pPpPpPp",
        "kPkfkPk",
        "kkkkkkk"])
    for (x, y) in ((760, 300), (958, 316), (1040, 372), (690, 500)):
        P.add(scaf, 3, scaf.shape[0] - 1, x, y, shadow=(3, 1, 4, 0, 1))
    # the gasometer: a round iron tank
    gas = art([
        "..kkkkk..",
        ".k44433k.",
        "k5443332k",
        "k4433321k",
        "kk44332kk",
        "k4433321k",
        "k4433321k",
        "kk44332kk",
        ".kkkkkkk."])
    P.add(gas, 4, gas.shape[0] - 1, 990, 492, shadow=(4, 1.5, 6, 0, 1))
    # the station: a long platform canopy by the spur's end
    st = art([
        "kkkkkkkkkkkkkkkkkkkkkkk",
        "kJJJJJJJJJJJJJJJJJJJjjk",
        "kjjjjjjjjjjjjjjjjjjjjik",
        "kkkkkkkkkkkkkkkkkkkkkkk",
        ".kP.....P.....P.....Pk.",
        ".kp.....p.....p.....pk."])
    P.add(st, 0, st.shape[0] - 1, STATION[0] - 12, STATION[1] - 3, shadow=(10, 1.5, 12, 0, 1))
    bld, ax, ay, _ = sp_building(12, 6, 6, 'green', 'brick', 'hip', 9, lit=0.6)
    P.add(bld, ax, ay, STATION[0] + 12, STATION[1] - 8, depth=STATION[1] - 8)
    life['smoke'] = life.get('smoke', []) + smoke


# ====================================================================== the coastal bay village
def build_village(M, G, P):
    yy, xx = M['yy'], M['xx']
    rnd = random.Random(61)
    life = M.setdefault('life', {})
    vmask = poly_mask([(684, 604), (740, 596), (800, 600), (860, 598), (920, 606), (948, 622),
                       (940, 640), (690, 642)]) & M['land'] & ~M['beach'] & ~M['road'] & (M['h'] < 1)
    vmask &= ~dilate(M['built'], 1)
    smoke = []
    pts = poisson(vmask, 9.5, 62)
    pts.sort(key=lambda p: p[1])
    for (x, y) in pts:
        w, d, hgt = rnd.randint(6, 9), rnd.randint(4, 5), rnd.randint(3, 5)
        spr, ax, ay, meta = sp_building(w, d, hgt, rnd.choice(('terra', 'terra', 'terra', 'thatch')),
                                        rnd.choice(('white', 'white', 'plaster')),
                                        rnd.choice(('gable', 'gable', 'hip')), rnd.randrange(999), lit=0.5,
                                        windows='house', chimney=2 if rnd.random() < 0.5 else 0)
        P.add(spr, ax, ay, x - w / 2, y, depth=y)
        P.add_shadow(x + w / 2 + 1.5, y - 1, 2.2, d * 0.5, 1)
        if meta.get('chimney'):
            ccx, ccy = meta['chimney']
            smoke.append((x - w / 2 - 1 + ccx + 0.5, y - (ay - ccy), 'chimney'))
    # boats pulled up on the beach, nets on drying racks, a shrine gate
    boat = art(["..kkkk..", ".kbFFfk.", "kbFppFfk", ".kpppPk.", "..kkkk.."])
    for (x, y) in ((716, 646), (772, 640), (830, 640), (888, 646)):
        if M['land'][int(y), int(x)]:
            P.add(boat, 4, 4, x, y, shadow=(4, 1, 2, 0, 1))
    rack = art(["kpkpk", "uEuEu", "EuEuE", "p...p"])
    for (x, y) in ((700, 634), (906, 636), (760, 628)):
        P.add(rack, 2, 3, x, y, shadow=(2.5, 0.8, 3, 0, 1))
    P.add(art(TORII_ART), 3, 3, 930, 618, shadow=(3, 1, 4, 0, 1))
    life['smoke'] = life.get('smoke', []) + smoke


# ====================================================================== the landmarks
def place_landmarks(M, P):
    rnd = random.Random(71)
    life = M.setdefault('life', {})
    smoke = life.setdefault('smoke', [])
    tx, ty = TEAHOUSE
    th_s, th_ax, th_ay = sp_teahouse()
    P.add(th_s, th_ax, th_ay, tx, ty + 2, depth=ty + 2)
    P.add_shadow(tx + 21, ty - 4, 5, 7, 1)
    smoke.append((tx - 11.5, ty - 24, 'tea'))
    life['teahouse'] = (tx, ty)
    # the tea house garden: a black pine, cherries, a maple, birches by the lake, a willow
    for kind, size, x, y in (('pine', 4, 180, 468), ('cherry', 3.5, 233, 461), ('cherry', 3, 240, 474),
                             ('maple', 3, 176, 480), ('birch', 2.5, 188, 446), ('birch', 2.5, 194, 443),
                             ('birch', 2.5, 182, 442), ('willow', 4, 246, 438), ('maple', 3, 166, 452),
                             ('cherry', 3, 226, 444), ('oak', 3.5, 248, 456), ('pine', 3.5, 160, 470)):
        put_tree(P, kind, size, x, y, rnd)
    lantern = art(["kRk", "kgk", "kRk", ".r."])
    P.add(lantern, 1, 3, 228, 476)
    # the mill on the stream (its wheel turns in the life layer)
    mx, my = MILL
    place_art(P, MILL_ART, mx, my - 2)
    life['mill_wheel'] = (mx + 7, my + 1)
    # the farmstead: house, barn, haystacks, sheep in the pasture
    fx, fy = FARM
    hs_, ax, ay, meta = sp_building(9, 5, 4, 'thatch', 'white', 'gable', 12, lit=0.6, windows='house', chimney=2)
    P.add(hs_, ax, ay, fx - 12, fy + 2, depth=fy + 2)
    P.add_shadow(fx - 1, fy, 2, 3, 1)
    ccx, ccy = meta['chimney']
    smoke.append((fx - 13 + ccx + 0.5, fy + 2 - (ay - ccy), 'chimney'))
    barn, ax, ay, _ = sp_building(11, 6, 5, 'dark', 'copper', 'gable', 13, lit=0.0, windows=None)
    P.add(barn, ax, ay, fx + 1, fy + 4, depth=fy + 4)
    P.add_shadow(fx + 14, fy + 1, 2.5, 3.5, 1)
    hay = art([".kk.", "kHhk", "kiik"])
    for (x, y) in ((fx - 4, fy + 9), (fx + 2, fy + 11), (fx - 9, fy + 10)):
        P.add(hay, 2, 2, x, y, shadow=(2, 0.8, 2, 0, 1))
    sheep = art(["kZZk", "kZZk"], {'Z': 'cloud3'})
    rs = random.Random(9)
    for (x, y) in poisson(M['pasture'] & erode(M['pasture'], 2), 7, 121)[:9]:
        P.add(sheep, 1, 1, x, y, shadow=(1.5, 0.6, 1.5, 0, 1))
    put_tree(P, 'oak', 4.5, fx + 20, fy - 8, rnd)
    # a roadside shrine: a little red torii and a stone lantern on the way to the bridge
    P.add(art(TORII_ART), 3, 3, SHRINE[0], SHRINE[1], shadow=(3, 1, 4, 0, 1))
    P.add(art(["kRk", "kgk", "kRk", ".r."]), 1, 3, SHRINE[0] + 6, SHRINE[1] + 1)
    # standing stones in a ring at the foot of the ridge
    stone = art([".k.", "kQk", "kRk", "krk"], outline=False)
    for i in range(7):
        a = i * 2 * math.pi / 7
        P.add(stone, 1, 3, STONES[0] + 7 * math.cos(a), STONES[1] + 4 * math.sin(a), shadow=(1.2, 0.7, 2, 0, 1))
    # the windmill on the farmland (its sails turn in the life layer)
    wx, wy = WINDMILL
    place_art(P, WINDMILL_ART, wx, wy)
    life['windmill'] = (wx, wy - 10)
    # the volcano's winter refuge: stone huts by the hot springs
    for (x, y) in ((236, 326), (248, 322), (230, 336)):
        place_art(P, HUT_ART, x, y)
        smoke.append((x + 1, y - 8, 'hut'))
    # the cave mouth, where the eel river comes out of the mountain
    cx, cy = CAVE
    cave, cax, cay = sp_cave()
    P.add(cave, cax, cay, cx, cy + 5, depth=cy + 9)
    life['cave'] = (cx, cy)
    # the iron road's tunnel portal
    px_, py_ = TUNNEL
    portal = art(PORTAL_ART)
    P.add(portal, 9, portal.shape[0] - 1, px_, py_ + 2, depth=py_ + 4)
    stop = art(["kkkkk", "kXXvk", "kpkpk"])
    P.add(stop, 2, 2, RAIL[-1][0] - 2, RAIL[-1][1] + 3)
    # telegraph poles along the iron road
    pole = art(["kpk", ".p.", ".p.", ".p.", ".p."])
    pts, tang, nrm, t = _along(RAIL, 22.0)
    for (x, y), (nx, ny) in zip(pts[1:], nrm[1:]):
        P.add(pole, 1, 4, x - abs(nx) * 10, y + ny * 10 * np.sign(nx), shadow=(0.6, 0.6, 2.5, 0, 1))
    # the log depot: a long shed over the iron road where the trains are loaded
    dx_, dy0, _, dy1 = DEPOT
    L = dy1 - dy0
    rows = ["..kkkkkkkkkkkkkkk.."]
    for i in range(L - 2):
        rows.append(".kQQRRRRRbrrrrqqqk." if i % 5 else ".kQRRRRRRbrrrrrqqk.")
    rows += ["kkkkkkkkkkkkkkkkkkk", "kpPfPfPfP0PfPfPfpPk", "kpPfPfPf000fPfPfpPk", "kpPfPfP00000PfPfpPk",
             "kkkkkkkkkkkkkkkkkkk"]
    shed = art(rows, {'b': 'stone4'})
    P.add(shed, 9, shed.shape[0] - 1, dx_, dy1 + 5, depth=dy1 + 5)
    P.add_shadow(dx_ + 13, (dy0 + dy1) / 2 + 2, 5, L / 2, 1)
    # the lighthouse on its headland
    lx, ly = LIGHTHOUSE
    place_art(P, LIGHTHOUSE_ART, lx, ly)
    life['lighthouse'] = (lx, ly - 12)
    # the sawmill at the logging camp, its log piles of grey ashwood
    sx, sy = LOGGING
    place_art(P, SAWMILL_ART, sx, sy)
    smoke.append((sx - 6, sy - 10, 'stack'))
    logs = art([".kkkkkkkk.", "kHaaaaaask", "kkkkkkkkkk", "kHaaaaaask", "kIaaaaaask", "kkkkkkkkkk"])
    for (x, y) in ((1136, 308), (1162, 312), (1144, 290), (1170, 296)):
        P.add(logs, 3, 4, x, y, shadow=(3.5, 1, 3, 0, 1))
    # the Ashwood tribe's camp: hide huts round a fire, lanterns, and protest banners at the edge
    cx, cy = CAMP
    for (x, y) in ((cx - 10, cy - 4), (cx + 9, cy - 6), (cx - 6, cy + 8), (cx + 8, cy + 7), (cx, cy - 11)):
        place_art(P, TENT_ART, x, y)
    life['campfire'] = (cx, cy)
    banner = art(["pkkkkkkkp", "pXXXXXXwp", "pXZXZZXwp", "pXXXXXXwp", "pkkkkkkkp", "p.......p",
                  "p.......p"])
    for (x, y) in ((1170, 288), (1176, 322), (1168, 352), (1178, 262)):
        P.add(banner, 4, 6, x, y, shadow=(4, 0.8, 4, 0, 1))
    life['glints'] = []


# ====================================================================== the terrain layer
def compose_terrain():
    """Everything static: ground, water, mountains, places, trees and buildings -> (S, D, M)."""
    M = build_masks()
    build_height(M)
    G = paint_ground(M)
    paint_places(M, G)
    plan = plan_city(M, G)
    ground_marks(M, G)
    S, D = render_terrain(M, G)
    P = Painter(S, D, M)
    place_landmarks(M, P)
    build_city(M, P, plan)
    build_village(M, G, P)
    plant_trees(M, P)
    P.flush_shadows()
    P.draw()
    M['G'] = G
    return S, D, M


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


# ====================================================================== clouds
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def render_puffs(puffs, shape, dissolve=None, seed=0):
    """Billowy cumulus from puffs (x, y, r[, p]) drawn back to front: each puff lit from the upper
    left (white crescent, cool shade below), a crease line where it overlaps the puff behind, a
    lavender outline round the whole mass. p (0..1) dissolves a puff through a 4x4 ordered dither.
    Returns an index image (-1 clear)."""
    hh, ww = shape
    idx = np.full(shape, -1, np.int16)
    rnd = random.Random(seed)
    F = [ci(f'fog{i}') for i in range(5)]
    for pf in sorted(puffs, key=lambda q: q[4] if len(q) > 4 else q[1] + q[2] * 0.35):
        x, y, r = pf[0], pf[1], pf[2]
        pdis = pf[3] if len(pf) > 3 else 0.0
        if r < 1.2:
            continue
        x0, x1 = int(x - r - 3), int(x + r + 4)
        y0, y1 = int(y - r - 3), int(y + r + 4)
        xs0, ys0, xs1, ys1 = max(0, x0), max(0, y0), min(ww, x1), min(hh, y1)
        if xs0 >= xs1 or ys0 >= ys1:
            continue
        Y, X = np.mgrid[ys0:ys1, xs0:xs1]
        dx = (X + 0.5 - x) / r
        dy = (Y + 0.5 - y) / (r * 0.86)
        ang = np.arctan2(dy, dx)
        lump = 1 + 0.07 * np.sin(5 * ang + (x * 0.37 + y * 0.11)) + 0.04 * np.sin(9 * ang + x)
        d2 = (dx * dx + dy * dy) / (lump * lump)
        inside = d2 <= 1.0
        dyc = np.clip(dy, -1, 0.78)                     # a flatter underside
        inside &= dy <= 0.80
        nz = np.sqrt(np.clip(1 - dx * dx - dyc * dyc, 0, 1))
        l = -0.55 * dx - 0.66 * dyc + 0.52 * nz
        tone = np.where(l > 0.78, 4, np.where(l > 0.30, 3, np.where(l > -0.12, 2, 1)))
        tone = np.where(dy > 0.62, np.minimum(tone, 2), tone)
        sub = idx[ys0:ys1, xs0:xs1]
        # the crease: just outside this puff's upper edge, the puff behind goes one shade darker
        ring = (d2 > 1.0) & (d2 <= (1 + 1.6 / r) ** 2) & (dy < 0.3) & (sub >= 0)
        if pdis > 0:
            keep = BAYER[Y % 4, X % 4] >= pdis * 1.08 - 0.04
            inside &= keep
            ring &= keep
        sub[ring] = stepi(sub[ring], -1)
        sub[inside] = np.array(F, np.int16)[tone[inside]]
    # outline the whole mass (selective, lavender)
    al = idx >= 0
    edge = dilate(al, 1) & ~al
    out = idx.copy()
    out[edge] = F[0]
    lower = edge & shifted(al, -1, 0, False)          # the bottom edge a touch heavier
    out[lower] = F[0]
    return out


def _covered(puffs, shape, shrink=0.62):
    cov = np.zeros(shape, bool)
    for pf in puffs:
        x, y, r = pf[0], pf[1], pf[2]
        x0, x1 = max(0, int(x - r)), min(shape[1], int(x + r + 1))
        y0, y1 = max(0, int(y - r)), min(shape[0], int(y + r + 1))
        if x0 >= x1 or y0 >= y1:
            continue
        Y, X = np.mgrid[y0:y1, x0:x1]
        cov[y0:y1, x0:x1] |= ((X + 0.5 - x) / r) ** 2 + ((Y + 0.5 - y) / (r * 0.86)) ** 2 <= shrink
    return cov


def cover_puffs(mask, seed):
    """Cumulus heaps that cover a mask completely: big rounded masses with smaller turrets heaped
    on their upper side (drawn in front of them), mid puffs round the inside of the border, and
    billows centred on the border itself so the bank bulges out over its neighbours."""
    rnd = random.Random(seed)
    puffs = []
    dist = ndi.distance_transform_edt(mask)
    inner = dist > 14
    for (x, y) in poisson(inner, 22, seed + 1):
        r = min(rnd.uniform(17, 29), dist[int(y), int(x)] + 8)
        key = y + r * 0.35
        puffs.append((x, y, r, 0.0, key))
        for k in range(rnd.choice((0, 1, 2, 2, 3))):
            a = rnd.uniform(-2.6, -0.5)
            rt = r * rnd.uniform(0.42, 0.6)
            tx, ty = x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.5
            if 0 <= int(ty) < mask.shape[0] and 0 <= int(tx) < mask.shape[1] and mask[int(ty), int(tx)]:
                puffs.append((tx, ty, rt, 0.0, key + 0.01 * (k + 1)))
    ring = mask & (dist <= 14) & (dist > 4)
    for (x, y) in poisson(ring, 12, seed + 2):
        r = rnd.uniform(9, 14)
        puffs.append((x, y, r, 0.0, y + r * 0.35))
    edge = mask & (dist <= 2)
    for (x, y) in poisson(edge, 10, seed + 3):
        r = rnd.uniform(7, 11)
        puffs.append((x, y, r, 0.0, y + r * 0.35))
    for it in range(8):
        gap = mask & ~_covered(puffs, mask.shape, 0.5 if it < 4 else 0.62)
        if not gap.any():
            break
        for (x, y) in poisson(gap, 9 if it < 4 else 5, seed + 10 + it):
            r = rnd.uniform(9, 13) if it < 4 else rnd.uniform(6, 9)
            puffs.append((x, y, r, 0.0, y + r * 0.35))
    return puffs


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


def reveal_frames(puffs, centre, shape, seed):
    """The clouds part from the region's centre and drift off east, thinning out: 16 frames."""
    cx, cy = centre
    ds = [math.hypot(pf[0] - cx, pf[1] - cy) for pf in puffs]
    dmax = max(ds) + 1e-6
    rnd = random.Random(seed)
    frames = []
    for f in range(REVEAL_N):
        t = f / (REVEAL_N - 1)
        cur = []
        for pf, d in zip(puffs, ds):
            x, y, r = pf[0], pf[1], pf[2]
            key = pf[4] if len(pf) > 4 else y + r * 0.35
            q = d / dmax
            p = float(np.clip((t - 0.34 * q) / 0.66, 0, 1))
            if d < 1e-3:
                ux, uy = 1.0, 0.0
            else:
                ux, uy = (x - cx) / d, (y - cy) / d
            e = 1 - (1 - p) ** 2.2
            push = (34 + 44 * q) * e
            nx = x + ux * push + 22 * p * p
            ny = y + uy * push * 0.8 - 6 * p * p
            nr = r * (1 - p) ** 0.75
            dis = max(0.0, (p - 0.8) / 0.2) * 0.9
            cur.append((nx, ny, nr, float(dis), key + (ny - y)))
        idx = render_puffs(cur, shape, seed=seed)
        frames.append(idx)
    return frames


# ====================================================================== water (16 frames)
WATER_N, WATER_FPS = 16, 8
LIFE_N, LIFE_FPS = 96, 12
DEPOT = (1100, 296, 1100, 340)          # the log depot shed over the iron road (x, y0, x, y1)


def water_frames(M, S):
    """River currents, sea glints, breathing foam, lake glints and the lava's pulse: an overlay of
    palette pixels over the terrain, 16 frames, every motion looping."""
    yy, xx = M['yy'], M['xx']
    rnd = random.Random(81)
    built = dilate(M['built'], 1)
    frames = []
    # arc length along each river and a lane index across it
    gr_len = resample(catmull(GREAT_RIVER, per=20), 1.0)[0].shape[0]
    eel_len = resample(catmull(EEL_RIVER, per=20), 1.0)[0].shape[0]
    st_d, st_t = line_field(catmull(STREAM, per=16))
    st_len = resample(catmull(STREAM, per=16), 1.0)[0].shape[0]
    riv = (M['river'] & ~M['sea'] & ~built & ~edge_of(M['river']))
    eel = M['eel'] & ~built & ~edge_of(M['eel']) & ~riv
    stream = M['stream'] & ~built & ~M['river']
    s_gr = M['gr_t'] * gr_len
    s_eel = M['eel_t'] * eel_len
    s_st = st_t * st_len
    lane_gr = np.floor(M['gr_d'] / 2.2)
    sea = M['sea']
    cd = M['coast_d']
    glints = [(x, y, rnd.randrange(16), rnd.random() < 0.4) for (x, y) in poisson(sea & (cd > 5), 10, 82)]
    lglints = [(x, y, rnd.randrange(16)) for (x, y) in poisson(M['lake'] & erode(M['lake'], 2), 9, 83)]
    phase_x = 0.045 * xx + 1.5 * noise((H, W), 20, 84)
    fn = noise((H, W), 3, 85)
    lava = M.get('lava_screen')
    for f in range(WATER_N):
        out = np.full((H, W), -1, np.int16)
        # currents: dashes sliding downstream, staggered lane by lane
        pat = np.mod(s_gr + 5.0 * lane_gr - f * 2.0, 32.0)
        m = riv & (pat < 3.0) & (np.mod(lane_gr, 2) == 0)
        out[m] = stepi(S[m], 1)
        pat = np.mod(s_eel - f * 1.0, 16.0)
        m = eel & (pat < 2.0)
        out[m] = stepi(S[m], 1)
        pat = np.mod(s_st - f * 1.0, 8.0)
        m = stream & (pat < 1.0)
        out[m] = stepi(S[m], 1)
        # foam breathing in and out along the shore, the wave front travelling along the coast
        wave = 0.5 + 0.5 * np.sin(2 * np.pi * f / WATER_N + phase_x)
        front = 1.2 + 3.2 * wave
        m = sea & (np.abs(cd - front) < 0.7) & (fn > -0.45) & ~built & ~M['cliff']
        out[m] = ci('cloud3')
        m2 = sea & (np.abs(cd - front - 2.2) < 0.5) & (fn > 0.15) & ~built
        out[m2] = ci('cloud2')
        wet = sea & (cd < front - 0.7) & (cd >= 0) & ~built
        out[wet & (out < 0)] = stepi(S[wet & (out < 0)], 1)
        # cliff surf: white water slapping the foot of the cliffs
        surf = sea & (cd <= 2) & dilate(M['cliff'], 2) & (np.mod(xx + f, 4) < 2)
        out[surf] = ci('cloud3')
        # glints on the open sea and the lake
        for (x, y, ph, big) in glints:
            k = (f - ph) % WATER_N
            x, y = int(x), int(y)
            if k == 0 or k == 2:
                put(out, x, y, stepi(S[y, x], 2))
            elif k == 1:
                put(out, x, y, ci('cloud3'))
                if big:
                    put(out, x - 1, y, stepi(S[y, x - 1], 2))
                    put(out, x + 1, y, stepi(S[y, x + 1], 2))
        for (x, y, ph) in lglints:
            k = (f - ph) % WATER_N
            if k in (0, 1):
                put(out, x, y, ci('cloud2') if k == 0 else ci('cloud3'))
        # lava: hot pulses running down the flows, the crater pool bubbling
        if lava is not None:
            lm, lt = lava
            pat = np.mod(lt * 160 - f * 2.0, 16.0)
            m = lm & (pat < 3.0)
            out[m] = ci('glow5')
            m = lm & (pat >= 3.0) & (pat < 5.0)
            out[m] = ci('glow4')
        for (x, y, ph) in M.get('crater_bubbles', []):
            k = (f + ph) % 8
            if k < 3:
                put(out, x, y, ci('glow5') if k == 1 else ci('glow3'))
        frames.append(out)
    return frames


# ====================================================================== life (96 frames)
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


def sp_boat(sail=True, colour='paper4'):
    rows = ["....k....", "...kZk...", "...kZuk..", "...kZEuk.", "kkkkpkkkk", "kbFFFFFfk", ".kpppppk."] if sail else \
        [".........", ".........", ".........", ".........", "..kkkkk..", ".kbFFFfk.", "..kpppk.."]
    return art(rows, {'Z': colour})


def train_frame(out, M, f):
    """Loco and three cars on the iron road, out of the tunnel and into the log depot."""
    rail = M['life']['rail']
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(rail, axis=0).T))]
    s_tunnel = 0.0
    s_d0 = float(np.interp(DEPOT[1], rail[:, 1], seg))
    s_d1 = float(np.interp(DEPOT[3], rail[:, 1], seg))
    length = 34
    start, end = s_tunnel - 2, s_d1 - 3
    head = start + (end - start) * f / LIFE_N
    cars = [('loco', 9), ('pass', 8), ('logs', 7), ('logs', 7)]
    s = head
    smoke_at = None
    for kind, ln in cars:
        for u in np.arange(0, ln, 0.5):
            ss = s - u
            if ss < s_tunnel + 1 or (s_d0 + 1 < ss < s_d1 + 3):
                continue
            i = int(np.clip(np.searchsorted(seg, ss), 1, len(seg) - 1))
            t = (ss - seg[i - 1]) / max(1e-6, seg[i] - seg[i - 1])
            p = rail[i - 1] + (rail[i] - rail[i - 1]) * t
            tg = rail[i] - rail[i - 1]
            tg = tg / (np.linalg.norm(tg) + 1e-9)
            nv = np.array([-tg[1], tg[0]])
            for v in (-1.5, -0.5, 0.5, 1.5):
                q = p + nv * v
                edge = abs(v) > 1 or u < 0.6 or u > ln - 1.1
                side = v * (1 if nv[0] >= 0 else -1)
                if kind == 'loco':
                    c = 'ink1' if edge else ('red3' if u < 2 else ('stone1' if side < 0 else 'stone0'))
                    if 2 <= u < 3 and not edge:
                        c = 'gold3'
                elif kind == 'pass':
                    c = 'jade1' if edge else ('jade4' if side < 0 else 'jade3')
                    if not edge and int(u) % 2 == 0 and abs(v) < 1:
                        c = 'jade3' if side < 0 else 'jade2'
                else:
                    c = 'wood1' if edge else ('ash5' if (int(u * 2) % 3) else 'ash3')
                put(out, round(q[0]), round(q[1]), ci(c))
        if kind == 'loco' and s - 1 > s_tunnel + 2 and not (s_d0 < s - 1 < s_d1 + 3):
            i = int(np.clip(np.searchsorted(seg, s - 2), 1, len(seg) - 1))
            smoke_at = rail[i]
        s -= ln + 1
    return smoke_at


def life_frames(M, S):
    life = M['life']
    rnd = random.Random(91)
    frames = []
    # volcano crater in screen space
    v = VOLCANO
    rim = v['H'] * (1 - v['crater'] / v['R']) ** 1.35
    crater = (v['cx'] + 2, v['cy'] - K * rim - 4)
    smokes = [(x, y, k) for (x, y, k) in life.get('smoke', [])]
    steams = life.get('steam', [])
    # boats at the docks and out in the bay
    boats = [(748, 676, True, 'paper4'), (812, 670, False, None), (796, 676, True, 'red4'),
             (868, 668, True, 'paper4'), (520, 646, True, 'paper4'), (612, 666, False, None),
             (458, 676, True, 'gold4'), (690, 690, True, 'paper4'), (210, 620, False, None)]
    boats = [(x, y, sl, c) for (x, y, sl, c) in boats if M['sea'][int(min(H - 1, y)), int(x)]]
    sprites = {}
    birds = [  # centre, radii, count, kind, loops per cycle
        ((560, 640), (60, 22), 4, 'gull', 1), ((860, 380), (70, 40), 5, 'crow', 1),
        ((150, 120), (54, 30), 1, 'eagle', 1), ((230, 440), (40, 18), 3, 'swallow', 2),
        ((420, 250), (50, 28), 2, 'crow', 1), ((1000, 620), (40, 16), 3, 'gull', 1)]
    gl_mask = M['ash'] & (M['h'] < 6)
    glints = [(x, y, rnd.randrange(32)) for (x, y) in poisson(gl_mask, 11, 92)]
    eels = [(rnd.uniform(0.15, 0.75), rnd.choice((-1, 1)), rnd.randrange(LIFE_N)) for _ in range(3)]
    eel_line = resample(catmull(EEL_RIVER, per=20), 1.0)[0]
    splashes = [(x, y, rnd.randrange(48)) for (x, y) in ((480, 660), (640, 680), (900, 690), (560, 700))]
    for f in range(LIFE_N):
        out = np.full((H, W), -1, np.int16)
        # smoke from every chimney, the stacks, the tea house, the huts and the volcano
        for i, (x, y, k) in enumerate(smokes):
            if k == 'chimney' and i % 3:
                continue
            smoke_column(out, f, x, y, k, 200 + i)
        for i, (x, y) in enumerate(steams):
            smoke_column(out, f, x, y - 1, 'steam', 300 + i)
        smoke_column(out, f, crater[0] - 3, crater[1], 'volcano', 400)
        smoke_column(out, f, crater[0] + 4, crater[1] + 1, 'volcano', 401)
        # the mill wheel turning in the stream
        mx, my = life['mill_wheel']
        a0 = 2 * math.pi * f / 24
        for k in range(8):
            a = a0 + k * math.pi / 4
            for rr in (1, 2, 3):
                put(out, round(mx + math.cos(a) * rr), round(my + math.sin(a) * rr * 0.9),
                    ci('wood2') if rr < 3 else ci('wood4'))
        put(out, mx, my, ci('wood1'))
        # the windmill's sails
        wx, wy = life['windmill']
        a0 = 2 * math.pi * f / 48
        for k in range(4):
            a = a0 + k * math.pi / 2
            ca, sa = math.cos(a), math.sin(a)
            for rr in range(1, 9):
                put(out, round(wx + ca * rr), round(wy + sa * rr), ci('wood1'))
                if rr > 2:
                    put(out, round(wx + ca * rr - sa * 1.2), round(wy + sa * rr + ca * 1.2),
                        ci('paper4') if (ca - sa) < 0 else ci('paper2'))
        put(out, wx, wy, ci('ink1'))
        # the train
        sm = train_frame(out, M, f)
        if sm is not None:
            puff(out, sm[0] + 1.5, sm[1] - 2.5, 1.4, SMOKE_TONES['train'])
            puff(out, sm[0] + 3.0, sm[1] - 5.0, 1.9, SMOKE_TONES['train'], 0.3)
        # boats bobbing, ripples lapping at the hull
        for i, (x, y, sl, c) in enumerate(boats):
            key = (sl, c)
            if key not in sprites:
                sprites[key] = sp_boat(sl, c or 'paper4')
            spr = sprites[key]
            bob = round(math.sin(2 * math.pi * (f / 24 + i * 0.23)))
            hh, ww = spr.shape
            x0, y0 = int(x - ww // 2), int(y - hh + 1 + bob)
            sub = out[max(0, y0):y0 + hh, max(0, x0):x0 + ww]
            sm_ = spr[max(0, -y0):max(0, -y0) + sub.shape[0], max(0, -x0):max(0, -x0) + sub.shape[1]]
            sub[sm_ >= 0] = sm_[sm_ >= 0]
            if (f // 6 + i) % 2 == 0:
                put(out, x - ww // 2 - 1, y + 1, ci('cloud3'))
                put(out, x + ww // 2 + 1, y + 1, ci('cloud2'))
            else:
                put(out, x - ww // 2, y + 2, ci('cloud2'))
                put(out, x + ww // 2, y + 2, ci('cloud3'))
        # a sailboat tacking round the bay
        a = 2 * math.pi * f / LIFE_N
        sx, sy = 560 + 70 * math.cos(a), 668 + 12 * math.sin(a)
        spr = sprites.setdefault(('sail', 'red'), sp_boat(True, 'red4'))
        if -math.sin(a) < 0:
            spr = spr[:, ::-1]
        hh, ww = spr.shape
        x0, y0 = int(sx - ww // 2), int(sy - hh + 1)
        sub = out[y0:y0 + hh, x0:x0 + ww]
        sub[spr[:sub.shape[0], :sub.shape[1]] >= 0] = spr[:sub.shape[0], :sub.shape[1]][spr[:sub.shape[0], :sub.shape[1]] >= 0]
        for k in range(1, 4):
            put(out, round(sx - math.cos(a + 0.5) * 0 + (5 + k * 2) * (1 if math.sin(a) > 0 else -1)), round(sy + 1),
                ci('cloud2') if k % 2 else ci('cloud3'))
        # birds on their loops
        for bi, ((cx, cy), (rx, ry), n, kind, loops) in enumerate(birds):
            for j in range(n):
                a = 2 * math.pi * (loops * f / LIFE_N + j * 0.07 + bi * 0.31)
                bx = cx + rx * math.cos(a) + 3 * math.sin(j * 2.1 + f * 0.05)
                by = cy + ry * math.sin(a) + 2 * math.cos(j * 1.3)
                pose = ((f // 2) + j) % 4 if kind != 'eagle' else (0 if (f // 12) % 3 else 1)
                shape = BIRD[3] if kind == 'swallow' else BIRD[{0: 0, 1: 1, 2: 2, 3: 1}[pose]]
                col = {'gull': 'cloud3', 'crow': 'ink1', 'eagle': 'wood1', 'swallow': 'indigo1'}[kind]
                for (dx, dy) in shape:
                    put(out, round(bx + dx * (1.5 if kind == 'eagle' else 1)), round(by + dy), ci(col))
                if kind == 'eagle':
                    put(out, round(bx), round(by) - 1, ci('paper4'))
        # the lighthouse lamp
        lx, ly = life['lighthouse']
        if (f // 12) % 2 == 0:
            for (dx, dy, c) in ((0, 0, 'cloud3'), (-1, 0, 'lamp4'), (1, 0, 'lamp4'), (-3, 0, 'lamp3'),
                                (3, 0, 'lamp3'), (-5, 0, 'lamp2'), (5, 0, 'lamp2')):
                put(out, lx + dx, ly + dy, ci(c))
        # violet glints drifting up in the Ashwood
        for (x, y, ph) in glints:
            k = (f + ph) % 32
            if k < 8:
                yy_ = int(y - k * 0.5)
                c = ('spirit3', 'spirit4', 'spirit5', 'spirit5', 'spirit4', 'spirit4', 'spirit3', 'spirit2')[k]
                put(out, x, yy_, ci(c))
                if 2 <= k <= 4:
                    put(out, x - 1, yy_, ci('spirit3'))
                    put(out, x + 1, yy_, ci('spirit3'))
        # the tribe's fire, and the torches at the cave mouth
        cx, cy = life['campfire']
        fl = (f // 2) % 3
        for (dx, dy, c) in ((0, 0, 'lamp5'), (-1, 0, 'lamp4'), (1, 0, 'lamp3'), (0, -1, 'lamp4'),
                            (0, -2 - (fl == 1), 'lamp3'), (fl - 1, -2, 'lamp2')):
            put(out, cx + dx, cy + dy, ci(c))
        smoke_column(out, f, cx, cy - 3, 'fire', 500)
        kx, ky = life['cave']
        for tx in (kx - 12, kx + 11):
            put(out, tx, ky - 3, ci('wood1'))
            put(out, tx, ky - 2, ci('wood1'))
            put(out, tx, ky - 4, ci('lamp4' if (f // 3 + tx) % 2 else 'lamp5'))
            put(out, tx, ky - 5 - ((f // 3) % 2), ci('lamp3'))
        # eels slipping along the eel river
        for (t0, dirn, ph) in eels:
            k = (f + ph) % LIFE_N
            if k >= 56:
                continue
            i = int(np.clip((t0 + dirn * k / len(eel_line) * 0.9) * len(eel_line), 2, len(eel_line) - 6))
            for j in range(4):
                p = eel_line[min(len(eel_line) - 1, i + j * dirn if dirn > 0 else i - j)]
                wig = math.sin(f * 0.8 + j * 1.6) * 0.8
                put(out, round(p[0] + wig), round(p[1] - wig * 0.5), ci('ink1') if j else ci('water0'))
        # fish jumping in the bay
        for (x, y, ph) in splashes:
            k = (f + ph) % 48
            if k < 6:
                rr = [0, 1, 1.5, 2.5, 3.5, 4.5][k]
                for a in np.linspace(0, 2 * math.pi, 12, endpoint=False):
                    if k == 0 or (k > 1 and (a < math.pi * 0.2 or a > math.pi * 0.8)):
                        pass
                    put(out, round(x + math.cos(a) * rr), round(y + math.sin(a) * rr * 0.5),
                        ci('cloud3') if k < 3 else ci('cloud2'))
                if 1 <= k <= 2:
                    put(out, x, y - 2, ci('copper4'))
                    put(out, x + 1, y - 2, ci('copper3'))
        # the plaza fountain
        fx, fy = life['fountain']
        for (dx, dy) in ((0, -2), (-1, -1), (1, -1), (0, -3)):
            if (f // 2 + dx + dy) % 2 == 0:
                put(out, fx + dx, fy + dy, ci('cloud3'))
        frames.append(out)
    return frames


# ====================================================================== decorative clouds
DECO_CLOUDS = [(170, 268, 1.7), (660, 118, 2.0), (1010, 472, 1.8), (430, 590, 1.3)]
CLOUD_SHADOW_OFF = (26, 50)


def deco_clouds():
    """A few small cumulus drifting over the map and their stepped shadows, both tiling in x."""
    rnd = random.Random(101)
    pad = 160
    puffs = []
    for i, (cx, cy, sc) in enumerate(DECO_CLOUDS):
        n = rnd.randint(5, 8)
        for k in range(n):
            ox = rnd.uniform(-28, 28) * sc
            oy = rnd.uniform(-6, 6) * sc - abs(ox) * 0.08
            r = rnd.uniform(7, 12) * sc * (1.25 - abs(ox) / (40 * sc))
            puffs.append((cx + ox + pad, cy + oy, r, 0.0, cy + oy + r * 0.35))
        for k in range(rnd.randint(2, 3)):
            ox = rnd.uniform(-12, 12) * sc
            puffs.append((cx + ox + pad, cy - 8 * sc, rnd.uniform(7, 10) * sc, 0.0, cy + 2 + k * 0.1))
    big = render_puffs(puffs, (H, W + 2 * pad), seed=7)

    def fold(a, empty):
        out = a[:, pad:pad + W].copy()
        for off in (-W, W):
            src = a[:, pad + off:pad + off + W] if 0 <= pad + off and pad + off + W <= a.shape[1] else None
            if src is None:
                sl = np.full((H, W), empty, a.dtype)
                lo, hi = max(0, pad + off), min(a.shape[1], pad + off + W)
                sl[:, lo - (pad + off):hi - (pad + off)] = a[:, lo:hi]
                src = sl
            m = (src >= 0) & (out < 0) if a.dtype != bool else src
            out[m] = src[m]
        return out
    clouds = fold(big, -1)
    al = clouds >= 0
    sh_full = np.roll(np.roll(al, CLOUD_SHADOW_OFF[1], 0), CLOUD_SHADOW_OFF[0], 1)
    inner = erode(sh_full, 3)
    shadow = np.zeros((H, W, 4), np.uint8)
    shadow[sh_full] = (20, 24, 48, 34)
    shadow[inner] = (20, 24, 48, 62)
    return rgba_of(clouds), shadow


# ====================================================================== labels
LABEL_POS = {
    'tea_house': (207, 491), 'great_river': (520, 404), 'bay': (548, 694),
    'ketropolis': (852, 279), 'coastal_bay_village': (812, 590), 'iron_roads': (1104, 226),
    'volcano': (122, 248), 'cave': (431, 124), 'eel_river': (548, 234), 'ashwood': (1212, 150),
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
        puffs = cover_puffs(m, 300 + i)
        for it in range(6):
            idx = render_puffs(puffs, (H, W), seed=i)
            hole = m & (idx < 0)
            if not hole.any():
                break
            for (x, y) in poisson(hole, 3, 700 + it):
                puffs.append((x, y, 5.5, 0.0, y + 2))
        fog_full[rid] = idx
        save_png(fog_rgba(idx, idx), os.path.join(out, 'fog', f'fog_{rid}.png'))
        frames = reveal_frames(puffs, lm, (H, W), seed=i)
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
        name='Florenia world map', size=[W, H], tilt=K, light='upper left',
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
