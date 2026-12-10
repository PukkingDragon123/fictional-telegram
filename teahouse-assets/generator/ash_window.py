"""The Ashwood Forest seen from the lumber hut: its window view and the exterior scene, in the
layers/outside format (each layer tiles every 1280 px and is 360 tall).

Built from the Ashwood flora (ashwood_forest/flora): every tree is one of the forest's own species -
heartscar, wrungbark, lantern, bell, veil, fistcrown and stiltroot ash - the big ones near, the far
versions of them further back, smaller and hazier; with the deadwood, grass, ferns, flowers,
mistberry, silence root, fungi, moss, rocks and leaf litter round them. The flora's own soil plates
are lifted out and every trunk is stood in one continuous forest floor per plane instead: its bark
carried down into the soil, roots going under a ragged soil line, soil heaped low against it in the
floor's own colours, grass, moss, litter and fungi growing round the foot, a soft contact shadow
falling away from the light. The floors rise and fall (several sheets per plane, crests lit on the
slopes that face the sun); a trodden path runs through the near floor. Grey and violet only.

Depth, back to front:

    00_sky           misty light, a pale sun up on the left                            0.04
    01_mist_far      fog banks and light shafts, drifting                              0.08   24 f
    02_far_forest    the far ashes, small and hazed, feet in fog                       0.12
    03_mid_trees     the far species on their floor, a deer grazing, ground fog        0.22   16 f
    04_life          glow-mites, ash wisps, lantern moths, butterflies, falling leaves 0.28   96 f
    05_near_trees    the big ashes on a rolling floor, the heartscar's split glowing   0.34   16 f
    06_undergrowth   the near floor: a path, stumps, logs, the tribe's log pile,
                     mistberry, silence root, ferns, flowers, grass, fungi, stones    0.62    8 f
    07_mist_low      ground fog and violet spirit-glow lying low, drifting             0.68   24 f
    08_wind          ash leaves and spores on the wind                                0.75   24 f

    python3 ash_window.py      # -> ashwood_forest/window_view/ (+ window_view.json, preview/)
"""
import json
import math
import os
import random
import sys
import time

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixel  # noqa: E402,F401
from pixel import PAL, RAMPS  # noqa: E402
import ash_palette as AP  # noqa: E402
import ash_flora  # noqa: E402,F401  (registers the 'ashmoss' ramp)
import ash_scenery as SC  # noqa: E402
import remake_outside_art as A  # noqa: E402
import remake_outside_trees as T  # noqa: E402
import remake_outside as R  # noqa: E402
from remake_outside import fbm, empty, ramp_arr, _stamp_sway, grid_sheet  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(ROOT, 'ashwood_forest', 'window_view')
FAUNA = os.path.join(ROOT, 'ashwood_forest', 'fauna')
HUT = os.path.join(ROOT, 'ashwood_forest', 'hut')
W, H = 1280, 360
F_TREE, F_PLANT, F_MIST, F_LIFE = 16, 8, 24, 96
DRIFT = 8.0 / 3.0                    # px/s steps that loop exactly over the pages' 480 s cycle

MOSS = tuple('ashmoss%d' % i for i in range(7))
SOIL = tuple('ashsoil%d' % i for i in range(7))


def _t(s, **kw):
    return A.Tpl([r for r in s.strip('\n').split('\n')], **kw)


TUMBLE = [_t('''
ab
bc
''', legend={'a': 'ashleaf5', 'b': 'ashleaf3', 'c': 'ashleaf1'}), _t('''
abc
''', legend={'a': 'ashleaf4', 'b': 'ashleaf3', 'c': 'ashleaf1'}), _t('''
.a
bc
''', legend={'a': 'ashleaf5', 'b': 'ashleaf2', 'c': 'ashleaf1'}), _t('''
a
b
c
''', legend={'a': 'ashleaf4', 'b': 'ashleaf3', 'c': 'ashleaf1'})]
VIOLET_LEAF = _t('''
.ab
bbc
''', legend={'a': 'spirit3', 'b': 'spirit2', 'c': 'spirit0'})


# ---------------------------------------------------------------- pixels
def _keys(a):
    return (a[..., 0].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 2].astype(np.int32)


SOIL_KEYS = np.array([(r << 16) | (g << 8) | b for (r, g, b) in RAMPS['ashsoil'][:4]])
_STEP = {}


def _step_key(k, n):
    if (k, n) not in _STEP:
        _STEP[(k, n)] = R._step_rgb(((k >> 16) & 255, (k >> 8) & 255, k & 255), n)
    return _STEP[(k, n)]


def step_px(img, mask, n):
    """Step the pixels of img under mask n places along their own ramps (palette-true light and shade)."""
    if n == 0 or not mask.any():
        return
    px = img[..., :3][mask]
    uk, inv = np.unique(_keys(px), return_inverse=True)
    out = np.array([_step_key(int(k), n) for k in uk], np.uint8)
    img[..., :3][mask] = out[inv.reshape(-1)]


def put(dst, src, x, y):
    """src over dst with its top-left at (x, y), wrapping round the tile."""
    x, y = int(x), int(y)
    w = src.shape[1]
    for ox in (x, x - W, x + W):
        if ox < W and ox + w > 0:
            SC.put(dst, src, ox, y)


def haze_rgb(a, k, tow='mist3'):
    """Pull a sprite k of the way toward the mist and snap it back onto the palette."""
    if k <= 0:
        return a
    b = a.copy()
    m = b[..., 3] > 0
    t = np.array(PAL[tow], np.float32)
    mixed = np.clip(b[..., :3].astype(np.float32) * (1 - k) + t * k + 0.5, 0, 255).astype(np.uint8)
    b[..., :3] = np.where(m[..., None], SC.snap_rgb(mixed), b[..., :3])
    return b


def rag(x, seed, amp=1.0):
    return int(round(amp * (1.1 * math.sin(x * 0.83 + seed) + 0.6 * math.sin(x * 2.1 + seed * 1.7))))


# ---------------------------------------------------------------- the flora, made ready to stand
_PREP = {}


def deepen(a, steps):
    """Step a sprite's colours along their own ramps, per ramp: steps = {'ashleaf': -2, 'mist': -1}."""
    from pixel import LOOKUP
    b = a.copy()
    m = b[..., 3] > 0
    px = b[..., :3][m]
    uk, inv = np.unique(_keys(px), return_inverse=True)
    out = []
    for k in uk:
        c = (int(k) >> 16 & 255, int(k) >> 8 & 255, int(k) & 255)
        hit = LOOKUP.get(c)
        out.append(R._step_rgb(c, steps.get(hit[0], 0)) if hit else c)
    b[..., :3][m] = np.array(out, np.uint8)[inv.reshape(-1)]
    return b


def keep_body(a, frac=0.1):
    """Drop the bits of a sprite that are not joined to its body (a chip drawn floating above a stump)."""
    from scipy.ndimage import label
    lab, n = label(a[..., 3] > 0, structure=np.ones((3, 3)))
    if n < 2:
        return a
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    keep = sizes >= sizes.max() * frac
    keep[0] = False
    b = a.copy()
    b[..., 3][~keep[lab]] = 0
    return b


def prep(name, haze=0.0, flip=False, scale=1.0, soil_rows=34, tow='mist3', deep=None):
    """A flora sprite ready to stand in my ground: its soil plate lifted out (kept as a heap mask, so the
    trunk can be carried down into the floor there), optionally scaled down (nearest), hazed toward
    the mist and mirrored."""
    key = (name, round(haze, 3), flip, scale, soil_rows, tow, tuple(sorted((deep or {}).items())))
    if key in _PREP:
        return _PREP[key]
    s = SC.flora(name)
    ax, ay = s['anchor']
    frames = []
    heap = np.zeros((s['h'], s['w']), bool)
    for i, a in enumerate(s['frames']):
        b = a.copy()
        if soil_rows:
            y0 = max(0, ay - soil_rows)
            sub = b[y0:]
            soil = np.isin(_keys(sub), SOIL_KEYS) & (sub[..., 3] > 0)
            if i == 0:
                heap[y0:] = soil
            sub[..., 3][soil] = 0
        if s['frames'][0].shape[0] < 120 and soil_rows:                # deadwood: no loose chips in the air
            b = keep_body(b)
        frames.append(b)
    if scale != 1.0:
        h, w = frames[0].shape[:2]
        nh, nw = max(1, int(round(h * scale))), max(1, int(round(w * scale)))
        ys = np.minimum(h - 1, ((np.arange(nh) + 0.5) / scale).astype(int))
        xs = np.minimum(w - 1, ((np.arange(nw) + 0.5) / scale).astype(int))
        frames = [AP.despeckle(f[ys][:, xs].copy()) for f in frames]
        heap = heap[ys][:, xs]
        ax, ay = int(ax * scale), min(nh - 1, int(round((ay + 0.5) * scale - 0.5)))
    if deep:
        frames = [deepen(f, deep) for f in frames]
    if haze:
        frames = [haze_rgb(f, haze, tow) for f in frames]
    if flip:
        frames = [f[:, ::-1].copy() for f in frames]
        heap = heap[:, ::-1].copy()
        ax = frames[0].shape[1] - 1 - ax
    out = dict(frames=frames, anchor=(ax, ay), heap=heap, w=frames[0].shape[1], h=frames[0].shape[0], name=name)
    _PREP[key] = out
    return out


def fauna(name, anim, haze=0.0, flip=False):
    d = os.path.join(FAUNA, name)
    meta = json.load(open(os.path.join(d, name + '.json')))
    e = [x for x in meta['animations'] if x['anim'] == anim][0]
    sh = np.asarray(Image.open(os.path.join(d, e['sheet'])).convert('RGBA'))
    w, h, cols = e['w'], e['h'], e['sheet_cols']
    frames = [sh[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w].copy() for i in range(e['frames'])]
    frames = [haze_rgb(f, haze) for f in frames]
    ax, ay = e['anchor']
    if flip:
        frames = [f[:, ::-1].copy() for f in frames]
        ax = w - 1 - ax
    return dict(frames=frames, anchor=(ax, ay), w=w, h=h)


GRASS = ['hushblade_s', 'hushblade_m', 'hushblade_l', 'wispgrass_s', 'wispgrass_m', 'wispgrass_l', 'ashsedge_s',
         'ashsedge_m', 'ashsedge_l', 'curlgrass_s', 'curlgrass_m', 'curlgrass_l', 'hushblade_m_mirror',
         'wispgrass_m_mirror', 'ashsedge_m_mirror', 'curlgrass_m_mirror']
GRASS_S = [g for g in GRASS if g.endswith('_s')] + ['hushblade_m', 'curlgrass_m', 'ashsedge_m']
LITTER = ['leaf_litter_a', 'leaf_litter_b'] * 4 + ['leaf_litter_violet', 'twig_litter_a', 'twig_litter_b']
MOSSES = ['cushion_moss_s', 'cushion_moss_l', 'ashlace_lichen', 'pixiecup_lichen']
FUNGI = ['ashcap_cluster', 'wispcap_cluster', 'bonestalk_cluster', 'ashcap_wispcap_cluster']
FERNS = ['hushfern_0', 'hushfern_1', 'ghostlace_fern', 'wraithtongue_fern', 'crownfern']
FLOWERS = ['moonlily_0', 'moonlily_1', 'spiritbell_0', 'spiritbell_1', 'gloamthistle_0', 'gloamthistle_1', 'ashlily_0',
           'ashlily_1', 'duskbluebell_0', 'duskbluebell_1', 'staranemone_0', 'staranemone_1', 'wispclover_0',
           'wispclover_1', 'candlespire_0', 'wraithpipe_0', 'wraithpipe_1']


def small(name, haze=0.0, flip=False):
    return prep(name, haze, flip, soil_rows=0)


# ---------------------------------------------------------------- the ground
def floor_line(base, amp, seed, waves=((2, 1.0), (4, 0.7), (9, 0.35), (19, 0.15))):
    """The crest of a sheet of ground: long rises and falls (it tiles)."""
    rng = random.Random(seed)
    xs = np.arange(W)
    n = np.zeros(W)
    for kk, am in waves:
        n += am * np.sin(2 * np.pi * kk * xs / W + rng.random() * 6.28)
    return np.round(base + n * amp).astype(int)


def ground_sheet(top, seed, base, drop=2.0, depth_px=60, lo=1, tufts=0, tuft_tone=None):
    """A sheet of forest floor from the crest top(x) down: big soft patches of grey moss over ash-soil,
    darker toward us, the slopes that face the sun (left) a step lighter near the crest, the crest
    itself a lit line. Optional static tufts in clumps on the moss."""
    a = empty()
    yy, xx = np.mgrid[0:H, 0:W]
    m = yy >= top[None, :]
    d = np.clip((yy - top[None, :]) / depth_px, 0, 1.4)
    moss = fbm(xx, yy * 4.0, 9, seed, octaves=3) > 0.42
    wig = fbm(xx, yy * 2, 20, seed + 3, octaves=2) - 0.5
    slope = (np.roll(top, 6) - np.roll(top, -6)) / 12.0             # > 0: the ground climbs to the right
    lit = np.clip(np.round(slope * 2.2), -1, 1)[None, :] * (d < 0.35)
    tone = np.clip(base - np.floor(d * drop + wig * 0.9).astype(int) + lit.astype(int), lo, 6)
    a[m, :3] = np.where(moss[m, None], ramp_arr(MOSS)[tone[m]], ramp_arr(SOIL)[tone[m]])
    a[m, 3] = 255
    crest = (yy == top[None, :])
    ct = np.clip(base + 1 + lit[0].astype(int), 0, 6)
    a[crest, :3] = np.where(moss[crest, None], ramp_arr(MOSS)[ct[None, :].repeat(H, 0)[crest]],
                            ramp_arr(SOIL)[ct[None, :].repeat(H, 0)[crest]])
    if tufts:
        rng = random.Random(seed + 9)
        clump = fbm(xx, yy * 3, 14, seed + 5, octaves=2)
        ts = A.TUFT_S + [t.flipped() for t in A.TUFT_S]
        tm = A.TUFT_M + [t.flipped() for t in A.TUFT_M]
        for _ in range(tufts):
            x = rng.randrange(W)
            y = top[x] + 2 + int(rng.random() ** 1.6 * 60)
            if y >= H or clump[y, x] < 0.48:
                continue
            dd = (y - top[x]) / depth_px
            t = rng.choice(ts if dd < 0.3 else tm)
            _stamp_sway(a, t, x, y, int(tone[y, x]) + (tuft_tone or 0), MOSS)
        drifts = fbm(xx, yy * 3, 10, seed + 21, octaves=2)
        for _ in range(tufts // 8):                                     # fallen leaves and twigs lying in drifts
            x = rng.randrange(W)
            y = top[x] + 3 + int(rng.random() ** 1.3 * 70)
            if y >= H or drifts[y, x] < 0.58:
                continue
            spr = small(rng.choice(LITTER), 0.0, rng.random() < 0.5)
            put(a, spr['frames'][0], x - spr['anchor'][0], y - spr['anchor'][1])
    return a


# ---------------------------------------------------------------- standing things in the ground
def stand(spr, fx, fy, sheet, seed, sink=0, dress=None, soil_h=3):
    """Something rooted in a sheet of ground with its foot at (fx, fy)."""
    a0 = spr['frames'][0]
    ax, ay = spr['anchor']
    rows = a0[max(0, ay - sink - 5):max(1, ay - sink + 2), :, 3] > 0
    cols = np.nonzero(rows.any(0))[0]
    if len(cols) == 0:
        cols = np.array([ax])
    return dict(spr=spr, fx=int(fx), fy=int(fy), sheet=sheet, seed=seed, sink=sink, x0=int(cols.min() - ax),
                x1=int(cols.max() - ax), dress=dress or [], soil_h=soil_h)


def contact_shadow(img, s, strength=1.0):
    """The soft shadow round a foot, falling right (away from the light), as ramp steps in the ground."""
    fx, fy, x0, x1 = s['fx'], s['fy'], s['x0'], s['x1']
    span = max(4, x1 - x0)
    cx = fx + (x0 + x1) / 2 + span * 0.22
    rx, ry = span * 0.62 + 4, 3.0 + span * 0.025
    yy, xx = np.mgrid[0:H, 0:W]
    dx = ((xx - cx + W / 2) % W - W / 2) / rx
    q = dx * dx + ((yy - fy - 1) / ry) ** 2
    m1 = (q < 1) & (img[..., 3] > 0) & (yy >= fy - 2)
    step_px(img, m1, -1)
    if strength > 0.5:
        m2 = (q < 0.38) & (img[..., 3] > 0) & (yy >= fy - 1)
        step_px(img, m2, -1)


def heap_paint(s, ground, spr0):
    """What goes where the flora's soil plate was: above a low soil line the trunk's own bark carried
    down into the ground (a step darker, the foot in shade); below it soil in the floor's colours,
    lit on the left and shaded on the right; nothing where only bare plate stood high in the air."""
    spr = s['spr']
    hy, hx = np.nonzero(spr['heap'])
    if not len(hx):
        return []
    ax, ay = spr['anchor']
    a0 = spr0
    out = []
    fx, fy, sink = s['fx'], s['fy'], s['sink']
    by_col = {}
    for y, x in zip(hy, hx):
        by_col.setdefault(x, []).append(y)
    for x, ys in by_col.items():
        ys = sorted(ys)
        yt = ys[0]
        src = [yy for yy in range(yt - 1, max(-1, yt - 7), -1) if a0[yy, x, 3] > 0 and not spr['heap'][yy, x]]
        X = (fx + x - ax) % W
        for j, y in enumerate(ys):
            Y = fy + sink + y - ay
            if not 0 <= Y < H:
                continue
            soil_line = fy - s['soil_h'] + rag(X, s['seed'], 0.8)
            if Y >= soil_line:
                g = ground[min(H - 1, fy + 2 + (fy - Y) // 2), X]
                if g[3] == 0:
                    continue
                c = tuple(int(v) for v in g[:3])
                n = 1 if (y == yt and x + fx - ax < fx) else (-1 if x - ax > 2 else 0)
                c = R._step_rgb(c, n)
            elif src:
                b = a0[src[j % len(src)], x, :3]
                c = R._step_rgb(tuple(int(v) for v in b), -1)
            else:
                continue
            out.append((Y, X, c))
    return out


def dress_foot(s, rng, near=True, haze=0.0, n_mult=1.0, grass=None, fungi=0.3, ferns=0.15, moss=0.4):
    """Grass, litter, moss and fungi growing round a foot, in front of where the roots go in."""
    out = []
    x0, x1 = s['x0'], s['x1']
    span = x1 - x0
    n = int((span / 9 + 2) * n_mult)
    for _ in range(n):
        dx = rng.uniform(x0 - 4, x1 + 4)
        y = s['fy'] + rng.randint(0, 3)
        q = rng.random()
        if q < 0.55:
            nm = rng.choice(grass or (GRASS if near else GRASS_S))
            out.append((small(nm, haze, rng.random() < 0.5), s['fx'] + dx, y, rng.randrange(8)))
        elif q < 0.82:
            out.append((small(rng.choice(LITTER), haze, rng.random() < 0.5), s['fx'] + dx, y + 1, 0))
        elif q < 0.82 + moss * 0.3:
            out.append((small(rng.choice(MOSSES[:2]), haze, rng.random() < 0.5), s['fx'] + dx, y, 0))
    for _ in range(int(rng.random() < fungi) + int(rng.random() < fungi * 0.5)):
        dx = rng.choice((x0 * rng.uniform(0.4, 0.9), x1 * rng.uniform(0.4, 0.9)))
        out.append((small(rng.choice(FUNGI), haze, rng.random() < 0.5), s['fx'] + dx, s['fy'] + rng.randint(-1, 1), 0))
    if rng.random() < ferns:
        dx = rng.choice((x0 - rng.uniform(0, 10), x1 + rng.uniform(0, 10)))
        out.append((small(rng.choice(FERNS), haze, rng.random() < 0.5), s['fx'] + dx, s['fy'] + 2, rng.randrange(8)))
    out.sort(key=lambda d: d[2])
    return out


def compose_plane(sheets, stands, nf, overlays=None):
    """nf frames of a plane: its sheets of ground back to front, each with the things standing on it
    (by depth): the thing, its bark carried into the soil, its roots cut by the soil line, what grows
    at its foot. overlays(f, a, k): extra drawing after sheet k."""
    sh = []
    grounds = []
    acc = empty()
    for k, img in enumerate(sheets):
        img = img.copy()
        for s in stands:
            if s['sheet'] == k and s['spr'] is not None and s.get('shadow', 1.0) > 0:
                contact_shadow(img, s, s.get('shadow', 1.0))
        m = img[..., 3] > 0
        acc = acc.copy()
        acc[m] = img[m]
        grounds.append(acc)
        sh.append((img, m))
    for s in stands:
        s['heap_px'] = heap_paint(s, grounds[s['sheet']], s['spr']['frames'][0]) if s['spr'] is not None else []
    order = sorted(range(len(stands)), key=lambda i: (stands[i]['sheet'], stands[i]['fy']))
    frames = []
    for f in range(nf):
        a = empty()
        for k, (img, m) in enumerate(sh):
            a[m] = img[m]
            for i in order:
                s = stands[i]
                if s['sheet'] != k:
                    continue
                spr = s['spr']
                if spr is not None and not s.get('hidden'):
                    fr = spr['frames'][f % len(spr['frames'])]
                    ax, ay = spr['anchor']
                    put(a, fr, s['fx'] - ax, s['fy'] + s['sink'] - ay)
                    for (Y, X, c) in s['heap_px']:
                        a[Y, X, :3] = c
                        a[Y, X, 3] = 255
                    g = grounds[k]
                    lo = s['fy'] + s['sink'] + 8
                    for x in range(s['x0'] - 1, s['x1'] + 2):
                        X = (s['fx'] + x) % W
                        cut = s['fy'] - 1 + rag(X, s['seed'])
                        a[cut:lo, X] = g[cut:lo, X]
                for (d, x, y, ph) in s['dress']:
                    dfr = d['frames'][(f + ph) % len(d['frames'])]
                    dax, day = d['anchor']
                    put(a, dfr, x - dax, y - day)
            if overlays:
                overlays(f, a, k)
        frames.append(a)
    return frames


# ---------------------------------------------------------------- 00 sky, 01 far mist
def sky():
    """Misty light, deeper overhead: bands of the mist ramp handed over with a short ordered dither,
    lighter toward the ground fog, and a pale sun up on the left with a few rings of glow round it."""
    a = empty()
    a[..., 3] = 255
    yy, xx = np.mgrid[0:H, 0:W]
    bands = [(0, 1.0), (64, 2.0), (124, 3.0), (176, 4.0)]
    v = np.zeros(H + 40)
    for y in range(H + 40):
        k = max(i for i, (y0, _) in enumerate(bands) if y >= y0)
        v[y] = bands[k][1]
        if k + 1 < len(bands) and y > bands[k + 1][0] - 12:
            v[y] += (y - (bands[k + 1][0] - 12)) / 12.0
    wave = (fbm(xx, yy * 0.6, 7, 61, octaves=3) - 0.5) * 40                # the bands lie like layers of fog
    v2 = v[np.clip((yy + wave).astype(int), 0, H + 39)]
    sx, sy = 250, 60
    d = np.hypot(((xx - sx + W / 2) % W - W / 2), (yy - sy) * 1.1)
    k = np.floor(v2 + 0.5).astype(int)
    d2 = d + 2.0 * (fbm(xx, yy, 24, 62, octaves=2) - 0.5)                  # the halo's rings, a little soft-edged
    ring = np.where(d2 < 15, 5, np.where(d2 < 27, 4, np.where(d2 < 44, 3, 0)))
    k = np.maximum(k, ring)
    a[..., :3] = ramp_arr(['mist%d' % i for i in range(7)])[np.clip(k, 0, 6)]
    a[d < 7, :3] = PAL['lamp5']
    a[(d >= 7) & (d < 9), :3] = PAL['mist6']
    return a


def mist_far():
    """Fog banks low behind the far trees, each drifting a few pixels back and forth, and pale shafts of
    the sun slanting down through them."""
    rng = random.Random(81)
    banks = [(rng.uniform(0, W), rng.uniform(150, 205), rng.uniform(100, 240), rng.uniform(8, 15), rng.uniform(0, 6.3))
             for _ in range(10)]
    yy, xx = np.mgrid[0:H, 0:W]
    shafts = np.zeros((H, W), np.uint8)
    for (x0, wdt, al) in ((150, 22, 34), (230, 12, 26), (330, 30, 30), (420, 14, 22)):
        u = (xx - (x0 + (yy - 60) * 0.55))
        m = (np.abs(u) < wdt) & (yy > 70) & (yy < 250)
        fade = np.where(yy > 200, 0.5, 1.0)
        shafts = np.maximum(shafts, np.where(m, (al * fade * np.where(np.abs(u) < wdt * 0.5, 1.0, 0.6)), 0).astype(np.uint8))
    out = []
    for f in range(F_MIST):
        a = empty()
        sm = shafts > 0
        a[sm, :3] = PAL['mist5']
        a[sm, 3] = shafts[sm]
        for i, (cx, cy, rx, ry, ph) in enumerate(banks):
            dx_ = 6 * math.sin(2 * math.pi * f / F_MIST + ph)
            ex = ((xx - cx - dx_ + W / 2) % W - W / 2) / rx
            ey = (yy - cy) / ry
            edge = 1 + 0.25 * (fbm(xx - int(dx_), yy * 3, 30, 82 + i, octaves=2) - 0.5)
            q = ex * ex + ey * ey
            m = (q < edge) & (ey < 0.6)
            a[m, :3] = PAL['mist5' if i % 3 else 'mist4']
            a[m, 3] = np.maximum(a[m, 3], 70 if i % 3 else 60)
            core = (q < edge * 0.45) & (ey < 0.3)
            a[core, 3] = 105
        out.append(a)
    return out


# ---------------------------------------------------------------- the trees, plane by plane
FAR_NAMES = ['far_heartscar_ash', 'far_wrungbark_ash', 'far_lantern_ash', 'far_bell_ash', 'far_veil_ash',
             'far_fistcrown_ash', 'far_stiltroot_ash']
# how deep each far sprite's own base flare goes under the soil line (its mound is in the bark's colours)
FAR_SINK = {'far_heartscar_ash': 9, 'far_wrungbark_ash': 4, 'far_lantern_ash': 4, 'far_bell_ash': 2,
            'far_veil_ash': 4, 'far_fistcrown_ash': 5, 'far_stiltroot_ash': 2}


def _cycle(names, n, rng, gap=4):
    """n names, no name again within `gap` of itself (so no tree repeats on one screen)."""
    out = []
    while len(out) < n:
        c = [x for x in names if x not in out[-gap:]]
        out.append(rng.choice(c))
    return out


def fog_band(yb, th, c, dens, seed, dx=0):
    """One lumpy bank of ground fog (RGBA, stepped alpha): a rolling top, thicker toward the ground."""
    yy, xx = np.mgrid[0:H, 0:W]
    a = empty()
    xs = (xx - dx) % W
    lump = fbm(xs, yy * 0 + seed, 10, 131 + seed, octaves=3)
    roll = np.abs(np.sin(xs * 2 * np.pi / W * (9 + seed % 5 * 3) + seed)) ** 0.6
    top = yb - th * (0.2 + 1.3 * lump * (0.5 + 0.5 * roll))
    d = (yy - top) / th
    al = np.where(d < 0.3, 60, np.where(d < 0.8, 95, 125)) * dens
    al = np.where(d > 1.3, al * 0.5, al)
    m = (d > 0) & (d < 1.8) & (al > 18)
    a[m, :3] = PAL[c]
    a[m, 3] = al[m].astype(np.uint8)
    return a


def _over(a, fog):
    out = Image.fromarray(a)
    out.alpha_composite(Image.fromarray(fog))
    return np.array(out)


def far_forest():
    """The far ashes: the far species, smaller and hazier row by row, standing on the far floor with
    their feet in the fog; dense enough to make a wall of trunks and crowns going back into the mist."""
    rng = random.Random(91)
    rows = [(184, 0.5, 0.56, 30), (193, 0.62, 0.42, 26), (203, 0.76, 0.3, 20)]       # feet y, scale, haze, count
    a = empty()
    for ri, (fy0, sc, hz, n) in enumerate(rows):
        top = floor_line(fy0 - 4, 2.0, 92 + ri)
        sheet = ground_sheet(top, 93 + ri, 3, drop=1.0, lo=2)
        sheet = haze_rgb(sheet, hz, 'mist4')
        sheet[top.max() + 26:] = 0                                       # only its far edge shows
        names = _cycle(FAR_NAMES, n, rng, gap=5)
        stands = []
        for i in range(n):
            x = (i + rng.uniform(0.15, 0.85)) * W / n
            spr = prep(names[i], hz, rng.random() < 0.5, sc, soil_rows=0, tow='mist4',
                       deep={'ashleaf': -2, 'mist': -1, 'spirit': -1})
            sink = int(round(FAR_SINK[names[i]] * sc))
            fy = top[int(x) % W] + 3 + rng.randint(0, 3)
            stands.append(stand(spr, x, fy, 0, 300 + ri * 40 + i, sink=sink))
            stands[-1]['shadow'] = 0
        layer = compose_plane([sheet], stands, 1)[0]
        layer = _over(layer, fog_band(fy0 + 8, 10, 'mist4', 0.75, 7 + ri))
        a[layer[..., 3] > 0] = layer[layer[..., 3] > 0]
    return a


MID_DEER = [(424, True), (1224, False)]                 # in the gaps between the near trunks


def mid_trees():
    """The middle wood: the far species at their own size, a little hazed, on a floor of two rolling
    sheets; deer grazing among them; fog lying in the hollows, drifting."""
    rng = random.Random(31)
    tops = [floor_line(206, 3.0, 32), floor_line(218, 3.5, 33)]
    sheets = [haze_rgb(ground_sheet(tops[0], 34, 3, drop=1.5, lo=2, tufts=500), 0.24, 'mist4'),
              haze_rgb(ground_sheet(tops[1], 35, 3, drop=2.0, lo=1, tufts=700), 0.12, 'mist4')]
    n = 14
    names = _cycle(FAR_NAMES, n, rng, gap=5)
    stands = []
    for i in range(n):
        k = i % 2 if i not in (3, 9) else 1
        x = (i + rng.uniform(0.2, 0.8)) * W / n
        hz = 0.24 if k == 0 else 0.12
        spr = prep(names[i], hz, rng.random() < 0.5, soil_rows=0, tow='mist4', deep={'ashleaf': -1, 'mist': -1})
        fy = tops[k][int(x) % W] + rng.randint(3, 8 if k == 0 else 12)
        s = stand(spr, x, fy, k, 500 + i, sink=FAR_SINK[names[i]])
        s['shadow'] = 0.4
        s['dress'] = dress_foot(s, rng, near=False, haze=0.25 + hz, n_mult=0.8, fungi=0.15, ferns=0.1)
        stands.append(s)
    deer = []
    for (x, flip) in MID_DEER:
        spr = fauna('deer_far', 'graze', 0.14, flip)
        spr = dict(spr, heap=np.zeros((spr['h'], spr['w']), bool))
        fy = tops[1][x] + 7
        s = stand(spr, x, fy, 1, 700 + x)
        s['x0'], s['x1'] = -12, 12
        s['hidden'] = True                                     # its shadow is in the floor; it is drawn over the fog
        s['shadow'] = 0.4
        stands.append(s)
        deer.append((spr, x, fy))
    frs = compose_plane(sheets, stands, F_TREE)
    out = []
    for f, a in enumerate(frs):
        dx = int(round(6 * math.sin(2 * math.pi * f / F_TREE)))
        a = _over(a, fog_band(213, 9, 'mist4', 0.5, 3, dx))
        for (spr, x, fy) in deer:                              # the deer grazing, a few short blades at its hooves
            put(a, spr['frames'][f % len(spr['frames'])], x - spr['anchor'][0], fy - spr['anchor'][1])
            for j, ddx in enumerate((-9, -2, 6, 12)):
                _stamp_sway(a, A.TUFT_S[j % len(A.TUFT_S)], x + ddx, fy + 1 + j % 2, 3, MOSS)
        a = _over(a, fog_band(238, 10, 'mist4', 0.4, 4, -dx))
        out.append(a)
    return out


# the near ashes: (species, foot x, sheet, mirrored, haze); the hero heartscar on the front sheet
NEAR = [('stiltroot_ash', 60, 1, False, 0.0), ('heartscar_ash', 300, 2, False, 0.0),
        ('fistcrown_ash', 470, 0, True, 0.14), ('veil_ash', 592, 1, False, 0.0), ('lantern_ash', 736, 2, False, 0.0),
        ('wrungbark_ash', 846, 0, True, 0.14), ('bell_ash', 966, 1, False, 0.0), ('fistcrown_ash', 1112, 2, False, 0.0)]


def _split_glow(a, spr_frame, x, y, f):
    """The heartscar's violet split breathing: the bark round it washed violet, wider as it swells."""
    sp = np.isin(_keys(spr_frame), np.array([_keys(np.array([[PAL['spirit%d' % i]]]))[0, 0] for i in (3, 4, 5)]))
    sp &= spr_frame[..., 3] > 0
    sp[:int(spr_frame.shape[0] * 0.4)] = False                         # the split in the trunk, not violet leaves
    sp[int(spr_frame.shape[0] * 0.88):] = False                        # nor the violet litter at its foot
    if not sp.any():
        return
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * f / F_TREE)
    from scipy.ndimage import binary_dilation
    r1 = binary_dilation(sp, iterations=2 + int(round(pulse * 2)))
    r2 = binary_dilation(r1, iterations=3)
    h, w = sp.shape
    for ring, k in ((r2 & ~r1, 0.16 + 0.08 * pulse), (r1 & ~sp, 0.3 + 0.1 * pulse)):
        ys, xs = np.nonzero(ring)
        Y, X = ys + y, (xs + x) % W
        ok = (Y >= 0) & (Y < H)
        Y, X = Y[ok], X[ok]
        m = a[Y, X, 3] > 0
        Y, X = Y[m], X[m]
        if not len(Y):
            continue
        rgb = a[Y, X, :3].astype(np.float32) * (1 - k) + np.array(PAL['spirit3'], np.float32) * k
        a[Y, X, :3] = SC.snap_rgb(np.clip(rgb + 0.5, 0, 255).astype(np.uint8)[None])[0]


def near_trees():
    """The big ashes, each a whole species, on a rolling floor of three sheets (back ones a little
    hazed); the hero heartscar in front with its violet split breathing."""
    rng = random.Random(51)
    tops = [floor_line(238, 4.0, 52), floor_line(252, 4.5, 53), floor_line(268, 4.0, 54)]
    sheets = [haze_rgb(ground_sheet(tops[0], 55, 4, drop=1.5, lo=2, tufts=500), 0.1),
              ground_sheet(tops[1], 56, 3, drop=2.0, lo=1, tufts=600),
              ground_sheet(tops[2], 57, 3, drop=2.2, lo=1, tufts=900)]
    stands = []
    hero = None
    for i, (name, x, k, flip, hz) in enumerate(NEAR):
        spr = prep(name, hz, flip)
        fy = tops[k][x % W] + (4 if k == 0 else rng.randint(5, 9))
        s = stand(spr, x, fy, k, 900 + i, soil_h=3 if k else 2)
        s['dress'] = dress_foot(s, rng, near=True, haze=hz, n_mult=1.4)
        stands.append(s)
        if name == 'heartscar_ash':
            hero = s

    def glow(f, a, k):
        if hero and k == hero['sheet']:
            fr = hero['spr']['frames'][f % 16]
            ax, ay = hero['spr']['anchor']
            _split_glow(a, fr, hero['fx'] - ax, hero['fy'] - ay, f)
    return compose_plane(sheets, stands, F_TREE, overlays=glow)


# ---------------------------------------------------------------- 06 undergrowth: the near floor
def _rings(a, cx, cy, rx, ry, heart='spirit2', seed=0):
    """A sawn end: bark rim, pale sapwood, growth rings, a violet heart, a check crack; lit top left."""
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            q = math.hypot(dx, dy)
            if q > 1 or not 0 <= y < a.shape[0]:
                continue
            X = x % a.shape[1]
            if q > 0.86:
                c = 'ash2' if dx + dy > 0 else 'ash4'
            elif q < 0.22:
                c = heart if q < 0.14 else 'spirit1'
            else:
                ring = int(q * rx * 0.7 + 0.3 * math.sin(math.atan2(dy, dx) * 3 + seed)) % 2
                lit = dx + dy < -0.2
                c = ('ashsoil6' if lit else 'ashsoil5') if ring else ('ashsoil5' if lit else 'ashsoil4')
            a[y, X, :3] = PAL[c]
            a[y, X, 3] = 255
    ang = seed * 1.7
    for k in range(int(rx * 0.8)):
        x = int(cx + math.cos(ang) * (k + 2) * 0.9)
        y = int(cy + math.sin(ang) * (k + 2) * 0.9 * ry / rx)
        if 0 <= y < a.shape[0]:
            a[y, x % a.shape[1], :3] = PAL['ashsoil2']


def log_pile(seed):
    """Logs the tribe cut and stacked: their sawn ends facing us, a pyramid of them."""
    rng = random.Random(seed)
    spr = empty(80, 96)
    rows = [(5, 9.0), (4, 8.6), (3, 8.2), (2, 8.0)]
    y = 76
    for (n, r) in rows:
        x0 = 48 - (n - 1) * r
        for i in range(n):
            rr = r * rng.uniform(0.85, 1.05)
            _rings(spr, x0 + i * 2 * r + rng.uniform(-1, 1), y - rr * 0.95, rr, rr * 0.95,
                   'spirit2' if rng.random() < 0.3 else 'ashsoil3', rng.randrange(9))
        y -= r * 1.7
    spr = T.finish(AP.despeckle(spr))
    ys = np.nonzero(spr[..., 3].any(1))[0]
    return dict(frames=[spr], anchor=(48, int(ys.max())), heap=np.zeros(spr.shape[:2], bool), w=96, h=80)


def path_mask(top):
    """A trodden path through the near floor: wide at the bottom edge, narrowing and winding back to
    the far edge of the floor, where the grass closes over it."""
    yy, xx = np.mgrid[0:H, 0:W]
    t = np.clip((yy - top[None, :]) / (H - top.mean()), 0, 1)
    cx = 430 + 70 * (1 - t) ** 1.5 - 26 * np.sin(t * 3.4)
    hw = 7 + 40 * t ** 1.2
    e = fbm(xx, yy * 2, 40, 201, octaves=2) - 0.5
    return (np.abs(xx - cx) < hw + 3 * e) & (yy >= top[None, :] + 3)


# hand-placed pieces of the near floor: (flora name or 'pile', x, depth 0 back .. 1 front, mirrored)
UNDER = [('ashroot_arch', 250, 0.08, False), ('stump_sawn', 150, 0.55, False), ('log_hollow', 870, 0.5, False),
         ('pile', 640, 0.22, False), ('stump_axe', 760, 0.78, True), ('stump_hollow', 1040, 0.3, False),
         ('log_shelf', 1200, 0.12, True), ('mossy_stone_a', 560, 0.72, False), ('mossy_stone_b', 598, 0.82, True),
         ('mossy_stone_c', 1130, 0.7, False), ('mossy_stone_b', 40, 0.4, False),
         ('mistberry_bramble_0', 70, 0.15, False), ('mistberry_bramble_1', 700, 0.42, True),
         ('mistberry_bramble_2', 990, 0.72, False), ('mistberry_bramble_1', 1250, 0.5, False),
         ('silence_root_1', 330, 0.6, False), ('silence_root_0', 1090, 0.12, True), ('silence_root_2', 515, 0.35, False),
         ('silence_root_0', 820, 0.88, False)]
FERN_CLUMPS = [(120, 0.25), (330, 0.3), (690, 0.75), (950, 0.25), (1180, 0.75), (220, 0.85)]
FLOWER_DRIFTS = [(60, 0.7), (610, 0.55), (800, 0.25), (930, 0.85), (1150, 0.4)]


def undergrowth():
    """F_PLANT frames of the near floor: a rolling sheet with a path worn through it, the tribe's stumps,
    logs and log pile and the forest's stones, brambles and silence root rooted in it, ferns in clumps,
    flowers in drifts, grass everywhere off the path."""
    rng = random.Random(71)
    top = floor_line(288, 3.5, 72)
    sheet = ground_sheet(top, 73, 3, drop=1.6, depth_px=70, lo=1)
    pm = path_mask(top)
    yy = np.mgrid[0:H, 0:W][0]
    pt = np.clip(4 - ((yy - top[None, :]) / 30).astype(int) + (fbm(np.mgrid[0:H, 0:W][1], yy * 3, 30, 77, 2) > 0.6), 2, 5)
    sheet[pm, :3] = ramp_arr(SOIL)[pt[pm]]
    edge = pm & ~np.roll(pm, 1, 1) | pm & ~np.roll(pm, -1, 1)
    step_px(sheet, edge, -1)
    gy = lambda x, dp: int(top[int(x) % W] + 10 + dp * (H - 14 - top[int(x) % W] - 10))
    stands = []
    for i, (name, x, dp, flip) in enumerate(UNDER):
        if name == 'pile':
            spr = log_pile(5)
        elif name.startswith(('stump', 'log', 'ashroot')):
            spr = prep(name, 0, flip, soil_rows=30)
        else:
            spr = prep(name, 0, flip, soil_rows=0)
        sink = 2 if name.startswith('mossy') else 0
        s = stand(spr, x, gy(x, dp), 0, 1300 + i, sink=sink, soil_h=2)
        big = name.startswith(('stump', 'log', 'ashroot', 'pile'))
        s['shadow'] = 1.0 if big or name.startswith('mossy') else 0.4
        if name.startswith(('log', 'ashroot')):
            s['dress'] = dress_foot(s, rng, near=True, n_mult=0.5, fungi=0.9, ferns=0.6, grass=GRASS_S)
        elif big or name.startswith('mossy'):
            s['dress'] = dress_foot(s, rng, near=True, n_mult=1.0, fungi=0.7 if big else 0.2, ferns=0.5)
        else:
            s['dress'] = dress_foot(s, rng, near=True, n_mult=0.6, fungi=0.0, ferns=0.0, moss=0.1)
        stands.append(s)
    # plants on their own: ferns in clumps, flowers in drifts, grass all over (not on the path)
    plants = []
    for (x, dp) in FERN_CLUMPS:
        for _ in range(rng.randint(2, 4)):
            px = x + rng.uniform(-30, 30)
            plants.append((rng.choice(FERNS), px, gy(px, dp) + rng.randint(-6, 6)))
    for (x, dp) in FLOWER_DRIFTS:
        kinds = rng.sample(FLOWERS, 2)
        for _ in range(rng.randint(4, 6)):
            px = x + rng.uniform(-36, 36)
            plants.append((rng.choice(kinds), px, gy(px, dp) + rng.randint(-8, 8)))
    yy_, xx_ = np.mgrid[0:H + 8, 0:W]
    clump = fbm(xx_, yy_ * 3, 12, 74, octaves=2)
    n = 0
    while n < 100:                                                    # grass in clumps, bigger toward us
        px = rng.randrange(W)
        y = rng.randint(int(top[px]) + 3, H + 6)
        if clump[y, px] < 0.54:
            continue
        near = (y - top[px]) / (H - top[px])
        pool = [g for g in GRASS if g.endswith('_s')] if near < 0.25 else \
            ([g for g in GRASS if not g.endswith('_s')] if near > 0.6 else GRASS)
        plants.append((rng.choice(pool), px, y))
        n += 1
    for _ in range(90):
        px = rng.uniform(0, W)
        y = rng.randint(int(top[int(px)]) + 4, H)
        plants.append((rng.choice(LITTER + LITTER[:2]), px, y))
    for _ in range(30):
        px = rng.uniform(0, W)
        plants.append((rng.choice(MOSSES), px, rng.randint(int(top[int(px)]) + 6, H)))
    plants = [p for p in plants if not (0 <= int(p[2]) < H and pm[int(p[2]), int(p[1]) % W]) or p[0] in LITTER]
    # the plants join the stands' dressing so everything is drawn in depth order
    loose = []
    for (nm, x, y) in plants:
        d = small(nm, 0, rng.random() < 0.5)
        loose.append(dict(spr=None, fx=int(x), fy=int(y), sheet=0, seed=0, sink=0, x0=0, x1=0,
                          dress=[(d, x, y, rng.randrange(8))], soil_h=0))
    return compose_plane([sheet], stands + loose, F_PLANT)


# ---------------------------------------------------------------- 04 life, 07 low mist, 08 wind
LIFE_Y, LIFE_H = 20, 240


def _put_t(a, t, x, y, al=255):
    for yy in range(t.h):
        Y = int(y) + yy
        if not 0 <= Y < a.shape[0]:
            continue
        for xx in range(t.w):
            if t.mask[yy, xx]:
                X = (int(x) + xx) % a.shape[1]
                a[Y, X, :3] = t.cols[yy, xx]
                a[Y, X, 3] = al


def _halo(a, x, y, r, c, al):
    """A soft glow round a light, in two stepped rings of partial alpha."""
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            q = (dx * dx + dy * dy) / (r * r)
            if q > 1:
                continue
            Y, X = int(y) + dy, (int(x) + dx) % W
            if 0 <= Y < a.shape[0] and a[Y, X, 3] < 255:
                v = al if q < 0.35 else al // 2
                if v > a[Y, X, 3]:
                    a[Y, X] = (*PAL[c], v)


def life():
    """Glow-mites blinking among the trunks, ash wisps drifting with their soft violet light, lantern
    moths and stained-glass butterflies fluttering, ash leaves coming down. F_LIFE frames, a band
    (0, LIFE_Y, W, LIFE_H)."""
    frames = [np.zeros((LIFE_H, W, 4), np.uint8) for _ in range(F_LIFE)]
    rng = random.Random(41)
    mite = fauna('glowmite_violet', 'flap')
    wisp = fauna('ash_wisp', 'flap')
    moth = fauna('lantern_moth', 'flap')
    fly = fauna('stained_glass_butterfly', 'flap')
    for i in range(5):                                                # ash wisps, halo first
        cx, cy = rng.uniform(0, W), rng.uniform(110, LIFE_H - 30)
        ax_, ay_, ph = rng.uniform(16, 40), rng.uniform(5, 12), rng.uniform(0, 6.3)
        for f in range(F_LIFE):
            t = 2 * math.pi * f / F_LIFE
            x, y = cx + ax_ * math.sin(t + ph), cy + ay_ * math.sin(2 * t + ph)
            br = 0.5 + 0.5 * math.sin(t * 3 + ph)
            _halo(frames[f], x, y, 9 + int(br * 3), 'spirit3', 60 + int(br * 30))
            fr = wisp['frames'][(f // 2 + i) % len(wisp['frames'])]
            put_band(frames[f], fr, x - wisp['anchor'][0], y - wisp['anchor'][1])
    for i in range(70):                                               # glow-mites
        cx, cy = rng.uniform(0, W), rng.uniform(60, LIFE_H - 16)
        ax_, ay_ = rng.uniform(4, 22), rng.uniform(3, 10)
        ph, per, blink = rng.uniform(0, 6.3), rng.choice((1, 2, 3)), rng.randrange(16)
        for f in range(F_LIFE):
            t = 2 * math.pi * f / F_LIFE
            x = cx + ax_ * math.sin(t * per + ph)
            y = cy + ay_ * math.sin(2 * t * per + ph * 1.3)
            fr = mite['frames'][(f + blink) % 16]
            put_band(frames[f], fr, x - 2, y - 2)
    for i, (spr, n) in enumerate(((moth, 4), (fly, 3))):              # moths and butterflies
        for j in range(n):
            cx, cy = rng.uniform(0, W), rng.uniform(70, LIFE_H - 40)
            ax_, ay_, ph = rng.uniform(14, 36), rng.uniform(5, 14), rng.uniform(0, 6.3)
            for f in range(F_LIFE):
                t = 2 * math.pi * f / F_LIFE
                x = cx + ax_ * math.sin(t * 2 + ph) + 3 * math.sin(t * 9 + ph)
                y = cy + ay_ * math.sin(t * 3 + ph) - 2 * abs(math.sin(t * 12 + ph))
                fr = spr['frames'][(f + j) % len(spr['frames'])]
                put_band(frames[f], fr, x - spr['anchor'][0], y - spr['anchor'][1])
    for i in range(28):                                               # ash leaves coming down
        x0, y0 = rng.uniform(0, W), rng.uniform(0, 100)
        fall, drift, ph = rng.uniform(70, 140), rng.uniform(10, 40), rng.randrange(F_LIFE)
        for f in range(F_LIFE):
            u = ((f - ph) % F_LIFE) / F_LIFE
            x = x0 + drift * u + 5 * math.sin(2 * math.pi * u * 2 + i)
            y = y0 + fall * u
            if y < LIFE_H - 4:
                t_ = VIOLET_LEAF if i % 7 == 0 else TUMBLE[(f // 3 + i) % 4]
                _put_t(frames[f], t_, x, y, 255 if 0.06 < u < 0.94 else 130)
    return frames, (0, LIFE_Y)


def put_band(a, src, x, y):
    x, y = int(round(x)), int(round(y))
    w = src.shape[1]
    for ox in (x, x - W, x + W):
        if ox < W and ox + w > 0:
            SC.put(a, src, ox, y)


def mist_low():
    """Ground fog lying round the feet of the near trees and over the near floor, drifting a little back
    and forth, and here and there a soft violet glow in it, breathing."""
    bands = [(262, 11, 'mist4', 0.42), (300, 9, 'mist3', 0.36)]
    glows = [(300, 252, 46, 9), (930, 262, 40, 8), (610, 300, 36, 7), (1180, 296, 44, 8)]
    yy, xx = np.mgrid[0:H, 0:W]
    out = []
    for f in range(F_MIST):
        a = empty()
        for i, (yb, th, c, dens) in enumerate(bands):
            dx = int(round(8 * math.sin(2 * math.pi * f / F_MIST + i * 1.7)))
            fb = fog_band(yb, th, c, dens, i + 1, dx)
            sel = fb[..., 3] > a[..., 3]
            a[sel] = fb[sel]
        for j, (gx, gy, rx, ry) in enumerate(glows):
            br = 0.5 + 0.5 * math.sin(2 * math.pi * f / F_MIST + j * 1.6)
            q = (((xx - gx + W / 2) % W - W / 2) / (rx * (0.85 + 0.15 * br))) ** 2 + ((yy - gy) / ry) ** 2
            for lim, al, c in ((1.0, 34, 'spirit2'), (0.45, 52, 'spirit3')):
                m = q < lim
                a[m, :3] = PAL[c]
                a[m, 3] = int(al * (0.75 + 0.35 * br))
        out.append(a)
    return out


def wind():
    """Ash leaves and pale spores carried across on the wind, F_MIST frames."""
    rng = random.Random(151)
    frames = [empty() for _ in range(F_MIST)]
    for i in range(40):
        x0, y0 = rng.uniform(0, W), rng.uniform(20, 300)
        drift, fall = rng.uniform(80, 180), rng.uniform(20, 60)
        ph, leaf = rng.randrange(F_MIST), rng.random() < 0.55
        violet = rng.random() < 0.15
        for f in range(F_MIST):
            u = ((f - ph) % F_MIST) / F_MIST
            x = x0 + drift * u + 4 * math.sin(2 * math.pi * u * 2 + i)
            y = y0 + fall * u + 5 * math.sin(2 * math.pi * u + i)
            al = 255 if 0.1 < u < 0.9 else 120
            if leaf:
                _put_t(frames[f], VIOLET_LEAF if violet else TUMBLE[(f // 2 + i) % 4], x, y, al)
            else:
                X, Y = int(x) % W, int(y)
                if 0 <= Y < H:
                    frames[f][Y, X] = (*PAL['silroot5'], al)
                    if (f + i) % 3 == 0 and Y + 1 < H:
                        frames[f][Y + 1, X] = (*PAL['silroot3'], al // 2)
    return frames


# ---------------------------------------------------------------- all of it, export, previews
def all_layers():
    t = time.time()
    out = [('00_sky', [sky()], 0.04, None), ('01_mist_far', mist_far(), 0.08, 8, None, DRIFT),
           ('02_far_forest', [far_forest()], 0.12, None)]
    print('  far %.1fs' % (time.time() - t))
    out.append(('03_mid_trees', mid_trees(), 0.22, 8))
    print('  mid %.1fs' % (time.time() - t))
    lf, off = life()
    out.append(('04_life', lf, 0.28, 12, off))
    out.append(('05_near_trees', near_trees(), 0.34, 8))
    print('  near %.1fs' % (time.time() - t))
    out.append(('06_undergrowth', undergrowth(), 0.62, 6))
    print('  under %.1fs' % (time.time() - t))
    out.append(('07_mist_low', mist_low(), 0.68, 8, None, 2 * DRIFT))
    out.append(('08_wind', wind(), 0.75, 8))
    print('  all %.1fs' % (time.time() - t))
    return out


def _parts(layer):
    name, frames, par, fps = layer[:4]
    off = layer[4] if len(layer) > 4 else None
    drift = layer[5] if len(layer) > 5 else 0.0
    return name, frames, par, fps, off, drift


def export(layers, out=OUT):
    os.makedirs(out, exist_ok=True)
    for fn in os.listdir(out):
        if fn.endswith('.png'):
            os.remove(os.path.join(out, fn))
    recs = []
    for layer in layers:
        name, frames, par, fps, off, drift = _parts(layer)
        Image.fromarray(frames[0]).save(os.path.join(out, name + '.png'), optimize=True)
        rec = dict(name=name, file='window_view/%s.png' % name, parallax=par, tile_width=W, frames=len(frames),
                   w=int(frames[0].shape[1]), h=int(frames[0].shape[0]))
        if off:
            rec.update(x=off[0], y=off[1])
        if drift:
            rec.update(drift=round(drift, 6), drift_note='px/s on its own, a multiple of 8/3 (loops in 480 s): '
                                                          'screen_x -= t * drift')
        if len(frames) > 1:
            sh, cols = grid_sheet(frames)
            Image.fromarray(sh).save(os.path.join(out, name + '_sheet.png'), optimize=True)
            rec.update(sheet='window_view/%s_sheet.png' % name, fps=fps, sheet_cols=cols, sheet_columns=cols)
        recs.append(rec)
    note = ('The Ashwood Forest seen from the lumber hut, in the layers/outside format: each layer tiles every 1280 px '
            'and is 360 tall; draw back to front at screen_x = -camera_x * parallax (minus t * drift for the mist), '
            'repeated every tile_width. Cropped layers (x, y, w, h) sit at (x, y) inside each tile. Sheets are '
            'grids: frames left to right, sheet_cols to a row. Mist layers use stepped partial alpha. For a window: '
            'draw these, then the room. For the exterior scene: the same layers fill a 640x360 screen; the forest '
            'floor runs from y ~186 (far, in the mist) to 360 (near). Trees are the Ashwood flora species '
            '(ashwood_forest/flora). Built by generator/ash_window.py.')
    with open(os.path.join(os.path.dirname(out), 'window_view.json'), 'w') as fh:
        json.dump(dict(part='ashwood_window_view', note=note, layers=recs), fh, indent=1)
    return recs


def _frame_of(layer, f, t=None):
    name, frames, par, fps, off, drift = _parts(layer)
    if t is None:
        t = f / 8.0
    fr = frames[int(t * (fps or 8) + 1e-6) % len(frames)]
    return name, fr, par, off or (0, 0), drift, t


def view(layers, cam, width=640, f=0):
    """What a camera at cam sees (no room)."""
    cv = Image.new('RGBA', (width, H), (0, 0, 0, 255))
    for layer in layers:
        name, a, par, (ox, oy), drift, t = _frame_of(layer, f)
        im = Image.fromarray(a)
        x = int(math.floor(cam * par + t * drift)) % W
        x = -x
        while x < width:
            cv.alpha_composite(im, (x + ox, oy)) if x + ox >= 0 else cv.paste(im, (x + ox, oy), im)
            x += W
    return cv


def hut_view(layers, f=0, cam_win=480, dy=30):
    """The hut's three rooms with the view in their windows, as ash_hut_build composes them (its window
    camera and horizon offset), without the lighting pass."""
    cams = [(0, 640, 0), (640, 1280, 640), (1280, 1920, 1444)]
    img = Image.new('RGBA', (1920, H), (0, 0, 0, 255))
    for (x0, x1, cam) in cams:
        cv = Image.new('RGBA', (1920, H), (0, 0, 0, 255))
        for layer in layers:
            name, a, par, (ox, oy), drift, t = _frame_of(layer, f)
            im = Image.fromarray(a)
            x = (int(round(cam * (1 - par))) + int(round(-cam_win * (1 - par))) - int(math.floor(t * drift))) % W - W
            while x < 1920:
                cv.alpha_composite(im, (x + ox, oy - dy)) if x + ox >= 0 and oy - dy >= 0 else \
                    cv.paste(im, (x + ox, oy - dy), im)
                x += W
        img.paste(cv.crop((x0, 0, x1, H)), (x0, 0))
    for nm in ('11_room_shell_furnished', '20_counter', '30_foreground', '40_light_overlay'):
        p = os.path.join(HUT, 'layers', 'room', nm + '.png')
        if os.path.exists(p):
            img.alpha_composite(Image.open(p).convert('RGBA'))
    return img


def previews(layers, out=OUT):
    d = os.path.join(out, 'preview')
    os.makedirs(d, exist_ok=True)
    for fn in os.listdir(d):
        os.remove(os.path.join(d, fn))
    full = view(layers, 0, W)
    for i in range(2):
        full.crop((i * 640, 0, i * 640 + 640, 360)).resize((1920, 1080), Image.NEAREST).save(
            os.path.join(d, 'full_view_%d_3x.png' % i))
    full.save(os.path.join(d, 'full_view_1x.png'))
    for cam in (0, 900):
        im = view(layers, cam, 640)
        im.save(os.path.join(d, 'exterior_cam%d_1x.png' % cam))
        im.resize((1920, 1080), Image.NEAREST).save(os.path.join(d, 'exterior_cam%d_3x.png' % cam))
    hv = hut_view(layers)
    hv.save(os.path.join(d, 'hut_rooms_1x.png'))
    hv.crop((800, 40, 1130, 220)).resize((990, 540), Image.NEAREST).save(os.path.join(d, 'through_window_3x.png'))
    hv.crop((1690, 50, 1840, 210)).resize((450, 480), Image.NEAREST).save(
        os.path.join(d, 'through_window_room3_3x.png'))
    hv.crop((640, 0, 1280, 360)).resize((1920, 1080), Image.NEAREST).save(os.path.join(d, 'hut_room2_3x.png'))
    frs = []
    for f in range(32):
        frs.append(hut_view(layers, f).crop((800, 40, 1130, 220)).resize((660, 360), Image.NEAREST).convert('RGB'))
    frs[0].save(os.path.join(d, 'through_window.gif'), save_all=True, append_images=frs[1:], duration=125, loop=0)


def main():
    layers = all_layers()
    recs = export(layers)
    for r in recs:
        print('  %-16s %dx%d  frames %3d  parallax %.2f%s%s' % (
            r['name'], r['w'], r['h'], r['frames'], r['parallax'],
            '  at (%d, %d)' % (r['x'], r['y']) if 'x' in r else '', '  drift %.3f' % r['drift'] if 'drift' in r else ''))
    previews(layers)


if __name__ == '__main__':
    main()
