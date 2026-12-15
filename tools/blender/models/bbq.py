"""BBQ grill (restaurant `bbq`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: restaurantModels.js bbq. A red barrel grill (an octagonal half-barrel along x,
rim y 0.8, front z 0.25 for the 'plate:bbq' decal) on iron legs with a mesh shelf and a charcoal
bag ('label:coal' decal on its front, z 0.05); food on the grate (card); a side shelf with the
sauce bottle ('label:sauce' on its +x face, x 0.45), spatula and buns.
part0 = the coals (flicker, pivot (-0.1, 0.5, -0.05)); part1 = the lid standing open behind
(sway about x, pivot (-0.1, 0.8, -0.4))."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'bbq', 15
pt.MATS.setdefault('deco_grill_red', ('boards', 'lit', 0xc83a2a))
M = pt.Model(ID, seed=27)
B = M.obj('body')
C = M.obj('part0', pivot=(-0.1, 0.5, -0.05), cast=False)  # coals
L = M.obj('part1', pivot=(-0.1, 0.8, -0.4))  # lid
rnd = M.rng


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


X0, X1, ZC, YA, R = -0.45, 0.25, -0.05, 0.8, 0.3  # barrel ends, axis (z, y), flat-side distance
t = math.tan(math.pi / 8) * R
# ------------------------------------------------------------------ legs, mesh shelf, wheels
for x in (-0.4, 0.2):
    for z in (-0.3, 0.2):
        B.box((x, 0.27, z), (0.05, 0.54, 0.05), 'iron', drop=('ny',))
B.box((-0.1, 0.25, -0.05), (0.62, 0.025, 0.52), 'iron', drop=(), tint=(1.3, 1.3, 1.35))
for z in (-0.18, -0.05, 0.08):
    B.box((-0.1, 0.27, z), (0.62, 0.012, 0.02), 'iron', drop=('ny',), tint=(0.8, 0.8, 0.85))
for x in (-0.4, 0.2):
    B.blk((x, 0.05, 0.3), (0.04, 0.1, 0.1), 'soot', bev=0.02, axis='x')
B.blk((-0.2, 0.42, -0.08), (0.28, 0.3, 0.24), 'paper', bev=0.035, axis='y', drop=('ny',), tint=(0.9, 0.82, 0.7), lean=(0.01, 0.01))  # coal bag
B.box((-0.2, 0.585, -0.08), (0.2, 0.04, 0.16), 'paper', drop=('ny',), rot=(0, 0, 8), tint=(0.8, 0.72, 0.6))
# ------------------------------------------------------------------ the barrel: lower half of an octagon swept along x, open on top
prof = [(0.0, R), (-t, R), (-R, t), (-R, -t), (-t, -R), (0.0, -R)]
B.prism((X0, YA, ZC), (X1, YA, ZC), prof, 'deco_grill_red', names=['a', 'b', 'c', 'd', 'e', 'chord'], drop=('chord',), tint=(1, 1, 1), wonk=0.003)
B.prism((X0 - 0.012, YA - 0.02, ZC), (X1 + 0.012, YA - 0.02, ZC), [(0.02, R + 0.022), (-0.02, R + 0.022), (-0.02, -R - 0.022), (0.02, -R - 0.022)],
        'iron', names=['f', 'b', 'k', 't'], drop=('t',), tint=(1.2, 1.2, 1.25))  # rim band (its top open: the coals show)
for x in (X0 - 0.02, X1 + 0.02):  # vent knobs
    B.box((x, 0.62, ZC), (0.03, 0.06, 0.08), 'iron')
# grate: bars across, food card on top
for k in range(6):
    B.box((-0.1, YA - 0.015, ZC - 0.22 + k * 0.088), (X1 - X0 - 0.04, 0.012, 0.018), 'chrome', drop=('ny',), tint=(0.8, 0.8, 0.85))
w, h = pt.card_size('deco_grill', 96)
B.card((-0.1, YA + 0.004, ZC), (w * 1.1, h * 1.1), 'deco_grill', normal=(0, 1, 0), up=(0, 0, -1))
for (x, z) in ((0.05, 0.12), (-0.25, -0.18)):  # a couple of chunky sausages proud of the grate
    B.blk((x, YA + 0.025, z), (0.12, 0.04, 0.045), 'clay', bev=0.015, drop=('ny',), tint=(0.85, 0.55, 0.45), rot=(0, rnd.uniform(-20, 20), 0))
# ------------------------------------------------------------------ side shelf: sauce bottle, spatula, a plate of buns
B.blk((0.36, YA - 0.03, -0.05), (0.2, 0.05, 0.4), 'wood', bev=0.012, tint=B.tint(0.05))
B.box((0.3, 0.7, -0.05), (0.03, 0.14, 0.03), 'iron', drop=('ny',))
B.box((0.4, YA + 0.1, -0.1), (0.09, 0.16, 0.08), 'velvet', drop=('ny',), tint=(1.1, 0.8, 0.7))  # sauce: +x face at 0.445
B.box((0.4, YA + 0.2, -0.1), (0.035, 0.05, 0.035), 'enamel', drop=('ny',))
B.box((0.35, YA + 0.012, 0.1), (0.14, 0.02, 0.12), 'enamel', drop=('ny',))
for (dx, dz) in ((-0.03, -0.02), (0.03, 0.025)):
    B.blk((0.35 + dx, YA + 0.045, 0.1 + dz), (0.07, 0.05, 0.07), 'wood_honey', bev=0.02, drop=('ny',), tint=(1.15, 0.95, 0.7))
B.box((0.32, YA + 0.01, -0.22), (0.16, 0.012, 0.03), 'chrome', rot=(0, 30, 0))
B.box((0.4, YA + 0.012, -0.27), (0.06, 0.016, 0.045), 'wood_dark', rot=(0, 30, 0))
# ------------------------------------------------------------------ part0: the coal bed glowing under the grate
C.box((-0.1, 0.69, ZC), (X1 - X0 - 0.03, 0.11, 2 * R - 0.03), 'lamp', drop=('ny',), tint=(1.3, 0.55, 0.2))
for k in range(5):
    C.box((-0.32 + k * 0.11, 0.75, ZC + rnd.uniform(-0.12, 0.12)), (0.07, 0.03, 0.07), 'lamp', drop=('ny',), tint=(1.3, 0.9, 0.4))
# ------------------------------------------------------------------ part1: the lid, the barrel's top half swung open on its back hinge
HY, HZ, TH = YA, ZC - R, math.radians(104)


def _open(p):
    dy, dz = p.y - HY, p.z - HZ
    p.y = HY + dy * math.cos(TH) + dz * math.sin(TH)
    p.z = HZ - dy * math.sin(TH) + dz * math.cos(TH)
    return p


mk = L.mark()
L.prism((X0, YA, ZC), (X1, YA, ZC), [(0.0, -R), (t, -R), (R, -t), (R, t), (t, R), (0.0, R)], 'deco_grill_red', tint=(0.95, 0.95, 0.95), wonk=0.003)
L.box((-0.1, YA - 0.003, ZC), (X1 - X0 - 0.04, 0.006, 2 * R - 0.04), 'deco_grill_red', tint=(0.82, 0.76, 0.76))  # the sooty inside
L.box((-0.1, YA + R * 0.55, ZC + R + 0.035), (0.22, 0.03, 0.03), 'chrome')  # handle on its front
for x in (-0.19, -0.01):
    L.box((x, YA + R * 0.55, ZC + R + 0.015), (0.025, 0.025, 0.03), 'chrome')
L.box((-0.1, YA + R * 1.0 + 0.012, ZC - 0.06), (0.06, 0.024, 0.06), 'enamel')  # thermometer on the crown
L.warp(mk, _open)

# grass
for (x, z, c) in ((0.38, 0.36, 'deco_tuft_a'), (-0.44, 0.38, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.5, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
