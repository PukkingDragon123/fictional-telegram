"""The Ashwood Forest seen from the lumber hut: its window view and the exterior scene, in the
layers/outside format (each layer tiles every 1280 px and is 360 tall), drawn with the teahouse
remake's engine (remake_outside*.py): trees built limb by limb with hand-drawn leaf clusters, clean
massing, one selective outline per object, hand-drawn tufts, clear depth.

The forest: the trees were purple and alive with spirits; the tribe took their wood, the spirits left
and the trees died to ash. Silver-grey dead ash with dark interlacing furrows, some bare, some holding
sparse masses of ashen silver-lilac leaves, a few last violet ones, now and then a split in a trunk
glowing violet. Low mist between the trunks, a pale sun through fog. Nothing is green.

Depth, back to front, every plane a continuous forest floor receding toward the mist (the feet of
the trees at the height their distance puts them, roots diving into the soil, soil and litter heaped
against them, no mounds or platforms):

    00_sky           pale misty light, a soft sun up on the left                     0.04
    01_mist_far      fog banks, drifting a little                                    0.08   24 f
    02_far_forest    rows of trunks fading into the mist, their feet in fog           0.12
    03_mid_trees     the middle wood, hazed, swaying                                 0.22   16 f
    04_life          glow-mites drifting and pulsing, moths, ash leaves falling      0.28   96 f
    05_near_trees    the big dead ash trees, cut by the frame, violet splits         0.34   16 f
    06_undergrowth   the near floor: sawn stumps, a stack of logs, a fallen log,
                     mistberry, silence root, ferns, grass, fungi, litter            0.62    8 f
    07_mist_low      ground fog lying between the planes, drifting                    0.68   24 f
    08_wind          ash leaves and spores on the wind                               0.75   24 f

    python3 ash_window.py      # -> ashwood_forest/window_view/ (+ window_view.json, preview/)
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixel  # noqa: E402
from pixel import PAL, LOOKUP, RAMPS  # noqa: E402
import ash_palette as AP  # noqa: E402
import ash_flora  # noqa: E402,F401  (registers the 'ashmoss' ramp)
import remake_outside_art as A  # noqa: E402
import remake_outside_trees as T  # noqa: E402
import remake_outside as R  # noqa: E402
from remake_outside import fbm, empty, ramp_arr, _blit, _stamp_sway, _sheared, grid_sheet  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(ROOT, 'ashwood_forest', 'window_view')
W, H = 1280, 360
F_TREE, F_PLANT, F_MIST, F_LIFE = 16, 8, 24, 96

# the floor of each plane: where its ground starts (y) - the feet of its trees stand on it
FLOOR_FAR, FLOOR_MID, FLOOR_NEAR, FLOOR_UNDER = 178, 192, 214, 238

# ramps (dark -> light)
BARK_NEAR = ('char1', 'ash0', 'ash2', 'ash3', 'ash5', 'ash6')
BARK_MID = ('ash2', 'ash3', 'ash4', 'ash5', 'ash6', 'ash7')
BARK_FAR = ('mist0', 'mist1', 'mist2', 'mist2', 'mist3', 'mist4')
LEAF_ASH = ('char1', 'ashleaf0', 'ashleaf1', 'ashleaf2', 'ashleaf3', 'ashleaf4', 'ashleaf5')
LEAF_ASH_MID = ('ashleaf1', 'ashleaf2', 'ashleaf3', 'ashleaf4', 'ashleaf5', 'ashleaf6')
LEAF_SPIRIT = ('char1', 'spirit0', 'spirit1', 'spirit2', 'spirit3', 'spirit4', 'spirit5')
MOSS = ('ashmoss0', 'ashmoss1', 'ashmoss2', 'ashmoss3', 'ashmoss4', 'ashmoss5', 'ashmoss6')
SOIL = ('ashsoil0', 'ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5', 'ashsoil6')


def _t(s, **kw):
    return A.Tpl([r for r in s.strip('\n').split('\n')], **kw)


# ash leaves hang: compound leaves of narrow leaflets drooping from the twig, a lit upper edge
ASH_SPRAY = [_t('''
..LH....
.LLML...
LLMDLM..
.MD.LMD.
..D..MD.
.....D..
'''), _t('''
...HL..
.LLMLL.
LMMDMML
.MD.DMD
.D...D.
'''), _t('''
.HL..
LLML.
LMDM.
.D.MD
...D.
'''), _t('''
..L.H..
.LLLMM.
LMMDMDL
MD.D.MD
.D...D.
''')]
# fallen leaves and twigs in the litter
LITTER = [_t('''
.ab.
abbc
.cc.
''', legend={'a': 'ashleaf4', 'b': 'ashleaf3', 'c': 'ashleaf1'}), _t('''
ab..
.bbc
''', legend={'a': 'ashleaf3', 'b': 'ashleaf2', 'c': 'ashleaf0'}), _t('''
.ab
bbc
''', legend={'a': 'spirit3', 'b': 'spirit2', 'c': 'spirit0'}), _t('''
abbbc.
....cc
''', legend={'a': 'ash5', 'b': 'ash3', 'c': 'ash1'})]
BERRY = _t('''
.ab.
abbc
bbcd
.cd.
''', legend={'a': 'mistberry5', 'b': 'mistberry3', 'c': 'mistberry2', 'd': 'mistberry0'})
BERRY_S = _t('''
ab
cd
''', legend={'a': 'mistberry4', 'b': 'mistberry2', 'c': 'mistberry2', 'd': 'mistberry0'})
# fungi: ashcaps on stumps and logs, a pale wispcap
CAP = [_t('''
.aab.
abbbc
..d..
''', legend={'a': 'ashsoil6', 'b': 'ashsoil4', 'c': 'ashsoil2', 'd': 'silroot3'}), _t('''
.ab.
abbc
.d..
''', legend={'a': 'silroot5', 'b': 'silroot4', 'c': 'silroot2', 'd': 'silroot3'}), _t('''
aab..
.bbc.
..d.ab
..dabbc
...d.d.
''', legend={'a': 'spirit4', 'b': 'spirit3', 'c': 'spirit1', 'd': 'silroot3'})]


def register_ramp_rgb(names):
    return np.array([PAL[c] for c in names], np.uint8)


# ---------------------------------------------------------------- ash bark and trees
class AshPaint(T.Paint):
    def tube(self, pts, mat, n, seed=0.0, birch=False, fiss=True):
        """Ash bark: lit from the upper left across the limb, interlacing furrows running along it
        (dark, with a lit wall on their left), broken and joining here and there."""
        arc = 0.0
        for (ax, ay, ar), (bx, by, br) in zip(pts, pts[1:]):
            L = math.hypot(bx - ax, by - ay)
            if L < 1e-6:
                continue
            x0 = max(0, int(min(ax - ar, bx - br)) - 1)
            x1 = min(self.w, int(max(ax + ar, bx + br)) + 2)
            y0 = max(0, int(min(ay - ar, by - br)) - 1)
            y1 = min(self.h, int(max(ay + ar, by + br)) + 2)
            if x0 >= x1 or y0 >= y1:
                arc += L
                continue
            yy, xx = np.mgrid[y0:y1, x0:x1]
            X, Y = xx + 0.5, yy + 0.5
            dx, dy = (bx - ax) / L, (by - ay) / L
            t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L, 0, 1)
            cx, cy = ax + t * (bx - ax), ay + t * (by - ay)
            r = ar + (br - ar) * t
            nx, ny = -dy, dx
            if nx > 0 or (nx == 0 and ny > 0):
                nx, ny = -nx, -ny
            s = ((X - cx) * nx + (Y - cy) * ny) / np.maximum(r, 0.5)
            d = np.hypot(X - cx, Y - cy)
            inside = d <= np.maximum(r, 0.55)
            u = arc + t * L
            k = np.where(s > 0.5, 4, np.where(s > -0.2, 3, np.where(s > -0.68, 2, 1)))
            k = np.where(r < 1.4, np.where(s > 0, 3, 2), k)
            if fiss:
                nl = np.maximum(1.0, r / 2.4)
                v = (s + 1) / 2 * nl
                v = v + 0.38 * np.sin(u * 0.23 + seed + np.floor(v) * 1.9)
                fr = v - np.floor(v)
                hw = np.clip(nl / (4 * np.maximum(r, 1)), 0.05, 0.3)
                brk = np.sin(u * 0.17 + np.floor(v) * 2.3 + seed) > -0.55
                furrow = (np.abs(fr - 0.5) < hw) & brk & (r >= 2.2)
                wall = (fr > 0.5 - hw - 0.18) & (fr <= 0.5 - hw) & brk & (r >= 3.0)
                k = np.where(furrow, np.maximum(0, k - 2), np.where(wall, np.minimum(4, k + 1), k))
            self.tone[y0:y1, x0:x1][inside] = k[inside]
            self.mat[y0:y1, x0:x1][inside] = mat
            arc += L


def grow(rng, x, y, ang, length, r, depth, out, tips, up=0.12, spread=(0.4, 0.85), kids=(1, 3), stub=0.15):
    """A branch as a kinked polyline (x, y, r), with children along it; ash twigs turn up at the tips.
    out collects polylines, tips the twig ends (x, y, angle)."""
    n = max(2, int(length / 5))
    pts = [(x, y, r)]
    a = ang
    angs = [a]
    for i in range(1, n + 1):
        a += rng.gauss(0, 0.16) + (-math.pi / 2 - a) * up
        x += math.cos(a) * length / n
        y += math.sin(a) * length / n
        pts.append((x, y, max(0.5, r * (1 - 0.55 * i / n))))
        angs.append(a)
    out.append(pts)
    if depth <= 0 or (rng.random() < stub and depth < 2):
        tips.append((x, y, a))
        return
    for _ in range(rng.randint(*kids)):
        i = rng.randint(max(1, n // 3), n)
        px, py, pr = pts[i]
        side = rng.choice((-1, 1))
        ca = angs[i] + side * rng.uniform(*spread)
        grow(rng, px, py, ca, length * rng.uniform(0.45, 0.72), pr * 0.75, depth - 1, out, tips, up, spread, kids, stub)
    tips.append((x, y, a))


class AshTree(T.Tree):
    """A dead ash: trunk and roots, limbs grown by rules, sparse leaf masses on some twig ends (or none),
    an optional violet split glowing in the trunk."""

    def __init__(self, w, h, base, trunk, limbs, clumps, roots, ramps, bark, seed, leaf=None, split=None,
                 spacing=(5.4, 4.2), sway=1.0, far=False):
        self.roots = roots
        self.split = split
        self.bare = not clumps
        if self.bare:
            clumps = [(base[0], h * 0.3, 10, 10, 0)]
        T.Tree.__init__(self, w, h, base, trunk, limbs, clumps, leaf or ASH_SPRAY, ramps, bark, seed, spacing, sway)
        if self.bare:
            self.clumps = []
            self.plan = []

    def draw(self, f):
        P = AshPaint(self.w, self.h)
        mats = {1: self.bark}
        for i, r in enumerate(self.ramps):
            mats[10 + i] = r
        mats[3] = ('ash0', 'ash1', 'ash2', 'ash3', 'ash4', 'ash5')
        sw = lambda p: (p[0] + self.offset(f, p[1]), p[1], p[2])
        order = sorted(range(len(self.clumps)), key=lambda i: self.clumps[i][4])
        back = [i for i in order if self.clumps[i][4] < 0]
        front = [i for i in order if self.clumps[i][4] >= 0]

        def paint_clump(i):
            cx, cy, rx, ry, z = self.clumps[i]
            ox = self.offset(f, cy) + (int(round(0.6 * math.sin(2 * math.pi * f / T.F * 2 + i * 1.9))) if cy < self.C[1] else 0)
            ramp_i, items = self.plan[i]
            n = len(self.ramps[ramp_i])
            mat = 10 + ramp_i
            for (x, y, lit, ti, rr) in items:
                tn = self.tone_of(lit, n)
                if rr < 0.2:                                      # sparse: the dead crown is thin
                    continue
                P.stamp(self.tpls[ti], x + ox, y, tn, mat, n)
        for i in back:
            paint_clump(i)
        for (pts) in self.roots:
            P.tube(pts, 1, len(self.bark), self.seed + 0.5)
        P.tube([sw(p) for p in self.trunk], 1, len(self.bark), self.seed)
        for li, limb in enumerate(self.limbs):
            P.tube([sw(p) for p in limb], 1, len(self.bark), self.seed + li * 0.7)
        for i in front:
            paint_clump(i)
        a = P.render(mats)
        if self.split:
            _split(a, self, f)
        return a

    def frames(self, wind_phase=0.0, wind=1.0):
        T._WIND['phase'], T._WIND['amp'] = wind_phase, wind
        try:
            return [T.finish(self.draw(f)) for f in range(T.F)]
        finally:
            T._WIND['phase'], T._WIND['amp'] = 0.0, 1.0


def _split(a, tree, f):
    """A split in the trunk where the old violet still glows: a lens of light along the grain, dark
    charred lips, the glow breathing slowly."""
    (y0, y1, wmax) = tree.split
    tr = tree.trunk
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * f / T.F)
    for y in range(int(y0), int(y1)):
        t = (y - y0) / max(1, y1 - y0)
        # trunk centre at this height
        for (ax, ay, ar), (bx, by, br) in zip(tr, tr[1:]):
            if by <= y <= ay:
                u = (ay - y) / max(1e-6, ay - by)
                cx = ax + (bx - ax) * u + tree.offset(f, y)
                break
        else:
            continue
        hw = wmax * max(0.0, math.sin(math.pi * t)) ** 0.8
        for dx in range(-int(hw) - 2, int(hw) + 3):
            X = int(cx + dx + 0.5)
            if not 0 <= X < a.shape[1]:
                continue
            q = abs(dx) / max(0.5, hw)
            if q <= 0.35:
                c = 'spirit5' if pulse > 0.4 else 'spirit4'
            elif q <= 0.75:
                c = 'spirit4' if pulse > 0.6 else 'spirit3'
            elif q <= 1.0:
                c = 'spirit2'
            elif q <= 1.0 + 1.2 / max(1, hw):
                c = 'char1'
            else:
                c = 'spirit1' if (y + dx) % 3 == 0 and pulse > 0.5 else None    # glow on the bark beside
                if c is None or a[y, X, 3] == 0:
                    continue
            a[y, X, :3] = PAL[c]
            a[y, X, 3] = 255


def ash_tree(seed, k=1.0, kind='leafy', plane='near', split=False, h_top=-40):
    """One dead ash. kind: 'leafy' (sparse ashen masses), 'bare' (no leaves, twigs and broken stubs),
    'violet' (a few masses still violet). plane: 'near' (big, cut by the frame), 'mid' (whole, hazed)."""
    rng = random.Random(seed)
    s = k
    w = int(300 * k)
    foot = int(330 * k) if plane == 'near' else int(230 * k)
    h = foot + 8
    bx, by = w * 0.5 + rng.uniform(-8, 8), foot
    r0 = (13 if plane == 'near' else 7) * s * rng.uniform(0.85, 1.15)
    # the trunk: a slight lean and bend, flaring into the roots
    lean = rng.uniform(-12, 12) * s
    top_y = by - foot * (rng.uniform(0.42, 0.52) if plane == 'near' else rng.uniform(0.5, 0.6))
    trunk = []
    n = 8
    for i in range(n + 1):
        t = i / n
        x = bx + lean * t * t + 4 * s * math.sin(t * 3 + seed)
        y = by - (by - top_y) * t
        r = r0 * (1 - 0.55 * t) + r0 * 0.5 * max(0.0, 0.18 - t) / 0.18
        trunk.append((x, y, r))
    # roots: buttresses diving into the soil on both sides
    roots = []
    for side in (-1, 1):
        for j in range(rng.randint(1, 2)):
            ex = bx + side * r0 * rng.uniform(1.7, 2.8)
            roots.append(T._bez((bx + side * r0 * 0.4, by - r0 * rng.uniform(0.9, 1.6)),
                                (bx + side * r0 * 1.3, by - r0 * 0.5), (ex, by + 6), r0 * 0.45, r0 * 0.2, 6))
    # limbs grown from the upper trunk; their twig ends carry the leaf masses
    limbs, tips = [], []
    nlimb = rng.randint(3, 5)
    for i in range(nlimb):
        t = rng.uniform(0.6, 0.95) if i else 1.0
        j = int(t * n)
        px, py, pr = trunk[j]
        side = (-1 if i % 2 else 1) if i else rng.choice((-1, 1))
        ang = -math.pi / 2 + side * rng.uniform(0.55, 1.15) if i else -math.pi / 2 + rng.uniform(-0.25, 0.25)
        ln = foot * rng.uniform(0.3, 0.42)
        grow(rng, px, py, ang, ln, pr * 0.95, 3 if plane == 'near' else 2, limbs, tips,
             up=0.035, spread=(0.4, 0.9), stub=0.3 if kind == 'bare' else 0.12)
    clumps = []
    if kind != 'bare':
        rng.shuffle(tips)
        for (x, y, a_) in tips[:int(len(tips) * (0.75 if plane == 'near' else 0.85))]:
            rx = rng.uniform(10, 18) * s
            clumps.append((x, y + rx * 0.2, rx, rx * 0.7, rng.uniform(-0.4, 0.5)))
    ramps = [LEAF_ASH] if plane == 'near' else [LEAF_ASH_MID]
    if kind == 'violet':
        ramps = ramps + [LEAF_SPIRIT]
    bark = BARK_NEAR if plane == 'near' else BARK_MID
    sp = None
    if split:
        sp = (by - foot * 0.36, by - foot * 0.16, r0 * 0.3)
    t = AshTree(w, h, (int(bx), int(by)), trunk, limbs, clumps, roots, ramps, bark, seed, split=sp,
                sway=0.8 if plane == 'near' else 1.0)
    if kind == 'violet':                                     # about one mass in four still violet
        rr = random.Random(seed + 1)
        t.plan = [((1 if rr.random() < 0.22 else 0), items) for (_, items) in t.plan]
    t.foot_r = r0
    return t


# ---------------------------------------------------------------- the forest floor
def floor(top, plane, seed):
    """A continuous floor from y=top(x) down: big soft patches of grey moss over ash-soil, lighter and
    cooler toward its far edge (it goes back into the mist), darker toward us; tufts growing in clumps
    on the moss, leaves lying in drifts on the soil."""
    a = empty()
    rng = random.Random(seed)
    yy, xx = np.mgrid[0:H, 0:W]
    m = yy >= top[None, :]
    depth = np.clip((yy - top[None, :]) / 70.0, 0, 1)
    patch = fbm(xx, yy * 2.6, 6, seed, octaves=2)
    moss = patch > 0.5
    base = {'far': 4, 'mid': 4, 'near': 3, 'under': 3}[plane]
    wig = fbm(xx, yy * 2, 24, seed + 3, octaves=2) - 0.5
    drop = 2.2 if plane in ('far', 'mid', 'near') else 1.5
    tone = np.clip(base - np.floor(depth * drop + wig * 0.9).astype(int), 2 if plane == 'under' else 1, 6)
    a[m, :3] = np.where(moss[m, None], ramp_arr(MOSS)[tone[m]], ramp_arr(SOIL)[tone[m]])
    a[m, 3] = 255
    edge = (yy == top[None, :])
    a[edge, :3] = np.where(moss[edge, None], PAL['ashmoss%d' % min(6, base + 1)], PAL['ashsoil%d' % min(6, base + 1)])
    ts = A.TUFT_S + [t.flipped() for t in A.TUFT_S]
    tm = A.TUFT_M + [t.flipped() for t in A.TUFT_M]
    clump = fbm(xx, yy * 3, 14, seed + 5, octaves=2)
    step = {'far': 5, 'mid': 5, 'near': 5, 'under': 4}[plane]
    y = int(top.min()) + 3
    while y < H:
        x = rng.uniform(0, 6)
        while x < W:
            xi = int(x) % W
            if y >= top[xi] + 2:
                d = min(1.0, (y - top[xi]) / 70.0)
                if moss[y, xi] and clump[y, xi] > 0.5:
                    t = rng.choice(ts if d < 0.35 or plane in ('far', 'mid') else tm)
                    _stamp_sway(a, t, xi, y, int(tone[y, xi]), MOSS)
                elif not moss[y, xi] and (clump[y, xi] > 0.62 or (plane in ('near', 'under') and clump[y, xi] > 0.35)) \
                        and rng.random() < 0.7:
                    q = rng.random()
                    lt = LITTER[2] if q < 0.04 else (LITTER[3] if q < 0.1 else rng.choice((LITTER[0], LITTER[1])))
                    _stamp_sway(a, lt, xi, y + rng.randint(-2, 2), 0, None)
            x += step * rng.uniform(0.6, 1.3)
        y += 3 if plane in ('far', 'mid') else 4
    return a


def floor_line(base, amp, seed):
    rng = random.Random(seed)
    xs = np.arange(W)
    n = np.zeros(W)
    for kk, am in ((2, 1.0), (5, 0.5), (11, 0.3), (23, 0.15)):
        n += am * np.sin(2 * np.pi * kk * xs / W + rng.random() * 6.28)
    return np.round(base + n * amp).astype(int)


def heap(a, x, y, w, plane, rng):
    """Soil and litter heaped against a trunk's foot, covering where its roots go in: no outline, in the
    floor's own colours, a few tufts and leaves on it."""
    base = {'mid': 3, 'near': 3, 'under': 3}[plane]
    for dx in range(-int(w), int(w) + 1):
        u = dx / w
        hgt = int(round((1 - u * u) * 4 + 1))
        X = (x + dx) % W
        for k in range(hgt + 3):
            Y = y - hgt + k
            if 0 <= Y < H:
                c = 'ashsoil%d' % (base + (1 if k == 0 else 0) - (1 if k > 3 else 0))
                if (dx + k * 3) % 7 == 0:
                    c = 'ashmoss%d' % base
                a[Y, X, :3] = PAL[c]
                a[Y, X, 3] = 255
    for _ in range(int(w / 3)):
        dx = rng.uniform(-w, w)
        hgt = (1 - (dx / w) ** 2) * 4
        if rng.random() < 0.55:
            _stamp_sway(a, rng.choice(A.TUFT_S), int(x + dx), int(y - hgt + 2), base, MOSS)
        else:
            _stamp_sway(a, rng.choice(LITTER), int(x + dx), int(y - hgt + 1), 0, None)


def haze_to_mist(a, k):
    """Aerial perspective: blend every pixel toward the mist by k and snap it back onto the palette
    (mist, ash, ashleaf, spirit ramps), so far planes stay pixel-clean."""
    names = ['mist%d' % i for i in range(7)] + ['ash%d' % i for i in range(9)] + ['ashleaf%d' % i for i in range(7)] \
        + ['spirit%d' % i for i in range(6)] + ['ashmoss%d' % i for i in range(7)]
    mist = np.array(PAL['mist5'], float)
    m = a[..., 3] > 0
    rgb = a[..., :3].astype(float) * (1 - k) + mist * k
    out = a.copy()
    out[m, :3] = R._quant(rgb[m][None], names)[0]
    return out


# ---------------------------------------------------------------- 00 sky, 01 far mist
def sky():
    """Pale misty light: bands of the mist ramp handed over with a short ordered dither, brightest low
    down, and a soft sun up on the left behind the fog, a few rings of glow round it."""
    a = empty()
    a[..., 3] = 255
    yy, xx = np.mgrid[0:H, 0:W]
    bands = [(0, 2), (70, 3), (130, 4), (186, 5)]
    v = np.zeros(H)
    for y in range(H):
        k = 0
        for i, (y0, _) in enumerate(bands):
            if y >= y0:
                k = i
        v[y] = bands[k][1]
        if k + 1 < len(bands) and y > bands[k + 1][0] - 16:
            v[y] += (y - (bands[k + 1][0] - 16)) / 16.0
    sx, sy = 250, 74
    d = np.hypot(((xx - sx + W / 2) % W - W / 2), (yy - sy) * 1.1)
    glow = np.clip(1.6 - d / 46.0, 0, 1.6)                       # the halo lifts the mist round the sun
    vv = np.clip(v[:, None] + glow, 0, 6)
    lo = np.floor(vv).astype(int)
    k = lo + ((vv - lo) > R.BAYER[yy % 4, xx % 4] + 1 / 32)
    a[..., :3] = ramp_arr(['mist%d' % i for i in range(7)])[np.clip(k, 0, 6)]
    core = d < 9
    a[core, :3] = PAL['lamp5']
    a[(d >= 9) & (d < 11), :3] = PAL['mist6']
    return a


def mist_far():
    """Fog banks low in the sky behind the far trees, each drifting a few pixels back and forth."""
    rng = random.Random(81)
    banks = [(rng.uniform(0, W), rng.uniform(108, 170), rng.uniform(90, 220), rng.uniform(8, 16), rng.uniform(0, 6.3))
             for _ in range(9)]
    out = []
    yy, xx = np.mgrid[0:H, 0:W]
    for f in range(F_MIST):
        a = empty()
        for i, (cx, cy, rx, ry, ph) in enumerate(banks):
            dx_ = 6 * math.sin(2 * math.pi * f / F_MIST + ph)
            ex = ((xx - cx - dx_ + W / 2) % W - W / 2) / rx
            ey = (yy - cy) / ry
            edge = 1 + 0.25 * (fbm(xx - int(dx_), yy * 3, 30, 82 + i, octaves=2) - 0.5)
            m = (ex * ex + ey * ey < edge) & (ey < 0.6)
            a[m, :3] = PAL['mist6' if i % 3 else 'mist5']
            a[m, 3] = np.maximum(a[m, 3], 100 if i % 3 else 80)
            core = (ex * ex + ey * ey < edge * 0.45) & (ey < 0.3)
            a[core, 3] = 140
        out.append(a)
    return out


# ---------------------------------------------------------------- 02 far forest
def far_forest():
    """Rows of trunks going back into the mist, each row paler than the one before it; their feet stand
    on the far floor and sink into fog."""
    a = empty()
    rng = random.Random(91)
    rows = [(170, 0.56, 0.6, 30), (176, 0.64, 0.47, 26), (183, 0.74, 0.34, 20)]       # feet y, size, haze, count
    for ri, (fy, kk, hz, n) in enumerate(rows):
        top = floor_line(fy - 1, 1.5, 92 + ri)
        fl = floor(top, 'far', 93 + ri)
        fl[top.min() + 30:, :, 3] = 0                                   # only its far edge shows
        layer = empty()
        _blit(layer, fl, 0, 0)
        xs = sorted(rng.uniform(0, W) for _ in range(n))
        for i, x in enumerate(xs):
            tr = ash_tree(500 + ri * 50 + i, kk * rng.uniform(0.85, 1.1), rng.choice(('leafy', 'bare', 'leafy')),
                          'mid')
            spr = T.finish(tr.draw(0))
            xi = int(x) % W
            _blit(layer, spr, xi - tr.base[0], top[xi] + 2 - tr.base[1])
        layer = haze_to_mist(layer, hz)
        # fog lying on this row's floor, round its feet
        yy, xx = np.mgrid[0:H, 0:W]
        fog = (yy >= top[None, :] - 4 - 3 * fbm(xx, yy * 0 + ri, 20, 94 + ri, octaves=2)) & (yy < top[None, :] + 14)
        layer[fog & (layer[..., 3] > 0), :3] = PAL['mist5' if ri < 2 else 'mist4']
        _blit(a, layer, 0, 0)
    return a


# ---------------------------------------------------------------- 03 mid trees, 05 near trees
MID = [(40, 'leafy', 0.95), (98, 'bare', 0.75), (150, 'bare', 0.85), (250, 'violet', 0.9), (318, 'leafy', 0.8),
       (372, 'leafy', 1.0), (470, 'bare', 0.8), (520, 'leafy', 0.75), (585, 'leafy', 0.95), (642, 'bare', 0.8),
       (700, 'leafy', 0.85), (790, 'violet', 1.0), (850, 'leafy', 0.8), (905, 'bare', 0.9), (1010, 'leafy', 0.9),
       (1060, 'bare', 0.8), (1110, 'leafy', 1.0), (1205, 'bare', 0.85)]
NEAR = [(60, 'leafy', 1.15, False), (214, 'bare', 0.9, False), (330, 'bare', 1.0, False), (560, 'violet', 1.2, True),
        (724, 'leafy', 0.95, False), (845, 'leafy', 1.05, False), (1080, 'leafy', 1.25, True)]


def tree_plane(specs, plane, floor_y, foot_range, haze, seed):
    """A plane of trees on its own continuous floor, F_TREE frames."""
    rng = random.Random(seed)
    top = floor_line(floor_y, 2.0, seed)
    base = empty()
    _blit(base, floor(top, plane, seed + 1), 0, 0)
    gust = lambda x: -2 * math.pi * x / (W / 4.0)
    sprites = []
    for i, sp in enumerate(specs):
        x, kind, k = sp[:3]
        split = sp[3] if len(sp) > 3 else False
        tr = ash_tree(seed * 10 + i, k, kind, plane, split)
        fy = int(rng.uniform(*foot_range))
        frs = tr.frames(wind_phase=gust(x), wind=0.8 if plane == 'near' else 1.0)
        if haze:
            frs = [haze_to_mist(fr, haze) for fr in frs]
        sprites.append((frs, int(x) - tr.base[0], fy - tr.base[1], fy, tr, int(x)))
    sprites.sort(key=lambda s_: s_[3])
    floor_px = base.copy()
    # contact shadows: the ground round each foot darker, falling to the right, away from the light
    for (frs, x, y, fy, tr, fx) in sprites:
        r = tr.foot_r
        for yy_ in range(fy - 3, min(H, fy + 7)):
            for xx_ in range(int(fx - r * 1.6), int(fx + r * 4.5)):
                u = (xx_ - fx - r * 1.2) / (r * 3.0)
                v = (yy_ - fy - 1) / 4.5
                if u * u + v * v < 1 and base[yy_, xx_ % W, 3]:
                    base[yy_, xx_ % W, :3] = R._step_rgb(base[yy_, xx_ % W, :3], -1)
    floor_px = base.copy()
    frames = []
    for f in range(F_TREE):
        a = base.copy()
        for (frs, x, y, fy, tr, fx) in sprites:
            _blit(a, frs[f], x, y)
            # the roots dive: below a ragged soil line round the foot, the floor shows again
            r = tr.foot_r
            fr_ = random.Random(seed + fx)
            for xx_ in range(int(fx - r * 3.2), int(fx + r * 3.2) + 1):
                cut = fy + int(round(1.5 * math.sin(xx_ * 0.7 + fx) + abs(xx_ - fx) / (r * 3.2) * 2))
                X = xx_ % W
                a[cut:, X] = floor_px[cut:, X]
            # grass and litter growing along the foot, in front of the roots
            for _ in range(int(r * 0.9) + 3):
                dx = fr_.uniform(-r * 2.6, r * 2.6)
                X = int(fx + dx)
                yb = fy + 1 + int(abs(dx) / (r * 2.6) * 2) + fr_.randint(0, 2)
                if fr_.random() < 0.7:
                    t = fr_.choice(A.TUFT_S + A.TUFT_M[:2] if plane == 'near' else A.TUFT_S)
                    _stamp_sway(a, t, X, yb, 3 if plane == 'near' else 4, MOSS)
                else:
                    _stamp_sway(a, fr_.choice((LITTER[0], LITTER[1], LITTER[3])), X, yb, 0, None)
        frames.append(a)
    return frames, top


def mid_trees():
    frs, top = tree_plane(MID, 'mid', FLOOR_MID, (198, 214), 0.14, 31)
    out = []
    for f, a in enumerate(frs):                       # the fog lying among the middle wood's feet, drifting
        dx = int(round(6 * math.sin(2 * math.pi * f / F_TREE)))
        out.append(_over(a, fog_band(204, 14, 'mist6', 0.55, 0, dx)))
    return out


def near_trees():
    frs, top = tree_plane(NEAR, 'near', FLOOR_NEAR, (226, 244), 0.0, 51)
    return frs


# ---------------------------------------------------------------- 06 undergrowth: the near floor
def _sink(a, floor_px, x0, x1, gy, wob=1.5, seed=0):
    """Whatever stands in a[x0:x1] sinks into the ground: below a ragged line at gy the floor shows again."""
    for x in range(int(x0), int(x1) + 1):
        cut = gy + int(round(wob * math.sin(x * 0.61 + seed) + 0.6 * math.sin(x * 1.7 + seed * 2)))
        X = x % W
        if 0 <= cut < H:
            a[cut:, X] = floor_px[cut:, X]


def _blit_sunk(a, spr, sx, sy, gy, wob=1.5, seed=0):
    """Blit a sprite whose foot goes into the ground at gy: its pixels below a ragged soil line are not
    drawn (they are underground)."""
    h, w = spr.shape[:2]
    for xx in range(w):
        X = sx + xx
        cut = gy + int(round(wob * math.sin(X * 0.61 + seed) + 0.6 * math.sin(X * 1.7 + seed * 2)))
        col = spr[:, xx]
        m = col[:, 3] > 0
        ys = np.nonzero(m)[0]
        ys = ys[(sy + ys < cut) & (sy + ys >= 0) & (sy + ys < a.shape[0])]
        a[sy + ys, X % a.shape[1]] = col[ys]


def _rings(a, cx, cy, rx, ry, heart='spirit2', seed=0):
    """A sawn end: bark rim, pale sapwood, growth rings, a violet heart, a check crack or two; lit top left."""
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            q = math.hypot(dx, dy)
            if q > 1 or not 0 <= y < a.shape[0]:
                continue
            X = x % a.shape[1]
            if q > 0.86:
                c = 'ash2' if dx + dy > 0 else 'ash4'                          # the bark rim
            elif q < 0.22:
                c = heart if q < 0.14 else 'spirit1'
            else:
                ring = int(q * rx * 0.7 + 0.3 * math.sin(math.atan2(dy, dx) * 3 + seed)) % 2
                lit = dx + dy < -0.2
                c = ('ashsoil6' if lit else 'ashsoil5') if ring else ('ashsoil5' if lit else 'ashsoil4')
            a[y, X, :3] = PAL[c]
            a[y, X, 3] = 255
    ang = seed * 1.7
    for k in range(int(rx * 0.8)):                                       # a check crack from the heart
        x = int(cx + math.cos(ang) * (k + 2) * 0.9)
        y = int(cy + math.sin(ang) * (k + 2) * 0.9 * ry / rx)
        if 0 <= y < a.shape[0]:
            a[y, x % a.shape[1], :3] = PAL['ashsoil2']


def stump(a, x, gy, r, hgt, seed):
    """A sawn stump: a short barked cylinder, roots going into the soil, the cut face on top."""
    P = AshPaint(int(r * 6), int(hgt + r * 2 + 12))
    cx, base_y = r * 3, hgt + r + 8
    P.tube([(cx, base_y + 4, r * 1.15), (cx, base_y - hgt * 0.5, r), (cx, base_y - hgt, r * 0.97)], 1, 6, seed)
    for side in (-1, 1):
        P.tube(T._bez((cx + side * r * 0.5, base_y - r * 0.6), (cx + side * r * 1.4, base_y - 1), (cx + side * r * 2.4, base_y + 5),
                      r * 0.45, r * 0.2, 5), 1, 6, seed + 1)
    spr = P.render({1: BARK_NEAR})
    _rings(spr, cx, base_y - hgt, r * 0.97, r * 0.36, 'spirit2' if seed % 2 else 'spirit3', seed)
    spr = T.finish(spr)
    return spr, int(x - cx), int(gy - base_y)


def log_end_pile(a, x, gy, seed):
    """Logs the tribe cut and stacked: their sawn ends facing us, a pyramid of them on two skids."""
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
    return spr, int(x - 48), int(gy - 78)


def fallen_log(x, gy, length, r, seed):
    """A fallen trunk lying half sunk in the floor, its sawn end toward us at the left."""
    P = AshPaint(int(length + r * 4), int(r * 4 + 10))
    y0 = r * 2 + 4
    pts = [(r * 1.5, y0, r), (length * 0.5, y0 + 1.5, r * 0.94), (length, y0 + 0.5, r * 0.8)]
    P.tube(pts, 1, 6, seed)
    spr = P.render({1: BARK_NEAR})
    _rings(spr, r * 1.5, y0, r * 0.45, r, 'spirit3', seed)
    spr = T.finish(spr)
    return spr, int(x - r * 1.5), int(gy - y0 - r * 0.6)


def silence_roots(x, gy, seed):
    """Bone-white roots arching up out of the soil and diving back in, one over another."""
    rng = random.Random(seed)
    w = 130
    P = AshPaint(w, 64)
    for k in range(rng.randint(3, 4)):
        x0 = rng.uniform(6, 50)
        x1 = x0 + rng.uniform(36, 70)
        hgt = rng.uniform(16, 30)
        pts = T._bez((x0, 62), ((x0 + x1) / 2 + rng.uniform(-10, 10), 62 - hgt * 2), (x1, 62), rng.uniform(3.2, 4.6),
                     rng.uniform(2.2, 3.2), 14)
        P.tube(pts, 1, 6, seed + k, fiss=False)
    spr = P.render({1: ('silroot0', 'silroot1', 'silroot2', 'silroot3', 'silroot4', 'silroot5')})
    spr = T.finish(spr)
    return spr, int(x - 60), int(gy - 60)


class Mistberry(T.Tree):
    """A mistberry bush: ashen leaves, clusters of dusky blue-violet berries hanging in it."""

    def draw(self, f):
        a = T.Tree.draw(self, f)
        rng = random.Random(self.seed + 3)
        for _ in range(int(self.w * self.h / 60)):
            x, y = rng.uniform(self.w * 0.15, self.w * 0.85), rng.uniform(self.h * 0.3, self.h * 0.8)
            ox = self.offset(f, y)
            t = BERRY if rng.random() < 0.55 else BERRY_S
            for yy in range(t.h):
                for xx in range(t.w):
                    if t.mask[yy, xx]:
                        X, Y = int(x) + ox + xx, int(y) + yy
                        if 0 <= X < self.w and 0 <= Y < self.h and a[Y, X, 3]:
                            a[Y, X, :3] = t.cols[yy, xx]
        return a


def mistberry(seed, w, h):
    t = T.shrub(seed, w, h, LEAF_ASH, ASH_SPRAY)
    m = Mistberry.__new__(Mistberry)
    m.__dict__.update(t.__dict__)
    return m


# vignettes of the undergrowth, placed by hand: (kind, x, depth 0 back .. 1 front, size...)
UNDER = [('stump', 150, 0.35, 22, 24), ('pile', 236, 0.15), ('stump', 310, 0.75, 16, 18), ('ferns', 96, 0.6),
         ('berry', 400, 0.3, 62, 34), ('log', 520, 0.55, 170, 11), ('ferns', 640, 0.2), ('roots', 760, 0.45),
         ('ferns', 840, 0.85), ('berry', 930, 0.6, 70, 38), ('roots', 1000, 0.1), ('stump', 1110, 0.5, 20, 30),
         ('berry', 1200, 0.15, 50, 28), ('ferns', 1040, 0.3), ('ferns', 460, 0.9), ('stump', 690, 0.95, 26, 22),
         ('ferns', 260, 0.95), ('roots', 1230, 0.85)]
FLORA_FERNS = ['hushfern_0', 'hushfern_1', 'ghostlace_fern', 'wraithtongue_fern', 'crownfern']
FLORA_FLOWERS = ['moonlily_0', 'spiritbell_0', 'gloamthistle_0', 'ashlily_0', 'duskbluebell_0', 'staranemone_0',
                 'wispclover_0']
FLORA_FUNGI = ['ashcap_cluster', 'wispcap_cluster', 'bonestalk_cluster', 'ashcap_wispcap_cluster']


def undergrowth():
    """F_PLANT frames of the near floor."""
    import ash_scenery as SC
    rng = random.Random(71)
    top = floor_line(FLOOR_UNDER, 3.0, 72)
    fl = floor(top, 'under', 73)
    floor_px = fl.copy()
    static = fl.copy()
    plants = []                                                       # (sprite dict or frames, x, y) per frame

    def gy_at(x, depth=0.3):
        return int(top[int(x) % W] + 10 + depth * 92)
    # the hard pieces: stumps, the pile, the log, the roots; each sunk into the floor where it stands
    for item in sorted(UNDER, key=lambda it: it[2]):
        kind, x = item[0], item[1]
        gy = gy_at(x, item[2])
        if kind == 'stump':
            spr, sx, sy = stump(static, x, gy, item[3], item[4], int(x))
        elif kind == 'pile':
            spr, sx, sy = log_end_pile(static, x, gy, int(x))
        elif kind == 'log':
            spr, sx, sy = fallen_log(x, gy, item[3], item[4], int(x))
        elif kind == 'roots':
            spr, sx, sy = silence_roots(x, gy, int(x))
        else:
            continue
        plants.append(('object', sx, gy, spr, sy))
        # a contact shadow on the floor round it, falling right
        for yy_ in range(gy - 2, min(H, gy + 5)):
            for xx_ in range(sx - 2, sx + spr.shape[1] + 8):
                u = (xx_ - sx - spr.shape[1] * 0.55) / (spr.shape[1] * 0.6 + 4)
                if u * u + ((yy_ - gy - 1) / 3.5) ** 2 < 1:
                    static[yy_, xx_ % W, :3] = R._step_rgb(static[yy_, xx_ % W, :3], -1)
        # ground cover round it: grass and litter, fungi on the wood
        for _ in range(int(spr.shape[1] / 6) + 3):
            dx = rng.uniform(-4, spr.shape[1] + 4)
            plants.append(('tuft', sx + dx, gy + rng.randint(1, 4)))
        if kind in ('stump', 'log', 'pile'):
            for _ in range(rng.randint(2, 4)):
                fx = sx + rng.uniform(4, spr.shape[1] - 4)
                plants.append(('fungi', fx, gy + rng.randint(1, 3)))
            plants.append(('fern', sx + rng.choice((-6, spr.shape[1] + 6)), gy + 3))
    # living plants: mistberry, ferns in clumps, flowers, tall grass along the back
    for item in UNDER:
        kind, x, dp = item[0], item[1], item[2]
        if kind == 'berry':
            plants.append(('berry', x, gy_at(x, dp), item[3], item[4]))
        elif kind == 'ferns':
            for k in range(rng.randint(3, 5)):
                plants.append(('fern', x + rng.uniform(-36, 36), gy_at(x, dp) + rng.randint(-6, 6)))
            for k in range(rng.randint(2, 4)):
                plants.append(('flower', x + rng.uniform(-44, 44), gy_at(x, dp) + rng.randint(-8, 8)))
    x = 0.0
    while x < W:                                                       # tall grass at the far edge, in clumps
        if fbm(np.array([x]), np.array([3.0]), 12, 74)[0] > 0.45:
            plants.append(('tall', x, int(top[int(x) % W]) + 4 + rng.randint(0, 3)))
        x += rng.uniform(4, 9)
    for _ in range(420):                                               # tufts across the floor
        x = rng.uniform(0, W)
        plants.append(('tuft', x, rng.randint(int(top[int(x)]) + 6, H - 2)))
    plants.sort(key=lambda p_: p_[2])
    tall = A.TUFT_TALL + [t.flipped() for t in A.TUFT_TALL] + A.TUFT_XL
    tufts = A.TUFT_M + A.TUFT_L + [t.flipped() for t in A.TUFT_M]
    built = []
    pr = random.Random(75)
    for p_ in plants:
        kind, x, y = p_[0], p_[1], p_[2]
        gust = -2 * math.pi * x / (W / 4.0)
        ph = pr.uniform(0, 6.3)
        if kind == 'object':
            built.append(('object', p_[3], int(x), p_[4], y))
        elif kind == 'berry':
            b = mistberry(int(x), p_[3], p_[4])
            frs = b.frames(wind_phase=gust, wind=0.8)
            built.append(('frames', [frs[(f * 2) % len(frs)] for f in range(F_PLANT)], int(x) - p_[3] // 2, y - p_[4] + 2))
        elif kind in ('fern', 'flower', 'fungi'):
            name = pr.choice({'fern': FLORA_FERNS, 'flower': FLORA_FLOWERS, 'fungi': FLORA_FUNGI}[kind])
            spr = SC.hazed(name, 0.0, pr.random() < 0.5)
            built.append(('flora', spr, int(x), y))
        elif kind == 'tall':
            built.append(('tpl', pr.choice(tall), int(x), y, 3, ph, gust))
        else:
            built.append(('tpl', pr.choice(tufts), int(x), y, 3 if y < FLOOR_UNDER + 40 else 2, ph, gust))
    frames = []
    for f in range(F_PLANT):
        a = static.copy()
        for b in built:
            if b[0] == 'object':
                _blit_sunk(a, b[1], b[2], b[3], b[4], seed=b[2])
            elif b[0] == 'frames':
                _blit(a, b[1][f], b[2], b[3])
            elif b[0] == 'flora':
                spr, x, y = b[1], b[2], b[3]
                fr = spr['frames'][f % len(spr['frames'])]
                ax, ay = spr['anchor']
                _blit(a, fr, x - ax, y - ay)
            else:
                t, x, y, tone, ph, gust = b[1:]
                _stamp_sway(a, t, x, y, tone, MOSS, _sheared(t, f, ph, 1.2, F_PLANT, gust))
        frames.append(R._wrap_selout(a))
    return frames


# ---------------------------------------------------------------- 04 life, 07 low mist, 08 wind
LIFE_Y, LIFE_H = 20, 240
MOTH = [_t('''
a.a
bcb
''', legend={'a': 'ash6', 'b': 'ash4', 'c': 'ash2'}), _t('''
.a.
bcb
''', legend={'a': 'ash5', 'b': 'ash4', 'c': 'ash2'}), _t('''
aca
...
''', legend={'a': 'ash5', 'c': 'ash2'})]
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


def _put(a, t, x, y, al=255):
    for yy in range(t.h):
        Y = int(y) + yy
        if not 0 <= Y < a.shape[0]:
            continue
        for xx in range(t.w):
            if t.mask[yy, xx]:
                X = (int(x) + xx) % a.shape[1]
                a[Y, X, :3] = t.cols[yy, xx]
                a[Y, X, 3] = al


def life():
    """Glow-mites drifting and pulsing among the trunks, moths fluttering, ash leaves coming down.
    F_LIFE frames, a band (0, LIFE_Y, W, LIFE_H)."""
    frames = [np.zeros((LIFE_H, W, 4), np.uint8) for _ in range(F_LIFE)]
    rng = random.Random(41)
    for i in range(80):                                               # glow-mites
        cx, cy = rng.uniform(0, W), rng.uniform(60, LIFE_H - 20)
        ax, ay = rng.uniform(4, 22), rng.uniform(3, 10)
        ph, per = rng.uniform(0, 6.3), rng.choice((1, 2, 3))
        pp = rng.uniform(0, 6.3)
        for f in range(F_LIFE):
            t = 2 * math.pi * f / F_LIFE
            x = cx + ax * math.sin(t * per + ph)
            y = cy + ay * math.sin(2 * t * per + ph * 1.3)
            glow = 0.5 + 0.5 * math.sin(t * 4 + pp)
            a = frames[f]
            X, Y = int(x) % W, int(y)
            if glow > 0.35:
                for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= Y + dy < LIFE_H and a[Y + dy, (X + dx) % W, 3] == 0:
                        a[Y + dy, (X + dx) % W] = (*PAL['spirit3'], 120 if glow > 0.7 else 70)
            a[Y, X] = (*PAL['spirit5' if glow > 0.5 else 'spirit4'], 255)
    for i in range(12):                                               # moths
        cx, cy = rng.uniform(0, W), rng.uniform(80, LIFE_H - 30)
        ax, ay, ph = rng.uniform(10, 30), rng.uniform(4, 10), rng.uniform(0, 6.3)
        for f in range(F_LIFE):
            t = 2 * math.pi * f / F_LIFE
            x = cx + ax * math.sin(t * 2 + ph) + 3 * math.sin(t * 9 + ph)
            y = cy + ay * math.sin(t * 3 + ph) - 2 * abs(math.sin(t * 12 + ph))
            _put(frames[f], MOTH[(f + i) % 3], x, y)
    for i in range(30):                                               # ash leaves coming down
        x0, y0 = rng.uniform(0, W), rng.uniform(0, 100)
        fall, drift, ph = rng.uniform(70, 140), rng.uniform(10, 40), rng.randrange(F_LIFE)
        for f in range(F_LIFE):
            u = ((f - ph) % F_LIFE) / F_LIFE
            x = x0 + drift * u + 5 * math.sin(2 * math.pi * u * 2 + i)
            y = y0 + fall * u
            if y < LIFE_H - 4:
                _put(frames[f], TUMBLE[(f // 3 + i) % 4], x, y, 255 if 0.06 < u < 0.94 else 130)
    return frames, (0, LIFE_Y)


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


def mist_low():
    """Ground fog lying round the feet of the near trees and over the near floor, drifting a little back
    and forth (the fog of the far planes lies in those planes, behind the near trunks)."""
    bands = [(226, 12, 'mist5', 0.45), (252, 10, 'mist5', 0.38)]
    out = []
    for f in range(F_MIST):
        a = empty()
        for i, (yb, th, c, dens) in enumerate(bands):
            dx = int(round(8 * math.sin(2 * math.pi * f / F_MIST + i * 1.7)))
            fb = fog_band(yb, th, c, dens, i + 1, dx)
            sel = fb[..., 3] > a[..., 3]
            a[sel] = fb[sel]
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
                t = TUMBLE[(f // 2 + i) % 4]
                if violet:
                    t = LITTER[2]
                _put(frames[f], t, x, y, al)
            else:
                X, Y = int(x) % W, int(y)
                if 0 <= Y < H:
                    frames[f][Y, X] = (*PAL['silroot5'], al)
                    if (f + i) % 3 == 0 and Y + 1 < H:
                        frames[f][Y + 1, X] = (*PAL['silroot3'], al // 2)
    return frames


# ---------------------------------------------------------------- all of it, export, previews
def all_layers():
    import time
    t = time.time()
    out = [('00_sky', [sky()], 0.04, None), ('01_mist_far', mist_far(), 0.08, 8),
           ('02_far_forest', [far_forest()], 0.12, None)]
    print('  far %.1fs' % (time.time() - t))
    out.append(('03_mid_trees', mid_trees(), 0.22, 8))
    lf, off = life()
    out.append(('04_life', lf, 0.28, 12, off))
    out.append(('05_near_trees', near_trees(), 0.34, 8))
    print('  trees %.1fs' % (time.time() - t))
    out.append(('06_undergrowth', undergrowth(), 0.62, 6))
    out.append(('07_mist_low', mist_low(), 0.68, 8))
    out.append(('08_wind', wind(), 0.75, 8))
    print('  all %.1fs' % (time.time() - t))
    return out


def export(layers, out=OUT):
    os.makedirs(out, exist_ok=True)
    recs = []
    for name, frames, par, fps, *off in layers:
        Image.fromarray(frames[0]).save(os.path.join(out, name + '.png'), optimize=True)
        rec = dict(name=name, file='window_view/%s.png' % name, parallax=par, tile_width=W, frames=len(frames),
                   w=int(frames[0].shape[1]), h=int(frames[0].shape[0]))
        if off:
            rec.update(x=off[0][0], y=off[0][1])
        if len(frames) > 1:
            sh, cols = grid_sheet(frames)
            Image.fromarray(sh).save(os.path.join(out, name + '_sheet.png'), optimize=True)
            rec.update(sheet='window_view/%s_sheet.png' % name, fps=fps, sheet_cols=cols, sheet_columns=cols)
        recs.append(rec)
    note = ('The Ashwood Forest seen from the lumber hut, in the layers/outside format: each layer tiles every 1280 px '
            'and is 360 tall; draw back to front at screen_x = -camera_x * parallax, repeated every tile_width. '
            'Cropped layers (x, y, w, h) sit at (x, y) inside each tile. Sheets are grids: frames left to right, '
            'sheet_cols to a row. Mist layers use stepped partial alpha. For a window: draw these, then the room. '
            'For the exterior scene: the same layers fill a 640x360 screen; the forest floor runs from y ~178 '
            '(far, in the mist) to 360 (near). Built by generator/ash_window.py.')
    with open(os.path.join(os.path.dirname(out), 'window_view.json'), 'w') as fh:
        json.dump(dict(part='ashwood_window_view', note=note, layers=recs), fh, indent=1)
    return recs


def previews(layers, out=OUT):
    d = os.path.join(out, 'preview')
    os.makedirs(d, exist_ok=True)
    new = R._new_layers([(n, fr, p, (fps if fps != 12 else R.FPS_LIFE), *o) for (n, fr, p, fps, *o) in layers])
    # the whole tile, no room, in two halves at 3x
    full = R.view(new, 0, W, shell=False)
    for i in range(2):
        full.crop((i * 640, 0, i * 640 + 640, 360)).resize((1920, 1080), Image.NEAREST).save(
            os.path.join(d, 'full_view_%d_3x.png' % i))
    # the exterior scene: one 640x360 screen
    for cam in (0, 900):
        R.view(new, cam, 640, shell=False).resize((1920, 1080), Image.NEAREST).save(
            os.path.join(d, 'exterior_cam%d_3x.png' % cam))
    # through a window (the teahouse's seating-room window, as a stand-in for the hut's)
    R.view(new, 640).crop((120, 40, 520, 230)).resize((1200, 570), Image.NEAREST).save(
        os.path.join(d, 'through_window_3x.png'))
    frs = []
    for f in range(24):
        ls = R._new_layers([(n, fr, p, (fps if fps != 12 else R.FPS_LIFE), *o) for (n, fr, p, fps, *o) in layers], f)
        frs.append(R.view(ls, 640).crop((120, 40, 520, 230)).resize((800, 380), Image.NEAREST).convert('RGB'))
    frs[0].save(os.path.join(d, 'through_window.gif'), save_all=True, append_images=frs[1:], duration=125, loop=0)


def main():
    layers = all_layers()
    recs = export(layers)
    for r in recs:
        print('  %-16s %dx%d  frames %3d  parallax %.2f%s' % (r['name'], r['w'], r['h'], r['frames'], r['parallax'],
                                                         '  at (%d, %d)' % (r['x'], r['y']) if 'x' in r else ''))
    previews(layers)


if __name__ == '__main__':
    main()
