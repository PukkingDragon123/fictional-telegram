"""Battery bank (power 1 x 1, powerModels.js buildBattery): a steel cabinet on a hazard-striped foot
with vent lines, four glass cells on the front with charge bars (nodes 'lvl0'..'lvl4', lit up to the
charge), red and black terminals and a cable stub with an insulator on top, a lightning sticker on
the back, charge / discharge chevrons on the side (nodes 'up', 'dn'), the status lamp cage.

Model space (VF 0.05): cabinet x -0.4..0.4, z -0.35..0.25, y 0.05..0.95; cells at x -0.35 + 0.2 i, y
0.2..0.85 on z 0.25; lvl k at (0.025, 0.275 + 0.1 k, 0.325); up / dn (0.425, 0.625, 0.025); lamp (0.36,
0.95, 0.1); plug (0, 1.25, -0.22).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'pw_battery'
BUDGET_KB = 18

M = pt.Model(ID, seed=118)
B = M.obj('body')
LV = [M.obj('lvl%d' % k, pivot=(0.025, 0.275 + 0.1 * k, 0.325), cast=False) for k in range(5)]
UP = M.obj('up', pivot=(0.425, 0.625, 0.025), cast=False)
DN = M.obj('dn', pivot=(0.425, 0.625, 0.025), cast=False)
F = 0.25

wk.conc(B, -0.45, 0.45, -0.45, 0.45, tiles=(1, 1))
B.blk((0, 0.1, -0.05), (0.8, 0.1, 0.6), 'ink', bev=0.01)
wk.hazard(B, (0, 0.1, F + 0.002), (0.78, 0.08), n=8)
B.blk((0, 0.52, -0.05), (0.8, 0.76, 0.6), 'steel', bev=0.025)
B.blk((0, 0.92, -0.05), (0.84, 0.05, 0.64), 'steel_light', bev=0.012)
for y in (0.25, 0.45, 0.65, 0.85):
    B.box((0, y, -0.355), (0.7, 0.02, 0.01), 'steel_dark')
for i in range(4):
    x = -0.3 + i * 0.2
    B.blk((x, 0.525, F + 0.01), (0.15, 0.66, 0.04), 'iron', bev=0.01)
    B.box((x, 0.525, F + 0.032), (0.11, 0.6, 0.01), 'glass_dark' if 'glass_dark' in pt.MATS else 'ink')
    for y in (0.2, 0.85):
        B.box((x, y, F + 0.035), (0.16, 0.03, 0.03), 'steel_light')
for k in range(5):
    for i in range(4):
        LV[k].box((-0.3 + i * 0.2, 0.275 + 0.1 * k, F + 0.04), (0.08, 0.06, 0.01), 'fire' if k < 1 else 'glow_green')
B.blk((-0.25, 1.0, -0.1), (0.08, 0.1, 0.08), 'paint_red', bev=0.012)
B.blk((0.25, 1.0, -0.1), (0.08, 0.1, 0.08), 'ink', bev=0.012)
B.box((0, 1.08, -0.2), (0.05, 0.28, 0.05), 'steel_dark')
wk.octy(B, (0, 1.2, -0.2), 0.05, 0.06, 'insul' if 'insul' in pt.MATS else 'green', top=True, bottom=True)
B.blk((0, 0.65, -0.36), (0.26, 0.26, 0.01), 'hazard_y', bev=0.0)
for (x, y) in ((0.02, 0.7), (-0.01, 0.65), (0.02, 0.6)):
    B.box((x, y, -0.368), (0.08, 0.05, 0.006), 'ink', rot=(0, 0, 30))
for (y, w) in ((0.725, 0.0), (0.675, 0.05), (0.625, 0.1)):
    UP.box((0.405, y, 0.025), (0.01, 0.04, w + 0.05), 'glow_green')
for (y, w) in ((0.525, 0.0), (0.575, 0.05), (0.625, 0.1)):
    DN.box((0.405, y, 0.025), (0.01, 0.04, w + 0.05), 'fire')
wk.status_lamp(M, (0.36, 0.95, 0.1), s=0.08)

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.45, base_dark=0.88, base_h=0.15, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
