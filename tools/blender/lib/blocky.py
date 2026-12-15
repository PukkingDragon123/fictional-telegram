"""Blocky house parts for the painted buildings (v2 style, see tools/blender/STYLE.md).

Cartoony proportions, voxel-flavoured shapes: square-section logs crossing at the corners, chunky
bevelled blocks, slab-shingle roofs with deep overhangs and a sag, stepped gables, fat window and
door frames. Everything is built from pt.Geo primitives (beam, blk, box, prism, card), so a whole
cottage stays inside the size budget.

    import pt, blocky as bk
    M = pt.Model('shop', seed=3)
    B, G, GL = M.obj('body'), M.obj('glow'), M.obj('glass')
    F = bk.Face('front', z=2.1)                          # the outer face of a wall: front | back | east | west
    bk.log_wall(B, 'front', 2.0, -0.14, 3.14, 0.2, 9, opens=[(0.4, 0.9, 0.55, 1.3)])
    bk.window(B, G, GL, F, 0.65, 0.55, 1.3, 0.5, room='room_living', curtain='curtain_red', shutters='green')
    roof = bk.gable_roof(B, -0.3, 3.3, 0.3, 2.1, 1.9, pitch=50, over=0.32)

Faces: a wall face is described by `Face(side, at)`: u is the world coordinate along the wall (x on
front / back faces, z on east / west ones), v is y, w points out of the wall. Every helper that hangs
things on a wall takes one.
"""
import math

from mathutils import Vector

import pt

# ------------------------------------------------------------------ palette + sizes (STYLE.md)
LOG = 0.2  # square log: 0.2 x 0.2 (two voxels)
BEV = 0.035  # bevel on logs and big blocks: about one low-res pixel at the default zoom
TRIM_BEV = 0.02
LOG_ENDS = ('logend_sq_a', 'logend_sq_b')


class Face:
    """an outer wall face. side: 'front' (+z) | 'back' (-z) | 'east' (+x) | 'west' (-x); at: its
    coordinate (z for front / back, x for east / west)"""
    ROT = {'front': 0, 'back': 180, 'east': 90, 'west': -90}

    def __init__(self, side, at):
        self.side, self.at = side, at
        self.ry = self.ROT[side]
        a = math.radians(self.ry)
        self.N = Vector((round(math.sin(a), 6), 0, round(math.cos(a), 6)))  # out of the wall
        self.U = Vector((round(math.cos(a), 6), 0, round(-math.sin(a), 6)))  # along it, left to right from outside

    def p(self, u, v, w=0.0):
        """local (u = world x or z along the wall, v = y, w = out of the wall) -> world"""
        if self.side == 'front':
            return Vector((u, v, self.at + w))
        if self.side == 'back':
            return Vector((u, v, self.at - w))
        if self.side == 'east':
            return Vector((self.at + w, v, u))
        return Vector((self.at - w, v, u))

    def rot(self, extra=(0, 0, 0)):
        return (extra[0], self.ry + extra[1], extra[2])

    def size(self, su, sv, sw):
        """a local (along, up, out) size as the world size blk / box want (before their rot)"""
        return (su, sv, sw)


def _blk(G, F, u, v, w, su, sv, sw, mat, **kw):
    """a block on a face: centre (u, v, w) local, size along / up / out"""
    rot = kw.pop('rot', (0, 0, 0))
    return G.blk(tuple(F.p(u, v, w)), (su, sv, sw), mat, rot=F.rot(rot), **kw)


def _box(G, F, u, v, w, su, sv, sw, mat, **kw):
    rot = kw.pop('rot', (0, 0, 0))
    return G.box(tuple(F.p(u, v, w)), (su, sv, sw), mat, rot=F.rot(rot), **kw)


# ------------------------------------------------------------------ log walls
def log_wall(G, side, fixed, a0, a1, y0, n, h=LOG, w=LOG, opens=(), phase=0.0, mat='logs', ends=LOG_ENDS,
             top=True, tint=None, wonk=0.004, end_jitter=0.03):
    """courses of square logs along a wall. side: 'front' | 'back' (logs along x at z = fixed) or
    'east' | 'west' (along z at x = fixed). a0..a1: the run (past the corners for the crossing ends);
    courses from y0 up, n of them, offset by `phase` log heights (side walls 0.5: the corners interleave).
    opens: [(a, b, y_bottom, y_top)] openings the logs stop at (frames cover the cut ends)."""
    rng = G.rng
    for k in range(n):
        yc = y0 + h * (k + 0.5 + phase)
        cuts = sorted((a, b) for (a, b, yb, yt) in opens if yc + h * 0.4 > yb and yc - h * 0.4 < yt)
        segs, cur = [], a0
        for (a, b) in cuts:
            segs.append((cur, a))
            cur = b
        segs.append((cur, a1))
        last = k == n - 1
        for (s0, s1) in segs:
            if s1 - s0 < 0.06:
                continue
            e0 = s0 - (rng.uniform(0, end_jitter) if s0 == a0 else 0)
            e1 = s1 + (rng.uniform(0, end_jitter) if s1 == a1 else 0)
            caps = (s0 == a0, s1 == a1)
            drop = ['back', 'bbev_hi', 'bbev_lo', 'bottom'] + ([] if last and top else ['top'])
            tn = tint if tint is not None else G.tint(0.07)
            card = ends[rng.randrange(len(ends))] if ends else None
            if side in ('front', 'back'):
                p0, p1 = Vector((e0, yc, fixed)), Vector((e1, yc, fixed))
                if side == 'back':
                    p0, p1, caps = p1, p0, caps[::-1]
            else:
                p0, p1 = Vector((fixed, yc, e1)), Vector((fixed, yc, e0))
                caps = caps[::-1]
                if side == 'west':
                    p0, p1, caps = p1, p0, caps[::-1]
            G.beam(p0, p1, w, h, mat, bev=BEV, ends=card, caps=caps, drop=drop, tint=tn, wonk=wonk, keep_bev=('fbev_lo', 'fbev_hi'))


# ------------------------------------------------------------------ stone plinth
def stone_plinth(G, x0, x1, z0, z1, h=0.2, out=0.05, mat='stone', min_len=0.34, max_len=0.75):
    """a foundation of chunky cut stones round a rectangle (x0..x1, z0..z1 = the walls' outer faces):
    hand-placed lengths, a little proud of the walls, each stone its own height and tilt (the blocks
    are the look, the rock texture is quiet)"""
    rng = G.rng
    runs = [('front', z1, x0 - out, x1 + out), ('back', z0, x0 - out, x1 + out),
            ('east', x1, z0 + out + 0.08, z1 - out - 0.08), ('west', x0, z0 + out + 0.08, z1 - out - 0.08)]
    for (side, at, a, b) in runs:
        sgn = 1 if side in ('front', 'east') else -1
        inward = {'front': 'nz', 'back': 'pz', 'east': 'nx', 'west': 'px'}[side]
        ax_lo, ax_hi = ('nx', 'px') if side in ('front', 'back') else ('nz', 'pz')
        u = a
        while u < b - 0.02:
            L = min(rng.uniform(min_len, max_len), b - u)
            if b - (u + L) < min_len * 0.6:
                L = b - u
            hh = h * rng.uniform(0.85, 1.12)
            dpt = 0.17 + rng.uniform(-0.02, 0.03)
            tn = G.tint(0.08, (1, 0.99, 0.97))
            rot = (rng.uniform(-1.2, 1.2), 0, rng.uniform(-1.2, 1.2))
            drop = ['ny', inward] + ([] if u == a else [ax_lo]) + ([] if u + L >= b - 1e-6 else [ax_hi])
            if side in ('front', 'back'):
                G.blk((u + L / 2, hh / 2 - 0.01, at + sgn * (out - dpt / 2)), (L - 0.014, hh, dpt), mat, bev=BEV,
                      drop=drop, tint=tn, wonk=0.008, rot=rot, axis='x')
            else:
                G.blk((at + sgn * (out - dpt / 2), hh / 2 - 0.01, u + L / 2), (dpt, hh, L - 0.014), mat, bev=BEV,
                      drop=drop, tint=tn, wonk=0.008, rot=rot, axis='z')
            u += L


# ------------------------------------------------------------------ slab-shingle gable roof
class Roof:
    """what gable_roof built: the slope as functions, for things that sit on it"""

    def __init__(self, **kw):
        self.__dict__.update(kw)

    def y_at(self, z):
        """height of the shingle surface over z (front or back slope, no sag)"""
        if z >= self.zr:
            d = z - self.zr
            if d <= self.zf - self.zr:
                return self.yr - d * self.t
            return self.yw - (d - (self.zf - self.zr)) * self.tf
        d = self.zr - z
        if d <= self.zr - self.zb:
            return self.yr - d * self.t
        return self.yw - (d - (self.zr - self.zb)) * self.tf


def gable_roof(G, x0, x1, z_back, z_front, y_wall, pitch=50.0, over=0.32, over_back=None, flare=16.0, rows=6,
               thick=0.09, mat='shingles', ridge_mat='ridge', sag=0.06, barge='trim', pieces=(2, 3), ridge=True,
               bargeboards=True, under='wood_dark', kick_blocks=False, style='terrace', tread=36.0):
    """a chunky gable roof, ridge along x: courses of thick slab shingles, each split in a few hand-placed
    pieces. style 'terrace': each course a step (a riser facing out, a tread tilted `tread` degrees:
    voxel stairs the camera reads at any pitch); 'kick': courses lie on the slope, butts kicked up.
    A bellcast flare over the eaves, a square ridge beam laid diagonal, fat bargeboards; the whole lot
    sags in the middle. The walls stand at z_back and z_front (outer faces), y_wall is their top; the
    ridge sits halfway."""
    rng = G.rng
    over_back = over if over_back is None else over_back
    zr = (z_back + z_front) / 2
    run = z_front - zr
    t = math.tan(math.radians(pitch))
    tf = math.tan(math.radians(flare))
    yr = y_wall + run * t
    mk = G.mark()
    for sgn, ov in ((1, over), (-1, over_back)):
        # the slope as a polyline in (z, y): eave lip -> wall line -> ridge
        zl = zr + sgn * (run + ov)
        pts = [(zl, y_wall - ov * tf), (zr + sgn * run, y_wall), (zr, yr)]
        L1 = math.hypot(ov, ov * tf)
        L2 = math.hypot(run, run * t)
        S = L1 + L2

        def P(s):
            if s <= L1:
                k = s / L1
                return Vector((0, pts[0][1] + (pts[1][1] - pts[0][1]) * k, pts[0][0] + (pts[1][0] - pts[0][0]) * k))
            k = (s - L1) / L2
            return Vector((0, pts[1][1] + (pts[2][1] - pts[1][1]) * k, pts[1][0] + (pts[2][0] - pts[1][0]) * k))

        def Nrm(s):
            a = P(min(S, s + 0.01)) - P(max(0, s - 0.01))
            nn = Vector((0, a.z, -a.y)) * sgn  # perpendicular, pointing up / out
            if nn.y < 0:
                nn = -nn
            return nn.normalized()

        edges = [S * (i / rows) ** 0.92 for i in range(rows + 1)]
        tt = math.tan(math.radians(tread))
        for i in range(rows):
            s_lo, s_up = edges[i] - (0.0 if i == 0 else 0.03), edges[i + 1] + 0.02
            npc = rng.randint(*pieces)
            cuts = sorted(rng.uniform(0.18, 0.82) for _ in range(npc - 1))
            xs = [x0] + [x0 + (x1 - x0) * c for c in cuts] + [x1]
            for j in range(npc):
                jit = rng.uniform(-0.012, 0.012)
                if style == 'terrace':
                    # a stepped course: a riser facing out of the slope, a tread tilted `tread` degrees,
                    # its back tucked under the next course (voxel stairs, painted)
                    A, Bq = P(s_lo), P(s_up)
                    za, zb = A.z, Bq.z
                    ytb = Bq.y + thick + jit * 0.5
                    yta = ytb - abs(za - zb) * tt * rng.uniform(0.92, 1.08)
                    ya = A.y - 0.03
                    if yta < ya + thick * 0.8:
                        yta = ya + thick * 0.8
                    zf = za + sgn * (0.012 + jit)
                    bev = 0.025
                    prof = [(ya, zf), (yta - bev, zf), (yta, zf - sgn * bev), (ytb, zb), (Bq.y - 0.02, zb)]
                    names = ['butt', 'bev', 'top', 'back', 'bottom']
                else:
                    lift = rng.uniform(-0.006, 0.012)
                    kick = thick * rng.uniform(0.75, 1.05) if i else 0.012
                    n_lo, n_up = Nrm(s_lo + 0.02), Nrm(s_up - 0.02)
                    B0 = P(s_lo) + n_lo * (kick + lift)
                    B1 = P(s_up) + n_up * lift
                    d = (B1 - B0)
                    nn = Vector((0, d.z, -d.y)) * sgn
                    if nn.y < 0:
                        nn = -nn
                    nn.normalize()
                    T0, T1 = B0 + nn * thick, B1 + nn * thick
                    bev = 0.022
                    Tb = T0 + (B1 - B0).normalized() * bev
                    Bb = T0 - nn * bev
                    prof = [(B0.y, B0.z), (Bb.y, Bb.z), (Tb.y, Tb.z), (T1.y, T1.z), (B1.y, B1.z)]
                    names = ['butt', 'bev', 'top', 'back', 'bottom']
                xa, xb = xs[j] + (0.004 if j else -0.0), xs[j + 1] - (0.004 if j < npc - 1 else 0)
                G.prism((xa, 0, 0), (xb, 0, 0), prof, mat, up=(0, 1, 0), names=names, drop=('back', 'bottom'),
                        tint=G.tint(0.05, (1, 1, 1)), wonk=0.003, caps=(j == 0, j == npc - 1))
        if bargeboards:
            for xe, ox in ((x0 - 0.035, -1), (x1 + 0.035, 1)):
                for (sa, sb) in ((0.0, L1), (L1, S + 0.05)):
                    A = P(sa) + Nrm(sa + 0.02) * (thick * 0.5)
                    Bp = P(min(S, sb)) + Nrm(min(S, sb) - 0.02) * (thick * 0.5)
                    if sb > S:
                        Bp = Bp + (Bp - A).normalized() * 0.05
                    up = Nrm((sa + sb) / 2)
                    G.beam((xe, A.y, A.z), (xe, Bp.y, Bp.z), 0.07, 0.2, barge, bev=TRIM_BEV, up=tuple(up),
                           tint=G.tint(0.03), wonk=0.002, drop=('bottom',))
                if kick_blocks:  # a stepped kick block at the eave lip
                    A = P(0.0)
                    G.blk((xe, A.y - 0.05, A.z + sgn * 0.02), (0.08, 0.16, 0.14), barge, bev=TRIM_BEV, tint=G.tint(0.03))
        # the soffit under the overhang (dark boards, rarely seen: one flat slab)
        if under:
            zw = zr + sgn * run
            A, Bq = P(0.0), P(L1)
            G.prism((x0 + 0.02, 0, 0), (x1 - 0.02, 0, 0),
                    [(A.y - 0.01, A.z), (Bq.y - 0.01, Bq.z), (Bq.y + 0.04, Bq.z), (A.y + 0.04, A.z)], under, up=(0, 1, 0),
                    caps=(False, False), tint=(0.8, 0.78, 0.76))
    if ridge:
        G.beam((x0 - 0.06, yr + thick * 0.75, zr), (x1 + 0.06, yr + thick * 0.75, zr), 0.17, 0.17, ridge_mat,
               bev=0.03, up=(0, 1, 1), tint=(1, 1, 1), segs=3, wonk=0.003, drop=('bottom', 'bbev_lo', 'fbev_lo'))
    if sag:
        xc, hw = (x0 + x1) / 2, (x1 - x0) / 2

        def f(p):
            u = (p.x - xc) / hw
            k = max(0.0, min(1.0, (p.y - (y_wall - 0.3)) / (yr - y_wall + 0.3)))
            p.y -= sag * max(0.0, 1 - u * u) * (0.35 + 0.65 * k)
            return p
        G.warp(mk, f)
    return Roof(x0=x0, x1=x1, zr=zr, yr=yr, zf=z_front, zb=z_back, yw=y_wall, t=t, tf=tf, thick=thick, over=over, pitch=pitch)


def gable_infill(G, x, z_back, z_front, y_wall, roof, out=1, mat='wood', step=0.24, depth=0.12):
    """the triangle under a gable end as stepped horizontal planks (voxel stairs), ends tucked under
    the roof. x: the wall plane, out: +1 east / -1 west"""
    zr = (z_back + z_front) / 2
    run = z_front - zr
    y = y_wall
    k = 0
    while y < roof.yr - 0.08:
        top = min(y + step, roof.yr)
        yh = (y + top) / 2
        half = max(0.06, run - (yh - y_wall) / roof.t + 0.05)
        G.box((x, yh, zr), (depth, top - y - 0.012, 2 * half), mat, tint=G.tint(0.06), drop=('ny', 'px' if out < 0 else 'nx'))
        y = top
        k += 1


# ------------------------------------------------------------------ windows, doors, boxes on a face
def room_box(Gg, F, u0, u1, v0, v1, depth, card, w=-0.02):
    """a little room behind a window (unlit glow node: dim by day, lit at night): back wall, floor,
    ceiling and sides painted from one room card"""
    uq0, vq0, uq1, vq1 = pt.card_rect(card)
    du, dv = uq1 - uq0, vq1 - vq0

    def sub(a, b, c, d):
        return [(uq0 + du * a, vq0 + dv * b), (uq0 + du * c, vq0 + dv * b), (uq0 + du * c, vq0 + dv * d), (uq0 + du * a, vq0 + dv * d)]

    wb = w - depth
    P = lambda u, v, ww: tuple(F.p(u, v, ww))
    q = Gg.quad
    rm = pt.sheet_mat('cards_room', card)  # the room card may live on a helper's sheet
    q([P(u0, v0, wb), P(u1, v0, wb), P(u1, v1, wb), P(u0, v1, wb)], rm, uv=sub(0, 0, 1, 1))
    q([P(u0, v0, w), P(u1, v0, w), P(u1, v0, wb), P(u0, v0, wb)], rm, uv=sub(0.1, 0.02, 0.9, 0.12))
    q([P(u0, v1, wb), P(u1, v1, wb), P(u1, v1, w), P(u0, v1, w)], rm, uv=sub(0.1, 0.92, 0.9, 0.98))
    q([P(u0, v0, w), P(u0, v0, wb), P(u0, v1, wb), P(u0, v1, w)], rm, uv=sub(0.02, 0.15, 0.12, 0.85))
    q([P(u1, v0, wb), P(u1, v0, w), P(u1, v1, w), P(u1, v1, wb)], rm, uv=sub(0.88, 0.15, 0.98, 0.85))


def window(G, Gg, Gl, F, uc, v0, v1, width, room=None, curtain=None, shutters=None, frame='trim', sill='trim',
           head='trim_shade', box=None, flowers=None, panes=(2, 2), recess=0.06, depth=0.4, shutter_w=0.2):
    """a chunky window on face F centred at u = uc: fat frame, a cross of muntins, a deep sill, a
    lintel with a drip cap, glass panes, a lit room behind (room card) with curtains, optional board
    shutters (a material, e.g. 'green'), optional flower box (box material + flowers card)"""
    a, b = uc - width / 2, uc + width / 2
    vm = (v0 + v1) / 2
    if room:
        room_box(Gg, F, a - 0.08, b + 0.08, v0 - 0.08, v1 + 0.12, depth, room, w=-recess - 0.005)
    if curtain:
        Gg.card(tuple(F.p(uc, vm, -recess - 0.012)), (width + 0.02, v1 - v0 + 0.02), curtain, normal=tuple(F.N), mat='cards_room')
    nu, nv = panes
    for i in range(nu):
        for j in range(nv):
            ua, ub = a + width * i / nu, a + width * (i + 1) / nu
            va, vb = v0 + (v1 - v0) * j / nv, v0 + (v1 - v0) * (j + 1) / nv
            Gl.quad([tuple(F.p(ua, va, -recess)), tuple(F.p(ub, va, -recess)), tuple(F.p(ub, vb, -recess)), tuple(F.p(ua, vb, -recess))],
                    'glass', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    fw, fd = 0.09, 0.1
    for u in (a - fw / 2, b + fw / 2):  # jambs
        _blk(G, F, u, vm, 0.0, fw, v1 - v0 + 0.02, fd + recess, frame, bev=TRIM_BEV, tint=G.tint(0.03), drop=('nz', 'ny'), axis='y')
    for i in range(1, nu):  # muntins
        _box(G, F, a + width * i / nu, vm, -recess + 0.015, 0.04, v1 - v0, 0.03, frame, drop=('nz', 'py', 'ny'))
    for j in range(1, nv):
        _box(G, F, uc, v0 + (v1 - v0) * j / nv, -recess + 0.017, width, 0.04, 0.03, frame, drop=('nz', 'px', 'nx'))
    _blk(G, F, uc, v0 - 0.045, 0.04, width + 0.26, 0.09, 0.2 + recess, sill, bev=TRIM_BEV, tint=G.tint(0.03), drop=('nz', 'ny'),
         rot=(-4, 0, 0))
    _blk(G, F, uc, v1 + 0.08, 0.02, width + 0.28, 0.16, 0.14 + recess, head, bev=TRIM_BEV, tint=G.tint(0.03), drop=('nz',))
    if shutters:
        for (sa, sb, side) in ((a - fw - shutter_w, a - fw - 0.01, -1), (b + fw + 0.01, b + fw + shutter_w, 1)):
            su = (sa + sb) / 2
            _blk(G, F, su, vm, 0.03, sb - sa, v1 - v0 + 0.06, 0.045, shutters, bev=0.014, tint=G.tint(0.04), drop=('nz',),
                 rot=(0, 0, G.rng.uniform(-1.5, 1.5)), axis='y')
            _box(G, F, su, vm, 0.06, sb - sa - 0.03, 0.06, 0.025, shutters, tint=(0.74, 0.76, 0.74), drop=('nz', 'ny'))
    if box:
        bw = width + 0.22
        _blk(G, F, uc, v0 - 0.2, 0.13, bw, 0.2, 0.2, box, bev=0.02, tint=G.tint(0.04), drop=('nz', 'ny'))
        _box(G, F, uc, v0 - 0.105, 0.13, bw - 0.06, 0.02, 0.14, 'soil', drop=('ny', 'nz', 'pz', 'px', 'nx'))
        if flowers:
            fwid, fh = pt.card_size(flowers, 64)
            G.card(tuple(F.p(uc + 0.02, v0 - 0.1 + fh / 2 - 0.03, 0.1)), (bw - 0.02, fh * 0.95),
                   'flowers_b' if flowers == 'flowers_a' else 'flowers_a', normal=tuple(F.N * 1 + Vector((0, 0.5, 0))), double=True)
            G.card(tuple(F.p(uc, v0 - 0.09 + fh / 2 - 0.04, 0.17)), (bw + 0.04, fh), flowers,
                   normal=tuple(F.N * 1 + Vector((0, 0.45, 0))), double=True)


def door(G, Gg, Gl, F, uc, v0, v1, width, leaf='red', frame='trim', head='trim_shade', recess=0.07, window=None,
         hinges='iron', knob='brass', boards=3, leaf_node=None):
    """a big cartoony plank door: fat frame and lintel, thick boards with battens and a Z brace,
    strap hinges, a square knob; window: a room card for a little lit window in it.
    leaf_node: build the leaf (boards, battens, hinges, knob) into this Geo instead (a swinging
    door: give that node its pivot on the hinge side)"""
    L = leaf_node or G
    a, b = uc - width / 2, uc + width / 2
    vm = (v0 + v1) / 2
    bw = width / boards
    for i in range(boards):  # the boards, each a hair different
        u = a + bw * (i + 0.5)
        _blk(L, F, u, vm, -recess + 0.025, bw - 0.008, v1 - v0 - 0.01, 0.05, leaf, bev=0.012, axis='y',
             tint=L.tint(0.05), drop=('nz', 'ny'), wonk=0.002)
    for vv in (v0 + 0.2, v1 - 0.22):
        _box(L, F, uc, vv, -recess + 0.062, width - 0.06, 0.08, 0.024, leaf, tint=(0.82, 0.8, 0.8), drop=('nz',))
    ang = math.degrees(math.atan2((v1 - 0.22) - (v0 + 0.2), width - 0.1))
    _box(L, F, uc, vm - 0.01, -recess + 0.06, math.hypot(width - 0.12, v1 - v0 - 0.48), 0.07, 0.022, leaf, tint=(0.84, 0.82, 0.82),
         drop=('nz', 'px', 'nx'), rot=(0, 0, ang))
    for vv in (v0 + 0.2, v1 - 0.22):  # strap hinges (on the left)
        _box(L, F, a + 0.13, vv, -recess + 0.08, 0.24, 0.045, 0.015, hinges, drop=('nz',))
    _blk(L, F, b - 0.08, vm - 0.05, -recess + 0.075, 0.06, 0.06, 0.035, knob, bev=0.012, drop=('nz',))
    if window:
        wa, wb, wv0, wv1 = uc - 0.09, uc + 0.09, v1 - 0.4, v1 - 0.26
        Gg.quad([tuple(F.p(wa, wv0, -recess + 0.052)), tuple(F.p(wb, wv0, -recess + 0.052)), tuple(F.p(wb, wv1, -recess + 0.052)),
                 tuple(F.p(wa, wv1, -recess + 0.052))], pt.sheet_mat('cards_room', window), uv=pt.card_sub(window, 0.15, 0.45, 0.85, 0.9))
    fw = 0.12
    for u in (a - fw / 2, b + fw / 2):
        _blk(G, F, u, (v0 + v1 + 0.02) / 2, 0.0, fw, v1 - v0 + 0.02, 0.1 + recess, frame, bev=TRIM_BEV, tint=G.tint(0.03),
             drop=('nz', 'ny'), axis='y')
    _blk(G, F, uc, v1 + 0.09, 0.02, width + 0.4, 0.18, 0.14 + recess, head, bev=TRIM_BEV, tint=G.tint(0.03), drop=('nz',))


def flower_box(G, F, uc, v, width, flowers='flowers_a', box='wood_dark'):
    bw = width
    _blk(G, F, uc, v, 0.1, bw, 0.2, 0.2, box, bev=0.02, tint=G.tint(0.04))
    fwid, fh = pt.card_size(flowers, 64)
    G.card(tuple(F.p(uc + 0.02, v + 0.1 + fh / 2 - 0.05, 0.07)), (bw - 0.02, fh * 0.95),
           'flowers_b' if flowers == 'flowers_a' else 'flowers_a', normal=tuple(F.N + Vector((0, 0.5, 0))), double=True)
    G.card(tuple(F.p(uc, v + 0.11 + fh / 2 - 0.06, 0.14)), (bw + 0.04, fh), flowers, normal=tuple(F.N + Vector((0, 0.45, 0))), double=True)


def chimney(G, x, z, y_base, y_top, w=0.46, mat='stone', cap='stone_dark', pots=2, lean=0.03):
    """a stack of chunky stone blocks, each course nudged, leaning a touch; a cap slab and square pots.
    Returns the smoke point (top centre)."""
    rng = G.rng
    y = y_base
    k = 0
    while y < y_top - 0.05:
        hh = min(rng.uniform(0.2, 0.28), y_top - y)
        t = (y - y_base) / max(0.01, y_top - y_base)
        dx = lean * t + rng.uniform(-0.012, 0.012)
        dz = rng.uniform(-0.012, 0.012)
        G.blk((x + dx + (0.02 if k % 2 else -0.02), y + hh / 2, z + dz), (w + rng.uniform(-0.03, 0.02), hh - 0.012, w + rng.uniform(-0.03, 0.02)),
              mat, bev=BEV, tint=G.tint(0.08), wonk=0.006, axis='x' if k % 2 else 'z', drop=('ny',))
        y += hh
        k += 1
    dx = lean
    G.blk((x + dx, y + 0.04, z), (w + 0.12, 0.08, w + 0.12), cap, bev=0.025, tint=(1, 1, 1))
    tops = []
    for i in range(pots):
        px = x + dx + (i - (pots - 1) / 2) * w * 0.42
        ph = 0.14 + 0.04 * (i % 2)
        G.blk((px, y + 0.08 + ph / 2, z), (0.14, ph, 0.14), 'clay', bev=0.025, tint=G.tint(0.05), drop=('ny',))
        tops.append((px, y + 0.12 + ph, z))
    return tops[0] if tops else (x + dx, y + 0.1, z)


def plant_pot(G, x, z, y=0.0, s=1.0, pot='clay', fern='fern_a', turn=0.0):
    """a square clay pot with a painted fern standing in it (two crossed cards)"""
    G.blk((x, y + 0.08 * s, z), (0.2 * s, 0.16 * s, 0.2 * s), pot, bev=0.02, tint=G.tint(0.05), drop=('ny',))
    G.blk((x, y + 0.17 * s, z), (0.24 * s, 0.04 * s, 0.24 * s), pot, bev=0.012, tint=(0.9, 0.88, 0.86), drop=('ny',))
    G.box((x, y + 0.185 * s, z), (0.18 * s, 0.01, 0.18 * s), 'soil', drop=('ny',))
    w, h = pt.card_size(fern, 96)
    for a in (turn + 0.6, turn - 0.6 + math.pi / 2):
        G.card((x, y + 0.19 * s + h * s * 0.9 / 2, z), (w * s * 1.15, h * s * 0.9), fern, normal=(math.sin(a), 0, math.cos(a)), double=True)
