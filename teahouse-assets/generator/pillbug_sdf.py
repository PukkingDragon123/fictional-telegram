"""The distance-field engine behind the pill bug toys (pillbugs.py).

Like sculpt.py, a shape is a list of primitives blended into one surface, but
here every primitive belongs to a *component* (one piece of one rigid node:
a tergite, a leg, an eye, a row of spikes...) and every node carries its own
pose. Components meet with a hard union, so separate plates stay separate
plates; inside a component primitives blend (smooth union), cut (smooth
subtraction) or clip (smooth intersection).

    kinds: ELL ellipsoid, CAP tapered capsule, BOX rounded box, TOR torus
           (round the local y axis), PLATE (a slab of a spheroid: the body
           plates; spheroid radii (R, R, W), squared off into a superellipsoid
           by an exponent, slab |x - xoff| <= hw optionally narrowing toward
           the roll axis, cut level at the belly, the skirt tucked under the
           roll axis and flared at the rim, swelling between its creases,
           edges rounded)

The same compiled table is ray-marched into sprite buffers (trace) or
sampled on a grid for marching cubes (grid). Both report which component and
which primitive own each surface point, so paint can be fixed to the node's
own frame and turn, roll and curl with it."""
import math
import numpy as np
from numba import njit, prange

ELL, CAP, BOX, TOR, PLATE = 0, 1, 2, 3, 4
UNION, SUB, INTER = 0, 1, 2


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def affine(R=None, t=(0, 0, 0)):
    M = np.eye(4)
    if R is not None:
        M[:3, :3] = R
    M[:3, 3] = t
    return M


def inv_rigid(M):
    R = M[:3, :3]
    out = np.eye(4)
    out[:3, :3] = R.T
    out[:3, 3] = -R.T @ M[:3, 3]
    return out


def frame_from(x, y):
    """A rotation whose x axis is along x and y axis as near y as can be."""
    x = np.asarray(x, float)
    x = x / np.linalg.norm(x)
    y = np.asarray(y, float)
    y = y - x * np.dot(x, y)
    y = y / np.linalg.norm(y)
    return np.column_stack([x, y, np.cross(x, y)])


# ---------------------------------------------------------------- model description (python side)
class Comp:
    """One piece: primitives in its node's frame. mat names its material."""

    def __init__(self, name, node, mat, step=0.008):
        self.name, self.node, self.mat, self.step = name, node, mat, step
        self.prims = []                    # (kind, op, k, M(4x4 canonical->node), a, b, r, e)
        self.disp = None                   # mesh-only displacement: f(P_local, comp) -> offset (+ out)
        self.mesh = True

    def _add(self, kind, op, k, M, a, b, r, e=(0.0,) * 12):
        e = tuple(map(float, e)) + (0.0,) * (12 - len(e))
        self.prims.append((kind, op, float(k), np.asarray(M, float), tuple(map(float, a)), tuple(map(float, b)),
                           tuple(map(float, r)), e))
        return self

    def ell(self, c, r, R=None, k=0.0, op=UNION):
        return self._add(ELL, op, k, affine(R, c), (0, 0, 0), (0, 0, 0), r)

    def cap(self, a, b, r0, r1=None, k=0.0, op=UNION):
        return self._add(CAP, op, k, np.eye(4), a, b, (r0, r0 if r1 is None else r1, 0))

    def box(self, c, half, R=None, rnd=0.0, k=0.0, op=UNION):
        return self._add(BOX, op, k, affine(R, c), (0, 0, 0), half, (rnd, 0, 0))

    def tor(self, c, R_major, r_minor, R=None, k=0.0, op=UNION):
        return self._add(TOR, op, k, affine(R, c), (0, 0, 0), (0, 0, 0), (R_major, r_minor, 0))

    def plate(self, M, Rr, W, hw, yc, rnd, xoff=0.0, taper=0.0, tilt=0.0, flare=0.0, bulge=0.0, rim=0.16, tuck=0.0,
              square=2.0, bulge_c=None, bulge_w=None, stretch=1.0, skew=0.0, lobe=0.0, lobe_c=0.0, lobe_w=0.0,
              narrow=0.0, k=0.0, op=UNION):
        bc = xoff if bulge_c is None else bulge_c
        bw = hw if bulge_w is None else bulge_w
        return self._add(PLATE, op, k, M, (xoff, taper, tilt), (hw, yc, rnd), (Rr, W, flare),
                         (bulge, rim, tuck, square, bc, bw, stretch, skew, lobe, lobe_c, lobe_w, narrow))

    def bound(self):
        """Centre and radius of a sphere round every union primitive (node frame)."""
        pts = []
        for kind, op, k, M, a, b, r, e in self.prims:
            if op == SUB:
                continue
            c = M[:3, 3]
            if kind == ELL:
                e = max(r) + k
                pts += [c - e, c + e]
            elif kind == CAP:
                e = max(r[0], r[1]) + k
                pts += [np.array(a) - e, np.array(a) + e, np.array(b) - e, np.array(b) + e]
            elif kind == BOX:
                e = np.linalg.norm(b) + k
                pts += [c - e, c + e]
            elif kind == TOR:
                e = r[0] + r[1] + k
                pts += [c - e, c + e]
            else:
                e = max(r[0] * (e[6] if e[6] > 0 else 1.0) * (1.0 + abs(e[7])), r[1] * (1.0 + r[2])) + k
                pts += [c - e, c + e]
        pts = np.array(pts)
        lo, hi = pts.min(0), pts.max(0)
        return (lo + hi) / 2, float(np.linalg.norm(hi - lo) / 2)

    def aabb(self):
        lo = np.full(3, 1e9)
        hi = np.full(3, -1e9)
        for kind, op, k, M, a, b, r, e in self.prims:
            if op == SUB:
                continue
            c = M[:3, 3]
            if kind == CAP:
                e = max(r[0], r[1]) + k
                for p in (a, b):
                    lo = np.minimum(lo, np.array(p) - e)
                    hi = np.maximum(hi, np.array(p) + e)
                continue
            if kind == ELL:
                ext = np.abs(M[:3, :3]) @ np.array(r) + k
            elif kind == BOX:
                ext = np.abs(M[:3, :3]) @ np.array(b) + k
            elif kind == TOR:
                ext = np.full(3, r[0] + r[1] + k)
            else:                                  # a plate: drawn out by its stretch and skew, flared
                rx = r[0] * (e[6] if e[6] > 0 else 1.0) * (1.0 + abs(e[7]))
                ta = abs(math.sin(a[2]))                     # the level loaf, turned into the band's frame
                ext = np.abs(M[:3, :3]) @ np.array((rx + ta * r[0], r[0] + ta * rx, r[1] * (1.0 + r[2]))) + k
            lo = np.minimum(lo, c - ext)
            hi = np.maximum(hi, c + ext)
        return lo, hi


def compile_model(comps, node_world, only=None, local=False):
    """Pack components into numba tables. node_world: {node: 4x4 node->world}.
    local=True ignores the node poses (for meshing a component in its own frame)."""
    kinds, ops, ks, cid, Mi, A, B, Rr, E = [], [], [], [], [], [], [], [], []
    cs, ce, cb, cr, cnode = [], [], [], [], []
    names = []
    nodes = sorted(set(c.node for c in comps))
    node_ix = {n: i for i, n in enumerate(nodes)}
    NM = np.zeros((len(nodes), 12))
    for n, i in node_ix.items():
        W = np.eye(4) if local else node_world[n]
        NM[i] = inv_rigid(W)[:3, :].reshape(12)
    for ci, c in enumerate(comps):
        if only is not None and c not in only:
            continue
        Wn = np.eye(4) if local else node_world[c.node]
        cs.append(len(kinds))
        for kind, op, k, M, a, b, r, e in c.prims:
            Mw = Wn @ M
            if kind == CAP:                                    # endpoints straight to world
                a = tuple((Wn @ np.array((*a, 1.0)))[:3])
                b = tuple((Wn @ np.array((*b, 1.0)))[:3])
                Mw = np.eye(4)
            kinds.append(kind)
            ops.append(op)
            ks.append(k)
            cid.append(len(cs) - 1)
            Mi.append(inv_rigid(Mw)[:3, :].reshape(12))
            A.append(a)
            B.append(b)
            Rr.append(r)
            E.append(e)
        ce.append(len(kinds))
        bc, br = c.bound()
        cb.append((Wn @ np.array((*bc, 1.0)))[:3])
        cr.append(br)
        cnode.append(node_ix[c.node])
        names.append(c)
    T = dict(kinds=np.array(kinds, np.int64), ops=np.array(ops, np.int64), ks=np.array(ks, np.float64),
             Mi=np.array(Mi, np.float64).reshape(-1, 12), A=np.array(A, np.float64).reshape(-1, 3),
             B=np.array(B, np.float64).reshape(-1, 3), R=np.array(Rr, np.float64).reshape(-1, 3),
             E=np.array(E, np.float64).reshape(-1, 12),
             cs=np.array(cs, np.int64), ce=np.array(ce, np.int64), cb=np.array(cb, np.float64).reshape(-1, 3),
             cr=np.array(cr, np.float64), cnode=np.array(cnode, np.int64), NM=NM)
    T['comps'] = names
    T['nodes'] = nodes
    return T


# ---------------------------------------------------------------- the kernel
@njit(cache=True, fastmath=True, inline='always')
def _ell(qx, qy, qz, rx, ry, rz):
    k0x, k0y, k0z = qx / rx, qy / ry, qz / rz
    k0 = math.sqrt(k0x * k0x + k0y * k0y + k0z * k0z)
    k1x, k1y, k1z = qx / (rx * rx), qy / (ry * ry), qz / (rz * rz)
    k1 = math.sqrt(k1x * k1x + k1y * k1y + k1z * k1z)
    if k1 < 1e-9:
        return -min(rx, min(ry, rz))
    return k0 * (k0 - 1.0) / k1


@njit(cache=True, fastmath=True, inline='always')
def _smax(a, b, k):
    if k <= 0:
        return max(a, b)
    h = min(1.0, max(0.0, 0.5 - 0.5 * (b - a) / k))
    return b * (1 - h) + a * h + k * h * (1 - h)


@njit(cache=True, fastmath=True)
def _prim(px, py, pz, kind, m, a, b, r, e):
    if kind == 1:
        bx, by, bz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        ax, ay, az = px - a[0], py - a[1], pz - a[2]
        bb = bx * bx + by * by + bz * bz
        h = 0.0
        if bb > 1e-12:
            h = min(1.0, max(0.0, (ax * bx + ay * by + az * bz) / bb))
        dx, dy, dz = ax - bx * h, ay - by * h, az - bz * h
        return math.sqrt(dx * dx + dy * dy + dz * dz) - (r[0] + (r[1] - r[0]) * h)
    qx = m[0] * px + m[1] * py + m[2] * pz + m[3]
    qy = m[4] * px + m[5] * py + m[6] * pz + m[7]
    qz = m[8] * px + m[9] * py + m[10] * pz + m[11]
    if kind == 0:
        return _ell(qx, qy, qz, r[0], r[1], r[2])
    if kind == 2:
        rr = r[0]
        dx = abs(qx) - b[0] + rr
        dy = abs(qy) - b[1] + rr
        dz = abs(qz) - b[2] + rr
        ox, oy, oz = max(dx, 0.0), max(dy, 0.0), max(dz, 0.0)
        return math.sqrt(ox * ox + oy * oy + oz * oz) + min(max(dx, max(dy, dz)), 0.0) - rr
    if kind == 3:
        q = math.sqrt(qx * qx + qz * qz) - r[0]
        return math.sqrt(q * q + qy * qy) - r[1]
    # PLATE: a solid slab of a spheroid; r = (R, W, flare)
    R0, W0, fl = r[0], r[1], r[2]
    hw, yc, rnd = b[0], b[1], b[2]
    # the loaf itself is level (the body's frame, walking: every band's loaf is the one loaf, so the
    # bands only step at their creases); the slab, the creases and the lobes lean with the band, so
    # walking the creases fan out like the bands of a dome. Rolled up the loaf is round about z, so
    # turning it changes nothing.
    ca, sa = math.cos(a[2]), math.sin(a[2])
    lx = ca * qx + sa * qy
    ly = -sa * qx + ca * qy
    hcut = ly - yc                                 # height above the belly cut
    skw = e[7]                                     # skew: the whole band (slab, creases and all) drawn out
    if skw != 0.0:                                 # in front and drawn in behind - a long sloping front,
        qx = qx / (1.0 + skw) if qx > 0 else qx / (1.0 - skw)   # a shorter back
        lx = lx / (1.0 + skw) if lx > 0 else lx / (1.0 - skw)
    # below the roll axis the skirt tucks in a little (so it hides inside the ball)
    sk = min(1.0, max(0.0, -ly / 0.35))
    sk = sk * sk * (3 - 2 * sk)
    W1 = W0 * (1.0 - e[2] * sk)
    wl = 1.0                                       # the skirt lobe: 1 across the band's middle, 0 at its creases
    if e[8] > 0 and e[10] != 0.0:                  # (lobe_w < 0: open in front)
        ul = (qx - e[9]) / abs(e[10])
        if e[10] < 0 and ul > 0:
            ul = 0.0
        wl = math.sqrt(max(0.0, 1.0 - ul * ul))
        if e[11] > 0 and abs(ul) > 1.0:            # past its crease, under the next band, a wide band
            W1 = W1 * (1.0 - e[11] * min(1.0, abs(ul) - 1.0))   # narrows so it stays hidden there
    if fl > 0:                                     # the rim flares out just above the cut, in a lobe
        fu = min(1.0, max(0.0, hcut / e[1]))
        W1 = W1 * (1.0 + fl * (1.0 - fu) * (1.0 - fu) * wl)
    Rx = R0 * (e[6] if e[6] > 0 else 1.0)          # longer than round, walking
    if e[3] > 2.0:                                 # squarer (a loaf, not an egg): a superellipsoid
        pw = e[3]
        rr = (abs(lx / Rx) ** pw + abs(ly / R0) ** pw + abs(qz / W1) ** pw) ** (1.0 / pw)
        d = (rr - 1.0) * min(R0, W1)
    else:
        d = _ell(lx, ly, qz, Rx, R0, W1)
    if e[0] > 0:                                   # each band swells between its creases: broad and
        ux = (qx - e[4]) / e[5]                    # flat across, dropping sharply into its crease;
        u2 = ux * ux                               # deeper low down, so the band's end stands as a lobe
        lo = min(1.0, max(0.0, hcut / (2.2 * e[1])))
        d = d + e[0] * (1.0 + 2.4 * (1.0 - lo) * (1.0 - lo)) * min(0.2 * u2 + 0.8 * u2 * u2 * u2, 3.0)
    # near the roll axis (the ball's poles) the plate narrows, so the plates
    # meet there like the spokes of a wheel rather than crossing in a star
    rho = math.sqrt(qx * qx + qy * qy) / R0
    u = min(1.0, max(0.0, rho / 0.5))
    u = u * u * (3 - 2 * u)
    hwe = hw * (a[1] + (1.0 - a[1]) * u) if a[1] > 0 else hw
    d = _smax(d, abs(qx - a[0]) - hwe, rnd)
    # the belly cut, tilted by a[2] so it lies level in the walking pose; it rises toward each
    # crease, so the band's end is a rounded lobe and the lobes make a scalloped row
    d = _smax(d, -(hcut - e[8] * (1.0 - wl)), rnd)
    return d * (1.0 - abs(skw))                    # still a safe bound after the skew


@njit(cache=True, fastmath=True)
def _sdf(px, py, pz, kinds, ops, ks, Mi, A, B, R, E, cs, ce, cb, cr):
    """-> (distance, component, primitive)"""
    dmin = 1e9
    cbest = -1
    pbest = -1
    for c in range(cs.shape[0]):
        ex, ey, ez = px - cb[c, 0], py - cb[c, 1], pz - cb[c, 2]
        lb = math.sqrt(ex * ex + ey * ey + ez * ez) - cr[c]
        if lb > dmin:
            continue
        d = 1e9
        best = 1e9
        own = -1
        for i in range(cs[c], ce[c]):
            di = _prim(px, py, pz, kinds[i], Mi[i], A[i], B[i], R[i], E[i])
            k = ks[i]
            op = ops[i]
            if op == 0:
                if di < best:
                    best = di
                    own = i
                if k > 0:
                    h = min(1.0, max(0.0, 0.5 + 0.5 * (d - di) / k))
                    d = d * (1 - h) + di * h - k * h * (1 - h)
                else:
                    d = min(d, di)
            elif op == 1:
                nd_ = -di
                if nd_ > d - 1e-4:
                    own = i
                d = _smax(d, nd_, k)
            else:
                d = _smax(d, di, k)
        if d < dmin:
            dmin = d
            cbest = c
            pbest = own
    return dmin, cbest, pbest


@njit(cache=True, fastmath=True, parallel=True)
def _grid(P, kinds, ops, ks, Mi, A, B, R, E, cs, ce, cb, cr, out_d, out_c, out_p):
    for i in prange(P.shape[0]):
        d, c, p = _sdf(P[i, 0], P[i, 1], P[i, 2], kinds, ops, ks, Mi, A, B, R, E, cs, ce, cb, cr)
        out_d[i] = d
        out_c[i] = c
        out_p[i] = p


def eval_points(T, P):
    P = np.ascontiguousarray(P, np.float64)
    n = P.shape[0]
    d = np.empty(n)
    c = np.empty(n, np.int64)
    p = np.empty(n, np.int64)
    _grid(P, T['kinds'], T['ops'], T['ks'], T['Mi'], T['A'], T['B'], T['R'], T['E'], T['cs'], T['ce'], T['cb'], T['cr'],
          d, c, p)
    return d, c, p


@njit(cache=True, fastmath=True, parallel=True)
def _trace(w, h, scale, ox, oy, V, bound, steps, th, kinds, ops, ks, Mi, A, B, R, E, cs, ce, cb, cr,
           hit, nrm, comp, prim, pos, ao, zb, sx, sy, cxp, cyp):
    eps = 0.25 / scale
    for py in prange(h):
        for px in range(w):
            vx = ((px + 0.5 - cxp) / sx + cxp - ox) / scale     # a squash about (cxp, cyp), drawn
            vy = -((py + 0.5 - cyp) / sy + cyp - oy) / scale
            if vx * vx + vy * vy > bound * bound:
                continue
            zs = math.sqrt(bound * bound - vx * vx - vy * vy)
            t = 0.0
            L = 2 * zs
            found = False
            qx = qy = qz = 0.0
            c = -1
            pr = -1
            for it in range(steps):
                z = zs - t
                qx = V[0, 0] * vx + V[1, 0] * vy + V[2, 0] * z
                qy = V[0, 1] * vx + V[1, 1] * vy + V[2, 1] * z
                qz = V[0, 2] * vx + V[1, 2] * vy + V[2, 2] * z
                d, c, pr = _sdf(qx, qy, qz, kinds, ops, ks, Mi, A, B, R, E, cs, ce, cb, cr)
                d -= th
                if d < 0.02 / scale:
                    found = True
                    break
                t += max(d * 0.9, 0.04 / scale)
                if t > L:
                    break
            if not found:
                continue
            gx = _sdf(qx + eps, qy, qz, kinds, ops, ks, Mi, A, B, R, E, cs, ce, cb, cr)[0] - \
                _sdf(qx - eps, qy, qz, kinds, ops, ks, Mi, A, B, R, E, cs, ce, cb, cr)[0]
            gy = _sdf(qx, qy + eps, qz, kinds, ops, ks, Mi, A, B, R, E, cs, ce, cb, cr)[0] - \
                _sdf(qx, qy - eps, qz, kinds, ops, ks, Mi, A, B, R, E, cs, ce, cb, cr)[0]
            gz = _sdf(qx, qy, qz + eps, kinds, ops, ks, Mi, A, B, R, E, cs, ce, cb, cr)[0] - \
                _sdf(qx, qy, qz - eps, kinds, ops, ks, Mi, A, B, R, E, cs, ce, cb, cr)[0]
            gl = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-12
            gx /= gl
            gy /= gl
            gz /= gl
            occ = 0.0
            for s in range(1, 4):
                hd = s * 0.07
                ds = _sdf(qx + gx * hd, qy + gy * hd, qz + gz * hd, kinds, ops, ks, Mi, A, B, R, E, cs, ce, cb, cr)[0]
                occ += max(0.0, hd - ds) / hd / s
            hit[py, px] = True
            nrm[py, px, 0] = V[0, 0] * gx + V[0, 1] * gy + V[0, 2] * gz
            nrm[py, px, 1] = V[1, 0] * gx + V[1, 1] * gy + V[1, 2] * gz
            nrm[py, px, 2] = V[2, 0] * gx + V[2, 1] * gy + V[2, 2] * gz
            comp[py, px] = c
            prim[py, px] = pr
            pos[py, px, 0] = qx
            pos[py, px, 1] = qy
            pos[py, px, 2] = qz
            ao[py, px] = max(0.0, 1.0 - occ * 0.5)
            zb[py, px] = zs - t


def trace(T, w, h, scale, origin, V, bound, steps=160, thick=0.34, squash=None):
    """Orthographic render (view: x right, y up, z toward the viewer).
    Returns buffers: hit, n (view space), comp, prim, p (world), local (node
    frame of the owner), ao, z (view depth, pixels... in units)."""
    g = dict(hit=np.zeros((h, w), np.bool_), n=np.zeros((h, w, 3)), comp=np.full((h, w), -1, np.int64),
             prim=np.full((h, w), -1, np.int64), p=np.zeros((h, w, 3)), ao=np.ones((h, w)), z=np.full((h, w), -1e9))
    _trace(w, h, float(scale), float(origin[0]), float(origin[1]), np.asarray(V, np.float64), float(bound), steps,
           thick / scale, T['kinds'], T['ops'], T['ks'], T['Mi'], T['A'], T['B'], T['R'], T['E'], T['cs'], T['ce'], T['cb'],
           T['cr'], g['hit'], g['n'], g['comp'], g['prim'], g['p'], g['ao'], g['z'],
           *(squash if squash is not None else (1.0, 1.0, 0.0, 0.0)))
    # the point in its node's own frame (the paint is fixed there)
    loc = np.zeros_like(g['p'])
    hit = g['hit']
    if hit.any():
        cn = T['cnode'][np.clip(g['comp'], 0, None)]
        M = T['NM'][cn].reshape(h, w, 3, 4)
        loc = np.einsum('hwij,hwj->hwi', M[..., :3], g['p']) + M[..., 3]
        loc[~hit] = 0
    g['local'] = loc
    return g
