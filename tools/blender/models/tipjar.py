"""Tip jar (restaurant facility `tipjar`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: src/entities/extra/facilityModels.js tipjar. A big squarish glass jar heaped with
gold coins and two green bills, the paper TIPS label on its front and a twine bow at the neck,
standing on an octagonal stump; coin stacks in the grass.
The four glints are nodes anim0..anim3 (the voxel model's 'glint' parts, in order): they ride the
old parts once facilityModels.js instance() names its animated groups 'anim<k>' (see the report)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'tipjar', 15
pt.MATS.setdefault('deco_rope', ('trim', 'lit', 0xd8c090))
pt.MATS.setdefault('deco_bill', ('trim', 'lit', 0xa8e08a))
M = pt.Model(ID, seed=41)
B = M.obj('body')
GL = M.obj('glass', cast=False)
rnd = M.rng
VF = 0.05
fw = lambda x, y, z: ((x + 0.5) * VF, (y + 0.5) * VF, (z + 0.5) * VF)  # a fine voxel's centre


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


def glints(spots):
    for k, (x, y, z, big) in enumerate(spots):
        S = M.obj('anim%d' % k, pivot=fw(x, y, z), cast=False)
        w, h = pt.card_size('deco_sparkle', 96)
        s = 1.4 if big else 1.0
        for a in (0.0, math.pi / 2):
            S.card(fw(x, y, z), (w * s, h * s), 'deco_sparkle', mat='cards_lamp', normal=(math.sin(a), 0, math.cos(a)), double=True)


def glass_box(G, c, s, faces=('px', 'nx', 'py', 'pz', 'nz')):
    """a box of pixel glass (the glass material has no texture: quads with plain UVs)"""
    x0, x1, y0, y1, z0, z1 = c[0] - s[0] / 2, c[0] + s[0] / 2, c[1] - s[1] / 2, c[1] + s[1] / 2, c[2] - s[2] / 2, c[2] + s[2] / 2
    F = {'pz': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], 'nz': [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)],
         'px': [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], 'nx': [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
         'py': [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)]}
    for f in faces:
        G.quad(F[f], 'glass', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def coins(x, z, n, y=0.0):
    for i in range(n):
        B.box((x + rnd.uniform(-0.008, 0.008), y + 0.012 + i * 0.024, z), (0.09, 0.022, 0.09), 'brass' if i % 3 != 2 else 'chrome',
              rot=(0, rnd.uniform(0, 40), 0), drop=('ny',), tint=B.tint(0.08))


# ------------------------------------------------------------------ the stump: an octagon of bark, honey rings on top
K = 1 / math.cos(math.pi / 8)
B.lathe((0, 0, 0), [(0.4 * K, 0.0), (0.4 * K, 0.17), (0.37 * K, 0.2)], 'logs', uv='cylY90', top_mat='wood_honey', close_top=True,
        wonk=0.005, sides=8, phase=22.5)
for a in (20, 140, 250):  # roots
    r = math.radians(a)
    B.blk((math.cos(r) * 0.42, 0.04, math.sin(r) * 0.42), (0.14, 0.08, 0.09), 'logs', bev=0.025, rot=(0, -a, 0), drop=('ny',), tint=B.tint(0.06))
# ------------------------------------------------------------------ the jar: coins and bills inside the glass, a glassy lip
B.blk((0, 0.215, 0), (0.7, 0.03, 0.7), 'glassware', bev=0.02, drop=('ny',), tint=(0.85, 0.95, 1.0))  # thick foot
B.blk((0, 0.5, 0), (0.64, 0.55, 0.64), 'brass', bev=0.06, axis='y', drop=('ny',), tint=(1.05, 0.98, 0.85), wonk=0.004)
B.blk((0, 0.8, 0), (0.42, 0.08, 0.42), 'brass', bev=0.04, drop=('ny',), tint=(1.12, 1.05, 0.9))
for (x, z, t) in ((-0.1, 0.07, 0), (0.1, -0.1, 25), (0.02, 0.15, 60)):  # coins standing on edge
    B.box((x, 0.88, z), (0.08, 0.08, 0.02), 'brass', rot=(0, t, 0), tint=(1.2, 1.12, 0.95))
for (x, z, lean) in ((-0.1, 0.0, -10), (0.04, -0.1, 12)):  # two bills poking up
    B.box((x, 1.05, z), (0.18, 0.56, 0.012), 'deco_bill', rot=(0, 15 if x < 0 else -20, lean))
glass_box(GL, (0, 0.61, 0), (0.75, 0.78, 0.75), ('px', 'nx', 'pz', 'nz'))  # open on top: the coins show
glass_box(GL, (0, 1.03, 0), (0.56, 0.08, 0.56), ('px', 'nx', 'pz', 'nz'))
B.blk((0, 1.09, 0), (0.48, 0.05, 0.48), 'glassware', bev=0.02, drop=('py',), tint=(0.8, 0.92, 0.95))  # neck
B.blk((0, 1.135, 0), (0.54, 0.04, 0.54), 'glassware', bev=0.015, tint=(1.0, 1.08, 1.1))  # rolled lip
B.blk((0, 1.08, 0), (0.5, 0.04, 0.5), 'deco_rope', bev=0.01, drop=('ny', 'py'))  # twine
for dx in (-0.06, 0.06):  # the bow on the front
    B.box((dx, 1.08, 0.255), (0.08, 0.06, 0.02), 'fabric_red', rot=(0, 0, 25 if dx > 0 else -25))
B.box((0, 1.08, 0.258), (0.03, 0.04, 0.02), 'velvet')
w, h = pt.card_size('deco_tips', 96)
B.card((0, 0.57, 0.381), (0.66, 0.66 * h / w), 'deco_tips', normal=(0, 0, 1))
# ------------------------------------------------------------------ coin stacks in the grass
coins(0.33, 0.43, 3)
coins(-0.43, 0.38, 1)
coins(0.43, 0.27, 1)
for (x, z, c) in ((-0.42, -0.4, 'deco_tuft_a'), (0.44, -0.36, 'deco_tuft_b'), (-0.2, 0.46, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))
glints([(-2, 19, 2, False), (3, 17, -2, False), (-6, 15, 8, True), (6, 4, 9, False)])

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
