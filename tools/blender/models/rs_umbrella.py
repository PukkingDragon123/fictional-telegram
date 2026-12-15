"""Resort beach umbrella (rs_umbrella, 1 x 1), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel parasol (src/entities/extra/resortModels.js rs_umbrella): an octagonal sand
patch, a white pole at (-0.275, -0.275), a striped deck chair reclining toward -z (the bear sits at
(0.1, 0.12), y 0.36), a side table with a fizzy drink, blue flip-flops.
Node 'top' (pivot -0.275, 1.72, -0.275) rides the voxel canopy part (it sways): an octagonal
red / white parasol (no circles), gold finial, hanging tabs.
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_umbrella'
M, B, G, rnd = model(ID, seed=35)
TOP = M.obj('top', pivot=(-0.275, 1.72, -0.275))
oct8 = dict(sides=8, phase=22.5)

# ------------------------------------------------------------------ sand patch (an octagon slab, a couple of lumps)
B.lathe((0.0, 0, 0.0), [(0.5, 0.0), (0.5, 0.03), (0.46, 0.045), (0.0, 0.045)], 'rs_sand', wonk=0.006, tint=(1, 1, 1), **oct8)
B.blk((0.3, 0.05, -0.3), (0.16, 0.04, 0.12), 'rs_sand', bev=0.02, rot=(0, 20, 0), drop=('ny',), tint=(0.95, 0.93, 0.9))
B.blk((-0.35, 0.05, 0.12), (0.12, 0.035, 0.1), 'rs_sand', bev=0.015, rot=(0, -15, 0), drop=('ny',), tint=(0.93, 0.9, 0.86))
# the pole
B.blk((-0.275, 0.9, -0.275), (0.055, 1.72, 0.055), 'paint_white', bev=0.012, axis='y', drop=('ny',), tint=(1, 1, 1),
      lean=(0.01, 0.0))
# ------------------------------------------------------------------ deck chair: wooden frame + striped canvas
for x in (-0.13, 0.33):
    B.beam((x, 0.05, 0.37), (x, 0.47, -0.05), 0.04, 0.04, 'wood', bev=0.0, tint=(0.9, 0.78, 0.66))  # front leg / seat rail
    B.beam((x, 0.05, -0.15), (x, 0.3, 0.2), 0.04, 0.04, 'wood', bev=0.0, tint=(0.85, 0.74, 0.62))  # cross leg
    B.beam((x, 0.3, -0.1), (x, 0.82, -0.36), 0.04, 0.04, 'wood', bev=0.0, tint=(0.9, 0.78, 0.66))  # back rail
mat_c = pt.sheet_mat('cards', 'resort_canvas')
uv = pt.card_sub('resort_canvas', 0, 0, 1, 0.45)
uv2 = pt.card_sub('resort_canvas', 0, 0.45, 1, 1)
B.quad([(-0.11, 0.33, 0.33), (0.31, 0.33, 0.33), (0.31, 0.36, -0.05), (-0.11, 0.36, -0.05)], mat_c, uv=uv, double=True)
B.quad([(-0.11, 0.36, -0.05), (0.31, 0.36, -0.05), (0.31, 0.8, -0.33), (-0.11, 0.8, -0.33)], mat_c, uv=uv2, double=True)
# ------------------------------------------------------------------ side table with a fizzy drink + paper umbrella
B.box((0.375, 0.17, 0.225), (0.04, 0.34, 0.04), 'wood_dark', drop=('ny',))
B.blk((0.39, 0.36, 0.24), (0.2, 0.04, 0.2), 'wood', bev=0.012, tint=(0.95, 0.82, 0.7))
B.blk((0.39, 0.43, 0.24), (0.07, 0.1, 0.07), 'rs_orange', bev=0.015, drop=('ny',), tint=(1, 1, 1))
B.beam((0.4, 0.47, 0.25), (0.43, 0.58, 0.29), 0.012, 0.012, 'paint_white', bev=0.0)
B.blk((0.36, 0.52, 0.22), (0.08, 0.02, 0.08), 'fabric_pink', bev=0.006, rot=(15, 30, 0))
# ------------------------------------------------------------------ flip-flops
for (x, z, a) in ((-0.42, 0.33, 8), (-0.27, 0.38, -12)):
    B.blk((x, 0.058, z), (0.07, 0.02, 0.17), 'rs_blue', bev=0.008, rot=(0, a, 0), tint=(1, 1, 1))
    B.box((x, 0.072, z + 0.02), (0.05, 0.01, 0.012), 'paint_white', rot=(0, a, 0))
tufts(B, [(0.45, -0.46), (-0.47, 0.45), (0.46, 0.45)], s=0.8)

# ------------------------------------------------------------------ the parasol (rides the swaying canopy part)
oct_canopy(TOP, (-0.275, 1.69, -0.275), 0.82, 0.36, ['fabric_red', 'fabric_white'], thick=0.04, scallop=0.07)
TOP.blk((-0.275, 2.08, -0.275), (0.1, 0.09, 0.1), 'rs_gold', bev=0.02, tint=(1.05, 1, 0.9))
TOP.box((-0.275, 2.15, -0.275), (0.05, 0.05, 0.05), 'rs_gold', tint=(1.2, 1.15, 1))
TOP.box((-0.275, 1.69, -0.275), (0.07, 0.06, 0.07), 'paint_white', drop=('py',))

finish(M, ID, 15)
