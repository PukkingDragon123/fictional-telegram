"""Assembly bench (industry 2 x 1, industryModels.js buildAssembly): a long fitter's bench of thick
planks on square legs with a low shelf of steel plates, a pegboard behind it with a hammer, a wrench
and a saw, a vice on the left, a half-built blue motor on its stand whose shaft and yellow fan spin
(node 'shaft', axle x), loose brass and copper gears, and a hazard-striped gantry with a green
enamel lamp hanging from it (node 'lamp', swings), plus the status lamp cage (node 'statusLamp').

Model space (VF 0.05): pad x -0.95..0.95, z -0.45..0.45; bench top 0.45..0.55, x -0.85..0.85, z
-0.2..0.3; board y 0.55..1.25 at z -0.25; motor axis y 0.825, z 0.05, x 0.05..0.4 (r 0.21); shaft
(0.475, 0.825, 0.05); gantry posts x +-0.8 at z 0.35 to 1.55; lamp (0.025, 1.525, 0.35); status lamp
(0.85, 0.6, 0.3).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_assembly'
BUDGET_KB = 32
pt.MATS.setdefault('enamel_green', ('trim', 'lit', 0x3a6a4a))
pt.MATS.setdefault('peg_board', ('wood', 'lit', 0xc4a274))

M = pt.Model(ID, seed=845)
B = M.obj('body')
SH = M.obj('shaft', pivot=(0.475, 0.825, 0.05))
LP = M.obj('lamp', pivot=(0.025, 1.525, 0.35))
rnd = M.rng

wk.conc(B, -0.95, 0.95, -0.45, 0.45, tiles=(3, 1))
# ------------------------------------------------------------------ the bench, legs, shelf with plates
for k in range(4):
    B.blk((-0.85 + (k + 0.5) * 0.425, 0.525, 0.05), (0.42, 0.06, 0.5), 'wood_honey', bev=0.01, tint=B.tint(0.06, (0.95, 0.85, 0.7)))
B.box((0, 0.47, 0.05), (1.7, 0.04, 0.46), 'wood_dark')
for x in (-0.78, 0.78):
    for z in (-0.13, 0.22):
        B.blk((x, 0.25, z), (0.07, 0.45, 0.07), 'wood_dark', bev=0.008, axis='y', drop=('ny',))
B.blk((0, 0.17, 0.05), (1.6, 0.03, 0.38), 'wood', bev=0.006, tint=(0.8, 0.66, 0.5))
for i in range(4):
    B.blk((-0.6 + i * 0.2, 0.22 + (i % 2) * 0.02, 0.05), (0.14, 0.06 + (i % 2) * 0.04, 0.24), 'steel_light' if i % 2 == 0 else 'steel', bev=0.006)
# ------------------------------------------------------------------ the pegboard: hammer, wrench, saw
B.blk((0, 0.9, -0.27), (1.7, 0.7, 0.05), 'peg_board', bev=0.01)
for x in (-0.6, -0.15, 0.3, 0.75):
    B.box((x, 0.9, -0.24), (0.025, 0.7, 0.012), 'wood_dark')
B.beam((-0.68, 0.68, -0.23), (-0.5, 1.08, -0.23), 0.03, h=0.02, mat='wood_deep', bev=0.0, up=(0, 0, 1))
B.blk((-0.52, 1.1, -0.225), (0.16, 0.07, 0.03), 'steel_dark', bev=0.006, rot=(0, 0, 25))
B.box((-0.25, 0.9, -0.23), (0.03, 0.44, 0.02), 'steel_light')
B.blk((-0.25, 1.12, -0.225), (0.11, 0.06, 0.025), 'steel_light', bev=0.006)
B.blk((0.27, 0.85, -0.235), (0.36, 0.09, 0.01), 'steel_light', bev=0.0)
for k in range(7):
    B.box((0.12 + k * 0.05, 0.8, -0.235), (0.025, 0.025, 0.012), 'steel_light', rot=(0, 0, 45))
B.blk((0.52, 0.85, -0.23), (0.11, 0.13, 0.03), 'wood_deep', bev=0.008)
# ------------------------------------------------------------------ the vice, loose gears
B.blk((-0.6, 0.62, 0.075), (0.26, 0.11, 0.18), 'iron', bev=0.012)
B.blk((-0.6, 0.72, 0.075), (0.2, 0.08, 0.16), 'iron_light', bev=0.01)
B.box((-0.6, 0.62, 0.21), (0.36, 0.025, 0.025), 'steel_light')
wk.gear(B, (-0.3, 0.57, 0.15), 0.12, 0.03, 'brass', axis='y', teeth=7)
wk.gear(B, (0.66, 0.57, 0.15), 0.09, 0.03, 'copper', axis='y', teeth=6)
# ------------------------------------------------------------------ the motor on its stand, the shaft + fan (node)
B.blk((0.225, 0.57, 0.05), (0.44, 0.04, 0.3), 'iron', bev=0.008)
B.blk((0.0, 0.8, 0.05), (0.09, 0.36, 0.16), 'steel_dark', bev=0.01)
wk.octo(B, (0.05, 0.825, 0.05), (0.4, 0.825, 0.05), 0.21, 'blue_steel', caps=(True, True))
for k in range(4):
    x = 0.1 + k * 0.08
    wk.octo(B, (x, 0.825, 0.05), (x + 0.025, 0.825, 0.05), 0.23, 'paint_blue', caps=(True, True), tint=(0.8, 0.9, 1.0))
wk.octo(SH, (0.4, 0.825, 0.05), (0.62, 0.825, 0.05), 0.035, 'steel_light')
for k in range(4):
    a = k * math.tau / 4
    SH.box((0.625, 0.825 + math.sin(a) * 0.08, 0.05 + math.cos(a) * 0.08), (0.02, 0.05, 0.13) if k % 2 == 0 else (0.02, 0.13, 0.05), 'yellow_steel',
           rot=(20 if k % 2 == 0 else 0, 0, 0))
SH.box((0.63, 0.825, 0.05), (0.03, 0.05, 0.05), 'iron')
# ------------------------------------------------------------------ the gantry, the hanging lamp (node), status lamp
for x in (-0.8, 0.8):
    B.blk((x, 0.775, 0.35), (0.08, 1.55, 0.08), 'iron', bev=0.01, axis='y', drop=('ny',))
B.blk((0, 1.55, 0.35), (1.7, 0.08, 0.08), 'yellow_steel', bev=0.01)
wk.hazard(B, (0, 1.55, 0.392), (1.6, 0.06), n=10)
LP.box((0.025, 1.38, 0.35), (0.02, 0.26, 0.02), 'iron_light')
LP.blk((0.025, 1.21, 0.35), (0.22, 0.08, 0.18), 'enamel_green', bev=0.015)
LP.box((0.025, 1.155, 0.35), (0.12, 0.03, 0.1), 'lamp')
wk.status_lamp(M, (0.85, 0.6, 0.3))
wk.tufts(B, [(-0.92, 0.42), (0.93, -0.4)], cards=('fern_a', 'flowers_b'), s=0.6)

M.bake_opts = dict(ao_dist=0.3, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.25, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
