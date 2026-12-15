"""Beaver Lodge (1x1, structureModels.lodgeModel): a mound of sticks and mud standing in shore water,
sticks poking out round the waterline. Built for a water depth of 7 voxels (most shore tiles; the
voxel model and its 'sign:lodge' decal follow the real depth: report, the lead offsets the painted
model by (depthVox - 7) * 0.1). The dome stays inside the decal's ellipse on the land (+z) side so
the sign sits on it.
    <bvenv python> tools/blender/models/lodge.py
"""
import os, sys  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _resort_kit import *  # noqa: F401,F403,E402

ID = 'lodge'
M, B, G, rnd = model(ID, seed=77)
D = 7                      # reference water depth (voxels)
W = D * 0.1                # water surface
YC = (D - 2) * 0.1 + 0.05  # dome centre (= the decal's yc)
RY = 0.92


def rad(y):
    t = (y - YC) / RY
    return 0.7 * math.sqrt(max(0.0, 1 - t * t)) + 0.04 if y > YC else 0.74


# ------------------------------------------------------------------ the mound: stepped mud-and-stick tiers
ys = [-0.15, YC - 0.1]
y = YC
while y < YC + RY - 0.12:
    ys.append(y)
    y += 0.15
ys.append(YC + RY - 0.04)
prof = []
for i, y in enumerate(ys):
    r = rad(y)
    prof.append((r, y))
    if 1 < i < len(ys) - 1:
        prof.append((r * 0.93, y + 0.012))  # a little lip: tiers of laid sticks
B.lathe((0.03, 0, 0), prof, 'logs', sides=8, phase=22.5, squash=0.95, tint=(0.5, 0.38, 0.32), close_top=True, wonk=0.01)
# mud packed in the gaps (darker, smoother patches)
for k in range(7):
    a = rnd.uniform(0, 2 * math.pi)
    yy = rnd.uniform(W + 0.05, YC + 0.6)
    r = rad(yy) * 0.97
    x, z = math.cos(a) * r, math.sin(a) * r * 0.95
    if z > 0.2 and abs(x) < 0.6:
        continue  # keep the sign's face clean
    B.blk((x + 0.03, yy, z), (0.18, 0.1, 0.18), 'soil', bev=0.04, rot=(0, -math.degrees(a), 0), tint=(0.62, 0.52, 0.46))

# ------------------------------------------------------------------ sticks laid over the dome
COLS = [(0.6, 0.45, 0.36), (0.7, 0.54, 0.42), (0.5, 0.38, 0.3), (0.82, 0.62, 0.44)]
n = 0
while n < 26:
    a = rnd.uniform(0, 2 * math.pi)
    yy = rnd.uniform(W, YC + RY - 0.2)
    r = rad(yy) + 0.015
    x, z = math.cos(a) * r, math.sin(a) * r * 0.95
    if z > 0.15 and abs(x) < 0.62 and yy < W + 0.85:
        continue
    t = (-math.sin(a), 0, math.cos(a))
    L = rnd.uniform(0.25, 0.42)
    tilt = rnd.uniform(-0.14, 0.14)
    p0 = (x + 0.03 - t[0] * L / 2, yy - tilt, z - t[2] * L / 2)
    p1 = (x + 0.03 + t[0] * L / 2, yy + tilt, z + t[2] * L / 2)
    B.beam(p0, p1, 0.055, 0.055, 'logs', bev=0.012, ends='logend_sq_a', tint=rnd.choice(COLS))
    n += 1

# ------------------------------------------------------------------ sticks poking out round the waterline (out and up)
n = 0
while n < 14:
    a = rnd.uniform(0, 2 * math.pi)
    r0 = rnd.uniform(0.5, 0.66)
    x0, z0 = math.cos(a) * r0, math.sin(a) * r0
    if z0 > 0.05 and abs(x0) < 0.75:
        continue  # not across the sign (land side)
    y0 = W - 0.05 + rnd.uniform(0, 0.3)
    p1 = (x0 * 1.38 + 0.03, W + 0.35 + rnd.uniform(0, 0.2), z0 * 1.38)
    B.beam((x0 + 0.03, y0, z0), p1, 0.05, 0.05, 'logs', bev=0.012, ends='logend_sq_b', tint=(0.9, 0.68, 0.46))
    n += 1
# two at the land side's corners, clear of the sign
for x in (-0.66, 0.7):
    B.beam((x * 0.8, W, 0.42), (x * 1.08, W + 0.45, 0.6), 0.05, 0.05, 'logs', bev=0.012, ends='logend_sq_b', tint=(0.9, 0.68, 0.46))
# a fresh green twig on top + moss in the crown
B.beam((0.0, YC + RY - 0.06, -0.05), (0.18, YC + RY + 0.1, -0.12), 0.04, 0.04, 'logs', bev=0.01, tint=(0.9, 0.7, 0.5))
B.box((0.2, YC + RY + 0.13, -0.13), (0.08, 0.05, 0.06), 'leaf', rot=(0, 30, 20))
B.blk((-0.08, YC + RY - 0.03, 0.05), (0.22, 0.05, 0.18), 'moss', bev=0.02, tint=(0.95, 1.0, 0.9))

finish(M, ID, 40)
