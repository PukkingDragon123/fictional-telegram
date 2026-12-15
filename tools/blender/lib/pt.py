"""Painted-building toolkit for Blender (bpy as a Python module, Blender 5.0).

Model in GAME coordinates (x right, y up, z towards the default camera, 1 tile = 1 unit); the
exporter turns them into Blender's Z-up and back to glTF Y-up, so the GLB lands in the game
exactly as written here.

    M = Model('hut', seed=7)
    g = M.obj('body')                                   # one node (mesh) of the GLB
    g.rbox((1.5, 0.1, 1.2), (3.2, 0.2, 2.0), 'stone', r=0.04, wonk=0.015)
    g.log((0, 0.3, 2.1), (3, 0.3, 2.1), 0.105, ends='logend_a')
    M.anchor('chimney', (0.8, 3.3, 0.8))
    M.export('src/assets/models/hut.glb')

Every primitive is hand-shaped on purpose: rounded (bevelled) edges, tapers, sags and a little
per-vertex wobble so nothing reads as a perfect box. UVs come from the shared painted texture set
(textures.py) at a fixed texel density per texture, so all buildings share one look. Vertex colours
carry the painted light: baked ambient occlusion (ray cast against the model and the ground), a
soft top-light, darker bases and per-part tint jitter. The game lights everything on top
(MeshLambert: sun, shadows, day / night); no directional light is baked in.

Materials (MATS) are exported by name with extras {tex, kind, color}; src/world/painted.js builds
the three.js materials from those (the GLB carries no images: the texture set is shared).
"""
import os
import json
import math
import random

import bpy
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
TEXDIR = os.path.join(ROOT, 'src', 'assets', 'models', 'tex')
CARDS = json.load(open(os.path.join(TEXDIR, 'cards.json')))

# texture: (width px, height px, texels per world unit)
TEX = {
    'logs': (256, 32, 64), 'shingles': (128, 128, 80), 'stone': (128, 128, 72), 'wood': (128, 128, 72),
    'boards': (128, 128, 72), 'trim': (64, 64, 64), 'metal': (32, 32, 64), 'water': (128, 128, 56),
    'cards': (CARDS['size'][0], CARDS['size'][1], 96),
}

# material name -> texture, kind, colour (sRGB multiplier on the texture)
#   kind: lit | cutout (lit, alpha-tested cards) | glow_room | glow_lamp (unlit, day dim / night bright) | glass | water
MATS = {
    'logs': ('logs', 'lit', 0xffffff),
    'logend': ('cards', 'lit', 0xffffff),
    'shingles': ('shingles', 'lit', 0xffffff),
    'ridge': ('shingles', 'lit', 0x9c7e78),
    'stone': ('stone', 'lit', 0xffffff),
    'stone_dark': ('stone', 'lit', 0xb0aaa4),
    'wood': ('wood', 'lit', 0xffffff),
    'wood_dark': ('wood', 'lit', 0x9a7458),
    'wood_deep': ('wood', 'lit', 0x6e5240),
    'wood_honey': ('wood', 'lit', 0xffe2b8),
    'cedar': ('wood', 'lit', 0xf4b088),
    'gable': ('wood', 'lit', 0xb88a6a),
    'red': ('boards', 'lit', 0xd44c3c),
    'green': ('boards', 'lit', 0x58a26c),
    'cream': ('boards', 'lit', 0xfaf0d8),
    'navy': ('boards', 'lit', 0x3a5a9a),
    'chalk': ('boards', 'lit', 0x3a4440),
    'trim': ('trim', 'lit', 0xffffff),
    'trim_shade': ('trim', 'lit', 0xe2d4b4),
    'iron': ('metal', 'lit', 0x4a4a52),
    'brass': ('metal', 'lit', 0xf0c050),
    'copper': ('metal', 'lit', 0xd8844a),
    'chrome': ('metal', 'lit', 0xf0f4f8),
    'clay': ('trim', 'lit', 0xc8703e),
    'soil': ('stone', 'lit', 0x6a4a34),
    'leaf': ('trim', 'lit', 0x5c9a44),
    'leaf_dark': ('trim', 'lit', 0x3f7a31),
    'mailbox': ('boards', 'lit', 0xc8463a),
    'fabric_red': ('trim', 'lit', 0xd23a2e),
    'fabric_white': ('trim', 'lit', 0xffffff),
    'fabric_pink': ('trim', 'lit', 0xf06a8a),
    'fabric_blue': ('trim', 'lit', 0x5ab0e8),
    'cat': ('trim', 'lit', 0xf0a050),
    'duck': ('trim', 'lit', 0xffd838),
    'fish': ('trim', 'lit', 0x6aa8b0),
    'beer': ('trim', 'lit', 0xf0a838),
    'foam': ('trim', 'lit', 0xffffff),
    'glassware': ('trim', 'lit', 0xd8eef0),
    'cards': ('cards', 'cutout', 0xffffff),
    'cards_room': ('cards', 'glow_room', 0xffffff),
    'cards_lamp': ('cards', 'glow_lamp', 0xffffff),
    'lamp': ('trim', 'glow_lamp', 0xffd890),
    'flask': ('trim', 'glow_lamp', 0x70f090),
    'glass': (None, 'glass', 0xffffff),
    'water': ('water', 'water', 0xffffff),
}
# vertex colours are display-space multipliers / COL_MAX (so a little over-bright light fits a byte)
COL_MAX = 1.25
POS_STEP = 1 / 2048  # position quantum (world units)


def mat_key(name):
    tex, kind, col = MATS[name]
    if kind == 'glass':
        return 'glass'
    return tex if kind == 'lit' else tex + '_' + kind


NO_OCCLUDE = {'glow_room', 'glow_lamp', 'glass', 'cutout', 'water'}
NO_AO = {'glow_room', 'glow_lamp', 'glass'}


def hexrgb(h):
    return ((h >> 16) & 255) / 255.0, ((h >> 8) & 255) / 255.0, (h & 255) / 255.0


def card_rect(name):
    """card -> (u0, v0, u1, v1) in Blender UV (v from the bottom), inset half a texel"""
    x, y, w, h = CARDS['cards'][name]
    W, H = CARDS['size']
    return ((x + 0.5) / W, 1 - (y + h - 0.5) / H, (x + w - 0.5) / W, 1 - (y + 0.5) / H)


def card_size(name, tpu=96):
    x, y, w, h = CARDS['cards'][name]
    return w / tpu, h / tpu


def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def rot_matrix(rot):
    """rot = (rx, ry, rz) degrees in game space, applied X then Y then Z... (Euler XYZ)"""
    if rot is None:
        return Matrix.Identity(3)
    return Euler([math.radians(a) for a in rot], 'XYZ').to_matrix()


# ====================================================================== geometry
class Geo:
    """one node of the model: faces with a material, UVs and a tint per corner"""

    def __init__(self, model, name, pivot=(0, 0, 0), smooth_angle=60, cast=True, receive=True):
        self.M, self.name = model, name
        self.pivot = Vector(pivot)
        self.V = []
        self.F = []  # (idx tuple, mat, uv list, tint list)
        self.smooth_angle = smooth_angle
        self.cast, self.receive = cast, receive

    @property
    def rng(self):
        return self.M.rng

    # -------------------------------------------------------------- low level
    def _emit(self, verts, faces, mat, uvs, tint, xf):
        """verts: local Vectors; faces: [(idx...)] local; uvs: per face list of (u, v); xf: (R, T, deform)"""
        R, T, deform = xf
        base = len(self.V)
        for p in verts:
            q = deform(p.copy()) if deform else p.copy()
            self.V.append(R @ q + T)
        if not isinstance(tint, (list, tuple)) or (len(tint) == 3 and isinstance(tint[0], (int, float))):
            tint = [tint] * len(faces)
        for f, uv, tn in zip(faces, uvs, tint):
            self.F.append((tuple(base + i for i in f), mat, uv, tn))

    def jit(self, amt):
        return Vector((self.rng.uniform(-amt, amt), self.rng.uniform(-amt, amt), self.rng.uniform(-amt, amt)))

    def tint(self, var=0.06, base=(1, 1, 1)):
        k = 1 + self.rng.uniform(-var, var)
        return (base[0] * k, base[1] * k, base[2] * k)

    # -------------------------------------------------------------- UV helpers
    def _uv_box(self, pts, n, mat, off, rot90=False, scale=1.0):
        tex = MATS[mat][0]
        W, H, tpu = TEX[tex]
        tpu *= scale
        ax = max(range(3), key=lambda a: abs(n[a]))
        s = 1 if n[ax] >= 0 else -1
        out = []
        for p in pts:
            if ax == 0:
                u, v = -s * p.z, p.y
            elif ax == 2:
                u, v = s * p.x, p.y
            else:
                u, v = p.x, -s * p.z
            if rot90:
                u, v = v, -u
            out.append((u * tpu / W + off[0], v * tpu / H + off[1]))
        return out

    # -------------------------------------------------------------- primitives
    def rbox(self, center, size, mat, r=0.02, segs=(1, 1, 1), rot=None, deform=None, wonk=0.0, taper=0.0,
             sag=0.0, tint=None, uv_rot90=False, uv_scale=1.0, faces_mat=None, uv_off=None):
        """a soft box: bevelled edges (r: a 24-vertex chamfer, smooth-shaded so it reads rounded),
        optional taper (the top shrinks by `taper` of its size), sag (the top middle dips), wonk
        (per-vertex wobble). segs > 1 = a subdivided grid instead (AO resolution on big slabs).
        Parts thinner than ~3 r get sharp edges (cheap: they are a pixel or two on screen anyway).
        faces_mat: {'px'|'nx'|'py'|'ny'|'pz'|'nz': mat} per side."""
        hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
        if min(size) < 0.045 or r < 0.006:
            r = 0.0
        r = min(r, hx * 0.8, hy * 0.8, hz * 0.8)
        h = (hx, hy, hz)
        verts, faces = [], []
        if tuple(segs) == (1, 1, 1):
            if r <= 0:
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        for sz in (-1, 1):
                            verts.append(Vector((sx * hx, sy * hy, sz * hz)))
                vi = lambda sx, sy, sz: ((sx > 0) * 4 + (sy > 0) * 2 + (sz > 0))
                for ax in range(3):
                    for sg in (-1, 1):
                        o = [(0, 1), (1, 1), (1, 0), (0, 0)]
                        q = []
                        for (a1, a2) in o:
                            c = [0, 0, 0]
                            c[ax] = sg
                            others = [k for k in range(3) if k != ax]
                            c[others[0]] = 1 if a1 else -1
                            c[others[1]] = 1 if a2 else -1
                            q.append(vi(*c))
                        faces.append(q)
            else:
                key = {}

                def fv(ax, sg, sb, sc):  # vertex of side (ax, sg) near the edge signs (sb, sc) of the other axes
                    k = (ax, sg, sb, sc)
                    if k not in key:
                        p = [0.0, 0.0, 0.0]
                        o = [i for i in range(3) if i != ax]
                        p[ax] = sg * h[ax]
                        p[o[0]] = sb * (h[o[0]] - r)
                        p[o[1]] = sc * (h[o[1]] - r)
                        key[k] = len(verts)
                        verts.append(Vector(p))
                    return key[k]

                for ax in range(3):
                    for sg in (-1, 1):
                        faces.append([fv(ax, sg, -1, -1), fv(ax, sg, 1, -1), fv(ax, sg, 1, 1), fv(ax, sg, -1, 1)])
                for a1 in range(3):
                    for a2 in range(a1 + 1, 3):
                        c = 3 - a1 - a2
                        for s1 in (-1, 1):
                            for s2 in (-1, 1):
                                def sgn_for(side_ax, other_ax, other_sign, cs):
                                    o = [i for i in range(3) if i != side_ax]
                                    sb = other_sign if o[0] == other_ax else cs
                                    sc = other_sign if o[1] == other_ax else cs
                                    return sb, sc
                                A0 = fv(a1, s1, *sgn_for(a1, a2, s2, -1))
                                A1 = fv(a1, s1, *sgn_for(a1, a2, s2, 1))
                                B1 = fv(a2, s2, *sgn_for(a2, a1, s1, 1))
                                B0 = fv(a2, s2, *sgn_for(a2, a1, s1, -1))
                                faces.append([A0, A1, B1, B0])
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        for sz in (-1, 1):
                            sg = (sx, sy, sz)
                            tri = []
                            for ax in range(3):
                                o = [i for i in range(3) if i != ax]
                                tri.append(fv(ax, sg[ax], sg[o[0]], sg[o[1]]))
                            faces.append(tri)
        else:
            def axis_pts(hh, n):
                inner = [(-hh + r) + (2 * (hh - r)) * i / n for i in range(n + 1)]
                return ([-hh] if r > 0 else []) + inner + ([hh] if r > 0 else [])

            xs, ys, zs = axis_pts(hx, segs[0]), axis_pts(hy, segs[1]), axis_pts(hz, segs[2])
            idx = {}

            def vid(i, j, k):
                kk = (i, j, k)
                if kk not in idx:
                    idx[kk] = len(verts)
                    verts.append(Vector((xs[i], ys[j], zs[k])))
                return idx[kk]

            nx_, ny_, nz_ = len(xs) - 1, len(ys) - 1, len(zs) - 1
            for i in (0, nx_):
                for j in range(ny_):
                    for k in range(nz_):
                        faces.append([vid(i, j, k), vid(i, j + 1, k), vid(i, j + 1, k + 1), vid(i, j, k + 1)])
            for j in (0, ny_):
                for i in range(nx_):
                    for k in range(nz_):
                        faces.append([vid(i, j, k), vid(i, j, k + 1), vid(i + 1, j, k + 1), vid(i + 1, j, k)])
            for k in (0, nz_):
                for i in range(nx_):
                    for j in range(ny_):
                        faces.append([vid(i, j, k), vid(i + 1, j, k), vid(i + 1, j + 1, k), vid(i, j + 1, k)])
            ih = Vector((hx - r, hy - r, hz - r))
            for n_, p in enumerate(verts):
                q = Vector((max(-ih.x, min(ih.x, p.x)), max(-ih.y, min(ih.y, p.y)), max(-ih.z, min(ih.z, p.z))))
                d = p - q
                if d.length > 1e-9 and r > 0:
                    verts[n_] = q + d.normalized() * r
        # wind every face outwards (the box is convex round its centre)
        local = verts
        for fi, f in enumerate(faces):
            P = [local[i] for i in f]
            n = Vector()
            for i in range(1, len(P) - 1):
                n += (P[i] - P[0]).cross(P[i + 1] - P[0])
            cen = sum(P, Vector()) / len(P)
            if n.dot(cen) < 0:
                faces[fi] = f[::-1]
        off = uv_off if uv_off is not None else (self.rng.random(), self.rng.random())
        uvs, mats = [], []
        names = {(0, 1): 'px', (0, -1): 'nx', (1, 1): 'py', (1, -1): 'ny', (2, 1): 'pz', (2, -1): 'nz'}
        for f in faces:
            P = [local[i] for i in f]
            n = Vector()
            for i in range(1, len(P) - 1):
                n += (P[i] - P[0]).cross(P[i + 1] - P[0])
            n = n.normalized() if n.length > 1e-12 else Vector((0, 1, 0))
            ax = max(range(3), key=lambda a_: abs(n[a_]))
            m = (faces_mat or {}).get(names[(ax, 1 if n[ax] >= 0 else -1)], mat)
            mats.append(m)
            uvs.append(self._uv_box(P, n, m, off, uv_rot90, uv_scale))
        final = []
        for p in local:
            t = (p.y + hy) / max(1e-6, 2 * hy)
            k = 1 - taper * t
            q = Vector((p.x * k, p.y, p.z * k))
            if sag:
                q.y -= sag * t * (1 - (p.x / max(hx, 1e-6)) ** 2)
            if wonk:
                q += self.jit(wonk)
            if deform:
                q = deform(q)
            final.append(q)
        R = rot_matrix(rot)
        T = Vector(center)
        tn = tint if tint is not None else self.tint()
        base = len(self.V)
        for q in final:
            self.V.append(R @ q + T)
        for f, uv, m in zip(faces, uvs, mats):
            self.F.append((tuple(base + i for i in f), m, uv, tn))
        return self

    def cyl(self, p0, p1, r, mat, sides=8, rings=None, r1=None, caps=True, cap_mat=None, cap_card=None,
            bend=0.0, bend_dir=(0, 1, 0), wonk=0.0, tint=None, uv='cyl', twist=None, uv_off=None, cap_scale=1.0,
            angle0=None):
        """a log / post / pipe from p0 to p1 (radius r, r1 at p1). uv='cyl' wraps the texture round the
        axis (logs: U along the length, V from the bottom groove to the top, both halves);
        uv='cylY' wraps U round (staves, posts: boards run along the axis).
        cap_card: card name mapped onto both end caps (log ends)."""
        p0, p1 = Vector(p0), Vector(p1)
        axis = p1 - p0
        L = axis.length
        a = axis.normalized()
        # a frame: up-ish reference so the V seam sits at the bottom of horizontal logs
        ref = Vector((0, 1, 0)) if abs(a.y) < 0.9 else Vector((0, 0, 1))
        bnorm = a.cross(ref).normalized()  # 'side'
        up = bnorm.cross(a).normalized()  # 'up' (perp to axis)
        if rings is None:
            rings = max(1, int(L / 0.45))
        r1 = r if r1 is None else r1
        verts, faces, uvs = [], [], []
        tex = MATS[mat][0]
        W, H, tpu = TEX[tex]
        off = uv_off if uv_off is not None else (self.rng.random(), 0.0)
        bd = Vector(bend_dir)
        a0 = angle0 if angle0 is not None else 0.0
        for i in range(rings + 1):
            t = i / rings
            rr = r + (r1 - r) * t
            c = p0 + axis * t + bd * (bend * math.sin(math.pi * t))
            for s in range(sides):
                ang = a0 + 2 * math.pi * s / sides
                d = up * math.cos(ang) + bnorm * math.sin(ang)
                verts.append(c + d * rr + self.jit(wonk))
        for i in range(rings):
            for s in range(sides):
                s2 = (s + 1) % sides
                q = [i * sides + s, i * sides + s2, (i + 1) * sides + s2, (i + 1) * sides + s]
                faces.append(q)
                uvq = []
                for (ii, ss, wrap) in ((i, s, 0), (i, s2, 1 if s2 == 0 else 0), (i + 1, s2, 1 if s2 == 0 else 0), (i + 1, s, 0)):
                    ang = 2 * math.pi * (ss + (sides if wrap else 0)) / sides
                    x = L * ii / rings
                    if uv == 'cyl':
                        # V: 0 at the bottom (ang = pi), 1 at the top (ang = 0), mirrored on the back half
                        aa = ang % (2 * math.pi)
                        vv = 1 - min(aa, 2 * math.pi - aa) / math.pi
                        uvq.append((x * tpu / W + off[0], vv))
                    else:
                        circ = 2 * math.pi * (r + r1) / 2
                        uvq.append((ang / (2 * math.pi) * circ * tpu / W + off[0], x * tpu / H + off[1]))
                uvs.append(uvq)
        faces = [tuple(q[::-1]) for q in faces]  # outward winding
        uvs = [u[::-1] for u in uvs]
        tn = tint if tint is not None else self.tint()
        base = len(self.V)
        self.V.extend(verts)
        for f, uvq in zip(faces, uvs):
            self.F.append((tuple(base + i for i in f), mat, uvq, tn))
        capset = caps if isinstance(caps, (tuple, list)) else (caps, caps)
        if any(capset):
            for end, ii, sgn, on in ((p0, 0, -1, capset[0]), (p1, rings, 1, capset[1])):
                if not on:
                    continue
                ring = [base + ii * sides + s for s in range(sides)]
                cidx = len(self.V)
                c = end + bd * 0.0
                self.V.append(sum((self.V[k] for k in ring), Vector()) / sides)
                cm = cap_mat or ('logend' if cap_card else mat)
                rr = r if ii == 0 else r1
                for s in range(sides):
                    s2 = (s + 1) % sides
                    f = (ring[s], ring[s2], cidx) if sgn < 0 else (ring[s2], ring[s], cidx)
                    if cap_card:
                        u0, v0, u1, v1 = card_rect(cap_card)
                        cu, cv, ru, rv = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2 * cap_scale, (v1 - v0) / 2 * cap_scale

                        def cuv(k):
                            if k == cidx:
                                return (cu, cv)
                            ss = ring.index(k)
                            ang = 2 * math.pi * ss / sides
                            return (cu + math.sin(ang) * ru * sgn, cv + math.cos(ang) * rv)
                        uvf = [cuv(k) for k in f]
                    else:
                        uvf = [self._uv_box([self.V[k] - end for k in f], a * sgn, cm, off)[j] for j in range(3)]
                    self.F.append((f, cm, uvf, tn))
        return self

    def log(self, p0, p1, r, ends='logend_a', mat='logs', **kw):
        """a log: round, slightly bent and wobbly, cut ends painted with rings"""
        kw.setdefault('sides', 8)
        kw.setdefault('bend', self.rng.uniform(-0.012, 0.012))
        kw.setdefault('wonk', 0.004)
        return self.cyl(p0, p1, r, mat, cap_card=ends, **kw)

    def quad(self, pts, mat, card=None, uv=None, tint=(1, 1, 1), double=False, flip_u=False):
        """a flat card (4 points, counter-clockwise seen from the front): `card` maps an atlas card on it"""
        P = [Vector(p) for p in pts]
        if card:
            u0, v0, u1, v1 = card_rect(card)
            if flip_u:
                u0, u1 = u1, u0
            uvq = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        elif uv:
            uvq = uv
        else:
            n = (P[1] - P[0]).cross(P[2] - P[0]).normalized()
            uvq = self._uv_box(P, n, mat, (self.rng.random(), self.rng.random()))
        base = len(self.V)
        self.V.extend(P)
        self.F.append(((base, base + 1, base + 2, base + 3), mat, uvq, tint))
        if double:
            self.V.extend([p.copy() for p in P])
            b2 = base + 4
            self.F.append(((b2 + 3, b2 + 2, b2 + 1, b2), mat, uvq[::-1], tint))
        return self

    def card(self, center, size, card, normal=(0, 0, 1), mat='cards', up=(0, 1, 0), tint=(1, 1, 1), double=False, flip_u=False, lean=0.0):
        """an upright card centred at `center`, `size` = (w, h), facing `normal`"""
        n = Vector(normal).normalized()
        u = Vector(up)
        right = u.cross(n).normalized()
        upv = n.cross(right).normalized()
        if lean:
            upv = (upv * math.cos(lean) + n * math.sin(lean)).normalized()
        c = Vector(center)
        w, h = size
        pts = [c - right * w / 2 - upv * h / 2, c + right * w / 2 - upv * h / 2, c + right * w / 2 + upv * h / 2, c - right * w / 2 + upv * h / 2]
        return self.quad(pts, mat, card=card, tint=tint, double=double, flip_u=flip_u)

    def poly(self, pts, mat, tint=None, uv_rot90=False, thick=0.0, normal=None):
        """a flat n-gon (counter-clockwise from the front), optionally extruded back by `thick`"""
        P = [Vector(p) for p in pts]
        n = Vector(normal) if normal else (P[1] - P[0]).cross(P[2] - P[0]).normalized()
        off = (self.rng.random(), self.rng.random())
        tn = tint if tint is not None else self.tint()
        base = len(self.V)
        self.V.extend(P)
        idx = tuple(range(base, base + len(P)))
        self.F.append((idx, mat, self._uv_box(P, n, mat, off, uv_rot90), tn))
        if thick:
            B = [p - n * thick for p in P]
            b2 = len(self.V)
            self.V.extend(B)
            self.F.append((tuple(range(b2 + len(P) - 1, b2 - 1, -1)), mat, self._uv_box(B[::-1], -n, mat, off, uv_rot90), tn))
            for i in range(len(P)):
                j = (i + 1) % len(P)
                q = (base + j, base + i, b2 + i, b2 + j)
                qp = [self.V[k] for k in q]
                qn = (qp[1] - qp[0]).cross(qp[2] - qp[0])
                if qn.length < 1e-12:
                    continue
                self.F.append((q, mat, self._uv_box(qp, qn.normalized(), mat, off, uv_rot90), tn))
        return self

    def lathe(self, center, profile, mat, sides=12, tint=None, uv='cylY', wonk=0.0, close_top=False, close_bottom=False, top_mat=None, squash=1.0):
        """revolve [(r, y), ...] (bottom to top) round the Y axis at `center`"""
        c = Vector(center)
        tex = MATS[mat][0]
        W, H, tpu = TEX[tex]
        off = (self.rng.random(), self.rng.random())
        base = len(self.V)
        n = len(profile)
        for (r, y) in profile:
            for s in range(sides):
                a = 2 * math.pi * s / sides
                self.V.append(c + Vector((math.cos(a) * r, y, math.sin(a) * r * squash)) + self.jit(wonk))
        tn = tint if tint is not None else self.tint()
        # arc length along the profile for V
        acc = [0.0]
        for i in range(1, n):
            acc.append(acc[-1] + math.hypot(profile[i][0] - profile[i - 1][0], profile[i][1] - profile[i - 1][1]))
        for i in range(n - 1):
            for s in range(sides):
                s2 = (s + 1) % sides
                q = (base + i * sides + s, base + (i + 1) * sides + s, base + (i + 1) * sides + s2, base + i * sides + s2)
                rm = (profile[i][0] + profile[i + 1][0]) / 2
                circ = 2 * math.pi * max(rm, 0.02)

                def uvp(ii, ss, wrap):
                    return ((ss + (sides if wrap else 0)) / sides * circ * tpu / W + off[0], acc[ii] * tpu / H + off[1])
                w2 = 1 if s2 == 0 else 0
                self.F.append((q, mat, [uvp(i, s, 0), uvp(i + 1, s, 0), uvp(i + 1, s2, w2), uvp(i, s2, w2)], tn))
        for (ii, flag, sgn) in ((n - 1, close_top, 1), (0, close_bottom, -1)):
            if not flag:
                continue
            ring = [base + ii * sides + s for s in range(sides)]
            ci = len(self.V)
            self.V.append(c + Vector((0, profile[ii][1], 0)))
            m = top_mat or mat
            for s in range(sides):
                s2 = (s + 1) % sides
                f = (ring[s2], ring[s], ci) if sgn > 0 else (ring[s], ring[s2], ci)
                P = [self.V[k] for k in f]
                self.F.append((f, m, self._uv_box(P, Vector((0, sgn, 0)), m, off), tn))
        return self

    def blob(self, center, radius, mat, squash=(1, 1, 1), lumps=0.18, seg=(8, 5), tint=None, flat_bottom=True):
        """a lumpy round clump (leaves, moss, puffs): low-poly sphere pushed by noise"""
        c = Vector(center)
        nu, nv = seg
        verts = []
        bumps = [(Vector((self.rng.uniform(-1, 1), self.rng.uniform(-1, 1), self.rng.uniform(-1, 1))).normalized(), self.rng.uniform(0.5, 1.0)) for _ in range(5)]
        for j in range(nv + 1):
            th = math.pi * j / nv
            for i in range(nu):
                ph = 2 * math.pi * i / nu + (0.5 if j % 2 else 0) * 2 * math.pi / nu
                d = Vector((math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)))
                k = 1 + sum(lumps * s * max(0, d.dot(b)) ** 3 for b, s in bumps) - lumps * 0.3
                p = Vector((d.x * radius * squash[0] * k, d.y * radius * squash[1] * k, d.z * radius * squash[2] * k))
                if flat_bottom and p.y < -radius * squash[1] * 0.55:
                    p.y = -radius * squash[1] * 0.55
                verts.append(p)
        faces = []
        for j in range(nv):
            for i in range(nu):
                i2 = (i + 1) % nu
                a, b, cc, d = j * nu + i, j * nu + i2, (j + 1) * nu + i2, (j + 1) * nu + i
                faces.append((a, d, cc, b))
        tn = tint if tint is not None else self.tint(0.08)
        off = (self.rng.random(), self.rng.random())
        base = len(self.V)
        for p in verts:
            self.V.append(c + p)
        for f in faces:
            P = [verts[k] for k in f]
            n = (P[1] - P[0]).cross(P[2] - P[0])
            if n.length < 1e-12:
                n = (P[2] - P[0]).cross(P[3] - P[0])
            if n.length < 1e-12:
                continue
            self.F.append((tuple(base + k for k in f), mat, self._uv_box(P, n.normalized(), mat, off), tn))
        return self

    def ring(self, center, normal, r_in, r_out, depth, mat, sides=12, tint=None):
        """a flat ring (window frame round an oculus) facing `normal`, extruded `depth` back"""
        n = Vector(normal).normalized()
        ref = Vector((0, 1, 0)) if abs(n.y) < 0.9 else Vector((1, 0, 0))
        u = ref.cross(n).normalized()
        v = n.cross(u).normalized()
        c = Vector(center)
        tn = tint if tint is not None else self.tint()
        off = (self.rng.random(), self.rng.random())
        base = len(self.V)
        for layer in (0, 1):
            for rr in (r_in, r_out):
                for s in range(sides):
                    a = 2 * math.pi * s / sides
                    self.V.append(c + (u * math.cos(a) + v * math.sin(a)) * rr - n * depth * layer)
        def vi(layer, ring_, s):
            return base + layer * 2 * sides + ring_ * sides + (s % sides)
        for s in range(sides):
            for (q, nn) in (((vi(0, 0, s), vi(0, 1, s), vi(0, 1, s + 1), vi(0, 0, s + 1)), n),
                            ((vi(0, 1, s), vi(1, 1, s), vi(1, 1, s + 1), vi(0, 1, s + 1)), None),
                            ((vi(1, 0, s), vi(0, 0, s), vi(0, 0, s + 1), vi(1, 0, s + 1)), None)):
                P = [self.V[k] for k in q]
                nrm = (P[1] - P[0]).cross(P[2] - P[0])
                if nrm.length < 1e-12:
                    continue
                self.F.append((q[::-1] if nn is None and False else q, mat, self._uv_box(P, nrm.normalized(), mat, off), tn))
        return self


# ====================================================================== model + export
class Model:
    def __init__(self, name, seed=1):
        self.name = name
        self.rng = random.Random(seed)
        self.objs = {}
        self.anchors = {}
        self.order = []

    def obj(self, name, pivot=(0, 0, 0), **kw):
        if name not in self.objs:
            self.objs[name] = Geo(self, name, pivot, **kw)
            self.order.append(name)
        return self.objs[name]

    def anchor(self, name, pos):
        self.anchors[name] = Vector(pos)

    # -------------------------------------------------------------- vertex colours: AO + painted light
    def bake_colors(self, ao_dist=0.55, ao_rays=28, ao_strength=0.55, base_dark=0.86, base_h=0.45, top_light=0.07, ground=True,
                    ao_min=0.04, ao_floor=0.62):
        allV, allF = [], []
        for g in self.objs.values():
            b = len(allV)
            allV.extend(g.V)
            for (f, mat, uv, tn) in g.F:
                if MATS[mat][1] not in NO_OCCLUDE:
                    allF.append(tuple(b + i for i in f))
        if ground:
            b = len(allV)
            allV.extend([Vector((-40, -0.002, -40)), Vector((40, -0.002, -40)), Vector((40, -0.002, 40)), Vector((-40, -0.002, 40))])
            allF.append((b, b + 3, b + 2, b + 1))
        bvh = BVHTree.FromPolygons(allV, allF, all_triangles=False)
        # hemisphere directions (cosine-ish), fixed per model for stable results
        rng = random.Random(1234)
        dirs = []
        for i in range(ao_rays):
            u1, u2 = (i + 0.5) / ao_rays, rng.random()
            rr = math.sqrt(u1)
            th = 2 * math.pi * (u2 + i * 0.618)
            dirs.append(Vector((rr * math.cos(th), math.sqrt(max(0, 1 - u1)), rr * math.sin(th))))
        self.colors = {}
        for g in self.objs.values():
            # area-weighted vertex normals
            vn = [Vector() for _ in g.V]
            for (f, mat, uv, tn) in g.F:
                P = [g.V[i] for i in f]
                n = Vector()
                for i in range(1, len(P) - 1):
                    n += (P[i] - P[0]).cross(P[i + 1] - P[0])
                for i in f:
                    vn[i] += n
            ao = {}
            need = set()
            for (f, mat, uv, tn) in g.F:
                if MATS[mat][1] not in NO_AO:
                    need.update(f)
            for i in need:
                n = vn[i].normalized() if vn[i].length > 1e-12 else Vector((0, 1, 0))
                # tangent frame
                t = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 0, 1))
                tx = n.cross(t).normalized()
                tz = n.cross(tx).normalized()
                p = g.V[i] + n * 0.006
                occ = 0.0
                for d in dirs:
                    w = (tx * d.x + n * d.y + tz * d.z)
                    # broad, painterly AO: contact seams (logs touching, trim on a wall) are skipped, the
                    # texture paints those; what counts is the eave over a wall, a porch, the ground
                    hit = bvh.ray_cast(p + w * ao_min, w, ao_dist - ao_min)
                    if hit[0] is not None:
                        occ += 1 - (hit[3] + ao_min) / ao_dist
                a = max(ao_floor, 1 - ao_strength * occ / len(dirs) * 1.6)
                y = g.V[i].y
                a *= base_dark + (1 - base_dark) * smooth01(y / base_h)
                a *= 1 + top_light * max(0.0, n.y)
                ao[i] = max(0.35, min(1.08, a))
            self.colors[g.name] = ao

    # -------------------------------------------------------------- blender objects + export
    def build(self):
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        for me in list(bpy.data.meshes):
            bpy.data.meshes.remove(me)
        self.bobjs = []
        mats = {}

        def get_mat(name):
            # materials merge by (texture, kind): the per-material colour rides in the vertex colours
            tex, kind, col = MATS[name]
            key = mat_key(name)
            if key in mats:
                return mats[key]
            m = bpy.data.materials.get(key) or bpy.data.materials.new(key)
            m['tex'] = tex or ''
            m['kind'] = kind
            m.diffuse_color = (1, 1, 1, 1)
            setup_nodes(m, tex, kind, 0xffffff)
            mats[key] = m
            return m

        for name in self.order:
            g = self.objs[name]
            if not g.F:
                continue
            piv = g.pivot
            verts = [to_blender(p - piv) for p in g.V]
            faces = [f for (f, m, uv, tn) in g.F]
            me = bpy.data.meshes.new(self.name + '_' + name)
            me.from_pydata(verts, [], faces)
            me.validate(clean_customdata=False)
            names = []
            for (f, m, uv, tn) in g.F:
                if mat_key(m) not in names:
                    names.append(mat_key(m))
                    me.materials.append(get_mat(m))
            mi = [names.index(mat_key(m)) for (f, m, uv, tn) in g.F]
            me.polygons.foreach_set('material_index', mi)
            uvl = me.uv_layers.new(name='UVMap')
            col = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
            ao = self.colors.get(name, {})
            uvflat, cflat = [], []
            for (f, m, uv, tn) in g.F:
                kind = MATS[m][1]
                mc = hexrgb(MATS[m][2])
                for k, vi in enumerate(f):
                    uvflat.extend(uv[k])
                    if kind in NO_AO:
                        c = (mc[0] * tn[0], mc[1] * tn[1], mc[2] * tn[2])
                    else:
                        a = ao.get(vi, 1.0)
                        c = (mc[0] * tn[0] * a, mc[1] * tn[1] * a, mc[2] * tn[2] * a)
                    # display-space multiplier, stored / COL_MAX (quantize_glb + painted.js decode it)
                    cflat.extend((min(1.0, max(0.0, c[0] / COL_MAX)), min(1.0, max(0.0, c[1] / COL_MAX)),
                                  min(1.0, max(0.0, c[2] / COL_MAX)), 1.0))
            # re-fetch: adding an attribute invalidates earlier layer references
            uvl = me.uv_layers['UVMap']
            col = me.color_attributes['Color']
            uvl.data.foreach_set('uv', uvflat)
            col.data.foreach_set('color', cflat)
            me.color_attributes.active_color = col
            try:
                me.color_attributes.render_color_index = me.color_attributes.active_color_index
            except Exception:
                pass
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(g.smooth_angle))
            ob = bpy.data.objects.new(name, me)
            ob.location = to_blender(piv)
            ob['cast'] = 1 if g.cast else 0
            ob['receive'] = 1 if g.receive else 0
            bpy.context.scene.collection.objects.link(ob)
            self.bobjs.append(ob)
        for an, pos in self.anchors.items():
            e = bpy.data.objects.new('@' + an, None)
            e.location = to_blender(pos)
            bpy.context.scene.collection.objects.link(e)
            self.bobjs.append(e)

    def export(self, path, blend=None):
        self.bake_colors(**getattr(self, 'bake_opts', {}))
        self.build()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        for ob in bpy.context.scene.objects:
            ob.select_set(ob in self.bobjs)
        bpy.ops.export_scene.gltf(
            filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
            export_texcoords=True, export_normals=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False,
            export_image_format='NONE', export_materials='EXPORT', export_extras=True, export_cameras=False,
            export_lights=False, export_animations=False, export_morph=False, export_skins=False,
        )
        if blend:
            bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
        raw = os.path.getsize(path)
        nvx = quantize_glb(path)
        nv = sum(len(g.V) for g in self.objs.values())
        nf = sum(len(g.F) for g in self.objs.values())
        print(f'[pt] {os.path.relpath(path, ROOT)}: {os.path.getsize(path) / 1024:.1f} KB '
              f'(raw {raw / 1024:.0f} KB), {nv} verts -> {nvx} exported, {nf} faces')


def to_blender(p):
    return (p.x, -p.z, p.y)


_img_cache = {}


def setup_nodes(m, tex, kind, col):
    """Blender-side preview shading (the GLB itself only carries the names + extras)"""
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    if nt is None:
        return
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 1.0
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    vc = nt.nodes.new('ShaderNodeVertexColor')
    vc.layer_name = 'Color'
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    r, g, b = hexrgb(col)
    lin = tuple(c ** 2.2 for c in (r, g, b))
    if tex:
        if tex not in _img_cache:
            p = os.path.join(TEXDIR, tex + '.png')
            _img_cache[tex] = bpy.data.images.load(p, check_existing=True)
        it = nt.nodes.new('ShaderNodeTexImage')
        it.image = _img_cache[tex]
        it.interpolation = 'Closest'
        tintn = nt.nodes.new('ShaderNodeMix')
        tintn.data_type = 'RGBA'
        tintn.blend_type = 'MULTIPLY'
        tintn.inputs['Factor'].default_value = 1.0
        nt.links.new(it.outputs['Color'], tintn.inputs[6])
        tintn.inputs[7].default_value = (*lin, 1)
        nt.links.new(tintn.outputs[2], mul.inputs[6])
        if kind == 'cutout':
            nt.links.new(it.outputs['Alpha'], bsdf.inputs['Alpha'])
    else:
        mul.inputs[6].default_value = (*lin, 1)
    nt.links.new(vc.outputs['Color'], mul.inputs[7])
    nt.links.new(mul.outputs[2], bsdf.inputs['Base Color'])
    if kind in ('glow_room', 'glow_lamp'):
        nt.links.new(mul.outputs[2], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 0.6


def card_sub(name, a, b, c, d):
    """UVs of a sub-rect of a card: fractions (left, bottom, right, top) -> 4 corners (ccw)"""
    u0, v0, u1, v1 = card_rect(name)
    du, dv = u1 - u0, v1 - v0
    return [(u0 + du * a, v0 + dv * b), (u0 + du * c, v0 + dv * b), (u0 + du * c, v0 + dv * d), (u0 + du * a, v0 + dv * d)]


# ====================================================================== GLB quantization
def quantize_glb(path):
    """Rewrite a Blender GLB compactly: positions int16 (node scale = POS_STEP), normals int8,
    UVs int16 (step in asset.extras.paintq.uv), colours ubyte (display / COL_MAX), duplicate
    vertices merged. src/world/painted.js turns it all back into float attributes on load."""
    import struct
    import numpy as np
    b = open(path, 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]
    J = json.loads(b[20:20 + jl])
    bo = 20 + jl
    bl = struct.unpack('<I', b[bo:bo + 4])[0]
    BIN = b[bo + 8:bo + 8 + bl]
    CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

    def read(ai):
        a = J['accessors'][ai]
        v = J['bufferViews'][a['bufferView']]
        dt = np.dtype(CT[a['componentType']])
        n, c = a['count'], NC[a['type']]
        off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = v.get('byteStride', dt.itemsize * c)
        raw = np.frombuffer(BIN, dtype=np.uint8, count=stride * (n - 1) + dt.itemsize * c, offset=off)
        out = np.empty((n, c), dt)
        for i in range(c):
            out[:, i] = np.ndarray((n,), dt, raw.data, i * dt.itemsize, (stride,))
        if a.get('normalized') and dt != np.float32:
            out = out.astype(np.float64) / np.iinfo(dt).max
        return out.astype(np.float64)

    uvmax = 1.0
    for m in J['meshes']:
        for p in m['primitives']:
            if 'TEXCOORD_0' in p['attributes']:
                uvmax = max(uvmax, float(np.abs(read(p['attributes']['TEXCOORD_0'])).max()))
    uv_step = 1 / 4096
    while uvmax / uv_step > 32000:
        uv_step *= 2

    out = bytearray()
    views, accs = [], []

    def put(arr, ctype, typ, stride=None, normalized=False, target=34962, minmax=False):
        while len(out) % 4:
            out.append(0)
        a = np.ascontiguousarray(arr)
        n, c = (a.shape[0], a.shape[1]) if a.ndim == 2 else (a.shape[0], 1)
        if stride and stride > a.itemsize * c:
            pad = np.zeros((n, stride // a.itemsize), a.dtype)
            pad[:, :c] = a
            a = pad
        view = {'buffer': 0, 'byteOffset': len(out), 'byteLength': a.nbytes, 'target': target}
        if stride:
            view['byteStride'] = stride
        out.extend(a.tobytes())
        views.append(view)
        acc = {'bufferView': len(views) - 1, 'componentType': ctype, 'count': n, 'type': typ}
        if normalized:
            acc['normalized'] = True
        if minmax:
            acc['min'] = [int(x) for x in arr.min(axis=0)]
            acc['max'] = [int(x) for x in arr.max(axis=0)]
        accs.append(acc)
        return len(accs) - 1

    total = 0
    for m in J['meshes']:
        for p in m['primitives']:
            at = p['attributes']
            pos = np.round(read(at['POSITION']) / POS_STEP).astype(np.int16)
            nrm = np.round(read(at['NORMAL']) * 127).astype(np.int8)
            uv = np.round(read(at['TEXCOORD_0']) / uv_step).astype(np.int16) if 'TEXCOORD_0' in at else np.zeros((len(pos), 2), np.int16)
            col = np.round(read(at['COLOR_0'])[:, :3] * 255).clip(0, 255).astype(np.uint8) if 'COLOR_0' in at else np.full((len(pos), 3), 204, np.uint8)
            idx = read(p['indices'])[:, 0].astype(np.int64)
            key = np.concatenate([pos.view(np.uint8).reshape(len(pos), -1), nrm.view(np.uint8), uv.view(np.uint8).reshape(len(pos), -1), col], axis=1)
            uniq, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            order = np.argsort(first)
            remap = np.empty(len(order), np.int64)
            remap[order] = np.arange(len(order))
            keep = first[order]
            inv = remap[inv.reshape(-1)]
            idx = inv[idx]
            pos, nrm, uv, col = pos[keep], nrm[keep], uv[keep], col[keep]
            total += len(keep)
            na = {'POSITION': put(pos, 5122, 'VEC3', stride=8, minmax=True),
                  'NORMAL': put(nrm, 5120, 'VEC3', stride=4, normalized=True),
                  'TEXCOORD_0': put(uv, 5122, 'VEC2'),
                  'COLOR_0': put(np.concatenate([col, np.full((len(col), 1), 255, np.uint8)], axis=1), 5121, 'VEC4', normalized=True)}
            ict, idt = (5123, np.uint16) if len(keep) < 65536 else (5125, np.uint32)
            p['indices'] = put(idx.astype(idt), ict, 'SCALAR', target=34963)
            p['attributes'] = na
    J['accessors'], J['bufferViews'] = accs, views
    for n in J['nodes']:
        if 'mesh' in n:
            n['scale'] = [POS_STEP] * 3
    for m in J.get('materials', []):
        ex = m.get('extras', {})
        J['materials'][J['materials'].index(m)] = {'name': m['name'], 'extras': ex}
    J['asset'].setdefault('extras', {})['paintq'] = {'pos': POS_STEP, 'uv': uv_step, 'col': COL_MAX}
    for k in ('extensionsUsed', 'extensionsRequired'):
        J[k] = sorted(set(J.get(k, [])) | {'KHR_mesh_quantization'})
    while len(out) % 4:
        out.append(0)
    J['buffers'] = [{'byteLength': len(out)}]
    js = json.dumps(J, separators=(',', ':')).encode()
    while len(js) % 4:
        js += b' '
    glb = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(out))
    glb += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + bytes(out)
    open(path, 'wb').write(glb)
    return total
