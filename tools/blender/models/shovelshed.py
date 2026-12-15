"""Shovel Shed (1x1, facilityModels.shovelshed): a little lean-to tool shed at the back (stone floor,
plank walls, a red shingled roof high at the back, overhanging the front), a door with a Z brace and
a brass knob, a window with a flower box, the shovel sign over the door, a rake leaning on the side
wall, and the star: a big shovel stuck upright in a fresh dirt pile out front, a seedling where the
last hole was filled in. (Variant 0: red roof.)
    <bvenv python> tools/blender/models/shovelshed.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'shovelshed'
M, B, G, rnd = model(ID, seed=191)
GL = M.obj('glass', cast=False)
X0, X1, Z0, Z1 = -0.5, 0.2, -0.5, -0.1
XC, ZC = (X0 + X1) / 2, (Z0 + Z1) / 2

B.blk((XC, 0.05, ZC), (0.74, 0.1, 0.44), 'stone', bev=0.02, drop=('ny',), wonk=0.006)
# plank walls (the back taller), dark corner posts
B.box((XC, 0.55, Z1 - 0.04), (0.7, 0.9, 0.08), 'rs_boards', drop=('ny',), tint=(1.0, 0.82, 0.62), uv_rot90=True)
B.box((XC, 0.7, Z0 + 0.04), (0.7, 1.2, 0.08), 'rs_boards', drop=('ny',), tint=(0.95, 0.78, 0.6), uv_rot90=True)
for x in (X0 + 0.04, X1 - 0.04):
    B.box((x, 0.55, ZC), (0.08, 0.9, 0.24), 'rs_boards', drop=('ny',), tint=(0.92, 0.75, 0.58), uv_rot90=True)
for x in (X0 + 0.04, X1 - 0.04):
    for z, h in ((Z1 - 0.04, 0.9), (Z0 + 0.04, 1.2)):
        B.box((x, 0.1 + h / 2, z), (0.09, h, 0.09), 'wood_dark', drop=('ny',))
for x, s in ((X0 + 0.0, -1), (X1 - 0.0, 1)):  # the sloped tops of the side walls
    pts = [(x, 1.0, Z1 - 0.08), (x, 1.0, Z0 + 0.08), (x, 1.3, Z0 + 0.08)]
    B.poly(pts[::-1] if s < 0 else pts, 'rs_boards', tint=(0.92, 0.75, 0.58), thick=0.08, normal=(s, 0, 0))
# shingle roof: high at the back, low at the front, overhanging
for k in range(3):
    z = Z0 - 0.08 + k * 0.2 + 0.1
    y = 1.32 - k * 0.11
    B.blk((XC, y, z), (0.92, 0.08, 0.24), 'rs_shingle_cedar', bev=0.025, axis='x', rot=(-28, 0, 0), sag=0.01,
          tint=(1.05, 0.62, 0.52), uv_off=(0, k * 0.37))
# door with a Z brace and a knob, window with a flower box
B.box((-0.25, 0.45, Z1 + 0.005), (0.3, 0.7, 0.03), 'wood', drop=('nz',), tint=(0.85, 0.58, 0.4))
for y in (0.17, 0.67):
    B.box((-0.25, y, Z1 + 0.025), (0.28, 0.05, 0.02), 'wood_dark', drop=('nz',))
B.beam((-0.37, 0.2, Z1 + 0.03), (-0.13, 0.64, Z1 + 0.03), 0.04, 0.015, 'wood_dark')
B.box((-0.17, 0.42, Z1 + 0.04), (0.03, 0.03, 0.03), 'brass')
B.box((0.05, 0.57, Z1 + 0.01), (0.22, 0.26, 0.03), 'paint_white', drop=('nz',))
GL.quad([(-0.04, 0.48, Z1 + 0.03), (0.14, 0.48, Z1 + 0.03), (0.14, 0.66, Z1 + 0.03), (-0.04, 0.66, Z1 + 0.03)], 'glass',
        uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
B.box((0.05, 0.57, Z1 + 0.035), (0.02, 0.18, 0.01), 'paint_white')
B.blk((0.05, 0.42, Z1 + 0.05), (0.24, 0.07, 0.08), 'wood', bev=0.012, tint=(0.8, 0.6, 0.45))
for i, (x, t) in enumerate(((-0.03, (1.3, 0.45, 0.45)), (0.03, (0.6, 1.2, 0.6)), (0.08, (1.3, 1.1, 0.4)), (0.13, (0.6, 1.2, 0.6)))):
    B.box((x, 0.47, Z1 + 0.055), (0.045, 0.05, 0.045), 'fabric_white' if i % 2 == 0 else 'leaf', tint=t if i % 2 == 0 else None)
# shovel sign over the door
B.box((-0.3, 0.83, Z1 + 0.01), (0.26, 0.15, 0.02), 'paper', drop=('nz',))
sign(B, 'resort_shovelsign', (-0.3, 0.83, Z1 + 0.022), size=(0.25, 0.15))
# rake leaning on the right wall
B.beam((0.22, 0.0, -0.2), (0.22, 0.78, -0.4), 0.035, 0.035, 'wood', bev=0.008, tint=(0.9, 0.7, 0.5))
B.box((0.22, 0.78, -0.4), (0.03, 0.03, 0.16), 'iron', tint=(1.3, 1.3, 1.35))
for z in (-0.46, -0.4, -0.34):
    B.box((0.22, 0.74, z), (0.02, 0.06, 0.02), 'iron', tint=(1.3, 1.3, 1.35))
# the dirt pile and the big shovel standing in it
B.lathe((0.25, 0, 0.25), [(0.24, 0.0), (0.2, 0.07), (0.12, 0.13), (0.0, 0.15)], 'soil', sides=8, phase=22.5, squash=0.85, wonk=0.012)
for (x, z) in ((-0.05, 0.3), (0.45, 0.1), (0.0, 0.15), (0.4, 0.4)):
    B.box((x, 0.015, z), (0.05, 0.03, 0.05), 'soil', tint=(1.15, 1.1, 1.05), rot=(0, rnd.uniform(0, 90), 0))
B.blk((0.325, 0.25, 0.325), (0.22, 0.32, 0.03), 'chrome', bev=0.012)
B.box((0.325, 0.42, 0.325), (0.24, 0.04, 0.04), 'iron', tint=(1.2, 1.2, 1.25))
B.box((0.325, 0.47, 0.325), (0.05, 0.08, 0.05), 'iron', tint=(1.4, 1.4, 1.45))
B.blk((0.325, 0.82, 0.325), (0.05, 0.66, 0.05), 'wood_honey', bev=0.012, axis='y', tint=(1.15, 1.0, 0.82))
B.blk((0.325, 1.18, 0.325), (0.16, 0.05, 0.05), 'wood', bev=0.012, tint=(0.85, 0.65, 0.5))
B.box((0.325, 1.24, 0.325), (0.12, 0.04, 0.05), 'soot')
# a seedling where the last hole was filled in
B.box((-0.3, 0.02, 0.27), (0.08, 0.04, 0.08), 'soil')
B.box((-0.3, 0.08, 0.27), (0.02, 0.08, 0.02), 'leaf')
B.box((-0.33, 0.12, 0.27), (0.05, 0.03, 0.03), 'leaf', rot=(0, 0, 20))
tufts(B, [(-0.45, 0.42), (0.45, -0.42), (-0.47, -0.05)], s=0.8)

finish(M, ID, 15)
