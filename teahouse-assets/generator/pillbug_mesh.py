"""Real 3D models of the pill bug toys: every component of the sculpt
(pillbug_designs.py) is sampled on a fine grid in its own node's frame and
turned into a mesh by marching cubes, then

  - faces that stay buried inside a neighbouring plate in every pose (the
    plates overlap like shingles) are dropped,
  - the mesh is lightly decimated (quadric error),
  - normals come straight from the distance field (smooth, exact),
  - vertex colours come from the design's paint (col3d),

and the toy is written as a glTF binary with one node per plate, head, leg
and antenna, so it is articulated: the 'roll_up' animation curls it into a
ball (plus 'walk' and 'idle' clips). Walking the loaf is longer and squarer
than the ball it rolls into, so every band's mesh carries one morph target,
its rolled-up shape (the walking vertices pulled onto the rolled-up
sculpt), which the 'roll_up' clip blends in as the bands close. The ball
pose is also written as a static model of its own.

    build_toy(name, out_dir)"""
import json
import math
import os
import struct
import numpy as np
from skimage.measure import marching_cubes
import fast_simplification
import pillbug_sdf as S
import pillbug_model as PM
from pillbug_physics import HZ as PH_HZ
import pillbug_designs as D

UNIT = 0.034           # metres per model unit: the toy is ~6 cm long


# ---------------------------------------------------------------- meshing one component
def _field(design, comp, T, P):
    d, c, p = S.eval_points(T, P)
    if hasattr(design, 'disp'):
        near = np.abs(d) < 0.06                 # carving only matters near the surface
        if near.any():
            disp = design.disp(comp, P[near])
            if disp is not None:
                d[near] = d[near] + disp
    return d


def mesh_comp(design, comp, step=None, others=None):
    """-> verts (node frame), faces, normals, colours (0..1)."""
    step = step or comp.step
    T = S.compile_model([comp], {}, local=True)
    lo, hi = comp.aabb()
    lo = lo - 3 * step - 0.03
    hi = hi + 3 * step + 0.03
    n = np.ceil((hi - lo) / step).astype(int) + 1
    xs = [lo[i] + np.arange(n[i]) * step for i in range(3)]
    G = np.stack(np.meshgrid(*xs, indexing='ij'), -1).reshape(-1, 3)
    d = _field(design, comp, T, G).reshape(n)
    if d.min() > 0:
        return None
    v, f, _, _ = marching_cubes(d.astype(np.float32), 0.0, spacing=(step, step, step))
    v = v + lo
    f = f.copy()                               # skimage winds them outward for a negative-inside field
    return dict(v=v, f=f, T=T)


def _normals(design, comp, T, v, eps=0.0015):
    g = np.zeros_like(v)
    for i in range(3):
        e = np.zeros(3)
        e[i] = eps
        g[:, i] = _field(design, comp, T, v + e) - _field(design, comp, T, v - e)
    return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-12)


def _project(design, comp, T, v, iters=2):
    """Pull vertices back onto the surface after decimation."""
    for _ in range(iters):
        d = _field(design, comp, T, v)
        nrm = _normals(design, comp, T, v)
        v = v - nrm * d[:, None]
    return v


def finish(design, comp, m, target, hidden=None):
    v, f, T = m['v'], m['f'], m['T']
    if hidden is not None:
        f = f[~hidden(comp, v, f)]
        used = np.unique(f)
        remap = -np.ones(len(v), np.int64)
        remap[used] = np.arange(len(used))
        v, f = v[used], remap[f]
    if len(f) == 0:
        return None
    keep_ratio = target / max(1, len(v))
    if keep_ratio < 0.95 and len(f) > 400:
        v, f = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), 1 - keep_ratio, agg=5)
        v = v.astype(np.float64)
        f = f.astype(np.int64)
        v = _project(design, comp, T, v, 1)
    nrm = _normals(design, comp, T, v)
    col = np.clip(design.col3d(comp, v, nrm), 0, 1)
    # a soft cavity tint from the field itself: darker in the grooves and seams
    occ = np.zeros(len(v))
    for s_, hd in enumerate((0.02, 0.045, 0.08)):
        ds = _field(design, comp, T, v + nrm * hd)
        occ += np.clip(hd - ds, 0, None) / hd / (s_ + 1)
    col = col * (1 - 0.35 * np.clip(occ, 0, 1))[:, None]
    return dict(v=v, f=f, n=nrm, c=col)


# ---------------------------------------------------------------- which faces are always buried
def make_hidden(design, comps, poses=(0.0, 0.25, 0.5, 0.75, 1.0)):
    """A test for faces buried inside another plate's shell in the walking,
    half-curled and rolled poses alike (so no pose can show them)."""
    cs = comps
    worlds = []
    for c in poses:
        nodes = PM.body_nodes(design, PM.Pose(curl=c))
        worlds.append((nodes, cs))
    plate_nodes = set(design.body.names)

    def hidden(comp, v, f):
        if comp.node not in plate_nodes:
            return np.zeros(len(f), bool)
        ctr = v[f].mean(1)
        buried = np.ones(len(f), bool)
        for nodes, cs in worlds:
            others = [c for c in cs if c.node in plate_nodes and c.node != comp.node and c.mat != 'glow']
            T = S.compile_model(others, nodes)
            W = nodes[comp.node]
            P = ctr @ W[:3, :3].T + W[:3, 3]
            d, _, _ = S.eval_points(T, P)
            buried &= d < -0.012
            if not buried.any():
                break
        return buried
    return hidden


# ---------------------------------------------------------------- the toy as meshes per node
DETAIL = {'shell': 0.0065, 'belly': 0.009, 'leg': 0.006, 'ant': 0.0045, 'eye': 0.006}


def toy_meshes(design, curl=0.0, hidden=True, step_scale=1.0, poses=None):
    comps = design.build(curl)
    hid = make_hidden(design, comps, poses or (0.0, 0.25, 0.5, 0.75, 1.0)) if hidden else None
    out = []
    for c in comps:
        step = c.step * step_scale
        if c.name.endswith('_shell') or c.mat == 'belly':
            step = max(step, 0.0085)
        elif c.mat == 'eye':
            step = max(step, 0.0055)
        m = mesh_comp(design, c, step)
        if m is None:
            continue
        r = finish(design, c, m, target_verts(c), hid)
        if r is None:
            continue
        r['comp'] = c
        out.append(r)
    return out


def target_verts(c):
    """How many vertices each kind of piece gets (the whole toy lands near 45k)."""
    if c.name.endswith('_shell'):
        return 3600 if c.node == 't1' else 2900
    if c.mat == 'eye':
        return 1400
    if c.mat == 'belly' or c.name == 'hub':
        return 380
    if c.name == 'head':
        return 1400
    if c.name == 'telson':
        return 700
    if c.mat == 'leg':
        return 130 if c.name.startswith('leg_') else 230
    if c.mat == 'ant':
        return 460
    if c.name == 'chain':
        return 2000
    if c.mat == 'root':
        return 900
    n = sum(1 for p in c.prims if p[1] != 1)
    return int(min(4000, 100 + 60 * n))


# ---------------------------------------------------------------- glTF binary writer
HIER = None


def hierarchy(design):
    par = {}
    for nm in design.body.names:
        par[nm] = None
    par['head'] = None
    for s in ('l', 'r'):
        par[f'ant_{s}'] = 'head'
        par[f'antf_{s}'] = f'ant_{s}'
    for j in range(7):
        for s in (0, 1):
            par[f'leg_{j * 2 + s}'] = design.body.names[j]
            par[f'legd_{j * 2 + s}'] = f'leg_{j * 2 + s}'
    return par


def _quat(Rm):
    m = Rm
    tr = m[0, 0] + m[1, 1] + m[2, 2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        w, x, y, z = 0.25 * s, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        w, x, y, z = (m[2, 1] - m[1, 2]) / s, 0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        w, x, y, z = (m[0, 2] - m[2, 0]) / s, (m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        w, x, y, z = (m[1, 0] - m[0, 1]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s
    q = np.array((x, y, z, w))
    return q / np.linalg.norm(q)


def local_trs(design, nodes):
    """World node transforms -> each node's (t, q) relative to its parent."""
    par = hierarchy(design)
    out = {}
    for nm, W in nodes.items():
        p = par.get(nm)
        M = W if p is None else S.inv_rigid(nodes[p]) @ W
        out[nm] = (M[:3, 3].copy(), _quat(M[:3, :3]))
    return out


class GLB:
    def __init__(self):
        self.bin = bytearray()
        self.views, self.accs = [], []
        self.g = dict(asset=dict(version='2.0', generator='teahouse pillbugs.py'), scene=0, scenes=[dict(nodes=[])],
                      nodes=[], meshes=[], materials=[], bufferViews=self.views, accessors=self.accs, buffers=[])

    def _view(self, data, target=None):
        while len(self.bin) % 4:
            self.bin += b'\0'
        off = len(self.bin)
        self.bin += data
        v = dict(buffer=0, byteOffset=off, byteLength=len(data))
        if target:
            v['target'] = target
        self.views.append(v)
        return len(self.views) - 1

    def acc(self, arr, ctype, typ, target=None, normalized=False, minmax=False):
        arr = np.ascontiguousarray(arr)
        bv = self._view(arr.tobytes(), target)
        a = dict(bufferView=bv, componentType=ctype, count=int(arr.shape[0]), type=typ)
        if normalized:
            a['normalized'] = True
        if minmax:
            a['min'] = [float(x) for x in arr.min(0)]
            a['max'] = [float(x) for x in arr.max(0)]
        self.accs.append(a)
        return len(self.accs) - 1

    def material(self, name, M):
        mat = dict(name=name, pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1],
                                                        metallicFactor=float(M.get('metal', 0.0)),
                                                        roughnessFactor=float(M.get('rough', 0.6))))
        if 'emit' in M:
            mat['emissiveFactor'] = [float(x) for x in M['emit']]
            if M.get('emit_k', 1.0) != 1.0:
                mat.setdefault('extensions', {})['KHR_materials_emissive_strength'] = dict(
                    emissiveStrength=float(M['emit_k']))
                self.g.setdefault('extensionsUsed', [])
                if 'KHR_materials_emissive_strength' not in self.g['extensionsUsed']:
                    self.g['extensionsUsed'].append('KHR_materials_emissive_strength')
        if 'clear' in M:
            mat.setdefault('extensions', {})['KHR_materials_clearcoat'] = dict(clearcoatFactor=float(M['clear']),
                                                                               clearcoatRoughnessFactor=0.03)
            self.g.setdefault('extensionsUsed', [])
            if 'KHR_materials_clearcoat' not in self.g['extensionsUsed']:
                self.g['extensionsUsed'].append('KHR_materials_clearcoat')
        self.g['materials'].append(mat)
        return len(self.g['materials']) - 1

    def _view_strided(self, data, stride, target):
        while len(self.bin) % 4:
            self.bin += b'\0'
        off = len(self.bin)
        self.bin += data
        self.views.append(dict(buffer=0, byteOffset=off, byteLength=len(data), byteStride=stride, target=target))
        return len(self.views) - 1

    def mesh(self, name, prims):
        """prims: list of (v, n, c, f, material index, morph offsets or None). Positions are stored as
        int16 and normals as int8 (KHR_mesh_quantization); returns (mesh index,
        centre, half extent) - the node holding it must apply that scale."""
        allv = np.concatenate([p[0] for p in prims] + [p[0] + p[5] for p in prims if p[5] is not None])
        lo, hi = allv.min(0), allv.max(0)
        ctr = (lo + hi) / 2
        half = max(float((hi - lo).max() / 2), 1e-6)
        ext = self.g.setdefault('extensionsUsed', [])
        if 'KHR_mesh_quantization' not in ext:
            ext.append('KHR_mesh_quantization')
            self.g.setdefault('extensionsRequired', []).append('KHR_mesh_quantization')
        P = []
        for v, n, c, f, mi, dv in prims:
            q = np.clip(np.round((v - ctr) / half * 32767), -32767, 32767).astype(np.int16)
            q4 = np.zeros((len(q), 4), np.int16)
            q4[:, :3] = q
            bv = self._view_strided(q4.tobytes(), 8, 34962)
            self.accs.append(dict(bufferView=bv, componentType=5122, count=len(q), type='VEC3', normalized=True,
                                  min=[int(x) for x in q.min(0)], max=[int(x) for x in q.max(0)]))   # raw stored values
            pa = len(self.accs) - 1
            nq = np.zeros((len(n), 4), np.int8)
            nq[:, :3] = np.clip(np.round(n * 127), -127, 127)
            bv = self._view_strided(nq.tobytes(), 4, 34962)
            self.accs.append(dict(bufferView=bv, componentType=5120, count=len(n), type='VEC3', normalized=True))
            na = len(self.accs) - 1
            lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)     # sRGB -> linear
            col = np.clip(np.round(lin * 255), 0, 255).astype(np.uint8)
            col = np.concatenate([col, np.full((len(col), 1), 255, np.uint8)], 1)
            ca = self.acc(col, 5121, 'VEC4', 34962, normalized=True)
            idx = f.astype(np.uint16 if len(v) < 65536 else np.uint32).reshape(-1)
            ia = self.acc(idx, 5123 if len(v) < 65536 else 5125, 'SCALAR', 34963)
            pr = dict(attributes=dict(POSITION=pa, NORMAL=na, COLOR_0=ca), indices=ia, material=mi)
            if dv is not None:                     # the morph target: offsets in the same quantized space
                qd = np.clip(np.round(dv / half * 32767), -32767, 32767).astype(np.int16)
                qd4 = np.zeros((len(qd), 4), np.int16)
                qd4[:, :3] = qd
                bv = self._view_strided(qd4.tobytes(), 8, 34962)
                self.accs.append(dict(bufferView=bv, componentType=5122, count=len(qd), type='VEC3', normalized=True,
                                      min=[int(x) for x in qd.min(0)], max=[int(x) for x in qd.max(0)]))
                pr['targets'] = [dict(POSITION=len(self.accs) - 1)]
            P.append(pr)
        mesh = dict(name=name, primitives=P)
        if any(p[5] is not None for p in prims):
            mesh['weights'] = [0.0]
            mesh['extras'] = dict(targetNames=['ball'])
        self.g['meshes'].append(mesh)
        return len(self.g['meshes']) - 1, ctr, half

    def node(self, name, t=None, q=None, s=None, mesh=None, children=None):
        n = dict(name=name)
        if t is not None:
            n['translation'] = [float(x) for x in t]
        if q is not None:
            n['rotation'] = [float(x) for x in q]
        if s is not None:
            n['scale'] = [float(x) for x in s]
        if mesh is not None:
            n['mesh'] = mesh
        if children:
            n['children'] = children
        self.g['nodes'].append(n)
        return len(self.g['nodes']) - 1

    def animation(self, name, times, tracks, weights=None):
        """tracks: {node index: (translations (k,3), rotations (k,4))}; weights: {node index: [w per key]}"""
        ta = self.acc(np.asarray(times, np.float32).reshape(-1, 1), 5126, 'SCALAR', minmax=True)
        ch, sm = [], []
        for ni, w in (weights or {}).items():
            sm.append(dict(input=ta, output=self.acc(np.asarray(w, np.float32), 5126, 'SCALAR'), interpolation='LINEAR'))
            ch.append(dict(sampler=len(sm) - 1, target=dict(node=ni, path='weights')))
        for ni, (tr, rq) in tracks.items():
            if tr is not None:
                sm.append(dict(input=ta, output=self.acc(np.asarray(tr, np.float32), 5126, 'VEC3'), interpolation='LINEAR'))
                ch.append(dict(sampler=len(sm) - 1, target=dict(node=ni, path='translation')))
            if rq is not None:
                sm.append(dict(input=ta, output=self.acc(np.asarray(rq, np.float32), 5126, 'VEC4'), interpolation='LINEAR'))
                ch.append(dict(sampler=len(sm) - 1, target=dict(node=ni, path='rotation')))
        self.g.setdefault('animations', []).append(dict(name=name, channels=ch, samplers=sm))

    def write(self, path):
        while len(self.bin) % 4:
            self.bin += b'\0'
        self.g['buffers'] = [dict(byteLength=len(self.bin))]
        js = json.dumps(self.g, separators=(',', ':')).encode()
        while len(js) % 4:
            js += b' '
        total = 12 + 8 + len(js) + 8 + len(self.bin)
        with open(path, 'wb') as fh:
            fh.write(struct.pack('<III', 0x46546C67, 2, total))
            fh.write(struct.pack('<II', len(js), 0x4E4F534A))
            fh.write(js)
            fh.write(struct.pack('<II', len(self.bin), 0x004E4942))
            fh.write(bytes(self.bin))
        return total


def _canon_q(qs):
    """Keep consecutive quaternions in the same hemisphere (smooth slerp)."""
    qs = np.array(qs)
    for i in range(1, len(qs)):
        if np.dot(qs[i], qs[i - 1]) < 0:
            qs[i] = -qs[i]
    return qs


def write_glb(design, meshes, path, pose_curl=0.0, animate=True):
    g = GLB()
    mats = {}
    for mname, M in design.MATS.items():
        mats[mname] = g.material(mname, M)
    by_node = {}
    for m in meshes:
        by_node.setdefault(m['comp'].node, []).append(m)
    nodes0 = PM.body_nodes(design, PM.Pose(curl=pose_curl))
    trs = local_trs(design, nodes0)
    par = hierarchy(design)
    order = list(design.body.names) + ['head', 'ant_l', 'antf_l', 'ant_r', 'antf_r'] + \
        [f'{k}_{i}' for i in range(14) for k in ('leg', 'legd')]
    idx = {}
    morph_nodes = {}
    # meshes first (nodes reference them)
    mesh_of = {}
    for nm in order:
        ms = by_node.get(nm, [])
        if not ms:
            continue
        prims = {}
        for m in ms:                                             # one primitive per material
            prims.setdefault(m['comp'].mat, []).append(m)
        plist = []
        for mat, L in prims.items():
            vs, ns, cs, fs, dvs, off = [], [], [], [], [], 0
            for m in L:
                vs.append(m['v'] * UNIT)
                ns.append(m['n'])
                cs.append(m['c'])
                fs.append(m['f'] + off)
                dvs.append(m.get('dv', np.zeros_like(m['v'])) * UNIT)
                off += len(m['v'])
            morph = nm in design.body.names and any('dv' in m for m in ms)
            plist.append((np.concatenate(vs), np.concatenate(ns), np.concatenate(cs), np.concatenate(fs), mats[mat],
                          np.concatenate(dvs) if morph else None))
        mesh_of[nm] = g.mesh(nm, plist)
    for nm in order:
        t, q = trs[nm]
        kids = None
        if nm in mesh_of:                       # the mesh hangs on a child that undoes the quantization
            mi, ctr, half = mesh_of[nm]
            kids = [g.node(nm + '_mesh', ctr, None, (half, half, half), mesh=mi)]
        idx[nm] = g.node(nm, t * UNIT, q, children=kids)
        if kids and 'weights' in g.g['meshes'][mesh_of[nm][0]]:
            morph_nodes[nm] = kids[0]
    for nm in order:
        p = par.get(nm)
        if p is not None:
            g.g['nodes'][idx[p]].setdefault('children', []).append(idx[nm])
    root = g.node(design.name, children=[idx[nm] for nm in order if par.get(nm) is None])
    g.g['scenes'][0]['nodes'] = [root]
    if animate:
        clips = clip_poses(design)
        for cname, (times, poses) in clips.items():
            tracks = {nm: ([], []) for nm in order}
            for p in poses:
                L = local_trs(design, PM.body_nodes(design, p))
                for nm in order:
                    tracks[nm][0].append(L[nm][0] * UNIT)
                    tracks[nm][1].append(L[nm][1])
            weights = None
            if cname in ('roll_up', 'unroll'):       # the bands' rolled-up shapes blend in as they close
                weights = {mn: [min(1.0, max(0.0, (p.curl - 0.45) / 0.45)) for p in poses] for mn in morph_nodes.values()}
            out_tr = {}
            for nm, (tr, rq) in tracks.items():
                tr = np.array(tr)
                if np.abs(tr - trs[nm][0] * UNIT).max() < 1e-7:      # a joint that only turns: no translation track
                    tr = None
                out_tr[idx[nm]] = (tr, _canon_q(rq))
            g.animation(cname, times, out_tr, weights)
    return g.write(path)


CLIP_FPS = 24


def clip_poses(design):
    """The 3D clips, from the same 120 Hz simulations as the sprites, sampled at 24 fps:
    roll_up (tuck, curl, the plates clacking shut past the ball, a rock), unroll (rock to a
    stop, the plates opening front to back, legs scrabbling, onto its feet), walk (in place:
    the page moves the toy on at WALK_SPEED; stance feet planted), idle, and ko_wiggle (legs
    and antennae only: the page turns the toy over itself)."""
    import pillbug_anims as PA
    fps0, sub0 = PA.FPS, PA.SUB
    PA.FPS, PA.SUB = CLIP_FPS, PH_HZ // CLIP_FPS
    try:
        c = PA.ctx(design)
        k = CLIP_FPS // 12
        out = {}
        for name, frames, loop in (('roll_up', PA.roll_up(c, 10 * k), False), ('unroll', PA.unroll(c, 14 * k), False),
                                   ('walk', PA.walk(c, 8 * k), True), ('idle', PA.idle(c, 1.0, 12 * k), True),
                                   ('ko_wiggle', PA.ko(c, 12 * k), True)):
            poses = [f['pose'] for f in frames]
            if name == 'ko_wiggle':
                poses = [PM.Pose(legs=p.legs, ant=p.ant) for p in poses]
            for p in poses:
                p.squash = 0.0
            if loop:
                poses = poses + [poses[0]]
            out[name] = ([i / CLIP_FPS for i in range(len(poses))], poses)
        return out
    finally:
        PA.FPS, PA.SUB = fps0, sub0


def write_obj(design, meshes, path, curl=0.0):
    nodes = PM.body_nodes(design, PM.Pose(curl=curl))
    base = os.path.splitext(path)[0]
    mtl = os.path.basename(base) + '.mtl'
    lines = [f'# {design.title} pill bug toy - vertex colours as "v x y z r g b", units: metres', f'mtllib {mtl}']
    off = 1
    by_mat = {}
    for m in meshes:
        by_mat.setdefault(m['comp'].mat, []).append(m)
    for mat, L in by_mat.items():
        lines.append(f'o {mat}')
        lines.append(f'usemtl {mat}')
        for m in L:
            W = nodes[m['comp'].node]
            v = (m['v'] @ W[:3, :3].T + W[:3, 3]) * UNIT
            n = m['n'] @ W[:3, :3].T
            for p, c in zip(v, m['c']):
                lines.append(f'v {p[0]:.5f} {p[1]:.5f} {p[2]:.5f} {c[0]:.3f} {c[1]:.3f} {c[2]:.3f}')
            for q in n:
                lines.append(f'vn {q[0]:.4f} {q[1]:.4f} {q[2]:.4f}')
            for f in m['f'] + off:
                lines.append(f'f {f[0]}//{f[0]} {f[1]}//{f[1]} {f[2]}//{f[2]}')
            off += len(v)
    with open(path, 'w') as fh:
        fh.write('\n'.join(lines) + '\n')
    ml = []
    for mat, M in design.MATS.items():
        b = M['base']
        ml += [f'newmtl {mat}', f'Kd {b[0]:.4f} {b[1]:.4f} {b[2]:.4f}', 'Ka 0 0 0',
               f'Ks {0.5 * (1 - M.get("rough", 0.6)):.3f} {0.5 * (1 - M.get("rough", 0.6)):.3f} {0.5 * (1 - M.get("rough", 0.6)):.3f}',
               f'Ns {int(10 + 400 * (1 - M.get("rough", 0.6)) ** 2)}', f'Pr {M.get("rough", 0.6):.2f}',
               f'Pm {M.get("metal", 0.0):.2f}']
        if 'emit' in M:
            e = M['emit']
            ml.append(f'Ke {e[0]:.3f} {e[1]:.3f} {e[2]:.3f}')
        ml.append('')
    with open(os.path.join(os.path.dirname(path), mtl), 'w') as fh:
        fh.write('\n'.join(ml))


MORPH_BIG = ('_shell', '_belly', '_glow', 'hub')     # bands whose shape changes: pulled onto the rolled-up sculpt


def _premap(d0, d1, c, v):
    """Carry a walking band's vertices to where the same spots sit on the
    rolled-up band before the final pull onto it: the skew and the stretch
    undone along the body (so the band's front and back faces land on its
    front and back faces), the shield brought in to the ball's width, and the
    band drawn on down round the ball from its top to its lowered belly cut
    (so the rim stays the rim). A straight pull onto the nearest surface
    instead folds the band's edges over into a row of teeth."""
    j = d0.body.names.index(c.node)
    x = v[:, 0]
    s0 = d0.skew
    x = np.where(x > 0, x / (1 + s0), x / (1 - s0))
    v[:, 0] = x * d1.sx() / d0.sx()
    v[:, 2] *= d1.band_W(j) / d0.band_W(j)
    if c.name.endswith('_shell'):
        yc, t = d0.cuts[j]
        up = np.array((-math.sin(t), math.cos(t), 0.0))
        h = v @ up - yc
        top = d0.body.R[j] - yc
        drop = d1.ball_reach * np.clip(1 - h / top, 0.0, 1.0)
        v = v - up[None, :] * drop[:, None]
    return v


def _smooth(dv, f, iters, lam=0.6):
    """Laplacian smoothing of a per-vertex field over a triangle mesh."""
    n = len(dv)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    deg = np.bincount(e[:, 0], minlength=n).astype(np.float64)[:, None]
    for _ in range(iters):
        acc = np.zeros_like(dv)
        np.add.at(acc, e[:, 0], dv[e[:, 1]])
        dv = dv + lam * (acc / np.maximum(deg, 1) - dv)
    return dv


def ball_morphs(name, walk, ball):
    """Each band mesh's rolled-up shape, as offsets of its walking vertices
    (node frame): the shells, belly plates and hub are pulled onto the
    rolled-up sculpt; ornaments riding on a band just follow it."""
    d0 = D.get(name)
    d0.curl = 0.0
    d1 = D.get(name)
    comps1 = {c.name: c for c in d1.build(1.0)}
    cen1 = {m['comp'].name: m['v'].mean(0) for m in ball}
    plates = set(d1.body.names)
    for m in walk:
        c = m['comp']
        m['dv'] = np.zeros_like(m['v'])
        if c.node not in plates or c.name not in comps1:
            continue
        if c.name.endswith(MORPH_BIG) or c.name == 'hub':
            c1 = comps1[c.name]
            T1 = S.compile_model([c1], {}, local=True)
            v = _premap(d0, d1, c, m['v'].copy())
            v = _project(d1, c1, T1, v, 4)
            # then the pull is evened out over the mesh, so neighbours move together (the band's
            # corners would otherwise snap one vertex to its face, the next to its end: a row of
            # teeth), and the result is laid back on the sculpt with short steps
            dv = _smooth(v - m['v'], m['f'], 12)
            v = m['v'] + dv
            for _ in range(2):
                d_ = _field(d1, c1, T1, v)
                n_ = _normals(d1, c1, T1, v)
                v = v - n_ * np.clip(d_, -0.02, 0.02)[:, None]
            m['dv'] = v - m['v']
        elif c.name in cen1:
            m['dv'][:] = cen1[c.name] - m['v'].mean(0)
    return walk


def build_toy(name, out_dir, verbose=True):
    import time
    t0 = time.time()
    d = D.get(name)
    os.makedirs(out_dir, exist_ok=True)
    walk = toy_meshes(d, 0.0, hidden=False)
    ball = toy_meshes(D.get(name), 1.0, hidden=True, poses=(1.0,))
    ball_morphs(name, walk, ball)
    nv = sum(len(m['v']) for m in walk)
    p = os.path.join(out_dir, f'{name}.glb')
    sz = write_glb(d, walk, p, 0.0, animate=True)
    for ext in ('obj', 'mtl'):                     # the old heavy .obj exports are retired
        old = os.path.join(out_dir, f'{name}.{ext}')
        if os.path.exists(old):
            os.remove(old)
    pb = os.path.join(out_dir, f'{name}_ball.glb')
    szb = write_glb(D.get(name), ball, pb, 1.0, animate=False)
    if verbose:
        print(f'  3d {name}: {nv} verts, {sz / 1e6:.2f} MB; ball {sum(len(m["v"]) for m in ball)} verts, '
              f'{szb / 1e6:.2f} MB ({time.time() - t0:.0f}s)')
    return p, pb
