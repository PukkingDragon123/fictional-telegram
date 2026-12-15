"""Resort sauna (rs_sauna, 2 x 1), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel cabin (src/entities/extra/resortModels.js rs_sauna): square cedar log walls
(x -0.9..0.7, z -0.4..0.2) with crossed corners on a stone plinth, a doorway at x -0.6..-0.35, a
window glowing warm at x 0.1..0.4, a thermometer well past HOT, a bench outside with a bucket and a
ladle (front right), a water barrel (front left). The bears hide inside (seats x -0.8..-0.2, z 0.65).
Nodes ride the facility's named parts:
  roof (pivot -0.15, 1.2, -0.15)  gable slab roof (ridge along x), stepped gable ends, iron stove pipe
  door (pivot -0.6, 0.1, 0.2)     the cedar plank door with a little lit window (swings open)
  closed                           the CLOSED sign on the door
(The voxel steam puffs are not kept: the game's own smoke particles rise from the pipe.)
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_sauna'
M, B, G, rnd = model(ID, seed=43)
GL = M.obj('glass', cast=False)
ROOF = M.obj('roof', pivot=(-0.15, 1.2, -0.15))
DOOR = M.obj('door', pivot=(-0.6, 0.1, 0.2))
CLOSED = M.obj('closed', pivot=(-0.25, 1.0, 0.3), cast=False)

X0, X1, Z0, Z1, WY = -0.9, 0.7, -0.4, 0.2, 1.12
LG = 0.17  # log size (chunky: 6 courses)
front = bk.Face('front', Z1)
# ------------------------------------------------------------------ plinth + cedar log walls, crossed corners
bk.stone_plinth(B, X0, X1, Z0, Z1, h=0.1, out=0.05, min_len=0.3, max_len=0.55)
opens = [(-0.62, -0.33, 0.1, 0.95), (0.08, 0.42, 0.46, 0.84)]
bk.log_wall(B, 'front', Z1 - LG / 2, X0 - 0.12, X1 + 0.12, 0.1, 6, h=LG, w=LG, opens=opens, mat='logs', tint=None)
bk.log_wall(B, 'back', Z0 + LG / 2, X0 - 0.12, X1 + 0.12, 0.1, 6, h=LG, w=LG)
bk.log_wall(B, 'east', X1 - LG / 2, Z0 - 0.12, Z1 + 0.12, 0.1, 5, h=LG, w=LG, phase=0.5)
bk.log_wall(B, 'west', X0 + LG / 2, Z0 - 0.12, Z1 + 0.12, 0.1, 5, h=LG, w=LG, phase=0.5)
B.box((-0.475, 0.52, Z1 - LG - 0.01), (0.3, 0.86, 0.02), 'rs_dark', drop=('nz', 'ny'))  # inside, behind the door
# warm window: fat frame, a cross, the glow behind, a sill
G.box((0.25, 0.65, Z1 - 0.09), (0.34, 0.38, 0.01), 'lamp', tint=(1.15, 0.85, 0.55), drop=('nz',))
for x in (0.06, 0.44):
    B.blk((x, 0.65, Z1 + 0.01), (0.06, 0.44, 0.06), 'wood_dark', bev=0.012, axis='y', drop=('nz',))
for y in (0.44, 0.86):
    B.blk((0.25, y, Z1 + 0.015), (0.46, 0.06, 0.08 if y < 0.5 else 0.06), 'wood_dark', bev=0.012, axis='x', drop=('nz',))
B.box((0.25, 0.65, Z1 - 0.03), (0.03, 0.38, 0.03), 'wood_dark')
B.box((0.25, 0.65, Z1 - 0.03), (0.36, 0.03, 0.03), 'wood_dark')
GL.quad([(0.07, 0.46, Z1 - 0.05), (0.43, 0.46, Z1 - 0.05), (0.43, 0.84, Z1 - 0.05), (0.07, 0.84, Z1 - 0.05)], 'glass',
        uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
# thermometer on a little board
B.box((0.53, 0.64, Z1 + 0.012), (0.08, 0.52, 0.02), 'wood_honey', drop=('nz',))
sign(B, 'resort_thermo', (0.53, 0.64, Z1 + 0.024), size=(0.06, 0.46))
# ------------------------------------------------------------------ bench + bucket + ladle, water barrel
for x in (0.52, 0.88):
    B.box((x, 0.15, 0.36), (0.05, 0.3, 0.14), 'wood_dark', drop=('ny',))
B.blk((0.7, 0.32, 0.36), (0.5, 0.05, 0.2), 'cedar', bev=0.015, axis='x', tint=(0.95, 0.9, 0.85))
B.blk((0.65, 0.43, 0.36), (0.16, 0.17, 0.16), 'cedar', bev=0.02, axis='y', drop=('ny',), tint=(1, 0.92, 0.85))
B.box((0.65, 0.46, 0.36), (0.17, 0.03, 0.17), 'iron', drop=('ny', 'py'))
B.box((0.65, 0.51, 0.36), (0.12, 0.005, 0.12), 'water', drop=('ny',))
B.beam((0.68, 0.5, 0.38), (0.82, 0.7, 0.42), 0.022, 0.022, 'wood', bev=0.0)
oct8 = dict(sides=8, phase=22.5)
B.lathe((-0.84, 0, 0.33), [(0.11, 0.0), (0.12, 0.25), (0.11, 0.48)], 'cedar', uv='cylY90', tint=(0.95, 0.88, 0.82), **oct8)
for y in (0.12, 0.36):
    B.lathe((-0.84, 0, 0.33), [(0.122, y - 0.02), (0.128, y), (0.122, y + 0.02)], 'iron', tint=(1.3, 1.3, 1.35), **oct8)
B.lathe((-0.84, 0.46, 0.33), [(0.1, 0.0), (0.0, 0.0)], 'water', **oct8)
tufts(B, [(-0.98, -0.45), (0.98, -0.42), (0.2, 0.42), (-0.55, 0.45)], s=0.85)

# ------------------------------------------------------------------ roof: chunky gable (ridge along x), gable ends, stove pipe
roof = bk.gable_roof(ROOF, X0 - 0.2, X1 + 0.2, Z0, Z1, WY, pitch=54, over=0.16, over_back=0.2, flare=10, rows=3, sag=0.03,
                     mat='rs_shingle_cedar', ridge_mat='ridge')
for x, out in ((X0 + LG / 2, -1), (X1 - LG / 2, 1)):
    bk.gable_infill(ROOF, x, Z0, Z1, WY - 0.04, roof, out=out, mat='cedar', step=0.14, depth=0.1)
ROOF.box((0.35, 1.78, -0.27), (0.1, 0.56, 0.1), 'iron', drop=('ny',), tint=(1.2, 1.2, 1.25))
ROOF.steps((0.35, 2.1, -0.27), (0.18, 0.09, 0.18), 2, 'iron', inset=0.03, tint=(1.35, 1.35, 1.4))

# ------------------------------------------------------------------ the door (its own node, hinged on the left)
bk.door(B, G, GL, front, -0.475, 0.1, 0.92, 0.26, leaf='cedar', frame='wood_dark', head='wood_dark', recess=0.0, boards=2,
        leaf_node=DOOR)
DOOR.box((-0.475, 0.72, Z1 + 0.06), (0.12, 0.12, 0.012), 'lamp', tint=(1.1, 0.85, 0.55))

# ------------------------------------------------------------------ CLOSED sign on the door
CLOSED.box((-0.25, 1.01, 0.3), (0.1, 0.008, 0.008), 'rs_rope')
sign(CLOSED, 'resort_closed', (-0.25, 0.9, 0.31), size=(0.5, 0.15))

finish(M, ID, 40, ao_dist=0.5)
