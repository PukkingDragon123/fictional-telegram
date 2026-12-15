"""Solar panel (power 1 x 1, powerModels.js buildSolar): a concrete pad, a steel post with a cream
junction box, the panel (node 'panel', tilts a touch with the sun): a chunky silver frame round dark
blue cells in a silver grid (world_solar card), tilted like the voxel one (front edge up); a glint
that sweeps the glass in sunshine (node 'shine'); the status lamp cage on the junction box.

Model space (VF 0.05): post x / z -0.05..0.05, 0.05..0.5; panel pivot (0, 0.525, 0): 0.9 wide (x), its
plane rising from (z -0.27, y 0.31) to (z 0.27, y 0.74) (38.5 deg); shine (0.025, 0.625, 0.125);
lamp (0.06, 0.3, 0.16).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'pw_solar'
BUDGET_KB = 15

M = pt.Model(ID, seed=22)
B = M.obj('body')
PN = M.obj('panel', pivot=(0, 0.525, 0))
SH = M.obj('shine', pivot=(0.025, 0.625, 0.125), cast=False)
ANG = 38.5

wk.conc(B, -0.4, 0.4, -0.4, 0.4, tiles=(1, 1))
B.blk((0, 0.28, 0), (0.1, 0.46, 0.1), 'steel_dark', bev=0.01, axis='y', drop=('ny',))
B.blk((0, 0.2, 0.1), (0.3, 0.2, 0.1), 'paint_cream', bev=0.012)
B.box((0, 0.2, 0.152), (0.2, 0.06, 0.01), 'paint_grey')
B.blk((0, 0.48, 0), (0.18, 0.06, 0.12), 'steel_dark', bev=0.01)
L = 0.7
PN.blk((0, 0.525, 0), (0.94, 0.05, L + 0.04), 'steel_light', bev=0.012, rot=(-ANG, 0, 0))
n = (0, math.cos(math.radians(ANG)), -math.sin(math.radians(ANG)))
c = (0, 0.525 + n[1] * 0.028, n[2] * 0.028)
PN.card(c, (0.86, L - 0.04), 'world_solar', normal=n, up=(0, math.sin(math.radians(ANG)), math.cos(math.radians(ANG))))
PN.box((0, 0.525 - 0.03, 0), (0.7, 0.03, 0.4), 'steel_dark', rot=(-ANG, 0, 0))
SH.box((0.025, 0.625 + 0.035, 0.125 - 0.03), (0.06, 0.012, 0.18), 'glow_white', rot=(-ANG, 0, 0))
wk.status_lamp(M, (0.06, 0.3, 0.16), s=0.08)

M.bake_opts = dict(ao_dist=0.2, ao_rays=20, ao_strength=0.45, base_dark=0.88, base_h=0.15, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
