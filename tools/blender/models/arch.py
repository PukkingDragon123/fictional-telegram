"""Flower arch (decor `arch`, decorModels.js arch, 1 x 1), painted blocky (tools/blender/STYLE.md).
Two white lattice posts (x -0.4 / 0.3, z -0.15..0.05) joined by a half-octagon arch (top ~y 1.66), all
smothered in climbing roses (the deco_roses vine card plus chunky 3D blooms), vine tendrils drooping
from the arch, twine for the 'sign:photo' decal that hangs in front (z 0.19), stepping stones through."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'arch', 15
pt.MATS.setdefault('deco_lattice', ('trim', 'lit', 0xf2eee2))
M = pt.Model(ID, seed=79)
B = M.obj('body')
rnd = M.rng
ZR = (-0.12, 0.02)  # the two rails / uprights of each post
ACX, ACY, AR = -0.05, 1.3, 0.35
LAT = 'deco_lattice'
ROSE = ['fabric_red', 'fabric_pink', 'fabric_red', 'fabric_pink']


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def rose(x, y, z, s=1.0):
    B.box((x, y, z), (0.055 * s, 0.05 * s, 0.05 * s), rnd.choice(ROSE), rot=(rnd.uniform(-20, 20), 45, rnd.uniform(-20, 20)),
          tint=(1.05, 1.0, 1.0))
    B.box((x + 0.03 * s, y - 0.025 * s, z - 0.01), (0.05 * s, 0.015 * s, 0.03 * s), 'leaf', rot=(0, rnd.uniform(0, 90), 25),
          tint=B.tint(0.08))


# ------------------------------------------------------------------ posts: two uprights each, rungs between
for x in (-0.4, 0.3):
    for z in ZR:
        B.blk((x, 0.665, z), (0.05, 1.33, 0.05), LAT, bev=0.01, axis='y', drop=('ny',), tint=(1, 1, 1))
    for y in (0.15, 0.55, 0.95):
        B.box((x, y, sum(ZR) / 2), (0.035, 0.035, 0.1), LAT, tint=(0.95, 0.95, 0.93))
    for z in (-0.25, 0.15):  # stone footings
        B.box((x, 0.03, z), (0.1, 0.06, 0.09), 'stone', rot=(0, rnd.uniform(-20, 20), 0), drop=('ny',), tint=B.tint(0.06))
# ------------------------------------------------------------------ the arch: 8 segments of a half octagon on both rails
pts = [(ACX + math.cos(math.radians(a)) * AR, ACY + math.sin(math.radians(a)) * AR * 1.0) for a in (0, 22.5, 45, 67.5, 90, 112.5, 135, 157.5, 180)]
pts[0] = (0.3, ACY)
pts[-1] = (-0.4, ACY)
for i in range(8):  # one chunky band (both rails in one) per segment
    (x0, y0), (x1, y1) = pts[i], pts[i + 1]
    B.beam((x0, y0, sum(ZR) / 2), (x1, y1, sum(ZR) / 2), 0.05, 0.19, mat=LAT, bev=0.012, up=(0, 0, 1))
B.blk((ACX, ACY + AR + 0.04, sum(ZR) / 2), (0.05, 0.05, 0.2), LAT, bev=0.012)  # keystone
# ------------------------------------------------------------------ climbing roses: vine cards up the posts and over the arch
w, h = pt.card_size('deco_roses', 96)
ZF, ZK = ZR[1] + 0.05, ZR[0] - 0.05  # vine planes just in front of / behind the trellis (single sided, facing out)
for x in (-0.4, 0.3):
    for (y, f) in ((h * 0.5, False), (h * 1.42, True)):
        B.card((x, y, ZF), (w * 0.95, h), 'deco_roses', normal=(0, 0, 1), flip_u=f)
        B.card((x, y + 0.06, ZK), (w * 0.95, h), 'deco_roses', normal=(0, 0, -1), flip_u=not f)
    xo = x + (-0.06 if x < 0 else 0.06)
    B.card((xo, h * 0.85, -0.05), (w * 0.8, h * 1.1), 'deco_roses', normal=(-1 if x < 0 else 1, 0, 0))
for k, a in enumerate((20, 62, 118, 160)):
    t = math.radians(a)
    cx, cy = ACX + math.cos(t) * (AR + 0.02), ACY + math.sin(t) * (AR + 0.02)
    up = (-math.sin(t), math.cos(t), 0) if a < 90 else (math.sin(t), -math.cos(t), 0)
    B.card((cx, cy, ZF), (w * 0.9, h * 0.5), 'deco_roses', normal=(0, 0, 1), up=up, flip_u=bool(k % 2))
    B.card((cx, cy, ZK), (w * 0.9, h * 0.5), 'deco_roses', normal=(0, 0, -1), up=up, flip_u=not k % 2)
for (x, y) in ((-0.4, 0.35), (0.3, 0.6), (-0.4, 0.95), (0.3, 1.15), (-0.3, 1.55), (0.08, 1.65), (0.26, 1.48)):
    rose(x + rnd.uniform(-0.02, 0.02), y, 0.06, rnd.uniform(0.9, 1.2))
# drooping tendrils (behind the sign)
for x in (-0.3, -0.12, 0.08, 0.22):
    y0 = ACY + math.sqrt(max(0.0, AR * AR - (x - ACX) ** 2)) - 0.02
    n = rnd.randint(2, 4)
    B.box((x, y0 - n * 0.035, 0.04), (0.012, n * 0.07, 0.012), 'leaf_dark')
    for k in range(n):
        B.box((x + (0.018 if k % 2 else -0.018), y0 - 0.04 - k * 0.06, 0.045), (0.035, 0.022, 0.02), 'leaf',
              rot=(0, 0, 30 if k % 2 else -30), tint=B.tint(0.08))
# twine for the photo sign (decal 0.5 x 0.4, hanging at y 1.35, z 0.19)
for x in (-0.27, 0.17):
    B.beam((x, 1.545, 0.19), (x, 1.6, 0.04), 0.008, 0.008, mat='wood_deep', bev=0.002)
# ------------------------------------------------------------------ stepping stones + grass
for (z, r) in ((-0.4, 10), (0.2, -25), (0.4, 40)):
    B.box((-0.1, 0.015, z), (0.15, 0.03, 0.12), 'stone', rot=(0, r, 0), drop=('ny',), tint=B.tint(0.08))
for (x, z, c) in ((-0.46, 0.36, 'deco_tuft_a'), (0.4, 0.36, 'deco_tuft_b'), (0.42, -0.42, 'deco_tuft_b'), (-0.46, -0.42, 'deco_tuft_a')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
