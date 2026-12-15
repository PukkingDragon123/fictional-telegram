"""Feed Silo (1x1, facilityModels.feedsilo): a corrugated mini silo (an octagon, darker bands) on a
stone footing, a red cone roof with a vent and the fish weather vane, the white panel with the
orange fish on the front, a ladder on the left, a feed chute down to a trough of pellets on the
front right, a feed sack leaning on the left. Node 'vane' (pivot -0.05, 0, -0.15) rides the voxel
vane part ([v34 resort] name): it spins round y.
    <bvenv python> tools/blender/models/feedsilo.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'feedsilo'
M, B, G, rnd = model(ID, seed=181)
oct8 = dict(sides=8, phase=22.5)
CX, CZ, R = 0.0, -0.1, 0.36
VANE = M.obj('vane', pivot=(-0.05, 0.0, -0.15))

B.lathe((CX, 0, CZ), [(R + 0.06, 0), (R + 0.06, 0.1)], 'stone', close_top=True, tint=(1.0, 0.98, 0.95), wonk=0.008, **oct8)
B.lathe((CX, 0.1, CZ), [(R, 0), (R, 1.2)], 'chrome', uv='cylY90', tint=(0.74, 0.8, 0.86), **oct8)
for y in (0.5, 1.0):  # darker bands
    B.lathe((CX, y, CZ), [(R + 0.015, 0), (R + 0.015, 0.08)], 'iron', tint=(1.35, 1.38, 1.45), **oct8)
for k in range(8):  # corrugation ribs on the corners
    a = math.radians(22.5 + 45 * k)
    B.box((CX + math.cos(a) * (R - 0.005), 0.7, CZ + math.sin(a) * (R - 0.005)), (0.03, 1.2, 0.03), 'chrome',
          rot=(0, -math.degrees(a), 0), tint=(1.0, 1.04, 1.1), drop=('ny', 'py'))
# red cone roof (stepped), vent
B.lathe((CX, 1.3, CZ), [(R + 0.08, 0.0), (R + 0.08, 0.05), (0.3, 0.12), (0.22, 0.2), (0.14, 0.28), (0.07, 0.36), (0.0, 0.38)],
        'rs_redc', tint=(1.0, 0.95, 0.95), **oct8)
B.lathe((CX, 1.66, CZ), [(0.05, 0), (0.05, 0.1)], 'iron', close_top=True, tint=(1.2, 1.2, 1.25), **oct8)
# fish weather vane: pole, arrow fish, gold eye and tip
VANE.box((CX - 0.025, 1.95, CZ - 0.025), (0.03, 0.4, 0.03), 'iron', drop=('ny',))
VANE.blk((CX - 0.025, 2.3, CZ - 0.025), (0.3, 0.12, 0.03), 'iron', bev=0.02, tint=(1.4, 1.4, 1.45))
VANE.prism((CX + 0.12, 2.3, CZ - 0.025), (CX + 0.2, 2.3, CZ - 0.025), [(-0.08, -0.015), (0.08, -0.015), (0.08, 0.015), (-0.08, 0.015)],
           'iron', tint=(1.4, 1.4, 1.45))
for zz in (0.018, -0.018):
    VANE.box((CX - 0.13, 2.32, CZ - 0.025 + zz), (0.03, 0.03, 0.008), 'brass', tint=(1.3, 1.2, 0.7))
# the fish panel on the front
B.box((0.0, 0.75, CZ + R + 0.01), (0.5, 0.3, 0.03), 'paint_white', drop=('nz',))
sign(B, 'resort_fishpanel', (0.0, 0.75, CZ + R + 0.027), size=(0.5, 0.3))
# ladder on the left
for z in (-0.225, -0.025):
    B.box((-0.42, 0.75, z), (0.03, 1.3, 0.03), 'chrome', drop=('ny',))
for k in range(8):
    B.box((-0.42, 0.18 + k * 0.16, -0.125), (0.025, 0.025, 0.2), 'iron', tint=(1.3, 1.3, 1.35))
# chute: hopper spout -> slanted pipe -> trough with pellets
B.blk((0.25, 0.47, 0.22), (0.2, 0.15, 0.15), 'iron', bev=0.015, tint=(1.3, 1.3, 1.35))
B.beam((0.25, 0.42, 0.28), (0.25, 0.14, 0.42), 0.09, 0.09, 'chrome', bev=0.012)
B.box((0.25, 0.08, 0.4), (0.4, 0.1, 0.2), 'wood', drop=('ny',), tint=(0.85, 0.66, 0.5))
B.box((0.25, 0.135, 0.4), (0.34, 0.02, 0.14), 'soil', tint=(1.55, 1.05, 0.62))
for (x, z) in ((0.18, 0.37), (0.3, 0.43), (0.05, 0.45)):
    B.box((x, 0.155, z), (0.04, 0.03, 0.04), 'soil', tint=(1.6, 1.0, 0.55))
# feed sack leaning on the left, blue fish print
B.blk((-0.37, 0.2, 0.27), (0.24, 0.38, 0.22), 'straw', bev=0.07, rot=(6, 0, -8), tint=(1.05, 0.95, 0.8))
B.box((-0.37, 0.41, 0.27), (0.14, 0.05, 0.12), 'straw', tint=(0.85, 0.75, 0.6))
B.box((-0.36, 0.2, 0.385), (0.1, 0.06, 0.01), 'rs_blue', drop=('nz',))
tufts(B, [(-0.45, -0.45), (0.45, -0.45), (0.45, 0.15), (-0.1, 0.45)], s=0.8)

finish(M, ID, 40)
