"""Patio heater (weather `patioheater`, weatherModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
A tall brass mushroom heater as in the voxel: a round iron base, a steel gas cabinet with vents, brass
bands and a red knob, a banded brass pole, a glass burner column (the 'glass' node) with a flickering
flame inside (anim0), a wide chrome-and-brass reflector cap (r 0.48 at y 1.9) and a warm glow ring
under it (anim1). Both flame parts are hidden by the game when the heater has no fuel."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'patioheater', 15
M = pt.Model(ID, seed=122)
B = M.obj('body')
GL = M.obj('glass', cast=False)
F = M.obj('anim0', pivot=(0, 1.6, 0), cast=False)
RG = M.obj('anim1', pivot=(0, 1.85, 0), cast=False)
rnd = M.rng
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ base, gas cabinet, vents, the red knob
B.lathe((0, 0, 0), [(0.3 * K, 0.0), (0.3 * K, 0.035), (0.26 * K, 0.05)], 'iron', close_top=True, tint=(1.3, 1.3, 1.35), **OCT)
B.blk((0, 0.3, 0), (0.4, 0.5, 0.4), 'chrome', bev=0.04, tint=(0.72, 0.74, 0.78))
for y in (0.075, 0.525):
    B.blk((0, y, 0), (0.42, 0.05, 0.42), 'brass', bev=0.015, tint=(0.85, 0.75, 0.55))
for y in (0.22, 0.3, 0.38):
    B.box((-0.12, y, 0.202), (0.1, 0.02, 0.006), 'soot', tint=(1.6, 1.6, 1.7), drop=('nz',))
B.blk((0.1, 0.35, 0.215), (0.07, 0.07, 0.04), 'fabric_red', bev=0.015, tint=(1, 1, 1))
# ------------------------------------------------------------------ the banded brass pole
B.lathe((0, 0.55, 0), [(0.05 * K, 0.0), (0.05 * K, 1.0)], 'brass', uv='cylY', tint=(1.1, 1.0, 0.8), **OCT)
for y in (0.6, 0.9, 1.2, 1.5):
    B.lathe((0, y, 0), [(0.062 * K, 0.0), (0.062 * K, 0.05)], 'brass', tint=(0.85, 0.75, 0.55), **OCT)
# ------------------------------------------------------------------ the burner: a brass plate, a glass column, the flame (anim0)
B.blk((0, 1.575, 0), (0.3, 0.05, 0.3), 'brass', bev=0.012, tint=(0.85, 0.75, 0.55))
R = 0.145
for i in range(8):
    a0, a1 = math.radians(22.5 + 45 * i), math.radians(22.5 + 45 * (i + 1))
    p0 = (math.cos(a0) * R * K, math.sin(a0) * R * K)
    p1 = (math.cos(a1) * R * K, math.sin(a1) * R * K)
    GL.quad([(p1[0], 1.6, p1[1]), (p0[0], 1.6, p0[1]), (p0[0], 1.9, p0[1]), (p1[0], 1.9, p1[1])], 'glass', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
for (x, z) in ((R, 0), (-R, 0), (0, R), (0, -R)):
    B.box((x * 1.0, 1.75, z * 1.0), (0.018, 0.3, 0.018), 'brass', tint=(1.1, 1.0, 0.8))
F.lathe((0, 1.6, 0), [(0.07 * K, 0.0), (0.075 * K, 0.1), (0.06 * K, 0.2), (0.03 * K, 0.28), (0.0, 0.3)], 'lamp', tint=(1.0, 0.65, 0.3), **OCT)
F.lathe((0, 1.61, 0), [(0.04 * K, 0.0), (0.045 * K, 0.08), (0.0, 0.18)], 'lamp', tint=(1.0, 0.95, 0.7), **OCT)
# ------------------------------------------------------------------ the mushroom reflector + finial
B.lathe((0, 1.9, 0), [(0.48 * K, 0.0), (0.48 * K, 0.05), (0.45 * K, 0.07), (0.37 * K, 0.12), (0.23 * K, 0.18), (0.0, 0.2)],
        'brass', tint=(1.1, 1.0, 0.8), **OCT)
B.lathe((0, 1.9, 0), [(0.0, 0.0), (0.48 * K, 0.0)], 'chrome', tint=(0.95, 0.95, 1.0), **OCT)  # the polished underside
B.lathe((0, 2.1, 0), [(0.05 * K, 0.0), (0.05 * K, 0.1), (0.0, 0.11)], 'brass', tint=(0.85, 0.75, 0.55), **OCT)
# ------------------------------------------------------------------ the glow ring under the cap (anim1)
mk = RG.mark()
RG.ring((0, 0, 0), (0, 0, 1), 0.28 * K, 0.36 * K, 0.04, 'lamp', sides=8, tint=(1.0, 0.7, 0.35))
RG.warp(mk, lambda p: p.__class__((p.x, 1.86 - p.z, p.y)))  # Rx(90): face down
for (x, z, c) in ((-0.42, 0.36, 'deco_tuft_a'), (0.42, -0.4, 'deco_tuft_b'), (0.4, 0.38, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
