"""The Mushroom Hut (map landmark 2 x 2, landmarkModels.js mushhut()): a fat cream stem with a round-top
door, a round lit window with a cross mullion and a little side window with a flower box, a big red cap
with white spots and pink gills, a stovepipe through the cap, a lantern on a curly stick (part0, sways),
stepping stones, tiny mushrooms and a snail.

Blocky: the stem is an octagon that bulges, the cap three terraced octagons with square white spots.
Voxel landmark space (cell centre = v * 0.1): stem r 0.52 at (-0.05, -0.15) up to 1.6, cap from 1.5 to 2.15
(r 0.84). Hooked in world.js buildMapLandmarks.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'w_mushhut'
BUDGET_KB = 40

M = pt.Model(ID, seed=31)
B = M.obj('body')
G = M.obj('glow', cast=False)
P0 = M.obj('part0', pivot=(-0.4, 0.9, 0.6))
rnd = M.rng
CX, CZ = -0.05, -0.15
OCT = wk.OCT

# ------------------------------------------------------------------ the stem: a bulging octagon, speckled
B.lathe((CX, 0, CZ), [(0.62, 0.0), (0.56, 0.22), (0.54, 0.7), (0.56, 1.15), (0.5, 1.6)], 'mush_stem', tint=(1, 1, 1), close_top=False,
        wonk=0.006, **OCT)
for i in range(14):
    a = rnd.uniform(0, 2 * math.pi)
    y = rnd.uniform(0.15, 1.4)
    r = 0.555
    if math.sin(a) > 0.6 and y < 0.9:
        continue
    B.box((CX + math.cos(a) * r, y, CZ + math.sin(a) * r), (0.05, 0.05, 0.05), 'mush_stem', tint=(0.86, 0.78, 0.64))
FZ = CZ + 0.54 * math.cos(math.radians(22.5)) + 0.01  # the front face of the octagon

# ------------------------------------------------------------------ the round-top door (stepped), mat, a round window, a side window
for (x, h) in ((-0.15, 0.62), (-0.05, 0.72), (0.05, 0.72), (0.15, 0.62)):
    B.blk((x - 0.05, h / 2, FZ + 0.015), (0.095, h, 0.04), 'wood_honey' if abs(x) < 0.1 else 'wood', bev=0.01, axis='y', drop=('ny', 'nz'),
          tint=B.tint(0.05))
for (x, y, w, h) in ((-0.27, 0.0, 0.07, 0.66), (0.17, 0.0, 0.07, 0.66), (-0.22, 0.66, 0.1, 0.08), (0.12, 0.66, 0.1, 0.08), (-0.05, 0.74, 0.28, 0.08)):
    B.blk((x, y + h / 2, FZ + 0.03), (w, h, 0.07), 'wood_deep', bev=0.012, drop=('ny', 'nz'), tint=B.tint(0.05))
B.box((0.07, 0.35, FZ + 0.045), (0.04, 0.04, 0.03), 'brass')
for i in range(4):
    B.box((-0.2 + i * 0.1, 0.006, FZ + 0.12), (0.1, 0.012, 0.14), 'clay' if i % 2 else 'beer', drop=('ny',))
# round window right of the door: octagon frame, lit, a cross mullion (on the stem's front-right face)
WX, WY, WZ = CX + 0.37, 0.5, CZ + 0.37
nrm = (0.707, 0, 0.707)  # the octagon's front-right face
wk.octo(B, (WX - nrm[0] * 0.03, WY, WZ - nrm[2] * 0.03), (WX + nrm[0] * 0.05, WY, WZ + nrm[2] * 0.05), 0.15, 'wood_deep', up=(0, 1, 0))
G.card((WX + nrm[0] * 0.052, WY, WZ + nrm[2] * 0.052), (0.2, 0.2), 'room_living', normal=nrm, mat='cards_room')
B.box((WX + nrm[0] * 0.06, WY, WZ + nrm[2] * 0.06), (0.03, 0.22, 0.03), 'wood_deep', rot=(0, -45, 0))
B.box((WX + nrm[0] * 0.06, WY, WZ + nrm[2] * 0.06), (0.2, 0.03, 0.03), 'wood_deep', rot=(0, -45, 0))
# the little side window (front-left), lit, with a flower box
SX, SY, SZ = CX - 0.37, 0.86, CZ + 0.37
nl = (-0.707, 0, 0.707)
B.blk((SX, SY, SZ), (0.2, 0.2, 0.06), 'wood_deep', bev=0.012, rot=(0, 45, 0))
G.card((SX + nl[0] * 0.032, SY, SZ + nl[2] * 0.032), (0.13, 0.13), 'room_hall', normal=nl, mat='cards_room')
B.blk((SX + nl[0] * 0.06, SY - 0.15, SZ + nl[2] * 0.06), (0.26, 0.08, 0.1), 'wood', bev=0.01, rot=(0, 45, 0))
wk.tufts(B, [(SX + nl[0] * 0.07, SZ + nl[2] * 0.07, SY - 0.11)], cards=('flowers_a',), s=0.45)

# ------------------------------------------------------------------ the cap: three terraced octagons, square spots, pink gills
CAP = [(0.9, 1.5, 1.72), (0.72, 1.72, 1.94), (0.46, 1.94, 2.14)]
for k, (r, y0, y1) in enumerate(CAP):
    B.lathe((CX, y0, CZ), [(r, 0.0), (r - 0.03, y1 - y0)], 'mush_red', tint=(1, 1, 1), close_top=True, close_bottom=(k == 0), wonk=0.006,
            **OCT)
B.lathe((CX, 1.5, CZ), [(0.9, 0.0), (0.92, -0.05), (0.55, -0.06), (0.5, -0.02)], 'fabric_pink', tint=(1, 0.85, 0.82), close_bottom=False,
        **OCT)  # droopy rim + gills underneath
spots = [(0.0, 2.15, 0.0, 0.16), (0.55, 1.73, 0.35, 0.14), (-0.6, 1.73, 0.25, 0.13), (0.2, 1.73, -0.68, 0.13), (-0.35, 1.95, -0.45, 0.12),
         (0.45, 1.95, -0.25, 0.11), (-0.2, 1.95, 0.5, 0.12), (0.3, 2.15, 0.25, 0.1), (-0.72, 1.73, -0.35, 0.12), (0.7, 1.73, -0.2, 0.1)]
for (x, y, z, s) in spots:
    B.blk((CX + x, y + 0.005, CZ + z), (s, 0.03, s), 'mush_cap_dot', bev=0.01, rot=(0, rnd.uniform(-20, 20), 0))
for (x, y, z) in ((0.9, 1.6, 0.0), (-0.9, 1.6, 0.1), (0.1, 1.6, 0.9), (0.0, 1.83, -0.73), (0.62, 1.6, 0.62)):  # spots on the sides
    n = (x, 0, z)
    L = math.hypot(x, z)
    B.box((CX + x * 0.98, y, CZ + z * 0.98), (0.1 if abs(z) > abs(x) else 0.03, 0.1, 0.03 if abs(z) > abs(x) else 0.1), 'mush_cap_dot')

# ------------------------------------------------------------------ the stovepipe through the cap
wk.octy(B, (0.45, 1.7, -0.45), 0.06, 0.62, 'iron', top=False)
B.blk((0.45, 2.34, -0.45), (0.22, 0.05, 0.22), 'iron', bev=0.012)
M.anchor('chimney', (0.45, 2.4, -0.45))

# ------------------------------------------------------------------ the lantern on a curly stick (part0 sways)
B.blk((-0.6, 0.5, 0.6), (0.05, 1.0, 0.05), 'wood_deep', bev=0.0, axis='y', drop=('ny',), lean=(0.02, 0))
B.box((-0.52, 1.0, 0.6), (0.14, 0.04, 0.04), 'wood_deep')
B.box((-0.45, 1.03, 0.6), (0.04, 0.08, 0.04), 'wood_deep')
P0.lantern((-0.4, 0.75, 0.6), 0.13)
P0.box((-0.4, 0.86, 0.6), (0.02, 0.07, 0.02), 'iron')

# ------------------------------------------------------------------ stepping stones, tiny mushrooms, a snail, tufts
for (x, z) in ((-0.05, 0.62), (0.08, 0.8), (-0.06, 0.98)):
    B.blk((x, 0.02, z), (0.18, 0.04, 0.13), 'stone_warm', bev=0.015, drop=('ny',), tint=B.tint(0.06), rot=(0, rnd.uniform(-15, 15), 0))
for (x, z, s, cap) in ((0.65, 0.4, 1.0, 'mush_red'), (0.78, 0.25, 0.7, 'mush_red'), (-0.75, -0.5, 1.1, 'clay'), (0.6, -0.8, 0.8, 'beer'),
                       (-0.8, 0.55, 0.8, 'mush_red')):
    B.box((x, 0.04 * s, z), (0.04 * s, 0.08 * s, 0.04 * s), 'mush_stem', drop=('ny',))
    B.blk((x, 0.1 * s, z), (0.11 * s, 0.05 * s, 0.11 * s), cap, bev=0.012)
B.blk((0.38, 0.04, 0.6), (0.08, 0.07, 0.05), 'clay', bev=0.015, tint=(0.9, 0.8, 0.7))  # the snail's shell
B.box((0.43, 0.015, 0.6), (0.08, 0.03, 0.03), 'grass_top', tint=(0.9, 1.0, 0.8))
wk.tufts(B, [(-0.9, 0.2), (0.9, -0.3), (-0.6, -0.9), (0.3, 0.9), (-0.95, -0.2), (0.85, 0.75)], s=0.85)

M.bake_opts = dict(ao_dist=0.35, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
