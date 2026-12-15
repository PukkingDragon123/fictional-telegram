"""Air scrubber (industry 1 x 1, industryModels.js buildScrubber): a white cabinet with grey seams and a
dark green top band, louvres down both sides, a big octagon front fan behind a grille (node 'fan', spins
on z), a green leaf logo and the AIR plate, a round exhaust on top with a second fan (node 'fan2', spins
on y) and puffs of clean air (node 'puff', rise while it runs), and the status lamp cage.

Model space (VF 0.05): body x -0.4..0.4, z -0.35..0.3, y 0.05..1.55; fan (0, 0.9, 0.225) r 0.31,
ring r 0.37 at z 0.3; exhaust centre (0, -0.025) r 0.2, 1.55..1.7; fan2 (0.025, 1.675, -0.025); puff
(0.025, 1.825, -0.025); lamp (0.32, 1.45, 0.3).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_scrubber'
BUDGET_KB = 20
pt.MATS.setdefault('panel_white', ('trim', 'lit', 0xeceae2))
pt.MATS.setdefault('band_green', ('trim', 'lit', 0x2e7a34))
pt.MATS.setdefault('louvre', ('trim', 'lit', 0x9aa49a))

M = pt.Model(ID, seed=630)
B = M.obj('body')
FN = M.obj('fan', pivot=(0, 0.9, 0.225))
F2 = M.obj('fan2', pivot=(0.025, 1.675, -0.025))
PF = M.obj('puff', pivot=(0.025, 1.825, -0.025), cast=False)
FZ = 0.3

wk.conc(B, -0.45, 0.45, -0.4, 0.4, tiles=(1, 1))
B.blk((0, 0.75, -0.025), (0.8, 1.4, 0.65), 'panel_white', bev=0.025, drop=('ny',))
B.blk((0, 1.5, -0.025), (0.82, 0.12, 0.67), 'band_green', bev=0.015)
B.blk((0, 0.07, -0.025), (0.84, 0.05, 0.69), 'louvre', bev=0.01)
for y in (0.4, 0.8, 1.2):
    B.box((0, y, FZ + 0.002), (0.8, 0.012, 0.01), 'louvre')
for x in (-0.405, 0.405):
    for k in range(7):
        B.blk((x, 0.25 + k * 0.15, -0.025), (0.03, 0.04, 0.46), 'louvre', bev=0.006, rot=(0, 0, 25 if x > 0 else -25))
wk.octo(B, (0, 0.9, FZ - 0.01), (0, 0.9, FZ + 0.03), 0.37, 'band_green', caps=(False, True))
wk.octo(B, (0, 0.9, FZ - 0.08), (0, 0.9, FZ + 0.035), 0.32, 'ink', caps=(True, False))
for k in range(-3, 4):
    y = 0.9 + k * 0.08
    w = 2 * math.sqrt(max(0.0, 0.31 ** 2 - (k * 0.08) ** 2))
    B.box((0, y, FZ + 0.045), (w, 0.015, 0.012), 'louvre')
wk.octo(FN, (0, 0.9, 0.2), (0, 0.9, 0.25), 0.06, 'iron')
for k in range(4):
    a = k * 90 + 20
    r = math.radians(a)
    FN.box((math.cos(r) * 0.16, 0.9 + math.sin(r) * 0.16, 0.225), (0.24, 0.08, 0.015), 'steel_light', rot=(0, 18, a))
for (x, y) in ((0, 0), (0.025, 0.025), (-0.025, 0.025), (0, 0.025), (0, 0.05), (0.025, 0.05), (0, 0.075), (-0.025, 0.075)):
    B.box((-0.2 + x, 0.2 + y, FZ + 0.006), (0.025, 0.025, 0.01), 'arm_green' if 'arm_green' in pt.MATS else 'green')
w, h = wk.sign(B, (0.1, 0.26, FZ + 0.012), 'world_air', height=0.12)
wk.octy(B, (0, 1.56, -0.025), 0.2, 0.14, 'steel_dark', top=False)
wk.octy(B, (0, 1.6, -0.025), 0.17, 0.01, 'ink', top=True)
for k in range(2):
    F2.box((0.025, 1.675, -0.025), (0.3, 0.02, 0.06) if k == 0 else (0.06, 0.02, 0.3), 'steel_light', rot=(0, 15, 0))
F2.box((0.025, 1.68, -0.025), (0.05, 0.04, 0.05), 'iron')
for (x, y, z, s) in ((0.025, 1.825, -0.025, 0.07), (-0.075, 1.875, 0.025, 0.05), (0.075, 1.925, -0.075, 0.06), (-0.025, 1.975, -0.025, 0.045)):
    PF.box((x, y, z), (s, s, s), 'paint_white', tint=(0.92, 1.0, 0.95))
wk.status_lamp(M, (0.32, 1.45, 0.3))

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.45, base_dark=0.88, base_h=0.2, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
