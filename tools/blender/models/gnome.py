"""Moose gnome (decor `gnome`, decorModels.js gnome, 1 x 1), painted blocky
(tools/blender/STYLE.md). A chubby garden gnome on a mossy rock: brown boots, a round blue tunic with a
belt and brass buckle, a big white beard, red nose, rosy cheeks, a tall red pointy hat leaning back with
moose antlers strapped on, and a tiny fishing rod with a red / white bobber in his right hand."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'gnome', 15
pt.MATS.setdefault('deco_gn_blue', ('trim', 'lit', 0x3a6ac0))
pt.MATS.setdefault('deco_gn_skin', ('trim', 'lit', 0xf0b890))
pt.MATS.setdefault('deco_gn_antler', ('wood', 'lit', 0xe0bc88))
M = pt.Model(ID, seed=78)
B = M.obj('body')
rnd = M.rng
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)
W1 = (1, 1, 1)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ mossy rock
for (x, z, sx, sz, h, r) in ((-0.06, 0.0, 0.5, 0.44, 0.11, 8), (0.16, 0.12, 0.26, 0.22, 0.08, -25)) :
    B.blk((x, h / 2, z), (sx, h, sz), 'stone', bev=0.03, rot=(0, r, 0), wonk=0.008, drop=('ny',), tint=B.tint(0.06))
B.blk((-0.04, 0.112, -0.02), (0.42, 0.02, 0.36), 'moss', bev=0.01, rot=(0, 8, 0), wonk=0.004, tint=B.tint(0.05))
# ------------------------------------------------------------------ boots + tunic + belt
for x in (-0.1, 0.1):
    B.blk((x, 0.16, 0.05), (0.13, 0.09, 0.2), 'wood_deep', bev=0.03, tint=(0.75, 0.6, 0.55))
B.lathe((0, 0, 0), [(0.17 * K, 0.17), (0.255 * K, 0.3), (0.22 * K, 0.54), (0.13 * K, 0.64)], 'deco_gn_blue',
        wonk=0.004, close_top=True, tint=W1, **OCT)
B.lathe((0, 0, 0), [(0.255 * K, 0.31), (0.262 * K, 0.36)], 'wood_deep', tint=(0.7, 0.55, 0.5), **OCT)
B.blk((0, 0.335, 0.245), (0.08, 0.065, 0.025), 'brass', bev=0.01, tint=W1)
B.box((0, 0.335, 0.258), (0.035, 0.03, 0.004), 'wood_deep', tint=(0.6, 0.5, 0.45))
# ------------------------------------------------------------------ arms, mitts, the fishing rod
for s in (-1, 1):
    B.blk((s * 0.24, 0.42, 0.1), (0.09, 0.2, 0.09), 'deco_gn_blue', bev=0.03, rot=(40, 0, -s * 20), tint=(0.9, 0.9, 0.9))
    B.blk((s * 0.27, 0.33, 0.2), (0.08, 0.08, 0.08), 'deco_gn_skin', bev=0.025, tint=W1)
B.beam((0.27, 0.28, 0.24), (0.5, 0.95, 0.42), 0.022, 0.022, mat='wood', bev=0.005)
B.box((0.5, 0.84, 0.43), (0.006, 0.2, 0.006), 'enamel', tint=W1)  # line
B.blk((0.5, 0.74, 0.43), (0.04, 0.025, 0.04), 'enamel', bev=0.008, tint=W1)
B.blk((0.5, 0.715, 0.43), (0.04, 0.025, 0.04), 'fabric_red', bev=0.008, tint=W1)
# ------------------------------------------------------------------ head, beard, face
B.blk((0, 0.79, 0.01), (0.32, 0.28, 0.3), 'deco_gn_skin', bev=0.07, tint=W1)
beard = [(-0.17, 0.79), (-0.18, 0.62), (-0.12, 0.5), (-0.05, 0.42), (0.0, 0.4), (0.05, 0.42), (0.12, 0.5), (0.18, 0.62), (0.17, 0.79)]
B.poly([(x, y, 0.2) for (x, y) in beard], 'enamel', thick=0.09, normal=(0, 0, 1), tint=W1)
for (x, y, z) in ((-0.07, 0.55, 0.215),):  # a beard curl
    B.blk((x, y, z), (0.06, 0.05, 0.03), 'enamel', bev=0.012, tint=(0.88, 0.86, 0.84))
for s in (-1, 1):  # moustache
    B.blk((s * 0.055, 0.735, 0.215), (0.09, 0.045, 0.05), 'enamel', bev=0.015, rot=(0, 0, s * 12), tint=W1)
B.blk((0, 0.78, 0.2), (0.07, 0.065, 0.07), 'deco_gn_skin', bev=0.025, tint=(1.0, 0.72, 0.68))  # nose
for s in (-1, 1):
    B.box((s * 0.075, 0.86, 0.163), (0.032, 0.042, 0.006), 'soot', tint=W1)          # eyes
    B.box((s * 0.075 + 0.008, 0.872, 0.167), (0.01, 0.01, 0.004), 'enamel', tint=W1)  # catch-light
    B.box((s * 0.12, 0.8, 0.163), (0.05, 0.03, 0.004), 'deco_gn_skin', tint=(1.0, 0.68, 0.68))  # rosy cheeks
# ------------------------------------------------------------------ the hat, leaning back, with antlers strapped on
mk = B.mark()
B.lathe((0, 0, 0), [(0.2 * K, 0.92), (0.2 * K, 0.98), (0.165 * K, 1.12), (0.12 * K, 1.28), (0.07 * K, 1.45), (0.015 * K, 1.62)],
        'fabric_red', wonk=0.004, close_top=True, tint=W1, **OCT)
B.warp(mk, lambda p: p.__class__((p.x, p.y, p.z - max(0.0, p.y - 0.95) ** 1.6 * 0.42)))
B.lathe((0, 0, -0.005), [(0.215 * K, 1.04), (0.205 * K, 1.08)], 'wood_deep', tint=(0.7, 0.55, 0.5), **OCT)  # the strap
for s in (-1, 1):
    B.beam((s * 0.18, 1.06, -0.01), (s * 0.3, 1.16, -0.01), 0.04, 0.04, mat='deco_gn_antler', bev=0.008)
    palm = [(0.27, 1.14), (0.45, 1.2), (0.55, 1.3), (0.58, 1.46), (0.53, 1.42), (0.51, 1.53), (0.46, 1.42), (0.42, 1.5),
            (0.38, 1.38), (0.33, 1.44), (0.3, 1.3)]
    pts = [(s * x, y, -0.01 + 0.02) for (x, y) in palm]
    B.poly(pts if s > 0 else pts[::-1], 'deco_gn_antler', thick=0.04, normal=(0, 0, 1), tint=W1)
    B.blk((s * 0.34, 1.17, 0.06), (0.03, 0.03, 0.12), 'deco_gn_antler', bev=0.008, rot=(-30, 0, 0), tint=(0.85, 0.8, 0.75))  # brow tine
# ------------------------------------------------------------------ grass
for (x, z, c) in ((-0.38, 0.3, 'deco_tuft_a'), (0.36, -0.3, 'deco_tuft_b'), (0.38, 0.12, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
