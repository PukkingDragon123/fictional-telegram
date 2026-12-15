"""Ore shed (storage 2 x 2, miningModels.js oreshed): a fieldstone back wall with proud stones, plank
side walls, timber corner posts and a header beam, a corrugated tin lean-to roof falling to the front
(galvanised sheets with a rusty one and a green patch sheet: the three voxel roof variants in one),
the ORE SHED board standing on the roof, three plank ore bins on the packed gravel (the live ore heaps
land in them: setContents keeps building those), a lantern on the left post, a pick and a shovel on
the back wall.

Model space (VC 0.1): yard x -1.0..1.0, z -0.9..0.9, top 0.1; back wall z -0.9..-0.8 up to 1.5; side walls
x +-0.8..0.9, z -0.8..-0.1; posts at z 0.5..0.6; roof 1.6 at z -1.0 down to 1.1 at z 0.8; bins centred x
-0.5 / 0.1 / 0.7, z -0.4..0.5, 0.1..0.4; lantern (-0.9, 0.85, 0.55); drop point (0, 1.0).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'oreshed'
BUDGET_KB = 38
pt.MATS.setdefault('tin', ('metal', 'lit', 0xa8aeb0))
pt.MATS.setdefault('tin_light', ('metal', 'lit', 0xc4c8c8))
pt.MATS.setdefault('tin_rust', ('metal', 'lit', 0xb05a3a))
pt.MATS.setdefault('tin_green', ('metal', 'lit', 0x5a8a6a))
pt.MATS.setdefault('gravel', ('rock', 'lit', 0xa8a296))
pt.MATS.setdefault('bin_plank', ('boards', 'lit', 0xc09060))

M = pt.Model(ID, seed=644)
B = M.obj('body')
G = M.obj('glow', cast=False)
rnd = M.rng
X0, X1, Z0, Z1 = -0.9, 0.9, -0.9, 0.6


def roof_y(z):  # the roof's top surface
    return 1.6 - (z + 1.0) / 1.8 * 0.5


# ------------------------------------------------------------------ the yard
wk.slab_base(B, -1.0, 1.0, -0.92, 0.92, h=0.1, mat='gravel', n=(3, 2))
for (x, z, s) in ((-0.95, 0.75, 0.06), (0.9, 0.8, 0.05), (0.35, 0.82, 0.04), (-0.4, 0.85, 0.05)):
    B.blk((x, 0.1 + s * 0.3, z), (s, s * 0.7, s * 0.9), 'stone', bev=0.01, rot=(0, rnd.uniform(0, 90), 0), tint=B.tint(0.06))

# ------------------------------------------------------------------ the walls and the frame
B.blk((0, 0.8, Z0 + 0.05), (X1 - X0, 1.4, 0.1), 'stone', bev=0.01, tint=(0.85, 0.85, 0.88))
for row in range(6):
    y = 0.2 + row * 0.22
    off = 0.11 if row % 2 else 0.0
    for k in range(6):
        x = X0 + 0.17 + off + k * 0.3
        if x > X1 - 0.12:
            continue
        w = rnd.uniform(0.2, 0.27)
        B.blk((x, y, Z0 + 0.1), (w, rnd.uniform(0.15, 0.19), 0.03), 'stone', bev=0.012, rot=(0, 0, rnd.uniform(-5, 5)), tint=B.tint(0.09))
for x, sgn in ((X1 - 0.05, 1), (X0 + 0.05, -1)):
    pts = [(x, 0.1, -0.1), (x, 0.1, Z0 + 0.1), (x, roof_y(Z0 + 0.1) - 0.07, Z0 + 0.1), (x, roof_y(-0.1) - 0.07, -0.1)]
    B.poly(pts if sgn > 0 else pts[::-1], 'bin_plank', thick=0.1, uv_rot90=True, tint=B.tint(0.04, (0.9, 0.8, 0.7)))
    for z in (-0.7, -0.5, -0.3):
        B.box((x + sgn * 0.052, (0.1 + roof_y(z) - 0.08) / 2, z), (0.012, roof_y(z) - 0.18, 0.03), 'wood_deep')
    for z in (-0.1, Z1 - 0.05):
        top = roof_y(z) - 0.05
        B.blk((x, (0.1 + top) / 2, z), (0.1, top - 0.1, 0.1), 'wood_deep', bev=0.012, tint=B.tint(0.06))
    B.beam((x, 0.15, Z1 - 0.1), (x, 0.62, -0.06), 0.05, h=0.04, mat='wood', bev=0.006)
B.blk((0, roof_y(Z1 - 0.05) - 0.08, Z1 - 0.05), (X1 - X0 + 0.04, 0.07, 0.08), 'wood_deep', bev=0.01)
B.blk((0, roof_y(-0.1) - 0.08, -0.1), (X1 - X0 + 0.04, 0.06, 0.06), 'wood_deep', bev=0.01)

# ------------------------------------------------------------------ the tin roof (falls to the front)
RZ0, RZ1, RX0, RX1 = -1.02, 0.82, -1.03, 1.03
L = math.hypot(RZ1 - RZ0, 0.51)
ang = math.degrees(math.atan2(0.51, RZ1 - RZ0))
yc = roof_y((RZ0 + RZ1) / 2) - 0.02
SHEETS = ['tin', 'tin', 'tin_rust', 'tin', 'tin', 'tin', 'tin_green', 'tin']
sw = (RX1 - RX0) / len(SHEETS)
for i, m in enumerate(SHEETS):
    x = RX0 + sw * (i + 0.5)
    B.box((x, yc + (0.006 if i % 2 else 0.0), (RZ0 + RZ1) / 2), (sw + 0.01, 0.03, L), m, rot=(ang, 0, 0), tint=B.tint(0.04))
    for r in (-0.3, 0.0, 0.3):
        B.box((x + r * sw, yc + 0.02, (RZ0 + RZ1) / 2), (0.03, 0.02, L + 0.004), 'tin_light' if m == 'tin' else m, rot=(ang, 0, 0),
              tint=(1.08, 1.08, 1.08))
for z in (-0.55, 0.15):
    for x in (RX0 + 0.15, -0.3, 0.3, RX1 - 0.15):
        B.box((x, roof_y(z) + 0.012, z), (0.02, 0.02, 0.02), 'iron')
B.box((0, roof_y(RZ1) - 0.02, RZ1 + 0.005), (RX1 - RX0, 0.035, 0.03), 'tin_light', rot=(ang, 0, 0))
# the ORE SHED board on the roof
SY = roof_y(-0.72) + 0.2
for x in (-0.55, 0.55):
    B.box((x, roof_y(-0.72) + 0.06, -0.73), (0.05, 0.16, 0.05), 'wood_deep')
B.blk((0, SY + 0.05, -0.72), (1.25, 0.3, 0.04), 'wood_deep', bev=0.008)
wk.sign(B, (0, SY + 0.05, -0.697), 'world_oreshed', height=0.26)

# ------------------------------------------------------------------ the three bins
for bx in (-0.8, -0.2, 0.4):
    for x in (bx + 0.05, bx + 0.55):
        B.blk((x, 0.25, 0.05), (0.08, 0.3, 0.9), 'bin_plank', bev=0.008, tint=B.tint(0.05, (0.85, 0.75, 0.62)))
    B.blk((bx + 0.3, 0.24, 0.45), (0.5, 0.28, 0.08), 'bin_plank', bev=0.008, tint=B.tint(0.05))
    B.box((bx + 0.3, 0.39, 0.45), (0.56, 0.03, 0.1), 'wood_honey')
    for x in (bx + 0.1, bx + 0.5):
        B.box((x, 0.24, 0.493), (0.03, 0.26, 0.01), 'wood_deep')

# ------------------------------------------------------------------ the lantern, the tools on the back wall
B.box((X0 - 0.03, 0.97, Z1 - 0.05), (0.08, 0.02, 0.02), 'iron')
B.lantern((X0 - 0.06, 0.86, Z1 - 0.05), s=0.1, frame='iron', glow_geo=G)
B.beam((-0.55, 0.45, Z0 - 0.02), (-0.25, 1.0, Z0 - 0.02), 0.03, h=0.025, mat='stick')
B.box((-0.27, 0.98, Z0 - 0.03), (0.28, 0.04, 0.03), 'steel_dark', rot=(0, 0, -15))
B.beam((0.5, 0.35, Z0 - 0.02), (0.5, 1.1, Z0 - 0.02), 0.03, h=0.025, mat='stick')
B.box((0.5, 0.3, Z0 - 0.03), (0.13, 0.15, 0.015), 'steel_light')
wk.tufts(B, [(-1.02, -0.6), (1.02, 0.3), (-0.6, 0.95), (0.8, 0.95), (1.0, -0.9)], s=0.7, seed=21)

M.bake_opts = dict(ao_dist=0.3, ao_rays=24, ao_strength=0.5, base_dark=0.9, base_h=0.15, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
