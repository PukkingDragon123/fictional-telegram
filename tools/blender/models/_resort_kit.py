"""Shared bits for the resort helper's painted models (tools/blender/models/<type>.py, resort list).
Files starting with '_' are skipped by build_all.py: this is a module, not a model.

    from _resort_kit import *          # pt, bk, Vector, math + the helpers below

Extra colours ride on the shared textures (materials merge by texture + kind, the colour is in the
vertex colours), so they cost nothing at runtime. Cards come from tex/cards_resort (sheets/resort.py).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import pt  # noqa: E402
import blocky as bk  # noqa: E402
from mathutils import Vector  # noqa: E402

__all__ = ['pt', 'bk', 'Vector', 'math', 'model', 'finish', 'sign', 'tuft', 'tufts', 'stripes', 'oct_canopy',
           'beaver_bust', 'fw', 'post', 'crate', 'rope', 'glass_box', 'oct_prism']

# this helper's tiling textures (written by sheets/resort.py): 8 px strips, 64 texels / unit
for _t in ('resort_stripes_red', 'resort_stripes_blue', 'resort_stripes_green'):
    pt.TEX[_t] = (64, 64, 64)
pt.MATS.update({
    'rs_stripe_red': ('resort_stripes_red', 'lit', 0xffffff), 'rs_shingle_cedar': ('shingles_cedar', 'lit', 0xffffff),
    'rs_shingle_green': ('shingles_green', 'lit', 0xffffff), 'rs_shingle_slate': ('shingles_slate', 'lit', 0xffffff),
    'rs_shingle_teal': ('shingles_teal', 'lit', 0xffffff), 'rs_thatch': ('shingles_thatch', 'lit', 0xffffff), 'rs_stripe_blue': ('resort_stripes_blue', 'lit', 0xffffff), 'rs_stripe_green': ('resort_stripes_green', 'lit', 0xffffff), 'rs_butterb': ('boards', 'lit', 0xf8e0a0), 'rs_skyb': ('boards', 'lit', 0xa8e0f0),
    # resort paint (src/entities/extra/resortModels.js palette)
    'rs_teal': ('trim', 'lit', 0x5ab8b0), 'rs_teal_d': ('trim', 'lit', 0x2a7a78),
    'rs_rose': ('trim', 'lit', 0xc86a8a), 'rs_rose_d': ('trim', 'lit', 0xb85a7a), 'rs_tan': ('trim', 'lit', 0x9a7a4a), 'rs_tan_d': ('trim', 'lit', 0x8a6a3a),
    'rs_mint': ('boards', 'lit', 0x7cc8a4), 'rs_boards': ('boards', 'lit', 0xc8956a), 'rs_redc': ('trim', 'lit', 0xd8453b), 'rs_pinkb': ('boards', 'lit', 0xf4a0bc), 'rs_sky': ('boards', 'lit', 0xa8d8ec),
    'rs_yellowb': ('boards', 'lit', 0xf2c230), 'rs_blueb': ('boards', 'lit', 0x3a8ae8), 'rs_redb': ('boards', 'lit', 0xd23a2e),
    'rs_creamb': ('boards', 'lit', 0xf6ead0), 'rs_plumb': ('boards', 'lit', 0x4a2a44), 'rs_tealb': ('boards', 'lit', 0x8ad0c8),
    'rs_gold': ('metal', 'lit', 0xf2c23a), 'rs_canvas': ('trim', 'lit', 0xf4f0e6), 'rs_plum': ('trim', 'lit', 0x2a1a2a),
    'rs_purple': ('trim', 'lit', 0x6a4a9a), 'rs_orange': ('trim', 'lit', 0xf08a3a), 'rs_yellow': ('trim', 'lit', 0xf2c230),
    'rs_blue': ('trim', 'lit', 0x3a8ae8), 'rs_green': ('trim', 'lit', 0x4aa85a), 'rs_pink': ('trim', 'lit', 0xf8a8c8),
    'rs_beaver': ('trim', 'lit', 0x8a4c28), 'rs_beaver_l': ('trim', 'lit', 0xc88c58), 'rs_dark': ('trim', 'lit', 0x4a3428),
    'rs_sand': ('trim', 'lit', 0xecd8a8), 'rs_ash': ('rock', 'lit', 0x5a5450), 'rs_rope': ('trim', 'lit', 0xd8c090),
    'rs_velvet': ('trim', 'lit', 0xa8203a), 'rs_water': ('trim', 'lit', 0x3aa8d8), 'rs_honey': ('trim', 'lit', 0xe8b050),
    'rs_flame': ('trim', 'glow_lamp', 0xffa040), 'rs_bulb': ('trim', 'glow_lamp', 0xfff0a0), 'rs_ember': ('trim', 'glow_lamp', 0xff7a20),
    'rs_screen': ('trim', 'glow_lamp', 0x8ae0f8), 'rs_green_lamp': ('trim', 'glow_lamp', 0x70f090), 'rs_red_lamp': ('trim', 'glow_lamp', 0xff6a5a),
})


# [v34 skins] skin palettes (STYLE.md "Skins"): forest = bark, moss, toadstools, ferns, pinecones, leaves;
# berry = berry pinks, plums, cream, gingham, berries, jam
for _t in ('resort_stripes_pink', 'resort_bark'):
    pt.TEX[_t] = (64, 64, 64)
pt.TEX['resort_gingham'] = (32, 32, 64)
pt.MATS.update({
    'rs_stripe_pink': ('resort_stripes_pink', 'lit', 0xffffff), 'rs_bark': ('resort_bark', 'lit', 0xffffff),
    'rs_gingham_pink': ('resort_gingham', 'lit', 0xf48aa8), 'rs_gingham_red': ('resort_gingham', 'lit', 0xe85050),
    'rs_gingham_green': ('resort_gingham', 'lit', 0x8ac06a), 'rs_moss': ('moss', 'lit', 0xffffff),
    'rs_mush': ('trim', 'lit', 0xd8453b), 'rs_mush_d': ('trim', 'lit', 0xa82a2a), 'rs_mush_w': ('trim', 'lit', 0xf6f0e0),
    'rs_leaf': ('trim', 'lit', 0x6ab040), 'rs_leaf_d': ('trim', 'lit', 0x3a7a32), 'rs_pine': ('trim', 'lit', 0x8a5a30),
    'rs_twig': ('wood', 'lit', 0x8a6a48), 'rs_stump': ('trim', 'lit', 0xc89a60),
    'rs_berry': ('trim', 'lit', 0xd8345a), 'rs_berry_d': ('trim', 'lit', 0xa8204a), 'rs_blueberry': ('trim', 'lit', 0x4a5ac0),
    'rs_seed': ('trim', 'lit', 0xf6d860), 'rs_plumc': ('trim', 'lit', 0x7a2a62), 'rs_plumboard': ('boards', 'lit', 0x8a3a6a),
    'rs_creamt': ('trim', 'lit', 0xf8ecd8), 'rs_jam': ('trim', 'lit', 0xc8204a), 'rs_cone': ('trim', 'lit', 0xd8a050),
    'rs_cone_d': ('trim', 'lit', 0xb07a34), 'rs_scoop_p': ('trim', 'lit', 0xf8a8c8), 'rs_scoop_m': ('trim', 'lit', 0xa8e8c8),
    'rs_scoop_c': ('trim', 'lit', 0x8a5a3a), 'rs_scoop_v': ('trim', 'lit', 0xfaf0d0), 'rs_pinkbulb': ('trim', 'glow_lamp', 0xff8ab0),
    'rs_firefly': ('trim', 'glow_lamp', 0xd8ff7a),
})


def fw(x, y, z):
    """the world centre of the voxel model's fine voxel (x, y, z) (facilityModels.fw)"""
    return ((x + 0.5) * 0.05, (y + 0.5) * 0.05, (z + 0.5) * 0.05)


def model(ID, seed=7):
    M = pt.Model(ID, seed=seed)
    return M, M.obj('body'), M.obj('glow', cast=False), M.rng


def finish(M, ID, budget_kb, **bake):
    opts = dict(ao_dist=0.4, ao_rays=24, ao_strength=0.5, base_dark=0.88, base_h=0.3, top_light=0.08)
    opts.update(bake)
    M.bake_opts = opts
    M.export(pt.model_out(ID), budget_kb=budget_kb)


def sign(G, name, center, normal=(0, 0, 1), tpu=192, glow=None, glow_name=None, double=False, size=None, lean=0.0):
    """a sign card from the sheet, `tpu` texels per unit (192: 8 px font pixels -> 1/24 unit). glow: the
    glow node, which gets the lit-letters twin (glow_name) just in front (shines at night)"""
    w, h = size or pt.card_size(name, tpu)
    G.card(center, (w, h), name, normal=normal, double=double, lean=lean)
    if glow is not None:
        n = Vector(normal).normalized()
        glow.card(tuple(Vector(center) + n * 0.004), (w, h), glow_name or name + '_glow', normal=normal, mat='cards_lamp', lean=lean)
    return w, h


def tuft(G, x, z, k=0, s=1.0, turn=0.0, y=0.0):
    """a painted grass tuft: two crossed double-sided cards"""
    w, h = pt.card_size('resort_tuft_%d' % (k % 2), 96)
    for a in (turn, turn + math.pi / 2):
        G.card((x, y + h * s / 2 - 0.01, z), (w * s, h * s), 'resort_tuft_%d' % (k % 2), normal=(math.sin(a), 0, math.cos(a)), double=True)


def tufts(G, pts, s=0.9):
    for i, (x, z) in enumerate(pts):
        tuft(G, x, z, k=i, s=s * G.rng.uniform(0.85, 1.15), turn=G.rng.uniform(0, 3))


def stripes(G, x0, x1, n, y0, z0, y1, z1, mats, thick=0.05, droop=0.0, valance=0.0, drop=(), rnd_h=0.012):
    """a striped canvas slope: n strips side by side across x0..x1, each running from (y0, z0) to
    (y1, z1), alternating mats (hand-made: each strip its own tint and a hair of offset);
    valance > 0: a scalloped flap hanging from the (y1, z1) edge, alternate strips longer"""
    sw = (x1 - x0) / n
    for i in range(n):
        x = x0 + sw * (i + 0.5)
        m = mats[i % len(mats)]
        dy = G.rng.uniform(-rnd_h, rnd_h)
        G.beam((x, y0 + dy, z0), (x, y1 + dy, z1), sw + 0.004, thick, m, bev=0.012, tint=G.tint(0.04), sag=droop,
               segs=2 if droop else 1, drop=drop)
        if valance:
            L = valance * (1.0 if i % 2 == 0 else 0.62)
            d = Vector((0, y1 - y0, z1 - z0)).normalized()
            G.box((x, y1 + dy - L / 2 + 0.01, z1 + d.z * 0.01), (sw + 0.004, L, thick * 0.6), m, tint=G.tint(0.04), drop=('py',))


def oct_canopy(G, c, r, h, mats, thick=0.04, scallop=0.0):
    """a blocky parasol / canopy: 8 flat panels from an apex down to an octagon of corner radius r
    (alternating mats), a thickness, optional hanging tabs at each panel's rim"""
    cx, cy, cz = c
    apex = Vector((cx, cy + h, cz))
    for k in range(8):
        a0 = math.radians(22.5 + 45 * k)
        a1 = math.radians(22.5 + 45 * (k + 1))
        p0 = Vector((cx + math.cos(a0) * r, cy, cz + math.sin(a0) * r))
        p1 = Vector((cx + math.cos(a1) * r, cy, cz + math.sin(a1) * r))
        m = mats[k % len(mats)]
        # counter-clockwise seen from above/outside: apex, p1, p0
        G.poly([tuple(apex), tuple(p1), tuple(p0)], m, tint=G.tint(0.04), thick=thick)
        if scallop:
            mid = (p0 + p1) / 2
            ang = math.degrees(math.atan2(mid.z - cz, mid.x - cx))
            G.box((mid.x, cy - scallop / 2, mid.z), (0.02, scallop, (p1 - p0).length * 0.55), m, rot=(0, -ang, 0),
                  tint=G.tint(0.04), drop=('py',))


def beaver_bust(G, x, y, z, visor='rs_green', apron=None, s=1.0):
    """a chunky little voxel beaver (head and shoulders) facing +z; (x, y, z) = the centre of its base, front"""
    b = 'rs_beaver'
    G.blk((x, y + 0.11 * s, z - 0.08 * s), (0.4 * s, 0.22 * s, 0.18 * s), apron or b, bev=0.04 * s, drop=('ny',), tint=G.tint(0.05))
    G.blk((x, y + 0.36 * s, z - 0.05 * s), (0.3 * s, 0.28 * s, 0.25 * s), b, bev=0.05 * s, tint=(1.04, 1.02, 1))
    G.blk((x, y + 0.3 * s, z + 0.09 * s), (0.2 * s, 0.13 * s, 0.06 * s), 'rs_beaver_l', bev=0.025 * s, drop=('nz',))
    G.box((x, y + 0.355 * s, z + 0.125 * s), (0.08 * s, 0.05 * s, 0.03 * s), 'soot', drop=('nz',))
    G.box((x, y + 0.235 * s, z + 0.11 * s), (0.07 * s, 0.05 * s, 0.03 * s), 'enamel', drop=('nz',))
    for dx in (-0.075, 0.075):
        G.box((x + dx * s, y + 0.42 * s, z + 0.075 * s), (0.045 * s, 0.05 * s, 0.02 * s), 'soot', drop=('nz',))
        G.box((x + dx * 1.45 * s, y + 0.52 * s, z - 0.1 * s), (0.06 * s, 0.06 * s, 0.05 * s), b, tint=(0.85, 0.82, 0.8), drop=('ny',))
    if visor:
        G.blk((x, y + 0.505 * s, z + 0.0 * s), (0.32 * s, 0.04 * s, 0.32 * s), visor, bev=0.012 * s, tint=(1, 1, 1))
        G.blk((x, y + 0.545 * s, z - 0.06 * s), (0.3 * s, 0.05 * s, 0.2 * s), visor, bev=0.015 * s, tint=(0.85, 0.85, 0.85), drop=('ny',))


def post(G, x, z, y0, y1, w, mat, lean=(0, 0), drop=('ny',), bev=0.02):
    G.blk((x, (y0 + y1) / 2, z), (w, y1 - y0, w), mat, bev=bev, axis='y', drop=drop, lean=lean, tint=G.tint(0.05))


def crate(G, x, y, z, sx, sy, sz, mat='wood', rot=0.0, lid=None):
    G.blk((x, y + sy / 2, z), (sx, sy, sz), mat, bev=0.02, rot=(0, rot, 0), drop=('ny',), tint=G.tint(0.06))
    if lid:
        G.blk((x, y + sy + 0.015, z), (sx + 0.03, 0.03, sz + 0.03), lid, bev=0.01, rot=(0, rot, 0), tint=G.tint(0.05))


def rope(G, a, b, w=0.02, mat='rs_rope', sag=0.03):
    G.beam(a, b, w, w, mat, bev=0.0, sag=sag, segs=3 if sag else 1, tint=G.tint(0.04))


def glass_box(GL, c, s, top=True):
    """a glass box (jar, tank, window block) out of quads: the 'glass' material has no texture"""
    x, y, z = c
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    P = lambda a, b, d: (x + a * hx, y + b * hy, z + d * hz)  # noqa: E731
    faces = [[P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1)], [P(1, -1, -1), P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1)],
             [P(1, -1, 1), P(1, -1, -1), P(1, 1, -1), P(1, 1, 1)], [P(-1, -1, -1), P(-1, -1, 1), P(-1, 1, 1), P(-1, 1, -1)]]
    if top:
        faces.append([P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1), P(-1, 1, -1)])
    for f in faces:
        GL.quad(f, 'glass', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def oct_prism(G, p0, p1, r, mat, tint=None, ry=None):
    """an octagon bar from p0 to p1 (flat radius r, or r x ry): wheels, discs, round doors, shells"""
    ry = r if ry is None else ry
    k = 1 / math.cos(math.pi / 8)
    prof = [(math.sin(math.radians(22.5 + 45 * i)) * ry * k, math.cos(math.radians(22.5 + 45 * i)) * r * k) for i in range(8)]
    G.prism(p0, p1, prof, mat, tint=tint)
