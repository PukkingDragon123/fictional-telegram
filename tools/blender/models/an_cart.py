"""Flower cart (woodwork `an_cart`, woodworkModels.js, 2 x 1), painted blocky (tools/blender/STYLE.md).
The old varnished hand cart as in the voxel: a bed (x -0.65..0.45, y 0.45..0.85) with brass corners and a
painted vine border on the front, two handles with brass caps and a stand leg, an iron axle and two spoked
wheels (r 0.38, centred x -0.175, y 0.425), eight tin buckets of sunflowers, roses, lavender and tulips, a
chalk price tag on a stick (card deco_cart_tag) and a brass bell on the handle."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'an_cart', 15
pt.MATS.setdefault('deco_mah', ('wood', 'lit', 0x94482e))
pt.MATS.setdefault('deco_mah_l', ('wood', 'lit', 0xc87a4c))
pt.MATS.setdefault('deco_mah_d', ('wood', 'lit', 0x6a3020))
M = pt.Model(ID, seed=115)
B = M.obj('body')
rnd = M.rng
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)
X0, X1, Z0, Z1, YF, YT = -0.65, 0.45, -0.3, 0.3, 0.45, 0.85


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ the bed: floor, four walls, the rim, brass corners, the painted vine
cx, cz = (X0 + X1) / 2, (Z0 + Z1) / 2
B.box((cx, YF + 0.025, cz), (X1 - X0, 0.05, Z1 - Z0), 'deco_mah_d', tint=(1, 1, 1))
for (z, nz) in ((Z1 - 0.025, 1), (Z0 + 0.025, -1)):
    B.box((cx, (YF + YT) / 2, z), (X1 - X0, YT - YF, 0.05), 'deco_mah', tint=B.tint(0.04), drop=('ny', 'py'))
for x in (X0 + 0.025, X1 - 0.025):
    B.box((x, (YF + YT) / 2, cz), (0.05, YT - YF, Z1 - Z0 - 0.1), 'deco_mah', tint=B.tint(0.04), drop=('ny', 'py'))
for (z, w, d) in ((Z1 - 0.025, X1 - X0 + 0.02, 0.07), (Z0 + 0.025, X1 - X0 + 0.02, 0.07)):
    B.box((cx, YT - 0.02, z), (w, 0.04, d), 'deco_mah_l', drop=('ny',))
for x in (X0 + 0.025, X1 - 0.025):
    B.box((x, YT - 0.02, cz), (0.07, 0.04, Z1 - Z0 - 0.07), 'deco_mah_l', drop=('ny',))
for x in (X0, X1):
    for z in (Z0, Z1):
        B.box((x + (0.02 if x < 0 else -0.02), YT + 0.005, z + (0.02 if z < 0 else -0.02)), (0.065, 0.03, 0.065), 'brass', tint=(1.25, 1.15, 0.9))
for k in range(6):  # the painted vine: red, green and gold dabs along the front board
    x = X0 + 0.12 + k * 0.17
    m, t = (('fabric_red', (1, 1, 1)), ('leaf', (1.1, 1.1, 1.0)), ('duck', (1.0, 0.85, 0.55)))[k % 3]
    B.box((x, 0.625 + (0.012 if k % 2 else -0.012), Z1 + 0.003), (0.05, 0.04, 0.006), m, tint=t, drop=('nz',))
B.box((cx, 0.625, Z1 + 0.002), (X1 - X0 - 0.12, 0.008, 0.004), 'leaf_dark', drop=('nz',))
# ------------------------------------------------------------------ handles, brass caps, the stand leg
for z in (-0.225, 0.225):
    B.beam((0.42, 0.675, z), (0.95, 0.775, z), 0.045, 0.045, 'deco_mah', bev=0.01)
    B.blk((0.975, 0.78, z), (0.06, 0.06, 0.06), 'brass', bev=0.015, tint=(1.2, 1.1, 0.85))
    B.box((0.725, 0.34, z), (0.05, 0.68, 0.05), 'deco_mah_d', drop=('py',))
B.box((0.725, 0.325, 0), (0.04, 0.04, 0.4), 'deco_mah_d')
# ------------------------------------------------------------------ the axle and two spoked wheels
WX, WY = -0.175, 0.425
B.box((WX - 0.0, WY - 0.0, 0), (0.08, 0.08, 0.86), 'iron', tint=(1.1, 1.1, 1.15))


def wheel(z, nz):
    c, sn = math.cos(math.pi / 8), math.sin(math.pi / 8)

    def place(p):  # turn 22.5 degrees (a flat at the bottom) and move onto the axle end
        return p.__class__((WX + p.x * c - p.y * sn, WY + p.x * sn + p.y * c, z + p.z))
    mk = B.mark()
    B.ring((0, 0, 0), (0, 0, nz), 0.31 * K, 0.4 * K, 0.045, 'deco_mah', sides=8, tint=(1, 1, 1))
    B.warp(mk, place)
    mk = B.mark()
    B.lathe((0, -0.0225 - nz * 0.0225, 0), [(0.425 * K, 0.0), (0.425 * K, 0.045)], 'iron', tint=(0.95, 0.95, 1.0), sides=8, phase=0.0)  # tyre
    B.warp(mk, lambda p: place(p.__class__((p.x, -p.z, p.y))))
    for k in range(4):
        B.box((WX, WY, z - nz * 0.02), (0.64, 0.035, 0.025), 'deco_mah_d', rot=(0, 0, 45 * k), tint=(1, 1, 1))
    B.blk((WX, WY, z + nz * 0.005), (0.1, 0.1, 0.06), 'brass', bev=0.02, rot=(0, 0, 22.5), tint=(1.15, 1.05, 0.8))


wheel(0.4, 1)
wheel(-0.42, -1)
# ------------------------------------------------------------------ eight tin buckets of flowers (back row taller)
ACC = {  # one accent per kind on top of the painted flower cards: (mat, tint, size)
    'sun': ('duck', (1.0, 0.9, 0.45), (0.09, 0.03, 0.09)), 'rose': ('fabric_red', (1, 1, 1), (0.06, 0.05, 0.06)),
    'lav': ('fabric_blue', (0.9, 0.6, 1.05), (0.03, 0.14, 0.03)), 'tulip': ('fabric_pink', (1, 1, 1), (0.05, 0.07, 0.05)),
}
CARD = {'sun': 'flowers_b', 'rose': 'deco_roses', 'lav': 'flowers_a', 'tulip': 'flowers_a'}
for (x0, z0, h, kind) in ((-0.55, -0.2, 0.22, 'sun'), (-0.3, -0.2, 0.18, 'rose'), (-0.05, -0.2, 0.22, 'lav'), (0.15, -0.2, 0.18, 'tulip'),
                          (-0.55, 0.05, 0.12, 'tulip'), (-0.3, 0.05, 0.12, 'lav'), (-0.05, 0.05, 0.12, 'sun'), (0.15, 0.05, 0.12, 'rose')):
    bx, bz = x0 + 0.1, z0 + 0.1
    top = YF + 0.05 + h
    B.box((bx, YF + 0.05 + h / 2, bz), (0.18, h, 0.18), 'chrome', tint=(0.78, 0.82, 0.86), drop=('ny',))
    c = CARD[kind]
    cw, ch = pt.card_size(c, 96)
    sc = 0.3 / cw if c != 'deco_roses' else 0.55
    for a in (0.5, 2.07):
        B.card((bx, top - 0.03 + ch * sc / 2, bz), (cw * sc, ch * sc), c, normal=(math.sin(a), 0, math.cos(a)), double=True)
    B.card((bx, top + 0.045, bz), (0.24, 0.22), 'flowers_a' if kind != 'sun' else 'flowers_b', normal=(0, 1, 0), up=(0, 0, -1))
    m, t, sz = ACC[kind]
    B.box((bx + 0.02, top + 0.09 + sz[1] / 2, bz + 0.02), sz, m, rot=(0, 30, 0), tint=t, drop=('ny',))
    if kind == 'sun':
        B.box((bx + 0.02, top + 0.09 + 0.032, bz + 0.02), (0.035, 0.008, 0.035), 'wood_deep', rot=(0, 30, 0), drop=('ny',))
# ------------------------------------------------------------------ the chalk price tag on a stick, a brass bell on the handle
B.box((0.375, 1.0, 0.33), (0.03, 0.32, 0.03), 'wood_dark', drop=('ny',))
tw, th = pt.card_size('deco_cart_tag', 120)
B.box((0.375, 1.2, 0.33), (tw + 0.02, th + 0.02, 0.02), 'wood_dark')
B.card((0.375, 1.2, 0.343), (tw, th), 'deco_cart_tag', normal=(0, 0, 1))
B.box((0.875, 0.73, 0.25), (0.02, 0.06, 0.06), 'brass', tint=(1.1, 1.0, 0.8))
B.lathe((0.875, 0.62, 0.27), [(0.03 * K, 0.0), (0.05 * K, 0.0), (0.045 * K, 0.04), (0.02 * K, 0.08), (0.0, 0.09)], 'brass',
        tint=(1.25, 1.15, 0.9), **OCT)
for (x, z, c) in ((-0.8, 0.35, 'deco_tuft_a'), (0.6, 0.42, 'deco_tuft_b'), (-0.5, -0.42, 'deco_tuft_b'), (0.95, -0.3, 'deco_tuft_a')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
