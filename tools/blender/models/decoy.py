"""Duck decoy (decor `decoy`, decorModels.js decoy, 1 x 1, placed in water), painted blocky
(tools/blender/STYLE.md). Built for a pond 0.9 deep (surface y 0.9). An anchor weight on the floor with
a cord up to the duck; the painted wooden mallard on 'part0' (bob, pivot (-0.1, 0.9, -0.1)), facing +x:
a grey body with a brown chest, blue speculum, white collar, green head, yellow bill and a black tail
with the drake's white curl."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'decoy', 15
pt.MATS.setdefault('deco_duck_grey', ('trim', 'lit', 0xc0bcb0))
pt.MATS.setdefault('deco_duck_head', ('trim', 'lit', 0x2a8a4a))
M = pt.Model(ID, seed=88)
B = M.obj('body')
SURF, BOT = 0.9, -0.4
D = M.obj('part0', pivot=(-0.1, SURF, -0.1))
CX, CZ = -0.05, -0.05

# ------------------------------------------------------------------ anchor weight + cord (the cord runs on below the floor)
B.blk((0.05, 0.08, 0.05), (0.16, 0.16, 0.16), 'iron', bev=0.03, tint=(1.1, 1.1, 1.15))
B.blk((0.05, 0.17, 0.05), (0.05, 0.03, 0.05), 'iron', bev=0.01)
B.beam((0.05, 0.18, 0.05), (-0.04, SURF - 0.08, -0.02), 0.012, 0.012, mat='paper', bev=0.003, tint=(0.95, 0.9, 0.75))
B.box((0.05, (BOT + 0.0) / 2, 0.05), (0.012, -BOT, 0.012), 'paper', tint=(0.95, 0.9, 0.75))
# ------------------------------------------------------------------ the mallard (part0), keel just under the surface
Y = SURF - 0.04
D.blk((CX, Y + 0.08, CZ), (0.62, 0.17, 0.36), 'deco_duck_grey', bev=0.07, tint=(1, 1, 1))              # body
D.blk((CX + 0.2, Y + 0.09, CZ), (0.18, 0.16, 0.34), 'clay', bev=0.06, tint=(0.8, 0.62, 0.55))         # brown chest
D.blk((CX - 0.03, Y + 0.13, CZ), (0.4, 0.09, 0.3), 'deco_duck_grey', bev=0.04, tint=(0.88, 0.86, 0.82))  # folded wings
for s in (-1, 1):
    D.box((CX - 0.07, Y + 0.12, CZ + s * 0.152), (0.14, 0.05, 0.006), 'fabric_blue', tint=(0.6, 0.75, 1.0))  # speculum
    D.box((CX - 0.07, Y + 0.145, CZ + s * 0.153), (0.14, 0.008, 0.004), 'enamel', tint=(1, 1, 1))
D.blk((CX - 0.31, Y + 0.13, CZ), (0.1, 0.07, 0.14), 'soot', bev=0.025, rot=(0, 0, 25), tint=(1.2, 1.2, 1.2))  # tail
D.blk((CX - 0.35, Y + 0.2, CZ), (0.04, 0.05, 0.04), 'enamel', bev=0.012, rot=(0, 0, -30), tint=(1, 1, 1))     # the curl
D.blk((CX + 0.25, Y + 0.18, CZ), (0.12, 0.04, 0.16), 'enamel', bev=0.015, tint=(1, 1, 1))                    # white collar
D.blk((CX + 0.27, Y + 0.28, CZ), (0.17, 0.17, 0.16), 'deco_duck_head', bev=0.05, tint=(1, 1, 1))              # green head
D.blk((CX + 0.4, Y + 0.25, CZ), (0.11, 0.04, 0.09), 'beer', bev=0.015, tint=(1.15, 1.1, 0.6))                # bill
for s in (-1, 1):
    D.box((CX + 0.31, Y + 0.31, CZ + s * 0.081), (0.03, 0.03, 0.004), 'soot', tint=(1, 1, 1))
    D.box((CX + 0.318, Y + 0.318, CZ + s * 0.083), (0.01, 0.01, 0.003), 'enamel', tint=(1, 1, 1))
D.box((CX + 0.27, Y + 0.365, CZ), (0.1, 0.006, 0.1), 'deco_duck_head', tint=(1.3, 1.4, 1.2))  # sheen
# a little ripple ring round the hull
for a in range(0, 360, 45):
    t = math.radians(a + 22.5)
    D.box((CX + math.cos(t) * 0.36, SURF + 0.004, CZ + math.sin(t) * 0.23), (0.08, 0.004, 0.022), 'foam', rot=(0, -a - 22.5 + 90, 0),
          tint=(1, 1, 1))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
