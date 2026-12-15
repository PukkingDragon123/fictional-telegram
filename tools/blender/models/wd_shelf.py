"""Pine shelf (woodwork `wd_shelf`, woodworkModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
An open pine shelf against the back of the tile (sides x -0.4 / 0.3, back z -0.4, shelves at y 0.1,
0.5, 1.0, a top with an overhang at y 1.45): a honey jar, three books and a basket of pinecones below,
jam jars and the little top-hatted Reynard fox figurine in the middle, pinecones, a candle and a potted
fern above, a carved duck decoy on top and ivy trailing down the right side."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'wd_shelf', 15
pt.MATS.setdefault('deco_pine', ('wood', 'lit', 0xf0c888))
M = pt.Model(ID, seed=105)
B = M.obj('body')
rnd = M.rng
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)
PN = 'deco_pine'
ZB, ZF = -0.4, -0.1   # back / front of the shelves
ZC = (ZB + ZF) / 2 + 0.03


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def jar(x, y, z, fill, lid=(1.0, 0.3, 0.25), h=0.12):
    B.blk((x, y + h / 2, z), (0.085, h, 0.085), 'glassware', bev=0.02, tint=fill)
    B.blk((x, y + h + 0.012, z), (0.09, 0.026, 0.09), 'checker', bev=0.006, tint=lid)


def cone(x, y, z, s=1.0):
    B.box((x, y + 0.03 * s, z), (0.05 * s, 0.06 * s, 0.05 * s), 'wood', rot=(0, 45, 0), tint=(0.75, 0.55, 0.4))
    B.box((x, y + 0.066 * s, z), (0.016, 0.014, 0.016), 'wood_deep')


# ------------------------------------------------------------------ the carcass: sides, back boards, shelves, top, feet
for x in (-0.4, 0.35):
    B.blk((x, 0.7, (ZB + ZF) / 2), (0.08, 1.4, ZF - ZB), PN, bev=0.012, axis='y', uv_rot90=True, tint=B.tint(0.04))
B.blk((-0.025, 0.7, ZB + 0.03), (0.68, 1.4, 0.04), PN, bev=0.008, tint=(0.82, 0.72, 0.6), uv_rot90=True)
for y in (0.05, 0.45, 0.95):
    B.blk((-0.025, y, (ZB + ZF) / 2 + 0.02), (0.7, 0.05, ZF - ZB), PN, bev=0.01, tint=B.tint(0.05))
B.blk((0.0, 1.43, -0.24), (0.98, 0.07, 0.46), PN, bev=0.015, tint=B.tint(0.04, (0.9, 0.82, 0.7)))
# ------------------------------------------------------------------ bottom shelf (y 0.075): honey jar, books, pinecone basket
jar(-0.27, 0.075, ZC, (1.4, 1.0, 0.45), h=0.16)
for (x, h, w, mat, t) in ((-0.1, 0.25, 0.05, 'fabric_blue', (0.7, 0.8, 1.0)), (-0.05, 0.22, 0.04, 'fabric_red', (1, 1, 1)),
                          (-0.005, 0.18, 0.05, 'leaf', (0.9, 1.0, 0.9))):
    B.box((x, 0.075 + h / 2, ZC), (w, h, 0.14), mat, tint=t)
B.box((0.17, 0.11, ZC), (0.14, 0.07, 0.15), 'straw', tint=(1.05, 0.95, 0.75))
cone(0.15, 0.145, ZC - 0.02); cone(0.2, 0.145, ZC + 0.03, 0.9)
# ------------------------------------------------------------------ middle shelf (y 0.475): jam jars + the fox figurine
jar(-0.27, 0.475, ZC, (1.1, 0.45, 0.5))
jar(-0.14, 0.475, ZC + 0.02, (0.65, 0.4, 0.85), lid=(0.5, 0.6, 1.0))
FX, FY, FZ = 0.14, 0.475, ZC
FOX = (1.0, 0.65, 0.4)
B.box((FX, FY + 0.012, FZ), (0.1, 0.025, 0.1), 'soot')
B.blk((FX, FY + 0.08, FZ), (0.08, 0.11, 0.07), 'cat', bev=0.02, tint=FOX)
B.box((FX, FY + 0.06, FZ + 0.036), (0.05, 0.05, 0.004), 'enamel', tint=(1, 0.95, 0.85))
B.box((FX, FY + 0.115, FZ + 0.045), (0.04, 0.03, 0.03), 'enamel', tint=(1, 0.95, 0.85))
B.box((FX, FY + 0.125, FZ + 0.062), (0.014, 0.014, 0.006), 'soot')
B.box((FX, FY + 0.142, FZ), (0.11, 0.012, 0.1), 'soot')
B.box((FX, FY + 0.18, FZ), (0.06, 0.07, 0.06), 'soot', tint=(1.2, 1.2, 1.2))
B.box((FX, FY + 0.155, FZ + 0.031), (0.062, 0.014, 0.004), 'fabric_red')
B.box((FX + 0.065, FY + 0.05, FZ - 0.03), (0.04, 0.05, 0.08), 'cat', rot=(0, 0, -30), tint=FOX)  # tail
# ------------------------------------------------------------------ top shelf (y 0.975): pinecones, a candle, a potted fern
for (x, z) in ((-0.3, ZC), (-0.21, ZC + 0.03), (-0.12, ZC - 0.02)):
    cone(x, 0.975, z)
B.box((0.06, 1.05, ZC), (0.04, 0.15, 0.04), 'enamel', tint=(1, 0.96, 0.88))
B.box((0.06, 1.14, ZC), (0.025, 0.04, 0.012), 'lamp', tint=(1.3, 1.1, 0.6))
B.lathe((0.2, 0.975, ZC), [(0.05 * K, 0.0), (0.065 * K, 0.1), (0.06 * K, 0.11)], 'clay', close_top=True, top_mat='soil', **OCT)
w, h = pt.card_size('fern_a', 110)
for a in (0.4, 2.0):
    B.card((0.2, 1.085 + h * 0.4 / 2, ZC), (w * 0.4, h * 0.4), 'fern_a', normal=(math.sin(a), 0, math.cos(a)), double=True)
# ------------------------------------------------------------------ a carved duck decoy on top, ivy down the right side
B.blk((-0.17, 1.5, -0.25), (0.22, 0.08, 0.12), 'wood_honey', bev=0.03, tint=(0.95, 0.8, 0.6))
B.blk((-0.05, 1.56, -0.25), (0.07, 0.07, 0.07), 'leaf_dark', bev=0.02, tint=(0.8, 1.0, 0.85))
B.box((0.0, 1.55, -0.25), (0.04, 0.02, 0.04), 'beer', tint=(1.1, 1.05, 0.6))
B.blk((-0.29, 1.53, -0.25), (0.05, 0.04, 0.06), 'wood_honey', bev=0.01, rot=(0, 0, 30), tint=(0.85, 0.7, 0.5))
for k in range(4):
    y = 1.4 - k * 0.12
    B.box((0.4 + (0.015 if k % 2 else -0.01), y, -0.08), (0.06, 0.04, 0.03), 'leaf', rot=(0, 0, 25 if k % 2 else -25),
          tint=B.tint(0.08))
B.blk((0.32, 1.48, -0.15), (0.14, 0.02, 0.12), 'leaf', bev=0.006, tint=B.tint(0.06))
for (x, z, c) in ((-0.44, 0.1, 'deco_tuft_a'), (0.42, 0.06, 'deco_tuft_b'), (0.1, 0.3, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.3, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
