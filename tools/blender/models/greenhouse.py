"""Greenhouse (weather `greenhouse`, weatherModels.js, 2 x 2), painted blocky (tools/blender/STYLE.md).
A glass house as in the voxel: a brick sill round a soil floor (x/z -0.95..0.95), white-framed glass walls to
y 1.25 with mullions every 0.3, a glass gable roof (ridge along x at y 1.9), glass gables with white
mullions, two planters of leafy tomato plants seen through the glass, a wooden door on the front with a brass
knob, and an iron stove pipe at the back right. The panes are on the 'glass' node."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'greenhouse', 40
pt.MATS.setdefault('deco_frame', ('trim', 'lit', 0xfaf6ee))
M = pt.Model(ID, seed=125)
B = M.obj('body')
GL = M.obj('glass', cast=False)
rnd = M.rng
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)
W = 0.95          # wall half-size
YW, YR = 1.25, 1.9  # wall top, ridge
RX, RZ = 1.0, 1.0   # roof reach
UV = [(0, 0), (1, 0), (1, 1), (0, 1)]
FR = 'deco_frame'


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def roof_y(z):
    return YR - (YR - YW) * abs(z) / RZ


# ------------------------------------------------------------------ the brick sill and the soil floor
for (cx, cz, w, d) in ((0, W - 0.025, 2 * W, 0.05), (0, -W + 0.025, 2 * W, 0.05), (W - 0.025, 0, 0.05, 2 * W - 0.1), (-W + 0.025, 0, 0.05, 2 * W - 0.1)):
    B.box((cx, 0.075, cz), (w + 0.02, 0.15, d + 0.02), 'brick', tint=(1, 1, 1), drop=('ny',))
B.box((0, 0.01, 0), (2 * W - 0.1, 0.02, 2 * W - 0.1), 'soil', drop=('ny',))
# ------------------------------------------------------------------ two planters of tomato plants
for z0 in (-0.6, 0.1):
    zc = z0 + 0.2
    B.blk((0, 0.175, zc), (1.5, 0.25, 0.4), 'wood', bev=0.02, tint=B.tint(0.05, (0.9, 0.8, 0.7)))
    B.box((0, 0.302, zc), (1.42, 0.01, 0.32), 'soil', drop=('ny',))
    for x in (-0.625, -0.425, -0.225, -0.025, 0.175, 0.375, 0.575):
        h = 0.2 + rnd.random() * 0.2
        B.box((x, 0.3 + h / 2, zc), (0.05, h, 0.05), 'leaf', tint=B.tint(0.08), drop=('ny',))
        B.blk((x + 0.02, 0.3 + h + 0.04, zc), (0.2, 0.16, 0.18), 'leaf_dark', bev=0.05, rot=(0, rnd.uniform(0, 90), 0), tint=B.tint(0.1))
        for j in range(2):
            B.box((x + rnd.uniform(-0.07, 0.07), 0.3 + h + rnd.uniform(-0.03, 0.04), zc + 0.09 * (1 if j else -1)), (0.045, 0.045, 0.03),
                  'fabric_red', tint=(1, 1, 1))
# ------------------------------------------------------------------ the white frame: corner posts, sill and top rails, mullions
for x in (-W, W):
    for z in (-W, W):
        B.box((x, (0.15 + YW) / 2, z), (0.06, YW - 0.15, 0.06), FR, drop=('ny',))
for (cx, cz, w, d) in ((0, W, 2 * W, 0.05), (0, -W, 2 * W, 0.05), (W, 0, 0.05, 2 * W), (-W, 0, 0.05, 2 * W)):
    for y in (0.175, YW - 0.025):
        B.box((cx, y, cz), (w, 0.05, d), FR)
for k in range(-2, 3):
    if k == 0:
        continue
    t = k * 0.3
    for z in (-W, W):
        if not (z > 0 and abs(t) < 0.2):
            B.box((t, (0.2 + YW - 0.05) / 2, z), (0.035, YW - 0.25, 0.035), FR)
    for x in (-W, W):
        B.box((x, (0.2 + YW - 0.05) / 2, t), (0.035, YW - 0.25, 0.035), FR)
# glass walls
GL.quad([(-W, 0.2, W), (W, 0.2, W), (W, YW - 0.05, W), (-W, YW - 0.05, W)], 'glass', uv=UV)
GL.quad([(W, 0.2, -W), (-W, 0.2, -W), (-W, YW - 0.05, -W), (W, YW - 0.05, -W)], 'glass', uv=UV)
GL.quad([(W, 0.2, W), (W, 0.2, -W), (W, YW - 0.05, -W), (W, YW - 0.05, W)], 'glass', uv=UV)
GL.quad([(-W, 0.2, -W), (-W, 0.2, W), (-W, YW - 0.05, W), (-W, YW - 0.05, -W)], 'glass', uv=UV)
# ------------------------------------------------------------------ the glass gable roof, white ridge, eaves and rafters
for s in (-1, 1):
    zi, zo = 0.0, s * RZ
    a, b = (zi, zo) if s > 0 else (zo, zi)
    GL.quad([(-RX, roof_y(b), b), (RX, roof_y(b), b), (RX, roof_y(a), a), (-RX, roof_y(a), a)], 'glass', uv=UV)
    ang = math.degrees(math.atan2(YR - YW, RZ))
    L = math.hypot(RZ, YR - YW)
    for x in (-RX + 0.02, -0.6, -0.3, 0.0, 0.3, 0.6, RX - 0.02):
        B.box((x, (YR + YW) / 2 + 0.012, s * RZ / 2), (0.035, 0.035, L), FR, rot=(s * ang, 0, 0))
    B.box((0, YW + 0.01, s * RZ), (2 * RX, 0.04, 0.05), FR)
B.blk((0, YR + 0.02, 0), (2 * RX + 0.02, 0.05, 0.08), FR, bev=0.012)
# gables: glass triangles with a white mullion up the middle and at the thirds
for x, nx in ((-W, -1), (W, 1)):
    pts = [(x, YW, -W), (x, YW, W), (x, roof_y(0.0), 0.0), (x, roof_y(0.0), 0.0)]
    GL.quad(pts if nx < 0 else [pts[1], pts[0], pts[3], pts[2]], 'glass', uv=UV)
    for z in (-0.3, 0.0, 0.3):
        top = roof_y(z)
        B.box((x, (YW + top) / 2, z), (0.035, top - YW, 0.035), FR)
# ------------------------------------------------------------------ the door, its knob, the stove pipe
for (x, w) in ((-0.125, 0.05), (0.125, 0.05)):
    B.box((x, 0.55, W + 0.02), (w, 0.8, 0.04), 'wood_dark', drop=('ny',))
B.box((0, 0.925, W + 0.02), (0.3, 0.05, 0.04), 'wood_dark')
B.box((0, 0.575, W + 0.02), (0.2, 0.04, 0.03), 'wood', tint=(0.85, 0.7, 0.55))
B.blk((0.075, 0.525, W + 0.05), (0.035, 0.035, 0.03), 'brass', bev=0.01, tint=(1.15, 1.05, 0.8))
B.lathe((0.645, 1.5, -0.425), [(0.07 * K, 0.0), (0.07 * K, 0.75)], 'iron', tint=(1.15, 1.15, 1.2), **OCT)
B.blk((0.645, 2.26, -0.425), (0.2, 0.05, 0.2), 'iron', bev=0.012, tint=(0.95, 0.95, 1.0))
B.box((0.645, 1.55, -0.425), (0.17, 0.04, 0.17), 'iron', tint=(0.9, 0.9, 0.95))
for (x, z, c) in ((-1.0, 1.02, 'deco_tuft_a'), (1.02, 0.6, 'deco_tuft_b'), (-1.02, -0.5, 'deco_tuft_b'), (0.6, 1.03, 'deco_tuft_a'),
                  (0.98, -1.0, 'deco_tuft_a')):
    tuft(B, x, z, rnd.uniform(0.9, 1.1), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.5, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
