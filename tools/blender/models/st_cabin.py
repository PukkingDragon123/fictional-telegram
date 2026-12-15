"""Cozy Cabin (2x2, staffModels.st_cabin): a log cabin on a grass plot with a plank porch in front,
a red gable roof (ridge along x), a porch roof on two posts, a red-brown door, two warm windows with
flower boxes, a stone chimney on the west end, a rocking chair with a pink quilt on the porch.
(Variant 0: red roof, pink quilt.)
    <bvenv python> tools/blender/models/st_cabin.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'st_cabin'
M, B, G, rnd = model(ID, seed=111)
GL = M.obj('glass', cast=False)
X0, X1, Z0, Z1, WY, LG = -0.8, 0.8, -0.8, 0.4, 0.9, 0.16
front = bk.Face('front', Z1)

# ------------------------------------------------------------------ plot: porch planks in front, a low plinth
for k in range(9):
    x = -0.9 + k * 0.2 + 0.1 - 0.1
    B.blk((x + 0.1, 0.05, 0.7), (0.19, 0.1, 0.6), 'wood', bev=0.015, axis='z', drop=('ny',), tint=(1.0, 0.8, 0.6) if k % 2 else (0.92, 0.72, 0.55))
bk.stone_plinth(B, X0, X1, Z0, Z1, h=0.1, out=0.06, min_len=0.3, max_len=0.6)

# ------------------------------------------------------------------ log walls, crossed corners
opens = [(-0.14, 0.14, 0.1, 0.72), (-0.62, -0.3, 0.3, 0.62), (0.3, 0.62, 0.3, 0.62)]
bk.log_wall(B, 'front', Z1 - LG / 2, X0 - 0.12, X1 + 0.12, 0.1, 5, h=LG, w=LG, opens=opens)
bk.log_wall(B, 'back', Z0 + LG / 2, X0 - 0.12, X1 + 0.12, 0.1, 5, h=LG, w=LG)
bk.log_wall(B, 'east', X1 - LG / 2, Z0 - 0.12, Z1 + 0.12, 0.1, 5, h=LG, w=LG, phase=0.5)
bk.log_wall(B, 'west', X0 + LG / 2, Z0 - 0.12, Z1 + 0.12, 0.1, 5, h=LG, w=LG, phase=0.5)
B.box((0, 0.45, Z1 - LG - 0.01), (1.4, 0.7, 0.02), 'rs_dark', drop=('nz', 'ny'))
for xc in (-0.46, 0.46):
    G.box((xc, 0.46, Z1 - 0.09), (0.32, 0.32, 0.01), 'lamp', tint=(1.15, 0.85, 0.55), drop=('nz',))
    for x in (xc - 0.18, xc + 0.18):
        B.blk((x, 0.46, Z1 + 0.01), (0.05, 0.4, 0.06), 'wood_dark', bev=0.01, axis='y', drop=('nz',))
    B.blk((xc, 0.64, Z1 + 0.015), (0.42, 0.05, 0.07), 'wood_dark', bev=0.01, axis='x', drop=('nz',))
    B.box((xc, 0.46, Z1 - 0.03), (0.025, 0.32, 0.025), 'wood_dark')
    B.box((xc, 0.46, Z1 - 0.03), (0.32, 0.025, 0.025), 'wood_dark')
    bk.flower_box(B, front, xc, 0.28, 0.42)
bk.door(B, G, GL, front, 0.0, 0.1, 0.72, 0.26, leaf='red', frame='wood_dark', head='wood_dark', recess=0.0, boards=2)

# ------------------------------------------------------------------ roof: red gable, gable ends, the porch roof on posts
roof = bk.gable_roof(B, X0 - 0.14, X1 + 0.14, Z0, Z1, WY, pitch=45, over=0.12, over_back=0.14, flare=8, rows=4, sag=0.02,
                     mat='rs_shingle_cedar', ridge_mat='ridge')
for x, out in ((X0 + LG / 2, -1), (X1 - LG / 2, 1)):
    bk.gable_infill(B, x, Z0, Z1, WY - 0.03, roof, out=out, mat='wood', step=0.16, depth=0.08)
for x in (-0.82, 0.82):
    B.blk((x, 0.42, 0.88), (0.08, 0.84, 0.08), 'wood_dark', bev=0.015, axis='y', drop=('ny',))
B.blk((0, 0.82, 0.68), (1.86, 0.07, 0.66), 'rs_shingle_cedar', bev=0.02, axis='x', rot=(14, 0, 0), sag=0.01, tint=(1.0, 0.85, 0.8))
B.beam((-0.86, 0.76, 0.9), (0.86, 0.76, 0.9), 0.06, 0.07, 'wood_dark', bev=0.012)

# ------------------------------------------------------------------ stone chimney on the west end
B.blk((-0.9, 0.85, -0.2), (0.22, 1.7, 0.22), 'stone', bev=0.03, axis='y', drop=('ny',), tint=(1.0, 0.98, 0.95), wonk=0.01)
B.steps((-0.9, 1.72, -0.2), (0.26, 0.06, 0.26), 2, 'stone_dark', inset=0.03)

# ------------------------------------------------------------------ rocking chair with a pink quilt on the porch
B.blk((0.5, 0.21, 0.76), (0.18, 0.03, 0.16), 'wood', bev=0.008, tint=(0.9, 0.7, 0.55))
B.blk((0.5, 0.33, 0.68), (0.18, 0.26, 0.03), 'wood', bev=0.008, rot=(-10, 0, 0), tint=(0.9, 0.7, 0.55))
for x in (0.42, 0.58):
    B.beam((x, 0.12, 0.66), (x, 0.12, 0.86), 0.025, 0.03, 'wood_dark', bev=0.006)
    B.box((x, 0.165, 0.76), (0.025, 0.07, 0.025), 'wood_dark')
B.blk((0.5, 0.25, 0.77), (0.15, 0.04, 0.14), 'fabric_pink', bev=0.012, tint=(1.1, 0.95, 1.0))
tufts(B, [(-0.97, -0.97), (0.97, -0.97), (-0.97, 0.2), (0.97, 0.1), (0.2, -0.97)], s=0.85)

finish(M, ID, 40)
