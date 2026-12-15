"""Wood Garage (2x2, woodGarageModel): an open-fronted timber-frame shed. A lean-to shingle roof over
the back half sloping down to the front, a board back wall and covered side walls, a four-pane window
in the left wall, low rail fences along the open front, stout corner posts, a header beam, two
sleepers for the log rack, the big WOOD sign standing on legs on the roof at the back, a lantern on
a bracket off the front-right post, a two-man saw on the right wall, an axe stuck in a chopping
stump, chips and a stray split log on the apron, the brass tooth emblem on the front-left post.
(Variant 0: brown roof.) The log pile is the voxel 'logPile' group the game fills with the stock:
the hook hides it (report: the lead keeps it drawn), the rack is left clear for it.
    <bvenv python> tools/blender/models/woodgarage.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'woodgarage'
M, B, G, rnd = model(ID, seed=61)
GL = M.obj('glass', cast=False)
X0, X1, Z0, ZR, Z1 = -0.9, 0.9, -0.9, -0.3, 0.6
BOARD = (1.0, 0.86, 0.72)

# ------------------------------------------------------------------ floor: plank deck, packed dirt round it
for k in range(9):
    x = X0 + 0.1 + k * 0.2
    B.blk((x, 0.05, -0.15), (0.19, 0.1, 1.48), 'wood', bev=0.015, axis='z', drop=('ny',), tint=(0.8, 0.62, 0.5) if k % 2 else (0.9, 0.72, 0.56))
B.blk((0, 0.02, 0.8), (1.96, 0.04, 0.36), 'soil', bev=0.02, drop=('ny',), tint=(0.95, 0.85, 0.72))

# ------------------------------------------------------------------ back wall, covered side walls, corner posts
B.blk((0, 1.0, -0.85), (1.8, 1.8, 0.1), 'rs_boards', bev=0.02, drop=('ny',), tint=BOARD, uv_rot90=True)
for x, s in ((X0 + 0.05, -1), (X1 - 0.05, 1)):
    B.blk((x, 0.88, -0.575), (0.1, 1.56, 0.55), 'rs_boards', bev=0.02, drop=('ny',), tint=BOARD, uv_rot90=True)
for x in (X0 + 0.05, X1 - 0.05):
    for z in (-0.85, -0.3):
        B.blk((x, 0.9, z), (0.12, 1.8 if z < -0.5 else 1.55, 0.12), 'wood_dark', bev=0.02, drop=('ny',))
# window in the left wall: four panes, light frame
B.blk((X0 - 0.005, 1.1, -0.6), (0.04, 0.42, 0.42), 'trim', bev=0.01, tint=(1.1, 1.0, 0.85))
for dy in (-0.095, 0.095):
    for dz in (-0.095, 0.095):
        GL.quad([(X0 - 0.03, 1.1 + dy - 0.075, -0.6 + dz + 0.075), (X0 - 0.03, 1.1 + dy - 0.075, -0.6 + dz - 0.075), (X0 - 0.03, 1.1 + dy + 0.075, -0.6 + dz - 0.075), (X0 - 0.03, 1.1 + dy + 0.075, -0.6 + dz + 0.075)], 'glass', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

# ------------------------------------------------------------------ the open front: rails, posts, header beam
for x in (X0 + 0.05, X1 - 0.05):
    for y in (0.35, 0.65):
        B.beam((x, y, -0.25), (x, y, Z1 - 0.05), 0.07, 0.08, 'wood', bev=0.015, tint=(0.85, 0.68, 0.54))
    B.blk((x, 0.45, Z1 - 0.05), (0.13, 0.9, 0.13), 'wood_dark', bev=0.025, drop=('ny',))
    B.blk((x, 0.04, Z1 - 0.05), (0.17, 0.08, 0.17), 'stone', bev=0.02, drop=('ny',))
    B.blk((x, 0.4, 0.05), (0.1, 0.6, 0.1), 'wood_dark', bev=0.02, drop=('ny',))
B.beam((X0 + 0.02, 1.55, -0.3), (X1 - 0.02, 1.55, -0.3), 0.12, 0.12, 'wood_dark', bev=0.02)

# ------------------------------------------------------------------ lean-to roof: shingle courses stepping down to the front
N = 5
for k in range(N):
    z0 = -1.0 + k * 0.18
    y = 2.0 - k * 0.095
    B.blk((0, y, z0 + 0.1), (2.08, 0.1, 0.24), 'rs_shingle_cedar', bev=0.03, axis='x', rot=(-14, 0, 0), sag=0.01,
          tint=(0.82, 0.68, 0.6), uv_off=(0, k * 0.37))
B.blk((0, 1.6, -0.08), (2.1, 0.06, 0.08), 'wood_dark', bev=0.015, axis='x')  # dark lip
for x in (-1.03, 1.03):
    B.beam((x, 2.08, -1.02), (x, 1.62, -0.1), 0.05, 0.1, 'wood_dark', bev=0.012)

# ------------------------------------------------------------------ the rack sleepers (logs lie front to back on them)
for z in (-0.6, 0.2):
    B.beam((X0 + 0.12, 0.16, z), (X1 - 0.12, 0.16, z), 0.13, 0.12, 'logs', bev=0.025, ends='logend_sq_a', tint=(0.6, 0.48, 0.4))

# ------------------------------------------------------------------ the big WOOD sign on legs at the back of the roof
for x in (-0.7, 0.7):
    B.beam((x, 1.88, -0.78), (x, 2.12, -0.78), 0.06, 0.06, 'wood_dark', bev=0.01)
B.blk((0, 2.42, -0.735), (1.92, 0.66, 0.06), 'wood', bev=0.02, tint=(0.85, 0.62, 0.45))
sign(B, 'resort_wood', (0, 2.42, -0.7), size=(1.78, 0.56))
sign(B, 'resort_wood', (0, 2.42, -0.77), normal=(0, 0, -1), size=(1.78, 0.56))

# ------------------------------------------------------------------ lantern on the front-right post, saw on the right wall
B.beam((X1 - 0.05, 0.82, 0.55), (X1 + 0.06, 0.82, 0.62), 0.03, 0.03, 'iron')
B.lantern((X1 + 0.03, 0.7, 0.62), s=0.14, glow_geo=G)
B.blk((X1 - 0.12, 1.2, -0.65), (0.015, 0.1, 0.34), 'chrome', drop=('nx',))
for z in (-0.84, -0.46):
    B.blk((X1 - 0.12, 1.22, z), (0.04, 0.14, 0.05), 'wood_dark', bev=0.01)

# ------------------------------------------------------------------ chopping stump with an axe, chips, a stray split log, the tooth emblem
B.lathe((0.65, 0, 0.83), [(0.16, 0), (0.16, 0.24)], 'logs', sides=8, phase=22.5, tint=(0.62, 0.5, 0.42))
B.lathe((0.65, 0.24, 0.83), [(0.15, 0), (0.0, 0.001)], 'wood_honey', sides=8, phase=22.5, tint=(1.2, 1.05, 0.85))
B.beam((0.62, 0.26, 0.82), (0.48, 0.5, 0.8), 0.04, 0.04, 'wood', bev=0.01, tint=(1.1, 0.95, 0.75))
B.blk((0.65, 0.29, 0.82), (0.12, 0.08, 0.03), 'iron', bev=0.01, rot=(0, 0, -30), tint=(1.4, 1.4, 1.5))
for k in range(12):
    x, z = rnd.uniform(-0.9, 0.4), rnd.uniform(0.68, 0.95)
    B.box((x, 0.045, z), (0.05, 0.02, 0.03), 'wood_honey', rot=(0, rnd.uniform(0, 90), 0), tint=(1.25, 1.1, 0.9))
B.beam((-0.9, 0.11, 0.88), (-0.55, 0.11, 0.88), 0.2, 0.2, 'logs', bev=0.03, ends='logend_sq_b', tint=(0.62, 0.5, 0.42))
B.blk((X0 + 0.05, 0.62, Z1 + 0.02), (0.1, 0.15, 0.02), 'brass', bev=0.01)
for x in (X0 + 0.03, X0 + 0.07):
    B.box((x, 0.57, Z1 + 0.035), (0.035, 0.05, 0.01), 'paint_white')
tufts(B, [(-0.97, 0.97), (0.97, 0.66), (-0.97, -0.97), (0.97, -0.97), (0.3, 0.97)], s=0.85)

finish(M, ID, 40)
