"""PR billboard (restaurant facility `prboard`, 2 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: facilityModels.js prboard. A big ad on two square posts with braces and stone
feet: the painted poster (a smiling bear in a suit giving a thumbs up, YUM!, five stars, a plate of
fish) in a fat honey frame (x -0.95..0.95, y 0.9..2.1), a plank catwalk under it with a paste
bucket and brush, a ladder up the left post, two goose-neck lamps that light the poster at night,
flowers at the feet. Glints: anim0, anim1 (see tipjar.py)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'prboard', 40
pt.MATS.setdefault('deco_lampshade', ('metal', 'lit', 0x2a5a3a))
M = pt.Model(ID, seed=49)
B = M.obj('body')
G = M.obj('glow', cast=False)
rnd = M.rng
VF = 0.05
fw = lambda x, y, z: ((x + 0.5) * VF, (y + 0.5) * VF, (z + 0.5) * VF)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


HON = (0.98, 0.9, 0.8)
# ------------------------------------------------------------------ posts, braces, stone feet, a ladder
for x, ln in ((-0.65, (0.01, 0.0)), (0.65, (-0.01, 0.0))):
    B.blk((x, 1.05, -0.05), (0.13, 2.1, 0.13), 'wood_dark', bev=0.025, axis='y', drop=('ny',), lean=ln, tint=B.tint(0.05))
    B.blk((x, 0.05, -0.05), (0.28, 0.1, 0.26), 'stone', bev=0.03, drop=('ny',), tint=B.tint(0.08), wonk=0.006)
    sx = 1 if x < 0 else -1
    B.beam((x, 0.25, -0.05), (x + sx * 0.5, 0.85, -0.05), 0.06, 0.06, 'wood_dark', bev=0.012, tint=B.tint(0.05))
for z in (-0.06, 0.06):  # ladder rails
    B.box((-0.83, 0.43, z), (0.035, 0.86, 0.035), 'wood_dark', drop=('ny',))
for y in (0.15, 0.3, 0.45, 0.6, 0.75):
    B.box((-0.83, y, 0), (0.03, 0.03, 0.12), 'wood_honey', tint=B.tint(0.05, HON))
# ------------------------------------------------------------------ the board: dark backing, poster card, fat honey frame
B.blk((0, 1.5, -0.025), (1.92, 1.22, 0.05), 'wood_dark', bev=0.0, drop=('pz',), tint=(0.85, 0.8, 0.78))
B.card((0, 1.5, 0.003), (1.82, 1.12), 'deco_poster', normal=(0, 0, 1), tint=(1.2, 1.2, 1.2))
for (cx, cy, sx, sy) in ((0, 0.92, 1.98, 0.08), (0, 2.08, 1.98, 0.08)):
    B.blk((cx, cy, 0.01), (sx + rnd.uniform(-0.02, 0.01), sy, 0.08), 'wood_honey', bev=0.02, sag=0.01 if cy > 1 else 0.0, segs=2,
          tint=B.tint(0.05, HON))
for cx in (-0.95, 0.95):
    B.blk((cx, 1.5, 0.01), (0.08, 1.12, 0.08), 'wood_honey', bev=0.02, axis='y', tint=B.tint(0.05, HON))
# ------------------------------------------------------------------ catwalk, its iron brackets, a paste bucket and brush
B.blk((0, 0.865, 0.1), (1.84, 0.05, 0.2), 'wood_honey', bev=0.012, uv_rot90=True, tint=B.tint(0.05, (0.9, 0.82, 0.74)))
B.box((0, 0.86, 0.2), (1.84, 0.07, 0.02), 'wood_dark')
for x in (-0.6, 0.0, 0.6):
    B.beam((x, 0.84, 0.17), (x, 0.74, -0.04), 0.02, 0.02, 'iron', bev=0.0)
B.blk((0.5, 0.95, 0.1), (0.11, 0.12, 0.11), 'chrome', bev=0.02, drop=('ny',), tint=(0.85, 0.87, 0.9))
B.box((0.5, 1.012, 0.1), (0.09, 0.01, 0.09), 'paper')
B.beam((0.5, 1.0, 0.1), (0.6, 1.17, 0.07), 0.02, 0.02, 'wood', bev=0.0)
B.box((0.6, 1.19, 0.07), (0.05, 0.05, 0.03), 'straw')
# ------------------------------------------------------------------ goose-neck lamps over the top (their glow faces the poster)
for x in (-0.55, 0.5):
    B.beam((x, 2.0, -0.03), (x, 2.2, -0.03), 0.03, 0.03, 'iron', bev=0.0)
    B.beam((x, 2.2, -0.03), (x, 2.22, 0.12), 0.03, 0.03, 'iron', bev=0.0)
    B.blk((x, 2.18, 0.15), (0.16, 0.08, 0.12), 'deco_lampshade', bev=0.02, rot=(25, 0, 0))
    G.box((x, 2.135, 0.17), (0.12, 0.012, 0.08), 'lamp', rot=(25, 0, 0))
# ------------------------------------------------------------------ flowers at the post feet, grass
w, h = pt.card_size('flowers_a', 64)
for (x, z, c) in ((-0.85, 0.17, 'flowers_a'), (0.72, 0.15, 'flowers_b')):
    B.card((x, h * 0.4, z), (w * 0.55, h * 0.8), c, normal=(0, 0.3, 1), double=True)
for (x, z, c) in ((-0.95, -0.4, 'deco_tuft_a'), (0.92, -0.38, 'deco_tuft_b'), (-0.4, 0.4, 'deco_tuft_b'), (0.35, 0.42, 'deco_tuft_a')):
    tuft(B, x, z, rnd.uniform(0.9, 1.2), c, rnd.uniform(0, 3))
for k, (x, y, z) in enumerate(((3, 34, 1), (15, 31, 1))):
    S = M.obj('anim%d' % k, pivot=fw(x, y, z), cast=False)
    sw, sh = pt.card_size('deco_sparkle', 96)
    S.card(fw(x, y, z), (sw * 1.3, sh * 1.3), 'deco_sparkle', mat='cards_lamp', normal=(0, 0, 1))

M.bake_opts = dict(ao_dist=0.4, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
