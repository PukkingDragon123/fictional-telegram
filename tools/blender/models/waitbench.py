"""Waiting bench (restaurant facility `waitbench`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: facilityModels.js waitbench. A honey slat bench (x -0.5..0.2, seats y 0.6 at x -0.3 /
0.05) with two plump red cushions, a big brass clock on a post over the backrest (stuck near 5: the
minute hand is anim0, spin about z at (-0.15, 1.3, -0.15)), a stepped magazine stand with three
covers and a red take-a-number dispenser on top, a dropped ticket, a newspaper."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402
from mathutils import Vector  # noqa: E402

ID, BUDGET_KB = 'waitbench', 15
M = pt.Model(ID, seed=45)
B = M.obj('body')
HAND = M.obj('anim0', pivot=(-0.15, 1.3, -0.15))
rnd = M.rng


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


HON = (0.98, 0.9, 0.8)
# ------------------------------------------------------------------ the bench: dark legs, honey slats, arms, a slatted back
for x in (-0.45, 0.15):
    for z in (-0.15, 0.15):
        B.box((x, 0.2, z), (0.07, 0.4, 0.07), 'wood_dark', drop=('ny',))
    B.blk((x, 0.66, 0.0), (0.08, 0.06, 0.46), 'wood_honey', bev=0.018, tint=B.tint(0.05, HON))  # arm
    B.box((x, 0.55, 0.16), (0.05, 0.16, 0.05), 'wood_dark', drop=('ny', 'py'))
    B.blk((x, 0.68, -0.25), (0.08, 0.64, 0.08), 'wood_dark', bev=0.016, axis='y', drop=('ny',), lean=(0, -0.02))
B.blk((-0.15, 0.45, 0.0), (0.72, 0.08, 0.42), 'wood_honey', bev=0.02, uv_rot90=True, tint=B.tint(0.05, HON))
for y in (0.66, 0.8):
    B.blk((-0.15, y, -0.255), (0.58, 0.08, 0.04), 'wood_honey', bev=0.012, sag=0.006, segs=2, tint=B.tint(0.05, HON))
B.blk((-0.15, 0.96, -0.265), (0.7, 0.08, 0.07), 'wood_honey', bev=0.02, tint=B.tint(0.05, HON))
for (x0, x1) in ((-0.42, -0.16), (-0.14, 0.12)):  # plump cushions with a button
    cx = (x0 + x1) / 2
    B.blk((cx, 0.54, -0.01), (x1 - x0, 0.1, 0.38), 'fabric_red', bev=0.04, drop=('ny',), tint=B.tint(0.04), wonk=0.004)
    B.box((cx, 0.592, 0.0), (0.03, 0.01, 0.03), 'velvet')
B.blk((-0.4, 0.62, 0.0), (0.12, 0.02, 0.16), 'paper', bev=0.005, rot=(0, 12, 0), tint=(0.95, 0.94, 0.9))  # newspaper
B.box((-0.4, 0.632, 0.0), (0.1, 0.004, 0.02), 'soot', rot=(0, 12, 0))
# ------------------------------------------------------------------ the clock on its post, the minute hand (anim0)
B.box((-0.15, 1.04, -0.27), (0.08, 0.16, 0.08), 'wood_dark', drop=('ny',))
K = 1 / math.cos(math.pi / 8)
mk = B.mark()
B.lathe((0, 0, 0), [(0.0, -0.06), (0.235 * K, -0.06), (0.235 * K, 0.0), (0.19 * K, 0.0)], 'brass', sides=8, phase=22.5, tint=(1.05, 1, 0.9))
B.lathe((0, 0, 0), [(0.19 * K, -0.005), (0.0, -0.005)], 'enamel', sides=8, phase=22.5, tint=(1.05, 1.05, 1.05))
B.warp(mk, lambda p: Vector((p.x - 0.15, 1.3 - p.z, -0.15 + p.y)))  # the disc turned to face +z
w, h = pt.card_size('clock_face', 96)
B.card((-0.15, 1.3, -0.148), (0.34, 0.34), 'clock_face', normal=(0, 0, 1))
B.box((-0.15, 1.27, -0.142), (0.02, 0.1, 0.008), 'soot', rot=(0, 0, 40))  # hour hand -> 5
HAND.box((-0.15, 1.37, -0.137), (0.022, 0.15, 0.008), 'velvet', tint=(1.3, 0.8, 0.8))
HAND.box((-0.15, 1.3, -0.134), (0.035, 0.035, 0.01), 'brass')
# ------------------------------------------------------------------ the magazine stand: three stepped tiers of covers, a dispenser
for x in (0.22, 0.48):
    B.blk((x, 0.5, -0.12), (0.04, 1.0, 0.06), 'wood_honey', bev=0.01, axis='y', drop=('ny',), tint=B.tint(0.05, HON))
    for i in range(3):
        B.box((x, 0.12 + 0.3 * i, 0.0 - 0.1 * i + 0.04), (0.04, 0.03, 0.26 - 0.1 * i + 0.08), 'wood_honey', tint=B.tint(0.04, HON))
B.blk((0.35, 0.5, -0.135), (0.26, 1.0, 0.03), 'wood_honey', bev=0.006, axis='y', drop=('ny',), tint=(0.85, 0.78, 0.7))
B.box((0.35, 0.015, 0.03), (0.3, 0.03, 0.36), 'wood_dark', drop=('ny',))
for i, card in enumerate(('deco_mag_bear', 'deco_mag_heart', 'deco_mag_star')):
    y0, z = 0.13 + 0.3 * i, 0.15 - 0.1 * i
    B.box((0.35, y0 + 0.13, z - 0.02), (0.22, 0.26, 0.03), 'paper', rot=(-12, 0, 0), tint=(0.9, 0.88, 0.85))
    B.card((0.35, y0 + 0.13, z - 0.002), (0.2, 0.26), card, normal=(0, math.sin(math.radians(12)), math.cos(math.radians(12))))
    B.box((0.35, y0 + 0.01, z + 0.02), (0.24, 0.03, 0.02), 'wood_honey', tint=B.tint(0.04, HON))  # lip
B.blk((0.35, 1.1, 0.0), (0.2, 0.2, 0.2), 'fabric_red', bev=0.04, drop=('ny',), tint=(1.05, 1, 1))  # take-a-number
B.box((0.35, 1.15, 0.101), (0.08, 0.04, 0.006), 'soot')
B.box((0.38, 1.03, 0.12), (0.05, 0.004, 0.08), 'paper', rot=(-35, 0, 0))  # its paper tongue
B.box((0.15, 0.003, 0.38), (0.1, 0.006, 0.06), 'paper', rot=(0, 25, 0))  # a dropped ticket
for (x, z, c) in ((-0.45, 0.35, 'deco_tuft_a'), (0.45, 0.38, 'deco_tuft_b'), (-0.05, -0.42, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
