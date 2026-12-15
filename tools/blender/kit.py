"""The painted construction kit for free-building (src/game/construct/kit/index.js), blocky painted
style (tools/blender/STYLE.md). One gzipped GLB per piece + alias entries that share a GLB.

    <bvenv python> tools/blender/kit.py [name ...]  ->  src/assets/models/kit/*.glb.gz + kit/manifest.js

Units: 1 tile = 1 world unit. Origins / orientation (the adapter fits each piece by the manifest's
nominal size and its bounding box, so the boxes below are exact):
  wall_*, wall_door_*, wall_window_*   along X (x -0.5..0.5), y 0..KH, thickness T across Z, +z = outside
                                       (shutters, flower box). The wall's height sets the kit's wall height.
                                       Door opening x -0.3..0.3, y 0..1.2 (the leaf is door_leaf);
                                       window opening x -0.25..0.25, y 0.6..1.2.
  door_leaf*        hinge at x 0, closed along +X (0..0.6), y 0..1.2, z -0.035..0.035.
  corner_post*      0.3 x (KH + 0.05) x 0.3 at the vertex.
  floor*            one tile, 1 x 0.06 x 1.
  roof_gable*       a 1-long section of a gable: span 2.4 across Z (2 tiles + 0.2 eaves), rise 1.2, base
                    y 0 = wall top. Four terraced shingle courses a side (voxel steps), a ridge cap.
  roof_end*         the gable triangle under a roof end: 2.0 wide, 1.2 tall, 0.12 thick, in the wall's material.
  roof_hip*         a hip end: footprint 1.2 (X, outer end at -x) x 2.4 (Z), rise 1.2; terraced courses
                    stepped round the corners like a voxel pyramid. The adapter puts gable sections between.
  roof_flat         a flat roof deck tile 1 x 0.1 x 1; roof_flat_edge* a 1-long parapet (outer face +z),
                    roof_flat_corner* its corner block.
  chimney           a brick stack 0.44 x 1.7 x 0.44 from the wall top (stretched to the roof's rise).
  cx_* (furniture)  origin at the footprint's ground centre, front +z, world scale (1 tile = 1).
Variants: `<id>_<material>` per wall material / roof colour; most are aliases (retex / tint of a base GLB).
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
import pt  # noqa: E402
import blocky as bk  # noqa: E402

OUT = os.path.join(pt.ROOT, 'src', 'assets', 'models', 'kit')
KH = 1.6        # wall height (8 courses of 0.2): squat, cartoony
T = 0.2         # wall thickness
DOOR = (-0.3, 0.3, 0.0, 1.2)
WIN = (-0.25, 0.25, 0.6, 1.2)
SPAN, RISE = 2.4, 1.2
BAKE = dict(ao_dist=0.4, ao_rays=20, ao_strength=0.45, base_dark=0.9, base_h=0.3, top_light=0.08, ground=False)
ENTRIES = {}  # id -> dict (snap, size) + base / retex / tint for aliases
BUILT = []
WALL_COLS = ('cream', 'mint', 'rose', 'sky', 'butter')
ROOF_COLS = ('slate', 'green', 'cedar', 'thatch', 'teal')


def model(name, seed):
    M = pt.Model(name, seed=seed)
    return M, M.obj('body')


DRY = False  # a partial run registers the other steps' entries (sizes, aliases) without building them


def export(M, name, snap, size, bake=None):
    ENTRIES[name] = dict(snap=snap, size=size)
    if DRY:
        return
    M.bake_opts = bake or BAKE
    M.export(os.path.join(OUT, name + '.glb'), budget_kb=15)  # every kit piece is a small prop
    BUILT.append(name)


def alias(name, base, retex=None, tint=None):
    e = dict(ENTRIES.get(base, {}))
    e.pop('base', None)
    ENTRIES[name] = dict(base=base, retex=retex or {}, tint=tint or {}, snap=e.get('snap', 'tile'), size=e.get('size'))


def clamp_box(G, lo, hi):
    """keep every vertex inside the nominal box (wonk must not grow the bounding box the adapter reads)"""
    G.warp(0, lambda p: pt.Vector(tuple(min(max(p[i], lo[i]), hi[i]) for i in range(3))))


def spans(y0, y1, op, x0=-0.5, x1=0.5):
    """x spans of a course y0..y1 around an opening (x0, x1, y0, y1); None = full"""
    if not op or y1 <= op[2] + 1e-6 or y0 >= op[3] - 1e-6:
        return [(x0, x1)]
    return [(x0, op[0]), (op[1], x1)]


# ====================================================================== walls
def planks_body(B, rnd, op):
    """board courses on both faces of a dark core, a proud skirting and top plate"""
    B.box((0, KH / 2, 0), (1.0, KH, T - 0.08), 'wood_deep', drop=('px', 'nx'))
    ys = [0.1 + 0.2 * i for i in range(8)]
    for i, ya in enumerate(ys[:-1]):
        yb = ya + 0.2
        for (a, b) in spans(ya, yb, op):
            for face in (1, -1):
                # one joint per course, staggered: the gap shows the dark core (a seam)
                cut = a + (b - a) * (0.35 + 0.3 * ((i + (face > 0)) % 2)) if b - a > 0.6 else None
                parts = [(a, cut - 0.006), (cut + 0.006, b)] if cut else [(a, b)]
                for (pa, pb) in parts:
                    B.beam((pa, ya + 0.1, face * (T / 2 - 0.02)), (pb, ya + 0.1, face * (T / 2 - 0.02)), 0.05, 0.2, 'wood', bev=0.022,
                           drop=('back',), caps=(False, False), wonk=0.002, tint=B.tint(0.07, (1.0, 0.96, 0.92)), uv_rot90=True)
    B.blk((0, 0.05, 0), (1.0, 0.1, T + 0.03), 'wood_dark', bev=0.02, drop=('ny', 'px', 'nx'))
    B.blk((0, KH - 0.05, 0), (1.0, 0.1, T + 0.04), 'wood_dark', bev=0.025, drop=('px', 'nx'))


def logs_body(B, rnd, op):
    """square logs right through the wall, bevelled both faces (the grooves read as chinking);
    log-end cards where an opening cuts them"""
    for i in range(8):
        ya, yb = 0.2 * i, 0.2 * (i + 1)
        for (a, b) in spans(ya, yb, op):
            caps = (abs(a + 0.5) > 1e-6, abs(b - 0.5) > 1e-6)
            B.beam((a, ya + 0.1, 0), (b, ya + 0.1, 0), T, 0.2, 'logs', bev=0.035, ends=bk.LOG_ENDS[i % 2], end_mat='logend',
                   caps=caps, drop=('bottom',) if i else ('bottom',), keep_bev=('fbev_lo', 'bbev_lo'), wonk=0.003,
                   tint=B.tint(0.06), uv_off=(rnd.random(), 0.25 * i))


STONE_COURSES = [(0.0, 0.22), (0.22, 0.42), (0.42, 0.6), (0.6, 0.8), (0.8, 0.98), (0.98, 1.2), (1.2, 1.41), (1.41, 1.6)]


def stone_body(B, rnd, op):
    """rubble stone courses: blocks of random length right through the wall, a mortar core
    showing in the joints"""
    B.box((0, KH / 2, 0), (1.0, KH, T - 0.05), 'stone_dark', drop=('px', 'nx'), tint=(1.15, 1.1, 1.0))
    for ci, (ya, yb) in enumerate(STONE_COURSES):
        for (a, b) in spans(ya, yb, op):
            x = a
            while x < b - 1e-6:
                L = rnd.uniform(0.2, 0.42)
                if b - (x + L) < 0.16:
                    L = b - x
                xa, xb = x + (0.008 if x > a + 1e-6 else 0), x + L - (0.008 if x + L < b - 1e-6 else 0)
                B.blk(((xa + xb) / 2, (ya + yb) / 2, 0), (xb - xa, yb - ya - 0.012, T), 'stone', bev=0.035,
                      drop=('px', 'nx', 'ny') if ci == 0 else ('px', 'nx'), wonk=0.006,
                      tint=B.tint(0.08, rnd.choice([(1, 1, 1), (1.04, 1.0, 0.94), (0.94, 0.95, 0.98)])))
                x += L


def brick_body(B, rnd, op):
    """a flat wall in the brick texture (plaster walls retexture it), a stone plinth course, a wood top plate"""
    y0, y1 = 0.2, KH - 0.1
    pieces = []
    if not op:
        pieces.append((-0.5, 0.5, y0, y1))
    else:
        ox0, ox1, oy0, oy1 = op
        pieces += [(-0.5, ox0, y0, y1), (ox1, 0.5, y0, y1), (ox0, ox1, max(oy1, y0), y1)]
        if oy0 > y0:
            pieces.append((ox0, ox1, y0, oy0))
    for (a, b, c, d) in pieces:
        if b - a < 1e-6 or d - c < 1e-6:
            continue
        B.box(((a + b) / 2, (c + d) / 2, 0), (b - a, d - c, T), 'brick', drop=('px', 'nx'), uv_off=(0.0, 0.0), tint=(1, 1, 1))
    for (a, b) in spans(0.0, 0.2, op):
        B.blk(((a + b) / 2, 0.1, 0), (b - a, 0.2, T + 0.04), 'stone', bev=0.03, drop=('ny', 'px', 'nx') if abs(a + 0.5) < 1e-6 and abs(b - 0.5) < 1e-6 else ('ny',),
              wonk=0.004, tint=(0.95, 0.94, 0.92))
    B.blk((0, KH - 0.05, 0), (1.0, 0.1, T + 0.04), 'wood_dark', bev=0.025, drop=('px', 'nx'))


BODIES = {'planks': planks_body, 'logs': logs_body, 'stone': stone_body, 'brick': brick_body}
TRIM = {'planks': 'trim', 'logs': 'wood_dark', 'stone': 'stone_warm', 'brick': 'trim'}


def door_frame(B, fam):
    x0, x1, _, y1 = DOOR
    tm = TRIM[fam]
    if fam == 'stone':
        # dressed jamb stones, alternating long / short, a lintel with a keystone
        y = 0.0
        k = 0
        while y < y1 - 1e-6:
            h = min(0.3 if k % 2 == 0 else 0.24, y1 - y)
            for x, s in ((x0 - 0.06, -1), (x1 + 0.06, 1)):
                w = 0.14 if k % 2 == 0 else 0.1
                B.blk((x + s * (w - 0.12) / 2, y + h / 2, 0), (w, h - 0.012, T + 0.04), tm, bev=0.03, axis='y', wonk=0.004, tint=B.tint(0.05))
            y += h
            k += 1
        B.blk((0, y1 + 0.1, 0), (x1 - x0 + 0.36, 0.2, T + 0.05), tm, bev=0.035, wonk=0.004)
        B.blk((0, y1 + 0.12, T / 2 + 0.04), (0.14, 0.26, 0.05), tm, bev=0.025, axis='y', tint=(1.06, 1.04, 1.0))
    elif fam == 'logs':
        for x in (x0 - 0.05, x1 + 0.05):
            B.blk((x, y1 / 2, 0), (0.1, y1, T + 0.03), 'wood_dark', bev=0.025, axis='y', drop=('ny',), wonk=0.003)
        B.beam((x0 - 0.16, y1 + 0.08, 0), (x1 + 0.16, y1 + 0.08, 0), T + 0.06, 0.16, 'logs', bev=0.035, ends='logend_sq_a',
               end_mat='logend', tint=(0.92, 0.88, 0.84))
    else:
        for x in (x0 - 0.04, x1 + 0.04):
            B.blk((x, y1 / 2, 0), (0.08, y1, T + 0.05), tm, bev=0.02, axis='y', drop=('ny',), wonk=0.002)
        B.blk((0, y1 + 0.06, 0), (x1 - x0 + 0.26, 0.12, T + 0.07), tm, bev=0.03, wonk=0.002, tint=(0.96, 0.94, 0.9))
        B.blk((0, y1 + 0.08, T / 2 + 0.05), (0.1, 0.18, 0.04), tm, bev=0.02, axis='y')
    # a stone step outside, a dark threshold
    B.blk((0, 0.03, T / 2 + 0.12), (x1 - x0 + 0.16, 0.06, 0.24), 'stone', bev=0.025, drop=('ny',), wonk=0.004)
    B.box((0, 0.01, 0), (x1 - x0, 0.02, T), 'wood_deep', drop=('ny',))


def window_frame(B, GL, fam, rnd):
    x0, x1, y0, y1 = WIN
    tm = TRIM[fam]
    fw = 0.06
    for x in (x0 - fw / 2, x1 + fw / 2):
        B.blk((x, (y0 + y1) / 2, 0), (fw, y1 - y0, T + 0.04), tm, bev=0.018, axis='y', wonk=0.002)
    B.blk((0, y1 + 0.05, 0), (x1 - x0 + 0.2, 0.1, T + 0.06), tm if fam != 'logs' else 'wood_dark', bev=0.025, wonk=0.002, tint=(0.95, 0.93, 0.9))
    B.blk((0, y0 - 0.04, 0.03), (x1 - x0 + 0.24, 0.08, T + 0.14), tm if fam != 'logs' else 'wood_dark', bev=0.025, wonk=0.002)
    # mullion cross
    B.box((0, (y0 + y1) / 2, 0), (0.035, y1 - y0, 0.04), 'trim', drop=('py', 'ny'))
    B.box((0, (y0 + y1) / 2 + 0.02, 0), (x1 - x0, 0.035, 0.04), 'trim', drop=('px', 'nx'))
    for z, flip in ((0.005, False), (-0.005, True)):
        pts = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        GL.quad(pts[::-1] if flip else pts, 'glass', uv=[(0, 0), (1, 0), (1, 1), (0, 1)][::-1] if flip else [(0, 0), (1, 0), (1, 1), (0, 1)])
    # chunky shutters outside, a flower box under the sill
    shut = {'planks': 'green', 'logs': 'red', 'stone': 'navy', 'brick': 'green'}[fam]
    for x in (x0 - fw - 0.11, x1 + fw + 0.11):
        B.blk((x, (y0 + y1) / 2, T / 2 + 0.03), (0.2, y1 - y0 + 0.04, 0.04), shut, bev=0.015, axis='y', wonk=0.003, uv_rot90=True)
        B.box((x, (y0 + y1) / 2, T / 2 + 0.054), (0.14, 0.035, 0.012), shut, drop=('nz',), tint=(0.8, 0.8, 0.8))
    B.blk((0, y0 - 0.15, T / 2 + 0.1), (x1 - x0 + 0.12, 0.12, 0.12), 'wood_dark', bev=0.02, wonk=0.003)
    w, h = pt.card_size('flowers_a', 64)
    B.card((0, y0 - 0.1 + h * 0.4, T / 2 + 0.1), (x1 - x0 + 0.14, h * 0.8), 'flowers_a' if fam in ('planks', 'stone') else 'flowers_b',
           normal=(0, 0.45, 1), double=True)


def wall_piece(fam, kind, seed):
    name = {'wall': 'wall', 'door': 'wall_door', 'window': 'wall_window'}[kind] + ('' if fam == 'planks' else '_' + fam)
    M, B = model(name, seed)
    GL = M.obj('glass', cast=False) if kind == 'window' else None
    op = DOOR if kind == 'door' else WIN if kind == 'window' else None
    BODIES[fam](B, M.rng, op)
    if kind == 'door':
        door_frame(B, fam)
    elif kind == 'window':
        window_frame(B, GL, fam, M.rng)
    clamp_box(B, (-0.5, 0, -1), (0.5, KH, 1))
    export(M, name, 'edge', [1, KH, T])


def walls():
    for fi, fam in enumerate(('planks', 'logs', 'stone', 'brick')):
        for ki, kind in enumerate(('wall', 'door', 'window')):
            wall_piece(fam, kind, 31 + fi * 10 + ki)
    for kind in ('wall', 'wall_door', 'wall_window'):
        alias(kind + '_birch', kind + '_logs', retex={'logs': 'birch'})
        for c in WALL_COLS:
            alias(f'{kind}_{c}', kind + '_brick', retex={'brick': 'plaster_' + c})


# ====================================================================== door leaf
def door_leaf():
    """chunky boards painted white (tinted per variant by the aliases), a Z brace inside, strap hinges,
    a square knob both sides, a little square peep window"""
    M, B = model('door_leaf_base', 61)
    W, H, D = 0.6, DOOR[3], 0.07
    n = 3
    for i in range(n):
        x0, x1 = W * i / n + 0.004, W * (i + 1) / n - 0.004
        B.blk(((x0 + x1) / 2, H / 2, 0), (x1 - x0, H, D), 'paint_white', bev=0.018, axis='y', wonk=0.002, uv_rot90=True,
              tint=B.tint(0.05))
    for y in (0.22, H - 0.22):  # ledges + brace on the inside
        B.blk((W / 2, y, -D / 2 - 0.02), (W - 0.06, 0.1, 0.04), 'paint_white', bev=0.012, tint=(0.86, 0.86, 0.86))
    B.beam((0.08, 0.26, -D / 2 - 0.02), (W - 0.08, H - 0.26, -D / 2 - 0.02), 0.04, 0.09, 'paint_white', bev=0.01,
           up=(0, 0, 1), tint=(0.86, 0.86, 0.86))
    for y in (0.22, H - 0.22):  # strap hinges outside
        B.box((0.17, y, D / 2 + 0.008), (0.3, 0.05, 0.016), 'iron', drop=('nz',))
        B.box((0.04, y, D / 2 + 0.012), (0.05, 0.08, 0.024), 'iron', drop=('nz',))
    for z in (D / 2 + 0.03, -D / 2 - 0.03):
        B.blk((W - 0.09, 0.62, z), (0.06, 0.06, 0.05), 'brass', bev=0.012)
    # peep window: a dark pane in a little frame, cross bars
    B.box((W / 2, 0.95, D / 2 + 0.002), (0.18, 0.16, 0.004), 'soot', drop=('nz',))
    for (sx, sy, cx, cy) in ((0.22, 0.03, W / 2, 1.04), (0.22, 0.03, W / 2, 0.86), (0.03, 0.18, W / 2 - 0.1, 0.95), (0.03, 0.18, W / 2 + 0.1, 0.95)):
        B.box((cx, cy, D / 2 + 0.01), (sx, sy, 0.02), 'paint_white', drop=('nz',), tint=(0.82, 0.82, 0.82))
    B.box((W / 2, 0.95, D / 2 + 0.008), (0.02, 0.16, 0.012), 'iron', drop=('nz',))
    clamp_box(B, (0, 0, -1), (W, H, 1))
    export(M, 'door_leaf_base', 'edge', [W, H, D])
    # DOOR_COLS of the build kit: honey, barn red, green (painted boards x white)
    alias('door_leaf', 'door_leaf_base', tint={'boards': 0xe6a862})
    alias('door_leaf_red', 'door_leaf_base', tint={'boards': 0xd04a3c})
    alias('door_leaf_green', 'door_leaf_base', tint={'boards': 0x4e9a5a})


# ====================================================================== corner posts
def corner_posts():
    H = KH + 0.05
    # timber (planks, plasters): a fat chamfered post on a stone block, a stepped cap
    M, B = model('corner_post', 71)
    B.blk((0, 0.08, 0), (0.3, 0.16, 0.3), 'stone', bev=0.03, drop=('ny',), wonk=0.004)
    B.blk((0, H / 2, 0), (0.24, H - 0.24, 0.24), 'wood_dark', bev=0.045, axis='y', drop=('ny', 'py'), wonk=0.004, lean=(0.008, -0.006))
    B.blk((0, H - 0.06, 0), (0.3, 0.12, 0.3), 'wood_dark', bev=0.03, tint=(1.08, 1.04, 1.0))
    clamp_box(B, (-0.15, 0, -0.15), (0.15, H, 0.15))
    export(M, 'corner_post', 'corner', [0.3, H, 0.3])
    # logs: interlocking square log ends, alternating direction, sticking out past the corner
    M, B = model('corner_post_logs', 72)
    for i in range(8):
        y = 0.2 * i + 0.1
        a = 0.17
        if i % 2 == 0:
            B.beam((-a, y, 0), (a, y, 0), 0.22, 0.2, 'logs', bev=0.035, ends=bk.LOG_ENDS[i % 2], end_mat='logend', keep_bev=('fbev_lo',),
                   drop=('bottom',), tint=B.tint(0.06))
        else:
            B.beam((0, y, -a), (0, y, a), 0.22, 0.2, 'logs', bev=0.035, ends=bk.LOG_ENDS[i % 2], end_mat='logend', drop=('bottom',),
                   tint=B.tint(0.06))
    B.blk((0, H - 0.025, 0), (0.24, 0.05, 0.24), 'wood_dark', bev=0.015)
    export(M, 'corner_post_logs', 'corner', [0.34, H, 0.34])
    # stone quoins: alternating long / short dressed blocks
    M, B = model('corner_post_stone', 73)
    y, k = 0.0, 0
    hs = [0.24, 0.18, 0.24, 0.2, 0.22, 0.18, 0.24, H - 1.5]
    for k, h in enumerate(hs):
        w = 0.32 if k % 2 == 0 else 0.26
        B.blk((0, y + h / 2, 0), (w, h - 0.014, w), 'stone_warm', bev=0.035, axis='y', drop=('ny',) if k == 0 else (), wonk=0.005,
              tint=B.tint(0.06))
        y += h
    clamp_box(B, (-0.16, 0, -0.16), (0.16, H, 0.16))
    export(M, 'corner_post_stone', 'corner', [0.32, H, 0.32])
    alias('corner_post_birch', 'corner_post_logs', retex={'logs': 'birch'})
    alias('corner_post_brick', 'corner_post_stone')
    for c in WALL_COLS:
        alias('corner_post_' + c, 'corner_post')


# ====================================================================== floors
def floors():
    # planks: four fat boards with bevels, one staggered joint each, square nail heads
    M, B = model('floor', 81)
    for i in range(4):
        z = -0.5 + 0.125 + 0.25 * i
        j = (-0.2, 0.15, -0.05, 0.3)[i]
        for (a, b) in ((-0.5, j - 0.005), (j + 0.005, 0.5)):
            B.beam((a, 0.03, z), (b, 0.03, z), 0.245, 0.06, 'wood_honey', bev=0.016, drop=('bottom',),
                   caps=(abs(a + 0.5) > 1e-6, abs(b - 0.5) > 1e-6), uv_rot90=True, tint=B.tint(0.07), wonk=0.0015)
            for x in (a + 0.04, b - 0.04):
                if abs(x) < 0.47:
                    B.box((x, 0.061, z), (0.02, 0.004, 0.02), 'iron', drop=('ny',))
    export(M, 'floor', 'tile', [1, 0.06, 1])
    # walnut parquet: 2 x 2 squares of three fat slats, each square turned (basket weave)
    M, B = model('floor_walnut', 82)
    for qi in range(2):
        for qj in range(2):
            cx, cz = -0.25 + 0.5 * qi, -0.25 + 0.5 * qj
            along = (qi + qj) % 2 == 0
            for k in range(3):
                o = -0.5 / 3 + k * 0.5 / 3
                c = (cx, 0.03, cz + o) if along else (cx + o, 0.03, cz)
                sz = (0.494, 0.06, 0.5 / 3 - 0.006) if along else (0.5 / 3 - 0.006, 0.06, 0.494)
                B.blk(c, sz, 'walnut', bev=0.014, drop=('ny',), uv_rot90=along, tint=B.tint(0.08), wonk=0.001)
    export(M, 'floor_walnut', 'tile', [1, 0.06, 1])
    # stone flags: four slabs of different sizes on a mortar bed
    M, B = model('floor_flags', 83)
    B.box((0, 0.02, 0), (1, 0.04, 1), 'stone_dark', drop=('ny', 'px', 'nx', 'pz', 'nz'), tint=(1.2, 1.15, 1.05))
    sx, sz = 0.08, -0.06
    for (x0, x1, z0, z1) in ((-0.5, sx, -0.5, sz), (sx, 0.5, -0.5, sz + 0.12), (-0.5, sx - 0.18, sz, 0.5), (sx - 0.18, 0.5, sz + 0.12, 0.5)):
        B.blk(((x0 + x1) / 2, 0.035, (z0 + z1) / 2), (x1 - x0 - 0.016, 0.05, z1 - z0 - 0.016), 'flags', bev=0.016, drop=('ny',),
              tint=B.tint(0.07), wonk=0.004)
    export(M, 'floor_flags', 'tile', [1, 0.06, 1])
    # diner checker: sixteen chunky tiles (the texture is the red / cream check)
    M, B = model('floor_checker', 84)
    for i in range(2):
        for j in range(2):
            B.blk((-0.25 + 0.5 * i, 0.03, -0.25 + 0.5 * j), (0.492, 0.06, 0.492), 'checker', bev=0.012, drop=('ny',), uv_off=(0.0, 0.0),
                  tint=(1, 1, 1))
    export(M, 'floor_checker', 'tile', [1, 0.06, 1])
    # straw mat: a woven mat with a green binding
    M, B = model('floor_straw', 85)
    B.blk((0, 0.025, 0), (1.0, 0.05, 1.0), 'straw', bev=0.012, drop=('ny', 'px', 'nx'), tint=(1, 1, 1))
    for z in (-0.46, 0.46):
        B.blk((0, 0.03, z), (1.0, 0.06, 0.08), 'leaf_dark', bev=0.015, drop=('ny', 'px', 'nx'), tint=(0.8, 0.8, 0.7))
    export(M, 'floor_straw', 'tile', [1, 0.06, 1])
    # mossy cobble: square cobbles poking out of a moss bed
    M, B = model('floor_moss', 86)
    B.box((0, 0.02, 0), (1, 0.04, 1), 'moss', drop=('ny', 'px', 'nx', 'pz', 'nz'), tint=(1, 1, 1))
    rnd = M.rng
    for i in range(3):
        for j in range(3):
            if rnd.random() < 0.12:
                continue
            cx, cz = -0.333 + 0.333 * i + rnd.uniform(-0.04, 0.04), -0.333 + 0.333 * j + rnd.uniform(-0.04, 0.04)
            w, d = rnd.uniform(0.2, 0.27), rnd.uniform(0.2, 0.27)
            B.blk((cx, 0.035, cz), (w, 0.05, d), 'stone', bev=0.02, drop=('ny',), rot=(0, rnd.uniform(-12, 12), 0), tint=B.tint(0.08), wonk=0.005)
    clamp_box(B, (-0.5, 0, -0.5), (0.5, 0.06, 0.5))
    export(M, 'floor_moss', 'tile', [1, 0.06, 1])


# ====================================================================== roofs
def terrace_prof(z_out, z_in, yb_out, yb_in, th=0.1, tread=20.0, bev=0.025, tuck=0.06):
    """profile of one terraced shingle course (local (y, z)): a riser at z_out facing out, a tread
    rising at `tread` degrees to z_in, tucked under the next course"""
    s = 1 if z_out > z_in else -1
    run = abs(z_out - z_in)
    y_in = yb_in + th
    y_out = max(yb_out + th * 0.9, y_in - run * math.tan(math.radians(tread)))
    zt = z_in - s * tuck
    yt = y_in + (y_in - y_out) / max(run, 1e-6) * tuck
    pts = [(yb_out, z_out), (y_out - bev, z_out), (y_out, z_out - s * bev), (yt, zt), (yb_in - 0.03, zt)]
    return pts, ['butt', 'bev', 'top', 'back', 'bottom']


N_ROWS = 4


def gable_section(B, mat='shingles', rnd=None):
    half = SPAN / 2
    for side in (1, -1):
        for i in range(N_ROWS):
            t0, t1 = i / N_ROWS, (i + 1) / N_ROWS
            prof, names = terrace_prof(side * half * (1 - t0), side * half * (1 - t1), RISE * t0, RISE * t1)
            j = -0.12 + 0.24 * ((i + (side > 0)) % 2) + rnd.uniform(-0.05, 0.05)
            for (a, b, caps) in ((-0.5, j - 0.004, (True, False)), (j + 0.004, 0.5, (False, True))):
                B.prism((a, 0, 0), (b, 0, 0), prof, mat, names=names, drop=('back', 'bottom'), caps=caps,
                        tint=B.tint(0.06), wonk=0.002)
    # the ridge cap: a fat block laid along the top
    B.blk((0, RISE + 0.11, 0), (1.0, 0.16, 0.3), 'ridge', bev=0.04, drop=('ny',), wonk=0.002, tint=(1, 1, 1))
    # undersides (seen when the walls are cut away or from a low angle)
    for side in (1, -1):
        p = [(-0.5, 0, side * half), (0.5, 0, side * half), (0.5, RISE, 0), (-0.5, RISE, 0)]
        B.quad(p if side < 0 else p[::-1], 'wood_dark', tint=(0.8, 0.78, 0.76))


def roof_gable():
    M, B = model('roof_gable', 91)
    gable_section(B, rnd=M.rng)
    clamp_box(B, (-0.5, -1, -2), (0.5, 3, 2))
    export(M, 'roof_gable', 'edge', [1, RISE, SPAN])
    for c in ROOF_COLS:
        alias('roof_gable_' + c, 'roof_gable', retex={'shingles': 'shingles_' + c})


def roof_hip():
    """a hip end, outer end at x -0.6, joins the gable sections at x +0.6: courses stepped round the
    corners like a voxel pyramid"""
    M, B = model('roof_hip', 92)
    half, D = SPAN / 2, SPAN / 2  # D: the piece's depth along X
    xo = -D / 2
    for i in range(N_ROWS):
        t0, t1 = i / N_ROWS, (i + 1) / N_ROWS
        d0, d1 = half * t0, half * t1
        yb0, yb1 = RISE * t0, RISE * t1
        wz = half - d0
        # end strip (along z, local z = -x)
        prof, names = terrace_prof(-(xo + d0), -(xo + d1), yb0, yb1)
        B.prism((0, 0, -wz), (0, 0, wz), prof, 'shingles', names=names, drop=('back', 'bottom'), tint=B.tint(0.06), wonk=0.002)
        # side strips (along x, local z = z)
        for side in (1, -1):
            prof, names = terrace_prof(side * (half - d0), side * (half - d1), yb0, yb1)
            B.prism((xo + d0 + 0.012, 0, 0), (D / 2, 0, 0), prof, 'shingles', names=names, drop=('back', 'bottom'), caps=(True, True),
                    tint=B.tint(0.06), wonk=0.002)
    B.blk((D / 2 - 0.1, RISE + 0.11, 0), (0.24, 0.16, 0.3), 'ridge', bev=0.04, drop=('ny',), tint=(1, 1, 1))
    B.steps((D / 2 - 0.16, RISE + 0.21, 0), (0.16, 0.08, 0.16), 2, 'ridge', inset=0.03)
    # undersides
    A, Bq, C, Dd = (xo, 0, -half), (xo, 0, half), (D / 2, 0, half), (D / 2, 0, -half)
    apex = (D / 2, RISE, 0)
    B.poly([A, apex, Bq], 'wood_dark', tint=(0.8, 0.78, 0.76))
    B.poly([Bq, apex, C], 'wood_dark', tint=(0.8, 0.78, 0.76))
    B.poly([Dd, apex, A], 'wood_dark', tint=(0.8, 0.78, 0.76))
    clamp_box(B, (xo, -1, -half - 0.01), (D / 2, 3, half + 0.01))
    export(M, 'roof_hip', 'edge', [D, RISE, SPAN])
    for c in ROOF_COLS:
        alias('roof_hip_' + c, 'roof_hip', retex={'shingles': 'shingles_' + c})


def roof_end_piece(name, mat, seed, window=True):
    """the gable triangle (in the wall's material) with a square attic window lit at night"""
    M, B = model(name, seed)
    G = M.obj('glow', cast=False)
    W2 = SPAN / 2 - 0.2
    th = 0.12
    B.poly([(-W2, 0, th / 2), (W2, 0, th / 2), (0, RISE, th / 2)], mat, thick=th, uv_rot90=(mat in ('wood', 'gable')),
           tint=(0.96, 0.92, 0.88) if mat == 'gable' else (1, 1, 1))
    B.blk((0, 0.06, 0), (2 * W2, 0.12, th + 0.04), 'wood_dark', bev=0.02, drop=('ny',))
    if window:
        y = RISE * 0.4
        s = 0.26
        G.box((0, y, th / 2 + 0.004), (s - 0.06, s - 0.06, 0.008), 'lamp', drop=('nz',), tint=(1.1, 0.9, 0.6))
        for (cx, cy, w, h) in ((0, y + s / 2, s + 0.04, 0.05), (0, y - s / 2, s + 0.08, 0.06), (-s / 2, y, 0.05, s), (s / 2, y, 0.05, s)):
            B.blk((cx, cy, th / 2 + 0.015), (w, h, 0.05), 'trim', bev=0.012, drop=('nz',))
        B.box((0, y, th / 2 + 0.012), (0.025, s - 0.06, 0.02), 'trim', drop=('nz',))
        B.box((0, y, th / 2 + 0.012), (s - 0.06, 0.025, 0.02), 'trim', drop=('nz',))
    clamp_box(B, (-W2, 0, -1), (W2, RISE, 1))
    export(M, name, 'edge', [2 * W2, RISE, th])


def roof_ends():
    roof_end_piece('roof_end', 'gable', 93)
    roof_end_piece('roof_end_logs', 'logs', 94)
    roof_end_piece('roof_end_stone', 'stone', 95)
    roof_end_piece('roof_end_brick', 'brick', 96)
    alias('roof_end_birch', 'roof_end_logs', retex={'logs': 'birch'})
    for c in WALL_COLS:
        alias('roof_end_' + c, 'roof_end_brick', retex={'brick': 'plaster_' + c})


def roof_flat():
    # the deck: four sun-bleached boards
    M, B = model('roof_flat', 97)
    for i in range(4):
        z = -0.375 + 0.25 * i
        B.beam((-0.5, 0.05, z), (0.5, 0.05, z), 0.245, 0.1, 'wood_honey', bev=0.016, drop=('bottom',), caps=(False, False),
               uv_rot90=True, tint=B.tint(0.07, (0.95, 0.92, 0.88)), wonk=0.0015)
    clamp_box(B, (-0.5, 0, -0.5), (0.5, 0.1, 0.5))
    export(M, 'roof_flat', 'tile', [1, 0.1, 1])
    # the parapet: a cream board wall with a fat shingle-coloured cap (outer face +z)
    M, B = model('roof_flat_edge', 98)
    B.box((0, 0.13, 0), (1.0, 0.26, 0.14), 'trim', drop=('px', 'nx', 'ny'), tint=(0.95, 0.92, 0.88))
    B.blk((0, 0.27, 0.0), (1.0, 0.06, 0.18), 'shingles', bev=0.02, drop=('px', 'nx'), tint=(1, 1, 1))
    B.box((0, 0.03, 0.075), (1.0, 0.06, 0.02), 'wood_dark', drop=('px', 'nx', 'nz'))
    clamp_box(B, (-0.5, 0, -0.09), (0.5, 0.3, 0.09))
    export(M, 'roof_flat_edge', 'edge', [1, 0.3, 0.18])
    M, B = model('roof_flat_corner', 99)
    B.box((0, 0.13, 0), (0.18, 0.26, 0.18), 'trim', drop=('ny',), tint=(0.92, 0.9, 0.86))
    B.blk((0, 0.28, 0), (0.22, 0.08, 0.22), 'shingles', bev=0.025, tint=(1, 1, 1))
    export(M, 'roof_flat_corner', 'tile', [0.22, 0.32, 0.22])
    for c in ROOF_COLS:
        alias('roof_flat_edge_' + c, 'roof_flat_edge', retex={'shingles': 'shingles_' + c})
        alias('roof_flat_corner_' + c, 'roof_flat_corner', retex={'shingles': 'shingles_' + c})


def chimney():
    M, B = model('chimney', 101)
    H = 1.7
    mk = B.mark()
    B.blk((0, (H - 0.3) / 2, 0), (0.4, H - 0.3, 0.4), 'brick', bev=0.03, axis='y', drop=('ny', 'py'), tint=(1, 1, 1))
    B.blk((0, H - 0.25, 0), (0.48, 0.1, 0.48), 'stone_warm', bev=0.025)
    B.blk((0, H - 0.13, 0), (0.42, 0.14, 0.42), 'brick', bev=0.02, axis='y', drop=('ny',), tint=(0.92, 0.9, 0.9))
    B.box((0, H - 0.055, 0), (0.28, 0.01, 0.28), 'soot', drop=('ny',))
    for x in (-0.09, 0.1):
        B.blk((x, H - 0.0, 0.02), (0.1, 0.12, 0.1), 'clay', bev=0.02, axis='y', drop=('ny',), tint=B.tint(0.06))
        B.box((x, H + 0.061, 0.02), (0.05, 0.004, 0.05), 'soot', drop=('ny',))
    B.warp(mk, lambda p: pt.Vector((p.x + 0.025 * p.y / H, p.y, p.z)))
    export(M, 'chimney', 'tile', [0.48, H + 0.06, 0.48])


# ====================================================================== furniture (cx_*)
def table():
    M, B = model('table', 111)
    W, D, H = 0.84, 0.64, 0.62
    B.blk((0, H - 0.04, 0), (W, 0.08, D), 'wood_honey', bev=0.025, sag=0.006, segs=2, tint=(0.95, 0.86, 0.76))
    B.box((0, H - 0.12, 0), (W - 0.14, 0.08, D - 0.14), 'wood', drop=('py',), tint=(0.85, 0.76, 0.68))
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.blk((sx * (W / 2 - 0.08), (H - 0.08) / 2, sz * (D / 2 - 0.08)), (0.08, H - 0.08, 0.08), 'wood', bev=0.016, axis='y',
                  drop=('py',), lean=(sx * 0.012, sz * 0.008), tint=(0.88, 0.8, 0.72))
    B.box((0, H + 0.003, 0), (0.26, 0.006, D + 0.03), 'plaid', drop=('ny',), tint=(1, 1, 1))
    # a square jar of flowers
    B.box((0.2, H + 0.05, -0.06), (0.08, 0.1, 0.08), 'glassware', drop=('ny',))
    B.blk((0.2, H + 0.15, -0.06), (0.12, 0.08, 0.1), 'leaf', bev=0.02, drop=('ny',))
    for (dx, dz, m) in ((-0.03, 0.02, 'fabric_pink'), (0.035, -0.02, 'duck'), (0.0, 0.035, 'fabric_white')):
        B.box((0.2 + dx, H + 0.205, -0.06 + dz), (0.04, 0.04, 0.04), m, drop=('ny',))
    export(M, 'table', 'tile', [W, H + 0.23, D])


def chair():
    M, B = model('chair', 112)
    W, D, SH = 0.44, 0.42, 0.42
    B.blk((0, SH - 0.03, 0), (W, 0.06, D), 'wood_honey', bev=0.018, tint=(0.95, 0.86, 0.76))
    B.blk((0, SH + 0.02, 0.01), (W - 0.06, 0.05, D - 0.08), 'plaid', bev=0.02, drop=('ny',), tint=(1, 1, 1))
    for sx in (-1, 1):
        for sz in (-1, 1):
            h = SH - 0.06 if sz > 0 else 0.92
            B.box((sx * (W / 2 - 0.04), h / 2, sz * (D / 2 - 0.04)), (0.055, h, 0.055), 'wood', drop=('ny',), tint=(0.88, 0.8, 0.72))
    for y in (0.6, 0.73, 0.86):  # ladder slats
        B.blk((0, y, -(D / 2 - 0.04)), (W - 0.08, 0.07, 0.035), 'wood_honey', bev=0.012, sag=0.008, segs=2, tint=(0.95, 0.86, 0.76))
    B.box((0, 0.14, 0), (W - 0.1, 0.03, 0.03), 'wood', drop=('px', 'nx'), tint=(0.8, 0.72, 0.64))
    export(M, 'chair', 'tile', [W, 0.92, D])


def counter():
    M, B = model('cx_counter', 113)
    W, D, H = 0.94, 0.6, 0.9
    B.box((0, H / 2 - 0.02, -0.01), (W - 0.06, H - 0.08, D - 0.08), 'wood', drop=('ny', 'py'), uv_rot90=True, tint=(0.95, 0.88, 0.8))
    B.blk((0, 0.04, -0.01), (W - 0.02, 0.08, D - 0.04), 'wood_deep', bev=0.02, drop=('ny',))
    for x in (-0.22, 0.22):  # two panel doors, square brass pulls
        B.blk((x, 0.45, D / 2 - 0.035), (0.36, 0.56, 0.04), 'wood_honey', bev=0.02, axis='y', drop=('nz',), tint=B.tint(0.05, (0.95, 0.85, 0.75)))
        B.box((x + (0.12 if x < 0 else -0.12), 0.52, D / 2 - 0.005), (0.035, 0.07, 0.025), 'brass', drop=('nz',))
    B.blk((0, H - 0.03, 0), (W, 0.08, D), 'cedar', bev=0.03, tint=(0.82, 0.62, 0.52))
    # service bell (stepped brass), a chopping board, a square crock of spoons
    B.steps((0.22, H + 0.04, 0.08), (0.12, 0.06, 0.12), 2, 'brass', inset=0.025)
    B.box((0.22, H + 0.085, 0.08), (0.03, 0.03, 0.03), 'brass', drop=('ny',))
    B.blk((-0.18, H + 0.025, 0.02), (0.34, 0.03, 0.22), 'wood_honey', bev=0.01, rot=(0, -8, 0), drop=('ny',), tint=(1.05, 0.98, 0.9))
    B.blk((0.0, H + 0.08, -0.17), (0.1, 0.14, 0.1), 'clay', bev=0.02, axis='y', drop=('ny',))
    for dx in (-0.02, 0.02):
        B.box((dx, H + 0.2, -0.17), (0.02, 0.12, 0.02), 'wood_honey', rot=(0, 0, dx * 300), drop=('ny',))
    export(M, 'cx_counter', 'tile', [W, H + 0.27, D])


def stove():
    M, B = model('cx_stove', 114)
    G = M.obj('glow', cast=False)
    W, D, H = 0.64, 0.52, 0.62
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.box((sx * (W / 2 - 0.06), 0.06, sz * (D / 2 - 0.06)), (0.07, 0.12, 0.07), 'iron', drop=('ny',), tint=(1.3, 1.3, 1.35))
    B.blk((0, 0.12 + (H - 0.12) / 2, 0), (W, H - 0.12, D), 'iron', bev=0.05, axis='y', tint=(1, 1, 1))
    B.blk((0, H + 0.03, 0), (W + 0.06, 0.06, D + 0.06), 'iron', bev=0.02, tint=(1.35, 1.35, 1.4))
    # fire door: a frame, the fire card behind a grate
    G.card((0, 0.36, D / 2 + 0.004), (0.3, 0.2), 'fire', mat='cards_lamp')
    for (cx, cy, w, h) in ((0, 0.47, 0.38, 0.04), (0, 0.25, 0.38, 0.04), (-0.17, 0.36, 0.04, 0.26), (0.17, 0.36, 0.04, 0.26)):
        B.box((cx, cy, D / 2 + 0.015), (w, h, 0.03), 'brass', drop=('nz',), tint=(0.85, 0.8, 0.75))
    for x in (-0.07, 0.0, 0.07):
        B.box((x, 0.36, D / 2 + 0.012), (0.02, 0.18, 0.012), 'iron', drop=('nz',))
    # a square kettle on the hob, the stovepipe up the back
    B.blk((0.14, H + 0.12, 0.06), (0.18, 0.13, 0.16), 'copper', bev=0.035, drop=('ny',))
    B.box((0.14, H + 0.205, 0.06), (0.05, 0.04, 0.05), 'iron', drop=('ny',))
    B.beam((0.24, H + 0.14, 0.06), (0.3, H + 0.18, 0.06), 0.03, 0.03, 'copper', bev=0.0)
    B.box((-0.16, H + 0.45, -0.14), (0.13, 0.84, 0.13), 'iron', drop=('ny',), tint=(1.15, 1.15, 1.2))
    B.blk((-0.16, H + 0.35, -0.14), (0.17, 0.05, 0.17), 'iron', bev=0.012, tint=(1.4, 1.4, 1.45))
    export(M, 'cx_stove', 'tile', [W + 0.06, H + 0.87, D + 0.06])


def bed():
    M, B = model('cx_bed', 115)
    W, L = 0.9, 1.86
    for (x, z) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        B.box((x * (W / 2 - 0.05), 0.08, z * (L / 2 - 0.05)), (0.08, 0.16, 0.08), 'wood_dark', drop=('ny',))
    B.blk((0, 0.24, 0), (W - 0.04, 0.16, L - 0.08), 'wood_honey', bev=0.03, tint=(0.95, 0.86, 0.76))
    # headboard (-z) with a voxel heart, footboard (+z)
    B.blk((0, 0.55, -L / 2 + 0.04), (W + 0.04, 1.1, 0.08), 'wood_honey', bev=0.03, axis='y', drop=('ny',), uv_rot90=True, tint=(0.92, 0.84, 0.74))
    B.blk((0, 1.12, -L / 2 + 0.04), (W + 0.1, 0.06, 0.12), 'wood_dark', bev=0.02)
    for (hx, hy) in ((-0.05, 0.92), (0.05, 0.92), (-0.1, 0.96), (0.1, 0.96), (0.0, 0.86), (-0.05, 0.96), (0.05, 0.96)):
        B.box((hx, hy, -L / 2 + 0.085), (0.05, 0.05, 0.01), 'fabric_red', drop=('nz',))
    B.blk((0, 0.33, L / 2 - 0.04), (W + 0.04, 0.66, 0.08), 'wood_honey', bev=0.03, axis='y', drop=('ny',), uv_rot90=True, tint=(0.92, 0.84, 0.74))
    B.blk((0, 0.67, L / 2 - 0.04), (W + 0.08, 0.05, 0.11), 'wood_dark', bev=0.018)
    # mattress, a fat pillow, the patchwork quilt (painted card on top, plain fabric sides)
    B.blk((0, 0.37, -0.02), (W - 0.1, 0.12, L - 0.2), 'fabric_white', bev=0.03, drop=('ny',), tint=(1, 0.98, 0.94))
    B.blk((0, 0.48, -L / 2 + 0.26), (W - 0.24, 0.12, 0.26), 'fabric_white', bev=0.045, drop=('ny',), tint=(1, 1, 1))
    QL = L - 0.62
    B.blk((0, 0.46, 0.21), (W - 0.04, 0.07, QL), 'fabric_blue', bev=0.025, drop=('ny', 'py'), tint=(1, 1, 1))
    B.card((0, 0.496, 0.21), (W - 0.06, QL - 0.02), 'quilt', normal=(0, 1, 0), up=(0, 0, -1), mat='cards')
    export(M, 'cx_bed', 'tile', [W + 0.1, 1.15, L])


def shelf():
    M, B = model('cx_shelf', 116)
    W, D, H = 0.86, 0.32, 1.36
    z0 = -D / 2
    B.box((0, H / 2, z0 + 0.02), (W - 0.08, H - 0.06, 0.04), 'wood_dark', drop=('ny',), tint=(0.8, 0.74, 0.7))
    for x in (-W / 2 + 0.04, W / 2 - 0.04):
        B.blk((x, H / 2, 0), (0.08, H, D), 'wood_honey', bev=0.02, axis='y', drop=('ny',), tint=(0.92, 0.84, 0.74))
    B.blk((0, H - 0.04, 0.01), (W + 0.06, 0.08, D + 0.06), 'wood_honey', bev=0.025, tint=(0.95, 0.86, 0.76))
    ys = [0.06, 0.46, 0.86]
    for y in ys:
        B.blk((0, y, 0), (W - 0.12, 0.05, D - 0.02), 'wood_honey', bev=0.015, drop=('px', 'nx'), tint=(0.9, 0.82, 0.72))
    for i, y in enumerate(ys):
        card = 'books_a' if i % 2 == 0 else 'books_b'
        w, h = pt.card_size(card, 96)
        span = W - 0.16 if i < 2 else 0.48
        B.card((-(W - 0.16 - span) / 2, y + 0.025 + h * 1.05 / 2, z0 + 0.1), (span, h * 1.05), card, mat='cards')
    # a jar and a tiny blocky Reynard bust on the top shelf
    B.blk((0.27, ys[2] + 0.1, -0.02), (0.1, 0.15, 0.1), 'glassware', bev=0.02, axis='y', drop=('ny',))
    B.box((0.27, ys[2] + 0.19, -0.02), (0.11, 0.03, 0.11), 'clay', drop=('ny',))
    FX, FY = 0.12, H + 0.0
    B.blk((FX, FY + 0.05, 0.0), (0.14, 0.1, 0.12), 'wood_dark', bev=0.02, drop=('ny',))
    B.blk((FX, FY + 0.16, 0.0), (0.12, 0.11, 0.11), 'cat', bev=0.025, drop=('ny',), tint=(1.1, 0.75, 0.55))
    B.box((FX, FY + 0.145, 0.07), (0.05, 0.04, 0.05), 'fabric_white', drop=('nz', 'ny'))
    for dx in (-0.035, 0.035):
        B.box((FX + dx, FY + 0.235, 0.0), (0.035, 0.05, 0.03), 'cat', drop=('ny',), tint=(1.0, 0.7, 0.5))
    export(M, 'cx_shelf', 'tile', [W + 0.06, H + 0.27, D + 0.06])


def lamp():
    M, B = model('cx_lamp', 117)
    G = M.obj('glow', cast=False)
    B.steps((0, 0.05, 0), (0.3, 0.1, 0.3), 2, 'wood_dark', inset=0.05)
    B.blk((0, 0.62, 0), (0.06, 1.04, 0.06), 'brass', bev=0.012, axis='y', drop=('ny',))
    B.blk((0, 0.32, 0), (0.1, 0.06, 0.1), 'brass', bev=0.015)
    # boxy fabric shade, open top and bottom, lit inside; a fringe of little blocks
    G.box((0, 1.2, 0), (0.16, 0.2, 0.16), 'lamp', drop=('py', 'ny'))
    B.box((0, 1.22, 0), (0.36, 0.28, 0.36), 'fabric_red', drop=('py', 'ny'), tint=(1, 0.9, 0.75))
    B.blk((0, 1.37, 0), (0.38, 0.04, 0.38), 'brass', bev=0.012, drop=('ny', 'py'))
    for k in range(-3, 4):
        for (fx, fz) in ((k * 0.05, 0.181), (0.181, k * 0.05), (k * 0.05, -0.181), (-0.181, k * 0.05)):
            B.box((fx, 1.06, fz), (0.025, 0.04, 0.025), 'duck', drop=('py',), tint=(1, 0.85, 0.6))
    export(M, 'cx_lamp', 'tile', [0.38, 1.39, 0.38])


def rug():
    M, B = model('cx_rug', 118)
    B.box((0, 0.006, 0), (1.86, 0.012, 0.9), 'fabric_red', drop=('ny', 'py'), tint=(0.7, 0.45, 0.35))
    B.card((0, 0.0125, 0), (1.88, 0.94), 'rug', normal=(0, 1, 0), up=(0, 0, -1), mat='cards')
    export(M, 'cx_rug', 'tile', [1.88, 0.02, 0.94])


def sofa():
    M, B = model('cx_sofa', 119)
    W, D = 1.84, 0.84
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.box((sx * (W / 2 - 0.1), 0.05, sz * (D / 2 - 0.1)), (0.08, 0.1, 0.08), 'wood_dark', drop=('ny',))
    B.blk((0, 0.24, 0), (W - 0.06, 0.28, D - 0.06), 'plaid', bev=0.04, tint=(0.82, 0.8, 0.8))
    for x in (-0.42, 0.42):  # seat cushions
        B.blk((x, 0.44, 0.06), (0.8, 0.14, D - 0.22), 'plaid', bev=0.045, drop=('ny',), tint=B.tint(0.04))
        B.blk((x, 0.72, -D / 2 + 0.16), (0.8, 0.44, 0.2), 'plaid', bev=0.06, axis='y', drop=('ny',), lean=(0, -0.05), tint=B.tint(0.04))
    B.blk((0, 0.58, -D / 2 + 0.07), (W - 0.06, 0.6, 0.12), 'plaid', bev=0.04, axis='y', drop=('ny',), tint=(0.78, 0.76, 0.76))
    for x in (-W / 2 + 0.1, W / 2 - 0.1):  # fat arms
        B.blk((x, 0.48, 0.0), (0.2, 0.32, D - 0.04), 'plaid', bev=0.06, drop=('ny',), tint=(0.88, 0.86, 0.86))
    B.blk((0.62, 0.6, 0.1), (0.24, 0.22, 0.1), 'fabric_white', bev=0.05, rot=(-12, 18, 8), tint=(1, 0.96, 0.88))  # a throw cushion
    export(M, 'cx_sofa', 'tile', [W, 0.95, D])


def armchair():
    M, B = model('cx_armchair', 120)
    W, D = 0.78, 0.74
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.blk((sx * (W / 2 - 0.08), 0.06, sz * (D / 2 - 0.08)), (0.08, 0.12, 0.08), 'wood_dark', bev=0.015, drop=('ny',), lean=(sx * 0.02, sz * 0.02))
    B.blk((0, 0.24, 0), (W - 0.04, 0.24, D - 0.04), 'velvet', bev=0.04, tint=(0.85, 0.85, 0.85))
    B.blk((0, 0.42, 0.06), (W - 0.26, 0.12, D - 0.2), 'velvet', bev=0.045, drop=('ny',), tint=(1.05, 1.05, 1.05))
    B.blk((0, 0.74, -D / 2 + 0.1), (W - 0.04, 0.84, 0.18), 'velvet', bev=0.06, axis='y', drop=('ny',), tint=(0.95, 0.95, 0.95))
    for sx in (-1, 1):  # wings + arms
        B.blk((sx * (W / 2 - 0.07), 0.9, -D / 2 + 0.2), (0.12, 0.42, 0.26), 'velvet', bev=0.04, axis='y', drop=('ny',), tint=(0.9, 0.9, 0.9))
        B.blk((sx * (W / 2 - 0.07), 0.47, 0.02), (0.14, 0.22, D - 0.08), 'velvet', bev=0.05, drop=('ny',), tint=(0.92, 0.92, 0.92))
        B.box((sx * (W / 2 - 0.07), 0.58, D / 2 - 0.07), (0.1, 0.03, 0.03), 'brass', drop=('ny',))
    export(M, 'cx_armchair', 'tile', [W, 1.16, D])


def plant():
    M, B = model('cx_plant', 121)
    bk.plant_pot(B, 0, 0, y=0.0, s=1.5, turn=0.4)
    B.box((0.0, 0.29, 0.0), (0.2, 0.01, 0.2), 'soil', drop=('ny',))
    export(M, 'cx_plant', 'tile', [0.4, 0.95, 0.4])


def tub():
    """the clawfoot tub, blocky: a big enamel box with fat bevels (an octagonal section), a rolled rim,
    four square brass paws, bubbles, a brass tap"""
    M, B = model('cx_tub', 122)
    W = M.obj('water', cast=False)
    L, D, H = 1.62, 0.74, 0.56
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.steps((sx * (L / 2 - 0.16), 0.05, sz * (D / 2 - 0.12)), (0.12, 0.1, 0.12), 2, 'brass', inset=0.025)
    B.blk((0, 0.1 + H / 2, 0), (L, H, D), 'enamel', bev=0.16, drop=('py',), tint=(1, 1, 1))
    # the rolled rim: four fat blocks round the opening, deep enough to wall the water in
    TOPY, RW = 0.1 + H + 0.02, 0.1
    for z in (D / 2 - RW / 2 + 0.02, -D / 2 + RW / 2 - 0.02):
        B.blk((0, TOPY - 0.07, z), (L + 0.04, 0.14, RW), 'enamel', bev=0.03, drop=('ny',), tint=(0.96, 0.96, 0.96))
    for x in (L / 2 - RW / 2 + 0.02, -L / 2 + RW / 2 - 0.02):
        B.blk((x, TOPY - 0.07, 0), (RW, 0.14, D - 2 * RW + 0.04), 'enamel', bev=0.03, axis='z', drop=('ny', 'pz', 'nz'), tint=(0.94, 0.94, 0.94))
    W.box((0, TOPY - 0.1, 0), (L - 2 * RW + 0.04, 0.01, D - 2 * RW + 0.04), 'water', drop=('ny', 'px', 'nx', 'pz', 'nz'), tint=(1.1, 1.2, 1.2))
    rnd = M.rng
    for k in range(9):
        s = rnd.uniform(0.07, 0.13)
        B.blk((rnd.uniform(-0.5, 0.35), TOPY - 0.1 + s * 0.3, rnd.uniform(-0.16, 0.16)), (s, s * 0.7, s), 'foam', bev=s * 0.25, drop=('ny',))
    # tap + a hanging towel at the foot end
    B.box((L / 2 - 0.06, 0.1 + H + 0.12, 0), (0.05, 0.24, 0.05), 'brass', drop=('ny',))
    B.beam((L / 2 - 0.06, 0.1 + H + 0.22, 0), (L / 2 - 0.2, 0.1 + H + 0.22, 0), 0.04, 0.04, 'brass', bev=0.0)
    B.box((L / 2 - 0.06, 0.1 + H + 0.27, 0), (0.1, 0.03, 0.03), 'brass')
    B.blk((-L / 2 + 0.02, 0.1 + H - 0.12, 0.0), (0.04, 0.3, 0.3), 'fabric_pink', bev=0.012, axis='y', tint=(1, 1, 1))
    export(M, 'cx_tub', 'tile', [L + 0.04, H + 0.4, D + 0.04])


def bench():
    M, B = model('cx_bench', 123)
    L, D, H = 1.8, 0.66, 0.8
    B.blk((0, H - 0.05, 0), (L, 0.1, D), 'wood_honey', bev=0.03, sag=0.01, segs=2, uv_rot90=False, tint=(0.95, 0.86, 0.76))
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.blk((sx * (L / 2 - 0.1), (H - 0.1) / 2, sz * (D / 2 - 0.08)), (0.1, H - 0.1, 0.1), 'wood', bev=0.02, axis='y', drop=('py',), tint=(0.85, 0.76, 0.68))
    B.blk((0, 0.2, 0), (L - 0.2, 0.05, D - 0.08), 'wood', bev=0.015, drop=('px', 'nx'), tint=(0.8, 0.72, 0.64))
    for k in range(3):  # offcuts on the shelf
        B.blk((-0.5 + k * 0.32, 0.26 + 0.035, 0.0), (0.26, 0.07, 0.1 + 0.03 * k), 'wood_honey', bev=0.015, drop=('ny',), rot=(0, 8 * k - 8, 0))
    # back board with the painted tools hanging on it
    B.box((0, H + 0.3, -D / 2 + 0.03), (L - 0.1, 0.5, 0.05), 'wood', drop=('ny',), tint=(0.78, 0.7, 0.62), uv_rot90=True)
    B.card((0, H + 0.3, -D / 2 + 0.06), (1.2, 0.5), 'tools', mat='cards')
    # a vice at the right end
    B.blk((L / 2 - 0.12, H + 0.07, D / 2 - 0.08), (0.16, 0.1, 0.14), 'iron', bev=0.02, drop=('ny',), tint=(1.4, 1.4, 1.45))
    B.box((L / 2 - 0.12, H + 0.07, D / 2 + 0.02), (0.02, 0.02, 0.12), 'iron', tint=(1.2, 1.2, 1.25))
    B.box((L / 2 - 0.12, H + 0.07, D / 2 + 0.08), (0.12, 0.025, 0.025), 'iron', tint=(1.2, 1.2, 1.25))
    # a plank being cut and a heap of sawdust
    B.blk((-0.3, H + 0.03, 0.05), (0.7, 0.05, 0.2), 'wood_honey', bev=0.012, rot=(0, -6, 0), drop=('ny',), tint=(1.08, 1.0, 0.9))
    B.steps((0.2, H + 0.02, 0.12), (0.16, 0.04, 0.14), 2, 'straw', inset=0.03)
    export(M, 'cx_bench', 'tile', [L, H + 0.55, D + 0.1])


def dresser():
    M, B = model('cx_dresser', 124)
    W, D, H = 0.84, 0.46, 0.96
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.blk((sx * (W / 2 - 0.07), 0.05, sz * (D / 2 - 0.07)), (0.08, 0.1, 0.08), 'wood_dark', bev=0.015, drop=('ny',))
    B.blk((0, 0.1 + (H - 0.16) / 2, 0), (W - 0.04, H - 0.16, D - 0.04), 'navy', bev=0.03, axis='y', tint=(0.85, 0.95, 1.0))
    B.blk((0, H - 0.03, 0), (W + 0.04, 0.06, D + 0.02), 'wood_honey', bev=0.02, tint=(0.95, 0.86, 0.76))
    for i in range(3):
        y = 0.24 + i * 0.25
        B.blk((0, y, D / 2 - 0.005), (W - 0.14, 0.21, 0.04), 'navy', bev=0.015, drop=('nz',), tint=(1.05, 1.1, 1.15))
        B.card((0, y, D / 2 + 0.017), (W - 0.24, 0.1), 'rosemal', mat='cards')
        for x in (-0.26, 0.26):
            B.box((x, y, D / 2 + 0.03), (0.06, 0.035, 0.03), 'brass', drop=('nz',))
    # a doily and a square jug on top
    B.box((0, H + 0.002, 0), (0.36, 0.004, 0.26), 'fabric_white', drop=('ny',))
    B.blk((-0.12, H + 0.1, 0.0), (0.12, 0.2, 0.12), 'enamel', bev=0.025, axis='y', drop=('ny',), tint=(0.85, 0.92, 1.0))
    B.blk((-0.12, H + 0.25, 0.0), (0.14, 0.1, 0.1), 'leaf', bev=0.025, drop=('ny',))
    export(M, 'cx_dresser', 'tile', [W + 0.04, H + 0.3, D + 0.04])


def clock():
    """the cuckoo clock stand: a square post on a stepped foot, a little house with a big roof,
    the painted clock face, a bird at its door, a pendulum and two pine-cone weights"""
    M, B = model('cx_clock', 125)
    B.steps((0, 0.07, 0), (0.42, 0.14, 0.42), 2, 'wood_dark', inset=0.06)
    B.blk((0, 0.55, 0), (0.12, 0.84, 0.12), 'wood_dark', bev=0.02, axis='y', drop=('ny',), tint=(0.95, 0.9, 0.85))
    Y = 0.97
    B.blk((0, Y + 0.18, 0), (0.4, 0.36, 0.22), 'wood', bev=0.025, axis='y', tint=(0.9, 0.8, 0.7))
    for side in (1, -1):  # big chunky roof slabs + a ridge
        B.blk((side * 0.13, Y + 0.44, 0.0), (0.32, 0.06, 0.32), 'wood_deep', bev=0.02, rot=(0, 0, -side * 38))
    B.box((0, Y + 0.54, 0), (0.06, 0.06, 0.34), 'wood_honey')
    B.card((0, Y + 0.16, 0.112), (0.24, 0.24), 'clock_face', mat='cards')
    # cuckoo door + the bird popping out
    B.box((0, Y + 0.33, 0.113), (0.08, 0.08, 0.004), 'soot', drop=('nz',))
    B.blk((0, Y + 0.33, 0.15), (0.06, 0.05, 0.07), 'fish', bev=0.012, tint=(0.75, 1.0, 0.75))
    B.box((0, Y + 0.33, 0.195), (0.02, 0.015, 0.025), 'duck')
    # pendulum + weights below the house
    B.box((0, Y - 0.14, 0.09), (0.015, 0.28, 0.015), 'brass', drop=('py',))
    B.blk((0, Y - 0.3, 0.09), (0.07, 0.07, 0.025), 'brass', bev=0.012)
    for x in (-0.1, 0.1):
        B.box((x, Y - 0.1, 0.09), (0.008, 0.2, 0.008), 'iron', drop=('py',))
        B.blk((x, Y - 0.24, 0.09), (0.05, 0.1, 0.05), 'wood_deep', bev=0.012, axis='y')
    export(M, 'cx_clock', 'tile', [0.42, Y + 0.6, 0.42])


FURNITURE = [table, chair, counter, stove, bed, shelf, lamp, rug, sofa, armchair, plant, tub, bench, dresser, clock]


# ====================================================================== manifest
def write_manifest():
    """KIT entries for every GLB in the kit folder (also ones this run did not rebuild) + aliases"""
    have = sorted(f[:-len('.glb.gz')] for f in os.listdir(OUT) if f.endswith('.glb.gz'))
    lines = [
        '// [v34 paint] The painted construction kit (generated by tools/blender/kit.py: do not edit).',
        '// KIT[id] = { url, size: [w, h, d] (world units, 1 tile = 1), snap: edge | corner | tile }',
        "//        | { base: '<id>', retex: { tex: tex2 }, tint: { tex: 0xrrggbb }, size, snap }  (an alias: the base's",
        '//          GLB with its textures swapped / colours multiplied; costs no bytes)',
        '// Load with paintedModel(id) / paintedModelSync(id) from src/world/painted.js. Origins: see tools/blender/kit.py.',
    ]
    for name in have:
        lines.append(f"import {name} from './{name}.glb.gz?url';")
    lines.append('')
    lines.append('export const KIT = {')
    old = load_old_sizes()

    def fmt(v):
        return ', '.join(f'{x:g}' for x in v)
    for name in have:
        e = ENTRIES.get(name) or old.get(name)
        if not e:
            continue
        lines.append(f"  {name}: {{ url: {name}, size: [{fmt(e['size'])}], snap: '{e['snap']}' }},")
    for name, e in ENTRIES.items():
        if 'base' not in e or e['base'] not in have:
            continue
        parts = [f"base: '{e['base']}'"]
        if e['retex']:
            parts.append('retex: { ' + ', '.join(f"{k}: '{v}'" for k, v in e['retex'].items()) + ' }')
        if e['tint']:
            parts.append('tint: { ' + ', '.join(f'{k}: 0x{v:06x}' for k, v in e['tint'].items()) + ' }')
        if e.get('size'):
            parts.append(f"size: [{fmt(e['size'])}]")
        parts.append(f"snap: '{e['snap']}'")
        lines.append(f"  {name}: {{ {', '.join(parts)} }},")
    lines.append('};')
    lines.append('')
    with open(os.path.join(OUT, 'manifest.js'), 'w') as f:
        f.write('\n'.join(lines))
    print(f'[kit] manifest: {len(have)} models, {sum(1 for e in ENTRIES.values() if "base" in e)} aliases')


def load_old_sizes():
    """sizes / snaps of the GLB entries in the current manifest (for pieces not rebuilt this run)"""
    import re
    p = os.path.join(OUT, 'manifest.js')
    out = {}
    if not os.path.exists(p):
        return out
    for m in re.finditer(r"^  (\w+): \{ url: \w+, size: \[([^\]]*)\], snap: '(\w+)' \}", open(p).read(), re.M):
        out[m.group(1)] = dict(size=[float(x) for x in m.group(2).split(',')], snap=m.group(3))
    return out


STEPS = {'walls': walls, 'door_leaf': door_leaf, 'posts': corner_posts, 'floors': floors, 'roof_gable': roof_gable,
         'roof_hip': roof_hip, 'roof_ends': roof_ends, 'roof_flat': roof_flat, 'chimney': chimney}
STEPS.update({f.__name__: f for f in FURNITURE})

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    want = [a for a in sys.argv[1:] if not a.startswith('-')]
    if not want:
        for f in os.listdir(OUT):  # a full run starts clean (old .glb / .glb.gz)
            if f.endswith('.glb') or f.endswith('.glb.gz'):
                os.remove(os.path.join(OUT, f))
    for k, fn in STEPS.items():
        DRY = bool(want) and k not in want
        fn()
    write_manifest()
