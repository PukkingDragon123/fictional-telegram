"""Resort ice cream cart (rs_icecream, 1 x 1), detail level 2, three skins (tools/blender/STYLE.md "Detail level 2",
"Skins", "Ambient life"). [v34 skins]

A bicycle-wheeled scoop cart with the scooper standing BEHIND it ('@worker' spot: the staff beaver scoops, hands
cones over, wipes the counter), a counter dressed with three tubs of ice cream and a scoop, a cone rack with two
ready cones (one dripping), a napkin box, a tip jar; a chalk A-frame menu out front, chalk doodles on the paving,
a canopy on four poles with the ICE CREAM sign and a topper on its ridge.

    classic  painted boards (seed variants pink / sky / butter) under red / blue / green stripes, string lights,
             a pinwheel, a cone topper
    forest   bark-clad cart on log posts, moss and toadstools, ferns, pinecones, a leaf-shingle canopy on twig
             poles, jar lanterns with fireflies, a toadstool topper
    berry    plum boards over a pink gingham skirt, berries and jam jars, pink / cream stripes, pink bulbs, a
             strawberry topper on a spring

Layout kept from the voxel cart (resortModels.js): customers stand at z 1.0, the canopy node 'top' (pivot -0.05,
1.5, -0.25) rides the voxel canopy part (it sways), 'closed' rides the CLOSED sign (shown when closed).
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'rs_icecream'
M, B, G, rnd = model(ID, seed=36)
GL = M.obj('glass', cast=False)
AWN = (('rs_stripe_red', 'fabric_red'), ('rs_stripe_blue', 'rs_blue'), ('rs_stripe_green', 'rs_green'))
BODY = ('rs_pinkb', 'rs_skyb', 'rs_butterb')
X0, X1, Z0, Z1 = -0.34, 0.34, -0.1, 0.22  # the cart box
YB, YT = 0.16, 0.5  # its bottom / the counter
TOPP = (-0.05, 1.5, -0.25)  # the canopy's pivot (voxel part)
# the canopy: an arch (front edge low and short of the counter, so the scooper shows under it from the game camera)
ZF, YF, ZR, YR, ZBK, YBK = 0.18, 1.38, -0.18, 1.56, -0.5, 1.42
YW = YF - 0.05  # the light wire


def octo(r, ph=22.5):
    return [(math.sin(math.radians(ph + 45 * k)) * r, math.cos(math.radians(ph + 45 * k)) * r) for k in range(8)]


def bump(G, c, s, mat, tint=None):
    """a blocky lump (a scoop, a berry, a cap): a box with a smaller box on top"""
    x, y, z = c
    G.box((x, y, z), (s, s * 0.7, s), mat, drop=('ny',), tint=tint)
    G.box((x, y + s * 0.45, z), (s * 0.62, s * 0.3, s * 0.62), mat, drop=('ny',), tint=tint)


# ====================================================================== shared: wheels, stand, counter, wares
for z, d in ((Z1 + 0.035, 1), (Z0 - 0.035, -1)):
    zc = z
    B.prism((-0.17, 0.17, zc - 0.018), (-0.17, 0.17, zc + 0.018), octo(0.165), 'iron', tint=(1.15, 1.15, 1.2))
    if d > 0:  # the front wheel shows: a cream disc, four spokes, a brass hub
        B.prism((-0.17, 0.17, zc + 0.012), (-0.17, 0.17, zc + 0.024), octo(0.12), 'enamel', tint=(1.0, 0.98, 0.94), caps=(False, True))
        for a in (0, 45, 90, 135):
            B.box((-0.17, 0.17, zc + 0.028), (0.012, 0.22, 0.008), 'chrome', rot=(0, 0, a), drop=('nz',))
        B.box((-0.17, 0.17, zc + 0.034), (0.045, 0.045, 0.014), 'brass', drop=('nz',))
        for a in range(8):  # tyre tread blocks
            t = math.radians(22.5 + 45 * a)
            B.box((-0.17 + math.sin(t) * 0.163, 0.17 + math.cos(t) * 0.163, zc), (0.035, 0.035, 0.04), 'soot', rot=(0, 0, -22.5 - 45 * a), drop=('nz', 'ny'))
B.box((-0.17, 0.17, (Z0 + Z1) / 2), (0.03, 0.03, Z1 - Z0 + 0.1), 'iron', drop=())  # axle
for z in (Z0 + 0.03, Z1 - 0.03):  # kick-stand legs on the right
    B.beam((0.26, YB + 0.02, z), (0.3, 0.0, z + (0.03 if z > 0 else -0.03)), 0.03, 0.03, 'iron', bev=0.0, tint=(1.2, 1.2, 1.25))
    B.box((0.3, 0.012, z + (0.03 if z > 0 else -0.03)), (0.06, 0.024, 0.05), 'iron', drop=('ny',), tint=(0.9, 0.9, 0.95))
# push bar + grip + a bell on the right
for z in (Z0 + 0.04, Z1 - 0.04):
    B.beam((X1, 0.44, z), (X1 + 0.11, 0.47, z), 0.025, 0.025, 'chrome', bev=0.0)
B.beam((X1 + 0.11, 0.47, Z0 + 0.02), (X1 + 0.11, 0.47, Z1 - 0.02), 0.04, 0.04, 'soot', bev=0.01)
B.box((X1 + 0.11, 0.505, 0.11), (0.045, 0.03, 0.045), 'brass', drop=('ny',))
B.box((X1 + 0.11, 0.53, 0.11), (0.016, 0.02, 0.016), 'brass')

# ---- the counter: freezer lid, three tubs heaped with scoops, a scoop stuck in the mint, a drip groove
for k, (mat, x) in enumerate((('rs_scoop_p', -0.2), ('rs_scoop_m', -0.04), ('rs_scoop_c', 0.12))):
    B.box((x, YT + 0.068, -0.005), (0.15, 0.026, 0.17), 'chrome', drop=('ny',))
    B.box((x, YT + 0.083, -0.005), (0.128, 0.006, 0.148), 'iron', drop=('ny', 'nx', 'px', 'nz', 'pz'), tint=(0.7, 0.7, 0.75))
    B.box((x, YT + 0.1, -0.005), (0.12, 0.04, 0.14), mat, drop=('ny',), tint=B.tint(0.03))
    for (dx, dz, s) in ((-0.022, -0.02, 0.06), (0.025, 0.025, 0.055)):
        bump(B, (x + dx, YT + 0.13, -0.005 + dz), s, mat, tint=(1.06, 1.04, 1.04))
B.beam((-0.04, YT + 0.13, 0.0), (-0.0, YT + 0.27, -0.06), 0.018, 0.018, 'chrome', bev=0.0)  # the scoop
B.blk((-0.0, YT + 0.28, -0.065), (0.03, 0.06, 0.03), 'rs_redc', bev=0.008, rot=(-30, 0, 15))
# cone rack (right): a little wooden block, two cones topped with scoops, an empty one
B.box((0.25, YT + 0.08, 0.06), (0.15, 0.05, 0.12), 'wood_honey', drop=('ny',), tint=(1.05, 0.95, 0.85))
for (x, z, sc) in ((0.21, 0.04, 'rs_scoop_v'), (0.255, 0.09, 'rs_scoop_p'), (0.3, 0.035, None)):
    B.lathe((x, YT + 0.07, z), [(0.004, 0.0), (0.026, 0.085)], 'rs_cone', sides=4, phase=45, close_top=True, top_mat='rs_cone_d')
    B.box((x, YT + 0.155, z), (0.042, 0.012, 0.042), 'rs_cone_d', drop=('ny',))
    if sc:
        bump(B, (x, YT + 0.175, z), 0.045, sc)
# the napkin box, napkins sticking out; the tip jar (glass, coins, TIPS label)
B.box((-0.29, YT + 0.08, 0.06), (0.09, 0.055, 0.07), 'rs_creamt', drop=('ny',))
B.box((-0.29, YT + 0.115, 0.06), (0.05, 0.03, 0.004), 'fabric_white', rot=(0, 0, 8))
B.box((-0.285, YT + 0.12, 0.062), (0.045, 0.03, 0.004), 'fabric_white', rot=(0, 0, -12), tint=(0.95, 0.95, 0.97))
glass_box(GL, (-0.16, YT + 0.1, 0.17), (0.07, 0.09, 0.06), top=False)
B.box((-0.16, YT + 0.15, 0.17), (0.074, 0.012, 0.064), 'rs_cone_d')  # rim
for (dx, dy, dz) in ((-0.012, 0.0, 0.0), (0.014, 0.008, 0.01), (0.0, 0.02, -0.004)):
    B.box((-0.16 + dx, YT + 0.068 + dy, 0.17 + dz), (0.022, 0.008, 0.022), 'rs_gold', rot=(0, rnd.uniform(0, 80), rnd.uniform(-20, 20)), drop=('ny',))
B.box((-0.16 + 0.005, YT + 0.098, 0.17 - 0.01), (0.03, 0.024, 0.005), 'paper', rot=(0, 0, 30))  # a note
B.card((-0.16, YT + 0.1, 0.2005), (0.06, 0.025), 'resort_tips')
# the A-frame chalk menu out front (left), leaning on its back leg
MX, MZ = -0.37, 0.43
B.box((MX, 0.15, MZ + 0.02), (0.2, 0.29, 0.022), 'wood', rot=(-12, 14, 0), tint=(0.85, 0.65, 0.48))
B.box((MX + 0.03, 0.15, MZ - 0.09), (0.2, 0.29, 0.022), 'wood', rot=(12, 14, 0), tint=(0.75, 0.55, 0.4), drop=('pz',))
B.card((MX + 0.003, 0.155, MZ + 0.033), (0.17, 0.21), 'resort_chalkmenu', normal=(math.sin(math.radians(14)), 0, math.cos(math.radians(14))), lean=-math.radians(12))
# drip: one cone in the rack melts (a pink drop forms and falls when the cart is open)
D = M.obj('drip@drip:amp=0.07:spd=0.4', pivot=(0.255, YT + 0.15, 0.115), cast=False)
D.box((0.255, YT + 0.15, 0.115), (0.014, 0.02, 0.014), 'rs_scoop_p')
# worker spot: behind the counter, facing the customers; the action loop (StaffSystem.driveWork)
M.anchor('worker:face=90:act=pickup1.4+serve3+fold1.6+talk1.2', (0.0, 0.0, -0.31))

# ---- CLOSED sign hanging across the counter front (rides the voxel 'closed' sign: shows when closed)
CL = M.obj('closed', pivot=(0, 0.45, Z1 + 0.06), cast=False)
CL.beam((-0.22, YT + 0.02, Z1 + 0.035), (0.22, YT + 0.02, Z1 + 0.035), 0.008, 0.008, 'rs_rope', bev=0.0, sag=0.05, segs=3)
sign(CL, 'resort_closed', (0.0, 0.4, Z1 + 0.055), size=(0.5, 0.15))


# ====================================================================== skins
def cart_classic(v):
    """painted vertical boards with gaps (seed colour variant v), cream rails and corner posts, nail heads"""
    C = M.obj('cart~sclassic~v%d' % v)
    n = 6
    w = (X1 - X0 - 0.04) / n
    for i in range(n):
        x = X0 + 0.02 + w * (i + 0.5)
        C.box((x, (YB + YT) / 2, Z1 - 0.012), (w - 0.008, YT - YB - 0.02, 0.026), BODY[v], drop=('ny', 'nz'),
              tint=C.tint(0.05), uv_rot90=True)
    for x in (X0 + 0.012, X1 - 0.012):
        C.box((x, (YB + YT) / 2, (Z0 + Z1) / 2), (0.024, YT - YB - 0.02, Z1 - Z0 - 0.03), BODY[v], drop=('ny',), tint=(0.9, 0.9, 0.9), uv_rot90=True)
    C.box((0, (YB + YT) / 2, Z0 + 0.012), (X1 - X0, YT - YB - 0.02, 0.024), BODY[v], drop=('ny', 'pz'), tint=(0.85, 0.85, 0.85))


def cart_classic_trim():
    T = M.obj('trim~sclassic')
    for y, h in ((YB + 0.02, 0.04), (YT - 0.03, 0.05)):
        T.blk((0, y, Z1 + 0.004), (X1 - X0 + 0.02, h, 0.03), 'rs_creamb', bev=0.008, drop=('nz',), tint=T.tint(0.03))
    for x in (X0, X1):
        T.blk((x, (YB + YT) / 2, Z1 - 0.005), (0.045, YT - YB + 0.01, 0.045), 'rs_creamb', bev=0.01, axis='y', drop=('ny',), tint=(0.95, 0.95, 0.92))
        T.box((x, (YB + YT) / 2, Z0 + 0.005), (0.045, YT - YB + 0.01, 0.045), 'rs_creamb', drop=('ny',), tint=(0.9, 0.9, 0.88))
    w = (X1 - X0 - 0.04) / 6
    for i in range(6):  # nail heads on the top rail, one per plank
        x = X0 + 0.02 + w * (i + 0.5)
        for y in (YT - 0.035,):
            T.box((x, y, Z1 + 0.021), (0.012, 0.012, 0.006), 'iron', drop=('nz', 'ny', 'nx', 'px'), tint=(0.8, 0.8, 0.85))
    sign(T, 'resort_cone', (0.15, 0.33, Z1 + 0.003), tpu=120)
    T.card((-0.05, 0.27, Z1 + 0.003), (0.16, 0.056), 'resort_stickers')
    # counter slab: white enamel with a pink edge band
    T.blk((0, YT + 0.025, (Z0 + Z1) / 2 + 0.005), (X1 - X0 + 0.08, 0.05, Z1 - Z0 + 0.07), 'enamel', bev=0.014, tint=(1.02, 1.02, 1.02))
    T.box((0, YT + 0.012, Z1 + 0.042), (X1 - X0 + 0.07, 0.022, 0.006), 'rs_pink', drop=('nz',))
    # canopy poles (chrome), the pinwheel post
    for (x, z, y0, y1) in ((-0.42, -0.44, 0.0, YBK + 0.02), (0.42, -0.44, 0.0, YBK + 0.02), (X0 - 0.02, ZF - 0.02, YT, YF), (X1 + 0.02, ZF - 0.02, YT, YF)):
        T.box((x, (y0 + y1) / 2, z), (0.035, y1 - y0, 0.035), 'chrome', drop=('ny',))
        T.box((x, y0 + 0.02, z), (0.05, 0.04, 0.05), 'iron', drop=('ny',))
    # daytime bulbs on the shared wire (lit twins blink at night)
    for i, x in enumerate(BULB_X):
        y = YW - 0.06 * (1 - (x / 0.36) ** 2) - 0.02
        T.box((x, y - 0.024, ZF - 0.02), (0.022, 0.03, 0.022), 'enamel', tint=(0.98, 0.95, 0.85), drop=('py', 'nz'))
    # paving round the cart, chalk doodles
    for (x, z, sx, sz, r) in ((-0.3, 0.32, 0.26, 0.2, 6), (0.02, 0.36, 0.28, 0.2, -4), 
                              (0.36, -0.12, 0.2, 0.26, -6), (-0.42, -0.12, 0.16, 0.24, 4)):
        T.box((x, 0.012, z), (sx, 0.024, sz), 'stone_warm', rot=(0, r, 0), drop=('ny',), tint=T.tint(0.08))
    T.card((0.2, 0.027, 0.36), (0.3, 0.19), 'resort_doodle', normal=(0, 1, 0), up=(0, 0, -1))


BULB_X = [-0.33, -0.22, -0.11, 0.0, 0.11, 0.22, 0.33]


def bulbs(name, mat, xs):
    L = M.obj(name, cast=False)
    for x in xs:
        y = YW - 0.06 * (1 - (x / 0.36) ** 2) - 0.02
        L.box((x, y - 0.024, ZF - 0.02), (0.03, 0.036, 0.03), mat, drop=('py', 'nz'))


def top_classic(v):
    """the arched striped canopy (seed variant v) with a scalloped valance"""
    T = M.obj('top~sclassic~v%d' % v, pivot=TOPP)
    for (z0, z1, y0, y1) in ((ZBK, ZR, YBK, YR), (ZR, ZF, YR, YF)):
        T.blk((-0.0, (y0 + y1) / 2, (z0 + z1) / 2), (1.02, 0.05, math.hypot(z1 - z0, y1 - y0) + 0.02), AWN[v][0], bev=0.015,
              axis='x', rot=(-math.degrees(math.atan2(y1 - y0, z1 - z0)), 0, 0), tint=(1, 1, 1), uv_off=(-0.55, 0))
    T.blk((0, YR + 0.025, ZR), (1.05, 0.04, 0.06), 'fabric_white', bev=0.012, axis='x', tint=(0.95, 0.95, 0.95))
    for i in range(10):
        x = -0.45 + i * 0.1
        L = 0.1 if i % 2 == 0 else 0.07
        T.box((x, YF - L / 2 + 0.01, ZF + 0.005), (0.1, L, 0.018), AWN[v][1] if i % 2 == 0 else 'fabric_white', tint=T.tint(0.04), drop=('nz', 'py', 'nx', 'px'))


def ridge_sign(skin, card, tpu, board):
    S = M.obj('sign~s' + skin)
    w, h = pt.card_size(card, tpu)
    y = YR + 0.06 + h / 2
    for x in (-w * 0.3, w * 0.3):
        S.box((x, YR + 0.05, ZR + 0.02), (0.03, 0.1, 0.03), board, drop=('ny',))
    if skin == 'classic':
        S.box((0, y, ZR + 0.008), (w + 0.02, h - 0.02, 0.02), 'rs_pink', tint=(0.8, 0.7, 0.75))
    sign(S, card, (0, y, ZR + 0.02), size=(w, h))
    return S


def topper_classic():
    T = M.obj('topper~sclassic')
    x, y, z = 0.42, YR - 0.12, ZR
    T.lathe((x, y, z), [(0.008, 0.0), (0.08, 0.22)], 'rs_cone', sides=4, phase=45, close_top=False)
    T.box((x, y + 0.23, z), (0.14, 0.03, 0.14), 'rs_cone_d', drop=('ny',))
    bump(T, (x, y + 0.255, z), 0.14, 'rs_scoop_p')
    bump(T, (x + 0.01, y + 0.36, z), 0.1, 'rs_scoop_m')
    T.box((x, y + 0.44, z + 0.01), (0.04, 0.04, 0.04), 'rs_redc')
    T.box((x + 0.014, y + 0.475, z + 0.01), (0.008, 0.04, 0.008), 'leaf', rot=(0, 0, -25))


def pinwheel():
    """a striped pinwheel on the right front pole: spins in the breeze"""
    px_, py_, pz_ = X1 + 0.02, 0.98, ZF + 0.005
    P = M.obj('pinwheel~sclassic@spin:axis=z:spd=0.5', pivot=(px_, py_, pz_))
    for k, col in enumerate(('fabric_red', 'rs_yellow', 'rs_blue', 'rs_green')):
        a = math.radians(90 * k)
        cx, cy = px_ + math.cos(a) * 0.045, py_ + math.sin(a) * 0.045
        P.poly([(px_, py_, pz_ + 0.01), (cx + math.cos(a + 1.57) * 0.0, cy + math.sin(a + 1.57) * 0.0, pz_ + 0.01),
                (px_ + math.cos(a) * 0.08 + math.cos(a + 1.57) * 0.05, py_ + math.sin(a) * 0.08 + math.sin(a + 1.57) * 0.05, pz_ + 0.01)],
               col, thick=0.006, normal=(0, 0, 1), tint=(1, 1, 1))
    P.box((px_, py_, pz_ + 0.016), (0.018, 0.018, 0.012), 'rs_yellow')


def forest():
    F = M.obj('cart~sforest')
    # bark slabs across the front, three courses, a little wonky; bark sides and back
    for k, (y0, y1) in enumerate(((YB, YB + 0.12), (YB + 0.11, YB + 0.23), (YB + 0.22, YT))):
        F.beam((X0 - 0.01, (y0 + y1) / 2, Z1 - 0.005), (X1 + 0.01, (y0 + y1) / 2 + rnd.uniform(-0.006, 0.006), Z1 - 0.005),
               0.045, y1 - y0, 'rs_bark', bev=0.02, drop=('back',), tint=F.tint(0.06), ends='logend_sq_a' if k != 1 else None)
    for x in (X0 + 0.012, X1 - 0.012):
        F.box((x, (YB + YT) / 2, (Z0 + Z1) / 2), (0.026, YT - YB, Z1 - Z0 - 0.04), 'rs_bark', drop=('ny',), tint=(0.85, 0.85, 0.85), uv_rot90=True)
    F.box((0, (YB + YT) / 2, Z0 + 0.012), (X1 - X0, YT - YB, 0.024), 'rs_bark', drop=('ny', 'pz'), tint=(0.8, 0.8, 0.8))
    for x in (X0 - 0.01, X1 + 0.01):  # log corner posts
        F.blk((x, (YB + YT) / 2 + 0.01, Z1 - 0.01), (0.06, YT - YB + 0.04, 0.06), 'logs', bev=0.018, axis='y', drop=('ny',), ends='logend_sq_a')
    # counter: a thick honey plank with moss creeping over the front edge
    F.blk((0, YT + 0.025, (Z0 + Z1) / 2 + 0.005), (X1 - X0 + 0.08, 0.05, Z1 - Z0 + 0.07), 'wood_honey', bev=0.016, tint=(1.0, 0.9, 0.78))
    for (x, w) in ((-0.3, 0.12), (-0.06, 0.08), (0.22, 0.14)):
        F.box((x, YT + 0.04, Z1 + 0.04), (w, 0.03, 0.03), 'rs_moss', drop=('ny',), tint=F.tint(0.06))
        F.box((x + 0.01, YT + 0.0, Z1 + 0.055), (w * 0.6, 0.04, 0.01), 'rs_moss', tint=F.tint(0.06), drop=('nz', 'py'))
    # twig poles, a little crooked, with a leaf at each knot
    for (x, z, y0, y1) in ((-0.42, -0.44, 0.0, YBK + 0.02), (0.42, -0.44, 0.0, YBK + 0.02), (X0 - 0.02, ZF - 0.02, YT, YF), (X1 + 0.02, ZF - 0.02, YT, YF)):
        F.box((x, (y0 + y1) / 2, z), (0.045, y1 - y0, 0.045), 'rs_twig', drop=('ny',),
              rot=(rnd.uniform(-1.5, 1.5), rnd.uniform(0, 40), rnd.uniform(-1.5, 1.5)), tint=F.tint(0.06))
        for yy in (y0 + 0.6 * (y1 - y0),):
            F.box((x + 0.03, yy, z + 0.01), (0.04, 0.012, 0.03), 'rs_leaf', rot=(0, 30, 25))
    # toadstools: two at the base, one on the counter corner
    for (x, z, s) in ((0.12, 0.33, 1.0), (0.2, 0.36, 0.7), (-0.33, YT + 0.0, 0.6)):
        y = 0.0 if s != 0.6 else YT + 0.05
        zz = z if s != 0.6 else -0.06
        F.box((x, y + 0.035 * s, zz), (0.03 * s, 0.07 * s, 0.03 * s), 'rs_mush_w', drop=('ny',))
        F.blk((x, y + 0.08 * s, zz), (0.1 * s, 0.035 * s, 0.1 * s), 'rs_mush', bev=0.01 * s, tint=F.tint(0.04))
        F.box((x, y + 0.105 * s, zz), (0.06 * s, 0.02 * s, 0.06 * s), 'rs_mush', drop=('ny',))
        for (dx, dz) in ((0.025, 0.02), (-0.02, -0.025)):
            F.box((x + dx * s, y + 0.118 * s, zz + dz * s), (0.016 * s, 0.006, 0.016 * s), 'rs_mush_w', drop=('ny', 'nx', 'nz'))
    # pinecones on the ground
    for (x, z) in ((-0.1, 0.42), (0.44, 0.2)):
        for k, s in enumerate((0.05, 0.04, 0.026)):
            F.box((x, 0.02 + k * 0.022, z), (s, 0.024, s * 0.9), 'rs_pine', rot=(0, 20 * k + 10, 8), tint=F.tint(0.08))
    # ferns at the base (crossed cards), moss patches instead of paving
    for (x, z, s, a) in ((-0.42, 0.22, 0.8, 0.3), (0.42, -0.3, 0.9, 1.2), (0.44, 0.38, 0.6, 2.0)):
        w, h = pt.card_size('fern_a', 110)
        for aa in (a, a + 1.6):
            F.card((x, h * s / 2, z), (w * s, h * s), 'fern_a', normal=(math.sin(aa), 0, math.cos(aa)), double=True)
    for (x, z, sx, sz, r) in ((-0.28, 0.3, 0.3, 0.22, 12), (0.3, 0.3, 0.26, 0.2, -10)):
        F.box((x, 0.008, z), (sx, 0.016, sz), 'rs_moss', rot=(0, r, 0), drop=('ny',), tint=F.tint(0.08))
    sign(F, 'resort_cone', (0.15, 0.33, Z1 + 0.024), tpu=120)
    # the leaf-shingle canopy (rides the voxel canopy part): rows of overlapping leaves on twig rafters
    T = M.obj('top~sforest', pivot=TOPP)
    for (z0, z1, y0, y1) in ((ZBK, ZR, YBK, YR), (ZR, ZF, YR, YF)):
        T.blk((0, (y0 + y1) / 2 - 0.01, (z0 + z1) / 2), (1.0, 0.035, math.hypot(z1 - z0, y1 - y0)), 'rs_shingle_green', bev=0.01,
              axis='x', rot=(-math.degrees(math.atan2(y1 - y0, z1 - z0)), 0, 0), tint=(0.8, 0.95, 0.7))
    # leaves: flat diamonds in overlapping rows down each slope (three greens), a fringe of leaf tips at the front
    def leaf(G, c, r, col, front, spin):
        sz, sy = (ZF - ZR, YF - YR) if front else (ZBK - ZR, YBK - YR)
        n = math.hypot(sz, sy)
        es = (math.sin(spin) * 1.0, sy / n * math.cos(spin), sz / n * math.cos(spin))
        ex = (math.cos(spin), -sy / n * math.sin(spin) * 0, -sz / n * math.sin(spin))
        P = [tuple(c[k] + d * r * e[k] for k in range(3)) for (d, e) in ((1, ex), (1.25, es), (-1, ex), (-0.9, es))]
        v1 = [P[1][k] - P[0][k] for k in range(3)]
        v2 = [P[2][k] - P[0][k] for k in range(3)]
        if v1[2] * v2[0] - v1[0] * v2[2] < 0:  # keep the face pointing up
            P = P[::-1]
        G.quad(P, col, tint=G.tint(0.08))

    def slope_y(z):
        return YF + (YR - YF) * (ZF - z) / (ZF - ZR) if z > ZR else YBK + (YR - YBK) * (z - ZBK) / (ZR - ZBK)
    for row, z in enumerate((0.14, 0.04, -0.06, -0.15, -0.3, -0.44)):
        for i in range(7 - row % 2):
            x = -0.45 + i * 0.15 + (0.075 if row % 2 else 0) + rnd.uniform(-0.015, 0.015)
            col = ('rs_leaf', 'rs_leaf_d', 'leaf')[(i * 2 + row) % 3]
            leaf(T, (x, slope_y(z) + 0.022, z), 0.085 + rnd.uniform(-0.01, 0.012), col, z > ZR, rnd.uniform(-0.25, 0.25))
    for i in range(9):  # leaf tips hanging off the front edge: flat diamonds facing out
        x, y, r = -0.44 + i * 0.11, YF - 0.03 - (i % 2) * 0.015, 0.045 + (i % 3) * 0.006
        P = [(x, y + r, ZF + 0.012), (x - r * 0.8, y, ZF + 0.016), (x, y - r * 1.2, ZF + 0.02), (x + r * 0.8, y, ZF + 0.016)]
        v1 = [P[1][k] - P[0][k] for k in range(3)]
        v2 = [P[2][k] - P[0][k] for k in range(3)]
        T.quad(P if v1[0] * v2[1] - v1[1] * v2[0] > 0 else P[::-1], 'rs_leaf' if i % 2 else 'rs_leaf_d', tint=T.tint(0.06))
    T.beam((-0.52, YR + 0.035, ZR), (0.52, YR + 0.035, ZR), 0.05, 0.05, 'logs', bev=0.015, ends='logend_sq_a')
    # the toadstool topper and the log sign
    TP = M.obj('topper~sforest')
    x, y, z = 0.42, YR + 0.03, ZR
    TP.blk((x, y + 0.08, z), (0.06, 0.16, 0.06), 'rs_mush_w', bev=0.012, axis='y', drop=('ny',))
    TP.blk((x, y + 0.18, z), (0.2, 0.06, 0.2), 'rs_mush', bev=0.016)
    TP.blk((x, y + 0.225, z), (0.13, 0.04, 0.13), 'rs_mush', bev=0.012, drop=('ny',))
    for (dx, dz) in ((0.06, 0.05), (-0.05, 0.06), (0.0, -0.07), (-0.07, -0.02), (0.03, 0.0)):
        TP.box((x + dx, y + 0.213 + (0.03 if abs(dx) + abs(dz) < 0.05 else 0.0), z + dz), (0.03, 0.008, 0.03), 'rs_mush_w', drop=('ny',))
    TP.box((x, y + 0.14, z), (0.1, 0.012, 0.1), 'rs_mush_w', drop=('ny',), tint=(0.9, 0.88, 0.82))  # gills
    ridge_sign('forest', 'resort_sign_ice_forest', 125, 'rs_twig')
    # jar lanterns on the front poles (fireflies flicker at night), their jars and wire handles by day
    for i, x in enumerate((X0 - 0.02, X1 + 0.02)):
        zj = ZF + 0.02
        F.box((x, 1.1, zj), (0.004, 0.08, 0.004), 'iron')
        glass_box(F, (x, 1.02, zj), (0.06, 0.08, 0.06), top=False)
        F.box((x, 1.065, zj), (0.064, 0.014, 0.064), 'brass')
        J = M.obj('jar%d~sforest@flicker:spd=%s:ph=%s' % (i, ('4.2', '3.6')[i], ('0', '0.5')[i]), pivot=(x, 1.01, zj), cast=False)
        for (dx, dy, dz) in ((-0.012, -0.01, 0.0), (0.012, 0.012, 0.01), (0.0, 0.0, -0.012)):
            J.box((x + dx, 1.01 + dy, zj + dz), (0.012, 0.012, 0.012), 'rs_firefly')


def berry():
    Bb = M.obj('cart~sberry')
    n = 7
    w = (X1 - X0 - 0.04) / n
    for i in range(n):  # plum boards above, the gingham skirt below
        x = X0 + 0.02 + w * (i + 0.5)
        Bb.box((x, YB + 0.2, Z1 - 0.012), (w - 0.008, 0.18, 0.026), 'rs_plumboard', drop=('ny', 'nz'), tint=Bb.tint(0.05), uv_rot90=True)
    Bb.box((0, YB + 0.055, Z1 + 0.012), (X1 - X0 + 0.02, 0.11, 0.012), 'rs_gingham_pink', drop=('nz',), tint=(1, 1, 1))
    for i in range(9):  # scalloped hem
        x = X0 + 0.01 + i * (X1 - X0) / 8
        Bb.box((x, YB - 0.01, Z1 + 0.012), (0.05, 0.03, 0.012), 'rs_gingham_pink', rot=(0, 0, 45), drop=('nz', 'py', 'nx'), tint=(1, 1, 1))
    for x in (X0 + 0.012, X1 - 0.012):
        Bb.box((x, (YB + YT) / 2, (Z0 + Z1) / 2), (0.024, YT - YB - 0.02, Z1 - Z0 - 0.03), 'rs_plumboard', drop=('ny',), tint=(0.85, 0.85, 0.85), uv_rot90=True)
    Bb.box((0, (YB + YT) / 2, Z0 + 0.012), (X1 - X0, YT - YB - 0.02, 0.024), 'rs_plumboard', drop=('ny', 'pz'), tint=(0.8, 0.8, 0.8))
    for y, h in ((YB + 0.115, 0.025), (YT - 0.03, 0.05)):
        Bb.blk((0, y, Z1 + 0.006), (X1 - X0 + 0.02, h, 0.03), 'rs_creamt', bev=0.008, drop=('nz',), tint=Bb.tint(0.03))
    for x in (X0, X1):
        Bb.blk((x, (YB + YT) / 2, Z1 - 0.005), (0.045, YT - YB + 0.01, 0.045), 'rs_creamt', bev=0.01, axis='y', drop=('ny',))
        Bb.box((x, (YB + YT) / 2, Z0 + 0.005), (0.045, YT - YB + 0.01, 0.045), 'rs_creamt', drop=('ny',), tint=(0.9, 0.9, 0.9))
    # a strawberry painted on the front boards, blueberries on the corners
    for (x, y, s) in ((0.16, 0.36, 1.0),):
        Bb.box((x, y, Z1 + 0.004), (0.1 * s, 0.08 * s, 0.01), 'rs_berry', drop=('nz',))
        Bb.box((x, y - 0.055 * s, Z1 + 0.004), (0.06 * s, 0.04 * s, 0.01), 'rs_berry', drop=('nz',))
        Bb.box((x, y + 0.05 * s, Z1 + 0.006), (0.08 * s, 0.02 * s, 0.01), 'rs_leaf', drop=('nz',))
        for (dx, dy) in ((-0.025, 0.01), (0.02, -0.01), (0.0, -0.04), (0.03, 0.02), (-0.015, -0.025)):
            Bb.box((x + dx * s, y + dy * s, Z1 + 0.01), (0.01, 0.01, 0.004), 'rs_seed', drop=('nz', 'nx', 'px', 'ny'))
    Bb.card((-0.12, 0.36, Z1 + 0.003), (0.16, 0.056), 'resort_stickers')
    # counter: cream with a plum edge band; jam jars and a basket of berries on it
    Bb.blk((0, YT + 0.025, (Z0 + Z1) / 2 + 0.005), (X1 - X0 + 0.08, 0.05, Z1 - Z0 + 0.07), 'rs_creamt', bev=0.014)
    Bb.box((0, YT + 0.012, Z1 + 0.042), (X1 - X0 + 0.07, 0.022, 0.006), 'rs_plumc', drop=('nz',))
    for (x, z, jam) in ((0.33, -0.07, 'rs_jam'), (0.36, 0.13, 'rs_plumc')):
        glass_box(Bb, (x, YT + 0.09, z), (0.055, 0.07, 0.055), top=False)
        Bb.box((x, YT + 0.08, z), (0.045, 0.05, 0.045), jam, drop=('ny',))
        Bb.box((x, YT + 0.135, z), (0.07, 0.02, 0.07), 'rs_gingham_red', drop=('ny',), tint=(1, 1, 1))
        Bb.box((x, YT + 0.148, z), (0.03, 0.01, 0.03), 'rs_gingham_red', tint=(0.9, 0.9, 0.9))
    # ground: a picnic basket of berries by the wheel, loose berries
    Bb.blk((0.34, 0.06, 0.38), (0.2, 0.12, 0.14), 'straw', bev=0.015, drop=('ny',), tint=(1.05, 0.95, 0.8))
    Bb.box((0.34, 0.122, 0.38), (0.18, 0.01, 0.12), 'rs_gingham_red', tint=(1, 1, 1))
    for (dx, dz, m) in ((-0.05, -0.02, 'rs_berry'), (0.0, 0.03, 'rs_blueberry'), (0.05, -0.01, 'rs_berry')):
        bump(Bb, (0.34 + dx, 0.13, 0.38 + dz), 0.04, m)
    Bb.beam((0.26, 0.12, 0.38), (0.34, 0.24, 0.38), 0.02, 0.02, 'straw', bev=0.0)
    Bb.beam((0.34, 0.24, 0.38), (0.42, 0.12, 0.38), 0.02, 0.02, 'straw', bev=0.0)
    for (x, z, m) in ((0.06, 0.4, 'rs_berry'), (-0.12, 0.33, 'rs_blueberry')):
        bump(Bb, (x, 0.0, z), 0.035, m)
    for (x, z, sx, sz, r) in ((-0.3, 0.32, 0.26, 0.2, 6), (0.02, 0.36, 0.28, 0.2, -4), (0.36, -0.12, 0.2, 0.26, -6), (-0.42, -0.12, 0.16, 0.24, 4)):
        Bb.box((x, 0.012, z), (sx, 0.024, sz), 'stone_warm', rot=(0, r, 0), drop=('ny',), tint=Bb.tint(0.06))
    # cream poles wound with a pink ribbon, a bow on each front pole (flaps)
    for (x, z, y0, y1) in ((-0.42, -0.44, 0.0, YBK + 0.02), (0.42, -0.44, 0.0, YBK + 0.02), (X0 - 0.02, ZF - 0.02, YT, YF), (X1 + 0.02, ZF - 0.02, YT, YF)):
        Bb.box((x, (y0 + y1) / 2, z), (0.035, y1 - y0, 0.035), 'rs_creamt', drop=('ny',))
        if y0 > 0:
            for k in range(3):
                Bb.box((x, y0 + 0.14 + k * 0.24, z), (0.042, 0.03, 0.042), 'rs_pink', rot=(0, 0, 14), drop=('ny', 'py'))
    for i, x in enumerate((X0 - 0.02, X1 + 0.02)):
        W = M.obj('bow%d~sberry@flap:amp=0.25:spd=%s' % (i, ('1.1', '1.3')[i]), pivot=(x, 1.18, ZF))
        W.box((x, 1.18, ZF + 0.005), (0.03, 0.03, 0.02), 'rs_berry')
        for s in (-1, 1):
            W.poly([(x, 1.18, ZF + 0.015), (x + s * 0.06, 1.21, ZF + 0.015), (x + s * 0.06, 1.15, ZF + 0.015)][::s], 'rs_berry', thick=0.01, normal=(0, 0, 1), tint=(1, 1, 1))
            W.box((x + s * 0.02, 1.13, ZF + 0.01), (0.014, 0.06, 0.008), 'rs_berry_d', rot=(0, 0, s * 15))
    # pink / cream striped canopy, plum scallops with a berry on every other one
    T = M.obj('top~sberry', pivot=TOPP)
    for (z0, z1, y0, y1) in ((ZBK, ZR, YBK, YR), (ZR, ZF, YR, YF)):
        T.blk((0, (y0 + y1) / 2, (z0 + z1) / 2), (1.02, 0.05, math.hypot(z1 - z0, y1 - y0) + 0.02), 'rs_stripe_pink', bev=0.015,
              axis='x', rot=(-math.degrees(math.atan2(y1 - y0, z1 - z0)), 0, 0), tint=(1, 1, 1), uv_off=(-0.55, 0))
    T.blk((0, YR + 0.025, ZR), (1.05, 0.04, 0.06), 'rs_plumc', bev=0.012, axis='x')
    for i in range(10):
        x = -0.45 + i * 0.1
        T.box((x, YF - 0.04, ZF + 0.005), (0.094, 0.1, 0.018), 'rs_plumc', tint=T.tint(0.04), drop=('nz', 'py', 'nx', 'px'))
        if i % 2 == 0:
            T.box((x, YF - 0.1, ZF + 0.01), (0.034, 0.03, 0.03), 'rs_berry', drop=('nz',))
    # the strawberry topper (bobs on its spring) and the berry sign
    x, y, z = 0.42, YR + 0.02, ZR
    TP = M.obj('topper~sberry@bob:amp=0.02:spd=0.7', pivot=(x, y, z))
    TP.box((x, y + 0.02, z), (0.02, 0.06, 0.02), 'chrome', drop=('ny',))
    for k, (s, h) in enumerate(((0.08, 0.05), (0.15, 0.06), (0.17, 0.07), (0.13, 0.05))):
        TP.blk((x, y + 0.07 + sum(hh for _, hh in ((0.08, 0.05), (0.15, 0.06), (0.17, 0.07), (0.13, 0.05))[:k]) + h / 2, z), (s, h, s), 'rs_berry',
               bev=0.012, drop=('ny',) if k else (), tint=(1.0 - 0.04 * k, 1, 1))
    for (dx, dy, dz) in ((0.085, 0.15, 0.0), (-0.085, 0.17, 0.02), (0.0, 0.13, 0.085), (0.04, 0.2, 0.075)):
        TP.box((x + dx, y + dy, z + dz), (0.014, 0.014, 0.014), 'rs_seed', drop=('ny', 'py'))
    for a in range(5):
        t = math.radians(72 * a)
        TP.box((x + math.cos(t) * 0.05, y + 0.31, z + math.sin(t) * 0.05), (0.07, 0.016, 0.03), 'rs_leaf', rot=(0, -math.degrees(t), 12))
    TP.box((x, y + 0.34, z), (0.02, 0.05, 0.02), 'rs_leaf_d')
    ridge_sign('berry', 'resort_sign_ice_berry', 130, 'rs_creamt')


for v in range(3):
    cart_classic(v)
    top_classic(v)
cart_classic_trim()
ridge_sign('classic', 'resort_sign_ice', 130, 'chrome')
topper_classic()
pinwheel()
bulbs('bulbsA~sclassic@blink:spd=0.7:amp=0.6', 'rs_bulb', BULB_X[0::2])
bulbs('bulbsB~sclassic@blink:spd=0.7:amp=0.6:ph=0.5', 'rs_bulb', BULB_X[1::2])
forest()
berry()
# the string-light wire + sockets: one node shared by classic and berry (a '+' skin list); day bulbs per skin
BW = M.obj('wire~sclassic+berry')
BW.beam((X0 - 0.02, YW, ZF - 0.02), (X1 + 0.02, YW, ZF - 0.02), 0.008, 0.008, 'soot', bev=0.0, sag=0.06, segs=4)
for x in BULB_X:
    y = YW - 0.06 * (1 - (x / 0.36) ** 2) - 0.02
    BW.box((x, y, ZF - 0.02), (0.016, 0.014, 0.016), 'soot', drop=('py', 'nz'))
BD = M.obj('daybulbs~sberry')
for x in BULB_X:
    y = YW - 0.06 * (1 - (x / 0.36) ** 2) - 0.02
    BD.box((x, y - 0.024, ZF - 0.02), (0.024, 0.03, 0.024), 'rs_pink', tint=(1.0, 0.9, 0.95), drop=('py', 'nz'))
bulbs('pinkA~sberry@blink:spd=0.6:amp=0.6', 'rs_pinkbulb', BULB_X[0::2])
bulbs('pinkB~sberry@blink:spd=0.6:amp=0.6:ph=0.5', 'rs_pinkbulb', BULB_X[1::2])
tufts(B, [(-0.47, 0.02), (0.47, 0.44), (-0.46, -0.44)], s=0.8)

finish(M, ID, 48, ao_dist=0.32, ao_strength=0.4, base_dark=0.92)  # detail level 2 stall: 3 skins + 3 classic colour variants
