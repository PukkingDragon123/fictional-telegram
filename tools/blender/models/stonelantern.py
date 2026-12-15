"""Stone lantern (decor `stonelantern`, decorModels.js stonelantern, 1 x 1), painted blocky
(tools/blender/STYLE.md). A mossy granite toro centred on (-0.05, -0.05): base slab, step, a stout
pillar, a platform, a firebox with four corner posts and a candle glow behind window frames
('glow' node, y 0.8..1.0), a wide roof with upturned corners, a moss cap and a knob; ferns round the foot."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'stonelantern', 15
M = pt.Model(ID, seed=80)
B = M.obj('body')
G = M.obj('glow', cast=False)
rnd = M.rng
CX, CZ = -0.05, -0.05
ST = (1.02, 1.0, 0.96)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def stone(c, size, bev=0.025, tint=None, **kw):
    B.blk((CX + c[0], c[1], CZ + c[2]), size, 'stone', bev=bev, wonk=0.006, tint=tint or B.tint(0.05, ST), **kw)


# ------------------------------------------------------------------ base, step, pillar, platform
stone((0, 0.05, 0), (0.6, 0.1, 0.6), drop=('ny',), rot=(0, 3, 0))
stone((0, 0.15, 0), (0.42, 0.1, 0.42), rot=(0, -4, 0))
stone((0, 0.45, 0), (0.2, 0.52, 0.2), bev=0.03, axis='y', tint=B.tint(0.04, (0.96, 0.95, 0.92)))
for y in (0.24, 0.66):
    stone((0, y, 0), (0.25, 0.05, 0.25), bev=0.012)
stone((0, 0.75, 0), (0.42, 0.1, 0.42), rot=(0, 5, 0))
# ------------------------------------------------------------------ firebox: corner posts, window frames, glow inside, a lintel
for sx in (-1, 1):
    for sz in (-1, 1):
        stone((sx * 0.155, 0.95, sz * 0.155), (0.09, 0.3, 0.09), bev=0.015, axis='y')
for (nx, nz) in ((0, 1), (0, -1), (1, 0), (-1, 0)):  # a window cross on each side
    sz = (0.24, 0.022, 0.022) if nx == 0 else (0.022, 0.022, 0.24)
    B.box((CX + nx * 0.16, 0.9, CZ + nz * 0.16), sz, 'wood_deep', tint=(0.7, 0.62, 0.55))
    B.box((CX + nx * 0.16, 0.9, CZ + nz * 0.16), (0.022, 0.2, 0.022), 'wood_deep', tint=(0.7, 0.62, 0.55))
G.box((CX, 0.9, CZ), (0.26, 0.21, 0.26), 'lamp', tint=(1.15, 0.95, 0.6))
G.box((CX, 0.86, CZ), (0.06, 0.08, 0.06), 'lamp', tint=(1.3, 1.25, 1.0))
stone((0, 1.11, 0), (0.42, 0.06, 0.42), bev=0.012)
# ------------------------------------------------------------------ wide roof, corners turned up, moss cap, knob
stone((0, 1.17, 0), (0.78, 0.07, 0.78), bev=0.02, tint=B.tint(0.04, (0.95, 0.94, 0.9)))
for sx in (-1, 1):
    for sz in (-1, 1):
        B.blk((CX + sx * 0.37, 1.23, CZ + sz * 0.37), (0.13, 0.06, 0.06), 'stone', bev=0.015, rot=(0, -sx * sz * 45, sx * 25),
              tint=B.tint(0.04, (0.98, 0.97, 0.92)))
stone((0, 1.23, 0), (0.58, 0.06, 0.58), bev=0.02, rot=(0, 2, 0))
B.blk((CX + 0.02, 1.265, CZ - 0.01), (0.5, 0.025, 0.46), 'moss', bev=0.012, wonk=0.006, rot=(0, 8, 0), tint=B.tint(0.06))
for (x, z, s) in ((0.24, 0.2, 0.12), (-0.26, 0.18, 0.1)):  # moss dripping over the eaves
    B.blk((CX + x, 1.2, CZ + z), (s, 0.05, s * 0.8), 'moss', bev=0.012, rot=(0, rnd.uniform(0, 90), 0), tint=B.tint(0.06))
stone((0, 1.32, 0), (0.24, 0.1, 0.24), bev=0.025)
stone((0, 1.41, 0), (0.14, 0.08, 0.14), bev=0.025, rot=(0, 45, 0))
stone((0, 1.5, 0), (0.08, 0.1, 0.08), bev=0.03, rot=(0, 45, 0))
# ------------------------------------------------------------------ moss on the base, ferns + pebbles
B.blk((CX - 0.18, 0.105, CZ + 0.2), (0.2, 0.02, 0.14), 'moss', bev=0.008, rot=(0, 12, 0), tint=B.tint(0.06))
B.blk((CX + 0.2, 0.105, CZ - 0.12), (0.14, 0.02, 0.2), 'moss', bev=0.008, rot=(0, -20, 0), tint=B.tint(0.06))
w, h = pt.card_size('fern_a', 110)
for (x, z, a) in ((0.38, -0.05, 0.4), (-0.42, 0.15, 1.9)):
    for d in (a, a + math.pi / 2):
        B.card((x, h * 0.42, z), (w * 0.85, h * 0.85), 'fern_a', normal=(math.sin(d), 0, math.cos(d)), double=True)
for (x, z, c) in ((-0.4, 0.4, 'deco_tuft_b'), (0.4, -0.4, 'deco_tuft_a')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
