"""Park bench (decor `bench`, drawn by restaurantModels.js bench, 1 x 1), painted blocky
(tools/blender/STYLE.md). Cast-iron ends with arms, honey seat slats (top y 0.5, front z 0.15: the
'plaque:brass' decal), a fat backrest board whose front (z -0.15) carries the Daisy Beer 'ad:bench'
decal, a top rail; a folded newspaper and a coffee cup on the seat. Seats x -0.25 / 0.15."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'bench', 15
pt.MATS.setdefault('deco_navy', ('boards', 'lit', 0x2a4a8a))
M = pt.Model(ID, seed=63)
B = M.obj('body')
rnd = M.rng
HON = (0.98, 0.9, 0.8)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ cast-iron ends: legs, an arm, a back post
for x in (-0.42, 0.32):
    for z in (-0.2, 0.1):
        B.blk((x, 0.2, z), (0.06, 0.4, 0.06), 'iron', bev=0.012, axis='y', drop=('ny',), lean=(0, -0.02 if z < 0 else 0.02))
    B.blk((x, 0.65, -0.03), (0.06, 0.05, 0.44), 'iron', bev=0.015, sag=-0.012, segs=2)
    B.box((x, 0.56, 0.14), (0.04, 0.14, 0.04), 'iron', drop=('ny', 'py'))
    B.blk((x, 0.68, 0.19), (0.07, 0.06, 0.06), 'chrome', bev=0.015, tint=(0.9, 0.9, 0.92))
    B.blk((x, 0.75, -0.3), (0.06, 0.6, 0.06), 'iron', bev=0.012, axis='y', drop=('ny',), lean=(0, -0.03))
# ------------------------------------------------------------------ seat slats (front face z 0.15), the ad board, the top rail
for k, z in enumerate((-0.195, -0.1, 0.0, 0.105)):
    B.blk((-0.05, 0.455, z), (0.84, 0.09, 0.085), 'wood_honey', bev=0.015, sag=0.008, segs=2, tint=B.tint(0.06, HON))
B.blk((-0.05, 0.85, -0.2), (0.82, 0.3, 0.096), 'deco_navy', bev=0.02, tint=(1, 1, 1), uv_rot90=True)  # front at -0.152, behind the decal
B.blk((-0.05, 1.04, -0.29), (0.88, 0.08, 0.09), 'wood_honey', bev=0.02, sag=0.01, segs=2, tint=B.tint(0.05, HON))
B.blk((-0.05, 0.66, -0.29), (0.78, 0.06, 0.06), 'wood_honey', bev=0.015, tint=B.tint(0.05, HON))
# ------------------------------------------------------------------ a folded newspaper, a coffee cup
B.blk((0.17, 0.515, -0.05), (0.18, 0.03, 0.13), 'paper', bev=0.006, rot=(0, -12, 0), tint=(0.96, 0.95, 0.9))
B.box((0.17, 0.532, -0.05), (0.14, 0.004, 0.02), 'soot', rot=(0, -12, 0))
B.box((-0.3, 0.55, 0.0), (0.06, 0.1, 0.06), 'enamel', drop=('ny',))
B.box((-0.3, 0.6, 0.0), (0.05, 0.005, 0.05), 'wood_deep', drop=('ny',))
B.box((-0.3, 0.54, 0.0), (0.065, 0.035, 0.065), 'clay', drop=('ny', 'py'), tint=(1.1, 0.9, 0.8))
for (x, z, c) in ((-0.46, 0.34, 'deco_tuft_a'), (0.38, 0.36, 'deco_tuft_b'), (0.42, -0.4, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
