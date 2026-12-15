"""Resort info board (rs_infoboard, 1 x 1), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel board (src/entities/extra/resortModels.js rs_infoboard): two square posts
(x -0.35 / 0.4), a fat-framed board (x -0.45..0.45, y 0.5..1.3, front z 0.1) with the painted map
(pond, island, dotted paths, the lodge, the spa, a red YOU ARE HERE), a little slab roof and a
leaflet box on the left post.
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_infoboard'
M, B, G, rnd = model(ID, seed=34)

for x, ln in ((-0.36, -0.012), (0.4, 0.01)):
    post(B, x, 0.0, 0.0, 1.36, 0.1, 'wood', lean=(ln, 0), bev=0.025)
    B.blk((x, 0.05, 0.0), (0.16, 0.1, 0.16), 'stone_warm', bev=0.025, drop=('ny',), tint=B.tint(0.06))
# board: a dark frame, the map card on a parchment back
B.blk((0.0, 0.9, 0.05), (0.92, 0.82, 0.08), 'wood_dark', bev=0.025, axis='x', tint=(0.92, 0.86, 0.8))
B.box((0.0, 0.9, 0.094), (0.78, 0.68, 0.01), 'paper', drop=('nz',), tint=(1.0, 0.95, 0.82))
sign(B, 'resort_map', (0.0, 0.9, 0.101), size=(0.74, 0.6))
B.box((0.0, 0.9, 0.004), (0.84, 0.74, 0.01), 'wood', drop=('pz',), tint=(0.86, 0.8, 0.74))  # the back
for (x, y) in ((-0.38, 1.24), (0.38, 1.24), (-0.38, 0.56), (0.38, 0.56)):
    B.box((x, y, 0.096), (0.025, 0.025, 0.012), 'iron', drop=('nz',))
# a little slab roof: two chunky courses and a ridge
for (z, a) in ((0.12, -24), (-0.1, 24)):
    B.blk((0.0, 1.39, z), (1.04, 0.06, 0.26), 'shingles', bev=0.02, axis='x', rot=(a, 0, rnd.uniform(-1, 1)),
          tint=B.tint(0.05, (0.72, 0.5, 0.44)), uv_rot90=True)
B.blk((0.0, 1.46, 0.01), (1.08, 0.06, 0.08), 'wood_dark', bev=0.015, axis='x', tint=(0.85, 0.75, 0.7))
# leaflet box on the left post
B.blk((-0.53, 0.6, 0.0), (0.14, 0.26, 0.12), 'cedar', bev=0.02, axis='y', tint=(1, 0.95, 0.9))
B.blk((-0.53, 0.75, 0.0), (0.17, 0.04, 0.15), 'wood_dark', bev=0.01)
B.box((-0.53, 0.75, 0.0), (0.1, 0.07, 0.03), 'paper', drop=('ny',))
tufts(B, [(-0.42, 0.18), (0.45, -0.12), (0.12, 0.3), (-0.15, -0.3)])

finish(M, ID, 15)
