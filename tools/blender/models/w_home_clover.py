"""Clover's burrow (NPC home, src/entities/homes/homeExteriors.js burrow(), makeHomeHouse('clover')):
a grassy mound, a sage round-top door in a stone ring, two round lit windows, a chimney pipe, a big
carrot weathervane, flowers on top, stepping stones and a doormat.

Voxel space (VS 0.05): mound about 2.2 x 1.2 x 1.7, the door 0.6 x 0.85 hinged at (-0.3, 0, 0.5)
(userData.parts.door). Painted 'door' node rides that hinge (pivot = the hinge), so the door still
swings open on visits. Hooked in makeHomeHouse: paintObject('w_home_' + id, g).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import _world_kit as wk  # noqa: E402
import pt  # noqa: E402

ID = 'w_home_clover'
BUDGET_KB = 40
HINGE = (-0.3, 0.0, 0.5)
DW, DH = 0.6, 0.85

M = pt.Model(ID, seed=5)
B = M.obj('body')
G = M.obj('glow', cast=False)
D = M.obj('door', pivot=HINGE)
rnd = M.rng
CZ = -0.22

# ------------------------------------------------------------------ the mound: voxel terraces, dirt below, grass above
TIERS = [(0.0, 0.3, 1.1, 0.62, 0.74, 0.8), (0.3, 0.58, 1.0, 0.56, 0.66, 0.74), (0.58, 0.84, 0.84, 0.48, 0.52, 0.64),
         (0.84, 1.04, 0.6, 0.38, 0.36, 0.5), (1.04, 1.2, 0.32, 0.28, 0.0, 0.0)]
wk.tier_mound(B, TIERS, cz=CZ, door=(-0.42, 0.42, 1.0), side_mat='dirt', cap_mat='grass_top', grass_from=2)

# ------------------------------------------------------------------ the stone ring and the doorway
FZ = 0.5
B.box((0, 0.5, FZ - 0.06), (DW + 0.04, 1.0, 0.04), 'soot', drop=('ny',))  # the dark burrow behind the door
ring = [(-0.4, 0.0, 0.16, 0.3), (-0.42, 0.3, 0.16, 0.3), (-0.4, 0.6, 0.16, 0.22), (-0.34, 0.82, 0.16, 0.12),
        (0.4, 0.0, 0.16, 0.3), (0.42, 0.3, 0.16, 0.3), (0.4, 0.6, 0.16, 0.22), (0.34, 0.82, 0.16, 0.12),
        (-0.18, 0.9, 0.24, 0.13), (0.18, 0.9, 0.24, 0.13), (0.0, 0.94, 0.2, 0.14)]
for (x, y, w, h) in ring:
    B.blk((x, y + h / 2, FZ + 0.1), (w, h - 0.01, 0.3), 'stone', bev=0.03, drop=('ny',) if y == 0 else (), tint=B.tint(0.08),
          lean=(rnd.uniform(-0.01, 0.01), 0))
# the door leaf (sage boards, stepped top: a voxel round door), battens, a brass knob
BW = DW / 3
for i in range(3):
    x = -DW / 2 + BW * (i + 0.5)
    top = DH - (0.1 if i != 1 else 0.0)
    D.blk((x, top / 2 + 0.01, FZ + 0.03), (BW - 0.008, top - 0.01, 0.05), 'green', bev=0.012, axis='y', drop=('ny',), tint=D.tint(0.05),
          wonk=0.002)
for y in (0.2, 0.6):
    D.box((0, y, FZ + 0.062), (DW - 0.08, 0.07, 0.022), 'green', tint=(0.8, 0.8, 0.8), drop=('nz',))
D.blk((0.2, 0.42, FZ + 0.075), (0.06, 0.06, 0.04), 'brass', bev=0.012, drop=('nz',))
D.box((-0.1, 0.62, FZ + 0.06), (0.12, 0.12, 0.012), 'lamp')  # a tiny peep window

# ------------------------------------------------------------------ round (octagon) windows, warm inside
for x in (-0.74, 0.74):
    zf = CZ + 0.62 + 0.005
    wk.octo(B, (x, 0.47, zf - 0.02), (x, 0.47, zf + 0.06), 0.17, 'paint_cream', up=(0, 1, 0))
    G.card((x, 0.47, zf + 0.062), (0.22, 0.22), 'room_living', normal=(0, 0, 1), mat='cards_room')
    B.box((x, 0.47, zf + 0.07), (0.03, 0.24, 0.02), 'paint_cream', drop=('nz',))
    B.box((x, 0.47, zf + 0.07), (0.24, 0.03, 0.02), 'paint_cream', drop=('nz',))
    B.blk((x, 0.27, zf + 0.08), (0.34, 0.06, 0.12), 'wood_dark', bev=0.015)  # a sill
    wk.tufts(B, [(x, zf + 0.1, 0.3)], cards=('flowers_a',), s=0.6)

# ------------------------------------------------------------------ chimney pipe, the carrot weathervane, flowers on top
wk.octy(B, (0.45, 0.8, CZ - 0.05), 0.08, 0.55, 'iron', top=False)
B.steps((0.45, 1.39, CZ - 0.05), (0.24, 0.1, 0.24), 2, 'iron_light', inset=0.03)
M.anchor('chimney', (0.45, 1.45, CZ - 0.05))
B.blk((-0.45, 1.2, CZ), (0.05, 0.72, 0.05), 'wood_dark', bev=0.0, axis='y', drop=('ny',))
# the carrot: stepped orange blocks tapering to the tip, leafy top
for k, (x, s) in enumerate(((-0.56, 0.13), (-0.46, 0.12), (-0.36, 0.1), (-0.27, 0.075), (-0.2, 0.05))):
    B.blk((x, 1.62, CZ), (0.1, s, s), 'clay', bev=0.012, tint=(1.15, 0.85, 0.5))
for (dy, a) in ((0.06, 20), (-0.02, -15), (0.1, 50)):
    B.box((-0.66, 1.64 + dy * 0.5, CZ), (0.14, 0.035, 0.04), 'leaf', rot=(0, 0, a))
for (x, z, y) in ((-0.2, CZ + 0.3, 1.2), (0.25, CZ + 0.28, 1.2), (0.0, CZ - 0.3, 1.2), (-0.7, CZ + 0.35, 0.84), (0.75, CZ + 0.3, 0.84),
                  (0.6, CZ - 0.35, 1.04), (-0.55, CZ - 0.3, 1.04), (0.15, CZ + 0.5, 1.04)):
    wk.tufts(B, [(x, z, y)], cards=('flowers_a', 'flowers_b'), s=0.55, seed=int(x * 10))

# ------------------------------------------------------------------ stepping stones, the doormat, tufts
for (x, z) in ((-0.05, 0.98), (0.07, 1.18), (-0.06, 1.38)):
    B.blk((x, 0.02, z), (0.22, 0.04, 0.16), 'stone_warm', bev=0.015, drop=('ny',), tint=B.tint(0.06), rot=(0, rnd.uniform(-12, 12), 0))
for i in range(5):
    B.box((-0.22 + i * 0.11, 0.008, FZ + 0.32), (0.1, 0.016, 0.18), 'straw' if i % 2 else 'wood_honey', drop=('ny',))
wk.tufts(B, [(-1.15, 0.2), (1.12, 0.05), (-0.95, -0.75), (1.0, -0.7), (0.62, 0.75), (-0.66, 0.72)], s=0.8)

M.bake_opts = dict(ao_dist=0.35, ao_rays=24, ao_strength=0.5, base_dark=0.86, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
