"""Floating lanterns (decor `floatlantern`, decorModels.js floatlantern, 1 x 1, placed in water), painted
blocky (tools/blender/STYLE.md). Built for a pond 0.9 deep (surface y 0.9). An anchor rock on the floor
(running down to y -0.4), a lily pad with a flower; three square paper lanterns on little plank rafts,
each on its own bobbing part (part0..2, pivots (-0.2, 0.9, -0.2), (0.2, 0.9, 0), (-0.1, 0.9, 0.3)):
glowing paper walls (orange, pink, yellow) in a dark wood frame, a red rim and a candle peeking out."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'floatlantern', 15
M = pt.Model(ID, seed=87)
B = M.obj('body')
rnd = M.rng
SURF, BOT = 0.9, -0.4
PAPER = [(1.25, 0.8, 0.45), (1.3, 0.62, 0.62), (1.25, 1.05, 0.55)]


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ anchor rock + lily pad
B.blk((0.1, (BOT + 0.12) / 2, 0.1), (0.3, 0.12 - BOT, 0.26), 'stone_dark', bev=0.04, rot=(0, 20, 0), wonk=0.01, tint=B.tint(0.06))
B.poly([(-0.34 + math.cos(math.radians(a)) * 0.13, SURF + 0.006, 0.28 - math.sin(math.radians(a)) * 0.12) for a in range(20, 360, 40)],
       'leaf', thick=0.008, normal=(0, 1, 0), tint=(1.05, 1.1, 0.95))
B.blk((-0.36, SURF + 0.03, 0.27), (0.05, 0.04, 0.05), 'fabric_pink', bev=0.012, rot=(0, 45, 0), tint=(1.1, 1.05, 1.05))
B.box((-0.36, SURF + 0.055, 0.27), (0.02, 0.015, 0.02), 'beer', tint=(1, 1, 1))
# ------------------------------------------------------------------ the three lanterns
for i, (x, z) in enumerate(((-0.2, -0.2), (0.2, 0.0), (-0.1, 0.3))):
    L = M.obj('part%d' % i, pivot=(x, SURF, z))
    y = SURF
    for k in (-1, 0, 1):  # raft planks
        L.blk((x + k * 0.1, y + 0.02, z), (0.09, 0.04, 0.3), 'wood', bev=0.01, tint=L.tint(0.06, (0.95, 0.85, 0.75)))
    L.box((x, y + 0.045, z), (0.28, 0.012, 0.04), 'wood_deep', tint=(0.8, 0.7, 0.6))
    L.box((x, y + 0.19, z), (0.24, 0.26, 0.24), 'lamp', tint=PAPER[i])  # the paper walls (glow)
    L.box((x, y + 0.19, z), (0.25, 0.03, 0.25), 'lamp', tint=tuple(c * 0.82 for c in PAPER[i]))  # a paper seam
    for sx in (-1, 1):  # corner sticks
        for sz in (-1, 1):
            L.box((x + sx * 0.125, y + 0.19, z + sz * 0.125), (0.025, 0.28, 0.025), 'wood_deep', tint=(0.7, 0.55, 0.45))
    L.blk((x, y + 0.335, z), (0.29, 0.035, 0.29), 'fabric_red', bev=0.01, drop=('ny',), tint=(0.95, 0.9, 0.9))  # rim
    L.box((x, y + 0.36, z), (0.16, 0.02, 0.16), 'lamp', tint=(1.3, 1.2, 0.8))  # candle glow peeking out the top
    L.box((x, y + 0.385, z), (0.035, 0.035, 0.035), 'lamp', tint=(1.3, 1.25, 1.0))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
