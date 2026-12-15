"""Cottage mailbox (decor `mailbox`, decorModels.js mailbox, 1 x 1), detail level 2, three skins, ambient life only
(tools/blender/STYLE.md "Detail level 2", "Skins", "Ambient life"). [v34 skins: the resort helper's redo, by leave]

A tunnel-top box along z on a braced post over a little stone foot: the flat -x side of the box carries the
'sticker:ebuy' decal (x -0.254, y 0.895, z -0.262), a board behind the 'plank:reynard' name plank (front z -0.05,
0.8 x 0.25 at y 0.3), a door with a latch at +z, the flag UP on the +x side (it wobbles), a letter poking out the
back (it flutters), a parcel slip and stamps, flowers nodding at the foot.

    classic  red box, darker door + brass latch, red tin flag, a wooden post and brace, a dark name board
    forest   a hollow log on a forked branch, moss and a toadstool shelf, a leaf on a twig for a flag, a split
             log name board, a snail, a fern
    berry    pink box with a cream door and a heart latch, a strawberry flag on a stick, a cream post with a
             gingham bow, a cream name board with pink trim, a butterfly that bobs
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

pt.MATS.setdefault('deco_mail_red', ('boards', 'lit', 0xd23a2e))
pt.MATS.setdefault('deco_mail_redd', ('boards', 'lit', 0xa82a22))

ID = 'mailbox'
M, B, G, rnd = model(ID, seed=74)
CX, YC, R = -0.05, 0.91, 0.2  # the box: centre line x / y, half width (flat sides at x -0.25 / 0.15)
ZB, ZF = -0.45, 0.36  # its back / front (door) ends

# the tunnel profile: (y, x offset) pairs round the box centre line, as pt.prism takes them
PROF = [(0.8, -R), (1.02, -R), (1.02 + R * 0.55, -R * 0.72), (1.02 + R * 0.88, -R * 0.36), (1.02 + R * 0.95, 0.0),
        (1.02 + R * 0.88, R * 0.36), (1.02 + R * 0.55, R * 0.72), (1.02, R), (0.8, R)]


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ====================================================================== shared
for (x, z, s, r) in ((-0.12, -0.2, 0.12, 10), (0.04, -0.14, 0.1, -20), (-0.2, -0.06, 0.09, 35), (0.06, -0.3, 0.09, 60), (-0.1, 0.0, 0.08, -40)):
    B.blk((x, s * 0.3, z), (s, s * 0.6, s * 0.85), 'stone', bev=0.02, rot=(0, r, 0), wonk=0.006, drop=('ny',), tint=B.tint(0.08))
# the letter poking out of the back slot flutters; a parcel slip tucked under the latch; stamps
L = M.obj('letter@flap:amp=0.14:spd=1.1', pivot=(CX + 0.02, 1.0, ZB - 0.01))
L.box((CX + 0.02, 1.05, ZB - 0.025), (0.18, 0.12, 0.008), 'paper', rot=(-8, 0, 6), tint=(1.02, 0.98, 0.9))
L.card((CX + 0.02, 1.05, ZB - 0.03), (0.11, 0.08), 'resort_letters', normal=(0, 0, -1))
B.card((CX + 0.1, 0.86, ZF + 0.035), (0.048, 0.054), 'resort_stamp')
# flowers at the foot nod in the breeze; grass
w, h = pt.card_size('flowers_a', 110)
FW = M.obj('flowers@sway:amp=0.1:spd=0.5', pivot=(0.16, 0.0, 0.14))
FW.card((0.16, h / 2, 0.14), (w * 0.8, h), 'flowers_a', normal=(0.4, 0, 1), double=True)
FW2 = M.obj('flowers2@sway:amp=0.08:spd=0.6:ph=0.4', pivot=(-0.3, 0.0, -0.32))
FW2.card((-0.3, h / 2, -0.32), (w * 0.7, h), 'flowers_b', normal=(-1, 0, 0.3), double=True)
for (x, z, c) in ((-0.38, 0.2, 'deco_tuft_a'), (0.32, -0.36, 'deco_tuft_b'), (0.3, 0.36, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))


def flag(skin, build):
    """the flag (UP) on its pivot bolt on the +x side: wobbles a little in the wind"""
    F = M.obj('flag~s%s@sway:axis=x:amp=0.05:spd=0.45' % skin, pivot=(0.175, 0.9, -0.1))
    build(F)


# ====================================================================== classic
C = M.obj('box~sclassic')
C.blk((CX, 0.45, -0.15), (0.19, 0.74, 0.19), 'wood', bev=0.02, axis='y', drop=('ny',), tint=C.tint(0.05, (0.95, 0.85, 0.75)))
for y in (0.25, 0.55):  # grain rings on the post
    C.box((CX, y, -0.15 + 0.097), (0.16, 0.012, 0.004), 'wood_dark', drop=('nz',))
C.blk((CX, 0.76, -0.15), (0.42, 0.06, 0.36), 'wood_dark', bev=0.015)
C.beam((CX - 0.07, 0.52, -0.06), (CX - 0.07, 0.75, -0.26), 0.04, 0.04, mat='wood_dark', bev=0.008)
C.blk((CX, 0.3, -0.075), (0.84, 0.29, 0.045), 'wood_dark', bev=0.012, tint=(0.9, 0.85, 0.8))  # the name board
for x in (CX - 0.34, CX + 0.34):
    C.box((x, 0.3, -0.051), (0.025, 0.025, 0.004), 'iron', drop=('nz',))
C.prism((CX, 0, ZB), (CX, 0, ZF), PROF, 'deco_mail_red', tint=(1, 1, 1), wonk=0.002)
C.prism((CX, 0, ZB - 0.01), (CX, 0, ZB + 0.02), [(y - 0.012 if y > 0.9 else y - 0.01, z * 1.06) for (y, z) in PROF], 'deco_mail_redd', tint=(1, 1, 1))
for z in (-0.2, 0.1):  # rivet bands round the tunnel
    C.prism((CX, 0, z), (CX, 0, z + 0.016), [(y + (0.006 if y > 0.9 else -0.004), zz * 1.03) for (y, zz) in PROF], 'deco_mail_redd',
            tint=(0.95, 0.95, 0.95))
C.prism((CX, 0, ZF), (CX, 0, ZF + 0.03), [(y + (0.01 if y < 0.9 else 0.012), z * 1.07) for (y, z) in PROF], 'deco_mail_redd', tint=(1, 1, 1))
C.blk((CX, 1.06, ZF + 0.04), (0.05, 0.03, 0.03), 'brass', bev=0.008)
C.box((CX, 1.0, ZF + 0.04), (0.018, 0.08, 0.018), 'brass')
C.box((CX - 0.12, 0.83, ZF + 0.03), (0.04, 0.03, 0.012), 'iron', drop=('nz',))  # hinge
flag('classic', lambda F: (
    F.blk((0.175, 1.1, -0.1), (0.03, 0.46, 0.03), 'iron', bev=0.008, axis='y'),
    F.blk((0.17, 0.9, -0.1), (0.03, 0.05, 0.05), 'iron', bev=0.008),
    F.poly([(0.19, 1.34, -0.09), (0.19, 1.34, 0.12), (0.19, 1.27, 0.15), (0.19, 1.2, 0.12), (0.19, 1.2, -0.09)], 'fabric_red',
           thick=0.016, normal=(1, 0, 0), tint=(1.1, 1.0, 1.0))))

# ====================================================================== forest: a hollow log on a forked branch
Fo = M.obj('box~sforest')
Fo.blk((CX, 0.42, -0.15), (0.13, 0.84, 0.13), 'rs_twig', bev=0.03, axis='y', drop=('ny',), tint=(1.1, 1.0, 0.9))
for s in (-1, 1):  # the fork cradling the log
    Fo.beam((CX, 0.62, -0.15), (CX + s * 0.17, 0.8, -0.15 + s * 0.02), 0.06, 0.06, 'rs_twig', bev=0.015, tint=(1.05, 0.95, 0.85))
Fo.box((CX - 0.07, 0.4, -0.08), (0.05, 0.016, 0.05), 'rs_mush', drop=('ny',))  # a bracket fungus shelf on the post
Fo.box((CX - 0.05, 0.47, -0.08), (0.04, 0.014, 0.04), 'rs_mush_d', drop=('ny',))
Fo.blk((CX, 0.3, -0.075), (0.86, 0.3, 0.05), 'logs', bev=0.02, tint=(0.95, 0.9, 0.85), ends='logend_sq_b')  # the split log name board
oct_prism(Fo, (CX, YC, ZB), (CX, YC, ZF), R, 'rs_bark', tint=(1.0, 0.95, 0.9))
Fo.card((CX, YC, ZB - 0.002), (0.38, 0.38), 'logend_sq_a', normal=(0, 0, -1))
oct_prism(Fo, (CX, YC, ZF), (CX, YC, ZF + 0.025), R * 0.86, 'wood_honey', tint=(1.0, 0.9, 0.78))  # the round lid
Fo.box((CX, YC + 0.1, ZF + 0.035), (0.05, 0.03, 0.02), 'rs_twig')
for (x, z, w, d) in ((CX - 0.05, -0.2, 0.22, 0.16), (CX + 0.06, 0.12, 0.14, 0.12)):  # moss on top
    Fo.box((x, YC + R + 0.005, z), (w, 0.02, d), 'rs_moss', drop=('ny',), tint=Fo.tint(0.08))
Fo.box((CX - 0.16, YC + 0.17, 0.0), (0.03, 0.04, 0.1), 'rs_moss', rot=(0, 0, 40), drop=('ny',))
for (z, s) in ((0.22, 1.0), (0.28, 0.7)):  # toadstools on the log
    Fo.box((CX + 0.04, YC + R + 0.03 * s, z), (0.024 * s, 0.06 * s, 0.024 * s), 'rs_mush_w', drop=('ny',))
    Fo.blk((CX + 0.04, YC + R + 0.065 * s, z), (0.08 * s, 0.028 * s, 0.08 * s), 'rs_mush', bev=0.008 * s)
Fo.box((CX - 0.265, 0.72, 0.15), (0.03, 0.04, 0.05), 'rs_pine', drop=('px',))  # a snail on the log's side, under the sticker
Fo.box((CX - 0.27, 0.745, 0.14), (0.012, 0.02, 0.012), 'rs_mush_w', drop=('px',))
w, h = pt.card_size('fern_a', 110)
for aa in (0.6, 2.2):
    Fo.card((0.3, h * 0.8 / 2, 0.1), (w * 0.8, h * 0.8), 'fern_a', normal=(math.sin(aa), 0, math.cos(aa)), double=True)
flag('forest', lambda F: (
    F.beam((0.17, 0.88, -0.1), (0.2, 1.3, -0.08), 0.022, 0.022, 'rs_twig', bev=0.0),
    F.poly([(0.21, 1.33, -0.07), (0.21, 1.3, 0.05), (0.21, 1.24, 0.14), (0.21, 1.2, 0.04), (0.21, 1.22, -0.06)], 'rs_leaf',
           thick=0.012, normal=(1, 0, 0)),
    F.box((0.22, 1.25, 0.02), (0.006, 0.006, 0.16), 'rs_leaf_d', rot=(-20, 0, 0))))

# ====================================================================== berry: pink box, strawberry flag
Bb = M.obj('box~sberry')
Bb.box((CX, 0.45, -0.15), (0.15, 0.74, 0.15), 'rs_creamt', drop=('ny',))
for y in (0.2, 0.36, 0.52):  # pink candy stripes round the post
    Bb.box((CX, y, -0.15), (0.16, 0.05, 0.16), 'rs_pink', rot=(0, 0, 12), drop=('ny', 'py'))
Bb.box((CX, 0.76, -0.15), (0.42, 0.05, 0.36), 'rs_creamt', drop=('ny',), tint=(0.95, 0.92, 0.9))
Bb.blk((CX, 0.3, -0.075), (0.84, 0.29, 0.045), 'rs_creamt', bev=0.012)  # the name board, pink trim
for y in (0.15, 0.45):
    Bb.box((CX, y, -0.05), (0.86, 0.02, 0.012), 'rs_pink', drop=('nz',))
Bb.prism((CX, 0, ZB), (CX, 0, ZF), PROF, 'rs_pinkb', tint=(1.0, 0.72, 0.84), wonk=0.002)
Bb.prism((CX, 0, ZB - 0.01), (CX, 0, ZB + 0.02), [(y - 0.012 if y > 0.9 else y - 0.01, z * 1.06) for (y, z) in PROF], 'rs_creamt', tint=(1, 1, 1))
Bb.prism((CX, 0, ZF), (CX, 0, ZF + 0.03), [(y + (0.01 if y < 0.9 else 0.012), z * 1.07) for (y, z) in PROF], 'rs_creamt', tint=(1, 1, 1))
for (dx, s) in ((-0.014, 1), (0.014, -1)):  # a heart latch
    Bb.box((CX + dx, 1.07, ZF + 0.04), (0.03, 0.03, 0.012), 'rs_berry', rot=(0, 0, 45 * s), drop=('nz',))
Bb.box((CX, 1.055, ZF + 0.04), (0.03, 0.03, 0.012), 'rs_berry', rot=(0, 0, 45), drop=('nz',))
for k in range(5):  # polka dots on the +x side
    Bb.box((0.152, 0.86 + (k % 2) * 0.08, -0.36 + k * 0.15), (0.004, 0.03, 0.03), 'rs_creamt', drop=('nx',))
Bb.box((CX - 0.03, 0.6, -0.05), (0.1, 0.05, 0.02), 'rs_gingham_red', drop=('nz',), tint=(1, 1, 1))  # a gingham bow on the post
for s in (-1, 1):
    Bb.box((CX - 0.03 + s * 0.05, 0.6, -0.045), (0.05, 0.06, 0.012), 'rs_gingham_red', rot=(0, 0, s * 20), tint=(1, 1, 1))
flag('berry', lambda F: (
    F.box((0.175, 1.1, -0.1), (0.022, 0.46, 0.022), 'rs_creamt'),
    F.blk((0.17, 0.9, -0.1), (0.03, 0.05, 0.05), 'rs_creamt', bev=0.008),
    F.blk((0.19, 1.31, -0.1), (0.03, 0.1, 0.1), 'rs_berry', bev=0.015),
    F.blk((0.19, 1.24, -0.1), (0.03, 0.07, 0.07), 'rs_berry', bev=0.012),
    [F.box((0.207, 1.24 + dy, -0.1 + dz), (0.004, 0.012, 0.012), 'rs_seed', drop=('nx',)) for (dy, dz) in ((0.06, 0.03), (0.03, -0.025), (0.0, 0.015), (0.08, -0.02))],
    F.box((0.19, 1.37, -0.1), (0.03, 0.02, 0.12), 'rs_leaf', drop=('ny',))))
BF = M.obj('butterfly~sberry@bob:amp=0.03:spd=0.8', pivot=(0.26, 0.55, 0.22))
for s in (-1, 1):
    BF.poly([(0.26, 0.55, 0.22), (0.26 + s * 0.06, 0.6, 0.24), (0.26 + s * 0.05, 0.52, 0.21)], 'rs_pink', thick=0.004, normal=(0, 0.3, 1))
BF.box((0.26, 0.55, 0.22), (0.01, 0.01, 0.03), 'soot')

finish(M, ID, 24, ao_dist=0.35, ao_strength=0.45, base_dark=0.9)  # detail level 2 prop: 3 skins
