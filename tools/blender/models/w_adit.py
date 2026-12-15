"""The old boarded-up adit (miningModels.js makeOldAdit, the quarry, before the Bear Mine is dug): a
low cliff of chunky stacked rock with a dark hole, two crooked grey posts, old planks nailed across at
odd angles (one hanging by a nail), the KEEP OUT board, rusty rails poking out of the rubble, a pile
of fallen stones, ferns.

Voxel space (VC 0.1, pivot 0): rock x -1.0..1.1 up to ~1.4, front at z 0; hole x -0.4..0.5, 0.7 high
+ arch to 1.0; posts at x -0.45 / 0.45; planks at y 0.3 / 0.7; sign y 0.7..1.05 (z 0.2).
Hooked in miningModels.js makeOldAdit.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'w_adit'
BUDGET_KB = 25
pt.MATS.setdefault('rust', ('metal', 'lit', 0xb86a3a))

M = pt.Model(ID, seed=31)
B = M.obj('body')
rnd = M.rng
HX0, HX1, HTOP = -0.4, 0.5, 0.98

B.blk((0.0, 0.012, 0.3), (1.8, 0.025, 0.62), 'soil', bev=0.0, drop=('ny',), tint=(0.9, 0.88, 0.85))
wk.rock_face(B, -1.05, 1.15, 0.02, 1.15, hole=(HX0, HX1, HTOP), rows=4, depth=0.7, size=(0.22, 0.42), turn=14)
for (x, w, hh, z) in ((-0.3, 0.55, 0.34, -0.22), (0.3, 0.5, 0.3, -0.3), (0.0, 0.5, 0.26, -0.55)):  # rock over the hole
    B.blk((x, 1.0 + hh / 2, z), (w, hh, 0.5), 'stone' if x < 0.2 else 'stone_dark', bev=0.035,
          rot=(rnd.uniform(-3, 3), rnd.uniform(-8, 8), rnd.uniform(-4, 4)), tint=B.tint(0.08))
B.blk((0.05, HTOP / 2, -0.5), (1.0, HTOP, 0.04), 'ink', bev=0.0)
for x in (HX0 - 0.03, HX1 + 0.03):
    B.blk((x, HTOP / 2, -0.25), (0.06, HTOP, 0.5), 'stone_dark', bev=0.0, tint=(0.55, 0.55, 0.6))
B.blk((0.05, HTOP + 0.03, -0.25), (HX1 - HX0 + 0.1, 0.06, 0.5), 'stone_dark', bev=0.0, tint=(0.5, 0.5, 0.55))

# ------------------------------------------------------------------ crooked posts, planks nailed across, the sign
for (x, lean) in ((-0.47, 0.035), (0.52, -0.025)):
    B.beam((x, 0.0, 0.05), (x + lean, 1.02, 0.05), 0.1, h=0.1, mat='logs', bev=0.015, ends='logend_sq_a', tint=(0.62, 0.6, 0.58))
for (y, ang, dz) in ((0.3, 4, 0.11), (0.52, -7, 0.12), (0.12, -2, 0.1)):
    dy = math.sin(math.radians(ang)) * 0.58
    B.beam((-0.53, y - dy, dz), (0.63, y + dy, dz), 0.11, h=0.035, mat='logs', bev=0.01, up=(0, 0, 1), tint=B.tint(0.06, (0.72, 0.66, 0.6)))
    for x in (-0.47, 0.55):
        B.box((x, y + x * ang * 0.0175, dz + 0.02), (0.025, 0.025, 0.01), 'iron')
B.beam((0.08, 0.84, 0.12), (0.52, 0.6, 0.12), 0.1, h=0.03, mat='logs', bev=0.01, up=(0, 0, 1), tint=(0.62, 0.56, 0.5))  # hanging by a nail
B.box((0.1, 0.83, 0.14), (0.025, 0.025, 0.01), 'iron')
w, h = wk.sign(B, (-0.12, 0.88, 0.17), 'world_keepout', width=0.62, lean=0.0)
B.blk((-0.12, 0.88, 0.15), (w + 0.04, h + 0.04, 0.03), 'wood_deep', bev=0.01, rot=(0, 0, 3))

# ------------------------------------------------------------------ rusty rails in the rubble, fallen stones, ferns
for x in (-0.1, 0.15):
    B.box((x, 0.05, 0.35), (0.035, 0.035, 0.5), 'rust', rot=(rnd.uniform(-4, 4), rnd.uniform(-3, 3), 0))
for z in (0.22, 0.45):
    B.blk((0.02, 0.02, z), (0.42, 0.04, 0.07), 'wood_deep', bev=0.008, rot=(0, rnd.uniform(-10, 10), 0))
for i in range(9):
    x, z = rnd.uniform(-0.55, 0.65), rnd.uniform(0.05, 0.5)
    s = rnd.uniform(0.06, 0.13)
    B.blk((x, s * 0.35, z), (s, s * 0.7, s * 0.9), 'stone' if i % 3 else 'stone_dark', bev=0.015,
          rot=(rnd.uniform(-10, 10), rnd.uniform(0, 90), 0), tint=B.tint(0.1))
wk.tufts(B, [(-0.85, 0.3), (0.95, 0.3), (-0.6, 0.55), (0.7, 0.55)], cards=('fern_a', 'flowers_b', 'fern_a'), s=0.8)

M.bake_opts = dict(ao_dist=0.35, ao_rays=24, ao_strength=0.55, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
