"""The hearth's fire spirit, redrawn as a hedgehog (room 1's stone furnace).

She is an African pygmy hedgehog sitting on the furnace's coal bed in three-quarter view,
facing a little toward you and to the left (into the light, which comes from the upper left):
cream-white face and belly fur, salt-and-pepper quills fanning back from the crown, big rounded
pink-grey ears, black bead eyes with a catchlight, a wet black nose with a shine, little pink-grey
paws and a soft smile. On her head sits a big red plush bow, held on by a thin clear strap under
her chin - old and burnt now: faded dusky red, singed brown-black edges, a scorched hole, frayed
tails. When she fires up, the quill tips along her back glow ember-orange and flames rise from
her back in licking tongues; the furnace heats up around her.

How she is painted
  * Every form is a hand-placed ellipsoid or cone (skull, cheek, snout, quill dome, ears, paws,
    bow loops). Light comes from the upper left, and each form is cut into 3-5 tones of ONE ramp:
    the face by painted zones (a light shape over brow and bridge, shadow shapes along the jaw and
    where the cheek turns away), the rest from its lit ellipsoid. The edges between tones are
    feathered with short strokes that run along the fur - never per-pixel noise or dither.
  * Quills are strokes laid in overlapping rows that fan back from the crown, snapped to clean
    pixel slopes: a dark band and a pale tip each, gathered into lighter and darker locks, so the
    coat reads as salt-and-pepper with a grain; the outer row pokes out as the spiky silhouette.
  * Every texture is painted once and moved whole (head bob, breathing as a one-pixel rise of the
    back), so nothing boils from frame to frame.
  * Flames are tongues - a swaying spine with a tapering width - whose heat is cut into the fire
    ramp (deep red rim, orange, yellow, a white-yellow core), with wisps that break off the tips.
    Every motion uses whole-number frequencies over its loop, so all loops close exactly.
  * Every frame gets ash_palette.despeckle() (eyes, nose shine, strap and quill strokes are
    spared) and then ash_palette.selout(); sparks and smoke are laid on after the outline.

Animations (frames; 10 fps): idle 16, talk 12, happy 12, ignite 16, burn 16, settle 12, curl 16.
``stove_heat`` is the furnace's warm light for each state (calm 16, ignite 16, burn 16, settle
12): plain RGBA pixels from the lamp and fire ramps with alpha, in the furnace's 180x125 box.

    python3 teahouse-assets/generator/hedgehog_spirit.py      # rebuild(): everything below

rebuild() writes teahouse-assets/ashwood_forest/hedgehog_spirit/ (sheets, frame 0, JSON, 4x
previews and GIFs per animation, the furnace heat, the dialogue portraits and a composite check)
and replaces the fire spirit in the pack (props/room1, props_3x/room1, scene.json and
demo/scene.js). The pack build (props_cook.py) draws her through prop_anims() and heat_anims().
"""
import json
import math
import os
import random

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

import pixel
import ash_palette as AP

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'ashwood_forest', 'hedgehog_spirit')

# ---------------------------------------------------------------- her colours (dark -> light)
HOG_RAMPS = {
    # face, belly and quill-tip fur: cream-white, mauve-brown in the shadow, warm cream in the light
    'hogfur':   [(64, 50, 58), (104, 86, 88), (150, 128, 118), (192, 172, 150), (224, 210, 184),
                 (246, 238, 214)],
    # the dark bands of the quills: brown-black
    'hogquill': [(24, 18, 22), (42, 30, 32), (64, 46, 42), (92, 70, 58), (124, 98, 78)],
    # ears, paws, the skin round the nose: pink-grey
    'hogskin':  [(76, 48, 58), (116, 76, 84), (158, 108, 110), (196, 146, 140), (226, 188, 176)],
    # the old bow: faded dusky red
    'oldbow':   [(48, 20, 26), (80, 30, 36), (114, 42, 44), (148, 60, 56), (178, 86, 74), (204, 122, 102)],
}
for _r, _cols in HOG_RAMPS.items():
    pixel.RAMPS[_r] = _cols
    for _i, _c in enumerate(_cols):
        pixel.PAL[f'{_r}{_i}'] = _c
        pixel.LOOKUP.setdefault(_c, (_r, _i))


def ramp(name):
    return [np.array(c, np.uint8) for c in pixel.RAMPS[name]]


def C(name):
    return np.array(pixel.PAL[name], np.uint8)


FUR, QUILL, SKIN, BOW = ramp('hogfur'), ramp('hogquill'), ramp('hogskin'), ramp('oldbow')
FIRE, LAMP, CHAR, ASH = ramp('fire'), ramp('lamp'), ramp('char'), ramp('ash')
SINGE = [C('wood0'), C('wood1'), C('wood2')]          # burnt ribbon: brown-black to brown
GLINT = C('mist6')                                     # eye catchlights, the wet nose
SHINE = C('ash7')

LIGHT = np.array([-0.55, -0.72, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)

# ---------------------------------------------------------------- sprite frame
W, H = 96, 88
ANCHOR = (46, 84)                 # her sitting point inside the frame
FPS = 10
SCENE_XY = (94, 259)              # frame's top-left in the scene at her default spot (sits at 140, 343)
HEAT_XY = (50, 225)               # the furnace box (same as furnace_fire / furnace_coals)
HEAT_W, HEAT_H = 180, 125


# ---------------------------------------------------------------- painter
class Painter:
    """An RGBA canvas plus a local frame: local (x, y) -> pixel (ox + s*x, oy + s*y)."""

    def __init__(self, w, h, ox, oy, s=1.0):
        self.w, self.h, self.ox, self.oy, self.s = w, h, ox, oy, s
        self.a = np.zeros((h, w, 4), np.uint8)
        yy, xx = np.mgrid[0:h, 0:w]
        self.X = (xx + 0.5 - ox) / s          # local coordinates of every pixel centre
        self.Y = (yy + 0.5 - oy) / s
        self.keep = np.zeros((h, w), bool)    # pixels despeckle must spare

    def ell(self, cx, cy, rx, ry, ang=0.0):
        u, v = self.ell_uv(cx, cy, rx, ry, ang)
        return u * u + v * v <= 1.0

    def ell_uv(self, cx, cy, rx, ry, ang=0.0):
        dx, dy = self.X - cx, self.Y - cy
        if ang:
            c, s = math.cos(ang), math.sin(ang)
            dx, dy = dx * c + dy * s, -dx * s + dy * c
        return dx / rx, dy / ry

    def to_px(self, x, y):
        return int(math.floor(self.ox + self.s * x)), int(math.floor(self.oy + self.s * y))

    def put(self, m, col, keep=False):
        self.a[m, :3] = col[:3]
        self.a[m, 3] = 255
        if keep:
            self.keep |= m

    def pxi(self, X, Y, col, keep=False):
        X, Y = int(X), int(Y)
        if 0 <= X < self.w and 0 <= Y < self.h:
            self.a[Y, X, :3] = col[:3]
            self.a[Y, X, 3] = 255
            if keep:
                self.keep[Y, X] = True

    def get(self, X, Y):
        if 0 <= X < self.w and 0 <= Y < self.h and self.a[Y, X, 3]:
            return self.a[Y, X, :3]
        return None


class Frame:
    """A frame being put together from layers (integer offsets only, so textures never boil)."""

    def __init__(self, w, h):
        self.a = np.zeros((h, w, 4), np.uint8)
        self.keep = np.zeros((h, w), bool)

    def over(self, layer, dx=0, dy=0):
        src, sk = layer.a, layer.keep
        h, w = src.shape[:2]
        x0, y0, x1, y1 = max(0, dx), max(0, dy), min(w, w + dx), min(h, h + dy)
        if x0 >= x1 or y0 >= y1:
            return
        s = src[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
        m = s[..., 3] > 0
        self.a[y0:y1, x0:x1][m] = s[m]
        self.keep[y0:y1, x0:x1][m] = sk[y0 - dy:y1 - dy, x0 - dx:x1 - dx][m]

    def pxi(self, X, Y, col, keep=True):
        X, Y = int(X), int(Y)
        h, w = self.keep.shape
        if 0 <= X < w and 0 <= Y < h:
            self.a[Y, X, :3] = col[:3]
            self.a[Y, X, 3] = 255
            self.keep[Y, X] |= keep


# ---------------------------------------------------------------- shading helpers
def ellipsoid_light(P, cx, cy, rx, ry, ang=0.0, flat=1.0):
    """Diffuse light on an ellipsoid seen from the front (flat < 1 squashes it toward you)."""
    u, v = P.ell_uv(cx, cy, rx, ry, ang)
    w = np.sqrt(np.clip(1 - u * u - v * v, 0, 1)) * flat
    if ang:
        c, s = math.cos(ang), math.sin(ang)
        u, v = u * c - v * s, u * s + v * c
    n = np.dstack([u, v, w])
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    return np.clip(n @ LIGHT, 0, 1)


def smooth(v, sigma=0.8):
    return ndi.gaussian_filter(v, sigma)


def tones(v, cuts):
    """Light value -> ramp index (0 = darkest)."""
    idx = np.zeros(v.shape, int)
    for c in cuts:
        idx += (v > c).astype(int)
    return idx


def paint_tones(P, mask, idx, rmp, keep=False):
    idx = np.clip(idx, 0, len(rmp) - 1)
    for i in range(len(rmp)):
        P.put(mask & (idx == i), rmp[i], keep)


def fur_strokes(P, fx, fy, period=2.6, seed=0):
    """A stroke field that runs along the fur direction (fx, fy unit field): stripes across the
    fur broken into short dabs along it. Added to a tone boundary, it feathers the edge into short
    brush strokes."""
    rng = random.Random(seed)
    ph1, ph2, ph3 = (rng.uniform(0, 6.28) for _ in range(3))
    across = (-fy * P.X + fx * P.Y) * P.s
    along = (fx * P.X + fy * P.Y) * P.s
    a = np.sin(2 * math.pi * across / period + ph1 + 0.6 * np.sin(along * 0.35 + ph2))
    b = np.sin(2 * math.pi * along / (period * 2.3) + across * 0.9 + ph3)
    return a * (0.6 + 0.4 * b)


def feather(z, m, level, st, amt=0.5):
    """Lay a tone zone into z: inside m it becomes `level`; its edge is broken into strokes along
    the fur (st = stroke field)."""
    sd = np.where(m, ndi.distance_transform_edt(m), -ndi.distance_transform_edt(~m))
    z = z.copy()
    z[sd + amt * 1.6 * st > 0.5] = level
    return z


def clump(P, period=7.0, seed=0):
    """Low-frequency clumping field (-1..1): where quill tips gather into light locks."""
    rng = random.Random(seed)
    v = np.zeros_like(P.X)
    for _ in range(3):
        a = rng.uniform(0, math.pi)
        f = 2 * math.pi / (period * rng.uniform(0.8, 1.3))
        v += np.sin((math.cos(a) * P.X + math.sin(a) * P.Y) * P.s * f + rng.uniform(0, 6.28))
    return v / 3.0


def taper(P, A, B, r0, r1, n=24):
    """A cone from A (radius r0) to B (radius r1): union of discs along the axis (local units)."""
    m = np.zeros(P.X.shape, bool)
    for i in range(n + 1):
        t = i / n
        cx, cy = A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t
        r = r0 + (r1 - r0) * t
        m |= (P.X - cx) ** 2 + (P.Y - cy) ** 2 <= r * r
    return m


SLOPES = [math.atan2(dy, dx) for dx, dy in ((1, 0), (2, 1), (1, 1), (1, 2), (0, 1), (-1, 2), (-1, 1), (-2, 1),
                                             (-1, 0), (-2, -1), (-1, -1), (-1, -2), (0, -1), (1, -2), (1, -1), (2, -1))]


def clean_dir(dx, dy):
    """Snap a direction to the nearest clean pixel slope (flat, 1:2, 1:1, 2:1, upright)."""
    a = math.atan2(dy, dx)
    best = min(SLOPES, key=lambda s: abs(math.atan2(math.sin(a - s), math.cos(a - s))))
    cx, cy = math.cos(best), math.sin(best)
    m = max(abs(cx), abs(cy))
    return cx / m, cy / m


def stroke_px(X0, Y0, dx, dy, n):
    return [(int(math.floor(X0 + 0.5 + dx * i)), int(math.floor(Y0 + 0.5 + dy * i))) for i in range(n)]


# ---------------------------------------------------------------- the quill coat
def coat(P, mask, light, O, row=2.6, gap=2.7, L=5.0, seed=3, lift=0.4, clump_amt=0.16):
    """The quill coat over `mask`: a base of three quill tones by the light, then quills in rows
    fanning back from O (local), the back rows first so each row's tips lie over the bases of the
    row behind. Each quill is a dark band and a pale tip; a clumping field gathers the bright tips
    into locks. row / gap / L are in pixels. Returns the tips: [(X, Y, v, bandX, bandY)]."""
    rng = random.Random(seed)
    s = P.s
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return []
    bi = tones(light, [0.3, 0.58])
    for i, c in enumerate((QUILL[2], QUILL[3], QUILL[4])):
        P.put(mask & (bi == i), c)
    cl = clump(P, 7.0, seed)
    lx, ly = P.X[ys, xs], P.Y[ys, xs]
    r = np.hypot(lx - O[0], ly - O[1])
    r0, r1 = r.min(), r.max()
    rowl, gapl = row / s, gap / s
    tips = []
    rr, k = r1 + rowl * 0.5, 0
    while rr > r0 - 1:
        sel = np.abs(r - rr) < rowl * 0.7
        if sel.any():
            th = np.arctan2(ly[sel] - O[1], lx[sel] - O[0])
            t0, t1 = th.min(), th.max()
            dth = gapl / max(rr, 1.0)
            a = t0 + ((k % 2) * 0.5 + rng.uniform(-0.1, 0.1)) * dth
            while a <= t1 + 1e-6:
                aa = a + rng.uniform(-0.1, 0.1) * dth
                bx, by = O[0] + rr * math.cos(aa), O[1] + rr * math.sin(aa)
                X, Y = P.to_px(bx, by)
                if 0 <= X < P.w and 0 <= Y < P.h and mask[Y, X]:
                    v = light[Y, X] + clump_amt * cl[Y, X]
                    dx, dy = clean_dir(math.cos(aa), math.sin(aa) - lift)
                    n = max(3, int(round(L * rng.uniform(0.9, 1.15))))
                    di = 1 if v > 0.5 else 0
                    ti = 5 if v > 0.78 else (4 if v > 0.6 else (3 if v > 0.44 else (2 if v > 0.28 else 1)))
                    nt = 2 if v > 0.44 else 1
                    pts = stroke_px(X, Y, dx, dy, n)
                    for i, (px_, py_) in enumerate(pts):
                        P.pxi(px_, py_, QUILL[di] if i < n - nt else FUR[ti], keep=True)
                    tips.append((pts[-1][0], pts[-1][1], v, pts[-1 - nt][0], pts[-1 - nt][1]))
                    if nt == 2:
                        tips.append((pts[-2][0], pts[-2][1], v - 0.05, pts[-1 - nt][0], pts[-1 - nt][1]))
                a += dth
        rr -= rowl
        k += 1
    return tips


# ---------------------------------------------------------------- pose parameters
def pose(**kw):
    p = dict(dx=0, dy=0, breath=0, head_dx=0, head_dy=0, blink=0.0, squint=0.0, mouth=0.0, ear=0.0,
             ear_far=0.0, bow=0.0, glow=0.0, flame=0.0, t=0.0, sparks=0.0, smoke=-1.0, warm=0.0,
             sniff=0, puff=-1.0, curl=False, embers=0.0)
    p.update(kw)
    return p


# ---------------------------------------------------------------- her
class Hog:
    """Her static layers, painted once in local units (anchor = sitting point, s px per unit),
    and frame(q) to put a pose together."""

    def __init__(self, w=W, h=H, anchor=ANCHOR, s=1.0, coat_px=None):
        self.w, self.h, self.anchor, self.s = w, h, anchor, s
        self.big = s >= 1.8
        self.coat_px = coat_px or dict(row=3.0, gap=2.4, L=6, lift=0.4)
        self._ears = {}
        self._build()

    def P(self):
        return Painter(self.w, self.h, self.anchor[0], self.anchor[1], self.s)

    # ---------------------------------------------------------- static layers
    def _build(self):
        s = self.s
        g = self.g = dict(
            dome=(5.5, -15.0, 17.5, 15.0, -0.15), belly=(0.5, -5.0, 16.0, 5.5, 0.0),
            skull=(-6.0, -15.0, 8.6, 8.0, 0.0), cheek=(-4.0, -9.8, 7.6, 5.6, 0.0),
            visor=(-5.5, -21.5, 10.5, 5.8, 0.0), nose=(-20.0, -9.0), O=(-17.0, -9.0),
            near_ear=(3.0, -20.5, 3.6, 4.7, 0.55), far_ear=(-15.0, -21.5, 2.8, 3.9, -0.62),
            eye_near=(-8.5, -13.5), eye_far=(-15.0, -13.8), knot=(-5.0, -27.0),
            paws=((-7.5, -1.6, False), (-13.5, -2.3, True)))
        cp = self.coat_px
        # belly / flank fur, mostly in shadow under the quills
        P = self.P()
        m_belly = P.ell(*g['belly'][:4])
        z = np.full(P.X.shape, 1)
        z[P.ell(-6.0, -6.5, 9.0, 3.5)] = 2
        z[P.ell(-8.0, -7.0, 5.0, 2.5)] = 3
        paint_tones(P, m_belly, z, FUR)
        self.L_belly = P
        # quill dome
        P = self.P()
        dome, visor = g['dome'], g['visor']
        m_dome = P.ell(*dome[:4], dome[4]) & (P.Y < (-4.5 + 0.07 * P.X + 0.006 * (P.X - 2) ** 2))
        self.m_dome = m_dome
        ld = smooth(ellipsoid_light(P, *dome[:4], dome[4], flat=1.1), 1.2 * s)
        self.dome_tips = coat(P, m_dome, ld, g['O'], seed=11, **cp)
        self.L_dome = P
        # crown quills (part of the head)
        P = self.P()
        m_visor = P.ell(*visor[:4]) & (P.Y < visor[1] + 2.2 - 0.05 * (P.X - visor[0]))
        lv = smooth(np.maximum(ellipsoid_light(P, *dome[:4], dome[4], flat=1.1),
                               ellipsoid_light(P, *visor[:4], flat=1.0) * 0.95), 1.2 * s)
        self.crown_tips = coat(P, m_visor, lv, g['O'], seed=12, **cp)
        self.m_visor = m_visor
        self.L_crown = P
        # face fur
        self.L_face = self._face(m_visor)
        # paws
        P = self.P()
        for cx, cy, far in g['paws']:
            self._paw(P, cx, cy, far)
        self.L_paws = P
        # the bow and its strap
        self.L_bow, self.bow_info = self._bow()
        self.L_strap = self._strap()
        # the ridge flames rise from: top of the quill coat, column by column
        coatm = (self.L_dome.a[..., 3] > 0) | (self.L_crown.a[..., 3] > 0)
        kx0, _ = P.to_px(-1.0, 0)
        self.ridge = {}
        for X in range(self.w):
            ys = np.nonzero(coatm[:, X])[0]
            if len(ys) and X >= kx0:
                self.ridge[X] = int(ys[0])

    def _face(self, m_visor):
        g = self.g
        P = self.P()
        nx, ny = g['nose']
        snout = taper(P, (-8.5, -12.5), (nx + 1.0, ny - 0.3), 5.2, 1.9)
        m_face = (P.ell(*g['skull'][:4]) | P.ell(*g['cheek'][:4]) | snout) & ~m_visor
        fx, fy = P.X - nx, P.Y - ny
        fn = np.hypot(fx, fy) + 1e-6
        st = fur_strokes(P, fx / fn, fy / fn, period=2.4 * (1.5 if self.big else 1.0), seed=5)
        z = np.full(P.X.shape, 4)
        z = feather(z, P.ell(-8.5, -16.5, 6.5, 3.6, -0.35), 5, st, 0.5)      # brow and bridge
        z = feather(z, P.ell(-14.0, -12.3, 4.8, 1.8, 0.42), 5, st, 0.4)      # top of the snout
        z = feather(z, P.ell(1.5, -9.5, 5.0, 6.0), 3, st, 0.6)               # cheek turning away
        z = feather(z, P.ell(-4.0, -4.6, 8.5, 2.4, 0.1), 3, st, 0.6)         # under the jaw
        z = feather(z, P.ell(4.0, -7.0, 3.0, 4.5), 2, st, 0.6)               # where it meets the quills
        z = feather(z, P.ell(-13.0, -7.8, 4.5, 1.5, 0.42), 3, st, 0.5)       # under the snout
        paint_tones(P, m_face, z, FUR)
        self.m_face = m_face
        return P

    def _paw(self, P, cx, cy, far=False):
        rx, ry = (2.6, 1.8) if not far else (2.1, 1.6)
        m = P.ell(cx, cy, rx, ry)
        l = smooth(ellipsoid_light(P, cx, cy, rx, ry, flat=0.7), 0.5 * self.s)
        paint_tones(P, m, tones(l, [0.35, 0.6]) + (2 if not far else 1), SKIN)
        X, Y = P.to_px(cx, cy + ry * 0.55)
        for k in (-1, 1):
            P.pxi(X + k * max(1, int(self.s)), Y, SKIN[1])

    def ear(self, ang, far=False):
        key = (round(ang, 3), far)
        if key in self._ears:
            return self._ears[key]
        g = self.g
        cx, cy, rx, ry, a0 = g['far_ear'] if far else g['near_ear']
        P = self.P()
        m = P.ell(cx, cy, rx, ry, ang)
        l = smooth(ellipsoid_light(P, cx, cy, rx, ry, ang, flat=0.55), 0.6 * self.s)
        paint_tones(P, m, tones(l, [0.32, 0.55, 0.75]) + (0 if far else 1), SKIN)
        inner = P.ell(cx + (0.5 if not far else -0.3), cy + 1.0, rx * 0.5, ry * 0.6, ang)
        P.put(inner & m, SKIN[1] if not far else SKIN[0])
        P.put(inner & m & (P.Y > cy + 1.8), SKIN[0])
        self._ears[key] = P
        return P

    def _bow(self):
        """The plush bow: two puffy loops and a knot, faded and singed, with a scorched hole."""
        g = self.g
        kx, ky = g['knot']
        P = self.P()
        loops = [((kx - 6.0, ky - 1.8), 5.4, 3.8, -0.35), ((kx + 6.0, ky - 2.6), 5.8, 4.2, 0.4)]
        info = dict(loops=loops)
        for (cx, cy), rx, ry, ang in loops:
            m = P.ell(cx, cy, rx, ry, ang) | taper(P, (kx, ky), (cx, cy), 1.6, min(rx, ry) * 0.85)
            l = smooth(ellipsoid_light(P, cx, cy, rx * 1.1, ry * 1.2, ang, flat=0.75), 0.7 * self.s)
            # the loop dips into a fold toward the knot
            dk = np.hypot(P.X - kx, P.Y - ky)
            l = l - 0.25 * np.clip(1 - dk / 4.0, 0, 1)
            idx = tones(l, [0.18, 0.38, 0.58, 0.78]) + 1
            # singed outer rim: brown-black, its width wandering round the loop
            d_in = ndi.distance_transform_edt(m) / self.s
            th = np.arctan2(P.Y - cy, P.X - cx)
            far_side = np.cos(th - math.atan2(cy - ky, cx - kx))          # 1 at the loop's outer end
            wdt = 0.9 + 0.7 * np.sin(3 * th + cx) + 0.5 * np.sin(5 * th + 1.7)
            sing = (d_in < np.clip(wdt, 0.6, 2.4)) & (far_side > -0.1)
            paint_tones(P, m, idx, BOW)
            P.put(m & sing & (d_in < 1.0), SINGE[0])
            P.put(m & sing & (d_in >= 1.0), SINGE[2])
            # crease lines from the knot into the loop
            for k, off in enumerate((-0.35, 0.3)):
                a = math.atan2(cy - ky, cx - kx) + off
                for i in range(2, int(min(rx, ry) * 1.3) + 1):
                    X, Y = P.to_px(kx + math.cos(a) * i, ky + math.sin(a) * i)
                    if 0 <= X < P.w and 0 <= Y < P.h and m[Y, X] and P.a[Y, X, :3].tolist() not in (
                            SINGE[0].tolist(), SINGE[2].tolist()):
                        P.pxi(X, Y, BOW[1] if i > 2 else BOW[0])
        # the knot
        m = P.ell(kx, ky, 2.2, 2.4)
        l = smooth(ellipsoid_light(P, kx, ky, 2.2, 2.4, flat=0.8), 0.5 * self.s)
        paint_tones(P, m, tones(l, [0.35, 0.62]) + 2, BOW)
        # a scorched hole in the right loop (see-through) with a burnt ring
        hx, hy = kx + 8.0, ky - 3.6
        hole = P.ell(hx, hy, 1.0, 0.8)
        ring = P.ell(hx, hy, 1.9, 1.6) & ~hole & (P.a[..., 3] > 0)
        P.put(ring, SINGE[0])
        P.put(P.ell(hx + 0.4, hy + 0.5, 2.3, 1.9) & ~P.ell(hx, hy, 1.9, 1.6) & (P.a[..., 3] > 0), SINGE[2])
        P.a[hole] = 0
        info['hole'] = (hx, hy)
        return P, info

    def _strap(self):
        """The thin clear elastic: from the knot down the near cheek and under the chin. Drawn over
        whatever lies beneath as a one-step-darker line with a few glints."""
        kx, ky = self.g['knot']
        pts = [(kx + 0.6, ky + 2.0), (-3.2, -19.5), (-2.2, -13.0), (-2.8, -7.5), (-6.0, -4.8), (-10.5, -4.6)]
        P = self.P()
        base = Frame(self.w, self.h)
        for L in (self.L_crown, self.L_face):
            base.over(L)
        seen = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)) * self.s * 2) + 1
            for i in range(n):
                t = i / n
                X, Y = P.to_px(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
                if (X, Y) not in seen:
                    seen.append((X, Y))
        for i, (X, Y) in enumerate(seen):
            if not (0 <= X < self.w and 0 <= Y < self.h) or base.a[Y, X, 3] == 0:
                continue
            under = tuple(int(v) for v in base.a[Y, X, :3])
            c = np.array(pixel.step(under, -1), np.uint8)
            if i % 4 == 2:
                c = np.array(pixel.step(under, 1), np.uint8)
            P.pxi(X, Y, c, keep=True)
        return P

    # ---------------------------------------------------------- per-frame parts
    def bow_tails(self, F, q, ox, oy):
        """Two frayed tails hanging from the knot over the back of her head, swaying."""
        kx, ky = self.g['knot']
        s = self.s
        sw = q['bow']
        for k, (ex, ey, wd, ph) in enumerate(((kx + 12.5, ky + 5.5, 1.6, 0.0), (kx + 7.0, ky + 9.5, 1.4, 1.9))):
            n = int(16 * s)
            for i in range(n + 1):
                t = i / n
                # a hanging curve: out from the knot, then dropping, its end swinging
                x = kx + 1.0 + (ex - kx - 1.0) * t + math.sin(t * 2.2) * 1.2
                y = ky + 1.0 + (ey - ky - 1.0) * t ** 1.3
                x += sw * t * t * (1.0 if k == 0 else 0.7) * math.cos(ph)
                y += sw * t * t * 0.4 * math.sin(ph)
                r = wd * (1 - 0.25 * t)
                for j in range(-int(r * s), int(r * s) + 1):
                    X = int(math.floor(self.anchor[0] + s * x)) + ox
                    Y = int(math.floor(self.anchor[1] + s * y)) + oy + j
                    e = abs(j) / max(1.0, r * s)
                    c = BOW[3] if j < 0 else (BOW[2] if e < 0.6 else BOW[1])
                    if t > 0.82:                                   # frayed, burnt end
                        c = SINGE[1] if (j + i) % 2 else SINGE[2]
                        if t > 0.92 and (j + k) % 2:
                            continue
                    F.pxi(X, Y, c, keep=False)

    def features(self, F, q, ox, oy):
        """Eyes, nose and mouth (pixel-placed at 1x)."""
        g = self.g
        A = self.anchor

        def P2(x, y):
            return int(math.floor(A[0] + x)) + ox, int(math.floor(A[1] + y)) + oy
        # near eye: a 3x3 black bead with a catchlight
        X, Y = P2(*g['eye_near'])
        bl, sq = q['blink'], q['squint']
        if bl >= 0.8:
            for dx in (-1, 0, 1):
                F.pxi(X + dx, Y + 1, CHAR[1])
            F.pxi(X - 1, Y, FUR[3]); F.pxi(X, Y, FUR[3]); F.pxi(X + 1, Y, FUR[3])
            F.pxi(X + 2, Y + 1, FUR[2])
        elif sq >= 0.5:
            # happy squint: the cheek pushes up, the eye a dark crescent with its glint
            for dx in (-1, 0, 1):
                F.pxi(X + dx, Y, CHAR[0])
            F.pxi(X - 1, Y + 1, CHAR[0]); F.pxi(X + 1, Y + 1, CHAR[0])
            F.pxi(X, Y + 1, FUR[4])
            F.pxi(X - 1, Y - 1, FUR[4]); F.pxi(X, Y - 1, FUR[4]); F.pxi(X + 1, Y - 1, FUR[4])
            F.pxi(X, Y, GLINT)
        else:
            half = bl >= 0.35
            cells = [(-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]
            if not half:
                cells += [(0, -1), (1, -1)]
            for dx, dy in cells:
                F.pxi(X + dx, Y + dy, CHAR[0])
            if half:
                F.pxi(X - 1, Y - 1, FUR[3]); F.pxi(X, Y - 1, FUR[3]); F.pxi(X + 1, Y - 1, FUR[3])
                F.pxi(X - 1, Y, CHAR[1]); F.pxi(X, Y, CHAR[1]); F.pxi(X + 1, Y, CHAR[1])
                F.pxi(X, Y + 1, GLINT)
            else:
                F.pxi(X, Y - 1, GLINT)
                F.pxi(X + 1, Y + 1, CHAR[2])
            F.pxi(X + 2, Y + 1, FUR[3]); F.pxi(X, Y + 2, FUR[3])
        # far eye: 2x2, foreshortened
        X, Y = P2(*g['eye_far'])
        if bl >= 0.8:
            F.pxi(X - 1, Y + 1, CHAR[1]); F.pxi(X, Y + 1, CHAR[1])
        elif sq >= 0.5:
            F.pxi(X - 1, Y, CHAR[0]); F.pxi(X, Y, CHAR[0])
            F.pxi(X - 1, Y - 1, FUR[4]); F.pxi(X, Y - 1, FUR[4])
        else:
            for dx, dy in ((-1, 0), (0, 0), (-1, 1), (0, 1)):
                F.pxi(X + dx, Y + dy, CHAR[0])
            if bl < 0.35:
                F.pxi(X - 1, Y, GLINT)
            else:
                F.pxi(X - 1, Y, CHAR[1]); F.pxi(X, Y, CHAR[1])
        # nose: wet, black, a shine on top
        X, Y = P2(*g['nose'])
        Y -= q['sniff']
        for dx, dy in ((0, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (0, 1), (1, 1)):
            F.pxi(X + dx, Y + dy, CHAR[0])
        F.pxi(X, Y - 1, GLINT)
        F.pxi(X - 1, Y + 1, CHAR[2])
        # mouth: a soft smile under the snout; open when she talks
        X, Y = P2(*g['nose'])
        o = q['mouth']
        if o < 0.25:
            for dx, dy in ((1, 2), (2, 3), (3, 3), (4, 2)):
                F.pxi(X + dx, Y + dy, SKIN[1], keep=False)
        else:
            rows = 1 if o < 0.6 else 2
            for dy in range(rows):
                for dx in (1, 2, 3):
                    F.pxi(X + dx, Y + 2 + dy, CHAR[1])
            F.pxi(X + 2, Y + 2 + rows, SKIN[3])
            F.pxi(X + 4, Y + 2, SKIN[1])

    # ---------------------------------------------------------- the frame
    def frame(self, q):
        F = Frame(self.w, self.h)
        bx, by = int(q['dx']), int(q['dy'])
        hx, hy = bx + int(q['head_dx']), by + int(q['head_dy'])
        g = self.g
        F.over(self.ear(g['far_ear'][4] + q['ear_far'], far=True), hx, hy)
        F.over(self.L_belly, bx, by)
        F.over(self.dome_layer(q), bx, by)
        if q['flame'] > 0:
            F.over(self.flames(q), bx, by)
        F.over(self.crown_layer(q), hx, hy)
        F.over(self.L_face, hx, hy)
        F.over(self.ear(g['near_ear'][4] + q['ear']), hx, hy)
        F.over(self.L_strap, hx, hy)
        self.features(F, q, hx, hy)
        self.bow_tails(F, q, hx, hy)
        F.over(self.L_bow, hx, hy)
        F.over(self.L_paws, bx, by)
        a = finish(F.a, F.keep)
        self.post(a, q, bx, by, hx, hy)
        return a

    def dome_layer(self, q):
        """The dome coat for this pose: embers on the tips, and the back raised a pixel on the
        in-breath."""
        L = self.L_dome
        if q['glow'] > 0 or q['embers'] > 0:
            L = self._embers(L, self.dome_tips, q)
        b = int(q['breath'])
        if b:
            L = lift_rows(L, self.anchor[1] - int(9 * self.s), b)
        return L

    def crown_layer(self, q):
        if q['glow'] > 0 or q['embers'] > 0:
            return self._embers(self.L_crown, self.crown_tips, q, crown=True)
        return self.L_crown

    def _embers(self, L, tips, q, crown=False):
        """Quill tips glowing: the glow spreads from the crown back along the spine (glow 0..1),
        or pulses here and there (embers 0..1, while she sleeps)."""
        out = Painter.__new__(Painter)
        out.a, out.keep = L.a.copy(), L.keep
        X0 = self.anchor[0] + self.s * (-6.0)
        X1 = self.anchor[0] + self.s * 23.0
        top = self.anchor[1] - self.s * 9.0
        rng = random.Random(7 if crown else 8)
        for (X, Y, v, BX, BY) in tips:
            ph = rng.random()
            if Y > top:
                continue
            u = (X - X0) / (X1 - X0)
            e = 0.0
            if q['glow'] > 0:
                e = np.clip(q['glow'] * 1.8 - u * 0.8, 0, 1)
                e *= 0.75 + 0.25 * math.sin(2 * math.pi * (q['t'] * 2 + ph))
                e *= np.clip((top - Y) / (6.0 * self.s) + 0.4, 0, 1)
            if q['embers'] > 0:
                p = math.sin(2 * math.pi * (q['t'] + ph))
                e = max(e, q['embers'] * max(0.0, p) ** 2 * (1.0 if ph < 0.45 else 0.0))
            if e < 0.15:
                continue
            c = LAMP[2] if e < 0.35 else (FIRE[3] if e < 0.6 else (FIRE[4] if e < 0.85 else FIRE[5]))
            out.a[Y, X, :3] = c
            if e > 0.55 and out.a[BY, BX, 3]:
                out.a[BY, BX, :3] = FIRE[1] if e < 0.8 else FIRE[2]
        return out

    # ---------------------------------------------------------- fire
    def flames(self, q):
        """Tongues of fire rising from the ridge of her back."""
        s = self.s
        P = Painter(self.w, self.h, self.anchor[0], self.anchor[1], s)
        fl, t = q['flame'], q['t']
        I = np.zeros((self.h, self.w))
        ph = 2 * math.pi * t
        b = int(q['breath'])
        xs = sorted(self.ridge)
        if not xs:
            return P
        # tongues along the back: (u along the ridge, height, half-width, phase, k)
        T = [(0.04, 15, 3.6, 0.3, 1), (0.18, 24, 4.4, 2.1, 2), (0.33, 31, 5.2, 4.0, 1), (0.48, 35, 5.6, 1.2, 2),
             (0.63, 30, 5.2, 3.3, 1), (0.78, 22, 4.4, 5.1, 2), (0.92, 13, 3.4, 0.8, 1)]
        X0, X1 = xs[0], xs[-1]
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        for (u, h0, w0, p, k) in T:
            X = X0 + u * (X1 - X0)
            Xi = int(round(X))
            Yb = self.ridge.get(Xi, self.ridge[xs[len(xs) // 2]]) - b + 3 * s
            hgt = h0 * s * fl * (0.84 + 0.16 * math.sin(k * ph + p))
            if hgt < 2:
                continue
            tt = (Yb - (yy + 0.5)) / hgt                              # 0 at the base, 1 at the tip
            ok = (tt > -0.25) & (tt < 1.0)
            ttc = np.clip(tt, 0, 1)
            sway = 2.4 * s * ttc ** 1.3 * np.sin(2 * math.pi * 0.9 * ttc - k * ph + p)
            lean = 0.10 * hgt * ttc ** 1.5
            xc = X + sway + lean
            wdt = w0 * s * fl ** 0.5 * (1 - ttc) ** 0.85 * np.clip((tt + 0.3) / 0.4, 0, 1)
            d = np.abs(xx + 0.5 - xc) / np.maximum(wdt, 0.3)
            val = np.where(ok & (d < 1), (1 - d ** 1.6) * (1.0 - 0.5 * ttc) + 0.15 * (1 - ttc), 0)
            I = np.maximum(I, val)
            # a wisp breaking off the tip, rising and shrinking
            for j in range(2):
                a = (t * (k + 1) + p / 6.28 + j * 0.5) % 1.0
                wy = Yb - hgt * (0.85 + 0.55 * a)
                wx = X + lean * 1.3 + 2.0 * s * math.sin(2 * math.pi * a + p)
                r = (1.8 - 1.4 * a) * s * fl
                if r < 0.5:
                    continue
                dd = np.hypot((xx + 0.5 - wx) / r, (yy + 0.5 - wy) / (r * 1.7))
                I = np.maximum(I, np.where(dd < 1, (1 - dd) * 0.75 * (1 - a), 0))
        # a sheet of flame along the whole back, so the tongues rise out of one fire
        for X in xs:
            Yb = self.ridge[X] - b + 2 * s
            hh = (4.5 + 1.5 * math.sin(X * 0.7 / s + 2 * ph)) * s * fl
            for Y in range(int(Yb - hh), int(Yb + 1)):
                if 0 <= Y < self.h:
                    tt = (Yb - Y) / max(hh, 1)
                    I[Y, X] = max(I[Y, X], 0.62 * (1 - tt) + 0.1)
        I = smooth(I, 0.55 * s)
        cuts = [0.06, 0.2, 0.38, 0.58, 0.8]
        idx = tones(I, cuts)
        cols = [None, FIRE[1], FIRE[2], FIRE[3], FIRE[4], FIRE[5]]
        for i in range(1, 6):
            P.put(idx == i, cols[i])
        return P

    def post(self, a, q, bx, by, hx, hy):
        """Laid on after the outline: sparks and smoke."""
        s = self.s
        t = q['t']
        xs = sorted(self.ridge)
        if (q['sparks'] > 0 or q['puff'] >= 0) and xs:
            rng = random.Random(21)
            n = int(14 * q['sparks']) if q['puff'] < 0 else 9
            for i in range(14 if q['puff'] < 0 else 9):
                x0 = rng.uniform(xs[0], xs[-1])
                ph = rng.random()
                sp = rng.choice((1, 1, 2))
                wob = rng.uniform(0, 6.28)
                if q['puff'] >= 0:
                    age = q['puff'] - rng.uniform(0, 0.15)                # one burst
                    if not 0 <= age < 1:
                        continue
                    ang = -math.pi / 2 + rng.uniform(-1.0, 1.0)
                    dist = (6 + 12 * age) * rng.uniform(0.7, 1.2) * s
                    x = x0 + math.cos(ang) * dist
                    y = self.ridge[int(x0)] - 2 + math.sin(ang) * dist + 10 * age * age * s
                else:
                    if i >= n:
                        continue
                    age = (t * sp + ph) % 1.0
                    x = x0 + 2.5 * s * math.sin(2 * math.pi * age * 2 + wob) + 4 * s * age
                    y = self.ridge[int(x0)] - 6 * s - age * 50 * s
                X, Y = int(x) + bx, int(y) + by
                if not (1 <= X < self.w - 1 and 1 <= Y < self.h - 1):
                    continue
                c = FIRE[5] if age < 0.3 else (FIRE[4] if age < 0.6 else (FIRE[3] if age < 0.85 else FIRE[2]))
                a[Y, X, :3] = c
                a[Y, X, 3] = 255
                if age < 0.35 and q['puff'] < 0 and a[Y + 1, X, 3] == 0:
                    a[Y + 1, X, :3] = FIRE[3]
                    a[Y + 1, X, 3] = 255
        if q['smoke'] >= 0:
            self._smoke(a, q, hx, hy)

    def _smoke(self, a, q, hx, hy):
        """A thin curl of smoke rising from the singed bow."""
        s = self.s
        sm = q['smoke']                                  # 0..1 over the settle
        (cx, cy), rx, ry, ang = self.bow_info['loops'][1]
        x0, y0 = cx + rx * 0.6, cy - ry * 0.7
        n = int(36 * s)
        for i in range(n):
            tt = i / n
            # the column grows up out of the bow, then thins and drifts away from the bottom
            if tt > sm * 1.6 or tt < (sm - 0.55) * 1.6:
                continue
            x = x0 + 3.0 * math.sin(tt * 7.0 - sm * 6.0) * tt + 5.0 * tt
            y = y0 - tt * 32
            X = int(math.floor(self.anchor[0] + s * x)) + hx
            Y = int(math.floor(self.anchor[1] + s * y)) + hy
            if not (1 <= X < self.w - 1 and 1 <= Y < self.h - 1):
                continue
            if tt > 0.7 and i % 2:
                continue
            c = ASH[6] if tt < 0.25 else (ASH[5] if tt < 0.55 else ASH[4])
            if a[Y, X, 3] == 0 or tt > 0.15:
                a[Y, X, :3] = c
                a[Y, X, 3] = 255


def lift_rows(L, ycut, b):
    """Raise everything above row ycut by b pixels (the in-breath), repeating the seam row."""
    out = Painter.__new__(Painter)
    out.a, out.keep = L.a.copy(), L.keep.copy()
    out.a[:ycut - b] = L.a[b:ycut]
    out.keep[:ycut - b] = L.keep[b:ycut]
    for k in range(b):
        out.a[ycut - b + k] = L.a[ycut - 1]
    return out


# ---------------------------------------------------------------- finishing
def finish(a, keep=None):
    """despeckle (sparing the kept pixels), then the selective outline; 1 px margin kept free."""
    a = a.copy()
    a[0, :, 3] = 0; a[-1, :, 3] = 0; a[:, 0, 3] = 0; a[:, -1, 3] = 0
    d = AP.despeckle(a)
    if keep is not None:
        d[keep] = a[keep]
    return AP.selout(d)


# ---------------------------------------------------------------- previews
BG = (36, 26, 28)


def preview(frames, scale=4, pad=4, bg=BG, cols=None):
    """Frames side by side, nearest-neighbour scaled, on a dark warm ground."""
    n = len(frames)
    cols = cols or n
    rows = (n + cols - 1) // cols
    h, w = frames[0].shape[:2]
    im = Image.new('RGBA', ((w + pad) * cols + pad, (h + pad) * rows + pad), bg + (255,))
    for i, f in enumerate(frames):
        im.alpha_composite(Image.fromarray(f, 'RGBA'), (pad + (i % cols) * (w + pad), pad + (i // cols) * (h + pad)))
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)
