"""Lantern (decor `lantern`, structureModels.js lanternModel, 1 x 1), painted blocky
(tools/blender/STYLE.md). A cast-iron post on a stepped foot, a curly bracket arm reaching +x, and a
chunky boxy lantern hanging under it (glow box on the 'glow' node, y 0.75..1.05 like the voxel one).
A brass finial on top, a moth on the glass, grass tufts round the foot."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'lantern', 15
M = pt.Model(ID, seed=71)
B = M.obj('body')
G = M.obj('glow', cast=False)
rnd = M.rng
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ foot + post
B.lathe((0, 0, 0), [(0.13 * K, 0.0), (0.13 * K, 0.05), (0.09 * K, 0.07), (0.07 * K, 0.12), (0.045 * K, 0.14)], 'iron', wonk=0.002, close_top=False, **OCT)
B.blk((0, 0.66, 0), (0.07, 1.06, 0.07), 'iron', bev=0.014, axis='y', drop=('ny',))
for y in (0.32, 0.9):  # cast collars
    B.blk((0, y, 0), (0.1, 0.04, 0.1), 'iron', bev=0.012, tint=(1.15, 1.15, 1.2))
B.blk((0, 1.21, 0), (0.1, 0.04, 0.1), 'iron', bev=0.012)
B.blk((0, 1.26, 0), (0.06, 0.06, 0.06), 'brass', bev=0.015, rot=(0, 45, 0))  # finial
B.blk((0, 1.305, 0), (0.025, 0.04, 0.025), 'brass', bev=0.006, drop=('ny',))
# ------------------------------------------------------------------ bracket arm with a curl
B.beam((0.0, 1.16, 0), (0.27, 1.16, 0), 0.045, 0.04, mat='iron', bev=0.01)
B.beam((0.03, 0.98, 0), (0.17, 1.14, 0), 0.03, 0.03, mat='iron', bev=0.008)
for (x, y) in ((0.09, 1.08), (0.115, 1.11), (0.12, 1.07), (0.1, 1.05)):  # a little scroll
    B.box((x, y, 0), (0.022, 0.022, 0.026), 'iron')
B.blk((0.28, 1.16, 0), (0.04, 0.05, 0.05), 'iron', bev=0.01)
B.box((0.2, 1.125, 0), (0.016, 0.05, 0.016), 'iron', drop=('py',))  # hook
# ------------------------------------------------------------------ the lantern (centre x 0.2, y 0.9)
B.lantern((0.2, 0.9, 0.0), s=0.3, frame='iron', glow_geo=G, glow='lamp', hang=False)
B.blk((0.2, 1.1, 0.0), (0.06, 0.05, 0.06), 'iron', bev=0.01)
B.box((0.2, 0.735, 0.0), (0.05, 0.03, 0.05), 'brass', drop=('py',))  # drip cup
# a moth sunning itself on the glass (it approves)
for s in (-1, 1):
    B.blk((0.2 + s * 0.022, 0.96, 0.112), (0.04, 0.032, 0.008), 'paper', bev=0.004, rot=(0, 0, s * 20), tint=(1.02, 0.96, 0.84))
B.box((0.2, 0.958, 0.116), (0.012, 0.04, 0.01), 'wood_deep')
# ------------------------------------------------------------------ grass at the foot
for (x, z, c) in ((-0.16, 0.1, 'deco_tuft_a'), (0.14, -0.12, 'deco_tuft_b'), (-0.06, -0.18, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.1), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
