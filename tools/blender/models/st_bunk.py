"""Bunkhouse (2x1, staffModels.st_bunk): a long log bunkhouse on a stone base, crossed log ends at the
corners, a green gable roof (ridge along x), two warm windows and a plank door in front, the BUNKS
board between them, a stovepipe, a laundry line with a striped towel. (Variant 0: green roof.)
    <bvenv python> tools/blender/models/st_bunk.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'st_bunk'
M, B, G, rnd = model(ID, seed=101)
GL = M.obj('glass', cast=False)
X0, X1, Z0, Z1, WY, LG = -0.9, 0.9, -0.4, 0.4, 0.8, 0.14
front = bk.Face('front', Z1)

bk.stone_plinth(B, X0, X1, Z0, Z1, h=0.1, out=0.08, min_len=0.3, max_len=0.6)
opens = [(-0.12, 0.12, 0.1, 0.62), (-0.6, -0.3, 0.3, 0.6), (0.4, 0.7, 0.3, 0.6)]
bk.log_wall(B, 'front', Z1 - LG / 2, X0 - 0.1, X1 + 0.1, 0.1, 5, h=LG, w=LG, opens=opens)
bk.log_wall(B, 'back', Z0 + LG / 2, X0 - 0.1, X1 + 0.1, 0.1, 5, h=LG, w=LG)
bk.log_wall(B, 'east', X1 - LG / 2, Z0 - 0.1, Z1 + 0.1, 0.1, 5, h=LG, w=LG, phase=0.5)
bk.log_wall(B, 'west', X0 + LG / 2, Z0 - 0.1, Z1 + 0.1, 0.1, 5, h=LG, w=LG, phase=0.5)
B.box((0, 0.45, Z1 - LG - 0.01), (1.6, 0.7, 0.02), 'rs_dark', drop=('nz', 'ny'))  # inside, behind door and windows

# windows: warm glow, a cross, chunky frames, a sill
for xc in (-0.45, 0.55):
    G.box((xc, 0.45, Z1 - 0.08), (0.3, 0.3, 0.01), 'lamp', tint=(1.15, 0.85, 0.55), drop=('nz',))
    for x in (xc - 0.17, xc + 0.17):
        B.blk((x, 0.45, Z1 + 0.01), (0.05, 0.38, 0.06), 'wood_dark', bev=0.01, axis='y', drop=('nz',))
    for y in (0.27, 0.63):
        B.blk((xc, y, Z1 + 0.015), (0.4, 0.05, 0.07), 'wood_dark', bev=0.01, axis='x', drop=('nz',))
    B.box((xc, 0.45, Z1 - 0.03), (0.025, 0.3, 0.025), 'wood_dark')
    B.box((xc, 0.45, Z1 - 0.03), (0.3, 0.025, 0.025), 'wood_dark')
bk.door(B, G, GL, front, 0.0, 0.1, 0.62, 0.22, leaf='wood', frame='wood_dark', head='wood_dark', recess=0.0, boards=2)

# roof: gable, ridge along x; gable ends; stovepipe
roof = bk.gable_roof(B, X0 - 0.12, X1 + 0.12, Z0, Z1, WY, pitch=45, over=0.1, over_back=0.1, flare=8, rows=3, sag=0.02,
                     mat='rs_shingle_green', ridge_mat='ridge')
for x, out in ((X0 + LG / 2, -1), (X1 - LG / 2, 1)):
    bk.gable_infill(B, x, Z0, Z1, WY - 0.03, roof, out=out, mat='wood', step=0.14, depth=0.08)
B.box((0.65, 1.3, -0.05), (0.1, 0.6, 0.1), 'iron', drop=('ny',), tint=(1.3, 1.3, 1.35))
B.steps((0.65, 1.6, -0.05), (0.16, 0.06, 0.16), 2, 'iron', inset=0.025, tint=(1.4, 1.4, 1.45))

# BUNKS board on the wall over the door
B.blk((0.0, 0.76, Z1 + 0.03), (0.66, 0.2, 0.04), 'wood_honey', bev=0.012, drop=('nz',), tint=(1.05, 0.95, 0.8))
sign(B, 'resort_bunks', (0.0, 0.76, Z1 + 0.055), size=(0.6, 0.18))

# laundry line off the east end: two posts, a rope, a striped towel
for x in (0.6, 1.0):
    B.blk((x, 0.46, 0.62), (0.045, 0.92, 0.045), 'wood_dark', bev=0.01, axis='y', drop=('ny',))
rope(B, (0.6, 0.9, 0.62), (1.0, 0.9, 0.62), w=0.015, sag=0.02)
B.blk((0.75, 0.79, 0.62), (0.15, 0.2, 0.015), 'fabric_red', bev=0.004, tint=(1.0, 0.9, 0.9))
for y in (0.75, 0.83):
    B.box((0.75, y, 0.622), (0.15, 0.025, 0.016), 'fabric_white')
tufts(B, [(-0.97, 0.45), (0.2, 0.47), (-0.6, -0.47), (0.97, -0.45)], s=0.85)

finish(M, ID, 40)
