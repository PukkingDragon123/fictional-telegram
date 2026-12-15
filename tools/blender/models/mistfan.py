"""Misting fan (weather `mistfan`, weatherModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
A pedestal fan on a blue water tank as in the voxel: a steel pole, an octagon cage (back ring with the
motor hub, front ring with a spoked grille, r 0.41 round (0, 1.5)), three sky-blue blades that spin round z
(anim0, the voxel's 'spin' part) and six misting nozzles round the rim puffing in turn (anim1..anim6, its
'twinkle' parts in order)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'mistfan', 15
pt.MATS.setdefault('deco_tank', ('trim', 'lit', 0x3a8ac8))
pt.MATS.setdefault('deco_steel', ('metal', 'lit', 0xa8b0b8))
M = pt.Model(ID, seed=123)
B = M.obj('body')
FY = 1.5
BL = M.obj('anim0', pivot=(0, FY, 0.075))
NOZ = [M.obj('anim%d' % (k + 1), pivot=(math.cos(k * math.pi / 3) * 0.4, FY + math.sin(k * math.pi / 3) * 0.4, 0.25)) for k in range(6)]
rnd = M.rng
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)
c8, s8 = math.cos(math.pi / 8), math.sin(math.pi / 8)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def cage_ring(z, r_in, r_out, depth, mat, tint):
    mk = B.mark()
    B.ring((0, 0, 0), (0, 0, 1), r_in * K, r_out * K, depth, mat, sides=8, tint=tint)
    B.warp(mk, lambda p: p.__class__((p.x * c8 - p.y * s8, FY + p.x * s8 + p.y * c8, z + p.z)))


# ------------------------------------------------------------------ the water tank, its lid and gauge, the pole
B.blk((0, 0.2, 0), (0.6, 0.4, 0.6), 'deco_tank', bev=0.06, tint=(1, 1, 1))
B.blk((0, 0.385, 0), (0.56, 0.04, 0.56), 'fabric_blue', bev=0.02, tint=(1.0, 1.0, 1.0))
B.box((0, 0.02, 0), (0.62, 0.04, 0.62), 'deco_steel', tint=(0.65, 0.68, 0.72), drop=('ny',))
B.box((0.16, 0.22, 0.302), (0.08, 0.14, 0.006), 'glassware', tint=(1.1, 1.15, 1.2), drop=('nz',))  # the water gauge
B.box((0.16, 0.19, 0.306), (0.06, 0.07, 0.004), 'fabric_blue', tint=(0.8, 0.95, 1.1), drop=('nz',))
B.box((0, 0.425, 0), (0.2, 0.05, 0.2), 'deco_steel', tint=(0.65, 0.68, 0.72), drop=('ny',))
B.lathe((0, 0.45, 0.05), [(0.05 * K, 0.0), (0.045 * K, 0.7)], 'deco_steel', uv='cylY', tint=(1, 1, 1), **OCT)
B.box((0, 1.15, 0.0), (0.1, 0.1, 0.1), 'iron', tint=(1.2, 1.2, 1.25))
B.beam((0, 1.17, 0.0), (0, FY - 0.06, -0.02), 0.06, 0.06, 'iron', bev=0.0, tint=(1.2, 1.2, 1.25))
# ------------------------------------------------------------------ the cage: back ring + motor, front ring + grille spokes
cage_ring(0.0, 0.36, 0.41, 0.05, 'deco_steel', (0.7, 0.74, 0.78))
cage_ring(0.25, 0.36, 0.41, 0.05, 'deco_steel', (1.05, 1.08, 1.1))
mk = B.mark()
B.lathe((0, 0, 0), [(0.1 * K, -0.06), (0.1 * K, 0.0), (0.0, 0.03)], 'iron', tint=(1.25, 1.25, 1.3), **OCT)  # motor housing (along z)
B.warp(mk, lambda p: p.__class__((p.x, FY + p.z, -p.y - 0.06)))  # Rx(-90): the dome points back
for k in range(8):
    a = math.radians(45 * k)
    B.box((math.cos(a) * 0.225, FY + math.sin(a) * 0.225, 0.225), (0.27, 0.014, 0.014), 'deco_steel', rot=(0, 0, 45 * k), tint=(1.15, 1.18, 1.2))
B.blk((0, FY, 0.225), (0.07, 0.07, 0.03), 'deco_steel', bev=0.012, tint=(1.1, 1.1, 1.15))
# ------------------------------------------------------------------ the blades (anim0) + hub
for k in range(3):
    a0 = 2 * math.pi * k / 3
    pts = []
    for (r, w) in ((0.07, 0.035), (0.2, 0.085), (0.33, 0.1)):
        for sgn in (-1, 1):
            a = a0 + sgn * w / r
            pts.append((r, math.cos(a) * r, math.sin(a) * r, sgn))
    poly = [p for p in pts if p[3] < 0] + [p for p in pts if p[3] > 0][::-1]
    BL.poly([(x, FY + y, 0.075) for (_, x, y, _) in poly], 'fabric_blue', thick=0.012, normal=(0, 0, 1),
            tint=(0.75, 0.9, 1.0) if k == 0 else (1.0, 1.05, 1.05))
BL.blk((0, FY, 0.1), (0.1, 0.1, 0.07), 'chrome', bev=0.02, rot=(0, 0, 22.5), tint=(1.1, 1.1, 1.15))
# ------------------------------------------------------------------ misting nozzles (anim1..6): a nub on the ring + a little puff
pw, ph = pt.card_size('puff_s', 96)
for k, G in enumerate(NOZ):
    a = k * math.pi / 3
    x, y = math.cos(a) * 0.4, FY + math.sin(a) * 0.4
    B.box((x, y, 0.255), (0.03, 0.03, 0.03), 'chrome', tint=(1.1, 1.1, 1.15))
    G.card((x + math.cos(a) * 0.04, y + math.sin(a) * 0.04, 0.29), (pw * 0.5, ph * 0.5), 'puff_s', normal=(0, 0, 1), tint=(0.92, 0.98, 1.05))
for (x, z, c) in ((-0.42, 0.38, 'deco_tuft_a'), (0.42, -0.4, 'deco_tuft_b'), (0.4, 0.4, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
