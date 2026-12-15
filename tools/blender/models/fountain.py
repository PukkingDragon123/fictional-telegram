"""Leaping fish fountain (decor `fountain`, decorModels.js fountain, 1 x 1, placed in water), painted
blocky (tools/blender/STYLE.md). Built for a pond 0.9 deep (surface y 0.9). A mossy rock pile from below
the floor (y -0.4) up past the surface to y 1.3, a bronze fish leaping off it in an arc (tail on the rock,
mouth to the sky at y 2.2, verdigris streaks, fins, eyes), and the spout on 'part0' (flicker, pivot
(0.2, 2.3, -0.05)): a jet up out of the mouth arcing over to splash on the water at x 0.6."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'fountain', 20
pt.MATS.setdefault('deco_bronze', ('metal', 'lit', 0xb0682a))
pt.MATS.setdefault('deco_verdi', ('metal', 'lit', 0x5aa890))
M = pt.Model(ID, seed=89)
B = M.obj('body')
rnd = M.rng
SURF, BOT = 0.9, -0.4
CX, CZ = -0.05, -0.05
SP = M.obj('part0', pivot=(0.2, 2.3, -0.05), cast=False)
BZ = 'deco_bronze'

# ------------------------------------------------------------------ the rock pile
B.blk((CX, (BOT + SURF) / 2, CZ), (0.7, SURF - BOT, 0.66), 'stone_dark', bev=0.06, wonk=0.012, rot=(0, 8, 0), tint=B.tint(0.05, (0.9, 0.95, 0.95)))
for (x, z, sx, sz, y, h, r) in ((0.0, 0.0, 0.62, 0.56, SURF + 0.07, 0.16, -10), (-0.05, -0.04, 0.44, 0.4, SURF + 0.2, 0.14, 25),
                                (-0.1, 0.0, 0.26, 0.26, SURF + 0.32, 0.12, 5)):
    B.blk((CX + x, y, CZ + z), (sx, h, sz), 'stone', bev=0.045, wonk=0.01, rot=(0, r, 0), tint=B.tint(0.07))
for (x, z, s, y) in ((0.2, 0.18, 0.18, SURF + 0.155), (-0.24, 0.12, 0.14, SURF + 0.155), (0.0, -0.2, 0.16, SURF + 0.28), (-0.12, 0.08, 0.12, SURF + 0.39)):
    B.blk((CX + x, y, CZ + z), (s, 0.022, s * 0.8), 'moss', bev=0.008, rot=(0, rnd.uniform(0, 90), 0), wonk=0.004, tint=B.tint(0.08))
# ------------------------------------------------------------------ the bronze fish: tail on the rock, arcing up to the mouth
FY = SURF + 0.4
B.blk((-0.3, FY + 0.12, CZ), (0.06, 0.2, 0.16), BZ, bev=0.02, rot=(0, 0, 20), tint=(0.95, 0.9, 0.9))   # tail fin
for s in (-1, 1):
    B.blk((-0.36, FY + 0.24, CZ + s * 0.04), (0.05, 0.12, 0.05), BZ, bev=0.015, rot=(0, 0, 35), tint=(0.85, 0.82, 0.8))
segs = [((-0.25, FY + 0.15), 0.14), ((-0.15, FY + 0.27), 0.17), ((-0.05, FY + 0.42), 0.2), ((0.05, FY + 0.58), 0.2),
        ((0.12, FY + 0.72), 0.18), ((0.17, FY + 0.85), 0.15)]
for k in range(len(segs) - 1):
    (p0, w0), (p1, w1) = segs[k], segs[k + 1]
    B.beam((p0[0], p0[1], CZ), (p1[0], p1[1], CZ), (w0 + w1) / 2 * 0.9, (w0 + w1) / 2, mat=BZ, bev=0.03, up=(0, 0, 1),
           tint=(1.0 + 0.03 * k, 0.98 + 0.03 * k, 0.95))
B.blk((0.19, FY + 0.93, CZ), (0.12, 0.1, 0.13), BZ, bev=0.035, rot=(0, 0, 18), tint=(1.1, 1.08, 1.0))  # head, mouth up
B.blk((0.2, FY + 0.99, CZ), (0.07, 0.03, 0.08), 'soot', bev=0.008, rot=(0, 0, 18), tint=(1.2, 1.2, 1.2))  # open mouth
for s in (-1, 1):
    B.box((0.2, FY + 0.92, CZ + s * 0.066), (0.03, 0.03, 0.006), 'soot', tint=(1, 1, 1))        # eyes
    B.box((0.205, FY + 0.926, CZ + s * 0.069), (0.01, 0.01, 0.004), 'enamel', tint=(1, 1, 1))
    B.blk((0.02, FY + 0.5, CZ + s * 0.11), (0.1, 0.05, 0.05), BZ, bev=0.015, rot=(0, 0, -40), tint=(0.9, 0.85, 0.8))  # side fins
B.blk((-0.12, FY + 0.48, CZ), (0.1, 0.05, 0.03), BZ, bev=0.012, rot=(0, 0, 60), tint=(0.9, 0.85, 0.8))  # dorsal fin
for (x, y, l) in ((-0.15, FY + 0.27, 0.08), (0.04, FY + 0.56, 0.1), (0.13, FY + 0.76, 0.06)):  # verdigris streaks
    for s in (-1, 1):
        B.box((x, y, CZ + s * 0.088), (l, 0.03, 0.004), 'deco_verdi', rot=(0, 0, 50), tint=(1, 1, 1))
# ------------------------------------------------------------------ the spout (part0): jet up, arc over, fall, splash
jet = [(0.2, FY + 1.0), (0.21, FY + 1.12), (0.26, FY + 1.22), (0.35, FY + 1.26), (0.45, FY + 1.22), (0.53, FY + 1.1), (0.58, FY + 0.9),
       (0.6, FY + 0.6), (0.6, FY + 0.3), (0.6, SURF + 0.02)]
for k in range(len(jet) - 1):
    (x0, y0), (x1, y1) = jet[k], jet[k + 1]
    w = 0.05 if k < 6 else 0.04
    SP.beam((x0, y0, CZ), (x1, y1, CZ), w, w, mat='glassware', bev=0.01, tint=(0.85, 1.0, 1.1) if k % 2 else (1.05, 1.1, 1.15))
for (x, y) in ((0.1, FY + 1.18), (0.42, FY + 1.33), (0.66, FY + 1.02), (0.52, FY + 0.7)):  # droplets
    SP.box((x, y, CZ + rnd.uniform(-0.06, 0.06)), (0.025, 0.025, 0.025), 'foam', tint=(1, 1, 1))
for a in range(0, 360, 45):  # splash ring
    t = math.radians(a)
    SP.blk((0.6 + math.cos(t) * 0.1, SURF + 0.025, CZ + math.sin(t) * 0.1), (0.045, 0.05, 0.03), 'foam', bev=0.01,
           rot=(0, -a, 0), tint=(1, 1, 1))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
