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
