"""Resort restroom, "Bear Necessities" (rs_restroom, 1 x 1), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel outhouse (src/entities/extra/resortModels.js rs_restroom): a mint board
outhouse (x -0.3..0.3, z -0.3..0.2) on a stone base, white corner posts and door frame, a paper roll
on the right wall, a vent pipe, a hand-wash barrel with a tap and a potted fern.
Nodes ride the facility's named parts:
  roof (pivot -0.05, 1.3, -0.1)  single-slope slab roof, high at the back (flies off when smashed)
  door (pivot -0.2, 0.1, 0.275)  the plank door: crescent moon, brass knob, LOO plate (swings open)
  closed                          the CLOSED sign on the door
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_restroom'
M, B, G, rnd = model(ID, seed=32)
ROOF = M.obj('roof', pivot=(-0.05, 1.3, -0.1))
DOOR = M.obj('door', pivot=(-0.2, 0.1, 0.275))
CLOSED = M.obj('closed', pivot=(0, 1.0, 0.33), cast=False)

# ------------------------------------------------------------------ stone base, mint walls, white posts
B.blk((0.0, 0.05, -0.05), (0.8, 0.1, 0.7), 'stone_warm', bev=0.03, drop=('ny',), tint=B.tint(0.05))
B.blk((0.0, 0.7, -0.05), (0.6, 1.2, 0.5), 'rs_mint', bev=0.02, axis='y', drop=('ny', 'pz'), tint=(1, 1, 1))
B.box((0.0, 0.66, 0.17), (0.5, 1.1, 0.02), 'rs_dark', drop=('nz', 'ny'))  # inside, seen with the door open
B.box((0.0, 0.11, 0.1), (0.5, 0.02, 0.14), 'wood', drop=('ny',), tint=(0.7, 0.62, 0.56))
for x in (-0.3, 0.3):
    for z in (-0.3, 0.2):
        post(B, x, z, 0.1, 1.3, 0.09, 'paint_white', drop=('ny', 'px' if x < 0 else 'nx', 'pz' if z < 0 else 'nz'),
             lean=(rnd.uniform(-0.008, 0.008), 0))
# door frame: fat white jambs and a lintel
for x in (-0.225, 0.225):
    B.blk((x, 0.65, 0.225), (0.07, 1.1, 0.07), 'paint_white', bev=0.015, axis='y', drop=('ny', 'nz'), tint=(0.95, 0.96, 0.95))
B.blk((0.0, 1.23, 0.23), (0.54, 0.08, 0.08), 'paint_white', bev=0.02, drop=('nz',), tint=(0.95, 0.96, 0.95))
# ------------------------------------------------------------------ paper roll, vent pipe
B.box((0.33, 0.62, 0.08), (0.04, 0.02, 0.12), 'iron', drop=('nx',))
B.blk((0.36, 0.56, 0.08), (0.08, 0.12, 0.13), 'enamel', bev=0.025, axis='z', tint=(1.02, 1.02, 1.02))
B.box((0.395, 0.46, 0.1), (0.005, 0.12, 0.07), 'enamel', drop=('nx',), tint=(0.95, 0.95, 0.92))
B.box((-0.2, 1.55, -0.2), (0.1, 0.5, 0.1), 'iron', drop=('ny',), tint=(1.6, 1.65, 1.7))
B.blk((-0.2, 1.82, -0.2), (0.17, 0.05, 0.17), 'iron', bev=0.012, tint=(1.9, 1.95, 2.0))
# ------------------------------------------------------------------ hand-wash barrel with a tap (front left)
oct8 = dict(sides=8, phase=22.5)
B.lathe((-0.4, 0, 0.3), [(0.095, 0.0), (0.105, 0.2), (0.095, 0.4)], 'cedar', uv='cylY90', tint=(0.9, 0.85, 0.8), **oct8)
for y in (0.1, 0.32):
    B.lathe((-0.4, 0, 0.3), [(0.107, y - 0.02), (0.112, y), (0.107, y + 0.02)], 'iron', tint=(1.3, 1.3, 1.35), **oct8)
B.lathe((-0.4, 0.38, 0.3), [(0.09, 0.0), (0.0, 0.0)], 'water', **oct8)
B.box((-0.4, 0.43, 0.39), (0.03, 0.03, 0.07), 'chrome', drop=())
B.box((-0.4, 0.47, 0.37), (0.05, 0.02, 0.02), 'chrome')
# ------------------------------------------------------------------ a fern pot by the door, tufts
bk.plant_pot(B, 0.38, 0.38, s=0.8, turn=0.3)
tufts(B, [(-0.42, -0.4), (0.42, -0.42), (0.15, 0.42)])

# ------------------------------------------------------------------ roof: three slab courses, high at the back
for k, (z, y) in enumerate(((0.3, 1.33), (0.05, 1.42), (-0.2, 1.51), (-0.42, 1.58))):
    ROOF.blk((0.0 + rnd.uniform(-0.01, 0.01), y, z), (0.88 + rnd.uniform(-0.02, 0.02), 0.09, 0.27), 'rs_shingle_cedar', bev=0.03,
             axis='x', rot=(-14, 0, rnd.uniform(-1.2, 1.2)), tint=ROOF.tint(0.05, (0.8, 0.7, 0.66)), uv_rot90=True)
for x in (-0.44, 0.44):  # bargeboards
    ROOF.beam((x, 1.3, 0.42), (x, 1.56, -0.5), 0.05, 0.08, 'wood_dark', bev=0.0, tint=(0.8, 0.75, 0.72))

# ------------------------------------------------------------------ the door: boards, battens, moon, knob, LOO plate
for i in range(3):
    x = -0.133 + i * 0.133
    DOOR.blk((x, 0.62, 0.275), (0.13, 1.03, 0.05), 'wood', bev=0.012, axis='y', tint=DOOR.tint(0.06, (1.05, 0.95, 0.86)), drop=('nz',))
for y in (0.24, 0.98):
    DOOR.box((0.0, y, 0.305), (0.38, 0.06, 0.02), 'wood_dark', drop=('nz',))
sign(DOOR, 'resort_moon', (0.0, 0.79, 0.302), tpu=110)
DOOR.blk((0.13, 0.55, 0.315), (0.05, 0.05, 0.03), 'brass', bev=0.01, drop=('nz',))
DOOR.blk((0.0, 1.11, 0.305), (0.36, 0.11, 0.02), 'wood_dark', bev=0.008, drop=('nz',))
sign(DOOR, 'resort_loo', (0.0, 1.11, 0.317), size=(0.34, 0.1))

# ------------------------------------------------------------------ CLOSED sign on the door
CLOSED.box((0.0, 1.01, 0.33), (0.08, 0.008, 0.008), 'rs_rope')
sign(CLOSED, 'resort_closed', (0.0, 0.9, 0.335), size=(0.5, 0.15))

finish(M, ID, 40)
