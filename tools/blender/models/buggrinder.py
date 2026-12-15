"""Bug Grinder 3000 (1x1, farmModels.buggrinder): a plank crate base, a teal riveted drum with brass
bands (front flat at z 0.2: the BUG GRINDER plate and the port window are the rig's decals), a
stepped steel funnel with a brass rim (the hazard decal sits on its front step), the zapper cage
hanging over the funnel from a copper lamp post and arm, an exhaust pipe at the back right, a copper
chute out of the front left down to the sack, gears on the front right.
Nodes ride the farm rig ([v34 resort] names):
  shaker (pivot 0, 0, 0)             everything that rattles while grinding
  gear4 (pivot 0.3, 0.64, 0.235)     the big brass gear + its crank (spins)
  gear2 (pivot 0.052, 0.826, 0.235)  the small one (spins the other way)
Kept voxel (keepVox): the glowing zapper tube + its halo, the status light, the steam puffs and
falling bites, the sack (fill) and its label, the decals.
    <bvenv python> tools/blender/models/buggrinder.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'buggrinder'
M, B, G, rnd = model(ID, seed=311)
S = M.obj('shaker', pivot=(0.0, 0.0, 0.0))
GB = M.obj('gear4', pivot=(0.3, 0.64, 0.235))
GS = M.obj('gear2', pivot=(0.052, 0.826, 0.235))
TEAL = (0.62, 1.0, 0.92)
oct8 = dict(sides=8, phase=22.5)


def cog(N, c, r, z0, z1, teeth, mat, tint, hub='iron', turn=0.0):
    """a chunky gear facing +z: an octagon disc (flat radius r), square teeth standing off the rim, a hub"""
    x, y = c
    R = r / math.cos(math.pi / 8)
    prof = [(math.cos(math.radians(22.5 + 45 * k)) * R, math.sin(math.radians(22.5 + 45 * k)) * R) for k in range(8)]
    N.prism((x, y, z0), (x, y, z1), prof, mat, tint=tint)
    th = r * 0.32
    for k in range(teeth):
        a = 2 * math.pi * k / teeth + math.radians(turn)
        N.box((x + math.cos(a) * (r + th / 2 - 0.004), y + math.sin(a) * (r + th / 2 - 0.004), (z0 + z1) / 2),
              (th, r * 0.42, (z1 - z0) * 0.9), mat, rot=(0, 0, math.degrees(a)), tint=tint, drop=('nz',))
    N.box((x, y, z1 + 0.01), (r * 0.45, r * 0.45, 0.02), hub, rot=(0, 0, 45), drop=('nz',))


# ------------------------------------------------------------------ crate base (y 0..0.2), dark corner posts
S.box((0.0, 0.1, -0.05), (0.76, 0.2, 0.46), 'rs_boards', drop=('ny', 'py'), tint=(1.0, 0.85, 0.68))
for (x, z) in ((-0.36, -0.26), (0.36, -0.26), (-0.36, 0.16), (0.36, 0.16)):
    S.box((x, 0.1, z), (0.09, 0.2, 0.09), 'wood_dark', drop=('ny',), tint=(0.75, 0.6, 0.5))
S.box((0.0, 0.19, 0.166), (0.64, 0.02, 0.07), 'wood', drop=('ny', 'nz'), tint=(0.8, 0.62, 0.48))

# ------------------------------------------------------------------ the drum: stepped corners (the voxel notches), brass bands, rivets
for (y0, y1, mat, t) in ((0.2, 0.3, 'brass', (1.0, 0.92, 0.8)), (0.3, 0.7, 'rs_tealb', TEAL), (0.7, 0.8, 'brass', (1.0, 0.92, 0.8))):
    h = y1 - y0
    S.box((0.0, (y0 + y1) / 2, -0.05), (0.6, h, 0.5), mat, drop=('ny', 'py') if y1 < 0.8 else ('ny',), tint=t)  # front at z 0.2
    S.box((0.0, (y0 + y1) / 2, -0.05), (0.8, h, 0.3), mat, drop=('ny', 'py') if y1 < 0.8 else ('ny',), tint=t)  # sides at x 0.4
for (x, z) in ((0.24, 0.203), (0.36, 0.11), (-0.36, 0.11), (0.403, -0.05), (-0.403, -0.05), (0.403, -0.15), (-0.403, -0.15)):
    for y in (0.25, 0.75):
        if not (y == 0.25 and x < 0.2 and z > 0.2):
            sx, sz = (0.006, 0.03) if abs(x) > 0.4 else (0.03, 0.006)
            S.box((x, y, z), (sx, 0.03, sz), 'brass', tint=(1.3, 1.2, 0.85))
S.box((0.0, 0.455, 0.202), (0.58, 0.012, 0.004), 'rs_teal_d', drop=('nz',))  # panel seam (between the plate and the port)
for x in (-0.402, 0.402):
    S.box((x, 0.5, -0.05), (0.004, 0.012, 0.28), 'rs_teal_d')
S.box((0.25, 0.6, 0.25), (0.1, 0.2, 0.1), 'iron', tint=(1.15, 1.15, 1.25))  # the gears' axle bracket

# ------------------------------------------------------------------ stepped steel funnel, brass rim, dark throat
FC = (0.0, 0.0, -0.05)
for (y0, y1, rf, top) in ((0.8, 0.9, 0.17, True), (0.9, 1.0, 0.25, True), (1.0, 1.1, 0.33, False)):  # tiers: their caps are the steps
    S.lathe((FC[0], y0, FC[2]), [(rf / 0.924, 0), (rf / 0.924, y1 - y0)], 'chrome', tint=(0.9, 0.93, 0.98), close_top=top, **oct8)
S.lathe((FC[0], 1.1, FC[2]), [(0.39, 0), (0.39, 0.1), (0.3, 0.1), (0.27, 0.0)], 'brass', tint=(1.1, 1.0, 0.8), **oct8)  # rim
S.lathe((FC[0], 0.93, FC[2]), [(0.17, 0.0), (0.27, 0.17)], 'chrome', tint=(0.55, 0.58, 0.62), **oct8)  # inner wall
oct_prism(S, (FC[0], 0.925, FC[2]), (FC[0], 0.935, FC[2]), 0.16, 'soot')  # the throat
for (x, z) in ((-0.07, -0.02), (0.06, -0.1)):
    S.box((x, 0.94, z), (0.03, 0.02, 0.03), 'leaf_dark', tint=(0.6, 0.7, 0.4))
# exhaust pipe at the back right
S.box((0.35, 1.05, -0.25), (0.09, 0.5, 0.09), 'iron', drop=('ny',), tint=(1.3, 1.3, 1.4))
S.box((0.35, 1.32, -0.25), (0.12, 0.04, 0.12), 'iron', tint=(1.6, 1.6, 1.7))

# ------------------------------------------------------------------ lamp post, arm, zapper cage (the voxel tube glows inside it)
S.box((-0.45, 0.05, -0.15), (0.24, 0.1, 0.24), 'iron', drop=('ny',), tint=(1.1, 1.1, 1.2))
S.box((-0.45, 0.88, -0.15), (0.08, 1.56, 0.08), 'copper', drop=('ny',), tint=(1.05, 0.95, 0.9))
for y in (0.45, 0.85, 1.25):
    S.box((-0.45, y, -0.15), (0.1, 0.04, 0.1), 'brass', tint=(0.9, 0.8, 0.6))
S.box((-0.22, 1.65, -0.15), (0.56, 0.08, 0.08), 'copper', tint=(1.1, 1.0, 0.92))
S.beam((-0.41, 1.45, -0.15), (-0.3, 1.62, -0.15), 0.035, 0.035, 'copper', bev=0.0, tint=(0.85, 0.75, 0.7))
S.box((-0.025, 1.6, -0.075), (0.03, 0.1, 0.03), 'iron', tint=(1.3, 1.3, 1.4))  # chain to the cage
S.box((0.0, 1.125, -0.05), (0.3, 0.05, 0.3), 'iron', tint=(1.5, 1.5, 1.6))  # the tray
S.box((0.0, 1.126, -0.05), (0.32, 0.04, 0.32), 'brass', drop=('py', 'ny'), tint=(0.9, 0.8, 0.6))
for (x, z) in ((-0.06, 0.04), (0.06, -0.13), (0.07, 0.04)):  # fried bugs on the tray
    S.box((x, 1.157, z), (0.03, 0.015, 0.03), 'soot')
S.box((0.0, 1.525, -0.05), (0.32, 0.05, 0.32), 'brass', tint=(1.05, 0.95, 0.72))  # top rim + cap
for (x, z) in ((-0.135, 0.085), (0.135, 0.085), (-0.135, -0.185), (0.135, -0.185)):
    S.box((x, 1.325, z), (0.03, 0.35, 0.03), 'iron', drop=('ny', 'py'), tint=(1.2, 1.2, 1.3))
S.box((-0.025, 1.325, 0.085), (0.02, 0.35, 0.02), 'iron', drop=('ny', 'py'), tint=(1.6, 1.6, 1.7))  # middle bar, front

# ------------------------------------------------------------------ the chute out of the drum's front left, its collar
S.box((-0.35, 0.575, 0.18), (0.15, 0.15, 0.05), 'brass', tint=(0.85, 0.72, 0.5))
S.beam((-0.35, 0.5, 0.2), (-0.35, 0.36, 0.44), 0.1, 0.03, 'copper', bev=0.0, tint=(1.15, 1.0, 0.9))
for s in (-1, 1):
    S.beam((-0.35 + s * 0.055, 0.53, 0.2), (-0.35 + s * 0.055, 0.39, 0.44), 0.02, 0.05, 'copper', bev=0.0, tint=(0.8, 0.65, 0.55))

# ------------------------------------------------------------------ gears (ride the rig's gear groups) + the crank on the big one
cog(GB, (0.3, 0.64), 0.17, 0.235, 0.285, 9, 'brass', (1.1, 1.0, 0.8), hub='iron')
GB.box((0.375, 0.64, 0.31), (0.2, 0.04, 0.04), 'iron', tint=(1.2, 1.2, 1.3))
GB.box((0.45, 0.64, 0.41), (0.045, 0.045, 0.16), 'wood', tint=(0.9, 0.62, 0.42))
cog(GS, (0.052, 0.826), 0.085, 0.235, 0.285, 6, 'brass', (0.85, 0.72, 0.5), hub='brass', turn=15)

# ------------------------------------------------------------------ grass, dropped bites
tufts(B, [(0.45, 0.42), (-0.47, -0.45), (0.47, -0.46), (0.05, 0.46)], s=0.85)
for (x, z) in ((-0.15, 0.45), (0.1, 0.4), (-0.05, 0.3)):
    B.box((x, 0.012, z), (0.04, 0.025, 0.04), 'leaf_dark', drop=('ny',), tint=(0.7, 0.75, 0.45))

finish(M, ID, 20)
