"""Planter box (restaurant `planterbox`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: restaurantModels.js planterbox. A honey plank box with dark corner posts (x -0.45..
0.35, z -0.25..0.15: the 'plaque:herbs' decal sits on its front), soil, a bed of tulips, daisies,
lavender and herbs (painted cards), trailing ivy, a green watering can; the bumblebee circling the
flowers is part0 (rotateY, pivot (-0.1, 1.0, -0.1))."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'planterbox', 15
pt.MATS.setdefault('deco_can', ('metal', 'lit', 0x4a9a6a))
M = pt.Model(ID, seed=57)
B = M.obj('body')
BEE = M.obj('part0', pivot=(-0.1, 1.0, -0.1))
rnd = M.rng
CX, CZ, W, D, H = -0.05, -0.05, 0.8, 0.4, 0.4


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


HON = (0.98, 0.9, 0.8)
# ------------------------------------------------------------------ the box: two fat plank courses a side, dark corner posts, a cap
for k, y in enumerate((0.1, 0.27)):
    B.blk((CX, y, CZ + D / 2 - 0.04), (W - 0.1, 0.17, 0.08), 'wood_honey', bev=0.02, sag=0.004, segs=2, tint=B.tint(0.05, HON), drop=('nz',))
    B.blk((CX, y, CZ - D / 2 + 0.04), (W - 0.1, 0.17, 0.08), 'wood_honey', bev=0.02, tint=B.tint(0.05, HON), drop=('pz',))
    for x in (CX - W / 2 + 0.04, CX + W / 2 - 0.04):
        B.blk((x, y, CZ), (0.08, 0.17, D - 0.1), 'wood_honey', bev=0.02, tint=B.tint(0.05, HON), drop=('px' if x < CX else 'nx',))
for x in (CX - W / 2 + 0.03, CX + W / 2 - 0.03):
    for z in (CZ - D / 2 + 0.03, CZ + D / 2 - 0.03):
        B.blk((x, 0.21, z), (0.09, 0.42, 0.09), 'wood_dark', bev=0.018, axis='y', drop=('ny',), lean=(rnd.uniform(-0.01, 0.01), 0))
B.box((CX, 0.375, CZ), (W - 0.1, 0.02, D - 0.1), 'soil', drop=('ny',))
# ------------------------------------------------------------------ the planting: painted cards front and back, crossed at the ends
pw, ph = pt.card_size('deco_planter', 96)
for (z, nz) in ((CZ + 0.06, 1), (CZ - 0.06, -1)):
    B.card((CX + rnd.uniform(-0.02, 0.02), 0.38 + ph * 1.2 / 2 - 0.03, z), (W - 0.06, ph * 1.2), 'deco_planter', normal=(0, 0.25, nz), double=True,
           flip_u=nz < 0)
for x in (CX - 0.25, CX + 0.25):
    B.card((x, 0.38 + ph / 2, CZ), (D - 0.06, ph), 'deco_planter', normal=(1, 0, 0), double=True)
fw_, fh_ = pt.card_size('flowers_a', 64)
B.card((CX, 0.4, CZ), (W - 0.12, D - 0.12), 'flowers_a', normal=(0, 1, 0), up=(0, 0, -1))  # the bed seen from above
for (x, y, z) in ((CX - W / 2 + 0.02, 0.34, CZ + D / 2 + 0.01), (CX + W / 2 + 0.01, 0.36, CZ - D / 2 + 0.05)):  # trailing ivy
    B.box((x, y, z), (0.06, 0.12, 0.04), 'leaf', rot=(0, 0, 10), tint=B.tint(0.08))
# ------------------------------------------------------------------ the watering can
B.blk((0.1, 0.12, 0.35), (0.2, 0.2, 0.12), 'deco_can', bev=0.03, drop=('ny',), tint=(1, 1, 1))
B.beam((0.2, 0.08, 0.35), (0.33, 0.25, 0.35), 0.035, 0.035, 'deco_can', bev=0.0)
B.box((0.34, 0.26, 0.35), (0.05, 0.03, 0.05), 'chrome')
B.box((0.03, 0.27, 0.35), (0.03, 0.1, 0.03), 'deco_can')
B.box((0.1, 0.32, 0.35), (0.16, 0.03, 0.03), 'deco_can')
# ------------------------------------------------------------------ the bumblebee (part0)
BEE.blk((0.15, 1.05, -0.1), (0.09, 0.07, 0.07), 'duck', bev=0.02, tint=(1.1, 1.0, 0.7))
BEE.box((0.15, 1.05, -0.1), (0.02, 0.075, 0.075), 'soot')
BEE.box((0.2, 1.05, -0.1), (0.03, 0.06, 0.06), 'soot')
for dz in (-0.04, 0.04):
    BEE.box((0.15, 1.1, -0.1 + dz), (0.06, 0.01, 0.05), 'glassware', tint=(1.15, 1.2, 1.25))
for (x, z, c) in ((-0.45, 0.32, 'deco_tuft_a'), (0.42, -0.35, 'deco_tuft_b'), (-0.45, -0.38, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
