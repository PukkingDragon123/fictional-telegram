"""Spiky Barricade (1x1, defenseModels.barricade): a bark log beam along x on two X-shaped trestles,
sharpened stakes bristling out front and back (pale tips), rope lashings at the crossings, grass.
    <bvenv python> tools/blender/models/barricade.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'barricade'
M, B, G, rnd = model(ID, seed=261)
BARK = (0.62, 0.5, 0.42)
# two X trestles (each a pair of crossing legs)
for (x0, x1) in ((-0.45, -0.1), (0.1, 0.45)):
    for (a, b) in ((x0, x1), (x1, x0)):
        B.beam((a, 0.0, 0.0), (b, 0.85, 0.0), 0.08, 0.08, 'wood', bev=0.015, tint=(0.95, 0.75, 0.55))
# the log beam along x
B.beam((-0.52, 0.5, 0.0), (0.52, 0.5, 0.0), 0.2, 0.2, 'logs', bev=0.035, ends='logend_sq_a', tint=BARK)
# sharpened stakes out front and back, rising a little, pale points
for x in (-0.3, 0.0, 0.3):
    for d in (1, -1):
        z0, z1 = d * 0.08, d * 0.45
        B.beam((x, 0.52, z0), (x, 0.66, z1 - d * 0.1), 0.08, 0.08, 'wood', bev=0.015, tint=(0.95, 0.75, 0.55))
        B.beam((x, 0.66, z1 - d * 0.1), (x, 0.68, z1), 0.05, 0.05, 'wood_honey', bev=0.01, tint=(1.25, 1.15, 1.0))
# rope lashings at the crossings
for x in (-0.27, 0.27):
    B.blk((x, 0.45, 0.0), (0.06, 0.12, 0.24), 'rs_rope', bev=0.015)
tufts(B, [(-0.3, 0.35), (0.15, -0.35), (0.35, 0.35)], s=0.8)

finish(M, ID, 15)
