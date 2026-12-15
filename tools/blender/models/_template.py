"""TEMPLATE for a painted structure (read tools/blender/STYLE.md first). Copy it to
tools/blender/models/<id>.py, set ID / SIZE / BUDGET_KB, replace the shed with your building.

    <bvenv python> tools/blender/models/<id>.py                   ->  src/assets/models/<id>.glb.gz
    PT_PREVIEW=/tmp/x.png PT_YAW=45 <bvenv python> ...            also renders a quick Cycles preview
    <bvenv python> tools/blender/models/_template.py              (this file: writes to the temp dir only)

<bvenv python> = the Blender 5 Python module (bpy), e.g. a venv with `pip install bpy`.

The game swaps it in by itself: StructureSystem.makeObject -> painted.js paintStructure() uses
src/assets/models/<id>.glb.gz for any structure whose def.painted || def.model || type is <id>.
Nothing else to edit. ?painted=0 shows the old voxel model again (compare the two).

Space: GAME coordinates, 1 tile = 1 unit, y up, +z = the model's front (towards the default camera),
origin = the centre of the footprint on the ground (the voxel model's origin too: decals, seats and
animated parts line up only if you keep it).
This sample: a squat 1 x 1 garden shed with a chunky terraced roof, an oversized door, a shuttered
window, a lantern, a pot of fern and a weathervane that rides the voxel model's first animated part.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import pt  # noqa: E402
import blocky as bk  # noqa: E402
from mathutils import Vector  # noqa: E402

ID = '_template'  # the structure type (src/data/structures.js key, or its def.model). '_...' never ships
SIZE = (1, 1)  # footprint in tiles (def.size; default 1 x 1)
BUDGET_KB = 40  # .glb.gz budget: small prop 15 | facility / small building 40 | big building 120 (STYLE.md "Size")

M = pt.Model(ID, seed=11)  # the seed drives every wobble: change it for a sibling variant
B = M.obj('body')  # the static model (lit, casts and takes shadows)
G = M.obj('glow', cast=False)  # unlit: dim by day, bright at night (lamp boxes, lit rooms, signs' glow twins)
GL = M.obj('glass', cast=False)  # window panes (transparent, no shadow)
VANE_Y = 1.33
V = M.obj('part0', pivot=(0, VANE_Y, 0))  # 'part<i>' rides the voxel model's animated part i (spin, sway...)
rnd = M.rng

# ------------------------------------------------------------------ proportions: squat walls, a BIG roof
X0, X1, Z0, Z1 = -0.36, 0.36, -0.32, 0.32  # wall outer faces (inside the 1 x 1 tile, the roof overhangs)
WALL_Y = 0.8  # squat: the roof is as tall as the walls
front, east = bk.Face('front', Z1), bk.Face('east', X1)

bk.stone_plinth(B, X0, X1, Z0, Z1, h=0.12, out=0.04, min_len=0.3, max_len=0.5)

# walls: one fat plank slab per side (inner faces dropped: nobody sees inside), a darker skirting
for (cx, cz, sx, sz, drop) in ((0, Z1 - 0.05, X1 - X0, 0.1, ('ny', 'nz')), (0, Z0 + 0.05, X1 - X0, 0.1, ('ny', 'pz')),
                               (X1 - 0.05, 0, 0.1, Z1 - Z0 - 0.2, ('ny', 'nx')), (X0 + 0.05, 0, 0.1, Z1 - Z0 - 0.2, ('ny', 'px'))):
    B.blk((cx, (0.12 + WALL_Y) / 2, cz), (sx, WALL_Y - 0.12, sz), 'wood', bev=0.02, drop=drop, tint=B.tint(0.05), uv_rot90=True)
# fat corner posts, each leaning its own way (hand-placed, not CAD)
for x in (X0, X1):
    for z in (Z0, Z1):
        B.blk((x, (0.1 + WALL_Y + 0.04) / 2, z), (0.13, WALL_Y - 0.06, 0.13), 'wood_dark', bev=0.03, axis='y',
              lean=(rnd.uniform(-0.015, 0.015), rnd.uniform(-0.015, 0.015)), drop=('ny',))

# ------------------------------------------------------------------ the roof: terraced slab courses, a ridge beam
# the gable faces the camera (a small building reads best that way). gable_roof runs its ridge along x,
# so build it turned (local x = -world z) and swing it round with mark / warp: any group of primitives
# can be turned, leaned or bent like this after it is built.
mk = B.mark()
roof = bk.gable_roof(B, -Z1 - 0.2, -Z0 + 0.12, X0, X1, WALL_Y, pitch=50, over=0.16, flare=10, rows=2, sag=0.03)
for x, out in ((-Z1, -1), (-Z0, 1)):
    bk.gable_infill(B, x, X0, X1, WALL_Y - 0.04, roof, out=out, mat='gable', step=0.16, depth=0.1)
B.warp(mk, lambda p: Vector((p.z, p.y, -p.x)))  # a proper rotation (keeps the faces' winding)

# ------------------------------------------------------------------ an oversized door, a shuttered window
bk.door(B, G, GL, front, 0.0, 0.12, 0.6, 0.34, leaf='green', boards=2)  # its lintel stays under the eave
bk.window(B, G, GL, east, 0.0, 0.36, 0.58, 0.22, room='room_hall', shutters='red', shutter_w=0.11, panes=(1, 1))
B.lantern((0.27, 0.62, Z1 + 0.08), 0.11, glow_geo=G)  # a boxy lantern by the door (its glow box goes to G)
M.anchor('door', (0.0, 0.4, Z1 + 0.05))  # '@door' -> root.userData.anchors.door (optional hooks)

# ------------------------------------------------------------------ life at the base: a fern pot, a step
bk.plant_pot(B, -0.3, Z1 + 0.14, s=0.9, turn=0.4)
B.blk((0.0, 0.05, Z1 + 0.09), (0.42, 0.1, 0.16), 'stone_warm', bev=0.025, drop=('ny',), tint=B.tint(0.06))

# ------------------------------------------------------------------ the weathervane (part0: its own node, its pivot)
B.box((0, (roof.yr + VANE_Y) / 2, 0), (0.035, VANE_Y - roof.yr + 0.04, 0.035), 'iron', drop=('ny',))
V.blk((0, VANE_Y, 0), (0.3, 0.035, 0.035), 'iron', bev=0.0, axis='x')  # the arrow shaft
V.steps((0.17, VANE_Y, 0), (0.07, 0.07, 0.035), 2, 'copper', axis='x', inset=0.012)  # head
V.box((-0.15, VANE_Y + 0.03, 0), (0.06, 0.08, 0.012), 'copper')  # tail fin
V.box((0, VANE_Y, 0), (0.05, 0.05, 0.05), 'brass')  # the hub

M.bake_opts = dict(ao_dist=0.4, ao_rays=24, ao_strength=0.5, base_dark=0.88, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
