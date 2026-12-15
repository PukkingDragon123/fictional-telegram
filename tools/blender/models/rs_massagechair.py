"""Resort massage chair (rs_massagechair, 1 x 1), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel recliner (src/entities/extra/resortModels.js rs_massagechair): a dark base with
a chrome rim (x -0.35..0.35, z -0.3..0.35), a padded red seat (the bear sits at (-0.03, 0.05), y 0.38),
a sloping leg rest to the front, a reclined back and a head pillow, armrests with a control pad
(green and red buttons), a brass coin box on a pole with its price, 4.
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_massagechair'
M, B, G, rnd = model(ID, seed=45)
PAD, PAD_D = (1.0, 0.92, 0.95), (0.78, 0.7, 0.74)

B.blk((-0.025, 0.08, 0.02), (0.7, 0.16, 0.64), 'iron', bev=0.03, axis='x', drop=('ny',), tint=(1.05, 1.05, 1.1))
B.blk((-0.025, 0.18, 0.02), (0.72, 0.04, 0.66), 'chrome', bev=0.015, axis='x', tint=(1, 1, 1))
# seat cushion (two chunky pads), leg rest, reclined back in three rolls, the head pillow
for k, z in enumerate((-0.1, 0.12)):
    B.blk((-0.025, 0.31, z), (0.58, 0.22, 0.23), 'fabric_red', bev=0.05, axis='x', drop=('ny',), tint=B.tint(0.04, PAD))
B.blk((-0.025, 0.25, 0.42), (0.56, 0.14, 0.3), 'fabric_red', bev=0.045, axis='x', rot=(18, 0, 0), tint=B.tint(0.04, PAD_D))
for k in range(3):
    B.blk((-0.025, 0.55 + k * 0.17, -0.3 - k * 0.075), (0.58, 0.18, 0.15), 'fabric_red', bev=0.05, axis='x', rot=(-24, 0, 0),
          tint=B.tint(0.05, PAD if k % 2 else PAD_D))
B.blk((-0.025, 1.03, -0.49), (0.36, 0.15, 0.15), 'fabric_red', bev=0.05, axis='x', rot=(-24, 0, 0), tint=(1.1, 1.0, 1.0))
for x in (-0.15, 0.1):  # button tufts on the seat
    B.box((x, 0.425, 0.0), (0.03, 0.01, 0.03), 'fabric_red', tint=(0.6, 0.5, 0.55))
# armrests with a control pad on the right
for x in (-0.42, 0.38):
    B.blk((x, 0.4, 0.02), (0.1, 0.38, 0.4), 'fabric_red', bev=0.035, axis='z', drop=('ny',), tint=PAD_D)
    B.blk((x, 0.61, 0.02), (0.12, 0.04, 0.42), 'soot', bev=0.012, axis='z', tint=(1, 1, 1))
B.box((0.38, 0.645, 0.14), (0.08, 0.03, 0.1), 'soot', tint=(1.3, 1.3, 1.3))
G.box((0.36, 0.665, 0.17), (0.025, 0.015, 0.025), 'rs_green_lamp')
G.box((0.4, 0.665, 0.12), (0.025, 0.015, 0.025), 'rs_red_lamp')
# the coin box on its pole, price 4
B.box((0.525, 0.32, -0.075), (0.04, 0.64, 0.04), 'iron', drop=('ny',), tint=(1.6, 1.65, 1.7))
B.blk((0.55, 0.77, -0.1), (0.18, 0.24, 0.12), 'brass', bev=0.025, axis='y', tint=(1, 0.95, 0.8))
B.box((0.55, 0.78, -0.036), (0.08, 0.02, 0.01), 'soot', drop=('nz',))
B.box((0.55, 0.85, -0.037), (0.07, 0.07, 0.008), 'paper', drop=('nz',))
sign(B, 'resort_n4', (0.55, 0.85, -0.031), size=(0.07, 0.085))
B.blk((0.55, 0.02, -0.075), (0.12, 0.04, 0.12), 'iron', bev=0.01, drop=('ny',), tint=(1.6, 1.65, 1.7))
tufts(B, [(-0.45, -0.42), (0.45, 0.42), (-0.46, 0.4), (0.3, -0.44)], s=0.8)

finish(M, ID, 15)
