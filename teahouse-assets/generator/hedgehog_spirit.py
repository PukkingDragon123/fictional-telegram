"""The hearth's fire spirit, redrawn as a hedgehog (room 1's stone furnace).

She is an African pygmy hedgehog made of coal and fire, sitting IN the furnace's coal bed and
facing you like the reference photo: the coals heap up round her chin and cheeks (lumps in front
of her overlapping her face, the bed glowing in the crevices between them), a hint of her round
charcoal shoulders and chest shows behind them, and her two little front paws rest on the front
coals, claws hooked over them, toes lit from below. Her fur is charcoal to warm ash-grey with big
round hamster cheeks, soot smudges on her face, an ashen snout, black bead eyes with a bright
catchlight and the fire reflected in them, a wet dark nose; her round ears glow inside like coals.
Her quills are charcoal spines, ash-grey where the light catches them, their tips glowing like
embers in locks round the rim, with hairline lava cracks across the coat that pulse slowly. On her
head sits a big red plush bow with red straps down to her ears and a clear elastic over her
cheeks - old and burnt now: dusky red, singed black ends still glowing where they burnt, a
scorched hole, frayed tails. When she gets angry or fires up, her cheeks puff up in a huff, her
face, ears, chest and paws flush red-hot (each ramp swapped tone for tone into a dull red, then a
red-hot one), her quills go molten amber (tips first), flames flare off them, and the furnace
heats up round her; it all cools back in settle. Every colour comes from the pack's own ramps
(ashsoil, char, ash, stone, fire, lamp, blood, red, wood).

How she is painted (2D, by hand-designed shapes - no 3D model)
  * Every part is a drawn shape (face outline under the quill line, snout, cheeks, ears, paws, bow
    loops, knot and straps, the coal lumps) shaded with designed tone clusters: a light shape over
    the brow and the lit cheek, shadow shapes where the right cheek turns away, round the eyes,
    under the snout and the chin, firelight along her lower rims, a velvet sheen and inner folds
    on the bow - each cut from ONE ramp, its edges feathered with short strokes that run along
    the fur, never per-pixel noise or dither. The paws are small hand-lettered pixel shapes.
  * Quills are tapered strokes laid in rows fanning out from behind her face (outer rows first,
    so inner tips lie over the roots behind): root, black band, ash or ember tip, snapped to clean
    pixel slopes; foreshortened inside, long spikes on the rim, ember-warm just above the coals.
  * The coal heap is drawn in the furnace's own coal style (dark lumps with an ashen sheen on top,
    glowing in their cracks and undersides) and is part of her sprite, so it overlaps her right;
    the furnace's front coals still go over it.
  * Face rig: eyelids (blink, half-lidded, sleepy, a fierce squint), happy/closed/squeezed eyes,
    eyes glancing, brows suggested by fur tufts, mouths (smile, talk, grin, o, pout, frown, yawn,
    chew, smug, shout, spit, lick), hamster cheeks that puff and stuff full, ears that perk,
    droop and flatten, bristling quills, paws that rest, knead, tap, grip and tremble, hold a
    snack and come up beside her cheeks.
  * Textures are painted once and moved whole (head bob, the back rising a pixel on the
    in-breath), so nothing boils. Flames are tongues with a swaying, hooking spine and a tapering
    width cut into the fire ramp (dark red rim, orange, yellow, white-yellow core); sparks, some
    shaped like little stars; ember motes drift up round her. Every motion uses whole-number
    frequencies over its loop, so loops close exactly. At her default spot the flames stay under
    the furnace's arch.
  * Every frame gets ash_palette.despeckle() (eyes, shines, strap, paws and quill strokes are
    spared) and then ash_palette.selout(); sparks, motes, smoke and steam go on after the outline.

Animations (112x112 frames, sitting point ANCHOR; 10 fps): idle 16, talk 12, happy 12, ignite 16,
burn 16, settle 12, curl 16, giggle 12, surprised 12, sleepy 16, grumpy 12, worried 12, proud 12,
eat_firewood 24, chomp 10, angry 24 (wants your attention), spit_fire 36 (a beetle walks by and
gets singed). ``stove_heat`` is the furnace's warm light (calm 16, ignite 16, burn 16, settle 12):
plain RGBA pixels from the lamp and fire ramps with alpha in the furnace's 180x125 box; HEAT_FOR
says which state goes with each of her animations (a faint heat shimmer rises over her even when
calm).

    python3 teahouse-assets/generator/hedgehog_spirit.py      # rebuild(): everything below

rebuild() writes teahouse-assets/ashwood_forest/hedgehog_spirit/ (per animation: sheet, frame 0,
JSON, 4x preview, GIF; the heat; the beetle on its own; a contact sheet; a furnace check) and
replaces the fire spirit in the pack (props/room1, props_3x/room1, preview/fire_spirit_*.gif,
scene.json and demo/scene.js). The pack build (props_cook.py) draws her through prop_anims() and
heat_anims().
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
import physics_motion as PM

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'ashwood_forest', 'hedgehog_spirit')

# ---------------------------------------------------------------- her colours (the pack's own ramps, dark -> light)
def ramp(name):
    return [np.array(c, np.uint8) for c in pixel.RAMPS[name]]


def C(name):
    return np.array(pixel.PAL[name], np.uint8)


FIRE, LAMP, CHAR, ASH = ramp('fire'), ramp('lamp'), ramp('char'), ramp('ash')
STONE, BLOOD = ramp('stone'), ramp('blood')
FUR = ramp('ashsoil')[:6]            # her fur: charcoal to warm ash-grey
QUILL = [CHAR[0], CHAR[1], CHAR[2], ASH[2], ASH[3]]   # the spines: charcoal
SKIN = STONE                         # bare skin (snout, paw pads): the coals' own cool grey
BOW = ramp('red')                    # the old bow: dusky red
WARMFUR = [BLOOD[max(0, i - 1)] for i in range(6)]   # heating: fur tones swapped into a dull red...
REDFUR = BLOOD[:6]                   # ...then red-hot
AMBER = [FIRE[0]] + LAMP             # molten quills
SINGE = [C('wood0'), C('wood1'), C('wood2')]          # burnt ribbon: brown-black to brown
GLINT = C('mist6')                                     # eye catchlights, the wet nose
SHINE = C('ash7')

LIGHT = np.array([-0.55, -0.72, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)

# ---------------------------------------------------------------- sprite frame
W, H = 112, 112
ANCHOR = (56, 108)                # her sitting point inside the frame
FPS = 10
SCENE_XY = (84, 234)              # frame's top-left in the scene at her default spot (sits at 140, 342)
SCALE = 1.0                       # px per local unit: she is about 58 px wide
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


# ---------------------------------------------------------------- drawing in local units
class Pen:
    """Draws vector marks (in local units) straight into a frame at an integer pixel offset."""

    def __init__(self, F, anchor, s, ox=0, oy=0):
        self.F, self.ax, self.ay, self.s, self.ox, self.oy = F, anchor[0], anchor[1], s, ox, oy
        self.h, self.w = F.keep.shape

    def X(self, x):
        return self.ax + self.s * x + self.ox

    def Y(self, y):
        return self.ay + self.s * y + self.oy

    def ell(self, cx, cy, rx, ry, col, ang=0.0, keep=True, where=None):
        X0, Y0, s = self.X(cx), self.Y(cy), self.s
        R = max(rx, ry) * s + 1
        ca, sa = math.cos(ang), math.sin(ang)
        out = []
        for Y in range(int(Y0 - R), int(Y0 + R) + 2):
            for X in range(int(X0 - R), int(X0 + R) + 2):
                dx, dy = (X + 0.5 - X0) / s, (Y + 0.5 - Y0) / s
                u, v = (dx * ca + dy * sa) / rx, (-dx * sa + dy * ca) / ry
                if u * u + v * v <= 1.0 and 0 <= X < self.w and 0 <= Y < self.h:
                    if where is None or where(X, Y, u, v):
                        if col is not None:
                            self.F.pxi(X, Y, col, keep)
                        out.append((X, Y, u, v))
        return out

    def line(self, pts, col, w=1.0, keep=True):
        """Polyline (local points), w in pixels; 1 px lines are kept pixel-perfect."""
        cells = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            X0, Y0, X1, Y1 = self.X(x0), self.Y(y0), self.X(x1), self.Y(y1)
            n = int(max(abs(X1 - X0), abs(Y1 - Y0)) * 3) + 1
            for i in range(n + 1):
                t = i / n
                c = (int(math.floor(X0 + (X1 - X0) * t)), int(math.floor(Y0 + (Y1 - Y0) * t)))
                if not cells or cells[-1] != c:
                    cells.append(c)
        if w <= 1.2:
            cells = _pixel_perfect(cells)
            for X, Y in cells:
                self.F.pxi(X, Y, col, keep)
        else:
            r = w / 2.0
            for X, Y in cells:
                for dy in range(-int(r) - 1, int(r) + 2):
                    for dx in range(-int(r) - 1, int(r) + 2):
                        if dx * dx + dy * dy <= r * r:
                            self.F.pxi(X + dx, Y + dy, col, keep)
        return cells

    def px(self, x, y, col, keep=True):
        self.F.pxi(int(math.floor(self.X(x))), int(math.floor(self.Y(y))), col, keep)


def _pixel_perfect(cells):
    """Drop the corner pixel of every L-step, so 1 px lines read clean."""
    out = []
    for c in cells:
        if out and out[-1] == c:
            continue
        out.append(c)
        while len(out) >= 3:
            a, b, d = out[-3], out[-2], out[-1]
            if (a[0] == b[0] or a[1] == b[1]) and (b[0] == d[0] or b[1] == d[1]) and a[0] != d[0] and a[1] != d[1]:
                out.pop(-2)
            else:
                break
    return out


def superell(P, cx, cy, rx, ry, e_top=2.0, e_bot=3.0):
    u, v = np.abs(P.X - cx) / rx, (P.Y - cy) / ry
    e = np.where(v < 0, e_top, e_bot)
    return u ** e + np.abs(v) ** e <= 1.0


def edge_down(m):
    """Pixels on the lower edge of a mask (nothing of the mask below them)."""
    below = np.zeros_like(m)
    below[:-1] = m[1:]
    return m & ~below


def edge_up(m):
    above = np.zeros_like(m)
    above[1:] = m[:-1]
    return m & ~above


WOOD = ramp('wood')


# ---------------------------------------------------------------- the quill halo
def quill(P, bx, by, ang, L, w0, cols, s, lit_side=True):
    """One tapered quill from pixel (bx, by) at angle `ang`, L px long, w0 px wide at the root.
    cols = (root, band, tip, band_light). Returns its tip pixels."""
    root, band, tip, band_hi = cols[:4]
    tips = []
    if s < 1.5:                                     # 1x: a clean pixel stroke, 2 px at the root
        dx, dy = clean_dir(math.cos(ang), math.sin(ang))
        n = int(round(L))
        pts = stroke_px(bx, by, dx, dy, n)
        nx, ny = (-dy, dx) if abs(dx) >= abs(dy) else (-dy, dx)
        ox, oy = (0, 1) if abs(dx) >= abs(dy) else (1, 0)
        for i, (X, Y) in enumerate(pts):
            t = i / max(1, n - 1)
            c = root if t < 0.22 else (band if t < 0.62 else tip)
            if len(cols) > 4 and i == n - 1:
                c = cols[4]                                 # the very tip
            P.pxi(X, Y, c, keep=True)
            if t < 0.45 and w0 >= 2:
                P.pxi(X + ox, Y + oy, root if t < 0.22 else band, keep=True)
            if t >= 0.62:
                tips.append((X, Y))
        return tips
    ca, sa = math.cos(ang), math.sin(ang)
    nx, ny = -sa, ca
    # which side of the quill faces the light (upper left)
    lit_n = 1 if (nx * LIGHT[0] + ny * LIGHT[1]) > 0 else -1
    steps = int(L * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        hw = (w0 * (1 - t) ** 0.9 + 0.9 * t) / 2.0
        cx, cy = bx + ca * L * t, by + sa * L * t
        c = root if t < 0.24 else (band if t < 0.6 else tip)
        k = int(math.ceil(hw))
        for o in range(-k, k + 1):
            oo = o * 0.5
            if abs(oo) > hw:
                continue
            X, Y = int(math.floor(cx + nx * oo)), int(math.floor(cy + ny * oo))
            cc = c
            if c is band and oo * lit_n > hw * 0.3:
                cc = band_hi
            P.pxi(X, Y, cc, keep=True)
            if t >= 0.6:
                tips.append((X, Y))
    return tips


def quill_cols(th, rho, cl, warm_k=1.0, dark=False):
    """Colours of a quill by where it sits on the halo: th = angle (deg, 0 = up, +90 = right),
    rho = 0 at the face .. 1 at the rim, cl = clumping (-1..1), dark = one of the dark quills.
    Charcoal spines: black bands, ash-grey where the light from the upper left catches them (paler
    ash spikes on the crown), and on the rim the tips glow like embers - brightest low down where
    they face the fire. Returns (root, band, tip, band_light)."""
    lit = 0.5 + 0.5 * math.cos(math.radians(th + 40)) + 0.2 * cl - 0.22 * (1 - rho)
    crown = abs(th) < 55 and rho < 0.62
    warm = max(0.0, min(1.0, (abs(th) - 120) / 30)) * warm_k
    if rho > 0.82:                                       # the rim: tips glowing in locks, like embers
        hot = cl > 0.05
        if warm > 0.5:
            return QUILL[2], QUILL[0], FIRE[1], QUILL[1], LAMP[2] if not dark else FIRE[2]
        if dark:
            return QUILL[2], QUILL[0], QUILL[1], QUILL[1], FIRE[1] if hot else QUILL[2]
        if lit > 0.55:
            return QUILL[3], QUILL[1], ASH[4] if lit > 0.75 else ASH[3], QUILL[2], FIRE[2] if hot else ASH[5]
        return QUILL[2], QUILL[0], FIRE[0] if hot else QUILL[3], QUILL[1], FIRE[2] if hot else QUILL[4]
    if warm > 0.5:
        return QUILL[2], QUILL[0], FIRE[1] if not dark else QUILL[3], QUILL[1]
    if crown and not dark:
        return QUILL[3], QUILL[1], ASH[6] if lit > 0.45 else ASH[5], QUILL[4]
    if lit > 0.42:
        if dark:
            return QUILL[2], QUILL[0], QUILL[4] if lit > 0.7 else QUILL[3], QUILL[1]
        if lit > 0.8:
            return QUILL[3], QUILL[1], ASH[5], QUILL[3]
        if lit > 0.6:
            return QUILL[3], QUILL[1], ASH[4], QUILL[3]
        return QUILL[2], QUILL[1], ASH[3], QUILL[2]
    if dark:
        return QUILL[2], QUILL[0], QUILL[2], QUILL[1]
    if lit > 0.2:
        return QUILL[2], QUILL[0], ASH[2] if cl > -0.2 else ASH[3], QUILL[1]
    return QUILL[1], CHAR[0], ASH[2], QUILL[2]


# ---------------------------------------------------------------- pose parameters
def pose(**kw):
    p = dict(dx=0, dy=0, breath=0, head_dx=0, head_dy=0, flush=0.0,
             eyes='open', lid=0.0, look=(0.0, 0.0), brow=None, mouth='smile', talk=0.0, blush=0.0,
             ear_l=0.0, ear_r=0.0, ear_drop=0.0, cheeks=0, puff=0,
             bow=0.0, glow=0.0, flame=0.0, rim=0.0, t=0.0, sparks=0.19, stars=0.0, smoke=-1.0, warm=0.0,
             sniff=0, burst=-1.0, embers=0.25, motes=1.0, stick=None, crumbs=-1.0,
             huff=-1.0, sweat=-1.0, sparkle=-1.0, curl=False, tongue=0.0, swell=0,
             arm_l='rest', arm_r='rest', foot_l=0.0, foot_r=0.0, tremble=0, steam=-1.0, bug=None,
             jet=0.0, jet_t=0.0, jet_to=(24.0, -5.0), jet_w=1.0, burnt_puff=-1.0,
             # the physics layer (see Rig): squash/stretch about her seat, flames and bow tails dragged
             # along, the clock for the particles, and the moments things are thrown off
             sx=1.0, sy=1.0, fl_lean=0.0, fl_stretch=0.0, bow_up=0.0, sec=0.0, period=1.6, loop=True,
             burst_at=(), crumb_at=(), steam_at=(), huff_at=(), smoke_at=(), bugsmoke_at=())
    p.update(kw)
    return p


# ---------------------------------------------------------------- her
class Hog:
    """Her static layers, painted once in local units (anchor = sitting point, s px per unit),
    and frame(q) to put a pose together. Front view, face centred."""

    HDY = 10.0                 # her head sits this low in the coal heap (local units)

    def __init__(self, w=W, h=H, anchor=ANCHOR, s=SCALE, quill_px=None, env=None):
        self.w, self.h, self.anchor, self.s = w, h, anchor, s
        self.big = s >= 1.5
        self.qp = quill_px or (dict(L=7, w0=2, row=2.4, gap=2.3) if not self.big else
                               dict(L=6.6 * s, w0=1.3 * s, row=2.3 * s, gap=1.45 * s))
        self.env = env                    # top row the flames may reach, per column (the arch)
        self._ears, self._halos = {}, {}
        self._bits = {}                   # bouncing crumbs, integrated once
        g = self.g = dict(Q=(0.0, -22.0), halo=(0.0, -29.0, 28.0, 29.0), face_c=(0.0, -34.0),
                          eye=9.5, eye_y=-35.5, nose=(0.0, -30.6), mouth_y=-27.6,
                          ear=(18.6, -45.0, 5.4, 6.6, 0.5), knot=(2.0, -54.0), chest=(0.0, -13.0, 15.5, 12.0))
        self._build()

    def P(self):
        return Painter(self.w, self.h, self.anchor[0], self.anchor[1], self.s)

    def visor_y(self, X):
        """Where the forehead quills start (local y) at local x: an arc dipping to a widow's peak."""
        return -41.4 - 3.4 * (X / 15.0) ** 2 + 1.2 * np.clip(1 - np.abs(X) / 3.4, 0, 1)

    # ---------------------------------------------------------- static layers
    def _build(self):
        self._cracks = {}
        self.halo(0)
        self.L_body = self._body()
        self.L_face = {k: self._face(k) for k in (0, 1, 2)}
        self.lumps = self._coal_rim()
        self.L_bow, self.bow_info = self._bow()
        self.L_strap = {k: self._strap(k) for k in (0, 1, 2)}
        self._ridge()

    def halo(self, puff):
        """The quill halo: rows of tapered quills fanning out from behind her face (outer rows
        first, so every inner row's tips lie over the roots behind). puff = 1 bristles it."""
        if puff in self._halos:
            return self._halos[puff]
        s = self.s
        P = self.P()
        hx, hy, rx, ry = self.g['halo']
        grow = 2.6 * puff
        m = superell(P, hx, hy, rx + grow, ry + grow, 2.0, 2.4) & (P.Y < -8.0)
        qx, qy = self.g['Q']
        th = np.degrees(np.arctan2(P.X - qx, -(P.Y - qy)))
        lit = 0.5 + 0.5 * np.cos(np.radians(th + 40))
        warm = np.clip((np.abs(th) - 118) / 40, 0, 1)
        base = np.where(warm > 0.45, 0, np.where(lit > 0.62, 1, np.where(lit > 0.4, 3, 2)))
        P.put(m & (base == 0), QUILL[1])
        P.put(m & (base == 1), QUILL[3])
        P.put(m & (base == 3), QUILL[2])
        P.put(m & (base == 2), QUILL[1])
        rng = random.Random(31 + puff)
        cl = clump(P, 9.0, 4)
        qp = self.qp
        L, w0, row, gap = qp['L'] * (1 + 0.18 * puff), qp['w0'], qp['row'], qp['gap']
        QX, QY = P.ox + s * qx, P.oy + s * qy
        ys, xs = np.nonzero(m)
        r = np.hypot(xs + 0.5 - QX, ys + 0.5 - QY)
        r_out = r.max()
        r_in = 9.0 * s
        tips = []
        rr, k = r_out - L * 0.35, 0
        while rr > r_in:
            dth = gap / rr
            a = -math.pi + ((k % 2) * 0.5 + rng.uniform(-0.2, 0.2)) * dth
            while a < math.pi:
                aa = a + rng.uniform(-0.15, 0.15) * dth
                r_j = rr + (rng.uniform(-0.45, 0.45) * row if self.big else 0.0)
                bx, by = QX + r_j * math.sin(aa), QY - r_j * math.cos(aa)
                X, Y = int(bx), int(by)
                if 0 <= X < P.w and 0 <= Y < P.h and m[Y, X]:
                    # the edge of the halo along this direction, for rho
                    rho = min(1.0, rr / max(1.0, self._edge_r(m, QX, QY, aa)))
                    tilt = rng.uniform(-0.32, 0.32) * (1 - 0.6 * rho)
                    ang = aa - math.pi / 2 + tilt               # radial, in screen terms
                    cols = quill_cols(math.degrees(aa), rho, cl[Y, X], dark=rng.random() < 0.3)
                    ln = L * rng.uniform(0.85, 1.15) * (0.42 + 0.62 * rho ** 1.6)
                    if self.big and rho > 0.8 and rng.random() < 0.18:
                        ln *= 1.35                                  # a few long ones break the outline
                    tp = quill(P, bx, by, ang, ln, w0, cols, s)
                    if rho > 0.78 and tp and 0 <= tp[-1][0] < P.w and 0 <= tp[-1][1] < P.h:
                        tips.append((tp[-1][0], tp[-1][1], math.degrees(aa), rho))
                a += dth
            rr -= row
            k += 1
        self._halos[puff] = (P, tips, m)
        return self._halos[puff]

    def cracks(self, puff):
        """The coat's lava cracks for this halo, laid where the coat shows round her head and bow."""
        if puff not in self._cracks:
            P, tips, m = self.halo(puff)
            hy = int(round(self.HDY * self.s))
            cover = np.zeros_like(m)
            for L in [self.L_face[0], self.L_bow] + [self.ear(sd, 0.0) for sd in (-1, 1)]:
                cm = L.a[..., 3] > 0
                cover[hy:] |= cm[:self.h - hy]
            vis = m & ~cover
            QX, QY = P.ox + self.s * self.g['Q'][0], P.oy + self.s * self.g['Q'][1]
            self._cracks[puff] = self._crack_paths(vis, QX, QY, seed=19 + puff, n=14, r=(14.0, 36.0),
                                                   ang=(0.0, 2.3))
        return self._cracks[puff]

    def _crack_paths(self, m, QX, QY, seed=19, n=13, r=(16.0, 31.0), ang=(0.3, 2.25)):
        """Hairline cracks across the charcoal coat, where the fire inside shows through: short
        jagged lines running across the spines, each with its own phase for a slow pulse."""
        rng = random.Random(seed)
        inner = ndi.binary_erosion(m)
        h, w = m.shape
        out = []
        tries = 0
        while len(out) < n and tries < n * 30:
            tries += 1
            a = (1 if len(out) % 2 else -1) * rng.uniform(*ang)
            rr = rng.uniform(*r)
            x, y = QX + rr * math.sin(a), QY - rr * math.cos(a)
            if not (0 <= int(x) < w and 0 <= int(y) < h and inner[int(y), int(x)]):
                continue
            tx, ty = math.cos(a), math.sin(a)                  # across the spines
            rx_, ry_ = math.sin(a), -math.cos(a)               # along them
            cells = []
            for k in range(rng.randint(4, 8)):
                j = rng.choice((-0.9, 0.0, 0.0, 0.9))
                dx, dy = tx + j * rx_, ty + j * ry_
                d = max(abs(dx), abs(dy))
                x, y = x + round(dx / d), y + round(dy / d)
                X, Y = int(x), int(y)
                if 0 <= X < w and 0 <= Y < h and inner[Y, X]:
                    cells.append((X, Y))
            cells = _pixel_perfect(cells)
            if len(cells) >= 4:
                out.append((cells, rng.random()))
        return out

    @staticmethod
    def _edge_r(m, QX, QY, a):
        r = 4.0
        h, w = m.shape
        while True:
            X, Y = int(QX + r * math.sin(a)), int(QY - r * math.cos(a))
            if not (0 <= X < w and 0 <= Y < h) or not m[Y, X]:
                return r
            r += 1.0

    def _face_mask(self, P, cheeks=0):
        """Her face: a rounded brow under the quill line and big round hamster cheeks bulging out
        at the sides (wider than at the eyes); cheeks = 1 puffed, 2 stuffed full."""
        c = cheeks
        m = (P.ell(0, -38.6, 13.6, 9.2) | P.ell(-11.2 - 1.0 * c, -28.6 + 0.3 * c, 12.4 + 1.6 * c, 10.4 + 1.0 * c)
             | P.ell(11.2 + 1.0 * c, -28.6 + 0.3 * c, 12.4 + 1.6 * c, 10.4 + 1.0 * c) | P.ell(0, -24.2, 9.0, 5.4))
        return m & (P.Y > self.visor_y(P.X))

    def _face(self, cheeks=0):
        """Face fur: designed tone zones (light over the brow, the bridge of the muzzle and the left
        cheek; shadow where the right cheek turns away, round the eyes, under the muzzle and the
        jaw), their edges feathered along the fur that runs out from the nose; tufts on the cheeks;
        warm ember light from the coals along the lower rims."""
        P = self.P()
        s = self.s
        m = self._face_mask(P, cheeks)
        nx, ny = self.g['nose']
        fx, fy = P.X - nx, P.Y - (ny + 1.0)
        fn = np.hypot(fx, fy) + 1e-6
        st = fur_strokes(P, fx / fn, fy / fn, period=2.4 * (1.6 if self.big else 1.0), seed=5)
        c = cheeks
        z = np.full(P.X.shape, 4)
        z = feather(z, P.ell(-5.0, -38.4, 8.0, 3.2, 0.1), 5, st, 0.5)             # brow, lit
        z = feather(z, P.ell(-9.5, -35.4, 4.1, 3.8), 4, st, 0.25)                 # eye sockets
        z = feather(z, P.ell(9.5, -35.4, 3.9, 3.6), 3, st, 0.2)
        # the hamster cheeks: each a round puff, lit on its upper left, shaded below and outside,
        # with a soft crease where it meets the snout
        for sgn in (-1, 1):
            cx, cy = sgn * (11.2 + 1.0 * c), -28.6 + 0.3 * c
            rx, ry = 12.4 + 1.6 * c, 10.4 + 1.0 * c
            z = feather(z, P.ell(cx + sgn * rx * 0.55, cy + ry * 0.35, rx * 0.5, ry * 0.6), 3 if sgn < 0 else 2, st, 0.6)
            z = feather(z, P.ell(cx - 2.6, cy - 2.4, rx * 0.42, ry * 0.36, 0.3), 5 if sgn < 0 else 4, st, 0.5)
            z = feather(z, P.ell(cx, cy + ry * 0.8, rx * 0.6, ry * 0.22), 3 if sgn < 0 else 2, st, 0.4)
            z = feather(z, P.ell(sgn * 6.6, -26.4, 1.2, 4.0, -sgn * 0.35), 3, st, 0.25)
        z = feather(z, P.ell(0, -19.6, 7.6, 1.9), 2, st, 0.4)                     # under the chin
        # the muzzle comes toward us: lit on its bridge, a soft shadow under it and on its right
        z = feather(z, P.ell(0.6, -26.4, 5.8, 1.9), 3, st, 0.3)
        z = feather(z, P.ell(5.6, -29.6, 1.6, 3.6, -0.3), 3, st, 0.3)
        z = feather(z, P.ell(-0.8, -33.2, 3.0, 2.6), 5, st, 0.3)
        z = feather(z, P.ell(-3.4, -30.2, 1.8, 2.6, 0.3), 5, st, 0.3)
        vy = self.visor_y(P.X)
        band = P.Y < vy + 1.3
        z[band & (P.X > -6)] = np.minimum(z[band & (P.X > -6)], 3)
        z[(P.Y < vy + 1.0) & (P.X > 7)] = 2                                        # quills shade the brow
        # soot: a smudge across the left cheek, one over the right brow, a smear on the right cheek
        for (sx, sy, srx, sry, sa, lv) in ((-15.0 - c, -27.0, 4.2, 2.2, -0.35, 3), (-14.6 - c, -26.6, 2.0, 1.1, -0.35, 2),
                                           (6.4, -41.0, 3.2, 1.3, 0.15, 3), (15.4 + c, -24.8, 2.6, 1.5, 0.5, 2)):
            sm = P.ell(sx, sy, srx, sry, sa)
            z = feather(z, sm & (z >= lv), lv, st, 0.4)
        paint_tones(P, m, z, FUR)
        # the snout: bare, ashen skin round the nose (the coals' grey), fading into the fur
        zs = np.full(P.X.shape, -1)
        zs = feather(zs, P.ell(0.0, -30.4, 5.2, 5.0), 3, st, 0.45)
        zs = feather(zs, P.ell(-1.6, -33.0, 2.8, 1.8, 0.3), 4, st, 0.3)
        zs = feather(zs, P.ell(-3.2, -29.6, 1.4, 2.2, 0.3), 4, st, 0.25)
        zs[(zs >= 3) & P.ell(4.0, -28.2, 1.8, 2.6)] = 2
        for lv in (2, 3, 4):
            P.put(m & (zs == lv), SKIN[lv])
        # soft tufts all round the cheeks, radiating out from the middle of her face
        self._outline_tufts(P, m, (0.0, -30.0), seed=8 + c, step=3, small=not self.big, under=True)
        if self.big:
            self._strands(P, m, z, (nx, ny + 1.0), seed=7, n=int(260 * s / 2.45), avoid=[
                (-9.5, -35.5, 4.2), (9.5, -35.5, 4.2), (0.0, -30.0, 6.0)])
        # firelight from the coals below: the fur along her lower rims catches it, brightest at
        # the very edge (the fur tips facing the fire)
        m2 = P.a[..., 3] > 0
        ed = edge_down(m2) & m
        ed2 = edge_down(m2 & ~ed) & m & ~ed
        low = P.Y > -27.0
        P.put(ed2 & low & (P.Y > -22.0), FUR[5])
        P.put(ed & low, LAMP[1])
        P.put(ed & low & (P.Y > -21.0) & (np.abs(P.X) < 17), LAMP[2])
        self.m_face = m2
        return P

    def _strands(self, P, m, z, origin, seed=0, n=200, avoid=(), ramp_=None, down=False):
        """Painted fur: short strokes that follow the fur (out from `origin`, or downward), each a
        step lighter or darker than the zone it sits on, lighter toward the light."""
        rmp = ramp_ or FUR
        rng = random.Random(seed)
        ys, xs = np.nonzero(m)
        if not len(xs):
            return
        for _ in range(n):
            i = rng.randrange(len(xs))
            X0, Y0 = xs[i], ys[i]
            x, y = P.X[Y0, X0], P.Y[Y0, X0]
            if any(math.hypot(x - ax, y - ay) < ar for ax, ay, ar in avoid):
                continue
            if down:
                dx, dy = rng.uniform(-0.35, 0.35), 1.0
            else:
                dx, dy = x - origin[0], y - origin[1]
            d = math.hypot(dx, dy) + 1e-6
            dx, dy = dx / d, dy / d
            lv = int(z[Y0, X0])
            up = rng.random() < (0.55 if (x < 0) else 0.35)
            c = rmp[min(len(rmp) - 1, lv + 1)] if up else rmp[max(1, lv - 1)]
            ln = rng.uniform(2.5, 5.5)
            curl = rng.uniform(-0.12, 0.12)
            for k in range(int(ln)):
                X = int(round(X0 + dx * k - dy * curl * k * k))
                Y = int(round(Y0 + dy * k + dx * curl * k * k))
                if 0 <= X < P.w and 0 <= Y < P.h and m[Y, X]:
                    P.pxi(X, Y, c)

    def _outline_tufts(self, P, m, origin, seed=0, step=3, col_l=None, col_r=None, small=False, under=False):
        """Wispy fur poking out round an outline, radiating from `origin` (under = the tufts
        pointing down catch the firelight from below)."""
        rng = random.Random(seed)
        edge = m & ~ndi.binary_erosion(m)
        ys, xs = np.nonzero(edge)
        ox, oy = P.ox + P.s * origin[0], P.oy + P.s * origin[1]
        for X0, Y0 in zip(xs, ys):
            if (X0 * 7 + Y0 * 13) % step:
                continue
            dx, dy = X0 - ox, Y0 - oy
            d = math.hypot(dx, dy) + 1e-6
            dx, dy = dx / d, dy / d
            if dy < -0.55:
                continue                                   # not into the quills on top
            ln = rng.uniform(1.0, 2.6) if small else rng.uniform(2.0, 4.5)
            c = (col_l or FUR[4]) if dx < 0.2 else (col_r or FUR[3])
            if under and dy > 0.3:
                c = LAMP[2] if dy > 0.75 else LAMP[1]
            for k in range(1, int(ln) + 1):
                X = int(round(X0 + dx * k + rng.uniform(-0.3, 0.3)))
                Y = int(round(Y0 + dy * k))
                if 0 <= X < P.w and 0 <= Y < P.h and not P.a[Y, X, 3]:
                    P.pxi(X, Y, c)

    def mound_top(self, x):
        """The crest of the coal heap round her at local x (local y; up is negative): low under her
        chin where her paws rest, heaped up against her cheeks, falling away to the bed at the sides."""
        ax = abs(x)
        lumpy = 0.7 * math.sin(x * 0.9 + 0.4) + 0.5 * math.sin(x * 1.9 + 2.1)
        return (lumpy * min(1.0, ax / 12.0) - 1.0 - 15.5 * math.exp(-((ax - 21.0) / 9.5) ** 2) - 3.0 * math.exp(-((ax - 37.0) / 7.0) ** 2)
                - 2.0 * math.exp(-(ax / 7.0) ** 2) + 0.08 * max(0.0, ax - 42.0))

    def _coal_rim(self):
        """The coal bed heaped round her: a crest of lumps mounded against her cheeks (low under her
        chin), a second row between and below them, a front row along the foot. Returns the lumps,
        back to front (their glow breathes per frame)."""
        rng = random.Random(61)
        lumps = []

        def add(x, y, rx, ry, heat):
            lumps.append(dict(x=x, y=y, rx=rx, ry=ry, heat=heat, ph=rng.uniform(0, 6.28), k=rng.choice((1, 1, 2)),
                              tilt=rng.uniform(-0.3, 0.3), ash=rng.random() < 0.35))
        x = -51.0
        while x < 48:                                              # the crest
            ax = abs(x)
            rx, ry = rng.uniform(3.6, 5.6), rng.uniform(2.6, 3.6)
            if ax < 15:
                rx, ry = rx * 0.8, ry * 0.8
            if ax > 42:
                rx, ry = rx * 0.75, ry * 0.8
            cx = x + rx
            if abs(cx) < 50:
                add(cx, self.mound_top(cx) + ry * 0.7 + rng.uniform(-0.5, 0.5), rx, ry,
                    rng.uniform(0.25, 0.8) + 0.25 * math.exp(-(cx / 16.0) ** 2))
            x += rx * 1.5 + rng.uniform(0.2, 1.2)
        for k in (1, 2, 3):                                        # rows down the slope of the heap
            x = -48.0 + 2.1 * k
            while x < 46:
                rx, ry = rng.uniform(3.8, 6.0), rng.uniform(2.6, 3.4)
                cx = x + rx
                y = self.mound_top(cx) + ry * 0.7 + 3.4 * k + rng.uniform(-0.4, 0.6)
                if y < 0.6 and abs(cx) < 48:
                    add(cx, y, rx, ry, rng.uniform(0.4, 0.95))
                x += rx * 1.6 + rng.uniform(0.0, 1.5)
        x = -50.0
        while x < 48:                                              # the front row
            rx, ry = rng.uniform(3.8, 6.0), rng.uniform(2.2, 3.0)
            cx = x + rx
            if abs(cx) < 50:
                add(cx, rng.uniform(1.6, 3.0), rx, ry, rng.uniform(0.35, 0.8) + 0.2 * math.exp(-(cx / 18.0) ** 2))
            x += rx * 1.45 + rng.uniform(0.0, 1.0)
        lumps.sort(key=lambda l: l['y'])
        return lumps

    COAL_HEAT = ['ink', 'wood0', 'red0', 'fire0', 'fire1', 'fire2', 'fire3', 'fire4', 'fire5']

    def coal_rim(self, t):
        """The heap, drawn in the furnace's own coal style: dark lumps with an ashen sheen on top,
        glowing in their cracks and undersides (the hottest right through), and the bed glowing in
        the crevices between them - hottest where they close in."""
        P = self.P()
        heat = [C(n) for n in self.COAL_HEAT]
        lm = np.zeros((self.h, self.w), bool)
        YY, XX = np.mgrid[0:self.h, 0:self.w]
        for l in self.lumps:
            h = l['heat'] * (0.78 + 0.22 * math.sin(2 * math.pi * l['k'] * t + l['ph']))
            u, v = P.ell_uv(l['x'], l['y'], l['rx'], l['ry'])
            u2 = u + l['tilt'] * v
            r = np.abs(u2) ** 2.6 + np.abs(v) ** 2.2
            m = r <= 1
            if not m.any():
                continue
            lm |= m
            under = v + 0.25 * np.abs(u)                               # 1 at the hot underside
            g = h * (0.55 + 0.6 * np.clip(under, 0, None)) - np.where((r < 0.35) & (h < 0.8), 0.35, 0.0)
            crack = ((np.floor(XX * 1.7 + YY * 2.3 + l['ph'] * 5).astype(int) % 7) == 0) & (r < 0.8)
            idx = np.full(P.X.shape, -1)
            idx[(g > 0.45) & (under > 0.35)] = 4
            idx[(g > 0.62) & (under > 0.2)] = 5
            idx[(g > 0.8) & (under > 0.2)] = 6
            if h > 0.4:
                idx[crack] = 6 if h > 0.6 else 5
            if h > 0.86:
                idx[:] = np.where(r < 0.3, 7, np.where(r < 0.7, 6, 5))
            for i in range(4, 8):
                P.put(m & (idx == i), heat[i])
            dark = m & (idx < 0)
            P.put(dark & (v < 0.3), C('stone0'))
            P.put(dark & (v >= 0.3), heat[0])
            P.put(dark & (v < -0.35) & (u < 0.2), C('stone2') if l['ash'] else C('stone1'))
            if l['ash']:
                P.put(dark & (v < -0.55) & (u < -0.15) & (u > -0.6), C('stone3'))
        # the crevices: below the crest, between the lumps, the bed glows through
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        top = np.array([self.mound_top(P.X[0, X]) for X in range(self.w)])
        bed = (P.Y > top[None, :] + 2.6) & (np.abs(P.X) < 49) & (yy < self.h - 1)
        gap = bed & ~lm
        if gap.any():
            near = ndi.uniform_filter(lm.astype(float), 3) * 9                   # lump pixels round each gap pixel
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
            lvl = np.where(near >= 6 - pulse, 3, np.where(near >= 4, 2, 1))
            for i, c in ((1, FIRE[1]), (2, FIRE[2]), (3, FIRE[3])):
                P.put(gap & (lvl == i), c)
        return P

    # her right front paw (mirrored for the left): local (x, y) of its centre and its shape
    PAW = {
        'rest': ((9.6, -6.0), 'rest'), 'fist': ((9.6, -5.6), 'grip'), 'lift': ((10.2, -10.2), 'rest'),
        'tap': ((9.6, -8.6), 'rest'), 'pat': ((9.2, -8.0), 'rest'), 'hold': ((3.6, -12.0), 'hold'),
        'together': ((6.0, -5.8), 'grip'), 'knead': ((9.6, -6.8), 'spread'), 'up': ((14.6, -15.0), 'palm'),
    }
    PAW_ALIAS = {'side': 'rest', 'wave': 'up', 'reach': 'rest', 'hip': 'fist', 'mouth': 'pat', 'cheek': 'up',
                 'cross': 'together', 'wring': 'together', 'cheer': 'lift', 'grip': 'fist'}
    # paw shapes, drawn as a right paw: '#' fur, 'n' the line between two toes, 'e' firelight on
    # the toes from the coals below, 'k' a claw, 'K' a claw dug in, 'p' the dark charcoal pad, 'q'
    # a toe bean
    PAW_ART = {
        'rest': ['..#####..',
                 '.#######.',
                 '#########',
                 '#########',
                 '##n###n##',
                 '.en#E#ne.',
                 '.k..k..k.'],
        'grip': ['..#####..',
                 '.#######.',
                 '#########',
                 '##n###n##',
                 '.en#E#ne.',
                 '.K..K..K.'],
        'spread': ['..#####..',
                   '.#######.',
                   '#########',
                   '#n##n##n#',
                   'e.#E.E#.e',
                   'k.k...k.k'],
        'hold': ['.####.',
                 '######',
                 '#n##n#',
                 '#n##n#',
                 '.e..E.'],
        'palm': ['.k..k..k.',
                 '.q.#q#.q.',
                 '#########',
                 '###ppp###',
                 '###ppp###',
                 '.#######.',
                 '..#eEe#..'],
    }

    def paw_spec(self, a):
        def get(k):
            return self.PAW[self.PAW_ALIAS.get(k, k)]
        if isinstance(a, str):
            return get(a)
        (p0, k0), (p1, k1) = get(a[0]), get(a[1])
        t = a[2]
        return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t), (k0 if t < 0.5 else k1)

    def _paw_place(self, q, side, ox, oy):
        spec, lift = (q['arm_l'], q['foot_l']) if side < 0 else (q['arm_r'], q['foot_r'])
        (x, y), kind = self.paw_spec(spec)
        x, y = side * x, y - lift
        X = self.anchor[0] + self.s * x + ox - side * q.get('tremble', 0)
        Y = self.anchor[1] + self.s * y + oy
        return X, Y, x, y, kind

    @staticmethod
    def paw_cols(fl):
        """Her paws' charcoal (outline, shade, base, lit, highlight) - dull red, then red-hot when
        she flushes."""
        if fl > 0.55:
            return [CHAR[0]] + REDFUR[2:6]
        if fl > 0.2:
            return [CHAR[0]] + WARMFUR[2:6]
        return [CHAR[0], FUR[2], FUR[3], FUR[4], FUR[5]]

    def wrists(self, F, q, ox, oy):
        """A furry wrist from each lifted paw down into the coals (drawn before the heap, so the
        coals cover where it goes in)."""
        P = self.P()
        pc = self.paw_cols(q['flush'])
        for side in (-1, 1):
            X, Y, x, y, kind = self._paw_place(q, side, ox, oy)
            art = self.PAW_ART[kind]
            if y + len(art) / 2.0 > self.mound_top(x) - 3.0:
                continue                                               # resting on the coals
            yb = Y + len(art) / 2.0 - 1                                # the paw's lower edge
            for Yp in range(int(yb), self.h - 1):
                k = (Yp - yb) / max(1.0, self.h - yb)
                half = 2.6 + 0.8 * k
                cx = X - side * 0.6 * k * 3
                for Xp in range(int(cx - half), int(cx + half) + 1):
                    e = (Xp + 0.5 - cx) / half
                    if abs(e) > 1:
                        continue
                    c = pc[3] if e < -0.35 else (pc[2] if e < 0.45 else pc[1])
                    if abs(e) > 0.8:
                        c = pc[1] if e < 0 else pc[0]
                    P.pxi(Xp, Yp, c)
        F.over(P)

    def paws(self, F, q, ox, oy):
        """Her two little front paws on the front coals, claws hooked over them, lit by the fire
        from below. They knead and tap, grip and tense, hold a snack, and come up beside her cheeks."""
        pc = self.paw_cols(q['flush'])
        for side in (-1, 1):
            X, Y, x, y, kind = self._paw_place(q, side, ox, oy)
            art = [r if side > 0 else r[::-1] for r in self.PAW_ART[kind]]
            h, w = len(art), len(art[0])
            X0, Y0 = int(round(X - w / 2.0)), int(round(Y - h / 2.0))
            m = np.array([[ch != '.' for ch in r] for r in art])
            # a dark line round it, wherever it lies over her or the coals (not under the claws)
            ring = ndi.binary_dilation(np.pad(m, 1)) & ~np.pad(m, 1)
            claws = np.pad(np.array([[ch in 'kKq' for ch in r] for r in art]), 1)
            for i, j in zip(*np.nonzero(ring)):
                Yp, Xp = Y0 + i - 1, X0 + j - 1
                below_claw = i >= 1 and claws[i - 1, j]
                if 0 <= Yp < self.h and 0 <= Xp < self.w and F.a[Yp, Xp, 3] and not below_claw:
                    F.pxi(Xp, Yp, pc[0], keep=True)
            for i in range(h):
                for j in range(w):
                    ch = art[i][j]
                    if ch == '.':
                        continue
                    u = (j + 0.5) / w * 2 - 1                          # -1 left .. 1 right (screen)
                    v = (i + 0.5) / h * 2 - 1
                    if ch == '#':
                        lit = -(0.65 * u + 0.75 * v)
                        c = pc[4] if lit > 0.75 else (pc[3] if lit > 0.0 else (pc[2] if lit > -0.75 else pc[1]))
                    elif ch == 'n':
                        c = pc[0]
                    elif ch == 'e':                                    # firelight from below on the toes
                        c = LAMP[1]
                    elif ch == 'E':
                        c = LAMP[2]
                    elif ch == 'k':
                        c = ASH[6]
                    elif ch == 'K':
                        c = ASH[5]
                    elif ch == 'p':                                    # the charcoal pad
                        c = CHAR[2] if v > 0.0 else STONE[0]
                    elif ch == 'q':
                        c = CHAR[2]
                    else:
                        continue
                    F.pxi(X0 + j, Y0 + i, c, keep=True)

    def ear(self, side, ang, drop=0.0):
        key = (side, round(ang, 3), round(drop, 2))
        if key in self._ears:
            return self._ears[key]
        ex, ey, rx, ry, a0 = self.g['ear']
        cx, cy = side * ex, ey + drop
        a = side * (a0 + ang)
        P = self.P()
        m = P.ell(cx, cy, rx, ry, a)
        u, v = P.ell_uv(cx, cy, rx, ry, a)
        z = np.full(P.X.shape, 3)
        # charcoal fur: rim light on the upper left of each ear, shadow on the lower right
        lit = -(u * math.cos(a) - v * math.sin(a)) * 0.55 - (u * math.sin(a) + v * math.cos(a)) * 0.8
        z[lit > 0.55] = 4
        z[lit < -0.5] = 2
        paint_tones(P, m, z, FUR)
        # the cup, open toward the face and a little down, glows inside like a coal
        inner = P.ell(cx - side * 0.7, cy + 1.0, rx * 0.55, ry * 0.62, a) & m
        deep = inner & P.ell(cx - side * 1.1, cy + 2.4, rx * 0.4, ry * 0.4, a)
        P.put(inner, FIRE[1])
        P.put(inner & ~deep & P.ell(cx - side * 0.2, cy - 0.6, rx * 0.4, ry * 0.4, a), FIRE[0])
        P.put(deep, FIRE[2])
        # a fringe of fur at the root
        for k in range(-2, 3):
            X, Y = P.to_px(cx + k * 0.9 - side * 0.5, cy + ry * 0.75 - abs(k) * 0.4)
            P.pxi(X, Y, FUR[4] if side < 0 else FUR[3])
        self._ears[key] = P
        return P

    def _bow(self):
        """The plush velvet bow: two puffy loops (each showing the dark hollow inside its fold) and
        a gathered knot - faded dusky red, singed brown-black at the ends, a scorched hole in the
        right loop and a scorch mark on the left one."""
        P = self.P()
        s = self.s
        kx, ky = self.g['knot']
        loops = [(-1, (kx - 9.4, ky - 1.6), 9.4, 6.8, 0.24), (1, (kx + 9.4, ky - 2.2), 9.8, 7.1, -0.2)]
        rng = random.Random(3)
        for sgn, (cx, cy), rx, ry, ang in loops:
            m = P.ell(cx, cy, rx, ry, ang) | taper(P, (kx, ky), (cx, cy), 2.6, ry * 0.8)
            u, v = P.ell_uv(cx, cy, rx, ry, ang)
            z = np.full(P.X.shape, 3)
            z[v > 0.25] = 2
            z[v > 0.72] = 1
            z[P.ell(cx - sgn * 0.6, cy - 2.6, rx * 0.72, ry * 0.36, ang)] = 4          # broad sheen on top
            if sgn < 0:
                z[P.ell(cx - 1.6, cy - 3.4, rx * 0.32, ry * 0.16, ang)] = 5
            # the hollow inside the fold, open toward us
            hol = P.ell(cx - sgn * 4.2, cy + 0.8, rx * 0.36, ry * 0.5, ang) & ~P.ell(cx - sgn * 2.6, cy + 0.2,
                                                                                    rx * 0.36, ry * 0.5, ang)
            z[hol] = 1
            dk = np.hypot(P.X - kx, P.Y - ky)
            z[(dk < 4.8) & (z > 2)] = 2                                             # gathered at the knot
            d_in = ndi.distance_transform_edt(m) / s
            out_side = (P.X - kx) * sgn > rx * 1.05
            wob = 1.1 + 0.8 * np.sin(P.Y * 1.3 + sgn * 2) + 0.5 * np.sin(P.Y * 0.7 + 2)
            singe_a = m & out_side & (d_in < np.clip(wob, 0.7, 2.4))
            singe_b = m & out_side & (d_in < np.clip(wob + 1.3, 1.5, 3.4)) & ~singe_a
            paint_tones(P, m, z, BOW)
            top = edge_up(m) & (v < 0) & ~out_side
            P.put(top, BOW[5] if sgn < 0 else BOW[4])                               # velvet catches the light
            P.put(singe_b, BOW[1])
            P.put(singe_a & (d_in >= 1.0), SINGE[2])
            P.put(singe_a & (d_in < 1.0), SINGE[0])
            front = singe_b & ndi.binary_dilation(singe_a) & (d_in >= 1.0)       # still glowing where it burnt
            P.put(front, FIRE[2])
            P.put(front & ((np.floor(P.X * 0.8 + P.Y * 1.3).astype(int) % 4) == 0), FIRE[3])
            for off in (-0.42, 0.32):                                               # crease lines
                a = math.atan2(cy - ky, cx - kx) + off
                for i in np.arange(3.0, rx * 0.75, 0.5):
                    X, Y = P.to_px(kx + math.cos(a) * i, ky + math.sin(a) * i + 0.06 * i * i * off)
                    if 0 <= X < P.w and 0 <= Y < P.h and m[Y, X] and not singe_a[Y, X] and not hol[Y, X]:
                        P.pxi(X, Y, BOW[2] if i > rx * 0.5 else BOW[1])
            if self.big:                                                             # the velvet's soft pile
                for _ in range(int(70 * s)):
                    x, y = cx + rng.uniform(-rx, rx) * 0.85, cy + rng.uniform(-ry, ry) * 0.75
                    X, Y = P.to_px(x, y)
                    if 0 <= X < P.w - 2 and 0 <= Y < P.h - 2 and m[Y, X] and not singe_a[Y, X] and not hol[Y, X]:
                        cc = tuple(int(q) for q in P.a[Y, X, :3])
                        if cc not in pixel.LOOKUP or pixel.LOOKUP[cc][0] != 'red':
                            continue
                        col = np.array(pixel.step(cc, 1 if rng.random() < 0.5 else -1), np.uint8)
                        P.pxi(X, Y, col)
                        if rng.random() < 0.5:
                            P.pxi(X + rng.choice((0, 1)), Y + 1, col)
        # the band that holds it: red straps down both sides of her head, in front of the ears
        for sgn, (ex_, ey_) in ((-1, (-15.6, -41.2)), (1, (16.6, -40.0))):
            for i in range(int(18 * s) + 1):
                t = i / (18 * s)
                x0, y0 = kx + sgn * 5.5, ky + 2.0
                x = x0 + (ex_ - x0) * t
                y = y0 + (ey_ - y0) * t ** 0.85
                for j in np.arange(-1.6, 1.61, 0.5 / s):
                    e = j / 1.6
                    c = BOW[3] if e < -0.4 else (BOW[2] if e < 0.45 else BOW[1])
                    if sgn < 0 and e < -0.4:
                        c = BOW[4]
                    if t > 0.86:
                        c = SINGE[2] if (int(j * 2) + i) % 3 else SINGE[0]
                        if t < 0.9:
                            c = FIRE[2] if abs(e) < 0.6 else SINGE[0]
                    X, Y = P.to_px(x + j * 0.8, y - j * 0.45 * sgn)
                    P.pxi(X, Y, c)
        # the knot, gathered in folds
        m = P.ell(kx, ky, 4.0, 4.3)
        z = np.full(P.X.shape, 2)
        z[P.ell(kx - 1.1, ky - 1.4, 2.2, 1.8)] = 4
        z[P.ell(kx - 1.3, ky - 1.8, 1.0, 0.8)] = 5
        z[P.ell(kx + 1.6, ky + 1.9, 2.2, 1.9)] = 1
        paint_tones(P, m, z, BOW)
        for i in np.arange(-2.6, 2.7, 0.5):
            X, Y = P.to_px(kx + 0.9 + i * 0.15, ky + i)
            if m[Y, X]:
                P.pxi(X, Y, BOW[1])
        # scorched hole in the right loop (see-through) and a scorch mark on the left
        hx, hy = kx + 14.6, ky - 6.0                       # burnt through at the loop's upper edge
        hole = P.ell(hx, hy, 1.5, 0.9, -0.5) | P.ell(hx + 1.2, hy - 0.9, 1.1, 0.8)
        solid = P.a[..., 3] > 0
        P.put(P.ell(hx - 0.6, hy + 0.7, 3.2, 2.2, -0.5) & ~P.ell(hx, hy, 2.2, 1.5, -0.5) & solid, SINGE[2])
        P.put(P.ell(hx, hy, 2.2, 1.5, -0.5) & ~hole & solid, SINGE[0])
        P.put(ndi.binary_dilation(hole) & ~hole & solid & (P.Y > hy - 0.4), FIRE[2])
        P.a[hole] = 0
        mk = P.ell(kx - 12.8, ky + 1.6, 1.7, 1.2) & solid
        P.put(mk, SINGE[2])
        P.put(P.ell(kx - 12.9, ky + 1.7, 0.8, 0.6) & solid, SINGE[1])
        return P, dict(loops=loops, hole=(hx, hy))

    def _strap(self, cheeks=0):
        """The thin clear elastic: from under the bow down both cheeks to under the chin, drawn as
        a one-step-darker line over whatever is beneath, with a few glints."""
        P = self.P()
        base = Frame(self.w, self.h)
        base.over(self.halo(0)[0])
        base.over(self.L_face[cheeks])
        c = 0.9 * cheeks
        for sgn in (-1, 1):
            pts = [(sgn * 15.8 + 0.5, -40.6), (sgn * (17.6 + c), -34.0), (sgn * (19.4 + 1.4 * c), -28.0),
                   (sgn * (16.6 + c), -22.0), (sgn * 10.0, -19.2), (sgn * 3.0, -18.6)]
            pen = Pen(Frame(self.w, self.h), self.anchor, self.s)
            cells = pen.line(pts, GLINT, w=1.0 if not self.big else 1.0)
            for i, (X, Y) in enumerate(cells):
                if not (0 <= X < self.w and 0 <= Y < self.h) or base.a[Y, X, 3] == 0:
                    continue
                under = tuple(int(v) for v in base.a[Y, X, :3])
                col = np.array(pixel.step(under, -1), np.uint8)
                if i % 7 == 3:
                    col = np.array(pixel.step(under, 1), np.uint8)
                P.pxi(X, Y, col, keep=True)
                if self.big and i % 3 == 0:
                    P.pxi(X + sgn, Y, np.array(pixel.step(under, 1), np.uint8), keep=True)
        return P

    def _ridge(self):
        """Where flames rise from: the top of the halo, column by column."""
        P, tips, m = self.halo(0)
        self.ridge = {}
        for X in range(self.w):
            ys = np.nonzero(m[:, X])[0]
            if len(ys):
                self.ridge[X] = int(ys[0])

    def _body(self):
        """A hint of her round body sunk in the coals: the charcoal quill-coat of her shoulders either
        side of her face, short spines along the top with ember tips, lit from the coals below."""
        P = self.P()
        cx, cy, rx, ry = 0.0, -5.0, 36.0, 17.0
        m = superell(P, cx, cy, rx, ry, 2.0, 2.0) & (P.Y < 2.5)
        u, v = P.ell_uv(cx, cy, rx, ry)
        lit = -(0.55 * u + 0.8 * v)
        st = fur_strokes(P, u / (np.hypot(u, v) + 1e-6), v / (np.hypot(u, v) + 1e-6), 2.2, seed=13)
        z = np.full(P.X.shape, 1)
        z = feather(z, m & (lit > 0.12), 2, st, 0.5)
        z = feather(z, m & (lit > 0.5), 3, st, 0.5)
        paint_tones(P, m, z, QUILL)
        # her chest under her chin: soft ash-grey fur, in the shadow of her face
        ch = m & P.ell(0.0, -6.0, 15.0, 9.0)
        self.m_chest = ch
        zc = np.full(P.X.shape, 2)
        zc = feather(zc, P.ell(-5.0, -9.0, 6.0, 3.0), 3, st, 0.5)
        zc = feather(zc, P.ell(9.0, -4.0, 5.0, 5.0), 1, st, 0.5)
        paint_tones(P, ch, zc, FUR)
        # lit from below: the coat just above the coals takes their glow
        top = np.array([[self.mound_top(x) for x in P.X[0]]])
        d = top - P.Y
        glow = m & (d < 2.6)
        P.put(glow & (d >= 1.3), FIRE[0])
        P.put(glow & (d < 1.3), FIRE[1])
        # short spines along the top of the shoulders, pointing up and out, their tips embers
        rng = random.Random(23)
        ed = edge_up(m) & (np.abs(P.X) > 19)
        ys, xs = np.nonzero(ed)
        for X, Y in sorted(zip(xs, ys)):
            if X % 2:
                continue
            x, y = P.X[Y, X], P.Y[Y, X]
            a = math.atan2(y - 8.0, x) + rng.uniform(-0.25, 0.25)
            warm = self.mound_top(x) - y < 7.0
            cols = (QUILL[2], QUILL[0], (FIRE[2] if rng.random() < 0.5 else FIRE[1]) if warm else
                    (ASH[3] if x < 0 else ASH[2]), QUILL[1])
            quill(P, X + 0.5 - math.cos(a), Y + 0.5 - math.sin(a), a, rng.uniform(3.0, 4.6), 1, cols, self.s)
        QX, QY = self.anchor[0], self.anchor[1] - 2
        self._cracks['body'] = self._crack_paths(m, QX, QY, seed=29, n=4, r=(28.0, 36.0), ang=(1.2, 1.45))
        return P

    def body(self, q):
        """The shoulders for this pose: cracks pulsing, molten amber when she is hot."""
        out = Painter.__new__(Painter)
        out.a, out.keep = self.L_body.a.copy(), self.L_body.keep
        lava_cracks(out.a, self._cracks['body'], q['t'])
        if q['flush'] > 0.05:
            amber(out.a, q['flush'], ~self.m_chest)
        if q['flush'] > 0.2:
            recolor(out.a, self.m_chest & (out.a[..., 3] > 0), flush_cmap(q['flush']))
        return out

    # ---------------------------------------------------------- the face rig
    def eyes(self, pen, q):
        s = self.s
        kind = q['eyes']
        lx, ly = q['look']
        for side in (-1, 1):
            ex, ey = side * self.g['eye'] + lx, self.g['eye_y'] + ly
            if kind in ('open', 'wide', 'squint', 'fierce'):
                rx, ry = (2.5, 2.7) if kind != 'wide' else (2.8, 3.1)
                lid = q['lid'] if kind != 'fierce' else max(q['lid'], 0.36)
                lid_v = -1.0 + 2.0 * lid
                low_v = 0.25 if kind == 'squint' else (0.62 if kind == 'fierce' else 9)
                if kind == 'fierce':                        # a determined squint, slanting down to the nose
                    lid_v = lid_v + 0.0
                cells = pen.ell(ex, ey, rx, ry, None)
                for (X, Y, u, v) in cells:
                    lv = lid_v + (0.55 * (u * side * -1) if kind == 'fierce' else 0.0)
                    if v < lv:
                        c = FUR[3] if v > lv - 0.45 else FUR[4]
                    elif v > low_v:
                        c = FUR[4] if v > low_v + 0.3 else FUR[3]
                    else:
                        c = CHAR[0]
                        if v > 0.45 and u > -0.2:
                            c = CHAR[1]
                    pen.F.pxi(X, Y, c)
                # lash line along the lid
                if lid > 0.08:
                    for (X, Y, u, v) in cells:
                        lv = lid_v + (0.55 * (u * side * -1) if kind == 'fierce' else 0.0)
                        if lv <= v < lv + (0.42 if not self.big else 0.2) and v <= low_v:
                            pen.F.pxi(X, Y, CHAR[1])
                # firelight reflected along the bottom of the bead
                if kind != 'squint':
                    if self.big:
                        for (X, Y, u, v) in cells:
                            if 0.62 < v and -0.55 < u < 0.7 and u * u + v * v > 0.62:
                                pen.F.pxi(X, Y, LAMP[2] if u < 0.2 else FIRE[2])
                    else:
                        pen.px(ex + 0.6, ey + 2.0, LAMP[2])
                # catchlights
                if lid < 0.6:
                    gx, gy = ex - 0.95 + lx * 0.3, ey - 1.0 + max(0.0, lid_v + 0.5) * ry
                    if self.big:
                        pen.ell(gx, gy, 0.85, 0.95, GLINT)
                        pen.ell(ex + 1.1, ey + 0.7, 0.42, 0.42, ASH[6])
                        pen.px(gx + 0.9, gy - 0.4, ASH[7])
                    else:
                        pen.px(gx, gy, GLINT)
                        if kind == 'wide' or lid < 0.2:
                            pen.px(gx, gy - 1, GLINT) if kind == 'wide' else pen.px(gx + 1, gy, ASH[6])
            elif kind == 'happy':                     # ^ ^ smiling closed eyes
                w = 1.0 if not self.big else 1.6
                pen.line([(ex - 2.5, ey + 0.9), (ex - 1.3, ey - 0.6), (ex, ey - 1.1), (ex + 1.3, ey - 0.6),
                          (ex + 2.5, ey + 0.9)], CHAR[0], w)
            elif kind == 'closed':                    # relaxed, asleep or mid-blink
                w = 1.0 if not self.big else 1.5
                pen.line([(ex - 2.5, ey + 0.2), (ex - 1.2, ey + 1.0), (ex + 1.2, ey + 1.0), (ex + 2.5, ey + 0.2)],
                         CHAR[1], w)
                if self.big:
                    for k in (-1.6, 0.0, 1.6):        # lashes
                        pen.line([(ex + k, ey + 1.1), (ex + k * 1.15, ey + 2.0)], CHAR[1], 1.0)
            elif kind == 'squeeze':                   # > <
                w = 1.0 if not self.big else 1.6
                pen.line([(ex - 2.0 * side, ey - 1.8), (ex + 1.8 * side, ey), (ex - 2.0 * side, ey + 1.8)],
                         CHAR[0], w)

    def brows(self, pen, q):
        b = q['brow']
        if not b:
            return
        s = self.s
        for side in (-1, 1):
            ex, ey = side * self.g['eye'], self.g['eye_y']
            o, i = side, -side                         # outer / inner direction
            if b == 'up':
                pts = [(ex + o * 2.4, ey - 4.2), (ex, ey - 5.4), (ex + i * 2.2, ey - 4.6)]
            elif b == 'worried':
                pts = [(ex + o * 2.5, ey - 3.7), (ex, ey - 4.4), (ex + i * 2.2, ey - 5.6)]
            elif b == 'grumpy':
                pts = [(ex + o * 2.5, ey - 5.2), (ex, ey - 4.6), (ex + i * 2.2, ey - 3.5)]
            elif b == 'fierce':
                pts = [(ex + o * 2.6, ey - 5.0), (ex, ey - 4.2), (ex + i * 2.3, ey - 3.0)]
            else:                                      # proud / relaxed
                pts = [(ex + o * 2.5, ey - 4.3), (ex, ey - 5.0), (ex + i * 2.2, ey - 4.7)]
            w = 1.0 if not self.big else 1.4
            pen.line([(x, y - 0.9) for x, y in pts], FUR[5], w)       # a lit tuft over a darker line
            pen.line(pts, FUR[2] if side < 0 else FUR[1], w)

    def nose_mouth(self, pen, q):
        s = self.s
        nx, ny = self.g['nose']
        ny -= 0.9 * q['sniff']
        # nose: wet black, ridge catching light, two nostrils, a bright shine
        cells = pen.ell(nx, ny, 3.3, 2.4, None)
        for (X, Y, u, v) in cells:
            c = CHAR[0]
            if v < -0.35 and u < 0.4:
                c = CHAR[1]
            if v < -0.55 and u < -0.1:
                c = CHAR[2]
            pen.F.pxi(X, Y, c)
        if self.big:
            for sgn in (-1, 1):
                pen.ell(nx + sgn * 1.35, ny + 0.75, 0.62, 0.45, CHAR[0], ang=sgn * 0.5)
                pen.ell(nx + sgn * 1.15, ny + 0.45, 0.5, 0.3, CHAR[1], ang=sgn * 0.5)
            pen.ell(nx - 1.2, ny - 1.15, 0.95, 0.5, GLINT, ang=-0.25)
            pen.px(nx + 0.6, ny - 1.5, ASH[6])
            pen.ell(nx + 1.4, ny + 1.4, 0.7, 0.3, LAMP[1])                   # ember light under the nose
        else:
            pen.px(nx - 1.4, ny - 1.4, GLINT)
            pen.px(nx - 0.4, ny - 1.4, ASH[7])
        if self.big:                                     # fine whiskers from the snout
            for sgn in (-1, 1):
                for k, (dy, ln) in enumerate(((-1.4, 9.0), (0.0, 10.5), (1.3, 8.5))):
                    x0, y0 = nx + sgn * 4.2, ny + 0.4 + dy * 0.6
                    pts = [(x0 + sgn * ln * t, y0 + dy * t * 1.6 + 1.2 * t * t) for t in np.linspace(0, 1, 6)]
                    pen.line(pts, FUR[2] if sgn < 0 else FUR[1], 1.0)
        my = self.g['mouth_y']
        m = q['mouth']
        line_c = SKIN[0]
        w = 1.0 if not self.big else 1.3
        o = q['talk']
        philtrum = [(0, ny + 2.2), (0, my + 0.2)]

        def corners(lift=0.0, wide=1.0):
            for sgn in (-1, 1):
                pen.line([(0, my + 0.2), (sgn * 1.3 * wide, my + 1.0), (sgn * 2.7 * wide, my + 0.95 - lift * 0.3),
                          (sgn * 3.6 * wide, my + 0.2 - lift)], line_c, w)

        if m == 'smile' or (m == 'talk' and o < 0.2):
            pen.line(philtrum, line_c, w)
            corners(0.2)
        elif m == 'talk':
            pen.line(philtrum, line_c, w)
            rx, ry = 1.5 + 1.0 * o, 0.7 + 1.4 * o
            cy = my + 1.0 + ry * 0.75
            for (X, Y, u, v) in pen.ell(0, cy, rx, ry, None):
                pen.F.pxi(X, Y, FIRE[1] if v > 0.35 and abs(u) < 0.7 else CHAR[1])
            corners(0.25, 0.9 + 0.2 * o)
        elif m in ('grin', 'bite'):
            pen.line(philtrum, line_c, w)
            depth = 2.8 if m == 'grin' else 2.0
            half = 3.4 if m == 'grin' else 2.2
            for (X, Y, u, v) in pen.ell(0, my + 0.6, half, depth, None):
                if v > -0.15:
                    pen.F.pxi(X, Y, FIRE[1] if v > 0.55 and abs(u) < 0.6 else CHAR[1])
            pen.line([(-half - 0.2, my + 0.2), (half + 0.2, my + 0.2)], line_c, w)
            for sgn in (-1, 1):
                pen.line([(sgn * (half - 0.1), my + 0.3), (sgn * (half + 0.6), my - 0.6)], line_c, w)
        elif m == 'o':
            pen.line(philtrum, line_c, w)
            for (X, Y, u, v) in pen.ell(0, my + 2.0, 1.35, 1.6, None):
                pen.F.pxi(X, Y, CHAR[1] if u * u + v * v < 0.55 or not self.big else SKIN[1])
        elif m == 'pout':
            pen.line([(0, ny + 2.2), (0, my + 0.6)], line_c, w)
            pen.ell(0, my + 1.4, 1.6, 0.95, SKIN[2])
            pen.line([(-1.5, my + 1.3), (-0.5, my + 0.9), (0.5, my + 1.3), (1.5, my + 0.9)], line_c, w)
            for sgn in (-1, 1):
                pen.line([(sgn * 1.8, my + 1.4), (sgn * 3.0, my + 2.2)], SKIN[1], 1.0)
        elif m == 'frown':
            pen.line(philtrum, line_c, w)
            pen.line([(-3.2, my + 2.1), (-1.8, my + 1.2), (-0.6, my + 1.6), (0.6, my + 1.2), (1.8, my + 1.6),
                      (3.2, my + 2.2)], line_c, w)
        elif m == 'yawn':
            pen.line(philtrum, line_c, w)
            for (X, Y, u, v) in pen.ell(0, my + 2.6 * o + 0.6, 2.2 * (0.6 + 0.4 * o), 0.8 + 2.4 * o, None):
                pen.F.pxi(X, Y, FIRE[1] if v > 0.45 and abs(u) < 0.6 else (SKIN[1] if u * u + v * v > 0.7 else CHAR[1]))
        elif m == 'chew':
            sh = 0.6 if o > 0.5 else -0.6
            pen.line([(0, ny + 2.2), (sh * 0.4, my + 0.4)], line_c, w)
            pen.line([(-3.0 + sh, my + 0.7), (-1.4 + sh, my + 1.2), (0 + sh, my + 0.8), (1.4 + sh, my + 1.2),
                      (3.0 + sh, my + 0.6)], line_c, w)
        elif m == 'smug':
            pen.line(philtrum, line_c, w)
            pen.line([(0, my + 0.2), (-1.3, my + 1.0), (-2.7, my + 1.0), (-3.4, my + 0.5)], line_c, w)
            pen.line([(0, my + 0.2), (1.4, my + 0.9), (2.8, my + 0.4), (3.8, my - 0.8)], line_c, w)
        elif m == 'shout':
            pen.line([(0, ny + 2.2), (0, my + 0.4)], line_c, w)
            for (X, Y, u, v) in pen.ell(0, my + 2.2, 2.9, 1.9, None):
                if v > -0.75:
                    pen.F.pxi(X, Y, FIRE[1] if v > 0.4 and abs(u) < 0.55 else CHAR[1])
            pen.line([(-3.2, my + 1.4), (-1.5, my + 0.6), (1.5, my + 0.6), (3.2, my + 1.4)], line_c, w)
            if self.big:
                for sgn in (-1, 1):
                    pen.ell(sgn * 1.0, my + 1.0, 0.5, 0.45, FUR[5])          # two tiny teeth
        elif m == 'spit':
            pen.line([(0, ny + 2.2), (0.3, my + 0.4)], line_c, w)
            for (X, Y, u, v) in pen.ell(0.6, my + 1.7, 1.7, 1.5, None):
                pen.F.pxi(X, Y, CHAR[1] if u * u + v * v < 0.6 else SKIN[1])
        elif m == 'lick':
            pen.line(philtrum, line_c, w)
            corners(0.25)
            tx = q['tongue']
            pen.ell(tx, my + 1.6, 1.3, 1.05, FIRE[2])
            pen.ell(tx - 0.3, my + 1.3, 0.6, 0.45, FIRE[3])

    def bow_tails(self, pen, q):
        """Two frayed, singed tails hanging from under the knot over the crown, swaying."""
        kx, ky = self.g['knot']
        sw = q['bow']
        bu = q.get('bow_up', 0.0)
        s = self.s
        for sgn, ph in ((-1, 0.0), (1, 1.7)):
            ex, ey = kx + sgn * 3.6, ky + 8.6
            n = int(16 * s) + 4
            for i in range(n + 1):
                t = i / n
                x = kx + sgn * 1.2 + (ex - kx - sgn * 1.2) * t ** 0.7 + sw * t * t * 1.0 * math.cos(ph)
                y = ky + 2.0 + (ey - ky - 2.0) * t ** 1.05 + sw * t * t * 0.3 * math.sin(ph) - bu * t * t * 2.0
                x += bu * t * t * 0.8 * sgn                                     # lifting, the tails spread
                wd = 1.5 + 0.5 * t
                for j in np.arange(-wd, wd + 0.01, 0.5 / s):
                    xx, yy = x + j * 0.75 * sgn, y - j * 0.6
                    e = j / wd
                    if sgn < 0:
                        c = BOW[4] if e < -0.45 else (BOW[3] if e < 0.4 else BOW[2])
                    else:
                        c = BOW[3] if e < -0.45 else (BOW[2] if e < 0.4 else BOW[1])
                    if 0.35 < t < 0.45 and abs(e) < 0.5:
                        c = BOW[1] if sgn > 0 else BOW[2]                      # a twist in the ribbon
                    if t > 0.84:
                        c = SINGE[2] if t < 0.92 else SINGE[0]
                        if t < 0.88 and abs(e) < 0.7:
                            c = FIRE[2]
                        if t > 0.9 and int((j + 3) * 2) % 2:
                            continue                                            # frayed
                    pen.px(xx, yy, c, keep=False)

    def stick(self, pen, q):
        """A little stick of firewood held upright in her paws, its bitten top glowing."""
        st = q['stick']
        if not st:
            return
        s = self.s
        x0, y0 = st['x'], st['y']                    # bottom end
        ln, ang = st['len'], st.get('ang', 0.0)       # ang: 0 = upright, + leans right
        if ln <= 0.3:
            return
        ca, sa = math.sin(ang), -math.cos(ang)
        x1, y1 = x0 + ca * ln, y0 + sa * ln
        r = 1.6
        n = int(ln * s * 2) + 2
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for j in np.arange(-r, r + 0.01, 0.5 / s):
                xx, yy = x - sa * j, y + ca * j
                e = j / r
                c = WOOD[3] if e < -0.35 else (WOOD[2] if e < 0.4 else WOOD[1])
                if int(t * ln * 1.3 + (j > 0)) % 4 == 0 and abs(e) < 0.6:
                    c = WOOD[1] if e > -0.35 else WOOD[2]          # bark streaks
                pen.px(xx, yy, c)
        # the cut bottom end: pale rings
        pen.ell(x0, y0, r * 0.95, 0.75, WOOD[4], ang=ang)
        pen.px(x0, y0, WOOD[2])
        # the bitten top: ragged, glowing ember-orange
        g = st.get('glow', 0.0)
        tx, ty = x1, y1
        pen.ell(tx, ty, r * 1.02, 1.0, FIRE[2] if g > 0.3 else WOOD[1], ang=ang)
        if g > 0.3:
            pen.ell(tx, ty - 0.1, r * 0.65, 0.6, FIRE[4] if g > 0.65 else FIRE[3], ang=ang)
            if g > 0.75:
                pen.px(tx - 0.3, ty - 0.3, FIRE[5])
            pen.px(tx - r * 0.9, ty + 1.2, LAMP[2])
            pen.px(tx + r * 0.9, ty + 1.0, FIRE[2])
        for k in (-1, 1):                                          # bite notches
            pen.px(tx + k * r * 0.95, ty - 0.6, None if False else (WOOD[0]))

    # ---------------------------------------------------------- fire
    def flames(self, q, front=False):
        """Flames rising from her back: tongues behind the halo that hook and curl like little fire
        spirits (dark red rim, orange, yellow, white-yellow core); front=True draws the small
        licks that dance on the quill tips of the rim instead."""
        s = self.s
        fl, t = q['flame'], q['t']
        I = np.zeros((self.h, self.w))
        ph = 2 * math.pi * t
        b = int(q['breath'])
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        QX, QY = self.anchor[0] + s * self.g['Q'][0], self.anchor[1] + s * self.g['Q'][1]
        _, _, m = self.halo(q['puff'])
        if front:
            T = [(a, 5.5 + 2.5 * ((k * 7) % 3), 1.6, k * 1.37, 1 + k % 2) for k, a in
                 enumerate((-62, -44, -27, -9, 9, 27, 44, 62))]
            rad_k = 1.0
        else:
            T = [(-84, 40, 5.0, 0.4, 1), (-66, 40, 5.6, 2.2, 2), (-46, 36, 6.2, 4.1, 1), (-24, 30, 6.6, 1.0, 2),
                 (-4, 27, 6.8, 3.0, 1), (16, 29, 6.6, 5.2, 2), (36, 34, 6.2, 0.9, 1), (57, 40, 5.6, 2.8, 2),
                 (77, 40, 5.0, 4.6, 1)]
            rad_k = 0.72
        for (deg, h0, w0, p, k) in T:
            a = math.radians(deg)
            er = self._edge_r(m, QX, QY, a)
            Xb = QX + er * rad_k * math.sin(a)
            Yb = QY - er * rad_k * math.cos(a) - b
            if front:
                Yb += 1.0
            hgt = h0 * s * fl * (0.8 + 0.2 * math.sin(k * ph + p)) * (1 + q.get('fl_stretch', 0.0))
            lean = math.sin(a) * (0.32 if not front else 0.5) + q.get('fl_lean', 0.0)
            if self.env is not None and not front:
                xt = int(min(self.w - 1, max(0, Xb + lean * hgt)))
                hgt = min(hgt, Yb - self.env[xt] - 2)
            if hgt < 2:
                continue
            tt = (Yb - (yy + 0.5)) / hgt
            ok = (tt > -0.3) & (tt < 1.0)
            ttc = np.clip(tt, 0, 1)
            curl = (2.6 if not front else 1.0) * s * ttc ** 1.6 * np.sin(2 * math.pi * 0.85 * ttc - k * ph + p)
            xc = Xb + lean * hgt * ttc + curl
            wdt = w0 * s * (0.55 + 0.45 * fl) * (1 - ttc) ** 0.8 * np.clip((tt + 0.35) / 0.45, 0, 1)
            d = np.abs(xx + 0.5 - xc) / np.maximum(wdt, 0.3)
            val = np.where(ok & (d < 1), (1 - d ** 1.7) * (1.0 - 0.45 * ttc) + 0.12 * (1 - ttc), 0)
            I = np.maximum(I, val)
            if not front:                         # a wisp curling off the tip
                for j in range(2):
                    aa = (t * k + p / 6.28 + j * 0.5) % 1.0
                    wy = Yb - hgt * (0.9 + 0.45 * aa)
                    wx = Xb + lean * hgt * 1.1 + 2.5 * s * math.sin(2 * math.pi * aa + p)
                    if self.env is not None and wy < self.env[int(min(self.w - 1, max(0, wx)))] + 1:
                        continue
                    r = (1.9 - 1.5 * aa) * s * fl
                    if r < 0.5:
                        continue
                    dd = np.hypot((xx + 0.5 - wx) / r, (yy + 0.5 - wy) / (r * 1.6))
                    I = np.maximum(I, np.where(dd < 1, (1 - dd) * 0.7 * (1 - aa), 0))
        I = smooth(I, 0.5 * s)
        if self.env is not None:
            I[yy < np.array([self.env[x] for x in range(self.w)])[None, :] + 1] = 0
        idx = tones(I, [0.07, 0.22, 0.4, 0.6, 0.8])
        P = Painter(self.w, self.h, self.anchor[0], self.anchor[1], s)
        for i, c in enumerate((None, FIRE[1], FIRE[2], FIRE[3], FIRE[4], FIRE[5])):
            if c is not None:
                P.put(idx == i, c)
        return P

    def ember_halo(self, q):
        """The halo for this pose: its rim tips glow like coals (a few at rest, all of them as she
        ignites), the back rising a pixel on the in-breath."""
        L, tips, m = self.halo(q['puff'])
        out = Painter.__new__(Painter)
        out.a, out.keep = L.a.copy(), L.keep
        lava_cracks(out.a, self.cracks(q['puff']), q['t'])
        if q['flush'] > 0.05:
            amber(out.a, q['flush'])
        rng = random.Random(77 + q['puff'])
        for (X, Y, deg, rho) in tips:
            ph = rng.random()
            sel = rng.random()
            up = max(0.0, math.cos(math.radians(deg)))           # top of the halo first
            e = 0.0
            if q['embers'] > 0 and up > 0.55 and sel < q['embers'] * 0.45:
                e = 0.3 + 0.45 * max(0.0, math.sin(2 * math.pi * (q['t'] + ph))) * min(1.0, q['embers'] * 3)
            if q['glow'] > 0:
                g = np.clip(q['glow'] * 1.7 - (1 - up) * 2.1, 0, 1) * (1.0 if sel < 0.7 else 0.0)
                e = max(e, g * (0.7 + 0.3 * math.sin(2 * math.pi * (2 * q['t'] + ph))))
            if e < 0.3:
                continue
            c = LAMP[2] if e < 0.45 else (FIRE[3] if e < 0.65 else (FIRE[4] if e < 0.85 else FIRE[5]))
            out.a[Y, X, :3] = c
        b = int(q['breath'])
        if b:
            out = lift_rows(out, self.anchor[1] + int(round(-29 * self.s)), b)
        return out

    # ---------------------------------------------------------- the frame
    def frame(self, q):
        if q['curl']:
            return self.curl_frame(q)
        F = Frame(self.w, self.h)
        s = self.s
        bx, by = int(q['dx']), int(q['dy'])
        hx, hy = bx + int(q['head_dx']), by + int(q['head_dy']) + int(round(self.HDY * s))
        fl = q['flush']
        cmap = flush_cmap(fl) if fl > 0.2 else None
        if q['flame'] > 0:
            F.over(self.flames(q), bx, by)
        F.over(self.body(q), bx, by)
        F.over(self.ember_halo(q), bx, by)
        if q['flame'] > 0.25:
            F.over(self.flames(dict(q, flame=q['flame'] * 0.9), front=True), bx, by)
        for side, a in ((-1, q['ear_l']), (1, q['ear_r'])):
            F.over(self.ear(side, a, q['ear_drop']), hx, hy)
        pb = Pen(F, self.anchor, s, bx, by)
        cheeks = max(q['cheeks'], 2 if fl > 0.6 else (1 if fl > 0.2 else 0))   # in a huff: cheeks puff up
        q = dict(q, cheeks=cheeks)
        F.over(self.L_face[cheeks], hx, hy)
        F.over(self.L_strap[cheeks], hx, hy)
        pen = Pen(F, self.anchor, s, hx, hy)
        self.eyes(pen, q)
        self.brows(pen, q)
        self.nose_mouth(pen, q)
        self.bow_tails(pen, q)
        F.over(self.L_bow, hx, hy)
        if cmap:
            self._flush_head(F, q, hx, hy, cmap)
        if abs(q['sx'] - 1) > 1e-3 or abs(q['sy'] - 1) > 1e-3:
            self.squash(F, q['sx'], q['sy'])
        self.wrists(F, q, bx, by)
        self.stick(pb, q)
        F.over(self.coal_rim(q['t']))
        self.paws(F, q, bx, by)
        if q['sweat'] >= 0:
            self.sweat(pen, q)
        if q['bug']:
            b = q['bug']
            self.bug(Pen(F, self.anchor, s), dict(b, y=self.mound_top(b['x']) + 0.6 - b.get('lift', 0.0)))
        if q['jet'] > 0:
            F.over(self.jet(q, hx, hy))
        a = finish(F.a, F.keep)
        self.post(a, q, bx, by, hx, hy)
        return a

    SEAT = 2.0          # the squash pivots on her seat in the heap (local y), hidden under the coals

    def squash(self, F, sx, sy):
        """Squash and stretch her (everything drawn so far: flames, body, quills, face, bow) about her
        seat, nearest-neighbour so the pixels stay whole; what a stretch pushes above the furnace's
        arch is cut off like the flames."""
        h, w = F.keep.shape
        px, py = self.anchor[0], self.anchor[1] + self.SEAT * self.s
        yy, xx = np.mgrid[0:h, 0:w]
        X = np.floor(px + (xx + 0.5 - px) / sx).astype(int)
        Y = np.floor(py + (yy + 0.5 - py) / sy).astype(int)
        ok = (X >= 0) & (X < w) & (Y >= 0) & (Y < h)
        a = np.zeros_like(F.a)
        k = np.zeros_like(F.keep)
        a[ok] = F.a[Y[ok], X[ok]]
        k[ok] = F.keep[Y[ok], X[ok]]
        if self.env is not None:
            a[yy <= np.array(self.env)[None, :]] = 0
        F.a, F.keep = a, k

    def _flush_head(self, F, q, hx, hy, cmap):
        """Her face and ears flush: fur tones swapped one for one into a dull red, then a red-hot
        ramp (so the clusters and every feature stay where they were); the snout's skin follows a
        step lighter."""
        head = np.zeros((self.h, self.w), bool)
        layers = [self.L_face[q['cheeks']]] + [self.ear(side, a, q['ear_drop'])
                                               for side, a in ((-1, q['ear_l']), (1, q['ear_r']))]
        for L in layers:
            m = L.a[..., 3] > 0
            sh = np.zeros_like(m)
            sh[max(0, hy):self.h + min(0, hy), max(0, hx):self.w + min(0, hx)] = \
                m[max(0, -hy):self.h - max(0, hy), max(0, -hx):self.w - max(0, hx)]
            head |= sh
        recolor(F.a, head & (F.a[..., 3] > 0), cmap)

    def sweat(self, pen, q):
        k = q['sweat']
        x, y = 16.4, -41.0 + 3.0 * k
        sky = ramp('sky')
        pen.ell(x, y, 1.3, 1.6, sky[3])
        pen.ell(x, y - 1.4, 0.6, 0.9, sky[3])
        pen.px(x - 0.5, y - 0.3, sky[4])

    def bug(self, pen, b):
        """A little Ashwood mistberry beetle: a round blue-violet shell with a sheen, a black head
        with a bright eye, feelers and six tiny legs. Charred: sooty black, feelers frizzled, eyes
        wide."""
        x, y, d = b['x'], b['y'], b['dir']
        st = b.get('state', 'walk')
        k = 1.25

        class _P:                                        # the beetle's own little frame, 1.25x
            def __init__(s2, pen):
                s2.pen, s2.F = pen, pen.F

            def ell(s2, cx, cy, rx, ry, col, ang=0.0, keep=True):
                return s2.pen.ell(x + (cx - x) * k, y + (cy - y) * k, rx * k, ry * k, col, ang, keep)

            def line(s2, pts, col, w=1.0, keep=True):
                return s2.pen.line([(x + (a - x) * k, y + (b2 - y) * k) for a, b2 in pts], col, w, keep)

            def px(s2, px_, py_, col, keep=True):
                return s2.pen.px(x + (px_ - x) * k, y + (py_ - y) * k, col, keep)
        pen = _P(pen)
        step = b.get('step', 0)
        MB = ramp('mistberry')
        burnt = st in ('char', 'flee')
        shell = [CHAR[0], CHAR[1], CHAR[2], ASH[3]] if burnt else [MB[1], MB[2], MB[3], MB[5]]
        # legs (behind the shell)
        for i, lx in enumerate((-2.0, 0.0, 2.0)):
            sw = (1 if (step + i) % 2 else -1) * (0.9 if st == 'flee' else 0.6)
            if st in ('look', 'char'):
                sw = 0
            pen.line([(x + lx, y - 1.6), (x + lx + sw, y - 0.2)], CHAR[1] if not burnt else CHAR[0], 1.0)
        cells = pen.ell(x, y - 2.4, 3.3, 2.2, None)
        for (X, Y, u, v) in cells:
            c = shell[2]
            if v > 0.35:
                c = shell[1]
            if u * d < -0.55 and v > -0.2:
                c = shell[1]
            pen.F.pxi(X, Y, c)
        pen.px(x - 1.0 * d, y - 3.6, shell[3])                          # the sheen
        pen.px(x - 0.2 * d, y - 3.7, shell[3] if not burnt else CHAR[2])
        if not burnt:
            pen.line([(x - 0.2 * d, y - 4.4), (x - 0.2 * d, y - 1.0)], MB[0], 1.0)   # the split of the shell
        else:
            pen.px(x + 1.2 * d, y - 2.0, FIRE[2])                       # an ember still glowing in the soot
        hxx, hyy = x + d * 3.6, y - 2.0 + (0.6 if st == 'look' else 0.0) * -1
        pen.ell(hxx, hyy, 1.4, 1.2, CHAR[0])
        pen.px(hxx + 0.3 * d, hyy - 0.5, GLINT)
        if burnt:
            pen.px(hxx - 0.6 * d, hyy - 0.5, GLINT)
        # feelers
        if burnt:
            for k in (-1, 1):
                pen.line([(hxx + d * 0.8, hyy - 0.8), (hxx + d * 1.4, hyy - 2.2 + k * 0.3),
                          (hxx + d * 0.8, hyy - 3.2), (hxx + d * 1.8, hyy - 4.0 + k * 0.4)], CHAR[2], 1.0)
        else:
            up = 1.2 if st == 'look' else 0.0
            pen.line([(hxx + d * 0.8, hyy - 0.8), (hxx + d * 2.2, hyy - 2.2 - up), (hxx + d * 3.4, hyy - 2.4 - up)],
                     CHAR[1], 1.0)

    def jet(self, q, hx, hy):
        """A curling jet of fire spat from her mouth at (tx, ty): bright core, dark red rim."""
        s = self.s
        P = Painter(self.w, self.h, self.anchor[0], self.anchor[1], s)
        ext, st = q['jet'], q.get('jet_t', 0.0)
        tx, ty = q['jet_to']
        mx, my = 0.6 + hx / s, self.g['mouth_y'] + 1.6 + hy / s
        cx, cy = mx + (tx - mx) * 0.55 + 2.0, my - 2.0
        I = np.zeros((self.h, self.w))
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        for i in range(41):
            t = i / 40
            if t > ext:
                break
            x = (1 - t) ** 2 * mx + 2 * (1 - t) * t * cx + t * t * tx
            y = (1 - t) ** 2 * my + 2 * (1 - t) * t * cy + t * t * ty
            x += 0.8 * math.sin(t * 9 - st * 2 * math.pi)
            r = (0.9 + 3.2 * t) * (0.85 + 0.15 * math.sin(t * 13 + st * 6.28)) * min(1.0, q['jet_w'])
            X, Y = self.anchor[0] + s * x, self.anchor[1] + s * y
            d = np.hypot(xx + 0.5 - X, yy + 0.5 - Y) / max(0.6, r * s)
            I = np.maximum(I, np.where(d < 1, (1 - d ** 1.5) * (1.0 - 0.35 * t) + 0.1, 0))
        I = smooth(I, 0.5 * s)
        idx = tones(I, [0.07, 0.24, 0.42, 0.62, 0.82])
        for i, c in enumerate((None, FIRE[1], FIRE[2], FIRE[3], FIRE[4], FIRE[5])):
            if c is not None:
                P.put(idx == i, c, keep=True)
        return P

    # ---------------------------------------------------------- after the outline
    def post(self, a, q, bx, by, hx, hy):
        """Laid on after the outline: ember motes, sparks (some shaped like little stars),
        crumbs, smoke, huffs, a sparkle."""
        s = self.s
        t = q['t']
        A = self.anchor

        def put(X, Y, c):
            X, Y = int(X), int(Y)
            if 1 <= X < self.w - 1 and 1 <= Y < self.h - 1:
                if self.env is not None and Y <= self.env[X]:
                    return
                a[Y, X, :3] = c
                a[Y, X, 3] = 255

        def star(X, Y, big, c0, c1):
            put(X, Y, c0)
            if big:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    put(X + dx, Y + dy, c1)
                if s >= 1.5:
                    for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                        put(X + dx, Y + dy, c1)

        # Everything thrown off her is ballistic (physics_motion): launched with a speed, pulled by gravity
        # (or lifted by the heat), slowed by the air, cooling as it ages. Spawns repeat every loop, so a
        # particle born near the end of a loop carries on over the seam.
        sec, T, loop = q['sec'], q['period'], q['loop']
        ev_T = T if loop else None

        def L2P(x, y):
            return A[0] + s * x, A[1] + s * y

        # ember motes lifted off the coal heap by the heat: a quick start, slowing to a drift, turbulent
        if q['motes'] > 0:
            k = max(1, int(round(5 * T)))
            for j in range(k):
                rng = random.Random(500 + j)
                x0 = rng.uniform(-36, 36)
                vx, vy = rng.uniform(-7, 7), -rng.uniform(34, 46)
                life = rng.uniform(1.8, 2.6)
                show = rng.random() < 0.55 * q['motes']
                t0 = (j + rng.uniform(-0.35, 0.35)) / k * T
                if not show:
                    continue
                for _, age in PM.emitted(sec, [t0], life, T):
                    (x, y), _ = PM.drag_motion(age, (x0, self.mound_top(x0) - 1.0), (vx, vy), (0.0, -20.0), 1.25)
                    x += PM.turbulent(700 + j, age, 5.0, 1.4)
                    X, Y = L2P(x, y)
                    fa = age / life
                    tw = (int(sec * 16) + j) % 5 == 0
                    c = LAMP[4] if (tw and fa < 0.7) else (LAMP[3] if fa < 0.55 else LAMP[2])
                    if s >= 1.5:
                        star(X, Y, tw, LAMP[5] if tw else c, LAMP[3])
                    else:
                        put(X, Y, c)
        # sparks spat up off the flames: fast, slowing hard in the air, arcing over and falling as they die
        if q['sparks'] > 0 and self.ridge:
            k = max(1, int(round(11 * T)))
            for j in range(k):
                rng = random.Random(900 + j)
                x0 = rng.uniform(-30, 30)
                vx, vy = x0 * 0.7 + rng.uniform(-14, 14), -rng.uniform(46, 84)
                life = rng.uniform(0.5, 0.95)
                t0 = (j + rng.uniform(-0.4, 0.4)) / k * T
                if rng.random() >= q['sparks'] * 0.75:
                    continue
                for _, age in PM.emitted(sec, [t0], life, T):
                    (x, y), _ = PM.drag_motion(age, (x0, -65 + abs(x0) * 0.6), (vx, vy), (0.0, 70.0), 1.7)
                    x += PM.turbulent(1300 + j, age, 2.0, 3.0)
                    X, Y = L2P(x, y)
                    X, Y = X + bx, Y + by
                    fa = age / life
                    c = FIRE[5] if fa < 0.3 else (FIRE[4] if fa < 0.6 else (FIRE[3] if fa < 0.85 else FIRE[2]))
                    star(X, Y, j % 4 == 0 and fa < 0.5 and (int(sec * 20) + j) % 2 == 0, c, FIRE[3])
        # a burst of star sparks (happy, swallowing, surprise, igniting): thrown up and out, falling back
        for ti, te in enumerate(q['burst_at']):
            for _, age in PM.emitted(sec, [te], 0.8, ev_T):
                rng = random.Random(8 + ti)
                for i in range(10):
                    ang = rng.uniform(-math.pi * 0.88, -math.pi * 0.12)
                    sp = rng.uniform(80, 130)
                    life = rng.uniform(0.55, 0.8)
                    if age >= life:
                        continue
                    (x, y), _ = PM.drag_motion(age, (0.0, -57.0), (math.cos(ang) * sp * 1.15, math.sin(ang) * sp),
                                               (0.0, 240.0), 2.2)
                    X, Y = L2P(x, y)
                    X, Y = X + bx, Y + by
                    fa = age / life
                    c = FIRE[5] if fa < 0.35 else (FIRE[4] if fa < 0.7 else LAMP[3])
                    star(X, Y, fa < 0.5 and i % 2 == 0, c, FIRE[4] if fa < 0.35 else FIRE[3])
        # a sparkle beside her (proud)
        if q['sparkle'] >= 0:
            k = q['sparkle']
            X, Y = A[0] + s * -24 + hx, A[1] + s * -50 + hy
            r = int(round((1 + 2 * math.sin(math.pi * k)) * s))
            put(X, Y, LAMP[5])
            for d in range(1, r + 1):
                c = LAMP[4] if d < r else LAMP[3]
                for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                    put(X + dx, Y + dy, c)
        # crumbs of wood and ember knocked off her snack by each bite: they fall, bounce down the coals
        # and lie there, the embers among them dimming
        if q['crumb_at'] and q['stick']:
            st = q['stick']
            tx = st['x'] + math.sin(st.get('ang', 0)) * st['len'] + bx / s
            ty = st['y'] - math.cos(st.get('ang', 0)) * st['len'] + by / s
            for ti, te in enumerate(q['crumb_at']):
                for _, age in PM.emitted(sec, [te], 1.0, ev_T):
                    for i in range(5):
                        key = ('crumb', ti, i, round(tx, 1), round(ty, 1))
                        b = self._bits.get(key)
                        if b is None:
                            rng = random.Random(1200 + 17 * ti + i)
                            b = PM.Bouncer((tx + rng.uniform(-1.5, 1.5), ty + 1.0),
                                           (rng.uniform(-24, 24), rng.uniform(-22, 4)), g=360.0, drag=0.6,
                                           floor=lambda x: self.mound_top(x) - 0.6, rest=0.38, fric=0.5, life=1.0)
                            self._bits[key] = b
                        (x, y), down = b.at(age)
                        hot = i in (2, 4)
                        c = (WOOD[2], WOOD[4], FIRE[3], WOOD[3], FIRE[4])[i]
                        if hot and age > 0.55:
                            c = FIRE[2] if age < 0.8 else FIRE[1]
                        X, Y = L2P(x, y)
                        put(X, Y, c)
        # smoke off the singed bow (settle): buoyant puffs that rise, slow, swell and thin out
        if q['smoke_at']:
            _, (cx, cy), rx, ry, ang = self.bow_info['loops'][1]
            x0, y0 = cx + rx * 0.75 + hx / s, cy - ry * 0.35 + hy / s
            for ti, te in enumerate(q['smoke_at']):
                for _, age in PM.emitted(sec, [te], 1.1, ev_T):
                    (x, y), _ = PM.drag_motion(age, (x0, y0), (6.0, -16.0), (5.0, -14.0), 1.1)
                    x += PM.turbulent(40 + ti, age, 3.5, 1.8)
                    self._blob(put, x, y, (0.8 + 2.0 * age / 1.1) * s, age / 1.1,
                               ASH[7] if age < 0.3 else (ASH[6] if age < 0.7 else ASH[5]), ASH[5])
        # steam blasting out of her ears (angry): fast at first, braked by the air, rising as it cools
        if q['steam_at']:
            ex, ey = self.g['ear'][0], self.g['ear'][1]
            mist = ramp('mist')
            for te in q['steam_at']:
                for sgn in (-1, 1):
                    for j in range(3):
                        for _, age in PM.emitted(sec, [te + 0.06 * j], 0.75, ev_T):
                            (x, y), _ = PM.drag_motion(age, (sgn * (ex + 2.5) + hx / s, ey - 4.0 + hy / s),
                                                       (sgn * (26.0 - 5 * j), -22.0 + 4 * j), (0.0, -16.0), 2.6)
                            fa = age / 0.75
                            self._blob(put, x, y, (0.7 + 1.6 * fa) * s, fa, mist[6] if fa < 0.4 else mist[4])
        # the singed beetle smokes
        for (te, x0, y0) in q['bugsmoke_at']:
            if not q['bug']:
                break
            for _, age in PM.emitted(sec, [te], 0.9, None):
                (x, y), _ = PM.drag_motion(age, (x0, self.mound_top(x0) - 4.0), (0.0, -12.0), (2.0, -10.0), 1.0)
                x += PM.turbulent(int(te * 10), age, 2.0, 2.0)
                fa = age / 0.9
                self._blob(put, x, y, (0.7 + 1.4 * fa) * s, fa, ASH[6])
        # huffs out of her nostrils: shot out sideways, stopped dead by the air, drifting up
        for te in q['huff_at']:
            for sgn in (-1, 1):
                for j in range(3):
                    for _, age in PM.emitted(sec, [te + 0.035 * j], 0.5, ev_T):
                        (x, y), _ = PM.drag_motion(age, (sgn * 1.6 + hx / s, -29.5 + hy / s),
                                                   (sgn * (62.0 - 10 * j), 16.0 - 3 * j), (0.0, -14.0), 5.5)
                        X, Y = L2P(x, y)
                        put(X, Y, ASH[7] if j == 0 and age < 0.25 else ASH[6])
                        if s >= 1.5:
                            put(X + sgn, Y, ASH[6])

    def _blob(self, put, x, y, r, age, col, edge=None):
        """A round puff at local (x, y), radius r px; thinned to a dither as it ages."""
        X0, Y0 = self.anchor[0] + self.s * x, self.anchor[1] + self.s * y
        for dy in range(-int(r) - 1, int(r) + 2):
            for dx in range(-int(r) - 1, int(r) + 2):
                d = math.hypot(dx, dy) / max(r, 0.6)
                if d <= 1 and not (age > 0.6 and (dx + dy) % 2):
                    put(X0 + dx, Y0 + dy, col if (edge is None or d < 0.7) else edge)

    # ---------------------------------------------------------- ducked down, asleep
    def curl_frame(self, q):
        """She ducks down into the coals to sleep: only the dome of her quills and the bow show,
        rising a pixel as she breathes, embers pulsing on the quill tips."""
        s = self.s
        F = Frame(self.w, self.h)
        b = int(q['breath'])
        duck = int(round(24 * s)) - b
        F.over(self.body(q), 0, duck)
        F.over(self.ember_halo(dict(q, glow=0.0, breath=0)), 0, duck)
        hy = int(round(self.HDY * s)) + duck + 2
        pen = Pen(F, self.anchor, s, 0, hy)
        self.bow_tails(pen, q)
        F.over(self.L_bow, 0, hy)
        F.over(self.coal_rim(q['t']))
        a = finish(F.a, F.keep)
        self.post(a, dict(q, sparks=0, burst=-1), 0, 0, 0, hy)
        return a


def amber(a, k, where=None):
    """Quills heating to molten amber: every coat pixel is re-cut by its brightness into the lamp
    ramp (charcoal bands to deep amber, ember tips to near-white gold); the brightest turn first."""
    op = a[..., 3] > 0
    lum = (0.3 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2]) / 255.0
    r = np.clip((lum - 0.04) / 0.6, 0, 1)
    turn = op & (r > 1.0 - k * 1.35)
    if where is not None:
        turn &= where
    idx = np.clip(np.round(2 + r * 4.2), 1, 6).astype(int)
    for i in range(1, 7):
        a[turn & (idx == i), :3] = AMBER[i]


def lava_cracks(a, cracks, t):
    """The cracks in the coat pulse slowly: dim red, orange, a hot orange with a gold heart; drawn
    only where the coat is dark (they run across the charcoal, not over the lit tips)."""
    lum = (0.3 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2]) / 255.0
    for cells, ph in cracks:
        e = 0.5 + 0.5 * math.sin(2 * math.pi * (t + ph))
        c = FIRE[1] if e < 0.3 else (FIRE[2] if e < 0.7 else FIRE[3])
        mid = len(cells) // 2
        for i, (X, Y) in enumerate(cells):
            if a[Y, X, 3] and lum[Y, X] < 0.3:
                end = i == 0 or i == len(cells) - 1
                a[Y, X, :3] = (LAMP[3] if (e >= 0.7 and abs(i - mid) <= 1) else
                               (FIRE[1] if end and e >= 0.3 else (FIRE[0] if end else c)))


def flush_cmap(fl):
    """Fur and bare skin -> the heated tones (dull red below 0.55, then red-hot)."""
    to = WARMFUR if fl < 0.55 else REDFUR
    cmap = {tuple(int(v) for v in FUR[i]): to[i] for i in range(6)}
    cmap.update({tuple(int(v) for v in SKIN[i]): to[min(5, i + 1)] for i in range(1, 5)})
    return cmap


def recolor(a, mask, cmap):
    rgb = a[..., :3]
    key = (rgb[..., 0].astype(np.int32) << 16) | (rgb[..., 1].astype(np.int32) << 8) | rgb[..., 2]
    for src_c, dst_c in cmap.items():
        m = mask & (key == ((src_c[0] << 16) | (src_c[1] << 8) | src_c[2]))
        a[m, :3] = dst_c


def lift_rows(L, ycut, b):
    """Raise everything above row ycut by b pixels (the in-breath), repeating the seam row."""
    out = Painter.__new__(Painter)
    out.a, out.keep = L.a.copy(), L.keep.copy()
    out.a[:ycut - b] = L.a[b:ycut]
    out.keep[:ycut - b] = L.keep[b:ycut]
    for k in range(b):
        out.a[ycut - b + k] = L.a[ycut - 1]
    return out


# ---------------------------------------------------------------- the animations
# Every animation is a little physics simulation (physics_motion, 120 Hz, sampled at 10 fps): her body
# sits on the coal heap on a springy contact - she crouches before a hop, pushes off (stretched), flies a
# parabola under gravity, lands (squashed, volume kept), rebounds a little and settles; her head rides on
# the body on its own spring and lags, overshoots and settles; her ears, the bow's tails and the flames
# are dragged along by the head's acceleration (follow-through), never waved by their own sine waves.
# Looping animations run the simulation for several loops until it repeats exactly.
def _clip(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def _cyc(f, n, k=1, ph=0.0):
    return math.sin(2 * math.pi * (k * f / n + ph))


def _r(x):
    return int(math.floor(x + 0.5))


HB = 62.0                       # her height above the coals (px): squash is measured against it
GRAV = 420.0                    # gravity for her hops (px/s^2): a 4 px hop takes about 0.28 s
CONTACT = dict(freq=3.6, zeta=0.34)   # the coal heap under her: soft enough that a landing squashes for a frame


class Rig:
    """Her body, head and the parts dragged along by them over one animation."""

    def __init__(self, n, loop=True):
        self.tr = PM.Track(n, FPS, loop)
        self.n, self.loop = n, loop
        N = self.tr.N
        self.y = np.zeros(N)            # body height above rest (px, up +; below 0 = squashed into the heap)
        self.v = np.zeros(N)
        self.bx = np.zeros(N)           # body sideways (px)
        self.hkx, self.hky = [], []     # velocity kicks to the head (px/s; y up)
        self.htx, self.hty = 0.0, 0.0   # head targets (px; y up): scalars, arrays or functions of time
        self.ekl, self.ekr = [], []     # ear twitches (rad/s)
        self.sy_mul = 1.0               # extra stretch (a swelling chest, a proud puff)
        self.head = (5.0, 0.38)         # head spring (Hz, damping)

    def hop(self, launches=(), crouches=(), kicks=(), g=GRAV):
        self.y, self.v = PM.hop(self.tr, launches, crouches, g=g, kicks=kicks, **CONTACT)

    def solve(self):
        tr = self.tr
        ay, ax = tr.accel(self.y), tr.accel(self.bx)
        hf, hz = self.head
        hy = PM.spring(tr, self.hty, hf, hz, kicks=self.hky, force=-0.45 * ay)
        hx = PM.spring(tr, self.htx, hf * 0.8, hz, kicks=self.hkx, force=-0.45 * ax)
        a_head, ax_head = ay + tr.accel(hy), ax + tr.accel(hx)
        ear = PM.spring(tr, 0.0, 4.0, 0.22, force=-a_head)
        el = PM.spring(tr, 0.0, 4.5, 0.3, kicks=self.ekl)
        er = PM.spring(tr, 0.0, 4.5, 0.3, kicks=self.ekr)
        bw = PM.spring(tr, 0.0, 2.2, 0.16, force=-ax_head)
        bu = PM.spring(tr, 0.0, 2.6, 0.2, force=-a_head)
        fe = PM.spring(tr, 0.0, 3.0, 0.4, force=-a_head)
        fx = PM.spring(tr, 0.0, 3.0, 0.4, force=-ax_head)
        sym = tr.arr(self.sy_mul)
        self.hx_f, self.hy_f = hx, hy
        out = []
        for f in range(self.n):
            s = f * tr.spf
            y, v = self.y[s], self.v[s]
            low = PM.window_peak(tr, self.y, f)
            if y < 1.0 and low < min(y, -0.4):           # the impact falls between frames: show it
                y, v = low, 0.0
            sx, sy = PM.squash_scale(y, v, HB)
            sy *= sym[s]
            sx /= sym[s]
            dx = _r(self.bx[s])
            e = -0.06 * ear[s]
            out.append(dict(dx=dx, dy=-_r(max(0.0, y)), sx=sx, sy=sy, head_dx=_r(self.bx[s] + hx[s]) - dx,
                            head_dy=-_r(hy[s]), ear_l=_clip(e + el[s], -0.45, 0.45),
                            ear_r=_clip(e + er[s], -0.45, 0.45), bow=_clip(0.6 * bw[s], -1.8, 1.8),
                            bow_up=_clip(0.2 * bu[s], -1.6, 1.6), fl_stretch=_clip(0.05 * fe[s], -0.45, 0.3),
                            fl_lean=_clip(0.04 * fx[s], -0.5, 0.5), sec=f / FPS, period=tr.T, loop=self.loop,
                            t=f / self.n))
        return out


def _P(m, **kw):
    """A pose from the rig's motion m plus the face and paws: ears, head and body offsets add up."""
    q = dict(m)
    for k in ('ear_l', 'ear_r', 'head_dx', 'head_dy', 'dy', 'dx', 'bow'):
        if k in kw:
            q[k] = q.get(k, 0) + kw.pop(k)
    q.update(kw)
    return pose(**q)


def _breath(tr, inhale=(0.3, 0.75), freq=1.6, zeta=0.75):
    """The lungs: a muscle pulls them full over the inhale window and lets go; a damped spring does the
    rest (quick in, slow out). Returns the fine array 0..1."""
    t0, t1 = inhale
    T = tr.T
    return PM.spring(tr, lambda t: 1.0 if t0 <= (t % T) < t1 else 0.0, freq, zeta)


def _taps(tr, times, v=95.0, g=1100.0):
    """A paw (or a beetle) tapping: lifted by a push at each time, dropped by gravity, bouncing on the
    coals. Returns per-frame lift 0..1 (1 = the top of the tap)."""
    y, _ = PM.hop(tr, [(t, v) for t in times], g=g, freq=9.0, zeta=0.5)
    top = v * v / (2 * g)
    return [_clip(y[f * tr.spf] / top) for f in range(tr.n)]


def _fr(tr, a):
    return [float(x) for x in tr.frames(a)]


_MOTION = {}


def _anim(name):
    def deco(build):
        def fn(f, n):
            key = (name, n)
            if key not in _MOTION:
                _MOTION[key] = build(n)
            return _MOTION[key][f]
        fn.__name__ = '_' + name
        return fn
    return deco


@_anim('idle')
def _idle(n=16):
    R = Rig(n)
    R.hky = [(0.15, 40.0), (0.25, 30.0)]                       # two sniffs lift her nose a touch
    R.ekr, R.ekl = [(0.55, -10.0)], [(0.85, -8.0)]              # an ear twitches, then the other
    M = R.solve()
    br = _fr(R.tr, _breath(R.tr, (0.35, 0.8)))
    pat = _taps(R.tr, [0.78])
    out = []
    for f in range(n):
        lid, eyes = 0.0, 'open'
        if f == 13:
            lid = 0.55
        elif f == 14:
            eyes = 'closed'
        elif f == 15:
            lid = 0.3
        out.append(_P(M[f], breath=1 if br[f] > 0.5 else 0, eyes=eyes, lid=lid, sniff=1 if f in (2, 3) else 0,
                      arm_r=('rest', 'pat', pat[f]) if pat[f] > 0.05 else 'rest'))
    return out


@_anim('talk')
def _talk(n=12):
    o = [0.0, 0.55, 1.0, 0.45, 0.1, 0.7, 0.3, 0.9, 0.5, 0.0, 0.6, 0.25]
    g = [0.0, 0.3, 0.7, 1.0, 1.0, 0.8, 0.8, 1.0, 0.7, 0.4, 0.2, 0.0]
    R = Rig(n)
    R.head = (4.0, 0.42)
    R.hky = [((f - 0.5) / FPS, 38.0 * o[f]) for f in range(n) if o[f] - o[f - 1] > 0.3]   # stressed syllables
    M = R.solve()
    return [_P(M[f], mouth='talk', talk=o[f], embers=0.3, lid=0.55 if f == 9 else 0.0, arm_r=('rest', 'tap', g[f]))
            for f in range(n)]


@_anim('happy')
def _happy(n=12):
    """Delighted: two little hops in the coals (crouch, spring up, land squashed, kneading the coals)."""
    R = Rig(n)
    R.hop(launches=[(0.12, 58.0), (0.72, 58.0)], crouches=[(0.0, 0.09, 2.2, 0.12), (0.6, 0.69, 2.2, 0.72)])
    M = R.solve()
    out = []
    for f in range(n):
        t = f / FPS
        kl = 0.4 <= t < 1.0                                   # she kneads with the paw she landed on
        glow = 0.3 * math.exp(-max(0.0, t - 0.12) / 0.25) if t >= 0.1 else 0.0
        out.append(_P(M[f], eyes='squint', mouth='grin', ear_l=-0.15, ear_r=-0.15, burst_at=(0.12,), embers=0.6,
                      glow=glow, arm_l='knead' if kl else 'rest', arm_r='rest' if kl else 'knead',
                      foot_l=float(M[f]['dy']), foot_r=float(M[f]['dy'])))
    return out


@_anim('ignite')
def _ignite(n=16):
    """She draws in (crouched, wide-eyed), then fires up: a jolt out of the coals, flames bursting off
    her back past full size and settling, paws thrown up and back down into fists."""
    R = Rig(n, loop=False)
    R.hop(launches=[(0.42, 66.0)], crouches=[(0.0, 0.3, 3.0, 0.42)])
    M = R.solve()
    tr = R.tr
    fl = _fr(tr, PM.spring(tr, lambda t: 1.0 if t >= 0.4 else 0.0, 1.6, 0.42))
    gl = _fr(tr, PM.spring(tr, lambda t: 1.0 if t >= 0.05 else 0.0, 1.4, 0.75))
    fu = _fr(tr, PM.spring(tr, lambda t: 1.0 if t >= 0.3 else 0.0, 1.8, 0.8))
    up = _fr(tr, PM.spring(tr, lambda t: 1.0 if t >= 0.4 else 0.0, 3.0, 0.4))
    fist = _fr(tr, PM.spring(tr, lambda t: 1.0 if t >= 0.95 else 0.0, 3.4, 0.45))
    out = []
    for f in range(n):
        if f <= 4:
            eyes, mouth, brow = 'wide', 'o', 'up'
        elif f <= 9:
            eyes, mouth, brow = 'fierce', 'shout', 'fierce'
        else:
            eyes, mouth, brow = 'fierce', 'smug', 'fierce'
        arm = ('rest', 'up', _clip(up[f], 0, 1.3)) if f <= 9 else ('up', 'fist', _clip(fist[f], 0, 1.25))
        flame = _clip(fl[f], 0, 1.3)
        out.append(_P(M[f], glow=_clip(gl[f]), flame=flame, sparks=_clip(flame * 1.1), eyes=eyes, mouth=mouth,
                      talk=0.8, ear_l=-0.25 if f < 10 else -0.1, ear_r=-0.25 if f < 10 else -0.1,
                      puff=1 if 4 <= f <= 9 else 0, brow=brow, flush=_clip(fu[f]), motes=1.5, arm_l=arm, arm_r=arm,
                      burst_at=(0.42,), foot_l=float(M[f]['dy']), foot_r=float(M[f]['dy'])))
    return out


@_anim('burn')
def _burn(n=16):
    """Ablaze: the fire breathes in gusts that heave her shoulders; the flames lag every move."""
    R = Rig(n)
    R.hop(kicks=[(0.12, 30.0), (0.92, 26.0)])
    M = R.solve()
    gust = _fr(R.tr, PM.spring(R.tr, 0.0, 2.2, 0.3, kicks=[(0.15, 3.2), (0.95, 2.6)]))
    br = _fr(R.tr, _breath(R.tr, (0.4, 0.9)))
    return [_P(M[f], flame=_clip(1.0 + 0.9 * gust[f], 0.75, 1.25), glow=1.0, sparks=_clip(0.85 + gust[f], 0, 1.3),
               eyes='fierce', brow='fierce', mouth='smug', flush=1.0, breath=1 if br[f] > 0.5 else 0, motes=1.6,
               ear_l=-0.1, ear_r=-0.1, arm_l='fist', arm_r='fist') for f in range(n)]


@_anim('settle')
def _settle(n=12):
    """Cooling down: the flames die back (a last sputter), she slumps with a long breath out, sags into
    the coals and rises back, smoke curling off her singed bow."""
    R = Rig(n, loop=False)
    R.hop(crouches=[(0.06, 0.4, 2.6, 0.7)])
    M = R.solve()
    tr = R.tr
    sput = _fr(tr, PM.spring(tr, 0.0, 2.6, 0.35, kicks=[(0.42, 3.0)]))
    rel = _fr(tr, PM.spring(tr, lambda t: 1.0 if t >= 0.12 else 0.0, 2.4, 0.5))
    out = []
    for f in range(n):
        t = f / FPS
        flame = _clip(math.exp(-t / 0.33) + max(0.0, sput[f]) * 0.9 - 0.04)
        k = _clip(rel[f], 0, 1.2)
        out.append(_P(M[f], flame=flame, glow=_clip(math.exp(-t / 0.5) - 0.05), sparks=_clip(flame * 1.4),
                      smoke_at=tuple(0.1 + 0.12 * i for i in range(7)), eyes='fierce' if f < 3 else 'open',
                      brow='fierce' if f < 3 else None, lid=0.3 if f < 6 else (0.15 if f < 9 else 0.0),
                      mouth='smug' if f < 3 else 'smile', flush=_clip(math.exp(-t / 0.4) - 0.06), motes=1.2,
                      arm_l=('fist', 'rest', k), arm_r=('fist', 'rest', k), embers=0.25 + 0.5 * _clip(1 - f / 11),
                      look=(0.5, -0.4) if 4 <= f <= 9 else (0.0, 0.0), t=f / 16))
    return out


@_anim('curl')
def _curl(n=16):
    R = Rig(n)
    br = _fr(R.tr, _breath(R.tr, (0.4, 1.0), freq=1.2))
    M = R.solve()
    return [_P(M[f], curl=True, breath=1 if br[f] > 0.5 else 0, embers=0.9, motes=0.6) for f in range(n)]


@_anim('giggle')
def _giggle(n=12):
    """Giggling: four little hiccups of laughter bounce her up and rock her side to side, each smaller,
    then a breath."""
    R = Rig(n)
    hits = [(0.0, 38.0, 22.0), (0.2, 34.0, -24.0), (0.4, 30.0, 22.0), (0.62, 26.0, -18.0)]
    R.hop(launches=[(t, v) for t, v, _ in hits])
    R.bx = PM.spring(R.tr, 0.0, 2.6, 0.25, kicks=[(t, k) for t, _, k in hits])
    M = R.solve()
    return [_P(M[f], eyes='squeeze', mouth='grin', burst_at=(0.6,), embers=0.5, arm_l='mouth', arm_r='pat')
            for f in range(n)]


@_anim('surprised')
def _surprised(n=12):
    """A start: she jolts up out of the coals (quills bristling, paws flying to her cheeks), hangs at the
    top, drops back in with a squash and a bounce, and stays wide-eyed."""
    R = Rig(n, loop=False)
    R.hop(launches=[(0.07, 64.0)])
    M = R.solve()
    k = _fr(R.tr, PM.spring(R.tr, lambda t: 1.0 if t >= 0.07 else 0.0, 3.2, 0.35))
    out = []
    for f in range(n):
        kk = _clip(k[f], 0, 1.35)
        out.append(_P(M[f], eyes='wide' if f else 'open', mouth='o' if f else 'smile', brow='up' if f else None,
                      puff=1 if f else 0, ear_l=-0.32 if f else 0.0, ear_r=-0.32 if f else 0.0, burst_at=(0.07,),
                      embers=0.7, arm_l=('rest', 'cheek', kk), arm_r=('rest', 'cheek', kk),
                      foot_l=float(M[f]['dy']), foot_r=float(M[f]['dy'])))
    return out


@_anim('sleepy')
def _sleepy(n=16):
    """Nodding off: her head sinks under its own weight (slowly, then faster), jerks back up with a start
    and overshoots, then a big yawn tips it back."""
    R = Rig(n)
    R.head = (3.0, 0.5)

    def tgt(t):
        if t < 0.8:
            return -2.2 * min(1.0, t / 0.75) ** 2               # the head falls asleep first
        if 1.0 <= t < 1.45:
            return 0.8                                          # the yawn tips it back
        return 0.0
    R.hty = tgt
    R.hky = [(0.86, 30.0)]                                      # the jerk awake
    M = R.solve()
    out = []
    for f in range(n):
        eyes, lid, mouth, o = 'open', 0.55, 'smile', 0.0
        if f == 5:
            lid = 0.75
        elif 6 <= f <= 8:
            eyes = 'closed'
        elif f == 9:
            lid = 0.72
        elif 10 <= f <= 14:
            eyes, mouth, o = 'closed', 'yawn', [0.35, 0.8, 1.0, 0.75, 0.3][f - 10]
        arm = ('rest', 'mouth', [0.4, 0.9, 1.0, 0.9, 0.4][f - 10]) if 10 <= f <= 14 else 'rest'
        out.append(_P(M[f], eyes=eyes, lid=lid, mouth=mouth, talk=o, ear_drop=1.0, ear_l=0.22, ear_r=0.22,
                      motes=0.5, embers=0.4, breath=1 if 10 <= f <= 13 else 0, arm_l=arm))
    return out


@_anim('grumpy')
def _grumpy(n=12):
    """Sulking: she draws a breath (rising a touch), then huffs it out through her nose - her body drops
    into the coals, her head jerks aside and swings back."""
    R = Rig(n)
    R.hop(kicks=[(0.32, 14.0), (0.5, -50.0)])
    R.hkx = [(0.42, -14.0), (0.5, 40.0)]
    M = R.solve()
    return [_P(M[f], cheeks=1, ear_l=0.6, ear_r=0.6, ear_drop=1.5, mouth='pout', brow='grumpy', eyes='open',
               lid=0.38, huff_at=(0.5,), embers=0.9, glow=0.18, arm_l='cross', arm_r='cross',
               look=(0.6, 0.0) if f >= 8 else (0.0, 0.0)) for f in range(n)]


@_anim('worried')
def _worried(n=12):
    """Fretting: her eyes dart from side to side (quick saccades that overshoot a hair), her head
    following more slowly; a bead of sweat slides down and drops."""
    R = Rig(n)
    R.head = (2.2, 0.7)

    def side(t):
        return 0.9 if 0.4 <= t < 1.05 else -0.9
    R.htx = lambda t: 1.1 * side(t)
    M = R.solve()
    lx = _fr(R.tr, PM.spring(R.tr, side, 6.0, 0.5))
    out = []
    for f in range(n):
        t = f / FPS
        drop = 0.5 * 14.0 * min(t, 0.95) ** 2 + (0.5 * 420.0 * (t - 0.95) ** 2 if t > 0.95 else 0.0)
        out.append(_P(M[f], eyes='open', look=(_clip(lx[f], -1.1, 1.1), 0.2), brow='worried', mouth='frown',
                      ear_drop=1.2, ear_l=0.42, ear_r=0.42, sweat=drop / 3.0 if drop < 13 else -1.0, embers=0.08,
                      motes=0.4, arm_l=('wring', 'wring', 0), arm_r=('wring', 'fist', 0.25 * (f % 2))))
    return out


@_anim('proud')
def _proud(n=12):
    """Proud: chest puffed (a deep breath in that swells her and overshoots a hair), chin up, a steady
    flame that flickers when she breathes."""
    R = Rig(n)
    br = _breath(R.tr, (0.0, 0.5), freq=1.6, zeta=0.55)
    R.sy_mul = 1.025 + 0.015 * br
    R.hty = 1.0
    M = R.solve()
    flick = _fr(R.tr, PM.spring(R.tr, 0.0, 3.0, 0.3, kicks=[(0.05, 2.4), (0.65, -1.8)]))
    return [_P(M[f], eyes='open', lid=0.5, brow='proud', mouth='smug', flame=_clip(0.42 + flick[f], 0.25, 0.6), glow=0.7,
               sparks=0.4, sparkle=f / n, puff=1, ear_l=-0.2, ear_r=-0.2, motes=1.3, arm_l='hip', arm_r='hip')
            for f in range(n)]


STICK_TOP = (0.0, -16.4)


def _stick_at(ln, ang=0.1, glow=0.0, bob=0.0):
    tx, ty = STICK_TOP
    ty += bob
    return dict(x=tx - math.sin(ang) * ln, y=ty + math.cos(ang) * ln, len=ln, ang=ang, glow=glow)


EAT_BITES = (0.68, 1.08, 1.48)


@_anim('eat_firewood')
def _eat(n=24):
    """She picks up a stick of firewood, nibbles it like a snack (each bite nods her head and knocks
    crumbs off that bounce down the coals), swallows with a happy little hop (her back flames puff up)
    and licks her lips."""
    R = Rig(n, loop=False)
    R.hty = lambda t: -1.3 if 0.05 <= t < 0.5 else 0.0          # leaning in to pick it up
    R.hky = [(t, -32.0) for t in EAT_BITES] + [(t, s * 9.0) for t, s in
                                                ((0.8, 1), (0.9, -1), (1.2, 1), (1.3, -1), (1.6, 1), (1.7, -1))]
    R.hop(launches=[(1.76, 44.0)], crouches=[(1.62, 1.72, 1.6, 1.76)])
    M = R.solve()
    tr = R.tr
    pf = _fr(tr, PM.spring(tr, 0.0, 2.0, 0.45, kicks=[(1.78, 9.0)]))
    q0 = dict(embers=0.35, crumb_at=EAT_BITES, burst_at=(1.78,))
    out = []
    for f in range(n):
        m = M[f]
        if f == 0:
            out.append(_P(m, **q0))
            continue
        if f in (1, 2):
            out.append(_P(m, look=(0.0, 0.8), lid=0.25, arm_l=('rest', 'reach', f / 2), arm_r=('rest', 'reach', f / 2),
                          **q0))
            continue
        if f == 3:
            out.append(_P(m, look=(0.0, 0.8), lid=0.25, arm_l='reach', arm_r='reach',
                          stick=dict(x=-6.0, y=-4.6, len=12.0, ang=math.pi / 2, glow=0.0), **q0))
            continue
        if f == 4:
            out.append(_P(m, eyes='wide', arm_l=('reach', 'hold', 0.4), arm_r=('reach', 'hold', 0.4),
                          stick=dict(x=-4.0, y=-3.0, len=10.0, ang=1.1, glow=0.0), **q0))
            continue
        if f == 5:
            out.append(_P(m, eyes='wide', arm_l=('reach', 'hold', 0.75), arm_r=('reach', 'hold', 0.75),
                          stick=dict(x=-2.0, y=-1.6, len=10.0, ang=0.5, glow=0.0), **q0))
            continue
        lens = {6: 10, 7: 10, 8: 10, 9: 10, 10: 10, 11: 10, 12: 7.5, 13: 7.5, 14: 7.5, 15: 7.5, 16: 5}
        seq = {6: ('smile', 0, 0), 7: ('bite', 0, 1), 8: ('chew', 0, 2), 9: ('chew', 1, 2), 10: ('chew', 0, 1),
               11: ('bite', 0, 1), 12: ('chew', 0, 2), 13: ('chew', 1, 2), 14: ('chew', 0, 2), 15: ('bite', 0, 2),
               16: ('chew', 0, 2), 17: ('chew', 1, 2), 18: ('smile', 0, 1), 19: ('smile', 0, 0), 20: ('lick', 0, 0),
               21: ('lick', 0, 0), 22: ('smile', 0, 0), 23: ('smile', 0, 0)}
        mouth, tk, ch = seq[f]
        ln = lens.get(f, 0)
        glow = 0.0 if f < 8 else 0.6 + 0.3 * _cyc(f, 4)
        stick = _stick_at(ln, 0.1, glow, bob=-0.6 if mouth == 'bite' else 0.0) if ln else None
        eyes = 'open' if f == 6 else ('squint' if f < 17 else ('happy' if f < 20 else ('squint' if f < 22 else 'open')))
        arm = 'hold' if f <= 17 else ({18: 'pat', 19: 'pat', 20: 'rest', 21: 'rest'}.get(f, 'rest'))
        flame = _clip(pf[f])
        out.append(_P(m, mouth=mouth, talk=tk, cheeks=ch, stick=stick, eyes=eyes, flame=flame,
                      glow=_clip(flame * 1.2), tongue={20: -2.0, 21: 2.0}.get(f, 0.0),
                      sparks=0.19 + 0.5 * flame, arm_l=arm if arm != 'pat' else 'rest', arm_r=arm,
                      swell=1 if f in (17, 18) else 0, **q0))
    return out


@_anim('chomp')
def _chomp(n=10):
    """Munching: two bites a loop, each nodding her head down and knocking off crumbs that bounce down
    the coals; the chewing jiggles her head."""
    seq = [('bite', 0, 1), ('chew', 0, 2), ('chew', 1, 2), ('chew', 0, 1), ('smile', 0, 1)]
    R = Rig(n)
    R.hky = [(0.0, -30.0), (0.5, -30.0), (0.12, 9.0), (0.22, -8.0), (0.62, 9.0), (0.72, -8.0)]
    M = R.solve()
    out = []
    for f in range(n):
        mouth, tk, ch = seq[f % 5]
        glow = 0.65 + 0.25 * _cyc(f, n, 2)
        out.append(_P(M[f], mouth=mouth, talk=tk, cheeks=ch, arm_l='hold', arm_r='hold',
                      stick=_stick_at(8.0, 0.1, glow, -0.6 if mouth == 'bite' else 0.0),
                      eyes='squint', crumb_at=(0.0, 0.5), embers=0.4))
    return out


@_anim('angry')
def _angry(n=24):
    """She wants your attention: two stamping hops out of the coals (crouch, push, land squashed, flames
    whipping behind), a furious head shake with her paws drumming the coals, one more big hop, then
    trembling with rage; steam blasts out of her ears on each landing."""
    R = Rig(n)
    R.hop(launches=[(0.1, 60.0), (0.5, 60.0), (1.7, 64.0)],
          crouches=[(0.0, 0.08, 2.4, 0.1), (0.42, 0.48, 2.4, 0.5), (1.6, 1.68, 2.6, 1.7)])
    R.hkx = [(0.82 + 0.1 * k, 50.0 * (1 if k % 2 == 0 else -1)) for k in range(6)]
    M = R.solve()
    tr = R.tr
    dl = _taps(tr, [0.82, 1.02, 1.22, 1.42])
    dr = _taps(tr, [0.92, 1.12, 1.32, 1.52])
    out = []
    for f in range(n):
        m = M[f]
        if f < 8:
            mouth, trem = 'pout', 0
        elif f < 16:
            mouth, trem = 'shout', 0
        else:
            mouth, trem = ('shout' if f < 20 else 'pout'), (1 if (f >= 20 and f % 2) else 0)
        m = dict(m, head_dx=max(-2, min(2, m['head_dx'])))
        out.append(_P(m, eyes='fierce', lid=0.3, brow='fierce', cheeks=1 if mouth == 'pout' else 0, mouth=mouth,
                      talk=0.8, flush=1.0, puff=1, ear_l=0.5, ear_r=0.5, ear_drop=1.0, arm_l='fist', arm_r='fist',
                      tremble=trem, foot_l=float(m['dy']) + 2.0 * dl[f], foot_r=float(m['dy']) + 2.0 * dr[f],
                      steam_at=(0.4, 0.8, 2.0), flame=0.66 + 0.14 * _cyc(f, 8), glow=0.6, embers=1.0, sparks=0.5))
    return out


SPIT_T = (33.0, -6.0)        # where the beetle stops


def _bug_x(t):
    """The beetle: walks in at a steady pace, stops; after it is singed it bolts off, accelerating."""
    tx = SPIT_T[0]
    if t < 2.5:
        return max(tx, 60.0 - t * 32.0)
    tau = t - 2.5
    a, vmax = 150.0, 45.0
    t1 = vmax / a
    return tx + (0.5 * a * tau * tau if tau < t1 else 0.5 * a * t1 * t1 + vmax * (tau - t1))


@_anim('spit_fire')
def _spit(n=36):
    """A beetle wanders along the coals; she narrows her eyes, breathes in (swelling, cheeks puffed,
    quills bristling), spits a curling jet of fire (the recoil knocks her head back and squashes her
    into the coals), the singed beetle jumps, smokes and bolts off in a huff while she pats her belly."""
    tx, ty = SPIT_T
    R = Rig(n, loop=False)
    R.sy_mul = PM.spring(R.tr, lambda t: 1.035 if 0.95 <= t < 1.4 else 1.0, 2.5, 0.55)
    R.hop(kicks=[(1.4, -42.0)])
    R.hkx, R.hky = [(1.4, -30.0)], [(1.4, 22.0)]
    R.htx = lambda t: -0.8 if 1.4 <= t < 1.9 else 0.0             # the jet pushes back while it lasts
    M = R.solve()
    tr = R.tr
    pats = _taps(tr, [2.55, 2.85, 3.15, 3.45], v=80.0)
    zap, _ = PM.hop(tr, [(2.0, 42.0)], g=520.0, freq=9.0, zeta=0.4)
    zap = _fr(tr, np.maximum(zap, 0.0))
    smokes = tuple((t, _bug_x(t), -4.6) for t in (2.02, 2.2, 2.38, 2.56))
    out = []
    for f in range(n):
        t = f / FPS
        m = M[f]
        bx_ = _bug_x(t)
        if f <= 9:
            bug = dict(x=bx_, y=-4.6, dir=-1, state='walk' if bx_ > tx else 'look', step=f)
        elif f <= 19:
            bug = dict(x=tx, y=-4.6, dir=-1, state='look', step=0)
        elif f <= 24:
            bug = dict(x=tx, y=-4.6, dir=-1, state='char', step=0, lift=zap[f])
        else:
            bug = dict(x=bx_, y=-4.6, dir=1, state='flee', step=f)
        if bug['x'] > 62:
            bug = None
        q = dict(bug=bug, embers=0.3, bugsmoke_at=smokes)
        if f <= 3:
            out.append(_P(m, **q))
        elif f <= 9:
            out.append(_P(m, look=(0.9, 0.8), lid=0.2 if f < 7 else 0.3, brow='fierce' if f >= 7 else None,
                          mouth='smile' if f < 7 else 'pout', eyes='fierce' if f >= 7 else 'open',
                          flush=0.5 if f >= 7 else 0.0, **q))
        elif f <= 13:                                          # breathes in, paws coming up
            k = (f - 9) / 4
            out.append(_P(m, look=(0.9, 0.8), lid=0.3, brow='fierce', eyes='fierce', cheeks=1, swell=1, puff=1,
                          mouth='pout', glow=0.3 * (f - 9), flush=0.6 + 0.1 * (f - 9), flame=0.2 * (f - 9),
                          arm_l=('rest', 'up', k), arm_r=('rest', 'up', k), **q))
        elif f <= 19:                                          # the jet, paws up
            ext = [0.35, 0.75, 1.0, 1.0, 1.0, 0.7][f - 14]
            out.append(_P(m, look=(0.9, 0.8), lid=0.3, brow='fierce', eyes='fierce', flush=1.0, mouth='spit',
                          jet=ext, jet_t=f / 6, jet_to=(tx, ty - 2.0), flame=0.75 + 0.1 * _cyc(f, 6),
                          jet_w=1.0 if f < 19 else 0.6, glow=0.6, sparks=0.6, puff=1, arm_l='up', arm_r='up', **q))
        elif f <= 24:
            k = (f - 19) / 5
            out.append(_P(m, look=(0.9, 0.6), lid=0.3, mouth='smug', huff_at=(2.05,),
                          flush=_clip(math.exp(-(t - 1.9) / 0.25)), flame=_clip(0.75 * math.exp(-(t - 1.9) / 0.2)),
                          arm_l=('up', 'rest', k), arm_r=('up', 'rest', k), **dict(q, embers=0.5)))
        else:
            out.append(_P(m, eyes='happy' if f < 32 else 'open', mouth='smug' if f < 32 else 'smile',
                          arm_l=('rest', 'pat', pats[f]) if pats[f] > 0.05 else 'rest', arm_r='rest', **q))
    return out


ANIMS = {           # name: (frames, pose of frame f)
    'idle': (16, _idle), 'talk': (12, _talk), 'happy': (12, _happy), 'ignite': (16, _ignite),
    'burn': (16, _burn), 'settle': (12, _settle), 'curl': (16, _curl),
    'giggle': (12, _giggle), 'surprised': (12, _surprised), 'sleepy': (16, _sleepy), 'grumpy': (12, _grumpy),
    'worried': (12, _worried), 'proud': (12, _proud), 'eat_firewood': (24, _eat), 'chomp': (10, _chomp),
    'angry': (24, _angry), 'spit_fire': (36, _spit),
}


def arch_env(w=W, h=H, xy=SCENE_XY):
    """For each column of her frame at the default spot: the lowest row that is still above the
    furnace's arch (flames and sparks stay below it). The furnace sprites sit 1 px up-left of
    the arch's own coordinates, as the pack draws them."""
    from counter import in_mouth
    env = []
    for fx in range(w):
        ys = [fy for fy in range(h) if in_mouth(xy[0] + 1 + fx, xy[1] + 1 + fy)]
        env.append(ys[0] - 1 if ys else h)
    return env


_HOG = {}


def sprite_hog():
    if 'sprite' not in _HOG:
        _HOG['sprite'] = Hog(env=arch_env())
    return _HOG['sprite']


def anim_frames(name, hog=None):
    hog = hog or sprite_hog()
    n, fn = ANIMS[name]
    return [hog.frame(fn(f, n)) for f in range(n)]


# ---------------------------------------------------------------- the furnace's heat
HEAT_STATES = {'calm': 16, 'ignite': 16, 'burn': 16, 'settle': 12}
# which heat to play with each of her animations
HEAT_FOR = {a: 'calm' for a in ('idle', 'talk', 'happy', 'curl', 'giggle', 'surprised', 'sleepy', 'grumpy',
                                'worried', 'proud', 'eat_firewood', 'chomp', 'angry', 'spit_fire')}
HEAT_FOR.update(ignite='ignite', burn='burn', settle='settle')
_HEAT = {}


def _heat_geometry():
    if 'g' not in _HEAT:
        from counter import in_mouth
        import furnace as FURN
        yy, xx = np.mgrid[0:HEAT_H, 0:HEAT_W]
        inside = np.array([[in_mouth(x + HEAT_XY[0] + 1, y + HEAT_XY[1] + 1) for x in range(HEAT_W)]
                           for y in range(HEAT_H)])
        d_out = ndi.distance_transform_edt(~inside)
        coal = np.zeros((HEAT_H, HEAT_W))
        for l in FURN.BACK_LUMPS:
            u = (xx + 0.5 - (l['x'] - FURN.FX0)) / l['rx']
            v = (yy + 0.5 - (l['y'] - FURN.FY0)) / l['ry']
            m = (np.abs(u + l['tilt'] * v) ** 2.6 + np.abs(v) ** 2.2 <= 1) & (v > -0.15) & inside
            coal = np.maximum(coal, np.where(m, 0.6 + 0.4 * l['heat'], 0))
        _HEAT['g'] = (yy, xx, inside, d_out, coal)
    return _HEAT['g']


def heat_frame(state, f):
    """The warm light of the furnace, as plain RGBA pixels from the lamp and fire ramps with alpha:
    a glow on the firebrick round her, spilling a little onto the arch stones, the coals glowing
    brighter, and (while she burns) heat shimmer rising above the flames."""
    yy, xx, inside, d_out, coal = _heat_geometry()
    n = HEAT_STATES[state]
    t = f / n
    fl = 0.5 + 0.5 * math.sin(2 * math.pi * 2 * t) * 0.6 + 0.2 * math.sin(2 * math.pi * 3 * t + 1.3)
    if state == 'calm':
        k = 0.24 + 0.06 * math.sin(2 * math.pi * t)
    elif state == 'ignite':
        k = 0.24 + 0.76 * _clip((f - 2) / 11) ** 1.2 + 0.05 * fl
    elif state == 'burn':
        k = 0.92 + 0.08 * fl
    else:
        k = 0.24 + 0.76 * _clip(1 - f / 10) ** 1.3 + 0.04 * fl
    cx, cy = 90.0, 92.0                           # her, in the furnace box
    rx, ry = 52 + 28 * k, 44 + 24 * k
    d = np.hypot((xx + 0.5 - cx) / rx, (yy + 0.5 - cy) / ry)
    G = k * np.clip(1 - d, 0, 1) ** 1.2
    G = np.where(inside, G, G * 0.6 * np.clip(1 - d_out / (6 + 8 * k), 0, 1))   # onto the arch stones
    out = np.zeros((HEAT_H, HEAT_W, 4), np.uint8)
    levels = [(0.08, LAMP[1], 30), (0.18, LAMP[2], 46), (0.32, FIRE[3], 62), (0.5, LAMP[3], 80), (0.72, LAMP[4], 100)]
    for th, c, al in levels:
        m = G > th
        out[m, :3] = c
        out[m, 3] = al
    # the coals glow up from within: red-orange, hottest at the bottom of each lump
    cg = coal * k * (0.85 + 0.15 * fl)
    for th, c, al in ((0.25, FIRE[2], 70), (0.5, FIRE[3], 92), (0.78, FIRE[4], 110)):
        m = cg > th
        out[m, :3] = c
        out[m, 3] = al
    if state == 'calm':                           # a faint heat shimmer rising over her even at rest
        rng = random.Random(5)
        for i in range(4):
            x0 = rng.uniform(70, 104)
            ph = rng.random()
            a = (t * 2 + ph) % 1.0
            y = 58 - a * 28
            for j in range(rng.randint(5, 8)):
                X = int(x0 + j)
                Y = int(round(y + 1.0 * math.sin(j * 0.8 + 2 * math.pi * (t * 2 + ph))))
                if 0 <= X < HEAT_W and 0 <= Y < HEAT_H and inside[Y, X] and (j + i) % 3:
                    out[Y, X, :3] = LAMP[5]
                    out[Y, X, 3] = int(24 * (1 - abs(a - 0.5) * 1.4))
    if state != 'calm' and k > 0.45:              # heat shimmer: wavy bands drifting up over the fire
        rng = random.Random(4)
        for i in range(7):
            x0 = rng.uniform(62, 112)
            ph = rng.random()
            a = (t * 2 + ph) % 1.0
            y = 66 - a * 34
            ln = rng.randint(6, 11)
            for j in range(ln):
                X = int(x0 + j)
                Y = int(round(y + 1.2 * math.sin(j * 0.8 + 2 * math.pi * (t * 2 + ph))))
                if 0 <= X < HEAT_W and 0 <= Y < HEAT_H and inside[Y, X] and (j + i) % 3:
                    out[Y, X, :3] = LAMP[5]
                    out[Y, X, 3] = int(40 * min(1.0, (k - 0.45) * 2.5) * (1 - abs(a - 0.5) * 1.4))
    return out


def heat_frames(state):
    return [heat_frame(state, f) for f in range(HEAT_STATES[state])]


# ---------------------------------------------------------------- the pack build
def _canvas(a):
    c = pixel.Canvas(a.shape[1], a.shape[0])
    c.a = a.copy()
    return c


def prop_anims():
    """For props_cook.py: every animation as a list of pixel.Canvas (idle first)."""
    return {name: [_canvas(f) for f in anim_frames(name)] for name in ANIMS}


def heat_anims():
    return {s: [_canvas(f) for f in heat_frames(s)] for s in HEAT_STATES}


DESC = ('Hedgehog fire spirit on the coal bed: a round pygmy hedgehog facing you, her old burnt bow on her head, '
        'quill tips glowing like coals; fires up into flames that rise from her back. Animations: ' +
        ', '.join(f'{k} ({v[0]})' for k, v in ANIMS.items()) + ' - stove_heat plays with her')
HEAT_DESC = ('The furnace warming round the fire spirit (lamp/fire light with alpha): calm, ignite, burn and settle - '
             'draw after furnace_fire, before fire_spirit; play the state her animation names in heat_for')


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


# ---------------------------------------------------------------- export
def _save(a, path, scale=1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = Image.fromarray(a, 'RGBA')
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    im.save(path, optimize=True)


def _strip(frames):
    return np.concatenate(frames, axis=1)


def _gif(frames, path, scale=4, ms=100, bg=BG, under=None):
    """An animated GIF on a dark warm ground (or over `under` frames), nearest-neighbour scaled."""
    ims = []
    for i, f in enumerate(frames):
        im = Image.new('RGBA', (f.shape[1], f.shape[0]), bg + (255,))
        if under is not None:
            im.alpha_composite(Image.fromarray(under[i % len(under)], 'RGBA'))
        im.alpha_composite(Image.fromarray(f, 'RGBA'))
        ims.append(im.resize((im.width * scale, im.height * scale), Image.NEAREST).convert('RGB'))
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=ms, loop=0)


def _write_set(out, name, frames, fps, anchor, extra=None, under=None):
    """sheet (frames left to right), frame 0, JSON record, 4x preview and a GIF."""
    h, w = frames[0].shape[:2]
    _save(_strip(frames), os.path.join(out, f'{name}_sheet.png'))
    _save(frames[0], os.path.join(out, f'{name}.png'))
    rec = dict(name=name, frames=len(frames), fps=fps, w=w, h=h, sheet_cols=len(frames), anchor=list(anchor),
               sheet=f'{name}_sheet.png', file=f'{name}.png')
    rec.update(extra or {})
    with open(os.path.join(out, f'{name}.json'), 'w') as fh:
        json.dump(rec, fh, indent=1)
    shown = frames if under is None else [_over(under[i % len(under)], f) for i, f in enumerate(frames)]
    preview(shown, scale=4, cols=min(len(frames), 8)).save(os.path.join(out, f'{name}_4x.png'))
    _gif(frames, os.path.join(out, f'{name}.gif'), 4, 1000 // fps, under=under)
    return rec


def _over(a, b):
    im = Image.fromarray(a, 'RGBA').copy()
    im.alpha_composite(Image.fromarray(b, 'RGBA'))
    return np.array(im)


def bug_frames():
    """The little mistberry beetle on its own: walk (4 frames) and charred (4 frames), 18x12."""
    hog = sprite_hog()
    sets = {}
    for state in ('walk', 'flee'):
        fr = []
        for k in range(4):
            F = Frame(18, 12)
            pen = Pen(F, (8, 10), 1.0)
            hog.bug(pen, dict(x=0.0, y=0.4, dir=-1 if state == 'walk' else 1, state=state, step=k))
            fr.append(finish(F.a, F.keep))
        sets['bug_' + ('walk' if state == 'walk' else 'charred')] = fr
    return sets


def _furnace_under(n):
    """furnace_fire frames from the pack (unchanged by this module), to show the heat over."""
    ff = np.array(Image.open(os.path.join(ROOT, 'props', 'room1', 'furnace_fire_sheet.png')).convert('RGBA'))
    return [ff[:, (i % 12) * HEAT_W:(i % 12 + 1) * HEAT_W] for i in range(n)]


def furnace_check(path, picks=(('idle', 0, 'calm'), ('burn', 5, 'burn'), ('curl', 6, 'calm')), scale=3):
    """Room 1's furnace at 3x with her in place: furnace_fire, stove_heat, her, furnace_coals - over
    the room preview (whose old spirit the furnace_fire frame paints out)."""
    room = Image.open(os.path.join(ROOT, 'preview', 'room_1_3x.png')).convert('RGBA').resize((640, 360), Image.NEAREST)
    ff = Image.open(os.path.join(ROOT, 'props', 'room1', 'furnace_fire_sheet.png')).convert('RGBA')
    fc = Image.open(os.path.join(ROOT, 'props', 'room1', 'furnace_coals_sheet.png')).convert('RGBA')
    box = (40, 196, 240, 362)
    tiles = []
    for anim, f, heat in picks:
        im = room.copy()
        k = f % 12
        im.alpha_composite(ff.crop((k * HEAT_W, 0, (k + 1) * HEAT_W, HEAT_H)), HEAT_XY)
        im.alpha_composite(Image.fromarray(heat_frame(heat, f % HEAT_STATES[heat]), 'RGBA'), HEAT_XY)
        n, fn = ANIMS[anim]
        im.alpha_composite(Image.fromarray(sprite_hog().frame(fn(f, n)), 'RGBA'), SCENE_XY)
        im.alpha_composite(fc.crop((k * HEAT_W, 0, (k + 1) * HEAT_W, HEAT_H)), HEAT_XY)
        tiles.append(im.crop(box))
    w, h = tiles[0].size
    out = Image.new('RGBA', (w * len(tiles) + 4 * (len(tiles) - 1), h), (20, 12, 18, 255))
    for i, t in enumerate(tiles):
        out.alpha_composite(t, (i * (w + 4), 0))
    out = out.resize((out.width * scale, out.height * scale), Image.NEAREST)
    out.save(path)
    return out


def contact_sheet(path, all_frames):
    """Every animation, one key frame each, labelled."""
    keys = dict(idle=0, talk=2, happy=3, ignite=12, burn=4, settle=5, curl=6, giggle=1, surprised=4, sleepy=12,
                grumpy=6, worried=2, proud=4, eat_firewood=9, chomp=2, angry=4, spit_fire=16)
    names = list(all_frames)
    cols = 6
    cw, ch = 96, 108
    cv = pixel.Canvas(cols * cw, ((len(names) + cols - 1) // cols) * ch, fill=BG)
    for i, name in enumerate(names):
        fr = all_frames[name][keys.get(name, 0)][15:111, 8:104]
        x, y = (i % cols) * cw, (i // cols) * ch
        cv.blit(_canvas(fr), x, y)
        pixel.text(cv, x + cw // 2 - pixel.text_width(name.upper().replace('_', ' ')) // 2, y + 99,
                   name.upper().replace('_', ' '), 'paper3', script='latin')
    cv.save(path, scale=3)


def _scene_json(anim_counts):
    """Point scene.json's fire_spirit record at her and add the stove_heat record after
    furnace_fire; the file keeps its json.dump(indent=1) form and demo/scene.js follows it."""
    path = os.path.join(ROOT, 'scene.json')
    with open(path) as fh:
        scene = json.load(fh)
    d = 'props/room1/'
    fs = dict(name='fire_spirit', room=1, layer='counter', x=SCENE_XY[0], y=SCENE_XY[1], w=W, h=H, draggable=True,
              desc=DESC, placed_by_default=True, file=d + 'fire_spirit.png', frames=anim_counts['idle'], fps=FPS,
              sheet=d + 'fire_spirit_sheet.png',
              anims={a: dict(frames=n, fps=FPS, sheet=d + f'fire_spirit_{a}_sheet.png') for a, n in anim_counts.items()})
    sh = dict(name='stove_heat', room=1, layer='counter', x=HEAT_XY[0], y=HEAT_XY[1], w=HEAT_W, h=HEAT_H,
              draggable=False, desc=HEAT_DESC, placed_by_default=True, file=d + 'stove_heat.png', heat_for=HEAT_FOR,
              frames=HEAT_STATES['calm'], fps=FPS, sheet=d + 'stove_heat_sheet.png',
              anims={s: dict(frames=n, fps=FPS, sheet=d + f'stove_heat_{s}_sheet.png') for s, n in HEAT_STATES.items()})
    props = [p for p in scene['props'] if p['name'] != 'stove_heat']
    out = []
    for p in props:
        if p['name'] == 'fire_spirit':
            out.append(fs)
        else:
            out.append(p)
        if p['name'] == 'furnace_fire':
            out.append(sh)
    scene['props'] = out
    with open(path, 'w') as fh:
        json.dump(scene, fh, indent=1)
    demo = os.path.join(ROOT, 'demo', 'scene.js')
    if os.path.exists(demo):
        with open(demo, 'w') as fh:
            fh.write('window.SCENE = ' + json.dumps(scene) + ';\n')


def rebuild():
    """Draw everything and write it: ashwood_forest/hedgehog_spirit/ (every animation, the
    furnace heat, the beetle, a contact sheet and a furnace check) and the pack's fire spirit
    (props/room1, props_3x/room1, the fire_spirit GIFs in preview/, scene.json, demo/scene.js)."""
    os.makedirs(OUT, exist_ok=True)
    hog = sprite_hog()
    frames = {name: anim_frames(name, hog) for name in ANIMS}
    heat = {s: heat_frames(s) for s in HEAT_STATES}
    index = dict(name='hedgehog_spirit', native='1 art px = 1 screen px at 640x360', frame=[W, H],
                 anchor=list(ANCHOR), scene_xy=list(SCENE_XY), sits_at=[SCENE_XY[0] + ANCHOR[0], SCENE_XY[1] + ANCHOR[1]],
                 draw='furnace_fire, stove_heat, fire_spirit, furnace_coals', heat_for=HEAT_FOR,
                 anims={}, stove_heat={}, bug={})
    for name, fr in frames.items():
        rec = _write_set(OUT, f'hedgehog_spirit_{name}', fr, FPS, ANCHOR, dict(heat=HEAT_FOR[name]))
        index['anims'][name] = rec['sheet']
    under = _furnace_under(16)
    for s, fr in heat.items():
        rec = _write_set(OUT, f'stove_heat_{s}', fr, FPS, (0, 0), dict(scene_xy=list(HEAT_XY), blend='normal alpha'),
                         under=under)
        index['stove_heat'][s] = rec['sheet']
    for name, fr in bug_frames().items():
        rec = _write_set(OUT, f'hedgehog_spirit_{name}', fr, 12, (8, 10),
                         dict(note='the beetle she singes in spit_fire, on its own for reuse'))
        index['bug'][name] = rec['sheet']
    with open(os.path.join(OUT, 'hedgehog_spirit.json'), 'w') as fh:
        json.dump(index, fh, indent=1)
    contact_sheet(os.path.join(OUT, 'contact_sheet_3x.png'), frames)
    furnace_check(os.path.join(OUT, 'furnace_check_3x.png'))
    # the pack: replace the old flame spirit under its own names, add the new animations and the heat
    for scale, root in ((1, 'props'), (3, 'props_3x')):
        d = os.path.join(ROOT, root, 'room1')
        _save(frames['idle'][0], os.path.join(d, 'fire_spirit.png'), scale)
        _save(_strip(frames['idle']), os.path.join(d, 'fire_spirit_sheet.png'), scale)
        for name, fr in frames.items():
            _save(_strip(fr), os.path.join(d, f'fire_spirit_{name}_sheet.png'), scale)
        _save(heat['calm'][0], os.path.join(d, 'stove_heat.png'), scale)
        _save(_strip(heat['calm']), os.path.join(d, 'stove_heat_sheet.png'), scale)
        for s, fr in heat.items():
            _save(_strip(fr), os.path.join(d, f'stove_heat_{s}_sheet.png'), scale)
    for name, fr in frames.items():                  # the close-up GIFs the build writes to preview/
        ims = [Image.fromarray(f, 'RGBA').resize((W * 5, H * 5), Image.NEAREST) for f in fr]
        ims[0].save(os.path.join(ROOT, 'preview', f'fire_spirit_{name}.gif'), save_all=True, append_images=ims[1:],
                    duration=90, loop=0, disposal=2)
    _scene_json({name: len(fr) for name, fr in frames.items()})
    return frames, heat


if __name__ == '__main__':
    rebuild()
