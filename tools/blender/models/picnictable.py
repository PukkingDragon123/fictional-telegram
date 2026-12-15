"""Picnic table (restaurant `picnictable`, 2 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: src/entities/restaurantModels.js picnictable. Top at y 0.8 (decal mats sit on it),
benches at y 0.5 (seats z -0.45 / 0.35, the 'bsj' paper decal), A-frame legs at x -0.7 / 0.6.
A red-white runner, mugs of Daisy beer, a pitcher, fish plates, fries, ketchup and mustard."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'picnictable', 15
M = pt.Model(ID, seed=21)
B = M.obj('body')
rnd = M.rng


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def mug(G, x, y, z, turn=0.0):
    G.box((x, y + 0.05, z), (0.07, 0.1, 0.07), 'beer', drop=('ny',), rot=(0, turn, 0))
    G.box((x, y + 0.115, z), (0.075, 0.03, 0.075), 'foam', drop=('ny',), rot=(0, turn, 0))
    G.box((x + 0.05 * math.cos(math.radians(turn)), y + 0.05, z - 0.05 * math.sin(math.radians(turn))), (0.03, 0.06, 0.02),
          'glassware', drop=('ny',), rot=(0, turn, 0))


TOP, X0, X1 = 0.8, -0.98, 0.88
# ------------------------------------------------------------------ the top: three fat planks along x, gaps between
for k, zc in enumerate((-0.19, -0.05, 0.09)):
    B.blk((-0.05 + rnd.uniform(-0.02, 0.02), TOP - 0.04, zc), (X1 - X0 + rnd.uniform(-0.04, 0.02), 0.08, 0.125), 'wood_honey',
          bev=0.022, sag=0.008, segs=2, tint=B.tint(0.06, (0.98, 0.9, 0.8)), uv_rot90=True)
for x in (-0.7, 0.6):  # cleats under the top
    B.box((x, TOP - 0.11, -0.05), (0.08, 0.06, 0.42), 'wood_dark', drop=('py',))
# ------------------------------------------------------------------ benches: one chunky plank a side, seat top 0.5
for zc in (-0.45, 0.35):
    B.blk((-0.05 + rnd.uniform(-0.02, 0.02), 0.465, zc), (X1 - X0 - 0.02, 0.07, 0.2), 'wood_honey', bev=0.022, sag=0.01, segs=2,
          tint=B.tint(0.06, (0.95, 0.86, 0.76)), uv_rot90=True)
# ------------------------------------------------------------------ A-frame ends: splayed legs, a cross bar under the benches
for x in (-0.7, 0.6):
    lx = rnd.uniform(-0.01, 0.01)
    B.beam((x + lx, 0.0, -0.3), (x, TOP - 0.13, -0.1), 0.08, 0.08, 'wood_dark', bev=0.018, up=(1, 0, 0), drop=('bottom',), tint=B.tint(0.06))
    B.beam((x + lx, 0.0, 0.2), (x, TOP - 0.13, 0.0), 0.08, 0.08, 'wood_dark', bev=0.018, up=(1, 0, 0), drop=('bottom',), tint=B.tint(0.06))
    B.blk((x, 0.39, -0.05), (0.09, 0.08, 1.02), 'wood_dark', bev=0.02, tint=B.tint(0.05), drop=('py',))
# ------------------------------------------------------------------ the spread: runner, mugs, pitcher, plates, fries, sauces
B.box((-0.05, TOP + 0.004, -0.05), (0.56, 0.008, 0.4), 'checker', drop=('ny',), tint=(1, 1, 1))
mug(B, -0.8, TOP, 0.1, 10)
mug(B, 0.3, TOP, -0.19, -20)
mug(B, 0.72, TOP, -0.17, 30)
B.box((0.15, TOP + 0.09, 0.05), (0.13, 0.18, 0.13), 'beer', drop=('ny',), tint=(1, 1, 1))  # pitcher
B.box((0.15, TOP + 0.19, 0.05), (0.14, 0.03, 0.14), 'foam', drop=('ny',))
B.box((0.24, TOP + 0.1, 0.05), (0.04, 0.1, 0.03), 'glassware', drop=('ny',))
for (x, z) in ((-0.6, -0.12), (0.5, -0.02)):  # plates of fish on the mats
    B.box((x, TOP + 0.014, z), (0.2, 0.025, 0.16), 'enamel', drop=('ny',))
    B.box((x - 0.01, TOP + 0.04, z), (0.13, 0.04, 0.06), 'cat', drop=('ny',), rot=(0, rnd.uniform(-20, 20), 0), tint=(0.95, 0.75, 0.6))
    B.box((x + 0.07, TOP + 0.04, z), (0.04, 0.035, 0.05), 'fish', drop=('ny',))
B.box((-0.1, TOP + 0.045, -0.09), (0.13, 0.08, 0.12), 'fabric_red', drop=('ny',))  # fries basket
for (dx, dz) in ((-0.03, -0.02), (0.02, 0.02), (0.035, -0.03), (-0.02, 0.03)):
    B.box((-0.1 + dx, TOP + 0.105, -0.09 + dz), (0.025, 0.06, 0.025), 'duck', rot=(rnd.uniform(-15, 15), 0, rnd.uniform(-15, 15)))
B.box((-0.33, TOP + 0.08, 0.0), (0.05, 0.16, 0.05), 'fabric_red', drop=('ny',))  # ketchup + mustard
B.box((-0.33, TOP + 0.18, 0.0), (0.025, 0.04, 0.025), 'enamel', drop=('ny',))
B.box((-0.33, TOP + 0.08, -0.17), (0.05, 0.16, 0.05), 'duck', drop=('ny',), tint=(1.0, 0.86, 0.6))
B.box((-0.33, TOP + 0.18, -0.17), (0.025, 0.04, 0.025), 'clay', drop=('ny',))
for (x, z) in ((-0.6, 0.1), (0.5, -0.2)):  # napkins
    B.box((x, TOP + 0.008, z), (0.08, 0.012, 0.08), 'paper', drop=('ny',), rot=(0, rnd.uniform(-25, 25), 0))
# ------------------------------------------------------------------ grass at the feet
for (x, z, c) in ((-1.0, 0.42, 'deco_tuft_a'), (0.92, -0.5, 'deco_tuft_b'), (0.85, 0.42, 'deco_tuft_b'), (-0.95, -0.5, 'deco_tuft_a')):
    tuft(B, x, z, rnd.uniform(0.9, 1.2), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.5, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
