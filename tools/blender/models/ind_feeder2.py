"""Auto-feeder MK2 (industry 1 x 1 on the shore, industryModels.js buildFeeder): a riveted octagon
steel silo on a hazard-striped plinth, a brass porthole full of pellets, the white MK2 plate, a red
turret on top (node 'turret', turns on y) with a striped cannon barrel (node 'barrel', recoils on z)
and two blinkers (node 'blink'), a fish-food sack leaning on the base, and the status lamp cage.

Model space (VF 0.05): pad -0.4..0.4; plinth y 0.05..0.25; silo centre (0, 0), r 0.27, to 1.05;
porthole (0.0, 0.625) r 0.16 on the front; turret (0.025, 1.175, 0.025); barrel (0.025, 1.325, 0.075)
along +z (rest pose: level; the game tilts it up); blink (0.125, 1.425, 0.025); lamp (0.3, 0.55, 0.3).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_feeder2'
BUDGET_KB = 22
pt.MATS.setdefault('pellets', ('trim', 'lit', 0xc89a5a))

M = pt.Model(ID, seed=494)
B = M.obj('body')
TU = M.obj('turret', pivot=(0.025, 1.175, 0.025))
BA = M.obj('barrel', pivot=(0.025, 1.325, 0.075))
BL = M.obj('blink', pivot=(0.125, 1.425, 0.025), cast=False)

wk.conc(B, -0.4, 0.4, -0.4, 0.4, tiles=(1, 1))
B.blk((0, 0.15, 0), (0.7, 0.2, 0.7), 'ink', bev=0.012)
for side in ('pz', 'nz', 'px', 'nx'):
    s = 0.352
    c = {'pz': (0, 0.15, s), 'nz': (0, 0.15, -s), 'px': (s, 0.15, 0), 'nx': (-s, 0.15, 0)}[side]
    wk.hazard(B, c, (0.66, 0.16), normal=side, n=6, mat=('hazard_y', 'ink'))
wk.octy(B, (0, 0.25, 0), 0.27, 0.8, 'steel', top=True)
for y in (0.45, 0.85):
    wk.octy(B, (0, y, 0), 0.285, 0.04, 'steel_dark', top=True, bottom=True)
wk.octy(B, (0, 1.05, 0), 0.16, 0.1, 'iron', top=True)
wk.octo(B, (0, 0.625, 0.24), (0, 0.625, 0.29), 0.16, 'brass', caps=(False, True))
wk.octo(B, (0, 0.625, 0.25), (0, 0.625, 0.295), 0.12, 'pellets', caps=(False, True))
for (x, y) in ((-0.04, 0.6), (0.03, 0.65), (0.05, 0.58), (-0.02, 0.68)):
    B.box((x, y, 0.3), (0.03, 0.03, 0.01), 'wood_deep')
B.blk((0.075, 0.92, 0.27), (0.36, 0.17, 0.025), 'paint_white', bev=0.008)
wk.sign(B, (0.075, 0.92, 0.287), 'world_mk', height=0.13)
B.blk((0.3, 0.17, 0.3), (0.16, 0.26, 0.16), 'straw', bev=0.03, rot=(0, 20, -8), tint=(1.0, 0.92, 0.75))
B.box((0.3, 0.32, 0.3), (0.08, 0.04, 0.08), 'straw', tint=(0.8, 0.7, 0.5))
# the turret (node), barrel (node), blinkers (node)
wk.octy(TU, (0.025, 1.15, 0.025), 0.18, 0.22, 'paint_red', top=True)
wk.octy(TU, (0.025, 1.37, 0.025), 0.12, 0.04, 'steel_light', top=True)
TU.box((0.025, 1.3, 0.21), (0.1, 0.08, 0.04), 'red_steel')
wk.octo(BA, (0.025, 1.325, 0.1), (0.025, 1.325, 0.5), 0.07, 'steel_light')
for z in (0.2, 0.32):
    wk.octo(BA, (0.025, 1.325, z), (0.025, 1.325, z + 0.04), 0.078, 'steel_dark')
wk.octo(BA, (0.025, 1.325, 0.48), (0.025, 1.325, 0.55), 0.085, 'iron')
BL.box((0.125, 1.425, 0.025), (0.05, 0.05, 0.05), 'glow_green')
BL.box((-0.125, 1.425, 0.025), (0.05, 0.05, 0.05), 'fire')
wk.status_lamp(M, (0.3, 0.55, 0.3))
B.box((0.3, 0.42, 0.24), (0.025, 0.2, 0.025), 'iron')

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.5, base_dark=0.86, base_h=0.2, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
