"""The six pill bug battle toys: their geometry on top of the shared body plan
(pillbug_model.py), their materials and their paint.

  ashbark       Ashwood Forest: silver-grey bark plates split by charcoal
                fissures in the ash-bark diamond weave, a violet spirit glow in
                the seams, a forked twig crest with one ash leaf, lichen
  mistberry     plump and round, dusky blue-violet with a pale waxy bloom like
                a berry's, a leaf crest on its brow, a berry crown for a tail
  ember         hearth red to orange, rows of blunt flame spikes with glowing
                tips, warm lights glowing in its belly
  ironclad      riveted dark iron plates with polished edges, a slotted visor
                and vents, a brass headlamp: a toy from the Iron Roads
  silence_root  bone-white and knobbly, pale root tendrils curling off its
                sides, cold blue-grey shadows
  amanita       a red amanita cap shell with white warts and a flared pink
                gilled rim, a gold ring on one antenna, a gold chain round its
                middle, a white belly panel, dark red hair (after the
                mushroom-hat lady)

Each design is a Design: a Body (the plate layout), where the head and legs
hang, build(curl) which returns the components (pillbug_sdf.Comp) node by
node, MATS (per material a pixel ramp dark -> light, hue-shifted, and PBR
values for the 3D export), and the paint: px_paint() nudges the sprite's
materials and ramp indices, col3d() gives the mesh its vertex colours. Both
read the same surface coordinates, fixed to each node, so the paint turns,
rolls and curls with the toy."""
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


def vramp(rgb, k=7, cool=(48, 36, 84), warm=(255, 246, 226), mid=0.6):
    """A hue-shifted pixel ramp round a mid colour: the darks lean cool and
    violet, the lights warm, like the shading on soft vinyl."""
    c = np.array(rgb, float)
    dark = c * 0.3 + np.array(cool) * 0.24
    light = np.minimum(255, c * 0.7 + np.array(warm) * 0.38)
    out = []
    for i in range(k):
        t = i / (k - 1)
        if t <= mid:
            col = dark + (c - dark) * (t / mid)
        else:
            col = c + (light - c) * ((t - mid) / (1 - mid))
        out.append(tuple(int(round(v)) for v in np.clip(col, 0, 255)))
    return out


def vinyl(rgb, rough=0.55, k=7, **kw):
    """A material: soft matte vinyl in this colour (pixel ramp, PBR values)."""
    return dict(ramp=vramp(rgb, k), base=tuple(np.array(rgb, float) / 255), rough=rough, metal=0.0, **kw)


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


EYE = dict(ramp=[(6, 6, 12), (16, 16, 26), (34, 34, 50), (70, 72, 96), (120, 124, 150)], base=(0.012, 0.012, 0.02),
           rough=0.06, metal=0.0, clear=1.0)


class Design:
    name = 'base'
    title = 'Pill bug'
    blurb = ''
    R0, W0 = 0.7, 0.57          # roll radius, half width (before the skirt flares)
    drop = 0.36                 # the belly line, below the roll axis
    stretch = 1.06              # walking, the loaf is this much longer than it is round
    square = 2.2                # how square the loaf is (2: a ball, more: a loaf with upright sides)
    clearance = 0.004
    head_pitch = 0.0
    bulge = 0.034               # how deep the soft creases between the bands are
    bulge_ball = 0.3            # ... and how much of that is left in the ball
    rim_w = 0.14
    head_tuck = 0.0
    head_at = (0.47, -0.21)     # the head's pivot, forward of and below the roll axis (walking)
    scoop = dict(c=(0.72, -0.36), r=(0.22, 0.47, 0.41), rnd=0.15, k=0.04)  # the cave under the hood's brim
    ant_spread, ant_raise, ant_bend = 0.55, -0.3, 0.3
    ant_len0 = 0.07
    ant_len1 = 0.08
    ant_r = 0.032
    eye_r = 0.085               # the eyes: big glossy ovals tucked under the visor's corners
    eye_at = (0.17, -0.005, 0.225)
    visor = dict(c=(0.18, 0.15), r=(0.07, 0.15, 0.35), tilt=0.28, rnd=0.07)
    plate_round = 0.03
    lip_h = 0.0                # how proud the back lip stands (0: none, the plates just bulge)
    lip_w = 0.075
    flare = 0.1                # the skirt: each band's ends flare out into a rounded lobe at the ground
    curl = 0.0
    MATS = {}

    def __init__(self):
        self.body = Body(self.R0, self.W0, self.drop)
        b = self.body
        self.cuts = belly_cuts(b, self.drop)
        b.cuts = self.cuts
        from pillbug_model import walk_plates
        T1 = walk_plates(b)[0]
        self.T1w = T1
        self.head_pivot = (np.linalg.inv(T1) @ np.array((self.head_at[0] * self.stretch, self.head_at[1], 0.0,
                                                          1.0)))[:3]
        self.ant_base = np.array((0.08, -0.08, 0.31))
        self.mat_names = list(self.MATS)

    # ------------------------------------------------------------ geometry
    def build(self, curl=0.0):
        """The components for a pose: the plates' ends narrow as it curls, so
        the sides of the ball close like the spokes of a wheel."""
        self.curl = curl
        comps = []
        b = self.body
        for j, nm in enumerate(b.names):
            comps += self.plate(j, nm)
        comps += self.head()
        comps += self.antennae()
        comps += self.legs()
        comps += self.extras()
        return [c for c in comps if c.prims]

    def shell_mat(self, j):
        return 'shell'

    def plate(self, j, nm):
        """One body band: a thick slab of the shell whose arch is nearly square
        (a loaf), its ends flaring into a rounded lobe at the ground, swelling
        between soft creases; the belly plate under it."""
        b = self.body
        R, W = b.R[j], b.W[j]
        hw = b.w[j] / 2
        yc, tilt = self.cuts[j]
        c = Comp(f'{nm}_shell', nm, self.shell_mat(j), step=0.007)
        rnd = self.plate_round
        cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
        sq = self.sq()
        sx = self.sx()
        bul = self.bulge * (1 + (self.bulge_ball - 1) * cu)
        c.plate(np.eye(4), R, W, b.hw[j] * sx, yc, rnd, xoff=b.xoff[j] * sx, tilt=tilt,
                flare=self.flare * (1 - 0.7 * cu), bulge=bul, rim=self.rim_w, tuck=0.1 * cu, square=sq,
                bulge_c=self.bulge_at(j) * sx, bulge_w=self.bulge_width(j) * sx, stretch=sx)
        if j == 0:                                   # the cave under the hood's brim, where the face sits
            sc = self.scoop                          # (given level, walking: into T1's frame)
            Ti = np.linalg.inv(self.T1w)
            cb = (Ti @ np.array((sc['c'][0] * sx, sc['c'][1], 0.0, 1.0)))[:3]
            c.box(cb, sc['r'], R=Ti[:3, :3], rnd=sc['rnd'], k=sc['k'], op=SUB)
        lw = self.lip_w
        if self.lip_h > 0:
            c.plate(np.eye(4), R + self.lip_h, W * 0.9, lw / 2, yc + 0.02, rnd * 0.8, xoff=b.xc[j] - hw + lw / 2,
                    tilt=tilt, k=0.03, square=sq)
        out = [c]
        if nm == 't4':                              # a recessed hub that closes the ball's sides
            hub = Comp('hub', nm, self.shell_mat(j), step=0.009)
            hub.ell((0, 0, 0), (0.3, 0.3, W * 0.965))
            hub.box((0, yc - 0.5, 0), (0.6, 0.5, W * 1.2), op=SUB)
            out.append(hub)
        if j > 0 and (nm.startswith('t') or nm in ('p1', 'p2')):
            s = Comp(f'{nm}_belly', nm, 'belly', step=0.008)
            Rb = rot_z(tilt)                          # level with the belly line
            nrm = Rb @ np.array((0, 1.0, 0))
            ctr = Rb @ np.array((0.0, yc, 0)) + nrm * 0.035
            wz = W * (0.66 if nm.startswith('t') else 0.58)
            s.box(ctr + np.array((b.xc[j] * sx, 0, 0)), (hw * 0.9 * sx, 0.05, wz * 0.9), R=Rb, rnd=0.04)
            out.append(s)
        return out

    def hip_local(self, j, s):
        yc, tilt = self.cuts[j]
        n = np.array((-math.sin(tilt), math.cos(tilt), 0))
        x = self.body.xc[j] * self.stretch - (0.12 if j == 0 else 0.0)
        return n * (yc + 0.075) + np.array((x, 0, s * (0.3 if j == 0 else 0.4) * self.body.W[j]))

    def visor_frame(self):
        v = self.visor
        return affine(rot_z(v['tilt']), (v['c'][0], v['c'][1], 0.0))

    def head(self):
        """The face, under the hood: a broad smooth visor plate that overhangs
        it like a helmet brim, and under and behind it the face itself, a
        recessed darker plate with two big glossy eyes peeking from under the
        brim's corners, round cheek lobes and tiny mouthparts."""
        v = self.visor
        vis = Comp('visor', 'head', self.visor_mat(), step=0.005)
        Rv = rot_z(v['tilt'])
        c0 = np.array((v['c'][0], v['c'][1], 0.0))
        vis.box(c0, v['r'], R=Rv, rnd=v['rnd'])
        # curved in plan like the hood above it: the corners swept back, the middle a little proud
        vis.ell(c0 + Rv @ np.array((-0.2, 0, 0)), (0.2 + v['r'][0], v['r'][1] * 1.6, v['r'][2] * 1.12), R=Rv,
                k=0.03, op=INTER)
        f = Comp('face', 'head', 'head', step=0.005)
        f.ell((0.0, 0.05, 0), (0.18, 0.16, 0.3))                          # the face, recessed under the brim
        for s in (-1, 1):
            f.ell((0.09, -0.09, 0.12 * s), (0.06, 0.045, 0.06), k=0.04)  # cheek lobes, between the eyes
        m = Comp('mouth', 'head', 'mouth', step=0.003)
        for s in (-1, 1):
            m.ell((0.135, -0.11, 0.03 * s), (0.022, 0.017, 0.022))
        e = Comp('eyes', 'head', 'eye', step=0.004)
        for s in (-1, 1):
            e.ell(self.eye_pos(s), (self.eye_r * 0.86, self.eye_r * 1.08, self.eye_r * 0.9), R=rot_y(-0.35 * s))
        return [vis, f, m, e]

    def visor_mat(self):
        return 'visor' if 'visor' in self.MATS else 'shell'

    def eye_pos(self, s):
        return np.array((self.eye_at[0], self.eye_at[1], self.eye_at[2] * s))

    def antennae(self):
        """Short stubby antennae from under the visor's sides, rounded tips."""
        out = []
        r = self.ant_r
        for s, side in ((1, 'l'), (-1, 'r')):
            a = Comp(f'ant_{side}', f'ant_{side}', 'ant', step=0.004)
            L0 = self.ant_len0
            a.ell((0.0, 0, 0), (r * 1.3, r * 1.25, r * 1.25))
            a.cap((0, 0, 0), (L0, 0, 0), r * 1.15, r)
            f = Comp(f'antf_{side}', f'antf_{side}', 'ant', step=0.004)
            L = self.ant_len1
            f.ell((0.0, 0, 0), (r * 1.05, r, r))
            f.cap((0, 0, 0), (L, 0, 0), r, r * 0.95)
            f.ell((L, 0, 0), (r * 1.3, r * 1.2, r * 1.2), k=0.015)          # a soft round tip
            out += [a, f]
            out += self.ant_tip(side, (L + 0.02, 0, 0))
        return out

    def ant_tip(self, side, p):
        return []

    def legs(self):
        """Seven pairs of stubby legs; only the front feet peek out under the skirt."""
        out = []
        for j in range(7):
            for s in (1, -1):
                li = j * 2 + (0 if s > 0 else 1)
                c = Comp(f'leg_{li}', f'leg_{li}', 'leg', step=0.005)
                c.cap((0, 0, 0), (0.01, -0.03, 0.05 * s), 0.034, 0.03, k=0.02)
                c.ell((0.02, -0.045, 0.06 * s), (0.04, 0.024, 0.034), k=0.02)
                out.append(c)
        return out

    def extras(self):
        return []

    # ------------------------------------------------------------ helpers for the armour
    def bulge_at(self, j):
        """The crown of band j's swell: towards its back edge, so each band rolls over onto the
        next like a shingle and its front dips under the band before it."""
        b = self.body
        return b.xc[j] - (0.3 * b.w[j] / 2 if 0 < j < len(b.names) - 1 else 0.0)

    def bulge_width(self, j):
        b = self.body
        return max(0.075, b.w[j] / 2 * (1.3 if 0 < j < len(b.names) - 1 else 1.0))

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
        R, W = b.R[j], b.W[j]
        sx = self.sx()
        Rx = R * sx
        X = b.xc[j] * sx + x
        p_ = self.sq()
        ca, sa = math.cos(ang), math.sin(ang)
        den = abs(ca / R) ** p_ + abs(sa / W) ** p_
        t = (max(0.0, 1 - abs(X / Rx) ** p_) / den) ** (1 / p_)
        p = np.array((X, t * ca, t * sa))
        g = np.array((np.sign(p[0]) * abs(p[0] / Rx) ** (p_ - 1) / Rx, np.sign(p[1]) * abs(p[1] / R) ** (p_ - 1) / R,
                      np.sign(p[2]) * abs(p[2] / W) ** (p_ - 1) / W))
        n = _n(g)
        cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
        u2 = ((X - self.bulge_at(j) * sx) / (self.bulge_width(j) * sx)) ** 2
        sink = self.bulge * (1 + (self.bulge_ball - 1) * cu) * min(0.35 * u2 + 0.65 * u2 * u2, 3.0)
        return p + n * (lift - sink), n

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
        u = (L[..., 0] - b.xc[j] * self.stretch) / (hw * self.stretch)
        ang = np.arctan2(L[..., 2] / b.W[j], L[..., 1] / b.R[j])
        h = -math.sin(tilt) * L[..., 0] + math.cos(tilt) * L[..., 1] - yc
        rho = np.hypot(L[..., 0], L[..., 1])
        return u, ang, h, rho

    def body_t(self, node, L):
        """0 at the front of the body .. 1 at the back, for points on a band (node frame)."""
        b = self.body
        if node not in b.names:
            return np.zeros(L.shape[:-1])
        ext = b.R0 * self.stretch
        return np.clip((ext * 0.8 - L[..., 0]) / (ext * 1.6), 0, 1)

    def px_paint(self, S):
        """Sprite paint hook. S: dict with 'mat' (material index per pixel, may
        be changed), 'idx' (ramp index, may be nudged), 'nodename' (node per
        pixel), 'L' local coords, 'hit', 'n'. The base paints the body's
        colour running from 'shell' at the head to 'shell2' at the tail, the
        change dithered across the middle bands."""
        if 'shell2' not in self.MATS:
            return
        mi = self.mat_names.index
        mat = S['mat']
        sel = S['hit'] & (mat == mi('shell'))
        if not sel.any():
            return
        h, w = mat.shape
        yy, xx = np.mgrid[0:h, 0:w]
        t = np.zeros((h, w))
        for nm in self.body.names:
            m = sel & (S['nodename'] == nm)
            if m.any():
                t[m] = self.body_t(nm, S['L'][m])
        a, b_ = self.grad_at
        back = sel & (t > a + (b_ - a) * BAYER4[yy % 4, xx % 4])
        mat[back] = mi('shell2')

    grad_at = (0.36, 0.64)           # where the colour change is dithered, front .. back

    def col3d(self, comp, L, N):
        """Vertex colours (n,3) in 0..1 for a component's vertices (node frame):
        the shell runs softly from 'shell' to 'shell2', a little mottled."""
        m = self.MATS[comp.mat]
        base = np.tile(np.asarray(m['base'], float)[None], (len(L), 1))
        if comp.mat == 'shell' and 'shell2' in self.MATS and comp.node in self.body.names:
            a, b_ = self.grad_at
            t = self.body_t(comp.node, L) + (_noise(L, 2.4, 4.0) - 0.5) * 0.3
            t = smoothstep(a - 0.16, b_ + 0.16, t)[:, None]
            base = base * (1 - t) + np.asarray(self.MATS['shell2']['base'], float) * t
        return base


DESIGNS = {}


def design(cls):
    DESIGNS[cls.name] = cls
    return cls


def plate_index(node):
    from pillbug_model import PARTS
    names = [p[0] for p in PARTS]
    return names.index(node) if node in names else -1


def _noise(P, f, seed=0.0):
    return vnoise(np.asarray(P, float) + seed, f)


# ====================================================================== 1. Ashbark
@design
class Ashbark(Design):
    name = 'ashbark'
    title = 'Ashbark'
    blurb = 'An Ashwood Forest bug: silver bark plates split by charcoal fissures, a spirit glowing violet in the seams.'
    plate_round = 0.03
    lip_h = 0.0
    MATS = {
        'shell': dict(ramp=[(34, 30, 44), (56, 52, 66), (84, 82, 94), (116, 116, 124), (150, 152, 156), (186, 188, 188),
                            (218, 220, 214)], base=(0.56, 0.56, 0.56), rough=0.82, metal=0.0),
        'fissure': dict(ramp=[(18, 16, 24), (30, 28, 38), (46, 42, 54), (64, 60, 72)], base=(0.09, 0.085, 0.1),
                        rough=0.95, metal=0.0),
        'lichen': dict(ramp=[(58, 74, 66), (88, 110, 92), (124, 146, 116), (164, 180, 142), (198, 208, 170)],
                       base=(0.52, 0.6, 0.47), rough=0.95, metal=0.0),
        'glow': dict(ramp=[(84, 44, 140), (134, 82, 208), (182, 132, 246), (224, 196, 255)], base=(0.55, 0.32, 0.95),
                     rough=0.4, metal=0.0, emit=(0.62, 0.3, 1.0), emit_k=2.2),
        'head': dict(ramp=[(28, 26, 36), (46, 44, 56), (70, 68, 80), (100, 100, 110), (134, 134, 140), (170, 170, 172)],
                     base=(0.36, 0.36, 0.38), rough=0.7, metal=0.0),
        'belly': dict(ramp=[(60, 54, 60), (96, 88, 88), (136, 128, 120), (176, 170, 156), (208, 204, 188)],
                      base=(0.62, 0.58, 0.52), rough=0.85, metal=0.0),
        'leg': dict(ramp=[(20, 18, 24), (36, 34, 42), (56, 54, 64), (82, 80, 90), (110, 108, 116)],
                    base=(0.2, 0.19, 0.22), rough=0.6, metal=0.0),
        'ant': dict(ramp=[(24, 20, 24), (42, 36, 38), (66, 58, 56), (94, 84, 78), (124, 114, 104)],
                    base=(0.3, 0.26, 0.24), rough=0.75, metal=0.0),
        'twig': dict(ramp=[(30, 24, 28), (52, 42, 42), (78, 66, 60), (108, 94, 82), (140, 126, 108)],
                     base=(0.36, 0.3, 0.26), rough=0.85, metal=0.0),
        'leaf': dict(ramp=[(40, 52, 50), (60, 82, 66), (88, 114, 84), (124, 146, 104), (164, 178, 132)],
                     base=(0.4, 0.5, 0.36), rough=0.7, metal=0.0),
        'eye': EYE,
    }

    def fissure(self, j, L):
        """The ash-bark weave: two families of wavy fissures crossing in long
        diamonds, running round the arch. -> (distance to a fissure, 0..0.5)"""
        u, ang, h, rho = self.plate_coords(j, L)
        v = ang * self.body.R[j]
        ph = j * 2.3
        wn = (_noise(L, 4.0, 1.7 * j) - 0.5) * 0.5
        w1 = 0.34 * np.sin(v * 3.3 + ph) + 0.1 * np.sin(v * 8.0 + 2 * ph) + wn
        s1 = u * 0.55 + w1 + 0.5
        s2 = u * 0.55 - w1 * 0.85 + 0.21 * j
        d1 = np.abs(np.mod(s1, 1.0) - 0.5)
        d2 = np.abs(np.mod(s2, 1.0) - 0.5)
        # the second family breaks off here and there, so the weave is uneven
        brk = _noise(L, 5.0, 11.0 + j) > 0.62
        return np.minimum(d1, np.where(brk, 0.5, d2))

    def lichen(self, j, L):
        n = _noise(L * (1, 1, 1), 7.0, 3.3 + j) * 0.65 + _noise(L, 17.0, 9.1) * 0.35
        u, ang, h, rho = self.plate_coords(j, L)
        return (n > 0.66) & (np.abs(ang) > 0.5) & (j % 3 != 1)

    def extras(self):
        out = []
        b = self.body
        # the spirit glowing in each seam, just under the lip of the plate in front
        for j in range(1, len(b.names)):
            nm = b.names[j]
            yc, tilt = self.cuts[j]
            hw = b.w[j] / 2
            g = Comp(f'{nm}_glow', nm, 'glow', step=0.005)
            g.plate(np.eye(4), b.R[j] - 0.012, b.W[j] * 0.97, 0.03, yc + 0.03, 0.01, xoff=hw + 0.0, tilt=tilt)
            out.append(g)
        # a forked twig crest on T1 with one ash leaf
        t = Comp('twig', 't1', 'twig', step=0.004)
        F = self.surf_frame(0, 0.04, 0.0, -0.02)
        base = F[:3, 3]
        up = F[:3, 1]
        fw = np.array((1.0, 0, 0))
        p1 = base + up * 0.16 + fw * 0.02
        p2 = p1 + up * 0.12 - fw * 0.07 + np.array((0, 0, 0.03))
        p3 = p1 + up * 0.08 + fw * 0.1 + np.array((0, 0, -0.04))
        t.cap(base, p1, 0.05, 0.036, k=0.02)
        t.cap(p1, p2, 0.034, 0.02, k=0.015)
        t.cap(p1, p3, 0.028, 0.016, k=0.015)
        t.ell(p1, (0.04, 0.036, 0.038), k=0.02)
        for q, r in ((p2, 0.02), (p3, 0.017)):
            t.ell(q, (r, r, r), k=0.01)
        out.append(t)
        lf = Comp('leaf', 't1', 'leaf', step=0.004)
        lp = p3 + np.array((0.08, 0.03, -0.05))
        Rl = frame_from(_n(lp - p3), (0, 1, 0.3)) @ rot_x(0.5)
        lf.ell(lp, (0.09, 0.012, 0.042), R=Rl)
        lf.cap(p3, lp - _n(lp - p3) * 0.07, 0.01, 0.008)
        out.append(lf)
        return out

    def px_paint(self, S):
        mi = self.mat_names.index
        mat, idx = S['mat'], S['idx']
        gl = S['hit'] & (mat == mi('glow'))
        idx[gl] = np.clip(idx[gl] - 3, 0, 1)                 # a faint glow, not neon
        for j, nm in enumerate(self.body.names):
            sel = S['hit'] & (S['nodename'] == nm) & (mat == mi('shell'))
            if not sel.any():
                continue
            L = S['L'][sel]
            d = self.fissure(j, L)
            m = mat[sel]
            ii = idx[sel]
            fz = d < 0.07
            m[fz] = mi('fissure')
            ii[fz] = np.clip(ii[fz] - 1, 0, 3)
            # the violet spirit shows in the deepest fissures
            deep = (d < 0.03) & (_noise(L, 11.0, 5.0 + j) > 0.66)
            m[deep] = mi('glow')
            ii[deep] = 0
            rim = ~fz & (d < 0.11)                  # the bark ridges catch the light
            ii[rim] = np.minimum(ii[rim] + 1, 6)
            lc = self.lichen(j, L) & ~fz
            m[lc] = mi('lichen')
            mat[sel] = m
            idx[sel] = ii

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        j = plate_index(comp.node)
        if comp.mat == 'shell' and j >= 0:
            d = self.fissure(j, L)
            n = _noise(L, 9.0, 1.0 + j)
            silver = ramp_at(self.MATS['shell']['ramp'], 0.46 + 0.16 * n)[..., :3]
            char = np.array((0.16, 0.15, 0.18))
            f = smoothstep(0.015, 0.09, d)[:, None]
            col = silver * (0.55 + 0.45 * f) * f + char * (1 - f)
            deep = (1 - smoothstep(0.004, 0.02, d))[:, None] * (_noise(L, 11.0, 5.0 + j)[:, None] > 0.62) * 0.7
            col = col * (1 - deep) + np.array((0.36, 0.2, 0.62)) * deep
            lc = self.lichen(j, L)[:, None] & (f > 0.9)
            col = np.where(lc, np.array((0.5, 0.58, 0.46)) * (0.9 + 0.2 * n[:, None]), col)
            return col
        if comp.mat in ('head', 'leg', 'ant', 'twig', 'belly'):
            n = _noise(L, 14.0, 2.0)[:, None]
            return base * (0.85 + 0.3 * n)
        return base

    def disp(self, comp, L):
        """Mesh only: the fissures carved into the bark."""
        j = plate_index(comp.node)
        if comp.mat != 'shell' or j < 0 or comp.name == 'hub':
            return None
        d = self.fissure(j, L)
        groove = (1 - smoothstep(0.0, 0.085, d)) * 0.026
        ridge = _noise(L, 23.0, 7.0) * 0.005
        return groove - ridge


# ====================================================================== 2. Mistberry
@design
class Mistberry(Design):
    name = 'mistberry'
    title = 'Mistberry'
    blurb = 'Plump as a berry in the morning mist: dusky violet plates under a pale bloom, a leaf crest, a berry crown.'
    R0, W0 = 0.72, 0.84
    fan_t, fan_p = 0.44, 0.3
    plate_round = 0.05
    lip_h = 0.0
    lip_w = 0.06
    eye_r = 0.205
    MATS = {
        'shell': dict(ramp=[(26, 22, 46), (40, 36, 70), (58, 54, 98), (80, 78, 128), (104, 104, 156), (132, 134, 182),
                            (164, 168, 204)], base=(0.25, 0.24, 0.44), rough=0.3, metal=0.0),
        'bloom': dict(ramp=[(50, 50, 92), (74, 78, 124), (104, 110, 156), (140, 148, 188), (178, 186, 216)],
                      base=(0.6, 0.64, 0.78), rough=0.95, metal=0.0),
        'head': dict(ramp=[(24, 20, 42), (38, 34, 64), (56, 52, 92), (78, 76, 122), (104, 104, 150), (134, 136, 178)],
                     base=(0.24, 0.23, 0.42), rough=0.35, metal=0.0),
        'belly': dict(ramp=[(70, 58, 90), (112, 98, 130), (156, 142, 170), (198, 188, 206), (230, 224, 234)],
                      base=(0.74, 0.69, 0.78), rough=0.7, metal=0.0),
        'leg': dict(ramp=[(20, 16, 32), (34, 28, 52), (54, 46, 78), (80, 72, 108), (108, 100, 138)],
                    base=(0.2, 0.17, 0.32), rough=0.5, metal=0.0),
        'ant': dict(ramp=[(20, 16, 32), (34, 28, 52), (54, 46, 78), (80, 72, 108), (112, 106, 144)],
                    base=(0.22, 0.19, 0.34), rough=0.5, metal=0.0),
        'leaf': dict(ramp=[(22, 44, 40), (34, 72, 52), (56, 104, 62), (90, 140, 76), (136, 176, 98), (180, 206, 130)],
                     base=(0.27, 0.48, 0.25), rough=0.55, metal=0.0),
        'stem': dict(ramp=[(40, 30, 30), (66, 50, 44), (96, 76, 60), (128, 106, 80)], base=(0.38, 0.29, 0.22),
                     rough=0.8, metal=0.0),
        'crown': dict(ramp=[(20, 16, 34), (34, 28, 56), (54, 48, 84), (78, 72, 112), (104, 100, 140)],
                      base=(0.2, 0.18, 0.32), rough=0.6, metal=0.0),
        'eye': EYE,
    }

    def bloom(self, L, j):
        """Where the waxy bloom still sits: most of the back, rubbed off in
        patches and along the lips. -> 0..1"""
        u, ang, h, rho = self.plate_coords(j, L)
        n = _noise(L, 3.2, 2.0 + j * 0.7) * 0.7 + _noise(L, 9.0, 8.0) * 0.3
        top = smoothstep(-2.3, -1.2, -np.abs(ang))              # thinner low on the sides
        lip = smoothstep(-0.97, -0.75, u)                        # rubbed off on the back lip
        rub = smoothstep(0.72, 0.8, n) * 0.7                     # a few rubbed, glossy patches
        return np.clip(0.95 - rub, 0, 1) * top * lip

    def extras(self):
        out = []
        # the leaf crest: two leaves and a curled stem on the brow of T1
        F = self.surf_frame(0, 0.1, 0.0, -0.02)
        base, up, fw = F[:3, 3], F[:3, 1], np.array((1.0, 0, 0))
        st = Comp('stem', 't1', 'stem', step=0.004)
        s1 = base + up * 0.1 + fw * 0.01
        s2 = s1 + up * 0.07 - fw * 0.05
        s3 = s2 + up * 0.02 - fw * 0.07
        st.cap(base, s1, 0.035, 0.028, k=0.02)
        st.cap(s1, s2, 0.028, 0.02, k=0.01)
        st.cap(s2, s3, 0.02, 0.014, k=0.01)
        st.ell(s3, (0.018,) * 3, k=0.008)
        out.append(st)
        for k, (side, ang, ln) in enumerate(((1, 0.75, 0.2), (-1, 0.7, 0.18), (1, 0.15, 0.13))):
            lf = Comp(f'leaf{k}', 't1', 'leaf', step=0.004)
            d = _n(up * 0.5 + np.array((0.25 if k < 2 else 0.55, 0, side * ang)))
            ctr = s1 + d * ln * 0.75
            Rl = frame_from(d, up * 0.6 + np.array((0, 0, -side * 0.4)) + fw * 0.2)
            lf.ell(ctr, (ln, 0.016, ln * 0.45), R=Rl)
            lf.ell(ctr + Rl[:, 1] * 0.008, (ln * 0.92, 0.01, 0.012), R=Rl, k=0.006)     # the midrib
            out.append(lf)
        # the berry crown on the telson: five pointed lobes round a dimple
        j = len(self.body.names) - 1
        yc, tilt = self.cuts[j]
        F = self.surf_frame(j, -0.02, 0.0, -0.01)
        cb = F[:3, 3]
        n0 = F[:3, 1]
        cr = Comp('crown', 'tel', 'crown', step=0.004)
        cr.ell(cb + n0 * 0.01, (0.09, 0.03, 0.09), R=F[:3, :3], k=0.02)
        for k in range(5):
            a = TAU * k / 5 + 0.3
            dirv = F[:3, :3] @ np.array((math.cos(a), 0.0, math.sin(a)))
            cr.cap(cb + dirv * 0.05 + n0 * 0.02, cb + dirv * 0.13 + n0 * 0.06, 0.03, 0.008, k=0.02)
        cr.ell(cb + n0 * 0.04, (0.04, 0.025, 0.04), R=F[:3, :3], op=SUB, k=0.01)
        out.append(cr)
        return out

    def px_paint(self, S):
        mi = self.mat_names.index
        mat, idx = S['mat'], S['idx']
        for j, nm in enumerate(self.body.names):
            sel = S['hit'] & (S['nodename'] == nm) & (mat == mi('shell'))
            if not sel.any():
                continue
            L = S['L'][sel]
            bl = self.bloom(L, j)
            m = mat[sel]
            ii = idx[sel]
            # bloom: a powdery lighter layer; in shadow it reads as a dusty mid tone
            on = bl > 0.5
            m[on] = mi('bloom')
            ii[on] = np.clip(ii[on] - 2, 0, 4)
            # frost: tiny pale clusters on the bloom, a glossy dark sheen where rubbed
            fr = on & (_noise(L, 34.0, 3.0 + j) > 0.7)
            ii[fr] = np.minimum(ii[fr] + 1, 4)
            mat[sel] = m
            idx[sel] = ii

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        j = plate_index(comp.node)
        if comp.mat == 'shell' and j >= 0 and comp.name != 'hub':
            bl = self.bloom(L, j)[:, None]
            n = _noise(L, 30.0, 4.0)[:, None]
            dusk = ramp_at(self.MATS['shell']['ramp'], 0.3)
            fine = _noise(L, 60.0, 1.0)[:, None]
            pale = np.array((0.42, 0.45, 0.64)) * (0.94 + 0.1 * n + 0.08 * fine)
            k = bl * 0.55
            return dusk * (1 - k) + pale * k
        if comp.mat == 'leaf':
            n = _noise(L, 20.0, 1.0)[:, None]
            return base * (0.85 + 0.3 * n)
        return base


# ====================================================================== 3. Ember
@design
class Ember(Design):
    name = 'ember'
    title = 'Ember'
    blurb = 'A hearth bug: red-hot plates fading to orange, rows of blunt flame spikes, a belly full of warm light.'
    lip_h = 0.0
    plate_round = 0.032
    MATS = {
        'shell': dict(ramp=[(42, 10, 22), (74, 14, 24), (112, 22, 28), (152, 34, 32), (190, 56, 38), (222, 94, 50),
                            (244, 144, 74)], base=(0.62, 0.12, 0.1), rough=0.32, metal=0.0),
        'spike': dict(ramp=[(70, 16, 22), (118, 26, 28), (170, 44, 32), (214, 84, 40), (240, 132, 56),
                            (252, 182, 88)], base=(0.86, 0.36, 0.14), rough=0.35, metal=0.0),
        'flame': dict(ramp=[(196, 92, 34), (240, 150, 56), (255, 204, 104), (255, 238, 180)], base=(1.0, 0.62, 0.22),
                      rough=0.4, metal=0.0, emit=(1.0, 0.55, 0.15), emit_k=1.4),
        'glow': dict(ramp=[(150, 66, 24), (222, 128, 44), (252, 194, 96), (255, 238, 178)], base=(1.0, 0.7, 0.3),
                     rough=0.4, metal=0.0, emit=(1.0, 0.6, 0.2), emit_k=2.6),
        'head': dict(ramp=[(30, 10, 16), (54, 16, 20), (84, 26, 26), (118, 40, 32), (152, 60, 40), (186, 88, 52)],
                     base=(0.36, 0.1, 0.09), rough=0.35, metal=0.0),
        'belly': dict(ramp=[(26, 14, 18), (44, 22, 24), (68, 34, 32), (96, 50, 40), (124, 68, 50)],
                      base=(0.2, 0.1, 0.09), rough=0.6, metal=0.0),
        'leg': dict(ramp=[(20, 12, 16), (36, 20, 22), (58, 32, 30), (84, 48, 40), (112, 66, 50)],
                    base=(0.16, 0.08, 0.07), rough=0.55, metal=0.0),
        'ant': dict(ramp=[(20, 12, 16), (36, 20, 22), (58, 32, 30), (84, 48, 40), (112, 66, 50)],
                    base=(0.16, 0.08, 0.07), rough=0.55, metal=0.0),
        'eye': EYE,
    }

    def spikes_on(self, j):
        nm = self.body.names[j]
        if nm.startswith('t'):
            return [(-0.95, 1.15), (0.0, 1.4), (0.95, 1.15)] if j % 2 == 0 else [(-0.48, 1.25), (0.48, 1.25)]
        if nm in ('p1', 'p2'):
            return [(-0.4, 0.55), (0.4, 0.55)]
        return [(0.0, 0.5)]

    def extras(self):
        out = []
        b = self.body
        for j, nm in enumerate(b.names):
            hw = b.w[j] / 2
            sp = Comp(f'{nm}_spikes', nm, 'spike', step=0.004)
            tips = Comp(f'{nm}_flames', nm, 'flame', step=0.004)
            for k, (ang, sz) in enumerate(self.spikes_on(j)):
                if not self.on_shell(j, -hw * 0.25, ang, 0.1):
                    continue
                F = self.surf_frame(j, -hw * 0.25, ang, -0.03)
                p0, up, fw = F[:3, 3], F[:3, 1], F[:3, 0]
                Ls = 0.2 * sz
                # a blunt flame: a fat root, an S-bend leaning back, a round glowing tip
                m1 = p0 + up * Ls * 0.45 + fw * Ls * 0.06
                m2 = m1 + up * Ls * 0.34 - fw * Ls * 0.22
                tp = m2 + up * Ls * 0.16 - fw * Ls * 0.16
                r0 = 0.095 * sz
                sp.cap(p0, m1, r0, r0 * 0.74, k=0.03)
                sp.cap(m1, m2, r0 * 0.74, r0 * 0.5, k=0.03)
                sp.ell(p0 + up * 0.02, (r0 * 1.2, r0 * 0.55, r0 * 1.2), R=F[:3, :3], k=0.035)
                tips.cap(m2 - (m2 - m1) * 0.2, tp, r0 * 0.5, r0 * 0.36, k=0.02)
                tips.ell(tp, (r0 * 0.38,) * 3, k=0.015)
            out += [sp, tips]
        # the belly lights: round warm lamps set in each belly plate
        for j, nm in enumerate(b.names[:9]):
            yc, tilt = self.cuts[j]
            Rb = rot_z(tilt)
            nrm = Rb @ np.array((0, 1.0, 0))
            g = Comp(f'{nm}_lights', nm, 'glow', step=0.004)
            for s in ((-1, 1) if nm.startswith('t') else (0,)):
                c = Rb @ np.array((0.0, yc, s * 0.22 * b.W[j])) + nrm * -0.03
                g.ell(c, (0.06, 0.035, 0.06), R=Rb)
            out.append(g)
        return out

    def ant_tip(self, side, p):
        c = Comp(f'antt_{side}', f'antf_{side}', 'flame', step=0.004)
        c.ell(p, (0.036, 0.032, 0.032))
        return [c]

    def px_paint(self, S):
        mi = self.mat_names.index
        mat, idx = S['mat'], S['idx']
        # hearth red low on the skirts, orange on the crown of each plate
        for j, nm in enumerate(self.body.names):
            sel = S['hit'] & (S['nodename'] == nm) & (mat == mi('shell'))
            if not sel.any():
                continue
            L = S['L'][sel]
            u, ang, h, rho = self.plate_coords(j, L)
            warm = np.clip((np.cos(np.clip(ang, -2.5, 2.5)) - 0.1) * 1.6, -1, 1)
            n = _noise(L, 9.0, j * 1.3)
            ii = idx[sel]
            front = (self.body.theta[j] - self.body.theta[-1]) / (self.body.theta[0] - self.body.theta[-1])
            shift = np.round(warm * 0.9 + (front - 0.5) * 1.2 - 0.9 + (n - 0.5) * 0.8).astype(int)
            idx[sel] = np.clip(ii + shift, 0, 6)

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        j = plate_index(comp.node)
        if comp.mat == 'shell' and j >= 0:
            u, ang, h, rho = self.plate_coords(j, L)
            warm = np.clip((np.cos(np.clip(ang, -2.5, 2.5)) + 0.2) / 1.2, 0, 1)
            n = _noise(L, 9.0, j * 1.3)
            front = (self.body.theta[j] - self.body.theta[-1]) / (self.body.theta[0] - self.body.theta[-1])
            t = 0.2 + 0.32 * warm + 0.12 * front + 0.1 * (n - 0.5)
            return ramp_at(self.MATS['shell']['ramp'], t)
        if comp.mat == 'spike':
            # the flame spike warms toward its tip
            pr = comp.prims[0]
            rel = L - np.asarray(pr[4])
            tt = np.clip(np.linalg.norm(rel, axis=1) / 0.17, 0, 1)
            return ramp_at(self.MATS['spike']['ramp'], 0.22 + 0.58 * tt)
        return base


# ====================================================================== 4. Ironclad
@design
class Ironclad(Design):
    name = 'ironclad'
    title = 'Ironclad'
    blurb = 'A toy from the Iron Roads: riveted iron plates with polished edges, a slotted visor and a brass headlamp.'
    R0, W0 = 0.7, 0.8
    fan_t, fan_p = 0.42, 0.3
    plate_round = 0.02
    lip_h = 0.032
    lip_w = 0.085
    MATS = {
        'shell': dict(ramp=[(16, 18, 24), (28, 31, 40), (44, 48, 58), (64, 69, 80), (88, 94, 106), (118, 124, 136),
                            (156, 162, 172)], base=(0.2, 0.21, 0.24), rough=0.42, metal=0.85),
        'steel': dict(ramp=[(52, 56, 66), (96, 102, 114), (150, 156, 168), (200, 206, 214), (238, 242, 246)],
                      base=(0.72, 0.74, 0.78), rough=0.18, metal=1.0),
        'rivet': dict(ramp=[(26, 28, 36), (54, 58, 68), (96, 102, 112), (150, 156, 164), (214, 218, 222)],
                      base=(0.42, 0.44, 0.48), rough=0.28, metal=1.0),
        'brass': dict(ramp=[(54, 36, 20), (100, 70, 30), (156, 116, 46), (204, 166, 78), (240, 214, 140)],
                      base=(0.72, 0.52, 0.22), rough=0.3, metal=1.0),
        'lens': dict(ramp=[(150, 120, 60), (222, 194, 108), (252, 236, 164), (255, 252, 224)], base=(1.0, 0.9, 0.6),
                     rough=0.08, metal=0.0, emit=(1.0, 0.85, 0.5), emit_k=2.0),
        'slot': dict(ramp=[(8, 8, 12), (14, 14, 20), (22, 22, 30)], base=(0.02, 0.02, 0.03), rough=0.9, metal=0.0),
        'head': dict(ramp=[(16, 18, 24), (28, 31, 40), (44, 48, 58), (64, 69, 80), (90, 96, 108), (122, 128, 140)],
                     base=(0.22, 0.23, 0.26), rough=0.45, metal=0.8),
        'belly': dict(ramp=[(24, 24, 30), (40, 40, 48), (60, 60, 70), (84, 84, 94), (110, 110, 120)],
                      base=(0.25, 0.25, 0.28), rough=0.55, metal=0.6),
        'leg': dict(ramp=[(18, 20, 26), (34, 36, 44), (56, 58, 68), (84, 88, 98), (116, 120, 130)],
                    base=(0.24, 0.25, 0.28), rough=0.4, metal=0.85),
        'ant': dict(ramp=[(40, 42, 50), (76, 80, 90), (120, 126, 136), (170, 176, 184), (214, 218, 224)],
                    base=(0.6, 0.62, 0.66), rough=0.25, metal=1.0),
        'eye': EYE,
    }

    def rivet_rows(self, j):
        hw = self.body.w[j] / 2
        n = 7 if self.body.names[j].startswith('t') else 5
        rows = []
        for x in (hw * 0.62, -hw + self.lip_w * 0.5):
            angs = np.linspace(-1.25, 1.25, n)
            rows.append((x, angs))
        return rows

    def extras(self):
        out = []
        b = self.body
        for j, nm in enumerate(b.names):
            rv = Comp(f'{nm}_rivets', nm, 'rivet', step=0.0035)
            for k, (x, angs) in enumerate(self.rivet_rows(j)):
                lift = (self.lip_h if k == 1 else 0.0) - 0.01
                for a in angs:
                    if not self.on_shell(j, x, a):
                        continue
                    F = self.surf_frame(j, x, a, lift)
                    rv.ell(F[:3, 3], (0.03, 0.022, 0.03), R=F[:3, :3])
            out.append(rv)
        # the visor: a thick brim on the front of T1 with three slots
        hw0 = b.w[0] / 2
        v = Comp('visor', 't1', 'shell', step=0.005)
        v.plate(np.eye(4), b.R[0] + 0.035, b.W[0] + 0.03, 0.055, self.cuts[0][0] + 0.05, 0.02, xoff=hw0 - 0.05,
                tilt=self.cuts[0][1])
        for k, a in enumerate((-0.55, 0.0, 0.55)):
            F = self.surf_frame(0, hw0 - 0.05, a, 0.04)
            v.box(F[:3, 3], (0.018, 0.05, 0.12), R=F[:3, :3], rnd=0.01, op=SUB)
        out.append(v)
        # the headlamp on the brow
        F = self.surf_frame(0, -0.06, 0.0, -0.01)
        tl = self.cuts[0][1]
        lp = F[:3, 3]
        fw = np.array((math.cos(tl), math.sin(tl), 0.0))      # forward and up in the world, in T1's frame
        up = np.array((-math.sin(tl), math.cos(tl), 0.0))
        br = Comp('lamp', 't1', 'brass', step=0.0035)
        c0 = lp + up * 0.09 + fw * 0.02
        br.cap(lp, c0, 0.05, 0.045, k=0.02)
        br.cap(c0 - fw * 0.06, c0 + fw * 0.07, 0.07, 0.075, k=0.01)
        br.ell(c0 + fw * 0.08, (0.02, 0.07, 0.07), R=frame_from(fw, up), op=SUB, k=0.005)
        out.append(br)
        ln = Comp('lens', 't1', 'lens', step=0.003)
        ln.ell(c0 + fw * 0.066, (0.022, 0.058, 0.058), R=frame_from(fw, up))
        out.append(ln)
        return out

    def plate(self, j, nm):
        out = super().plate(j, nm)
        b = self.body
        if nm in ('t2', 't3', 't4', 't5', 't6', 't7'):
            sh = out[0]
            hw = b.w[j] / 2
            for s in (-1, 1):                                    # a vent slot on each flank
                F = self.surf_frame(j, 0.02, s * 1.45, 0.0)
                sh.box(F[:3, 3], (hw * 0.5, 0.05, 0.022), R=F[:3, :3] @ rot_y(0.0), rnd=0.012, op=SUB, k=0.006)
        return out

    def ant_tip(self, side, p):
        c = Comp(f'antt_{side}', f'antf_{side}', 'brass', step=0.004)
        c.ell(p, (0.04, 0.038, 0.038))
        return [c]

    def px_paint(self, S):
        mi = self.mat_names.index
        mat, idx = S['mat'], S['idx']
        for j, nm in enumerate(self.body.names):
            sel = S['hit'] & (S['nodename'] == nm) & (mat == mi('shell'))
            if not sel.any():
                continue
            L = S['L'][sel]
            u, ang, h, rho = self.plate_coords(j, L)
            hw = self.body.w[j] / 2
            m = mat[sel]
            ii = idx[sel]
            # the polished lip and front edge
            lip = (u < -1 + (self.lip_w + 0.01) / hw) & (np.abs(ang) < 1.55)
            m[lip] = mi('steel')
            ii[lip] = np.clip(ii[lip] - 1, 0, 4)
            # brushed: faint streaks along the plate
            st = (np.mod(ang * 9 + _noise(L, 6.0, j) * 1.5, 1.0) < 0.12) & ~lip
            ii[st] = np.clip(ii[st] - 1, 0, 6)
            mat[sel] = m
            idx[sel] = ii

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        j = plate_index(comp.node)
        if comp.mat == 'shell' and j >= 0 and comp.name not in ('hub', 'visor'):
            u, ang, h, rho = self.plate_coords(j, L)
            hw = self.body.w[j] / 2
            lip = smoothstep(-1 + (self.lip_w + 0.03) / hw, -1 + (self.lip_w - 0.0) / hw, u)[:, None]
            n = _noise(L * (1, 1, 1), 18.0, j)[:, None]
            iron = np.array((0.19, 0.2, 0.23)) * (0.85 + 0.3 * n)
            steel = np.array((0.74, 0.76, 0.8))
            return iron * (1 - lip) + steel * lip
        if comp.name == 'visor':
            return np.tile(np.array((0.62, 0.64, 0.68)), (len(L), 1))
        return base


# ====================================================================== 5. Silence Root
@design
class SilenceRoot(Design):
    name = 'silence_root'
    title = 'Silence Root'
    blurb = 'Bone-white and knobbly, pale roots curling off its sides; it sat so still the roots grew.'
    plate_round = 0.04
    lip_h = 0.0
    MATS = {
        'shell': dict(ramp=[(46, 52, 72), (76, 84, 104), (112, 120, 138), (152, 158, 170), (192, 194, 196),
                            (222, 220, 212), (242, 240, 230)], base=(0.84, 0.82, 0.76), rough=0.72, metal=0.0),
        'root': dict(ramp=[(62, 60, 68), (98, 92, 94), (140, 132, 124), (182, 174, 158), (216, 210, 192),
                           (236, 232, 216)], base=(0.76, 0.72, 0.62), rough=0.8, metal=0.0),
        'head': dict(ramp=[(42, 48, 66), (70, 78, 98), (104, 112, 130), (144, 150, 162), (184, 186, 190),
                           (216, 214, 206)], base=(0.76, 0.75, 0.71), rough=0.7, metal=0.0),
        'belly': dict(ramp=[(40, 44, 60), (66, 72, 90), (100, 106, 122), (140, 146, 158), (180, 184, 192)],
                      base=(0.52, 0.55, 0.6), rough=0.75, metal=0.0),
        'leg': dict(ramp=[(44, 48, 64), (72, 78, 96), (108, 114, 130), (148, 152, 164), (186, 188, 194)],
                    base=(0.55, 0.57, 0.62), rough=0.65, metal=0.0),
        'ant': dict(ramp=[(50, 50, 60), (84, 82, 88), (124, 120, 120), (166, 160, 150), (204, 198, 184)],
                    base=(0.62, 0.6, 0.55), rough=0.75, metal=0.0),
        'eye': EYE,
    }

    def knobs(self, j):
        """Knobs (bone tubercles) on plate j: (x, ang, size)."""
        b = self.body
        hw = b.w[j] / 2
        rng = np.random.RandomState(40 + j)
        out = []
        nm = b.names[j]
        n = 4 if nm.startswith('t') else 2
        for k, a in enumerate(np.linspace(-1.05, 1.05, n) + (0.2 if j % 2 else 0.0)):
            out.append((-hw * 0.3 + rng.uniform(-0.03, 0.03), a + rng.uniform(-0.08, 0.08),
                        rng.uniform(1.25, 1.55) * (1.0 if nm.startswith('t') else 0.75)))
        for k in range(2 if nm.startswith('t') else 0):
            out.append((hw * rng.uniform(0.1, 0.5), rng.uniform(-1.3, 1.3), rng.uniform(0.6, 0.8)))
        return out

    def plate(self, j, nm):
        out = super().plate(j, nm)
        sh = out[0]
        for (x, a, sz) in self.knobs(j):
            if not self.on_shell(j, x, a, 0.06):
                continue
            F = self.surf_frame(j, x, a, -0.012)
            sh.ell(F[:3, 3], (0.07 * sz, 0.045 * sz, 0.07 * sz), R=F[:3, :3], k=0.035)
        return out

    def roots(self):
        """Root tendrils: (plate, side, start x, start ang, shape seed)."""
        return [(1, 1, 0.0, 1.85, 0), (3, 1, 0.05, 1.7, 1), (5, 1, -0.02, 1.95, 2), (7, 1, 0.0, 1.6, 3),
                (2, -1, 0.02, 1.8, 4), (4, -1, -0.03, 1.95, 5), (6, -1, 0.04, 1.7, 6)]

    def extras(self):
        out = []
        b = self.body
        for (j, s, x, a, seed) in self.roots():
            nm = b.names[j]
            rng = np.random.RandomState(70 + seed)
            F = self.surf_frame(j, x, s * a, -0.02)
            p = F[:3, 3].copy()
            out_d = F[:3, 1].copy()
            c = Comp(f'root{seed}', nm, 'root', step=0.0035)
            n = 26
            L = rng.uniform(0.55, 0.8)
            up_curl = seed % 3 == 1                       # most curl down and under, some up and over
            k0, k1 = rng.uniform(1.0, 2.0), rng.uniform(14.0, 20.0)
            r0 = 0.036
            pts = [p]
            d = _n(out_d * 1.0 + np.array((rng.uniform(-0.35, 0.1), -0.15 if not up_curl else 0.25, 0)))
            axis = _n(np.array((1.0, 0.15 * rng.uniform(-1, 1), 0.0)))
            sgn = (1.0 if s > 0 else -1.0) * (-1.0 if up_curl else 1.0)
            for k in range(1, n + 1):
                t = k / n
                ang = sgn * (k0 + k1 * t ** 2.2) * (L / n)
                K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
                Rk = np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
                d = _n(Rk @ d)
                axis = _n(axis + np.array((0, 0, 0.04 * s)))   # a slight twist: a loose helix
                pts.append(pts[-1] + d * L / n)
            for k in range(n):
                ra = r0 * (1 - 0.75 * k / n)
                rb = r0 * (1 - 0.75 * (k + 1) / n)
                c.cap(pts[k], pts[k + 1], ra, rb, k=0.012)
                if k % 4 == 2:                          # little knots along it
                    c.ell(pts[k + 1], (ra * 1.25,) * 3, k=0.01)
            # a rootlet branching off half way
            m = pts[n // 3]
            side = np.array((0, 0, float(s)))
            q = m + _n(side + np.array((0.3, -0.5, 0))) * 0.12
            c.cap(m, q, r0 * 0.45, r0 * 0.15, k=0.01)
            out.append(c)
        return out

    def px_paint(self, S):
        mi = self.mat_names.index
        mat, idx = S['mat'], S['idx']
        for j, nm in enumerate(self.body.names):
            sel = S['hit'] & (S['nodename'] == nm) & (mat == mi('shell'))
            if not sel.any():
                continue
            L = S['L'][sel]
            n = _noise(L, 12.0, 2.0 + j)
            ii = idx[sel]
            ii[(n > 0.7)] -= 1                       # pitted bone
            idx[sel] = np.clip(ii, 0, 6)
        sel = S['hit'] & (mat == mi('root'))
        if sel.any():
            L = S['L'][sel]
            ring = np.mod(L[:, 0] * 23 + L[:, 1] * 19 + L[:, 2] * 21, 1.0) < 0.16
            ii = idx[sel]
            ii[ring] -= 1
            idx[sel] = np.clip(ii, 0, 5)

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        if comp.mat in ('shell', 'head'):
            n = _noise(L, 10.0, 1.0)[:, None]
            pit = smoothstep(0.74, 0.8, _noise(L, 30.0, 5.0))[:, None] * 0.1
            return base * (0.93 + 0.1 * n - pit)
        if comp.mat == 'root':
            ring = (np.mod(L[:, 0] * 23 + L[:, 1] * 19 + L[:, 2] * 21, 1.0) < 0.16)[:, None]
            n = _noise(L, 16.0, 3.0)[:, None]
            return base * (0.9 + 0.15 * n) * np.where(ring, 0.82, 1.0)
        return base


# ====================================================================== 6. Amanita
@design
class Amanita(Design):
    name = 'amanita'
    title = 'Amanita'
    blurb = 'A red amanita cap of a shell with white warts and a pink gilled rim, gold on its antenna and round its middle.'
    flare = 0.13
    plate_round = 0.035
    lip_h = 0.0
    W0 = 0.84
    MATS = {
        'shell': dict(ramp=[(44, 6, 22), (78, 10, 30), (118, 16, 36), (158, 24, 42), (194, 38, 50), (224, 70, 68),
                            (244, 124, 112)], base=(0.62, 0.06, 0.09), rough=0.28, metal=0.0),
        'wart': dict(ramp=[(132, 118, 126), (180, 170, 172), (220, 214, 208), (244, 242, 234), (255, 255, 250)],
                     base=(0.93, 0.91, 0.86), rough=0.85, metal=0.0),
        'gill': dict(ramp=[(112, 50, 66), (160, 82, 96), (206, 128, 136), (236, 178, 176), (250, 214, 206)],
                     base=(0.9, 0.62, 0.62), rough=0.8, metal=0.0),
        'gold': dict(ramp=[(78, 48, 22), (128, 88, 34), (184, 138, 50), (226, 188, 84), (250, 230, 156)],
                     base=(0.95, 0.7, 0.28), rough=0.22, metal=1.0),
        'head': dict(ramp=[(32, 8, 16), (56, 14, 22), (86, 22, 30), (118, 34, 38), (150, 52, 50), (182, 80, 70)],
                     base=(0.3, 0.06, 0.08), rough=0.6, metal=0.0),
        'hair': dict(ramp=[(32, 8, 16), (56, 14, 22), (86, 22, 30), (118, 34, 38), (150, 52, 50), (182, 80, 70)],
                     base=(0.3, 0.06, 0.08), rough=0.55, metal=0.0),
        'belly': dict(ramp=[(130, 116, 124), (180, 170, 170), (220, 212, 204), (242, 238, 228), (252, 250, 244)],
                      base=(0.9, 0.88, 0.82), rough=0.8, metal=0.0),
        'leg': dict(ramp=[(30, 8, 16), (54, 14, 22), (84, 22, 30), (116, 36, 40), (148, 56, 52)],
                    base=(0.3, 0.06, 0.08), rough=0.5, metal=0.0),
        'ant': dict(ramp=[(30, 8, 16), (54, 14, 22), (84, 22, 30), (116, 36, 40), (148, 56, 52)],
                    base=(0.3, 0.06, 0.08), rough=0.5, metal=0.0),
        'eye': EYE,
    }

    def warts(self, j):
        b = self.body
        hw = b.w[j] / 2
        rng = np.random.RandomState(11 + 7 * j)
        nm = b.names[j]
        n = {True: 4, False: 2}[nm.startswith('t')]
        if nm == 't4':
            n = 2
        out = []
        tries = 0
        while len(out) < n and tries < 60:
            tries += 1
            x = rng.uniform(-hw * 0.45, hw * 0.55)
            a = rng.uniform(-1.5, 1.5)
            r = rng.uniform(0.06, 0.11) * (1.0 if nm.startswith('t') else 0.7)
            ok = all(abs(a - a2) * b.R[j] > (r + r2) * 1.1 or abs(x - x2) > (r + r2) * 0.9 for x2, a2, r2 in out)
            if ok:
                out.append((x, a, r))
        return out

    def extras(self):
        out = []
        b = self.body
        for j, nm in enumerate(b.names):
            w = Comp(f'{nm}_warts', nm, 'wart', step=0.004)
            for (x, a, r) in self.warts(j):
                if not self.on_shell(j, x, a, r) or (j == 0 and abs(a) > 0.75 and x > -0.05):
                    continue                            # none on the brow, over the eyes
                F = self.surf_frame(j, x, a, -0.004)
                w.ell(F[:3, 3], (r, 0.034, r * 0.92), R=F[:3, :3] @ rot_y(a * 0.7 + j), k=0.0)
                w.ell(F[:3, 3] + F[:3, 1] * 0.022, (r * 0.62, 0.02, r * 0.56), R=F[:3, :3] @ rot_y(j * 0.9), k=0.02)
            if w.prims:
                out.append(w)
        # the gold chain over the back of T4, along its lip, flank to flank
        j = 3
        nm = b.names[j]
        hw = b.w[j] / 2
        ch = Comp('chain', nm, 'gold', step=0.0028)
        n = 21
        angs = np.linspace(-1.62, 1.62, n)
        for k, a in enumerate(angs):
            F = self.surf_frame(j, -hw + self.lip_w + 0.03, a, 0.02)
            p, nrm = F[:3, 3], F[:3, 1]
            nxt = self.surf_frame(j, -hw + self.lip_w + 0.03, a + 0.01, 0.02)[:3, 3]
            tg = _n(nxt - p)
            # links alternate lying flat and standing up
            if k % 2 == 0:
                Rl = frame_from(tg, nrm)
                Rl = np.column_stack([Rl[:, 0], Rl[:, 2], Rl[:, 1]])   # torus axis (y) along the normal
            else:
                Rl = frame_from(tg, np.cross(tg, nrm))
                Rl = np.column_stack([Rl[:, 0], Rl[:, 2], -Rl[:, 1]])
            ch.tor(p, 0.038, 0.0135, R=Rl)
        out.append(ch)
        # hair: a dark red fringe on the head, peeping out under the cap
        hr = Comp('hair', 'head', 'hair', step=0.004)
        for k, (zz, sz) in enumerate(((-0.24, 0.9), (-0.12, 1.0), (0.0, 1.05), (0.12, 1.0), (0.24, 0.9))):
            hr.ell((0.12 + 0.02 * (1 - abs(zz) * 3), 0.17, zz), (0.1 * sz, 0.07 * sz, 0.085 * sz),
                   R=rot_z(-0.5), k=0.03)
        out.append(hr)
        return out

    def antennae(self):
        out = super().antennae()
        # a gold hoop on the left antenna
        g = Comp('ring', 'ant_l', 'gold', step=0.003)
        g.tor((self.ant_len0 * 0.72, 0, 0), 0.062, 0.016, R=rot_z(math.pi / 2) @ rot_x(0.25))
        out.append(g)
        return out

    def gill_band(self, j, L):
        u, ang, h, rho = self.plate_coords(j, L)
        return h < 0.09

    def px_paint(self, S):
        mi = self.mat_names.index
        mat, idx = S['mat'], S['idx']
        for j, nm in enumerate(self.body.names):
            sel = S['hit'] & (S['nodename'] == nm) & (mat == mi('shell'))
            if not sel.any():
                continue
            L = S['L'][sel]
            u, ang, h, rho = self.plate_coords(j, L)
            m = mat[sel]
            ii = idx[sel]
            # the flared rim shows its pink gilled underside
            nrm_down = S['n'][sel][:, 1] < 0.25
            band = (h < 0.1) & nrm_down | (h < 0.05)
            m[band] = mi('gill')
            gl = band & (np.mod(u * 3.2 + 0.25, 1.0) < 0.3)
            ii[band] = np.clip(ii[band] + 1, 1, 4)
            ii[gl] = np.clip(ii[gl] - 2, 0, 4)
            mat[sel] = m
            idx[sel] = ii

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        j = plate_index(comp.node)
        if comp.mat == 'shell' and j >= 0 and comp.name != 'hub':
            u, ang, h, rho = self.plate_coords(j, L)
            n = _noise(L, 7.0, j)[:, None]
            front = (self.body.theta[j] - self.body.theta[-1]) / (self.body.theta[0] - self.body.theta[-1])
            red = ramp_at(self.MATS['shell']['ramp'], 0.36 + 0.06 * front + 0.1 * (n[:, 0] - 0.5))
            # the rim: pink gills, finely ridged
            g = (1 - smoothstep(0.05, 0.095, h))[:, None]
            gl = (np.mod(u * 7.0, 1.0) < 0.35)[:, None]
            pink = np.where(gl, np.array((0.74, 0.42, 0.46)), np.array((0.95, 0.7, 0.68)))
            return red * (1 - g) + pink * g
        if comp.mat == 'wart':
            n = _noise(L, 30.0, 2.0)[:, None]
            return base * (0.9 + 0.12 * n)
        return base

    def disp(self, comp, L):
        j = plate_index(comp.node)
        if comp.mat != 'shell' or j < 0 or comp.name == 'hub':
            return None
        u, ang, h, rho = self.plate_coords(j, L)
        g = (1 - smoothstep(0.05, 0.1, h))
        return g * 0.006 * (np.mod(u * 7.0, 1.0) < 0.35)


ORDER = ['ashbark', 'mistberry', 'ember', 'ironclad', 'silence_root', 'amanita']


def get(name):
    return DESIGNS[name]()
