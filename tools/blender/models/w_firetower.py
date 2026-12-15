"""The Fire Watch Tower (map landmark 2 x 2, landmarkModels.js firetower(); Hoot's home): four timber legs
leaning in on concrete footings, braces and X braces every level, a ladder up the front with a safety
cage, a catwalk deck with a railing, a green-trimmed lookout cabin with a band of lit windows, a stepped
red hip roof, an anemometer mast with a red beacon (the cups spin: part0), the Canadian flag on the back-
right corner (waves: part1), a fire-danger sign, a blue water barrel and a supply crate.

Voxel landmark space (cell centre = v * 0.1): legs from +-0.8 at the ground to +-0.4 at 7.8; deck 7.9..8.0
(x / z -0.95..0.85); cabin -0.65..0.55, 8.0..9.1; roof to 9.6; mast to 10.2. Hooked in world.js.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402
import blocky as bk  # noqa: E402

pt.MATS.setdefault('timber', ('wood', 'lit', 0xb88a5c))
pt.MATS.setdefault('trim_green', ('boards', 'lit', 0x3a6a4a))

ID = 'w_firetower'
BUDGET_KB = 65

M = pt.Model(ID, seed=13)
B = M.obj('body')
G = M.obj('glow', cast=False)
GL = M.obj('glass', cast=False)
P0 = M.obj('part0', pivot=(-0.1, 10.05, -0.1))  # anemometer cups (spin round y)
P1 = M.obj('part1', pivot=(0.7, 9.9, -0.9))  # the flag (waves)
rnd = M.rng

H = 7.8
XC = -0.05  # the tower's centre line (the voxel legs are a cell off centre)
def leg_at(y, s):  # noqa: E302
    return XC + s * (0.82 - 0.4 * y / H)


# ------------------------------------------------------------------ footings, the four legs (leaning in), braces, X braces
for sx in (-1, 1):
    for sz in (-1, 1):
        B.blk((leg_at(0, sx), 0.08, leg_at(0, sz)), (0.36, 0.16, 0.36), 'concrete', bev=0.03, drop=('ny',), tint=B.tint(0.05))
        B.beam((leg_at(0, sx), 0.1, leg_at(0, sz)), (leg_at(H, sx), H, leg_at(H, sz)), 0.17, mat='timber', bev=0.025, tint=B.tint(0.05))
        for y in (1.3, 3.9, 6.5):  # bolt plates
            B.box((leg_at(y, sx), y, leg_at(y, sz)), (0.21, 0.08, 0.21), 'iron', drop=())
LEVELS = [1.3, 2.6, 3.9, 5.2, 6.5, H]
prev = 0.1
for y in LEVELS:
    for s in (-1, 1):
        a, b = leg_at(y, -1), leg_at(y, 1)
        B.beam((a, y, leg_at(y, s)), (b, y, leg_at(y, s)), 0.1, mat='timber', bev=0.015, drop=('bottom',), tint=B.tint(0.05))
        B.beam((leg_at(y, s), y - 0.001, a), (leg_at(y, s), y - 0.001, b), 0.1, mat='timber', bev=0.015, drop=('bottom',), tint=B.tint(0.05))
    for s in (-1, 1):  # X braces on all four faces
        for (u0, u1) in ((-1, 1), (1, -1)):
            B.beam((leg_at(prev, u0), prev, leg_at(prev, s)), (leg_at(y, u1), y, leg_at(y, s)), 0.06, mat='wood_dark', bev=0.0)
            B.beam((leg_at(prev, s), prev, leg_at(prev, u0)), (leg_at(y, s), y, leg_at(y, u1)), 0.06, mat='wood_dark', bev=0.0)
    prev = y

# ------------------------------------------------------------------ the ladder up the front face, a safety cage up high
def front_z(y):  # noqa: E302
    return leg_at(y, 1) + 0.12


for x in (-0.25, 0.15):
    B.beam((x, 0.0, front_z(0) + 0.05), (x, H + 0.1, front_z(H)), 0.045, mat='iron_light', bev=0.0)
y = 0.25
while y < H:
    z = front_z(y) + 0.05 * (1 - y / H)
    B.box((-0.05, y, z), (0.4, 0.03, 0.03), 'iron')
    y += 0.28
y = 2.4
while y < H:
    z = front_z(y)
    B.box((-0.05, y, z + 0.32), (0.56, 0.035, 0.035), 'iron_light')
    for x in (-0.33, 0.23):
        B.box((x, y, z + 0.16), (0.035, 0.035, 0.32), 'iron_light')
    y += 0.65
for x in (-0.33, 0.23, -0.05):
    B.beam((x, 2.4, front_z(2.4) + 0.32), (x, H, front_z(H) + 0.32), 0.03, mat='iron_light', bev=0.0)

# ------------------------------------------------------------------ the catwalk deck and railing
D0, D1, DZ0, DZ1 = -0.95, 0.85, -0.95, 0.85
for i in range(8):
    x0 = D0 + (D1 - D0) * i / 8
    B.blk((x0 + (D1 - D0) / 16, 7.95, (DZ0 + DZ1) / 2), ((D1 - D0) / 8 - 0.008, 0.08, DZ1 - DZ0), 'wood_honey', bev=0.01, axis='z',
          tint=B.tint(0.06))
for z in (-0.9, -0.4, 0.3, 0.8):
    B.box((XC, 7.86, z), (1.8, 0.08, 0.06), 'wood_deep', drop=('py',))
for (p0, p1) in (((D0, DZ1), (D1, DZ1)), ((D0, DZ0), (D1, DZ0)), ((D0, DZ0), (D0, DZ1)), ((D1, DZ0), (D1, DZ1))):
    B.beam((p0[0], 8.38, p0[1]), (p1[0], 8.38, p1[1]), 0.06, mat='wood_deep', bev=0.01, sag=0.01)
    for k in range(5):
        t = k / 4
        x, z = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        if p0[1] == DZ1 and p1[1] == DZ1 and -0.3 < x < 0.2:
            continue  # the ladder hatch
        B.box((x, 8.18, z), (0.05, 0.38, 0.05), 'wood_deep', drop=('ny',))

# ------------------------------------------------------------------ the lookout cabin: siding, a band of lit windows, green trim
C0, W0, W1, C1 = 8.0, 8.42, 8.88, 9.1
X0, X1, Z0, Z1 = -0.65, 0.55, -0.65, 0.55
B.blk(((X0 + X1) / 2, (C0 + W0) / 2, (Z0 + Z1) / 2), (X1 - X0, W0 - C0, Z1 - Z0), 'wood', bev=0.02, drop=('ny',), uv_rot90=True,
      tint=B.tint(0.04))
B.blk(((X0 + X1) / 2, (W1 + C1) / 2, (Z0 + Z1) / 2), (X1 - X0, C1 - W1, Z1 - Z0), 'wood', bev=0.02, uv_rot90=True, tint=B.tint(0.04))
B.box(((X0 + X1) / 2, (W0 + W1) / 2, (Z0 + Z1) / 2), (X1 - X0 - 0.12, W1 - W0, Z1 - Z0 - 0.12), 'wood_deep', drop=('ny', 'py'))
for (side, at, a0, a1) in (('front', Z1, X0, X1), ('back', Z0, X0, X1), ('east', X1, Z0, Z1), ('west', X0, Z0, Z1)):
    F = bk.Face(side, at)
    for k in range(3):
        ua, ub = a0 + (a1 - a0) * k / 3 + 0.03, a0 + (a1 - a0) * (k + 1) / 3 - 0.03
        if side == 'front' and k == 0:
            continue  # the door
        G.card(tuple(F.p((ua + ub) / 2, (W0 + W1) / 2, -0.055)), (ub - ua, W1 - W0), 'room_lab' if k == 1 else 'room_hall',
               normal=tuple(F.N), mat='cards_room')
        GL.quad([tuple(F.p(ua, W0, -0.03)), tuple(F.p(ub, W0, -0.03)), tuple(F.p(ub, W1, -0.03)), tuple(F.p(ua, W1, -0.03))], 'glass',
                uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    for k in range(4):
        bk._box(B, F, a0 + (a1 - a0) * k / 3, (W0 + W1) / 2, 0.0, 0.06, W1 - W0, 0.06, 'trim_green', drop=('nz',))
    for v in (W0 - 0.02, W1 + 0.02):
        bk._blk(B, F, (a0 + a1) / 2, v, 0.01, a1 - a0 + 0.06, 0.06, 0.08, 'trim_green', bev=0.012, drop=('nz',))
front = bk.Face('front', Z1)
for i in range(2):  # the door (front left)
    bk._blk(B, front, -0.5 + i * 0.13, (C0 + W1) / 2, 0.01, 0.12, W1 - C0, 0.04, 'trim_green', bev=0.01, axis='y', drop=('nz',), tint=B.tint(0.05))
bk._box(B, front, -0.35, 8.45, 0.035, 0.03, 0.03, 0.03, 'brass')
G.box((XC, C1 - 0.08, XC), (0.1, 0.06, 0.1), 'lamp')  # the ceiling lamp

# ------------------------------------------------------------------ the stepped red hip roof
for k, (a, b, h) in enumerate(((-0.85, 0.75, 0.12), (-0.72, 0.62, 0.12), (-0.52, 0.42, 0.12), (-0.32, 0.22, 0.1), (-0.14, 0.04, 0.1))):
    y = 9.1 + sum(hh for (_, _, hh) in ((-0.85, 0.75, 0.12), (-0.72, 0.62, 0.12), (-0.52, 0.42, 0.12), (-0.32, 0.22, 0.1))[:k])
    B.blk(((a + b) / 2, y + h / 2, (a + b) / 2), (b - a, h, b - a), 'shingles', bev=0.03, tint=B.tint(0.05), wonk=0.005)
B.box((XC, 9.1, XC), (1.62, 0.04, 1.62), 'red', drop=('py',))  # the eave fascia

# ------------------------------------------------------------------ the anemometer mast, beacon and spinning cups (part0)
B.blk((-0.1, 9.9, -0.1), (0.05, 0.62, 0.05), 'iron', bev=0.0, axis='y', drop=('ny',))
G.box((-0.1, 10.24, -0.1), (0.08, 0.08, 0.08), 'glow_red')
P0.box((-0.1, 10.05, -0.1), (0.06, 0.06, 0.06), 'chrome')
for (dx, dz, ox, oz) in ((1, 0, 0, 1), (-1, 0, 0, -1), (0, 1, -1, 0), (0, -1, 1, 0)):
    P0.box((-0.1 + dx * 0.15, 10.05, -0.1 + dz * 0.15), (0.3 if dx else 0.025, 0.025, 0.025 if dx else 0.3), 'chrome')
    P0.blk((-0.1 + dx * 0.3 + ox * 0.04, 10.05, -0.1 + dz * 0.3 + oz * 0.04), (0.08, 0.08, 0.08), 'red', bev=0.015)

# ------------------------------------------------------------------ the flag pole and the Canadian flag (part1 waves)
B.blk((0.7, 9.0, -0.9), (0.04, 2.0, 0.04), 'chrome', bev=0.0, axis='y')
B.box((0.7, 10.02, -0.9), (0.07, 0.07, 0.07), 'brass')
fm = pt.sheet_mat('cards', 'world_flag_ca')
P1.quad([(0.68, 9.62, -0.9), (0.2, 9.6, -0.84), (0.2, 10.2, -0.84), (0.68, 10.2, -0.9)], fm, uv=pt.card_sub('world_flag_ca', 0, 0, 0.5, 1),
        double=True)
P1.quad([(0.2, 9.6, -0.84), (-0.3, 9.56, -0.92), (-0.3, 10.16, -0.92), (0.2, 10.2, -0.84)], fm, uv=pt.card_sub('world_flag_ca', 0.5, 0, 1, 1),
        double=True)

# ------------------------------------------------------------------ the fire-danger sign, barrel, crate, tufts
for x in (0.2, 0.6):
    B.blk((x, 0.35, 0.42), (0.05, 0.7, 0.05), 'wood_deep', bev=0.0, axis='y', drop=('ny',))
for k, col in enumerate(('green', 'paint_blue', 'hazard_y', 'clay', 'red')):
    B.box((0.16 + k * 0.08, 0.55, 0.465), (0.08, 0.2, 0.03), col, drop=('nz',))
B.blk((0.4, 0.7, 0.46), (0.5, 0.08, 0.04), 'cream', bev=0.01)
B.blk((0.4, 0.44, 0.455), (0.52, 0.05, 0.05), 'wood', bev=0.0)
B.box((0.48, 0.52, 0.49), (0.025, 0.16, 0.02), 'ink', rot=(0, 0, 25))
wk.octy(B, (-0.6, 0.0, -0.6), 0.17, 0.42, 'blue_steel', uv='cylY90')
B.box((-0.6, 0.15, -0.6), (0.36, 0.03, 0.36), 'iron', drop=('ny', 'py'))
B.box((-0.6, 0.31, -0.6), (0.36, 0.03, 0.36), 'iron', drop=('ny', 'py'))
B.blk((-0.6, 0.15, 0.3), (0.3, 0.3, 0.3), 'wood_honey', bev=0.02, drop=('ny',), tint=B.tint(0.05))
B.box((-0.6, 0.15, 0.455), (0.3, 0.04, 0.02), 'wood_deep', drop=('nz',))
wk.tufts(B, [(-0.95, 0.9), (0.95, 0.9), (0.95, -0.9), (-0.95, -0.2), (0.3, -0.95), (0.9, 0.2)], s=0.9)

M.bake_opts = dict(ao_dist=0.4, ao_rays=20, ao_strength=0.45, base_dark=0.88, base_h=0.3, top_light=0.06)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
