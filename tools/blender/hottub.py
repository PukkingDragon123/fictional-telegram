"""The Bear Resort hot tub (rs_hottub, 2 x 2 tiles), blocky painted style (tools/blender/STYLE.md).

    <bvenv python> tools/blender/hottub.py  ->  src/assets/models/hottub.glb.gz

Same layout as the voxel tub (src/entities/extra/resortModels.js rs_hottub): origin at the
footprint centre, front = +z. A chunky octagonal staved cedar tub (flat sides 0.87 out, rim y 0.65)
with two iron bands, a fat square-section rim, on a honey deck; steps at the front, a towel stool,
a boxy iron heater and its square pipe at the back.
Nodes: body, glow (heater window, control lights), water (pivot (0, 0.55, 0): resort.js drops the
whole water group on a leak), duck (the rubber duck: painted.js bobs it and rides it on the water).
The bears' seats (inside, r ~0.47, y 0.12) come from the voxel model; steam cards are added at runtime.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
import pt  # noqa: E402
import blocky as bk  # noqa: E402

M = pt.Model('hottub', seed=5)
B = M.obj('body')
G = M.obj('glow', cast=False)
W = M.obj('water', pivot=(0, 0.55, 0), cast=False)
D = M.obj('duck', pivot=(0.3, 0.57, -0.22))
rnd = M.rng

OCT = 1 / math.cos(math.pi / 8)  # flat-side distance -> corner radius
A_OUT, A_IN, TOP, WATER_Y = 0.86, 0.74, 0.65, 0.55
R_OUT, R_IN = A_OUT * OCT, A_IN * OCT
oct8 = dict(sides=8, phase=22.5)

# ------------------------------------------------------------------ deck: one honey slab of boards, a darker frame
B.blk((0, 0.05, 0), (1.9, 0.1, 1.9), 'wood_honey', bev=0.025, drop=('ny',), uv_rot90=True, tint=(0.98, 0.94, 0.9))
for (cx, cz, w, d) in ((0, 0.96, 2.0, 0.08), (0, -0.96, 2.0, 0.08)):
    B.blk((cx, 0.065, cz), (w, 0.13, d), 'wood_dark', bev=0.025, drop=('ny',))
for cx in (0.96, -0.96):
    B.box((cx, 0.065, 0), (0.08, 0.13, 1.84), 'wood_dark', drop=('ny', 'pz', 'nz'))

# ------------------------------------------------------------------ the tub: octagonal cedar staves (grain runs up), a fat rim, bands
B.lathe((0, 0, 0), [(R_OUT - 0.03, 0.1), (R_OUT, TOP - 0.04)], 'cedar', uv='cylY90', wonk=0.004, tint=(1, 1, 1), **oct8)
# stave seams: a dark groove down the middle of each side, as chunky as the logs' grooves
for k in range(8):
    a = math.pi / 4 * k
    for off in (-0.16, 0.16):
        x = math.cos(a) * (A_OUT - 0.012) - math.sin(a) * off
        z = math.sin(a) * (A_OUT - 0.012) + math.cos(a) * off
        B.box((x, 0.37, z), (0.012, 0.5, 0.02), 'wood_deep', rot=(0, -math.degrees(a), 0), drop=('ny', 'py', 'nx'))
# rim: a square-section honey cap, proud all round
B.lathe((0, 0, 0), [(R_OUT + 0.045, TOP - 0.06), (R_OUT + 0.045, TOP + 0.03), (R_IN - 0.02, TOP + 0.03), (R_IN - 0.02, TOP - 0.02)],
        'wood_honey', wonk=0.003, tint=(0.92, 0.8, 0.68), **oct8)
# inside wall + floor (dark: wet wood)
B.lathe((0, 0, 0), [(R_IN - 0.02, TOP - 0.02), (R_IN, 0.16), (0.0, 0.14)], 'cedar', uv='cylY90', tint=(0.55, 0.5, 0.5), **oct8)
# iron bands with square rivets
for y in (0.24, 0.5):
    B.lathe((0, 0, 0), [(R_OUT - 0.01, y - 0.035), (R_OUT + 0.03, y - 0.035), (R_OUT + 0.03, y + 0.035), (R_OUT - 0.01, y + 0.035)],
            'iron', tint=(1, 1, 1), **oct8)
    for k in range(8):
        a = math.pi / 4 * k
        B.box((math.cos(a) * (A_OUT + 0.035), y, math.sin(a) * (A_OUT + 0.035)), (0.03, 0.03, 0.03), 'brass',
              rot=(0, -math.degrees(a), 0), drop=('nx',), tint=(0.9, 0.85, 0.8))

# ------------------------------------------------------------------ steps at the front
B.blk((0, 0.16, 0.92), (0.64, 0.1, 0.18), 'wood_honey', bev=0.03, drop=('ny',), tint=(1, 0.95, 0.9))
B.blk((0, 0.34, 0.85), (0.58, 0.09, 0.14), 'wood_honey', bev=0.03, drop=('ny',), tint=(0.95, 0.9, 0.85))
for x in (-0.3, 0.3):
    B.box((x, 0.2, 0.88), (0.06, 0.24, 0.22), 'wood_dark', drop=('ny',))

# ------------------------------------------------------------------ the towel stool (front right), folded towels
B.blk((0.8, 0.23, 0.8), (0.28, 0.05, 0.28), 'wood', bev=0.02, tint=(0.9, 0.82, 0.72))
for (dx, dz) in ((-0.1, -0.1), (0.1, -0.1), (-0.1, 0.1), (0.1, 0.1)):
    B.box((0.8 + dx, 0.11, 0.8 + dz), (0.045, 0.2, 0.045), 'wood', drop=('ny', 'py'), tint=(0.8, 0.72, 0.64))
y = 0.255
for i, (mat, h) in enumerate((('fabric_blue', 0.065), ('fabric_white', 0.055), ('fabric_pink', 0.065))):
    B.blk((0.8 + rnd.uniform(-0.015, 0.015), y + h / 2, 0.8), (0.24, h, 0.21), mat, bev=0.025, rot=(0, rnd.uniform(-9, 9), 0),
          drop=('ny',), tint=(1, 1, 1))
    y += h

# ------------------------------------------------------------------ control box + hose (front left)
B.blk((-0.86, 0.19, 0.62), (0.14, 0.28, 0.18), 'iron', bev=0.025, axis='y', drop=('ny',), tint=(1.6, 1.6, 1.7))
B.box((-0.86, 0.35, 0.62), (0.1, 0.04, 0.14), 'iron', drop=('ny',), tint=(1.3, 1.3, 1.4))
G.box((-0.86, 0.25, 0.712), (0.035, 0.035, 0.01), 'lamp', drop=('nz',), tint=(0.4, 1.2, 0.4))
G.box((-0.86, 0.19, 0.712), (0.035, 0.035, 0.01), 'lamp', drop=('nz',), tint=(1.3, 0.4, 0.3))
B.beam((-0.79, 0.12, 0.62), (-0.74, 0.12, 0.62), 0.04, 0.04, 'iron', bev=0.0, tint=(1.2, 1.2, 1.25))
B.beam((-0.74, 0.12, 0.62), (-0.74, 0.12, 0.5), 0.04, 0.04, 'iron', bev=0.0, tint=(1.2, 1.2, 1.25))

# ------------------------------------------------------------------ heater: a boxy iron stove at the back, its square pipe
B.blk((0, 0.27, -0.93), (0.34, 0.36, 0.14), 'iron', bev=0.04, axis='y', drop=('ny',), tint=(1, 1, 1))
B.blk((0, 0.47, -0.93), (0.38, 0.05, 0.17), 'iron', bev=0.015, tint=(1.25, 1.25, 1.3))
G.box((0, 0.25, -0.855), (0.14, 0.09, 0.01), 'lamp', drop=('nz',), tint=(1.2, 0.6, 0.25))
B.box((0, 0.25, -0.857), (0.18, 0.13, 0.004), 'iron', drop=('nz',), tint=(1.5, 1.5, 1.6))
B.box((0.09, 0.73, -0.94), (0.07, 0.48, 0.07), 'iron', drop=('ny', 'py'), tint=(1.15, 1.15, 1.2))
B.steps((0.09, 1.01, -0.94), (0.14, 0.08, 0.14), 2, 'iron', inset=0.025, tint=(1.1, 1.1, 1.15))

# ------------------------------------------------------------------ a fern in a square pot at the back left
bk.plant_pot(B, -0.78, -0.78, y=0.1, s=1.1, turn=0.3)

# ------------------------------------------------------------------ water (its own node), the duck
W.lathe((0, WATER_Y, 0), [(R_IN - 0.015, -0.01), (R_IN - 0.015, 0.0), (0.0, 0.004)], 'water', tint=(1.08, 1.2, 1.2), **oct8)
# a voxel rubber duck: body, head, beak, tail, eyes
D.blk((0.3, 0.6, -0.22), (0.15, 0.08, 0.11), 'duck', bev=0.025, drop=('ny',), tint=(1, 1, 1))
D.box((0.215, 0.63, -0.22), (0.04, 0.05, 0.06), 'duck', drop=('ny',), tint=(0.95, 0.9, 0.8))
D.blk((0.35, 0.675, -0.22), (0.08, 0.08, 0.08), 'duck', bev=0.02, drop=('ny',), tint=(1.02, 1.02, 1))
D.box((0.405, 0.665, -0.22), (0.04, 0.025, 0.04), 'clay', drop=('nx',), tint=(1.3, 0.85, 0.5))
for dz in (0.042, -0.042):
    D.box((0.37, 0.69, -0.22 + dz), (0.016, 0.016, 0.004), 'iron', tint=(0.5, 0.5, 0.5))

M.bake_opts = dict(ao_dist=0.5, ao_rays=24, ao_strength=0.5, base_dark=0.88, base_h=0.35, top_light=0.08)
out = os.path.join(pt.ROOT, 'src', 'assets', 'models', 'hottub.glb')
M.export(out, budget_kb=40)  # facility
