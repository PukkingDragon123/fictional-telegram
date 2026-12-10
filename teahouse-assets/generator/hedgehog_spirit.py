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
  * Every form is a set of hand-placed ellipsoids (skull, snout, quill dome, ears, paws, bow
    loops), each lit from the upper left and cut into 3-5 tones of ONE ramp. The light value is
    smoothed before it is cut, so tones sit in clean clusters, and the edges between them are
    feathered with short strokes that run along the fur (never per-pixel noise or dither).
  * Quills are strokes laid in overlapping rows that fan back from the crown: a dark band and a
    pale tip each, so the coat reads as salt-and-pepper with a grain; the ones on the outline poke
    out and make the spiky silhouette.
  * Flames are tongues (a swaying spine with a tapering width) whose intensity is cut into the
    fire ramp - dark red rim, orange, yellow, a white-yellow core - with wisps that break off the
    tips. Every motion uses whole-number frequencies over the loop, so all loops close exactly.
  * Every frame gets ash_palette.selout() (a darker line of whatever colour it touches, softer on
    the lit side) and despeckle() (eyes, nose shine and sparks are protected from it).

Animations (frames, at 10 fps): idle 16, talk 12, happy 12, ignite 16, burn 16, settle 12,
curl 16. ``stove_heat`` is the furnace's warm light for each state (calm 16, ignite 16, burn 16,
settle 12), an RGBA overlay in the furnace's 180x125 box.

    python3 teahouse-assets/generator/hedgehog_spirit.py      # rebuild() - everything below

rebuild() writes teahouse-assets/ashwood_forest/hedgehog_spirit/ (sheets, frame 0, JSON, 4x
previews, GIFs, the dialogue portraits) and replaces the fire spirit in the pack (props/room1,
props_3x/room1, scene.json, demo/scene.js). The pack build (props_cook.py) draws her through
prop_anims() and heat_anims().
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


def C(name):
    return np.array(pixel.PAL[name], np.uint8)


def ramp(name):
    return [np.array(c, np.uint8) for c in pixel.RAMPS[name]]


FUR, QUILL, SKIN, BOW = ramp('hogfur'), ramp('hogquill'), ramp('hogskin'), ramp('oldbow')
FIRE, LAMP, CHAR = ramp('fire'), ramp('lamp'), ramp('char')

LIGHT = np.array([-0.55, -0.72, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)

# ---------------------------------------------------------------- sprite frame
W, H = 96, 88
ANCHOR = (46, 84)                 # her sitting point inside the frame
FPS = 10


# ---------------------------------------------------------------- painter
class Painter:
    """An RGBA canvas plus a local frame: local (x, y) -> pixel (ox + s*x, oy + s*y)."""

    def __init__(self, w, h, ox, oy, s=1.0):
        self.w, self.h, self.ox, self.oy, self.s = w, h, ox, oy, s
        self.a = np.zeros((h, w, 4), np.uint8)
        yy, xx = np.mgrid[0:h, 0:w]
        self.X = (xx + 0.5 - ox) / s          # local coordinates of every pixel centre
        self.Y = (yy + 0.5 - oy) / s
        self.keep = np.zeros((h, w), bool)    # pixels despeckle must not touch (eyes, shines, sparks)

    # local-space shapes -> masks
    def ell(self, cx, cy, rx, ry, ang=0.0):
        dx, dy = self.X - cx, self.Y - cy
        if ang:
            c, s = math.cos(ang), math.sin(ang)
            dx, dy = dx * c + dy * s, -dx * s + dy * c
        return (dx / rx) ** 2 + (dy / ry) ** 2 <= 1.0

    def ell_uv(self, cx, cy, rx, ry, ang=0.0):
        dx, dy = self.X - cx, self.Y - cy
        if ang:
            c, s = math.cos(ang), math.sin(ang)
            dx, dy = dx * c + dy * s, -dx * s + dy * c
        return dx / rx, dy / ry

    def put(self, m, col):
        self.a[m, :3] = col[:3]
        self.a[m, 3] = 255

    def px(self, x, y, col, keep=False):
        """One pixel at a LOCAL position."""
        X, Y = int(math.floor(self.ox + self.s * x)), int(math.floor(self.oy + self.s * y))
        if 0 <= X < self.w and 0 <= Y < self.h:
            self.a[Y, X, :3] = col[:3]
            self.a[Y, X, 3] = 255
            if keep:
                self.keep[Y, X] = True

    def pxi(self, X, Y, col, keep=False):
        """One pixel at a PIXEL position."""
        X, Y = int(X), int(Y)
        if 0 <= X < self.w and 0 <= Y < self.h:
            self.a[Y, X, :3] = col[:3]
            self.a[Y, X, 3] = 255
            if keep:
                self.keep[Y, X] = True


def ellipsoid_light(P, cx, cy, rx, ry, ang=0.0, flat=1.0):
    """Diffuse light on an ellipsoid seen from the front (flat < 1 squashes it toward you)."""
    u, v = P.ell_uv(cx, cy, rx, ry, ang)
    r2 = u * u + v * v
    w = np.sqrt(np.clip(1 - r2, 0, 1)) * flat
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


def fur_strokes(P, fx, fy, period=3.2, seed=0):
    """A stroke field that runs along the fur direction (fx, fy unit field): stripes across the
    fur broken into short dabs along it. Added to a light value before it is cut, it feathers the
    edges between tones into short brush strokes."""
    rng = random.Random(seed)
    ph1, ph2, ph3 = (rng.uniform(0, 6.28) for _ in range(3))
    across = (-fy * P.X + fx * P.Y) * P.s       # coordinate across the fur
    along = (fx * P.X + fy * P.Y) * P.s
    a = np.sin(2 * math.pi * across / period + ph1 + 0.6 * np.sin(along * 0.35 + ph2))
    b = np.sin(2 * math.pi * along / (period * 2.3) + across * 0.9 + ph3)
    return a * (0.6 + 0.4 * b)


def paint_tones(P, mask, idx, rmp, offset=0):
    for i in range(len(rmp)):
        m = mask & (np.clip(idx + offset, 0, len(rmp) - 1) == i)
        P.put(m, rmp[i])


def hf_ellipsoid(P, cx, cy, rx, ry, ang=0.0, rz=None, z0=0.0):
    """Height of an ellipsoid over the picture plane (-inf outside its outline)."""
    u, v = P.ell_uv(cx, cy, rx, ry, ang)
    r2 = u * u + v * v
    rz = min(rx, ry) if rz is None else rz
    return np.where(r2 <= 1, z0 + rz * np.sqrt(np.clip(1 - r2, 0, 1)), -np.inf)


def hf_light(P, hf, sigma=0.9, amb=0.0):
    """Diffuse light from a height field (in local units)."""
    m = np.isfinite(hf)
    h = np.where(m, hf, 0.0)
    # let the edge fall away so silhouettes turn from the light
    d = ndi.distance_transform_edt(m) / max(P.s, 1e-6)
    h = np.where(m, h, -1.0)
    h = ndi.gaussian_filter(h, sigma) * P.s
    gy, gx = np.gradient(h)
    gx, gy = gx / P.s, gy / P.s
    n = np.dstack([-gx, -gy, np.ones_like(h) * 1.0])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.where(m, np.clip(n @ LIGHT, 0, 1) + amb, 0.0)


def clump(P, period=7.0, seed=0):
    """Low-frequency clumping field (-1..1): where the quill tips gather into light locks."""
    rng = random.Random(seed)
    v = np.zeros_like(P.X)
    for k in range(3):
        a = rng.uniform(0, math.pi)
        f = 2 * math.pi / (period * rng.uniform(0.8, 1.3))
        v += np.sin((math.cos(a) * P.X + math.sin(a) * P.Y) * f + rng.uniform(0, 6.28))
    return v / 3.0


# ---------------------------------------------------------------- pose
def pose(**kw):
    p = dict(dx=0.0, dy=0.0, breath=0.0, head_dx=0.0, head_dy=0.0, blink=0.0, squint=0.0, mouth=0.0,
             smile=0.6, ear=0.0, ear_far=0.0, bow_t=0.0, bow_amp=1.0, glow=0.0, flame=0.0, t=0.0,
             sparks=0.0, smoke=0.0, warm=0.0, nose=0.0, look=0.0)
    p.update(kw)
    return p


# ---------------------------------------------------------------- the body
SLOPES = [math.atan2(dy, dx) for dx, dy in ((1, 0), (2, 1), (1, 1), (1, 2), (0, 1), (-1, 2), (-1, 1), (-2, 1),
                                             (-1, 0), (-2, -1), (-1, -1), (-1, -2), (0, -1), (1, -2), (1, -1), (2, -1))]


def clean_dir(dx, dy):
    """Snap a direction to the nearest clean pixel slope (flat, 1:2, 1:1, 2:1, upright)."""
    a = math.atan2(dy, dx)
    best = min(SLOPES, key=lambda s: abs(math.atan2(math.sin(a - s), math.cos(a - s))))
    cx, cy = math.cos(best), math.sin(best)
    m = max(abs(cx), abs(cy))
    return cx / m, cy / m


def stroke(P, X0, Y0, dx, dy, cols, keep=False):
    """A clean pixel stroke from pixel (X0, Y0): cols[i] is the colour of its i-th pixel."""
    for i, c in enumerate(cols):
        if c is None:
            continue
        P.pxi(int(math.floor(X0 + 0.5 + dx * i)), int(math.floor(Y0 + 0.5 + dy * i)), c, keep)


def coat(P, mask, light, O, row=2.8, gap=3.0, L=5, seed=3, lift=0.4, tipf=None, cl=None):
    """The quill coat over `mask`: a base of three quill tones by the light, then quills in rows
    fanning back from O (local), the back rows first so every row's tips lie over the bases of
    the row behind. Each quill is a dark band and a pale tip; a clumping field gathers the bright
    tips into locks. tipf(v, ti, X, Y) may recolour a tip (the embers)."""
    rng = random.Random(seed)
    s = P.s
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return
    bi = tones(light, [0.3, 0.58])
    for i, c in enumerate((QUILL[2], QUILL[3], QUILL[4])):
        P.put(mask & (bi == i), c)
    cl = clump(P, 7.0, seed) if cl is None else cl
    lx, ly = P.X[ys, xs], P.Y[ys, xs]
    r = np.hypot(lx - O[0], ly - O[1])
    r0, r1 = r.min(), r.max()
    rr, k = r1 + row * 0.5, 0
    while rr > r0 - 1:
        sel = np.abs(r - rr) < row * 0.7
        if sel.any():
            th = np.arctan2(ly[sel] - O[1], lx[sel] - O[0])
            t0, t1 = th.min(), th.max()
            dth = gap / max(rr, 1.0)
            a = t0 + ((k % 2) * 0.5 + rng.uniform(-0.1, 0.1)) * dth
            while a <= t1 + 1e-6:
                aa = a + rng.uniform(-0.1, 0.1) * dth
                bx, by = O[0] + rr * math.cos(aa), O[1] + rr * math.sin(aa)
                X, Y = int(math.floor(P.ox + s * bx)), int(math.floor(P.oy + s * by))
                if 0 <= X < P.w and 0 <= Y < P.h and mask[Y, X]:
                    v = light[Y, X] + 0.16 * cl[Y, X]
                    dx, dy = clean_dir(math.cos(aa), math.sin(aa) - lift)
                    n = max(3, int(round(L * s * rng.uniform(0.9, 1.15))))
                    di = 1 if v > 0.5 else 0
                    ti = 5 if v > 0.78 else (4 if v > 0.6 else (3 if v > 0.44 else (2 if v > 0.28 else 1)))
                    tip = FUR[ti] if tipf is None else tipf(v, ti, X, Y)
                    nt = 2 if v > 0.44 else 1
                    cols = [QUILL[di]] * (n - nt) + [tip] * nt
                    stroke(P, X, Y, dx, dy, cols)
                a += dth
        rr -= row
        k += 1


def draw_awake(P, q):
    """Sitting hedgehog, three-quarter view facing left. q = pose dict."""
    b = q['breath']
    hx, hy = q['head_dx'], q['head_dy']
    # --- shapes (local, anchor = sitting point): (cx, cy, rx, ry, angle)
    dome = (5.5, -15.0 - b * 0.5, 17.5 + b * 0.3, 15.0 + b * 0.5, -0.15)
    belly = (0.5, -5.0, 16.0, 5.5, 0.0)
    skull = (-6.0 + hx, -15.0 + hy, 8.6, 8.0, 0.0)
    cheek = (-4.0 + hx, -9.8 + hy, 7.6, 5.6, 0.0)
    visor = (-5.5 + hx, -21.5 + hy, 10.5, 5.8, 0.0)
    nx, ny = -20.0 + hx, -9.0 + hy                       # nose tip
    snout = taper(P, (-8.5 + hx, -12.5 + hy), (nx + 1.0, ny - 0.3), 5.2, 1.9)

    m_dome = P.ell(*dome[:4], dome[4]) & (P.Y < (-4.5 + 0.07 * P.X + 0.006 * (P.X - 2) ** 2))
    m_visor = P.ell(*visor[:4]) & (P.Y < visor[1] + 2.2 - 0.05 * (P.X - visor[0]))
    m_belly = P.ell(*belly[:4])
    m_face = (P.ell(*skull[:4]) | P.ell(*cheek[:4]) | snout) & ~m_visor

    # --- far ear (behind the crown)
    _ear(P, -15.0 + hx, -21.5 + hy, 2.8, 3.9, -0.62 + q['ear_far'], far=True)

    # --- belly / flank fur, mostly in shadow under the quills
    lb = zones(P, [(1, None), (2, (-6.0, -6.5, 9.0, 3.5, 0.0)), (3, (-8.0, -7.0, 5.0, 2.5, 0.0))])
    paint_tones(P, m_belly, lb, FUR)

    # --- the quill coat: dome and crown in one, fanning back from in front of the face
    m_coat = m_dome | m_visor
    lz = coat_light(P, dome, visor)
    O = (-17.0 + hx, -9.0 + hy)
    coat(P, m_coat, lz, O, row=q.get('crow', 2.6), gap=q.get('cgap', 2.7), L=q.get('cL', 5), seed=11,
         lift=q.get('lift', 0.25))

    # --- face fur: painted zones (base, light over the brow and bridge, shadow along jaw and
    #     behind the cheek), feathered along the fur, which runs back from the nose
    fx, fy = P.X - nx, P.Y - ny
    fn = np.hypot(fx, fy) + 1e-6
    st = fur_strokes(P, fx / fn, fy / fn, period=2.4, seed=5)
    fz = np.full(P.X.shape, 4.0)
    fz = feather(P, fz, P.ell(-8.5 + hx, -16.5 + hy, 6.5, 3.6, -0.35), 5, st, 0.5)      # brow + bridge
    fz = feather(P, fz, P.ell(-14.0 + hx, -12.3 + hy, 4.8, 1.8, 0.42), 5, st, 0.4)      # top of the snout
    fz = feather(P, fz, P.ell(1.5 + hx, -9.5 + hy, 5.0, 6.0, 0.0), 3, st, 0.6)          # cheek turning away
    fz = feather(P, fz, P.ell(-4.0 + hx, -4.6 + hy, 8.5, 2.4, 0.1), 3, st, 0.6)         # under the jaw
    fz = feather(P, fz, P.ell(4.0 + hx, -7.0 + hy, 3.0, 4.5, 0.0), 2, st, 0.6)          # where it meets the quills
    fz = feather(P, fz, P.ell(-13.0 + hx, -7.8 + hy, 4.5, 1.5, 0.42), 3, st, 0.5)       # under the snout
    paint_tones(P, m_face, fz.astype(int), FUR)

    # --- near ear
    _ear(P, 3.0 + hx, -20.5 + hy, 3.6, 4.7, 0.55 + q['ear'], far=False)

    # --- eyes, nose, mouth
    _eye(P, -8.5 + hx, -13.5 + hy, q, near=True)
    _eye(P, -15.0 + hx, -13.8 + hy, q, near=False)
    _nose(P, nx, ny, q)
    _mouth(P, nx, ny, q)
    # --- front paws
    _paw(P, -7.5, -1.6)
    _paw(P, -13.5, -2.3, far=True)


def taper(P, A, B, r0, r1, n=24):
    """A cone from A (radius r0) to B (radius r1): union of discs along the axis."""
    m = np.zeros(P.X.shape, bool)
    for i in range(n + 1):
        t = i / n
        cx, cy = A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t
        r = r0 + (r1 - r0) * t
        m |= (P.X - cx) ** 2 + (P.Y - cy) ** 2 <= r * r
    return m


def feather(P, z, m, level, st, amt=0.5):
    """Lay a tone zone into z: inside m it becomes `level`, its edge broken into strokes along
    the fur (st = stroke field)."""
    d_in = ndi.distance_transform_edt(m)
    d_out = ndi.distance_transform_edt(~m)
    sd = np.where(m, d_in, -d_out) / 1.0           # signed distance in pixels (+ inside)
    inside = sd + amt * 1.6 * st > 0.5
    z = z.copy()
    z[inside] = level
    return z


def zones(P, spec):
    """spec: [(level, None) as base, (level, ellipse) ...] -> tone index map, later ones on top."""
    z = np.zeros(P.X.shape, int)
    for lv, e in spec:
        if e is None:
            z[:] = lv
        else:
            z[P.ell(*e[:4], e[4])] = lv
    return z


def coat_light(P, dome, visor):
    """Painted light on the quill coat: bright over the crown and the top of the back, falling
    off to the lower right; returned as a 0..1 value the quills read their tones from."""
    l1 = ellipsoid_light(P, *dome[:4], dome[4], flat=1.1)
    l2 = ellipsoid_light(P, *visor[:4], visor[4], flat=1.0) * P.ell(*visor[:4])
    return smooth(np.maximum(l1, l2 * 0.95), 1.2)


def _ear(P, cx, cy, rx, ry, ang, far=False):
    """Big rounded pink-grey ear: lit rim, a darker cup open toward us, a fur line at its root."""
    m = P.ell(cx, cy, rx, ry, ang)
    l = smooth(ellipsoid_light(P, cx, cy, rx, ry, ang, flat=0.55), 0.6)
    i = tones(l, [0.32, 0.55, 0.75]) + (0 if far else 1)
    paint_tones(P, m, i, SKIN)
    ca, sa = math.cos(ang), math.sin(ang)
    icx, icy = cx + 0.6 * ca - 0.9 * sa * 0, cy + 1.0
    inner = P.ell(icx + (0.5 if not far else -0.3), icy, rx * 0.5, ry * 0.6, ang)
    P.put(inner & m, SKIN[1] if not far else SKIN[0])
    P.put(inner & m & (P.Y > icy + 0.8), SKIN[0])


def _eye(P, cx, cy, q, near=True):
    """Black bead eye with a catchlight (3x3 near, 2x3 far)."""
    blink = q['blink']
    sq = q['squint']
    X, Y = int(math.floor(P.ox + P.s * cx)), int(math.floor(P.oy + P.s * cy))
    if blink > 0.7:
        P.pxi(X - 1, Y, FUR[1]); P.pxi(X, Y + (0 if near else 0), CHAR[1]); P.pxi(X + (1 if near else 0), Y, FUR[1])
        P.pxi(X, Y, CHAR[1], keep=True)
        if near:
            P.pxi(X - 1, Y, CHAR[2]); P.pxi(X + 1, Y, CHAR[2])
        return
    if near:
        cells = [(-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (0, -1)]
        if sq < 0.5 and blink < 0.3:
            cells += [(-1, -1), (1, -1), (0, 2)]
    else:
        cells = [(0, 0), (-1, 0), (0, 1), (-1, 1), (0, -1)]
    for dx, dy in cells:
        P.pxi(X + dx, Y + dy, CHAR[0], keep=True)
    if blink < 0.3:
        P.pxi(X - (1 if near else 1), Y - (1 if near and sq < 0.5 else 0), np.array((236, 232, 226)), keep=True)


def _nose(P, nx, ny, q):
    X, Y = int(math.floor(P.ox + P.s * nx)), int(math.floor(P.oy + P.s * ny))
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (1, 1), (-1, 1), (0, -1), (1, -1)):
        P.pxi(X + dx, Y + dy, CHAR[0], keep=True)
    P.pxi(X - 1, Y - 1, CHAR[2], keep=True)
    P.pxi(X, Y - 1, np.array((212, 207, 204)), keep=True)          # wet shine


def _mouth(P, nx, ny, q):
    X, Y = int(math.floor(P.ox + P.s * nx)), int(math.floor(P.oy + P.s * ny))
    o = q['mouth']
    if o < 0.25:
        for dx, dy in ((1, 2), (2, 3), (3, 3), (4, 2)):
            P.pxi(X + dx, Y + dy, SKIN[1])
    else:
        h = 1 if o < 0.6 else 2
        for dy in range(h):
            for dx in (1, 2, 3):
                P.pxi(X + dx, Y + 2 + dy, CHAR[1], keep=True)
        P.pxi(X + 2, Y + 2 + h, SKIN[3], keep=True)
        P.pxi(X + 4, Y + 2, SKIN[1])


def _paw(P, cx, cy, far=False):
    m = P.ell(cx, cy, 2.6 if not far else 2.1, 1.8)
    l = smooth(ellipsoid_light(P, cx, cy, 2.6, 1.8, flat=0.7), 0.5)
    paint_tones(P, m, tones(l, [0.35, 0.6]) + (1 if not far else 0), SKIN)
    X, Y = int(math.floor(P.ox + P.s * cx)), int(math.floor(P.oy + P.s * cy))
    P.pxi(X - 1, Y + 1, SKIN[0]); P.pxi(X + 1, Y + 1, SKIN[0])


# ---------------------------------------------------------------- frames
def finish(a, keep=None):
    """Selective outline (1 px margin is kept free) and despeckle that spares the kept pixels."""
    a = a.copy()
    a[0, :, 3] = 0; a[-1, :, 3] = 0; a[:, 0, 3] = 0; a[:, -1, 3] = 0
    d = AP.despeckle(a)
    if keep is not None:
        d[keep] = a[keep]
    return AP.selout(d)


def render(q):
    P = Painter(W, H, ANCHOR[0] + q['dx'], ANCHOR[1] + q['dy'])
    draw_awake(P, q)
    return finish(P.a, P.keep)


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
        fr = Image.fromarray(f, 'RGBA')
        im.alpha_composite(fr, (pad + (i % cols) * (w + pad), pad + (i // cols) * (h + pad)))
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)
