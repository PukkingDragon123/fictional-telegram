"""Watchtower (1x1, defenseModels.watchtower): four bark posts on stone feet, diagonal braces, a plank
deck at 1.8 with a railing all round, a flagpole with a red pennant (no roof: you see the beaver at
work), a ladder up the front, a basket of pinecones on the deck, and the lookout beaver in an acorn
cap (node 'beaver', pivot 0, 1.9, 0) with its throwing arm and a pinecone in its paw (node
'throwarm', pivot 0.2, 2.45, 0.05). The game turns and bobs the voxel beaver group and swings the
arm: the nodes ride them once the lead names those groups (report); until then they stand still.
    <bvenv python> tools/blender/models/watchtower.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'watchtower'
M, B, G, rnd = model(ID, seed=321)
BV = M.obj('beaver', pivot=(0, 1.9, 0))
ARM = M.obj('throwarm', pivot=(0.2, 2.45, 0.05))
H = 1.8
BARK = (0.62, 0.5, 0.42)

# posts on stone feet, braces
for (x, z) in ((-0.35, -0.35), (0.35, -0.35), (-0.35, 0.35), (0.35, 0.35)):
    B.blk((x, 0.05, z), (0.16, 0.1, 0.16), 'stone', bev=0.02, drop=('ny',))
    B.blk((x, (0.1 + H + 0.35) / 2, z), (0.11, H + 0.25, 0.11), 'logs', bev=0.02, axis='y', drop=('ny',), tint=BARK, wonk=0.006)
for (a, b) in (((-0.35, 0.2, -0.28), (-0.35, 1.25, 0.28)), ((0.35, 0.2, 0.28), (0.35, 1.25, -0.28)), ((-0.28, 0.2, -0.35), (0.28, 1.25, -0.35))):
    B.beam(a, b, 0.06, 0.06, 'wood_dark', bev=0.01)
B.beam((-0.35, 0.9, 0.35), (0.35, 0.9, 0.35), 0.06, 0.06, 'wood_dark', bev=0.01)
# the deck and the railing
for k in range(5):
    B.blk((0, H + 0.05, -0.4 + k * 0.2), (1.0, 0.1, 0.19), 'wood', bev=0.015, axis='x', tint=(0.95, 0.75, 0.55) if k % 2 else (0.85, 0.66, 0.5))
for z in (-0.45, 0.45):
    B.beam((-0.5, H + 0.35, z), (0.5, H + 0.35, z), 0.07, 0.07, 'wood_honey', bev=0.012, tint=(1.15, 1.0, 0.8))
for x in (-0.45, 0.45):
    B.beam((x, H + 0.35, -0.5), (x, H + 0.35, 0.5), 0.07, 0.07, 'wood_honey', bev=0.012, tint=(1.15, 1.0, 0.8))
for t in (-0.15, 0.15):
    for z in (-0.45, 0.45):
        B.box((t, H + 0.2, z), (0.05, 0.25, 0.05), 'wood_dark')
    for x in (-0.45, 0.45):
        B.box((x, H + 0.2, t), (0.05, 0.25, 0.05), 'wood_dark')
# flagpole + red pennant
B.blk((-0.45, H + 0.6, -0.45), (0.05, 1.2, 0.05), 'wood_dark', bev=0.01, axis='y')
B.poly([(-0.43, H + 0.9, -0.45), (-0.05, H + 1.02, -0.45), (-0.43, H + 1.18, -0.45)], 'rs_redc', thick=0.015, normal=(0, 0, 1))
# ladder up the front
for x in (-0.15, 0.15):
    B.box((x, H / 2 + 0.05, 0.52), (0.05, H - 0.05, 0.05), 'wood_dark', drop=('ny',))
for k in range(6):
    B.box((0, 0.3 + k * 0.28, 0.52), (0.28, 0.04, 0.05), 'wood_honey', tint=(1.15, 1.0, 0.8))
# pinecone basket on the deck
B.blk((0.25, H + 0.16, -0.25), (0.2, 0.12, 0.2), 'straw', bev=0.02, tint=(0.95, 0.78, 0.55))
for (x, z) in ((0.21, -0.29), (0.29, -0.22), (0.24, -0.2)):
    B.blk((x, H + 0.25, z), (0.07, 0.08, 0.07), 'logs', bev=0.02, tint=(0.62, 0.45, 0.3))

# the lookout beaver (seat at 1.9): body, white belly, head, eyes, teeth, nose, ears, acorn cap, flat tail
BV.blk((-0.05, 2.15, -0.05), (0.36, 0.5, 0.36), 'rs_beaver', bev=0.07, tint=(1.0, 1.0, 1.0))
BV.box((-0.05, 2.12, 0.135), (0.18, 0.32, 0.02), 'rs_beaver_l', drop=('nz',))
BV.blk((-0.05, 2.55, 0.02), (0.36, 0.3, 0.34), 'rs_beaver', bev=0.07, tint=(1.08, 1.05, 1.02))
for x in (-0.12, 0.02):
    BV.box((x, 2.63, 0.195), (0.05, 0.06, 0.02), 'soot', drop=('nz',))
BV.box((-0.05, 2.55, 0.2), (0.08, 0.05, 0.03), 'soot', drop=('nz',))
BV.box((-0.05, 2.47, 0.2), (0.08, 0.07, 0.02), 'paint_white', drop=('nz',))
for x in (-0.2, 0.1):
    BV.box((x, 2.72, 0.0), (0.06, 0.06, 0.05), 'rs_beaver', tint=(0.75, 0.7, 0.7))
BV.blk((-0.05, 2.73, 0.02), (0.38, 0.1, 0.36), 'wood', bev=0.03, tint=(0.95, 0.7, 0.4))
BV.box((-0.05, 2.8, 0.02), (0.05, 0.05, 0.05), 'wood_dark')
BV.blk((-0.05, 1.92, -0.35), (0.18, 0.04, 0.28), 'rs_dark', bev=0.015, tint=(1.1, 1.0, 1.0))
# throwing arm with a pinecone in the paw
ARM.blk((0.2, 2.27, 0.05), (0.08, 0.38, 0.08), 'rs_beaver', bev=0.02, tint=(0.95, 0.92, 0.9))
ARM.blk((0.2, 2.05, 0.08), (0.08, 0.1, 0.08), 'logs', bev=0.02, tint=(0.62, 0.45, 0.3))

finish(M, ID, 40)
