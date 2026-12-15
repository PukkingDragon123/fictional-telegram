"""Egg Incubator (1x1, decorModels.hatchery): a wooden box on four short legs, straw inside with four
eggs (cream, blue, tan, pink), the glass lid propped open at the back, a gooseneck heat lamp from the
right with a red shade and a warm bulb, a thermometer dial and a green power light on the front.
The front (z 0.25) and the right side (x 0.35) stay flat for the HOT label, the LCD and the egg
chart (structureDecals).
    <bvenv python> tools/blender/models/hatchery.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'hatchery'
M, B, G, rnd = model(ID, seed=141)
GL = M.obj('glass', cast=False)
X0, X1, Z0, Z1 = -0.45, 0.35, -0.35, 0.25
XC, ZC = (X0 + X1) / 2, (Z0 + Z1) / 2

for x in (X0 + 0.05, X1 - 0.05):
    for z in (Z0 + 0.05, Z1 - 0.05):
        B.blk((x, 0.06, z), (0.1, 0.12, 0.1), 'wood_dark', bev=0.015, drop=('ny',))
# the box: walls (flat outer faces), dark top and bottom courses, straw, a floor
for (c, s) in (((XC, 0.3, Z1 - 0.04), (0.8, 0.4, 0.08)), ((XC, 0.3, Z0 + 0.04), (0.8, 0.4, 0.08)),
               ((X0 + 0.04, 0.3, ZC), (0.08, 0.4, 0.44)), ((X1 - 0.04, 0.3, ZC), (0.08, 0.4, 0.44))):
    B.box(c, s, 'wood', tint=(1.0, 0.82, 0.62), drop=('ny',))
B.box((XC, 0.12, ZC), (0.82, 0.04, 0.62), 'wood_dark')
for (c, sz) in (((XC, 0.48, Z1 - 0.04), (0.82, 0.05, 0.1)), ((XC, 0.48, Z0 + 0.04), (0.82, 0.05, 0.1)),
                ((X0 + 0.04, 0.48, ZC), (0.1, 0.05, 0.44)), ((X1 - 0.04, 0.48, ZC), (0.1, 0.05, 0.44))):
    B.box(c, sz, 'wood_dark', drop=('ny',))  # dark top rim
B.box((XC, 0.27, ZC), (0.64, 0.06, 0.44), 'straw', tint=(1.05, 0.98, 0.85))
EGG = [(1.2, 1.17, 1.1), (0.85, 1.1, 1.2), (1.2, 1.05, 0.8), (1.15, 0.95, 1.05)]
for i, (x, z) in enumerate(((-0.2, -0.1), (0.0, 0.0), (0.1, -0.2), (-0.2, 0.1))):
    B.lathe((x, 0.29, z), [(0.0, 0.0), (0.045, 0.02), (0.055, 0.07), (0.04, 0.12), (0.0, 0.14)], 'paint_white', sides=8,
            phase=22.5, tint=EGG[i])
# glass lid propped open at the back, hinged at the back top edge
hz, hy = Z0, 0.5
tilt = math.radians(70)
dz, dy = -math.cos(tilt) * 0.42, math.sin(tilt) * 0.42
for x in (X0 + 0.03, X1 - 0.03):
    B.beam((x, hy, hz), (x, hy + dy, hz + dz), 0.05, 0.04, 'wood_dark', bev=0.008)
B.beam((X0 + 0.01, hy + dy, hz + dz), (X1 - 0.01, hy + dy, hz + dz), 0.05, 0.05, 'wood_dark', bev=0.008)
GL.quad([(X0 + 0.05, hy, hz), (X1 - 0.05, hy, hz), (X1 - 0.05, hy + dy, hz + dz), (X0 + 0.05, hy + dy, hz + dz)], 'glass',
        uv=[(0, 0), (1, 0), (1, 1), (0, 1)], double=True)
# gooseneck heat lamp from the right: post, bend, red shade, warm bulb
B.beam((0.3, 0.5, 0.1), (0.3, 1.0, 0.1), 0.04, 0.04, 'iron', bev=0.008, tint=(1.3, 1.3, 1.35))
B.beam((0.3, 1.0, 0.1), (0.0, 1.07, 0.0), 0.04, 0.04, 'iron', bev=0.008, tint=(1.3, 1.3, 1.35))
B.lathe((0.0, 0.88, 0.0), [(0.16, 0.0), (0.12, 0.1), (0.05, 0.18), (0.0, 0.19)], 'rs_redc', sides=8, phase=22.5)
G.blk((0.0, 0.86, 0.0), (0.08, 0.08, 0.08), 'rs_bulb', bev=0.02)
G.box((0.0, 0.81, 0.0), (0.05, 0.04, 0.05), 'rs_flame')
# thermometer dial + power light on the front (left of the LCD decal)
B.box((-0.05, 0.3, Z1 + 0.025), (0.2, 0.2, 0.05), 'paint_white', drop=('nz',), tint=(1.1, 1.1, 1.1))
B.box((-0.1, 0.25, Z1 + 0.055), (0.04, 0.06, 0.01), 'rs_redc', drop=('nz',))
B.box((0.03, 0.34, Z1 + 0.055), (0.03, 0.03, 0.01), 'soot', drop=('nz',))
G.box((0.15, 0.37, Z1 + 0.01), (0.04, 0.04, 0.02), 'rs_green_lamp', drop=('nz',))
tufts(B, [(-0.47, 0.42), (0.45, 0.42), (0.45, -0.45)], s=0.8)

finish(M, ID, 15)
