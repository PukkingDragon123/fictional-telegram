"""The Ashwood lumber hut: the woodcutter's cabin and shop at the foot of a Wrung Ash.

The first place of the Ashwood Forest. A woodcutter lives here in a sturdy cabin of ash logs and
planks; he sells the forest's wood and bark, the pale violet-amber syrup he taps from the ashen
trees, and the mushrooms that grow on his logs. Three scenes, each 640 x 360 and layered so that
things move and can be clicked:

  outside   the cabin in its clearing (this module): log walls with saddle-notched corners, a
            bark-shingle roof with moss and fallen leaves, an outside stone chimney smoking, a porch
            with lanterns, a hanging carved sign, the chopping block with the axe in it, a sawhorse
            with a half-sawn log, the woodpile, bark bundles, sap taps on two ashen trees with
            buckets catching syrup, the syrup kettle steaming over a fire, mushroom logs by the step
  inside    the shop (ash_hut_inside.py)
  backyard  the storage yard behind (ash_hut_yard.py)

The cabin speaks the teahouse's building language (menu_teahouse.py): the same oblique 3/4 view,
textures laid onto the walls with an exact affine map, a ray-marched roof, shade traced toward the
sun. The Wrung Ash is marched too: three strands of wood wrung round each other like a twisted
cloth, unravelling at the foot into stilt roots and at the crown into three limbs, a violet
heartwood scar glowing where the tribe cut into it.

Only ash_palette's ramps (and the pack's) are used; light from the upper left; every sprite gets
the selective outline. Leaves, moss, ferns, grass and mushrooms are the hand-drawn stamps of
ash_kit, placed by hand.

    python3 ash_house.py              # all three scenes, the goods' icons, shop.json and shop.html
    python3 ash_house.py outside      # just the outside scene
"""
import json
import math
import os
import random
import sys

import numpy as np
from numba import njit
from PIL import Image
from scipy import ndimage

import pixel
import ash_palette as AP
from pixel import Canvas, PAL, RAMPS, LOOKUP, step
import woodgrain as WG
import counter as CT
import ash_kit as K
from ash_kit import (group_canvas, spray_canvas, N, FPS, BAYER4, A_, B_, P, Pi, Scene, plane, tube, tone, hsh, _h2, name_step, char_timber,
                     ash_planks, rope_wrap, spirit_spiral, bark_net, bark_tones, flank, fibre_bark, peeled_pole,
                     rope_shade, spline, limb, wind, sway, warm, world_from_screen, SUN, FORM_LIGHT, stamp,
                     stamp_canvas, clump_canvas, outlined)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_ROOT = os.path.join(HERE, '..', 'ashwood_forest')
HUT_DIR = os.path.join(OUT_ROOT, 'hut')
W, H = 640, 360
SX0, SY0 = 196, 300          # screen position of the world origin: the cabin's front-left corner at the ground
K.set_origin(SX0, SY0)

# ---------------------------------------------------------------- the cabin's measures (world units = px)
FLOOR = 12                   # porch and floor
BX0, BX1 = 0, 222            # the cabin along the front
BZ0, BZ1 = 0, 64             # front to back
LOG_H = 6                    # one wall log
WALL_TOP = FLOOR + 66
EAVE = WALL_TOP + 3          # roof surface at the eave
EAVE_T = 4
EZ0, EZ1 = -32, 78           # eaves, front (over the porch) and back
EX0, EX1 = -8, 232           # verges, left and right
PITCH = 0.62
RIDGE_Z = (EZ0 + EZ1) / 2
RIDGE_Y = EAVE + PITCH * (RIDGE_Z - EZ0)
RIDGE_R = 3.0
SAG = 6.0                    # the ridge has sagged in the middle with the years
CHIM = (-24.0, -8.0, 22.0, 38.0, 140.0)    # outside stone chimney: x0, x1, z0, z1, top
VZ0 = -26                    # porch front edge
VX0, VX1 = -6, 228
WINDOW = (12, 46, FLOOR + 22, FLOOR + 46)  # x0, x1, sill, head
DOOR = (62, 88, FLOOR + 48)                # x0, x1, head
PANEL = (94, 120)                          # the planked stretch (where the salamander climbs)
HATCH = (128, 162, FLOOR + 22, FLOOR + 46) # the shop hatch: x0, x1, sill, head
STEPS = [(56.0, 94.0, 8.0, -26.0, -34.0), (54.0, 96.0, 4.0, -34.0, -42.0)]   # x0, x1, top y, z0, z1
POSTS = [(-3.0, -24.0), (54.0, -24.0), (225.0, -24.0)]
WINDOW2 = (174, 196, FLOOR + 28, FLOOR + 46)  # a small window by the corner

# the Wrung Ash behind the cabin
TX, TZ = 232.0, 84.0
TREE_SPECIES = 'Wrung Ash (Fraxinus torta spiritus)'
# The tree: three strands of wood wrung round each other like a twisted cloth. At the foot they
# unravel and arch down into the ground as stilt roots; at the crown they part into three limbs.
# Where the tribe cut into the heart of the front strand, the wound still glows violet.
TW_PITCH = 30.0              # height for one radian of twist
RS0 = 12.0                   # a strand's radius
C0 = 7.0                     # how far each strand sits off the axis where they are wrung tight
YB, KB = 50.0, 33.0          # below YB the strands splay out into stilt roots (KB: how far at the ground)
YT, KT = 176.0, 15.0         # above YT they part toward the limbs
TRUNK_TOP = 206.0
ROPE_Y = 101.0               # the sacred rope round the trunk
SCAR = (146.0, 192.0, 3.6)   # the violet heartwood scar on strand 0: from y, to y, half width (px)


@njit(cache=True)
def tw(y):
    """The twist: angle of strand 0 round the axis at height y."""
    return (y - 168.0) / TW_PITCH - 2.03


@njit(cache=True)
def trunk_axis(y):
    """Centre of the trunk at height y: it leans a little toward the house as it climbs."""
    return TX - 4.0 * math.sin(min(max(y, 0.0), 260.0) / 120.0), TZ


@njit(cache=True)
def strand_c(y):
    c = C0
    if y < YB:
        c += KB * (1.0 - y / YB) ** 2
    if y > YT:
        c += KT * ((y - YT) / (TRUNK_TOP - YT)) ** 2
    return c


@njit(cache=True)
def strand_r(y, k):
    r = RS0 + 0.8 * math.sin(y / 23.0 + k * 2.0) + 0.5 * math.sin(y / 9.0 + k)
    if y < YB:
        r -= 2.6 * (1.0 - y / YB)
    if y < 5.0:
        r += 3.5 * (1.0 - y / 5.0) ** 2          # each root foot flares into the soil
    if y > YT:
        r -= 2.5 * (y - YT) / (TRUNK_TOP - YT)
    return r


@njit(cache=True)
def strand_field(x, y, z):
    """(signed distance to the nearest strand, its index, distance to the second nearest)."""
    cx, cz = trunk_axis(y)
    c = strand_c(y)
    t = tw(y)
    best, second, bk = 1e9, 1e9, -1
    for k in range(3):
        a = t + k * 2.0943951
        sx, sz = cx + c * math.cos(a), cz + c * math.sin(a)
        d = math.sqrt((x - sx) ** 2 + (z - sz) ** 2) - strand_r(y, k)
        if d < best:
            second = best
            best, bk = d, k
        elif d < second:
            second = d
    # the sacred rope binds the strands: a round band over the bundle
    if abs(y - ROPE_Y) < 2.6:
        dd = math.sqrt((x - cx) ** 2 + (z - cz) ** 2) - (c + RS0 + 0.2)
        if dd < best:
            best, bk = dd, 3
    return best, bk, second


# ---------------------------------------------------------------- roof + trunk + chimney: the march



@njit(cache=True)
def _in_trunk(x, y, z):
    if y < -2.0 or y > TRUNK_TOP:
        return False
    cx, cz = trunk_axis(y)
    dx, dz = x - cx, z - cz
    if abs(dx) > 62.0 or abs(dz) > 62.0:
        return False
    return strand_field(x, y, z)[0] < 0.0


# ---------------------------------------------------------------- the march: roof, chimney, trunk
F_FRONT, F_BACK, F_FASCIA, F_VERGE, F_GABLE, F_RIDGE, F_RIDGE_END = 1, 2, 10, 11, 25, 30, 32
F_CHIM, F_CHIM_L, F_CHIM_TOP, F_TRUNK = 40, 41, 42, 60


@njit(cache=True)
def _roof_top(x, z):
    m = min(z - EZ0, EZ1 - z)
    u = min(1.0, max(0.0, (x - EX0) / (EX1 - EX0)))
    return EAVE + PITCH * m - SAG * math.sin(math.pi * u) * (m / (RIDGE_Z - EZ0))


@njit(cache=True)
def _ridge_sag(x):
    u = min(1.0, max(0.0, (x - EX0) / (EX1 - EX0)))
    return SAG * math.sin(math.pi * u)


def sag_np(X):
    """The ridge's sag at world x (numpy)."""
    return SAG * np.sin(np.pi * np.clip((X - EX0) / (EX1 - EX0), 0, 1))


@njit(cache=True)
def _inside(x, y, z):
    """0 none, 1 roof shell, 2 the attic under it, 3 ridge log, 4 chimney, 6 trunk."""
    if _in_trunk(x, y, z):
        return 6
    cx0, cx1, cz0, cz1, ctop = CHIM
    if cx0 <= x <= cx1 and cz0 <= z <= cz1 and 0.0 <= y <= ctop:
        return 4
    if cx0 - 1.5 <= x <= cx1 + 1.5 and cz0 - 1.5 <= z <= cz1 + 1.5 and ctop - 2.5 <= y <= ctop:
        return 4
    if EX0 - 1.0 <= x <= EX1 + 1.0:
        rt = EAVE + PITCH * (RIDGE_Z - EZ0) - _ridge_sag(x)
        dy = y - (rt + RIDGE_R * 0.3)
        if dy * dy + (z - RIDGE_Z) ** 2 <= RIDGE_R * RIDGE_R:
            return 3
    if not (EX0 <= x <= EX1 and EZ0 <= z <= EZ1):
        return 0
    top = _roof_top(x, z)
    if top - EAVE_T <= y <= top:
        return 1
    if BX0 <= x <= BX1 and BZ0 <= z <= BZ1 and WALL_TOP <= y < top - EAVE_T:
        return 2
    return 0


@njit(cache=True)
def _march(sx0, sy0, w, h, z0, z1, dz):
    out_f = np.zeros((h, w), np.int32)
    out_p = np.zeros((h, w, 3))
    nz = int((z1 - z0) / dz)
    for j in range(h):
        for i in range(w):
            X0 = sx0 + i + 0.5 - SX0
            Y0 = SY0 - (sy0 + j + 0.5)
            px, py, pz = 0.0, 0.0, 0.0
            for k in range(nz):
                z = z0 + k * dz
                x = X0 + A_ * z
                y = Y0 - B_ * z
                s = _inside(x, y, z)
                if s != 0:
                    f = 0
                    if s == 6:
                        f = F_TRUNK
                    elif s == 4:
                        cx0, cx1, cz0, cz1, ctop = CHIM
                        if k > 0 and py > ctop - 0.02:
                            f = F_CHIM_TOP
                        elif k > 0 and px < cx0 - 0.0 and y < ctop - 2.5:
                            f = F_CHIM_L
                        elif k > 0 and px < cx0 - 1.5:
                            f = F_CHIM_L
                        else:
                            f = F_CHIM
                    elif s == 3:
                        f = F_RIDGE_END if px < EX0 - 1.0 else F_RIDGE
                    elif s == 2:
                        f = F_GABLE
                    else:
                        top = _roof_top(x, z)
                        if k > 0 and py > _roof_top(px, pz) and EX0 <= px <= EX1 and EZ0 <= pz <= EZ1:
                            f = F_FRONT if z < RIDGE_Z else F_BACK
                        elif y > top - 0.3:
                            f = F_FRONT if z < RIDGE_Z else F_BACK
                        elif pz < EZ0:
                            f = F_FASCIA
                        else:
                            f = F_VERGE
                    out_f[j, i] = f
                    out_p[j, i, 0] = x
                    out_p[j, i, 1] = y
                    out_p[j, i, 2] = z
                    break
                px, py, pz = x, y, z
    return out_f, out_p


def march():
    return _march(0.0, 0.0, W, H, -60.0, 150.0, 0.05)


_MARCH = {}


def march_cached():
    if 'm' not in _MARCH:
        path = os.environ.get('ASH_HUT_MARCH')
        if path and os.path.exists(path):
            d = np.load(path)
            _MARCH['m'] = (d['f'], d['p'])
        else:
            _MARCH['m'] = march()
            if path:
                np.savez_compressed(path, f=_MARCH['m'][0], p=_MARCH['m'][1])
    return _MARCH['m']


# ---------------------------------------------------------------- sunlight
@njit(cache=True)
def _solid_all(x, y, z):
    s = _inside(x, y, z)
    if s != 0 and s != 6:
        return True
    if BX0 <= x <= BX1 and BZ0 <= z <= BZ1 and 0.0 <= y <= WALL_TOP + 6.0:
        return True
    if VX0 <= x <= VX1 and VZ0 <= z <= 0.0 and 0.0 <= y <= FLOOR:
        return True
    return False


@njit(cache=True)
def _shadowed(pts, lx, ly, lz, tmax):
    n = pts.shape[0]
    out = np.zeros(n, np.bool_)
    for i in range(n):
        x, y, z = pts[i, 0], pts[i, 1], pts[i, 2]
        t = 1.2
        while t < tmax:
            if _solid_all(x + lx * t, y + ly * t, z + lz * t):
                out[i] = True
                break
            t += 0.5
    return out


def shadowed(pts, sun=None, tmax=170.0):
    sun = SUN if sun is None else sun
    pts = np.ascontiguousarray(np.asarray(pts, float).reshape(-1, 3))
    return _shadowed(pts, sun[0], sun[1], sun[2], tmax)


def shade_part(sc, part, n=-1):
    """Step every pixel of `part` the sun cannot reach one tone down."""
    ys, xs = np.nonzero(sc.part == part)
    if not len(ys):
        return
    pts = world_from_screen(xs + 0.5, ys + 0.5, sc.z[ys, xs])
    sh = shadowed(pts)
    for y, x in zip(ys[sh], xs[sh]):
        sc.rgb[y, x] = step(tuple(int(v) for v in sc.rgb[y, x]), n)


# ---------------------------------------------------------------- the roof
SH_COURSE = 4.0


def _shingles(U, Q, salt, lift=0):
    """Ramp index (ashsoil) of a bark-shingle roof pixel. U: along the course (px), Q: up the slope
    (screen rows from the eave). Each course is a row of shingles of their own widths, the joints
    staggered from the course below; a shingle is lit on its left edge and along its butt, shaded
    under the butt of the course above and at its right edge; each has its own tone, a few are
    darker replacements, a few have curled corners."""
    qi = np.floor(Q / SH_COURSE).astype(np.int64)
    r = np.floor(np.mod(Q, SH_COURSE)).astype(int)          # 0 = the butt (lower edge) .. top
    # shingle edges: a run of widths 4..8 per course, with an offset per course
    off = (_h2(qi, 1, salt) * 7).astype(np.int64)
    Ui = np.floor(U).astype(np.int64) + off
    # widths from a hash of a coarse cell; split each 12 px cell into 2 shingles at a hashed point
    cell = np.floor_divide(Ui, 12)
    cut = 4 + (_h2(cell, qi, salt + 2) * 5).astype(np.int64)        # 4..8
    inc = np.mod(Ui, 12)
    sid = cell * 2 + (inc >= cut)
    left = np.where(inc >= cut, cut, 0)
    right = np.where(inc >= cut, 12, cut)
    k = inc - left                                                  # 0 at the shingle's left edge
    wdt = right - left
    t = 3 + lift + np.round((_h2(sid, qi, salt + 5) - 0.5) * 1.6).astype(int)   # each shingle its own tone
    idx = t.copy()
    idx = np.where(k == 0, t + 1, idx)                              # lit left edge
    idx = np.where(k == wdt - 1, t - 1, idx)                        # shaded right edge
    idx = np.where(r == 0, t + 1, idx)                              # the butt catches the light
    idx = np.where((r == 0) & (k == wdt - 1), t, idx)
    idx = np.where(r == int(SH_COURSE) - 1, t - 2, idx)              # shade under the course above
    idx = np.where((r == int(SH_COURSE) - 1) & (k == 0), t - 1, idx)
    # bark texture: a short dark fleck down the middle of wider shingles
    idx = np.where((r == 1) & (k == wdt // 2) & (wdt > 5) & (_h2(sid, qi, salt + 7) < 0.5), t - 1, idx)
    # replaced shingles (darker, cooler) and curled corners
    rep = _h2(sid, qi, salt + 9) < 0.05
    idx = np.where(rep & (r < int(SH_COURSE) - 1), np.where(k == 0, 2, 1) + lift, idx)
    curl = (_h2(sid, qi, salt + 11) < 0.1) & (r == 0) & (k == wdt - 1)
    idx = np.where(curl, 0, idx)
    # lifted shingles: the butt stands proud, bright, and throws a dark line on the course below
    lifted = _h2(sid, qi, salt + 15) < 0.06
    idx = np.where(lifted & (r == 0), t + 2, idx)
    idx = np.where(lifted & (r == 1), t + 1, idx)
    # missing shingles: a dark hole to the boards under them, the edge of the next one lit
    gone = _h2(sid, qi, salt + 13) < 0.035
    idx = np.where(gone & (r < int(SH_COURSE) - 1), 0, idx)
    idx = np.where(gone & (r < int(SH_COURSE) - 1) & (k == 0), 1, idx)
    # split shingles: a dark crack down one
    split = (_h2(sid, qi, salt + 17) < 0.07) & (k == (wdt * 2) // 3) & (r > 0)
    idx = np.where(split, t - 2, idx)
    return idx, qi, sid, r, k




# ---------------------------------------------------------------- the trunk
@njit(cache=True)
def trunk_geom(pts):
    """Per point: unit normal (3), strand index, angle round that strand, strand radius,
    gap to the next strand (how deep in a crease), the strand's material angle (twist removed)."""
    n = pts.shape[0]
    out = np.zeros((n, 9))
    e = 0.4
    for i in range(n):
        x, y, z = pts[i, 0], pts[i, 1], pts[i, 2]
        gx = strand_field(x + e, y, z)[0] - strand_field(x - e, y, z)[0]
        gy = strand_field(x, y + e, z)[0] - strand_field(x, y - e, z)[0]
        gz = strand_field(x, y, z + e)[0] - strand_field(x, y, z - e)[0]
        L = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9
        d, k, d2 = strand_field(x, y, z)
        cx, cz = trunk_axis(y)
        c = strand_c(y)
        t = tw(y)
        kk = k if k < 3 else 0
        a = t + kk * 2.0943951
        sx, sz = cx + c * math.cos(a), cz + c * math.sin(a)
        al = math.atan2(z - sz, x - sx)
        out[i, 0] = gx / L
        out[i, 1] = gy / L
        out[i, 2] = gz / L
        out[i, 3] = k
        out[i, 4] = al
        out[i, 5] = strand_r(y, kk)
        out[i, 6] = d2 - d
        m = al - a                                   # 0 = the strand's outer face
        out[i, 7] = math.atan2(math.sin(m), math.cos(m))
        out[i, 8] = math.atan2(z - cz, x - cx)
    return out


def shade_trunk(f, p, shadow_mask=None):
    """Names for every trunk pixel the march found, plus the scar's pixels (for its glow)."""
    h, w = f.shape
    names = np.full((h, w), '', object)
    m = f == F_TRUNK
    ys, xs = np.nonzero(m)
    pts = np.ascontiguousarray(p[ys, xs])
    g = trunk_geom(pts)
    nrm, k, al, rs, gap, mat = g[:, :3], g[:, 3].astype(int), g[:, 4], g[:, 5], g[:, 6], g[:, 7]
    Y = pts[:, 1]
    lam = nrm @ SUN
    lamf = nrm @ FORM_LIGHT
    # bark coordinates on each strand, twist removed, so the fibres run along the wrung strands
    u = mat * rs + k * 40.0
    v = Y
    fis, crest = bark_net(u, v, 2.0, lam=6.8, slope=0.075, w=0.37)
    val = np.clip(0.47 + 0.62 * lamf, 0, 1)
    val -= 0.25 * np.clip(1 - Y / 22.0, 0, 1)                        # the feet, damp and dark
    if shadow_mask is not None:
        val = np.where(shadow_mask[ys, xs], val - 0.28, val)
    crease = gap < 1.6                                              # where two strands press together
    val = np.where(crease, val - 0.3, val)
    out = bark_tones(val, fis, crest)
    out[crease & (gap < 0.7)] = 'char0'
    out[crease & (gap >= 0.7)] = np.where(val[crease & (gap >= 0.7)] > 0.3, 'char2', 'char1')
    # the rope band
    rope = k == 3
    q = np.mod(np.floor(g[rope, 8] * 22.0 + Y[rope] * 1.0), 4)
    rv = val[rope]
    rr = np.where(q == 0, 'paper1', np.where(rv > 0.6, 'paper3', 'paper2'))
    rr = np.where((q == 0) & (rv > 0.7), 'paper2', rr)
    rr = np.where(rv < 0.3, np.where(q == 0, 'paper0', 'paper1'), rr)
    out[rope] = rr
    # the scar: on strand 0, where the tribe cut into the heart. Torn bark lips, the heartwood still
    # violet, its grain running up the strand, the core glowing
    y0s, y1s, hw = SCAR
    tt = np.clip((Y - y0s) / (y1s - y0s), 0, 1)
    half = hw * np.sin(np.pi * tt) ** 0.7 * (1 + 0.15 * np.sin(Y / 5.0))
    au = np.abs(mat) * rs
    on0 = (k == 0) & (Y > y0s) & (Y < y1s)
    scar = on0 & (au < half)
    lip = on0 & (au >= half) & (au < half + 1.3)
    cu = au / np.maximum(half, 0.5)
    grain = np.mod(np.floor(mat * rs * 1.4 + 0.15 * Y), 3) == 0
    sv = np.where(cu < 0.28, 3, np.where(cu < 0.62, 2, 1))
    sv = np.where(grain & (cu > 0.3), sv - 1, sv)
    sv = np.where(cu > 0.85, 0, sv)
    out[scar] = np.array([f'spirit{i}' for i in np.clip(sv[scar], 0, 5)], object)
    out[lip & (mat < 0)] = 'ash7'                                   # the torn lip, lit on the left
    out[lip & (mat >= 0)] = 'char0'
    names[ys, xs] = out
    core = np.zeros((h, w), bool)
    core[ys[scar & (cu < 0.3)], xs[scar & (cu < 0.3)]] = True
    near = np.zeros((h, w), bool)
    near[ys[on0 & (au < half + 7) & ~scar & ~lip], xs[on0 & (au < half + 7) & ~scar & ~lip]] = True
    # the fibres stand proud: the ridge left of a fissure turns into shade, the one right of it is lit
    F = np.zeros((h, w), bool)
    F[ys[fis], xs[fis]] = True
    flank(names, m & ~F, F)
    # the glow of the scar warms the bark round it violet (ash -> the lilac greys of the same value)
    for y_, x_ in zip(*np.nonzero(near)):
        nm = names[y_, x_]
        if nm.startswith('ash') and not nm.startswith('ashsoil') and not nm.startswith('ashleaf'):
            i = int(nm[3:])
            if (x_ + y_) % 2 == 0 or i <= 4:
                names[y_, x_] = f'ashleaf{min(6, max(0, i - 1))}'
    return names, core




# ---------------------------------------------------------------- the roof, gable, ridge, chimney
def chimney_textures(rng):
    """Front and left faces of the outside chimney, laid stone by stone (counter._rock), the left face
    a step lighter in the sun; soot at the top. Rows count down from the top (y = CTOP)."""
    cx0, cx1, cz0, cz1, top = CHIM
    hgt = int(top) + 2
    out = []
    for wdt, lift in (int(cx1 - cx0) + 1, 0), (int((cz1 - cz0) / 2) + 1, 1):
        cv = Canvas(wdt, hgt)
        cv.rect(0, 0, wdt, hgt, 'stone0')
        y = 3
        while y < hgt:
            rh = rng.randint(4, 6) if y < hgt - 30 else rng.randint(5, 7)
            x = -rng.randint(0, 4)
            while x < wdt:
                sw = rng.randint(5, 8) if lift == 0 else rng.randint(3, 5)
                ramp = CT.WARM_STONE if rng.random() < 0.12 else CT.STONE
                if lift:
                    ramp = ramp[1:] + ramp[-1:]
                if sw - 1 >= 4 and rh - 1 >= 4:
                    CT._rock(cv, rng, x, y, sw - 1, rh - 1, ramp)
                else:
                    for yy in range(rh - 1):
                        for xx in range(sw - 1):
                            i = 2 + (1 if yy == 0 or xx == 0 else 0) - (1 if yy == rh - 2 or xx == sw - 2 else 0)
                            cv.px(x + xx, y + yy, ramp[max(0, min(len(ramp) - 1, i))])
                x += sw
            y += rh
        cv.rect(0, 0, wdt, 3, 'stone3' if lift else 'stone2')                 # the cap slab
        cv.hline(0, wdt - 1, 0, 'stone4')
        cv.hline(0, wdt - 1, 3, 'stone0')
        for yy in range(4, 12):                                               # soot
            for xx in range(wdt):
                if BAYER4[yy % 4][xx % 4] > (yy - 4) / 8.0:
                    cv.shift(xx, yy, -1)
        out.append(cv)
    return out


def shade_roof(f, p, rng):
    h, w = f.shape
    X, Y, Z = p[..., 0], p[..., 1], p[..., 2]
    names = np.full((h, w), '', object)

    def put(m, idx, ramp):
        n = len(RAMPS[ramp])
        idx = np.clip(idx, 0, n - 1)
        for i in range(n):
            names[m & (idx == i)] = f'{ramp}{i}'

    # the front slope: bark shingles, lighter toward the sun, darker under the ridge
    m = f == F_FRONT
    d = Z - EZ0
    q = PITCH * d + 0.25 * d
    idx, qi, sid, r, k = _shingles(X - EX0, q, 1)
    tonev = 0.45 - 0.8 * (X - EX0) / (EX1 - EX0) + 0.6 * (_h2(sid, qi, 13) - 0.5)
    idx = np.where((tonev > 0.45) & (r > 0) & (r < 3), idx + 1, idx)
    idx = np.where((tonev < -0.35) & (r > 0), idx - 1, idx)
    idx = np.where((RIDGE_Y - (EAVE + PITCH * d)) < 3.0, idx - 1, idx)
    # weathered: patches where the shingles have gone grey and soft (the moss gets in there)
    old = (WG.noise2(X / 23.0, Z / 11.0, 4.0) > 0.62) & (r > 0)
    idx = np.where(old, idx - 1, idx)
    put(m, idx, 'ashsoil')
    put(f == F_BACK, np.full((h, w), 2), 'ashsoil')
    # the front edge: three layers of shingle butts, the fascia, the rafter ends
    m = f == F_FASCIA
    if m.any():
        t = EAVE + PITCH * (Z - EZ0) - Y
        along = X - EX0
        sk = np.floor(np.mod(along + 3 * np.floor(t), 7.0)).astype(int)
        idx = np.where(np.floor(t) == 0, 4, 3)
        idx = np.where(sk == 0, idx - 2, idx)
        idx = np.where(np.floor(t) == 2, idx - 1, idx)
        put(m & (t < 2.4), idx, 'ashsoil')
        names[m & (t >= 2.4)] = 'char2'
        names[m & (t >= 2.4) & (t < 3.0)] = 'ash3'
    # the verge: a charred barge board, carved spirit marks inlaid violet along it
    m = f == F_VERGE
    if m.any():
        t = EAVE + PITCH * np.minimum(Z - EZ0, EZ1 - Z) - Y
        names[m] = 'char2'
        names[m & (t < 0.9)] = 'ash4'
        names[m & (t >= 0.9) & (t < 1.6)] = 'ash3'
        names[m & (t >= 3.2)] = 'char1'
        inl = m & (t >= 1.6) & (t < 2.6) & (np.mod(Z + 2.0, 10.0) < 1.6)
        names[inl] = 'spirit2'
    # the gable: vertical silver boards in the shade of the verge, a round vent with a carved eye
    m = f == F_GABLE
    if m.any():
        under = EAVE + PITCH * np.minimum(Z - EZ0, EZ1 - Z) - EAVE_T - Y
        bt = 6 - (_h2(np.floor(Z / 6.0), 3, 5) < 0.3).astype(int)
        idx = np.where(np.mod(Z, 6.0) < 1.0, bt - 3, bt)
        idx = np.where(np.mod(Z, 6.0) >= 4.0, bt + 1, idx)
        put(m, idx, 'ash')
        names[m & (under < 2.5)] = 'ash3'
        names[m & (under < 1.2)] = 'char1'
        names[m & (Y < WALL_TOP + 2.0)] = 'char2'
        names[m & (Y >= WALL_TOP + 2.0) & (Y < WALL_TOP + 3.0)] = 'ash4'
        ez, ey = RIDGE_Z + 2.0, WALL_TOP + 15.0
        du, dv = (Z - ez) / 2.0, (Y - ey)
        rr = np.hypot(du * 1.0, dv * 1.0)
        names[m & (rr < 5.0)] = 'char1'
        names[m & (rr < 4.0)] = 'ashsoil1'
        names[m & (rr < 4.0) & (np.abs(dv) < 0.6)] = 'ash3'
        names[m & (rr < 4.0) & (np.abs(du) < 0.6)] = 'ash3'
        names[m & (rr >= 4.0) & (rr < 5.0) & (du < 0) & (dv > 0)] = 'ash6'
        eye = m & (np.hypot(du / 3.0, (dv - 8.5) / 1.6) < 1.0)
        names[eye] = 'ash6'
        names[eye & (np.hypot(du, dv - 8.5) < 1.2)] = 'spirit3'
        names[m & (np.abs(np.hypot(du / 3.0, (dv - 8.5) / 1.6) - 1.15) < 0.15)] = 'char1'
    # the ridge: a peeled log with rope bands
    m = (f == F_RIDGE) | (f == F_RIDGE_END)
    if m.any():
        rtop = EAVE + PITCH * (RIDGE_Z - EZ0) + RIDGE_R * 0.3 - sag_np(X)
        ny = (Y - rtop) / RIDGE_R
        nz = (Z - RIDGE_Z) / RIDGE_R
        lam = np.clip(ny * 0.75 - nz * 0.55 + 0.25, -1, 1)
        idx = np.where(lam > 0.75, 5, np.where(lam > 0.35, 4, np.where(lam > -0.05, 3, np.where(lam > -0.45, 2, 1))))
        put(m, idx, 'ash')                                  # weathered grey, not the peeled white it was
        bx = np.mod(X - 6.0, 26.0)
        band = m & (bx < 3.0)
        names[band] = np.where(lam[band] > 0.3, 'paper2', 'paper1')
        names[band & (bx >= 2.0)] = 'paper0'
        end = f == F_RIDGE_END
        rrr = np.hypot(ny, nz)
        names[end] = 'ash6'
        names[end & (np.mod(rrr * 3.2, 1.0) < 0.35)] = 'ash4'
        names[end & (rrr > 0.85)] = 'char1'
    # the chimney's stones
    texF, texL = CHIM_TEX
    cx0, cx1, cz0, cz1, ctop = CHIM
    for face, tex in ((F_CHIM, texF), (F_CHIM_L, texL)):
        m = f == face
        ys, xs = np.nonzero(m)
        u = (X[ys, xs] - cx0) if face == F_CHIM else (cz1 - Z[ys, xs]) / 2.0
        v = ctop + 2 - Y[ys, xs]
        ui = np.clip(np.floor(u).astype(int), 0, tex.w - 1)
        vi = np.clip(np.floor(v).astype(int), 0, tex.h - 1)
        for y_, x_, a, b in zip(ys, xs, ui, vi):
            names[y_, x_] = LOOKUP_NAME[tuple(int(c) for c in tex.a[b, a, :3])]
    m = f == F_CHIM_TOP
    if m.any():
        cxm, czm = (cx0 + cx1) / 2, (cz0 + cz1) / 2
        names[m] = 'stone3'
        hole = m & (np.abs(X - cxm) < 4.5) & (np.abs(Z - czm) < 4.5)
        names[hole] = 'char0'
        names[hole & (Z > czm + 2.0)] = 'char1'
    return names


LOOKUP_NAME = {}
for _r, _cols in RAMPS.items():
    for _i, _c in enumerate(_cols):
        LOOKUP_NAME.setdefault(tuple(_c), f'{_r}{_i}')
LOOKUP_NAME[tuple(PAL['ink'])] = 'ink'
CHIM_TEX = chimney_textures(random.Random(5))


# ---------------------------------------------------------------- the log walls
def log_band(cv, rng, x0, x1, y0, lit=0, seed=0.0, bark=0.25):
    """One wall log across x0..x1 with its top at row y0 (LOG_H rows): rounded light (lit top, shaded
    underside, a dark chink below), the grain along it, checks, knots, a strip of bark left on."""
    prof_ = [6, 6, 5, 5, 4, 2]
    for k, t in enumerate(prof_):
        for x in range(x0, x1):
            cv.px(x, y0 + k, tone('ash', t + lit))
    WG.grain_pass(cv, x0, y0 + 1, x1, y0 + 5, 'h', seed=seed, board=4, contrast=0.45, ramps=('ash',))
    # a strip of bark left on: darker, fissured along the log
    if rng.random() < bark:
        bx0 = rng.randint(x0, max(x0, x1 - 20))
        bx1 = min(x1, bx0 + rng.randint(10, 26))
        for x in range(bx0, bx1):
            for k in (1, 2, 3, 4):
                c = 3 + lit + (1 if k == 1 else 0) - (1 if k == 4 else 0)
                if hsh(x // 3, k, int(seed)) < 0.22:
                    c = 1
                cv.px(x, y0 + k, tone('ash', c))
    # checks (drying cracks) and knots
    for _ in range((x1 - x0) // 40 + 1):
        if rng.random() < 0.6:
            cx = rng.randint(x0 + 2, max(x0 + 3, x1 - 12))
            ln = rng.randint(5, 11)
            for x in range(cx, min(x1, cx + ln)):
                cv.px(x, y0 + 3, tone('ash', 2 + lit))
            cv.px(cx, y0 + 2, tone('ash', 6 + lit))
    for _ in range((x1 - x0) // 50 + 1):
        if rng.random() < 0.5:
            kx = rng.randint(x0 + 2, max(x0 + 3, x1 - 4))
            cv.px(kx, y0 + 2, tone('ash', 2 + lit))
            cv.px(kx + 1, y0 + 2, tone('ash', 3 + lit))
            cv.px(kx, y0 + 3, tone('ash', 3 + lit))
            cv.px(kx - 1, y0 + 1, tone('ash', 7 + lit))
    for x in range(x0, x1):                             # chinking: dark, with moss in it here and there
        cv.px(x, y0 + LOG_H - 1, 'ashsoil1' if hsh(x // 4, y0) < 0.8 else 'ashleaf1')


def front_wall(rng):
    """The front wall: x = world x (0..BX1), row = WALL_TOP - y. Ash logs, saddle-notched at the
    corners; the window, the door, the planked stretch and the shop hatch cut through them."""
    w, h = BX1 - BX0, WALL_TOP - FLOOR
    cv = Canvas(w, h)
    r = lambda y: WALL_TOP - y
    y = h
    k = 0
    while y > 0:
        y0 = y - LOG_H
        log_band(cv, rng, 0, w, max(0, y0), seed=1.0 + k * 3.1)
        y = y0
        k += 1
    # the sheltered top under the porch roof stays warmer
    for yy in range(0, 12):
        for xx in range(w):
            if yy < 7 or BAYER4[yy % 4][xx % 4] > (yy - 7) / 5.0:
                warm(cv, xx, yy)
    # the planked stretch: a newer repair of upright boards between two posts
    x0, x1 = PANEL
    ash_planks(cv, rng, x0, x1, r(WALL_TOP - 2), h - 1, base=6, widths=(5, 6, 5, 7), replaced=0.0, seed=7.0, seam=3)
    char_timber(cv, x0 - 3, x0, 0, h, 'v', seed=2.0)
    char_timber(cv, x1, x1 + 3, 0, h, 'v', seed=3.0)
    # the door: upright boards with a Z brace, a rope pull, a carved mark; a log lintel over it
    dx0, dx1, dh = DOOR
    char_timber(cv, dx0 - 3, dx0, r(dh) - 3, h, 'v', seed=4.0)
    char_timber(cv, dx1, dx1 + 3, r(dh) - 3, h, 'v', seed=5.0)
    ash_planks(cv, rng, dx0, dx1, r(dh), h - 1, base=5, widths=(5, 4, 6), replaced=0.0, seed=8.0, seam=2, lit=True)
    for (yy, a, b) in ((r(dh) + 5, dx0, dx1), (h - 8, dx0, dx1)):           # ledges
        for xx in range(a, b):
            cv.px(xx, yy, 'ash6')
            cv.px(xx, yy + 1, 'ash4')
            cv.px(xx, yy + 2, 'ash2')
    for i in range(r(dh) + 8, h - 8):                                         # the Z brace
        t = (i - (r(dh) + 8)) / max(1, (h - 8) - (r(dh) + 8))
        xx = int(round(dx1 - 3 - t * (dx1 - dx0 - 6)))
        cv.px(xx, i, 'ash6'); cv.px(xx + 1, i, 'ash4'); cv.px(xx + 2, i, 'ash3')
    cy = r(FLOOR + 24)
    cv.px(dx1 - 4, cy, 'paper3'); cv.px(dx1 - 4, cy + 1, 'paper2')            # the rope pull
    cv.px(dx1 - 5, cy + 2, 'paper2'); cv.px(dx1 - 5, cy + 3, 'paper1'); cv.px(dx1 - 4, cy + 4, 'paper1')
    spirit_spiral(cv, (dx0 + dx1) // 2, r(dh) + 2, r=1.6)
    char_timber(cv, dx0 - 5, dx1 + 5, r(dh) - 3, r(dh), 'h', seed=6.0)
    cv.hline(dx0, dx1 - 1, h - 1, 'ash3')                                    # threshold
    # the window: a frame of planks, warm light, a cross of bars, a sill with a box of mushrooms
    wx0, wx1, ws, wh = WINDOW
    framed_opening(cv, wx0, wx1, r(wh), r(ws), glow=True)
    for xx in range(wx0 + 1, wx1 - 1):                                       # the bars
        cv.px(xx, (r(wh) + r(ws)) // 2, 'ash3')
    for yy in range(r(wh) + 1, r(ws)):
        cv.px((wx0 + wx1) // 2, yy, 'ash3')
    # the shop hatch: open, the shop behind it; its counter board sticks out (drawn as a plane)
    hx0, hx1, hs, hh = HATCH
    framed_opening(cv, hx0, hx1, r(hh), r(hs), glow=True, inside=True, rng=rng)
    w0, w1, w2, w3 = WINDOW2
    framed_opening(cv, w0, w1, r(w3), r(w2), glow=True)
    for yy in range(r(w3) + 1, r(w2)):
        cv.px((w0 + w1) // 2, yy, 'ash3')
    # the corners: the logs' sawn ends stick out past the side wall
    return cv


def framed_opening(cv, x0, x1, y0, y1, glow=True, inside=False, rng=None):
    """A plank-framed opening in the logs (rows y0 = head .. y1 = sill), warm light behind it."""
    # the room behind the glass in a few clean shapes: dim warm wall, a lamp's pool of light, a table
    # edge, mistberry curtains drawn to the sides
    w_, h_ = x1 - x0, y1 - y0
    lx, ly = x0 + w_ * 0.42, y0 + h_ * 0.42
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            d = math.hypot((xx + 0.5 - lx) / 1.5, yy + 0.5 - ly)
            c = 'lamp0'
            if d < h_ * 0.62:
                c = 'lamp1'
            if d < h_ * 0.36:
                c = 'lamp2'
            if yy >= y0 + int(h_ * 0.72):
                c = 'ashsoil1' if yy > y0 + int(h_ * 0.72) else 'lamp3'
            cv.px(xx, yy, c)
    for (dx, dy, c) in ((0, 0, 'lamp5'), (1, 0, 'lamp4'), (0, 1, 'lamp4'), (-1, 0, 'lamp3'), (0, -1, 'lamp4'), (1, 1, 'lamp3')):
        cv.px(int(lx) + dx, int(ly) + dy, c)
    cw = max(3, w_ // 8)
    for yy in range(y0, y1):
        for k in range(cw + (1 if yy > y0 + h_ * 0.6 else 0)):
            fold = (k + yy // 5) % 3
            cv.px(x0 + k, yy, 'mistberry3' if k == 0 else ('mistberry2' if fold else 'mistberry1'))
            cv.px(x1 - 1 - k, yy, 'mistberry1' if k == 0 else ('mistberry2' if fold else 'mistberry1'))
    if inside and rng is not None:
        # a shelf inside with jars of syrup, lit from the lamp
        sy = y0 + (y1 - y0) // 2 + 1
        for xx in range(x0, x1):
            cv.px(xx, sy, 'ashsoil3')
            cv.px(xx, sy + 1, 'ashsoil1')
        xx = x0 + 2
        while xx < x1 - 4:
            jw = 3
            for j in range(4):
                for i in range(jw):
                    c = 'lamp3' if i == 0 else ('lamp2' if i == 1 else 'spirit1')
                    if j == 0:
                        c = 'ashsoil4' if i < 2 else 'ashsoil2'
                    cv.px(xx + i, sy - 4 + j, c)
            xx += jw + 2
    # the frame: planks round it, lit on top and left, a sill that sticks out
    for xx in range(x0 - 2, x1 + 2):
        cv.px(xx, y0 - 2, 'ash6'); cv.px(xx, y0 - 1, 'ash4')
        cv.px(xx, y1, 'ash7'); cv.px(xx, y1 + 1, 'ash5'); cv.px(xx, y1 + 2, 'ash2')
    for yy in range(y0 - 2, y1):
        cv.px(x0 - 2, yy, 'ash6'); cv.px(x0 - 1, yy, 'ash4')
        cv.px(x1, yy, 'ash5'); cv.px(x1 + 1, yy, 'ash3')
    cv.px(x0 - 3, y1, 'ash6'); cv.px(x1 + 2, y1, 'ash5'); cv.px(x1 + 2, y1 + 1, 'ash3')


def side_wall(rng):
    """The left wall, lit: logs half a log up from the front's (saddle notches); columns are 2 z each."""
    w, h = (BZ1 - BZ0) // 2, WALL_TOP - FLOOR
    cv = Canvas(w, h)
    y = h + LOG_H // 2
    k = 0
    while y > 0:
        y0 = y - LOG_H
        log_band(cv, rng, 0, w, y0, lit=1, seed=20.0 + k * 2.3, bark=0.15)
        y = y0
        k += 1
    for yy in range(0, 10):
        for xx in range(w):
            if yy < 6 or BAYER4[yy % 4][xx % 4] > (yy - 6) / 4.0:
                warm(cv, xx, yy)
    return cv


def porch_top(rng):
    """The porch boards along x; texels 4 z deep (one screen row)."""
    w = VX1 - VX0
    nr = -VZ0 // 4 + 1
    cv = Canvas(w, nr)
    for row in range(nr):
        cv.hline(0, w - 1, row, tone('ash', 5 if row % 2 == 0 else 4))
    for row in range(0, nr, 2):
        x = rng.randint(4, 30)
        while x < w - 3:
            cv.vline(x, row, row + 1, 'ash2')
            cv.px(x + 1, row, 'ash6')
            x += rng.randint(28, 50)
    WG.grain_pass(cv, 0, 0, w, nr, 'h', seed=4.0, board=2, contrast=0.6, ramps=('ash',))
    for row in range(1, nr, 2):
        for x in range(w):
            if hsh(x // 3, row) < 0.5:
                cv.shift(x, row, -1)
    for xx in range(DOOR[0] - VX0 - 2, DOOR[1] - VX0 + 3):                  # worn pale before the door
        for row in range(0, nr):
            if (xx * 7 + row * 3) % 5 and row > 1:
                cv.shift(xx, row, 1)
    # run down: a board gone (the dark under the deck showing, a joist across it), a split board,
    # a loose one lifting at its end
    gx = 146 - VX0
    for xx in range(gx, gx + 15):
        cv.px(xx, 3, 'char0')
        cv.px(xx, 4, 'char1' if xx % 7 else 'ashsoil1')
    cv.px(gx - 1, 3, 'ash3'); cv.px(gx + 15, 3, 'ash6'); cv.px(gx + 15, 4, 'ash4')
    for xx in range(gx + 4, gx + 6):
        cv.px(xx, 3, 'ashsoil2')                                              # the joist
    for xx in range(188 - VX0, 204 - VX0):
        cv.px(xx, 1, 'ash2' if xx % 5 else 'char2')                           # split
    lx = 18 - VX0
    for xx in range(lx, lx + 13):
        cv.px(xx, 5, 'ash7' if xx > lx + 8 else 'ash6')
        cv.px(xx, 6, 'char2' if xx > lx + 6 else 'ash3')
    return cv


def porch_front(rng):
    """The porch's edge: board ends, then a log sill on stones."""
    w = VX1 - VX0
    cv = Canvas(w, FLOOR)
    cv.hline(0, w - 1, 0, 'ash7')
    cv.hline(0, w - 1, 1, 'ash5')
    log_band(cv, rng, 0, w, 2, lit=0, seed=31.0, bark=0.6)
    cv.rect(0, 8, w, FLOOR - 8, 'ashsoil0')
    for x in range(3, w - 6, 22):                                          # stone footings
        for (dx, dy, c) in ((0, 8, 'stone2'), (1, 8, 'stone3'), (2, 8, 'stone2'), (3, 8, 'stone1'),
                            (0, 9, 'stone1'), (1, 9, 'stone2'), (2, 9, 'stone1'), (3, 9, 'stone0'),
                            (0, 10, 'stone1'), (1, 10, 'stone1'), (2, 10, 'stone0'), (3, 10, 'stone0')):
            cv.px(x + dx, dy, c)
    return cv


def side_porch(rng):
    w = -VZ0 // 2
    cv = Canvas(w, FLOOR)
    cv.hline(0, w - 1, 0, 'ash7')
    cv.hline(0, w - 1, 1, 'ash6')
    for x in range(w):                       # log ends of the boards and the sill, lit
        cv.px(x, 2, 'ash6' if x % 3 else 'ash4')
    log_band(cv, rng, 0, w, 3, lit=1, seed=33.0, bark=0.0)
    cv.rect(0, 9, w, FLOOR - 9, 'ashsoil0')
    return cv


# ---------------------------------------------------------------- parts
PT_ROOF, PT_TRUNK, PT_FWALL, PT_SWALL, PT_PORCH, PT_POST, PT_STEP, PT_LIMB, PT_CHIM, PT_LOGEND, PT_HATCH = range(1, 12)


def stamp_at(sc, name, sx, sy, z, part, ramp='ash', shift=0, anchor='tl'):
    s = stamp_canvas(name, ramp, shift)
    x, y = (sx, sy) if anchor == 'tl' else (sx - s.w // 2, sy - s.h // 2)
    sc.sprite(s, x, y, z, part)


def log_ends(sc):
    """Saddle-notched corners: the front logs run out past the side wall, the side logs past the
    front, one course up and one down, each showing its sawn end."""
    k = 0
    for yc in np.arange(FLOOR + LOG_H / 2.0, WALL_TOP - 2, LOG_H):
        tube(sc, (0.5, yc, 3.0), (-6.0, yc, 3.0), 3.0, 3.0, PT_LOGEND, fibre_bark(40.0 + k, lam=3.0), cap=False)
        sx, sy = P(-6.0, yc, 3.0)
        stamp_at(sc, 'logend_s', int(sx) - 1, int(sy) - 3, 3.0 - 0.5 - 0.3, PT_LOGEND, 'ash', 0)
        tube(sc, (BX1 - 0.5, yc, 3.0), (BX1 + 6.0, yc, 3.0), 3.0, 3.0, PT_LOGEND, fibre_bark(60.0 + k, lam=3.0))
        k += 1
    for yc in np.arange(FLOOR + LOG_H, WALL_TOP - 2, LOG_H):
        for x in (3.0, BX1 - 3.0):
            tube(sc, (x, yc, 0.5), (x, yc, -6.0), 3.0, 3.0, PT_LOGEND, fibre_bark(80.0 + k + x, lam=3.0), cap=False)
            sx, sy = P(x, yc, -6.0)
            stamp_at(sc, 'logend_f', int(round(sx)) - 3, int(round(sy)) - 3, -6.3, PT_LOGEND, 'ash', 0)
        k += 1


def build_hut(seed=11):
    """The cabin and the Wrung Ash, depth-buffered together."""
    rng = random.Random(seed)
    sc = Scene(W, H)
    f, p = march_cached()
    tm = f == F_TRUNK
    ys, xs = np.nonzero(tm)
    tsh = np.zeros(f.shape, bool)
    tsh[ys, xs] = shadowed(p[ys, xs])
    rn = shade_roof(f, p, rng)
    tn, core = shade_trunk(f, p, tsh)
    names = np.where(tn != '', tn, rn)
    partmap = np.where(f == F_TRUNK, PT_TRUNK, np.where((f == F_CHIM) | (f == F_CHIM_L) | (f == F_CHIM_TOP), PT_CHIM, PT_ROOF))
    for nm in set(names[names != ''].tolist()):
        ys, xs = np.nonzero(names == nm)
        for pt in np.unique(partmap[ys, xs]):
            sel = partmap[ys, xs] == pt
            sc.put(ys[sel], xs[sel], np.array(PAL[nm], np.uint8), p[ys[sel], xs[sel], 2], int(pt))
    # walls, porch, steps
    plane(sc, side_wall(rng), (BX0, WALL_TOP, BZ1), (0, 0, -2), (0, -1, 0), PT_SWALL)
    plane(sc, front_wall(rng), (BX0, WALL_TOP, 0), (1, 0, 0), (0, -1, 0), PT_FWALL)
    plane(sc, porch_top(rng), (VX0, FLOOR, 0), (1, 0, 0), (0, 0, -4), PT_PORCH)
    plane(sc, porch_front(rng), (VX0, FLOOR, VZ0), (1, 0, 0), (0, -1, 0), PT_PORCH)
    plane(sc, side_porch(rng), (VX0, FLOOR, 0), (0, 0, -2), (0, -1, 0), PT_PORCH)
    for i, (x0, x1, ty, z0, z1) in enumerate(STEPS):
        zc = (z0 + z1) / 2
        tube(sc, (x0, ty - 3.5, zc), (x1, ty - 3.5, zc), 4.0, 4.0, PT_STEP, peeled_pole(0), cap=False)
        top = Canvas(int(x1 - x0), 2)
        top.hline(0, top.w - 1, 0, 'ash6')
        top.hline(0, top.w - 1, 1, 'ash7')
        WG.grain_pass(top, 0, 0, top.w, 2, 'h', seed=90.0 + i, board=2, contrast=0.6, ramps=('ash',))
        plane(sc, top, (x0, ty, z1 + 0.5), (1, 0, 0), (0, 0, 4), PT_STEP, zbias=-0.2)
        for xe in (x0, x1):
            sx, sy = P(xe, ty - 3.5, zc)
            stamp_at(sc, 'logend_s', int(sx) - 1, int(sy) - 3, z0 - 0.5, PT_STEP, 'ash', 0)
    # the hatch's counter board, sticking out under the opening
    hx0, hx1, hs, hh = HATCH
    cb = Canvas(hx1 - hx0 + 6, 3)
    cb.hline(0, cb.w - 1, 0, 'ash6')
    cb.hline(0, cb.w - 1, 1, 'ash7')
    cb.hline(0, cb.w - 1, 2, 'ash6')
    plane(sc, cb, (hx0 - 3, hs + 0.5, 0.0), (1, 0, 0), (0, 0, -4), PT_HATCH)
    ce = Canvas(hx1 - hx0 + 6, 2)
    ce.hline(0, ce.w - 1, 0, 'ash5')
    ce.hline(0, ce.w - 1, 1, 'ash3')
    plane(sc, ce, (hx0 - 3, hs + 0.5, -12.0), (1, 0, 0), (0, -1, 0), PT_HATCH)
    for xb in (hx0 + 2, hx1 - 3):
        tube(sc, (xb, hs - 7.0, -0.5), (xb, hs - 0.5, -9.0), 1.1, 1.1, PT_HATCH, peeled_pole(-1))
    # posts, the eave beam, rope lashings
    beam_y = EAVE + PITCH * (POSTS[0][1] - EZ0) - EAVE_T - 2.5
    for i, (x, z) in enumerate(POSTS):
        tube(sc, (x, FLOOR - 1.0, z), (x, beam_y + 1.0, z), 3.0, 2.7, PT_POST, fibre_bark(100.0 + i, lam=3.4))
        tube(sc, (x - 2.8, beam_y - 1.5, z - 3.0), (x + 2.8, beam_y - 4.5, z - 3.0), 1.2, 1.2, PT_POST, rope_shade)
        tube(sc, (x - 2.8, beam_y - 4.5, z - 3.1), (x + 2.8, beam_y - 1.5, z - 3.1), 1.2, 1.2, PT_POST, rope_shade)
    tube(sc, (VX0 - 4.0, beam_y, POSTS[0][1]), (VX1 + 4.0, beam_y, POSTS[0][1]), 2.4, 2.4, PT_POST,
         fibre_bark(120.0, lam=3.2), cap=True)
    log_ends(sc)
    build_tree_limbs(sc)
    for pt in (PT_FWALL, PT_SWALL, PT_PORCH, PT_STEP, PT_POST, PT_LOGEND, PT_HATCH, PT_LIMB):
        shade_part(sc, pt)
    K.depth_lines(sc, dz=3.0)
    return sc, core


# ---------------------------------------------------------------- the Wrung Ash's limbs (by hand)
def strand_top(k, y=TRUNK_TOP):
    cx, cz = trunk_axis(y)
    a = tw(y) + k * 2.0943951
    c = strand_c(y)
    return (cx + c * math.cos(a), y, cz + c * math.sin(a))


def limb_paths():
    s0, s1, s2 = strand_top(0, TRUNK_TOP - 8), strand_top(1, TRUNK_TOP - 8), strand_top(2, TRUNK_TOP - 8)
    L = [s2, (s2[0] - 6, 214, s2[2] + 1), (180, 232, 80), (142, 246, 78), (104, 250, 76), (70, 246, 74), (42, 236, 72),
         (24, 222, 70)]
    R = [s0, (s0[0] + 5, 216, s0[2] - 2), (262, 236, 74), (286, 252, 70), (312, 262, 66)]
    U = [s1, (s1[0] + 1, 220, s1[2] + 3), (226, 246, 96), (220, 276, 102), (214, 306, 108)]
    return [(L, 8.0, 1.6), (R, 8.0, 1.8), (U, 8.5, 2.2)]


BRANCHES = [
    ([(142, 246, 78), (128, 262, 80), (112, 276, 82), (96, 284, 84)], 3.0, 0.8),
    ([(104, 250, 76), (98, 240, 74), (94, 230, 73)], 2.0, 0.7),
    ([(70, 246, 74), (60, 256, 75), (46, 262, 76)], 2.0, 0.7),
    ([(42, 236, 72), (36, 228, 71), (34, 218, 70)], 1.6, 0.7),
    ([(180, 232, 80), (172, 250, 78), (168, 266, 76)], 2.4, 0.8),
    ([(220, 276, 102), (204, 290, 104), (188, 300, 106)], 2.6, 0.8),
    ([(286, 252, 70), (292, 268, 68), (296, 282, 66)], 2.2, 0.8),
    ([(312, 262, 66), (322, 258, 64), (330, 250, 62)], 1.6, 0.7),
    ([(262, 236, 74), (270, 226, 72), (274, 216, 71)], 1.8, 0.7),
    # twigs
    ([(128, 262, 80), (120, 268, 82), (112, 266, 84)], 1.2, 0.6),
    ([(112, 276, 82), (108, 288, 84), (102, 296, 86)], 1.2, 0.6),
    ([(60, 256, 75), (56, 266, 76), (50, 272, 77)], 1.1, 0.6),
    ([(150, 244, 78), (146, 236, 77), (140, 230, 77)], 1.2, 0.6),
    ([(204, 290, 104), (200, 302, 106), (194, 312, 108)], 1.2, 0.6),
    ([(296, 282, 66), (302, 292, 65), (306, 300, 64)], 1.1, 0.6),
    ([(240, 240, 76), (232, 252, 78), (226, 262, 80)], 1.6, 0.6),
    ([(20, 222, 70), (14, 214, 70), (12, 206, 70)], 1.0, 0.6),
]


def build_tree_limbs(sc):
    # surface roots creeping out from the stilt roots' feet across the clearing
    for k, (dx, dz, ln) in enumerate(((1.0, -1.0, 1.0), (1.0, 0.2, 0.8), (-0.4, -1.0, 0.7))):
        fx, fy, fz = strand_top(k, 1.0)
        pts = [(fx, 1.0, fz)]
        for i in range(1, 5):
            t = i / 4
            pts.append((fx + dx * 60 * t * ln + 6 * math.sin(i * 1.7 + k), 0.6 + 0.8 * math.sin(i * 2.3), fz + dz * 60 * t * ln))
        limb(sc, pts, 3.4, 0.9, PT_LIMB, seed=140.0 + k * 3, twist=0.1)
    for i, (pts, r0, r1) in enumerate(limb_paths()):
        limb(sc, pts, r0, r1, PT_LIMB, seed=50.0 + i * 7, twist=0.35, rpow=0.8)
    for i, (pts, r0, r1) in enumerate(BRANCHES):
        limb(sc, pts, r0, r1, PT_LIMB, seed=70.0 + i * 3, twist=0.2)


# ---------------------------------------------------------------- the misty forest behind the clearing
GROUND_Y = 238               # where the clearing's far edge meets the forest


def backdrop():
    """The sky through the mist, two rows of ash trunks fading into it, the far undergrowth."""
    cv = Canvas(W, H)
    for y in range(H):
        for x in range(W):
            t = y / GROUND_Y
            v = 5.2 - 1.6 * t + 0.25 * math.sin(x / 57.0 + y / 40.0)
            g = math.hypot((x - 470) / 1.4, y - 64)
            v += 0.6 * max(0.0, 1 - g / 110.0) ** 2
            b = math.floor(v)
            if v - b > 0.82 and (x + y) % 2 == 0:
                b += 1
            cv.px(x, y, tone('mist', int(b)))
    # the far row: pale, thin, twisting trunks (hand placed: x, width, lean)
    far = [(18, 7, 0.02), (64, 9, -0.03), (112, 6, 0.04), (150, 8, 0.0), (236, 7, -0.02), (300, 6, 0.03),
           (338, 9, -0.01), (420, 7, 0.02), (520, 8, -0.04), (552, 6, 0.01), (612, 9, 0.03)]
    for (x0, wd, lean) in far:
        trunk2d(cv, x0, wd, lean, 0, GROUND_Y + 2, ['mist3', 'mist4', 'mist4'], seed=x0)
    for (x0, wd, lean) in ((40, 12, 0.03), (190, 10, -0.02), (268, 11, 0.02), (392, 13, -0.03), (604, 12, 0.02)):
        trunk2d(cv, x0, wd, lean, 0, GROUND_Y + 4, ['mist1', 'mist2', 'mist3'], seed=x0 + 1, grooves=True)
    # a bank of mist lying on the far floor
    for x in range(W):
        top = GROUND_Y - 13 + 3 * math.sin(x / 41.0) + 2 * math.sin(x / 17.0 + 2.0)
        for y in range(int(top), GROUND_Y + 2):
            cv.px(x, y, 'mist5' if y > top + 1 or (x + y) % 2 == 0 else cv.get(x, y)[:3])
    # the forest's edge: a dark band of undergrowth along the far side of the clearing (hand placed)
    edge = [(-4, 'fern'), (12, 'tuft_b'), (26, 'fern'), (44, 'fern_small'), (60, 'tuft_b'), (150, 'fern'),
            (168, 'tuft_b'), (402, 'fern'), (420, 'fern_small'), (436, 'tuft_b'), (452, 'fern'), (498, 'tuft_b'),
            (514, 'fern'), (534, 'fern_small'), (612, 'fern'), (628, 'tuft_b'), (340, 'tuft_b'), (356, 'fern_small')]
    for (x, nm) in edge:
        stamp(cv, nm, x, GROUND_Y + 5, ramp='mist', shift=-2)

    return cv


def trunk2d(cv, x0, wd, lean, y0, y1, ramp3, seed=0, grooves=False):
    """A far trunk: a slightly bending column lit on its left, the wrung grooves as slanting strokes."""
    for y in range(y0, y1):
        cx = x0 + lean * (y1 - y) + 1.5 * math.sin(y / 37.0 + seed)
        hw = wd / 2 * (1 + 0.25 * max(0, (y - (y1 - 14)) / 14.0))
        for x in range(int(cx - hw), int(cx + hw) + 1):
            u = (x + 0.5 - cx) / hw
            c = ramp3[0] if u > 0.35 else (ramp3[2] if u < -0.45 else ramp3[1])
            if grooves and ((x * 2 + y) // 3) % 5 == 0 and abs(u) < 0.8:
                c = ramp3[0]
            cv.px(x, y, c)


def ground():
    """The clearing: ash-grey soil, paler and hazier far off, the trodden path from the steps, moss
    and leaf litter where they drift, a few stones."""
    cv = Canvas(W, H)
    for y in range(GROUND_Y, H):
        t = (y - GROUND_Y) / (H - GROUND_Y)
        for x in range(W):
            v = 4.55 - 1.5 * t + 0.4 * math.sin(x / 61.0 + y / 29.0) + 0.3 * math.sin(x / 23.0 - y / 17.0 + 1.0)
            cv.px(x, y, tone('ashsoil', int(math.floor(v))))
    # the near ground darkens toward the bottom edge, under the eye
    for y in range(H - 22, H):
        for x in range(W):
            edge = H - 22 + 3 * math.sin(x / 19.0) + 2 * math.sin(x / 7.0 + 1.0)
            if y >= edge:
                cv.shift(x, y, -1)
    # the trodden path: from the foot of the steps down out of the picture, a branch to the fire
    sx, sy = P((STEPS[1][0] + STEPS[1][1]) / 2, 0, STEPS[1][4])
    path = [(sx, sy - 2), (sx + 6, sy + 14), (sx - 4, sy + 34), (sx - 18, 362)]
    fire = [(sx + 4, sy + 10), (sx + 60, sy + 16), (sx + 130, sy + 18), (KETTLE[0], KETTLE[1] + 2)]
    for pts, wd in ((path, 18.0), (fire, 11.0)):
        sp = K.spline([(p[0], p[1], 0) for p in pts], 40)
        for i in range(40):
            (x0, y0, _), (x1, y1, _) = sp[i], sp[i + 1]
            for s in np.linspace(0, 1, 6):
                cx, cy = x0 + (x1 - x0) * s, y0 + (y1 - y0) * s
                hw = wd * (0.7 + 0.3 * (cy - GROUND_Y) / (H - GROUND_Y))
                hh = max(1.5, hw * 0.32)
                for x in range(int(cx - hw), int(cx + hw) + 1):
                    for y in range(int(cy - hh), int(cy + hh) + 1):
                        if 0 <= x < W and GROUND_Y <= y < H:
                            u = math.hypot((x + 0.5 - cx) / hw, (y + 0.5 - cy) / hh)
                            if u < 1.0:
                                p = LOOKUP_NAME.get(tuple(int(c) for c in cv.a[y, x, :3]), '')
                                rank = {'ashsoil6': 3, 'ashsoil5': 2}.get(p, 0)
                                new_ = 3 if u < 0.4 else (2 if u < 0.78 else 1)
                                if new_ > rank:
                                    cv.px(x, y, ('ashsoil4', 'ashsoil5', 'ashsoil6')[new_ - 1])
    for (x, y) in PATH_STONES:
        stone_sprite(cv, x, y, 7, 3)
    # moss swathes, shaped by hand: a carpet of little cushions, lit along its upper-left rim
    for blobs, tufts in SWATHES:
        moss_swathe(cv, blobs, tufts)
    # the forest's edge: a dark band of undergrowth along the far side of the clearing
    for (x, nm) in EDGE:
        s = outlined(stamp_canvas(nm, 'ashleaf', -1), steps=1)
        cv.blit(s, x, GROUND_Y + 4 - s.h)
    # moss beds where the ground stays damp, drifts of fallen leaves where the wind leaves them
    for (x, y, nm) in GROUND_GROUPS:
        g = outlined(group_canvas(nm), steps=1)
        cv.blit(g, x, y - g.h)
    return cv


EDGE = [(-4, 'fern'), (12, 'tuft_b'), (24, 'fern'), (40, 'fern_small'), (56, 'tuft_b'), (122, 'tuft_a'), (146, 'fern'),
        (164, 'tuft_b'), (178, 'fern_small'), (396, 'fern'), (414, 'fern_small'), (430, 'tuft_b'), (446, 'fern'),
        (492, 'tuft_b'), (508, 'fern'), (526, 'fern_small'), (540, 'tuft_a'), (606, 'fern'), (624, 'tuft_b'), (340, 'tuft_b'),
        (352, 'fern_small'), (196, 'tuft_a'), (556, 'tuft_b'), (90, 'tuft_c')]
SWATHES = [
    ([(196, 304, 22, 4), (230, 306, 18, 4), (268, 304, 10, 3)], [(184, 'tuft_c'), (212, 'tuft_a'), (240, 'tuft_c')]),
    ([(336, 303, 16, 4), (366, 302, 20, 5), (402, 298, 22, 6), (440, 294, 18, 5)], [(352, 'tuft_a'), (390, 'tuft_c'), (430, 'tuft_b')]),
    ([(30, 274, 26, 5), (74, 276, 30, 4), (116, 274, 14, 4)], [(20, 'tuft_c'), (60, 'tuft_a'), (104, 'tuft_c')]),
    ([(20, 346, 30, 10), (64, 354, 26, 8), (8, 330, 12, 6)], [(10, 'tuft_b'), (46, 'tuft_a')]),
    ([(600, 342, 34, 10), (560, 352, 22, 8), (630, 326, 14, 7)], [(574, 'tuft_c'), (612, 'tuft_b')]),
    ([(470, 266, 14, 4), (590, 274, 14, 4)], [(462, 'tuft_c'), (584, 'tuft_c')]),
]
PATH_STONES = [(252, 318), (290, 326), (246, 340), (296, 344), (238, 354), (330, 326), (384, 330), (440, 332),
               (496, 326), (590, 300)]
GROUND_GROUPS = [(392, 300, 'moss_bed'), (424, 312, 'leaf_drift'), (450, 300, 'leaf_drift_s'), (380, 318, 'leaf_drift_s'),
                 (8, 300, 'moss_bed'), (40, 312, 'leaf_drift'), (150, 312, 'moss_low'), (170, 330, 'leaf_drift_s'),
                 (232, 336, 'leaf_drift'), (306, 350, 'leaf_drift_s'), (330, 300, 'moss_low'), (560, 304, 'moss_bed'),
                 (600, 330, 'leaf_drift'), (486, 340, 'moss_low'), (520, 352, 'leaf_drift_s'), (70, 350, 'moss_bed'),
                 (410, 352, 'leaf_drift'), (140, 278, 'leaf_drift_s'), (604, 290, 'moss_low')]


def moss_swathe(cv, blobs, tufts):
    """A carpet of moss over the soil: the hand-set ellipses make its shape; it is a field of little
    cushions in a brick pattern (each lit on its upper left, dark on its lower right), with a lit rim
    where it rises off the soil and a shadow where it drops back, and tufts of grass on its upper edge."""
    yy, xx = np.mgrid[0:H, 0:W]
    m = np.zeros((H, W), bool)
    for (cx, cy, rx, ry) in blobs:
        th = np.arctan2(yy - cy, xx - cx)
        r = 1 + 0.12 * np.sin(th * 5 + cx) + 0.06 * np.sin(th * 9 + cy)
        m |= ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= r * r
    ys, xs = np.nonzero(m)
    up = np.roll(m, 1, 0)
    dn = np.roll(m, -1, 0)
    lf = np.roll(m, 1, 1)
    for y, x in zip(ys, xs):
        bx = (x + (y // 3) * 2) % 5
        by = y % 3
        c = 'ashleaf2'
        if bx == 0 and by == 0:
            c = 'ashleaf3'
        elif bx == 4 and by == 2:
            c = 'ashleaf1'
        if not up[y, x] or not lf[y, x]:
            c = 'ashleaf3' if (x + y) % 3 else 'ashleaf4'
        if not dn[y, x]:
            c = 'ashleaf1'
        cv.px(x, y, c)
    for (x, nm) in tufts:
        col = np.nonzero(m[:, x])[0]
        if len(col):
            s = outlined(stamp_canvas(nm, 'ashleaf', 1), steps=1)
            cv.blit(s, x - s.w // 2, int(col[0]) + 2 - s.h)


def stone_sprite(cv, x, y, w, h, ramp=None):
    s = Canvas(w + 1, h + 1)
    CT._rock(s, random.Random(x * 31 + y), 0, 0, w, h, ramp or CT.STONE)
    cv.blit(outlined(s), x - 1, y - 1)


KETTLE = (522, 316)          # where the syrup kettle's fire burns (screen, ground)
SAP_TREES = [(474, 258, 6.0), (590, 266, 5.5)]   # screen x of the trunk's foot, ground y, radius


def sap_tree(sc, x, y, r, seed, height=150.0):
    """A smaller wrung ash in the mid ground: three strands twisting up, parting into a few limbs at the
    top; a spile driven into it with a wooden bucket hanging under it."""
    K.set_origin(0, 0)
    tops = []
    for k in range(3):
        pts = []
        nseg = 16
        for i in range(nseg + 1):
            yy = i * height / nseg
            a = yy / 24.0 + k * 2.094 + seed
            c = r * 0.5 + 6.0 * max(0.0, 1 - yy / 22.0) ** 2 + 10.0 * max(0.0, (yy - height * 0.78) / (height * 0.22)) ** 2
            pts.append((x + c * math.cos(a), -(y + 2) + yy, c * math.sin(a)))
        tops.append(pts[-1])
        sp = K.spline(pts, 48)
        shade = fibre_bark(seed * 10 + k, lift=-3, lam=3.2)
        u0 = 0.0
        for i in range(48):
            rr = r * 0.62 * (1.2 - 0.55 * i / 48)
            tube(sc, tuple(sp[i]), tuple(sp[i + 1]), rr, rr * 0.98, 20 + k, shade, u0=u0)
            u0 += height / 48
        # each strand ends in a limb reaching out and up
        ox, oy, oz = pts[-1]
        d = (-1, 1, 0.3)[k]
        lp = [(ox, oy, oz), (ox + d * 12, oy + 14, oz), (ox + d * 22, oy + 22, oz)]
        limb(sc, lp, r * 0.4, 0.8, 24, seed=seed * 7 + k, twist=0.2)
        tops.append(lp[-1])
    K.set_origin(SX0, SY0)
    return tops


def sap_trees_layer():
    sc = Scene(W, H)
    crowns = []
    for i, (x, y, r) in enumerate(SAP_TREES):
        crowns.append(sap_tree(sc, x, y, r, seed=1.3 + i * 2.1, height=(150.0, 140.0)[i]))
    K.depth_lines(sc, dz=2.0)
    cv = K.to_canvas(sc)
    cv.a = AP.selout(cv.a)
    for tops in crowns:
        for j, (tx, ty, tz) in enumerate(tops):
            if j % 2 == 1:
                s = outlined(spray_canvas('spray_mid' if j != 3 else 'spray_big', 'ashleaf', 0), steps=1)
                cv.blit(s, int(tx) - s.w // 2, int(-ty) - s.h // 2)
    for (x, y, r) in SAP_TREES:
        g = outlined(group_canvas('moss_low'), steps=1)
        cv.blit(g, int(x - r - 6), y + 3 - g.h)
    return cv


TAPS = [(479, 230), (594, 240)]          # where the spiles go in (screen)


# ---------------------------------------------------------------- dressing: leaves, moss, litter (stamps, by hand)
# leaf clumps clinging to the Wrung Ash: (world point, clump, ramp, shift)
TREE_LEAVES = [
    ((100, 292, 85), 'spray_big', 'ashleaf', 1), ((112, 266, 84), 'spray_mid', 'ashleaf', 1),
    ((94, 228, 73), 'spray_hang2', 'ashleaf', 1), ((48, 268, 76), 'spray_big', 'ashleaf', 1),
    ((12, 206, 70), 'spray_hang2', 'ashleaf', 1), ((26, 224, 70), 'spray_mid', 'ashleaf', 0),
    ((168, 266, 76), 'spray_mid', 'spirit', -1), ((192, 306, 107), 'spray_big', 'ashleaf', 1),
    ((214, 306, 108), 'spray_mid', 'ashleaf', 1), ((228, 260, 80), 'spray_mid', 'ashleaf', 0),
    ((300, 290, 65), 'spray_big', 'ashleaf', 1), ((330, 250, 62), 'spray_hang2', 'ashleaf', 1),
    ((274, 216, 71), 'spray_hang2', 'ashleaf', 0), ((140, 230, 77), 'spray_hang2', 'ashleaf', 1),
    ((56, 266, 76), 'spray_mid', 'ashleaf', 1), ((122, 268, 82), 'spray_mid', 'ashleaf', 1),
]
ROOF_MOSS = [(4, 'moss_a'), (38, 'moss_c'), (84, 'moss_b'), (118, 'moss_a'), (152, 'moss_b')]
ROOF_HANG = [(22, 'moss_hang'), (134, 'moss_hang')]
ROOF_LITTER = [((40, 8), 'leaf_drift_s'), ((118, -8), 'leaf_drift'), ((150, 14), 'leaf_drift_s')]


def dress_hut(cv):
    """Stamps on the built hut canvas: leaves on the tree, moss along the eave, leaves on the roof."""
    for (pt, nm, ramp, shift) in TREE_LEAVES:
        sx, sy = P(*pt)
        s = outlined(spray_canvas(nm, ramp, shift), steps=1)
        cv.blit(s, int(sx) - s.w // 2, int(sy) - (s.h // 2 if nm != 'spray_hang2' else 3))
    for (x, nm) in ROOF_MOSS:
        z = EZ0 + 2.0
        sx, sy = P(x, EAVE + PITCH * 2.0, z)
        cv.blit(outlined(stamp_canvas(nm, 'ashleaf', 0), steps=1), int(sx) - 1, int(sy) - len(K.STAMPS[nm]) + 1)
    for (x, nm) in ROOF_HANG:
        sx, sy = P(x, EAVE - EAVE_T, EZ0)
        cv.blit(outlined(stamp_canvas(nm, 'ashleaf', 0), steps=1), int(sx) - 1, int(sy))
    for ((x, z), nm) in ROOF_LITTER:
        y = EAVE + PITCH * (z - EZ0)
        sx, sy = P(x, y, z)
        cv.blit(outlined(group_canvas(nm), steps=1), int(sx), int(sy))


def foot_plants(cv):
    """Ferns and tufts at the cabin's foot and round the path, by hand."""
    for (x, y, nm, flip) in ((206, 304, 'fern', False), (384, 300, 'fern_small', True), (236, 306, 'tuft_a', False),
                             (300, 312, 'tuft_c', False), (176, 300, 'tuft_b', True), (360, 306, 'tuft_a', True),
                             (420, 292, 'fern', True), (452, 300, 'tuft_b', False)):
        cv.blit(outlined(stamp_canvas(nm, 'ashleaf', 1, flip=flip)), x, y - len(K.STAMPS[nm]))


# ---------------------------------------------------------------- the props in the clearing
def props_layer(rng):
    """The woodcutter's things, y-sorted. Returns (canvas, hotspot rects by id)."""
    import ash_props as PR
    items = []          # (foot y, x, y, sprite, hotspot id or None)
    wp = outlined(PR.woodpile(96, 46, seed=3))
    items.append((268, 24, 268 - wp.h, wp, 'firewood_bundle'))
    sh = outlined(PR.sawhorse(62, 30, seed=4))
    items.append((300, 70, 300 - sh.h, sh, None))
    pl = outlined(PR.plank_stack(34, 14, seed=5))
    items.append((306, 128, 306 - pl.h, pl, 'ash_planks'))
    cb = outlined(PR.chopping_block(40, 40, seed=6))
    items.append((340, 136, 340 - cb.h, cb, None))
    # mushroom logs by the step: two logs with lantern caps and violet ears growing on them
    for i, (x, y, w_) in enumerate(((306, 318, 40), (318, 326, 34))):
        lg = PR.log_round(w_, 10, 'ash', seed=10 + i)
        for k, (nm, dx) in enumerate((('shroom_lantern', 4), ('shroom_ear', w_ // 2), ('shroom_lantern', w_ - 14))):
            if i == 1 and k == 1:
                nm = 'shroom_ghost'
            s = stamp_canvas(nm, 'ash', 0)
            big = Canvas(lg.w, lg.h + s.h - 3)
            big.blit(lg, 0, s.h - 3)
            big.blit(s, dx, 0)
            lg = big
        o = outlined(lg)
        items.append((y, x, y - o.h, o, 'lantern_cap'))
    # bark bundles on the porch, and one leaning on the steps' side
    for i, (x, y) in enumerate(((200, 291), (214, 289), (206, 284))):
        b = outlined(PR.bark_bundle(18, 10, 'ash', seed=20 + i))
        items.append((y + 0.1 * i, x, y - b.h, b, 'ash_bark'))
    # the kettle's tripod over its fire pit, the kettle hanging
    tp = outlined(PR.tripod_fire(40, 44, seed=7))
    kx, ky = KETTLE
    items.append((ky + 1, kx - tp.w // 2, ky - tp.h + 2, tp, None))
    kt = outlined(PR.kettle(18, seed=8))
    items.append((ky + 1.5, kx - kt.w // 2 + 1, ky - 30, kt, 'ash_syrup_jar'))
    # buckets on the taps, with their spiles
    for i, (tx, ty) in enumerate(TAPS):
        sp = Canvas(6, 3)
        sp.hline(0, 5, 0, 'ash6'); sp.hline(0, 5, 1, 'ash4'); sp.px(5, 2, 'ash3')
        items.append((SAP_TREES[i][1] - 30, tx, ty, outlined(sp), None))
        bk = outlined(PR.bucket(11, 11, 'syrup', seed=30 + i))
        items.append((SAP_TREES[i][1] - 29, tx + 1, ty + 4, bk, 'ash_syrup_bottle'))
        # the rope bail over the spile
        bail = Canvas(13, 5)
        bail.line(1, 4, 6, 0, 'paper2'); bail.line(6, 0, 11, 4, 'paper1')
        items.append((SAP_TREES[i][1] - 28, tx, ty + 1, bail, None))
    # the sign's bracket: an arm out from the corner post, braced, a rope at each end
    br = Canvas(30, 12)
    for x in range(0, 30):
        br.px(x, 0, 'ash6'); br.px(x, 1, 'ash4'); br.px(x, 2, 'ash2')
    br.line(24, 3, 29, 10, 'ash4')
    br.line(23, 3, 28, 10, 'ash5')
    br = outlined(br)
    bx, by = Pi(POSTS[0][0], FLOOR + 62, POSTS[0][1])
    items.append((302, bx - 28, by, br, None))
    items.sort(key=lambda it: it[0])
    cv = Canvas(W, H)
    hot = {}
    for (fy, x, y, spr, hid) in items:
        cv.blit(spr, int(x), int(y))
        if hid:
            r = [int(x), int(y), spr.w, spr.h]
            if hid in hot:
                a = hot[hid]
                x0, y0 = min(a[0], r[0]), min(a[1], r[1])
                x1, y1 = max(a[0] + a[2], r[0] + r[2]), max(a[1] + a[3], r[1] + r[3])
                hot[hid] = [x0, y0, x1 - x0, y1 - y0]
            else:
                hot[hid] = r
    return cv, hot


SIGN_AT = (182, 234)         # the sign hangs from the bracket's arm here (screen: its rope's top left)


# ---------------------------------------------------------------- what moves
def anim_smoke(f):
    """A curl of wood smoke off the chimney, pushed over by the gust, in three soft levels."""
    cx0, cx1, cz0, cz1, ctop = CHIM
    cx, cy = P((cx0 + cx1) / 2, ctop + 1, (cz0 + cz1) / 2)
    f = f % N
    Kn, LIFE = 24, 72
    w, h = 120, 150
    ox, oy = int(cx) - 20, int(cy) - h + 4
    yy, xx = np.mgrid[0:h, 0:w]
    D = np.zeros((h, w))
    for j in range(-Kn, Kn):
        b = j * N / Kn
        age = f - b
        if not (0 <= age < LIFE):
            continue
        a = age / LIFE
        drift = 0.0
        for i in range(int(age)):
            drift += 0.1 + 0.6 * wind(cx + drift, f - i)
        y = cy - a * 120 - 2
        ph = 2 * math.pi * 3 * b / N
        x = cx + drift * (0.3 + 0.7 * a) + math.sin(a * 5.5 - ph) * 4.0 * a
        r = 2.4 + 6.0 * a
        amp = 1.5 * min(1.0, 0.35 + a / 0.05) * (1 - a) ** 1.2
        amp *= 1.0 - 0.45 * a * (0.5 + 0.5 * math.sin(2 * math.pi * 4 * b / N))
        D += amp * np.exp(-(((xx + 0.5 - (x - ox)) ** 2) / (r * r * 1.6) + ((yy + 0.5 - (y - oy)) ** 2) / (r * r)))
    out = Canvas(w, h)
    for th, c, al in ((1.0, 'mist2', 225), (0.55, 'mist2', 170), (0.28, 'mist3', 140)):
        m = (D > th) & (out.a[..., 3] == 0)
        out.a[m, :3] = PAL[c]
        out.a[m, 3] = al
    return out, ox, oy


FIRE_FLAMES = [(-4, 0.9, 0.0), (-1, 1.2, 1.7), (2, 1.0, 3.1), (5, 0.7, 4.4)]


def anim_fire(f):
    """The kettle fire: four tongues of flame licking up out of the coals, each on its own beat, in
    the lamp ramp; embers in the coals breathing; sparks now and then."""
    w, h = 26, 22
    cv = Canvas(w, h)
    bx, by = w // 2, h - 3
    t = 2 * math.pi * f / N
    for (dx, sc, ph) in FIRE_FLAMES:
        hh = (7 + 4 * math.sin(t * 6 + ph) + 2 * math.sin(t * 11 + ph * 2)) * sc
        lean = 1.2 * math.sin(t * 4 + ph) + 0.8 * wind(KETTLE[0], f)
        for k in range(int(hh)):
            q = k / max(1.0, hh)
            hw = (2.4 * sc) * (1 - q) ** 0.8
            cx = bx + dx + lean * q * q * 2
            for x in range(int(cx - hw), int(math.ceil(cx + hw)) + 1):
                u = abs(x + 0.5 - cx) / max(0.6, hw)
                if u > 1:
                    continue
                c = 'lamp5' if (q < 0.45 and u < 0.45) else ('lamp4' if q < 0.7 and u < 0.75 else ('lamp3' if q < 0.85 else 'lamp2'))
                cv.px(x, by - k, c)
    for k in range(9):                     # coals
        x = bx - 6 + k * 1.5
        glow = math.sin(t * 5 + k * 1.3) > 0.2
        cv.px(int(x), by + 1, 'lamp3' if glow else 'lamp1')
        cv.px(int(x), by + 2, 'lamp1' if glow else 'lamp0')
    for s in range(3):                     # sparks rising
        age = (f + s * 32) % 32
        if age < 14:
            cv.px(bx - 3 + s * 3 + int(math.sin(age * 0.7 + s) * 2), by - 10 - age, 'lamp5' if age < 8 else 'lamp3')
    return cv


def anim_steam(f, x0, y0):
    """Steam off the boiling kettle: small soft puffs rising and leaning with the wind."""
    w, h = 40, 44
    yy, xx = np.mgrid[0:h, 0:w]
    D = np.zeros((h, w))
    for j in range(8):
        b = j * 12
        age = (f - b) % N
        if age >= 36:
            continue
        a = age / 36.0
        x = 12 + a * 10 * wind(x0, f) + math.sin(a * 4 + j) * 2.5
        y = h - 4 - a * 36
        r = 1.6 + 4.0 * a
        D += 1.3 * (1 - a) * np.exp(-(((xx + 0.5 - x) ** 2) + ((yy + 0.5 - y) ** 2)) / (r * r))
    out = Canvas(w, h)
    for th, c, al in ((0.9, 'mist6', 210), (0.45, 'mist5', 150)):
        m = (D > th) & (out.a[..., 3] == 0)
        out.a[m, :3] = PAL[c]
        out.a[m, 3] = al
    return out


def anim_drip(f, period, phase=0):
    """A drop of syrup gathering on the spile's lip, falling into the bucket, a ring spreading."""
    cv = Canvas(5, 9)
    t = (f + phase) % period
    grow = period - 8
    if t < grow:
        if t > grow * 0.4:
            cv.px(2, 0, 'lamp4')
        if t > grow * 0.75:
            cv.px(2, 1, 'lamp3')
    elif t < grow + 4:
        k = t - grow
        y = int(1 + k * k * 0.9)
        cv.px(2, y, 'lamp4')
        cv.px(2, y + 1, 'lamp2')
    else:
        k = t - grow - 4
        if k < 3:
            cv.px(2 - k, 8, 'lamp5')
            cv.px(2 + k, 8, 'lamp5')
            if k == 0:
                cv.px(2, 7, 'lamp5')
    return cv


LEAF_POSES = [["56", "43"], [".5", "54", "3."], ["5.", "45", ".3"], ["654"]]


def anim_leaves(f):
    """A few leaves coming off the Wrung Ash and turning as they fall to the clearing (one of them
    violet). Each loops over the 96 frames."""
    cv = Canvas(W, H)
    falls = [((120, 250, 80), 0, 'ashleaf', 96, 1), ((240, 290, 100), 31, 'ashleaf', 96, 1),
             ((290, 270, 66), 62, 'spirit', 96, 0), ((60, 250, 75), 17, 'ashleaf', 96, 0),
             ((180, 300, 106), 77, 'ashleaf', 96, 1)]
    for (pt, ph, ramp, per, shift) in falls:
        sx, sy = P(*pt)
        t = ((f + ph) % per) / per
        x = sx + 30 * t + 9 * math.sin(t * 9 + ph) + 14 * wind(sx, f) * t
        y = sy + t * (GROUND_Y + 60 - sy)
        pose = LEAF_POSES[int(t * 24 + ph) % 4]
        for j, row in enumerate(pose):
            for i, ch in enumerate(row):
                if ch != '.':
                    n = len(RAMPS[ramp])
                    cv.px(int(x) + i, int(y) + j, f'{ramp}{min(n - 1, int(ch) - 1 + shift)}')
    return cv


def anim_lantern(f, i):
    import ash_props as PR
    flick = 0.85 + 0.15 * math.sin(2 * math.pi * (f * 7 / N + i * 0.37)) * math.sin(2 * math.pi * f * 3 / N)
    s = outlined(PR.lantern(11, lit=flick))
    return s


def lantern_frames(f, beam_y_screen):
    """Both porch lanterns, swinging on their cords behind the gust, flickering."""
    cv = Canvas(W, H)
    for i, x in enumerate(LANTERN_X):
        ax, ay = P(x, BEAM_Y - 2.4, POSTS[0][1])
        s = sway(ax, f, amp=1.1, lag=3.0 + i * 2) 
        dx = int(round(s))
        spr = anim_lantern(f, i)
        top = int(ay) + 7
        cv.line(int(ax), int(ay), int(ax) + dx, top, 'paper1')
        cv.blit(spr, int(ax) + dx - spr.w // 2, top)
    return cv


LANTERN_X = (50.0, 125.0, 168.0)
BEAM_Y = EAVE + PITCH * (POSTS[0][1] - EZ0) - EAVE_T - 2.5


def sign_frame(f):
    import ash_props as PR
    board = outlined(PR.sign_board(30, 13, 'WOOD', seed=4))
    cv = Canvas(40, 34)
    s = sway(SIGN_AT[0], f, amp=1.0, lag=2.0)
    dx = int(round(s * 0.8))
    cv.line(6, 0, 6 + dx, 10, 'paper1')
    cv.line(27, 0, 27 + dx, 10, 'paper1')
    cv.blit(board, 2 + dx, 10)
    return cv


# ---------------------------------------------------------------- the outside scene
def ground_shade(cv):
    """The cabin's shade on the clearing: ground points the sun cannot reach go a step darker."""
    ys, xs = np.nonzero(cv.a[..., 3] > 0)
    sel = ys >= GROUND_Y
    ys, xs = ys[sel], xs[sel]
    z = (SY0 - (ys + 0.5)) / B_
    x = xs + 0.5 - SX0 + A_ * z
    near = (x > -40) & (x < 230) & (z > -60) & (z < 120)
    pts = np.stack([x[near], np.full(near.sum(), 0.3), z[near]], 1)
    sh = shadowed(pts, np.array([-0.55, 1.4, -0.5]) / np.linalg.norm([-0.55, 1.4, -0.5]))
    for y, x_ in zip(ys[near][sh], xs[near][sh]):
        cv.shift(x_, y, -1)


def build_outside():
    rng = random.Random(7)
    bd = backdrop()
    gr = ground()
    ground_shade(gr)
    sap = sap_trees_layer()
    sc, core = build_hut()
    hut = K.to_canvas(sc)
    hut.a = AP.selout(hut.a)
    hut.a = AP.despeckle(hut.a)
    dress_hut(hut)
    props, hot = props_layer(rng)
    # a small arrow board round the side of the cabin: the way to the yard
    arrow = Canvas(22, 26)
    for y in range(6, 26):
        arrow.px(10, y, 'ash5'); arrow.px(11, y, 'ash3')
    for y in range(0, 7):
        for x in range(0, 20 - abs(y - 3)):
            arrow.px(x, y, 'ash6' if y < 3 else 'ash4')
    pixel.text(arrow, 3, 1, 'YARD', 'char1') if False else None
    for x in range(2, 14, 4):
        arrow.px(x, 3, 'char1')
    arrow = outlined(arrow)
    props.blit(arrow, 132, 236)
    front = Canvas(W, H)
    foot_plants(front)
    for (x, y, nm, flip) in ((0, 360, 'fern', False), (14, 362, 'tuft_b', True), (600, 361, 'fern', True),
                             (626, 362, 'tuft_a', False), (96, 358, 'fern_small', False), (520, 360, 'tuft_c', True)):
        front.blit(outlined(stamp_canvas(nm, 'ashleaf', -1, flip=flip)), x, y - len(K.STAMPS[nm]) - 1)
    # moving things
    frames = {k: [] for k in ('window_glow', 'scar_glow', 'drips', 'sign', 'lanterns', 'fire', 'smoke', 'leaves')}
    win_rects = [(Pi(WINDOW[0], WINDOW[3], 0), Pi(WINDOW[1], WINDOW[2], 0)), (Pi(HATCH[0], HATCH[3], 0), Pi(HATCH[1], HATCH[2], 0))]
    cys, cxs = np.nonzero(core)
    for f in range(N):
        # the windows breathe
        a = np.zeros((H, W, 4), np.uint8)
        k = 0.5 + 0.5 * math.sin(2 * math.pi * f * 3 / N) * math.sin(2 * math.pi * f * 5 / N + 1.0)
        for (x0, y0), (x1, y1) in win_rects:
            reg = hut.a[y0:y1, x0:x1].copy()
            if k < 0.3:
                for c_hi, c_lo in (('lamp3', 'lamp2'), ('lamp2', 'lamp1')):
                    mm = np.all(reg[..., :3] == PAL[c_hi], -1)
                    reg[mm, :3] = PAL[c_lo]
            a[y0:y1, x0:x1] = reg
        frames['window_glow'].append(a)
        # the scar's heartwood glows and fades
        a = np.zeros((H, W, 4), np.uint8)
        g = math.sin(2 * math.pi * f * 2 / N)
        for y, x in zip(cys, cxs):
            c = tuple(int(v) for v in hut.a[y, x, :3])
            n = 1 if g > 0.35 else (0 if g > -0.4 else -1)
            a[y, x, :3] = step(c, n)
            a[y, x, 3] = 255
        frames['scar_glow'].append(a)
        # drips
        a = Canvas(W, H)
        for i, (tx, ty) in enumerate(TAPS):
            a.blit(anim_drip(f, 24 if i == 0 else 32, i * 7), tx + 4, ty + 2)
        frames['drips'].append(a.a)
        a = Canvas(W, H)
        a.blit(sign_frame(f), SIGN_AT[0] - 2, SIGN_AT[1] - 8)
        frames['sign'].append(a.a)
        frames['lanterns'].append(lantern_frames(f, 0).a)
        a = Canvas(W, H)
        fire = anim_fire(f)
        a.blit(fire, KETTLE[0] - fire.w // 2, KETTLE[1] - fire.h + 2)
        st = anim_steam(f, KETTLE[0], KETTLE[1])
        a.blit(st, KETTLE[0] - 10, KETTLE[1] - 30 - st.h + 6)
        frames['fire'].append(a.a)
        sm, ox, oy = anim_smoke(f)
        a = Canvas(W, H)
        a.blit(sm, ox, oy)
        frames['smoke'].append(a.a)
        frames['leaves'].append(anim_leaves(f).a)
    layers = [
        dict(name='00_backdrop', frames=bd.a, note='the misty forest behind the clearing'),
        dict(name='01_ground', frames=gr.a),
        dict(name='02_sap_trees', frames=sap.a),
        dict(name='03_drips', frames=frames['drips'], fps=FPS),
        dict(name='04_hut', frames=hut.a, note='the cabin and the Wrung Ash, dressed with leaves and moss'),
        dict(name='05_window_glow', frames=frames['window_glow'], fps=FPS),
        dict(name='06_scar_glow', frames=frames['scar_glow'], fps=FPS),
        dict(name='07_props', frames=props.a),
        dict(name='08_sign', frames=frames['sign'], fps=FPS),
        dict(name='09_lanterns', frames=frames['lanterns'], fps=FPS),
        dict(name='10_fire_steam', frames=frames['fire'], fps=FPS),
        dict(name='11_smoke', frames=frames['smoke'], fps=FPS, note='semi-transparent (alpha 120 / 180 / 230)'),
        dict(name='12_front', frames=front.a),
        dict(name='13_leaves', frames=frames['leaves'], fps=FPS),
    ]
    # points and hotspots
    door = Pi((DOOR[0] + DOOR[1]) / 2, FLOOR, 0)
    porch = [Pi(x, FLOOR, -12) for x in (14.0, 40.0, 110.0, 150.0)]
    steps = [Pi((s[0] + s[1]) / 2 + dx, s[2], (s[3] + s[4]) / 2) for s in STEPS for dx in (-8.0, 10.0)]
    gx, gy = Pi((STEPS[1][0] + STEPS[1][1]) / 2, 0, STEPS[1][4] - 1)
    cw0 = Pi(PANEL[0] + 1, WALL_TOP - 8, 0)
    cw1 = Pi(PANEL[1] - 1, FLOOR + 3, 0)
    dx0, dy0 = Pi(DOOR[0], DOOR[2], 0)
    dx1, dy1 = Pi(DOOR[1], FLOOR, 0)
    extra = {
        'tree_species': TREE_SPECIES,
        'ground_centre': [gx, gy], 'door': list(door), 'porch': [list(p) for p in porch],
        'steps': [list(p) for p in steps], 'climb_wall': [cw0[0], cw0[1], cw1[0], cw1[1]],
        'hotspot_rects': hot,
        'doors': [{'id': 'door', 'to': 'inside', 'rect': [dx0, dy0, dx1 - dx0, dy1 - dy0], 'label': 'Go in'},
                  {'id': 'yard', 'to': 'backyard', 'rect': [128, 232, 34, 34], 'label': 'Round to the yard'}],
    }
    return layers, extra


def export_outside(out_dir=None):
    out_dir = out_dir or os.path.join(HUT_DIR, 'outside')
    layers, extra = build_outside()
    rec, comps = K.export_scene(out_dir, 'outside', layers, extra)
    return rec


def export_all(what='all'):
    """Everything: the three scenes, the goods' icons, shop.json and shop.html."""
    import ash_hut_inside as INS
    import ash_hut_yard as YRD
    import ash_goods as GOODS
    import ash_shop_page as PAGE
    out = {}
    if what in ('outside', 'all'):
        out['outside'] = export_outside()
    if what in ('inside', 'all'):
        out['inside'] = INS.export_inside(os.path.join(HUT_DIR, 'inside'))[0]
    if what in ('backyard', 'all'):
        out['backyard'] = YRD.export_yard(os.path.join(HUT_DIR, 'backyard'))[0]
    if what in ('items', 'all'):
        GOODS.export_items(os.path.join(OUT_ROOT, 'items'))
    if what in ('page', 'all'):
        shop = PAGE.build_json(HUT_DIR)
        path, n = PAGE.build_page(HUT_DIR, shop)
        out['page'] = (path, n)
    return out


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    r = export_all(what)
    if 'outside' in r:
        print(json.dumps({k: r['outside'][k] for k in ('frames', 'ground_centre', 'door', 'climb_wall', 'tree_species')}))
    if 'page' in r:
        print('shop.html', round(r['page'][1] / 1e6, 2), 'MB')
