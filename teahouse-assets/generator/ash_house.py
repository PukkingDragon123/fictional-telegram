"""The Ashwood tree-house tea shop, and the forest's first goods.

The tribe's tea shop stands at the foot of a huge dead ash tree, raised on stilts and built from
the dead trees' own wood. It speaks the teahouse's building language (menu_teahouse.py: the same
oblique 3/4 view, plank textures laid onto the walls with an exact affine map, a ray-marched,
concave irimoya roof with swept corners, shade traced toward the sun) but it lives outdoors:

  - a dark frame of charred ashwood posts and beams, filled with weathered silver ash planks,
    warmer grey where the eaves shelter them, a few darker boards put in later
  - a bark-shingle roof with moss, fallen ash leaves and a few violet ones, a split-log ridge
    lashed with rope, crossed chigi finials at the gable, a carved spirit eye in the gable
  - the giant ash itself rises beside the house through the roof's end: pale silver bark in a
    net of charcoal fissures, buttress roots, a sacred rope with paper streamers, a split limb
    still violet in its heartwood; its limbs arch over the roof, bare and ashen-leaved
  - stilts of barked ash logs with rope-lashed cross braces, an open stair up to the veranda
  - a mistberry-dyed noren, paper lanterns, a round window glowing warm, a clay chimney smoking,
    wind chimes of ash twigs and bone-white silence root
  - the shop: a counter with an open shelf front, baskets of mistberries, bundles of silence
    root drying from the beam, curls of ashwood bark, crocks, jars, a balance scale, teapot and
    cups, a chalk menu board with rune marks and a hanging sign

Only ash_palette's ramps are used (and the pack's), light from the upper left. Every sprite gets
ash_palette.selout() round its silhouette.

    python3 ash_house.py            # house (96 frames), shop props, item icons, previews
    python3 ash_house.py house      # just the house
    python3 ash_house.py items      # just the item icons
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
from pixel import Canvas, PAL, RAMPS, LOOKUP, step, text
import woodgrain as WG

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_ROOT = os.path.join(HERE, '..', 'ashwood_forest')
N = 96               # frames per loop
FPS = 12
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def C(name):
    return PAL[name]


def RA(name):
    return np.array(RAMPS[name], np.uint8)


# ---------------------------------------------------------------- projection (as menu_teahouse)
A_, B_ = 0.5, 0.25          # one unit of depth (z, away from you) = half a pixel left, a quarter up
W, H = 384, 352             # working canvas (cropped on export)
SX0, SY0 = 112, 338          # screen position of the world origin (front-left corner of the house at the ground)


def P(x, y, z):
    """World (x right along the front, y up, z back) -> screen (float)."""
    return SX0 + x - A_ * z, SY0 - y - B_ * z


def Pi(x, y, z):
    sx, sy = P(x, y, z)
    return int(math.floor(sx)), int(math.floor(sy))


# ---------------------------------------------------------------- the building's measures (world units = px)
PLAT = 62                    # veranda / floor top
DECK_T = 3                   # deck board thickness
BEAM_H = 6                   # the deck's edge beam under the boards
BX0, BX1 = 0, 132            # house body along the front
BZ0, BZ1 = 0, 48             # house body front to back (a multiple of 4)
WALL_TOP = PLAT + 58
EAVE = WALL_TOP + 4          # roof surface at the eave edge
EAVE_T = 5
EZ0, EZ1 = -26, 62           # eaves, front and back
EX0, EX1 = -14, 146          # eaves, left and right
RIDGE_Z = (EZ0 + EZ1) / 2
GX0, GX1 = 4, 140            # the gables (the right one is lost in the trunk)
BARGE = 3
BARGE_T = 3
KICK, KICK_R = 7.0, 26.0
VZ0 = -28                    # veranda front edge
VX0, VX1 = -6, 190           # veranda left and right
VZ1R = 14                    # how far back the veranda runs right of the house (round the trunk)
DOOR = (12, 34)
DOOR_TOP = PLAT + 42
SHOP = (60, 126)             # the open shop front (x)
COUNTER_Y = PLAT + 19        # counter top
SHOP_TOP = PLAT + 46         # head of the shop opening
COUNTER_Z = -9               # counter front
CHIM = (30.0, 40.0, 5.0, 186.0)   # clay chimney: x, z, radius, top

# the giant ash
TX, TZ = 160.0, 22.0         # trunk axis at the ground


def prof(d):
    d = max(0.0, d)
    return 0.42 * d + 0.0092 * d * d


RIDGE_Y = EAVE + prof(RIDGE_Z - EZ0)
HG = prof(GX0 - EX0)
GABLE_Y = EAVE + HG


@njit(cache=True)
def _prof(d):
    if d < 0.0:
        d = 0.0
    return 0.42 * d + 0.0092 * d * d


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
F_FRONT, F_HIP, F_BACK, F_RHIP = 1, 2, 3, 4
F_FASCIA, F_SFASCIA, F_RFASCIA = 10, 11, 12
F_BARGE, F_BARGE_U, F_GABLE = 20, 21, 25
F_RIDGE, F_RIDGE_END = 30, 32
F_CHIM, F_CHIM_TOP = 40, 42
F_HIPR = 50
F_TRUNK = 60


@njit(cache=True)
def _kick(x, z):
    k = 0.0
    for i in range(4):
        cx = EX0 if i % 2 == 0 else EX1
        cz = EZ0 if i < 2 else EZ1
        r = math.sqrt((x - cx) ** 2 + (z - cz) ** 2)
        if r < KICK_R:
            t = 1.0 - r / KICK_R
            v = KICK * t * t * t
            if v > k:
                k = v
    return k


@njit(cache=True)
def _roof(x, z):
    """(top height, thickness, part) of the roof shell over plan point (x, z)."""
    dF, dB, dL, dR = z - EZ0, EZ1 - z, x - EX0, EX1 - x
    df = min(dF, dB)
    ds = min(dL, dR)
    hf = _prof(df)
    hs = _prof(ds)
    k = _kick(x, z)
    if GX0 - BARGE <= x <= GX1 + BARGE and hf >= HG:
        t = EAVE_T
        if x < GX0 or x > GX1:
            t = BARGE_T
        return EAVE + hf + k, t, 2 if (x < GX0 or x > GX1) else 0
    if hf <= hs:
        return EAVE + hf + k, EAVE_T, 0
    return EAVE + hs + k, EAVE_T, 1


RIDGE_R = 3.2               # the split-log ridge: radius
HIPR_W, HIPR_H = 1.8, 2.0
GABLE_D, GABLE_E = 2.0, 0.5


@njit(cache=True)
def _in_trunk(x, y, z):
    if y < -2.0 or y > TRUNK_TOP:
        return False
    cx, cz = trunk_axis(y)
    dx, dz = x - cx, z - cz
    if abs(dx) > 62.0 or abs(dz) > 62.0:
        return False
    return strand_field(x, y, z)[0] < 0.0


@njit(cache=True)
def _inside(x, y, z):
    """0 none, 1 roof shell, 2 attic behind the gable, 3 ridge log, 4 chimney, 5 hip ridge, 6 trunk."""
    if _in_trunk(x, y, z):
        return 6
    cx, cz, cr, ctop = CHIM
    dd = (x - cx) ** 2 + (z - cz) ** 2
    if y <= ctop and y >= EAVE and dd <= cr * cr:
        return 4
    if ctop < y <= ctop + 2.0 and dd <= (cr + 1.0) ** 2:
        return 4
    rtop = EAVE + _prof(RIDGE_Z - EZ0)
    if GX0 - BARGE - 1.5 <= x <= GX1 + BARGE:
        dy = y - (rtop + RIDGE_R * 0.35)
        if dy * dy + (z - RIDGE_Z) ** 2 <= RIDGE_R * RIDGE_R:
            return 3
    if not (EX0 <= x <= EX1 and EZ0 <= z <= EZ1):
        return 0
    top, t, part = _roof(x, z)
    if part == 1 or (part == 0 and _prof(min(z - EZ0, EZ1 - z)) < HG):
        dF, dB, dL, dR = z - EZ0, EZ1 - z, x - EX0, EX1 - x
        g = min(abs(min(dF, dB) - min(dL, dR)), 9.0)
        if g < HIPR_W and min(min(dF, dB), min(dL, dR)) < GX0 - EX0:
            bump = HIPR_H * (1.0 - (g / HIPR_W) ** 2)
            if top - t <= y <= top + bump:
                return 5
    if top - t <= y <= top:
        return 1
    if GX0 <= x <= GX1 and y <= top and y >= EAVE + HG - GABLE_D:
        if _prof(min(z - EZ0, EZ1 - z)) >= HG - GABLE_E:
            return 2
    return 0


@njit(cache=True)
def _march(sx0, sy0, w, h, z0, z1, dz):
    out_s = np.zeros((h, w), np.int32)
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
                        cx, cz, cr, ctop = CHIM
                        if py > ctop - 0.05 or y > ctop:
                            f = F_CHIM_TOP
                        else:
                            f = F_CHIM
                    elif s == 3:
                        if px < GX0 - BARGE - 1.5:
                            f = F_RIDGE_END
                        else:
                            f = F_RIDGE
                    elif s == 5:
                        f = F_HIPR
                    elif s == 2:
                        f = F_GABLE if x < GX1 else F_RHIP
                    else:
                        top, t, part = _roof(x, z)
                        ptop, pt, ppart = _roof(px, pz) if k > 0 else (top, t, part)
                        above = k > 0 and EX0 <= px <= EX1 and EZ0 <= pz <= EZ1 and py > ptop and ppart == part
                        if part == 2 and abs(x - (GX0 - BARGE)) < 0.35 and y < top - 0.35:
                            f = F_BARGE
                        elif part == 2 and y < top - BARGE_T + 0.4:
                            f = F_BARGE_U
                        elif above or y > top - 0.35:
                            if part == 1:
                                f = F_HIP if x < (EX0 + EX1) / 2 else F_RHIP
                            else:
                                f = F_FRONT if z < RIDGE_Z else F_BACK
                        elif pz < EZ0:
                            f = F_FASCIA
                        elif px < EX0:
                            f = F_SFASCIA
                        elif part == 2:
                            f = F_BARGE
                        elif abs(x - GX0) < 0.35 and _prof(min(z - EZ0, EZ1 - z)) >= HG:
                            f = F_GABLE
                        else:
                            f = F_RFASCIA
                    out_s[j, i] = s
                    out_f[j, i] = f
                    out_p[j, i, 0] = x
                    out_p[j, i, 1] = y
                    out_p[j, i, 2] = z
                    break
                px, py, pz = x, y, z
    return out_s, out_f, out_p


def march():
    return _march(0.0, 0.0, W, H, -60.0, 110.0, 0.05)


# ---------------------------------------------------------------- the depth-buffered scene
class Scene:
    """rgb + alpha + depth (world z along the eye ray: smaller is nearer) + a part id per pixel."""

    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.rgb = np.zeros((h, w, 3), np.uint8)
        self.al = np.zeros((h, w), np.uint8)
        self.z = np.full((h, w), np.inf)
        self.part = np.zeros((h, w), np.int16)

    def put(self, ys, xs, rgb, z, part=0):
        ys = np.asarray(ys, int).ravel()
        xs = np.asarray(xs, int).ravel()
        n = len(ys)
        rgb = np.asarray(rgb, np.uint8)
        rgb = np.broadcast_to(rgb, (n, 3)) if rgb.ndim == 1 else rgb.reshape(n, 3)
        z = np.asarray(z, float)
        z = np.full(n, float(z)) if z.ndim == 0 else z.ravel()
        ok = (ys >= 0) & (ys < self.h) & (xs >= 0) & (xs < self.w)
        ys, xs, rgb, z = ys[ok], xs[ok], rgb[ok], z[ok]
        win = z <= self.z[ys, xs]
        ys, xs = ys[win], xs[win]
        self.rgb[ys, xs] = rgb[win]
        self.al[ys, xs] = 255
        self.z[ys, xs] = z[win]
        self.part[ys, xs] = part

    def canvas(self):
        cv = Canvas(self.w, self.h)
        cv.a[..., :3] = self.rgb
        cv.a[..., 3] = self.al
        return cv

    def sprite(self, spr, x, y, z, part=0):
        """Blit a painted RGBA sprite (Canvas or array) at screen (x, y) with one depth z."""
        a = spr.a if isinstance(spr, Canvas) else spr
        ys, xs = np.nonzero(a[..., 3] > 0)
        zz = z if np.ndim(z) == 0 else np.asarray(z)[ys, xs]
        self.put(ys + int(y), xs + int(x), a[ys, xs, :3], zz, part)


def plane(scene, tex, O, U, V, part, zbias=0.0):
    """Lay canvas `tex` onto the plane through O spanned by U (one texel across) and V (one texel
    down), as menu_teahouse.warp, writing depth."""
    s0 = np.array(P(*O))
    pu = np.array([U[0] - A_ * U[2], -U[1] - B_ * U[2]])
    pv = np.array([V[0] - A_ * V[2], -V[1] - B_ * V[2]])
    M = np.array([[pu[0], pv[0]], [pu[1], pv[1]]])
    Mi = np.linalg.inv(M)
    tw, th = tex.w, tex.h
    cs = [s0, s0 + pu * tw, s0 + pv * th, s0 + pu * tw + pv * th]
    x0 = max(0, int(math.floor(min(c[0] for c in cs))) - 1)
    x1 = min(scene.w, int(math.ceil(max(c[0] for c in cs))) + 1)
    y0 = max(0, int(math.floor(min(c[1] for c in cs))) - 1)
    y1 = min(scene.h, int(math.ceil(max(c[1] for c in cs))) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dx = xx + 0.5 - s0[0]
    dy = yy + 0.5 - s0[1]
    u = Mi[0, 0] * dx + Mi[0, 1] * dy
    v = Mi[1, 0] * dx + Mi[1, 1] * dy
    i = np.floor(u + 1e-7).astype(int)
    j = np.floor(v + 1e-7).astype(int)
    ok = (i >= 0) & (i < tw) & (j >= 0) & (j < th)
    ii, jj = np.where(ok, i, 0), np.where(ok, j, 0)
    ok &= tex.a[jj, ii, 3] > 0
    z = O[2] + u * U[2] + v * V[2] + zbias
    scene.put(yy[ok], xx[ok], tex.a[jj[ok], ii[ok], :3], z[ok], part)


# ---------------------------------------------------------------- wind (one gust per loop, exactly periodic)
def wind(x, f):
    t = (f % N) / N
    Lp = W + 420.0
    front = t * Lp - 210.0
    d = ((x - front + Lp / 2) % Lp - Lp / 2) / 110.0
    gust = math.exp(-d * d)
    breeze = 0.2 + 0.08 * math.sin(2 * math.pi * 2 * t + x * 0.012)
    return min(1.0, breeze + 0.8 * gust)


def sway(x, f, amp=1.0, lag=0.0):
    w0 = wind(x, f - lag)
    w1 = wind(x, f - lag - 3)
    return amp * (w0 * 1.6 + (w0 - w1) * 2.2 - 0.35)


# ---------------------------------------------------------------- palette helpers
def tone(ramp, i):
    n = len(RAMPS[ramp])
    return f'{ramp}{max(0, min(n - 1, int(i)))}'


ASH2SOIL = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 6, 8: 6}


def warm(cv, x, y):
    """An ash pixel -> the warmer ashsoil grey of the same value (sheltered wood, lamp-warmed wood)."""
    p = cv.get(x, y)
    if p[3] == 0:
        return
    hit = LOOKUP.get(p[:3])
    if hit and hit[0] == 'ash':
        cv.px(x, y, f'ashsoil{ASH2SOIL[hit[1]]}')


def hsh(*a):
    """Deterministic hash of ints -> [0, 1)."""
    h = 2166136261
    for v in a:
        h = ((h ^ (int(v) & 0xffffffff)) * 16777619) & 0xffffffff
    h ^= h >> 13
    h = (h * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65536.0


# ---------------------------------------------------------------- wood recipes
def ash_planks(cv, rng, x0, x1, y0, y1, base=5, widths=(4, 5, 5, 6, 7), lit=True, replaced=0.1, seed=0.0,
               contrast=0.6, seam=1):
    """Weathered vertical ash boards: silver-grey, a dark seam and a lit edge, the grain pass in the
    ash ramp, every board its own tone; now and then a darker board put in later (warmer, ashsoil)."""
    x = x0
    k = 0
    while x < x1:
        pw = min(rng.choice(widths), x1 - x)
        r = rng.random()
        ramp, b = 'ash', base
        if r < replaced:
            ramp, b = 'ashsoil', base - 2
        elif r < replaced + 0.28:
            b = base - 1
        elif r < replaced + 0.36:
            b = base + 1
        cv.rect(x, y0, pw, y1 - y0, tone(ramp, b))
        WG.grain_pass(cv, x + 1, y0, x + pw, y1, 'v', seed=seed + x * 0.37, board=max(1, pw - 1), contrast=contrast,
                      ramps=('ash', 'ashsoil'))
        cv.vline(x, y0, y1 - 1, tone(ramp, seam if ramp == 'ash' else seam))
        if lit and pw > 3:
            cv.vline(x + 1, y0, y1 - 1, tone(ramp, b + 1))
        # wooden pegs near the top and bottom of the board
        for py in (y0 + 3, y1 - 4):
            if pw > 3 and y0 + 2 < py < y1 - 2 and rng.random() < 0.7:
                cv.px(x + pw // 2, py, tone(ramp, b - 2))
                cv.px(x + pw // 2 - 1, py - 1, tone(ramp, b + 1))
        x += pw
        k += 1


def char_timber(cv, x0, x1, y0, y1, along='v', seed=0.0, lit_left=True, lift=0):
    """Charred ashwood (the tribe chars its posts and beams): near-black wood, its lit edge a step
    paler with a few glints where the char has cracked, a check across the grain now and then."""
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    L = h if along == 'v' else w
    Wd = w if along == 'v' else h
    checks = set()
    u = int(hsh(int(seed * 7), 1) * 6)
    while u < L:
        checks.add(u)
        u += 5 + int(hsh(int(seed * 7), u) * 5)
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            u, v = (yy - y0, xx - x0) if along == 'v' else (xx - x0, yy - y0)
            i = 2 + lift
            if v == 0:
                i = 3 + lift
                if hsh(u, int(seed), 9) < 0.25:
                    i = 4 + lift                       # a glint on the lit edge
            elif v == Wd - 1 and Wd > 2:
                i = 1 + lift
            if u in checks and 0 < v < Wd - 1:
                i = max(0, i - 2)                      # a check across the grain
            elif u - 1 in checks and v == 0:
                i = max(0, i - 1)
            c = ['char0', 'char1', 'char2', 'ash2', 'ash3', 'ash4'][max(0, min(5, i))]
            cv.px(xx, yy, c)


def rope_wrap(cv, x, y, w, h, along='h', lit=True):
    """A rope lashing: tight turns of tan fibre, each turn lit on its upper left."""
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            k = (xx - x) if along == 'h' else (yy - y)
            q = (xx - x) + (yy - y) if along == 'h' else (yy - y) + (xx - x)
            c = 'paper3' if q % 3 == 0 else ('paper2' if q % 3 == 1 else 'paper1')
            if along == 'h' and yy == y + h - 1:
                c = 'paper1' if c != 'paper3' else 'paper2'
            if along == 'v' and xx == x + w - 1:
                c = 'paper1' if c != 'paper3' else 'paper2'
            cv.px(xx, yy, c)


def spirit_spiral(cv, cx, cy, r=3, groove='char0', inlay='spirit2', glow='spirit3', lit=None):
    """A carved spirit mark: a small spiral cut into the wood, its groove inlaid with the old violet."""
    pts = []
    n = int(10 * r)
    for i in range(n):
        t = i / (n - 1)
        a = t * 2.6 * math.pi
        rr = 0.4 + t * (r - 0.4)
        pts.append((int(round(cx + math.cos(a) * rr)), int(round(cy + math.sin(a) * rr * 0.9))))
    seen = set()
    for i, (x, y) in enumerate(pts):
        if (x, y) in seen:
            continue
        seen.add((x, y))
        cv.px(x, y, inlay if i % 4 else glow)
        if lit:
            cv.px(x + 1, y + 1, groove) if cv.get(x + 1, y + 1)[:3] != PAL[inlay] else None


# ---------------------------------------------------------------- the front wall
def front_wall(rng):
    """Texture of the front wall: x = world x (0..BX1), row = WALL_TOP - y."""
    w, h = BX1 - BX0, WALL_TOP - PLAT
    cv = Canvas(w, h)
    r = lambda y: WALL_TOP - y
    ash_planks(cv, rng, 0, w, 0, h, base=6, seed=1.0, seam=2)
    # the eaves shelter the top: the boards there stay warmer
    for yy in range(0, r(PLAT + 40)):
        t = yy / max(1, r(PLAT + 40))
        for xx in range(w):
            if yy < r(PLAT + 46) or BAYER4[yy % 4][xx % 4] > (t - 0.75) / 0.25:
                warm(cv, xx, yy)
    # rain run-off streaks and grime at the foot
    for _ in range(9):
        sx = rng.randint(2, w - 3)
        ln = rng.randint(5, 16)
        y0 = r(PLAT + 44) + rng.randint(0, 4)
        for k in range(ln):
            if k < ln * 0.7 or k % 2 == 0:
                cv.shift(sx, y0 + k, -1)
    for yy in range(h - 5, h):
        for xx in range(w):
            if BAYER4[yy % 4][xx % 4] < (yy - (h - 5)) / 5.0:
                cv.shift(xx, yy, -1)
    # the door: a warm dark room behind the noren, lamp light pooling on the floor
    x0, x1 = DOOR
    dt = r(DOOR_TOP)
    for yy in range(dt, h):
        for xx in range(x0, x1):
            t = (yy - dt) / (h - dt)
            u = (xx - x0) / (x1 - x0)
            g = math.exp(-((u - 0.62) / 0.35) ** 2) * t ** 1.3
            v = 0.12 + 0.85 * g + (BAYER4[yy % 4][xx % 4] - 0.5) * 0.12
            c = 'ashsoil0' if v < 0.22 else ('ashsoil1' if v < 0.36 else ('lamp0' if v < 0.52 else
                                                                         ('lamp1' if v < 0.7 else 'lamp2')))
            cv.px(xx, yy, c)
    for xx in range(x0, x1):                                    # the inner sill catching the light
        cv.px(xx, h - 3, 'lamp2' if x0 + 3 < xx < x1 - 4 else 'lamp1')
        cv.px(xx, h - 2, 'ashsoil2')
        cv.px(xx, h - 1, 'ashsoil1')
    for yy in range(dt + 2, h - 6):                             # a tansu inside, at the back
        for xx in range(x1 - 7, x1 - 2):
            c = 'ashsoil2' if (yy - dt) % 6 else 'ashsoil1'
            if xx == x1 - 7:
                c = 'lamp1' if (yy - dt) % 6 else 'ashsoil2'
            cv.px(xx, yy, c)
    # the shop opening: the warm shop inside
    shop_inside(cv, rng, SHOP[0], r(SHOP_TOP), SHOP[1], r(COUNTER_Y))
    # the frame: charred posts and beams
    char_timber(cv, 0, 4, 0, h, 'v', seed=1.0)                              # corner post
    char_timber(cv, DOOR[0] - 3, DOOR[0], 0, h, 'v', seed=2.0)              # door jambs
    char_timber(cv, DOOR[1], DOOR[1] + 3, 0, h, 'v', seed=3.0)
    char_timber(cv, SHOP[0] - 4, SHOP[0], 0, h, 'v', seed=4.0)               # shop posts
    char_timber(cv, SHOP[1], SHOP[1] + 2, 0, h, 'v', seed=5.0)
    char_timber(cv, w - 4, w, 0, h, 'v', seed=6.0)                          # corner post (by the trunk)
    char_timber(cv, 0, w, 0, 5, 'h', seed=7.0)                              # head beam under the eaves
    char_timber(cv, 0, w, h - 3, h, 'h', seed=8.0)                          # sill on the deck
    char_timber(cv, DOOR[0] - 4, DOOR[1] + 4, dt - 4, dt, 'h', seed=9.0)    # door lintel
    char_timber(cv, SHOP[0] - 4, SHOP[1] + 2, r(SHOP_TOP) - 4, r(SHOP_TOP), 'h', seed=10.0)   # shop head
    char_timber(cv, 0, DOOR[0] - 3, r(PLAT + 30), r(PLAT + 30) + 3, 'h', seed=11.0)           # tie rail
    char_timber(cv, DOOR[1] + 3, SHOP[0] - 4, r(PLAT + 30), r(PLAT + 30) + 3, 'h', seed=12.0)
    # carved spirit marks with the old violet in the grooves: on the lintel and the head beam
    for sx in (DOOR[0] + 6, DOOR[1] - 6):
        spirit_spiral(cv, sx, dt - 2, r=1.6)
    cx = (DOOR[0] + DOOR[1]) // 2
    for (dx, c) in ((-1, 'spirit2'), (0, 'spirit3'), (1, 'spirit2')):       # a little eye between them
        cv.px(cx + dx, dt - 3, c)
    cv.px(cx, dt - 2, 'spirit1')
    for sx in range(SHOP[0] + 8, SHOP[1] - 4, 16):
        cv.px(sx, r(SHOP_TOP) - 2, 'spirit2')
        cv.px(sx + 1, r(SHOP_TOP) - 3, 'spirit3')
        cv.px(sx + 2, r(SHOP_TOP) - 2, 'spirit2')
    # rope lashings where the rails meet the posts
    for (x, y) in ((4, r(PLAT + 30) - 1), (DOOR[0] - 6, r(PLAT + 30) - 1), (DOOR[1] + 3, r(PLAT + 30) - 1),
                   (SHOP[0] - 7, r(PLAT + 30) - 1)):
        rope_wrap(cv, x, y, 3, 5, 'v')
    return cv


def shop_inside(cv, rng, x0, y0, x1, y1):
    """What you see through the shop front: the back wall in lamp light, shelves of crocks and jars,
    bundles drying in the dark under the roof. Lit from a lantern inside, left of centre."""
    w, h = x1 - x0, y1 - y0
    lx, ly = x0 + w * 0.42, y0 + 6
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            d = math.hypot((xx - lx) / 1.6, (yy - ly) * 1.0)
            g = max(0.0, 1.0 - d / 30.0)
            v = 0.1 + 0.9 * g + (BAYER4[yy % 4][xx % 4] - 0.5) * 0.14
            c = ('ashsoil0' if v < 0.18 else 'ashsoil1' if v < 0.3 else 'ashsoil2' if v < 0.44 else
                 'ashsoil3' if v < 0.6 else 'lamp1' if v < 0.78 else 'lamp2')
            cv.px(xx, yy, c)
    # two shelves on the back wall, each with its row of jars and crocks
    for sy in (y0 + 9, y0 + 17):
        for xx in range(x0 + 2, x1 - 2):
            p = cv.get(xx, sy)[:3]
            lit = p in (PAL['lamp1'], PAL['lamp2'], PAL['ashsoil3'])
            cv.px(xx, sy, 'ashsoil4' if lit else 'ashsoil2')
            cv.px(xx, sy + 1, 'ashsoil1' if lit else 'ashsoil0')
        xx = x0 + 3 + rng.randint(0, 2)
        while xx < x1 - 6:
            kind = rng.random()
            jw = rng.randint(3, 5)
            jh = rng.randint(4, 6)
            d = math.hypot((xx + jw / 2 - lx) / 1.6, sy - ly)
            lit = max(0.0, 1.0 - d / 30.0)
            if kind < 0.45:          # crock
                ramp = 'copper' if rng.random() < 0.5 else 'ashsoil'
            elif kind < 0.75:        # glass jar of berries
                ramp = 'mistberry'
            else:                    # pale jar of root
                ramp = 'silroot'
            base = 1 + int(lit * 3)
            for j in range(jh):
                for i in range(jw):
                    if (j == 0 and i in (0, jw - 1)):
                        continue
                    c = base + (1 if i == 0 else (-1 if i == jw - 1 else 0))
                    if j == 0:
                        c = base + 1
                    cv.px(xx + i, sy - jh + j, tone(ramp, c))
            if ramp != 'mistberry':
                cv.hline(xx + 1, xx + jw - 2, sy - jh - 1, tone('ashsoil', base))   # a lid / cloth
            xx += jw + rng.randint(1, 3)
    # the lantern inside, hanging from a beam
    cx = int(lx)
    cv.vline(cx, y0, y0 + 2, 'ashsoil0')
    for (dx, dy, c) in ((-1, 3, 'lamp3'), (0, 3, 'lamp4'), (1, 3, 'lamp3'), (-1, 4, 'lamp4'), (0, 4, 'lamp5'),
                        (1, 4, 'lamp3'), (-1, 5, 'lamp3'), (0, 5, 'lamp4'), (1, 5, 'lamp2'), (0, 6, 'ashsoil0')):
        cv.px(cx + dx, y0 + dy, c)
    cv.hline(x0, x1 - 1, y0, 'ashsoil0')


# ---------------------------------------------------------------- the side wall (x = 0, seen at 2:1)
def side_wall(rng):
    """The left wall, lit by the sun. Columns are half units of depth from the back (z = BZ1) to the
    front corner (z = 0)."""
    w, h = (BZ1 - BZ0) // 2, WALL_TOP - PLAT
    cv = Canvas(w, h)
    r = lambda y: WALL_TOP - y
    ash_planks(cv, rng, 0, w, 0, h, base=6, widths=(4, 5, 6), lit=False, replaced=0.08, seed=5.0, contrast=0.5, seam=3)
    for yy in range(0, r(PLAT + 44)):
        for xx in range(w):
            if yy < r(PLAT + 50) or BAYER4[yy % 4][xx % 4] > 0.5:
                warm(cv, xx, yy)
    for yy in range(h - 4, h):
        for xx in range(w):
            if BAYER4[yy % 4][xx % 4] < (yy - (h - 4)) / 4.0:
                cv.shift(xx, yy, -1)
    char_timber(cv, 0, 2, 0, h, 'v', seed=13.0, lift=1)                     # back corner post
    char_timber(cv, 0, w, 0, 5, 'h', seed=14.0, lift=1)
    char_timber(cv, 0, w, h - 3, h, 'h', seed=15.0, lift=1)
    char_timber(cv, 0, w, r(PLAT + 30), r(PLAT + 30) + 3, 'h', seed=16.0, lift=1)
    return cv


# ---------------------------------------------------------------- shading the roof
VPROF = np.vectorize(prof)
SUN = np.array([-0.75, 0.85, -1.0])
SUN = SUN / np.linalg.norm(SUN)          # toward the sun: from the upper left, in front


def _h2(a, b, salt=0):
    a = np.asarray(a, np.int64)
    b = np.asarray(b, np.int64)
    h = (a * 73856093) ^ (b * 19349663) ^ (salt * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0


SH_COURSE = 4.0          # screen rows per course of bark shingles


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
    return idx, qi, sid, r, k


def _moss_on(names, m, U, V, near, salt, blobs=()):
    """Moss grown into the shingles where the damp sits: a ragged band along the lowest courses and
    a few cushions further up, each shaded like a cushion (lit upper-left rim, dark lower-right)."""
    n = WG.noise2(U / 6.0, V / 4.0, 3.0 + salt) * 0.7 + WG.noise2(U / 2.5, V / 2.0, 9.0 + salt) * 0.3
    dens = n + 0.6 * np.clip(1 - near / 9.0, 0, 1) ** 1.5 - 0.72
    for (bu, bv, ru, rv) in blobs:
        dens = np.maximum(dens, n * 0.6 + 0.62 - np.hypot((U - bu) / ru, (V - bv) / rv) - 0.3)
    hh, ww = m.shape

    def sh(a, dy, dx):
        o = np.zeros_like(a)
        o[max(0, dy):hh + min(0, dy), max(0, dx):ww + min(0, dx)] = \
            a[max(0, -dy):hh - max(0, dy), max(0, -dx):ww - max(0, dx)]
        return o
    grow = m & (dens > 0.06)
    grow = ndimage.binary_closing(grow, np.ones((2, 3), bool)) & m
    grow &= (sh(grow, 1, 0) | sh(grow, -1, 0)) & (sh(grow, 0, 1) | sh(grow, 0, -1))
    lab, nl = ndimage.label(grow)
    if nl:
        size = ndimage.sum(grow, lab, np.arange(1, nl + 1))
        grow &= np.isin(lab, np.nonzero(size >= 12)[0] + 1)
    yy, xx = np.mgrid[0:hh, 0:ww]
    hs = _h2(yy * 3, xx, 17 + salt)
    names[grow] = 'sage3'
    names[grow & (hs < 0.14)] = 'sage4'
    names[grow & (hs > 0.9)] = 'sage2'
    lit = grow & ~sh(grow, 1, 1)
    names[lit] = 'sage4'
    names[lit & ~sh(grow, 1, 0) & (hs < 0.5)] = 'sage5'
    dark = grow & ~sh(grow, -1, -1)
    names[dark] = 'sage2'
    names[grow & ~sh(grow, -1, 0)] = 'sage1'
    return grow


MOSS_FRONT = ((96, -6, 8, 3.5), (22, -7, 6, 3), (64, 4, 5, 2.5), (128, -2, 5, 2.5), (40, 14, 4, 2))
MOSS_HIP = ((14, -6, 6, 3),)


def shade_roof(f, p):
    """The march result -> names per pixel (roof, ridge, gable, chimney); the trunk is done apart."""
    h, w = f.shape
    X, Y, Z = p[..., 0], p[..., 1], p[..., 2]
    names = np.full((h, w), '', object)

    def put(m, idx, ramp):
        n = len(RAMPS[ramp])
        idx = np.clip(idx, 0, n - 1)
        for i in range(n):
            names[m & (idx == i)] = f'{ramp}{i}'

    # the long front slope: bark shingles
    m = f == F_FRONT
    d = Z - EZ0
    q = VPROF(d) + 0.25 * d
    idx, qi, sid, r, k = _shingles(X - EX0, q, 1)
    tonev = 0.5 - 0.8 * (X - EX0) / (EX1 - EX0) + 0.6 * (_h2(sid, qi, 13) - 0.5)
    idx = np.where((tonev > 0.45) & (r > 0) & (r < 3), idx + 1, idx)
    idx = np.where((tonev < -0.35) & (r > 0), idx - 1, idx)
    near_ridge = (RIDGE_Y - (EAVE + VPROF(d))) < 3.5
    idx = np.where(near_ridge, idx - 1, idx)
    put(m, idx, 'ashsoil')
    _moss_on(names, m, X, Z, d, 1, blobs=MOSS_FRONT)
    # the back slope where it shows (behind the ridge, by the trunk)
    m = f == F_BACK
    put(m, np.full((h, w), 2), 'ashsoil')
    # the left hip, lit by the sun
    m = f == F_HIP
    d = X - EX0
    q = VPROF(d) * 1.0
    idx, qi, sid, r, k = _shingles((EZ1 - Z) * 0.5, q, 2, lift=1)
    put(m, idx, 'ashsoil')
    _moss_on(names, m, Z * 0.7, X * 1.4, d * 1.4, 2, blobs=MOSS_HIP)
    m = f == F_RHIP
    put(m, np.full((h, w), 1), 'ashsoil')
    # the eave: three layers of shingle butts, a charred fascia, round rafter ends of peeled ash
    for face, along, lit in ((F_FASCIA, X - EX0, 0), (F_SFASCIA, (EZ1 - Z) * 0.5, 1), (F_RFASCIA, X, -1)):
        m = f == face
        if not m.any():
            continue
        tops = np.zeros((h, w))
        for yy, xx in zip(*np.nonzero(m)):
            tops[yy, xx] = _roof(X[yy, xx], Z[yy, xx])[0]
        t = tops - Y
        sk = np.floor(np.mod(along + 3 * np.floor(t), 7.0)).astype(int)
        layer = (t < 2.6)
        idx = np.where(np.floor(t) == 0, 4, 3) + lit
        idx = np.where(sk == 0, idx - 2, idx)
        idx = np.where(np.floor(t) == 2, idx - 1, idx)
        put(m & layer, idx, 'ashsoil')
        fas = m & (t >= 2.6) & (t < 4.0)
        names[fas] = 'char2' if lit <= 0 else 'ash2'
        names[fas & (t < 3.2)] = 'ash3' if lit >= 0 else 'char2'
        raf = m & (t >= 4.0)
        rk = np.mod(along, 6.0)
        names[raf] = 'char0'
        names[raf & (rk < 3.0)] = 'ash4' if lit >= 0 else 'ash3'                     # a peeled rafter end
        names[raf & (rk < 1.0)] = 'ash6' if lit >= 0 else 'ash4'
        names[raf & (rk >= 2.0) & (rk < 3.0)] = 'ash3'
    # the barge boards over the gable: charred, a lit top edge, a violet inlay line
    m = f == F_BARGE
    if m.any():
        tops = np.zeros((h, w))
        for yy, xx in zip(*np.nonzero(m)):
            tops[yy, xx] = _roof(X[yy, xx], Z[yy, xx])[0]
        t = tops - Y
        names[m] = 'char2'
        names[m & (t < 0.9)] = 'ash3'
        names[m & (t >= 0.9) & (t < 1.6)] = 'ash2'
        names[m & (t >= 2.3)] = 'char1'
        inl = m & (t >= 1.6) & (t < 2.3) & (np.mod(Z + 1.0, 6.0) < 1.2)
        names[inl] = 'spirit2'
    m = f == F_BARGE_U
    names[m] = 'char0'
    names[m & (np.mod(Z, 4.0) < 1.6)] = 'char1'
    # the gable: vertical silver boards under the barge, a tie beam, the carved spirit eye
    m = f == F_GABLE
    if m.any():
        under = np.zeros((h, w))
        for yy, xx in zip(*np.nonzero(m)):
            under[yy, xx] = _roof(GX0 - 0.5, Z[yy, xx])[0] - BARGE_T - Y[yy, xx]
        base = EAVE + HG
        bd = np.floor(Z / 2.0).astype(int)                    # one board every 2 z (one px)
        bt = 5 + np.where(_h2(np.floor(Z / 6.0), 3, 5) < 0.3, -1, 0)
        idx = np.where(np.mod(Z, 6.0) < 2.0, bt - 2, bt)
        idx = np.where(np.mod(Z, 6.0) >= 4.0, bt + 1, idx)
        put(m, idx, 'ash')
        names[m & (under < 2.2)] = 'ash3'
        names[m & (under < 1.0)] = 'char0'
        names[m & (Y < base + 1.6)] = 'char1'
        names[m & (Y >= base + 1.6) & (Y < base + 3.2)] = 'char2'
        names[m & (Y >= base + 3.2) & (Y < base + 4.0)] = 'ash2'
        # the spirit eye: an almond with a violet iris, rays carved round it
        ez, ey = RIDGE_Z, base + 9.0
        du, dv = (Z - ez) / 2.0, (Y - ey)
        rr = np.hypot(du / 4.2, dv / 2.6)
        names[m & (rr < 1.0)] = 'ash6'
        names[m & (rr >= 1.0) & (rr < 1.35)] = 'char1'
        iris = m & (np.hypot(du, dv) < 1.6)
        names[iris] = 'spirit3'
        names[iris & (du > 0.3) & (dv > 0.0)] = 'spirit2'
        names[m & (np.hypot(du + 0.6, dv + 0.6) < 0.7)] = 'spirit5'
        for ang in (-0.5, 0.0, 0.5, math.pi - 0.5, math.pi, math.pi + 0.5):
            ca, sa = math.cos(ang), math.sin(ang)
            along_ = du * ca + dv * sa
            across = np.abs(-du * sa + dv * ca)
            ray = m & (across < 0.5) & (along_ > 5.2) & (along_ < 7.0) & (rr > 1.35)
            names[ray] = 'spirit2'
    # the ridge: a split log of peeled ash lashed down with rope, moss on its back
    m = (f == F_RIDGE) | (f == F_RIDGE_END)
    if m.any():
        rtop = EAVE + prof(RIDGE_Z - EZ0) + RIDGE_R * 0.35
        ny = (Y - rtop) / RIDGE_R
        nz = (Z - RIDGE_Z) / RIDGE_R
        lam = np.clip(ny * 0.75 - nz * 0.55 + 0.25, -1, 1)
        idx = np.where(lam > 0.75, 7, np.where(lam > 0.35, 6, np.where(lam > -0.05, 5, np.where(lam > -0.45, 4, 3))))
        put(m, idx, 'ash')
        crack = m & (np.abs(nz + 0.1) < 0.15) & (np.mod(X, 23.0) < 9.0)
        names[crack] = 'ash3'
        bx = np.mod(X - 6.0, 22.0)
        band = m & (bx < 3.0)
        names[band] = np.where(lam[band] > 0.3, 'paper3', np.where(lam[band] > -0.2, 'paper2', 'paper1'))
        names[band & (bx >= 2.0)] = 'paper1'
        names[m & (bx >= 3.0) & (bx < 4.0) & (lam < 0.5)] = 'ash3'
        end = f == F_RIDGE_END                                  # the log's cut end: rings
        rrr = np.hypot(ny, nz)
        names[end] = 'ash5'
        names[end & (np.mod(rrr * 3.2, 1.0) < 0.35)] = 'ash4'
        names[end & (rrr > 0.85)] = 'ash2'
        names[end & (rrr < 0.25)] = 'ash3'
    m = f == F_HIPR
    if m.any():
        dF, dB, dL, dR = Z - EZ0, EZ1 - Z, X - EX0, EX1 - X
        g = np.minimum(dF, dB) - np.minimum(dL, dR)
        names[m] = 'ash4'
        names[m & (g > 0.4)] = 'ash5'
        names[m & (np.abs(g) <= 0.4)] = 'ash6'
        names[m & (g < -0.9)] = 'ash3'
        band = m & (np.mod(Z + X, 20.0) < 2.0)
        names[band] = 'paper2'
    # the clay chimney: stacked fired-clay rings, sooty at the top, a lip
    m = f == F_CHIM
    if m.any():
        cx, cz, cr, ctop = CHIM
        nx = (X - cx) / cr
        nzz = (Z - cz) / cr
        lam = -nx * 0.8 - nzz * 0.35
        idx = np.where(lam > 0.55, 4, np.where(lam > 0.15, 3, np.where(lam > -0.35, 2, 1)))
        ring = np.mod(ctop - Y, 5.0)
        idx = np.where(ring < 1.0, idx - 1, idx)
        idx = np.where((ring >= 1.0) & (ring < 2.0) & (lam > 0.0), idx + 1, idx)
        put(m, np.clip(idx, 0, 4), 'copper')
        soot = m & (ctop - Y < 5.0)
        names[soot & (lam < 0.4)] = 'char2'
        names[soot & (lam >= 0.4)] = 'ashsoil2'
        names[m & (ctop - Y < 1.2)] = 'copper2'
        names[m & (ctop - Y < 1.2) & (lam > 0.3)] = 'copper3'
    m = f == F_CHIM_TOP
    if m.any():
        cx, cz, cr, ctop = CHIM
        rr = np.hypot(X - cx, (Z - cz))
        names[m] = 'copper2'
        names[m & (rr < cr - 0.8)] = 'char0'
        names[m & (rr < cr - 0.8) & (Z > cz + 1.0)] = 'char1'
    return names


# ---------------------------------------------------------------- the trunk's bark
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


def bark_net(u, v, seed=0.0, lam=6.5, slope=0.23, w=0.27):
    """Ash bark: two families of steep ridges crossing into a net of long diamonds. Returns
    (fissure mask, how close to a ridge crest 0..1). u across (px of arc), v along (px)."""
    wu = u + 2.4 * (WG.noise2(v / 17.0, u / 9.0, seed) - 0.5) + 1.2 * (WG.noise2(v / 6.0, u / 4.0, seed + 3) - 0.5)
    a1 = (wu + slope * v) / lam
    a2 = (wu - slope * v) / lam + 0.5
    d1 = np.abs(a1 - np.round(a1))
    d2 = np.abs(a2 - np.round(a2))
    dmin = np.minimum(d1, d2)
    jit = (WG.noise2(u / 3.0, v / 7.0, seed + 7) - 0.5) * 0.12
    fis = dmin > w + jit
    crest = np.clip(1 - dmin / 0.18, 0, 1)
    return fis, crest


FORM_LIGHT = np.array([-0.95, 0.32, -0.12])
FORM_LIGHT = FORM_LIGHT / np.linalg.norm(FORM_LIGHT)      # the light that models round forms: more from the left


def bark_tones(val, fis, crest):
    """Ash ramp names for bark: four or five clear bands of value, the fibre crests a step up in the
    light, the fissures charcoal (a dark ash in full light)."""
    idx = np.clip(np.floor(1.6 + val * 5.6), 1, 7).astype(int)
    idx = idx + np.where((crest > 0.6) & (val > 0.55), 1, 0)
    out = np.array([f'ash{i}' for i in idx.ravel()], object).reshape(idx.shape)
    fz = np.where(val > 0.7, 'ash2', np.where(val > 0.4, 'char2', np.where(val > 0.2, 'char1', 'char0')))
    return np.where(fis, fz, out)


def flank(names, solid, F):
    """Relief round dark grooves F: the pixel left of a groove a step darker, the one right of it lit."""
    left_of = solid & np.roll(F, -1, 1) & ~F
    right_of = solid & np.roll(F, 1, 1) & ~F & ~left_of
    for y_, x_ in zip(*np.nonzero(left_of)):
        names[y_, x_] = AP_name_step(names[y_, x_], -1)
    for y_, x_ in zip(*np.nonzero(right_of)):
        if names[y_, x_].startswith('ash') and names[y_, x_][3:].isdigit() and int(names[y_, x_][3:]) >= 4:
            names[y_, x_] = AP_name_step(names[y_, x_], 1)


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
    fis, crest = bark_net(u, v, 2.0, lam=5.2, slope=0.075, w=0.34)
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


def AP_name_step(name, n):
    if not name:
        return name
    rgb = PAL[name]
    hit = LOOKUP.get(rgb)
    if not hit:
        return name
    r, i = hit
    return tone(r, i + n)


# ---------------------------------------------------------------- the deck, the stilts, the stair
def deck_top(rng):
    """The veranda boards, along x; texels are 4 units deep (one screen row)."""
    w = VX1 - VX0
    nr = (VZ1R - VZ0) // 4
    cv = Canvas(w, nr)
    for row in range(nr):
        b = row // 2
        t = 5 if row % 2 == 0 else 4
        cv.hline(0, w - 1, row, tone('ash', t))
    for row in range(0, nr, 2):                     # board ends, staggered
        x = rng.randint(6, 30)
        while x < w - 3:
            cv.vline(x, row, row + 1, 'ash2')
            cv.px(x + 1, row, 'ash6')
            x += rng.randint(30, 52)
    WG.grain_pass(cv, 0, 0, w, nr, 'h', seed=4.0, board=2, contrast=0.6, ramps=('ash',))
    for row in range(1, nr, 2):                     # the gap between boards: a thin dark line on the near board
        for x in range(w):
            if hsh(x // 3, row) < 0.55:
                cv.shift(x, row, -1)
    # worn pale where feet go: in front of the door and the counter, at the stair head
    for (a, b) in ((DOOR[0] - VX0 - 2, DOOR[1] - VX0 + 3), (SHOP[0] - VX0 + 4, SHOP[1] - VX0 - 4), (0, 12)):
        for xx in range(a, b):
            for row in range(nr - 7, nr - 3):
                if (xx * 7 + row * 3) % 5 and cv.get(xx, row)[:3] in (PAL['ash4'], PAL['ash5']):
                    cv.shift(xx, row, 1)
    # the drip line under the eave edge: darker, damp boards along the front
    for xx in range(w):
        cv.shift(xx, nr - 1, -1)
        if hsh(xx // 2, 7) < 0.5:
            cv.shift(xx, nr - 2, -1)
    return cv


def deck_front(rng):
    """The veranda's front edge: the board ends, then the charred rim beam."""
    w = VX1 - VX0
    hgt = DECK_T + BEAM_H
    cv = Canvas(w, hgt)
    cv.hline(0, w - 1, 0, 'ash6')
    for row in range(1, DECK_T):
        cv.hline(0, w - 1, row, 'ash4' if row == 1 else 'ash3')
    for x in range(w):                              # end grain of the boards
        if hsh(x // 4, 1) < 0.3:
            cv.px(x, 1, 'ash5')
    char_timber(cv, 0, w, DECK_T, hgt, 'h', seed=21.0)
    cv.hline(0, w - 1, DECK_T, 'char0')
    return cv


STILTS = [(-3.0, -25.0), (54.0, -25.0), (126.0, -25.0), (186.0, -25.0), (186.0, 10.0),
          (-3.0, 44.0), (54.0, 44.0), (112.0, 44.0)]
STILT_R = 3.4
STAIR_Z = (-26.0, -12.0)                 # the stair's width (z)
STAIR_N = 10                             # treads
STAIR_RISE = PLAT / (STAIR_N + 1)
STAIR_RUN = 6.4
STAIR_X0 = VX0                           # where the stair meets the veranda


def stair_tread(k):
    """Tread k (1 = just below the veranda): (x0, x1, top y)."""
    y = PLAT - k * STAIR_RISE
    x1 = STAIR_X0 - (k - 1) * STAIR_RUN
    return x1 - STAIR_RUN, x1, y


STAIR_FOOT = STAIR_X0 - STAIR_N * STAIR_RUN - 4.0


def tube(scene, A, B, ra, rb, part, shade, tex_seed=0.0, cap=True, u0=0.0):
    """A round log or pole from world point A to B, radius ra -> rb, drawn with depth. shade(lam, s, u, r)
    -> ramp names per pixel (lam: light on the surface, s: -1..1 across, u: along, px)."""
    a = np.array(P(*A))
    b = np.array(P(*B))
    za, zb = A[2], B[2]
    rmax = max(ra, rb)
    x0 = max(0, int(math.floor(min(a[0], b[0]) - rmax)) - 1)
    x1 = min(scene.w, int(math.ceil(max(a[0], b[0]) + rmax)) + 2)
    y0 = max(0, int(math.floor(min(a[1], b[1]) - rmax)) - 1)
    y1 = min(scene.h, int(math.ceil(max(a[1], b[1]) + rmax)) + 2)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    X, Yp = xx + 0.5, yy + 0.5
    d = b - a
    L2 = float(d @ d) + 1e-9
    t = np.clip(((X - a[0]) * d[0] + (Yp - a[1]) * d[1]) / L2, 0, 1)
    cx, cy = a[0] + t * d[0], a[1] + t * d[1]
    r = ra + (rb - ra) * t
    L = math.sqrt(L2)
    nx, ny = -d[1] / L, d[0] / L
    if nx + ny > 0:                       # keep the across axis pointing to the upper left
        nx, ny = -nx, -ny
    sd = (X - cx) * nx + (Yp - cy) * ny
    inside = (np.abs(sd) <= np.maximum(r, 0.5)) & (np.hypot(X - cx, Yp - cy) <= np.maximum(r, 0.5) + 0.01)
    if not cap:
        inside &= (t > 0) & (t < 1)
    if not inside.any():
        return
    s = np.clip(sd / np.maximum(r, 0.5), -1, 1)
    nz = np.sqrt(np.clip(1 - s * s, 0, 1))
    # world normal: across the pole (screen up-left = world up-left) and toward the eye
    wn = np.stack([s * nx, -s * ny, np.zeros_like(s)], -1)
    eye = np.array([-0.4, 0.2, -0.9])
    eye = eye / np.linalg.norm(eye)
    n3 = wn + nz[..., None] * eye
    n3 /= np.maximum(np.linalg.norm(n3, axis=-1, keepdims=True), 1e-6)
    lam = n3 @ FORM_LIGHT
    u = u0 + t * L
    names = shade(lam, s, u, r)
    z = za + (zb - za) * t - nz * r * 0.8
    ys, xs = np.nonzero(inside)
    rgb = np.array([PAL[nm] for nm in names[inside]], np.uint8)
    scene.put(ys + y0, xs + x0, rgb, z[inside], part)


def bark_log(seed=0.0, lift=0):
    """Shading for a barked ash log: the ash ramp lit across, a net of fissures along it."""
    def f(lam, s, u, r):
        val = np.clip(0.2 + 0.85 * (lam * 1.1 + 0.15), 0, 1)
        idx = np.clip(np.round(1.5 + val * 5.2), 1, 7).astype(int) + lift
        fis, crest = bark_net(np.arcsin(np.clip(s, -1, 1)) * r * 1.3, u, seed, lam=4.6, slope=0.2, w=0.28)
        fis &= r > 1.8
        names = np.array([f'ash{i}' for i in np.clip(idx, 0, 8).ravel()], object).reshape(idx.shape)
        fz = np.where(val > 0.55, 'char2', 'char1')
        names = np.where(fis, fz, names)
        names = np.where((s < -0.75) & ~fis, np.where(val > 0.3, 'ash2', 'char2'), names)
        return names
    return f


def peeled_pole(lift=0, ramp='ash'):
    """Shading for a peeled, smooth ash pole (braces, rails): three or four bands across it."""
    def f(lam, s, u, r):
        val = np.clip(0.25 + 0.85 * (lam * 1.1 + 0.1), 0, 1)
        idx = np.where(val > 0.78, 7, np.where(val > 0.52, 6, np.where(val > 0.3, 5, 3))) + lift
        idx = np.where(s < -0.6, idx - 1, idx)
        knot = (np.mod(u + 3.0 * s, 17.0) < 1.0) & (np.abs(s) < 0.5)
        idx = np.where(knot, idx - 2, idx)
        n = len(RAMPS[ramp])
        return np.array([f'{ramp}{i}' for i in np.clip(idx, 0, n - 1).ravel()], object).reshape(idx.shape)
    return f


def rope_shade(lam, s, u, r):
    q = np.mod(np.floor(u * 1.0 + s * 1.5), 3)
    idx = np.where(q == 0, 3, np.where(q == 1, 2, 1))
    idx = np.where(lam < 0.1, idx - 1, idx)
    idx = np.where(s < -0.5, np.minimum(idx, 1), idx)
    return np.array([f'paper{i}' for i in np.clip(idx, 0, 4).ravel()], object).reshape(idx.shape)


def fibre_bark(seed=0.0, lift=0, twist=0.0, lam=4.2):
    """Shading for a barked ash log or limb: the form light across it, long fibres along it (slanted by
    `twist` for the wrung limbs), each fissure with a dark and a lit flank."""
    def f(lam3, s, u, r):
        lamf = lam3
        val = np.clip(0.47 + 0.62 * lamf, 0, 1) + 0.08 * lift
        across = np.arcsin(np.clip(s, -1, 1)) * np.maximum(r, 1.0) * 1.2 + twist * u
        fis, crest = bark_net(across, u, seed, lam=lam, slope=0.08, w=0.33)
        fis &= r > 2.2
        names = bark_tones(val, fis, crest)
        solid = np.ones(names.shape, bool)
        flank(names, solid & ~fis, fis)
        return names
    return f


def peeled_pole(lift=0, ramp='ash'):
    """Shading for a peeled, smooth ash pole (braces, rails): three or four bands across it."""
    def f(lam, s, u, r):
        val = np.clip(0.47 + 0.62 * lam, 0, 1) + 0.08 * lift
        idx = np.where(val > 0.8, 7, np.where(val > 0.55, 6, np.where(val > 0.32, 5, 3)))
        knot = (np.mod(u + 3.0 * s, 17.0) < 1.0) & (np.abs(s) < 0.5)
        idx = np.where(knot, idx - 2, idx)
        n = len(RAMPS[ramp])
        return np.array([f'{ramp}{i}' for i in np.clip(idx, 0, n - 1).ravel()], object).reshape(idx.shape)
    return f


def spline(pts, n=24):
    """Catmull-Rom through world points -> a list of n+1 points."""
    P_ = [np.array(p, float) for p in pts]
    P_ = [P_[0] * 2 - P_[1]] + P_ + [P_[-1] * 2 - P_[-2]]
    out = []
    segs = len(P_) - 3
    for i in range(n + 1):
        t = i / n * segs
        k = min(int(t), segs - 1)
        u = t - k
        p0, p1, p2, p3 = P_[k], P_[k + 1], P_[k + 2], P_[k + 3]
        q = 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
        out.append(q)
    return out


def limb(scene, pts, r0, r1, part, seed, n=None, twist=0.25, rpow=1.0):
    """A limb along a spline through world points, tapering r0 -> r1."""
    n = n or max(6, int(sum(np.linalg.norm(np.subtract(pts[i + 1], pts[i])) for i in range(len(pts) - 1)) / 3))
    sp = spline(pts, n)
    shade = fibre_bark(seed, twist=twist)
    u0 = 0.0
    for i in range(n):
        ta, tb = i / n, (i + 1) / n
        ra = r1 + (r0 - r1) * (1 - ta) ** rpow
        rb = r1 + (r0 - r1) * (1 - tb) ** rpow
        tube(scene, tuple(sp[i]), tuple(sp[i + 1]), ra, rb, part, shade, cap=True, u0=u0)
        a, b = np.array(P(*sp[i])), np.array(P(*sp[i + 1]))
        u0 += float(np.hypot(*(b - a)))
    return sp


# ---------------------------------------------------------------- sunlight: shade traced toward the sun
@njit(cache=True)
def _solid_all(x, y, z):
    if _inside(x, y, z) != 0:
        return True
    if BX0 <= x <= BX1 and BZ0 <= z <= BZ1 and PLAT <= y <= WALL_TOP + 10.0:
        return True
    if VX0 <= x <= VX1 and VZ0 <= z <= 0.0 and PLAT - DECK_T - BEAM_H <= y <= PLAT:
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


def shade_plane_pixels(scene, part, plane_pt_fn):
    """Step every pixel of `part` that the sun can't reach one tone down."""
    ys, xs = np.nonzero(scene.part == part)
    if not len(ys):
        return
    pts = plane_pt_fn(xs + 0.5, ys + 0.5, scene.z[ys, xs])
    sh = shadowed(pts)
    for y, x in zip(ys[sh], xs[sh]):
        c = tuple(int(v) for v in scene.rgb[y, x])
        scene.rgb[y, x] = step(c, -1)


def world_from_screen(sx, sy, z):
    """The world point at screen (sx, sy) and depth z."""
    x = sx - SX0 + A_ * z
    y = SY0 - sy - B_ * z
    return np.stack([x, y, z], -1)


# ---------------------------------------------------------------- parts (for depth outlines and passes)
PT_ROOF, PT_TRUNK, PT_FWALL, PT_SWALL, PT_DECK, PT_STILT, PT_STAIR, PT_RAIL, PT_COUNTER, PT_LIMB = range(1, 11)
PT_GOODS, PT_GROUND, PT_LEAF, PT_ANIM, PT_ROOT = range(11, 16)


def deck_side(rng):
    """The veranda's left end (faces the stair): board ends over the rim beam, 2 z per column."""
    w = -VZ0 // 2
    hgt = DECK_T + BEAM_H
    cv = Canvas(w, hgt)
    for x in range(w):
        cv.px(x, 0, 'ash7')
        cv.px(x, 1, 'ash5' if x % 2 else 'ash6')
        cv.px(x, 2, 'ash4')
    char_timber(cv, 0, w, DECK_T, hgt, 'h', seed=31.0, lift=1)
    return cv


def tread_tex(k, w):
    """One stair tread's top: two worn boards, lit, the front edge pale with wear."""
    rows = int(round((STAIR_Z[1] - STAIR_Z[0]) / 4))
    cv = Canvas(w, rows)
    for row in range(rows):
        t = 6 if row == rows - 1 else (5 if row % 2 else 4)
        cv.hline(0, w - 1, row, tone('ash', t))
    cv.px(0, rows - 1, 'ash7')
    if k % 3 == 1:
        cv.px(w // 2, 1, 'ash3')
    return cv


def build_frame(sc, rng):
    """Stilts, braces, the stair, the railing: the wooden bones of the house, as tubes and slabs."""
    stilt_top = PLAT - DECK_T - BEAM_H + 1
    for i, (x, z) in enumerate(STILTS):
        tube(sc, (x, -1.5, z), (x, stilt_top, z), STILT_R + 0.4, STILT_R, PT_STILT, fibre_bark(7.0 + i, lam=3.6))
    # cross braces between the front stilts, lashed where they cross
    fz = STILTS[0][1] + 0.5
    xa, xb = STILTS[0][0], STILTS[1][0]
    ya, yb = 8.0, stilt_top - 3.0
    tube(sc, (xa + 2, ya, fz - 1.5), (xb - 2, yb, fz - 1.5), 1.5, 1.3, PT_STILT, peeled_pole(-1))
    tube(sc, (xa + 2, yb, fz - 2.5), (xb - 2, ya, fz - 2.5), 1.5, 1.3, PT_STILT, peeled_pole(-2))
    mx, my = (xa + xb) / 2, (ya + yb) / 2
    tube(sc, (mx - 1.5, my + 1.2, fz - 4.5), (mx + 1.5, my - 1.2, fz - 4.5), 1.3, 1.3, PT_STILT, rope_shade)
    tube(sc, (mx - 1.5, my - 1.2, fz - 4.6), (mx + 1.5, my + 1.2, fz - 4.6), 1.3, 1.3, PT_STILT, rope_shade)
    xa, xb = STILTS[1][0], STILTS[2][0]
    tube(sc, (xa + 2, 10.0, fz - 1.5), (xb - 2, stilt_top - 3.0, fz - 1.5), 1.5, 1.3, PT_STILT, peeled_pole(-1))
    # knee braces under the rim beam, and lashings at the stilt heads
    for i, (x, z) in enumerate(STILTS[:4]):
        for sgn in (-1, 1):
            if (i == 0 and sgn < 0) or (i == 3 and sgn > 0):
                continue
            tube(sc, (x + sgn * 2.0, stilt_top - 12.0, fz - 1.0), (x + sgn * 10.0, stilt_top - 1.0, fz - 1.0), 1.2, 1.1,
                 PT_STILT, peeled_pole(-1))
        tube(sc, (x - 2.6, stilt_top - 2.0, fz - 4.0), (x + 2.6, stilt_top - 2.0, fz - 4.0), 1.3, 1.3, PT_STILT, rope_shade)
    # the stair: two barked stringers, open treads between them
    zf, zb = STAIR_Z
    top = (STAIR_X0 + 1.0, PLAT - DECK_T - 1.0)
    foot = (STAIR_FOOT, -0.5)
    tube(sc, (top[0], top[1], zb + 1.5), (foot[0] + 1.0, foot[1], zb + 1.5), 2.0, 2.3, PT_STAIR, fibre_bark(3.0))
    for k in range(1, STAIR_N + 1):
        x0, x1, y = stair_tread(k)
        w = int(round(x1 - x0)) + 1
        plane(sc, tread_tex(k, w), (x0, y, zb), (1, 0, 0), (0, 0, -4), PT_STAIR)
        fr = Canvas(w, 2)
        fr.hline(0, w - 1, 0, 'ash5')
        fr.hline(0, w - 1, 1, 'ash3')
        fr.px(0, 0, 'ash6')
        plane(sc, fr, (x0, y, zf), (1, 0, 0), (0, -1, 0), PT_STAIR)
        sd = Canvas(int((zb - zf) / 2), 2)
        sd.hline(0, sd.w - 1, 0, 'ash6')
        sd.hline(0, sd.w - 1, 1, 'ash4')
        plane(sc, sd, (x0, y, zb), (0, 0, -2), (0, -1, 0), PT_STAIR)
    tube(sc, (top[0], top[1], zf - 1.0), (foot[0] + 1.0, foot[1], zf - 1.0), 2.2, 2.5, PT_STAIR, fibre_bark(4.0))
    # the handrail: a bent branch on posts, lashed with rope
    hp = [(STAIR_FOOT + 4.0, zf - 3.0), (STAIR_X0 - 30.0, zf - 3.0), (STAIR_X0 - 2.0, zf - 3.0)]
    tops = []
    for (x, z) in hp:
        k = (STAIR_X0 - x) / STAIR_RUN
        base_y = max(0.0, PLAT - (k + 1) * STAIR_RISE) if x < STAIR_X0 - 1 else PLAT - 2
        ht = base_y + 16.0
        tube(sc, (x, base_y - 3.0, z), (x, ht + 1.0, z), 1.7, 1.5, PT_STAIR, fibre_bark(9.0 + x, lam=3.0))
        tops.append((x, ht, z - 0.5))
    rail = [tops[0], ((tops[0][0] + tops[1][0]) / 2, (tops[0][1] + tops[1][1]) / 2 + 1.0, tops[0][2]), tops[1],
            ((tops[1][0] + tops[2][0]) / 2, (tops[1][1] + tops[2][1]) / 2 + 1.5, tops[0][2]), tops[2]]
    sp = spline(rail, 16)
    for i in range(16):
        tube(sc, tuple(sp[i]), tuple(sp[i + 1]), 1.3, 1.3, PT_STAIR, peeled_pole(0))
    for (x, y, z) in tops:
        tube(sc, (x - 1.5, y + 1.0, z - 1.5), (x + 1.5, y - 1.0, z - 1.5), 1.2, 1.2, PT_STAIR, rope_shade)
    # the veranda railing: posts and a rail of peeled poles, left of the shop and by the trunk
    ry = PLAT + 13.0
    for (xa, xb) in ((VX0 + 1.0, SHOP[0] - 6.0), (SHOP[1] + 8.0, VX1 - 1.0)):
        posts = [xa, xb] if xb - xa < 40 else [xa, (xa + xb) / 2, xb]
        for x in posts:
            tube(sc, (x, PLAT - 1.0, VZ0 + 1.5), (x, ry + 2.0, VZ0 + 1.5), 1.6, 1.5, PT_RAIL, fibre_bark(11.0 + x, lam=3.0))
        tube(sc, (xa - 1.0, ry, VZ0 + 1.0), (xb + 1.0, ry + 0.5, VZ0 + 1.0), 1.3, 1.3, PT_RAIL, peeled_pole(0))
        tube(sc, (xa, PLAT + 6.0, VZ0 + 1.0), (xb, PLAT + 6.0, VZ0 + 1.0), 1.0, 1.0, PT_RAIL, peeled_pole(-1))
        for x in posts:
            tube(sc, (x - 1.4, ry + 1.2, VZ0 - 0.5), (x + 1.4, ry - 1.2, VZ0 - 0.5), 1.1, 1.1, PT_RAIL, rope_shade)
    # the right-hand railing, receding along the side of the veranda
    xr = VX1 - 1.0
    for z in (VZ0 + 1.5, -6.0, VZ1R - 2.0):
        tube(sc, (xr, PLAT - 1.0, z), (xr, ry + 2.0, z), 1.6, 1.5, PT_RAIL, fibre_bark(13.0 + z, lam=3.0))
    tube(sc, (xr, ry, VZ0 + 1.0), (xr, ry, VZ1R - 1.0), 1.3, 1.3, PT_RAIL, peeled_pole(0))


def counter_textures(rng):
    """The shop counter: a thick ash slab on an open shelf box. Returns (top, front, left end)."""
    w = SHOP[1] - SHOP[0] + 4
    d = -COUNTER_Z + 2
    top = Canvas(w, int(math.ceil(d / 4)) + 1)
    for row in range(top.h):
        top.hline(0, w - 1, row, 'ash6' if row == top.h - 1 else ('ash5' if row % 2 else 'ash6'))
    WG.grain_pass(top, 0, 0, w, top.h, 'h', seed=41.0, board=2, contrast=0.5, ramps=('ash',))
    for (x0, x1) in ((8, 15), (34, 40), (52, 57)):              # tea rings and wear on the slab
        for x in range(x0, x1):
            if (x * 5) % 3:
                top.px(x, top.h - 2, 'ash4' if x % 4 else 'ashsoil4')
    hgt = COUNTER_Y - PLAT
    fr = Canvas(w, hgt)
    fr.hline(0, w - 1, 0, 'ash7')                                  # the slab's front edge
    fr.hline(0, w - 1, 1, 'ash5')
    fr.hline(0, w - 1, 2, 'ash3')
    WG.grain_pass(fr, 0, 1, w, 3, 'h', seed=42.0, board=2, contrast=0.6, ramps=('ash',))
    # the open shelf inside: dark, a shelf board across the middle
    fr.rect(2, 3, w - 4, hgt - 5, 'ashsoil1')
    for x in range(2, w - 2):
        fr.px(x, 3, 'char1')
        fr.px(x, 4, 'ashsoil0')
    sy = 3 + (hgt - 5) // 2
    fr.hline(2, w - 3, sy, 'ash5')
    fr.hline(2, w - 3, sy + 1, 'ash3')
    fr.hline(2, w - 3, sy + 2, 'char1')
    char_timber(fr, 0, 3, 3, hgt, 'v', seed=43.0)
    char_timber(fr, w // 2 - 1, w // 2 + 2, 3, hgt, 'v', seed=44.0)
    char_timber(fr, w - 3, w, 3, hgt, 'v', seed=45.0)
    char_timber(fr, 0, w, hgt - 2, hgt, 'h', seed=46.0)
    # carved spirit marks on the posts of the counter
    for x in (1, w // 2):
        fr.px(x, 6, 'spirit2')
        fr.px(x, 7, 'spirit3')
    end = Canvas(int(math.ceil(d / 2)), hgt)
    end.rect(0, 0, end.w, hgt, 'ash6')
    end.hline(0, end.w - 1, 0, 'ash7')
    end.hline(0, end.w - 1, 1, 'ash6')
    end.hline(0, end.w - 1, 2, 'ash5')
    WG.grain_pass(end, 0, 3, end.w, hgt, 'v', seed=47.0, board=2, contrast=0.6, ramps=('ash',))
    char_timber(end, 0, end.w, hgt - 2, hgt, 'h', seed=48.0, lift=1)
    return top, fr, end


# hand-placed limbs of the wrung ash: each strand of the trunk parts into one (world points)
def strand_top(k, y=TRUNK_TOP):
    cx, cz = trunk_axis(y)
    a = tw(y) + k * 2.0943951
    c = strand_c(y)
    return (cx + c * math.cos(a), y, cz + c * math.sin(a))


def limb_paths():
    s0, s1, s2 = strand_top(0, TRUNK_TOP - 8), strand_top(1, TRUNK_TOP - 8), strand_top(2, TRUNK_TOP - 8)
    L = [s2, (s2[0] - 5, 212, s2[2] - 1), (118, 226, 12), (88, 235, 10), (56, 233, 10), (28, 224, 12), (8, 210, 14)]
    R = [s0, (s0[0] + 4, 214, s0[2] - 2), (192, 230, 2), (212, 242, 0), (234, 248, -2)]
    U = [s1, (s1[0] + 1, 218, s1[2] + 3), (158, 240, 50), (151, 262, 56), (147, 280, 60)]
    return {'L': (L, 9.5, 2.2), 'R': (R, 9.5, 2.4), 'U': (U, 9.5, 3.0)}


# smaller branches and twigs, by hand: (points, r0, r1)
BRANCHES = [
    ([(88, 235, 10), (74, 248, 13), (60, 258, 16), (48, 264, 18)], 3.4, 1.0),
    ([(56, 233, 10), (50, 226, 9), (46, 217, 8)], 2.2, 0.8),
    ([(28, 224, 12), (20, 232, 13), (10, 238, 14)], 2.0, 0.8),
    ([(118, 226, 12), (112, 240, 10), (110, 252, 9)], 2.6, 0.9),
    ([(151, 262, 56), (138, 270, 60), (122, 276, 63)], 3.0, 1.0),
    ([(147, 280, 60), (141, 291, 62)], 2.0, 0.8),
    ([(147, 280, 60), (156, 290, 58)], 1.8, 0.8),
    ([(212, 242, 0), (216, 256, -1), (219, 266, -2)], 2.6, 0.9),
    ([(234, 248, -2), (242, 244, -3), (248, 236, -4)], 1.6, 0.7),
    ([(192, 230, 2), (198, 222, 0), (202, 214, -1)], 1.8, 0.8),
]


def build_tree_limbs(sc):
    paths = limb_paths()
    for i, (key, (pts, r0, r1)) in enumerate(paths.items()):
        limb(sc, pts, r0, r1, PT_LIMB, seed=50.0 + i * 7, twist=0.35, rpow=0.8)
    for i, (pts, r0, r1) in enumerate(BRANCHES):
        limb(sc, pts, r0, r1, PT_LIMB, seed=70.0 + i * 3, twist=0.2)


# ---------------------------------------------------------------- the march, cached
_MARCH = {}


def march_cached():
    if 'm' not in _MARCH:
        path = os.environ.get('ASH_HOUSE_MARCH')
        if path and os.path.exists(path):
            d = np.load(path)
            _MARCH['m'] = (d['s'], d['f'], d['p'])
        else:
            _MARCH['m'] = march()
            if path:
                np.savez_compressed(path, s=_MARCH['m'][0], f=_MARCH['m'][1], p=_MARCH['m'][2])
    return _MARCH['m']


def build_static(seed=11):
    rng = random.Random(seed)
    sc = Scene()
    s, f, p = march_cached()
    # what the roof keeps from the sun on the trunk
    tm = f == F_TRUNK
    ys, xs = np.nonzero(tm)
    tsh = np.zeros(f.shape, bool)
    tsh[ys, xs] = shadowed(p[ys, xs] + np.array([0.0, 0.0, 0.0]))
    rn = shade_roof(f, p)
    tn, core = shade_trunk(f, p, tsh)
    names = np.where(tn != '', tn, rn)
    for nm in set(names[names != ''].tolist()):
        mm = names == nm
        ys, xs = np.nonzero(mm)
        part = np.where(f[ys, xs] == F_TRUNK, PT_TRUNK, PT_ROOF)
        for pt in (PT_TRUNK, PT_ROOF):
            sel = part == pt
            sc.put(ys[sel], xs[sel], np.array(PAL[nm], np.uint8), p[ys[sel], xs[sel], 2], pt)
    # walls
    plane(sc, side_wall(rng), (BX0, WALL_TOP, BZ1), (0, 0, -2), (0, -1, 0), PT_SWALL)
    plane(sc, front_wall(rng), (BX0, WALL_TOP, 0), (1, 0, 0), (0, -1, 0), PT_FWALL)
    # the veranda
    dt = deck_top(rng)
    for row in range(dt.h):                       # behind the front only to the right of the house
        z = VZ1R - (row + 1) * 4
        if z >= 0:
            for x in range(dt.w):
                if VX0 + x < BX1 - 2:
                    dt.px(x, row, None)
    plane(sc, dt, (VX0, PLAT, VZ1R), (1, 0, 0), (0, 0, -4), PT_DECK)
    plane(sc, deck_front(rng), (VX0, PLAT, VZ0), (1, 0, 0), (0, -1, 0), PT_DECK)
    plane(sc, deck_side(rng), (VX0, PLAT, 0), (0, 0, -2), (0, -1, 0), PT_DECK)
    # the counter
    ctop, cfr, cend = counter_textures(rng)
    plane(sc, ctop, (SHOP[0] - 2, COUNTER_Y, 0.0), (1, 0, 0), (0, 0, -4), PT_COUNTER)
    plane(sc, cfr, (SHOP[0] - 2, COUNTER_Y, COUNTER_Z - 1), (1, 0, 0), (0, -1, 0), PT_COUNTER)
    plane(sc, cend, (SHOP[0] - 2, COUNTER_Y, 0.0), (0, 0, -2), (0, -1, 0), PT_COUNTER)
    build_frame(sc, rng)
    build_tree_limbs(sc)
    # shade: the eaves on the walls, the roof on the deck
    for pt in (PT_FWALL, PT_SWALL, PT_DECK, PT_COUNTER, PT_STILT, PT_STAIR, PT_RAIL, PT_LIMB):
        shade_plane_pixels(sc, pt, lambda X, Y, Z: world_from_screen(X, Y, Z))
    under_house(sc)
    return sc, core


def under_house(sc):
    """The dark under the floor: whatever stands below the veranda and behind its front edge sinks a
    step further (two deep under the house), the way light dies under a raised floor."""
    ys, xs = np.nonzero(sc.al > 0)
    w = world_from_screen(xs + 0.5, ys + 0.5, sc.z[ys, xs])
    pt = sc.part[ys, xs]
    sel = (w[:, 1] < PLAT - DECK_T - BEAM_H - 0.5) & (w[:, 2] > VZ0 + 3.0) & (w[:, 0] > VX0 - 2) & (w[:, 0] < VX1 + 2)
    sel &= np.isin(pt, (PT_STILT, PT_TRUNK, PT_ROOT, PT_GROUND))
    deep = sel & (w[:, 2] > 4.0) & (w[:, 0] < BX1 + 4)
    for (y, x, d) in zip(ys[sel], xs[sel], deep[sel]):
        c = tuple(int(v) for v in sc.rgb[y, x])
        sc.rgb[y, x] = step(c, -2 if d else -1)
