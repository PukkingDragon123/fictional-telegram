"""Picnic table (decor `picnic`, structureModels.js picnicModel, 1 x 1), painted blocky
(tools/blender/STYLE.md). A plank table (top y 0.5: the 'plate:fish' and 'napkin' decals lie on it)
under a red / white checked cloth whose hems hang over the long sides, chunky legs at x -0.45 / 0.35,
two separate benches (top 0.3) at z -0.4 and 0.3, a honey pot and a grape-juice cup on top."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'picnic', 15
M = pt.Model(ID, seed=73)
B = M.obj('body')
rnd = M.rng
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)
X0, X1, Z0, Z1 = -0.45, 0.35, -0.25, 0.15
XC, ZC = (X0 + X1) / 2, (Z0 + Z1) / 2
TOP = 0.497


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ legs + top boards
for x in (X0 + 0.04, X1 - 0.04):
    for z in (Z0 + 0.04, Z1 - 0.04):
        B.blk((x, 0.21, z), (0.07, 0.42, 0.07), 'wood_dark', bev=0.014, axis='y', drop=('ny',), tint=B.tint(0.05))
    B.blk((x, 0.12, ZC), (0.05, 0.05, Z1 - Z0 - 0.08), 'wood_dark', bev=0.01)  # foot rail
B.blk((XC, 0.43, ZC), (X1 - X0 - 0.02, 0.04, Z1 - Z0 - 0.02), 'wood', bev=0.012, tint=B.tint(0.04))
# the cloth: checked top, hems hanging over the long sides
B.blk((XC, TOP - 0.025, ZC), (X1 - X0 + 0.02, 0.05, Z1 - Z0 + 0.02), 'checker', bev=0.012, tint=(1, 1, 1), drop=('ny',))
for (z, s) in ((Z1 + 0.012, 1), (Z0 - 0.012, -1)):
    B.blk((XC, TOP - 0.085, z), (X1 - X0 + 0.02, 0.09, 0.012), 'checker', bev=0.004, tint=(0.94, 0.94, 0.94), sag=0.01, segs=3,
          rot=(s * 4, 0, 0))
# ------------------------------------------------------------------ the benches (top 0.3)
for z in (-0.4, 0.3):
    B.blk((XC, 0.275, z), (X1 - X0 + 0.04, 0.05, 0.11), 'wood_honey', bev=0.015, sag=0.006, segs=2, tint=B.tint(0.05, (0.98, 0.9, 0.8)))
    for x in (-0.3, 0.2):
        B.blk((x, 0.125, z), (0.06, 0.25, 0.07), 'wood_dark', bev=0.012, axis='y', drop=('ny',), tint=B.tint(0.05))
# ------------------------------------------------------------------ a honey pot, a cup of grape juice
B.lathe((-0.03, TOP, 0.06), [(0.045 * K, 0.0), (0.05 * K, 0.04), (0.045 * K, 0.075), (0.032 * K, 0.08)], 'clay', close_top=True,
        top_mat='beer', tint=(1.2, 1.0, 0.55), **OCT)
B.blk((-0.03, TOP + 0.092, 0.06), (0.07, 0.022, 0.07), 'paper', bev=0.006, tint=(1, 0.95, 0.85), rot=(0, 20, 0))
B.box((-0.03, TOP + 0.04, 0.105), (0.05, 0.03, 0.004), 'paper', tint=(1.05, 1.0, 0.85))
B.lathe((0.11, TOP, -0.12), [(0.028 * K, 0.0), (0.034 * K, 0.08)], 'trim', close_top=True, top_mat='velvet',
        tint=(0.75, 0.55, 0.95), **OCT)
for (x, z, c) in ((-0.48, 0.42, 'deco_tuft_b'), (0.44, -0.44, 'deco_tuft_a'), (0.42, 0.1, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
