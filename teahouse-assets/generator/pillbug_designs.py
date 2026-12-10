"""The six pill bug battle toys: their geometry on top of the shared body plan
(pillbug_model.py), their materials and their paint.

  ashbark       Ashwood Forest: silver-grey bark plates split by charcoal
                fissures, a violet spirit glow in the seams, a twig crest
  mistberry     plump and round, dusky blue-violet with a pale bloom like a
                berry's, a leaf crest on its head and a berry crown for a tail
  ember         hearth red to orange, rows of blunt flame spikes, glowing
                belly lights
  ironclad      riveted dark iron plates with polished edges and visor slots,
                a toy from the Iron Roads
  silence_root  bone-white and knobbly, pale root tendrils curling off its
                sides, cold blue-grey shadows
  amanita       a red amanita cap shell with white warts and a pink gilled rim,
                a gold ring on one antenna, a gold chain round its middle, a
                white belly panel (after the mushroom-hat lady)

Each design is a Design: a Body (the plate layout), where the head and legs
hang, and build() which returns the components (pillbug_sdf.Comp) node by
node. Materials are named; MATS gives each one a pixel ramp (dark -> light,
hue-shifted) and PBR values for the 3D export, paint3d() its vertex colours."""
import math
import numpy as np
from pillbug_sdf import Comp, affine, rot_x, rot_y, rot_z, frame_from, UNION, SUB, INTER
from pillbug_model import Body, LEGGED, belly_cuts

TAU = 2 * math.pi


def _hash(i):
    i = (np.asarray(i, np.int64) * 374761393 + 668265263) & 0xffffffff
    i = ((i ^ (i >> 13)) * 1274126177) & 0xffffffff
    return ((i ^ (i >> 16)) & 0xffff) / 65535.0


def rng_for(name, k=0):
    return np.random.RandomState(abs(hash((name, k))) % (2 ** 31) if False else (sum(map(ord, name)) * 7919 + k))


class Design:
    name = 'base'
    title = 'Pill bug'
    R0, W0, T = 0.62, 0.72, 0.0
    fan_t, fan_p = 0.24, 0.2
    clearance = 0.13
    head_pitch = -0.12
    head_tuck = -2.2
    # antennae
    ant_spread, ant_raise, ant_bend = 0.6, 0.95, 0.75
    ant_len0 = 0.26
    eye_r = 0.16
    plate_round = 0.035
    pole_taper = 0.45
    belly_drop = 0.0

    def __init__(self):
        self.body = Body(self.R0, self.W0, self.T, fan_t=self.fan_t, fan_p=self.fan_p)
        b = self.body
        self.cuts = belly_cuts(b, self.belly_drop)
        b.cuts = self.cuts
        self.hip_x = [0.0] * 7
        self.hip_y = 0.07
        self.hip_z = 0.44
        # the head pivot sits under the front of T1, in T1's frame
        self.head_pivot = np.array((b.w[0] / 2 - 0.02, 0.2, 0.0))
        self.ant_base = np.array((0.3, -0.04, 0.1))

    # ------------------------------------------------------------ geometry
    def build(self):
        comps = []
        b = self.body
        for j, nm in enumerate(b.names):
            comps += self.plate(j, nm)
        comps += self.head()
        comps += self.antennae()
        comps += self.legs()
        comps += self.extras()
        return comps

    def plate(self, j, nm):
        """One body plate: the shell slab (its skirt reaching down to the belly
        line), a raised lip along its back edge, the belly plate under it."""
        b = self.body
        R, W, t = b.R[j], b.W[j], self.T
        hw = b.w[j] / 2
        yc, tilt = self.cuts[j]
        front_ext = 0.05 if j > 0 else 0.0             # tucked under the plate in front
        c = Comp(f'{nm}_shell', nm, 'shell', step=0.007)
        sh = front_ext / 2
        rnd = self.plate_round
        M = np.eye(4)
        c._add(4, UNION, 0, M, (sh, self.pole_taper, tilt), (hw + sh, yc, rnd), (R - 0.006 * (front_ext > 0), W, t))
        # the lip: a slightly proud band along the back edge
        lip = 0.075
        c._add(4, UNION, 0.03, M, (-hw + lip / 2, 0.0, tilt), (lip / 2, yc + 0.02, rnd * 0.8),
               (R + 0.024, W * 0.985, t + 0.03))
        out = [c]
        if nm.startswith('t') or nm in ('p1', 'p2'):
            s = Comp(f'{nm}_belly', nm, 'belly', step=0.008)
            Rb = rot_z(tilt)                          # level with the belly line
            nrm = Rb @ np.array((0, 1.0, 0))
            ctr = Rb @ np.array((0.0, yc, 0)) + nrm * 0.1
            wz = W * (0.6 if nm.startswith('t') else 0.52)
            s.box(ctr, (hw * 0.95, 0.055, wz), R=Rb, rnd=0.045)
            out.append(s)
        return out

    def head(self):
        """A round little head under the front of T1: big bead eyes, a soft face."""
        h = Comp('head', 'head', 'head', step=0.006)
        h.ell((0.06, -0.02, 0), (0.3, 0.25, 0.46), k=0.0)
        h.ell((0.2, -0.06, 0), (0.18, 0.16, 0.3), k=0.08)            # the face, a little forward
        h.ell((0.33, -0.14, 0), (0.07, 0.055, 0.14), k=0.05)         # the mouth plate
        e = Comp('eyes', 'head', 'eye', step=0.005)
        for s in (-1, 1):
            e.ell(self.eye_pos(s), (self.eye_r,) * 3)
        return [h, e]

    def eye_pos(self, s):
        return np.array((0.24, 0.05, 0.25 * s))

    def antennae(self):
        out = []
        for s, side in ((1, 'l'), (-1, 'r')):
            a = Comp(f'ant_{side}', f'ant_{side}', 'ant', step=0.004)
            a.ell((0.0, 0, 0), (0.06, 0.055, 0.055))
            a.cap((0, 0, 0), (self.ant_len0 * 0.55, 0, 0), 0.05, 0.042)
            a.ell((self.ant_len0 * 0.55, 0, 0), (0.05, 0.046, 0.046), k=0.02)
            a.cap((self.ant_len0 * 0.55, 0, 0), (self.ant_len0, 0, 0), 0.042, 0.036)
            f = Comp(f'antf_{side}', f'antf_{side}', 'ant', step=0.004)
            f.ell((0.0, 0, 0), (0.042, 0.04, 0.04))
            L = 0.3
            pts = [(0, 0, 0), (L * 0.35, 0.0, 0.0), (L * 0.7, -0.01, 0.0), (L, -0.03, 0.0)]
            for k in range(3):
                f.cap(pts[k], pts[k + 1], 0.034 - 0.006 * k, 0.03 - 0.006 * k, k=0.01)
                f.ell(pts[k + 1], (0.034 - 0.006 * k,) * 3, k=0.012)
            f.ell((L + 0.02, -0.035, 0), (0.03, 0.026, 0.026), k=0.015)
            out += [a, f]
        return out

    def legs(self):
        out = []
        for j in range(7):
            for s in (1, -1):
                li = j * 2 + (0 if s > 0 else 1)
                c = Comp(f'leg_{li}', f'leg_{li}', 'leg', step=0.005)
                L = self.leg_len(j)
                pts = [(0, 0, 0), (0.0, -0.02, 0.07 * s), (0.01, -0.03 - 0.25 * L, 0.14 * s),
                       (0.03, -0.1 - 0.6 * L, 0.17 * s)]
                rad = [0.05, 0.044, 0.036, 0.026]
                for k in range(3):
                    c.cap(pts[k], pts[k + 1], rad[k], rad[k + 1], k=0.02)
                c.ell(pts[3], (0.034, 0.028, 0.03), k=0.015)
                out.append(c)
        return out

    def leg_len(self, j):
        return 0.12

    def extras(self):
        return []

    # ------------------------------------------------------------ helpers for the armour
    def plate_point(self, j, x, ang, lift=0.0):
        """A point on plate j's outside (plate frame): x along the body,
        ang round the arch from the top (+ to the left), lift outward."""
        b = self.body
        R, W = b.R[j], b.W[j]
        rr = math.sqrt(max(0.0, 1 - (x / R) ** 2))
        p = np.array((x, R * rr * math.cos(ang), W * rr * math.sin(ang)))
        n = np.array((x / R ** 2, p[1] / R ** 2, p[2] / W ** 2))
        n /= np.linalg.norm(n)
        return p + n * lift, n


DESIGNS = {}


def design(cls):
    DESIGNS[cls.name] = cls
    return cls
