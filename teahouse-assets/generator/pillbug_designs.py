"""The six pill bugs: realistic Armadillidium-like isopods made as painted
resin and metal battle miniatures. Each one's geometry sits on the shared
body plan (pillbug_model.py); this module adds the head, antennae, legs,
telson, any relief on the plates, the materials and the paint.

All six share a real pill bug's build: a long, low, smooth convex dome about
twice as long as it is wide; ten overlapping tergites (seven pereon plates
and three short pleon segments, then the telson and uropods), each with a
fine raised posterior rim and slightly flared, separated lateral margins; a
small head with a low frontal shield, tiny mouthparts, two jointed antennae
(five-article stalk and a two-article flagellum) and the tiny first
antennae; fourteen thin jointed legs. No cartoon eyes: only a faint dark
facet patch on each side of the head. The paint is a real colour morph:
mottled pigment, rows of pale spots near the plate edges, paler lateral
margins, fine dark speckles, micro mottling and wear on the edges.

  ashbark       grey bark morph with charcoal fissure markings, a faint violet
                glow down in the seams between the plates
  mistberry     deep blue going plum, a pale waxy bloom over the back
  ember         orange-red ("orange vigor") with dark speckles and short
                tubercles along the posterior plate edges
  ironclad      gunmetal painted-metal finish, rivet-like tubercles in rows,
                worn bright edges
  silence_root  ivory to bone white, blue-grey mottling
  amanita       red with raised white wart-like spots (a red and white
                klugii-like morph), a thin gold ring on one antenna and a fine
                gold chain round its middle

Each design is a Design: a Body (the plate layout), where the head and legs
hang, build(curl) which returns the components (pillbug_sdf.Comp) node by
node, MATS (per material a pixel ramp dark -> light and PBR values for the 3D
export), and the paint: px_paint() nudges the sprite's materials and ramp
indices, col3d() gives the mesh its vertex colours. Both read the same
surface coordinates, fixed to each node, so the paint turns, rolls and curls
with the bug."""
import math
import numpy as np
from pillbug_sdf import Comp, affine, rot_x, rot_y, rot_z, frame_from, UNION, SUB, INTER
from pillbug_model import Body, LEGGED, belly_cuts
from kit3d import vnoise

TAU = 2 * math.pi


def _n(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32


def nramp(rgb, k=7, mid=0.58, light=(236, 232, 222), dark=(14, 12, 16)):
    """A natural pixel ramp round a mid colour: the darks the same hue gone
    deep, the lights toward a soft neutral highlight (a glossy-matte cuticle)."""
    c = np.array(rgb, float)
    d = c * 0.24 + np.array(dark) * 0.5
    l_ = np.minimum(255, c * 0.62 + np.array(light) * 0.42)
    out = []
    for i in range(k):
        t = i / (k - 1)
        col = d + (c - d) * (t / mid) if t <= mid else c + (l_ - c) * ((t - mid) / (1 - mid))
        out.append(tuple(int(round(v)) for v in np.clip(col, 0, 255)))
    return out


def cuticle(rgb, rough=0.42, clear=0.25, metal=0.0, k=7, **kw):
    """A material: painted cuticle in this colour (pixel ramp, PBR values)."""
    m = dict(ramp=nramp(rgb, k), base=tuple(np.array(rgb, float) / 255), rough=rough, metal=metal, **kw)
    if clear:
        m['clear'] = clear
    return m


def ramp_at(ramp, t):
    """Smoothly sample a ramp (for the 3D colours), t in 0..1 (array)."""
    r = np.asarray(ramp, float) / 255.0
    t = np.clip(np.asarray(t, float), 0, 1) * (len(r) - 1)
    i = np.clip(np.floor(t).astype(int), 0, len(r) - 2)
    f = (t - i)[..., None]
    return r[i] * (1 - f) + r[i + 1] * f


def smoothstep(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def _noise(P, f, seed=0.0):
    return vnoise(np.asarray(P, float) + seed, f)


def _mix(a, b, t):
    t = np.asarray(t, float)
    if t.ndim == 1:
        t = t[:, None]
    return a * (1 - t) + np.asarray(b, float) * t


class Design:
    name = 'base'
    title = 'Pill bug'
    blurb = ''
    R0, W0 = 0.36, 0.36         # roll radius (the ball), half width walking
    drop = 0.03                 # the belly line, just below the roll axis
    stretch = 1.95              # walking, the loaf is this much longer than it is round: a long low dome
    skew = 0.04                 # ... a touch fuller in front than behind
    square = 2.15               # how square the loaf's arch is (2: round)
    clearance = 0.11            # walking, the plates' edges stand this high off the ground on the legs
    head_pitch = 0.0
    bulge = 0.02                # each plate swells a little between its creases, so they overlap like shingles
    bulge_ball = 0.25
    rim_w = 0.06                # how high up the margins the flare runs
    edge_h = 0.005              # the fine raised rim along each plate's posterior edge
    edge_w = 0.016
    head_tuck = -0.5
    head_pull = 0.6             # rolled up, the head draws this much of the way in toward the middle
    head_r = (0.078, 0.066, 0.165)
    ant_spread, ant_raise, ant_bend = 0.62, 0.05, 0.62
    ant_len0 = 0.14             # the antenna: three stalk articles ...
    ant_art0 = (0.035, 0.045, 0.06)
    ant_art1 = (0.085, 0.09, 0.045, 0.05)   # ... two more, then the two-article flagellum
    ant_r = 0.0165
    plate_round = 0.012
    flare = 0.07               # the lateral margins (epimera) flare out a little at the bottom
    lobe = 0.022               # ... and are notched apart at each crease
    ball_reach = 0.12          # rolled up, the plates reach this much further round (their belly cut drops)
    curl = 0.0
    MATS = {}
    # the paint: pale spots in rows down each side (arch angles), their place on each plate, mottling
    spot_rows = (0.55, 1.12)
    spot_u = -0.35
    spot_r = (0.12, 0.36)
    spot_k = 0.75
    mottle_k = 0.5
    edge_k = 0.55
    speck_k = 0.35

    def __init__(self):
        self.body = Body(self.R0, self.W0, self.drop)
        b = self.body
        self.cuts = belly_cuts(b, self.drop)
        b.cuts = self.cuts
        from pillbug_model import walk_plates
        T1 = walk_plates(b)[0]
        self.T1w = T1
        ym = -self.drop + self.head_r[1] + 0.004
        fx = self.loaf_front(ym) - 0.035
        self.head_at = (fx, ym)
        self.head_pivot = (np.linalg.inv(T1) @ np.array((fx, ym, 0.0, 1.0)))[:3]
        self.ant_base = np.array((0.056, -0.014, 0.092))
        self.mat_names = list(self.MATS)

    def loaf_front(self, y):
        """How far forward the first plate's loaf reaches (walking, x as built) at y about the roll axis."""
        b = self.body
        p_ = self.square
        R = b.R[0]
        v = max(0.0, 1 - abs(y / R) ** p_)
        return R * self.stretch * v ** (1 / p_) * (1 + self.skew)

    # ------------------------------------------------------------ geometry
    def build(self, curl=0.0):
        """The components for a pose."""
        self.curl = curl
        comps = []
        b = self.body
        for j, nm in enumerate(b.names):
            comps += self.plate(j, nm)
        comps += self.head()
        comps += self.antennae()
        comps += self.legs()
        comps += self.tail()
        comps += self.extras()
        return [c for c in comps if c.prims]

    def shell_mat(self, j):
        return 'shell'

    def cu(self):
        return min(1.0, max(0.0, (self.curl - 0.45) / 0.45))

    def plate_args(self, j):
        """The plate() arguments shared by a band and anything laid over it (rim, relief)."""
        b = self.body
        cu = self.cu()
        sx = self.sx()
        lc, lw = self.lobe_span(j)
        return dict(tilt=self.cuts[j][1], flare=self.flare * (1 - 0.7 * cu),
                    bulge=self.bulge * (1 + (self.bulge_ball - 1) * cu), rim=self.rim_w, tuck=0.06 * cu,
                    square=self.sq(), bulge_c=self.bulge_at(j) * sx, bulge_w=self.bulge_width(j) * sx, stretch=sx,
                    skew=self.skew * (1 - cu), lobe=self.lobe * (1 - cu), lobe_c=lc * sx, lobe_w=lw * sx)

    def plate(self, j, nm):
        """One tergite: a slab of the smooth convex loaf, its lateral margin
        flaring a little and notched from its neighbours', swelling slightly
        toward its back so it laps over the next like a shingle; a fine raised
        rim along its posterior edge; the sternite (belly plate) under it."""
        b = self.body
        R = b.R[j]
        hw = b.w[j] / 2
        yc, tilt = self.cuts[j]
        c = Comp(f'{nm}_shell', nm, self.shell_mat(j), step=0.0055)
        rnd = self.plate_round
        cu = self.cu()
        W = self.band_W(j)
        sx = self.sx()
        A = self.plate_args(j)
        ycb = yc - self.ball_reach * cu
        c.plate(np.eye(4), R, W, b.hw[j] * sx, ycb, rnd, xoff=b.xoff[j] * sx, **A)
        n = len(b.names)
        if j < n - 1:                               # the posterior rim, standing just proud of the plate
            xb = b.xc[j] - hw
            ew = self.edge_w
            c.plate(np.eye(4), R + self.edge_h, W + self.edge_h, ew / 2 * sx, ycb + 0.004, rnd * 0.5,
                    xoff=(xb + ew / 2) * sx, k=0.006, **A)
        if j == 0:                                  # the first plate's front: a curved notch the head sits in,
            fc = 1 - smoothstep(0.15, 0.5, self.curl)   # its corners reaching forward round the head's sides
            if fc > 0.02:
                from pillbug_model import body_nodes, Pose
                nd = body_nodes(self, Pose(curl=self.curl))
                H = np.linalg.inv(nd['t1']) @ nd['head']
                hx, hy, hz = self.head_r
                p = H[:3, :3] @ np.array((0.0, 0.01, 0.0)) + H[:3, 3]
                c.ell(p + np.array((0.0, -0.03, 0.0)), ((hx + 0.006) * fc + 0.001, (hy + 0.006) * fc + 0.001,
                      (hz + 0.006) * fc + 0.001), R=H[:3, :3], k=0.01, op=SUB)
        out = [c]
        if j == 4:                                  # a core that closes the ball's sides; rolled up it swells
            hub = Comp('hub', nm, self.shell_mat(j), step=0.007)
            hr = self.R0 * (0.6 + 0.24 * cu)
            hub.ell((0, 0, 0), (hr, hr, W * (0.9 - 0.04 * cu)))
            hub.box((0, yc + 0.02 - 0.25 - 0.6 * cu, 0), (0.4, 0.25, W * 1.2), op=SUB)
            out.append(hub)
        if j > 0:
            s = Comp(f'{nm}_belly', nm, 'belly', step=0.006)
            Rb = rot_z(tilt)                          # level with the belly line
            nrm = Rb @ np.array((0, 1.0, 0))
            kx = self.kx(b.xc[j])
            ctr = Rb @ np.array((b.xc[j] * sx * kx, yc, 0)) + nrm * 0.018
            wz = self.half_width(j, b.xc[j] * sx, yc + 0.03) * 0.7
            s.box(ctr, (hw * 0.92 * sx * kx, 0.022, wz), R=Rb, rnd=0.018)
            out.append(s)
        return out
    def lobe_span(self, j):
        """Band j's skirt lobe: its middle and half length along the body (design units, before
        the stretch). The first plate's runs on round its front, the last's round its back."""
        from pillbug_model import CREASES
        b = self.body
        cr = [b.R0] + [c * b.R0 for c in CREASES] + [-b.R0]
        hi, lo = cr[j], cr[j + 1]
        if j == 0:
            hi = b.R0 * 1.25
        if j == len(b.names) - 1:
            lo = -b.R0 * 1.25
        return (hi + lo) / 2, (hi - lo) / 2

    def lobe_weight(self, j, X):
        """1 across the lobe's middle, 0 at its creases (X design x times the stretch)."""
        lc, lw = self.lobe_span(j)
        sx = self.sx()
        u = (np.asarray(X, float) - lc * sx) / (lw * sx)
        return np.sqrt(np.clip(1 - u * u, 0, 1))

    def half_width(self, j, x, y):
        """How wide band j's loaf is (half, in z) at x, y in its own frame (design x), for the current curl."""
        b = self.body
        sx, p_ = self.sx(), self.sq()
        Rx = b.R[j] * sx
        lx, ly = self.to_loaf(j, x, y)
        v = 1 - abs(lx / Rx) ** p_ - abs(ly / b.R[j]) ** p_
        return self.band_W(j) * max(0.0, v) ** (1 / p_)

    def to_loaf(self, j, x, y):
        """A band's own frame -> its loaf's (level walking: the body's frame)."""
        t = self.cuts[j][1]
        return math.cos(t) * x + math.sin(t) * y, -math.sin(t) * x + math.cos(t) * y

    def band_W(self, j):
        """Plate j's loaf half-width for the current curl: rolled up, the narrower pleon
        segments come out to the ball's width so it closes."""
        b = self.body
        W = b.W[j]
        full = self.W0 * 0.985
        if W < full:
            W = W + (full - W) * self.cu()
        return W

    def hip_local(self, j, s, curl=0.0):
        """Where leg pair j hangs, under its pereon plate (plate frame), for a curl."""
        yc, tilt = self.cuts[j]
        b = self.body
        c0 = self.curl
        self.curl = curl
        x = b.xc[j] * self.sx() + (0.03 if j == 0 else 0.0)
        x = x * self.kx(x) * (1 - 0.8 * self.cu())    # rolled up, the legs gather in at the ball's core
        self.curl = c0
        return rot_z(tilt) @ np.array((x, yc + 0.02, 0)) + np.array((0, 0, s * 0.3 * b.W[j]))

    # ------------------------------------------------------------ the head, antennae, legs, tail
    def head(self):
        """The cephalon: a small rounded head set in the first plate's front
        notch, a low frontal shield (a thin raised ridge) across its brow, the
        antennal lobes at its sides; under it the mouthparts (maxillipeds and
        mandibles) and the tiny first antennae."""
        hx, hy, hz = self.head_r
        h = Comp('head', 'head', 'shell', step=0.0035)
        h.ell((0.0, 0.0, 0.0), (hx, hy, hz))
        h.ell((0.012, -0.03, 0.0), (hx * 0.95, hy * 0.6, hz * 0.85), k=0.02)          # fuller low down
        h.ell((hx * 0.62, hy * 0.42, 0.0), (0.024, 0.016, hz * 0.8), R=rot_z(-0.35), k=0.012)   # frontal shield
        for s in (-1, 1):
            h.ell((hx * 0.52, -0.004, s * hz * 0.62), (0.03, 0.026, 0.034), k=0.012)  # antennal lobes
        m = Comp('mouth', 'head', 'mouth', step=0.0025)
        for s in (-1, 1):
            m.ell((0.035, -hy * 0.78, s * 0.032), (0.04, 0.011, 0.028), R=rot_z(0.25), k=0.004)   # maxillipeds
            m.ell((0.058, -hy * 0.62, s * 0.05), (0.016, 0.014, 0.014), k=0.004)                  # mandibles
            a = np.array((hx * 0.8, -0.02, s * 0.03))                                             # 1st antennae
            b_ = a + np.array((0.018, -0.012, s * 0.006))
            c_ = b_ + np.array((0.016, -0.014, s * 0.004))
            m.cap(a, b_, 0.0075, 0.0065)
            m.cap(b_, c_, 0.0058, 0.004, k=0.002)
        return [h, m]

    def antennae(self):
        """The second antennae, the long ones: a stalk of five articles
        thickening a little at each joint, then a short two-article flagellum
        tapering to a fine tip."""
        out = []
        r0 = self.ant_r
        for s, side in ((1, 'l'), (-1, 'r')):
            a = Comp(f'ant_{side}', f'ant_{side}', 'ant', step=0.0022)
            x = 0.0
            r = r0
            for L in self.ant_art0:
                a.cap((x, 0, 0), (x + L, 0, 0), r, r * 0.9)
                a.ell((x + L, 0, 0), (r * 0.75, r * 1.0, r * 1.0), k=0.003)
                x += L
                r *= 0.9
            f = Comp(f'antf_{side}', f'antf_{side}', 'ant', step=0.0022)
            x = 0.0
            r = r0 * 0.72
            for i, L in enumerate(self.ant_art1):
                r1 = r * (0.88 if i < 2 else 0.7)
                f.cap((x, 0, 0), (x + L, 0, 0), r, r1)
                if i < 3:
                    f.ell((x + L, 0, 0), (r1 * 0.8, r1 * 1.08, r1 * 1.08), k=0.0025)
                x += L
                r = r1
            out += [a, f]
            out += self.ant_tip(side, (x, 0, 0))
        return out

    def ant_tip(self, side, p):
        return []

    def legs(self):
        """Seven pairs of thin jointed legs: basis out from under the plate to
        a raised knee (node leg_i), then the merus and carpus down to a fine
        claw at the ground (node legd_i, hinged at the knee)."""
        out = []
        for j in range(7):
            for s in (1, -1):
                li = j * 2 + (0 if s > 0 else 1)
                P = self.leg_points(j, s)
                R = (0.017, 0.0135, 0.011, 0.0082, 0.004)
                c = Comp(f'leg_{li}', f'leg_{li}', 'leg', step=0.0024)
                c.cap(P[0], P[1], R[0], R[1] * 0.92)
                c.ell(P[1], (R[1] * 1.12,) * 3, k=0.003)
                d = Comp(f'legd_{li}', f'legd_{li}', 'leg', step=0.0024)
                Q = [p - P[1] for p in P]
                d.ell(Q[1], (R[1] * 1.12,) * 3)
                for i in range(1, 4):
                    d.cap(Q[i], Q[i + 1], R[i], R[i + 1] * (1.0 if i == 3 else 0.92))
                    if i + 1 < 4:
                        d.ell(Q[i + 1], (R[i + 1] * 1.12,) * 3, k=0.003)
                out += [c, d]
        return out

    def leg_points(self, j, s):
        sl = 0.07 * (3 - j) / 3 + 0.01          # front legs reach forward, back legs back
        return [np.array(p) * np.array((1, 1, s)) for p in
                ((0.0, 0.0, 0.0), (0.006 + 0.2 * sl, 0.02, 0.085), (0.016 + 0.5 * sl, -0.05, 0.128),
                 (0.02 + 0.9 * sl, -0.108, 0.142), (0.03 + 1.05 * sl, -0.128, 0.146))]

    def knee_local(self, j, s):
        """The knee, in the leg's (hip) frame."""
        return self.leg_points(j, s)[1]

    def foot_local(self, j, s):
        """The claw tip, in the knee's frame."""
        P = self.leg_points(j, s)
        return P[4] - P[1]

    def tail(self):
        """The telson, a short rounded plate at the very back, and the uropods flush beside it."""
        b = self.body
        j = len(b.names) - 1
        nm = b.names[j]
        sx = self.sx()
        X = -b.R[j] * sx * 0.9 * (1 - self.skew * (1 - self.cu()))
        x = X - b.xc[j] * sx
        t = Comp('telson', nm, self.shell_mat(j), step=0.003)
        F = self.surf_frame(j, x, 0.0, -0.004)
        t.ell(F[:3, 3], (0.05, 0.014, 0.07), R=F[:3, :3], k=0.006)
        for s in (-1, 1):
            Fu = self.surf_frame(j, x - 0.01, s * 0.62, -0.004)
            t.ell(Fu[:3, 3], (0.045, 0.011, 0.04), R=Fu[:3, :3], k=0.004)
        return [t]

    def extras(self):
        return []

    # ------------------------------------------------------------ surface helpers
    def bulge_at(self, j):
        """The crown of plate j's swell: toward its back edge, so each plate rolls over onto the
        next like a shingle and its front dips under the plate before it."""
        b = self.body
        return b.xc[j] - (0.3 * b.w[j] / 2 if j < len(b.names) - 1 else 0.0)

    def bulge_width(self, j):
        b = self.body
        return max(0.05, b.w[j] / 2 * (1.4 if j < len(b.names) - 1 else 1.1))

    def sx(self):
        cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
        return 1.0 + (self.stretch - 1.0) * (1 - cu)

    def sq(self):
        cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
        return self.square + (2.0 - self.square) * cu

    def surf(self, j, x, ang, lift=0.0):
        """A point on band j's outside (plate frame) and its normal: x along
        the body from the band's middle, ang round the arch from the top (+ to
        its left), lift outward. Beyond +-pi/2 it runs on down the flank."""
        b = self.body
        R, W = b.R[j], self.band_W(j)
        sx = self.sx()
        X = b.xc[j] * sx + x                         # along the band (its slab), design units
        Rx = R * sx
        p_ = self.sq()
        t_ = self.cuts[j][1]
        ct, st = math.cos(t_), math.sin(t_)
        ca, sa = math.cos(ang), math.sin(ang)
        den = abs(ca / R) ** p_ + abs(sa / W) ** p_
        want = X * self.kx(X)                        # where it must land along the band, as built
        lx = X
        for _ in range(6):                           # find the point of the level loaf over it
            tt = (max(0.0, 1 - abs(lx / Rx) ** p_) / den) ** (1 / p_)
            q = np.array((lx * self.kx(lx), tt * ca, tt * sa))
            got = ct * q[0] - st * q[1]
            lx = lx + (want - got) / max(0.3, self.kx(lx) * ct)
        tt = (max(0.0, 1 - abs(lx / Rx) ** p_) / den) ** (1 / p_)
        ql = np.array((lx, tt * ca, tt * sa))
        g = np.array((np.sign(ql[0]) * abs(ql[0] / Rx) ** (p_ - 1) / Rx, np.sign(ql[1]) * abs(ql[1] / R) ** (p_ - 1) / R,
                      np.sign(ql[2]) * abs(ql[2] / W) ** (p_ - 1) / W))
        k_ = self.kx(lx)                             # into the skewed loaf
        ql = ql * np.array((k_, 1.0, 1.0))
        g = g / np.array((k_, 1.0, 1.0))
        Rt = np.array(((ct, -st, 0.0), (st, ct, 0.0), (0.0, 0.0, 1.0)))   # loaf -> band frame
        p = Rt @ ql
        n = _n(Rt @ g)
        cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
        u2 = ((X - self.bulge_at(j) * sx) / (self.bulge_width(j) * sx)) ** 2
        sink = self.bulge * (1 + (self.bulge_ball - 1) * cu) * min(0.2 * u2 + 0.8 * u2 * u2 * u2, 3.0)
        return p + n * (lift - sink), n

    def kx(self, x):
        """The skew's stretch along the body at design-space x (the current curl)."""
        cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
        sk = self.skew * (1 - cu)
        return np.where(np.asarray(x) > 0, 1 + sk, 1 - sk) if np.ndim(x) else (1 + sk if x > 0 else 1 - sk)

    def on_shell(self, j, x, ang, margin=0.06):
        """Is this surface point really there (above the belly cut)?"""
        p, n = self.surf(j, x, ang)
        yc, tilt = self.cuts[j]
        return -math.sin(tilt) * p[0] + math.cos(tilt) * p[1] - yc > margin

    def surf_frame(self, j, x, ang, lift=0.0, roll=0.0):
        """A 4x4 frame on the surface: y out of the surface, x along the body."""
        p, n = self.surf(j, x, ang, lift)
        Rm = frame_from(np.array((1.0, 0, 0)) - n * n[0], n) if abs(n[0]) < 0.95 else frame_from((0, 0, 1.0), n)
        Rm = frame_from(Rm[:, 0], Rm[:, 1])
        return affine(Rm @ rot_y(roll), p)

    # ------------------------------------------------------------ paint coordinates
    def plate_coords(self, j, L):
        """u: -1 back edge .. +1 front edge, ang: round the arch from the top,
        h: height above the belly cut, rho: distance from the roll axis."""
        b = self.body
        hw = b.w[j] / 2
        yc, tilt = self.cuts[j]
        X = L[..., 0] / self.kx(L[..., 0])
        u = (X - b.xc[j] * self.stretch) / (hw * self.stretch)
        ly = -math.sin(tilt) * L[..., 0] + math.cos(tilt) * L[..., 1]
        ang = np.arctan2(L[..., 2] / self.band_W(j), ly / b.R[j])
        h = ly - yc
        rho = np.hypot(L[..., 0], L[..., 1])
        return u, ang, h, rho

    def body_t(self, node, L):
        """0 at the front of the body .. 1 at the back, for points on a band (node frame)."""
        b = self.body
        if node not in b.names:
            return np.zeros(L.shape[:-1])
        ext = b.R0 * self.stretch
        return np.clip((ext * 0.8 - L[..., 0]) / (ext * 1.6), 0, 1)


    # ------------------------------------------------------------ the paint
    def pattern(self, node, L):
        """The colour morph's fields at points on a plate (node frame), each 0..1: mottle (dark
        pigment patches), spot (the pale spots in rows), edge (the paler worn posterior rim and
        lateral margin), speck (fine dark speckles)."""
        b = self.body
        L = np.asarray(L, float)
        j = b.names.index(node) if node in b.names else -1
        seed = 3.7 * (j + 2)
        mott = _noise(L, 11.0, seed) * 0.55 + _noise(L, 30.0, seed + 3.1) * 0.45
        speck = _noise(L, 52.0, seed + 5.3)
        if j < 0:
            z = np.zeros(len(L))
            return mott, z, z, speck
        u, ang, h, rho = self.plate_coords(j, L)
        wob = (_noise(L, 26.0, seed + 11.0) - 0.5) * 0.75
        sp = np.zeros(len(L))
        if j < len(b.names) - 3 or self.pleon_spots:
            for a0 in self.spot_rows:
                for s in (-1, 1):
                    a = s * (a0 + 0.07 * math.sin(j * 2.1 + a0 * 5 + s))
                    u0 = self.spot_u + 0.14 * math.sin(j * 1.7 + s * a0 * 3)
                    d = np.hypot((ang - a) / self.spot_r[0], (u - u0) / self.spot_r[1]) + wob
                    sp = np.maximum(sp, 1 - smoothstep(0.7, 1.0, d))
        rim = smoothstep(-0.86, -0.98, u) * (j < len(b.names) - 1)
        marg = 1 - smoothstep(0.012, 0.06, h + (_noise(L, 30.0, seed) - 0.5) * 0.03)
        edge = np.maximum(rim, marg)
        return mott, sp, edge, speck

    pleon_spots = False
    shell_mats = ('shell',)

    def col3d(self, comp, L, N):
        """Vertex colours (n,3) in 0..1 for a component's vertices (node frame)."""
        M = self.MATS
        base = np.tile(np.asarray(M[comp.mat]['base'], float)[None], (len(L), 1))
        L = np.asarray(L, float)
        if comp.mat in self.shell_mats:
            mott, sp, edge, speck = self.pattern(comp.node, L)
            base = _mix(base, M['shell2']['base'], smoothstep(0.38, 0.8, mott) * self.mottle_k)
            if 'spot' in M:
                base = _mix(base, M['spot']['base'], sp * self.spot_k)
            if 'edge' in M:
                base = _mix(base, M['edge']['base'], edge * self.edge_k)
            base = base * (1 - self.speck_k * smoothstep(0.7, 0.8, speck))[:, None]
            if comp.node == 'head':                  # the faint dark facet patch on each side of the head
                for s in (-1, 1):
                    d = np.linalg.norm((L - np.array((0.012, 0.024, s * self.head_r[2] * 0.86))) / (0.02, 0.016, 0.03),
                                       axis=1)
                    base = _mix(base, np.asarray(M['shell2']['base']) * 0.55, (1 - smoothstep(0.6, 1.0, d)) * 0.6)
        elif comp.mat in ('leg', 'ant'):             # the joints a shade darker
            base = base * (0.9 + 0.1 * _noise(L, 40.0, 1.0))[:, None]
        base = base * (0.93 + 0.14 * _noise(L, 85.0, 2.0))[:, None]   # micro mottling of the cuticle
        return np.clip(base, 0, 1)

    def px_paint(self, S):
        """Sprite paint: the same fields, as material swaps dithered at their edges."""
        mi = self.mat_names.index
        mat = S['mat']
        h_, w_ = mat.shape
        yy, xx = np.mgrid[0:h_, 0:w_]
        dz = BAYER4[yy % 4, xx % 4]
        shells = [mi(m) for m in self.shell_mats if m in self.MATS]
        for nm in self.body.names + ['head']:
            sel = S['hit'] & (S['nodename'] == nm) & np.isin(mat, shells)
            if not sel.any():
                continue
            mott, sp, edge, speck = self.pattern(nm, S['L'][sel])
            f = lambda v: self._full(sel, v)
            m2 = sel & (f(smoothstep(0.42, 0.72, mott) * self.mottle_k) > 0.3 + 0.5 * dz)
            mat[m2] = mi('shell2')
            if 'edge' in self.MATS:
                mat[sel & (f(edge * self.edge_k) > 0.25 + 0.4 * dz)] = mi('edge')
            if 'spot' in self.MATS:
                mat[sel & (f(sp * self.spot_k) > 0.3 + 0.4 * dz)] = mi('spot')
            S['idx'][sel & (f(speck) > 0.74)] -= 1
        self.px_extra(S)

    def px_extra(self, S):
        pass

    @staticmethod
    def _full(sel, v):
        out = np.zeros(sel.shape)
        out[sel] = v
        return out


DESIGNS = {}


def design(cls):
    DESIGNS[cls.name] = cls
    return cls


def plate_index(node):
    from pillbug_model import PARTS
    names = [p[0] for p in PARTS]
    return names.index(node) if node in names else -1


def _dome(c, F, r, h, k=0.006, sink=0.004, R=None):
    p = F[:3, 3] - F[:3, 1] * sink
    c.ell(p, (r, h, r * 0.94), R=F[:3, :3] if R is None else R, k=k)


def _mats(shell, shell2, spot, edge, limb, belly=None, rough=0.42, clear=0.25):
    """The usual materials of a morph, from its colours."""
    return {'shell': cuticle(shell, rough, clear), 'shell2': cuticle(shell2, rough, clear),
            'spot': cuticle(spot, rough, clear), 'edge': cuticle(edge, rough * 0.9, clear),
            'mouth': cuticle(tuple(int(v * 0.6) for v in limb), 0.55, 0), 'ant': cuticle(limb, 0.48, 0.1),
            'leg': cuticle(limb, 0.5, 0.1), 'belly': cuticle(belly or limb, 0.6, 0)}


def _edge_row(design, j, angs, x_off, r, h, comp, sink=0.003):
    """A row of small domes across plate j near its posterior edge."""
    b = design.body
    x = -(b.w[j] / 2) * design.sx() + x_off
    for a in angs:
        if design.on_shell(j, x, a, 0.03):
            _dome(comp, design.surf_frame(j, x, a, 0.0), r, h, sink=sink)


# ====================================================================== 1. Ashbark
@design
class Ashbark(Design):
    name = 'ashbark'
    title = 'Ashbark'
    blurb = ('A grey bark morph from the Ashwood: ash-grey plates mottled darker, broken by charcoal '
             'fissure markings, pale spots along the edges and a faint violet glow down in the seams.')
    MATS = _mats((122, 120, 118), (74, 72, 74), (176, 172, 160), (150, 148, 142), (104, 98, 96), belly=(140, 134, 128))
    MATS['fissure'] = cuticle((44, 42, 48), 0.55, 0.1)
    MATS['glow'] = dict(ramp=[(70, 46, 110), (104, 70, 160), (150, 116, 210), (196, 176, 240)],
                        base=(0.5, 0.36, 0.78), rough=0.5, metal=0.0, emit=(0.5, 0.28, 0.9), emit_k=0.9)
    spot_k = 0.55
    FISS = ((0, 0.45, 0.0), (0, -0.75, 0.4), (1, 1.0, 0.2), (1, -0.2, 0.0), (2, -0.95, 0.7), (3, 0.62, 0.0),
            (3, -0.4, 0.3), (4, 1.1, 0.0), (4, 0.1, 0.0), (5, -0.6, 0.0), (5, 0.75, 0.0), (6, 0.3, 0.0),
            (6, -1.05, 0.2), (7, 0.5, 0.0), (8, -0.4, 0.3))

    def fissure(self, j, L):
        """Distance (in arch angle) to the nearest charcoal fissure on the plate: thin, wavy, fore and aft."""
        u, ang, h, rho = self.plate_coords(j, L)
        d = np.full(ang.shape, 9.0)
        for (jj, a, ph) in self.FISS:
            if jj != j:
                continue
            wob = 0.06 * np.sin(u * 2.6 + ph * 5) + 0.02 * (_noise(L, 14.0, ph) - 0.5)
            d = np.minimum(d, np.abs(ang - a - wob) / (0.55 + 0.45 * (1 - np.abs(u))))
        return d

    def extras(self):
        out = []
        b = self.body
        cu = self.cu()
        sx = self.sx()
        for j in range(len(b.names) - 1):          # the spirit glow: a thin core under each crease
            nm = b.names[j]
            yc, tilt = self.cuts[j]
            x0 = (b.xc[j] - b.w[j] / 2) * sx
            g = Comp(f'{nm}_glow', nm, 'glow', step=0.006)
            Rg = min(b.R[j], b.R[j + 1]) * (0.955 - 0.3 * cu)        # (rolled up, it sinks out of sight)
            Wg = min(self.band_W(j), self.band_W(j + 1)) * 0.94
            g.plate(np.eye(4), Rg, Wg, 0.03 * sx, yc + 0.012 + self.lobe * (1 - cu), 0.01, xoff=x0, tilt=tilt,
                    flare=self.flare * 0.5 * (1 - 0.7 * cu), rim=self.rim_w, square=self.sq(), stretch=sx,
                    skew=self.skew * (1 - cu))
            out.append(g)
        return out

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        if comp.mat == 'shell' and comp.node in self.body.names:
            j = self.body.names.index(comp.node)
            t = 1 - smoothstep(0.03, 0.06, self.fissure(j, L))
            base = _mix(base, self.MATS['fissure']['base'], t * 0.9)
        return base

    def px_extra(self, S):
        mi = self.mat_names.index
        mat = S['mat']
        for j, nm in enumerate(self.body.names):
            sel = S['hit'] & (S['nodename'] == nm) & np.isin(mat, [mi('shell'), mi('shell2'), mi('spot'), mi('edge')])
            if sel.any():
                mat[sel & (self._full(sel, self.fissure(j, S['L'][sel])) < 0.07)] = mi('fissure')


# ====================================================================== 2. Mistberry
@design
class Mistberry(Design):
    name = 'mistberry'
    title = 'Mistberry'
    blurb = ('A deep blue-plum morph from the berry thickets, its back dusted with a pale waxy bloom '
             'like a sloe, faint spots along the plate edges.')
    MATS = _mats((50, 56, 108), (86, 42, 86), (112, 112, 156), (96, 90, 140), (60, 52, 84), belly=(92, 86, 120),
                 rough=0.5)
    MATS['bloom'] = cuticle((150, 152, 186), 0.75, 0)
    spot_k = 0.4
    mottle_k = 0.75

    def bloom(self, node, L):
        """The waxy bloom: over the back, in soft patches, rubbed off the edges."""
        b = self.body
        j = b.names.index(node) if node in b.names else 0
        u, ang, h, rho = self.plate_coords(j, L)
        return smoothstep(1.1, 0.35, np.abs(ang)) * (0.45 + 0.7 * _noise(L, 9.0, 2.0 + j)) * smoothstep(-0.95, -0.7, u)

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        if comp.mat == 'shell' and comp.node in self.body.names:
            base = _mix(base, self.MATS['bloom']['base'], np.clip(self.bloom(comp.node, L) - 0.2, 0, 0.7) * 0.75)
        return base

    def px_extra(self, S):
        mi = self.mat_names.index
        mat = S['mat']
        h_, w_ = mat.shape
        yy, xx = np.mgrid[0:h_, 0:w_]
        for nm in self.body.names:
            sel = S['hit'] & (S['nodename'] == nm) & np.isin(mat, [mi('shell'), mi('shell2')])
            if sel.any():
                bl = self._full(sel, self.bloom(nm, S['L'][sel]))
                mat[sel & (bl > 0.62 + 0.3 * BAYER4[yy % 4, xx % 4])] = mi('bloom')


# ====================================================================== 3. Ember
@design
class Ember(Design):
    name = 'ember'
    title = 'Ember'
    blurb = ('An orange-red morph (like the real orange vigor) from the hearth country, finely speckled '
             'dark, with a row of short tubercles along the back edge of each plate.')
    MATS = _mats((214, 92, 34), (160, 52, 24), (240, 168, 92), (232, 140, 70), (170, 84, 46), belly=(214, 150, 108))
    MATS['tubercle'] = cuticle((198, 76, 30), 0.45, 0.2)
    speck_k = 0.4
    spot_k = 0.5
    mottle_k = 0.35

    def extras(self):
        out = []
        b = self.body
        for j, nm in enumerate(b.names[:7]):
            c = Comp(f'{nm}_tubercles', nm, 'tubercle', step=0.0028)
            _edge_row(self, j, (-1.25, -0.85, -0.42, 0.0, 0.42, 0.85, 1.25), 0.03, 0.017, 0.016, c)
            out.append(c)
        return out


# ====================================================================== 4. Ironclad
@design
class Ironclad(Design):
    name = 'ironclad'
    title = 'Ironclad'
    blurb = ('From the Iron Roads: a gunmetal miniature in painted metal, rows of rivet-like tubercles '
             'along its plates, the paint worn bright on every edge.')
    MATS = _mats((92, 96, 104), (58, 60, 68), (118, 122, 130), (168, 172, 178), (70, 72, 78), belly=(84, 86, 92),
                 rough=0.36, clear=0.0)
    for _k in ('shell', 'shell2', 'spot', 'edge'):
        MATS[_k]['metal'] = 0.7
    MATS['edge']['rough'] = 0.24
    MATS['edge']['metal'] = 0.95
    MATS['rivet'] = dict(cuticle((132, 136, 144), 0.28, 0), metal=0.9)
    spot_k = 0.3
    edge_k = 0.85
    mottle_k = 0.45

    def extras(self):
        out = []
        b = self.body
        for j, nm in enumerate(b.names[:7]):
            c = Comp(f'{nm}_rivets', nm, 'rivet', step=0.0026)
            _edge_row(self, j, (-1.3, -0.95, -0.6, -0.25, 0.25, 0.6, 0.95, 1.3), 0.028, 0.013, 0.011, c)
            out.append(c)
        return out


# ====================================================================== 5. Silence Root
@design
class SilenceRoot(Design):
    name = 'silence_root'
    title = 'Silence Root'
    blurb = ('A bone-white morph from under the old roots, ivory plates clouded with cold blue-grey '
             'mottling; it sat so still the moss grew on its stones.')
    MATS = _mats((222, 214, 196), (128, 140, 160), (240, 236, 224), (236, 230, 214), (196, 188, 172), belly=(214, 206, 190),
                 rough=0.46)
    mottle_k = 0.85
    spot_k = 0.5
    speck_k = 0.25


# ====================================================================== 6. Amanita
@design
class Amanita(Design):
    name = 'amanita'
    title = 'Amanita'
    blurb = ('A red and white morph (after the real klugii) from the mushroom glades: deep red plates '
             'with raised white wart-like spots, a thin gold ring on one antenna and a fine gold chain round its middle.')
    MATS = _mats((178, 30, 28), (120, 18, 22), (238, 232, 222), (204, 70, 60), (120, 40, 36), belly=(170, 120, 110))
    MATS['wart'] = cuticle((240, 236, 226), 0.55, 0.15)
    MATS['gold'] = dict(cuticle((222, 176, 74), 0.22, 0), metal=1.0)
    spot_rows = (0.5, 1.15)
    spot_k = 0.95
    spot_r = (0.14, 0.42)
    mottle_k = 0.35
    pleon_spots = True

    def extras(self):
        out = []
        b = self.body
        # the raised white warts, sitting on the pale spots (two rows each side, a mid-line one here and there)
        for j, nm in enumerate(b.names[:8]):
            c = Comp(f'{nm}_warts', nm, 'wart', step=0.0026)
            for a0 in self.spot_rows:
                for s in (-1, 1):
                    a = s * (a0 + 0.07 * math.sin(j * 2.1 + a0 * 5 + s))
                    u0 = self.spot_u + 0.14 * math.sin(j * 1.7 + s * a0 * 3)
                    x = u0 * b.w[j] / 2 * self.sx()
                    if self.on_shell(j, x, a, 0.03):
                        r = 0.026 + 0.006 * math.sin(j * 3.1 + s + a0)
                        _dome(c, self.surf_frame(j, x, a, 0.0), r, r * 0.4, sink=0.003)
            if j % 2 == 1:
                F = self.surf_frame(j, -0.1 * b.w[j] * self.sx(), 0.0, 0.0)
                _dome(c, F, 0.02, 0.008, sink=0.003)
            out.append(c)
        # the fine gold chain round T4, flank to flank over its back
        j = 3
        ch = Comp('chain', b.names[j], 'gold', step=0.0018)
        angs = np.linspace(-1.62, 1.62, 31)
        for k, a in enumerate(angs):
            F = self.surf_frame(j, 0.0, a, 0.008)
            p, nrm = F[:3, 3], F[:3, 1]
            tg = _n(self.surf_frame(j, 0.0, a + 0.01, 0.008)[:3, 3] - p)
            if k % 2 == 0:
                Rl = frame_from(tg, nrm)
                Rl = np.column_stack([Rl[:, 0], Rl[:, 2], Rl[:, 1]])
            else:
                Rl = frame_from(tg, np.cross(tg, nrm))
                Rl = np.column_stack([Rl[:, 0], Rl[:, 2], -Rl[:, 1]])
            ch.tor(p, 0.013, 0.0042, R=Rl)
        out.append(ch)
        return out

    def antennae(self):
        out = super().antennae()
        g = Comp('ring', 'antf_l', 'gold', step=0.0015)
        g.tor((0.03, 0, 0), 0.0155, 0.0035, R=rot_z(math.pi / 2))
        out.append(g)
        return out


ORDER = ['ashbark', 'mistberry', 'ember', 'ironclad', 'silence_root', 'amanita']


def get(name):
    return DESIGNS[name]()
