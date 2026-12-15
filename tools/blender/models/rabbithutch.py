"""Bunny Hutch (1x1, farmModels.rabbithutch): two storeys on dark legs. The lower storey (y 0.4..0.8)
has a cream post frame round the mesh window (left) and the open door (right) with a cleated ramp
down to the ground, a dark inside with straw bedding; a middle floor with a cream edge; the upper
storey (y 0.9..1.2) is planked with a round-ish doorway on the right; a stepped mint gable roof
(ridge front to back) with cream eave ends; a hay rack on the left wall, a water bottle on the
mesh, a dropped carrot, straw and grass.
All of it is static: the peeking bunnies, the wire mesh, the heart and the bunny's name board are
the rig's own (keepVox, [v34 resort]): the fronts they sit on are flat at z 0.1 (lower frame, upper
wall, gable), the window / door / doorway / under-the-hutch spots are left open for the heads.
    <bvenv python> tools/blender/models/rabbithutch.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rabbithutch'
M, B, G, rnd = model(ID, seed=321)
HP = [(1.15, 0.92, 0.7), (1.08, 0.86, 0.64), (1.2, 0.98, 0.76)]  # HPLANK honey planks on rs_boards
CREAM = (1.0, 0.97, 0.88)
MINT = (0.62, 1.0, 0.86)

# ------------------------------------------------------------------ legs, lower floor
for (x, z) in ((-0.35, -0.25), (0.35, -0.25), (-0.35, 0.05), (0.35, 0.05)):
    B.blk((x, 0.15, z), (0.1, 0.3, 0.1), 'wood_dark', bev=0.015, axis='y', drop=('ny', 'py'), tint=(0.75, 0.6, 0.5))
B.box((0.0, 0.35, -0.15), (0.8, 0.1, 0.3), 'wood', drop=('pz',), tint=(0.8, 0.62, 0.48))
B.box((0.0, 0.35, 0.05), (0.8, 0.1, 0.1), 'rs_creamb', tint=CREAM)

# ------------------------------------------------------------------ lower storey: walls, dark inside, straw, cream front frame
B.box((0.0, 0.6, -0.25), (0.8, 0.4, 0.1), 'rs_boards', drop=('ny', 'py'), tint=HP[0])
for s in (-1, 1):
    B.box((s * 0.35, 0.6, -0.1), (0.1, 0.4, 0.2), 'rs_boards', drop=('ny', 'py', 'nz'), tint=HP[1])
B.box((0.0, 0.6, -0.15), (0.6, 0.4, 0.1), 'wood_dark', drop=('ny', 'py', 'px', 'nx', 'nz'), tint=(0.5, 0.36, 0.26))
B.box((0.0, 0.42, -0.05), (0.6, 0.04, 0.1), 'straw', drop=('ny',), tint=(1.05, 0.95, 0.65))
for x in (-0.35, 0.05, 0.35):  # posts (fronts flat at z 0.1: the mesh decal)
    B.box((x, 0.6, 0.05), (0.1, 0.4, 0.1), 'rs_creamb', drop=('ny', 'py'), tint=CREAM)
B.box((0.0, 0.75, 0.05), (0.6, 0.1, 0.1), 'rs_creamb', drop=('ny',), tint=CREAM)

# ------------------------------------------------------------------ middle floor, upper storey with the doorway
B.box((0.0, 0.85, -0.15), (0.8, 0.1, 0.3), 'wood', drop=('pz',), tint=(0.8, 0.62, 0.48))
B.box((0.0, 0.85, 0.05), (0.8, 0.1, 0.1), 'rs_creamb', tint=CREAM)
B.box((-0.1, 1.05, 0.05), (0.4, 0.3, 0.1), 'rs_boards', drop=('ny', 'py', 'px', 'nx'), tint=HP[2], uv_rot90=True)  # front (the heart decal)
B.box((-0.35, 1.05, 0.05), (0.1, 0.3, 0.1), 'rs_creamb', drop=('ny', 'py', 'px'), tint=CREAM)
B.box((0.35, 1.05, 0.05), (0.1, 0.3, 0.1), 'rs_creamb', drop=('ny', 'py'), tint=CREAM)
B.box((0.2, 1.15, 0.05), (0.2, 0.1, 0.1), 'rs_creamb', drop=('py',), tint=CREAM)  # over the doorway
B.box((0.2, 1.0, -0.11), (0.2, 0.2, 0.02), 'wood_dark', drop=('nz',), tint=(0.3, 0.2, 0.16))  # dark inside the doorway
for x in (0.1, 0.3):  # its jambs (inside)
    B.box((x, 1.0, -0.05), (0.004, 0.2, 0.1), 'wood_dark', tint=(0.45, 0.32, 0.24))
B.box((0.0, 1.05, -0.25), (0.8, 0.3, 0.1), 'rs_boards', drop=('ny', 'py'), tint=HP[0], uv_rot90=True)
for s in (-1, 1):
    B.box((s * 0.35, 1.05, -0.1), (0.1, 0.3, 0.2), 'rs_boards', drop=('ny', 'py', 'nz', 'pz'), tint=HP[1], uv_rot90=True)

# ------------------------------------------------------------------ stepped mint gable (ridge front to back), cream eave ends, gable planks
for k in range(4):
    y = 1.25 + k * 0.1
    x0, x1 = -0.5 + k * 0.1, 0.5 - k * 0.1
    w = x1 - x0
    if k < 3:
        B.box(((x0 + x1) / 2, y, -0.2), (w, 0.1, 0.4), 'rs_shingle_teal', drop=('ny', 'pz'), tint=MINT)
        for s in (-1, 1):
            xe = (x0 + 0.05) if s < 0 else (x1 - 0.05)
            B.blk((xe, y, 0.05), (0.1, 0.1, 0.1), 'rs_shingle_teal', bev=0.02, axis='z', drop=('ny', 'nz'), tint=MINT)
            B.box((xe, y, 0.15), (0.1, 0.1, 0.1), 'rs_creamb', drop=('ny', 'nz'), tint=CREAM)
        B.box((0.0, y, 0.05), (w - 0.2, 0.1, 0.1), 'rs_boards', drop=('ny', 'nz', 'px', 'nx'), tint=HP[k % 3], uv_rot90=True)
    else:
        B.blk((0.0, y, -0.1), (w, 0.1, 0.6), 'rs_shingle_teal', bev=0.025, axis='z', drop=('ny',), tint=(0.68, 1.05, 0.9))
        B.box((0.0, y, 0.15), (w, 0.1, 0.1), 'rs_creamb', drop=('ny', 'nz'), tint=CREAM)

# ------------------------------------------------------------------ the ramp down from the lower door (cleats), the hay rack
B.beam((0.2, 0.38, 0.12), (0.2, 0.02, 0.5), 0.2, 0.04, 'rs_boards', bev=0.006, tint=HP[1])
for k in range(3):
    B.box((0.2, 0.32 - k * 0.11, 0.18 + k * 0.11), (0.2, 0.025, 0.03), 'wood', tint=(0.85, 0.66, 0.5), rot=(-45, 0, 0))
for z in (-0.17, -0.03):
    B.beam((-0.45, 0.5, z), (-0.56, 0.66, z), 0.025, 0.025, 'iron', bev=0.0, tint=(1.2, 1.2, 1.3))
B.blk((-0.5, 0.72, -0.1), (0.14, 0.14, 0.2), 'straw', bev=0.03, tint=(1.05, 0.95, 0.65), rot=(0, 0, 8))
for (dy, dz) in ((0.09, -0.15), (0.1, -0.02)):
    B.box((-0.53, 0.72 + dy, -0.1 + dz), (0.05, 0.06, 0.03), 'straw', tint=(1.1, 1.0, 0.7), rot=(0, 0, -20))
B.box((-0.58, 0.84, -0.06), (0.03, 0.08, 0.03), 'fabric_red', tint=(1.25, 0.55, 0.2), rot=(0, 0, 30))  # a carrot in the hay

# ------------------------------------------------------------------ water bottle on the mesh, dropped carrot, straw, grass
B.blk((-0.025, 0.58, 0.125), (0.05, 0.16, 0.05), 'glassware', bev=0.012, tint=(0.6, 0.9, 1.2))
B.box((-0.025, 0.675, 0.125), (0.055, 0.03, 0.055), 'fabric_red')
B.box((-0.025, 0.485, 0.125), (0.015, 0.03, 0.015), 'chrome')
B.beam((-0.08, 0.02, 0.42), (0.06, 0.02, 0.43), 0.035, 0.035, 'fabric_red', bev=0.008, tint=(1.25, 0.55, 0.2))
B.box((-0.1, 0.035, 0.425), (0.04, 0.04, 0.02), 'leaf', tint=(1.1, 1.25, 0.8), rot=(0, 0, 30))
for (x, z, a) in ((0.4, 0.3, 20), (-0.3, 0.38, -30), (0.33, 0.45, 60), (-0.42, -0.42, 10), (0.1, -0.45, -15)):
    B.box((x, 0.008, z), (0.09, 0.015, 0.025), 'straw', drop=('ny',), tint=(1.05, 0.95, 0.65), rot=(0, a, 0))
tufts(B, [(-0.47, 0.45), (0.47, -0.45), (-0.46, -0.47)], s=0.85)

finish(M, ID, 15)
