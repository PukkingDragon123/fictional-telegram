"""Hammock (restaurant `hammock`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: restaurantModels.js hammock. Two square bark posts (x -0.5 / 0.4, front face z -0.05:
the 'tag:zzz' decal hangs on the left one) with log-end caps; the striped hammock is part0
(sway about x, pivot (-0.1, 1.1, -0.1)): a sagging cloth in red, yellow, teal and cream stripes on
spreader ropes, a pillow and an open book. Flip-flops and a lemonade below. Seat: lie, y 0.7."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'hammock', 15
pt.MATS.setdefault('deco_teal', ('trim', 'lit', 0x3ab0a0))
pt.MATS.setdefault('deco_rope', ('trim', 'lit', 0xd8c090))
M = pt.Model(ID, seed=31)
B = M.obj('body')
H = M.obj('part0', pivot=(-0.1, 1.1, -0.1))
rnd = M.rng


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ the posts: square bark logs, end-grain tops, a hook each
for x, ln in ((-0.5, (0.012, -0.008)), (0.4, (-0.014, 0.006))):
    B.blk((x, 0.66, -0.11), (0.12, 1.32, 0.12), 'logs', bev=0.025, axis='y', ends='logend_sq_a', drop=('ny',), tint=B.tint(0.06), lean=ln,
          uv_rot90=True)
    B.box((x + (0.07 if x < 0 else -0.07), 1.12, -0.11), (0.03, 0.03, 0.03), 'iron')
    for dz in (-0.12, 0.1):
        B.blk((x + rnd.uniform(-0.04, 0.04), 0.03, -0.11 + dz), (0.1, 0.06, 0.09), 'stone', bev=0.02, drop=('ny',), tint=B.tint(0.08))
# ------------------------------------------------------------------ the hammock (part0): a sagging striped cloth on ropes
STR = ['fabric_red', 'duck', 'deco_teal', 'enamel']
XS = [-0.32 + 0.53 * i / 6 for i in range(7)]


def sag(x):
    u = (x + 0.32) / 0.53
    return 1.0 - math.sin(u * math.pi) * 0.42


ZS = [-0.32, -0.2, -0.08, 0.04, 0.14]
for j in range(4):
    for i in range(6):
        xa, xb = XS[i], XS[i + 1]
        za, zb = ZS[j], ZS[j + 1]
        lift = lambda z: 0.035 if z in (ZS[0], ZS[-1]) else 0.0  # the edges curl up a little
        q = [(xa, sag(xa) + lift(za), za), (xa, sag(xa) + lift(zb), zb), (xb, sag(xb) + lift(zb), zb), (xb, sag(xb) + lift(za), za)]
        H.quad(q, STR[j], uv=[(0, 0), (1, 0), (1, 1), (0, 1)], double=True, tint=H.tint(0.03))
for xe, xp in ((-0.32, -0.44), (0.21, 0.34)):  # spreader bars, ropes to the hooks
    H.box((xe, sag(xe) + 0.04, -0.09), (0.03, 0.03, 0.5), 'wood_dark')
    for ze in (-0.32, -0.09, 0.14):
        H.beam((xe, sag(xe) + 0.04, ze), (xp, 1.12, -0.11), 0.014, 0.014, 'deco_rope', bev=0.0)
H.blk((-0.25, sag(-0.25) + 0.05, -0.09), (0.12, 0.07, 0.24), 'fabric_white', bev=0.03, tint=(1, 1, 1))  # pillow
H.box((0.1, sag(0.1) + 0.02, -0.09), (0.12, 0.025, 0.15), 'navy', rot=(0, 0, -8))  # the open book
H.box((0.1, sag(0.1) + 0.037, -0.09), (0.11, 0.012, 0.14), 'paper', rot=(0, 0, -8))
# ------------------------------------------------------------------ below: flip-flops, a lemonade
for x in (-0.16, -0.02):
    B.box((x, 0.006, 0.32), (0.07, 0.012, 0.14), 'fabric_blue', rot=(0, rnd.uniform(-15, 15), 0), tint=(0.6, 0.95, 1.0))
B.box((0.2, 0.06, 0.22), (0.06, 0.12, 0.06), 'duck', drop=('ny',), tint=(1.05, 1.05, 0.85))
B.box((0.2, 0.125, 0.22), (0.065, 0.02, 0.065), 'fabric_white', drop=('ny',))
for (x, z, c) in ((-0.42, 0.06, 'deco_tuft_a'), (0.38, 0.08, 'deco_tuft_b'), (-0.5, -0.3, 'deco_tuft_b'), (0.42, -0.3, 'deco_tuft_a'),
                  (0.1, 0.38, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.2), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
