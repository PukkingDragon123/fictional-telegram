"""Resort ticket booth (rs_ticket, 1 x 1), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel booth (src/entities/extra/resortModels.js rs_ticket): a striped kiosk
(x -0.4..0.3, z -0.4..0.2) with a big serving window at the front, a counter shelf with the ticket
roll, a bell and the cash box, a price plate, a turnstile and a red velvet rope.
Nodes ride the facility's named parts (resort.js / Breakage.js drive them):
  roof (pivot -0.1, 1.2, -0.15)   stepped striped roof, scalloped valance, gold finial
  sign (pivot -0.1, 1.85, 0.05)   the TIX board on the roof
  turnstile (pivot 0.35, 0.5, 0.2) three chrome arms (spins as bears pass)
  clerk (pivot -0.05, 0.6, 0)     the beaver clerk (shown while nobody is hired)
  closed                           the CLOSED sign in the window (shown when the booth is shut)
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_ticket'
M, B, G, rnd = model(ID, seed=31)
ROOF = M.obj('roof', pivot=(-0.1, 1.2, -0.15))
SIGN = M.obj('sign', pivot=(-0.1, 1.85, 0.05))
TURN = M.obj('turnstile', pivot=(0.35, 0.5, 0.2))
CLERK = M.obj('clerk', pivot=(-0.05, 0.6, 0.0))
CLOSED = M.obj('closed', pivot=(-0.1, 0.92, 0.3), cast=False)

X0, X1, Z0, Z1, TOP = -0.4, 0.3, -0.4, 0.2, 1.2
XC = (X0 + X1) / 2
# ------------------------------------------------------------------ stone step, striped skirt, cream walls
B.blk((-0.05, 0.05, -0.1), (0.92, 0.1, 0.82), 'stone_warm', bev=0.03, drop=('ny',), tint=B.tint(0.05))
B.blk((XC, 0.27, -0.1), (0.68, 0.34, 0.58), 'rs_stripe_red', bev=0.02, axis='x', drop=('ny',), tint=(1, 1, 1))
B.blk((XC, 0.47, -0.1), (0.72, 0.07, 0.62), 'wood', bev=0.02, axis='x', tint=(0.85, 0.72, 0.6))
B.blk((XC, 0.78, -0.4 + 0.04), (0.66, 0.56, 0.08), 'rs_creamb', bev=0.015, drop=('ny', 'pz'), tint=B.tint(0.03))  # back
for x in (X0 + 0.04, X1 - 0.04):  # sides
    B.blk((x, 0.78, -0.1), (0.08, 0.56, 0.5), 'rs_creamb', bev=0.015, axis='z', drop=('ny', 'px' if x < 0 else 'nx'), tint=B.tint(0.03))
B.blk((XC, 1.05, Z1 - 0.04), (0.66, 0.1, 0.08), 'rs_creamb', bev=0.015, drop=('ny',), tint=B.tint(0.03))  # header over the window
B.blk((XC, TOP - 0.05, -0.1), (0.74, 0.1, 0.64), 'wood', bev=0.025, axis='x', tint=(0.82, 0.68, 0.56))  # top band
for x in (X0, X1):  # fat corner posts
    for z in (Z0, Z1):
        post(B, x, z, 0.1, TOP - 0.08, 0.1, 'wood_dark', lean=(rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01)),
             drop=('ny', 'px' if x < 0 else 'nx', 'pz' if z < 0 else 'nz'))
# the booth inside: a dark back wall, a plank floor (seen through the window)
B.box((XC, 0.78, -0.3), (0.6, 0.5, 0.02), 'rs_dark', drop=('nz', 'ny'))
# ------------------------------------------------------------------ window: frame, counter shelf, goods
for x in (-0.33, 0.175):
    B.blk((x, 0.78, 0.17), (0.06, 0.48, 0.06), 'wood_dark', bev=0.015, axis='y', drop=('ny',))
B.blk((-0.075, 0.52, 0.22), (0.62, 0.05, 0.16), 'wood_honey', bev=0.015, tint=(1, 0.92, 0.82))
B.box((-0.075, 0.48, 0.17), (0.56, 0.04, 0.04), 'wood_dark', drop=('ny',))
B.blk((-0.3, 0.58, 0.21), (0.08, 0.08, 0.06), 'rs_redb', bev=0.015, drop=('ny',))  # ticket roll
B.box((-0.3, 0.55, 0.27), (0.05, 0.005, 0.07), 'paper', rot=(-25, 0, 0))
B.blk((-0.12, 0.585, 0.2), (0.13, 0.08, 0.1), 'green', bev=0.015, drop=('ny',), tint=(0.62, 0.8, 0.62))  # cash box
B.box((-0.12, 0.63, 0.24), (0.04, 0.02, 0.02), 'brass')
B.blk((0.08, 0.57, 0.2), (0.07, 0.05, 0.07), 'brass', bev=0.012, drop=('ny',))  # the bell
B.box((0.08, 0.605, 0.2), (0.025, 0.02, 0.025), 'brass', tint=(1.1, 1.05, 0.9))
sign(B, 'resort_price', (-0.08, 0.84, 0.13), tpu=150)
# ------------------------------------------------------------------ turnstile post + velvet rope (front)
B.blk((0.35, 0.25, 0.2), (0.08, 0.5, 0.08), 'iron', bev=0.015, axis='y', drop=('ny',), tint=(1.4, 1.4, 1.5))
B.box((0.35, 0.525, 0.2), (0.1, 0.05, 0.1), 'chrome', drop=('ny',))
for z in (0.275, 0.475):
    B.box((-0.425, 0.24, z), (0.045, 0.48, 0.045), 'brass', drop=('ny',))
    B.box((-0.425, 0.5, z), (0.07, 0.05, 0.07), 'brass', tint=(1.1, 1.05, 0.9))
    B.box((-0.425, 0.02, z), (0.1, 0.04, 0.1), 'brass', drop=('ny',), tint=(0.8, 0.75, 0.7))
rope(B, (-0.425, 0.44, 0.275), (-0.425, 0.44, 0.475), w=0.035, mat='rs_velvet', sag=0.06)
tufts(B, [(-0.47, -0.45), (0.42, -0.3), (0.43, 0.38), (-0.2, 0.42)])

# ------------------------------------------------------------------ roof: four stepped striped tiers, valance, finial
for k in range(4):
    x0, x1, z0, z1 = -0.5 + 0.1 * k, 0.4 - 0.1 * k, -0.5 + 0.1 * k, 0.3 - 0.1 * k
    y = 1.2 + 0.1 * k + (0.012 if k else 0)
    ROOF.blk(((x0 + x1) / 2, y + 0.055, (z0 + z1) / 2), (x1 - x0 + 0.04, 0.11, z1 - z0 + 0.04), 'rs_stripe_red', bev=0.025,
             axis='x', drop=('ny',) if k else (), tint=ROOF.tint(0.03), uv_off=(x0 - 0.02, 0.3 * k))
for i in range(9):  # scalloped valance along the front, alternate tabs longer
    x = -0.46 + i * 0.1
    L = 0.1 if i % 2 == 0 else 0.065
    ROOF.box((x, 1.2 - L / 2 + 0.01, 0.335), (0.1, L, 0.025), 'fabric_red' if i % 2 == 0 else 'fabric_white', tint=ROOF.tint(0.04))
ROOF.blk((-0.05, 1.65, -0.05), (0.1, 0.1, 0.1), 'rs_gold', bev=0.02, tint=(1.05, 1.0, 0.9))
ROOF.box((-0.05, 1.72, -0.05), (0.05, 0.05, 0.05), 'rs_gold', tint=(1.2, 1.15, 1.0))

# ------------------------------------------------------------------ TIX board on two legs
for x in (-0.28, 0.17):
    SIGN.box((x, 1.6, 0.025), (0.05, 0.22, 0.05), 'wood_dark', drop=('ny',))
SIGN.blk((-0.05, 1.93, 0.02), (0.72, 0.42, 0.05), 'wood_dark', bev=0.015, tint=(0.9, 0.85, 0.8))
sign(SIGN, 'resort_tix', (-0.05, 1.93, 0.056), tpu=170)
sign(SIGN, 'resort_tix', (-0.05, 1.93, -0.016), normal=(0, 0, -1), tpu=170)
for x in (-0.4, 0.3):
    SIGN.box((x, 2.16, 0.03), (0.05, 0.05, 0.05), 'rs_gold')

# ------------------------------------------------------------------ turnstile arms (chrome, red tips)
for k in range(3):
    a = 2 * math.pi * k / 3 + 0.3
    dx, dz = math.cos(a), math.sin(a)
    TURN.beam((0.35 + dx * 0.04, 0.475, 0.2 + dz * 0.04), (0.35 + dx * 0.26, 0.475, 0.2 + dz * 0.26), 0.035, 0.035, 'chrome', bev=0.0)
    TURN.box((0.35 + dx * 0.29, 0.475, 0.2 + dz * 0.29), (0.05, 0.05, 0.05), 'fabric_red', rot=(0, -math.degrees(a), 0))
TURN.box((0.35, 0.48, 0.2), (0.07, 0.06, 0.07), 'brass')

# ------------------------------------------------------------------ the beaver clerk behind the counter
beaver_bust(CLERK, -0.05, 0.55, 0.06, visor='green', s=0.95)

# ------------------------------------------------------------------ CLOSED sign (hangs in the window)
CLOSED.box((-0.1, 0.92, 0.29), (0.01, 0.06, 0.01), 'rs_rope')
sign(CLOSED, 'resort_closed', (-0.1, 0.8, 0.3), size=(0.6, 0.18))

finish(M, ID, 40)
