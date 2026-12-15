"""Neon sign (restaurant `neonsign`, 3 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: restaurantModels.js neonsign. A big navy board in a chrome rim on two dark posts
with concrete feet (board x -1.35..1.25, y 1.2..2.9, face z -0.05), BEAR'S in pink neon over DINER
in cyan (glow cards, sign font), a ring of chaser bulbs, a red arrow and a paw badge under it,
flower tufts at the feet. The S of BEAR'S buzzes: part0 (blink, pivot (0.7, 2.4, 0)).
The OPEN placard hanging under it is a game decal."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'neonsign', 40
pt.MATS.setdefault('deco_navy', ('boards', 'lit', 0x1a2648))
M = pt.Model(ID, seed=53)
B = M.obj('body')
G = M.obj('glow', cast=False)
S = M.obj('part0', pivot=(0.7, 2.4, 0.0), cast=False)
rnd = M.rng


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def card_part(G, cx, cy, z, w, h, card, a, c, mat='cards_lamp'):
    """the slice [a, c] (fractions across) of a card, on a quad facing +z"""
    G.quad([(cx - w / 2, cy - h / 2, z), (cx + w / 2, cy - h / 2, z), (cx + w / 2, cy + h / 2, z), (cx - w / 2, cy + h / 2, z)],
           pt.sheet_mat(mat, card), uv=pt.card_sub(card, a, 0, c, 1))


X0, X1, Y0, Y1, ZF = -1.35, 1.25, 1.2, 2.9, -0.05
XC, YC = (X0 + X1) / 2, (Y0 + Y1) / 2
# ------------------------------------------------------------------ posts and concrete feet
for x in (-1.0, 0.9):
    B.blk((x, 0.62, -0.1), (0.11, 1.24, 0.11), 'iron', bev=0.02, axis='y', drop=('ny',), tint=(1.3, 1.3, 1.35))
    B.blk((x, 0.05, -0.1), (0.32, 0.1, 0.3), 'stone_dark', bev=0.03, drop=('ny',), tint=B.tint(0.06, (1.2, 1.2, 1.2)))
# ------------------------------------------------------------------ the board: navy face, chrome rim, a metal back, a divider
B.blk((XC, YC, -0.15), (X1 - X0, Y1 - Y0, 0.2), 'iron', bev=0.04, drop=('pz',), tint=(1.2, 1.2, 1.25))
B.box((XC, YC, ZF - 0.01), (X1 - X0 - 0.06, Y1 - Y0 - 0.06, 0.02), 'deco_navy', drop=('nz',), tint=(1, 1, 1), uv_rot90=True)
for (cx, cy, sx, sy) in ((XC, Y1 - 0.04, X1 - X0, 0.08), (XC, Y0 + 0.04, X1 - X0, 0.08), (X0 + 0.04, YC, 0.08, Y1 - Y0 - 0.16),
                         (X1 - 0.04, YC, 0.08, Y1 - Y0 - 0.16)):
    B.blk((cx, cy, ZF + 0.005), (sx, sy, 0.07), 'chrome', bev=0.02, tint=(0.95, 0.97, 1.0))
B.box((XC, 2.05, ZF + 0.002), (X1 - X0 - 0.2, 0.05, 0.02), 'navy', drop=('nz',), tint=(0.7, 0.75, 0.9))  # divider
# ------------------------------------------------------------------ neon letters (glow cards), the buzzing S
bw, bh = pt.card_size('deco_neon_bears', 100)
card_part(G, -0.1 - bw / 2 * (1 - 0.821), 2.45, ZF + 0.012, bw * 0.821, bh, 'deco_neon_bears', 0.0, 0.821)
card_part(S, -0.1 + bw / 2 * 0.821, 2.45, ZF + 0.012, bw * 0.179, bh, 'deco_neon_bears', 0.821, 1.0)
dw, dh = pt.card_size('deco_neon_diner', 100)
G.card((-0.05, 1.65, ZF + 0.012), (dw, dh), 'deco_neon_diner', mat='cards_lamp', normal=(0, 0, 1))
# chaser bulbs round the rim, two warm tones
k = 0
for i in range(11):
    x = X0 + 0.1 + i * (X1 - X0 - 0.2) / 10
    for y in (Y1 - 0.04, Y0 + 0.04):
        G.box((x, y, ZF + 0.05), (0.05, 0.05, 0.03), 'lamp', drop=('nz',), tint=(1.2, 1.0, 0.6) if (i + (y < 2)) % 2 else (1.25, 1.2, 1.0))
for j in range(1, 7):
    y = Y0 + j * (Y1 - Y0) / 7
    for x in (X0 + 0.04, X1 - 0.04):
        G.box((x, y, ZF + 0.05), (0.05, 0.05, 0.03), 'lamp', drop=('nz',), tint=(1.2, 1.0, 0.6))
# ------------------------------------------------------------------ the arrow (down-right) and the paw badge under the board
B.poly([(0.75, 1.17, -0.08), (1.15, 1.17, -0.08), (1.15, 0.85, -0.08)], 'fabric_red', thick=0.04, normal=(0, 0, 1))
for (x, y) in ((0.85, 1.12), (0.98, 1.03), (1.1, 0.93)):
    G.box((x, y, -0.075), (0.05, 0.05, 0.02), 'lamp', drop=('nz',), tint=(1.3, 0.8, 0.4))
B.blk((-1.05, 1.03, -0.1), (0.36, 0.28, 0.05), 'wood_dark', bev=0.02, tint=(1.05, 0.95, 0.85))
for (x, y, s) in ((-1.05, 0.99, 0.11), (-1.13, 1.1, 0.05), (-1.05, 1.12, 0.05), (-0.97, 1.1, 0.05)):
    B.box((x, y, -0.07), (s, s * 0.85, 0.012), 'soot')
# ------------------------------------------------------------------ flowers at the feet
for (x, z, c) in ((-1.3, 0.05, 'deco_tuft_a'), (-0.75, 0.08, 'deco_tuft_a'), (0.65, 0.06, 'deco_tuft_a'), (1.15, 0.05, 'deco_tuft_a'),
                  (0.0, 0.25, 'deco_tuft_b'), (-1.4, -0.35, 'deco_tuft_b'), (1.3, -0.35, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.25), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.4, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
