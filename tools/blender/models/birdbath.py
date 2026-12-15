"""Bird bath (decor `birdbath`, decorModels.js birdbath, 1 x 1), painted blocky
(tools/blender/STYLE.md). All octagons: a mossy stone foot, a stout pedestal with a collar, a wide
basin (rim r 0.44, top y 0.8) holding scrolling water; a robin on the rim (+x), a blue jay splashing
in the middle with droplets flying off."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'birdbath', 15
M = pt.Model(ID, seed=77)
B = M.obj('body')
rnd = M.rng
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


ST = (1.0, 0.98, 0.94)
# ------------------------------------------------------------------ foot, pedestal, collar
B.lathe((0, 0, 0), [(0.27 * K, 0.0), (0.27 * K, 0.07), (0.22 * K, 0.1), (0.13 * K, 0.12)], 'stone', wonk=0.004, tint=ST, **OCT)
B.lathe((0, 0, 0), [(0.13 * K, 0.12), (0.1 * K, 0.3), (0.11 * K, 0.46), (0.13 * K, 0.5)], 'stone', wonk=0.003, uv='cylY90', tint=ST, **OCT)
B.lathe((0, 0, 0), [(0.13 * K, 0.5), (0.22 * K, 0.56), (0.24 * K, 0.6)], 'stone_warm', wonk=0.003, tint=ST, **OCT)
# ------------------------------------------------------------------ basin: out, up, over the lip, down inside to the water
B.lathe((0, 0, 0), [(0.24 * K, 0.6), (0.4 * K, 0.66), (0.44 * K, 0.72), (0.44 * K, 0.8), (0.36 * K, 0.8), (0.34 * K, 0.76)],
        'stone_warm', wonk=0.004, tint=ST, **OCT)
B.lathe((0, 0, 0), [(0.345 * K, 0.755), (0.0, 0.755)], 'water', tint=(1, 1, 1), **OCT)
# moss creeping over the rim + a lily of foam
for (a, l) in ((40, 0.16), (160, 0.2), (250, 0.12), (320, 0.14)):
    t = math.radians(a)
    B.blk((math.cos(t) * 0.4, 0.805, math.sin(t) * 0.4), (l, 0.02, 0.07), 'moss', bev=0.008, rot=(0, -a + 90, 0), tint=B.tint(0.06))
B.lathe((0, 0, 0), [(0.27 * K, 0.0), (0.29 * K, 0.03)], 'moss', tint=(1, 1, 1), **OCT)
for (x, z) in ((0.12, -0.12), (-0.15, -0.05), (0.08, 0.15)):
    B.box((x, 0.758, z), (0.05, 0.004, 0.03), 'foam', tint=(1, 1, 1), drop=('ny',))
# ------------------------------------------------------------------ robin on the rim (+x), facing +z
RX, RY, RZ = 0.33, 0.85, -0.12
B.blk((RX, RY, RZ), (0.08, 0.08, 0.12), 'trim', bev=0.02, tint=(0.5, 0.42, 0.36))                     # brown back
B.blk((RX, RY - 0.005, RZ + 0.05), (0.07, 0.07, 0.04), 'clay', bev=0.015, tint=(1.15, 0.95, 0.85))   # orange breast
B.blk((RX, RY + 0.065, RZ + 0.05), (0.065, 0.06, 0.065), 'trim', bev=0.018, tint=(0.3, 0.28, 0.28)) # dark head
B.box((RX, RY + 0.065, RZ + 0.095), (0.02, 0.015, 0.03), 'beer', tint=(1.05, 1, 0.8))                 # beak
for s in (-1, 1):
    B.box((RX + s * 0.033, RY + 0.075, RZ + 0.065), (0.004, 0.012, 0.012), 'enamel', tint=(1, 1, 1))
B.blk((RX, RY + 0.01, RZ - 0.09), (0.04, 0.025, 0.07), 'trim', bev=0.008, rot=(-15, 0, 0), tint=(0.36, 0.3, 0.26))  # tail
# ------------------------------------------------------------------ blue jay splashing (centre-left)
JX, JY, JZ = -0.1, 0.8, 0.1
B.blk((JX, JY, JZ), (0.13, 0.07, 0.08), 'fabric_blue', bev=0.02, tint=(0.8, 0.95, 1.05))              # body (half in the water)
B.blk((JX + 0.0, JY - 0.01, JZ + 0.045), (0.09, 0.05, 0.02), 'enamel', bev=0.01, tint=(1, 1, 1))     # pale front
B.blk((JX + 0.065, JY + 0.06, JZ), (0.065, 0.065, 0.065), 'fabric_blue', bev=0.018, tint=(0.85, 1.0, 1.1))  # head
B.blk((JX + 0.05, JY + 0.11, JZ), (0.04, 0.05, 0.03), 'fabric_blue', bev=0.01, rot=(0, 0, 25), tint=(0.8, 0.95, 1.1))  # crest
B.box((JX + 0.105, JY + 0.055, JZ), (0.028, 0.014, 0.016), 'soot', tint=(1, 1, 1))                    # beak
B.box((JX + 0.075, JY + 0.03, JZ + 0.034), (0.05, 0.012, 0.004), 'soot', tint=(1, 1, 1))              # necklace
B.box((JX + 0.08, JY + 0.072, JZ + 0.034), (0.012, 0.012, 0.004), 'soot', tint=(1, 1, 1))             # eye
for s in (-1, 1):  # wings flung up mid-splash
    B.blk((JX - 0.01, JY + 0.06, JZ + s * 0.06), (0.09, 0.02, 0.06), 'fabric_blue', bev=0.008, rot=(s * 35, 0, 10), tint=(0.6, 0.75, 1.0))
B.blk((JX - 0.09, JY + 0.03, JZ), (0.07, 0.02, 0.04), 'fabric_blue', bev=0.008, rot=(0, 0, -25), tint=(0.5, 0.6, 0.9))  # tail
# droplets flying off
for (x, y, z) in ((-0.3, 1.02, 0.17), (0.0, 1.12, 0.17), (-0.22, 0.95, -0.05), (0.06, 0.98, 0.26), (-0.16, 1.08, 0.05)):
    B.box((x, y, z), (0.022, 0.022, 0.022), 'foam', tint=(0.92, 1.0, 1.05))
# ------------------------------------------------------------------ grass round the foot
for (x, z, c) in ((-0.36, 0.3, 'deco_tuft_a'), (0.36, 0.3, 'deco_tuft_b'), (0.3, -0.38, 'deco_tuft_b'), (-0.38, -0.3, 'deco_tuft_a')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
