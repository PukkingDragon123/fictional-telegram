"""Birdhouse tower (woodwork `wd_birdhouse`, woodworkModels.js, 1 x 1), painted blocky (tools/blender/STYLE.md).
Three bird apartments staggered up an octagon log pole on a stone base, as in the voxel (variant 0's
colours): a blue house with a red roof low on the left (y 0.6), a yellow one with a blue roof on the right
(y 1.2) and a salmon one with a green roof on top (y 1.9) under a gold finial. Gables face the front, round
doors with perches, a window box on the bottom flat, and the residents: a chickadee (anim0), a bluebird
(anim1) and a robin peeking out of the top door (anim2), the voxel's three 'bob' parts in order."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'wd_birdhouse', 15
pt.MATS.setdefault('deco_wbh_blue', ('boards', 'lit', 0x8ac0d8))
pt.MATS.setdefault('deco_wbh_yellow', ('boards', 'lit', 0xffd040))
pt.MATS.setdefault('deco_wbh_salmon', ('boards', 'lit', 0xff9a88))
pt.MATS.setdefault('deco_wbh_rroof', ('shingles', 'lit', 0xffffff))
pt.MATS.setdefault('deco_wbh_broof', ('shingles_slate', 'lit', 0xa8c0ff))
pt.MATS.setdefault('deco_wbh_groof', ('shingles_green', 'lit', 0xffffff))
M = pt.Model(ID, seed=109)
B = M.obj('body')
BIRDS = [M.obj('anim0', pivot=(-0.225, 0.825, 0.275)), M.obj('anim1', pivot=(0.125, 1.425, 0.275)),
         M.obj('anim2', pivot=(-0.025, 2.075, 0.225))]
rnd = M.rng
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def house(x0, y0, h, wall, roof, door_x, door_y):
    """walls x0..x0+0.4, y0..y0+h, z -0.2..0.2; a 45 degree roof with its gable to the front; a round door + perch"""
    cx, top = x0 + 0.2, y0 + h
    B.blk((cx, y0 + h / 2, 0), (0.4, h, 0.4), wall, bev=0.012, tint=(1, 1, 1), uv_rot90=True)
    B.box((cx, y0 + 0.02, 0), (0.43, 0.04, 0.43), 'wood_deep')
    for (z, nz) in ((0.2, 1), (-0.2, -1)):
        pts = [(x0, top, z), (x0 + 0.4, top, z), (cx, top + 0.24, z)]
        B.poly(pts if nz > 0 else pts[::-1], wall, normal=(0, 0, nz), tint=(0.92, 0.92, 0.92))
    for s in (-1, 1):
        B.box((cx + s * 0.13, top + 0.15, 0.05), (0.42, 0.05, 0.54), roof, rot=(0, 0, -s * 45), tint=(1, 1, 1))
    B.box((cx, top + 0.3, 0.05), (0.07, 0.05, 0.56), roof, tint=(0.8, 0.78, 0.78))
    hole = [(door_x + math.cos(math.radians(22.5 + 45 * i)) * 0.055 * K, door_y + math.sin(math.radians(22.5 + 45 * i)) * 0.06 * K)
            for i in range(8)]
    B.poly([(x, y, 0.203) for (x, y) in hole], 'soot', normal=(0, 0, 1))
    B.blk((door_x, door_y - 0.11, 0.26), (0.03, 0.03, 0.12), 'wood_deep', bev=0.006, axis='z')


# ------------------------------------------------------------------ stone base, the log pole, brackets
B.blk((-0.0, 0.05, 0.0), (0.42, 0.1, 0.4), 'stone', bev=0.03, wonk=0.01, rot=(0, 8, 0), drop=('ny',), tint=B.tint(0.06))
B.lathe((0, 0.1, 0), [(0.11 * K, 0.0), (0.1 * K, 2.2)], 'logs', uv='cylY90', tint=(0.95, 0.88, 0.85), **OCT)
B.blk((-0.0, 0.55, 0), (0.4, 0.06, 0.2), 'wood_dark', bev=0.012)
B.blk((0.1, 1.15, 0), (0.2, 0.06, 0.2), 'wood_dark', bev=0.012)
# ------------------------------------------------------------------ the three houses
house(-0.4, 0.6, 0.4, 'deco_wbh_blue', 'deco_wbh_rroof', -0.2, 0.86)
house(0.0, 1.2, 0.4, 'deco_wbh_yellow', 'deco_wbh_broof', 0.2, 1.46)
house(-0.2, 1.9, 0.3, 'deco_wbh_salmon', 'deco_wbh_groof', 0.0, 2.06)
B.blk((-0.0, 2.55, 0.0), (0.07, 0.07, 0.07), 'brass', bev=0.02, rot=(0, 45, 0), tint=(1.2, 1.1, 0.8))  # gold finial
B.box((-0.0, 2.61, 0.0), (0.025, 0.05, 0.025), 'brass', tint=(1.3, 1.2, 0.9))
# window box on the bottom flat
B.blk((-0.32, 0.67, 0.23), (0.15, 0.05, 0.05), 'wood_dark', bev=0.008)
for (x, m, t) in ((-0.36, 'fabric_red', (1, 1, 1)), (-0.32, 'leaf', (1, 1, 1)), (-0.28, 'duck', (1, 1, 1))):
    B.blk((x, 0.715, 0.23), (0.04, 0.045, 0.04), m, bev=0.01, tint=t)
# ------------------------------------------------------------------ the residents
# chickadee (anim0): grey back, buff belly, black cap and bib, white cheeks
G, (bx, by, bz) = BIRDS[0], (-0.225, 0.8, 0.29)
G.blk((bx, by, bz), (0.09, 0.07, 0.075), 'trim', bev=0.02, tint=(0.62, 0.62, 0.66))
G.blk((bx + 0.01, by + 0.06, bz + 0.005), (0.07, 0.06, 0.065), 'enamel', bev=0.018)
G.box((bx + 0.01, by + 0.085, bz + 0.005), (0.074, 0.025, 0.07), 'soot')
G.box((bx + 0.01, by + 0.06, bz + 0.04), (0.014, 0.014, 0.006), 'soot')
G.blk((bx - 0.065, by + 0.005, bz - 0.01), (0.06, 0.022, 0.035), 'trim', bev=0.006, rot=(0, 0, 15), tint=(0.42, 0.42, 0.46))
# bluebird (anim1): blue back, orange breast
G, (bx, by, bz) = BIRDS[1], (0.125, 1.42, 0.29)
G.blk((bx, by, bz), (0.09, 0.075, 0.075), 'fabric_blue', bev=0.02, tint=(0.75, 0.85, 1.05))
G.box((bx + 0.01, by - 0.005, bz + 0.036), (0.06, 0.05, 0.012), 'beer', tint=(1.05, 0.8, 0.6))
G.blk((bx + 0.025, by + 0.06, bz), (0.065, 0.06, 0.065), 'fabric_blue', bev=0.018, tint=(0.8, 0.9, 1.1))
G.box((bx + 0.04, by + 0.065, bz + 0.034), (0.014, 0.014, 0.006), 'soot')
G.box((bx + 0.065, by + 0.055, bz), (0.022, 0.012, 0.014), 'soot')
G.blk((bx - 0.065, by + 0.005, bz - 0.005), (0.06, 0.022, 0.035), 'fabric_blue', bev=0.006, rot=(0, 0, 15), tint=(0.45, 0.5, 0.75))
# robin (anim2): brown head and an orange-red breast peeking out of the top door, a yellow beak
G, (bx, by, bz) = BIRDS[2], (-0.0, 2.06, 0.215)
G.blk((bx, by - 0.03, bz), (0.075, 0.045, 0.03), 'clay', bev=0.01, tint=(1.15, 0.9, 0.75))
G.blk((bx, by + 0.025, bz + 0.005), (0.07, 0.06, 0.04), 'trim', bev=0.014, tint=(0.42, 0.34, 0.3))
G.box((bx, by + 0.02, bz + 0.035), (0.025, 0.016, 0.03), 'duck', tint=(1.1, 0.9, 0.6))
for s in (-1, 1):
    G.box((bx + s * 0.018, by + 0.04, bz + 0.026), (0.012, 0.012, 0.004), 'enamel')
# ------------------------------------------------------------------ flowers and grass round the base
fw_, fh_ = pt.card_size('flowers_b', 64)
for (x, z, a) in ((0.18, 0.2, 0.3), (-0.22, 0.18, -0.4)):
    B.card((x, fh_ * 0.4, z), (fw_ * 0.4, fh_ * 0.8), 'flowers_b', normal=(math.sin(a), 0, math.cos(a)), double=True)
for (x, z, c) in ((-0.36, 0.3, 'deco_tuft_a'), (0.32, -0.26, 'deco_tuft_b'), (0.3, 0.32, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
