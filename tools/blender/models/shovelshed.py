"""Shovel Shed (shovelshed, 1 x 1, facility), detail level 2, three skins (tools/blender/STYLE.md "Detail level 2",
"Skins", "Ambient life"). [v34 skins]

A lean-to tool shed on the left (a pegboard of tools and a door on its front, a wall lantern, a stovepipe that
smokes, a hanging TOOLS sign on two posts over its high back edge, a weathervane), a grindstone at the back right
that turns by day, a workbench with an anvil at the front right where the shed's beaver ('@vendor', no staff
job here) hammers, sweeps and tidies; the star: the big shovel stuck upright in a fresh dirt pile out front, a
seedling where the last hole was filled in, a watering can.

    classic  honey plank walls, dark corner posts, a Z-braced door; shingle roof in the voxel's three colours
             (seed variants red / green / blue), a cream fascia, gutter and downpipe; clay pots, a seed sack
    forest   bark walls (M.skin retex), a log-course front, a bark-slab door, a mossy roof with leaves and
             toadstools, a log-slice sign on twig posts, toadstools, ferns and pinecones at its feet
    berry    plum walls (M.skin tint) with cream trim, a cream door with a heart, pink shingles, bunting that
             flaps, a strawberry sign, berry baskets
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

pt.TEX.setdefault('world_shingles_pink', (128, 128, 80))  # (the world kit's pink shingles)
pt.MATS.setdefault('rs_shingle_pink', ('world_shingles_pink', 'lit', 0xffffff))

ID = 'shovelshed'
M, B, G, rnd = model(ID, seed=191)
X0, X1, Z0, Z1 = -0.48, 0.08, -0.48, -0.17  # the shed
XC, ZC = (X0 + X1) / 2, (Z0 + Z1) / 2
YG = 0.06  # its floor
YF, YK = 1.06, 0.8  # wall tops: front (high: the tall front shows, the roof slopes away), back
RF, RB = Z1 + 0.1, Z0 - 0.05  # roof edges (front overhang, back)


def ry(z):
    """roof top surface height at z (a straight lean-to slope)"""
    return YK + (z - Z0) * (YF - YK) / (Z1 - Z0) + 0.03


SLOPE = -math.degrees(math.atan2(ry(RF) - ry(RB), RF - RB))
SL = math.hypot(RF - RB, ry(RF) - ry(RB))


def face(G, P, mat, n, tint=None):
    """a one-sided quad from 4 points, wound to face n"""
    v1 = [P[1][k] - P[0][k] for k in range(3)]
    v2 = [P[2][k] - P[0][k] for k in range(3)]
    c = (v1[1] * v2[2] - v1[2] * v2[1], v1[2] * v2[0] - v1[0] * v2[2], v1[0] * v2[1] - v1[1] * v2[0])
    G.quad(P if sum(c[k] * n[k] for k in range(3)) > 0 else P[::-1], mat, tint=tint or G.tint(0.06))


def bump(G, c, s, mat, tint=None):
    x, y, z = c
    G.box((x, y, z), (s, s * 0.7, s), mat, drop=('ny',), tint=tint)
    G.box((x, y + s * 0.45, z), (s * 0.62, s * 0.3, s * 0.62), mat, drop=('ny',), tint=tint)


# ====================================================================== shared
# stone floor slab, the side and back walls ('rs_boards' only here and on the fronts: M.skin swaps it per skin)
B.blk((XC, YG / 2, ZC), (X1 - X0 + 0.06, YG, Z1 - Z0 + 0.06), 'stone', bev=0.015, drop=('ny',), wonk=0.006)
B.box((XC, (YG + YK) / 2, Z0 + 0.02), (X1 - X0, YK - YG, 0.04), 'rs_boards', drop=('ny',), tint=(0.9, 0.9, 0.9), uv_rot90=True)
for x, s in ((X0 + 0.02, -1), (X1 - 0.02, 1)):
    pts = [(x, YG, Z1 - 0.02), (x, YG, Z0 + 0.04), (x, YK, Z0 + 0.04), (x, YF, Z1 - 0.02)]
    B.poly(pts if s > 0 else pts[::-1], 'rs_boards', tint=(0.86, 0.86, 0.86), thick=0.04, normal=(s, 0, 0))
# pegboard (left of the door) in a dark frame, a shelf of paint tins under it, a hand saw and a hammer on hooks
PX, PY, PW, PH = -0.29, 0.43, 0.26, 0.18
B.box((PX, PY, Z1 + 0.006), (PW + 0.03, PH + 0.03, 0.012), 'wood_dark', drop=('nz',))
B.card((PX, PY, Z1 + 0.0125), (PW, PH), 'resort_pegboard')
B.box((PX, PY - PH / 2 - 0.04, Z1 + 0.03), (PW + 0.02, 0.016, 0.06), 'wood_dark', drop=('nz',))
for k, (dx, col) in enumerate(((-0.08, 'rs_redc'), (-0.03, 'rs_blue'), (0.07, 'rs_yellow'))):
    oct_prism(B, (PX + dx, PY - PH / 2 - 0.032, Z1 + 0.03), (PX + dx, PY - PH / 2 + 0.01 - k * 0.006, Z1 + 0.03), 0.018, col)
B.poly([(PX + 0.04, PY + 0.06, Z1 + 0.02), (PX + 0.12, PY + 0.05, Z1 + 0.02), (PX + 0.12, PY - 0.02, Z1 + 0.02)], 'chrome', thick=0.004, normal=(0, 0, 1))
B.box((PX + 0.025, PY + 0.06, Z1 + 0.022), (0.03, 0.035, 0.012), 'wood_honey')
B.box((PX - 0.07, PY - 0.01, Z1 + 0.022), (0.012, 0.09, 0.012), 'wood_honey', rot=(0, 0, 8))
B.box((PX - 0.064, PY + 0.04, Z1 + 0.026), (0.045, 0.022, 0.02), 'iron', rot=(0, 0, 8), tint=(1.2, 1.2, 1.25))
# wall lantern by the door: an iron bracket, a glass box; the flame inside shows (flickers) at night
LX, LY, LZ = X1 - 0.03, 0.66, Z1 + 0.07
B.box((LX, LY + 0.08, Z1 + 0.035), (0.012, 0.012, 0.07), 'iron', drop=('nz',))
B.box((LX, LY + 0.06, LZ), (0.004, 0.035, 0.004), 'iron')
B.box((LX, LY + 0.04, LZ), (0.06, 0.012, 0.06), 'soot', drop=('ny',))
B.box((LX, LY - 0.045, LZ), (0.054, 0.012, 0.054), 'soot')
glass_box(B, (LX, LY, LZ), (0.046, 0.07, 0.046), top=False)
FL = M.obj('flame@flicker:spd=4:amp=0.15', pivot=(LX, LY - 0.02, LZ), cast=False)
FL.box((LX, LY - 0.012, LZ), (0.016, 0.03, 0.016), 'rs_flame')
# stovepipe through the roof (front left) with a rain cap; smoke curls up while the shed is built
SPX, SPZ = X0 + 0.08, Z0 + 0.08
oct_prism(B, (SPX, ry(SPZ) - 0.02, SPZ), (SPX, 1.16, SPZ), 0.028, 'soot', tint=(1.1, 1.1, 1.15))
B.box((SPX, ry(SPZ) + 0.005, SPZ), (0.09, 0.02, 0.09), 'iron', drop=('ny',))
CAP = M.obj('pipecap@smoke:y=0.06:n=3:scale=0.42:rise=0.55:drift=0.16', pivot=(SPX, 1.19, SPZ))
CAP.box((SPX, 1.2, SPZ), (0.1, 0.018, 0.1), 'soot')
for dx in (-0.025, 0.025):
    CAP.box((SPX + dx, 1.175, SPZ), (0.008, 0.03, 0.008), 'iron')
# the sign hangs on two chains from the eave over the pegboard (the board is per skin, it swings a little);
# a four-pane transom window over the door
SGX, SGY, SGZ = PX, ry(Z1) - 0.03, Z1 + 0.04
B.box((-0.02, 0.76, Z1 + 0.005), (0.15, 0.13, 0.012), 'rs_creamt', drop=('nz',))
glass_box(B, (-0.02, 0.76, Z1 + 0.012), (0.12, 0.1, 0.004), top=False)
B.box((-0.02, 0.76, Z1 + 0.016), (0.012, 0.1, 0.006), 'rs_creamt', drop=('nz',))
B.box((-0.02, 0.76, Z1 + 0.016), (0.12, 0.012, 0.006), 'rs_creamt', drop=('nz',))
B.box((-0.02, 0.7, Z1 + 0.025), (0.16, 0.016, 0.04), 'rs_creamt', drop=('ny',))
# weathervane on the front right corner of the roof: an arrow with a shovel for a tail, N-S-E-W arms (turns with the wind)
VX, VZ = X1 - 0.03, Z1 - 0.02
VY = 1.4
B.box((VX, (ry(VZ) + VY) / 2, VZ), (0.014, VY - ry(VZ), 0.014), 'iron')
for a in (0, 90):
    B.box((VX, VY - 0.07, VZ), (0.12, 0.008, 0.008), 'iron', rot=(0, a, 0))
B.box((VX, VY - 0.07, VZ), (0.024, 0.024, 0.024), 'brass')
V = M.obj('vane@sway:axis=y:amp=0.6:spd=0.07', pivot=(VX, VY, VZ))
V.box((VX, VY, VZ), (0.2, 0.01, 0.01), 'iron')
V.poly([(VX + 0.1, VY, VZ), (VX + 0.06, VY + 0.025, VZ), (VX + 0.06, VY - 0.025, VZ)], 'brass', thick=0.008, normal=(0, 0, 1))
V.box((VX - 0.1, VY, VZ), (0.05, 0.06, 0.008), 'brass')
V.box((VX - 0.07, VY, VZ), (0.02, 0.014, 0.008), 'brass')
# ---- the grindstone (right, beside the shed): a stone wheel facing out on an axle through two posts, a crank, a
# water trough under it; it turns by day. The shed's beaver ('@vendor', no staff job here) works BEHIND it, facing
# out (so the beaver never hides the shed): hammers a blade on the frame, sweeps, tidies
GX, GY, GZ, GR = 0.3, 0.27, -0.02, 0.12
for z in (GZ - 0.05, GZ + 0.05):
    B.beam((GX - 0.09, 0.0, z), (GX, GY + 0.01, z), 0.03, 0.03, 'wood', bev=0.0, tint=(0.85, 0.65, 0.48))
    B.beam((GX + 0.09, 0.0, z), (GX, GY + 0.01, z), 0.03, 0.03, 'wood', bev=0.0, tint=(0.8, 0.6, 0.45))
B.box((GX, 0.06, GZ), (0.22, 0.08, 0.08), 'wood', drop=('ny',), tint=(0.75, 0.55, 0.4))
B.quad([(GX - 0.1, 0.098, GZ + 0.035), (GX + 0.1, 0.098, GZ + 0.035), (GX + 0.1, 0.098, GZ - 0.035), (GX - 0.1, 0.098, GZ - 0.035)], 'water')
B.box((GX + 0.13, 0.2, GZ - 0.02), (0.08, 0.018, 0.1), 'wood_honey', drop=('ny',))  # the tool rest, a blade on it
B.box((GX + 0.13, 0.215, GZ - 0.02), (0.06, 0.012, 0.03), 'chrome', rot=(0, 25, 0), drop=('ny',))
W = M.obj('grind@spin:axis=z:spd=0.22:when=day+open', pivot=(GX, GY, GZ))
oct_prism(W, (GX, GY, GZ - 0.025), (GX, GY, GZ + 0.025), GR, 'stone', tint=(1.1, 1.05, 0.95))
oct_prism(W, (GX, GY, GZ + 0.024), (GX, GY, GZ + 0.03), GR * 0.62, 'stone', tint=(0.85, 0.82, 0.78))
for (dx, dy) in ((0.07, 0.03), (-0.05, 0.07), (-0.06, -0.06), (0.03, -0.08)):
    W.box((GX + dx, GY + dy, GZ + 0.027), (0.02, 0.016, 0.006), 'stone', tint=(0.6, 0.58, 0.55), drop=('nz',))
oct_prism(W, (GX, GY, GZ - 0.06), (GX, GY, GZ + 0.07), 0.014, 'iron')
W.box((GX, GY + 0.04, GZ + 0.075), (0.016, 0.1, 0.012), 'iron', tint=(1.2, 1.2, 1.25))
W.box((GX, GY + 0.09, GZ + 0.1), (0.018, 0.018, 0.05), 'wood_honey')
M.anchor('vendor:face=135:sc=0.8:act=hammer3+sweep2.4+pickup1.2+idle1.2', (GX + 0.13, 0.0, GZ + 0.12))  # front right of the wheel, clear of the shed
# an anvil on a stump (front right)
AX_, AZ_ = 0.38, 0.3
oct_prism(B, (AX_, 0.0, AZ_), (AX_, 0.14, AZ_), 0.07, 'logs', tint=(0.95, 0.85, 0.75))
B.card((AX_, 0.1405, AZ_), (0.15, 0.15), 'logend_sq_a', normal=(0, 1, 0), up=(0, 0, -1))
B.box((AX_, 0.16, AZ_), (0.06, 0.04, 0.05), 'iron', drop=('ny',), tint=(0.8, 0.8, 0.85))
B.box((AX_, 0.19, AZ_), (0.13, 0.03, 0.06), 'iron', drop=('ny',), tint=(0.9, 0.9, 0.95))
B.prism((AX_ + 0.065, 0.19, AZ_), (AX_ + 0.12, 0.19, AZ_), [(-0.015, 0.03), (0.015, 0.03), (0.015, -0.03)], 'iron', tint=(0.9, 0.9, 0.95))
B.box((AX_ - 0.02, 0.212, AZ_ + 0.01), (0.012, 0.012, 0.08), 'wood_honey', rot=(0, 30, 0), drop=('ny',))  # a hammer left on it
B.box((AX_ - 0.04, 0.218, AZ_ - 0.02), (0.035, 0.024, 0.024), 'iron', rot=(0, 30, 0), drop=('ny',))

# ---- the star: the big shovel stuck in a fresh dirt pile; the seedling; a watering can
DX, DZ = -0.24, 0.3
B.lathe((DX, 0, DZ), [(0.2, 0.0), (0.15, 0.045), (0.08, 0.08), (0.0, 0.09)], 'soil', sides=7, phase=10, squash=0.8, wonk=0.018)
for (dx, dz, s) in ((-0.08, 0.02, 0.05), (0.06, -0.05, 0.04), (-0.02, 0.09, 0.045), (0.1, 0.06, 0.035)):  # clods
    B.box((DX + dx, 0.06 + (0.09 - abs(dx) * 0.5) * 0.3, DZ + dz), (s, s * 0.6, s), 'soil', rot=(rnd.uniform(-15, 15), rnd.uniform(0, 90), 0),
          tint=(0.85, 0.82, 0.8), drop=('ny',))
B.prism((DX - 0.17, 0.004, DZ - 0.17), (DX - 0.17, 0.006, DZ - 0.17), [(-0.06, 0.04), (0.05, 0.05), (0.07, -0.02), (0.0, -0.06), (-0.07, -0.03)],
        'soot', tint=(0.5, 0.42, 0.36))  # the hole
for (x, z) in ((-0.45, 0.2), (0.0, 0.42), (-0.38, 0.46)):
    B.box((x, 0.012, z), (0.04, 0.024, 0.04), 'soil', tint=(1.15, 1.1, 1.05), rot=(0, rnd.uniform(0, 90), 0), drop=('ny',))
SX, SZ = -0.13, 0.32
B.blk((SX, 0.2, SZ), (0.18, 0.26, 0.026), 'chrome', bev=0.01, rot=(4, 0, -6))
B.box((SX, 0.34, SZ), (0.2, 0.035, 0.035), 'iron', tint=(1.2, 1.2, 1.25), rot=(0, 0, -6))
B.box((SX + 0.004, 0.385, SZ), (0.045, 0.07, 0.045), 'iron', tint=(1.4, 1.4, 1.45), rot=(0, 0, -6))
B.beam((SX + 0.004, 0.41, SZ), (SX + 0.06, 1.0, SZ - 0.02), 0.045, 0.045, 'wood_honey', bev=0.01, tint=(1.15, 1.0, 0.82))
B.blk((SX + 0.064, 1.04, SZ - 0.02), (0.14, 0.045, 0.045), 'wood', bev=0.01, rot=(0, 0, 5), tint=(0.85, 0.65, 0.5))
B.box((SX + 0.064, 1.095, SZ - 0.02), (0.1, 0.035, 0.045), 'soot', rot=(0, 0, 5), drop=('ny',))
B.box((0.06, 0.02, 0.4), (0.07, 0.04, 0.07), 'soil', drop=('ny',))
B.box((0.06, 0.07, 0.4), (0.014, 0.07, 0.014), 'leaf')
B.box((0.04, 0.1, 0.4), (0.045, 0.012, 0.03), 'leaf', rot=(0, 0, 25))
B.box((0.08, 0.09, 0.4), (0.04, 0.012, 0.028), 'leaf', rot=(0, 0, -20), tint=(0.85, 1.0, 0.85))
oct_prism(B, (0.16, 0.0, 0.42), (0.16, 0.08, 0.42), 0.04, 'rs_green', tint=(0.85, 1.0, 0.9))
B.beam((0.2, 0.03, 0.42), (0.27, 0.09, 0.42), 0.016, 0.016, 'rs_green', bev=0.0)
B.box((0.275, 0.09, 0.42), (0.03, 0.03, 0.03), 'rs_green', drop=('ny',))
B.beam((0.135, 0.08, 0.42), (0.185, 0.08, 0.42), 0.012, 0.03, 'rs_green', bev=0.0, sag=-0.03, segs=3)
tufts(B, [(-0.47, -0.02), (0.47, -0.46), (0.47, 0.44)], s=0.8)


# ====================================================================== skins
def roof_slab(G, mat, tint, rows=3, sag=0.01, bev=0.02):
    """shingle courses overlapping down the slope, back to front"""
    for k in range(rows):
        f0, f1 = k / rows - 0.04, (k + 1) / rows
        z0, z1 = RB + (RF - RB) * f0, RB + (RF - RB) * f1
        G.blk((XC, (ry(z0) + ry(z1)) / 2 + 0.012 * (rows - k) / rows, (z0 + z1) / 2), (X1 - X0 + 0.1, 0.04, SL * (f1 - f0) + 0.01), mat,
              bev=bev, axis='x', rot=(SLOPE, 0, 0), sag=sag, tint=tint, uv_off=(0, k * 0.37), drop=('ny',))


def front_planks(G, n, tint=(1, 1, 1)):  # ('rs_boards': M.skin retextures / tints it with the side walls)
    w = (X1 - X0 - 0.02) / n
    for i in range(n):
        x = X0 + 0.01 + w * (i + 0.5)
        G.box((x, (YG + YF) / 2, Z1 - 0.012), (w - 0.008, YF - YG, 0.026), 'rs_boards', drop=('ny', 'nz'), tint=(tint[0] * rnd.uniform(0.92, 1.05), tint[1], tint[2]),
              uv_rot90=True)


def hanging_sign(skin, card, size, board, chain='iron'):
    """the swinging sign under the crossbar"""
    S = M.obj('sign~s%s@sway:axis=x:amp=0.04:spd=0.35' % skin, pivot=(SGX, SGY, SGZ))
    w, h = size
    y = 0.85 - h / 2 + 0.07
    for x in (SGX - w * 0.32, SGX + w * 0.32):
        S.box((x, (SGY + y + h / 2) / 2, SGZ), (0.008, SGY - y - h / 2 + 0.02, 0.008), chain)
    if board:
        S.box((SGX, y, SGZ - 0.008), (w * 0.86, h * 0.8, 0.016), board, drop=('nz',))
    sign(S, card, (SGX, y, SGZ), size=(w, h))


def door(skin, mat, tint):
    D = M.obj('door~s' + skin)
    D.box((-0.02, 0.33, Z1 + 0.004), (0.2, 0.56, 0.01), 'wood_dark', drop=('nz',))  # the frame
    D.box((-0.02, 0.32, Z1 + 0.012), (0.16, 0.52, 0.02), mat, drop=('nz',), tint=tint, uv_rot90=True)
    return D


# ---- classic
C = M.obj('walls~sclassic')
front_planks(C, 6, (1.0, 0.86, 0.7))
for x in (X0 + 0.01, X1 - 0.01):
    C.box((x, (YG + YF) / 2, Z1 - 0.005), (0.04, YF - YG, 0.04), 'wood_dark', drop=('ny',))
C.box((XC, ry(RF) - 0.03, RF + 0.012), (X1 - X0 + 0.1, 0.05, 0.016), 'rs_creamb', drop=('nz',), tint=(0.95, 0.95, 0.9))  # fascia
for (x, z) in ((X0 + 0.05, RF), (X1 - 0.05, RF)):  # rafter ends under the eave
    C.box((x, ry(RF) - 0.075, z - 0.04), (0.03, 0.035, 0.08), 'wood_dark', drop=('ny', 'nz'))
for v, tint in enumerate(((0.85, 0.42, 0.34), (0.5, 0.78, 0.5), (0.5, 0.66, 0.98))):  # the door painted to match the roof
    D = door('classic~v%d' % v, 'wood', tint)
    for y in (0.15, 0.5):
        D.box((-0.02, y, Z1 + 0.026), (0.15, 0.035, 0.012), 'wood_dark', drop=('nz',))
    D.beam((-0.08, 0.17, Z1 + 0.027), (0.04, 0.48, Z1 + 0.027), 0.03, 0.012, 'wood_dark', bev=0.0)
    for y in (0.15, 0.5):
        D.box((-0.09, y, Z1 + 0.03), (0.03, 0.02, 0.006), 'iron', drop=('nz',))
    D.box((0.04, 0.33, Z1 + 0.03), (0.022, 0.022, 0.022), 'brass')
for v, (mat, tint) in enumerate((('rs_shingle_cedar', (1.05, 0.62, 0.52)), ('rs_shingle_green', (0.95, 1.0, 0.9)), ('rs_shingle_slate', (0.8, 0.95, 1.25)))):
    roof_slab(M.obj('roof~sclassic~v%d' % v), mat, tint)
hanging_sign('classic', 'resort_tools', (0.3, 0.112), None)
# clay pots stacked by the door, a seed sack slumped against the wall
for k, (dy, s) in enumerate(((0.0, 1.0), (0.05, 0.9), (0.1, 0.8))):
    C.lathe((0.12 + k * 0.004, dy, Z1 + 0.06), [(0.035 * s, 0.0), (0.05 * s, 0.06)], 'clay', sides=6, close_top=True, top_mat='soil')
C.blk((-0.47, 0.09, Z1 + 0.08), (0.1, 0.16, 0.08), 'straw', bev=0.02, rot=(0, 10, 6), drop=('ny',))
C.box((-0.47, 0.18, Z1 + 0.08), (0.05, 0.03, 0.04), 'rs_rope', rot=(0, 10, 6))

# ---- forest: bark walls (the shared walls retextured), a log-course front, a mossy roof
M.skin('forest', retex={'boards': 'resort_bark'})
F = M.obj('walls~sforest')
for k in range(5):
    y = YG + 0.08 + k * (YF - YG - 0.1) / 4.6
    F.beam((X0 - 0.03, y, Z1 - 0.036), (X1 + 0.03, y + rnd.uniform(-0.006, 0.006), Z1 - 0.036), 0.06, (YF - YG) / 4.6 + 0.012, 'logs', bev=0.02,
           drop=('back',), tint=F.tint(0.06), ends='logend_sq_a' if k % 2 == 0 else 'logend_sq_b')
for (x, w) in ((-0.22, 0.14), (0.05, 0.1)):  # moss creeping over the eave
    F.box((x, ry(RF) - 0.05, RF + 0.01), (w, 0.06, 0.012), 'rs_moss', tint=F.tint(0.08), drop=('nz', 'py'))
D = door('forest', 'rs_bark', (1.0, 0.9, 0.85))
for y in (0.16, 0.48):
    D.beam((-0.1, y, Z1 + 0.03), (0.06, y + 0.01, Z1 + 0.03), 0.035, 0.03, 'rs_twig', bev=0.0)
D.box((0.03, 0.32, Z1 + 0.032), (0.02, 0.06, 0.02), 'rs_twig')
R = M.obj('roof~sforest')
roof_slab(R, 'rs_moss', (0.85, 1.0, 0.8), rows=2, sag=0.015, bev=0.025)
sy, sz = ry(RF) - ry(RB), RF - RB
n = math.hypot(sy, sz)
for row in range(4):
    f = 0.14 + row * 0.24
    z = RB + sz * f
    for i in range(5 - row % 2):
        x = X0 - 0.01 + i * 0.13 + (0.065 if row % 2 else 0) + rnd.uniform(-0.02, 0.02)
        c, r, a = (x, ry(z) + 0.035, z), 0.07 + rnd.uniform(-0.01, 0.012), rnd.uniform(-0.3, 0.3)
        es = (math.sin(a), sy / n * math.cos(a), sz / n * math.cos(a))
        ex = (math.cos(a), 0.0, -sz / n * math.sin(a) * 0)
        P = [tuple(c[k] + d * r * e[k] for k in range(3)) for (d, e) in ((1, ex), (1.3, es), (-1, ex), (-0.9, es))]
        face(R, P, ('rs_leaf_d', 'leaf', 'rs_leaf_d')[(i + row) % 3], (0, 1, 0), tint=R.tint(0.1))
for i in range(7):  # leaf tips hanging over the front eave
    x, y, r = X0 - 0.02 + i * 0.1, ry(RF) - 0.035 - (i % 2) * 0.015, 0.04 + (i % 3) * 0.006
    face(R, [(x, y + r, RF + 0.014), (x - r * 0.8, y, RF + 0.018), (x, y - r * 1.2, RF + 0.022), (x + r * 0.8, y, RF + 0.018)],
         'rs_leaf' if i % 2 else 'rs_leaf_d', (0, 0, 1))
for (x, z, s) in ((-0.38, -0.2, 1.0), (-0.3, -0.17, 0.7), (0.0, -0.3, 0.8)):  # toadstools on the roof
    y = ry(z) + 0.02
    R.box((x, y + 0.03 * s, z), (0.025 * s, 0.06 * s, 0.025 * s), 'rs_mush_w', drop=('ny',))
    R.blk((x, y + 0.07 * s, z), (0.09 * s, 0.03 * s, 0.09 * s), 'rs_mush', bev=0.01 * s)
    R.box((x + 0.015 * s, y + 0.086 * s, z + 0.015 * s), (0.014 * s, 0.006, 0.014 * s), 'rs_mush_w', drop=('ny', 'nx', 'nz'))
hanging_sign('forest', 'resort_tools_forest', (0.22, 0.22), None, chain='rs_twig')
for (x, z, s) in ((-0.06, Z1 + 0.06, 1.0), (0.03, Z1 + 0.09, 0.7), (-0.47, -0.08, 0.8)):  # toadstools at the wall foot
    F.box((x, 0.035 * s, z), (0.03 * s, 0.07 * s, 0.03 * s), 'rs_mush_w', drop=('ny',))
    F.blk((x, 0.08 * s, z), (0.1 * s, 0.035 * s, 0.1 * s), 'rs_mush', bev=0.01 * s, tint=F.tint(0.04))
    F.box((x + 0.02 * s, 0.099 * s, z + 0.02 * s), (0.016 * s, 0.006, 0.016 * s), 'rs_mush_w', drop=('ny', 'nx', 'nz'))
for (x, z, s, a) in ((0.47, -0.1, 0.8, 0.4), (-0.46, 0.46, 0.7, 1.4)):
    w, h = pt.card_size('fern_a', 110)
    for aa in (a, a + 1.6):
        F.card((x, h * s / 2, z), (w * s, h * s), 'fern_a', normal=(math.sin(aa), 0, math.cos(aa)), double=True)
for k, s in enumerate((0.05, 0.04, 0.026)):  # a pinecone
    F.box((0.25, 0.02 + k * 0.022, 0.46), (s, 0.024, s * 0.9), 'rs_pine', rot=(0, 20 * k + 10, 8), tint=F.tint(0.08))
F.box((0.2, 0.008, -0.08), (0.24, 0.016, 0.18), 'rs_moss', rot=(0, 8, 0), drop=('ny',), tint=F.tint(0.08))

# ---- berry: plum walls (the shared walls tinted), cream trim, pink shingles, bunting
M.skin('berry', tint={'boards': 0xeb8aff})  # the honey boards x this = raspberry (linear multiply, per channel)
Bb = M.obj('walls~sberry')
front_planks(Bb, 6)
for x in (X0 + 0.01, X1 - 0.01):
    Bb.box((x, (YG + YF) / 2, Z1 - 0.005), (0.04, YF - YG, 0.04), 'rs_creamt', drop=('ny',))
for y, h in ((YG + 0.03, 0.05), (YF - 0.03, 0.05)):
    Bb.box((XC, y, Z1 + 0.004), (X1 - X0, h, 0.024), 'rs_creamt', drop=('nz',), tint=Bb.tint(0.03))
Bb.box((XC, ry(RF) - 0.03, RF + 0.012), (X1 - X0 + 0.1, 0.05, 0.016), 'rs_creamt', drop=('nz',))  # fascia
for i in range(8):  # scalloped trim under the fascia
    x = X0 - 0.03 + i * (X1 - X0 + 0.06) / 7
    Bb.box((x, ry(RF) - 0.06, RF + 0.012), (0.04, 0.04, 0.012), 'rs_creamt', rot=(0, 0, 45), drop=('nz', 'py', 'nx'))
D = door('berry', 'rs_creamt', (1, 1, 1))
D.box((-0.02, 0.44, Z1 + 0.024), (0.11, 0.11, 0.006), 'rs_gingham_red', drop=('nz',), tint=(1, 1, 1))
for (dx, dy, s) in ((-0.017, 0.21, 1), (0.017, 0.21, -1)):  # a pink heart
    D.box((-0.02 + dx, dy, Z1 + 0.026), (0.04, 0.04, 0.008), 'rs_pink', rot=(0, 0, 45 * s), drop=('nz',))
D.box((-0.02, 0.19, Z1 + 0.026), (0.04, 0.04, 0.008), 'rs_pink', rot=(0, 0, 45), drop=('nz',))
D.box((0.04, 0.33, Z1 + 0.03), (0.022, 0.022, 0.022), 'rs_berry')
roof_slab(M.obj('roof~sberry'), 'rs_shingle_pink', (1, 1, 1))
hanging_sign('berry', 'resort_tools_berry', (0.22, 0.23), None, chain='rs_creamt')
BU = M.obj('bunting~sberry@flap:amp=0.18:spd=0.9', pivot=(XC, ry(RF) - 0.06, RF + 0.03))
BU.beam((X0 - 0.04, ry(RF) - 0.06, RF + 0.03), (X1 + 0.04, ry(RF) - 0.06, RF + 0.03), 0.006, 0.006, 'rs_creamt', bev=0.0, sag=0.04, segs=3)
for i in range(7):
    x = X0 + i * (X1 - X0) / 6
    y = ry(RF) - 0.065 - 0.04 * (1 - ((x - XC) / ((X1 - X0) / 2 + 0.04)) ** 2)
    BU.poly([(x - 0.03, y, RF + 0.032), (x + 0.03, y, RF + 0.032), (x, y - 0.06, RF + 0.032)], ('rs_berry', 'rs_creamt', 'rs_pink')[i % 3],
            thick=0.004, normal=(0, 0, 1), tint=(1, 1, 1))
for (x, z) in ((0.12, Z1 + 0.09), (-0.46, -0.06)):  # berry baskets
    Bb.box((x, 0.04, z), (0.12, 0.08, 0.09), 'straw', drop=('ny',), tint=(1.05, 0.95, 0.8))
    for (dx, dz, m) in ((-0.03, -0.01, 'rs_berry'), (0.025, 0.015, 'rs_blueberry'), (0.01, -0.02, 'rs_berry')):
        bump(Bb, (x + dx, 0.085, z + dz), 0.035, m)
    Bb.beam((x - 0.05, 0.08, z), (x, 0.15, z), 0.014, 0.014, 'straw', bev=0.0)
    Bb.beam((x, 0.15, z), (x + 0.05, 0.08, z), 0.014, 0.014, 'straw', bev=0.0)
for (x, z, m) in ((0.24, 0.44, 'rs_berry'), (-0.02, 0.46, 'rs_blueberry')):
    bump(Bb, (x, 0.0, z), 0.032, m)

finish(M, ID, 48, ao_dist=0.32, ao_strength=0.45, base_dark=0.9)  # detail level 2 shed: 3 skins + 3 classic roof colours
