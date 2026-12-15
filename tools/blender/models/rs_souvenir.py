"""Resort souvenir stand (rs_souvenir, 1 x 1), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel stall (src/entities/extra/resortModels.js rs_souvenir): a stone base, a
plank counter (x -0.4..0.4, top y 0.5, front z 0.2) with the "I <3 FISH" shirt on its front, four
posts, a back board with two shelves of foam fish hats and mugs, a postcard tray and a red rack on
the counter, pennant bunting across the front.
Node 'roof' (pivot 0, 1.3, -0.2) rides the voxel awning part: a blue / white striped awning sloping
to the front with a scalloped valance and the GIFTS board on top. Node 'closed': the CLOSED sign.
Seed colour variants ([v34 resort], src/world/painted.js '~v<k>' nodes): 'roof~v0..2' blue / green / red
stripes (AWN[(v + 1) % 3]).
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_souvenir'
M, B, G, rnd = model(ID, seed=37)
AWN = (('rs_stripe_blue', 'rs_blue'), ('rs_stripe_green', 'rs_green'), ('rs_stripe_red', 'fabric_red'))
CLOSED = M.obj('closed', pivot=(0, 0.78, 0.3), cast=False)

# ------------------------------------------------------------------ base, counter, posts, back board, shelves
B.blk((0.0, 0.05, -0.05), (1.0, 0.1, 0.9), 'stone_warm', bev=0.03, drop=('ny',), tint=B.tint(0.05))
B.blk((0.0, 0.3, 0.1), (0.8, 0.4, 0.2), 'wood', bev=0.02, axis='x', drop=('ny',), tint=(0.95, 0.85, 0.75))
B.blk((0.0, 0.52, 0.11), (0.88, 0.05, 0.26), 'wood_honey', bev=0.018, axis='x', tint=(1, 0.92, 0.8))
for x in (-0.45, 0.45):
    for z in (-0.35, 0.15):
        post(B, x, z, 0.1, 1.4, 0.09, 'wood_dark', lean=(rnd.uniform(-0.01, 0.01), rnd.uniform(-0.008, 0.008)))
B.blk((0.0, 0.7, -0.45), (0.82, 1.2, 0.08), 'wood_dark', bev=0.015, axis='y', drop=('ny',), tint=(0.85, 0.75, 0.68))
for y in (0.45, 0.85):
    B.blk((0.0, y, -0.33), (0.82, 0.04, 0.2), 'wood_honey', bev=0.012, axis='x', tint=(0.95, 0.85, 0.72))
sign(B, 'resort_mugs', (0.0, 0.47 + 0.095, -0.36), tpu=120)
sign(B, 'resort_hats', (0.0, 0.87 + 0.1, -0.36), tpu=110)
# counter goods: postcards, a little red rack with a shirt
B.box((-0.25, 0.55, 0.08), (0.26, 0.02, 0.16), 'wood_dark', drop=('ny',))
sign(B, 'resort_postcards', (-0.25, 0.563, 0.08), normal=(0, 1, 0), tpu=140)
B.blk((0.13, 0.62, 0.03), (0.16, 0.14, 0.08), 'rs_redb', bev=0.015, drop=('ny',), tint=(1, 1, 1))
B.box((0.13, 0.7, 0.03), (0.08, 0.04, 0.04), 'rs_redb', tint=(0.9, 0.9, 0.9))
# the shirt on the counter front
sign(B, 'resort_shirt', (-0.06, 0.29, 0.206), tpu=100)
# pennant bunting across the front posts
sign(B, 'resort_pennants', (0.0, 1.21, 0.2), size=(0.98, 0.25), double=True)
tufts(B, [(-0.47, 0.37), (0.46, 0.38), (0.48, -0.47), (-0.47, -0.45)], s=0.8)

# ------------------------------------------------------------------ the awning (per variant): stripes sloping to the front
for v in range(3):
    ROOF = M.obj('roof~v%d' % v, pivot=(0.0, 1.3, -0.2))
    ROOF.blk((0.0, 1.47, -0.1), (1.24, 0.06, 1.06), AWN[v][0], bev=0.02, axis='x', rot=(12, 0, rnd.uniform(-1, 1)),
             tint=(1, 1, 1), uv_off=(-0.62, 0))
    ROOF.blk((0.0, 1.535, -0.62), (1.26, 0.06, 0.08), 'wood_dark', bev=0.015, axis='x', tint=(0.85, 0.78, 0.72))
    for i in range(12):
        x = -0.56 + i * 0.102
        L = 0.1 if i % 2 == 0 else 0.06
        ROOF.box((x, 1.36 - L / 2, 0.42), (0.102, L, 0.02), AWN[v][1] if i % 2 == 0 else 'fabric_white', tint=ROOF.tint(0.04))
    # GIFTS board on two legs up on the awning
    for x in (-0.4, 0.4):
        ROOF.box((x, 1.62, -0.22), (0.05, 0.2, 0.05), 'wood_dark', drop=('ny',))
    ROOF.blk((0.0, 1.9, -0.22), (1.06, 0.4, 0.05), 'wood_dark', bev=0.015, axis='x', tint=(0.9, 0.85, 0.8))
    sign(ROOF, 'resort_gifts', (0.0, 1.9, -0.186), size=(1.0, 0.36))
    sign(ROOF, 'resort_gifts', (0.0, 1.9, -0.254), normal=(0, 0, -1), size=(1.0, 0.36))

# ------------------------------------------------------------------ CLOSED sign over the counter
CLOSED.box((0.0, 0.79, 0.29), (0.1, 0.008, 0.008), 'rs_rope')
sign(CLOSED, 'resort_closed', (0.0, 0.68, 0.3), size=(0.56, 0.17))

finish(M, ID, 20)
