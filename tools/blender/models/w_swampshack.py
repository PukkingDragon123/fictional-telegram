"""The Swamp Shack (map landmark 3 x 2, landmarkModels.js swampshack()): a weathered grey board shack on a
deck on mossy stilts, a blue patch, a door, a lit window with a crooked green shutter, a fishing net with a
float, a rusty corrugated tin shed roof dripping Spanish moss, a stovepipe, a porch railing, stairs down the
right, a rocking chair, a moonshine jug, a bucket, a rope coil, a frog on the rail, a lantern on a bracket
(part0, sways), an orange canoe tied to a stilt, cattails and lily pads.

Voxel landmark space (cell centre = v * 0.1): deck y 0.8..0.9 over x -1.3..0.4, z -0.9..0.7; shack
x -1.2..0.2, z -0.8..-0.1, walls to 1.8; the roof rises to the front (1.9 -> 2.4). Hooked in world.js.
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

pt.MATS.setdefault('tin', ('metal', 'lit', 0xa8aeb0))
pt.MATS.setdefault('rust', ('metal', 'lit', 0xb86a3a))
pt.MATS.setdefault('canoe', ('boards', 'lit', 0xe0643a))
pt.MATS.setdefault('spanish_moss', ('trim', 'lit', 0x9ab080))

ID = 'w_swampshack'
BUDGET_KB = 50

M = pt.Model(ID, seed=37)
B = M.obj('body')
G = M.obj('glow', cast=False)
P0 = M.obj('part0', pivot=(-1.0, 2.0, 0.7))
rnd = M.rng

DY = 0.85  # deck top
SX0, SX1, SZ0, SZ1 = -1.25, 0.25, -0.85, -0.05
WALL_TOP = 1.85
ROOF_Z0 = SZ0 - 0.18
ROOF_AT = lambda z: WALL_TOP + 0.04 + (z - ROOF_Z0) * 0.4  # noqa: E731  the shed roof's underside over z

# ------------------------------------------------------------------ mud, stilts with moss and braces, the deck
for (x, z, s) in ((-1.4, 0.4, 0.5), (0.6, -0.6, 0.6), (-0.3, 0.85, 0.4), (1.1, 0.3, 0.5), (-1.3, -0.7, 0.5)):
    B.blk((x, 0.01, z), (s, 0.02, s * 0.7), 'soil', bev=0.0, drop=('ny',), rot=(0, rnd.uniform(0, 90), 0), tint=B.tint(0.08))
for x in (-1.2, -0.4, 0.3):
    for z in (-0.8, -0.1, 0.6):
        B.blk((x, DY / 2 - 0.03, z), (0.1, DY - 0.06, 0.1), 'swamp_wood', bev=0.015, axis='y', drop=('ny',), tint=B.tint(0.06),
              lean=(rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03)))
        B.box((x, 0.1, z), (0.12, 0.2, 0.12), 'moss', drop=('ny',))
for z in (-0.8, -0.1, 0.6):
    B.beam((-1.2, 0.12, z), (-0.4, 0.62, z), 0.04, mat='grey_wood', bev=0.0)
    B.beam((-0.4, 0.12, z), (0.3, 0.62, z), 0.04, mat='grey_wood', bev=0.0)
for i in range(9):  # deck boards (each its own grey)
    z0 = -0.92 + i * 0.18
    B.blk((-0.45, DY - 0.03, z0 + 0.09), (1.78, 0.06, 0.17), 'grey_wood', bev=0.01, axis='x', tint=B.tint(0.08), sag=0.01)
B.blk((-0.45, DY - 0.1, 0.72), (1.8, 0.1, 0.06), 'wood_deep', bev=0.01)

# ------------------------------------------------------------------ the shack: weathered vertical boards, a blue patch
for (side, at, a0, a1) in (('front', SZ1, SX0, SX1), ('back', SZ0, SX0, SX1), ('east', SX1, SZ0, SZ1), ('west', SX0, SZ0, SZ1)):
    F = bk.Face(side, at)
    n = max(3, int((a1 - a0) / 0.16))
    bw = (a1 - a0) / n
    for i in range(n):
        u = a0 + bw * (i + 0.5)
        if side == 'front' and -0.78 < u < -0.42:
            continue  # the door
        if side == 'front' and -1.16 < u < -0.84:
            bk._blk(B, F, u, DY + 0.18, -0.04, bw - 0.01, 0.36, 0.06, 'grey_wood', bev=0.01, axis='y', drop=('nz',), tint=B.tint(0.1))
            bk._blk(B, F, u, WALL_TOP - 0.12, -0.04, bw - 0.01, 0.24, 0.06, 'grey_wood', bev=0.01, axis='y', drop=('nz',), tint=B.tint(0.1))
            continue  # the window
        zz = u if side in ('east', 'west') else at
        top = ROOF_AT(zz) - 0.03
        bk._blk(B, F, u, (DY + top) / 2, -0.04, bw - 0.012, top - DY, 0.06, 'grey_wood', bev=0.01, axis='y', drop=('nz', 'ny'),
                tint=B.tint(0.1), lean=(rnd.uniform(-0.006, 0.006), 0))
front = bk.Face('front', SZ1)
bk._box(B, front, -0.1, DY + 0.45, 0.0, 0.3, 0.36, 0.02, 'paint_blue', drop=('nz',))
for (u, v) in ((-0.2, DY + 0.6), (0.0, DY + 0.32)):
    bk._box(B, front, u, v, 0.015, 0.03, 0.03, 0.02, 'iron', drop=('nz',))
# the door
for i in range(3):
    bk._blk(B, front, -0.72 + i * 0.12, DY + 0.38, -0.06, 0.115, 0.76, 0.05, 'wood_dark', bev=0.01, axis='y', drop=('nz', 'ny'), tint=B.tint(0.06))
bk._box(B, front, -0.6, DY + 0.4, -0.03, 0.34, 0.06, 0.02, 'wood_deep', drop=('nz',))
bk._box(B, front, -0.5, DY + 0.45, -0.02, 0.04, 0.04, 0.03, 'brass')
bk._box(B, front, -0.6, DY + 0.08, -0.11, 0.36, 0.02, 0.02, 'soot')
# the window: lit, a crooked green shutter
G.quad([(-1.16, DY + 0.36, SZ1 - 0.05), (-0.84, DY + 0.36, SZ1 - 0.05), (-0.84, DY + 0.72, SZ1 - 0.05), (-1.16, DY + 0.72, SZ1 - 0.05)],
       pt.sheet_mat('cards_room', 'room_kitchen'), uv=pt.card_sub('room_kitchen', 0.1, 0.1, 0.9, 0.9))
bk._box(B, front, -1.0, DY + 0.56, -0.02, 0.34, 0.04, 0.03, 'wood_deep', drop=('nz',))
bk._blk(B, front, -1.2, DY + 0.5, 0.02, 0.13, 0.42, 0.03, 'green', bev=0.01, axis='y', rot=(0, 0, 9), tint=(0.8, 0.9, 0.8))
bk._blk(B, front, -0.79, DY + 0.55, 0.02, 0.1, 0.38, 0.03, 'green', bev=0.01, axis='y', rot=(0, 0, -16), tint=(0.8, 0.9, 0.8))
# the fishing net (a criss-cross of twine) and its float
for k in range(4):
    bk._box(B, front, 0.12, DY + 0.2 + k * 0.12, 0.02, 0.26, 0.015, 0.01, 'straw', rot=(0, 0, 25))
    bk._box(B, front, 0.12, DY + 0.2 + k * 0.12, 0.02, 0.26, 0.015, 0.01, 'straw', rot=(0, 0, -25))
bk._blk(B, front, 0.1, DY + 0.38, 0.05, 0.07, 0.07, 0.05, 'paper', bev=0.012)

# ------------------------------------------------------------------ the rusty corrugated tin roof (rises to the front), moss
RZ0, RZ1 = SZ0 - 0.18, SZ1 + 0.3
ROOF0, ROOF1 = WALL_TOP + 0.04, WALL_TOP + 0.04 + (RZ1 - RZ0) * 0.4
ang = -math.degrees(math.atan2(ROOF1 - ROOF0, RZ1 - RZ0))
ncor = 11
for i in range(ncor):
    x = SX0 - 0.2 + (SX1 - SX0 + 0.4) * (i + 0.5) / ncor
    rust = rnd.random() < 0.3
    B.blk((x, (ROOF0 + ROOF1) / 2 + (0.02 if i % 2 else 0.0), (RZ0 + RZ1) / 2), ((SX1 - SX0 + 0.4) / ncor + 0.006, 0.03, RZ1 - RZ0 + 0.04),
          'rust' if rust else 'tin', bev=0.0, rot=(ang, 0, 0), tint=B.tint(0.06))
for i in range(9):  # Spanish moss off the front edge
    x = SX0 - 0.15 + i * (SX1 - SX0 + 0.3) / 8
    L = rnd.uniform(0.08, 0.24)
    B.box((x, ROOF1 - 0.02 - L / 2, RZ1 + 0.01), (0.04, L, 0.02), 'spanish_moss', tint=B.tint(0.08))
# the stovepipe
wk.octy(B, (-0.9, WALL_TOP, -0.6), 0.05, 0.85, 'iron', top=False)
B.blk((-0.9, WALL_TOP + 0.88, -0.6), (0.18, 0.04, 0.18), 'iron', bev=0.01)
M.anchor('chimney', (-0.9, WALL_TOP + 0.95, -0.6))

# ------------------------------------------------------------------ the porch rail (a gap at the stairs), the stairs down the right
for (x0, x1, z) in ((-1.3, 0.25, 0.68),):
    B.blk(((x0 + x1) / 2, DY + 0.36, z), (x1 - x0, 0.05, 0.05), 'grey_wood', bev=0.0, sag=0.01)
    for k in range(6):
        x = x0 + (x1 - x0) * k / 5
        B.box((x, DY + 0.18, z), (0.05, 0.36, 0.05), 'grey_wood', drop=('ny',))
B.blk((-1.3, DY + 0.36, -0.12), (0.05, 0.05, 1.6), 'grey_wood', bev=0.0)
for z in (-0.9, -0.5, 0.2):
    B.box((-1.3, DY + 0.18, z), (0.05, 0.36, 0.05), 'grey_wood', drop=('ny',))
for i in range(5):
    y = DY - 0.1 - i * 0.16
    B.blk((0.5 + i * 0.1, y, 0.45), (0.12, 0.04, 0.34), 'grey_wood', bev=0.0, tint=B.tint(0.08))
B.beam((0.42, DY, 0.29), (0.95, 0.0, 0.29), 0.04, mat='wood_deep', bev=0.0)
B.beam((0.42, DY, 0.61), (0.95, 0.0, 0.61), 0.04, mat='wood_deep', bev=0.0)

# ------------------------------------------------------------------ porch clutter: rocking chair, jug, bucket, rope coil, frog
CX, CZ = -1.0, 0.3
for (dx, dz) in ((-0.1, -0.08), (0.1, -0.08), (-0.1, 0.08), (0.1, 0.08)):
    B.box((CX + dx, DY + 0.1, CZ + dz), (0.035, 0.2, 0.035), 'wood_dark', drop=('ny',))
B.blk((CX, DY + 0.22, CZ), (0.26, 0.04, 0.22), 'wood_dark', bev=0.01)
B.blk((CX, DY + 0.42, CZ - 0.1), (0.26, 0.36, 0.04), 'wood_dark', bev=0.01, rot=(-10, 0, 0))
B.blk((-0.65, DY + 0.1, 0.4), (0.12, 0.2, 0.12), 'paper', bev=0.02, tint=(0.95, 0.85, 0.65))  # moonshine jug
B.box((-0.62, DY + 0.24, 0.4), (0.04, 0.06, 0.04), 'wood_dark')
B.box((-0.58, DY + 0.16, 0.46), (0.02, 0.04, 0.02), 'ink')
wk.octy(B, (-0.3, DY, 0.4), 0.11, 0.2, 'iron_light', top=False)  # the bucket
B.box((-0.3, DY + 0.19, 0.4), (0.18, 0.02, 0.02), 'iron')
for k in range(2):  # the rope coil
    r = 0.14 - k * 0.04
    for i in range(8):
        a0, a1 = math.radians(22.5 + 45 * i), math.radians(67.5 + 45 * i)
        B.beam((math.cos(a0) * r, DY + 0.02 + k * 0.04, 0.4 + math.sin(a0) * r), (math.cos(a1) * r, DY + 0.02 + k * 0.04, 0.4 + math.sin(a1) * r),
               0.04, mat='straw', bev=0.0)
B.blk((-0.4, DY + 0.42, 0.68), (0.1, 0.06, 0.08), 'leaf', bev=0.015)  # the frog on the rail
B.box((-0.4, DY + 0.47, 0.71), (0.06, 0.03, 0.03), 'leaf_dark')
for x in (-0.43, -0.37):
    B.box((x, DY + 0.48, 0.725), (0.02, 0.02, 0.01), 'ink')

# ------------------------------------------------------------------ the lantern on a bracket off the front-left post (part0 sways)
B.blk((-1.3, DY + 0.9, 0.7), (0.06, 0.9, 0.06), 'wood_deep', bev=0.0, axis='y')
B.box((-1.15, DY + 1.3, 0.7), (0.26, 0.03, 0.03), 'iron')
P0.lantern((-1.0, 1.85, 0.7), 0.13)
P0.box((-1.0, 1.96, 0.7), (0.02, 0.06, 0.02), 'iron')

# ------------------------------------------------------------------ the canoe tied to the front-right stilt, cattails, lily pads
for (x0, x1, w, y) in ((0.6, 1.4, 0.18, 0.06),):
    B.blk(((x0 + x1) / 2, y, 0.75), (x1 - x0 - 0.2, 0.1, w + 0.02), 'canoe', bev=0.02, drop=('ny',))
    B.steps((x0 + 0.06, y + 0.05, 0.75), (0.16, 0.12, w - 0.02), 2, 'canoe', axis='x', inset=0.03)
    B.steps((x1 - 0.06, y + 0.05, 0.75), (0.16, 0.12, w - 0.02), 2, 'canoe', axis='x', inset=0.03)
    B.box(((x0 + x1) / 2, y + 0.065, 0.75), (x1 - x0 - 0.3, 0.02, w - 0.06), 'wood_deep', drop=('ny',))
    B.box(((x0 + x1) / 2, y + 0.08, 0.75), (0.04, 0.03, w), 'wood_honey')
B.beam((0.85, 0.12, 0.7), (1.2, 0.3, 0.8), 0.03, mat='wood_honey', bev=0.0)  # the paddle
B.beam((0.33, 0.6, 0.62), (0.62, 0.3, 0.72), 0.02, mat='straw', bev=0.0)  # the tie rope
for (x, z) in ((-1.5, 0.8), (-1.4, 0.3), (1.2, -0.4), (1.3, -0.8), (-1.5, -0.6), (0.9, 0.3)):
    h = rnd.uniform(0.35, 0.55)
    for k in range(3):
        dx, dz = (k - 1) * 0.04, (k % 2) * 0.03
        B.beam((x + dx, 0, z + dz), (x + dx * 1.6, h - k * 0.06, z + dz), 0.02, mat='leaf', bev=0.0)
        B.blk((x + dx * 1.6, h - k * 0.06 - 0.06, z + dz), (0.035, 0.11, 0.035), 'wood_deep', bev=0.0, axis='y', tint=(0.9, 0.7, 0.6))
for (x, z) in ((0.9, -0.2), (1.1, 0.1), (-1.4, -0.2)):
    B.blk((x, 0.012, z), (0.14, 0.02, 0.14), 'leaf', bev=0.0, rot=(0, rnd.uniform(0, 90), 0))
wk.tufts(B, [(-1.45, 0.0), (1.4, -0.1), (0.7, -0.9), (-0.8, 0.85)], cards=('fern_a',), s=0.8)

M.bake_opts = dict(ao_dist=0.35, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
