"""Vending machine (industry 1 x 1, industryModels.js buildVending): a chunky red cabinet with dark
red edges, a tall window of snack rows (world_snacks card), the lit SNAX header, a keypad with
coloured buttons and a brass coin slot, the dispenser flap, a paw logo on the side, a can that drops
into the flap (node 'can'), the window light (node 'panel', on while it runs), the status lamp.

Model space (VF 0.05): body x -0.35..0.35, z -0.3..0.25, y 0.05..1.75; window x -0.3..0.1, y 0.55..1.55;
header y 1.55..1.95; keypad x 0.1..0.3, y 0.9..1.45; flap x -0.3..0.2, y 0.15..0.45; can (-0.025,
0.325, 0.325); lamp (0.28, 1.5, 0.3).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_vending'
BUDGET_KB = 18
pt.MATS.setdefault('vend_red', ('trim', 'lit', 0xc8362c))
pt.MATS.setdefault('vend_red_d', ('trim', 'lit', 0x92241e))

M = pt.Model(ID, seed=589)
B = M.obj('body')
G = M.obj('glow', cast=False)
CAN = M.obj('can', pivot=(-0.025, 0.325, 0.325))
PN = M.obj('panel', pivot=(0, 0, 0), cast=False)
F = 0.25

wk.conc(B, -0.4, 0.4, -0.35, 0.35, tiles=(1, 1))
B.blk((0, 0.9, -0.025), (0.7, 1.7, 0.55), 'vend_red', bev=0.03, drop=('ny',))
for x in (-0.345, 0.345):
    B.box((x, 0.9, F - 0.005), (0.03, 1.7, 0.02), 'vend_red_d')
B.blk((0, 0.07, -0.025), (0.74, 0.06, 0.58), 'vend_red_d', bev=0.01)
B.box((-0.1, 1.05, F + 0.003), (0.44, 1.04, 0.01), 'steel_dark')
for y in (0.8, 1.3):
    B.card((-0.1, y, F + 0.01), (0.4, 0.49), 'world_snacks', normal=(0, 0, 1))
PN.box((-0.1, 0.565, F + 0.016), (0.4, 0.03, 0.01), 'glow_white')
B.blk((0.025, 1.76, F - 0.03), (0.8, 0.42, 0.06), 'vend_red_d', bev=0.012)
G.box((0.025, 1.76, F + 0.003), (0.72, 0.34, 0.01), 'lamp', tint=(1.0, 0.95, 0.75))
wk.sign(B, (0.025, 1.76, F + 0.012), 'world_snax', height=0.28)
B.box((0.2, 1.17, F + 0.005), (0.16, 0.52, 0.015), 'ink')
for r, m in enumerate(('glow_green', 'yellow_steel', 'glow_red')):
    for c in range(2):
        G.box((0.165 + c * 0.07, 1.02 + r * 0.1, F + 0.016), (0.04, 0.04, 0.01), m)
B.box((0.2, 1.32, F + 0.016), (0.08, 0.025, 0.01), 'brass')
B.box((-0.05, 0.3, F + 0.004), (0.46, 0.28, 0.012), 'ink')
B.blk((-0.05, 0.47, F + 0.01), (0.48, 0.04, 0.03), 'steel_light', bev=0.008)
for (x, y, s) in ((0.0, 0.0, 0.12), (-0.08, 0.1, 0.05), (0.0, 0.13, 0.05), (0.08, 0.1, 0.05)):
    B.box((0.352, 0.95 + y, -0.025 + x), (0.01, s * 0.8, s), 'paint_cream')
wk.octy(CAN, (-0.025, 0.24, 0.31), 0.045, 0.14, 'paint_blue', top=True)
wk.status_lamp(M, (0.28, 1.5, 0.3))

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.45, base_dark=0.88, base_h=0.2, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
