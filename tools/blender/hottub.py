"""The Bear Resort hot tub (rs_hottub, 2 x 2 tiles) as a painted low-poly model.

    <bvenv python> tools/blender/hottub.py  ->  src/assets/models/hottub.glb

Same layout as the voxel tub (src/entities/extra/resortModels.js rs_hottub): origin at the
footprint centre, front = +z. A round cedar tub (outer r 0.87, rim y 0.65) with two iron bands on
a honey deck, steps at the front, a towel stool, the heater's stove pipe at the back.
Nodes: body, glow (heater window, control lights), water (pivot (0, 0.55, 0): resort.js drops the
whole water group on a leak), duck (the rubber duck: painted.js bobs it and rides it on the water).
The bears' seats (inside, y 0.12) come from the voxel model; steam cards are added at runtime.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
import pt  # noqa: E402

M = pt.Model('hottub', seed=5)
B = M.obj('body', smooth_angle=50)
G = M.obj('glow')
W = M.obj('water', pivot=(0, 0.55, 0), cast=False)
D = M.obj('duck', pivot=(0.3, 0.57, -0.22), smooth_angle=80)
rnd = M.rng

R_OUT, R_IN, TOP, WATER_Y = 0.87, 0.75, 0.65, 0.55

# ------------------------------------------------------------------ deck: honey boards, a darker frame
B.rbox((0, 0.05, 0), (1.98, 0.1, 1.98), 'wood_honey', r=0.025, segs=(3, 1, 3), wonk=0.006, uv_rot90=True, tint=(0.98, 0.94, 0.9))
for (cx, cz, w, d) in ((0, 0.97, 2.0, 0.06), (0, -0.97, 2.0, 0.06), (0.97, 0, 0.06, 1.88), (-0.97, 0, 0.06, 1.88)):
    B.rbox((cx, 0.06, cz), (w, 0.1, d), 'wood_dark', r=0.015, wonk=0.004)

# ------------------------------------------------------------------ the tub: cedar staves (boards run up), rim, bands
SIDES = 20
prof = [(R_OUT - 0.01, 0.1), (R_OUT, 0.14), (R_OUT + 0.012, TOP - 0.05), (R_OUT + 0.01, TOP - 0.02)]
B.lathe((0, 0, 0), prof, 'cedar', sides=SIDES, wonk=0.004, tint=(1, 1, 1))
# rim: a rounded honey cap
B.lathe((0, 0, 0), [(R_OUT + 0.025, TOP - 0.03), (R_OUT + 0.03, TOP), (R_OUT + 0.01, TOP + 0.022), (R_IN + 0.02, TOP + 0.022), (R_IN - 0.01, TOP)],
        'wood_honey', sides=SIDES, wonk=0.003, tint=(0.92, 0.8, 0.68))
# inside wall + floor (dark: wet wood)
B.lathe((0, 0, 0), [(R_IN - 0.01, TOP), (R_IN, TOP - 0.06), (R_IN, 0.16), (0.0, 0.14)], 'cedar', sides=SIDES, tint=(0.55, 0.5, 0.5))
# bands with rivets
for y in (0.24, 0.5):
    B.lathe((0, 0, 0), [(R_OUT + 0.018, y - 0.025), (R_OUT + 0.026, y - 0.012), (R_OUT + 0.026, y + 0.012), (R_OUT + 0.018, y + 0.025)], 'iron', sides=SIDES, tint=(1, 1, 1))
    for k in range(6):
        a = (k + 0.5) / 6 * math.tau + 0.2
        B.blob((math.cos(a) * (R_OUT + 0.03), y, math.sin(a) * (R_OUT + 0.03)), 0.012, 'brass', seg=(4, 2), flat_bottom=False, tint=(0.9, 0.85, 0.8))

# ------------------------------------------------------------------ steps at the front
B.rbox((0, 0.15, 0.91), (0.62, 0.1, 0.16), 'wood_honey', r=0.02, wonk=0.005, tint=(1, 0.95, 0.9))
B.rbox((0, 0.33, 0.84), (0.56, 0.08, 0.12), 'wood_honey', r=0.02, wonk=0.005, tint=(0.95, 0.9, 0.85))
for x in (-0.27, 0.27):
    B.rbox((x, 0.2, 0.87), (0.05, 0.22, 0.22), 'wood_dark', r=0.012)

# ------------------------------------------------------------------ the towel stool (front right), folded towels
B.rbox((0.8, 0.22, 0.8), (0.26, 0.04, 0.26), 'wood', r=0.012, tint=(0.9, 0.82, 0.72))
for (dx, dz) in ((-0.1, -0.1), (0.1, -0.1), (-0.1, 0.1), (0.1, 0.1)):
    B.rbox((0.8 + dx, 0.11, 0.8 + dz), (0.035, 0.2, 0.035), 'wood', r=0.008, tint=(0.8, 0.72, 0.64))
for i, (mat, h) in enumerate((('fabric_blue', 0.06), ('fabric_white', 0.05), ('fabric_pink', 0.06))):
    y = 0.24 + 0.03 + sum((0.06, 0.05, 0.06)[:i]) + 0.003 * i
    B.rbox((0.8 + rnd.uniform(-0.01, 0.01), y, 0.8), (0.22, h - 0.005, 0.2), mat, r=0.022, wonk=0.004, rot=(0, rnd.uniform(-8, 8), 0), tint=(1, 1, 1))

# ------------------------------------------------------------------ control box + hose (front left)
B.rbox((-0.86, 0.17, 0.62), (0.12, 0.26, 0.16), 'iron', r=0.02, tint=(1.6, 1.6, 1.7))
G.rbox((-0.86, 0.24, 0.705), (0.03, 0.03, 0.01), 'lamp', r=0.0, tint=(0.4, 1.2, 0.4))
G.rbox((-0.86, 0.19, 0.705), (0.03, 0.03, 0.01), 'lamp', r=0.0, tint=(1.3, 0.4, 0.3))
B.cyl((-0.8, 0.1, 0.62), (-0.7, 0.18, 0.5), 0.018, 'iron', sides=5, bend=0.04, caps=False, tint=(1.2, 1.2, 1.25))

# ------------------------------------------------------------------ heater: a little iron stove at the back, its pipe
B.rbox((0, 0.24, -0.93), (0.3, 0.36, 0.12), 'iron', r=0.04, wonk=0.004, tint=(1, 1, 1))
G.rbox((0, 0.22, -0.865), (0.12, 0.08, 0.01), 'lamp', r=0.0, tint=(1.2, 0.6, 0.25))
B.cyl((0.08, 0.42, -0.94), (0.08, 0.95, -0.94), 0.035, 'iron', sides=7, tint=(1.15, 1.15, 1.2))
B.lathe((0.08, 0.95, -0.94), [(0.05, 0), (0.06, 0.03), (0.0, 0.06)], 'iron', sides=7, close_bottom=True)

# ------------------------------------------------------------------ a fern in a pot at the back left, grass at the deck edge
B.lathe((-0.78, 0.1, -0.78), [(0.08, 0), (0.1, 0.12), (0.11, 0.14)], 'clay', sides=8, close_bottom=True)
for k in range(5):
    a = k / 5 * math.tau
    B.blob((-0.78 + math.cos(a) * 0.06, 0.3 + 0.04 * (k % 2), -0.78 + math.sin(a) * 0.06), 0.08, 'leaf' if k % 2 else 'leaf_dark', squash=(1, 1.1, 1), seg=(6, 4))

# ------------------------------------------------------------------ water (its own node), the duck
W.lathe((0, WATER_Y, 0), [(R_IN + 0.005, -0.01), (R_IN + 0.005, 0.0), (0.0, 0.004)], 'water', sides=SIDES, tint=(1.08, 1.2, 1.2))  # cylindrical UVs: ripples run in rings
D.blob((0.3, 0.6, -0.22), 0.06, 'duck', squash=(1.25, 0.8, 1.0), seg=(7, 4), lumps=0.05, tint=(1, 1, 1))
D.blob((0.36, 0.67, -0.22), 0.04, 'duck', seg=(6, 4), lumps=0.03, tint=(1.02, 1.02, 1))
D.rbox((0.405, 0.663, -0.22), (0.045, 0.02, 0.035), 'clay', r=0.008, taper=0.3, tint=(1.3, 0.85, 0.5))
D.blob((0.37, 0.685, -0.19), 0.008, 'iron', seg=(4, 2), flat_bottom=False, tint=(0.5, 0.5, 0.5))
D.blob((0.37, 0.685, -0.25), 0.008, 'iron', seg=(4, 2), flat_bottom=False, tint=(0.5, 0.5, 0.5))

M.bake_opts = dict(ao_dist=0.5, ao_rays=24, ao_strength=0.5, base_dark=0.88, base_h=0.35, top_light=0.08)
out = os.path.join(pt.ROOT, 'src', 'assets', 'models', 'hottub.glb')
M.export(out)
