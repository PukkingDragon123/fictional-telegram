"""The Bear Mine entrance (miningModels.js makeMineEntrance, the quarry, once built): a cliff of
chunky stacked rock with a squared tunnel mouth, a heavy timber portal (two posts, a doubled cap beam,
knee braces, a stepped header), the BEAR MINE board hung under the cap on chains, rails and sleepers
running out of the dark onto a gravel apron, a little ore cart, a hanging lantern on an iron bracket
(node 'lantern', rides the voxel lantern group that sways), a pick and a shovel against the rock.

Voxel space (VC 0.1, pivot 0): rock face x -1.3..1.4 up to ~1.8, front at z 0; tunnel x -0.5..0.6,
1.0 high + arch to 1.4; posts at x -0.55 / 0.55, cap at 1.3..1.5; sign y 1.5..1.95 (z 0.2);
rails at x -0.25 / 0.2 from z -0.6 to 1.5. Hooked in miningModels.js makeMineEntrance.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'w_mine'
BUDGET_KB = 40
pt.MATS.setdefault('cart_red', ('metal', 'lit', 0xa83a2a))

M = pt.Model(ID, seed=77)
B = M.obj('body')
G = M.obj('glow', cast=False)
LN = M.obj('lantern', pivot=(0.62, 1.32, 0.18))
rnd = M.rng
HX0, HX1, HTOP = -0.5, 0.6, 1.32

# ------------------------------------------------------------------ gravel apron, the cliff, the dark inside
B.blk((0.0, 0.012, 0.38), (1.9, 0.025, 0.8), 'soil', bev=0.0, drop=('ny',), tint=(0.9, 0.88, 0.85))
for i in range(14):
    x, z = rnd.uniform(-0.9, 0.9), rnd.uniform(0.05, 0.75)
    if abs(x) > 0.35:
        B.blk((x, 0.03, z), (0.07, 0.04, 0.06), 'stone', bev=0.012, rot=(0, rnd.uniform(0, 90), 0), tint=B.tint(0.1))
wk.rock_face(B, -1.35, 1.45, 0.02, 1.9, hole=(HX0, HX1, HTOP + 0.15), rows=4, depth=0.75)
B.blk((0.05, (HTOP + 0.2) / 2, -0.62), (1.2, HTOP + 0.2, 0.04), 'ink', bev=0.0)  # the dark at the back
for x in (HX0 - 0.03, HX1 + 0.03):  # tunnel side walls
    B.blk((x, HTOP / 2, -0.3), (0.06, HTOP, 0.62), 'stone_dark', bev=0.0, tint=(0.55, 0.55, 0.6))
B.blk((0.05, HTOP + 0.03, -0.3), (HX1 - HX0 + 0.1, 0.06, 0.62), 'stone_dark', bev=0.0, tint=(0.5, 0.5, 0.55))
for z in (-0.18, -0.45):  # sets of timber inside the tunnel
    for x in (HX0 + 0.04, HX1 - 0.04):
        B.box((x, HTOP / 2, z), (0.07, HTOP, 0.07), 'wood_deep', tint=(0.55, 0.5, 0.48))
    B.box((0.05, HTOP - 0.04, z), (HX1 - HX0, 0.07, 0.07), 'wood_deep', tint=(0.55, 0.5, 0.48))
wk.boulder(B, (-1.45, 0, -0.05), 0.32, mat='stone', h=0.4, tiers=2, chunks=1)
wk.boulder(B, (1.5, 0, -0.05), 0.35, mat='stone_dark', h=0.45, tiers=2, chunks=1)

# ------------------------------------------------------------------ the timber portal
for x in (-0.56, 0.62):
    B.beam((x, 0.0, 0.1), (x + rnd.uniform(-0.012, 0.012), 1.46, 0.1), 0.14, h=0.16, mat='logs', bev=0.02,
           ends='logend_sq_a', tint=(0.78, 0.68, 0.6))
    B.blk((x, 0.04, 0.1), (0.2, 0.08, 0.22), 'stone_warm', bev=0.02, drop=('ny',))  # footing stone
    for y in (0.35, 0.95):
        B.box((x, y, 0.185), (0.15, 0.03, 0.01), 'iron')  # straps
B.beam((-0.71, 1.4, 0.1), (0.77, 1.39, 0.1), 0.14, h=0.2, mat='logs', bev=0.025, ends='logend_sq_a', tint=(0.78, 0.68, 0.6))
B.beam((-0.79, 1.52, 0.08), (0.85, 1.53, 0.08), 0.1, h=0.24, mat='logs', bev=0.02, ends='logend_sq_a', tint=(0.6, 0.52, 0.46))
B.blk((0.03, 1.6, 0.06), (1.2, 0.07, 0.18), 'wood_deep', bev=0.015)
for (x, w, hh, z) in ((-0.62, 0.55, 0.42, -0.25), (0.0, 0.6, 0.5, -0.3), (0.62, 0.5, 0.38, -0.22), (-0.2, 0.5, 0.3, -0.55),
                      (0.35, 0.55, 0.32, -0.6)):  # rock over the mouth
    B.blk((x, 1.6 + hh / 2, z), (w, hh, 0.5), 'stone' if x < 0.3 else 'stone_dark', bev=0.035,
          rot=(rnd.uniform(-3, 3), rnd.uniform(-8, 8), rnd.uniform(-4, 4)), tint=B.tint(0.08))
B.blk((-0.1, 2.06, -0.3), (0.4, 0.035, 0.3), 'moss', bev=0.01)
for s in (-1, 1):  # knee braces
    x0 = -0.56 if s < 0 else 0.62
    B.beam((x0 - s * 0.06, 1.08, 0.13), (x0 - s * 0.32, 1.33, 0.13), 0.07, h=0.07, mat='wood_deep', bev=0.01)
for x in (-0.4, 0.46):
    B.box((x, 1.4, 0.205), (0.03, 0.03, 0.01), 'iron')

# ------------------------------------------------------------------ the BEAR MINE board on chains
for x in (-0.36, 0.42):
    for k in range(3):
        B.box((x, 1.32 - k * 0.05, 0.2), (0.02, 0.035, 0.02), 'iron')
w, h = wk.sign(B, (0.03, 1.12, 0.215), 'world_bearmine', width=0.95)
B.blk((0.03, 1.12, 0.195), (w + 0.04, h + 0.04, 0.035), 'wood_deep', bev=0.01)

# ------------------------------------------------------------------ rails, sleepers, the ore cart
for z in [-0.55 + k * 0.2 for k in range(11)]:
    B.blk((-0.02, 0.02, z), (0.62, 0.04, 0.07), 'wood_deep', bev=0.008, rot=(0, rnd.uniform(-4, 4), 0), tint=B.tint(0.1))
for x in (-0.24, 0.2):
    B.box((x, 0.06, 0.45), (0.035, 0.04, 2.05), 'iron_light')
cz = 0.95
B.blk((-0.02, 0.27, cz), (0.44, 0.24, 0.32), 'cart_red', bev=0.025, tint=B.tint(0.04))
B.blk((-0.02, 0.4, cz), (0.48, 0.04, 0.36), 'iron', bev=0.01)
for (x, z, m) in ((-0.12, 0.9, 'stone'), (0.06, 0.98, 'stone_dark'), (-0.04, 1.02, 'brass'), (0.1, 0.88, 'stone')):
    B.blk((x, 0.44, z), (0.12, 0.08, 0.11), m, bev=0.02, rot=(rnd.uniform(-12, 12), rnd.uniform(0, 80), 0))
for x in (-0.22, 0.18):
    for z in (cz - 0.1, cz + 0.1):
        wk.octo(B, (x - 0.03, 0.1, z), (x + 0.03, 0.1, z), 0.065, 'iron')

# ------------------------------------------------------------------ pick and shovel against the rock, the lantern
B.beam((-0.95, 0.0, 0.18), (-0.85, 0.66, 0.05), 0.035, h=0.035, mat='wood_honey', bev=0.006)
B.beam((-0.98, 0.6, 0.06), (-0.72, 0.68, 0.06), 0.045, h=0.04, mat='iron', bev=0.008)
B.beam((0.9, 0.0, 0.2), (0.82, 0.7, 0.06), 0.03, h=0.03, mat='wood_honey', bev=0.006)
B.blk((0.91, 0.1, 0.2), (0.14, 0.18, 0.03), 'iron', bev=0.01, rot=(-10, 0, 6))
B.box((0.69, 1.3, 0.17), (0.12, 0.03, 0.03), 'iron')  # bracket
LN.box((0.62, 1.335, 0.18), (0.13, 0.03, 0.13), 'iron')
for dx in (-0.055, 0.055):
    for dz in (-0.055, 0.055):
        LN.box((0.62 + dx, 1.43, 0.18 + dz), (0.02, 0.18, 0.02), 'iron')
LN.box((0.62, 1.53, 0.18), (0.15, 0.03, 0.15), 'iron')
LN.box((0.62, 1.565, 0.18), (0.06, 0.04, 0.06), 'iron')
LN.box((0.62, 1.42, 0.18), (0.08, 0.13, 0.08), 'lamp')
wk.tufts(B, [(-1.1, 0.3), (1.15, 0.35), (-0.7, 0.62), (0.75, 0.7)], cards=('fern_a', 'flowers_b', 'fern_a'), s=0.8)

M.bake_opts = dict(ao_dist=0.4, ao_rays=24, ao_strength=0.55, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
