"""Umbrella table (restaurant `umbrellatable`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: restaurantModels.js umbrellatable. A square plank table (top y 0.8, the two long
decal mats), two chairs with yellow cushions front and back (seats z 0.25 / -0.35, y 0.6),
lemonades and a sundae. The parasol is part0 (sway about z, pivot (-0.1, 0.8, -0.1)): a chrome
pole and an octagonal two-tier canopy of teal and cream panels with a scalloped fringe."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402
from mathutils import Vector  # noqa: E402

ID, BUDGET_KB = 'umbrellatable', 15
pt.MATS.setdefault('deco_teal', ('trim', 'lit', 0x3ab0a0))
pt.MATS.setdefault('deco_teal_d', ('trim', 'lit', 0x2a9080))
M = pt.Model(ID, seed=25)
B = M.obj('body')
P = M.obj('part0', pivot=(-0.1, 0.8, -0.1))  # the parasol
rnd = M.rng


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def chair(G, cx, cz, side, cushion='duck'):
    """a chunky chair, seat top 0.6, its backrest on the `side` (-1: -z, +1: +z)"""
    W = 0.26
    for dx in (-1, 1):
        for dz in (-1, 1):
            G.box((cx + dx * 0.1, 0.24, cz + dz * 0.1), (0.05, 0.48, 0.05), 'wood_dark', drop=('ny', 'py'))
    G.blk((cx, 0.5, cz), (W, 0.05, W), 'wood', bev=0.015, tint=G.tint(0.05))
    G.blk((cx, 0.56, cz), (W - 0.03, 0.07, W - 0.03), cushion, bev=0.025, drop=('ny',), tint=G.tint(0.04, (1, 0.92, 0.75)))
    bz = cz + side * 0.13
    for dx in (-1, 1):
        G.box((cx + dx * 0.105, 0.52, bz), (0.05, 1.04, 0.05), 'wood_dark', drop=('ny',), rot=(side * 4, 0, 0))
    for y in (0.78, 0.94):
        G.blk((cx, y, bz + side * 0.01 * (y - 0.6) * 5), (W + 0.02, 0.1, 0.045), 'wood', bev=0.015, sag=0.005, tint=G.tint(0.05))


CX, CZ, TOP = -0.05, -0.05, 0.8
# ------------------------------------------------------------------ the table: planks in a dark frame, four legs, a chrome pole
B.blk((CX, TOP - 0.04, CZ), (0.62, 0.08, 0.62), 'wood_dark', bev=0.02, drop=('py', 'ny'))
for k in range(4):
    B.blk((CX - 0.21 + k * 0.14, TOP - 0.035, CZ), (0.13, 0.07, 0.56), 'wood', bev=0.015, tint=B.tint(0.07), sag=0.004, segs=2)
for dx in (-1, 1):
    for dz in (-1, 1):
        B.blk((CX + dx * 0.26, (TOP - 0.08) / 2, CZ + dz * 0.26), (0.07, TOP - 0.08, 0.07), 'wood_dark', bev=0.014, axis='y',
              drop=('ny', 'py'), lean=(dx * 0.012, dz * 0.01))
B.box((-0.1, 0.4, -0.1), (0.035, 0.8, 0.035), 'chrome', drop=('ny',))
B.blk((-0.1, 0.03, -0.1), (0.22, 0.06, 0.22), 'iron', bev=0.02, drop=('ny',))
# ------------------------------------------------------------------ chairs front and back
chair(B, -0.1, 0.25, 1)
chair(B, -0.1, -0.35, -1)
# ------------------------------------------------------------------ lemonades with straws, a sundae, a napkin
for (x, z) in ((-0.2, 0.1), (0.1, -0.2)):
    B.box((x, TOP + 0.06, z), (0.06, 0.12, 0.06), 'duck', drop=('ny',), tint=(1.05, 1.05, 0.85))
    B.box((x, TOP + 0.125, z), (0.065, 0.02, 0.065), 'fabric_white', drop=('ny',))
    B.box((x + 0.015, TOP + 0.17, z), (0.012, 0.09, 0.012), 'fabric_pink', rot=(0, 0, -14))
B.box((0.1, TOP + 0.04, 0.1), (0.07, 0.08, 0.07), 'glassware', drop=('ny',))
B.blk((0.1, TOP + 0.1, 0.1), (0.08, 0.06, 0.08), 'fabric_pink', bev=0.02, drop=('ny',), tint=(1.1, 1.0, 1.0))
B.box((0.1, TOP + 0.145, 0.1), (0.03, 0.03, 0.03), 'fabric_red', drop=('ny',))
B.box((-0.2, TOP + 0.006, -0.2), (0.1, 0.012, 0.1), 'paper', drop=('ny',), rot=(0, 20, 0))
# ------------------------------------------------------------------ the parasol (part0): pole, two terraced tiers of panels
PX, PZ = -0.075, -0.075
P.box((PX, 1.38, PZ), (0.04, 1.16, 0.04), 'chrome', drop=('ny',))
P.box((PX, 1.32, PZ), (0.055, 0.06, 0.055), 'iron')
tiers = [(0.52, 1.5, 0.36, 1.72), (0.37, 1.76, 0.0, 2.04)]  # (r_out, y_out, r_in, y_in): eaves tier, crown tier
for ti, (ro, yo, ri, yi) in enumerate(tiers):
    for s in range(8):
        a0, a1 = math.pi / 4 * s, math.pi / 4 * (s + 1)
        mat = 'deco_teal' if s % 2 == 0 else 'enamel'
        sg = rnd.uniform(-0.012, 0.012)
        pts = [Vector((PX + math.cos(a0) * ro, yo + sg, PZ + math.sin(a0) * ro)), Vector((PX + math.cos(a1) * ro, yo - sg, PZ + math.sin(a1) * ro))]
        if ri > 0:
            pts += [Vector((PX + math.cos(a1) * ri, yi, PZ + math.sin(a1) * ri)), Vector((PX + math.cos(a0) * ri, yi, PZ + math.sin(a0) * ri))]
        else:
            pts += [Vector((PX, yi, PZ)), Vector((PX, yi, PZ))]
        P.quad([tuple(p) for p in pts[::-1]], mat, uv=[(0, 0), (1, 0), (1, 1), (0, 1)], double=True, tint=P.tint(0.04))
    if ti == 0:  # scalloped fringe: a tab hanging under every panel
        for s in range(8):
            a = math.pi / 4 * (s + 0.5)
            r = ro * math.cos(math.pi / 8) + 0.004
            P.box((PX + math.cos(a) * r, yo - 0.04, PZ + math.sin(a) * r), (0.012, 0.07, 0.15), 'deco_teal_d' if s % 2 else 'deco_teal',
                  rot=(0, -math.degrees(a), 0), drop=('py',))
P.blk((PX, 2.08, PZ), (0.07, 0.08, 0.07), 'brass', bev=0.015, drop=('ny',))  # finial
# ------------------------------------------------------------------ grass
for (x, z, c) in ((0.36, 0.36, 'deco_tuft_a'), (-0.42, 0.3, 'deco_tuft_b'), (0.35, -0.42, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.5, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
