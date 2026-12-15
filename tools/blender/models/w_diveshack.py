"""The dive shack by the lake (diveModels.js makeDiveShack): a pale sea-blue board-and-batten shed, a
grey corrugated tin gable roof (ridge along x), a navy door in a white frame, a white-framed window
with sky-blue panes, the DIVE board (navy, gold edge) across the front, a red-and-white life ring on
the east wall, an oar and a coil of rope, and the brass diving helmet on a post by the door.

Voxel space (FV 0.025, pivot 0): walls x -0.55..0.575, z -0.45..0.475 (front +z), eaves 0.775, ridge
1.06; door x -0.275..0, 0..0.5; window x 0.125..0.375, 0.275..0.5; sign y 0.525..0.75; helmet post at
(-1.0, 0, 0.75), helmet at (-0.99, 0.85, 0.77). Hooked in diveModels.js makeDiveShack.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'w_diveshack'
BUDGET_KB = 26
pt.MATS.setdefault('tin', ('metal', 'lit', 0xa8aeb0))
pt.MATS.setdefault('tin_light', ('metal', 'lit', 0xc4c8c8))
pt.MATS.setdefault('sea_wall', ('boards', 'lit', 0xa8c4d8))
pt.MATS.setdefault('sky_glass', ('trim', 'lit', 0x9ad8e8))

M = pt.Model(ID, seed=761)
B = M.obj('body')
G = M.obj('glow', cast=False)
rnd = M.rng
X0, X1, Z0, Z1 = -0.55, 0.575, -0.45, 0.475
XC = (X0 + X1) / 2
EAVE, RIDGE = 0.775, 1.04

# ------------------------------------------------------------------ base, walls, battens
B.blk((XC, 0.03, 0.0), (X1 - X0 + 0.1, 0.06, Z1 - Z0 + 0.1), 'stone_dark', bev=0.015, drop=('ny',), tint=(0.85, 0.9, 0.95))
for z in (Z1 - 0.025, Z0 + 0.025):
    B.blk((XC, (EAVE + 0.06) / 2, z), (X1 - X0, EAVE - 0.06, 0.05), 'sea_wall', bev=0.0, tint=B.tint(0.03))
for x, sgn in ((X1 - 0.025, 1), (X0 + 0.025, -1)):
    pts = [(x, 0.06, Z0), (x, 0.06, Z1), (x, EAVE, Z1), (x, RIDGE - 0.03, 0.0125), (x, EAVE, Z0)]
    B.poly(pts if sgn > 0 else pts[::-1], 'sea_wall', thick=0.05, tint=B.tint(0.03))
for i in range(10):
    x = X0 + 0.06 + i * 0.112
    if not (-0.3 < x < 0.02 or 0.1 < x < 0.4):
        B.box((x, (0.06 + EAVE) / 2, Z1 + 0.002), (0.028, EAVE - 0.06, 0.015), 'paint_blue', tint=(0.75, 0.85, 0.95))
    B.box((x, (0.06 + EAVE) / 2, Z0 - 0.002), (0.028, EAVE - 0.06, 0.015), 'paint_blue', tint=(0.75, 0.85, 0.95))
for k in range(8):
    z = Z0 + 0.06 + k * 0.118
    top = EAVE + (RIDGE - 0.03 - EAVE) * (1 - abs(z - 0.0125) / ((Z1 - Z0) / 2)) - 0.03
    for x in (X0 - 0.002, X1 + 0.002):
        if x > 0 and abs(z) < 0.2:
            continue  # (the life ring)
        B.box((x, (0.06 + top) / 2, z), (0.015, top - 0.06, 0.028), 'paint_blue', tint=(0.75, 0.85, 0.95))
for x in (X0, X1):
    for z in (Z0, Z1):
        B.box((x, (EAVE + 0.06) / 2, z), (0.05, EAVE - 0.06, 0.05), 'paint_white')

# ------------------------------------------------------------------ the door, the window, the sign
DC = -0.1375
for x in (-0.29, 0.015):
    B.box((x, 0.27, Z1 + 0.015), (0.04, 0.48, 0.035), 'paint_white')
B.box((DC, 0.51, Z1 + 0.015), (0.35, 0.04, 0.04), 'paint_white')
for i in range(3):
    B.blk((-0.235 + i * 0.0975, 0.27, Z1 + 0.003), (0.095, 0.46, 0.03), 'navy', bev=0.006, axis='y', tint=(1.0, 1.0, 1.0) if i % 2 else (1.12, 1.12, 1.15))
B.box((-0.03, 0.26, Z1 + 0.03), (0.03, 0.03, 0.02), 'brass')
B.blk((DC, 0.075, Z1 + 0.07), (0.36, 0.03, 0.12), 'wood_honey', bev=0.008, drop=('ny',))
WX, WY = 0.25, 0.39
G.box((WX, WY, Z1 - 0.005), (0.24, 0.22, 0.01), 'lamp', tint=(0.85, 0.95, 1.0))
for (dx, dy, sx, sy) in ((0, 0.12, 0.3, 0.04), (0, -0.12, 0.32, 0.04), (-0.13, 0, 0.04, 0.26), (0.13, 0, 0.04, 0.26), (0, 0, 0.22, 0.02),
                         (0, 0, 0.02, 0.2)):
    B.box((WX + dx, WY + dy, Z1 + 0.015), (sx, sy, 0.03), 'paint_white')
B.box((WX, WY - 0.145, Z1 + 0.035), (0.3, 0.025, 0.06), 'paint_white')
w, h = wk.sign(B, (0.0125, 0.615, Z1 + 0.03), 'world_dive', height=0.15)
B.blk((0.0125, 0.615, Z1 + 0.015), (w + 0.03, h + 0.03, 0.02), 'wood_deep', bev=0.006)

# ------------------------------------------------------------------ the corrugated tin roof
for side in (1, -1):
    z_out = (Z1 + 0.04) if side > 0 else (Z0 - 0.075)
    run = abs(z_out - 0.0125)
    drop = (RIDGE + 0.04) - (EAVE - 0.04 + (0.03 if side > 0 else 0.0))
    ang = math.degrees(math.atan2(drop, run))
    L = math.hypot(drop, run)
    n = 12
    for i in range(n):
        x = X0 - 0.075 + (i + 0.5) * (X1 - X0 + 0.15) / n
        B.box((x, (RIDGE + 0.04 + EAVE - 0.04 + (0.03 if side > 0 else 0.0)) / 2 + (0.01 if i % 2 else 0), 0.0125 + side * run / 2),
              ((X1 - X0 + 0.15) / n + 0.004, 0.025, L), 'tin_light' if i % 2 else 'tin', rot=(side * ang, 0, 0), tint=B.tint(0.04))
B.blk((XC, RIDGE + 0.05, 0.0125), (X1 - X0 + 0.17, 0.04, 0.07), 'iron', bev=0.008)

# ------------------------------------------------------------------ the life ring, rope, oar
for a in range(8):
    t0, t1 = math.radians(a * 45 + 22.5), math.radians(a * 45 + 67.5)
    p0 = (X1 + 0.03, 0.36 + math.sin(t0) * 0.13, math.cos(t0) * 0.13)
    p1 = (X1 + 0.03, 0.36 + math.sin(t1) * 0.13, math.cos(t1) * 0.13)
    B.beam(p0, p1, 0.05, h=0.045, mat='paint_white' if a % 2 else 'paint_red', bev=0.008, up=(1, 0, 0))
B.box((X1 + 0.02, 0.52, 0.0), (0.02, 0.03, 0.03), 'iron')
wk.octy(B, (0.42, 0.0, Z1 + 0.18), 0.1, 0.06, 'straw', top=True)
wk.octy(B, (0.42, 0.06, Z1 + 0.18), 0.07, 0.04, 'straw', top=True)
B.beam((-0.48, 0.02, Z1 + 0.06), (-0.43, 0.72, Z1 + 0.03), 0.03, h=0.02, mat='wood_honey', bev=0.004)
B.blk((-0.485, 0.12, Z1 + 0.06), (0.08, 0.2, 0.02), 'wood_honey', bev=0.008)

# ------------------------------------------------------------------ the brass helmet on its post
B.blk((-1.0, 0.29, 0.75), (0.07, 0.58, 0.07), 'wood_dark', bev=0.01, axis='y', drop=('ny',))
HX, HY, HZ = -0.99, 0.79, 0.77
wk.octo(B, (HX, 0.6, HZ), (HX, 0.66, HZ), 0.13, 'brass', tint=(1.0, 0.78, 0.45))  # breastplate collar
B.lathe((HX, 0.66, HZ), [(0.0, 0.0), (0.11, 0.0), (0.135, 0.06), (0.14, 0.13), (0.12, 0.2), (0.07, 0.24), (0.0, 0.25)], 'brass',
        tint=(1.0, 0.8, 0.5), sides=8, phase=22.5, close_top=True)
for (nx, nz) in ((math.sin(0.5), math.cos(0.5)), (math.sin(0.5 + 1.6), math.cos(0.5 + 1.6)), (math.sin(0.5 - 1.6), math.cos(0.5 - 1.6))):
    c = (HX + nx * 0.135, 0.79, HZ + nz * 0.135)
    wk.octo(B, c, (c[0] + nx * 0.03, c[1], c[2] + nz * 0.03), 0.045, 'brass', tint=(0.85, 0.8, 0.7))
    G.card((c[0] + nx * 0.032, c[1], c[2] + nz * 0.032), (0.06, 0.06), 'room_hall', normal=(nx, 0, nz), mat='cards_room')
wk.tufts(B, [(-0.75, 0.6), (0.75, 0.55), (-0.72, -0.4), (0.75, -0.35)], cards=('fern_a', 'flowers_b', 'fern_a'), s=0.75)

M.bake_opts = dict(ao_dist=0.3, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.25, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
