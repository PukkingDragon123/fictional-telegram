"""Resort campfire pit (rs_campfire, 2 x 2), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel pit (src/entities/extra/resortModels.js rs_campfire): an ash bed and a ring
of chunky stones round the centre, two crossed square logs, four square-log seats (z -0.75 / 0.65,
x -0.75 / 0.65: the bears sit on them at y 0.12 facing the fire), a marshmallow bag (front right),
a kettle on a stone (front left), toasting sticks leaning at the back right.
Node 'flames' rides the flicker part inside the facility's fire part ([v34 resort] name): blocky glow
flames + the painted fire card; the two floating embers stay voxel (keep).
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_campfire'
M, B, G, rnd = model(ID, seed=39)
FLAMES = M.obj('flames', pivot=(0, 0.15, 0), cast=False)  # rides the voxel flicker part inside 'fire' ([v34 resort] name)
oct8 = dict(sides=8, phase=22.5)

# ------------------------------------------------------------------ ash bed + a ring of hand-placed stones
B.lathe((0, 0, 0), [(0.3, 0.0), (0.3, 0.025), (0.0, 0.03)], 'rs_ash', wonk=0.006, tint=(1, 1, 1), **oct8)
for k in range(9):
    a = 2 * math.pi * k / 9 + rnd.uniform(-0.12, 0.12)
    r = 0.34 + rnd.uniform(-0.02, 0.02)
    B.blk((math.cos(a) * r, 0.06, math.sin(a) * r), (0.16 + rnd.uniform(-0.03, 0.03), 0.12 + rnd.uniform(-0.02, 0.03), 0.12),
          'stone', bev=0.035, rot=(rnd.uniform(-6, 6), -math.degrees(a) + 90, rnd.uniform(-6, 6)), drop=('ny',), tint=B.tint(0.08))
# crossed square logs in the fire, charred ends
B.beam((-0.27, 0.07, 0.03), (0.27, 0.09, 0.0), 0.09, 0.09, 'logs', bev=0.02, ends='logend_sq_a', tint=(0.62, 0.52, 0.48))
B.beam((0.02, 0.14, -0.26), (-0.02, 0.12, 0.28), 0.09, 0.09, 'logs', bev=0.02, ends='logend_sq_b', tint=(0.55, 0.46, 0.42))
for (x, z) in ((-0.1, -0.05), (0.06, 0.06), (-0.04, 0.1), (0.1, -0.1)):
    G.box((x, 0.04, z), (0.05, 0.03, 0.05), 'rs_ember')
# ------------------------------------------------------------------ four square-log seats round the pit
for (p0, p1) in (((-0.42, 0.13, -0.75), (0.42, 0.13, -0.76)), ((-0.42, 0.13, 0.65), (0.42, 0.13, 0.66)),
                 ((-0.75, 0.13, -0.42), (-0.76, 0.13, 0.42)), ((0.65, 0.13, -0.42), (0.66, 0.13, 0.42))):
    B.beam(p0, p1, 0.22, 0.2, 'logs', bev=0.035, ends='logend_sq_a' if rnd.random() < 0.5 else 'logend_sq_b', drop=('bottom',),
           tint=B.tint(0.05))
# ------------------------------------------------------------------ marshmallow bag, kettle on a stone, toasting sticks
B.blk((0.8, 0.14, 0.77), (0.17, 0.26, 0.12), 'fabric_white', bev=0.03, axis='y', drop=('ny',), rot=(0, 12, 0), tint=(1, 1, 1))
B.box((0.8, 0.29, 0.77), (0.15, 0.04, 0.08), 'rs_blue', rot=(0, 12, 0))
B.blk((0.79, 0.19, 0.84), (0.06, 0.06, 0.03), 'rs_pink', bev=0.01, rot=(0, 12, 0))
B.blk((-0.78, 0.05, 0.8), (0.2, 0.1, 0.2), 'stone', bev=0.03, drop=('ny',), tint=B.tint(0.06))
B.blk((-0.78, 0.19, 0.8), (0.16, 0.17, 0.16), 'iron', bev=0.035, tint=(1.1, 1.1, 1.15))
B.box((-0.78, 0.285, 0.8), (0.07, 0.03, 0.07), 'iron', tint=(1.5, 1.5, 1.55))
B.beam((-0.7, 0.22, 0.8), (-0.62, 0.3, 0.8), 0.03, 0.03, 'iron', bev=0.0, tint=(1.2, 1.2, 1.25))
for k in range(3):
    B.beam((0.52 + k * 0.1, 0.08, -0.7), (0.66 + k * 0.1, 0.7, -0.9), 0.025, 0.025, 'wood_honey', bev=0.0, tint=B.tint(0.08))
    B.box((0.66 + k * 0.1, 0.72, -0.91), (0.04, 0.05, 0.04), 'paint_white', tint=(1, 0.96, 0.96))
tufts(B, [(-0.9, -0.9), (0.9, -0.55), (-0.88, 0.2), (0.3, 0.9), (-0.3, -0.92), (0.92, 0.25)])

# ------------------------------------------------------------------ fire: stepped glow flames + the painted fire card
for (x, z, h, w, m) in ((0.0, 0.0, 0.32, 0.14, 'rs_flame'), (-0.06, 0.04, 0.22, 0.1, 'rs_ember'), (0.07, -0.03, 0.2, 0.09, 'rs_ember'),
                        (0.0, 0.0, 0.46, 0.06, 'rs_bulb')):
    FLAMES.box((x, 0.1 + h / 2, z), (w, h, w), m, rot=(0, rnd.uniform(-20, 20), 0), drop=('ny',))
fw_, fh_ = pt.card_size('fire', 96)
for a in (0.4, 0.4 + math.pi / 2):
    FLAMES.card((0.0, 0.1 + fh_ * 1.6 / 2, 0.0), (fw_ * 1.6, fh_ * 1.6), 'fire', normal=(math.sin(a), 0, math.cos(a)),
              mat='cards_lamp', double=True)

finish(M, ID, 20)
