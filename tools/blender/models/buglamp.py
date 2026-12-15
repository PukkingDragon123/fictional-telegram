"""Porch Bug Lamp (1x1, decorModels.buglamp): a bark post on a stone with a bracket arm, a little
iron cage lamp hanging from it (warm glow inside), moths circling it (part0, spins round the lamp),
a porch-step crate with a jar of fireflies (the BUGS stencil decal sits on its front at z 0.35).
    <bvenv python> tools/blender/models/buglamp.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'buglamp'
M, B, G, rnd = model(ID, seed=161)
GL = M.obj('glass', cast=False)
MOTHS = M.obj('part0', pivot=(0.2, 1.0, -0.1))

B.blk((-0.05, 0.05, -0.05), (0.26, 0.1, 0.24), 'stone', bev=0.03, drop=('ny',), wonk=0.01)
B.blk((-0.1, 0.78, -0.1), (0.1, 1.46, 0.1), 'logs', bev=0.02, axis='y', drop=('ny',), tint=(0.62, 0.5, 0.42), wonk=0.006)
B.beam((-0.16, 1.45, -0.1), (0.27, 1.45, -0.1), 0.08, 0.08, 'wood_dark', bev=0.012)
B.beam((-0.05, 1.3, -0.1), (0.05, 1.42, -0.1), 0.04, 0.04, 'wood_dark', bev=0.008)
# the cage lamp: hook, top and bottom plates, four corner bars, the glow inside
B.box((0.2, 1.36, -0.1), (0.02, 0.1, 0.02), 'iron')
B.steps((0.2, 1.22, -0.1), (0.3, 0.05, 0.3), 2, 'iron', inset=0.05, tint=(1.0, 1.0, 1.05))
B.blk((0.2, 0.85, -0.1), (0.3, 0.06, 0.3), 'iron', bev=0.01, tint=(1.0, 1.0, 1.05))
for dx in (-0.12, 0.12):
    for dz in (-0.12, 0.12):
        B.box((0.2 + dx, 1.03, -0.1 + dz), (0.035, 0.32, 0.035), 'iron', tint=(1.2, 1.2, 1.25))
G.blk((0.2, 1.03, -0.1), (0.14, 0.26, 0.14), 'rs_bulb', bev=0.03)
glass_box(GL, (0.2, 1.03, -0.1), (0.22, 0.3, 0.22), top=False)
# moths circling the lamp (part0)
for (x, y, z) in ((0.5, 1.12, -0.1), (-0.1, 1.02, 0.1), (0.2, 1.22, 0.3), (0.1, 0.92, -0.5)):
    MOTHS.box((x, y, z), (0.07, 0.02, 0.04), 'paper', tint=(1.0, 0.95, 0.85))
    MOTHS.box((x, y + 0.02, z), (0.02, 0.03, 0.03), 'paper', tint=(0.8, 0.72, 0.6))
# porch-step crate (front face z 0.35 for the stencil) with a firefly jar
crate(B, -0.3, 0.0, 0.2, 0.3, 0.2, 0.3, mat='wood')
B.lathe((-0.3, 0.2, 0.2), [(0.05, 0), (0.05, 0.08)], 'paper', sides=8, phase=22.5, tint=(0.9, 1.0, 1.0))
G.box((-0.3, 0.26, 0.2), (0.04, 0.04, 0.04), 'rs_green_lamp', tint=(1.2, 1.3, 0.6))
B.box((-0.3, 0.295, 0.2), (0.07, 0.02, 0.07), 'brass')
tufts(B, [(-0.42, 0.42), (0.42, 0.4), (0.4, -0.42)], s=0.8)

finish(M, ID, 15)
