"""Cottage mailbox (decor `mailbox`, decorModels.js mailbox, 1 x 1), painted blocky
(tools/blender/STYLE.md). A red tunnel-top box along z (x -0.25..0.15, y 0.8..1.2: its flat -x side
carries the 'sticker:ebuy' decal at x -0.254), a darker door with a brass latch at the +z end, a letter
poking out the back, the red flag UP on the +x side, a cross brace on a wooden post. A board behind
the 'plank:reynard' name plank (front z -0.05), a stone foot with flowers and grass."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'mailbox', 15
pt.MATS.setdefault('deco_mail_red', ('boards', 'lit', 0xd23a2e))
pt.MATS.setdefault('deco_mail_redd', ('boards', 'lit', 0xa82a22))
M = pt.Model(ID, seed=74)
B = M.obj('body')
rnd = M.rng
CX = -0.05


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ stone foot + post + brace
for (x, z, s, r) in ((-0.12, -0.2, 0.12, 10), (0.04, -0.14, 0.1, -20), (-0.2, -0.06, 0.09, 35), (0.06, -0.3, 0.09, 60), (-0.1, 0.0, 0.08, -40)):
    B.blk((x, s * 0.3, z), (s, s * 0.6, s * 0.85), 'stone', bev=0.02, rot=(0, r, 0), wonk=0.006, drop=('ny',), tint=B.tint(0.08))
B.blk((CX, 0.45, -0.15), (0.19, 0.74, 0.19), 'wood', bev=0.02, axis='y', drop=('ny',), tint=B.tint(0.05, (0.95, 0.85, 0.75)))
B.blk((CX, 0.76, -0.15), (0.42, 0.06, 0.36), 'wood_dark', bev=0.015)
B.beam((CX - 0.07, 0.52, -0.06), (CX - 0.07, 0.75, -0.26), 0.04, 0.04, mat='wood_dark', bev=0.008)
# the backing board behind the Reynard name plank (decal 0.8 x 0.25 at y 0.3, z -0.046)
B.blk((CX, 0.3, -0.075), (0.84, 0.29, 0.045), 'wood_dark', bev=0.012, tint=(0.9, 0.85, 0.8))
for x in (CX - 0.34, CX + 0.34):
    B.box((x, 0.3, -0.051), (0.025, 0.025, 0.004), 'iron', drop=('nz',))
# ------------------------------------------------------------------ the tunnel-top box (flat sides at x -0.25 / 0.15)
R = 0.2
prof = [(0.8, -R), (1.02, -R), (1.02 + R * 0.55, -R * 0.72), (1.02 + R * 0.88, -R * 0.36), (1.02 + R * 0.95, 0.0),
        (1.02 + R * 0.88, R * 0.36), (1.02 + R * 0.55, R * 0.72), (1.02, R), (0.8, R)]
B.prism((CX, 0, -0.45), (CX, 0, 0.36), prof, 'deco_mail_red', tint=(1, 1, 1), wonk=0.002)
B.prism((CX, 0, -0.46), (CX, 0, -0.43), [(y - 0.012 if y > 0.9 else y - 0.01, z * 1.06) for (y, z) in prof], 'deco_mail_redd', tint=(1, 1, 1))  # back rim
# the door (+z), a bit proud, with a brass latch
B.prism((CX, 0, 0.36), (CX, 0, 0.39), [(y + (0.01 if y < 0.9 else 0.012), z * 1.07) for (y, z) in prof], 'deco_mail_redd', tint=(1, 1, 1))
B.blk((CX + 0.0, 1.06, 0.4), (0.05, 0.03, 0.03), 'brass', bev=0.008)
B.box((CX + 0.0, 1.0, 0.4), (0.018, 0.08, 0.018), 'brass')
# a letter poking out the back
B.blk((CX + 0.02, 1.02, -0.48), (0.18, 0.13, 0.012), 'paper', bev=0.004, rot=(-8, 0, 6), tint=(1.02, 0.98, 0.9))
B.box((CX + 0.02, 1.04, -0.487), (0.05, 0.035, 0.004), 'fabric_red', rot=(-8, 0, 6))
# ------------------------------------------------------------------ the red flag, UP, on the +x side
B.blk((0.175, 1.1, -0.1), (0.03, 0.46, 0.03), 'iron', bev=0.008, axis='y')
B.blk((0.17, 0.9, -0.1), (0.03, 0.05, 0.05), 'iron', bev=0.008)
B.poly([(0.19, 1.34, -0.09), (0.19, 1.34, 0.12), (0.19, 1.27, 0.15), (0.19, 1.2, 0.12), (0.19, 1.2, -0.09)], 'fabric_red',
       thick=0.016, normal=(1, 0, 0), tint=(1.1, 1.0, 1.0))
# ------------------------------------------------------------------ flowers + grass
w, h = pt.card_size('flowers_a', 110)
B.card((0.16, h / 2, 0.14), (w * 0.8, h), 'flowers_a', normal=(0.4, 0, 1), double=True)
B.card((-0.3, h / 2, -0.32), (w * 0.7, h), 'flowers_b', normal=(-1, 0, 0.3), double=True)
for (x, z, c) in ((-0.38, 0.2, 'deco_tuft_a'), (0.32, -0.36, 'deco_tuft_b'), (0.3, 0.36, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
