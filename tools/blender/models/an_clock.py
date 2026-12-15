"""Grandfather clock (woodwork `an_clock`, woodworkModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
A tall varnished mahogany case as in the voxel: a plinth on brass bun feet with a raised panel, a trunk
with a glass window over a swinging brass pendulum (anim0, the voxel's 'sway' part) and two weights, a hood
with brass-capped columns round the painted dial stuck at dinner o'clock (5) under a starry moon arch
(card deco_dial), a stepped crown with corner urns and a gilt ball finial, and a glint on the hood corner
(anim1, the voxel's 'glint' sparkle)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'an_clock', 15
pt.MATS.setdefault('deco_mah', ('wood', 'lit', 0x94482e))
pt.MATS.setdefault('deco_mah_l', ('wood', 'lit', 0xc87a4c))
pt.MATS.setdefault('deco_mah_d', ('wood', 'lit', 0x6a3020))
M = pt.Model(ID, seed=113)
B = M.obj('body')
PEND = M.obj('anim0', pivot=(0, 1.325, 0.025))
GLINT = M.obj('anim1', pivot=(-0.175, 2.075, 0.325))
rnd = M.rng
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def octagon(G, cx, cy, z, r, mat, tint=(1, 1, 1), thick=0.0):
    pts = [(cx + math.cos(math.radians(22.5 + 45 * i)) * r * K, cy + math.sin(math.radians(22.5 + 45 * i)) * r * K, z) for i in range(8)]
    G.poly(pts, mat, tint=tint, thick=thick, normal=(0, 0, 1))


# ------------------------------------------------------------------ bun feet, plinth, raised panel
for (x, z) in ((-0.32, -0.22), (0.32, -0.22), (-0.32, 0.18), (0.32, 0.18)):
    B.blk((x, 0.03, z), (0.07, 0.06, 0.07), 'brass', bev=0.02, rot=(0, 45, 0))
B.blk((0, 0.2, 0), (0.7, 0.3, 0.5), 'deco_mah', bev=0.015, tint=(1, 1, 1))
B.blk((0, 0.345, 0), (0.74, 0.04, 0.54), 'deco_mah_l', bev=0.012)
B.box((0, 0.2, 0.255), (0.3, 0.2, 0.012), 'deco_mah_l', drop=('nz',))
B.box((0, 0.2, 0.262), (0.22, 0.12, 0.006), 'deco_mah_d', drop=('nz',))
# ------------------------------------------------------------------ the trunk: back, sides, the window frame, glass
B.box((0, 0.9, -0.175), (0.5, 1.1, 0.05), 'deco_mah', drop=('ny', 'py'))
B.box((0, 0.9, -0.148), (0.3, 0.9, 0.004), 'deco_mah_d', tint=(0.7, 0.62, 0.6), drop=('nz',))  # the dark inside
for sx in (-1, 1):
    B.box((sx * 0.2, 0.9, 0.025), (0.1, 1.1, 0.35), 'deco_mah', drop=('ny', 'py', 'nz'), tint=B.tint(0.04))
for y in (0.4, 1.4):
    B.box((0, y, 0.175), (0.3, 0.1, 0.05), 'deco_mah', drop=('ny', 'py'))
    B.box((0, y + (0.025 if y < 1 else -0.025), 0.212), (0.4, 0.05, 0.025), 'brass', tint=(0.9, 0.82, 0.65))
B.box((-0.175, 0.9, 0.212), (0.05, 0.9, 0.025), 'deco_mah_l', drop=('nz',))
B.box((0.175, 0.9, 0.212), (0.05, 0.9, 0.025), 'deco_mah_d', drop=('nz',))
B.box((0.175, 0.92, 0.23), (0.02, 0.035, 0.012), 'brass', tint=(1.3, 1.2, 0.9))  # keyhole escutcheon
G = M.obj('glass', cast=False)
G.quad([(-0.15, 0.45, 0.17), (0.15, 0.45, 0.17), (0.15, 1.35, 0.17), (-0.15, 1.35, 0.17)], 'glass', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
B.box((-0.125, 1.15, 0.168), (0.012, 0.18, 0.004), 'enamel', tint=(1, 1, 1))  # a glint streak on the glass, as the voxel's white column
# weights on chains
for (x, y0, y1) in ((-0.125, 0.9, 1.15), (0.125, 1.0, 1.25)):
    B.box((x, (y1 + 1.35) / 2, -0.075), (0.006, 1.35 - y1, 0.006), 'iron', tint=(1.3, 1.3, 1.3))
    B.lathe((x, y0, -0.075), [(0.025 * K, 0.0), (0.025 * K, y1 - y0)], 'brass', close_top=True, tint=(0.9, 0.8, 0.6), **OCT)
# ------------------------------------------------------------------ the pendulum (anim0): a rod and a polished bob
PEND.box((0, 1.025, 0.025), (0.035, 0.62, 0.012), 'brass', tint=(0.9, 0.82, 0.62))
octagon(PEND, 0, 0.625, 0.031, 0.13, 'brass', thick=0.02)
octagon(PEND, -0.025, 0.65, 0.034, 0.055, 'brass', tint=(1.35, 1.25, 1.0))
# ------------------------------------------------------------------ the hood: mouldings, columns, the dial card
B.blk((0, 1.775, 0), (0.6, 0.65, 0.5), 'deco_mah', bev=0.012, tint=(1, 1, 1))
for y in (1.475, 2.075):
    B.blk((0, y, 0.0), (0.64, 0.05, 0.54), 'deco_mah_l', bev=0.012)
for x in (-0.275, 0.275):
    B.box((x, 1.775, 0.27), (0.045, 0.5, 0.04), 'deco_mah_l' if x < 0 else 'deco_mah', drop=('nz',))
    for y in (1.525, 2.025):
        B.box((x, y, 0.272), (0.055, 0.04, 0.05), 'brass', tint=(1.15, 1.05, 0.8), drop=('nz',))
dw, dh = pt.card_size('deco_dial', 116)
B.card((0, 1.745, 0.253), (dw, dh), 'deco_dial', normal=(0, 0, 1))
# ------------------------------------------------------------------ the crown: stepped bonnet, a brass strip, corner urns, a ball finial
for k, (w, y) in enumerate(((0.6, 2.125), (0.5, 2.175), (0.4, 2.225), (0.2, 2.275))):
    B.box((0, y, 0), (w, 0.05, 0.5), 'deco_mah' if k % 2 else 'deco_mah_l', drop=('ny',))
B.box((0, 2.125, 0.257), (0.6, 0.03, 0.012), 'brass', tint=(0.95, 0.85, 0.65), drop=('nz',))
for x in (-0.275, 0.275):
    B.blk((x, 2.19, 0.22), (0.05, 0.08, 0.05), 'brass', bev=0.015, tint=(1.2, 1.1, 0.85))
B.box((0, 2.325, -0.0), (0.1, 0.05, 0.1), 'brass', tint=(0.9, 0.8, 0.6), drop=('ny',))
B.lathe((0, 2.35, 0), [(0.03 * K, 0.0), (0.075 * K, 0.06), (0.06 * K, 0.12), (0.0, 0.15)], 'brass', tint=(1.15, 1.05, 0.8), **OCT)
# ------------------------------------------------------------------ the glint (anim1)
sw, sh = pt.card_size('deco_sparkle', 96)
GLINT.card((-0.175, 2.075, 0.325), (sw * 1.2, sh * 1.2), 'deco_sparkle', mat='cards_lamp', normal=(0, 0, 1))
for (x, z, c) in ((-0.42, 0.36, 'deco_tuft_a'), (0.44, -0.36, 'deco_tuft_b'), (0.42, 0.32, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
