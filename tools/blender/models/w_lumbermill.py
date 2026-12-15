"""Pip's lumber mill (npcProps4.js makeLumberMill): a board-and-batten shed on a stone footing with a
teal standing-seam tin gable roof (ridge front to back), open red barn doors with white Z braces, the
PIP'S LUMBER board on the gable, an octagon vent, a side window with green shutters and a flower box,
a stovepipe; on the west side the flume on stilts pouring onto an 8-spoke paddle wheel (node 'wheel'
rides the voxel wheel) over a wooden tub; in the yard a log scale with a big dial (node 'needle'),
a saw table with a circular blade (node 'blade'), a stickered plank stack under a broom, a log pile,
a chopping block with an axe, and splashes in the tub (node 'drops').

Voxel space (VS 0.05 shed, FV 0.025 details): shed x -1.1..0.25, z -0.95..-0.15 (front +z), eaves
0.95, ridge 1.6 at x -0.4; door x -0.7..-0.2 to 0.7; wheel centre (-1.275, 0.575, -0.475) r 0.45 (paddles
0.55), axle x; flume top 1.1; dial (0.125, 0.75, 0.25); saw blade (0.8125, 0.375, 0.2125) axis z.
Hooked in npcProps4.js makeLumberMill.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'w_lumbermill'
BUDGET_KB = 55
pt.MATS.setdefault('teal_tin', ('metal', 'lit', 0x3a9a9a))
pt.MATS.setdefault('teal_tin_l', ('metal', 'lit', 0x5ab8b0))
pt.MATS.setdefault('mill_wall', ('boards', 'lit', 0xd8b080))
pt.MATS.setdefault('barn_red', ('wood', 'lit', 0xc8402e))

M = pt.Model(ID, seed=501)
B = M.obj('body')
G = M.obj('glow', cast=False)
WCX, WCY, WCZ = -1.275, 0.575, -0.475
WH = M.obj('wheel', pivot=(WCX, WCY, WCZ))
BL = M.obj('blade', pivot=(0.8125, 0.375, 0.2125))
ND = M.obj('needle', pivot=(0.125, 0.75, 0.25))
DR = M.obj('drops', pivot=(WCX, 0.15, -0.05), cast=False)
rnd = M.rng
X0, X1, Z0, Z1 = -1.1, 0.25, -0.95, -0.15
XC = (X0 + X1) / 2
EAVE, RIDGE = 0.95, 1.55
ROOF = lambda x: RIDGE - abs(x - XC) / (XC - X0) * (RIDGE - EAVE)  # noqa: E731

# ------------------------------------------------------------------ footing, walls, battens, corner logs
for (cx, cz, sx, sz) in ((XC, Z1 + 0.03, X1 - X0 + 0.1, 0.07), (XC, Z0 - 0.03, X1 - X0 + 0.1, 0.07),
                         (X0 - 0.03, (Z0 + Z1) / 2, 0.07, Z1 - Z0), (X1 + 0.03, (Z0 + Z1) / 2, 0.07, Z1 - Z0)):
    n = max(2, int(max(sx, sz) / 0.45))
    for k in range(n):
        t = (k + 0.5) / n - 0.5
        long_x = sx > sz
        B.blk((cx + (t * sx if long_x else 0), 0.035, cz + (0 if long_x else t * sz)),
              ((sx / n - 0.01) if long_x else sx, 0.07 + rnd.uniform(0, 0.02), sz if long_x else (sz / n - 0.01)), 'stone',
              bev=0.015, drop=('ny',), tint=B.tint(0.08))
for x in (X0 + 0.025, X1 - 0.025):
    B.box((x, (EAVE + 0.06) / 2, (Z0 + Z1) / 2), (0.05, EAVE - 0.06, Z1 - Z0), 'mill_wall', tint=B.tint(0.04), uv_rot90=True)
for z, sgn in ((Z1 - 0.025, 1), (Z0 + 0.025, -1)):
    pts = [(X0, 0.06, z), (X1, 0.06, z), (X1, EAVE, z), (XC, RIDGE - 0.04, z), (X0, EAVE, z)]
    B.poly(pts if sgn > 0 else pts[::-1], 'mill_wall', thick=0.05, tint=B.tint(0.04), uv_rot90=True)
B.blk((-0.45, 0.38, Z1 - 0.06), (0.48, 0.64, 0.02), 'ink', bev=0.0)  # the dark inside the door
for i in range(8):
    x = X0 + 0.08 + i * 0.17
    for z, sgn in ((Z1 + 0.003, 1), (Z0 - 0.003, -1)):
        if sgn > 0 and -0.98 < x < 0.08:
            top = ROOF(x) - 0.05
            if x < -0.72 or x > -0.18:
                continue
            B.box((x, (0.76 + top) / 2, z), (0.03, top - 0.76, 0.015), 'wood_dark', tint=B.tint(0.08))
            continue
        top = ROOF(x) - 0.05
        B.box((x, (0.06 + top) / 2, z), (0.03, top - 0.06, 0.015), 'wood_dark', tint=B.tint(0.08))
for x in (X0, X1):
    for z in (Z0, Z1):
        B.box((x, EAVE / 2, z), (0.08, EAVE, 0.08), 'wood_deep')
B.box((XC, EAVE - 0.03, Z1 + 0.01), (X1 - X0, 0.05, 0.02), 'wood_honey')
B.box((XC, EAVE - 0.03, Z0 - 0.01), (X1 - X0, 0.05, 0.02), 'wood_honey')

# ------------------------------------------------------------------ open barn doors, lintel, sign, vent, window
B.blk((-0.45, 0.72, Z1 + 0.02), (0.56, 0.05, 0.05), 'wood_deep', bev=0.01)
for (a, b) in ((-0.97, -0.72), (-0.18, 0.07)):
    c = (a + b) / 2
    B.blk((c, 0.38, Z1 + 0.03), (b - a, 0.64, 0.03), 'barn_red', bev=0.006, tint=B.tint(0.04))
    for y in (0.08, 0.38, 0.68):
        B.box((c, y, Z1 + 0.05), (b - a, 0.04, 0.012), 'paint_white')
    for (y0, y1) in ((0.1, 0.36), (0.4, 0.66)):
        B.beam((a + 0.02, y0, Z1 + 0.05), (b - 0.02, y1, Z1 + 0.05), 0.035, h=0.012, mat='paint_white', bev=0.0, up=(0, 0, 1))
for k in range(3):  # planks leaning inside
    B.blk((-0.62 + k * 0.05, 0.25, Z1 - 0.12), (0.04, 0.45, 0.04), 'wood_honey', bev=0.006, rot=(0, 0, 4 + k * 2))
B.blk((-0.425, 1.075, Z1 + 0.03), (0.98, 0.26, 0.03), 'wood_honey', bev=0.01, tint=(1.0, 0.95, 0.85))
B.box((-0.425, 1.075, Z1 + 0.02), (1.02, 0.3, 0.02), 'wood_deep')
wk.sign(B, (-0.425, 1.13, Z1 + 0.047), 'world_pips', height=0.1)
wk.sign(B, (-0.425, 1.02, Z1 + 0.047), 'world_lumber', height=0.1)
wk.octo(B, (-0.45, 1.33, Z1 - 0.01), (-0.45, 1.33, Z1 + 0.03), 0.1, 'trim', caps=(False, True))
wk.octo(B, (-0.45, 1.33, Z1 + 0.0), (-0.45, 1.33, Z1 + 0.035), 0.06, 'ink', caps=(False, True))
WZ, WY = -0.6, 0.52
G.card((X1 + 0.002, WY, WZ), (0.3, 0.3), 'room_living', normal=(1, 0, 0), mat='cards_room')
for (dz, dy, sz, sy) in ((0, 0.17, 0.38, 0.04), (0, -0.17, 0.38, 0.04), (-0.17, 0, 0.04, 0.32), (0.17, 0, 0.04, 0.32), (0, 0, 0.3, 0.025),
                         (0, 0, 0.025, 0.3)):
    B.box((X1 + 0.02, WY + dy, WZ + dz), (0.035, sy, sz), 'trim')
for (dz, ang) in ((-0.26, 4), (0.26, -6)):
    B.blk((X1 + 0.025, WY, WZ + dz), (0.025, 0.34, 0.12), 'green', bev=0.008, rot=(ang, 0, 0))
B.blk((X1 + 0.05, WY - 0.21, WZ), (0.08, 0.06, 0.4), 'wood_dark', bev=0.01)
B.card((X1 + 0.06, WY - 0.13, WZ), (0.4, 0.12), 'flowers_a', normal=(1, 0, 0))

# ------------------------------------------------------------------ the teal tin roof (ridge front to back), stovepipe
for side in (-1, 1):
    x_out = (X0 - 0.1) if side < 0 else (X1 + 0.1)
    run = abs(x_out - XC)
    drop = (RIDGE + 0.05) - (EAVE - 0.03)
    ang = math.degrees(math.atan2(drop, run))
    L = math.hypot(drop, run)
    n = 7
    for i in range(n):
        z = Z0 - 0.1 + (i + 0.5) * (Z1 - Z0 + 0.2) / n
        B.box((XC + side * run / 2, (RIDGE + 0.05 + EAVE - 0.03) / 2, z), (L, 0.03, (Z1 - Z0 + 0.2) / n + 0.003),
              'teal_tin_l' if i % 2 else 'teal_tin', rot=(0, 0, -side * ang), tint=B.tint(0.04))
B.blk((XC, RIDGE + 0.07, (Z0 + Z1) / 2), (0.1, 0.05, Z1 - Z0 + 0.22), 'iron', bev=0.01)
wk.octy(B, (0.05, ROOF(0.05) - 0.05, -0.725), 0.045, 0.38, 'iron', top=True)
wk.octy(B, (0.05, ROOF(0.05) + 0.33, -0.725), 0.075, 0.04, 'iron', top=True, bottom=True)
M.anchor('smoke', (0.05, ROOF(0.05) + 0.4, -0.725))

# ------------------------------------------------------------------ the wheel side: axle box, flume on stilts, tub
B.blk((X0 - 0.04, WCY, WCZ), (0.08, 0.16, 0.16), 'wood_deep', bev=0.012)
wk.octo(B, (WCX + 0.1, WCY, WCZ), (X0 - 0.06, WCY, WCZ), 0.03, 'iron_light')
FY = 1.1
B.blk((WCX, FY + 0.02, -0.88), (0.3, 0.05, 0.6), 'wood', bev=0.008, tint=(0.85, 0.72, 0.58))
for x in (WCX - 0.13, WCX + 0.13):
    B.blk((x, FY + 0.08, -0.88), (0.04, 0.1, 0.6), 'wood_dark', bev=0.006)
B.box((WCX, FY + 0.07, -0.88), (0.22, 0.02, 0.6), 'water')
for z in (-1.12, -0.66):
    for x in (WCX - 0.13, WCX + 0.13):
        B.blk((x, FY / 2, z), (0.05, FY, 0.05), 'wood_dark', bev=0.008, axis='y', drop=('ny',))
B.box((WCX, FY - 0.25, -0.58), (0.18, 0.46, 0.02), 'water', tint=(1.1, 1.15, 1.2))  # the pour
B.box((WCX, FY - 0.2, -0.575), (0.08, 0.4, 0.02), 'foam')
TX0, TX1, TZ0, TZ1 = -1.5, -1.05, -1.05, 0.08
for (cx, cz, sx, sz) in (((TX0 + TX1) / 2, TZ0, TX1 - TX0, 0.04), ((TX0 + TX1) / 2, TZ1, TX1 - TX0, 0.04),
                         (TX0, (TZ0 + TZ1) / 2, 0.04, TZ1 - TZ0), (TX1, (TZ0 + TZ1) / 2, 0.04, TZ1 - TZ0)):
    B.blk((cx, 0.1, cz), (sx, 0.2, sz), 'wood', bev=0.006, drop=('ny',), tint=(0.8, 0.66, 0.52))
B.box(((TX0 + TX1) / 2, 0.15, (TZ0 + TZ1) / 2), (TX1 - TX0 - 0.04, 0.02, TZ1 - TZ0 - 0.04), 'water')
for (x, z) in ((-1.15, -0.1), (-1.4, -0.3), (-1.2, -0.85)):
    B.box((x, 0.165, z), (0.06, 0.01, 0.05), 'foam')
for (dx, dy, dz) in ((-0.06, 0.0, 0.0), (0.05, 0.04, 0.03), (0.0, 0.07, -0.04)):
    DR.box((WCX + dx, 0.15 + dy, -0.05 + dz), (0.035, 0.035, 0.035), 'foam')

# ------------------------------------------------------------------ the paddle wheel (axis x, 8 spokes, 12 paddles)
WR = 0.45
wk.wheel8(WH, (WCX, WCY, WCZ), WR, 0.2, 'wood', axis='x', spokes=8, rim=0.06, hub=0.07, hub_mat='iron', tint=(0.85, 0.7, 0.55))
for k in range(12):
    a = k * math.tau / 12
    c = (WCX, WCY + math.sin(a) * (WR + 0.03), WCZ + math.cos(a) * (WR + 0.03))
    WH.box(c, (0.24, 0.035, 0.13), 'wood_honey', rot=(-math.degrees(a), 0, 0), tint=WH.tint(0.08))

# ------------------------------------------------------------------ the log scale with its dial (needle node)
SX, SZ = 0.125, 0.375
B.blk((SX, 0.04, SZ), (0.42, 0.08, 0.36), 'iron', bev=0.012, drop=('ny',))
B.blk((SX, 0.1, SZ), (0.38, 0.04, 0.32), 'wood_honey', bev=0.008)
wk.octo(B, (SX - 0.15, 0.2, SZ), (SX + 0.15, 0.2, SZ), 0.075, 'logs', caps=(True, True))
B.blk((SX, 0.45, SZ - 0.14), (0.06, 0.7, 0.06), 'iron', bev=0.008, axis='y')
wk.octo(B, (SX, 0.75, 0.21), (SX, 0.75, 0.25), 0.17, 'brass', caps=(False, True))
wk.octo(B, (SX, 0.75, 0.22), (SX, 0.75, 0.255), 0.14, 'paint_cream', caps=(False, True))
for k in range(7):
    a = math.radians(150 - k * 20)
    B.box((SX + math.cos(a) * 0.115, 0.75 + math.sin(a) * 0.115, 0.258), (0.02, 0.02, 0.005), 'paint_red' if k >= 5 else 'ink')
ND.beam((SX, 0.75, 0.265), (SX + 0.06, 0.85, 0.265), 0.018, h=0.01, mat='paint_red', bev=0.0, up=(0, 0, 1))
ND.box((SX, 0.75, 0.268), (0.03, 0.03, 0.01), 'iron')
for k in range(2):
    wk.octy(B, (SX + 0.16, 0.08 + k * 0.035, SZ - 0.12), 0.035 - k * 0.006, 0.035, 'brass', top=True)

# ------------------------------------------------------------------ the saw table (blade node)
TX, TZ = 0.8, 0.2
B.blk((TX, 0.33, TZ), (0.62, 0.06, 0.3), 'wood_honey', bev=0.01, tint=(0.95, 0.85, 0.72))
for dx in (-0.26, 0.26):
    for dz in (-0.1, 0.1):
        B.beam((TX + dx, 0.0, TZ + dz), (TX + dx * 0.85, 0.3, TZ + dz * 0.8), 0.04, h=0.04, mat='wood_dark', bev=0.006)
B.blk((TX, 0.18, TZ), (0.2, 0.18, 0.1), 'iron', bev=0.01)
wk.octo(B, (TX + 0.34, 0.2, TZ), (TX + 0.37, 0.2, TZ), 0.09, 'iron')
B.blk((TX - 0.1, 0.38, TZ + 0.05), (0.4, 0.03, 0.12), 'wood', bev=0.006, tint=(1.0, 0.85, 0.65))
wk.octo(BL, (0.8125, 0.375, 0.2125 - 0.008), (0.8125, 0.375, 0.2125 + 0.008), 0.12, 'steel_light', caps=(True, True))
for k in range(8):
    a = math.radians(k * 45 + 22.5)
    BL.box((0.8125 + math.cos(a) * 0.125, 0.375 + math.sin(a) * 0.125, 0.2125), (0.03, 0.03, 0.014), 'steel_light', rot=(0, 0, k * 45 + 45))
BL.box((0.8125, 0.375, 0.2125), (0.04, 0.04, 0.03), 'iron')

# ------------------------------------------------------------------ the plank stack, log pile, chopping block
for k in range(5):
    y = 0.05 + k * 0.07
    for j in range(2):
        B.box((0.81 + rnd.uniform(-0.03, 0.03), y + 0.02, -0.76 + j * 0.25), (0.76, 0.04, 0.22), 'wood_honey',
              tint=B.tint(0.08, (1.0, 0.92, 0.8)), rot=(0, rnd.uniform(-2, 2), 0))
    for sx in (0.45, 0.8, 1.15):
        B.box((sx, y + 0.05, -0.63), (0.04, 0.02, 0.5), 'wood_dark')
B.beam((1.27, 0.0, -0.35), (1.32, 0.46, -0.35), 0.02, h=0.02, mat='wood_honey', bev=0.0)
B.blk((1.32, 0.48, -0.35), (0.08, 0.1, 0.04), 'straw', bev=0.008)
for (row, n) in ((0, 3), (1, 2), (2, 1)):
    for j in range(n):
        x = -1.1 + (j - (n - 1) / 2) * 0.17
        wk.octo(B, (x, 0.08 + row * 0.14, 0.38), (x, 0.08 + row * 0.14, 0.72), 0.075, 'logs', caps=(True, True), tint=B.tint(0.06))
for (x, z) in ((-1.35, 0.4), (-0.85, 0.4)):
    B.box((x, 0.12, z), (0.03, 0.24, 0.03), 'wood_dark')
wk.octy(B, (0.42, 0.0, 0.0), 0.1, 0.2, 'logs', top=False)
B.card((0.42, 0.202, 0.0), (0.2, 0.2), 'logend_sq_a', normal=(0, 1, 0))
B.beam((0.42, 0.2, 0.0), (0.3, 0.42, 0.06), 0.025, h=0.025, mat='wood_honey', bev=0.0)
B.blk((0.42, 0.21, 0.0), (0.1, 0.04, 0.02), 'iron', bev=0.006, rot=(0, 0, -20))
for i in range(4):  # sawdust
    B.box((TX + rnd.uniform(-0.3, 0.3), 0.006, TZ + rnd.uniform(-0.2, 0.3)), (0.06, 0.01, 0.05), 'straw', tint=B.tint(0.1))
wk.tufts(B, [(-1.4, 0.75), (1.3, 0.6), (0.4, -1.1), (-0.9, -1.15), (0.0, 0.7)], cards=('fern_a', 'flowers_a', 'flowers_b'), s=0.8)

M.bake_opts = dict(ao_dist=0.35, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
