"""Resort park bench (rs_bench, 2 x 1), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel bench (src/entities/extra/resortModels.js rs_bench): green slatted seat
(top y 0.5, z -0.15..0.15) and backrest (z -0.25) on blocky cast-iron S-legs at x -0.68 / 0.62, a
brass plaque on the backrest, a dropped newspaper and a square litter bin at the right end.
The two bears sit at x -0.42 / 0.42, seat y 0.47.
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_bench'
M, B, G, rnd = model(ID, seed=33)

# ------------------------------------------------------------------ cast-iron legs: chunky S-shaped side frames
for x in (-0.675, 0.625):
    B.box((x, 0.21, 0.15), (0.06, 0.42, 0.06), 'iron', drop=('ny',))  # front leg
    B.box((x, 0.2, -0.17), (0.06, 0.4, 0.06), 'iron', drop=('ny',))  # back leg
    B.box((x, 0.43, -0.0), (0.06, 0.05, 0.42), 'iron')  # seat rail
    B.beam((x, 0.42, -0.2), (x, 1.02, -0.27), 0.06, 0.06, 'iron', bev=0.0)  # back stile
    B.box((x, 0.27, 0.21), (0.06, 0.12, 0.05), 'iron', drop=())  # front curl
    B.box((x, 0.34, 0.235), (0.06, 0.05, 0.05), 'iron', tint=(1.3, 1.3, 1.35))
    B.blk((x, 0.02, -0.01), (0.09, 0.04, 0.44), 'iron', bev=0.012, drop=('ny',), tint=(1.35, 1.35, 1.4))  # foot bar
# ------------------------------------------------------------------ green slats: seat and backrest
for z in (-0.105, 0.0, 0.105):
    B.blk((-0.025 + rnd.uniform(-0.01, 0.01), 0.48, z), (1.62 + rnd.uniform(-0.02, 0.02), 0.055, 0.095), 'green', bev=0.018,
          axis='x', sag=0.008, segs=2, tint=B.tint(0.06, (0.85, 1.0, 0.85)), drop=('ny',), uv_rot90=True)
for y in (0.64, 0.8, 0.96):
    B.blk((-0.025, y, -0.24 - (y - 0.64) * 0.12), (1.62, 0.1, 0.05), 'green', bev=0.018, axis='x',
          rot=(-6, 0, rnd.uniform(-0.6, 0.6)), tint=B.tint(0.06, (0.85, 1.0, 0.85)), uv_rot90=True)
B.box((-0.025, 0.66, -0.21), (0.2, 0.06, 0.012), 'brass', drop=('nz',), tint=(1.1, 1.05, 0.9))  # plaque
# ------------------------------------------------------------------ newspaper, litter bin, tufts
sign(B, 'resort_paper', (-0.32, 0.51, 0.02), normal=(0, 1, 0), tpu=110)
B.blk((0.9, 0.24, 0.2), (0.2, 0.46, 0.2), 'iron', bev=0.02, axis='y', drop=('ny',), tint=(1.5, 1.55, 1.65))
B.blk((0.9, 0.48, 0.2), (0.23, 0.04, 0.23), 'iron', bev=0.012, tint=(1.8, 1.85, 1.9))
B.box((0.9, 0.475, 0.2), (0.15, 0.04, 0.15), 'soot', drop=('ny',))
for (dx, dz) in ((-0.04, -0.02), (0.04, 0.02)):
    B.box((0.9 + dx, 0.24, 0.302 + dz * 0), (0.035, 0.36, 0.012), 'iron', drop=('nz',), tint=(1.2, 1.25, 1.3))
B.blk((0.88, 0.51, 0.18), (0.07, 0.06, 0.07), 'paper', bev=0.02, rot=(0, 25, 10))
B.box((0.93, 0.52, 0.22), (0.04, 0.03, 0.04), 'fabric_red', rot=(0, 10, 0))
tufts(B, [(-0.85, 0.25), (-0.72, -0.35), (0.62, 0.32), (0.75, -0.35), (0.05, 0.38)])

finish(M, ID, 15)
