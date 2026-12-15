"""The Daisy Beer bar (restaurant 'bar', 3 x 1 tiles), blocky painted style (tools/blender/STYLE.md).

    <bvenv python> tools/blender/bar.py  ->  src/assets/models/bar.glb

Same layout as the voxel bar (src/entities/restaurantModels.js bar()), so its decals and seats
line up: origin at the footprint centre, front = +z (the customers' side), bartender at -z.
  back unit   board panel z -0.55..-0.45 (back posters sit on its back face, z -0.554),
              cabinet + shelves to y 1.7, front face z -0.35
  sign        the navy DAISY BEER board, front at z -0.352 (the 'sign:daisy' decal: x -0.65..0.35,
              y 1.7..2.2, at z -0.346); chalkboard frame behind 'chalk:bar' (x 0.45..1.25)
  counter     front face z 0.05 (posters at z 0.054, x -0.84 / 0.71, y 0.5), top y 1.1..1.2
  stools      x -0.9 / -0.3 / 0.3 / 0.9, z 0.3, seat top y 0.8
Nodes: body, glow (lanterns, bulbs), part0 = the bar cat, pivot (0.95, 1.2, -0.15) = the voxel cat
part's pivot (StructureSystem bobs it: breathing).
Blocky: square stools on chunky legs, square mugs with fat foam, boxy lanterns, a voxel cat.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
import pt  # noqa: E402

M = pt.Model('bar', seed=21)
B = M.obj('body')
G = M.obj('glow', cast=False)
CAT = M.obj('part0', pivot=(0.95, 1.2, -0.15))
rnd = M.rng

# ------------------------------------------------------------------ back unit (bartender side)
X0, X1 = -1.45, 1.35
XC, XW = (X0 + X1) / 2, X1 - X0
B.box((XC, 0.86, -0.5), (XW, 1.72, 0.1), 'wood_dark', drop=('ny',), tint=(0.95, 0.92, 0.9))
for x in (X0 + 0.02, X1 - 0.02):  # fat square posts, a little proud, leaning in a touch
    B.blk((x, 1.0, -0.42), (0.14, 2.0, 0.14), 'wood', bev=0.03, drop=('ny', 'nz'), tint=(0.82, 0.74, 0.68),
          lean=(0.015 if x < 0 else -0.015, 0))
for x in (-0.5, 0.4):  # bay dividers
    B.box((x, 0.82, -0.4), (0.06, 0.56, 0.1), 'wood', drop=('ny', 'nz'), tint=(0.8, 0.72, 0.66))
# stepped crown: two courses, the upper one wider (stays behind the sign line)
B.blk((XC, 1.66, -0.44), (XW - 0.1, 0.08, 0.14), 'wood_honey', bev=0.025, tint=(0.86, 0.74, 0.62))
# cabinet: four chunky doors with square brass knobs, a kick plate
B.box((XC, 0.27, -0.4), (XW - 0.12, 0.5, 0.1), 'wood', drop=('ny', 'nz'), tint=(0.92, 0.84, 0.76))
DW = (XW - 0.24) / 4
for i in range(4):
    cx = X0 + 0.12 + DW * (i + 0.5)
    B.blk((cx, 0.29, -0.34), (DW - 0.07, 0.36, 0.04), 'wood_honey', bev=0.018, axis='y', drop=('nz',),
          tint=B.tint(0.05, (0.95, 0.85, 0.75)))
    B.box((cx + (0.12 if i % 2 == 0 else -0.12), 0.34, -0.312), (0.035, 0.035, 0.03), 'brass', drop=('nz',))
B.box((XC, 0.03, -0.345), (XW - 0.08, 0.06, 0.02), 'wood_deep', drop=('nz', 'ny'))
# shelves + bottles (painted cards) + square tumblers
for y, card in ((0.55, 'bottles_a'), (1.05, 'bottles_b')):
    B.blk((XC, y, -0.39), (XW - 0.16, 0.05, 0.13), 'wood_honey', bev=0.018, drop=('nz',), tint=(0.9, 0.8, 0.7))
    w, h = pt.card_size(card, 64)
    B.card((-0.5, y + 0.025 + h / 2, -0.42), (1.82, h), card, mat='cards', double=False)
    for k in range(3):
        x = 0.62 + k * 0.2
        hh = 0.1 if k != 1 else 0.13
        B.box((x, y + 0.025 + hh / 2, -0.4), (0.07, hh, 0.07), 'glassware', drop=('ny', 'nz'), tint=(1, 1, 1))
# a top-shelf jug and a boxy pot plant on the crown
B.blk((-1.22, 1.79, -0.45), (0.14, 0.18, 0.12), 'clay', bev=0.03, axis='y', drop=('ny',), tint=(1.05, 1, 0.95))
B.box((-1.22, 1.9, -0.45), (0.07, 0.05, 0.07), 'clay', drop=('ny',), tint=(0.9, 0.85, 0.8))
B.box((1.16, 1.75, -0.45), (0.12, 0.1, 0.12), 'clay', drop=('ny',))
B.blk((1.16, 1.86, -0.45), (0.2, 0.13, 0.17), 'leaf', bev=0.04, drop=('ny',))
B.blk((1.2, 1.95, -0.43), (0.1, 0.09, 0.1), 'leaf_dark', bev=0.025, drop=('ny',))

# ------------------------------------------------------------------ DAISY BEER board + chalkboard + trophy
# navy board (the decal paints the lettering), fat honey frame, square brass bolts
B.box((-0.15, 1.95, -0.43), (1.06, 0.56, 0.16), 'navy', tint=(1, 1, 1))
for (cx, cy, w, h) in ((-0.15, 2.255, 1.2, 0.08), (-0.15, 1.645, 1.2, 0.08)):
    B.blk((cx, cy, -0.41), (w, h, 0.11), 'wood_honey', bev=0.025, tint=(0.85, 0.7, 0.55))
for cx in (-0.72, 0.42):
    B.box((cx, 1.95, -0.41), (0.08, 0.53, 0.11), 'wood_honey', drop=('py', 'ny'), tint=(0.8, 0.66, 0.52))
for x in (-0.7, 0.4):
    B.box((x, 2.26, -0.35), (0.035, 0.035, 0.02), 'brass', drop=('nz',))
# chalkboard frame behind the price list, leaning back on the crown
B.box((0.85, 1.95, -0.455), (0.86, 0.74, 0.08), 'wood_honey', rot=(-3, 0, 0), tint=(1, 0.92, 0.8))
B.box((0.85, 1.95, -0.405), (0.76, 0.64, 0.02), 'chalk', drop=('nz',))
# fish trophy on the left: plaque + a fat blocky teal fish (body, stepped tail, fin, eye)
B.blk((-1.05, 1.92, -0.48), (0.54, 0.34, 0.05), 'wood_deep', bev=0.02, axis='z')
B.blk((-1.08, 1.93, -0.42), (0.3, 0.14, 0.07), 'fish', bev=0.035, drop=('nz',), tint=(1, 1, 1))
B.blk((-0.88, 1.93, -0.42), (0.08, 0.08, 0.05), 'fish', bev=0.015, drop=('nz',), tint=(0.85, 0.92, 0.92))
B.box((-0.81, 1.93, -0.42), (0.06, 0.16, 0.04), 'fish', drop=('nz',), tint=(0.8, 0.9, 0.9))
B.box((-1.09, 2.02, -0.43), (0.12, 0.05, 0.03), 'fish', drop=('nz', 'ny'), tint=(0.78, 0.86, 0.88))
B.box((-1.19, 1.95, -0.382), (0.025, 0.025, 0.01), 'iron', drop=('nz',))


def lantern(x, y, z, s=0.15):
    """a boxy sconce lantern: glow box, iron cap + base, a hook bracket back to the wall"""
    G.box((x, y, z), (s * 0.66, s * 0.78, s * 0.66), 'lamp', drop=('py', 'ny'))
    B.blk((x, y + s * 0.46, z), (s, s * 0.16, s), 'iron', bev=s * 0.05)
    B.box((x, y + s * 0.6, z), (s * 0.5, s * 0.14, s * 0.5), 'iron', drop=('ny',))
    B.box((x, y - s * 0.46, z), (s * 0.86, s * 0.14, s * 0.86), 'iron')
    B.box((x, y + s * 0.7, (z - 0.47) / 2), (0.03, 0.03, abs(z + 0.47)), 'iron', drop=('nz', 'pz'))


for x in (-1.36, 1.26):
    lantern(x, 1.88, -0.3)

# string lights between two square poles over the back unit (clear of the sign / chalkboard decals)
for x in (X0 + 0.02, X1 - 0.02):
    B.box((x, 2.25, -0.46), (0.06, 0.5, 0.06), 'wood', drop=('ny',), tint=(0.8, 0.72, 0.64))
    B.box((x, 2.52, -0.46), (0.09, 0.05, 0.09), 'brass')
BULBS = [(1.0, 0.95, 0.8), (1.2, 0.55, 0.45), (1.1, 1.05, 0.55), (0.65, 1.15, 0.65), (0.7, 0.85, 1.25)]
NS = 7  # wire segments
pts = []
for i in range(NS + 1):
    t = i / NS
    pts.append((X0 + 0.02 + (X1 - X0 - 0.04) * t, 2.48 - 0.14 * math.sin(math.pi * t), -0.46))
for a, b in zip(pts, pts[1:]):
    B.beam(a, b, 0.018, 0.018, 'iron', bev=0.0, caps=(False, False), drop=('back', 'bottom'), wonk=0.0)
for i in range(1, 2 * NS):
    t = i / (2 * NS)
    x = X0 + 0.02 + (X1 - X0 - 0.04) * t
    y = 2.48 - 0.14 * math.sin(math.pi * t)
    G.box((x, y - 0.045, -0.46), (0.045, 0.06, 0.045), 'lamp', drop=('nz',), tint=BULBS[i % len(BULBS)])

# ------------------------------------------------------------------ counter
CX0, CX1 = -1.35, 1.25
# body: vertical planks, front face at z 0.05
B.box(((CX0 + CX1) / 2, 0.57, -0.1), (CX1 - CX0, 1.06, 0.3), 'wood', drop=('ny', 'py'), tint=(1.0, 0.94, 0.88), uv_rot90=True)
B.blk(((CX0 + CX1) / 2, 0.05, -0.09), (CX1 - CX0 + 0.04, 0.1, 0.32), 'wood_deep', bev=0.025, drop=('ny', 'nz'))  # plinth
for y in (0.46, 1.0):  # chunky rails, proud of the front
    B.blk(((CX0 + CX1) / 2, y, -0.08), (CX1 - CX0 + 0.02, 0.06, 0.28), 'wood_dark', bev=0.02, drop=('nz',), tint=(1, 1, 1))
# the top: one fat bevelled slab with a deep overhang, warm cherry, a sag
B.blk((-0.05, 1.15, -0.1), (2.94, 0.11, 0.56), 'cedar', bev=0.035, sag=0.012, segs=2, tint=(0.82, 0.62, 0.52))
# the daisy painted on the front, between the posters
B.card((-0.06, 0.74, 0.052), (0.34, 0.34), 'daisy_logo', mat='cards')
# brass foot rail: a square bar on square brackets
B.beam((CX0 + 0.08, 0.22, 0.14), (CX1 - 0.08, 0.22, 0.14), 0.04, 0.04, 'brass', bev=0.01, wonk=0.0)
for x in (-1.2, -0.4, 0.4, 1.12):
    B.box((x, 0.22, 0.1), (0.035, 0.035, 0.08), 'brass', drop=('nz',), tint=(0.8, 0.75, 0.7))

# ------------------------------------------------------------------ on the counter
TOP = 1.205
# taps: a square brass tower, a crossbar, three cream handles with duck-yellow knobs, the drip tray
B.box((-0.1, TOP + 0.15, -0.14), (0.07, 0.3, 0.07), 'brass', drop=('ny',))
B.blk((-0.1, TOP + 0.31, -0.14), (0.46, 0.06, 0.07), 'brass', bev=0.015)
for x in (-0.28, -0.1, 0.08):
    B.box((x, TOP + 0.26, -0.09), (0.025, 0.06, 0.05), 'chrome', drop=('py',))
    B.blk((x, TOP + 0.42, -0.14), (0.05, 0.16, 0.05), 'cream', bev=0.012, axis='y', drop=('ny',))
    B.blk((x, TOP + 0.52, -0.14), (0.07, 0.06, 0.07), 'duck', bev=0.015, tint=(1, 0.95, 0.8))
B.blk((-0.1, TOP + 0.015, -0.05), (0.48, 0.03, 0.13), 'iron', bev=0.01, drop=('ny',))


def mug(x, z, full=True, s=1.0):
    """a square beer mug: glass box, the beer showing, a fat stepped head of foam, a block handle"""
    B.box((x, TOP + 0.075 * s, z), (0.1 * s, 0.15 * s, 0.1 * s), 'glassware', drop=('ny', 'py') if full else ('ny',))
    if full:
        B.box((x, TOP + 0.13 * s, z + 0.051 * s), (0.08 * s, 0.07 * s, 0.003), 'beer', drop=('nz',), tint=(1, 1, 1))
        B.blk((x, TOP + 0.165 * s, z), (0.12 * s, 0.05 * s, 0.12 * s), 'foam', bev=0.015, tint=(1, 1, 1))
    B.box((x + 0.07 * s, TOP + 0.075 * s, z), (0.04 * s, 0.09 * s, 0.03 * s), 'glassware', drop=('nx',))


def napkin(x, z):
    B.box((x, TOP + 0.004, z), (0.14, 0.008, 0.14), 'fabric_white', rot=(0, rnd.uniform(-20, 20), 0), drop=('ny',))


mug(-1.0, 0.0); napkin(-1.1, 0.06)
mug(-0.52, 0.0); napkin(-0.6, 0.07); mug(-0.72, -0.22, full=False, s=0.9)
mug(0.4, 0.0); napkin(0.3, 0.07)
# a fish supper on a square plate
B.blk((0.74, TOP + 0.012, 0.0), (0.22, 0.025, 0.2), 'fabric_white', bev=0.008, drop=('ny',), tint=(1, 1, 1))
B.blk((0.72, TOP + 0.05, 0.0), (0.14, 0.05, 0.07), 'cat', bev=0.02, drop=('ny',), tint=(1.05, 0.9, 0.8))
B.box((0.82, TOP + 0.05, 0.0), (0.04, 0.06, 0.02), 'cat', drop=('ny',), tint=(0.95, 0.8, 0.7))
# peanuts: a square bowl heaped with little blocks; the tip jar
B.blk((-1.25, TOP + 0.03, -0.05), (0.14, 0.06, 0.14), 'wood_honey', bev=0.015, drop=('ny',))
for k in range(3):
    B.box((-1.25 + (k - 1) * 0.035, TOP + 0.07, -0.05 + rnd.uniform(-0.02, 0.02)), (0.035, 0.025, 0.035), 'clay',
          rot=(0, rnd.uniform(0, 40), 0), drop=('ny',), tint=(1.2, 1.05, 0.85))
B.box((1.18, TOP + 0.08, 0.0), (0.09, 0.16, 0.09), 'glassware', drop=('ny',))
B.box((1.18, TOP + 0.04, 0.0), (0.07, 0.06, 0.07), 'brass', drop=('ny',))
# a square green bottle
B.blk((1.0, TOP + 0.08, -0.22), (0.07, 0.16, 0.07), 'fish', bev=0.015, axis='y', drop=('ny',), tint=(0.55, 0.85, 0.6))
B.box((1.0, TOP + 0.2, -0.22), (0.03, 0.08, 0.03), 'fish', drop=('ny',), tint=(0.5, 0.8, 0.55))

# ------------------------------------------------------------------ the bar cat (part0): an orange tabby, curled, voxel
# (model-space coordinates: the exporter puts the node at its pivot)
CAT.blk((0.95, 1.29, -0.13), (0.32, 0.17, 0.24), 'cat', bev=0.05, drop=('ny',), tint=(1, 1, 1))
for dx in (-0.08, 0.02):  # darker stripes over the back
    CAT.box((0.95 + dx, 1.33, -0.13), (0.045, 0.1, 0.25), 'cat', drop=('ny',), tint=(0.78, 0.66, 0.56))
CAT.blk((1.15, 1.31, -0.1), (0.15, 0.13, 0.15), 'cat', bev=0.035, drop=('ny',), tint=(1.04, 1.02, 1.0))  # head
for dz in (-0.045, 0.045):  # ears: little stepped blocks
    CAT.box((1.16, 1.385, -0.1 + dz), (0.05, 0.04, 0.04), 'cat', drop=('ny',), tint=(0.95, 0.9, 0.85))
    CAT.box((1.16, 1.415, -0.1 + dz), (0.025, 0.025, 0.025), 'cat', drop=('ny',), tint=(0.9, 0.82, 0.78))
CAT.box((1.2, 1.285, -0.02), (0.06, 0.045, 0.025), 'fabric_white', drop=('nz',))  # muzzle
for dx in (-0.03, 0.03):
    CAT.box((1.15 + dx, 1.325, -0.024), (0.035, 0.01, 0.008), 'iron', drop=('nz',), tint=(0.6, 0.55, 0.5))  # shut eyes
CAT.beam((0.79, 1.235, -0.2), (0.88, 1.235, 0.02), 0.06, 0.05, 'cat', bev=0.012, drop=('bottom',), tint=(0.9, 0.82, 0.75))  # tail
CAT.box((0.9, 1.235, 0.04), (0.06, 0.05, 0.05), 'fabric_white', drop=('ny',))  # tail tip

# ------------------------------------------------------------------ bar stools: square red cushions on chunky legs
for i, x in enumerate((-0.9, -0.3, 0.3, 0.9)):
    z = 0.3
    tw = rnd.uniform(-6, 6)
    mk = B.mark()
    B.blk((x, 0.745, z), (0.27, 0.11, 0.27), 'fabric_red', bev=0.04, tint=B.tint(0.04))
    B.box((x, 0.67, z), (0.25, 0.05, 0.25), 'wood_dark', drop=('py',))
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.box((x + sx * 0.09, 0.32, z + sz * 0.09), (0.05, 0.64, 0.05), 'wood_dark', drop=('py', 'ny'))
    B.box((x, 0.24, z + 0.09), (0.18, 0.04, 0.035), 'brass', drop=('nx', 'px', 'nz'))
    B.box((x - 0.09, 0.24, z), (0.035, 0.04, 0.14), 'brass', drop=('nz', 'pz', 'nx'))
    B.warp(mk, lambda p, x=x, z=z, tw=tw: pt.rot_matrix((0, tw, 0)) @ (p - pt.Vector((x, 0, z))) + pt.Vector((x, 0, z)))

M.bake_opts = dict(ao_dist=0.5, ao_rays=24, ao_strength=0.5, base_dark=0.88, base_h=0.4, top_light=0.08)
out = os.path.join(pt.ROOT, 'src', 'assets', 'models', 'bar.glb')
M.export(out, budget_kb=40)  # facility
