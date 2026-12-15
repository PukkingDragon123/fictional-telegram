"""Rocking chair (woodwork `wd_rocker`, woodworkModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
A honey spindle-back rocker on runners that curl up at both ends, a knitted red cushion (seat y 0.62),
a blanket over the left arm, a curved crest with a carved heart. The whole chair is on 'anim0' (the
voxel model's rocking part: sway about x, pivot (0, 0.95, 0)); grass stays on the body."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'wd_rocker', 15
M = pt.Model(ID, seed=104)
B = M.obj('body')
C = M.obj('anim0', pivot=(0, 0.95, 0))
rnd = M.rng
HON = (0.98, 0.9, 0.8)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def ht(v=0.06):
    return C.tint(v, HON)


# ------------------------------------------------------------------ runners curling up at the ends
N = 4
for x in (-0.33, 0.33):
    pts = []
    for k in range(N + 1):
        z = -0.5 + k / N
        pts.append((z, 0.025 + (z / 0.48) ** 2 * 0.2))
    for k in range(N):
        (z0, y0), (z1, y1) = pts[k], pts[k + 1]
        C.beam((x, y0, z0), (x, y1, z1), 0.05, 0.05, 'wood_dark', bev=0.012, tint=C.tint(0.04))
# ------------------------------------------------------------------ legs, stretchers, seat
for x in (-0.33, 0.3):
    for z in (-0.25, 0.22):
        C.blk((x, 0.3, z), (0.05, 0.42, 0.05), 'wood_dark', bev=0.01, axis='y', tint=C.tint(0.04))
    C.blk((x, 0.27, -0.02), (0.035, 0.035, 0.46), 'wood_dark', bev=0.008)
C.blk((0, 0.525, -0.01), (0.7, 0.05, 0.6), 'wood_honey', bev=0.015, tint=ht())
# ------------------------------------------------------------------ the back: leaning posts, spindles, a curved crest with a heart
ang = 12
for x in (-0.33, 0.3):
    C.blk((x, 0.98, -0.37), (0.05, 0.92, 0.05), 'wood_dark', bev=0.01, axis='y', rot=(-ang, 0, 0), tint=C.tint(0.04))
for x in (-0.18, -0.08, 0.05, 0.15):
    C.blk((x, 0.92, -0.36), (0.03, 0.72, 0.03), 'wood_honey', bev=0.006, axis='y', rot=(-ang, 0, 0), tint=ht())
for k in range(3):  # crest: an arch of three blocks
    x = -0.22 + k * 0.23
    C.blk((x, 1.33 + (0.04 if k == 1 else 0.0), -0.445), (0.25 if k == 1 else 0.22, 0.09, 0.045), 'wood_honey', bev=0.015,
          tint=ht(0.05))
for (dx, dy, w, h) in ((-0.022, 0.045, 0.034, 0.03), (0.022, 0.045, 0.034, 0.03), (0.0, 0.018, 0.05, 0.03), (0.0, -0.005, 0.02, 0.02)):
    C.box((0.01 + dx, 1.36 + dy, -0.418), (w, h, 0.01), 'fabric_red', tint=(1, 1, 1))
# ------------------------------------------------------------------ arms + a knitted cushion + the blanket
for x in (-0.38, 0.35):
    C.blk((x, 0.87, -0.02), (0.06, 0.035, 0.62), 'wood_honey', bev=0.01, tint=ht())
    C.blk((x, 0.71, 0.22), (0.04, 0.3, 0.04), 'wood_dark', bev=0.008, axis='y')
C.blk((0, 0.585, -0.01), (0.6, 0.07, 0.52), 'fabric_red', bev=0.03, sag=0.01, segs=2, tint=(1, 1, 1))
for k in range(3):
    C.box((-0.16 + k * 0.16, 0.621, -0.01), (0.012, 0.004, 0.48), 'enamel', tint=(0.95, 0.9, 0.85))
C.blk((-0.43, 0.8, -0.03), (0.04, 0.26, 0.3), 'plaid', bev=0.012, tint=(1, 1, 1))
C.blk((-0.4, 0.9, -0.03), (0.1, 0.04, 0.3), 'plaid', bev=0.012, tint=(0.95, 0.95, 0.95))
for (x, z, c) in ((-0.42, 0.42, 'deco_tuft_a'), (0.44, -0.4, 'deco_tuft_b'), (0.42, 0.36, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
