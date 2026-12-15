"""Stress-ball bucket (restaurant facility `stressbin`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: facilityModels.js stressbin. An octagonal teal pail (rim y 0.65) with two darker
bands, a chrome rim and a handle tipped back, the calm-bear sticker on its front, heaped with chunky
squishy stress balls in candy colours (some with little faces), two escaped onto the grass.
The top ball is anim0 (squish, pivot (0.025, 0.75, 0.025)); the glint is anim1 (see tipjar.py)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'stressbin', 15
for k, c in (('teal', 0x3aa0a0), ('teal_d', 0x2a8080), ('b_pink', 0xff7ab0), ('b_yel', 0xffd84a), ('b_cyan', 0x5ad8e8),
             ('b_lime', 0x9ae05a), ('b_orange', 0xff9a3a), ('b_violet', 0xb48aff)):
    pt.MATS.setdefault('deco_' + k, ('trim', 'lit', c))
M = pt.Model(ID, seed=47)
B = M.obj('body')
TOP = M.obj('anim0', pivot=(0.025, 0.75, 0.025))
rnd = M.rng
VF = 0.05
fw = lambda x, y, z: ((x + 0.5) * VF, (y + 0.5) * VF, (z + 0.5) * VF)
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)
COLS = ['deco_b_pink', 'deco_b_yel', 'deco_b_cyan', 'deco_b_lime', 'deco_b_orange', 'deco_b_violet']


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def ball(G, c, mat, s=0.2, face=False, turn=0.0):
    """a chunky squishy cube-ball; `face`: two dot eyes and a pink mouth on its front"""
    G.blk(c, (s, s * 0.92, s), mat, bev=s * 0.28, rot=(rnd.uniform(-8, 8), turn, rnd.uniform(-8, 8)), tint=G.tint(0.04), wonk=0.004)
    if face:
        a = math.radians(turn)
        fx, fz = math.sin(a), math.cos(a)
        for e in (-1, 1):
            G.box((c[0] + fx * s / 2 + fz * e * s * 0.2, c[1] + s * 0.08, c[2] + fz * s / 2 - fx * e * s * 0.2), (0.025, 0.03, 0.012), 'soot',
                  rot=(0, turn, 0))
        G.box((c[0] + fx * s / 2, c[1] - s * 0.14, c[2] + fz * s / 2), (0.04, 0.02, 0.012), 'velvet', rot=(0, turn, 0), tint=(1.4, 0.9, 1.0))


# ------------------------------------------------------------------ the pail: octagon, bands, rim, handle
B.lathe((0, 0, 0), [(0.25 * K, 0.0), (0.29 * K, 0.6)], 'deco_teal', wonk=0.003, tint=(1, 1, 1), **OCT)
for y in (0.17, 0.47):
    B.lathe((0, 0, 0), [(0.26 * K + (y / 0.6) * 0.04 * K, y - 0.03), (0.28 * K + (y / 0.6) * 0.04 * K, y - 0.03),
                        (0.28 * K + (y / 0.6) * 0.04 * K, y + 0.03), (0.26 * K + (y / 0.6) * 0.04 * K, y + 0.03)], 'deco_teal_d', **OCT)
B.lathe((0, 0, 0), [(0.29 * K, 0.58), (0.31 * K, 0.6), (0.31 * K, 0.65), (0.26 * K, 0.65), (0.26 * K, 0.6)], 'chrome', tint=(0.9, 0.92, 0.95), **OCT)
B.lathe((0, 0, 0), [(0.26 * K, 0.6), (0.0, 0.6)], 'deco_teal_d', tint=(0.6, 0.6, 0.6), **OCT)
for x in (-0.31, 0.31):  # handle lugs and the bail, tipped back over the rim
    B.box((x, 0.58, 0), (0.03, 0.06, 0.06), 'iron')
pts = []
for i in range(7):
    a = math.pi * i / 6
    pts.append((-math.cos(a) * 0.31, 0.58 + math.sin(a) * 0.27, -math.sin(a) * 0.23))
for a, b in zip(pts, pts[1:]):
    B.beam(a, b, 0.025, 0.025, 'iron', bev=0.0, tint=(1.4, 1.4, 1.45))
w, h = pt.card_size('deco_calm_bear', 96)
B.card((0.0, 0.33, 0.276 * 1.0 + 0.006), (w, h), 'deco_calm_bear', normal=(0, -0.067, 1))
# ------------------------------------------------------------------ the heap of balls
for i, (x, y, z, face, t) in enumerate(((-0.13, 0.7, -0.08, False, 10), (0.12, 0.7, -0.14, False, -20), (-0.08, 0.7, 0.14, True, 5),
                                        (0.15, 0.68, 0.08, True, -15), (0.0, 0.76, -0.05, False, 30), (-0.2, 0.66, 0.05, False, 0),
                                        (0.21, 0.66, -0.04, False, 45))):
    ball(B, (x, y, z), COLS[(i * 5) % 6], 0.17, face, t)
ball(TOP, (0.025, 0.875, 0.025), 'deco_b_violet', 0.18, True, 0)
ball(B, (0.33, 0.1, 0.33), 'deco_b_lime', 0.17, True, 20)
ball(B, (-0.33, 0.09, 0.28), 'deco_b_cyan', 0.16, False, -30)
S = M.obj('anim1', pivot=fw(-3, 18, 3), cast=False)
w, h = pt.card_size('deco_sparkle', 96)
for a in (0.0, math.pi / 2):
    S.card(fw(-3, 18, 3), (w, h), 'deco_sparkle', mat='cards_lamp', normal=(math.sin(a), 0, math.cos(a)), double=True)
for (x, z, c) in ((-0.42, -0.38, 'deco_tuft_a'), (0.42, -0.36, 'deco_tuft_b'), (0.05, 0.44, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
