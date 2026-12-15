"""Smelter (industry 2 x 2, industryModels.js buildSmelter): a brick furnace with a stepped octagon
dome, iron corner straps on a stone course, an arched mouth glowing with coals (node 'fire', flickers),
a brass ingot plate, a tall octagon brick chimney with iron bands (smoke at its top), leather bellows
on the left wall (node 'bellows', squeezes), a crucible gantry on the right with the tipping pot
(node 'pot'), the molten stream (node 'pour', shown while pouring), glowing ingots in the moulds
(node 'molds', shown while hot), a stack of cooled ingots, a coal pile with a shovel, and the status
lamp cage (node 'statusLamp').

Model space (VF 0.05, at() = cell centres): pad x / z -0.95..0.95; fire pivot (-0.225, 0.225, 0.125);
bellows (-0.875, 0.225, -0.125); pot (0.625, 0.725, -0.075) tips on x toward +z; pour (0.775, 0.725,
0.175); molds (0.625, 0.275, 0.575); smoke (-0.45, 2.85, -0.5); lamp (0.25, 1.48, 0.2).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_smelter'
BUDGET_KB = 40

M = pt.Model(ID, seed=214)
B = M.obj('body')
FI = M.obj('fire', pivot=(-0.225, 0.225, 0.125), cast=False)
BE = M.obj('bellows', pivot=(-0.875, 0.225, -0.125))
PO = M.obj('pot', pivot=(0.625, 0.725, -0.075))
PR = M.obj('pour', pivot=(0.775, 0.725, 0.175), cast=False)
MO = M.obj('molds', pivot=(0.625, 0.275, 0.575), cast=False)
rnd = M.rng

wk.conc(B, -0.95, 0.95, -0.95, 0.95)
# ------------------------------------------------------------------ the furnace
FX0, FX1, FZ0, FZ1, FH = -0.72, 0.28, -0.62, 0.32, 1.02
FXC, FZC = (FX0 + FX1) / 2, (FZ0 + FZ1) / 2
B.blk((FXC, 0.1, FZC), (FX1 - FX0 + 0.08, 0.1, FZ1 - FZ0 + 0.08), 'stone', bev=0.015, tint=B.tint(0.05))
B.blk((FXC, (FH + 0.15) / 2, FZC), (FX1 - FX0, FH - 0.15, FZ1 - FZ0), 'brick', bev=0.02, tint=B.tint(0.03))
for k, (r, h) in enumerate(((0.56, 0.14), (0.44, 0.14), (0.3, 0.12))):
    y = FH + sum(hh for _, hh in ((0.56, 0.14), (0.44, 0.14), (0.3, 0.12))[:k])
    wk.octy(B, (FXC, y, FZC), r, h, 'brick', top=True, tint=B.tint(0.04))
for x in (FX0, FX1):
    for z in (FZ0, FZ1):
        B.box((x, (FH + 0.15) / 2, z), (0.05, FH - 0.12, 0.05), 'iron')
for y in (0.45, 0.85):
    B.box((FXC, y, FZ1 + 0.006), (FX1 - FX0 + 0.02, 0.035, 0.012), 'iron')
# the arched mouth: a dark hole, a stone arch, coals on the sill, the fire inside
MX, MW = -0.225, 0.36
B.box((MX, 0.35, FZ1 + 0.004), (MW, 0.36, 0.01), 'soot')
for (dx, dy) in ((-MW / 2 - 0.035, 0.0), (MW / 2 + 0.035, 0.0)):
    B.blk((MX + dx, 0.35, FZ1 + 0.03), (0.07, 0.4, 0.06), 'stone_warm', bev=0.012)
for k in range(5):
    a = math.radians(180 - k * 45)
    B.blk((MX + math.cos(a) * 0.2, 0.55 + math.sin(a) * 0.08, FZ1 + 0.03), (0.09, 0.07, 0.06), 'stone_warm', bev=0.01, rot=(0, 0, math.degrees(a) - 90))
B.blk((MX, 0.16, FZ1 + 0.06), (MW + 0.16, 0.05, 0.12), 'stone_warm', bev=0.012)
for k in range(5):
    FI.box((MX - 0.12 + k * 0.06, 0.2 + rnd.uniform(0, 0.02), FZ1 + 0.03), (0.05, 0.04, 0.05), 'fire', rot=(0, rnd.uniform(0, 40), 0))
FI.box((MX, 0.33, FZ1 - 0.02), (0.22, 0.2, 0.02), 'fire')
FI.box((MX - 0.05, 0.42, FZ1 - 0.015), (0.08, 0.14, 0.02), 'glow_white')
FI.box((MX + 0.06, 0.4, FZ1 - 0.015), (0.06, 0.1, 0.02), 'glow_white')
B.blk((MX, 0.7, FZ1 + 0.012), (0.26, 0.12, 0.02), 'brass', bev=0.006)
B.box((MX, 0.7, FZ1 + 0.025), (0.12, 0.04, 0.01), 'copper')

# ------------------------------------------------------------------ the chimney
CX, CZ = -0.45, -0.5
wk.octy(B, (CX, FH, CZ), 0.19, 1.72, 'brick', top=False, r_top=0.15)
for y in (1.35, 1.85, 2.35):
    k = (y - FH) / 1.72
    wk.octy(B, (CX, y, CZ), 0.2 - 0.04 * k, 0.05, 'iron', top=True, bottom=True)
wk.octy(B, (CX, FH + 1.72, CZ), 0.19, 0.08, 'brick', top=True, bottom=True)
M.anchor('smoke', (-0.45, 2.85, -0.5))

# ------------------------------------------------------------------ the bellows (node), coal pile, shovel
BE.blk((-0.875, 0.24, -0.125), (0.14, 0.03, 0.34), 'wood_honey', bev=0.006)
BE.blk((-0.875, 0.33, -0.125), (0.12, 0.15, 0.3), 'leather', bev=0.02)
BE.blk((-0.875, 0.42, -0.125), (0.14, 0.03, 0.34), 'wood_honey', bev=0.006)
BE.box((-0.875, 0.45, -0.31), (0.03, 0.06, 0.1), 'wood_deep')
B.box((-0.79, 0.3, -0.125), (0.1, 0.04, 0.04), 'brass')
B.blk((-0.875, 0.13, -0.125), (0.16, 0.18, 0.16), 'wood_dark', bev=0.01)
for k in range(9):
    a, rr = rnd.uniform(0, math.tau), rnd.uniform(0, 0.16)
    B.blk((-0.72 + math.cos(a) * rr, 0.06 + (0.16 - rr) * 0.5, 0.62 + math.sin(a) * rr * 0.8), (0.09, 0.07, 0.08), 'coal', bev=0.015,
          rot=(rnd.uniform(-20, 20), rnd.uniform(0, 90), 0))
B.beam((-0.48, 0.05, 0.72), (-0.42, 0.55, 0.55), 0.03, h=0.03, mat='wood_honey', bev=0.0)
B.blk((-0.49, 0.1, 0.75), (0.1, 0.12, 0.03), 'iron', bev=0.008, rot=(-15, 0, 0))

# ------------------------------------------------------------------ the crucible gantry and the pot (node)
for x in (0.42, 0.83):
    B.blk((x, 0.45, -0.075), (0.06, 0.8, 0.06), 'iron', bev=0.008, axis='y')
B.blk((0.625, 0.86, -0.075), (0.5, 0.05, 0.07), 'iron', bev=0.008)
B.box((0.625, 0.8, -0.075), (0.03, 0.1, 0.03), 'iron')
wk.octy(PO, (0.625, 0.47, -0.075), 0.12, 0.22, 'iron', top=False, bottom=True, r_top=0.14)
PO.box((0.625, 0.69, -0.075), (0.2, 0.012, 0.2), 'fire')
PO.box((0.625, 0.7, 0.07), (0.07, 0.03, 0.06), 'iron')
for x in (0.49, 0.76):
    PO.box((x, 0.6, -0.075), (0.03, 0.03, 0.03), 'iron')
PO.beam((0.49, 0.6, -0.075), (0.625, 0.725, -0.075), 0.015, h=0.015, mat='iron', bev=0.0)
PO.beam((0.76, 0.6, -0.075), (0.625, 0.725, -0.075), 0.015, h=0.015, mat='iron', bev=0.0)
PR.box((0.775, 0.5, 0.25), (0.05, 0.4, 0.05), 'fire')
PR.box((0.775, 0.5, 0.25), (0.025, 0.42, 0.06), 'glow_white')

# ------------------------------------------------------------------ the mould table, hot ingots (node), cool ingot stack
B.blk((0.625, 0.22, 0.575), (0.5, 0.05, 0.28), 'wood_dark', bev=0.008)
for dx in (-0.21, 0.21):
    for dz in (-0.1, 0.1):
        B.box((0.625 + dx, 0.1, 0.575 + dz), (0.04, 0.2, 0.04), 'wood_deep')
for k in range(3):
    B.blk((0.5 + k * 0.125, 0.26, 0.575), (0.1, 0.04, 0.2), 'iron', bev=0.006)
    MO.box((0.5 + k * 0.125, 0.285, 0.575), (0.07, 0.02, 0.16), 'fire')
for row in range(3):
    for j in range(3 - row):
        B.blk((0.55 + j * 0.11 + row * 0.055, 0.08 + row * 0.045, -0.7), (0.1, 0.045, 0.2) if row % 2 == 0 else (0.1, 0.045, 0.2),
              'copper' if (j + row) % 2 else 'iron_light', bev=0.008, rot=(0, row * 90 % 180, 0))
wk.status_lamp(M, (0.25, 1.48, 0.2))
B.box((0.25, 1.24, 0.2), (0.025, 0.4, 0.025), 'iron')
wk.tufts(B, [(-0.9, 0.9), (0.92, -0.88)], cards=('fern_a', 'flowers_b'), s=0.7)

M.bake_opts = dict(ao_dist=0.35, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
