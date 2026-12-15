"""Coal bunker (storage 1 x 1, storageModels.js buildBunker): a poured concrete bin open at the front:
three walls in two lifts with form-tie dots, a black and yellow hazard cap, a low front lip with the
COAL plate, a shovel leaning on the right wall; the coal heap in four sizes (nodes 'heap0'..'heap3'
ride the voxel heap meshes, so the stock shows one at a time: the lead names those meshes).

Model space (VF 0.05): walls x +-0.35..0.45, back z -0.45..-0.35, 0.05..0.55; lip z 0.35..0.45 to 0.2;
heaps at (0, 0.06, -0.05), radius 0.18 / 0.255 / 0.33 / 0.4, height 0.08 / 0.17 / 0.27 / 0.36.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'st_coalbunker'
BUDGET_KB = 18
pt.MATS.setdefault('coal_hi', ('rock', 'lit', 0x9a9ab4))
pt.MATS.setdefault('coal_pile', ('rock', 'lit', 0x5c5a70))

M = pt.Model(ID, seed=417)
B = M.obj('body')
HP = (0, 0.06, -0.05)
H = [M.obj('heap%d' % k, pivot=HP) for k in range(4)]
rnd = M.rng

wk.conc(B, -0.47, 0.47, -0.47, 0.47, tiles=(1, 1))


def wall(c, size, tz):
    """a cast wall in two lifts with a seam and form-tie dots on its inside / outside faces"""
    x, y0, z = c
    w, h, d = size
    B.blk((x, y0 + h / 2, z), (w, h, d), 'concrete', bev=0.008, tint=B.tint(0.04))
    B.box((x, y0 + h * 0.5, z), (w + 0.006, 0.008, d + 0.006), 'concrete_dark')
    return x, z


wall((-0.4, 0.05, -0.05), (0.1, 0.45, 0.8), 0)
wall((0.4, 0.05, -0.05), (0.1, 0.45, 0.8), 0)
wall((0, 0.05, -0.4), (0.7, 0.45, 0.1), 0)
for x in (-0.4, 0.4):
    B.blk((x, 0.13, 0.4), (0.1, 0.16, 0.1), 'concrete', bev=0.008, tint=B.tint(0.04))
B.blk((0, 0.12, 0.4), (0.7, 0.14, 0.1), 'concrete', bev=0.008, tint=B.tint(0.04))
for (x, z) in ((-0.455, -0.3), (-0.455, 0.1), (0.455, -0.3), (0.455, 0.1)):
    for y in (0.17, 0.39):
        B.box((x, y, z), (0.008, 0.02, 0.02), 'concrete_dark')
for x in (-0.2, 0.2):
    for y in (0.17, 0.39):
        B.box((x, y, -0.455), (0.02, 0.02, 0.008), 'concrete_dark')
# the hazard cap: chunky yellow / black blocks along the wall tops
for (x0, x1, z) in ((-0.45, 0.45, -0.4),):
    for i in range(6):
        B.box((x0 + 0.075 + i * 0.15, 0.525, z), (0.15, 0.05, 0.105), 'hazard_y' if i % 2 == 0 else 'ink')
for x in (-0.4, 0.4):
    for i in range(5):
        z = -0.275 + i * 0.15
        B.box((x, 0.525, z), (0.105, 0.05, 0.15), 'ink' if i % 2 == 0 else 'hazard_y')
for i in range(5):
    B.box((-0.28 + i * 0.14, 0.2, 0.4), (0.14, 0.03, 0.105), 'hazard_y' if i % 2 == 0 else 'ink')
wk.sign(B, (0, 0.12, 0.452), 'world_coal', height=0.1)
# spilled lumps in front, the shovel on the right wall
for (x, z, s) in ((-0.12, 0.5, 0.05), (0.15, 0.53, 0.04), (0.02, 0.56, 0.035)):
    B.blk((x, 0.05 + s * 0.4, z), (s, s * 0.8, s), 'coal', bev=0.008, rot=(0, rnd.uniform(0, 90), 0))
B.beam((0.48, 0.13, -0.17), (0.48, 0.74, 0.12), 0.03, h=0.03, mat='stick')
B.box((0.48, 0.115, -0.2), (0.012, 0.15, 0.13), 'steel_light', rot=(-25, 0, 0))
B.box((0.48, 0.77, 0.135), (0.02, 0.03, 0.08), 'stick')
wk.tufts(B, [(-0.5, 0.35), (0.5, -0.42)], s=0.6, seed=11)

# ------------------------------------------------------------------ the four heaps
DIMS = ((0.18, 0.09), (0.255, 0.18), (0.33, 0.27), (0.4, 0.36))
for k, (r, h) in enumerate(DIMS):
    G = H[k]
    n = 2 + k // 2
    for i in range(n):
        f = 1 - i / n
        rr = min(r * (0.35 + 0.65 * f), 0.34)
        y0 = HP[1] + h * i / n
        G.blk((HP[0] + rnd.uniform(-0.02, 0.02), y0 + h / n / 2, HP[2] + rnd.uniform(-0.02, 0.02)), (rr * 1.6, h / n + 0.01, rr * 1.5),
              'coal_pile', bev=min(0.03, h / n / 3), rot=(0, rnd.uniform(-30, 30), 0), tint=G.tint(0.06))
    for j in range(2 + k):
        a = rnd.uniform(0, math.tau)
        d = rnd.uniform(0.3, 0.85) * min(r, 0.3)
        s = rnd.uniform(0.035, 0.06)
        top = h * (1 - (d / max(r, 0.01)) ** 2) * 0.9
        G.box((HP[0] + math.cos(a) * d, HP[1] + max(top, s * 0.4), HP[2] + math.sin(a) * d), (s, s * 0.8, s),
              'coal_hi' if j % 2 == 0 else 'coal_pile', rot=(rnd.uniform(-20, 20), rnd.uniform(0, 90), 0))

M.bake_opts = dict(ao_dist=0.25, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.1, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
