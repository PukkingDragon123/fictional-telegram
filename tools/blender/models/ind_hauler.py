"""Auto-hauler dock (industry 1 x 1, industryModels.js buildHauler): a raised slate landing pad with a
hazard-striped border, a big yellow H, a charging post with a plug and a cyan beacon, green landing
lights at the four corners (node 'lights', blink while it runs), a little pile of delivered logs, and
the status lamp cage on the post (node 'statusLamp').

Model space (VF 0.05): pad -0.45..0.45, deck to 0.1; H at y 0.1..0.125; post x 0.3..0.45, z -0.4..-0.3
to 0.85; lights at (+-0.43, 0.125, +-0.43); lamp (0.37, 0.95, -0.35).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_hauler'
BUDGET_KB = 15
pt.MATS.setdefault('pad_slate', ('trim', 'lit', 0x5a5e6a))

M = pt.Model(ID, seed=569)
B = M.obj('body')
LI = M.obj('lights', pivot=(0, 0, 0), cast=False)

B.blk((0, 0.03, 0), (0.9, 0.06, 0.9), 'ink', bev=0.012, drop=('ny',))
for side in ('pz', 'nz', 'px', 'nx'):
    s = 0.452
    c = {'pz': (0, 0.03, s), 'nz': (0, 0.03, -s), 'px': (s, 0.03, 0), 'nx': (-s, 0.03, 0)}[side]
    wk.hazard(B, c, (0.86, 0.05), normal=side, n=8)
B.blk((0, 0.08, 0), (0.78, 0.04, 0.78), 'pad_slate', bev=0.01)
for x in (-0.175, 0.125):
    B.box((x, 0.105, -0.025), (0.1, 0.012, 0.4), 'hazard_y')
B.box((-0.025, 0.105, -0.025), (0.2, 0.012, 0.1), 'hazard_y')
B.blk((0.375, 0.45, -0.35), (0.14, 0.8, 0.12), 'steel_dark', bev=0.015, axis='y', drop=('ny',))
B.blk((0.29, 0.65, -0.35), (0.04, 0.1, 0.1), 'iron', bev=0.008)
B.beam((0.27, 0.62, -0.35), (0.2, 0.3, -0.25), 0.02, h=0.02, mat='rubber', bev=0.0)
B.box((0.375, 0.6, -0.285), (0.08, 0.1, 0.01), 'glow_blue')
B.box((0.375, 0.87, -0.35), (0.06, 0.04, 0.06), 'glow_blue')
for (x, z) in ((-0.43, -0.43), (0.43, -0.43), (-0.43, 0.43), (0.43, 0.43)):
    LI.box((x, 0.125, z), (0.05, 0.04, 0.05), 'glow_green')
for k in range(3):
    wk.octo(B, (-0.44 + k * 0.08, 0.1 + (k % 2) * 0.0, 0.48), (-0.44 + k * 0.08, 0.1, 0.6), 0.04, 'logs')
wk.octo(B, (-0.4, 0.17, 0.48), (-0.4, 0.17, 0.6), 0.04, 'logs')
wk.status_lamp(M, (0.37, 0.95, -0.35))

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.5, base_dark=0.88, base_h=0.15, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
