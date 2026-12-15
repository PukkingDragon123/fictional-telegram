"""The turtle's house in the grotto behind the falls (deepZone.js houseModel): river-stone walls with
moss at the foot and the eaves, an arched plank door in a pale stone frame, two round (octagon) lit
windows in wooden rings with flower boxes, a great green turtle-shell roof (terraced octagon dome,
squashed front to back, dark scute seams in a staggered pattern, pale plate centres, moss on top),
a river-stone chimney (anchor 'smoke'), two lanterns on posts by the door, stepping stones.

Voxel space (0.1, pivot 0): walls x -2.3..2.4, z -1.8..0.1 (front +z), 2.3 high; door x -0.5..0.6,
arch to 1.4; windows at x -1.35 / 1.45, y 1.25, r 0.32 (ring 0.44); shell centre (0.05, 2.2, -0.85),
2.75 x 1.35 half-axes, 1.35 high; chimney x 1.4..1.9, z -1.2..-0.7, to 4.0; smoke (1.6, 4.0, -1.0).
Hooked in deepZone.js (the house group).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402
import blocky as bk  # noqa: E402

ID = 'w_deephouse'
BUDGET_KB = 55
pt.MATS.setdefault('shell', ('trim', 'lit', 0x5a8a30))
pt.MATS.setdefault('shell_b', ('trim', 'lit', 0x4a7a28))
pt.MATS.setdefault('shell_c', ('trim', 'lit', 0x6a9a3a))
pt.MATS.setdefault('shell_dark', ('trim', 'lit', 0x1e2a14))
pt.MATS.setdefault('shell_hi', ('trim', 'lit', 0xa8c860))
pt.MATS.setdefault('river_stone', ('rock', 'lit', 0x8a9088))

M = pt.Model(ID, seed=79)
B = M.obj('body')
G = M.obj('glow', cast=False)
rnd = M.rng
X0, X1, Z0, Z1, H = -2.3, 2.4, -1.8, 0.1, 2.25
XC, ZC = (X0 + X1) / 2, (Z0 + Z1) / 2
F = bk.Face('front', Z1)

# ------------------------------------------------------------------ walls: river stone, a footing course, moss
B.blk((XC, H / 2, ZC), (X1 - X0, H, Z1 - Z0), 'river_stone', bev=0.03, drop=('ny',), tint=B.tint(0.03))
for (z, face) in ((Z1, 1), (Z0, -1)):
    x = X0
    while x < X1 - 0.05:
        w = min(rnd.uniform(0.34, 0.6), X1 - x)
        B.blk((x + w / 2, 0.13, z + face * 0.03), (w - 0.02, 0.26, 0.1), 'river_stone', bev=0.03, drop=('ny',),
              tint=B.tint(0.08, (0.9, 0.92, 0.88)), rot=(0, rnd.uniform(-3, 3), 0))
        x += w
for k in range(26):  # proud stones in the front wall, avoiding the door and windows
    x, y = rnd.uniform(X0 + 0.15, X1 - 0.15), rnd.uniform(0.4, H - 0.2)
    if abs(x - 0.05) < 0.75 and y < 1.6 or any(abs(x - wx) < 0.55 and abs(y - 1.25) < 0.55 for wx in (-1.35, 1.45)):
        continue
    w = rnd.uniform(0.18, 0.34)
    B.blk((x, y, Z1 + 0.015), (w, w * rnd.uniform(0.55, 0.8), 0.05), 'river_stone', bev=0.015, tint=B.tint(0.1, (0.95, 0.97, 0.93)))
for (x, z) in ((X0 - 0.02, 0.0), (X1 + 0.02, 0.0)):  # moss at the foot of the side walls
    B.blk((x, 0.12, ZC), (0.08, 0.24, Z1 - Z0 - 0.2), 'moss', bev=0.02, tint=B.tint(0.08))
for i in range(9):
    x = X0 + 0.25 + i * 0.52 + rnd.uniform(-0.1, 0.1)
    if abs(x - 0.05) > 0.7:
        B.blk((x, 0.3 + rnd.uniform(0, 0.1), Z1 + 0.06), (rnd.uniform(0.2, 0.4), rnd.uniform(0.12, 0.22), 0.06), 'moss', bev=0.02,
              tint=B.tint(0.1))

# ------------------------------------------------------------------ the arched door in its stone frame
DX, DY, DR = 0.05, 0.85, 0.52


def arch(cx, yb, r, y0=0.0, n=4):
    pts = [(cx - r, y0), (cx + r, y0), (cx + r, yb)]
    for i in range(1, n):
        a = math.radians(i * 180 / n)
        pts.append((cx + math.cos(a) * r, yb + math.sin(a) * r))
    pts.append((cx - r, yb))
    return pts


B.poly([(x, y, Z1 + 0.04) for (x, y) in arch(DX, DY, DR + 0.13)], 'stone_warm', thick=0.08, tint=(1.05, 1.02, 0.95))
B.poly([(x, y, Z1 + 0.06) for (x, y) in arch(DX, DY, DR, y0=0.06)], 'wood', thick=0.03, tint=(0.75, 0.52, 0.36))
for i in range(-2, 3):
    x = DX + i * 0.2
    top = DY + math.sqrt(max(0.0, DR * DR - (x - DX) ** 2)) * 0.95
    B.box((x, (0.06 + top) / 2, Z1 + 0.065), (0.02, top - 0.08, 0.01), 'wood_deep')
for y in (0.35, 0.9):
    B.box((DX, y, Z1 + 0.072), (2 * DR - 0.1, 0.05, 0.02), 'iron')
B.box((DX + 0.32, 0.7, Z1 + 0.09), (0.06, 0.06, 0.04), 'brass')
B.blk((DX, 0.04, Z1 + 0.18), (1.3, 0.08, 0.26), 'stone_warm', bev=0.02, drop=('ny',))

# ------------------------------------------------------------------ the round windows, flower boxes, lanterns
for wx in (-1.35, 1.45):
    wk.octo(B, (wx, 1.25, Z1 - 0.01), (wx, 1.25, Z1 + 0.07), 0.44, 'wood', tint=(0.78, 0.55, 0.36), caps=(False, True))
    wk.octo(G, (wx, 1.25, Z1 + 0.0), (wx, 1.25, Z1 + 0.075), 0.32, 'lamp', caps=(False, True))
    B.box((wx, 1.25, Z1 + 0.085), (0.64, 0.035, 0.02), 'wood_deep')
    B.box((wx, 1.25, Z1 + 0.085), (0.035, 0.64, 0.02), 'wood_deep')
    bk.flower_box(B, F, wx, 0.72, 0.78, flowers='flowers_a', box='wood_dark')
for lx in (-0.75, 0.85):
    B.blk((lx, 0.5, Z1 + 0.25), (0.08, 1.0, 0.08), 'wood_dark', bev=0.012, axis='y', drop=('ny',))
    B.box((lx, 1.02, Z1 + 0.25), (0.14, 0.04, 0.14), 'iron')
    B.box((lx, 1.12, Z1 + 0.25), (0.11, 0.16, 0.11), 'iron', tint=(0.6, 0.6, 0.6))
    G.box((lx, 1.12, Z1 + 0.25), (0.08, 0.13, 0.115), 'lamp')
    G.box((lx, 1.12, Z1 + 0.25), (0.115, 0.13, 0.08), 'lamp')
    B.box((lx, 1.23, Z1 + 0.25), (0.15, 0.04, 0.15), 'iron')
for k in range(3):
    B.blk((DX + rnd.uniform(-0.08, 0.08), 0.025, Z1 + 0.42 + k * 0.4), (0.42, 0.05, 0.3), 'river_stone', bev=0.02,
          rot=(0, rnd.uniform(-12, 12), 0), drop=('ny',), tint=B.tint(0.08))

# ------------------------------------------------------------------ the shell roof
SX, SY, SZ = XC, H - 0.05, ZC + 0.05
SQ = 0.5
B.lathe((SX, SY, SZ), [(2.85, 0.0), (2.85, 0.1), (2.8, 0.12)], 'shell_dark', sides=8, phase=22.5, squash=SQ, close_bottom=True)
TIERS = [(2.7, 0.12, 0.52), (2.18, 0.52, 0.88), (1.56, 0.88, 1.16), (0.86, 1.16, 1.36)]
SHELL = ('shell', 'shell_b', 'shell_c')
for k, (r, y0, y1) in enumerate(TIERS):
    r1 = TIERS[k + 1][0] + 0.12 if k + 1 < len(TIERS) else 0.0
    ph = 22.5 + (k % 2) * 22.5
    prof = [(r, y0), (r * 0.94, y1), (r1, y1)] if r1 else [(r, y0), (r * 0.9, y1), (0.0, y1)]
    B.lathe((SX, SY, SZ), prof, 'shell_dark', sides=8, phase=ph, squash=SQ)  # the seams
    for s8 in range(8):  # a plate on each face (the scutes), a pale boss in the middle
        a0, a1 = math.radians(ph + s8 * 45), math.radians(ph + (s8 + 1) * 45)
        rm = r * 0.97
        p0 = (math.cos(a0) * rm, math.sin(a0) * rm * SQ)
        p1 = (math.cos(a1) * rm, math.sin(a1) * rm * SQ)
        tx, tz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(tx, tz)
        nx, nz = tz / L, -tx / L
        if nx * (p0[0] + p1[0]) + nz * (p0[1] + p1[1]) < 0:
            nx, nz = -nx, -nz
        cx, cz = (p0[0] + p1[0]) / 2 + nx * 0.02, (p0[1] + p1[1]) / 2 + nz * 0.02
        yaw = math.degrees(math.atan2(-tz, tx))
        B.box((SX + cx, SY + (y0 + y1) / 2 + 0.01, SZ + cz), (L * 0.88, (y1 - y0) * 0.78, 0.04), SHELL[(s8 + k) % 3],
              rot=(0, yaw, 0), tint=B.tint(0.05))
        B.box((SX + cx + nx * 0.02, SY + (y0 + y1) / 2 + 0.01, SZ + cz + nz * 0.02), (L * 0.36, (y1 - y0) * 0.34, 0.03), 'shell_hi',
              rot=(0, yaw, 0), tint=B.tint(0.06))
for (x, z, w) in ((-0.5, -0.85, 0.55), (0.4, -0.7, 0.4), (0.0, -1.0, 0.35), (-1.2, -0.8, 0.3)):
    B.blk((SX + x, SY + 1.38, z), (w, 0.06, w * 0.6), 'moss', bev=0.02, tint=B.tint(0.1))

# ------------------------------------------------------------------ the chimney, ferns round the foot
sm = bk.chimney(B, 1.65, -1.0, 2.5, 3.85, w=0.48, mat='river_stone', cap='stone_dark', pots=1, lean=0.03)
M.anchor('smoke', tuple(sm) if sm else (1.6, 4.0, -1.0))
wk.tufts(B, [(X0 - 0.2, 0.3), (X1 + 0.2, 0.3), (X0 - 0.15, -1.2), (X1 + 0.2, -1.0), (-0.45, 0.35), (0.6, 0.4)],
         cards=('fern_a', 'flowers_b', 'fern_a'), s=1.0)

M.bake_opts = dict(ao_dist=0.5, ao_rays=24, ao_strength=0.55, base_dark=0.86, base_h=0.4, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
