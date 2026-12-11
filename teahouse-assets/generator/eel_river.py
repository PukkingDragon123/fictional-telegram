"""The Eel River: a wide, scrolling scene of the mountain river the guardian eel keeps.

The Eel River comes out of a cave high in the mountains and runs down a rocky gorge to the Great River.
Here it rushes white between mossy boulders and over a line of stepping stones, then drops in two
steps over ledges of bedded rock into a deep, calm emerald pool - the guardian's pool - and runs on
through more rapids. A small stone shrine with offerings stands on a rock by the pool, a sacred rope
with paper streamers is slung between two standing rocks at its outflow, and prayer beads hang from
the old pine that leans over the falls. A red maple overhangs the falls, a willow trails its strands
over the far bank, dragonflies hover, leaves glide on the breeze and ride the current, mist rises off
the plunge and sunbeams slant through the gorge.

Planes (each tiles every TW = 1280 px and moves at its own rate against the camera; mist and leaves
also drift on their own). Back to front:

  sky       0     clear blue, a glow where the sun stands off the top left, soft clouds (screen-fixed)
  far       .05   blue ranges in clear planes; the cave mouth high on the tallest, the young river
                  spilling out of it in a thread of white
  ridges    .14   forested ridges, conifer tips on the crests
  mist_far  .14   a bank of mist at their feet (drifts)
  mid       .32   the gorge's far wall: a forest of cedar spires, broadleaves, red maples, pines and
                  bamboo, four rows deep; jointed rock walls with moss
  mist_mid  .32   mist along its foot (drifts)
  bank      .6    the far bank: earth, boulders at the waterline, reeds, the turfed brow with ferns,
                  bushes, flowers and trailing roots, a tree of each kind along it (pine, broadleaf,
                  green and red maple, willow, bamboo); the waterfall's cliff of stacked ledges
  river     .6    the water, 32 frames (below): a torrent - streaked current lines, white water churning
                  and boiling, standing waves, V-wakes and foam trails behind every rock, whirlpools at
                  the pool's edges - round a calm deep pool
  school    .6    a school of small fish running downstream under the surface along the pool's near side,
                  parting round the rocks, flashing as they turn (a sprite, SCHOOL_T = 192 frames)
  floaters  .6    willow leaves letting go of the strands, landing with a ring and riding the current
                  down their streamline (a sprite, FLOAT_T = 192 frames, one per tick)
  rocks     .6    rocks standing in the river, the sacred pair and their rope, the stepping stones, the
                  near shingle with its plants, the shrine on its rock with cairns, two old pines, the maple
  spray     .6    foam collars and pillows at every rock, spray, the falls' mist and its rainbow, glints on wet
                  stone, the streamers and beads stirring (32 frames)
  life      .6    dragonflies (32 frames)
  mist_low  .6    wisps of mist over the water (drifts)
  front     1.0   near rocks and ferns, in shade
  leaves    .8    maple and willow leaves gliding, turning edge-on and over (32 frames, drifts)
  shafts    0     sunbeams slanting through the gorge (32 frames, screen-fixed)

Then the light pass (ash_forest.shade / wide_shader.glsl with LOOK): rays from the open sky, glow, a cool
vignette.

How the water is made. The river is solved as depth-averaged potential flow on the pixel grid
(solve_flow): a stream function between the banks with every rock as a wall, shallow and fast in the
rapids, deep and slow in the pool. Travel time down each streamline (travel_time) is scaled so every
streamline crosses the tile in a whole number of loops; everything that rides the current is drawn in
(streamline, travel time - frame) coordinates, so it moves at the water's own speed, bends round the
rocks, stretches where the river speeds up, and closes seamlessly over the loop and the tile's seam:
current lines, foam (shed by the rocks and the white water and carried downstream, thinning out),
lapping lines and glints. Standing waves sit still in the rapids while the water runs through them;
eddies turn behind the rocks; the waterfall falls with gathering speed in strands, bursts on its shelf
and boils in the pool; the pool mirrors the cliff and the falls through ripples and rings. Rocks are
faceted solids (planes tangent to an ellipsoid, lit top-left, one tone per plane) with ridge lights,
cracks, lichen, moss cushions, wet dark bands and a selective outline.

How the plants are made. Every leaf is a leaf: hand-pixelled stamps (LEAF_ART: five-pointed maple leaves
of 9, 7 and 5 px, a willow slip) and pointed ovals, turned by scale2x and resampled, each split down its
midrib into a lit and a shaded half and dropped on a one-pixel shadow. Crowns are clusters of them laid
dark to light - a banded heart, whole leaves spaced round the rim catching the light, darker ones hanging
below (leaf_mosaic, leaf_mass) - on limbs that show between the clusters. Pines are shelves of needle
tufts (needle_tuft, pine_pad): lit on top, dark beneath, sky between the pads. Ferns have paired pinnae
down each frond, reeds and grasses single tapering blades, bamboo ringed culms with fans of blades, the
willow a crown of slim leaves trailing strands set with leaves. All ramps are the pack's (pixel.RAMPS,
ash_palette).

scene.json carries the spots the river's creatures need: eel_pool [x, y, w] (clear deep water in the
river plane, its surface at y), water_line_y, fish_jump [x, y] (a gap in the rapids), and the river's
bank lines.

    python3 eel_river.py [OUT_DIR] [--no-video]      # planes, scene.json, stills, GIF, video, page
"""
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
    'ermtn':   [(52, 70, 116), (64, 88, 138), (82, 110, 160), (106, 136, 182), (136, 164, 204), (170, 194, 224),
                (204, 220, 238)],
    'erridge': [(30, 56, 72), (40, 72, 84), (54, 90, 98), (72, 112, 114), (98, 136, 134), (130, 164, 158)],
    'erstone': [(22, 22, 34), (34, 34, 48), (50, 50, 64), (70, 68, 82), (94, 90, 102), (122, 116, 124),
                (152, 144, 146), (184, 174, 168), (214, 204, 190), (238, 230, 212)],
    'erslate': [(18, 24, 34), (28, 36, 50), (40, 52, 66), (56, 70, 84), (76, 92, 104), (100, 116, 126),
                (128, 142, 148), (160, 172, 172), (192, 200, 194), (222, 226, 214)],
    'erwet':   [(18, 24, 34), (26, 36, 48), (36, 50, 62), (50, 66, 78), (68, 86, 96), (92, 112, 118), (124, 146, 146)],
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
    return np.array(RAMPS[name] if name in RAMPS else pixel.RAMPS[name], np.uint8)


def C(name, i):
    r = RAMPS[name] if name in RAMPS else pixel.RAMPS[name]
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
        I -= 0.08 * max(0.0, cyf - 0.6) / 0.4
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
        mossify(a, m, NRM, lam, seed + 7, moss, moss_ramp, top, hgt, drips=drips, dark=dark * 0.8)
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


def mossify(a, m, NRM, lam, seed, amount, ramp, top, hgt, drips=True, zone=None, dark=0):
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
        base = (1.6 + 2.8 * float(lam[yc, xc]) if m[yc, xc] else 2.6) - dark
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
        if rng.random() < 0.012 and cy < top + hgt * 0.5:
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
            if lam[min(h - 1, y + 1), x] > 0.55:
                continue                                    # no strands down the sunlit faces
            ln = 1 + int(h2(seed + 6, x) * 4)
            for k in range(1, ln + 1):
                if y + k < h and m[y + k, x]:
                    a[y + k, x, :3] = mr[max(0, 2 - k // 2)]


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
RUSH = 2.6                           # how much faster than its solved speed the river runs: a torrent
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
    depth = (0.3 + 0.7 * np.sin(np.pi * q) ** 0.7) * (1.0 - 0.6 * rk + 8.0 * pk)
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
    src_rock = ndi.binary_dilation(F['rock'], np.ones((5, 9))) & F['wet']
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
            fo = np.maximum(fo * np.exp(-dt / 34.0), src)
            if sweep == 0:
                acc = acc + dt
                tau_l[x] = acc
                foam_l[x] = fo
            else:
                foam_l[x] = np.maximum(foam_l[x], fo)
    total = tau_l[0]
    T0 = max(1, round(np.median(total) / loop / RUSH)) * loop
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
        if rng.random() < 0.12:
            continue
        p = rng.randrange(L)
        for _ in range(rng.choice((1, 2, 2, 3))):
            ln = rng.randint(int(res * 3), int(res * 9))
            code = 1 if rng.random() < 0.62 else 2
            for k in range(ln):
                lut[j, (p + k) % L] = code
            p += ln + rng.randint(res * 2, res * 7)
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
    band = 0.55 * np.sin(2 * np.pi * (psi * 7.0 + 0.18 * np.sin(xx * (4 * np.pi / TW) + psi * 3)))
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


def _wrapop(fn, m, st, pad=4):
    """A morphology op on a mask that wraps round the tile's width."""
    return fn(np.pad(m, ((0, 0), (pad, pad)), mode='wrap'), st)[:, pad:-pad]


def water_frames(F, seed=11):
    """The river, N frames: still bands, then current lines and patches of foam that ride down the
    streamlines at the water's own speed (so they stream round the rocks), foam gathering on the
    crests of the standing waves in the rapids, lapping lines at the banks, glints. Returns RGBA frames
    over rows Y0..Y1 (tile width)."""
    psi, tau, speed, foam = F['psi'], F['tau'], F['speed'], F['foam']
    wet, rk, pk = F['wet'], F['rk'], F['pk']
    yy, xx = F['yy'], F['xx']
    lanes = 110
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
    white = rk * np.clip((speed - 1.6) / 1.3, 0, 1)
    foamk = np.clip(np.maximum(foam * 1.0 * (1 - 0.6 * pk), white * 0.62), 0, 1) * wet
    rough = np.clip(white * 1.4, 0, 1)                    # where the river tears itself white
    # the foam pattern: blobs drawn out along the flow, periodic in travel time
    NA, NB = 480, N * 8
    tex = ploop_noise(NA, NB, 24, 6, seed + 3, octaves=((1.0, 1), (0.5, 2), (0.2, 4)))
    tex2 = ploop_noise(NA, NB, 40, 10, seed + 4, octaves=((1.0, 1), (0.6, 2)))
    ai = np.clip((psi * NA).astype(int), 0, NA - 1)
    ai2 = (ai + 137) % NA
    # standing waves: foam gathers on crests fixed in space, in staggered trains across the rapids
    grp = np.clip((psi * 14).astype(int), 0, 13)
    off = np.array([h2(seed, g) for g in range(14)])[grp]
    Sw = 8.0                                     # divides the loop, so the crests close over the seam
    crest = np.cos(2 * np.pi * (tau / Sw + off)) * np.clip(white * 1.3, 0, 1)
    trough = wet & (crest < -0.55) & (white > 0.3)
    glint_zone = wet & (((psi > 0.03) & (psi < 0.32) & (pk < 0.5)) | (white > 0.35) |
                        ((pk > 0.5) & (hgrid(xx // 8, yy // 4, 21) > 0.82) & (base >= 3))) & (dfar > 3)
    pool_edge = wet & (pk > 0.3) & ((dnear < 30) | ((dfar > 3) & (dfar < 14)))
    frames = []
    for f in range(N):
        idx = base.copy()
        idx = np.where(trough, np.maximum(idx - 1, 1), idx)
        slot = (((tau - f) % N) * res).astype(int) % (N * res)
        code = lut[lane, slot]
        moving = speed > 0.5
        fastl = rough > 0.25
        idx = np.where(thin & moving & (code == 1), np.minimum(idx + np.where(fastl, 2, 1), 9), idx)
        idx = np.where(thin & moving & (code == 2), np.minimum(idx + np.where(fastl, 3, 2), 9), idx)
        streak = thin & fastl & (code == 2)                       # white streaks torn along the current
        # caustics: a net of light shimmering over the shallow bed by the near shore
        ph = 2 * np.pi * f / N
        cz = (dnear < 14) & (dnear > 1.5) & wet
        kx = 2 * np.pi / TW                                      # whole cycles across the tile, so it tiles
        cv = np.abs(np.sin(xx * kx * 43 + yy * KY * 0.13 + ph) + np.sin(xx * kx * -35 + yy * KY * 0.19 - 2 * ph) +
                    np.sin(xx * kx * 14 - yy * KY * 0.23 + ph * 3))
        caus = cz & (cv < 0.22) & (hgrid(xx // 3, yy, 5) < 0.85 - dnear / 20.0)
        cv2 = np.abs(np.sin(xx * kx * 61 + yy * KY * 0.17 - ph) + np.sin(xx * kx * -47 + yy * KY * 0.25 + 2 * ph) +
                     np.sin(xx * kx * 23 - yy * KY * 0.31 - ph * 3))
        caus |= pool_edge & (cv2 < 0.2)                           # the sun's net on the pool's shelving edges
        idx = np.where(caus, np.minimum(idx + 1, 8), idx)
        rgb = WR[idx]
        fv = tex[ai, slot]
        slot2 = (((2 * tau - f) % N) * res).astype(int) % (N * res)       # churn: foam lagging at half speed
        fv = np.where(rough > 0.3, np.maximum(fv, tex2[ai2, slot2] * (0.6 + 0.26 * rough)), fv)
        thr = 1.0 - foamk * 0.66 - np.clip(crest, 0, 1) * 0.12
        fm = wet & (fv > thr)
        fm = _wrapop(ndi.binary_opening, fm, np.ones((2, 3))) | (wet & (fv > thr + 0.16))
        fm = _wrapop(ndi.binary_closing, fm, np.ones((1, 3))) & wet
        core = fm & (fv > thr + 0.1)
        core = _wrapop(ndi.binary_opening, core, np.ones((1, 2)))
        top = core & ~np.roll(core, 1, 0)
        calm = (white < 0.15)[..., None]
        rgb = np.where(fm[..., None], np.where(calm, FR[1], FR[2]), rgb)
        rgb = np.where(core[..., None], np.where(calm, FR[2], FR[3]), rgb)
        rgb = np.where(top[..., None], np.where(calm, FR[3], FR[4]), rgb)
        under = np.roll(fm, 1, 0) & ~fm & wet
        rgb = np.where(under[..., None], WR[np.maximum(idx - 1, 1)], rgb)
        rgb = np.where((streak & ~fm)[..., None], FR[2], rgb)
        # lapping lines along the banks
        lap_f = (dfar >= 2.5) & (dfar < 3.5) & (((tau - f) % 8) < 5)
        lap_n = (dnear >= 0) & (dnear < 1.2) & (((tau - f) % 8) < 4.6)
        rgb = np.where(lap_f[..., None], WR[6], rgb)
        rgb = np.where(lap_n[..., None], FR[3], rgb)
        # glints: short sparks that live a few frames
        gx = xx // 2
        life = np.floor((f + hgrid(gx, yy, seed + 7) * N) / 3)
        gl = glint_zone & (hgrid(gx, yy, life + seed) > 0.985) & ~fm
        sun = R('erlight')
        rgb = np.where(gl[..., None], np.where((hgrid(gx, yy, life + 3) > 0.5)[..., None], sun[1], FR[4]), rgb)
        a = np.zeros(psi.shape + (4,), np.uint8)
        a[..., :3] = rgb
        a[..., 3] = np.where(F['water'], 255, 0)
        frames.append(a)
    return frames


# ---------------------------------------------------------------- plants: leaves you can count
# Every plant is built from its own leaves - tufts of pine needles, five-pointed maple leaves, pointed
# ovals, willow slips, bamboo blades, fern pinnae, grass blades - laid dark to light, so the lit leaves
# sit over the shaded ones and the outermost stick out past the silhouette. Light from the upper left;
# each species keeps to its own ramp; the near ones get a selective outline.
L2 = (-0.6, -0.8)                     # toward the light, on screen

LEAF_ART = {                          # '#' leaf, 'v' stalk and midrib; tip up
    'maple9': ['....#....',
               '...###...',
               '#..###..#',
               '.###v###.',
               '..##v##..',
               '.###v###.',
               '##..v..##',
               '....v....',
               '....v....'],
    'maple7': ['...#...',
               '#.###.#',
               '.##v##.',
               '..#v#..',
               '##.v.##',
               '...v...'],
    'maple5': ['..#..',
               '#.#.#',
               '.###.',
               '##v##',
               '..v..'],
    'willow': ['....#',
               '...##',
               '..##.',
               '.##..',
               '#v...',
               'v....'],
}
_LEAF = {}


def _scale2x(m):
    h, w = m.shape
    p = np.pad(m, 1)
    A, B, C_, D = p[:-2, 1:-1], p[1:-1, 2:], p[1:-1, :-2], p[2:, 1:-1]          # up, right, left, down
    o = np.zeros((h * 2, w * 2), bool)
    o[0::2, 0::2] = np.where((C_ == A) & (C_ != D) & (A != B), A, m)
    o[0::2, 1::2] = np.where((A == B) & (A != C_) & (B != D), B, m)
    o[1::2, 0::2] = np.where((D == C_) & (D != B) & (C_ != A), C_, m)
    o[1::2, 1::2] = np.where((B == D) & (B != A) & (D != C_), D, m)
    return o


def _turn(m, ang, sx=1.0, thr=0.45):
    """Turn a small pixel mask by ang (and squash it across by sx, a leaf tilting edge-on) the way a pixel
    artist would: smooth it up 8x (scale2x thrice), turn that, take each 8x8 block's majority."""
    big = _scale2x(_scale2x(_scale2x(m)))
    h, w = big.shape
    n = int(max(h, w) * 1.5 / 8) + 2
    S = n * 8
    ys, xs = np.mgrid[0:S, 0:S] + 0.5
    X, Y = xs - S / 2, ys - S / 2
    ca, sa = math.cos(-ang), math.sin(-ang)
    u = (X * ca - Y * sa) / max(sx, 1e-3) + w / 2
    v = X * sa + Y * ca + h / 2
    ix, iy = np.floor(u).astype(int), np.floor(v).astype(int)
    ok = (ix >= 0) & (ix < w) & (iy >= 0) & (iy < h)
    r = np.zeros((S, S), bool)
    r[ok] = big[iy[ok], ix[ok]]
    return r.reshape(n, 8, n, 8).mean((1, 3)) > thr


def _oval_mask(L, W, ang):
    """A pointed oval leaf on a short stalk, tip toward ang (0 = up)."""
    Rr = L + 2
    ys, xs = np.mgrid[-Rr:Rr + 1, -Rr:Rr + 1].astype(float)
    ax, ay = math.sin(ang), -math.cos(ang)
    al = xs * ax + ys * ay
    ac = xs * -ay + ys * ax
    t = np.clip(al / L, 0, 1)
    half = W * np.sin(np.pi * np.clip(0.12 + t * 0.92, 0, 1)) ** 1.1
    m = (al >= -0.4) & (al <= L + 0.25) & (np.abs(ac) <= half + 0.3)
    v = m & (np.abs(ac) < 0.5) & (t < 0.3)
    return m, v


def leaf_cells(kind, ang=0.0, flip=False, sx=1.0):
    """The pixels of one leaf about its middle: [(dx, dy, side)], side +1 on the half toward the light, -1
    on the half away, 0 between, -2 along the stalk and midrib. ang turns it (0 = tip up), sx < 1 tilts
    it toward edge-on. Kinds: the LEAF_ART shapes, or 'ovalN' (a pointed oval N px long)."""
    q = int(round(ang / (math.pi / 16))) % 32
    sxq = max(1, int(round(min(1.0, abs(sx)) * 6))) / 6
    key = (kind, q, bool(flip), sxq)
    if key in _LEAF:
        return _LEAF[key]
    a_ = q * math.pi / 16
    if kind.startswith('oval'):
        L = int(kind[4:])
        M, V = _oval_mask(L, max(0.9, L * 0.26) * sxq, a_)
        if flip:
            M, V = M[:, ::-1], V[:, ::-1]
    else:
        art = LEAF_ART[kind]
        m = np.array([[c != '.' for c in r] for r in art])
        v = np.array([[c == 'v' for c in r] for r in art])
        if flip:
            m, v = m[:, ::-1], v[:, ::-1]
        if q == 0 and sxq == 1:
            M, V = m, v
        else:
            M = _turn(m, a_, sxq)
            if M.sum() < 3:                                     # edge-on and thin: keep a sliver
                M = _turn(m, a_, sxq, thr=0.2)
            V = _turn(v, a_, sxq, thr=0.3) & M
    ys, xs = np.nonzero(M)
    cy, cx = ys.mean(), xs.mean()
    rad = max(1.0, float(np.hypot(ys - cy, xs - cx).max()))
    out = []
    for y, x in zip(ys, xs):
        d = ((x - cx) * L2[0] + (y - cy) * L2[1]) / rad
        side = -2 if V[y, x] else (1 if d > 0.1 else (-1 if d < -0.22 else 0))
        out.append((int(x - round(cx)), int(y - round(cy)), side, d))
    _LEAF[key] = out
    return out


def _tone(rr, t):
    return rr[int(min(len(rr) - 1, max(0, round(t))))]


def draw_leaf(a, x, y, cells, tone, rr, wrap=False, back=False, edge=None, flat=False):
    """Lay one leaf: its lit half a step up, its shaded half a step down, the midrib a step down (the
    underside, `back`, flatter and a step darker). `edge` first lays the leaf's shadow a pixel down and
    right in that tone, so it stands off the leaves beneath it."""
    p = putw if wrap else put
    if edge is not None:
        for dx, dy, s, d in cells:
            p(a, x + dx + 1, y + dy + 1, _tone(rr, edge))
    for dx, dy, s, d in cells:
        if back:
            t = tone - (0 if s > 0 else 1)
        elif flat:
            t = tone + (1 if d > 0.5 else (-1 if (d < -0.45 or s == -2) else 0))
        else:
            t = tone + (s if s > -2 else -1)
        p(a, x + dx, y + dy, _tone(rr, t))


def leaf_mosaic(a, cx, cy, rx, ry, rr, rng, kind='maple9', base=3.0, gap=6.0, droop=0.3, wrap=False):
    """A cluster of big leaves you can count: a heart of leaves in three bands of light (lit upper left, deep
    red lower right); round it, whole leaves spaced a leaf apart and turned outward, so each shows all its
    points against the sky, the ones at the upper left catching the sun; a few whole leaves lit on its
    face; a few hanging dark beneath. Each leaf stands off what is behind it by a pixel of shadow."""
    p = putw if wrap else put
    k_in = 0.66

    def lam_at(u, v):
        return -0.56 * u - 0.66 * v + 0.5 * math.sqrt(max(0.0, 1 - u * u - v * v))
    for Y in range(int(cy - ry * k_in) - 1, int(cy + ry * k_in) + 2):
        for X in range(int(cx - rx * k_in) - 1, int(cx + rx * k_in) + 2):
            u, v = (X + 0.5 - cx) / (rx * k_in), (Y + 0.5 - cy) / (ry * k_in)
            ang = math.atan2(v, u)
            if u * u + v * v <= (1 + 0.12 * math.sin(ang * 7 + cx)) ** 2:
                lam = lam_at(u * 0.9, v * 0.9)
                t = base + (1 if lam > 0.4 else (0 if lam > -0.1 else -1)) - (1.2 if v > 0.75 else 0)
                p(a, X, Y, _tone(rr, t))
    leaves = []
    lw = len(LEAF_ART[kind][0]) if kind in LEAF_ART else max(3, int(kind[4:]) - 1)
    per = math.pi * (rx + ry)
    n = max(5, int(per / (lw * 1.12)))
    for i in range(n):
        th = 2 * math.pi * (i + rng.uniform(-0.15, 0.15)) / n
        u, v = math.cos(th), math.sin(th)
        lam = lam_at(u * 0.8, v * 0.8)
        if v > 0.5:
            if rng.random() < 0.5:
                leaves.append((base - 1.5, cx + u * rx * 0.8, cy + v * ry * 0.95, math.pi + u * 0.5))
            continue
        t = base + 1.8 * lam + 0.4 + rng.uniform(-0.25, 0.25)
        ang = max(-0.6, min(0.6, math.atan2(u * rx, -v * ry) * 0.6))
        leaves.append((t, cx + u * rx * 0.86, cy + v * ry * 0.86, ang))
    for _ in range(max(1, int(rx * ry / (lw * lw * 1.6)))):
        u, v = rng.uniform(-0.55, 0.15), rng.uniform(-0.55, 0.2)
        leaves.append((base + 1.5 + rng.uniform(-0.2, 0.3), cx + u * rx, cy + v * ry, rng.uniform(-0.5, 0.5)))
    leaves.sort(key=lambda l: l[0])
    for t, X, Y, ang in leaves:
        draw_leaf(a, int(round(X)), int(round(Y)), leaf_cells(kind, ang, rng.random() < 0.5), t, rr, wrap,
                  edge=t - 1.8, flat=True)


def leaf_mass(a, cx, cy, rx, ry, rr, rng, kind='maple7', rim=None, base=3.0, gap=3.0, inner=0.5, core=1.0,
              droop=0.3, wrap=False, shadow=True, edges=True):
    """A mass of leaves the way a pixel artist paints one: the body in three clean bands of light (lit at the
    upper left, dull at the lower right, a dark lip underneath); leaves all round the rim, turned outward
    and standing out past it in the band they sit in; inside, a few whole leaves catching the light on the
    lit side and a few deep ones in the shade - so it reads as leaves, not as noise. `inner` scales how
    many leaves show inside; `core` < 1 softens the dark lip."""
    p = putw if wrap else put
    rim = rim or kind

    def lam_at(u, v):
        return -0.56 * u - 0.66 * v + 0.5 * math.sqrt(max(0.0, 1 - u * u - v * v))

    def band(lam, v):
        if v > 0.72:
            return base - 1.0 - core
        return base + (1 if lam > 0.38 else (0 if lam > -0.12 else -1))
    h, w = a.shape[:2]
    if shadow:                                   # the mass's shadow on whatever is behind it
        for Y in range(int(cy - ry + 1), int(cy + ry + 3)):
            for X in range(int(cx - rx + 1), int(cx + rx + 3)):
                u, v = (X - cx - 1.5) / (rx * 0.9), (Y - cy - 2) / (ry * 0.9)
                Xi = X % w if wrap else X
                if u * u + v * v <= 1 and 0 <= Y < h and 0 <= Xi < w and a[Y, Xi, 3]:
                    p(a, X, Y, _tone(rr, base - 2.6))
    for Y in range(int(cy - ry), int(cy + ry) + 2):
        for X in range(int(cx - rx), int(cx + rx) + 2):
            u, v = (X + 0.5 - cx) / (rx * 0.9), (Y + 0.5 - cy) / (ry * 0.9)
            if u * u + v * v <= 1:
                p(a, X, Y, _tone(rr, band(lam_at(u, v), v)))
    leaves = []
    per = 2 * math.pi * math.sqrt((rx * rx + ry * ry) / 2)
    nrim = max(5, int(per / gap))
    for i in range(nrim):
        th = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / nrim
        u, v = math.cos(th), math.sin(th)
        lam = lam_at(u * 0.85, v * 0.85)
        if v > 0.55:                                  # under the mass a few leaves hang in its shade
            if rng.random() < 0.45:
                leaves.append((base - 1.4, cx + u * rx * 0.9, cy + v * ry * 0.92, math.atan2(u * 0.5, 1.0) + math.pi))
            continue
        t = band(lam, v * 0.85) + (0.6 if lam > 0.45 else 0) + rng.uniform(-0.2, 0.2)
        ang = math.atan2(u * rx, -v * ry)
        leaves.append((t, cx + u * rx * 0.97, cy + v * ry * 0.97, ang))
    sp = gap * 1.5
    y = cy - ry * 0.85
    row = 0
    while y < cy + ry * 0.7:
        x = cx - rx * 0.85 + (sp * 0.5 if row % 2 else 0)
        while x < cx + rx * 0.85:
            X, Y = x + rng.uniform(-1, 1), y + rng.uniform(-1, 1)
            u, v = (X - cx) / rx, (Y - cy) / ry
            if u * u + v * v < 0.62 and rng.random() < inner * 1.7:
                lam = lam_at(u, v)
                b = band(lam, v)
                if lam > 0.3:
                    leaves.append((b + 1.0, X, Y, rng.uniform(-0.6, 0.6)))     # catching the light
                elif lam > -0.12:
                    leaves.append((b + 0.01, X, Y, rng.uniform(-0.8, 0.8)))    # shown by their shaded halves
                elif rng.random() < 0.7:
                    leaves.append((b - 0.8, X, Y, rng.uniform(-0.8, 0.8)))     # deep in the shade
            x += sp
        y += sp * 0.8
        row += 1
    leaves.sort(key=lambda l: l[0])
    for t, X, Y, ang in leaves:
        k = rim if abs(X - cx) / rx + abs(Y - cy) / ry > 1.1 else kind
        draw_leaf(a, int(round(X)), int(round(Y)), leaf_cells(k, ang + droop * math.sin(ang), rng.random() < 0.5),
                  t, rr, wrap, edge=t - 1.6 if edges else None)


# ------------------------------------------------ pines
def needle_tuft(a, x, y, L, tone, rr, rng, wrap=False, fan=1.25, n=None):
    """A tuft of pine needles springing from (x, y): a dark knot where they meet, the needles fanning up and
    out, their tips a step lighter where they face the sun - each tuft a spiky fan, a row of them a comb of
    points."""
    p = putw if wrap else put
    n = n or max(5, int(L * 1.7))
    rc = L * 0.45
    for Y in range(int(y - rc - 1), int(y) + 1):
        for X in range(int(x - rc - 1), int(x + rc) + 2):
            if (X - x) ** 2 + ((Y - y) * 1.25) ** 2 <= rc * rc:
                p(a, X, Y, _tone(rr, tone - 1.0))
    for i in range(n):
        th = -math.pi / 2 + fan * (2 * (i + 0.5) / n - 1) + rng.uniform(-0.08, 0.08)
        ln = L * rng.uniform(0.9, 1.15) * (1 - 0.12 * abs(math.cos(th)))
        dx, dy = math.cos(th), math.sin(th)
        face = dx * L2[0] + dy * L2[1]
        steps = max(1, int(round(ln)))
        for j in range(int(rc * 0.6), steps + 1):
            f = j / steps
            t = tone + 0.9 * face + (0.8 if (f > 0.66 and face > -0.1) else 0) - (0.6 if f < 0.5 else 0)
            p(a, int(round(x + dx * j)), int(round(y + dy * j)), _tone(rr, t))
    p(a, int(round(x)), int(round(y)), _tone(rr, tone - 1.6))


def pine_pad(a, cx, cy, rx, ry, rr, rng, L=None, base=3.0, wrap=False):
    """One cloud-pad of a pine, flat beneath and domed above: a dark shelf with needle tips hanging from it;
    a back row of needle tufts along the top, lit; one or two rows in front, each a step darker - every tuft
    a spiky fan drawn over its neighbour's shaded side, so the pad reads as clusters of needles with a comb
    of lit points along its top and ends."""
    p = putw if wrap else put
    L = L or max(2.5, ry * 0.9)
    for X in range(int(cx - rx * 0.92), int(cx + rx * 0.92) + 1):        # the shelf beneath
        u = (X - cx) / rx
        yb = cy + ry * 0.5 * math.sqrt(max(0.0, 1 - u * u))
        for Y in range(int(round(cy - ry * 0.1)), int(round(yb)) + 1):
            p(a, X, Y, _tone(rr, base - 2.2 - 0.4 * u))
        if (X + int(cx)) % 2 == 0 and abs(u) < 0.85:
            for k in range(1, rng.randint(2, 3)):
                p(a, X, int(round(yb)) + k, _tone(rr, base - 2.5))
    nrow = 2 if ry < 5.5 else 3
    sp = L * 1.15
    for k in range(nrow):                                   # back (top) row first, the front rows over it
        fz = k / (nrow - 1)                                 # 0 top .. 1 front
        yrow = cy - ry * 0.5 + fz * ry * 0.85
        half = rx * (0.78 - 0.12 * fz)
        m = max(1, int(round(2 * half / sp)))
        for i in range(m + 1):
            u = -1 + 2 * i / m if m else 0.0
            X = cx + u * half + rng.uniform(-0.6, 0.6) + (sp * 0.5 if k % 2 else 0) * (1 if u < 0.9 else 0)
            Y = yrow + ry * 0.35 * u * u + rng.uniform(-0.6, 0.6) + L * 0.45
            t = base + 1.6 - 1.7 * fz - 0.5 * u + rng.uniform(-0.2, 0.2)
            needle_tuft(a, X, Y, L * rng.uniform(0.9, 1.1) * (1 - 0.2 * abs(u)), t, rr, rng, wrap)


def pine(w, h, base, path, pads, seed, limbs=(), r0=6.5, r1=2.0, L=None, ramp='erpine', outline_it=True):
    """An old pine: a twisting plated trunk, limbs, twigs out under every pad, and the pads themselves -
    clouds of needle tufts (big ones split into two or three lobes) - with the wood showing between them.
    Coordinates in the sprite."""
    a = blank(h, w)
    rng = random.Random(seed)
    rr = R(ramp)
    lines = [trunk(a, [base] + path, r0, r1, seed)]
    for i, lp in enumerate(limbs):
        lines.append(trunk(a, lp, max(1.6, r1 * 1.1), 0.8, seed + 10 + i, plates=False))
    allp = np.concatenate(lines)
    lobes = []
    for (cx, cy, rx, ry) in pads:
        # a twig from the nearest wood out under the pad, forking beneath it
        d = np.hypot(allp[:, 0] - cx, allp[:, 1] - (cy + ry * 0.3))
        sx, sy = allp[int(d.argmin())]
        ex, ey = cx + rng.uniform(-0.2, 0.2) * rx, cy + ry * 0.35
        if math.hypot(ex - sx, ey - sy) > 2:
            trunk(a, [(sx, sy), ((sx + ex) / 2, (sy + ey) / 2 + 1), (ex, ey)], max(1.0, r1 * 0.55), 0.6,
                  seed + int(cx), plates=False)
        for k in range(2 + int(rx > 12)):
            fx = cx + rx * rng.uniform(-0.75, 0.75)
            line(a, ex, ey, fx, cy + ry * rng.uniform(0.1, 0.4), C('erbark', 2))
        n = 1 if rx < 11 else (2 if rx < 17 else 3)
        if n == 1:
            lobes.append((cx, cy, rx, ry))
        else:
            for k in range(n):
                u = -1 + 2 * (k + 0.5) / n
                lobes.append((cx + u * rx * (1 - 1 / n) * 1.05 + rng.uniform(-1, 1),
                               cy + abs(u) * ry * 0.35 + rng.uniform(-1.2, 0.8),
                               rx / n * 1.35, ry * rng.uniform(0.85, 1.05)))
    for (cx, cy, rx, ry) in sorted(lobes, key=lambda l: (l[1], abs(l[0] - base[0]))):
        pine_pad(a, cx, cy, rx, ry, rr, rng, L=L)
    # the wood again where it runs between the pads

    if outline_it:
        a = outline(a)
    return clean(a)


# ------------------------------------------------ maples and broadleaves
def crown_of(rng, cx, cy, rx, ry, n, size, tiers=3, gap_k=0.35):
    """Clusters for a layered crown: tiers of leaf masses across an ellipse, with sky between the tiers."""
    out = []
    for i in range(n):
        tier = i % tiers
        v = -1 + 2 * (tier + 0.5) / tiers + rng.uniform(-0.12, 0.12)
        span = math.sqrt(max(0.05, 1 - v * v))
        u = rng.uniform(-1, 1) * span
        r = size * rng.uniform(0.75, 1.15) * (0.75 + 0.35 * span)
        out.append((cx + u * rx, cy + v * ry, r, r * rng.uniform(0.55, 0.7)))
    return out


def leafy_tree(w, h, base, path, clusters, seed, ramp='ermaple', kind='maple7', rim='maple9', base_t=3.0,
               gap=3.0, r0=4.0, r1=1.5, bark='erbark', plates=False, outline_it=True, inner=0.5, limbs=(), mosaic=False):
    """A tree of leaf masses on limbs: the trunk, a limb from it out to every cluster (so the wood shows
    between them), then the clusters from the shaded lower right to the lit upper left."""
    a = blank(h, w)
    rng = random.Random(seed)
    rr = R(ramp)
    P = trunk(a, [base] + path, r0, r1, seed, ramp=bark, plates=plates)
    for i, lp in enumerate(limbs):
        trunk(a, lp, max(1.2, r1 * 1.2), 0.6, seed + 10 + i, ramp=bark, plates=False)
    top = P[-1]
    for i, (cx, cy, rx, ry) in enumerate(clusters):
        k = int(np.clip(len(P) * rng.uniform(0.45, 0.95), 0, len(P) - 1))
        sx, sy = P[k] if cy > top[1] + 4 else top
        mx, my = (sx + cx) / 2, min(sy, cy) - abs(cx - sx) * 0.12
        trunk(a, [(sx, sy), (mx, my), (cx, cy + ry * 0.4)], max(1.0, r1 * 0.9), 0.7, seed + 20 + i, ramp=bark,
              plates=False)
    order = sorted(clusters, key=lambda c: -(c[0] * 0.6 + c[1] * 0.8))
    for i, (cx, cy, rx, ry) in enumerate(order):
        lam = -((cx - base[0]) / max(1.0, w / 2)) * 0.25 - ((cy - (h * 0.3)) / max(1.0, h)) * 0.3
        if mosaic:
            leaf_mosaic(a, cx, cy, rx, ry, rr, rng, kind=rim, base=base_t + lam, gap=gap)
        else:
            leaf_mass(a, cx, cy, rx, ry, rr, rng, kind=kind, rim=rim, base=base_t + lam, gap=gap, inner=inner)
    if outline_it:
        a = outline(a)
    return clean(a)


def maple(w, h, base, path, crown, seed, limbs=(), ramp='ermaple', near=True):
    """A Japanese maple: smooth grey-brown trunk and limbs, its crown in layered clusters of five-pointed
    leaves - crimson deep inside, flame-orange and gold on the leaves the sun catches at the rim."""
    a = leafy_tree(w, h, base, path, crown, seed, ramp=ramp, kind='maple7',
                   rim='maple9' if near else 'maple7', base_t=2.6, gap=5.2 if near else 4.0, r0=4.0 if near else 2.6,
                   r1=1.4, outline_it=False, inner=0.45, limbs=limbs, mosaic=True)
    return clean(outline(a))


# ------------------------------------------------ willow and bamboo
def willow(w, h, base, top, seed, ramp='sage', spread=34, reach=None):
    """A weeping willow leaning over the water: a gnarled trunk, limbs fanning up into a rounded crown of slim
    leaves, and from the crown's rim bundles of strands falling in a fountain - short over the trunk, long
    at the sides, a few pixels apart so you see between them - each strand a slim stem set alternately with
    narrow leaves slanting down and out, the back ones in shade, the front and left ones lit, the longest
    trailing toward the water at `reach`."""
    a = blank(h, w)
    rng = random.Random(seed)
    rr = R(ramp)
    bx, by = base
    tx, ty = top
    reach = reach or by
    trunk(a, [(bx, by), (bx + (tx - bx) * 0.35 + 2, by + (ty - by) * 0.5), (tx, ty)], 4.2, 2.0, seed)
    for i in range(5):
        u = -1 + 2 * i / 4
        trunk(a, [(tx, ty), (tx + u * spread * 0.4, ty - 8), (tx + u * spread * 0.8, ty - 12 + abs(u) * 6)], 1.6, 0.6,
              seed + i + 1, plates=False)
    cx, cy = tx, ty - 12
    rx, ry = spread, 13

    def strand(dst, depth, x0, y0, ln, drift):
        tone = 2.2 + depth * 2.4
        X = x0
        ph = rng.uniform(0, 6)
        for j in range(int(ln)):
            t = j / ln
            X += drift * (1 - t) + 0.12 * math.sin(j * 0.2 + ph)
            Y = y0 + j
            lit = 0.8 if X < tx - 3 else 0.0
            if j % 2 == 0 or t < 0.85:
                put(dst, round(X), round(Y), _tone(rr, tone - 0.9 + lit * 0.4))
            if j % 2 == 1 and t < 0.96:
                sd = 1 if (j // 2) % 2 else -1
                q_n = 2 if t < 0.8 else 1
                for q in range(1, q_n + 1):
                    put(dst, round(X + sd * q * 0.8), round(Y + q * 0.8 - 0.3),
                        _tone(rr, tone + lit + (0.6 if sd < 0 else -0.4) + (0.4 if q == 2 else 0)))
    bundles = []
    x = cx - rx * 0.97
    while x < cx + rx * 0.97:
        u = (x - cx) / rx
        y0 = cy + ry * 0.5 * math.sqrt(max(0.0, 1 - u * u)) + rng.uniform(-2, 1)
        L = (reach - y0) * (0.42 + 0.58 * abs(u) ** 0.8) * rng.uniform(0.7, 1.05)
        for k in range(rng.randint(1, 3)):
            d = rng.random()
            y1 = y0 - 1 - (rng.uniform(2, ry * 0.7) if d > 0.7 else 0)      # some drape over the crown's face
            bundles.append((d, x + k * rng.uniform(1.8, 3.2), y1, (L + y0 - y1) * rng.uniform(0.7, 1.0), u * 0.06))
        x += rng.uniform(4, 8)
    clus = [(cx + u * rx * 0.62, cy - ry * 0.1 + abs(u) * ry * 0.45 + rng.uniform(-1, 1), rx * 0.48, ry * 0.75)
            for u in (-1, -0.4, 0.3, 1)] + [(cx - 4, cy - ry * 0.45, rx * 0.5, ry * 0.6)]
    for (x_, y_, rx_, ry_) in sorted(clus, key=lambda c: -(c[0] * 0.6 + c[1] * 0.8)):
        leaf_mass(a, x_, y_, rx_, ry_, rr, rng, kind='oval4', rim='willow', base=3.3, gap=3.2, inner=0.5)
    a = clean(outline(a))
    back = blank(h, w)
    for st in sorted(bundles):          # strands are too fine to outline: the back ones hang behind the crown
        if st[0] < 0.45:
            strand(back, *st)
        else:
            strand(a, *st)
    paste(a, back, 0, 0, wrap=False, under=True)
    return a


def bamboo(w, h, xs, gy, seed, heights=(50, 80), leaf_ramp='leaf', culm_ramp='jade', thick=2, outline_it=True):
    """A stand of bamboo: culms rising in a slight curve, lit down their left side, ringed at every node; from
    the upper nodes, twigs carrying fans of long pointed blades that hang down and out - each blade one pixel
    at its stalk and tip, two across its middle (a lit upper edge, a shaded lower one)."""
    a = blank(h, w)
    rng = random.Random(seed)
    cr, lr = R(culm_ramp), R(leaf_ramp)
    fans = []
    for i, x in enumerate(xs):
        H_ = rng.uniform(*heights)
        lean = rng.uniform(-0.15, 0.15)
        arch = rng.choice((-1, 1)) * rng.uniform(4, 12)
        node = rng.uniform(7, 10)
        n = int(H_)
        for j in range(n):
            t = j / n
            X = x + lean * j + arch * t ** 2.2
            Y = gy - j
            wd = thick if t < 0.7 else 1
            nd = (j % node) < 1
            for k in range(wd):
                c = (4 if k == 0 else 2) if not nd else (5 if k == 0 else 1)
                put(a, round(X) + k, Y, cr[c])
            if nd and t > 0.45 and rng.random() < 0.4:
                for sd in ((-1, 1) if rng.random() < 0.4 else (rng.choice((-1, 1)),)):
                    ln = rng.uniform(3, 7) * (1.2 - t * 0.5)
                    ex, ey = X + sd * ln, Y - ln * 0.5
                    line(a, X, Y, ex, ey, cr[2])
                    fans.append((rng.random(), ex, ey, sd))
        fans.append((rng.random(), x + lean * n + arch, gy - n, rng.choice((-1, 1))))
    fans.sort()
    for depth, fx, fy, sd in fans:
        base_t = 1.5 + depth * 2.0
        nb = rng.randint(2, 4)
        for b in range(nb):
            s_ = sd if b < nb - 1 else -sd
            ang = math.radians(15 + 55 * b / max(1, nb - 1) + rng.uniform(-8, 8))
            L = rng.uniform(7, 11)
            dx, dy = s_ * math.cos(ang), math.sin(ang)
            nx, ny = -dy * s_, dx * s_
            if ny < 0:
                nx, ny = -nx, -ny
            for j in range(1, int(L) + 1):
                f = j / L
                X, Y = fx + dx * j, fy + dy * j + f * f * 1.2
                lit = 0.7 if s_ < 0 else 0.0
                put(a, round(X), round(Y), _tone(lr, base_t + lit + (0.6 if f > 0.3 else 0)))
                if 0.25 < f < 0.6:
                    put(a, round(X + nx), round(Y + ny), _tone(lr, base_t - 0.9))
    if outline_it:
        a = outline(a)
    return clean(a)


# ------------------------------------------------ ferns, grasses, reeds and shore plants
def fern(size, seed, ramp='erleaf', spread=1.0, droop=1.0, n=None, dark=0, crozier=None):
    """A fern: fronds arching up and out of a crown and bowing over at the tip. Each frond a dark rachis with
    pinnae in pairs every other pixel - short leaflets swept toward the tip, a pixel apart so you can count
    them - longest a third of the way out, shortening to the tip; the upper leaflets lit, the lower ones in
    the frond's own shade; the back fronds darker; sometimes a fiddlehead still curled at the crown."""
    rng = random.Random(seed)
    w = int(size * 3.0) + 10
    h = int(size * 1.35) + 8
    a = blank(h, w)
    bx, by = w / 2, h - 3
    rr = R(ramp)
    n = n or (rng.randint(5, 8) if size >= 16 else rng.randint(4, 6))
    fronds = []
    for i in range(n):
        ang = (-1 + 2 * (i + rng.uniform(0.25, 0.75)) / n) * (1.05 if size >= 16 else 1.2) * spread
        L = size * rng.uniform(0.85, 1.1) * (1 - 0.12 * abs(ang))
        fronds.append((rng.random(), ang, L))
    fronds.sort()
    lmax = 0.6 + size / 7.0
    for depth, ang, L in fronds:
        tone = 2.4 + depth * 2.2 - dark
        sgn = 1 if ang >= 0 else -1
        th, x, y = ang, bx, by
        pts = []
        steps = int(L)
        for k in range(steps):
            t = k / steps
            th += sgn * (1.7 * droop / steps) * max(0.0, t - 0.3) * 2.4
            x += math.sin(th)
            y -= math.cos(th)
            pts.append((x, y, th))
        for k in range(2, len(pts), 2):
            x, y, th = pts[k]
            t = k / len(pts)
            pl = max(1, int(round(lmax * math.sin(math.pi * min(1.0, 0.1 + t * 0.95)) * (1.1 - 0.5 * t))))
            tx, ty = math.sin(th), -math.cos(th)
            for side in (-1, 1):
                nx, ny = -ty * side, tx * side
                dx, dy = nx * 0.8 + tx * 0.6, ny * 0.8 + ty * 0.6
                upper = dy < -0.1 or (abs(dy) <= 0.1 and dx * sgn < 0)
                if not upper:
                    dy += 0.25 * droop
                ln = math.hypot(dx, dy)
                dx, dy = dx / ln, dy / ln
                for j in range(1, pl + 1):
                    c = tone + (1.0 if upper else -0.2) + (0.8 if (upper and j == pl) else 0)
                    put(a, round(x + dx * j), round(y + dy * j), _tone(rr, c))
        for (x, y, th) in pts:
            put(a, round(x), round(y), _tone(rr, tone - 1.2))
    if crozier if crozier is not None else (size >= 10 and rng.random() < 0.6):
        cx, cy = bx + rng.uniform(-3, 3), by - size * 0.4
        line(a, bx, by, cx, cy + 2, _tone(rr, 2.5 - dark))
        for (dx, dy, t) in ((0, 0, 3), (1, 0, 4), (1, 1, 3), (0, 1, 2), (-1, 1, 3), (-1, 0, 4), (-1, -1, 5),
                            (0, -1, 5), (1, -1, 4)):
            put(a, round(cx + dx), round(cy + dy), _tone(rr, t - dark))
        put(a, round(cx), round(cy), _tone(rr, 2 - dark))
    a = outline(a)
    return clean(a)


def tuft(hgt, seed, ramp='erleaf', n=None, lean=0.0, spread=1.0, tone=3):
    """A grass tuft: tapered blades from one base - two pixels wide low down (a lit edge and a shaded edge),
    one at the tip - the middle ones upright, the outer ones arching over; the back blades darker, the
    tips catching the sun."""
    rng = random.Random(seed)
    w = int(hgt * 2.0) + 8
    a = blank(hgt + 4, w)
    rr = R(ramp)
    n = n or rng.randint(8, 14)
    bx = w / 2
    blades = sorted([(rng.random(), rng.gauss(0, 0.45) * spread + lean) for _ in range(n)])
    for depth, ang in blades:
        ang = max(-1.1, min(1.1, ang))
        L = hgt * rng.uniform(0.6, 1.0) * (1 - 0.3 * abs(ang))
        bend = (0.4 + rng.random()) * (1 if ang >= 0 else -1) * 0.035
        t0 = tone - 1.0 + depth * 2.0
        x, y, th = bx + ang * 2 + rng.uniform(-1, 1), hgt + 2.0, ang * 0.55
        for k in range(int(L)):
            t = k / L
            c = t0 + (0.8 if t > 0.4 else 0) + (0.8 if t > 0.78 else 0)
            put(a, round(x), round(y), _tone(rr, c))
            if t < 0.4:
                put(a, round(x) + (1 if th <= 0.2 else -1), round(y), _tone(rr, c - 1.1))
            th += bend * (1 + 3 * t)
            x += math.sin(th)
            y -= math.cos(th)
    return a


def reeds(hgt, seed, n=None, ramp='erleaf', heads=0.0, iris=0.0, dark=0):
    """Reeds at the water's edge: tall tapered blades, nearly upright, a few snapped and hanging; feathery
    seed heads on some stems; now and then an iris."""
    rng = random.Random(seed)
    w = int(hgt * 1.2) + 12
    a = blank(hgt + 10, w)
    rr = R(ramp)
    n = n or rng.randint(6, 10)
    bx = w / 2
    for depth, i in sorted((rng.random(), i) for i in range(n)):
        L = hgt * rng.uniform(0.55, 1.0)
        th = rng.uniform(-0.28, 0.28)
        bend = rng.uniform(-0.02, 0.02) + 0.012 * (1 if th > 0 else -1)
        x, y = bx + rng.uniform(-4, 4), hgt + 8.0
        t0 = 1.8 + depth * 2.4 - dark
        snap = rng.random() < 0.18
        stem = rng.random() < heads
        for k in range(int(L)):
            t = k / L
            put(a, round(x), round(y), _tone(rr, t0 + (0.9 if t > 0.5 else 0)))
            if t < 0.5 and not stem:
                put(a, round(x) + 1, round(y), _tone(rr, t0 - 1))
            th += bend * (1 + 2 * t)
            x += math.sin(th)
            y -= math.cos(th)
            if snap and t > 0.65:
                for q in range(int(L * 0.3)):
                    put(a, round(x + q * 0.5 * (1 if th > 0 else -1)), round(y + q), _tone(rr, t0 - 0.4))
                break
        if stem and not snap:
            sd = 1 if th >= 0 else -1
            for q in range(5):                                       # a seed tassel, nodding
                X_, Y_ = x + sd * q * 0.45, y + q * 0.8 - 1
                put(a, round(X_), round(Y_), C('ersoil', (5 if q < 2 else 4) - dark))
                if 1 < q < 4:
                    put(a, round(X_) + sd, round(Y_), C('ersoil', 3 - dark))
        elif rng.random() < iris and not snap:
            for (dx, dy, cc) in ((0, -1, 3), (-1, 0, 2), (1, 0, 1), (0, 0, 2), (0, 1, 1), (-1, 1, 3), (1, -1, 3)):
                put(a, round(x) + dx, round(y) + dy, C('erviolet', cc - dark))
            put(a, round(x), round(y), C('eryellow', 2))
    a = outline(a)
    return clean(a)


def butterbur(w, seed, ramp='erleaf', n=None, dark=0, hmax=None):
    """Butterbur at the water's edge: big round leaves seen from a little above, wide and shallow, held up on
    stalks at different heights; each lit across its upper left, shaded at its lower right, veins fanning
    from the stalk's notch, the rim a little wavy; the back leaves lower and darker."""
    rng = random.Random(seed)
    hmax = hmax or int(w * 0.55)
    a = blank(hmax + 6, w + 6)
    rr = R(ramp)
    n = n or rng.randint(3, 5)
    items = []
    for i in range(n):
        r = rng.uniform(w * 0.16, w * 0.26)
        cx = 3 + w * (i + 0.5) / n + rng.uniform(-2, 2)
        cy = 3 + hmax - r * 0.75 - rng.uniform(0, hmax * 0.35)
        items.append((rng.random(), cx, cy, r))
    items.sort()
    for depth, cx, cy, r in items:
        base_t = 2.4 + 1.6 * depth - dark
        sx = cx + rng.uniform(-1.5, 1.5)
        for Y in range(int(cy), hmax + 5):                               # the stalk
            put(a, round(sx + (Y - cy) * 0.06), Y, _tone(rr, base_t - 0.8))
            if (Y - cy) < 3:
                put(a, round(sx + (Y - cy) * 0.06) + 1, Y, _tone(rr, base_t - 1.4))
        ry = r * 0.8
        for Y in range(int(cy - ry - 2), int(cy + ry + 2)):
            for X in range(int(cx - r - 2), int(cx + r + 2)):
                u, v = (X + 0.5 - cx) / r, (Y + 0.5 - cy) / ry
                ang = math.atan2(v, u)
                rim = 1 + 0.06 * math.sin(ang * 9 + cx)
                d2 = u * u + v * v
                if d2 > rim * rim:
                    continue
                if v > 0.35 and abs(u) < 0.1 * (1 + v):                 # the notch at the stalk
                    continue
                lam = -(u * 0.6 + v * 0.8)
                t = base_t + (1.0 if lam > 0.25 else (0.0 if lam > -0.4 else -1.0))
                if d2 > (rim - 0.18) ** 2 and v > 0:
                    t -= 0.9
                elif d2 > (rim - 0.14) ** 2 and lam > 0.25:
                    t += 0.7
                vein = (abs(math.sin((ang + 0.2) * 3.5)) < 0.12) and 0.12 < d2 < 0.7
                if vein:
                    t -= 0.9
                put(a, X, Y, _tone(rr, t))
    a = outline(a)
    return clean(a)


def shrub(w, h, seed, ramp='erleaf', kind='oval4', bias=0.0, flowers_=None):
    """A low bush: a mound of small leaf masses, each built from its leaves, with sky between some; an
    azalea or two in flower."""
    rng = random.Random(seed)
    a = blank(h + 8, w + 8)
    rr = R(ramp)
    items = []
    for _ in range(int(w * h / 70) + 2):
        rx = rng.uniform(4, max(4.5, min(w, h) * 0.55))
        cx = 4 + rng.uniform(rx, max(rx + 0.1, w - rx))
        cy = 4 + h - rng.uniform(rx * 0.5, max(rx * 0.6, h * 0.8))
        items.append((cx, cy, rx, rx * 0.72))
    for cx, cy, rx, ry in sorted(items, key=lambda c: -(c[0] * 0.6 + c[1] * 0.8)):
        leaf_mosaic(a, cx, cy, rx, ry, rr, rng, kind=kind, base=3.2 + bias)
    if flowers_:
        ys, xs = np.nonzero(a[..., 3])
        for _ in range(max(1, len(xs) // 40)):
            k = rng.randrange(len(xs))
            x, y = xs[k], ys[k]
            for (dx, dy, cc) in ((0, 0, 3), (1, 0, 2), (0, -1, 3), (-1, 0, 2), (0, 1, 1)):
                put(a, x + dx, y + dy, C(flowers_, cc))
    a = outline(a)
    return clean(a)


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
    if rx >= 15 and r['moss'] > 0.4:
        moss_px = [tuple(c) for c in RAMPS['ermoss']]
        tops = []
        for x in range(wc):
            col = np.nonzero(a[:, x, 3])[0]
            if len(col) and tuple(int(v) for v in a[col[0] + 1, x, :3]) in moss_px:
                tops.append((x, col[0] + 1))
        if tops:
            flowers(a, tops, seed + 3, kinds=('daisy', 'pink', 'bell'), n=int(rx / 9), wrap=False)
    return a, int(round(r['x'] - ox)), int(round(r['y'] - by))


# ---------------------------------------------------------------- the far bank and the waterfall's cliff
def bank_top(x):
    x = np.asarray(x, float)
    t = 2 * np.pi * x / TW
    return 176 + 6 * np.sin(2 * t + 1.0) + 4 * np.sin(5 * t + 0.3) + 2.5 * np.sin(11 * t + 2.0) + 1.5 * np.sin(23 * t)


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
            k = 3 if d < 0.1 else (2 if d < 0.35 else (1 if d < 0.7 else 0))
            if (y + int(3 * math.sin(x * (20 * math.pi / TW)))) % 7 == 0 and d > 0.1:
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
    # behind the notch: the upper gorge, set back and in shade, wooded, the river coming down it
    back = blank(hc, wc)
    BL = [dict(c=(cx - x0, cy - y0, -30), r=(rx, ry, 18), n=22, seed=230 + i, jit=0.1)
          for i, (cx, cy, rx, ry) in enumerate(((628, 62, 22, 16), (676, 58, 24, 18), (652, 48, 20, 14),
                                                (700, 104, 22, 34), (606, 100, 18, 30), (694, 72, 22, 20),
                                                (612, 70, 18, 18), (716, 140, 16, 30)))]
    bk = rock_sprite(BL, wc, hc, 0, 0, ramp='erslate', seed=231, moss=0.7, cracks=3, dark=2, lichen=0.2)
    paste(back, bk, 0, 0, wrap=False)
    rng = random.Random(233)
    items = [(652 - x0 + rng.uniform(-44, 44), 44 - y0 + rng.uniform(-12, 10), rng.uniform(5, 9), rng.uniform(4, 6),
              rng.uniform(-1.6, -0.6)) for _ in range(34)]
    lr = R('erleaf')
    for (cx, cy, rx, ry, sh) in sorted(items, key=lambda c: c[1]):
        leaf_mass(back, cx, cy, rx, ry, lr, rng, kind='oval4', rim='oval5', base=2.9 + sh * 0.5, gap=3.0)
    wr = R('erwater')
    for y in range(FALLS_TOP - 7, FALLS_TOP + 1):                    # the stream above the lip, glassy
        k = y - (FALLS_TOP - 7)
        half = 6 + k * 2.2
        for x in range(int(FALLS_X - half), int(FALLS_X + half) + 1):
            c = wr[7] if (x + y) % 9 < 2 else (wr[6] if k > 2 else wr[5])
            put(back, x - x0, y - y0, c)
    back = outline(back)
    paste(back, a, 0, 0, wrap=False)
    a = back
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


BANK_TREES = ((64, 'pine', 62), (160, 'broad', 40), (262, 'maple_g', 46), (372, 'willow', 58), (842, 'maple_r', 46),
              (950, 'broad', 36), (1004, 'pine', 70), (1122, 'bamboo', 62), (1262, 'maple_g', 40))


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
        rx = rng.uniform(8, 24)
        if 548 < x < 760:
            x += rx
            continue
        h = rx * rng.uniform(0.7, 1.2)
        wl = far_y(x) + rng.uniform(1, 4)
        placed.append((wl, x, rx, h))
        if rng.random() < 0.6:
            r2 = rng.uniform(6, 14)
            placed.append((bank_top(x) + rng.uniform(4, 12), x + rng.uniform(-8, 8), r2, r2 * 1.1))
        x += rx * rng.uniform(1.0, 1.8)
    placed.sort()
    for i, (wl, x, rx, h) in enumerate(placed):
        rr = dict(x=x, y=wl, rx=rx, h=h, seed=400 + i, kind='boulder' if rx > 9 else 'pebble',
                  ramp=rng.choice(('erstone', 'erslate')), moss=rng.uniform(0.4, 0.75))
        spr, sx, sy = river_rock(rr)
        paste(a, spr, sx, sy)
    for i, (x, rx, h, ramp) in enumerate(((118, 30, 46, 'erslate'), (318, 24, 34, 'erstone'), (896, 34, 52, 'erstone'),
                                          (1046, 22, 30, 'erslate'), (1196, 28, 40, 'erstone'))):
        rr = dict(x=x, y=far_y(x) + 3, rx=rx, h=h, seed=470 + i, kind='boulder', ramp=ramp, moss=0.5)
        spr, sx, sy = river_rock(rr)
        paste(a, spr, sx, sy)
        f = fern(rng.randint(9, 13), 480 + i)
        paste(a, f, x - f.shape[1] / 2 + rng.uniform(-rx * 0.4, rx * 0.4), sy + spr.shape[0] - h * 1.3 - f.shape[0] - 4)
    # reeds where the water meets the bank, between the stones
    for k in range(22):
        x = rng.uniform(0, TW)
        if 540 < x < 770:
            continue
        rd = reeds(rng.randint(12, 20), 600 + k, iris=0.15, dark=1)
        paste(a, rd, x - rd.shape[1] / 2, far_y(x) + 3 - rd.shape[0])
    # trees standing on the brow, breaking its line: each species in its own leaves
    for i, (x, kind, hgt) in enumerate(BANK_TREES):
        gy = bank_top(x) + 5
        trng = random.Random(500 + i)
        w_, h_ = (120, hgt + 44) if kind == 'willow' else (96, hgt + 26)
        bx, by = w_ // 2, h_ - 3
        if kind == 'pine':
            pads = []
            for k in range(5):
                u = k / 4.0
                pads.append((bx + trng.uniform(-16, 16) * (1 - u * 0.45), by - hgt * (0.4 + 0.58 * u),
                             trng.uniform(10, 15) * (1 - u * 0.35), trng.uniform(3.6, 4.8)))
            spr = pine(w_, h_, (bx, by), [(bx + trng.uniform(-4, 4), by - hgt * 0.5), (bx + trng.uniform(-8, 8), by - hgt)],
                       pads, 510 + i, r0=3.2, r1=1.2)
        elif kind == 'willow':
            reach = far_y(x) + 1 - (gy - by)
            spr = willow(w_, h_, (bx - 6, by), (bx + 4, by - hgt * 0.62), 540 + i, reach=reach)
        elif kind == 'bamboo':
            xs = [bx + trng.uniform(-12, 12) for _ in range(7)]
            spr = bamboo(w_, h_, sorted(xs), by, 550 + i, heights=(hgt * 0.7, hgt))
        else:
            if kind == 'broad':
                clus = crown_of(trng, bx, by - hgt * 0.64, hgt * 0.36, hgt * 0.22, 7, hgt * 0.2, tiers=2)
            else:                                       # maples: more, smaller tiers with sky between them
                clus = crown_of(trng, bx, by - hgt * 0.66, hgt * 0.42, hgt * 0.26, 10, hgt * 0.15, tiers=3)
            path = [(bx - 2, by - hgt * 0.4), (bx + 3, by - hgt * 0.62)]
            if kind == 'maple_r':
                spr = maple(w_, h_, (bx, by), path, clus, 520 + i, near=False)
            elif kind == 'maple_g':
                spr = leafy_tree(w_, h_, (bx, by), path, clus, 520 + i, ramp='erleaf', kind='maple7', rim='maple7',
                                 base_t=3.4, gap=4.4, r0=2.6, r1=1.0, mosaic=True)
            else:
                spr = leafy_tree(w_, h_, (bx, by), path, clus, 520 + i, ramp=trng.choice(('erleaf', 'jade')),
                                 kind='oval4', rim='oval5', base_t=3.3, gap=2.8, r0=2.8, r1=1.0)
        paste(a, spr, x - bx, gy - by)
    cl, cx, cy = falls_cliff()
    paste(a, cl, cx, cy)
    return a


# ---------------------------------------------------------------- foam round the rocks (spray plane) and eddies (river)
def local_speed(F, x, y, rx):
    yi = int(np.clip(round(y) - Y0, 0, Y1 - Y0 - 1))
    xs = [int(x + rx + k) % TW for k in range(2, 8)]
    v = [F['speed'][yi, xx] for xx in xs if F['wet'][yi, xx]]
    return float(np.mean(v)) if v else 0.5


def collars(F, rocks=RIVER_ROCKS, seed=41):
    """Where the river meets each rock: a pillow of foam piled against its upstream side that boils and
    climbs the rock, a collar round its front, breaking up downstream, a glassy bulge just outside it,
    and spray flicking off the pillow where the water runs fast. N RGBA frames (H, TW)."""
    FR = R('erfoam')
    WRc = R('erwater')
    frames = [blank(H, TW) for _ in range(N)]
    for ri, r in enumerate(rocks):
        cx, cy, rx = r['x'], r['y'], r['rx']
        ry = rock_ry(r)
        sp = local_speed(F, cx, cy, rx)
        fast = np.clip((sp - 0.6) / 2.2, 0, 1)
        big = np.clip(rx / 30.0, 0.3, 1.2)
        rng = random.Random(seed + ri)
        for f in range(N):
            a = frames[f]
            ph = 2 * np.pi * f / N
            # the front arc, upstream (theta 0, right) round the front (pi/2) to downstream (pi, left)
            for k in range(int(rx * 4) + 8):
                th = -0.35 + (np.pi + 0.5) * k / (rx * 4 + 7)
                up = max(0.0, math.cos(th))                       # 1 on the upstream side
                thick = 1.0 + (1.2 + 2.6 * fast) * big * up ** 1.5 + 0.8 * math.sin(th * 5 + ph * 2 + ri)
                thick *= 1.0 if th < 2.4 else (0.5 + 0.5 * (h2(ri, k // 3, f // 4) > 0.4))
                ex, ey = math.cos(th), max(0.0, math.sin(th)) if th >= 0 else math.sin(th) * 0.3
                x0 = cx + rx * ex
                y0 = cy + ry * ey
                for j in range(int(round(thick)) + 1):
                    X = x0 + ex * j * 0.9
                    Y = y0 + max(0.25, ey) * j * 0.55
                    c = FR[4] if j < thick * 0.5 else (FR[3] if j < thick - 0.5 else FR[2])
                    putw(a, round(X), round(Y), c)
                if th > 0.2 and th < 2.6 and big > 0.5:          # the glassy bulge outside it
                    X = x0 + ex * (thick + 1.2)
                    Y = y0 + max(0.25, ey) * (thick + 1.2) * 0.55
                    if h2(ri, k, 7) > 0.35:
                        putw(a, round(X), round(Y), WRc[7])
            # the pillow climbing the upstream face
            ph_h = (2 + 5 * fast) * big
            for k in range(int(ry * 2) + 3):
                yy_ = cy - ry * 0.4 + k * 0.6
                wob = 1.2 * math.sin(k * 1.7 + ph * 3 + ri)
                hh = ph_h * (1 - abs(k - ry) / (ry + 2)) + wob
                for j in range(int(max(0, hh))):
                    X = cx + rx * 0.92 - j * 0.35 + (k % 2)
                    Y = yy_ - j * 0.8
                    putw(a, round(X), round(Y), FR[4] if j > hh * 0.4 else FR[3])
            # boiling bubbles in the pillow
            for b in range(int(3 + 6 * fast * big)):
                kk = f + b * 7 + ri * 3
                life = kk % 8
                gen = (kk // 8) % (N // 8)
                bx = cx + rx * (0.95 + 0.25 * h2(ri, b, gen)) + life * 0.25
                by = cy + ry * (0.6 * h2(ri, b + 9, gen) - 0.2)
                if life < 6:
                    putw(a, round(bx), round(by), FR[4])
                    if life < 3:
                        putw(a, round(bx) + 1, round(by), FR[3])
            # spray flicked up off the pillow
            if fast > 0.12:
                for d in range(int(3 + 14 * fast * big)):
                    period = (8, 16)[d % 2]
                    t = ((f + d * 5 + ri * 2) % period) / period
                    dx = (0.5 + h2(ri, d) * 2.0) * t * 12 * big
                    dy = -(1.0 + h2(ri, d, 1) * 2.4) * 13 * big * t * (1 - t) * 2
                    X = cx + rx * 0.9 + 2 - dx * 0.4
                    Y = cy - ry * 0.2 + dy
                    if t < 0.92:
                        putw(a, round(X), round(Y), FR[4] if t < 0.5 else FR[3])
    return frames

def eff_speed(F):
    """How far the water really moves along x each frame (px), from the travel time."""
    if 'ueff' not in F:
        tau, wet = F['tau'], F['wet']
        d = np.abs(np.roll(tau, 1, 1) - tau)
        d = np.where(wet & (d > 1e-3) & (d < 60), d, np.nan)
        s_ = 1.0 / d
        s_ = np.where(np.isfinite(s_), s_, 0.0)
        F['ueff'] = ndi.uniform_filter(s_, 5) * wet
    return F['ueff']


def wakes(frames, F, rocks=RIVER_ROCKS, seed=45):
    """Downstream of every rock in running water: a V of broken foam lines opening from its flanks (the
    wake), and between them a trail of foam torn off the rock, both broken into dashes that run off at
    the water's speed. Drawn into the river frames (rows Y0..)."""
    FR = R('erfoam')
    tau, wet = F['tau'], F['wet']
    ny = wet.shape[0]
    for ri, r in enumerate(rocks):
        cx, cy, rx = r['x'], r['y'], r['rx']
        ry = rock_ry(r)
        sp = local_speed(F, cx, cy, rx)
        if sp < 0.6:
            continue
        fast = float(np.clip((sp - 0.6) / 2.0, 0, 1))
        big = float(np.clip(rx / 24.0, 0.35, 1.3))
        L = (16 + 46 * fast) * big + 8
        for f in range(N):
            a = frames[f]
            for side in (-1, 1):
                x0, y0 = cx - rx * 0.55, cy + side * ry * 0.95 + (1 if side > 0 else 0)
                for k in range(int(L)):
                    X = x0 - k
                    Y = y0 + side * k * (0.2 + 0.05 * fast) + 0.6 * math.sin(k * 0.4 + ri)
                    yi, xi = int(round(Y)) - Y0, int(round(X)) % TW
                    if not (0 <= yi < ny) or not wet[yi, xi]:
                        continue
                    u = k / L
                    if ((tau[yi, xi] - f) % 8) >= 5 - 2 * u or hgrid(xi // 2, yi, ri) < u * 0.7:
                        continue
                    a[yi, xi, :3] = FR[3] if u < 0.25 else (FR[2] if u < 0.6 else FR[1])
                    if fast > 0.4 and u < 0.4 and 0 <= yi + 1 < ny and wet[yi + 1, xi]:
                        a[yi + 1, xi, :3] = FR[1]
            # the trail torn off the rock, down the middle of the V
            for k in range(int(L * 1.3)):
                X = cx - rx * 0.8 - k
                for dy in (-1, 0, 1):
                    Y = cy + ry * 0.2 + dy + 1.2 * math.sin(k * 0.23 + ri * 1.7)
                    yi, xi = int(round(Y)) - Y0, int(round(X)) % TW
                    if not (0 <= yi < ny) or not wet[yi, xi]:
                        continue
                    u = k / (L * 1.3)
                    if ((tau[yi, xi] - f) % 16) >= 9 - 4 * u or hgrid(xi // 3, yi + dy, ri + 5) < 0.25 + u * 0.6:
                        continue
                    a[yi, xi, :3] = FR[2] if (dy == 0 and u < 0.5) else FR[1]
    return frames


def boils(frames, F, seed=47):
    """Boils: domes of water welling up from below - in the rapids and where the falls drive down into
    the pool - each a glassy light patch with a ring of foam spreading from it and drifting off on the
    current, again and again. Drawn into the river frames (rows Y0..)."""
    rng = random.Random(seed)
    WRc, FR = R('erwater'), R('erfoam')
    wet, rk = F['wet'], F['rk']
    ue = eff_speed(F)
    ny = wet.shape[0]
    clear = wet & ~ndi.binary_dilation(F['rock'], np.ones((7, 13)))
    spots = []
    ys, xs = np.nonzero(clear & (rk > 0.4))
    for _ in range(30):
        i = rng.randrange(len(ys))
        spots.append((xs[i], ys[i], rng.uniform(2.2, 4.5), rng.choice((8, 16))))
    for _ in range(12):                                              # under the plunge
        x = FALLS_X + rng.uniform(-70, 70)
        y = POOL_BACK + 7 + rng.uniform(0, 16) - Y0
        if 0 <= int(y) < ny and clear[int(y), int(x) % TW]:
            spots.append((int(x), int(y), rng.uniform(5, 10), 16))
    for (x, y, Rr, P) in spots:
        ph = rng.randrange(P)
        drift = max(0.3, float(ue[y, x % TW]))
        for f in range(N):
            t = ((f + ph) % P) / P
            cx = x - drift * t * P * 0.6
            r_ = Rr * (0.35 + 0.65 * t)
            a = frames[f]
            for yy_ in range(int(y - r_ * 0.5) - 1, int(y + r_ * 0.5) + 2):
                for xx_ in range(int(cx - r_) - 1, int(cx + r_) + 2):
                    if not (0 <= yy_ < ny):
                        continue
                    xi = xx_ % TW
                    if not clear[yy_, xi]:
                        continue
                    d = math.hypot((xx_ - cx) / r_, (yy_ - y) / (r_ * 0.45))
                    if d < 0.6 and t < 0.6:
                        a[yy_, xi, :3] = WRc[8] if d < 0.35 else WRc[7]
                    elif 0.75 <= d < 1.12 and h2(xi // 2, yy_, int(t * 4) + x) > 0.3 + t * 0.5:
                        a[yy_, xi, :3] = FR[3] if t < 0.4 else (FR[2] if t < 0.75 else FR[1])
    return frames


WHIRLS = [(474, 300, 15, 1), (862, 250, 13, -1), (536, 212, 11, 1), (790, 322, 10, 1), (430, 292, 10, -1)]


def whirlpools(frames, F, seed=49):
    """Whirlpools turning at the pool's edges, where the torrent shears past the still water: a dark
    funnel, and arms of foam and light coiling into it, once round each loop. Drawn into the river frames."""
    WRc, FR = R('erwater'), R('erfoam')
    wet = F['wet']
    ny = wet.shape[0]
    for wi, (x, y, Rr, sgn) in enumerate(WHIRLS):
        for f in range(N):
            a = frames[f]
            rot = sgn * 2 * math.pi * f / N
            for yy_ in range(int(y - Rr * 0.5) - 1, int(y + Rr * 0.5) + 2):
                for xx_ in range(int(x - Rr) - 1, int(x + Rr) + 2):
                    yi, xi = yy_ - Y0, xx_ % TW
                    if not (0 <= yi < ny) or not wet[yi, xi]:
                        continue
                    dx, dy = (xx_ - x) / Rr, (yy_ - y) / (Rr * 0.46)
                    d = math.hypot(dx, dy)
                    if d > 1:
                        continue
                    ang = math.atan2(dy, dx)
                    arm = math.cos(3 * (ang - rot) + sgn * 7.0 * math.log(d + 0.08))
                    if d < 0.2:
                        a[yi, xi, :3] = WRc[1] if d < 0.12 else WRc[2]
                    elif arm > 0.72 and d < 0.92:
                        a[yi, xi, :3] = FR[2] if d < 0.6 else FR[1]
                    elif arm < -0.6:
                        a[yi, xi, :3] = WRc[3] if d < 0.6 else WRc[4]
    return frames



def eddies(frames, F, rocks=RIVER_ROCKS, seed=43):
    """Behind each rock in running water: a dark hollow where the river curls back on itself, and
    pale foam lines turning in it (they go round once a loop). Drawn into the river frames."""
    WRc = R('erwater')
    FR = R('erfoam')
    for ri, r in enumerate(rocks):
        cx, cy, rx = r['x'], r['y'], r['rx']
        ry = rock_ry(r)
        sp = local_speed(F, cx, cy, rx)
        if sp < 0.7 or rx < 9:
            continue
        ex, ey = cx - rx * 1.05, cy + ry * 0.35
        er = rx * 0.55
        for f in range(N):
            a = frames[f]
            # the hollow
            for yy_ in range(int(ey - ry * 0.4), int(ey + ry * 0.9) + 1):
                for xx_ in range(int(ex - er * 1.3), int(cx - rx * 0.6)):
                    d = ((xx_ - ex) / (er * 1.3)) ** 2 + ((yy_ - ey) / (ry * 0.75)) ** 2
                    yi = yy_ - Y0
                    if d < 1 and 0 <= yi < a.shape[0] and F['wet'][yi, xx_ % TW]:
                        c = a[yi, xx_ % TW, :3]
                        if tuple(c) in [tuple(v) for v in WRc[3:]]:
                            k = [tuple(v) for v in WRc].index(tuple(c))
                            a[yi, xx_ % TW, :3] = WRc[max(1, k - 1)]
            # two curling lines, turning once per loop (counter-clockwise behind the rock)
            for arm in range(2):
                for k in range(14):
                    u = k / 13.0
                    ang = 2 * np.pi * f / N * (1 if (ri % 2) else 1) + arm * np.pi + u * 3.6
                    rr = er * (0.25 + 0.75 * u)
                    X = ex + rr * math.cos(ang)
                    Y = ey + rr * math.sin(ang) / KY * 1.2
                    yi = int(round(Y)) - Y0
                    xi = int(round(X)) % TW
                    if 0 <= yi < a.shape[0] and F['wet'][yi, xi] and u > 0.15:
                        a[yi, xi, :3] = FR[2] if u > 0.6 else FR[1]
    return frames


# ---------------------------------------------------------------- the waterfall
FALL_G = 1.3              # px per frame^2: how fast the falling water gathers speed


def _sheet_edges():
    """The falling sheets: (y_top, y_bot, x_left(y), x_right(y), gaps) for the upper and lower drop."""
    up = (FALLS_TOP + 2, FALLS_LEDGE + 2, lambda y: 633 - (y - FALLS_TOP) * 0.14 + 1.2 * math.sin(y * 0.3),
          lambda y: 671 + (y - FALLS_TOP) * 0.12 + 1.0 * math.sin(y * 0.27 + 1), [])
    lo = (FALLS_LEDGE + 6, POOL_BACK + 4, lambda y: 612 - (y - FALLS_LEDGE) * 0.22 + 1.5 * math.sin(y * 0.21),
          lambda y: 694 + (y - FALLS_LEDGE) * 0.2 + 1.5 * math.sin(y * 0.19 + 2),
          [])
    return [up, lo]


def falls_frames(seed=51):
    """The waterfall, N RGBA frames (H, TW): the river's glassy tongue curving over the lip, the sheet
    falling in strands that brighten and stretch as they speed up, its ragged edges shedding drops, the
    white burst where it lands on the shelf, the second, wider drop split by two knuckles of rock, and
    the boil where it plunges into the pool."""
    FR = R('erfoam')
    WRc = R('erwater')
    frames = [blank(H, TW) for _ in range(N)]
    rng = random.Random(seed)
    res = 4
    for ti, (yt, yb, xl, xr, gaps) in enumerate(_sheet_edges()):
        x_lo = int(min(xl(y) for y in range(yt, yb))) - 2
        x_hi = int(max(xr(y) for y in range(yt, yb))) + 3
        ncol = x_hi - x_lo
        # strands: a still pattern of brighter and darker columns
        strand = np.array([h2(seed + ti, x // 2) * 0.45 + h2(seed + ti + 5, x // 4) * 0.35 + h2(seed + ti + 9, x) * 0.2
                           for x in range(ncol)])
        strand = (strand - strand.min()) / (strand.max() - strand.min())
        lut = np.zeros((ncol, N * res), np.int8)
        for c in range(ncol):
            p = rng.randrange(N * res)
            for _ in range(rng.randint(2, 4)):
                ln = rng.randint(res * 1, res * 4)
                code = rng.choice((1, 1, 2, 3))
                for k in range(ln):
                    lut[c, (p + k) % (N * res)] = code
                p += ln + rng.randint(res * 2, res * 6)
        for f in range(N):
            a = frames[f]
            for y in range(yt, yb):
                d = y - yt + 2.5
                tf = math.sqrt(2 * d / FALL_G)                  # time since it left the lip
                spd = FALL_G * tf
                x0, x1 = xl(y), xr(y)
                for x in range(int(x0) - 1, int(x1) + 2):
                    c = x - x_lo
                    if not (0 <= c < ncol):
                        continue
                    # ragged edges: the sheet frays into falling drops at its sides
                    edge = min(x - x0, x1 - x)
                    if edge < 0:
                        continue
                    if edge < 1.5 and h2(c, y // 3, ((y - int(tf * 3)) // 4) + f // 2) < 0.45:
                        continue
                    gap = False
                    for gx, gw, gy in gaps:
                        u = (y - gy) / 26.0
                        if 0 < u < 1 and abs(x - gx) < gw * math.sin(math.pi * u ** 0.7) / 2:
                            gap = True
                    if gap:
                        continue
                    slot = int(((tf - f) % N) * res) % (N * res)
                    code = lut[c, slot]
                    v = strand[c]
                    top_rows = y - yt
                    if ti == 0 and top_rows < 6:
                        # the glassy tongue curling over the lip
                        k = 8 - top_rows // 2 if top_rows > 1 else 9
                        col = WRc[min(9, max(5, k - (1 if v < 0.35 else 0)))]
                        if top_rows == 0:
                            col = FR[3]
                        if code == 1 and top_rows > 2:
                            col = FR[2]
                    else:
                        bright = -0.05 + 0.8 * v + min(0.3, spd / 12.0)
                        if edge < 4:
                            bright -= 0.32 * (4 - edge) / 4
                        if code == 1:
                            bright += 0.35
                        elif code == 3:
                            bright -= 0.4
                        if bright > 0.85:
                            col = FR[4]
                        elif bright > 0.6:
                            col = FR[3]
                        elif bright > 0.38:
                            col = FR[2]
                        elif bright > 0.26:
                            col = FR[1]
                        elif bright > 0.12:
                            col = WRc[6]
                        else:
                            col = WRc[4]
                    a[y, x % TW, :3] = col
                    a[y, x % TW, 3] = 255
            # drops falling off the edges
            for dpi in range(10):
                side = -1 if dpi % 2 else 1
                period = (8, 16)[dpi % 2]
                t = ((f + dpi * 3) % period) / period
                y = yt + 6 + (yb - yt - 8) * (h2(seed, ti, dpi) * 0.5 + t * 0.55)
                if y >= yb:
                    continue
                xe = (xr(y) + 1.5 + t * 2.5) if side > 0 else (xl(y) - 1.5 - t * 2.5)
                putw(a, xe, y, FR[3] if t < 0.6 else FR[2])
                putw(a, xe, y - 1, FR[2])
    # the burst on the shelf and the boil in the pool: lumpy, churning, a crown of splash where it lands
    for f in range(N):
        a = frames[f]
        ph = 2 * math.pi * f / N
        for (cx, cy, rx, ry, k0) in ((652, FALLS_LEDGE + 3, 30, 4.5, 0), (653, POOL_BACK + 3, 60, 10.0, 1)):
            for y in range(int(cy - ry * 1.7), int(cy + ry) + 3):
                for x in range(int(cx - rx) - 4, int(cx + rx) + 5):
                    u, v = (x - cx) / rx, (y - cy) / ry
                    ang = math.atan2(v, u)
                    wob = 1 + 0.14 * math.sin(ang * 5 + ph * 2 + k0) + 0.09 * math.sin(ang * 11 - ph * 3)
                    rr = (u * u + (v if v > 0 else v / 1.5) ** 2) / (wob * wob)
                    if rr > 1.0:
                        continue
                    r1 = math.sqrt(rr)
                    churn = math.cos(ang * 7 + ph * 2 + k0) * math.cos(r1 * 11 - ph * 2) + \
                        0.6 * math.cos(ang * 13 - ph * 3) * math.cos(r1 * 17 - ph * 4 + 1)
                    fill = 1.05 - rr * 0.7 + 0.22 * churn
                    if fill < 0.4:
                        continue
                    col = FR[4] if fill > 0.78 else (FR[3] if fill > 0.6 else (FR[2] if fill > 0.48 else FR[1]))
                    if v > 0.6 and fill < 0.7:
                        col = FR[1]
                    a[y, x % TW, :3] = col
                    a[y, x % TW, 3] = 255
            # the crown: splash thrown up along the line where the sheet hits
            for x in range(int(cx - rx * 0.7), int(cx + rx * 0.7)):
                hh = 1.5 + 4.0 * max(0.0, math.sin(x * 0.61 + ph * 3 + k0)) * max(0.0, math.sin(x * 0.23 - ph * 2))
                hh *= 1 - abs(x - cx) / (rx * 0.8)
                for k in range(int(hh)):
                    Y = int(cy - ry * 0.9) - k
                    a[Y, x % TW, :3] = FR[4] if k < hh - 1 else FR[3]
                    a[Y, x % TW, 3] = 255
    return frames


def pool_fx(frames, F, bank, falls, seed=53):
    """The deep pool: it mirrors the cliff, the waterfall and the trees above it - clear near the back,
    fading toward you as you see down into the water - broken by the rings that spread from the falls
    and by slow ripples; rings of light run out across it. Drawn into the river frames."""
    WRc = R('erwater')
    FR = R('erfoam')
    yy, xx = F['yy'], F['xx']
    pk = F['pk']
    zone = F['wet'] & (pk > 0.02) & (xx > POOL[0] - 40) & (xx < POOL[1] + 40)
    ys, xs = np.nonzero(zone)
    Y = ys + Y0
    X = xs
    back = far_y(X)
    d = Y - back
    pal = np.concatenate([pal_of('erwater', lo=0, hi=9), pal_of('erslate', lo=0, hi=6), pal_of('ermoss', lo=0, hi=6),
                          pal_of('erfoam', lo=0, hi=4), pal_of('erwet', lo=0, hi=6), pal_of('ermaple', lo=0, hi=4),
                          pal_of('erpine', lo=0, hi=5)])
    cxf, cyf = FALLS_X, POOL_BACK + 8
    rdist = np.hypot((X - cxf) / 1.0, (Y - cyf) * KY * 1.1)
    for f in range(N):
        a = frames[f]
        src = bank.copy()
        fa = falls[f]
        m = fa[..., 3] > 0
        src[m] = fa[m]
        ph = 2 * np.pi * f / N
        # ripples: rows slide, more as you look closer; the falls' rings push them too
        ring = np.sin(rdist * 0.22 - ph * 3)
        dx = np.round(np.sin(Y * 0.8 + ph * 2 + X * 0.02) * np.clip(d * 0.04, 0.3, 1.6) + ring * 0.8).astype(int)
        sy = np.clip(2 * back - Y - 1 + np.round(ring * 0.6).astype(int), 0, H - 1).astype(int)
        sx = (X + dx) % TW
        refl = src[sy, sx]
        has = refl[:, 3] > 0
        k = np.clip(0.72 - d / 120.0, 0.12, 0.72) * pk[ys, xs] * np.clip((rdist - 40) / 70.0, 0.3, 1.0)
        k = np.where(has, k, 0)
        cur = a[ys, xs, :3].astype(np.float32)
        r3 = refl[:, :3].astype(np.float32) * np.array([0.78, 0.92, 0.95])
        mix = cur * (1 - k[:, None]) + r3 * k[:, None]
        # keep foam and glints on top of the reflection
        is_foam = (cur.min(1) > 150)
        q = quant_pal(mix[None], pal)[0]
        q = np.where(is_foam[:, None], cur.astype(np.uint8), q)
        a[ys, xs, :3] = q
        # rings spreading from the plunge, a light crest with a dark trough inside it
        rp = (rdist / 24.0 - f / N * 2) % 1.0
        fade = np.clip(1 - rdist / 200.0, 0, 1)
        brk = hgrid(np.floor(np.arctan2((Y - cyf) * KY, X - cxf) * 9), np.floor(rdist / 24.0 - f / N * 2) % 2, 3)
        crest = (rp < 0.05) & (rdist > 60) & (brk < fade * 1.2)
        trough = (rp > 0.94) & (rdist > 60) & (brk < fade * 1.2)
        cc = a[ys[crest], xs[crest], :3].astype(np.int32)
        a[ys[crest], xs[crest], :3] = np.clip(cc * 1.18 + 10, 0, 255).astype(np.uint8)
        tr = trough & ~crest
        cur2 = a[ys[tr], xs[tr], :3]
        a[ys[tr], xs[tr], :3] = (cur2.astype(np.int32) * 0.82).astype(np.uint8)
    return frames


# ---------------------------------------------------------------- the near shore
def near_shore(seed=61):
    """The shingle of the near bank (rocks plane): rounded river stones, small and close by the water,
    bigger toward you, in warm greys with a few slate-blue and rust ones, set in sandy gravel; darker
    and glinting where the water wets them."""
    rng = random.Random(seed)
    a = blank(H, TW)
    xs = np.arange(TW)
    edge = near_y(xs)
    yy, xx = np.mgrid[0:H, 0:TW]
    ground = yy >= edge[None, :] + 1
    gv = 0.4 + 0.35 * tnoise(xx, yy, 14, 5, seed)
    so = R('ersoil')
    gi = np.clip((3.0 + gv * 2.4).astype(int), 0, 6)
    a[ground, :3] = so[gi][ground]
    a[ground, 3] = 255
    stones = []
    for _ in range(1500):
        x = rng.uniform(0, TW)
        e = edge[int(x) % TW]
        y = rng.uniform(e - 1.5, H + 3)
        dd = np.clip((y - e) / max(1.0, H - e), 0, 1)
        r = rng.uniform(1.8, 3.0) + dd * rng.uniform(1.0, 4.5)
        stones.append((y, x, r, rng.random()))
    stones.sort()
    ramps = [R('erstone'), R('erslate'), R('ersoil')]
    wt = R('erwet')
    for (y, x, r, k) in stones:
        e = edge[int(x) % TW]
        wet = y - e < 5
        ramp = wt if wet else ramps[0 if k < 0.7 else (1 if k < 0.88 else 2)]
        nrr = len(ramp)
        ry = r * 0.6
        base = nrr * (0.55 if not wet else 0.5) + (k % 0.1) * 10 - 0.5
        for Y in range(int(y - ry - 1), int(y + ry) + 2):
            for X in range(int(x - r - 1), int(x + r) + 2):
                u, v = (X + 0.5 - x) / r, (Y + 0.5 - y) / ry
                if u * u + v * v > 1 or Y < 0 or Y >= H:
                    continue
                d = -(u * 0.6 + v * 0.8)
                t = base + (1.5 if d > 0.5 else (0.5 if d > 0.0 else (-1.4 if d < -0.55 else -0.4)))
                putw(a, X, Y, ramp[int(np.clip(round(t), 0, nrr - 1))])
        for X in range(int(x - r * 0.6), int(x + r * 0.6) + 1):
            Y = int(y + ry + 1)
            if Y < H and a[Y, X % TW, 3]:
                putw(a, X, Y, so[2])
        if wet and r > 2.0 and rng.random() < 0.4:
            putw(a, x - r * 0.35, y - ry * 0.5, C('erfoam', 4))
    a[~ground & (yy < edge[None, :] - 2)] = 0
    return a


def shore_plants(a, seed=63, top=None, bot=H, density=1.0, avoid=()):
    """Grass, ferns and flowers in the drier stones of the near shore."""
    rng = random.Random(seed)
    xs = np.arange(TW)
    edge = near_y(xs)
    spots = []
    x = 0.0
    while x < TW:
        x += rng.uniform(5, 18) / density
        if any(a0 <= x % TW <= a1 for a0, a1 in avoid):
            continue
        y = rng.uniform(edge[int(x) % TW] + 8, bot - 1)
        spots.append((y, x))
    spots.sort()
    for y, x in spots:
        r = rng.random()
        wet = y - edge[int(x) % TW] < 16
        if wet and r < 0.3:
            t = reeds(rng.randint(14, 24), rng.randrange(10 ** 6), iris=0.25)
        elif r < 0.45:
            t = tuft(rng.randint(7, 13), rng.randrange(10 ** 6), tone=rng.randint(2, 4))
        elif r < 0.62:
            t = fern(rng.randint(9, 15), rng.randrange(10 ** 6))
        else:
            continue
        paste(a, t, x - t.shape[1] / 2, y - t.shape[0] + 2)
    tops = [(int(x) % TW, int(y)) for y, x in spots]
    flowers(a, tops, seed + 1, n=int(len(tops) * 0.6))
    return a


def brow(a, seed=71):
    """The far bank's grassy brow: turf hanging over the earth with a shadow under it, ferns, bushes,
    flowers, and roots trailing down the earth to the water."""
    rng = random.Random(seed)
    xs = np.arange(TW)
    top = bank_top(xs)
    lf = R('erleaf')
    so = R('ersoil')
    # turf lip and its shadow
    for x in xs:
        if 556 < x < 752:
            continue
        t = int(round(top[x]))
        lip = 3 + int(2 * h2(seed, x // 3)) + (2 if h2(seed + 1, x // 7) > 0.7 else 0)
        for k in range(lip):
            y = t + k
            if 0 <= y < H:
                c = lf[4] if k == 0 else (lf[3] if k < lip - 1 else lf[2])
                a[y, x, :3] = c
                a[y, x, 3] = 255
        for k in range(3):
            y = t + lip + k
            if 0 <= y < H and a[y, x, 3]:
                a[y, x, :3] = so[0] if k < 2 else so[1]
        # grass blades standing on the brow and hanging over its lip
        if h2(seed + 2, x) > 0.35:
            hb = 1 + int(h2(seed + 3, x) * 4)
            for k in range(1, hb + 1):
                put(a, x + (k // 3) * (1 if x % 2 else -1), t - k, lf[5 if k == hb else 4])
        if h2(seed + 4, x) > 0.72:
            for k in range(int(2 + h2(seed + 5, x) * 5)):
                put(a, x, t + lip + 2 + k, lf[2] if k < 3 else lf[1])
    # roots down the earth face, some to the water
    for _ in range(18):
        x = rng.uniform(0, TW)
        if 548 < x < 760:
            continue
        y = top[int(x)] + 4
        bottom = far_y(x) + 2 if rng.random() < 0.5 else y + rng.uniform(8, 22)
        fx = x
        while y < bottom:
            putw(a, fx, y, C('erbark', 2))
            if rng.random() < 0.5:
                putw(a, fx - 1, y, C('erbark', 4))
            y += 1
            fx += rng.choice((-0.5, 0, 0, 0.5))
            if rng.random() < 0.08:
                bx, by = fx, y
                for k in range(rng.randint(2, 5)):
                    bx += rng.choice((-1, 1))
                    by += 1
                    putw(a, bx, by, C('erbark', 1))
    # bushes, ferns and grass along the brow
    items = []
    x = rng.uniform(0, 20)
    while x < TW:
        if 556 < x < 752:
            x += 10
            continue
        r = rng.random()
        if r < 0.36:
            ramp, kind, fl = rng.choice((('erleaf', 'oval4', None), ('jade', 'oval3', 'erpink'), ('erleaf', 'maple5', None),
                                         ('sage', 'oval4', None), ('jade', 'oval4', 'erwhite')))
            spr = shrub(rng.randint(14, 28), rng.randint(8, 14), rng.randrange(10 ** 6), ramp=ramp, kind=kind,
                        bias=rng.uniform(-0.5, 0.3), flowers_=fl)
        elif r < 0.7:
            spr = fern(rng.randint(9, 15), rng.randrange(10 ** 6))
        else:
            spr = tuft(rng.randint(7, 11), rng.randrange(10 ** 6))
        items.append((x, spr))
        x += rng.uniform(8, 26)
    for x, spr in items:
        y = top[int(x) % TW] + 3 - spr.shape[0]
        paste(a, spr, x - spr.shape[1] / 2, y)
    flowers(a, [(int(x) % TW, int(top[int(x) % TW]) - 1) for x in rng.sample(range(TW), 140)
                if not 556 < x < 752], seed + 9, n=90)
    return a


# ---------------------------------------------------------------- trees
def trunk(a, pts, r0, r1, seed, ramp='erbark', plates=True, roots=None):
    """A trunk or limb along a spline: lit down its left side, dark down its right, with bark plates
    (short dark fissures across it and lit plate edges) when `plates`."""
    rng = random.Random(seed)
    P = spline(pts)
    rr = R(ramp)
    nr = len(rr)
    n = len(P)
    seglen = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    total = seglen[-1] or 1
    h, w = a.shape[:2]
    fiss = set()
    for i in range(n):
        t = seglen[i] / total
        r = r0 + (r1 - r0) * t
        if i < n - 1:
            tx, ty = P[i + 1] - P[i]
        else:
            tx, ty = P[i] - P[i - 1]
        ln = math.hypot(tx, ty) or 1
        tx, ty = tx / ln, ty / ln
        nx, ny = -ty, tx
        if nx > 0:                                      # the normal points to the trunk's right
            nx, ny = -nx, -ny
        for k in np.arange(-r - 0.5, r + 0.6, 0.5):
            X, Y = P[i][0] + nx * k, P[i][1] + ny * k
            u = k / max(r, 0.5)                          # -1 left (lit) .. +1 right (shade)
            tone = nr * 0.5 - u * 1.8 * (1 if r > 1.2 else 0.5)
            if u < -0.75:
                tone -= 0.6
            if plates and r > 2:
                col_ = int((u + 1) * 1.6 * (r / 3.0))                   # plate column across the trunk
                along = seglen[i] / 4.5 + col_ * 0.5 + h2(seed, col_) * 0.8
                plate = int(along)
                fr_ = along - plate
                seam = abs(((u + 1) * 1.6 * (r / 3.0)) % 1.0 - 0.5) > 0.38
                if fr_ < 0.16 or (seam and h2(seed + 3, plate, col_) > 0.35):
                    tone -= 2.0                                          # the fissures between plates
                elif fr_ < 0.36 and u < 0.4:
                    tone += 0.7                                          # the plate's lit upper lip
            Xi, Yi = int(round(X)), int(round(Y))
            if 0 <= Xi < w and 0 <= Yi < h:
                a[Yi, Xi, :3] = rr[int(np.clip(round(tone), 0, nr - 1))]
                a[Yi, Xi, 3] = 255
    return P


# ---------------------------------------------------------------- the guardian's shrine, the rope, the beads
def shrine(seed=81):
    """A small weathered stone hokora on a rock: a two-step plinth, the little stone house with its dark
    doorway (a round mirror-stone glints inside), a heavy roof with turned-up eaves and moss on it, a
    tiny rope and paper streamer across its front, and offerings: a cup of sake, rice cakes, a mikan,
    a sprig of sakaki in a jar."""
    w, h = 34, 40
    a = blank(h, w)
    S = lambda i: C('ershrine', i)
    rng = random.Random(seed)

    def box(x0, y0, x1, y1, front, side_w=0, top_h=0, tone=4):
        # front face (lit), right side face (shade), top face (lightest)
        for y in range(y0, y1):
            for x in range(x0, x1):
                put(a, x, y, S(tone + (1 if y == y0 else 0)))
        for y in range(y0 - top_h, y1):
            for k in range(side_w):
                put(a, x1 + k, y - k // 2, S(tone - 2 if y > y0 else tone - 1))
        for k in range(top_h):
            for x in range(x0 + k // 2, x1 + side_w - (top_h - k) // 2):
                put(a, x, y0 - top_h + k, S(tone + 2 if k else tone + 1))
    # plinth
    box(6, 33, 28, 38, True, side_w=3, top_h=2, tone=3)
    box(9, 28, 25, 33, True, side_w=2, top_h=2, tone=4)
    # the house
    box(11, 15, 23, 28, True, side_w=3, top_h=0, tone=4)
    for y in range(18, 27):                               # doorway
        for x in range(14, 20):
            put(a, x, y, (16, 14, 22) if y > 18 or x in range(15, 19) else S(1))
    put(a, 16, 23, S(6)); put(a, 17, 23, S(7)); put(a, 16, 24, S(5)); put(a, 17, 24, S(6))   # the mirror-stone
    put(a, 16, 22, S(3)); put(a, 17, 22, S(4))
    # roof: turned-up eaves, ridge, moss
    for y in range(7, 16):
        k = y - 7
        x0 = 15 - k - (1 if y >= 13 else 0)
        x1 = 19 + k + (1 if y >= 13 else 0) + 3
        for x in range(x0, x1):
            tone = 5 if x < 17 + k // 3 else 3
            if y == 15:
                tone = 2
            put(a, x, y, S(tone))
    for x in range(6, 31):                                # eave lip
        put(a, x, 15, S(2)); put(a, x, 16, S(1))
    put(a, 5, 14, S(4)); put(a, 31, 14, S(3)); put(a, 4, 13, S(5)); put(a, 32, 13, S(3))
    for x in range(14, 23):                               # ridge
        put(a, x, 6, S(6)); put(a, x, 7, S(5))
    for x in range(9, 27):                                # moss along the roof
        if h2(seed, x) > 0.35:
            put(a, x, 9 + abs(x - 18) // 2 - 1 + (x > 18), C('ermoss', 4 if x < 18 else 3))
        if h2(seed + 1, x) > 0.6:
            put(a, x, 9 + abs(x - 18) // 2 - 2 + (x > 18), C('ermoss', 5))
    # lichen spots on the house and plinth
    for _ in range(14):
        x, y = rng.randrange(8, 28), rng.randrange(16, 37)
        if a[y, x, 3]:
            put(a, x, y, C('ershrine', 6) if rng.random() < 0.6 else C('eryellow', 1))
    # the little rope and streamer
    for x in range(11, 24):
        put(a, x, 16 + (1 if 14 < x < 21 else 0), C('errope', 3 if x % 2 else 2))
    for k, (dx, dy) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1), (0, 2), (1, 2), (1, 3))):
        put(a, 17 + dx, 18 + dy, C('erpaper', 3 if dx == 0 else 2))
    # offerings on the step
    put(a, 8, 31, C('erwhite', 3)); put(a, 9, 31, C('erwhite', 2)); put(a, 8, 32, C('erwhite', 1)); put(a, 9, 32, C('erwhite', 1))
    put(a, 8, 30, C('eramber', 4))                                                                # sake
    for (x, y, c) in ((11, 31, 3), (12, 31, 3), (13, 31, 2), (11, 30, 3), (12, 30, 3), (12, 29, 3), (11, 32, 1), (12, 32, 1), (13, 32, 1)):
        put(a, x, y, C('erwhite', c))                                                             # rice cakes
    put(a, 22, 31, C('eramber', 3)); put(a, 23, 31, C('eramber', 2)); put(a, 22, 32, C('eramber', 2)); put(a, 23, 32, C('eramber', 1))
    put(a, 22, 30, C('erleaf', 4))                                                                # mikan
    for (x, y) in ((25, 31), (26, 31), (25, 32), (26, 32)):
        put(a, x, y, C('erslate', 3 if x == 25 else 2))                                           # jar
    for (x, y, c) in ((25, 30, 3), (26, 29, 4), (25, 28, 5), (27, 28, 3), (26, 27, 4), (24, 28, 4), (27, 30, 2)):
        put(a, x, y, C('erleaf', c))                                                              # sakaki
    a = outline(a)
    return a


def rope_span(a, p0, p1, sag, seed, thick=3, fringe=True):
    """A twisted straw rope hung between two points: stripes winding round it, a lit upper edge, a dark
    belly; straw tassels hanging along it. Returns the rope's points (for hanging things off it)."""
    n = int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * 1.5) + 2
    pts = []
    rp = R('errope')
    for i in range(n):
        t = i / (n - 1)
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t + sag * 4 * t * (1 - t)
        pts.append((x, y))
        for k in range(thick):
            twist = (int(x) + k * 2 + int(y)) % 4
            c = rp[4] if k == 0 else (rp[1] if k == thick - 1 else (rp[3] if twist < 2 else rp[2]))
            put(a, round(x), round(y) + k, c)
    if fringe:
        for i in range(0, n, 3):
            x, y = pts[i]
            if 0.08 < i / n < 0.92 and h2(seed, i) > 0.3:
                ln = 2 + int(h2(seed + 1, i) * 3)
                for k in range(ln):
                    put(a, round(x), round(y) + thick + k, rp[3] if k < ln - 1 else rp[2])
    return pts


def shide(a, x, y, seed, sway=0.0):
    """A zigzag paper streamer (shide), hung from (x, y): four folds stepping down right and left, each
    fold's underside a shade darker."""
    pp = R('erpaper')
    x = int(round(x)); y = int(round(y))
    put(a, x, y, pp[1])
    cur = x
    for k, step in enumerate((1, -1, 1, -1)):
        off = int(round(sway * (k + 1) / 4.0))
        for j in range(3):
            yy = y + 1 + k * 3 + j
            put(a, cur + off, yy, pp[3] if j < 2 else pp[1])
            put(a, cur + off + 1, yy, pp[2] if j < 2 else pp[0])
        cur += step


def beads(a, x, y, length, seed, sway=0.0, kind=0):
    """A string of prayer beads hung from a branch: a long loop of beads with a big mother bead and a
    tassel at the bottom; `sway` swings the bottom sideways (px)."""
    cols = [R('erbead'), R('eramber'), R('erjade')][kind % 3]
    wood = R('erbark')
    for side in (-1, 1):
        for k in range(0, length, 2):
            t = k / length
            off = sway * t * t
            X = x + side * (1.2 * math.sin(math.pi * t) + 0.3) + off
            Y = y + k
            cc = cols if (k // 2) % 5 else wood
            put(a, round(X), round(Y), cc[min(len(cc) - 1, 3 if side < 0 else 2)])
            put(a, round(X), round(Y) + 1, cc[1])
    bx, by = x + sway, y + length
    for (dx, dy, c) in ((0, 0, 3), (1, 0, 2), (0, 1, 2), (1, 1, 1), (-1, 0, 2), (-1, 1, 1), (0, -1, 3)):
        put(a, round(bx) + dx, round(by) + dy, cols[min(len(cols) - 1, c)])
    for k in range(5):                                           # the tassel
        put(a, round(bx), round(by) + 2 + k, C('erbead', 3 if k < 2 else 2) if kind != 1 else C('eramber', 3))
        if k > 1:
            put(a, round(bx) - 1, round(by) + 2 + k, C('erbead', 2) if kind != 1 else C('eramber', 2))


# ---------------------------------------------------------------- the background
RATE = dict(sky=0.0, far=0.05, ridges=0.14, mist_far=0.14, mid=0.32, mist_mid=0.32, bank=0.6, river=0.6, rocks=0.6,
            spray=0.6, life=0.6, mist_low=0.6, front=1.0, leaves=0.8, shafts=0.0)
DRIFT = dict(mist_far=1.6, mist_mid=2.6, mist_low=4.0, leaves=-5.0)
CAVE = (392, 92)          # the cave mouth in the far plane's tile


def haze(a, k, toward=None):
    toward = np.array(toward or RAMPS['ermist'][2], np.float32)
    b = a.copy()
    m = b[..., 3] > 0
    b[..., :3][m] = np.clip(a[..., :3][m] * (1 - k) + toward * k + 0.5, 0, 255).astype(np.uint8)
    return b


def sky():
    """Screen-fixed: clear summer blue overhead, paling to a warm haze over the mountains, a bright glow
    up in the corner where the sun stands, and a few soft clouds with sunlit tops."""
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot((xx - SUN[0]) / 1.3, yy - SUN[1])
    v = 0.1 + 0.85 * np.clip(yy / 210.0, 0, 1) ** 1.2 + 0.5 * np.clip(1 - d / 260, 0, 1) ** 2
    sr = R('ersky')
    a = blank(H, W)
    fv = v * 6
    idx = np.floor(fv)
    seam = (fv - idx < 0.12) & ((xx + yy) % 2 == 0)
    idx = np.clip(idx - seam, 0, 6).astype(int)
    a[..., :3] = sr[idx]
    a[..., 3] = 255
    rng = random.Random(5)
    for (cx, cy, wid, hei) in ((430, 44, 120, 18), (560, 26, 70, 11), (250, 70, 90, 12), (40, 92, 70, 9),
                               (610, 88, 60, 9)):
        items = []
        for k in range(int(wid / 9)):
            u = -1 + 2 * k / max(1, int(wid / 9) - 1)
            r = hei * (0.55 + 0.45 * math.cos(u * 1.4)) * rng.uniform(0.75, 1.1)
            items.append((cx + u * wid * 0.45, cy - r * 0.3 + hei * 0.3, r * 1.3, r * 0.8))
        cl = R('ercloud')
        for (x0, y0, rx, ry) in sorted(items, key=lambda t: t[1]):
            for Y in range(int(y0 - ry), int(y0 + ry) + 1):
                for X in range(int(x0 - rx), int(x0 + rx) + 1):
                    u, v2 = (X - x0) / rx, (Y - y0) / ry
                    if u * u + v2 * v2 <= 1 and Y <= cy + hei * 0.35 and 0 <= X < W and 0 <= Y < H:
                        dd = -(u * 0.5 + v2 * 0.85)
                        k = 3 if dd > 0.35 else (2 if dd > -0.25 else 1)
                        if Y >= cy + hei * 0.35 - 1:
                            k = 1
                        a[Y, X, :3] = cl[k]
    return a


def fold(wide, pad):
    """A canvas pad px wider each side than the tile, wrapped back onto the tile."""
    a = wide[:, pad:pad + TW].copy()
    paste(a, wide[:, :pad], TW - pad, 0, wrap=False)
    paste(a, wide[:, pad + TW:], 0, 0, wrap=False)
    return a


def mountains(seed=91):
    """The far plane: two ranges of blue mountains in clear planes, the nearer with the tallest peak, the
    dark mouth of the cave high on its flank in a band of bare cliff, and the young Eel River spilling
    out of it, a thread of white stepping down the slope. Forest darkens the lower slopes; haze swallows
    their feet."""
    pad = 160
    yy, xx = np.mgrid[0:H, 0:TW + 2 * pad]
    out = blank(H, TW + 2 * pad)
    mr = R('ermtn')
    ranges = [
        ([(150, 58, 110, 120), (520, 46, 120, 130), (820, 52, 110, 120), (1120, 40, 120, 140)], 2.0, 0.25),
        ([(60, 76, 80, 110), (232, 54, 86, 130), (CAVE[0] - 8, 12, 92, 180), (548, 70, 80, 110), (690, 42, 96, 140),
          (850, 72, 76, 110), (996, 34, 96, 150), (1160, 62, 86, 120)], 0.2, 0.0),
    ]
    for ri, (peaks, lo, hz0) in enumerate(ranges):
        L = []
        for i, (px, py, wd, hg) in enumerate(peaks):
            L.append(dict(c=(px + pad, py + hg, 0), r=(wd, hg, wd * 0.32), n=30, seed=seed + 31 * ri + i, jit=0.16))
        Z, NRM, FID = facets(L, TW + 2 * pad, H, 0, 0, tilt=0.12)
        m = np.isfinite(Z)
        lam = np.clip(NRM @ LIGHT, 0, 1)
        idx = np.zeros(m.shape)
        for f in np.unique(FID[m]):
            sel = FID == f
            idx[sel] = lo + lam[sel].mean() * 3.6
        hz = np.clip((yy - 120) / 90.0, 0, 1) + hz0
        idx = np.clip(np.floor(idx + np.floor(hz * 2.6 * 2) / 2 + 0.25), 0, 6).astype(int)
        if ri == 1:
            # gullies: darker clefts running down the lit faces from the ridges
            rng_g = random.Random(seed + 7)
            for _ in range(70):
                gx = rng_g.uniform(0, TW + 2 * pad)
                col = np.nonzero(m[:, int(gx)])[0]
                if not len(col):
                    continue
                gy = col[0] + rng_g.uniform(4, 20)
                for k in range(int(rng_g.uniform(10, 40))):
                    X, Y = int(gx), int(gy + k)
                    if 0 <= Y < H and m[Y, X] and lam[Y, X] > 0.3:
                        idx[Y, X] = max(0, idx[Y, X] - 1)
                    gx += rng_g.uniform(-0.6, 0.6) + 0.15
            # conifers on the lower slopes: little dark spires with a lit left edge
            rng_t = random.Random(seed + 9)
            for _ in range(2600):
                tx, ty = rng_t.uniform(0, TW + 2 * pad), rng_t.uniform(124, 200)
                X, Y = int(tx), int(ty)
                if not (m[min(H - 1, Y + 1), X] and m[max(0, Y - 4), X]):
                    continue
                if rng_t.random() > (ty - 120) / 60.0:
                    continue
                k = int(np.clip(idx[Y, X] - 2, 0, 6))
                for j, half in enumerate((0, 0, 1, 1, 2)):
                    for dx in range(-half, half + 1):
                        if 0 <= X + dx < m.shape[1] and 0 <= Y - 4 + j < H:
                            idx[Y - 4 + j, X + dx] = k + (1 if dx < 0 else 0)
        lay = blank(H, TW + 2 * pad)
        lay[m, :3] = mr[idx[m]]
        lay[m, 3] = 255
        rim = m & ~np.roll(m, 1, 0) & (lam > 0.35)
        lay[rim, :3] = mr[np.minimum(idx[rim] + 2, 6)]
        paste(out, lay, 0, 0, wrap=False)
    a = fold(out, pad)
    # the cave: a band of bare grey cliff, the dark arch with a lit lip, the river spilling out
    cx, cy = CAVE
    sl = R('erslate')
    face = [tuple(haze(np.array([[list(sl[k]) + [255]]], np.uint8), 0.4)[0, 0, :3]) for k in range(8)]
    for Y in range(cy - 17, cy + 13):
        for X in range(cx - 21, cx + 22):
            u, v = (X - cx) / (21.0 + 2 * math.sin(Y * 0.7)), (Y - cy + 2) / 15.0
            if u * u + v * v < 1 and a[Y, X, 3]:
                k = 5 if u < -0.35 else (4 if u < 0.25 else 3)
                if (Y + (X // 5)) % 6 == 0:
                    k -= 1                                                   # bedding in the rock
                a[Y, X, :3] = face[k]
    for Y in range(cy - 10, cy + 7):
        for X in range(cx - 10, cx + 11):
            u, v = (X - cx) / 9.5, (Y - cy) / 10.0
            inside = (u * u + v * v <= 1 and Y <= cy) or (abs(u) < 0.98 and cy < Y <= cy + 6)
            if inside:
                a[Y, X, :3] = (16, 20, 38) if (v < 0.1 and abs(u) < 0.8) else (26, 30, 52)
            elif u * u + v * v <= 1.4 and Y < cy + 4:
                a[Y, X, :3] = mr[6] if u < -0.1 and v < 0.3 else mr[2]
    for X in range(cx - 6, cx + 7, 3):                                    # teeth of rock in the lip
        a[cy - 9 + (abs(X - cx) // 3), X, :3] = mr[3]
    x, y = float(cx + 1), float(cy + 6)
    wr = [(222, 234, 244), (180, 202, 226), (140, 166, 204)]
    while y < 184:
        step = int(y) % 19
        put(a, round(x), round(y), wr[0])
        put(a, round(x) + 1, round(y), wr[1] if step > 2 else wr[0])
        if step < 3:
            put(a, round(x) - 1, round(y), wr[2])
            put(a, round(x) + 2, round(y), wr[2])
        y += 1
        x += 0.45 * math.sin(y * 0.09) + 0.12
    for k in range(6):                                                    # breath of mist at the mouth
        put(a, cx - 3 + k, cy + 7 + (k % 2), (196, 210, 228))
    return a


def ridges(seed=93):
    """Forested ridges between the mountains and the gorge: dark blue-green, conifer tips along every
    crest, hazed toward their feet."""
    a = blank(H, TW)
    rr = R('erridge')
    yy, xx = np.mgrid[0:H, 0:TW]
    for layer, (base, amp, tone) in enumerate(((140, 16, 3), (156, 12, 1))):
        t = 2 * np.pi * xx[0] / TW
        crest = base - amp * (0.6 * np.sin(3 * t + layer * 2) + 0.4 * np.sin(7 * t + 1 + layer) +
                              0.25 * np.sin(13 * t + layer * 5))
        # conifer tips: little spires along the crest
        spire = np.zeros(TW)
        for x in range(TW):
            ph = (x + layer * 3) % 5
            spire[x] = [0, 2, 4, 2, 0][ph] * (0.6 + 0.4 * h2(seed + layer, x // 5))
        top = crest - spire
        m = yy >= top[None, :]
        hz = np.clip((yy - top[None, :]) / 60.0, 0, 1)
        lit = ((xx % 5) < 2)
        idx = np.clip(np.floor(tone + lit * 0.8 + hz * 2.5 + (BAYER[yy % 4, xx % 4] - 0.5) * 0.9), 0, 5).astype(int)
        a[m, :3] = rr[idx[m]]
        a[m, 3] = 255
    return a


def wisps(seed=11, n=12, y0=196, y1=258, alpha=0.24):
    """Low wisps of mist over the water: long thin streamers, each in two clean steps of density."""
    rng = random.Random(seed)
    a = blank(H, TW)
    mr = R('ermist')
    for _ in range(n):
        cx, cy = rng.uniform(0, TW), rng.uniform(y0, y1)
        L, th = rng.uniform(40, 100), rng.uniform(2.2, 4.0)
        for X in range(int(cx - L), int(cx + L)):
            u = (X - cx) / L
            prof = (1 - u * u) * (0.75 + 0.25 * math.sin(X * 0.09 + cx))
            half = th * prof
            yc = cy + 2.5 * math.sin(X * 0.03 + cy)
            for Y in range(int(yc - half - 1), int(yc + half + 2)):
                d = abs(Y - yc) / max(0.5, half)
                if d > 1:
                    continue
                lvl = 2 if (d < 0.45 and prof > 0.45) else 1
                Xi = X % TW
                al = int(255 * alpha * lvl / 2)
                if a[Y, Xi, 3] < al:
                    a[Y, Xi, :3] = mr[4 if lvl == 2 else 3]
                    a[Y, Xi, 3] = al
    return a


def mist_band(yc, thick, seed, alpha=0.7, levels=4, ramp_lo=2, ramp_hi=4, ragged=0.5, patchy=0.0):
    """A drifting bank of mist across the tile: soft-edged, its density in ordered-dither steps."""
    yy, xx = np.mgrid[0:H, 0:TW]
    n = tnoise(xx, yy, 90, 22, seed) * 0.65 + tnoise(xx, yy, 30, 9, seed + 3) * 0.35
    prof = np.exp(-((yy - yc - (n - 0.5) * thick * ragged) / thick) ** 2)
    dens = np.clip(prof * (0.55 + 0.9 * n) - 0.12 - patchy * (1 - n) * 1.4, 0, 1) * alpha
    q = np.floor(dens * levels + 0.35) / levels
    a = blank(H, TW)
    mr = R('ermist')
    a[..., :3] = mr[np.clip(np.floor(ramp_lo + (n * 0.8 + prof * 0.2) * (ramp_hi - ramp_lo + 0.99)), 0, 4).astype(int)]
    a[..., 3] = np.clip(q * 255, 0, 255).astype(np.uint8)
    return a


def sugi(a, x, gy, hgt, rng, wrap=False, ramp='erpine', tone=2.6):
    """A Japanese cedar seen across the gorge: a tall narrow spire of drooping tiers, each tier a fringe of
    needle sprays hanging from the axis - lit down its left side, shaded down its right, its lower edge a
    row of points - with a glimpse of red-brown trunk at the foot."""
    p = putw if wrap else put
    rr = R(ramp)
    wid = hgt * rng.uniform(0.2, 0.27)
    for Y in range(int(gy - hgt * 0.18), int(gy) + 1):
        p(a, x, Y, C('erbark', 2))
        p(a, x + 1, Y, C('erbark', 1))
    ntier = max(3, int(hgt / 4.2))
    for i in range(ntier):
        f = (i + 1) / ntier
        ty = gy - hgt + hgt * 0.86 * i / ntier
        half = 1.2 + wid * f ** 0.85 * rng.uniform(0.85, 1.1)
        depth = 2.6 + f * 1.4
        for dx in range(-int(half), int(half) + 1):
            u = dx / max(1.0, half)
            top = ty + abs(dx) * 0.45
            bot = top + depth + (1.2 if (dx + i) % 2 == 0 else 0)
            for Y in range(int(round(top)), int(round(bot)) + 1):
                fz = (Y - top) / max(1.0, bot - top)
                t = tone + (0.9 if u < -0.15 else (-0.8 if u > 0.35 else 0)) + (0.6 if fz < 0.3 else 0) - (0.9 if fz > 0.8 else 0)
                p(a, x + dx, Y, _tone(rr, t))
    p(a, x, int(gy - hgt) - 1, _tone(rr, tone + 0.5))


def far_tree(a, kind, x, gy, hgt, rng, wrap=False, tone=0.0):
    """One tree of the far wall's forest, each species in its own leaves: 'sugi' (a cedar spire), 'broad' (a
    round crown of small oval leaves), 'maple' (clusters of little five-pointed leaves, red), 'pine' (cloud
    pads of needle tufts), 'bamboo' (slim culms and drooping blades)."""
    if kind == 'sugi':
        sugi(a, x, gy, hgt, rng, wrap, tone=2.6 + tone)
        return
    w, h = int(hgt * 1.6) + 12, int(hgt) + 10
    bx, by = w // 2, h - 3
    if kind == 'pine':
        pads = []
        for k in range(rng.randint(3, 4)):
            u = k / 3.0
            pads.append((bx + rng.uniform(-hgt * 0.3, hgt * 0.3) * (1 - u * 0.5), by - hgt * (0.4 + 0.55 * u),
                         hgt * rng.uniform(0.2, 0.3) * (1 - u * 0.3), hgt * rng.uniform(0.07, 0.1)))
        spr = pine(w, h, (bx, by), [(bx + rng.uniform(-3, 3), by - hgt * 0.5), (bx + rng.uniform(-6, 6), by - hgt * 0.95)],
                   pads, rng.randrange(10 ** 6), r0=max(1.2, hgt * 0.06), r1=0.8, L=2.2, outline_it=False)
    elif kind == 'bamboo':
        xs = [bx + rng.uniform(-hgt * 0.2, hgt * 0.2) for _ in range(rng.randint(3, 6))]
        spr = bamboo(w, h, xs, by, rng.randrange(10 ** 6), heights=(hgt * 0.7, hgt), thick=1, outline_it=False)
    else:
        n = rng.randint(3, 5)
        clus = []
        for k in range(n):
            u, v = rng.uniform(-1, 1), rng.uniform(-1, 0.6)
            r = hgt * rng.uniform(0.2, 0.28)
            clus.append((bx + u * hgt * 0.3, by - hgt * 0.62 + v * hgt * 0.22, r, r * rng.uniform(0.6, 0.75)))
        path = [(bx + rng.uniform(-2, 2), by - hgt * 0.4), (bx + rng.uniform(-3, 3), by - hgt * 0.62)]
        if kind == 'maple':
            spr = leafy_tree(w, h, (bx, by), path, clus, rng.randrange(10 ** 6), ramp='ermaple', kind='maple5',
                             rim='maple5', base_t=2.6 + tone, gap=3.6, r0=1.6, r1=0.8, outline_it=False, mosaic=True)
        else:
            ramp = rng.choice(('erleaf', 'erleaf', 'jade'))
            spr = leafy_tree(w, h, (bx, by), path, clus, rng.randrange(10 ** 6), ramp=ramp, kind='oval3', rim='oval4',
                             base_t=3.0 + tone, gap=2.6, r0=1.8, r1=0.8, outline_it=False, inner=0.5)
    paste(a, spr, x - bx, gy - by, wrap=wrap)


def mid_plane(seed=95):
    """The gorge's far wall (rate .32): wooded slopes in soft blue-green, a few pines standing out of
    them, and walls of jointed rock in clear planes with moss on their ledges, a thread of water down
    one of them. Hazed toward the mist so it sits back behind the river."""
    rng = random.Random(seed)
    pad = 80
    a = blank(H, TW + 2 * pad)
    t = 2 * np.pi * (np.arange(TW + 2 * pad) - pad) / TW
    slope = 126 + 16 * np.sin(2 * t + 0.4) + 9 * np.sin(5 * t + 1.7) + 5 * np.sin(11 * t)
    # the forest in stands - cedar spires, round broadleaves, a few red maples, pines, a bamboo grove - three
    # rows deep down the slope, each tree drawn on its own
    kinds = ['sugi', 'broad', 'sugi', 'pine', 'broad', 'sugi', 'maple', 'broad', 'bamboo', 'broad', 'sugi', 'broad']
    yy, xx = np.mgrid[0:H, 0:TW + 2 * pad]
    deep = yy >= (slope[None, :] + 16)                     # the forest's shaded depths behind the crowns
    n = tnoise(xx - pad, yy, 9, 6, seed + 7)
    a[deep, :3] = R('erleaf')[np.where(n > 0.6, 1, 0)][deep]
    a[deep, 3] = 255
    for row in range(4):
        x = rng.uniform(0, 8)
        trees = []
        while x < TW + 2 * pad:
            zone = tnoise(np.array([x - pad]), np.array([row * 40.0]), 140, 50, seed + row)[0]
            kind = kinds[int(zone * 11.99) % len(kinds)] if rng.random() < 0.8 else rng.choice(kinds)
            hgt = rng.uniform(22, 34) * (1.25 if kind == 'sugi' else 1.0) * (1 + 0.1 * row)
            gy = slope[int(x)] + 14 + row * 19 + rng.uniform(-3, 4)
            trees.append((gy, x, kind, hgt))
            x += rng.uniform(9, 16) * (0.75 if kind in ('sugi', 'bamboo') else 1.0)
        for gy, x, kind, hgt in sorted(trees):
            far_tree(a, kind, x, gy, hgt, rng, tone=-0.3 * (3 - row))
    L = []
    x = pad + rng.uniform(0, 40)
    walls = []
    while x < TW + pad:
        wd = rng.uniform(26, 54)
        top = rng.uniform(116, 162)
        walls.append((x, top, wd))
        x += wd * rng.uniform(1.6, 3.2)
    for i, (x, top, wd) in enumerate(walls):
        for k in range(int((212 - top) / 22) + 1):
            L.append(dict(c=(x + rng.uniform(-5, 5), top + 12 + k * 20, rng.uniform(-6, 6)),
                          r=(wd * rng.uniform(0.45, 0.6), rng.uniform(11, 15), wd * 0.4), n=20,
                          seed=seed + 7 * i + k, jit=0.1, planes=[((0, -1, 0), 0.75), ((0, 1, 0), 0.8)]))
    Z, NRM, FID = facets(L, TW + 2 * pad, H, 0, 0, tilt=0.3)
    m = np.isfinite(Z)
    lam = np.clip(NRM @ LIGHT, 0, 1)
    up = np.clip(-NRM[..., 1], 0, 1)
    sr = R('erslate')
    idx = np.zeros(m.shape, int)
    for f in np.unique(FID[m]):
        sel = FID == f
        idx[sel] = int(round(1.0 + lam[sel].mean() * 3.6 + up[sel].mean() * 1.0))
    rim = m & ~np.roll(m, 1, 0)
    idx[rim] += 1
    wall = blank(H, TW + 2 * pad)
    wall[m, :3] = sr[np.clip(idx[m], 0, 9)]
    wall[m, 3] = 255
    mossify(wall, m, NRM, lam, seed + 3, 0.6, 'ermoss', 0, H, drips=True)
    wall = outline(wall)
    paste(a, wall, 0, 0, wrap=False)
    for i, (x, top, wd) in enumerate(walls):
        if rng.random() < 0.6:
            sh = shrub(int(wd * 0.5), rng.randint(7, 11), seed + 300 + i, bias=-0.6,
                       ramp=rng.choice(('erleaf', 'jade')), kind='oval3')
            paste(a, sh, x - sh.shape[1] / 2, top - sh.shape[0] + 9, wrap=False)
    x0, y0 = walls[3][0], walls[3][1] + 6
    for y in range(int(y0), 204):
        xx = int(x0) + int(1.5 * math.sin(y * 0.09))
        put(a, xx, y, C('erfoam', 3 if y % 7 else 2))
    a = fold(a, pad)
    a[204:] = 0
    return haze(a, 0.36)


def front_plane(seed=97):
    """Rate 1: the near rocks and ferns at the bottom of the view, a step darker, in the shade of the
    near bank, framing the river without hiding it."""
    rng = random.Random(seed)
    a = blank(H, TW)
    groups = [(40, 48, 44), (330, 26, 26), (640, 34, 34), (980, 56, 50), (1180, 30, 30)]
    for gi, (x, rx, h) in enumerate(groups):
        L = [dict(c=(0, h * 0.2, 0), r=(rx, h * 0.95, rx * 0.8), n=36, seed=seed + gi, jit=0.07)]
        if rx > 34:
            L.append(dict(c=(rx * 0.65, h * 0.45, 6), r=(rx * 0.55, h * 0.6, rx * 0.5), n=24, seed=seed + gi + 50,
                          jit=0.08))
        wc, hc = int(rx * 3.2), int(h * 1.7) + 12
        oy = hc - int(h * 0.55)
        spr = rock_sprite(L, wc, hc, wc * 0.42, oy, ramp='erstone', seed=seed + gi, moss=0.5, dark=2,
                          cracks=4, strata=1)
        ys_ = np.nonzero(spr[..., 3].any(1))[0]
        top = ys_.min()
        paste(a, spr, x - wc * 0.42, H - h - top + 4)
        for k in range(rng.randint(2, 4)):
            f = fern(rng.randint(18, 30), seed + 10 * gi + k, dark=1)
            paste(a, f, x + rng.uniform(-rx * 1.2, rx * 1.2) - f.shape[1] / 2, H - f.shape[0] + rng.randint(4, 12))
        for k in range(rng.randint(3, 6)):
            t = tuft(rng.randint(12, 22), seed + 20 * gi + k, tone=2)
            paste(a, t, x + rng.uniform(-rx * 1.5, rx * 1.5) - t.shape[1] / 2, H - t.shape[0] + 3)
        for k in range(rng.randint(1, 2)):
            t = reeds(rng.randint(26, 40), seed + 30 * gi + k, dark=1, iris=0.2)
            paste(a, t, x + rng.uniform(-rx * 1.4, rx * 1.4) - t.shape[1] / 2, H - t.shape[0] + 6)
    return a


# ---------------------------------------------------------------- what moves on top
def haystacks(frames, F, seed=115):
    """Standing waves in the rapids: humps that stay put while the water runs through them, in short
    trains down the streamlines - a dark trough before each, a lit face, and a white cap that breaks,
    spills and re-forms. Drawn into the river frames (rows Y0..)."""
    rng = random.Random(seed)
    WRc = R('erwater')
    FR = R('erfoam')
    sp, rk, wet, u, v = F['speed'], F['rk'], F['wet'], F['u'], F['v']
    clear = ~ndi.binary_dilation(F['rock'], np.ones((9, 15)))
    ok = wet & clear & (rk > 0.45) & (sp > 1.6)
    ys, xs = np.nonzero(ok)
    heads = []
    for _ in range(900):
        i = rng.randrange(len(ys))
        if all(abs(xs[i] - hx) + abs(ys[i] - hy) * 2.5 > 19 for hx, hy in heads):
            heads.append((xs[i], ys[i]))
        if len(heads) >= 64:
            break
    fx, fy = FISH_JUMP
    heads.append((fx + 18, fy - Y0))
    humps = []
    for hx, hy in heads:
        x, y = float(hx), float(hy)
        for k in range(rng.randint(3, 6)):
            xi, yi = int(x) % TW, int(round(y))
            if not (0 <= yi < wet.shape[0]) or not ok[yi, xi]:
                break
            s_ = sp[yi, xi]
            humps.append((xi, yi, int(np.clip(5 + s_ * 1.6 + rng.uniform(-1, 2), 5, 15)), rng.randrange(N), s_))
            step = rng.uniform(9, 14)
            x -= step
            y += step * (v[yi, xi] / (abs(u[yi, xi]) + 1e-3))
    for f in range(N):
        a = frames[f]
        for (x, y, w, ph, s_) in humps:
            br = (f + ph) % 8                                      # the cap's little cycle: build, break, spill
            for dx in range(-w // 2, w - w // 2):
                X = (x + dx) % TW
                edge = abs(dx + 0.5) / (w / 2)
                rows_ = ((y + 2, WRc[3]), (y + 1, WRc[2]), (y, WRc[7] if edge < 0.8 else WRc[6])) if w > 8 else \
                    ((y + 1, WRc[3]), (y, WRc[7] if edge < 0.8 else WRc[6]))
                for (yy, c) in rows_:
                    if 0 <= yy < a.shape[0] and wet[yy, X]:
                        a[yy, X, :3] = c
                if edge < 0.7 and 0 <= y - 1 < a.shape[0] and wet[y - 1, X]:
                    cap = FR[4] if (br < 4 and edge < 0.45) else FR[3]
                    if br >= 6 and dx > 0:
                        cap = FR[2]
                    a[y - 1, X, :3] = cap
            if w > 8:                                              # a big wave: a second row of cap
                for dx in range(-w // 3, w // 3):
                    X = (x + dx + (1 if br < 4 else 0)) % TW
                    if 0 <= y - 2 < a.shape[0] and wet[y - 2, X] and h2(X, br, 3) > 0.3:
                        a[y - 2, X, :3] = FR[4] if br < 5 else FR[3]
            if br in (3, 4, 5) and s_ > 2.0:                       # the spill down its downstream face
                for k in range(2 + (br - 3) * 2):
                    X = (x - w // 2 - k) % TW
                    if wet[y, X]:
                        a[y, X, :3] = FR[3]
            if br in (4, 5, 6) and s_ > 2.4:                       # and spray tossed off the crest
                for d in range(2 + w // 4):
                    X = (x + int((h2(x, d, 1) - 0.5) * w) - (br - 4)) % TW
                    Y = y - 2 - int(h2(x, d, 2) * 3) - (br - 4)
                    if 0 <= Y < a.shape[0] and wet[min(a.shape[0] - 1, Y + 3), X]:
                        a[Y, X, :3] = FR[4] if br == 4 else FR[2]
    return frames


def falls_spray(frames, seed=99):
    """Mist rolling up off the plunge pool and spreading as it rises (a soft, dithered cloud whose
    texture climbs through it once a loop), and spray arcing out of the plunge, into the spray frames."""
    rng = random.Random(seed)
    mr = R('ermist')
    x0, x1, y0, y1 = FALLS_X - 140, FALLS_X + 140, POOL_BACK - 112, POOL_BACK + 24
    hh, ww = y1 - y0, x1 - x0
    P = 64
    tex = ploop_noise(ww, P, 18, 6, seed, octaves=((1.0, 1), (0.5, 2)))
    yy, xx = np.mgrid[y0:y1, x0:x1]
    up = (POOL_BACK + 6 - yy) / 108.0                                   # 0 at the plunge .. 1 at the top
    spread = 40 + 90 * np.clip(up, 0, 1)
    env = np.exp(-((xx - FALLS_X) / spread) ** 2) * np.clip(1.2 - up, 0, 1) * np.clip((POOL_BACK + 22 - yy) / 12.0, 0, 1)
    env = np.maximum(env, 0.8 * np.exp(-((xx - FALLS_X) / 44.0) ** 2 - ((yy - FALLS_LEDGE + 4) / 12.0) ** 2))  # the shelf
    drops = [(rng.uniform(-64, 64), rng.uniform(0, 1), rng.uniform(5, 16), rng.uniform(-2.0, 2.0)) for _ in range(96)]
    # a rainbow standing in the mist, the sun behind you and to the left
    rb = [C('ermaple', 3), C('eramber', 3), C('eryellow', 2), C('erleaf', 5), C('erdfly', 3), C('erviolet', 2)]
    rcx, rcy, rr0 = FALLS_X + 52, POOL_BACK + 40, 84.0
    rdist = np.hypot(xx - rcx, (yy - rcy) * 1.1)
    bow_env = np.clip(env * 2.2, 0, 1) * np.clip((rcy - 14 - yy) / 30.0, 0, 1)
    for f in range(N):
        a = frames[f]
        n = tex[(xx - x0), ((yy - y0) + f * P // N) % P]
        dens = np.clip(env * (0.4 + 0.9 * n) - 0.16, 0, 1) * 0.9
        q = np.floor(dens * 3 + 0.4) / 3
        on = q > 0
        col = np.where((n > 0.55)[..., None], mr[4], mr[3])
        Y, X = yy[on], xx[on] % TW
        al = (q[on] * 150 + 40).astype(np.uint8)
        keep = a[Y, X, 3] < al
        a[Y[keep], X[keep], :3] = col[on][keep]
        a[Y[keep], X[keep], 3] = al[keep]
        # the bow: six bands, only where the mist is thick enough to hold it, shimmering as it thins
        band = ((rdist - rr0) / 1.6).astype(int)
        shim = bow_env * (0.8 + 0.2 * n)
        bow = (band >= 0) & (band < 6) & (shim > 0.12)
        Y, X = yy[bow], xx[bow] % TW
        a[Y, X, :3] = np.array(rb, np.uint8)[band[bow]]
        a[Y, X, 3] = (np.floor(np.clip(shim[bow], 0, 1) * 3 + 0.5) / 3 * 120 + 30).astype(np.uint8)
        for (dx, ph, vy, vx) in drops:
            t = (f / N * 2 + ph) % 1.0
            x = FALLS_X + dx + vx * t * 16
            y = POOL_BACK + 2 - vy * 6 * t * (1 - t) * 4 + t * 4
            putw(a, x, y, C('erfoam', 4 if t < 0.6 else 3))
            if vy > 11 and t < 0.5:
                putw(a, x, y + 1, C('erfoam', 3))


def wet_twinkles(frames, rocks=RIVER_ROCKS, seed=101):
    """Glints that wink on the wet shoulders of the rocks, each lit for a few frames of the loop."""
    rng = random.Random(seed)
    for ri, r in enumerate(rocks):
        for k in range(1 + int(r['rx'] / 10)):
            x = r['x'] + rng.uniform(-0.6, 0.6) * r['rx']
            y = r['y'] - rng.uniform(2, 7)
            ph = rng.randrange(N)
            for f in range(N):
                d = (f - ph) % N
                if d == 0:
                    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                        putw(frames[f], x + dx, y + dy, C('erlight', 2) if dx == dy == 0 else C('erfoam', 3))
                elif d in (1, N - 1):
                    putw(frames[f], x, y, C('erlight', 1))


def dragonflies(seed=103):
    """Dragonflies over the water (life plane): they hover, then dart; wings flicker every frame."""
    rng = random.Random(seed)
    frames = [blank(H, TW) for _ in range(N)]
    flies = [(560, 236, 'erdfly'), (720, 250, 'erdfly'), (1050, 210, 'ermaple'), (300, 214, 'erdfly'),
             (880, 232, 'ermaple')]
    for i, (cx, cy, ramp) in enumerate(flies):
        k1, k2 = rng.choice((1, 2)), rng.choice((1, 2, 3))
        p1, p2 = rng.uniform(0, 6.3), rng.uniform(0, 6.3)
        A = rng.uniform(14, 30)
        for f in range(N):
            t = f / N
            # hover-dart: eased so it lingers, then flicks to the next spot
            e = t + 0.12 * math.sin(2 * math.pi * t * 2)
            x = cx + A * math.sin(2 * math.pi * k1 * e + p1)
            y = cy + A * 0.35 * math.sin(2 * math.pi * k2 * e + p2) + math.sin(f * 1.7) * 0.6
            e2 = (f + 1) / N + 0.12 * math.sin(2 * math.pi * (f + 1) / N * 2)
            vx = (cx + A * math.sin(2 * math.pi * k1 * e2 + p1)) - x
            d = -1 if vx < 0 else 1
            a = frames[f]
            rr = R(ramp)
            X, Y = int(round(x)), int(round(y))
            # wings first (behind the body): two pairs, beating every frame, glassy with a dark vein edge
            wing = [C('erwhite', 3), C('erwhite', 2), C('erwhite', 1)]
            up = f % 2 == 0
            for (wx, sgn) in ((1, 1), (-1, 1)):
                base_x = X + d * wx
                if up:
                    pts = [(0, -1), (-d, -2), (-2 * d, -3), (-3 * d, -3), (-d, -3), (-2 * d, -4)]
                else:
                    pts = [(0, 1), (-d, 1), (-2 * d, 2), (-3 * d, 2), (-d, 2), (-4 * d, 2)]
                for k, (dx, dy) in enumerate(pts):
                    putw(a, base_x + dx, Y + dy, wing[min(2, k // 2)])
            # body: head with a big eye, a two-row thorax, the long segmented tail
            putw(a, X + d * 3, Y, rr[4]); putw(a, X + d * 3, Y - 1, rr[3]); putw(a, X + d * 2, Y, rr[3])
            putw(a, X + d * 1, Y, rr[2]); putw(a, X + d * 1, Y - 1, rr[3]); putw(a, X, Y, rr[2]); putw(a, X, Y - 1, rr[2])
            for k in range(1, 9):
                putw(a, X - d * k, Y, rr[1] if k % 2 else rr[3])
            putw(a, X - d * 9, Y + 1, rr[1])
    return frames


_SPR = {}


def leaf_sprite(kind, ramp, ang, sx, tone):
    """A loose leaf as a little sprite with its own outline: turned by ang, tilted by sx (cos of its tumble;
    below zero it shows its paler underside, near zero it is edge-on, a sliver). Returns (rgba, cx, cy)."""
    back = sx < 0
    sq = max(0.2, min(1.0, abs(sx)))
    key = (kind, ramp, int(round(ang / (math.pi / 16))) % 32, round(sq * 6), back, round(tone * 2))
    if key in _SPR:
        return _SPR[key]
    cells = leaf_cells(kind, ang, flip=back, sx=sq)
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    x0, y0 = min(xs), min(ys)
    a = blank(max(ys) - y0 + 3, max(xs) - x0 + 3)
    rr = R(ramp)
    draw_leaf(a, 1 - x0, 1 - y0, cells, tone - (0.6 if sq < 0.4 else 0), rr, back=back)
    a = outline(a, steps=2, lit_steps=1)
    _SPR[key] = (a, 1 - x0, 1 - y0)
    return _SPR[key]


FALLERS = [('maple9', 'ermaple', 4.0), ('maple9', 'ermaple', 3.0), ('maple7', 'ermaple', 4.5), ('maple7', 'eramber', 2.6),
           ('maple9', 'eramber', 2.4), ('willow', 'sage', 4.2), ('willow', 'erleaf', 5.0), ('maple7', 'erleaf', 4.6),
           ('willow', 'eryellow', 1.6)]


def leaves_plane(seed=105):
    """Leaves gliding on the breeze (they ride the plane's drift): red and gold maple leaves, five-pointed,
    and slim willow leaves, 6-9 px with their stalks, each turning round as it goes and tumbling - face
    on, edge on, its pale underside, face on again - in a lazy loop of sway and bob."""
    rng = random.Random(seed)
    frames = [blank(H, TW) for _ in range(N)]
    for i in range(34):
        x0, y0 = rng.uniform(0, TW), rng.uniform(30, 300)
        kind, ramp, tone = FALLERS[rng.randrange(len(FALLERS))] if i % 3 else FALLERS[i % 2]
        ph, ph2 = rng.uniform(0, 6.3), rng.uniform(0, 6.3)
        spin = rng.choice((-1, 1)) * rng.choice((1, 1, 2))
        flips = rng.choice((1, 2))
        th0 = rng.uniform(0, 6.3)
        A, B = rng.uniform(4, 9), rng.uniform(2, 4)
        for f in range(N):
            t = 2 * math.pi * f / N
            x = x0 + A * math.sin(t + ph)
            y = y0 + B * math.sin(2 * t + ph2) + 2 * math.cos(t + ph)
            spr, cx, cy = leaf_sprite(kind, ramp, th0 + spin * t, math.cos(flips * t + ph2), tone)
            paste(frames[f], spr, x - cx, y - cy)
    return frames


FLOAT_BOX = (248, 150, 200, 96)         # the floaters' sprite: x, y, w, h in the river's plane
FLOAT_T = 192                           # their loop: 12 s


def floaters(F, bank, rocks, seed=109):
    """Willow leaves letting go of the strands that hang over the water: each flutters down, lands with a
    ring, and rides the current down its own streamline at the water's speed - turning slowly, quickening
    into the rapids - until it slips behind a rock or is pulled under the white water; then it hangs on its
    strand again. A sprite layer on the river's plane looping every FLOAT_T frames, so a leaf is only ever
    in one place."""
    rng = random.Random(seed)
    bx0, by0, bw, bh = FLOAT_BOX
    frames = [blank(bh, bw) for _ in range(FLOAT_T)]
    psi, tau, wet = F['psi'], F['tau'], F['wet']
    sage = {tuple(c) for c in pixel.RAMPS['sage']}
    spots = []                                     # the lowest leaf on each strand of the willow (BANK_TREES)
    for x in range(330, 374):                     # left of the sacred rock, so they land in open water
        ys = [y for y in range(140, 180) if bank[y, x, 3] and tuple(int(v) for v in bank[y, x, :3]) in sage]
        if ys and not rocks[max(ys), x, 3]:
            spots.append((x, max(ys)))
    spots = spots[::max(1, len(spots) // 9)]
    rng.shuffle(spots)
    assert spots, 'no willow strands to hang the floating leaves on'
    for i in range(5):
        ax, ay = spots[i % len(spots)]
        kind, ramp, tone = ('willow', 'eryellow', 2.2) if i % 2 == 0 else ('willow', 'sage', 4.8)
        start = (i * FLOAT_T) // 5 + rng.randrange(-6, 6)
        # the fall: down to the water a little out from the bank, fluttering
        lx = ax - rng.uniform(2, 10)
        ly = far_y(lx) + rng.uniform(9, 20)
        while rocks[int(round(ly)), int(round(lx)), 3]:
            lx -= 1
        nf = int((ly - ay) * 1.4) + 8
        path = []
        for k in range(nf):
            u = k / nf
            path.append((ax + (lx - ax) * u + 2.5 * math.sin(u * 9 + i), ay + (ly - ay) * u ** 1.2,
                         0.5 * math.sin(u * 7) + 2.6 * u, math.cos(u * 11 + i), 'air'))
        # the ride: down the streamline through (lx, ly)
        yi, xi = int(round(ly)) - Y0, int(round(lx))
        pl = psi[yi, xi]
        t_land = tau[yi, xi]
        pts = []
        y = yi
        for x in range(xi, bx0 + 2, -1):
            lo, hi = max(0, y - 6), min(psi.shape[0], y + 7)
            col = np.where(wet[lo:hi, x], np.abs(psi[lo:hi, x] - pl), 9.0)
            y = lo + int(col.argmin())
            pts.append((x, y + Y0, tau[y, x]))
        ride = []
        r = 0
        while len(ride) < 150:
            tt = t_land + r
            k = next((j for j, q in enumerate(pts) if q[2] >= tt), None)
            if k is None:
                break
            x, y, _ = pts[k]
            if rocks[int(y), int(x), 3]:                           # behind a rock: gone
                break
            ride.append((x, y, 2.6 + 0.04 * r, 1.0, 'water'))
            r += 1
        sink = 8 if len(ride) >= 150 or not ride or ride[-1][0] <= bx0 + 4 else 0
        life = path + ride
        for k, (x, y, ang, sx, where) in enumerate(life):
            f = (start + k) % FLOAT_T
            spr, cx, cy = leaf_sprite(kind, ramp, ang, sx, tone - (0.6 if where == 'water' else 0))
            if sink and k >= len(life) - sink:
                spr = spr.copy()
                keep = (hgrid(np.arange(spr.shape[1])[None, :], np.arange(spr.shape[0])[:, None], k) <
                        (len(life) - k) / sink)
                spr[~keep] = 0
            paste(frames[f], spr, x - cx - bx0, y - cy - by0, wrap=False)
            if where == 'water' and k - len(path) < 10:                # the ring where it landed
                rad = 1.5 + (k - len(path)) * 0.6
                for q in range(24):
                    th = 2 * math.pi * q / 24
                    X, Y = int(round(lx + rad * math.cos(th) - bx0)), int(round(ly + rad * 0.45 * math.sin(th) - by0))
                    if 0 <= Y < bh and 0 <= X < bw and not frames[f][Y, X, 3] and wet[Y + by0 - Y0, X + bx0]:
                        put(frames[f], X, Y, C('erwater', 8 if k - len(path) < 5 else 7))
        for k in range(len(life), FLOAT_T):                           # back on its strand
            f = (start + k) % FLOAT_T
            spr, cx, cy = leaf_sprite(kind, ramp, 2.9, 1.0, tone)
            paste(frames[f], spr, ax - cx - bx0, ay - cy - by0, wrap=False)
    return frames


SCHOOL_BOX = (340, 276, 624, 64)        # the school's sprite: x, y, w, h in the river's plane
SCHOOL_T = 192                          # its loop: 12 s, one frame per tick
SCHOOL_PSI = 0.8                        # the streamline it follows: open water between the guardian and you


def school_plane(F, rocks_a=None, n=23, seed=117):
    """A school of small river fish running downstream with the current along the pool's near side:
    under the surface (half-seen through the water, tinted by it, wavering), loose and shifting - each
    fish weaving in and out of its place, beating its tail on its own clock, flashing silver as it turns -
    parting round the rocks, and fading down into the deep at either end of its run. None if the
    creature agent's sprite isn't there."""
    try:
        swim, m = _anim('river_school', 'swim')
    except (FileNotFoundError, OSError):
        return None
    facing = str(m.get('faces', m.get('facing', ''))) + ' ' + str(m.get('anchor_is', ''))
    if 'right' in facing.lower():                                   # the river runs right to left
        swim = [f[:, ::-1].copy() for f in swim]
        if 'anchor' in m:
            m = dict(m, anchor=[m['w'] - 1 - m['anchor'][0], m['anchor'][1]])
    flashes = [swim[i] for i in m.get('flash_frames', [])]
    swim = [f for i, f in enumerate(swim) if i not in set(m.get('flash_frames', []))]
    rng = random.Random(seed)
    bx, by, bw, bh = SCHOOL_BOX
    T = SCHOOL_T
    fh, fw = swim[0].shape[:2]
    ax, ay = m.get('anchor', [fw // 2, fh // 2])
    nf = len(swim)
    cyc = max(1, round(T * m.get('fps', 8) / FPS / nf))           # whole tail-beat cycles per loop
    psi, wet = F['psi'], F['wet']
    lane = np.array([Y0 + int(np.argmax(psi[:, x % TW] >= SCHOOL_PSI)) for x in range(TW)], float)
    lane = ndi.uniform_filter1d(lane, 31, mode='wrap')
    rocks = [r for r in RIVER_ROCKS if bx - 30 < r['x'] < bx + bw + 30 and r['y'] > by - 30]
    hide = np.zeros((bh, bw), bool)              # the rocks standing nearer than the school hide it
    if rocks_a is not None:
        for r in rocks:
            if r['y'] >= by + bh * 0.5:
                y0_, y1_ = int(r['y'] - r['h'] - 4), int(r['y'] + rock_ry(r) + 3)
                x0_, x1_ = int(r['x'] - r['rx'] - 4), int(r['x'] + r['rx'] + 5)
                sub = rocks_a[max(0, y0_):y1_, max(0, x0_):x1_, 3] > 0
                hy, hx = max(0, y0_) - by, max(0, x0_) - bx
                for (j, k) in zip(*np.nonzero(sub)):
                    if 0 <= hy + j < bh and 0 <= hx + k < bw:
                        hide[hy + j, hx + k] = True

    def part(x, y):                                                # swerve round the rocks
        d = 0.0
        for r in rocks:
            ry = rock_ry(r)
            k = math.exp(-((x - r['x']) / (r['rx'] + 10.0)) ** 2)
            side = 1.0 if y >= r['y'] else -1.0
            d += side * k * max(0.0, ry + 9 - abs(y - r['y']))
        return d

    WRc = R('erwater')
    teal = WRc[4].astype(np.float32)
    flash_c = np.array(RAMPS['erlight'][1], np.float32)
    own = np.unique(np.concatenate([f[f[..., 3] > 0, :3] for f in swim]), axis=0)
    pal = np.concatenate([own, WRc, R('erfoam'), np.array(RAMPS['erlight'], np.uint8)])
    looks = {}

    def look_(i, kind):
        key = (i, kind)
        if key not in looks:
            fr = flashes[i] if kind == 'flash' and flashes else swim[i]
            al = fr[..., 3] > 0
            rgb = fr[..., :3].astype(np.float32)
            if kind == 'flash':
                rgb = rgb if flashes else rgb * 0.45 + flash_c * 0.55
                alpha = 235
            else:
                k = 0.1 if kind == 'near' else 0.2
                rgb = rgb * (1 - k) + teal * k
                alpha = 218 if kind == 'near' else 190
            out = np.zeros_like(fr)
            out[..., :3] = quant_pal(rgb, pal)
            out[..., 3] = np.where(al, alpha, 0)
            looks[key] = out
        return looks[key]

    # a loose, lens-shaped cloud: each fish its own place in it, never closer than half a body to the next
    blen = int(m.get('length_px', fw * 0.7))
    span, half = 200.0, 15.0
    spots = []
    for _ in range(4000):
        if len(spots) >= n - 3:
            break
        u = rng.random()
        x_ = u * span
        y_ = rng.uniform(-1, 1) * half * math.sqrt(max(0.0, 1 - (2 * u - 1) ** 2)) * 1.1
        if all(abs(x_ - a_) >= blen * 1.5 + 2 or abs(y_ - b_) >= 7 for a_, b_ in spots):
            spots.append((x_, y_))
    tries = 0
    while len(spots) < n:                                           # and a few stragglers trailing behind
        tries += 1
        x_ = span + rng.uniform(24, 70 + tries * 0.05)
        y_ = rng.uniform(-9, 9)
        if all(abs(x_ - a_) >= blen * 1.5 + 2 or abs(y_ - b_) >= 7 for a_, b_ in spots):
            spots.append((x_, y_))
    plen = float(bw + 2 * fw)
    fish = []
    for (x_, y_) in spots:
        fish.append(dict(ph=(span + 70 - x_) / plen, dy=y_, ks=rng.choice((1, 2, 3)), ps=rng.random(),
                         vs=rng.uniform(1.5, 4.0), kw=rng.choice((2, 4, 6)), pw=rng.random(),
                         aw=rng.uniform(0.5, 1.4), off=rng.random(), deep=rng.random() < 0.22))
    lead = max(fish, key=lambda q: q['ph'])                         # furthest downstream
    x_hi, x_lo = bx + bw + fw, bx - fw
    frames = [blank(bh, bw) for _ in range(T)]
    for t in range(T):
        a = frames[t]
        for fi in sorted(fish, key=lambda q: q['dy'] + (1 if q['deep'] else 0)):
            # each fish surges and drops back a little on its own clock (whole cycles per loop: loop-safe)
            sfr = (t / T + fi['ph'] + fi['vs'] / plen * math.sin(2 * math.pi * (fi['ks'] * t / T + fi['ps']))) % 1.0
            th = 2 * math.pi * (fi['kw'] * t / T + fi['pw'])
            x = x_hi - sfr * (x_hi - x_lo)
            y = lane[int(x) % TW] + fi['dy'] + fi['aw'] * math.sin(th) + (1 if fi['deep'] else 0)
            y += part(x, y)
            turning = abs(math.cos(th)) < 0.1 and math.sin(th) * (1 if fi['dy'] > 0 else -1) > 0
            kind = 'flash' if turning else ('deep' if fi['deep'] else 'near')
            i = int(nf * ((cyc * t / T + fi['off']) % 1.0))
            if kind == 'flash' and flashes:
                i = (t + int(fi['off'] * 7)) % len(flashes)
            spr = look_(i, kind)
            fade = min(sfr, 1 - sfr) / 0.07                         # into the deep at either end
            X, Y = int(round(x - ax - bx)), int(round(y - ay - by))
            if fade < 1:
                spr = spr.copy()
                yy_, xx_ = np.mgrid[0:fh, 0:fw]
                spr[BAYER[(yy_ + Y) % 4, (xx_ + X) % 4] >= fade] = 0
            # under the surface: rows waver a pixel as the ripples pass over
            wav = int(round(0.6 * math.sin(Y * 0.7 + 2 * math.pi * 8 * t / T)))   # the whole fish wavers
            for r_ in range(fh):
                sh = wav
                row = spr[r_:r_ + 1]
                yw = Y + r_
                if not (0 <= yw < bh):
                    continue
                xs0 = X + sh
                xa, xb = max(0, xs0), min(bw, xs0 + fw)
                if xa >= xb:
                    continue
                src = row[0, xa - xs0:xb - xs0]
                okw = wet[min(wet.shape[0] - 1, max(0, yw + by - Y0)), (np.arange(xa, xb) + bx) % TW]
                msk = (src[:, 3] > 0) & okw & ~hide[yw, xa:xb]
                a[yw, xa:xb][msk] = src[msk]
            if fi is lead and fade >= 1:                            # a V of ripples on the surface over the lead
                hx, hy = X + int(fw * 0.15), Y + int(fh * 0.25)
                for k in range(2, 11):
                    for sd in (-1, 1):
                        xx_, yy_ = hx + k, hy + sd * int(k * 0.45)
                        if 0 <= yy_ < bh and 0 <= xx_ < bw and ((k + t) % 4) < 3:
                            a[yy_, xx_, :3] = WRc[8] if k < 6 else WRc[7]
                            a[yy_, xx_, 3] = 200 if k < 6 else 140
    return frames



def shafts():
    """Screen-fixed sunbeams slanting down from the upper left through the mist, softly breathing."""
    frames = []
    yy, xx = np.mgrid[0:H, 0:W]
    ang = np.arctan2(yy - SUN[1], xx - SUN[0])
    dist = np.hypot(xx - SUN[0], yy - SUN[1])
    beams = [(0.62, 0.035, 0.9), (0.78, 0.05, 0.7), (0.92, 0.03, 1.0), (1.05, 0.045, 0.6), (0.5, 0.025, 0.5),
             (1.18, 0.03, 0.5)]
    warm, pale = np.array(RAMPS['erlight'][0], np.uint8), np.array(RAMPS['erlight'][1], np.uint8)
    rng = random.Random(7)
    motes = [(rng.uniform(0, W), rng.uniform(60, H), rng.uniform(0.6, 1.6), rng.random()) for _ in range(90)]
    for f in range(N):
        v = np.zeros((H, W))
        for i, (a0, wd, k) in enumerate(beams):
            br = k * (0.75 + 0.25 * math.sin(2 * math.pi * f / N + i * 1.7))
            v += br * np.clip(1 - np.abs(ang - a0) / wd, 0, 1) ** 1.5
        v *= np.clip(1 - dist / 620.0, 0, 1) ** 0.7 * np.clip((yy - 64) / 90.0, 0, 1)
        q = np.floor(np.clip(v, 0, 1) * 3.2 + BAYER[yy % 4, xx % 4] * 0.6) / 3
        a = blank(H, W)
        a[..., :3] = np.where((q > 0.5)[..., None], pale, warm)
        a[..., 3] = np.clip(q * 255 * 0.24, 0, 255).astype(np.uint8)
        for (mx, my, sz, ph) in motes:                          # dust and spray drifting through the light
            t = (f / N + ph) % 1.0
            X, Y = int(mx + 6 * math.sin(2 * math.pi * t)) % W, int(my + 4 * math.cos(2 * math.pi * (t + ph)))
            if 0 <= Y < H and v[Y, X] > 0.25 and (f + int(ph * 8)) % 8 < 6:
                a[Y, X, :3] = pale
                a[Y, X, 3] = 150 if sz > 1.2 else 100
        frames.append(a)
    return frames


def floating_leaves(frames, F, seed=107):
    """A few leaves riding the current, down their streamlines at the water's speed."""
    rng = random.Random(seed)
    psi, tau, speed, wet = F['psi'], F['tau'], F['speed'], F['wet']
    gpsi = np.abs(np.gradient(psi, axis=0)) + 1e-6
    leaves = [(rng.uniform(0.1, 0.9), rng.uniform(0, N), rng.choice(('ermaple', 'ermaple', 'eryellow'))) for _ in range(9)]
    for (pl, t0, ramp) in leaves:
        on = wet & (np.abs(psi - pl) / gpsi < 0.5) & (speed > 0.7)
        ys, xs = np.nonzero(on)
        rr = R(ramp)
        for f in range(N):
            ph = (tau[ys, xs] - f - t0) % N
            hit = ph < np.minimum(1.0, 1.0 / np.maximum(speed[ys, xs], 0.1))
            for y, x in zip(ys[hit], xs[hit]):
                a = frames[f]
                for dx, dy, k in ((0, 0, 3), (1, 0, 4), (-1, 0, 2), (0, -1, 4), (1, 1, 1)):
                    yy_ = y + dy
                    if 0 <= yy_ < a.shape[0]:
                        a[yy_, (x + dx) % TW, :3] = rr[min(len(rr) - 1, k)]
    return frames


# ---------------------------------------------------------------- putting the river plane together
PINE_POOL = dict(x0=420, y0=56, w=210, h=150, base=(478, 192),
                 path=[(471, 170), (478, 142), (498, 120), (528, 106), (564, 97), (600, 92)],
                 pads=[(466, 150, 14, 5.5), (490, 123, 18, 6.5), (526, 100, 22, 7.5), (570, 90, 21, 6.5), (607, 85, 15, 5.5),
                       (548, 117, 14, 5.5), (452, 128, 14, 5.5), (510, 84, 12, 5)],
                 limbs=[[(477, 154), (464, 146), (455, 131)], [(538, 104), (549, 116)]])
PINE_NEAR = dict(x0=1060, y0=70, w=210, h=276, base=(1240, 344), r0=9.0, r1=3.0,
                 path=[(1228, 316), (1232, 286), (1214, 250), (1190, 226), (1176, 196), (1150, 170), (1118, 156)],
                 pads=[(1108, 146, 26, 8), (1148, 160, 22, 7), (1186, 184, 24, 8), (1214, 214, 18, 6.5),
                       (1132, 128, 20, 7), (1172, 140, 17, 6), (1084, 162, 16, 6), (1226, 190, 13, 5), (1102, 122, 13, 5),
                       (1158, 118, 12, 5), (1196, 160, 12, 5)],
                 limbs=[[(1196, 228), (1210, 214)], [(1180, 202), (1184, 186)], [(1160, 176), (1146, 160)],
                        [(1150, 170), (1134, 134)], [(1166, 182), (1172, 142)]])
MAPLE_CLIFF = dict(x0=630, y0=0, w=170, h=96, base=(742, 76), path=[(736, 58), (722, 42), (702, 32)],
                   limbs=[[(724, 46), (700, 52), (676, 64)], [(712, 36), (748, 26)]])
MAPLE_CROWN = [(706, 17, 17, 7.5), (735, 23, 14, 6.5), (682, 24, 13, 6), (762, 31, 10, 5.5), (668, 40, 13, 6),
               (700, 38, 16, 7), (738, 39, 13, 6), (675, 59, 13, 6), (655, 66, 10, 5), (694, 53, 9, 5)]
ROPE = ((405, 200), (446, 238), 7)                    # the sacred rope's ends on the two rocks, and its sag
BEADS = [(547, 113, 26, 0), (560, 104, 18, 1), (521, 115, 14, 2)]
SHRINE_AT = (900, 334)


def _sprite_at(spec, kind):
    o = (spec['x0'], spec['y0'])
    rel = lambda p: (p[0] - o[0], p[1] - o[1])
    if kind == 'pine':
        spr = pine(spec['w'], spec['h'], rel(spec['base']), [rel(p) for p in spec['path']],
                   [(p[0] - o[0], p[1] - o[1], p[2], p[3]) for p in spec['pads']], spec['x0'] % 997,
                   limbs=[[rel(p) for p in lp] for lp in spec['limbs']], r0=spec.get('r0', 6.5),
                   r1=spec.get('r1', 2.0))
    else:
        crown = [(c[0] - o[0], c[1] - o[1], c[2], c[3]) for c in MAPLE_CROWN]
        spr = maple(spec['w'], spec['h'], rel(spec['base']), [rel(p) for p in spec['path']], crown, 11,
                    limbs=[[rel(p) for p in lp] for lp in spec['limbs']])
    return spr, o


def roots_over_water(a, x, y, seed, n=6, reach=14):
    """Roots trailing from a tree's foot into the water."""
    rng = random.Random(seed)
    for _ in range(n):
        fx, fy = x + rng.uniform(-6, 6), y
        for k in range(int(reach * rng.uniform(0.5, 1.0))):
            putw(a, fx, fy, C('erbark', 2 if k % 3 else 3))
            fy += 1
            fx += rng.choice((-0.6, -0.3, 0, 0.3, 0.6))


def rocks_plane(seed=111):
    """Everything standing in front of the water at the river's depth: the rocks in the river, the sacred
    pair and their rope, the near shore, the guardian's shrine on its rock, the old pines and the maple."""
    a = blank(H, TW)
    order = sorted(RIVER_ROCKS, key=lambda r: r['y'])
    sprites = {}
    for r in order:
        spr, x, y = river_rock(r)
        sprites[r['seed']] = (spr, x, y)
    # trees behind the rocks of the far half
    for spec, kind in ((MAPLE_CLIFF, 'maple'), (PINE_POOL, 'pine')):
        spr, o = _sprite_at(spec, kind)
        paste(a, spr, *o)
    roots_over_water(a, 478, 188, 5, n=7, reach=10)
    for r in order:
        spr, x, y = sprites[r['seed']]
        paste(a, spr, x, y)
    # the sacred rope: wrapped round each rock, slung between them
    (x0, y0), (x1, y1), sag = ROPE
    for (cx, cy, half) in ((396, y0, 15), (452, y1, 12)):
        for dx in range(-half, half + 1):
            yb = cy + int(round(2.5 * (1 - (dx / half) ** 2)))
            for k in range(3):
                put(a, cx + dx, yb + k, C('errope', 4 if k == 0 else (1 if k == 2 else (3 if (dx + k) % 4 < 2 else 2))))
    rope_span(a, (x0, y0), (x1, y1), sag, 5)
    # the near shore, under everything else
    shore = near_shore(seed + 1)
    shore_plants(shore, seed + 2, avoid=((560, 760), (880, 920)), density=1.7)
    paste(a, shore, 0, 0, under=True)
    # the shrine on its rock
    sx, sy = SHRINE_AT
    L = [dict(c=(0, 8, 0), r=(28, 22, 20), n=30, seed=seed + 5, jit=0.06, planes=[((0, -1, 0), 0.55)])]
    rk = rock_sprite(L, 80, 50, 40, 26, ramp='erstone', seed=seed + 5, moss=0.45, cracks=3, strata=1)
    ys_ = np.nonzero(rk[..., 3].any(1))[0]
    paste(a, rk, sx - 40, sy - ys_.max())
    top = sy - ys_.max() + ys_.min()
    sh = shrine()
    paste(a, sh, sx - 18, top - sh.shape[0] + 9)
    # a few cairns of stacked river stones near the shrine
    for (cx, cy, n) in ((934, 330, 4), (866, 342, 3)):
        y = cy
        for k in range(n):
            rx_ = 5 - k
            L = [dict(c=(0, 0, 0), r=(rx_, 2.6, rx_ * 0.8), n=14, seed=seed + 40 + k + cx, jit=0.05)]
            st = rock_sprite(L, rx_ * 2 + 6, 10, rx_ + 3, 5, ramp='erstone' if k % 2 else 'erslate', seed=cx + k,
                             moss=0.0, cracks=0, lichen=0.3)
            paste(a, st, cx - rx_ - 3, y - 7)
            y -= 4
    spr, o = _sprite_at(PINE_NEAR, 'pine')
    paste(a, spr, *o)
    roots_over_water(a, 1240, 342, 9, n=6, reach=8)
    return a


def spray_plane(F, seed=113):
    """Animated, in front of the rocks: foam collars and pillows, the falls' mist and spray, glints on wet
    stone, the paper streamers and prayer beads stirring in the waterfall's breeze."""
    frames = collars(F)
    falls_spray(frames)
    wet_twinkles(frames)
    (x0, y0), (x1, y1), sag = ROPE
    pts = rope_span(blank(H, TW), (x0, y0), (x1, y1), sag, 5, fringe=False)
    for f in range(N):
        ph = 2 * math.pi * f / N
        for k, t in enumerate((0.22, 0.5, 0.78)):
            px, py = pts[int(t * (len(pts) - 1))]
            shide(frames[f], px - 1, py + 3, k, sway=1.6 * math.sin(ph + k * 1.3))
        for k, (bx, by, ln, kind) in enumerate(BEADS):
            beads(frames[f], bx, by, ln, k, sway=1.3 * math.sin(ph + k * 2.1), kind=kind)
    return frames


def build_planes(verbose=True):
    import time
    t0 = time.time()
    log = (lambda *s: print(f'{time.time() - t0:6.1f}s', *s)) if verbose else (lambda *s: None)
    F = travel_time(solve_flow())
    log('flow')
    bank = bank_plane()
    brow(bank)
    log('bank')
    water = water_frames(F)
    eddies(water, F)
    wakes(water, F)
    boils(water, F)
    whirlpools(water, F)
    haystacks(water, F)
    falls = falls_frames()
    pool_fx(water, F, bank, falls)
    river = []
    for f in range(N):
        a = blank(H, TW)
        a[Y0:Y1] = water[f]
        m = falls[f][..., 3] > 0
        a[m] = falls[f][m]
        river.append(a)
    log('river')
    rocks = rocks_plane()
    log('rocks')
    floats = floaters(F, bank, rocks)
    log('floaters')
    school = school_plane(F, rocks)
    log('school' if school else 'school: no sprite yet')
    spray = spray_plane(F)
    log('spray')
    planes = dict(
        sky=dict(frames=[sky()], screen=True),
        far=dict(frames=[haze(mountains(), 0.14)]),
        ridges=dict(frames=[haze(ridges(), 0.2)]),
        mist_far=dict(frames=[mist_band(168, 16, 7, alpha=0.75)]),
        mid=dict(frames=[mid_plane()]),
        mist_mid=dict(frames=[mist_band(196, 10, 9, alpha=0.8, ramp_lo=2, ramp_hi=4)]),
        bank=dict(frames=[bank]),
        river=dict(frames=river),
        floaters=dict(frames=floats, sprite=FLOAT_BOX[:2], step=1),
        rocks=dict(frames=[rocks]),
        spray=dict(frames=spray),
        life=dict(frames=dragonflies()),
        mist_low=dict(frames=[wisps(seed=11)]),
        front=dict(frames=[front_plane()]),
        leaves=dict(frames=leaves_plane()),
        shafts=dict(frames=shafts(), screen=True),
    )
    if school:
        assert 5760 % (len(school) * 1) == 0
        planes['school'] = dict(frames=school, sprite=SCHOOL_BOX[:2], step=1)
    planes.update(creature_planes())
    for k, p in planes.items():
        p['rate'] = RATE.get(k, RATE['river'])
        p['drift'] = DRIFT.get(k, 0.0)
    log('planes')
    return planes, F


# ---------------------------------------------------------------- the river's creatures (eel_river_creatures.py)
CREATURES = os.path.join(os.path.dirname(ROOT), 'creatures')
FISH_LEAP = (1000, 285)             # where the plum-seed fish breaks the surface (it lands ~96 px upstream)


def _anim(who, anim):
    d = os.path.join(CREATURES, who)
    m = json.load(open(os.path.join(d, f'{who}_{anim}.json')))
    sh = np.array(Image.open(os.path.join(d, m['sheet'] if 'sheet' in m else f'{who}_{anim}_sheet.png')).convert('RGBA'))
    w, h, c = m['w'], m['h'], m['sheet_cols']
    return [sh[(i // c) * h:(i // c + 1) * h, (i % c) * w:(i % c + 1) * w].copy() for i in range(m['frames'])], m


def _silhouette(frames):
    """A one-pixel dark line round what stands above the water (the rows above any drawn-under-water,
    half-transparent pixels), in the sprite's own darkest edge colour, so a creature reads against the
    mossy rock behind it."""
    al = np.stack([f[..., 3] for f in frames])
    part = ((al > 0) & (al < 255)).any((0, 2))
    ylim = int(np.argmax(part)) if part.any() else al.shape[1]
    edge = []
    for f in frames:
        op = f[..., 3] == 255
        e = op & ~ndi.binary_erosion(op)
        e[ylim:] = False
        edge.append(f[e, :3])
    cols = np.concatenate(edge)
    dark = cols[np.argmin(cols.astype(int) @ np.array([30, 59, 11]))]
    own = np.unique(np.concatenate([f[f[..., 3] == 255, :3] for f in frames[::8]]), axis=0)
    pal = np.concatenate([own, np.array(RAMPS['erlight'], np.uint8), np.array(RAMPS['ermist'][2:], np.uint8)])
    sun = np.array(RAMPS['erlight'][0], np.float32)
    out = []
    for f in frames:
        f = f.copy()
        op = f[..., 3] == 255
        r = ndi.binary_dilation(op) & (f[..., 3] == 0)
        r[ylim:] = False
        # a soft rim of sunlight on the edges that face the sun (up and to the left), two pixels deep
        open_ul = ~np.pad(op, ((1, 0), (1, 0)))[:-1, :-1] | ~np.pad(op, ((1, 0), (0, 0)))[:-1] | \
            ~np.pad(op, ((0, 0), (1, 0)))[:, :-1]
        rim1 = op & open_ul
        rim2 = op & ~rim1 & (np.pad(rim1, ((1, 0), (1, 0)))[:-1, :-1] | np.pad(rim1, ((1, 0), (0, 0)))[:-1])
        for m, k in ((rim1, 0.42), (rim2, 0.2)):
            m[ylim:] = False
            if m.any():
                mix = f[m, :3].astype(np.float32) * (1 - k) + sun * k
                f[m, :3] = quant_pal(mix[None], pal)[0]
        f[r, :3] = dark
        f[r, 3] = 255
        out.append(f)
    return out


def creature_planes():
    """Sprite-sized planes on the river's floor (parallax 0.6), each looping on its own clock: `step` page
    ticks per frame, every loop a divisor of the page's 5760-tick cycle.
      guardian  calm in the pool, then turns to you, holds your eye, turns back (8 fps, 18 s)
      fish      the plum-seed fish leaps the rapids upstream every 6 s"""
    idle, m = _anim('eel_guardian', 'idle')
    turn, _ = _anim('eel_guardian', 'turn_to_you')
    face, _ = _anim('eel_guardian', 'facing_idle')
    seq = _silhouette(idle * 2 + turn + face * 2 + turn[::-1])
    ax, ay = m['anchor']
    gx, gy = EEL_POOL[0] + EEL_POOL[2] // 2 - ax, EEL_POOL[1] - ay
    jump, jm = _anim('plum_seed_fish', 'jump')
    T = 96                                          # 6 s at 16 fps
    leap = [jump[min(len(jump) - 1, k * jm['fps'] // FPS)] for k in range(len(jump) * FPS // jm['fps'])]
    blank_f = np.zeros_like(jump[0])
    fish = leap + [blank_f] * (T - len(leap))
    fx = FISH_LEAP[0] - jm['path'][2][0]
    fy = FISH_LEAP[1] - jm['water_y']
    for n, fr, st in (('guardian', seq, 2), ('fish', fish, 1)):
        assert 5760 % (len(fr) * st) == 0, (n, len(fr), st)
    return dict(
        guardian=dict(frames=seq, sprite=(gx, gy), step=2),
        fish=dict(frames=fish, sprite=(fx, fy), step=1))


ORDER = ['sky', 'far', 'ridges', 'mist_far', 'mid', 'mist_mid', 'bank', 'river', 'floaters', 'rocks', 'fish',
         'spray', 'guardian', 'school', 'life', 'mist_low', 'front', 'leaves', 'shafts']
LOOK = dict(ray_div=36, ray_gain=1.35, ray_dist=640, ray_t=226, glow_t=214, sky_glow_t=244, light=(255, 242, 208),
            light_k=0.34, vig=(12, 30, 40), vig_k=0.42, tint=(0.9, 0.95, 1.0))


# ---------------------------------------------------------------- composing and the light pass (after ash_forest)
def compose(planes, order, f, cam, t=None):
    t = f / FPS if t is None else t
    out = np.zeros((H, W, 3), np.float32)
    skym = np.zeros((H, W), bool)
    tick = int(math.floor(t * FPS))
    for name in order:
        p = planes.get(name)
        if p is None:                   # a creature layer whose sprite hasn't been drawn yet
            continue
        if p.get('sprite'):
            a = p['frames'][(tick // p['step']) % len(p['frames'])]
            ox = int(math.floor(cam * p['rate'])) % TW
            sx0, sy = p['sprite']
            h, w = a.shape[:2]
            for sx in ((sx0 - ox) % TW, (sx0 - ox) % TW - TW):
                x0, x1 = max(0, sx), min(W, sx + w)
                y0, y1 = max(0, sy), min(H, sy + h)
                if x0 >= x1 or y0 >= y1:
                    continue
                v = a[y0 - sy:y1 - sy, x0 - sx:x1 - sx]
                al = v[..., 3:4].astype(np.float32) / 255.0
                out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - al) + v[..., :3] * al
                skym[y0:y1, x0:x1] &= ~(al[..., 0] > 0.5)
            continue
        a = p['frames'][f % len(p['frames'])]
        if p.get('screen'):
            view = a
        else:
            ox = int(math.floor(cam * p['rate'] + t * p.get('drift', 0.0))) % TW
            view = a[:, (np.arange(W) + ox) % TW]
        al = view[..., 3:4].astype(np.float32) / 255.0
        out = out * (1 - al) + view[..., :3] * al
        cov = al[..., 0] > 0.5
        if name == 'sky':
            skym |= cov
        elif name not in ('shafts',):
            skym &= ~cov
    return out, skym


def shade(rgb, skym, t):
    import ash_forest as AF
    AF.LOOK, AF.SUN = LOOK, SUN
    return AF.shade(rgb, skym, t)


def render(planes, t, cam, order=ORDER):
    f = int(t * FPS) % N
    rgb, sk = compose(planes, order, f, cam, t)
    return shade(rgb, sk, t)


# ---------------------------------------------------------------- export, previews, the page
def _crop(frames):
    al = np.zeros(frames[0].shape[:2], bool)
    for a in frames:
        al |= a[..., 3] > 0
    ys, xs = np.where(al)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def export(planes, out_dir, order=ORDER):
    """layers/<name>/<name>_sheet.png + <name>.json for every plane (cropped to the rows it holds; frames
    left to right, row by row), and scene.json with the spots for the river's creatures."""
    recs = {}
    order = [k for k in order if k in planes]
    for name in order:
        p = planes[name]
        fr = p['frames']
        x0, y0, x1, y1 = _crop(fr)
        if p.get('sprite'):
            x0, y0, x1, y1 = 0, 0, fr[0].shape[1], fr[0].shape[0]
        elif not p.get('screen'):
            x0, x1 = 0, fr[0].shape[1]
        w, h = x1 - x0, y1 - y0
        cols = max(1, min(len(fr), 4096 // w))
        rows = -(-len(fr) // cols)
        sheet = np.zeros((rows * h, cols * w, 4), np.uint8)
        for i, a in enumerate(fr):
            r, c = divmod(i, cols)
            sheet[r * h:(r + 1) * h, c * w:(c + 1) * w] = a[y0:y1, x0:x1]
        d = os.path.join(out_dir, 'layers', name)
        os.makedirs(d, exist_ok=True)
        Image.fromarray(sheet).save(os.path.join(d, f'{name}_sheet.png'), optimize=True)
        meta = dict(name=name, sheet=f'{name}_sheet.png', frames=len(fr), fps=FPS, w=w, h=h, sheet_cols=cols,
                    x=x0, y=y0, parallax=0.0 if p.get('screen') else p['rate'], drift=p.get('drift', 0.0),
                    tile_w=0 if p.get('screen') else TW)
        if p.get('sprite'):
            meta.update(x=int(p['sprite'][0]), y=int(p['sprite'][1]), fps=FPS // p['step'], step=p['step'])
        json.dump(meta, open(os.path.join(d, f'{name}.json'), 'w'), indent=1)
        recs[name] = meta
        print(f'{name:9s} {len(fr):3d}f {w}x{h} {os.path.getsize(os.path.join(d, name + "_sheet.png")) / 2 ** 20:.2f} MiB')
    xs = list(range(0, TW, 16))
    scene = dict(
        name='The Eel River', screen=[W, H], scale='integer, nearest-neighbour', fps=FPS, frames=N, tile_w=TW,
        scroll_px_per_s=SPEED, sun=list(SUN), look=LOOK, draw_order=order,
        layers={k: f'layers/{k}/{k}.json' for k in order},
        floor_plane='river',
        floor_parallax=RATE['river'],
        eel_pool=list(EEL_POOL),
        water_line_y=EEL_POOL[1],
        fish_jump=list(FISH_JUMP),
        creatures_draw_after='rocks (fish), spray (guardian), guardian (school: it swims in front of the coils)',
        creatures=[k for k in ('school', 'guardian', 'fish') if k in planes],
        river=dict(flows='right to left', far_bank_y=[round(float(far_y(x)), 1) for x in xs],
                   near_bank_y=[round(float(near_y(x)), 1) for x in xs], sample_x=xs,
                   falls=dict(x=FALLS_X, lip_y=FALLS_TOP, shelf_y=FALLS_LEDGE, plunge_y=POOL_BACK),
                   pool_x=list(POOL), shrine=list(SHRINE_AT), sacred_rope=[list(ROPE[0]), list(ROPE[1])]),
        notes=("eel_pool is [x, y, w] in the floor plane's tile (the 'river' plane, parallax 0.6): open deep water "
               "from x to x + w with its surface at y, nothing standing in it; the guardian rises there, in "
               "front of the waterfall. water_line_y is that surface. fish_jump is [x, y] in the same plane: a "
               "gap in the right-hand rapids, white water round it, room to leap (the river runs right to "
               "left, so a leap downstream goes toward smaller x). The creature layers (guardian, fish) "
               "are sprite-sized tiling layers on that plane; a layer's `step` is page ticks per frame "
               "(frame = floor(tick / step) mod frames). The fish leaps before 'spray'; the guardian "
               "draws after it so the falls' mist stays behind them."),
        how=("Each layer's screen x = x - floor(cam * parallax + t * drift) mod tile_w (also drawn one tile_w to the "
             "right); a layer with tile_w 0 is fixed to the screen. Frame = floor(t * fps) mod frames. Then the light "
             "pass (main_menu_wide/wide_shader.glsl with `look`) with the open-sky mask."))
    json.dump(scene, open(os.path.join(out_dir, 'scene.json'), 'w'), indent=1)
    return recs


def previews(planes, out_dir, seconds=20, fps=32, pan=24.0, cams=(560, 120, 1720), cam0=380.0):
    import subprocess
    P = os.path.join(out_dir, 'preview')
    os.makedirs(P, exist_ok=True)
    for i, cam in enumerate(cams):
        im = render(planes, 0.75, cam)
        Image.fromarray(im).resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(P, f'still_{i + 1}_3x.png'))
    mp4 = os.path.join(P, 'eel_river_1080p.mp4')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(fps), '-i', '-', '-vf', 'scale=1920:1080:flags=neighbor', '-c:v', 'libx264',
                          '-preset', 'slow', '-crf', '24', '-tune', 'animation', '-pix_fmt', 'yuv420p',
                          '-movflags', '+faststart', mp4], stdin=subprocess.PIPE)
    gif = []
    for k in range(seconds * fps):
        t = k / fps
        im = render(planes, t, cam0 + t * pan)
        p.stdin.write(im.tobytes())
        if k % (fps // FPS) == 0 and t < 6:
            gif.append(Image.fromarray(im))
    p.stdin.close()
    p.wait()
    pal = gif[len(gif) // 2].quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [g.quantize(palette=pal, dither=Image.Dither.NONE) for g in gif]
    q[0].save(os.path.join(P, 'eel_river.gif'), save_all=True, append_images=q[1:], duration=int(1000 / FPS), loop=0,
              optimize=True)


def page(scene_dir, out_html, start=560.0):
    """The scene as one playable page: the exported planes scroll in parallax (mist and leaves drifting on
    their own), wide_shader.glsl lights the frame. Built like ash_page.py."""
    import ash_page as APG
    import wide_page as WP
    sc = json.load(open(os.path.join(scene_dir, 'scene.json')))
    layers = []
    for k in sc['draw_order']:
        m = json.load(open(os.path.join(scene_dir, 'layers', k, k + '.json')))
        layers.append(dict(name=k, src=APG.uri(os.path.join(scene_dir, 'layers', k, m['sheet'])), x=m['x'], y=m['y'],
                           w=m['w'], h=m['h'], cols=m['sheet_cols'], frames=m['frames'], rate=m['parallax'],
                           drift=m.get('drift', 0.0), step=m.get('step', 1), tile=bool(m['tile_w'])))
    one = dict(src=APG.BLANK, x=0, y=0, w=1, h=1, cols=1, frames=1)
    data = dict(fps=sc['fps'], frames=sc['frames'], tile_w=sc['tile_w'], speed=sc['scroll_px_per_s'], horizon=999,
                sun=sc['sun'], start=start, look=dict(sc['look'], glint=[255, 255, 255]), layers=layers,
                title=one, post=dict(src=APG.BLANK, x=0, y=0), buttons=[], cursor=dict(one, hx=0, hy=0), motes=[],
                mote_near='#ffffff', mote_far='#ffffff')
    shader = open(os.path.join(os.path.dirname(WP.ROOT), 'main_menu_wide', 'wide_shader.glsl')).read()
    html = WP.PAGE
    for a, b in (
            ('<title>Summer Teahouse Menu</title>', '<title>The Eel River</title>'),
            ('aria-label="Main menu"', 'aria-label="The Eel River"'),
            ('<p>The view drifts on its own. Drag the scenery to look around; click a board on the signpost.</p>',
             '<p>The Eel River runs past on its own. Drag to look up and down the gorge.</p>'),
            ('#ui { cursor: none;', '#ui { cursor: grab;'),
            ('const i = f % l.frames', 'const i = Math.floor(f / (l.step || 1)) % l.frames'),
            ('function scene(f, cam) {', 'function scene(f, cam) { const T = f / D.fps;'),
            ('Math.floor(cam * l.rate) % TW', 'Math.floor(cam * l.rate + T * (l.drift || 0)) % TW')):
        assert a in html, a
        html = html.replace(a, b)
    html = html.replace('__DATA__', json.dumps(data)).replace('__SHADER__', shader)
    assert html.startswith('<title>The Eel River</title>')
    os.makedirs(os.path.dirname(os.path.abspath(out_html)), exist_ok=True)
    open(out_html, 'w').write(html)
    print(f'{out_html}: {os.path.getsize(out_html) / 2 ** 20:.1f} MiB')


def rebuild(out_dir=ROOT, video=True):
    """Build every plane, export the layers and scene.json, render the stills, GIF and video, write the page."""
    planes, F = build_planes()
    os.makedirs(out_dir, exist_ok=True)
    export(planes, out_dir)
    if video:
        previews(planes, out_dir)
    page(out_dir, os.path.join(out_dir, 'eel_river.html'))
    return planes


if __name__ == '__main__':
    rebuild(sys.argv[1] if len(sys.argv) > 1 else ROOT, video='--no-video' not in sys.argv)
