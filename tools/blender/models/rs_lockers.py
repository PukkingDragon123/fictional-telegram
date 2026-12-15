"""Resort changing huts (rs_lockers, 2 x 1), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel huts (src/entities/extra/resortModels.js rs_lockers): two striped beach huts
(blue at x -0.9..-0.3, red at x 0.3..0.9; z -0.4..0.2, walls to y 1.3) with peaked roofs and number
plates 1 and 2, a row of steel lockers between them at the back, a sandy floor, a beach ball.
The bears hide in the huts (seats x -0.65 / 0.55).
Nodes ride the facility's named parts: door (pivot -0.75, 0.1, 0.2) and door2 (pivot 0.45, 0.1, 0.2),
the hut doors (they swing open); closed, the CLOSED sign between the huts.
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_lockers'
M, B, G, rnd = model(ID, seed=42)
DOORS = [M.obj('door', pivot=(-0.75, 0.1, 0.2)), M.obj('door2', pivot=(0.45, 0.1, 0.2))]
CLOSED = M.obj('closed', pivot=(0, 1.25, 0.3), cast=False)

B.blk((0.0, 0.025, -0.1), (2.0, 0.05, 0.8), 'rs_sand', bev=0.02, axis='x', drop=('ny',), tint=(1, 0.97, 0.9))
for h, (x0, x1, stripe, dark) in enumerate(((-0.9, -0.3, 'rs_stripe_blue', (0.42, 0.62, 0.95)), (0.3, 0.9, 'rs_stripe_red', (0.95, 0.45, 0.4)))):
    xc, w = (x0 + x1) / 2, x1 - x0
    # the hut: one striped box (front dropped round the doorway), a dark doorway inside
    B.blk((xc, 0.7, -0.1), (w, 1.2, 0.6), stripe, bev=0.025, axis='x', drop=('ny', 'pz'), tint=(1, 1, 1), uv_off=(x0, 0.2 * h))
    for (a, b) in ((x0, x0 + 0.15), (x0 + 0.35, x1)):  # front wall either side of the doorway
        B.blk(((a + b) / 2, 0.7, 0.18), (b - a, 1.2, 0.04), stripe, bev=0.01, axis='y', drop=('ny', 'nz'), tint=(1, 1, 1), uv_off=(a, 0))
    B.blk((x0 + 0.25, 1.2, 0.18), (0.2, 0.2, 0.04), stripe, bev=0.01, axis='x', drop=('nz',), tint=(1, 1, 1), uv_off=(x0 + 0.15, 0))
    B.box((x0 + 0.25, 0.6, 0.12), (0.22, 0.95, 0.02), 'rs_dark', drop=('nz', 'ny'))
    # peaked roof: two slab slopes, a ridge cap, darker than the stripes
    for s in (-1, 1):
        B.blk((xc + s * 0.18, 1.43, -0.1), (0.44, 0.08, 0.86), 'rs_creamb', bev=0.025, axis='z', rot=(0, 0, -s * 34),
              tint=B.tint(0.04, dark), uv_rot90=True)
    B.blk((xc, 1.6, -0.1), (0.12, 0.08, 0.9), 'rs_creamb', bev=0.02, axis='z', tint=(dark[0] * 0.8, dark[1] * 0.8, dark[2] * 0.8))
    # number plate up in the gable
    B.box((xc, 1.17 + 0.17, 0.235), (0.16, 0.18, 0.02), 'paint_white', drop=('nz',))
    sign(B, 'resort_n%d' % (h + 1), (xc, 1.34, 0.247), size=(0.13, 0.16))
# steel lockers between the huts, against the back
B.blk((0.0, 0.43, -0.27), (0.52, 0.86, 0.1), 'iron', bev=0.02, axis='y', drop=('ny', 'nz'), tint=(1.9, 2.35, 2.7))
for (x, y) in ((-0.13, 0.22), (0.13, 0.22), (-0.13, 0.63), (0.13, 0.63)):
    B.blk((x, y, -0.215), (0.22, 0.36, 0.02), 'iron', bev=0.008, axis='y', drop=('nz',), tint=(2.1, 2.55, 2.9))
    B.box((x + 0.07, y, -0.2), (0.03, 0.04, 0.012), 'brass', drop=('nz',))
    for k in range(3):
        B.box((x, y + 0.1 + k * 0.025, -0.203), (0.12, 0.008, 0.006), 'iron', drop=('nz',), tint=(1.3, 1.5, 1.7))
# a chunky beach ball and a pair of flip-flops
B.blk((0.03, 0.12, 0.33), (0.22, 0.22, 0.22), 'fabric_white', bev=0.06, axis='y', tint=(1, 1, 1), rot=(0, 20, 0))
for (dx, m) in ((-0.075, 'fabric_red'), (0.075, 'rs_blue')):
    B.box((0.03 + dx * 0.95, 0.12, 0.33), (0.075, 0.2, 0.235), m, rot=(0, 20, 0), drop=())
B.box((0.03, 0.21, 0.33), (0.08, 0.03, 0.235), 'rs_yellow', rot=(0, 20, 0))
for (x, a) in ((0.62, 10), (0.74, -8)):
    B.blk((x, 0.058, 0.36), (0.07, 0.02, 0.16), 'rs_yellow', bev=0.008, rot=(0, a, 0), tint=(1, 1, 1))
tufts(B, [(-0.97, 0.36), (0.97, 0.37), (-0.15, 0.4), (0.25, -0.45)], s=0.8)

# ------------------------------------------------------------------ the doors: white boards, coloured edges, a band
for d, (x0, col) in enumerate(((-0.75, 'rs_blue'), (0.45, 'rs_redb'))):
    D = DOORS[d]
    D.blk((x0 + 0.15, 0.58, 0.225), (0.3, 0.94, 0.05), 'paint_white', bev=0.012, axis='y', drop=('nz',), tint=(1, 1, 1))
    for x in (x0 + 0.02, x0 + 0.28):
        D.box((x, 0.58, 0.252), (0.04, 0.92, 0.01), col, drop=('nz',))
    D.box((x0 + 0.15, 0.85, 0.252), (0.26, 0.05, 0.01), col, drop=('nz',))
    D.blk((x0 + 0.25, 0.57, 0.262), (0.04, 0.04, 0.03), 'brass', bev=0.008, drop=('nz',))

# ------------------------------------------------------------------ CLOSED sign between the huts
CLOSED.box((0.0, 1.26, 0.3), (0.12, 0.01, 0.01), 'rs_rope')
sign(CLOSED, 'resort_closed', (0.0, 1.14, 0.31), size=(0.7, 0.21))

finish(M, ID, 20)
