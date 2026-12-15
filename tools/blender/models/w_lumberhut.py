"""The Lumberjack Hut (map landmark 3 x 3, src/entities/landmarkModels.js lumberhut()): a log cabin on a
stone footing, the gable to the front with a round attic window and a painted heart, cedar shakes, a
stone chimney on the west, a porch with a rocking chair and plaid blanket, a woodpile under its own
little roof, a chopping stump with the axe in it, a sawhorse with a log and a red bucksaw, a lamp post
and a lantern by the door (both sway: part1 / part0), a paddle, stepping stones, mushrooms.

Voxel landmark space (0.1 a voxel, cell centre = v * 0.1): cabin x -1.0..0.5, z -0.9..0.2, walls to 1.5,
ridge along z at x -0.25 up to 2.35. Hooked in world.js buildMapLandmarks: paintObject('w_' + L.id, grp).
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
from mathutils import Vector  # noqa: E402

ID = 'w_lumberhut'
BUDGET_KB = 75

M = pt.Model(ID, seed=23)
B = M.obj('body')
G = M.obj('glow', cast=False)
GL = M.obj('glass', cast=False)
P0 = M.obj('part0', pivot=(-0.5, 0.9, 0.5))  # the lantern by the door (sways)
P1 = M.obj('part1', pivot=(-1.0, 1.2, 0.8))  # the lamp-post lantern (sways)
rnd = M.rng

X0, X1, Z0, Z1 = -1.05, 0.55, -0.95, 0.25
WALL = 1.45
front, east, west, back = bk.Face('front', Z1), bk.Face('east', X1), bk.Face('west', X0), bk.Face('back', Z0)

bk.stone_plinth(B, X0, X1, Z0, Z1, h=0.12, out=0.05, min_len=0.25, max_len=0.5)
DOOR = (-0.2, 0.13, 1.08, 0.36)  # u, v0, v1, w
WINS = ((-0.65, 0.45, 0.95, 0.42), (0.35, 0.45, 0.95, 0.4))
opens = [(DOOR[0] - DOOR[3] / 2 - 0.06, DOOR[0] + DOOR[3] / 2 + 0.06, DOOR[1], DOOR[2] + 0.05)] + \
        [(u - w / 2 - 0.05, u + w / 2 + 0.05, v0 - 0.05, v1 + 0.05) for (u, v0, v1, w) in WINS]
bk.log_wall(B, 'front', Z1 - 0.1, X0 - 0.14, X1 + 0.14, 0.12, 7, opens=opens)
bk.log_wall(B, 'back', Z0 + 0.1, X0 - 0.14, X1 + 0.14, 0.12, 7)
bk.log_wall(B, 'east', X1 - 0.1, Z0 - 0.14, Z1 + 0.14, 0.12, 6, phase=0.5)
bk.log_wall(B, 'west', X0 + 0.1, Z0 - 0.14, Z1 + 0.14, 0.12, 6, phase=0.5)
B.box(((X0 + X1) / 2, 0.14, (Z0 + Z1) / 2), (X1 - X0 - 0.2, 0.04, Z1 - Z0 - 0.2), 'wood', drop=('ny',))  # floor behind the door

# ------------------------------------------------------------------ the roof: gable to the front (ridge along z), cedar shakes
mk = B.mark()
# built with the ridge along x (local x = world -z), then turned
RX0, RX1 = X0, X1
roof = bk.gable_roof(B, -(Z1 + 0.3), -(Z0 - 0.3), RX0, RX1, WALL, pitch=45, over=0.24, flare=10, rows=4, sag=0.03,
                     mat='shingles_cedar', ridge_mat='ridge')
for x, out in ((-(Z1), -1), (-(Z0), 1)):
    bk.gable_infill(B, x, RX0, RX1, WALL - 0.04, roof, out=out, mat='gable', step=0.18, depth=0.1)
B.warp(mk, lambda p: Vector((p.z, p.y, -p.x)))  # a proper rotation (keeps the winding)
RIDGE_X = (X0 + X1) / 2
# round (octagon) attic window and the painted heart in the front gable
AY = WALL + 0.34
wk.octo(B, (RIDGE_X, AY, Z1 - 0.02), (RIDGE_X, AY, Z1 + 0.06), 0.13, 'wood_dark', up=(0, 1, 0))
G.card((RIDGE_X, AY, Z1 + 0.062), (0.17, 0.17), 'room_hall', normal=(0, 0, 1), mat='cards_room')
for (dx, dy) in ((-0.035, 0.0), (0.035, 0.0), (0.0, -0.04)):
    B.box((RIDGE_X + dx, AY + 0.27 + dy, Z1 + 0.04), (0.06, 0.05, 0.02), 'fabric_red', drop=('nz',))
B.box(((X0 + X1) / 2, WALL + 0.03, Z1 + 0.03), (X1 - X0, 0.06, 0.06), 'wood_deep')  # trim board under the gable
# the stone chimney on the west side
top = bk.chimney(B, -1.2, -0.45, 0.0, 2.6, w=0.32, mat='stone', cap='stone_dark', pots=1, lean=0.02)
M.anchor('chimney', (-1.2, 2.68, -0.45))

# ------------------------------------------------------------------ the door, windows with plaid curtains and flower boxes
bk.door(B, G, GL, front, DOOR[0], DOOR[1], DOOR[2], DOOR[3], leaf='wood_dark', boards=3)
for (u, v0, v1, w) in WINS:
    bk.window(B, G, GL, front, u, v0, v1, w, room='room_living', curtain='curtain_red', box='wood_dark', flowers='flowers_a',
              panes=(2, 2), recess=0.06)
bk.window(B, G, GL, east, -0.35, 0.5, 0.95, 0.36, room='room_kitchen', curtain='curtain_red', panes=(2, 2), recess=0.06)
B.box((-0.8, 0.95, Z1 + 0.1), (0.03, 0.03, 0.1), 'iron')  # the lantern bracket

# ------------------------------------------------------------------ the porch: deck boards, a step, the rocking chair
PZ0, PZ1 = Z1 + 0.02, 0.75
for i in range(8):
    x0 = X0 + (X1 - X0) * i / 8
    B.blk((x0 + (X1 - X0) / 16, 0.15, (PZ0 + PZ1) / 2), ((X1 - X0) / 8 - 0.008, 0.05, PZ1 - PZ0), 'wood_honey', bev=0.01, axis='z',
          drop=('ny',), tint=B.tint(0.06))
B.blk(((X0 + X1) / 2, 0.06, PZ1 - 0.02), (X1 - X0, 0.12, 0.06), 'wood_deep', bev=0.015, drop=('ny',))
B.blk((-0.2, 0.04, PZ1 + 0.1), (0.5, 0.08, 0.16), 'wood', bev=0.015, drop=('ny',), tint=B.tint(0.05))
B.box((-0.2, 0.18, Z1 + 0.15), (0.34, 0.012, 0.18), 'plaid', drop=('ny',))  # welcome mat
CX, CZ = 0.3, 0.55
for (dx, dz) in ((-0.1, -0.1), (0.1, -0.1), (-0.1, 0.1), (0.1, 0.1)):
    B.box((CX + dx, 0.27, CZ + dz), (0.04, 0.22, 0.04), 'wood', drop=('ny',))
B.blk((CX, 0.39, CZ), (0.28, 0.05, 0.26), 'wood', bev=0.012)
B.blk((CX, 0.6, CZ - 0.12), (0.28, 0.38, 0.04), 'wood', bev=0.012, rot=(-8, 0, 0))
B.blk((CX, 0.52, CZ - 0.09), (0.24, 0.26, 0.02), 'plaid', bev=0.0, rot=(-8, 0, 0))  # the blanket
for x in (-0.12, 0.12):  # rockers
    B.blk((CX + x, 0.19, CZ), (0.03, 0.03, 0.36), 'wood_deep', bev=0.0, rot=(0, 0, 0), sag=-0.02)
B.box((-0.62, 0.22, Z1 + 0.12), (0.06, 0.08, 0.06), 'paint_blue')  # a mug and boots
for x in (-0.82, -0.72):
    B.box((x, 0.24, Z1 + 0.08), (0.07, 0.14, 0.09), 'leather')

# ------------------------------------------------------------------ the lanterns (sway): one by the door, one on the lamp post
P0.lantern((-0.5, 0.75, 0.5), 0.13)
P0.box((-0.5, 0.86, 0.5), (0.02, 0.06, 0.02), 'iron')
B.blk((-1.2, 0.7, 0.8), (0.07, 1.4, 0.07), 'wood_deep', bev=0.012, axis='y', drop=('ny',))
B.blk((-1.1, 1.33, 0.8), (0.26, 0.05, 0.05), 'wood_deep', bev=0.01)
B.box((-1.2, 0.05, 0.8), (0.16, 0.1, 0.16), 'stone', drop=('ny',))
P1.lantern((-1.0, 1.05, 0.8), 0.14)
P1.box((-1.0, 1.17, 0.8), (0.02, 0.1, 0.02), 'iron')

# ------------------------------------------------------------------ the woodpile under its own little roof
for (x, y) in ((0.75, 0.05), (0.95, 0.05), (1.15, 0.05), (1.35, 0.05), (0.85, 0.24), (1.05, 0.24), (1.25, 0.24), (0.95, 0.43), (1.15, 0.43),
               (1.05, 0.62)):
    B.beam((x, y + 0.09, -1.0), (x, y + 0.09, -0.38), 0.17, mat='logs', ends=bk.LOG_ENDS[int(x * 10) % 2], drop=('back',) if x < 0.7 else (),
           tint=B.tint(0.06), wonk=0.005)
for x in (0.62, 1.48):
    B.blk((x, 0.5, -1.08), (0.07, 1.0, 0.07), 'wood_deep', bev=0.012, axis='y', drop=('ny',))
B.blk((1.05, 1.02, -0.72), (1.02, 0.07, 0.92), 'shingles_cedar', bev=0.02, rot=(14, 0, 0), tint=B.tint(0.05))

# ------------------------------------------------------------------ the chopping stump, axe and chips
wk.octy(B, (1.0, 0.0, 0.2), 0.2, 0.36, 'logs', uv='cylY90', top=False)
B.quad([(1.0 - 0.17, 0.361, 0.2 + 0.17), (1.0 + 0.17, 0.361, 0.2 + 0.17), (1.0 + 0.17, 0.361, 0.2 - 0.17), (1.0 - 0.17, 0.361, 0.2 - 0.17)],
       'logend', card='logend_sq_a')
B.blk((0.95, 0.43, 0.2), (0.14, 0.1, 0.03), 'chrome', bev=0.0, rot=(0, 0, -15))
B.beam((0.98, 0.45, 0.2), (1.3, 1.02, 0.3), 0.045, mat='wood_honey', bev=0.0)
B.box((1.3, 1.02, 0.3), (0.06, 0.06, 0.06), 'fabric_red')
for i in range(8):
    B.box((0.75 + rnd.uniform(0, 0.6), 0.01, -0.05 + rnd.uniform(0, 0.5)), (0.06, 0.02, 0.03), 'wood_honey', rot=(0, rnd.uniform(0, 180), 0))

# ------------------------------------------------------------------ the sawhorse, a log on it, the red bucksaw
for x in (0.7, 1.2):
    B.beam((x, 0.0, 0.8), (x, 0.55, 1.0), 0.05, mat='wood_deep', bev=0.0)
    B.beam((x, 0.0, 1.2), (x, 0.55, 1.0), 0.05, mat='wood_deep', bev=0.0)
B.beam((0.6, 0.66, 1.0), (1.42, 0.66, 1.0), 0.2, mat='logs', ends='logend_sq_b', tint=B.tint(0.05))
B.box((1.05, 0.85, 1.05), (0.34, 0.03, 0.02), 'chrome')
for x in (0.9, 1.2):
    B.box((x, 0.97, 1.06), (0.03, 0.26, 0.03), 'red')
B.box((1.05, 1.1, 1.06), (0.33, 0.03, 0.03), 'red')

# ------------------------------------------------------------------ the paddle, stepping stones, mushrooms, tufts
B.beam((-1.12, 0.05, 0.38), (-1.12, 0.95, 0.27), 0.035, mat='wood_honey', bev=0.0)
B.blk((-1.12, 0.17, 0.39), (0.03, 0.26, 0.1), 'wood_honey', bev=0.01, rot=(-7, 0, 0))
for (x, z) in ((-0.2, 0.95), (-0.08, 1.13), (-0.28, 1.3), (-0.1, 1.42)):
    B.blk((x, 0.02, z), (0.2, 0.04, 0.14), 'stone_warm', bev=0.015, drop=('ny',), tint=B.tint(0.06), rot=(0, rnd.uniform(-15, 15), 0))
for (x, z, s) in ((-1.4, 0.1, 1.0), (-1.3, 0.3, 0.8), (1.3, -1.3, 1.1)):
    B.box((x, 0.04 * s, z), (0.04 * s, 0.08 * s, 0.04 * s), 'mush_stem', drop=('ny',))
    B.blk((x, 0.1 * s, z), (0.11 * s, 0.05 * s, 0.11 * s), 'mush_red', bev=0.012)
wk.tufts(B, [(-1.4, -0.8), (-1.35, 1.2), (0.5, 1.35), (1.4, 0.6), (0.3, -1.35), (-0.6, -1.3), (1.42, -0.2), (-0.65, 1.1)], s=0.9)

M.bake_opts = dict(ao_dist=0.4, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.35, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
