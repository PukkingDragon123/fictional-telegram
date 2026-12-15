"""Beaver Burrow (1x1, staffModels.st_burrow): a grassy mound (dirt sides, a grass cap) with a round
plank door in a ring of stones and a brass knob, a little round window that glows at night, a
stovepipe on top, flowers on the roof.
    <bvenv python> tools/blender/models/st_burrow.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'st_burrow'
M, B, G, rnd = model(ID, seed=91)
oct8 = dict(sides=8, phase=22.5)


def disc(c, r, z0, z1, mat, tint=None):
    """an octagon slab facing +z (flat radius r)"""
    R = r / math.cos(math.pi / 8)
    prof = [(math.cos(math.radians(22.5 + 45 * k)) * R, math.sin(math.radians(22.5 + 45 * k)) * R) for k in range(8)]
    B.prism((c[0], c[1], z0), (c[0], c[1], z1), prof, mat, tint=tint)


# ------------------------------------------------------------------ the mound: dirt skirt, grass cap (octagon tiers)
B.lathe((0.03, 0, -0.04), [(0.6, 0.0), (0.58, 0.12), (0.52, 0.22)], 'soil', close_top=False, tint=(1.05, 0.92, 0.8), **oct8)
B.lathe((0.03, 0.2, -0.04), [(0.56, 0.0), (0.5, 0.12), (0.38, 0.24), (0.2, 0.32), (0.0, 0.34)], 'moss', tint=(0.95, 1.05, 0.85),
        wonk=0.01, **oct8)
for k in range(10):  # grass tufts hanging over the edge of the cap
    a = 2 * math.pi * k / 10 + 0.2
    B.box((0.03 + math.cos(a) * 0.55, 0.19, -0.04 + math.sin(a) * 0.55), (0.1, 0.06, 0.06), 'moss',
          rot=(0, -math.degrees(a), 0), tint=(0.9, 1.0, 0.8), drop=('py',))

# ------------------------------------------------------------------ round door in a stone ring, brass knob
disc((0.0, 0.25), 0.3, 0.42, 0.54, 'stone', tint=(1.0, 0.98, 0.95))
disc((0.0, 0.25), 0.23, 0.5, 0.58, 'wood', tint=(0.95, 0.72, 0.52))
B.box((0.0, 0.0, 0.54), (0.6, 0.05, 0.12), 'stone', drop=('ny',), tint=(0.9, 0.88, 0.85))
for x in (-0.08, 0.08):
    B.box((x, 0.25, 0.585), (0.012, 0.42, 0.01), 'wood_dark', drop=('nz',))
# brass knob
B.box((0.13, 0.26, 0.595), (0.04, 0.04, 0.03), 'brass')

# ------------------------------------------------------------------ round window (glows at night), stovepipe, flowers
disc((0.33, 0.38), 0.09, 0.24, 0.34, 'iron', tint=(1.3, 1.3, 1.35))
G.box((0.33, 0.38, 0.345), (0.1, 0.1, 0.01), 'lamp', tint=(1.1, 0.85, 0.55), drop=('nz',))
B.box((0.33, 0.38, 0.355), (0.015, 0.11, 0.015), 'iron')
B.box((0.33, 0.38, 0.355), (0.11, 0.015, 0.015), 'iron')
B.blk((-0.25, 0.6, -0.15), (0.1, 0.6, 0.1), 'iron', bev=0.01, axis='y', drop=('ny',), tint=(1.4, 1.4, 1.45))
B.steps((-0.25, 0.9, -0.15), (0.15, 0.05, 0.15), 2, 'iron', inset=0.025, tint=(1.2, 1.2, 1.25))
FL = [(1.3, 1.3, 1.3), (1.3, 1.1, 0.4), (1.2, 0.5, 0.8), (0.8, 0.7, 1.3), (1.3, 0.7, 0.5)]
for k in range(6):
    a = rnd.uniform(0, 2 * math.pi)
    r = rnd.uniform(0.1, 0.4)
    x, z = 0.03 + math.cos(a) * r, -0.04 + math.sin(a) * r
    y = 0.2 + 0.34 * (1 - (r / 0.56) ** 2) ** 0.8
    B.box((x, y + 0.03, z), (0.02, 0.06, 0.02), 'leaf')
    B.box((x, y + 0.07, z), (0.05, 0.04, 0.05), 'fabric_white', tint=FL[k % 5])
tufts(B, [(-0.45, 0.42), (0.42, 0.42), (-0.47, -0.45)], s=0.8)

finish(M, ID, 15)
