"""Beaver Tool Box (1x1, facilityModels.toolbox): a honey-wood tool chest with its lid propped open
at the back (a saw hangs inside the lid), chisels, a pencil and a rolled plan poking out, a red
painted band, brass corners and hasp, the beaver-teeth emblem, a folding ruler on the rim, a big
mallet leaning on the front, a gnawed log, shavings and nails. (Variant 0 colours: red band.)
    <bvenv python> tools/blender/models/toolbox.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'toolbox'
M, B, G, rnd = model(ID, seed=31)
HONEY = (1.12, 0.98, 0.82)

# ------------------------------------------------------------------ the chest (open top) + lid propped at the back
B.blk((0, 0.03, 0), (0.82, 0.06, 0.42), 'wood_dark', bev=0.015, axis='x', drop=('ny',))
for z, s in ((-0.17, -1), (0.17, 1)):
    B.blk((0, 0.22, z), (0.8, 0.34, 0.07), 'wood_honey', bev=0.02, axis='x', drop=('ny',), tint=HONEY)
for x in (-0.37, 0.37):
    B.blk((x, 0.22, 0), (0.07, 0.34, 0.28), 'wood_honey', bev=0.02, axis='z', drop=('ny',), tint=HONEY)
B.box((0, 0.1, 0), (0.68, 0.02, 0.28), 'soil', tint=(0.6, 0.48, 0.42))
for x in (-0.38, 0.38):
    for z in (-0.18, 0.18):  # dark corner posts with brass caps
        B.box((x, 0.22, z), (0.075, 0.36, 0.075), 'wood_dark', drop=('ny',))
        if z > 0:
            for yb in (0.36, 0.07):
                B.box((x, yb, z + 0.03), (0.085, 0.05, 0.03), 'brass', drop=('nz',))
B.blk((0, 0.275, 0.205), (0.78, 0.05, 0.015), 'enamel', tint=(1.15, 0.45, 0.38))  # painted band
B.blk((0, 0.4, 0.205), (0.08, 0.1, 0.02), 'brass', bev=0.01, tint=(0.85, 0.75, 0.6))   # hasp
# beaver-teeth emblem: brown disc + two white teeth
B.blk((-0.04, 0.16, 0.21), (0.17, 0.14, 0.02), 'wood_dark', bev=0.03, tint=(1.1, 0.95, 0.85))
for x in (-0.07, -0.015):
    B.box((x, 0.12, 0.225), (0.045, 0.08, 0.015), 'paint_white')
for x in (-0.1, 0.04):
    B.box((x, 0.2, 0.225), (0.025, 0.025, 0.01), 'soot')
# the lid, standing open behind the chest, framed
B.blk((0, 0.7, -0.25), (0.8, 0.6, 0.06), 'wood_honey', bev=0.02, drop=('ny',), tint=(1.0, 0.9, 0.76))
for x in (-0.37, 0.37):
    B.box((x, 0.7, -0.25), (0.07, 0.6, 0.075), 'wood_dark', drop=('ny',))
B.blk((0, 0.97, -0.25), (0.8, 0.06, 0.075), 'wood_dark', bev=0.015)
# saw hung inside the lid: chrome blade with dark teeth, D-handle on the right, two pegs
B.blk((-0.13, 0.69, -0.205), (0.5, 0.2, 0.015), 'chrome', bev=0.005, drop=('nz',))
for k in range(5):
    B.box((-0.34 + k * 0.1, 0.58, -0.205), (0.05, 0.025, 0.016), 'iron', drop=('nz',))
B.blk((0.22, 0.65, -0.205), (0.14, 0.32, 0.03), 'wood', bev=0.02, tint=(1.0, 0.55, 0.35))
B.box((0.24, 0.65, -0.19), (0.06, 0.16, 0.02), 'wood_dark', tint=(0.3, 0.2, 0.2))
for x in (-0.3, 0.3):
    B.box((x, 0.87, -0.2), (0.04, 0.04, 0.04), 'iron', tint=(1.4, 1.4, 1.5))

# ------------------------------------------------------------------ chisels, pencil, the rolled plan
B.box((-0.25, 0.42, -0.05), (0.035, 0.12, 0.035), 'chrome')
B.box((-0.25, 0.52, -0.05), (0.05, 0.1, 0.05), 'enamel', tint=(1.15, 0.45, 0.38))
B.box((-0.15, 0.44, 0.02), (0.035, 0.14, 0.035), 'chrome')
B.box((-0.15, 0.55, 0.02), (0.05, 0.1, 0.05), 'enamel', tint=(1.2, 1.0, 0.4))
B.box((0.07, 0.47, -0.05), (0.035, 0.24, 0.035), 'enamel', tint=(1.2, 1.0, 0.35))
B.box((0.07, 0.6, -0.05), (0.035, 0.03, 0.035), 'fabric_pink')
B.lathe((0.18, 0.3, -0.08), [(0.05, 0), (0.05, 0.3)], 'paper', sides=8, phase=22.5, close_top=True, tint=(0.95, 0.98, 1.1))
B.box((0.18, 0.5, -0.08), (0.06, 0.03, 0.06), 'rs_blue', tint=(0.8, 0.9, 1.1))
# folding ruler over the front rim
for k in range(5):
    B.box((-0.27 + k * 0.1, 0.42, 0.18), (0.1, 0.02, 0.04), 'enamel', tint=(1.25, 1.1, 0.4) if k % 2 == 0 else (1.2, 1.0, 0.35))

# ------------------------------------------------------------------ the mallet: round head on the ground, handle up against the chest
B.lathe((0.39, 0.0, 0.32), [(0.13, 0.0), (0.13, 0.25)], 'wood_honey', sides=8, phase=22.5, close_top=True, tint=(1.15, 1.05, 0.9))
B.beam((0.32, 0.25, 0.3), (0.17, 0.66, 0.22), 0.05, 0.05, 'wood', bev=0.012, tint=(0.9, 0.7, 0.5))
# gnawed log lying on the left (hourglass bite), shavings and nails
B.beam((-0.5, 0.12, 0.33), (-0.43, 0.12, 0.33), 0.22, 0.22, 'logs', bev=0.03, ends='logend_sq_a', tint=(0.62, 0.5, 0.42))
B.beam((-0.43, 0.12, 0.33), (-0.38, 0.12, 0.33), 0.12, 0.12, 'wood_honey', tint=(1.2, 1.1, 0.9))
B.beam((-0.38, 0.12, 0.33), (-0.26, 0.12, 0.33), 0.22, 0.22, 'logs', bev=0.03, ends='logend_sq_b', tint=(0.62, 0.5, 0.42))
for (x, z) in ((-0.15, 0.47), (0.05, 0.32), (-0.3, 0.47)):
    B.box((x, 0.015, z), (0.05, 0.03, 0.03), 'wood_honey', rot=(0, rnd.uniform(0, 90), 0), tint=(1.25, 1.15, 0.95))
for (x, z) in ((0.0, 0.42), (-0.05, 0.47)):
    B.box((x, 0.01, z), (0.06, 0.012, 0.012), 'chrome', rot=(0, rnd.uniform(0, 90), 0))
tufts(B, [(-0.47, -0.45), (0.47, -0.42), (0.46, 0.1), (-0.47, 0.05)], s=0.8)

finish(M, ID, 15)
