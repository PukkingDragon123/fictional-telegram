"""Red canoe (decor `canoe`, decorModels.js canoe, 1 x 1, placed on the shore), painted blocky
(tools/blender/STYLE.md). A slim lofted hull along x (-0.55..0.45): red outside, cedar strips inside,
dark gunwales sweeping up to pointed stems, ribs, two thwarts, an orange life jacket in the bow, a
paddle lying beside it (z 0.32), pebbles wedging it in and grass tufts."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402
from mathutils import Vector  # noqa: E402

ID, BUDGET_KB = 'canoe', 15
pt.MATS.setdefault('deco_canoe_red', ('boards', 'lit', 0xd23a2e))
pt.MATS.setdefault('deco_vest', ('trim', 'lit', 0xf08020))
M = pt.Model(ID, seed=83)
B = M.obj('body')
rnd = M.rng
X0, L, N = -0.55, 1.0, 8


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def face(pts, mat, want, tint=None):
    """a quad (or tri) wound to face `want`"""
    P = [Vector(p) for p in pts]
    n = (P[1] - P[0]).cross(P[2] - P[0])
    if n.length < 1e-9 and len(P) == 4:
        n = (P[2] - P[0]).cross(P[3] - P[0])
    if n.dot(Vector(want)) < 0:
        pts = pts[::-1]
    if len(pts) == 4:
        B.quad(pts, mat, tint=tint or (1, 1, 1))
    else:
        B.poly(pts, mat, tint=tint or (1, 1, 1))


def st(i):
    t = i / N
    e = abs(2 * t - 1)
    hw = max(0.006, 0.2 * math.sin(math.pi * t) ** 0.55)
    return X0 + t * L, hw, hw * 0.55, 0.02 + 0.09 * e ** 3, 0.23 + 0.17 * e ** 4  # x, half-width top, bottom, keel y, gunwale y


S = [st(i) for i in range(N + 1)]
IN = 0.022
for i in range(N):
    (xa, wa, ba, ka, ya), (xb, wb, bb, kb, yb) = S[i], S[i + 1]
    for s in (-1, 1):
        face([(xa, ka, s * ba), (xb, kb, s * bb), (xb, yb, s * wb), (xa, ya, s * wa)], 'deco_canoe_red', (0, 0.2, s),
             tint=(1.0, 1.0, 1.0) if s > 0 else (0.92, 0.92, 0.92))
        # cedar inside
        face([(xa, ka + 0.03, s * max(0.003, ba - IN)), (xb, kb + 0.03, s * max(0.003, bb - IN)), (xb, yb - 0.012, s * max(0.003, wb - IN)),
              (xa, ya - 0.012, s * max(0.003, wa - IN))], 'cedar', (0, 0.3, -s), tint=(1.05, 1.0, 0.95))
        # the gunwale cap between outside and inside
        face([(xa, ya, s * wa), (xb, yb, s * wb), (xb, yb - 0.012, s * max(0.003, wb - IN)), (xa, ya - 0.012, s * max(0.003, wa - IN))],
             'wood_deep', (0, 1, 0), tint=(0.62, 0.48, 0.4))
    face([(xa, ka, -ba), (xb, kb, -bb), (xb, kb, bb), (xa, ka, ba)], 'deco_canoe_red', (0, -1, 0), tint=(0.7, 0.7, 0.7))
    face([(xa, ka + 0.03, -max(0.003, ba - IN)), (xb, kb + 0.03, -max(0.003, bb - IN)), (xb, kb + 0.03, max(0.003, bb - IN)),
          (xa, ka + 0.03, max(0.003, ba - IN))], 'cedar', (0, 1, 0), tint=(0.95, 0.9, 0.85))
# deck plates at the stems + the stem caps
for (i, j) in ((0, 1), (N, N - 1)):
    (xa, wa, _, _, ya), (xb, wb, _, _, yb) = S[i], S[j]
    face([(xa, ya + 0.01, 0.0), (xb, yb + 0.012, -wb), (xb, yb + 0.012, wb)], 'cedar', (0, 1, 0), tint=(0.9, 0.8, 0.7))
    B.blk((xa + (0.01 if i == 0 else -0.01), ya + 0.03, 0), (0.035, 0.07, 0.03), 'wood_deep', bev=0.008, tint=(0.7, 0.55, 0.45))
# ------------------------------------------------------------------ ribs, thwarts, life jacket
for i in (2, 4, 6):
    x, w, b, k, y = S[i]
    B.beam((x, k + 0.035, -b + IN), (x, y - 0.02, -w + IN + 0.006), 0.022, 0.012, mat='cedar', bev=0.003, tint=(0.9, 0.8, 0.7))
    B.beam((x, k + 0.035, b - IN), (x, y - 0.02, w - IN - 0.006), 0.022, 0.012, mat='cedar', bev=0.003, tint=(0.9, 0.8, 0.7))
for i in (3, 5):
    x, w, b, k, y = S[i]
    B.blk((x + 0.03, y - 0.02, 0), (0.05, 0.025, 2 * w - 0.02), 'wood_honey', bev=0.008, tint=(0.98, 0.9, 0.8))
x, w, b, k, y = S[2]
B.blk((x - 0.04, k + 0.1, 0.0), (0.12, 0.1, 0.16), 'deco_vest', bev=0.025, rot=(0, 10, 8), tint=(1, 1, 1))
B.blk((x - 0.04, k + 0.155, 0.0), (0.04, 0.012, 0.17), 'soot', bev=0.004, rot=(0, 10, 8), tint=(1, 1, 1))
# ------------------------------------------------------------------ the paddle beside it
B.beam((-0.36, 0.022, 0.33), (0.24, 0.022, 0.33), 0.03, 0.025, mat='wood_honey', bev=0.006, tint=(1.0, 0.9, 0.78))
B.blk((0.35, 0.018, 0.33), (0.2, 0.022, 0.1), 'wood_honey', bev=0.012, tint=(1.0, 0.88, 0.72))
B.blk((0.43, 0.03, 0.33), (0.04, 0.006, 0.1), 'soot', bev=0.002, tint=(1, 1, 1))
B.blk((-0.38, 0.026, 0.33), (0.05, 0.04, 0.06), 'wood_deep', bev=0.01, tint=(0.6, 0.5, 0.45))  # grip
# ------------------------------------------------------------------ pebbles + grass
for (x, z, s) in ((-0.56, 0.0, 0.07), (0.47, 0.02, 0.06), (0.1, -0.3, 0.06), (0.05, 0.24, 0.05)):
    B.blk((x, s * 0.35, z), (s, s * 0.7, s * 0.85), 'stone', bev=0.012, rot=(0, rnd.uniform(0, 90), 0), drop=('ny',), tint=B.tint(0.1))
for (x, z, c) in ((-0.3, -0.36, 'deco_tuft_a'), (0.32, -0.38, 'deco_tuft_b'), (-0.45, 0.42, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
