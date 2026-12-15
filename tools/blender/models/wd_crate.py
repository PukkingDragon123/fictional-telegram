"""Crate stack (woodwork `wd_crate`, woodworkModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
Three slatted crates as in the voxel: a big one stamped FISH (x -0.45..0.25, to y 0.55), a smaller one on
top with a FRAGILE glass-and-arrow label and straw and a fish tail poking out of the lid, a little crate
in front right with a paper tag, a red crowbar leaning on the right and two loose nails."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'wd_crate', 15
pt.MATS.setdefault('deco_slats', ('boards', 'lit', 0xe8b87a))
M = pt.Model(ID, seed=107)
B = M.obj('body')
rnd = M.rng
PPU = 120


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def crate(x0, y0, z0, x1, y1, z1, s):
    """Slatted crate: a slat-board core, dark corner posts and a frame band round the top and the bottom."""
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    w, h, d = x1 - x0, y1 - y0, z1 - z0
    B.blk((cx, cy, cz), (w - 0.02, h - 0.01, d - 0.02), 'deco_slats', bev=0.01, tint=B.tint(0.05), wonk=0.004)
    e = 0.045
    for x in (x0 + e / 2, x1 - e / 2):
        for z in (z0 + e / 2, z1 - e / 2):
            B.blk((x, cy, z), (e, h, e), 'wood_dark', bev=0.008, axis='y', tint=B.tint(0.04))
    for y in (y0 + e / 2, y1 - e / 2):
        B.box((cx, y, z1 - 0.008), (w - 2 * e, e, 0.012), 'wood_dark', tint=B.tint(0.04, (0.9, 0.85, 0.85)))
        B.box((x1 - 0.008, y, cz), (0.012, e, d - 2 * e), 'wood_dark', tint=B.tint(0.04, (0.9, 0.85, 0.85)))
        if s != 1:
            B.box((cx, y, z0 + 0.008), (w - 2 * e, e, 0.012), 'wood_dark', tint=B.tint(0.04, (0.9, 0.85, 0.85)), drop=('pz',))
        B.box((x0 + 0.008, y, cz), (0.012, e, d - 2 * e), 'wood_dark', tint=B.tint(0.04, (0.9, 0.85, 0.85)), drop=('px',))
    for k in range(1, 4):  # lid boards
        B.box((x0 + k * w / 4, y1 + 0.001, cz), (0.008, 0.004, d - 2 * e), 'wood_deep', drop=('ny',))


crate(-0.45, 0.0, -0.4, 0.25, 0.55, 0.2, 0)
crate(-0.35, 0.55, -0.35, 0.15, 0.95, 0.1, 1)
crate(0.25, 0.0, 0.05, 0.5, 0.3, 0.4, 2)
# ------------------------------------------------------------------ labels: FISH, FRAGILE, a paper tag
w, h = pt.card_size('deco_fish_label', PPU)
B.card((-0.1, 0.27, 0.2 + 0.004), (w, h), 'deco_fish_label', normal=(0, 0, 1))
w, h = pt.card_size('deco_fragile', PPU)
B.card((-0.125, 0.75, 0.1 + 0.004), (w, h), 'deco_fragile', normal=(0, 0, 1))
B.box((0.375, 0.15, 0.402), (0.14, 0.12, 0.006), 'paper', tint=(1, 0.97, 0.9))
B.box((0.375, 0.15, 0.406), (0.04, 0.04, 0.004), 'fabric_blue', tint=(0.7, 0.75, 1.1))
# ------------------------------------------------------------------ straw and a fish tail poking out of the top crate
for (x, z, a) in ((-0.3, -0.3, 25), (-0.2, -0.05, -30), (0.0, -0.15, 15), (0.07, 0.03, -20), (-0.1, -0.25, 35)):
    B.box((x, 0.99, z), (0.012, 0.1, 0.012), 'straw', rot=(0, a * 3, a), tint=(1.2, 1.1, 0.75))
B.blk((-0.125, 0.975, -0.15), (0.1, 0.05, 0.03), 'fish', bev=0.012, tint=(1, 1, 1))
for s in (-1, 1):
    B.box((-0.125 + s * 0.04, 1.035, -0.15), (0.05, 0.03, 0.02), 'fish', rot=(0, 0, s * 35), tint=(1.2, 1.25, 1.25))
# ------------------------------------------------------------------ the red crowbar leaning on the right, two loose nails
B.beam((0.475, 0.0, -0.2), (0.475, 0.48, -0.3), 0.03, 0.03, 'fabric_red', bev=0.006)
B.beam((0.475, 0.48, -0.3), (0.43, 0.52, -0.3), 0.03, 0.03, 'fabric_red', bev=0.006)
for (x, z, a) in ((0.32, -0.08, 20), (0.37, -0.03, -40)):
    B.box((x, 0.008, z), (0.05, 0.01, 0.01), 'iron', rot=(0, a, 0), tint=(1.4, 1.4, 1.45))
for (x, z, c) in ((-0.46, 0.34, 'deco_tuft_a'), (0.44, -0.42, 'deco_tuft_b'), (0.05, 0.4, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
