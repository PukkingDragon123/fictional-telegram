"""Wind turbine (power 1 x 1, powerModels.js buildWind): a concrete pad and steel footing, a tall
tapered octagon tower in white with grey seams and a red band, a little blue door, the nacelle with a
louvred back, and the rotor (node 'rotor', spins on z): a red octagon nose and three long white blades
with red tips.

Model space (VF 0.05): tower centre (0, 0), r 0.16 -> 0.09, 0.15..2.95, red band 2.5..2.65; nacelle x
-0.15..0.15, y 2.95..3.2, z -0.3..0.2; rotor (0, 3.075, 0.25), blades 1.1 long at z 0.25..0.3, the
first at 0.3 rad; lamp (0.05, 0.3, 0.2).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'pw_wind'
BUDGET_KB = 20

M = pt.Model(ID, seed=85)
B = M.obj('body')
RT = M.obj('rotor', pivot=(0, 3.075, 0.25))
RX, RY, RZ = 0, 3.075, 0.25

wk.conc(B, -0.4, 0.4, -0.4, 0.4, tiles=(1, 1))
B.blk((0, 0.1, 0), (0.5, 0.1, 0.5), 'steel_dark', bev=0.015)
segs = ((0.15, 0.7, 'paint_white'), (0.7, 1.3, 'paint_white'), (1.3, 1.9, 'paint_white'), (1.9, 2.5, 'paint_white'), (2.5, 2.65, 'paint_red'),
        (2.65, 2.95, 'paint_white'))
for (y0, y1, m) in segs:
    r0 = 0.16 - (y0 / 2.95) * 0.07
    r1 = 0.16 - (y1 / 2.95) * 0.07
    wk.octy(B, (0, y0, 0), r0, y1 - y0 - 0.006, m, top=True, r_top=r1)
B.blk((-0.05, 0.27, 0.15), (0.12, 0.26, 0.03), 'paint_blue', bev=0.008)
B.box((0.0, 0.28, 0.168), (0.02, 0.02, 0.01), 'brass')
B.blk((0, 3.075, -0.05), (0.3, 0.26, 0.5), 'paint_white', bev=0.04)
B.blk((0, 3.215, -0.08), (0.2, 0.04, 0.36), 'paint_grey', bev=0.01)
for k in range(3):
    B.box((0, 3.0 + k * 0.05, -0.305), (0.2, 0.02, 0.012), 'steel_light')
wk.octo(RT, (RX, RY, 0.2), (RX, RY, 0.34), 0.09, 'paint_red', r1=0.05)
for b in range(3):
    a = b * math.tau / 3 + 0.3
    d = (math.cos(a), math.sin(a))
    p0 = (RX + d[0] * 0.08, RY + d[1] * 0.08, 0.275)
    p1 = (RX + d[0] * 0.95, RY + d[1] * 0.95, 0.275)
    p2 = (RX + d[0] * 1.12, RY + d[1] * 1.12, 0.275)
    RT.beam(p0, p1, 0.1, h=0.035, mat='paint_white', bev=0.01, up=(0, 0, 1))
    RT.beam(p1, p2, 0.07, h=0.03, mat='paint_red', bev=0.008, up=(0, 0, 1))
wk.status_lamp(M, (0.05, 0.3, 0.2), s=0.08)

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.15, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
