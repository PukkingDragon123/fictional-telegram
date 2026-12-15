"""The painted construction kit for free-building (src/game/construct/kit/index.js), one GLB each.

    <bvenv python> tools/blender/kit.py  ->  src/assets/models/kit/*.glb + kit/manifest.js

Units: 1 tile = 1 world unit (10 voxels). Origins and orientation (what the build kit's adapter
expects; it fits each piece by its bounding box, so the boxes below are exact):
  wall, wall_door, wall_window   length 1 along X (x -0.5..0.5), height WALL_H (y 0..1.4), faces
                                 +z / -z (z -0.08..0.08); origin bottom centre. snap 'edge'.
  corner_post                    0.3 x (WALL_H + 0.05) x 0.3, origin bottom centre. snap 'corner'.
  floor                          1 x 0.06 x 1, origin bottom centre, boards along X. snap 'tile'.
  roof_gable                     one section of a gable roof: 1 along the ridge (X), span 2.4 across
                                 (Z, 2 tiles + eaves), rise 1.2; origin at the wall top, centred.
                                 Repeat along X; the adapter stretches span / rise. snap 'edge'.
  roof_end                       the gable triangle that closes a roof end: 2.0 wide (X), 1.2 tall,
                                 0.12 thick, origin at the wall top, centred. snap 'edge'.
  table, chair                   furniture, origin bottom centre, front +z. snap 'tile'.
Materials: the shared painted texture set; walls are pine planks (the adapter tints for other
wall materials, or `<id>_<material>` variants can be added here).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
import pt  # noqa: E402

OUT = os.path.join(pt.ROOT, 'src', 'assets', 'models', 'kit')
WALL_H = 1.4
T = 0.16  # wall thickness
BAKE = dict(ao_dist=0.4, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08, ground=False)
SIZES = {}


def export(M, name, snap, size):
    M.bake_opts = BAKE
    M.export(os.path.join(OUT, name + '.glb'))
    SIZES[name] = (snap, size)


# ------------------------------------------------------------------ walls
def plank_rows(B, x0, x1, y0, y1, z, face, rnd, skip=None):
    """horizontal clapboards on one face (z = the face plane, face = +1 / -1), each a little
    proud at its bottom edge like real lap siding; skip(xa, xb, ya, yb) -> list of x spans to keep"""
    rows = int(round((y1 - y0) / 0.155))
    h = (y1 - y0) / rows
    for i in range(rows):
        ya, yb = y0 + i * h, y0 + (i + 1) * h
        spans = skip(ya, yb) if skip else [(x0, x1)]
        for (a, b) in spans:
            if b - a < 0.02:
                continue
            cz = z + face * 0.012
            B.rbox(((a + b) / 2, (ya + yb) / 2, cz), (b - a, h - 0.008, 0.028), 'wood', r=0.008, wonk=0.0015,
                   rot=(face * -4, 0, 0), uv_rot90=True, tint=B.tint(0.07, (1.0, 0.97, 0.94)), uv_off=(rnd.random(), rnd.random()))


def wall_base(B, rnd, opening=None):
    """frame + clapboards both faces; opening = (x0, x1, y0, y1) cut through"""
    # sill plate + top plate (the full length, so pieces butt cleanly)
    B.rbox((0, 0.04, 0), (1.0, 0.08, T), 'wood_dark', r=0.01, wonk=0.001)
    B.rbox((0, WALL_H - 0.04, 0), (1.0, 0.08, T + 0.02), 'wood_dark', r=0.012, wonk=0.001)
    # core (hidden mostly: fills between the two skins)
    def skip(ya, yb):
        if not opening:
            return [(-0.5, 0.5)]
        ox0, ox1, oy0, oy1 = opening
        if yb <= oy0 or ya >= oy1:
            return [(-0.5, 0.5)]
        return [(-0.5, ox0), (ox1, 0.5)]
    for face in (1, -1):
        plank_rows(B, -0.5, 0.5, 0.08, WALL_H - 0.08, face * (T / 2 - 0.028), face, rnd, skip)
    # studs at both ends (cover the plank ends), a corner board look
    for x in (-0.5 + 0.03, 0.5 - 0.03):
        B.rbox((x, WALL_H / 2, 0), (0.06, WALL_H - 0.16, T - 0.01), 'wood_dark', r=0.01, tint=(0.95, 0.9, 0.85))


def wall():
    M = pt.Model('wall', seed=31)
    B = M.obj('body', smooth_angle=40)
    wall_base(B, M.rng)
    export(M, 'wall', 'edge', [1, WALL_H, T])


def wall_door():
    M = pt.Model('wall_door', seed=32)
    B = M.obj('body', smooth_angle=40)
    x0, x1, y1 = -0.27, 0.27, 1.12
    wall_base(B, M.rng, (x0, x1, 0, y1))
    # inside the opening: jamb linings, a head with a little keystone, threshold
    for x in (x0 - 0.03, x1 + 0.03):
        B.rbox((x, y1 / 2 + 0.04, 0), (0.06, y1, T + 0.04), 'trim', r=0.014, wonk=0.002)
    B.rbox((0, y1 + 0.05, 0), (x1 - x0 + 0.2, 0.1, T + 0.05), 'trim_shade', r=0.018, wonk=0.002)
    B.rbox((0, y1 + 0.07, T / 2 + 0.03), (0.09, 0.13, 0.03), 'trim', r=0.012, taper=0.25)
    B.rbox((0, 0.02, 0), (x1 - x0, 0.04, T + 0.02), 'stone', r=0.01)
    export(M, 'wall_door', 'edge', [1, WALL_H, T])


def wall_window():
    M = pt.Model('wall_window', seed=33)
    B = M.obj('body', smooth_angle=40)
    GL = M.obj('glass')
    x0, x1, y0, y1 = -0.24, 0.24, 0.55, 1.08
    wall_base(B, M.rng, (x0, x1, y0, y1))
    # frame through the wall, sash cross, sill + head, glass both sides of the cross
    for x in (x0 - 0.025, x1 + 0.025):
        B.rbox((x, (y0 + y1) / 2, 0), (0.05, y1 - y0 + 0.05, T + 0.04), 'trim', r=0.012, wonk=0.002)
    B.rbox((0, y1 + 0.03, 0), (x1 - x0 + 0.1, 0.06, T + 0.04), 'trim_shade', r=0.014)
    B.rbox((0, y0 - 0.035, 0), (x1 - x0 + 0.16, 0.05, T + 0.1), 'trim', r=0.015, wonk=0.002)
    B.rbox((0, (y0 + y1) / 2, 0), (0.03, y1 - y0, 0.03), 'trim', r=0.0)
    B.rbox((0, (y0 + y1) / 2 + 0.03, 0), (x1 - x0, 0.03, 0.03), 'trim', r=0.0)
    for (a, b) in ((x0, 0), (0, x1)):
        for (c, d) in ((y0, (y0 + y1) / 2 + 0.03), ((y0 + y1) / 2 + 0.03, y1)):
            for z in (0.002, -0.002):
                GL.quad([(a, c, z), (b, c, z), (b, d, z), (a, d, z)] if z > 0 else [(b, c, z), (a, c, z), (a, d, z), (b, d, z)], 'glass', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # a little flower box under the window, outside (+z)
    B.rbox((0, y0 - 0.12, T / 2 + 0.07), (x1 - x0 + 0.1, 0.1, 0.1), 'green', r=0.015, wonk=0.003)
    w, h = pt.card_size('flowers_a', 64)
    B.card((0, y0 - 0.07 + h * 0.4, T / 2 + 0.08), (x1 - x0 + 0.12, h * 0.8), 'flowers_a', normal=(0, 0.45, 1), double=True)
    export(M, 'wall_window', 'edge', [1, WALL_H, T])


# ------------------------------------------------------------------ corner post
def corner_post():
    M = pt.Model('corner_post', seed=34)
    B = M.obj('body', smooth_angle=50)
    H = WALL_H + 0.05
    B.rbox((0, 0.06, 0), (0.3, 0.12, 0.3), 'stone', r=0.03, wonk=0.006)
    B.rbox((0, H / 2 + 0.04, 0), (0.22, H - 0.12, 0.22), 'wood', r=0.035, segs=(1, 3, 1), wonk=0.004, tint=(0.95, 0.88, 0.8))
    B.rbox((0, H - 0.03, 0), (0.28, 0.06, 0.28), 'wood_dark', r=0.02, wonk=0.003)
    export(M, 'corner_post', 'corner', [0.3, H, 0.3])


# ------------------------------------------------------------------ floor tile
def floor():
    M = pt.Model('floor', seed=35)
    B = M.obj('body', smooth_angle=40)
    n = 5
    for i in range(n):
        z = -0.5 + (i + 0.5) / n
        B.rbox((0, 0.03, z), (1.0, 0.06, 1 / n - 0.008), 'wood_honey', r=0.008, wonk=0.0015, uv_rot90=True,
               tint=B.tint(0.06), uv_off=(M.rng.random(), M.rng.random()))
    # nail heads
    for i in range(n):
        z = -0.5 + (i + 0.5) / n
        for x in (-0.46, 0.46):
            B.rbox((x, 0.061, z), (0.016, 0.004, 0.016), 'iron', r=0.0)
    export(M, 'floor', 'tile', [1, 0.06, 1])


# ------------------------------------------------------------------ roof section + gable end
RISE, SPAN = 1.2, 2.4


def roof_gable():
    M = pt.Model('roof_gable', seed=36)
    B = M.obj('body', smooth_angle=50)
    half = SPAN / 2
    L = math.hypot(half, RISE) + 0.02
    ang = math.degrees(math.atan2(RISE, half))
    for side in (1, -1):
        cz, cy = side * half / 2, RISE / 2
        nrm = pt.Vector((0, half, side * RISE)).normalized()  # outward normal of the slope
        c = pt.Vector((0, cy, cz)) - nrm * 0.035
        B.rbox(tuple(c), (1.0, 0.07, L), 'shingles', r=0.02, segs=(1, 1, 3), wonk=0.002,
               rot=(ang if side > 0 else -ang, 0, 0), faces_mat={'ny': 'wood_dark'}, tint=(1, 1, 1),
               uv_off=(0, 0.25 * side))
    B.cyl((-0.5, RISE + 0.005, 0), (0.5, RISE + 0.005, 0), 0.06, 'ridge', sides=7, caps=False, tint=(1, 1, 1))
    # fascia boards along both eaves
    for side in (1, -1):
        B.rbox((0, 0.02, side * (half - 0.02)), (1.0, 0.07, 0.04), 'trim', r=0.012, rot=(-ang * side * 0.0, 0, 0))
    export(M, 'roof_gable', 'edge', [1, RISE, SPAN])


def roof_end():
    M = pt.Model('roof_end', seed=37)
    B = M.obj('body', smooth_angle=40)
    G = M.obj('glow')
    W2 = 1.0
    # vertical boards in a triangle, a round vent lit at night
    B.poly([(-W2, 0, 0.06), (W2, 0, 0.06), (0, RISE, 0.06)], 'wood', thick=0.12, tint=(0.98, 0.92, 0.86))
    B.ring((0, RISE * 0.42, 0.065), (0, 0, 1), 0.11, 0.15, 0.02, 'trim', sides=12)
    G.card((0, RISE * 0.42, 0.064), (0.24, 0.24), 'round_window', mat='cards_lamp')
    export(M, 'roof_end', 'edge', [2 * W2, RISE, 0.12])


# ------------------------------------------------------------------ furniture
def table():
    M = pt.Model('table', seed=38)
    B = M.obj('body', smooth_angle=50)
    W, D, H = 0.82, 0.6, 0.62
    B.rbox((0, H - 0.03, 0), (W, 0.06, D), 'wood_honey', r=0.025, segs=(2, 1, 1), wonk=0.003, tint=(0.95, 0.86, 0.76))
    B.rbox((0, H - 0.09, 0), (W - 0.12, 0.07, D - 0.12), 'wood', r=0.01, tint=(0.85, 0.76, 0.68))
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.rbox((sx * (W / 2 - 0.08), (H - 0.06) / 2, sz * (D / 2 - 0.08)), (0.06, H - 0.06, 0.06), 'wood', r=0.015, taper=-0.15, wonk=0.003, tint=(0.88, 0.8, 0.72))
    # a checked runner + a little jar of flowers
    B.rbox((0, H + 0.003, 0), (0.24, 0.006, D + 0.02), 'fabric_red', r=0.0, tint=(1, 1, 1))
    B.lathe((0.18, H, -0.05), [(0.03, 0), (0.035, 0.05), (0.025, 0.08)], 'glassware', sides=7, close_bottom=True)
    B.blob((0.18, H + 0.12, -0.05), 0.04, 'leaf', seg=(6, 3), flat_bottom=False)
    B.blob((0.2, H + 0.15, -0.04), 0.022, 'fabric_pink', seg=(5, 3), flat_bottom=False)
    B.blob((0.16, H + 0.14, -0.07), 0.02, 'duck', seg=(5, 3), flat_bottom=False)
    export(M, 'table', 'tile', [W, H + 0.17, D])


def chair():
    M = pt.Model('chair', seed=39)
    B = M.obj('body', smooth_angle=50)
    W, D, SH = 0.42, 0.42, 0.42
    B.rbox((0, SH - 0.025, 0), (W, 0.05, D), 'wood_honey', r=0.02, wonk=0.003, tint=(0.95, 0.86, 0.76))
    B.rbox((0, SH + 0.015, 0.01), (W - 0.06, 0.035, D - 0.08), 'fabric_red', r=0.016, wonk=0.002, tint=(1, 1, 1))
    for sx in (-1, 1):
        for sz in (-1, 1):
            h = SH - 0.05 if sz > 0 else 0.86
            B.rbox((sx * (W / 2 - 0.04), h / 2, sz * (D / 2 - 0.04)), (0.045, h, 0.045), 'wood', r=0.012, wonk=0.002, tint=(0.88, 0.8, 0.72))
    for y in (0.58, 0.7, 0.82):  # back slats
        B.rbox((0, y, -(D / 2 - 0.04)), (W - 0.06, 0.06, 0.03), 'wood_honey', r=0.01, sag=0.01, tint=(0.95, 0.86, 0.76))
    B.rbox((0, 0.14, 0), (W - 0.08, 0.025, 0.025), 'wood', r=0.0, tint=(0.8, 0.72, 0.64))
    export(M, 'chair', 'tile', [W, 0.86, D])


def write_manifest():
    lines = [
        '// [v34 paint] The painted construction kit (generated by tools/blender/kit.py: do not edit).',
        '// KIT[id] = { url, size: [w, h, d] (world units, 1 tile = 1), snap: edge | corner | tile }',
        '// Load with paintedModel(id) / paintedModelSync(id) from src/world/painted.js. Origins: bottom centre',
        '// (walls: length along X, faces +-z; roof_gable / roof_end: origin at the wall top), front +z.',
    ]
    for name in SIZES:
        lines.append(f"import {name} from './{name}.glb?url';")
    lines.append('')
    lines.append('export const KIT = {')
    for name, (snap, size) in SIZES.items():
        sz = ', '.join(f'{v:g}' for v in size)
        lines.append(f"  {name}: {{ url: {name}, size: [{sz}], snap: '{snap}' }},")
    lines.append('};')
    lines.append('')
    with open(os.path.join(OUT, 'manifest.js'), 'w') as f:
        f.write('\n'.join(lines))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for fn in (wall, wall_door, wall_window, corner_post, floor, roof_gable, roof_end, table, chair):
        fn()
    write_manifest()
