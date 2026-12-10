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
STREAM = [(246, 430), (276, 441), (308, 446), (342, 456), (372, 470), (398, 484)]

TEAHOUSE = (206, 470)                   # ground position of the house's front centre
MILL = (318, 448)
WINDMILL = (538, 528)
SHELTER = (246, 330)                    # the volcano's winter refuge by the hot springs
CAVE = (431, 146)
LIGHTHOUSE = (1018, 626)
TUNNEL = (1106, 122)
STATION = (1030, 432)
CAMP = (1236, 404)                      # the Ashwood tribe's clearing
LOGGING = (1150, 300)

VOLCANO = dict(cx=122, cy=192, R=160, H=176, crater=16)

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
    (138, 372, 16, 34, 'hill'), (196, 360, 20, 40, 'hill'), (262, 374, 14, 32, 'hill'),
    (84, 396, 12, 30, 'hill'),
    # wooded hills north of Ketropolis
    (790, 178, 18, 40, 'hill'), (870, 150, 24, 46, 'hill'), (948, 150, 26, 44, 'hill'),
    (1004, 196, 18, 40, 'hill'), (850, 232, 12, 34, 'hill'),
    # hills in the west (under the fog)
    (40, 452, 20, 40, 'hill'), (70, 520, 14, 34, 'hill'),
    # the Ashwood's low rises
    (1222, 220, 12, 40, 'hill'), (1250, 520, 10, 36, 'hill'),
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
        h = ndi.gaussian_filter(h, 2.0)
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


LAVA = [
    # crater notch -> down the south-west face -> a lava field at the foot (world coords)
    [(108, 206), (100, 226), (88, 250), (80, 276), (66, 300), (50, 322), (38, 340)],
    [(126, 208), (134, 232), (130, 258), (140, 284), (152, 306), (160, 326)],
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
    vh = v['H'] * q ** 1.55
    rim = v['H'] * (1 - v['crater'] / v['R']) ** 1.55
    inner = rr < v['crater']
    vh = np.where(inner, rim - 12 * (1 - (rr / v['crater']) ** 2), np.minimum(vh, rim + 1.5))
    # gullies: ribs that wander a little as they run down the cone
    wander = 0.035 * np.sin(rr / 17.0 + 1.3) + 0.02 * np.sin(rr / 6.0 + th * 3)
    ribs = np.abs(np.sin(9 * (th + wander)))
    amp = 6.0 * np.clip(rr / v['R'], 0, 1) * np.clip(q * 3, 0, 1) * (~inner)
    vh = vh + amp * (ribs - 0.6)
    # the lava channels are cut a little into the slope
    lava_d = np.full((H, W), 99.0)
    lava_t = np.zeros((H, W))
    for path in LAVA:
        d, t = line_field(catmull(path, per=10))
        m = d < lava_d
        lava_d[m] = d[m]
        lava_t[m] = t[m]
    vh = vh - 3.0 * np.clip(1 - lava_d / 3.5, 0, 1)
    vh = np.clip(vh, 0, None)
    vm = vh > hf
    mat[vm & (vh > 0.5)] = 2
    hf = np.maximum(hf, vh)
    M['lava_d'], M['lava_t'] = lava_d, lava_t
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
    # the city, roads and fields are flat
    flat = dilate(M['city'], 4)
    hf[flat] *= 0.0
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
    light = clean_mask((n1 + 0.22 * n2) > 0.36, 2)
    dark = clean_mask((n1 + 0.22 * n2) < -0.55, 2)
    G[light] = ci('leaf4')
    G[dark] = ci('leaf2')
    # drier sage grass toward the volcano and the Ashwood, ash soil in the forest itself
    vr = M['volcano_r']
    dry = (vr < VOLCANO['R'] * 1.15 + 18 * n2)
    sage = np.where(light, ci('sage5'), np.where(dark, ci('sage3'), ci('sage4')))
    G[dry] = sage[dry]
    ash = xx > 1172 + 10 * noise((H, W), 12, 23)
    M['ash'] = ash
    ashg = np.where((n1 + 0.4 * n2) > 0.15, ci('ashsoil3'), np.where((n1 + 0.3 * n2) < -0.3, ci('sage2'),
                                                                     ci('ashsoil2')))
    G[ash] = ashg[ash]
    edge_ash = (xx > 1150 + 10 * noise((H, W), 12, 23)) & ~ash
    G[edge_ash] = np.where(light, ci('sage4'), ci('sage3'))[edge_ash]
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
            cell = (np.mod(xx, 9) == 0) | (np.mod(yy, 7) == 0)
            shoot = (np.mod(xx, 2) == 0) & (np.mod(yy, 2) == 0)
            c = np.where(cell, ci('leaf2'), np.where(shoot, ci('leaf4'), ci('teal2')))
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
    # the city ground: worn cobbles
    city = M['city'] & ~M['water']
    G[city] = ci('stone3')
    # water bodies
    cd = M['coast_d']
    sea = M['sea']
    band = cd + 3.5 * noise((H, W), 9, 41) + 2 * noise((H, W), 3, 42)
    seac = np.where(band < 3, ci('teal3'), np.where(band < 9, ci('teal2'), np.where(band < 22, ci('water2'),
                                                                                    np.where(band < 44, ci('water1'),
                                                                                             ci('water0')))))
    G[sea] = seac[sea]
    riv = M['river'] | M['eel'] | M['stream']
    rcore = riv & (M['water_d'] >= 0)
    G[rcore] = ci('water1')
    # the river is darker and deeper in the middle, lighter over its shallow edges
    inner = riv & (np.minimum(M['gr_d'], M['eel_d']) < np.where(M['river'], M['gr_w'] * 0.22, 0.8))
    G[inner] = ci('water0')
    shallow = riv & edge_of(riv)
    G[shallow] = ci('water2')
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
    rock = mount & ((sharp_s & ((slope + 0.25 * nz > 0.55) | (hs > 20 + 6 * nz2)))
                    | (~sharp_s & (hs > 40 + 5 * nz2) & (slope > 0.5)))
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
    base[grass] = ci('leaf3')
    base[grass & (hs > 26 + 5 * nz2) & sharp_s] = ci('sage4')
    base[rock] = ci('rock3')
    base[rock & (hs < 14 + 4 * nz2)] = ci('rock2')
    base[snow] = ci('snow3')
    vr = _sample(M['volcano_r'], D, xs)
    base[volc] = ci('basalt4')
    base[volc & (vr > VOLCANO['R'] * 0.80) & (nz2 > -0.25)] = ci('ashsoil4')
    m = base >= 0
    out[m] = stepi(base[m], stp[m])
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
