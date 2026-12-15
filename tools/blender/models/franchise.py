"""Franchise statue (restaurant facility `franchise`, 2 x 2), painted blocky (tools/blender/STYLE.md).
Voxel original: facilityModels.js franchise. Solid-gold Reynard (top hat, monocle on a chain, bow
tie, money bag with an engraved $, paw on his hip, a big bushy tail with a pale tip) on a two-step
marble pedestal with a fluted column and cap (top y 0.7), the brass REYNARD plaque on its front
(z 0.75), a red carpet up the steps, velvet ropes on brass posts round the sides and back, coins
tossed on the steps, a bouquet. Five glints: anim0..anim4 (see tipjar.py)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'franchise', 40
pt.MATS.setdefault('deco_gold', ('metal', 'lit', 0xf0c050))
M = pt.Model(ID, seed=51)
B = M.obj('body')
rnd = M.rng
VF = 0.05
fw = lambda x, y, z: ((x + 0.5) * VF, (y + 0.5) * VF, (z + 0.5) * VF)
FUR, CRM, COAT, HAT, DET = (1.1, 1.05, 0.95), (1.22, 1.18, 1.02), (1.0, 0.97, 0.9), (0.8, 0.72, 0.6), (0.55, 0.46, 0.36)
MAR, MAR_D = (1.04, 1.03, 1.02), (0.88, 0.86, 0.88)


def gold(c, s, t, **kw):
    kw.setdefault('bev', min(s) * 0.2)
    B.blk(c, s, 'deco_gold', tint=t, **kw)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ the marble pedestal: two steps, a fluted column, a cap
B.blk((0, 0.05, 0), (2.0, 0.1, 2.0), 'enamel', bev=0.03, drop=('ny',), tint=MAR_D, wonk=0.004)
B.blk((0, 0.15, 0), (1.8, 0.1, 1.8), 'enamel', bev=0.03, drop=('ny',), tint=MAR, wonk=0.004)
B.blk((0, 0.4, 0), (1.4, 0.4, 1.4), 'enamel', bev=0.04, axis='y', drop=('ny',), tint=MAR, wonk=0.004)
for k in range(5):  # fluting on the four faces
    o = -0.48 + k * 0.24
    for (x, z, ry) in ((o, 0.701, 0), (o, -0.701, 0), (0.701, o, 90), (-0.701, o, 90)):
        B.box((x, 0.42, z), (0.05, 0.3, 0.012), 'trim_shade', rot=(0, ry, 0), tint=MAR_D)
B.blk((0, 0.65, 0), (1.6, 0.1, 1.6), 'enamel', bev=0.03, tint=MAR, wonk=0.004)
B.box((0, 0.425, 0.725), (1.5, 0.35, 0.05), 'brass', drop=('nz',), tint=(0.85, 0.75, 0.55))  # plaque backing
w, h = pt.card_size('deco_plaque_reynard', 96)
B.card((0, 0.425, 0.752), (1.44, 1.44 * h / w), 'deco_plaque_reynard', normal=(0, 0, 1))
# red carpet down the front steps
B.box((0, 0.204, 0.8), (0.6, 0.008, 0.2), 'fabric_red', drop=('ny',), tint=(0.95, 0.95, 0.95))
B.box((0, 0.15, 0.9), (0.6, 0.1, 0.008), 'fabric_red', drop=('nz',), tint=(0.85, 0.85, 0.85))
B.box((0, 0.104, 0.95), (0.6, 0.008, 0.1), 'fabric_red', drop=('ny',))
for x in (-0.31, 0.31):
    B.box((x, 0.205, 0.85), (0.025, 0.01, 0.3), 'duck', drop=('ny',))
# velvet ropes on brass posts round the sides and back
POST = ((-0.85, -0.85), (0.85, -0.85), (-0.85, 0.85), (0.85, 0.85))
for (x, z) in POST:
    B.box((x, 0.35, z), (0.05, 0.3, 0.05), 'brass', drop=('ny',))
    B.blk((x, 0.53, z), (0.08, 0.07, 0.08), 'brass', bev=0.02, tint=(1.15, 1.1, 0.95))
for (a, b) in ((POST[0], POST[1]), (POST[0], POST[2]), (POST[1], POST[3])):
    B.beam((a[0], 0.45, a[1]), (b[0], 0.45, b[1]), 0.035, 0.035, 'velvet', bev=0.0, sag=0.1, segs=4)
# ------------------------------------------------------------------ the statue: solid gold Reynard
Y = 0.7
for x in (-0.17, 0.15):  # feet, legs
    gold((x, Y + 0.05, 0.05), (0.16, 0.1, 0.26), COAT, drop=('ny',))
    gold((x, Y + 0.18, 0.02), (0.12, 0.18, 0.12), FUR, axis='y', drop=('ny',))
gold((-0.15, Y + 0.38, -0.21), (0.1, 0.3, 0.04), HAT)  # coat tails
gold((0.13, Y + 0.38, -0.21), (0.1, 0.3, 0.04), HAT)
gold((0, Y + 0.52, -0.02), (0.5, 0.56, 0.4), COAT, bev=0.07, axis='y', wonk=0.004)  # the coat
gold((0, Y + 0.5, 0.19), (0.34, 0.32, 0.06), CRM, bev=0.03)  # waistcoat belly
for y in (Y + 0.45, Y + 0.55):
    B.box((0, y, 0.225), (0.04, 0.04, 0.02), 'deco_gold', tint=DET)
for dx in (-0.08, 0.08):  # the bow tie
    gold((dx, Y + 0.73, 0.2), (0.12, 0.09, 0.05), DET, rot=(0, 0, 12 if dx > 0 else -12))
gold((0, Y + 0.73, 0.23), (0.06, 0.06, 0.05), HAT)
HY = Y + 1.08
gold((0, HY, -0.02), (0.66, 0.56, 0.58), FUR, bev=0.09, wonk=0.005)  # head
gold((0, HY - 0.17, 0.22), (0.56, 0.2, 0.16), CRM, bev=0.05)  # cream cheeks
gold((0, HY - 0.15, 0.38), (0.3, 0.18, 0.2), CRM, bev=0.05)  # muzzle
gold((0, HY - 0.08, 0.49), (0.1, 0.08, 0.06), DET, bev=0.02)  # nose
for sx in (-1, 1):
    gold((sx * 0.37, HY - 0.16, 0.1), (0.1, 0.14, 0.14), CRM, rot=(0, 0, sx * -20))  # cheek tufts
    B.box((sx * 0.18, HY + 0.04, 0.27), (0.07, 0.11, 0.03), 'deco_gold', tint=DET)  # eyes
    B.box((sx * 0.18 - 0.015, HY + 0.08, 0.285), (0.025, 0.025, 0.01), 'deco_gold', tint=CRM)
    for k, (w, hh, d, t) in enumerate(((0.2, 0.16, 0.14, FUR), (0.14, 0.12, 0.1, FUR), (0.07, 0.1, 0.07, DET))):  # ears
        gold((sx * (0.32 + k * 0.05), HY + 0.27 + k * 0.12, -0.08), (w, hh, d), t, bev=0.025)
B.box((0.18, HY + 0.13, 0.27), (0.14, 0.03, 0.03), 'deco_gold', tint=HAT, rot=(0, 0, -10))  # smug brow
# monocle over his right eye, its chain to the waistcoat
for (dx, dy, sx, sy) in ((0, 0.11, 0.2, 0.03), (0, -0.11, 0.2, 0.03), (0.1, 0, 0.03, 0.2), (-0.1, 0, 0.03, 0.2)):
    B.box((-0.18 + dx, HY + 0.04 + dy, 0.3), (sx, sy, 0.03), 'deco_gold', tint=CRM)
B.beam((-0.26, HY - 0.06, 0.3), (-0.12, Y + 0.62, 0.23), 0.02, 0.02, 'deco_gold', bev=0.0, tint=HAT)
# top hat: brim, dark band, crown, flared lip
gold((0, HY + 0.31, -0.03), (0.58, 0.05, 0.5), HAT, bev=0.02)
gold((0, HY + 0.38, -0.04), (0.42, 0.1, 0.38), DET, bev=0.02)
gold((0, HY + 0.53, -0.04), (0.4, 0.22, 0.36), HAT, bev=0.03, axis='y')
gold((0, HY + 0.65, -0.04), (0.46, 0.04, 0.42), HAT, bev=0.015)
# right arm out to the money bag; left paw on the hip
B.beam((-0.22, Y + 0.7, 0.0), (-0.47, Y + 0.6, 0.06), 0.11, 0.11, 'deco_gold', bev=0.025, tint=COAT)
gold((-0.5, Y + 0.6, 0.06), (0.12, 0.12, 0.13), FUR)
gold((-0.62, Y + 0.28, 0.12), (0.34, 0.4, 0.3), COAT, bev=0.09, axis='y', wonk=0.005)  # money bag
gold((-0.62, Y + 0.51, 0.12), (0.18, 0.06, 0.14), DET)
gold((-0.62, Y + 0.57, 0.12), (0.24, 0.08, 0.18), COAT)
dw, dh = pt.card_size('deco_dollar', 96)
B.card((-0.62, Y + 0.28, 0.272), (dw * 1.5, dh * 1.5), 'deco_dollar', normal=(0, 0, 1))
B.beam((0.22, Y + 0.7, 0.0), (0.36, Y + 0.55, 0.0), 0.11, 0.11, 'deco_gold', bev=0.025, tint=COAT)
B.beam((0.36, Y + 0.55, 0.0), (0.26, Y + 0.42, 0.12), 0.1, 0.1, 'deco_gold', bev=0.025, tint=COAT)
gold((0.25, Y + 0.41, 0.14), (0.12, 0.12, 0.1), FUR)
# the big bushy tail curling round his left side, a pale tip
TAIL = [(0.13, 0.22, -0.28, 0.24), (0.3, 0.3, -0.27, 0.27), (0.43, 0.44, -0.18, 0.28), (0.52, 0.62, -0.06, 0.26), (0.56, 0.8, 0.05, 0.22),
        (0.56, 0.95, 0.1, 0.17)]
for i, (x, y, z, s) in enumerate(TAIL):
    gold((x, Y + y, z), (s, s * 0.9, s), CRM if i == len(TAIL) - 1 else FUR, bev=s * 0.25, rot=(0, -30 * i, 10 * i), wonk=0.005)
# ------------------------------------------------------------------ coins on the steps, a bouquet
for (x, z, n) in ((-0.6, 0.85, 1), (0.47, 0.88, 2), (0.67, 0.78, 1), (-0.78, 0.88, 2), (-0.4, 0.82, 1)):
    for i in range(n):
        B.box((x, 0.212 + i * 0.024, z), (0.09, 0.022, 0.09), 'brass', rot=(0, rnd.uniform(0, 40), 0), drop=('ny',), tint=B.tint(0.08))
B.box((0.6, 0.23, 0.73), (0.1, 0.05, 0.1), 'leaf_dark', drop=('ny',))
for (dx, dz, m) in ((-0.03, -0.02, 'fabric_red'), (0.03, 0.03, 'fabric_pink'), (0.03, -0.03, 'fabric_white'), (-0.03, 0.03, 'duck')):
    B.box((0.6 + dx, 0.28, 0.73 + dz), (0.05, 0.05, 0.05), m)
for (x, z, c) in ((-1.0, 0.95, 'deco_tuft_a'), (0.98, 0.95, 'deco_tuft_b'), (-0.98, -0.98, 'deco_tuft_b'), (0.95, -0.95, 'deco_tuft_a')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))
for k, (x, y, z, big) in enumerate(((-4, 53, 2, True), (-6, 38, 7, False), (-15, 22, 6, False), (12, 32, 2, False), (13, 15, 15, False))):
    S = M.obj('anim%d' % k, pivot=fw(x, y, z), cast=False)
    sw, sh = pt.card_size('deco_sparkle', 96)
    s = 1.5 if big else 1.0
    for a in (0.0, math.pi / 2):
        S.card(fw(x, y, z), (sw * s, sh * s), 'deco_sparkle', mat='cards_lamp', normal=(math.sin(a), 0, math.cos(a)), double=True)

M.bake_opts = dict(ao_dist=0.4, ao_rays=24, ao_strength=0.5, base_dark=0.9, base_h=0.3, top_light=0.1)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
