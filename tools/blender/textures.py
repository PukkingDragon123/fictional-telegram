"""Paint the shared texture set for the painted buildings (no Blender needed: numpy only).

    <bvenv python> tools/blender/textures.py

Writes src/assets/models/tex/*.png and tex/cards.json (where each card sits in the card atlas,
read by the model scripts for their UVs and by src/world/painted.js for runtime cards). Every texture is painted stroke by stroke
(lib/paint.py), then quantised to a small palette so it reads as painted pixels, not noise.

Tileable textures (repeat in both axes; the models map them at a fixed texel density, see
lib/pt.py TEX):
  logs      a log's face unrolled (U along the log, V from the bottom groove to the top)
  shingles  wooden roof shingles, staggered rows, a shadow under each row, a little moss
  stone     fieldstone with dark mortar, painted top-light on each stone, moss on a few
  wood      natural plank wood, vertical boards (tinted per material: honey, cedar, dark)
  boards    light painted boards (tinted per material: red door, green shutters, cream)
  trim      smooth cream paint (tinted)
  metal     brushed light grey (tinted: iron, brass, copper)
  water     the hot tub's water (scrolled at runtime)
Card atlas (cards.png, alpha cut-outs, not tiling): log ends, signs, window rooms, flowers, flag,
smoke and steam puffs, the bar's bottle shelves.
Per-helper card sheets: tools/blender/sheets/<tag>.py -> cards_<tag>.png + .json (sheets/_example.py);
`textures.py --sheet <tag>` rebuilds one of them and touches nothing else. sign(text) paints a sign
board in the game's chunky sign font for any text.
"""
import os
import sys
import json
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
from paint import Canvas, rgb, mix, shade  # noqa: E402
import numpy as np  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'src', 'assets', 'models', 'tex')
os.makedirs(OUT, exist_ok=True)


# ------------------------------------------------------------------ square timbers (v2)
def hewn(name='logs', base=0xc88e56, seed=11, W=256, H=32):
    """a squared log's face, hewn by an adze: long grain, scalloped adze cuts across it, knots and
    checks. Flat (no round shading): the bevels and the baked light do the form."""
    c = Canvas(W, H, seed=seed)
    c.fill(base)
    c.tint_noise(6, 0.05)
    c.warm_cool(4, 0.04)
    for _ in range(230):
        y = c.r(0, H)
        b = c.a[int(y) % H, int(c.r(0, W - 1))]
        c.stroke(c.r(0, W), y, c.r(-0.03, 0.03), c.r(16, 80), c.pick([1, 1, 1.4]), b * c.pick([0.86, 0.9, 1.1, 1.13]),
                 alpha=c.r(0.4, 0.85), wobble=c.r(0, 0.6))
    for _ in range(34):  # adze scallops: a lit dish with a dark lip on its far side
        x, y, w = c.r(0, W), c.r(0, H), c.r(7, 15)
        c.stroke(x, y, c.r(-0.12, 0.12), w, c.r(3.5, 6), shade(base, 1.1), alpha=0.55, taper=0.8)
        c.stroke(x + w, y - 2, math.pi / 2 + c.r(-0.25, 0.25), c.r(4, 7), 1, shade(base, 0.68), alpha=0.75, taper=0.5)
    for _ in range(4):
        x, y = c.r(0, W), c.r(8, H - 8)
        c.dab(x, y, 3.0, shade(base, 0.78), squash=0.6)
        c.dab(x, y, 1.7, shade(base, 0.5), squash=0.6)
        c.dab(x - 0.7, y - 0.5, 0.7, 0x3e2414)
    for _ in range(10):
        c.stroke(c.r(0, W), c.r(4, H - 4), c.r(-0.06, 0.06), c.r(6, 18), 1, shade(base, 0.45), alpha=0.9, taper=0.9)
    c.quantize(16)
    c.save(os.path.join(OUT, name + '.png'))


def birch(W=256, H=32):
    """birch bark on a squared log: chalk white, black lenticels across, peeled warm patches"""
    c = Canvas(W, H, seed=13)
    c.fill(0xeee8dc)
    c.tint_noise(5, 0.04)
    for _ in range(160):
        c.stroke(c.r(0, W), c.r(0, H), c.r(-0.03, 0.03), c.r(10, 50), 1, c.pick([0xe2dccf, 0xf6f2ea, 0xd8d2c6]), alpha=0.7)
    for _ in range(70):  # lenticels: short dark dashes across the grain
        x, y = c.r(0, W), c.r(0, H)
        c.stroke(x, y, c.r(-0.05, 0.05), c.r(3, 11), c.pick([1, 1, 1.5]), c.pick([0x2a2622, 0x3a3430, 0x55504a]), alpha=0.95, taper=0.7)
    for _ in range(9):  # black knots / scars
        x, y = c.r(0, W), c.r(6, H - 6)
        for _ in range(c.ri(3, 6)):
            c.dab(x + c.r(-3, 3), y + c.r(-2, 2), c.r(0.8, 2.0), 0x1e1c1a, squash=0.6)
    for _ in range(6):  # peeled bark
        x, y = c.r(0, W), c.r(0, H)
        c.stroke(x, y, 0, c.r(6, 14), c.r(2, 3), 0xd8a878, alpha=0.8)
    c.quantize(12)
    c.save(os.path.join(OUT, 'birch.png'))


ROOF_RAMPS = {  # [base, dark, light, ridge] (src/data/construct.js ROOF_COLS)
    'red': [0xc8443a, 0x8e2a26, 0xe0664a, 0x6a2018], 'slate': [0x5a6a8a, 0x3e4a66, 0x7a8cac, 0x2e3850],
    'green': [0x4f8a44, 0x35662e, 0x6aa858, 0x284a22], 'cedar': [0xa8683a, 0x7a4624, 0xc8884e, 0x5a3418],
    'thatch': [0xd8b860, 0xa88a3a, 0xeed488, 0x806428], 'teal': [0x3a9a9a, 0x24706e, 0x5ab8b4, 0x1a5050],
}


def slabs(name, ramp, seed):
    """slab shingles seen down the slope: columns of thick split slabs (the rows are geometry),
    a lit left bevel, a dark gap, splits, chips and a bit of moss"""
    base, dark, light, gap = ramp
    c = Canvas(128, 128, seed=seed)
    c.fill(gap)
    x = 0
    while x < 128:
        w = c.ri(13, 22)
        if x + w > 128 - 9:
            w = 128 - x
        col = c.jitter(c.pick([base, base, base, dark, light]), 0.05)
        c.rect(x + 1, 0, x + w, 128, col)
        for _ in range(int(w * 3)):
            c.stroke(x + c.r(1.5, w - 0.5), c.r(0, 128), math.pi / 2 + c.r(-0.04, 0.04), c.r(8, 34), c.pick([1, 1.4]),
                     col * c.pick([0.86, 0.9, 1.1, 1.14]), alpha=c.r(0.45, 0.8), wobble=c.r(0, 0.4))
        c.rect(x + 1, 0, x + 2, 128, shade(col, 1.22), alpha=0.8)
        c.rect(x + w - 1, 0, x + w, 128, shade(col, 0.74), alpha=0.8)
        for _ in range(c.ri(1, 3)):  # a split down the slab
            c.stroke(x + c.r(3, w - 3), c.r(0, 128), math.pi / 2 + c.r(-0.08, 0.08), c.r(8, 22), 1, shade(gap, 1.1), alpha=0.9, taper=0.8)
        if c.r() < 0.5:  # a chipped corner
            c.dab(x + c.pick([2, w - 2]), c.r(0, 128), c.r(1.2, 2.2), gap, alpha=0.9)
        x += w
    for _ in range(9):  # moss in the gaps
        mx, my = c.r(0, 128), c.r(0, 128)
        for _ in range(c.ri(3, 7)):
            c.dab(mx + c.r(-2.5, 2.5), my + c.r(-3, 3), c.r(0.7, 1.5), c.pick([0x7f8f46, 0x6c7d3c, 0x8fa050]))
    c.tint_noise(4, 0.04)
    c.quantize(16)
    c.save(os.path.join(OUT, name + '.png'))


def thatch(name, ramp, seed):
    """thatch: bundles of straw down the slope, darker in the hollows between bundles"""
    base, dark, light, gap = ramp
    c = Canvas(128, 128, seed=seed)
    c.fill(dark)
    for _ in range(900):
        x = c.r(0, 128)
        c.stroke(x, c.r(0, 128), math.pi / 2 + c.r(-0.12, 0.12), c.r(8, 26), c.pick([1, 1, 1.5]),
                 c.pick([base, base, light, dark, shade(base, 1.08)]), alpha=c.r(0.6, 1.0))
    for x in range(0, 128, 16):  # bundle hollows
        xx = x + c.r(-2, 2)
        for _ in range(40):
            c.stroke(xx + c.r(-1, 1), c.r(0, 128), math.pi / 2, c.r(4, 12), 1, gap, alpha=0.6)
    c.quantize(12)
    c.save(os.path.join(OUT, name + '.png'))


def rock():
    """the face of a chunky cut stone block (the blocks are geometry): speckles, chisel strokes, chips"""
    c = Canvas(64, 64, seed=37)
    c.fill(0xa8a397)
    c.tint_noise(4, 0.07)
    c.warm_cool(3, 0.05)
    for _ in range(220):
        x, y = c.r(0, 64), c.r(0, 64)
        b = c.a[int(y) % 64, int(x) % 64]
        c.stroke(x, y, c.r(-0.6, 0.6), c.r(2, 6), c.pick([1, 1.5, 2]), b * c.pick([0.88, 0.92, 1.08, 1.12]), alpha=0.65)
    for _ in range(60):
        c.dab(c.r(0, 64), c.r(0, 64), c.r(0.5, 0.9), c.pick([0x6e6a62, 0xd2cec4, 0x8a857a]), alpha=0.9)
    for _ in range(5):  # hairline cracks
        c.stroke(c.r(0, 64), c.r(0, 64), c.r(0, math.pi), c.r(5, 12), 1, 0x5c5852, alpha=0.85, taper=0.8, wobble=0.8)
    c.quantize(12)
    c.save(os.path.join(OUT, 'rock.png'))


def brick():
    """chunky bricks (0.4 x 0.2 units at 80 texels / unit), cream mortar, a few burnt ones"""
    c = Canvas(128, 128, seed=41)
    c.fill(0xc8bca8)
    for _ in range(80):
        c.dab(c.r(0, 128), c.r(0, 128), c.r(0.5, 1), c.pick([0xb0a490, 0xd8ccb8]), alpha=0.8)
    BR = [0xb8583a, 0xa84e34, 0xc4643e, 0xb05436, 0xc86a48, 0x9a4630]
    for row in range(8):
        y0 = row * 16
        off = (row % 2) * 16 + c.ri(-3, 3)
        for k in range(-1, 5):
            x = k * 32 + off + c.r(-1, 1)
            w = 32 - 3 + c.r(-1, 1)
            col = c.jitter(c.pick(BR) if c.r() > 0.08 else 0x6e3226, 0.05)
            c.rect(x + 1.5, y0 + 1.5, x + w, y0 + 14, col)
            c.rect(x + 1.5, y0 + 1.5, x + w, y0 + 3, shade(col, 1.16), alpha=0.8)
            c.rect(x + 1.5, y0 + 13, x + w, y0 + 14, shade(col, 0.72), alpha=0.8)
            for _ in range(10):
                c.stroke(x + c.r(3, w - 3), y0 + c.r(4, 12), c.r(-0.3, 0.3), c.r(2, 6), c.pick([1, 1.5]), col * c.pick([0.88, 1.1]), alpha=0.6)
            if c.r() < 0.35:  # chipped corner
                c.dab(x + c.pick([2.5, w - 1]), y0 + c.pick([2.5, 13]), c.r(1.2, 2), 0xc8bca8)
    c.quantize(16)
    c.save(os.path.join(OUT, 'brick.png'))


PLASTERS = {'cream': 0xf0e2c0, 'mint': 0xa8d8b8, 'rose': 0xf0b0a8, 'sky': 0xa8ccec, 'butter': 0xf6d878}


def plaster(name, col, seed):
    """lime plaster: trowel strokes, hairline cracks, a chip showing the brick under it.
    128 px at 80 tpu, the brick's size: plaster walls are the brick walls' geometry retextured"""
    c = Canvas(128, 128, seed=seed)
    c.fill(col)
    c.tint_noise(3, 0.04)
    for _ in range(420):
        c.stroke(c.r(0, 128), c.r(0, 128), c.r(-0.5, 0.5), c.r(5, 18), c.pick([2, 3, 4]), shade(col, c.pick([0.95, 0.97, 1.03, 1.05])), alpha=0.6, taper=0.8)
    for _ in range(5):
        c.stroke(c.r(0, 128), c.r(0, 128), c.r(0.8, 2.3), c.r(4, 12), 1, shade(col, 0.72), alpha=0.8, taper=0.8, wobble=0.8)
    for _ in range(2):
        x, y = c.r(10, 118), c.r(10, 118)
        c.dab(x, y, 2.8, shade(col, 0.8), squash=0.7)
        c.dab(x, y, 1.7, 0xb8583a, squash=0.6)
    c.quantize(8)
    c.save(os.path.join(OUT, name + '.png'))


def flags():
    """a flagstone floor: big squarish slabs, a lit top-left edge, dark joints"""
    c = Canvas(128, 128, seed=43)
    c.fill(0x4e4a44)
    ST = [0xa8a296, 0x9a958a, 0xb2ac9e, 0x938d82, 0xa0998c]
    # rows of slabs of random width, row heights random: rectangles that don't line up
    y = 0
    while y < 128:
        hgt = c.ri(26, 40) if y + 40 < 128 else 128 - y
        x = c.ri(-12, 0)
        while x < 128:
            w = c.ri(28, 46)
            col = c.jitter(c.pick(ST), 0.05)
            c.rect(x + 2, y + 2, x + w - 1, y + hgt - 1, col)
            c.rect(x + 2, y + 2, x + w - 1, y + 3, shade(col, 1.15), alpha=0.8)
            c.rect(x + 2, y + 2, x + 3, y + hgt - 1, shade(col, 1.1), alpha=0.7)
            c.rect(x + 2, y + hgt - 2, x + w - 1, y + hgt - 1, shade(col, 0.78), alpha=0.8)
            for _ in range(int(w * hgt / 25)):
                c.stroke(x + c.r(4, w - 4), y + c.r(4, hgt - 4), c.r(-0.6, 0.6), c.r(2, 6), c.pick([1, 1.5, 2]), col * c.pick([0.9, 0.94, 1.06, 1.1]), alpha=0.6)
            if c.r() < 0.3:
                c.stroke(x + c.r(6, w - 6), y + c.r(6, hgt - 6), c.r(0, 3), c.r(5, 12), 1, 0x5c5852, alpha=0.8, taper=0.8, wobble=0.6)
            x += w
        y += hgt
    c.quantize(16)
    c.save(os.path.join(OUT, 'flags.png'))


def checker():
    """red and cream tiles (0.25 units), glazed: a light glint, chipped corners, grout lines"""
    c = Canvas(64, 64, seed=47)
    c.fill(0x8a8278)
    for j in range(4):
        for i in range(4):
            col = c.jitter(0xd84a3a if (i + j) % 2 else 0xf2e8d4, 0.04)
            x, y = i * 16, j * 16
            c.rect(x + 1, y + 1, x + 16, y + 16, col)
            c.rect(x + 1, y + 1, x + 16, y + 2, shade(col, 1.12), alpha=0.8)
            c.rect(x + 15, y + 1, x + 16, y + 16, shade(col, 0.8), alpha=0.7)
            for _ in range(6):
                c.stroke(x + c.r(3, 13), y + c.r(3, 13), c.r(-0.4, 0.4), c.r(2, 5), 1, shade(col, c.pick([0.92, 1.06])), alpha=0.6)
            c.stroke(x + c.r(3, 6), y + c.r(3, 6), 0.5, c.r(2, 4), 1, shade(col, 1.25), alpha=0.8)
            if c.r() < 0.25:
                c.dab(x + c.pick([2, 15]), y + c.pick([2, 15]), 1.4, 0x8a8278)
    c.quantize(10)
    c.save(os.path.join(OUT, 'checker.png'))


def straw():
    """a woven straw mat: rows of plaited diagonal strands"""
    c = Canvas(64, 64, seed=53)
    c.fill(0xb8984e)
    for row in range(8):
        y0 = row * 8
        d = 1 if row % 2 else -1
        for k in range(-2, 18):
            x0 = k * 4
            col = c.jitter(c.pick([0xe0c87a, 0xd8be6e, 0xeed890, 0xd0b464]), 0.04)
            c.stroke(x0, y0 + (0 if d > 0 else 7), d * 1.1, 8, 2.4, col, alpha=1.0, taper=0.3)
            c.stroke(x0 + 1, y0 + (1 if d > 0 else 6), d * 1.1, 5, 1, shade(col, 1.15), alpha=0.7, taper=0.3)
        c.rect(0, y0 + 7, 64, y0 + 8, 0x9a7a38, alpha=0.8)
    c.quantize(10)
    c.save(os.path.join(OUT, 'straw.png'))


def moss():
    """a soft moss carpet: clumps of dark and light green, a few tiny white flowers"""
    c = Canvas(64, 64, seed=59)
    c.fill(0x5e8a44)
    for _ in range(260):
        c.dab(c.r(0, 64), c.r(0, 64), c.r(1, 2.6), c.pick([0x4a7438, 0x6a9a4c, 0x7aa856, 0x557f3e]), alpha=0.9)
    for _ in range(120):
        c.dab(c.r(0, 64), c.r(0, 64), c.r(0.5, 1), c.pick([0x8ab862, 0x3e6430]), alpha=0.9)
    for _ in range(7):
        x, y = c.r(0, 64), c.r(0, 64)
        c.dab(x, y, 0.9, 0xf6f2e4)
        c.dab(x + 0.6, y + 0.6, 0.5, 0xf3c335)
    c.quantize(10)
    c.save(os.path.join(OUT, 'moss.png'))


def plaid():
    """red plaid wool (sofa, armchair), woven: dark bands, a cream thread"""
    c = Canvas(32, 32, seed=67)
    c.fill(0xc8423a)
    for k in (4, 20):
        c.rect(k, 0, k + 6, 32, 0x8e2a26, alpha=0.75)
        c.rect(0, k, 32, k + 6, 0x8e2a26, alpha=0.75)
    for k in (14,):
        c.rect(k, 0, k + 1, 32, 0xf0dcb8, alpha=0.8)
        c.rect(0, k, 32, k + 1, 0xf0dcb8, alpha=0.8)
    for y in range(0, 32, 2):
        c.rect(0, y, 32, y + 1, (0, 0, 0), alpha=0.05)
    c.quantize(8)
    c.save(os.path.join(OUT, 'plaid.png'))


# ------------------------------------------------------------------ vertical boards
def boards(name, base_cols, seam, chip, seed, light=False):
    c = Canvas(128, 128, seed=seed)
    W, H = c.w, c.h
    widths = []
    while sum(widths) < W:
        widths.append(c.ri(10, 15))
    widths[-1] -= sum(widths) - W
    if widths[-1] < 6:
        widths[-2] += widths.pop()
    x = 0
    for w in widths:
        col = c.jitter(c.pick(base_cols), 0.05)
        c.rect(x, 0, x + w, H, col)
        # grain strokes along the board
        for _ in range(int(w * 2.2)):
            sx = x + c.r(0.8, w - 0.8)
            c.stroke(sx, c.r(0, H), math.pi / 2 + c.r(-0.03, 0.03), c.r(10, 50), c.pick([1, 1, 1.5]), col * c.pick([0.9, 0.94, 1.06, 1.1]), alpha=c.r(0.35, 0.75), wobble=c.r(0, 0.5))
        # a butt joint across some boards
        if c.r() < 0.45:
            jy = c.r(10, H - 10)
            c.rect(x + 1, int(jy), x + w, int(jy) + 1, seam)
            c.rect(x + 1, int(jy) + 1, x + w, int(jy) + 2, shade(col, 1.12), alpha=0.8)
            if not light:
                c.dab(x + 2.5, jy - 2, 0.8, 0x3a2818); c.dab(x + w - 2.5, jy - 2, 0.8, 0x3a2818)
        # knots on natural wood
        if not light and c.r() < 0.35:
            kx, ky = x + c.r(3, w - 3), c.r(0, H)
            c.dab(kx, ky, 2.4, shade(col, 0.82), squash=1.6, angle=math.pi / 2)
            c.dab(kx, ky, 1.2, shade(col, 0.55))
        # seam: dark line on the left, a lit bevel next to it
        c.rect(x, 0, x + 1, H, seam)
        c.rect(x + 1, 0, x + 2, H, shade(col, 1.1), alpha=0.6)
        c.rect(x + w - 1, 0, x + w, H, shade(col, 0.86), alpha=0.6)
        x += w
    # chipped paint / wear
    for _ in range(14 if light else 6):
        cx, cy = c.r(0, W), c.r(0, H)
        for _ in range(c.ri(2, 5)):
            c.dab(cx + c.r(-2, 2), cy + c.r(-3, 3), c.r(0.7, 1.6), chip, alpha=0.85)
    c.tint_noise(4, 0.04)
    c.quantize(18)
    c.save(os.path.join(OUT, name + '.png'))


def trim():
    c = Canvas(64, 64, seed=51)
    c.fill(0xf2eadb)
    for _ in range(160):
        c.stroke(c.r(0, 64), c.r(0, 64), math.pi / 2 + c.r(-0.06, 0.06), c.r(6, 24), c.pick([1, 1.5, 2]), c.pick([0xe8dfcc, 0xfaf4e8, 0xe2d8c2, 0xf6efe0]), alpha=0.6)
    for _ in range(4):
        c.dab(c.r(0, 64), c.r(0, 64), c.r(0.8, 1.4), 0xb89c76, alpha=0.8)
    c.quantize(10)
    c.save(os.path.join(OUT, 'trim.png'))


def metal():
    c = Canvas(32, 32, seed=61)
    c.fill(0xd4d4d4)
    for _ in range(60):
        c.stroke(c.r(0, 32), c.r(0, 32), c.r(-0.1, 0.1), c.r(4, 14), 1, c.pick([0xc4c4c4, 0xe4e4e4, 0xcacaca, 0xdedede]), alpha=0.7)
    for _ in range(5):
        c.dab(c.r(0, 32), c.r(0, 32), c.r(0.6, 1.2), 0xa8a29a, alpha=0.7)
    c.quantize(8)
    c.save(os.path.join(OUT, 'metal.png'))


def water():
    c = Canvas(128, 128, seed=71)
    c.fill(0x3aa8d8)
    c.tint_noise(3, 0.08)
    for _ in range(90):
        y = c.r(0, 128)
        c.stroke(c.r(0, 128), y, c.r(-0.25, 0.25), c.r(8, 26), c.pick([1, 1.5]), c.pick([0x2a98c8, 0x2a8cbc]), alpha=0.8, wobble=c.r(0.5, 1.5))
    for _ in range(70):
        c.stroke(c.r(0, 128), c.r(0, 128), c.r(-0.25, 0.25), c.r(5, 16), 1, c.pick([0x8ae0f8, 0x6ad0f0]), alpha=0.85, wobble=c.r(0.3, 1.2))
    for _ in range(18):
        x, y = c.r(0, 128), c.r(0, 128)
        c.dab(x, y, 1.0, 0xffffff)
        c.dab(x + 1.5, y + 0.5, 0.6, 0xd8f4ff)
    c.quantize(8)
    c.save(os.path.join(OUT, 'water.png'))


# ------------------------------------------------------------------ the card atlas
FONT = {  # chunky 5-row pixel letters (the game's sign font, 3 wide + 1 gap)
    'A': ['.#.', '#.#', '###', '#.#', '#.#'], 'B': ['##.', '#.#', '##.', '#.#', '##.'], 'D': ['##.', '#.#', '#.#', '#.#', '##.'],
    'E': ['###', '#..', '##.', '#..', '###'], 'I': ['###', '.#.', '.#.', '.#.', '###'], 'N': ['#..#', '##.#', '#.##', '#..#', '#..#'],
    'R': ['##.', '#.#', '##.', '#.#', '#.#'], 'S': ['.##', '#..', '.#.', '..#', '##.'], 'Y': ['#.#', '#.#', '.#.', '.#.', '.#.'],
    'Z': ['###', '..#', '.#.', '#..', '###'], ' ': ['...', '...', '...', '...', '...'],
}
# the rest of the game's 3x5 sign font (src/entities/structureDecals.js GLYPHS), for sign() boards
for _k, _g in {
    'C': ['.##', '#..', '#..', '#..', '.##'], 'F': ['###', '#..', '##.', '#..', '#..'], 'G': ['.##', '#..', '#.#', '#.#', '.##'],
    'H': ['#.#', '#.#', '###', '#.#', '#.#'], 'J': ['..#', '..#', '..#', '#.#', '.#.'], 'K': ['#.#', '#.#', '##.', '#.#', '#.#'],
    'L': ['#..', '#..', '#..', '#..', '###'], 'M': ['#...#', '##.##', '#.#.#', '#...#', '#...#'], 'O': ['.#.', '#.#', '#.#', '#.#', '.#.'],
    'P': ['##.', '#.#', '##.', '#..', '#..'], 'Q': ['.#.', '#.#', '#.#', '##.', '.##'], 'T': ['###', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#.#', '#.#', '#.#', '#.#', '###'], 'V': ['#.#', '#.#', '#.#', '#.#', '.#.'], 'W': ['#...#', '#...#', '#.#.#', '##.##', '#...#'],
    'X': ['#.#', '#.#', '.#.', '#.#', '#.#'],
    '0': ['.#.', '#.#', '#.#', '#.#', '.#.'], '1': ['.#.', '##.', '.#.', '.#.', '###'], '2': ['##.', '..#', '.#.', '#..', '###'],
    '3': ['##.', '..#', '.#.', '..#', '##.'], '4': ['#.#', '#.#', '###', '..#', '..#'], '5': ['###', '#..', '##.', '..#', '##.'],
    '6': ['.##', '#..', '##.', '#.#', '.#.'], '7': ['###', '..#', '.#.', '.#.', '.#.'], '8': ['.#.', '#.#', '.#.', '#.#', '.#.'],
    '9': ['.#.', '#.#', '.##', '..#', '##.'],
    '.': ['.', '.', '.', '.', '#'], ',': ['..', '..', '..', '.#', '#.'], ':': ['.', '#', '.', '#', '.'], '!': ['#', '#', '#', '.', '#'],
    "'": ['#', '#', '.', '.', '.'], '-': ['...', '...', '###', '...', '...'], '+': ['...', '.#.', '###', '.#.', '...'],
    '/': ['..#', '..#', '.#.', '#..', '#..'], '?': ['##.', '..#', '.#.', '...', '.#.'], '&': ['.#.', '#.#', '.#.', '#.#', '.##'],
    '$': ['.##', '##.', '.#.', '.##', '##.'], '#': ['#.#', '###', '#.#', '###', '#.#'],
}.items():
    FONT.setdefault(_k, _g)


class Atlas:
    """cards packed in rows; layout saved as {name: [x, y, w, h]} in pixels (y from the top)"""

    def __init__(self, w, h):
        self.c = Canvas(w, h, seed=99, wrap=False, alpha=True)
        self.layout = {}
        self.x = 0
        self.y = 0
        self.rowh = 0

    def add(self, name, card):
        if self.x + card.w > self.c.w:
            self.x = 0
            self.y += self.rowh + 2
            self.rowh = 0
        assert self.y + card.h <= self.c.h, 'atlas full at ' + name
        self.c.paste(card, self.x, self.y)
        self.layout[name] = [self.x, self.y, card.w, card.h]
        self.x += card.w + 2
        self.rowh = max(self.rowh, card.h)


def card(w, h, seed):
    return Canvas(w, h, seed=seed, wrap=False, alpha=True)


def logend_sq(seed, birchy=False):
    """the end grain of a squared log (24 x 24): bark rim, squarish growth rings, pith, a check"""
    c = card(24, 24, seed)
    rim = 0xd8d0c4 if birchy else 0x6e4426
    c.rect(0, 0, 24, 24, rim)
    c.rect(2, 2, 22, 22, 0xd9aa70)
    cx, cy = 12 + c.r(-1.5, 1.5), 12 + c.r(-1.5, 1.5)
    for i, r in enumerate((9.5, 7, 4.6, 2.4)):
        col = 0xc28d56 if i % 2 == 0 else 0xb27c48
        for k in range(int(r * 9)):  # a rounded square ring: |x|^4 + |y|^4 = r^4
            a = k / (r * 9) * math.pi * 2
            ca, sa = math.cos(a), math.sin(a)
            d = (abs(ca) ** 4 + abs(sa) ** 4) ** -0.25
            c.dab(cx + ca * r * d, cy + sa * r * d, 0.6, col)
    c.rect(2, 2, 12, 5, 0xeac08a, alpha=0.5)
    c.rect(2, 2, 5, 12, 0xeac08a, alpha=0.4)
    c.dab(cx, cy, 1.2, 0x8a5a32)
    a = c.r(0, math.pi * 2)
    c.line(cx, cy, cx + math.cos(a) * 9, cy + math.sin(a) * 9, 0x6a4325, 1)
    c.rect(0, 21, 24, 24, shade(rim, 0.8), alpha=0.6)
    c.quantize(8)
    return c


def sign_reynard(glow=False):
    """REYNARD board on the roof (252 x 64): three dark planks, iron nails, cream letters with a lit
    top edge, a shaded foot, an ink outline and a drop shadow (glow: the letters only, for night)"""
    text = 'REYNARD'
    S = 8  # px per font pixel
    w = 14 * 2 + sum((len(FONT[ch][0]) + 1) * S for ch in text) - S
    h = 5 * S + 24
    c = card(w, h, 7)
    if not glow:
        c.fill(0x4a3020)
        for k, y in enumerate((0, h // 3, 2 * h // 3)):
            col = c.jitter(c.pick([0x4a3020, 0x52341f, 0x45301f]), 0.04)
            c.rect(0, y, w, y + h // 3, col)
            c.rect(0, y, w, y + 1, 0x2e1e14)
            c.rect(0, y + 1, w, y + 2, shade(col, 1.2), alpha=0.7)
        for _ in range(160):
            c.stroke(c.r(0, w), c.r(1, h - 1), c.r(-0.02, 0.02), c.r(8, 40), 1, c.pick([0x553724, 0x5e3e28, 0x42291b, 0x6a4630]), alpha=0.7)
        c.rect(0, 0, w, 3, 0x2e1e14); c.rect(0, h - 3, w, h, 0x2e1e14); c.rect(0, 0, 3, h, 0x2e1e14); c.rect(w - 3, 0, w, h, 0x2e1e14)
        for (x, y) in ((6, 6), (w - 7, 6), (6, h - 7), (w - 7, h - 7), (w // 2, 5), (w // 2, h - 6)):
            c.rect(x - 1.5, y - 1.5, x + 1.5, y + 1.5, 0x2a2a30)
            c.rect(x - 1.5, y - 1.5, x + 0.5, y - 0.5, 0x9a9aa4)
    L = card(w, h, 8)  # letters on their own layer: outline + shadow first
    x = 14
    cells = []
    for ch in text:
        g = FONT[ch]
        for r in range(5):
            for col in range(len(g[0])):
                if g[r][col] == '#':
                    cells.append((x + col * S, 12 + r * S, r, col, g))
        x += (len(g[0]) + 1) * S
    cream, lit, foot = (0xfff2c8, 0xffffff, 0xffd890) if glow else (0xf6e6b4, 0xfffbe6, 0xd8c08a)
    for (x0, y0, r, col, g) in cells:
        L.rect(x0, y0, x0 + S, y0 + S, cream)
        up = r == 0 or g[r - 1][col] != '#'
        dn = r == 4 or g[r + 1][col] != '#'
        lf = col == 0 or g[r][col - 1] != '#'
        if up:
            L.rect(x0, y0, x0 + S, y0 + 2, lit)
        if lf:
            L.rect(x0, y0, x0 + 1, y0 + S, lit, alpha=0.8)
        if dn:
            L.rect(x0, y0 + S - 2, x0 + S, y0 + S, foot)
    if not glow:
        for _ in range(14):  # worn paint
            x0, y0, *_ = cells[c.ri(0, len(cells) - 1)]
            L.dab(x0 + c.r(1, S - 1), y0 + c.r(1, S - 1), c.r(0.6, 1.2), 0xc8b48a)
        sh = card(w, h, 9)
        sh.a[:] = 0.09
        for (x0, y0, *_ ) in cells:
            sh.rect(x0 + 2, y0 + 3, x0 + S + 2, y0 + S + 3, 0x1a100a)
        c.a = c.a * (1 - sh.alpha[..., None] * 0.85) + sh.a * sh.alpha[..., None] * 0.85
        L.outline_alpha(0x23160e, 1.0)
    m = L.alpha[..., None]
    c.a = c.a * (1 - m) + L.a * m
    c.alpha = np.maximum(c.alpha, L.alpha)
    c.quantize(14)
    return c


def sign(text, S=8, seed=7, board=(0x4a3020, 0x52341f, 0x45301f), edge=0x2e1e14, ink=(0xf6e6b4, 0xfffbe6, 0xd8c08a),
         outline=0x23160e, glow=False, nails=True, wear=14, pad=14):
    """a painted sign card in the game's chunky sign font (the REYNARD board, for any text): planks,
    nails, letters with a lit top edge, a shaded foot, an ink outline and a drop shadow.
    S: card px per font pixel (8 = the hut's sign; at 96 texels / unit a font pixel is 1/12 unit, so
    the letters stay crisp next to the low-res world). board=None: letters only (to lay on a model's
    own board). glow=True: lit letters only, for a 'cards_lamp' twin that shines at night."""
    text = text.upper()
    w = pad * 2 + sum((len(FONT[ch][0]) + 1) * S for ch in text) - S
    h = 5 * S + 24
    c = card(w, h, seed)
    if board and not glow:
        c.fill(board[0])
        for k, y in enumerate((0, h // 3, 2 * h // 3)):
            col = c.jitter(c.pick(list(board)), 0.04)
            c.rect(0, y, w, y + h // 3, col)
            c.rect(0, y, w, y + 1, edge)
            c.rect(0, y + 1, w, y + 2, shade(col, 1.2), alpha=0.7)
        for _ in range(w * 2 // 3):
            c.stroke(c.r(0, w), c.r(1, h - 1), c.r(-0.02, 0.02), c.r(8, 40), 1, c.jitter(c.pick(list(board)), 0.08), alpha=0.7)
        c.rect(0, 0, w, 3, edge); c.rect(0, h - 3, w, h, edge); c.rect(0, 0, 3, h, edge); c.rect(w - 3, 0, w, h, edge)
        if nails:
            for (x, y) in ((6, 6), (w - 7, 6), (6, h - 7), (w - 7, h - 7)):
                c.rect(x - 1.5, y - 1.5, x + 1.5, y + 1.5, 0x2a2a30)
                c.rect(x - 1.5, y - 1.5, x + 0.5, y - 0.5, 0x9a9aa4)
    L = card(w, h, seed + 1)
    x = pad
    cells = []
    for ch in text:
        g = FONT[ch]
        for r in range(5):
            for col in range(len(g[0])):
                if g[r][col] == '#':
                    cells.append((x + col * S, 12 + r * S, r, col, g))
        x += (len(g[0]) + 1) * S
    cream, lit, foot = (0xfff2c8, 0xffffff, 0xffd890) if glow else ink
    for (x0, y0, r, col, g) in cells:
        L.rect(x0, y0, x0 + S, y0 + S, cream)
        if r == 0 or g[r - 1][col] != '#':
            L.rect(x0, y0, x0 + S, y0 + 2, lit)
        if col == 0 or g[r][col - 1] != '#':
            L.rect(x0, y0, x0 + 1, y0 + S, lit, alpha=0.8)
        if r == 4 or g[r + 1][col] != '#':
            L.rect(x0, y0 + S - 2, x0 + S, y0 + S, foot)
    if not glow:
        for _ in range(wear if cells else 0):  # worn paint
            x0, y0, *_ = cells[c.ri(0, len(cells) - 1)]
            L.dab(x0 + c.r(1, S - 1), y0 + c.r(1, S - 1), c.r(0.6, 1.2), shade(ink[0], 0.82))
        if board:
            sh = card(w, h, seed + 2)
            sh.a[:] = 0.09
            for (x0, y0, *_ ) in cells:
                sh.rect(x0 + 2, y0 + 3, x0 + S + 2, y0 + S + 3, 0x1a100a)
            c.a = c.a * (1 - sh.alpha[..., None] * 0.85) + sh.a * sh.alpha[..., None] * 0.85
        L.outline_alpha(outline, 1.0)
    m = L.alpha[..., None]
    c.a = c.a * (1 - m) + L.a * m
    c.alpha = np.maximum(c.alpha, L.alpha)
    c.quantize(14)
    return c


def room(kind, seed):
    """a painted room seen through a window (48 x 86 px = 0.5 x 0.9 units)"""
    w, h = 48, 86
    c = card(w, h, seed)
    if kind == 'living':
        c.fill(0xe6c88a)
        for y in range(0, 52, 6):
            for x in range(2 + (y // 6) % 2 * 4, w, 8):
                c.dab(x, y + 3, 1.0, 0xc8584a)
        c.rect(0, 52, w, 55, 0x6e4a2c)  # dado rail
        c.rect(0, 55, w, h, 0x9a6a40)
        for x in range(0, w, 6):
            c.rect(x, 55, x + 1, h, 0x84582f)
        # shelf + books, painting, lamp, armchair
        c.rect(2, 26, 24, 28, 0x6e4628)
        for i, (bc, bh) in enumerate([(0xb03a32, 9), (0x3a5a9a, 7), (0x4a7a3a, 9), (0xd0a030, 6), (0x8a4a8a, 8)]):
            c.rect(3 + i * 4, 26 - bh, 6 + i * 4, 26, bc)
            c.rect(3 + i * 4, 26 - bh, 4 + i * 4, 26, shade(bc, 1.25))
        c.rect(28, 8, 44, 22, 0xd0a840); c.rect(30, 10, 42, 20, 0x4a86b0); c.rect(30, 15, 42, 17, 0xf09a68); c.dab(35, 15, 1.5, 0xffd070)
        c.rect(30, 46, 33, 62, 0x5e3a20)  # lamp stand
        c.poly([(24, 34), (40, 34), (36, 46), (28, 46)], 0xffe0a0)  # shade
        c.poly([(26, 35), (38, 35), (35, 44), (29, 44)], 0xfff4d0)
        c.poly([(2, 60), (22, 60), (22, 80), (2, 80)], 0xb8423a)  # armchair
        c.rect(2, 52, 22, 62, 0xa83a34); c.rect(2, 70, 22, 74, 0x8a2a26)
        c.rect(24, 64, 40, 66, 0x7a4c2a)
    elif kind == 'kitchen':
        c.fill(0xeae6da)
        for y in range(0, 56, 6):
            for x in range(0, w, 6):
                c.rect(x, y, x + 1, y + 6, 0xbcd4dc); c.rect(x, y, x + 6, y + 1, 0xbcd4dc)
        c.rect(0, 50, w, 54, 0x8a5a32)  # counter top
        c.rect(0, 54, w, h, 0x5f8f74)
        for x in range(0, w, 8):
            c.rect(x, 54, x + 1, h, 0x46705a)
        c.rect(6, 44, 14, 50, 0xc4793e); c.rect(8, 42, 12, 44, 0x9a5a2c); c.rect(14, 45, 16, 47, 0xc4793e)  # kettle
        c.rect(22, 48, 34, 50, 0xe8e4dc); c.rect(24, 45, 32, 48, 0x6a90a8)  # fish on a plate
        c.rect(2, 24, 46, 26, 0x6e4628)
        for i, jc in enumerate([0xd09030, 0x6ab060, 0xb03040, 0xe8d8b0, 0x5a7ab8, 0x8a5a9a]):
            c.rect(3 + i * 7, 17, 8 + i * 7, 24, jc); c.rect(3 + i * 7, 16, 8 + i * 7, 17, 0xe8e4d8)
        c.rect(23, 0, 25, 8, 0x2b2a2d)
        c.poly([(16, 8), (32, 8), (36, 14), (12, 14)], 0x3d7a55)
        c.rect(18, 14, 30, 16, 0xfff4d0)
    elif kind == 'hall':
        c.fill(0xe2c78a)
        c.rect(0, 40, w, h, 0x936638)
        c.rect(6, 12, 42, 14, 0x6e4628)
        c.rect(20, 18, 30, 26, 0x24222a); c.rect(20, 24, 30, 26, 0xb8423a); c.rect(16, 26, 34, 28, 0x24222a)
        c.dab(36, 6, 3, 0xffe8b8)
    elif kind == 'lab':
        c.fill(0x52907e)
        for x in range(0, w, 6):
            c.rect(x, 0, x + 1, h, 0x3a6a5e)
        c.rect(0, 26, w, 28, 0x6e4628)
        for i, fc in enumerate([0x7cff9a, 0xb07cff, 0x7ce8ff, 0xffd060]):
            c.dab(8 + i * 10, 21, 3.5, fc); c.rect(7 + i * 10, 13, 10 + i * 10, 18, shade(fc, 0.8))
        c.rect(2, 44, 46, 70, 0x40d0a0); c.rect(2, 44, 46, 46, 0xa0ffd0); c.rect(0, 70, w, 74, 0x2b2a2d)
        c.dab(18, 56, 2.5, 0xff9a40); c.dab(30, 50, 1.2, 0xffffff)
    # warm light falloff from the lamp (painted, stepped)
    c.tint_noise(3, 0.05)
    c.quantize(16)
    return c


def curtains(cols, seed):
    """tied-back curtains framing a window (cut-out, 48 x 86)"""
    c = card(48, 86, seed)
    for side in (0, 1):
        for y in range(0, 86):
            t = y / 85
            wdt = 13 - 9 * math.exp(-((t - 0.5) ** 2) / 0.02)
            x0 = 0 if side == 0 else 48 - wdt
            col = cols[0] if (y // 3) % 2 else cols[1]
            c.rect(x0, y, x0 + wdt, y + 1, col)
        for k in range(3):
            xx = 3 + k * 3 if side == 0 else 44 - k * 3
            c.stroke(xx, 0, math.pi / 2, 86, 1, shade(cols[0], 0.8), alpha=0.6, taper=0)
    c.rect(0, 0, 48, 3, 0x5e3a20)
    c.dab(6, 43, 2, 0xe8bc48); c.dab(42, 43, 2, 0xe8bc48)
    c.quantize(8)
    return c


def flowers(seed):
    """flower box planting, bold enough to read at the game's pixel size: big leaf clumps, fat
    blooms (cut-out, 48 x 22; mapped ~64 texels per unit)"""
    c = card(48, 22, seed)
    for _ in range(26):  # leaf clumps, dark under light
        x, y = c.r(3, 45), c.r(9, 19)
        c.dab(x, y + 0.8, c.r(2.4, 3.4), 0x2f6a2a, squash=0.7)
    for _ in range(26):
        x, y = c.r(3, 45), c.r(8, 18)
        c.dab(x, y, c.r(1.8, 2.8), c.pick([0x4f8b3c, 0x5c9a44, 0x6aa84a]), squash=0.7, angle=c.r(0, 3.14))
    for _ in range(5):  # trailing ivy over the lip
        x = c.r(4, 44)
        for k in range(c.ri(2, 4)):
            c.dab(x + c.r(-1, 1), 18 + k * 1.5, 1.4, c.pick([0x3f7a31, 0x4f8b3c]))
    xs = [5 + i * 6.4 + c.r(-1, 1) for i in range(7)]
    cols = [0xe0453a, 0xf6f1e6, 0xf06d9c, 0xf3c335, 0xe0453a, 0xf6f1e6, 0xf06d9c]
    c.rng.shuffle(cols)
    for x, col in zip(xs, cols):
        y = c.r(4.5, 9)
        for a in range(5):  # five fat petals, darker underneath
            px, py = x + math.cos(a * 1.257 - 0.3) * 1.9, y + math.sin(a * 1.257 - 0.3) * 1.9
            c.dab(px, py + 0.5, 1.6, shade(col, 0.72))
            c.dab(px, py, 1.5, col)
        c.dab(x - 0.6, y - 0.7, 0.9, shade(col, 1.15) if col != 0xf6f1e6 else 0xffffff)
        c.dab(x, y, 1.1, 0xf3c335 if col != 0xf3c335 else 0xc8701c)
    c.outline_alpha(0x23401e, 0.7)
    c.quantize(14)
    return c


def daisy_logo():
    """Daisy Beer's daisy, painted on the bar's counter front (cut-out 52 x 52)"""
    c = card(52, 52, 7)
    m = 26
    for a in range(12):
        ang = a * math.pi / 6 + 0.12
        for t in (7, 11, 15, 18):
            c.dab(m + math.cos(ang) * t + 0.8, m + math.sin(ang) * t + 1.2, 4.6 - t * 0.12, 0xb8b0a0)
    for a in range(12):
        ang = a * math.pi / 6 + 0.12
        for t in (7, 11, 15, 18):
            c.dab(m + math.cos(ang) * t, m + math.sin(ang) * t, 4.2 - t * 0.12, 0xfaf6ea)
        c.line(m + math.cos(ang) * 8, m + math.sin(ang) * 8, m + math.cos(ang) * 16, m + math.sin(ang) * 16, 0xe2dccc, 1)
    c.dab(m + 1.2, m + 1.6, 8.4, 0xc8901c)
    c.dab(m, m, 7.6, 0xf3c335)
    for _ in range(18):
        c.dab(m + c.r(-5, 5), m + c.r(-5, 5), 0.8, c.pick([0xd8a020, 0xfbe08a]))
    c.dab(m - 2.4, m - 2.6, 2.8, 0xfbe08a)
    c.outline_alpha(0x2a3050, 1.0)
    c.quantize(10)
    return c


def flag():
    c = card(48, 24, 5)
    c.fill(0xf6f4f0)
    c.rect(0, 0, 12, 24, 0xd52b1e); c.rect(36, 0, 48, 24, 0xd52b1e)
    leaf = ['....#....', '..#.#.#..', '.#######.', '..#####..', '#########', '.#######.', '...###...', '....#....', '....#....']
    for r, row in enumerate(leaf):
        for k, ch in enumerate(row):
            if ch == '#':
                c.rect(15 + k * 2, 3 + r * 2, 17 + k * 2, 5 + r * 2, 0xd52b1e)
    for _ in range(30):
        c.stroke(c.r(0, 48), c.r(0, 24), c.r(-0.2, 0.2), c.r(3, 10), 1, (0, 0, 0), alpha=0.06)
    for x in range(0, 48, 12):  # folds
        c.rect(x + 8, 0, x + 10, 24, (0.85, 0.85, 0.85), alpha=0.25)
    c.quantize(8)
    return c


def puff(r, seed, cols=(0xf4f2ee, 0xdcd8d2, 0xbcb8b4)):
    """a soft puff (smoke / steam), stepped shading, light from the top-left"""
    s = int(r * 2 + 4)
    c = card(s, s, seed)
    m = s / 2
    blobs = [(m + c.r(-r * 0.35, r * 0.35), m + c.r(-r * 0.3, r * 0.3), r * c.r(0.5, 0.72)) for _ in range(5)]
    for (x, y, rr) in blobs:
        c.dab(x + 1, y + 1.2, rr, cols[2])
    for (x, y, rr) in blobs:
        c.dab(x, y, rr * 0.92, cols[1])
    for (x, y, rr) in blobs:
        c.dab(x - rr * 0.25, y - rr * 0.28, rr * 0.6, cols[0])
    c.quantize(4)
    return c


def bottles(seed):
    """a shelf of bottles and glasses for the bar's back wall (cut-out, 96 x 22)"""
    c = card(96, 22, seed)
    GL = [0x3a7a3a, 0x8a5a1a, 0xc8d8d0, 0x6a2a4a, 0x2a6a8a, 0xa8681a, 0x3a7a3a]
    x = 2
    while x < 92:
        k = c.r()
        if k < 0.65:
            col = c.pick(GL)
            hgt = c.ri(12, 18)
            c.rect(x, 22 - hgt + 5, x + 4, 22, col)
            c.rect(x + 1, 22 - hgt, x + 3, 22 - hgt + 5, col)
            c.rect(x + 1, 22 - hgt - 1, x + 3, 22 - hgt, c.pick([0xe8c040, 0x2a2a2a, 0xd8d0c0]))
            c.rect(x, 22 - hgt + 8, x + 4, 22 - hgt + 11, c.pick([0xf6d030, 0xf0e6cc, 0xf6f2ea]))
            c.rect(x, 22 - hgt + 5, x + 1, 22, shade(col, 1.5), alpha=0.7)
            x += 5 + c.ri(0, 2)
        else:
            c.rect(x, 14, x + 4, 22, 0xc8e4ea); c.rect(x, 14, x + 4, 15, 0xf0fbff); c.rect(x + 1, 16, x + 2, 21, 0xffffff)
            x += 5
    c.outline_alpha(0x22201e, 0.45)
    c.quantize(18)
    return c


def heart_window():
    """the back shutters' heart cut-out, lit (glow card 24 x 20)"""
    c = card(24, 20, 3)
    pts = [(12, 17), (3, 9), (3, 5), (6, 2), (9, 2), (12, 5), (15, 2), (18, 2), (21, 5), (21, 9)]
    c.poly(pts, 0xffc870)
    c.dab(9, 6, 2, 0xffe0a0)
    c.quantize(4)
    return c


def round_window():
    """an attic oculus: warm light behind four little panes (glow card 24 x 24)"""
    c = card(24, 24, 4)
    c.dab(12, 12, 11.5, 0xffcf80)
    c.dab(9, 9, 5, 0xffe2a8)
    c.rect(11, 0, 13, 24, 0x6e4426); c.rect(0, 11, 24, 13, 0x6e4426)
    c.quantize(5)
    return c


def lantern_glow():
    c = card(12, 16, 8)
    c.rect(2, 3, 10, 14, 0xffc060); c.rect(3, 4, 9, 11, 0xffd890); c.rect(4, 5, 7, 9, 0xfff0c0)
    c.quantize(4)
    return c


def quilt():
    """the patchwork quilt on the bed (84 x 160, ~96 texels / unit), stitched squares, a border"""
    c = card(84, 160, 71)
    PAT = [0xd8584a, 0xf2e2c4, 0x5a8ac8, 0xf3c335, 0x6aa858, 0xf09ab0]
    c.fill(0x8e2a26)
    for j in range(13):
        for i in range(7):
            col = c.jitter(c.pick(PAT), 0.04)
            x, y = 4 + i * 11, 4 + j * 11.7
            c.rect(x, y, x + 10, y + 10.7, col)
            k = c.ri(0, 3)
            if k == 0:
                for d in range(2):
                    c.dab(x + 3 + d * 4, y + 3 + d * 4, 1.0, shade(col, 0.7))
            elif k == 1:
                c.rect(x, y + 4, x + 10, y + 6, shade(col, 0.78))
            elif k == 2:
                c.poly([(x + 5, y + 1), (x + 9, y + 5), (x + 5, y + 9), (x + 1, y + 5)], shade(col, 1.15))
            c.rect(x, y, x + 10, y + 1, shade(col, 1.2), alpha=0.6)
    for x in range(0, 84, 3):  # running stitches on the border
        c.rect(x, 1, x + 2, 2, 0xf2e2c4)
        c.rect(x, 157, x + 2, 158, 0xf2e2c4)
    c.quantize(16)
    return c


def rug():
    """a braided rag rug (176 x 88): rounded-rectangle rings of braid, cut out"""
    c = card(176, 88, 73)
    RINGS = [0x3a5a9a, 0xd84a3a, 0xf2e2c4, 0x6aa858, 0xf3c335, 0xd84a3a, 0x3a5a9a, 0xf2e2c4, 0x8a5a9a, 0xd8584a]
    for i, col in enumerate(RINGS):
        inset = i * 4.2
        rx, ry = 88 - inset, 44 - inset
        if ry < 3:
            break
        for k in range(int((rx + ry) * 3)):
            a = k / ((rx + ry) * 3) * math.pi * 2
            ca, sa = math.cos(a), math.sin(a)
            d = (abs(ca) ** 4 + abs(sa) ** 4) ** -0.25
            x, y = 88 + ca * (rx - 2) * d, 44 + sa * (ry - 2) * d
            c.dab(x, y, 2.4, shade(col, 0.8))
            c.dab(x - 0.5, y - 0.6, 1.6, col if k % 2 else shade(col, 1.14))
    c.outline_alpha(0x2a2030, 0.8)
    c.quantize(16)
    return c


def books(seed):
    """a shelf row of books and a jar or two (96 x 26, cut-out)"""
    c = card(96, 26, seed)
    BK = [0xb03a32, 0x3a5a9a, 0x4a7a3a, 0xd0a030, 0x8a4a8a, 0x2a6a6a, 0xc8703e, 0xe8dcc0]
    x = 1
    while x < 92:
        if c.r() < 0.12 and x < 84:
            col = c.pick([0xc8e4ea, 0xd8c090])
            c.rect(x, 12, x + 9, 26, col); c.rect(x + 1, 10, x + 8, 12, 0xb07a3a); c.rect(x + 2, 15, x + 4, 24, 0xffffff, alpha=0.6)
            c.rect(x + 2, 18, x + 7, 24, c.pick([0xd84a3a, 0xf3c335, 0x6aa858]))
            x += 10
            continue
        w = c.ri(4, 7)
        hgt = c.ri(15, 24)
        col = c.jitter(c.pick(BK), 0.05)
        lean = c.r() < 0.1
        c.rect(x, 26 - hgt, x + w, 26, col)
        c.rect(x, 26 - hgt, x + 1, 26, shade(col, 1.3), alpha=0.8)
        c.rect(x, 26 - hgt + 3, x + w, 26 - hgt + 5, c.pick([0xf3c335, 0xf2e2c4, shade(col, 0.6)]))
        if c.r() < 0.5:
            c.rect(x, 26 - 6, x + w, 26 - 5, 0xf3c335)
        x += w + (1 if lean else 0)
    c.outline_alpha(0x1e1a18, 0.6)
    c.quantize(16)
    return c


def clock_face():
    """the cuckoo clock's dial (28 x 28): an octagonal cream face, ticks, hands"""
    c = card(28, 28, 75)
    o = [(9, 1), (19, 1), (27, 9), (27, 19), (19, 27), (9, 27), (1, 19), (1, 9)]
    c.poly(o, 0xc89a40)
    c.poly([(x * 0.84 + 2.2, y * 0.84 + 2.2) for (x, y) in o], 0xf6ecd4)
    for k in range(12):
        a = k * math.pi / 6
        r = 9.5
        c.rect(14 + math.cos(a) * r - 0.5, 14 + math.sin(a) * r - 0.5, 14 + math.cos(a) * r + 1, 14 + math.sin(a) * r + 1, 0x2a2420)
    c.line(14, 14, 14, 6.5, 0x2a2420, 1.5)
    c.line(14, 14, 19, 16, 0x2a2420, 1.5)
    c.dab(14, 14, 1.2, 0xb03a32)
    c.quantize(8)
    return c


def rosemal():
    """rosemaling for the dresser drawers (44 x 14, cut-out): a red rose, white scrolls, yellow dots"""
    c = card(44, 14, 77)
    c.dab(22, 7, 4.2, 0xd84a3a)
    c.dab(21, 6, 2.4, 0xf06a5a)
    c.dab(22.5, 7.5, 1.2, 0xf3c335)
    for sgn in (-1, 1):
        for k in range(12):
            t = k / 11
            x = 22 + sgn * (6 + t * 14)
            y = 7 + math.sin(t * math.pi * 1.6) * 3.4
            c.dab(x, y, 1.1 - t * 0.4, 0xf6f2e4)
        c.dab(22 + sgn * 12, 3, 1.0, 0xf3c335)
        c.dab(22 + sgn * 17, 11, 1.0, 0xf3c335)
        c.dab(22 + sgn * 9, 11.5, 1.6, 0x6aa858, squash=0.5)
    c.quantize(8)
    return c


def fire():
    """firelight in a stove window (24 x 16, glow): logs, flames, embers"""
    c = card(24, 16, 79)
    c.fill(0x3a1a10)
    c.rect(2, 12, 22, 15, 0x6a2a14)
    for (x, h) in ((5, 8), (9, 11), (13, 9), (17, 12), (20, 7)):
        c.poly([(x - 3, 13), (x + 3, 13), (x, 13 - h)], 0xff8a2a)
        c.poly([(x - 1.5, 13), (x + 1.5, 13), (x, 13 - h * 0.6)], 0xffd060)
    for _ in range(6):
        c.dab(c.r(3, 21), c.r(12, 14), 0.7, 0xfff0a0)
    c.quantize(6)
    return c


def fern(seed):
    """a potted fern's fronds (60 x 44, cut-out): fat arching fronds of leaflets, dark under light"""
    c = card(60, 44, seed)
    fr = []
    for k in range(9):
        a = -math.pi / 2 + (k - 4) * 0.33 + c.r(-0.06, 0.06)
        fr.append((a, c.r(30, 38), (k - 4) * 0.07, c.pick([0x4f8b3c, 0x5c9a44, 0x3f7a31, 0x6aa84a])))
    fr.sort(key=lambda f: -abs(f[0] + math.pi / 2))  # outer fronds first, the upright ones on top
    for (a, L, bend, col) in fr:
        for i in range(18):
            t = i / 17
            ang = a + bend * t * 5
            x = 30 + math.cos(ang) * L * t
            y = 43 + math.sin(ang) * L * t + (t * t) * 7
            sz = 4.6 * (1 - t * 0.7)
            for sg in (-1, 1):
                lx = x - sg * math.sin(ang) * sz * 0.7
                ly = y + sg * math.cos(ang) * sz * 0.7
                c.dab(lx, ly + 0.7, sz * 0.62, shade(col, 0.7), squash=0.55, angle=ang + sg * 0.9)
                c.dab(lx, ly, sz * 0.58, col if sg < 0 else shade(col, 1.14), squash=0.55, angle=ang + sg * 0.9)
            c.dab(x, y, 0.7, shade(col, 0.62))
    c.outline_alpha(0x1e3a1a, 0.9)
    c.quantize(10)
    return c


def tools():
    """the workbench's tool wall (72 x 30, cut-out): saw, hammer, wrench, chisels, a coil of rope"""
    c = card(72, 30, 81)
    c.poly([(3, 4), (24, 4), (24, 10), (6, 18)], 0xc4ccd4)  # saw blade
    for x in range(7, 24, 2):
        c.rect(x, 10, x + 1, 11, 0x8a929a)
    c.rect(22, 2, 29, 12, 0xb07a3a); c.rect(24, 5, 27, 9, 0x6e4628)
    c.rect(33, 4, 35, 26, 0xc0905a); c.rect(29, 2, 39, 7, 0x5a5a62); c.rect(29, 2, 31, 7, 0x8a8a92)  # hammer
    c.rect(44, 3, 46, 24, 0x9aa2aa); c.dab(45, 4, 3, 0x9aa2aa); c.dab(45, 4, 1.3, (0, 0, 0)); c.clear(44, 0, 47, 4)  # wrench
    for i, col in enumerate((0xd84a3a, 0x3a5a9a, 0xf3c335)):  # chisels
        x = 51 + i * 4
        c.rect(x, 4, x + 2, 13, col); c.rect(x, 13, x + 2, 22, 0xc4ccd4)
    for r in (6, 4.5, 3):  # rope
        for k in range(30):
            a = k / 30 * math.pi * 2
            c.dab(66 + math.cos(a) * r, 15 + math.sin(a) * r, 0.9, 0xd8b878 if k % 3 else 0xa88a4a)
    c.outline_alpha(0x1e1a18, 0.7)
    c.quantize(14)
    return c


def build_atlas():
    A = Atlas(512, 512)
    A.add('sign_reynard', sign_reynard())
    A.add('sign_reynard_glow', sign_reynard(glow=True))
    A.add('room_living', room('living', 51))
    A.add('room_kitchen', room('kitchen', 52))
    A.add('room_hall', room('hall', 53))
    A.add('room_lab', room('lab', 54))
    A.add('curtain_red', curtains((0xc8423a, 0xf2e4d2), 61))
    A.add('curtain_green', curtains((0x4a8a5a, 0xeef0e2), 62))
    A.add('quilt', quilt())
    A.add('rug', rug())
    A.add('logend_sq_a', logend_sq(1))
    A.add('logend_sq_b', logend_sq(2))
    A.add('logend_birch', logend_sq(3, birchy=True))
    A.add('round_window', round_window())
    A.add('heart_window', heart_window())
    A.add('clock_face', clock_face())
    A.add('fire', fire())
    A.add('daisy_logo', daisy_logo())
    A.add('flowers_a', flowers(31))
    A.add('flowers_b', flowers(32))
    A.add('flag', flag())
    A.add('puff_s', puff(6, 3))
    A.add('puff_m', puff(9, 4))
    A.add('puff_l', puff(12, 5))
    A.add('steam_m', puff(9, 6, (0xffffff, 0xeef6fc, 0xd4e4ee)))
    A.add('bottles_a', bottles(41))
    A.add('bottles_b', bottles(42))
    A.add('books_a', books(43))
    A.add('books_b', books(44))
    A.add('fern_a', fern(45))
    A.add('tools', tools())
    A.add('rosemal', rosemal())
    A.c.save(os.path.join(OUT, 'cards.png'))
    with open(os.path.join(OUT, 'cards.json'), 'w') as f:
        json.dump({'size': [A.c.w, A.c.h], 'cards': A.layout}, f, separators=(',', ':'))
    print('atlas used to y =', max(v[1] + v[3] for v in A.layout.values()))


# ------------------------------------------------------------------ per-helper card sheets
SHEET_DIR = os.path.join(HERE, 'sheets')


def build_sheets(only=None):
    """tools/blender/sheets/<tag>.py -> tex/cards_<tag>.png + .json (see sheets/_example.py, STYLE.md).
    Each module has SIZE = (w, h) and cards(T) yielding (name, canvas) with T = this module (card(),
    sign(), Canvas, FONT, flowers()...). Packed in the order yielded: append new cards at the end."""
    import importlib.util
    if not os.path.isdir(SHEET_DIR):
        return
    me = sys.modules[__name__]
    for fn in sorted(os.listdir(SHEET_DIR)):
        if not fn.endswith('.py') or fn.startswith('_'):
            continue
        tag = fn[:-3]
        if only and tag != only:
            continue
        spec = importlib.util.spec_from_file_location('sheet_' + tag, os.path.join(SHEET_DIR, fn))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        A = Atlas(*getattr(mod, 'SIZE', (256, 256)))
        for name, cv in mod.cards(me):
            assert name not in A.layout, 'card %s twice on sheet %s' % (name, tag)
            A.add(name, cv)
        nm = 'cards_' + tag
        A.c.save(os.path.join(OUT, nm + '.png'))
        with open(os.path.join(OUT, nm + '.json'), 'w') as f:
            json.dump({'size': [A.c.w, A.c.h], 'cards': A.layout}, f, separators=(',', ':'))
        print('sheet %s: %d cards, used to y = %d of %d' % (nm, len(A.layout), max([v[1] + v[3] for v in A.layout.values()] or [0]), A.c.h))


if __name__ == '__main__' and '--sheet' in sys.argv:
    # one helper's sheet only (nothing else is rewritten): textures.py --sheet <tag>
    build_sheets(sys.argv[sys.argv.index('--sheet') + 1])
    sys.exit(0)

if __name__ == '__main__':
    for fn in os.listdir(OUT):  # rebuilt from scratch: no stale textures ship in the bundle
        if fn.endswith('.png') or (fn.startswith('cards_') and fn.endswith('.json')):
            os.remove(os.path.join(OUT, fn))
    hewn('logs', 0xc88e56, 11)
    birch()
    for i, (k, ramp) in enumerate(ROOF_RAMPS.items()):
        nm = 'shingles' if k == 'red' else 'shingles_' + k
        (thatch if k == 'thatch' else slabs)(nm, ramp, 23 + i)
    rock()
    brick()
    for i, (k, col) in enumerate(PLASTERS.items()):
        plaster('plaster_' + k, col, 31 + i)
    flags()
    checker()
    straw()
    moss()
    plaid()
    boards('wood', [0xc0905a, 0xb48452, 0xb88a58, 0xc69a62], 0x5a3a20, 0x8a5a32, 81)
    boards('boards', [0xece4d4, 0xe4dccc, 0xf2ebdc, 0xe8e0d0], 0x8a8070, 0x9a7a5a, 82, light=True)
    trim()
    metal()
    water()
    build_atlas()
    build_sheets()
    tot = 0
    for fn in sorted(os.listdir(OUT)):
        tot += os.path.getsize(os.path.join(OUT, fn))
        print(fn, os.path.getsize(os.path.join(OUT, fn)))
    print('total', tot)
