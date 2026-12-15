"""Scarecrow (1x1, defenseModels.scarecrow): a wooden post, a crossbar with a red flannel shirt (dark
check stripes), straw poking from the cuffs and the waist, a burlap head with button eyes and a
stitched grin, a floppy straw hat with a red band, a crow friend on the right arm. The sway is the
voxel 'body' group: built in the node 'sway' (pivot 0, 0.6, 0), which rides it once the lead names
that group (report); until then it stands still.
    <bvenv python> tools/blender/models/scarecrow.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'scarecrow'
M, B, G, rnd = model(ID, seed=281)
S = M.obj('sway', pivot=(0, 0.6, 0))
SHIRT, CHECK = (0.95, 0.85, 0.85), (0.5, 0.35, 0.36)

B.blk((-0.0, 0.65, 0.05), (0.18, 1.3, 0.1), 'wood', bev=0.02, axis='y', drop=('ny',), tint=(0.95, 0.75, 0.55), wonk=0.006)
# crossbar + shirt (body with check stripes, sleeves)
S.beam((-0.55, 1.05, 0.05), (0.5, 1.05, 0.05), 0.1, 0.1, 'wood', bev=0.015, tint=(0.95, 0.75, 0.55))
S.blk((-0.05, 0.75, 0.05), (0.6, 0.7, 0.3), 'fabric_red', bev=0.06, tint=SHIRT)
for x in (-0.25, 0.05):
    S.box((x, 0.75, 0.205), (0.04, 0.68, 0.01), 'fabric_red', drop=('nz',), tint=CHECK)
S.box((-0.05, 0.75, 0.205), (0.58, 0.04, 0.01), 'fabric_red', drop=('nz',), tint=CHECK)
for x in (-0.45, 0.4):
    S.blk((x, 1.0, 0.05), (0.2, 0.3, 0.14), 'fabric_red', bev=0.04, tint=SHIRT)
    S.box((x, 1.0, 0.125), (0.2, 0.04, 0.01), 'fabric_red', drop=('nz',), tint=CHECK)
for (x, y, a) in ((-0.6, 1.02, 20), (-0.6, 0.94, -15), (0.55, 1.05, -20), (0.55, 1.12, 10), (-0.15, 0.36, -10), (0.05, 0.36, 8),
                  (-0.05, 0.3, 0)):
    S.box((x, y, 0.05), (0.08, 0.04, 0.04), 'straw', rot=(0, 0, a), tint=(1.1, 1.0, 0.75))
# burlap head, button eyes, stitched grin
S.blk((-0.05, 1.33, 0.0), (0.4, 0.48, 0.4), 'straw', bev=0.07, tint=(0.95, 0.85, 0.7))
for x in (-0.13, 0.08):
    S.box((x, 1.38, 0.205), (0.06, 0.06, 0.02), 'soot', drop=('nz',))
for k, x in enumerate((-0.12, -0.05, 0.02, 0.09)):
    S.box((x, 1.24 - (0.02 if 0 < k < 3 else 0), 0.205), (0.06, 0.025, 0.02), 'rs_dark', drop=('nz',))
# floppy straw hat, red band
S.blk((-0.05, 1.6, 0.0), (0.8, 0.05, 0.6), 'straw', bev=0.02, rot=(0, 0, 4), tint=(1.1, 1.0, 0.7))
S.blk((-0.05, 1.71, 0.0), (0.4, 0.2, 0.4), 'straw', bev=0.04, tint=(1.15, 1.05, 0.75))
S.box((-0.05, 1.65, 0.0), (0.42, 0.05, 0.42), 'rs_redc', tint=(0.75, 0.6, 0.6))
# the crow friend on the right arm
S.blk((0.45, 1.23, 0.05), (0.1, 0.12, 0.08), 'soot', bev=0.02, tint=(1.2, 1.2, 1.3))
S.box((0.45, 1.33, 0.07), (0.07, 0.07, 0.07), 'soot', tint=(1.2, 1.2, 1.3))
S.box((0.45, 1.33, 0.125), (0.03, 0.025, 0.05), 'rs_yellow', tint=(1.0, 0.75, 0.4))
tufts(B, [(-0.28, 0.25), (0.25, -0.2), (0.15, 0.35)], s=0.8)

finish(M, ID, 15)
