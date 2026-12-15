"""Bubble Aerator (1x1 in water, structureModels.aeratorModel): a red-and-white banded buoy, a steel
mast and a yellow light on top.
    <bvenv python> tools/blender/models/aerator.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'aerator'
M, B, G, rnd = model(ID, seed=131)
oct8 = dict(sides=8, phase=22.5)
for k in range(5):  # bands, 0.1 each: red, white, red, white, red (a bulge round the middle)
    r = (0.24, 0.27, 0.28, 0.27, 0.22)[k]
    B.lathe((0, 0.1 * k, 0), [(r, 0), (r, 0.1)], 'enamel' if k % 2 else 'rs_redc', tint=(1.15, 1.12, 1.08) if k % 2 else None, **oct8)
B.lathe((0, 0.5, 0), [(0.22, 0), (0.1, 0.06), (0.0, 0.07)], 'rs_redc', **oct8)
B.lathe((0, 0.0, 0), [(0.0, 0.0), (0.24, 0.0)], 'rs_redc', **oct8)
for a in range(0, 360, 90):  # rivets on the white bands
    x, z = math.cos(math.radians(a + 22.5)) * 0.27, math.sin(math.radians(a + 22.5)) * 0.27
    B.box((x, 0.15, z), (0.03, 0.03, 0.03), 'iron', tint=(1.4, 1.4, 1.45))
B.blk((0, 0.75, 0), (0.06, 0.4, 0.06), 'chrome', bev=0.01, axis='y', drop=('ny',))
B.blk((0, 0.88, 0), (0.12, 0.03, 0.12), 'iron', bev=0.008, tint=(1.3, 1.3, 1.35))
G.blk((0, 0.94, 0), (0.09, 0.09, 0.09), 'rs_bulb', bev=0.02)
B.steps((0, 0.985, 0), (0.12, 0.03, 0.12), 1, 'iron', inset=0.02, tint=(1.3, 1.3, 1.35))

finish(M, ID, 15)
