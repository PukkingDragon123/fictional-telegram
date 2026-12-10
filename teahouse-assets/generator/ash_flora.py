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

    def __init__(self, name, w, h, base, seed, amp=2.4, far=False, leaf=(4, 1.25), p_bare=0.25, violet=0.05):
        self.name, self.w, self.h = name, w, h
        self.base = base
        self.rng = random.Random(seed)
        self.seed = seed
        self.limbs = []
        self.sprays = []
        self.hangers = []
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
             gnarl=0.0, bare=False):
        """a limb placed by hand: control points (x, y, r)"""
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
        L.end, L.violet, L.dim, L.leafy, L.bare = end, violet, dim, leafy, bare
        return self.add(L)

    def twigs(self, lid, rng, st, every=(10, 18), start=0.15, stop=0.95, lenf=(0.35, 0.6), rf=(0.4, 0.6),
              leafy=1.0, side0=None, down=False, p=0.85):
        """grow side branches along a hand-placed limb"""
        L = self.limbs[lid]
        side = side0 or rng.choice((-1, 1))
        total = L.u[-1]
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
            self.D.apply(a, B, offs)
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
    sp = np.where(R > 9, 4.6, np.where(R > 5, 4.0, 3.4))
    lam = 7.0 + 3.0 * hsh(ids, 1.7)
    q = AC / sp
    best = np.full(S.shape, 9.0)
    sgn = np.zeros(S.shape)
    for di in (-1, 0, 1, 2):
        i = np.floor(q) + di
        phi = (np.mod(i, 2)) * math.pi + hsh(i, ids, 0.3) * 0.9
        amp = 0.44 * sp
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
    dscr = best * nz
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

    def apply(self, a, B, offs):
        ys, xs = np.nonzero(self.lim >= 0)
        if not len(ys):
            return
        lim, kk, ov = self.lim[ys, xs], self.k[ys, xs], self.over[ys, xs]
        col = self.a[ys, xs]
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
        if L.end == 'bud':
            for j in (1, 2):
                q = p + tg * (j + 0.3)
                put(q[0], q[1], 'char1' if j == 1 else 'char2')
        elif L.end == 'cut':
            A, Bw = max(1.2, r * 0.42), r + 0.3                 # the face, seen a little from the side
            c = p + tg * (A * 0.6)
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
            rng = random.Random(lid * 7 + T.seed)
            n = int(r * 2) + 1
            for j in range(n):
                ac = -r + (j + 0.5) * 2 * r / n
                sp = rng.uniform(0.5, 1.0) * r * (1.6 if abs(ac) < r * 0.5 else 1.0)
                if rng.random() < 0.3:
                    sp *= 0.3
                core = abs(ac) < r * 0.42 and L.violet
                side = ac * ln
                for s_ in np.arange(-0.5, sp, 0.5):
                    q = p + tg * s_ + nrm * ac * (1 - 0.25 * s_ / max(sp, 1))
                    tip = s_ > sp - 1.2
                    if core:
                        col = 'spirit4' if (s_ < 1.2 and side > -0.5) else ('spirit2' if tip else 'spirit3')
                    else:
                        col = ('ash8' if tip else 'ash7') if side > 0 else ('ash5' if tip else 'ash4')
                    put(q[0], q[1], col)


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


LICHEN = {'sage': ('sage3', 'sage4', 'sage5', 'sage6'), 'pale': ('silroot2', 'silroot3', 'silroot4', 'silroot5'),
          'gold': ('lamp1', 'lamp2', 'lamp3', 'lamp4')}


def lichen(D, lid, k, s, size=3.0, kind='sage', rng=None):
    """a leafy lichen rosette: a few overlapping lobes, each lit on its upper left"""
    rng = rng or random.Random(lid * 31 + k)
    L = D.T.limbs[lid]
    lt, ln = _toward(L, k)
    dk, md, lt_, hi = LICHEN[kind]
    lobes = [(rng.uniform(-size, size) * 0.6, rng.uniform(-size, size) * 0.5, rng.uniform(1.0, 1.9))
             for _ in range(max(2, int(size * 1.4)))]
    for x, y, al, ac in _local(L, k, s, size + 3, size + 3):
        best = None
        for (ca, cb, rr) in lobes:
            d = math.hypot(al - ca, ac - cb)
            if d <= rr:
                tw = ((al - ca) * lt + (ac - cb) * ln) / rr
                col = hi if tw > 0.45 else (lt_ if tw > -0.2 else (md if tw > -0.65 else dk))
                best = col
        if best:
            D.px(x, y, best, lid, k)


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
        w = rng.randint(3, 6)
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
        x += w + rng.choice((0, 0, 1, 3, 6))


# ---------------------------------------------------------------- leaves
_LEAFLET = {}


def leaflet(ang, L, W):
    """A small pointed leaflet from its stalk at (0, 0) toward `ang`: cells (dx, dy, side), side +1
    on the half facing the light, -1 on the other."""
    q = round(ang / (math.pi / 12)) * (math.pi / 12)
    key = (q, L, W)
    if key in _LEAFLET:
        return _LEAFLET[key]
    ca, sa = math.cos(q), math.sin(q)
    px_, py_ = -sa, ca
    ls = 1 if (px_ * L2D[0] + py_ * L2D[1]) > 0 else -1
    cells = []
    R = int(L) + 2
    for y in range(-R, R + 1):
        for x in range(-R, R + 1):
            a = x * ca + y * sa
            b = x * px_ + y * py_
            if a < 0.35 or a > L + 0.3:
                continue
            t = (a - 0.35) / (L - 0.05)
            half = W * math.sin(math.pi * min(1.0, 0.1 + 0.95 * t)) ** 0.85
            if abs(b) > half + 0.22:
                continue
            side = 1 if b * ls > 0.12 else (-1 if b * ls < -0.12 else (1 if (ca * L2D[0] + sa * L2D[1]) > 0 else -1))
            cells.append((x, y, side))
    _LEAFLET[key] = cells
    return cells


class Spray:
    """one compound ash leaf: a drooping stalk with pairs of leaflets and one at the tip"""

    def __init__(self, limb, k, ang, n, ll, droop, z, rng, ramp='ashleaf'):
        self.limb, self.k, self.ang, self.n, self.ll, self.droop, self.z = limb, k, ang, n, ll, droop, z
        self.ramp = ramp
        self.tone = 3
        self.flutter = None
        self.rng_seed = rng.random()
        self.cells = {}

    def build(self, W, flip=False):
        """cells (dx, dy, tone offset, edge?) relative to the attach point"""
        key = flip
        if key in self.cells:
            return self.cells[key]
        rng = random.Random(self.rng_seed)
        out = []
        a = self.ang
        x, y = 0.0, 0.0
        n_r = 2 * self.n + 1
        pts = []
        for j in range(n_r + 1):
            pts.append((x, y, a))
            a += adiff(math.pi / 2, a) * self.droop
            x += math.cos(a) * 1.15
            y += math.sin(a) * 1.15
        for j in range(1, n_r + 1):                          # the stalk
            out.append((int(math.floor(pts[j][0] + 0.5)), int(math.floor(pts[j][1] + 0.5)), -1, 'stalk'))
        lfs = []
        for p in range(self.n):
            j = min(n_r, 2 * p + 2)
            px_, py_, pa = pts[j]
            for sd in (-1, 1):
                la = pa + sd * rng.uniform(0.85, 1.15) + (0.35 if flip else 0.0) * sd
                lfs.append((px_, py_, la, self.ll - (1 if p == 0 and self.ll > 3 else 0)))
        px_, py_, pa = pts[-1]
        lfs.append((px_, py_, pa + rng.uniform(-0.2, 0.2), self.ll))
        # back to front: leaflets lower on the screen are drawn first so the upper ones overlap them
        lfs.sort(key=lambda l_: -(l_[1] + math.sin(l_[2]) * l_[3] * 0.5))
        for (px_, py_, la, ll) in lfs:
            ox, oy = int(math.floor(px_ + 0.5)), int(math.floor(py_ + 0.5))
            cl = leaflet(la, ll, W)
            for (dx, dy, sd) in cl:
                out.append((ox + dx, oy + dy, (1 if flip else sd), 'leaf'))
            out.append((ox, oy, None, 'sep'))                    # marks the end of one leaflet
        self.cells[key] = out
        return out


def place_leaves(T, rng, density=1.0, n=(2, 3), droop=(0.12, 0.3), back=0.35):
    """sprays in opposite pairs along the leafy twigs, a few hanging dry leaves"""
    ll, W = T.leaf
    for lid, L in enumerate(T.limbs):
        if L.leafy <= 0 or L.bare:
            continue
        total = L.u[-1]
        pos = total * rng.uniform(0.25, 0.45)
        while pos <= total + 0.5:
            k = L.at_u(min(pos, total))
            tg = L.tangent(k)
            la = math.atan2(tg[1], tg[0])
            for sd in (-1, 1):
                if rng.random() > 0.82 * density * L.leafy:
                    continue
                ang = la + sd * rng.uniform(0.7, 1.25)
                zz = L.z[k] + (rng.uniform(1, 4) if rng.random() > back else -rng.uniform(1, 4))
                sp = Spray(lid, k, ang, rng.choice(range(n[0], n[1] + 1)), ll + rng.choice((0, 0, 1, -1)),
                           rng.uniform(*droop), zz, rng)
                if rng.random() < T.p_violet:
                    sp.ramp = 'spirit'
                if rng.random() < 0.14:
                    sp.flutter = (rng.choice((2, 3, 4)), rng.uniform(0, 6.3))
                T.sprays.append(sp)
            pos += rng.uniform(3.2, 5.5)
        if pos >= total and rng.random() < 0.5:                     # one at the very tip
            k = len(L.pts) - 1
            tg = L.tangent(k)
            sp = Spray(lid, k, math.atan2(tg[1], tg[0]), rng.choice(range(n[0], n[1] + 1)), ll, rng.uniform(*droop),
                       L.z[k] + 1, rng)
            T.sprays.append(sp)


def hang_dry(T, rng, n):
    """dry leaves hanging on threads from the bare twigs"""
    cands = [(lid, L) for lid, L in enumerate(T.limbs) if L.r[-1] < 1.2 and L.level >= 2]
    for _ in range(n):
        if not cands:
            return
        lid, L = rng.choice(cands)
        k = rng.randrange(len(L.pts) // 2, len(L.pts))
        T.hangers.append((lid, k, rng.randint(2, 5), rng.randrange(3), rng.uniform(0, 6.3), L.z[k] + 2))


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


def _crown_tone(T):
    """each spray's base tone from where it sits in the crown: brighter to the upper left and in
    front, a shade darker at the back and underneath; neighbours vary as whole leaves"""
    if not T.sprays:
        return
    P = np.array([T.limbs[s.limb].pts[s.k] for s in T.sprays])
    c = (P.min(0) + P.max(0)) / 2
    half = np.maximum((P.max(0) - P.min(0)) / 2, 1)
    zs = np.array([s.z for s in T.sprays])
    zr = max(np.abs(zs).max(), 1)
    rng = random.Random(T.seed + 99)
    for s, p, z in zip(T.sprays, P, zs):
        g = (p - c) / half
        li = 0.5 - 0.32 * g[0] - 0.42 * g[1] + 0.25 * z / zr
        tone = 2 + int(np.clip(li, 0, 1) * 2.6 + 0.5)
        if rng.random() < 0.22:
            tone += rng.choice((-1, 1))
        if s.ramp == 'spirit':
            tone = 2 + (li > 0.5)
        s.tone = int(np.clip(tone, 2, 5))


def _leaves(self):
    _crown_tone(self)


AshTree._leaves = _leaves


def draw_leaves(a, B, T, offs, f):
    ll, W = T.leaf
    t = 2 * math.pi * (f or 0) / F_TREE
    order = sorted(range(len(T.sprays)), key=lambda i: T.sprays[i].z)
    for i in order:
        s = T.sprays[i]
        ox, oy = T.limbs[s.limb].pts[s.k] + offs[s.limb][s.k]
        flip = False
        fx = 0
        if s.flutter and f is not None:
            v = math.sin(t * s.flutter[0] + s.flutter[1])
            flip = v > 0.55
            fx = 1 if v > 0.2 else 0
        cells = s.build(W, flip)
        ramp = pixel.RAMPS[s.ramp]
        hi = len(ramp) - 1
        own = []
        for (dx, dy, sd, kind) in cells:
            if kind == 'sep':
                # a dark edge on the lower right where this leaflet lies over something already drawn
                mine = set(own)
                for (X, Y) in own:
                    for (ex, ey) in ((1, 0), (0, 1), (1, 1)):
                        q = (X + ex, Y + ey)
                        if q in mine or not (0 <= q[0] < B.w and 0 <= q[1] < B.h):
                            continue
                        if a[q[1], q[0], 3] and B.Z[q[1], q[0]] < s.z:
                            a[q[1], q[0], :3] = ramp[max(0, s.tone - 2)]
                            B.Z[q[1], q[0]] = s.z - 0.01
                own = []
                continue
            X, Y = int(ox + dx + (fx if kind == 'leaf' else 0)), int(oy + dy)
            if not (0 <= X < B.w and 0 <= Y < B.h) or s.z < B.Z[Y, X]:
                continue
            if kind == 'stalk':
                col = ramp[max(0, s.tone - 1)]
            else:
                col = ramp[min(hi, max(0, s.tone + (1 if sd > 0 else -1) + (1 if flip else 0)))]
                own.append((X, Y))
            a[Y, X, :3] = col
            a[Y, X, 3] = 255
            B.Z[Y, X] = s.z
            B.ID[Y, X] = -2
    for (lid, k, ln, kind, ph, z) in T.hangers:
        ox, oy = T.limbs[lid].pts[k] + offs[lid][k]
        sw = int(round(1.2 * math.sin(2 * t + ph))) if f is not None else 0
        art = DRY[kind]
        for j in range(1, ln + 1):
            X, Y = int(ox + round(sw * j / ln)), int(oy + j)
            if 0 <= X < B.w and 0 <= Y < B.h and z > B.Z[Y, X]:
                a[Y, X] = (*C('ash3'), 255)
        lx, ly = int(ox + sw) - 1, int(oy + ln + 1)
        for yy, row in enumerate(art):
            for xx, ch in enumerate(row):
                if ch == '.':
                    continue
                col = {'a': 'ashsoil5', 'b': 'ashsoil4', 'A': 'ashsoil3', 'B': 'ashsoil2'}[ch]
                X, Y = lx + xx, ly + yy
                if 0 <= X < B.w and 0 <= Y < B.h and z > B.Z[Y, X]:
                    a[Y, X] = (*C(col), 255)
                    B.Z[Y, X] = z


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
    key = (a[..., 0].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 2]
    for src, dst in lut.items():
        k = (src[0] << 16) | (src[1] << 8) | src[2]
        m = (key == k) & (a[..., 3] > 0)
        out[m, :3] = dst
    return out


# ---------------------------------------------------------------- the trees themselves
def _style(**kw):
    st = dict(ASH_STYLE)
    st.update(kw)
    return st


def hero_ash():
    """The giant: a flared, buttressed trunk with a hollow, a sawn limb with a violet heart, a limb
    snapped off in splinters, three great limbs twisting up and out, a sparse ashen crown."""
    T = AshTree('ash_hero', 360, 384, (178, 377), seed=11, amp=2.6, leaf=(4, 1.3), p_bare=0.22, violet=0.05)
    rng = T.rng
    G = 377
    st = _style()
    trunk = T.hand([(178, 384, 33), (177, 372, 27), (174, 352, 22.5), (172, 326, 20.5), (176, 298, 19.5),
                    (184, 270, 18.5), (186, 242, 17.5), (182, 214, 17), (178, 196, 16)], z=0, ground=G, gnarl=0.05)
    # buttress roots, sinking into the soil
    for ctrl, z in (([(166, 360, 13), (146, 370, 10), (124, 376, 7), (104, 381, 4.5), (90, 384, 3)], 2),
                    ([(190, 358, 13), (210, 368, 10), (234, 375, 6.5), (254, 380, 4), (266, 384, 2.5)], 2),
                    ([(174, 366, 9), (166, 376, 6.5), (158, 384, 4.5)], 9),
                    ([(184, 364, 9), (198, 374, 6.5), (212, 382, 4)], -6),
                    ([(160, 352, 8), (140, 358, 6), (122, 366, 4), (108, 374, 3), (98, 382, 2)], -8)):
        T.hand(ctrl, trunk, z=z, ground=G, gnarl=0.04)
    # the great limbs
    L1 = T.hand([(172, 210, 12.5), (150, 190, 10.5), (126, 178, 9), (102, 162, 7.6), (80, 142, 6.2), (62, 118, 4.8),
                 (48, 94, 3.6), (40, 72, 2.6), (36, 54, 1.8)], trunk, z=4, gnarl=0.05)
    L2 = T.hand([(180, 198, 13), (174, 164, 11.5), (178, 128, 10), (171, 92, 8.4), (165, 56, 6.8), (169, 22, 5.2),
                 (175, -14, 4)], trunk, z=-2, gnarl=0.05)
    L3 = T.hand([(186, 206, 12.5), (208, 182, 10.5), (232, 168, 9), (258, 150, 7.5), (281, 126, 6), (298, 100, 4.6),
                 (309, 74, 3.4), (316, 52, 2.4), (318, 36, 1.6)], trunk, z=5, gnarl=0.05)
    L4 = T.hand([(188, 262, 10), (202, 257, 9), (213, 253, 8.6)], trunk, z=8, end='cut', violet=True)
    L5 = T.hand([(168, 238, 9.5), (150, 228, 8.2), (130, 222, 7.2), (114, 220, 6.6)], trunk, z=6, end='broken',
                violet=True)
    L6 = T.hand([(176, 124, 7.5), (196, 104, 6.4), (220, 88, 5.2), (242, 66, 4.1), (256, 44, 3.0), (262, 26, 2.0)],
                L2, z=2, gnarl=0.04)
    L7 = T.hand([(172, 92, 6.4), (150, 72, 5.2), (136, 50, 4.2), (128, 28, 3.2), (126, 10, 2.2)], L2, z=-6, dim=1)
    L8 = T.hand([(240, 163, 5.8), (262, 170, 4.6), (286, 170, 3.6), (306, 162, 2.6), (318, 150, 1.6)], L3, z=6,
                bare=True)
    L9 = T.hand([(110, 168, 5.6), (102, 140, 4.6), (98, 112, 3.6), (97, 86, 2.6), (99, 66, 1.8)], L1, z=-3)
    L10 = T.hand([(136, 176, 4.8), (118, 182, 3.8), (98, 182, 3.0), (80, 176, 2.2), (68, 168, 1.6)], L1, z=8)
    L11 = T.hand([(271, 136, 4.2), (288, 138, 3.2), (304, 128, 2.4), (314, 116, 1.6)], L3, z=-4, dim=1)
    for lid, ev, lf in ((L1, (13, 20), 1.0), (L2, (12, 18), 1.0), (L3, (13, 20), 1.0), (L6, (10, 15), 1.0),
                        (L7, (10, 15), 1.0), (L8, (9, 13), 0.0), (L9, (9, 14), 1.0), (L10, (9, 13), 1.0),
                        (L11, (9, 13), 1.0), (L5, (8, 12), 0.0)):
        T.twigs(lid, rng, st, every=ev, start=0.3 if lid != L5 else 0.4, leafy=lf)
    T.limbs[L8].bare = True
    place_leaves(T, rng, density=0.95)
    hang_dry(T, rng, 9)
    T.finalize()
    drng = random.Random(5)

    def deco(D):
        hollow(D, trunk, T.limbs[trunk].at_u(46), -0.18, A=11, Bw=6.5)
        scar(D, trunk, T.limbs[trunk].at_u(98), 0.28, A=6.5, Bw=5.5, violet=False)
        knot(D, trunk, T.limbs[trunk].at_u(128), -0.45, 3.2, 2.2)
        knot(D, trunk, T.limbs[trunk].at_u(150), 0.4, 2.6, 1.8)
        knot(D, L1, T.limbs[L1].at_u(40), 0.1, 2.2, 1.6)
        knot(D, L3, T.limbs[L3].at_u(60), -0.2, 2.2, 1.6)
        notch(D, trunk, T.limbs[trunk].at_u(22), -0.52, 6, 5)
        crack(D, trunk, T.limbs[trunk].at_u(150), 0.05, 22, 1.5)
        crack(D, L2, T.limbs[L2].at_u(30), 0.1, 16, 1.2)
        for (uu, ss, ln, vi) in ((70, -0.62, 18, False), (118, -0.7, 12, True), (176, -0.55, 14, False),
                                 (30, 0.55, 10, False)):
            peel(D, trunk, T.limbs[trunk].at_u(uu), ss, ln, 2.6, vi)
        peel(D, L1, T.limbs[L1].at_u(22), -0.4, 10, 2.0)
        for _ in range(30):
            lid = drng.choice([trunk] * 5 + [L1, L2, L3, L6, L9])
            L = T.limbs[lid]
            k = drng.randrange(len(L.pts) // 6, len(L.pts) * 4 // 5)
            if L.r[k] < 3:
                continue
            kind = drng.choices(['sage', 'pale', 'gold'], (6, 3, 1))[0]
            lichen(D, lid, k, drng.uniform(-0.8, 0.8), drng.uniform(1.6, 3.6), kind, drng)
        moss_top(D, L1, 10, 80, drng)
        moss_top(D, L3, 10, 70, drng)
        moss_top(D, L5, 4, 40, drng)
        for lid in range(1, 6):
            moss_top(D, lid, 0, 30, drng, (1, 2))
    T.decos.append(deco)
    return T
