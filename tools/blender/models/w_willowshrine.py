"""The willow shrine (map landmark 2 x 2 under the Great Willow, landmarkModels.js willowshrine()): a mossy
flagstone plaza, a stepped stone platform, a little stone shrine house with a niche and a carved bear, a
stone-slab roof under mossy thatch with flowers on top, offerings (berries, a fish on a leaf, a honey
pot, coins, wildflowers), six candles whose flames flicker (part0..part5), two stone lanterns, a rope
with paper streamers on two posts, ferns.

Voxel landmark space (cell centre = v * 0.1): platform x -0.7..0.6, z -0.8..0.3; the shrine house
x -0.4..0.3, z -0.7..-0.3, up to 1.2; roof to 1.6. Hooked in world.js.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

pt.MATS.setdefault('wax', ('trim', 'lit', 0xf6efe0))
pt.MATS.setdefault('moss_stone', ('rock', 'lit', 0x9aa878))

ID = 'w_willowshrine'
BUDGET_KB = 35

M = pt.Model(ID, seed=19)
B = M.obj('body')
G = M.obj('glow', cast=False)
rnd = M.rng
# the six candles: (x, base y, z, height) in cells -> the flame holders at the top
CAND = [(-5, 3, -1, 3), (-4, 3, 1, 2), (4, 3, -1, 2), (3, 3, 1, 1), (-1, 3, 0, 1), (5, 3, 1, 1)]
FL = [M.obj('part%d' % i, pivot=(x * 0.1, (y + h) * 0.1, z * 0.1), cast=False) for i, (x, y, z, h) in enumerate(CAND)]

# ------------------------------------------------------------------ the flagstone plaza (an octagon of slabs), the stepped platform
for i in range(6):
    for j in range(6):
        x, z = -0.9 + i * 0.3 + 0.15, -0.9 + j * 0.3 + 0.15
        if math.hypot(x, z * 1.05) > 0.95 or (i * 3 + j) % 7 == 0:
            continue
        mat = 'moss_stone' if math.hypot(x, z) > 0.7 and rnd.random() < 0.5 else 'stone'
        B.blk((x, 0.025, z), (0.27, 0.05, 0.27), mat, bev=0.015, drop=('ny',), tint=B.tint(0.08), rot=(0, rnd.uniform(-6, 6), 0))
B.blk((-0.05, 0.15, -0.25), (1.4, 0.1, 1.2), 'stone', bev=0.025, drop=('ny',), tint=B.tint(0.05))
B.blk((-0.05, 0.25, -0.35), (1.2, 0.1, 1.0), 'stone', bev=0.025, drop=('ny',), tint=B.tint(0.05))
B.blk((-0.05, 0.12, 0.42), (0.6, 0.06, 0.14), 'stone_warm', bev=0.02, drop=('ny',))

# ------------------------------------------------------------------ the shrine house, the niche, the carved bear
for k, (y0, y1) in enumerate(((0.3, 0.55), (0.55, 0.8), (0.8, 1.15))):
    for (x0, x1) in ((-0.45, -0.22), (0.12, 0.35)):
        B.blk(((x0 + x1) / 2, (y0 + y1) / 2, -0.5), (x1 - x0, y1 - y0 - 0.008, 0.46), 'stone', bev=0.025, tint=B.tint(0.07),
              lean=(rnd.uniform(-0.008, 0.008), 0))
B.blk((-0.05, 1.05, -0.5), (0.36, 0.2, 0.46), 'stone', bev=0.025, tint=B.tint(0.06))
B.blk((-0.05, 0.6, -0.62), (0.36, 0.6, 0.22), 'stone_dark', bev=0.02, drop=('ny',))
B.blk((-0.05, 0.33, -0.4), (0.36, 0.06, 0.22), 'stone_warm', bev=0.015)
B.blk((-0.05, 0.46, -0.46), (0.16, 0.18, 0.1), 'stone_warm', bev=0.02, tint=(1.05, 1.0, 0.95))  # the bear's body
B.blk((-0.05, 0.64, -0.46), (0.14, 0.14, 0.1), 'stone_warm', bev=0.02, tint=(1.1, 1.05, 1.0))  # head
for x in (-0.11, 0.01):
    B.box((x, 0.73, -0.46), (0.05, 0.05, 0.05), 'stone_warm')  # ears
B.box((-0.05, 0.62, -0.405), (0.05, 0.04, 0.02), 'stone_dark')  # snout

# ------------------------------------------------------------------ the roof: a stone slab, terraces of moss, flowers on top
B.blk((-0.05, 1.22, -0.5), (1.15, 0.08, 0.86), 'stone_dark', bev=0.02, tint=B.tint(0.04))
B.blk((-0.05, 1.31, -0.5), (0.98, 0.1, 0.7), 'moss', bev=0.03, tint=B.tint(0.06))
B.blk((-0.05, 1.41, -0.5), (0.62, 0.1, 0.46), 'moss', bev=0.03, tint=B.tint(0.06))
B.blk((-0.05, 1.5, -0.5), (0.26, 0.08, 0.22), 'moss', bev=0.03, tint=B.tint(0.06))
wk.tufts(B, [(-0.1, -0.5, 1.54), (0.25, -0.35, 1.36)], cards=('flowers_a', 'flowers_b'), s=0.5)
for x in (-0.6, -0.3, 0.1, 0.4, 0.5):
    L = rnd.uniform(0.08, 0.25)
    B.box((x, 1.18 - L / 2, -0.08), (0.05, L, 0.02), 'leaf', tint=B.tint(0.08))

# ------------------------------------------------------------------ the offerings on the step
B.blk((-0.55, 0.33, 0.05), (0.18, 0.06, 0.16), 'clay', bev=0.02, tint=(0.95, 0.85, 0.7))
for (x, z, c) in ((-0.6, 0.0, 'paint_blue'), (-0.5, 0.08, 'fabric_red'), (-0.5, 0.0, 'velvet')):
    B.box((x, 0.38, z), (0.05, 0.05, 0.05), c)
B.blk((0.3, 0.31, 0.05), (0.28, 0.02, 0.16), 'leaf', bev=0.0)
B.blk((0.3, 0.35, 0.03), (0.22, 0.06, 0.06), 'fish', bev=0.02)
B.box((0.43, 0.35, 0.03), (0.05, 0.07, 0.02), 'fish', rot=(0, 0, 30))
B.blk((-0.15, 0.38, 0.1), (0.12, 0.16, 0.08), 'beer', bev=0.02, tint=(1.0, 0.85, 0.6))  # the honey pot
B.box((-0.15, 0.48, 0.1), (0.13, 0.03, 0.09), 'wood')
for (x, z) in ((0.0, 0.0), (0.1, 0.1), (-0.3, -0.1)):
    B.box((x, 0.31, z), (0.05, 0.015, 0.05), 'brass')
for (x, z, c) in ((-0.4, 0.3, 'fabric_white'), (0.3, 0.3, 'fabric_pink'), (-0.7, 0.2, 'fabric_blue'), (0.6, 0.2, 'duck')):
    B.box((x, 0.24, z), (0.03, 0.08, 0.03), 'leaf')
    B.box((x, 0.3, z), (0.06, 0.05, 0.06), c)

# ------------------------------------------------------------------ the candles (wax on the body, the flames on part0..5: flicker)
for i, (x, y, z, h) in enumerate(CAND):
    B.blk((x * 0.1, (y * 0.1 + (y + h) * 0.1) / 2, z * 0.1), (0.07, h * 0.1, 0.07), 'wax', bev=0.012, axis='y', tint=B.tint(0.04))
    F = FL[i]
    F.box((x * 0.1, (y + h) * 0.1 + 0.04, z * 0.1), (0.045, 0.08, 0.045), 'fire')
    F.box((x * 0.1, (y + h) * 0.1 + 0.09, z * 0.1), (0.025, 0.04, 0.025), 'glow_white')

# ------------------------------------------------------------------ two stone lanterns
for x in (-0.85, 0.75):
    B.blk((x, 0.1, -0.15), (0.2, 0.1, 0.2), 'stone', bev=0.02, drop=('ny',))
    B.blk((x, 0.3, -0.2), (0.09, 0.3, 0.09), 'stone', bev=0.015, axis='y')
    B.blk((x, 0.5, -0.2), (0.28, 0.06, 0.28), 'stone_dark', bev=0.015)
    G.box((x, 0.64, -0.2), (0.14, 0.18, 0.14), 'lamp', drop=('py', 'ny'))
    for (dx, dz) in ((-0.1, -0.1), (0.1, -0.1), (-0.1, 0.1), (0.1, 0.1)):
        B.box((x + dx, 0.64, -0.2 + dz), (0.06, 0.2, 0.06), 'stone')
    B.steps((x, 0.8, -0.2), (0.32, 0.14, 0.32), 2, 'moss_stone', inset=0.06)

# ------------------------------------------------------------------ the rope with paper streamers on two posts
for x in (-0.7, 0.6):
    B.blk((x, 0.48, 0.6), (0.08, 0.96, 0.08), 'wood_deep', bev=0.012, axis='y', drop=('ny',))
    B.box((x, 0.98, 0.6), (0.1, 0.04, 0.1), 'wood_honey')
prev = None
for k in range(9):
    t = k / 8
    p = (-0.7 + 1.3 * t, 0.9 - math.sin(t * math.pi) * 0.18, 0.6)
    if prev:
        B.beam(prev, p, 0.025, mat='straw', bev=0.0)
    if 0 < k < 8:
        B.box((p[0], p[1] - 0.08, p[2]), (0.06, 0.13, 0.01), 'paper', rot=(0, 0, (k % 3 - 1) * 8))
    prev = p
wk.tufts(B, [(-0.9, 0.5), (0.85, 0.55), (-0.8, -0.75), (0.75, -0.75), (0.0, -0.95)], cards=('fern_a', 'fern_a', 'flowers_b'), s=0.85)

M.bake_opts = dict(ao_dist=0.3, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.25, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
