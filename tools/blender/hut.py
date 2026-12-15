"""Reynard's cottage, "the big hotel" of the pond town, as a painted low-poly model.

    <bvenv python> tools/blender/hut.py  ->  src/assets/models/hut.glb

Same footprint, door, windows and anchors as the voxel cottage (src/world/hut.js, HUT_SPOTS), so
cameras, the home PC, the decals (structureDecals.js hutDecals) and the smoke still line up:
origin at the footprint corner, 3 x 3 tiles, front = +z. Round logs with painted ends crossing at
the corners, a stone plinth, a sagging red shingle roof with cream bargeboards, a stone chimney,
green shutters, a red door under a little porch gable, flower boxes, wall lanterns, the REYNARD
board on the roof, the flag, the lab flask, firewood at the back.

Nodes: body (lit), porch (the porch roof: receives shadows, casts none, like the voxel one),
glow (room boxes behind the windows, lamps, the sign letters, oculi: unlit, day dim / night
bright), glass (panes), flag (pivot on the pole: sways). Anchors: @chimney, @door, @flask.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
import pt  # noqa: E402
from pt import Vector  # noqa: E402

M = pt.Model('hut', seed=7)
B = M.obj('body', smooth_angle=55)
PO = M.obj('porch', cast=False, smooth_angle=55)
G = M.obj('glow')
GL = M.obj('glass')
FL = M.obj('flag', pivot=(1.2, 3.0, 0.5))
rnd = M.rng

# ------------------------------------------------------------------ layout (game units)
FRONT_Z, BACK_Z, WEST_X, EAST_X = 2.0, 0.4, 0.1, 2.9  # log axes
LOG_R = 0.106
OVER = 0.2  # log ends past the corners
WINS = [(0.4, 0.9, 'room_living', 'curtain_red'), (2.1, 2.6, 'room_kitchen', 'curtain_green')]
WY0, WY1 = 0.5, 1.4
DOOR = (1.3, 1.7, 0.2, 1.3)
LAB = (0.9, 1.4)  # east window, along z
EAVE_Y, RIDGE_Z, RIDGE_Y = 1.75, 1.2, 2.85


def cuts_for(yc, opens):
    """x (or z) ranges a log at height yc must leave open"""
    out = []
    for (a, b, y0, y1) in opens:
        if yc + 0.08 > y0 + 0.02 and yc - 0.08 < y1 - 0.02:
            out.append((a, b))
    return sorted(out)


def log_run(fixed, along, a0, a1, yc, opens, side):
    """one course of logs along x (side 'z') or z (side 'x'), cut round openings"""
    segs = []
    cur = a0
    for (a, b) in cuts_for(yc, opens):
        segs.append((cur, a, cur == a0, False))
        cur = b
    segs.append((cur, a1, cur == a0, True))
    for (s0, s1, cap0, cap1) in segs:
        if s1 - s0 < 0.05:
            continue
        end = 'logend_a' if rnd.random() < 0.5 else 'logend_b'
        if side == 'z':
            p0, p1 = (s0, yc, fixed), (s1, yc, fixed)
        else:
            p0, p1 = (fixed, yc, s0), (fixed, yc, s1)
        L = s1 - s0
        B.log(p0, p1, LOG_R + rnd.uniform(-0.006, 0.006), ends=end, sides=7, rings=max(1, int(L / 0.7)), caps=(cap0, cap1),
              tint=B.tint(0.07, (1.0, 0.98, 0.96)), angle0=rnd.uniform(0, 0.8), cap_scale=0.95)


# ------------------------------------------------------------------ stone plinth + boulders
B.rbox((1.5, 0.1, 1.2), (3.14, 0.22, 1.96), 'stone', r=0.06, segs=(6, 1, 4), wonk=0.012, taper=0.03, tint=(1, 1, 1))
for (x, z, r) in ((-0.06, 2.2, 0.1), (3.08, 2.18, 0.085), (3.1, 0.25, 0.09), (-0.08, 0.3, 0.08), (0.62, 2.24, 0.06)):
    B.blob((x, 0.03, z), r, 'stone', squash=(1.2, 0.7, 1.0), lumps=0.25, seg=(7, 4))

# ------------------------------------------------------------------ log walls
front_opens = [(a, b, WY0, WY1) for (a, b, *_ ) in WINS] + [(DOOR[0], DOOR[1], DOOR[2], DOOR[3])]
east_opens = [(LAB[0], LAB[1], WY0, WY1)]
for k in range(8):  # front + back courses: 0.3 .. 1.5, plate 1.7
    yc = 0.3 + 0.2 * k
    log_run(FRONT_Z, 'x', WEST_X - OVER, EAST_X + OVER, yc, front_opens, 'z')
    log_run(BACK_Z, 'x', WEST_X - OVER, EAST_X + OVER, yc, [], 'z')
for k in range(8):  # side courses interleave: 0.4 .. 1.6, 1.8 under the eaves
    yc = 0.4 + 0.2 * k if k < 7 else 1.75
    log_run(WEST_X, 'z', BACK_Z - OVER, FRONT_Z + OVER, yc, [], 'x')
    log_run(EAST_X, 'z', BACK_Z - OVER, FRONT_Z + OVER, yc, east_opens, 'x')

# frieze boards under the eaves, front + back (the slot between the top log and the roof)
for z in (2.03, 0.37):
    B.rbox((1.5, 1.86, z), (2.9, 0.16, 0.05), 'wood_dark', r=0.01, segs=(4, 1, 1), tint=(0.8, 0.78, 0.76))

# ------------------------------------------------------------------ main roof
SLOPE = math.sqrt(2) * (RIDGE_Y - EAVE_Y) + 0.06
ROOF_X0, ROOF_X1 = -0.24, 3.24
ROOF_W = ROOF_X1 - ROOF_X0
T = 0.09


def sagged(amount):
    def f(p):
        # the ridge (local -z end) dips in the middle, the eave waves a little
        t = (p.x / (ROOF_W / 2))
        ridge = max(0.0, (-p.z) / (SLOPE / 2))
        p.y -= amount * (1 - t * t) * (0.4 + 0.6 * ridge)
        p.z += 0.012 * math.sin(p.x * 5.3) * max(0.0, p.z / (SLOPE / 2))
        return p
    return f


for side in (1, -1):
    # slab centre: halfway down the slope, half a thickness under the shingle surface
    zc = RIDGE_Z + side * (RIDGE_Y - EAVE_Y) / 2
    yc = (RIDGE_Y + EAVE_Y) / 2
    n = Vector((0, 1, side)).normalized()
    c = Vector((1.5, yc, zc)) - n * (T / 2) + Vector((0, 0.018, side * 0.018))
    B.rbox(tuple(c), (ROOF_W, T, SLOPE), 'shingles', r=0.035, segs=(7, 1, 4), wonk=0.006,
           rot=(45, 0, 0) if side > 0 else (45, 180, 0), deform=sagged(0.05),
           faces_mat={'ny': 'wood_dark'}, tint=(1, 1, 1), uv_off=(0.37 * side, 0.0))
# ridge cap: a rounded log of dark shingles along the top, sagging with the roof
B.cyl((ROOF_X0 - 0.02, RIDGE_Y + 0.02, RIDGE_Z), (ROOF_X1 + 0.02, RIDGE_Y + 0.02, RIDGE_Z), 0.065, 'ridge', sides=7,
      rings=8, bend=-0.045, caps=True, tint=(1, 1, 1))
# bargeboards (cream) along the rakes, a little curl at the eaves
for x in (ROOF_X0 - 0.015, ROOF_X1 + 0.015):
    for side in (1, -1):
        zc = RIDGE_Z + side * (RIDGE_Y - EAVE_Y) / 2 + side * 0.035
        yc = (RIDGE_Y + EAVE_Y) / 2 - 0.035
        B.rbox((x, yc, zc), (0.05, 0.11, SLOPE + 0.04), 'trim', r=0.018, segs=(1, 1, 3), wonk=0.004,
               rot=(45, 0, 0) if side > 0 else (45, 180, 0), tint=(1, 0.99, 0.97))
        ez = RIDGE_Z + side * (RIDGE_Y - EAVE_Y + 0.06)
        B.rbox((x, EAVE_Y - 0.08, ez), (0.05, 0.1, 0.08), 'trim', r=0.02, tint=(1, 0.99, 0.97))
# gable ends: vertical boards, a round attic window (lit at night)
for x, nx in ((0.03, -1), (2.97, 1)):
    pts = [(x, 1.78, 0.28), (x, 1.78, 2.12), (x, RIDGE_Y - 0.08, RIDGE_Z)]
    if nx > 0:
        pts = pts[::-1]
    B.poly(pts, 'gable', thick=0.04, tint=(1, 1, 1))
    B.ring((x + nx * 0.012, 2.2, RIDGE_Z), (nx, 0, 0), 0.16, 0.22, 0.03, 'trim', sides=12)
    G.card((x + nx * 0.006, 2.2, RIDGE_Z), (0.34, 0.34), 'round_window', normal=(nx, 0, 0), mat='cards_lamp')

# ------------------------------------------------------------------ chimney (back left) + pots
B.rbox((0.8, 2.45, 0.8), (0.42, 1.2, 0.42), 'stone', r=0.04, segs=(2, 4, 2), wonk=0.012, taper=0.06, tint=(1, 1, 1))
B.rbox((0.8, 3.07, 0.8), (0.54, 0.08, 0.54), 'stone_dark', r=0.025, wonk=0.006)
for (px, pz, h) in ((0.72, 0.74, 0.17), (0.89, 0.88, 0.13)):
    B.lathe((px, 3.1, pz), [(0.06, 0), (0.065, h * 0.8), (0.075, h * 0.85), (0.075, h), (0.05, h)], 'clay', sides=8, close_bottom=False)
M.anchor('chimney', (0.8, 3.3, 0.8))

# ------------------------------------------------------------------ the lab on the roof: copper pipe into a glowing flask
B.cyl((2.3, 2.15, 0.6), (2.3, 3.08, 0.6), 0.025, 'copper', sides=6, uv='cylY', caps=False)
B.cyl((2.3, 3.08, 0.6), (1.86, 3.08, 0.62), 0.025, 'copper', sides=6, uv='cylY', caps=True)
for y in (2.4, 2.75):
    B.rbox((2.3, y, 0.6), (0.07, 0.03, 0.07), 'brass', r=0.01)
B.cyl((1.86, 3.08, 0.62), (1.86, 2.96, 0.64), 0.022, 'copper', sides=6, uv='cylY', caps=False)
for (dx, dz) in ((-0.1, -0.06), (0.1, -0.06), (0.0, 0.1)):  # an iron stand on the roof
    B.cyl((1.86 + dx, 1.64 + 0.64 + dz, 0.64 + dz), (1.86, 2.62, 0.64), 0.014, 'iron', sides=5, uv='cylY', caps=False)
G.lathe((1.86, 2.6, 0.64), [(0.02, 0), (0.12, 0.05), (0.15, 0.14), (0.12, 0.24), (0.05, 0.29), (0.04, 0.36)], 'flask', sides=10, close_bottom=True, close_top=True)
B.lathe((1.86, 2.95, 0.64), [(0.045, 0), (0.05, 0.03), (0.04, 0.05)], 'clay', sides=6, close_top=True)
M.anchor('flask', (1.9, 2.95, 0.7))

# ------------------------------------------------------------------ REYNARD board on the front slope
SW, SH = 2.66, 0.7
B.rbox((1.47, 2.76, 1.71), (SW + 0.08, SH + 0.08, 0.05), 'wood_deep', r=0.02, wonk=0.004, tint=(1, 1, 1))
B.card((1.47, 2.76, 1.737), (SW, SH), 'sign_reynard', mat='cards')
G.card((1.47, 2.76, 1.742), (SW, SH), 'sign_reynard_glow', mat='cards_lamp')
for x in (0.38, 2.56):
    B.rbox((x, 2.38, 1.66), (0.07, 0.42, 0.06), 'wood_deep', r=0.015, rot=(-8, 0, 0))

# ------------------------------------------------------------------ flag pole + flag (back slope)
B.cyl((1.2, 2.1, 0.5), (1.2, 3.5, 0.5), 0.022, 'trim', sides=6, uv='cylY', caps=True)
B.blob((1.2, 3.52, 0.5), 0.04, 'brass', seg=(6, 4), flat_bottom=False)
FL.card((1.72, 3.18, 0.5), (0.96, 0.48), 'flag', mat='cards', double=True)

# ------------------------------------------------------------------ front windows
def room_box(x0, x1, z_front, depth, y0, y1, card, axis='z'):
    """a little room behind a window: painted back wall + floor, ceiling and side walls (unlit, lit at night)"""
    zb = z_front - depth
    u0, v0, u1, v1 = pt.card_rect(card)
    du, dv = u1 - u0, v1 - v0

    def sub(a, b, c, d):  # a sub-rect of the card, fractions (left, bottom, right, top)
        return [(u0 + du * a, v0 + dv * b), (u0 + du * c, v0 + dv * b), (u0 + du * c, v0 + dv * d), (u0 + du * a, v0 + dv * d)]

    def P(x, y, z):
        return (x, y, z) if axis == 'z' else (z, y, -x)  # east wall: turned 90 degrees (x along -z)

    q = G.quad
    q([P(x0, y0, zb), P(x1, y0, zb), P(x1, y1, zb), P(x0, y1, zb)], 'cards_room', uv=sub(0, 0, 1, 1))  # back wall
    q([P(x0, y0, z_front), P(x1, y0, z_front), P(x1, y0, zb), P(x0, y0, zb)], 'cards_room', uv=sub(0.1, 0.02, 0.9, 0.12))  # floor
    q([P(x0, y1, zb), P(x1, y1, zb), P(x1, y1, z_front), P(x0, y1, z_front)], 'cards_room', uv=sub(0.1, 0.92, 0.9, 0.98))  # ceiling
    q([P(x0, y0, z_front), P(x0, y0, zb), P(x0, y1, zb), P(x0, y1, z_front)], 'cards_room', uv=sub(0.02, 0.15, 0.12, 0.85))  # left wall
    q([P(x1, y0, zb), P(x1, y0, z_front), P(x1, y1, z_front), P(x1, y1, zb)], 'cards_room', uv=sub(0.88, 0.15, 0.98, 0.85))  # right


def glass_panes(x0, x1, y0, y1, z):
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    for (a, b, c, d) in ((x0, xm, y0, ym), (xm, x1, y0, ym), (x0, xm, ym, y1), (xm, x1, ym, y1)):
        GL.quad([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], 'glass', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def shutters(a, b, y0, y1, z, axis='z', shut=False):
    """two board shutters either side of an opening (open, flat on the wall), battens + hinges"""
    w = 0.2
    leaves = [(a - w - 0.04, a - 0.04), (b + 0.04, b + w + 0.04)] if not shut else [(a, (a + b) / 2 - 0.005), ((a + b) / 2 + 0.005, b)]
    for (s0, s1) in leaves:
        cx, cy = (s0 + s1) / 2, (y0 + y1) / 2
        if axis == 'z':
            B.rbox((cx, cy, z), (s1 - s0, y1 - y0 + 0.02, 0.035), 'green', r=0.012, wonk=0.004, rot=(0, 0, rnd.uniform(-1.2, 1.2)))
            for yy in (y0 + 0.15, y1 - 0.15):
                B.rbox((cx, yy, z + 0.025), (s1 - s0 - 0.02, 0.05, 0.02), 'green', r=0.008, tint=(0.72, 0.74, 0.72))
        else:
            B.rbox((z, cy, cx), (0.035, y1 - y0 + 0.02, s1 - s0), 'green', r=0.012, wonk=0.004)
            for yy in (y0 + 0.15, y1 - 0.15):
                B.rbox((z + 0.025, yy, cx), (0.02, 0.05, s1 - s0 - 0.02), 'green', r=0.008, tint=(0.72, 0.74, 0.72))


def window_front(a, b, card, curtain, flowers):
    zf = 2.1
    # room behind, curtains just inside the glass, the glass
    room_box(a - 0.12, b + 0.12, 1.985, 0.42, 0.26, 1.62, card)
    G.card(((a + b) / 2, (WY0 + WY1) / 2, 1.975), (b - a + 0.04, WY1 - WY0 + 0.04), curtain, mat='cards_room')
    glass_panes(a, b, WY0, WY1, 2.004)
    # frame: jambs, sash cross, sill, head + drip cap
    for x in (a - 0.03, b + 0.03):
        B.rbox((x, (WY0 + WY1) / 2, zf + 0.01), (0.06, WY1 - WY0 + 0.04, 0.08), 'trim', r=0.015, wonk=0.003)
    B.rbox(((a + b) / 2, (WY0 + WY1) / 2, 2.02), (0.035, WY1 - WY0, 0.03), 'trim', r=0.008)
    B.rbox(((a + b) / 2, 0.9, 2.02), (b - a, 0.035, 0.03), 'trim', r=0.008)
    B.rbox(((a + b) / 2, WY0 - 0.03, zf + 0.04), (b - a + 0.22, 0.06, 0.14), 'trim', r=0.02, wonk=0.004)
    B.rbox(((a + b) / 2, WY1 + 0.04, zf + 0.02), (b - a + 0.16, 0.07, 0.08), 'trim_shade', r=0.015, wonk=0.003)
    B.rbox(((a + b) / 2, WY1 + 0.09, zf + 0.05), (b - a + 0.3, 0.035, 0.14), 'trim', r=0.012, wonk=0.004)
    shutters(a, b, WY0 - 0.01, WY1 + 0.01, zf + 0.03)
    # flower box on the plinth, planting crossing cards
    cx = (a + b) / 2
    B.rbox((cx, 0.3, zf + 0.12), (b - a + 0.18, 0.19, 0.2), 'wood_dark', r=0.02, segs=(2, 1, 1), wonk=0.006)
    B.rbox((cx, 0.395, zf + 0.12), (b - a + 0.12, 0.02, 0.14), 'soil', r=0.005)
    w, h = pt.card_size(flowers, 64)
    # two rows of planting, leaning back towards the camera so the blooms read from above
    B.card((cx + 0.02, 0.37 + h / 2 - 0.04, zf + 0.08), (b - a + 0.16, h * 0.95), 'flowers_b' if flowers == 'flowers_a' else 'flowers_a', normal=(0.2, 0.5, 1), double=True)
    B.card((cx, 0.38 + h / 2 - 0.05, zf + 0.15), (b - a + 0.22, h), flowers, normal=(0, 0.45, 1), double=True)
    B.blob((a - 0.05, 0.43, zf + 0.15), 0.06, 'leaf', squash=(1, 0.8, 1), seg=(6, 4))
    B.blob((b + 0.04, 0.43, zf + 0.13), 0.055, 'leaf_dark', squash=(1, 0.8, 1), seg=(6, 4))


for i, (a, b, card, curtain) in enumerate(WINS):
    window_front(a, b, card, curtain, 'flowers_a' if i == 0 else 'flowers_b')

# ------------------------------------------------------------------ the door, its frame, lanterns
x0, x1, y0, y1 = DOOR
dz = 1.955
pts = [(x0, y0, dz), (x1, y0, dz)] + [(x0 + (x1 - x0) * (0.5 + 0.5 * math.cos(math.pi * k / 6)), y1 - 0.08 + 0.08 * math.sin(math.pi * k / 6), dz) for k in range(7)]
# door slab with a hole for the window: two pieces (below + beside), simpler: the slab, then the window on top
B.poly(pts, 'red', thick=0.045, tint=(1, 1, 1))
# the door's window: hall card + glass + cream frame
G.quad([(1.42, 0.88, dz + 0.003), (1.58, 0.88, dz + 0.003), (1.58, 1.14, dz + 0.003), (1.42, 1.14, dz + 0.003)], 'cards_room', uv=pt.card_sub('room_hall', 0.1, 0.45, 0.9, 1.0))
GL.quad([(1.42, 0.88, dz + 0.006), (1.58, 0.88, dz + 0.006), (1.58, 1.14, dz + 0.006), (1.42, 1.14, dz + 0.006)], 'glass', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
for (cx, cy, w, h) in ((1.5, 0.865, 0.2, 0.03), (1.5, 1.155, 0.2, 0.03), (1.405, 1.01, 0.03, 0.3), (1.595, 1.01, 0.03, 0.3), (1.5, 1.01, 0.015, 0.26)):
    B.rbox((cx, cy, dz + 0.012), (w, h, 0.02), 'trim', r=0.006)
# strap hinges, knocker, knob
for y in (0.4, 1.05):
    B.rbox((x0 + 0.08, y, dz + 0.01), (0.15, 0.03, 0.015), 'iron', r=0.006)
B.blob((x1 - 0.06, 0.62, dz + 0.025), 0.022, 'brass', seg=(6, 4), flat_bottom=False)
# frame + hood
for x in (x0 - 0.035, x1 + 0.035):
    B.rbox((x, (y0 + y1) / 2 + 0.02, 2.095), (0.07, y1 - y0 + 0.05, 0.08), 'trim', r=0.015, wonk=0.003)
B.rbox(((x0 + x1) / 2, y1 + 0.05, 2.1), (x1 - x0 + 0.16, 0.08, 0.09), 'trim_shade', r=0.015)
B.rbox(((x0 + x1) / 2, y1 + 0.11, 2.13), (x1 - x0 + 0.26, 0.04, 0.16), 'trim', r=0.012, wonk=0.004)
for lx in (x0 - 0.17, x1 + 0.17):  # wall lanterns
    B.rbox((lx, 1.13, 2.14), (0.025, 0.025, 0.1), 'iron', r=0.006)
    B.rbox((lx, 1.11, 2.19), (0.1, 0.03, 0.1), 'iron', r=0.01, taper=0.4)
    G.rbox((lx, 1.02, 2.19), (0.07, 0.14, 0.07), 'lamp', r=0.01)
    B.rbox((lx, 0.94, 2.19), (0.085, 0.025, 0.085), 'iron', r=0.008)
M.anchor('door', (1.5, 0.75, 2.0))

# ------------------------------------------------------------------ porch: deck, step, posts, rails, gable roof
B.rbox((1.5, 0.12, 2.45), (1.04, 0.16, 0.74), 'wood_honey', r=0.02, segs=(3, 1, 2), wonk=0.006, uv_rot90=True)
B.rbox((1.5, 0.05, 2.86), (0.86, 0.1, 0.16), 'stone', r=0.03, wonk=0.01)
for px in (1.04, 1.96):
    B.rbox((px, 0.25, 2.76), (0.13, 0.1, 0.13), 'stone', r=0.02, wonk=0.006)
    B.rbox((px, 0.84, 2.76), (0.085, 1.12, 0.085), 'wood', r=0.02, segs=(1, 3, 1), wonk=0.006, tint=B.tint(0.05))
    B.rbox((px, 0.62, 2.43), (0.05, 0.05, 0.62), 'wood', r=0.012, wonk=0.004)
    for z in (2.2, 2.38, 2.56):
        B.rbox((px, 0.42, z), (0.03, 0.36, 0.03), 'wood', r=0.008, wonk=0.003)
    # bracket under the tie beam
    sx = 1 if px < 1.5 else -1
    B.rbox((px + sx * 0.08, 1.31, 2.76), (0.18, 0.04, 0.05), 'wood', r=0.01, rot=(0, 0, sx * 40))
B.rbox((1.5, 1.4, 2.76), (1.06, 0.08, 0.09), 'wood_dark', r=0.02, wonk=0.005)
for (x, z) in ((1.12, 2.24), (1.88, 2.24)):  # potted plants either side of the door
    B.lathe((x, 0.2, z), [(0.05, 0), (0.06, 0.09), (0.07, 0.1), (0.07, 0.12)], 'clay', sides=8, close_bottom=True)
    B.blob((x, 0.38, z), 0.085, 'leaf', squash=(1, 1.2, 1), seg=(7, 5))
    B.blob((x + 0.03, 0.47, z - 0.02), 0.05, 'leaf_dark', seg=(6, 4))
# porch roof (its own node: no shadow) — ridge along z at x 1.5
PR_EAVE, PR_RIDGE = 1.4, 1.93
PSL = math.sqrt(2) * (PR_RIDGE - PR_EAVE) + 0.07
for side in (1, -1):
    xc = 1.5 + side * (PR_RIDGE - PR_EAVE) / 2
    yc = (PR_RIDGE + PR_EAVE) / 2
    n = Vector((side, 1, 0)).normalized()
    c = Vector((xc, yc, 2.53)) - n * 0.04 + Vector((side * 0.02, 0.02, 0))
    PO.rbox(tuple(c), (PSL, 0.08, 0.86), 'shingles', r=0.03, segs=(2, 1, 2), wonk=0.005, uv_rot90=True,
            rot=(0, 0, -45) if side > 0 else (0, 180, 45), faces_mat={'ny': 'wood_dark'}, tint=(1, 1, 1), uv_off=(0.2 * side, 0.3))
PO.cyl((1.5, PR_RIDGE + 0.015, 2.1), (1.5, PR_RIDGE + 0.015, 2.98), 0.05, 'ridge', sides=7, rings=2, bend=-0.015, bend_dir=(0, 1, 0), tint=(1, 1, 1))
PO.poly([(1.0, 1.44, 2.795), (2.0, 1.44, 2.795), (1.5, PR_RIDGE - 0.04, 2.795)], 'cream', thick=0.03, tint=(1, 1, 1))
for side in (1, -1):  # bargeboards
    PO.rbox((1.5 + side * 0.27, 1.66, 2.83), (0.8, 0.09, 0.05), 'trim', r=0.015, rot=(0, 0, -45 * side), wonk=0.003)

# ------------------------------------------------------------------ east (lab) window
a, b = LAB
xf = 3.0
room_box(-(b + 0.12), -(a - 0.12), 2.985, 0.42, 0.26, 1.62, 'room_lab', axis='x')
for (p, q) in ((a, (a + b) / 2), ((a + b) / 2, b)):
    for (c0, c1) in ((WY0, 0.9), (0.9, WY1)):
        GL.quad([(2.996, c0, q), (2.996, c0, p), (2.996, c1, p), (2.996, c1, q)], 'glass', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
for z in (a - 0.03, b + 0.03):
    B.rbox((xf + 0.01, (WY0 + WY1) / 2, z), (0.08, WY1 - WY0 + 0.04, 0.06), 'trim', r=0.015)
B.rbox((2.98, (WY0 + WY1) / 2, (a + b) / 2), (0.03, WY1 - WY0, 0.035), 'trim', r=0.008)
B.rbox((2.98, 0.9, (a + b) / 2), (0.03, 0.035, b - a), 'trim', r=0.008)
B.rbox((xf + 0.04, WY0 - 0.03, (a + b) / 2), (0.14, 0.06, b - a + 0.22), 'trim', r=0.02)
B.rbox((xf + 0.04, WY1 + 0.06, (a + b) / 2), (0.12, 0.06, b - a + 0.26), 'trim_shade', r=0.015)
shutters(a, b, WY0 - 0.01, WY1 + 0.01, xf + 0.03, axis='x')

# ------------------------------------------------------------------ back: shuttered window (a heart lit at night), firewood
for (s0, s1) in ((1.8, 2.095), (2.105, 2.4)):
    B.rbox(((s0 + s1) / 2, (WY0 + WY1) / 2, 0.28), (s1 - s0, WY1 - WY0, 0.035), 'green', r=0.012, wonk=0.004)
    for yy in (WY0 + 0.15, WY1 - 0.15):
        B.rbox(((s0 + s1) / 2, yy, 0.255), (s1 - s0 - 0.02, 0.05, 0.02), 'green', r=0.008, tint=(0.72, 0.74, 0.72))
G.card((2.1, 0.95, 0.257), (0.24, 0.2), 'heart_window', normal=(0, 0, -1), mat='cards_lamp')
B.rbox((2.1, WY1 + 0.05, 0.27), (0.72, 0.06, 0.08), 'trim_shade', r=0.015)
B.rbox((2.1, WY0 - 0.04, 0.27), (0.68, 0.05, 0.1), 'trim', r=0.015)
for row, (n, y) in enumerate(((7, 0.055), (6, 0.15), (5, 0.245), (3, 0.34))):
    for k in range(n):
        x = 0.25 + (7 - n) * 0.05 + k * 0.1 + rnd.uniform(-0.01, 0.01)
        B.log((x, y, 0.02), (x + rnd.uniform(-0.01, 0.01), y, 0.26), 0.05 + rnd.uniform(-0.004, 0.004), ends='logend_a' if (k + row) % 2 else 'logend_b',
              sides=6, rings=1, bend=0.0, wonk=0.002, angle0=rnd.uniform(0, 1))

# ------------------------------------------------------------------ mailbox (front left) + FISH 4 SALE stand (front right)
B.rbox((0.0, 0.2, 2.78), (0.05, 0.42, 0.05), 'wood_dark', r=0.01, wonk=0.004)
B.rbox((0.0, 0.47, 2.78), (0.17, 0.14, 0.3), 'mailbox', r=0.06, segs=(1, 1, 2), wonk=0.004, uv_rot90=True)
B.rbox((-0.095, 0.53, 2.72), (0.012, 0.16, 0.025), 'iron', r=0.004)
B.rbox((-0.095, 0.6, 2.69), (0.012, 0.05, 0.07), 'brass', r=0.004)
for px in (2.33, 2.93):
    B.rbox((px, 0.32, 2.93), (0.06, 0.66, 0.06), 'wood_dark', r=0.012, wonk=0.005)
B.rbox((2.63, 0.64, 2.93), (0.7, 0.06, 0.06), 'wood_dark', r=0.012, wonk=0.004)

# ------------------------------------------------------------------ moss and a few organic touches
for (x, z, r) in ((1.95, 0.3, 0.08), (0.2, 0.28, 0.06), (2.7, 0.36, 0.07)):  # back slope only (in front they read as smudges)
    y = RIDGE_Y - abs(z - RIDGE_Z) + 0.035  # moss clumps on the shingles near the eaves
    B.blob((x, y, z), r, 'leaf', squash=(1.5, 0.4, 1.1), seg=(7, 4), tint=(1.05, 1.08, 0.8))

M.bake_opts = dict(ao_dist=0.6, ao_rays=26, ao_strength=0.55, base_dark=0.86, base_h=0.5, top_light=0.08)
out = os.path.join(pt.ROOT, 'src', 'assets', 'models', 'hut.glb')
M.export(out, blend=os.environ.get('PT_BLEND'))
