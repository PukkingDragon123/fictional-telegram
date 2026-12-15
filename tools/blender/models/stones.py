"""Stepping stones (decor `stones`, decorModels.js stones, 1 x 1, placed in water), painted blocky
(tools/blender/STYLE.md). Built for a pond 0.9 deep (depth 9, the placement ghost's depth): origin on
the pond floor, water surface at y 0.9. Four chunky flat-topped stones (mossy tops 0.1 above the water,
the last one just under it), their columns running down to y -0.4 so a lift for a deeper pond still
reaches the floor; a frog sunbathing on the middle stone; a strand of pond weed."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'stones', 15
pt.MATS.setdefault('deco_frog', ('trim', 'lit', 0x5ab040))
M = pt.Model(ID, seed=86)
B = M.obj('body')
rnd = M.rng
SURF, BOT = 0.9, -0.4


def stone(cx, cz, r, top, rot):
    h = top - BOT
    B.blk((cx, BOT + (h - 0.08) / 2, cz), (r * 2.1, h - 0.08, r * 1.9), 'stone_dark', bev=0.04, rot=(0, rot, 0), wonk=0.01,
          drop=('ny',), tint=B.tint(0.06, (0.9, 0.95, 0.95)))
    B.blk((cx, top - 0.05, cz), (r * 2.0, 0.1, r * 1.8), 'stone', bev=0.035, rot=(0, rot + 12, 0), wonk=0.008, tint=B.tint(0.06))
    B.blk((cx + r * 0.15, top + 0.004, cz - r * 0.1), (r * 1.3, 0.016, r * 1.1), 'moss', bev=0.008, rot=(0, rot + 30, 0), wonk=0.006,
          tint=B.tint(0.08))


# ------------------------------------------------------------------ the stones (centres from the voxel spots)
stone(-0.3, -0.3, 0.2, SURF + 0.1, 10)
stone(0.1, -0.1, 0.19, SURF + 0.1, -25)
stone(-0.1, 0.3, 0.17, SURF + 0.1, 40)
stone(0.3, 0.3, 0.13, SURF - 0.1, 5)
# ------------------------------------------------------------------ the frog on the middle stone (facing +z)
FX, FY, FZ = 0.1, SURF + 0.12, -0.1
B.blk((FX, FY + 0.035, FZ), (0.16, 0.07, 0.15), 'deco_frog', bev=0.025, tint=(1, 1, 1))
B.blk((FX, FY + 0.03, FZ + 0.06), (0.1, 0.04, 0.04), 'deco_frog', bev=0.012, tint=(1.25, 1.2, 0.8))  # pale throat
for s in (-1, 1):
    B.blk((FX + s * 0.05, FY + 0.085, FZ + 0.04), (0.05, 0.045, 0.05), 'deco_frog', bev=0.015, tint=(1.05, 1.05, 1.0))  # eye bumps
    B.box((FX + s * 0.05, FY + 0.09, FZ + 0.066), (0.025, 0.025, 0.006), 'soot', tint=(1, 1, 1))
    B.box((FX + s * 0.055, FY + 0.097, FZ + 0.07), (0.008, 0.008, 0.004), 'enamel', tint=(1, 1, 1))
    B.blk((FX + s * 0.1, FY + 0.012, FZ + 0.02), (0.06, 0.025, 0.1), 'deco_frog', bev=0.01, rot=(0, s * 20, 0), tint=(0.75, 0.8, 0.7))  # legs
B.box((FX, FY + 0.045, FZ + 0.077), (0.06, 0.006, 0.004), 'soot', tint=(0.8, 0.8, 0.8))  # smile
# ------------------------------------------------------------------ pond weed + a lily pad by the low stone
for (x, z) in ((0.32, -0.4), (-0.42, 0.1)):
    for k in range(4):
        B.blk((x + (0.02 if k % 2 else -0.02), SURF - 0.85 + k * 0.17, z), (0.03, 0.18, 0.03), 'leaf_dark', bev=0.008, axis='y',
              rot=(0, 0, 12 if k % 2 else -12), tint=B.tint(0.08))
B.poly([(0.33 + math.cos(math.radians(a)) * 0.09, SURF + 0.006, 0.05 - math.sin(math.radians(a)) * 0.08) for a in range(20, 360, 40)],
       'leaf', thick=0.008, normal=(0, 1, 0), tint=(1.05, 1.1, 0.95))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
