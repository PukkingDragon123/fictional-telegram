"""The Daisy Beer bar (restaurant 'bar', 3 x 1 tiles) as a painted low-poly model.

    <bvenv python> tools/blender/bar.py  ->  src/assets/models/bar.glb

Same layout as the voxel bar (src/entities/restaurantModels.js bar()), so its decals and seats
line up: origin at the footprint centre, front = +z (the customers' side), bartender at -z.
  back unit   board panel z -0.55..-0.45 (back posters sit on its back face, z -0.554),
              cabinet + shelves to y 1.7, front face z -0.35
  sign        the navy DAISY BEER board, front at z -0.352 (the 'sign:daisy' decal: x -0.65..0.35,
              y 1.7..2.2, at z -0.346); chalkboard frame behind 'chalk:bar' (x 0.45..1.25)
  counter     front face z 0.05 (posters at z 0.054), top y 1.1..1.2
  stools      x -0.9 / -0.3 / 0.3 / 0.9, z 0.3, seat top y 0.8 (seats come from the voxel model)
Nodes: body, glow (sconces), part0 = the bar cat, pivot (0.95, 1.2, -0.15) = the voxel cat part's
pivot (StructureSystem bobs it: breathing).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
import pt  # noqa: E402

M = pt.Model('bar', seed=21)
B = M.obj('body', smooth_angle=50)
G = M.obj('glow')
CAT = M.obj('part0', pivot=(0.95, 1.2, -0.15), smooth_angle=70)
rnd = M.rng

# ------------------------------------------------------------------ back unit (bartender side)
X0, X1 = -1.45, 1.35
B.rbox(((X0 + X1) / 2, 0.86, -0.5), (X1 - X0, 1.72, 0.1), 'wood_dark', r=0.02, segs=(3, 2, 1), wonk=0.004, tint=(0.95, 0.92, 0.9))
# side posts, rounded, a little proud
for x in (X0 + 0.04, X1 - 0.04):
    B.rbox((x, 0.88, -0.41), (0.09, 1.76, 0.1), 'wood', r=0.025, wonk=0.004, tint=(0.82, 0.74, 0.68))
for x in (-0.5, 0.4):  # bay dividers
    B.rbox((x, 1.12, -0.41), (0.05, 1.16, 0.08), 'wood', r=0.012, wonk=0.003, tint=(0.8, 0.72, 0.66))
# crown moulding (stays behind the chalkboard / sign line)
B.rbox(((X0 + X1) / 2, 1.74, -0.47), (X1 - X0 + 0.08, 0.07, 0.16), 'wood_honey', r=0.02, wonk=0.004, tint=(0.86, 0.74, 0.62))
# cabinet: four doors with brass knobs, a kick plate
B.rbox(((X0 + X1) / 2, 0.27, -0.4), (X1 - X0 - 0.06, 0.5, 0.1), 'wood', r=0.02, wonk=0.004, tint=(0.92, 0.84, 0.76))
for i in range(4):
    cx = X0 + 0.1 + (X1 - X0 - 0.2) * (i + 0.5) / 4
    B.rbox((cx, 0.29, -0.345), ((X1 - X0 - 0.2) / 4 - 0.06, 0.36, 0.02), 'wood_honey', r=0.008, wonk=0.003, tint=(0.95, 0.85, 0.75))
    B.blob((cx + (0.11 if i % 2 == 0 else -0.11), 0.33, -0.33), 0.018, 'brass', seg=(5, 3), flat_bottom=False)
B.rbox(((X0 + X1) / 2, 0.03, -0.36), (X1 - X0 - 0.04, 0.06, 0.08), 'wood_deep', r=0.01)
# shelves + what stands on them
for y in (0.55, 1.05):
    B.rbox(((X0 + X1) / 2, y, -0.4), (X1 - X0 - 0.1, 0.04, 0.12), 'wood_honey', r=0.012, wonk=0.003, tint=(0.9, 0.8, 0.7))
for y, card in ((0.57, 'bottles_a'), (1.07, 'bottles_b')):
    w, h = pt.card_size(card, 64)
    B.card((-0.5, y + h / 2, -0.42), (1.82, h), card, mat='cards', double=False)
    # glasses in the right bay: little lathed tumblers
    for k in range(5):
        x = 0.55 + k * 0.15
        B.lathe((x, y + 0.02, -0.41), [(0.03, 0), (0.034, 0.09), (0.03, 0.1)], 'glassware', sides=6, close_bottom=False, tint=(1, 1, 1))
        if k % 2 == 0 and y > 0.6:
            B.lathe((x + 0.07, y + 0.02, -0.39), [(0.025, 0), (0.026, 0.07)], 'glassware', sides=6, tint=(0.95, 0.98, 1))
# a top-shelf jug and a little plant on the crown
B.lathe((-1.25, 1.775, -0.47), [(0.05, 0), (0.07, 0.06), (0.065, 0.12), (0.035, 0.16), (0.04, 0.19)], 'clay', sides=8, close_bottom=True, tint=(1.05, 1, 0.95))
B.lathe((1.2, 1.775, -0.47), [(0.045, 0), (0.05, 0.08)], 'clay', sides=7, close_bottom=True)
B.blob((1.2, 1.9, -0.47), 0.075, 'leaf', squash=(1.1, 0.9, 0.9), seg=(7, 4))
B.blob((1.25, 1.84, -0.43), 0.045, 'leaf_dark', seg=(6, 3))

# ------------------------------------------------------------------ DAISY BEER board + chalkboard + trophy
# navy board (the decal paints the lettering), honey frame round it
B.rbox((-0.15, 1.95, -0.43), (1.06, 0.56, 0.16), 'navy', r=0.02, wonk=0.003, tint=(1, 1, 1))
for (cx, cy, w, h) in ((-0.15, 2.255, 1.16, 0.06), (-0.15, 1.645, 1.16, 0.06), (-0.71, 1.95, 0.06, 0.66), (0.41, 1.95, 0.06, 0.66)):
    B.rbox((cx, cy, -0.41), (w, h, 0.1), 'wood_honey', r=0.015, wonk=0.003, tint=(0.85, 0.7, 0.55))
for x in (-0.68, 0.38):
    B.blob((x, 2.255, -0.35), 0.016, 'brass', seg=(5, 3), flat_bottom=False)
# chalkboard frame behind the price list, leaning on the crown
B.rbox((0.85, 1.95, -0.455), (0.86, 0.74, 0.08), 'wood_honey', r=0.02, wonk=0.004, rot=(-3, 0, 0), tint=(1, 0.92, 0.8))
B.rbox((0.85, 1.95, -0.4), (0.78, 0.66, 0.02), 'chalk', r=0.0)
# fish trophy on the left: plaque + a fat teal fish
B.rbox((-1.05, 1.92, -0.48), (0.56, 0.36, 0.05), 'wood_deep', r=0.02, wonk=0.004)
B.blob((-1.06, 1.93, -0.43), 0.11, 'fish', squash=(1.9, 0.9, 0.5), seg=(8, 4), flat_bottom=False, tint=(1, 1, 1))
B.poly([(-0.82, 1.93, -0.43), (-0.74, 2.0, -0.43), (-0.74, 1.86, -0.43)], 'fish', thick=0.03, tint=(0.9, 0.95, 0.95))
B.blob((-1.22, 1.95, -0.39), 0.016, 'iron', seg=(5, 3), flat_bottom=False)
# sconces either end: brass arm + a warm shade
for x in (-1.4, 1.3):
    B.rbox((x, 1.79, -0.4), (0.03, 0.08, 0.1), 'brass', r=0.008)
    G.lathe((x, 1.82, -0.36), [(0.035, 0), (0.06, 0.04), (0.06, 0.08), (0.03, 0.12)], 'lamp', sides=8, close_bottom=True, close_top=True)

# string lights between two poles over the back unit (clear of the sign / chalkboard decals)
for x in (X0 + 0.04, X1 - 0.04):
    B.cyl((x, 1.74, -0.5), (x, 2.52, -0.5), 0.022, 'wood', sides=6, uv='cylY', tint=(0.8, 0.72, 0.64))
    B.blob((x, 2.53, -0.5), 0.03, 'brass', seg=(5, 3))
NB = 13
BULBS = [(1.0, 0.95, 0.8), (1.2, 0.55, 0.45), (1.1, 1.05, 0.55), (0.65, 1.15, 0.65), (0.7, 0.85, 1.25)]
prev = None
for i in range(NB + 1):
    t = i / NB
    x = X0 + 0.04 + (X1 - X0 - 0.08) * t
    y = 2.5 - 0.13 * math.sin(math.pi * t)
    p = (x, y, -0.48)
    if prev:
        B.cyl(prev, p, 0.006, 'iron', sides=4, caps=False, tint=(0.8, 0.8, 0.8))
    if 0 < i < NB:
        G.blob((x, y - 0.035, -0.48), 0.026, 'lamp', squash=(0.9, 1.2, 0.9), seg=(5, 3), flat_bottom=False, tint=BULBS[i % len(BULBS)])
    prev = p

# ------------------------------------------------------------------ counter
CX0, CX1 = -1.35, 1.25
# body: vertical planks, front face at z 0.05
B.rbox(((CX0 + CX1) / 2, 0.55, -0.1), (CX1 - CX0, 1.1, 0.3), 'wood', r=0.02, segs=(4, 2, 1), wonk=0.004, uv_rot90=False, tint=(1.0, 0.94, 0.88))
B.rbox(((CX0 + CX1) / 2, 0.04, -0.09), (CX1 - CX0 + 0.02, 0.08, 0.28), 'wood_deep', r=0.01)  # kick plate (flush)
for y in (0.5, 1.02):  # rails, flush with the front
    B.rbox(((CX0 + CX1) / 2, y, -0.08), (CX1 - CX0 + 0.01, 0.05, 0.26), 'wood_dark', r=0.01, tint=(1, 1, 1))
# the top: one thick rounded slab with an overhang, warm cherry
B.rbox((-0.05, 1.15, -0.1), (2.92, 0.1, 0.54), 'cedar', r=0.03, segs=(4, 1, 1), wonk=0.004, tint=(0.82, 0.62, 0.52))
# the daisy painted on the front, between the posters
B.card((-0.06, 0.74, 0.052), (0.34, 0.34), 'daisy_logo', mat='cards')
# brass foot rail on little brackets
B.cyl((CX0 + 0.06, 0.24, 0.13), (CX1 - 0.06, 0.24, 0.13), 0.022, 'brass', sides=6, caps=True, tint=(1, 1, 1))
for x in (-1.2, -0.4, 0.4, 1.12):
    B.rbox((x, 0.24, 0.09), (0.03, 0.03, 0.09), 'brass', r=0.0, tint=(0.8, 0.75, 0.7))

# ------------------------------------------------------------------ on the counter
TOP = 1.2
# taps: a brass tower, a crossbar, three Daisy handles, the drip tray
B.cyl((-0.1, TOP, -0.12), (-0.1, TOP + 0.3, -0.12), 0.03, 'brass', sides=7, tint=(1, 1, 1))
B.cyl((-0.3, TOP + 0.3, -0.12), (0.1, TOP + 0.3, -0.12), 0.026, 'brass', sides=6, tint=(1, 1, 1))
for x in (-0.28, -0.1, 0.08):
    B.cyl((x, TOP + 0.3, -0.12), (x, TOP + 0.24, -0.06), 0.012, 'chrome', sides=5, caps=False)
    B.rbox((x, TOP + 0.4, -0.12), (0.04, 0.13, 0.04), 'cream', r=0.012, taper=0.3)
    B.blob((x, TOP + 0.49, -0.12), 0.028, 'duck', seg=(6, 3), flat_bottom=False, tint=(1, 0.95, 0.8))
B.rbox((-0.1, TOP + 0.015, -0.03), (0.46, 0.03, 0.12), 'iron', r=0.008)


def mug(x, z, full=True):
    B.lathe((x, TOP, z), [(0.045, 0), (0.05, 0.02), (0.05, 0.13), (0.052, 0.14)], 'glassware', sides=8, close_bottom=True)
    if full:
        B.lathe((x, TOP + 0.005, z), [(0.04, 0), (0.042, 0.115)], 'beer', sides=8, close_top=True, tint=(1, 1, 1))
        B.blob((x, TOP + 0.14, z), 0.05, 'foam', squash=(1, 0.55, 1), seg=(7, 3), tint=(1, 1, 1))
    B.ring((x + 0.06, TOP + 0.07, z), (0, 0, 1), 0.022, 0.034, 0.016, 'glassware', sides=7)


def napkin(x, z):
    B.rbox((x, TOP + 0.005, z), (0.13, 0.01, 0.13), 'fabric_white', r=0.0, rot=(0, rnd.uniform(-20, 20), 0))


mug(-1.0, 0.0); napkin(-1.1, 0.06)
mug(-0.52, 0.0); napkin(-0.6, 0.07); mug(-0.7, -0.22, full=False)
mug(0.4, 0.0); napkin(0.3, 0.07)
# a fish supper on a plate
B.lathe((0.72, TOP, 0.0), [(0.07, 0), (0.1, 0.015), (0.11, 0.02)], 'fabric_white', sides=10, close_bottom=True, tint=(1, 1, 1))
B.blob((0.72, TOP + 0.035, 0.0), 0.05, 'cat', squash=(1.6, 0.5, 0.8), seg=(7, 3), tint=(1.05, 0.9, 0.8))
B.poly([(0.8, TOP + 0.035, 0.0), (0.85, TOP + 0.035, -0.03), (0.85, TOP + 0.035, 0.03)], 'cat', thick=0.015, tint=(0.95, 0.8, 0.7))
# peanuts bowl, tip jar
B.lathe((-1.25, TOP, -0.05), [(0.04, 0), (0.07, 0.04), (0.075, 0.05)], 'wood_honey', sides=8, close_bottom=True)
for k in range(5):
    B.blob((-1.25 + rnd.uniform(-0.03, 0.03), TOP + 0.05, -0.05 + rnd.uniform(-0.03, 0.03)), 0.022, 'clay', seg=(5, 3), tint=(1.2, 1.05, 0.85))
B.lathe((1.18, TOP, 0.0), [(0.04, 0), (0.045, 0.02), (0.045, 0.15), (0.035, 0.17)], 'glassware', sides=7)
B.blob((1.18, TOP + 0.04, 0.0), 0.03, 'brass', seg=(5, 3))
# a bottle
B.lathe((1.0, TOP, -0.22), [(0.03, 0), (0.032, 0.12), (0.015, 0.17), (0.014, 0.22), (0.017, 0.23)], 'fish', sides=7, close_top=True, tint=(0.55, 0.85, 0.6))

# ------------------------------------------------------------------ the bar cat (part0): an orange tabby curled up asleep
# (model-space coordinates: the exporter puts the node at its pivot)
CAT.blob((0.95, 1.29, -0.13), 0.12, 'cat', squash=(1.45, 0.78, 1.0), seg=(9, 5), lumps=0.08, tint=(1, 1, 1))
CAT.blob((0.92, 1.36, -0.15), 0.07, 'cat', squash=(1.4, 0.5, 0.9), seg=(7, 3), lumps=0.05, tint=(0.88, 0.8, 0.72))  # darker stripe ridge
CAT.blob((1.15, 1.3, -0.1), 0.075, 'cat', squash=(1.0, 0.95, 0.95), seg=(8, 5), lumps=0.04, tint=(1.04, 1.02, 1.0))  # head
for dz in (-0.035, 0.035):  # ears
    CAT.lathe((1.17, 1.355, -0.1 + dz), [(0.026, 0), (0.0, 0.05)], 'cat', sides=4, close_bottom=True, tint=(0.95, 0.9, 0.85))
CAT.blob((1.205, 1.285, -0.05), 0.03, 'fabric_white', squash=(1, 0.8, 0.8), seg=(5, 3), flat_bottom=False)  # muzzle
CAT.rbox((1.19, 1.315, -0.035), (0.035, 0.008, 0.008), 'iron', r=0.0, tint=(0.6, 0.55, 0.5))  # closed eye
CAT.cyl((0.82, 1.215, -0.2), (0.9, 1.215, 0.0), 0.028, 'cat', sides=6, r1=0.022, bend=0.03, bend_dir=(-1, 0, 0), tint=(0.9, 0.82, 0.75))  # tail
CAT.blob((0.93, 1.215, 0.01), 0.026, 'fabric_white', seg=(5, 3))  # tail tip

# ------------------------------------------------------------------ bar stools
for x in (-0.9, -0.3, 0.3, 0.9):
    z = 0.3
    B.lathe((x, 0, z), [(0.1, 0), (0.1, 0.02), (0.05, 0.04)], 'iron', sides=8, close_top=True)
    B.cyl((x, 0.03, z), (x, 0.7, z), 0.018, 'chrome', sides=6, caps=False, tint=(0.9, 0.9, 0.95))
    B.ring((x, 0.3, z), (0, 1, 0), 0.07, 0.085, 0.018, 'chrome', sides=10, tint=(0.95, 0.95, 1))
    B.lathe((x, 0.68, z), [(0.09, 0), (0.12, 0.02), (0.125, 0.04)], 'wood_dark', sides=10, close_bottom=True, tint=(1, 1, 1))
    B.lathe((x, 0.71, z), [(0.12, 0), (0.125, 0.04), (0.11, 0.08), (0.0, 0.095)], 'fabric_red', sides=10, tint=(1, 1, 1))

M.bake_opts = dict(ao_dist=0.5, ao_rays=24, ao_strength=0.5, base_dark=0.88, base_h=0.4, top_light=0.08)
out = os.path.join(pt.ROOT, 'src', 'assets', 'models', 'bar.glb')
M.export(out)
