"""Rain Barrel Sprinkler (1x1, decorModels.sprinkler): a stave rain barrel with iron hoops, water and a
floating leaf in its open top, a downspout over it, a spigot and a green hose to a brass sprinkler
stand, the spinning head (part0: two crossed arms, nozzles, flung droplets), wet grass and happy
flowers round it.
    <bvenv python> tools/blender/models/sprinkler.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'sprinkler'
M, B, G, rnd = model(ID, seed=151)
HEAD = M.obj('part0', pivot=(0.1, 0.6, 0.3))
oct8 = dict(sides=8, phase=22.5)
BX, BZ = -0.25, -0.25

# ------------------------------------------------------------------ the rain barrel
B.lathe((BX, 0, BZ), [(0.22, 0.0), (0.25, 0.2), (0.26, 0.4), (0.25, 0.6), (0.22, 0.8)], 'wood', uv='cylY90',
        tint=(0.95, 0.72, 0.52), **oct8)
for y in (0.15, 0.65):
    B.lathe((BX, y - 0.03, BZ), [(0.265, 0), (0.265, 0.06)], 'iron', tint=(1.2, 1.2, 1.25), **oct8)
B.lathe((BX, 0.8, BZ), [(0.22, 0.0), (0.19, 0.0)], 'wood_dark', **oct8)
B.lathe((BX, 0.74, BZ), [(0.19, 0.0), (0.0, 0.0)], 'water', **oct8)
B.box((BX - 0.05, 0.745, BZ - 0.05), (0.07, 0.01, 0.05), 'leaf', rot=(0, 30, 0))
# downspout coming down from above, elbow over the barrel
B.box((-0.5, 1.0, -0.3), (0.07, 0.42, 0.07), 'chrome', drop=('ny',))
B.beam((-0.5, 1.15, -0.3), (-0.36, 1.12, -0.3), 0.07, 0.07, 'chrome', bev=0.01)
# spigot + hose to the stand
B.beam((BX + 0.18, 0.2, BZ + 0.18), (BX + 0.28, 0.2, BZ + 0.28), 0.04, 0.04, 'iron', bev=0.008, tint=(1.3, 1.3, 1.35))
pts = [(0.05, 0.18, 0.05), (0.15, 0.04, 0.1), (0.2, 0.03, 0.2), (0.12, 0.03, 0.3)]
for a, b in zip(pts, pts[1:]):
    B.beam(a, b, 0.04, 0.035, 'leaf', bev=0.01, tint=(0.75, 1.25, 0.8))
# the stand
B.blk((0.15, 0.03, 0.25), (0.2, 0.06, 0.2), 'iron', bev=0.01, drop=('ny',), tint=(1.2, 1.2, 1.25))
B.lathe((0.1, 0.06, 0.3), [(0.025, 0), (0.025, 0.46)], 'brass', **oct8)
B.blk((0.1, 0.55, 0.3), (0.05, 0.05, 0.05), 'chrome', bev=0.01)
# the spinning head (part0): crossed brass arms, nozzles, flung droplets
HEAD.beam((-0.15, 0.65, 0.3), (0.35, 0.65, 0.3), 0.05, 0.05, 'brass', bev=0.01, tint=(1.1, 1.0, 0.75))
HEAD.beam((0.1, 0.65, 0.05), (0.1, 0.65, 0.55), 0.05, 0.05, 'brass', bev=0.01, tint=(1.1, 1.0, 0.75))
for (x, z) in ((-0.15, 0.3), (0.35, 0.3), (0.1, 0.05), (0.1, 0.55)):
    HEAD.box((x, 0.7, z), (0.05, 0.06, 0.05), 'iron', tint=(1.3, 1.3, 1.35))
for (x, z, y) in ((-0.3, 0.3, 0.8), (0.5, 0.3, 0.8), (0.1, -0.1, 0.8), (0.1, 0.7, 0.8), (-0.4, 0.2, 0.7), (0.6, 0.4, 0.7)):
    HEAD.box((x, y, z), (0.035, 0.05, 0.035), 'water', tint=(1.6, 1.8, 2.0))
# wet patch + happy flowers
B.lathe((0.1, 0.003, 0.3), [(0.32, 0), (0.0, 0.0001)], 'moss', tint=(0.7, 0.85, 0.75), **oct8)
FL = [(1.2, 0.5, 0.8), (1.3, 1.1, 0.4), (1.3, 1.3, 1.3), (1.2, 0.5, 0.8)]
for i, (x, z) in enumerate(((0.3, 0.0), (0.4, 0.1), (-0.1, 0.4), (0.3, 0.42))):
    B.box((x, 0.06, z), (0.025, 0.12, 0.025), 'leaf')
    B.box((x, 0.13, z), (0.06, 0.04, 0.06), 'fabric_white', tint=FL[i])
tufts(B, [(-0.45, 0.4), (0.45, -0.4), (0.05, -0.45)], s=0.8)

finish(M, ID, 15)
