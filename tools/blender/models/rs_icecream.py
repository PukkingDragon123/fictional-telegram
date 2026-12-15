"""Resort ice cream cart (rs_icecream, 1 x 1), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel cart (src/entities/extra/resortModels.js rs_icecream): a pink cart box
(x -0.4..0.35, y 0.3..0.8, z -0.25..0.25) on two octagonal bicycle wheels (x -0.48 / 0.42), three
tubs of ice cream under the lid (pink, mint, chocolate), the big cone sign and ICE on the front, a
chrome push bar with a bell, two canopy poles.
Node 'top' (pivot -0.05, 1.5, -0.25) rides the voxel canopy part (it sways): a striped arched canopy
with a scalloped front. Node 'closed': the CLOSED sign on the front.
Seed colour variants ([v34 resort], src/world/painted.js '~v<k>' nodes): 'top~v0..2' red / blue / green
stripes (AWN[v]), 'cart~v0..2' pink / sky / butter boards (BODY[v]).
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_icecream'
M, B, G, rnd = model(ID, seed=36)
AWN = (('rs_stripe_red', 'fabric_red'), ('rs_stripe_blue', 'rs_blue'), ('rs_stripe_green', 'rs_green'))
BODY = ('rs_pinkb', 'rs_skyb', 'rs_butterb')
CLOSED = M.obj('closed', pivot=(0, 0.68, 0.32), cast=False)


def octo(r):
    return [(math.sin(math.radians(22.5 + 45 * k)) * r, math.cos(math.radians(22.5 + 45 * k)) * r) for k in range(8)]


# ------------------------------------------------------------------ wheels: octagonal tyres, square hubs, spokes
for x, s in ((-0.475, -1), (0.425, 1)):
    B.prism((x - 0.025, 0.21, -0.02), (x + 0.025, 0.21, -0.02), octo(0.2), 'iron', tint=(1.1, 1.1, 1.15))
    B.prism((x - 0.03, 0.21, -0.02), (x + 0.03, 0.21, -0.02), octo(0.14), 'chrome', tint=(0.95, 0.95, 1))
    B.box((x + s * 0.03, 0.21, -0.02), (0.03, 0.08, 0.08), 'iron', drop=())
    for a in (0, 60, 120):
        B.box((x + s * 0.035, 0.21, -0.02), (0.012, 0.25, 0.02), 'iron', rot=(a, 0, 0), tint=(1.6, 1.6, 1.7))
    B.box((x - s * 0.06, 0.21, -0.02), (0.08, 0.04, 0.04), 'iron', tint=(1.4, 1.4, 1.5))  # axle
# ------------------------------------------------------------------ the cart box: painted boards (per variant), darker bands, white lid
for v in range(3):
    C = M.obj('cart~v%d' % v)
    C.blk((-0.025, 0.55, 0.0), (0.74, 0.48, 0.48), BODY[v], bev=0.03, axis='x', tint=(1, 1, 1))
    for y in (0.33, 0.73):
        C.blk((-0.025, y, 0.0), (0.77, 0.05, 0.51), BODY[v], bev=0.015, axis='x', tint=(0.86, 0.8, 0.84))
B.blk((-0.025, 0.8, 0.0), (0.8, 0.05, 0.54), 'enamel', bev=0.018, axis='x', tint=(1.02, 1.02, 1.02))
# three tubs set in the lid, a scoop heaped in each
for k, col in enumerate(((1.0, 0.68, 0.8), (0.68, 0.94, 0.8), (0.56, 0.38, 0.27))):
    x = -0.22 + k * 0.2
    B.box((x, 0.835, 0.0), (0.16, 0.03, 0.2), 'chrome', drop=('ny',))
    B.steps((x, 0.875, 0.0), (0.13, 0.07, 0.15), 2, 'fabric_white', inset=0.025, tint=col)
# cone sign + ICE on the front
sign(B, 'resort_cone', (-0.2, 0.55, 0.246), tpu=110)
sign(B, 'resort_ice', (0.14, 0.56, 0.246), size=(0.3, 0.165))
# push bar + grip + bell on the right
for z in (-0.18, 0.16):
    B.beam((0.34, 0.67, z), (0.47, 0.69, z), 0.03, 0.03, 'chrome', bev=0.0)
B.beam((0.47, 0.69, -0.2), (0.47, 0.69, 0.18), 0.045, 0.045, 'soot', bev=0.01)
B.blk((0.47, 0.73, -0.03), (0.05, 0.04, 0.05), 'brass', bev=0.012, drop=('ny',))
# canopy poles
for x in (-0.375, 0.325):
    B.box((x, 1.18, -0.225), (0.04, 0.76, 0.04), 'chrome', drop=('ny',))
B.box((0.4, 0.06, 0.28), (0.1, 0.12, 0.1), 'iron', drop=('ny',), tint=(1.4, 1.4, 1.5))  # a little step stand
tufts(B, [(-0.42, 0.38), (0.45, -0.4), (-0.4, -0.38), (0.12, 0.42)], s=0.8)

# ------------------------------------------------------------------ the canopy: an arched striped roof, scalloped edge
for v in range(3):
  TOP = M.obj('top~v%d' % v, pivot=(-0.05, 1.5, -0.25))
  for (z0, z1, y0, y1) in ((-0.47, -0.17, 1.56, 1.7), (-0.17, 0.15, 1.7, 1.56)):
    TOP.blk((-0.025, (y0 + y1) / 2, (z0 + z1) / 2), (1.08, 0.05, math.hypot(z1 - z0, y1 - y0) + 0.02), AWN[v][0], bev=0.015,
            axis='x', rot=(math.degrees(math.atan2(y1 - y0, z1 - z0)) * -1, 0, 0), tint=(1, 1, 1), uv_off=(-0.55, 0))
  TOP.blk((-0.025, 1.725, -0.17), (1.1, 0.04, 0.06), 'fabric_white', bev=0.012, axis='x', tint=(0.95, 0.95, 0.95))
  for i in range(11):
    x = -0.525 + i * 0.1
    L = 0.09 if i % 2 == 0 else 0.055
    TOP.box((x, 1.55 - L / 2 + 0.01, 0.16), (0.1, L, 0.02), AWN[v][1] if i % 2 == 0 else 'fabric_white', tint=TOP.tint(0.04))

# ------------------------------------------------------------------ CLOSED sign on the front
CLOSED.box((0.0, 0.69, 0.3), (0.1, 0.008, 0.008), 'rs_rope')
sign(CLOSED, 'resort_closed', (0.0, 0.58, 0.31), size=(0.6, 0.18))

finish(M, ID, 25)  # a staffed stall (facility); three colour variants
