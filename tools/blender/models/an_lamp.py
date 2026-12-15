"""Brass lantern post (woodwork `an_lamp`, woodworkModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
A varnished mahogany post (x -0.3) on a stepped base with brass bands and a ball finial, a brass bracket arm
with a scroll and a brace, and the lantern hanging from its hook: stepped brass roof, four corner posts, warm
glowing panes round a candle (open to the front, like the voxel's glass) and a pooled glow on its floor.
The lantern sways (anim1, the voxel's 'sway' part) and the flame inside flickers (anim0, its child, first
in post-order). A brass pot of flowers stands at the foot."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'an_lamp', 15
pt.MATS.setdefault('deco_mah', ('wood', 'lit', 0x94482e))
pt.MATS.setdefault('deco_mah_l', ('wood', 'lit', 0xc87a4c))
pt.MATS.setdefault('deco_mah_d', ('wood', 'lit', 0x6a3020))
M = pt.Model(ID, seed=114)
B = M.obj('body')
FLAME = M.obj('anim0', pivot=(0.05, 0.95, -0.025))
L = M.obj('anim1', pivot=(0.05, 1.6, -0.025))
rnd = M.rng
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)
LX, LZ = 0.05, -0.05
WARM = (1.0, 0.88, 0.6)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ stepped base, the post with brass bands, a ball finial
PX, PZ = -0.3, -0.05
B.blk((PX - 0.025, 0.04, PZ - 0.025), (0.3, 0.08, 0.3), 'deco_mah_d', bev=0.015, drop=('ny',))
B.box((PX - 0.025, 0.09, PZ - 0.025), (0.31, 0.02, 0.31), 'brass', tint=(1.1, 1.0, 0.8), drop=('ny',))
B.blk((PX - 0.025, 0.15, PZ - 0.025), (0.2, 0.1, 0.2), 'deco_mah', bev=0.012, drop=('ny',))
B.lathe((PX, 0.2, PZ), [(0.05 * K, 0.0), (0.045 * K, 1.55)], 'deco_mah', uv='cylY', tint=(1, 1, 1), **OCT)
for y in (0.45, 0.9, 1.35):
    B.lathe((PX, y - 0.025, PZ), [(0.058 * K, 0.0), (0.058 * K, 0.05)], 'brass', tint=(1.1, 1.0, 0.8), **OCT)
B.lathe((PX, 1.75, PZ), [(0.03 * K, 0.0), (0.075 * K, 0.04), (0.075 * K, 0.1), (0.035 * K, 0.14), (0.0, 0.15)], 'brass', tint=(1.2, 1.1, 0.85),
        **OCT)
# ------------------------------------------------------------------ the bracket arm, its scroll and brace, the hook
B.blk((-0.05, 1.675, -0.05), (0.42, 0.05, 0.05), 'brass', bev=0.01)
B.ring((-0.18, 1.53, -0.075), (0, 0, 1), 0.045, 0.07, 0.025, 'brass', sides=8, tint=(0.85, 0.75, 0.55))
B.beam((-0.25, 1.4, -0.075), (-0.04, 1.655, -0.075), 0.03, 0.025, 'brass', bev=0.0, tint=(0.85, 0.75, 0.55))
B.box((0.075, 1.63, -0.05), (0.03, 0.06, 0.03), 'brass', tint=(1.3, 1.2, 0.9))
# ------------------------------------------------------------------ the lantern (anim1): ring, stepped roof, eave, posts, base, panes
L.ring((LX, 1.53, LZ), (0, 0, 1), 0.022, 0.042, 0.015, 'brass', sides=8, tint=(0.85, 0.75, 0.55))
for k, (w, y) in enumerate(((0.3, 1.325), (0.2, 1.375), (0.1, 1.425))):
    L.box((LX, y, LZ), (w, 0.05, w), 'brass', tint=(0.85, 0.75, 0.55) if k == 0 else (1, 0.95, 0.8), drop=('ny',))
L.blk((LX, 1.275, LZ), (0.42, 0.05, 0.42), 'brass', bev=0.012, tint=(1.25, 1.15, 0.9))
for x in (LX - 0.175, LX + 0.175):
    for z in (LZ - 0.175, LZ + 0.175):
        L.box((x, 1.025, z), (0.05, 0.45, 0.05), 'brass', drop=('ny', 'py'))
L.blk((LX, 0.76, LZ), (0.4, 0.08, 0.4), 'brass', bev=0.012)
L.box((LX, 0.675, LZ), (0.2, 0.09, 0.2), 'brass', tint=(0.85, 0.75, 0.55), drop=('py',))
L.box((LX, 0.6, LZ), (0.1, 0.06, 0.1), 'brass', tint=(1.25, 1.15, 0.9), drop=('py',))
h0, h1, a, b = 0.8, 1.25, 0.15, 0.15
L.quad([(LX - a, h0, LZ - b), (LX + a, h0, LZ - b), (LX + a, h1, LZ - b), (LX - a, h1, LZ - b)], 'lamp', tint=WARM, double=True)  # back pane
L.quad([(LX - a, h0, LZ + b), (LX - a, h0, LZ - b), (LX - a, h1, LZ - b), (LX - a, h1, LZ + b)], 'lamp', tint=WARM, double=True)  # left pane
L.quad([(LX + a, h0, LZ - b), (LX + a, h0, LZ + b), (LX + a, h1, LZ + b), (LX + a, h1, LZ - b)], 'lamp', tint=WARM, double=True)  # right pane
L.quad([(LX - a, h0 + 0.002, LZ + b), (LX + a, h0 + 0.002, LZ + b), (LX + a, h0 + 0.002, LZ - b), (LX - a, h0 + 0.002, LZ - b)], 'lamp',
       tint=(1.0, 0.78, 0.44))  # the pooled glow on the floor
L.box((LX - 0.12, 1.1, LZ + b + 0.002), (0.012, 0.2, 0.004), 'enamel', tint=(1, 1, 1))  # a glint on the (open) front glass
L.box((LX, 0.875, LZ), (0.08, 0.15, 0.08), 'enamel', tint=(1, 0.97, 0.88), drop=('ny',))
# ------------------------------------------------------------------ the flame (anim0)
FLAME.blk((LX, 0.995, LZ), (0.06, 0.08, 0.06), 'lamp', bev=0.018, tint=(1.0, 0.72, 0.36))
FLAME.box((LX, 1.055, LZ), (0.025, 0.05, 0.025), 'lamp', tint=(1.0, 1.0, 0.8))
# ------------------------------------------------------------------ a brass pot of flowers at the foot
B.lathe((0.2, 0, 0.25), [(0.075 * K, 0.0), (0.1 * K, 0.16), (0.11 * K, 0.2)], 'brass', close_top=True, top_mat='soil', tint=(1.05, 0.95, 0.75), **OCT)
for (dx, dy, dz, m) in ((-0.03, 0.24, 0.0, 'leaf'), (0.04, 0.23, -0.03, 'leaf_dark'), (0.0, 0.29, 0.03, 'fabric_red'), (0.05, 0.27, 0.04, 'duck'),
                        (-0.05, 0.28, -0.04, 'fabric_red')):
    B.box((0.2 + dx, dy, 0.25 + dz), (0.07, 0.06, 0.07), m, rot=(0, rnd.uniform(0, 90), 0), tint=(1, 1, 1))
for (x, z, c) in ((-0.42, 0.25, 'deco_tuft_a'), (0.4, -0.38, 'deco_tuft_b'), (-0.1, 0.38, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
