"""Jukebox (restaurant `jukebox`, 1 x 1), painted blocky (tools/blender/STYLE.md).
Voxel original: restaurantModels.js jukebox. A walnut cabinet with a stepped (terraced) arch top and
a chrome crown; on its front (z 0.25: the 'card:songs' decal sits on the selector panel) a chrome
speaker grille, the record window with a red record, glowing bubble tubes up both sides and an arch
of warm tubes; a brass coin slot. The floating music notes are part0 / part1 (bob)."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'jukebox', 15
pt.MATS.setdefault('deco_window', ('trim', 'lit', 0x3a2a4a))
M = pt.Model(ID, seed=59)
B = M.obj('body')
G = M.obj('glow', cast=False)
N1 = M.obj('part0', pivot=(-0.35, 1.8, 0.0), cast=False)
N2 = M.obj('part1', pivot=(0.15, 2.0, -0.1), cast=False)
rnd = M.rng
CX, ZF = -0.05, 0.25


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ the cabinet: a walnut body, a terraced arch, a chrome crown
B.blk((CX, 0.04, -0.02), (0.84, 0.08, 0.5), 'wood_deep', bev=0.02, drop=('ny',))
B.blk((CX, 0.55, -0.05), (0.8, 0.94, 0.4), 'walnut', bev=0.04, axis='y', drop=('ny',), tint=(1, 1, 1), wonk=0.003)
steps = [(0.8, 1.02, 1.17), (0.62, 1.17, 1.3), (0.4, 1.3, 1.4)]
for (w, y0, y1) in steps:
    B.blk((CX, (y0 + y1) / 2, -0.03), (w, y1 - y0, 0.44), 'walnut', bev=0.035, drop=('ny',), tint=B.tint(0.04))
B.blk((CX, 1.43, -0.05), (0.3, 0.06, 0.16), 'chrome', bev=0.02, drop=('ny',))
# ------------------------------------------------------------------ the front: grille, chrome strips, selector panel, record window
B.box((CX, 0.27, ZF - 0.03), (0.64, 0.4, 0.06), 'soot', drop=('nz',), tint=(1.3, 1.2, 1.2))
for k in range(5):
    B.box((CX - 0.24 + k * 0.12, 0.27, ZF - 0.005), (0.05, 0.36, 0.01), 'chrome', drop=('nz',))
for y in (0.5, 0.86):
    B.blk((CX, y, ZF - 0.036), (0.68, 0.05, 0.07), 'chrome', bev=0.012)
B.box((CX, 0.68, ZF - 0.008), (0.64, 0.32, 0.016), 'enamel', drop=('nz',), tint=(1.0, 0.95, 0.85))  # selector panel (behind the decal)
B.box((CX, 1.0, ZF - 0.03), (0.52, 0.24, 0.06), 'deco_window', drop=('nz',))  # record window
B.box((CX, 0.98, ZF + 0.004), (0.2, 0.2, 0.01), 'soot')  # the record, its red label
B.box((CX, 0.98, ZF + 0.01), (0.07, 0.07, 0.01), 'fabric_red')
B.box((0.22, 0.6, ZF + 0.012), (0.04, 0.04, 0.02), 'chrome')  # buttons + coin slot
B.box((-0.3, 0.6, ZF + 0.012), (0.04, 0.05, 0.02), 'brass')
# ------------------------------------------------------------------ the glow: bubble tubes up the sides, an arch of warm tubes
for x in (CX - 0.37, CX + 0.37):
    for k in range(7):
        y = 0.12 + k * 0.14
        G.box((x, y + 0.06, ZF - 0.04), (0.07, 0.12, 0.08), 'lamp', drop=('nz',), tint=(1.3, 0.55, 0.75) if k % 2 else (1.3, 0.95, 0.5))
for (w, y0, y1) in steps:
    G.box((CX, y1 - 0.03, -0.03 + 0.225), (w - 0.12, 0.05, 0.02), 'lamp', drop=('nz',), tint=(1.3, 0.6, 0.35) if w < 0.5 else (1.3, 1.05, 0.55))
for sx in (-1, 1):
    for (w, y0, y1) in steps:
        G.box((CX + sx * (w / 2 - 0.08), (y0 + y1) / 2, -0.03 + 0.225), (0.05, y1 - y0 - 0.02, 0.02), 'lamp', drop=('nz',), tint=(1.3, 0.8, 0.4))
G.box((CX, 1.12, ZF - 0.0), (0.12, 0.04, 0.01), 'lamp', tint=(1.3, 1.25, 1.0))
# ------------------------------------------------------------------ floating music notes (glow cards, both ways round)
nw, nh = pt.card_size('deco_note_pink', 96)
for (G2, c, x, y, z) in ((N1, 'deco_note_pink', -0.35, 1.9, 0.0), (N2, 'deco_note_cyan', 0.15, 2.1, -0.1)):
    for a in (0.0, math.pi / 2):
        G2.card((x, y, z), (nw * 1.4, nh * 1.4), c, mat='cards_lamp', normal=(math.sin(a), 0, math.cos(a)), double=True)
for (x, z, c) in ((-0.45, 0.35, 'deco_tuft_a'), (0.4, 0.35, 'deco_tuft_b'), (0.38, -0.38, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.9, 1.15), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
