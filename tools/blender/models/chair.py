"""Muskoka chair (decor `chair`, structureModels.js chairModel, 1 x 1), painted blocky
(tools/blender/STYLE.md). The classic red cottage chair: a slatted seat (top y 0.4, like the voxel
one), a fan of slats leaning back to z -0.38 with an arched top, wide flat arms at y 0.56 on front
legs, a cushion and a mug on the right arm. Loaded in the game as model/chair (never the kit's chair)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'chair', 15
pt.MATS.setdefault('deco_chair_red', ('boards', 'lit', 0xd23a2e))
pt.MATS.setdefault('deco_chair_redd', ('boards', 'lit', 0xa82a22))
M = pt.Model(ID, seed=72)
B = M.obj('body')
rnd = M.rng
RED, RDD = 'deco_chair_red', 'deco_chair_redd'


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def tn(v=0.05):
    return B.tint(v)


# ------------------------------------------------------------------ legs + side stringers
for x in (-0.25, 0.25):
    B.blk((x, 0.28, 0.16), (0.06, 0.56, 0.07), RDD, bev=0.012, axis='y', drop=('ny',), tint=tn())      # front leg up to the arm
    B.blk((x, 0.17, -0.22), (0.06, 0.34, 0.07), RDD, bev=0.012, axis='y', drop=('ny',), lean=(0, -0.03), tint=tn())  # back leg
    B.beam((x, 0.36, 0.25), (x, 0.3, -0.27), 0.05, 0.09, mat=RDD, bev=0.012)  # stringer sloping back
# ------------------------------------------------------------------ seat slats (top 0.4 at the front, 0.375 at the back)
for k, z in enumerate((0.19, 0.1, 0.01, -0.08, -0.17)):
    y = 0.39 - (0.19 - z) * 0.07
    B.blk((0, y, z), (0.48, 0.035, 0.075), RED, bev=0.012, sag=0.004, segs=2, tint=tn(0.06))
# ------------------------------------------------------------------ fan back, leaning back, arched top
ang = math.radians(22)
for i, (x, h) in enumerate(((-0.18, 0.46), (-0.09, 0.53), (0.0, 0.56), (0.09, 0.53), (0.18, 0.46))):
    yc = 0.38 + h / 2 * math.cos(ang)
    zc = -0.2 - h / 2 * math.sin(ang)
    fan = math.degrees(math.atan(x * 0.35))
    B.blk((x * 1.05, yc, zc), (0.075, h, 0.03), RED, bev=0.012, axis='y', rot=(-22, 0, -fan), tint=tn(0.07))
for (y, w) in ((0.54, 0.5), (0.8, 0.56)):  # cross rails behind the slats
    t = (y - 0.38) / math.cos(ang)
    B.blk((0, y, -0.2 - t * math.sin(ang) - 0.03), (w, 0.05, 0.03), RDD, bev=0.01, rot=(-22, 0, 0))
# ------------------------------------------------------------------ wide flat arms
for x in (-0.28, 0.28):
    B.blk((x, 0.575, 0.02), (0.13, 0.035, 0.5), RED, bev=0.012, tint=tn(0.05))
    B.blk((x - math.copysign(0.035, x), 0.53, 0.2), (0.03, 0.06, 0.06), RDD, bev=0.008)  # corbel
# ------------------------------------------------------------------ a plaid cushion, a mug on the right arm
B.blk((0, 0.44, 0.0), (0.38, 0.05, 0.32), 'plaid', bev=0.02, sag=0.01, segs=2, tint=(1, 1, 1))
B.blk((0.0, 0.55, -0.24), (0.34, 0.2, 0.05), 'plaid', bev=0.02, rot=(-22, 0, 0), tint=(1, 1, 1))
B.lathe((0.28, 0.593, 0.12), [(0.03, 0.0), (0.03, 0.07)], 'enamel', close_top=True, top_mat='wood_deep', sides=8, phase=22.5)
B.box((0.315, 0.63, 0.12), (0.018, 0.035, 0.012), 'enamel', drop=('nx',))
for (x, z, c) in ((-0.36, 0.3, 'deco_tuft_a'), (0.38, -0.3, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
