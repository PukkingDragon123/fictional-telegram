"""Conveyor belt (industry 1 x 1, industryModels.js buildBelt): a steel frame on four iron legs, a black
rubber belt between two hazard-striped rails, chunky end rollers, grey slats that travel (node 'tread',
slides along z), and yellow chevrons on the front rail ends. Front = +z = the way items travel.

Model space (VF 0.05): rails x -0.45..-0.4 / 0.4..0.45 at y 0.2..0.3, belt top 0.2 (slats to 0.25),
z -0.5..0.5; legs y 0..0.2. Items ride at the voxel height, so the belt top stays at 0.2..0.25.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_belt'
BUDGET_KB = 15

M = pt.Model(ID, seed=447)
B = M.obj('body')
TR = M.obj('tread', pivot=(0, 0, 0))

for x in (-0.425, 0.425):
    B.blk((x, 0.225, 0.0), (0.05, 0.05, 1.0), 'steel_dark', bev=0.008)
    wk.hazard(B, (x + (0.026 if x > 0 else -0.026), 0.275, 0.0), (1.0, 0.05), normal='px', n=10)
    B.box((x, 0.275, 0.0), (0.05, 0.05, 1.0), 'ink')
    for z in (-0.4, 0.375):
        B.box((x, 0.1, z), (0.05, 0.2, 0.05), 'iron')
        B.box((x, 0.01, z), (0.08, 0.02, 0.08), 'iron')
    for z in (0.425, 0.475):
        B.box((x, 0.325, z), (0.05, 0.05, 0.05), 'hazard_y')
B.box((0, 0.175, 0.0), (0.8, 0.05, 1.0), 'rubber')
for z in (-0.475, 0.475):
    wk.octo(B, (-0.4, 0.15, z), (0.4, 0.15, z), 0.045, 'steel_light')
for z in (-0.4, 0.0, 0.4):
    B.box((0, 0.13, z), (0.84, 0.03, 0.04), 'steel_dark')
for k in range(5):
    z = -0.5 + 0.025 + k * 0.2
    TR.box((0, 0.225, z), (0.66, 0.05, 0.05), 'paint_grey', tint=(0.55, 0.55, 0.6))
    for x in (-0.345, 0.345):
        TR.box((x, 0.225, z), (0.03, 0.05, 0.05), 'rubber')

M.bake_opts = dict(ao_dist=0.2, ao_rays=20, ao_strength=0.45, base_dark=0.88, base_h=0.15, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
