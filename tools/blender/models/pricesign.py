"""Price board (restaurant facility `pricesign`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: facilityModels.js pricesign. A tall A-frame chalkboard (hinge cap y 1.4): the front
leaf carries the chalk art card (two fat yellow $ and a chart that only goes up), the back leaf is
plain chalk; honey rails, a rope stay, a chalk tray with chalk and a felt eraser, a gold coin badge
on the cap, coin stacks at its feet. Glints: anim0, anim1 (see tipjar.py)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'pricesign', 15
pt.MATS.setdefault('deco_rope', ('trim', 'lit', 0xd8c090))
M = pt.Model(ID, seed=43)
B = M.obj('body')
rnd = M.rng
VF = 0.05
fw = lambda x, y, z: ((x + 0.5) * VF, (y + 0.5) * VF, (z + 0.5) * VF)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def glints(spots):
    for k, (x, y, z, big) in enumerate(spots):
        S = M.obj('anim%d' % k, pivot=fw(x, y, z), cast=False)
        w, h = pt.card_size('deco_sparkle', 96)
        for a in (0.0, math.pi / 2):
            S.card(fw(x, y, z), (w, h), 'deco_sparkle', mat='cards_lamp', normal=(math.sin(a), 0, math.cos(a)), double=True)


def coins(x, z, n, y=0.0):
    for i in range(n):
        B.box((x + rnd.uniform(-0.008, 0.008), y + 0.012 + i * 0.024, z), (0.09, 0.022, 0.09), 'brass' if i % 3 != 2 else 'chrome',
              rot=(0, rnd.uniform(0, 40), 0), drop=('ny',), tint=B.tint(0.08))


H, D = 1.4, 0.06
A = math.atan(0.25 / 1.4)  # both leaves lean in by the same angle (front z 0.25 at the foot, 0 at the top)


def leaf(sgn, z_foot):
    """one leaf: outer face from (y 0, z z_foot) leaning in to the cap; sgn +1 front, -1 back"""
    rx = -math.degrees(A) * sgn
    zc = lambda y: z_foot - sgn * y * math.tan(A) - sgn * D / 2
    B.blk((0, 0.8, zc(0.8)), (0.62, 1.0, D - 0.01), 'chalk', bev=0.0, axis='y', rot=(rx, 0, 0), tint=(1, 1, 1))
    for x in (-0.35, 0.35):  # side rails: legs to the ground
        B.blk((x, H / 2, zc(H / 2)), (0.1, H, D + 0.01), 'wood_honey', bev=0.02, axis='y', rot=(rx, 0, 0), drop=('ny',),
              tint=B.tint(0.05, (0.98, 0.9, 0.8)))
    for y in (0.28, 1.33):
        B.blk((0, y, zc(y)), (0.62, 0.07, D + 0.01), 'wood_honey', bev=0.016, rot=(rx, 0, 0), tint=B.tint(0.05, (0.98, 0.9, 0.8)))
    return zc


zf = leaf(1, 0.25)
leaf(-1, -0.3)
w, h = pt.card_size('deco_price_chalk', 96)
yc = 0.8
B.card((0, yc, zf(yc) + D / 2 + 0.004), (w, h), 'deco_price_chalk', normal=(0, math.sin(A), math.cos(A)))
B.blk((0, H + 0.03, -0.025), (0.84, 0.07, 0.16), 'wood_honey', bev=0.025, tint=(1.0, 0.9, 0.78))  # hinge cap
B.blk((0, H + 0.1, -0.025), (0.1, 0.1, 0.035), 'brass', bev=0.02, tint=(1.15, 1.08, 0.9))  # the gold coin badge
for x in (-0.35, 0.35):  # rope stays between the legs
    B.beam((x, 0.17, 0.2), (x, 0.17, -0.26), 0.02, 0.02, 'deco_rope', bev=0.0, sag=0.02, segs=2)
B.blk((0, 0.27, zf(0.27) + 0.07), (0.62, 0.035, 0.08), 'wood_honey', bev=0.01, tint=(0.95, 0.85, 0.74))  # chalk tray
B.box((-0.17, 0.3, zf(0.27) + 0.07), (0.08, 0.022, 0.022), 'fabric_white', rot=(0, 10, 0))
B.box((-0.05, 0.3, zf(0.27) + 0.07), (0.06, 0.022, 0.022), 'duck', rot=(0, -8, 0))
B.blk((0.15, 0.31, zf(0.27) + 0.07), (0.14, 0.05, 0.06), 'wood_deep', bev=0.012)
B.box((0.15, 0.34, zf(0.27) + 0.07), (0.14, 0.015, 0.06), 'plaid', tint=(0.6, 0.55, 0.5))
coins(0.28, 0.38, 4)
coins(0.18, 0.43, 1)
coins(-0.33, 0.33, 2)
for (x, z, c) in ((-0.44, 0.35, 'deco_tuft_a'), (0.44, -0.4, 'deco_tuft_b'), (-0.42, -0.4, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))
glints([(5, 5, 9, False), (-4, 25, 1, False)])

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
