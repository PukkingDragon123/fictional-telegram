"""Beaver Snack Bar (1x1, farmModels.beaverbar): a half-log feeding trough on two stumps, gnawed stick
posts holding a thatched awning over the back half, the SNACK BAR board standing on the thatch,
a split-log bench in front, a glass tip jar on the front-right corner, wood chips and a gnawed stick.

The food pile (Slot) and the strike picket are voxel children of the farm rig: the generic hook
hides them (report: the lead keeps them). The voxel decals are plain meshes (hidden too), so the
sign, the beaver pictogram and the TIPS label are painted here at the decals' places.
    <bvenv python> tools/blender/models/beaverbar.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'beaverbar'
M, B, G, rnd = model(ID, seed=21)
GL = M.obj('glass', cast=False)
BARK = (0.62, 0.5, 0.42)

# ------------------------------------------------------------------ trough on two stumps
for x in (-0.3, 0.3):
    B.blk((x, 0.1, 0.0), (0.2, 0.2, 0.36), 'logs', bev=0.03, axis='y', drop=('ny',), tint=BARK, wonk=0.01)
# the half log: bark walls front and back, cut-wood rims on top, a floor at 0.3, log-end caps
for z, s in ((-0.155, -1), (0.155, 1)):
    B.blk((0, 0.36, z), (0.78, 0.2, 0.09), 'logs', bev=0.03, axis='x', tint=BARK, wonk=0.006)
    B.box((0, 0.475, z - s * 0.005), (0.76, 0.05, 0.08), 'wood_honey', drop=('ny',), tint=(1.05, 1.0, 0.95))
B.blk((0, 0.27, 0), (0.78, 0.07, 0.24), 'wood', bev=0.01, axis='x', drop=('ny',), tint=(0.8, 0.66, 0.56))
for x, s in ((-0.37, -1), (0.37, 1)):
    B.blk((x, 0.35, 0), (0.06, 0.3, 0.4), 'logs', bev=0.03, axis='x', ends=('logend_sq_a' if s < 0 else 'logend_sq_b'), tint=BARK)
for x in (-0.25, 0.25):  # rope lashing round the trough ends
    B.box((x, 0.38, 0.0), (0.05, 0.26, 0.44), 'rs_rope', drop=('ny',), tint=(1.05, 1.0, 0.9))
sign(B, 'resort_picto', (-0.05, 0.36, 0.207), size=(0.3, 0.17))

# ------------------------------------------------------------------ gnawed stick posts + thatched awning
for x in (-0.45, 0.45):
    for z, top in ((-0.25, 1.12), (0.05, 1.02)):
        B.blk((x, top / 2, z), (0.085, top, 0.085), 'logs', bev=0.02, axis='y', drop=('ny',), tint=(0.58, 0.46, 0.4), wonk=0.012)
        B.box((x, top + 0.03, z), (0.06, 0.06, 0.06), 'wood_honey', drop=('ny',), tint=(1.1, 1.0, 0.9))  # gnawed tip
# thatch: two stepped straw tiers sloping to the front, a ragged fringe, a ridge log at the back
B.blk((0, 1.2, -0.25), (1.08, 0.1, 0.32), 'rs_thatch', bev=0.035, axis='x', rot=(-8, 0, 0), sag=0.015, tint=(1.0, 0.95, 0.85))
B.blk((0, 1.1, 0.0), (1.1, 0.1, 0.24), 'rs_thatch', bev=0.035, axis='x', rot=(-10, 0, 0), sag=0.015, tint=(1.05, 1.0, 0.9))
for k in range(9):  # fringe tufts hanging off the front edge
    x = -0.48 + k * 0.12
    B.box((x, 1.03 - (k % 3) * 0.01, 0.105), (0.11, 0.07 + (k % 2) * 0.03, 0.05), 'straw', drop=('nz', 'py'),
          tint=(1.0, 0.92, 0.78), rot=(0, 0, rnd.uniform(-8, 8)))
B.blk((0, 1.27, -0.33), (0.95, 0.07, 0.07), 'rs_rope', bev=0.015, axis='x', tint=(0.85, 0.75, 0.6))  # tied bundle row
B.beam((-0.56, 1.3, -0.41), (0.56, 1.3, -0.41), 0.1, 0.1, 'logs', bev=0.025, ends='logend_sq_a', tint=BARK)

# ------------------------------------------------------------------ SNACK BAR board on the thatch
B.blk((0, 1.45, -0.16), (0.64, 0.32, 0.05), 'wood_dark', bev=0.015, drop=('nz',), tint=(0.9, 0.8, 0.75))
sign(B, 'resort_snackbar', (-0.0, 1.455, -0.13), size=(0.6, 0.283))
for x in (-0.27, 0.22):
    B.blk((x, 1.3, -0.22), (0.05, 0.22, 0.05), 'wood_dark', bev=0.01, drop=('ny',), rot=(20, 0, 0))

# ------------------------------------------------------------------ split-log bench in front
for x in (-0.25, 0.15):
    B.blk((x, 0.05, 0.4), (0.15, 0.1, 0.14), 'logs', bev=0.02, axis='y', drop=('ny',), tint=BARK)
B.blk((-0.05, 0.14, 0.4), (0.7, 0.09, 0.19), 'logs', bev=0.025, axis='x', ends='logend_sq_b', drop=('ny',), tint=BARK)
B.blk((-0.05, 0.19, 0.39), (0.66, 0.015, 0.15), 'wood_honey', drop=('ny',), tint=(1.1, 1.02, 0.92))
B.box((0.18, 0.21, 0.37), (0.05, 0.03, 0.05), 'moss')

# ------------------------------------------------------------------ the tip jar (front-right corner of the trough)
glass_box(GL, (0.375, 0.59, 0.125), (0.14, 0.18, 0.14))
B.blk((0.375, 0.53, 0.125), (0.12, 0.05, 0.12), 'brass', bev=0.015, tint=(1.15, 1.05, 0.7))
B.blk((0.375, 0.69, 0.125), (0.15, 0.03, 0.15), 'brass', bev=0.012)
B.blk((0.38, 0.715, 0.125), (0.05, 0.02, 0.05), 'brass', tint=(1.2, 1.1, 0.6))
sign(B, 'resort_tips', (0.375, 0.6, 0.198), size=(0.12, 0.05))

# ------------------------------------------------------------------ chips, a gnawed stick, grass
B.beam((-0.08, 0.025, -0.39), (0.24, 0.025, -0.38), 0.05, 0.05, 'logs', bev=0.012, ends='logend_sq_a', tint=BARK)
B.box((0.07, 0.07, -0.385), (0.02, 0.04, 0.02), 'leaf')
for k in range(5):
    x, z = rnd.uniform(-0.48, 0.48), rnd.choice((rnd.uniform(-0.48, -0.3), rnd.uniform(0.3, 0.48)))
    B.box((x, 0.01, z), (0.05, 0.02, 0.03), 'wood_honey', rot=(0, rnd.uniform(0, 90), 0), tint=(1.15, 1.05, 0.85))
tufts(B, [(-0.47, -0.47), (0.46, 0.44), (-0.46, 0.3)], s=0.8)

finish(M, ID, 15)
