"""Campfire (decor `campfire`, decorModels.js campfire, 1 x 1), painted blocky (tools/blender/STYLE.md).
A dark ash bed in a ring of chunky stones (r 0.33 round (-0.05, -0.05)), four logs in a teepee, glowing
embers ('glow'), the flame on 'part0' (flicker, pivot (-0.1, 0.2, -0.1)): crossed painted flame cards.
Two marshmallow sticks lean in over the fire (one toasted golden), a seat stump with a blue enamel cup."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402
from mathutils import Vector  # noqa: E402

ID, BUDGET_KB = 'campfire', 15
M = pt.Model(ID, seed=81)
B = M.obj('body')
G = M.obj('glow', cast=False)
F = M.obj('part0', pivot=(-0.1, 0.2, -0.1), cast=False)
rnd = M.rng
CX, CZ = -0.05, -0.05
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ ash bed + stone ring
B.lathe((CX, 0, CZ), [(0.27 * K, 0.0), (0.26 * K, 0.025), (0.2 * K, 0.035)], 'soot', close_top=True, tint=(1.3, 1.25, 1.2), **OCT)
for k in range(11):
    a = 2 * math.pi * k / 11 + rnd.uniform(-0.08, 0.08)
    r = 0.34
    s = rnd.uniform(0.11, 0.14)
    B.blk((CX + math.cos(a) * r, s * 0.42, CZ + math.sin(a) * r), (s, s * 0.85, s * 0.9), 'stone', bev=0.03, drop=('ny',),
          rot=(0, -math.degrees(a) + rnd.uniform(-15, 15), 0), tint=B.tint(0.1), wonk=0.008)
# ------------------------------------------------------------------ teepee logs + embers
for a in (20, 110, 200, 290):
    t = math.radians(a)
    o = Vector((math.cos(t), 0, math.sin(t)))
    B.beam(tuple(Vector((CX, 0.04, CZ)) + o * 0.25), tuple(Vector((CX, 0.36, CZ)) + o * 0.03), 0.07, 0.07, 'logs', bev=0.018,
           ends='logend_sq_b', tint=B.tint(0.06))
G.box((CX, 0.05, CZ), (0.28, 0.05, 0.28), 'lamp', drop=('ny',), tint=(1.3, 0.55, 0.2))
for k in range(5):
    G.box((CX + rnd.uniform(-0.11, 0.11), 0.08, CZ + rnd.uniform(-0.11, 0.11)), (0.045, 0.03, 0.045), 'lamp', tint=(1.3, 0.9, 0.4), drop=('ny',))
# ------------------------------------------------------------------ the flame (part0): three crossed flame cards
w, h = pt.card_size('deco_flame', 96)
for i, a in enumerate((0.2, 1.25, 2.3)):
    s = (1.0, 0.85, 0.75)[i]
    F.card((CX + 0.015 * i, 0.17 + h * s * 0.95 / 2, CZ - 0.015 * i), (w * s * 1.15, h * s * 0.95), 'deco_flame', mat='cards_lamp',
           normal=(math.sin(a), 0, math.cos(a)), double=True)
# ------------------------------------------------------------------ marshmallow sticks
for (p0, p1, toast) in (((0.42, 0.06, 0.34), (0.06, 0.6, 0.1), True), ((-0.5, 0.06, 0.32), (-0.16, 0.62, 0.1), False)):
    B.beam(p0, p1, 0.02, 0.02, mat='wood', bev=0.004, tint=(0.9, 0.75, 0.6))
    d = (Vector(p1) - Vector(p0)).normalized()
    for k, c in enumerate(((1.0, 0.72, 0.45) if toast else (1.05, 1.05, 1.05), (1.05, 1.05, 1.05))):
        q = Vector(p1) - d * (0.035 + k * 0.06)
        B.blk(tuple(q), (0.05, 0.05, 0.05), 'enamel', bev=0.014, rot=(0, 30, 0), tint=c)
# ------------------------------------------------------------------ the seat stump with a cup
B.lathe((0.3, 0, -0.32), [(0.12 * K, 0.0), (0.12 * K, 0.18), (0.11 * K, 0.2)], 'logs', uv='cylY90', top_mat='wood_honey',
        close_top=True, wonk=0.004, **OCT)
B.lathe((0.3, 0.2, -0.32), [(0.03 * K, 0.0), (0.034 * K, 0.07)], 'fabric_blue', close_top=True, top_mat='wood_deep',
        tint=(0.75, 0.85, 1.05), **OCT)
B.box((0.338, 0.24, -0.32), (0.018, 0.035, 0.012), 'fabric_blue', drop=('nx',), tint=(0.75, 0.85, 1.05))
for (x, z, c) in ((-0.42, -0.4, 'deco_tuft_a'), (0.42, 0.1, 'deco_tuft_b'), (-0.1, 0.44, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
