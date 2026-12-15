"""Oak barrel (woodwork `wd_barrel`, woodworkModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
A fat octagon barrel bulging from r 0.305 to 0.37 (top y 0.95) with six iron hoops, a burnt-in maple
leaf on the front, a brass tap with a dripping drop of syrup (anim0, the voxel's 'drip' part), a little
amber puddle, and a tin cup and a ladle on the lid."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'wd_barrel', 15
pt.MATS.setdefault('deco_oak', ('wood', 'lit', 0xd89058))
M = pt.Model(ID, seed=106)
B = M.obj('body')
DRIP = M.obj('anim0', pivot=(-0.025, 0.125, 0.425))
rnd = M.rng
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)
H = 0.95


def R(y):  # the voxel's bulge: 0.305 at the ends, 0.37 at the belly
    return 0.305 + math.sin(math.pi * y / H) * 0.065


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ the bulging body, a sunk lid, the chime
ys = [0.0, 0.16, 0.32, 0.475, 0.63, 0.79, H]
B.lathe((0, 0, 0), [(R(y) * K, y) for y in ys], 'deco_oak', uv='cylY', wonk=0.004, tint=(1, 1, 1), **OCT)
B.poly([(math.cos(math.radians(22.5 + 45 * k)) * 0.28 * K, H - 0.03, -math.sin(math.radians(22.5 + 45 * k)) * 0.28 * K) for k in range(8)],
       'wood', tint=(0.78, 0.62, 0.48), normal=(0, 1, 0))  # the lid, sunk a little
B.lathe((0, H - 0.03, 0), [(0.275 * K, 0.0), (0.275 * K, 0.03), (R(H) * K, 0.03)], 'wood_deep', **OCT)
for x in (-0.15, 0.0, 0.15):  # lid boards
    B.box((x, H - 0.028, 0), (0.008, 0.004, 2 * math.sqrt(0.27 ** 2 - x * x) * 0.92), 'wood_deep')
# ------------------------------------------------------------------ iron hoops (the voxel's rows 1-2, 6, 12, 16-17)
for (y0, h) in ((0.05, 0.1), (0.3, 0.05), (0.6, 0.05), (0.8, 0.1)):
    r = max(R(y0), R(y0 + h)) + 0.012
    B.lathe((0, y0, 0), [(r * K, 0.0), (r * K, h)], 'iron', tint=(1.15, 1.15, 1.2), **OCT)
# ------------------------------------------------------------------ the maple-leaf brand burnt into the front stave
LEAF = ['....#....', '...###...', '.#.###.#.', '.#######.', '#########', '.#######.', '..#####..', '....#....', '....#....']
PX = 0.03
for j, row in enumerate(LEAF):
    y = 0.585 - j * PX
    zf = R(y) + 0.002
    k = 0
    while k < len(row):
        if row[k] != '#':
            k += 1
            continue
        n = 1
        while k + n < len(row) and row[k + n] == '#':
            n += 1
        x = -0.025 + (k + n / 2 - 4.5) * PX
        B.box((x, y, zf - 0.006), (PX * n, PX, 0.016), 'fabric_red', tint=(0.6, 0.3, 0.24), drop=('nz',))
        k += n
# ------------------------------------------------------------------ the brass tap, the drip (anim0) and the syrup puddle
B.blk((-0.0, 0.225, 0.4), (0.1, 0.05, 0.1), 'brass', bev=0.012)
B.blk((-0.025, 0.18, 0.425), (0.05, 0.05, 0.05), 'brass', bev=0.01, tint=(0.8, 0.75, 0.7))
B.blk((0.025, 0.27, 0.425), (0.05, 0.04, 0.05), 'brass', bev=0.01, tint=(1.2, 1.15, 1.05))
DRIP.blk((-0.025, 0.125, 0.425), (0.035, 0.045, 0.035), 'beer', bev=0.014, tint=(1.0, 0.75, 0.45))
B.poly([(-0.16, 0.004, 0.42), (-0.03, 0.004, 0.4), (0.11, 0.004, 0.43), (0.09, 0.004, 0.5), (-0.05, 0.004, 0.52), (-0.15, 0.004, 0.49)][::-1],
       'beer', tint=(0.95, 0.62, 0.3), normal=(0, 1, 0))
B.box((-0.08, 0.006, 0.46), (0.05, 0.003, 0.025), 'foam', tint=(1.0, 0.92, 0.7))
# ------------------------------------------------------------------ a tin cup and a ladle on the lid
B.lathe((0.15, H - 0.03, -0.05), [(0.05 * K, 0.0), (0.055 * K, 0.1)], 'chrome', close_top=True, top_mat='soot', tint=(0.85, 0.85, 0.9), **OCT)
B.box((0.215, H + 0.035, -0.05), (0.025, 0.05, 0.015), 'chrome', tint=(0.8, 0.8, 0.85))
B.beam((-0.18, H - 0.01, 0.05), (-0.03, H + 0.09, 0.15), 0.025, 0.025, 'wood_dark', bev=0.006)
B.blk((-0.21, H - 0.0, 0.03), (0.09, 0.035, 0.09), 'wood_deep', bev=0.015)
for (x, z, c) in ((-0.4, 0.32, 'deco_tuft_a'), (0.4, -0.34, 'deco_tuft_b'), (0.38, 0.36, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
