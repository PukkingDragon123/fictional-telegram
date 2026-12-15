"""Resort photo booth (rs_photo, 1 x 1), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel booth (src/entities/extra/resortModels.js rs_photo): a tall red booth
(x -0.4..0.4, z -0.4..0.2, y 0.1..1.8) with gold corners on a stone base, a doorway on the front left
(dark inside, a stool), the photo slot and a sample strip on the right, the PHOTO marquee with bulbs.
Nodes ride the facility's named parts:
  sign (pivot 0, 2, 0.2)              the PHOTO letters on the marquee (lit twin shines at night)
  flash (pivot 0.375, 2.325, 0.175)   the flash bulb burst (shown for a moment per photo)
  curtain (pivot -0.325, 1.375, 0.175) the maroon curtain over the doorway (scrunches left when open)
  closed                               the CLOSED sign
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_photo'
M, B, G, rnd = model(ID, seed=38)
SIGN = M.obj('sign', pivot=(0.0, 2.0, 0.2))
FLASH = M.obj('flash', pivot=(0.375, 2.325, 0.175), cast=False)
CUR = M.obj('curtain', pivot=(-0.325, 1.375, 0.175))
CLOSED = M.obj('closed', pivot=(-0.1, 1.2, 0.3), cast=False)

# ------------------------------------------------------------------ base + the red booth
B.blk((0.0, 0.05, -0.05), (0.84, 0.1, 0.74), 'stone_warm', bev=0.03, drop=('ny',), tint=B.tint(0.05))
B.blk((0.0, 0.95, -0.22), (0.78, 1.7, 0.36), 'rs_redb', bev=0.02, axis='y', drop=('ny',), tint=(0.95, 0.92, 0.92))  # back half
B.blk((0.25, 0.95, 0.1), (0.28, 1.7, 0.2), 'rs_redb', bev=0.02, axis='y', drop=('ny', 'nz', 'nx'), tint=(0.98, 0.95, 0.95))  # right front
B.blk((-0.1, 1.6, 0.1), (0.44, 0.4, 0.2), 'rs_redb', bev=0.02, axis='x', drop=('nz', 'px'), tint=(0.98, 0.95, 0.95))  # over the doorway
B.blk((-0.365, 0.95, 0.1), (0.07, 1.7, 0.2), 'rs_redb', bev=0.015, axis='y', drop=('ny', 'nz', 'px'), tint=(0.98, 0.95, 0.95))
B.box((-0.1, 0.75, -0.035), (0.42, 1.3, 0.02), 'rs_plum', drop=('nz', 'ny'))  # inside
B.blk((-0.2, 0.2, -0.13), (0.18, 0.2, 0.16), 'walnut', bev=0.02, drop=('ny',), tint=(0.7, 0.62, 0.6))  # stool
for y, t in ((0.14, 0.75), (1.77, 0.75)):  # darker bands top and bottom
    B.blk((0.0, y, -0.1), (0.82, 0.08, 0.64), 'rs_redb', bev=0.02, axis='x', tint=(t, t * 0.9, t * 0.9))
for x in (-0.4, 0.4):
    for z in (-0.4, 0.2):
        post(B, x, z, 0.1, 1.8, 0.08, 'rs_gold', drop=('ny', 'px' if x < 0 else 'nx', 'pz' if z < 0 else 'nz'))
# photo slot + gold surround, the sample strip
B.blk((0.25, 0.6, 0.215), (0.28, 0.14, 0.03), 'rs_gold', bev=0.01, drop=('nz',))
B.box((0.25, 0.6, 0.232), (0.2, 0.03, 0.01), 'soot', drop=('nz',))
B.box((0.25, 1.05, 0.21), (0.17, 0.5, 0.02), 'rs_gold', drop=('nz',))
sign(B, 'resort_strip', (0.25, 1.05, 0.222), size=(0.14, 0.46))
# ------------------------------------------------------------------ the marquee: plum board, gold frame, bulbs
B.box((0.0, 1.85, 0.12), (0.06, 0.1, 0.06), 'rs_gold', drop=('ny',))
B.blk((0.0, 1.98, 0.13), (1.1, 0.44, 0.1), 'rs_plum', bev=0.02, axis='x', tint=(1, 1, 1))
B.blk((0.0, 2.21, 0.13), (1.14, 0.05, 0.12), 'rs_gold', bev=0.015, axis='x', tint=(1, 0.95, 0.85))
B.blk((0.0, 1.75, 0.13), (1.14, 0.05, 0.12), 'rs_gold', bev=0.015, axis='x', tint=(0.9, 0.85, 0.75))
for i in range(7):
    G.box((-0.48 + i * 0.16, 2.26, 0.17), (0.05, 0.05, 0.05), 'rs_bulb', drop=('ny',))
B.box((0.375, 2.25, 0.15), (0.03, 0.1, 0.03), 'iron', drop=('ny',))  # flash stalk
B.blk((0.375, 2.32, 0.15), (0.1, 0.06, 0.06), 'chrome', bev=0.012)
tufts(B, [(-0.47, 0.38), (0.46, 0.37), (0.47, -0.45)], s=0.8)

# ------------------------------------------------------------------ PHOTO letters (sign), the flash, the curtain
sign(SIGN, 'resort_photo', (0.0, 1.98, 0.183), size=(1.04, 0.37))
SIGN.card((0.0, 1.98, 0.187), (1.04, 0.37), 'resort_photo_glow', mat='cards_lamp')
FLASH.box((0.375, 2.32, 0.185), (0.12, 0.1, 0.012), 'rs_bulb', tint=(1.25, 1.25, 1.25))
for (dx, dy) in ((-0.1, 0), (0.1, 0), (0, 0.09)):
    FLASH.box((0.375 + dx, 2.32 + dy, 0.19), (0.04, 0.04, 0.01), 'rs_bulb', tint=(1.2, 1.15, 0.9))
for i in range(4):  # velvet pleats
    x = -0.31 + i * 0.105
    CUR.blk((x, 0.79, 0.19 + (0.015 if i % 2 else 0)), (0.11, 1.19, 0.04), 'velvet', bev=0.015, axis='y',
            tint=CUR.tint(0.05, (1.0, 0.85, 0.95) if i % 2 else (0.9, 0.78, 0.86)), drop=('ny',))
CUR.blk((-0.12, 1.42, 0.2), (0.52, 0.04, 0.04), 'rs_gold', bev=0.01, axis='x')

# ------------------------------------------------------------------ CLOSED sign over the doorway
CLOSED.box((-0.1, 1.21, 0.3), (0.1, 0.008, 0.008), 'rs_rope')
sign(CLOSED, 'resort_closed', (-0.1, 1.11, 0.31), size=(0.56, 0.17))

finish(M, ID, 20)
