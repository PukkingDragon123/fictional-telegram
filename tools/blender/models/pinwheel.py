"""Pinwheel (decor `pinwheel`, decorModels.js pinwheel, 1 x 1), painted blocky
(tools/blender/STYLE.md). A red / white candy-striped stick (x 0, up to y 1.3) pushed into a grass tuft,
a brass axle, and the wheel on 'part0' (pivot (0, 1.35, 0.2), spins about z): four curled
triangular blades in red, yellow, blue and green round an octagon hub with a gold pin."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402
from mathutils import Vector  # noqa: E402

ID, BUDGET_KB = 'pinwheel', 15
pt.MATS.setdefault('deco_pw_yel', ('trim', 'lit', 0xf2c230))
pt.MATS.setdefault('deco_pw_blue', ('trim', 'lit', 0x4a8ae0))
pt.MATS.setdefault('deco_pw_green', ('trim', 'lit', 0x5ac06a))
M = pt.Model(ID, seed=75)
B = M.obj('body')
PX, PY, PZ = 0.0, 1.35, 0.2
W = M.obj('part0', pivot=(PX, PY, PZ))
rnd = M.rng


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ striped stick
n = 7
for k in range(n):
    y0 = k * (1.36 / n)
    B.blk((0, y0 + 1.36 / n / 2, 0), (0.06, 1.36 / n + 0.002, 0.06), 'fabric_red' if k % 2 == 0 else 'enamel', bev=0.01,
          axis='y', drop=(('ny',) if k == 0 else ()), tint=(1, 1, 1))
B.blk((0, 1.35, 0.02), (0.075, 0.075, 0.075), 'enamel', bev=0.015, tint=(1, 1, 1))
B.blk((0, 1.35, 0.1), (0.025, 0.025, 0.16), 'brass', bev=0.006, axis='z')  # axle
# ------------------------------------------------------------------ the wheel (part0): blades in the x / y plane at z 0.2
COLS = ['fabric_red', 'deco_pw_yel', 'deco_pw_blue', 'deco_pw_green']
L = 0.46
for b in range(4):
    a = math.radians(90 * b + 12)
    c, s = math.cos(a), math.sin(a)

    def P(u, v, z=PZ):
        return (PX + u * c - v * s, PY + u * s + v * c, z)
    # main blade: from the hub out along u, its leading edge flat, trailing edge to the tip
    W.poly([P(0.03, 0.0), P(L, 0.0), P(L * 0.95, L * 0.85), P(0.04, 0.06)], COLS[b], thick=0.014, normal=(0, 0, 1), tint=(1.05, 1.05, 1.05))
    # the curled-over fold at the tip (lighter, pops forward toward the hub)
    W.poly([P(L * 0.96, 0.0, PZ + 0.012), P(L * 0.72, L * 0.3, PZ + 0.06), P(L * 0.95, L * 0.85, PZ + 0.012)], COLS[b],
           normal=(0, 0, -1), tint=(0.8, 0.8, 0.8))
    W.poly([P(L * 0.95, L * 0.85, PZ + 0.012), P(L * 0.72, L * 0.3, PZ + 0.06), P(L * 0.96, 0.0, PZ + 0.012)], COLS[b],
           normal=(0, 0, 1), tint=(1.3, 1.3, 1.25))
mk = W.mark()
W.lathe((0, 0, 0), [(0.06, -0.025), (0.06, 0.02), (0.035, 0.035)], 'enamel', close_top=True, top_mat='brass', sides=8, phase=22.5,
        tint=(1, 1, 1))
W.warp(mk, lambda p: Vector((PX + p.x, PY - p.z, PZ + 0.02 + p.y)))  # hub turned to face +z
# ------------------------------------------------------------------ grass round the stick
for (x, z, c, s) in ((0.04, 0.02, 'deco_tuft_a', 1.0), (-0.22, 0.2, 'deco_tuft_b', 0.9), (0.26, -0.18, 'deco_tuft_b', 0.85)):
    tuft(B, x, z, s, c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
