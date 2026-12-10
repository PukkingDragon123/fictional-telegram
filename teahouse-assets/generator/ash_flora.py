"""The Ashwood Forest's flora: ashen trees, undergrowth, fungi, rocks and ground litter.

The forest's trees were purple and alive with spirits. The tribe took their wood, the spirits
left, and the trees died to ash. They still stand, pale silver-grey with charcoal fissures,
ashen silver-lilac leaves still clinging; here and there the old purple lingers - the
heartwood of a split branch, a few last leaves. The tribe lives on among them and uses the
wood, so the trunks carry their cuts: sawn limb scars with growth rings, axe notches, stumps.

Species (each sprite's JSON carries its "species"):
  trees      Heartscar Ash (the giant: a glowing violet split down its trunk), Wrungbark Ash (trunk
             twisted like wrung cloth, limbs curling into spirals), Lantern Ash (forked, tiered, hung
             with papery seed-pod lanterns, some glowing), Bell Ash (split trunk standing on an arch, a
             bell of drooping limbs with round bell leaves), Veil Ash (curtains of leaf strands),
             Fistcrown Ash (snapped top, pollard fists sprouting whips), Stiltroot Ash (trunk held up
             on arching stilt roots); and a small, pale far version of each for the misty background
  grass      Hushblade, Wisp-grass (seed plumes), Ashsedge (seed spikes), Curlgrass (hooked tips)
  ferns      Hush-fern (croziers that never unroll), Ghost-lace Fern, Wraith-tongue Fern, Crown-fern
  shrubs     Mistberry Bramble, Silence Root (bone-white root arches hung with mute bells)
  flowers    Moon-lily, Spirit-bell, Gloam-thistle, Ash-lily, Candle-spire, Wraith-pipe, Wisp-clover,
             Star-anemone, Dusk-bluebell
  fungi etc  Ashcap, Wispcap, Bonestalk, Tinder-shelf; Cushion moss, Ember-moss (capsules glowing like
             embers); Ash-lace and Pixie-cup lichen; mossy stones; ash leaf litter and fallen twigs

How it is drawn (everything from ash_palette's ramps, light from the upper left):

  - Trees are skeletons of tapering tubes. Every trunk, root and limb that makes a silhouette is
    placed by hand (control points per species); only the small side twigs are grown from them, by
    a few restrained rules. No limb is a pipe: its line wanders and kinks a little, its taper is
    uneven, and each side of it bulges and narrows on its own (burls, knot bumps, pinches). Each tube
    is rasterised (numba) into a depth buffer that keeps, per pixel, where it sits on its branch:
    along the grain (u) and across it (s).
  - Bark: the round form in a few bands of the ash ramp (dark side, reflected light on the far edge),
    over it the ash's net - charcoal crevices that branch and rejoin round long raised plates, each
    plate's bevel lit on its upper left and shaded below, ash7 only on the best-lit ridges. Where a
    crevice meets the outline it bites into it. Wherever one limb lies over another, and down at the
    roots, there is contact shadow. The net lives in branch coordinates, so it rides with the sway and
    twists round the Wrungbark.
  - Knots, hollows, sawn scars with rings, axe notches, peeling plates with dark shadow under them,
    violet splits, the breathing Heartscar glow, lichen and moss are painted on the tree at rest and
    pinned to the branch point beneath them. Sawn stubs end in slanted, ringed faces with a check
    crack; torn limbs in ragged fibres round a violet heart.
  - The foot of every tree, stump, log and root sinks into a heap of ash-soil with clods, ashmoss
    cushions and fallen leaves, so the roots dive in under it.
  - Leaves are hand-designed clumps (CLUMPS: which hand-drawn leaflet sits where), shaded as one mass:
    lit along the top edge, dark underneath, a dark edge where a leaflet lies over another; a few
    stray single leaves break the silhouette. Lantern pods, bell leaves, veil strands and dry
    hanging leaves are their own templates.
  - Wind: every branch point has a compliance growing toward the tips and moves a whole number of
    pixels on a slow sway plus a quicker flutter (16 frames, exact loop); some clumps tremble and
    flash their pale undersides; pods and strands swing.
  - Nothing in Ashwood is green: grass, ferns, moss and stems are grey-mauve (the 'ashmoss' ramp,
    registered here), leaves silver-lilac, with violet, bone-white and mistberry blue as accents.
  - Small plants are literal pixel grids (GRASS_ART, PLANT_ART): every pixel of every tuft, fern and
    flower is in this file. The wind redraws them as key poses (rows shifted further toward the top,
    8 frames, exact loop) and each pose gets its outline; a one-pixel stem keeps only the dark side
    of it (finish_thin). The grids were drafted from exact blade specs and the hand-placed fern and
    flower builders further down (kept as the drafting source), then frozen here.
  - Every frame gets ash_palette.selout() (selective outline: each edge two steps darker in its
    own ramp, one step on the lit side) and ash_palette.despeckle().

    python3 ash_flora.py            # build(): rebuilds everything into ashwood_forest/flora/

build() writes, for every sprite: <kind>/<name>_sheet.png (frames left to right, wrapping at 4096 px),
<name>.png (frame 0), <name>.json ({name, species, kind, frames, fps, w, h, sheet_cols, anchor}) and
<name>_3x.png (frame 0 at 3x, nearest neighbour); plus index.json (every record), contact_sheet_3x.png
(everything at 3x on the forest floor, labelled) and background_check_3x.png (the far trees in three
rows over a mist gradient, the back rows one and two steps further into the mist via lighten())."""
import json
import math
import os
import random
import sys

import numba
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixel  # noqa: E402
import ash_palette as AP  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(ROOT, 'ashwood_forest', 'flora')
F_TREE, FPS_TREE = 16, 8
F_PLANT, FPS_PLANT = 8, 6
LIGHT = np.array([-0.55, -0.62, 0.56])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
L2D = np.array([-0.62, -0.78])                       # the light's direction on screen
# what still grows in Ashwood is grey-mauve, never green: moss, grass, ferns, stems
ASHMOSS = [(28, 24, 33), (45, 39, 52), (66, 58, 74), (90, 81, 98), (117, 107, 124), (148, 139, 154), (182, 175, 186)]
pixel.RAMPS['ashmoss'] = ASHMOSS
for _i, _c in enumerate(ASHMOSS):
    pixel.PAL[f'ashmoss{_i}'] = _c
    pixel.LOOKUP.setdefault(_c, ('ashmoss', _i))
RAMP = {k: np.array(v, np.uint8) for k, v in pixel.RAMPS.items()}


def C(name):
    """rgb of a palette name such as 'ash5'"""
    return pixel.PAL[name]


def rc(ramp, i):
    r = pixel.RAMPS[ramp]
    return r[int(max(0, min(len(r) - 1, i)))]


def hsh(a, b=0.0, c=0.0):
    """a smooth-free hash in 0..1 (works on arrays)"""
    h = np.sin(np.asarray(a) * 127.1 + np.asarray(b) * 311.7 + np.asarray(c) * 74.7) * 43758.5453
    return h - np.floor(h)


def adiff(a, b):
    """signed smallest angle a - b"""
    return (a - b + math.pi) % (2 * math.pi) - math.pi


# ---------------------------------------------------------------- the tube rasteriser
@numba.njit(cache=True)
def _tube(xs, ys, rls, rrs, us, zs, bid, ground, Z, S, U, R, TX, TY, ID):
    """Rasterise a tapering tube into the depth buffer. Each side has its own radius (rls on the
    left of the direction of travel, rrs on the right), so an outline can bulge on one side only."""
    H, W = Z.shape
    for i in range(len(xs) - 1):
        ax = xs[i]
        ay = ys[i]
        bx = xs[i + 1]
        by = ys[i + 1]
        dx = bx - ax
        dy = by - ay
        L2 = dx * dx + dy * dy
        if L2 < 1e-9:
            continue
        L = math.sqrt(L2)
        tx = dx / L
        ty = dy / L
        nx = -ty
        ny = tx
        rm = max(max(rls[i], rls[i + 1]), max(rrs[i], rrs[i + 1])) + 1.0
        x0 = max(0, int(math.floor(min(ax, bx) - rm)))
        x1 = min(W, int(math.ceil(max(ax, bx) + rm)) + 1)
        y0 = max(0, int(math.floor(min(ay, by) - rm)))
        y1 = min(H, int(math.ceil(max(ay, by) + rm)) + 1)
        if ground >= 0:
            y1 = min(y1, ground + 1)
        for y in range(y0, y1):
            py = y + 0.5
            for x in range(x0, x1):
                px = x + 0.5
                t = ((px - ax) * dx + (py - ay) * dy) / L2
                ov = 0.0                                   # how far past this segment's own span
                if t < 0.0:
                    ov = -t * L
                    t = 0.0
                elif t > 1.0:
                    ov = (t - 1.0) * L
                    t = 1.0
                cx = ax + t * dx
                cy = ay + t * dy
                ex = px - cx
                ey = py - cy
                c = ex * nx + ey * ny
                if c >= 0.0:
                    r = rls[i] + (rls[i + 1] - rls[i]) * t
                else:
                    r = rrs[i] + (rrs[i + 1] - rrs[i]) * t
                rr = max(r, 0.56)
                d2 = ex * ex + ey * ey
                if d2 > rr * rr:
                    continue
                s = c / rr
                if s < -1.0:
                    s = -1.0
                elif s > 1.0:
                    s = 1.0
                nzv = math.sqrt(max(0.0, 1.0 - s * s))
                z = zs[i] + (zs[i + 1] - zs[i]) * t + nzv * r * 0.5 - ov * 0.6
                if z > Z[y, x]:
                    Z[y, x] = z
                    S[y, x] = s
                    U[y, x] = us[i] + t * L
                    R[y, x] = r
                    TX[y, x] = tx
                    TY[y, x] = ty
                    ID[y, x] = bid


class Buf:
    """depth buffer plus, per pixel, where it sits on its branch"""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.Z = np.full((h, w), -1e9)
        self.S = np.zeros((h, w))
        self.U = np.zeros((h, w))
        self.R = np.zeros((h, w))
        self.TX = np.zeros((h, w))
        self.TY = np.zeros((h, w))
        self.ID = np.full((h, w), -1, np.int32)

    def tube(self, pts, r, u, z, bid, ground=-1, r2=None):
        r2 = r if r2 is None else r2
        _tube(np.ascontiguousarray(pts[:, 0], float), np.ascontiguousarray(pts[:, 1], float),
              np.ascontiguousarray(r, float), np.ascontiguousarray(r2, float), np.ascontiguousarray(u, float),
              np.ascontiguousarray(z, float),
              int(bid), int(ground), self.Z, self.S, self.U, self.R, self.TX, self.TY, self.ID)


# ---------------------------------------------------------------- paths
def catmull(ctrl, step=0.25):
    P = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = (np.array(P[i + k], float) for k in (-1, 0, 1, 2))
        n = max(2, int(np.hypot(*(p2 - p1)) / step))
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(ctrl[-1], float))
    return np.array(out)


def resample(dense, step=1.0):
    seg = np.hypot(*np.diff(dense, axis=0).T)
    arc = np.concatenate([[0], np.cumsum(seg)])
    n = max(2, int(arc[-1] / step) + 1)
    s = np.linspace(0, arc[-1], n)
    return np.stack([np.interp(s, arc, dense[:, 0]), np.interp(s, arc, dense[:, 1])], 1)


def path(ctrl, step=1.0):
    """smooth path through control points (x, y), sampled every `step` px"""
    if len(ctrl) == 2:
        a, b = np.array(ctrl[0], float), np.array(ctrl[1], float)
        n = max(2, int(np.hypot(*(b - a)) / step) + 1)
        return np.linspace(a, b, n)
    return resample(catmull(ctrl), step)


def path_r(ctrl3, step=1.0):
    """path through (x, y, r) control points; r interpolated by arc length between them"""
    pts = path([(c[0], c[1]) for c in ctrl3], step)
    cx = np.array([(c[0], c[1]) for c in ctrl3], float)
    cr = np.array([c[2] for c in ctrl3], float)
    carc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(cx, axis=0).T))])
    arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    arc = arc / max(arc[-1], 1e-6) * carc[-1]
    return pts, np.interp(arc, carc, cr)


# ---------------------------------------------------------------- frame finishing and export
def finish(a, steps=2, lit_steps=1):
    """selective outline and despeckle; `a` must keep a 1 px transparent margin"""
    a = AP.despeckle(a)
    a = AP.selout(a, steps=steps, lit_steps=lit_steps)
    return AP.despeckle(a)


def bbox(frames):
    al = np.zeros(frames[0].shape[:2], bool)
    for f in frames:
        al |= f[..., 3] > 0
    ys, xs = np.nonzero(al)
    if not len(ys):
        return 0, 0, 1, 1
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def sheet_of(frames, max_w=4096):
    h, w = frames[0].shape[:2]
    cols = max(1, min(len(frames), max_w // w))
    rows = (len(frames) + cols - 1) // cols
    sh = np.zeros((rows * h, cols * w, 4), np.uint8)
    for i, f in enumerate(frames):
        r_, c_ = divmod(i, cols)
        sh[r_ * h:(r_ + 1) * h, c_ * w:(c_ + 1) * w] = f
    return sh, cols


RECORDS = []


def export(name, kind, frames, anchor, fps=None, out=OUT, species=None):
    """crop all frames to what they ever cover, write sheet / frame 0 / json / 3x preview.
    anchor (x, y) is given in the uncropped frame's coordinates."""
    frames = [np.asarray(f, np.uint8) for f in frames]
    x0, y0, x1, y1 = bbox(frames)
    frames = [f[y0:y1, x0:x1] for f in frames]
    h, w = frames[0].shape[:2]
    sh, cols = sheet_of(frames)
    d = os.path.join(out, kind)
    os.makedirs(d, exist_ok=True)
    Image.fromarray(sh, 'RGBA').save(os.path.join(d, name + '_sheet.png'), optimize=True)
    Image.fromarray(frames[0], 'RGBA').save(os.path.join(d, name + '.png'), optimize=True)
    Image.fromarray(frames[0], 'RGBA').resize((w * 3, h * 3), Image.NEAREST).save(
        os.path.join(d, name + '_3x.png'), optimize=True)
    fps = fps if fps is not None else (FPS_TREE if len(frames) == F_TREE else (FPS_PLANT if len(frames) > 1 else 0))
    if anchor is None:                                        # flat decals: their own middle
        ax, ay = w // 2, h // 2
    else:
        ax, ay = int(round(anchor[0] - x0)), int(round(anchor[1] - y0))
    ax, ay = int(np.clip(ax, 0, w - 1)), int(np.clip(ay, 0, h - 1))
    rec = dict(name=name, species=species or name, kind=kind, frames=len(frames), fps=fps, w=int(w), h=int(h),
               sheet_cols=int(cols), anchor=[ax, ay])
    with open(os.path.join(d, name + '.json'), 'w') as fh:
        json.dump(rec, fh, indent=1)
    RECORDS.append(dict(rec, path=os.path.join(kind, name), frame0=frames[0]))
    return rec, frames


# ================================================================ trees
class Limb:
    """one tapering tube of a tree: points ~1 px apart (rest pose), radius and depth per point"""

    def __init__(self, pts, r, z=0.0, parent=-1, pidx=0, level=0, ground=-1):
        self.pts = np.asarray(pts, float)
        self.r = np.maximum(np.asarray(r, float), 0.5)
        self.z = np.broadcast_to(np.asarray(z, float), (len(self.pts),)).astype(float).copy()
        seg = np.hypot(*np.diff(self.pts, axis=0).T)
        self.u = np.concatenate([[0], np.cumsum(seg)])
        self.parent, self.pidx, self.level, self.ground = parent, pidx, level, ground
        self.end = None          # None | 'bud' | 'broken' | 'cut' (+ self.violet for a violet heart)
        self.violet = False
        self.dim = 0             # bands darker: limbs at the back
        self.bare = False
        self.leafy = 0.0
        self.flex = None
        self.twist = 0.0         # spiral grain: across-shift per px along (the wrung bark)
        self.rl = self.r.copy()  # the radius on each side of the limb (organic() makes them differ)
        self.rr = self.r.copy()

    def organic(self, rng, amt=1.0, wobble=True):
        """No constant-width pipes: the centreline wanders and kinks a little, the taper is uneven,
        and each side bulges and narrows on its own - burls, knot bumps, a pinch here and there."""
        n = len(self.pts)
        if n < 3:
            return
        u = self.u
        r = self.r
        if wobble:
            tg = np.gradient(self.pts, axis=0)
            tg = tg / np.maximum(np.hypot(tg[:, 0], tg[:, 1])[:, None], 1e-6)
            nrm = np.stack([-tg[:, 1], tg[:, 0]], 1)
            ph = [rng.uniform(0, 6.3) for _ in range(3)]
            lat = (0.45 + 0.05 * r) * amt * (0.6 * np.sin(u / 9.0 + ph[0]) + 0.4 * np.sin(u / 4.1 + ph[1]))
            for _ in range(int(u[-1] / 28) + 1):                          # kinks: a sideways step
                c = rng.uniform(0, u[-1])
                lat = lat + rng.choice((-1, 1)) * rng.uniform(0.5, 1.2) * amt / (1 + np.exp(-(u - c) / 1.2))
            lat = lat - lat[0]
            self.pts = self.pts + nrm * lat[:, None] * np.minimum(1.0, u / 6.0)[:, None]
            seg = np.hypot(*np.diff(self.pts, axis=0).T)
            self.u = u = np.concatenate([[0], np.cumsum(seg)])
        taper = 1 + amt * (0.07 * np.sin(u / 13.0 + rng.uniform(0, 6.3)) + 0.05 * np.sin(u / 5.3 + rng.uniform(0, 6.3)))
        sides = []
        for _ in range(2):
            f = taper * (1 + amt * (0.05 * np.sin(u / 6.1 + rng.uniform(0, 6.3)) + 0.04 * np.sin(u / 2.7 + rng.uniform(0, 6.3))))
            sides.append(f)
        for _ in range(int(u[-1] / 22 * amt) + 1):                       # burls, knot bumps and pinches
            c = rng.uniform(0.05, 0.95) * u[-1]
            w = rng.uniform(1.5, 5.0) * (1 + r.mean() / 10)
            a = rng.choice((1, 1, 1, -0.4)) * rng.uniform(0.1, 0.26) * amt
            sides[rng.randrange(2)] *= 1 + a * np.exp(-((u - c) / w) ** 2)
        self.rl = np.maximum(r * sides[0], 0.5)
        self.rr = np.maximum(r * sides[1], 0.5)

    def at_f(self, f):
        return self.at_u(self.u[-1] * f)

    def tangent(self, k):
        k0, k1 = max(0, k - 2), min(len(self.pts) - 1, k + 2)
        d = self.pts[k1] - self.pts[k0]
        return d / (np.hypot(*d) + 1e-9)

    def at_u(self, u):
        return int(np.clip(np.searchsorted(self.u, u), 0, len(self.u) - 1))


ASH_STYLE = dict(seg=(6, 11), kink=0.2, trop=0.09, target=-math.pi / 2, spread=(0.5, 0.95), spacing=(8, 14),
                 p_child=0.75, child_len=(0.45, 0.75), min_r=0.95, tip_r=0.55, max_level=6, first=0.2,
                 last=0.9, taper=0.85, bud=0.7)


def grow(T, pid, k, ang, length, r0, rng, st, level=1, zoff=None, leafy=1.0, bare=False):
    """Grow a limb out of limb `pid` at its point k: elbowed segments bending toward the style's
    target (up for ash, down for the weeping tree), then its own side branches, recursively."""
    par = T.limbs[pid]
    x, y = par.pts[k]
    ctrl = [(x, y)]
    a = ang
    walked = 0.0
    while walked < length - 0.5:
        sl = min(rng.uniform(*st['seg']), length - walked)
        frac = (walked + sl) / length
        a += rng.gauss(0, st['kink'])
        tgt = st['target'](frac) if callable(st['target']) else st['target']
        a += adiff(tgt, a) * st['trop'] * (0.4 + 1.2 * frac)
        x, y = x + math.cos(a) * sl, y + math.sin(a) * sl
        ctrl.append((x, y))
        walked += sl
    pts = path(ctrl, 1.0)
    n = len(pts)
    t = np.linspace(0, 1, n)
    r = r0 + (st['tip_r'] - r0) * t ** st['taper']
    u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    r = r * (1 + 0.32 * np.exp(-u / (1.4 * r0 + 1)))                    # the collar where it leaves its parent
    z0 = par.z[k] + (zoff if zoff is not None else rng.uniform(-1, 1) * (par.r[k] * 0.7 + 3))
    z = z0 + np.linspace(0, rng.uniform(-5, 5), n)
    L = Limb(pts, r, z, pid, k, level)
    L.organic(rng, 0.6)
    L.bare = bare
    L.dim = 1 if z0 < -6 else 0
    lid = T.add(L)
    if r0 < st['min_r'] * 1.9 or level >= st['max_level']:
        L.leafy = 0.0 if bare else leafy
        L.end = 'bud' if (bare or rng.random() < 0.35) and rng.random() < st['bud'] else None
    if r0 > st['min_r'] and level < st['max_level']:
        side = rng.choice((-1, 1))
        pos = st['first'] * length + rng.uniform(0, 4)
        while pos < st['last'] * length:
            i = L.at_u(pos)
            if rng.random() < st['p_child']:
                tg = L.tangent(i)
                la = math.atan2(tg[1], tg[0])
                ca = la + side * rng.uniform(*st['spread'])
                cl = max(5.0, (length - pos) * rng.uniform(*st['child_len']) + rng.uniform(2, 8))
                cr = max(st['tip_r'] + 0.1, r[i] * rng.uniform(0.55, 0.72))
                grow(T, lid, i, ca, cl, cr, rng, st, level + 1, None, leafy, bare or rng.random() < T.p_bare)
                side = -side
            pos += rng.uniform(*st['spacing']) * (0.55 + 0.22 * r[i])
    return lid


class AshTree:
    """A tree: limbs (tubes), pinned decorations and leaf sprays; frame(f) paints it on frame f."""

    def __init__(self, name, w, h, base, seed, amp=2.4, far=False, leaf=(4, 1.25), p_bare=0.25, violet=0.05, k=1.0,
                 off=(0, 0)):
        self.k = k
        M = 16 if amp else 4                                   # a margin all round, so nothing is cut by the canvas
        off = (off[0] + M, off[1] + M)
        self.off = off                                         # design-space shift (room for a limb on the left)
        self.name, self.w, self.h = name, int(math.ceil((w + 2 * M) * k)) + 4, int(math.ceil((h + 2 * M) * k)) + 4
        self.base = ((base[0] + off[0]) * k, (base[1] + off[1]) * k)
        self.species = name
        self.rng = random.Random(seed)
        self.seed = seed
        self.limbs = []
        self.leaves = []
        self.amp = amp
        self.far = far
        self.leaf = leaf
        self.p_bare = p_bare
        self.p_violet = violet
        self.decos = []          # callables painting on the rest pose: f(D)
        self.D = None
        self.skirt = None        # the soil, moss and litter heaped round the foot (made at rest)
        self.phase = 0.0

    def add(self, limb):
        self.limbs.append(limb)
        return len(self.limbs) - 1

    def hand(self, ctrl3, parent=-1, z=0.0, ground=-1, level=0, end=None, violet=False, dim=0, leafy=0.0,
             gnarl=0.0, bare=False, twist=0.0, wob=True):
        """a limb placed by hand: control points (x, y, r) in design pixels (scaled by the tree's k);
        wob=False keeps its line exactly (the wrungbark's coils) while its outline still goes uneven"""
        k_ = self.k
        ox, oy = self.off
        ctrl3 = [((c[0] + ox) * k_, (c[1] + oy) * k_, max(0.6, c[2] * k_)) for c in ctrl3]
        if ground >= 0:
            ground = int(round((ground + oy) * k_))
        pts, r = path_r(ctrl3)
        k = 0
        if parent >= 0:
            P = self.limbs[parent].pts
            k = int(np.argmin(np.hypot(*(P - pts[0]).T)))
        L = Limb(pts, r, z, parent, k, level, ground)
        L.end, L.violet, L.dim, L.leafy, L.bare, L.twist = end, violet, dim, leafy, bare, twist
        if len(L.pts) > 4 and r.max() > 1.2 * k_:
            L.organic(self.rng, (0.45 + gnarl * 4) * (1.0 if not self.far else 0.6), wobble=wob)
        return self.add(L)

    def twigs(self, lid, rng, st, every=(10, 18), start=0.15, stop=0.95, lenf=(0.35, 0.6), rf=(0.4, 0.6),
              leafy=1.0, side0=None, down=False, p=0.85):
        """grow side branches along a hand-placed limb"""
        L = self.limbs[lid]
        side = side0 or rng.choice((-1, 1))
        total = L.u[-1]
        every = (every[0] * self.k, every[1] * self.k)
        if self.k != 1.0:
            st = dict(st, seg=(st['seg'][0] * max(self.k, 0.6), st['seg'][1] * max(self.k, 0.6)),
                      spacing=(st['spacing'][0] * self.k, st['spacing'][1] * self.k))
        pos = start * total + rng.uniform(0, every[0] * 0.5)
        while pos < stop * total:
            i = L.at_u(pos)
            if rng.random() < p:
                tg = L.tangent(i)
                la = math.atan2(tg[1], tg[0])
                ca = la + side * rng.uniform(*st['spread'])
                if down:
                    ca = la + side * rng.uniform(0.3, 0.9)
                cl = (total - pos) * rng.uniform(*lenf) + L.r[i] * rng.uniform(4, 8)
                cr = max(st['tip_r'] + 0.15, L.r[i] * rng.uniform(*rf))
                grow(self, lid, i, ca, cl, cr, rng, st, L.level + 1, None, leafy, L.bare or rng.random() < self.p_bare)
                side = -side
            pos += rng.uniform(*every)

    # -- wind
    def finalize(self):
        allf = []
        for L in self.limbs:
            c0 = self.limbs[L.parent].flex[L.pidx] if L.parent >= 0 else 0.0
            rm = 0.5 * (L.r[1:] + L.r[:-1])
            comp = np.diff(L.u) / (rm + 1.3) ** 1.55
            L.flex = c0 + np.concatenate([[0], np.cumsum(comp)])
            allf.append(L.flex)
        top = np.percentile(np.concatenate(allf), 97) + 1e-6
        for L in self.limbs:
            L.flexn = np.clip(L.flex / top, 0, 1.25)
        self._leaves()

    def offsets(self, f):
        if f is None:
            return [np.zeros((len(L.pts), 2), int) for L in self.limbs]
        t = 2 * math.pi * f / F_TREE + self.phase
        out = []
        for L in self.limbs:
            fl = L.flexn
            dx = self.amp * fl * np.sin(t - 0.8 * fl) + 0.32 * self.amp * fl * fl * np.sin(2 * t + 1.1 - 1.4 * fl)
            dy = 0.18 * self.amp * fl * fl * (np.cos(2 * t + 0.4) - 1) * (np.abs(L.pts[:, 0] - self.base[0]) > 30)
            out.append(np.stack([np.round(dx), np.round(dy)], 1).astype(int))
        return out

    # -- painting
    def raster(self, offs):
        B = Buf(self.w, self.h)
        for lid, L in enumerate(self.limbs):
            B.tube(L.pts + offs[lid], L.rl, L.u, L.z, lid, L.ground, L.rr)
        return B

    def frame(self, f):
        offs = self.offsets(f)
        B = self.raster(offs)
        a = shade_bark(B, self)
        ends(a, B, self, offs)
        if self.D is None:                                    # decorations: painted once, at rest
            self.D = Deco(self, a, B)
            for fn in self.decos:
                fn(self.D)
            a = self.D.a
        else:
            self.D.apply(a, B, offs, f)
        if self.skirt is None:
            self.skirt = make_skirt(self, B, random.Random(self.seed + 5))
        if self.skirt is not False:
            sm = self.skirt[..., 3] > 0
            a[sm] = self.skirt[sm]
            B.ID[sm] = -4
            B.Z[sm] = 1e6
        draw_leaves(a, B, self, offs, f)
        if self.far:
            a = far_swap(a)
        return finish(a)

    def frames(self):
        self.frame(None)                                      # paints the decorations at rest
        return [self.frame(f) for f in range(F_TREE)]


def _shift(a, dy, dx, fill):
    out = np.full_like(a, fill)
    h, w = a.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return out


def ash_net(AC, U, ids, sx):
    """The ash's bark: a net of crevices that branch and rejoin round raised, diamond-ish plates, the
    plates drawn out along the grain. Cells of a staggered grid in (across, along), each with a jittered
    centre, measured with a stretched L1 distance so the cells come out as long diamonds.
    Returns (px from the nearest crevice, plate offset across, along, plate hash)."""
    sy = sx * 2.7
    X, Y = AC / sx, U / sy
    d1 = np.full(AC.shape, 1e9)
    d2 = np.full(AC.shape, 1e9)
    cdx = np.zeros(AC.shape)
    cdy = np.zeros(AC.shape)
    cid = np.zeros(AC.shape)
    i0 = np.floor(X)
    for di in (-1, 0, 1):
        i = i0 + di
        yoff = 0.5 * np.mod(i, 2)
        j0 = np.floor(Y - yoff)
        for dj in (-1, 0, 1):
            j = j0 + dj
            px = i + 0.2 + 0.6 * hsh(i, j, ids)
            py = j + yoff + 0.15 + 0.7 * hsh(i, j, ids + 3.3)
            dx = (X - px) * sx
            dy = (Y - py) * sy
            d = np.abs(dx) + np.abs(dy) * (sx / sy)
            closer = d < d1
            d2 = np.where(closer, d1, np.minimum(d2, d))
            cdx = np.where(closer, dx, cdx)
            cdy = np.where(closer, dy, cdy)
            cid = np.where(closer, hsh(i, j, ids + 7.7), cid)
            d1 = np.where(closer, d, d1)
    return (d2 - d1) * 0.5, cdx, cdy, cid


def shade_bark(B, T, notch=True):
    """Ash bark on every limb: a round form in a few bands (dark side, a little reflected light on the far
    edge), the net of deep charcoal crevices with raised plates between them, each plate's bevel lit on
    its upper left and shaded below, contact shadow wherever one limb lies over another and at the roots."""
    a = np.zeros((B.h, B.w, 4), np.uint8)
    m = B.ID >= 0
    if not m.any():
        return a
    # cast and contact shadow, in screen space: something nearer just up-left of a pixel shades it
    cast1 = np.zeros(m.shape, bool)
    cast2 = np.zeros(m.shape, bool)
    for (dy, dx, deep) in ((1, 1, True), (1, 0, False), (2, 1, False), (2, 2, False), (3, 2, False)):
        Zs = _shift(B.Z, dy, dx, -1e9)
        Is = _shift(B.ID, dy, dx, -1)
        hit = m & (Is >= 0) & (Is != B.ID) & (Zs > B.Z + 1.2)
        if deep:
            cast2 |= hit
        else:
            cast1 |= hit
    ys, xs = np.nonzero(m)
    ids = B.ID[m]
    S, U, R = B.S[m], B.U[m], B.R[m]
    TX, TY = B.TX[m], B.TY[m]
    NX, NY = -TY, TX
    nl = NX * LIGHT[0] + NY * LIGHT[1]
    nz = np.sqrt(np.clip(1 - S * S, 0, 1))
    lit = S * nl + nz * LIGHT[2]
    ph = hsh(ids, 3.1) * 6.3
    lit = lit + 0.05 * np.sin(U * 0.13 + ph)
    dim = np.array([L.dim for L in T.limbs])[ids]
    twist = np.array([L.twist for L in T.limbs])[ids]
    big = R >= 3.2
    thin = R < 1.4
    AC = np.arcsin(np.clip(S, -1, 1)) * R - twist * U
    sx = np.where(R > 10, 5.2, np.where(R > 5, 4.4, 3.6))
    e, cdx, cdy, cid = ash_net(AC, U, ids, sx)
    e_scr = e * np.maximum(nz, 0.3)
    furrow = big & (e_scr < np.where(R > 5, 0.46, 0.3))
    deep = big & (e_scr < 0.26)
    # the plate's bevel: which way from the plate's middle this pixel lies, on screen
    qx, qy = cdx / sx, cdy / (sx * 2.7 * 1.6)                       # mostly across: long ridges
    vx = NX * qx + TX * qy
    vy = NY * qx + TY * qy
    toward = (vx * L2D[0] + vy * L2D[1]) / (np.hypot(vx, vy) + 1e-6)
    bevel = (R > 5) & ~furrow & (e_scr < 1.5)
    plate = np.where(big, (cid - 0.5) * 0.16, 0.0)
    idx = np.digitize(lit + plate, [-0.05, 0.3, 0.64]) + 2                 # 2 .. 5: the round form
    idx = idx + np.where(bevel & (toward > 0.3), 1, 0) - np.where(bevel & (toward < -0.3), 1, 0)
    idx = idx + np.where(bevel & (toward > 0.3) & (lit > 0.78), 1, 0)       # ash7 only on the best-lit ridges
    refl = (S * nl > 0.0) & (np.abs(S) > 0.8) & (lit < 0.1) & big          # reflected light on the far edge
    idx = np.where(refl, np.minimum(idx + 1, 3), idx)
    idx = np.where(thin, np.where(lit > 0.32, 4, 3), np.where(R < 3.2, np.minimum(idx, 5), idx))
    idx = idx - dim
    idx = idx - cast1[m] - 2 * cast2[m]
    gr = np.array([L.ground for L in T.limbs])[ids]
    near = (gr >= 0) & (ys > gr - 4)
    idx = idx - near - (near & (ys > gr - 2))
    idx = np.clip(idx, 1, 8)
    rgb = RAMP['ash'][idx]
    fur = np.where(deep[:, None], RAMP['char'][np.where(lit > 0.6, 2, 1)], RAMP['char'][2])
    fur = np.where((~deep & (lit > 0.55))[:, None], RAMP['ash'][2], fur)
    rgb = np.where(furrow[:, None], fur, rgb)
    a[m, :3] = rgb
    a[m, 3] = 255
    if notch:                                                  # where a crevice meets the outline, it bites in
        cut = furrow & (np.abs(S) > 0.8) & (R > 3.5)
        a[ys[cut], xs[cut]] = 0
        B.ID[ys[cut], xs[cut]] = -1
        B.Z[ys[cut], xs[cut]] = -1e9
    return a


def _local(limb, k, s, ra, rb):
    """pixels round a point on a limb in its own frame: yields (x, y, along, across)"""
    p = limb.pts[k]
    tg = limb.tangent(k)
    nrm = np.array([-tg[1], tg[0]])
    c = p + nrm * s * limb.r[k]
    R = int(max(ra, rb)) + 2
    for y in range(int(c[1]) - R, int(c[1]) + R + 1):
        for x in range(int(c[0]) - R, int(c[0]) + R + 1):
            d = np.array([x + 0.5, y + 0.5]) - c
            yield x, y, float(d @ tg), float(d @ nrm)


def _toward(limb, k):
    """(along, across) components of the direction toward the light, in the limb's frame"""
    tg = limb.tangent(k)
    nrm = np.array([-tg[1], tg[0]])
    return float(tg @ L2D), float(nrm @ L2D)


class Deco:
    """Paint on the tree at rest; each painted pixel is pinned to the branch point under it and rides
    with it on every frame (only where that branch is still the one showing)."""

    def __init__(self, T, a, B):
        self.T, self.a, self.B = T, a, B
        self.lim = np.full(B.ID.shape, -1, np.int32)
        self.k = np.zeros(B.ID.shape, np.int32)
        self.over = np.zeros(B.ID.shape, bool)
        self.glow = np.full(B.ID.shape, -1.0)

    def glowpx(self, x, y, level, limb, k=None, over=False):
        """a pixel of the old violet that breathes: level 0 (faint rim) .. 1 (the hot core)"""
        if self.px(x, y, glow_col(level, 0.0), limb, k, over):
            self.glow[int(y), int(x)] = level

    def px(self, x, y, col, limb, k=None, over=False):
        x, y = int(x), int(y)
        if not (0 <= x < self.T.w and 0 <= y < self.T.h):
            return False
        if not over and self.B.ID[y, x] != limb:
            return False
        if k is None:
            k = self.T.limbs[limb].at_u(self.B.U[y, x]) if self.B.ID[y, x] == limb else 0
        self.a[y, x, :3] = C(col) if isinstance(col, str) else col
        self.a[y, x, 3] = 255
        self.lim[y, x] = limb
        self.k[y, x] = k
        self.over[y, x] = over
        return True

    def apply(self, a, B, offs, f=None):
        ys, xs = np.nonzero(self.lim >= 0)
        if not len(ys):
            return
        lim, kk, ov = self.lim[ys, xs], self.k[ys, xs], self.over[ys, xs]
        col = self.a[ys, xs].copy()
        gl = self.glow[ys, xs]
        if f is not None and (gl >= 0).any():
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * f / F_TREE)
            for i in np.nonzero(gl >= 0)[0]:
                col[i, :3] = glow_col(gl[i], pulse)
        d = np.array([offs[l][k] for l, k in zip(lim, kk)]).reshape(-1, 2)
        X, Y = xs + d[:, 0], ys + d[:, 1]
        ok = (X >= 0) & (X < B.w) & (Y >= 0) & (Y < B.h)
        X, Y, lim, ov, col = X[ok], Y[ok], lim[ok], ov[ok], col[ok]
        here = B.ID[Y, X]
        show = (here == lim) | (ov & ((here < 0) | (here == lim)))
        a[Y[show], X[show]] = col[show]
        B.ID[Y[show & (here < 0)], X[show & (here < 0)]] = lim[show & (here < 0)]


def ends(a, B, T, offs):
    """what happens at the end of a limb: black ash buds on bare twigs, sawn faces with growth rings,
    or a broken end of splinters round a violet heart"""
    for lid, L in enumerate(T.limbs):
        if L.end is None:
            continue
        k = len(L.pts) - 1
        p = L.pts[k] + offs[lid][k]
        tg = L.tangent(k)
        nrm = np.array([-tg[1], tg[0]])
        r = L.r[k]
        lt, ln = _toward(L, k)
        zf = L.z[k] + r + 1

        def put(x, y, col):
            x, y = int(math.floor(x)), int(math.floor(y))
            if 0 <= x < B.w and 0 <= y < B.h and zf >= B.Z[y, x]:
                a[y, x, :3] = C(col)
                a[y, x, 3] = 255
                B.Z[y, x] = zf
                B.ID[y, x] = lid
        if L.end in ('cut', 'broken'):                          # square the tube off: no round cap
            R_ = int(r) + 3
            for y in range(int(p[1]) - R_, int(p[1]) + R_ + 1):
                for x in range(int(p[0]) - R_, int(p[0]) + R_ + 1):
                    if 0 <= x < B.w and 0 <= y < B.h and B.ID[y, x] == lid:
                        if (np.array([x + 0.5, y + 0.5]) - p) @ tg > 0.2:
                            a[y, x] = 0
                            B.ID[y, x] = -1
                            B.Z[y, x] = -1e9
        if L.end == 'bud':
            for j in (1, 2):
                q = p + tg * (j + 0.3)
                put(q[0], q[1], 'char1' if j == 1 else 'char2')
        elif L.end == 'cut':
            cut_face(put, p, tg, r, L.violet, random.Random(lid * 13 + T.seed))
        elif L.end == 'broken':
            torn_end(put, p, tg, nrm, r, ln, L.violet, random.Random(lid * 7 + T.seed))


def cut_face(put, p, tg, r, violet, rng):
    """A sawn end seen a little from the side: a slanted oval, darker where it turns from the light, growth
    rings, a dark pith or a violet heart, one check crack running out from the middle, an uneven bark lip."""
    th = math.atan2(tg[1], tg[0]) + 0.4
    ax_ = np.array([math.cos(th), math.sin(th)])                 # the face's short axis (tilted)
    bx_ = np.array([-ax_[1], ax_[0]])
    A, Bw = max(1.6, r * 0.55), r + 0.4
    c = p + tg * (A * 0.35)
    crack = rng.uniform(0, 6.3)
    R_ = int(Bw) + 3
    for y in range(int(c[1]) - R_, int(c[1]) + R_ + 1):
        for x in range(int(c[0]) - R_, int(c[0]) + R_ + 1):
            d = np.array([x + 0.5, y + 0.5]) - c
            u, v = (d @ ax_) / A, (d @ bx_) / Bw
            e = math.sqrt(u * u + v * v)
            if e > 1.0:
                continue
            ang = math.atan2(v, u)
            tw = (d @ L2D) / Bw
            lip = 1.0 - (1.3 + 0.7 * (math.sin(ang * 3 + crack) > 0.3)) / Bw
            if e > lip:
                col = 'ash4' if tw > 0.25 else ('ash2' if tw > -0.3 else 'char2')
            elif violet and e < 0.22:
                col = 'spirit3' if e < 0.11 else 'spirit2'
            elif e < 0.1:
                col = 'ash3'
            else:
                ring = (e * Bw / 1.8) % 1.0
                col = 'ash6' if tw > 0.35 else ('ash5' if tw > -0.25 else 'ash4')
                if ring < 0.28:
                    col = {'ash6': 'ash5', 'ash5': 'ash4', 'ash4': 'ash3'}[col]
                if abs(adiff(ang, crack)) < 0.7 / (e * Bw + 1) and e > 0.12:
                    col = 'char1'
            put(x, y, col)


def torn_end(put, p, tg, nrm, r, ln, violet, rng):
    """A limb torn off: a dark broken socket and a ragged fringe of fibres, pale where they catch the
    light, with the violet heart showing between them."""
    for al in np.arange(-1.0, 1.01, 0.5):                           # the dark broken socket
        for ac in np.arange(-r, r + 0.01, 0.5):
            q = p + tg * al + nrm * ac
            put(q[0], q[1], 'spirit2' if (violet and abs(ac) < r * 0.35) else 'char1')
    n = int(r * 1.3) + 2
    for j in range(n):
        ac0 = -r * 0.95 + (j + rng.uniform(0.1, 0.9)) * 1.9 * r / n
        edge = abs(ac0) / r
        ln_ = rng.uniform(0.5, 2.2) * r * (1.0 - 0.5 * edge) + 1
        if rng.random() < 0.25:
            ln_ *= 0.4
        wd = rng.choice((0.5, 0.5, 1.0, 1.5))
        bend = rng.uniform(-0.3, 0.3)
        litside = ac0 * ln > 0
        core = violet and abs(ac0) < r * 0.3
        if core:
            ln_ = min(ln_, 2.5)                                 # the violet heart shows deep in the break
        for al in np.arange(0.5, ln_, 0.5):
            t = al / ln_
            for ac in np.arange(0, wd + 0.01, 0.5):
                q = p + tg * al + nrm * (ac0 + ac + bend * al)
                if core:
                    col = 'spirit3' if t < 0.5 else 'spirit2'
                elif litside:
                    col = 'ash6' if t > 0.55 else 'ash5'
                else:
                    col = 'ash4' if t > 0.55 else 'ash3'
                put(q[0], q[1], col)


# ---------------------------------------------------------------- the ground at the foot
def make_skirt(T, B, rng):
    """Soil heaped round wherever the tree meets the ground, so its roots dive in under it instead of
    sitting on top: a low mound, lit along its upper-left slopes, darker at its foot, with a few cushions
    of ashmoss and fallen leaves lying on it. One mound per stretch of roots."""
    grounded = [lid for lid, L in enumerate(T.limbs) if L.ground >= 0]
    if not grounded:
        return False
    G = max(T.limbs[l_].ground for l_ in grounded)
    h, w = B.ID.shape
    band = np.isin(B.ID[max(0, G - 3):G + 1], grounded).any(0)
    cols = np.nonzero(band)[0]
    if not len(cols):
        return False
    runs, start = [], cols[0]
    for c0, c1 in zip(cols[:-1], cols[1:]):
        if c1 - c0 > 6:
            runs.append((start, c0))
            start = c1
    runs.append((start, cols[-1]))
    a = np.zeros((h, w, 4), np.uint8)
    k = max(T.k, 0.5)
    bx = T.base[0]
    for (x0, x1) in runs:
        pad = int(5 + 4 * k)
        xs = np.arange(max(0, x0 - pad), min(w, x1 + pad + 1))
        t = (xs - xs[0]) / max(1, xs[-1] - xs[0])
        ph = rng.uniform(0, 6.3)
        env = np.sin(np.pi * t) ** 0.6
        hgt = env * (2.2 + 1.1 * np.sin(xs / 6.1 + ph) + 0.7 * np.sin(xs / 2.9 + 2 * ph)) * k
        if x0 - 2 <= bx <= x1 + 2:                                   # heaped up against the trunk's foot
            half = max(bx - xs[0], xs[-1] - bx, 1)
            hgt = hgt + 13.0 * k * np.clip(1 - np.abs(xs - bx) / (half * 0.8), 0, 1) ** 1.3
        else:
            hgt = hgt + 1.5 * k
        hgt = np.round(np.maximum(hgt, 0)).astype(int)
        top = {}
        for i, x in enumerate(xs):
            n = hgt[i]
            if n <= 0:
                continue
            left = hgt[i - 1] if i else 0
            for j in range(n):
                y = G - j
                if not 0 <= y < h:
                    continue
                if j == n - 1:
                    col = 'ashsoil4' if left < n else 'ashsoil3'
                elif j == n - 2:
                    col = 'ashsoil3' if left < n - 1 else 'ashsoil2'
                elif j == 0:
                    col = 'ashsoil1'
                else:
                    col = 'ashsoil2'
                a[y, x] = (*C(col), 255)
            top[x] = G - n + 1
        if not top:
            continue
        tx = sorted(top)
        for _ in range(len(tx) // 9):                                 # clods in the soil: lit on top, dark below
            X = rng.choice(tx)
            Y = rng.randint(top[X] + 1, G - 1) if G - 1 > top[X] + 1 else None
            if Y is None:
                continue
            for (dx, dy, col) in ((0, 0, 'ashsoil3'), (1, 0, 'ashsoil3'), (0, 1, 'ashsoil1'), (1, 1, 'ashsoil1')):
                if a[Y + dy, X + dx, 3]:
                    a[Y + dy, X + dx] = (*C(col), 255)
        # cushions of ashmoss on the mound
        for _ in range(max(1, len(tx) // 24)):
            c = rng.choice(tx)
            bw = rng.randint(3, 6)
            for dx in range(bw):
                X = c + dx
                if X not in top:
                    continue
                hh = 1 + int(math.sin(math.pi * (dx + 0.5) / bw) * 1.6)
                for j in range(hh + 1):
                    Y = top[X] - j
                    if 0 <= Y < h:
                        col = ('ashmoss4' if dx < bw * 0.6 else 'ashmoss3') if j == hh else ('ashmoss2' if j == 0 else 'ashmoss3')
                        a[Y, X] = (*C(col), 255)
        # fallen leaves lying on it, thicker near the trunk
        for _ in range(max(2, len(tx) // 7)):
            X = rng.choice(tx)
            ramp, base = rng.choice((('ashleaf', 3), ('ashleaf', 4), ('ashsoil', 4), ('ashleaf', 3), ('ashsoil', 5),
                                     ('spirit', 2)))
            leg = {'l': f'{ramp}{base + 1}', 'm': f'{ramp}{base}', 'd': f'{ramp}{base - 1}'}
            for (dx, dy, col) in tpl(FLAT_LEAF[rng.randrange(len(FLAT_LEAF))], leg, 1, 1, rng.random() < 0.5):
                Y, XX = top[X] + dy + rng.choice((0, 0, 1)), X + dx
                if 0 <= Y < h and 0 <= XX < w and Y <= G:
                    a[Y, XX] = (*C(col), 255)
    return a


# ---------------------------------------------------------------- decorations (painted at rest)
def knot(D, lid, k, s, A=3.0, Bw=2.2):
    """an eye where a twig fell: dark heart, a lit far wall, a raised lip"""
    L = D.T.limbs[lid]
    lt, ln = _toward(L, k)
    for x, y, al, ac in _local(L, k, s, A + 2, Bw + 2):
        e = math.sqrt((al / A) ** 2 + (ac / Bw) ** 2)
        tw = al * lt + ac * ln
        if e < 0.5:
            col = 'char0'
        elif e < 1.0:
            col = 'ash3' if tw < -0.3 else 'char1'
        elif e < 1.0 + 1.4 / min(A, Bw):
            col = 'ash6' if tw > 0.2 else ('ash4' if tw > -0.6 else 'ash2')
        else:
            continue
        D.px(x, y, col, lid, k)


def hollow(D, lid, k, s, A=8.0, Bw=5.0):
    """a hollow in the wood: deep inside, its lower inner wall catching the light, a rolled lip"""
    L = D.T.limbs[lid]
    lt, ln = _toward(L, k)
    for x, y, al, ac in _local(L, k, s, A + 3, Bw + 3):
        wob = 1 + 0.08 * math.sin(math.atan2(al, ac) * 3 + lid)
        e = math.sqrt((al / A) ** 2 + (ac / Bw) ** 2) / wob
        tw = (al * lt + ac * ln) / max(A, Bw)
        if e < 1.0:
            if tw < -0.42 and e > 0.55:
                col = 'ash3' if e > 0.78 else 'char2'
            elif tw < -0.15 and e > 0.7:
                col = 'char2'
            else:
                col = 'char0'
        elif e < 1.0 + 1.5 / min(A, Bw):
            col = 'ash2' if tw > 0.25 else ('ash5' if tw < -0.1 else 'ash3')
        elif e < 1.0 + 2.8 / min(A, Bw):
            col = 'ash6' if tw > 0.3 else ('ash2' if tw < -0.35 else None)
            if col is None:
                continue
        else:
            continue
        D.px(x, y, col, lid, k)


def scar(D, lid, k, s, A=6.0, Bw=5.0, violet=False, stain=10):
    """where the tribe sawed a limb off flush: a pale face with growth rings and radial checks,
    a callus lip round it, a grey stain run down the bark below"""
    L = D.T.limbs[lid]
    lt, ln = _toward(L, k)
    rays = [random.Random(lid + k).uniform(0, 6.3) for _ in range(3)]
    nr = max(2.0, min(A, Bw) / 1.7)
    for x, y, al, ac in _local(L, k, s, A + 3, Bw + 3):
        e = math.sqrt((al / A) ** 2 + (ac / Bw) ** 2)
        tw = (al * lt + ac * ln) / max(A, Bw)
        th = math.atan2(al / A, ac / Bw)
        if e < 1.0:
            if violet and e < 0.3:
                col = 'spirit3' if e < 0.13 else 'spirit2'
            elif violet and e < 0.42:
                col = 'spirit1'
            elif (e * nr) % 1.0 < 0.26 and e > 0.2:
                col = 'ash4' if tw > -0.2 else 'ash3'
            else:
                col = 'ash6' if tw > 0.25 else ('ash5' if tw > -0.35 else 'ash4')
            if e > 0.32 and any(abs(adiff(th, r_)) < 0.6 / (e * max(A, Bw)) for r_ in rays[:2]):
                col = 'char1' if e < 0.85 else 'ash2'
        elif e < 1.0 + 1.3 / min(A, Bw):
            col = 'ash6' if tw > 0.15 else ('ash3' if tw > -0.4 else 'char2')
        elif e < 1.0 + 2.5 / min(A, Bw):
            col = 'ash5' if tw > 0.2 else ('ash2' if tw < -0.3 else None)
            if col is None:
                continue
        else:
            continue
        D.px(x, y, col, lid, k)
    # the stain run down from it
    tg = L.tangent(k)
    if stain and tg[1] < -0.5:
        kk = k
        for j in range(stain):
            kk2 = L.at_u(L.u[k] - A - 1 - j)
            for ac in (-1, 0, 1) if j < stain * 0.6 else (0,):
                p = L.pts[kk2] + np.array([-tg[1], tg[0]]) * (s * L.r[kk2] + ac)
                x, y = int(p[0]), int(p[1])
                if 0 <= x < D.T.w and 0 <= y < D.T.h and D.B.ID[y, x] == lid:
                    cur = tuple(int(v) for v in D.a[y, x, :3])
                    D.px(x, y, AP.darker(cur, 1), lid, kk2)


def notch(D, lid, k, s, hn=7.0, wn=6.0):
    """an axe notch: a dark upper face sloping in, a pale chopped floor, chop lines on the floor"""
    L = D.T.limbs[lid]
    for x, y, al, ac in _local(L, k, s, hn + 2, wn + 2):
        if al >= 0:
            w = wn * (1 - al / hn)
            if abs(ac) > w or al > hn:
                continue
            col = 'char1' if al < 1.0 else ('ash2' if abs(ac) > w - 1.2 else 'ash3')
        else:
            w = wn * (1 - (-al) / (hn * 0.5))
            if abs(ac) > w:
                continue
            col = 'ash6' if -al < 1.3 else ('ash4' if (int(ac + 20) % 3 == 0) else 'ash5')
            if abs(ac) > w - 1.1:
                col = 'ash3'
        D.px(x, y, col, lid, k)


def peel(D, lid, k, s, length=14, wd=2.5, violet=False):
    """a strip of bark lifting away: pale on its lit edge, a dark gap beside it, curling at the foot"""
    L = D.T.limbs[lid]
    lt, ln = _toward(L, k)
    away = -1 if ln > 0 else 1
    for x, y, al, ac in _local(L, k, s, length + 2, wd + 4):
        if not (-length * 0.5 <= al <= length * 0.5):
            continue
        t = (al + length * 0.5) / length
        w = wd * (0.55 + 0.45 * math.sin(math.pi * t))
        off = ac * -away
        if -w * 0.5 <= off <= w * 0.5:
            col = 'ash6' if off < -w * 0.5 + 1.0 else 'ash5'
        elif w * 0.5 < off <= w * 0.5 + 2.0:
            col = 'char0' if off <= w * 0.5 + 1.0 else 'char2'
        elif violet and w * 0.5 + 1.0 < off <= w * 0.5 + 2.0 and 0.2 < t < 0.8:
            col = 'spirit2'
        else:
            continue
        D.px(x, y, col, lid, k)


def crack(D, lid, k, s, length=16, wmax=1.6):
    """a split along the grain with the old violet showing deep inside"""
    L = D.T.limbs[lid]
    lt, ln = _toward(L, k)
    for x, y, al, ac in _local(L, k, s, length, wmax + 3):
        if not (0 <= al <= length):
            continue
        t = al / length
        w = wmax * math.sin(math.pi * t) ** 0.7 + 0.35
        tw = ac * ln
        if abs(ac) <= w:
            col = 'spirit4' if (abs(ac) < w - 1.2 and 0.3 < t < 0.6) else ('spirit3' if abs(ac) < w - 0.6 else 'spirit1')
        elif abs(ac) <= w + 1.0:
            col = 'char0' if tw > 0 else 'ash6'
        else:
            continue
        D.px(x, y, col, lid, k)


LICHEN = {'moss': ('ashmoss2', 'ashmoss4', 'ashmoss5', 'ashmoss6'), 'pale': ('ash3', 'silroot3', 'silroot4', 'silroot5'),
          'gold': ('lamp1', 'lamp2', 'lamp3', 'lamp4')}


def lichen(D, lid, k, s, size=3.0, kind='moss', rng=None):
    """a leafy lichen rosette: a few overlapping lobes, each lit on its upper left"""
    rng = rng or random.Random(lid * 31 + k)
    L = D.T.limbs[lid]
    lt, ln = _toward(L, k)
    dk, md, lt_, hi = LICHEN[kind]
    lobes = [(rng.uniform(-size, size) * 0.55, rng.uniform(-size, size) * 0.45, rng.uniform(1.3, 2.2))
             for _ in range(max(3, int(size * 1.3)))]
    done = {}
    for x, y, al, ac in _local(L, k, s, size + 3, size + 3):
        best = None
        for (ca, cb, rr) in lobes:
            d = math.hypot(al - ca, ac - cb)
            if d <= rr:
                tw = ((al - ca) * lt + (ac - cb) * ln) / rr
                col = hi if tw > 0.5 else (lt_ if tw > -0.15 else md)
                best = col
        if best and D.px(x, y, best, lid, k):
            done[(x, y)] = best
    for (x, y) in list(done):
        for ex, ey in ((1, 0), (0, 1)):
            q = (x + ex, y + ey)
            if q not in done:
                D.px(q[0], q[1], dk, lid, k)


def moss_top(D, lid, u0, u1, rng, height=(1, 3)):
    """moss cushions along the upper side of a limb: little bumps, lit on their upper left"""
    L = D.T.limbs[lid]
    B = D.B
    k0, k1 = L.at_u(u0), L.at_u(u1)
    xs = sorted(set(int(L.pts[k][0]) for k in range(k0, k1 + 1)))
    if not xs:
        return
    x = xs[0]
    while x <= xs[-1]:
        w = rng.randint(4, 9)
        hb = rng.randint(*height)
        for dx in range(w):
            X = x + dx
            if not 0 <= X < B.w:
                continue
            col_ys = np.nonzero(B.ID[:, X] == lid)[0]
            if not len(col_ys):
                continue
            top = col_ys.min()
            k = L.at_u(B.U[top, X])
            hh = int(round(hb * math.sin(math.pi * (dx + 0.5) / w) + 0.4))
            for j in range(-1, hh + 1):
                Y = top - j
                if j == hh:
                    col = 'ashmoss5' if dx < w * 0.6 else 'ashmoss4'
                elif j >= hh - 1 and dx < w * 0.5:
                    col = 'ashmoss4'
                elif j <= -1:
                    col = 'ashmoss2'
                else:
                    col = 'ashmoss3'
                D.px(X, Y, col, lid, k, over=True)
        x += w + rng.choice((0, 0, 0, 2, 5, 9))


def glow_col(level, pulse):
    """the violet heartwood's breathing glow: rim (0) to core (1), brighter as the pulse rises"""
    i = int(round(np.clip(level * 4.0 + 0.2 + pulse * 1.1 * (0.4 + level), 0, 5)))
    return C(f'spirit{i}')


def glow_scar(D, lid, k, s, length=30, wmax=4.0):
    """the Heartscar: a long split down the trunk where the old violet still glows, breathing slowly,
    its light spilling a little onto the bark round it"""
    L = D.T.limbs[lid]
    lt, ln = _toward(L, k)
    for x, y, al, ac in _local(L, k, s, length * 0.6, wmax + 5):
        if not (-length / 2 <= al <= length / 2):
            continue
        t = (al + length / 2) / length
        w = wmax * math.sin(math.pi * t) ** 0.8 + 0.4 + 0.6 * math.sin(t * 17 + lid) * (t > 0.15) * (t < 0.85)
        e = abs(ac) / max(w, 0.5)
        tw = ac * ln
        if e <= 1.0:
            D.glowpx(x, y, float(np.clip(1.0 - e * 0.85 - abs(t - 0.5) * 0.5, 0.1, 1.0)), lid, k)
        elif abs(ac) <= w + 1.0:
            D.px(x, y, 'char0' if tw > 0 else 'ash6', lid, k)                    # the torn lips
        elif abs(ac) <= w + 3.0 and 0.08 < t < 0.92:
            D.glowpx(x, y, 0.0, lid, k)                                          # its light on the bark


# ---------------------------------------------------------------- leaves: hand-drawn stamps
# Tone letters are steps from the leaf's own base tone in its ramp: O -2 (the dark parting edge),
# D -1 (shaded half), M 0, L +1 (lit half, toward the upper left), H +2 (a catch of light), S stalk.
TONE = {'O': -2, 'D': -1, 'M': 0, 'L': 1, 'H': 2, 'S': -1}
# (art, base x, base y): the base is the cell that touches the stalk
LEAFLET_ART = {
    ('E', 's'): (['.LL.',
                  'MMML',
                  '.DD.'], 0, 1),
    ('E', 'l'): (['.LLH..',
                  'MMMMML',
                  '.DDDD.'], 0, 1),
    ('NE', 's'): (['.LH',
                   'LMD',
                   'MD.'], 0, 2),
    ('NE', 'l'): (['..LH',
                   '.LML',
                   'LMD.',
                   'MD..'], 0, 3),
    ('SE', 's'): (['ML.',
                   'DML',
                   '.DM'], 0, 0),
    ('SE', 'l'): (['ML..',
                   'DMLL',
                   '.DMM',
                   '..DM'], 0, 0),
    ('S', 's'): (['.M.',
                  'LMD',
                  'LMD',
                  '.D.'], 1, 0),
    ('S', 'l'): (['.M.',
                  'LMD',
                  'LMD',
                  'LMD',
                  '.MD',
                  '.D.'], 1, 0),
    ('N', 's'): (['.L.',
                  'LMD',
                  'LMD',
                  '.M.'], 1, 3),
    ('N', 'l'): (['.H.',
                  'LLD',
                  'LMD',
                  'LMD',
                  'LMD',
                  '.M.'], 1, 5),
}
# a bell ash leaf: round, hanging from its stalk like a bell
BELL_ART = [(['..S..',
              '.LLM.',
              'LHLMD',
              'LLMMD',
              '.MMD.',
              '..D..'], 2, 0),
            (['.S.',
              'LLM',
              'LMD',
              '.D.'], 1, 0)]
# the lantern ash's dead seed pods: papery lanterns, some with the last violet glowing inside
LANTERN_ART = [['...s...',
                '..oMo..',
                '.oLMHo.',
                'oLHMLLD',
                'oLGMGLD',
                'oLGGGLD',
                'oMLMLMD',
                '.oMMMD.',
                '..oDo..',
                '...t...'],
               ['..s..',
                '.oMo.',
                'oLHLD',
                'oGMGD',
                'oLGLD',
                'oMLMD',
                '.oDo.',
                '..t..'],
               ['.s.',
                'oHo',
                'MGD',
                'MGD',
                '.D.']]
LANTERN_COL = {'s': 'ash3', 'o': 'silroot1', 'M': 'silroot3', 'L': 'silroot4', 'H': 'silroot5', 'D': 'silroot2',
               't': 'silroot2'}
DIRS = [('E', 0.0), ('SE', math.pi / 4), ('S', math.pi / 2), ('SW', 3 * math.pi / 4), ('W', math.pi),
        ('NW', -3 * math.pi / 4), ('N', -math.pi / 2), ('NE', -math.pi / 4)]


def art_cells(art, bx=0, by=0, mirror=False, legend=None):
    """ASCII art -> [(dx, dy, value)] relative to its base cell; value is a tone step (int) or, with
    a legend, a colour name"""
    w = max(len(r) for r in art)
    out = []
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            if ch in '. ':
                continue
            xx = (w - 1 - x) if mirror else x
            bxx = (w - 1 - bx) if mirror else bx
            out.append((xx - bxx, y - by, legend[ch] if legend else TONE[ch]))
    return out


def leaflet_cells(ang, size):
    """the hand-drawn leaflet nearest in direction to `ang` (W, NW, SW are mirrors of E, NE, SE)"""
    name = min(DIRS, key=lambda d: abs(adiff(ang, d[1])))[0]
    mir = name in ('W', 'NW', 'SW')
    key = {'W': 'E', 'NW': 'NE', 'SW': 'SE'}.get(name, name)
    art, bx, by = LEAFLET_ART[(key, size)]
    return art_cells(art, bx, by, mir), name


def _dirvec(name):
    a = dict(DIRS)[name]
    return int(round(math.cos(a))), int(round(math.sin(a)))


class Leaf:
    """one hand-made leaf thing hung on a branch point: cells (dx, dy, value, bend weight, group)"""

    def __init__(self, limb, k, z, ramp='ashleaf', tone=3):
        self.limb, self.k, self.z, self.ramp, self.tone = limb, k, z, ramp, tone
        self.cells = []
        self.flip_cells = None
        self.flutter = None          # (cycles per loop, phase): flashes its pale underside
        self.swing = None            # (amp px, cycles per loop, phase): hanging things swing
        self.glow = None             # phase of a glowing pod


def compound(rng, ang, pairs, size, droop, flip=False):
    """an ash leaf: a drooping stalk with `pairs` pairs of hand-drawn leaflets and one at its tip"""
    pts = []
    a, x, y = ang, 0.0, 0.0
    n = 2 * pairs + 1
    for j in range(n + 1):
        pts.append((x, y, a))
        a += adiff(math.pi / 2, a) * droop
        x += math.cos(a) * 1.2
        y += math.sin(a) * 1.2
    cells = []
    seen = set()
    for j in range(1, n + 1):
        q = (int(math.floor(pts[j][0] + 0.5)), int(math.floor(pts[j][1] + 0.5)))
        if q not in seen:
            seen.add(q)
            cells.append((q[0], q[1], -1, 0.0, -1))
    lfs = []
    for p in range(pairs):
        j = min(n, 2 * p + 2)
        for sd in (-1, 1):
            lfs.append((pts[j][0], pts[j][1], pts[j][2] + sd * rng.uniform(0.8, 1.1) + (0.5 * sd if flip else 0),
                        's' if (p == 0 and pairs > 1) or size == 's' else 'l'))
    lfs.append((pts[-1][0], pts[-1][1], pts[-1][2], size))
    lfs.sort(key=lambda l_: -(l_[1] + math.sin(l_[2]) * 2))         # lower leaflets first: upper ones overlap
    for g, (px_, py_, la, sz) in enumerate(lfs):
        cl, name = leaflet_cells(la, sz)
        dx, dy = _dirvec(name)
        ox, oy = int(math.floor(px_ + 0.5)) + dx, int(math.floor(py_ + 0.5)) + dy
        for (cx, cy, v) in cl:
            cells.append((ox + cx, oy + cy, v + (1 if flip else 0), 0.0, g))
    return cells


def strand(rng, length, size='s'):
    """a veil ash strand: a hanging thread hung with small leaflets turned left and right"""
    cells = []
    x = 0.0
    side = rng.choice((-1, 1))
    g = 0
    for j in range(1, length + 1):
        t = j / length
        x += rng.choice((0, 0, 0, 0.5, -0.5)) * 0.4
        cells.append((int(round(x)), j, -1, t, -1))
        if j % 3 == 1 and j > 1:
            ang = math.pi / 2 - side * (0.9 if j < length - 3 else 0.5)
            cl, name = leaflet_cells(ang, 's' if (j % 9 != 4 or size == 's') else 'l')
            dx, dy = _dirvec(name)
            for (cx, cy, v) in cl:
                cells.append((int(round(x)) + dx + cx, j + dy + cy, v - (1 if t > 0.75 else 0), t, g))
            g += 1
            side = -side
    cl, name = leaflet_cells(math.pi / 2, 's')
    for (cx, cy, v) in cl:
        cells.append((int(round(x)) + cx, length + 1 + cy, v, 1.0, g))
    return cells


def hang_cells(art, legend, thread, bx=2):
    """something hanging on a thread `thread` px long: the thread bends, the thing swings"""
    cells = [(0, j, 'ash3', j / (thread + 4), -1) for j in range(1, thread + 1)]
    for (cx, cy, v) in art_cells(art, bx, 0, False, legend):
        cells.append((cx, thread + cy, v, 1.0, 0))
    return cells


def leafy_points(T, lid, start=0.35, every=(6.0, 9.5)):
    L = T.limbs[lid]
    pos = L.u[-1] * start
    out = []
    while pos <= L.u[-1]:
        out.append(L.at_u(pos))
        pos += T.rng.uniform(*every)
    return out


def place_leaves(T, rng, density=0.8, pairs=(1, 3), size='l', droop=(0.14, 0.3), tip=0.8, start=0.35):
    """ash leaves in opposite pairs along the leafy twigs (sparser toward the twig's base), one at the tip"""
    for lid, L in enumerate(T.limbs):
        if L.leafy <= 0 or L.bare:
            continue
        ks = leafy_points(T, lid, start, every=(6.0, 9.5))
        for i, k in enumerate(ks):
            tg = L.tangent(k)
            la = math.atan2(tg[1], tg[0])
            frac = L.u[k] / max(L.u[-1], 1)
            for sd in (-1, 1):
                if rng.random() > density * L.leafy * (0.45 + 0.6 * frac):
                    continue
                add_compound(T, rng, lid, k, la + sd * rng.uniform(0.7, 1.2), pairs, size, droop)
        if rng.random() < tip:
            k = len(L.pts) - 1
            tg = L.tangent(k)
            add_compound(T, rng, lid, k, math.atan2(tg[1], tg[0]) + rng.uniform(-0.3, 0.3), pairs, size, droop)


# Hand-designed leaf clumps: which leaflet (direction, size) sits where (its stalk end, from the twig
# point). Each clump is then shaded as one mass: its top edge lit, its underside dark.
CLUMPS = {
    'droop': [('W', 's', -3, -1), ('SW', 'l', -2, 0), ('E', 's', 3, -1), ('SE', 'l', 2, 0), ('S', 'l', 0, 1)],
    'tuft': [('W', 's', -2, 1), ('E', 's', 2, 1), ('S', 's', 0, 2), ('NW', 'l', -1, 0), ('NE', 'l', 1, 0),
             ('N', 'l', 0, -1)],
    'spray': [('S', 's', 0, 2), ('SE', 's', 4, 2), ('SE', 'l', 1, 1), ('E', 'l', 0, 0), ('NE', 's', 1, -2),
              ('E', 's', 4, -1)],
    'bunch': [('SW', 's', -3, 1), ('S', 's', 0, 4), ('SW', 's', 1, 4), ('S', 'l', -1, 0), ('S', 'l', 2, 1),
              ('SE', 'l', 3, -1)],
    'round': [('SW', 's', -2, 2), ('SE', 's', 2, 2), ('W', 'l', -1, 0), ('E', 'l', 1, 0), ('NW', 's', -2, -2),
              ('NE', 's', 2, -2), ('N', 's', 0, -3)],
    'pair': [('SW', 'l', -1, 0), ('SE', 'l', 1, 0), ('S', 's', 0, 2)],
}
_CLUMP_CACHE = {}


def clump_cells(name, mirror=False, small=False, flip=False):
    """one hand-designed clump as cells (dx, dy, tone, leaflet group): the leaflets drawn in order, then the
    mass shaded as a whole - lit along its top edge (most at the top left), dark along its underside"""
    key = (name, mirror, small, flip)
    if key in _CLUMP_CACHE:
        return _CLUMP_CACHE[key]
    grid = {}
    m = -1 if mirror else 1
    mirror_dir = {'E': 'W', 'W': 'E', 'NE': 'NW', 'NW': 'NE', 'SE': 'SW', 'SW': 'SE', 'N': 'N', 'S': 'S'}
    for g, (d, sz, dx, dy) in enumerate(CLUMPS[name]):
        d = mirror_dir[d] if mirror else d
        ang = dict(DIRS)[d]
        cl, nm = leaflet_cells(ang, 's' if small else sz)
        ux, uy = _dirvec(nm)
        for (cx, cy, v) in cl:
            grid[(dx * m + ux + cx, dy + uy + cy)] = (v, g)
    out = []
    for (x, y), (v, g) in grid.items():
        up, dn, dn2, lf = (x, y - 1) in grid, (x, y + 1) in grid, (x, y + 2) in grid, (x - 1, y) in grid
        if not up:
            v = max(v, 2 if not lf else 1)
        elif not dn:
            v = min(v, -2 if not dn2 else -1)
        elif not dn2 and v > 0:
            v = 0
        out.append((x, y, v + (1 if flip else 0), 0.0, g))
    out.sort(key=lambda c: (c[4], c[1]))
    _CLUMP_CACHE[key] = out
    return out


def pick_clump(ang, rng):
    """a clump that suits the way the twig points: hanging ones below, tufts above, sprays to the side"""
    dx, dy = math.cos(ang), math.sin(ang)
    if dy > 0.45:
        name = rng.choice(('droop', 'bunch', 'droop', 'pair'))
    elif dy < -0.6:
        name = rng.choice(('tuft', 'round', 'tuft'))
    else:
        name = rng.choice(('spray', 'round', 'droop', 'spray'))
    return name, dx < 0


def add_compound(T, rng, lid, k, ang, pairs, size, droop):
    """a hand-designed clump of ash leaflets on this twig point (sometimes just one stray leaflet)"""
    L = T.limbs[lid]
    z = L.z[k] + (rng.uniform(1, 4) if rng.random() > 0.3 else -rng.uniform(1, 4))
    lf = Leaf(lid, k, z, 'spirit' if rng.random() < T.p_violet else 'ashleaf')
    small = size == 's'
    if rng.random() < 0.12:                                       # a stray leaf breaking the silhouette
        cl, nm = leaflet_cells(ang + math.pi / 2 * 0.3, 'l' if not small else 's')
        ux, uy = _dirvec(nm)
        lf.cells = [(ux + cx, uy + cy, v, 0.0, 0) for (cx, cy, v) in cl]
    else:
        dr = rng.uniform(*droop) if isinstance(droop, tuple) else droop
        name, mir = pick_clump(ang + dr * 2 * (1 if math.cos(ang) > 0 else -1), rng)
        lf.cells = clump_cells(name, mir, small)
        if rng.random() < 0.16:
            lf.flutter = (rng.choice((2, 3, 4)), rng.uniform(0, 6.3))
            lf.flip_cells = clump_cells(name, mir, small, flip=True)
    T.leaves.append(lf)
    return lf


def _old_compound(T, rng, lid, k, ang, pairs, size, droop):
    L = T.limbs[lid]
    z = L.z[k] + (rng.uniform(1, 4) if rng.random() > 0.3 else -rng.uniform(1, 4))
    lf = Leaf(lid, k, z, 'spirit' if rng.random() < T.p_violet else 'ashleaf')
    npairs = rng.randint(*pairs)
    sd = rng.random()
    dr = rng.uniform(*droop)
    lf.cells = compound(random.Random(sd), ang, npairs, size, dr)
    if rng.random() < 0.16:
        lf.flutter = (rng.choice((2, 3, 4)), rng.uniform(0, 6.3))
        lf.flip_cells = compound(random.Random(sd), ang, npairs, size, dr, flip=True)
    T.leaves.append(lf)
    return lf


def hang_dry(T, rng, n):
    """dry leaves hanging by a thread from the twigs, swinging"""
    cands = [(lid, L) for lid, L in enumerate(T.limbs) if L.r[-1] < 1.2 and L.level >= 1]
    for _ in range(n):
        if not cands:
            return
        lid, L = rng.choice(cands)
        k = rng.randrange(len(L.pts) // 2, len(L.pts))
        lf = Leaf(lid, k, L.z[k] + 2, 'ashsoil', 4)
        art = rng.choice(DRY)
        lf.cells = hang_cells(art, {'a': 'ashsoil5', 'b': 'ashsoil4', 'A': 'ashsoil3', 'B': 'ashsoil2'},
                              rng.randint(2, 5), 1)
        lf.swing = (1.3, 2, rng.uniform(0, 6.3))
        T.leaves.append(lf)


DRY = [['.a.',
        'abA',
        'abA',
        '.bB',
        '..B'],
       ['.a..',
        'aab.',
        '.abB',
        '..bB',
        '...B'],
       ['a.',
        'ab',
        'bA',
        'bB',
        '.B']]


def crown_tones(T):
    """each leaf's base tone from where it sits in the crown: lighter to the upper left and in front,
    darker behind and underneath; some neighbours a step apart, as whole leaves, never per pixel"""
    lv = [l_ for l_ in T.leaves if isinstance(l_.tone, int) and l_.ramp in ('ashleaf', 'spirit')]
    if not lv:
        return
    P = np.array([T.limbs[l_.limb].pts[l_.k] for l_ in lv])
    c = (P.min(0) + P.max(0)) / 2
    half = np.maximum((P.max(0) - P.min(0)) / 2, 1)
    zs = np.array([l_.z for l_ in lv])
    zr = max(np.abs(zs).max(), 1)
    rng = random.Random(T.seed + 99)
    for l_, p, z in zip(lv, P, zs):
        g = (p - c) / half
        li = 0.55 - 0.3 * g[0] - 0.4 * g[1] + 0.25 * z / zr
        tone = 3 + int(np.clip(li, 0, 1) * 1.6 + 0.5)
        if rng.random() < 0.2:
            tone += rng.choice((-1, 1))
        if l_.ramp == 'spirit':
            tone = 2 + int(li > 0.45)
        l_.tone = int(np.clip(tone, 2, 4 if l_.ramp == 'ashleaf' else 3))


def draw_leaves(a, B, T, offs, f):
    t = 2 * math.pi * (f or 0) / F_TREE
    for lf in sorted(T.leaves, key=lambda l_: l_.z):
        ox, oy = T.limbs[lf.limb].pts[lf.k] + offs[lf.limb][lf.k]
        cells = lf.cells
        shift = 0
        if lf.flutter and f is not None:
            v = math.sin(t * lf.flutter[0] + lf.flutter[1])
            if v > 0.5 and lf.flip_cells:
                cells = lf.flip_cells
            shift = 1 if v > 0.15 else 0
        sw = 0.0
        if lf.swing and f is not None:
            sw = lf.swing[0] * math.sin(t * lf.swing[1] + lf.swing[2])
        glow = None
        if lf.glow is not None:
            glow = 0.5 + 0.5 * math.sin(t + lf.glow) if f is not None else 0.5
        ramp = pixel.RAMPS[lf.ramp]
        hi = len(ramp) - 1
        groups = {}
        for (dx, dy, v, w, g) in cells:
            X = int(ox + dx + round(sw * w) + (shift if g >= 0 else 0))
            Y = int(oy + dy)
            if not (0 <= X < B.w and 0 <= Y < B.h) or lf.z < B.Z[Y, X]:
                continue
            if isinstance(v, str):
                col = C(v) if v != 'G' else C(f'spirit{int(round(2 + 2.6 * glow))}')
            else:
                col = ramp[min(hi, max(0, lf.tone + v))]
            a[Y, X, :3] = col
            a[Y, X, 3] = 255
            B.Z[Y, X] = lf.z
            B.ID[Y, X] = -2
            groups.setdefault(g, []).append((X, Y))
        # where a leaflet lies over something already drawn, a dark edge on its lower right parts them
        for g, own in groups.items():
            if g < 0:
                continue
            mine = set(own)
            for (X, Y) in own:
                for (ex, ey) in ((1, 0), (0, 1)):
                    q = (X + ex, Y + ey)
                    if q in mine or not (0 <= q[0] < B.w and 0 <= q[1] < B.h):
                        continue
                    if a[q[1], q[0], 3] and B.Z[q[1], q[0]] < lf.z:
                        a[q[1], q[0], :3] = AP.darker(tuple(int(v) for v in a[Y, X, :3]), 2)
                        B.Z[q[1], q[0]] = lf.z - 0.01


def _leaves_hook(self):
    crown_tones(self)


AshTree._leaves = _leaves_hook


def far_swap(a):
    """the far trees: one flat, pale value range out of the mist ramp"""
    out = a.copy()
    lut = {}
    for i in range(9):
        lut[C(f'ash{i}')] = C(('mist0', 'mist0', 'mist1', 'mist1', 'mist2', 'mist2', 'mist3', 'mist3', 'mist4')[i])
    for i in range(3):
        lut[C(f'char{i}')] = C('mist0')
    for i in range(7):
        lut[C(f'ashleaf{i}')] = C(('ashleaf3', 'ashleaf3', 'ashleaf4', 'ashleaf4', 'ashleaf5', 'ashleaf5', 'mist5')[i])
    for i in range(6):
        lut[C(f'spirit{i}')] = C(('ashleaf3', 'ashleaf3', 'ashleaf4', 'spirit3', 'spirit4', 'spirit4')[i])
    for i in range(7):
        lut[C(f'ashmoss{i}')] = C(('mist1', 'mist1', 'mist1', 'mist2', 'mist2', 'mist3', 'mist3')[i])
    for i in range(7):
        lut[C(f'ashsoil{i}')] = C(('mist0', 'mist0', 'mist1', 'mist1', 'mist2', 'mist2', 'mist3')[i])
    for i in range(6):
        lut[C(f'silroot{i}')] = C(('mist1', 'mist2', 'mist3', 'mist4', 'mist5', 'mist5')[i])
    key = (a[..., 0].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 2]
    for src, dst in lut.items():
        k = (src[0] << 16) | (src[1] << 8) | src[2]
        m = (key == k) & (a[..., 3] > 0)
        out[m, :3] = dst
    return out


# ---------------------------------------------------------------- the trees themselves
def _style(base=None, **kw):
    st = dict(base or ASH_STYLE)
    st.update(kw)
    return st


TWIG = _style(p_child=0.5, spacing=(13, 22), max_level=3, child_len=(0.4, 0.65), spread=(0.55, 0.9), kink=0.16,
              trop=0.1, seg=(5, 9))


def heartscar_ash(k=0.95, far=False):
    """Heartscar Ash, the giant. A flared trunk on finger roots, three great limbs twisting up and out, a
    sparse ashen crown. Down its trunk runs the Heartscar: a split where the violet heartwood still glows,
    breathing. The tribe has sawn off one limb (a stub with a violet heart), another snapped in splinters;
    a hollow, an axe notch, peeling strips, lichen and moss."""
    T = AshTree('heartscar_ash', 360, 384 + (24 if far else 0), (178, 377), seed=11, amp=2.6 if not far else 1.0,
                p_bare=0.3, violet=0.04, k=k, far=far, off=(0, 24) if far else (0, 0))
    T.species = 'Heartscar Ash'
    rng = T.rng
    G = 377
    trunk = T.hand([(178, 386, 27), (177, 372, 24), (175, 352, 21.5), (172, 326, 20), (176, 298, 19),
                    (184, 270, 18), (186, 242, 17.5), (182, 214, 16.5), (178, 196, 15.5)], z=0, ground=G, gnarl=0.05)
    # finger roots: out over the soil, then down into it
    for ctrl, z in (([(164, 350, 12.5), (150, 358, 10.5), (138, 366, 9), (130, 376, 7), (126, 386, 5)], 3),
                    ([(192, 348, 12.5), (206, 356, 10.5), (218, 364, 8.5), (226, 374, 6.5), (230, 386, 4.5)], 3),
                    ([(170, 362, 9), (164, 372, 7.5), (160, 384, 5.5)], 12),
                    ([(186, 362, 8.5), (196, 372, 7), (202, 384, 5)], -4),
                    ([(160, 338, 8), (142, 344, 6.5), (126, 352, 5.2), (114, 364, 4), (108, 380, 3)], -9),
                    ([(196, 338, 7.5), (214, 344, 6), (230, 352, 4.6), (240, 364, 3.6), (246, 380, 2.6)], -10)):
        T.hand(ctrl, trunk, z=z, ground=G, gnarl=0.06)
    L1 = T.hand([(172, 212, 12), (150, 192, 10.5), (126, 180, 9), (102, 164, 7.6), (80, 144, 6.2), (62, 120, 4.8),
                 (48, 96, 3.6), (40, 74, 2.6), (36, 56, 1.8)], trunk, z=4, gnarl=0.06)
    L2 = T.hand([(180, 198, 12.5), (174, 164, 11), (178, 128, 9.6), (171, 92, 8.2), (165, 56, 6.6), (168, 26, 5.0),
                 (172, 4, 3.6)], trunk, z=-2, gnarl=0.06)
    L3 = T.hand([(186, 206, 12), (208, 184, 10.5), (232, 170, 9), (258, 152, 7.5), (281, 128, 6), (298, 102, 4.6),
                 (309, 76, 3.4), (316, 54, 2.4), (318, 38, 1.6)], trunk, z=5, gnarl=0.06)
    T.hand([(190, 262, 11.5), (197, 259, 9.4), (201, 258, 8.6)], trunk, z=9, end='cut', violet=True)
    T.hand([(167, 238, 9.5), (153, 232, 8.0), (142, 229, 7.2)], trunk, z=6, end='broken', violet=True)
    L6 = T.hand([(176, 124, 7), (196, 104, 6), (220, 88, 5), (242, 66, 4), (256, 44, 3), (262, 26, 2)], L2, z=2,
                gnarl=0.05)
    L7 = T.hand([(172, 92, 6), (150, 72, 5), (136, 50, 4), (128, 28, 3), (126, 10, 2)], L2, z=-6, dim=1)
    L8 = T.hand([(240, 166, 5.4), (262, 173, 4.4), (286, 173, 3.4), (306, 165, 2.4), (318, 153, 1.5)], L3, z=6,
                bare=True, end='bud')
    L9 = T.hand([(110, 170, 5.2), (102, 142, 4.4), (98, 114, 3.4), (97, 88, 2.4), (99, 68, 1.6)], L1, z=-3)
    L10 = T.hand([(136, 178, 4.6), (118, 184, 3.6), (98, 184, 2.8), (80, 178, 2.0), (68, 170, 1.4)], L1, z=8,
                 leafy=1.0)
    L11 = T.hand([(271, 138, 4.0), (288, 140, 3.0), (304, 130, 2.2), (314, 118, 1.4)], L3, z=-4, dim=1, leafy=1.0)
    for lid, ev in ((L1, (16, 24)), (L2, (15, 22)), (L3, (16, 24)), (L6, (12, 18)), (L7, (12, 18)),
                    (L8, (11, 16)), (L9, (11, 16)), (L10, (11, 16)), (L11, (10, 14))):
        T.twigs(lid, rng, TWIG, every=ev, start=0.32, leafy=1.0, p=0.8 if not far else 0.6)
    for lid in (L1, L2, L3, L6, L7, L9):
        T.limbs[lid].leafy = 0.6
    place_leaves(T, rng, density=0.55 if not far else 0.4, pairs=(1, 3) if not far else (1, 1),
                 size='l' if not far else 's')
    if not far:
        hang_dry(T, rng, 8)
    T.finalize()
    drng = random.Random(5)
    tr = T.limbs[trunk]

    def deco(D):
        if far:
            glow_scar(D, trunk, tr.at_f(0.45), 0.05, 54 * T.k, 4.2 * T.k)
            return
        glow_scar(D, trunk, tr.at_u(112), 0.05, 54, 4.2)
        hollow(D, trunk, tr.at_u(42), -0.3, A=10, Bw=6)
        scar(D, trunk, tr.at_u(72), 0.45, A=7.5, Bw=6.5, violet=False)
        knot(D, trunk, tr.at_u(160), -0.45, 3.2, 2.2)
        knot(D, trunk, tr.at_u(96), 0.6, 2.6, 1.8)
        knot(D, L1, T.limbs[L1].at_u(40), 0.1, 2.2, 1.6)
        knot(D, L3, T.limbs[L3].at_u(64), -0.2, 2.2, 1.6)
        notch(D, trunk, tr.at_u(20), 0.45, 6, 5)
        crack(D, L2, T.limbs[L2].at_u(34), 0.1, 14, 1.0)
        for (uu, ss, ln, vi) in ((64, -0.66, 18, False), (150, -0.62, 14, True), (182, -0.5, 12, False)):
            peel(D, trunk, tr.at_u(uu), ss, ln, 2.6, vi)
        peel(D, L1, T.limbs[L1].at_u(24), -0.4, 10, 2.0)
        done = 0
        while done < 11:
            lid = drng.choice([trunk] * 4 + [L1, L2, L3, L6])
            L = T.limbs[lid]
            k = drng.randrange(len(L.pts) // 6, len(L.pts) * 4 // 5)
            if L.r[k] < 3.5:
                continue
            lichen(D, lid, k, drng.uniform(-0.7, 0.8), drng.uniform(2.2, 3.8), drng.choice(('moss', 'pale', 'pale')),
                   drng)
            done += 1
        moss_top(D, L1, 8, 84, drng, (2, 4))
        moss_top(D, L3, 8, 74, drng, (2, 3))
        for lid in (1, 2, 5):
            moss_top(D, lid, 2, 26, drng, (1, 3))
    T.decos.append(deco)
    return T


# ---------------------------------------------------------------- shape helpers for the species
def curl(x, y, ang, length, turn, r0, r1, n=12, ease=2.0):
    """control points (x, y, r) of a limb that bends harder and harder toward its tip (turn: total
    radians, + clockwise on screen): the wrungbark's curling limbs, a fern's crozier"""
    pts = [(x, y, r0)]
    seg = length / n
    w = np.array([(i / n) ** ease for i in range(1, n + 1)])
    w = w / w.sum() * turn
    for i in range(1, n + 1):
        ang += w[i - 1]
        x, y = x + math.cos(ang) * seg, y + math.sin(ang) * seg
        pts.append((x, y, r0 + (r1 - r0) * (i / n) ** 0.8))
    return pts


def fist(T, lid, rng, whips=(6, 9), wlen=(18, 44), leafy=0.8, cut=0.25):
    """a pollard fist: the knotted knuckles where the tribe has cut the shoots again and again, and a
    sheaf of straight new whips springing up out of it"""
    L = T.limbs[lid]
    k = len(L.pts) - 1
    p = L.pts[k]
    r = L.r[k]
    tg = L.tangent(k)
    knobs = []
    for j in range(rng.randint(4, 6)):
        a = math.atan2(tg[1], tg[0]) + rng.uniform(-1.8, 1.8)
        d = r * rng.uniform(0.3, 0.8)
        c = p + np.array([math.cos(a), math.sin(a)]) * d
        rr = r * rng.uniform(0.7, 1.0)
        e = c + np.array([math.cos(a), math.sin(a)]) * rr * 0.7
        kl = Limb(np.array([c, e]), [rr, rr * 0.9], L.z[k] + rng.uniform(-2, 3), lid, k, L.level + 1)
        knobs.append(T.add(kl))
    out = []
    for j in range(rng.randint(*whips)):
        a = -math.pi / 2 + rng.uniform(-0.75, 0.75)
        kb = rng.choice(knobs)
        KL = T.limbs[kb]
        ln = rng.uniform(*wlen) * T.k
        x0, y0 = KL.pts[-1] + np.array([math.cos(a), math.sin(a)]) * KL.r[-1] * 0.5
        bend = rng.uniform(-0.25, 0.25)
        ctrl = [(x0, y0), (x0 + math.cos(a) * ln * 0.5, y0 + math.sin(a) * ln * 0.5)]
        a2 = a + bend
        ctrl.append((ctrl[1][0] + math.cos(a2) * ln * 0.5, ctrl[1][1] + math.sin(a2) * ln * 0.5))
        pts = path(ctrl)
        n = len(pts)
        rr = np.linspace(max(1.1, 1.4 * T.k), 0.55, n)
        W = Limb(pts, rr, KL.z[-1] + rng.uniform(-3, 3), kb, len(KL.pts) - 1, L.level + 2)
        if rng.random() < cut:
            W.end = 'cut'
            W.pts = W.pts[:max(3, n // 3)]
            W.r = np.linspace(rr[0], rr[0] * 0.9, len(W.pts))
            W.z = W.z[:len(W.pts)]
            W.u = W.u[:len(W.pts)]
        else:
            W.leafy = leafy
            W.end = 'bud' if rng.random() < 0.4 else None
        out.append(T.add(W))
    return knobs, out


def lanterns(T, rng, lids, every=(6, 11), thread=(3, 13), glow=0.45, small=False):
    """the lantern ash's seed pods hanging on threads under its limbs; some still hold a violet glow"""
    for lid in lids:
        L = T.limbs[lid]
        pos = L.u[-1] * rng.uniform(0.2, 0.35)
        while pos < L.u[-1] * 0.97:
            k = L.at_u(pos)
            for _ in range(rng.choice((1, 1, 2))):
                art = LANTERN_ART[2] if small else LANTERN_ART[rng.choice((0, 0, 1))]
                g = rng.random() < glow
                leg = dict(LANTERN_COL, G='G' if g else 'silroot3')
                lf = Leaf(lid, k, L.z[k] + rng.uniform(1, 3), 'silroot', 3)
                th = int(rng.randint(*thread) * max(T.k, 0.5))
                lf.cells = hang_cells(art, leg, th, bx=len(art[0]) // 2)
                lf.swing = (0.9 + th * 0.12, rng.choice((1, 2)), rng.uniform(0, 6.3))
                lf.glow = rng.uniform(0, 6.3) if g else None
                lf.tone = None
                T.leaves.append(lf)
            pos += rng.uniform(*every) * max(T.k, 0.6)


def bells(T, rng, lids, every=(3.5, 6.5), start=0.3, small=False):
    """the bell ash's round leaves, hanging from short stalks under its drooping twigs"""
    for lid in lids:
        L = T.limbs[lid]
        pos = L.u[-1] * start
        while pos <= L.u[-1]:
            k = L.at_u(pos)
            art, bx, by = BELL_ART[1] if (small or rng.random() < 0.35) else BELL_ART[0]
            lf = Leaf(lid, k, L.z[k] + rng.uniform(-2, 3), 'spirit' if rng.random() < T.p_violet else 'ashleaf')
            stalk = rng.randint(0, 2)
            lf.cells = [(0, j, -1, 0.3, -1) for j in range(1, stalk + 1)]
            lf.cells += [(cx + rng.choice((0, 0, 1, -1)) * 0, cy + stalk + 1, v, 1.0, 0)
                         for (cx, cy, v) in art_cells(art, bx, by, rng.random() < 0.5)]
            lf.swing = (0.8, rng.choice((2, 3)), rng.uniform(0, 6.3)) if rng.random() < 0.4 else None
            T.leaves.append(lf)
            pos += rng.uniform(*every) * max(T.k, 0.7)


def strands(T, rng, lids, ground, every=(2.5, 4.5), reach=(0.45, 0.95), start=0.35):
    """the veil ash's curtains: long strands of small leaves hanging from its arching limbs"""
    g = (ground + T.off[1]) * T.k
    for lid in lids:
        L = T.limbs[lid]
        pos = L.u[-1] * start
        while pos <= L.u[-1]:
            k = L.at_u(pos)
            y = L.pts[k][1]
            ln = int(max(4, (g - 8 * T.k - y) * rng.uniform(*reach)))
            lf = Leaf(lid, k, L.z[k] + rng.uniform(-3, 3), 'spirit' if rng.random() < T.p_violet * 0.6 else 'ashleaf')
            lf.cells = strand(rng, ln, 's' if T.k < 0.8 else 'l')
            lf.swing = (1.0 + ln * 0.035, 1, rng.uniform(-0.6, 0.6))
            T.leaves.append(lf)
            pos += rng.uniform(*every) * max(T.k, 0.7)


def inner_hollow(D, lid, side, f0, f1):
    """the inside of a split hollow trunk, seen through the split: dark old wood with a pale torn lip"""
    L = D.T.limbs[lid]
    B = D.B
    u0, u1 = L.u[-1] * f0, L.u[-1] * f1
    m = (B.ID == lid) & (B.U >= u0) & (B.U <= u1)
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        sv = B.S[y, x] * side
        t = (B.U[y, x] - u0) / max(u1 - u0, 1)
        edge = 0.62 - 0.25 * math.sin(math.pi * t)
        if sv > edge + 0.16:
            col = 'char0' if sv > edge + 0.45 else ('char1' if (int(B.U[y, x]) // 3) % 2 else 'char2')
        elif sv > edge:
            col = 'ash5'
        else:
            continue
        D.px(x, y, col, lid)


def _lichens(D, T, rng, lids, n, size=(2.2, 3.6), kinds=('moss', 'pale', 'pale')):
    done, tries = 0, 0
    while done < n and tries < n * 20:
        tries += 1
        lid = rng.choice(lids)
        L = T.limbs[lid]
        k = rng.randrange(len(L.pts) // 6, max(len(L.pts) // 6 + 1, len(L.pts) * 4 // 5))
        if L.r[k] < 3.2 * max(T.k, 0.7):
            continue
        lichen(D, lid, k, rng.uniform(-0.7, 0.8), rng.uniform(*size) * max(T.k, 0.6), rng.choice(kinds), rng)
        done += 1


def wrungbark_ash(k=1.0, far=False):
    """Wrungbark Ash: a leaning trunk twisted like wrung cloth, its grain spiralling round it, and limbs
    that curl into tight spirals at their tips, as if the spirits wrung the life out of it as they left."""
    T = AshTree('wrungbark_ash', 250, 252, (100, 236), seed=21, off=(14, 10), amp=2.2 if not far else 1.1, k=k, far=far,
                p_bare=0.3, violet=0.05)
    T.species = 'Wrungbark Ash'
    rng = T.rng
    G = 236
    tw = 0.62
    trunk = T.hand([(100, 244, 18), (101, 230, 15), (106, 208, 13), (116, 182, 12), (124, 156, 11),
                    (124, 130, 10), (116, 106, 9), (108, 86, 8.2), (106, 68, 7.2)], z=0, ground=G, gnarl=0.13,
                   twist=tw)
    for ctrl, z in (([(92, 228, 8.5), (80, 233, 6), (70, 238, 4)], 2), ([(110, 228, 8.5), (122, 233, 6), (132, 238, 4)], 2),
                    ([(100, 232, 6), (96, 238, 4.5), (93, 242, 3)], 9)):
        T.hand(ctrl, trunk, z=z, ground=G, gnarl=0.08, twist=tw)
    top = T.hand(curl(106, 70, -math.pi / 2 - 0.25, 92, 6.2, 7.0, 2.0, n=18, ease=1.7), trunk, z=1, gnarl=0.05,
                 twist=tw * 0.8, wob=False)
    left = T.hand(curl(118, 152, -2.55, 112, -6.6, 6.6, 1.9, n=20, ease=1.7), trunk, z=4, gnarl=0.05, twist=-tw * 0.8, wob=False)
    right = T.hand(curl(123, 128, -0.6, 100, 6.4, 6.0, 1.8, n=18, ease=1.7), trunk, z=-3, gnarl=0.05, twist=tw * 0.8, wob=False)
    small = T.hand(curl(110, 100, -2.3, 56, -5.8, 4.4, 1.3, n=14, ease=1.6), trunk, z=-6, dim=1, twist=-tw * 0.6, wob=False)
    low = T.hand(curl(104, 196, -0.3, 44, 5.4, 4.8, 1.3, n=12, ease=1.6), trunk, z=6, twist=tw * 0.6, wob=False)
    for lid in (top, left, right, small, low):
        T.twigs(lid, rng, TWIG, every=(16, 24), start=0.2, stop=0.55, leafy=1.0, p=0.8)
        T.limbs[lid].leafy = 0.32
    place_leaves(T, rng, density=0.6, pairs=(1, 2), size='s' if far else 'l')
    if not far:
        hang_dry(T, rng, 4)
    T.finalize()
    drng = random.Random(22)
    tr = T.limbs[trunk]

    def deco(D):
        if far:
            knot(D, trunk, tr.at_f(0.4), 0.2, 2.2 * k, 1.6 * k)
            return
        knot(D, trunk, tr.at_f(0.3), -0.3, 3.0, 2.0)
        knot(D, trunk, tr.at_f(0.62), 0.35, 2.6, 1.8)
        scar(D, trunk, tr.at_f(0.46), -0.35, 5.0, 4.4, violet=True, stain=7)
        crack(D, left, T.limbs[left].at_f(0.12), 0.1, 12, 1.0)
        _lichens(D, T, drng, [trunk, trunk, left, right, top], 7, kinds=('pale', 'pale', 'moss'))
        for lid in (1, 2, 3):
            moss_top(D, lid, 0, 18, drng, (1, 3))
    T.decos.append(deco)
    return T


def lantern_ash(k=1.0, far=False):
    """Lantern Ash: a forked trunk with level tiers of limbs, nearly bare, hung with its dead seed pods -
    papery lanterns on threads that sway in the wind; in some of them the last violet still glows."""
    T = AshTree('lantern_ash', 204, 232, (100, 224), seed=31, amp=2.0 if not far else 1.0, k=k, far=far,
                p_bare=0.45, violet=0.04)
    T.species = 'Lantern Ash'
    rng = T.rng
    G = 224
    trunk = T.hand([(100, 232, 15), (99, 216, 12.5), (98, 192, 11), (100, 168, 10.2), (102, 152, 9.6)], z=0,
                   ground=G, gnarl=0.05)
    for ctrl, z in (([(92, 216, 8), (80, 221, 5.6), (70, 226, 3.6)], 2), ([(108, 216, 8), (120, 221, 5.6), (130, 226, 3.6)], 2),
                    ([(100, 220, 6), (97, 226, 4.2), (95, 230, 3)], 8)):
        T.hand(ctrl, trunk, z=z, ground=G, gnarl=0.06)
    lead_l = T.hand([(98, 158, 8.6), (88, 132, 7.6), (80, 106, 6.6), (76, 80, 5.6), (74, 54, 4.4), (76, 32, 3.0),
                     (78, 16, 1.8)], trunk, z=-1, gnarl=0.05, end='bud')
    lead_r = T.hand([(104, 156, 8.4), (116, 130, 7.4), (124, 102, 6.4), (128, 74, 5.2), (130, 48, 4.0), (128, 28, 2.6),
                     (126, 16, 1.6)], trunk, z=2, gnarl=0.05, end='bud')
    tiers = []
    for ctrl, par, z in (([(86, 126, 4.8), (68, 128, 3.9), (50, 126, 3.1), (34, 120, 2.3), (24, 111, 1.5)], lead_l, 3),
                         ([(78, 92, 3.9), (62, 94, 3.1), (48, 90, 2.4), (38, 83, 1.6)], lead_l, -2),
                         ([(75, 62, 3.0), (62, 60, 2.4), (52, 54, 1.6)], lead_l, 1),
                         ([(118, 122, 4.8), (138, 126, 3.9), (156, 124, 3.1), (172, 118, 2.3), (182, 109, 1.5)], lead_r, 4),
                         ([(126, 88, 3.9), (142, 90, 3.1), (156, 86, 2.4), (166, 80, 1.6)], lead_r, -3),
                         ([(129, 58, 3.0), (142, 56, 2.4), (150, 50, 1.6)], lead_r, 2)):
        tiers.append(T.hand(ctrl, par, z=z, gnarl=0.05, end='bud'))
    for lid in tiers + [lead_l, lead_r]:
        T.twigs(lid, rng, _style(TWIG, target=-math.pi / 2, trop=0.16), every=(13, 20), start=0.3, leafy=1.0,
                p=0.6)
    for L in T.limbs:
        if L.level >= 1 and rng.random() < 0.5:
            L.leafy = 0.0
    place_leaves(T, rng, density=0.45, pairs=(1, 2), size='s' if far else 'l', tip=0.5)
    lanterns(T, rng, tiers, every=(10, 16) if not far else (10, 16), thread=(4, 16), small=far)
    T.finalize()
    drng = random.Random(32)
    tr = T.limbs[trunk]

    def deco(D):
        if far:
            return
        hollow(D, trunk, tr.at_f(0.3), 0.25, 6.5, 4.2)
        knot(D, lead_l, T.limbs[lead_l].at_f(0.25), 0.2, 2.4, 1.7)
        knot(D, lead_r, T.limbs[lead_r].at_f(0.4), -0.2, 2.2, 1.6)
        notch(D, trunk, tr.at_f(0.12), -0.4, 5, 4)
        scar(D, trunk, tr.at_f(0.55), -0.4, 5.0, 4.4, violet=True, stain=6)
        peel(D, trunk, tr.at_f(0.75), 0.5, 10, 2.2, True)
        _lichens(D, T, drng, [trunk, trunk, lead_l, lead_r], 6)
        for lid in (1, 2, 3):
            moss_top(D, lid, 0, 16, drng, (1, 3))
        moss_top(D, tiers[0], 4, 30, drng, (1, 3))
        moss_top(D, tiers[3], 4, 30, drng, (1, 3))
    T.decos.append(deco)
    return T


def bell_ash(k=1.0, far=False):
    """Bell Ash: the trunk split and hollowed long ago and grew on as two halves, so it stands on an arch
    you could walk through; above, its limbs arch out and down into a bell, hung with round bell leaves."""
    T = AshTree('bell_ash', 204, 218, (101, 210), seed=41, amp=1.9 if not far else 1.0, k=k, far=far,
                p_bare=0.2, violet=0.05)
    T.species = 'Bell Ash'
    rng = T.rng
    G = 210
    hl = T.hand([(70, 220, 12.5), (72, 202, 11), (78, 178, 10), (86, 152, 9.5), (94, 130, 9), (99, 116, 9)], z=-1,
                ground=G, gnarl=0.08)
    hr = T.hand([(134, 220, 12.5), (132, 202, 11), (126, 178, 10), (116, 152, 9.5), (107, 130, 9), (102, 116, 9)], z=1,
                ground=G, gnarl=0.08)
    up = T.hand([(100, 124, 13), (100, 104, 12), (100, 86, 10.5)], hl, z=2, gnarl=0.05)
    for ctrl, par, z in (([(64, 206, 7), (52, 210, 5), (44, 214, 3.4)], hl, 2), ([(140, 206, 7), (152, 210, 5), (160, 214, 3.4)], hr, 2),
                         ([(76, 210, 5), (82, 216, 3.4)], hl, 8), ([(128, 210, 5), (122, 216, 3.4)], hr, 8)):
        T.hand(ctrl, par, z=z, ground=G, gnarl=0.06)
    arcs = []
    for ctrl, z, dim in (([(100, 88, 9), (86, 68, 7.5), (70, 56, 6), (52, 52, 4.8), (36, 58, 3.6), (26, 72, 2.6),
                           (22, 90, 1.8), (22, 104, 1.2)], 3, 0),
                         ([(100, 88, 9), (114, 68, 7.5), (130, 56, 6), (148, 52, 4.8), (164, 58, 3.6), (174, 72, 2.6),
                           (178, 90, 1.8), (178, 104, 1.2)], 2, 0),
                         ([(100, 88, 8), (98, 62, 6.5), (100, 42, 5), (102, 26, 3.6), (100, 14, 2.4)], -3, 1),
                         ([(99, 64, 5), (84, 44, 4), (66, 36, 3), (50, 38, 2.2), (42, 48, 1.6), (38, 62, 1.2)], -4, 1),
                         ([(101, 62, 5), (116, 42, 4), (134, 34, 3), (150, 37, 2.2), (158, 46, 1.6), (162, 60, 1.2)], -5, 1),
                         ([(92, 78, 5), (72, 80, 4), (56, 88, 3), (48, 102, 2), (46, 114, 1.4)], 6, 0),
                         ([(108, 78, 5), (128, 80, 4), (144, 88, 3), (152, 102, 2), (154, 114, 1.4)], 6, 0)):
        arcs.append(T.hand(ctrl, up, z=z, dim=dim, gnarl=0.05))
    down = _style(TWIG, target=math.pi / 2, trop=0.14, spread=(0.5, 0.9))
    for lid in arcs:
        T.twigs(lid, rng, down, every=(12, 18), start=0.3, leafy=1.0, p=0.65, down=True)
    bells(T, rng, [l_ for l_ in range(len(T.limbs)) if T.limbs[l_].level >= 1 and T.limbs[l_].r[0] < 3.5]
          + arcs, every=(4, 7), small=far)
    T.finalize()
    drng = random.Random(42)

    def deco(D):
        inner_hollow(D, hl, 1, 0.02, 0.72)
        inner_hollow(D, hr, -1, 0.02, 0.72)
        if far:
            return
        knot(D, up, T.limbs[up].at_f(0.5), 0.0, 2.8, 2.0)
        scar(D, hl, T.limbs[hl].at_f(0.45), -0.45, 4.5, 4.0, violet=False, stain=6)
        peel(D, hr, T.limbs[hr].at_f(0.3), 0.5, 12, 2.2)
        crack(D, up, T.limbs[up].at_f(0.1), 0.1, 14, 1.2)
        _lichens(D, T, drng, [hl, hr, up], 7)
        for lid in range(3, 7):
            moss_top(D, lid, 0, 14, drng, (1, 3))
    T.decos.append(deco)
    return T


def veil_ash(k=1.0, far=False):
    """Veil Ash: a short stout trunk whose limbs rise, arch over and come down, hung with long curtains of
    small ashen leaves almost to the ground; the curtains sway and part in the wind."""
    T = AshTree('veil_ash', 230, 222, (112, 214), seed=51, amp=1.8 if not far else 0.9, k=k, far=far,
                p_bare=0.2, violet=0.03)
    T.species = 'Veil Ash'
    rng = T.rng
    G = 214
    trunk = T.hand([(112, 224, 16), (111, 208, 13.5), (108, 186, 12), (110, 162, 11), (114, 142, 10.5), (112, 126, 10)],
                   z=0, ground=G, gnarl=0.08)
    for ctrl, z in (([(103, 206, 8.5), (90, 211, 6), (80, 216, 4)], 2), ([(121, 206, 8.5), (134, 211, 6), (144, 216, 4)], 2),
                    ([(110, 210, 6), (106, 216, 4.2), (104, 220, 3)], 9)):
        T.hand(ctrl, trunk, z=z, ground=G, gnarl=0.06)
    arcs = []
    for ctrl, z, dim in (([(110, 130, 8), (92, 108, 6.8), (72, 94, 5.6), (50, 90, 4.4), (32, 96, 3.2), (20, 110, 2.2),
                           (14, 126, 1.4)], 3, 0),
                         ([(114, 130, 8), (132, 108, 6.8), (152, 94, 5.6), (174, 90, 4.4), (194, 96, 3.2), (206, 110, 2.2),
                           (212, 126, 1.4)], 2, 0),
                         ([(112, 126, 7.5), (110, 98, 6.2), (104, 74, 5), (90, 58, 3.8), (72, 54, 2.8), (58, 60, 2.0),
                           (50, 72, 1.4)], -2, 0),
                         ([(113, 122, 7), (122, 94, 5.8), (130, 72, 4.6), (146, 60, 3.4), (162, 60, 2.4), (172, 68, 1.6),
                           (176, 80, 1.2)], -3, 0),
                         ([(112, 112, 5), (116, 82, 4), (112, 58, 3.2), (104, 44, 2.4), (92, 40, 1.8), (84, 46, 1.2)], -7, 1)):
        arcs.append(T.hand(ctrl, trunk, z=z, dim=dim, gnarl=0.06))
    down = _style(TWIG, target=math.pi / 2, trop=0.18, spread=(0.4, 0.8))
    for lid in arcs:
        T.twigs(lid, rng, down, every=(14, 22), start=0.35, leafy=0.0, p=0.5, down=True)
    hang = [l_ for l_ in range(len(T.limbs)) if T.limbs[l_].level >= 1] + arcs
    strands(T, rng, hang, G, every=(5.0, 8.5) if not far else (6, 9), reach=(0.3, 0.92))
    T.finalize()
    drng = random.Random(52)
    tr = T.limbs[trunk]

    def deco(D):
        if far:
            return
        hollow(D, trunk, tr.at_f(0.38), 0.3, 6.5, 4.0)
        knot(D, trunk, tr.at_f(0.7), -0.4, 2.8, 2.0)
        scar(D, trunk, tr.at_f(0.18), -0.45, 4.6, 4.0, violet=True, stain=5)
        peel(D, trunk, tr.at_f(0.55), -0.65, 12, 2.2)
        _lichens(D, T, drng, [trunk, trunk, arcs[0], arcs[1]], 7)
        for lid in (1, 2, 3):
            moss_top(D, lid, 0, 18, drng, (1, 3))
        moss_top(D, arcs[0], 6, 40, drng, (1, 3))
    T.decos.append(deco)
    return T


def fistcrown_ash(k=1.0, far=False):
    """Fistcrown Ash: an old pollard. Its top snapped off long ago (a jagged crown of splinters round a
    violet heart); the tribe cuts its limbs back every few years, so each ends in a knotted fist, and
    from every fist springs a sheaf of straight young whips."""
    T = AshTree('fistcrown_ash', 192, 204, (95, 196), seed=61, amp=1.8 if not far else 0.9, k=k, far=far,
                p_bare=0.15, violet=0.06)
    T.species = 'Fistcrown Ash'
    rng = T.rng
    G = 196
    trunk = T.hand([(95, 206, 20), (94, 190, 16.5), (92, 168, 15.5), (95, 142, 15), (97, 118, 14.5), (95, 98, 14),
                    (94, 86, 13.5)], z=0, ground=G, gnarl=0.1, end='broken', violet=True)
    for ctrl, z in (([(84, 186, 10), (70, 191, 7), (58, 196, 4.6), (50, 200, 3)], 3),
                    ([(106, 186, 10), (120, 191, 7), (132, 196, 4.6), (140, 200, 3)], 3),
                    ([(94, 190, 7), (90, 197, 5), (88, 202, 3.4)], 10), ([(100, 190, 7), (110, 197, 5), (116, 202, 3.4)], -5)):
        T.hand(ctrl, trunk, z=z, ground=G, gnarl=0.08)
    arms = []
    for ctrl, z in (([(86, 124, 9), (72, 114, 7.8), (60, 104, 7.4)], 4),
                    ([(104, 116, 8.5), (118, 104, 7.4), (130, 96, 7.2)], 3),
                    ([(89, 96, 7.5), (80, 80, 6.6), (74, 68, 6.4)], -3),
                    ([(101, 94, 7), (110, 78, 6.2), (115, 66, 6.0)], -2),
                    ([(104, 152, 6.4), (114, 148, 5.6), (119, 146, 5.4)], 6)):
        arms.append(T.hand(ctrl, trunk, z=z, gnarl=0.08))
    for i, a_ in enumerate(arms):
        fist(T, a_, rng, whips=(6, 10) if i < 4 else (2, 3), wlen=(18, 50) if i < 4 else (10, 18), leafy=0.9)
    place_leaves(T, rng, density=0.42, pairs=(1, 1), size='s', droop=(0.05, 0.16), tip=0.9, start=0.6)
    T.finalize()
    drng = random.Random(62)
    tr = T.limbs[trunk]

    def deco(D):
        if far:
            knot(D, trunk, tr.at_f(0.4), 0.1, 3 * k, 2 * k)
            return
        hollow(D, trunk, tr.at_f(0.22), 0.2, 9, 5.5)
        notch(D, trunk, tr.at_f(0.1), -0.5, 6, 5)
        knot(D, trunk, tr.at_f(0.55), -0.45, 3.0, 2.2)
        knot(D, trunk, tr.at_f(0.68), 0.5, 2.6, 1.8)
        glow_scar(D, trunk, tr.at_f(0.8), -0.1, 18, 2.4)
        peel(D, trunk, tr.at_f(0.45), -0.68, 16, 2.6)
        _lichens(D, T, drng, [trunk, trunk, trunk] + arms[:4], 10)
        for lid in range(1, 5):
            moss_top(D, lid, 0, 20, drng, (1, 3))
        for a_ in arms[:2]:
            moss_top(D, a_, 0, 30, drng, (2, 3))
    T.decos.append(deco)
    return T


def stiltroot_ash(k=1.0, far=False):
    """Stiltroot Ash: the trunk starts a long stride above the soil, held up on a ring of arching stilt
    roots; tall, slender and leaning, with a small upturned crown like a candelabrum."""
    T = AshTree('stiltroot_ash', 192, 258, (95, 250), seed=71, amp=2.2 if not far else 1.1, k=k, far=far,
                p_bare=0.25, violet=0.05)
    T.species = 'Stiltroot Ash'
    rng = T.rng
    G = 250
    trunk = T.hand([(95, 202, 11.5), (96, 182, 10), (99, 152, 9), (101, 122, 8.2), (100, 94, 7.4), (97, 70, 6.4),
                    (95, 50, 5.2), (96, 34, 4), (97, 22, 2.6)], z=0, gnarl=0.06, end='bud')
    stilts = []
    for ctrl, z, dim in (([(90, 198, 7), (74, 210, 5.6), (60, 230, 4.8), (53, 254, 4.2)], 3, 0),
                         ([(100, 198, 7), (116, 210, 5.6), (130, 230, 4.8), (137, 254, 4.2)], 3, 0),
                         ([(94, 202, 6), (89, 224, 5), (85, 254, 4.4)], 7, 0),
                         ([(97, 202, 5.5), (106, 224, 4.6), (112, 254, 4.0)], -6, 1),
                         ([(91, 199, 5.5), (70, 213, 4.4), (44, 233, 3.8), (33, 254, 3.4)], -4, 1),
                         ([(99, 199, 5.5), (124, 212, 4.4), (150, 232, 3.8), (160, 254, 3.4)], -3, 1)):
        stilts.append(T.hand(ctrl, trunk, z=z, ground=G, dim=dim, gnarl=0.07))
    crown = []
    for ctrl, z in (([(99, 120, 5), (80, 112, 4.2), (66, 100, 3.4), (60, 82, 2.6), (60, 64, 1.8)], 3),
                    ([(101, 108, 4.6), (120, 100, 3.8), (132, 86, 3.0), (136, 68, 2.2), (136, 52, 1.5)], 2),
                    ([(98, 80, 4.0), (82, 70, 3.2), (74, 54, 2.4), (72, 38, 1.6)], -3),
                    ([(99, 70, 3.6), (114, 58, 2.8), (120, 42, 2.0), (122, 28, 1.4)], -2)):
        crown.append(T.hand(ctrl, trunk, z=z, gnarl=0.05, end='bud'))
    up = _style(TWIG, trop=0.2)
    for lid in crown + [trunk]:
        T.twigs(lid, rng, up, every=(11, 17), start=0.35 if lid != trunk else 0.62, leafy=1.0, p=0.8)
        T.limbs[lid].leafy = 0.5
    place_leaves(T, rng, density=0.45, pairs=(1, 3), size='s' if far else 'l', droop=(0.04, 0.14))
    if not far:
        hang_dry(T, rng, 4)
    T.finalize()
    drng = random.Random(72)
    tr = T.limbs[trunk]

    def deco(D):
        if far:
            return
        knot(D, trunk, tr.at_f(0.2), 0.3, 2.6, 1.8)
        knot(D, trunk, tr.at_f(0.45), -0.3, 2.2, 1.6)
        scar(D, trunk, tr.at_f(0.08), -0.2, 4.2, 4.0, violet=True, stain=4)
        _lichens(D, T, drng, stilts[:3] + [trunk], 6, size=(1.8, 2.8))
        for lid in stilts[:3]:
            moss_top(D, lid, 0, 40, drng, (1, 2))
    T.decos.append(deco)
    return T


# ---------------------------------------------------------------- the far trees: same species, small and pale
FAR = [('far_wrungbark_ash', wrungbark_ash, 0.5), ('far_lantern_ash', lantern_ash, 0.52),
       ('far_veil_ash', veil_ash, 0.55), ('far_fistcrown_ash', fistcrown_ash, 0.56),
       ('far_stiltroot_ash', stiltroot_ash, 0.55), ('far_bell_ash', bell_ash, 0.46),
       ('far_heartscar_ash', heartscar_ash, 0.36)]


def far_tree(name, maker, k):
    T = maker(k=k, far=True) if maker is not heartscar_ash else heartscar_ash(k=k, far=True)
    T.name = name
    T.species = T.species + ' (far)'
    return T


# ================================================================ stumps, logs, the root arch (single frames)
def face(D, lid, c, rx, ry, rings=2.0, heart=None, checks=3, chops=False, rng=None, clear_above=True):
    """A sawn or chopped end of ashwood seen from a little above: the bark lip, pale wood with growth
    rings, radial checks, a violet heart where the spirit once lived; chops = axe marks across it."""
    rng = rng or random.Random(lid)
    B = D.B
    cx, cy = c
    if clear_above:                                 # the tube's round cap above the face goes
        for y in range(int(cy - rx - 3), int(cy) + 1):
            for x in range(int(cx - rx - 3), int(cx + rx + 4)):
                if 0 <= x < D.T.w and 0 <= y < D.T.h and B.ID[y, x] == lid:
                    if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 > 1.0:
                        D.a[y, x] = 0
                        B.ID[y, x] = -1
    rays = [rng.uniform(0, 6.3) for _ in range(checks)]
    for y in range(int(cy - ry - 2), int(cy + ry + 3)):
        for x in range(int(cx - rx - 2), int(cx + rx + 3)):
            u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            e = math.sqrt(u * u + v * v)
            if e > 1.0:
                continue
            tw = -0.62 * u - 0.78 * v
            th = math.atan2(v, u)
            if e > 1.0 - 1.6 / ry:
                col = 'ash5' if tw > 0.3 else ('ash3' if tw > -0.4 else 'ash2')          # bark lip
            elif e > 1.0 - 2.6 / ry:
                col = 'ash2' if tw < 0 else 'ash4'                                      # the cambium line
            elif heart and e < heart:
                col = 'spirit3' if e < heart * 0.45 else ('spirit2' if e < heart * 0.8 else 'spirit1')
            else:
                ring = (e * rx / rings) % 1.0
                col = 'ash4' if ring < 0.28 else ('ash6' if tw > 0.35 else ('ash5' if tw > -0.35 else 'ash4'))
                if ring < 0.28 and tw < -0.35:
                    col = 'ash3'
                if chops and ((x * 2 + y * 3 + 7) % 9) in (0, 1) and e < 0.9:
                    col = 'ash6' if (x * 2 + y * 3) % 9 == 0 else 'ash3'
                if e > 0.2 and any(abs(adiff(th, r_)) < 0.55 / (e * rx + 1) for r_ in rays):
                    col = 'char1' if e < 0.85 else 'ash2'
            D.px(x, y, col, lid, over=True)


def splinters(D, lid, c, rx, ry, rng, n=7, hmax=9, side=-1):
    """the torn hinge on the back rim of an axe-felled stump: pale splinters standing up"""
    cx, cy = c
    for j in range(n):
        t = (j + 0.5) / n
        x0 = cx - rx * 0.8 + t * rx * 1.6
        y0 = cy - ry * math.sqrt(max(0.0, 1 - ((x0 - cx) / rx) ** 2)) * 0.6
        hh = rng.uniform(0.35, 1.0) * hmax * math.sin(math.pi * t) ** 0.5
        wd = rng.uniform(1.0, 2.2)
        for dy in range(int(hh) + 1):
            half = wd * (1 - dy / max(hh, 1)) * 0.5
            for dx in np.arange(-half, half + 0.01, 0.5):
                x, y = int(x0 + dx + dy * rng.uniform(-0.1, 0.1)), int(y0 - dy)
                col = 'ash6' if dx < 0 and dy > 1 else ('ash5' if dx < 0.5 else 'ash3')
                D.px(x, y, col, lid, over=True)


def shelf(D, lid, x, y, w, h, kind='tinder'):
    """a shelf fungus: a half-moon bracket, lit along its top, its pored underside dark, a pale rim"""
    cols = {'tinder': ('ashsoil1', 'ashsoil3', 'ashsoil4', 'ashsoil5', 'ashsoil6'),
            'ghost': ('silroot0', 'silroot2', 'silroot3', 'silroot4', 'silroot5'),
            'violet': ('spirit0', 'spirit1', 'spirit2', 'spirit3', 'spirit4')}[kind]
    dk, md, bd, lt, hi = cols
    for yy in range(int(y - h - 1), int(y + 2)):
        for xx in range(int(x - w / 2 - 1), int(x + w / 2 + 2)):
            u, v = (xx + 0.5 - x) / (w / 2), (yy + 0.5 - y) / h
            if v > 0.35 or u * u + v * v > 1.0:
                continue
            if v > 0.0:
                col = dk if v > 0.18 else md                                   # the underside
            elif u * u + v * v > 0.72:
                col = hi if (u < 0.2) else lt                                  # the growing rim
            else:
                band = int((math.sqrt(u * u + v * v)) * 4)                     # growth zones
                col = (bd, lt, bd, md)[band % 4] if u < 0.5 else (md, bd, md, dk)[band % 4]
            D.px(xx, yy, col, lid, over=True)


def stump(kind):
    """Three ashwood stumps the tribe left: 'sawn' (flat, ringed, a faint violet heart, a coppice shoot),
    'axe' (chopped, axe marks, a torn hinge of splinters, chips round it), 'hollow' (old, rotted out,
    jagged rim, moss and ashcaps, the violet glimmering deep inside)."""
    w, h, G = 96, 84, 78
    T = AshTree('stump_' + kind, w, h, (48, G), seed={'sawn': 81, 'axe': 82, 'hollow': 83}[kind], amp=0)
    T.species = {'sawn': 'Sawn Ashwood Stump', 'axe': 'Axe-felled Ashwood Stump', 'hollow': 'Hollow Ashwood Stump'}[kind]
    rng = T.rng
    r, top = {'sawn': (17, 46), 'axe': (15, 40), 'hollow': (19, 36)}[kind]
    body = T.hand([(48, G + 4, r + 3), (48, G - 6, r + 0.5), (48, top + 6, r), (48, top, r)], z=0, ground=G,
                  gnarl=0.04)
    for ctrl, z in (([(38, G - 6, 8), (26, G - 2, 6), (16, G + 2, 3.6)], 3), ([(58, G - 6, 8), (70, G - 2, 6), (80, G + 2, 3.6)], 3),
                    ([(46, G - 2, 7), (42, G + 2, 5), (40, G + 5, 3.4)], 12), ([(52, G - 4, 6), (60, G + 2, 4)], -5)):
        T.hand(ctrl, body, z=z, ground=G, gnarl=0.06)
    shoot = None
    if kind == 'sawn':
        shoot = T.hand([(62, top + 10, 1.6), (66, top - 6, 1.1), (67, top - 24, 0.7)], body, z=6, leafy=1.0, end='bud')
        T.hand([(64, top - 2, 0.9), (72, top - 10, 0.7), (76, top - 16, 0.6)], shoot, z=7, leafy=1.0)
        place_leaves(T, rng, density=0.9, pairs=(1, 2), size='l', start=0.4)
    T.finalize()
    drng = random.Random(T.seed)
    ry = r * 0.42
    ox, oy = T.off

    def deco(D):
        bl = T.limbs[body]
        if kind == 'sawn':
            face(D, body, (48 + ox, top + oy), r, ry, 1.9, heart=0.2, checks=3, rng=drng)
            knot(D, body, bl.at_f(0.55), -0.4, 2.4, 1.8)
            _lichens(D, T, drng, [body], 3)
        elif kind == 'axe':
            face(D, body, (48 + ox, top + 1 + oy), r, ry, 2.2, heart=None, checks=2, chops=True, rng=drng)
            splinters(D, body, (48 + ox, top + 1 + oy), r, ry, drng, n=8, hmax=10)
            notch(D, body, bl.at_f(0.75), -0.2, 4, 5)
            for _ in range(7):                                          # chips on the soil
                cx = drng.choice((drng.uniform(6, 26), drng.uniform(70, 92))) + T.off[0]
                cy = G + drng.uniform(-1, 3) + T.off[1]
                for dx, dy, col in ((0, 0, 'ash5'), (1, 0, 'ash6'), (2, 0, 'ash4'), (1, 1, 'ash3')):
                    if drng.random() < 0.85:
                        D.px(cx + dx, cy + dy, col, body, 0, over=True)
            _lichens(D, T, drng, [body], 2, kinds=('pale',))
        else:
            # the rotted rim: jagged, the inside a dark hollow with the violet deep in it
            tp, cx_ = top + oy, 48 + ox
            for y in range(int(tp - r), int(tp + ry + 2)):
                for x in range(int(cx_ - r - 3), int(cx_ + r + 4)):
                    u, v = (x + 0.5 - cx_) / r, (y + 0.5 - tp) / ry
                    e = math.sqrt(u * u + v * v)
                    if y < tp and D.B.ID[y, x] == body:
                        jag = 3 + 4 * abs(math.sin(x * 1.7)) + 3 * abs(math.sin(x * 0.53 + 1))
                        if tp - y > jag * math.sqrt(max(0, 1 - u * u)) or e > 1.05:
                            D.a[y, x] = 0
                            D.B.ID[y, x] = -1
                            continue
                    if e <= 0.8 and y >= tp - 2:
                        col = 'char0' if e > 0.22 else ('spirit3' if (x + y) % 3 else 'spirit2')
                        if e > 0.62 and v > 0:
                            col = 'ash2'
                        if 0.3 < e < 0.45 and u > 0.1:
                            col = 'spirit1'
                        D.px(x, y, col, body, over=True)
                    elif e <= 1.0 and y >= tp - 2:
                        D.px(x, y, 'ash6' if (-0.62 * u - 0.78 * v) > 0 else 'ash4', body, over=True)
            hollow(D, body, bl.at_f(0.35), 0.45, 5, 3.4)
            moss_top(D, body, 0, 40, drng, (2, 4))
            for lid in range(1, 4):
                moss_top(D, lid, 0, 20, drng, (2, 3))
            _lichens(D, T, drng, [body], 3)
            for (xx, yy, kk) in ((26, G - 8, 0), (31, G - 4, 1), (66, G - 14, 1)):
                stamp_fungus(D, body, xx + ox, yy + oy, ASHCAP[kk])
    T.decos.append(deco)
    return T


def fallen_log(kind):
    """Two fallen ash logs. 'shelf': sawn at one end (rings, a violet heart), broken at the other, moss
    along its back, tiers of tinder-shelf fungus. 'hollow': hollow end you could crawl into, ghost-shelf
    fungi, a stub of a branch, lichen."""
    w, h, G = 150, 56, 50
    T = AshTree('log_' + kind, w, h, (75, G), seed={'shelf': 91, 'hollow': 92}[kind], amp=0)
    T.species = {'shelf': 'Fallen Ashwood Log', 'hollow': 'Hollow Ashwood Log'}[kind]
    rng = T.rng
    r = 11 if kind == 'shelf' else 13
    cy = G - r + 3
    body = T.hand([(136, cy + 1, r * 0.95), (110, cy - 1, r), (74, cy, r * 1.02), (40, cy + 1, r), (16, cy, r)], z=0,
                  ground=G, gnarl=0.05, end='cut', violet=(kind == 'shelf'))
    T.limbs[body].z = np.full(len(T.limbs[body].pts), 0.0)
    tail = T.hand([(135, cy + 1, r * 0.95), (138, cy + 1, r * 0.95)], body, z=-1, ground=G, end='broken')
    stubb = T.hand([(96, cy - r * 0.6, 3.5), (100, cy - r - 8, 2.6), (102, cy - r - 12, 2.3)], body, z=4, end='cut')
    T.finalize()
    drng = random.Random(T.seed)
    ox, oy = T.off

    def deco(D):
        bl = T.limbs[body]
        moss_top(D, body, 10, 110, drng, (2, 4))
        _lichens(D, T, drng, [body], 5)
        knot(D, body, bl.at_f(0.3), 0.2, 2.2, 3.0)
        if kind == 'shelf':
            for (x, y, ww, hh) in ((50, cy + 2, 17, 5), (60, cy + 7, 13, 4), (44, cy + 8, 11, 4), (104, cy + 3, 15, 5),
                                   (111, cy + 8, 10, 4)):
                shelf(D, body, x + ox, y + oy, ww, hh, 'tinder')
            peel(D, body, bl.at_f(0.55), 0.3, 18, 2.4)
        else:
            for (x, y, ww, hh) in ((70, cy + 4, 16, 5), (77, cy + 9, 12, 4), (122, cy + 2, 11, 4)):
                shelf(D, body, x + ox, y + oy, ww, hh, 'ghost')
            shelf(D, body, 40 + ox, cy + 5 + oy, 7, 3, 'violet')
            # the hollow end: dark inside, a lit lower lip, the violet deep in it
            ex, ey = bl.pts[-1]
            for y in range(int(ey - r - 1), int(ey + r + 2)):
                for x in range(int(ex - 2), int(ex + r)):
                    u, v = (x + 0.5 - ex - 0.6) / (r * 0.7), (y + 0.5 - ey) / r
                    e = math.sqrt(u * u + v * v)
                    if e < 0.7:
                        col = 'char0' if e > 0.18 else 'spirit2'
                        if v > 0.35 and e > 0.45:
                            col = 'ash3'
                        D.px(x, y, col, body, over=True)
    T.decos.append(deco)
    return T


def root_arch():
    """Ashroot Arch: an old root heaved up out of the soil into an arch, a smaller root across it,
    rootlets hanging in the gap, moss and lichen along its back."""
    w, h, G = 150, 74, 68
    T = AshTree('ashroot_arch', w, h, (75, G), seed=95, amp=0)
    T.species = 'Ashroot Arch'
    rng = T.rng
    main = T.hand([(14, G + 6, 8.5), (24, G - 14, 8), (44, G - 36, 7.2), (70, G - 44, 6.8), (96, G - 38, 6.4),
                   (116, G - 18, 6.6), (130, G + 6, 7.2)], z=0, ground=G, gnarl=0.1)
    T.hand([(36, G + 6, 4.5), (46, G - 12, 4.0), (64, G - 22, 3.6), (84, G - 18, 3.2), (98, G - 4, 3.0),
            (104, G + 6, 3.2)], main, z=5, ground=G, gnarl=0.1)
    T.hand([(118, G - 4, 4), (136, G - 2, 3), (146, G + 4, 2.2)], main, z=-3, ground=G)
    for (x0, y0, ln) in ((58, G - 38, 14), (74, G - 40, 22), (88, G - 36, 11), (66, G - 39, 8)):
        T.hand([(x0, y0, 1.2), (x0 + 1, y0 + ln * 0.5, 0.9), (x0 - 1, y0 + ln, 0.6)], main, z=-2)
    T.finalize()
    drng = random.Random(96)

    def deco(D):
        moss_top(D, main, 20, 120, drng, (2, 4))
        moss_top(D, 1, 10, 60, drng, (1, 3))
        _lichens(D, T, drng, [main], 6, size=(1.8, 3.0))
        knot(D, main, T.limbs[main].at_f(0.55), 0.1, 2.4, 1.8)
        peel(D, main, T.limbs[main].at_f(0.25), -0.3, 10, 2.0)
    T.decos.append(deco)
    return T


# ================================================================ undergrowth: hand-authored plants
# Every tuft, fern, bramble and flower below is written out by hand: blades and stems as stroke
# lists (root first, in px: x right, y up is negative), heads, bells, berries and caps as pixel
# templates. The engine only renders them: each stroke is a tapering tube, shaded in three or four
# clean tones (lit on the side toward the upper left, dark at the root, its tip catching the light),
# a front blade parted from the ones behind by a dark edge; wind bends each stroke more toward its tip.
def _rgb_key(c):
    return (int(c[0]) << 16) | (int(c[1]) << 8) | int(c[2])


def swap(a, mapping):
    """recolour ramp to ramp, e.g. {'ash': 'silroot'} with index offsets {'ash': ('silroot', -2)}"""
    out = a.copy()
    key = (a[..., 0].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 2]
    for src, (dst, off) in mapping.items():
        for i, c in enumerate(pixel.RAMPS[src]):
            m = (key == _rgb_key(c)) & (a[..., 3] > 0)
            out[m, :3] = rc(dst, i + off)
    return out


class Stroke:
    """one hand-placed blade, stem or cane: control points (root first), root and tip half-widths,
    a palette of five names (deep, dark, body, lit, hi), depth, how much the wind takes it"""

    def __init__(self, ctrl, w0=1.0, w1=0.5, pal=None, z=0.0, sway=1.0, hi=True, tipcol=True):
        self.ctrl = [tuple(p) for p in ctrl]
        self.w0, self.w1 = w0, w1
        self.pal = pal
        self.z = z
        self.sway = sway
        self.hi = hi
        self.tipcol = tipcol


_MIRROR = [False]


class Plant:
    """A hand-authored plant: strokes, plus stamps hung on stroke points; frames() draws it in the wind."""

    def __init__(self, name, species, kind='plants', w=64, h=64, root=None, amp=1.6, frames=F_PLANT, seed=0):
        self.name, self.species, self.kind = name, species, kind
        self.w, self.h = w, h
        self.root = root or (w // 2, h - 3)
        self.amp = amp
        self.nf = frames
        self.strokes = []
        self.stamps = []         # (stroke index, fraction along, dx, dy, cells, z, swing)
        self.extra = []          # callables (a, Z, f) for anything else
        self.phase = random.Random(seed).uniform(0, 6.3)
        self.seed = seed
        self.ground = -1
        self.zstroke = {}

    def stroke(self, ctrl, *a, **kw):
        if _MIRROR[0]:
            ctrl = [(-x, y) for (x, y) in ctrl]
        s = Stroke([(self.root[0] + x, self.root[1] + y) for (x, y) in ctrl], *a, **kw)
        self.strokes.append(s)
        return len(self.strokes) - 1

    def stamp(self, si, frac, cells, dx=0, dy=0, z=None, swing=0.0):
        self.stamps.append((si, frac, dx, dy, cells, z, swing))

    def bent(self, s, f):
        """the stroke's control points on frame f: bent more toward the tip"""
        if f is None or not self.amp:
            return np.array(s.ctrl, float)
        t = 2 * math.pi * f / self.nf + self.phase
        P = np.array(s.ctrl, float)
        hgt = np.maximum(0, self.root[1] - P[:, 1]) + np.hypot(P[:, 0] - P[0, 0], 0) * 0.5
        k = (hgt / max(self.h * 0.8, 1)) ** 1.5
        dx = self.amp * s.sway * k * (math.sin(t) + 0.25 * math.sin(2 * t + 1.3 + s.z))
        dy = 0.25 * self.amp * s.sway * k * (1 - math.cos(t)) * 0.5
        P[:, 0] += np.round(dx)
        P[:, 1] += np.round(dy)
        return P

    def frame(self, f):
        B = Buf(self.w, self.h)
        tips = []
        for i, s in enumerate(self.strokes):
            P = self.bent(s, f)
            pts = path([tuple(p) for p in P], 0.5) if len(P) > 1 else P
            n = len(pts)
            tt = np.linspace(0, 1, n)
            r = s.w1 + (s.w0 - s.w1) * (1 - tt) ** 1.1
            u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
            B.tube(pts, r, u, np.full(n, s.z), i, self.ground)
            tips.append((pts, u))
        a = shade_strokes(B, self.strokes, tips)
        for (si, frac, dx, dy, cells, z, swing) in self.stamps:
            pts, u = tips[si]
            q = pts[int(np.clip(np.searchsorted(u, u[-1] * frac), 0, len(pts) - 1))]
            sw = 0
            if swing and f is not None:
                sw = int(round(swing * math.sin(2 * math.pi * f / self.nf + self.phase + 0.8)))
            zz = self.strokes[si].z + 0.5 if z is None else z
            put_cells(a, B, int(math.floor(q[0])) + dx + sw, int(math.floor(q[1])) + dy, cells, zz)
        for fn in self.extra:
            fn(a, B, f)
        return finish(a)

    def frames(self):
        return [self.frame(f) for f in range(self.nf)] if self.amp else [self.frame(None)]

    def bare(self):
        """the rest pose, no outline: what gets baked into a literal pixel grid"""
        fin = globals()['finish']
        try:
            globals()['finish'] = lambda a, **kw: a
            return self.frame(None)
        finally:
            globals()['finish'] = fin


def shade_strokes(B, strokes, tips):
    a = np.zeros((B.h, B.w, 4), np.uint8)
    m = B.ID >= 0
    if not m.any():
        return a
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        i = B.ID[y, x]
        s = strokes[i]
        S, U, R = B.S[y, x], B.U[y, x], B.R[y, x]
        Ltot = tips[i][1][-1]
        t = U / max(Ltot, 1)
        nx, ny = -B.TY[y, x], B.TX[y, x]
        nl = nx * LIGHT[0] + ny * LIGHT[1]
        lit = S * nl + math.sqrt(max(0, 1 - S * S)) * LIGHT[2]
        if R < 0.8:                                              # one pixel wide: lit if it faces the light
            lit = 0.5 + 0.6 * abs(nl) * (1 if nl < 0 else -0.6)
        k = 3 if lit > 0.62 else (2 if lit > 0.12 else 1)
        if t < 0.16:
            k -= 1
        elif t > 0.82 and s.tipcol:
            k += 1
        if s.hi and k >= 3 and 0.3 < t < 0.75 and lit > 0.78:
            k = 4
        a[y, x, :3] = C(s.pal[int(np.clip(k, 0, 4))])
        a[y, x, 3] = 255
    # a front stroke over one behind it: a dark edge on its lower right parts them
    for y, x in zip(ys, xs):
        i = B.ID[y, x]
        for ex, ey in ((1, 0), (0, 1)):
            X, Y = x + ex, y + ey
            if 0 <= X < B.w and 0 <= Y < B.h:
                j = B.ID[Y, X]
                if j >= 0 and j != i and strokes[j].z < strokes[i].z - 0.4:
                    a[Y, X, :3] = C(strokes[j].pal[0])
    return a


def put_cells(a, B, x0, y0, cells, z):
    """stamp cells (dx, dy, colour name) at (x0, y0) where nothing nearer is drawn"""
    for (dx, dy, col) in cells:
        X, Y = x0 + dx, y0 + dy
        if 0 <= X < B.w and 0 <= Y < B.h and z >= B.Z[Y, X]:
            a[Y, X, :3] = C(col)
            a[Y, X, 3] = 255
            B.Z[Y, X] = z
            B.ID[Y, X] = -3


def tpl(art, legend, bx=None, by=None, mirror=False):
    """an ASCII template -> cells (dx, dy, colour) relative to (bx, by) (default: bottom middle)"""
    w = max(len(r) for r in art)
    h = len(art)
    bx = w // 2 if bx is None else bx
    by = h - 1 if by is None else by
    out = []
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            if ch in '. ':
                continue
            xx = (w - 1 - x) if mirror else x
            bxx = (w - 1 - bx) if mirror else bx
            out.append((xx - bxx, y - by, legend[ch]))
    return out


def leaf_tpl(ang, size, ramp, base):
    """one of the hand-drawn leaflets (LEAFLET_ART) as colour cells, on a ramp at a base tone"""
    cl, name = leaflet_cells(ang, size)
    dx, dy = _dirvec(name)
    if ramp == 'ashmoss':
        base += 1                                        # the grey-mauve leaves sit a step lighter than stems
    return [(cx + dx, cy + dy, f'{ramp}{int(np.clip(base + v, 0, len(pixel.RAMPS[ramp]) - 1))}') for (cx, cy, v) in cl]


# palettes (deep, dark, body, lit, hi)
SAGE = ('ashmoss2', 'ashmoss3', 'ashmoss4', 'ashmoss5', 'ashmoss6')
SAGE_BACK = ('ashmoss1', 'ashmoss2', 'ashmoss3', 'ashmoss4', 'ashmoss5')
SAGE_PALE = ('ashmoss3', 'ashmoss4', 'ashmoss5', 'ashmoss6', 'ashmoss6')
WISP = ('ashmoss2', 'ashmoss4', 'ashmoss5', 'ashmoss6', 'ashmoss6')
WISP_BACK = ('ashmoss1', 'ashmoss3', 'ashmoss4', 'ashmoss5', 'ashmoss6')
ASHGRASS = ('ashleaf1', 'ashleaf2', 'ashleaf3', 'ashleaf4', 'ashleaf5')
STEM = ('ashmoss1', 'ashmoss2', 'ashmoss3', 'ashmoss4', 'ashmoss5')
PALE_STEM = ('silroot0', 'silroot1', 'silroot2', 'silroot3', 'silroot4')
CANE = ('ashsoil0', 'ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4')


# ---------------------------------------------------------------- shared by the drafting builders below
LAYER_Z = {'b': 0.0, 'm': 1.0, 'f': 2.0}


# ---------------------------------------------------------------- ferns
def frond(P, ctrl, layer='f', ramp='ashmoss', base=3, step=2.0, start=0.12, stop=0.88, size='l', curl_tip=None,
          w0=0.8, sway=1.0, pal=None):
    """a fern frond: a stalk (hand-placed) with hand-drawn pinnae set along it by the fern's rule
    (alternate sides, swept toward the tip, small at the base and the tip)"""
    z = LAYER_Z[layer]
    b = base - (1 if layer == 'b' else 0)
    pal = pal or (STEM if layer != 'b' else SAGE_BACK)
    si = P.stroke(ctrl, w0, 0.42, pal, z, sway=sway)
    rest = path([(P.root[0] + x, P.root[1] + y) for (x, y) in ctrl], 0.5)
    u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(rest, axis=0).T))])
    pos, side = u[-1] * start, 1
    while pos < u[-1] * stop:
        i = int(np.searchsorted(u, pos))
        i0, i1 = max(0, i - 2), min(len(rest) - 1, i + 2)
        d = rest[i1] - rest[i0]
        ang = math.atan2(d[1], d[0])
        frac = pos / u[-1]
        sz = 's' if (frac < 0.25 or frac > 0.68 or size == 's') else 'l'
        pa = ang + side * 1.05
        P.stamp(si, frac, leaf_tpl(pa, sz, ramp, b + (1 if 0.3 < frac < 0.6 else 0)), z=z + 0.05)
        side = -side
        pos += step
    if curl_tip:
        P.stamp(si, 1.0, tpl(curl_tip, CROZIER_COL, 4, 4, mirror=ctrl[-1][0] < 0), z=z + 0.1)
    return si


CROZIER = ['.lll.',
           'l...d',
           'l.h.d',
           '.l.d.',
           '....s']
CROZIER_COL = {'l': 'ashmoss5', 'h': 'ashmoss4', 'd': 'ashmoss3', 's': 'ashmoss3'}


def hushfern(variant=0):
    """Hush-fern: every frond ends in a tight crozier that never unrolls, as if the fern is holding its
    breath; the outer fronds arch and droop, the young ones stand curled in the middle."""
    P = Plant(f'hushfern_{variant}', 'Hush-fern', 'ferns', 64, 44, (32, 41), amp=1.6, seed=300 + variant)
    if variant == 0:
        fr = [('b', [(0, 0), (-6, -14), (-14, -22), (-20, -24)]), ('b', [(0, 0), (6, -14), (14, -21), (20, -23)]),
              ('f', [(0, 0), (-3, -14), (-7, -26), (-9, -30)]), ('f', [(0, 0), (4, -12), (9, -20), (13, -22)]),
              ('m', [(0, 0), (0, -12), (2, -22), (3, -27)])]
    else:
        P.w, P.h, P.root = 84, 56, (42, 53)
        fr = [('b', [(0, 0), (-8, -16), (-18, -26), (-26, -28)]), ('b', [(0, 0), (8, -16), (18, -25), (26, -27)]),
              ('b', [(0, 0), (-2, -18), (-3, -32), (-5, -38)]), ('f', [(0, 0), (-5, -14), (-12, -24), (-16, -28)]),
              ('f', [(0, 0), (5, -14), (12, -24), (16, -27)]), ('m', [(0, 0), (2, -16), (5, -30), (6, -35)]),
              ('f', [(0, 0), (-10, -6), (-20, -8), (-26, -6)])]
    for ly, c in fr:
        si = frond(P, c, ly, step=2.8, start=0.14, stop=0.7, size='s', w0=1.05, curl_tip=CROZIER)
    return P


def lacefern():
    """Ghost-lace fern: pale silvery fronds, finely cut, fanning out wide and low."""
    P = Plant('ghostlace_fern', 'Ghost-lace Fern', 'ferns', 86, 40, (43, 37), amp=1.8, seed=311)
    pal_b = ('ashleaf1', 'ashleaf2', 'ashleaf3', 'ashleaf4', 'ashleaf5')
    pal_f = ('ashleaf2', 'ashleaf3', 'ashleaf4', 'ashleaf5', 'ashleaf6')
    for ly, c in (('b', [(0, 0), (-8, -16), (-20, -24), (-32, -24)]), ('b', [(0, 0), (8, -16), (20, -24), (32, -24)]),
                  ('b', [(0, 0), (-2, -16), (-4, -28), (-6, -32)]), ('m', [(0, 0), (4, -16), (8, -26), (14, -31)]),
                  ('f', [(0, 0), (-10, -10), (-24, -14), (-36, -10)]), ('f', [(0, 0), (10, -10), (24, -13), (36, -9)]),
                  ('f', [(0, 0), (-4, -12), (-12, -22), (-18, -26)])):
        frond(P, c, ly, ramp='ashleaf', base=4, step=2.4, size='s', w0=1.0, pal=pal_b if ly == 'b' else pal_f)
    return P


def tonguefern():
    """Wraith-tongue: undivided strap leaves with a dark midrib, arching out of one crown."""
    P = Plant('wraithtongue_fern', 'Wraith-tongue Fern', 'ferns', 60, 40, (30, 37), amp=1.4, seed=322)
    for ly, w0, c in (('b', 2.2, [(0, 0), (-5, -12), (-12, -20), (-18, -22)]),
                      ('b', 2.2, [(0, 0), (5, -12), (12, -19), (19, -20)]),
                      ('b', 2.0, [(0, 0), (0, -14), (2, -24), (5, -28)]),
                      ('f', 2.6, [(0, 0), (-3, -10), (-8, -17), (-14, -19)]),
                      ('f', 2.6, [(0, 0), (4, -9), (10, -14), (16, -14)]),
                      ('f', 2.4, [(0, 0), (-1, -9), (-3, -17), (-2, -22)]),
                      ('f', 2.2, [(0, 0), (-6, -4), (-13, -5), (-19, -3)])):
        pal = SAGE_BACK if ly == 'b' else SAGE
        P.stroke(c, w0, 1.0, pal, LAYER_Z[ly], hi=True)
        P.stroke(c[:-1] + [((c[-1][0] + c[-2][0]) / 2, (c[-1][1] + c[-2][1]) / 2)], 0.45, 0.42,
                 (pal[0],) * 5, LAYER_Z[ly] + 0.3, tipcol=False)
    return P


def crownfern():
    """Crown-fern: a tall bare stalk holding one great frond flat over the floor like a hand, with a
    fiddlehead still coiled beside it."""
    P = Plant('crownfern', 'Crown-fern', 'ferns', 90, 50, (44, 47), amp=2.0, seed=333)
    P.stroke([(0, 0), (1, -14), (2, -26), (4, -31)], 1.1, 0.7, STEM, 1.0)
    for ly, c in (('b', [(4, -31), (-6, -35), (-20, -34), (-32, -26)]), ('b', [(4, -31), (14, -36), (28, -35), (38, -27)]),
                  ('f', [(4, -31), (-4, -30), (-16, -26), (-26, -18)]), ('f', [(4, -31), (12, -30), (24, -26), (32, -18)]),
                  ('m', [(4, -31), (5, -37), (9, -41)])):
        frond(P, c, ly, step=2.6, start=0.1, stop=0.92, w0=1.0)
    c = curl(-7, 0, -1.7, 16, -5.6, 1, 0, n=10, ease=2.6)
    si = P.stroke([(p[0], p[1]) for p in c], 0.9, 0.5, STEM, 1.5)
    c = curl(10, 0, -1.4, 10, 5.6, 1, 0, n=8, ease=2.6)
    P.stroke([(p[0], p[1]) for p in c], 0.8, 0.5, STEM, 1.4)
    return P


# ---------------------------------------------------------------- mistberry bramble
BERRY_L = ['.lm.',
           'lhmd',
           'mmmd',
           '.dd.']
BERRY_S = ['hm',
           'md']
BERRY_COL = {'h': 'mistberry5', 'l': 'mistberry3', 'm': 'mistberry2', 'd': 'mistberry1'}
# hand-composed bunches: (dx, dy, big?) in drawing order (back first)
BUNCHES = [[(0, 1, 1), (-3, 3, 0), (2, 4, 1), (-1, 6, 1), (1, 9, 0)],
           [(0, 1, 0), (-2, 3, 1), (2, 3, 1), (0, 6, 1)],
           [(0, 1, 1), (2, 4, 0), (-1, 5, 1)],
           [(0, 1, 0), (1, 3, 1), (-2, 5, 0), (1, 7, 1), (-1, 10, 1), (2, 11, 0)]]


def bunch_cells(i, mirror=False):
    cells = [(0, j, 'ashmoss2') for j in range(1, 2)]
    m = -1 if mirror else 1
    for (dx, dy, big) in BUNCHES[i]:
        cells += [(x + dx * m, y + dy, c) for (x, y, c) in tpl(BERRY_L if big else BERRY_S, BERRY_COL, 1, 0)]
    return cells


def mistberry(variant):
    """Mistberry bramble: dark arching canes with small ashen-sage leaves, and bunches of dusky
    blue-violet berries, each with the pale bloom of mist on its shoulder."""
    rng = random.Random(400 + variant)
    canes = [
        [[(0, 0), (-6, -14), (-16, -22), (-26, -20), (-32, -14)], [(0, 0), (4, -16), (14, -24), (24, -22), (30, -14)],
         [(0, 0), (-1, -12), (2, -24), (8, -30)], [(0, 0), (-10, -6), (-20, -6), (-26, -2)]],
        [[(0, 0), (-3, -18), (-10, -32), (-20, -38), (-28, -34)], [(0, 0), (3, -20), (8, -36), (16, -44), (26, -42)],
         [(0, 0), (6, -12), (16, -18), (24, -16)], [(0, 0), (-6, -10), (-16, -14)]],
        [[(0, 0), (2, -20), (6, -36), (14, -44), (26, -44), (34, -38)], [(0, 0), (-4, -14), (-12, -24), (-22, -26)],
         [(0, 0), (-8, -6), (-18, -6), (-24, -2)], [(0, 0), (6, -8), (12, -8)]],
    ][variant]
    P = Plant(f'mistberry_bramble_{variant}', 'Mistberry Bramble', 'mistberry', 84, 60, (42, 56), amp=1.4,
              seed=400 + variant)
    for ci, c in enumerate(canes):
        ly = 'b' if ci % 2 else 'f'
        si = P.stroke(c, 1.3, 0.6, CANE, LAYER_Z[ly], sway=0.8)
        L = len(c)
        side = 1
        rest = path([(P.root[0] + x, P.root[1] + y) for (x, y) in c], 0.5)
        u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(rest, axis=0).T))])
        pos = u[-1] * 0.25
        while pos < u[-1]:
            i = int(np.searchsorted(u, pos))
            d = rest[min(len(rest) - 1, i + 2)] - rest[max(0, i - 2)]
            ang = math.atan2(d[1], d[0]) + side * rng.uniform(0.9, 1.3)
            ramp = 'ashmoss' if rng.random() < 0.6 else 'ashleaf'
            P.stamp(si, pos / u[-1], leaf_tpl(ang, rng.choice('sl'), ramp, 3 if ly == 'f' else 2), z=LAYER_Z[ly] + 0.05)
            side = -side
            pos += rng.uniform(3.0, 4.5)
        for frac in ((0.55, 0.95) if ci < 2 else (0.85,)):
            P.stamp(si, frac, bunch_cells(rng.randrange(len(BUNCHES)), rng.random() < 0.5), z=LAYER_Z[ly] + 0.2,
                    swing=0.8)
    return P


# ---------------------------------------------------------------- silence root
SILBELL = ['..s..',
           '.lmd.',
           'lhmmd',
           'lmmmd',
           'o.x.o']
SILBELL_S = ['.s.',
             'lmd',
             'lmd',
             'oxo']
SILBELL_COL = {'s': 'silroot2', 'l': 'silroot5', 'h': 'silroot5', 'm': 'silroot4', 'd': 'silroot3', 'o': 'silroot3',
               'x': 'spirit0'}
SILROOT = ('silroot1', 'silroot2', 'silroot3', 'silroot4', 'silroot5')


def silence_root(variant):
    """Silence root: bone-white roots arching up out of the soil and back into it; from their backs rise
    thin pale stalks that bow over and hang small bells with dark mouths, that never ring."""
    P = Plant(f'silence_root_{variant}', 'Silence Root', 'silence_root', 76, 56, (38, 50), amp=1.2,
              seed=500 + variant)
    P.ground = 50
    arches = [
        [[(-20, 3, 0), (-16, -8, 0), (-6, -14, 0), (4, -10, 0), (10, 3, 0)], [(2, 3, 0), (8, -5, 0), (16, -6, 0), (22, 3, 0)]],
        [[(-26, 3, 0), (-22, -10, 0), (-12, -18, 0), (0, -16, 0), (6, -4, 0), (8, 3, 0)],
         [(-8, 3, 0), (-2, -8, 0), (10, -12, 0), (20, -6, 0), (24, 3, 0)], [(14, 3, 0), (20, -3, 0), (28, 3, 0)]],
        [[(-14, 3, 0), (-10, -6, 0), (-2, -8, 0), (4, 3, 0)], [(-2, 3, 0), (4, -10, 0), (14, -12, 0), (20, 3, 0)]],
    ][variant]
    for ai, c in enumerate(arches):
        P.stroke([(x, y) for (x, y, _) in c], 2.6 - ai * 0.4, 1.6, SILROOT, 1.0 + ai * 0.2, sway=0.0)
    stalks = [
        [((-6, -14), [(-6, -14), (-4, -26), (2, -32), (7, -30)], SILBELL), ((10, -9), [(10, -9), (14, -18), (19, -21)], SILBELL_S),
         ((-14, -9), [(-14, -9), (-18, -18), (-23, -20)], SILBELL_S)],
        [((-12, -18), [(-12, -18), (-10, -32), (-3, -40), (3, -38)], SILBELL), ((0, -16), [(0, -16), (4, -28), (11, -31)], SILBELL),
         ((12, -12), [(12, -12), (16, -22), (22, -23)], SILBELL_S), ((-20, -12), [(-20, -12), (-25, -20), (-29, -20)], SILBELL_S)],
        [((-4, -8), [(-4, -8), (-8, -24), (-4, -38), (4, -44), (10, -42)], SILBELL),
         ((8, -12), [(8, -12), (10, -26), (16, -32), (20, -30)], SILBELL_S), ((14, -10), [(14, -10), (20, -16), (24, -15)], SILBELL_S)],
    ][variant]
    for (_, c, bell) in stalks:
        si = P.stroke(c, 0.65, 0.45, PALE_STEM, 2.0, sway=1.0, hi=False)
        P.stamp(si, 1.0, tpl(bell, SILBELL_COL, len(bell[0]) // 2, 0), z=2.2, swing=0.5)
        P.stamp(si, 0.35, leaf_tpl(-2.4 if c[-1][0] > c[0][0] else -0.7, 's', 'silroot', 3), z=2.1)
    return P


# ---------------------------------------------------------------- flowers: nine species of the dim forest
HEADS = {
    'moonlily': (['..s..',
                  '.hlm.',
                  'hllmd',
                  'lmmmd',
                  'lmxmd',
                  'dx.xd'], {'s': 'ashmoss3', 'h': 'mist6', 'l': 'mist5', 'm': 'mist4', 'd': 'mist3', 'x': 'spirit3'}, 2, 0),
    'spiritbell': (['.s.',
                    'lmd',
                    'lmd',
                    'h.h'], {'s': 'ashmoss2', 'l': 'spirit4', 'm': 'spirit3', 'd': 'spirit2', 'h': 'spirit5'}, 1, 0),
    'thistle': (['f.f.f',
                 '.ffp.',
                 'fppqp',
                 '.pqq.',
                 'g.g.k',
                 '.ggk.',
                 '..k..'], {'f': 'silroot4', 'p': 'spirit3', 'q': 'spirit2', 'g': 'ashmoss4', 'k': 'ashmoss2'}, 2, 6),
    'ashlily': (['...s...',
                 '..lmd..',
                 '.lhmmd.',
                 'll.x.dd',
                 'l..x..d',
                 '..x.x..'], {'s': 'ashmoss2', 'l': 'ashleaf5', 'h': 'ashleaf6', 'm': 'ashleaf4', 'd': 'ashleaf3',
                            'x': 'spirit1'}, 3, 0),
    'spire_bell': (['lm.',
                    'lmd',
                    '.xd'], {'l': 'ashleaf5', 'm': 'ashleaf4', 'd': 'ashleaf3', 'x': 'spirit1'}, 0, 0),
    'spire_bud': (['m.',
                   'md'], {'m': 'ashleaf4', 'd': 'ashleaf3'}, 0, 1),
    'wraithpipe': (['lm.',
                    'lmd',
                    'hmd',
                    '.d.'], {'l': 'mist6', 'm': 'mist5', 'd': 'mist4', 'h': 'silroot5'}, 0, 0),
    'clover_head': (['.hl.',
                     'hlml',
                     'lmmd',
                     '.dd.'], {'h': 'silroot5', 'l': 'silroot4', 'm': 'silroot3', 'd': 'silroot2'}, 1, 3),
    'trefoil': (['ll.ll',
                 'lhmhm',
                 '.mdm.',
                 '..d..'], {'l': 'ashmoss5', 'h': 'ashmoss6', 'm': 'ashmoss4', 'd': 'ashmoss3'}, 2, 3),
    'anemone': (['.h.h.',
                 'hlmlh',
                 '.mcm.',
                 'hlmld',
                 '.d.d.'], {'h': 'mist6', 'l': 'mist5', 'm': 'mist4', 'd': 'mist3', 'c': 'lamp4'}, 2, 2),
    'bluebell': (['.s.',
                  'lmd',
                  'lmd',
                  'l.d'], {'s': 'ashmoss2', 'l': 'mistberry4', 'm': 'mistberry3', 'd': 'mistberry2'}, 1, 0),
}


def head(name, mirror=False):
    art, leg, bx, by = HEADS[name]
    return tpl(art, leg, bx, by, mirror)


def flower(species, variant=0):
    """the nine flowers, each a hand-placed set of stems with its hand-pixelled heads and leaves; variant 1
    grows the same stems the other way (re-lit from the upper left, heads kept as drawn)"""
    _MIRROR[0] = variant == 1
    try:
        P = _flower(species, variant)
    finally:
        _MIRROR[0] = False
    if variant == 1:
        P.root = (P.w - 1 - P.root[0], P.root[1])
        for st in P.strokes:
            st.ctrl = [(x + P.root[0] - (P.w - 1 - P.root[0]), y) for (x, y) in st.ctrl]
    return P


def _flower(species, variant=0):
    rng = random.Random(600 + hash(species) % 100 + variant)
    v = variant
    if species == 'moonlily':
        P = Plant(f'moonlily_{v}', 'Moon-lily', 'flowers', 48, 52, (24, 49), amp=1.6, seed=601 + v)
        for c, ly in (([(0, 0), (-1, -18), (-4, -32), (-10, -36), (-13, -33)], 'f'),
                      ([(0, 0), (2, -14), (6, -24), (11, -26), (13, -23)], 'm')) if v == 0 else \
                     (([(0, 0), (1, -22), (4, -38), (9, -42), (12, -39)], 'f'),):
            si = P.stroke(c, 1.0, 0.45, STEM, LAYER_Z[ly])
            P.stamp(si, 1.0, head('moonlily', c[-1][0] < 0), z=LAYER_Z[ly] + 0.3, swing=0.4)
            P.stamp(si, 0.3, leaf_tpl(-2.2, 'l', 'ashmoss', 3), z=LAYER_Z[ly] + 0.1)
            P.stamp(si, 0.45, leaf_tpl(-0.8, 'l', 'ashmoss', 3), z=LAYER_Z[ly] + 0.1)
        for c in ([(0, 0), (-6, -6), (-12, -8)], [(0, 0), (6, -5), (12, -6)]):
            P.stroke(c, 1.6, 0.45, SAGE, 0.5)
        return P
    if species == 'spiritbell':
        P = Plant(f'spiritbell_{v}', 'Spirit-bell', 'flowers', 56, 44, (20, 41), amp=1.8, seed=611 + v)
        stems = ([(0, 0), (2, -16), (10, -28), (22, -30), (30, -24)], [(0, 0), (-3, -12), (-10, -20), (-16, -18)])
        for k, c in enumerate(stems):
            si = P.stroke(c, 1.0, 0.45, STEM, 1.0 + k)
            for fr in ((0.55, 0.68, 0.8, 0.92, 1.0) if k == 0 else (0.7, 0.85, 1.0)):
                P.stamp(si, fr, head('spiritbell'), dy=1, z=1.5 + k, swing=0.6)
            P.stamp(si, 0.3, leaf_tpl(-2.3 if k else -0.9, 'l', 'ashmoss', 3), z=1.2 + k)
        return P
    if species == 'thistle':
        P = Plant(f'gloamthistle_{v}', 'Gloam-thistle', 'flowers', 44, 52, (22, 49), amp=1.2, seed=621 + v)
        for c, ly in (([(0, 0), (0, -20), (-2, -36)], 'f'), ([(0, 0), (4, -14), (9, -26)], 'm'),
                      ([(0, 0), (-4, -12), (-9, -20)], 'b')):
            si = P.stroke(c, 1.1, 0.7, STEM if ly != 'b' else SAGE_BACK, LAYER_Z[ly], hi=False)
            P.stamp(si, 1.0, head('thistle'), z=LAYER_Z[ly] + 0.3)
            for fr, ang in ((0.25, -2.6), (0.4, -0.5), (0.6, -2.4)):
                P.stamp(si, fr, leaf_tpl(ang, 'l', 'ashmoss', 3 if ly != 'b' else 2), z=LAYER_Z[ly] + 0.1)
        return P
    if species == 'ashlily':
        P = Plant(f'ashlily_{v}', 'Ash-lily', 'flowers', 46, 50, (22, 47), amp=1.5, seed=631 + v)
        si = P.stroke([(0, 0), (0, -20), (2, -34), (6, -40)], 1.0, 0.45, STEM, 1.0)
        for fr, dx in ((1.0, 0), (0.86, -1)):
            P.stamp(si, fr, head('ashlily', fr < 1), dx=dx * 3, dy=0 if fr == 1 else 1, z=1.4, swing=0.5)
        for fr, ang in ((0.2, -2.7), (0.32, -0.4), (0.46, -2.5), (0.6, -0.6)):
            P.stamp(si, fr, leaf_tpl(ang, 'l', 'ashmoss', 3), z=1.1)
        return P
    if species == 'candlespire':
        P = Plant(f'candlespire_{v}', 'Candle-spire', 'flowers', 40, 64, (20, 61), amp=1.6, seed=641 + v)
        si = P.stroke([(0, 0), (-1, -24), (1, -44), (3, -54)], 0.9, 0.5, STEM, 1.0, hi=False)
        fr = 0.32
        while fr < 0.82:
            P.stamp(si, fr, head('spire_bell'), dx=1, z=1.4, swing=0.3)
            fr += 0.075
        for fr in (0.86, 0.93, 1.0):
            P.stamp(si, fr, head('spire_bud'), dx=1, z=1.4)
        for c in ([(0, 0), (-7, -4), (-13, -4)], [(0, 0), (7, -3), (13, -3)], [(0, 0), (-3, -7), (-8, -11)]):
            P.stroke(c, 1.8, 0.5, SAGE, 0.5)
        return P
    if species == 'wraithpipe':
        P = Plant(f'wraithpipe_{v}', 'Wraith-pipe', 'flowers', 32, 30, (16, 27), amp=0.8, seed=651 + v)
        pal = ('mist1', 'mist2', 'mist3', 'mist4', 'mist5')
        for c, ly in (([(0, 0), (-1, -12), (-2, -18), (-5, -20)], 'f'), ([(2, 0), (3, -10), (4, -15), (7, -16)], 'm'),
                      ([(-2, 0), (-4, -8), (-6, -12), (-9, -12)], 'b'), ([(1, 0), (1, -6), (3, -9)], 'f')):
            si = P.stroke(c, 1.2, 0.8, pal, LAYER_Z[ly], hi=False)
            P.stamp(si, 1.0, head('wraithpipe', c[-1][0] < c[0][0]), z=LAYER_Z[ly] + 0.3)
        return P
    if species == 'clover':
        P = Plant(f'wispclover_{v}', 'Wisp-clover', 'flowers', 40, 26, (20, 23), amp=0.8, seed=661 + v)
        for c, hd in (([(0, 0), (-4, -6), (-9, -8)], 'trefoil'), ([(0, 0), (5, -5), (10, -6)], 'trefoil'),
                      ([(0, 0), (-1, -8), (-2, -11)], 'trefoil'), ([(0, 0), (2, -10), (3, -16)], 'clover_head'),
                      ([(0, 0), (-3, -9), (-6, -14)], 'clover_head'), ([(0, 0), (8, -2), (13, -2)], 'trefoil')):
            si = P.stroke(c, 1.0, 0.45, STEM, 1.0 if hd == 'trefoil' else 1.5, hi=False)
            P.stamp(si, 1.0, head(hd), z=1.2 if hd == 'trefoil' else 1.8)
        return P
    if species == 'anemone':
        P = Plant(f'staranemone_{v}', 'Star-anemone', 'flowers', 44, 30, (22, 27), amp=1.0, seed=671 + v)
        for c in ([(0, 0), (-2, -10), (-6, -18)], [(0, 0), (3, -8), (8, -14)], [(0, 0), (0, -6), (-1, -10)]):
            si = P.stroke(c, 1.0, 0.45, STEM, 1.5, hi=False)
            P.stamp(si, 1.0, head('anemone'), z=1.8, swing=0.3)
        for c in ([(0, 0), (-6, -4), (-12, -5)], [(0, 0), (6, -4), (12, -4)]):
            si = P.stroke(c, 0.5, 0.45, STEM, 1.0, hi=False)
            P.stamp(si, 1.0, leaf_tpl(math.atan2(c[-1][1], c[-1][0]), 'l', 'ashmoss', 3), z=1.1)
            P.stamp(si, 0.6, leaf_tpl(math.atan2(c[-1][1], c[-1][0]) - 0.9, 's', 'ashmoss', 3), z=1.1)
        return P
    if species == 'bluebell':
        P = Plant(f'duskbluebell_{v}', 'Dusk-bluebell', 'flowers', 46, 40, (16, 37), amp=1.6, seed=681 + v)
        for k, c in enumerate(([(0, 0), (1, -16), (7, -26), (16, -28), (22, -24)], [(2, 0), (5, -10), (12, -16), (18, -15)])):
            si = P.stroke(c, 1.0, 0.45, STEM, 1.0 + k)
            for fr in ((0.6, 0.72, 0.84, 0.95) if k == 0 else (0.75, 0.9)):
                P.stamp(si, fr, head('bluebell'), dy=1, z=1.5 + k, swing=0.6)
        for c in ([(0, 0), (-4, -8), (-6, -16)], [(0, 0), (-7, -6), (-14, -8)], [(1, 0), (8, -4), (14, -4)]):
            P.stroke(c, 1.4, 0.45, SAGE, 0.5)
        return P
    raise KeyError(species)


FLOWERS = ['moonlily', 'spiritbell', 'thistle', 'ashlily', 'candlespire', 'wraithpipe', 'clover', 'anemone',
           'bluebell']


# ================================================================ fungi, moss, lichen, rocks (single frames)
FUNGI = {
    'ashcap_l': (['..lll..',
                  '.lhllm.',
                  'lmmmmmd',
                  '.ddgdd.',
                  '...s...',
                  '...st..',
                  '..sst..'], {'l': 'ashsoil5', 'h': 'ashsoil6', 'm': 'ashsoil4', 'd': 'ashsoil2', 'g': 'ashsoil1',
                               's': 'silroot4', 't': 'silroot2'}),
    'ashcap_s': (['.ll.',
                  'lhmd',
                  '.dd.',
                  '.st.',
                  '.st.'], {'l': 'ashsoil5', 'h': 'ashsoil6', 'm': 'ashsoil4', 'd': 'ashsoil2', 's': 'silroot4',
                            't': 'silroot2'}),
    'wispcap': (['.l.',
                 'lhm',
                 'mmd',
                 '.s.',
                 '.s.'], {'l': 'spirit4', 'h': 'spirit5', 'm': 'spirit3', 'd': 'spirit1', 's': 'mist4'}),
    'wispcap_l': (['..l..',
                   '.lhm.',
                   'lmmmd',
                   '.ddd.',
                   '..s..',
                   '..s..',
                   '..st.'], {'l': 'spirit4', 'h': 'spirit5', 'm': 'spirit3', 'd': 'spirit1', 's': 'mist5', 't': 'mist3'}),
    'bonestalk': (['.h.',
                   'hlm',
                   'lmd',
                   '.s.',
                   '.s.',
                   '.st',
                   '.s.',
                   'st.'], {'h': 'silroot5', 'l': 'silroot4', 'm': 'silroot3', 'd': 'silroot1', 's': 'silroot4',
                            't': 'silroot2'}),
}
ASHCAP = [FUNGI['ashcap_l'], FUNGI['ashcap_s']]


def stamp_fungus(D, lid, x, y, f):
    """paint a fungus template with its foot at (x, y) onto a stump or log (pinned to limb lid)"""
    art, leg = f
    for (dx, dy, col) in tpl(art, leg):
        D.px(x + dx, y + dy, col, lid, 0, over=True)


# hand-placed clusters: (template, dx, dy) with the foot at (dx, dy), back first
FUNGUS_CLUSTERS = {
    'ashcap_cluster': ('Ashcap', [('ashcap_s', -6, -1), ('ashcap_l', 0, 0), ('ashcap_s', 5, 1), ('ashcap_s', 9, 0)]),
    'wispcap_cluster': ('Wispcap', [('wispcap', -5, -1), ('wispcap_l', 0, 0), ('wispcap', 4, -1), ('wispcap', 2, 1),
                                    ('wispcap', -2, 1)]),
    'bonestalk_cluster': ('Bonestalk', [('bonestalk', -3, -1), ('bonestalk', 0, 0), ('bonestalk', 3, 1),
                                        ('ashcap_s', 6, 1)]),
    'ashcap_wispcap_cluster': ('Ashcap and Wispcap', [('ashcap_l', -4, 0), ('wispcap', 2, -1), ('wispcap_l', 6, 1),
                                             ('ashcap_s', -9, 1)]),
}


def fungus_cluster(name):
    sp, parts = FUNGUS_CLUSTERS[name]
    w, h = 40, 24
    a = np.zeros((h, w, 4), np.uint8)
    B = Buf(w, h)
    for z, (t, dx, dy) in enumerate(parts):
        art, leg = FUNGI[t]
        put_cells(a, B, 20 + dx, 20 + dy, tpl(art, leg), float(z + dy * 2))
    # moss and soil at the foot
    for x in range(10, 31):
        if a[21, x, 3] == 0 and abs(x - 20) < 9 - (x % 3):
            a[21, x] = (*C('ashmoss3' if x % 4 else 'ashmoss4'), 255)
    return sp, finish(a), (20, 21)


def tinder_shelf():
    """Tinder-shelf on deadwood: a short length of fallen branch tiered with shelf fungus"""
    T = AshTree('tindershelf_deadwood', 64, 34, (32, 30), seed=97, amp=0)
    T.species = 'Tinder-shelf'
    body = T.hand([(56, 23, 5.5), (40, 22, 6), (22, 23, 5.8), (8, 24, 5.4)], z=0, ground=30, end='cut')
    T.finalize()
    drng = random.Random(98)

    def deco(D):
        for (x, y, ww, hh, kd) in ((26, 22, 14, 4, 'tinder'), (32, 26, 11, 4, 'tinder'), (46, 21, 12, 4, 'ghost'),
                                   (51, 26, 9, 3, 'ghost'), (16, 25, 8, 3, 'tinder')):
            shelf(D, body, x + T.off[0], y + T.off[1], ww, hh, kd)
        moss_top(D, body, 4, 30, drng, (1, 3))
    T.decos.append(deco)
    return T


# ---------------------------------------------------------------- moss and lichen
# moss cushions: hand-placed bumps (dx, dy, rx, ry), back first
MOSS = {
    'cushion_moss_s': [(-4, -2, 4, 3), (2, -3, 4, 4), (6, -1, 3, 2.5), (-1, -1, 5, 2.5)],
    'cushion_moss_l': [(-10, -2, 5, 3.5), (-4, -5, 5, 5), (3, -6, 5, 5.5), (9, -3, 5, 4), (14, -1, 3.5, 2.5),
                       (-1, -2, 6, 3), (-14, -1, 3, 2)],
    'ember_moss': [(-7, -2, 4, 3), (-1, -4, 5, 4), (6, -2, 4, 3), (1, -1, 6, 2.5)],
}
EMBER_STALKS = [(-6, 9, 0.0), (-2, 11, 1.3), (1, 8, 2.6), (4, 12, 3.9), (8, 7, 5.1), (-9, 6, 0.7)]


def moss_cushion(name):
    """A moss cushion: a few round bumps, each lit on its upper left, dark where it meets the next and
    the soil. Ember-moss puts up thin stalks whose capsules glow like embers, flickering (8 frames)."""
    bumps = MOSS[name]
    w, h = 44, 30
    cx, cy = 22, 26
    frames = []
    nf = F_PLANT if name == 'ember_moss' else 1
    for f in range(nf):
        a = np.zeros((h, w, 4), np.uint8)
        own = np.full((h, w), -1)
        for bi, (dx, dy, rx, ry) in enumerate(bumps):
            for y in range(h):
                for x in range(w):
                    u, v = (x + 0.5 - cx - dx) / rx, (y + 0.5 - cy - dy) / ry
                    e = u * u + v * v
                    if e > 1.0 or y > cy:
                        continue
                    tw = -0.62 * u - 0.78 * v
                    col = 'ashmoss5' if tw > 0.55 else ('ashmoss4' if tw > -0.1 else ('ashmoss3' if tw > -0.6 else 'ashmoss2'))
                    if y >= cy - 1:
                        col = 'ashmoss2'
                    a[y, x] = (*C(col), 255)
                    own[y, x] = bi
        # a dark seam where a bump lies over the one behind
        for y in range(h - 1):
            for x in range(w - 1):
                if own[y, x] >= 0:
                    for ex, ey in ((1, 0), (0, 1)):
                        if own[y + ey, x + ex] >= 0 and own[y + ey, x + ex] < own[y, x] - 0:
                            if own[y + ey, x + ex] != own[y, x]:
                                a[y + ey, x + ex, :3] = C('ashmoss2')
        if name == 'ember_moss':
            for (dx, ln, ph) in EMBER_STALKS:
                x = cx + dx
                top = int(np.nonzero(a[:, x, 3])[0].min()) if a[:, x, 3].any() else cy
                for j in range(1, ln):
                    a[top - j, x + (1 if j > ln * 0.7 and dx > 0 else 0)] = (*C('ashsoil3' if j < ln * 0.6 else 'lamp1'), 255)
                glow = 0.5 + 0.5 * math.sin(2 * math.pi * f / F_PLANT + ph)
                xt = x + (1 if dx > 0 else 0)
                a[top - ln, xt] = (*C('lamp4' if glow > 0.6 else 'lamp3'), 255)
                a[top - ln - 1, xt] = (*C('lamp5' if glow > 0.75 else ('lamp4' if glow > 0.3 else 'lamp2')), 255)
        frames.append(finish(a))
    return frames, (cx, cy)


# lichen: a flat rosette decal (hand-placed lobes) and a crust with standing pixie cups
LICHEN_LOBES = [(0, 0, 3.0), (-4, -1, 2.2), (4, 1, 2.4), (-2, 2, 2.0), (2, -2, 2.0), (-6, 1, 1.5), (6, -1, 1.6),
                (1, 3, 1.6)]
PIXIE = ['h.h',
         'lml',
         '.m.',
         '.d.']


def lichen_patch(name):
    w, h = 30, 20
    a = np.zeros((h, w, 4), np.uint8)
    cx, cy = 15, 12
    pal = ('ashmoss3', 'ashmoss4', 'ashmoss5', 'ashmoss6') if name == 'ashlace_lichen' else ('ash3', 'silroot3', 'silroot4', 'silroot5')
    for (dx, dy, r) in LICHEN_LOBES:
        for y in range(h):
            for x in range(w):
                u, v = (x + 0.5 - cx - dx) / r, (y + 0.5 - cy - dy) / (r * 0.6)
                e = u * u + v * v
                if e > 1:
                    continue
                tw = -0.62 * u - 0.78 * v
                ring = e > 0.55
                col = pal[3] if (ring and tw > 0.2) else (pal[2] if ring else (pal[1] if tw > -0.3 else pal[0]))
                a[y, x] = (*C(col), 255)
    if name == 'pixiecup_lichen':
        for (dx, dy) in ((-5, -1), (-1, -3), (3, -1), (6, -2)):
            for (x, y, col) in tpl(PIXIE, {'h': 'silroot5', 'l': 'silroot4', 'm': 'silroot3', 'd': 'ashmoss3'}):
                a[cy + dy + y, cx + dx + x] = (*C(col), 255)
    return finish(a, steps=1), (cx, cy + 2)


# ---------------------------------------------------------------- mossy rocks: hand-drawn outlines, flat facets
ROCKS = {
    'mossy_stone_a': ([(4, 30), (2, 21), (7, 11), (17, 5), (30, 3), (40, 8), (46, 17), (48, 30)],
                     [((13, 9), 'top'), ((29, 6), 'top'), ((38, 11), 'upper'), ((6, 19), 'left'), ((17, 17), 'upper'),
                      ((27, 18), 'front'), ((42, 21), 'right'), ((9, 27), 'low'), ((24, 27), 'front'),
                      ((39, 28), 'low')]),
    'mossy_stone_b': ([(3, 22), (5, 13), (12, 6), (21, 6), (28, 12), (31, 22)],
                     [((13, 9), 'top'), ((22, 10), 'upper'), ((6, 17), 'left'), ((16, 16), 'front'), ((27, 18), 'right'),
                      ((12, 21), 'low')]),
    'mossy_stone_c': ([(2, 40), (4, 27), (9, 15), (19, 6), (30, 7), (37, 17), (41, 29), (45, 40)],
                     [((18, 10), 'top'), ((28, 11), 'upper'), ((10, 21), 'left'), ((21, 20), 'upper'),
                      ((33, 21), 'right'), ((8, 33), 'left'), ((22, 31), 'front'), ((38, 33), 'right'),
                      ((16, 38), 'low'), ((32, 38), 'low')]),
}
FACET = {'top': 'stone4', 'upper': 'stone3', 'left': 'stone3', 'front': 'stone2', 'right': 'stone1', 'low': 'stone1'}


def mossy_rock(name):
    """a stone of flat facets, each one tone (top lit, left a step down, front and right in shade), cracks
    between them, a moss cap over its top and lichen on its face"""
    poly, seeds = ROCKS[name]
    from PIL import ImageDraw
    w = max(p[0] for p in poly) + 4
    h = max(p[1] for p in poly) + 3
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).polygon(poly, fill=1)
    mask = np.array(im) > 0
    a = np.zeros((h, w, 4), np.uint8)
    ys, xs = np.nonzero(mask)
    S = np.array([s_[0] for s_ in seeds], float)
    for y, x in zip(ys, xs):
        d = np.hypot(S[:, 0] - x, (S[:, 1] - y) * 1.3)
        o = np.argsort(d)
        f = seeds[o[0]][1]
        col = FACET[f]
        pair = tuple(sorted((int(o[0]), int(o[1]))))
        if d[o[1]] - d[o[0]] < 0.9 and hsh(pair[0] * 7.1, pair[1] * 3.3) < 0.4:
            col = 'stone0' if f != 'top' else 'stone2'              # a crack between some of the facets
        a[y, x] = (*C(col), 255)
    # the moss cap: bumps along the top edge
    rng = random.Random(hash(name) % 997)
    top = {x: ys[xs == x].min() for x in set(xs.tolist())}
    xs_sorted = sorted(top)
    x = xs_sorted[0] + 2
    while x < xs_sorted[-1] - 3:
        bw = rng.randint(4, 8)
        if top[x] < h * 0.55 or rng.random() < 0.6:
            for dx in range(bw):
                X = x + dx
                if X not in top:
                    continue
                hh = int(round(2.5 * math.sin(math.pi * (dx + 0.5) / bw))) + 1
                for j in range(-2, hh):
                    Y = top[X] - j
                    if 0 <= Y < h:
                        col = 'ashmoss5' if (j == hh - 1 and dx < bw * 0.6) else ('ashmoss4' if j >= 0 else 'ashmoss3')
                        if j == -2:
                            col = 'ashmoss2'
                        a[Y, X] = (*C(col), 255)
        x += bw + rng.choice((0, 1, 3))
    # lichen rosettes on the face
    for _ in range(3):
        y, x = ys[rng.randrange(len(ys))], xs[rng.randrange(len(xs))]
        if not mask[min(h - 1, y), min(w - 1, x)]:
            continue
        for (dx, dy, col) in ((0, 0, 'silroot4'), (1, 0, 'silroot3'), (0, 1, 'silroot3'), (-1, 0, 'silroot5'),
                              (1, 1, 'ash3')):
            if 0 <= y + dy < h and 0 <= x + dx < w and mask[y + dy, x + dx]:
                a[y + dy, x + dx] = (*C(col), 255)
    pad = np.zeros((h + 8, w + 2, 4), np.uint8)
    pad[6:6 + h, 1:1 + w] = a
    return finish(pad), (1 + w // 2, 6 + h - 1)


# ---------------------------------------------------------------- leaf litter and twigs: flat ground decals
FLAT_LEAF = [['.ll.',
              'lmmd',
              '.dd.'],
             ['ll..',
              'lmmd',
              '..dd'],
             ['.lll',
              'lmd.'],
             ['..ll',
              'lmmd',
              'dd..']]
# hand-placed scatters: (leaf shape, x, y, ramp, base tone, mirrored)
LITTER = {
    'leaf_litter_a': [(0, 2, 6, 'ashleaf', 3, 0), (1, 7, 4, 'ashsoil', 4, 0), (2, 12, 7, 'ashleaf', 4, 1),
                      (3, 17, 5, 'ashleaf', 3, 0), (0, 21, 8, 'spirit', 2, 1), (1, 26, 6, 'ashsoil', 3, 1),
                      (2, 9, 9, 'ashleaf', 2, 0), (3, 30, 8, 'ashleaf', 4, 1), (0, 14, 3, 'ashsoil', 5, 0)],
    'leaf_litter_b': [(1, 2, 4, 'ashleaf', 4, 0), (0, 6, 6, 'ashleaf', 3, 1), (3, 11, 3, 'ashsoil', 4, 0),
                      (2, 4, 9, 'ashleaf', 3, 1), (0, 10, 8, 'ashleaf', 4, 0), (1, 15, 6, 'ashsoil', 3, 1)],
    'leaf_litter_violet': [(0, 2, 5, 'spirit', 3, 0), (2, 6, 3, 'ashleaf', 3, 1), (1, 9, 6, 'spirit', 2, 1),
                           (3, 14, 4, 'ashleaf', 4, 0), (0, 18, 7, 'spirit', 3, 0), (2, 22, 5, 'ashsoil', 4, 1),
                           (1, 5, 8, 'ashleaf', 2, 0)],
}
TWIGS = {
    'twig_litter_a': [[(2, 8), (10, 6), (20, 6), (30, 3)], [(14, 6), (18, 2)], [(22, 6), (27, 9)]],
    'twig_litter_b': [[(2, 4), (9, 6), (17, 5)], [(8, 6), (12, 10)], [(20, 9), (26, 8), (32, 10)]],
}


def litter(name):
    w, h = 40, 16
    a = np.zeros((h, w, 4), np.uint8)
    B = Buf(w, h)
    if name in LITTER:
        for (k, x, y, ramp, base, mir) in LITTER[name]:
            leg = {'l': f'{ramp}{base + 1}', 'm': f'{ramp}{base}', 'd': f'{ramp}{base - 1}'}
            put_cells(a, B, x + 2, y + 2, tpl(FLAT_LEAF[k], leg, 0, 0, bool(mir)), 0)
    else:
        for i, c in enumerate(TWIGS[name]):
            pts = path([(x + 2, y + 2) for (x, y) in c], 0.5)
            u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
            B.tube(pts, np.linspace(0.8 if i == 0 else 0.6, 0.5, len(pts)), u, np.full(len(pts), 1.0 - i * 0.1), 0)
        T_ = AshTree('_', 1, 1, (0, 0), 0)
        T_.limbs = [Limb(np.array([[0, 0], [1, 0]]), [1, 1])]
        a = shade_bark(B, T_)
    return finish(a, steps=1), (w // 2, h // 2)


# ---------------------------------------------------------------- grass: hand-pixelled tufts
# Every tuft is a literal pixel grid. Digits are tones in the species' own ramp (1 the dark core at the
# root .. 5 a lit tip); a b c are the wisp-grass seed plumes, p q r the ashsedge seed spikes.
GRASS_ART = {
    'hushblade_s': ('Hushblade', [
        '...........3.....',
        '....5......3.....',
        '....5.....32.....',
        '3...43....32..5..',
        '.3..43....32.5..3',
        '.32..43...3243.3.',
        '..32.43...324332.',
        '...3243..324332..',
        '..321432.32432...',
        '...32432.343221..',
        '...32321.24321...',
        '...21321.23211...',
    ]),
    'hushblade_m': ('Hushblade', [
        '...........3.............',
        '...........3.............',
        '..........32......3......',
        '.....5....32......3......',
        '......5...32.....32.....3',
        '3....43...32.....325...3.',
        '.3....43..32....325...32.',
        '.32...43...32...343..32..',
        '..32...43..32...343.32...',
        '...325.43..32..343.32....',
        '....32543..32..43..32....',
        '.....34343321..43.32.....',
        '.....32432321.43212......',
        '.....32443321.432321.....',
        '.....321432214321321.....',
        '......3244321432121......',
        '......2134321321111......',
        '......2133211321111......',
    ]),
    'hushblade_l': ('Hushblade', [
        '..............3...................',
        '..............3...................',
        '.............32...................',
        '.............32.........3.........',
        '.............32.........3.........',
        '.......5......32.......32.........',
        '........5.....32.......32........3',
        '3......43.....32.......32.......3.',
        '.3......43....32......32....5..32.',
        '.32.....43....32......32...5..32..',
        '..32.....43...32..5...32..43.32...',
        '...32....43...32..5..32..43.32....',
        '....32....43..32..43.32..43.32....',
        '.....35...43..32..43.32.43.32.....',
        '.....325..43..32..43.3243.32......',
        '......343..43.32..433243.32.5.....',
        '.......343.43.32143.3243.325......',
        '.......3243.4332143.343.3243......',
        '........32433232143.343.343.......',
        '.......321.43232143.432343........',
        '........321443321432432431........',
        '........321.43221432434321........',
        '.........3214322143234321.........',
        '.........2113432143243211.........',
        '.........2113321132132111.........',
        '.........2113321132132111.........',
    ]),
    'wispgrass_s': ('Wisp-grass', [
        '.....aa.......',
        '....abba......',
        '....cbb......3',
        '3...cb3.....3.',
        '.3..c43....32.',
        '.32...43..32.5',
        '..32..43..325.',
        '...32.43.3243.',
        '...32.43.343..',
        '....3243343...',
        '....323243....',
        '....213232....',
    ]),
    'wispgrass_m': ('Wisp-grass', [
        '.................aa.....',
        '......aa........abba....',
        '.....abba.......3bbc....',
        '.....cbb3.......32bc....',
        '.....cb43.......32.c...3',
        '3....c.43......32.....3.',
        '.3......43.....32....32.',
        '.32.....43.....32...32..',
        '..32....43.....32..32...',
        '...32....43...32..325...',
        '....35...43...32.325....',
        '.....35..43...32.343....',
        '......43.43...32343.....',
        '......34343...3243......',
        '.......34343.3243.......',
        '.......32433.3432.......',
        '........3432.432........',
        '........2143.321........',
        '........2132.321........',
    ]),
    'wispgrass_l': ('Wisp-grass', [
        '........................aa......',
        '........aa.............abba.....',
        '.......abba............4bbc.....',
        '.......cbb2............43bc.....',
        '.......cb32.....aa.....43.c.....',
        '.......c..32...abba...43........',
        '..........32....bbc...43........',
        '3.........32....4bc...43.......3',
        '.3.........32...43c..43.......3.',
        '.32........32...43...43......32.',
        '..32.......32...43...43.....32..',
        '...32......32...43..43.....32...',
        '....32......32..43..43....32....',
        '.....32.....32..43..43...32.....',
        '......35....32..43..43..325.....',
        '......325....32.43.43...35......',
        '.......343...32.43.43..343......',
        '........343..32.43.43.343.......',
        '.........343.32.43.43343........',
        '.........324332.43.4343.........',
        '..........324332434343..........',
        '..........324332434343..........',
        '..........32.432434432..........',
        '...........21.4332431...........',
        '...........21.3232321...........',
        '...........21.3232321...........',
    ]),
    'ashsedge_s': ('Ashsedge', [
        '.........p.......',
        '........pq.......',
        '.........qr......',
        '........pq.......',
        '.........qr......',
        '.........r.......',
        '.........2.......',
        '.........2......3',
        '3........2.....3.',
        '.3.5.....2....32.',
        '.32.5...2....35..',
        '..343...2....52..',
        '...343..2...43...',
        '...3243.2..43....',
        '...3432.2.4321...',
        '....34322.432....',
        '....243224321....',
        '....232123211....',
    ]),
    'ashsedge_m': ('Ashsedge', [
        '..............p..........',
        '.............pq..........',
        '..............qr.........',
        '........p....pq..........',
        '.......pq.....qr.........',
        '........qr....r..........',
        '.......pq.....2..........',
        '........qr....2..........',
        '........r3....2..........',
        '........232..2..........3',
        '3........22..2.........3.',
        '.3.......22..2........32.',
        '.325.....22..2.......52..',
        '..325....232.2......52...',
        '...343....22.2.....43....',
        '....343...22.2....43.....',
        '.....343..22.2...432.....',
        '......3433212...432......',
        '......3433212...4321.....',
        '......3432322..4321......',
        '......3432322..4321......',
        '.......343222.4321.......',
        '.......232122.3211.......',
        '.......232122.3211.......',
    ]),
    'ashsedge_l': ('Ashsedge', [
        '..................p...............',
        '.................pq...............',
        '..................qr..............',
        '.................pq...............',
        '...........p......qr..............',
        '..........pq......r...............',
        '...........qr.....2....p..........',
        '..........pq......2...pq..........',
        '..........3qr.....2....qr.........',
        '..........3r......2...pq..........',
        '..........32.....2.....qr.........',
        '..........322....2....3r.........3',
        '3.........322....2....32........3.',
        '.3.........32....2....22.......32.',
        '.32........32....2...32.......32..',
        '..32.......322...2...22......32...',
        '...52......322...2...22.....35....',
        '....52......32...2..32.....35.....',
        '....43......32...2..22....343.....',
        '.....43.....32.5.2..22...343......',
        '......43....3225.2.232..343.......',
        '.......43....3232..22...43........',
        '........43..32232..22..43.........',
        '........343.32232.2321431.........',
        '........324332242.2324321.........',
        '.........43232242.232432..........',
        '.........34323422.224321..........',
        '.........343234222324321..........',
        '..........2432422224321...........',
        '..........2321322223211...........',
        '..........2321322223211...........',
    ]),
    'curlgrass_s': ('Curlgrass', [
        '.........44........',
        '........5..3....33.',
        '.33.....5..3...3..2',
        '2..3...43.....3....',
        '....3..43.....3244.',
        '....32..43...325..3',
        '....32..43..325....',
        '.....32.43..343....',
        '.....32.43.343.....',
        '......3232.43......',
        '......2132.32......',
    ]),
    'curlgrass_m': ('Curlgrass', [
        '...............33........',
        '..............3..2.......',
        '..............3..2.......',
        '......44......32......33.',
        '.33..3..5....32......3..2',
        '2..3.3..5....32.....3...2',
        '2...32..43...32....32....',
        '....32..43...32....3244..',
        '....32..43...32...325..3.',
        '...4432..43..32...35...3.',
        '..3..532.43..32..343.....',
        '......52.43.32..343......',
        '......43243.32..43.......',
        '.......43.4332.432.......',
        '........434332.43........',
        '........243221431........',
        '........232221321........',
    ]),
    'curlgrass_l': ('Curlgrass', [
        '............33...................',
        '...........2..3..................',
        '...........2..3..................',
        '...........1.32........44........',
        '.............32.......5..3....33.',
        '.33...........32......5..3...3..2',
        '2..3..........32.....43..2..3...2',
        '2...3.44......32.....43....32...1',
        '1...33..5.....32.....43....32....',
        '.....32..5....32....43....32.....',
        '.....32.43....32....43...32......',
        '......32.43...32....43..32..44...',
        '.......3243...32....43..32.5..3..',
        '....44.32.43..32...43..32.5...3..',
        '...3..5.32.43..32..43..3243......',
        '...3...5.3243..32..43.3243.......',
        '.......433243..32..43.343........',
        '........433243.32..43343.........',
        '.........43243.32.43.43..........',
        '..........4343.32.43432..........',
        '...........434321.3243...........',
        '...........243221.3321...........',
        '...........232221.3321...........',
    ]),
}
GRASS_LEGEND = {
    'Hushblade': {str(i): f'ashmoss{i + 1}' for i in range(1, 6)},
    'Wisp-grass': {**{str(i): f'mist{i - 1}' for i in range(1, 6)}, 'a': 'silroot4', 'b': 'silroot3', 'c': 'silroot2'},
    'Ashsedge': {**{str(i): f'ashleaf{i}' for i in range(1, 6)}, 'p': 'ashsoil5', 'q': 'ashsoil3', 'r': 'ashsoil2'},
    'Curlgrass': {str(i): f'ash{i + 1}' for i in range(1, 6)},
}


def grid_rgba(rows, legend, pad=(2, 6)):
    """a literal pixel grid -> RGBA, with room round it for the outline and the sway"""
    h, w = len(rows), max(len(r) for r in rows)
    px, py = pad
    a = np.zeros((h + py + 2, w + 2 * px, 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch not in '. ':
                a[py + y, px + x] = (*C(legend[ch]), 255)
    return a


def finish_thin(a):
    """outline like every Ashwood sprite, but a one-pixel stem keeps only its dark-side outline, so the
    line does not swallow it"""
    orig = a[..., 3] > 0
    out = finish(a)
    h, w = orig.shape
    L = np.zeros_like(orig)
    R_ = np.zeros_like(orig)
    L[:, 1:] = orig[:, :-1]
    R_[:, :-1] = orig[:, 1:]
    U_ = np.zeros_like(orig)
    D_ = np.zeros_like(orig)
    U_[1:] = orig[:-1]
    D_[:-1] = orig[1:]
    thin_v = orig & ~L & ~R_ & (U_ | D_)                     # part of a one-pixel-wide upright stem
    ys, xs = np.nonzero(thin_v)
    for y, x in zip(ys, xs):
        if x - 1 >= 0 and not orig[y, x - 1]:
            out[y, x - 1] = 0                                 # no outline on its lit (left) side
    return out


def pose_frames(base, amp, nf=F_PLANT, phase=0.0, root_rows=2):
    """the wind's key poses for a hand-pixelled plant: rows shifted sideways, more toward the top
    (nothing below the root rows moves), redrawn each frame with its outline"""
    al = base[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top, bot = ys.min(), ys.max()
    hgt = max(1, bot - top - root_rows)
    out = []
    for f in range(nf):
        t = 2 * math.pi * f / nf + phase
        fr = np.zeros_like(base)
        for y in range(base.shape[0]):
            k = np.clip((bot - root_rows - y) / hgt, 0, 1) ** 1.5
            sh = int(round(amp * k * (math.sin(t) + 0.25 * math.sin(2 * t + 1.1))))
            if sh > 0:
                fr[y, sh:] = base[y, :-sh]
            elif sh < 0:
                fr[y, :sh] = base[y, -sh:]
            else:
                fr[y] = base[y]
        out.append(finish_thin(fr))
    return out


def grass_tuft(name, mirror=False):
    """one hand-pixelled tuft from GRASS_ART, its frames and anchor (the middle of its root)"""
    sp, rows = GRASS_ART[name]
    rows = [r[::-1] for r in rows] if mirror else list(rows)
    base = grid_rgba(rows, GRASS_LEGEND[sp])
    if mirror:                                                # re-light: the lit side must stay on the left
        base = relight_mirror(base)
    hgt = len(rows)
    frames = pose_frames(base, 1 if hgt < 14 else 2, phase=hash(name) % 7 * 0.4)
    al = base[..., 3] > 0
    ys, xs = np.nonzero(al)
    bot = ys.max()
    root = xs[ys == bot]
    return sp, frames, (int(root.mean()), int(bot))


def relight_mirror(a):
    """after a left-right mirror, swap each pixel's lit/shaded role within its blade: a pixel that was the
    right (dark) edge of a run becomes the left (lit) one"""
    out = a.copy()
    al = a[..., 3] > 0
    h, w = al.shape
    for y in range(h):
        x = 0
        while x < w:
            if not al[y, x]:
                x += 1
                continue
            x1 = x
            while x1 < w and al[y, x1]:
                x1 += 1
            seg = a[y, x:x1].copy()
            out[y, x:x1] = seg[::-1]
            x = x1
    return out


# ---------------------------------------------------------------- ferns and flowers: hand-pixelled sprites
# Each is a literal pixel grid with its own legend (letter -> palette colour) and the root it grows from.
PLANT_ART = {
    'hushfern_0': ('Hush-fern', 'ferns', (20, 34), {'a': 'ashmoss5', 'b': 'ashmoss3', 'c': 'ashmoss4', 'd': 'ashmoss6', 'e': 'ashmoss2', 'f': 'ashmoss1'}, [
        '............aaa..........................',
        '...........b...a.........................',
        '...........b.c.a.........................',
        '............b.a.....aaa..................',
        '...........c.......a...b.................',
        '...........cc......a.c.b.................',
        '.aaa........a.......a.b..................',
        'b...a.......a.........ab.............aaa.',
        'b.c.a........a........a.......aaa...a...b',
        '.b.a.........c........a......a...b..a.c.b',
        'cccc.........cc.ad....a......a.c.b...a.b.',
        '....cc...c....cacb....a.......a.b...aaaab',
        '......bbcbe...ccb.da.c........aaabaa.....',
        '.......bbbe...cc..bcac......aa..fc.......',
        '........bb..dd.c...bca.da..acb.aa........',
        '.........bbdaaac..dd.a.bca.ccaa..........',
        '........aabbcc.ccdacaa..bcaafa.bc........',
        '.......acccbb.accac.a.dd..afa..ebc.......',
        '........bb..bbcbcdd.aaaadaadda..eb.......',
        '.............bb.ccadddccaaaaada..........',
        '...........aabddcccacadcafaccb...........',
        '..........accdaaacaddcaaaf...............',
        '...........bb.cc.cdacacaa................',
        '...............bdcecac.adda..............',
        '...............bbcbaecaaaada.............',
        '..............caabbcabceccb..............',
        '.............cacccbbccbf.................',
        '..............ebbbceace..................',
        '.................ccbccecc................',
        '.................ebecbfaac...............',
        '..................bebeccca...............',
        '..................eebf.bb................',
        '..................fbef...................',
        '...................be....................',
        '...................bf....................',
    ]),
    'hushfern_1': ('Hush-fern', 'ferns', (26, 42), {'a': 'ashmoss5', 'b': 'ashmoss3', 'c': 'ashmoss4', 'd': 'ashmoss6', 'e': 'ashmoss2', 'f': 'ashmoss1'}, [
        '......................aaa............................',
        '.....................b...a...........................',
        '.....................b.c.a...........................',
        '......................b.a....aaa.....................',
        '.....................a......a...b....................',
        '.....................a......a.c.b....................',
        '.....................aa......a.b.....................',
        '......................a........ab....................',
        '......................a........a.....................',
        '......................a........a.....................',
        '.aaa.......aaa.........a.......a.....................',
        'b...a.....b...a........c.......a.......aaa.......aaa.',
        'b.c.a.....b.c.a........c......a.......a...b.....a...b',
        '.b.a.......b.a.........a......c.......a.c.b.....a.c.b',
        'cccccc....cc........ac.a..da..c........a.b.......a.b.',
        '......cb..ccc.......ebca..bca.c.........aab...aaaaaab',
        '........bbcbc........eba.adbcaa.......ca....ca.......',
        '.........bbb.c.........aacb..a.......cae..cc.........',
        '..........bb..b........acb...a.......abe.aa..........',
        '..........cbbabb...ada.a.....a.aa...c.baa............',
        '.........cbbbbcbb.acbcaa.dd.aaccca.ac.aa.............',
        '..........ee.bb.bbcb.bca.cadaddbb.aaaaaaa............',
        '..............bb.b.....aa.caacad..acccacca...........',
        '.............aabdbb.adddaacba.ca.a.abb.bb............',
        '............accdaabbcdacacb.a.ddaafa.................',
        '.............bb.ccfbbacadd.aaaaaaddaa................',
        '.................bbbbbcacaddddcaaaadca...............',
        '..................bfbcbcacacadaafccbb................',
        '................aaddcc.cddcacaaaf....................',
        '...............acdaaaccdacbbaaafe....................',
        '............d...bbccbcbaceebcaaddc...................',
        '...........dac......bfbdadab.baaadc..................',
        '.aaa.......dac...d...bcbcbcaabfcce...................',
        'b...abbb....a...daccaabbbcbccef......................',
        'b.cccbbbbbbbbb..dacacccbefadbd.......................',
        'cc.a...ac...bbbbba.ebbacbaccbbcc.....................',
        'b.....acb....dabbbb..accbcbceaabc....................',
        '......cb....dac..ebbbacbefbeccca.....................',
        '............ac.....bbbcebebefbb......................',
        '..................ac.beebebf.........................',
        '.................acb..eeeeef.........................',
        '.................cb....feee..........................',
        '.........................ef..........................',
    ]),
    'ghostlace_fern': ('Ghost-lace Fern', 'ferns', (36, 33), {'a': 'ashleaf5', 'b': 'ashleaf4', 'c': 'ashleaf3', 'd': 'ashleaf6', 'e': 'ashleaf2', 'f': 'ashleaf1'}, [
        '..............................................a.........................',
        '..............................b..............abc........................',
        '..............................ba..ba.........abcdd......................',
        '...............................a.bce..........bdd.......................',
        '.............b.................a.ce...........da........................',
        '......ab....bce......a..........a.......da..adbba......b......ba........',
        '......ecb...bce...b.abc......bb.b.ba....cba.a.cc......bce....bce........',
        '.......ec....c...baaabc.....bcccbbce.....cba.......b..bce....ce.........',
        '....bbbbbbbbcccc.bceaa.a.a...ee.bce.......dd......bce..cabbbaaaaaaaa....',
        '....b....bc.....ccc.aaababc.....b.....dd..d.aa.a..bceaaa...cb..cb..a....',
        '........bce...bc..cabbbbabc...bbbb....bad.dbbbabc..aaa.....ecb.ecb......',
        '........ce...bce....cccbbba..bcccb.ad..bad..ccabcaaa..cb....ec..ec......',
        '.............ce...bc.acc.bbcd.ee.babc....d.....baa....ecb...............',
        '.................bceabbaaabdab...bbc.dd.dddd...aaba....ec...............',
        '.................ce..cabbbbbab...b...baddaaadaaaacba....................',
        '................d......cc.fbb.aa.b....bad.bbaabbbacb....................',
        '........da.....dab...d...aafbbbbbbb.ad.dd..aa..cc....d......ad..........',
        '...da...cba....dab..dab.abbddbbccddabc.dd..aa...d...dab....abc...ad.....',
        '...cba...cbbbb..a...dab..ddaaabddabdd.ad.ddaaa.dab..dab....bc...abc.....',
        '....cb.bbbbbbbbbbbb..a..dabbbcbbabbbadedaaadabadab...a..ddddd...bc...ad.',
        '....aaa..b.ab.....bbbb..dabbbddbbbb.baddcbbabc..a.ddddddddddddaaa...abc.',
        '..aaa...abcbc...da...bbbbabcdaaaacaadeddfc.abc.ddddd....ad...ba.adddbc..',
        'aaaabc..abcc...dab...dabbbbeabbfaaabcbb.bebbbdddd...ad..bad..cba.b.ddd..',
        '...abc...c.....ab...dab..bbbabccbbbceabfaaccdddad...bad..ba...cbabc..ddd',
        '....c...............ab...abbbbbcfbcbaacabcaaca.bad...ba.........abc.....',
        '........................abc.bbcaaabcbacabaacbba.ba...............c......',
        '........................bc..abbbbabfadfeaac.cc..........................',
        '...........................abbbbccbabcfaacb.............................',
        '............................cc.ccfbeccbbeaa.............................',
        '................................ccbceebcbbba............................',
        '.................................cccebc..cc.............................',
        '.................................cccbce.................................',
        '..................................ccce..................................',
        '...................................ce...................................',
    ]),
    'wraithtongue_fern': ('Wraith-tongue Fern', 'ferns', (20, 29), {'a': 'ashmoss5', 'b': 'ashmoss4', 'c': 'ashmoss3', 'd': 'ashmoss2', 'e': 'ashmoss6', 'f': 'ashmoss1'}, [
        '........................ab..............',
        '.......................abc..............',
        '......................abc...............',
        '.....................aac................',
        '.....................ab.................',
        '.....................bd.................',
        '.aaaa............ea.bcd.................',
        '.bbbbaab.........eb.acd.................',
        '....cbbcc.......eab.bc..........baaaaaaa',
        '.....eeeefc.....ea.abd........abbcbbbbbb',
        '.....aaaaeeb....ea.acd.......aacdd......',
        '........babbbb..ab.acd......abcd........',
        '..........cbbbb.ab.acd.....abcd.........',
        '...........fbbbcabcfcd....abcdaae.......',
        '...........cbbbbabbfcd...abceeaaeeeee...',
        '............fbbbbbbfc...abeeabbcbbbaa...',
        '.............fbbbabcf..aaeebbc..........',
        '.............cbbbbbbf..aeabcc...........',
        '..............fbbbbbf.aeebcc............',
        '..............cbbbabcfeebcc.............',
        '...............fabbbceebbc..............',
        '...............cabbbceabc...............',
        '................babbbabbc...............',
        '....aaeaaaaaaab.babbbabc................',
        '..eebbbbbbbbbaaababbaabc................',
        'eeaabc...cccbbbbbbbcbcbc................',
        'abb..........cbbbbbcbcd.................',
        '...............bbcbcccd.................',
        '................ccbcccd.................',
        '.................dbbcdd.................',
        '..................dccd..................',
        '...................bd...................',
    ]),
    'crownfern': ('Crown-fern', 'ferns', (33, 44), {'a': 'ashmoss5', 'b': 'ashmoss4', 'c': 'ashmoss3', 'd': 'ashmoss6', 'e': 'ashmoss2', 'f': 'ashmoss1'}, [
        '........................................a..............................',
        '.......................................abc.....d.......................',
        '.......................................abc....aac......................',
        '........................................ba....abc......ad..............',
        '..............da...da............dd....ba.....abc.....aba...ad.........',
        '.........ab...aba..aba......b....dad..aaddd...abc....abc...aba.........',
        '.........bcb...cba..cba....bce....bad.aaaaaad..b.....bc...abc..........',
        '..........ecb...cb...cb....bce...b.baaa.bbbb.bbaaaaaaaaaaabc.....ba....',
        '...........ec...cccccccccbbbb...bce..a.ad.cbbccea..ba...aaabb...bce....',
        '.....ab......ccccccb...bceecccbcbce..cabccbcecb....cbaa.cbaacbb.ce.....',
        '.....ecb..ccc..baabc.bbcda....dace..bcbccef.adcb..ddcbb..cbbce.cc......',
        '......ec.cc...abcbcddcceaba..bcbaeeecefefcbabcec.dad.cb...cbce..cc.....',
        '.......cc.c...abcc.dade..cbabceccccccccccccbc...dab.....dd.bce...cb.bb.',
        '......bc.bce..ddc...bad...cbbbbceeeeeeeeeecbbb..ab.....dad..ce..bcebccb',
        '.bb..bc..bce..dad....ba.ccbcceeb...ff....baeeccabb....dab...ad..bce.be.',
        'bccbbbce..e....bad...ccccc....abc..aa....cba.b..bbbbb.ab...aba...e..cb.',
        '.ebb.bce........ba.cccc.dab...abc..a......cbabc...a.bbb...abc......bceb',
        '.bb...e...da.....ccca...dab....c..aa........abc..dab...bb.bc.......bce.',
        '..........cba..cc..dab..dab.......bb........abc..dab...a.bc.........e..',
        '...........cb.cc...dab...ab.......bb.........bc..dab..dab.cc...........',
        '............ccabc..dab...b........a..........c....ab..dab..cc..........',
        '...........cc.abc...ab............b...............b...dab..bcb.aa......',
        '.......aa.bb..abc...b.............c....................ab.abcbbbba.....',
        '......abbbbbc..bc.................c....................b..abc.bbc......',
        '.......cbbabc..c..................c........................c...b.......',
        '.......b...c.....................bc............................bb......',
        '.................................ac...........................abc......',
        '.................................ac...........................abc......',
        '.................................ac............................c.......',
        '.................................ac....................................',
        '.................................ae....................................',
        '.................................be....................................',
        '.................................be....................................',
        '.................................be....................................',
        '.................................be....................................',
        '.....................cc..........ce....................................',
        '....................cccc.........ce....................................',
        '...................ccaacc.......bc.....................................',
        '....................ba..bb......bc.....................................',
        '........................bb......ce..........aac........................',
        '.........................c......ce.........aaab........................',
        '.........................c......ce.........b...........................',
        '.........................cf.....ce.........c...........................',
        '.........................ce.....ce........cc...........................',
        '.........................ce.....ce........cf...........................',
    ]),
    'moonlily_0': ('Moon-lily', 'flowers', (15, 37), {'a': 'ashmoss4', 'b': 'ashmoss3', 'c': 'mist4', 'd': 'mist5', 'e': 'mist6', 'f': 'mist3', 'g': 'spirit3', 'h': 'ashmoss5', 'i': 'ashmoss6', 'j': 'ashmoss1', 'k': 'ashmoss2'}, [
        '....a..........................',
        '...aaaaa.......................',
        '..aa....bb.....................',
        '..a......bb....................',
        '..b.......b....................',
        '.cde.......a...................',
        'fcdde......a...................',
        'fcccd......aa..................',
        'fcgcd.......a..................',
        'fg.gf.......a..................',
        '............a...........hh.....',
        '............aa........aahha....',
        '............aa..hi...h.....a...',
        '.............a.hah..h......a...',
        '.............ahab..hh.......b..',
        '.............aab...h.......edc.',
        '.............a....hh......eddcf',
        '.............aa...h.hi....dcccf',
        '.............hh...hhah....dcgcf',
        '..........ih.hh..hhab.....fg.gf',
        '..........hahhh..hab...........',
        '...........bahh..h.............',
        '............bab.hh.............',
        '............hab.hh.............',
        '.............bbhh..............',
        '..............bah..............',
        '..............bjb..............',
        '..............ajb..............',
        '..............akj..............',
        '...hhhaa......akj..............',
        '......aaaa....bjj.........i....',
        '........aaa...bjj...ihiihii....',
        '.........aaa..bj..iiab.........',
        '..........aaaabj.ihab..........',
        '...........aaabjkha............',
        '............abbkka.............',
        '.............bbkkk.............',
        '.............bbkk..............',
        '..............kk...............',
    ]),
    'moonlily_1': ('Moon-lily', 'flowers', (14, 43), {'a': 'ashmoss4', 'b': 'ashmoss3', 'c': 'mist6', 'd': 'mist5', 'e': 'mist4', 'f': 'mist3', 'g': 'spirit3', 'h': 'ashmoss5', 'i': 'ashmoss6', 'j': 'ashmoss2', 'k': 'ashmoss1'}, [
        '....a.....................',
        '...aaaaa..................',
        '..aa....a.................',
        '..a......b................',
        '..b......a................',
        '.cde......a...............',
        'cddef.....a...............',
        'deeef.....a...............',
        'degef.....aa..............',
        'fg.gf......a..............',
        '...........a..............',
        '...........a..............',
        '...........aa.............',
        '...........aa.............',
        '............a.............',
        '............a.............',
        '............a..hi.........',
        '............a.hah.........',
        '............hhab..........',
        '............hhb...........',
        '............hh............',
        '............hh............',
        '............hh............',
        '.........ih.hh............',
        '.........hah.h............',
        '..........bahh............',
        '...........bab............',
        '.............b............',
        '.............b............',
        '.............b............',
        '.............b............',
        '.............a............',
        '.............aj...........',
        '.............aj...........',
        '.............aj...........',
        '.............bk......ihiii',
        '..h..........bk....ihii...',
        '..hhaaaha....bk...iab.....',
        '.......aaaa..bk..iab......',
        '........baaa.bkjhab.......',
        '..........aaabjjab........',
        '...........abbjjb.........',
        '...........jbbjj..........',
        '............bbjj..........',
        '.............jj...........',
    ]),
    'spiritbell_0': ('Spirit-bell', 'flowers', (17, 31), {'a': 'ashmoss5', 'b': 'ashmoss4', 'c': 'ashmoss2', 'd': 'spirit4', 'e': 'spirit3', 'f': 'spirit2', 'g': 'spirit5', 'h': 'ashmoss3', 'i': 'ashmoss6', 'j': 'ashmoss1'}, [
        '................................aaaabbb..........',
        '............................aaaac.....caaa.......',
        '...........................aa..def...def.ab......',
        '.........................aa....def...def..bb.....',
        '........................aac....g.g...g.g....b....',
        '.......................aadef................cb...',
        '.......................a.def...............defb..',
        '......................aa.g.g...............def...',
        '.....................aa....................g.g.c.',
        '.....................a........................def',
        '....bbh.............aa........................def',
        '..bbb..hh...........aai.......................g.g',
        '.bb.c...hh.........aaba..........................',
        '...def..chh........bbh...........................',
        '.c.def.defhh......ahh............................',
        'defg.g.def.hh.....bc.............................',
        'def....g.g..h.....h..............................',
        'g.g.........hh...bh..............................',
        '...........iahh..bh..............................',
        '...........abab..bc..............................',
        '............hbb..bc..............................',
        '.............hbh.bc..............................',
        '..............hh.hc..............................',
        '...............h.c...............................',
        '...............bcj...............................',
        '...............bhj...............................',
        '...............hcj...............................',
        '...............hcj...............................',
        '................cj...............................',
        '................hj...............................',
        '................hc...............................',
        '................hc...............................',
    ]),
    'spiritbell_1': ('Spirit-bell', 'flowers', (31, 31), {'a': 'ashmoss3', 'b': 'ashmoss4', 'c': 'ashmoss2', 'd': 'spirit4', 'e': 'spirit3', 'f': 'spirit2', 'g': 'spirit5', 'h': 'ashmoss5', 'i': 'ashmoss6', 'j': 'ashmoss1'}, [
        '.........aaaaaaa.................................',
        '......bbbc.....caaaa.............................',
        '.....bb.def...def..aa............................',
        '....bb..def...def....aa..........................',
        '...b....g.g...g.g....caa.........................',
        '..bc................defaa........................',
        '.bdef...............def.a........................',
        '..def...............g.g.aa.......................',
        '.cg.g....................aa......................',
        'def.......................a......................',
        'def.......................ab.............bhh.....',
        'g.g........................b....hi.....hb..hhh...',
        '...........................bb..hbh....hh...c.hh..',
        '............................a.hba....hhc..def....',
        '............................bcba....hhdef.def..c.',
        '............................aa.....hh.def.g.g.def',
        '.............................a.....h..g.g.....def',
        '.............................bc...hh..........g.g',
        '............................ihc..hh..............',
        '............................hbh..hh..............',
        '.............................abh.h...............',
        '.............................babhc...............',
        '.............................ac.bc...............',
        '..............................c.a................',
        '..............................cba................',
        '..............................aba................',
        '..............................aaj................',
        '..............................aaj................',
        '..............................ac.................',
        '..............................ac.................',
        '..............................ac.................',
        '..............................aj.................',
    ]),
    'gloamthistle_0': ('Gloam-thistle', 'flowers', (11, 42), {'a': 'silroot4', 'b': 'spirit3', 'c': 'spirit2', 'd': 'ashmoss4', 'e': 'ashmoss2', 'f': 'ashmoss5', 'g': 'ashmoss6', 'h': 'ashmoss3', 'i': 'ashmoss1'}, [
        '.......a.a.a...........',
        '........aab............',
        '.......abbcb...........',
        '........bcc............',
        '.......d.d.e...........',
        '........dde............',
        '........fe.............',
        '........ff.............',
        '.........f.............',
        '.........f.............',
        '.........f........a.a.a',
        '.........ff........aab.',
        '.........dd.......abbcb',
        '.........dd........bcc.',
        '.........dd.......d.d.e',
        '......gf..d........dde.',
        'a.a.a.fdf.h........fe..',
        '.aab...hdfh........f...',
        'abbcb...hdde......ff...',
        '.bcc......de......f....',
        'd.d.e.....de.....df....',
        '.dde......dhf....d.....',
        '.dd.......dhdf..dd.....',
        '..dd......dhhdfgde.....',
        '...dd.....dh.fdfh......',
        '..fdh.....dhfdhde......',
        '..dhhh....dhdh.h.......',
        '...ehhh...dh..dhfg.....',
        '....ehhgf.dh..dedf.....',
        '......hfdfdhf.hdh......',
        '......hhhddhddhh.......',
        '.......hghdh.de........',
        '.....fddfddh.de........',
        '.....dhhhhdhih.........',
        '......ehhedhih.........',
        '.......edhdhie.........',
        '........hhheie.........',
        '.........hhei..........',
        '.........dhei..........',
        '.........hhei..........',
        '.........ehei..........',
        '..........he...........',
        '..........he...........',
    ]),
    'gloamthistle_1': ('Gloam-thistle', 'flowers', (11, 42), {'a': 'silroot4', 'b': 'spirit3', 'c': 'spirit2', 'd': 'ashmoss4', 'e': 'ashmoss2', 'f': 'ashmoss5', 'g': 'ashmoss6', 'h': 'ashmoss3', 'i': 'ashmoss1'}, [
        '...........a.a.a.......',
        '............aab........',
        '...........abbcb.......',
        '............bcc........',
        '...........d.d.e.......',
        '............dde........',
        '............fe.........',
        '............ff.........',
        '............f..........',
        '............f..........',
        'a.a.a.......f..........',
        '.aab.......ff..........',
        'abbcb......dd..........',
        '.bcc.......dd..........',
        'd.d.e......dd..........',
        '.dde...gf..d...........',
        '.ff....fdf.h......a.a.a',
        '..f.....hdfh.......aab.',
        '..ff.....hdh......abbcb',
        '...f......dh.......bcc.',
        '...fd.....dh......d.d.e',
        '..gfd.....dh.......dde.',
        '..fddd....de.......fe..',
        '...hhh....de.fg...ff...',
        '....hhe...defdf..ff....',
        '.....hh...dedh...d.....',
        '......h...dehd..dd.....',
        '......dh..deghddh......',
        '......gf..defehde......',
        '......fdffde..dhdf.....',
        '.......hdfde..dehd.....',
        '.....gfdhdde.dhhe......',
        '.....fdhhdde.dee.......',
        '......hdhede.de........',
        '.......hdhdhih.........',
        '........dhdhih.........',
        '........hhheie.........',
        '.........dhei..........',
        '.........hhei..........',
        '.........hhei..........',
        '.........ehei..........',
        '..........he...........',
        '..........he...........',
    ]),
    'ashlily_0': ('Ash-lily', 'flowers', (5, 40), {'a': 'ashmoss5', 'b': 'ashmoss2', 'c': 'ashleaf5', 'd': 'ashleaf4', 'e': 'ashleaf3', 'f': 'ashleaf6', 'g': 'spirit1', 'h': 'ashmoss4', 'i': 'ashmoss6', 'j': 'ashmoss3', 'k': 'ashmoss1'}, [
        '..........ab...',
        '.........acde..',
        '........acfdde.',
        '.......acc.g.ee',
        '.......ac..g..e',
        '....b..a..g.g..',
        '...edch........',
        '..eddfc........',
        '.ee.g.cc.......',
        '.e..g.ac.......',
        '...g.ga.ai.....',
        '.....a.aha.....',
        '.....aahj......',
        '.....ahj.......',
        '.....a.........',
        '.....a.........',
        'ia...a.........',
        'aha.aa.........',
        '.jhaaa.........',
        '..jhaa.........',
        '....aa.........',
        '....aa.........',
        '....aa.ai......',
        '....aaaha......',
        '....aahj.......',
        '....aaj........',
        '....hb.........',
        'ia..hb.........',
        'aha.hb.........',
        '.jhahb.........',
        '..jhhb.........',
        '....hb.........',
        '....hb.........',
        '....jk.........',
        '....jk.........',
        '....jb.........',
        '....jb.........',
        '....jb.........',
        '....jb.........',
        '....jb.........',
        '....jb.........',
    ]),
    'ashlily_1': ('Ash-lily', 'flowers', (9, 40), {'a': 'ashmoss2', 'b': 'ashleaf5', 'c': 'ashleaf4', 'd': 'ashleaf3', 'e': 'ashleaf6', 'f': 'spirit1', 'g': 'ashmoss5', 'h': 'ashmoss4', 'i': 'ashmoss6', 'j': 'ashmoss3'}, [
        '...a..........',
        '..bcd.........',
        '.beccd........',
        'bb.f.dd.......',
        'b..f..d.......',
        '..faf.g.......',
        '..dcb..h......',
        '.dcceb.h......',
        'dd.f.bbh......',
        'd..f..bh......',
        '..f.f..hh..gi.',
        '........h.ghg.',
        '........hghj..',
        '........ghj...',
        '........g.....',
        '........g.....',
        '.....ig.g.....',
        '.....ghggg....',
        '......jhgg....',
        '.......jgg....',
        '........gg....',
        '........gg....',
        '........gg..gi',
        '........gg.ghg',
        '........ggghj.',
        '........gghj..',
        '........hj....',
        '.....ig.hj....',
        '.....ghghj....',
        '......jhhj....',
        '.......jhj....',
        '........hj....',
        '........hj....',
        '........ja....',
        '........ja....',
        '........ja....',
        '........ja....',
        '........ja....',
        '........ja....',
        '........ja....',
        '........ja....',
    ]),
    'candlespire_0': ('Candle-spire', 'flowers', (13, 55), {'a': 'ashleaf4', 'b': 'ashmoss5', 'c': 'ashleaf3', 'd': 'ashmoss4', 'e': 'ashleaf5', 'f': 'spirit1', 'g': 'ashmoss3', 'h': 'ashmoss2', 'i': 'ashmoss1', 'j': 'ashmoss6'}, [
        '.................a........',
        '...............b.ac.......',
        '...............b..........',
        '...............ba.........',
        '...............bac........',
        '..............bb..........',
        '..............b...........',
        '..............ba..........',
        '..............bac.........',
        '..............b...........',
        '..............b...........',
        '.............dd...........',
        '.............dea..........',
        '.............deac.........',
        '.............d.fc.........',
        '.............d............',
        '.............dea..........',
        '.............deac.........',
        '............dd.fc.........',
        '............dd............',
        '............d.............',
        '............dea...........',
        '............deac..........',
        '............d.fc..........',
        '............d.............',
        '............dea...........',
        '............deac..........',
        '...........dd.fc..........',
        '...........dd.............',
        '...........ddea...........',
        '...........ddeac..........',
        '...........dd.fc..........',
        '...........dd.............',
        '...........dea............',
        '...........deac...........',
        '...........ddfc...........',
        '...........dd.............',
        '...........ddea...........',
        '...........ddeac..........',
        '...........dd.fc..........',
        '...........dd.............',
        '...........dd.............',
        '...........dd.............',
        '............g.............',
        '.....bb.....g.............',
        '......bdd...g.............',
        '.......ddd..h.............',
        '........ddd.h.............',
        '.........ddgg.............',
        '..........ddgi............',
        'bbbdbbbd..ddgi............',
        'b...gdddbdddgi....jjjbjbjj',
        '.......ddddbgi.bjbddggjbjj',
        '........gddggihbddg.......',
        '.........gdgghhdg.........',
        '...........ghhhh..........',
        '............hh............',
    ]),
    'candlespire_1': ('Candle-spire', 'flowers', (13, 55), {'a': 'ashleaf4', 'b': 'ashmoss5', 'c': 'ashleaf3', 'd': 'ashmoss4', 'e': 'ashleaf5', 'f': 'spirit1', 'g': 'ashmoss6', 'h': 'ashmoss3', 'i': 'ashmoss2'}, [
        '...........a..............',
        '..........bac.............',
        '..........b...............',
        '..........ba..............',
        '..........bac.............',
        '..........bb..............',
        '...........b..............',
        '...........ba.............',
        '...........bac............',
        '...........b..............',
        '...........b..............',
        '...........dd.............',
        '............dea...........',
        '............deac..........',
        '............d.fc..........',
        '............d.............',
        '............dea...........',
        '............deac..........',
        '............ddfc..........',
        '............dd............',
        '.............d............',
        '.............dea..........',
        '.............deac.........',
        '.............d.fc.........',
        '.............d............',
        '.............dea..........',
        '.............deac.........',
        '.............ddfc.........',
        '.............dd...........',
        '.............dea..........',
        '.............deac.........',
        '.............ddfc.........',
        '.............dd...........',
        '.............ddea.........',
        '.............ddeac........',
        '.............dd.fc........',
        '.............dd...........',
        '.............dea..........',
        '.............deac.........',
        '.............ddfc.........',
        '.............dd...........',
        '.............dd...........',
        '.............dd...........',
        '.............d............',
        '.............d.....gg.....',
        '.............h...gbg......',
        '.............i..gdb.......',
        '.............i.gdh........',
        '.............iibh.........',
        '............hiid..........',
        '............hiih..gggbbggg',
        'bbddbbbb....hiihggbdhh...g',
        'bbddhdddbbd.hiibbdh.......',
        '.......hddddhiiddh........',
        '.........ddhhiihh.........',
        '..........ihiii...........',
        '............ii............',
    ]),
    'wraithpipe_0': ('Wraith-pipe', 'flowers', (11, 21), {'a': 'mist5', 'b': 'mist4', 'c': 'mist6', 'd': 'mist3', 'e': 'silroot5', 'f': 'mist2', 'g': 'mist1'}, [
        '.....ab..............',
        '.....abbb............',
        '....bacdbb...........',
        '....bae.bd...........',
        '.....b...d......aaa..',
        '.........bf...abbbca.',
        '.........bf...bf..cab',
        '.........bf...d...eab',
        '.aaaad...bd..bd....b.',
        '.acdddf..bd..bd......',
        'bac..dd..bd..bd......',
        'bae..dd..bd..ab......',
        '.b....bd.bd.abca.....',
        '......bd.bd.bdcab....',
        '......ddfbdbdgeab....',
        '.......bfddbfgfb.....',
        '.......bd.bbfgf......',
        '.......bd.bbfg.......',
        '.......bdgdbdg.......',
        '.......ffgddfg.......',
        '........dfddfg.......',
        '........dfddfg.......',
    ]),
    'wraithpipe_1': ('Wraith-pipe', 'flowers', (8, 21), {'a': 'mist5', 'b': 'mist4', 'c': 'mist6', 'd': 'mist3', 'e': 'silroot5', 'f': 'mist2', 'g': 'mist1'}, [
        '............aa....',
        '..........aabc....',
        '.........abbac....',
        '.........bdbae....',
        'aaa......d..b.....',
        'dbbbb...bd........',
        '.cabd...bd........',
        '.eabd...bd........',
        '..b.bf..bd...baaaa',
        '....bf..bf..bdddac',
        '....bd..bf..bf.bac',
        '....bb..bf..df.bae',
        '....bba.bf.bd...b.',
        '....gcdbdf.bf.....',
        '....bedddfgdf.....',
        '....bdbddfgd......',
        '....ddbdd.bd......',
        '.....bbdd.bf......',
        '.....dbdfgdf......',
        '.....ddffgfg......',
        '.....ddffgf.......',
        '.....ddffgf.......',
    ]),
    'wispclover_0': ('Wisp-clover', 'flowers', (11, 19), {'a': 'silroot5', 'b': 'silroot4', 'c': 'silroot3', 'd': 'silroot2', 'e': 'ashmoss5', 'f': 'ashmoss4', 'g': 'ashmoss6', 'h': 'ashmoss3', 'i': 'ashmoss1', 'j': 'ashmoss2'}, [
        '..............ab...........',
        '.............abcb..........',
        '.....ab......bccd..........',
        '....abcb.....edd...........',
        '....bccd.....e.............',
        '.....ddee.ee.e.............',
        '.....ffegfgf.f.............',
        '......h.fhf..f.............',
        'ee.ee..h.e..ff.............',
        'egfgf..f.e..ff.............',
        '.fhf....fi..f......ee.ee...',
        '..hfhh..fif.f......egfgf...',
        '.....hh.ffi.f.......fhf....',
        '.......hffiff...fffeeh.....',
        '.......hihifj.ff......ee.ee',
        '........hfhfjif.......egfgf',
        '.........fhjih....ffffefhf.',
        '.........ijjifffffff...eh..',
        '..........hjihjf...........',
        '..........hii..............',
    ]),
    'wispclover_1': ('Wisp-clover', 'flowers', (15, 19), {'a': 'silroot5', 'b': 'silroot4', 'c': 'silroot3', 'd': 'silroot2', 'e': 'ashmoss5', 'f': 'ashmoss4', 'g': 'ashmoss6', 'h': 'ashmoss3', 'i': 'ashmoss1', 'j': 'ashmoss2'}, [
        '............ab.............',
        '...........abcb............',
        '...........bccd......ab....',
        '............dd......abcb...',
        '............e.......bccd...',
        '............e..ee.eeedd....',
        '............f..egfgee......',
        '............f...fhff.......',
        '............ff..ehf...ee.ee',
        '............ff..e.f...egfgf',
        '...ee.ee.....f..ff.....fhf.',
        '...egfgf.....f.fff..ffeeh..',
        '....fhf......f.fff.ff......',
        '.....hfhhh...ffiffi........',
        'ee.ee.....hh.fhihif........',
        'egfgf......hhfhfhi.........',
        '.fhfhhhh....hijfj..........',
        '..h...hhhhhffhhji..........',
        '..........hhhjhj...........',
        '.............ihi...........',
    ]),
    'staranemone_0': ('Star-anemone', 'flowers', (16, 20), {'a': 'mist6', 'b': 'mist5', 'c': 'mist4', 'd': 'lamp4', 'e': 'mist3', 'f': 'ashmoss3', 'g': 'ashmoss4', 'h': 'ashmoss6', 'i': 'ashmoss5', 'j': 'ashmoss2', 'k': 'ashmoss1'}, [
        '.........a.a.......................',
        '........abcba......................',
        '.........cdc.......................',
        '........abcbe......................',
        '.........e.e...........a.a.........',
        '...........ff.........abcba........',
        '............g..........cdc.........',
        '............gg........abcbe........',
        '.............ga.a....g.e.e.........',
        '.............abcba..gg.............',
        '.............ggdc..gg..............',
        'hi...........agcbegg..i............',
        'igi...........gge.gg.igf...........',
        '.fgi..........ggggg..igf...........',
        '..fgg.........gfggg...g............',
        '....ggffff....gfgf....ggggii..iih..',
        '.......ig.ff...fgf..gg.....i.gggggi',
        '......igf...ff.jfjkg..........ffff.',
        '......gf.....fjfjkg................',
        '..............jfjk.................',
        '...............fk..................',
    ]),
    'staranemone_1': ('Star-anemone', 'flowers', (12, 20), {'a': 'mist6', 'b': 'mist5', 'c': 'mist4', 'd': 'lamp4', 'e': 'mist3', 'f': 'ashmoss5', 'g': 'ashmoss4', 'h': 'ashmoss3', 'i': 'ashmoss6', 'j': 'ashmoss2', 'k': 'ashmoss1'}, [
        '.................a.a....',
        '................abcba...',
        '.................cdc....',
        '................abcbe...',
        '...a.a..........fe.e....',
        '..abcba........gg.......',
        '...cdc.........g........',
        '..abcbe.......gg........',
        '...e.eh.....a.g.........',
        '......hh...abcba........',
        '.......hh...cgc.........',
        '.....f..hh.abgbe....if..',
        '....fgh.hg..ege.....fgf.',
        '....fgh..ggggg.......hgf',
        '.....g...ggggj........hg',
        'gghhhh....hggj....ggggff',
        'gggggghh..ggh...gg......',
        '..hhhh..hhgjj.gggh......',
        '.........hkjjkggh.......',
        '..........jhjk..........',
        '...........hk...........',
    ]),
    'duskbluebell_0': ('Dusk-bluebell', 'flowers', (14, 29), {'a': 'ashmoss4', 'b': 'ashmoss5', 'c': 'ashmoss2', 'd': 'mistberry4', 'e': 'mistberry3', 'f': 'mistberry2', 'g': 'ashmoss6', 'h': 'ashmoss3', 'i': 'ashmoss1'}, [
        '..........................aaab......',
        '......................bbbba..bbbb...',
        '.....................bb..c....c.aa..',
        '...................bb...def..def.aa.',
        '...................bc...def..def..ca',
        '..................bdef..d.f..d.f.def',
        '.................bbdef...........def',
        '................bb.d.f...........d.f',
        '................bb..................',
        '...............bb...................',
        '...............bb...................',
        '...............b....................',
        '..............bb..........aab.......',
        '........g.....bb........bb...bbb....',
        '........g.....a.......bb.c...c......',
        '........g.....h......bb.def.def.....',
        '........b.....h.....bb..def.def.....',
        '........bb...ah....bb...d.f.d.f.....',
        '........bb...ah...bb................',
        '.........b...ah...bb................',
        '.........ba..ah..bb.................',
        'bbbaa....aa..ah..ac.................',
        '....aaaa..aa.hc..h..................',
        '......haa.aa.hc.ah..................',
        '........aaaaahc.ah...gggbggg........',
        '.........aaaahc.hi.gbag....g........',
        '..........aaahc.cicah...............',
        '...........ahhchcch.................',
        '............hhchcc..................',
        '.............hchi...................',
    ]),
    'duskbluebell_1': ('Dusk-bluebell', 'flowers', (22, 29), {'a': 'ashmoss4', 'b': 'ashmoss3', 'c': 'ashmoss2', 'd': 'mistberry4', 'e': 'mistberry3', 'f': 'mistberry2', 'g': 'ashmoss6', 'h': 'ashmoss5', 'i': 'ashmoss1'}, [
        '......abbb..........................',
        '...aaaa..bbbbb......................',
        '..aa.c....c..bb.....................',
        '.aa.def..def...bb...................',
        'ac..def..def...cb...................',
        'def.d.f..d.f..defb..................',
        'def...........defbb.................',
        'd.f...........d.f.bb................',
        '..................ba................',
        '...................aa...............',
        '...................aa...............',
        '....................a...............',
        '.......abb..........aa..............',
        '....aaa...bb........aa.....g........',
        '......c...c.bb.......b.....g........',
        '.....def.def.bb......b.....g........',
        '.....def.def..bb.....b.....h........',
        '.....d.f.d.f...bb....ac...gg........',
        '................bb...ac...gg........',
        '................ba...ac...g.........',
        '.................ac..ac..ga.........',
        '.................ab..ac..hb....ghggg',
        '..................b..bi.ga..gggg....',
        '..................ac.bi.gb.gab......',
        '........hhhaaah...ab.bicagha........',
        '........h....aaaa.bc.bccbhb.........',
        '...............baacc.bcchb..........',
        '.................acciiccb...........',
        '..................abcicc............',
        '...................bcic.............',
    ]),
}

def plant_sprite(name):
    """a hand-pixelled fern or flower from PLANT_ART: its wind poses (8 frames) and the root it grows from"""
    sp, kind, root, legend, rows = PLANT_ART[name]
    pad = (2, 6)
    base = grid_rgba(rows, legend, pad)
    hgt = len(rows)
    amp = 1 if hgt < 22 else 2
    frames = pose_frames(base, amp, phase=(sum(map(ord, name)) % 9) * 0.5)
    return sp, kind, frames, (root[0] + pad[0], root[1] + pad[1])


# ================================================================ build everything
GRASS_MIRRORS = ['hushblade_m', 'wispgrass_m', 'ashsedge_m', 'curlgrass_m']  # also drawn mirrored


def lighten(a, n=1):
    """one step further into the mist: every colour n steps lighter in its own ramp"""
    return swap(a, {r: (r, n) for r in ('mist', 'ashleaf', 'spirit', 'silroot')})


def build(out=OUT, log=print):
    """Rebuild every Ashwood flora sprite, the contact sheet and the background check into `out`."""
    import shutil
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out, exist_ok=True)
    RECORDS.clear()
    for mk in (heartscar_ash, wrungbark_ash, lantern_ash, bell_ash, veil_ash, fistcrown_ash, stiltroot_ash):
        T = mk()
        export(T.name, 'trees', T.frames(), T.base, species=T.species)
        log('tree', T.name)
    fars = []
    for (name, mk, k) in FAR:
        T = far_tree(name, mk, k)
        _, frs = export(T.name, 'far_trees', T.frames(), T.base, species=T.species)
        fars.append((T.name, frs, RECORDS[-1]['anchor']))
        log('far', T.name)
    for T in (stump('sawn'), stump('axe'), stump('hollow'), fallen_log('shelf'), fallen_log('hollow'), root_arch(), tinder_shelf()):
        export(T.name, 'deadwood', [T.frame(None)], T.base, species=T.species)
    for n in GRASS_ART:
        sp, frs, anc = grass_tuft(n)
        export(n, 'grass', frs, anc, species=sp)
    for n in GRASS_MIRRORS:
        sp, frs, anc = grass_tuft(n, mirror=True)
        export(n + '_mirror', 'grass', frs, anc, species=sp)
    for n in PLANT_ART:
        sp, kind, frs, anc = plant_sprite(n)
        export(n, kind, frs, anc, species=sp)
    for i in range(3):
        P = mistberry(i)
        export(P.name, 'mistberry', P.frames(), P.root, species=P.species)
        P = silence_root(i)
        export(P.name, 'silence_root', P.frames(), P.root, species=P.species)
    for n in FUNGUS_CLUSTERS:
        sp, fr, anc = fungus_cluster(n)
        export(n, 'fungi', [fr], anc, species=sp)
    for n in MOSS:
        frs, anc = moss_cushion(n)
        export(n, 'moss', frs, anc, species={'ember_moss': 'Ember-moss'}.get(n, 'Cushion moss'))
    for n in ('ashlace_lichen', 'pixiecup_lichen'):
        fr, anc = lichen_patch(n)
        export(n, 'moss', [fr], None, species={'ashlace_lichen': 'Ash-lace Lichen', 'pixiecup_lichen': 'Pixie-cup Lichen'}[n])
    for n in ROCKS:
        fr, anc = mossy_rock(n)
        export(n, 'rocks', [fr], anc, species='Mossy Stone')
    for n in list(LITTER) + list(TWIGS):
        fr, anc = litter(n)
        export(n, 'ground', [fr], None, species='Ash leaf litter' if n in LITTER else 'Fallen ash twigs')
    log('sprites', len(RECORDS))
    contact_sheet(out)
    background_check(out, fars)
    index = [{k: v for k, v in r.items() if k != 'frame0'} for r in RECORDS]
    with open(os.path.join(out, 'index.json'), 'w') as fh:
        json.dump(index, fh, indent=1)
    return index



def contact_sheet(out, scale=3, width=1120):
    """everything, frame 0, at 3x on the forest floor, labelled, grouped by kind"""
    from PIL import ImageDraw, ImageFont
    order = ['trees', 'far_trees', 'deadwood', 'grass', 'ferns', 'mistberry', 'silence_root', 'flowers', 'fungi',
             'moss', 'rocks', 'ground']
    rows, row, rw = [], [], 0
    for kind in order:
        items = [r for r in RECORDS if r['kind'] == kind]
        for r in items:
            w = max(r['w'], int(len(r['name']) * 2.7) + 4) + 10
            if row and (rw + w > width or row[0]['kind'] != kind):
                rows.append(row)
                row, rw = [], 0
            row.append(r)
            rw += w
    if row:
        rows.append(row)
    lab = 14
    H = sum(max(r['h'] for r in rw_) + 8 + lab for rw_ in rows) + 8
    img = np.zeros((H, width + 20, 3), np.uint8)
    img[:] = C('ashsoil2')
    places = []
    y = 8
    for rw_ in rows:
        rh = max(r['h'] for r in rw_)
        x = 10
        for r in rw_:
            f = r['frame0']
            hh, ww = f.shape[:2]
            sub = img[y + rh - hh:y + rh, x:x + ww]
            m = f[..., 3] > 0
            sub[m] = f[m, :3]
            places.append((x, y + rh + 1, r['name']))
            x += max(ww, int(len(r['name']) * 2.7) + 4) + 10
        y += rh + 8 + lab
    im = Image.fromarray(img).resize(((width + 20) * scale, H * scale), Image.NEAREST)
    dr = ImageDraw.Draw(im)
    try:
        font = ImageFont.load_default(size=14)
    except TypeError:
        font = ImageFont.load_default()
    for (x, y, name) in places:
        dr.text((x * scale, y * scale + 2), name, fill=C('ashsoil6'), font=font)
    im.save(os.path.join(out, 'contact_sheet_3x.png'), optimize=True)


def background_check(out, fars, scale=3):
    """the far trees in three rows over a pale mist gradient, mist lying low between them (640x360 at 3x)"""
    W, H = 640, 360
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = C('mist3')
    xs = np.arange(W)

    def band(y0, col, amp=3.0, per=41.0, ph=0.0):
        """everything below a wavy line becomes `col`: a band of mist with a soft, painted edge"""
        top = (y0 + amp * np.sin(xs / per + ph) + 1.5 * np.sin(xs / 13.0 + ph * 2.3)).astype(int)
        for x in range(W):
            img[max(0, top[x]):H, x] = C(col)

    for (y0, col, ph) in ((40, 'mist4', 0.4), (104, 'mist5', 1.9), (168, 'mist6', 3.3)):
        band(y0, col, 4, 53, ph)
    rows = [(196, 2, 0.0), (240, 1, 1.7), (292, 0, 3.1)]
    rng = random.Random(3)
    for ri, (gy, light, ph) in enumerate(rows):
        x = rng.randint(-30, 10)
        order = list(range(len(fars)))
        rng.shuffle(order)
        i = 0
        while x < W:
            name, frs, anc = fars[order[i % len(order)]]
            f = frs[0] if light == 0 else lighten(frs[0], light)
            hh, ww = f.shape[:2]
            X, Y = x, gy - anc[1]
            for yy in range(hh):
                for xx in range(ww):
                    if f[yy, xx, 3] and 0 <= X + xx < W and 0 <= Y + yy < H:
                        img[Y + yy, X + xx] = f[yy, xx, :3]
            x += ww + rng.randint(-16, 26)
            i += 1
        band(gy - 7, ('mist6', 'mist6', 'mist5')[ri], 3, 31 + ri * 7, ph)
        band(gy + 3, ('mist5', 'mist5', 'mist4')[ri], 2, 23 + ri * 5, ph + 1)
    Image.fromarray(img).resize((W * scale, H * scale), Image.NEAREST).save(os.path.join(out, 'background_check_3x.png'),
                                                                             optimize=True)


if __name__ == '__main__':
    import time
    t0 = time.time()
    build()
    print('done in %.0f s' % (time.time() - t0))
