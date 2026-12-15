"""Campfire hangout (restaurant `hangout`, 2 x 2), painted blocky (tools/blender/STYLE.md).
Voxel original: restaurantModels.js hangout. A packed-dirt clearing, a ring of chunky stones round
crossed fire logs and embers (the flame is part0: flicker, pivot (-0.1, 0.2, -0.1)), three square
log benches (seat top 0.3: back z -0.8, left x -0.8, right x 0.7) and two stumps up front (top 0.4),
a plaid blanket, mugs, a guitar, marshmallow sticks, a s'mores box and a firewood stack.
The 'NO TPS' standing sign is a game decal."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402
from mathutils import Vector  # noqa: E402

ID, BUDGET_KB = 'hangout', 40
M = pt.Model(ID, seed=29)
B = M.obj('body')
G = M.obj('glow', cast=False)
F = M.obj('part0', pivot=(-0.1, 0.2, -0.1), cast=False)
rnd = M.rng
CX, CZ = -0.05, -0.05


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def log_bench(p0, p1, top=0.3):
    """a square-section log bench: bark sides, end grain caps, a honey seat strip on top"""
    B.beam((p0[0], top / 2 - 0.01, p0[1]), (p1[0], top / 2 - 0.01, p1[1]), 0.24, top - 0.02, 'logs', bev=0.05, ends='logend_sq_a',
           drop=('bottom',), tint=B.tint(0.06), wonk=0.005, sag=-0.01, segs=2)


# ------------------------------------------------------------------ the clearing: a ragged dirt pad
pts = []
for k in range(10):
    a = 2 * math.pi * k / 10 + rnd.uniform(-0.12, 0.12)
    r = rnd.uniform(0.6, 0.72)
    pts.append((CX + math.cos(a) * r, 0.012, CZ - math.sin(a) * r))
B.poly(pts, 'soil', tint=(1.55, 1.42, 1.25), normal=(0, 1, 0))
# ------------------------------------------------------------------ stone ring, crossed fire logs, embers
for k in range(9):
    a = 2 * math.pi * k / 9 + rnd.uniform(-0.1, 0.1)
    r = 0.36
    s = rnd.uniform(0.11, 0.15)
    B.blk((CX + math.cos(a) * r, s * 0.4, CZ + math.sin(a) * r), (s, s * 0.85, s * 0.9), 'stone', bev=0.035, drop=('ny',),
          rot=(0, -math.degrees(a) + rnd.uniform(-15, 15), 0), tint=B.tint(0.1), wonk=0.008, lean=(rnd.uniform(-0.02, 0.02), 0))
for a in (25, 115, 205, 295):
    r = math.radians(a)
    o = Vector((math.cos(r), 0, math.sin(r)))
    B.beam(tuple(Vector((CX, 0.04, CZ)) + o * 0.26), tuple(Vector((CX, 0.17, CZ)) + o * 0.02), 0.08, 0.08, 'logs', bev=0.02,
           ends='logend_sq_b', tint=B.tint(0.06))
G.box((CX, 0.05, CZ), (0.3, 0.06, 0.3), 'lamp', drop=('ny',), tint=(1.3, 0.55, 0.2))
for k in range(5):
    G.box((CX + rnd.uniform(-0.12, 0.12), 0.085, CZ + rnd.uniform(-0.12, 0.12)), (0.05, 0.03, 0.05), 'lamp', tint=(1.3, 0.9, 0.4), drop=('ny',))
# the flame (part0): three crossed painted flame cards
w, h = pt.card_size('deco_flame', 96)
for i, a in enumerate((0.2, 1.25, 2.3)):
    s = (1.0, 0.85, 0.75)[i]
    F.card((CX + 0.02 * i, 0.2 + h * s * 0.9 / 2 - 0.02, CZ - 0.02 * i), (w * s * 1.2, h * s * 0.9), 'deco_flame', mat='cards_lamp',
           normal=(math.sin(a), 0, math.cos(a)), double=True)
# ------------------------------------------------------------------ log benches round three sides, two stumps up front
log_bench((-0.62, -0.8), (0.55, -0.8))
log_bench((-0.8, -0.52), (-0.8, 0.45))
log_bench((0.7, 0.45), (0.7, -0.52))
for x in (-0.5, 0.4):
    B.lathe((x, 0, 0.6), [(0.15, 0.0), (0.15, 0.37), (0.13, 0.4)], 'logs', uv='cylY90', top_mat='wood_honey', close_top=True,
            wonk=0.004, sides=8, phase=22.5 + rnd.uniform(-8, 8))
# ------------------------------------------------------------------ blanket, mugs, guitar, marshmallow sticks, s'mores box
B.blk((-0.25, 0.31, -0.8), (0.42, 0.03, 0.28), 'plaid', bev=0.012, tint=(0.75, 0.85, 1.25), drop=('ny',))
B.blk((-0.25, 0.2, -0.665), (0.42, 0.2, 0.025), 'plaid', bev=0.008, tint=(0.75, 0.85, 1.25))  # its fold hanging over the front
for (x, y, z) in ((0.2, 0.3, -0.8), (-0.8, 0.3, 0.3)):
    B.box((x, y + 0.05, z), (0.07, 0.1, 0.07), 'beer', drop=('ny',))
    B.box((x, y + 0.11, z), (0.075, 0.025, 0.075), 'foam', drop=('ny',))
mk = B.mark()  # the guitar, leaning on the left bench
B.blk((-0.6, 0.12, -0.2), (0.05, 0.2, 0.28), 'clay', bev=0.03, tint=(1.1, 0.95, 0.8))
B.blk((-0.6, 0.27, -0.2), (0.05, 0.14, 0.2), 'clay', bev=0.03, tint=(1.1, 0.95, 0.8))
B.box((-0.574, 0.15, -0.2), (0.006, 0.06, 0.06), 'soot')
B.box((-0.6, 0.55, -0.2), (0.035, 0.46, 0.04), 'wood_deep')
B.box((-0.6, 0.8, -0.2), (0.04, 0.08, 0.06), 'soot')
B.warp(mk, lambda p: Vector((p.x + (p.y - 0.0) * -0.28, p.y, p.z)))
for (x0, z0, x1, z1) in ((0.45, 0.45, 0.2, 0.2), (-0.65, 0.45, -0.35, 0.2)):  # marshmallow sticks over the fire
    B.beam((x0, 0.2, z0), (x1, 0.5, z1), 0.02, 0.02, 'wood_dark', bev=0.0)
    B.blk((x1, 0.52, z1), (0.05, 0.05, 0.05), 'fabric_white', bev=0.012)
B.blk((0.4, 0.44, 0.6), (0.18, 0.08, 0.12), 'fabric_red', bev=0.015, rot=(0, 12, 0), drop=('ny',))
B.box((0.4, 0.485, 0.6), (0.1, 0.012, 0.07), 'duck', rot=(0, 12, 0), tint=(1.1, 0.9, 0.7))
# firewood stack, end grain out
for (x, y, zz) in ((0.66, 0.06, 0.78), (0.82, 0.06, 0.78), (0.74, 0.18, 0.79)):
    B.beam((x, y, zz - 0.2), (x, y, zz), 0.12, 0.12, 'logs', bev=0.025, ends='logend_sq_b', tint=B.tint(0.06), caps=(False, True))
# ------------------------------------------------------------------ grass round the edge
for (x, z, c) in ((-0.95, -0.95, 'deco_tuft_a'), (0.9, -0.95, 'deco_tuft_b'), (-0.95, 0.85, 'deco_tuft_b'), (0.05, 0.92, 'deco_tuft_a'),
                  (0.92, 0.3, 'deco_tuft_a'), (-0.2, -0.98, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.25), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.4, ao_rays=20, ao_strength=0.5, base_dark=0.9, base_h=0.25, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
