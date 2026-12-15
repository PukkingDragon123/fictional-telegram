"""Help Wanted Poster (1x1, staffModels.st_poster): a bark post with a paper poster pinned to its
front (NOW / HIRING, a beaver doodle, coloured pins, tear-off tabs at the bottom), grass round it.
    <bvenv python> tools/blender/models/st_poster.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'st_poster'
M, B, G, rnd = model(ID, seed=81)

B.blk((0.0, 0.62, 0.05), (0.2, 1.24, 0.12), 'logs', bev=0.03, axis='y', drop=('ny',), tint=(0.62, 0.5, 0.42), wonk=0.008)
B.blk((0.0, 1.3, 0.05), (0.2, 0.12, 0.12), 'wood_dark', bev=0.03, tint=(0.9, 0.85, 0.8))
B.blk((0.0, 1.38, 0.05), (0.12, 0.06, 0.12), 'wood_dark', bev=0.02, tint=(0.8, 0.75, 0.7))
B.blk((0.0, 0.03, 0.05), (0.3, 0.06, 0.22), 'soil', bev=0.02, drop=('ny',), tint=(0.9, 0.8, 0.7))
# the poster: a paper sheet a touch away from the post, slightly curled, the card on it
B.blk((0.0, 0.93, 0.125), (0.98, 0.9, 0.02), 'paper', bev=0.006, drop=('nz',), tint=(1.05, 1.02, 0.95), rot=(0, 0, 1.5))
sign(B, 'resort_poster', (0.0, 0.93, 0.137), size=(1.0, 0.94), lean=0.0)
tufts(B, [(-0.3, 0.2), (0.32, 0.05), (-0.1, -0.3), (0.25, -0.35), (-0.35, -0.2)], s=0.8)

finish(M, ID, 15)
