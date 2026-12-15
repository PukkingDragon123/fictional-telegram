"""Resort first-aid tent (rs_firstaid, 2 x 2), painted blocky style (tools/blender/STYLE.md).

Same layout as the voxel tent (src/entities/extra/resortModels.js rs_firstaid): a canvas ground sheet,
two cots along z at x -0.5 / 0.47 (sheet top y 0.45, pillow at the back, blue blanket at the foot:
the patients lie on them), a white medicine chest with a red cross and bandage rolls at the back,
a red-cross flag on a pole by the entrance (front right).
Node 'roof' (pivot 0, 0.8, -0.1) rides the voxel tent part (hidden while patients lie inside, flies
off when smashed): an A-frame canvas tent, ridge along z, red crosses on both slopes, the back wall,
tied-back front flaps, a cross badge over the door, guy ropes and pegs.
Node 'closed': the CLOSED sign over the entrance.
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_firstaid'
M, B, G, rnd = model(ID, seed=40)
ROOF = M.obj('roof', pivot=(0, 0.8, -0.1))
CLOSED = M.obj('closed', pivot=(0, 1.45, 0.9), cast=False)

# ------------------------------------------------------------------ ground sheet, cots, chest, flag
B.blk((0.0, 0.03, -0.05), (2.0, 0.06, 1.9), 'rs_sand', bev=0.02, axis='x', drop=('ny',), tint=(0.88, 0.82, 0.7))
for cx in (-0.48, 0.5):
    for (dx, dz) in ((-0.17, -0.73), (0.17, -0.73), (-0.17, 0.53), (0.17, 0.53)):
        B.box((cx + dx, 0.2, dz), (0.04, 0.34, 0.04), 'iron', drop=('ny',), tint=(1.5, 1.55, 1.6))
    B.blk((cx, 0.38, -0.1), (0.42, 0.06, 1.36), 'green', bev=0.015, axis='z', tint=(0.66, 0.72, 0.6))
    B.blk((cx, 0.43, -0.1), (0.4, 0.05, 1.32), 'fabric_white', bev=0.02, axis='z', drop=('ny',), tint=(1, 1, 1))
    B.blk((cx, 0.5, -0.63), (0.3, 0.08, 0.18), 'fabric_white', bev=0.035, drop=('ny',), tint=(1.02, 1.03, 1.05))
    B.blk((cx, 0.48, 0.42), (0.41, 0.06, 0.24), 'fabric_blue', bev=0.02, drop=('ny',), tint=(0.85, 0.85, 1))
B.blk((0.0, 0.2, -0.75), (0.22, 0.4, 0.2), 'enamel', bev=0.025, axis='y', drop=('ny',), tint=(1.02, 1.02, 1.02))
sign(B, 'resort_cross', (0.0, 0.25, -0.648), tpu=180)
for x in (-0.05, 0.06):
    B.blk((x, 0.45, -0.78), (0.08, 0.09, 0.08), 'fabric_white', bev=0.02, axis='z', drop=('ny',), tint=(1, 0.98, 0.94))
B.box((0.925, 0.98, 0.825), (0.05, 1.96, 0.05), 'chrome', drop=('ny',), tint=(0.85, 0.88, 0.9))
B.blk((0.925, 0.03, 0.825), (0.14, 0.06, 0.14), 'stone', bev=0.02, drop=('ny',))
B.box((1.12, 1.76, 0.825), (0.34, 0.26, 0.015), 'fabric_white', tint=(1, 1, 1))
sign(B, 'resort_redcross', (1.12, 1.76, 0.834), size=(0.22, 0.22))
sign(B, 'resort_redcross', (1.12, 1.76, 0.816), normal=(0, 0, -1), size=(0.22, 0.22))
tufts(B, [(-0.95, 0.95), (0.7, 0.96), (-0.98, -0.6), (0.98, -0.2), (0.3, -0.98)])

# ------------------------------------------------------------------ the tent: an A-frame of canvas, ridge along z
RY, EY, XW = 1.76, 0.56, 1.04  # ridge, eave height, half width at the eave
ang = math.degrees(math.atan2(RY - EY, XW))
L = math.hypot(RY - EY, XW) + 0.06
for s in (-1, 1):
    ROOF.blk((s * XW / 2, (RY + EY) / 2, -0.07), (L, 0.05, 1.78), 'rs_canvas', bev=0.02, axis='x',
             rot=(0, 0, -s * ang), tint=ROOF.tint(0.03, (1, 0.98, 0.94)))
    nx, ny = s * math.sin(math.radians(ang)), math.cos(math.radians(ang))
    c = Vector((s * XW / 2, (RY + EY) / 2, -0.2)) + Vector((nx, ny, 0)) * 0.03
    sign(ROOF, 'resort_redcross', tuple(c), normal=(nx, ny, 0), size=(0.62, 0.62), double=False)
    ROOF.box((s * 1.03, 0.3, -0.07), (0.03, 0.52, 1.78), 'rs_canvas', drop=('ny',), tint=(0.92, 0.9, 0.86))  # low side wall
    for z in (-0.85, 0.7):  # guy ropes + pegs
        rope(ROOF, (s * 1.04, 0.55, z), (s * 1.2, 0.02, z), w=0.015, sag=0.0)
        ROOF.box((s * 1.2, 0.04, z), (0.04, 0.08, 0.04), 'wood', drop=('ny',))
ROOF.beam((0, RY + 0.03, -0.98), (0, RY + 0.03, 0.86), 0.07, 0.07, 'wood', bev=0.015, tint=(0.85, 0.75, 0.66))  # ridge pole
ROOF.poly([(-XW, 0.06, -0.94), (0, RY, -0.94), (XW, 0.06, -0.94)], 'rs_canvas', tint=(0.86, 0.84, 0.8), thick=0.03,
          normal=(0, 0, -1))  # the closed back wall
for s in (-1, 1):  # front flaps, tied back
    ROOF.poly([(s * 0.98, 0.08, 0.83), (s * 0.98, 1.0, 0.83), (s * 0.62, 0.08, 0.83)][::s], 'rs_canvas',
              tint=(0.9, 0.88, 0.84), thick=0.03, normal=(0, 0, 1))
    ROOF.box((s * 0.85, 0.7, 0.85), (0.08, 0.04, 0.03), 'fabric_red', tint=(0.85, 0.8, 0.8))
ROOF.box((0.0, 1.5, 0.86), (0.3, 0.3, 0.02), 'fabric_white', drop=('nz',))
sign(ROOF, 'resort_cross', (0.0, 1.5, 0.872), size=(0.27, 0.27))

# ------------------------------------------------------------------ CLOSED sign over the entrance
CLOSED.box((0.0, 1.46, 0.9), (0.12, 0.01, 0.01), 'rs_rope')
sign(CLOSED, 'resort_closed', (0.0, 1.31, 0.91), size=(0.76, 0.23))

finish(M, ID, 30)
