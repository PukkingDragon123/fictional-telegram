"""Resort spa room (rs_spa, 2 x 2), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel pavilion (src/entities/extra/resortModels.js rs_spa): a pale plank deck, a
teal back wall and side walls with half-height windows, white columns at the front, two massage tables
along z at x -0.5 / 0.45 (padded top y 0.45, a teal-striped towel: the bears lie on them), a back shelf
with two candles and a stack of river stones, a little table with a bowl of cucumbers and a jug, a
robe on a hook (left wall), bamboo in a square pot (front right), stepping stones out front.
Nodes ride the facility's named parts:
  roof (pivot 0, 1.4, -0.1)        the open pergola: beams and side rails (no slats: as the voxel)
  roof~v0..2 (same pivot)          the striped shade over the back, one per seed colour (painted.js keeps
                                   seed % 3 and renames it 'roof', so it rides the roof part too)
  spawall~v0..2                    the walls in the seed's colour (static)
  sign (pivot 0, 1.55, 0.95)   the SPA board on the front beam, lotus either side
  closed                        the CLOSED sign
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_spa'
M, B, G, rnd = model(ID, seed=44)
SIGN = M.obj('sign', pivot=(0, 1.55, 0.95))
CLOSED = M.obj('closed', pivot=(0, 1.25, 1.0), cast=False)
TEAL = (0.7, 1.0, 0.98)

# ------------------------------------------------------------------ deck, columns
B.blk((0.0, 0.05, -0.02), (2.0, 0.1, 1.96), 'rs_butterb', bev=0.025, axis='x', drop=('ny',), tint=(0.9, 0.89, 0.95), uv_rot90=True)  # 0xe0c898
for z in (-0.65, -0.35, -0.05, 0.25, 0.55, 0.85):  # the darker board every third row
    B.box((0.0, 0.102, z), (1.96, 0.008, 0.07), 'rs_butterb', drop=('ny',), tint=(0.8, 0.75, 0.75))
B.box((0.0, 0.04, 1.0), (1.6, 0.08, 0.12), 'rs_butterb', drop=('ny', 'nz'), tint=(0.84, 0.8, 0.82))  # the front step
for s in (-1, 1):
    post(B, s * 0.95, 0.85, 0.1, 1.4, 0.12, 'enamel', bev=0.025)  # front columns
    B.blk((s * 0.95, 0.14, 0.85), (0.18, 0.08, 0.18), 'enamel', bev=0.02, tint=(0.9, 0.92, 0.92))
    B.blk((s * 0.95, 1.36, 0.85), (0.18, 0.08, 0.18), 'enamel', bev=0.02, tint=(0.9, 0.92, 0.92))
# ------------------------------------------------------------------ the walls, in the seed's colour (voxel WALLC: aqua, blush, cream)
# [v34 resort] painted.js keeps the one 'spawall~v<seed % 3>'
for v, (mat, tw, tb) in enumerate((('rs_tealb', (1.1, 1.03, 1.03), (0.88, 0.92, 0.92)),
                                   ('rs_pinkb', (0.98, 1.35, 1.2), (0.89, 1.2, 1.08)),
                                   ('rs_creamb', (0.94, 0.96, 0.96), (0.85, 0.86, 0.85)))):
    W = M.obj('spawall~v%d' % v, pivot=(0, 0, 0))
    W.blk((0.0, 0.7, -0.95), (2.0, 1.2, 0.1), mat, bev=0.02, axis='x', drop=('ny',), tint=tw)  # back wall
    for y in (0.45, 0.85, 1.25):  # the darker plank every fourth row
        W.box((0.0, y, -0.897), (1.96, 0.09, 0.008), mat, drop=('ny', 'nz'), tint=tb)
    W.blk((0.0, 1.35, -0.95), (2.04, 0.1, 0.13), 'enamel', bev=0.018, axis='x', tint=(1, 1, 1))  # white top row
    for s in (-1, 1):
        x = s * 0.95
        W.blk((x, 0.35, -0.2), (0.1, 0.5, 1.6), mat, bev=0.02, axis='z', drop=('ny',), tint=tw)  # below the windows
        W.box((x, 1.2, -0.2), (0.1, 0.2, 1.6), mat, drop=('py',), tint=tw)  # above (under the white top row)
        for (z0, z1) in ((-1.0, -0.6), (0.2, 0.6)):  # the jambs
            W.box((x, 0.85, (z0 + z1) / 2), (0.1, 0.5, z1 - z0), mat, drop=('ny', 'py'), tint=tw)
        for y in (0.575, 1.125):  # white sills
            W.box((x, y, -0.2), (0.14, 0.05, 0.84), 'enamel', drop=('ny',), tint=(1, 1, 1))
        W.blk((x, 1.35, -0.2), (0.13, 0.1, 1.64), 'enamel', bev=0.018, axis='z', tint=(1, 1, 1))  # white top row
# ------------------------------------------------------------------ the massage tables
for cx in (-0.5, 0.45):
    for (dx, dz) in ((-0.18, -0.62), (0.18, -0.62), (-0.18, 0.52), (0.18, 0.52)):
        B.box((cx + dx, 0.22, dz), (0.05, 0.3, 0.05), 'wood', drop=('ny',), tint=(0.85, 0.72, 0.6))
    B.blk((cx, 0.4, -0.05), (0.5, 0.1, 1.3), 'rs_canvas', bev=0.03, axis='z', tint=(0.95, 0.92, 0.86))
    B.box((cx, 0.453, -0.6), (0.1, 0.012, 0.08), 'rs_dark', drop=('ny',))  # the face hole
    B.blk((cx, 0.47, 0.02), (0.52, 0.05, 0.62), 'fabric_white', bev=0.02, axis='z', drop=('ny',), tint=(1, 1, 1))
    for z in (-0.18, 0.02, 0.22):
        B.box((cx, 0.497, z), (0.53, 0.006, 0.05), 'rs_teal', drop=('ny',))
# back shelf: candles (their flames are the voxel flicker parts, kept: [v34 resort]), stacked river stones
B.blk((0.0, 0.72, -0.84), (0.62, 0.05, 0.1), 'wood', bev=0.012, axis='x', tint=(0.85, 0.72, 0.6))
for x in (-0.225, 0.175):
    B.blk((x, 0.82, -0.875), (0.07, 0.16, 0.07), 'enamel', bev=0.012, drop=('ny',), tint=(1, 0.96, 0.88))
for (y, w) in ((0.775, 0.2), (0.825, 0.15), (0.87, 0.09)):
    B.blk((-0.03, y, -0.84), (w, 0.05, w * 0.7), 'stone_dark', bev=0.02, drop=('ny',), tint=B.tint(0.06, (0.75, 0.75, 0.78)),
          rot=(0, rnd.uniform(-15, 15), 0))
# little centre table: a bowl of cucumbers, a jug
B.box((0.0, 0.18, 0.0), (0.2, 0.32, 0.2), 'wood_dark', drop=('ny',), tint=(0.9, 0.85, 0.8))
B.blk((0.0, 0.37, 0.0), (0.38, 0.05, 0.32), 'wood', bev=0.015, tint=(0.95, 0.85, 0.72))
B.blk((-0.08, 0.43, -0.02), (0.16, 0.07, 0.14), 'enamel', bev=0.025, drop=('ny',), tint=(1, 1, 1))
for (x, z) in ((-0.12, -0.04), (-0.06, 0.02), (-0.04, -0.05)):
    B.box((x, 0.47, z), (0.05, 0.02, 0.05), 'leaf', tint=(1.2, 1.35, 1.0), rot=(0, rnd.uniform(0, 45), 0))
B.blk((0.08, 0.47, 0.0), (0.08, 0.15, 0.08), 'glassware', bev=0.015, drop=('ny',), tint=(1, 1.05, 1.05))
B.box((0.08, 0.5, 0.0), (0.06, 0.05, 0.06), 'leaf', tint=(1.1, 1.3, 1.0))
# robe on a hook (left wall, inside)
B.box((-0.875, 1.1, -0.27), (0.03, 0.03, 0.05), 'brass')
B.blk((-0.845, 0.8, -0.27), (0.05, 0.56, 0.26), 'fabric_white', bev=0.02, axis='y', tint=(1, 1, 1))
B.box((-0.815, 0.76, -0.27), (0.01, 0.05, 0.27), 'rs_teal')
# bamboo in a square pot (front right)
B.blk((0.78, 0.11, 0.74), (0.2, 0.22, 0.2), 'iron', bev=0.025, drop=('ny',), tint=(1.1, 1.1, 1.15))
B.box((0.78, 0.225, 0.74), (0.16, 0.01, 0.16), 'soil', drop=('ny',))
for (dx, dz, h) in ((-0.04, -0.03, 1.1), (0.04, 0.03, 0.95), (-0.03, 0.05, 0.8)):
    B.box((0.78 + dx, 0.22 + h / 2, 0.74 + dz), (0.035, h, 0.035), 'leaf', drop=('ny',), tint=(1.15, 1.3, 0.75))
    for y in (0.45, 0.8):
        if y < h:
            B.box((0.78 + dx, 0.22 + y, 0.74 + dz), (0.045, 0.02, 0.045), 'leaf', tint=(0.85, 1.0, 0.6))
    B.box((0.78 + dx + 0.05, 0.22 + h - 0.02, 0.74 + dz), (0.1, 0.02, 0.04), 'leaf_dark', rot=(0, 30, 20))
    B.box((0.78 + dx - 0.05, 0.22 + h - 0.1, 0.74 + dz), (0.1, 0.02, 0.04), 'leaf', rot=(0, -40, -20))
for (x, z, a) in ((-0.07, 0.86, 5), (0.17, 0.96, -10), (0.01, 1.0, 20)):
    B.blk((x, 0.02, z), (0.14, 0.04, 0.1), 'stone', bev=0.02, rot=(0, a, 0), drop=('ny',), tint=B.tint(0.06))
tufts(B, [(-0.98, 0.98), (0.55, 0.98), (-0.6, 0.98)], s=0.85)

# ------------------------------------------------------------------ pergola: beams and side rails only (open, as the voxel)
ROOF = M.obj('roof', pivot=(0, 1.4, -0.1))
for z in (-0.98, 0.85):
    ROOF.blk((0.0, 1.45, z), (2.24, 0.1, 0.1), 'enamel', bev=0.025, axis='x', tint=(0.98, 0.98, 0.95), sag=0.01, segs=2)
for x in (-1.06, 1.06):
    ROOF.blk((x, 1.45, -0.06), (0.1, 0.1, 2.08), 'enamel', bev=0.025, axis='z', tint=(1, 1, 1))
# the striped shade over the back in the seed's colour (voxel T: teal, rose, tan); [v34 resort] painted.js keeps
# 'roof~v<seed % 3>' and renames it 'roof', so it rides the roof part with the beams
SW = 0.2
for v, pair in enumerate((['rs_teal_d', 'rs_teal'], ['rs_rose_d', 'rs_rose'], ['rs_tan_d', 'rs_tan'])):
    R = M.obj('roof~v%d' % v, pivot=(0, 1.4, -0.1))
    for i in range(11):
        x, m, dy = -1.1 + SW * (i + 0.5), pair[i % 2], rnd.uniform(-0.01, 0.01)
        R.box((x, 1.555 + dy, -0.96), (SW + 0.004, 0.04, 0.33), m, rot=(8.9, 0, 0), drop=('ny',), tint=B.tint(0.04))
        L = 0.09 if i % 2 == 0 else 0.056  # the scalloped valance
        R.box((x, 1.53 + dy - L / 2, -0.792), (SW + 0.004, L, 0.024), m, drop=('py', 'nz'), tint=B.tint(0.04))

# ------------------------------------------------------------------ SPA board (gold frame), lotus either side
for x in (-0.38, 0.38):
    SIGN.box((x, 1.53, 0.9), (0.05, 0.08, 0.05), 'rs_gold')
SIGN.blk((0.0, 1.74, 0.96), (1.0, 0.44, 0.05), 'rs_gold', bev=0.015, axis='x', tint=(1, 0.95, 0.85))
sign(SIGN, 'resort_spa', (0.0, 1.74, 0.989), size=(0.94, 0.4))
for s in (-1, 1):
    x = s * 0.36
    for (dx, dy, c) in ((0, 0.03, 'rs_pink'), (-0.04, 0.0, 'fabric_pink'), (0.04, 0.0, 'fabric_pink'), (0, -0.03, 'fabric_pink')):
        SIGN.box((x + dx, 1.74 + dy, 0.992), (0.04, 0.04, 0.012), c, drop=('nz',))

# ------------------------------------------------------------------ CLOSED sign
CLOSED.box((0.0, 1.26, 1.0), (0.12, 0.01, 0.01), 'rs_rope')
sign(CLOSED, 'resort_closed', (0.0, 1.13, 1.01), size=(0.7, 0.21))

finish(M, ID, 40, ao_dist=0.3, ao_strength=0.32, base_dark=0.95)  # an open room: soft AO (the three overlapping wall variants would darken each other), as light as the voxel pavilion
