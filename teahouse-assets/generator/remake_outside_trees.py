"""Garden trees for the remade window view, leaf cluster by leaf cluster.

A tree here is put together the way a pixel artist builds one:

  - a trunk and big limbs, placed by hand per species (control points with radii, a little
    jitter per seed), drawn as tubes lit from the upper left: a lit band, the body, a shaded
    band, bark fissures running along the grain, and a dark edge;
  - twigs running from the limbs out into each mass of foliage;
  - the crown as a handful of big masses ("clumps"), each a dome. A clump is first blocked in
    with its deep shade, then covered with hand-drawn leaf clusters (remake_outside_art), each
    stamped in the tone the light gives that spot of the dome (sunlit top left, shaded lower
    right, darker deep in the crown and at the back), so every cluster of leaves reads on its
    own, and the ones round the rim stick out past the dome so the silhouette is leaves;
  - one clean selective outline round the whole tree (ash_palette.selout: two steps darker in
    the touching colour, one step on the lit top left), then despeckle.

Wind: every clump and every limb point moves by a whole number of pixels per frame (a slow sway
growing toward the top, the outer clumps fluttering a little on their own), so the leaf
pattern rides with its clump and nothing shimmers. F frames loop.

Distance: the same trees are drawn with simpler, rounder clusters and a paler, cooler ramp for
the back row (aerial perspective); the far shore uses remake_outside_art.FAR crowns directly.
"""
import math
import random
import numpy as np
from pixel import PAL
import ash_palette as AP
import remake_outside_art as A

F = 16
LIGHT = np.array([-0.55, -0.7, 0.45])
LIGHT = LIGHT / np.linalg.norm(LIGHT)

# ramps, dark -> light (indices are tones)
LEAF_FRONT = ('ink', 'leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5')
LEAF_COOLF = ('ink', 'leaf0', 'jade1', 'jade2', 'jade3', 'leaf4', 'jade5')
LEAF_PINEF = ('ink', 'leaf0', 'jade1', 'jade2', 'leaf3', 'jade4', 'leaf4')
LEAF_FRESH = ('leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5', 'alien4')
LEAF_BACK = ('leaf0', 'jade1', 'jade2', 'jade3', 'jade4', 'jade5')
BARK_GREY = ('ink', 'wood0', 'wood1', 'stone1', 'stone2', 'stone3')
BARK_BROWN = ('ink', 'wood0', 'wood1', 'wood2', 'wood3', 'wood4')
BARK_PINE = ('ink', 'wood0', 'bark1', 'wood1', 'wood2', 'stone2')
BARK_BIRCH = ('ink', 'stone1', 'stone2', 'stone4', 'cloud2', 'cloud3')
BARK_BACK = ('ink', 'wood0', 'wood1', 'wood1', 'stone1', 'stone2')


def _h(*a):
    """A stable hash in 0..1 of a few numbers."""
    v = math.sin(sum((i + 1) * 12.9898 * x for i, x in enumerate(a)) + 78.233) * 43758.5453
    return v - math.floor(v)


class Paint:
    """Tone and material per pixel; material 0 is empty."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.tone = np.zeros((h, w), np.int16)
        self.mat = np.zeros((h, w), np.int16)

    def stamp(self, t, x, y, base, mat, n, lo=0, hi=None):
        """Stamp template t with its anchor at (x, y); tones are base + offsets, clipped."""
        hi = n - 1 if hi is None else hi
        x0, y0 = int(x) - t.ax, int(y) - t.ay
        xa, ya = max(0, x0), max(0, y0)
        xb, yb = min(self.w, x0 + t.w), min(self.h, y0 + t.h)
        if xa >= xb or ya >= yb:
            return
        m = t.mask[ya - y0:yb - y0, xa - x0:xb - x0]
        off = t.off[ya - y0:yb - y0, xa - x0:xb - x0]
        tone = np.where(off <= -9, 0, np.clip(base + off, lo, hi))
        self.tone[ya:yb, xa:xb][m] = tone[m]
        self.mat[ya:yb, xa:xb][m] = mat

    def ellipse(self, cx, cy, rx, ry, tone, mat, wob=0.0, seed=0.0):
        x0, x1 = max(0, int(cx - rx - 2)), min(self.w, int(cx + rx + 3))
        y0, y1 = max(0, int(cy - ry - 2)), min(self.h, int(cy + ry + 3))
        if x0 >= x1 or y0 >= y1:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1]
        dx, dy = (xx + 0.5 - cx) / rx, (yy + 0.5 - cy) / ry
        th = np.arctan2(dy, dx)
        r = 1 + wob * (np.sin(th * 5 + seed) * 0.6 + np.sin(th * 9 + seed * 2) * 0.4)
        m = dx * dx + dy * dy <= r * r
        self.tone[y0:y1, x0:x1][m] = tone if np.isscalar(tone) else tone[m]
        self.mat[y0:y1, x0:x1][m] = mat

    def dome(self, cx, cy, rx, ry, light, tone, mat, wob=0.08, seed=0.0):
        """A filled ellipse toned by light(lx, ly) per pixel (the deep shade under a mass of leaves)."""
        x0, x1 = max(0, int(cx - rx - 2)), min(self.w, int(cx + rx + 3))
        y0, y1 = max(0, int(cy - ry - 2)), min(self.h, int(cy + ry + 3))
        for y in range(y0, y1):
            for x in range(x0, x1):
                lx, ly = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                th = math.atan2(ly, lx)
                r = 1 + wob * (math.sin(th * 5 + seed) * 0.6 + math.sin(th * 9 + seed * 2) * 0.4)
                if lx * lx + ly * ly <= r * r:
                    self.tone[y, x] = tone(light(lx, ly))
                    self.mat[y, x] = mat

    def tube(self, pts, mat, n, seed=0.0, birch=False, fiss=True):
        """pts: [(x, y, r)] along a limb. Lit from the upper left across its width, fissures along it."""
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
            if nx > 0 or (nx == 0 and ny > 0):                # the normal that points left / up
                nx, ny = -nx, -ny
            s = ((X - cx) * nx + (Y - cy) * ny) / np.maximum(r, 0.5)      # +1 the lit side, -1 the shade
            d = np.hypot(X - cx, Y - cy)
            inside = d <= np.maximum(r, 0.55)
            u = arc + t * L
            # bands: lit edge, body, shade, dark edge
            k = np.where(s > 0.45, 4, np.where(s > -0.25, 3, np.where(s > -0.7, 2, 1)))
            k = np.where(r < 1.3, np.where(s > 0, 3, 2), k)
            if fiss and not birch:
                # fissures: long dark runs along the grain at fixed places across the limb, broken here and there
                for j, sc in enumerate((-0.35, 0.1, 0.5)):
                    brk = np.sin(u * (0.31 + 0.07 * j) + seed * 3 + j * 2.1) > -0.35
                    line = (np.abs(s - sc - 0.08 * np.sin(u * 0.5 + j)) < 0.6 / np.maximum(r, 1)) & brk & (r >= 2.2)
                    k = np.where(line, np.maximum(1, k - 2), k)
            if birch:
                # white bark with black lenticels and dark marks where branches left
                mark = (np.sin(u * 0.53 + seed) * np.sin(u * 0.17 + seed * 2) > 0.55) & (s < 0.4) & (r >= 1.5)
                dash = (np.sin(u * 1.9 + s * 3 + seed) * np.sin(u * 0.31 + 1) > 0.7) & (s < -0.2) & (r >= 1.5)
                k = np.where(mark | dash, 0, k)
            self.tone[y0:y1, x0:x1][inside] = k[inside]
            self.mat[y0:y1, x0:x1][inside] = mat
            arc += L

    def line(self, x0, y0, x1, y1, tone, mat):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            t = i / max(1, n)
            x, y = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
            if 0 <= x < self.w and 0 <= y < self.h:
                self.tone[y, x] = tone
                self.mat[y, x] = mat

    def render(self, ramps):
        a = np.zeros((self.h, self.w, 4), np.uint8)
        for m, ramp in ramps.items():
            sel = self.mat == m
            if not sel.any():
                continue
            rgb = np.array([PAL[c] for c in ramp], np.uint8)
            a[sel, :3] = rgb[np.clip(self.tone[sel], 0, len(ramp) - 1)]
            a[sel, 3] = 255
        return a


def finish(a, lit_steps=1):
    a = AP.despeckle(a)
    return AP.selout(a, steps=2, lit_steps=lit_steps)


# ---------------------------------------------------------------- a tree
class Tree:
    """trunk: [(x, y, r)] from the foot up; limbs: [[(x, y, r)], ...]; clumps: [(cx, cy, rx, ry, z)].
    kind picks the leaf clusters. Coordinates are in the sprite; the foot is at base."""

    def __init__(self, w, h, base, trunk, limbs, clumps, leaf=A.BROAD, ramps=None, bark=BARK_GREY, seed=0,
                 spacing=(6.0, 4.6), sway=1.6, birch=False, strands=(), tone_bias=0.0, contrast=1.0,
                 fill_tone=1, rim=1.0, order='up', far=False):
        self.w, self.h, self.base = w, h, base
        self.trunk, self.limbs, self.clumps = trunk, limbs, clumps
        self.leaf = leaf
        self.ramps = ramps or [LEAF_FRONT]
        self.bark = bark
        self.seed = seed
        self.spacing = spacing
        self.sway = sway
        self.birch = birch
        self.strands = strands
        self.tone_bias, self.contrast = tone_bias, contrast
        self.fill_tone = fill_tone
        self.rim = rim
        self.order = order
        self.far = far
        self._plan()

    # the crown as a whole: centre and size, for the crown's own light
    def _plan(self):
        rng = random.Random(self.seed)
        cs = self.clumps
        xs = [c[0] for c in cs]
        ys = [c[1] for c in cs]
        self.C = (sum(xs) / len(xs), sum(ys) / len(ys))
        self.R = (max(abs(c[0] - self.C[0]) + c[2] for c in cs), max(abs(c[1] - self.C[1]) + c[3] for c in cs))
        # each clump: the leaf clusters on it (fixed once; they ride with the clump)
        self.plan = []
        sx, sy = self.spacing
        tpls = self.leaf + [t.flipped() for t in self.leaf]
        for ci, (cx, cy, rx, ry, z) in enumerate(cs):
            ramp_i = rng.choices(range(len(self.ramps)), weights=[3] + [1] * (len(self.ramps) - 1))[0]
            items = []
            rows = int((2 * ry + 4) / sy) + 2
            for j in range(rows):
                y = cy - ry - 1 + j * sy
                stag = (j % 2) * sx * 0.5
                cols = int((2 * rx + 4) / sx) + 2
                for i in range(cols):
                    x = cx - rx - 1 + i * sx + stag + rng.uniform(-1.2, 1.2)
                    yj = y + rng.uniform(-0.9, 0.9)
                    lx, ly = (x - cx) / rx, (yj - cy) / ry
                    r2 = lx * lx + ly * ly
                    # inside the dome, plus a ragged rim of clusters sticking out of it
                    edge = 1.0 + 0.16 * self.rim * math.sin(math.atan2(ly, lx) * 5 + ci * 1.7 + self.seed)
                    if r2 > edge * edge:
                        continue
                    if r2 > 0.72 and rng.random() < 0.3:
                        continue
                    lit = self.light_at(ci, lx, ly, z)
                    items.append((x, yj, lit, rng.randrange(len(tpls)), rng.random()))
            # paint order: top first, so each lower cluster's lit top sits on the belly of the one above
            items.sort(key=lambda it: (it[1] if self.order == 'down' else -it[1]) + it[4] * 1.5)
            self.plan.append((ramp_i, items))
        self.tpls = tpls

    def light_at(self, ci, lx, ly, z):
        """The light on clump ci at (lx, ly) in its own unit dome: mostly the dome's own form (so each mass
        reads with a lit top left and a shaded lower right), some of the crown's, darker deep and low."""
        cx, cy, rx, ry, _ = self.clumps[ci]
        r2 = lx * lx + ly * ly
        nz = math.sqrt(max(0.0, 1 - min(r2, 1)))
        n = np.array([lx, ly, nz * 0.9])
        n /= np.linalg.norm(n)
        gx, gy = (cx + lx * rx - self.C[0]) / self.R[0], (cy + ly * ry - self.C[1]) / self.R[1]
        g = np.array([gx, gy, max(0.1, 1 - gx * gx - gy * gy) ** 0.5])
        g /= np.linalg.norm(g)
        lit = 0.82 * float(n @ LIGHT) + 0.3 * float(g @ LIGHT)
        lit -= 0.25 * max(0.0, ly - 0.25) ** 1.2              # the underside of the mass in its own shade
        lit -= 0.16 * max(0.0, -z)                            # the back of the crown
        lit += 0.06 * z
        return lit

    def offset(self, f, y, phase=0.0, amp=None):
        """Whole-pixel sway at height y (sprite coords) in frame f."""
        amp = self.sway if amp is None else amp
        k = np.clip((self.base[1] - y) / max(1.0, self.base[1] - (self.C[1] - self.R[1])), 0, 1) ** 1.5
        t = 2 * math.pi * f / F + _WIND['phase']
        return int(round(amp * _WIND['amp'] * k * (0.85 * math.sin(t + phase) + 0.3 * math.sin(2 * t + phase * 1.7 + 0.8))))

    CUTS = (0.12, 0.36, 0.6)

    def tone_of(self, lit, n):
        """The base tone a cluster gets for the light on it: a few clear steps, not a gradient."""
        v = lit * self.contrast + self.tone_bias
        k = sum(v > c for c in self.CUTS)                       # 0 deep shade .. 3 sunlit
        return int(np.clip(n - 5 + k, 1, n - 2))

    def draw(self, f):
        P = Paint(self.w, self.h)
        mats = {1: self.bark, 2: ('ink', 'wood0', 'wood1', 'wood2', 'wood3', 'wood4')}
        for i, r in enumerate(self.ramps):
            mats[10 + i] = r
        order = sorted(range(len(self.clumps)), key=lambda i: self.clumps[i][4])
        back = [i for i in order if self.clumps[i][4] < 0]
        front = [i for i in order if self.clumps[i][4] >= 0]

        def clump_off(i):
            cx, cy, rx, ry, z = self.clumps[i]
            o = self.offset(f, cy)
            if cy < self.C[1] or abs(cx - self.C[0]) > self.R[0] * 0.5:      # outer clumps flutter a little
                o += int(round(0.6 * math.sin(2 * math.pi * f / F * 2 + i * 1.9)))
            return o

        def paint_clump(i):
            cx, cy, rx, ry, z = self.clumps[i]
            ox = clump_off(i)
            ramp_i, items = self.plan[i]
            n = len(self.ramps[ramp_i])
            mat = 10 + ramp_i
            before = P.mat >= 10
            mark = P.mat.copy()
            P.mat[:] = 0
            P.dome(cx + ox, cy + ry * 0.1, rx * 0.8, ry * 0.78, lambda lx, ly: self.light_at(i, lx, ly, z),
                   lambda v: max(1, self.tone_of(v, n) - 2), mat, seed=i)
            for (x, y, lit, ti, r) in items:
                tn = self.tone_of(lit, n)
                if tn <= n - 5 and r < 0.45:                  # deep shade: a mass, few leaves picked out
                    continue
                P.stamp(self.tpls[ti], x + ox, y, tn, mat, n)
            mine = P.mat > 0
            P.mat[~mine] = mark[~mine]
            # the mass casts a shadow down and to the right onto the leaves behind it, and a dark line
            # parts it from them all round (softer on its lit top left)
            sh = np.zeros_like(mine)
            for d in (1, 2, 3):
                sh[d:, d:] |= mine[:-d, :-d]
            sh[1:, :] |= mine[:-1, :]
            sh &= before & ~mine
            P.tone[sh] = np.maximum(1, P.tone[sh] - 1)
            line = np.zeros_like(mine)
            line[1:, :] |= mine[:-1, :]
            line[:, 1:] |= mine[:, :-1]
            line[1:, 1:] |= mine[:-1, :-1]
            line &= before & ~mine
            P.tone[line] = np.maximum(0, P.tone[line] - 1)
            up = np.zeros_like(mine)                          # and a thin line on its lit side too
            up[:-1, :] |= mine[1:, :]
            up[:, :-1] |= mine[:, 1:]
            up &= before & ~mine & ~line
            P.tone[up] = np.maximum(1, P.tone[up] - 1)

        def draw_strands(front_):
            n = len(self.ramps[0])
            for (x, y, ln, ph, z) in self.strands:            # weeping strands, a leaf either side in turn
                if (z >= 0) != front_:
                    continue
                ox0 = self.offset(f, y)
                u = (x - self.C[0]) / self.R[0]
                for k in range(int(ln)):
                    t = k / max(1, ln - 1)
                    xx = x + ox0 + int(round(1.8 * t * t * math.sin(2 * math.pi * f / F + ph) + 1.5 * t * t * u))
                    yy = y + k
                    lit = 0.62 - 0.45 * u - 0.25 * t - (0.35 if z < 0 else 0.0)
                    tone = self.tone_of(lit, n)
                    if 0 <= yy < self.h and 0 <= xx < self.w:
                        P.tone[yy, xx] = max(1, tone - 1)
                        P.mat[yy, xx] = 10
                    if k % 3 == 1:
                        side = (k // 3 + int(ph * 3)) % 2
                        lt = self.leaf_strand[side]
                        P.stamp(lt, xx + (1 if side == 0 else -1), yy, tone, 10, n)

        for i in back:
            paint_clump(i)
        draw_strands(False)
        # trunk and limbs
        sw = lambda p: (p[0] + self.offset(f, p[1]), p[1], p[2])
        P.tube([sw(p) for p in self.trunk], 1, len(self.bark), self.seed, self.birch)
        for li, limb in enumerate(self.limbs):
            P.tube([sw(p) for p in limb], 1, len(self.bark), self.seed + li, self.birch)
        # twigs out to each front clump
        for i in front:
            cx, cy, rx, ry, z = self.clumps[i]
            src = min((p for limb in self.limbs for p in limb[-2:]), key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2,
                      default=self.trunk[-1])
            sx, sy, _ = sw(src)
            ox = clump_off(i)
            P.line(sx, sy, cx + ox, cy + ry * 0.2, 1, 2)
        for i in front:
            paint_clump(i)
        draw_strands(True)
        return P.render(mats)

    leaf_strand = A.WILLOW_LEAF

    def frames(self, wind_phase=0.0, wind=1.0):
        _WIND['phase'], _WIND['amp'] = wind_phase, wind
        try:
            return [finish(self.draw(f)) for f in range(F)]
        finally:
            _WIND['phase'], _WIND['amp'] = 0.0, 1.0


_WIND = dict(phase=0.0, amp=1.0)


# ---------------------------------------------------------------- species
def _jit(rng, pts, a=1.5):
    return [(x + rng.uniform(-a, a), y + rng.uniform(-a * 0.6, a * 0.6), r) for (x, y, r) in pts]


def _bez(p0, p1, p2, r0, r1, n=6):
    out = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        out.append((x, y, r0 + (r1 - r0) * t))
    return out


def oak(seed=4, k=1.0, back=False):
    """A broad oak: a stout trunk forking into three limbs under a round crown of big lobes."""
    rng = random.Random(seed)
    w, h = int(196 * k), int(160 * k)
    bx, by = w * 0.5, h - 3
    s = k
    trunk = [(bx + 1, by, 7.5 * s), (bx, by - 14 * s, 5.4 * s), (bx - 1, by - 36 * s, 4.6 * s), (bx + 1, by - 50 * s, 4.2 * s)]
    top = trunk[-1]
    limbs = [_bez(top[:2], (bx - 18 * s, by - 62 * s), (bx - 42 * s, by - 84 * s), 3.6 * s, 1.4 * s),
             _bez(top[:2], (bx + 2 * s, by - 76 * s), (bx - 4 * s, by - 104 * s), 3.4 * s, 1.3 * s),
             _bez(top[:2], (bx + 20 * s, by - 60 * s), (bx + 44 * s, by - 78 * s), 3.2 * s, 1.3 * s)]
    cl = [(-46, -96, 30, 22, -0.3), (42, -98, 32, 22, -0.35), (-4, -124, 38, 24, -0.2),
          (-56, -72, 24, 16, 0.25), (52, -70, 26, 17, 0.2), (-8, -86, 34, 20, 0.5), (22, -116, 22, 15, 0.3)]
    clumps = [(bx + x * s + rng.uniform(-3, 3) * s, by + y * s + rng.uniform(-2, 2) * s, rx * s, ry * s, z)
              for (x, y, rx, ry, z) in cl]
    ramps = [LEAF_COOLF, LEAF_FRONT] if not back else [LEAF_BACK]
    return Tree(w, h, (int(bx), int(by)), trunk, limbs, clumps, A.BROAD, ramps,
                BARK_GREY if not back else BARK_BACK, seed)


def zelkova(seed=3, k=1.0, back=False):
    """Zelkova: a short trunk splitting low into many upswept limbs, a wide vase-shaped crown."""
    rng = random.Random(seed)
    w, h = int(232 * k), int(176 * k)
    bx, by = w * 0.5, h - 3
    s = k
    trunk = [(bx, by, 7.4 * s), (bx + 1, by - 14 * s, 5.6 * s), (bx - 1, by - 28 * s, 5.2 * s)]
    top = trunk[-1]
    limbs = []
    for (ex, ey, mx, my) in ((-74, -100, -44, -46), (-40, -124, -30, -66), (-4, -134, -10, -84), (32, -126, 26, -64),
                             (70, -102, 46, -50)):
        limbs.append(_bez(top[:2], (bx + mx * s, by + my * s), (bx + ex * s, by + ey * s), 3.2 * s, 1.1 * s, 8))
    cl = [(-78, -104, 26, 18, -0.2), (76, -104, 26, 18, -0.2), (-40, -128, 30, 20, -0.3), (36, -128, 30, 20, -0.3),
          (-2, -140, 30, 18, -0.2), (-58, -114, 26, 18, 0.3), (56, -114, 26, 18, 0.25), (-20, -118, 28, 20, 0.45),
          (20, -116, 26, 18, 0.4), (-92, -90, 18, 13, 0.2), (92, -90, 18, 13, 0.1), (0, -100, 30, 16, 0.6),
          (-62, -82, 18, 13, 0.35), (60, -80, 18, 13, 0.3), (-34, -92, 20, 14, 0.5), (34, -90, 20, 14, 0.5)]
    clumps = [(bx + x * s + rng.uniform(-3, 3) * s, by + y * s + rng.uniform(-2, 2) * s, rx * s, ry * s, z)
              for (x, y, rx, ry, z) in cl]
    for (cx, cy, rx, ry, z) in clumps:                    # a fork off the nearest limb into every clump
        p = min((q for L_ in limbs[:5] for q in L_[2:7]), key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)
        if (p[0] - cx) ** 2 + (p[1] - cy) ** 2 > 100:
            limbs.append(_bez(p[:2], ((p[0] + cx) / 2, p[1] - 6 * s), (cx, cy + ry * 0.3), 1.5 * s, 0.8 * s, 4))
    ramps = [LEAF_FRONT, LEAF_COOLF] if not back else [LEAF_BACK]
    return Tree(w, h, (int(bx), int(by)), trunk, limbs, clumps, A.BROAD, ramps,
                BARK_GREY if not back else BARK_BACK, seed)


def _place(rng, bx, by, s, cl, jx=3, jy=2):
    return [(bx + x * s + rng.uniform(-jx, jx) * s, by + y * s + rng.uniform(-jy, jy) * s, rx * s, ry * s, z)
            for (x, y, rx, ry, z) in cl]


def black_pine(seed=2, k=1.0):
    """Japanese black pine, trained in the garden way: a leaning, twisting trunk and flat clouds of
    needles held out on bare limbs in tiers."""
    rng = random.Random(seed)
    s = k
    w, h = int(224 * k), int(172 * k)
    bx, by = w * 0.44, h - 3
    trunk = [(bx, by, 6.4 * s), (bx + 7 * s, by - 26 * s, 4.8 * s), (bx + 3 * s, by - 56 * s, 4.2 * s),
             (bx + 14 * s, by - 86 * s, 3.6 * s), (bx + 26 * s, by - 112 * s, 2.8 * s), (bx + 30 * s, by - 136 * s, 1.8 * s)]
    T_ = lambda i: trunk[i][:2]
    limbs = [_bez(T_(2), (bx - 20 * s, by - 62 * s), (bx - 52 * s, by - 70 * s), 2.6 * s, 1.2 * s),
             _bez(T_(3), (bx + 34 * s, by - 86 * s), (bx + 66 * s, by - 92 * s), 2.4 * s, 1.1 * s),
             _bez(T_(3), (bx - 6 * s, by - 96 * s), (bx - 30 * s, by - 104 * s), 2.2 * s, 1.0 * s),
             _bez(T_(4), (bx + 46 * s, by - 118 * s), (bx + 64 * s, by - 126 * s), 2.0 * s, 1.0 * s),
             _bez(T_(1), (bx - 8 * s, by - 36 * s), (bx - 30 * s, by - 44 * s), 2.2 * s, 1.0 * s)]
    cl = [(-56, -72, 30, 9, 0.2), (-34, -48, 22, 7, 0.4), (66, -94, 32, 9, 0.1), (-30, -106, 26, 8, 0.3),
          (60, -128, 24, 8, 0.0), (30, -146, 22, 8, 0.2), (8, -96, 18, 7, -0.3), (-70, -88, 16, 6, -0.2),
          (88, -108, 14, 6, -0.2)]
    clumps = _place(rng, bx, by, s, cl, 2, 1)
    t = Tree(w, h, (int(bx), int(by)), trunk, limbs, clumps, A.NEEDLE, [LEAF_PINEF], BARK_PINE, seed,
             spacing=(6.6, 3.4), sway=1.0)
    return t


def willow(seed=7, k=1.0):
    """Weeping willow: a leaning trunk, arching limbs, a light crown and long strands of narrow
    leaves hanging nearly to the ground, swinging at their tips."""
    rng = random.Random(seed)
    s = k
    w, h = int(200 * k), int(172 * k)
    bx, by = w * 0.48, h - 3
    trunk = [(bx, by, 6.0 * s), (bx - 4 * s, by - 28 * s, 4.6 * s), (bx - 2 * s, by - 58 * s, 4.0 * s),
             (bx + 4 * s, by - 80 * s, 3.4 * s)]
    top = trunk[-1][:2]
    limbs = [_bez(top, (bx - 30 * s, by - 116 * s), (bx - 62 * s, by - 108 * s), 2.6 * s, 1.0 * s),
             _bez(top, (bx + 6 * s, by - 130 * s), (bx + 20 * s, by - 132 * s), 2.4 * s, 1.0 * s),
             _bez(top, (bx + 40 * s, by - 112 * s), (bx + 66 * s, by - 100 * s), 2.4 * s, 1.0 * s)]
    cl = [(-52, -110, 26, 13, 0.0), (-14, -128, 30, 14, -0.2), (30, -124, 28, 13, 0.1), (62, -104, 22, 11, -0.1),
          (-74, -94, 16, 9, 0.2), (6, -108, 26, 11, 0.4)]
    clumps = _place(rng, bx, by, s, cl, 2, 1)
    strands = []
    for (cx, cy, rx, ry, z) in clumps:
        m = max(2, int(rx / 3.4))
        for i in range(m):
            x = cx - rx * 0.95 + (i + rng.uniform(0.15, 0.85)) * (2 * rx * 0.95) / m
            u = (x - cx) / rx
            y0 = cy + ry * (0.35 + 0.45 * (1 - u * u))
            ln = (by - y0) * rng.uniform(0.3, 0.8) * (1 - 0.3 * abs(u))
            strands.append((int(x), int(y0), int(ln), rng.uniform(0, 6.3), rng.choice((-1, 1)) * 0.5 + z))
    t = Tree(w, h, (int(bx), int(by)), trunk, limbs, clumps, A.SMALL, [LEAF_FRESH, LEAF_FRONT], BARK_BROWN, seed,
             spacing=(5.0, 3.6), sway=1.4, strands=strands)
    return t


def birch(seed=9, k=1.0):
    """White birch: two slender white stems with black marks, a light, open crown of small leaves."""
    rng = random.Random(seed)
    s = k
    w, h = int(130 * k), int(176 * k)
    bx, by = w * 0.5, h - 3
    trunk = [(bx - 2 * s, by, 3.6 * s), (bx - 4 * s, by - 50 * s, 2.8 * s), (bx - 8 * s, by - 100 * s, 2.2 * s),
             (bx - 10 * s, by - 140 * s, 1.4 * s)]
    stem2 = [(bx + 2 * s, by, 3.0 * s), (bx + 6 * s, by - 46 * s, 2.4 * s), (bx + 12 * s, by - 92 * s, 1.8 * s),
             (bx + 16 * s, by - 128 * s, 1.2 * s)]
    limbs = [stem2,
             _bez(trunk[2][:2], (bx - 24 * s, by - 112 * s), (bx - 34 * s, by - 124 * s), 1.4 * s, 0.8 * s),
             _bez(stem2[2][:2], (bx + 28 * s, by - 104 * s), (bx + 38 * s, by - 112 * s), 1.3 * s, 0.8 * s)]
    cl = [(-20, -132, 16, 13, 0.0), (14, -126, 16, 12, 0.1), (-6, -154, 13, 11, -0.1), (-32, -112, 12, 11, 0.2),
          (32, -104, 12, 10, 0.2), (2, -110, 14, 11, -0.3), (-16, -92, 11, 9, 0.3), (22, -86, 10, 8, 0.1),
          (-4, -138, 12, 10, 0.4), (-36, -94, 8, 8, -0.1), (40, -120, 9, 8, -0.2), (8, -96, 10, 8, 0.5)]
    cl = [(x, y, rx * 1.25, ry * 1.25, z) for (x, y, rx, ry, z) in cl]
    clumps = _place(rng, bx, by, s, cl, 2, 2)
    t = Tree(w, h, (int(bx), int(by)), trunk, limbs, clumps, A.SMALL, [LEAF_FRESH], BARK_BIRCH, seed,
             spacing=(5.4, 4.0), sway=1.4, birch=True)
    return t


def cypress(seed=11, k=1.0, back=False):
    """Hinoki cypress: a dense cone of flat, drooping fans of scale leaves in tiers."""
    rng = random.Random(seed)
    s = k
    w, h = int(96 * k), int(178 * k)
    bx, by = w * 0.5, h - 3
    trunk = [(bx, by, 3.6 * s), (bx, by - 30 * s, 2.8 * s), (bx + 1, by - 120 * s, 1.6 * s)]
    cl = []
    n = 8
    for i in range(n):
        t = i / (n - 1)
        y = -26 - t * 134
        rx = 34 * (1 - t) ** 0.85 + 5
        ry = 12 - 4 * t
        cl.append((-rx * 0.3 * (1 if i % 2 else -1), y, rx * 0.8, ry, -0.2))
        cl.append((rx * 0.35 * (1 if i % 2 else -1), y - 6, rx * 0.72, ry * 0.9, 0.2))
    clumps = _place(rng, bx, by, s, cl, 2, 1)
    ramps = [LEAF_PINEF] if not back else [LEAF_BACK]
    return Tree(w, h, (int(bx), int(by)), trunk, [], clumps, A.FAN, ramps, BARK_BROWN if not back else BARK_BACK,
                seed, spacing=(5.0, 3.4), sway=0.9)


def shrub(seed, w=44, h=26, ramp=None, leaf=None):
    """A garden shrub: a dome of leafy lobes sitting on the ground, no trunk showing."""
    rng = random.Random(seed)
    cx = w / 2
    lobes = [(0.0, 0.56, 0.3, 0.36, 0.0), (-0.27, 0.7, 0.2, 0.27, 0.2), (0.27, 0.68, 0.2, 0.27, -0.1),
             (-0.08, 0.34, 0.22, 0.24, 0.3), (0.12, 0.42, 0.2, 0.22, -0.2), (0.04, 0.78, 0.28, 0.2, 0.5)]
    clumps = [(cx + (x + rng.uniform(-0.03, 0.03)) * w, (y + rng.uniform(-0.03, 0.03)) * h, rx * w, ry * h, z)
              for (x, y, rx, ry, z) in lobes]
    return Tree(w, h, (int(cx), h - 2), [(cx, h - 2, 0.1)], [], clumps, leaf or A.BROAD,
                [ramp or LEAF_FRONT], BARK_BROWN, seed, spacing=(5.4, 3.8), sway=0.6)


class Hydrangea(Tree):
    """A shrub crowned with mopheads of blue and violet florets, each head apart from the next,
    sunlit on the upper left and a step darker in the shade."""

    def draw(self, f):
        a = Tree.draw(self, f)
        rng = random.Random(self.seed + 5)
        heads = []
        for _ in range(40):
            x = rng.uniform(self.w * 0.15, self.w * 0.85)
            y = rng.uniform(self.h * 0.2, self.h * 0.62)
            if all((x - hx) ** 2 + (y - hy) ** 2 > 52 for hx, hy, _ in heads):
                heads.append((x, y, rng.choice(A.HYDRANGEA)))
        heads.sort(key=lambda h_: h_[1])
        for (x, y, t) in heads:
            ox = self.offset(f, y)
            u = (x - self.w / 2) / (self.w / 2)
            shade = (u > 0.35) or (y > self.h * 0.5)
            for yy in range(t.h):
                for xx in range(t.w):
                    if t.mask[yy, xx]:
                        X, Y = int(x) + ox - t.ax + xx, int(y) - t.ay + yy
                        if 0 <= X < self.w and 0 <= Y < self.h:
                            c = tuple(int(v) for v in t.cols[yy, xx])
                            if shade:
                                c = AP.darker(c, 1)
                            a[Y, X, :3] = c
                            a[Y, X, 3] = 255
        return a


def hydrangea(seed, w=40, h=26):
    t = shrub(seed, w, h, LEAF_COOLF)
    hy = Hydrangea.__new__(Hydrangea)
    hy.__dict__.update(t.__dict__)
    return hy


def back_tree(kind, seed, k):
    """A tree of the back row: smaller, simpler leaves, a paler and cooler ramp (it stands further off)."""
    t = {'oak': oak, 'zelkova': zelkova, 'cypress': cypress}[kind](seed, k, back=True)
    t.leaf = A.FAR if kind != 'cypress' else A.FAN
    t.ramps = [LEAF_BACK]
    t.spacing = (6.0, 4.4)
    t.contrast = 0.8
    t._plan()
    return t
