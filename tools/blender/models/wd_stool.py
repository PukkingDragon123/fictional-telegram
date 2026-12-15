"""Log stool (woodwork `wd_stool`, woodworkModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
An octagon log round (r 0.29, top y 0.5) with roots, bark and a knot, a fat knitted cushion on top
(red ribs, cream edge, a button and two tassels; seat y 0.6) and a red toadstool at its foot.
One model for all three variants (variant 0's red cushion)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'wd_stool', 15
M = pt.Model(ID, seed=101)
B = M.obj('body')
rnd = M.rng
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ the log round, roots, a knot
B.lathe((0, 0, 0), [(0.3 * K, 0.0), (0.29 * K, 0.48), (0.27 * K, 0.5)], 'logs', uv='cylY90', close_top=True, top_mat='wood_honey',
        wonk=0.004, tint=(1, 1, 1), **OCT)
for a in (20, 110, 200, 290):
    t = math.radians(a)
    B.beam((math.cos(t) * 0.24, 0.1, math.sin(t) * 0.24), (math.cos(t) * 0.42, 0.0, math.sin(t) * 0.42), 0.08, 0.06, mat='logs', bev=0.015,
           ends='logend_sq_b', tint=B.tint(0.05))
B.blk((0.2, 0.3, 0.2), (0.06, 0.06, 0.04), 'wood_deep', bev=0.015, rot=(0, -45, 0), tint=(0.7, 0.55, 0.45))
# ------------------------------------------------------------------ knitted cushion (top 0.6), a cream edge, a button, tassels
B.lathe((0, 0, 0), [(0.28 * K, 0.5), (0.3 * K, 0.525), (0.295 * K, 0.565), (0.24 * K, 0.605), (0.0, 0.612)], 'fabric_red', wonk=0.003,
        tint=(1, 1, 1), **OCT)
B.lathe((0, 0, 0), [(0.302 * K, 0.515), (0.306 * K, 0.55)], 'enamel', tint=(0.98, 0.95, 0.88), **OCT)
for x in (-0.15, -0.075, 0.075, 0.15):  # knit ribs, parallel like the voxel's stitched rows
    L = 2 * math.sqrt(max(0.0, 0.22 ** 2 - x * x))
    B.box((x, 0.607, 0), (0.022, 0.008, L), 'fabric_red', tint=(0.78, 0.78, 0.78))
B.blk((0, 0.615, 0), (0.06, 0.03, 0.06), 'enamel', bev=0.012, rot=(0, 45, 0), tint=(1, 1, 1))
for x in (-0.29, 0.26):
    B.box((x, 0.47, 0.21), (0.03, 0.08, 0.03), 'enamel', tint=(1, 0.96, 0.9))
# ------------------------------------------------------------------ a toadstool at the foot
B.blk((0.32, 0.05, 0.22), (0.04, 0.1, 0.04), 'enamel', bev=0.01, tint=(1, 0.95, 0.85))
B.blk((0.32, 0.11, 0.22), (0.12, 0.05, 0.12), 'fabric_red', bev=0.02, rot=(0, 30, 0), tint=(1, 1, 1))
for (dx, dz) in ((-0.03, 0.02), (0.03, -0.02), (0.0, 0.04)):
    B.box((0.32 + dx, 0.137, 0.22 + dz), (0.018, 0.006, 0.018), 'enamel', tint=(1, 1, 1))
for (x, z, c) in ((-0.38, 0.32, 'deco_tuft_a'), (0.38, -0.32, 'deco_tuft_b'), (-0.36, -0.36, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
