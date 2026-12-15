"""Circuit fab (industry 2 x 2, industryModels.js buildCircuitFab): a clean white panelled shed with a
teal standing-seam roof (low pitch, falling to the front), a big steel-framed front window onto the
solder bench (a green board with chips, a cream CRT whose green screen flickers = node 'crt', a
soldering iron whose hot tip glows = node 'tip'), a slate-blue door with a brass knob, a step and a mat,
the CHIPS board (green neon at night), a roof vent box and an antenna with a red blinker (node 'blink'),
and the status lamp cage by the door (node 'statusLamp').

Model space (VF 0.05): walls x -0.85..0.85, z -0.8..0.35 (front +z), 1.15 high; window x -0.7..0.2,
y 0.35..0.9; door x 0.35..0.7 to 0.8; crt (-0.05, 0.575, 0.125); tip (-0.425, 0.525, 0.075); blink
(-0.575, 2.075, -0.475); lamp (0.75, 1.0, 0.36).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'ind_circuitfab'
BUDGET_KB = 40
pt.MATS.setdefault('panel_white', ('trim', 'lit', 0xeceae2))
pt.MATS.setdefault('teal_tin', ('metal', 'lit', 0x2a8a84))
pt.MATS.setdefault('teal_tin_l', ('metal', 'lit', 0x4ab0a8))
pt.MATS.setdefault('board_green', ('trim', 'lit', 0x2e7a34))

M = pt.Model(ID, seed=573)
B = M.obj('body')
G = M.obj('glow', cast=False)
CRT = M.obj('crt', pivot=(-0.05, 0.575, 0.125), cast=False)
TIP = M.obj('tip', pivot=(-0.425, 0.525, 0.075), cast=False)
BL = M.obj('blink', pivot=(-0.575, 2.075, -0.475), cast=False)
rnd = M.rng
X0, X1, Z0, Z1, H = -0.85, 0.85, -0.8, 0.35, 1.15

wk.conc(B, -0.95, 0.95, -0.95, 0.95)
B.blk((0, 0.07, (Z0 + Z1) / 2), (X1 - X0, 0.04, Z1 - Z0), 'concrete_dark', bev=0.0)  # the floor inside
# ------------------------------------------------------------------ walls: white panels with seams, the window and door holes
B.box((0, H / 2 + 0.03, Z0 + 0.025), (X1 - X0, H, 0.05), 'panel_white', tint=B.tint(0.02))
for x in (X0 + 0.025, X1 - 0.025):
    B.box((x, H / 2 + 0.03, (Z0 + Z1) / 2), (0.05, H, Z1 - Z0), 'panel_white', tint=B.tint(0.02))
F = Z1 - 0.025
for (cx, sx, cy, sy) in ((-0.775, 0.15, H / 2 + 0.03, H), (0.275, 0.15, H / 2 + 0.03, H), (0.775, 0.15, H / 2 + 0.03, H),
                         (-0.25, 0.9, 0.19, 0.3), (-0.25, 0.9, 1.04, 0.28), (0.525, 0.35, 0.99, 0.38)):
    B.box((cx, cy, F), (sx, sy, 0.05), 'panel_white', tint=B.tint(0.02))
for x in (-0.45, -0.05, 0.45):  # panel seams
    for (z, n) in ((Z1 + 0.002, 1), (Z0 - 0.002, -1)):
        if n > 0 and x != 0.45:
            continue
        B.box((x, H / 2 + 0.03, z), (0.02, H, 0.01), 'paint_grey')
for z in (-0.4, 0.0):
    for x in (X0 - 0.002, X1 + 0.002):
        B.box((x, H / 2 + 0.03, z), (0.01, H, 0.02), 'paint_grey')
B.box((0, 0.08, Z1 + 0.004), (X1 - X0, 0.06, 0.012), 'concrete_dark')
# the window frame + mullion (open, so the bench reads), the door
for (cx, cy, sx, sy) in ((-0.25, 0.35, 0.92, 0.05), (-0.25, 0.9, 0.92, 0.05), (-0.7, 0.625, 0.05, 0.6), (0.2, 0.625, 0.05, 0.6),
                         (-0.28, 0.625, 0.04, 0.55)):
    B.box((cx, cy, Z1 + 0.005), (sx, sy, 0.06), 'steel_dark')
B.box((-0.25, 0.33, Z1 + 0.05), (0.96, 0.03, 0.08), 'steel_dark')
B.blk((0.525, 0.43, Z1 - 0.01), (0.33, 0.76, 0.04), 'blue_steel', bev=0.008, tint=(0.75, 0.9, 0.95))
for (cx, cy, sx, sy) in ((0.35, 0.44, 0.03, 0.8), (0.7, 0.44, 0.03, 0.8), (0.525, 0.82, 0.38, 0.03)):
    B.box((cx, cy, Z1 + 0.01), (sx, sy, 0.04), 'steel_dark')
B.box((0.64, 0.43, Z1 + 0.02), (0.04, 0.04, 0.03), 'brass')
B.blk((0.525, 0.04, Z1 + 0.09), (0.45, 0.04, 0.13), 'concrete', bev=0.008)
B.box((0.525, 0.065, Z1 + 0.2), (0.36, 0.01, 0.14), 'paint_blue', tint=(0.6, 0.7, 0.75))

# ------------------------------------------------------------------ the solder bench, board, CRT (node), iron + hot tip (node)
B.blk((-0.3, 0.2, 0.0), (0.8, 0.3, 0.28), 'wood_dark', bev=0.01)
B.blk((-0.3, 0.37, 0.02), (0.88, 0.04, 0.36), 'wood_honey', bev=0.008)
B.box((-0.475, 0.4, 0.05), (0.28, 0.015, 0.22), 'board_green')
for (x, z) in ((-0.55, 0.02), (-0.45, 0.12), (-0.4, 0.02)):
    B.box((x, 0.415, z), (0.05, 0.015, 0.04), 'ink')
for x in (-0.6, -0.5, -0.4):
    B.box((x, 0.413, 0.12), (0.02, 0.01, 0.02), 'brass')
B.blk((-0.075, 0.55, -0.05), (0.3, 0.3, 0.24), 'paint_cream', bev=0.03)
B.blk((-0.075, 0.42, 0.1), (0.2, 0.06, 0.06), 'paint_cream', bev=0.01, tint=(0.88, 0.86, 0.8))
B.box((-0.075, 0.57, 0.072), (0.24, 0.22, 0.01), 'ink')
CRT.box((-0.075, 0.57, 0.08), (0.2, 0.18, 0.01), 'glow_green')
CRT.box((-0.075, 0.58, 0.086), (0.2, 0.02, 0.004), 'glow_white')
B.beam((-0.3, 0.43, 0.22), (-0.44, 0.52, 0.08), 0.025, h=0.025, mat='steel_dark', bev=0.0)
B.blk((-0.29, 0.43, 0.23), (0.06, 0.05, 0.06), 'paint_red', bev=0.008)
TIP.box((-0.45, 0.525, 0.07), (0.035, 0.035, 0.035), 'fire')
TIP.box((-0.49, 0.525, 0.04), (0.025, 0.025, 0.025), 'glow_white')

# ------------------------------------------------------------------ the teal roof, vent box, antenna (blink node), the sign
RZ0, RZ1 = -0.92, 0.4
for i in range(10):
    x = -0.97 + (i + 0.5) * 1.94 / 10
    B.box((x, 1.24 + (0.01 if i % 2 else 0), (RZ0 + RZ1) / 2), (1.94 / 10 + 0.003, 0.04, RZ1 - RZ0), 'teal_tin_l' if i % 2 else 'teal_tin',
          rot=(4.5, 0, 0), tint=B.tint(0.03))
B.box((0, 1.18, RZ1 - 0.01), (1.96, 0.04, 0.03), 'teal_tin_l')
B.blk((0.45, 1.36, -0.45), (0.3, 0.16, 0.3), 'steel', bev=0.012)
B.box((0.45, 1.46, -0.45), (0.22, 0.04, 0.22), 'steel_dark')
for k in range(3):
    B.box((0.45, 1.31 + k * 0.04, -0.29), (0.24, 0.015, 0.01), 'steel_dark')
B.box((-0.575, 1.65, -0.475), (0.03, 0.75, 0.03), 'steel_light')
B.box((-0.575, 1.725, -0.475), (0.24, 0.025, 0.025), 'steel_light')
B.box((-0.575, 1.875, -0.475), (0.14, 0.025, 0.025), 'steel_light')
B.box((-0.575, 2.03, -0.475), (0.03, 0.05, 0.03), 'steel_light')
BL.box((-0.575, 2.075, -0.475), (0.05, 0.05, 0.05), 'glow_red')
B.blk((-0.2, 1.075, Z1 + 0.035), (0.82, 0.26, 0.03), 'navy', bev=0.008, tint=(0.4, 0.6, 0.6))
wk.sign(B, (-0.2, 1.075, Z1 + 0.052), 'world_chips', height=0.21, glow_geo=G, glow_card='world_chips_glow')
wk.status_lamp(M, (0.75, 1.0, 0.36))
B.box((0.75, 0.9, 0.36), (0.06, 0.03, 0.05), 'iron')
wk.tufts(B, [(-0.92, 0.7), (0.92, 0.7), (-0.9, -0.88)], cards=('fern_a', 'flowers_a', 'fern_a'), s=0.7)

M.bake_opts = dict(ao_dist=0.35, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
