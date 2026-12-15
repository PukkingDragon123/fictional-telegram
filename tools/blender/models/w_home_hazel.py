"""Hazel's bakery cottage (NPC home, homeExteriors.js bakery(), makeHomeHouse('hazel')): cream timber-frame
walls on a stone footing, a pink gable roof, a brick chimney, a red round-top door with a step, a big lit
shop window with two pies on the sill under a pink-and-white striped awning, a round pie sign over the
door and two flour sacks.

Voxel space (VS 0.05): walls x -0.9..0.9, z -0.6..0.5, 1.1 tall; the door 0.5 x 0.75 hinged at
(-0.6, 0.05, 0.4) (userData.parts.door). Painted 'door' node rides the hinge. Hooked in makeHomeHouse.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402
import blocky as bk  # noqa: E402
from mathutils import Vector  # noqa: E402


ID = 'w_home_hazel'
BUDGET_KB = 40
HINGE = (-0.6, 0.05, 0.4)

M = pt.Model(ID, seed=17)
B = M.obj('body')
G = M.obj('glow', cast=False)
GL = M.obj('glass', cast=False)
D = M.obj('door', pivot=HINGE)
rnd = M.rng

X0, X1, Z0, Z1 = -0.9, 0.9, -0.6, 0.5
WALL = 1.12
FOOT = 0.16
front, back, east, west = bk.Face('front', Z1), bk.Face('back', Z0), bk.Face('east', X1), bk.Face('west', X0)

bk.stone_plinth(B, X0, X1, Z0, Z1, h=FOOT, out=0.03, min_len=0.25, max_len=0.45)
# walls: cream plaster slabs; the front wall in pieces round the door (x -0.6..-0.1) and the shop window
T = 0.1
B.blk((0, (FOOT + WALL) / 2, Z0 + T / 2), (X1 - X0, WALL - FOOT, T), 'plaster', bev=0.02, drop=('ny', 'pz'), tint=B.tint(0.03))
for x in (X0 + T / 2, X1 - T / 2):
    B.blk((x, (FOOT + WALL) / 2, (Z0 + Z1) / 2), (T, WALL - FOOT, Z1 - Z0 - 2 * T), 'plaster', bev=0.02, drop=('ny', 'px' if x < 0 else 'nx'),
          tint=B.tint(0.03))
zc = Z1 - T / 2
for (a, b, y0, y1) in ((X0, -0.62, FOOT, WALL), (-0.08, 0.02, FOOT, WALL), (0.74, X1, FOOT, WALL), (-0.62, -0.08, 0.86, WALL),
                       (0.02, 0.74, FOOT, 0.3), (0.02, 0.74, 0.72, WALL)):
    B.blk(((a + b) / 2, (y0 + y1) / 2, zc), (b - a, y1 - y0, T), 'plaster', bev=0.015, drop=('ny', 'nz'), tint=B.tint(0.03))
B.box((-0.35, 0.5, Z1 - T - 0.01), (0.56, 0.8, 0.02), 'soot', drop=('pz',))
# the timber frame: dark posts, a mid rail and a top plate, each a little wonky
for (F, a0, a1) in ((front, X0, X1), (back, X0, X1), (east, Z0, Z1), (west, Z0, Z1)):
    n = 4 if F in (front, back) else 2
    for i in range(n + 1):
        u = a0 + (a1 - a0) * i / n
        if F is front and -0.62 < u < 0.74:
            continue
        bk._blk(B, F, u, (FOOT + WALL) / 2, 0.01, 0.08, WALL - FOOT, 0.05, 'wood_deep', bev=0.012, axis='y', drop=('nz', 'ny'),
                tint=B.tint(0.05), lean=(rnd.uniform(-0.008, 0.008), 0))
    for v in (0.6, WALL - 0.04):
        if F is front and v < 0.8:
            for (a, b) in ((X0, -0.66), (0.78, X1)):
                bk._box(B, F, (a + b) / 2, v, 0.012, b - a, 0.07, 0.05, 'wood_deep', drop=('nz',))
            continue
        bk._blk(B, F, (a0 + a1) / 2, v, 0.012, a1 - a0, 0.07, 0.05, 'wood_deep', bev=0.012, drop=('nz',), tint=B.tint(0.04), sag=0.006)
    bk._box(B, F, (a0 + a1) / 2, FOOT + 0.03, 0.012, a1 - a0, 0.06, 0.05, 'wood_deep', drop=('nz', 'ny'))

# ------------------------------------------------------------------ the pink roof (ridge along x), cream gables, a brick chimney
roof = bk.gable_roof(B, X0 - 0.14, X1 + 0.14, Z0, Z1, WALL, pitch=48, over=0.16, flare=12, rows=3, sag=0.03,
                     mat='shingles_pink', ridge_mat='ridge_pink', pieces=(2, 3))
for x, out in ((X0, -1), (X1, 1)):
    bk.gable_infill(B, x, Z0, Z1, WALL - 0.02, roof, out=out, mat='plaster', step=0.14, depth=0.08)
ytop = bk.chimney(B, 0.56, -0.22, WALL + 0.2, 2.0, w=0.26, mat='brick', cap='stone_dark', pots=1, lean=0.02)
M.anchor('chimney', tuple(ytop) if ytop is not None else (0.56, 2.05, -0.22))
# a little round window in the east gable
wk.octo(B, (X1 + 0.02, WALL + 0.32, -0.05), (X1 + 0.08, WALL + 0.32, -0.05), 0.11, 'trim', up=(0, 1, 0))
G.card((X1 + 0.085, WALL + 0.32, -0.05), (0.14, 0.14), 'room_hall', normal=(1, 0, 0), mat='cards_room')

# ------------------------------------------------------------------ the red round-top door (on its hinge) and the step
DW, DH = 0.5, 0.75
for i in range(3):
    bw = DW / 3
    x = -0.6 + bw * (i + 0.5)
    top = DH - (0.08 if i != 1 else 0.0)
    D.blk((x, 0.05 + top / 2, 0.425), (bw - 0.008, top, 0.05), 'red', bev=0.012, axis='y', drop=('ny',), tint=D.tint(0.05), wonk=0.002)
for y in (0.25, 0.6):
    D.box((-0.35, y, 0.457), (DW - 0.07, 0.06, 0.02), 'red', tint=(0.8, 0.8, 0.8), drop=('nz',))
D.blk((-0.18, 0.42, 0.47), (0.05, 0.05, 0.035), 'brass', bev=0.01, drop=('nz',))
for u in (-0.64, -0.06):
    bk._blk(B, front, u, 0.46, 0.01, 0.08, 0.84, 0.08, 'trim', bev=0.015, axis='y', drop=('nz', 'ny'))
bk._blk(B, front, -0.35, 0.9, 0.02, 0.7, 0.12, 0.12, 'trim_shade', bev=0.015, drop=('nz',))
B.blk((-0.35, 0.03, Z1 + 0.12), (0.66, 0.06, 0.22), 'stone_warm', bev=0.02, drop=('ny',), tint=B.tint(0.05))

# ------------------------------------------------------------------ the shop window: lit, two pies on the sill, a striped awning
bk.window(B, G, GL, front, 0.38, 0.32, 0.7, 0.62, room='room_kitchen', panes=(2, 1), recess=0.05, frame='paint_cream',
          sill='wood_honey', head='trim_shade')
for x in (0.2, 0.55):  # pies: chunky octagon crusts with a cherry middle
    wk.octy(B, (x, 0.3, Z1 + 0.1), 0.1, 0.05, 'beer', tint=(0.95, 0.8, 0.6))
    B.box((x, 0.36, Z1 + 0.1), (0.07, 0.02, 0.07), 'velvet')
AW0, AW1 = 0.0, 0.76
for i in range(8):  # stripes, alternating, sloping out from the wall
    x0 = AW0 + (AW1 - AW0) * i / 8
    B.blk((x0 + (AW1 - AW0) / 16, 0.82, Z1 + 0.13), ((AW1 - AW0) / 8 + 0.004, 0.03, 0.28), 'pink_paint' if i % 2 == 0 else 'cream',
          bev=0.0, rot=(28, 0, 0))
for i in range(8):
    x0 = AW0 + (AW1 - AW0) * i / 8
    B.box((x0 + (AW1 - AW0) / 16, 0.72, Z1 + 0.25), ((AW1 - AW0) / 8, 0.08, 0.02), 'pink_paint' if i % 2 == 0 else 'cream')

# ------------------------------------------------------------------ the round pie sign over the door
B.blk((-0.35, 1.0, Z1 + 0.12), (0.04, 0.04, 0.26), 'wood_deep', bev=0.0)
B.box((-0.35, 0.95, Z1 + 0.22), (0.02, 0.08, 0.02), 'iron')
wk.octo(B, (-0.35, 0.8, Z1 + 0.2), (-0.35, 0.8, Z1 + 0.25), 0.15, 'beer', up=(0, 1, 0), tint=(0.95, 0.8, 0.6))
B.box((-0.35, 0.82, Z1 + 0.255), (0.12, 0.05, 0.01), 'velvet')
B.box((-0.35, 0.82, Z1 + 0.19), (0.12, 0.05, 0.01), 'velvet')

# ------------------------------------------------------------------ flour sacks, flowers, tufts
for (x, z, a) in ((-0.8, Z1 + 0.16, 8), (-0.64, Z1 + 0.18, -6)):
    B.blk((x, 0.15, z), (0.15, 0.3, 0.13), 'paper', bev=0.04, axis='y', drop=('ny',), rot=(0, a, 0), lean=(0.01, 0))
    B.box((x, 0.32, z), (0.06, 0.05, 0.06), 'straw')
wk.tufts(B, [(0.85, Z1 + 0.12), (-0.98, -0.3), (0.98, -0.45), (0.2, Z0 - 0.08)], s=0.85)

M.bake_opts = dict(ao_dist=0.35, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
