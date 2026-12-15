"""Shared local helpers for the world helper's scripts (v34 world): extra colours on the shared
textures, octagon sections, 8-spoke wheels, signs and base tufts. Not a model (the leading '_'
keeps build_all.py from running it); the world scripts import it next to pt / blocky.

Colours only: every entry below is an existing texture + kind with a new multiplier, so it costs
nothing at runtime (materials merge by (texture, kind), the colour rides in the vertex colours).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import pt  # noqa: E402
from mathutils import Vector  # noqa: E402

for _k, _v in {
    # industry steels and paints (the voxel palette of industryModels.js)
    'steel': ('metal', 'lit', 0x9aa0b6), 'steel_dark': ('metal', 'lit', 0x646a80), 'steel_light': ('metal', 'lit', 0xc8cede),
    'iron_light': ('metal', 'lit', 0x6a6a74), 'blue_steel': ('metal', 'lit', 0x3c78c8), 'green_steel': ('metal', 'lit', 0x4aa84a),
    'red_steel': ('metal', 'lit', 0xc8362c), 'yellow_steel': ('metal', 'lit', 0xf2c230), 'white_steel': ('metal', 'lit', 0xf2f0ea),
    'concrete': ('rock', 'lit', 0xd4d0c6), 'concrete_dark': ('rock', 'lit', 0x9e9a92), 'coal': ('rock', 'lit', 0x3c3a44),
    'rubber': ('trim', 'lit', 0x34323a), 'hazard_y': ('trim', 'lit', 0xf2c230), 'paint_red': ('boards', 'lit', 0xc8362c),
    'paint_cream': ('boards', 'lit', 0xf0e2c0), 'paint_blue': ('boards', 'lit', 0x4a78b8), 'paint_grey': ('boards', 'lit', 0x8a9098),
    'insulator': ('trim', 'lit', 0x5ab09a), 'leather': ('trim', 'lit', 0x7a4428), 'ink': ('trim', 'lit', 0x2a2228),
    # the office: grey limestone, slab, dark iron
    'lime': ('plaster_cream', 'lit', 0xd8d2c6), 'lime_dark': ('plaster_cream', 'lit', 0xb4aea0),
    'office_stone': ('rock', 'lit', 0xb8b4ac), 'slab': ('rock', 'lit', 0x86827c),
    # the homes and landmarks
    'grass_top': ('moss', 'lit', 0xa8d070), 'dirt': ('rock', 'lit', 0x9a6a44), 'stick': ('wood', 'lit', 0xb08050),
    'mush_red': ('trim', 'lit', 0xc4261c), 'mush_cap_dot': ('trim', 'lit', 0xfaf2e0), 'mush_stem': ('plaster_cream', 'lit', 0xf4e8d0),
    'grey_wood': ('boards', 'lit', 0xa8a08c), 'swamp_wood': ('wood', 'lit', 0x8a8a70), 'pink_paint': ('boards', 'lit', 0xe87890),
    # glows
    'glow_red': ('trim', 'glow_lamp', 0xff6a4a), 'glow_green': ('trim', 'glow_lamp', 0x7aff8a), 'glow_white': ('trim', 'glow_lamp', 0xfff4d8),
    'fire': ('trim', 'glow_lamp', 0xffa838), 'glow_blue': ('trim', 'glow_lamp', 0x8ad8ff), 'room_glow': ('trim', 'glow_room', 0xffd890),
}.items():
    pt.MATS.setdefault(_k, _v)

# own tiling textures (tex/world_*.png, painted by sheets/world.py)
pt.TEX.setdefault('world_shingles_pink', (128, 128, 80))
pt.MATS.setdefault('shingles_pink', ('world_shingles_pink', 'lit', 0xffffff))
for _k in ('cedar', 'slate', 'green', 'thatch', 'teal'):
    pt.MATS.setdefault('shingles_' + _k, ('shingles_' + _k, 'lit', 0xffffff))
pt.MATS.setdefault('ridge_pink', ('world_shingles_pink', 'lit', 0xa87080))

OCT = dict(sides=8, phase=22.5)


def oct_prof(r, cy=0.0, cz=0.0):
    """an octagon profile (y, z) of corner radius r, flat faces square to the axes"""
    return [(cy + math.sin(math.radians(22.5 + 45 * i)) * r, cz + math.cos(math.radians(22.5 + 45 * i)) * r) for i in range(8)]


def octo(G, p0, p1, r, mat, up=(0, 1, 0), tint=None, caps=(True, True), wonk=0.003, r1=None):
    """an octagonal bar / drum from p0 to p1 (never a cylinder). r1: the far end's radius (a taper)"""
    if r1 is None or abs(r1 - r) < 1e-4:
        return G.prism(p0, p1, oct_prof(r), mat, up=up, tint=tint if tint is not None else G.tint(0.04), caps=caps, wonk=wonk)
    # tapered: a lathe along y only
    a, b = Vector(p0), Vector(p1)
    return G.lathe(tuple(a), [(r, 0.0), (r1, (b - a).y)], mat, tint=tint if tint is not None else G.tint(0.04), wonk=wonk,
                   close_top=caps[1], close_bottom=caps[0], **OCT)


def octy(G, c, r, h, mat, tint=None, top=True, bottom=False, uv='cylY', r_top=None):
    """an octagonal column standing on c = (x, y0, z), height h"""
    rt = r if r_top is None else r_top
    return G.lathe(c, [(r, 0.0), (rt, h)], mat, tint=tint if tint is not None else G.tint(0.04), close_top=top, close_bottom=bottom,
                   uv=uv, wonk=0.003, **OCT)


def wheel8(G, c, r, w, mat, axis='x', spokes=8, rim=0.07, hub=None, hub_mat='iron', spoke_w=None, tint=None):
    """a blocky 8-sided wheel: an octagon rim of 8 beams, `spokes` square spokes, an octagon hub.
    axis: the axle ('x' or 'z')."""
    c = Vector(c)
    ax = Vector((1, 0, 0)) if axis == 'x' else Vector((0, 0, 1))
    u = Vector((0, 1, 0))
    v = ax.cross(u)
    tint = tint if tint is not None else G.tint(0.04)
    corners = []
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        corners.append(c + (u * math.sin(a) + v * math.cos(a)) * r)
    for i in range(8):
        p, q = corners[i], corners[(i + 1) % 8]
        mid = (p + q) / 2
        out = (mid - c).normalized()
        G.beam(p - (q - p).normalized() * rim * 0.4, q + (q - p).normalized() * rim * 0.4, w, rim, mat, up=tuple(out), bev=0.012, tint=tint)
    sw = spoke_w or rim * 0.6
    for i in range(spokes):
        a = math.radians(360.0 * i / spokes)
        d = u * math.sin(a) + v * math.cos(a)
        G.beam(c + d * (hub or r * 0.18) * 0.8, c + d * (r - rim * 0.5), w * 0.55, sw, mat, up=tuple(ax), bev=0.0, tint=tint)
    hr = hub or r * 0.18
    octo(G, tuple(c - ax * w * 0.7), tuple(c + ax * w * 0.7), hr, hub_mat, up=tuple(u))


def sign(G, center, card, normal=(0, 0, 1), height=None, width=None, glow_geo=None, glow_card=None, lean=0.0, tpu=96):
    """a sheet card at its natural size (96 texels / unit) or scaled to `height` / `width`; with glow_geo
    and glow_card, a lit twin just in front on the glow node ('cards_lamp')"""
    w, h = pt.card_size(card, tpu)
    k = 1.0
    if height:
        k = height / h
    elif width:
        k = width / w
    n = Vector(normal).normalized()
    G.card(tuple(Vector(center)), (w * k, h * k), card, normal=tuple(n), lean=lean)
    if glow_geo is not None and glow_card:
        glow_geo.card(tuple(Vector(center) + n * 0.004), (w * k, h * k), glow_card, normal=tuple(n), mat='cards_lamp', lean=lean)
    return w * k, h * k


def tufts(G, pts, cards=('fern_a', 'flowers_a', 'flowers_b'), s=1.0, seed=0):
    """painted tufts at the base: crossed cards of fern / flowers at each (x, z[, y])"""
    rnd = G.rng
    for i, p in enumerate(pts):
        x, z = p[0], p[1]
        y = p[2] if len(p) > 2 else 0.0
        nm = cards[(i + seed) % len(cards)]
        w, h = pt.card_size(nm, 64 if nm.startswith('flowers') else 96)
        w, h = w * s * rnd.uniform(0.75, 1.05), h * s * rnd.uniform(0.75, 1.05)
        a = rnd.uniform(0, math.pi)
        G.card((x, y + h / 2 - 0.01, z), (w, h), nm, normal=(math.cos(a), 0, math.sin(a)), double=True)
        G.card((x, y + h / 2 - 0.01, z), (w * 0.9, h * 0.95), nm, normal=(math.cos(a + 1.6), 0, math.sin(a + 1.6)), double=True)


def slab_base(G, x0, x1, z0, z1, h=0.06, mat='concrete', n=(2, 2), drop=('ny',)):
    """a ground pad split in a few hand-placed slabs (each a hair different)"""
    nx, nz = n
    for i in range(nx):
        for j in range(nz):
            a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            c, d = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
            G.blk(((a + b) / 2, h / 2 + G.rng.uniform(-0.006, 0.006), (c + d) / 2), (b - a - 0.012, h, d - c - 0.012), mat, bev=0.018,
                  drop=drop, tint=G.tint(0.05))


def rivets(G, pts, mat='iron', s=0.03, normal='pz'):
    """small sharp studs (a few corners each)"""
    for p in pts:
        G.box(p, (s, s, s), mat, drop=({'pz': 'nz', 'nz': 'pz', 'px': 'nx', 'nx': 'px', 'py': 'ny'}[normal],))


def tier_mound(G, tiers, cz=0.0, door=None, side_mat='dirt', cap_mat='grass_top', grass_from=2, lip=0.03, bev=0.03):
    """a stepped (voxel-terraced) mound: each tier is a cross of two blocks (x-wide, z-deep), so its
    footprint reads as a blocky octagon. tiers: [(y0, y1, hx_a, hz_a, hx_b, hz_b), ...]. door: (x0, x1, y_top)
    leaves a gap in the z-deep block for a doorway (front side only). Tiers >= grass_from get grass sides."""
    for k, (y0, y1, hxa, hza, hxb, hzb) in enumerate(tiers):
        mat = cap_mat if k >= grass_from else side_mat
        h = y1 - y0
        yc = (y0 + y1) / 2
        G.blk((0, yc, cz), (2 * hxa, h, 2 * hza), mat, bev=bev, drop=('ny',), tint=G.tint(0.05), lean=(G.rng.uniform(-0.01, 0.01), 0))
        if hxb > 0:
            if door and y0 < door[2]:
                for (a, b) in ((-hxb, door[0]), (door[1], hxb)):
                    if b - a > 0.05:
                        G.blk(((a + b) / 2, yc, cz + hzb / 2), (b - a, h, hzb), mat, bev=bev, drop=('ny',), tint=G.tint(0.05))
                G.blk((0, yc, cz - hzb / 2), (2 * hxb, h, hzb), mat, bev=bev, drop=('ny', 'pz'), tint=G.tint(0.05))
            else:
                G.blk((0, yc, cz), (2 * hxb, h, 2 * hzb), mat, bev=bev, drop=('ny',), tint=G.tint(0.05))
        if k < grass_from and cap_mat:
            # a grass lip on the dirt tier's ledge
            G.blk((0, y1 - lip / 2 + 0.004, cz), (2 * hxa + 0.03, lip, 2 * hza + 0.03), cap_mat, bev=0.012, drop=('ny',), tint=G.tint(0.04))


def boulder(G, c, r, mat='stone', h=None, tiers=3, chunks=2, tint=0.07, bev=0.04, drop=('ny',)):
    """a chunky hand-stacked rock: `tiers` blocks shrinking upward, each turned and nudged, plus a
    few side chunks; c = ground centre, r = half-width, h = height (default r * 1.1)"""
    rng = G.rng
    h = h or r * 1.1
    y = c[1]
    for i in range(tiers):
        k = 1.0 - i * 0.24
        th = h / tiers * (1.15 if i == 0 else 0.95)
        G.blk((c[0] + rng.uniform(-0.12, 0.12) * r, y + th / 2, c[2] + rng.uniform(-0.12, 0.12) * r),
              (2 * r * k * rng.uniform(0.9, 1.05), th, 2 * r * k * rng.uniform(0.75, 0.95)), mat, bev=bev,
              rot=(rng.uniform(-4, 4), rng.uniform(-25, 25), rng.uniform(-4, 4)), drop=drop if i == 0 else (),
              tint=G.tint(tint))
        y += th * 0.92
    for j in range(chunks):
        a = rng.uniform(0, math.tau)
        s = r * rng.uniform(0.32, 0.5)
        G.blk((c[0] + math.cos(a) * r * 0.95, c[1] + s * 0.4, c[2] + math.sin(a) * r * 0.8), (s * 1.3, s * 0.8, s * 1.1), mat,
              bev=bev * 0.7, rot=(0, rng.uniform(0, 90), rng.uniform(-8, 8)), drop=drop, tint=G.tint(tint))


def rock_face(G, x0, x1, z, h, hole=None, rows=3, depth=0.7, mat=('stone', 'stone_dark'), moss=0.35, size=(0.32, 0.6), turn=8):
    """a cliff of stacked chunky blocks from x0 to x1 standing at z (its front face), h high, built in
    `rows` courses of irregular blocks that shrink and step back as they rise; hole = (hx0, hx1, top):
    leave that opening (a tunnel mouth) clear in the front course; mossy caps on some tops"""
    rng = G.rng
    y = 0.0
    for r in range(rows):
        th = h / rows * rng.uniform(0.9, 1.1)
        back = r * depth * 0.18
        x = x0 - rng.uniform(0.0, 0.1)
        while x < x1:
            w = rng.uniform(*size) * (1.0 - r * 0.12)
            cx = x + w / 2
            if hole and hole[0] - 0.02 < cx < hole[1] + 0.02 and y < hole[2]:
                x = hole[1] + 0.04 if cx < hole[1] else x + w
                continue
            if hole and y < hole[2] and (cx - w / 2 < hole[1] and cx + w / 2 > hole[0]):
                w2 = (hole[0] - x) if cx < (hole[0] + hole[1]) / 2 else w
                if cx < (hole[0] + hole[1]) / 2:
                    w = max(0.08, w2 - 0.02)
                    cx = x + w / 2
                else:
                    x = hole[1] + 0.04
                    continue
            d = depth * rng.uniform(0.75, 1.0) * (1.0 - r * 0.15)
            tt = th * rng.uniform(0.85, 1.15)
            m = mat[0] if rng.random() < 0.6 else mat[1]
            G.blk((cx, y + tt / 2, z - back - d / 2 + rng.uniform(-0.04, 0.04)), (w, tt, d), m, bev=0.035,
                  rot=(rng.uniform(-3, 3), rng.uniform(-turn, turn), rng.uniform(-turn / 2, turn / 2)), drop=('ny',) if r == 0 else (),
                  tint=G.tint(0.08))
            if rng.random() < moss:
                G.blk((cx + rng.uniform(-0.05, 0.05), y + tt + 0.015, z - back - d / 2), (w * 0.7, 0.035, d * 0.6), 'moss',
                      bev=0.01, tint=G.tint(0.08))
            x += w * rng.uniform(0.85, 0.98)
        y += th * 0.9


# ---------------------------------------------------------------- machines (industry / power / storage)
def status_lamp(M, pos, s=0.1):
    """an open iron cage round the machine's status bulb (node 'statusLamp' rides the voxel bulb, which
    keeps showing its on / idle / warn colour through the bars)"""
    L = M.obj('statusLamp', pivot=pos, cast=False)
    x, y, z = pos
    h = s * 0.62
    for dx in (-h, h):
        for dz in (-h, h):
            L.box((x + dx, y, z + dz), (0.014, s * 1.25, 0.014), 'iron')
    L.box((x, y + s * 0.66, z), (s * 1.35, 0.022, s * 1.35), 'iron')
    L.box((x, y + s * 0.72, z), (0.03, 0.03, 0.03), 'iron')
    L.box((x, y - s * 0.66, z), (s * 1.35, 0.025, s * 1.35), 'iron')
    return L


def conc(G, x0, x1, z0, z1, h=0.05, mat='concrete', tiles=(2, 2), seam='concrete_dark'):
    """the machine's concrete pad: slabs with a dark seam between them and a chamfered edge"""
    nx, nz = tiles
    w, d = (x1 - x0) / nx, (z1 - z0) / nz
    for i in range(nx):
        for j in range(nz):
            G.blk((x0 + (i + 0.5) * w, h / 2, z0 + (j + 0.5) * d), (w - 0.012, h, d - 0.012), mat, bev=0.012, drop=('ny',),
                  tint=G.tint(0.05))
    G.box(((x0 + x1) / 2, 0.004, (z0 + z1) / 2), (x1 - x0 - 0.01, 0.008, z1 - z0 - 0.01), seam)


def hazard(G, c, size, normal='pz', n=6, mat=('hazard_y', 'ink')):
    """a strip of chunky diagonal-ish hazard blocks (alternating yellow / black) along x (normal pz / nz)
    or along z (normal px / nx)"""
    x, y, z = c
    sx, sy = size
    for i in range(n):
        t = (i + 0.5) / n - 0.5
        if normal in ('pz', 'nz'):
            G.box((x + t * sx, y, z), (sx / n + 0.001, sy, 0.012), mat[i % 2])
        else:
            G.box((x, y, z + t * sx), (0.012, sy, sx / n + 0.001), mat[i % 2])


def gear(G, c, r, w, mat='brass', axis='z', teeth=8, hub_mat='iron', tint=None):
    """a blocky gear: an octagon disc with square teeth and a hub, its axle along `axis`"""
    c = Vector(c)
    ax = {'x': Vector((1, 0, 0)), 'y': Vector((0, 1, 0)), 'z': Vector((0, 0, 1))}[axis]
    octo(G, tuple(c - ax * w / 2), tuple(c + ax * w / 2), r * 0.82, mat, tint=tint)
    octo(G, tuple(c - ax * (w / 2 + 0.01)), tuple(c + ax * (w / 2 + 0.01)), r * 0.28, hub_mat)
    u = Vector((0, 1, 0)) if axis != 'y' else Vector((1, 0, 0))
    v = ax.cross(u)
    for k in range(teeth):
        a = math.tau * (k + 0.5) / teeth
        d = u * math.cos(a) + v * math.sin(a)
        p = c + d * r * 0.9
        rot = {'z': (0, 0, math.degrees(a) + 90), 'x': (math.degrees(-a), 0, 0), 'y': (0, math.degrees(-a), 0)}[axis]
        size = {'z': (r * 0.3, r * 0.24, w), 'x': (w, r * 0.3, r * 0.24), 'y': (r * 0.24, w, r * 0.3)}[axis]
        G.box(tuple(p), size, mat, rot=rot, tint=tint)
