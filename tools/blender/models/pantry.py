"""Bear Pantry (1x1, farmModels.pantry): a little plank cupboard on a stone footing, dark corner
posts, a dark-lined back, a floor and two shelves (tops at 0.2 / 0.6 / 0.9: the game's goods sit on
them), a ceiling, a stepped red shingle gable (ridge front to back) with a cream eave trim and a round
vent, a garlic braid hanging off the right eave, a broom leaning on the right wall, a crate of apples
by the left wall, grass round the footing.
Nodes ride the farm rig ([v34 resort] names, rest = closed):
  doorL (pivot -0.3, 0, 0.1)  the left plank door (Z brace, iron hinges, a knob), hinged on its left
  doorR (pivot 0.3, 0, 0.1)   the right one
The goods (Slot), the mouse and the sign / mouse-hole decals stay the rig's own (keepVox): the gable
front (z 0.1, y 1.2..1.5) and the footing front (z 0.1) are left flat for the decals.
    <bvenv python> tools/blender/models/pantry.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'pantry'
M, B, G, rnd = model(ID, seed=301)
DL = M.obj('doorL', pivot=(-0.3, 0.0, 0.1))
DR = M.obj('doorR', pivot=(0.3, 0.0, 0.1))
PL = [(1.0, 0.86, 0.7), (0.92, 0.78, 0.64), (1.06, 0.92, 0.76)]  # PLANK tints on rs_boards
SH = (0.66, 0.6, 0.5)  # dusty red-brown shingles (SHINGLE 0x9a4a38; matched to the voxel roof in game light)

# ------------------------------------------------------------------ stone footing (front flat at z 0.1: the mouse hole decal)
B.blk((0.0, 0.05, -0.15), (0.84, 0.1, 0.5), 'stone', bev=0.02, drop=('ny',), tint=(0.95, 0.93, 0.9))
for (x, z, sx, sz) in ((-0.46, -0.25, 0.1, 0.18), (0.45, -0.32, 0.1, 0.14), (-0.2, -0.45, 0.2, 0.08), (0.2, -0.46, 0.16, 0.08)):
    B.blk((x, 0.04, z), (sx, 0.08, sz), 'stone', bev=0.02, drop=('ny',), tint=B.tint(0.07), rot=(0, rnd.uniform(-10, 10), 0))

# ------------------------------------------------------------------ corner posts, plank walls, dark lining
for (x, z) in ((-0.35, -0.35), (0.35, -0.35), (-0.35, 0.05), (0.35, 0.05)):
    B.blk((x, 0.65, z), (0.1, 1.3, 0.1), 'wood_dark', bev=0.02, axis='y', drop=('ny', 'py'), tint=(0.8, 0.66, 0.56))
B.box((0.0, 0.65, -0.36), (0.62, 1.1, 0.08), 'rs_boards', drop=('ny', 'py', 'px', 'nx'), tint=PL[0], uv_rot90=True)  # back wall
for s in (-1, 1):  # side walls
    B.box((s * 0.36, 0.65, -0.15), (0.08, 1.1, 0.32), 'rs_boards', drop=('ny', 'py', 'pz', 'nz'), tint=PL[1], uv_rot90=True)
B.box((0.0, 0.7, -0.31), (0.6, 1.0, 0.02), 'wood_dark', drop=('ny', 'py', 'px', 'nx', 'nz'), tint=(0.55, 0.42, 0.34))  # dark lining

# ------------------------------------------------------------------ floor, shelves (tops 0.2 / 0.6 / 0.9), brackets, ceiling
B.box((0.0, 0.15, -0.1), (0.6, 0.1, 0.4), 'wood', drop=('ny', 'px', 'nx', 'nz'), tint=(0.82, 0.66, 0.52))
for y in (0.55, 0.85):
    B.box((0.0, y, -0.11), (0.6, 0.1, 0.38), 'wood', drop=('px', 'nx', 'nz'), tint=(0.9, 0.74, 0.58))
    B.box((0.0, y, 0.09), (0.6, 0.1, 0.02), 'wood_honey', drop=('px', 'nx', 'nz'), tint=(1.1, 1.0, 0.85))  # lighter front edge
    for x in (-0.27, 0.27):
        B.box((x, y - 0.08, 0.05), (0.04, 0.06, 0.08), 'wood_dark', drop=('nz',), tint=(0.7, 0.56, 0.46))
B.box((0.0, 1.25, -0.15), (0.84, 0.1, 0.5), 'wood', drop=('py',), tint=(0.78, 0.6, 0.48))

# ------------------------------------------------------------------ stepped gable roof (ridge front to back), gable planks, eave trim
for k in range(4):
    y = 1.35 + k * 0.1
    x0, x1 = -0.5 + k * 0.1, 0.5 - k * 0.1
    w = x1 - x0
    if k < 3:
        B.box(((x0 + x1) / 2, y, -0.25), (w, 0.1, 0.5), 'shingles', drop=('ny', 'pz'), tint=SH)  # the tier (z -0.5..0)
        for s in (-1, 1):  # its step edges run on to the eave (z 0..0.2), a cream trim on their front
            xe = (x0 + 0.05) if s < 0 else (x1 - 0.05)
            B.blk((xe, y, 0.09), (0.1, 0.1, 0.18), 'shingles', bev=0.02, axis='z', drop=('ny', 'nz'), tint=SH)
            B.box((xe, y, 0.19), (0.1, 0.1, 0.02), 'paint_white', drop=('nz',), tint=(0.93, 0.87, 0.76))
        B.box((0.0, y, 0.05), (w - 0.2, 0.1, 0.1), 'rs_boards', drop=('ny', 'nz', 'px', 'nx'), tint=PL[k % 3], uv_rot90=True)  # gable planks: flat front at z 0.1 (the sign decal)
    else:  # the ridge tier, all shingles, eave to back
        B.blk((0.0, y, -0.16), (w, 0.1, 0.7), 'shingles', bev=0.025, axis='z', drop=('ny',), tint=(0.7, 0.64, 0.54))
        B.box((0.0, y, 0.2), (w, 0.1, 0.02), 'paint_white', drop=('nz',), tint=(0.93, 0.87, 0.76))
B.box((0.0, 1.55, 0.1), (0.2, 0.1, 0.008), 'soot', drop=('nz',))  # round vent in the gable
B.box((0.0, 1.55, 0.102), (0.12, 0.06, 0.006), 'soot', tint=(0.6, 0.6, 0.6), drop=('nz',))

# ------------------------------------------------------------------ the doors (hinged on the outer posts; closed at rest)
for (N, s) in ((DL, -1), (DR, 1)):
    xs = [-0.25, -0.15, -0.05] if s < 0 else [0.25, 0.15, 0.05]
    N.blk((s * 0.15, 0.7, 0.135), (0.3, 1.0, 0.07), 'rs_boards', bev=0.012, axis='y', tint=PL[2], uv_rot90=True)
    for x in xs[:2]:  # board joints
        N.box((x - s * 0.05, 0.7, 0.171), (0.008, 0.98, 0.004), 'wood_dark', drop=('nz',), tint=(0.5, 0.36, 0.28))
    for y in (0.35, 1.05):  # battens
        N.box((s * 0.15, y, 0.18), (0.28, 0.08, 0.02), 'wood', drop=('nz',), tint=(0.78, 0.6, 0.46))
    # the Z brace: from the free side's bottom batten up to the hinge side's top batten
    N.beam((s * 0.03, 0.39, 0.18), (s * 0.27, 1.01, 0.18), 0.06, 0.022, 'wood', bev=0.006, tint=(0.78, 0.6, 0.46))
    for y in (0.35, 1.05):  # strap hinges on the hinge side
        N.box((s * 0.25, y, 0.195), (0.1, 0.04, 0.012), 'iron', tint=(1.15, 1.15, 1.25))
    N.blk((s * 0.04, 0.75, 0.2), (0.035, 0.035, 0.03), 'wood_dark', bev=0.008, tint=(0.5, 0.36, 0.26))  # knob

# ------------------------------------------------------------------ garlic braid off the right eave, broom, apple crate, grass
B.box((0.475, 1.06, 0.175), (0.035, 0.48, 0.035), 'straw', tint=(1.0, 0.9, 0.6))
for (y, dx) in ((1.12, -0.025), (0.96, 0.025), (0.8, 0.0)):
    B.box((0.475 + dx, y, 0.19), (0.08, 0.08, 0.07), 'enamel', tint=(1.0, 0.96, 0.98), rot=(0, 0, 45 if dx else 0))
B.beam((0.47, 0.22, -0.14), (0.5, 1.12, -0.14), 0.035, 0.035, 'wood', bev=0.006, tint=(0.9, 0.66, 0.44))
B.blk((0.47, 0.12, -0.14), (0.12, 0.24, 0.08), 'straw', bev=0.02, drop=('ny',), tint=(1.05, 0.95, 0.65), lean=(0.01, 0))
B.box((0.47, 0.235, -0.14), (0.08, 0.025, 0.09), 'fabric_red')
crate(B, -0.45, 0.0, 0.25, 0.12, 0.12, 0.2, mat="wood", rot=4)
for (z, c) in ((0.2, (1.15, 0.3, 0.25)), (0.29, (1.2, 0.42, 0.3))):
    B.box((-0.45, 0.14, z), (0.07, 0.06, 0.07), 'enamel', tint=c, rot=(0, 30, 0))
tufts(B, [(-0.47, -0.47), (0.47, 0.42), (0.47, -0.46)], s=0.85)

finish(M, ID, 15)
