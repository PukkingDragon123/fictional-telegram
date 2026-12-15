"""Auto-Feeder (1x1, structureModels.feederModel): a post with a wooden hopper (copper trim, a lid),
a copper chute out to the right, a perch bar on the left, and the 'arm' the game swings: a brass bar
with a copper scoop at its end. The hopper's front and back faces stay flat where the CHOW / MOOSE
labels (structureDecals) sit.
    <bvenv python> tools/blender/models/feeder.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'feeder'
M, B, G, rnd = model(ID, seed=121)
ARM = M.obj('arm', pivot=(0, 1.62, 0))

B.blk((-0.05, 0.5, -0.05), (0.2, 1.0, 0.2), 'logs', bev=0.03, axis='y', drop=('ny',), tint=(0.62, 0.5, 0.42), wonk=0.006)
B.blk((-0.05, 0.03, -0.05), (0.3, 0.06, 0.3), 'stone', bev=0.02, drop=('ny',))
for a in (0, 90, 180, 270):  # braces under the hopper
    dx, dz = math.cos(math.radians(a)), math.sin(math.radians(a))
    B.beam((-0.05 + dx * 0.08, 0.78, -0.05 + dz * 0.08), (-0.05 + dx * 0.24, 0.99, -0.05 + dz * 0.24), 0.04, 0.04, 'wood_dark', bev=0.008)
# hopper: front face at z 0.25, back at -0.35 (the decals), copper corner trim, darker top course, a lid
B.box((-0.05, 1.2, -0.05), (0.6, 0.4, 0.6), 'wood_honey', drop=('ny',), tint=(1.05, 0.82, 0.55))
B.box((-0.05, 1.025, -0.05), (0.6, 0.05, 0.6), 'wood_honey', tint=(0.95, 0.7, 0.48))
B.blk((-0.05, 1.45, -0.05), (0.64, 0.1, 0.64), 'wood', bev=0.02, tint=(0.85, 0.62, 0.45))
for x in (-0.35, 0.25):
    for z in (-0.35, 0.25):
        B.box((x, 1.2, z), (0.035, 0.42, 0.035), 'copper', tint=(1.1, 1.0, 0.95))
B.blk((-0.05, 1.55, -0.05), (0.42, 0.1, 0.42), 'wood_honey', bev=0.025, tint=(1.05, 0.8, 0.52))
B.blk((-0.05, 1.61, -0.05), (0.08, 0.04, 0.08), 'copper', bev=0.012)
# chute out to the right, perch bar on the left
B.beam((0.25, 1.15, -0.05), (0.55, 1.1, -0.05), 0.1, 0.1, 'copper', bev=0.012, tint=(1.05, 0.95, 0.9))
B.box((0.56, 1.1, -0.05), (0.04, 0.12, 0.12), 'copper', tint=(0.85, 0.8, 0.78))
B.beam((-0.4, 1.25, -0.45), (-0.4, 1.25, 0.35), 0.06, 0.06, 'copper', bev=0.012)
# the swinging arm: a brass bar with a copper scoop at the end (its own node)
ARM.beam((0, 1.67, -0.35), (0, 1.67, 0.3), 0.07, 0.06, 'brass', bev=0.012, tint=(1.1, 1.0, 0.8))
ARM.blk((0, 1.67, 0.36), (0.3, 0.1, 0.18), 'copper', bev=0.025, tint=(1.05, 0.95, 0.9))
ARM.box((0, 1.705, 0.36), (0.22, 0.03, 0.12), 'soil', tint=(1.2, 0.95, 0.6))
ARM.box((0, 1.67, -0.36), (0.08, 0.08, 0.04), 'brass', tint=(0.9, 0.8, 0.6))
tufts(B, [(-0.4, 0.35), (0.35, 0.4), (0.4, -0.4)], s=0.8)

finish(M, ID, 15)
