"""Birdhouse (decor `birdhouse`, decorModels.js birdhouse, 1 x 1), painted blocky
(tools/blender/STYLE.md). A bark post with ivy, a sky-blue board house (x / z -0.25..0.25, y 1.2..1.7;
its front z 0.25 carries the 'num:N' decal at x -0.16), a red gable roof (ridge along z, gable to the front) with a gold finial,
a round entrance hole, a perch and a chickadee on it (black cap, white cheek, buff belly)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'birdhouse', 15
pt.MATS.setdefault('deco_bh_blue', ('boards', 'lit', 0x7ab0c8))
pt.MATS.setdefault('deco_bh_red', ('shingles', 'lit', 0xe0584a))
M = pt.Model(ID, seed=76)
B = M.obj('body')
rnd = M.rng
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)
ZF = 0.25


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ stone + post + ivy
B.blk((-0.04, 0.04, -0.03), (0.22, 0.08, 0.2), 'stone', bev=0.02, rot=(0, 15, 0), wonk=0.006, drop=('ny',), tint=B.tint(0.06))
B.blk((0, 0.62, 0), (0.1, 1.2, 0.1), 'logs', bev=0.02, axis='y', drop=('ny',), uv_rot90=True, tint=B.tint(0.05, (0.9, 0.8, 0.75)))
for (x, y, z, r) in ((0.07, 0.35, 0.0, 30), (-0.07, 0.62, 0.02, -40), (0.0, 0.84, 0.07, 10), (0.06, 1.0, -0.05, 60)):
    B.blk((x, y, z), (0.07, 0.045, 0.035), 'leaf', bev=0.01, rot=(0, r, 25), tint=B.tint(0.08))
B.blk((0, 1.18, 0), (0.24, 0.04, 0.24), 'wood_dark', bev=0.01)
B.beam((0, 1.02, 0.0), (0, 1.17, 0.12), 0.03, 0.03, mat='wood_dark', bev=0.006)
B.beam((0, 1.02, 0.0), (0, 1.17, -0.12), 0.03, 0.03, mat='wood_dark', bev=0.006)
# ------------------------------------------------------------------ the house
B.blk((0, 1.205, 0), (0.54, 0.03, 0.54), 'wood_deep', bev=0.01)  # floor lip
B.blk((0, 1.45, 0), (0.5, 0.48, 0.5), 'deco_bh_blue', bev=0.015, drop=('py',), tint=(1, 1, 1), uv_rot90=True)
for x in (-0.255, 0.255):  # corner trim
    for z in (-0.255, 0.255):
        B.box((x, 1.45, z), (0.03, 0.48, 0.03), 'enamel', tint=(1, 1, 1))
# gable ends (triangles above the front / back walls: the ridge runs along z, gables face the camera)
for z, nz in ((0.25, 1), (-0.25, -1)):
    pts = [(-0.25, 1.69, z), (0.25, 1.69, z), (0.0, 1.93, z)]
    if nz < 0:
        pts = pts[::-1]
    B.poly(pts, 'deco_bh_blue', thick=0.02, normal=(0, 0, nz), tint=(0.95, 0.95, 0.95))
# roof: two slabs along z meeting over x 0, wide eaves
for s in (-1, 1):
    B.blk((s * 0.175, 1.815, 0), (0.48, 0.045, 0.66), 'deco_bh_red', bev=0.012, rot=(0, 0, -s * 40.5), tint=(1, 1, 1))
B.blk((0, 1.955, 0), (0.06, 0.05, 0.68), 'deco_bh_red', bev=0.012, tint=(0.85, 0.82, 0.82))
B.blk((0, 2.01, 0), (0.05, 0.06, 0.05), 'brass', bev=0.012, rot=(0, 45, 0))
B.blk((0, 2.055, 0), (0.025, 0.04, 0.025), 'brass', bev=0.006, drop=('ny',))
# ------------------------------------------------------------------ entrance hole + perch + chickadee
hole = [(math.cos(math.radians(22.5 + 45 * i)) * 0.06 * K * 0.92, 1.53 + math.sin(math.radians(22.5 + 45 * i)) * 0.06 * K) for i in range(8)]
B.poly([(0.02 + x, y, ZF + 0.002) for (x, y) in hole], 'soot', normal=(0, 0, 1), tint=(1, 1, 1))
B.poly([(0.02 + x * 1.25, 1.53 + (y - 1.53) * 1.25, ZF + 0.001) for (x, y) in hole], 'enamel', normal=(0, 0, 1), tint=(1, 1, 1))
B.blk((0.02, 1.36, ZF + 0.05), (0.03, 0.03, 0.11), 'wood_deep', bev=0.006, axis='z')
# chickadee on the perch end (facing +x a little, toward the camera)
BX, BY, BZ = 0.1, 1.42, ZF + 0.08
B.blk((BX, BY, BZ), (0.1, 0.075, 0.075), 'trim', bev=0.02, tint=(0.62, 0.62, 0.66))                  # grey back
B.blk((BX + 0.01, BY - 0.01, BZ + 0.03), (0.08, 0.06, 0.03), 'trim', bev=0.012, tint=(1.0, 0.92, 0.75))  # buff belly
B.blk((BX + 0.045, BY + 0.06, BZ), (0.07, 0.065, 0.07), 'enamel', bev=0.02, tint=(1, 1, 1))           # white cheeks
B.blk((BX + 0.045, BY + 0.09, BZ), (0.075, 0.032, 0.075), 'soot', bev=0.012, tint=(1, 1, 1))          # black cap
B.box((BX + 0.045, BY + 0.03, BZ + 0.03), (0.05, 0.02, 0.02), 'soot', tint=(1, 1, 1))                 # bib
B.box((BX + 0.07, BY + 0.065, BZ + 0.037), (0.014, 0.014, 0.004), 'soot', tint=(1, 1, 1))             # eye
B.box((BX + 0.088, BY + 0.06, BZ + 0.0), (0.02, 0.012, 0.014), 'soot', tint=(1, 1, 1))                # beak
B.blk((BX - 0.075, BY + 0.005, BZ), (0.07, 0.025, 0.04), 'trim', bev=0.008, rot=(0, 0, 15), tint=(0.45, 0.45, 0.5))  # tail
# ------------------------------------------------------------------ grass at the foot
for (x, z, c) in ((-0.2, 0.16, 'deco_tuft_a'), (0.18, -0.16, 'deco_tuft_b'), (0.2, 0.2, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
