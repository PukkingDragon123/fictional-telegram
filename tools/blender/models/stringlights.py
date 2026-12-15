"""String lights (decor `stringlights`, drawn by restaurantModels.js stringlights, footprint 2 x 1),
painted blocky (tools/blender/STYLE.md). Two square bark posts (x -0.9 / 0.8) with log-end caps in
clay planters with a flower each, iron hooks; part0 (sway about x, pivot (-0.1, 1.3, -0.1)) is a
sagging wire of warm glowing bulbs and, on a higher strand, a run of painted bunting."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'stringlights', 15
pt.MATS.setdefault('deco_wire', ('metal', 'lit', 0x4a4438))
pt.MATS.setdefault('deco_rope', ('trim', 'lit', 0xd8c090))
M = pt.Model(ID, seed=61)
B = M.obj('body')
P = M.obj('part0', pivot=(-0.1, 1.3, -0.1))
rnd = M.rng


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ the posts in their planters
for x, ln in ((-0.9, (0.012, 0.004)), (0.8, (-0.012, -0.004))):
    B.blk((x, 0.78, -0.1), (0.11, 1.56, 0.11), 'logs', bev=0.022, axis='y', ends='logend_sq_a', drop=('ny',), lean=ln, uv_rot90=True,
          tint=B.tint(0.05))
    B.blk((x, 0.1, -0.1), (0.3, 0.2, 0.3), 'clay', bev=0.025, drop=('ny',), tint=B.tint(0.05))
    B.blk((x, 0.21, -0.1), (0.33, 0.04, 0.33), 'clay', bev=0.012, tint=(0.88, 0.86, 0.84))
    B.box((x, 0.225, -0.1), (0.26, 0.01, 0.26), 'soil', drop=('ny',))
    sx = 1 if x < 0 else -1
    B.box((x + sx * 0.07, 1.36, -0.1), (0.04, 0.03, 0.03), 'iron')
    fw_, fh_ = pt.card_size('flowers_b', 64)
    B.card((x + sx * 0.06, 0.23 + fh_ * 0.35, -0.02), (fw_ * 0.4, fh_ * 0.7), 'flowers_b' if x < 0 else 'flowers_a', normal=(0, 0.2, 1),
           double=True)
# ------------------------------------------------------------------ part0: the bulb wire and the bunting strand
N = 10
XA, XB = -0.82, 0.72


def wire_y(t, top, dip):
    return top - math.sin(t * math.pi) * dip


pts = [(XA + (XB - XA) * i / N, wire_y(i / N, 1.36, 0.4), -0.1) for i in range(N + 1)]
for a, b in zip(pts, pts[1:]):
    P.beam(a, b, 0.016, 0.016, 'deco_wire', bev=0.0, caps=(False, False))
warm = [(1.3, 1.05, 0.55), (1.3, 0.85, 0.45), (1.3, 1.2, 0.8), (1.3, 0.75, 0.55)]
for i in range(1, N, 1):
    x, y, z = pts[i]
    P.box((x, y - 0.025, z), (0.03, 0.035, 0.03), 'iron', drop=('py',))
    P.blk((x, y - 0.075, z), (0.055, 0.07, 0.055), 'lamp', bev=0.012, tint=warm[i % 4])
pp = [(XA + (XB - XA) * i / 4, wire_y(i / 4, 1.5, 0.18), -0.2) for i in range(5)]
for a, b in zip(pp, pp[1:]):
    P.beam(a, b, 0.014, 0.014, 'deco_rope', bev=0.0, caps=(False, False))
pw, ph = pt.card_size('deco_pennants', 96)
for k, (a, b) in enumerate(zip(pp, pp[1:])):
    q = [(a[0], a[1] - ph * 0.95, a[2]), (b[0], b[1] - ph * 0.95, b[2]), (b[0], b[1], b[2]), (a[0], a[1], a[2])]
    P.quad(q, pt.sheet_mat('cards', 'deco_pennants'), uv=pt.card_sub('deco_pennants', 0.0 if k % 2 == 0 else 0.5, 0, 0.5 if k % 2 == 0 else 1.0, 1),
           double=True)
for (x, z, c) in ((-0.7, 0.2, 'deco_tuft_a'), (0.6, 0.22, 'deco_tuft_b'), (-1.05, -0.3, 'deco_tuft_b'), (0.95, -0.32, 'deco_tuft_a')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
