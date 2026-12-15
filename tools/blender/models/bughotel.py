"""Bug Hotel (1x1, decorModels bugHotel): a framed wooden box on a dark base, the lower half packed
with log ends with dark bug holes, the upper half split into pinecones (left) and straw (right), a
dark back, a red three-step roof whose front stays flat at z 0.25 for the HOTEL plaque
(structureDecals), a bee and a beetle visiting, grass.
    <bvenv python> tools/blender/models/bughotel.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'bughotel'
M, B, G, rnd = model(ID, seed=251)
X0, X1, Z0, Z1 = -0.45, 0.35, -0.25, 0.15
XC = (X0 + X1) / 2

B.box((XC, 0.05, -0.05), (0.8, 0.1, 0.4), 'wood_dark', drop=('ny',))
B.box((XC, 0.65, -0.205), (0.82, 1.1, 0.11), 'wood_dark', drop=('ny',), tint=(0.7, 0.6, 0.55))  # dark back
# frame: sides, bottom, middle shelf, top, the divider up top
for x in (X0 + 0.05, X1 - 0.05):
    B.box((x, 0.65, -0.05), (0.1, 1.1, 0.4), 'wood', drop=('ny',), tint=(1.0, 0.8, 0.6))
for y in (0.15, 0.65, 1.15):
    B.box((XC, y, -0.05), (0.62, 0.1, 0.4), 'wood', tint=(1.0, 0.8, 0.6))
B.box((-0.1, 0.9, -0.05), (0.1, 0.4, 0.4), 'wood', tint=(1.0, 0.8, 0.6))
# lower half: log ends with bug holes
for i in range(3):
    for j in range(4):
        x = X0 + 0.17 + j * 0.155
        y = 0.27 + i * 0.13
        B.beam((x, y, Z1 - 0.2), (x, y, Z1 - 0.005), 0.13, 0.12, 'logs', bev=0.015, ends='logend_sq_a' if (i + j) % 2 else 'logend_sq_b',
               tint=(0.62, 0.5, 0.42))
        if (i * 3 + j) % 3 == 0:
            B.box((x, y, Z1), (0.035, 0.035, 0.01), 'soot', drop=('nz',))
# upper left: pinecones; upper right: straw
for (x, y) in ((-0.35, 0.78), (-0.24, 0.8), (-0.3, 0.98), (-0.35, 1.05), (-0.22, 1.0)):
    B.lathe((x, y - 0.06, 0.05), [(0.0, 0.0), (0.05, 0.03), (0.055, 0.07), (0.03, 0.11), (0.0, 0.12)], 'logs', sides=8, phase=22.5,
            tint=(0.62, 0.45, 0.3))
B.box((0.12, 0.9, 0.0), (0.38, 0.4, 0.28), 'straw', tint=(1.1, 1.0, 0.8))
for x in (0.0, 0.1, 0.2):
    B.box((x, 0.9, 0.145), (0.03, 0.38, 0.01), 'straw', drop=('nz',), tint=(0.85, 0.72, 0.5))
# red three-step roof (front of every step at z 0.25)
for i in range(3):
    w = 1.0 - i * 0.2
    B.box((-0.05, 1.25 + i * 0.1, -0.05), (w, 0.1, 0.6), 'rs_redc', tint=(1.0, 0.88, 0.85) if i % 2 else (0.88, 0.8, 0.78))
# a bee and a beetle visiting
B.box((-0.3, 0.35, 0.21), (0.05, 0.04, 0.04), 'rs_yellow')
B.box((-0.3, 0.36, 0.235), (0.02, 0.05, 0.01), 'soot')
B.box((0.2, 0.95, 0.165), (0.05, 0.04, 0.03), 'soot', tint=(1.5, 1.5, 1.7))
tufts(B, [(-0.45, 0.4), (0.4, 0.35), (0.42, -0.4)], s=0.8)

finish(M, ID, 15)
