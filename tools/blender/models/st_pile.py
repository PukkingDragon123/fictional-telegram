"""Supply pile (storage 1 x 1, storageModels.js buildPile): an olive tarp thrown over a lumpy heap of
crates (corners poking up under the canvas), a darker hem with brass grommets, ropes from the top to
two stakes; the live crates / sacks land round it (setContents keeps building those).

Model space (VF 0.05): the heap centred (0, -0.1), 0.8 x 0.6, up to 0.5; stakes at x -0.45 / 0.425,
z -0.1; spots in front and at the sides.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'st_pile'
BUDGET_KB = 12
pt.MATS.setdefault('tarp', ('trim', 'lit', 0x6a7a3a))
pt.MATS.setdefault('tarp_b', ('trim', 'lit', 0x7a8a42))
pt.MATS.setdefault('tarp_d', ('trim', 'lit', 0x4a5a28))
pt.MATS.setdefault('rope', ('trim', 'lit', 0xd8c090))

M = pt.Model(ID, seed=503)
B = M.obj('body')
rnd = M.rng
CX, CZ = 0.0, -0.1

B.blk((CX, 0.015, CZ + 0.05), (1.0, 0.03, 0.85), 'dirt', bev=0.01, drop=('ny',), tint=(0.95, 0.9, 0.85))
# lumpy canvas over a heap of crates: hand-placed lumps, each tilted a little, darker folds between
LUMPS = ((-0.16, 0.12, -0.02, 0.46, 0.2, 0.5, 8, 4, -3, 'tarp'), (0.2, 0.11, -0.14, 0.42, 0.18, 0.44, -14, -3, 5, 'tarp_b'),
         (0.02, 0.1, 0.05, 0.6, 0.16, 0.36, 3, 2, 2, 'tarp'), (-0.1, 0.28, -0.12, 0.34, 0.18, 0.32, 22, -6, 4, 'tarp_b'),
         (0.16, 0.3, -0.18, 0.24, 0.2, 0.24, -30, 5, -6, 'tarp'), (0.0, 0.42, -0.12, 0.2, 0.12, 0.18, 40, 8, 6, 'tarp_b'),
         (-0.3, 0.08, -0.28, 0.2, 0.14, 0.22, 15, 0, 8, 'tarp_d'), (0.32, 0.07, 0.08, 0.16, 0.12, 0.2, -20, -5, 0, 'tarp_d'))
for (x, y, z, w, h, d, a, rx, rz, m) in LUMPS:
    B.blk((CX + x, y, CZ + z), (w, h, d), m, bev=0.035, rot=(rx, a, rz), tint=B.tint(0.05))
# the front-left corner flap is folded back: a crate shows underneath
B.box((-0.3, 0.09, 0.14), (0.14, 0.12, 0.13), 'wood_honey', rot=(0, 18, 0))
B.box((-0.3, 0.09, 0.14), (0.145, 0.02, 0.135), 'wood_deep', rot=(0, 18, 0))
B.box((-0.25, 0.19, 0.06), (0.2, 0.025, 0.14), 'tarp_d', rot=(-35, 18, 0))
for (x0, z0, x1, z1) in ((-0.1, 0.16, 0.0, -0.05), (0.18, 0.12, 0.1, -0.06)):
    B.beam((x0, 0.06, z0), (x1, 0.3, z1), 0.025, h=0.02, mat='tarp_d')
# the hem and grommets
for (x, z) in ((-0.38, 0.12), (0.0, 0.21), (0.36, 0.1), (-0.4, -0.32), (0.38, -0.3)):
    B.box((x, 0.06, z), (0.08, 0.05, 0.03), 'tarp_d', rot=(0, math.degrees(math.atan2(x, z + 0.1)), 0))
    B.box((x * 1.02, 0.07, z + (0.012 if z > 0 else -0.012)), (0.018, 0.018, 0.01), 'brass')
# the ropes to the stakes, the stakes
TOP = (0.0, 0.5, -0.22)
for (sx, sz) in ((-0.46, -0.1), (0.44, -0.1)):
    B.beam((sx, 0.2, sz), TOP, 0.022, h=0.022, mat='rope')
for (sx, sz) in ((-0.47, -0.1), (0.45, -0.1)):
    B.blk((sx, 0.13, sz), (0.04, 0.22, 0.04), 'wood_deep', bev=0.006, rot=(0, 0, -8 if sx < 0 else 8))
B.blk(TOP, (0.06, 0.04, 0.06), 'rope', bev=0.01)
wk.tufts(B, [(-0.5, 0.3), (0.48, 0.32), (0.3, -0.45)], s=0.6, seed=17)

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.1, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
