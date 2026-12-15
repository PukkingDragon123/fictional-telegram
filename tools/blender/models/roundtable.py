"""Round table (restaurant `roundtable`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: restaurantModels.js roundtable. An octagonal café table in a red-white check cloth
(top y 0.8: decal mats + menu tent), an iron pedestal, two chairs with blue cushions (seat 0.6 at
x -0.35 / 0.25), a vase of flowers, plates, and a candle jar whose flame is part0 (flicker)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'roundtable', 15
M = pt.Model(ID, seed=23)
B = M.obj('body')
F = M.obj('part0', pivot=(0.0, 0.9, -0.2), cast=False)  # the candle flame (voxel part 0: flicker)
rnd = M.rng
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)  # flat-side distance -> corner radius


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def chair(G, cx, cz, side, cushion='fabric_blue'):
    """a chunky café chair, seat top 0.6, the backrest on the `side` (-1: -x, +1: +x)"""
    W = 0.26
    for dx in (-1, 1):
        for dz in (-1, 1):
            G.box((cx + dx * 0.1, 0.24, cz + dz * 0.1), (0.05, 0.48, 0.05), 'wood_dark', drop=('ny', 'py'))
    G.blk((cx, 0.5, cz), (W, 0.05, W), 'wood_honey', bev=0.015, tint=G.tint(0.05, (0.95, 0.88, 0.8)))
    G.blk((cx, 0.56, cz), (W - 0.03, 0.07, W - 0.03), cushion, bev=0.025, drop=('ny',), tint=G.tint(0.04, (0.75, 0.8, 0.95)))
    bx = cx + side * 0.13
    for dz in (-1, 1):
        G.box((bx, 0.52, cz + dz * 0.105), (0.05, 1.04, 0.05), 'wood_dark', drop=('ny',), rot=(0, 0, side * -4))
    for y in (0.78, 0.94):
        G.blk((bx + side * 0.01 * (y - 0.6) * 5, y, cz), (0.045, 0.1, W + 0.02), 'wood_honey', bev=0.015, sag=0.005,
              tint=G.tint(0.05, (0.95, 0.88, 0.8)))


CX, CZ, TOP = -0.05, -0.05, 0.8
# ------------------------------------------------------------------ the table: iron pedestal, a check cloth with a drop
B.lathe((CX, 0, CZ), [(0.17 * K, 0.0), (0.17 * K, 0.05), (0.1 * K, 0.09)], 'iron', close_top=False, **OCT)
B.blk((CX, 0.42, CZ), (0.07, 0.72, 0.07), 'iron', bev=0.012, axis='y', drop=('ny',), tint=(1.2, 1.2, 1.25))
B.lathe((CX, 0, CZ), [(0.34 * K, TOP - 0.16), (0.345 * K, TOP - 0.01), (0.31 * K, TOP)], 'checker', wonk=0.004, close_top=True, **OCT)
B.lathe((CX, 0, CZ), [(0.336 * K, TOP - 0.17), (0.338 * K, TOP - 0.15)], 'fabric_red', **OCT)  # hem
# ------------------------------------------------------------------ chairs either side (bears face the table)
chair(B, -0.35, CZ, -1)
chair(B, 0.25, CZ, 1)
# ------------------------------------------------------------------ on the table: vase of flowers, plates, the candle jar
B.box((-0.1, TOP + 0.06, -0.1), (0.07, 0.12, 0.07), 'fabric_blue', drop=('ny',), tint=(0.8, 0.9, 1.0))
B.box((-0.1, TOP + 0.15, -0.1), (0.02, 0.08, 0.02), 'leaf_dark', drop=('ny',))
for (dx, dy, dz, m) in ((0, 0.2, 0, 'duck'), (0.04, 0.18, 0.02, 'fabric_white'), (-0.03, 0.19, -0.035, 'fabric_white')):
    B.box((-0.1 + dx, TOP + dy, -0.1 + dz), (0.045, 0.04, 0.045), m, rot=(0, rnd.uniform(0, 40), 0))
for (x, z, food) in ((-0.2, 0.0, 'velvet'), (0.1, 0.0, 'cat')):
    B.box((x, TOP + 0.01, z), (0.16, 0.02, 0.12), 'enamel', drop=('ny',))
    B.box((x, TOP + 0.035, z), (0.09, 0.03, 0.06), food, drop=('ny',), rot=(0, rnd.uniform(-20, 20), 0))
B.box((0.0, TOP + 0.04, -0.2), (0.07, 0.08, 0.07), 'glassware', drop=('ny',))  # candle jar
B.box((0.0, TOP + 0.05, -0.2), (0.035, 0.06, 0.035), 'enamel', drop=('ny',))
w, h = pt.card_size('deco_flame', 96)
for a in (0.4, 0.4 + math.pi / 2):
    F.card((0.0, 0.9 + h * 0.18, -0.2), (w * 0.35, h * 0.36), 'deco_flame', mat='cards_lamp', normal=(math.sin(a), 0, math.cos(a)), double=True)
# ------------------------------------------------------------------ grass
for (x, z, c) in ((-0.42, 0.36, 'deco_tuft_a'), (0.36, -0.4, 'deco_tuft_b'), (0.38, 0.34, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.5, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
