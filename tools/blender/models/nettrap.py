"""Net Trap (1x1, defenseModels.nettrap): four short stakes with pale tops at the corners, a grey
trigger plate in the middle, the rope net spread on the ground (node 'net') and the rolled-up net
at the back edge (node 'netroll'). The game toggles the voxel spread / rolled meshes (setArmed): the
nodes ride them once the lead names those meshes (report); until then both show.
    <bvenv python> tools/blender/models/nettrap.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'nettrap'
M, B, G, rnd = model(ID, seed=301)
NET = M.obj('net', pivot=(0, 0, 0), cast=False)
ROLL = M.obj('netroll', pivot=(0, 0, 0))

for (x, z) in ((-0.45, -0.45), (0.45, -0.45), (-0.45, 0.45), (0.45, 0.45)):
    B.blk((x, 0.12, z), (0.09, 0.24, 0.09), 'wood', bev=0.015, axis='y', drop=('ny',), tint=(0.9, 0.7, 0.5))
    B.blk((x, 0.26, z), (0.08, 0.05, 0.08), 'wood_honey', bev=0.015, tint=(1.25, 1.1, 0.9))
B.blk((-0.0, 0.015, -0.0), (0.2, 0.03, 0.2), 'iron', bev=0.008, tint=(1.6, 1.6, 1.7))
B.box((-0.0, 0.032, -0.0), (0.06, 0.008, 0.06), 'rs_redc')
# the spread net: a grid of rope strands (a gap round the trigger plate), edge ropes front and back
for k in range(5):
    t = -0.4 + k * 0.2
    for (a, b) in (((t, -0.4), (t, -0.12)), ((t, 0.12), (t, 0.4))) if abs(t) < 0.15 else (((t, -0.4), (t, 0.4)),):
        NET.box((a[0], 0.01, (a[1] + b[1]) / 2), (0.03, 0.015, b[1] - a[1]), 'rs_rope', drop=('ny',), tint=(1.0, 0.95, 0.85))
    for (a, b) in (((-0.4, t), (-0.12, t)), ((0.12, t), (0.4, t))) if abs(t) < 0.15 else (((-0.4, t), (0.4, t)),):
        NET.box(((a[0] + b[0]) / 2, 0.012, a[1]), (b[0] - a[0], 0.015, 0.03), 'rs_rope', drop=('ny',), tint=(0.95, 0.88, 0.75))
for z in (-0.45, 0.45):
    NET.box((0, 0.012, z), (0.8, 0.02, 0.03), 'rs_rope', drop=('ny',), tint=(0.8, 0.68, 0.5))
# the rolled net at the back edge
ROLL.beam((-0.3, 0.06, -0.45), (0.3, 0.06, -0.45), 0.12, 0.12, 'rs_rope', bev=0.03, tint=(0.95, 0.85, 0.7))
for x in (-0.15, 0.15):
    ROLL.box((x, 0.06, -0.45), (0.03, 0.13, 0.13), 'rs_rope', tint=(0.75, 0.62, 0.45))
tufts(B, [(-0.3, 0.47), (0.47, 0.1), (-0.47, -0.1)], s=0.75)

finish(M, ID, 15)
