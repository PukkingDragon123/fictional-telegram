"""The bear office (world landmark, src/world/buildings.js officeModel, placed by world.js buildLandmarks):
BEAR ST. HOLDINGS, a grey limestone tower on a stone lobby, eight floors of lit windows, a clock on the
facade, the red BEAR ST. sign on the roof, a brass steam whistle and the Canadian flag.

Same footprint and height as the voxel tower (built at voxel scale 0.25): lobby x -4.75..4.75,
z -2.25..2.25, 1.5 tall; tower x -4.5..4.5, z -2..2 up to 9.5; parapet 10; roof sign 10..12.3;
flag pole to 13.5. Front = +z (the door at z 2.25, steps to 2.75). Hooked in world.js buildLandmarks:
paintObject('w_office', og).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402
import blocky as bk  # noqa: E402
from mathutils import Vector  # noqa: E402

ID = 'w_office'
BUDGET_KB = 120

M = pt.Model(ID, seed=42)
B = M.obj('body')
G = M.obj('glow', cast=False)
GL = M.obj('glass', cast=False)
rnd = M.rng

LX, LZ, LH = 4.75, 2.25, 1.5  # lobby half sizes, height
TX, TZ = 4.5, 2.0  # tower outer faces
TOP = 9.5  # roof slab
FL = 1.0  # floor height

# ------------------------------------------------------------------ the lobby: rusticated stone, a granite plinth
B.blk((0, LH / 2, 0), (2 * LX - 0.08, LH, 2 * LZ - 0.08), 'office_stone', bev=0.03, drop=('ny',), tint=(0.96, 0.96, 0.96))
# rustication: a few long stone courses proud of the core, hand-varied lengths
for (side, at, a0, a1) in (('front', LZ, -LX, LX), ('back', -LZ, -LX, LX), ('east', LX, -LZ, LZ), ('west', -LX, -LZ, LZ)):
    F = bk.Face(side, at)
    for k, v in enumerate((0.3, 0.72, 1.14)):
        u = a0 + (0.0 if k % 2 == 0 else 0.35)
        while u < a1 - 0.2:
            ln = min(a1 - u, rnd.uniform(1.1, 1.9))
            if side == 'front' and v < 1.3 and abs(u + ln / 2) < 1.6:
                u += ln
                continue  # the doorway
            bk._blk(B, F, u + ln / 2, v, 0.02, ln - 0.03, 0.38, 0.06, 'office_stone', bev=0.03, drop=('nz', 'ny') if k == 0 else ('nz',),
                    tint=B.tint(0.06))
            u += ln
# plinth and the lobby cornice (stepped, voxel-chunky)
B.blk((0, 0.09, 0), (2 * LX + 0.14, 0.18, 2 * LZ + 0.14), 'stone_dark', bev=0.03, drop=('ny',), tint=B.tint(0.04))
B.steps((0, LH + 0.08, 0), (2 * LX + 0.22, 0.2, 2 * LZ + 0.22), 2, 'lime_dark', inset=0.06)
# fat corner piers
for x in (-LX, LX):
    for z in (-LZ, LZ):
        B.blk((x, LH / 2, z), (0.36, LH + 0.06, 0.36), 'office_stone', bev=0.04, axis='y', drop=('ny',), tint=B.tint(0.05),
              lean=(rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01)))

# the doors: lit glass doors in a deep stone surround, a dark iron canopy, three steps
front = bk.Face('front', LZ)
G.quad([(-0.95, 0.08, LZ - 0.12), (0.95, 0.08, LZ - 0.12), (0.95, 1.08, LZ - 0.12), (-0.95, 1.08, LZ - 0.12)], 'room_glow')
for u in (-0.95, -0.32, 0.32, 0.95):  # door frames
    bk._blk(B, front, u, 0.58, -0.06, 0.09, 1.0, 0.14, 'iron', bev=0.015, drop=('nz', 'ny'), axis='y')
bk._blk(B, front, 0, 1.12, -0.04, 2.0, 0.1, 0.16, 'iron', bev=0.015, drop=('nz',))
for u in (-0.62, 0.0, 0.62):  # brass push bars
    bk._box(B, front, u, 0.55, -0.02, 0.36, 0.04, 0.04, 'brass')
for u in (-1.2, 1.2):
    bk._blk(B, front, u, 0.62, 0.04, 0.3, 1.24, 0.2, 'office_stone', bev=0.03, drop=('nz', 'ny'), axis='y', tint=B.tint(0.05))
B.blk((0, 1.28, LZ + 0.28), (2.6, 0.14, 0.62), 'iron', bev=0.03, tint=(0.9, 0.9, 0.95))  # canopy
B.blk((0, 1.37, LZ + 0.24), (2.4, 0.06, 0.5), 'iron_light', bev=0.0, drop=('ny',))
for x in (-1.15, 1.15):  # chains up to the wall
    B.box((x, 1.48, LZ + 0.3), (0.03, 0.22, 0.03), 'iron', rot=(-35, 0, 0))
for k, (w, d) in enumerate(((3.0, 0.62), (2.7, 0.42), (2.4, 0.22))):
    B.blk((0, 0.04 + k * 0.08, LZ + d / 2 - 0.02), (w, 0.08 + 0.001 * k, d), 'stone_warm', bev=0.02, drop=('ny',), tint=B.tint(0.05))
# shop windows either side, lit
for u in (-3.0, 3.0):
    bk.window(B, G, GL, front, u, 0.35, 1.05, 1.3, room='room_hall', panes=(3, 1), recess=0.05, frame='iron', sill='lime_dark',
              head='lime_dark')
for side, at in (('east', LX), ('west', -LX), ('back', -LZ)):
    F = bk.Face(side, at)
    for u in ((-0.9, 0.9) if side != 'back' else (-3.0, 0.0, 3.0)):
        bk.window(B, G, GL, F, u, 0.4, 1.05, 0.8 if side != 'back' else 1.2, room='room_hall', panes=(2, 1), recess=0.05, frame='iron',
                  sill='lime_dark', head='lime_dark')
# planters with ferns, boxy lamps on posts: life at the base
for x in (-1.75, 1.75):
    B.blk((x, 0.22, LZ + 0.42), (0.5, 0.44, 0.5), 'office_stone', bev=0.04, drop=('ny',), tint=B.tint(0.06))
    B.box((x, 0.445, LZ + 0.42), (0.4, 0.02, 0.4), 'soil', drop=('ny',))
    wk.tufts(B, [(x - 0.08, LZ + 0.4, 0.45), (x + 0.1, LZ + 0.46, 0.45)], cards=('fern_a',), s=1.15)
for x in (-4.1, 4.1):
    B.blk((x, 0.5, LZ + 0.35), (0.08, 1.0, 0.08), 'iron', bev=0.0, axis='y', drop=('ny',))
    B.blk((x, 0.04, LZ + 0.35), (0.2, 0.08, 0.2), 'iron', bev=0.015, drop=('ny',))
    B.lantern((x, 1.1, LZ + 0.35), 0.2, glow_geo=G)
wk.tufts(B, [(-4.9, 2.4), (4.95, 1.2), (-4.95, -1.6), (4.9, -2.3), (2.6, 2.5)], s=0.9)

# ------------------------------------------------------------------ the tower: a core, floor bands, pilasters, lit bays
B.blk((0, (LH + TOP) / 2 + 0.05, 0), (2 * TX - 0.16, TOP - LH, 2 * TZ - 0.16), 'lime', bev=0.0, drop=('ny', 'py'), tint=(0.8, 0.8, 0.82))
BAYS = ('world_bay_a', 'world_bay_b', 'world_bay_c')
faces = (('front', TZ, -TX, TX, 4), ('back', -TZ, -TX, TX, 4), ('east', TX, -TZ, TZ, 2), ('west', -TX, -TZ, TZ, 2))
CLOCK_Y = 6.88
for (side, at, a0, a1, nb) in faces:
    F = bk.Face(side, at)
    bw = (a1 - a0) / nb
    # pilasters (fat, each its own lean)
    for i in range(nb + 1):
        u = a0 + i * bw
        wide = 0.34 if i in (0, nb) else 0.22
        bk._blk(B, F, u, (LH + TOP) / 2, 0.0, wide, TOP - LH, 0.2 if i in (0, nb) else 0.14, 'lime', bev=0.03, axis='y',
                drop=('nz', 'ny', 'py'), tint=B.tint(0.04))
    for f in range(8):
        y0 = LH + f * FL
        # the floor band under each floor: a chunky lintel course
        bk._blk(B, F, (a0 + a1) / 2, y0 + 0.08, 0.03, a1 - a0 + 0.06, 0.16, 0.2, 'lime_dark', bev=0.025, drop=('nz',),
                tint=B.tint(0.035), sag=0.008)
        for i in range(nb):
            uc = a0 + (i + 0.5) * bw
            if side == 'front' and 5 <= f <= 6 and 1 <= i <= 2:
                continue  # the clock
            card = BAYS[(f * 3 + i * 7 + len(side)) % 3]
            w = bw - 0.24
            G.card(tuple(F.p(uc, y0 + 0.58, -0.075)), (w, 0.74), card, normal=tuple(F.N), mat='cards_room',
                   flip_u=(f + i) % 2 == 1)
            # a deep sill per bay
            bk._box(B, F, uc, y0 + 0.2, 0.0, w + 0.04, 0.05, 0.12, 'lime_dark', drop=('nz', 'ny'))
# behind the clock: plain wall
bk._box(B, front, 0, CLOCK_Y, -0.07, 2.2, 1.7, 0.02, 'lime', drop=('nz',))

# ------------------------------------------------------------------ the clock (octagon rim, painted face, iron hands)
cz = TZ + 0.1
wk.octo(B, (0, CLOCK_Y, TZ - 0.02), (0, CLOCK_Y, cz), 0.98, 'iron', up=(0, 1, 0), tint=(0.95, 0.95, 1.0))
wk.octo(B, (0, CLOCK_Y, cz), (0, CLOCK_Y, cz + 0.06), 0.98, 'brass', caps=(False, False))
B.card((0, CLOCK_Y, cz + 0.02), (1.62, 1.62), 'world_clock', normal=(0, 0, 1))
B.box((0.0, CLOCK_Y + 0.25, cz + 0.05), (0.08, 0.5, 0.03), 'ink', drop=('nz',))
B.box((0.22, CLOCK_Y, cz + 0.06), (0.44, 0.08, 0.03), 'ink', drop=('nz',))
B.box((0, CLOCK_Y, cz + 0.07), (0.12, 0.12, 0.04), 'brass')
B.steps((0, CLOCK_Y + 1.05, TZ + 0.08), (0.7, 0.24, 0.16), 2, 'lime_dark', inset=0.08)

# ------------------------------------------------------------------ cornice, roof, parapet
B.steps((0, TOP + 0.05, 0), (2 * TX + 0.36, 0.3, 2 * TZ + 0.36), 3, 'lime_dark', inset=0.08)
B.blk((0, TOP + 0.24, 0), (2 * TX - 0.1, 0.12, 2 * TZ - 0.1), 'slab', bev=0.0, drop=('ny',))
for i in range(9):  # tar-and-gravel roof, in patches
    for j in range(4):
        x0, z0 = -TX + 0.05 + i * (2 * TX - 0.1) / 9, -TZ + 0.05 + j * (2 * TZ - 0.1) / 4
        x1, z1 = x0 + (2 * TX - 0.1) / 9, z0 + (2 * TZ - 0.1) / 4
        B.quad([(x0, TOP + 0.301, z1), (x1, TOP + 0.301, z1), (x1, TOP + 0.301, z0), (x0, TOP + 0.301, z0)], 'cards', card='world_roof',
               flip_u=(i + j) % 2 == 1)
# a roof hatch and two vent boxes
B.blk((1.2, TOP + 0.5, 1.0), (0.9, 0.4, 0.7), 'lime_dark', bev=0.03, drop=('ny',), tint=B.tint(0.05))
B.blk((1.2, TOP + 0.74, 1.0), (1.0, 0.08, 0.8), 'iron', bev=0.02, rot=(0, 0, 4))
for (x, z) in ((-1.4, 1.2), (3.7, 0.9)):
    B.blk((x, TOP + 0.48, z), (0.34, 0.36, 0.34), 'steel', bev=0.02, drop=('ny',), tint=B.tint(0.05))
    B.blk((x, TOP + 0.7, z), (0.44, 0.08, 0.44), 'steel_dark', bev=0.015)
for (cx, cz_, sx, sz) in ((0, TZ - 0.06, 2 * TX, 0.16), (0, -TZ + 0.06, 2 * TX, 0.16), (TX - 0.06, 0, 0.16, 2 * TZ - 0.3), (-TX + 0.06, 0, 0.16, 2 * TZ - 0.3)):
    B.blk((cx, TOP + 0.42, cz_), (sx, 0.32, sz), 'lime', bev=0.025, drop=('ny',), tint=B.tint(0.04), sag=0.01)
for x in (-TX, TX):
    for z in (-TZ, TZ):
        B.steps((x, TOP + 0.5, z), (0.42, 0.5, 0.42), 2, 'lime', inset=0.06)

# ------------------------------------------------------------------ the BEAR ST. sign on the roof
SY0, SY1 = TOP + 0.5, 12.25
for x in (-2.4, 2.4):
    B.blk((x, (SY0 + SY1) / 2, -0.35), (0.16, SY1 - SY0 + 0.1, 0.5), 'iron', bev=0.02, axis='y', drop=('ny',), tint=(0.85, 0.85, 0.9))
    B.beam((x, SY0, -0.75), (x, SY1 - 0.6, -0.2), 0.08, mat='iron', bev=0.0)  # a brace
B.blk((0, 11.35, -0.18), (5.0, 1.55, 0.1), 'iron_light', bev=0.02, tint=(0.95, 0.95, 1.0))
B.blk((0, 12.17, -0.18), (5.1, 0.1, 0.18), 'iron', bev=0.0)
B.blk((0, 10.55, -0.18), (5.1, 0.1, 0.18), 'iron', bev=0.0)
wk.sign(B, (0, 11.36, -0.12), 'world_bearst', width=4.6, glow_geo=G, glow_card='world_bearst_glow')
wk.sign(B, (0, 11.36, -0.24), 'world_bearst', normal=(0, 0, -1), width=4.6, glow_geo=G, glow_card='world_bearst_glow')

# ------------------------------------------------------------------ the brass steam whistle
WX, WZ = 3.25, -1.0
B.blk((WX, TOP + 0.36, WZ), (0.5, 0.18, 0.5), 'iron', bev=0.03, drop=('ny',))
wk.octy(B, (WX, TOP + 0.42, WZ), 0.13, 1.1, 'brass', top=False)
wk.octy(B, (WX, TOP + 1.5, WZ), 0.2, 0.28, 'brass', r_top=0.26)
wk.octy(B, (WX, TOP + 1.78, WZ), 0.28, 0.12, 'copper', r_top=0.12)
B.box((WX + 0.24, TOP + 1.3, WZ), (0.4, 0.04, 0.04), 'iron')  # the pull lever
B.box((WX + 0.43, TOP + 1.2, WZ), (0.03, 0.2, 0.03), 'iron')
M.anchor('whistle', (WX, TOP + 1.95, WZ))

# ------------------------------------------------------------------ the flag pole and the flag
FX, FZ = -3.62, -1.12
B.blk((FX, TOP + 0.36, FZ), (0.36, 0.16, 0.36), 'iron', bev=0.03, drop=('ny',))
wk.octy(B, (FX, TOP + 0.4, FZ), 0.05, 13.5 - TOP - 0.4, 'chrome', r_top=0.04)
wk.octy(B, (FX, 13.5, FZ), 0.09, 0.14, 'brass', bottom=True)
fw, fh = 3.0, 1.5
fy = 12.5
pts1 = [(FX + 0.06, fy - fh / 2, FZ), (FX + 1.5, fy - fh / 2 - 0.08, FZ + 0.18), (FX + 1.5, fy + fh / 2 - 0.08, FZ + 0.18), (FX + 0.06, fy + fh / 2, FZ)]
pts2 = [(FX + 1.5, fy - fh / 2 - 0.08, FZ + 0.18), (FX + 3.0, fy - fh / 2 - 0.2, FZ - 0.05), (FX + 3.0, fy + fh / 2 - 0.2, FZ - 0.05), (FX + 1.5, fy + fh / 2 - 0.08, FZ + 0.18)]
B.quad(pts1, pt.sheet_mat('cards', 'world_flag_ca'), uv=pt.card_sub('world_flag_ca', 0, 0, 0.5, 1), double=True)
B.quad(pts2, pt.sheet_mat('cards', 'world_flag_ca'), uv=pt.card_sub('world_flag_ca', 0.5, 0, 1, 1), double=True)

M.bake_opts = dict(ao_dist=0.6, ao_rays=20, ao_strength=0.45, base_dark=0.86, base_h=0.6, top_light=0.06)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
