"""Plank table (woodwork `wd_table`, woodworkModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
Thick honey planks (x / z -0.3..0.3, top y 0.8) with nail heads on four log legs and two stretchers,
a jar of wildflowers, a bowl of berries and a pinecone on top, and two log stools at x -0.4 / 0.4
(seat y 0.5, the voxel seats)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'wd_table', 15
M = pt.Model(ID, seed=102)
B = M.obj('body')
rnd = M.rng
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)
HON = (0.98, 0.9, 0.8)
TOP = 0.8


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ legs, stretchers, planks
for x in (-0.25, 0.25):
    for z in (-0.25, 0.25):
        B.lathe((x, 0, z), [(0.06 * K, 0.0), (0.055 * K, TOP - 0.1)], 'logs', uv='cylY90', tint=B.tint(0.05), **OCT)
for z in (-0.25, 0.25):
    B.blk((0, 0.25, z), (0.5, 0.06, 0.05), 'wood_dark', bev=0.012, tint=B.tint(0.05))
for k, z in enumerate((-0.25, -0.125, 0.0, 0.125, 0.25)):
    B.blk((0, TOP - 0.05, z), (0.66, 0.1, 0.12), 'wood_honey', bev=0.018, sag=0.006, segs=2, tint=B.tint(0.07, HON))
    for x in (-0.27, 0.27):
        B.box((x, TOP + 0.001, z), (0.016, 0.004, 0.016), 'iron', tint=(1.3, 1.3, 1.35), drop=('ny',))
# ------------------------------------------------------------------ on top: wildflowers in a jar, berries, a pinecone
B.lathe((-0.16, TOP, -0.05), [(0.05 * K, 0.0), (0.055 * K, 0.12), (0.045 * K, 0.15)], 'glassware', tint=(0.85, 1.0, 1.05), **OCT)
B.lathe((-0.16, TOP, -0.05), [(0.05 * K, 0.0), (0.0, 0.0)], 'water', **OCT)
w, h = pt.card_size('flowers_a', 110)
for a in (0.3, 1.9):
    B.card((-0.16, TOP + 0.13 + h * 0.6 / 2, -0.05), (w * 0.45, h * 0.6), 'flowers_a', normal=(math.sin(a), 0, math.cos(a)), double=True)
B.lathe((0.13, TOP, 0.03), [(0.05 * K, 0.0), (0.085 * K, 0.04), (0.09 * K, 0.06)], 'wood_dark', close_top=True, top_mat='fabric_red',
        tint=(1, 1, 1), **OCT)
for (dx, dz, c) in ((-0.03, 0.02, (0.55, 0.45, 1.2)), (0.02, -0.03, (1, 1, 1)), (0.03, 0.03, (0.55, 0.45, 1.2)), (-0.01, -0.01, (1, 1, 1))):
    B.box((0.13 + dx, TOP + 0.075, 0.03 + dz), (0.028, 0.028, 0.028), 'fabric_red', rot=(0, 45, 0), tint=c)
for k in range(3):
    B.blk((-0.03, TOP + 0.03 + k * 0.035, 0.18), (0.07 - k * 0.018, 0.04, 0.07 - k * 0.018), 'wood', bev=0.012, rot=(0, 45 * k, 0),
          tint=(0.75, 0.55, 0.4))
# ------------------------------------------------------------------ two log stools (seat 0.5)
for x in (-0.4, 0.4):
    B.lathe((x, 0, 0), [(0.12 * K, 0.0), (0.12 * K, 0.48), (0.11 * K, 0.5)], 'logs', uv='cylY90', close_top=True, top_mat='wood_honey',
            wonk=0.003, tint=B.tint(0.05), **OCT)
for (x, z, c) in ((-0.42, 0.38, 'deco_tuft_a'), (0.42, -0.38, 'deco_tuft_b'), (0.36, 0.4, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
