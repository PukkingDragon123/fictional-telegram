"""The Ashwood Forest's flora: ashen trees, undergrowth, fungi, rocks and ground litter.

The forest's trees were purple and alive with spirits. The tribe took their wood, the spirits
left, and the trees died to ash. They still stand, pale silver-grey with charcoal fissures,
ashen silver-lilac leaves still clinging; here and there the old purple lingers - the
heartwood of a split branch, a few last leaves. The tribe lives on among them and uses the
wood, so the trunks carry their cuts: sawn limb scars with growth rings, axe notches, stumps.

How it is drawn (everything from ash_palette's ramps, light from the upper left):

  - Trees are skeletons of tapering tubes. The trunk and big limbs are placed by hand for each
    silhouette; the side branches and twigs are grown from them by simple rules (elbowed
    segments, upturned tips for ash, drooping ones for the weeping tree). Each tube is
    rasterised (numba) into a depth buffer that also keeps, per pixel, where it sits on the
    branch: along the grain (u) and across it (s). The bark is shaded from that, in a few
    clean bands of the ash ramp, and the ash's interlacing furrows run along the grain as
    one-pixel charcoal lines with a lit wall beside them. Because the texture lives in branch
    coordinates, it rides with the branch when the tree sways; nothing swims.
  - Knots, hollows, sawn scars with growth rings (some with violet heartwood), axe notches,
    peeling strips, violet splits, burls, lichen rosettes and moss are painted on the tree at
    rest and pinned, pixel by pixel, to the branch point beneath them.
  - Leaves are drawn one by one. Ash leaves are compound, so each leaf is a drooping stalk with
    pairs of small pointed leaflets and one at the tip; every leaflet has a lit half and a
    shaded half and a dark edge where it lies over something. They grow in opposite pairs along
    the twigs; some branches are bare with black buds; a few leaves are still violet; a few dry
    leaves hang on threads.
  - Wind: every branch point has a compliance (how far it gives, growing toward the tips), and
    each frame moves it by a whole number of pixels on a slow sway plus a quicker flutter, so
    the loop closes exactly. Some leaves tremble on their own and flash their pale undersides.
  - Undergrowth is drawn the same way at a smaller scale: blades and stems are thin tubes,
    flower heads, berries and bells are hand-pixelled templates, rocks are faceted.
  - Every frame gets ash_palette.selout() (selective outline: each edge two steps darker in its
    own ramp, one step on the lit side) and ash_palette.despeckle().

    python3 ash_flora.py            # rebuilds everything into ashwood_forest/flora/

build() writes, for every sprite: <name>_sheet.png (frames left to right, wrapping at 4096 px),
<name>.png (frame 0), <name>.json ({name, kind, frames, fps, w, h, sheet_cols, anchor}) and
<name>_3x.png (frame 0 at 3x, nearest neighbour); plus contact_sheet_3x.png (everything at 3x on
the forest floor) and background_check_3x.png (the far trees in rows over a mist gradient)."""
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
def _tube(xs, ys, rs, us, zs, bid, ground, Z, S, U, R, TX, TY, ID):
    H, W = Z.shape
    for i in range(len(xs) - 1):
        ax = xs[i]
        ay = ys[i]
        bx = xs[i + 1]
        by = ys[i + 1]
        ra = rs[i]
        rb = rs[i + 1]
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
        rm = max(ra, rb) + 1.0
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
                if t < 0.0:
                    t = 0.0
                elif t > 1.0:
                    t = 1.0
                cx = ax + t * dx
                cy = ay + t * dy
                r = ra + (rb - ra) * t
                rr = max(r, 0.56)
                ex = px - cx
                ey = py - cy
                d2 = ex * ex + ey * ey
                if d2 > rr * rr:
                    continue
                s = (ex * nx + ey * ny) / rr
                if s < -1.0:
                    s = -1.0
                elif s > 1.0:
                    s = 1.0
                nzv = math.sqrt(max(0.0, 1.0 - s * s))
                z = zs[i] + (zs[i + 1] - zs[i]) * t + nzv * r * 0.5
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

    def tube(self, pts, r, u, z, bid, ground=-1):
        _tube(np.ascontiguousarray(pts[:, 0], float), np.ascontiguousarray(pts[:, 1], float),
              np.ascontiguousarray(r, float), np.ascontiguousarray(u, float), np.ascontiguousarray(z, float),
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


def export(name, kind, frames, anchor, fps=None, out=OUT):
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
    rec = dict(name=name, kind=kind, frames=len(frames), fps=fps, w=int(w), h=int(h), sheet_cols=int(cols),
               anchor=[int(round(anchor[0] - x0)), int(round(anchor[1] - y0))])
    with open(os.path.join(d, name + '.json'), 'w') as fh:
        json.dump(rec, fh, indent=1)
    RECORDS.append(dict(rec, path=os.path.join(kind, name)))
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
        self.off = off                                         # design-space shift (room for a limb on the left)
        self.name, self.w, self.h = name, int(math.ceil(w * k)) + 4, int(math.ceil(h * k)) + 4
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
        self.phase = 0.0

    def add(self, limb):
        self.limbs.append(limb)
        return len(self.limbs) - 1

    def hand(self, ctrl3, parent=-1, z=0.0, ground=-1, level=0, end=None, violet=False, dim=0, leafy=0.0,
             gnarl=0.0, bare=False, twist=0.0):
        """a limb placed by hand: control points (x, y, r) in design pixels (scaled by the tree's k)"""
        k_ = self.k
        ox, oy = self.off
        ctrl3 = [((c[0] + ox) * k_, (c[1] + oy) * k_, max(0.6, c[2] * k_)) for c in ctrl3]
        if ground >= 0:
            ground = int(round((ground + oy) * k_))
        pts, r = path_r(ctrl3)
        if gnarl:
            u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
            ph = self.rng.uniform(0, 6.3)
            r = r * (1 + gnarl * (0.6 * np.sin(u / 11.0 + ph) + 0.4 * np.sin(u / 4.7 + 2 * ph)))
        k = 0
        if parent >= 0:
            P = self.limbs[parent].pts
            k = int(np.argmin(np.hypot(*(P - pts[0]).T)))
        L = Limb(pts, r, z, parent, k, level, ground)
        L.end, L.violet, L.dim, L.leafy, L.bare, L.twist = end, violet, dim, leafy, bare, twist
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
            B.tube(L.pts + offs[lid], L.r, L.u, L.z, lid, L.ground)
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
        draw_leaves(a, B, self, offs, f)
        if self.far:
            a = far_swap(a)
        return finish(a)

    def frames(self):
        self.frame(None)                                      # paints the decorations at rest
        return [self.frame(f) for f in range(F_TREE)]


def shade_bark(B, T):
    """Banded cylinder light across each branch, and the ash's interlacing furrows along it."""
    a = np.zeros((B.h, B.w, 4), np.uint8)
    m = B.ID >= 0
    if not m.any():
        return a
    ids = B.ID[m]
    S, U, R = B.S[m], B.U[m], B.R[m]
    NX, NY = -B.TY[m], B.TX[m]
    nl = NX * LIGHT[0] + NY * LIGHT[1]
    nz = np.sqrt(np.clip(1 - S * S, 0, 1))
    lit = S * nl + nz * LIGHT[2]
    ph = hsh(ids, 3.1) * 6.3
    lit = lit + 0.06 * np.sin(U * 0.17 + ph) + 0.04 * np.sin(U * 0.41 + 2 * ph)   # band edges meander
    band = np.digitize(lit, [-0.18, 0.12, 0.36, 0.6, 0.84])                        # 0..5
    idx = np.array([2, 3, 4, 5, 6, 7])[band]
    dim = np.array([L.dim for L in T.limbs])[ids]
    idx = idx - dim
    thin = R < 1.5
    idx = np.where(thin, np.where(lit > 0.3, 5, 4) - dim, idx)
    # furrows: wandering lines along the grain, neighbours swinging in and out of phase so they
    # meet and part (the ash's diamond net); broken here and there
    big = R >= 2.6
    AC = np.arcsin(np.clip(S, -1, 1)) * R
    twist = np.array([L.twist for L in T.limbs])[ids]
    AC = AC - twist * U                                         # a wrung trunk: the grain spirals round it
    sp = np.where(R > 9, 4.6, np.where(R > 5, 4.0, 3.4))
    lam = 7.0 + 3.0 * hsh(ids, 1.7)
    q = AC / sp
    best = np.full(S.shape, 9.0)
    sgn = np.zeros(S.shape)
    bi = np.zeros(S.shape)
    for di in (-1, 0, 1, 2):
        i = np.floor(q) + di
        phi = (np.mod(i, 2)) * math.pi + hsh(i, ids, 0.3) * 0.9
        amp = 0.44 * sp * np.where(twist != 0, 0.22, 1.0)
        arg = U / lam + phi
        xi = i * sp + amp * np.sin(arg)
        slope = amp / lam * np.cos(arg)
        d = (AC - xi) / np.sqrt(1 + slope * slope)
        seg = np.floor((U + hsh(i, ids) * 40) / (lam * 2.6))
        present = hsh(i, seg, ids + 0.5) > 0.2
        d = np.where(present, d, 9.0)
        better = np.abs(d) < np.abs(best)
        best = np.where(better, d, best)
        sgn = np.where(better, np.sign(d), sgn)
        bi = np.where(better, i, bi)
    dscr = best * nz
    # each bark plate between two furrows is a slightly different grey: painted patches, not noise
    plate = np.where(sgn > 0, bi, bi - 1)
    pv = hsh(plate, np.floor(U / (lam * 2.2) + 0.5 * np.mod(plate, 2)), ids + 0.25)
    lit2 = lit + np.where(big, (pv - 0.5) * 0.26, 0.0)
    # wrung bark: each spiral rib rounded like a twisted rope, lit on its upper side
    rib = np.where(twist != 0, np.cos(2 * math.pi * (AC / (sp * 2.4))), 0.0)
    lit2 = lit2 + 0.3 * rib * (twist != 0)
    band = np.digitize(lit2, [-0.18, 0.12, 0.36, 0.6, 0.84])
    idx = np.array([2, 3, 4, 5, 6, 7])[band] - dim
    idx = np.where(thin, np.where(lit > 0.3, 5, 4) - dim, idx)
    lightward = -np.sign(nl)                                   # which way along s the light comes from
    furrow = big & (np.abs(dscr) < 0.5) & (np.abs(S) < 0.93)
    wall = big & ~furrow & (np.abs(dscr) < 1.45) & (sgn == -lightward) & (lit > 0.0)
    idx = np.where(wall, np.minimum(idx + 1, 8), idx)
    rgb = RAMP['ash'][np.clip(idx, 0, 8)]
    fidx = idx - 3
    fur_rgb = np.where((fidx >= 2)[:, None], RAMP['ash'][np.clip(fidx, 0, 8)],
                       RAMP['char'][np.clip(fidx + 1, 0, 2)])
    rgb = np.where(furrow[:, None], fur_rgb, rgb)
    # roots go dark where they meet the soil
    ys = np.nonzero(m)[0]
    gr = np.array([L.ground for L in T.limbs])[ids]
    near = (gr >= 0) & (ys > gr - 3)
    rgb = np.where(near[:, None], RAMP['ash'][np.clip(idx - 2, 0, 8)], rgb)
    a[m, :3] = rgb
    a[m, 3] = 255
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
            A, Bw = max(1.5, r * 0.78), r + 0.2                 # the face, turned a little toward us
            c = p + tg * 0.3
            for y in range(int(c[1] - Bw - 2), int(c[1] + Bw + 3)):
                for x in range(int(c[0] - Bw - 2), int(c[0] + Bw + 3)):
                    d = np.array([x + 0.5, y + 0.5]) - c
                    al, ac = d @ tg, d @ nrm
                    e = math.sqrt((al / A) ** 2 + (ac / Bw) ** 2)
                    if e > 1.0:
                        continue
                    toward = al * lt + ac * ln
                    if e > 1.0 - 1.2 / Bw:
                        col = 'ash6' if toward > 0 else 'ash3'          # the bark lip
                    elif L.violet and e < 0.34:
                        col = 'spirit4' if e < 0.16 else 'spirit3'
                    elif L.violet and e < 0.5:
                        col = 'spirit2'
                    else:
                        ring = (e * Bw / 1.6) % 1.0
                        col = 'ash6' if ring < 0.3 else ('ash8' if toward > 0.2 * Bw else 'ash7')
                    put(x, y, col)
        elif L.end == 'broken':
            # a torn end: a few long splinters, pale on the lit side, round a violet broken heart
            rng = random.Random(lid * 7 + T.seed)
            n = max(3, int(r * 0.6))
            for j in range(n):
                ac0 = -r * 0.85 + (j + rng.uniform(0.2, 0.8)) * 1.7 * r / n
                ln_ = rng.uniform(0.9, 2.3) * r * (0.6 if abs(ac0) > r * 0.7 else 1.0)
                wd = rng.uniform(1.4, 2.4)
                lean = rng.uniform(-0.25, 0.25)
                for al in np.arange(-0.5, ln_, 0.5):
                    t = al / ln_
                    half = wd * (1 - t) * 0.5 + 0.3
                    for ac in np.arange(-half, half + 0.01, 0.5):
                        q = p + tg * al + nrm * (ac0 + ac + lean * al)
                        lit = (ac0 + ac) * ln > 0 or ac < 0
                        col = ('ash8' if t > 0.6 else 'ash7') if lit else ('ash4' if t > 0.5 else 'ash5')
                        put(q[0], q[1], col)
            if L.violet:
                for al in np.arange(-1.0, 1.6, 0.5):
                    for ac in np.arange(-r * 0.45, r * 0.45, 0.5):
                        q = p + tg * al + nrm * ac
                        put(q[0], q[1], 'spirit4' if abs(ac) < r * 0.2 and al > 0 else 'spirit3')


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
            col = 'ash7' if tw > 0.2 else ('ash5' if tw > -0.6 else 'ash2')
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
            col = 'ash2' if tw > 0.25 else ('ash6' if tw < -0.1 else 'ash4')
        elif e < 1.0 + 2.8 / min(A, Bw):
            col = 'ash7' if tw > 0.3 else ('ash3' if tw < -0.35 else None)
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
                col = 'spirit4' if e < 0.13 else 'spirit3'
            elif violet and e < 0.42:
                col = 'spirit2'
            elif (e * nr) % 1.0 < 0.26 and e > 0.2:
                col = 'ash5' if tw > -0.2 else 'ash4'
            else:
                col = 'ash7' if tw > -0.35 else 'ash6'
            if e > 0.32 and any(abs(adiff(th, r_)) < 0.6 / (e * max(A, Bw)) for r_ in rays[:2]):
                col = 'char2' if e < 0.85 else 'ash3'
        elif e < 1.0 + 1.3 / min(A, Bw):
            col = 'ash8' if tw > 0.15 else ('ash4' if tw > -0.4 else 'char2')
        elif e < 1.0 + 2.5 / min(A, Bw):
            col = 'ash6' if tw > 0.2 else ('ash2' if tw < -0.3 else None)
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
            col = 'ash8' if -al < 1.3 else ('ash6' if (int(ac + 20) % 3 == 0) else 'ash7')
            if abs(ac) > w - 1.1:
                col = 'ash5'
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
            col = 'ash8' if off < -w * 0.5 + 1.0 else 'ash7'
        elif w * 0.5 < off <= w * 0.5 + 1.0:
            col = 'char1'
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
            col = 'char0' if tw > 0 else 'ash7'
        else:
            continue
        D.px(x, y, col, lid, k)


LICHEN = {'sage': ('sage2', 'sage4', 'sage5', 'sage6'), 'pale': ('ash3', 'silroot3', 'silroot4', 'silroot5'),
          'gold': ('lamp1', 'lamp2', 'lamp3', 'lamp4')}


def lichen(D, lid, k, s, size=3.0, kind='sage', rng=None):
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
                    col = 'sage5' if dx < w * 0.6 else 'sage4'
                elif j >= hh - 1 and dx < w * 0.5:
                    col = 'sage4'
                elif j <= -1:
                    col = 'sage2'
                else:
                    col = 'sage3'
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
            D.px(x, y, 'char0' if tw > 0 else 'ash8', lid, k)                    # the torn lips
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


def leafy_points(T, lid, start=0.35, every=(3.5, 6.0)):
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
        ks = leafy_points(T, lid, start)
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


def add_compound(T, rng, lid, k, ang, pairs, size, droop):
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
AshTree.leaves = None


def far_swap(a):
    """the far trees: one flat, pale value range out of the mist ramp"""
    out = a.copy()
    lut = {}
    for i in range(9):
        lut[C(f'ash{i}')] = C(('mist0', 'mist0', 'mist1', 'mist1', 'mist2', 'mist2', 'mist3', 'mist3', 'mist4')[i])
    for i in range(3):
        lut[C(f'char{i}')] = C('mist0')
    for i in range(7):
        lut[C(f'ashleaf{i}')] = C(('ashleaf2', 'ashleaf2', 'ashleaf3', 'ashleaf3', 'ashleaf4', 'ashleaf4', 'mist4')[i])
    for i in range(6):
        lut[C(f'spirit{i}')] = C(('spirit2', 'spirit2', 'spirit3', 'spirit3', 'spirit4', 'spirit4')[i])
    for i in range(7):
        lut[C(f'sage{i}')] = C(('mist1', 'mist1', 'mist1', 'mist2', 'mist2', 'mist3', 'mist3')[i])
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


def heartscar_ash(k=1.0, far=False):
    """Heartscar Ash, the giant. A flared trunk on finger roots, three great limbs twisting up and out, a
    sparse ashen crown. Down its trunk runs the Heartscar: a split where the violet heartwood still glows,
    breathing. The tribe has sawn off one limb (a stub with a violet heart), another snapped in splinters;
    a hollow, an axe notch, peeling strips, lichen and moss."""
    T = AshTree('heartscar_ash', 360, 384, (178, 377), seed=11, amp=2.6 if not far else 1.0, p_bare=0.3,
                violet=0.04, k=k, far=far)
    T.species = 'Heartscar Ash'
    rng = T.rng
    G = 377
    trunk = T.hand([(178, 386, 27), (177, 372, 24), (175, 352, 21.5), (172, 326, 20), (176, 298, 19),
                    (184, 270, 18), (186, 242, 17.5), (182, 214, 16.5), (178, 196, 15.5)], z=0, ground=G, gnarl=0.05)
    # finger roots: out over the soil, then down into it
    for ctrl, z in (([(164, 356, 12), (148, 362, 10), (134, 366, 8.5), (122, 372, 6.5), (112, 380, 4.5)], 3),
                    ([(192, 354, 12), (208, 360, 10), (224, 364, 8), (238, 371, 5.5), (246, 380, 3.5)], 3),
                    ([(170, 366, 9), (162, 374, 7.5), (156, 382, 5)], 12),
                    ([(186, 366, 8), (198, 374, 6.5), (206, 382, 4)], -4),
                    ([(160, 344, 8), (140, 348, 6.5), (124, 356, 5), (110, 366, 3.6), (100, 378, 2.6)], -9),
                    ([(196, 344, 7), (216, 350, 5.5), (232, 358, 4), (244, 368, 3), (252, 380, 2.2)], -10)):
        T.hand(ctrl, trunk, z=z, ground=G, gnarl=0.06)
    L1 = T.hand([(172, 212, 12), (150, 192, 10.5), (126, 180, 9), (102, 164, 7.6), (80, 144, 6.2), (62, 120, 4.8),
                 (48, 96, 3.6), (40, 74, 2.6), (36, 56, 1.8)], trunk, z=4, gnarl=0.06)
    L2 = T.hand([(180, 198, 12.5), (174, 164, 11), (178, 128, 9.6), (171, 92, 8.2), (165, 56, 6.6), (169, 22, 5.2),
                 (175, -14, 4)], trunk, z=-2, gnarl=0.06)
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
            lichen(D, lid, k, drng.uniform(-0.7, 0.8), drng.uniform(2.2, 3.8), drng.choice(('sage', 'sage', 'pale')),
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
            col = 'ash7'
        else:
            continue
        D.px(x, y, col, lid)


def _lichens(D, T, rng, lids, n, size=(2.2, 3.6), kinds=('sage', 'sage', 'pale')):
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
                 twist=tw * 0.8)
    left = T.hand(curl(118, 152, -2.55, 112, -6.6, 6.6, 1.9, n=20, ease=1.7), trunk, z=4, gnarl=0.05, twist=-tw * 0.8)
    right = T.hand(curl(123, 128, -0.6, 100, 6.4, 6.0, 1.8, n=18, ease=1.7), trunk, z=-3, gnarl=0.05, twist=tw * 0.8)
    small = T.hand(curl(110, 100, -2.3, 56, -5.8, 4.4, 1.3, n=14, ease=1.6), trunk, z=-6, dim=1, twist=-tw * 0.6)
    low = T.hand(curl(104, 196, -0.3, 44, 5.4, 4.8, 1.3, n=12, ease=1.6), trunk, z=6, twist=tw * 0.6)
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
        _lichens(D, T, drng, [trunk, trunk, left, right, top], 7, kinds=('pale', 'pale', 'sage'))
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
