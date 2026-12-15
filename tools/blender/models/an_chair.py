"""Antique armchair (woodwork `an_chair`, woodworkModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
Varnished mahogany on cabriole legs with brass ball feet, a seat rail with a carved shell and brass
nailheads, a tufted ruby velvet cushion (seat y 0.65), rolled velvet arms with scroll fronts, a tall
buttoned velvet back under an arched carved crest and a gilt finial, and a little tasselled pillow.
One model for all three variants (variant 0's ruby velvet)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'an_chair', 15
pt.MATS.setdefault('deco_mah', ('wood', 'lit', 0x94482e))
pt.MATS.setdefault('deco_mah_l', ('wood', 'lit', 0xc87a4c))
pt.MATS.setdefault('deco_velvet', ('trim', 'lit', 0x98203c))
M = pt.Model(ID, seed=111)
B = M.obj('body')
rnd = M.rng
VD = (0.62, 0.55, 0.6)   # deep velvet (button dimples)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ cabriole legs on brass ball feet
for (x, z) in ((-0.36, -0.31), (0.36, -0.31), (-0.36, 0.26), (0.36, 0.26)):
    ox, oz = (-1 if x < 0 else 1), (-1 if z < 0 else 1)
    B.blk((x, 0.045, z), (0.075, 0.07, 0.075), 'brass', bev=0.02, rot=(0, 45, 0))
    B.beam((x, 0.08, z), (x + ox * 0.03, 0.3, z + oz * 0.03), 0.05, 0.05, 'deco_mah', bev=0.0)  # ankle -> knee, curving out
    B.beam((x + ox * 0.03, 0.3, z + oz * 0.03), (x, 0.42, z), 0.065, 0.065, 'deco_mah', bev=0.0)
# ------------------------------------------------------------------ seat rail, carved shell, nailheads
B.blk((0, 0.45, -0.025), (0.8, 0.1, 0.65), 'deco_mah', bev=0.018, tint=B.tint(0.04))
for (x, y, w) in ((-0.025, 0.425, 0.15), (-0.025, 0.375, 0.25), (-0.075, 0.325, 0.05), (0.025, 0.325, 0.05)):
    B.box((x, y, 0.31), (w, 0.05, 0.02), 'deco_mah_l', tint=(1, 1, 1))
for x in (-0.35, -0.25, 0.15, 0.25, 0.35):
    B.box((x, 0.485, 0.302), (0.018, 0.018, 0.006), 'brass', tint=(1.25, 1.15, 0.9))
# ------------------------------------------------------------------ tufted velvet cushion (top 0.65)
B.blk((0, 0.575, -0.0), (0.7, 0.15, 0.6), 'deco_velvet', bev=0.04, sag=0.012, segs=2, tint=(1, 1, 1))
for x in (-0.125, 0.125):
    for z in (-0.1, 0.15):
        B.box((x - 0.025, 0.643, z), (0.025, 0.012, 0.025), 'deco_velvet', tint=VD)
# ------------------------------------------------------------------ rolled arms with scroll fronts
for s in (-1, 1):
    x = s * 0.375
    B.blk((x, 0.66, -0.025), (0.15, 0.3, 0.62), 'deco_velvet', bev=0.05, tint=(0.95, 0.95, 0.95))
    B.blk((x, 0.79, -0.025), (0.17, 0.1, 0.64), 'deco_velvet', bev=0.045, tint=(1.12, 1.08, 1.08))
    B.blk((x, 0.665, 0.31), (0.16, 0.36, 0.05), 'deco_mah', bev=0.018, tint=B.tint(0.04))
    B.blk((x, 0.835, 0.31), (0.17, 0.05, 0.06), 'deco_mah_l', bev=0.015)
    B.box((x, 0.65, 0.34), (0.03, 0.03, 0.012), 'brass', tint=(1.25, 1.15, 0.9))
# ------------------------------------------------------------------ the tall buttoned back, an arched crest, a gilt finial
BZ = -0.35
B.blk((0, 1.0, BZ), (0.8, 1.0, 0.1), 'deco_mah', bev=0.02, tint=B.tint(0.04))
B.blk((0, 0.98, BZ + 0.04), (0.64, 0.86, 0.06), 'deco_velvet', bev=0.03, tint=(1, 1, 1))
for (x, y) in ((-0.15, 0.8), (0.1, 0.8), (-0.025, 1.0), (-0.15, 1.2), (0.1, 1.2)):
    B.box((x, y, BZ + 0.072), (0.025, 0.025, 0.008), 'deco_velvet', tint=VD)
for k, (w, y) in enumerate(((0.8, 1.5), (0.6, 1.55))):  # the arched crest: two stepped rails
    B.blk((0, y + 0.025, BZ), (w, 0.07, 0.11), 'deco_mah_l' if k else 'deco_mah', bev=0.02, tint=(1, 1, 1))
B.blk((0, 1.62, BZ), (0.2, 0.05, 0.1), 'brass', bev=0.012)
B.blk((0, 1.67, BZ), (0.1, 0.06, 0.08), 'brass', bev=0.015, rot=(0, 45, 0), tint=(1.2, 1.1, 0.85))
# ------------------------------------------------------------------ a tasselled pillow
B.blk((0.2, 0.75, -0.24), (0.2, 0.2, 0.09), 'deco_velvet', bev=0.04, rot=(-12, 0, 8), tint=(1.15, 1.1, 1.1))
for (x, y) in ((0.1, 0.655), (0.3, 0.665)):
    B.box((x, y, -0.2), (0.02, 0.04, 0.02), 'brass', tint=(1.2, 1.1, 0.85))
for (x, z, c) in ((-0.44, 0.4, 'deco_tuft_a'), (0.45, -0.42, 'deco_tuft_b'), (0.42, 0.4, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
