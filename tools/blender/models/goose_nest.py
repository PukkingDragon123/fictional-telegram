"""Goose Nest (1x1, critterNest.makeNest 'goose'): the bigger woven straw-and-reed ring (about 0.86
wide, rim 0.145 high) lined with down, twigs poking out, a feather or two. The eggs, the brooding
puff and the drifting down are the nest rig's own meshes (report: the hook hides them).
    <bvenv python> tools/blender/models/goose_nest.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _nest import nest  # noqa: E402
from _resort_kit import finish  # noqa: E402

ID = 'goose_nest'
M = nest(ID, 231, R=0.43, H=0.145, RI=0.19)
finish(M, ID, 15)
