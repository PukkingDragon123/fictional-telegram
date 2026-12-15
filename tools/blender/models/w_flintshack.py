"""Flint's shack (miningModels.js makeFlintShack, the quarry): a lean-to of weathered grey planks
against a mossy boulder, a corrugated tin roof with a low ridge running front to back, a plank door
with a brass knob, a little lit window with crooked shutters, a stovepipe (anchor 'chimney'), the
FLINT board over the door with two crossed pickaxes above it, a crate of ore and a stump on the porch,
a pick leaning on the wall, a lantern on a bracket.

Voxel space (VC 0.1, pivot 0): walls x -0.7..0.8, z -0.5..0.4 (front +z), eaves ~1.1, ridge ~1.3;
door x -0.2..0.2; window x 0.3..0.6, y 0.5..0.8. Hooked in miningModels.js makeFlintShack.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'w_flintshack'
BUDGET_KB = 30
pt.MATS.setdefault('tin', ('metal', 'lit', 0xa8aeb0))
pt.MATS.setdefault('tin_light', ('metal', 'lit', 0xc4c8c8))
pt.MATS.setdefault('rust', ('metal', 'lit', 0xb86a3a))

M = pt.Model(ID, seed=43)
B = M.obj('body')
G = M.obj('glow', cast=False)
rnd = M.rng

X0, X1, Z0, Z1 = -0.7, 0.8, -0.5, 0.4
XC = (X0 + X1) / 2
EAVE, RIDGE = 1.08, 1.3
ROOF_Y = lambda x: RIDGE - abs(x - XC) / (XC - X0) * (RIDGE - EAVE)  # noqa: E731  (the wall top under the roof)

# ------------------------------------------------------------------ the ground: dirt apron, the boulder behind
B.blk((0.05, 0.015, 0.62), (1.9, 0.03, 0.5), 'soil', bev=0.0, drop=('ny',), tint=B.tint(0.04))
wk.boulder(B, (-0.25, 0, -0.85), 0.62, mat='stone', h=1.05, tiers=3, chunks=3)
wk.boulder(B, (0.75, 0, -0.75), 0.42, mat='stone_dark', h=0.7, tiers=2, chunks=2)
for (x, z, s) in ((-0.55, -0.6, 0.22), (0.1, -0.62, 0.18), (0.95, -0.4, 0.14)):  # moss on the boulder tops
    B.blk((x, 0.95 * s / 0.22 + 0.05, z), (s * 1.6, 0.05, s), 'moss', bev=0.012, tint=B.tint(0.08))

# ------------------------------------------------------------------ walls: grey plank slabs, battens, corner posts
B.blk((XC, 0.06, (Z0 + Z1) / 2), (X1 - X0 + 0.08, 0.12, Z1 - Z0 + 0.08), 'stone_dark', bev=0.02, drop=('ny',))
for x in (X0 + 0.03, X1 - 0.03):  # side walls (eaves height)
    B.blk((x, (EAVE + 0.12) / 2, (Z0 + Z1) / 2), (0.06, EAVE - 0.12, Z1 - Z0), 'grey_wood', bev=0.01, tint=B.tint(0.05, (0.82, 0.86, 0.9)))
for z, sgn in ((Z1 - 0.03, 1), (Z0 + 0.03, -1)):  # gable walls front / back
    pts = [(X0, 0.12, z), (X1, 0.12, z), (X1, EAVE, z), (XC, RIDGE - 0.04, z), (X0, EAVE, z)]
    B.poly(pts if sgn > 0 else pts[::-1], 'grey_wood', thick=0.06, tint=B.tint(0.05, (0.82, 0.86, 0.9)))
for i in range(7):  # battens on the front and back
    x = X0 + 0.1 + i * 0.22
    top = ROOF_Y(x) - 0.05
    for z, sgn in ((Z1 + 0.005, 1), (Z0 - 0.005, -1)):
        if sgn > 0 and -0.3 < x < 0.66:
            continue  # (the door and the window)
        B.box((x, (0.12 + top) / 2, z), (0.035, top - 0.12, 0.025), 'wood_dark', tint=B.tint(0.08))
for z in (Z0 + 0.12, Z1 - 0.15):  # side battens
    for x in (X0 - 0.005, X1 + 0.005):
        B.box((x, (0.12 + EAVE) / 2, z), (0.025, EAVE - 0.12, 0.035), 'wood_dark', tint=B.tint(0.08))
for x in (X0, X1):
    for z in (Z0, Z1):
        B.blk((x, EAVE / 2 + 0.03, z), (0.08, EAVE - 0.02, 0.08), 'wood_deep', bev=0.012, axis='y', drop=('ny',),
              lean=(rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01)))

# ------------------------------------------------------------------ the door, the window, the lantern
B.blk((0.0, 0.86, Z1 + 0.03), (0.5, 0.07, 0.06), 'wood_deep', bev=0.012)  # lintel
for x in (-0.22, 0.22):
    B.blk((x, 0.46, Z1 + 0.03), (0.06, 0.74, 0.06), 'wood_deep', bev=0.01, axis='y')
for i in range(3):
    B.blk((-0.13 + i * 0.13, 0.46, Z1 + 0.015), (0.125, 0.72, 0.04), 'wood', bev=0.01, axis='y',
          tint=(0.72, 0.62, 0.52) if i % 2 else (0.82, 0.7, 0.58))
for y in (0.24, 0.66):
    B.box((0.0, y, Z1 + 0.04), (0.36, 0.05, 0.02), 'wood_deep')
B.beam((-0.15, 0.27, Z1 + 0.045), (0.15, 0.63, Z1 + 0.045), 0.04, h=0.02, mat='wood_deep', bev=0.0)
B.box((0.14, 0.46, Z1 + 0.06), (0.04, 0.04, 0.03), 'brass')
B.blk((0.0, 0.11, Z1 + 0.08), (0.56, 0.05, 0.14), 'stone_warm', bev=0.015, drop=('ny',))  # step
wx, wy = 0.46, 0.66
G.box((wx, wy, Z1 + 0.005), (0.28, 0.28, 0.02), 'lamp')
for (dx, dy, sx, sy) in ((0, 0.155, 0.36, 0.05), (0, -0.155, 0.38, 0.05), (-0.155, 0, 0.05, 0.3), (0.155, 0, 0.05, 0.3),
                         (0, 0, 0.3, 0.03), (0, 0, 0.03, 0.3)):
    B.box((wx + dx, wy + dy, Z1 + 0.025), (sx, sy, 0.04), 'wood_deep')
B.blk((wx - 0.25, wy - 0.02, Z1 + 0.03), (0.12, 0.3, 0.03), 'green', bev=0.008, rot=(0, 0, 6), tint=(0.75, 0.82, 0.75))
B.blk((wx + 0.25, wy, Z1 + 0.03), (0.12, 0.3, 0.03), 'green', bev=0.008, rot=(0, 0, -11), tint=(0.75, 0.82, 0.75))
B.box((-0.42, 0.84, Z1 + 0.06), (0.03, 0.03, 0.12), 'iron')
B.lantern((-0.42, 0.74, Z1 + 0.12), s=0.13, frame='iron', glow_geo=G)

# ------------------------------------------------------------------ the corrugated tin roof (ridge front to back), stovepipe
for side in (-1, 1):
    x_out = (X0 - 0.12) if side < 0 else (X1 + 0.12)
    run = abs(x_out - XC)
    ang = math.degrees(math.atan2(RIDGE + 0.06 - (EAVE + 0.0), run))
    n = 7
    for i in range(n):
        t = (i + 0.5) / n
        x = XC + side * run * t
        y = RIDGE + 0.06 - (RIDGE + 0.06 - EAVE) * t
        rust = rnd.random() < 0.22
        mat = 'rust' if rust else ('tin_light' if i % 2 else 'tin')
        B.box((x, y + (0.012 if i % 2 else 0), (Z0 + Z1) / 2), (run / n / math.cos(math.radians(ang)) + 0.01, 0.03, Z1 - Z0 + 0.26),
              mat, rot=(0, 0, -side * ang), tint=B.tint(0.05))
B.blk((XC, RIDGE + 0.08, (Z0 + Z1) / 2), (0.1, 0.05, Z1 - Z0 + 0.28), 'iron', bev=0.01)
for (x, z) in ((-0.3, 0.2), (0.5, -0.25)):  # rocks holding the tin down
    B.blk((x, ROOF_Y(x) + 0.1, z), (0.12, 0.07, 0.1), 'stone', bev=0.02, rot=(0, rnd.uniform(0, 60), 0), tint=B.tint(0.06))
wk.octy(B, (0.55, ROOF_Y(0.55) - 0.05, -0.25), 0.05, 0.62, 'iron', top=True)
wk.octy(B, (0.55, ROOF_Y(0.55) + 0.57, -0.25), 0.08, 0.05, 'iron', top=True, bottom=True)
M.anchor('chimney', (0.55, 1.8, -0.25))

# ------------------------------------------------------------------ the FLINT board and crossed pickaxes
B.blk((-0.02, 1.1, Z1 + 0.06), (0.9, 0.34, 0.04), 'wood_deep', bev=0.012)
wk.sign(B, (-0.02, 1.1, Z1 + 0.085), 'world_flint', height=0.28)
ZP = Z1 + 0.16  # crossed pickaxes standing over the front end of the ridge, heads up
for s in (-1, 1):
    a, b = (s * 0.2, RIDGE - 0.02, ZP), (-s * 0.17, RIDGE + 0.34, ZP)
    B.beam(a, b, 0.035, h=0.035, mat='wood_honey', bev=0.006)
    d = ((b[0] - a[0]), (b[1] - a[1]))
    L = math.hypot(*d)
    px, py = -d[1] / L, d[0] / L  # across the handle
    hx, hy = b[0] - d[0] / L * 0.03, b[1] - d[1] / L * 0.03
    B.beam((hx - px * 0.15, hy - py * 0.15 - 0.03, ZP), (hx, hy, ZP), 0.045, h=0.04, mat='iron', bev=0.008)
    B.beam((hx, hy, ZP), (hx + px * 0.15, hy + py * 0.15 - 0.03, ZP), 0.045, h=0.04, mat='iron', bev=0.008)

# ------------------------------------------------------------------ the porch: ore crate, stump, a pick on the wall
B.blk((-0.6, 0.15, 0.62), (0.3, 0.28, 0.3), 'wood', bev=0.015, drop=('ny',), tint=(0.85, 0.72, 0.58))
for y in (0.06, 0.25):
    B.box((-0.6, y, 0.775), (0.31, 0.04, 0.01), 'wood_deep')
for (x, z, m) in ((-0.66, 0.58, 'brass'), (-0.55, 0.66, 'copper'), (-0.62, 0.68, 'stone_dark'), (-0.53, 0.56, 'stone')):
    B.blk((x, 0.32, z), (0.1, 0.08, 0.09), m, bev=0.02, rot=(rnd.uniform(-10, 10), rnd.uniform(0, 80), 0))
wk.octy(B, (0.62, 0.0, 0.66), 0.13, 0.22, 'logs', top=False)
B.card((0.62, 0.222, 0.66), (0.26, 0.26), 'logend_sq_a', normal=(0, 1, 0))
B.beam((0.88, 0.0, 0.43), (0.84, 0.62, 0.42), 0.035, h=0.035, mat='wood_honey', bev=0.006)
B.beam((0.74, 0.58, 0.43), (0.96, 0.66, 0.43), 0.05, h=0.04, mat='iron', bev=0.008)
wk.tufts(B, [(-0.9, 0.45), (0.98, 0.15), (-0.85, -0.2), (0.3, 0.62)], cards=('fern_a', 'flowers_b', 'fern_a'), s=0.8)

M.bake_opts = dict(ao_dist=0.35, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
