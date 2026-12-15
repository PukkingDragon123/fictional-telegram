"""Water wheel (power 1 x 1 in the river, powerModels.js buildWater): the rig (node 'rig', turned to the
current and set at the water line by setFlow) holds two A-frame timber posts on piles, an iron axle,
a red generator box with a brass plate and a teal insulator; the paddle wheel (node 'wheel', spins on
x): two 8-spoke octagon rims and twelve paddles; white water where the paddles dip (node 'foam').

Model space (VF 0.05, rig rest pose): posts at x -0.425 / 0.425, piles from y -0.675 to 0.55; axle y
0.5, z -0.05; wheel (0, 0.5, -0.05) r 0.475, paddles at r 0.44, x -0.275..0.3; generator x 0.475..0.7,
y 0.3..0.65; foam (0, 0.375, -0.05) at the dip in front and behind.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'pw_waterwheel'
BUDGET_KB = 25
pt.MATS.setdefault('insul', ('trim', 'lit', 0x5ab09a))

M = pt.Model(ID, seed=49)
RG = M.obj('rig', pivot=(0, 0.025, 0))
WH = M.obj('wheel', pivot=(0, 0.5, -0.05))
FO = M.obj('foam', pivot=(0, 0.375, -0.05), cast=False)
WY, WZ = 0.5, -0.05

for x in (-0.425, 0.425):
    RG.blk((x, -0.06, -0.075), (0.06, 1.22, 0.08), 'wood_deep', bev=0.01, axis='y')
    RG.beam((x, -0.675, -0.325), (x, 0.43, -0.1), 0.05, h=0.05, mat='wood', bev=0.006)
    RG.beam((x, -0.675, 0.275), (x, 0.43, -0.05), 0.05, h=0.05, mat='wood', bev=0.006)
    RG.blk((x, 0.5, -0.075), (0.08, 0.08, 0.2), 'wood_honey', bev=0.01)
wk.octo(RG, (-0.47, WY, WZ), (0.5, WY, WZ), 0.045, 'iron')
RG.blk((0.59, 0.47, -0.04), (0.24, 0.34, 0.28), 'paint_red', bev=0.02)
RG.blk((0.59, 0.66, -0.04), (0.16, 0.04, 0.2), 'red_steel', bev=0.008)
RG.box((0.59, 0.47, 0.105), (0.2, 0.1, 0.01), 'brass')
wk.octo(RG, (0.44, WY, WZ), (0.47, WY, WZ), 0.07, 'brass')
RG.box((0.575, 0.75, -0.1), (0.03, 0.16, 0.03), 'steel_dark')
wk.octy(RG, (0.575, 0.83, -0.1), 0.05, 0.05, 'insul', top=True, bottom=True)
for x0 in (-0.29, 0.24):
    wk.wheel8(WH, (x0 + 0.025, WY, WZ), 0.475, 0.05, 'wood', axis='x', spokes=8, rim=0.07, hub=0.07, tint=(0.9, 0.75, 0.6))
for i in range(12):
    a = i * math.tau / 12
    c = (0.0125, WY + math.sin(a) * 0.44, WZ + math.cos(a) * 0.44)
    WH.box(c, (0.6, 0.15, 0.04), 'wood_honey', rot=(-math.degrees(a) + 90, 0, 0), tint=WH.tint(0.08, (0.9, 0.8, 0.65)))
for z in (-0.6, -0.55, -0.5, 0.4, 0.45, 0.5):
    for x in (-0.3, -0.1, 0.1, 0.25):
        if (int(z * 100) + int(x * 100)) % 3:
            FO.box((x, 0.375, z), (0.08, 0.04, 0.05), 'paint_white', tint=(0.95, 1.0, 1.05))

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.1, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
