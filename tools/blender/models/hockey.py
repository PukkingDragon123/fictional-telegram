"""Hockey net (decor `hockey`, decorModels.js hockey, 1 x 1), painted blocky (tools/blender/STYLE.md).
A patch of scuffed ice in front, a red pipe goal (mouth at z -0.2 facing +z, posts x -0.4 / 0.3, bar at
y 0.55) with a white mesh back, roof and sides (the deco_net cut-out card), a taped stick leaning on
the right post, a puck on the ice and a red toque with a pompom dropped on top of the net."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'hockey', 15
pt.MATS.setdefault('deco_ice', ('trim', 'lit', 0xc4e4f2))
pt.MATS.setdefault('deco_pipe', ('metal', 'lit', 0xd8322a))
M = pt.Model(ID, seed=84)
B = M.obj('body')
rnd = M.rng
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)
XL, XR, ZM, ZB, TOP = -0.4, 0.3, -0.2, -0.42, 0.55
P = 'deco_pipe'


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def net(pts, double=True):
    B.quad(pts, 'cards', card='deco_net', double=double, tint=(1, 1, 1))


# ------------------------------------------------------------------ the ice patch (ragged edge), scuffs
ice = [(-0.46, 0.012, -0.12), (-0.46, 0.012, 0.36), (-0.38, 0.012, 0.46), (0.28, 0.012, 0.46), (0.37, 0.012, 0.37), (0.37, 0.012, -0.12),
       (0.2, 0.012, -0.17), (-0.3, 0.012, -0.17)]
B.poly(ice, 'deco_ice', thick=0.012, normal=(0, 1, 0), tint=(1, 1, 1))
for (x, z, l, r) in ((-0.2, 0.1, 0.22, 20), (0.05, 0.3, 0.26, -15), (0.15, 0.05, 0.16, 60), (-0.3, 0.33, 0.14, -40)):
    B.box((x, 0.0135, z), (l, 0.002, 0.012), 'enamel', rot=(0, r, 0), tint=(1.05, 1.05, 1.05))
# ------------------------------------------------------------------ red pipe frame
for x in (XL, XR):
    B.blk((x, TOP / 2, ZM), (0.05, TOP, 0.05), P, bev=0.014, axis='y', drop=('ny',), tint=(1, 1, 1))
    B.beam((x, 0.025, ZM), (x, 0.025, ZB), 0.05, 0.05, mat=P, bev=0.014)
    B.beam((x, TOP, ZM), (x, TOP - 0.12, ZB + 0.05), 0.035, 0.035, mat=P, bev=0.01, tint=(0.9, 0.9, 0.9))
B.beam((XL - 0.025, TOP, ZM), (XR + 0.025, TOP, ZM), 0.05, 0.05, mat=P, bev=0.014)
B.beam((XL, 0.025, ZB), (XR, 0.025, ZB), 0.05, 0.05, mat=P, bev=0.014)
B.beam((XL, TOP - 0.12, ZB + 0.05), (XR, TOP - 0.12, ZB + 0.05), 0.035, 0.035, mat=P, bev=0.01, tint=(0.9, 0.9, 0.9))
# ------------------------------------------------------------------ the mesh: back, roof, sides
XM = (XL + XR) / 2
for (xa, xb) in ((XL, XM), (XM, XR)):
    net([(xb, 0.05, ZB + 0.01), (xa, 0.05, ZB + 0.01), (xa, TOP - 0.12, ZB + 0.05), (xb, TOP - 0.12, ZB + 0.05)])
    net([(xa, TOP - 0.12, ZB + 0.05), (xb, TOP - 0.12, ZB + 0.05), (xb, TOP, ZM), (xa, TOP, ZM)])
for x in (XL, XR):
    net([(x, 0.05, ZM), (x, 0.05, ZB + 0.01), (x, TOP - 0.12, ZB + 0.05), (x, TOP, ZM)])
# ------------------------------------------------------------------ the stick leaning on the right post, a puck
B.beam((0.2, 0.06, 0.12), (0.38, 0.62, -0.13), 0.035, 0.025, mat='wood_honey', bev=0.006, tint=(1.0, 0.9, 0.75))
B.beam((0.36, 0.56, -0.115), (0.385, 0.64, -0.135), 0.042, 0.032, mat='soot', bev=0.006, tint=(1, 1, 1))  # knob tape
B.blk((0.1, 0.035, 0.17), (0.24, 0.05, 0.035), 'soot', bev=0.01, rot=(0, -40, 0), tint=(1.1, 1.1, 1.1))   # taped blade
B.lathe((-0.1, 0.024, 0.12), [(0.045 * K, 0.0), (0.045 * K, 0.028)], 'soot', close_top=True, tint=(1, 1, 1), **OCT)
# ------------------------------------------------------------------ the toque on top of the net
TX, TY, TZ = -0.2, TOP - 0.035, -0.3
B.lathe((TX, TY, TZ), [(0.08 * K, 0.0), (0.08 * K, 0.04), (0.07 * K, 0.1), (0.04 * K, 0.14), (0.0, 0.15)], 'fabric_red', close_top=False,
        tint=(1, 1, 1), **OCT)
B.lathe((TX, TY, TZ), [(0.084 * K, -0.005), (0.084 * K, 0.035)], 'enamel', tint=(1, 1, 1), **OCT)
B.blk((TX, TY + 0.17, TZ), (0.06, 0.055, 0.06), 'enamel', bev=0.02, rot=(0, 45, 0), tint=(1, 1, 1))
for (x, z, c) in ((-0.48, -0.36, 'deco_tuft_a'), (0.44, -0.3, 'deco_tuft_b'), (0.44, 0.44, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
