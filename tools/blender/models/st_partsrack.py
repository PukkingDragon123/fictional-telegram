"""Parts rack (storage 1 x 1, storageModels.js buildRack): steel angle-iron shelving, three shelves with
yellow safety lips (the live stacks land on them: setContents keeps building those), X bracing on the
back and sides, a top cap with a label plate, a clipboard on the right post, a red toolbox under the
bottom shelf.

Model space (VF 0.05): posts at x +-0.375, z +-0.275, 0.05..1.25; shelf tops 0.25 / 0.6 / 0.95; cap
1.25..1.3; spots at x -0.2 / 0.18 on each shelf.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'st_partsrack'
BUDGET_KB = 15
pt.MATS.setdefault('rack_blue', ('metal', 'lit', 0x4a6aa8))

M = pt.Model(ID, seed=301)
B = M.obj('body')
rnd = M.rng
PX, PZ = 0.375, 0.275

wk.conc(B, -0.45, 0.45, -0.45, 0.45, tiles=(1, 1))
for x in (-PX, PX):
    for z in (-PZ, PZ):
        sx, sz = (1 if x > 0 else -1), (1 if z > 0 else -1)
        B.box((x + sx * 0.012, 0.66, z), (0.022, 1.22, 0.05), 'rack_blue', tint=B.tint(0.03))
        B.box((x, 0.66, z + sz * 0.012), (0.05, 1.22, 0.022), 'rack_blue', tint=B.tint(0.03))
        B.box((x, 0.06, z), (0.08, 0.02, 0.08), 'steel_dark')
        for y in (0.4, 0.75, 1.1):
            B.box((x + sx * 0.024, y, z), (0.004, 0.02, 0.02), 'ink')
for y in (0.25, 0.6, 0.95):
    B.blk((0, y - 0.015, 0), (0.78, 0.03, 0.58), 'steel', bev=0.004, tint=B.tint(0.04))
    for z in (-PZ - 0.01, PZ + 0.01):
        B.box((0, y - 0.01, z), (0.8, 0.045, 0.02), 'hazard_y', tint=B.tint(0.03))
B.blk((0, 1.275, 0), (0.82, 0.05, 0.62), 'steel_light', bev=0.006)
for (ya, yb) in ((0.08, 0.25), (0.25, 0.6), (0.6, 0.95), (0.95, 1.25)):
    for (a, b) in (((-PX, ya), (PX, yb)), ((PX, ya), (-PX, yb))):
        B.beam((a[0], a[1], -PZ - 0.02), (b[0], b[1], -PZ - 0.02), 0.018, h=0.008, mat='steel_dark')
for x in (-PX - 0.02, PX + 0.02):
    for (ya, yb) in ((0.08, 0.6), (0.6, 1.25)):
        B.beam((x, ya, -PZ), (x, yb, PZ), 0.018, h=0.008, mat='steel_dark', up=(1, 0, 0))
        B.beam((x, ya, PZ), (x, yb, -PZ), 0.018, h=0.008, mat='steel_dark', up=(1, 0, 0))
# the label plate, the clipboard
B.blk((0, 1.175, PZ + 0.03), (0.3, 0.12, 0.012), 'paint_cream', bev=0.003)
for (x, w) in ((-0.08, 0.1), (0.05, 0.12), (-0.03, 0.18)):
    B.box((x, 1.19 if w < 0.15 else 1.155, PZ + 0.038), (w, 0.018, 0.004), 'ink')
B.box((PX + 0.035, 0.55, 0.0), (0.012, 0.3, 0.24), 'wood_honey')
B.box((PX + 0.043, 0.53, 0.0), (0.006, 0.24, 0.2), 'paint_white')
for k in range(4):
    B.box((PX + 0.047, 0.6 - k * 0.045, 0.0), (0.004, 0.012, 0.14 - (k % 2) * 0.04), 'ink')
B.box((PX + 0.047, 0.69, 0.0), (0.012, 0.03, 0.08), 'steel_light')
# the toolbox under the bottom shelf
B.blk((0.12, 0.11, 0.02), (0.3, 0.12, 0.16), 'red_steel', bev=0.012, rot=(0, -8, 0))
B.box((0.12, 0.175, 0.02), (0.3, 0.012, 0.162), 'red_steel', rot=(0, -8, 0), tint=(0.75, 0.75, 0.75))
B.box((-0.18, 0.1, 0.05), (0.16, 0.1, 0.14), 'wood_honey', rot=(0, 12, 0))

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.1, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
