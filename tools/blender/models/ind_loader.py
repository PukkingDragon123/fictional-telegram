"""Supply chute (industry 1 x 1, industryModels.js buildLoader): a stepped octagon steel hopper on four
iron legs, heaped with coal and copper ore, a spout down to the front where the belt starts, a yellow
board with a black down-arrow, a crate by the legs, glints of ore that jiggle while it runs (node
'shake'), and the status lamp cage (node 'statusLamp').

Model space (VF 0.05): pad -0.45..0.45; legs at x -0.33 / 0.33, z -0.33 / 0.13 to 0.65; hopper centre
(-0.025, -0.1), y 0.6..1.15, r 0.15 -> 0.46; spout x -0.15..0.15, y 0.1..0.35, z 0.1..0.45; shake
(0, 0.6, -0.12); lamp (0.32, 0.95, 0.15).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_loader'
BUDGET_KB = 22

M = pt.Model(ID, seed=464)
B = M.obj('body')
SK = M.obj('shake', pivot=(0, 0.6, -0.12), cast=False)
rnd = M.rng
HX, HZ = -0.025, -0.1

wk.conc(B, -0.45, 0.45, -0.45, 0.45, tiles=(1, 1))
for x in (-0.33, 0.33):
    for z in (-0.33, 0.13):
        B.blk((x, 0.35, z), (0.06, 0.6, 0.06), 'iron', bev=0.008, axis='y', drop=('ny',))
B.beam((-0.33, 0.3, -0.33), (0.33, 0.3, -0.33), 0.04, h=0.04, mat='iron', bev=0.0)
for k, (r0, r1, y0, y1) in enumerate(((0.15, 0.22, 0.6, 0.72), (0.24, 0.33, 0.72, 0.86), (0.35, 0.44, 0.86, 1.02), (0.46, 0.46, 1.02, 1.12))):
    B.lathe((HX, y0, HZ), [(r0, 0.0), (r1, y1 - y0), (r1 - 0.03, y1 - y0)], 'steel' if k % 2 else 'steel_light', sides=8, phase=22.5,
            close_bottom=(k == 0), tint=B.tint(0.03))
wk.octy(B, (HX, 1.11, HZ), 0.47, 0.04, 'steel_dark', top=False, bottom=True)
for k in range(14):
    a, rr = rnd.uniform(0, math.tau), rnd.uniform(0, 0.36)
    m = 'copper' if k % 5 == 0 else ('stone_dark' if k % 3 == 0 else 'coal')
    B.blk((HX + math.cos(a) * rr, 1.09 + (0.36 - rr) * 0.25, HZ + math.sin(a) * rr), (0.1, 0.08, 0.09), m, bev=0.018,
          rot=(rnd.uniform(-20, 20), rnd.uniform(0, 90), rnd.uniform(-20, 20)))
B.blk((0.0, 0.47, 0.2), (0.3, 0.24, 0.2), 'steel_dark', bev=0.012)
B.beam((0.0, 0.38, 0.25), (0.0, 0.18, 0.42), 0.22, h=0.05, mat='steel_dark', bev=0.008)
B.blk((0.0, 0.83, 0.17), (0.48, 0.32, 0.025), 'hazard_y', bev=0.008)
B.box((0.0, 0.88, 0.185), (0.08, 0.14, 0.01), 'ink')
B.box((0.0, 0.78, 0.185), (0.2, 0.06, 0.01), 'ink')
B.box((0.0, 0.73, 0.185), (0.08, 0.05, 0.01), 'ink', rot=(0, 0, 45))
B.blk((-0.32, 0.17, 0.3), (0.24, 0.24, 0.24), 'wood', bev=0.012, tint=(0.85, 0.72, 0.58), rot=(0, 8, 0))
for (x, y, z) in ((-0.05, 1.18, -0.15), (0.04, 1.22, -0.08), (-0.1, 1.2, -0.02)):
    SK.box((x, y, z), (0.035, 0.035, 0.035), 'glow_white')
wk.status_lamp(M, (0.32, 0.95, 0.15))
B.box((0.32, 0.8, 0.15), (0.025, 0.2, 0.025), 'iron')

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.5, base_dark=0.86, base_h=0.2, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
