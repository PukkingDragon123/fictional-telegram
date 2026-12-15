"""Beer cooler (restaurant `beercooler`, model `cooler`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: restaurantModels.js cooler. A chunky navy Daisy Beer cooler with a yellow base
stripe and a fat white lid (top y 0.8: the 'sticker:eh' decal), its front at z 0.25 under the
'logo:cooler' decal, side handles, a latch; bottles and an opener on the lid, a square ice bucket
with bottles beside it, bottle caps in the grass."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'cooler', 15
pt.MATS.setdefault('deco_navy', ('boards', 'lit', 0x2a4a8a))
pt.MATS.setdefault('deco_amber', ('trim', 'lit', 0x8a5a1a))
pt.MATS.setdefault('deco_bottle_g', ('trim', 'lit', 0x3a7a3a))
M = pt.Model(ID, seed=35)
B = M.obj('body')
rnd = M.rng


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def bottle(G, x, y, z, glass='deco_amber', lean=(0, 0)):
    G.box((x, y + 0.07, z), (0.055, 0.14, 0.055), glass, drop=('ny',), rot=(lean[0], 0, lean[1]))
    G.box((x, y + 0.08, z), (0.06, 0.05, 0.06), 'duck', drop=('ny', 'py'), rot=(lean[0], 0, lean[1]))  # the label band
    G.box((x, y + 0.17, z), (0.03, 0.06, 0.03), glass, drop=('ny',), rot=(lean[0], 0, lean[1]))
    G.box((x, y + 0.205, z), (0.035, 0.015, 0.035), 'brass', drop=('ny',), rot=(lean[0], 0, lean[1]))


# ------------------------------------------------------------------ the box: navy boards, a yellow stripe at the foot, a fat lid
B.blk((-0.05, 0.05, -0.027), (0.62, 0.1, 0.566), 'deco_navy', bev=0.02, drop=('ny',), tint=(0.75, 0.75, 0.8))
B.blk((-0.05, 0.15, -0.027), (0.62, 0.1, 0.566), 'duck', bev=0.015, drop=('ny', 'py'), tint=(1.0, 0.92, 0.6))
B.blk((-0.05, 0.4, -0.027), (0.6, 0.4, 0.546), 'deco_navy', bev=0.03, drop=('ny',), tint=(1, 1, 1), uv_rot90=True, wonk=0.003)
B.blk((-0.05, 0.69, -0.03), (0.8, 0.21, 0.66), 'enamel', bev=0.05, tint=(1.04, 1.04, 1.04), wonk=0.003)
B.box((-0.05, 0.6, 0.302), (0.76, 0.03, 0.02), 'trim_shade', drop=('nz',))  # the lid's lip
B.blk((-0.1, 0.62, 0.315), (0.08, 0.08, 0.04), 'chrome', bev=0.012)  # latch
for x in (-0.38, 0.28):  # side handles
    B.blk((x, 0.5, -0.03), (0.05, 0.08, 0.22), 'enamel', bev=0.015, tint=(0.92, 0.92, 0.9))
# ------------------------------------------------------------------ on the lid: two bottles, an opener
bottle(B, -0.3, 0.79, -0.15)
bottle(B, -0.12, 0.79, -0.05, 'deco_bottle_g', (0, -6))
B.box((0.08, 0.8, -0.16), (0.1, 0.014, 0.03), 'chrome', rot=(0, 20, 0))
B.box((0.16, 0.802, -0.19), (0.07, 0.02, 0.035), 'wood_dark', rot=(0, 20, 0))
# ------------------------------------------------------------------ the ice bucket behind-right: square tin, ice, bottles
B.blk((0.34, 0.14, -0.42), (0.22, 0.28, 0.22), 'chrome', bev=0.025, axis='y', drop=('ny',), tint=(0.8, 0.82, 0.86))
B.box((0.34, 0.27, -0.42), (0.25, 0.03, 0.25), 'chrome', drop=('ny',), tint=(1.0, 1.0, 1.04))
B.box((0.34, 0.29, -0.42), (0.18, 0.02, 0.18), 'glassware', drop=('ny',), tint=(1.1, 1.15, 1.2))
for (dx, dz) in ((-0.03, 0.02), (0.04, -0.03)):
    B.box((0.34 + dx, 0.31, -0.42 + dz), (0.05, 0.04, 0.05), 'fabric_white', rot=(10, 30, 0))
bottle(B, 0.31, 0.22, -0.44, lean=(8, 10))
bottle(B, 0.38, 0.22, -0.39, lean=(-6, -12))
# ------------------------------------------------------------------ bottle caps in the grass
for (x, z) in ((-0.42, 0.32), (-0.32, 0.4)):
    B.box((x, 0.006, z), (0.03, 0.012, 0.03), 'brass', rot=(0, rnd.uniform(0, 45), 0))
for (x, z, c) in ((-0.42, 0.3, 'deco_tuft_a'), (0.36, 0.3, 'deco_tuft_b'), (-0.45, -0.38, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.2), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
