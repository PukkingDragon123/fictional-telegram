"""Tag Rack (1x1, facilityModels.tagrack): two honey-wood posts on feet, the DO NOT / EAT! header
board between them, a dowel with four red tags hanging off it (nodes tag0..tag3, pivot x, 0.7, 0.075, ride the voxel
tags: [v34 resort] names, they sway), a shelf with a stack of spare tags, a twine ball and a pencil.
    <bvenv python> tools/blender/models/tagrack.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'tagrack'
M, B, G, rnd = model(ID, seed=171)
HONEY = (1.1, 0.95, 0.78)

for x in (-0.45, 0.45):
    B.blk((x, 0.8, 0.0), (0.1, 1.6, 0.1), 'wood_honey', bev=0.02, axis='y', drop=('ny',), tint=HONEY)
    B.box((x, 1.6, 0.0), (0.09, 0.02, 0.09), 'wood_honey', tint=(1.25, 1.1, 0.9))
    B.blk((x, 0.05, 0.0), (0.2, 0.1, 0.4), 'wood_honey', bev=0.02, drop=('ny',), tint=(0.95, 0.8, 0.62))
# header board: dark back, paper front with the card
B.blk((0.0, 1.2, 0.05), (1.1, 0.7, 0.05), 'wood_dark', bev=0.015)
sign(B, 'resort_donoteat', (0.0, 1.2, 0.078), size=(1.06, 0.66))
# dowel + four red tags (a white eyelet, a white stripe, dark backs)
B.beam((-0.42, 0.725, 0.075), (0.42, 0.725, 0.075), 0.05, 0.05, 'wood', bev=0.01, tint=(0.85, 0.68, 0.52))
for i, cx in enumerate((-0.275, -0.075, 0.125, 0.325)):
    a = (-3, 2, -2, 3)[i]
    T = M.obj('tag%d' % i, pivot=(cx, 0.7, 0.075))
    T.box((cx, 0.68, 0.075), (0.012, 0.05, 0.012), 'rs_rope')
    T.blk((cx, 0.49, 0.075), (0.15, 0.34, 0.04), 'rs_redc', bev=0.012, rot=(0, 0, a), tint=(1.0, 0.95, 0.95))
    T.box((cx, 0.61, 0.098), (0.05, 0.05, 0.01), 'paint_white', rot=(0, 0, a), drop=('nz',))
    T.box((cx, 0.47, 0.098), (0.1, 0.03, 0.01), 'paint_white', rot=(0, 0, a), drop=('nz',))
# shelf: spare tags, twine ball, pencil
B.blk((0.0, 0.175, 0.025), (0.8, 0.05, 0.25), 'wood_honey', bev=0.012, tint=HONEY)
for k in range(3):
    B.box((-0.225, 0.225 + k * 0.05, 0.03), (0.15, 0.05, 0.15), 'rs_redc' if k % 2 == 0 else 'paint_white', tint=(1, 1, 1))
B.lathe((0.1, 0.2, 0.025), [(0.0, 0.0), (0.07, 0.03), (0.09, 0.09), (0.07, 0.15), (0.0, 0.17)], 'rs_rope', sides=8, phase=22.5,
        tint=(0.95, 0.8, 0.6))
B.beam((0.2, 0.215, 0.07), (0.37, 0.215, 0.025), 0.03, 0.03, 'enamel', bev=0.006, tint=(1.25, 1.05, 0.4))
B.box((0.375, 0.215, 0.024), (0.025, 0.03, 0.03), 'fabric_pink')
tufts(B, [(-0.45, 0.35), (0.45, -0.35), (0.45, 0.38)], s=0.8)

finish(M, ID, 15)
