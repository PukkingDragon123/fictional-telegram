"""Interview Tent (2x2, staffModels.st_tent): a plank deck, a red-and-cream striped canvas tent (walls
to 0.7, a peaked roof with the ridge along x up to 1.4), the doorway in front with its flaps tied
back, two tall poles at the ends, a scalloped red valance, the NOW HIRING board over the door, a
desk inside with a stack of resumes and a brass bell, a little bench for the line, a lantern.
(Variant 0: red stripes.)
    <bvenv python> tools/blender/models/st_tent.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'st_tent'
M, B, G, rnd = model(ID, seed=71)
X0, X1, ZW, YW, YR = -0.8, 0.8, 0.72, 0.7, 1.42

# ------------------------------------------------------------------ plank deck
for k in range(8):
    z = -0.8 + k * 0.2 + 0.1
    B.blk((0, 0.05, z), (1.8, 0.1, 0.19), 'wood', bev=0.015, axis='x', drop=('ny',), tint=(0.95, 0.78, 0.6) if k % 3 else (0.78, 0.6, 0.48))

# ------------------------------------------------------------------ canvas: striped walls (stripes run up, 0.2 wide) and roof slopes
S = 'rs_stripe_red'
for z, s_ in ((-ZW, -1), (ZW, 1)):
    if s_ < 0:
        B.box((0, 0.4, z), (1.6, 0.6, 0.04), S, drop=('ny',), uv_off=(0.0, 0.0))
    else:  # the doorway in the middle (0.8 wide)
        for xc in (-0.6, 0.6):
            B.box((xc, 0.4, z), (0.4, 0.6, 0.04), S, drop=('ny',), uv_off=(xc + 0.6, 0.0))
    B.quad([(X0, YW, s_ * (ZW + 0.06)), (X1, YW, s_ * (ZW + 0.06)), (X1, YR, 0), (X0, YR, 0)][::(1 if s_ > 0 else -1)], S)
# end walls: pentagons of canvas, striped across
for x, s in ((X0, -1), (X1, 1)):
    pts = [(x, 0.1, -ZW), (x, 0.1, ZW), (x, YW, ZW), (x, YR, 0), (x, YW, -ZW)]
    B.poly(pts[::-1] if s > 0 else pts, 'rs_canvas', tint=(1.0, 0.97, 0.92), thick=0.03, normal=(s, 0, 0))
# roof thickness lip + ridge cap
B.beam((X0 - 0.04, YR + 0.01, 0), (X1 + 0.04, YR + 0.01, 0), 0.06, 0.06, 'rs_redc', bev=0.012, tint=(0.85, 0.85, 0.85))
# doorway: dark inside, flaps tied back, valance scallops
for x in (-0.46, 0.46):
    B.blk((x, 0.4, ZW + 0.05), (0.12, 0.6, 0.06), 'rs_canvas', bev=0.025, drop=('ny',), tint=(1.0, 0.95, 0.88))
    B.box((x, 0.45, ZW + 0.085), (0.13, 0.03, 0.02), 'rs_rope', drop=('nz',))
for k in range(8):
    x = -0.7 + k * 0.2
    B.blk((x, YW + 0.02, ZW + 0.08), (0.2, 0.08, 0.03), 'rs_redc' if k % 2 == 0 else 'rs_canvas', bev=0.015, drop=('nz',),
          tint=(1.0, 1.0, 1.0))
# poles at the ends, sticking up past the ridge
for x in (-0.86, 0.86):
    B.blk((x, 0.75, 0.05), (0.07, 1.5, 0.07), 'wood_dark', bev=0.012, axis='y', drop=('ny',))
    B.blk((x, 1.52, 0.05), (0.08, 0.06, 0.08), 'brass', bev=0.015)
B.box((0, 0.1, 0), (1.56, 0.01, 1.4), 'rs_dark', drop=('ny',), tint=(1.6, 1.4, 1.2))  # inside floor shadow

# ------------------------------------------------------------------ NOW HIRING board over the door, on two struts
B.blk((0, 1.07, 0.88), (2.0, 0.42, 0.05), 'wood_dark', bev=0.015, drop=('nz',))
sign(B, 'resort_hiring', (0, 1.07, 0.912), size=(1.9, 0.36))
for x in (-0.6, 0.6):
    B.beam((x, 0.86, 0.86), (x, YW + 0.05, ZW + 0.02), 0.04, 0.04, 'wood_dark', bev=0.008)

# ------------------------------------------------------------------ inside: the desk, resumes, the bell
B.blk((-0.35, 0.37, -0.35), (0.6, 0.06, 0.3), 'wood_honey', bev=0.015, tint=(1.15, 1.0, 0.85))
for x in (-0.6, -0.1):
    B.box((x, 0.22, -0.35), (0.06, 0.25, 0.26), 'wood', drop=('ny',), tint=(0.85, 0.66, 0.52))
B.box((-0.47, 0.42, -0.38), (0.18, 0.04, 0.12), 'paper', tint=(1.05, 1.02, 0.95))
B.lathe((-0.17, 0.4, -0.38), [(0.04, 0), (0.035, 0.03), (0.0, 0.06)], 'brass', sides=8, phase=22.5)

# ------------------------------------------------------------------ bench for the line, a lantern on a post
B.blk((0.92, 0.12, 0.9), (0.1, 0.06, 0.2), 'wood_dark', bev=0.01, drop=('ny',))
B.box((0.92, 0.05, 0.9), (0.06, 0.1, 0.06), 'wood_dark', drop=('ny',))
B.blk((-0.9, 0.4, 0.8), (0.05, 0.8, 0.05), 'wood_dark', bev=0.01, axis='y', drop=('ny',))
B.lantern((-0.9, 0.86, 0.8), s=0.12, glow_geo=G)
tufts(B, [(-0.97, -0.97), (0.97, -0.95), (0.97, 0.6), (-0.98, 0.4)], s=0.85)

finish(M, ID, 40)
