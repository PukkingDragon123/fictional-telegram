"""Snack Bowl (1x1, farmModels.snackbowl): a bark stump with a few flared roots, a cream ceramic bowl
on it (a foot, near-vertical walls, a blue rolled rim, the inside floor at 0.5 where the game's food
pile sits), glaze highlights, a brown painted paw on the front, a red toadstool against the stump,
moss, grass. (Variant 0: cream glaze, blue rim. The food pile and the crumbs are the farm rig's
Slot mesh: report.)
    <bvenv python> tools/blender/models/snackbowl.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'snackbowl'
M, B, G, rnd = model(ID, seed=241)
oct8 = dict(sides=8, phase=22.5)

# stump + roots
B.lathe((0, 0, 0), [(0.3, 0.0), (0.29, 0.3)], 'logs', uv='cylY90', tint=(0.62, 0.5, 0.42), wonk=0.006, **oct8)
for a in (20, 140, 260):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    B.beam((c * 0.22, 0.09, s * 0.22), (c * 0.4, 0.02, s * 0.4), 0.09, 0.08, 'logs', bev=0.015, tint=(0.55, 0.44, 0.38))
# the bowl: foot, outer wall, the rim, the inner wall and floor
B.lathe((0, 0.3, 0), [(0.3, 0.0), (0.4, 0.1), (0.44, 0.22), (0.45, 0.4)], 'enamel', tint=(1.08, 1.02, 0.9), **oct8)
B.lathe((0, 0.7, 0), [(0.45, 0.0), (0.47, 0.05), (0.45, 0.1), (0.35, 0.1), (0.35, 0.08)], 'enamel', tint=(0.55, 0.78, 1.1), **oct8)
B.lathe((0, 0.5, 0), [(0.0, 0.0), (0.34, 0.0), (0.35, 0.28)], 'enamel', tint=(0.9, 0.85, 0.76), **oct8)
B.box((-0.36, 0.62, -0.12), (0.04, 0.1, 0.06), 'paint_white', rot=(0, 30, 0), tint=(1.2, 1.2, 1.2))
# painted brown paw on the front of the bowl
B.box((0.0, 0.5, 0.425), (0.12, 0.1, 0.01), 'rs_beaver', drop=('nz',), tint=(0.8, 0.75, 0.75))
for dx, dy in ((-0.07, 0.08), (-0.025, 0.11), (0.025, 0.11), (0.07, 0.08)):
    B.box((dx, 0.5 + dy, 0.43), (0.04, 0.04, 0.01), 'rs_beaver', drop=('nz',), tint=(0.8, 0.75, 0.75))
# toadstool, moss, grass
B.lathe((0.28, 0, -0.33), [(0.025, 0), (0.025, 0.1)], 'paint_white', **oct8)
B.lathe((0.28, 0.1, -0.33), [(0.08, 0), (0.07, 0.03), (0.0, 0.06)], 'rs_redc', **oct8)
B.box((0.25, 0.15, -0.31), (0.02, 0.01, 0.02), 'paint_white')
B.blk((-0.12, 0.31, -0.28), (0.18, 0.03, 0.08), 'moss', bev=0.01)
tufts(B, [(-0.38, 0.32), (0.4, 0.25), (-0.4, -0.3), (0.05, 0.45)], s=0.75)

finish(M, ID, 15)
