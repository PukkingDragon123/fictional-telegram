"""Snapp's dig-site lab hut (digModels.js makeLabHut): a board-and-batten shack on a stone footing, a
corrugated tin shed roof sloping to the back with a rust patch, a plank door, the LAB board over it,
a brass octagon porthole window lit from inside, a stovepipe (anchor 'smoke'), a crate of striped
rock samples by the door, a bucket of brushes, a lantern on a hook, a sieve leaning on the wall.

Voxel space (FV 0.025, pivot 0): walls x -1.0..1.0, z -0.75..0.78 (front +z); wall tops 1.47 at the
front falling to 0.99 at the back; door x -0.55..-0.18, 0.1..0.88; porthole (0.46, 0.71) r 0.19;
stovepipe (0.64, .., -0.11) to 1.83; crate x 0.65..0.98, z 0.83..1.1. Hooked in digModels.js makeLabHut.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'w_labhut'
BUDGET_KB = 32
pt.MATS.setdefault('tin', ('metal', 'lit', 0xa8aeb0))
pt.MATS.setdefault('tin_light', ('metal', 'lit', 0xc4c8c8))
pt.MATS.setdefault('rust', ('metal', 'lit', 0xb86a3a))
pt.MATS.setdefault('lab_wall', ('boards', 'lit', 0xc89a70))

M = pt.Model(ID, seed=180)
B = M.obj('body')
G = M.obj('glow', cast=False)
rnd = M.rng
X0, X1, Z0, Z1 = -1.0, 1.0, -0.75, 0.78
WALL = lambda z: 1.47 - (Z1 - z) / (Z1 - Z0) * 0.48  # noqa: E731

# ------------------------------------------------------------------ stone footing, walls, battens, corner posts
for (cx, cz, sx, sz) in ((0, Z1 + 0.02, 2.1, 0.1), (0, Z0 - 0.02, 2.1, 0.1), (X0 - 0.02, 0, 0.1, 1.5), (X1 + 0.02, 0, 0.1, 1.5)):
    n = max(2, int(max(sx, sz) / 0.32))
    for k in range(n):
        t = (k + 0.5) / n - 0.5
        B.blk((cx + t * sx * (sx > 1), 0.05, cz + t * sz * (sz > 1)), (sx / n if sx > 1 else 0.1, 0.1 + rnd.uniform(-0.01, 0.02), sz / n if sz > 1 else 0.1),
              'stone', bev=0.02, drop=('ny',), tint=B.tint(0.08))
B.blk((0, 0.53, Z1 - 0.03), (X1 - X0, 0.86, 0.06), 'lab_wall', bev=0.0, tint=B.tint(0.04))  # front: below the board
B.poly([(X0, 0.96, Z1 - 0.03), (X1, 0.96, Z1 - 0.03), (X1, 1.47, Z1 - 0.03), (X0, 1.47, Z1 - 0.03)], 'lab_wall', thick=0.06)
B.blk((0, 0.54, Z0 + 0.03), (X1 - X0, 0.88, 0.06), 'lab_wall', bev=0.0, tint=B.tint(0.04))
for x in (X0 + 0.03, X1 - 0.03):
    sgn = -1 if x < 0 else 1
    pts = [(x, 0.1, Z0), (x, 0.1, Z1), (x, WALL(Z1), Z1), (x, WALL(Z0), Z0)]
    B.poly(pts if sgn > 0 else pts[::-1], 'lab_wall', thick=0.06)
for i in range(11):  # battens
    x = X0 + 0.09 + i * 0.182
    if not (-0.6 < x < -0.13 or 0.24 < x < 0.68):
        B.box((x, (0.1 + 1.45) / 2, Z1 + 0.003), (0.035, 1.35, 0.02), 'wood_dark', tint=B.tint(0.08))
    B.box((x, (0.1 + 0.97) / 2, Z0 - 0.003), (0.035, 0.87, 0.02), 'wood_dark', tint=B.tint(0.08))
for k in range(8):
    z = Z0 + 0.09 + k * 0.19
    for x in (X0 - 0.003, X1 + 0.003):
        top = WALL(z) - 0.03
        B.box((x, (0.1 + top) / 2, z), (0.02, top - 0.1, 0.035), 'wood_dark', tint=B.tint(0.08))
for x in (X0 - 0.02, X1 + 0.02):
    for z in (Z0 - 0.02, Z1 + 0.02):
        B.blk((x, WALL(z) / 2 + 0.04, z), (0.08, WALL(z) - 0.02, 0.08), 'wood_deep', bev=0.012, axis='y', drop=('ny',))

# ------------------------------------------------------------------ the door, the LAB board, the porthole, a lantern
D0, D1 = -0.55, -0.18
DC = (D0 + D1) / 2
for x in (D0 - 0.02, D1 + 0.02):
    B.blk((x, 0.49, Z1 + 0.02), (0.06, 0.8, 0.06), 'wood_deep', bev=0.01, axis='y')
B.blk((DC, 0.9, Z1 + 0.02), (D1 - D0 + 0.12, 0.06, 0.07), 'wood_deep', bev=0.01)
for i in range(3):
    B.blk((D0 + 0.065 + i * 0.12, 0.48, Z1 + 0.0), (0.115, 0.76, 0.04), 'wood', bev=0.008, axis='y',
          tint=(0.72, 0.5, 0.36) if i % 2 else (0.8, 0.56, 0.4))
for y in (0.24, 0.7):
    B.box((DC, y, Z1 + 0.025), (D1 - D0 - 0.04, 0.05, 0.02), 'wood_deep')
B.box((D1 - 0.06, 0.47, Z1 + 0.04), (0.035, 0.035, 0.025), 'brass')
B.blk((DC, 0.11, Z1 + 0.1), (0.5, 0.05, 0.16), 'stone_warm', bev=0.015, drop=('ny',))
w, h = wk.sign(B, (DC, 1.04, Z1 + 0.05), 'world_lab', height=0.2)
B.blk((DC, 1.04, Z1 + 0.03), (w + 0.04, h + 0.04, 0.03), 'wood_deep', bev=0.01)
PX, PY = 0.46, 0.71
G.card((PX, PY, Z1 + 0.0), (0.28, 0.28), 'room_lab', normal=(0, 0, 1), mat='cards_room')
wk.octo(B, (PX, PY, Z1 - 0.01), (PX, PY, Z1 + 0.05), 0.2, 'brass', caps=(False, False))
wk.octo(B, (PX, PY, Z1 + 0.01), (PX, PY, Z1 + 0.06), 0.16, 'brass', caps=(False, False), r1=0.16)
B.box((PX, PY, Z1 + 0.03), (0.3, 0.025, 0.015), 'wood_deep')
B.box((PX, PY, Z1 + 0.03), (0.025, 0.3, 0.015), 'wood_deep')
for a in range(8):
    t = math.radians(22.5 + a * 45)
    B.box((PX + math.cos(t) * 0.18, PY + math.sin(t) * 0.18, Z1 + 0.055), (0.025, 0.025, 0.01), 'iron')
B.box((-0.72, 0.9, Z1 + 0.06), (0.03, 0.03, 0.12), 'iron')
B.lantern((-0.72, 0.8, Z1 + 0.12), s=0.12, frame='iron', glow_geo=G)

# ------------------------------------------------------------------ the tin shed roof (falls to the back), stovepipe
OV = 0.13
zf, zb = Z1 + OV + 0.02, Z0 - OV
yf, yb = WALL(Z1) + 0.06, WALL(Z0) + 0.06 - OV * 0.31
ang = math.degrees(math.atan2(yf - yb, zf - zb))
L = math.hypot(yf - yb, zf - zb)
n = 13
for i in range(n):
    x = X0 - OV + (i + 0.5) * (X1 - X0 + 2 * OV) / n
    rust = 5 <= i <= 6 or (i == 9)
    mat = 'rust' if rust else ('tin_light' if i % 2 else 'tin')
    B.box((x, (yf + yb) / 2 + (0.012 if i % 2 else 0), (zf + zb) / 2), ((X1 - X0 + 2 * OV) / n + 0.005, 0.03, L), mat,
          rot=(-ang, 0, 0), tint=B.tint(0.05))
B.blk((0, yf - 0.03, zf), (X1 - X0 + 2 * OV + 0.02, 0.06, 0.04), 'iron', bev=0.01)
for (x, z) in ((-0.5, 0.3), (0.2, -0.3)):
    yy = yb + (z - zb) / (zf - zb) * (yf - yb)
    B.blk((x, yy + 0.06, z), (0.12, 0.07, 0.1), 'stone', bev=0.02, rot=(0, rnd.uniform(0, 60), 0), tint=B.tint(0.06))
yp = yb + (-0.11 - zb) / (zf - zb) * (yf - yb)
wk.octy(B, (0.64, yp - 0.05, -0.11), 0.05, 1.83 - yp, 'iron', top=True)
wk.octy(B, (0.64, 1.8, -0.11), 0.08, 0.05, 'iron', top=True, bottom=True)
M.anchor('smoke', (0.64, 1.85, -0.11))

# ------------------------------------------------------------------ the sample crate, bucket of brushes, sieve
CX, CZ = 0.81, 0.96
B.blk((CX, 0.12, CZ), (0.34, 0.24, 0.28), 'wood', bev=0.015, drop=('ny',), tint=(0.85, 0.72, 0.58))
for y in (0.05, 0.2):
    B.box((CX, y, CZ + 0.142), (0.35, 0.035, 0.01), 'wood_deep')
for k, (m, tt) in enumerate((('stone_warm', 0.04), ('clay', 0.035), ('stone', 0.03))):
    B.blk((CX - 0.03 + k * 0.01, 0.255 + k * 0.03, CZ + 0.01), (0.27 - k * 0.06, tt, 0.2 - k * 0.04), m, bev=0.01,
          rot=(0, rnd.uniform(-8, 8), 0))
wk.octy(B, (-0.85, 0.0, 0.98), 0.08, 0.14, 'paint_blue', top=False)
for k in range(3):
    B.beam((-0.85 + (k - 1) * 0.03, 0.1, 0.98), (-0.85 + (k - 1) * 0.06, 0.3, 0.98 + (k - 1) * 0.02), 0.02, h=0.02,
           mat='wood_honey', bev=0.0)
    B.box((-0.85 + (k - 1) * 0.06, 0.31, 0.98 + (k - 1) * 0.02), (0.04, 0.04, 0.03), 'straw')
B.blk((1.06, 0.3, 0.45), (0.04, 0.5, 0.5), 'wood_dark', bev=0.01, rot=(0, 0, -12))
B.box((1.08, 0.3, 0.45), (0.02, 0.42, 0.42), 'iron', tint=(0.7, 0.7, 0.7))
wk.tufts(B, [(-1.15, 0.6), (1.2, 0.9), (-1.1, -0.6), (1.15, -0.5), (0.2, 1.05)], cards=('fern_a', 'flowers_b', 'fern_a'), s=0.8)

M.bake_opts = dict(ao_dist=0.35, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
