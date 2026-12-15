"""Fire pit (weather `firepit`, weatherModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
An ash bed ringed by eleven chunky stones (r 0.38), a teepee of four bark logs with a log lying across,
glowing embers (the 'glow' node) and a big flickering fire (anim0, the voxel's 'flicker' part, which
the game hides when the pit runs out of wood: root.userData.flames)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402
from mathutils import Vector  # noqa: E402  (after pt: bpy brings mathutils)

ID, BUDGET_KB = 'firepit', 15
M = pt.Model(ID, seed=121)
B = M.obj('body')
G = M.obj('glow', cast=False)
F = M.obj('anim0', pivot=(0.025, 0.1, 0.025), cast=False)
rnd = M.rng
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ the ash bed and the stone ring
B.lathe((0, 0, 0), [(0.32 * K, 0.0), (0.3 * K, 0.025), (0.24 * K, 0.035)], 'soot', close_top=True, tint=(1.35, 1.3, 1.3), **OCT)
for k in range(11):
    a = 2 * math.pi * k / 11 + rnd.uniform(-0.08, 0.08)
    s = rnd.uniform(0.17, 0.21)
    B.blk((math.cos(a) * 0.39, s * 0.4, math.sin(a) * 0.39), (s, s * 0.78, s * 0.85), 'stone', bev=0.045, drop=('ny',),
          rot=(0, -math.degrees(a) + rnd.uniform(-15, 15), 0), tint=B.tint(0.1), wonk=0.01)
# ------------------------------------------------------------------ the log teepee + a log lying across
for i in range(4):
    t = 2 * math.pi * i / 4 + 0.6
    o = Vector((math.cos(t), 0, math.sin(t)))
    B.beam(tuple(Vector((0.025, 0.04, 0.025)) + o * 0.27), tuple(Vector((0.025, 0.48, 0.025)) + o * 0.03), 0.075, 0.075, 'logs', bev=0.018,
           ends='logend_sq_b', tint=B.tint(0.06))
B.beam((-0.16, 0.06, -0.02), (0.15, 0.06, 0.03), 0.08, 0.08, 'logs', bev=0.018, ends='logend_sq_a', tint=(1, 1, 1))
# ------------------------------------------------------------------ embers (glow)
G.box((0.0, 0.045, 0.0), (0.34, 0.03, 0.34), 'lamp', drop=('ny',), tint=(1.3, 0.5, 0.18), rot=(0, 22.5, 0))
for k in range(7):
    a, r = rnd.uniform(0, math.tau), rnd.uniform(0.03, 0.17)
    G.box((math.cos(a) * r, 0.07, math.sin(a) * r), (0.045, 0.03, 0.045), 'lamp', tint=((1.3, 0.55, 0.2), (1.3, 0.85, 0.35), (1.2, 0.35, 0.15))[k % 3],
          drop=('ny',))
# ------------------------------------------------------------------ the fire (anim0): four crossed flame cards, tallest in the middle
w, h = pt.card_size('deco_flame', 96)
for i, a in enumerate((0.2, 1.0, 1.8, 2.6)):
    s = (1.45, 1.25, 1.1, 1.3)[i]
    F.card((0.025 + 0.02 * math.cos(a * 3), 0.1 + h * s / 2, 0.025 + 0.02 * math.sin(a * 3)), (w * s * 1.25, h * s), 'deco_flame', mat='cards_lamp',
           normal=(math.sin(a), 0, math.cos(a)), double=True)
for (x, z, c) in ((-0.46, -0.44, 'deco_tuft_a'), (0.46, 0.2, 'deco_tuft_b'), (-0.2, 0.47, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
