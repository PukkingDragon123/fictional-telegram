"""Rain shelter (weather `rainshelter`, weatherModels.js, 2 x 2), painted blocky (tools/blender/STYLE.md).
A red corrugated-tin gable roof (ridge along x at y 2.25, eaves at y 1.67, x -1.1..1.1, z -1.1..1.1) on four
banded wooden posts and a frame of beams, plank gables at both ends with grey gutters along the eaves, a
plank bench under the roof at the back, a little DRY board standing on the front eave (card deco_dry)
and a drip line of puddles in front. One model for all three variants (variant 0's red tin)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'rainshelter', 40
pt.MATS.setdefault('deco_gable', ('boards', 'lit', 0xc89a6a))
M = pt.Model(ID, seed=124)
B = M.obj('body')
rnd = M.rng
HON = (0.98, 0.9, 0.8)
YR, YE, ZE, XE = 2.25, 1.67, 1.1, 1.1   # ridge, eave height, eave reach, roof half-length


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def roof_y(z):
    return YR - (YR - YE) * abs(z) / ZE


# ------------------------------------------------------------------ four banded posts, the beam frame
for x in (-0.85, 0.85):
    for z in (-0.85, 0.85):
        B.blk((x, 0.82, z), (0.1, 1.64, 0.1), 'wood', bev=0.02, axis='y', drop=('ny',), tint=B.tint(0.05, HON), lean=(rnd.uniform(-0.006, 0.006), 0))
        for y in (0.45, 0.9, 1.35):
            B.box((x, y, z), (0.112, 0.04, 0.112), 'wood_dark', tint=(0.85, 0.8, 0.8))
for z in (-0.9, 0.9):
    B.blk((0, 1.65, z), (1.92, 0.1, 0.1), 'wood_dark', bev=0.015, tint=B.tint(0.04))
for x in (-0.925, 0.9):
    B.blk((x, 1.65, 0), (0.1, 0.1, 1.72), 'wood', bev=0.015, tint=B.tint(0.04, HON))
# ------------------------------------------------------------------ the gables (plank triangles at both ends)
for x, nx in ((-0.95, -1), (0.925, 1)):
    pts = [(x, 1.7, -0.95), (x, 1.7, 0.95), (x, roof_y(0.0) - 0.06, 0.0)]
    B.poly(pts if nx < 0 else pts[::-1], 'deco_gable', thick=0.04, normal=(nx, 0, 0), tint=(1, 1, 1))
# ------------------------------------------------------------------ the corrugated tin roof, ridge cap, gutters
ang = math.degrees(math.atan2(YR - YE, ZE))
L = math.hypot(ZE, YR - YE)
for s in (-1, 1):
    B.blk((0, (YR + YE) / 2 - 0.02, s * ZE / 2), (2 * XE, 0.05, L + 0.02), 'shingles', bev=0.012, rot=(s * ang, 0, 0), tint=(1, 1, 1))
    for x in (-0.825, -0.275, 0.275, 0.825):  # corrugation ribs running down the slope
        B.box((x, (YR + YE) / 2 + 0.008, s * ZE / 2), (0.035, 0.02, L), 'shingles', rot=(s * ang, 0, 0), tint=(1.15, 1.1, 1.1), drop=('ny',))
    B.box((0, YE - 0.02, s * (ZE + 0.01)), (2 * XE, 0.05, 0.05), 'chrome', tint=(0.62, 0.64, 0.7))
B.blk((0, YR + 0.005, 0), (2 * XE + 0.02, 0.06, 0.14), 'shingles', bev=0.015, tint=(0.72, 0.7, 0.7))
# ------------------------------------------------------------------ the bench at the back
B.blk((0, 0.4, -0.5), (1.2, 0.09, 0.26), 'wood_honey', bev=0.02, sag=0.006, segs=2, tint=B.tint(0.05, HON))
for x in (-0.55, 0.5):
    B.blk((x, 0.18, -0.5), (0.06, 0.36, 0.16), 'wood_dark', bev=0.012, drop=('ny',))
B.blk((0, 0.63, -0.625), (1.2, 0.36, 0.05), 'wood_honey', bev=0.015, tint=B.tint(0.05, HON))
B.box((0, 0.8, -0.625), (1.22, 0.04, 0.06), 'wood_dark')
for x in (-0.58, 0.58):
    B.box((x, 0.5, -0.63), (0.05, 0.6, 0.05), 'wood_dark', drop=('ny',))
# ------------------------------------------------------------------ the DRY board on the front eave
dw, dh = pt.card_size('deco_dry', 116)
B.box((-0.025, 1.84, 0.985), (dw + 0.03, dh + 0.03, 0.03), 'wood_dark')
for x in (-0.2, 0.15):
    B.box((x, 1.73, 0.985), (0.03, 0.12, 0.03), 'wood_dark')
B.card((-0.025, 1.84, 1.002), (dw, dh), 'deco_dry', normal=(0, 0, 1))
# ------------------------------------------------------------------ the drip line: little puddles under the front eave
for k, x in enumerate((-0.95, -0.5, -0.05, 0.4, 0.85)):
    B.blk((x + rnd.uniform(-0.05, 0.05), 0.006, 1.13), (rnd.uniform(0.16, 0.24), 0.012, 0.1), 'water', bev=0.004, drop=('ny',), tint=(1, 1, 1))
for (x, z, c) in ((-1.0, -0.4, 'deco_tuft_a'), (1.0, 0.3, 'deco_tuft_b'), (-0.6, 0.95, 'deco_tuft_b'), (0.95, -0.95, 'deco_tuft_a'),
                  (0.3, -0.98, 'deco_tuft_b'), (-0.95, 0.9, 'deco_tuft_a')):
    tuft(B, x, z, rnd.uniform(0.9, 1.1), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.5, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
