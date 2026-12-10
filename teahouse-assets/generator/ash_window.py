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
BARK_NEAR = ('char1', 'ash1', 'ash3', 'ash4', 'ash6', 'ash7')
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
             up=0.07, spread=(0.35, 0.8), stub=0.3 if kind == 'bare' else 0.12)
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
    """A continuous floor from y=top(x) down: ash-soil and grey moss in patches, lighter and cooler
    toward its far edge (it goes back into the mist), tufts and litter all over, darker toward us."""
    a = empty()
    rng = random.Random(seed)
    yy, xx = np.mgrid[0:H, 0:W]
    m = yy >= top[None, :]
    depth = np.clip((yy - top[None, :]) / 60.0, 0, 1)
    patch = fbm(xx, yy * 2.2, 9, seed, octaves=3)
    moss = patch > 0.52
    base = {'far': 4, 'mid': 4, 'near': 3, 'under': 3}[plane]
    tone = base - np.round(depth * 2).astype(int) + (patch > 0.62)
    tone = np.clip(tone, 0, 6)
    a[m, :3] = np.where(moss[m, None], ramp_arr(MOSS)[tone[m]], ramp_arr(SOIL)[tone[m]])
    a[m, 3] = 255
    a[(yy == top[None, :]) | (yy == top[None, :] + 1), :3] = np.where(
        moss[(yy == top[None, :]) | (yy == top[None, :] + 1), None], PAL['ashmoss%d' % min(6, base + 1)],
        PAL['ashsoil%d' % min(6, base + 1)])
    ts = A.TUFT_S + [t.flipped() for t in A.TUFT_S]
    tm = A.TUFT_M + [t.flipped() for t in A.TUFT_M]
    step = {'far': 4, 'mid': 4, 'near': 5, 'under': 6}[plane]
    y = int(top.min()) + 2
    while y < H:
        x = rng.uniform(0, 6)
        while x < W:
            xi = int(x) % W
            if y >= top[xi] + 2:
                d = min(1.0, (y - top[xi]) / 60.0)
                if moss[y, xi] or rng.random() < 0.3:
                    t = rng.choice(ts if d < 0.4 or plane in ('far', 'mid') else tm)
                    _stamp_sway(a, t, xi, y, int(tone[y, xi]), MOSS)
                elif rng.random() < 0.5:
                    _stamp_sway(a, rng.choice(LITTER), xi, y, 0, None)
            x += step * rng.uniform(0.7, 1.4)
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
