"""Bear bench (woodwork `wd_bench`, woodworkModels.js, 2 x 1), painted blocky (tools/blender/STYLE.md).
A split-log bench: stout log legs, a bark-sided slab with a planed honey top (y 0.5, seats x -0.45 /
0.45), branch posts and spindles holding a half-log top rail (y 1.0..1.2) with a carved bear paw and
two hearts on its front, curled branch armrests, a folded plaid blanket and an acorn cup."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'wd_bench', 20
M = pt.Model(ID, seed=103)
B = M.obj('body')
rnd = M.rng
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)
HON = (0.98, 0.9, 0.8)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def pix(rows, x0, y0, z, s, mat, tint):
    """carved pixel pattern on a +z face: rows top-down, `s` units per pixel"""
    for r, row in enumerate(rows):
        for k, ch in enumerate(row):
            if ch == '#':
                B.box((x0 + (k + 0.5) * s, y0 - (r + 0.5) * s, z), (s, s, 0.008), mat, tint=tint)


# ------------------------------------------------------------------ log legs, the seat slab (top 0.5)
for x in (-0.75, -0.05, 0.65):
    for z in (-0.15, 0.15):
        B.lathe((x, 0, z), [(0.07 * K, 0.0), (0.065 * K, 0.32)], 'logs', uv='cylY90', tint=B.tint(0.05), **OCT)
B.beam((-0.92, 0.355, 0.0), (0.92, 0.355, 0.0), 0.42, 0.09, 'logs', bev=0.03, ends='logend_sq_a', tint=B.tint(0.04))
B.blk((0, 0.45, 0.0), (1.8, 0.1, 0.4), 'wood_honey', bev=0.025, sag=0.008, segs=3, tint=B.tint(0.05, HON))
# ------------------------------------------------------------------ backrest: branch posts, a rail, spindles, the half-log top rail
for x in (-0.85, 0.85):
    B.blk((x, 0.8, -0.25), (0.09, 0.8, 0.09), 'logs', bev=0.02, axis='y', uv_rot90=True, tint=B.tint(0.05))
B.beam((-0.82, 0.75, -0.25), (0.82, 0.75, -0.25), 0.06, 0.06, 'logs', bev=0.015, tint=B.tint(0.05))
for x in (-0.55, -0.25, 0.25, 0.55):
    B.blk((x, 0.9, -0.25), (0.05, 0.22, 0.05), 'logs', bev=0.012, axis='y', uv_rot90=True, tint=B.tint(0.06))
B.beam((-0.92, 1.1, -0.29), (0.92, 1.1, -0.29), 0.14, 0.2, 'wood_honey', bev=0.03, ends='logend_sq_b', tint=B.tint(0.04, HON))
B.beam((-0.9, 1.1, -0.38), (0.9, 1.1, -0.38), 0.06, 0.18, 'logs', bev=0.02, tint=B.tint(0.04))  # bark back
pix(['.#.#.', '#...#', '.###.', '#####', '.###.'], -0.125, 1.18, -0.218, 0.05, 'wood_deep', (0.85, 0.65, 0.5))
for x0 in (-0.73, 0.58):
    pix(['#.#', '###', '.#.'], x0, 1.15, -0.218, 0.05, 'fabric_red', (0.95, 0.85, 0.8))
# ------------------------------------------------------------------ curled branch armrests
for s in (-1, 1):
    x = s * 0.97
    B.blk((x, 0.57, -0.15), (0.07, 0.14, 0.07), 'logs', bev=0.015, axis='y', tint=B.tint(0.05))
    B.beam((x, 0.66, -0.17), (x, 0.66, 0.12), 0.07, 0.06, 'logs', bev=0.015, tint=B.tint(0.05))
    B.blk((x, 0.61, 0.14), (0.065, 0.08, 0.06), 'logs', bev=0.02, rot=(30, 0, 0), tint=B.tint(0.05))
# ------------------------------------------------------------------ a folded plaid blanket, an acorn cup
B.blk((0.62, 0.53, -0.08), (0.34, 0.06, 0.26), 'plaid', bev=0.02, tint=(1, 1, 1))
B.blk((0.62, 0.575, -0.08), (0.3, 0.04, 0.22), 'plaid', bev=0.016, rot=(0, 6, 0), tint=(0.92, 0.92, 0.92))
B.lathe((-0.72, 0.5, 0.05), [(0.04 * K, 0.0), (0.05 * K, 0.06), (0.05 * K, 0.08)], 'wood', close_top=True, top_mat='wood_deep',
        tint=(0.8, 0.6, 0.4), sides=8, phase=22.5)
B.lathe((-0.72, 0.58, 0.05), [(0.055 * K, 0.0), (0.04 * K, 0.03), (0.0, 0.035)], 'wood_deep', tint=(0.7, 0.55, 0.45), sides=8, phase=22.5)
for (x, z, c) in ((-0.95, 0.35, 'deco_tuft_a'), (0.95, 0.34, 'deco_tuft_b'), (0.3, 0.38, 'deco_tuft_b'), (-0.4, -0.42, 'deco_tuft_a')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
