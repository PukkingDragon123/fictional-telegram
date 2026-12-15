"""Antique dining table (woodwork `an_table`, woodworkModels.js, 2 x 1), painted blocky (tools/blender/STYLE.md).
A polished mahogany top (x -0.65..0.65, y 0.75..0.85) with a gold inlay border, an apron with brass pulls and
four turned legs on brass feet, a lace runner, a brass candelabra with three candles whose flames flicker
(anim0..anim2, the voxel's three 'flicker' parts left to right), four blue-rimmed plates with silverware and
glasses of red wine, a blue vase of roses, and a velvet-seated dining chair at each end (seats y 0.6)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'an_table', 15
pt.MATS.setdefault('deco_mah', ('wood', 'lit', 0x94482e))
pt.MATS.setdefault('deco_mah_l', ('wood', 'lit', 0xc87a4c))
pt.MATS.setdefault('deco_velvet', ('trim', 'lit', 0x98203c))
M = pt.Model(ID, seed=112)
B = M.obj('body')
FL = [M.obj('anim0', pivot=(-0.175, 1.35, -0.025)), M.obj('anim1', pivot=(-0.025, 1.3, -0.025)),
      M.obj('anim2', pivot=(0.175, 1.35, -0.025))]
rnd = M.rng
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)
TOP = 0.85


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ the top, the gold inlay, the apron + brass pulls
B.blk((0, TOP - 0.05, 0), (1.3, 0.1, 0.7), 'deco_mah', bev=0.02, tint=(1, 1, 1))
for (cx, cz, w, d) in ((0, 0.285, 1.16, 0.025), (0, -0.285, 1.16, 0.025), (-0.585, 0, 0.025, 0.595), (0.585, 0, 0.025, 0.595)):
    B.box((cx, TOP + 0.001, cz), (w, 0.004, d), 'brass', tint=(1.05, 0.95, 0.75), drop=('ny',))
B.blk((0, 0.7, 0), (1.18, 0.1, 0.58), 'deco_mah', bev=0.012, tint=(0.82, 0.8, 0.8))
for x in (-0.225, 0.225):
    B.box((x, 0.69, 0.293), (0.05, 0.03, 0.02), 'brass', tint=(1.2, 1.1, 0.85), drop=('nz',))
# ------------------------------------------------------------------ four turned legs on brass feet
for x in (-0.55, 0.55):
    for z in (-0.25, 0.25):
        B.box((x, 0.025, z), (0.1, 0.05, 0.1), 'brass', rot=(0, 45, 0), drop=('ny',))
        B.lathe((x, 0.05, z), [(0.035 * K, 0.0), (0.06 * K, 0.16), (0.04 * K, 0.6)], 'deco_mah', uv='cylY',
                tint=(1, 1, 1), **OCT)
# ------------------------------------------------------------------ the lace runner
B.box((0, TOP + 0.012, 0), (1.12, 0.012, 0.2), 'paper', tint=(1.05, 1.03, 1.0), drop=('ny',))
for x in (0.0,):
    B.box((x, TOP + 0.02, 0.0), (0.06, 0.004, 0.14), 'enamel', tint=(0.9, 0.88, 0.85), drop=('ny',))
for x in (-0.6, 0.57):
    B.box((x, TOP - 0.03, 0), (0.06, 0.06, 0.2), 'paper', tint=(1.05, 1.03, 1.0), drop=('ny', 'nx' if x > 0 else 'px'))
# ------------------------------------------------------------------ the candelabra, three candles, flickering flames (anim0..2)
B.lathe((-0.025, TOP + 0.02, -0.025), [(0.07 * K, 0.0), (0.06 * K, 0.035), (0.02 * K, 0.05), (0.025 * K, 0.27), (0.0, 0.29)], 'brass', **OCT)
B.box((-0.025, 1.125, -0.025), (0.42, 0.04, 0.04), 'brass')
for (x, y0) in ((-0.175, 1.15), (0.175, 1.15)):
    B.box((x, y0 + 0.02, -0.025), (0.06, 0.04, 0.06), 'brass', tint=(1.2, 1.1, 0.85), drop=('ny',))
for (i, x, y0) in ((0, -0.175, 1.19), (1, -0.025, 1.14), (2, 0.175, 1.19)):
    B.box((x, y0 + 0.075, -0.025), (0.045, 0.15, 0.045), 'enamel', tint=(1, 0.97, 0.88), drop=('ny',))
    FL[i].blk((x, y0 + 0.195, -0.025), (0.04, 0.08, 0.04), 'lamp', bev=0.014, tint=(1.0, 0.8, 0.45))
# ------------------------------------------------------------------ plates, silverware, glasses of red wine, a vase of roses
for (x, z) in ((-0.425, 0.175), (0.425, 0.175), (-0.425, -0.225), (0.425, -0.225)):
    B.box((x, TOP + 0.01, z), (0.16, 0.02, 0.16), 'fabric_blue', rot=(0, 22.5, 0), tint=(0.6, 0.7, 1.0), drop=('ny',))
    B.box((x, TOP + 0.022, z), (0.11, 0.004, 0.11), 'enamel', rot=(0, 22.5, 0), tint=(1, 1, 1), drop=('ny',))
    gx, gz = x + (0.12 if x > 0 else -0.12), z - 0.1
    B.box((gx, TOP + 0.03, gz), (0.02, 0.06, 0.02), 'glassware', tint=(1.05, 1.1, 1.1), drop=('ny',))
    B.box((gx, TOP + 0.085, gz), (0.05, 0.05, 0.05), 'fabric_red', tint=(0.7, 0.35, 0.45), drop=('ny',))
B.blk((0.35, TOP + 0.08, -0.025), (0.1, 0.15, 0.1), 'fabric_blue', bev=0.03, tint=(0.65, 0.75, 1.0))
B.box((0.35, TOP + 0.165, -0.025), (0.07, 0.03, 0.07), 'fabric_blue', tint=(0.6, 0.7, 0.95))
for (dx, dy, dz, m) in ((-0.03, 0.22, -0.01, 'fabric_red'), (0.03, 0.235, 0.02, 'fabric_red'), (0.035, 0.205, -0.03, 'leaf')):
    B.box((0.35 + dx, TOP + dy, -0.025 + dz), (0.055, 0.05, 0.055), m, rot=(0, 30, 0), tint=(1, 1, 1))
# ------------------------------------------------------------------ a dining chair at each end (velvet seat y 0.6, carved back on the far side)
for s in (-1, 1):
    cx = s * 0.875
    xb = s * 0.925
    for (x, z) in ((cx - 0.06, -0.13), (cx + 0.06, -0.13), (cx - 0.06, 0.13), (cx + 0.06, 0.13)):
        B.box((x, 0.225, z), (0.04, 0.45, 0.04), 'deco_mah', drop=('py',))
    B.box((cx, 0.475, 0), (0.2, 0.05, 0.3), 'deco_mah')
    B.blk((cx, 0.55, 0), (0.2, 0.1, 0.3), 'deco_velvet', bev=0.03, tint=(1, 1, 1))
    B.box((xb, 0.84, 0), (0.05, 0.66, 0.3), 'deco_mah', drop=('ny',))
    B.box((xb - s * 0.028, 0.87, 0), (0.008, 0.36, 0.2), 'deco_velvet', tint=(1, 1, 1), drop=(('nx',) if s < 0 else ('px',)))
    B.box((xb, 1.17, 0), (0.06, 0.05, 0.2), 'deco_mah_l', drop=('ny',))
    B.box((xb, 1.21, -0.0), (0.05, 0.04, 0.1), 'brass', drop=('ny',))
for (x, z, c) in ((-0.75, 0.4, 'deco_tuft_a'), (0.78, -0.4, 'deco_tuft_b'), (-0.2, 0.42, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
