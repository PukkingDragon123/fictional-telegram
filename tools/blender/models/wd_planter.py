"""Cedar planter (woodwork `wd_planter`, woodworkModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
A cedar plank box (x -0.4..0.4, y 0..0.4, z -0.3..0.3) with dark corner posts poking up to 0.5 and a
carved heart on the front, overflowing with a mound of pink-and-white blooms (variant 0's palette),
trailing blooms spilling over the front and the sides, and a yellow butterfly bobbing above (anim0,
the voxel's 'bob' part)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'wd_planter', 15
M = pt.Model(ID, seed=108)
B = M.obj('body')
BF = M.obj('anim0', pivot=(0.275, 1.025, 0.175))
rnd = M.rng
BL = [(1.0, 1.0, 1.0), (1.0, 1.0, 1.0), (0.85, 0.75, 1.0)]   # tints on fabric_pink: pink, pink, magenta-ish
CED = (1, 1, 1)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ the cedar box: two plank courses, a cap rail, corner posts
for y in (0.1, 0.27):
    B.blk((0, y, 0.26), (0.72, 0.17, 0.08), 'cedar', bev=0.02, sag=0.004, segs=2, tint=B.tint(0.05), drop=('nz',))
    B.blk((0, y, -0.26), (0.72, 0.17, 0.08), 'cedar', bev=0.02, tint=B.tint(0.05), drop=('pz',))
    for x in (-0.36, 0.36):
        B.blk((x, y, 0), (0.08, 0.17, 0.46), 'cedar', bev=0.02, tint=B.tint(0.05), drop=('px' if x < 0 else 'nx',))
for (x, z) in ((-0.36, -0.26), (0.36, -0.26), (-0.36, 0.26), (0.36, 0.26)):
    B.blk((x, 0.25, z), (0.09, 0.5, 0.09), 'wood_deep', bev=0.018, axis='y', drop=('ny',), lean=(rnd.uniform(-0.008, 0.008), 0))
B.box((0, 0.37, 0), (0.64, 0.02, 0.44), 'soil', drop=('ny',))
for (x, y, w, h) in ((-0.075, 0.27, 0.05, 0.05), (0.025, 0.27, 0.05, 0.05), (-0.025, 0.235, 0.15, 0.04), (-0.025, 0.195, 0.05, 0.04)):
    B.box((x, y, 0.302), (w, h, 0.008), 'wood_deep', tint=(0.8, 0.7, 0.7))  # the carved heart
# ------------------------------------------------------------------ the flower mound: a leafy dome, bloom clusters, cards
K = 1 / math.cos(math.pi / 8)
B.lathe((0, 0, -0.01), [(0.4 * K, 0.36), (0.41 * K, 0.45), (0.32 * K, 0.55), (0.17 * K, 0.61), (0.0, 0.63)], 'moss', sides=8,
        phase=22.5, squash=0.74, wonk=0.012, tint=(0.8, 0.95, 0.75))


def surf(x, z):  # the dome's height at (x, z)
    rho = math.hypot(x / 0.41, (z + 0.01) / 0.303)
    for (r0, y0), (r1, y1) in zip(((0, 0.63), (0.41, 0.61), (0.78, 0.55), (1.0, 0.45)), ((0.41, 0.61), (0.78, 0.55), (1.0, 0.45), (2, 0.3))):
        if rho <= r1:
            return y0 + (y1 - y0) * (rho - r0) / (r1 - r0)
    return 0.3



for k in range(18):
    a = k * 2.4 + rnd.uniform(-0.3, 0.3)
    r = math.sqrt((k + 0.5) / 18) * 0.92
    x, z = math.cos(a) * r * 0.39, math.sin(a) * r * 0.29 - 0.01
    y = surf(x, z) + 0.012
    mat = 'fabric_white' if k % 4 == 0 else 'fabric_pink'
    B.box((x, y, z), (0.075, 0.05, 0.075), mat, rot=(0, rnd.uniform(0, 90), 0), tint=BL[k % 3] if mat == 'fabric_pink' else (1, 1, 1), drop=('ny',))
    if k % 3 == 0:
        B.box((x, y + 0.03, z), (0.025, 0.012, 0.025), 'duck', tint=(1.1, 1.0, 0.8))
fw_, fh_ = pt.card_size('flowers_a', 64)
for (x, z, c, a, sc) in ((-0.17, 0.17, 'flowers_a', 0.15, 0.7), (0.17, 0.15, 'flowers_b', -0.2, 0.7), (0.0, 0.02, 'flowers_a', 0.05, 0.95),
                         (-0.05, -0.17, 'flowers_b', 0.1, 0.85), (-0.25, -0.02, 'flowers_b', 1.45, 0.65), (0.26, -0.04, 'flowers_a', 1.7, 0.65)):
    B.card((x, surf(x, z) - 0.04 + fh_ * sc * 0.5, z), (fw_ * sc, fh_ * sc), c, normal=(math.sin(a), 0, math.cos(a)), double=True)
B.card((0, 0.515, 0.27), (fw_ * 0.85, fh_ * 0.85), 'flowers_b', normal=(0, 0.55, 0.84), up=(0, 0.84, -0.55))  # spilling down the front
# ------------------------------------------------------------------ trailing blooms over the front and the sides
for x in (-0.28, -0.1, 0.1, 0.27):
    n = rnd.randint(2, 4)
    B.box((x, 0.38 - n * 0.025, 0.312), (0.04, n * 0.05, 0.02), 'leaf', rot=(0, 0, rnd.uniform(-8, 8)), tint=B.tint(0.08))
    B.box((x + 0.01, 0.38 - n * 0.05, 0.318), (0.05, 0.045, 0.03), 'fabric_pink', tint=BL[n % 3])
for sx in (-1, 1):
    for z in (-0.15, 0.12):
        B.box((sx * 0.412, 0.31, z), (0.02, 0.15, 0.04), 'leaf', tint=B.tint(0.08))
        B.box((sx * 0.418, 0.24, z + 0.02), (0.03, 0.045, 0.05), 'fabric_pink' if z < 0 else 'fabric_white')
# ------------------------------------------------------------------ the butterfly (anim0)
for s in (-1, 1):
    BF.quad([(0.275, 1.03, 0.175), (0.275 + s * 0.08, 1.08, 0.13), (0.275 + s * 0.09, 1.04, 0.2), (0.275 + s * 0.06, 0.98, 0.21)][::(1 if s < 0 else -1)],
            'duck', double=True)
BF.box((0.275, 1.025, 0.175), (0.018, 0.018, 0.07), 'soot')
for (x, z, c) in ((-0.45, 0.38, 'deco_tuft_a'), (0.45, -0.38, 'deco_tuft_b'), (0.42, 0.4, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
