"""Otis's stick den on the river bank (NPC home, homeExteriors.js den(), makeHomeHouse('otis')): a mound of
stacked sticks with sticks poking out, a round-top blue door in a light-wood ring, a brass porthole, a
blue fish sign over the door, an anchor, a rope coil and a blue doormat.

Voxel space (VS 0.05): mound about 2.1 x 1.1 x 1.6; the door 0.6 x 0.8 hinged at (-0.3, 0, 0.45)
(userData.parts.door). Painted 'door' node rides the hinge. Hooked in makeHomeHouse.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'w_home_otis'
BUDGET_KB = 40
HINGE = (-0.3, 0.0, 0.45)
DW, DH = 0.6, 0.8

M = pt.Model(ID, seed=9)
B = M.obj('body')
G = M.obj('glow', cast=False)
D = M.obj('door', pivot=HINGE)
rnd = M.rng
CZ = -0.25

# ------------------------------------------------------------------ the den: terraces of stacked sticks (log faces, grain along x)
TIERS = [(0.0, 0.28, 1.05, 0.6, 0.72, 0.74), (0.28, 0.54, 0.96, 0.54, 0.62, 0.68), (0.54, 0.78, 0.8, 0.46, 0.48, 0.6),
         (0.78, 0.96, 0.56, 0.36, 0.32, 0.46), (0.96, 1.1, 0.3, 0.26, 0.0, 0.0)]
for k, (y0, y1, hxa, hza, hxb, hzb) in enumerate(TIERS):
    yc, h = (y0 + y1) / 2, y1 - y0
    mat = 'stick' if k % 2 == 0 else 'wood_dark'
    B.blk((0, yc, CZ), (2 * hxa, h, 2 * hza), 'logs', bev=0.035, drop=('ny',), tint=(0.62, 0.48, 0.38) if k % 2 else (0.78, 0.6, 0.46))
    if hxb:
        if y0 < 0.85:
            for (a, b) in ((-hxb, -0.42), (0.42, hxb)):
                B.blk(((a + b) / 2, yc, CZ + hzb / 2), (b - a, h, hzb), 'logs', bev=0.035, drop=('ny',), tint=(0.72, 0.56, 0.43))
            B.blk((0, yc, CZ - hzb / 2), (2 * hxb, h, hzb), 'logs', bev=0.035, drop=('ny', 'pz'), tint=(0.72, 0.56, 0.43))
        else:
            B.blk((0, yc, CZ), (2 * hxb, h, 2 * hzb), 'logs', bev=0.035, drop=('ny',), tint=(0.72, 0.56, 0.43))
# sticks poking out all round (square, each its own angle), a few mossy tufts
for i in range(16):
    a = i * 2.39
    y = 0.18 + (i * 0.37) % 0.75
    r = 0.95 - y * 0.45
    x0, z0 = math.cos(a) * r, CZ + math.sin(a) * r * 0.62
    if z0 > 0.2 and abs(x0) < 0.55:
        continue  # keep the doorway clear
    d = (math.cos(a + rnd.uniform(-0.4, 0.4)), rnd.uniform(0.05, 0.4), math.sin(a) * 0.7)
    L = rnd.uniform(0.25, 0.42)
    B.beam((x0 - d[0] * 0.15, y, z0 - d[2] * 0.15), (x0 + d[0] * L, y + d[1] * L, z0 + d[2] * L), 0.045, mat='stick', bev=0.0,
           ends='logend_sq_a')
wk.tufts(B, [(-0.5, CZ + 0.2, 0.96), (0.4, CZ - 0.2, 0.96), (0.1, CZ + 0.1, 1.1)], cards=('fern_a',), s=0.6)

# ------------------------------------------------------------------ the light-wood door ring, the dark den behind
FZ = 0.45
B.box((0, 0.48, FZ - 0.05), (DW + 0.04, 0.96, 0.04), 'soot', drop=('ny',))
ring = [(-0.4, 0.0, 0.14, 0.34), (-0.41, 0.34, 0.14, 0.3), (-0.37, 0.64, 0.14, 0.16), (0.4, 0.0, 0.14, 0.34), (0.41, 0.34, 0.14, 0.3),
        (0.37, 0.64, 0.14, 0.16), (-0.26, 0.8, 0.2, 0.12), (0.26, 0.8, 0.2, 0.12), (0.0, 0.86, 0.36, 0.12)]
for (x, y, w, h) in ring:
    B.blk((x, y + h / 2, FZ + 0.1), (w, h - 0.008, 0.26), 'wood_honey', bev=0.03, drop=('ny',) if y == 0 else (), tint=B.tint(0.06))
BW = DW / 3
for i in range(3):
    x = -DW / 2 + BW * (i + 0.5)
    top = DH - (0.1 if i != 1 else 0.0)
    D.blk((x, top / 2 + 0.01, FZ + 0.03), (BW - 0.008, top - 0.01, 0.05), 'navy', bev=0.012, axis='y', drop=('ny',), tint=D.tint(0.05))
for y in (0.2, 0.56):
    D.box((0, y, FZ + 0.062), (DW - 0.08, 0.07, 0.022), 'navy', tint=(0.8, 0.8, 0.85), drop=('nz',))
D.blk((0.2, 0.4, FZ + 0.075), (0.06, 0.06, 0.04), 'brass', bev=0.012, drop=('nz',))

# ------------------------------------------------------------------ the brass porthole (octagon), lit
PX, PY = 0.62, 0.62
pz = CZ + 0.54 + 0.01
wk.octo(B, (PX, PY, pz - 0.02), (PX, PY, pz + 0.07), 0.2, 'brass', up=(0, 1, 0))
G.card((PX, PY, pz + 0.072), (0.26, 0.26), 'room_kitchen', normal=(0, 0, 1), mat='cards_room')
for a in range(4):  # bolts
    t = math.radians(45 + 90 * a)
    B.box((PX + math.cos(t) * 0.16, PY + math.sin(t) * 0.16, pz + 0.075), (0.03, 0.03, 0.02), 'iron', drop=('nz',))

# ------------------------------------------------------------------ the blue fish sign over the door
SY, SZ = 1.08, FZ + 0.22
B.blk((0, SY, SZ - 0.02), (0.5, 0.2, 0.06), 'fish', bev=0.03, tint=(0.9, 1.05, 1.15))
B.steps((-0.3, SY, SZ - 0.02), (0.14, 0.24, 0.05), 2, 'fish', axis='y', inset=0.03)  # the head
for (dy, a) in ((0.07, 35), (-0.07, -35)):
    B.box((0.3, SY + dy, SZ - 0.02), (0.16, 0.06, 0.05), 'paint_blue', rot=(0, 0, a))  # the tail
B.box((-0.24, SY + 0.04, SZ + 0.015), (0.035, 0.035, 0.012), 'ink')
B.box((0, SY - 0.13, SZ - 0.05), (0.04, 0.1, 0.04), 'iron')

# ------------------------------------------------------------------ the anchor, the rope coil, the doormat
AX, AZ = -0.7, FZ + 0.12
B.blk((AX, 0.25, AZ), (0.05, 0.46, 0.05), 'iron', bev=0.0, axis='y')
B.blk((AX, 0.45, AZ), (0.22, 0.05, 0.05), 'iron', bev=0.0)
B.blk((AX, 0.06, AZ), (0.34, 0.06, 0.06), 'iron', bev=0.0, drop=('ny',))
for x in (-0.17, 0.17):
    B.box((AX + x, 0.12, AZ), (0.05, 0.12, 0.05), 'iron', rot=(0, 0, -30 if x < 0 else 30))
B.box((AX, 0.52, AZ), (0.1, 0.07, 0.04), 'iron_light')
for k in range(2):
    r = 0.16 - k * 0.045
    for i in range(8):
        a0, a1 = math.radians(22.5 + 45 * i), math.radians(22.5 + 45 * (i + 1))
        p0 = (0.56 + math.cos(a0) * r, 0.025 + k * 0.045, FZ + 0.22 + math.sin(a0) * r * 0.8)
        p1 = (0.56 + math.cos(a1) * r, 0.025 + k * 0.045, FZ + 0.22 + math.sin(a1) * r * 0.8)
        B.beam(p0, p1, 0.045, mat='straw', bev=0.0, tint=(1.05, 0.95, 0.8))
for i in range(6):
    B.box((-0.33 + i * 0.13, 0.008, FZ + 0.4), (0.12, 0.016, 0.16), 'paint_blue' if i % 2 else 'navy', drop=('ny',))
wk.tufts(B, [(-1.05, 0.15), (1.05, -0.1), (-0.9, -0.8), (0.95, -0.75)], cards=('fern_a', 'fern_a', 'flowers_b'), s=0.8)

M.bake_opts = dict(ao_dist=0.35, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
