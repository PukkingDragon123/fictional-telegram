"""Auto-harvester (industry 1 x 1, industryModels.js buildHarvester): a robot arm on a hazard-striped
turntable: the turntable (node 'yaw', turns on y), a green upper arm (node 'shoulder'), a light green
forearm (node 'elbow') and a four-finger steel claw (node 'claw'), all bending on x; a crate basket
of carrots, cabbages, tomatoes and squash; an antenna with a red blinker (node 'ant'); the status lamp.

Model space (VF 0.05): yaw (0.025, 0.175, 0.025); shoulder (0.025, 0.475, 0.025); elbow (0.025, 1.025,
0.025); claw (0.025, 0.975, 0.525). Rest pose (as the voxel parts are built): upper arm straight up,
forearm level toward +z, claw hanging down. Basket x 0.15..0.45, z 0.15..0.45; antenna (-0.375, ..,
-0.375) to 0.75; lamp (-0.35, 0.15, 0.35).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_harvester'
BUDGET_KB = 22
pt.MATS.setdefault('arm_green', ('trim', 'lit', 0x4aa84a))
pt.MATS.setdefault('arm_green_l', ('trim', 'lit', 0x8ad06a))
pt.MATS.setdefault('veg_orange', ('trim', 'lit', 0xf07a2a))
pt.MATS.setdefault('veg_green', ('trim', 'lit', 0x7ac04a))
pt.MATS.setdefault('veg_red', ('trim', 'lit', 0xd84a3a))

M = pt.Model(ID, seed=529)
B = M.obj('body')
YW = M.obj('yaw', pivot=(0.025, 0.175, 0.025))
SH = M.obj('shoulder', pivot=(0.025, 0.475, 0.025))
EL = M.obj('elbow', pivot=(0.025, 1.025, 0.025))
CL = M.obj('claw', pivot=(0.025, 0.975, 0.525))
AN = M.obj('ant', pivot=(-0.375, 0.775, -0.375), cast=False)
X = 0.025

wk.conc(B, -0.45, 0.45, -0.45, 0.45, tiles=(1, 1))
wk.octy(B, (X, 0.05, X), 0.3, 0.06, 'hazard_y', top=True)
for k in range(8):
    a = math.radians(22.5 + k * 45)
    B.box((X + math.cos(a) * 0.26, 0.112, X + math.sin(a) * 0.26), (0.1, 0.012, 0.05), 'ink', rot=(0, -math.degrees(a) + 90, 0))
# the basket of produce
B.blk((0.3, 0.13, 0.3), (0.3, 0.2, 0.3), 'wood', bev=0.012, tint=(0.85, 0.7, 0.55))
for y in (0.08, 0.18):
    B.box((0.3, y, 0.452), (0.31, 0.03, 0.01), 'wood_deep')
for (x, z, m, s) in ((0.22, 0.22, 'veg_orange', 0.07), (0.36, 0.24, 'veg_green', 0.1), (0.25, 0.37, 'veg_red', 0.08), (0.38, 0.37, 'yellow_steel', 0.09)):
    B.blk((x, 0.25 + s * 0.3, z), (s, s * 0.8, s), m, bev=0.02, rot=(0, 30, 0))
B.box((0.22, 0.3, 0.22), (0.02, 0.06, 0.02), 'veg_green')
# the turntable (node), shoulder, elbow, claw (nodes)
wk.octy(YW, (X, 0.15, X), 0.2, 0.12, 'steel', top=True)
wk.octy(YW, (X, 0.27, X), 0.16, 0.03, 'steel_light', top=True)
YW.blk((X, 0.39, X), (0.2, 0.2, 0.2), 'arm_green', bev=0.02, tint=(0.75, 0.85, 0.75))
wk.octo(SH, (X - 0.1, 0.5, X), (X + 0.1, 0.5, X), 0.07, 'iron')
SH.blk((X, 0.76, X), (0.1, 0.5, 0.1), 'arm_green', bev=0.015)
SH.box((X, 0.76, X + 0.052), (0.06, 0.3, 0.01), 'yellow_steel')
wk.octo(EL, (X - 0.1, 1.025, X), (X + 0.1, 1.025, X), 0.075, 'iron')
EL.blk((X, 1.05, 0.27), (0.1, 0.1, 0.46), 'arm_green_l', bev=0.015)
EL.blk((X, 1.0, 0.525), (0.16, 0.08, 0.14), 'iron', bev=0.012)
for dx in (-0.065, 0.065):
    for dz in (-0.075, 0.075):
        CL.box((X + dx, 0.85, 0.525 + dz), (0.03, 0.18, 0.03), 'steel_light')
        CL.box((X + dx, 0.75, 0.525 + dz * 0.6), (0.03, 0.03, 0.06), 'steel_light')
# the antenna (blink node), status lamp
B.box((-0.375, 0.4, -0.375), (0.03, 0.7, 0.03), 'iron_light')
B.box((-0.375, 0.06, -0.375), (0.1, 0.04, 0.1), 'iron')
AN.box((-0.375, 0.775, -0.375), (0.06, 0.06, 0.06), 'glow_red')
wk.status_lamp(M, (-0.35, 0.15, 0.35))

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.5, base_dark=0.86, base_h=0.2, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
