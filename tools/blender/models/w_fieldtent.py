"""Snapp's field tent (digModels.js makeFieldTent): a canvas A-frame tent with darker seam bands, a
ridge bar on two poles with an orange pennant, the front flap rolled back and tied (the cot with its
red blanket shows inside), guy ropes to pegs, a ground sheet; beside it the folding camp table with the
dig map (red X, blue route), a mug and a stack of notebooks.

Model space (FV 0.025, pivot 0): tent x -0.75..0.75, ridge 0.76, z -0.65..0.675, door on the right half
of the front (x > -0.15, up to ~0.6); poles at z +-0.725 up to 0.83; pegs at (+-1.05, +-0.9); cot x
-0.05..0.45, z -0.45..0.2 at 0.2; table at (-1.25, 0, 0.95) turned 0.3 rad, top 0.4..0.425, x +-0.3, z +-0.2.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'w_fieldtent'
BUDGET_KB = 25
FT = pt.MATS['fabric_white'][0]
pt.MATS.setdefault('canvas_t', (FT, 'lit', 0xead8a0))
pt.MATS.setdefault('canvas_d', (FT, 'lit', 0xb8a06a))
pt.MATS.setdefault('canvas_l', (FT, 'lit', 0xece2b8))
pt.MATS.setdefault('pennant', ('trim', 'lit', 0xff7a2a))
pt.MATS.setdefault('rope', ('trim', 'lit', 0xd8c898))
pt.MATS.setdefault('ground_sheet', ('trim', 'lit', 0x3e5a4a))

M = pt.Model(ID, seed=912)
B = M.obj('body')
rnd = M.rng
HW, RH, Z0, Z1 = 0.75, 0.76, -0.65, 0.675
ZC, ZL = (Z0 + Z1) / 2, Z1 - Z0
SL = math.hypot(HW, RH)
SA = math.degrees(math.atan2(RH, HW))

# ------------------------------------------------------------------ ground sheet, the canvas
B.box((0.0, 0.006, ZC), (1.42, 0.012, ZL - 0.04), 'ground_sheet')
for sgn in (-1, 1):
    cx, cy = sgn * HW / 2, RH / 2
    B.box((cx, cy, ZC), (SL + 0.03, 0.025, ZL + 0.04), 'canvas_t', rot=(0, 0, -sgn * SA), tint=B.tint(0.03))
    for z in (-0.4, -0.08, 0.24, 0.56):
        B.box((cx + sgn * 0.014 * math.sin(math.radians(SA)), cy + 0.014, z), (SL + 0.03, 0.006, 0.035), 'canvas_d', rot=(0, 0, -sgn * SA))
    B.box((sgn * (HW + 0.01), 0.02, ZC), (0.03, 0.04, ZL + 0.04), 'canvas_d')
B.box((0, RH + 0.012, ZC), (0.07, 0.03, ZL + 0.06), 'canvas_d')
# the back wall, the front: a closed left panel, a cap over the door
B.poly([(HW, 0.012, Z0 + 0.01), (-HW, 0.012, Z0 + 0.01), (0, RH, Z0 + 0.01)], 'canvas_t', thick=0.02)
B.poly([(-HW + 0.02, 0.012, Z1), (-0.15, 0.012, Z1), (-0.15, RH * (1 - 0.15 / HW), Z1)], 'canvas_t', thick=0.02)
B.poly([(-0.2, 0.56, Z1), (0.21, 0.56, Z1), (0, RH, Z1)], 'canvas_t', thick=0.02)
B.box((-0.15, 0.3, Z1 + 0.005), (0.025, 0.58, 0.012), 'canvas_d')
# the rolled flap tied back on the right, its ties
wk.octo(B, (0.2, 0.05, Z1 + 0.03), (0.15, 0.56, Z1 + 0.03), 0.04, 'canvas_l')
for y in (0.18, 0.42):
    B.box((0.2 - (y - 0.05) * 0.1, y, Z1 + 0.03), (0.1, 0.02, 0.1), 'rope')

# ------------------------------------------------------------------ poles, ridge bar, pennant, ropes, pegs
for z in (Z0 - 0.07, Z1 + 0.06):
    B.beam((0, 0.0, z), (0, 0.84, z), 0.04, h=0.04, mat='stick')
    B.blk((0, 0.86, z), (0.05, 0.04, 0.05), 'wood_honey', bev=0.008)
B.beam((0, RH + 0.04, Z0 - 0.07), (0, RH + 0.04, Z1 + 0.06), 0.03, h=0.03, mat='stick')
B.poly([(0.02, 0.84, Z1 + 0.06), (0.02, 0.98, Z1 + 0.06), (0.22, 0.92, Z1 + 0.06)], 'pennant', thick=0.008)
B.box((0, 0.93, Z1 + 0.06), (0.012, 0.18, 0.012), 'stick')
for sx in (-1, 1):
    for sz in (-1, 1):
        a = (sx * HW * 0.5, RH * 0.5, sz * (ZL / 2 - 0.05))
        b = (sx * 1.05, 0.05, sz * 0.92)
        B.beam(a, b, 0.012, h=0.012, mat='rope')
        B.blk((b[0], 0.03, b[2]), (0.03, 0.08, 0.03), 'wood_deep', bev=0.004, rot=(sz * 12, 0, -sx * 12))

# ------------------------------------------------------------------ the cot inside (seen through the door)
B.blk((0.2, 0.19, -0.12), (0.5, 0.04, 0.66), 'wood_honey', bev=0.006)
for (x, z) in ((-0.03, -0.43), (0.43, -0.43), (-0.03, 0.19), (0.43, 0.19)):
    B.box((x, 0.09, z), (0.03, 0.17, 0.03), 'wood_deep')
B.blk((0.22, 0.225, -0.08), (0.44, 0.04, 0.52), 'plaid', bev=0.012, tint=(1.0, 0.7, 0.62))
B.blk((0.22, 0.235, -0.38), (0.3, 0.05, 0.12), 'fabric_white', bev=0.018)

# ------------------------------------------------------------------ the camp table
TX, TZ, TA = -1.25, 0.95, 0.3
ca, sa = math.cos(TA), math.sin(TA)


def T(lx, ly, lz):
    return (TX + lx * ca + lz * sa, ly, TZ - lx * sa + lz * ca)


TD = math.degrees(TA)
B.blk(T(0, 0.412, 0), (0.62, 0.025, 0.42), 'wood_honey', bev=0.006, rot=(0, TD, 0), tint=B.tint(0.05))
for lx in (-0.275, 0.275):
    B.beam(T(lx, 0.0, -0.17), T(lx, 0.4, 0.17), 0.025, h=0.025, mat='wood_deep')
    B.beam(T(lx, 0.0, 0.17), T(lx, 0.4, -0.17), 0.025, h=0.025, mat='wood_deep')
B.box(T(-0.1, 0.427, 0.0), (0.32, 0.006, 0.32), 'paper', rot=(0, TD, 0))
for (lx, lz, r) in ((-0.15, -0.02, 45), (-0.15, -0.02, -45)):
    B.box(T(lx, 0.432, lz), (0.07, 0.006, 0.018), 'red', rot=(0, TD + r, 0))
for k in range(4):
    B.box(T(-0.2 + k * 0.05, 0.431, 0.08 + (0.02 if k % 2 else 0)), (0.055, 0.005, 0.012), 'paint_blue', rot=(0, TD + (20 if k % 2 else -20), 0))
wk.octy(B, T(0.17, 0.425, -0.1), 0.03, 0.07, 'enamel', top=True)
B.box(T(0.205, 0.46, -0.1), (0.015, 0.035, 0.012), 'enamel')
for k, m in enumerate(('red', 'paint_blue', 'green', 'wood_honey')):
    B.box(T(0.17 + (k % 2) * 0.008, 0.437 + k * 0.024, 0.09), (0.12, 0.022, 0.09), m, rot=(0, TD + (k * 7 - 10), 0))
wk.tufts(B, [(0.9, 0.5), (-0.9, -0.6), (0.6, -0.85), (-0.5, 0.95)], s=0.6, seed=41)

M.bake_opts = dict(ao_dist=0.3, ao_rays=24, ao_strength=0.5, base_dark=0.9, base_h=0.1, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
