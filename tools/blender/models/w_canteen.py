"""Quarry canteen (miningModels.js makeCanteen, hooked in Mining.js): the crew's lunch shelter. Four log
posts with knee braces under a corrugated tin shed roof (higher at the back) with a red fascia, a
picnic table with a red-check runner and two benches on a packed-earth pad edged with stones, the
LUNCH chalkboard on the back posts, the coffee urn on a crate with a mug, the dinner triangle on the
front-right post; the eight lunch pails (nodes 'pail0'..'pail7') ride the voxel pails, so setMeals
still shows them one by one.

Model space (VC 0.1 / VF 0.05, pivot 0): posts x -0.85 / 0.85, z -0.45 / 0.45, roof 1.6 at the back
(z < 0) / 1.5 at the front, x -1.0..1.0, z -0.6..0.6; table top 0.75 (x -0.6..0.6, z -0.2..0.2),
benches 0.4 at z -0.35 / 0.35; board 0.9..1.3 at z -0.5; urn x 0.7..0.9, z -0.3..-0.15 (steam 0.78,
1.15, -0.22); triangle at (0.95, 1.05, 0.48); pails at (-0.5 + 0.32 i, 0.75, -0.08 / 0.12).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'w_canteen'
BUDGET_KB = 32
pt.MATS.setdefault('tin', ('metal', 'lit', 0xa8aeb0))
pt.MATS.setdefault('tin_light', ('metal', 'lit', 0xc4c8c8))
pt.MATS.setdefault('packed', ('rock', 'lit', 0xb08a62))
pt.MATS.setdefault('pail_red', ('metal', 'lit', 0xd23a2e))
pt.MATS.setdefault('pail_blue', ('metal', 'lit', 0x3a7ad0))
pt.MATS.setdefault('pail_green', ('metal', 'lit', 0x4aa04a))

M = pt.Model(ID, seed=877)
B = M.obj('body')
rnd = M.rng
PX, PZ = 0.85, 0.45

# ------------------------------------------------------------------ the pad, edged with stones
wk.slab_base(B, -1.0, 1.0, -0.62, 0.62, h=0.05, mat='packed', n=(3, 2))
for k in range(12):
    a = k / 12 * math.tau
    x, z = math.cos(a) * 1.06, math.sin(a) * 0.68
    if abs(z) > 0.6 and abs(x) < 0.5 and k % 2:
        continue
    s = rnd.uniform(0.07, 0.11)
    B.blk((x, s * 0.3, z), (s, s * 0.6, s * 0.8), 'stone', bev=0.012, rot=(0, rnd.uniform(0, 90), 0), tint=B.tint(0.08))

# ------------------------------------------------------------------ posts, braces, the tin roof
def roof_y(z):
    return 1.52 + (0.6 - z) / 1.2 * 0.12   # the underside: 1.52 at the front edge, 1.64 at the back


for x in (-PX, PX):
    for z in (-PZ, PZ):
        top = roof_y(z) - 0.02
        B.beam((x, 0.02, z), (x + rnd.uniform(-0.01, 0.01), top, z), 0.085, h=0.085, mat='logs', bev=0.012)
        B.beam((x, top - 0.28, z), (x - math.copysign(0.22, x), top - 0.04, z), 0.04, h=0.04, mat='wood_deep')
    B.blk((x, roof_y(0) - 0.03, 0), (0.08, 0.06, 1.0), 'wood_deep', bev=0.01, rot=(math.degrees(math.atan2(0.12, 1.2)), 0, 0))
for z in (-PZ, PZ):
    B.blk((0, roof_y(z) - 0.035, z), (1.86, 0.06, 0.07), 'wood_deep', bev=0.01)
L = math.hypot(1.24, 0.13)
ang = math.degrees(math.atan2(0.13, 1.24))
for i in range(6):
    x = -1.04 + (i + 0.5) * 2.08 / 6
    m = 'tin' if i != 4 else 'tin_light'
    B.box((x, roof_y(0) + 0.015 + (0.004 if i % 2 else 0), 0), (2.08 / 6 + 0.01, 0.025, L), m, rot=(ang, 0, 0), tint=B.tint(0.04))
    for r in (0.0,):
        B.box((x + r * 2.08 / 6, roof_y(0) + 0.032, 0), (0.025, 0.018, L), 'tin_light', rot=(ang, 0, 0), tint=(1.06, 1.06, 1.06))
B.box((0, roof_y(0.62) - 0.005, 0.625), (2.1, 0.07, 0.025), 'paint_red', rot=(ang, 0, 0))
for x in (-0.9, -0.3, 0.3, 0.9):
    B.box((x, roof_y(0.62) - 0.005, 0.64), (0.02, 0.02, 0.01), 'iron')

# ------------------------------------------------------------------ the picnic table and benches
B.blk((0, 0.72, 0), (1.22, 0.06, 0.42), 'wood_honey', bev=0.01, tint=B.tint(0.05))
for k in range(-2, 3):
    B.box((0, 0.751, k * 0.083), (1.21, 0.004, 0.006), 'wood_deep')
B.box((0, 0.755, 0.05), (1.22, 0.008, 0.12), 'checker', tint=(1.0, 0.75, 0.72))
for x in (-0.45, 0.45):
    B.beam((x, 0.05, -0.17), (x, 0.69, 0.08), 0.05, h=0.04, mat='wood_deep')
    B.beam((x, 0.05, 0.17), (x, 0.69, -0.08), 0.05, h=0.04, mat='wood_deep')
    B.box((x, 0.36, 0), (0.05, 0.04, 0.72), 'wood_deep')
for z in (-0.35, 0.35):
    B.blk((0, 0.38, z), (1.22, 0.045, 0.13), 'wood_honey', bev=0.008, tint=B.tint(0.06))
    for x in (-0.45, 0.45):
        B.box((x, 0.2, z), (0.05, 0.33, 0.05), 'wood_deep')

# ------------------------------------------------------------------ the LUNCH board, the urn, the triangle
B.blk((0, 1.1, -PZ - 0.02), (1.3, 0.4, 0.03), 'wood_deep', bev=0.006)
wk.sign(B, (0, 1.1, -PZ - 0.003), 'world_lunch', height=0.34)
for (x, y) in ((0.42, 0.98), (0.48, 0.97)):
    B.box((x, y, -PZ + 0.004), (0.05, 0.015, 0.01), 'paint_white')  # a stub of chalk on the ledge
B.blk((0.8, 0.2, -0.22), (0.26, 0.4, 0.24), 'wood_honey', bev=0.012, tint=B.tint(0.05))
for y in (0.08, 0.32):
    B.box((0.8, y, -0.095), (0.26, 0.03, 0.01), 'wood_deep')
wk.octy(B, (0.8, 0.4, -0.22), 0.09, 0.32, 'steel', top=True, bottom=True, r_top=0.08)
for y in (0.48, 0.6):
    wk.octy(B, (0.8, y, -0.22), 0.094, 0.025, 'steel_light', top=False)
wk.octy(B, (0.8, 0.72, -0.22), 0.06, 0.03, 'steel_dark', top=True)
B.box((0.8, 0.77, -0.22), (0.03, 0.03, 0.03), 'ink')
B.box((0.8, 0.5, -0.12), (0.025, 0.025, 0.05), 'brass')
B.box((0.8, 0.47, -0.1), (0.02, 0.04, 0.02), 'brass')
wk.octy(B, (0.68, 0.4, -0.12), 0.035, 0.06, 'enamel', top=True, bottom=False)
B.box((0.64, 0.43, -0.12), (0.02, 0.03, 0.01), 'enamel')
# the dinner triangle on a bracket off the front-right post
B.box((0.92, 1.28, PZ), (0.16, 0.025, 0.025), 'iron')
B.box((0.99, 1.235, PZ), (0.008, 0.07, 0.008), 'iron')
for (a, b) in (((0.94, 1.19), (1.04, 1.19)), ((0.94, 1.19), (0.99, 1.04)), ((1.04, 1.19), (0.99, 1.04))):
    B.beam((a[0], a[1], PZ + 0.03), (b[0], b[1], PZ + 0.03), 0.016, h=0.016, mat='steel_light')
B.beam((1.05, 1.0, PZ + 0.03), (1.09, 1.12, PZ + 0.03), 0.01, h=0.01, mat='steel_light')

# ------------------------------------------------------------------ the eight lunch pails (riders)
COL = ('pail_red', 'pail_blue', 'pail_green')
for i in range(8):
    px, pz = -0.5 + (i % 4) * 0.32, (-0.08 if i < 4 else 0.12)
    P = M.obj('pail%d' % i, pivot=(px, 0.75, pz))
    P.blk((px, 0.815, pz), (0.17, 0.13, 0.13), COL[i % 3], bev=0.012, tint=P.tint(0.05))
    P.box((px, 0.89, pz), (0.18, 0.025, 0.14), 'ink')
    P.box((px, 0.935, pz), (0.12, 0.015, 0.015), 'steel_light')
    for sx in (-1, 1):
        P.box((px + sx * 0.06, 0.915, pz), (0.015, 0.04, 0.015), 'steel_light')
wk.tufts(B, [(-1.1, 0.4), (1.1, -0.5), (0.3, 0.72), (-0.7, -0.7)], s=0.7, seed=33)

M.bake_opts = dict(ao_dist=0.3, ao_rays=24, ao_strength=0.5, base_dark=0.9, base_h=0.12, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
