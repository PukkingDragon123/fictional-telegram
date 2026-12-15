"""Stores warehouse (storage 2 x 2, storageModels.js buildWarehouse): a plank barn across the back
half under a red standing-seam gambrel roof (the hero), cream-braced sliding doors with a STORES board
over them, little loft hatches in the gables; in front, the concrete pallet yard with its yellow lines
and six pallets (the live stacks land on them: setContents keeps building those), a hand truck and a
lamp on the corner post.

Model space (VF 0.05): yard x / z -0.95..0.95; barn x -0.9..0.9, z -0.9..-0.1, eaves 0.95 at z 0 and
-1.0, ridge 1.58 at z -0.525; door x -0.3..0.3 up to 0.75; pallets at x -0.62 / 0 / 0.62, z 0.25 / 0.7
(top 0.13, where the stacks sit); lamp (-0.925, 0.975, 0.075).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'st_warehouse'
BUDGET_KB = 40
pt.MATS.setdefault('barn_plank', ('boards', 'lit', 0xc8955c))
pt.MATS.setdefault('roof_red', ('boards', 'lit', 0xd0402e))
pt.MATS.setdefault('roof_red_d', ('trim', 'lit', 0x8a2a22))
pt.MATS.setdefault('door_red', ('boards', 'lit', 0xb8402e))
pt.MATS.setdefault('pallet', ('boards', 'lit', 0xd0a46a))

M = pt.Model(ID, seed=212)
B = M.obj('body')
G = M.obj('glow', cast=False)
rnd = M.rng
X0, X1, Z0, Z1 = -0.9, 0.9, -0.9, -0.1
EAVE = 0.95
PROF = [(0.07, 0.92), (-0.275, 1.31), (-0.525, 1.585), (-0.775, 1.31), (-1.12, 0.92)]  # roof top line (z, y)


def roof_y(z):
    for (za, ya), (zb, yb) in zip(PROF, PROF[1:]):
        if zb <= z <= za:
            return ya + (yb - ya) * (z - za) / (zb - za)
    return PROF[-1][1]


# ------------------------------------------------------------------ the yard
wk.conc(B, -0.95, 0.95, -0.95, 0.95, tiles=(3, 3))
for z in (0.03, 0.875):
    B.box((0, 0.052, z), (1.84, 0.006, 0.04), 'hazard_y', tint=B.tint(0.04))
for x in (-0.31, 0.31):
    B.box((x, 0.052, 0.45), (0.035, 0.006, 0.8), 'hazard_y', tint=B.tint(0.04))
for row in range(2):
    for col in range(3):
        x, z = -0.62 + col * 0.62, 0.25 + row * 0.45
        a = rnd.uniform(-4, 4)
        P = B
        for dz in (-0.19, 0.0, 0.19):
            P.box((x, 0.075, z + dz), (0.46, 0.05, 0.06), 'wood_deep', rot=(0, a, 0))
        for k in range(5):
            dx = -0.2 + k * 0.1
            P.box((x + dx, 0.115, z), (0.085, 0.03, 0.48), 'pallet', rot=(0, a, 0), tint=B.tint(0.07))

# ------------------------------------------------------------------ the barn
B.blk(((X0 + X1) / 2, 0.08, (Z0 + Z1) / 2), (X1 - X0 + 0.04, 0.06, Z1 - Z0 + 0.04), 'stone', bev=0.012, tint=B.tint(0.04))
B.box(((X0 + X1) / 2, 0.55, Z0 + 0.03), (X1 - X0 - 0.04, 0.9, 0.05), 'barn_plank', uv_rot90=True, tint=B.tint(0.03))
for (xa, xb) in ((X0 + 0.02, -0.3), (0.3, X1 - 0.02)):
    B.box(((xa + xb) / 2, 0.6, Z1 - 0.03), (xb - xa, 1.0, 0.05), 'barn_plank', uv_rot90=True, tint=B.tint(0.03))
B.box((0, 0.92, Z1 - 0.03), (0.6, 0.34, 0.05), 'barn_plank', uv_rot90=True, tint=B.tint(0.03))
for x, sgn in ((X1 - 0.025, 1), (X0 + 0.025, -1)):
    pts = [(x, 0.11, Z1 - 0.01), (x, 0.11, Z0 + 0.01), (x, roof_y(Z0) - 0.06, Z0 + 0.01), (x, roof_y(-0.775) - 0.06, -0.775),
           (x, roof_y(-0.525) - 0.06, -0.525), (x, roof_y(-0.275) - 0.06, -0.275), (x, roof_y(Z1) - 0.06, Z1 - 0.01)]
    B.poly(pts if sgn > 0 else pts[::-1], 'barn_plank', thick=0.05, uv_rot90=True, tint=B.tint(0.03))
    # the loft hatch
    B.blk((x + sgn * 0.02, 1.18, -0.525), (0.02, 0.2, 0.18), 'paint_cream', bev=0.004)
    B.box((x + sgn * 0.032, 1.18, -0.525), (0.01, 0.15, 0.13), 'wood_dark')
    B.beam((x + sgn * 0.04, 1.11, -0.58), (x + sgn * 0.04, 1.25, -0.47), 0.02, h=0.01, mat='paint_cream')
    B.box((x + sgn * 0.02, 0.85, (Z0 + Z1) / 2), (0.03, 0.03, Z1 - Z0 + 0.02), 'wood_deep')
for x in (X0, X1):
    for z in (Z0, Z1):
        B.blk((x, 0.53, z), (0.07, 0.96, 0.07), 'wood_deep', bev=0.008, tint=B.tint(0.05))
B.box((0, 0.96, Z1 + 0.002), (X1 - X0, 0.035, 0.03), 'wood_deep')
# the sliding doors on their rail
B.box((0, 0.7, Z1 + 0.03), (0.86, 0.025, 0.03), 'iron')
for (x, sh) in ((-0.15, -0.01), (0.15, 0.01)):
    B.box((x + sh, 0.375, Z1 + 0.012), (0.29, 0.63, 0.035), 'door_red', uv_rot90=True, tint=(0.95, 0.75, 0.6))
    for (yy, h) in ((0.09, 0.04), (0.66, 0.04), (0.375, 0.035)):
        B.box((x + sh, yy, Z1 + 0.032), (0.29, h, 0.01), 'paint_cream')
    for sx in (-1, 1):
        B.box((x + sh + sx * 0.128, 0.375, Z1 + 0.032), (0.035, 0.61, 0.01), 'paint_cream')
    for (ya, yb) in ((0.1, 0.36), (0.39, 0.65)):
        B.beam((x + sh - 0.11, ya + 0.02, Z1 + 0.034), (x + sh + 0.11, yb - 0.02, Z1 + 0.034), 0.03, h=0.01, mat='paint_cream')
    B.box((x + sh, 0.7, Z1 + 0.05), (0.05, 0.04, 0.02), 'steel_dark')
B.box((0.03, 0.37, Z1 + 0.04), (0.02, 0.08, 0.02), 'iron')
# the STORES board hangs from the eave, in front of it
for x in (-0.2, 0.2):
    B.box((x, 0.865, 0.1), (0.012, 0.06, 0.012), 'iron')
B.blk((0, 0.775, 0.095), (0.5, 0.17, 0.02), 'wood_deep', bev=0.005)
wk.sign(B, (0, 0.775, 0.107), 'world_stores', height=0.15)

# ------------------------------------------------------------------ the gambrel roof
RX0, RX1 = X0 - 0.07, X1 + 0.07
for (za, ya), (zb, yb) in zip(PROF, PROF[1:]):
    L = math.hypot(zb - za, yb - ya)
    ang = math.degrees(math.atan2(yb - ya, za - zb))
    zc, yc = (za + zb) / 2, (ya + yb) / 2
    nz, ny = (yb - ya) / L, (za - zb) / L  # the slope's outward normal (z, y)
    B.box(((RX0 + RX1) / 2, yc - ny * 0.025, zc - nz * 0.025), (RX1 - RX0, 0.05, L + 0.012), 'roof_red',
          rot=(ang, 0, 0), tint=B.tint(0.03))
    for k in range(9):
        x = RX0 + 0.07 + k * (RX1 - RX0 - 0.14) / 8
        B.box((x, yc + ny * 0.012, zc + nz * 0.012), (0.022, 0.024, L + 0.006), 'roof_red_d', rot=(ang, 0, 0))
for (z, y) in PROF[1:4]:
    B.box(((RX0 + RX1) / 2, y + 0.012, z), (RX1 - RX0 + 0.01, 0.035, 0.06), 'roof_red_d')
for x in (RX0, RX1):
    for (za, ya), (zb, yb) in zip(PROF, PROF[1:]):
        B.beam((x, ya + 0.01, za), (x, yb + 0.01, zb), 0.04, h=0.03, mat='paint_cream', up=(0, 1, 0))
B.blk((0, PROF[2][1] + 0.06, -0.525), (0.09, 0.08, 0.09), 'roof_red_d', bev=0.01)
B.box((0, PROF[2][1] + 0.16, -0.525), (0.012, 0.14, 0.012), 'iron')
B.beam((-0.08, PROF[2][1] + 0.2, -0.525), (0.08, PROF[2][1] + 0.2, -0.525), 0.012, h=0.012, mat='iron')
B.box((0.0, PROF[2][1] + 0.25, -0.525), (0.12, 0.05, 0.01), 'iron', rot=(0, 0, 8))

# ------------------------------------------------------------------ the hand truck, the lamp post
HX, HZ = 0.75, 0.15
B.beam((HX - 0.04, 0.08, HZ + 0.06), (HX - 0.04, 0.46, HZ - 0.05), 0.022, h=0.022, mat='red_steel')
B.beam((HX + 0.04, 0.08, HZ + 0.06), (HX + 0.04, 0.46, HZ - 0.05), 0.022, h=0.022, mat='red_steel')
for y in (0.2, 0.32):
    B.box((HX, y, HZ + 0.06 - (y - 0.08) * 0.29), (0.09, 0.015, 0.015), 'red_steel')
B.box((HX, 0.065, HZ + 0.1), (0.12, 0.012, 0.08), 'steel_dark')
for sx in (-1, 1):
    wk.octo(B, (HX + sx * 0.06, 0.1, HZ + 0.03), (HX + sx * 0.085, 0.1, HZ + 0.03), 0.045, 'rubber', up=(0, 1, 0))
B.box((HX, 0.47, HZ - 0.055), (0.11, 0.02, 0.02), 'rubber')
B.blk((X0 - 0.02, 0.6, -0.05), (0.07, 1.1, 0.07), 'wood_deep', bev=0.01)
B.box((X0 - 0.02, 1.08, 0.03), (0.03, 0.03, 0.16), 'iron')
B.lantern((X0 - 0.02, 0.98, 0.09), s=0.1, frame='iron', glow_geo=G)
wk.tufts(B, [(X0 - 0.06, 0.6), (X1 + 0.06, -0.3), (X1 + 0.02, 0.85), (X0 + 0.03, 0.9)], s=0.7, seed=4)

M.bake_opts = dict(ao_dist=0.3, ao_rays=24, ao_strength=0.5, base_dark=0.9, base_h=0.12, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
