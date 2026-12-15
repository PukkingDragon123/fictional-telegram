"""Machine shop (industry 2 x 2, industryModels.js buildShop): a corrugated tin shed open at the front,
a sawtooth roof of three teeth with glass on the steep front faces, a window strip on the side walls,
the SHOP board with a brass gear on the front roof edge; inside a stamping press (node 'ram' drops,
node 'hot' = the glowing plate), a lathe on a bench (node 'chuck' spins on x), a crane rail with a
hook and a dangling gear (node 'hook' swings); outside the east wall a big 8-spoke flywheel (node
'fly', axle x) with its belt (node 'belt'); crates of parts out front; a stovepipe (smoke), the
status lamp cage on the roof (node 'statusLamp').

Model space (VF 0.05): pad -0.95..0.95; ram (-0.625, 0.925, -0.525), hot (-0.625, 0.425, -0.525), chuck
(0.325, 0.75, -0.425), fly (1.075, 0.725, -0.325), belt (0.975, 0.725, -0.325), hook (0.125, 1.275,
-0.125), lamp (-0.55, 1.75, 0.5), smoke (0.95, 1.5, -0.8).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_shop'
BUDGET_KB = 40
pt.MATS.setdefault('tin', ('metal', 'lit', 0xa8aeb0))
pt.MATS.setdefault('tin_light', ('metal', 'lit', 0xc4c8c8))
pt.MATS.setdefault('sky_glass', ('trim', 'lit', 0x9ad8e8))

M = pt.Model(ID, seed=318)
B = M.obj('body')
RAM = M.obj('ram', pivot=(-0.625, 0.925, -0.525))
HOT = M.obj('hot', pivot=(-0.625, 0.425, -0.525), cast=False)
CH = M.obj('chuck', pivot=(0.325, 0.75, -0.425))
FLY = M.obj('fly', pivot=(1.075, 0.725, -0.325))
BLT = M.obj('belt', pivot=(0.975, 0.725, -0.325))
HK = M.obj('hook', pivot=(0.125, 1.275, -0.125))
rnd = M.rng
WH = 1.28

wk.conc(B, -0.95, 0.95, -0.95, 0.95)
# ------------------------------------------------------------------ corrugated walls (back, sides), posts, window strips
for i in range(8):  # back wall
    x = -0.92 + (i + 0.5) * 1.84 / 8
    B.box((x, WH / 2 + 0.03, -0.92 + (0.008 if i % 2 else 0)), (1.84 / 8 + 0.003, WH - 0.02, 0.03), 'tin_light' if i % 2 else 'tin')
for xs in (-0.92, 0.92):
    for i in range(7):
        z = -0.92 + (i + 0.5) * 1.6 / 7
        B.box((xs + (0.008 if i % 2 else 0) * (1 if xs > 0 else -1), 0.38, z), (0.03, 0.66, 1.6 / 7 + 0.003), 'tin_light' if i % 2 else 'tin')
        B.box((xs + (0.008 if i % 2 else 0) * (1 if xs > 0 else -1), 1.15, z), (0.03, 0.26, 1.6 / 7 + 0.003), 'tin_light' if i % 2 else 'tin')
    B.box((xs, 0.86, -0.12), (0.025, 0.3, 1.6), 'sky_glass')
    for z in (-0.4, 0.2):
        B.box((xs * 1.01, 0.86, z), (0.03, 0.3, 0.03), 'iron')
    B.box((xs * 1.01, 0.72, -0.12), (0.035, 0.03, 1.62), 'iron')
    B.box((xs * 1.01, 1.0, -0.12), (0.035, 0.03, 1.62), 'iron')
for x in (-0.92, 0.0, 0.92):
    B.blk((x, WH / 2 + 0.03, 0.7), (0.07, WH, 0.07), 'blue_steel', bev=0.01, axis='y')
B.blk((0.0, WH + 0.02, 0.7), (1.9, 0.06, 0.08), 'blue_steel', bev=0.01)

# ------------------------------------------------------------------ the sawtooth roof: 3 teeth, glass on the steep front faces
T = 3
D = 1.84 / T
for k in range(T):
    z0 = -0.92 + k * D  # back of the tooth (low)
    z1 = z0 + D         # front (high, glazed)
    lo, hi = WH + 0.04, WH + 0.42
    ang = math.degrees(math.atan2(hi - lo, D))
    L = math.hypot(hi - lo, D)
    for i in range(5):
        x = -0.97 + (i + 0.5) * 1.94 / 5
        B.box((x, (lo + hi) / 2 + (0.01 if i % 2 else 0), (z0 + z1) / 2), (1.94 / 5 + 0.003, 0.03, L + 0.02),
              'tin_light' if i % 2 else 'tin', rot=(-ang, 0, 0), tint=B.tint(0.04))
    B.box((0.0, (lo + hi) / 2 + 0.01, z1 - 0.005), (1.9, hi - lo, 0.02), 'sky_glass')
    for x in (-0.5, 0.5):
        B.box((x, (lo + hi) / 2 + 0.01, z1 + 0.008), (0.03, hi - lo, 0.02), 'iron')
    B.box((0.0, hi + 0.01, z1), (1.96, 0.035, 0.045), 'iron')
    for xs in (-0.95, 0.95):  # gable triangle of each tooth
        B.poly([(xs, lo, z0), (xs, lo, z1), (xs, hi, z1)] if xs > 0 else [(xs, lo, z1), (xs, lo, z0), (xs, hi, z1)], 'tin', thick=0.02)

# ------------------------------------------------------------------ the SHOP board, gear, status lamp, stovepipe
w, h = wk.sign(B, (-0.12, WH + 0.2, 0.975), 'world_shop', height=0.22)
B.blk((-0.12, WH + 0.2, 0.955), (w + 0.05, h + 0.05, 0.03), 'iron', bev=0.006)
wk.gear(B, (0.42, WH + 0.2, 0.965), 0.14, 0.04, 'brass', axis='z', teeth=8)
wk.status_lamp(M, (-0.55, 1.75, 0.5))
B.box((-0.55, 1.62, 0.5), (0.025, 0.18, 0.025), 'iron')
wk.octy(B, (0.98, 0.9, -0.8), 0.05, 0.58, 'iron', top=True)
wk.octy(B, (0.98, 1.47, -0.8), 0.075, 0.04, 'iron', top=True, bottom=True)
B.box((0.96, 1.0, -0.8), (0.06, 0.03, 0.03), 'iron')
M.anchor('smoke', (0.95, 1.5, -0.8))

# ------------------------------------------------------------------ the stamping press (ram + hot plate nodes)
PX, PZ = -0.625, -0.525
B.blk((PX, 0.15, PZ), (0.4, 0.24, 0.34), 'iron', bev=0.015, drop=('ny',))
B.blk((PX, 0.33, PZ), (0.26, 0.08, 0.22), 'steel_light', bev=0.01)
for dx in (-0.17, 0.17):
    B.blk((PX + dx, 0.62, PZ - 0.06), (0.07, 0.95, 0.07), 'red_steel', bev=0.01, axis='y')
B.blk((PX, 1.11, PZ - 0.06), (0.44, 0.1, 0.12), 'red_steel', bev=0.012)
B.box((PX, 1.0, PZ), (0.06, 0.16, 0.06), 'steel_light')
RAM.blk((PX, 0.87, PZ), (0.24, 0.14, 0.2), 'steel_dark', bev=0.012)
RAM.box((PX, 0.78, PZ), (0.18, 0.04, 0.16), 'steel_light')
HOT.box((PX, 0.385, PZ), (0.18, 0.025, 0.14), 'fire')
wk.hazard(B, (PX, 0.2, PZ + 0.172), (0.4, 0.05), n=6)

# ------------------------------------------------------------------ the lathe on its bench (chuck node)
B.blk((0.4, 0.5, -0.45), (0.8, 0.06, 0.34), 'wood_honey', bev=0.01, tint=(0.95, 0.85, 0.7))
for dx in (-0.36, 0.36):
    for dz in (-0.14, 0.14):
        B.box((0.4 + dx, 0.24, -0.45 + dz), (0.05, 0.46, 0.05), 'blue_steel')
B.blk((0.17, 0.66, -0.425), (0.18, 0.26, 0.2), 'green_steel', bev=0.015)
B.blk((0.65, 0.62, -0.425), (0.12, 0.18, 0.16), 'green_steel', bev=0.015)
B.blk((0.42, 0.55, -0.425), (0.6, 0.04, 0.12), 'iron', bev=0.006)
wk.octo(CH, (0.3, 0.75, -0.425), (0.36, 0.75, -0.425), 0.08, 'steel_light', up=(1, 0, 0))
for k in range(3):
    a = k * math.tau / 3
    CH.box((0.335, 0.75 + math.sin(a) * 0.06, -0.425 + math.cos(a) * 0.06), (0.05, 0.03, 0.03), 'iron', rot=(math.degrees(a), 0, 0))
wk.octo(CH, (0.36, 0.75, -0.425), (0.59, 0.75, -0.425), 0.03, 'copper')

# ------------------------------------------------------------------ the crane rail, hook node with a dangling gear
B.blk((0.125, WH - 0.02, -0.125), (1.8, 0.06, 0.06), 'yellow_steel', bev=0.008)
B.blk((0.125, WH - 0.08, -0.125), (0.12, 0.06, 0.1), 'iron', bev=0.008)
for k in range(5):
    HK.box((0.125, 1.18 - k * 0.07, -0.125), (0.025, 0.05, 0.015) if k % 2 else (0.015, 0.05, 0.025), 'iron')
HK.box((0.125, 0.8, -0.125), (0.05, 0.05, 0.03), 'iron')
HK.beam((0.125, 0.78, -0.125), (0.17, 0.72, -0.125), 0.025, h=0.025, mat='iron', bev=0.0)
wk.gear(HK, (0.125, 0.6, -0.125), 0.12, 0.04, 'brass', axis='z', teeth=7)

# ------------------------------------------------------------------ the flywheel (node) and belt (node) outside the east wall
wk.wheel8(FLY, (1.075, 0.725, -0.325), 0.34, 0.07, 'red_steel', axis='x', spokes=8, rim=0.06, hub=0.07)
B.blk((1.0, 0.36, -0.325), (0.1, 0.72, 0.1), 'iron', bev=0.01, axis='y', drop=('ny',))
B.blk((1.0, 0.04, -0.325), (0.22, 0.08, 0.3), 'iron', bev=0.01, drop=('ny',))
for (y0, y1) in ((0.73 + 0.3, 0.85), (0.73 - 0.3, 0.62)):
    BLT.beam((1.03, y0, -0.325), (0.93, y1, -0.325), 0.02, h=0.04, mat='rubber', bev=0.0, up=(0, 0, 1))

# ------------------------------------------------------------------ crates of parts out front
for (x, z, s, r) in ((0.55, 0.82, 0.26, 8), (0.78, 0.8, 0.2, -6), (0.62, 0.84, 0.18, 20)):
    y = 0.05 + s / 2 if r != 20 else 0.05 + 0.26 + s / 2
    B.blk((x, y, z), (s, s, s), 'wood', bev=0.012, rot=(0, r, 0), tint=(0.85, 0.72, 0.58))
wk.tufts(B, [(-0.9, 0.9), (0.95, 0.4)], cards=('fern_a', 'flowers_b'), s=0.7)

M.bake_opts = dict(ao_dist=0.35, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
