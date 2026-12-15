"""Twig arch (woodwork `wd_arch`, woodworkModels.js, 2 x 1), painted blocky (tools/blender/STYLE.md).
Three birch twigs twisting round each other up the left post (x -0.725), round a half-circle arch (centre
y 1.225, r 0.725) and down the right post, as in the voxel; fern fronds and leaves woven in, fiddleheads
curling at the feet, stepping stones through the middle, and a fairy-light wire along the front of the
arch with warm bulbs in two twinkling sets (anim0 / anim1, the voxel's two 'twinkle' parts)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402
from mathutils import Vector  # noqa: E402  (after pt: bpy brings mathutils)

ID, BUDGET_KB = 'wd_arch', 15
M = pt.Model(ID, seed=110)
B = M.obj('body')
SETS = [M.obj('anim0', pivot=(0, 1.2, 0)), M.obj('anim1', pivot=(0, 1.2, 0))]
rnd = M.rng
CX, CY, R, ZC = 0.0, 1.225, 0.725, 0.0
TW = 4.2  # twist, radians per unit of length
ARC = math.pi * R


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def on_arch(seg, s, oy=0.0):
    """centre-line point + outward normal (x, y) at length s along a segment ('L' up the left post, 'A' over, 'R' down)"""
    if seg == 'L':
        return (CX - R, s), (-1.0, 0.0)
    if seg == 'A':
        th = math.pi - s / R
        return (CX + R * math.cos(th), CY + R * math.sin(th)), (math.cos(th), math.sin(th))
    return (CX + R, CY - s), (1.0, 0.0)


def bend_onto(seg, s0, k, amp=(0.05, 0.06)):
    def fn(p):
        s, oy, oz = p.x, p.y, p.z
        ph = (s0 + s) * TW + k * 2 * math.pi / 3
        oy += math.cos(ph) * amp[0]
        oz += math.sin(ph) * amp[1]
        (px, py), (nx, ny) = on_arch(seg, s)
        return Vector((px + nx * oy, py + ny * oy, ZC + oz))
    return fn


# ------------------------------------------------------------------ three birch twigs: up, over and down, twisting round each other
for k in range(3):
    t = (1.0, 0.96, 0.92)[k]
    for (seg, L, rings, s0) in (('L', CY, 4, 0.0), ('A', ARC, 11, CY), ('R', CY, 4, CY + ARC)):
        mk = B.mark()
        B.cyl((0, 0, 0), (L, 0, 0), 0.032, 'birch', sides=5, rings=rings, caps=(seg != 'A'), tint=(1.3 * t, 1.3 * t, 1.26 * t), uv='cyl')
        B.warp(mk, bend_onto(seg, s0, k))
# ------------------------------------------------------------------ leaves woven in, ferns and fiddleheads at the feet
for (seg, s, side) in (('L', 0.55, 1), ('L', 0.95, -1), ('A', 0.25, 1), ('A', 0.7, -1), ('A', 1.15, 1), ('A', 1.55, -1), ('A', 2.0, 1),
                       ('R', 0.3, -1), ('R', 0.75, 1)):
    (px, py), (nx, ny) = on_arch(seg, s)
    a = math.degrees(math.atan2(ny, nx))
    B.box((px + nx * 0.02, py + ny * 0.02, side * 0.085), (0.1, 0.05, 0.03), 'leaf' if side > 0 else 'leaf_dark',
          rot=(0, 0, a + 30 * side), tint=B.tint(0.08))
fw_, fh_ = pt.card_size('fern_a', 96)
for (x, z, a) in ((-0.8, 0.14, 0.4), (-0.78, -0.14, -0.5), (0.8, 0.12, -0.3), (0.75, -0.15, 0.6)):
    B.card((x, fh_ * 0.7 / 2, z), (fw_ * 0.7, fh_ * 0.7), 'fern_a', normal=(math.sin(a), 0, math.cos(a)), double=True)
for x0 in (-0.86, 0.68):  # fiddlehead: a stem with a curl on top
    B.box((x0, 0.11, 0.17), (0.03, 0.22, 0.03), 'leaf', tint=(1.1, 1.15, 1.0))
    B.blk((x0 + 0.03, 0.24, 0.17), (0.07, 0.06, 0.035), 'leaf_dark', bev=0.015, tint=(1.1, 1.2, 1.0))
    B.box((x0 + 0.055, 0.205, 0.17), (0.03, 0.03, 0.03), 'leaf', tint=(1.15, 1.2, 1.0))
# ------------------------------------------------------------------ stepping stones through the middle
for (x, z, a) in ((-0.075, 0.3, 10), (0.075, 0.13, -15), (-0.03, -0.08, 25), (0.11, -0.3, -5)):
    B.blk((x, 0.018, z), (0.2, 0.04, 0.14), 'stone', bev=0.015, wonk=0.008, rot=(0, a, 0), drop=('ny',), tint=B.tint(0.07))
# ------------------------------------------------------------------ the fairy-light wire (body) and two twinkling sets of bulbs
WZ = 0.11
mk = B.mark()
B.cyl((0, 0, 0), (ARC, 0, 0), 0.007, 'soot', sides=4, rings=12, caps=False, tint=(1.4, 1.5, 1.3))


def sag(s):  # the voxel's (sin(a * 0.35) + 1) * 0.8 fine voxels, a in degrees round the arch
    return (math.sin((180 - math.degrees(s / R)) * 0.35) + 1) * 0.04


def wire(p):
    s = p.x
    (px, py), (nx, ny) = on_arch('A', s)
    rr = -0.075 - sag(s) + p.y
    return Vector((px + nx * rr, py + ny * rr, WZ + p.z))


B.warp(mk, wire)
WARM = [(1.0, 1.0, 0.85), (1.0, 0.85, 0.55), (1.0, 1.0, 1.0)]
n = 0
for k in range(11):
    s = ARC * (k + 0.5) / 11
    (px, py), (nx, ny) = on_arch('A', s)
    rr = -0.075 - sag(s) - 0.035
    SETS[k & 1].box((px + nx * rr, py + ny * rr, WZ), (0.04, 0.045, 0.04), 'lamp', rot=(0, 0, math.degrees(math.atan2(ny, nx)) - 90),
                    tint=WARM[k % 3])
for sx in (-1, 1):
    for j, y in enumerate((0.3, 0.7, 1.1)):
        SETS[(j + (sx > 0)) & 1].box((CX + sx * (R - 0.08), y, WZ - 0.03), (0.04, 0.045, 0.04), 'lamp', tint=WARM[j % 3])
for (x, z, c) in ((-0.3, 0.32, 'deco_tuft_a'), (0.32, 0.36, 'deco_tuft_b'), (-0.25, -0.3, 'deco_tuft_b'), (0.3, -0.12, 'deco_tuft_a'),
                  (-0.95, 0.3, 'deco_tuft_b'), (0.95, -0.3, 'deco_tuft_a')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
