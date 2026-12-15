"""Resort towel room (rs_towels, 1 x 1), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel cabana (src/entities/extra/resortModels.js rs_towels): cream striped walls
(x -0.4..0.4, z -0.4..0.2) on a stone base, a big service hatch at the front (x -0.3..0.3,
y 0.4..1.1) with a honey counter, shelves of colourful folded towels inside, a folded towel waiting on
the counter, the TOWEL plate over the hatch, a wicker laundry basket.
Nodes ride the facility's named parts:
  roof (pivot 0, 1.3, -0.15)       three stepped teal slabs
  line (pivot 0.525, 1.225, 0.325) the towel drying on the line (it sways)
  closed                            the CLOSED sign in the hatch
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_towels'
M, B, G, rnd = model(ID, seed=41)
ROOF = M.obj('roof', pivot=(0, 1.3, -0.15))
LINE = M.obj('line', pivot=(0.525, 1.225, 0.325))
CLOSED = M.obj('closed', pivot=(0, 0.98, 0.25), cast=False)

# ------------------------------------------------------------------ base, walls round a big hatch
B.blk((0.0, 0.05, -0.1), (1.0, 0.1, 0.8), 'stone_warm', bev=0.03, drop=('ny',), tint=B.tint(0.05))
B.blk((0.0, 0.7, -0.36), (0.76, 1.2, 0.08), 'rs_creamb', bev=0.015, axis='y', drop=('ny', 'pz'), tint=(1, 0.96, 0.88))
for x in (-0.36, 0.36):
    B.blk((x, 0.7, -0.1), (0.08, 1.2, 0.5), 'rs_creamb', bev=0.015, axis='y', drop=('ny', 'px' if x < 0 else 'nx'), tint=(1, 0.96, 0.88))
B.blk((0.0, 0.25, 0.16), (0.68, 0.3, 0.08), 'rs_creamb', bev=0.015, axis='x', drop=('ny', 'nz'), tint=(1, 0.96, 0.88))
B.blk((0.0, 1.2, 0.16), (0.68, 0.2, 0.08), 'rs_creamb', bev=0.015, axis='x', drop=('nz',), tint=(1, 0.96, 0.88))
for y in (0.4, 0.8):  # painted bands round the walls
    B.box((0.0, y, -0.1), (0.82, 0.04, 0.62), 'rs_honey', drop=('py', 'ny'), tint=(0.95, 0.85, 0.75))
for x in (-0.4, 0.4):
    for z in (-0.4, 0.2):
        post(B, x, z, 0.1, 1.3, 0.09, 'wood_dark', drop=('ny', 'px' if x < 0 else 'nx', 'pz' if z < 0 else 'nz'))
B.box((0.0, 0.75, -0.31), (0.62, 0.7, 0.02), 'rs_dark', drop=('nz',))  # inside back
# shelves of folded towels inside, the counter, a towel waiting on it
for y in (0.55, 0.85):
    B.box((0.0, y, -0.25), (0.62, 0.03, 0.12), 'wood', drop=('ny',), tint=(0.8, 0.7, 0.6))
sign(B, 'resort_towels', (0.0, 0.73, -0.295), size=(0.58, 0.28))
B.blk((0.0, 0.43, 0.22), (0.72, 0.06, 0.2), 'wood_honey', bev=0.018, axis='x', tint=(1, 0.92, 0.8))
B.blk((-0.02, 0.5, 0.22), (0.2, 0.08, 0.12), 'fabric_blue', bev=0.02, drop=('ny',), tint=(1, 1, 1))
B.box((-0.02, 0.5, 0.282), (0.2, 0.025, 0.005), 'fabric_white', drop=('nz',))
# TOWEL plate over the hatch
B.blk((0.0, 1.22, 0.215), (0.8, 0.22, 0.04), 'wood_dark', bev=0.012, axis='x', drop=('nz',))
sign(B, 'resort_towel', (0.0, 1.22, 0.238), size=(0.74, 0.2))
# laundry basket (wicker) with a towel heaped in it
B.blk((0.4, 0.12, 0.33), (0.2, 0.24, 0.24), 'straw', bev=0.03, axis='y', drop=('ny',), tint=(1.05, 0.95, 0.8))
B.blk((0.4, 0.25, 0.33), (0.15, 0.06, 0.18), 'rs_green', bev=0.025, tint=(1.15, 1.2, 1.1))
# the line post and rope out to the drying towel
B.box((0.68, 0.65, 0.33), (0.05, 1.3, 0.05), 'wood', drop=('ny',), tint=(0.85, 0.75, 0.66))
rope(B, (0.4, 1.25, 0.21), (0.68, 1.27, 0.33), w=0.012, sag=0.02)
tufts(B, [(-0.47, 0.32), (0.2, 0.42), (-0.46, -0.46), (0.47, -0.45)], s=0.8)

# ------------------------------------------------------------------ roof: three stepped teal slabs
for k in range(3):
    w = 1.04 - 0.2 * k
    ROOF.blk((0.0, 1.35 + 0.1 * k, -0.1), (w, 0.1, 0.84 - 0.04 * k), 'rs_tealb', bev=0.028, axis='x',
             drop=('ny',) if k else (), tint=ROOF.tint(0.04, (0.55, 0.8, 0.9)), uv_rot90=True)

# ------------------------------------------------------------------ the drying towel and its pegs
LINE.blk((0.5, 1.0, 0.33), (0.3, 0.5, 0.025), 'rs_yellow', bev=0.008, axis='y', tint=(1, 1, 1))
for y in (0.88, 1.04):
    LINE.box((0.5, y, 0.33), (0.31, 0.04, 0.03), 'fabric_white')
for x in (0.38, 0.62):
    LINE.box((x, 1.25, 0.335), (0.025, 0.06, 0.035), 'wood_honey')

# ------------------------------------------------------------------ CLOSED sign in the hatch
CLOSED.box((0.0, 0.99, 0.25), (0.1, 0.008, 0.008), 'rs_rope')
sign(CLOSED, 'resort_closed', (0.0, 0.88, 0.26), size=(0.5, 0.15))

finish(M, ID, 20)
