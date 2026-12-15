"""Power pole (power 1 x 1, powerModels.js buildPole): a ring of foot stones, a tarred timber pole with
dark bands, a crossarm with knee braces and teal glass insulators, a yellow danger sign, a lamp arm
with an enamel shade and its bulb (node 'lamp', lit at night when live), a spark at the insulators
(node 'spark', flickers).

Model space (VF 0.05): pole x / z -0.05..0.05 to 1.8; crossarm y 1.6..1.7, x -0.35..0.35; insulators
x -0.275 / 0.275, 1.7..1.9; lamp (0, 1.325, 0.2); spark (0.275, 1.925, 0).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'pw_pole'
BUDGET_KB = 15
pt.MATS.setdefault('insul', ('trim', 'lit', 0x5ab09a))

M = pt.Model(ID, seed=155)
B = M.obj('body')
LP = M.obj('lamp', pivot=(0, 1.325, 0.2), cast=False)
SP = M.obj('spark', pivot=(0.275, 1.925, 0), cast=False)
rnd = M.rng

for i in range(6):
    a = i * math.tau / 6 + 0.3
    B.blk((math.cos(a) * 0.15, 0.04, math.sin(a) * 0.15), (0.11, 0.08, 0.1), 'stone', bev=0.02, rot=(0, rnd.uniform(0, 90), 0), drop=('ny',), tint=B.tint(0.08))
B.blk((0, 0.9, 0), (0.1, 1.8, 0.1), 'logs', bev=0.012, axis='y', drop=('ny',), tint=(0.72, 0.55, 0.42))
for y in (0.35, 0.7, 1.05):
    B.box((0, y, 0), (0.11, 0.03, 0.11), 'wood_deep')
B.blk((0, 1.65, 0), (0.72, 0.08, 0.07), 'wood_honey', bev=0.01)
for s in (-1, 1):
    B.beam((s * 0.25, 1.6, 0), (s * 0.03, 1.36, 0), 0.04, h=0.04, mat='wood_deep', bev=0.0)
for x in (-0.275, 0.275):
    B.box((x, 1.72, 0), (0.025, 0.06, 0.025), 'iron')
    wk.octy(B, (x, 1.75, 0), 0.045, 0.06, 'insul', top=True, bottom=True)
    wk.octy(B, (x, 1.81, 0), 0.03, 0.05, 'insul', top=True)
B.blk((0, 1.0, 0.065), (0.2, 0.17, 0.02), 'hazard_y', bev=0.006)
for (x, y) in ((0.015, 1.05), (-0.01, 1.0), (0.015, 0.95)):
    B.box((x, y, 0.078), (0.05, 0.04, 0.006), 'ink', rot=(0, 0, 30))
B.box((0, 1.47, 0.11), (0.03, 0.03, 0.18), 'iron')
B.blk((0, 1.4, 0.2), (0.18, 0.08, 0.14), 'enamel_green' if 'enamel_green' in pt.MATS else 'green', bev=0.012)
LP.box((0, 1.335, 0.2), (0.1, 0.04, 0.08), 'lamp')
for (x, y) in ((0.275, 1.925), (0.24, 1.96), (0.31, 1.96), (-0.275, 1.925), (-0.31, 1.96)):
    SP.box((x, y, 0), (0.035, 0.035, 0.035), 'glow_blue')

M.bake_opts = dict(ao_dist=0.2, ao_rays=20, ao_strength=0.45, base_dark=0.88, base_h=0.15, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
