"""Sprinkler Cannon (1x1, defenseModels.sprinklercannon): a plank cart on four iron-rimmed wheels,
a rain barrel with iron hoops and blue water on top, a brass valve wheel, and the turret (node
'turret', pivot 0, 1.1, 0): a brass swivel and a long brass nozzle with a dark mouth. The game turns
the voxel turret group to aim: the node rides it once the lead names it (report); until then it
points to the front.
    <bvenv python> tools/blender/models/sprinklercannon.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'sprinklercannon'
M, B, G, rnd = model(ID, seed=311)
T = M.obj('turret', pivot=(0, 1.1, 0))
oct8 = dict(sides=8, phase=22.5)

# cart deck + wheels
for k in range(4):
    B.blk((-0.0, 0.25, -0.3 + k * 0.2), (0.82, 0.1, 0.19), 'wood', bev=0.015, axis='x', tint=(0.95, 0.75, 0.55) if k % 2 else (0.88, 0.68, 0.5))
for x in (-0.45, 0.45):
    for z in (-0.2, 0.3):
        oct_prism(B, (x - 0.05, 0.2, z), (x + 0.05, 0.2, z), 0.18, 'wood_dark', tint=(0.85, 0.75, 0.7))
        B.box((x + (0.055 if x > 0 else -0.055), 0.2, z), (0.02, 0.08, 0.08), 'iron', tint=(1.3, 1.3, 1.35))
# rain barrel (bulging staves, hoops, water)
B.lathe((0.0, 0.3, 0.0), [(0.26, 0.0), (0.3, 0.2), (0.31, 0.38), (0.3, 0.55), (0.26, 0.75)], 'wood', uv='cylY90',
        tint=(0.75, 0.58, 0.42), **oct8)
for y in (0.4, 0.9):
    B.lathe((0.0, y, 0.0), [(0.31, 0), (0.31, 0.07)], 'iron', tint=(1.2, 1.2, 1.25), **oct8)
B.lathe((0.0, 1.03, 0.0), [(0.26, 0.0), (0.22, 0.02)], 'wood_dark', **oct8)
B.lathe((0.0, 1.04, 0.0), [(0.22, 0.0), (0.0, 0.0)], 'water', **oct8)
# brass valve wheel on the right
B.beam((0.24, 0.65, 0.0), (0.38, 0.65, 0.0), 0.04, 0.04, 'brass', bev=0.008)
for a in (0, 45, 90, 135):
    B.box((0.4, 0.65, 0.0), (0.02, 0.18, 0.03), 'brass', rot=(a, 0, 0), tint=(1.1, 1.0, 0.8))
# the turret: swivel + nozzle angled up a little, dark mouth
T.lathe((0.0, 1.04, 0.0), [(0.09, 0.0), (0.09, 0.16)], 'brass', close_top=True, tint=(0.9, 0.8, 0.6), **oct8)
T.beam((0.0, 1.22, 0.0), (0.0, 1.42, 0.7), 0.17, 0.17, 'brass', bev=0.03, tint=(1.1, 1.0, 0.8))
oct_prism(T, (0.0, 1.4, 0.62), (0.0, 1.43, 0.75), 0.11, 'brass', tint=(0.85, 0.75, 0.55))
T.box((0.0, 1.43, 0.755), (0.1, 0.1, 0.01), 'soot', drop=('nz',))
tufts(B, [(-0.45, 0.45), (0.45, -0.45)], s=0.75)

finish(M, ID, 15)
