"""Tiki torch (restaurant `tikitorch`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: restaurantModels.js tikitorch. An octagonal bamboo pole with fat node rings on a
stone base, a carved tiki face on its front, a woven torch cup with a rope wrap and glowing embers;
the flame is part0 (flicker, pivot (-0.1, 1.8, -0.1)). Ferns at the base."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'tikitorch', 15
pt.MATS.setdefault('deco_bamboo', ('wood', 'lit', 0xe8d080))
pt.MATS.setdefault('deco_rope', ('trim', 'lit', 0xd8c090))
M = pt.Model(ID, seed=55)
B = M.obj('body')
G = M.obj('glow', cast=False)
F = M.obj('part0', pivot=(-0.1, 1.8, -0.1), cast=False)
rnd = M.rng
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)
CX, CZ = -0.05, -0.05


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ stone base: three chunky stones
for (dx, dz, s) in ((-0.08, 0.06, 0.2), (0.1, -0.02, 0.18), (-0.02, -0.12, 0.17)):
    B.blk((CX + dx, s * 0.3, CZ + dz), (s, s * 0.6, s * 0.9), 'stone', bev=0.03, drop=('ny',), rot=(0, rnd.uniform(0, 60), 0),
          tint=B.tint(0.08), wonk=0.006)
# ------------------------------------------------------------------ the bamboo pole: octagon stalk, node rings, a slight lean
mk = B.mark()
B.lathe((CX, 0, CZ), [(0.09 * K, 0.05), (0.085 * K, 1.42)], 'deco_bamboo', uv='cylY90', tint=(1, 1, 1), **OCT)
for y in (0.4, 0.8, 1.2):
    B.lathe((CX, 0, CZ), [(0.1 * K, y - 0.025), (0.105 * K, y), (0.1 * K, y + 0.025)], 'deco_bamboo', tint=(0.75, 0.68, 0.5), **OCT)
B.warp(mk, lambda p: p.__class__((p.x + p.y * 0.015, p.y, p.z)))  # a slight lean


# the tiki face on the front: a dark carved plate, white eyes, a toothy grin
B.blk((CX, 0.98, CZ + 0.09), (0.16, 0.3, 0.04), 'wood_deep', bev=0.015, tint=(1.0, 0.85, 0.75))
for dx in (-0.04, 0.04):
    B.box((CX + dx, 1.07, CZ + 0.113), (0.04, 0.035, 0.01), 'enamel')
    B.box((CX + dx, 1.07, CZ + 0.117), (0.018, 0.018, 0.01), 'soot')
B.box((CX, 0.97, CZ + 0.113), (0.03, 0.06, 0.012), 'wood_dark')
B.box((CX, 0.88, CZ + 0.113), (0.1, 0.04, 0.01), 'soot')
for dx in (-0.025, 0.0, 0.025):
    B.box((CX + dx, 0.885, CZ + 0.12), (0.015, 0.02, 0.006), 'enamel')
# ------------------------------------------------------------------ the woven cup, its rope wrap, embers
B.lathe((CX, 0, CZ), [(0.12 * K, 1.36), (0.2 * K, 1.5), (0.2 * K, 1.78), (0.17 * K, 1.78), (0.17 * K, 1.72)], 'straw', uv='cylY90',
        tint=(0.85, 0.72, 0.55), **OCT)
B.lathe((CX, 0, CZ), [(0.205 * K, 1.56), (0.215 * K, 1.6), (0.205 * K, 1.64)], 'deco_rope', **OCT)
B.lathe((CX, 0, CZ), [(0.1 * K, 1.32), (0.12 * K, 1.36), (0.1 * K, 1.4)], 'deco_rope', **OCT)
G.lathe((CX, 0, CZ), [(0.17 * K, 1.72), (0.0, 1.76)], 'lamp', tint=(1.3, 0.6, 0.2), **OCT)
# the flame (part0): three crossed painted cards
w, h = pt.card_size('deco_flame', 96)
for i, a in enumerate((0.3, 1.35, 2.4)):
    s = (1.1, 0.95, 0.8)[i]
    F.card((CX + 0.01 * i, 1.76 + h * s / 2 - 0.02, CZ), (w * s * 1.05, h * s), 'deco_flame', mat='cards_lamp',
           normal=(math.sin(a), 0, math.cos(a)), double=True)
# ------------------------------------------------------------------ ferns at the base
fw_, fh_ = pt.card_size('fern_a', 96)
for (x, z, a) in ((0.18, 0.12, 0.3), (-0.28, -0.05, 1.4), (0.1, -0.25, 2.2)):
    B.card((x, fh_ * 0.6 / 2, z), (fw_ * 0.6, fh_ * 0.6), 'fern_a', normal=(math.sin(a), 0, math.cos(a)), double=True)
for (x, z, c) in ((-0.2, 0.25, 'deco_tuft_a'), (0.3, -0.3, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
