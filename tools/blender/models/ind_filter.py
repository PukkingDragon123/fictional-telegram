"""Water filter (industry 1 x 1 in the water, industryModels.js buildFilter): four timber pilings
(node 'pilings', stretched to the water depth), a floating plank pontoon with white floats (node
'float', set at the water line), a ribbed blue tank with a lit gauge and a white label, a grey pump
with a pipe down into the water and a brass impeller (node 'imp', spins on x), the outlet spout, and
a charcoal sack.

Model space (VF 0.05): pilings at x / z +-0.325, 0..1.0 tall at scale 1 (scale.y = depth + 0.05); float
deck at y 0 (water line) x / z -0.45..0.45; tank centre (-0.15, -0.1) r 0.22 to 0.7; pump x 0.1..0.4,
z -0.3..0; imp (0.425, 0.175, -0.175); spout x 0, z 0.2..0.5.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_filter'
BUDGET_KB = 20
pt.MATS.setdefault('tank_blue', ('trim', 'lit', 0x3c78c8))
pt.MATS.setdefault('tank_blue_d', ('trim', 'lit', 0x2a5a9a))

M = pt.Model(ID, seed=671)
PL = M.obj('pilings', pivot=(0, 0, 0))
FL = M.obj('float', pivot=(0, 0, 0))
IM = M.obj('imp', pivot=(0.425, 0.175, -0.175))
rnd = M.rng

for x in (-0.325, 0.325):
    for z in (-0.325, 0.325):
        PL.blk((x, 0.5, z), (0.07, 1.0, 0.07), 'wood_deep', bev=0.01, axis='y', drop=('ny', 'py'))
for k in range(6):
    FL.blk((-0.45 + (k + 0.5) * 0.15, 0.025, 0), (0.14, 0.05, 0.9), 'wood_honey', bev=0.008, tint=FL.tint(0.08, (0.95, 0.85, 0.7)))
for z in (-0.4, 0.4):
    FL.box((0, 0.06, z), (0.9, 0.025, 0.04), 'wood_deep')
    wk.octo(FL, (-0.45, -0.02, z), (0.45, -0.02, z), 0.06, 'paint_white')
wk.octy(FL, (-0.15, 0.05, -0.1), 0.22, 0.62, 'tank_blue', top=False)
for y in (0.2, 0.4, 0.6):
    wk.octy(FL, (-0.15, y, -0.1), 0.23, 0.03, 'tank_blue_d', top=True, bottom=True)
wk.octy(FL, (-0.15, 0.67, -0.1), 0.2, 0.05, 'tank_blue_d', top=True)
FL.box((-0.15, 0.32, 0.115), (0.14, 0.12, 0.01), 'paint_white')
FL.box((-0.15, 0.3, 0.12), (0.08, 0.02, 0.01), 'tank_blue_d')
FL.box((-0.18, 0.48, 0.115), (0.06, 0.06, 0.01), 'glow_blue')
FL.blk((0.25, 0.17, -0.15), (0.3, 0.24, 0.26), 'steel_dark', bev=0.015)
FL.blk((0.25, 0.32, -0.15), (0.2, 0.08, 0.18), 'steel', bev=0.01)
FL.box((0.225, 0.05, -0.375), (0.08, 0.55, 0.06), 'iron_light')
FL.box((0.225, 0.29, -0.3), (0.08, 0.06, 0.12), 'iron_light')
wk.wheel8(IM, (0.425, 0.175, -0.175), 0.13, 0.04, 'brass', axis='x', spokes=4, rim=0.03, hub=0.03)
FL.box((-0.0, 0.2, 0.35), (0.08, 0.06, 0.3), 'steel_light')
FL.blk((0.27, 0.15, 0.27), (0.22, 0.2, 0.22), 'coal', bev=0.03, rot=(0, 15, 0), tint=(1.2, 1.2, 1.2))
FL.box((0.27, 0.27, 0.27), (0.1, 0.04, 0.1), 'coal', tint=(1.5, 1.5, 1.5))

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.1, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
