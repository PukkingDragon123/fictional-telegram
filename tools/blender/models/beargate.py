"""Bear-Proof Gate (1x1, defenseModels.beargate): two stone pillars with pale caps, a plank gate
between them with two iron bands and bright bolts, iron spikes along the top, the cream NO BEARS
paw-print plaque on the front.
    <bvenv python> tools/blender/models/beargate.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'beargate'
M, B, G, rnd = model(ID, seed=271)
for x in (-0.4, 0.4):
    for k in range(4):  # stacked stone blocks, a little staggered
        B.blk((x + (0.01 if k % 2 else -0.01), 0.165 + k * 0.33, 0.0), (0.21, 0.32, 0.41), 'stone', bev=0.03, drop=('ny',) if k == 0 else (),
              tint=(1.0, 0.98, 0.95) if k % 2 else (0.92, 0.9, 0.88), wonk=0.01)
    B.blk((x, 1.35, 0.0), (0.25, 0.06, 0.45), 'stone', bev=0.02, tint=(1.15, 1.12, 1.05))
# the plank gate, two iron bands, bolts
for i in range(6):
    x = -0.25 + i * 0.1
    B.box((x, 0.6, -0.0), (0.095, 1.1, 0.2), 'wood', drop=('ny',), tint=(0.9, 0.68, 0.5) if i % 2 else (1.0, 0.76, 0.55))
for y in (0.35, 0.95):
    B.box((0.0, y, 0.0), (0.62, 0.1, 0.22), 'iron', tint=(1.2, 1.2, 1.25))
    for x in (-0.2, 0.1):
        B.box((x, y, 0.115), (0.04, 0.04, 0.02), 'chrome', drop=('nz',))
# spikes along the top
for i in range(6):
    x = -0.25 + i * 0.1
    B.box((x, 1.2, -0.05), (0.08, 0.1, 0.08), 'iron', tint=(1.2, 1.2, 1.25))
    if i % 2 == 0:
        B.beam((x, 1.25, -0.05), (x, 1.43, -0.05), 0.04, 0.04, 'chrome', bev=0.008)
# NO BEARS plaque: cream board, a red paw
B.box((-0.0, 0.65, 0.11), (0.2, 0.3, 0.02), 'paper', drop=('nz',), tint=(1.1, 1.05, 0.95))
B.box((-0.0, 0.62, 0.122), (0.1, 0.08, 0.01), 'rs_redc', drop=('nz',))
for dx in (-0.05, 0.0, 0.05):
    B.box((dx, 0.71, 0.122), (0.035, 0.035, 0.01), 'rs_redc', drop=('nz',))
B.box((-0.0, 0.62, 0.127), (0.12, 0.012, 0.005), 'rs_redc', rot=(0, 0, 40), tint=(0.7, 0.6, 0.6))

finish(M, ID, 15)
