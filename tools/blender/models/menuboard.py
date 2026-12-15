"""Menu board (restaurant `menuboard`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: restaurantModels.js menuboard. A chunky A-frame chalkboard: two leaning boards
(honey rails, a chalk face) joined by a hinge cap at y 1.3. The menu itself is the game's decal
('chalk:menu' front, 'chalk:menuback' back): each board face sits just behind its decal plane.
A chalk tray with chalk, a flower pot at its foot."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'menuboard', 15
M = pt.Model(ID, seed=33)
B = M.obj('body')
rnd = M.rng


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


A, Bb = math.atan(0.1 / 0.9), math.atan(0.1)  # the decal planes' leans (structureDecals.js menuboard)
D = 0.06  # board thickness
YC = 0.66


def board(zf, ang, sgn):
    """one leaf of the A-frame: its outer face on the plane z = zf at y 0.8, leaning by `ang` (sgn +1 front, -1 back)"""
    zc = zf - sgn * (math.cos(ang) * D / 2) + sgn * -(YC - 0.8) * math.tan(ang) * 1.0
    rx = -math.degrees(ang) * sgn
    yc = YC - sgn * math.sin(ang) * D / 2 * 0  # (tiny)
    B.blk((-0.05, yc, zc), (0.5, 1.3, D - 0.01), 'chalk', bev=0.0, axis='y', rot=(rx, 0, 0), drop=('ny',), tint=(1, 1, 1))
    for x in (-0.335, 0.235):  # fat honey rails, legs to the ground
        B.blk((x, yc, zc - sgn * 0.004), (0.07, 1.32, D + 0.006), 'wood_honey', bev=0.018, axis='y', rot=(rx, 0, 0), drop=('ny',),
              tint=B.tint(0.05, (0.98, 0.9, 0.8)))
    for y in (0.02, 1.27):  # top and bottom rails
        dz = (y - YC) * -math.tan(ang) * sgn
        B.blk((-0.05, y + 0.025, zc + dz - sgn * 0.004), (0.52, 0.07, D + 0.006), 'wood_honey', bev=0.016, rot=(rx, 0, 0),
              tint=B.tint(0.05, (0.98, 0.9, 0.8)))


# front leaf: decal plane through (y 0.8, z 0.1153), lean A; back leaf: through (y 0.8, z -0.309), lean B
board(0.1153 - 0.006, A, 1)
board(-0.309 + 0.006, Bb, -1)
# hinge cap and its two pins
B.blk((-0.05, 1.355, -0.1), (0.66, 0.09, 0.2), 'wood_honey', bev=0.025, tint=(1.0, 0.92, 0.82))
for x in (-0.15, 0.05):
    B.box((x, 1.42, -0.1), (0.05, 0.05, 0.05), 'wood_dark', drop=('ny',))
# chalk tray across the front legs, a stick of white and yellow chalk
B.blk((-0.05, 0.22, 0.2), (0.46, 0.035, 0.09), 'wood_honey', bev=0.012, tint=(0.95, 0.85, 0.74))
B.box((0.0, 0.25, 0.2), (0.07, 0.02, 0.02), 'fabric_white', rot=(0, 15, 0))
B.box((-0.12, 0.25, 0.21), (0.06, 0.02, 0.02), 'duck', rot=(0, -10, 0), tint=(1.1, 1.05, 0.8))
# a square flower pot beside it
B.blk((0.36, 0.12, 0.16), (0.18, 0.24, 0.18), 'clay', bev=0.02, drop=('ny',), tint=B.tint(0.05))
B.blk((0.36, 0.25, 0.16), (0.21, 0.04, 0.21), 'clay', bev=0.012, drop=('ny',), tint=(0.9, 0.86, 0.84))
w, h = pt.card_size('flowers_b', 64)
for a in (0.5, 0.5 + math.pi / 2):
    B.card((0.36, 0.26 + h * 0.6 / 2, 0.16), (w * 0.45, h * 0.6), 'flowers_b', normal=(math.sin(a), 0, math.cos(a)), double=True)
for (x, z, c) in ((-0.42, 0.25, 'deco_tuft_a'), (-0.4, -0.38, 'deco_tuft_b'), (0.33, -0.36, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.2), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
