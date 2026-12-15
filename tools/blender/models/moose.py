"""Moose statue (decor `moose`, decorModels.js moose, 1 x 1), painted blocky (tools/blender/STYLE.md).
A big carved-wood moose facing +z on a mossy stone plinth (x -0.45..0.35, z -0.55..0.45, top y 0.2; the
'plaque:NAME' decal sits on its front at z 0.454): four stout legs with dark hooves, a barrel body
and shoulder hump, a long head with a droopy muzzle, a dewlap, ears, a stubby tail and wide palmate
antlers in pale wood (x -0.55..0.45, up to y 1.8)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'moose', 15
pt.MATS.setdefault('deco_carve', ('wood', 'lit', 0x9a6438))
pt.MATS.setdefault('deco_carve_d', ('wood', 'lit', 0x6a4426))
pt.MATS.setdefault('deco_antler', ('wood', 'lit', 0xe8c890))
M = pt.Model(ID, seed=85)
B = M.obj('body')
rnd = M.rng
CX = -0.05
W = 'deco_carve'


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def tn(v=0.05):
    return B.tint(v)


# ------------------------------------------------------------------ plinth
B.blk((CX, 0.1, -0.05), (0.8, 0.2, 1.0), 'stone', bev=0.03, wonk=0.004, drop=('ny',), tint=B.tint(0.04, (1.0, 0.98, 0.94)))
for (x, z, sx, sz, r) in ((-0.28, -0.4, 0.22, 0.2, 10), (0.2, 0.3, 0.18, 0.14, -20), (0.18, -0.45, 0.16, 0.12, 35)):
    B.blk((x, 0.205, z), (sx, 0.02, sz), 'moss', bev=0.008, rot=(0, r, 0), wonk=0.004, tint=B.tint(0.06))
B.blk((-0.43, 0.1, 0.2), (0.04, 0.12, 0.16), 'moss', bev=0.008, tint=B.tint(0.06))
# ------------------------------------------------------------------ legs + hooves
for x in (-0.2, 0.1):
    for z in (-0.5, -0.1):
        B.blk((x, 0.56, z), (0.1, 0.62, 0.1), W, bev=0.022, axis='y', uv_rot90=True, tint=tn(), lean=(0, 0.01 if z > -0.3 else -0.01))
        B.blk((x, 0.245, z + 0.01), (0.11, 0.09, 0.12), 'deco_carve_d', bev=0.02, tint=(0.8, 0.75, 0.72))
# ------------------------------------------------------------------ barrel, hump, tail
B.blk((CX, 1.02, -0.28), (0.42, 0.42, 0.7), W, bev=0.12, tint=tn(0.03))
B.blk((CX, 1.19, -0.1), (0.36, 0.3, 0.3), W, bev=0.1, tint=tn(0.04))
B.blk((CX, 1.12, -0.62), (0.07, 0.1, 0.06), 'deco_carve_d', bev=0.02, rot=(25, 0, 0), tint=(0.9, 0.85, 0.8))
# ------------------------------------------------------------------ neck, head, muzzle, face
B.blk((CX, 1.15, 0.04), (0.2, 0.28, 0.2), W, bev=0.06, rot=(-25, 0, 0), tint=tn(0.04))
B.blk((CX, 1.24, 0.19), (0.2, 0.19, 0.24), W, bev=0.06, rot=(12, 0, 0), tint=tn(0.03))
B.blk((CX, 1.14, 0.33), (0.18, 0.17, 0.15), W, bev=0.06, rot=(20, 0, 0), tint=(0.86, 0.82, 0.78))  # droopy muzzle
for s in (-1, 1):
    B.box((CX + s * 0.045, 1.13, 0.41), (0.03, 0.03, 0.01), 'deco_carve_d', tint=(0.6, 0.55, 0.5))     # nostrils
    B.box((CX + s * 0.1, 1.28, 0.23), (0.006, 0.04, 0.034), 'soot', tint=(1, 1, 1))                   # eyes on the sides of the face
    B.box((CX + s * 0.102, 1.29, 0.238), (0.004, 0.012, 0.01), 'enamel', tint=(1, 1, 1))
    B.blk((CX + s * 0.13, 1.35, 0.1), (0.08, 0.04, 0.05), W, bev=0.012, rot=(0, 0, s * 30), tint=tn())  # ears
B.blk((CX, 0.98, 0.13), (0.06, 0.12, 0.05), 'deco_carve_d', bev=0.02, tint=(0.85, 0.8, 0.75))  # dewlap
B.blk((CX, 1.32, 0.17), (0.12, 0.03, 0.08), 'deco_carve_d', bev=0.01, tint=(0.85, 0.8, 0.75))  # brow ridge
# ------------------------------------------------------------------ the palmate antlers
for s in (-1, 1):
    B.beam((CX + s * 0.07, 1.33, 0.11), (CX + s * 0.22, 1.47, 0.1), 0.05, 0.05, mat='deco_antler', bev=0.012)
    palm = [(0.17, 1.44), (0.33, 1.47), (0.46, 1.55), (0.52, 1.7), (0.47, 1.67), (0.45, 1.79), (0.4, 1.68), (0.35, 1.78), (0.31, 1.66),
            (0.26, 1.75), (0.22, 1.62), (0.17, 1.68), (0.16, 1.55)]
    pts = [(CX + s * x, y, 0.12) for (x, y) in palm]
    B.poly(pts if s > 0 else pts[::-1], 'deco_antler', thick=0.045, normal=(0, 0, 1), tint=(1, 1, 1))
    B.blk((CX + s * 0.2, 1.45, 0.19), (0.035, 0.035, 0.12), 'deco_antler', bev=0.01, rot=(-25, 0, 0), tint=(0.92, 0.88, 0.82))  # brow tine
for (x, z, c) in ((-0.46, 0.46, 'deco_tuft_a'), (0.42, 0.46, 'deco_tuft_b'), (0.42, -0.5, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
