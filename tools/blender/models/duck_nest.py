"""Duck Nest (1x1, critterNest.makeNest 'duck'): a cosy woven straw-and-reed ring (about 0.62 wide, rim
0.11 high) lined with down, twigs poking out, a feather or two. The eggs, the brooding puff and the
drifting down are the nest rig's own meshes (report: the hook hides them; the lead keeps them).
    <bvenv python> tools/blender/models/duck_nest.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _nest import nest  # noqa: E402
from _resort_kit import finish  # noqa: E402

ID = 'duck_nest'
M = nest(ID, 221, R=0.31, H=0.11, RI=0.14)
finish(M, ID, 15)
