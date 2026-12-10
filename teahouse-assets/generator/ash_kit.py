"""The Ashwood kit: what every Ashwood picture is painted with.

The oblique 3/4 projection of the teahouse (menu_teahouse.py: one unit of depth = half a pixel left
and a quarter up), a depth-buffered scene that planes (textures laid on with an exact affine map),
tubes (logs, poles, limbs, lit across their round) and painted sprites go into; the ash recipes
(weathered silver planks, charred timber, rope, wrung-ash bark with its long fibres); the forest's
wind; and the hand-authored stamps (leaves, moss, ferns, grass, mushrooms, fallen leaves), each one
drawn out pixel by pixel below and placed by hand in the scenes.

Only ash_palette's ramps (and the pack's) are used. Light comes from the upper left."""
import math
import random

import numpy as np

import pixel
import ash_palette as AP
from pixel import Canvas, PAL, RAMPS, LOOKUP, step
import woodgrain as WG

N = 96               # frames per loop
FPS = 12
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
A_, B_ = 0.5, 0.25   # one unit of depth (z, away from you) = half a pixel left, a quarter up
ORIGIN = [0.0, 0.0]  # screen position of the world origin (set_origin)
W, H = 640, 360
ASH2SOIL = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 6, 8: 6}

SUN = np.array([-0.75, 0.85, -1.0])
SUN = SUN / np.linalg.norm(SUN)          # toward the sun: from the upper left, in front
FORM_LIGHT = np.array([-0.95, 0.32, -0.12])
FORM_LIGHT = FORM_LIGHT / np.linalg.norm(FORM_LIGHT)      # the light that models round forms


def set_origin(sx0, sy0):
    ORIGIN[0], ORIGIN[1] = float(sx0), float(sy0)


def P(x, y, z):
    """World (x right along the front, y up, z back) -> screen (float)."""
    return ORIGIN[0] + x - A_ * z, ORIGIN[1] - y - B_ * z


def Pi(x, y, z):
    sx, sy = P(x, y, z)
    return int(math.floor(sx)), int(math.floor(sy))


def world_from_screen(sx, sy, z):
    x = sx - ORIGIN[0] + A_ * z
    y = ORIGIN[1] - sy - B_ * z
    return np.stack([x, y, z], -1)


def C(name):
    return PAL[name]


def RA(name):
    return np.array(RAMPS[name], np.uint8)


# ---------------------------------------------------------------- projection (as menu_teahouse)


def wind(x, f):
    t = (f % N) / N
    Lp = W + 420.0
    front = t * Lp - 210.0
    d = ((x - front + Lp / 2) % Lp - Lp / 2) / 110.0
    gust = math.exp(-d * d)
    breeze = 0.2 + 0.08 * math.sin(2 * math.pi * 2 * t + x * 0.012)
    return min(1.0, breeze + 0.8 * gust)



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


def sway(x, f, amp=1.0, lag=0.0):
    w0 = wind(x, f - lag)
    w1 = wind(x, f - lag - 3)
    return amp * (w0 * 1.6 + (w0 - w1) * 2.2 - 0.35)


# ---------------------------------------------------------------- palette helpers


def tone(ramp, i):
    n = len(RAMPS[ramp])
    return f'{ramp}{max(0, min(n - 1, int(i)))}'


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


def _h2(a, b, salt=0):
    a = np.asarray(a, np.int64)
    b = np.asarray(b, np.int64)
    h = (a * 73856093) ^ (b * 19349663) ^ (salt * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0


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


def bark_tones(val, fis, crest):
    """Ash ramp names for bark: four or five clear bands of value, the fibre crests a step up in the
    light, the fissures charcoal (a dark ash in full light)."""
    idx = np.clip(np.floor(1.4 + val * 5.3), 1, 6).astype(int)
    idx = idx + np.where((crest > 0.6) & (val > 0.6), 1, 0)
    out = np.array([f'ash{i}' for i in idx.ravel()], object).reshape(idx.shape)
    fz = np.where(val > 0.7, 'ash2', np.where(val > 0.4, 'char2', np.where(val > 0.2, 'char1', 'char0')))
    return np.where(fis, fz, out)


def flank(names, solid, F):
    """Relief round dark grooves F: the pixel left of a groove a step darker, the one right of it lit."""
    left_of = solid & np.roll(F, -1, 1) & ~F
    right_of = solid & np.roll(F, 1, 1) & ~F & ~left_of
    for y_, x_ in zip(*np.nonzero(left_of)):
        names[y_, x_] = name_step(names[y_, x_], -1)
    for y_, x_ in zip(*np.nonzero(right_of)):
        if names[y_, x_].startswith('ash') and names[y_, x_][3:].isdigit() and int(names[y_, x_][3:]) >= 4:
            names[y_, x_] = name_step(names[y_, x_], 1)


def name_step(name, n):
    if not name:
        return name
    rgb = PAL[name]
    hit = LOOKUP.get(rgb)
    if not hit:
        return name
    r, i = hit
    return tone(r, i + n)


# ---------------------------------------------------------------- the deck, the stilts, the stair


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


def fibre_bark(seed=0.0, lift=0, twist=0.0, lam=5.6):
    """Shading for a barked ash log or limb: the form light across it, long fibres along it (slanted by
    `twist` for the wrung limbs), each fissure with a dark and a lit flank."""
    def f(lam3, s, u, r):
        lamf = lam3
        val = np.clip(0.47 + 0.62 * lamf, 0, 1) + 0.08 * lift
        across = np.arcsin(np.clip(s, -1, 1)) * np.maximum(r, 1.0) * 1.2 + twist * u
        fis, crest = bark_net(across, u, seed, lam=lam, slope=0.08, w=0.36)
        fis &= r > 2.2
        names = bark_tones(val, fis, crest)
        solid = np.ones(names.shape, bool)
        flank(names, solid & ~fis, fis)
        return names
    return f


def rope_shade(lam, s, u, r):
    q = np.mod(np.floor(u * 1.0 + s * 1.5), 3)
    idx = np.where(q == 0, 3, np.where(q == 1, 2, 1))
    idx = np.where(lam < 0.1, idx - 1, idx)
    idx = np.where(s < -0.5, np.minimum(idx, 1), idx)
    return np.array([f'paper{i}' for i in np.clip(idx, 0, 4).ravel()], object).reshape(idx.shape)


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


# ---------------------------------------------------------------- hand-authored stamps
# Every leaf, moss cushion, fern, tuft and mushroom on the Ashwood pictures is one of these, drawn
# here pixel by pixel. Digits are steps of the stamp's ramp (1 dark .. 6 light), letters are named
# colours from the legend. Lit from the upper left; a stamp's lower right edge is its own shade.
STAMPS = {
    # ashen leaves: single lance-shaped leaflets (an ash leaf is a row of them); the clumps below are
    # built from these by hand, leaflet by leaflet
    'lf_dl': [                     # pointing down-left
        "..566",
        ".5654",
        "5543.",
        "43...",
    ],
    'lf_dr': [                     # pointing down-right
        "665..",
        "4565.",
        ".3454",
        "...34",
    ],
    'lf_down': [                   # hanging straight down
        ".6.",
        "565",
        "554",
        "453",
        ".4.",
        ".3.",
    ],
    'lf_ul': [                     # reaching up-left
        "6....",
        "565..",
        ".5543",
        "..43.",
    ],
    'lf_ur': [                     # reaching up-right
        "....6",
        "..565",
        "3455.",
        ".34..",
    ],
    'leaf_one': [
        ".56",
        "543",
        "32.",
    ],
    'litter_a': [
        ".45..",
        "4543.",
        ".3321",
    ],
    'litter_b': [
        "..5.",
        ".44w",
        "432.",
    ],
    # moss: cushions that sit on a ledge (the last row touches it)
    'moss_a': [
        "..45..5...",
        ".456544543",
        "4554443432",
        "2333332221",
    ],
    'moss_b': [
        ".454...",
        "4554431",
        "2333221",
    ],
    'moss_c': [
        ".......k.....",
        "....5..g..5..",
        "..45654.4554.",
        ".455544545443",
        "2333333322221",
    ],
    'moss_hang': [
        "3445444332",
        ".4543.332.",
        ".43.3..2..",
        "..3....2..",
        "..2.......",
    ],
    # a fern: three fronds arching out of the root, leaflets lit on top, open between the fronds
    'fern': [
        ".......5.........",
        "...5..545...5....",
        "..454.4.4..545...",
        ".4.4.4..4.4..44..",
        "4..3.4..4.4...3..",
        "..3..3..4.3....3.",
        ".3..3...3..3...3.",
        ".....3..3...3....",
        "......3.3........",
        ".......33........",
    ],
    'fern_small': [
        "....5.....",
        ".5..4..5..",
        "4.4.4.4.4.",
        "..3.4.3..3",
        ".3..3.3...",
        ".....3....",
    ],
    # grass: tufts of separate blades, each lit on its left edge, merging at the root
    'tuft_a': [
        "...5.....",
        "...5..5..",
        ".5.4..4..",
        ".4..4.4.5",
        "..4.4.44.",
        "..44343..",
        ".3343332.",
    ],
    'tuft_b': [
        ".....5......",
        "..5..5...5..",
        "..4..4..54..",
        "...4.44.4..5",
        ".5.4.4.44.4.",
        "..4.44434.4.",
        "...4343343..",
        "..33433433..",
    ],
    'tuft_c': [
        "..5...",
        "..4.5.",
        "5.4.4.",
        ".44.4.",
        ".4343.",
        "334332",
    ],
    # the sawn end of a log: end grain in rings, a rim of bark (front-facing, and seen from the side)
    'logend_f': [
        "..ccc..",
        ".c777c.",
        "c76667c",
        "c76567c",
        "c76665c",
        ".c555c.",
        "..ccc..",
    ],
    'logend_s': [
        ".c.",
        "c7c",
        "c76",
        "c65",
        "c65",
        "c5c",
        ".c.",
    ],
    # mushrooms
    'shroom_lantern': [            # lantern caps: amber caps that glow, pale stems
        "..LLm....",
        ".LllLm...",
        ".mLLmM.Lm",
        "..sSs.LlL",
        "..sS..mSm",
        "..ss...s.",
        ".sss..ss.",
    ],
    'shroom_ghost': [              # ghostgills: pale, bell-capped, see-through gills
        ".GGg.....",
        "GgGGg..Gg",
        "gGGgf.GGg",
        ".fhf.gfgf",
        "..h...hf.",
        "..h...h..",
        ".hh..hh..",
    ],
    'shroom_ear': [                # violet ears: shelf fungus on bark, the spirit's colour
        "..VVv.",
        ".VvvVv",
        "VvVvv.",
        ".vvVV.",
        "..VvvV",
        "...vv.",
    ],
    'shroom_puff': [               # ashpuffs: grey puffballs
        "..ppP...",
        ".pPPpq..",
        ".pPpqq.p",
        ".qpqqrpP",
        "..rrr.qq",
    ],
}

# leaf clumps, built leaflet by leaflet (leaflet, dx, dy, tone shift): the back ones first and a
# step darker, the front ones last and lit; each leaflet shades what it covers below and to its right
CLUMPS = {
    'clump_a': [('lf_dl', 0, 5, -1), ('lf_down', 6, 5, -2), ('lf_dr', 9, 4, -1), ('lf_ul', 2, 1, 0),
                ('lf_ur', 8, 0, 0), ('lf_down', 4, 4, 0), ('lf_dl', 1, 4, 0), ('lf_dr', 7, 3, 1), ('lf_ul', 4, 0, 1)],
    'clump_b': [('lf_down', 5, 3, -1), ('lf_dl', 0, 3, -1), ('lf_ur', 4, 0, 0), ('lf_dr', 4, 2, 0), ('lf_ul', 1, 0, 1)],
    'clump_c': [('lf_dl', 0, 2, -1), ('lf_dr', 6, 2, -1), ('lf_down', 4, 3, 0), ('lf_ur', 5, 0, 0), ('lf_ul', 1, 0, 1)],
    'spray_hang': [('lf_down', 2, 0, 0), ('lf_dl', 0, 3, -1), ('lf_dr', 3, 4, -1), ('lf_down', 2, 5, 0), ('lf_dl', 0, 8, -1),
                   ('lf_dr', 3, 8, -2), ('lf_down', 2, 10, -1)],
    'spray_right': [('lf_ur', 0, 1, 0), ('lf_dr', 2, 3, -1), ('lf_ur', 5, 0, 0), ('lf_dr', 7, 2, -1), ('lf_ur', 9, 1, -1),
                    ('lf_dr', 11, 3, -2)],
}


# groups composed by hand from the stamps: a moss bed, a drift of fallen leaves, a spray of leaves
GROUPS = {
    'moss_bed': [('moss_c', 0, 0, 'ashleaf', 0), ('moss_a', 9, 2, 'ashleaf', 0), ('moss_b', -3, 3, 'ashleaf', -1),
                 ('tuft_c', 4, -3, 'ashleaf', 1), ('moss_b', 16, 3, 'ashleaf', 0)],
    'moss_low': [('moss_a', 0, 0, 'ashleaf', 0), ('moss_b', 8, 1, 'ashleaf', -1), ('moss_b', -4, 1, 'ashleaf', 0)],
    'leaf_drift': [('litter_a', 0, 2, 'ashleaf', 1), ('litter_b', 4, 0, 'ashleaf', 2), ('leaf_one', 8, 3, 'ashleaf', 1),
                   ('litter_a', 10, 1, 'ashleaf', 0), ('litter_b', 2, 4, 'ashleaf', 0), ('leaf_one', 14, 4, 'spirit', 1),
                   ('litter_a', 16, 2, 'ashleaf', 2)],
    'leaf_drift_s': [('litter_a', 0, 1, 'ashleaf', 1), ('litter_b', 4, 0, 'ashleaf', 2), ('leaf_one', 7, 2, 'ashleaf', 0)],
}


def group_canvas(name):
    parts = GROUPS[name]
    xs = [dx for _, dx, _, _, _ in parts]
    ys = [dy for _, _, dy, _, _ in parts]
    minx, miny = min(xs), min(ys)
    w = max(dx - minx + len(STAMPS[nm][0]) for nm, dx, dy, _, _ in parts) + 2
    h = max(dy - miny + len(STAMPS[nm]) for nm, dx, dy, _, _ in parts) + 2
    cv = Canvas(w, h)
    for nm, dx, dy, ramp, sh in parts:
        cv.blit(stamp_canvas(nm, ramp, sh), dx - minx + 1, dy - miny + 1)
    return cv


# leaves at a twig's end: several clumps by hand, back ones darker
SPRAYS = {
    'spray_big': [('clump_b', -8, 4, -1), ('clump_c', 5, 3, -1), ('clump_a', -3, 0, 0), ('spray_hang', 4, 6, 0)],
    'spray_mid': [('clump_c', -6, 2, -1), ('clump_b', 0, 0, 0), ('spray_hang', -2, 5, 0)],
    'spray_hang2': [('spray_hang', -3, 0, 0), ('spray_hang', 3, 2, -1), ('clump_b', -1, -3, 0)],
}


def spray_canvas(name, ramp='ashleaf', shift=1):
    parts = SPRAYS[name]
    cs = [(clump_canvas(nm, ramp, shift + s), dx, dy) for nm, dx, dy, s in parts]
    minx = min(dx for _, dx, _ in cs)
    miny = min(dy for _, _, dy in cs)
    w = max(dx - minx + c.w for c, dx, _ in cs)
    h = max(dy - miny + c.h for c, _, dy in cs)
    cv = Canvas(w, h)
    for c, dx, dy in cs:
        cv.blit(c, dx - minx, dy - miny)
    return cv


def clump_canvas(name, ramp='ashleaf', shift=0):
    parts = CLUMPS[name]
    pad = 2
    w = max(dx + len(STAMPS[lf][0]) for lf, dx, dy, s in parts) + pad
    h = max(dy + len(STAMPS[lf]) for lf, dx, dy, s in parts) + pad
    cv = Canvas(w, h)
    for lf, dx, dy, s in parts:
        sc = stamp_canvas(lf, ramp, shift + s)
        m = sc.a[..., 3] > 0
        # the leaflet's shade on what it covers: the pixels just below / right of its edge
        sh = np.zeros_like(m)
        sh[1:, :] |= m[:-1, :]
        sh[:, 1:] |= m[:, :-1]
        sh &= ~m
        for yy, xx in zip(*np.nonzero(sh)):
            cv.shift(dx + xx, dy + yy, -1)
        cv.blit(sc, dx, dy)
    return cv


STAMP_LEGENDS = {
    'leaf': {'w': 'ash3', 'c': 'char1'},
    'moss': {'k': 'spirit3', 'g': 'ash4'},
    'shroom': {'L': 'lamp4', 'l': 'lamp5', 'm': 'lamp2', 'M': 'lamp3', 's': 'silroot3', 'S': 'silroot4',
               'G': 'silroot5', 'g': 'silroot4', 'f': 'silroot2', 'h': 'silroot3',
               'V': 'spirit3', 'v': 'spirit2',
               'p': 'ash5', 'P': 'ash6', 'q': 'ash4', 'r': 'ash3'},
}


def stamp_canvas(name, ramp='ashleaf', shift=0, legend=None, flip=False):
    """A stamp as a Canvas. ramp: what the digits paint with (digit d -> ramp step d - 1 + shift)."""
    rows = STAMPS[name]
    leg = dict(STAMP_LEGENDS['leaf'])
    leg.update(STAMP_LEGENDS['moss'])
    leg.update(STAMP_LEGENDS['shroom'])
    if legend:
        leg.update(legend)
    w = max(len(r) for r in rows)
    cv = Canvas(w, len(rows))
    n = len(RAMPS[ramp])
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == '.':
                continue
            if ch.isdigit():
                c = f'{ramp}{max(0, min(n - 1, int(ch) - 1 + shift))}'
            else:
                c = leg.get(ch)
                if c is None:
                    continue
            cv.px(w - 1 - x if flip else x, y, c)
    return cv


def stamp(cv, name, x, y, ramp='ashleaf', shift=0, legend=None, flip=False, anchor='bl'):
    """Put a stamp on a Canvas. anchor 'bl': (x, y) is its bottom-left pixel; 'tl': top-left;
    'bc': bottom-centre; 'tc': top-centre."""
    s = stamp_canvas(name, ramp, shift, legend, flip)
    if anchor == 'bl':
        cv.blit(s, x, y - s.h + 1)
    elif anchor == 'bc':
        cv.blit(s, x - s.w // 2, y - s.h + 1)
    elif anchor == 'tc':
        cv.blit(s, x - s.w // 2, y)
    else:
        cv.blit(s, x, y)
    return s


def outlined(cv, pad=1, **kw):
    """A sprite with a 1 px margin and the selective outline round it (ash_palette.selout)."""
    out = Canvas(cv.w + 2 * pad, cv.h + 2 * pad)
    out.blit(cv, pad, pad)
    out.a = AP.selout(out.a, **kw)
    return out


def depth_lines(sc, dz=3.0, n=-1, skip_parts=()):
    """Contact lines: where a surface passes behind something nearer, its pixels along the edge go a
    step darker, so every part reads cleanly against what is in front of it."""
    al = sc.al > 0
    z = np.where(al, sc.z, np.inf)
    out = np.zeros(al.shape, bool)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        zn = np.full(z.shape, np.inf)
        h, w = z.shape
        zn[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)] = z[max(0, dy):h - max(0, -dy) if dy < 0 else h,
                                                                       max(0, dx):w - max(0, -dx) if dx < 0 else w][:h - abs(dy), :w - abs(dx)]
        out |= al & (zn < z - dz)
    for p in skip_parts:
        out &= sc.part != p
    ys, xs = np.nonzero(out)
    for y, x in zip(ys, xs):
        sc.rgb[y, x] = step(tuple(int(v) for v in sc.rgb[y, x]), n)
    return out


def to_canvas(sc):
    cv = Canvas(sc.w, sc.h)
    cv.a[..., :3] = sc.rgb
    cv.a[..., 3] = sc.al
    return cv


# ---------------------------------------------------------------- exporting a layered scene
def _bbox(arrs):
    al = np.zeros(arrs[0].shape[:2], bool)
    for a in arrs:
        al |= a[..., 3] > 0
    ys, xs = np.nonzero(al)
    if not len(xs):
        return 0, 0, 1, 1
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def export_scene(out_dir, scene, layers, extra=None, gif_scale=1, preview_scale=3):
    """Write a layered scene. layers: list of dicts {name, frames: [RGBA arrays, full scene size] or
    one array, fps}. Static layers are cropped to what they cover; animated ones become a sheet of
    frames left to right, wrapping to rows no wider than 4096 px. Returns the scene's record."""
    import json, os
    from PIL import Image
    os.makedirs(out_dir, exist_ok=True)
    recs = []
    for L in layers:
        frames = L['frames'] if isinstance(L['frames'], list) else [L['frames']]
        x0, y0, x1, y1 = _bbox(frames)
        w, h = x1 - x0, y1 - y0
        name = L['name']
        rec = {'name': name, 'x': x0, 'y': y0, 'w': w, 'h': h, 'frames': len(frames)}
        if len(frames) == 1:
            Image.fromarray(frames[0][y0:y1, x0:x1], 'RGBA').save(os.path.join(out_dir, f'{name}.png'), optimize=True)
            rec['file'] = f'{name}.png'
        else:
            cols = max(1, min(len(frames), 4096 // max(1, w)))
            rows = (len(frames) + cols - 1) // cols
            sheet = np.zeros((rows * h, cols * w, 4), np.uint8)
            for i, a in enumerate(frames):
                r, c = divmod(i, cols)
                sheet[r * h:(r + 1) * h, c * w:(c + 1) * w] = a[y0:y1, x0:x1]
            Image.fromarray(sheet, 'RGBA').save(os.path.join(out_dir, f'{name}_sheet.png'), optimize=True)
            Image.fromarray(frames[0][y0:y1, x0:x1], 'RGBA').save(os.path.join(out_dir, f'{name}.png'), optimize=True)
            rec.update(file=f'{name}_sheet.png', frame0=f'{name}.png', fps=L.get('fps', FPS), sheet_cols=cols,
                       sheet_rows=rows, loops=True)
        for k in ('note', 'click'):
            if k in L:
                rec[k] = L[k]
        recs.append(rec)
    # the composite, frame by frame
    nfr = max(len(L['frames']) if isinstance(L['frames'], list) else 1 for L in layers)
    comps = []
    for f in range(nfr):
        cv = Canvas(W, H, fill='mist3')
        for L in layers:
            fr = L['frames'] if isinstance(L['frames'], list) else [L['frames']]
            tmp = Canvas(W, H)
            tmp.a = fr[f % len(fr)]
            cv.blit(tmp, 0, 0)
        comps.append(cv)
    comps[0].image(preview_scale).save(os.path.join(out_dir, f'{scene}_preview_{preview_scale}x.png'), optimize=True)
    comps[0].image(1).save(os.path.join(out_dir, f'{scene}_frame0.png'), optimize=True)
    ims = [c.image(gif_scale).convert('RGB') for c in comps]
    pal = ims[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in ims]
    q[0].save(os.path.join(out_dir, f'{scene}.gif'), save_all=True, append_images=q[1:], duration=int(round(1000 / FPS)),
              loop=0, disposal=1)
    rec = {'scene': scene, 'w': W, 'h': H, 'frames': nfr, 'fps': FPS, 'layers': recs,
           'draw_order': [r['name'] for r in recs], 'preview': f'{scene}_preview_{preview_scale}x.png',
           'gif': f'{scene}.gif'}
    if extra:
        rec.update(extra)
    with open(os.path.join(out_dir, f'{scene}.json'), 'w') as fh:
        json.dump(rec, fh, indent=1)
    return rec, comps
