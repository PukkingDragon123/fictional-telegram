"""Painted-building toolkit for Blender (bpy as a Python module, Blender 5.0). Style rules, budgets
and the how-to: tools/blender/STYLE.md (read it first). Blocky house parts: lib/blocky.py.

Model in GAME coordinates (x right, y up, z towards the default camera, 1 tile = 1 unit); the
exporter turns them into Blender's Z-up and back to glTF Y-up, so the GLB lands in the game
exactly as written here.

    M = pt.Model('shed', seed=7)
    B = M.obj('body')                                    # one node (mesh) of the GLB
    B.blk((0, 0.4, 0), (0.7, 0.6, 0.6), 'wood', drop=('ny',))   # a chunky bevelled block
    B.beam(p0, p1, 0.2, mat='logs', ends='logend_sq_a')  # a square timber, painted end grain
    B.box(c, size, 'iron')                               # a sharp box (trim, rivets, pixels of detail)
    B.card(c, (w, h), 'flowers_a')                       # a 2D card from an atlas sheet
    M.anchor('chimney', (0.8, 3.3, 0.8))                 # an empty '@chimney' -> root.userData.anchors
    M.export(pt.model_out('shed'), budget_kb=40)         # -> src/assets/models/shed.glb.gz

Shapes are blocky on purpose (v2, "cartoony and kinda voxel"): square sections, chunky bevels, a
hand-placed lean / sag / wobble per part (lean=, sag=, wonk=, mark/warp), hardly any round shapes.
UVs come from the shared painted texture set (textures.py) at a fixed texel density per texture,
so all buildings share one look. Vertex colours carry the painted light: baked ambient occlusion
(ray cast against the model and the ground), a soft top-light, darker bases and per-part tint
jitter. The game lights everything on top (MeshLambert: sun, shadows, day / night); no
directional light is baked in.

Materials (MATS) merge by (texture, kind) on export with extras {tex, kind}; src/world/painted.js
builds the three.js materials from those (the GLB carries no images: the texture set is shared).
The shipped file is <id>.glb.gz (quantized, gzipped: quantize_glb, gzip_glb).
"""
import re  # [v34 skins] node name checks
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

# texture: (width px, height px, texels per world unit)
TEX = {
    'logs': (256, 32, 64), 'birch': (256, 32, 64), 'shingles': (128, 128, 80), 'rock': (64, 64, 72),
    'brick': (128, 128, 80), 'plaster_cream': (128, 128, 80), 'flags': (128, 128, 72), 'checker': (64, 64, 64),
    'straw': (64, 64, 64), 'moss': (64, 64, 64), 'plaid': (32, 32, 64),
    'wood': (128, 128, 72), 'boards': (128, 128, 72), 'trim': (64, 64, 64), 'metal': (32, 32, 64), 'water': (128, 128, 56),
}

# card atlases (alpha cut-outs at 96 texels / unit): 'cards' (textures.py build_atlas) plus one sheet per
# helper, 'cards_<tag>' (tools/blender/sheets/<tag>.py). A card name is unique across all sheets; a
# card on another sheet than 'cards' gets its sheet's material automatically (sheet_mat), so a model
# just names the card. Sheets pack in insertion order: append new cards at the END of a sheet.
SHEETS = {}  # sheet -> {'size': [w, h], 'cards': {name: [x, y, w, h]}}
CARD_SHEET = {}  # card -> sheet


def load_sheets():
    SHEETS.clear()
    CARD_SHEET.clear()
    for fn in sorted(os.listdir(TEXDIR)):
        if not (fn == 'cards.json' or (fn.startswith('cards_') and fn.endswith('.json'))):
            continue
        nm = fn[:-5]
        js = json.load(open(os.path.join(TEXDIR, fn)))
        SHEETS[nm] = js
        TEX[nm] = (js['size'][0], js['size'][1], 96)
        for c in js['cards']:
            if c in CARD_SHEET:
                raise ValueError('card %r is on two sheets: %s and %s (card names are global)' % (c, CARD_SHEET[c], nm))
            CARD_SHEET[c] = nm


load_sheets()
CARDS = SHEETS['cards']
# the colour / material variants of a texture share its size (retextured at runtime, see STYLE.md)
for _k in ('slate', 'green', 'cedar', 'thatch', 'teal'):
    TEX['shingles_' + _k] = TEX['shingles']
for _k in ('mint', 'rose', 'sky', 'butter'):
    TEX['plaster_' + _k] = TEX['plaster_cream']

# material name -> texture, kind, colour (sRGB multiplier on the texture)
#   kind: lit | cutout (lit, alpha-tested cards) | glow_room | glow_lamp (unlit, day dim / night bright) | glass | water
MATS = {
    'logs': ('logs', 'lit', 0xffffff),
    'logend': ('cards', 'lit', 0xffffff),
    'shingles': ('shingles', 'lit', 0xffffff),
    'ridge': ('shingles', 'lit', 0x9c7e78),
    'birch': ('birch', 'lit', 0xffffff),
    'stone': ('rock', 'lit', 0xffffff),
    'stone_warm': ('rock', 'lit', 0xf4e4cc),
    'stone_dark': ('rock', 'lit', 0xa8a29a),
    'brick': ('brick', 'lit', 0xffffff),
    'plaster': ('plaster_cream', 'lit', 0xffffff),
    'flags': ('flags', 'lit', 0xffffff),
    'checker': ('checker', 'lit', 0xffffff),
    'straw': ('straw', 'lit', 0xffffff),
    'moss': ('moss', 'lit', 0xffffff),
    'plaid': ('plaid', 'lit', 0xffffff),
    'walnut': ('wood', 'lit', 0x9a6a48),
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
    'soil': ('rock', 'lit', 0x6a4a34),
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
    'paint_white': ('boards', 'lit', 0xffffff),  # tinted at runtime by kit aliases (door leaves)
    'velvet': ('trim', 'lit', 0x9a2a40),
    'enamel': ('trim', 'lit', 0xf6f0e2),
    'soot': ('trim', 'lit', 0x2a2426),
    'paper': ('trim', 'lit', 0xf4ead0),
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


def _card(name):
    sh = CARD_SHEET.get(name)
    if sh is None:
        raise KeyError('no card %r (sheets: %s; run textures.py after adding one)' % (name, ', '.join(SHEETS)))
    return SHEETS[sh], SHEETS[sh]['cards'][name]


def card_rect(name):
    """card -> (u0, v0, u1, v1) in Blender UV (v from the bottom), inset half a texel"""
    js, (x, y, w, h) = _card(name)
    W, H = js['size']
    return ((x + 0.5) / W, 1 - (y + h - 0.5) / H, (x + w - 0.5) / W, 1 - (y + 0.5) / H)


def card_size(name, tpu=96):
    """a card's size in world units at `tpu` texels per unit (96: the card density; signs 2x: 192)"""
    _, (x, y, w, h) = _card(name)
    return w / tpu, h / tpu


def sheet_mat(mat, card):
    """the material that shows `card`: a card material ('cards', 'cards_room', 'cards_lamp', 'logend')
    moved to the card's own sheet; any other material is returned as it is"""
    sh = CARD_SHEET.get(card, 'cards')
    tex, kind, col = MATS[mat]
    if sh == 'cards' or tex != 'cards':
        return mat
    nm = mat + '@' + sh
    if nm not in MATS:
        MATS[nm] = (sh, kind, col)
    return nm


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

    def __init__(self, model, name, pivot=(0, 0, 0), smooth_angle=25, cast=True, receive=True):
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
             sag=0.0, tint=None, uv_rot90=False, uv_scale=1.0, faces_mat=None, uv_off=None, skip=()):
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
        kept = []
        for f in faces:
            P = [local[i] for i in f]
            n = Vector()
            for i in range(1, len(P) - 1):
                n += (P[i] - P[0]).cross(P[i + 1] - P[0])
            n = n.normalized() if n.length > 1e-12 else Vector((0, 1, 0))
            ax = max(range(3), key=lambda a_: abs(n[a_]))
            nm = names[(ax, 1 if n[ax] >= 0 else -1)]
            if skip and abs(n[ax]) > 0.99 and nm in skip:
                continue  # a hidden side (against a wall, on the ground): not exported
            kept.append(f)
            m = (faces_mat or {}).get(nm, mat)
            mats.append(m)
            uvs.append(self._uv_box(P, n, m, off, uv_rot90, uv_scale))
        faces = kept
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
        used = sorted({i for f in faces for i in f})
        remap = {}
        for i in used:
            remap[i] = len(self.V)
            self.V.append(R @ final[i] + T)
        for f, uv, m in zip(faces, uvs, mats):
            self.F.append((tuple(remap[i] for i in f), m, uv, tn))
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
                if cap_card:
                    cm = sheet_mat(cm, cap_card)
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
            mat = sheet_mat(mat, card)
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

    def lathe(self, center, profile, mat, sides=12, tint=None, uv='cylY', wonk=0.0, close_top=False, close_bottom=False, top_mat=None, squash=1.0,
              phase=0.0):
        """revolve [(r, y), ...] (bottom to top) round the Y axis at `center`. Blocky style: sides=8 with
        phase=22.5 is an octagon with flat faces square to the axes (r = the corner radius);
        uv='cylY90' runs the texture's grain up the sides (staves)"""
        c = Vector(center)
        tex = MATS[mat][0]
        W, H, tpu = TEX[tex]
        off = (self.rng.random(), self.rng.random())
        base = len(self.V)
        n = len(profile)
        for (r, y) in profile:
            for s in range(sides):
                a = 2 * math.pi * s / sides + math.radians(phase)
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
                    uu, vv = (ss + (sides if wrap else 0)) / sides * circ, acc[ii]
                    if uv == 'cylY90':
                        uu, vv = vv, -uu
                    return (uu * tpu / W + off[0], vv * tpu / H + off[1])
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

    # ================================================================== blocky kit (v2: cartoony, voxel-flavoured)
    # Square timbers, chunky bevelled blocks, slab shingles, stepped edges. Flat-shaded (give the
    # node smooth_angle=25 so the 45 degree bevels stay crisp facets that catch the light, like the
    # lit edge of a voxel). Cheap on purpose: a beam is a profile swept along a line (verts only at
    # its ends unless segs > 1), faces nobody sees can be dropped (`drop`).
    def mark(self):
        """vertex count now: warp(mark, fn) later bends everything built since (lean, sag, wobble)"""
        return len(self.V)

    def warp(self, start, fn):
        for i in range(start, len(self.V)):
            self.V[i] = fn(self.V[i].copy())
        return self

    def prism(self, p0, p1, prof, mat, up=(0, 1, 0), caps=(True, True), cap_mat=None, cap_card=None, tint=None,
              uv_off=None, wonk=0.0, sag=0.0, segs=1, drop=(), names=None, uv_rot90=False, end_tilt=(0.0, 0.0)):
        """sweep a closed 2D profile [(y, z)...] (local y = `up`, local z = out) from p0 to p1.
        drop: side names (see `names`, one per profile edge) left out (hidden faces cost bytes);
        caps: end polygons (cap_card maps an atlas card on them, e.g. a square end grain);
        sag: the middle dips along local -y; end_tilt: shear each end along the axis by y (mitre)."""
        A, Bv = Vector(p0), Vector(p1)
        ax = Bv - A
        L = ax.length
        X = ax / L
        Y = Vector(up) - X * X.dot(Vector(up))
        if Y.length < 1e-6:
            Y = Vector((0, 0, 1)) - X * X.z
        Y.normalize()
        Z = X.cross(Y)
        P2 = [Vector((0, a, b)) for (a, b) in prof]
        # counter-clockwise seen from +X (local y right, z up in the y-z plane): outward = (ez, -ey)
        area = sum(P2[i].y * P2[(i + 1) % len(P2)].z - P2[(i + 1) % len(P2)].y * P2[i].z for i in range(len(P2)))
        order = list(range(len(P2)))
        if area < 0:
            order = order[::-1]
            if names:
                names = [names[(i - 1) % len(names)] for i in order]  # edge k = (order[k], order[k+1])
        prof2 = [P2[i] for i in order]
        n = len(prof2)
        ts = [L * k / segs for k in range(segs + 1)]
        base = len(self.V)
        loc = []
        R = Matrix((X, Y, Z)).transposed()  # local -> world
        for ti, t in enumerate(ts):
            for k, p in enumerate(prof2):
                q = Vector((t, p.y, p.z))
                if ti == 0 and end_tilt[0]:
                    q.x += end_tilt[0] * p.y
                if ti == segs and end_tilt[1]:
                    q.x += end_tilt[1] * p.y
                if sag:
                    u = t / L
                    q.y -= sag * 4 * u * (1 - u)
                if wonk:
                    q += self.jit(wonk)
                loc.append(q)
                self.V.append(A + R @ q)
        tn = tint if tint is not None else self.tint()
        off = uv_off if uv_off is not None else (self.rng.random(), self.rng.random())
        vi = lambda ti, k: base + ti * n + (k % n)
        for k in range(n):
            nm = names[k] if names else k
            if nm in drop:
                continue
            for ti in range(segs):
                f = (vi(ti, k), vi(ti + 1, k), vi(ti + 1, k + 1), vi(ti, k + 1))
                Pl = [loc[i - base] for i in f]
                nrm = (Pl[1] - Pl[0]).cross(Pl[2] - Pl[0])
                e = prof2[(k + 1) % n] - prof2[k]
                out = Vector((0, e.z, -e.y))
                if nrm.dot(out) < 0:
                    f = f[::-1]
                    Pl = Pl[::-1]
                if nrm.length < 1e-12:
                    continue
                self.F.append((f, mat, self._uv_box(Pl, Vector((0, out.y, out.z)).normalized(), mat, off, uv_rot90), tn))
        for end, on in ((0, caps[0]), (segs, caps[1])):
            if not on:
                continue
            ring = [vi(end, k) for k in range(n)]
            if end == segs:
                ring = ring
            else:
                ring = ring[::-1]
            Pl = [loc[i - base] for i in ring]
            m = cap_mat or mat
            if cap_card:
                m = sheet_mat(m, cap_card)
                u0, v0, u1, v1 = card_rect(cap_card)
                ys = [p.y for p in prof2]
                zs = [p.z for p in prof2]
                y0, y1, z0, z1 = min(ys), max(ys), min(zs), max(zs)
                uvs = []
                for p in Pl:
                    fy = (p.y - y0) / max(1e-6, y1 - y0)
                    fz = (p.z - z0) / max(1e-6, z1 - z0)
                    uu = fz if end == segs else 1 - fz
                    uvs.append((u0 + (u1 - u0) * uu, v0 + (v1 - v0) * fy))
            else:
                uvs = self._uv_box(Pl, Vector((1 if end else -1, 0, 0)), m, off)
            self.F.append((tuple(ring), m, uvs, tn))
        return self

    @staticmethod
    def chamfer_rect(w, h, bev, cy=0.0, cz=0.0, square=()):
        """profile of a w (local z) x h (local y) rectangle with 45 degree bevelled corners, and the
        names of its sides: bottom, fbev_lo, front, fbev_hi, top, bbev_hi, back, bbev_lo.
        square: corners (bevel names) left square, e.g. next to a face that is dropped anyway"""
        hw, hh = w / 2, h / 2
        b = min(bev, hw * 0.45, hh * 0.45)
        if b <= 0.002:
            pts = [(cy - hh, cz - hw), (cy - hh, cz + hw), (cy + hh, cz + hw), (cy + hh, cz - hw)]
            return pts, ['bottom', 'front', 'top', 'back']
        # corners in order: (bottom/front) fbev_lo, (front/top) fbev_hi, (top/back) bbev_hi, (back/bottom) bbev_lo
        corners = [('fbev_lo', (cy - hh, cz + hw), (0, -1), (1, 0)), ('fbev_hi', (cy + hh, cz + hw), (-1, 0), (0, -1)),
                   ('bbev_hi', (cy + hh, cz - hw), (0, 1), (-1, 0)), ('bbev_lo', (cy - hh, cz - hw), (1, 0), (0, 1))]
        sides = ['front', 'top', 'back', 'bottom']  # the side after each corner
        pts, names = [], []
        for (nm, (py, pz), d_in, d_out), side in zip(corners, sides):
            if nm in square:
                pts.append((py, pz))
                names.append(side)
            else:
                pts.append((py + d_in[0] * b, pz + d_in[1] * b))
                names.append(nm)
                pts.append((py + d_out[0] * b, pz + d_out[1] * b))
                names.append(side)
        # rotate so the list starts with the bottom face like before (names[i] = edge pts[i] -> pts[i+1])
        k = names.index('bottom')
        pts = pts[k + 1:] + pts[:k + 1]
        names = names[k + 1:] + names[:k + 1]
        return pts, names

    def beam(self, p0, p1, w, h=None, mat='logs', bev=0.03, up=(0, 1, 0), ends=None, end_mat='logend', drop=(),
             tint=None, wonk=0.004, sag=0.0, segs=1, uv_off=None, caps=(True, True), uv_rot90=False, keep_bev=()):
        """a square-section timber / block from p0 to p1: w across (local z), h tall (local y, along `up`),
        bevelled long edges. ends: an atlas card for the end grain ('logend_sq_a'), else plain caps.
        drop: 'back', 'bottom', 'top', 'front' (+ their bevels: 'bbev_hi'...) to leave hidden faces out;
        a bevel next to a dropped face becomes a square corner unless named in keep_bev (stacked logs
        keep 'fbev_lo' for the groove)."""
        h = w if h is None else h
        dd = set(drop)
        adj = {'fbev_lo': ('front', 'bottom'), 'fbev_hi': ('front', 'top'), 'bbev_hi': ('back', 'top'), 'bbev_lo': ('back', 'bottom')}
        square = [k for k, (fa, fb) in adj.items() if (fa in dd or fb in dd) and k not in keep_bev]
        prof, names = self.chamfer_rect(w, h, bev, square=square)
        return self.prism(p0, p1, prof, mat, up=up, caps=caps, cap_mat=end_mat if ends else None, cap_card=ends,
                          tint=tint, uv_off=uv_off, wonk=wonk, sag=sag, segs=segs, drop=dd, names=names, uv_rot90=uv_rot90)

    BLK_MAP = {  # world side -> beam profile side / cap index, per sweep axis
        'x': {'py': 'top', 'ny': 'bottom', 'pz': 'front', 'nz': 'back', 'nx': 0, 'px': 1},
        'z': {'py': 'top', 'ny': 'bottom', 'px': 'front', 'nx': 'back', 'pz': 0, 'nz': 1},
        'y': {'nz': 'top', 'pz': 'bottom', 'nx': 'front', 'px': 'back', 'ny': 0, 'py': 1},
    }

    def blk(self, center, size, mat, bev=0.03, axis=None, rot=None, drop=(), tint=None, wonk=0.004, sag=0.0, segs=1,
            ends=None, end_mat='logend', uv_off=None, uv_rot90=False, lean=(0.0, 0.0)):
        """a chunky block, bevelled along its longest axis (or `axis` 'x' | 'y' | 'z'); rot = Euler
        degrees about its centre; lean = (dx, dz) shift of the top (a cartoon lean);
        drop = world sides left out: 'px' 'nx' 'py' 'ny' 'pz' 'nz' (before rot)"""
        sx, sy, sz = size
        if axis is None:
            axis = 'x' if sx >= sz and sx >= sy * 0.8 else ('z' if sz >= sy * 0.8 else 'y')
        mp = self.BLK_MAP[axis]
        pd = [mp[d] for d in drop if isinstance(mp.get(d), str)]
        # a bevel goes too when both faces either side of it are dropped
        for bv, (fa, fb) in (('fbev_lo', ('front', 'bottom')), ('fbev_hi', ('front', 'top')),
                             ('bbev_hi', ('back', 'top')), ('bbev_lo', ('back', 'bottom'))):
            if fa in pd and fb in pd:
                pd.append(bv)
        caps = tuple(not any(mp.get(d) == i for d in drop) for i in (0, 1))
        c = Vector(center)
        mk = self.mark()
        kw = dict(bev=bev, drop=pd, tint=tint, wonk=wonk, sag=sag, segs=segs, ends=ends, end_mat=end_mat, uv_off=uv_off,
                  uv_rot90=uv_rot90, caps=caps)
        if axis == 'x':
            self.beam(c - Vector((sx / 2, 0, 0)), c + Vector((sx / 2, 0, 0)), sz, sy, mat, up=(0, 1, 0), **kw)
        elif axis == 'z':
            self.beam(c + Vector((0, 0, sz / 2)), c - Vector((0, 0, sz / 2)), sx, sy, mat, up=(0, 1, 0), **kw)
        else:
            self.beam(c - Vector((0, sy / 2, 0)), c + Vector((0, sy / 2, 0)), sx, sz, mat, up=(0, 0, -1), **kw)
        if rot is not None or tuple(lean) != (0.0, 0.0):
            Rm = rot_matrix(rot)
            y0 = c.y - sy / 2

            def f(p):
                t = (p.y - y0) / max(1e-6, sy)
                q = p.copy()
                q.x += lean[0] * t
                q.z += lean[1] * t
                return Rm @ (q - c) + c
            self.warp(mk, f)
        return self

    def box(self, center, size, mat, rot=None, drop=(), tint=None, wonk=0.0, uv_off=None, uv_rot90=False):
        """a plain sharp box (24 exported verts, fewer with `drop`): 'px' 'nx' 'py' 'ny' 'pz' 'nz'"""
        return self.rbox(center, size, mat, r=0.0, rot=rot, tint=tint, wonk=wonk, uv_off=uv_off, uv_rot90=uv_rot90, skip=drop)

    def steps(self, center, size, n, mat, axis='x', bev=0.025, inset=None, tint=None, wonk=0.004):
        """a stepped (stacked, shrinking) block: n layers, each inset from the one below (a voxel pyramid,
        a chimney cap, a lamp base)"""
        sx, sy, sz = size
        inset = inset if inset is not None else min(sx, sz) * 0.12
        h = sy / n
        for i in range(n):
            self.blk((center[0], center[1] - sy / 2 + h * (i + 0.5), center[2]), (sx - 2 * inset * i, h, sz - 2 * inset * i), mat,
                     bev=bev, axis=axis, tint=tint if tint is not None else self.tint(0.04), wonk=wonk)
        return self

    def lantern(self, center, s=0.16, frame='iron', glow_geo=None, glow='lamp', hang=True):
        """a boxy lantern: stepped cap, square glow box behind four corner posts, a base plate.
        glow_geo: the Geo that takes the unlit glow box (the model's 'glow' node)"""
        x, y, z = center
        gg = glow_geo or self
        gg.box((x, y, z), (s * 0.7, s * 0.8, s * 0.7), glow, drop=('py', 'ny'))
        for dx in (-1, 1):  # two frame bars across the front and the sides
            self.box((x + dx * s * 0.36, y, z + s * 0.36), (s * 0.12, s * 0.84, s * 0.12), frame, drop=('py', 'ny'))
        self.blk((x, y - s * 0.47, z), (s * 0.92, s * 0.14, s * 0.92), frame, bev=s * 0.04, drop=('ny',))
        self.blk((x, y + s * 0.48, z), (s * 0.98, s * 0.14, s * 0.98), frame, bev=s * 0.04)
        self.blk((x, y + s * 0.6, z), (s * 0.6, s * 0.12, s * 0.6), frame, bev=s * 0.03, drop=('ny',))
        if hang:
            self.box((x, y + s * 0.72, z), (s * 0.12, s * 0.14, s * 0.12), frame)
        return self


# ====================================================================== model + export
SKIN_IDS = ('classic', 'forest', 'berry')  # src/world/skins.js SKINS
LIFE_VERBS = ('sway', 'flap', 'bob', 'spin', 'tick', 'blink', 'flicker', 'steam', 'smoke', 'drip')  # painted.js LIFE_DEF


def node_tags(name):
    """[v34 skins] (base, [skins] or None, variant or -1) of a node name (painted.js parseNode)"""
    raw = name[1:] if name.startswith('@') else name
    head = raw.split('@')[0].split(':')[0]
    skins, v = None, -1
    while True:
        m = re.search(r'~(?:v(\d+)|s([a-z0-9+]+))$', head)
        if not m:
            break
        if m.group(1) is not None:
            v = int(m.group(1))
        else:
            skins = m.group(2).split('+')
        head = head[:m.start()]
    return head, skins, v


def skin_nodes(names, skin='classic', var=0):
    """[v34 skins] the node names that show for `skin` and seed variant index `var` (painted.js pickNodes rules)"""
    tags = {n: node_tags(n) for n in names}
    groups = {}
    for n, (b0, sk, v) in tags.items():
        groups.setdefault(('@' if n.startswith('@') else '') + b0, []).append(n)
    out = set()
    for g in groups.values():
        keep = g
        if any(tags[n][1] for n in g):
            mine = [n for n in g if tags[n][1] and skin in tags[n][1]]
            keep = mine or [n for n in g if not tags[n][1]]
        vs = sorted({tags[n][2] for n in keep if tags[n][2] >= 0})
        pick = vs[var % len(vs)] if vs else -1
        out.update(n for n in keep if tags[n][2] < 0 or tags[n][2] == pick)
    return out


def check_node_name(name):
    """[v34 skins] node name grammar (STYLE.md "Skins", "Ambient life"):
    [@]<base>[~s<skin>[+<skin>]][~v<k>][:k=v...][@<verb>[:k=v...]]... ; Blender keeps 63 bytes of a name"""
    if len(name.encode()) > 63:
        raise SystemExit(f'[pt] node name over 63 bytes (Blender cuts it): {name}')
    raw = name[1:] if name.startswith('@') else name
    head, *verbs = raw.split('@')
    for m in re.finditer(r'~s([a-z0-9+]+)', head):
        for k in m.group(1).split('+'):
            if k not in SKIN_IDS:
                print(f'[pt] WARNING: {name}: unknown skin {k!r} (src/world/skins.js)')
    for v in verbs:
        verb = v.split(':')[0]
        if verb not in LIFE_VERBS:
            print(f'[pt] WARNING: {name}: unknown life verb @{verb} ({", ".join(LIFE_VERBS)})')


class Model:
    def __init__(self, name, seed=1):
        self.name = name
        self.rng = random.Random(seed)
        self.objs = {}
        self.anchors = {}
        self.order = []

    def obj(self, name, pivot=(0, 0, 0), **kw):
        if name not in self.objs:
            check_node_name(name)  # [v34 skins]
            self.objs[name] = Geo(self, name, pivot, **kw)
            self.order.append(name)
        return self.objs[name]

    def anchor(self, name, pos):
        check_node_name('@' + name)  # [v34 skins]
        self.anchors[name] = Vector(pos)

    def skin(self, skin, retex=None, tint=None):
        """[v34 skins] per-skin material swaps for the whole model (asset.extras.paintskins, painted.js): retex
        {tex: other_tex} swaps a texture, tint {tex: 0xRRGGBB} multiplies its colour, on every mesh using it"""
        if not hasattr(self, 'skins'):
            self.skins = {}
        e = self.skins.setdefault(skin, {})
        if retex:
            e.setdefault('retex', {}).update(retex)
        if tint:
            e.setdefault('tint', {}).update({k: int(v) for k, v in tint.items()})
        return self

    # -------------------------------------------------------------- vertex colours: AO + painted light
    def bake_colors(self, ao_dist=0.55, ao_rays=28, ao_strength=0.55, base_dark=0.86, base_h=0.45, top_light=0.07, ground=True,
                    ao_min=0.04, ao_floor=0.62):
        # [v34 skins] one occluder set per skin: only the nodes that show together shade each other (a skin's own
        # nodes + the shared ones, seed variant 0 of each '~v' set), so stacked skin / variant copies never darken
        # one another
        tags = {g.name: node_tags(g.name) for g in self.objs.values()}
        skinned = {}
        for (b0, sk, v) in tags.values():
            if sk:
                skinned.setdefault(b0, set()).update(sk)

        def shows(name, skin):
            b0, sk, v = tags[name]
            if v > 0:
                return False
            if sk:
                return skin in sk
            return not (b0 in skinned and skin in skinned[b0])

        bvhs = {}

        def bvh_of(skin):
            if skin in bvhs:
                return bvhs[skin]
            allV, allF = [], []
            for g in self.objs.values():
                if not shows(g.name, skin):
                    continue
                b = len(allV)
                allV.extend(g.V)
                for (f, mat, uv, tn) in g.F:
                    if MATS[mat][1] not in NO_OCCLUDE:
                        allF.append(tuple(b + i for i in f))
            if ground:
                b = len(allV)
                allV.extend([Vector((-40, -0.002, -40)), Vector((40, -0.002, -40)), Vector((40, -0.002, 40)), Vector((-40, -0.002, 40))])
                allF.append((b, b + 3, b + 2, b + 1))
            bvhs[skin] = BVHTree.FromPolygons(allV, allF, all_triangles=False)
            return bvhs[skin]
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
            sk = tags[g.name][1]
            bvh = bvh_of(sk[0] if sk else 'classic')  # [v34 skins]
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

    def export(self, path, blend=None, budget_kb=None):
        """bake, build, export the GLB, quantize + gzip it -> <path>.gz (the shipped file). budget_kb:
        the STYLE.md size budget of the .glb.gz (prop 15, facility 40, big building 120): over it, a
        loud warning (PT_STRICT=1 makes it an error)."""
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
        if os.environ.get('PT_PREVIEW'):  # [v34 skins] PT_SKIN=forest previews one skin (seed variant 0)
            keep = skin_nodes([o.name for o in self.bobjs], os.environ.get('PT_SKIN', 'classic'), int(os.environ.get('PT_VAR', '0')))
            for o in self.bobjs:
                o.hide_render = o.name not in keep
            sk = (getattr(self, 'skins', None) or {}).get(os.environ.get('PT_SKIN', 'classic'))
            for o in (self.bobjs if sk else []):  # [v34 skins] the M.skin() swaps, as painted.js applies them
                for i, m in enumerate(o.data.materials if o.type == 'MESH' else []):
                    t = m.get('tex', '')
                    nt, tc = sk.get('retex', {}).get(t, t), sk.get('tint', {}).get(t)
                    if m and (nt != t or tc is not None):
                        m2 = bpy.data.materials.new(m.name + '|' + nt)
                        m2['tex'], m2['kind'] = nt, m['kind']
                        setup_nodes(m2, nt, m['kind'], 0xffffff if tc is None else tc)
                        o.data.materials[i] = m2
            render_preview(os.environ['PT_PREVIEW'], [o for o in self.bobjs if o.name in keep], yaw=float(os.environ.get('PT_YAW', '0')))
        raw = os.path.getsize(path)
        nvx = quantize_glb(path, extras={'paintskins': self.skins} if getattr(self, 'skins', None) else None)  # [v34 skins]
        glb = os.path.getsize(path)
        gz = gzip_glb(path)
        nv = sum(len(g.V) for g in self.objs.values())
        nf = sum(len(g.F) for g in self.objs.values())
        print(f'[pt] {os.path.relpath(gz, ROOT)}: {os.path.getsize(gz) / 1024:.1f} KB '
              f'(glb {glb / 1024:.1f} KB, raw {raw / 1024:.0f} KB), {nv} verts -> {nvx} exported, {nf} faces')
        kb = os.path.getsize(gz) / 1024
        if budget_kb and kb > budget_kb:
            msg = f'[pt] OVER BUDGET: {os.path.basename(gz)} is {kb:.1f} KB > {budget_kb} KB (STYLE.md "Size")'
            if os.environ.get('PT_STRICT'):
                raise SystemExit(msg)
            print(msg)
        return gz


def model_out(model_id):
    """where a model ships: src/assets/models/<id>.glb (export writes <id>.glb.gz). PT_OUT=<path.glb>
    overrides it; an id starting with '_' (the template) goes to the temp dir, never into the game."""
    if os.environ.get('PT_OUT'):
        return os.environ['PT_OUT']
    if model_id.startswith('_'):
        import tempfile
        return os.path.join(tempfile.gettempdir(), 'pt_' + model_id.strip('_') + '.glb')
    return os.path.join(ROOT, 'src', 'assets', 'models', model_id + '.glb')


def meshopt_glb(path):
    """[v34 skins] lossless EXT_meshopt_compression on the quantized GLB (lib/meshopt_glb.mjs, node): about
    30% smaller once gzipped, byte-exact after decoding (STYLE.md "Size"). PT_NO_MESHOPT=1 skips it."""
    import subprocess
    if os.environ.get('PT_NO_MESHOPT'):
        return False
    tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meshopt_glb.mjs')
    try:
        subprocess.run(['node', tool, path], check=True, capture_output=True, timeout=120)
        return True
    except Exception as e:  # no node: the plain GLB still works (painted.js decodes either)
        print(f'[pt] meshopt skipped ({e}); shipping the plain quantized GLB')
        return False


def gzip_glb(path):
    """<id>.glb -> <id>.glb.gz (the shipped file: about 2.3x smaller; painted.js inflates it with
    DecompressionStream). PT_KEEP_GLB=1 keeps the plain .glb next to it for inspection (not shipped:
    delete it before a build, painted.js would load both)."""
    import gzip
    meshopt_glb(path)  # [v34 skins]
    data = open(path, 'rb').read()
    gz = path + '.gz'
    with open(gz, 'wb') as f:
        f.write(gzip.compress(data, 9, mtime=0))
    if not os.environ.get('PT_KEEP_GLB'):
        os.remove(path)
    return gz


def render_preview(out, objs, size=(560, 420), pitch=44.0, yaw=0.0, samples=12):
    """a quick Cycles still from the game's camera angle (orthographic, pitch 44 deg), sun from the
    top left, on a grass ground: PT_PREVIEW=/path/x.png <bvenv python> tools/blender/<model>.py"""
    import bmesh  # noqa: F401
    sc = bpy.context.scene
    meshes = [o for o in objs if o.type == 'MESH']
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in meshes:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
            hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    Rc = Euler((math.radians(90 - pitch), 0, math.radians(yaw))).to_matrix()
    rx, uy = Rc @ Vector((1, 0, 0)), Rc @ Vector((0, 1, 0))
    corners = [Vector((a, b, c)) for a in (lo.x, hi.x) for b in (lo.y, hi.y) for c in (lo.z, hi.z)]
    us = [p.dot(rx) for p in corners]
    vs = [p.dot(uy) for p in corners]
    ctr = rx * ((min(us) + max(us)) / 2) + uy * ((min(vs) + max(vs)) / 2)
    ctr += (Rc @ Vector((0, 0, -1))) * (((lo + hi) / 2).dot(Rc @ Vector((0, 0, -1))))
    ext = max((max(us) - min(us)), (max(vs) - min(vs)) * size[0] / size[1]) / 1.12
    gm = bpy.data.meshes.new('pv_ground')
    gm.from_pydata([(-30, -30, -0.001), (30, -30, -0.001), (30, 30, -0.001), (-30, 30, -0.001)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new('pv_ground', gm)
    gmat = bpy.data.materials.new('pv_grass')
    gmat.use_nodes = True
    gmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.16, 0.3, 0.08, 1)
    gmat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1
    gm.materials.append(gmat)
    sc.collection.objects.link(g)
    cam_d = bpy.data.cameras.new('pv_cam')
    cam_d.type = 'ORTHO'
    cam_d.ortho_scale = ext * 1.25
    cam = bpy.data.objects.new('pv_cam', cam_d)
    cam.rotation_euler = (math.radians(90 - pitch), 0, math.radians(yaw))
    d = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
    cam.rotation_euler = (math.radians(90 - pitch), 0, math.radians(yaw))
    cam.location = ctr - (Euler((math.radians(90 - pitch), 0, math.radians(yaw))).to_matrix() @ Vector((0, 0, -1))) * 30
    sc.collection.objects.link(cam)
    sc.camera = cam
    sun_d = bpy.data.lights.new('pv_sun', 'SUN')
    sun_d.energy = 3.2
    sun_d.angle = math.radians(2)
    sun = bpy.data.objects.new('pv_sun', sun_d)
    sun.rotation_euler = (math.radians(40), math.radians(-28), math.radians(-30))
    sc.collection.objects.link(sun)
    if sc.world is None:
        sc.world = bpy.data.worlds.new('pv_world')
    sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.62, 0.75, 1)
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    try:
        sc.cycles.use_denoising = False
    except Exception:
        pass
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    for o in (g, cam, sun):
        bpy.data.objects.remove(o, do_unlink=True)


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
def quantize_glb(path, extras=None):
    """Rewrite a Blender GLB compactly: positions int16 (node scale = POS_STEP), normals int8,
    UVs int16 (step in asset.extras.paintq.uv), colours ubyte (display / COL_MAX), duplicate
    vertices merged. src/world/painted.js turns it all back into float attributes on load.
    extras: more asset.extras ([v34 skins] 'paintskins': per-skin retex / tint, Model.skins)"""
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
        # one vertex set per mesh (the primitives index into it): fewer accessors, a smaller header.
        # No normals are stored: painted.js recomputes them (faces are flat-shaded; a vertex only
        # merges with another of the same normal, so the recomputed normals match Blender's)
        P_, U_, C_, I_ = [], [], [], []
        base = 0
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
            P_.append(pos[keep]); U_.append(uv[keep]); C_.append(col[keep]); I_.append(idx + base)
            base += len(keep)
        total += base
        pos, uv, col = np.concatenate(P_), np.concatenate(U_), np.concatenate(C_)
        na = {'POSITION': put(pos, 5122, 'VEC3', stride=8, minmax=True),
              'TEXCOORD_0': put(uv, 5122, 'VEC2'),
              'COLOR_0': put(np.concatenate([col, np.full((len(col), 1), 255, np.uint8)], axis=1), 5121, 'VEC4', normalized=True)}
        ict, idt = (5123, np.uint16) if base < 65536 else (5125, np.uint32)
        allidx = np.concatenate(I_).astype(idt)
        while len(out) % 4:
            out.append(0)
        vo = len(out)
        out.extend(allidx.tobytes())
        views.append({'buffer': 0, 'byteOffset': vo, 'byteLength': allidx.nbytes})
        iv = len(views) - 1
        off = 0
        for p, ii in zip(m['primitives'], I_):
            accs.append({'bufferView': iv, 'byteOffset': off * allidx.itemsize, 'componentType': ict, 'count': len(ii), 'type': 'SCALAR'})
            p['indices'] = len(accs) - 1
            p['attributes'] = dict(na)
            off += len(ii)
        m.pop('name', None)
    for v in views:
        v.pop('target', None)
    J['accessors'], J['bufferViews'] = accs, views
    for n in J['nodes']:
        if 'mesh' in n:
            n['scale'] = [POS_STEP] * 3
    for m in J.get('materials', []):
        ex = m.get('extras', {})
        J['materials'][J['materials'].index(m)] = {'extras': ex}
    J['asset'].pop('generator', None)
    J['scenes'] = [{'nodes': J['scenes'][J.get('scene', 0)]['nodes']}]
    J['asset'].setdefault('extras', {})['paintq'] = {'pos': POS_STEP, 'uv': uv_step, 'col': COL_MAX}
    if extras:  # [v34 skins]
        J['asset']['extras'].update(extras)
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
