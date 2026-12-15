"""Gear Station (1x1, facilityModels.gearstation): a plank deck, a back panel with two meshed gears
(brass 8 teeth, copper 7 teeth), a grinding wheel on a log post over a water trough, a red-knobbed
lever, an axe resting on the wheel, a spare gear and a tooth file on the deck.

The wheel, the gears, the lever and the sparks are unnamed animated parts of the extra model: the
generic hook cannot ride them, so they stand still here (report).
    <bvenv python> tools/blender/models/gearstation.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'gearstation'
M, B, G, rnd = model(ID, seed=41)


def gear(c, r, z0, z1, mat, teeth=8, tint=(1, 1, 1), hub='iron', turn=0.0):
    """a chunky cartoon gear facing +z: an octagon disc (flat radius r), square teeth standing off its
    rim (no faces buried in each other: the AO bake would blacken them), a hub"""
    x, y = c
    R = r / math.cos(math.pi / 8)
    prof = [(math.cos(math.radians(22.5 + 45 * k)) * R, math.sin(math.radians(22.5 + 45 * k)) * R) for k in range(8)]
    B.prism((x, y, z0), (x, y, z1), prof, mat, tint=tint)
    th = r * 0.3
    for k in range(teeth):
        a = 2 * math.pi * k / teeth + math.radians(turn)
        B.box((x + math.cos(a) * (r + th / 2 - 0.004), y + math.sin(a) * (r + th / 2 - 0.004), (z0 + z1) / 2),
              (th, r * 0.36, (z1 - z0) * 0.9), mat, rot=(0, 0, math.degrees(a)), tint=tint, drop=('nz',))
    B.box((x, y, z1 + 0.012), (r * 0.42, r * 0.42, 0.024), hub, rot=(0, 0, 45), drop=('nz',))


# ------------------------------------------------------------------ deck
for k in range(4):
    z = -0.35 + k * 0.233
    B.blk((0, 0.05, z), (1.0, 0.1, 0.22), 'wood_honey', bev=0.02, axis='x', drop=('ny',), tint=(1.08, 0.95, 0.8) if k % 2 else (1, 0.9, 0.76))
for z in (-0.4, 0.4):
    B.blk((0, 0.055, z), (1.0, 0.11, 0.05), 'wood_dark', bev=0.012, axis='x', drop=('ny',))

# ------------------------------------------------------------------ back panel with the two meshed gears
B.blk((0.25, 0.63, -0.275), (0.5, 1.05, 0.06), 'wood', bev=0.02, drop=('ny',), tint=(0.95, 0.8, 0.66))
for x in (0.015, 0.485):
    B.blk((x, 0.63, -0.27), (0.05, 1.05, 0.075), 'wood_dark', bev=0.012, drop=('ny',))
B.blk((0.25, 1.14, -0.27), (0.54, 0.06, 0.08), 'wood_dark', bev=0.012)
gear((0.27, 0.86), 0.17, -0.24, -0.17, 'brass', teeth=8, tint=(1.1, 1.0, 0.85), hub='brass', turn=10)
gear((0.27, 0.54), 0.14, -0.235, -0.165, 'copper', teeth=7, tint=(1.05, 0.95, 0.9), hub='brass')

# ------------------------------------------------------------------ grinding wheel on its post, water trough under it
B.blk((-0.175, 0.57, -0.175), (0.14, 0.96, 0.14), 'logs', bev=0.025, axis='y', drop=('ny',), tint=(0.62, 0.5, 0.42))
B.box((-0.175, 1.06, -0.175), (0.12, 0.02, 0.12), 'wood_honey', tint=(1.2, 1.05, 0.85))
B.blk((-0.18, 0.13, -0.05), (0.15, 0.08, 0.15), 'wood_dark', bev=0.012, drop=('ny',))
B.blk((-0.2, 0.675, 0.04), (0.08, 0.08, 0.36), 'iron', bev=0.01, tint=(1.3, 1.3, 1.4))  # axle
gear((-0.22, 0.675), 0.3, 0.02, 0.14, 'stone', teeth=0, tint=(1.0, 0.96, 0.9), hub='iron')
for k in range(3):  # a red stripe on the wheel face
    B.box((-0.2 + k * 0.05, 0.665, 0.145), (0.045, 0.03, 0.01), 'enamel', tint=(1.15, 0.45, 0.38))
# trough
B.blk((-0.25, 0.22, 0.2), (0.5, 0.25, 0.3), 'wood', bev=0.015, drop=('ny',), tint=(0.85, 0.7, 0.58))
B.box((-0.25, 0.33, 0.2), (0.4, 0.02, 0.2), 'water')

# ------------------------------------------------------------------ the lever, the axe on the wheel, a spare gear and a file
B.blk((0.42, 0.17, 0.12), (0.15, 0.15, 0.15), 'iron', bev=0.015, drop=('ny',), tint=(1.2, 1.2, 1.3))
B.beam((0.42, 0.25, 0.12), (0.45, 0.76, 0.12), 0.04, 0.04, 'chrome')
B.lathe((0.45, 0.74, 0.12), [(0.03, 0), (0.08, 0.04), (0.08, 0.1), (0.03, 0.14)], 'enamel', sides=8, phase=22.5,
        close_top=True, tint=(1.15, 0.42, 0.36))
B.beam((-0.48, 0.1, 0.22), (-0.43, 0.5, 0.17), 0.04, 0.04, 'wood', bev=0.01, tint=(0.9, 0.7, 0.5))
B.blk((-0.47, 0.52, 0.17), (0.14, 0.1, 0.04), 'iron', bev=0.01, tint=(1.4, 1.4, 1.5))
B.box((-0.53, 0.52, 0.17), (0.02, 0.09, 0.045), 'chrome')
for k, (x, y) in enumerate(((-0.6, 0.62), (-0.65, 0.68), (-0.57, 0.72))):  # three sparks, frozen mid-flight
    G.box((x, y, 0.17), (0.03, 0.03, 0.03), 'rs_ember' if k != 1 else 'rs_bulb', rot=(0, 0, 45))
gear((0.19, 0.23), 0.085, 0.18, 0.22, 'copper', teeth=5, tint=(1.05, 0.95, 0.9), hub='copper')
B.blk((0.25, 0.13, 0.33), (0.18, 0.04, 0.06), 'iron', bev=0.008, drop=('ny',), tint=(1.3, 1.3, 1.4))
B.box((0.33, 0.13, 0.33), (0.05, 0.045, 0.065), 'wood_dark')
tufts(B, [(-0.47, -0.46), (0.47, 0.46), (-0.46, 0.44), (0.47, -0.46)], s=0.8)

finish(M, ID, 15)
