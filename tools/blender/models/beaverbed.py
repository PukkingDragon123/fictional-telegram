"""Beaver Bed (1x1, facilityModels.beaverbed): a log bed (tall head posts, low foot posts, a log
headboard and footboard, side rails), a straw-ticking mattress, a fluffy pillow, a folded sheet,
a patchwork quilt draping over the sides with the sleeper's lump under it, a plush fish, a candle on
the left head post, slippers on a rug. (Variant 0 quilt. The candle flicker and the floating z's are
animated parts: node 'flame' rides the voxel candle flicker, the z's stay voxel ([v34 resort]).)
    <bvenv python> tools/blender/models/beaverbed.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'beaverbed'
M, B, G, rnd = model(ID, seed=51)
BARK = (0.62, 0.5, 0.42)
QUILT = [(1.25, 0.6, 0.5), (1.25, 1.05, 0.45), (0.65, 0.9, 1.2), (1.2, 1.15, 1.0), (0.85, 1.1, 0.7)]

# ------------------------------------------------------------------ the log frame
for (x, z, h) in ((-0.45, -0.45, 1.0), (0.45, -0.45, 1.0), (-0.45, 0.35, 0.6), (0.45, 0.35, 0.6)):
    B.blk((x, h / 2, z), (0.11, h, 0.11), 'logs', bev=0.025, axis='y', drop=('ny',), tint=BARK, wonk=0.006)
    B.blk((x, h + 0.04, z), (0.1, 0.08, 0.1), 'wood_honey', bev=0.02, tint=(1.2, 1.05, 0.85))  # cut end
for k, y in enumerate((0.45, 0.55, 0.65, 0.75)):  # headboard logs, the top one cut honey
    B.beam((-0.4, y, -0.45), (0.4, y, -0.45), 0.1, 0.1, 'logs', bev=0.025, tint=BARK if k % 2 == 0 else (0.7, 0.56, 0.46))
B.beam((-0.42, 0.85, -0.45), (0.42, 0.85, -0.45), 0.1, 0.1, 'wood_honey', bev=0.025, tint=(1.15, 1.0, 0.82))
B.box((-0.05, 0.65, -0.395), (0.18, 0.08, 0.01), 'wood_honey', tint=(1.2, 1.05, 0.85))  # a cut log-end in the middle
for y in (0.35, 0.45):  # footboard
    B.beam((-0.4, y, 0.35), (0.4, y, 0.35), 0.1, 0.1, 'logs', bev=0.025, tint=BARK)
for x in (-0.45, 0.45):  # side rails
    B.beam((x, 0.2, -0.4), (x, 0.2, 0.3), 0.1, 0.18, 'logs', bev=0.025, tint=(0.7, 0.56, 0.46))

# ------------------------------------------------------------------ mattress, pillow, sheet, quilt, the sleeper's lump
B.blk((-0.05, 0.3, -0.05), (0.8, 0.2, 0.7), 'fabric_white', bev=0.04, drop=('ny',), tint=(1.0, 0.95, 0.82))
B.blk((-0.02, 0.5, -0.37), (0.6, 0.18, 0.17), 'fabric_white', bev=0.06, tint=(1.1, 1.1, 1.08))
B.blk((-0.02, 0.425, -0.24), (0.8, 0.05, 0.1), 'fabric_white', bev=0.015, tint=(1.15, 1.13, 1.1))
# quilt: patch rows across the bed, draping over the sides and the foot
xs = [-0.45 + i * 0.15 for i in range(7)]
zs = [-0.15 + j * 0.15 for j in range(4)]
for i in range(6):
    for j in range(3):
        col = QUILT[(i * 2 + j * 3 + i * j) % 5]
        B.box(((xs[i] + xs[i + 1]) / 2, 0.425, (zs[j] + zs[j + 1]) / 2), (0.15, 0.05, 0.15), 'fabric_white', tint=col,
              drop=('ny', 'nx', 'px', 'nz', 'pz'))
for x in (-0.455, 0.455):
    for j in range(3):
        B.box((x, 0.32, (zs[j] + zs[j + 1]) / 2), (0.03, 0.22, 0.15), 'fabric_white', tint=QUILT[(j * 3 + (0 if x < 0 else 5)) % 5],
              drop=('ny', 'nz', 'pz', 'px' if x < 0 else 'nx'))
for i in range(6):
    B.box(((xs[i] + xs[i + 1]) / 2, 0.34, 0.3), (0.15, 0.18, 0.03), 'fabric_white', tint=QUILT[(i * 2 + 9 + i * 3) % 5],
          drop=('ny', 'nz', 'nx', 'px'))
B.blk((0.0, 0.48, 0.02), (0.4, 0.1, 0.36), 'fabric_white', bev=0.05, tint=QUILT[0])  # the sleeper under it
# plush fish toy
B.blk((0.2, 0.62, 0.1), (0.2, 0.08, 0.05), 'fabric_red', bev=0.02, tint=(1.3, 0.75, 0.45))
B.prism((0.3, 0.62, 0.1), (0.36, 0.62, 0.1), [(-0.05, -0.02), (0.05, -0.02), (0.05, 0.02), (-0.05, 0.02)], 'fabric_red',
        tint=(1.3, 0.7, 0.4))
B.box((0.13, 0.635, 0.128), (0.02, 0.02, 0.01), 'soot')

# ------------------------------------------------------------------ the candle on the left head post
B.blk((-0.475, 1.095, -0.475), (0.1, 0.03, 0.1), 'brass', bev=0.008)
B.lathe((-0.475, 1.11, -0.475), [(0.025, 0), (0.025, 0.16)], 'paper', sides=8, phase=22.5, close_top=True, tint=(1.05, 1.0, 0.92))
FLAME = M.obj('flame', pivot=(-0.475, 1.325, -0.475), cast=False)  # rides the voxel flicker part ([v34 resort] name)
FLAME.blk((-0.475, 1.31, -0.475), (0.04, 0.07, 0.04), 'rs_flame', bev=0.012)
FLAME.box((-0.475, 1.36, -0.475), (0.02, 0.03, 0.02), 'rs_bulb')

# ------------------------------------------------------------------ slippers on the rug
B.blk((-0.18, 0.01, 0.43), (0.26, 0.02, 0.16), 'fabric_red', bev=0.005, drop=('ny',), tint=(0.95, 0.6, 0.45))
for x in (-0.23, -0.13):
    B.blk((x, 0.045, 0.43), (0.06, 0.05, 0.13), 'fabric_pink', bev=0.02, drop=('ny',))
    B.box((x, 0.08, 0.39), (0.04, 0.025, 0.03), 'fabric_white', tint=(1.15, 1.0, 1.05))
tufts(B, [(-0.47, 0.47), (0.47, -0.1), (0.3, 0.47)], s=0.8)

finish(M, ID, 15)
