"""Kit for the brewer's-view scene (brew_station.py): one camera, one perspective, every surface
and prop placed in the same 3D room so the whole picture shares a single vanishing point.

Camera
------
The camera leans in over the right end of the counter and looks back across it at the hearth: it
stands at CAM, turned YAW to the left and PITCH down. Every surface is found by casting a ray
through each pixel, so nothing depends on which way it looks.

World coordinates (metres): X right along the counter, Y down from the eye line (Y = EYE - height),
Z across the counter toward the customer.
    proj(X, Y, Z) = centre + F * (R (P - CAM)).xy / (R (P - CAM)).z ;  depth() is that last z.

Painting
--------
  * Sculpt     a prop as a signed distance field (ellipsoids, round cones, boxes, cylinders,
               tori, cones; union / cut / intersect), ray-marched with perspective rays from the
               eye, so a tin far away is foreshortened exactly like the counter under it.
               trace() returns per-pixel buffers (hit, normal, material, world point, depth,
               occlusion, self-shadow) for the stylist.
  * plane()    the world point of a pixel on a plane (counter top, walls, floor, ceiling).
  * style()    buffers -> ramp indices: a few hue-shifted bands per material, band edges broken
               by a 4x4 ordered dither only where two bands meet, glints on glossy materials.
  * Layer      RGBA + depth + normal + world point (+ emission) of one exported layer; props are
               depth-tested into it; the lighting pass (brew_station_light) reads the buffers.
"""
import math
import os
import numpy as np
from numba import njit

import pixel
from pixel import RAMPS, PAL, LOOKUP
import ash_palette as AP

W, H = 640, 360
VPX, VPY = 320.0, 180.0          # the middle of the picture
F = float(os.environ.get('BS_F', 460))                       # focal length in px
CAM = np.array([float(v) for v in os.environ.get('BS_CAM', '0.395,-0.045,-0.14').split(',')])
YAW, PITCH, ROLL = [math.radians(float(v)) for v in os.environ.get('BS_ROT', '21.5,21.5,-2').split(',')]
EYE = 1.52                       # eye height above the floor (m)
COUNTER_H = 0.90                 # counter top height
YC = EYE - COUNTER_H             # the counter plane in camera Y (0.62)
Z_NEAR = 0.64                    # the near (your) edge of the counter
Z_FAR = 1.45                     # its far (customer) edge

BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47

# key light used for the painted (unlit) art: from the left, above and a little in front of
# everything - the furnace and the brazier are on your left, the lanterns above
KEY = np.array([-0.62, -0.70, -0.36])
KEY = KEY / np.linalg.norm(KEY)


def _view_matrix():
    """rows: the picture's right, down and forward in the world"""
    cy, sy, cp, sp = math.cos(YAW), math.sin(YAW), math.cos(PITCH), math.sin(PITCH)
    fwd = np.array([-sy * cp, sp, cy * cp])
    right = np.array([cy, 0.0, sy])
    down = np.cross(fwd, right)
    cr, sr = math.cos(ROLL), math.sin(ROLL)
    return np.array([right * cr + down * sr, down * cr - right * sr, fwd])


R = _view_matrix()
VIEW_HALF = KEY - R[2]
VIEW_HALF = VIEW_HALF / np.linalg.norm(VIEW_HALF)


def Yh(h):
    """camera Y of a height above the floor"""
    return EYE - h


def proj(X, Y, Z):
    x, y, z = X - CAM[0], Y - CAM[1], Z - CAM[2]
    d = np.maximum(R[2, 0] * x + R[2, 1] * y + R[2, 2] * z, 0.02)
    return (VPX + F * (R[0, 0] * x + R[0, 1] * y + R[0, 2] * z) / d,
            VPY + F * (R[1, 0] * x + R[1, 1] * y + R[1, 2] * z) / d)


def depth(X, Y, Z):
    """how far into the picture a world point lies"""
    return R[2, 0] * (X - CAM[0]) + R[2, 1] * (Y - CAM[1]) + R[2, 2] * (Z - CAM[2])


def depth_of(P):
    return (P - CAM) @ R[2]


def scale_at(X, Y, Z):
    """px per metre at a world point"""
    return F / depth(X, Y, Z)


def ray_dirs(x0, y0, w, h):
    """view rays (world, one unit deep) for the pixel centres of a box"""
    yy, xx = np.mgrid[y0:y0 + h, x0:x0 + w].astype(np.float64)
    return np.dstack([(xx + 0.5 - VPX) / F, (yy + 0.5 - VPY) / F, np.ones_like(xx)]) @ R


def plane(x0, y0, w, h, n, d0):
    """World points where pixel rays hit the plane n . P = d0 (None where the ray runs away)."""
    d = ray_dirs(x0, y0, w, h)
    n = np.asarray(n, float)
    den = d @ n
    with np.errstate(divide='ignore', invalid='ignore'):
        t = (d0 - CAM @ n) / den
    ok = (den != 0) & (t > 0.05)
    P = CAM + d * np.where(ok, t, 0)[..., None]
    return P, ok


# the furnace's face is laid out in the pixels of the fire sheets made for it: ART_S of them to a metre
ART_X, ART_Y, ART_S = 320.0, 96.0, 260.0 / 0.64


def art_world(ax, ay):
    return (ax - ART_X) / ART_S, (ay - ART_Y) / ART_S


def art_proj(ax, ay):
    return proj(*art_world(ax, ay), Z_NEAR)


# ---------------------------------------------------------------- ramps for this scene
NEW_RAMPS = {
    # beaten copper: aubergine shadow up to a pink-gold glint
    'copperx': [(40, 20, 28), (70, 32, 34), (108, 50, 40), (150, 78, 50), (192, 112, 66), (226, 156, 98),
                (248, 206, 152)],
    # copper heat-tempered by the fire: plum to blue-violet with a straw edge
    'temper':  [(38, 22, 38), (64, 36, 56), (96, 56, 74), (134, 84, 88), (178, 124, 104)],
    # verdigris
    'verdi':   [(34, 70, 66), (56, 108, 96), (92, 150, 126), (146, 196, 166)],
    # split oak end grain
    'endgrain': [(70, 44, 36), (110, 72, 50), (152, 108, 70), (192, 150, 98), (222, 190, 136)],
    # cast iron: blue-black with a warm rust bloom in the lights
    'iron':    [(16, 14, 22), (26, 24, 34), (40, 38, 50), (58, 56, 68), (82, 78, 88), (112, 104, 108),
                (150, 140, 134)],
    'rust':    [(46, 22, 20), (78, 38, 28), (116, 58, 36), (156, 86, 50), (190, 120, 72)],
    # shichirin clay (diatomite): warm buff, ochre lights, plum-brown shadows
    'clay':    [(58, 38, 40), (92, 62, 54), (132, 92, 68), (172, 128, 90), (206, 166, 118), (232, 204, 156),
                (248, 232, 196)],
    # brass for the scale and the tin bands
    'brass':   [(54, 34, 22), (96, 64, 30), (146, 104, 44), (196, 152, 62), (232, 196, 102), (252, 236, 178)],
    # green bamboo / dried bamboo
    'bamboo':  [(60, 50, 30), (98, 84, 46), (142, 124, 70), (186, 166, 104), (220, 204, 146), (244, 236, 196)],
    'gbamboo': [(26, 46, 34), (42, 72, 42), (70, 104, 52), (110, 138, 64), (156, 172, 92)],
    # urushi lacquer: black and vermilion
    'lacq':    [(14, 10, 16), (26, 18, 26), (42, 30, 38), (66, 48, 54), (104, 80, 82)],
    'shu':     [(58, 14, 18), (100, 22, 24), (146, 36, 30), (188, 58, 40), (222, 98, 64), (246, 150, 104)],
    # kraft paper packets and hemp twine
    'kraft':   [(64, 42, 34), (100, 68, 48), (140, 100, 66), (176, 134, 88), (208, 170, 120), (232, 204, 158)],
    'twine':   [(70, 52, 38), (112, 88, 58), (156, 128, 84), (198, 170, 118), (230, 210, 160)],
    # washi labels / book pages
    'washi':   [(116, 98, 86), (156, 138, 116), (196, 180, 150), (226, 214, 184), (246, 240, 220)],
    # tea: fresh leaf (more yellow-green than the garden), matcha, roasted leaf
    'tealeaf': [(18, 36, 26), (28, 58, 34), (44, 88, 40), (72, 120, 44), (112, 156, 56), (164, 194, 86),
                (210, 226, 140)],
    'matcha':  [(34, 54, 26), (56, 84, 32), (86, 118, 40), (124, 152, 56), (170, 190, 90)],
    'roast':   [(36, 20, 18), (60, 34, 26), (90, 54, 34), (124, 80, 46), (160, 112, 64)],
    # leather book cover (ox-blood) and indigo cloth are in pixel.RAMPS ('red', 'indigo')
    'leather': [(34, 14, 20), (58, 22, 28), (88, 34, 36), (120, 52, 44), (152, 78, 58), (186, 116, 82)],
    # celadon glaze and stoneware for the suribachi / whisk stand
    'celadon': [(32, 50, 50), (52, 78, 72), (80, 112, 96), (114, 146, 122), (156, 182, 154), (202, 216, 190)],
    'stoneware': [(46, 32, 34), (74, 50, 46), (106, 72, 58), (140, 98, 72), (174, 130, 92), (204, 166, 124)],
    # blue-grey furnace stone (granite) and the firebrick
    'granite': [(28, 26, 36), (42, 40, 52), (60, 58, 70), (82, 80, 92), (108, 104, 114), (138, 132, 138),
                (172, 164, 164), (202, 194, 186)],
    'mortar':  [(40, 34, 38), (62, 54, 56), (88, 80, 78), (118, 108, 100)],
    # coal and its glow
    'coal':    [(14, 12, 18), (26, 22, 30), (42, 36, 44), (62, 54, 60)],
    'ember':   [(96, 22, 26), (156, 40, 30), (212, 80, 36), (246, 144, 56), (255, 212, 110), (255, 246, 206)],
    # dried flowers
    'chamo':   [(120, 96, 48), (176, 150, 72), (226, 204, 112), (250, 236, 170)],
    'rosebud': [(70, 20, 36), (114, 34, 50), (162, 58, 70), (206, 98, 104), (236, 150, 150)],
    'lavender': [(40, 30, 66), (66, 52, 104), (98, 80, 146), (140, 120, 186)],
    # silk cloth (fukusa)
    'silk':    [(64, 18, 40), (104, 30, 54), (148, 48, 68), (190, 74, 84), (224, 118, 112)],
    # the far room, painted lower in contrast (it is in shade and out of focus)
    'farwood': [(30, 20, 26), (44, 28, 32), (62, 40, 40), (82, 54, 48), (104, 70, 56), (130, 92, 68)],
    'farred':  [(46, 16, 26), (66, 22, 32), (90, 30, 38), (114, 40, 44), (138, 56, 52)],
    'farteal': [(22, 46, 52), (32, 66, 70), (48, 92, 92), (70, 120, 112)],
}
for _r, _cols in NEW_RAMPS.items():
    RAMPS[_r] = _cols
    for _i, _c in enumerate(_cols):
        PAL[f'{_r}{_i}'] = _c
        LOOKUP.setdefault(_c, (_r, _i))


def ramp(name):
    return RAMPS[name]


def rgb_of(name):
    """'wood3' -> rgb"""
    return PAL[name]


# ---------------------------------------------------------------- the SDF kernel
ELL, CAP, BOX, CYL, TOR, CONE = 0, 1, 2, 3, 4, 5
UNION, SUB, INTER = 0, 1, 2


@njit(cache=True, fastmath=True, inline='always')
def _local(px, py, pz, a, m):
    qx0, qy0, qz0 = px - a[0], py - a[1], pz - a[2]
    return (m[0] * qx0 + m[1] * qy0 + m[2] * qz0,
            m[3] * qx0 + m[4] * qy0 + m[5] * qz0,
            m[6] * qx0 + m[7] * qy0 + m[8] * qz0)


@njit(cache=True, fastmath=True)
def _prim(px, py, pz, kind, a, b, r, m):
    if kind == 1:                                            # round cone a -> b, radii r0 -> r1
        bx, by, bz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        ax, ay, az = px - a[0], py - a[1], pz - a[2]
        bb = bx * bx + by * by + bz * bz
        h = 0.0
        if bb > 1e-12:
            h = min(1.0, max(0.0, (ax * bx + ay * by + az * bz) / bb))
        dx, dy, dz = ax - bx * h, ay - by * h, az - bz * h
        return math.sqrt(dx * dx + dy * dy + dz * dz) - (r[0] + (r[1] - r[0]) * h)
    qx, qy, qz = _local(px, py, pz, a, m)
    if kind == 0:                                            # ellipsoid
        k0x, k0y, k0z = qx / r[0], qy / r[1], qz / r[2]
        k0 = math.sqrt(k0x * k0x + k0y * k0y + k0z * k0z)
        k1x, k1y, k1z = qx / (r[0] * r[0]), qy / (r[1] * r[1]), qz / (r[2] * r[2])
        k1 = math.sqrt(k1x * k1x + k1y * k1y + k1z * k1z)
        if k1 < 1e-9:
            return -min(r[0], min(r[1], r[2]))
        return k0 * (k0 - 1.0) / k1
    if kind == 2:                                            # rounded box, b = half extents
        rr = r[0]
        dx = abs(qx) - b[0] + rr
        dy = abs(qy) - b[1] + rr
        dz = abs(qz) - b[2] + rr
        ox, oy, oz = max(dx, 0.0), max(dy, 0.0), max(dz, 0.0)
        return math.sqrt(ox * ox + oy * oy + oz * oz) + min(max(dx, max(dy, dz)), 0.0) - rr
    if kind == 3:                                            # cylinder along local y: r = (radius, half h, round)
        rr = r[2]
        dx = math.sqrt(qx * qx + qz * qz) - r[0] + rr
        dy = abs(qy) - r[1] + rr
        ox, oy = max(dx, 0.0), max(dy, 0.0)
        return math.sqrt(ox * ox + oy * oy) + min(max(dx, dy), 0.0) - rr
    if kind == 4:                                            # torus in the local xz plane: r = (R, r)
        qx2 = math.sqrt(qx * qx + qz * qz) - r[0]
        return math.sqrt(qx2 * qx2 + qy * qy) - r[1]
    # capped cone along local y: r = (radius at y=-h, radius at y=+h, h), b[0] = rounding
    r1, r2, hh = r[0], r[1], r[2]
    qa = math.sqrt(qx * qx + qz * qz)
    qb = qy
    rr = r1 if qb < 0.0 else r2
    cax = qa - min(qa, rr)
    cay = abs(qb) - hh
    k2x, k2y = r2 - r1, 2.0 * hh
    t = ((r2 - qa) * k2x + (hh - qb) * k2y) / (k2x * k2x + k2y * k2y)
    t = min(1.0, max(0.0, t))
    cbx = qa - r2 + k2x * t
    cby = qb - hh + k2y * t
    s = -1.0 if (cbx < 0.0 and cay < 0.0) else 1.0
    return s * math.sqrt(min(cax * cax + cay * cay, cbx * cbx + cby * cby)) - b[0]


@njit(cache=True, fastmath=True)
def _sdf(px, py, pz, kinds, ops, ks, mats, A, B, R, M, G):
    """Primitives are combined in order inside their group (G, non-decreasing); the groups are
    then unioned, so a cut only carves the object it belongs to."""
    d_all = 1e9
    m_all = 0
    p_all = -1
    d = 1e9
    m = 0
    pid = -1
    best = 1e9
    cur = G[0] if G.shape[0] > 0 else 0
    for i in range(kinds.shape[0]):
        if G[i] != cur:
            if d < d_all:
                d_all = d
                m_all = m
                p_all = pid
            d = 1e9
            m = 0
            pid = -1
            best = 1e9
            cur = G[i]
        di = _prim(px, py, pz, kinds[i], A[i], B[i], R[i], M[i])
        k = ks[i]
        if ops[i] == 0:
            if di < best:
                best = di
                if di < d + 1e-4 or k > 0:
                    m = mats[i]
                    pid = i
            if k > 0:
                h = min(1.0, max(0.0, 0.5 + 0.5 * (d - di) / k))
                d = d * (1 - h) + di * h - k * h * (1 - h)
            else:
                if di < d:
                    m = mats[i]
                    pid = i
                d = min(d, di)
        elif ops[i] == 1:
            nd_ = -di
            if k > 0:
                h = min(1.0, max(0.0, 0.5 - 0.5 * (nd_ - d) / k))
                nd = nd_ * (1 - h) + d * h + k * h * (1 - h)
            else:
                nd = max(d, nd_)
            if nd_ > d - 1e-4 and mats[i] != 0:
                m = mats[i]
                pid = i
            d = nd
        else:
            if di > d:
                if mats[i] != 0:
                    m = mats[i]
                    pid = i
            d = max(d, di)
    if d < d_all:
        d_all = d
        m_all = m
        p_all = pid
    return d_all, m_all, p_all


@njit(cache=True, fastmath=True)
def _trace(x0, y0, w, h, vpx, vpy, f, C, V, cx, cy, cz, rad, steps, kinds, ops, ks, mats, A, B, R, M, G, lx, ly, lz,
           hit, nrm, mat, pid, pos, dep, ao, shd):
    for j in range(h):
        for i in range(w):
            dx = (x0 + i + 0.5 - vpx) / f
            dy = (y0 + j + 0.5 - vpy) / f
            dl = math.sqrt(dx * dx + dy * dy + 1.0)
            dx, dy, dz = ((V[0, 0] * dx + V[1, 0] * dy + V[2, 0]) / dl, (V[0, 1] * dx + V[1, 1] * dy + V[2, 1]) / dl,
                          (V[0, 2] * dx + V[1, 2] * dy + V[2, 2]) / dl)
            # bounding sphere (its centre is given from the camera)
            bq = dx * cx + dy * cy + dz * cz
            cc = cx * cx + cy * cy + cz * cz - rad * rad
            disc = bq * bq - cc
            if disc <= 0:
                continue
            sq = math.sqrt(disc)
            t = max(0.01, bq - sq)
            t1 = bq + sq
            found = False
            px = py = pz = 0.0
            for it in range(steps):
                px, py, pz = C[0] + dx * t, C[1] + dy * t, C[2] + dz * t
                d, mm, pp = _sdf(px, py, pz, kinds, ops, ks, mats, A, B, R, M, G)
                th = 0.36 * t / f                     # a third of a pixel: thin parts stay unbroken
                d -= th
                if d < 0.02 * t / f:
                    found = True
                    break
                t += max(d * 0.85, 0.04 * t / f)
                if t > t1:
                    break
            if not found:
                continue
            eps = 0.3 * t / f
            d0, mm, pp = _sdf(px, py, pz, kinds, ops, ks, mats, A, B, R, M, G)
            gx = _sdf(px + eps, py, pz, kinds, ops, ks, mats, A, B, R, M, G)[0] - \
                _sdf(px - eps, py, pz, kinds, ops, ks, mats, A, B, R, M, G)[0]
            gy = _sdf(px, py + eps, pz, kinds, ops, ks, mats, A, B, R, M, G)[0] - \
                _sdf(px, py - eps, pz, kinds, ops, ks, mats, A, B, R, M, G)[0]
            gz = _sdf(px, py, pz + eps, kinds, ops, ks, mats, A, B, R, M, G)[0] - \
                _sdf(px, py, pz - eps, kinds, ops, ks, mats, A, B, R, M, G)[0]
            gl = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-12
            gx /= gl
            gy /= gl
            gz /= gl
            occ = 0.0
            for s in range(1, 5):
                hd = s * 2.0 * t / f
                ds = _sdf(px + gx * hd, py + gy * hd, pz + gz * hd, kinds, ops, ks, mats, A, B, R, M, G)[0]
                occ += max(0.0, hd - ds) / hd / s
            # self shadow toward the key light (soft)
            sh = 1.0
            st = 3.0 * t / f
            for s in range(40):
                qx, qy, qz = px + gx * 1.5 * t / f + lx * st, py + gy * 1.5 * t / f + ly * st, \
                    pz + gz * 1.5 * t / f + lz * st
                ds = _sdf(qx, qy, qz, kinds, ops, ks, mats, A, B, R, M, G)[0]
                if ds < 0.0:
                    sh = 0.0
                    break
                sh = min(sh, 6.0 * ds / st)
                st += max(ds, 0.6 * t / f)
                if st > rad * 2:
                    break
            hit[j, i] = True
            nrm[j, i, 0] = gx
            nrm[j, i, 1] = gy
            nrm[j, i, 2] = gz
            mat[j, i] = mm
            pid[j, i] = pp
            pos[j, i, 0] = px
            pos[j, i, 1] = py
            pos[j, i, 2] = pz
            dep[j, i] = t / dl
            ao[j, i] = max(0.0, 1.0 - occ * 0.5)
            shd[j, i] = max(0.0, min(1.0, sh))


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def axis_rot(axis):
    """rotation taking local +y onto the given axis (world coords)"""
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    y = np.array([0.0, 1.0, 0.0])
    v = np.cross(y, a)
    c = float(y @ a)
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3) if c > 0 else rot_x(math.pi)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))


class Sculpt:
    """A prop as a list of SDF primitives in world metres (Y down!). Upright things: their axis is
    -Y (up). Use `up` helpers to think in heights."""

    def __init__(self):
        self.rows = []
        self.grp = 0

    def group(self):
        """start a new, independent object: later cuts no longer carve the earlier ones"""
        if self.rows:
            self.grp += 1
        return self.grp

    def _add(self, kind, op, k, mat, a, b, r, rot):
        rot = np.eye(3) if rot is None else np.asarray(rot, float)
        self.rows.append((kind, op, k, mat, tuple(map(float, a)), tuple(map(float, b)), tuple(map(float, r)),
                          rot.T.reshape(9), self.grp))
        return len(self.rows) - 1

    def ell(self, c, r, rot=None, k=0.0, mat=1, op=UNION):
        return self._add(ELL, op, k, mat, c, (0, 0, 0), r, rot)

    def cap(self, a, b, r0, r1=None, k=0.0, mat=1, op=UNION):
        return self._add(CAP, op, k, mat, a, b, (r0, r0 if r1 is None else r1, 0), None)

    def box(self, c, half, rot=None, rnd=0.0, k=0.0, mat=1, op=UNION):
        return self._add(BOX, op, k, mat, c, half, (rnd, 0, 0), rot)

    def cyl(self, c, radius, half_h, rot=None, rnd=0.0, k=0.0, mat=1, op=UNION):
        return self._add(CYL, op, k, mat, c, (0, 0, 0), (radius, half_h, rnd), rot)

    def tor(self, c, R, r, rot=None, k=0.0, mat=1, op=UNION):
        return self._add(TOR, op, k, mat, c, (0, 0, 0), (R, r, 0), rot)

    def cone(self, c, r_bottom, r_top, half_h, rot=None, rnd=0.0, k=0.0, mat=1, op=UNION):
        """capped cone; with rot=None its local +y is world +Y (down), so r_bottom (local -y) is the
        TOP in the world. Use upright_cone for things standing on a table."""
        return self._add(CONE, op, k, mat, c, (rnd, 0, 0), (r_bottom, r_top, half_h), rot)

    def upright_cyl(self, base, radius, height, rnd=0.0, k=0.0, mat=1, op=UNION, tilt=None):
        X, Y, Z = base
        c = (X, Y - height / 2, Z)
        return self.cyl(c, radius, height / 2, rot=tilt, rnd=rnd, k=k, mat=mat, op=op)

    def upright_cone(self, base, r_base, r_top, height, rnd=0.0, k=0.0, mat=1, op=UNION):
        X, Y, Z = base
        c = (X, Y - height / 2, Z)
        # local -y = world -Y (up) ... we want r at the base (world +Y side): local +y = world +Y
        return self.cone(c, r_top, r_base, height / 2, rot=None, rnd=rnd, k=k, mat=mat, op=op)

    def cut(self, kind, *a, **kw):
        return getattr(self, kind)(*a, op=SUB, **kw)

    def arrays(self):
        R_ = self.rows
        return (np.array([q[0] for q in R_], np.int64), np.array([q[1] for q in R_], np.int64),
                np.array([q[2] for q in R_], np.float64), np.array([q[3] for q in R_], np.int64),
                np.array([q[4] for q in R_], np.float64), np.array([q[5] for q in R_], np.float64),
                np.array([q[6] for q in R_], np.float64), np.array([q[7] for q in R_], np.float64),
                np.array([q[8] for q in R_], np.int64))

    def trace(self, centre, radius, steps=160, pad=2, light=None):
        """Ray-march the prop. centre/radius bound it (world). Returns buffers over its screen box
        (keys: x0, y0, w, h, hit, n, mat, pid, p, z, ao, sh)."""
        cx, cy, cz = centre
        # screen box of the bounding sphere (conservative)
        pts = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    q = R.T @ (np.array([sx, sy, 0.0]) * radius) + R[2] * radius * sz + np.array([cx, cy, cz])
                    pts.append(proj(*q))
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        # (a prop may stand half out of the picture: keep its whole box, within reason)
        x0 = max(-140, min(W, int(math.floor(min(xs))) - pad))
        y0 = max(-140, min(H, int(math.floor(min(ys))) - pad))
        x1 = min(W + 140, int(math.ceil(max(xs))) + pad)
        y1 = min(H + 140, int(math.ceil(max(ys))) + pad)
        w, h = max(1, x1 - x0), max(1, y1 - y0)
        kinds, ops, ks, mats, A, B, Rr, M, G = self.arrays()
        L = -(KEY if light is None else np.asarray(light, float))       # toward the light
        g = dict(x0=x0, y0=y0, w=w, h=h,
                 hit=np.zeros((h, w), np.bool_), n=np.zeros((h, w, 3)), mat=np.zeros((h, w), np.int64),
                 pid=np.full((h, w), -1, np.int64), p=np.zeros((h, w, 3)), z=np.full((h, w), np.inf),
                 ao=np.ones((h, w)), sh=np.ones((h, w)))
        _trace(x0, y0, w, h, VPX, VPY, F, CAM, R, float(cx - CAM[0]), float(cy - CAM[1]), float(cz - CAM[2]), float(radius), steps,
               kinds, ops, ks, mats, A, B, Rr, M, G, float(L[0]), float(L[1]), float(L[2]),
               g['hit'], g['n'], g['mat'], g['pid'], g['p'], g['z'], g['ao'], g['sh'])
        return g


# ---------------------------------------------------------------- styling
def lambert(n, light=None, wrap=0.0):
    L = -(KEY if light is None else np.asarray(light, float))
    v = (n * L).sum(-1)
    return np.clip((v + wrap) / (1 + wrap), 0, 1)


def bands(v, n, lo=0.0, hi=1.0, dither=0.35, yy=None, xx=None):
    """Light value -> ramp index (0..n-1); ordered dither only near the band edges."""
    u = (np.clip(v, lo, hi) - lo) / (hi - lo + 1e-9) * (n - 0.001)
    i = np.floor(u)
    f = u - i
    if dither and yy is not None:
        b = BAYER4[yy % 4, xx % 4]
        edge = np.clip((f - 0.5) / dither + 0.5, 0, 1)
        i = i + (edge > b + 0.5)
    return np.clip(i.astype(int), 0, n - 1)


def style(g, mats, light=None, dither=0.3):
    """mats: {mat_id: dict(ramp=name, amb=0.18, kd=1.0, lo=0, hi=1, spec=0, spec_pow=30, wrap=0,
    sh=0.7 (how dark the self shadow), ao=0.5, lift=0 (tone offset), rim=0)}.
    Returns (rgba, idx, v) over the box."""
    h, w = g['h'], g['w']
    yy, xx = np.mgrid[0:h, 0:w]
    yy = yy + g['y0']
    xx = xx + g['x0']
    out = np.zeros((h, w, 4), np.uint8)
    idx = np.zeros((h, w), int)
    vv = np.zeros((h, w))
    for m, o in mats.items():
        sel = g['hit'] & (g['mat'] == m)
        if not sel.any():
            continue
        rp = ramp(o['ramp'])
        n = len(rp)
        lam = lambert(g['n'], light, o.get('wrap', 0.0))
        shd = 1 - o.get('sh', 0.75) * (1 - g['sh'])
        v = o.get('amb', 0.2) + o.get('kd', 1.0) * lam * shd
        v = v * (1 - o.get('ao', 0.5) * (1 - g['ao']))
        # reflected light on the side facing away from the key (the bounce off the counter)
        if o.get('rim', 0):
            back = np.clip((g['n'] * KEY).sum(-1), 0, 1)
            v = v + o['rim'] * back ** 2
        i = bands(v, n, o.get('lo', 0.0), o.get('hi', 1.0), dither, yy, xx) + o.get('lift', 0)
        if o.get('spec', 0):
            sp = np.clip((g['n'] * -VIEW_HALF).sum(-1), 0, 1) ** o.get('spec_pow', 30)
            i = np.where(sp > 1 - o['spec'], i + o.get('spec_steps', 2), i)
        i = np.clip(i, 0, n - 1)
        idx[sel] = i[sel]
        vv[sel] = v[sel]
        pal = np.array(rp, np.uint8)
        out[sel, :3] = pal[i[sel]]
        out[sel, 3] = 255
    return out, idx, vv


def paint_idx(out, sel, ramp_name, idx):
    pal = np.array(ramp(ramp_name), np.uint8)
    i = np.clip(idx, 0, len(pal) - 1)
    out[sel, :3] = pal[i[sel]] if np.ndim(i) else pal[i]
    out[sel, 3] = 255


def step_px(rgba, y, x, n):
    """step one pixel along its ramp"""
    if not (0 <= y < rgba.shape[0] and 0 <= x < rgba.shape[1]) or rgba[y, x, 3] == 0:
        return
    rgba[y, x, :3] = pixel.step(tuple(int(v) for v in rgba[y, x, :3]), n)


def put(rgba, y, x, c):
    if 0 <= y < rgba.shape[0] and 0 <= x < rgba.shape[1]:
        rgba[y, x, :3] = PAL[c] if isinstance(c, str) else c[:3]
        rgba[y, x, 3] = 255


def selout(rgba, steps=2, lit_steps=1):
    """ash_palette's selective outline: the outline takes the colour of the part it touches, darker."""
    return AP.selout(rgba, steps=steps, lit_steps=lit_steps)


def inner_lines(rgba, z, mat, jump=0.02, steps=2):
    """Dark line where a near part crosses a far one (depth jump) or two materials meet in depth."""
    a = rgba.copy()
    h, w = z.shape
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        zz = np.full_like(z, np.inf)
        ys0, ys1 = max(0, dy), h + min(0, dy)
        xs0, xs1 = max(0, dx), w + min(0, dx)
        zz[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx] = z[ys0:ys1, xs0:xs1]
        far = np.isfinite(z) & np.isfinite(zz) & (z - zz > jump)    # we are behind the neighbour
        ys, xs = np.nonzero(far)
        for y, x in zip(ys, xs):
            c = tuple(int(v) for v in a[y, x, :3])
            a[y, x, :3] = AP.darker(c, steps)
    return a


# ---------------------------------------------------------------- layers
class Layer:
    """One exported layer: colour plus the buffers the lighting pass needs."""

    def __init__(self, name):
        self.name = name
        self.rgba = np.zeros((H, W, 4), np.uint8)
        self.z = np.full((H, W), np.inf)
        self.n = np.zeros((H, W, 3))
        self.n[..., 2] = -1
        self.p = np.zeros((H, W, 3))
        self.emit = np.zeros((H, W))           # 0..1: self-lit (fire, sky, coals)
        self.ao = np.ones((H, W))
        self.kind = np.zeros((H, W), np.int16)  # 0 empty, 1 surface, 2 outside view, 3 glass/paper glow

    def put_box(self, x0, y0, rgba, z=None, n=None, p=None, emit=None, ao=None, kind=1, depth_test=True,
                mask=None):
        """Composite a box of pixels (alpha > 0 or mask) into the layer, depth tested."""
        h, w = rgba.shape[:2]
        X0, Y0 = max(0, x0), max(0, y0)
        X1, Y1 = min(W, x0 + w), min(H, y0 + h)
        if X0 >= X1 or Y0 >= Y1:
            return
        if z is not None and p is not None:
            z = np.where(np.isfinite(z), depth_of(p), np.inf)          # (callers only say where there is something)
        sl = (slice(Y0, Y1), slice(X0, X1))
        sb = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
        a = rgba[sb]
        m = (a[..., 3] > 0) if mask is None else mask[sb]
        if z is not None and depth_test:
            m = m & (z[sb] <= self.z[sl])
        if not m.any():
            return
        full = m & (a[..., 3] == 255)
        part = m & (a[..., 3] < 255)
        dst = self.rgba[sl]
        dst[full] = a[full]
        if part.any():
            sa = a[part][:, 3:4].astype(np.float32) / 255
            dd = dst[part].astype(np.float32)
            rgb = a[part][:, :3] * sa + dd[:, :3] * (1 - sa) * (dd[:, 3:4] > 0) + a[part][:, :3] * (1 - sa) * (dd[:, 3:4] == 0)
            al = np.maximum(dd[:, 3], a[part][:, 3])
            dst[part] = np.concatenate([np.clip(rgb, 0, 255), al[:, None]], 1).astype(np.uint8)
        self.rgba[sl] = dst
        mz = full if z is not None else full
        if z is not None:
            self.z[sl][mz] = z[sb][mz]
        if n is not None:
            self.n[sl][mz] = n[sb][mz]
        if p is not None:
            self.p[sl][mz] = p[sb][mz]
        if emit is not None:
            self.emit[sl][m] = np.maximum(self.emit[sl][m], emit[sb][m])
        if ao is not None:
            self.ao[sl][mz] = ao[sb][mz]
        self.kind[sl][mz] = kind


def g_place(layer, g, rgba, emit=None, kind=1):
    """put a traced + styled prop into a layer"""
    layer.put_box(g['x0'], g['y0'], rgba, z=g['z'], n=g['n'], p=g['p'], emit=emit, ao=g['ao'], kind=kind)


def pad_box(g, rgba, p=1):
    """grow the traced buffers by p px on every side (room for the outline)"""
    h, w = rgba.shape[:2]
    out = np.zeros((h + 2 * p, w + 2 * p, 4), np.uint8)
    out[p:p + h, p:p + w] = rgba
    g2 = dict(g)
    g2['x0'], g2['y0'], g2['w'], g2['h'] = g['x0'] - p, g['y0'] - p, w + 2 * p, h + 2 * p
    for k in ('hit', 'mat', 'pid', 'z', 'ao', 'sh', 'n', 'p'):
        a = g[k]
        fill = {'hit': False, 'mat': 0, 'pid': -1, 'z': np.inf, 'ao': 1.0, 'sh': 1.0}.get(k, 0.0)
        b = np.full((h + 2 * p, w + 2 * p) + a.shape[2:], fill, a.dtype)
        b[p:p + h, p:p + w] = a
        g2[k] = b
    return g2, out


def outline_into(g, rgba, steps=2, lit_steps=1):
    """Selective outline round a traced prop; the new outline pixels take the depth / normal /
    world point of the part they wrap (so the lighting and the depth test treat them as its edge)."""
    from scipy import ndimage
    out = selout(rgba, steps, lit_steps)
    new = (out[..., 3] > 0) & ~g['hit']
    if new.any():
        idx = ndimage.distance_transform_edt(~g['hit'], return_distances=False, return_indices=True)
        for k in ('z', 'n', 'p', 'ao', 'mat', 'pid'):
            a = g[k]
            a2 = a[idx[0], idx[1]]
            a[new] = a2[new]
        g['hit'] = g['hit'] | new
    return out


def text_runes(rgba, x, y, s, c, script='rune'):
    """3x5 runes straight into an RGBA array"""
    cx = x
    for ch in s.upper():
        gph = pixel.glyph_of(ch, script)
        for gy, row in enumerate(gph):
            for gx, v in enumerate(row):
                if v == '#':
                    put(rgba, y + gy, cx + gx, c)
        cx += 4
    return cx


def poly_mask(h, w, pts):
    """bool mask of a polygon (pixel centres)"""
    from PIL import Image, ImageDraw
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in pts], fill=255)
    return np.array(im) > 0


def stroke(rgba, pts, c, close=False):
    """pixel-perfect polyline (single px, no doubled corners)"""
    pp = list(pts) + ([pts[0]] if close else [])
    done = []
    for (x0, y0), (x1, y1) in zip(pp[:-1], pp[1:]):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            if not done or done[-1] != (x0, y0):
                done.append((x0, y0))
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy
    keep = []
    for i, p in enumerate(done):
        if 0 < i < len(done) - 1:
            a, b = done[i - 1], done[i + 1]
            if abs(a[0] - b[0]) == 1 and abs(a[1] - b[1]) == 1 and (p[0] == a[0] or p[0] == b[0]):
                continue
        keep.append(p)
    for (x, y) in keep:
        if callable(c):
            cc = c(x, y)
            if cc is not None:
                put(rgba, y, x, cc)
        else:
            put(rgba, y, x, c)
    return keep


def smooth_path(pts, n=12):
    pts = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(len(p1))))
    out.append(tuple(pts[-2]))
    return out


def hash2(x, y, s=0.0):
    h = np.sin(np.asarray(x) * 127.1 + np.asarray(y) * 311.7 + s * 74.7) * 43758.5453
    return h - np.floor(h)
