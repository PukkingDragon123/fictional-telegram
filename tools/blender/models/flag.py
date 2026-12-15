"""Flag pole (decor `flag`, decorModels.js flag, 1 x 1), painted blocky (tools/blender/STYLE.md).
A two-step stone plinth, a tall white pole at x -0.4 with a gold ball, a halyard tied off on a cleat,
and the red maple leaf flag on 'part0' (wave about y, pivot (-0.35, 1.9, 0)): the shared 'flag' card cut
into strips with a ripple, so it reads as cloth even before it moves."""
import os
import sys
import math

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import pt  # noqa: E402

ID, BUDGET_KB = 'flag', 15
M = pt.Model(ID, seed=82)
B = M.obj('body')
PX, PY, PZ = -0.35, 1.9, 0.0
C = M.obj('part0', pivot=(PX, PY, PZ))
rnd = M.rng
OCT = dict(sides=8, phase=22.5)
K = 1 / math.cos(math.pi / 8)
X = -0.4


def tuft(G, x, z, s=1.0, card='deco_tuft_a', rot=0.0):
    w, h = pt.card_size(card, 96)
    for a in (rot, rot + math.pi / 2):
        G.card((x, h * s / 2, z), (w * s, h * s), card, normal=(math.sin(a), 0, math.cos(a)), double=True)


# ------------------------------------------------------------------ plinth, pole, ball, cleat, halyard
B.blk((X, 0.05, 0), (0.32, 0.1, 0.32), 'stone', bev=0.025, wonk=0.005, drop=('ny',), tint=B.tint(0.05))
B.blk((X, 0.14, 0), (0.18, 0.08, 0.18), 'stone_warm', bev=0.02, wonk=0.004, tint=B.tint(0.05))
B.lathe((X, 0, 0), [(0.035 * K, 0.18), (0.03 * K, 2.3)], 'enamel', uv='cylY90', wonk=0.0, tint=(1, 1, 1), **OCT)
for y in (0.6, 1.2, 1.8):
    B.lathe((X, 0, 0), [(0.04 * K, y - 0.015), (0.04 * K, y + 0.015)], 'chrome', tint=(0.88, 0.9, 0.92), **OCT)
B.lathe((X, 0, 0), [(0.05 * K, 2.3), (0.06 * K, 2.34), (0.05 * K, 2.39), (0.0, 2.41)], 'brass', tint=(1.05, 1, 0.9), **OCT)
B.blk((X + 0.04, 0.35, 0.02), (0.02, 0.07, 0.03), 'chrome', bev=0.006, tint=(0.8, 0.82, 0.85))  # cleat
B.box((X + 0.05, 1.32, 0.02), (0.006, 1.94, 0.006), 'paper', tint=(0.95, 0.92, 0.85))  # halyard
B.box((X + 0.05, 0.33, 0.035), (0.03, 0.02, 0.02), 'paper', tint=(0.95, 0.92, 0.85))
# ------------------------------------------------------------------ the flag (part0): 1.0 x 0.56, four rippled strips
W, H, N = 1.0, 0.56, 4
y0, y1 = PY - H / 2 + 0.01, PY + H / 2 + 0.01
zs = [0.0, 0.035, -0.03, 0.035, -0.02]
for i in range(N):
    a, b = i / N, (i + 1) / N
    xa, xb = PX + a * W, PX + b * W
    za, zb = zs[i], zs[i + 1]
    pts = [(xa, y0 - a * 0.03, za), (xb, y0 - b * 0.03, zb), (xb, y1 - b * 0.02, zb), (xa, y1 - a * 0.02, za)]
    C.quad(pts, pt.sheet_mat('cards', 'flag'), uv=pt.card_sub('flag', a, 0, b, 1), double=True, tint=(1, 1, 1))
for y in (y0 + 0.04, y1 - 0.04):  # toggles on the halyard
    C.box((PX - 0.01, y, 0.0), (0.03, 0.02, 0.02), 'brass', tint=(0.9, 0.85, 0.7))
for (x, z, c) in ((-0.2, 0.2, 'deco_tuft_a'), (-0.24, -0.2, 'deco_tuft_b'), (-0.47, 0.16, 'deco_tuft_b')):
    tuft(B, x, z, rnd.uniform(0.85, 1.05), c, rnd.uniform(0, 3))

M.bake_opts = dict(ao_dist=0.35, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08)
M.export(pt.model_out(ID), budget_kb=BUDGET_KB)
