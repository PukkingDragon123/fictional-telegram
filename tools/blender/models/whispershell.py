"""Whisper Shell (1x1, facilityModels.whispershell): a giant pink-lipped conch on a little wooden
stand over a sand patch: spire whorls to the left with dark sutures and orange bands, knobs on the
shoulders, the body whorl, the siphon tapering to the right, the glossy pink aperture facing front
with its flared lip; a brass heart plate on the stand, pebbles and a starfish. (The hearts that
drift out of its mouth are unnamed animated parts: dropped here, report.)
    <bvenv python> tools/blender/models/whispershell.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'whispershell'
M, B, G, rnd = model(ID, seed=201)
CY, CZ = 0.725, 0.0
CRM = (1.15, 1.08, 1.0)

# ------------------------------------------------------------------ sand patch, pebbles, a starfish
B.lathe((0, 0, 0), [(0.5, 0.0), (0.48, 0.03), (0.0, 0.035)], 'rs_sand', sides=8, phase=22.5, squash=0.82, wonk=0.01)
for (x, z) in ((0.37, 0.27), (-0.4, -0.2), (0.32, -0.3)):
    B.blk((x, 0.05, z), (0.07, 0.04, 0.06), 'stone', bev=0.015)
for a in range(5):
    t = math.radians(90 + a * 72)
    B.box((-0.35 + math.cos(t) * 0.05, 0.045, 0.32 - math.sin(t) * 0.05), (0.1, 0.02, 0.04), 'rs_orange', rot=(0, math.degrees(t), 0))
# ------------------------------------------------------------------ the stand
for x in (-0.275, 0.275):
    for z in (-0.175, 0.175):
        B.box((x, 0.22, z), (0.05, 0.36, 0.05), 'wood', drop=('ny',), tint=(0.85, 0.6, 0.42))
for z in (-0.175, 0.175):
    B.blk((0, 0.4, z), (0.62, 0.08, 0.06), 'wood_honey', bev=0.012, axis='x', tint=(1.0, 0.82, 0.62))
for x in (-0.275, 0.275):
    B.box((x, 0.42, 0), (0.05, 0.04, 0.3), 'wood', tint=(0.85, 0.6, 0.42))
B.blk((0, 0.35, 0.215), (0.2, 0.1, 0.02), 'brass', bev=0.01)
B.box((0, 0.36, 0.228), (0.06, 0.04, 0.01), 'fabric_pink', tint=(1.2, 0.6, 0.7), drop=('nz',))

# ------------------------------------------------------------------ the shell, octagon sections along x
def rof(x):
    if x <= -0.2:
        return 0.055 + (x + 0.6) * 0.5
    if x <= 0.15:
        return 0.265 + math.cos((x / 0.2) * (math.pi / 2)) * 0.025
    return 0.25 - (x - 0.15) * 0.72


segs = [(-0.62, -0.53, 'sut'), (-0.53, -0.45, 'band'), (-0.45, -0.38, 'crm'), (-0.38, -0.33, 'sut'), (-0.33, -0.26, 'band'),
        (-0.26, -0.2, 'crm'), (-0.2, -0.06, 'crm'), (-0.06, -0.02, 'band'), (-0.02, 0.08, 'crm'), (0.08, 0.12, 'band'),
        (0.12, 0.26, 'crm'), (0.26, 0.34, 'tip'), (0.34, 0.42, 'crm'), (0.42, 0.5, 'crm')]
COL = {'crm': ('rs_sand', CRM), 'band': ('rs_orange', (1.0, 0.85, 0.7)), 'sut': ('rs_dark', (1.5, 1.05, 0.8)), 'tip': ('fabric_pink', (1.2, 0.85, 0.8))}
for (x0, x1, k) in segs:
    r = rof((x0 + x1) / 2)
    mat, tn = COL[k]
    oct_prism(B, (x0, CY, CZ), (x1, CY, CZ), r, mat, tint=tn)
for x in (-0.5, -0.35, -0.2, -0.1, 0.0, 0.1):  # knobs on the whorl shoulders
    B.blk((x, CY + rof(x) + 0.02, -0.02), (0.06, 0.06, 0.06), 'rs_sand', bev=0.015, tint=(1.2, 1.15, 1.08))
# aperture: pink throat on the front, flared lip ring round it
B.blk((0.135, 0.71, 0.27), (0.42, 0.36, 0.06), 'fabric_pink', bev=0.04, tint=(1.25, 0.95, 0.98))
B.blk((0.135, 0.71, 0.3), (0.34, 0.28, 0.02), 'fabric_pink', bev=0.03, tint=(1.15, 0.6, 0.75))
B.box((0.135, 0.7, 0.312), (0.2, 0.16, 0.01), 'fabric_pink', tint=(0.85, 0.35, 0.5), drop=('nz',))
tufts(B, [(-0.45, 0.25), (0.45, 0.32)], s=0.7)

finish(M, ID, 15)
