"""Glass Tank (1x1, glassTank.makeGlassTank small): a wooden stand (four legs, a slatted lower shelf
with a tub of fish food and a folded net, an apron with a brass label plate, a top slab with a light
lip), a dark wood tank frame (base tray, corner posts, top rim), clear glass panes, blue water to just
under the rim, a gravel bed sloping up to the back, a rock pile with an airstone and its tube, a
little shell and a pink pebble, water weed at the back left. The fish are the game's own sprites
(drawn inside, through the glass). Footprint x -0.45..0.45, z -0.3..0.3, stand top 0.35, glass to
0.875, rim 0.9.
    <bvenv python> tools/blender/models/glasstank.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'glasstank'
M, B, G, rnd = model(ID, seed=211)
GL = M.obj('glass', cast=False)
WOOD = (1.0, 0.78, 0.56)

# ------------------------------------------------------------------ the stand
for x in (-0.41, 0.41):
    for z in (-0.26, 0.26):
        B.box((x, 0.15, z), (0.07, 0.3, 0.07), 'wood', drop=('ny',), tint=(0.85, 0.62, 0.45))
B.box((0, 0.08, 0), (0.78, 0.03, 0.48), 'wood', tint=WOOD)
for x in (-0.25, 0.0, 0.25):
    B.box((x, 0.097, 0), (0.02, 0.005, 0.48), 'wood_dark')
B.box((0, 0.27, 0), (0.86, 0.06, 0.56), 'wood', tint=WOOD, drop=('ny',))
B.blk((0, 0.33, 0.0), (0.9, 0.05, 0.6), 'wood_honey', bev=0.012, tint=(1.1, 0.92, 0.72))
B.blk((0, 0.27, 0.285), (0.24, 0.05, 0.015), 'brass', bev=0.006, drop=('nz',))
B.box((0, 0.27, 0.294), (0.16, 0.008, 0.005), 'brass', tint=(0.6, 0.45, 0.25))
B.lathe((-0.22, 0.095, 0.05), [(0.06, 0), (0.06, 0.1)], 'rs_teal', sides=8, phase=22.5, close_top=True)
B.box((-0.22, 0.2, 0.05), (0.09, 0.02, 0.09), 'paint_white')
B.beam((0.3, 0.1, 0.22), (0.38, 0.32, 0.22), 0.025, 0.025, 'wood', bev=0.005)
B.box((0.33, 0.16, 0.24), (0.08, 0.12, 0.01), 'rs_rope', tint=(0.7, 0.85, 0.75))

# ------------------------------------------------------------------ the tank frame
B.box((0, 0.375, 0), (0.86, 0.05, 0.54), 'wood_dark', drop=('ny',))
for x in (-0.41, 0.41):
    for z in (-0.25, 0.25):
        B.box((x, 0.63, z), (0.04, 0.5, 0.04), 'wood_dark', drop=('ny', 'py'))
for (c, s) in (((0, 0.89, -0.25), (0.86, 0.03, 0.04)), ((0, 0.89, 0.25), (0.86, 0.03, 0.04)),
               ((-0.41, 0.89, 0), (0.04, 0.03, 0.46)), ((0.41, 0.89, 0), (0.04, 0.03, 0.46))):
    B.box(c, s, 'wood_dark', tint=(1.2, 1.0, 0.9))

# ------------------------------------------------------------------ inside: gravel sloping up to the back, rocks, airstone, a shell
B.prism((-0.39, 0.4, 0.0), (0.39, 0.4, 0.0), [(0.0, -0.23), (0.0, 0.23), (0.04, 0.23), (0.09, -0.23)], 'rs_sand', tint=(1.0, 0.92, 0.78))
for (x, y, z, s) in ((0.27, 0.5, -0.16, 0.1), (0.2, 0.48, -0.18, 0.08), (0.3, 0.57, -0.17, 0.06)):
    B.blk((x, y, z), (s, s * 0.8, s), 'stone', bev=0.015, tint=(0.95, 0.95, 1.02))
B.box((0.18, 0.47, -0.08), (0.04, 0.03, 0.04), 'stone_dark')
B.box((0.36, 0.68, -0.21), (0.015, 0.4, 0.015), 'paint_white', tint=(0.9, 1.0, 1.0))
B.box((-0.05, 0.43, 0.15), (0.05, 0.025, 0.04), 'fabric_pink', tint=(1.25, 1.05, 1.0))
B.box((0.1, 0.43, 0.17), (0.035, 0.025, 0.035), 'fabric_pink', tint=(1.25, 0.7, 0.75))
for i, (x, h, a) in enumerate(((-0.3, 0.3, -8), (-0.25, 0.24, 6), (-0.33, 0.2, 14))):
    B.blk((x, 0.46 + h / 2, -0.15), (0.03, h, 0.03), 'leaf', bev=0.008, rot=(0, 0, a), tint=(0.9, 1.15, 0.85))

# ------------------------------------------------------------------ the panes (the game's glass is clear: the waterline is a thin
# band of water just under the rim, the fish sprites swim behind the glass)
glass_box(GL, (0, 0.635, 0), (0.8, 0.49, 0.48), top=False)
for (c, sz) in (((0, 0.8, 0.225), (0.76, 0.02, 0.01)), ((0, 0.8, -0.225), (0.76, 0.02, 0.01)),
                ((0.375, 0.8, 0), (0.01, 0.02, 0.44)), ((-0.375, 0.8, 0), (0.01, 0.02, 0.44))):
    B.box(c, sz, 'water', tint=(1.1, 1.2, 1.3))

finish(M, ID, 15)
