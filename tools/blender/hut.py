"""Reynard's cottage, "the big hotel" of the pond town: painted, blocky, cartoony (v2, STYLE.md).

    <bvenv python> tools/blender/hut.py  ->  src/assets/models/hut.glb
    PT_PREVIEW=/tmp/hut.png <bvenv python> tools/blender/hut.py     (+ a quick Cycles still)

Same footprint, door, windows and anchors as the voxel cottage (src/world/hut.js, HUT_SPOTS), so
cameras, the home PC doorway, the decals (structureDecals.js hutDecals) and the smoke line up:
origin at the footprint corner, 3 x 3 tiles, front = +z, outer wall faces x 0 / 3, z 0.3 / 2.1.
Square logs crossing at the corners on a plinth of chunky stones, a big sagging slab-shingle roof
with a bellcast eave (high enough that the door and windows stay in view from the game camera),
fat cream frames, green shutters, a red plank door with the e-Buy plaque hanging on it, the REYNARD
board leaning back on the roof, a stacked stone chimney, the lab flask, the flag.

Nodes: body (lit), glow (rooms behind the windows, the lantern, the sign letters, the heart and the
attic windows: unlit, day dim / night bright), glass, flag (pivot on the pole: sways).
Anchors: @chimney (smoke), @door, @flask, @decal:hang:ebuy (painted.js moves that decal there).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
import pt  # noqa: E402
import blocky as bk  # noqa: E402

M = pt.Model('hut', seed=7)
B = M.obj('body')
G = M.obj('glow')
GL = M.obj('glass')
FL = M.obj('flag', pivot=(1.2, 3.0, 0.5))
rnd = M.rng

# ------------------------------------------------------------------ layout (game units)
X0, X1, Z0, Z1 = 0.0, 3.0, 0.3, 2.1  # outer wall faces
WALL_Y = 1.8  # front / back wall top (8 courses on the plinth)
WINS = [(0.65, 'room_living', 'curtain_red', 'flowers_a'), (2.35, 'room_kitchen', 'curtain_green', 'flowers_b')]
WW, WV0, WV1 = 0.5, 0.55, 1.3
DOOR_U, DOOR_W, DOOR_V0, DOOR_V1 = 1.5, 0.4, 0.2, 1.3
LAB_U = 1.15  # the east window, along z

front = bk.Face('front', Z1)
back = bk.Face('back', Z0)
east = bk.Face('east', X1)
west = bk.Face('west', X0)

# ------------------------------------------------------------------ plinth + log walls
bk.stone_plinth(B, X0, X1, Z0, Z1, h=0.2, out=0.05)
opens_front = [(u - WW / 2, u + WW / 2, WV0, WV1) for (u, *_r) in WINS] + [(DOOR_U - DOOR_W / 2, DOOR_U + DOOR_W / 2, DOOR_V0, DOOR_V1)]
bk.log_wall(B, 'front', Z1 - 0.1, X0 - 0.16, X1 + 0.16, 0.2, 8, opens=opens_front)
bk.log_wall(B, 'back', Z0 + 0.1, X0 - 0.16, X1 + 0.16, 0.2, 8)
bk.log_wall(B, 'east', X1 - 0.1, Z0 - 0.16, Z1 + 0.16, 0.2, 7, phase=0.5, opens=[(LAB_U - WW / 2, LAB_U + WW / 2, WV0, WV1)])
bk.log_wall(B, 'west', X0 + 0.1, Z0 - 0.16, Z1 + 0.16, 0.2, 7, phase=0.5)

# ------------------------------------------------------------------ roof
roof = bk.gable_roof(B, X0 - 0.32, X1 + 0.32, Z0, Z1, WALL_Y, pitch=55, over=0.3, over_back=0.42, flare=12, rows=6,
                     thick=0.1, sag=0.07)
for (x, out) in ((X0 + 0.06, -1), (X1 - 0.06, 1)):
    bk.gable_infill(B, x, Z0, Z1, WALL_Y - 0.1, roof, out=out, mat='gable')
    B.blk((x + out * 0.07, 2.32, roof.zr), (0.05, 0.4, 0.4), 'trim', bev=0.015, axis='z', tint=(1, 1, 1))
    G.card((x + out * 0.1, 2.32, roof.zr), (0.3, 0.3), 'round_window', normal=(out, 0, 0), mat='cards_lamp')

# ------------------------------------------------------------------ chimney (back left) + the lab on the back slope
top = bk.chimney(B, 0.75, 0.78, roof.y_at(0.78) - 0.25, roof.yr + 0.12, w=0.46)
M.anchor('chimney', (top[0], top[1] + 0.06, top[2]))
# copper pipe (square) from a box on the roof into the flask
yb = roof.y_at(0.62)
B.blk((2.36, yb + 0.06, 0.62), (0.2, 0.14, 0.2), 'iron', bev=0.02, drop=('ny',))
B.box((2.36, (yb + 2.96) / 2 + 0.06, 0.62), (0.06, 2.96 - yb, 0.06), 'copper', drop=('ny', 'py'))
B.box((2.13, 2.99, 0.62), (0.52, 0.06, 0.06), 'copper')
B.box((1.9, 2.93, 0.62), (0.06, 0.08, 0.06), 'copper', drop=('py', 'ny'))
ys = roof.y_at(0.64)
for (dx, dz) in ((-0.1, -0.06), (0.1, -0.06), (0.0, 0.1)):
    B.box((1.9 + dx, (ys + 2.62) / 2, 0.64 + dz), (0.03, 2.62 - ys + 0.1, 0.03), 'iron', drop=('py', 'ny'))
B.box((1.9, 2.62, 0.64), (0.26, 0.03, 0.26), 'iron')
G.lathe((1.9, 2.63, 0.64), [(0.03, 0), (0.15, 0.06), (0.14, 0.2), (0.05, 0.27), (0.045, 0.31)], 'flask', sides=6,
        close_top=True)
B.box((1.9, 2.95, 0.64), (0.1, 0.05, 0.1), 'clay', drop=('ny',))
M.anchor('flask', (1.9, 2.95, 0.7))

# ------------------------------------------------------------------ REYNARD board, leaning back on the front slope
SW = 2.5
SH = SW * 64 / 252
SC = (1.5, 2.58, 1.74)
TILT = -22
n = (0, math.sin(math.radians(-TILT)), math.cos(math.radians(TILT)))
B.blk(SC, (SW + 0.12, SH + 0.12, 0.07), 'wood_deep', bev=0.025, rot=(TILT, 0, 0), tint=(1, 1, 1))
B.card((SC[0], SC[1] + n[1] * 0.037, SC[2] + n[2] * 0.037), (SW, SH), 'sign_reynard', normal=n, mat='cards')
G.card((SC[0], SC[1] + n[1] * 0.041, SC[2] + n[2] * 0.041), (SW, SH), 'sign_reynard_glow', normal=n, mat='cards_lamp')
for x in (0.45, 2.55):  # posts behind it, down into the shingles
    zp = 1.66
    yr = roof.y_at(zp)
    B.blk((x, (yr + SC[1] + 0.1) / 2 - 0.05, zp), (0.09, SC[1] + 0.2 - yr, 0.09), 'wood_deep', bev=0.015, axis='y', rot=(TILT * 0.5, 0, 0))

# ------------------------------------------------------------------ flag pole + flag (back slope)
yp = roof.y_at(0.5)
B.box((1.2, (yp + 3.5) / 2, 0.5), (0.05, 3.5 - yp, 0.05), 'trim')
B.blk((1.2, 3.53, 0.5), (0.09, 0.07, 0.09), 'brass', bev=0.015)
FL.card((1.72, 3.18, 0.5), (0.96, 0.48), 'flag', mat='cards', double=True)

# ------------------------------------------------------------------ front: windows, door, stoop
for (u, room, curtain, flowers) in WINS:
    bk.window(B, G, GL, front, u, WV0, WV1, WW, room=room, curtain=curtain, shutters='green', box='wood_dark',
              flowers=flowers, shutter_w=0.17)
bk.door(B, G, GL, front, DOOR_U, DOOR_V0, DOOR_V1, DOOR_W, leaf='red', boards=3)
M.anchor('door', (1.5, 0.75, 2.0))
M.anchor('decal:hang:ebuy', (1.5, 0.98, 2.112))  # the e-Buy plaque hangs on the door (structureDecals hutDecals)
# a nail for it
B.box((1.5, 1.15, 2.105), (0.025, 0.025, 0.03), 'iron')
# lantern under the eave, over the door
B.box((1.5, 1.74, 2.2), (0.04, 0.04, 0.2), 'iron')
B.box((1.5, 1.7, 2.29), (0.03, 0.08, 0.03), 'iron')
B.lantern((1.5, 1.55, 2.29), 0.15, glow_geo=G)
# stoop: a plank deck (top y = 0.2: the doormat decal) and a stone step
for i, z in enumerate((2.19, 2.36, 2.53)):
    B.blk((1.5, 0.15, z), (0.96, 0.1, 0.16), 'wood_honey', bev=0.02, tint=B.tint(0.06), drop=('ny',))
for x in (1.06, 1.94):
    B.blk((x, 0.07, 2.36), (0.1, 0.14, 0.56), 'wood_dark', bev=0.015, drop=('ny',))
B.blk((1.5, 0.05, 2.72), (0.74, 0.1, 0.2), 'stone', bev=0.03, drop=('ny',), rot=(0, 2, 0))
bk.plant_pot(B, 1.14, 2.5, y=0.2, s=0.9)
bk.plant_pot(B, 1.86, 2.5, y=0.2, s=0.8, turn=0.8)

# ------------------------------------------------------------------ east: the lab window (shutters open)
bk.window(B, G, GL, east, LAB_U, WV0, WV1, WW, room='room_lab', shutters='green', shutter_w=0.17)

# ------------------------------------------------------------------ back: shut shutters with a heart (lit at night), firewood
for (s0, s1) in ((1.81, 2.095), (2.105, 2.39)):
    bk._blk(B, back, (s0 + s1) / 2, 0.95, 0.03, s1 - s0, 0.78, 0.04, 'green', bev=0.012, drop=('nz',), rot=(0, 0, rnd.uniform(-1.5, 1.5)))
    for yy in (0.68, 1.22):
        bk._box(B, back, (s0 + s1) / 2, yy, 0.06, s1 - s0 - 0.03, 0.06, 0.025, 'green', tint=(0.74, 0.76, 0.74), drop=('nz',))
G.card((2.1, 0.97, Z0 - 0.065), (0.24, 0.2), 'heart_window', normal=(0, 0, -1), mat='cards_lamp')
bk._blk(B, back, 2.1, 1.42, 0.02, 0.76, 0.1, 0.12, 'trim_shade', bev=0.02, drop=('nz',))
bk._blk(B, back, 2.1, 0.52, 0.04, 0.72, 0.08, 0.16, 'trim', bev=0.02, drop=('nz',))
for row, (k, y) in enumerate(((3, 0.06), (2, 0.17), (1, 0.28))):
    for i in range(k):
        x = 0.42 + (3 - k) * 0.055 + i * 0.11 + rnd.uniform(-0.01, 0.01)
        B.beam((x, y, Z0 - 0.02), (x + rnd.uniform(-0.01, 0.01), y, Z0 - 0.32 - rnd.uniform(0, 0.04)), 0.1, 0.1, 'logs', bev=0.02,
               ends='logend_sq_a' if (i + row) % 2 else 'logend_sq_b', caps=(False, True), drop=('bottom',), wonk=0.003)

# ------------------------------------------------------------------ mailbox (front left) + FISH 4 SALE stand (front right)
B.box((0.04, 0.22, 2.78), (0.07, 0.44, 0.07), 'wood_dark', drop=('ny', 'py'))
B.blk((0.04, 0.5, 2.78), (0.18, 0.16, 0.3), 'mailbox', bev=0.03, axis='z', drop=('ny',))
B.box((-0.055, 0.56, 2.72), (0.015, 0.16, 0.03), 'iron', drop=('px',))
B.box((-0.055, 0.63, 2.69), (0.015, 0.05, 0.08), 'brass', drop=('px',))
for px in (2.33, 2.93):
    B.box((px, 0.33, 2.93), (0.07, 0.66, 0.07), 'wood_dark', drop=('ny', 'py'))
B.blk((2.63, 0.63, 2.93), (0.7, 0.06, 0.07), 'wood_dark', bev=0.015)

M.bake_opts = dict(ao_dist=0.6, ao_rays=26, ao_strength=0.55, base_dark=0.86, base_h=0.5, top_light=0.08)
out = os.path.join(pt.ROOT, 'src', 'assets', 'models', 'hut.glb')
M.export(out, blend=os.environ.get('PT_BLEND'), budget_kb=120)  # big building
