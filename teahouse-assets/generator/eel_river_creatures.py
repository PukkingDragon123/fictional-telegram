"""The creatures of the Eel River, drawn at full scene resolution (1 art px = 1 screen px).

THE EEL GUARDIAN - the ancient protector of the river. A huge, calm, heavy dragon-like eel rising
out of a deep pool: a broad old face with heavy brow ridges and wise half-lidded gold-green eyes,
tubular nostrils, long drifting barbels and a chin beard, a mane of tattered trailing fins, dull
scarred scales, barnacle crusts on the brow and back, green and brown water weeds hanging from its
jaw and back, and a long string of old prayer beads (worn wood, pale jade, dark river stone, one big
guru bead with a faded red tassel) wrapped twice round its neck. A row of soft glowing spots runs
down its sides. A second coil arches out of the pool behind it; the tail tip curls up in front.
When it turns to you, its neck bends over in an S and it lowers its head toward you and looks down
at you: the head is drawn three-quarter from a little below through a local perspective lens (the
snout near and large, the skull falling away behind, the jaw's underside and the throat in view),
with heavy bony brow shelves over eyes that look straight at you.

THE PLUM-SEED FISH - a bloated, round goldfish whose body is a plum stone: wrinkled and ridged like
a pit, with the stone's seam running round it, plum-red-brown on the back fading to gold on the
belly, with goldfish veils, big shiny eyes and a tiny mouth. It leaps out of the river and hands
you a bundle of plum seeds.

OLD MOSSBACK, THE SHRINE-BEARER - a very old river turtle (a big snapping turtle / river cooter):
a domed carapace of horn scutes with growth rings and a worn, serrated rear edge, algae streaks,
moss tufts, freshwater limpets and old scars; thick folded neck skin, a hooked beak, a gold-brown
eye; front limbs paddling slowly under the surface. A small wooden shrine with a candle, the one the
guardian's keepers light for the river, is lashed to its shell with straw rope. When it bows, the
candle flares and spirit motes rise.

PLUM SEEDS - the special item: a bundle of glossy plum stones tied with a red cord, faintly golden.

How they are drawn
  * Every creature is a hand-placed sculpture: spline centre-lines, lofted cross-sections, sheets
    (fins, veils, weeds) and spheres (beads), all in creature units = scene pixels. A tiny 3D
    renderer (numba point splatting into a z-buffer, two samples per pixel) turns them into
    per-pixel part / normal / surface-coordinate buffers. A light-space depth map gives real cast
    shadows (brow over the eyes, head on the neck, beads and barbels on the skin).
  * Then the painting, the hand-drawn way of the goat-dragon (wyvern.py) and the hedgehog: light
    from the upper left is cut into 4-6 tones of ONE hue-shifted ramp per material, the edges
    between tones are feathered with short strokes that run along the form, cast shadows are flat
    shapes one or two tones down, reflected light from the water lifts the undersides. Every texture
    (scales, belly plates, barnacles, scars, algae film, bead grain, plum-stone wrinkles) lives in
    the surface's own coordinates, so it turns with the creature and never boils.
  * Inner contours are drawn where one part passes in front of another (dark on the shadow side,
    softer on the lit side), then ash_palette.despeckle() removes lone pixels (glints, eye and glow
    pixels are spared) and ash_palette.selout() puts the selective outline round the silhouette.
  * Water is part of each sprite: what is under the surface is drawn tinted toward the deep pool in
    three alpha steps, with a foam collar at the water line, ripple rings, streams and spray.

Output (teahouse-assets/eel_river/creatures/): for every animation a sheet (frames left to right,
wrapping to rows of at most 4096 px), frame 0, a JSON {name, anim, frames, fps, w, h, sheet_cols,
anchor, ...}, a 3x preview of frame 0 and a 3x GIF over a river backdrop; the guardian's dialogue
portraits; the Plum Seeds icons; an overview sheet.

    python3 teahouse-assets/generator/eel_river_creatures.py      # rebuild()
"""
import json
import math
import os
import random

import numba
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

import pixel
import ash_palette as AP
import physics_motion as PM

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'eel_river', 'creatures')

# ---------------------------------------------------------------- colours (dark -> light, hue-shifted)
RIVER_RAMPS = {
    # the guardian's old hide: blue-black in the deep shadow, mossy olive, dull khaki in the light
    'eelhide':  [(13, 19, 23), (20, 30, 33), (29, 43, 44), (40, 58, 55), (54, 75, 66), (71, 93, 78),
                 (92, 112, 92), (118, 134, 110), (150, 162, 134)],
    # throat, lips, belly plates: old ivory and ochre, stained
    'eelbelly': [(38, 32, 34), (62, 54, 50), (92, 82, 68), (124, 112, 88), (156, 144, 108), (188, 176, 134),
                 (218, 208, 168)],
    # the trailing fins: dusky teal membrane going violet at the tips
    'eelfin':   [(16, 26, 32), (25, 40, 46), (37, 57, 60), (53, 77, 75), (74, 100, 92), (100, 124, 110),
                 (132, 152, 132)],
    'finedge':  [(36, 52, 54), (52, 72, 70), (72, 96, 88), (98, 122, 108), (128, 148, 128)],
    # the guardian's weeds: quiet olive-jade
    'galgae':   [(16, 28, 24), (24, 42, 32), (35, 58, 40), (50, 76, 48), (70, 96, 58), (96, 118, 74),
                 (128, 144, 96)],
    # weeds: hair algae and brown kelp
    'algae':    [(14, 28, 20), (22, 44, 26), (36, 66, 32), (58, 90, 38), (88, 116, 46), (124, 144, 60),
                 (166, 176, 84)],
    'kelp':     [(30, 22, 18), (50, 36, 22), (76, 56, 28), (106, 80, 36), (138, 108, 50), (170, 140, 72)],
    # barnacles: chalky lilac-grey
    'barnacle': [(40, 36, 46), (72, 66, 74), (108, 102, 106), (146, 140, 138), (186, 180, 168), (220, 214, 196),
                 (242, 238, 222)],
    # prayer beads: worn dark wood, pale jade, river basalt; the faded red tassel; old gold
    'beadwood': [(30, 16, 14), (52, 28, 20), (80, 44, 28), (112, 66, 38), (146, 92, 52), (180, 124, 72),
                 (208, 158, 100)],
    'jade':     [(18, 40, 38), (30, 62, 54), (48, 90, 72), (74, 120, 92), (108, 152, 116), (150, 186, 148),
                 (196, 220, 186)],
    'basalt':   [(16, 16, 22), (28, 28, 36), (44, 44, 54), (64, 64, 74), (90, 90, 98), (124, 122, 126)],
    'tassel':   [(44, 14, 22), (76, 22, 30), (112, 32, 36), (150, 46, 42), (184, 70, 54), (214, 108, 80)],
    'cord':     [(40, 26, 20), (70, 48, 32), (104, 76, 48), (140, 110, 70), (176, 146, 98)],
    # the guardian's glow and the eye: pale jade-gold light
    'glow':     [(30, 74, 66), (56, 122, 98), (96, 172, 126), (150, 214, 156), (210, 242, 196), (246, 252, 230)],
    'eye':      [(38, 30, 14), (82, 62, 20), (136, 108, 34), (186, 160, 58), (222, 204, 104), (246, 236, 170)],
    # the mouth inside
    'maw':      [(22, 10, 16), (44, 16, 24), (74, 28, 34), (110, 48, 50), (146, 76, 70)],
    # the pool: water seen from above, foam
    'pool':     [(10, 26, 36), (16, 40, 50), (24, 58, 66), (38, 80, 86), (60, 106, 106), (92, 138, 132)],
    'foam':     [(66, 112, 118), (106, 152, 152), (152, 194, 186), (200, 228, 218), (238, 250, 242)],
    # the plum-seed fish: plum stone red-brown going to gold; goldfish veils
    'plum':     [(34, 12, 20), (60, 20, 30), (92, 30, 38), (128, 44, 44), (164, 66, 50), (196, 98, 56),
                 (220, 136, 66), (240, 178, 88), (252, 216, 128)],
    'pit':      [(40, 20, 18), (66, 36, 26), (98, 58, 36), (134, 84, 48), (170, 114, 64), (204, 148, 86),
                 (230, 186, 120)],
    'plumpit':  [(40, 16, 24), (70, 28, 32), (106, 46, 40), (142, 72, 52), (178, 106, 68), (208, 144, 90),
                 (232, 186, 126), (248, 224, 172)],
    'veil':     [(98, 30, 34), (150, 52, 40), (202, 88, 48), (236, 132, 64), (250, 180, 102), (254, 222, 160),
                 (255, 244, 214)],
    'fisheye':  [(14, 10, 20), (30, 22, 40), (54, 40, 70), (88, 70, 110)],
    # old mossback: shell horn, skin, moss, shrine wood, candle
    'shell':    [(24, 22, 18), (40, 36, 26), (60, 54, 36), (84, 76, 48), (112, 100, 62), (144, 128, 80)],
    'turtle':   [(26, 30, 28), (42, 50, 42), (62, 74, 56), (88, 100, 70), (118, 128, 88), (152, 158, 112),
                 (188, 186, 140)],
    'moss':     [(18, 34, 22), (28, 52, 28), (44, 76, 34), (68, 102, 40), (100, 130, 48), (140, 160, 62),
                 (184, 196, 92)],
    'shrine':   [(32, 18, 18), (54, 30, 26), (82, 48, 36), (114, 70, 48), (148, 98, 64), (182, 132, 86)],
    'roof':     [(22, 26, 30), (36, 42, 46), (54, 62, 62), (76, 86, 80), (102, 112, 100)],
    'flame':    [(130, 50, 30), (210, 104, 40), (246, 170, 70), (255, 222, 140), (255, 250, 220)],
    'gold':     [(70, 44, 22), (122, 84, 30), (180, 132, 44), (226, 182, 72), (250, 222, 132), (255, 246, 206)],
}
for _r, _cols in RIVER_RAMPS.items():
    pixel.RAMPS['er_' + _r] = _cols
    for _i, _c in enumerate(_cols):
        pixel.PAL[f'er_{_r}{_i}'] = _c
        pixel.LOOKUP.setdefault(tuple(_c), ('er_' + _r, _i))


def R(name):
    return np.array(RIVER_RAMPS[name], np.uint8)


# ---------------------------------------------------------------- small maths
def _norm(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def smooth01(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def hash2(x, y, s=0.0):
    h = np.sin(np.asarray(x) * 127.1 + np.asarray(y) * 311.7 + s * 74.7) * 43758.5453
    return h - np.floor(h)


def vnoise(x, y, s=0.0):
    """Smooth value noise (used only at low frequency, for shapes - never as per-pixel grain)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = hash2(ix, iy, s), hash2(ix + 1, iy, s)
    c, d = hash2(ix, iy + 1, s), hash2(ix + 1, iy + 1, s)
    return a + (b - a) * ux + (c - a + (a - b - c + d) * ux) * uy


def fbm(x, y, s=0.0, oct=3):
    v, amp, tot = 0.0, 1.0, 0.0
    for o in range(oct):
        v = v + amp * vnoise(x * (2 ** o), y * (2 ** o), s + o * 13.1)
        tot += amp
        amp *= 0.5
    return v / tot


def catmull(pts, n=12, closed=False):
    """Catmull-Rom through hand-placed points (2D or 3D)."""
    P = [np.asarray(p, float) for p in pts]
    P = ([P[-1]] + P + [P[0], P[1]]) if closed else ([2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(P[-2])
    return np.array(out)


def resample(curve, n):
    """n points evenly spaced by arc length along a polyline."""
    c = np.asarray(curve, float)
    seg = np.linalg.norm(np.diff(c, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, c[:, k]) for k in range(c.shape[1])], axis=1), s[-1]


def frames_along(C, up_hint):
    """Tangent / normal / binormal along a curve; the normal is the up_hint (one per point, or one
    for all) made perpendicular to the tangent - so the 'dorsal' side can twist along a body."""
    T = _norm(np.gradient(C, axis=0))
    U = np.broadcast_to(np.asarray(up_hint, float), C.shape)
    N = _norm(U - (U * T).sum(1, keepdims=True) * T)
    B = np.cross(T, N)
    return T, N, B


# ---------------------------------------------------------------- the little renderer
PITCH = math.radians(13)          # the scene is seen from a little above: the pool is a flat ellipse
CP, SP = math.cos(PITCH), math.sin(PITCH)
VIEW = np.array([0.0, SP, CP])    # toward the viewer
LIGHT = _norm([-0.52, 0.68, 0.52])   # upper left, a little in front


class Cloud:
    """Surface samples: position, normal, part id and surface coordinates (u, v) plus two spare
    channels (a, b) a painter can use (e.g. where on a fin, which bead)."""

    def __init__(self):
        self.chunks = []

    def add(self, P, N, part, u, v, a=None, b=None, mask=None):
        shp = np.asarray(P).shape[:-1]
        keep = np.ones(shp, bool) if mask is None else np.broadcast_to(mask, shp)

        def f(q):
            q = np.zeros(shp, np.float32) if q is None else np.asarray(q, np.float32)
            return np.broadcast_to(q, shp)[keep].astype(np.float32)
        P = np.asarray(P, np.float32)[keep]
        self.chunks.append(dict(P=P, N=np.broadcast_to(np.asarray(N, np.float32), shp + (3,))[keep],
                                part=np.full(len(P), part, np.int16), u=f(u), v=f(v), a=f(a), b=f(b)))

    def merged(self):
        return {k: np.concatenate([c[k] for c in self.chunks]) for k in self.chunks[0]}


def grid_normals(P, outward=None, two_sided=False):
    """Normals of a sampled surface P[i, j]; flipped to point away from `outward` (a centre per
    sample) or, for two-sided sheets, toward the viewer."""
    Pu = np.gradient(P, axis=0)
    Pv = np.gradient(P, axis=1)
    N = _norm(np.cross(Pu, Pv))
    if outward is not None:
        flip = ((P - outward) * N).sum(-1) < 0
        N[flip] *= -1
    if two_sided:
        flip = (N @ VIEW) < 0
        N[flip] *= -1
    return N


LENS = [None]     # (centre, distance, y0, y1, strength): a local perspective round the guardian's head


def project(P, zoom, ox, oy):
    """The scene's camera: orthographic, pitched PITCH. When LENS is set, the part of the sculpture
    above world height y0..y1 is drawn through a perspective lens centred on a world point, the way
    an illustrator pushes a looming head: what is nearer grows, what is farther shrinks. The pool
    and everything near the water stay orthographic, so the sprite still sits in the scene."""
    P = np.asarray(P)
    lens = LENS[0]
    if lens is not None:
        c, dist, y0, y1, s, tilt = lens
        w = s * smooth01((P[..., 1] - y0) / (y1 - y0))
        # seen from lower down: the upper body is turned about the lens centre, top away from you
        a = -tilt * w
        ca, sa = np.cos(a), np.sin(a)
        dy, dz = P[..., 1] - c[1], P[..., 2] - c[2]
        P = np.stack([P[..., 0], c[1] + dy * ca - dz * sa, c[2] + dy * sa + dz * ca], -1)
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    X, Y, D = ox + zoom * x, oy - zoom * (y * CP - z * SP), z * CP + y * SP
    if lens is not None:
        cX, cY, cD = ox + zoom * c[0], oy - zoom * (c[1] * CP - c[2] * SP), c[2] * CP + c[1] * SP
        k = dist / np.maximum(dist - (D - cD), 0.4 * dist) * (1 + LENS_AT['mag'])
        k = 1 + w * (k - 1)
        X, Y = cX + (X - cX) * k, cY + (Y - cY) * k
    return X, Y, D


def view_at(P):
    """The direction from world point(s) P toward the eye that sees them (VIEW, or through LENS)."""
    P = np.asarray(P, float)
    lens = LENS[0]
    if lens is None:
        return np.broadcast_to(VIEW, P.shape).copy()
    c, dist, y0, y1, s, tilt = lens
    w = s * smooth01((P[..., 1] - y0) / (y1 - y0))
    el = PITCH - tilt * w
    V = np.stack([np.zeros_like(el), np.sin(el), np.cos(el)], -1)
    cam = np.asarray(c, float) + dist * V
    return _norm(V * (1 - w[..., None]) + _norm(cam - P) * w[..., None])


@numba.njit
def _splat(X, Y, D, W, H, zbuf, ibuf):
    for k in range(X.shape[0]):
        xi = int(math.floor(X[k]))
        yi = int(math.floor(Y[k]))
        if xi < 0 or yi < 0 or xi >= W or yi >= H:
            continue
        if D[k] > zbuf[yi, xi]:
            zbuf[yi, xi] = D[k]
            ibuf[yi, xi] = k


class Buffers:
    """What the renderer hands the painter, one entry per pixel (idx -1 = empty)."""

    def __init__(self, cloud, idx, depth, W, H):
        self.W, self.H, self.idx, self.depth = W, H, idx, depth
        self.m = idx >= 0
        ii = np.where(self.m, idx, 0)
        for k, arr in cloud.items():
            val = arr[ii]
            if arr.ndim == 1:
                val = np.where(self.m, val, 0)
            else:
                val = np.where(self.m[..., None], val, 0)
            setattr(self, k, val)
        self.part = np.where(self.m, self.part, -1)
        self.shadow = np.zeros((H, W), bool)

    def of(self, *parts):
        out = np.zeros((self.H, self.W), bool)
        for p in parts:
            out |= self.part == p
        return out


def render(cloud, W, H, zoom, ox, oy, ss=2, thin=(), shadows=True, shadow_bias=2.4):
    """Splat the cloud at ss samples per pixel, keep the nearest, and come down to pixels: a pixel
    is covered when at least half its samples are (any sample for thin parts: barbels, cords)."""
    C = cloud.merged()
    X, Y, D = project(C['P'], zoom * ss, ox * ss, oy * ss)
    zb = np.full((H * ss, W * ss), -1e9, np.float64)
    ib = np.full((H * ss, W * ss), -1, np.int64)
    _splat(X.astype(np.float64), Y.astype(np.float64), D.astype(np.float64), W * ss, H * ss, zb, ib)
    zb4 = zb.reshape(H, ss, W, ss).transpose(0, 2, 1, 3).reshape(H, W, ss * ss)
    ib4 = ib.reshape(H, ss, W, ss).transpose(0, 2, 1, 3).reshape(H, W, ss * ss)
    cov = (ib4 >= 0).sum(-1)
    best = zb4.argmax(-1)
    idx = np.take_along_axis(ib4, best[..., None], -1)[..., 0]
    depth = np.take_along_axis(zb4, best[..., None], -1)[..., 0]
    part = np.where(idx >= 0, C['part'][np.where(idx >= 0, idx, 0)], -1)
    is_thin = np.isin(part, list(thin)) if thin else np.zeros_like(cov, bool)
    ok = (cov * 2 >= ss * ss) | ((cov >= 1) & is_thin)
    idx = np.where(ok, idx, -1)
    buf = Buffers(C, idx, np.where(ok, depth, -1e9), W, H)
    if shadows:
        buf.shadow = shadow_map(C, buf, zoom, shadow_bias)
    return buf


def shadow_map(C, buf, zoom, bias):
    """Which visible points the light cannot see (a depth map rendered from the light)."""
    Lz = LIGHT
    Lx = _norm(np.cross([0.0, 1.0, 0.0], Lz))
    Ly = np.cross(Lz, Lx)
    s = zoom * 2.0
    P = C['P'].astype(np.float64)
    a, b, d = P @ Lx * s, -(P @ Ly) * s, P @ Lz
    a0, b0 = a.min() - 2, b.min() - 2
    Wl, Hl = int(a.max() - a0) + 4, int(b.max() - b0) + 4
    zb = np.full((Hl, Wl), -1e9)
    ib = np.full((Hl, Wl), -1, np.int64)
    _splat(a - a0, b - b0, d, Wl, Hl, zb, ib)
    zb = ndi.maximum_filter(zb, 2)            # close pin-holes between samples
    V = buf.P[buf.m].astype(np.float64)
    va, vb, vd = V @ Lx * s - a0, -(V @ Ly) * s - b0, V @ Lz
    ai = np.clip(va.astype(int), 0, Wl - 1)
    bi = np.clip(vb.astype(int), 0, Hl - 1)
    nl = np.clip(buf.N[buf.m] @ LIGHT, 0, 1)
    out = np.zeros((buf.H, buf.W), bool)
    out[buf.m] = zb[bi, ai] > vd + bias + 3.0 * (1 - nl)
    out = ndi.binary_opening(out, np.ones((2, 2), bool)) | (out & ndi.binary_erosion(out, iterations=1))
    out = ndi.binary_closing(out, np.ones((2, 2), bool)) & buf.m
    return out


# ---------------------------------------------------------------- surfaces
def tube(cloud, C, R, dorsal, part, zoom, flat=None, u0=0.0, dens=1.5, ccap=False):
    """A body along centre-line C (n,3) with radius R(n), its cross-section measured from the
    dorsal direction (per point): u = arc length, v = angle from the back (0 dorsal, pi belly).
    flat (n): lateral squash (1 = round)."""
    C = np.asarray(C, float)
    T, Nn, B = frames_along(C, dorsal)
    seg = np.linalg.norm(np.diff(C, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)] + u0
    L = s[-1] - s[0]
    nu = max(8, int(L * zoom * dens * 2))
    nv = max(12, int(2 * math.pi * float(np.max(R)) * zoom * dens * 2))
    t = np.linspace(0, len(C) - 1, nu)
    k = np.clip(t.astype(int), 0, len(C) - 2)
    f = (t - k)[:, None]
    lerp = lambda A: A[k] * (1 - f) + A[k + 1] * f if A.ndim == 2 else A[k] * (1 - f[:, 0]) + A[k + 1] * f[:, 0]
    Cc, Tc, Nc, Bc = lerp(C), _norm(lerp(T)), _norm(lerp(Nn)), _norm(lerp(B))
    Rc, sc = lerp(np.asarray(R, float)), lerp(s)
    fl = lerp(np.asarray(flat, float)) if flat is not None else np.ones(nu)
    th = np.linspace(-math.pi, math.pi, nv, endpoint=False)
    ct, st = np.cos(th)[None, :], np.sin(th)[None, :]
    P = Cc[:, None, :] + Rc[:, None, None] * (ct[..., None] * Nc[:, None, :] + (st * fl[:, None])[..., None] * Bc[:, None, :])
    N = grid_normals(P, outward=Cc[:, None, :])
    u = np.broadcast_to(sc[:, None], (nu, nv))
    v = np.broadcast_to(th[None, :], (nu, nv))
    rr = np.broadcast_to(Rc[:, None], (nu, nv))
    cloud.add(P, N, part, u, v, a=rr)
    return dict(C=Cc, T=Tc, N=Nc, B=Bc, R=Rc, s=sc)


def sphere(cloud, c, r, part, zoom, axis=(0, 1, 0), squash=1.0, tag=0.0, dens=1.6):
    """A sphere (a bead): u = latitude along `axis` (the string hole), v = longitude; b = tag."""
    n = max(10, int(2 * math.pi * r * zoom * dens * 2))
    lat = np.linspace(-math.pi / 2, math.pi / 2, n // 2)
    lon = np.linspace(-math.pi, math.pi, n, endpoint=False)
    A = _norm(axis)
    E1 = _norm(np.cross(A, [0.3, 0.2, 0.93] if abs(A[2]) < 0.9 else [1.0, 0, 0]))
    E2 = np.cross(A, E1)
    cl, sl = np.cos(lat)[:, None], np.sin(lat)[:, None]
    P = (np.asarray(c, float)[None, None, :] + r * (sl[..., None] * A * squash
                                                     + (cl * np.cos(lon)[None, :])[..., None] * E1
                                                     + (cl * np.sin(lon)[None, :])[..., None] * E2))
    N = grid_normals(P, outward=np.asarray(c, float)[None, None, :])
    cloud.add(P, N, part, np.broadcast_to(lat[:, None], P.shape[:2]), np.broadcast_to(lon[None, :], P.shape[:2]),
              a=r, b=tag)


def sheet(cloud, base, out, length, part, zoom, wave=None, nt=None, edge=None, u_tag=None, a_tag=0.0, dens=1.5):
    """A fin / veil / weed ribbon: from the attachment curve `base` (n,3) along unit directions
    `out` (n,3) for `length` (n): P = base + t*length*out (+ wave(s, t) displacement). u = s (0..1
    along the base), v = t (0..1 out to the edge); edge(s) trims the far edge (ragged fins)."""
    base, out = np.asarray(base, float), _norm(np.asarray(out, float))
    length = np.asarray(length, float)
    Lb = np.linalg.norm(np.diff(base, axis=0), axis=1).sum()
    ns = max(6, int(Lb * zoom * dens * 2))
    nt = nt or max(6, int(float(length.max()) * zoom * dens * 2))
    sb = np.linspace(0, 1, len(base))
    s = np.linspace(0, 1, ns)
    B = np.stack([np.interp(s, sb, base[:, k]) for k in range(3)], 1)
    O = _norm(np.stack([np.interp(s, sb, out[:, k]) for k in range(3)], 1))
    Ln = np.interp(s, sb, length)
    if edge is not None:
        Ln = Ln * edge(s)
    t = np.linspace(0, 1, nt)
    P = B[:, None, :] + (t[None, :, None] * Ln[:, None, None]) * O[:, None, :]
    if wave is not None:
        P = P + wave(s[:, None], t[None, :], P)
    N = grid_normals(P, two_sided=True)
    u = np.broadcast_to(s[:, None], (ns, nt))
    v = np.broadcast_to(t[None, :], (ns, nt))
    cloud.add(P, N, part, u, v, a=np.broadcast_to((Ln * 0 + a_tag)[:, None], (ns, nt)),
              b=np.broadcast_to(Ln[:, None], (ns, nt)))
    return P


def strand(cloud, pts, r0, r1, part, zoom, tag=0.0, dens=1.6):
    """A thin tapering tube along a 3D polyline (barbel, weed filament, cord, tassel thread)."""
    C, L = resample(catmull(pts, 8), max(4, int(sum(np.linalg.norm(np.diff(np.asarray(pts, float), axis=0), axis=1)) * zoom * dens * 2)))
    n = len(C)
    T = _norm(np.gradient(C, axis=0))
    ref = np.where(np.abs(T[:, 1:2]) > 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]])
    Nn = _norm(np.cross(T, ref))
    B = np.cross(T, Nn)
    rr = np.linspace(r0, r1, n)
    nv = max(6, int(2 * math.pi * r0 * zoom * dens * 2))
    th = np.linspace(-math.pi, math.pi, nv, endpoint=False)
    P = C[:, None, :] + rr[:, None, None] * (np.cos(th)[None, :, None] * Nn[:, None, :] + np.sin(th)[None, :, None] * B[:, None, :])
    N = grid_normals(P, outward=C[:, None, :])
    u = np.broadcast_to(np.linspace(0, 1, n)[:, None], (n, nv))
    cloud.add(P, N, part, u, np.broadcast_to(th[None, :], (n, nv)), a=L, b=tag)
    return C


def prof(pts):
    """A smooth profile through hand-placed (x, value) points."""
    c = catmull(pts, 10)
    order = np.argsort(c[:, 0])
    xs, ys = c[order, 0], c[order, 1]
    return lambda x: np.interp(x, xs, ys)


# ================================================================ THE EEL GUARDIAN
GW, GH = 320, 320
GOX, GOY = 150, 282            # world origin = the water line under the neck (the anchor), in frame pixels
G_CROP = (5, 46, 320, 320)     # the published frame: 315 x 274, anchor (145, 236)
(P_NECK, P_COIL, P_TAIL, P_HEAD, P_JAW, P_MAW, P_NOSE, P_BARBEL, P_CREST, P_MANE, P_TAILFIN, P_ALGAE,
 P_KELP, P_BEAD, P_CORD, P_TASSEL, P_KNOT, P_BROW) = range(1, 19)
THIN = (P_BARBEL, P_ALGAE, P_CORD, P_TASSEL)
BODY = (P_NECK, P_COIL, P_TAIL)

# the head, drawn in its own frame: x forward (snout tip at +42.5), y up, z to the side; the mouth line
# runs between the upper head and the lower jaw
H_TOP = prof([(-30, 11), (-22, 15), (-12, 18), (-2, 19.5), (5, 19.6), (11, 18.2), (16, 15.2), (23, 12.5), (31, 10.8),
              (39, 9.4), (46, 8), (53, 6)])
H_MOUTH = prof([(-30, -7.5), (-11, -9), (-2, -8), (10, -6), (22, -4), (34, -2.4), (45, -1.2), (53, -0.6)])
H_BOT = prof([(-30, -22), (-16, -23), (-4, -22), (8, -19), (20, -14.5), (31, -11), (39, -8.8), (46, -6.8),
              (53, -3.8)])
H_W = prof([(-30, 21), (-20, 24.5), (-10, 26), (0, 25.8), (7, 24.4), (13, 21.6), (19, 18.2), (25, 15.4), (31, 13.4),
            (37, 12.4), (43, 11.8), (49, 10.9), (53, 9.0)])
EYE_X = 16.5
EYE_DIR = (0.74, 0.42, 0.53)           # the eyes look forward and out, from under the brow
HINGE = (-10.0, -7.0)
SNOUT = 53.5
MUZZLE_N = 3.6


def _tipf(x):
    """Round the blunt snout and the back of the skull."""
    f = np.ones_like(x)
    f = np.where(x > SNOUT - 10, np.sqrt(np.clip(1 - ((x - SNOUT + 10) / 10.0) ** 2, 0, 1)), f)
    f = np.where(x < -22, np.sqrt(np.clip(1 - ((x + 22) / 8.2) ** 2, 0, 1)), f)
    return f


def head_section(x, phi, lower):
    """Local (y, z) of the head surface at x and section angle phi (upper head 0..pi over the top,
    lower jaw pi..2pi under the chin)."""
    tf = _tipf(x)
    ym = H_MOUTH(x)
    c, s = np.cos(phi), np.sin(phi)
    if not lower:
        n = np.interp(x, [8, 24], [2.5, MUZZLE_N])                   # the muzzle is boxier: a flat bridge, flat sides
        nar = np.interp(x, [8, 24], [0.2, 0.3])
        w, h = H_W(x) * tf, (H_TOP(x) - ym) * tf
        z = w * np.sign(c) * np.abs(c) ** (2 / n) * (1 - nar * np.abs(s) ** 2)
        y = ym + h * np.abs(s) ** (2 / n)
    else:
        n = 2.3
        jowl = 2.0 * np.exp(-((x + 6) / 10.0) ** 2)
        w, h = (H_W(x) * 0.88 + jowl) * tf, (ym - H_BOT(x)) * tf
        z = w * np.sign(c) * np.abs(c) ** (2 / n)
        y = ym - h * np.abs(s) ** (2 / n)
    return y, z


def eye_centre(side):
    phi = np.linspace(0.05, math.pi - 0.05, 400)
    y, z = head_section(np.full_like(phi, EYE_X), phi, False)
    d = np.array(EYE_DIR) * [1, 1, side]
    k = np.argmax(y * d[1] + z * d[2])
    return np.array([EYE_X, y[k] - 0.6, z[k] - 0.9 * side])


_EYE_C = {}


def eye_c(side):
    if side not in _EYE_C:
        _EYE_C[side] = eye_centre(side)
    return _EYE_C[side]


# the head's bony landmarks (head units): brow shelf, cheekbone, socket
BROW = dict(dx=-2.0, dy=4.0, dz=-2.0, amp=3.0, fwd=6.0, back=13.0, r2=17.0)
BROW_PTS = [(8.0, 2.4, 0.74), (2.5, 5.4, 0.9), (-4.0, 6.0, 0.97), (-12.0, 5.0, 0.92), (-21.0, 3.0, 0.78)]
BROW_R = [1.4, 2.7, 3.0, 2.5, 1.5]
CHEEK = dict(dx=-9.0, dy=-7.0, dz=3.0, amp=4.2, wx=6.5, r2=20.0)


def head_bumps(x, y, z, upper):
    """The skull's landmarks: a heavy bony brow shelf over each eye that sweeps back toward the
    crown, cheekbones below and behind the eyes, a flat forehead between the brows, the stop where
    the muzzle starts, a low ridge down the muzzle, nostril swellings, deep eye sockets, bony knobs
    and a low crest on the crown; under the jaw, the jowls and a chin knob."""
    az = np.abs(z)
    amp = np.zeros_like(x)
    if upper:
        top = np.clip((y - H_MOUTH(x) - 6) / 8, 0, 1)
        amp += top * 2.0 * np.exp(-((x - 8.5) / 7.0) ** 2 - ((az - 14.0) / 5.5) ** 2)            # the brow's root
        amp -= top * 2.6 * np.exp(-(z / 7.0) ** 2) * np.exp(-((x - 6) / 11.0) ** 2)              # flat forehead between
        amp -= top * 1.6 * np.exp(-((x - 21.5) / 3.5) ** 2) * np.exp(-(z / 8.0) ** 2)            # the stop
        amp += top * 1.3 * np.exp(-(z / 2.6) ** 2) * smooth01((x - 23) / 4) * smooth01((47 - x) / 4)   # muzzle ridge
        for side in (1, -1):
            e = eye_c(side)
            bx, by, bz = e[0] + BROW['dx'], e[1] + BROW['dy'], e[2] + BROW['dz'] * side
            along = (x - bx) / np.where(x > bx, BROW['fwd'], BROW['back'])
            amp += BROW['amp'] * np.exp(-along ** 2 - ((y - by) ** 2 + (z - bz) ** 2) / BROW['r2'])
            cx_, cy_, cz_ = e[0] + CHEEK['dx'], e[1] + CHEEK['dy'], e[2] + CHEEK['dz'] * side
            amp += CHEEK['amp'] * np.exp(-((x - cx_) / CHEEK['wx']) ** 2 - ((y - cy_) ** 2 + (z - cz_) ** 2) / CHEEK['r2'])
            d2 = (x - e[0]) ** 2 + (y - e[1]) ** 2 + (z - e[2]) ** 2
            amp += 1.4 * np.exp(-d2 / 12.0) - 2.6 * np.exp(-d2 / 48.0)                          # eyeball in a deep socket
        for kx, kz, ka in ((2.5, 18.5, 1.7), (-4.5, 19.5, 1.5), (-11, 18, 1.2)):
            amp += top * ka * np.exp(-((x - kx) ** 2 + (az - kz) ** 2) / 5.5)                    # bony knobs
        amp += top * 1.8 * np.exp(-(z / 4.5) ** 2) * smooth01((x + 24) / 8) * smooth01((0 - x) / 8)   # crown crest
        amp += top * 1.3 * np.exp(-((x - 47) ** 2 + (az - 6.5) ** 2) / 8.0)                      # low nostril swellings
    else:
        amp += 1.4 * np.exp(-((x - 42) / 5) ** 2) * np.exp(-(z / 6) ** 2)                        # chin knob
        amp += 2.2 * np.exp(-((x + 4) / 9) ** 2) * np.exp(-((az - 22) / 6) ** 2)                 # jowls
    return amp


class Pose(dict):
    """yaw 0 = three-quarter (looking left), 1 = facing you; lid 0 shut .. 0.5 half .. 1 open;
    jaw 0..1; t = animation phase (0..1, loops); rise = how far the body is lifted out (px, 0 = up);
    look = (dx, dy) of the pupils; sway = how much things drift."""

    def __init__(self, **kw):
        super().__init__(yaw=0.0, lid=0.45, jaw=0.0, t=0.0, rise=0.0, look=(0.0, 0.0), sway=1.0, pitch=0.0,
                         drift=1.0, glow=0.5, tail=0.0, wet=0.0, breath=0.0)
        self.update(kw)


# where the head goes when the guardian turns to you: it bends its neck over and lowers its head
# toward you, nose down, a little off-centre, tilted, and looks down at you
FACE = dict(psi=-19.0, beta=29.0, roll=-8.0, top=(-6.0, 178.0, 40.0))


FACE_NECK = dict(pts=[(2, 36, 2), (11, 78, 4), (14, 120, 2)], back=18.0, up=12.0)


def face_amt(p):
    return float(smooth01(p['yaw']))


def head_frame(p):
    """World placement of the head frame: origin O, forward F, up U, side L (local +z)."""
    s = face_amt(p)
    psi = math.radians(-60 + (FACE['psi'] + 60) * s)
    beta = math.radians(6 + (FACE['beta'] - 6) * s + p['pitch'])
    F = np.array([math.sin(psi) * math.cos(beta), -math.sin(beta), math.cos(psi) * math.cos(beta)])
    U = _norm(np.array([0, 1.0, 0]) - F[1] * F)
    L = np.cross(U, F)
    rl = math.radians(FACE['roll'] * s)
    U, L = U * math.cos(rl) + L * math.sin(rl), L * math.cos(rl) - U * math.sin(rl)
    neck_top = np.array([-14.0, 176.0, 14.0]) * (1 - s) + np.array(FACE['top']) * s + np.array([0, p['breath'], 0])
    O = neck_top + 20 * F + 8 * U
    return O, F, U, L


HS = 1.22                       # head units -> scene pixels


# the skull is lofted short and broad, then drawn out ahead of the eyes into a long tapered dragon
# snout: lengthened by SNOUT_K, narrowing and flattening toward the tip (everything riding on the
# head - nostrils, barbel roots, lips - goes through this, so it all follows)
SNOUT_X0, SNOUT_K = 19.0, 0.17
SNOUT_W, SNOUT_H = 0.42, 0.1


def _snout_taper(x):
    q = smooth01((x - SNOUT_X0) / (SNOUT - SNOUT_X0))
    return 1 - SNOUT_W * q, 1 - SNOUT_H * q


def to_world(fr, x, y, z):
    O, F, U, L = fr
    x = np.asarray(x, float)
    wz, hy_ = _snout_taper(x)
    xs = np.where(x > SNOUT_X0, SNOUT_X0 + (x - SNOUT_X0) * (1 + SNOUT_K), x)
    y, z = np.asarray(y, float) * hy_, np.asarray(z, float) * wz
    return O + HS * (xs[..., None] * F + y[..., None] * U + z[..., None] * L)


def to_local(fr, P):
    O, F, U, L = fr
    d = P - O
    xs, y, z = d @ F / HS, d @ U / HS, d @ L / HS
    x = np.where(xs > SNOUT_X0, SNOUT_X0 + (xs - SNOUT_X0) / (1 + SNOUT_K), xs)
    wz, hy_ = _snout_taper(x)
    return x, y / hy_, z / wz


def build_head(cl, fr, p, zoom, dens=1.6):
    nx = int(84 * zoom * dens * 2 * HS)
    nphi = int(170 * zoom * dens * 2 * HS / 2)
    x = np.linspace(-30, SNOUT, nx)[:, None]
    ja = math.radians(16) * p['jaw']
    hx, hy = HINGE
    for lower in (False, True):
        phi = np.linspace(0, math.pi, nphi)[None, :] + (math.pi if lower else 0)
        X = np.broadcast_to(x, (nx, nphi)).copy()
        y, z = head_section(X, phi, lower)
        yc = H_MOUTH(X)
        amp = head_bumps(X, y, z, not lower)
        dy, dz = y - yc, z
        ln = np.sqrt(dy * dy + dz * dz) + 1e-6
        y = y + amp * dy / ln
        z = z + amp * dz / ln
        if lower and ja:                                       # the lower jaw swings down round the hinge
            ca, sa = math.cos(-ja), math.sin(-ja)
            X, y = hx + (X - hx) * ca - (y - hy) * sa, hy + (X - hx) * sa + (y - hy) * ca
        P = to_world(fr, X, y, z)
        ctr = to_world(fr, X, yc, np.zeros_like(X))
        N = grid_normals(P, outward=ctr)
        cl.add(P, N, P_JAW if lower else P_HEAD, X, phi, a=z)
    # inside of the mouth: the palate and the floor of the jaw (only seen when it opens)
    if p['jaw'] > 0.02:
        xs = np.linspace(-8, SNOUT - 1.5, int(60 * zoom * 3))[:, None]
        zs = np.linspace(-1, 1, int(50 * zoom * 3))[None, :]
        Xm = np.broadcast_to(xs, (xs.shape[0], zs.shape[1]))
        for lower in (False, True):
            ym = H_MOUTH(Xm) + (0.4 if not lower else -0.4)
            w = H_W(Xm) * _tipf(Xm) * (0.9 if not lower else 0.86)
            Z = zs * w
            Y = ym + (1.5 if not lower else -1.2) * (1 - zs ** 2)
            Xq = Xm
            if lower:
                ca, sa = math.cos(-ja), math.sin(-ja)
                Xq, Y = hx + (Xm - hx) * ca - (Y - hy) * sa, hy + (Xm - hx) * sa + (Y - hy) * ca
            P = to_world(fr, Xq, Y, Z)
            N = np.broadcast_to(fr[2] * (-1 if not lower else 1), P.shape)
            cl.add(P, N, P_MAW, Xm, zs + 0 * Xm, a=1.0 if lower else 0.0)
    # the brow shelves: heavy bony ridges over the eyes, sweeping back toward the crown
    for side in (1, -1):
        e = eye_c(side)
        pts = np.array([[e[0] + dx, e[1] + dy, e[2] * kz] for dx, dy, kz in BROW_PTS])
        C = to_world(fr, pts[:, 0], pts[:, 1], pts[:, 2])
        C = catmull(list(C), 8)
        t = np.linspace(0, 1, len(C))
        R_ = np.interp(t, np.linspace(0, 1, len(BROW_R)), BROW_R) * HS
        tube(cl, C, R_, np.tile(fr[2], (len(C), 1)), P_BROW, zoom, flat=np.full(len(C), 0.8), dens=dens)


def neck_curve(p, fr):
    O, F, U, L = fr
    Fh = _norm(F * [1, 0, 1])
    q2 = O - 20 * F - 9 * U
    q1 = q2 - np.array([0, 30.0, 0]) - 12 * Fh
    pts = [(8, -64, -16), (3, -26, -6), (0, 0, 0), (-5, 34, 6), (-15, 72, 10), (-20, 104, 12), q1, q2]
    s = face_amt(p)
    if s > 0:
        # facing: the neck leans back as it rises, arches over and comes down into the back of the
        # skull (an S: the throat bows toward you low down, the nape rounds over the top)
        q1f = q2 - FACE_NECK['back'] * F + FACE_NECK['up'] * U
        face = [(8, -64, -16), (3, -26, -6), (0, 0, 0)] + [tuple(q) for q in FACE_NECK['pts']] + [q1f, q2]
        pts = [np.asarray(a, float) * (1 - s) + np.asarray(b, float) * s for a, b in zip(pts, face)]
    C = catmull([np.asarray(q, float) for q in pts], 14)
    t = np.linspace(0, 1, len(C))
    R = np.interp(t, np.linspace(0, 1, 8), [27, 28.5, 29, 27.5, 26, 24.5, 23, 22])
    D0 = _norm([0.55, 0.0, -0.85])
    D1 = _norm(-Fh + 0.25 * np.array([0, 1.0, 0]))
    w = smooth01((t - 0.35) / 0.65)[:, None]
    dors = _norm(D0 * (1 - w) + D1 * w)
    if s > 0:                                   # facing: the nape continues the top of the skull
        w2 = smooth01((t - 0.78) / 0.22)[:, None]
        dors = _norm(dors * (1 - s * w2) + _norm(U - 0.3 * F) * s * w2)
    return C, R, dors


COIL_PTS = [(54, -44, -46), (60, -8, -56), (70, 28, -64), (92, 56, -68), (117, 46, -66), (132, 12, -60), (139, -30, -52)]
TAIL_PTS = [(-56, -34, 30), (-62, -4, 36), (-70, 20, 40), (-82, 38, 40), (-89, 51, 36), (-84, 61, 32), (-75, 62, 30)]


def tail_curve(p):
    """The tail tip curls out of the pool in front; p['tail'] (0..1 loop) uncurls it a little."""
    k = 0.5 - 0.5 * math.cos(2 * math.pi * p['tail'])
    pts = []
    for i, (x, y, z) in enumerate(TAIL_PTS):
        f = max(0, i - 2) / 4.0
        pts.append((x - 4 * k * f, y + 3 * k * f * f, z + 2 * k * f))
    C = catmull(pts, 12)
    t = np.linspace(0, 1, len(C))
    R = 10.5 * (1 - t) ** 0.9 + 1.4
    ctr = np.array([-76, 44, 36.0])
    dors = _norm(C - ctr)
    return C, R, dors


def ragged(seed, teeth=5, depth=0.22, notch=0.3):
    """A tattered fin edge: lobes between the rays, a few deep old tears."""
    rng = random.Random(seed)
    tears = [(rng.uniform(0.1, 0.9), rng.uniform(0.03, 0.06), rng.uniform(0.2, notch)) for _ in range(2)]
    ph = rng.uniform(0, 1)

    def f(s):
        e = 1 - depth * np.abs(np.sin(math.pi * (s * teeth + ph))) ** 0.6
        for c, w, d in tears:
            e = e - d * np.exp(-((s - c) / w) ** 2)
        return np.clip(e, 0.25, 1)
    return f


CALM = 0.6                     # how far the soft parts drift: an old, unhurried creature


def build_soft(cl, p, fr, neck, zoom):
    """Crest, mane, barbels, weeds - everything that drifts in the current."""
    O, F, U, L = fr
    T = 2 * math.pi * p['t']
    sw = p['sway'] * CALM                              # everything drifts slowly, a little
    down = np.array([0, -1.0, 0])
    cur = np.array([1.0, 0, -0.25])                    # the river runs left to right, a little away
    # -- the crest along the back of the neck, swept back
    C, Rn, dors = neck['C'], neck['R'], neck['dors']
    Tn = _norm(np.gradient(C, axis=0))
    i0 = np.searchsorted(C[:, 1], -4)
    i1 = len(C) - 6
    base = C[i0:i1] + (Rn[i0:i1, None] - 1.2) * dors[i0:i1]
    out = _norm(dors[i0:i1] - 0.75 * Tn[i0:i1])
    ln = 9 + 7 * np.linspace(0, 1, len(base)) ** 1.5
    wave = lambda s, t, P: (np.sin(T + s * 9.0)[..., None] * (1.2 * sw * t ** 1.5)[..., None] * L[None, None, :])
    sheet(cl, base, out, ln, P_CREST, zoom, wave=wave, edge=ragged(3, teeth=4, depth=0.08, notch=0.12))
    # -- the crest over the back of the skull, streaming back
    xs = np.linspace(-6, -28, 10)
    base = to_world(fr, xs, H_TOP(xs) + 0.5, np.zeros_like(xs))
    ang = np.linspace(0.7, 0.3, len(xs))
    out = _norm(np.cos(ang)[:, None] * -F + np.sin(ang)[:, None] * U)
    ln = np.interp(xs, [-28, -18, -6], [26, 30, 14])
    wave = lambda s, t, P: ((np.sin(T + 1.3 + s * 6.0) * 2.0 * sw * t ** 1.6)[..., None] * L[None, None, :]
                            + (8.0 * t ** 2)[..., None] * down[None, None, :])
    sheet(cl, base, out, ln, P_CREST, zoom, wave=wave, edge=ragged(7, teeth=3, depth=0.08, notch=0.1), a_tag=1.0)
    # -- brow fins: a pair of soft swept-back fins from the brow ridges, lying back and trailing
    for side in (1, -1):
        xs = np.linspace(9, -8, 8)
        zs = side * np.interp(xs, [-8, 9], [17.5, 14.5])
        base = to_world(fr, xs, H_TOP(xs) + 1.5, zs)
        f = np.linspace(0, 1, len(xs))[:, None]
        out = _norm(-(0.8 + 0.2 * f) * F + (0.4 - 0.2 * f) * U + side * 0.45 * L)
        ln = np.interp(xs, [-8, 0, 9], [34, 28, 12])
        ph = T + 0.6 + side * 0.8
        wave = (lambda ph: lambda s, t, P: ((np.sin(ph + s * 4.0) * 1.6 * sw * t ** 1.5)[..., None] * L[None, None, :]
                                           + (3.0 * t ** 2)[..., None] * (-F)[None, None, :]
                                           + (5.0 * t ** 2)[..., None] * down[None, None, :]))(ph)
        sheet(cl, base, out, ln, P_CREST, zoom, wave=wave, edge=ragged(17 + (side > 0), teeth=2, depth=0.08, notch=0.1),
              a_tag=0.8)
    # -- the mane: three broad tattered lobes behind each cheek, fanning back and out, trailing
    for side in (1, -1):
        for k, (x0, y0, x1, y1, oy, lnk) in enumerate(((-3, 15, -9, 1, 0.5, 30), (-7, 6, -14, -11, 0.0, 38),
                                                         (-10, -4, -16, -20, -0.5, 32))):
            n = 8
            xs, ys = np.linspace(x0, x1, n), np.linspace(y0, y1, n)
            zs = side * (H_W(xs) - 3.0)
            base = to_world(fr, xs, ys, zs)
            f = np.linspace(1, -1, n)[:, None]
            out = _norm(-0.62 * F + (oy + 0.3 * f) * U + side * 0.78 * L)
            ph = T + side * 0.9 + k * 1.7
            wave = (lambda ph: lambda s, t, P: ((np.sin(ph + s * 3.0 - t * 2.0) * 2.6 * sw * t ** 1.3)[..., None] * L[None, None, :] * side
                                               + (6.0 * t ** 2)[..., None] * down[None, None, :]
                                               + (3.0 * t ** 2 * p['drift'])[..., None] * cur[None, None, :]))(ph)
            sheet(cl, base, out, np.full(n, lnk) * (1 - 0.18 * np.abs(f[:, 0]) ** 2), P_MANE, zoom, wave=wave,
                  edge=ragged(11 + k * 5 + (side > 0) * 31, teeth=3, depth=0.07, notch=0.1), a_tag=k)
    fs = face_amt(p)                                   # facing you, they hang more, not across the throat
    # -- barbels: the long pair from the upper lip, a short fine pair from the mouth corners; long
    # and thin, they stream out and back past the cheeks like silk ribbons, a slow wave running
    # down them, sagging gently and turning up at the tips, drifting a little downstream
    for side in (1, -1):
        sd = side
        for kind, root, first, n, seg, r0 in (('long', (45.0, -0.4, 9.6), (-1.5, -5.0, 3.0), 13, 9.0, 0.9),):
            x, y, z = root
            P0 = to_world(fr, np.array([x]), np.array([y]), np.array([z * sd]))[0]
            P1 = to_world(fr, np.array([x + first[0]]), np.array([y + first[1]]), np.array([(z + first[2]) * sd]))[0]
            pts = [P0, P1]
            d = _norm(P1 - P0)
            out_ = sd * L
            for j in range(n):
                f = (j + 1) / n
                ph = T + sd * 1.1 + j * 0.55 + (kind == 'corner') * 2.0
                swing = np.array([math.sin(ph) * 1.3, 0.0, math.cos(ph * 0.9) * 1.0]) * sw * (0.3 + f)
                if kind == 'long':
                    g = 0.2 + 0.12 * f + 0.14 * fs                         # sags gently as it goes
                    s_curve = out_ * 0.3 * (1 - 0.6 * fs) * math.cos(math.pi * f * 1.6) - F * 0.35 * (1 - 0.5 * fs)
                    curl = (-out_ * 0.45 + F * 0.3) * float(smooth01((f - 0.62) / 0.38))
                    d = _norm(d * (1 - g) + down * g + s_curve * 0.35 + curl * 0.4 + cur * 0.1 * p['drift'] + swing * 0.05)
                else:
                    d = _norm(d * (1 - 0.4) + down * 0.4 + cur * 0.08 * p['drift'] + swing * 0.05)
                pts.append(pts[-1] + d * seg * (1 - 0.25 * f * (kind == 'long')) + swing)
            strand(cl, pts, r0, 0.3, P_BARBEL, zoom, tag={'long': 0, 'corner': 1}[kind])
            DRIPS.append(pts[-1])
    # -- weeds hanging off the jaw like an old beard: clumps of strands that curl and drift
    rng = random.Random(5)
    for j, (x, zz, tag) in enumerate(((38, 0.05, 0.6), (29, -0.3, 0.75), (26, 0.35, 0.15), (16, -0.1, 0.55),
                                       (8, 0.4, 0.7), (0, -0.35, 0.15))):
        y = H_BOT(np.array([float(x)]))[0] + 1.2
        z0 = zz * H_W(np.array([float(x)]))[0] * 0.75
        ln_c = rng.uniform(26, 44) * (1.2 if abs(x - 16) < 14 else 0.85)
        ja = -math.radians(16) * p['jaw']                       # roots ride on the lower jaw
        hx_, hy_ = HINGE
        for k in range(rng.randint(2, 4)):
            xr = x + rng.uniform(-1.5, 1.5)
            xq = hx_ + (xr - hx_) * math.cos(ja) - (y - hy_) * math.sin(ja)
            yq = hy_ + (xr - hx_) * math.sin(ja) + (y - hy_) * math.cos(ja)
            P0 = to_world(fr, np.array([xq]), np.array([yq]),
                          np.array([z0 + rng.uniform(-1.5, 1.5)]))[0]
            ln = ln_c * rng.uniform(0.55, 1.0)
            n = 5
            spread = np.array([rng.uniform(-1, 1), 0, rng.uniform(-1, 1)]) * 0.9
            curl = rng.uniform(1.2, 2.6) * rng.choice((-1, 1))
            pts = [P0]
            for q in range(n):
                f = (q + 1) / n
                ph = T + j * 0.9 + k * 0.4 + q * 0.7
                pts.append(pts[-1] + np.array([math.sin(ph) * 1.0 * sw * f + 0.9 * f * p['drift'] + curl * math.sin(q * 1.9 + k), -ln / n,
                                               math.cos(ph) * 0.7 * sw]) + spread * f * 3)
            strand(cl, pts, 0.8, 0.42, P_ALGAE, zoom, tag=tag + rng.uniform(-0.08, 0.08))
            if k == 0 and j % 3 == 0:
                DRIPS.append(pts[-1])
    # -- algae trailing from the crest and the coil (draped weeds)
    for j, (sidx, ln, n) in enumerate(((0.55, 7, 4), (0.7, 8, 5), (0.82, 6, 4), (0.42, 7, 3))):
        i = int(sidx * (len(C) - 1))
        P0 = C[i] + (Rn[i] - 0.5) * dors[i] + 3.0 * Tn[i]
        pts = [P0]
        for k in range(n):
            ph = T + j * 1.9 + k * 0.5
            pts.append(pts[-1] + np.array([math.sin(ph) * 1.0 * sw + 1.2, -ln, 0.6]))
        strand(cl, pts, 1.0, 0.5, P_ALGAE, zoom, tag=0.2 + 0.2 * j)


def bead_path(neck, p):
    """Two turns of beads round the neck, the lower one sagging at the front."""
    C, Rn, dors = neck['C'], neck['R'], neck['dors']
    Tn = _norm(np.gradient(C, axis=0))
    out = []
    for turn, (yc, sag) in enumerate(((128.0, 7.0), (106.0, 15.0))):
        i = int(np.argmin(np.abs(C[:, 1] - yc)))
        c, T, D = C[i], Tn[i], dors[i]
        D = _norm(D - face_amt(p) * (D @ T) * T)
        B = np.cross(T, D)
        for a in np.linspace(0, 2 * math.pi, 240, endpoint=False):
            front = 0.5 - 0.5 * math.cos(a)           # 0 at the back, 1 at the belly side
            r = Rn[i] + 3.6 + 1.2 * front ** 2
            q = c + r * (math.cos(a) * D + math.sin(a) * B) - sag * front ** 1.6 * T
            out.append(q)
    return np.array(out)


BEAD_R = 4.5


def build_beads(cl, p, neck, zoom):
    path = bead_path(neck, p)
    T = 2 * math.pi * p['t']
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    n = len(path) // 2
    beads = []
    pos = 2.0
    k = 0
    guru_s = s[n + n // 2]
    while pos < s[-1] - 4:
        if abs(pos - guru_s) < 7.5:
            pos = guru_s + 8.6
            continue
        c = np.array([np.interp(pos, s, path[:, j]) for j in range(3)])
        c2 = np.array([np.interp(pos + 1, s, path[:, j]) for j in range(3)])
        kind = 1 if k % 5 == 2 else (2 if k % 7 == 5 else 0)          # 0 wood, 1 jade, 2 basalt
        beads.append((c, c2 - c, BEAD_R - 0.35 * (k % 3 == 1), kind, k))
        pos += 2 * BEAD_R + 0.4
        k += 1
    gc = np.array([np.interp(guru_s, s, path[:, j]) for j in range(3)])
    gc2 = np.array([np.interp(guru_s + 1, s, path[:, j]) for j in range(3)])
    for c, ax, r, kind, k in beads:
        sphere(cl, c, r, P_BEAD, zoom, axis=ax, squash=0.82, tag=kind * 100 + k)
    sphere(cl, gc, 7.0, P_BEAD, zoom, axis=gc2 - gc, squash=0.9, tag=300)
    # the cord, seen between the beads
    strand(cl, list(path[::6]) + [path[-1]], 0.75, 0.75, P_CORD, zoom)
    # the guru bead's knot and tassel
    knot = gc + np.array([0.3, -8.2, 0.8])
    sphere(cl, knot, 2.4, P_KNOT, zoom, tag=0)
    rng = random.Random(2)
    for j in range(11):
        a = 2 * math.pi * j / 11
        top = knot + np.array([math.cos(a) * 1.4, -1.6, math.sin(a) * 1.4])
        pts = [top]
        ln = rng.uniform(19, 25)
        for k in range(4):
            f = (k + 1) / 4
            ph = T + 0.4 * k + j * 0.2
            pts.append(top + np.array([math.cos(a) * 2.4 * f + math.sin(ph) * 1.4 * f * p['sway'] + 0.8 * f,
                                       -ln * f, math.sin(a) * 2.0 * f]))
        strand(cl, pts, 0.85, 0.6, P_TASSEL, zoom, tag=j)
        if j == 5:
            DRIPS.append(pts[-1])
    # kelp ribbons hanging off the beads
    for j, (frac, ln) in enumerate(((0.32, 26), (0.61, 34), (0.86, 22))):
        i = int(frac * (len(path) - 1))
        c = path[i]
        wdir = _norm(np.cross([0, 1.0, 0], path[min(len(path) - 1, i + 1)] - path[i]))
        base = np.array([c - 2.4 * wdir, c + 2.4 * wdir])
        out = np.array([[0, -1.0, 0], [0, -1.0, 0]])
        ph = T + j * 2.1
        wave = (lambda ph: lambda s, t, P: (np.sin(ph + t * 5.0) * 2.2 * t * p['sway'])[..., None] * np.array([1.0, 0, 0.3])
                + (np.sin(t * 9 + s * 3) * 0.6)[..., None] * np.array([0, 0, 1.0]))(ph)
        sheet(cl, base, out, np.array([ln, ln * 0.92]), P_KELP, zoom, wave=wave, edge=ragged(40 + j, 2, 0.1, 0.1), a_tag=j)
    return gc


DRIPS = []


def build_guardian(p, zoom=1.0):
    cl = Cloud()
    DRIPS.clear()
    fr = head_frame(p)
    C, R, dors = neck_curve(p, fr)
    neck = tube(cl, C, R, dors, P_NECK, zoom, flat=np.interp(np.linspace(0, 1, len(C)), [0, 0.5, 1], [0.9, 0.95, 1.0]))
    neck['C_ctrl'], neck['R_ctrl'], neck['dors'] = C, R, dors
    nk = dict(C=C, R=R, dors=dors)
    cc = catmull(COIL_PTS, 12)
    ctr = np.array([94.0, -4.0, -62.0])
    tube(cl, cc, np.interp(np.linspace(0, 1, len(cc)), [0, 1], [21, 17]), _norm(cc - ctr), P_COIL, zoom,
         flat=np.full(len(cc), 0.9))
    tc, tr, td = tail_curve(p)
    tube(cl, tc, tr, td, P_TAIL, zoom)
    # the tail fin along the outside of the curl, and the coil's crest
    Tt = _norm(np.gradient(tc, axis=0))
    i0 = len(tc) // 4
    sheet(cl, tc[i0:] + (tr[i0:, None] - 0.8) * td[i0:], _norm(td[i0:] - 0.5 * Tt[i0:]),
          np.linspace(7, 13, len(tc) - i0), P_TAILFIN, zoom, edge=ragged(21, 6, 0.25, 0.3))
    Tc = _norm(np.gradient(cc, axis=0))
    dc = _norm(cc - ctr)
    rc = np.interp(np.linspace(0, 1, len(cc)), [0, 1], [21, 17])
    sheet(cl, cc + (rc[:, None] - 1) * dc, _norm(dc - 0.6 * Tc), 9 + 9 * np.sin(np.linspace(0, math.pi, len(cc))),
          P_CREST, zoom, edge=ragged(23, 10, 0.35, 0.5), a_tag=2.0)
    build_head(cl, fr, p, zoom)
    build_soft(cl, p, fr, nk, zoom)
    guru = build_beads(cl, p, nk, zoom)
    down = np.array([0, p['rise'], 0.0])
    if p['rise']:
        for ch in cl.chunks:
            ch['P'] = ch['P'] - down.astype(np.float32)
    tubes = [(C - down, R), (cc - down, np.interp(np.linspace(0, 1, len(cc)), [0, 1], [21, 17])), (tc - down, tr)]
    fr = (fr[0] - down, fr[1], fr[2], fr[3])
    return cl, dict(fr=fr, neck=nk, guru=guru, tubes=tubes, drips=[d - down for d in DRIPS])


# ================================================================ painting
class Img:
    """The painted frame: rgb + alpha, and pixels despeckle must spare."""

    def __init__(self, H, W):
        self.rgb = np.zeros((H, W, 3), np.uint8)
        self.al = np.zeros((H, W), np.uint8)
        self.keep = np.zeros((H, W), bool)

    def ramp(self, m, name, idx, keep=False, alpha=255):
        if not np.any(m):
            return
        r = R(name)
        ii = np.clip(np.broadcast_to(np.asarray(idx), m.shape)[m], 0, len(r) - 1).astype(int)
        self.rgb[m] = r[ii]
        self.al[m] = alpha
        if keep:
            self.keep |= m

    def put(self, m, rgb, keep=False, alpha=255):
        self.rgb[m] = rgb
        self.al[m] = alpha
        if keep:
            self.keep |= m

    def rgba(self):
        return np.dstack([self.rgb, self.al])


_STEP = {}


def step_rgb(rgb, n):
    """Colours moved n steps along their own ramps (vectorised pixel.step)."""
    flat = rgb.reshape(-1, 3)
    if not len(flat):
        return rgb
    key = (flat[:, 0].astype(np.int64) << 16) | (flat[:, 1].astype(np.int64) << 8) | flat[:, 2]
    uk, inv = np.unique(key, return_inverse=True)
    out = []
    for k in uk:
        c = (int(k >> 16 & 255), int(k >> 8 & 255), int(k & 255))
        if (c, n) not in _STEP:
            _STEP[(c, n)] = pixel.step(c, n) if c in pixel.LOOKUP else tuple(int(v * (0.8 ** -n if n > 0 else 0.72 ** -n)) if n < 0 else min(255, int(v * 1.15)) for v in c)
        out.append(_STEP[(c, n)])
    return np.array(out, np.uint8)[inv.reshape(-1)].reshape(rgb.shape)


def tone_frac(rgb):
    """Where each colour sits on its ramp (0 dark .. 1 light)."""
    flat = rgb.reshape(-1, 3)
    key = (flat[:, 0].astype(np.int64) << 16) | (flat[:, 1].astype(np.int64) << 8) | flat[:, 2]
    uk, inv = np.unique(key, return_inverse=True)
    out = []
    for k in uk:
        c = (int(k >> 16 & 255), int(k >> 8 & 255), int(k & 255))
        hit = pixel.LOOKUP.get(c)
        out.append(hit[1] / max(1, len(pixel.RAMPS[hit[0]]) - 1) if hit else sum(c) / 765)
    return np.array(out)[inv].reshape(rgb.shape[:2])


def shifted(a, dy, dx, fill=0):
    """a moved so that out[y, x] = a[y + dy, x + dx]."""
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    out[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)] = a[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)]
    return out


def light_of(b, amb=0.12, wrap=0.28):
    lam = b.N @ LIGHT
    v = np.clip((lam + wrap) / (1 + wrap), 0, 1)
    return amb + (1 - amb) * v


def spec_of(b, n=24):
    Hh = _norm(LIGHT + VIEW)
    return np.clip(b.N @ Hh, 0, 1) ** n


def occlusion(b, sigma=2.2, k=7.0):
    """Contact darkness: a pixel well behind its neighbourhood (beside a nearer part) is in a crevice."""
    m = b.m.astype(float)
    d = np.where(b.m, b.depth, 0.0)
    num, den = ndi.gaussian_filter(d, sigma), ndi.gaussian_filter(m, sigma) + 1e-6
    return np.where(b.m, np.clip((num / den - b.depth) / k, 0, 1), 0)


def cell_mean(key, val, m):
    """Mean of val over the pixels sharing a key (so a whole scale takes one tone)."""
    out = np.zeros(val.shape)
    if not m.any():
        return out
    uk, inv = np.unique(key[m], return_inverse=True)
    s = np.bincount(inv, weights=val[m])
    c = np.bincount(inv)
    out[m] = (s / c)[inv]
    return out


def quant(v, n, lo=1, hi=None, jitter=0.0):
    hi = n - 2 if hi is None else hi
    return np.clip(np.floor(lo + v * (hi - lo + 0.999) + jitter), lo, hi).astype(int)


def inner_lines(img, b, thr=3.5, skip=()):
    """Where a part passes in front of another, its outline is drawn on the far part: the front
    part's colour two steps down on the shadow side (right, below), one step on the lit side."""
    D, m = b.depth, b.m & (img.al > 0)
    sk = np.isin(b.part, list(skip)) if skip else np.zeros_like(m)
    todo = []
    for dy, dx, n in ((0, -1, -2), (-1, 0, -2), (0, 1, -1), (1, 0, -1), (-1, -1, -2), (1, 1, -1)):
        nD, nm = shifted(D, dy, dx, -1e9), shifted(m, dy, dx, False)
        far = m & nm & (nD - D > thr) & ~sk & ~shifted(sk, dy, dx, False)
        if far.any():
            src = shifted(img.rgb, dy, dx)
            todo.append((far, step_rgb(src, n)))
    done = np.zeros_like(m)
    for far, col in todo:
        f = far & ~done & ~img.keep
        img.rgb[f] = col[f]
        done |= f
    return done


# ---------------------------------------------------------------- the guardian's skin
SC_U, SC_V = 7.2, 6.2          # dorsal scale size (px along the body, px around it)


def body_scales(u, arc, seed):
    """Overlapping dorsal scales in surface coordinates: cell key, where on the free edge, and an
    age roll per scale."""
    row = np.floor(u / SC_U)
    a = u / SC_U - row
    c = arc / SC_V + 0.5 * (row % 2)
    col = np.floor(c)
    fc = c - col
    edge = 0.16 + 0.62 * (2 * fc - 1) ** 2
    d = a - edge
    key = (row.astype(np.int64) * 4096 + col.astype(np.int64)) * 8 + seed
    h = hash2(row, col, seed * 3.1)
    return key, d, h, fc


def paint_guardian(b, p, info, zoom=1.0, detail=1.0):
    fr = info['fr']
    H, W = b.H, b.W
    img = Img(H, W)
    part = b.part
    v = light_of(b)
    sp = spec_of(b, 26)
    ao = occlusion(b)
    shadow = b.shadow
    hx, hy, hz = to_local(fr, b.P)
    # ------------------------------------------------ the body: neck, coil, tail
    body = np.isin(part, BODY)
    arc = b.v * b.a
    av = np.abs(b.v)
    seed = np.where(part == P_NECK, 1, np.where(part == P_COIL, 2, 3))
    belly_w = 0.74 + 0.1 * np.sin(b.u * 0.45) + 0.05 * np.sin(b.u * 1.7)
    belly = body & (av > math.pi - belly_w) & (part != P_TAIL)
    hide = body & ~belly
    key, d, h, fc = body_scales(b.u * detail, arc * detail, seed)
    bounce = 0.22 * np.clip(-b.N[..., 1] - 0.1, 0, 1) + 0.12 * np.clip(b.N[..., 0] - 0.4, 0, 1) * (b.N @ LIGHT < 0)
    vb = v - 0.05 * (av > 1.2) + bounce                                               # light bounced off the pool
    vcell = cell_mean(key, vb, hide)
    idx = quant(vcell + 0.06 * (h - 0.5), 9, 1, 7)
    rim = (d > -0.13) & (d < 0.07)
    under = (d >= -0.36) & (d <= -0.13)
    lip = (d >= 0.07) & (d < 0.3)
    missing = h < 0.1
    dull = (h >= 0.1) & (h < 0.3)
    bright = h > 0.9
    ti = idx - 2 * rim - 1 * under + 1 * (lip & ~dull & ~missing) + 1 * (bright & lip)
    ti = np.where(missing & ~rim, idx - 1, ti)
    ti = ti - 2 * shadow - np.round(1.6 * ao).astype(int)
    rimlight = (b.N[..., 0] > 0.55) & (b.N @ VIEW < 0.5) & (b.N @ LIGHT < 0.05)
    ti = ti + 1 * rimlight + 1 * (rimlight & (b.N @ VIEW < 0.25))
    img.ramp(hide, 'eelhide', ti)
    # old scars across the scales
    for k, (u0, a0, ang, ln) in enumerate(((60, 30, 0.5, 22), (100, -25, -0.4, 18), (40, -40, 0.3, 14),
                                           (150, 10, 0.7, 16), (30, 20, -0.6, 12))):
        cu, su_ = math.cos(ang), math.sin(ang)
        along = (b.u - u0) * cu + (arc - a0) * su_
        across = -(b.u - u0) * su_ + (arc - a0) * cu
        sc = hide & (np.abs(along) < ln) & (np.abs(across) < 0.6) & (part == (P_NECK if k < 4 else P_COIL))
        img.ramp(sc, 'eelbelly', np.clip(idx - 1, 1, 4) - 2 * shadow)
        img.ramp(hide & (across >= 0.6) & (across < 1.5) & (np.abs(along) < ln - 1) &
                 (part == (P_NECK if k < 4 else P_COIL)), 'eelhide', np.clip(idx - 2, 0, 8) - shadow)
    # algae film on the back
    film = fbm(b.u * 0.05, arc * 0.075, 4.0) + 0.45 * np.clip(1 - av / 1.6, 0, 1) - 0.3 * (part == P_TAIL)
    st = np.sin(arc * 1.9 + 0.7 * np.sin(b.u * 0.3)) * 0.06
    alg = hide & (film + st > 0.72)
    ai = np.clip(quant(vcell, 7, 1, 5) - 1 * rim - 2 * shadow - np.round(1.4 * ao).astype(int), 0, 6)
    img.ramp(alg, 'galgae', ai)
    # belly plates: broad, ivory, stained, dark seams
    pu = b.u * detail / 6.6
    pa = pu - np.floor(pu)
    pkey = np.floor(pu).astype(np.int64) * 16 + seed
    pv = cell_mean(pkey, v, belly)
    bi = quant(pv, 7, 1, 4) - 1 * (pa < 0.15) + 1 * ((pa >= 0.15) & (pa < 0.3) & (pv > 0.5))
    bi = bi - 1 * (fbm(b.u * 0.09, arc * 0.2, 9.0) > 0.66) - 2 * shadow - np.round(1.6 * ao).astype(int)
    img.ramp(belly, 'eelbelly', bi)
    seam = belly & (av < math.pi - belly_w + 0.13)
    img.ramp(seam, 'eelhide', np.clip(quant(v, 9, 1, 6) - 2, 0, 8) - shadow)
    # wet highlights broken along the scale lips
    wet = body & (sp > 0.72) & ~shadow & (lip | belly) & ~missing
    img.ramp(wet & hide, 'eelhide', np.where(sp > 0.8, 8, 7))
    img.ramp(wet & belly & (pa > 0.2), 'eelbelly', 6)
    # ------------------------------------------------ the head
    head, jaw = part == P_HEAD, part == P_JAW
    ym = H_MOUTH(hx)
    rel = hy - ym
    bump = np.where(head, head_bumps(hx, hy, hz, True), 0)
    face_st = np.sin(hz * 1.7 + 0.9 * np.sin(hx * 0.35)) * (0.6 + 0.4 * np.sin(hx * 1.1 + hz * 0.5))
    vh = v + 0.04 * np.clip(bump, 0, 3) - 0.04 + bounce
    vh = ndi.gaussian_filter(np.where(head, vh, 0), 1.0) / (ndi.gaussian_filter(head.astype(float), 1.0) + 1e-6)
    hi = quant(vh, 9, 1, 7, 0.2 * face_st)
    # small scales over the skull and down the cheeks (in the loft's own coordinates: x along, arc round)
    harc = b.v * 21.0
    sk = (head | jaw) & (hx < 40) & ~((head) & (rel < 3.2)) & ~(jaw & (rel > -2.0))
    rs = 3.7 / detail
    r_ = np.floor(-hx / rs)
    aa = -hx / rs - r_
    cc = harc / (rs * 0.9) + 0.5 * (r_ % 2)
    fcc = cc - np.floor(cc)
    ed = aa - (0.22 + 0.58 * (2 * fcc - 1) ** 2)
    hkey = (r_.astype(np.int64) * 4096 + np.floor(cc).astype(np.int64)) * 8 + 5
    vc = cell_mean(hkey, vh, sk & head)
    sc_t = quant(vc, 9, 1, 7, 0.15 * (hash2(r_, np.floor(cc), 5.5) - 0.5))
    hi = np.where(sk & head, sc_t - 1 * ((ed > -0.12) & (ed < 0.08)) + 1 * ((ed >= 0.08) & (ed < 0.26)), hi)
    # age spots: a few pale and dark freckles on the brow and cheeks
    gx, gy = np.floor(hx / 4.5), np.floor(harc / 4.5)
    hh = hash2(gx, gy, 12.0)
    cx_, cy_ = (gx + 0.3 + 0.4 * hash2(gx, gy, 3.0)) * 4.5, (gy + 0.3 + 0.4 * hash2(gx, gy, 4.0)) * 4.5
    spot = (head | jaw) & (np.hypot(hx - cx_, harc - cy_) < 1.25) & (hx < 36) & (hx > -16)
    hi = hi - 1 * (spot & (hh < 0.04))                                  # only a few faint ones
    # wrinkles across the snout and round the eye; heavy folds along the jowls
    wr = np.zeros_like(hx, dtype=bool)
    wl = np.zeros_like(wr)
    for xk in (25.0, 29.0, 33.0, 37.0):
        w = xk + 0.018 * hz ** 2 + 0.4 * np.sin(hz * 0.8 + xk)
        wr |= head & (rel > 6) & (np.abs(hx - w) < 0.38) & (np.abs(hz) < 11.5 - (xk - 25) * 0.3)
        wl |= head & (rel > 6) & (hx - w >= 0.38) & (hx - w < 0.95) & (np.abs(hz) < 11.5 - (xk - 25) * 0.3)
    hi = hi - 2 * wr + 1 * wl
    lipband = head & (rel < 1.3)
    hi = hi - 2 * shadow - np.round(1.6 * ao).astype(int)
    # rim light along the top of the skull where it turns away from you (the facing pose)
    Vh = view_at(b.P)
    ndv = (b.N * Vh).sum(-1)
    hrim = (head | (part == P_BROW)) & (b.N[..., 1] > 0.35) & (ndv < 0.3) & (ndv > -0.2) & (face_amt(p) > 0.3)
    hi = hi + 2 * hrim
    img.ramp(head & ~lipband, 'eelhide', hi)
    # an old scar from the left brow down across the snout
    for (x0, z0, x1, z1) in ((10.0, 14.0, 20.0, 19.5),):
        dx_, dz_ = x1 - x0, z1 - z0
        L2 = dx_ * dx_ + dz_ * dz_
        tt = np.clip(((hx - x0) * dx_ + (hz - z0) * dz_) / L2, 0, 1)
        dd = np.hypot(hx - x0 - tt * dx_, hz - z0 - tt * dz_)
        sc = head & (rel > 4) & (dd < 0.55 + 0.25 * np.sin(tt * 9)) & (tt > 0.02) & (tt < 0.98)
        img.ramp(sc, 'eelbelly', np.clip(quant(vh, 7, 1, 5) - 1, 1, 5) - 1 * shadow)
        img.ramp(head & (rel > 4) & (dd >= 0.55 + 0.25 * np.sin(tt * 9)) & (dd < 1.35) & (tt > 0.04) & (tt < 0.96)
                 & ((hz - z0 - tt * dz_) * dx_ - (hx - x0 - tt * dx_) * dz_ > 0), 'eelhide', np.clip(hi - 2, 0, 8))
    # algae film on the crown and the brows
    hfilm = (fbm(hx * 0.11, harc * 0.11, 14.0) + 0.5 * np.clip((rel - 14) / 10, 0, 1)
             - 0.35 * smooth01((hx - 2) / 10))                       # the crown, not the brow and forehead
    hst = np.sin(harc * 1.3 + 0.8 * np.sin(hx * 0.5)) * 0.06
    halg = head & (hfilm + hst > 0.76) & (rel > 9)
    img.ramp(halg, 'galgae', np.clip(quant(vh, 7, 1, 5) - 1 - 2 * shadow, 0, 6))
    # bony brow knobs and the brow ridge: old ivory bone showing through
    bone = head & (bump > 4.4)
    img.ramp(bone, 'eelhide', quant(vh, 9, 2, 8, 0.3 * face_st) - 2 * shadow)
    img.ramp(head & (bump > 2.4) & (bump <= 3.4), 'eelhide', hi + 1 - 2 * shadow)
    img.ramp(lipband, 'eelhide', np.clip(hi, 2, 6) - 1 * (rel < 0.7))                  # a quiet, closed mouth line
    # the brow shelves: old bone under worn hide, ridged with growth lines, ivory where the light
    # catches the top, a crust of algae along the back
    bro = part == P_BROW
    if bro.any():
        vbr = v + 0.05
        ring = np.sin(b.u * 2.1 + 0.6 * np.sin(b.v * 2)) > 0.72
        bri = quant(vbr, 9, 1, 7) - 1 * ring - 2 * shadow - np.round(1.4 * ao).astype(int) + 2 * hrim
        img.ramp(bro, 'eelhide', bri)
        img.ramp(bro & (vbr > 0.8) & ~shadow & ~ring & (np.abs(b.v) < 0.8), 'eelhide', 7)
        balg = bro & (b.N @ fr[2] > 0.55) & (fbm(b.u * 0.25, b.v * 1.3, 21.0) > 0.6)
        img.ramp(balg, 'galgae', np.clip(quant(vbr, 7, 1, 5) - 1 - 2 * shadow, 0, 6))
    # the lower jaw: hide on the sides, a pale chin and throat with plates, folds along the jowls
    jw = jaw
    wj = H_W(hx) * 0.93
    under_j = jw & (np.abs(hz) < wj * 0.28) & (rel < -7.5)
    vj = v + 0.3 * np.clip(-b.N[..., 1] + 0.25, 0, 1) + 0.08
    jsh = shadow & (rel > -3.5)                                      # only the lip's overhang shades the jaw
    ji = quant(vj, 9, 2, 7, 0.3 * face_st) - 1 * jsh - np.round(1.2 * ao).astype(int)
    for yk in (-3.4, -6.4):
        fold = jw & (np.abs(rel - yk - 0.04 * (hx - 5) ** 2 / 10) < 0.45) & (hx > -12) & (hx < 22)
        ji = ji - 2 * fold
    img.ramp(jw & ~under_j, 'eelhide', ji)
    tp = -hx / 3.6
    ta = tp - np.floor(tp)
    tkey = np.floor(tp).astype(np.int64) * 4 + 7
    tv = cell_mean(tkey, vj, under_j)
    img.ramp(under_j, 'eelbelly', quant(tv, 7, 1, 5) - 2 * (ta < 0.18) + 1 * ((ta > 0.18) & (ta < 0.4))
             - 1 * jsh - np.round(1.2 * ao).astype(int))
    img.ramp(jw & (rel > -1.4) & (rel < -0.6) & ~jsh, 'eelhide', np.clip(ji + 1, 2, 7))          # the lower lip
    # wet glints on the snout and brow
    hw = (head | jw) & (sp > 0.78) & ~shadow & (face_st > 0.2)
    img.ramp(hw & ~lipband & ~bone, 'eelhide', np.where(sp > 0.85, 8, 7))
    # inside the mouth
    maw = part == P_MAW
    img.ramp(maw, 'maw', np.clip(1 + np.round((hx + 6) / 16).astype(int) + (b.a > 0.5), 0, 4) - shadow)
    # nostrils: two narrow slits near the tip of the snout, angled back
    for side in (1, -1):
        dz_ = hz - side * (6.4 - 0.35 * (hx - 47))
        sl = head & (rel > 3) & (((hx - 47.0) / 2.4) ** 2 + (dz_ / 0.9) ** 2 < 1)
        img.ramp(sl, 'eelhide', 1, keep=True)
        img.ramp(head & (rel > 3) & ~sl & (((hx - 47.0) / 3.0) ** 2 + ((dz_ + side * 0.9) / 1.0) ** 2 < 1), 'eelhide',
                 np.clip(hi + 1, 2, 8))
    # (old tubular nostrils: kept for completeness, no longer built)
    nose = part == P_NOSE
    img.ramp(nose, 'eelhide', quant(v, 9, 4, 8) - shadow)
    nv_ = (b.N * view_at(b.P)).sum(-1)
    img.ramp(nose & (b.u > 0.8) & (nv_ > 0.45), 'eelhide', 0, keep=True)
    img.ramp(nose & (b.u > 0.8) & (nv_ > 0.3) & (nv_ <= 0.45), 'eelhide', 2)
    # ------------------------------------------------ barbels, weeds
    bar = part == P_BARBEL
    bi_ = quant(v, 9, 2, 7) - shadow
    img.ramp(bar, 'eelhide', bi_)
    img.ramp(bar & (b.u > 0.75), 'eelhide', np.clip(bi_ + 1, 2, 7))                     # tips fade paler
    alg_s = part == P_ALGAE
    agi = quant(v, 7, 1, 4) + (b.u > 0.6) - shadow
    img.ramp(alg_s & (b.b >= 0.3), 'galgae', agi)
    img.ramp(alg_s & (b.b < 0.3), 'kelp', agi)
    kelp = part == P_KELP
    ki = quant(v, 6, 1, 4) - 1 * (np.abs(b.u - 0.5) < 0.14) + 1 * (np.abs(b.u - 0.5) > 0.38) - shadow
    img.ramp(kelp, 'kelp', ki)
    # ------------------------------------------------ fins: translucent membrane, dark rays, violet edges
    fin = np.isin(part, (P_CREST, P_MANE, P_TAILFIN))
    nr = np.where(part == P_MANE, 5.0, np.where(part == P_TAILFIN, 9.0, np.where(b.a > 1.5, 16.0, np.where(b.a > 0.5, 5.0, 26.0))))
    rp = b.u * nr
    ray = np.abs(rp - np.round(rp)) < 0.08 + 0.05 * (1 - b.v)
    vf = 0.42 + 0.55 * np.clip(b.N @ LIGHT * 0.5 + 0.5, 0, 1) - 0.1 * b.v
    fi = quant(vf, 7, 1, 6, 0.25 * np.sin(rp * 6.283 + b.v * 3))
    fi = fi - 1 * (ray & (b.v < 0.7)) - 1 * shadow - np.round(1.2 * ao).astype(int)
    low = (part == P_CREST) & ((b.a > 1.5) | (b.a < 0.5)) | (part == P_TAILFIN)
    fi = fi - 1 * low
    tip = b.v > 0.8 + 0.08 * np.sin(rp * 3.1)
    img.ramp(fin & ~tip, 'eelfin', fi)
    img.ramp(fin & tip, 'finedge', np.clip(fi - 1 + 1 * (b.v > 0.9) - 1 * low, 0, 4))
    # ------------------------------------------------ beads, cord, tassel
    bead = part == P_BEAD
    kind = np.floor(b.b / 100 + 1e-3)
    lat, lon = b.u, b.v
    bsp = spec_of(b, 40)
    bv = v - 0.1 * (np.abs(lat) > 1.1)
    wood = bead & (kind == 0)
    grain = np.sin(lat * 8.0 + 0.9 * np.sin(lon * 2 + b.b)) > 0.55
    wi = quant(bv, 7, 1, 5) - 1 * grain + 1 * (np.abs(lat) < 0.35) - 2 * shadow - np.round(1.5 * ao).astype(int)
    img.ramp(wood, 'beadwood', wi)
    jade = bead & ((kind == 1) | (kind == 3))
    mott = fbm(lon * 1.3 + b.b, lat * 1.6, 2.0) > 0.58
    ji2 = quant(bv, 7, 1, 5) + 1 * mott + 1 * (b.N[..., 1] < -0.4) - 2 * shadow - np.round(1.5 * ao).astype(int)
    img.ramp(jade, 'jade', ji2)
    bas = bead & (kind == 2)
    img.ramp(bas, 'basalt', quant(bv, 6, 1, 4) - 2 * shadow - np.round(1.5 * ao).astype(int))
    guru = bead & (kind == 3)
    img.ramp(guru & (np.abs(lat) < 0.22) & (np.abs(lat) > 0.08), 'gold', quant(v, 6, 1, 4) - shadow)
    img.ramp(bead & (bsp > 0.5) & ~shadow, 'cloud' if False else 'foam', np.where(bsp > 0.8, 4, 3), keep=False)
    cord = part == P_CORD
    img.ramp(cord, 'cord', quant(v, 5, 1, 3) - shadow)
    tas = part == P_TASSEL
    img.ramp(tas, 'tassel', quant(v, 6, 1, 4) + (b.u > 0.85) - shadow)
    knot = part == P_KNOT
    img.ramp(knot, 'gold', quant(v, 6, 1, 4) - shadow)
    return img


def eye_axes(side):
    n = _norm(np.array(EYE_DIR) * [1, 1, side])
    t1 = _norm(np.array([1.0, 0, 0]) - n[0] * n)
    up = np.array([0, 1.0, 0])
    t2 = _norm(up - (up @ n) * n - (up @ t1) * t1)
    return eye_centre(side), n, t1, t2


def paint_eyes(img, b, p, hx, hy, hz, ER=(6.6, 5.0)):
    """Wise old eyes: a dark limbal ring, a gold iris that glows pale jade round the pupil and
    brighter toward the bottom, a heavy lid with a lash line and a fold, a pale lower lid, bags
    underneath, and the wet glints. lid: 0 shut .. 1 wide open."""
    head = b.part == P_HEAD
    v = light_of(b)
    rx, ry = ER
    for side in (1, -1):
        ec, n, t1, t2 = eye_axes(side)
        d = np.stack([hx - ec[0], hy - ec[1], hz - ec[2]], -1)
        ex, ey, en = d @ t1, d @ t2, d @ n
        near = head & (np.abs(en) < 3.5) & (hz * side > 0)
        q = np.clip(1 - (ex / rx) ** 2, 0, 1)
        top = ry * q ** 0.55 + 0.35 * ex / rx
        bot = -ry * 0.82 * q ** 0.8
        eye = near & (ey < top) & (ey > bot) & (np.abs(ex) < rx)
        ring = near & ~eye & (ey < top + 0.9) & (ey > bot - 0.9) & (np.abs(ex) < rx + 0.9)
        if not eye.any():
            continue
        lx, ly = p['look']
        r = np.hypot((ex - 0.3 - lx * 1.2) / (ry * 1.0), (ey + 0.1 - ly * 0.8) / (ry * 1.0))
        ii = np.where(r > 0.86, 1, np.where(ey > 0.6, 3, np.where(ey > -1.2, 4, 5)))
        img.ramp(eye, 'eye', ii, keep=True)
        img.ramp(eye & (r < 0.62) & (r > 0.38), 'glow', 3 + (p['glow'] > 0.6), keep=True)
        pupil = eye & (np.hypot((ex - 0.3 - lx * 1.2) / 1.25, (ey + 0.1 - ly * 0.8) / 1.45) < 1.0)
        img.ramp(pupil, 'fisheye', 0, keep=True)
        # the heavy upper lid
        lid = p['lid']
        lid_y = top - (top - bot + 0.6) * (1 - lid)
        lidm = (eye | ring) & (ey >= lid_y) & (ey < top + 0.9)
        img.ramp(lidm, 'eelhide', quant(v, 9, 2, 6) - 1 * b.shadow, keep=True)
        lash = eye & (ey < lid_y) & (ey >= lid_y - 0.75)
        img.ramp(lash, 'eelhide', 0, keep=True)
        img.ramp(eye & (ey < lid_y - 0.75) & (ey >= lid_y - 1.6) & ~pupil, 'eye', 1, keep=True)    # the lid's shadow
        fold = near & ~eye & (ey >= top + 0.9) & (ey < top + 1.7) & (np.abs(ex) < rx * 0.9)
        img.ramp(fold, 'eelhide', quant(v, 9, 1, 6) - 2, keep=True)
        img.ramp(near & ~eye & (ey >= top + 1.7) & (ey < top + 2.4) & (np.abs(ex) < rx * 0.8), 'eelhide',
                 quant(v, 9, 2, 7) + 1, keep=True)
        img.ramp(ring & (ey < 0) & ~lidm, 'eelhide', 1, keep=True)
        low = near & ~eye & (ey <= bot) & (ey > bot - 0.8) & (np.abs(ex) < rx * 0.85)
        img.ramp(low, 'eelbelly', quant(v, 7, 2, 4), keep=True)
        for k, dy in enumerate((2.2, 3.6)):                                   # bags under the eye
            bag = near & ~eye & (np.abs(ey - bot + dy - 0.15 * ex * side * 0) < 0.4) & (np.abs(ex) < rx * (0.7 - 0.15 * k))
            img.ramp(bag, 'eelhide', quant(v, 9, 1, 6) - 2, keep=True)
        # glints: a window on the upper left of the pupil, a small one low right
        if lid > 0.25:
            for gx, gy, c in ((-1.3, 1.0, 5), (1.4, -1.1, 4)):
                g = eye & (np.hypot(ex - 0.3 - lx * 1.2 - gx, ey - gy) < 0.62) & (ey < lid_y - 0.8)
                img.ramp(g, 'glow', c, keep=True)


def stamp_barnacle(img, x, y, r, rng):
    """A little cone shell: chalky grey-lilac, its rim lit on the upper left, a dark slit opening."""
    H, W = img.al.shape
    R_ = int(math.ceil(r)) + 1
    for dy in range(-R_, R_ + 1):
        for dx in range(-R_, R_ + 1):
            X, Y = x + dx, y + dy
            if not (0 <= X < W and 0 <= Y < H) or img.al[Y, X] == 0:
                continue
            d = math.hypot(dx * 0.95, dy * 1.15)
            if d > r + 0.2:
                continue
            if d < r * 0.38 and r >= 1.5:
                k = 0
            elif dx + dy > 0.6 * r:
                k = 1
            elif dx + dy < -0.6 * r:
                k = 4
            else:
                k = 3 if dx + dy < 0 else 2
            img.rgb[Y, X] = RIVER_RAMPS['barnacle'][k]
            img.keep[Y, X] = True


HEAD_BARNACLES = [(-12, 21.5, 9, 2), (-16, 20.5, 12, 1), (-20, 19.5, -6, 2)]
BODY_BARNACLES = [(P_NECK, 120, 0.5, 2), (P_NECK, 70, 0.6, 2), (P_COIL, 40, 0.1, 2), (P_COIL, 70, -0.3, 2),
                  (P_COIL, 100, 0.4, 1)]


def paint_barnacles(img, b, hx, hy, hz, zoom=1.0):
    head = b.part == P_HEAD
    for k, (x, y, z, r) in enumerate(HEAD_BARNACLES):
        d = np.where(head, (hx - x) ** 2 + (hy - y) ** 2 + (hz - z) ** 2, 1e9)
        i = np.argmin(d)
        if d.flat[i] < 4.0:
            Y, X = np.unravel_index(i, d.shape)
            rng = random.Random(k)
            for j in range(1 + (r > 1)):
                ox, oy = (0, 0) if j == 0 else (rng.randint(-3, 3), rng.randint(-2, 2))
                stamp_barnacle(img, X + int(ox * zoom), Y + int(oy * zoom), ((r * 0.75 + 0.3) if j == 0 else rng.uniform(1.0, 1.8)) * zoom, rng)
    for k, (prt, u, v, r) in enumerate(BODY_BARNACLES):
        m = b.part == prt
        d = np.where(m, (b.u - u) ** 2 + ((b.v - v) * b.a) ** 2, 1e9)
        i = np.argmin(d)
        if d.flat[i] < 3.0:
            Y, X = np.unravel_index(i, d.shape)
            rng = random.Random(100 + k)
            for j in range(1 + (r > 1)):
                ox, oy = (0, 0) if j == 0 else (rng.randint(-4, 4), rng.randint(-3, 3))
                stamp_barnacle(img, X + int(ox * zoom), Y + int(oy * zoom), ((r * 0.75 + 0.3) if j == 0 else rng.uniform(1.0, 1.9)) * zoom, rng)


def paint_glow(img, b, p):
    """Soft glowing spots along the lateral line, breathing with p['glow']."""
    body = np.isin(b.part, BODY)
    av = np.abs(b.v)
    step = np.where(b.part == P_TAIL, 14.0, 24.0)
    du = b.u - np.round(b.u / step) * step
    side = np.where(b.v > 0, 1, -1)
    dv = (av - 1.5) * b.a
    d = np.hypot(du * 0.8, dv * 1.25)
    rr = np.where(b.part == P_TAIL, 0.75, 1.0)
    vis = body & (b.part != P_COIL) | (body & (side < 0))
    core = vis & (d < 0.95 * rr)
    g = p['glow']
    img.ramp(core & ~(d < 0.5 * rr), 'glow', 0 + (g > 0.6), keep=True)
    img.ramp(core & (d < 0.5 * rr), 'glow', 1 + (g > 0.5), keep=True)


def pixel_eye(img, X, Y, rx, ry, lid, look, inner, allow, glow=0.5, hide_idx=4, kind='guardian'):
    """A hand-placed pixel eye in screen space. (X, Y) centre, rx/ry half sizes in px, lid 0 shut ..
    1 open, look = pupil offset (-1..1), inner = +1 if the inner corner is to the right; allow =
    pixels the eye may cover. The outer corner droops a little: calm, old, wise."""
    H, W = img.al.shape
    x0, x1 = int(math.floor(X - rx - 2)), int(math.ceil(X + rx + 2))
    y0, y1 = int(math.floor(Y - ry - 4)), int(math.ceil(Y + ry + 4))
    hide, belly = RIVER_RAMPS['eelhide'], RIVER_RAMPS['eelbelly']
    eyec, glw, dark = RIVER_RAMPS['eye'], RIVER_RAMPS['glow'], RIVER_RAMPS['fisheye']
    big = rx >= 8
    for py in range(max(0, y0), min(H, y1 + 1)):
        for px in range(max(0, x0), min(W, x1 + 1)):
            if not allow[py, px]:
                continue
            u = (px + 0.5 - X) / rx * inner             # +1 at the inner corner
            v = (py + 0.5 - Y) / ry                     # +1 at the bottom
            q = max(0.0, 1 - u * u)
            droop = 0.28 * max(0.0, -u) ** 2
            top = -(q ** 0.5) * (1.0 - 0.06 * u) + droop
            bot = 0.78 * q ** 0.75 + droop * 0.5
            lid_v = top + (bot - top + 0.15) * (1 - lid)
            inside = abs(u) < 1 and top < v < bot
            col = None
            if inside:
                if v < lid_v:
                    col = hide[hide_idx]                                  # the heavy lid
                    if v > lid_v - (1.6 if big else 1.05) / ry:
                        col = hide[0]                                     # lash line
                else:
                    cu, cv = u - 0.12 - look[0] * 0.35, v - 0.05 - look[1] * 0.3
                    r = math.hypot(cu * rx / ry, cv)
                    if r < (0.36 if big else 0.42) * (1.0 if lid > 0.3 else 0.8):
                        col = dark[0]
                    elif r < 0.62:
                        col = glw[3 + (glow > 0.6)] if r < 0.5 else glw[2 + (glow > 0.6)]
                    elif r > 0.98 or abs(u) > 0.9:
                        col = eyec[1]
                    else:
                        col = eyec[2] if cv < -0.25 else (eyec[3] if cv < 0.3 else eyec[4])
                    if v < lid_v + (1.4 if big else 1.0) / ry:
                        col = eyec[1] if col is not dark[0] else col                    # the lid's shadow
                    if big and col is eyec[3] and (int(px * 7 + py * 3) % 5 == 0) and r > 0.66:
                        col = eyec[2]                                                  # iris fibres
            else:
                if abs(u) < 1.12 and top - 1.0 / ry < v <= top and v < lid_v + 0.01:
                    col = hide[1]                                                       # upper rim
                elif abs(u) < 0.95 and bot <= v < bot + 0.95 / ry:
                    col = belly[3]                                                      # pale lower lid
                elif abs(u) < 0.8 and top - 2.4 / ry < v <= top - 1.0 / ry:
                    col = hide[min(8, hide_idx + 2)]                                    # lit fold above the lid
                elif abs(u) < 0.62 and bot + 1.9 / ry <= v < bot + 2.9 / ry:
                    col = hide[max(0, hide_idx - 2)]                                    # a bag below
            if col is not None:
                img.rgb[py, px] = col
                img.al[py, px] = 255
                img.keep[py, px] = True
    if lid > 0.25:                                                                       # glints
        gx = X + inner * (-0.2 * rx) + look[0] * 0.35 * rx * inner
        gy = Y - 0.05 * ry + look[1] * 0.3 * ry
        lid_top = Y + ry * (-1 + (1.78 + 0.15) * (1 - lid))
        for dx, dy, c in ((-0.32 * rx * inner, -0.28 * ry, 5), (0.3 * rx * inner, 0.3 * ry, 4)):
            qx, qy = int(math.floor(gx + dx)), int(math.floor(gy + dy))
            if 0 <= qx < W and 0 <= qy < H and allow[qy, qx] and qy > lid_top + 1:
                img.rgb[qy, qx] = glw[c]
                img.keep[qy, qx] = True
                if big and c == 5 and qx + 1 < W:
                    img.rgb[qy, qx + 1] = glw[4]


def guardian_eyes(img, b, p, info, zoom):
    """Place both eyes from the 3D eye centres: foreshortened by how much each faces you, hidden
    where the head turns them away."""
    fr = info['fr']
    O, F, U, L = fr
    head = b.part == P_HEAD
    hx, hy, hz = to_local(fr, b.P)
    v = light_of(b)
    s = face_amt(p)
    for side in (1, -1):
        ec, n, t1, t2 = eye_axes(side)
        Pw = to_world(fr, *[np.array([c]) for c in ec])[0]
        nw = _norm(n[0] * F + n[1] * U + n[2] * L)
        vw = view_at(Pw)
        face = float(nw @ vw)
        if face < 0.12:
            continue
        X, Y, D = project(Pw, zoom, info['ox'], info['oy'])
        Xi, Yi = int(X), int(Y)
        if not (0 <= Xi < b.W and 0 <= Yi < b.H):
            continue
        if b.depth[Yi, Xi] > D + 4 * zoom and not (b.part[Yi, Xi] == P_BROW and b.depth[Yi, Xi] < D + 14 * zoom):
            continue                                                         # something passes in front
        t1w = t1[0] * F + t1[1] * U + t1[2] * L
        X1, Y1, _ = project(Pw + 2.0 * t1w, zoom, info['ox'], info['oy'])
        inner = 1 if X1 > X else -1
        if abs(X1 - X) < 0.5 * zoom:
            inner = 1 if side * L[0] < 0 else -1
        # local scale of the lens at the eye, and the eye's foreshortening
        Xa, Ya, _ = project(Pw + np.array([1.0, 0, 0]), zoom, info['ox'], info['oy'])
        lens_k = math.hypot(Xa - X, Ya - Y) / zoom
        k = max(0.45, face) ** 0.6
        rx, ry = 5.6 * zoom * k * lens_k ** 0.8, 3.8 * zoom * lens_k ** 0.8
        look = p['look']
        if s > 0.02:
            # the pupils turn toward the camera: the pupil sits where the eyeball faces the eye
            # that sees it; its offset from the lid opening, in the stamp's units
            r_eye = 5.0 * HS
            cen = Pw - r_eye * nw
            Xp, Yp, _ = project(cen + r_eye * vw, zoom, info['ox'], info['oy'])
            lx = float(np.clip((Xp - X) * inner / (0.35 * rx), -1, 1))
            ly = float(np.clip((Yp - Y) / (0.3 * ry), -0.6, 1))
            look = (look[0] * (1 - s) + lx * s, look[1] * (1 - s) + ly * s)
        near = head & (np.abs(hz - ec[2]) < 8) & (np.abs(hx - ec[0]) < 10) & (np.abs(hy - ec[1]) < 9)
        hi_ = int(np.clip(round(float(np.median(v[near])) * 6) if near.any() else 3, 2, 6))
        if b.shadow[Yi, Xi]:
            hi_ = max(1, hi_ - 1)
        pixel_eye(img, X, Y, rx, ry, p['lid'], look, inner, head | (b.part == P_JAW), p['glow'], hi_)


# ================================================================ water
def crossings(tubes):
    """Where each body tube passes through the surface: (centre x, z, radius)."""
    out = []
    for C, Rr in tubes:
        y = C[:, 1]
        for i in range(len(C) - 1):
            if (y[i] < 0) != (y[i + 1] < 0):
                f = y[i] / (y[i] - y[i + 1])
                c = C[i] + (C[i + 1] - C[i]) * f
                r = Rr[i] + (Rr[i + 1] - Rr[i]) * f
                out.append((c[0], c[2], r))
    return out


def split_water(img, b, zoom, depths=(6.0, 15.0, 32.0), alphas=(196, 132, 70), lift=0.0):
    """Pixels under the surface become a separate layer, seen through the pool: tinted toward the
    deep water in three alpha steps."""
    wy = b.P[..., 1]
    uw = b.m & (wy < 0) & (img.al > 0)
    below = np.zeros((b.H, b.W, 4), np.uint8)
    if uw.any():
        fr_ = tone_frac(img.rgb)
        d = -wy
        pool = R('pool')
        idx = np.clip(np.round(1 + lift + fr_ * 3.6 - (d > depths[0]) - (d > depths[1])).astype(int), 0, 5)
        col = pool[idx]
        al = np.where(d < depths[0], alphas[0], np.where(d < depths[1], alphas[1], np.where(d < depths[2], alphas[2], 0)))
        below[uw, :3] = col[uw]
        below[uw, 3] = al[uw]
        below = AP.despeckle(below)
    img.al[uw] = 0
    img.keep[uw] = False
    return below, uw


def ellipse_ring(H, W, xc, yc, rx, ry, thick=1.0):
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = (xx + 0.5 - xc) / max(rx, 0.5), (yy + 0.5 - yc) / max(ry, 0.5)
    r = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    return np.abs(r - 1) * min(rx, ry * 3) < thick * 0.6 + 0.15, ang, r


def put_px(a, m, col, alpha=255):
    a[m, :3] = col
    a[m, 3] = alpha


def water_fx(a, above, b, info, zoom, ox, oy, t, calm=1.0, splash=0.0, seed=0):
    """The pool round the guardian: a foam collar where it breaks the surface, ripple rings,
    a little wake downstream, and drips. t = loop phase; splash 0..1 adds a crown of spray."""
    H, W = a.shape[:2]
    foam = R('foam')
    free = ~above
    T = 2 * math.pi * t
    for k, (cx, cz, r) in enumerate(crossings(info['tubes'])):
        X, Y = ox + zoom * cx, oy + zoom * cz * SP
        rx, ry = zoom * (r + 1.2), zoom * (r + 1.2) * SP * 1.25
        # ripple rings
        for j in range(3):
            f = (t * 1.0 + j / 3.0 + k * 0.17) % 1.0
            R_ = rx + zoom * (5 + 44 * f) * calm
            ring, ang, _ = ellipse_ring(H, W, X, Y, R_, R_ * SP * 1.25 * rx / max(rx, 1e-3) / 1.0 if False else (R_ / rx) * ry, 1.0)
            dash = np.cos(ang * (9 + 2 * j) + T * (1 if j % 2 else -1) + k) > -0.1 + 0.9 * f
            m = ring & dash & free
            put_px(a, m & (a[..., 3] < 200), foam[1 if f > 0.5 else 2], int(170 * (1 - f) ** 0.8) + 40)
        # the foam collar: the back half behind the body, the front half over it
        ring, ang, rr = ellipse_ring(H, W, X, Y, rx + 0.5 * zoom, ry + 0.3 * zoom, 1.6 * zoom)
        wob = np.cos(ang * 7 + T * 2 + k) * 0.5 + np.cos(ang * 13 - T * 3) * 0.3
        band = ring & (wob > -0.55)
        back = band & (np.sin(ang) < 0) & free
        front = band & (np.sin(ang) >= 0)
        put_px(a, back, foam[2], 230)
        put_px(a, front, foam[3], 255)
        put_px(a, front & (wob > 0.35), foam[4], 255)
        inner = (rr < 1.0) & (rr > 0.78) & (np.sin(ang) > 0.2) & above
        put_px(a, inner & (np.cos(ang * 5 - T * 2) > 0.3), foam[2], 255)
        # a wake trailing downstream (the river runs to the right)
        for j in range(4):
            f = (t * 2 + j / 4.0 + k * 0.3) % 1.0
            y0 = Y + (j - 1.5) * 2.2 * zoom
            x0 = X + rx * 0.9 + f * 46 * zoom * calm
            ln = int((6 + 6 * (1 - f)) * zoom)
            yi = int(round(y0))
            if 0 <= yi < H:
                xs = np.arange(int(x0), min(W, int(x0) + ln))
                xs = xs[(xs >= 0)]
                m = np.zeros((H, W), bool)
                m[yi, xs] = True
                put_px(a, m & free, foam[2 if f < 0.5 else 1], int(200 * (1 - f)) + 40)
    # drips from barbel tips, weeds and the tassel, falling into the pool
    for j, d in enumerate(info.get('drips', [])):
        if d[1] < 2:
            continue
        per = 1.0 / (1 + j % 2)
        c = ((t / per) + j * 0.37) % 1.0
        X0, Y0, _ = project(d, zoom, ox, oy)
        Yw = oy + zoom * d[2] * SP
        if c < 0.35:
            Yd = Y0 + 1 + (c > 0.2)
        else:
            Yd = Y0 + 1 + (Yw - Y0) * ((c - 0.35) / 0.4) ** 2
        Xi, Yi = int(X0), int(Yd)
        if c < 0.75 and 0 <= Xi < W and 0 <= Yi < H - 1:
            a[Yi, Xi] = (*foam[4], 255)
            a[Yi + 1, Xi] = (*foam[2], 255)
        elif c >= 0.75:
            f = (c - 0.75) / 0.25
            ring, ang, _ = ellipse_ring(H, W, X0, Yw, 1.5 + 5 * f, (1.5 + 5 * f) * SP * 1.4, 1.0)
            put_px(a, ring & free & (np.cos(ang * 3) > -0.6), foam[3 if f < 0.5 else 2], int(220 * (1 - f)) + 30)
    if splash > 0:
        rng = random.Random(seed)
        for k, (cx, cz, r) in enumerate(crossings(info['tubes'])):
            X, Y = ox + zoom * cx, oy + zoom * cz * SP
            for q in range(int(26 * splash) + 4):
                ang = rng.uniform(math.pi * 1.05, math.pi * 1.95)
                sp_ = rng.uniform(0.5, 1.0)
                age = (splash * 1.4 + rng.uniform(-0.25, 0.25))
                if not (0 < age < 1):
                    continue
                dist = (r + 2 + 30 * sp_ * age) * zoom
                hgt = (40 * sp_ * age - 46 * age * age) * zoom
                px_ = X + math.cos(ang) * dist * (1.0 if rng.random() < 0.5 else -1.0) * 0.9
                py_ = Y + math.sin(ang) * dist * SP - hgt
                xi, yi = int(px_), int(py_)
                if 0 <= xi < W - 1 and 0 <= yi < H - 1 and py_ < Y + 6 * zoom:
                    a[yi, xi] = (*foam[4], 255)
                    if sp_ > 0.7:
                        a[yi + 1, xi] = (*foam[3], 255)
    return a


def draw_guardian(p, zoom=1.0, W=GW, H=GH, ox=GOX, oy=GOY, detail=1.0, water=True, splash=0.0, seed=0, calm=1.0):
    """One frame of the guardian: build, render, paint, split at the surface, outline, water."""
    cl, info = build_guardian(p, zoom)
    s = face_amt(p)
    LENS[0] = ((info['fr'][0] + LENS_AT['shift'], LENS_AT['dist'], LENS_AT['y0'], LENS_AT['y1'], s,
                math.radians(LENS_AT['tilt'])) if s > 0 else None)
    try:
        return _draw_guardian(p, cl, info, zoom, W, H, ox, oy, detail, water, splash, seed, calm)
    finally:
        LENS[0] = None


LENS_AT = dict(shift=np.zeros(3), dist=175.0, y0=70.0, y1=150.0, tilt=20.0, mag=0.2)


def _draw_guardian(p, cl, info, zoom, W, H, ox, oy, detail, water, splash, seed, calm):
    b = render(cl, W, H, zoom, ox, oy, thin=THIN)
    img = paint_guardian(b, p, info, zoom, detail)
    hx, hy, hz = to_local(info['fr'], b.P)
    paint_glow(img, b, p)
    paint_barnacles(img, b, hx, hy, hz, zoom)
    info['ox'], info['oy'] = ox, oy
    guardian_eyes(img, b, p, info, zoom)
    inner_lines(img, b, skip=THIN)
    below, uw = (split_water(img, b, zoom) if water else (np.zeros((H, W, 4), np.uint8), np.zeros((H, W), bool)))
    a = img.rgba()
    keep = img.keep.copy()
    d = AP.despeckle(a)
    d[keep] = a[keep]
    d = AP.selout(d)
    above = d[..., 3] > 0
    out = below.copy()
    out[above] = d[above]
    if water:
        out = water_fx(out, above, b, info, zoom, ox, oy, p['t'], calm=calm, splash=splash, seed=seed)
    return out, b, info


def streams(a, above, b, t, amount, seed=3, zoom=1.0):
    """Water running off the body: thin bright runnels sliding down, and drops at their ends."""
    if amount <= 0:
        return a
    H, W = above.shape
    foam = R('foam')
    rng = random.Random(seed)
    body = above & np.isin(b.part, BODY + (P_HEAD, P_JAW, P_MANE, P_CREST)) & (b.N[..., 1] > -0.4)
    cols = [x for x in range(W) if body[:, x].any()]
    if not cols:
        return a
    for k in range(int(40 * amount)):
        x = rng.choice(cols)
        ys = np.nonzero(body[:, x])[0]
        top, bot = ys.min(), ys.max()
        ln = rng.randint(3, 8)
        y = int(top + ((t * rng.uniform(1.5, 3.0) + rng.random()) % 1.0) * (bot - top + ln)) - ln
        for yy in range(max(top, y), min(bot, y + ln)):
            if body[yy, x]:
                a[yy, x, :3] = foam[3 if yy == y + ln - 1 else 2]
                a[yy, x, 3] = 255
    return a


def bubbles(a, X, Y, t, n, seed, zoom=1.0, spread=24):
    H, W = a.shape[:2]
    foam = R('foam')
    rng = random.Random(seed)
    for k in range(n):
        ph = (t * rng.uniform(1, 2) + rng.random()) % 1.0
        bx = X + rng.uniform(-spread, spread) * zoom
        by = Y + rng.uniform(-3, 4) * zoom * SP * 4
        r = (0.8 + 2.2 * ph) * zoom
        ring, ang, _ = ellipse_ring(H, W, bx, by, r, max(0.8, r * 0.6), 0.8)
        put_px(a, ring & (a[..., 3] < 255), foam[3 if ph < 0.6 else 2], int(230 * (1 - ph)) + 25)
    return a


# ---------------------------------------------------------------- the guardian's animations
def _ease(x):
    return smooth01(x)


LID_CALM, LID_FACE = 0.36, 0.46          # half-closed, wise; a little more open when it looks at you


def slow_blink(f, f0, base):
    """An unhurried blink: the lids sink over three frames, rest shut for two, and lift again."""
    return {f0: base * 0.75, f0 + 1: base * 0.4, f0 + 2: 0.04, f0 + 3: 0.04, f0 + 4: base * 0.4,
            f0 + 5: base * 0.75}.get(f, base)


def breathing(t, amp=0.9):
    return amp * (0.5 - 0.5 * math.cos(2 * math.pi * t))


def g_idle(f, n=24):
    t = f / n
    return Pose(t=t, tail=t, lid=slow_blink(f, 14, LID_CALM), glow=0.5 + 0.25 * math.sin(2 * math.pi * t),
                breath=breathing(t), sway=0.9), {}


_G_MOT = {}


def _g_turn_motion(n=28, fps=10):
    """The turn as a heavy body: a muscle pulls the neck round from frame 2 (a soft, slow spring, nearly
    critically damped - all that mass starts slowly, keeps going and comes to rest without a wobble);
    the head hangs on the neck and lags its acceleration, so it dips into a gentle nod as the neck
    brakes, and settles."""
    if 'turn' not in _G_MOT:
        tr = PM.Track(n, fps, loop=False)
        yaw = PM.spring(tr, lambda t: 1.0 if t >= 0.2 else 0.0, 0.62, 0.92, x0=0.0)
        nod = PM.follow(tr, tr.accel(yaw) * 100.0, 0.7, 0.7, gain=0.11)
        yaw[-1] = 1.0 if abs(yaw[-1] - 1) < 0.02 else yaw[-1]
        _G_MOT['turn'] = (tr.frames(yaw), tr.frames(nod))
    return _G_MOT['turn']


def g_turn(f, n=28):
    """One continuous turn from the side view, through three-quarter, to facing you: the neck arches
    over and the head comes down toward you, the eyes open from half-lidded and find you; a slow
    blink part-way, a small settling nod at the end (the head's own inertia as the neck stops)."""
    t = f / n
    ys, nods = _g_turn_motion(n)
    s = float(np.clip(ys[f], 0.0, 1.0))
    lid = slow_blink(f, 7, LID_CALM + (LID_FACE - LID_CALM) * float(smooth01((f - 12) / 10.0)))
    nod = float(nods[f])
    return Pose(t=t, tail=t, yaw=s, lid=lid, glow=0.5 + 0.2 * s, drift=1.0 + 0.35 * math.sin(math.pi * s),
                sway=0.9 + 0.2 * math.sin(math.pi * s), pitch=nod, breath=breathing(t, 0.6)), {}


def g_face(f, n=20):
    t = f / n
    return Pose(t=t, tail=t, yaw=1.0, lid=slow_blink(f, 11, LID_FACE), glow=0.6 + 0.2 * math.sin(2 * math.pi * t),
                breath=breathing(t), pitch=breathing(t, 0.7), sway=0.9), {}


def g_speak(f, n=16):
    t = f / n
    jaw = 0.3 * (0.5 - 0.5 * math.cos(2 * math.pi * 2 * t)) * (1.0 if f < 8 else 0.7)    # a low, unhurried voice
    return Pose(t=t, tail=t, yaw=1.0, lid=LID_FACE + 0.03, jaw=jaw, glow=0.65 + 0.15 * math.sin(4 * math.pi * t),
                sway=0.9, pitch=-1.0 * jaw + breathing(t, 0.4), breath=breathing(t, 0.6)), {}


RISE_H = 300.0


def g_rise(f, n=24):
    """It rises out of the deep: a buoyant heavy body on a soft, well-damped spring - it starts slowly,
    surges up, brakes as it breaks the surface and settles with one small overshoot, no wobble."""
    t = f / n
    if 'rise' not in _G_MOT:
        tr = PM.Track(n, 10, loop=False)
        _G_MOT['rise'] = tr.frames(PM.spring(tr, 0.0, 0.44, 0.8, x0=RISE_H))
    rise = float(_G_MOT['rise'][f])
    if rise < 0:                                   # the last of the overshoot eases out by the end
        rise *= 1 - float(smooth01((f - 18) / 5.0))
    lid = {19: 0.1, 20: 0.2, 21: 0.3}.get(f, 0.0 if f < 19 else LID_CALM)
    splash = float(np.clip((f - 4) / 12.0, 0, 1)) if 4 <= f <= 16 else 0.0
    return Pose(t=t, tail=t, rise=rise, lid=lid, glow=0.2 + 0.03 * f, sway=1.2 - 0.015 * f), \
        dict(splash=splash, seed=f, streams=float(np.clip((22 - f) / 14.0, 0, 1)) if f > 6 else 0.0,
             bubbles=(f < 8))


def g_sink(f, n=24):
    t = f / n
    lid = {0: LID_CALM, 1: 0.28, 2: 0.18, 3: 0.08}.get(f, 0.0)
    # it lets itself go: from rest at frame 4 its weight takes it down, gathering speed against the
    # water's drag (it never jerks: the speed builds from nothing)
    tau = max(0.0, (f - 4) / 10.0)
    (_, rise), _ = PM.drag_motion(tau, (0.0, 0.0), (0.0, 0.0), (0.0, 440.0), 1.1)
    rise = min(RISE_H, rise)
    splash = float(np.clip((f - 9) / 12.0, 0, 1)) if 9 <= f <= 21 else 0.0
    return Pose(t=t, tail=t, rise=rise, lid=lid, glow=0.5 - 0.02 * f, sway=0.9 + 0.015 * f), \
        dict(splash=splash, seed=40 + f, streams=0.5 if 4 <= f < 14 else 0.0, bubbles=(f > 14))


G_ANIMS = {           # name: (frames, fps, script)
    'idle': (24, 8, g_idle),
    'turn_to_you': (28, 10, g_turn),
    'facing_idle': (20, 8, g_face),
    'speak': (16, 8, g_speak),
    'rise': (24, 10, g_rise),
    'sink': (24, 10, g_sink),
}


def guardian_frame(name, f):
    n, fps, fn = G_ANIMS[name]
    p, fx = fn(f, n)
    a, b, info = draw_guardian(p, splash=fx.get('splash', 0.0), seed=fx.get('seed', 0))
    if fx.get('streams'):
        a = streams(a, b.m & (b.P[..., 1] >= 0) & (a[..., 3] == 255), b, p['t'], fx['streams'], seed=f)
    if fx.get('bubbles'):
        a = bubbles(a, GOX, GOY - 2, p['t'], 7, seed=f + 9)
    if not crossings(info['tubes']) and p['rise'] > 0:              # all under: only rings remain
        H, W = a.shape[:2]
        foam = R('foam')
        for j in range(3):
            fr_ = (p['t'] * 1.5 + j / 3.0) % 1.0
            R_ = 20 + 40 * fr_
            ring, ang, _ = ellipse_ring(H, W, GOX, GOY, R_, R_ * SP * 1.25, 1.0)
            put_px(a, ring & (np.cos(ang * 9 + j) > -0.2 + fr_) & (a[..., 3] < 200), foam[2 if fr_ < 0.5 else 1],
                   int(170 * (1 - fr_)) + 40)
    return a


# ================================================================ output
def _sheet(frames, max_w=4096):
    h, w = frames[0].shape[:2]
    n = len(frames)
    cols = max(1, min(n, max_w // w))
    rows = (n + cols - 1) // cols
    sh = np.zeros((rows * h, cols * w, 4), np.uint8)
    for i, fr in enumerate(frames):
        r, c = divmod(i, cols)
        sh[r * h:(r + 1) * h, c * w:(c + 1) * w] = fr
    return sh, cols


def backdrop(w, h, water_y, kind='river'):
    """A plain river backdrop for the previews only: a dark far bank, then the pool."""
    bg = np.zeros((h, w, 4), np.uint8)
    bg[..., 3] = 255
    bank = np.array([52, 66, 58])
    for y in range(h):
        if y < water_y:
            c = bank + (y / max(1, water_y)) * np.array([8, 10, 6])
        else:
            k = (y - water_y) / max(1, h - water_y)
            c = np.array([34, 74, 80]) * (1 - k) + np.array([16, 40, 52]) * k
        bg[y, :, :3] = c.astype(np.uint8)
    for y in range(water_y + 3, h, 7):                       # a few flat glints on the surface
        for x in range((y * 37) % 23, w, 41):
            bg[y, x:x + 5, :3] = np.minimum(255, bg[y, x:x + 5, :3].astype(int) + 14)
    return bg


def gif_save(path, frames, fps, scale=3, bg=None):
    ims = []
    for fr in frames:
        im = Image.fromarray(fr, 'RGBA')
        if bg is not None:
            b_ = Image.fromarray(bg, 'RGBA')
            b_.alpha_composite(im)
            im = b_
        ims.append(im.convert('RGB').resize((im.width * scale, im.height * scale), Image.NEAREST))
    # one shared palette so the colours do not jump between frames
    probe = Image.new('RGB', (ims[0].width, ims[0].height * min(4, len(ims))))
    for i in range(min(4, len(ims))):
        probe.paste(ims[i * len(ims) // min(4, len(ims))], (0, ims[0].height * i))
    pal = probe.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in ims]
    q[0].save(path, save_all=True, append_images=q[1:], duration=int(round(1000 / fps)), loop=0, disposal=1)


def compact_json(obj):
    import re
    txt = json.dumps(obj, indent=1)
    return re.sub(r'\[\s+(-?[\d.]+),\s+(-?[\d.]+)\s+\]', r'[\1, \2]', txt) + '\n'


def save_anim(folder, name, anim, frames, fps, anchor, extra=None, water_y=None):
    os.makedirs(folder, exist_ok=True)
    base = os.path.join(folder, f'{name}_{anim}')
    sh, cols = _sheet(frames)
    h, w = frames[0].shape[:2]
    Image.fromarray(sh, 'RGBA').save(base + '_sheet.png', optimize=True)
    Image.fromarray(frames[0], 'RGBA').save(base + '.png', optimize=True)
    Image.fromarray(frames[0], 'RGBA').resize((w * 3, h * 3), Image.NEAREST).save(base + '_3x.png', optimize=True)
    meta = dict(name=name, anim=anim, frames=len(frames), fps=fps, w=w, h=h, sheet_cols=cols,
                anchor=[int(anchor[0]), int(anchor[1])])
    if extra:
        meta.update(extra)
    with open(base + '.json', 'w') as fh:
        fh.write(compact_json(meta))
    bg = backdrop(w, h, water_y if water_y is not None else h)
    gif_save(base + '.gif', frames, fps, 3, bg)
    return meta


# ---------------------------------------------------------------- the guardian's dialogue portrait
PORTRAIT = 192
P_ZOOM = 1.12
P_AT = (100, 80)                 # where the head's origin sits in the portrait


def portrait_frame(p):
    """The guardian facing you, head and shoulders, drawn natively at 192 px (finer scales)."""
    fr = head_frame(p)
    O = fr[0]
    ox = P_AT[0] - P_ZOOM * O[0]
    oy = P_AT[1] + P_ZOOM * (O[1] * CP - O[2] * SP)
    a, b, info = draw_guardian(p, zoom=P_ZOOM, W=PORTRAIT, H=PORTRAIT, ox=ox, oy=oy, detail=1.45, water=False)
    return a


def portrait_backdrop(a):
    """A framed variant: the portrait over a dark pool disc with a faint glow behind the head."""
    S_ = PORTRAIT
    yy, xx = np.mgrid[0:S_, 0:S_]
    bg = np.zeros((S_, S_, 4), np.uint8)
    pool = R('pool')
    d = np.hypot(xx + 0.5 - S_ / 2, (yy + 0.5 - S_ * 0.44) * 1.05) / (S_ * 0.5)
    k = np.clip((d * 4.2).astype(int), 0, 4)
    bg[..., :3] = pool[np.clip(4 - k, 0, 5)]
    bg[..., 3] = 255
    rim = (xx < 2) | (yy < 2) | (xx >= S_ - 2) | (yy >= S_ - 2)
    bg[rim, :3] = R('beadwood')[1]
    bg[((xx == 2) | (yy == 2) | (xx == S_ - 3) | (yy == S_ - 3)) & ~rim, :3] = R('gold')[2]
    im = Image.fromarray(bg, 'RGBA')
    im.alpha_composite(Image.fromarray(a, 'RGBA'))
    out = np.array(im)
    out[rim] = bg[rim]
    out[((xx == 2) | (yy == 2) | (xx == S_ - 3) | (yy == S_ - 3)) & ~rim] = bg[((xx == 2) | (yy == 2) | (xx == S_ - 3) | (yy == S_ - 3)) & ~rim]
    return out


P_ANIMS = {
    'portrait_idle': (16, 8, lambda f, n: Pose(t=f / n, yaw=1.0, lid=slow_blink(f, 9, LID_FACE),
                                                glow=0.6 + 0.2 * math.sin(2 * math.pi * f / n), sway=0.7,
                                                breath=breathing(f / n), pitch=breathing(f / n, 0.6))),
    'portrait_speak': (12, 8, lambda f, n: Pose(t=f / n, yaw=1.0, lid=LID_FACE + 0.03, glow=0.7, sway=0.7,
                                                 jaw=0.3 * (0.5 - 0.5 * math.cos(2 * math.pi * 2 * f / n)) * (1.0 if f < 6 else 0.7))),
}


def rebuild_guardian(out=None, log=print):
    out = out or os.path.join(OUT, 'eel_guardian')
    frames = {}
    for name, (n, fps, fn) in G_ANIMS.items():
        frames[name] = [guardian_frame(name, f) for f in range(n)]
        log(f'  guardian {name}: {n} frames')
    x0, y0, x1, y1 = G_CROP                                   # fixed: the scene reads this frame size and anchor
    for name, fr in frames.items():
        lost = sum(int((f_[..., 3] > 0).sum() - (f_[y0:y1, x0:x1, 3] > 0).sum()) for f_ in fr)
        if lost:
            log(f'  guardian {name}: {lost} px fall outside the frame')
    anchor = (GOX - x0, GOY - y0)
    metas = []
    for name, fr in frames.items():
        n, fps, fn = G_ANIMS[name]
        fr = [f[y0:y1, x0:x1] for f in fr]
        metas.append(save_anim(out, 'eel_guardian', name, fr, fps, anchor,
                               extra=dict(anchor_is='the water line under the neck', water_y=int(anchor[1]),
                                          note='the coil and tail cross the surface further back; under-water '
                                               'parts are drawn with alpha (3 steps)'),
                               water_y=int(anchor[1]) - 40))
    # the dialogue portrait: a still, a blink loop and a speaking loop, plain and framed
    for name, (n, fps, fn) in P_ANIMS.items():
        fr = [portrait_frame(fn(f, n)) for f in range(n)]
        metas.append(save_anim(out, 'eel_guardian', name, fr, fps, (PORTRAIT // 2, PORTRAIT // 2),
                               extra=dict(anchor_is='portrait centre'), water_y=PORTRAIT))
        framed = [portrait_backdrop(f) for f in fr]
        save_anim(out, 'eel_guardian', name + '_framed', framed, fps, (PORTRAIT // 2, PORTRAIT // 2),
                  extra=dict(anchor_is='portrait centre'), water_y=PORTRAIT)
        if name == 'portrait_idle':
            Image.fromarray(fr[0], 'RGBA').save(os.path.join(out, 'eel_guardian_portrait.png'))
            Image.fromarray(framed[0], 'RGBA').save(os.path.join(out, 'eel_guardian_portrait_framed.png'))
            Image.fromarray(framed[0], 'RGBA').resize((PORTRAIT * 3, PORTRAIT * 3), Image.NEAREST).save(
                os.path.join(out, 'eel_guardian_portrait_framed_3x.png'))
        log(f'  guardian {name}: {n} frames')
    return metas


# ================================================================ THE PLUM-SEED FISH
def worley(x, y, seed=0.0):
    """Distances to the nearest and second-nearest jittered cell point (unit cells), and its id."""
    ix, iy = np.floor(x), np.floor(y)
    d1 = np.full(x.shape, 9.0)
    d2 = np.full(x.shape, 9.0)
    idn = np.zeros(x.shape)
    for oy_ in (-1, 0, 1):
        for ox_ in (-1, 0, 1):
            cx, cy = ix + ox_, iy + oy_
            px_ = cx + 0.15 + 0.7 * hash2(cx, cy, seed)
            py_ = cy + 0.15 + 0.7 * hash2(cx, cy, seed + 7.3)
            d = np.hypot(x - px_, y - py_)
            closer = d < d1
            d2 = np.where(closer, d1, np.minimum(d2, d))
            idn = np.where(closer, cx * 131 + cy, idn)
            d1 = np.where(closer, d, d1)
    return d1, d2, idn


(F_BODY, F_EYE, F_TAIL, F_DORSAL, F_PEC, F_PELV, F_ANAL, F_SEED, F_CORD) = range(31, 40)


def vec3(a, b, c):
    return np.stack(np.broadcast_arrays(a, b, c), -1)
F_THIN = (F_CORD,)
F_LEN, F_RY, F_RZ = 17.0, 13.5, 11.0


def fish_pose(**kw):
    p = dict(yaw=math.radians(70), pitch=0.0, roll=0.0, t=0.0, tail=1.0, fins=1.0, pec_up=0.0, bob=0.0,
             happy=0.0, mouth=0.0, gift=False, x=0.0, y=0.0, z=0.0, eye_shut=0.0)
    p.update(kw)
    return p


def fish_rot(p):
    """Fish frame -> world rotation: yaw about y (0 = facing you, +90 = facing right), pitch nose up,
    roll about its own axis."""
    cy, sy = math.cos(p['yaw']), math.sin(p['yaw'])
    cp, sp = math.cos(p['pitch']), math.sin(p['pitch'])
    cr, sr = math.cos(p['roll']), math.sin(p['roll'])
    Rr = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])           # roll about the fish's x
    Rp = np.array([[cp, -sp, 0], [sp, cp, 0], [0, 0, 1]])           # pitch about its z
    # fish x (forward) -> world: yaw 0 means forward = +z (toward you)
    Ry = np.array([[sy, 0, -cy], [0, 1, 0], [cy, 0, sy]])
    return Ry @ Rp @ Rr


def fish_world(p, P):
    M = fish_rot(p)
    return P @ M.T + np.array([p['x'], p['y'] + p['bob'], p['z']])


def build_fish(p, zoom=1.0):
    cl = Cloud()
    T = 2 * math.pi * p['t']
    M = fish_rot(p)
    off = np.array([p['x'], p['y'] + p['bob'], p['z']])
    W_ = lambda P: P @ M.T + off
    Wn = lambda N: N @ M.T
    # the plum stone body: an egg, fuller in front, pointed behind, the stone's seam as a keel ridge
    ns, nph = int(90 * zoom * 2), int(160 * zoom * 2)
    s = np.linspace(-1, 1, ns)[:, None]
    ph = np.linspace(-math.pi, math.pi, nph, endpoint=False)[None, :]
    prof_ = np.where(s > 0, np.sqrt(np.clip(1 - s * s, 0, 1)), np.clip(1 - s * s, 0, 1) ** 0.62)
    prof_ = prof_ * (1 + 0.06 * np.sin(math.pi * (s + 1) / 2))
    cy_, sy_ = np.cos(ph), np.sin(ph)
    ry = np.where(sy_ < 0, F_RY * 1.1, F_RY)                       # the round, full belly
    keel = 1.5 * np.exp(-(cy_ / 0.15) ** 2) * prof_
    x = s * F_LEN + 0 * ph
    y = (ry * prof_ + keel) * sy_
    z = (F_RZ * prof_ + 0.2 * keel) * cy_
    P = np.stack([x, y, z], -1)
    N = grid_normals(P, outward=np.stack([x, 0 * x, 0 * x], -1))
    cl.add(W_(P), Wn(N), F_BODY, x, ph + 0 * x, a=sy_ + 0 * x, b=cy_ + 0 * x)
    # big glossy eyes, bulging a little
    for side in (1, -1):
        c = np.array([10.5, 4.0, side * 8.0])
        sphere(cl, W_(c[None, :])[0], 4.3, F_EYE, zoom, axis=Wn(np.array([0.55, 0.12, side * 0.83])), tag=side)
    # fins: translucent goldfish veils
    sw = p['fins']
    # the double tail, splayed, long and ruffled
    for side in (1, -1):
        base = np.array([[-15.5, 5.5, 0.0], [-16.8, 0.0, 0.0], [-15.5, -5.5, 0.0]])
        out = np.array([[-0.8, 0.5, side * 0.35], [-1.0, 0.0, side * 0.5], [-0.75, -0.55, side * 0.35]])
        ln = np.array([20.0, 25.0, 22.0])
        ph0 = T + side * 0.6
        wave = (lambda ph0, side: lambda u, t, P_: vec3(
            0 * u * t, np.sin(ph0 * 1 + t * 3.2) * 2.2 * t * sw, (np.sin(ph0 + t * 2.6 + u * 2) * 3.0 * t * p['tail']
                                                                 + side * 1.5 * t ** 2)))(ph0, side)
        cl_t = Cloud()
        sheet(cl_t, base, out, ln, F_TAIL, zoom, wave=wave, edge=ragged(60 + side, teeth=5, depth=0.12, notch=0.1))
        ch = cl_t.chunks[0]
        ch['P'] = W_(ch['P']).astype(np.float32)
        ch['N'] = Wn(ch['N']).astype(np.float32)
        ch['N'][(ch['N'] @ VIEW) < 0] *= -1
        cl.chunks.append(ch)
    def fin(part, base, out, ln, ph0, amp, edge_seed, a_tag=0.0, flip_lat=1.0):
        cl_f = Cloud()
        wave = lambda u, t, P_: vec3(0 * u * t, 0 * u * t, np.sin(ph0 + t * 3 + u * 2.5) * amp * t * flip_lat)
        sheet(cl_f, np.array(base, float), np.array(out, float), np.array(ln, float), part, zoom, wave=wave,
              edge=ragged(edge_seed, teeth=3, depth=0.14, notch=0.1), a_tag=a_tag)
        ch = cl_f.chunks[0]
        ch['P'] = W_(ch['P']).astype(np.float32)
        ch['N'] = Wn(ch['N']).astype(np.float32)
        ch['N'][(ch['N'] @ VIEW) < 0] *= -1
        cl.chunks.append(ch)
    # dorsal fin: tall and flowing back
    fin(F_DORSAL, [[5, 13.2, 0], [-2, 14.2, 0], [-9, 11.6, 0], [-13, 7.5, 0]],
        [[-0.25, 1, 0], [-0.5, 1, 0], [-0.8, 0.8, 0], [-1, 0.45, 0]], [12, 15, 14, 9], T + 1.0, 2.0 * sw, 71)
    # pectoral fins: little round paddles (raised to hold the gift)
    up = p['pec_up']
    for side in (1, -1):
        paddle = math.sin(T * 2 + side) * 0.35 * sw
        o = np.array([-0.55 + 0.75 * up, -0.35 + 1.5 * up + paddle * (1 - up), side * (0.75 - 0.05 * up)])
        fin(F_PEC, [[8.5, -5.5 + 4 * up, side * 9.5], [5.5, -8.0 + 4 * up, side * 9.0]], [o, o],
            [8.5 + 5 * up, 7.5 + 4 * up], T * 2 + side, 1.0 * sw, 80 + side, flip_lat=side)
        fin(F_PELV, [[1.5, -13.0, side * 4.0], [-1.5, -13.5, side * 3.5]], [[-0.4, -1, side * 0.5]] * 2, [8, 7],
            T * 2 + 1 + side, 1.2 * sw, 84 + side, flip_lat=side)
        fin(F_ANAL, [[-8.5, -11.5, side * 2.5], [-12.0, -9.0, side * 2.0]], [[-0.7, -0.8, side * 0.4]] * 2, [9, 8],
            T * 2 + 2 + side, 1.4 * sw, 88 + side, flip_lat=side)
    return cl


def paint_fish(b, p, zoom=1.0):
    img = Img(b.H, b.W)
    v = light_of(b, amb=0.16, wrap=0.4)
    sp = spec_of(b, 30)
    ao = occlusion(b, 1.6, 5.0)
    sh = b.shadow
    body = b.part == F_BODY
    # the stone: lengthwise wrinkles (stretched Worley cells), ridges catch the light, grooves are dark
    x, ph = b.u, b.v
    arc = ph * 10.5
    d1, d2, idn = worley(x / 5.4 + 0.3, arc / 4.2, 3.0)
    wav = arc / 2.3 + 2.6 * fbm(x / 7.0, arc / 7.0, 4.0) + 0.5 * np.sin(x / 3.0)
    fw = np.abs(np.sin(wav))
    groove = (fw < 0.2) & (np.abs(x) < 14.5)                     # wavy furrows running along the stone
    ridge = (fw >= 0.2) & (fw < 0.42) & (np.cos(wav) > 0)
    groove = groove | ((d2 - d1) < 0.06) & (np.abs(x) < 12)      # and a few cross-links
    dors = np.clip(b.a, -1, 1)                 # +1 on the back, -1 on the belly
    keel = np.abs(b.b) < 0.12
    key = (idn * 8).astype(np.int64)
    vc = cell_mean(key, v, body)
    tone = 0.3 + vc * 4.1 + 3.6 * (1 - dors) * 0.5 + 0.3 * (hash2(idn, 1.0, 2.0) - 0.5)
    ti = np.clip(np.floor(tone), 1, 8).astype(int)
    ti = ti - 2 * groove + 1 * (ridge & (v > 0.6)) + 1 * keel - 1 * sh - np.round(1.2 * ao).astype(int)
    img.ramp(body, 'plum', ti)
    img.ramp(body & keel & (v > 0.4) & ~sh, 'plum', np.clip(ti + 1, 0, 8))
    img.ramp(body & (sp > 0.42) & ~sh & ~groove, 'plum', np.where(sp > 0.75, 8, 7))             # glossy
    # a soft blush on the cheeks
    cheek = body & (x > 6) & (x < 13) & (dors < -0.05) & (dors > -0.55) & (np.abs(b.b) > 0.55)
    img.ramp(cheek & ~groove, 'veil', 3 + (v > 0.6))
    # gill line
    gill = body & (np.abs(x - (4.0 - 2.0 * dors ** 2)) < 0.45) & (np.abs(dors) < 0.75) & (np.abs(b.b) > 0.45)
    img.ramp(gill, 'plum', np.clip(ti - 2, 0, 8))
    # fins: translucent veils, deep orange at the root, pale cream at the edge, darker rays
    fin = np.isin(b.part, (F_TAIL, F_DORSAL, F_PEC, F_PELV, F_ANAL))
    nr = np.where(b.part == F_TAIL, 9.0, np.where(b.part == F_DORSAL, 7.0, 4.0))
    rp = b.u * nr
    ray = np.abs(rp - np.round(rp)) < 0.1
    vf = 0.5 + 0.5 * np.clip(b.N @ LIGHT * 0.5 + 0.5, 0, 1)
    fi = np.clip(np.floor(1.3 + 4.4 * np.clip(b.v, 0, 1) ** 0.8 + 1.6 * (vf - 0.5) + 0.3 * np.sin(rp * 6.28 + b.v * 5)), 1, 6).astype(int)
    fi = fi - 1 * ray * (b.v < 0.85) - 1 * sh
    img.ramp(fin, 'veil', fi)
    img.ramp(fin & (b.v > 0.9), 'veil', 6)
    # eyes: deep glossy black-violet with a gold ring and big catchlights (drawn after, in screen space)
    eye = b.part == F_EYE
    img.ramp(eye, 'fisheye', np.clip(np.floor(v * 3.5), 0, 3).astype(int))
    return img


def fish_eye_stamps(img, b, p, zoom, ox, oy):
    """Cute glossy eyes: the ring, the pupil, two catchlights - or happy closed arcs."""
    M = fish_rot(p)
    off = np.array([p['x'], p['y'] + p['bob'], p['z']])
    eye = b.part == F_EYE
    gold, dark, glw = RIVER_RAMPS['gold'], RIVER_RAMPS['fisheye'], RIVER_RAMPS['glow']
    for side in (1, -1):
        c = np.array([10.5, 4.0, side * 8.0])
        dirn = _norm(np.array([0.55, 0.12, side * 0.83]))
        n = _norm(M @ dirn)
        face = float(n @ VIEW)
        cw = M @ (c + 4.3 * dirn) + off
        X, Y, D = project(cw, zoom, ox, oy)
        Xi, Yi = int(X), int(Y)
        if face < 0.05 or not (0 <= Xi < b.W and 0 <= Yi < b.H) or not eye[max(0, Yi - 1):Yi + 2, max(0, Xi - 1):Xi + 2].any():
            continue
        r = 4.5 * zoom
        rx = r * max(0.55, face) ** 0.5
        for py in range(int(Y - r - 1), int(Y + r + 2)):
            for px in range(int(X - rx - 1), int(X + rx + 2)):
                if not (0 <= px < b.W and 0 <= py < b.H) or not eye[py, px]:
                    continue
                dx, dy = (px + 0.5 - X) / rx, (py + 0.5 - Y) / r
                d = math.hypot(dx, dy)
                if p['happy'] > 0.5:
                    if d < 1.05:
                        col = RIVER_RAMPS['plum'][3] if dy > 0.05 else None
                        arc_ = abs(math.hypot(dx, dy + 0.55) - 0.75) < 0.26 and dy < 0.25
                        img.rgb[py, px] = dark[0] if arc_ else RIVER_RAMPS['plum'][4 if dy < 0.2 else 3]
                        img.keep[py, px] = True
                    continue
                if d < 1.08:
                    col = gold[3] if d > 0.78 and dy > -0.1 else (gold[1] if d > 0.78 else dark[0] if d < 0.6 else dark[1])
                    img.rgb[py, px] = col
                    img.keep[py, px] = True
        if p['happy'] <= 0.5:
            for gx, gy, c_, sz in ((-0.38, -0.4, glw[5], 2 if zoom >= 1.5 or r > 3 else 1), (0.4, 0.38, glw[4], 1)):
                qx, qy = int(X + gx * rx), int(Y + gy * r)
                for k in range(sz):
                    for k2 in range(sz):
                        if 0 <= qx + k < b.W and 0 <= qy + k2 < b.H and eye[qy + k2, qx + k]:
                            img.rgb[qy + k2, qx + k] = c_
                            img.keep[qy + k2, qx + k] = True


def fish_mouth(img, b, p, zoom, ox, oy):
    """A tiny pursed 'o' at the front of the stone."""
    M = fish_rot(p)
    off = np.array([p['x'], p['y'] + p['bob'], p['z']])
    tip = M @ np.array([F_LEN + 0.2, -1.5, 0.0]) + off
    n = M @ np.array([1.0, 0, 0])
    if n @ VIEW < -0.3:
        return
    X, Y, D = project(tip, zoom, ox, oy)
    Xi, Yi = int(X), int(Y)
    if not (1 <= Xi < b.W - 2 and 1 <= Yi < b.H - 2):
        return
    o = p['mouth']
    pts = [(0, 0)] + ([(1, 0)] if (o > 0.4 or n @ VIEW > 0.5) else []) + ([(0, 1), (1, 1)] if o > 0.7 else [])
    if n @ VIEW < 0.5:
        Xi -= 1 if n[0] > 0 else -1
    for dx, dy in pts:
        img.rgb[Yi + dy, Xi + dx] = RIVER_RAMPS['maw'][1]
        img.al[Yi + dy, Xi + dx] = 255
        img.keep[Yi + dy, Xi + dx] = True
    for dx, dy in ((-1, 0), (0, -1), (1, -1)):
        if img.al[Yi + dy, Xi + dx] and not img.keep[Yi + dy, Xi + dx]:
            img.rgb[Yi + dy, Xi + dx] = RIVER_RAMPS['veil'][2]


# ================================================================ PLUM SEEDS (the special item)
L2 = _norm(np.array([-0.62, -0.68, 0.62]))      # screen-space light for flat painted items (x right, y down)


def paint_stone(a, keep, cx, cy, hl, hw, ang, detail=1.0, seed=0, ramp='plumpit', shine=None):
    """One glossy plum stone: an almond with a pointed tip, wrinkled, its seam along the upper
    edge, a wet glint. hl/hw: half length / half width in px, ang: tilt of the long axis."""
    H, W = a.shape[:2]
    rmp = R(ramp)
    ca, sa = math.cos(ang), math.sin(ang)
    Rr = int(hl + 2)
    for py in range(int(cy - Rr), int(cy + Rr) + 1):
        for px in range(int(cx - Rr), int(cx + Rr) + 1):
            if not (0 <= px < W and 0 <= py < H):
                continue
            dx, dy = px + 0.5 - cx, py + 0.5 - cy
            u = (dx * sa - dy * ca) / hl          # +1 at the tip (up along the axis)
            vv = (dx * ca + dy * sa) / hw
            wv = (1 - min(1.0, u * u)) ** (0.5 + 0.3 * max(0.0, u)) * (1 - 0.12 * u)
            if abs(u) > 1 or abs(vv) > wv:
                continue
            nv = vv / max(wv, 1e-3)
            sx = nv * ca + u * 0.55 * sa
            sy = nv * sa - u * 0.55 * ca
            sz = math.sqrt(max(0.05, 1 - min(0.95, sx * sx + sy * sy)))
            n = np.array([sx, sy, sz])
            n /= np.linalg.norm(n)
            lit = float(n @ L2)
            k = 1 + lit * 4.4
            if detail >= 1:
                d1, d2, _ = worley(np.array(u * 2.6 * detail + seed), np.array(nv * 1.6 * detail), 5.0 + seed)
                if float(d2 - d1) < 0.12:
                    k -= 1.2
                elif float(d2 - d1) < 0.26 and lit > 0.5:
                    k += 0.6
                if abs(nv - 0.62) < 0.09 * (2 if hw < 6 else 1) and u > -0.75:
                    k += 1.0                                              # the seam ridge
            if abs(nv) > 0.82 and (sx + sy) > 0.3:
                k -= 1                                                    # the dark rim on the shadow side
            edge_ = (wv - abs(vv)) * hw < 1.0 or (1 - abs(u)) * hl < 1.0
            if edge_:
                k = min(k, 1.0 if (sx + sy) > -0.2 else 2.0)             # each stone keeps its own outline
            ki = int(np.clip(k, 0, len(rmp) - 1))
            if shine is not None and shine(px, py):
                ki = min(len(rmp) - 1, ki + 2)
            a[py, px, :3] = rmp[ki]
            a[py, px, 3] = 255
    # the wet glint
    gx = cx + (-0.4 * ca) * hw + 0.28 * hl * sa
    gy = cy + (-0.4 * sa) * hw - 0.28 * hl * ca
    pts = [(0, 0)] + ([(0, 1), (1, 1), (1, 2)] if hl >= 8 else ([(0, 1)] if hl >= 5 else []))
    for k_, (ox_, oy_) in enumerate(pts):
        gxi, gyi = int(gx) + ox_, int(gy) + oy_
        if 0 <= gxi < W and 0 <= gyi < H and a[gyi, gxi, 3]:
            a[gyi, gxi, :3] = R('gold')[5] if k_ == 0 else rmp[-1]
            keep[gyi, gxi] = True


def paint_cord(a, keep, pts, width, bow=None, tails=None, t=0.0):
    """The red cord: a twisted band through pts, a knot, a little bow and two tails."""
    tas = R('tassel')
    H, W = a.shape[:2]
    C = catmull(pts, 24)
    for i, (x, y) in enumerate(C):
        for w_ in range(width):
            xi, yi = int(x), int(y) + w_
            if 0 <= xi < W and 0 <= yi < H:
                tw = (xi + yi + w_) % 3 == 0
                a[yi, xi, :3] = tas[(2 if w_ == width - 1 else 4) - (1 if tw else 0)]
                a[yi, xi, 3] = 255
                keep[yi, xi] = True
    if bow:
        bx, by, s = bow
        for (dx, dy, rx, ry) in ((-s * 1.05, -s * 0.55, s * 0.95, s * 0.75), (s * 1.05, -s * 0.55, s * 0.95, s * 0.75)):
            for py in range(int(by + dy - ry - 1), int(by + dy + ry + 2)):
                for px in range(int(bx + dx - rx - 1), int(bx + dx + rx + 2)):
                    if not (0 <= px < W and 0 <= py < H):
                        continue
                    d = math.hypot((px + 0.5 - bx - dx) / rx, (py + 0.5 - by - dy) / ry)
                    if d < 1.0:
                        inner = d < 0.42 and s >= 2.5
                        rim_ = d > 0.78
                        lit = (px - bx - dx) + (py - by - dy) < 0
                        a[py, px, :3] = tas[0 if inner else (2 if rim_ and not lit else (5 if lit and not rim_ else 3))]
                        a[py, px, 3] = 255
                        keep[py, px] = True
        for py in range(int(by - s * 0.6), int(by + s * 0.6) + 1):
            for px in range(int(bx - s * 0.5), int(bx + s * 0.5) + 1):
                if 0 <= px < W and 0 <= py < H:
                    a[py, px, :3] = tas[4 if (px - bx) + (py - by) < 0 else 2]
                    a[py, px, 3] = 255
                    keep[py, px] = True
    for tl in (tails or []):
        C = catmull(tl, 10)
        for i, (x, y) in enumerate(C):
            xi, yi = int(x), int(y)
            if 0 <= xi < W and 0 <= yi < H:
                a[yi, xi, :3] = tas[3 if i < len(C) - 3 else 2]
                a[yi, xi, 3] = 255
                keep[yi, xi] = True


def glow_halo(a, rings=((1, 120), (2, 64), (3, 30)), col=None, pulse=1.0):
    """A faint golden glow round the silhouette, in alpha steps (outside only)."""
    col = R('gold') if col is None else col
    m = a[..., 3] > 0
    out = a.copy()
    prev = m
    for k, (r, al) in enumerate(rings):
        grown = ndi.binary_dilation(m, iterations=r)
        ring = grown & ~prev & (out[..., 3] == 0)
        out[ring, :3] = col[4 - min(k, 1)]
        out[ring, 3] = int(np.clip(al * pulse, 0, 255))
        prev = grown
    return out


def seed_bundle(size, f=0, n=8, glow=True):
    """The Plum Seeds icon, drawn for its size: 64 (four stones, wrinkles, seam, twisted cord and
    a bow), 32 (three stones, a knot), or the little gift the fish holds (16)."""
    a = np.zeros((size, size, 4), np.uint8)
    keep = np.zeros((size, size), bool)
    t = f / n
    sweep = -size * 0.3 + (size * 1.9) * min(1.0, t / 0.7)
    shine = (lambda px, py: 0 <= (px + py) - sweep < max(1.5, size / 24)) if f < n * 0.75 else None
    if size >= 48:
        s = size / 64
        stones = [(20.5, 31, 11.5, 7.6, -0.5, 1), (43.5, 31, 11.5, 7.6, 0.5, 2), (32, 27.5, 13.0, 8.6, 0.0, 3)]
        for (x, y, hl, hw, ang, sd) in stones:
            paint_stone(a, keep, x * s, y * s, hl * s, hw * s, ang, 1.0, sd, shine=shine)
        paint_cord(a, keep, [(13 * s, 39 * s), (22 * s, 41.5 * s), (32 * s, 42 * s), (42 * s, 41.5 * s), (51 * s, 39 * s)],
                   2, bow=(32 * s, 42 * s, 4.4 * s),
                   tails=[[(31 * s, 44 * s), (29 * s, 50 * s), (27 * s, 57 * s)], [(33 * s, 44 * s), (35.5 * s, 50 * s), (38 * s, 56 * s)]])
        rings = ((1, 84), (2, 48), (3, 24), (4, 10))
    elif size >= 24:
        s = size / 32
        for (x, y, hl, hw, ang, sd) in ((10.5, 15, 6.2, 4.2, -0.5, 1), (21.5, 15, 6.2, 4.2, 0.5, 2),
                                        (16, 13.5, 7.0, 4.7, 0.0, 3)):
            paint_stone(a, keep, x * s, y * s, hl * s, hw * s, ang, 0.6, sd, shine=shine)
        paint_cord(a, keep, [(8 * s, 19 * s), (16 * s, 20.5 * s), (24 * s, 19 * s)], 1,
                   tails=[[(15.5 * s, 21 * s), (14.5 * s, 24 * s), (13.5 * s, 26 * s)], [(16.5 * s, 21 * s), (17.5 * s, 24 * s), (18.5 * s, 26 * s)]])
        for (dx, dy) in ((15, 20), (16, 20), (15, 21), (16, 21)):
            a[int(dy * s), int(dx * s), :3] = R('tassel')[4 if (dx + dy) % 2 else 3]
        rings = ((1, 80), (2, 36), (3, 14))
    else:
        s = size / 16
        for (x, y, hl, hw, ang, sd) in ((5.5, 7.5, 3.8, 2.7, -0.5, 1), (10.5, 7.5, 3.8, 2.7, 0.5, 2),
                                        (8, 6.5, 4.3, 3.0, 0.0, 3)):
            paint_stone(a, keep, x * s, y * s, hl * s, hw * s, ang, 0.0, sd, shine=shine)
        yc = int(round(10.5 * s))
        for x in range(int(3.5 * s), int(12.5 * s) + 1):
            a[yc, x, :3] = R('tassel')[4 if x % 2 else 5]
            a[yc, x, 3] = 255
            keep[yc, x] = True
        for (dx, dy) in ((0, 1), (-1, 2), (1, 2), (-1, 3), (1, 3)):
            xx, yy = int(8 * s) + dx, yc + dy
            if yy < size:
                a[yy, xx, :3] = R('tassel')[3]
                a[yy, xx, 3] = 255
                keep[yy, xx] = True
        rings = ((1, 150), (2, 80), (3, 30))
    d = AP.despeckle(a)
    d[keep] = a[keep]
    out = AP.selout(d)
    # twinkle: a little four-point star near the top right
    if f >= n * 0.6:
        tw = 1 + (f - int(n * 0.6)) % 2
        sx, sy = int(size * 0.72), int(size * 0.2)
        gold = R('gold')
        for k in range(-tw - (size >= 48), tw + 1 + (size >= 48)):
            for (xx, yy) in ((sx + k, sy), (sx, sy + k)):
                if 0 <= xx < size and 0 <= yy < size:
                    out[yy, xx] = (*gold[5 if k == 0 else 4], 255)
    if glow:
        out = glow_halo(out, rings, pulse=0.85 + 0.3 * math.sin(2 * math.pi * t))
    return out


# ---------------------------------------------------------------- the fish, drawn
def sparkle(a, x, y, size, phase):
    """A four-point twinkle (size 1..3), brightest at phase 0.5."""
    H, W = a.shape[:2]
    gold = R('gold')
    k = int(round(size * math.sin(math.pi * min(1.0, max(0.0, phase)))))
    if k <= 0:
        return
    for d in range(-k, k + 1):
        for (xx, yy) in ((x + d, y), (x, y + d)):
            if 0 <= xx < W and 0 <= yy < H:
                a[yy, xx] = (*(gold[5] if d == 0 else (gold[4] if abs(d) < k else gold[3])), 255)


def splash_crown(a, X, Y, rx, phase, seed, front_only=False, height=14.0, n=14, dur=None):
    """A crown of water thrown up round an entry point (phase 0..1 over its life): the sheet rises and
    falls back on a parabola while its rim spreads out (flung outward, slowed by the water). With dur
    (seconds) the droplets are left to drops(), which throws them on real parabolas."""
    if not (0 < phase < 1):
        return
    H, W = a.shape[:2]
    foam = R('foam')
    rng = random.Random(seed)
    for k in range(n):
        ang = 2 * math.pi * (k + rng.uniform(-0.3, 0.3)) / n
        front = math.sin(ang) > 0
        if front_only and not front:
            continue
        r = rx * (1.0 + 0.6 * (1 - (1 - phase) ** 2))
        bx, by = X + math.cos(ang) * r, Y + math.sin(ang) * r * SP * 1.3
        h = height * 4 * phase * (1 - phase) * rng.uniform(0.5, 1.0)
        lean = 0.35 + 0.5 * phase
        for j in range(int(h)):
            xi, yi = int(bx + math.cos(ang) * j * lean), int(by - j)
            if 0 <= xi < W and 0 <= yi < H and (front or a[yi, xi, 3] < 255):
                a[yi, xi] = (*foam[4 if j > h - 2 else (3 if j > h * 0.5 else 2)], 255)
        if h > 3:
            xi, yi = int(bx + math.cos(ang) * (h + 1.5) * lean * 1.2), int(by - h - 1.5)
            if 0 <= xi < W and 0 <= yi < H:
                a[yi, xi] = (*foam[4], 255)
        # droplets
        if rng.random() < 0.7 and dur is None:
            t_ = phase * 1.3
            dx = math.cos(ang) * (r + 14 * t_ * rng.uniform(0.6, 1.2))
            dy = -(height * 1.6 * t_ - 22 * t_ * t_) * rng.uniform(0.7, 1.1)
            xi, yi = int(X + dx), int(Y + math.sin(ang) * r * SP * 1.3 + dy)
            if 0 <= xi < W and 0 <= yi < H - 1 and dy < 2:
                a[yi, xi] = (*foam[4], 255)
                if rng.random() < 0.5:
                    a[yi + 1, xi] = (*foam[3], 255)


def surface_rings(a, X, Y, r0, t, n=2, spread=22, seed=0, alpha=1.0):
    H, W = a.shape[:2]
    foam = R('foam')
    for j in range(n):
        f = (t + j / n) % 1.0
        R_ = r0 + spread * f
        ring, ang, _ = ellipse_ring(H, W, X, Y, R_, R_ * SP * 1.3, 1.0)
        m = ring & (np.cos(ang * 7 + j * 2 + seed) > -0.2 + 0.8 * f) & (a[..., 3] < 200)
        put_px(a, m, foam[2 if f < 0.5 else 1], int((170 * (1 - f) + 40) * alpha))


def draw_fish(p, W, H, ox, oy, water=True, gift=None, zoom=1.0):
    """One frame of the fish. gift: (fish-space point, frame) to hold the plum-seed bundle there."""
    cl = build_fish(p, zoom)
    b = render(cl, W, H, zoom, ox, oy, thin=F_THIN, shadow_bias=1.2)
    img = paint_fish(b, p, zoom)
    fish_eye_stamps(img, b, p, zoom, ox, oy)
    fish_mouth(img, b, p, zoom, ox, oy)
    inner_lines(img, b, thr=2.5)
    if water:
        below, uw = split_water(img, b, zoom, depths=(3.0, 7.0, 13.0), alphas=(190, 125, 65))
    else:
        below = np.zeros((H, W, 4), np.uint8)
    a = img.rgba()
    keep = img.keep.copy()
    d = AP.despeckle(a)
    d[keep] = a[keep]
    d = AP.selout(d)
    above = d[..., 3] > 0
    out = below.copy()
    out[above] = d[above]
    if water:                                        # foam where the body meets the surface
        wl = b.m & (np.abs(b.P[..., 1]) < 0.75) & above
        foam = R('foam')
        put_px(out, wl, foam[3])
        put_px(out, shifted(wl, 0, -1) & ~above & (out[..., 3] < 255) & shifted(b.m, 0, -1), foam[2], 220)
        for dx in (-1, 1):
            side = shifted(wl, 0, dx) & ~above
            put_px(out, side, foam[3], 255)
            put_px(out, shifted(side, 0, dx) & ~above & (out[..., 3] < 255), foam[2], 200)
    if gift is not None:
        gp, gf = gift
        M = fish_rot(p)
        off = np.array([p['x'], p['y'] + p['bob'], p['z']])
        X, Y, D = project(M @ np.array(gp) + off, zoom, ox, oy)
        g = seed_bundle(20, gf, 8, glow=True)
        x0, y0 = int(X) - 10, int(Y) - 10
        h_, w_ = g.shape[:2]
        sl = (slice(max(0, y0), min(H, y0 + h_)), slice(max(0, x0), min(W, x0 + w_)))
        src = g[max(0, -y0):max(0, -y0) + sl[0].stop - sl[0].start, max(0, -x0):max(0, -x0) + sl[1].stop - sl[1].start]
        dst = out[sl]
        m = src[..., 3] == 255
        dst[m] = src[m]
        soft = (src[..., 3] > 0) & ~m & (dst[..., 3] == 0)
        dst[soft] = src[soft]
    return out, b


FISH = {   # anim: (frames, fps, w, h, ox, oy_water)
    'swim': (12, 10, 84, 60, 46, 30),
    'jump': (24, 12, 176, 120, 0, 100),
    'present_gift': (20, 10, 80, 84, 40, 70),
    'happy': (16, 12, 80, 104, 40, 92),
    'splash_down': (16, 12, 88, 100, 44, 80),
}


# The fish moves by physics (physics_motion): out of the water it is a ballistic body (gravity G_FISH,
# its nose following its velocity, spinning at a constant rate once it has left the water), in the water
# it floats on a buoyancy spring and is braked by drag; every drop of water thrown off it falls.
G_FISH = 900.0                   # gravity, fish units/s^2 (a ~22 px fish: a real leap's snap, not a float)


def drops(a, X, Y, age, seed, n=10, speed=(70.0, 160.0), ang=(-2.6, -0.55), spread=6.0, g=G_FISH * CP,
          life=0.9, keep_out=None):
    """Droplets thrown up from a point at the water line (X, Y screen px) `age` seconds ago: each on its own
    parabola, gone when it falls back through the surface."""
    if age < 0:
        return
    H, W = a.shape[:2]
    foam = R('foam')
    rng = random.Random(seed)
    for k in range(n):
        th = rng.uniform(*ang)
        v = rng.uniform(*speed)
        x0 = X + rng.uniform(-spread, spread)
        lf = life * rng.uniform(0.7, 1.0)
        if age > lf:
            continue
        (x, y), (vx, vy) = PM.drag_motion(age, (x0, Y), (math.cos(th) * v, math.sin(th) * v), (0.0, g), 0.6)
        if y > Y + 0.5 and age > 0.02:
            continue                                         # back in the river
        xi, yi = int(round(x)), int(round(y))
        if 0 <= xi < W and 0 <= yi < H - 1:
            a[yi, xi] = (*foam[4], 255)
            if abs(vy) > 90 and 0 <= yi - int(math.copysign(1, vy)) < H:   # fast: a short streak behind it
                a[yi - int(math.copysign(1, vy)), xi] = (*foam[3], 255)


def fish_flight(t, t_exit, x0, vx, vy):
    """Out of the water: position and velocity (fish units, y up) at time t after leaving at t_exit."""
    tau = t - t_exit
    return x0 + vx * tau, vy * tau - 0.5 * G_FISH * tau * tau, vx, vy - G_FISH * tau


def fish_frame(anim, f):
    n, fps, W, H, ox, oy = FISH[anim]
    t = f / n
    sec = f / fps
    if anim == 'swim':
        # a tail stroke every 0.6 s shoves it forward and lifts it a little; buoyancy settles it back
        tr = PM.Track(n, fps)
        bob = PM.spring(tr, 0.0, 1.5, 0.4, kicks=[(0.02, 5.5), (0.62, 5.5)])
        b_ = float(tr.frames(bob)[f])
        p = fish_pose(t=t, bob=b_, mouth=0.9 if f in (4, 5, 10, 11) else 0.2)
        a, b = draw_fish(p, W, H, ox, oy, water=False)
        return a, (ox, oy - p['bob'] * CP)
    if anim == 'jump':
        # f0-1 it gathers itself deep down (body cocked, tail loaded); f2 it bursts through the surface;
        # then a ballistic arc (apex ~62 px, range ~96 px), nose along its velocity, a spray of drops shed
        # off it that fall on their own; it knifes in, the water brakes it, and the splash plays out
        X0, X1, HJ = 40.0, 136.0, 62.0
        vy0 = math.sqrt(2 * G_FISH * HJ)
        t_air = 2 * vy0 / G_FISH
        vx0 = (X1 - X0) / t_air
        t_exit = 2.15 / fps
        t_in = t_exit + t_air
        if sec < t_exit:
            k = sec / t_exit
            x, y = X0 - 6.0 + 4.0 * k * k, -15.0 + 3.0 * k * k     # coiling, then the burst
            if f == 2:
                x, y = X0 - 1.0, -2.0
            pitch, tail = 0.95, 2.2
        elif sec < t_in:
            x, y, vx, vy = fish_flight(sec, t_exit, X0, vx0, vy0)
            pitch, tail = math.atan2(vy, vx), 1.3
        else:                                              # in the water: drag brakes it hard
            (x, y), (vx, vy) = PM.drag_motion(sec - t_in, (X1, 0.0), (vx0, -vy0), (0.0, -60.0), 5.5)
            pitch, tail = max(-1.35, math.atan2(vy, vx)), 1.6
        u = min(1.0, max(0.0, (sec - t_exit) / t_air))
        p = fish_pose(t=t, x=x, y=y, yaw=math.radians(84), pitch=pitch, roll=0.18 * 4 * u * (1 - u), tail=tail,
                      fins=1.3, mouth=0.6 if t_exit + 0.1 < sec < t_in - 0.15 else 0.2)
        a, b = draw_fish(p, W, H, ox, oy)
        # take-off and entry: a crown of water and drops thrown up on parabolas, rings spreading out
        splash_crown(a, ox + X0, oy, 7, (sec - t_exit + 0.04) / 0.55, 11, height=16, dur=0.55)
        splash_crown(a, ox + X1 + 1, oy, 8, (sec - t_in + 0.02) / 0.6, 12, height=19, dur=0.6, n=16)
        drops(a, ox + X0, oy, sec - t_exit, 13, n=9, speed=(90, 190), ang=(-2.2, -0.9))
        drops(a, ox + X1, oy, sec - t_in, 14, n=13, speed=(80, 210), ang=(-2.7, -0.45), spread=5)
        if sec > t_exit:
            surface_rings(a, ox + X0, oy, 8, (sec - t_exit) / 1.7, 2, 26, 1, alpha=max(0.0, 1 - (sec - t_exit) / 1.7))
        if sec > t_in:
            surface_rings(a, ox + X1, oy, 9, (sec - t_in) / 1.4, 2, 24, 2, alpha=max(0.2, 1 - (sec - t_in) / 1.4))
        # water shed off its body in flight: each drop leaves with the fish's velocity and falls away
        foam = R('foam')
        for k in range(7):
            ts = t_exit + 0.03 + k * 0.07
            if ts > min(sec, t_in - 0.1):
                continue
            sx_, sy_, svx, svy = fish_flight(ts, t_exit, X0, vx0, vy0)
            rng = random.Random(70 + k)
            (dx, dy), _ = PM.drag_motion(sec - ts, (sx_ - 5.0, sy_), (svx * 0.75 + rng.uniform(-20, 20),
                                                                   svy * 0.6 + rng.uniform(-20, 25)),
                                         (0.0, -G_FISH), 0.6)
            if dy < 0:
                continue
            xi, yi = int(ox + dx), int(oy - dy * CP)
            if 0 <= xi < W and 0 <= yi < H:
                a[yi, xi] = (*foam[4 if k % 3 else 3], 255)
        cx, cy, _ = project(np.array([x, y, 0.0]), 1.0, ox, oy)
        return a, (cx, cy)
    if anim == 'present_gift':
        # floating at the surface: a tail stroke every second lifts it, buoyancy pulls it back with a
        # little overshoot; it rolls with the bob a moment later
        tr = PM.Track(n, fps)
        bb = PM.spring(tr, 0.0, 1.1, 0.3, kicks=[(0.0, 7.5), (1.0, 7.5)])
        rl = PM.follow(tr, tr.accel(bb), 0.9, 0.3, gain=0.012)
        bob = round(float(tr.frames(bb)[f]))
        roll = float(tr.frames(rl)[f])
        happy = 1.0 if 7 <= f <= 12 else 0.0
        lift = 1.5 if 8 <= f <= 11 else 0.0
        p = fish_pose(t=t, yaw=0.62, y=8.0, bob=bob, roll=roll, pec_up=1.0, fins=0.8, tail=0.7,
                      happy=happy, mouth=0.9 if f in (4, 5, 14, 15) else 0.3)
        a, b = draw_fish(p, W, H, ox, oy, gift=((F_LEN * 0.95, 17.0 + lift, 0.0), f % 8))
        surface_rings(a, ox, oy, 15, t, 2, 14, 3)
        cx, cy, _ = project(np.array([0, 8.0 + bob, 0.0]), 1.0, ox, oy)
        for k, (dx, dy, ph) in enumerate(((-14, -26, 0.0), (13, -30, 0.33), (-3, -40, 0.66), (18, -14, 0.5))):
            sparkle(a, int(cx + dx), int(cy + dy), 2 if k < 2 else 1, ((t * 2 + ph) % 1.0))
        return a, (cx, cy)
    if anim == 'happy':
        # floating at y0, it sinks a touch to gather itself, launches straight up (apex ~30 px), spins
        # once at a constant rate in the air, smacks back in, dips under and bobs back up on its buoyancy
        Y0, HJ, t_l = 6.0, 30.0, 0.15
        tr = PM.Track(n, fps)
        vy0 = math.sqrt(2 * G_FISH * HJ)
        hy, hv = PM.hop(tr, [(t_l, vy0)], [(0.0, 0.12, 3.0, t_l)], g=G_FISH, freq=2.4, zeta=0.85)
        y = Y0 + float(tr.frames(hy)[f])
        vy = float(tr.frames(hv)[f])
        t_air = 2 * vy0 / G_FISH
        u = min(1.0, max(0.0, (sec - t_l + 0.012) / t_air))      # one turn at a constant rate while airborne
        yaw = 0.2 + 2 * math.pi * u
        air = 0 < u < 1
        p = fish_pose(t=t, y=y, yaw=yaw, pec_up=0.3 if air else 0.6, fins=0.9 if air else 1.2, tail=0.9 if air else 1.2,
                      happy=1.0 if 2 <= f <= 12 else 0.0,
                      mouth=0.9 if air else 0.3, pitch=max(-0.3, min(0.3, 0.3 * vy / vy0)))
        a, b = draw_fish(p, W, H, ox, oy)
        t_in = t_l + t_air
        splash_crown(a, ox, oy, 9, (sec - t_l + 0.03) / 0.45, 21, height=10, dur=0.45)
        splash_crown(a, ox, oy, 9, (sec - t_in + 0.03) / 0.45, 22, height=11, dur=0.45)
        drops(a, ox, oy, sec - t_l, 23, n=7, speed=(60, 140), ang=(-2.4, -0.75), spread=7)
        drops(a, ox, oy, sec - t_in, 24, n=9, speed=(60, 150), ang=(-2.6, -0.55), spread=8)
        surface_rings(a, ox, oy, 12, t, 2, 16, 4)
        cx, cy, _ = project(np.array([0, y, 0.0]), 1.0, ox, oy)
        for k in range(5):
            ang = 2 * math.pi * t + k * 2 * math.pi / 5
            sparkle(a, int(cx + math.cos(ang) * 24), int(cy + math.sin(ang) * 16 - 4), 2 if k % 2 else 1,
                    (t * 2 + k / 5) % 1.0 if air else 0)
        return a, (cx, cy)
    if anim == 'splash_down':
        # a little hop off the surface, it rolls over nose-first in the air and dives: in the water it keeps
        # swimming down, braked by drag
        Y0, v0, t_l = 6.0, 150.0, 0.05
        t_air = (v0 + math.sqrt(v0 * v0 + 2 * G_FISH * Y0)) / G_FISH      # back down to the water line (y=0)
        t_in = t_l + t_air
        if sec < t_l:
            y, vy = Y0, 0.0
        elif sec < t_in:
            tau = sec - t_l
            y, vy = Y0 + v0 * tau - 0.5 * G_FISH * tau * tau, v0 - G_FISH * tau
        else:
            (_, y), (_, vy) = PM.drag_motion(sec - t_in, (0.0, 0.0), (0.0, v0 - G_FISH * t_air), (0.0, -260.0), 3.0)
        k = min(1.0, max(0.0, (sec - t_l) / t_air))
        yaw = 0.2 + 1.2 * float(smooth01(k))
        pitch = max(-1.4, min(0.25, 0.9 * math.atan2(vy, 140.0)))
        p = fish_pose(t=t, y=y, yaw=yaw, pitch=pitch, fins=1.2, tail=1.5, mouth=0.3)
        a, b = draw_fish(p, W, H, ox, oy)
        splash_crown(a, ox + 2, oy, 8, (sec - t_in + 0.02) / 0.65, 31, height=17, n=16, dur=0.65)
        drops(a, ox + 2, oy, sec - t_in, 32, n=12, speed=(70, 180), ang=(-2.7, -0.45), spread=6)
        if sec > t_in:
            tt = sec - t_in
            surface_rings(a, ox + 2, oy, 9, tt / 1.2, 3, 28, 5, alpha=max(0.2, 1 - tt / 1.0))
            bubbles(a, ox + 2, oy, t, 4, 33 + f, spread=6)
        cx, cy, _ = project(np.array([0, y, 0.0]), 1.0, ox, oy)
        return a, (cx, cy)
    raise KeyError(anim)


# ================================================================ OLD MOSSBACK, THE SHRINE-BEARER
# A very old river turtle (a big snapping turtle / river cooter, drawn from the real animal): a domed
# carapace of horn scutes - five vertebrals down the middle, four costals a side, the marginals
# round the rim, serrated and worn at the back - each scute ringed with growth lines; algae streaks,
# moss tufts, freshwater limpets and two old scars; thick folded neck skin with tubercles and faint
# pale stripes, a hooked horn beak, a gold-brown eye with a dark pupil and a catchlight, nostrils at
# the snout tip; scaly front limbs with claws paddling under the surface, back limbs and a ridged
# tail. A small wooden shrine is lashed to the top of the shell with straw rope.
(T_SHELL, T_SKIRT, T_RIM, T_HEAD, T_LEG, T_PLAST, T_STRAND, T_TAIL, T_NECK, T_CLAW, T_ROPE) = range(51, 62)
T_THIN = (T_STRAND, T_CLAW, T_ROPE)
TW, TH, TOX, TOY = 120, 104, 60, 80        # render frame, and where the water line under the shell sits
T_CROP = (12, 0, 109, 96)                  # the published frame: 97 x 96, anchor (48, 80)
SH_L, SH_W, SH_H = 28.0, 22.0, 16.5        # carapace half-length, half-width, dome height above the rim
SHELL_Y = 1.6                              # the rim rides just above the water
TURTLE_RAMPS = {
    # carapace horn: near-black olive in the seams, warm olive-brown, worn tan where the top is polished
    'carapace': [(18, 18, 14), (30, 30, 22), (46, 44, 30), (64, 60, 38), (86, 78, 48), (110, 98, 60),
                 (138, 122, 76), (170, 152, 100)],
    # skin: dark olive-grey, folds go near black, the lit tops go khaki
    'tskin':    [(20, 22, 20), (32, 36, 30), (48, 54, 42), (68, 74, 54), (92, 96, 68), (120, 122, 86),
                 (150, 150, 108)],
    # throat, chin, plastron and the faint stripes: old cream
    'tbelly':   [(54, 50, 34), (84, 78, 50), (118, 108, 70), (154, 142, 94), (190, 178, 124), (220, 210, 160)],
    # the eye: gold-brown iris
    'teye':     [(14, 10, 8), (50, 32, 14), (96, 64, 22), (150, 104, 36), (204, 154, 60), (240, 214, 140)],
}
for _r, _cols in TURTLE_RAMPS.items():
    RIVER_RAMPS[_r] = _cols
    pixel.RAMPS['er_' + _r] = _cols
    for _i, _c in enumerate(_cols):
        pixel.PAL[f'er_{_r}{_i}'] = _c
        pixel.LOOKUP.setdefault(tuple(_c), ('er_' + _r, _i))

# the scutes, in normalised footprint coordinates (X forward, Z to the side, the rim at X^2 + Z^2 = 1)
VERT_X = [0.66, 0.30, -0.06, -0.42]       # seams between the five vertebrals
COST_TH = [0.95, 1.5, 2.08]               # seams between the four costals: angles round from the head
MARG_R = 0.85                             # where the marginals begin
N_MARG = 12                               # marginals a side (round the rim)


def turtle_pose(**kw):
    p = dict(t=0.0, yaw=math.radians(-24), neck=0.0, head_pitch=0.0, lid=1.0, bob=0.0, flame=0.5, motes=0.0,
             flare=0.0, sway=1.0, paddle=0.0, throat=0.0)
    p.update(kw)
    return p


def shell_y(X, Z):
    """Height of the carapace over the footprint point (X, Z): a dome, highest a little behind the
    middle, with a low keel along the vertebrals."""
    r2 = X * X + Z * Z
    Xs = X + 0.12
    dome = SH_H * np.clip(1 - (Xs * Xs * 0.92 + Z * Z) ** 1.1, 0, 1) ** 0.6
    keel = 0.9 * np.exp(-(Z / 0.13) ** 2) * np.clip(1 - r2, 0, 1) ** 0.5
    return SHELL_Y + 1.0 + dome + keel


def shell_xz(X, Z):
    """Footprint (X, Z) to turtle units: a long oval, a little wider behind the middle."""
    return SH_L * X, SH_W * Z * (1 - 0.06 * X)


def scute_of(X, Z):
    """Which scute (key) a footprint point belongs to, its growth centre and size (for the rings)."""
    r = np.sqrt(X * X + Z * Z)
    az = np.abs(Z)
    side = np.where(Z >= 0, 1, -1)
    # vertebrals: a middle strip, wider where the costal seams meet it (hexagonal plates)
    vi = np.searchsorted(-np.array(VERT_X), -X)                           # 0 front .. 4 back
    edges = np.r_[1.0, VERT_X, -1.0]
    lo, hi_ = edges[vi + 1], edges[vi]
    mid = (lo + hi_) / 2
    vw = 0.24 + 0.07 * (1 - np.abs((X - mid) / ((hi_ - lo) / 2 + 1e-6)))
    is_v = (az < vw) & (r < MARG_R)
    th = np.arctan2(az, X + 0.05 + 0.03 * np.sin(Z * 9.0))                 # costal seams radiate from the spine
    ci = np.searchsorted(np.array(COST_TH), th)                           # 0 front .. 3 back
    cth = np.r_[0.0, COST_TH, math.pi]
    clo, chi = cth[ci], cth[ci + 1]
    is_m = r >= MARG_R
    ang = np.arctan2(az, X)                                               # 0 at the head .. pi at the tail
    mi = np.floor(ang / math.pi * N_MARG).astype(int)
    key = np.where(is_m, 200 + mi * side, np.where(is_v, 100 + vi, (10 + ci) * side))
    # growth centre (areola): toward the back and the top of each plate
    cm = (clo + chi) / 2                                                  # a costal's growth centre: up by the spine
    ccx, ccz = 0.42 * np.cos(cm) - 0.05, 0.42 * np.sin(cm) * side
    cx = np.where(is_m, np.cos((mi + 0.5) / N_MARG * math.pi) * (MARG_R + 0.06),
                  np.where(is_v, mid - 0.08 * (hi_ - lo), ccx))
    cz = np.where(is_m, np.sin((mi + 0.5) / N_MARG * math.pi) * (MARG_R + 0.06) * side,
                  np.where(is_v, 0.0, ccz))
    sx = np.where(is_m, 0.12, np.where(is_v, (hi_ - lo) / 2, 0.3))
    sz = np.where(is_m, 0.08, np.where(is_v, vw, 0.3))
    ring = np.maximum(np.abs(X - cx) / (sx + 1e-6), np.abs(Z - cz) / (sz + 1e-6))
    ring = np.where(is_m | is_v, ring, np.hypot(X - cx, Z - cz) / 0.36)
    return key, ring, is_m, is_v


def build_turtle(p, zoom=1.0):
    cl = Cloud()
    T = 2 * math.pi * p['t']
    ya = p['yaw']
    Ry = np.array([[math.cos(ya), 0, math.sin(ya)], [0, 1, 0], [-math.sin(ya), 0, math.cos(ya)]])
    off = np.array([0.0, p['bob'], 0.0])
    W_ = lambda P: P @ Ry.T + off
    Wn = lambda N: N @ Ry.T
    # ---- the carapace dome (u = angle round, v = radius out; a, b = footprint X, Z)
    nu, nv = int(70 * zoom * 2), int(260 * zoom * 2)
    rr = np.linspace(0.0, 1.0, nu)[:, None] ** 0.8
    ang = np.linspace(-math.pi, math.pi, nv, endpoint=False)[None, :]
    X, Z = rr * np.cos(ang), rr * np.sin(ang)
    x, z = shell_xz(X, Z)
    P = vec3(x, shell_y(X, Z), z)
    N = grid_normals(P, outward=vec3(0 * x, 0 * x + SHELL_Y - 8, 0 * x))
    cl.add(W_(P), Wn(N), T_SHELL, ang + 0 * rr, rr + 0 * ang, a=X, b=Z)
    # ---- the marginals: a flared band round the rim, serrated and worn at the back
    k = np.linspace(0, 1, 10)[:, None]
    back = smooth01((-np.cos(ang) - 0.25) / 0.5)
    q = (ang / (2 * math.pi) * 2 * N_MARG) % 1.0
    saw = 1 - np.abs(2 * q - 1)
    wear = 0.6 + 0.4 * hash2(np.floor(ang / (2 * math.pi) * 2 * N_MARG), 3.0)
    edge = 1.075 + 0.07 * back * saw ** 1.6 * wear
    R_ = 1.0 + (edge - 1.0) * k
    Xr, Zr = R_ * np.cos(ang), R_ * np.sin(ang)
    xr, zr = shell_xz(Xr, Zr)
    yr = SHELL_Y + 1.0 - 1.3 * k + 0.9 * back * k                     # the rear marginals flare up a little
    Pr = vec3(xr, yr, zr)
    Nr = grid_normals(Pr)
    Nr = np.where(Nr[..., 1:2] < 0, -Nr, Nr)
    Nr = _norm(Nr + 0.5 * _norm(vec3(xr, 0 * xr, zr)))
    cl.add(W_(Pr), Wn(Nr), T_RIM, ang + 0 * k, R_, a=Xr, b=Zr)
    # ---- the bridge under the rim (dark, in shadow) and the plastron (mostly under water)
    kk = np.linspace(0, 1, 6)[:, None]
    xs_, zs_ = shell_xz(0.99 * np.cos(ang), 0.99 * np.sin(ang))
    Ps = vec3(xs_ * (1 - 0.05 * kk), SHELL_Y - 0.3 - 3.2 * kk, zs_ * (1 - 0.05 * kk))
    Ns = _norm(vec3(xs_ / SH_L ** 2, 0 * kk - 0.2 + 0 * ang, zs_ / SH_W ** 2))
    cl.add(W_(Ps), Wn(Ns), T_SKIRT, ang + 0 * kk, kk + 0 * ang)
    xs = np.linspace(-1, 1, 50)[:, None]
    zs = np.linspace(-1, 1, 40)[None, :]
    ok = xs ** 2 + zs ** 2 < 0.9
    Pp = vec3(SH_L * 0.92 * xs + 0 * zs, SHELL_Y - 3.6 + 0 * xs * zs, SH_W * 0.9 * zs + 0 * xs)
    cl.add(W_(Pp), Wn(np.broadcast_to([0, -1.0, 0], Pp.shape)), T_PLAST, xs + 0 * zs, zs + 0 * xs, mask=ok)
    # ---- the neck: thick, folded, coming out from under the front of the shell
    ext = p['neck']
    hp = p['head_pitch']
    n0 = np.array([SH_L * 0.76, SHELL_Y + 1.0, 0.0])
    n1 = n0 + np.array([11.0 + 3.5 * ext, 5.5 + 2.5 * ext - 3.5 * max(0.0, -hp), 0.0])
    hd = np.array([math.cos(hp), math.sin(hp), 0.0])
    up_h = np.array([-math.sin(hp), math.cos(hp), 0.0])
    n2 = n1 + hd * 3.0
    neck_c = catmull([n0 - [5, 0.5, 0], n0, n1, n2], 10)
    nn = len(neck_c)
    thr = p['throat']
    nr = np.linspace(6.6, 5.0, nn) + thr * 0.7 * np.exp(-((np.linspace(0, 1, nn) - 0.75) / 0.15) ** 2)
    tube(cl, W_(neck_c), nr, np.tile(Wn(np.array([0, 1.0, 0])), (nn, 1)), T_NECK, zoom, flat=np.full(nn, 1.08))
    # ---- the head: broad behind the eyes, tapering to a hooked horn beak
    hx_ = np.array([-1.5, 2.0, 5.0, 7.5, 9.5, 11.0, 12.2])
    hpts = [n2 + hd * a_ - up_h * (0.0 if a_ < 9 else 0.4 * (a_ - 9) ** 1.4) for a_ in hx_]
    hc = catmull(hpts, 8)
    nh = len(hc)
    tt = np.linspace(0, 1, nh)
    hr = np.interp(tt, np.linspace(0, 1, 7), [5.2, 5.5, 5.0, 4.1, 3.1, 2.1, 1.0])
    tube(cl, W_(hc), hr, np.tile(Wn(up_h), (nh, 1)), T_HEAD, zoom, flat=np.interp(tt, [0, 0.6, 1], [1.12, 1.05, 0.9]))
    lat = np.array([0, 0, 1.0])
    # ---- limbs: front limbs paddling slowly under the surface, back limbs, the tail
    pa = p['paddle']
    for side in (1, -1):
        ph = 2 * math.pi * (pa + (0.0 if side > 0 else 0.5))
        sw = math.sin(ph)
        b0 = np.array([SH_L * 0.6, SHELL_Y - 2.0, side * SH_W * 0.78])
        a0 = 0.42 + 0.5 * sw                                       # reaching forward .. swept back
        d1 = _norm(np.array([math.cos(a0) * 0.95, -0.10 - 0.07 * math.cos(ph), side * math.sin(a0) + side * 0.1]))
        elbow = b0 + d1 * 8.0
        d2 = _norm(d1 + np.array([-0.3 - 0.25 * sw, -0.14, side * 0.25]))
        wrist = elbow + d2 * 7.0
        legc = catmull([b0 - d1 * 2, b0, elbow, wrist], 8)
        tube(cl, W_(legc), np.interp(np.linspace(0, 1, len(legc)), [0, 0.4, 1], [4.2, 3.4, 2.4]),
             np.tile(np.array([0, 1.0, 0]), (len(legc), 1)), T_LEG, zoom, flat=np.full(len(legc), 0.6))
        for c_ in range(4):                                        # claws
            sp = (c_ - 1.5) * 0.32
            cd = _norm(d2 + np.array([0.15 * sp, -0.1, side * sp]))
            strand(cl, [W_(wrist), W_(wrist + cd * 2.0), W_(wrist + cd * 3.4 + np.array([0, -0.6, 0]))], 0.55, 0.3,
                   T_CLAW, zoom)
        # back limbs, tucked, with a slow kick
        kb = math.sin(ph + 1.3)
        c0 = np.array([-SH_L * 0.62, SHELL_Y - 2.4, side * SH_W * 0.7])
        e1 = c0 + _norm(np.array([-0.6 - 0.2 * kb, -0.5, side * 0.6])) * 6.5
        legb = catmull([c0, e1, e1 + np.array([-3.0 - 1.0 * kb, -1.2, side * 1.2])], 8)
        tube(cl, W_(legb), np.linspace(3.6, 2.2, len(legb)), np.tile(np.array([0, 1.0, 0]), (len(legb), 1)), T_LEG, zoom,
             flat=np.full(len(legb), 0.6))
    tc = catmull([np.array([-SH_L * 0.9, SHELL_Y - 1.0, 0]), np.array([-SH_L - 4, SHELL_Y - 2.4, 0.5]),
                  np.array([-SH_L - 9, SHELL_Y - 4.5, 1.5 + 0.8 * math.sin(T)])], 6)
    tube(cl, W_(tc), np.linspace(3.0, 0.7, len(tc)), np.tile(np.array([0, 1.0, 0]), (len(tc), 1)), T_TAIL, zoom)
    # ---- algae trailing off the rear marginals into the water, drifting with the current
    rng = random.Random(7)
    for k_ in range(9):
        a_ = rng.uniform(0.55, 1.0) * math.pi * rng.choice((-1, 1))
        Xb, Zb = 1.06 * math.cos(a_), 1.06 * math.sin(a_)
        bx, bz = shell_xz(Xb, Zb)
        base = np.array([bx, SHELL_Y + 0.2, bz])
        ln = rng.uniform(4, 9)
        pts = [base]
        for j in range(3):
            ph_ = T + k_ * 0.8 + j * 0.6
            pts.append(pts[-1] + np.array([math.sin(ph_) * 0.5 * p['sway'] - 0.5, -ln / 3, 0.4 * math.sin(a_)]))
        strand(cl, [W_(q_) for q_ in pts], 0.75, 0.4, T_STRAND, zoom, tag=rng.random())
    # ---- the straw rope that lashes the shrine on: two lines over the dome, down to the rim
    sxr = -0.06
    for dx in (-0.1, 0.1):
        Zs = np.linspace(-1.02, 1.02, 40)
        Xs = np.full_like(Zs, sxr + dx) * np.sqrt(np.clip(1 - Zs ** 2 * 0.15, 0, 1))
        xs2, zs2 = shell_xz(Xs, Zs)
        ys2 = np.where(np.abs(Zs) <= 1.0, shell_y(Xs, np.clip(Zs, -1, 1)), SHELL_Y + 0.4) + 0.55
        strand(cl, [W_(np.array([a1, b1, c1])) for a1, b1, c1 in zip(xs2, ys2, zs2)], 0.6, 0.6, T_ROPE, zoom)
    sx_, sz_ = shell_xz(np.array(sxr), np.array(0.0))
    top = np.array([float(sx_), float(shell_y(np.array(sxr), np.array(0.0))) + 0.4, float(sz_)])
    eye_c = n2 + hd * 6.6 + up_h * 2.5
    eyes = [W_(eye_c + lat * 3.9), W_(eye_c - lat * 3.9)]
    nost = [W_(n2 + hd * 11.5 + up_h * 0.5 + lat * 0.8), W_(n2 + hd * 11.5 + up_h * 0.5 - lat * 0.8)]
    return cl, dict(eyes=eyes, eye_n=[Wn(_norm(up_h * 0.5 + lat)), Wn(_norm(up_h * 0.5 - lat))], nost=nost,
                    top=W_(top), Ry=Ry, off=off, n2=W_(n2), hd=Wn(hd), up_h=Wn(up_h), lat=Wn(lat))


def paint_turtle(b, p, info):
    img = Img(b.H, b.W)
    v = light_of(b, amb=0.14, wrap=0.3)
    sh = b.shadow
    ao = occlusion(b, 1.6, 4.5)
    aoi = np.round(1.4 * ao).astype(int)
    sp = spec_of(b, 30)
    part = b.part
    # ---- the carapace: one tone per scute plate from the light, seams near black, growth rings
    shell = (part == T_SHELL) | (part == T_RIM)
    X, Z = b.a, b.b
    key, ring, is_m, is_v = scute_of(X, Z)
    vc = cell_mean(key.astype(np.int64) + 1000, v, shell)
    vmix = 0.35 * vc + 0.65 * v
    hk = hash2(key * 1.0, 2.0)
    si = quant(vmix, 8, 1, 6, 0.5 * (hk - 0.5))
    rings = (np.abs((ring * 3.4) % 1.0 - 0.5) > 0.38) & (ring < 1.05)
    worn = np.clip((v - 0.62) / 0.25, 0, 1) * (np.sqrt(X * X + Z * Z) < 0.55)       # the polished crown
    si = si - 1 * (rings & (hash2(np.floor(ring * 3.2), key * 1.0, 5.0) > 0.25 * (1 + worn)))
    si = si - 2 * sh - aoi
    img.ramp(shell, 'carapace', si)
    # seams: where the plate changes, the edge on the far side of the seam goes dark
    seam = np.zeros_like(shell)
    for dy, dx in ((0, 1), (1, 0), (1, 1)):
        k2 = shifted(key, dy, dx, -999)
        s2 = shifted(shell, dy, dx, False)
        seam |= shell & s2 & (k2 != key)
    img.ramp(seam, 'carapace', np.clip(si - 3, 0, 3))
    up_lit = shifted(seam, -1, 0, False) & shell & ~seam & (v > 0.5) & ~sh
    img.ramp(up_lit, 'carapace', np.clip(si + 1, 0, 7))                           # the lip of the plate below
    # the rear marginals: worn edge teeth catch light, the rim's underside is dark
    rim = part == T_RIM
    img.ramp(rim & (b.v > 1.05) & ~sh & (v > 0.45), 'carapace', np.clip(si + 1, 0, 7))
    img.ramp(rim & (b.N[..., 1] < 0.1), 'carapace', np.clip(si - 2, 0, 7))
    # algae: streaks running back over the lower costals and the marginals, a film in the seams
    r_ = np.sqrt(X * X + Z * Z)
    streak = fbm(X * 1.4, Z * 15.0 + 0.6 * np.sin(X * 4), 33.0) + 0.5 * smooth01((r_ - 0.62) / 0.3) - 0.3 * (X > 0.4)
    alg = shell & (streak > 0.9) & (r_ > 0.55)
    img.ramp(alg, 'algae', np.clip(quant(vmix, 7, 1, 3) - 2 * sh - aoi, 0, 4))
    film = shell & ~alg & (streak > 0.86) & (r_ > 0.55) & (v < 0.75)               # a thin green film, darker
    img.ramp(film, 'algae', np.clip(quant(vmix, 7, 0, 2) - sh, 0, 3))
    # two old scars: a long pale gouge over a front costal, a nick in a marginal
    for (x0, z0, x1, z1, w) in ((0.32, 0.36, 0.06, 0.68, 0.028), (-0.62, -0.7, -0.72, -0.78, 0.022)):
        dxs, dzs = x1 - x0, z1 - z0
        L2 = dxs * dxs + dzs * dzs
        t_ = np.clip(((X - x0) * dxs + (Z - z0) * dzs) / L2, 0, 1)
        dd = np.hypot(X - x0 - t_ * dxs, Z - z0 - t_ * dzs)
        sc = shell & (dd < w * (1 - 0.6 * np.abs(2 * t_ - 1)))
        img.ramp(sc, 'tbelly', np.clip(quant(v, 6, 1, 4) - sh, 0, 5))
        img.ramp(shell & ~sc & (dd < w * 2.2) & ((Z - z0) * dxs - (X - x0) * dzs > 0) & (t_ > 0.05) & (t_ < 0.95),
                 'carapace', 1)
    # a wet glint broken along the top plates
    img.ramp(shell & (sp > 0.6) & ~sh & ~seam & ~alg, 'carapace', 7)
    skirt = part == T_SKIRT
    img.ramp(skirt, 'carapace', np.clip(quant(v, 8, 0, 3) - 1 - sh, 0, 3))
    plast = part == T_PLAST
    img.ramp(plast, 'tbelly', np.clip(quant(v, 6, 1, 3) - sh, 0, 5))
    # ---- skin: neck folds and tubercles, scaly limbs, the head's small scales, the pale throat
    hd, up_h, lat = info["hd"], info["up_h"], info["lat"]
    skin = np.isin(part, (T_HEAD, T_NECK, T_LEG, T_TAIL))
    under = skin & (b.N[..., 1] < -0.25) & np.isin(part, (T_HEAD, T_NECK))
    ki = quant(v, 7, 1, 4) + 1 * (v > 0.85) - 2 * sh - aoi
    neck = part == T_NECK
    fold = neck & (np.sin(b.u * 1.25 + 0.9 * np.sin(b.v * 2.0)) > 0.72)                 # loose folds round the neck
    tub_d1, tub_d2, _ = worley(b.u * 0.55, b.v * 2.2, 8.0)
    tub = neck & (tub_d1 < 0.28) & (np.abs(b.v) < 1.6)                                  # tubercles on the nape
    ki = ki - 2 * fold + 1 * (tub & (v > 0.4)) - 1 * (neck & (tub_d2 - tub_d1 < 0.08))
    leg = (part == T_LEG) | (part == T_TAIL)
    l1, l2, _ = worley(b.u * 0.75, b.v * 1.8, 4.0)
    ki = ki - 1 * (leg & (l2 - l1 < 0.1)) + 1 * (leg & (l1 < 0.2) & (v > 0.45))
    head = part == T_HEAD
    d_ = b.P - info['n2']
    lx, ly, lz = d_ @ hd, d_ @ up_h, d_ @ lat
    h1, h2, _ = worley(lx * 0.9, lz * 0.9 + ly * 0.5, 12.0)
    ki = ki - 1 * (head & (h2 - h1 < 0.1) & (ly > 0.5) & (lx < 8.5))
    img.ramp(skin & ~under, 'tskin', ki)
    img.ramp(under, 'tbelly', np.clip(quant(v, 6, 1, 4) - 1 * fold - sh - aoi, 0, 5))
    # faint pale stripes along the neck and the side of the head (an old cooter's markings)
    stripe = (neck & (np.abs(np.abs(b.v) - 1.25) < 0.09)) | (head & (np.abs(ly + 0.6 - 0.1 * lx) < 0.3) & (lx < 6.0)
                                                              & (np.abs(lz) > 3.0))
    img.ramp(stripe & ~sh & ~under, 'tbelly', np.clip(quant(v, 6, 1, 3), 0, 5))
    # the beak: horn, a pale cutting edge, the mouth line curving down and back
    mouth_y = -1.0 - 0.07 * np.clip(11.8 - lx, 0, None) ** 1.35 - 0.45 * np.clip(lx - 10.4, 0, None)
    mline = head & (np.abs(ly - mouth_y) < 0.42) & (lx > 3.5)
    beak = head & (lx > 8.9) & ~mline
    img.ramp(beak, 'carapace', np.clip(quant(v, 8, 1, 5) - 2 * sh, 0, 7))
    img.ramp(beak & (np.abs(ly - mouth_y) < 0.9) & (ly > mouth_y), 'tbelly', np.clip(quant(v, 6, 2, 4) - sh, 0, 5))
    img.ramp(mline, 'tskin', 0)
    claw = part == T_CLAW
    img.ramp(claw, 'tbelly', np.clip(quant(v, 6, 1, 4) - sh, 0, 5))
    st = part == T_STRAND
    img.ramp(st & (b.b >= 0.4), 'algae', quant(v, 7, 1, 4) + (b.u > 0.6) - sh)
    img.ramp(st & (b.b < 0.4), 'kelp', quant(v, 6, 1, 3) + (b.u > 0.6) - sh)
    rope = part == T_ROPE
    tw = np.sin(b.u * 70.0 + b.v * 1.0) > 0.1
    img.ramp(rope, 'cord', np.clip(quant(v, 5, 2, 3) + 1 * tw - sh, 1, 4))
    return img


def turtle_eyes(img, b, p, info, ox, oy):
    """A realistic old eye: a dark lid rim, a gold-brown iris round a dark pupil, a catchlight on the
    upper left, the pale lower lid; shut, a dark crease under a heavy lid."""
    E_ = R('teye')
    sk, tb = R('tskin'), R('tbelly')
    for k, e in enumerate(info['eyes']):
        n = info['eye_n'][k]
        if n @ VIEW < 0.05:
            continue
        X, Y, D = project(e, 1.0, ox, oy)
        Xi, Yi = int(round(X - 0.5)), int(round(Y - 0.5))
        if not (2 <= Xi < b.W - 3 and 2 <= Yi < b.H - 3):
            continue
        if b.part[Yi, Xi] != T_HEAD or b.depth[Yi, Xi] > D + 2.0:
            continue
        far = n @ VIEW < 0.45

        def put(dx, dy, c):
            img.rgb[Yi + dy, Xi + dx] = c
            img.al[Yi + dy, Xi + dx] = 255
            img.keep[Yi + dy, Xi + dx] = True
        if p['lid'] > 0.3:
            if far:
                put(0, 0, E_[0]); put(1, 0, E_[3]); put(0, -1, sk[0]); put(1, -1, sk[1])
                continue
            for dx in (-1, 0, 1, 2):
                put(dx, -1, sk[0] if dx in (0, 1) else sk[1])                 # the upper lid's dark rim
            put(-1, 0, E_[2]); put(0, 0, E_[4]); put(1, 0, E_[0]); put(2, 0, E_[3])
            put(-1, 1, E_[1]); put(0, 1, E_[3]); put(1, 1, E_[0]); put(2, 1, E_[2])
            put(0, 0, E_[5])                                                   # catchlight
            put(0, 2, tb[2]); put(1, 2, tb[1])                                 # the pale lower lid
            put(-1, -2, sk[4]); put(0, -2, sk[5]); put(1, -2, sk[4])          # the lit fold over the lid
        else:
            for dx in (-1, 0, 1, 2):
                put(dx, 0, sk[0] if dx in (0, 1) else sk[1])
                put(dx, -1, sk[4] if dx < 2 else sk[3])
            put(0, 1, tb[1]); put(1, 1, tb[1])
    for k, e in enumerate(info['nost']):
        X, Y, D = project(e, 1.0, ox, oy)
        Xi, Yi = int(round(X - 0.5)), int(round(Y - 0.5))
        if 0 <= Xi < b.W and 0 <= Yi < b.H and b.part[Yi, Xi] == T_HEAD and b.depth[Yi, Xi] <= D + 1.0:
            img.rgb[Yi, Xi] = sk[0]
            img.keep[Yi, Xi] = True


def turtle_tufts(out, b, info, f, ox, oy):
    """Moss tufts and freshwater limpets, placed on the shell in its own coordinates."""
    H, W = out.shape[:2]
    mo, lim = R('moss'), R('barnacle')
    Ry, off = info['Ry'], info['off']
    for k, (X, Z, kind, sz) in enumerate(((-0.35, 0.22, 'moss', 3), (0.18, -0.3, 'moss', 2), (-0.62, -0.18, 'moss', 3),
                                          (-0.05, 0.55, 'moss', 2), (0.45, 0.12, 'moss', 2), (-0.48, 0.62, 'moss', 2),
                                          (-0.7, 0.4, 'limpet', 2), (-0.25, 0.75, 'limpet', 2), (0.1, 0.8, 'limpet', 1),
                                          (-0.82, -0.4, 'limpet', 2), (0.62, 0.55, 'limpet', 1), (-0.55, 0.02, 'limpet', 1))):
        x, z = shell_xz(np.array(X), np.array(Z))
        P = np.array([float(x), float(shell_y(np.array(X), np.array(Z))), float(z)]) @ Ry.T + off
        Xs, Ys, D = project(P, 1.0, ox, oy)
        xi, yi = int(round(Xs - 0.5)), int(round(Ys - 0.5))
        if not (2 <= xi < W - 3 and 3 <= yi < H - 2):
            continue
        if b.part[yi, xi] not in (T_SHELL, T_RIM) or b.depth[yi, xi] > D + 1.5:
            continue
        rng = random.Random(k * 13 + 1)
        if kind == 'moss':
            # a little cushion: dark base, mid body, lit tips on the upper left, a stray strand
            for dx in range(-sz, sz + 1):
                hgt = sz - abs(dx) // 2 + rng.randint(0, 1)
                for j in range(hgt):
                    yy = yi - j
                    c = mo[1] if j == 0 else (mo[3] if dx + j < sz else mo[2])
                    if j == hgt - 1:
                        c = mo[5] if dx <= 0 else mo[4]
                    out[yy, xi + dx] = (*c, 255)
            out[yi - sz - 1, xi - 1] = (*mo[5], 255)
        else:
            # a limpet: a low ribbed cone, lit on the upper left, the apex pale
            for dy in (-1, 0):
                for dx in range(-sz, sz + 1):
                    if dy == -1 and abs(dx) == sz:
                        continue
                    c = lim[4] if dx < 0 else lim[2]
                    if dy == 0:
                        c = lim[3] if dx < 0 else lim[1]
                    out[yi + dy, xi + dx] = (*c, 255)
            out[yi - 1, xi - (sz > 1)] = (*lim[5], 255)
            out[yi + 1, xi - sz:xi + sz + 1] = (*R('carapace')[1], 255)


def draw_shrine(W, H, sx, sy, f, flare=0.0, flicker=0.5):
    """The small hokora lashed to the shell, pixel by pixel: a flat stone plinth, a plank body with
    a dark opening and a glint of the mirror inside, a mossy tiled gable roof with upturned ends,
    a straw rope with two paper streamers, and a candle on the plinth. Returns (layer, flame point)."""
    a = np.zeros((H, W, 4), np.uint8)
    keep = np.zeros((H, W), bool)
    bas, wood, roof, moss = R('basalt'), R('shrine'), R('roof'), R('moss')
    paper = [np.array(pixel.PAL['cloud2'], np.uint8), np.array(pixel.PAL['white'], np.uint8)]

    def px(x, y, c, k=False):
        if 0 <= x < W and 0 <= y < H:
            a[y, x, :3] = c
            a[y, x, 3] = 255
            if k:
                keep[y, x] = True
    for y in range(sy - 1, sy + 1):                                # plinth
        for x in range(sx - 6, sx + 6):
            px(x, y, bas[4 if y == sy - 1 and x < sx + 3 else (3 if x < sx + 3 else 2)])
    for y in range(sy - 8, sy - 1):                                # body: front face and a narrow side face
        for x in range(sx - 4, sx + 3):
            c = wood[3] if (x - sx) % 2 == 0 else wood[2]
            if x in (sx - 4, sx + 2):
                c = wood[1]
            if y == sy - 2:
                c = wood[1]
            px(x, y, c)
        for x in range(sx + 3, sx + 5):
            px(x, y, wood[1 if x > sx + 3 else 2])
    for y in range(sy - 7, sy - 3):                                # the opening, the mirror's glint
        for x in range(sx - 2, sx + 1):
            px(x, y, wood[0])
    px(sx - 1, sy - 6, R('gold')[4], True)
    px(sx - 1, sy - 5, R('gold')[2], True)
    for y in range(sy - 12, sy - 8):                               # roof
        k_ = y - (sy - 12)
        half = 2 + int(k_ * 1.4)
        for x in range(sx - half - 1, sx + half + 1):
            lit = x < sx
            c = roof[3 if lit else 1] if k_ % 2 == 0 else roof[2 if lit else 1]
            if k_ == 3:
                c = roof[1]
            px(x, y, c)
    for x in range(sx - 2, sx + 2):
        px(x, sy - 13, roof[4 if x < sx else 2])
    px(sx - 7, sy - 10, roof[3]); px(sx + 6, sy - 10, roof[1])
    for x in range(sx - 5, sx + 5):
        px(x, sy - 8, wood[0])                                     # the eave's shadow
    for (x, y) in ((sx - 3, sy - 12), (sx - 4, sy - 11), (sx - 2, sy - 12), (sx - 6, sy - 9), (sx + 1, sy - 11)):
        px(x, y, moss[4 if x < sx else 3])
    for x in range(sx - 4, sx + 3):                                # straw rope and two paper streamers
        px(x, sy - 7, R('cord')[4 if (x + f) % 2 else 3], True)
    for k_, x0 in enumerate((sx - 5, sx + 3)):                    # paper streamers at the corners
        fl = (f + k_) % 4 < 2
        for j, (dx, dy) in enumerate(((0, 0), (0, 1), (1 if fl else -1, 2), (0, 3))):
            px(x0 + dx, sy - 8 + dy, paper[1 if j % 2 == 0 else 0], True)
    cx, cy = sx - 6, sy - 2                                        # the candle on its dish
    px(cx - 1, cy, R('gold')[2]); px(cx, cy, R('gold')[2]); px(cx + 1, cy, R('gold')[1])
    for y in range(cy - 3, cy):
        px(cx, y, R('eelbelly')[6], True)
    return a, keep, (cx + 0.5, cy - 4)


def draw_flame(a, fx, fy, f, flare=0.0, flicker=0.5):
    """A small candle flame that flickers, with a warm halo in alpha steps; flare makes it bloom."""
    H, W = a.shape[:2]
    fl = R('flame')
    rng = random.Random(f * 7 + 3)
    h = 4 + int(round(flicker * 1.5)) + int(round(flare * 5))
    lean = rng.choice((-1, 0, 0, 1)) if flare < 0.5 else 0
    halo = np.zeros((H, W), bool)
    for j in range(h):
        y = int(fy) - j
        w_ = 1 if j > h * 0.62 else 2 + (flare > 0.5 and h * 0.15 < j < h * 0.5)
        for dx in range(w_):
            x = int(fx) + dx - (w_ // 2) + (lean if j > h * 0.5 else 0)
            if 0 <= x < W and 0 <= y < H:
                c = fl[4] if (j < h * 0.45 and dx == w_ // 2) else (fl[3] if j < h * 0.75 else fl[2])
                if j == h - 1:
                    c = fl[1]
                a[y, x] = (*c, 255)
                halo[y, x] = True
    # halo
    m = halo
    for k, al in ((1, 150), (2, 80), (3, 36)) if flare < 0.5 else ((1, 170), (2, 110), (3, 60), (4, 30), (5, 14)):
        g = ndi.binary_dilation(m, iterations=1) & ~m & (a[..., 3] == 0)
        a[g] = (*fl[2 if k < 2 else 1], int(al * (0.8 + 0.4 * flicker)))
        m = m | g
    return a


def draw_motes(a, x0, y0, t, n, amount, seed=5):
    """Spirit motes rising from the shrine, swaying and fading (glow and flame colours)."""
    if amount <= 0:
        return
    H, W = a.shape[:2]
    rng = random.Random(seed)
    for k in range(n):
        ph = (t * rng.uniform(0.8, 1.3) + rng.random()) % 1.0
        if ph > amount:
            continue
        x = x0 + rng.uniform(-12, 12) + math.sin(ph * 9 + k) * 3
        y = y0 - ph * rng.uniform(26, 44)
        c = R('glow')[5 if ph < 0.4 else (4 if ph < 0.7 else 3)] if k % 3 else R('flame')[4 if ph < 0.5 else 3]
        xi, yi = int(x), int(y)
        if 0 <= xi < W and 0 <= yi < H and a[yi, xi, 3] < 255:
            a[yi, xi] = (*c, 255 if ph < 0.75 else 150)
            if ph < 0.6 and k % 2 == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= xi + dx < W and 0 <= yi + dy < H and a[yi + dy, xi + dx, 3] == 0:
                        a[yi + dy, xi + dx] = (*R('glow')[3], 110)


def draw_turtle(p, f):
    cl, info = build_turtle(p)
    b = render(cl, TW, TH, 1.0, TOX, TOY, thin=T_THIN, shadow_bias=1.2)
    img = paint_turtle(b, p, info)
    turtle_eyes(img, b, p, info, TOX, TOY)
    inner_lines(img, b, thr=2.6, skip=T_THIN)
    below, uw = split_water(img, b, 1.0, depths=(3.5, 8.0, 14.0), alphas=(210, 160, 100), lift=1.0)
    a = img.rgba()
    keep = img.keep.copy()
    d = AP.despeckle(a)
    d[keep] = a[keep]
    d = AP.selout(d)
    above = d[..., 3] > 0
    out = below.copy()
    out[above] = d[above]
    turtle_tufts(out, b, info, f, TOX, TOY)
    # the shrine, lashed on top of the shell
    X, Y, _ = project(info['top'], 1.0, TOX, TOY)
    sx, sy = int(round(X)), int(round(Y))
    sl, sk, (fx, fy) = draw_shrine(TW, TH, sx, sy, f, p['flare'], p['flame'])
    sd = AP.despeckle(sl)
    sd[sk] = sl[sk]
    sd = AP.selout(sd)
    m = sd[..., 3] > 0
    out[m] = sd[m]
    yy, xx = np.mgrid[0:TH, 0:TW]
    warm = (np.hypot(xx - fx, (yy - fy) * 1.2) < 4 + 4 * p['flare']) & (out[..., 3] == 255) & ~m
    out[warm, :3] = step_rgb(out[..., :3], 1)[warm]
    out = draw_flame(out, fx, fy, f, p['flare'], p['flame'])
    # water: a foam line where the shell and the neck break the surface, slow rings
    foam = R('foam')
    wl = b.m & (np.abs(b.P[..., 1]) < 0.75) & above
    put_px(out, wl & (np.cos(xx * 0.9 + f) > -0.3), foam[3])
    for dx in (-1, 1):
        side = shifted(wl, 0, dx) & (out[..., 3] < 255)
        put_px(out, side, foam[2], 220)
    t = p['t']
    for j in range(2):
        fr_ = (t + j / 2) % 1.0
        R_ = SH_L + 4 + 14 * fr_
        ring, ang, _ = ellipse_ring(TH, TW, TOX, TOY + 1, R_, R_ * SP * 1.25, 1.0)
        put_px(out, ring & (np.cos(ang * 7 + j) > -0.2 + 0.8 * fr_) & (out[..., 3] < 200), foam[2 if fr_ < 0.5 else 1],
               int(160 * (1 - fr_)) + 40)
    # little swirls where the front limbs stroke under the surface
    for side, ph0 in ((1, 0.0), (-1, 0.5)):
        ph = (p['paddle'] + ph0) % 1.0
        if ph < 0.5:
            P = np.array([SH_L * 0.75, 0.0, side * SH_W * 1.15]) @ info['Ry'].T
            Xs, Ys, _ = project(P, 1.0, TOX, TOY)
            r_ = 1.5 + 5 * ph
            ring, ang, _ = ellipse_ring(TH, TW, Xs, Ys, r_, r_ * SP * 1.4, 1.0)
            put_px(out, ring & (out[..., 3] < 200) & (np.cos(ang * 3) > -0.5), foam[2], int(170 * (1 - 2 * ph)) + 40)
    draw_motes(out, fx + 4, fy - 3, t, 18, p['motes'])
    return out


def t_idle(f, n=16):
    """Breathing (the throat pumps, the shell lifts a pixel), a small head bob, a slow paddle and a blink."""
    t = f / n
    flick = [0.5, 0.8, 0.3, 0.6, 0.9, 0.4, 0.7, 0.2][f % 8]
    br = 0.5 - 0.5 * math.cos(2 * math.pi * t)
    return turtle_pose(t=t, bob=1.0 if 5 <= f < 12 else 0.0, flame=flick, lid=0.05 if f in (10, 11) else 1.0,
                       paddle=t, throat=br, neck=0.12 * br, head_pitch=0.06 * math.sin(2 * math.pi * t + 0.6))


def t_bow(f, n=24):
    """A slow, deep nod to the guardian: the neck stretches, the head lowers to the water with the
    eyes closed, holds, and comes back up; the candle flares and spirit motes rise."""
    t = f / n
    flick = [0.5, 0.8, 0.3, 0.6, 0.9, 0.4, 0.7, 0.2][f % 8]
    up = float(smooth01(f / 4.0)) * (1 - float(smooth01((f - 4) / 5.0)))
    bow = float(smooth01((f - 4) / 6.0)) * (1 - float(smooth01((f - 15) / 6.0)))
    neck = 0.5 * up + 0.85 * bow
    pitch = 0.12 * up - 0.62 * bow
    flare = float(np.clip(bow * 1.2, 0, 1)) * (1 - float(smooth01((f - 17) / 5.0)) * 0.6)
    motes = float(np.clip((f - 7) / 6.0, 0, 1))
    lid = 1.0 if f < 7 or f > 18 else 0.05
    return turtle_pose(t=t, neck=neck, head_pitch=pitch, lid=lid, flame=flick, flare=flare, motes=min(1.0, motes),
                       paddle=0.25 + 0.2 * t, bob=1.0 if 9 <= f <= 15 else 0.0)


T_ANIMS = {'idle': (16, 8, t_idle), 'bow': (24, 8, t_bow)}


# ================================================================ rebuild
def rebuild_fish(out=None, log=print):
    out = out or os.path.join(OUT, 'plum_seed_fish')
    metas = []
    for anim, (n, fps, W, H, ox, oy) in FISH.items():
        frames, path = [], []
        for f in range(n):
            a, c = fish_frame(anim, f)
            frames.append(a)
            path.append([int(round(c[0])), int(round(c[1]))])
        extra = dict(anchor_is='the fish centre (frame 0)')
        if anim != 'swim':
            extra['water_y'] = oy
        if anim in ('jump', 'happy', 'splash_down'):
            extra['path'] = path
            extra['path_is'] = 'the fish centre in each frame (the arc is drawn inside the wide frame)'
        if anim == 'present_gift':
            extra['note'] = 'holds up the Plum Seeds bundle; floats at the surface (water_y)'
        metas.append(save_anim(out, 'plum_seed_fish', anim, frames, fps, path[0], extra=extra,
                               water_y=oy if anim != 'swim' else H))
        log(f'  fish {anim}: {n} frames')
    return metas


def rebuild_turtle(out=None, log=print):
    out = out or os.path.join(OUT, 'old_mossback')
    metas = []
    frames = {anim: [draw_turtle(fn(f, n), f) for f in range(n)] for anim, (n, fps, fn) in T_ANIMS.items()}
    x0, y0, x1, y1 = T_CROP                                   # fixed: the scene reads this frame size and anchor
    for anim, fr in frames.items():
        lost = sum(int((f_[..., 3] > 0).sum() - (f_[y0:y1, x0:x1, 3] > 0).sum()) for f_ in fr)
        if lost:
            log(f'  mossback {anim}: {lost} px fall outside the frame')
    for anim, fr in frames.items():
        n, fps, fn = T_ANIMS[anim]
        fr = [f_[y0:y1, x0:x1] for f_ in fr]
        metas.append(save_anim(out, 'old_mossback', anim, fr, fps, (TOX - x0, TOY - y0),
                               extra=dict(anchor_is='the water line under the shell centre', water_y=TOY - y0),
                               water_y=TOY - y0 - 14))
        log(f'  mossback {anim}: {n} frames')
    return metas


def rebuild_item(out=None, log=print):
    out = out or os.path.join(OUT, 'items')
    metas = []
    for size in (32, 64):
        frames = [seed_bundle(size, f, 8) for f in range(8)]
        metas.append(save_anim(out, 'plum_seeds', f'icon{size}_shine', frames, 8, (size // 2, size // 2),
                               extra=dict(anchor_is='icon centre', item='Plum Seeds'), water_y=size))
        Image.fromarray(frames[0], 'RGBA').save(os.path.join(out, f'plum_seeds_icon{size}.png'))
        log(f'  plum seeds icon {size}')
    return metas


# ================================================================ the river school
# a small slim schooling fish, seen from the side just under the surface, swimming right (with the
# current): dark olive-jade back, silver-jade flank with a pale lateral stripe, pale belly, a forked
# tail that beats (seen foreshortened as it swings toward and away from you), a soft wave running
# down the body; once a cycle it rolls a little and its flank catches the light in a flash
RIVER_RAMPS['school'] = [(14, 26, 30), (22, 40, 42), (32, 56, 54), (48, 78, 72), (72, 106, 96), (104, 138, 124),
                         (146, 174, 158), (196, 214, 200), (238, 246, 236)]
pixel.RAMPS['er_school'] = RIVER_RAMPS['school']
for _i, _c in enumerate(RIVER_RAMPS['school']):
    pixel.PAL[f'er_school{_i}'] = _c
    pixel.LOOKUP.setdefault(tuple(_c), ('er_school', _i))

SCH_W, SCH_H = 24, 12
SCH_AT = (12, 6)                 # anchor: the middle of the body
SCH_N, SCH_FPS = 10, 12
SCH_BODY = 12.0                  # snout to the root of the tail; the tail adds ~4.5 (16-17 px in all)
SCH_FLASH = {5: 0.35, 6: 1.0, 7: 0.6}


def school_frame(f, n=SCH_N):
    """One frame of the swim cycle (n frames, loops)."""
    ph = 2 * math.pi * f / n
    flash = SCH_FLASH.get(f, 0.0)
    col = RIVER_RAMPS['school']
    a = np.zeros((SCH_H, SCH_W, 4), np.uint8)
    x0 = SCH_AT[0] - SCH_BODY / 2 - 1.5               # the tail root; the snout is at x0 + SCH_BODY
    y0 = SCH_AT[1] + 0.5 + 0.25 * math.sin(ph + 0.6)  # a slight rise and fall
    roll = 0.25 * flash                                  # rolled toward you: less back, more flank

    def wave(s):                                        # the body wave, seen from a little above
        amp = 0.05 + 0.55 * ((SCH_BODY - s) / (SCH_BODY + 4.5)) ** 2
        return amp * math.sin(ph - 0.55 * (SCH_BODY - s))

    def half(s):                                        # body half-height: slim, deepest behind the head
        if s < 0 or s > SCH_BODY:
            return 0.0
        if s > 6.8:                                     # the head narrows to a pointed snout
            k = (s - 6.8) / (SCH_BODY - 6.8 + 0.3)
            return 2.35 * max(0.0, 1 - k * k) ** 0.75
        k = (s - 6.8) / 7.6
        return max(0.75, 2.35 * max(0.0, 1 - k * k) ** 0.55)

    def put(x, y, c, al=255):
        if 0 <= x < SCH_W and 0 <= y < SCH_H and (a[y, x, 3] == 0 or al >= a[y, x, 3]):
            a[y, x, :3] = c
            a[y, x, 3] = al

    tail_k = 0.55 + 0.45 * abs(math.cos(ph - 1.1))     # the tail swings: foreshortened when edge-on
    for py in range(SCH_H):
        for px in range(SCH_W):
            s = px + 0.5 - x0
            yc = y0 + wave(min(max(s, 0.0), SCH_BODY))
            # -- the tail: a forked fin behind the root
            if -4.6 * tail_k <= s < 0.4:
                q = -s / (4.6 * tail_k)                   # 0 at the root .. 1 at the tips
                yt = y0 + wave(0.0) * (1 + 1.6 * q)
                span = 0.8 + 2.0 * q
                dy = abs(py + 0.5 - yt)
                notch = 1.6 * max(0.0, (q - 0.45) / 0.55)
                if dy < span and dy >= notch:
                    put(px, py, col[3 + (dy > span - 0.9) - (q > 0.7)], 200 - int(50 * q))
                continue
            h = half(s)
            if h <= 0:
                continue
            t = (py + 0.5 - yc) / h                        # -1 back .. +1 belly
            # -- dorsal fin (mid-back, swept back) and a small anal fin
            if t < -1 and 5.0 <= s <= 7.6:
                fh = 1.7 * (s - 5.0) / 2.6 if s < 7.0 else 1.7 * (7.6 - s) / 0.6
                if -(py + 0.5 - yc) - h < fh:
                    put(px, py, col[2], 190)
                continue
            if t > 1 and 2.4 <= s <= 4.0 and (py + 0.5 - yc) - h < 1.0:
                put(px, py, col[4], 150)
                continue
            if abs(t) > 1:
                continue
            back = -0.3 - roll                             # where the dark back meets the flank
            if t < back:
                c = 1 if t < -0.75 else 2
            elif t < 0.5:
                tf = (t - back) / (0.5 - back)               # 0 top of the flank .. 1 low
                c = 6 if tf < 0.3 else 5                     # sky light on the upper flank
                if abs(t - (0.05 - roll * 0.5)) < 0.17 and s < SCH_BODY - 2:
                    c = 6 + (flash > 0.5)                    # the pale lateral stripe
                if tf > 0.75:
                    c = 4
            else:
                c = 7 if t < 0.85 else 5                     # pale belly, its lower edge in shade
            # light falls from the upper left: the tail end of the flank a little duller
            if s < 3.0 and c >= 5:
                c -= 1
            # gill line, eye
            if abs(s - 9.2) < 0.5 and -0.4 < t < 0.7:
                c = max(3, c - 2)
            if flash > 0 and back <= t < 0.85:
                sweep = abs(s - (2.0 + 9.0 * (1 - flash)))   # the flash runs down the flank from the head
                if sweep < 4.5 * flash + 1.0:
                    c = min(8, c + 1 + (sweep < 2.5 * flash))
            put(px, py, col[c])
    # the eye: a dark pupil with a glint of silver behind it, just behind the snout
    ex, ey = int(x0 + SCH_BODY - 1.9), int(math.floor(y0 + wave(SCH_BODY - 1.9)))
    if 0 <= ey < SCH_H and 0 < ex < SCH_W and a[ey, ex, 3]:
        a[ey, ex, :3] = col[0]
        if a[ey, ex - 1, 3]:
            a[ey, ex - 1, :3] = col[7]
    return a


def rebuild_school(out=None, log=print):
    out = out or os.path.join(OUT, 'river_school')
    frames = [school_frame(f) for f in range(SCH_N)]
    meta = save_anim(out, 'river_school', 'swim', frames, SCH_FPS, SCH_AT,
                     extra=dict(anchor_is='the middle of the body; faces right (swims with the current)',
                                length_px=int(round(SCH_BODY + 4.6)), flash_frames=sorted(SCH_FLASH)),
                     water_y=2)
    log(f'  river school swim: {SCH_N} frames')
    return [meta]


def overview(path):
    """One sheet with a frame of everything, at 2x, on the river backdrop."""
    tiles = []
    for folder, names in (('eel_guardian', ['eel_guardian_idle', 'eel_guardian_facing_idle', 'eel_guardian_portrait_idle_framed']),
                          ('plum_seed_fish', ['plum_seed_fish_swim', 'plum_seed_fish_present_gift', 'plum_seed_fish_jump']),
                          ('river_school', ['river_school_swim']),
                          ('old_mossback', ['old_mossback_idle', 'old_mossback_bow']),
                          ('items', ['plum_seeds_icon64_shine', 'plum_seeds_icon32_shine'])):
        for nm in names:
            p_ = os.path.join(OUT, folder, nm)
            if not os.path.exists(p_ + '.json'):
                continue
            m = json.load(open(p_ + '.json'))
            sh = Image.open(p_ + '_sheet.png')
            k = {'plum_seed_fish_jump': 9, 'old_mossback_bow': 12, 'plum_seed_fish_present_gift': 9}.get(nm, 0)
            r_, c_ = divmod(k, m['sheet_cols'])
            fr = sh.crop((c_ * m['w'], r_ * m['h'], (c_ + 1) * m['w'], (r_ + 1) * m['h']))
            bg = Image.fromarray(backdrop(m['w'], m['h'], m.get('water_y', m['h']) - (40 if 'guardian' in nm and 'portrait' not in nm else 0)), 'RGBA')
            bg.alpha_composite(fr)
            tiles.append(bg.resize((m['w'] * 2, m['h'] * 2), Image.NEAREST))
    pad = 8
    rows, row, wsum = [], [], 0
    for t in tiles:
        if row and wsum + t.width > 1600:
            rows.append(row)
            row, wsum = [], 0
        row.append(t)
        wsum += t.width + pad
    rows.append(row)
    Wt = max(sum(t.width + pad for t in r) for r in rows) + pad
    Ht = sum(max(t.height for t in r) + pad for r in rows) + pad
    im = Image.new('RGBA', (Wt, Ht), (24, 22, 26, 255))
    y = pad
    for r in rows:
        x = pad
        for t in r:
            im.paste(t, (x, y))
            x += t.width + pad
        y += max(t.height for t in r) + pad
    im.save(path)


def rebuild(log=print):
    """Everything: the guardian (6 scene anims + portraits), the plum-seed fish (5 anims), the river
    school (1 anim), Old Mossback (2 anims), the Plum Seeds icons, and an overview sheet."""
    os.makedirs(OUT, exist_ok=True)
    metas = (rebuild_guardian(log=log) + rebuild_fish(log=log) + rebuild_school(log=log) + rebuild_turtle(log=log)
             + rebuild_item(log=log))
    write_index()
    overview(os.path.join(OUT, 'eel_river_creatures_overview_2x.png'))
    return metas


def write_index():
    """index.json: every animation JSON in the creature folders (framed portraits included)."""
    import glob
    rows = []
    for path in sorted(glob.glob(os.path.join(OUT, '*', '*.json'))):
        with open(path) as fh:
            m = json.load(fh)
        rows.append({k: m[k] for k in ('name', 'anim', 'frames', 'fps', 'w', 'h', 'anchor')})
    with open(os.path.join(OUT, 'index.json'), 'w') as fh:
        fh.write(compact_json(rows))


if __name__ == '__main__':
    rebuild()
