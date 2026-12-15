"""Honey Trap (1x1, defenseModels.honeytrap): a sticky honey puddle (three sizes for charges 3/2/1,
nodes 'puddle0'..'puddle2'; the dry stain 'dry'), a tipped-over clay honey pot spilling out of its
mouth, a dipper. The puddles ride the voxel puddle meshes once the lead names them (report);
until then the three puddles lie stacked (a big puddle with a glossy middle) and the stain is left
out.
    <bvenv python> tools/blender/models/honeytrap.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'honeytrap'
M, B, G, rnd = model(ID, seed=291)
for i, (r, y) in enumerate(((0.46, 0.012), (0.36, 0.016), (0.24, 0.02))):
    P = M.obj('puddle%d' % i, pivot=(0, 0, 0), cast=False)
    k = 1 / math.cos(math.pi / 8)
    pts = []
    for j in range(8):
        a = math.radians(22.5 + 45 * j)
        rr = r * k * (1 + 0.06 * math.sin(j * 2.3 + i))
        pts.append((math.cos(a) * rr, y, 0.06 + math.sin(a) * rr * 0.85))
    P.poly(pts[::-1], 'rs_honey', tint=(1.0, 0.78, 0.38) if i == 0 else (1.08, 0.88, 0.42) if i == 1 else (1.18, 1.0, 0.55), thick=0.01,
           normal=(0, 1, 0))
    if i == 2:
        P.box((-0.05, y + 0.006, 0.02), (0.08, 0.004, 0.04), 'rs_bulb', drop=('ny',))
# the tipped clay pot (mouth toward the puddle), honey dripping out, a dipper
oct_prism(B, (0.05, 0.2, -0.52), (0.05, 0.2, -0.38), 0.17, 'clay', tint=(0.95, 0.75, 0.6))
oct_prism(B, (0.05, 0.2, -0.38), (0.05, 0.2, -0.26), 0.2, 'clay', tint=(1.0, 0.8, 0.62))
oct_prism(B, (0.05, 0.2, -0.26), (0.05, 0.2, -0.2), 0.14, 'clay', tint=(1.1, 0.9, 0.7))
oct_prism(B, (0.05, 0.2, -0.2), (0.05, 0.2, -0.17), 0.12, 'rs_honey', tint=(1.05, 0.82, 0.4))
B.box((0.05, 0.08, -0.12), (0.1, 0.12, 0.06), 'rs_honey', tint=(1.05, 0.82, 0.4))
B.beam((0.33, 0.05, -0.4), (0.4, 0.45, -0.12), 0.04, 0.04, 'wood_dark', bev=0.008)
B.box((0.33, 0.04, -0.4), (0.07, 0.07, 0.07), 'rs_honey', tint=(1.0, 0.78, 0.38))
tufts(B, [(-0.42, -0.4), (0.42, 0.42), (-0.45, 0.3)], s=0.75)

finish(M, ID, 15)
