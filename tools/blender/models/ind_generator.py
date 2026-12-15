"""Steam generator (power 1 x 1, industryModels.js buildGenerator): a red riveted boiler drum on a brick
base, a glowing firebox (node 'fire'), an iron smokestack, a brass steam dome and whistle, a pressure
gauge (node 'needle', swings on z), a red 5-spoke flywheel (node 'fly', axle x) and its crank rod
(node 'rod', slides on z), a wooden power pole with teal insulators and a bolt sign, a spark at the
insulator (node 'spark'), a coal bin, and the status lamp cage on the drum.

Model space (VF 0.05): pad -0.45..0.5; drum axis y 0.55, z -0.025, x -0.45..0.25, r 0.28; fire
(-0.225, 0.125, 0.325); stack (-0.25, .., -0.2) to 1.95; gauge (-0.15, 0.75) on z 0.3; needle (-0.175,
0.725, 0.325); fly (0.4, 0.55, -0.025) r 0.36; rod (0.275, 0.525, 0.175); pole (0.4, .., -0.375) to
1.55; spark (0.375, 1.575, -0.375); lamp (0.05, 1.12, 0.1); smoke (-0.25, 1.95, -0.2).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_generator'
BUDGET_KB = 30
pt.MATS.setdefault('insul', ('trim', 'lit', 0x5ab09a))

M = pt.Model(ID, seed=397)
B = M.obj('body')
FI = M.obj('fire', pivot=(-0.225, 0.125, 0.325), cast=False)
ND = M.obj('needle', pivot=(-0.175, 0.725, 0.325))
FY = M.obj('fly', pivot=(0.4, 0.55, -0.025))
RD = M.obj('rod', pivot=(0.275, 0.525, 0.175))
SP = M.obj('spark', pivot=(0.375, 1.575, -0.375), cast=False)

for i in range(2):
    for j in range(2):
        B.blk((-0.45 + (i + 0.5) * 0.475, 0.025, -0.45 + (j + 0.5) * 0.475), (0.465, 0.05, 0.465), 'stone', bev=0.012, drop=('ny',), tint=B.tint(0.06))
B.blk((-0.1, 0.15, -0.025), (0.7, 0.2, 0.65), 'brick', bev=0.015, drop=('ny',))
wk.octo(B, (-0.46, 0.55, -0.025), (0.26, 0.55, -0.025), 0.28, 'paint_red', caps=(True, True))
for x in (-0.46, 0.26):
    wk.octo(B, (x - 0.01, 0.55, -0.025), (x + 0.01, 0.55, -0.025), 0.29, 'iron', caps=(True, True))
for x in (-0.3, -0.05, 0.2):
    wk.octo(B, (x - 0.012, 0.55, -0.025), (x + 0.012, 0.55, -0.025), 0.29, 'iron_light', caps=(False, False))
B.blk((-0.225, 0.175, 0.32), (0.34, 0.25, 0.04), 'iron', bev=0.01)
FI.box((-0.225, 0.15, 0.345), (0.24, 0.12, 0.012), 'fire')
FI.box((-0.225, 0.16, 0.35), (0.12, 0.05, 0.012), 'glow_white')
B.box((-0.225, 0.265, 0.355), (0.28, 0.025, 0.02), 'iron_light')
wk.octy(B, (-0.25, 0.75, -0.2), 0.12, 1.08, 'iron', top=False)
for y in (1.1, 1.45):
    wk.octy(B, (-0.25, y, -0.2), 0.13, 0.04, 'iron_light', top=True, bottom=True)
wk.octy(B, (-0.25, 1.8, -0.2), 0.17, 0.12, 'iron', top=True, bottom=True, r_top=0.15)
M.anchor('smoke', (-0.25, 1.95, -0.2))
wk.octy(B, (0.05, 0.8, -0.025), 0.09, 0.15, 'brass', top=True)
wk.octy(B, (0.05, 0.95, -0.025), 0.035, 0.14, 'brass', top=True)
wk.octo(B, (-0.15, 0.75, 0.25), (-0.15, 0.75, 0.31), 0.11, 'paint_white', caps=(False, True))
wk.octo(B, (-0.15, 0.75, 0.245), (-0.15, 0.75, 0.3), 0.125, 'brass', caps=(False, False))
B.box((-0.1, 0.8, 0.312), (0.05, 0.03, 0.006), 'paint_red')
ND.box((-0.175, 0.765, 0.322), (0.018, 0.09, 0.008), 'paint_red')
ND.box((-0.175, 0.725, 0.322), (0.03, 0.03, 0.01), 'iron')
# flywheel (node), crank mount, rod (node)
B.blk((0.3, 0.3, -0.025), (0.1, 0.5, 0.15), 'iron', bev=0.01)
wk.wheel8(FY, (0.4, 0.55, -0.025), 0.36, 0.06, 'paint_red', axis='x', spokes=5, rim=0.05, hub=0.06, hub_mat='brass')
RD.box((0.125, 0.525, 0.175), (0.35, 0.04, 0.04), 'steel_light')
RD.box((-0.075, 0.525, 0.175), (0.05, 0.08, 0.04), 'brass')
# power pole, bolt sign, spark (node), coal bin
B.blk((0.4, 0.8, -0.375), (0.09, 1.5, 0.09), 'logs', bev=0.012, axis='y', drop=('ny',), tint=(0.75, 0.6, 0.5))
B.blk((0.4, 1.4, -0.375), (0.55, 0.07, 0.06), 'wood_honey', bev=0.008)
for x in (0.17, 0.4, 0.63):
    wk.octy(B, (x, 1.44, -0.375), 0.03, 0.1, 'insul', top=True)
B.blk((0.4, 1.07, -0.32), (0.2, 0.24, 0.02), 'hazard_y', bev=0.006)
for (x, y) in ((0.42, 1.13), (0.39, 1.07), (0.42, 1.01)):
    B.box((x, y, -0.306), (0.06, 0.05, 0.008), 'ink', rot=(0, 0, 30))
for (x, y) in ((0.375, 1.575), (0.34, 1.61), (0.41, 1.61), (0.375, 1.65)):
    SP.box((x, y, -0.375), (0.035, 0.035, 0.035), 'glow_blue')
for (cx, cz, sx, sz) in ((0.275, 0.21, 0.35, 0.03), (0.275, 0.44, 0.35, 0.03), (0.11, 0.325, 0.03, 0.23), (0.44, 0.325, 0.03, 0.23)):
    B.box((cx, 0.15, cz), (sx, 0.2, sz), 'iron')
for k in range(6):
    B.blk((0.18 + (k % 3) * 0.09, 0.22 + (k // 3) * 0.03, 0.27 + (k // 3) * 0.1), (0.08, 0.06, 0.08), 'coal', bev=0.015, rot=(10, k * 25, 0))
wk.status_lamp(M, (0.05, 1.12, 0.1))
B.box((0.05, 0.96, 0.1), (0.025, 0.2, 0.025), 'iron')

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.5, base_dark=0.86, base_h=0.2, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
