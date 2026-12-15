"""Mini lighthouse (decor `lighthouse`, decorModels.js lighthouse, 1 x 1, placed on the shore), painted
blocky (tools/blender/STYLE.md). A Maritimes lighthouse on a mossy rock footing, centred (-0.05, -0.05):
a tapering octagon clapboard tower (y 0.2..1.9) in red / white bands, a door with a porch hood and a
step on the +z face, little framed windows, a lifebuoy by the door, an iron gallery on corbels with a
railing, the octagon lantern room (glass over a warm glow, iron mullions), a red cap, vent and gold
finial; the lens on 'part0' (rotateY, pivot (-0.05, 2.1, -0.05)) throws two light beams; a gull on
the gallery rail, a coil of rope and a starfish on the rocks."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'lighthouse', 120
pt.MATS.setdefault('deco_lh_red', ('boards', 'lit', 0xd8382c))
pt.MATS.setdefault('deco_lh_white', ('boards', 'lit', 0xf6f2ea))
pt.MATS.setdefault('deco_lh_cap', ('shingles', 'lit', 0xc8302a))
M = pt.Model(ID, seed=90)
B = M.obj('body')
G = M.obj('glow', cast=False)
GL = M.obj('glass', cast=False)
L = M.obj('part0', pivot=(-0.05, 2.1, -0.05), cast=False)
rnd = M.rng
CX, CZ = -0.05, -0.05
K = 1 / math.cos(math.pi / 8)
OCT = dict(sides=8, phase=22.5)
Y0, Y1, R0, R1 = 0.2, 1.9, 0.32, 0.215


def rr(y):
    """flat radius of the tower at height y"""
    return R0 + (R1 - R0) * (y - Y0) / (Y1 - Y0)


def on_face(theta, y, out=0.0):
    t = math.radians(theta)
    r = rr(y) + out
    return (CX + math.cos(t) * r, y, CZ + math.sin(t) * r), 90 - theta


def window(theta, y, w=0.09, h=0.12):
    c, yaw = on_face(theta, y, 0.004)
    B.blk(c, (w + 0.04, h + 0.04, 0.03), 'enamel', bev=0.008, rot=(0, yaw, 0), tint=(1, 1, 1))
    c2, _ = on_face(theta, y, 0.02)
    B.box(c2, (w, h, 0.006), 'navy', rot=(0, yaw, 0), tint=(0.55, 0.6, 0.75))
    c3, _ = on_face(theta, y, 0.024)
    B.box(c3, (0.012, h, 0.004), 'enamel', rot=(0, yaw, 0), tint=(1, 1, 1))
    B.box(c3, (w, 0.012, 0.004), 'enamel', rot=(0, yaw, 0), tint=(1, 1, 1))
    c4, _ = on_face(theta, y - h / 2 - 0.03, 0.035)
    B.blk(c4, (w + 0.06, 0.025, 0.05), 'enamel', bev=0.006, rot=(0, yaw, 0), tint=(0.95, 0.95, 0.93))  # sill


# ------------------------------------------------------------------ the rock footing (mossy), a step of stone round the base
for (x, z, sx, sz, h, r) in ((0.0, 0.0, 1.0, 0.92, 0.16, 5), (0.28, 0.3, 0.34, 0.3, 0.12, 30), (-0.34, 0.28, 0.3, 0.26, 0.11, -20),
                             (-0.3, -0.36, 0.32, 0.3, 0.13, 50), (0.32, -0.3, 0.28, 0.3, 0.12, -35)):
    B.blk((CX + x, h / 2, CZ + z), (sx, h, sz), 'stone', bev=0.04, wonk=0.012, rot=(0, r, 0), drop=('ny',), tint=B.tint(0.07))
for (x, z, s, r) in ((0.3, 0.32, 0.16, 20), (-0.38, 0.12, 0.14, -30), (-0.22, -0.42, 0.18, 60), (0.38, -0.18, 0.12, 10)):
    B.blk((CX + x, 0.125, CZ + z), (s, 0.025, s * 0.8), 'moss', bev=0.008, rot=(0, r, 0), wonk=0.004, tint=B.tint(0.08))
B.lathe((CX, 0, CZ), [(0.4 * K, 0.12), (0.4 * K, 0.2), (0.36 * K, 0.22)], 'stone_warm', wonk=0.003, tint=(1, 1, 1), **OCT)
# ------------------------------------------------------------------ the tower: octagon clapboard bands
bands = [(0.22, 0.6, 'deco_lh_red'), (0.6, 1.0, 'deco_lh_white'), (1.0, 1.4, 'deco_lh_red'), (1.4, 1.8, 'deco_lh_white'), (1.8, 1.9, 'deco_lh_red')]
for (a, b, mat) in bands:
    B.lathe((CX, 0, CZ), [(rr(a) * K, a), (rr(b) * K, b)], mat, uv='cylY', wonk=0.002, tint=(1, 1, 1), **OCT)
for y in (0.6, 1.0, 1.4, 1.8):  # trim rings at the band joins
    B.lathe((CX, 0, CZ), [((rr(y) + 0.012) * K, y - 0.012), ((rr(y) + 0.012) * K, y + 0.012)], 'enamel', tint=(0.92, 0.92, 0.9), **OCT)
# ------------------------------------------------------------------ the door (+z face) with a hood, a step, a brass knob
c, yaw = on_face(90, 0.36, 0.01)
B.blk(c, (0.2, 0.3, 0.03), 'enamel', bev=0.008, tint=(1, 1, 1))                                      # frame
c, _ = on_face(90, 0.35, 0.025)
B.blk(c, (0.15, 0.26, 0.02), 'wood_deep', bev=0.006, tint=(0.8, 0.62, 0.5))                         # door
for y in (0.28, 0.42):
    c, _ = on_face(90, y, 0.037)
    B.box(c, (0.12, 0.01, 0.004), 'wood_deep', tint=(0.55, 0.42, 0.35))
c, _ = on_face(90, 0.34, 0.04)
B.blk((c[0] + 0.05, c[1], c[2]), (0.025, 0.025, 0.02), 'brass', bev=0.006, tint=(1, 1, 1))
c, _ = on_face(90, 0.54, 0.06)
B.prism((c[0] - 0.13, 0.53, c[2] - 0.03), (c[0] + 0.13, 0.53, c[2] - 0.03), [(0.0, -0.08), (0.0, 0.08), (0.07, 0.0)], 'deco_lh_cap',
        tint=(1, 1, 1))  # hood
B.blk((CX, 0.215, CZ + rr(0.2) + 0.08), (0.24, 0.05, 0.12), 'stone_warm', bev=0.012, tint=B.tint(0.05))  # step
# windows
window(180, 0.9)
window(0, 1.3)
window(90, 1.52, 0.08, 0.1)
window(-90, 1.1)
# a lifebuoy on the +x+z face
c, yaw = on_face(45, 0.5, 0.03)
mk = B.mark()
B.ring((0, 0, 0), (0, 0, 1), 0.045, 0.085, 0.035, 'fabric_red', sides=8, tint=(1, 1, 1))
B.warp(mk, lambda p: p.__class__((c[0] + p.x * math.cos(math.radians(yaw)) + p.z * math.sin(math.radians(yaw)), c[1] + p.y,
                                  c[2] - p.x * math.sin(math.radians(yaw)) + p.z * math.cos(math.radians(yaw)))))
for k in range(4):
    a = math.radians(45 + 90 * k)
    ox, oy = math.cos(a) * 0.065, math.sin(a) * 0.065
    B.box((c[0] + ox * math.cos(math.radians(yaw)), c[1] + oy, c[2] - ox * math.sin(math.radians(yaw))), (0.03, 0.03, 0.045), 'enamel',
          rot=(0, yaw, 45 + 90 * k), tint=(1, 1, 1))
# ------------------------------------------------------------------ the gallery: corbels, deck, railing
for k in range(8):
    t = math.radians(45 * k)
    r = rr(1.86)
    B.blk((CX + math.cos(t) * (r + 0.03), 1.85, CZ + math.sin(t) * (r + 0.03)), (0.05, 0.1, 0.05), 'iron', bev=0.01,
          rot=(0, 90 - 45 * k, 0))
B.lathe((CX, 0, CZ), [(0.25 * K, 1.9), (0.35 * K, 1.9), (0.35 * K, 1.96), (0.2 * K, 1.96)], 'iron', tint=(1.1, 1.1, 1.15), **OCT)
posts = []
for k in range(8):
    t = math.radians(22.5 + 45 * k)
    p = (CX + math.cos(t) * 0.335 * K * 0.97, CZ + math.sin(t) * 0.335 * K * 0.97)
    posts.append(p)
    B.box((p[0], 2.03, p[1]), (0.022, 0.14, 0.022), 'iron')
for k in range(8):
    (x0, z0), (x1, z1) = posts[k], posts[(k + 1) % 8]
    B.beam((x0, 2.1, z0), (x1, 2.1, z1), 0.025, 0.02, mat='iron', bev=0.005)
    B.beam((x0, 2.02, z0), (x1, 2.02, z1), 0.012, 0.012, mat='iron', bev=0.003)
# ------------------------------------------------------------------ the lantern room: glow inside, glass panes, mullions
RL = 0.17
G.lathe((CX, 0, CZ), [(0.13 * K, 1.96), (0.13 * K, 2.3)], 'lamp', close_top=True, tint=(1.25, 1.18, 0.9), **OCT)
for k in range(8):
    a0, a1 = math.radians(22.5 + 45 * k), math.radians(22.5 + 45 * (k + 1))
    p0 = (CX + math.cos(a0) * RL * K, CZ + math.sin(a0) * RL * K)
    p1 = (CX + math.cos(a1) * RL * K, CZ + math.sin(a1) * RL * K)
    GL.quad([(p1[0], 1.97, p1[1]), (p0[0], 1.97, p0[1]), (p0[0], 2.3, p0[1]), (p1[0], 2.3, p1[1])], 'glass', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    B.box((p0[0], 2.135, p0[1]), (0.025, 0.34, 0.025), 'iron', rot=(0, -22.5 - 45 * k, 0))
B.lathe((CX, 0, CZ), [((RL + 0.012) * K, 1.96), ((RL + 0.012) * K, 2.0)], 'iron', **OCT)
B.lathe((CX, 0, CZ), [((RL + 0.012) * K, 2.28), ((RL + 0.012) * K, 2.32)], 'iron', **OCT)
# ------------------------------------------------------------------ the cap, vent and finial
B.lathe((CX, 0, CZ), [(0.25 * K, 2.32), (0.25 * K, 2.35), (0.2 * K, 2.4), (0.12 * K, 2.48), (0.06 * K, 2.52)], 'deco_lh_cap', close_top=True,
        uv='cylY90', tint=(1, 1, 1), **OCT)
B.lathe((CX, 0, CZ), [(0.05 * K, 2.52), (0.06 * K, 2.56), (0.05 * K, 2.6), (0.0, 2.61)], 'iron', **OCT)
B.blk((CX, 2.65, CZ), (0.045, 0.06, 0.045), 'brass', bev=0.012, rot=(0, 45, 0), tint=(1.05, 1, 0.9))
B.box((CX, 2.71, CZ), (0.012, 0.08, 0.012), 'brass', tint=(1, 1, 1))
# ------------------------------------------------------------------ the lens + beams (part0, rotates about y)
L.lathe((CX, 0, CZ), [(0.065 * K, 2.05), (0.075 * K, 2.13), (0.065 * K, 2.21)], 'lamp', close_top=True, tint=(1.35, 1.35, 1.25), **OCT)
for s in (-1, 1):
    x0 = CX + s * 0.07
    L.prism((x0, 2.13, CZ), (CX + s * 0.27, 2.13, CZ), [(-0.035, -0.05), (0.035, -0.05), (0.035, 0.05), (-0.035, 0.05)], 'lamp',
            tint=(1.35, 1.3, 1.05), caps=(False, False))
    L.prism((CX + s * 0.27, 2.13, CZ), (CX + s * 0.5, 2.13, CZ), [(-0.05, -0.08), (0.05, -0.08), (0.05, 0.08), (-0.05, 0.08)], 'lamp',
            tint=(1.2, 1.15, 0.85), caps=(False, True))
# ------------------------------------------------------------------ a gull on the gallery rail (+x -z side)
GX, GY, GZ = posts[7][0] - 0.02, 2.13, posts[7][1] + 0.0
B.blk((GX, GY + 0.04, GZ), (0.12, 0.06, 0.06), 'enamel', bev=0.02, tint=(1, 1, 1))
B.blk((GX - 0.02, GY + 0.06, GZ), (0.09, 0.03, 0.07), 'trim', bev=0.01, tint=(0.62, 0.65, 0.7))  # grey wings
B.blk((GX + 0.06, GY + 0.09, GZ), (0.05, 0.05, 0.045), 'enamel', bev=0.015, tint=(1, 1, 1))
B.box((GX + 0.095, GY + 0.085, GZ), (0.03, 0.012, 0.014), 'beer', tint=(1.1, 1.05, 0.6))
B.box((GX + 0.07, GY + 0.1, GZ + 0.024), (0.01, 0.01, 0.004), 'soot', tint=(1, 1, 1))
B.blk((GX - 0.075, GY + 0.05, GZ), (0.05, 0.02, 0.04), 'soot', bev=0.006, tint=(1.3, 1.3, 1.3))
# ------------------------------------------------------------------ a coil of rope, a starfish, seaweed
mk = B.mark()
B.ring((0.0, 0.0, 0.0), (0, 1, 0), 0.03, 0.075, 0.035, 'straw', sides=8, tint=(1.05, 0.95, 0.8))
B.warp(mk, lambda p: p.__class__((p.x + 0.27, p.y + 0.21, p.z + 0.22)))
pts = []
for k in range(10):
    a = math.radians(90 + 36 * k)
    r = 0.06 if k % 2 == 0 else 0.025
    pts.append((-0.38 + math.cos(a) * r, 0.168, 0.2 - math.sin(a) * r))
B.poly(pts, 'clay', thick=0.012, normal=(0, 1, 0), tint=(1.25, 0.85, 0.55))
for (x, z, c) in ((0.42, -0.42, 'deco_tuft_b'), (-0.46, -0.1, 'deco_tuft_a')):
    w, h = pt.card_size(c, 96)
    for a in (0.3, 0.3 + math.pi / 2):
        B.card((x, h / 2, z), (w, h), c, normal=(math.sin(a), 0, math.cos(a)), double=True)

M.bake_opts = dict(ao_dist=0.4, ao_rays=20, ao_strength=0.5, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
