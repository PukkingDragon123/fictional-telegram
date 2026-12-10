"""The teahouse seen from the meadow - the remake (bolder, clearer, more 3D, more detailed, run down).

The same old teahouse as menu_teahouse.py at the size of the wide menu's big redraw
(main_menu_wide/teahouse_big, 1.6x the menu's house at the pack's pixel density): faded vermilion
lacquered plank walls with the jade rail and the wooden wainscot, the big lattice window glowing with
the seating room's lanterns, room 4's moon window on the side, an indigo noren with a white mon over
the door, a gilt rune signboard, two red paper lanterns and a glass wind chime under the eaves, an
irimoya roof of weathered dark tiles with copper ridge caps, onigawara and upturned corners, a
plastered gable, a grey engawa on stone footings, the furnace's stone chimney, a stone lantern,
stepping stones to the meadow path, ferns, grass and moss.

What the remake adds:
- every timber is a box in the scene (posts, head beams, window frame and sill, lintel, veranda posts,
  the door step) with a lit left face, a lit top, bevelled front faces and real cast shadows: one
  sun tracer shades every surface (walls, timbers, veranda) from a per-pixel world-position buffer;
  ambient occlusion under the deep eave, a bold rafter course with dark gaps under the fascia;
- the lacquer is weathered: sun-bleached boards, peeling patches down to silver-grey wood with a dark
  paint lip and a lit curl, rain streaks, grime, rust running down from the nail heads, a warped
  board springing off its nails, mismatched replacement boards, a nailed batten and a tin patch over
  holes, a broken wainscot board;
- the roof sags a little, tiles are cracked, slipped and missing (the clay bed shows), moss grows as
  cushions and up the pan channels, little ferns and grass root in it; a verdigris copper gutter
  sags along the eave (one hanger has given way) and a rain chain runs into a barrel; cracked gable
  plaster shows its lath;
- a torn shoji pane in the window's transom, a cobweb under the eave, a patched noren, a worn wooden
  step, stacked firewood against the sunny side wall, the stone lantern thick with moss and lichen.

Only the pack's palette ramps (pixel.RAMPS) are used; tones are laid in clusters, never noise.
Animated over menu_layout.N frames at menu_layout.FPS, looping exactly (noren, lanterns, chime, smoke,
roof grass and ferns, rain chain, the stone lantern's flame and the window light).

    python3 remake_teahouse.py            # writes teahouse-assets/remake/exterior/ and remake/parts/exterior.json
"""
import math
import os
import json
import random
import numpy as np
from PIL import Image
from numba import njit
from scipy import ndimage
from pixel import Canvas, PAL, RAMPS, LOOKUP, step, text, blob_mask
import ash_palette as AP
import woodgrain as WG
import moss as MOSS
from shapes import chip
import room as ROOM
import counter as CT
import objects as OBJ
import meadow as MD
import menu_layout as L
from menu_layout import N, FPS, W, H
from menu_layout import wind as _wind_raw


def wind(x, f):
    """menu_layout.wind with the frame taken round the loop."""
    return _wind_raw(x, f % N)


def sway(x, f, amp=1.0, lag=0.0):
    """menu_layout.sway (same formula), on the looped wind."""
    w0 = wind(x, f - lag)
    w1 = wind(x, f - lag - 3)
    return amp * (w0 * 1.6 + (w0 - w1) * 2.2 - 0.3)


BAYER4 = ROOM.BAYER4

# ---------------------------------------------------------------- scale
# The size of the wide menu's big teahouse (1.6x the menu's), at the pack's pixel density.
S = float(os.environ.get('REMAKE_TEAHOUSE_SCALE', '1.6'))   # tuned for 1.6
H = H + int(260 * (S - 1))         # the bigger house gets a taller working canvas, so its smoke stays on it
_JIT = dict(cache=False)


def si(v):
    return int(round(v * S))


def sf(v):
    return v * S


# ---------------------------------------------------------------- projection
A, B = 0.5, 0.25          # one unit of depth (z, away from you) = half a pixel left, a quarter up
SX00, SY00 = 194, 242
SX0 = int(round(L.TEAHOUSE[0] + S * (SX00 - L.TEAHOUSE[0])))
SY0 = int(round(L.TEAHOUSE[1] + S * (SY00 - L.TEAHOUSE[1]) + 46 * (S - 1) + 200 * (S - 1)))


def T(x, y):
    """A screen point placed for the original (S = 1) teahouse -> where it goes on this one."""
    return int(round(SX0 + (x - SX00) * S)), int(round(SY0 + (y - SY00) * S))


def P(x, y, z):
    """World (x right along the front, y up, z back) -> screen (float)."""
    return SX0 + x - A * z, SY0 - y - B * z


def _sx(x, z=0.0):
    return int(math.floor(SX0 + x - A * z))


def _sy(y, z=0.0):
    return int(math.floor(SY0 - y - B * z))


# ---------------------------------------------------------------- the building's measures (world units ~ px)
BX0, BX1 = 0, si(112)
BZ0, BZ1 = 0, 4 * si(11)
FLOOR = si(10)
WALL_TOP = si(66)
EAVE = si(70)
EAVE_T = si(6)
EZ0, EZ1 = si(-20), si(60)
EX0, EX1 = si(-16), si(128)
RIDGE_Z = (EZ0 + EZ1) / 2
GX0, GX1 = si(2), si(110)
BARGE = si(3)
BARGE_T = si(3)
KICK, KICK_R = sf(6.0), sf(26.0)
RIDGE_W, RIDGE_H = sf(2.0), sf(4.0)
CHIM = (si(20), si(32), si(24), si(32), si(130))
SAG = sf(1.4)              # the old roof has settled: the ridge dips this much in the middle


def prof(d):
    d = max(0.0, d)
    return 0.5 * d + 0.01375 * d * d / S


RIDGE_Y = EAVE + prof(RIDGE_Z - EZ0)
HG = prof(GX0 - EX0)
GABLE_Y = EAVE + HG
VZ0 = -4 * si(4)
VX0, VX1 = si(-4), BX1 + si(4)
VT = si(3)
DOOR = (si(23), si(43))
DOOR_TOP = si(52)
WIN = (si(54), si(102), si(27), si(52))
HEAD = (si(57), si(62))                      # the head beam (nageshi) under the eaves: y0, y1
RAIL_Y = si(25)
POSTS_FRONT = [(-2, 4), (DOOR[0] - 5, DOOR[0]), (DOOR[1], DOOR[1] + 5), (BX1 - 5, BX1 + 1)]


# ---------------------------------------------------------------- palette helpers
def rgb(c):
    return PAL[c] if isinstance(c, str) else tuple(int(v) for v in c[:3])


def stepc(c, n):
    return step(rgb(c), n)


def shift_arr(a, m, n, only=None, floor=0):
    """Step the pixels of RGBA array a under mask m n steps along their own ramps (vectorised)."""
    if not m.any() or n == 0:
        return
    sub = a[m]
    px = sub[:, :3].astype(np.int32)
    key = (px[:, 0] << 16) | (px[:, 1] << 8) | px[:, 2]
    out = sub[:, :3].copy()
    for k in np.unique(key):
        c = (int(k >> 16 & 255), int(k >> 8 & 255), int(k & 255))
        hit = LOOKUP.get(c)
        if hit is None or (only is not None and hit[0] not in only):
            continue
        ramp, i = hit
        ni = max(min(i, floor), min(len(RAMPS[ramp]) - 1, i + n))
        out[key == k] = RAMPS[ramp][ni]
    sub[:, :3] = out
    a[m] = sub


def put(cv, x, y, c):
    cv.px(int(x), int(y), c)


def ns(name, n):
    """A palette name n steps along its ramp (clamped)."""
    ramp = name.rstrip('0123456789')
    i = int(name[len(ramp):])
    return '%s%d' % (ramp, max(0, min(len(RAMPS[ramp]) - 1, i + n)))


# ---------------------------------------------------------------- warping a flat face onto the building
# A per-pixel record of where each painted surface pixel is in the world, so one sun tracer can
# shade every surface: POS (H, W, 3) world point, KIND (H, W): 0 nothing, 1 an outside surface the
# sun can reach, 2 inside / glowing (never shaded), 3 the front wall's boards (the lanterns warm it).
def new_gbuf():
    return np.full((H, W, 3), np.nan), np.zeros((H, W), np.int8)


def warp(dst, tex, O, U, V, gb=None, kind=1):
    """Lay canvas `tex` onto the plane through O spanned by U (one texel across)
    and V (one texel down): texel (i, j) covers O + [i, i+1) U + [j, j+1) V.
    Every screen pixel takes the texel under its centre. With gb = (POS, KIND)
    it also records the world point of every pixel it paints; kind may be an
    int or a texture-sized int array."""
    s0 = np.array(P(*O))
    pu = np.array([U[0] - A * U[2], -U[1] - B * U[2]])
    pv = np.array([V[0] - A * V[2], -V[1] - B * V[2]])
    M = np.array([[pu[0], pv[0]], [pu[1], pv[1]]])
    if abs(np.linalg.det(M)) < 1e-9:
        return
    Mi = np.linalg.inv(M)
    tw, th = tex.w, tex.h
    cs = [s0, s0 + pu * tw, s0 + pv * th, s0 + pu * tw + pv * th]
    x0 = int(math.floor(min(c[0] for c in cs))) - 1
    x1 = int(math.ceil(max(c[0] for c in cs))) + 1
    y0 = int(math.floor(min(c[1] for c in cs))) - 1
    y1 = int(math.ceil(max(c[1] for c in cs))) + 1
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(dst.w, x1), min(dst.h, y1)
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
    dst.a[yy[ok], xx[ok]] = tex.a[jj[ok], ii[ok]]
    if gb is not None:
        POS, KIND = gb
        uo, vo = u[ok], v[ok]
        POS[yy[ok], xx[ok]] = np.stack([O[0] + uo * U[0] + vo * V[0], O[1] + uo * U[1] + vo * V[1],
                                        O[2] + uo * U[2] + vo * V[2]], 1)
        KIND[yy[ok], xx[ok]] = kind if np.isscalar(kind) else kind[jj[ok], ii[ok]]


def bevel(cv, lit=1, dark=-1, top=True, left=True, right=True, bottom=True):
    """Bevel a face texture: its top and left edge rows catch the light, right and bottom go dark."""
    a = cv.a
    m = np.zeros(a.shape[:2], bool)
    if bottom:
        m[-1, :] = True
    if right:
        m[:, -1] = True
    shift_arr(a, m & (a[..., 3] > 0), dark)
    m = np.zeros(a.shape[:2], bool)
    if top:
        m[0, :] = True
    if left:
        m[:, 0] = True
    if bottom:
        m[-1, :] = False
    if right:
        m[:, -1] = False
    shift_arr(a, m & (a[..., 3] > 0), lit)


def wood_tex(w, h, base='wood2', along='h', seed=0.0, contrast=0.9, ramps=('wood',), bev=True, lit=1):
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    cv = Canvas(w, h, base)
    if w > 2 and h > 2:
        WG.grain_pass(cv, 0, 0, w, h, along, seed=seed, board=max(2, h if along == 'h' else w),
                      contrast=contrast, ramps=ramps)
    if bev and w > 1 and h > 1:
        bevel(cv, lit=lit)
    return cv


def box(dst, x0, x1, y0, y1, z0, z1, front, left=None, top=None, gb=None, kind=1):
    """A timber or block: its front face (z = z0), lit left face (x = x0) and top (y = y1) as
    textures warped onto the world box. Faces given as Canvas (any size: stretched exactly) or as a
    palette name / callable(w, h) -> Canvas."""
    def mk(f, w, h):
        if f is None:
            return None
        if isinstance(f, Canvas):
            return f
        if callable(f):
            return f(w, h)
        return Canvas(max(1, int(round(w))), max(1, int(round(h))), f)
    lw = max(1, int(round((z1 - z0) / 2)))
    th = max(1, int(round((z1 - z0) / 4)))
    lt = mk(left, lw, y1 - y0)
    tp = mk(top, x1 - x0, th)
    fr = mk(front, x1 - x0, y1 - y0)
    if lt is not None:
        warp(dst, lt, (x0, y1, z1), (0, 0, -(z1 - z0) / lt.w), (0, -(y1 - y0) / lt.h, 0), gb, kind)
    if tp is not None:
        warp(dst, tp, (x0, y1, z1), ((x1 - x0) / tp.w, 0, 0), (0, 0, -(z1 - z0) / tp.h), gb, kind)
    warp(dst, fr, (x0, y1, z0), ((x1 - x0) / fr.w, 0, 0), (0, -(y1 - y0) / fr.h, 0), gb, kind)


# ---------------------------------------------------------------- weathering the lacquer
def nail(cv, x, y, rust=0, keep=None):
    """A nail head (a lit and a dark pixel) and the rust it bleeds down the board."""
    if keep is not None and not keep(x, y):
        return
    cv.px(x, y, 'stone3')
    cv.px(x + 1, y, 'wood0')
    for k in range(1, rust + 1):
        for d in (0, 1):
            if d == 1 and k > rust // 2:
                continue
            if k > rust * 0.6 and (k + d) % 2:
                continue
            X, Y = x + d, y + k
            p = cv.get(X, Y)
            if not p[3] or (keep is not None and not keep(X, Y)):
                continue
            hit = LOOKUP.get(p[:3])
            dark = hit is not None and hit[1] <= 1
            cv.px(X, Y, 'copper1' if (dark or k > rust * 0.6) else 'copper2')


def peel(cv, rng, x, y, w, h, keep=None, grey=('stone1', 'stone2', 'stone3')):
    """Lacquer flaked off in a sheet, down to the silver-grey wood: a compact patch with a stair-step
    edge; the paint's shadow lies along its upper-left lip, the paint's broken edge catches the light
    along its lower-right lip, the dry grain shows as a broken line; a flake curls off the top."""
    m = blob_mask(rng, w, h, n=rng.randint(2, 4), rmin=max(1.0, min(w, h) * 0.4), rmax=max(1.3, min(w, h) * 0.7))
    m = ndimage.binary_opening(m, np.ones((2, 2), bool))
    if m.sum() < 4:
        return
    g0, g1, g2 = grey
    H_, W_ = cv.h, cv.w
    gx = rng.randint(1, max(1, w - 2))                       # the grain line's column
    pts = []
    for yy in range(h):
        for xx in range(w):
            if not m[yy, xx]:
                continue
            X, Y = x + xx, y + yy
            if not (0 <= X < W_ and 0 <= Y < H_) or (keep is not None and not keep(X, Y)):
                continue
            up = yy == 0 or not m[yy - 1, xx]
            lf = xx == 0 or not m[yy, xx - 1]
            dn = yy == h - 1 or not m[yy + 1, xx]
            c = g1
            if xx == gx and (yy // 2) % 3 != 2:
                c = g0
            elif dn or (xx > w // 2 and yy > h // 2):
                c = g2
            if up:
                c = 'red0'
            elif lf:
                c = g0
            cv.px(X, Y, c)
            pts.append((X, Y))
    for yy in range(h + 1):
        for xx in range(w + 1):
            if yy < h and xx < w and m[yy, xx]:
                continue
            below = yy > 0 and xx < w and m[yy - 1, xx]
            right = xx > 0 and yy < h and m[yy, xx - 1]
            X, Y = x + xx, y + yy
            if (below or right) and (keep is None or keep(X, Y)):
                p = cv.get(X, Y)
                if p[3] and LOOKUP.get(p[:3], ('',))[0] == 'red':
                    cv.shift(X, Y, 2 if below else 1)
    if pts and rng.random() < 0.7:                            # a curl of paint lifting off the top
        X, Y = min(pts, key=lambda p: (p[1], -p[0]))
        if keep is None or keep(X, Y):
            cv.px(X, Y, 'red4')
            cv.px(X, Y + 1, 'red1')


def streaks(cv, rng, x0, x1, y0, n, ln=(8, 30), keep=None):
    """Rain run-off down the boards: darker bands 1-2 px wide with a broken end."""
    for _ in range(n):
        sx = rng.randint(x0 + 1, x1 - 3)
        L_ = rng.randint(*ln)
        w = rng.choice((1, 2, 2))
        for k in range(L_):
            for d in range(w):
                X, Y = sx + d, y0 + k
                if keep is not None and not keep(X, Y):
                    continue
                if k > L_ * 0.75 and (k + d) % 3 == 0:
                    continue
                cv.shift(X, Y, -1)


def grime(cv, rng, x0, x1, y1, hmax=4, keep=None):
    """Dirt splashed up from below: a band whose top edge wanders in clusters."""
    h = rng.uniform(1, hmax)
    for X in range(x0, x1):
        if rng.random() < 0.25:
            h = max(1.0, min(hmax, h + rng.choice((-1, 1))))
        for Y in range(y1 - int(h), y1):
            if keep is None or keep(X, Y):
                cv.shift(X, Y, -1)


def lacquer_boards(cv, rng, x0, x1, y0, y1, tones, widths, seed, lit_edge=True):
    """Vertical lacquered boards: a dark seam, a lit bevel on the left, a shaded right edge, the
    pack's grain pass. Returns the boards as (x, w, tone)."""
    boards = []
    x = x0
    while x < x1:
        pw = min(rng.choice(widths), x1 - x)
        if x1 - (x + pw) < 3:
            pw = x1 - x
        b = rng.choice(tones)
        boards.append((x, pw, b))
        cv.rect(x, y0, pw, y1 - y0, b)
        x += pw
    for (x, pw, b) in boards:
        WG.grain_pass(cv, x + 1, y0, x + pw, y1, 'v', seed=seed + x * 0.37, board=pw, contrast=0.5, ramps=('red',))
        if lit_edge and pw >= 5:
            for yy in range(y0, y1):
                cv.shift(x + 1, yy, 1)
        cv.vline(x, y0, y1 - 1, stepc(b, -2))
    return boards


def bleach(cv, rng, boards, y0, y1, frac=0.25):
    """Sun-bleached boards: the lacquer chalks a step paler from the bottom up, with a ragged top."""
    for (x, pw, b) in boards:
        if rng.random() > frac or pw < 3:
            continue
        top = rng.randint(y0 + (y1 - y0) // 4, y1 - (y1 - y0) // 4)
        for X in range(x + 1, x + pw):
            t = top + rng.choice((0, 0, 1, 2, -1))
            for Y in range(t, y1):
                cv.shift(X, Y, 1, only=('red',))


def warped_board(cv, x, ya, yb, amp=2):
    """A board that has sprung off its nails: it bows out, the gap beside it opens dark."""
    for Y in range(ya, yb):
        t = (Y - ya) / max(1, yb - ya - 1)
        bow = int(round(amp * math.sin(math.pi * t)))
        for d in range(bow + 1):
            cv.px(x + d, Y, 'wood0' if d < bow else 'red0')
        if bow:
            cv.px(x + bow + 1, Y, 'red4' if bow > 1 else 'red3')     # the lifted edge catches the sun
            cv.px(x + bow + 2, Y, 'red3')


def batten(cv, rng, x0, x1, y, h=3):
    """A short board nailed across a split: lit top edge, grain, dark under-edge, its shadow below."""
    cv.rect(x0, y, x1 - x0, h, 'wood2')
    WG.grain_pass(cv, x0, y, x1, y + h, 'h', seed=rng.random() * 9, board=h, contrast=0.8)
    cv.hline(x0, x1 - 1, y, 'wood3')
    cv.hline(x0, x1 - 1, y + h - 1, 'wood1')
    cv.px(x0, y + h - 1, 'wood0')
    for X in range(x0 + 1, x1 + 1):
        cv.shift(X, y + h, -2)
        if X > x0 + 2:
            cv.shift(X, y + h + 1, -1)
    cv.px(x0 + 1, y + 1, 'wood0'); cv.px(x1 - 2, y + 1, 'wood0')


def tin_patch(cv, x, y, w, h):
    """A square of tin nailed over a hole: lit top-left edge, dark lower-right, rust from below."""
    for Y in range(y, y + h):
        for X in range(x, x + w):
            c = 'fgrey1'
            if Y == y or X == x:
                c = 'fgrey2'
            if Y == y + h - 1 or X == x + w - 1:
                c = 'fgrey0'
            if (X + Y) % 5 == 0 and 0 < X - x < w - 1 and 0 < Y - y < h - 1:
                c = 'copper1'
            cv.px(X, Y, c)
    cv.px(x + 1, y + 1, 'fgrey3')
    cv.px(x + w - 2, y + h - 2, 'copper1')
    for (X, Y) in ((x + 1, y + 1), (x + w - 2, y + 1), (x + 1, y + h - 2), (x + w - 2, y + h - 2)):
        cv.px(X, Y, 'fgrey0')
    for k in range(1, 5):
        if k < 4 or True:
            cv.px(x + w - 3, y + h - 1 + k, 'copper1' if k > 2 else 'copper2')
    cv.px(x + 2, y + h, 'copper1'); cv.px(x + 2, y + h + 1, 'copper1')
    for X in range(x + 1, x + w + 1):
        cv.shift(X, y + h, -1)
    for Y in range(y + 1, y + h):
        cv.shift(x + w, Y, -1)


def replacement_board(cv, rng, x, pw, ya, yb, seed):
    """A mismatched board put in later: plain unlacquered wood, its own nails gone to rust."""
    cv.rect(x, ya, pw, yb - ya, 'wood3')
    WG.grain_pass(cv, x, ya, x + pw, yb, 'v', seed=seed, board=pw, contrast=0.9)
    cv.vline(x, ya, yb - 1, 'wood0')
    cv.vline(x + 1, ya, yb - 1, 'wood4')
    cv.vline(x + pw - 1, ya, yb - 1, 'wood2')
    cv.hline(x, x + pw - 1, ya, 'wood0')
    for Y in range(ya + (yb - ya) // 2, yb):                  # it has greyed at the foot already
        for X in range(x + 2, x + pw - 1):
            if (X + Y // 3) % 3 == 0 and Y > ya + (yb - ya) * 3 // 4:
                cv.px(X, Y, 'stone3')
    nail(cv, x + 2, ya + 2, rust=4)
    nail(cv, x + 2, yb - 3, rust=2)


def wainscot(cv, rng, x0, x1, y0, y1, base_y1, seed=0.0, lit=0, broken=None, replaced=None):
    """The koshi-ita: three courses of horizontal boards, bevelled and grained; butt joints; rot
    creeping up from the sill; optionally a broken piece and a replaced board."""
    hh = max(3, (y1 - y0) // 3)
    yy = y0
    k = 0
    courses = []
    while yy < y1:
        h_ = min(hh, y1 - yy) if k < 2 else y1 - yy
        courses.append((yy, h_))
        cv.rect(x0, yy, x1 - x0, h_, 'wood2')
        yy += h_
        k += 1
    WG.grain_pass(cv, x0, y0, x1, y1, 'h', seed=seed + 1, board=hh, contrast=1.0)
    for (yy, h_) in courses:
        cv.hline(x0, x1 - 1, yy, 'wood3')
        cv.hline(x0, x1 - 1, yy + h_ - 1, 'wood0')
        x = x0 - rng.randint(0, 20)
        while x < x1:
            if x > x0 + 1:
                cv.vline(x, yy, yy + h_ - 1, 'wood0')
                cv.vline(x + 1, yy + 1, yy + h_ - 2, 'wood3')
                if rng.random() < 0.6:
                    nail(cv, x + 2, yy + 1, rust=rng.randint(1, 2))
            x += rng.randint(24, 44)
    if replaced:
        rx0, rx1, ci = replaced
        yy, h_ = courses[ci]
        cv.rect(rx0, yy, rx1 - rx0, h_, 'hinoki2')
        WG.grain_pass(cv, rx0, yy, rx1, yy + h_, 'h', seed=seed + 7, board=h_, contrast=0.8, ramps=('hinoki',))
        cv.hline(rx0, rx1 - 1, yy, 'hinoki3')
        cv.hline(rx0, rx1 - 1, yy + h_ - 1, 'hinoki0')
        cv.vline(rx0, yy, yy + h_ - 1, 'wood0'); cv.vline(rx1 - 1, yy, yy + h_ - 1, 'wood0')
        nail(cv, rx0 + 2, yy + 1, rust=2); nail(cv, rx1 - 4, yy + 1, rust=3)
    if broken:
        bx0, bx1, ci = broken
        yy, h_ = courses[ci]
        rr = random.Random(int(seed * 10) + 3)
        for X in range(bx0, bx1):
            t = (X - bx0) / max(1, bx1 - bx0 - 1)
            top = yy + int(round(rr.uniform(0, 1.2) + 1.5 * (1 - math.sin(math.pi * t))))
            for Y in range(top, yy + h_):
                cv.px(X, Y, 'ink' if Y > top else 'wood0')
            cv.px(X, top - 1, 'wood4' if rr.random() < 0.5 else 'wood3')       # splintered lit edge
        cv.px(bx0, yy + h_ - 2, 'wood3'); cv.px(bx1 - 1, yy + 1, 'wood1')
    cv.rect(x0, y1, x1 - x0, base_y1 - y1, 'wood1')
    WG.grain_pass(cv, x0, y1, x1, base_y1, 'h', seed=seed + 3, board=base_y1 - y1, contrast=0.8)
    cv.hline(x0, x1 - 1, y1, 'wood3')
    cv.hline(x0, x1 - 1, base_y1 - 1, 'wood0')
    for X in range(x0, x1):                                   # rot and damp creeping up from the footings
        h = int(1 + 2 * abs(math.sin(X * 0.13)) + 1.5 * abs(math.sin(X * 0.41)))
        for Y in range(y1 - h, y1):
            cv.shift(X, Y, -1)
        if h >= 3 and (X // 3) % 4 == 0:
            cv.px(X, y1 - 1, 'stone1')
    if lit:
        for Y in range(y0, base_y1):
            for X in range(x0, x1):
                cv.shift(X, Y, lit, only=('wood', 'hinoki'))


def jade_rail(cv, rng, x0, x1, y):
    """The jade lacquered rail: lit top edge, body, dark under-edge, its shadow on the boards
    below; lacquer chipped to bare wood here and there."""
    cv.rect(x0, y, x1 - x0, 3, 'jade2')
    cv.hline(x0, x1 - 1, y, 'jade4')
    cv.hline(x0, x1 - 1, y + 2, 'jade0')
    x = x0 + rng.randint(3, 12)
    while x < x1 - 4:
        n = rng.randint(2, 5)
        for k in range(n):
            cv.px(x + k, y + 1, 'wood2' if k < n - 1 else 'wood1')
        cv.px(x, y, 'jade1')
        x += rng.randint(14, 34)


# ---------------------------------------------------------------- the front wall
def front_wall(rng):
    """Texture of the front wall: x = world x (0..BX1), row = WALL_TOP - y. Returns (canvas, kind)."""
    w, h = BX1 - BX0, WALL_TOP - FLOOR
    cv = Canvas(w, h)
    kind = np.full((h, w), 3, np.int8)
    r = lambda y: WALL_TOP - y
    rail = r(RAIL_Y)
    top = 0
    tones = ('red2', 'red2', 'red2', 'red2', 'red1', 'red3')
    boards = lacquer_boards(cv, rng, 0, w, top, rail, tones, (5, 6, 6, 7), seed=1.0)
    bleach(cv, rng, boards, top, rail, 0.3)
    door = lambda X, Y: not (DOOR[0] - 1 <= X <= DOOR[1] and Y >= r(DOOR_TOP) - 2)
    win = lambda X, Y: not (WIN[0] - 3 <= X <= WIN[1] + 3 and r(WIN[3]) - 3 <= Y <= r(WIN[2]) + 3)
    keep = lambda X, Y: door(X, Y) and win(X, Y)
    streaks(cv, rng, 0, w, r(HEAD[0]), si(4), (6, 22), keep)
    cv.a = AP.despeckle(cv.a)                         # clusters, not specks, before the fine detail goes in
    # peeling: mostly low on the boards, where the sun and the splashing rain get at them
    for _ in range(si(9)):
        pw, ph = rng.randint(3, 6), rng.randint(5, 12)
        px_ = rng.randint(0, w - pw)
        py_ = rng.randint(r(HEAD[0]) + 2, rail - ph - 1) if rng.random() < 0.35 else rng.randint(rail - 24, rail - ph - 1)
        peel(cv, rng, px_, py_, pw, ph, keep)
    grime(cv, rng, 0, w, rail, 4, keep)
    # nails along the head beam and above the rail, bleeding rust
    for (x, pw, b) in boards:
        if pw < 4:
            continue
        if rng.random() < 0.55:
            nail(cv, x + pw // 2 - 1, r(HEAD[0]) + 2, rust=rng.choice((0, 2, 3, 5)), keep=keep)
        if rng.random() < 0.4:
            nail(cv, x + pw // 2 - 1, rail - 4, rust=rng.choice((0, 1, 2)), keep=keep)
    # run down and patched: a warped board left of the door, a replacement board and a tin patch
    # right of the window, a batten over a split below the sign
    wb = [b for b in boards if 22 <= b[0] <= 28]
    if wb:
        warped_board(cv, wb[0][0], r(HEAD[0]) + 6, rail - 3, amp=2)
    rb = [b for b in boards if b[0] <= WIN[1] + 5 < b[0] + b[1]]
    if rb:
        x, pw, _ = rb[0]
        replacement_board(cv, rng, x, pw, r(si(44)), rail, seed=4.2)
    tin_patch(cv, DOOR[1] + 7, rail - 16, 6, 6)
    batten(cv, rng, 4, 12, rail - 22, 3)
    # rail, wainscot, sill
    jade_rail(cv, rng, 0, w, rail)
    wainscot(cv, rng, 0, w, rail + 3, r(si(13)), r(FLOOR), seed=2.0, broken=(si(78), si(84), 2),
             replaced=(si(98), si(110) - 3, 1))
    for X in range(w):                                    # the rail's shadow on the boards below
        cv.shift(X, rail + 3, -1)
    # the door: a dark warm room behind the noren, its floor boards catching lantern light
    x0, x1 = DOOR
    cv.rect(x0, r(DOOR_TOP), x1 - x0, r(FLOOR) - r(DOOR_TOP), 'wood0')
    kind[r(DOOR_TOP):, x0:x1] = 2
    for yy in range(r(si(22)), r(FLOOR)):
        t = (yy - r(si(22))) / (r(FLOOR) - r(si(22)))
        for xx in range(x0, x1):
            c = 'wood1' if t < 0.45 else ('wood2' if t < 0.8 else 'wood3')
            if BAYER4[yy % 4][xx % 4] / 16 < t * 1.4:
                cv.px(xx, yy, c)
    i3 = si(3)
    cv.rect(x0 + i3, r(si(34)), x1 - x0 - 2 * i3, 2, 'hinoki2')           # the counter's edge inside
    cv.hline(x0 + i3, x1 - i3 - 1, r(si(34)), 'hinoki4')
    cv.rect(x0 + i3, r(si(32)), x1 - x0 - 2 * i3, r(FLOOR) - r(si(32)) - si(4), 'wood0')
    for k in range(3):                                                    # the inner jamb, in shadow
        cv.vline(x1 - 1 - k, r(DOOR_TOP), r(FLOOR) - 1, ['wood1', 'wood0', 'wood0'][k] if k else 'wood1')
    cv.vline(x1 - 3, r(DOOR_TOP), r(FLOOR) - 1, 'ink')
    cv.rect(x0 - 1, r(FLOOR + 1), x1 - x0 + 2, 1, 'wood3')               # threshold, worn pale
    cv.hline(x0 + si(4), x1 - si(5), r(FLOOR + 1), 'wood4')
    kind[r(FLOOR + 1):, x0 - 1:x1 + 1] = 1
    window(cv, kind, rng, *WIN, r)
    return cv, kind


def window(cv, kind, rng, x0, x1, y0, y1, r):
    """The big window: the lit seating room behind the glass, four sashes, and a transom of paper
    shoji panes above (one torn, the room's dark showing through)."""
    ty0, ty1 = r(y1), r(y0)
    gx0, gy0, gx1, gy1 = x0, ty0, x1, ty1
    kind[gy0:gy1, gx0:gx1] = 2
    inside(cv, gx0, gy0, gx1, gy1)
    fw = gx1 - gx0
    tr = gy0 + si(6)                                   # transom bottom rail
    # the transom: paper panes lit from the room, kumiko bars
    npane = 8
    for yy in range(gy0, tr):
        for xx in range(gx0, gx1):
            t = (yy - gy0) / max(1, tr - gy0 - 1)
            cv.px(xx, yy, 'paper4' if t < 0.35 else 'paper3')
    for k in range(npane + 1):
        mx = gx0 + fw * k // npane
        cv.vline(mx, gy0, tr - 1, 'wood1')
    cv.hline(gx0, gx1 - 1, gy0 + (tr - gy0) // 2, 'wood1')
    for k in range(npane):                              # the paper yellows and stains toward the bottom
        mx = gx0 + fw * k // npane
        for xx in range(mx + 1, gx0 + fw * (k + 1) // npane):
            cv.px(xx, tr - 1, 'paper2')
            if (xx + k) % 3 == 0:
                cv.px(xx, tr - 2, 'paper2')
    # the torn pane: a ragged hole, the dark room behind, a flap of paper hanging off its top
    k = 2
    px0, px1 = gx0 + fw * k // npane + 1, gx0 + fw * (k + 1) // npane
    py0, py1 = gy0, gy0 + (tr - gy0) // 2
    hole = [(px0 + 1, py0 + 1), (px0 + 2, py0 + 1), (px0 + 3, py0 + 1), (px0 + 4, py0 + 1),
            (px0 + 2, py0 + 2), (px0 + 3, py0 + 2), (px0 + 4, py0 + 2), (px0 + 5, py0 + 2),
            (px0 + 3, py0 + 3), (px0 + 4, py0 + 3)]
    for (X, Y) in hole:
        if px0 <= X < px1 and py0 <= Y < py1:
            cv.px(X, Y, 'wood0' if Y < py0 + 3 else 'red0')
    cv.px(px0 + 3, py0 + 2, 'copper2')                  # a lamp glint inside
    for (X, Y, c) in ((px0 + 1, py0 + 2, 'paper4'), (px0 + 1, py0 + 3, 'paper4'), (px0 + 2, py0 + 3, 'paper3'),
                      (px0 + 1, py0 + 4, 'paper2'), (px0 + 2, py0 + 4, 'paper1')):
        cv.px(X, Y, c)                                  # the flap, curling down
    cv.px(px0 + 5, py0 + 3, 'paper1'); cv.px(px0 + 5, py0 + 1, 'paper2')
    cv.hline(gx0, gx1 - 1, tr, 'wood3')
    cv.hline(gx0, gx1 - 1, tr + 1, 'wood0')
    cols = [gx0 + fw * k // 4 for k in range(1, 4)]
    for cx in cols:
        cv.vline(cx - 1, tr + 2, gy1 - 1, 'wood3')
        cv.vline(cx, tr + 2, gy1 - 1, 'wood2')
        cv.vline(cx + 1, tr + 2, gy1 - 1, 'wood0')
    # one pane of glass cracked across, another missing a corner
    for i in range(6):
        cv.px(cols[1] + 3 + i, tr + 5 + i // 2, 'paper3' if i % 2 == 0 else 'paper2')
    for _ in range(si(3)):
        chip(cv, rng.randint(x0, x1 - 6), ty1 - 1, rng.randint(3, 5), 2, rng, under='wood2', under_dark='wood0',
             n=2, rmin=0.8, rmax=1.4, elong=0.6)


def inside(cv, x0, y0, x1, y1):
    """What you see through the window: the seating room, lantern-lit."""
    w, h = x1 - x0, y1 - y0
    lamps = [(x0 + int(w * 0.3), y0 + si(9)), (x0 + int(w * 0.7), y0 + si(9))]
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            g = 0.0
            for (lx, ly) in lamps:
                d = math.hypot((xx - lx) / 1.3, yy - ly - sf(2))
                g = max(g, 1.0 - d / sf(12.0))
            t = (yy - y0) / max(1, h - 1)
            v = 0.3 + 0.75 * g + 0.15 * t + (BAYER4[yy % 4][xx % 4] / 16 - 0.5) * 0.16
            c = ('wood0' if v < 0.36 else 'red0' if v < 0.48 else 'red1' if v < 0.6 else 'copper2' if v < 0.74
                 else 'copper3' if v < 0.88 else 'gold3')
            cv.px(xx, yy, c)
    dw = si(4)
    for xx in list(range(x0, x0 + dw)) + list(range(x1 - dw, x1)):        # jade drapes
        k = (xx - x0) if xx < x0 + dw else (x1 - 1 - xx)
        for yy in range(y0 + 1, y1):
            cv.px(xx, yy, ['jade1', 'jade3', 'jade2', 'jade1', 'jade0'][min(4, k * 5 // dw)])
    cy = y0 + h - si(5)                                                     # the counter
    cv.hline(x0 + dw, x1 - dw - 1, cy, 'hinoki4')
    cv.hline(x0 + dw, x1 - dw - 1, cy + 1, 'hinoki2')
    cv.rect(x0 + dw, cy + 2, w - 2 * dw, h - (cy + 2 - y0), 'wood1')
    for (lx, ly) in lamps:                                                  # the lanterns inside
        cv.vline(lx, y0, ly - 1, 'wood0')
        for (dx, dy, c) in ((-1, 0, 'red3'), (0, 0, 'fire4'), (1, 0, 'red3'), (-1, 1, 'fire3'), (0, 1, 'fire5'),
                            (1, 1, 'fire3'), (-1, 2, 'red3'), (0, 2, 'fire4'), (1, 2, 'red2'), (0, 3, 'wood0')):
            cv.px(lx + dx, ly + dy, c)
    for k in range(si(4)):                                                  # sky on the glass
        cv.px(x0 + si(6) + k, y1 - si(3) - k, 'paper3')
        cv.px(x0 + si(8) + k, y1 - si(3) - k, 'paper2')


# ---------------------------------------------------------------- the side wall (x = 0, seen at 2:1)
def side_wall(rng):
    """Texture of the left (gable-end) wall, lit by the sun. Columns are half units of depth from the
    back (z = BZ1) to the front corner (z = 0). The weather side: more bleached, more peeled."""
    w, h = (BZ1 - BZ0) // 2, WALL_TOP - FLOOR
    cv = Canvas(w, h)
    r = lambda y: WALL_TOP - y
    rail = r(RAIL_Y)
    boards = lacquer_boards(cv, rng, 0, w, 0, rail, ('red3', 'red3', 'red2', 'red3'), (3, 3, 4), seed=5.0,
                            lit_edge=False)
    bleach(cv, rng, boards, 0, rail, 0.45)
    streaks(cv, rng, 0, w, r(HEAD[0]), si(3), (5, 18))
    cv.a = AP.despeckle(cv.a)
    for (px_, py_, pw, ph) in ((22, r(HEAD[0]) + 4, 6, 6), (28, rail - 9, 6, 7), (2, rail - 14, 7, 11)):
        peel(cv, rng, px_, py_, pw, ph, grey=('stone2', 'stone3', 'stone4'))
    grime(cv, rng, 0, w, rail, 3)
    for (x, pw, b) in boards:
        if rng.random() < 0.6:
            nail(cv, x + 1, r(HEAD[0]) + 2, rust=rng.choice((1, 3, 4)))
    replacement_board(cv, rng, w - 12, 4, r(si(48)), rail, seed=8.8)
    wb = [b for b in boards if 4 <= b[0] <= 8]
    if wb:
        warped_board(cv, wb[0][0], r(si(56)), r(si(44)), amp=2)
    tin_patch(cv, 9, rail - 8, 5, 5)
    jade_rail(cv, rng, 0, w, rail)
    wainscot(cv, rng, 0, w, rail + 3, r(si(13)), r(FLOOR), seed=6.0, lit=1)
    for X in range(w):
        cv.shift(X, rail + 3, -1)
    return cv


def moon_window(cv):
    """Room 4's moon window on the side wall: an upright ellipse, a lacquered ring lit on its upper
    left, a gilt bead, warm lamplight behind a cross of bamboo bars and a shoji with one torn corner."""
    cx, cy = P(0, sf(41), sf(21))
    rx, ry = sf(5.0), sf(9.5)
    for yy in range(int(cy - ry) - 3, int(cy + ry) + 4):
        for xx in range(int(cx - rx) - 3, int(cx + rx) + 4):
            u, v = (xx + 0.5 - cx) / rx, (yy + 0.5 - cy) / ry
            d = math.hypot(u, v)
            lit = -0.6 * u - 0.8 * v
            if d < 0.72:
                c = 'paper3' if v < -0.1 else ('paper2' if v < 0.4 else 'gold2')
                if v < -0.3 and u > 0.1:
                    c = 'wood0' if v < -0.5 else 'red0'          # the torn corner: the dark room
                if abs(xx + 0.5 - cx) < 0.6 or abs(yy - int(cy) + 1) < 0.6:
                    c = 'hinoki2' if v < 0 else 'hinoki1'
                cv.px(xx, yy, c)
            elif d < 0.86:
                cv.px(xx, yy, 'gold2' if lit > 0.2 else 'gold1')
            elif d < 1.08:
                cv.px(xx, yy, 'wood4' if lit > 0.35 else ('wood3' if lit > -0.3 else 'wood2'))
            elif d < 1.22:
                cv.px(xx, yy, 'wood0')


# ---------------------------------------------------------------- the roof: a ray-marched heightfield
F_FRONT, F_HIP, F_BACK, F_RHIP = 1, 2, 3, 4
F_FASCIA, F_SFASCIA, F_RFASCIA = 10, 11, 12
F_BARGE, F_BARGE_U, F_GABLE = 20, 21, 25
F_RIDGE, F_RIDGE_TOP, F_RIDGE_END = 30, 31, 32
F_CHIM, F_CHIM_L, F_CHIM_TOP = 40, 41, 42
F_HIPR = 50


@njit(**_JIT)
def _prof(d):
    if d < 0.0:
        d = 0.0
    return 0.5 * d + 0.01375 * d * d / S


@njit(**_JIT)
def _kick(x, z):
    k = 0.0
    for cx, cz in ((EX0, EZ0), (EX1, EZ0), (EX0, EZ1), (EX1, EZ1)):
        r = math.sqrt((x - cx) ** 2 + (z - cz) ** 2)
        if r < KICK_R:
            t = 1.0 - r / KICK_R
            v = KICK * t * t * t
            if v > k:
                k = v
    return k


@njit(**_JIT)
def _sag(x, h):
    """How far the settled roof has dropped at x, for a point h above the eave."""
    t = (x - EX0) / (EX1 - EX0)
    if t < 0.0 or t > 1.0:
        return 0.0
    f = h / (RIDGE_Y - EAVE)
    if f > 1.0:
        f = 1.0
    return SAG * math.sin(math.pi * t) * f


@njit(**_JIT)
def _roof(x, z):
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
        return EAVE + hf + k - _sag(x, hf), t, 2 if (x < GX0 or x > GX1) else 0
    if hf <= hs:
        return EAVE + hf + k - _sag(x, hf), EAVE_T, 0
    return EAVE + hs + k - _sag(x, hs), EAVE_T, 1


ONI_E, ONI_H, ONI_H1 = sf(5.0), sf(4.0), sf(1.0)


@njit(**_JIT)
def _ridge_top(x):
    x0, x1 = GX0 - BARGE - 1.0, GX1 + BARGE + 1.0
    top = EAVE + _prof(RIDGE_Z - EZ0) + RIDGE_H - _sag(x, RIDGE_Y - EAVE)
    e = min(x - x0, x1 - x)
    if e < ONI_E:
        top += ONI_H * (1.0 - e / ONI_E) ** 1.5 + ONI_H1
    return top


RIDGE_D = sf(3.0)
HIPR_W, HIPR_H = sf(1.6), sf(2.2)
GABLE_D, GABLE_E = sf(2.0), sf(0.5)


@njit(**_JIT)
def _inside(x, y, z):
    cx0, cx1, cz0, cz1, ctop = CHIM
    if cx0 <= x <= cx1 and cz0 <= z <= cz1 and y <= ctop and y >= EAVE:
        return 4
    if cx0 - 1 <= x <= cx1 + 1 and cz0 - 1 <= z <= cz1 + 1 and ctop <= y <= ctop + 2:
        return 4
    if GX0 - BARGE - 1.0 <= x <= GX1 + BARGE + 1.0 and abs(z - RIDGE_Z) <= RIDGE_W:
        if EAVE + _prof(RIDGE_Z - EZ0) - RIDGE_D - _sag(x, RIDGE_Y - EAVE) <= y <= _ridge_top(x):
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
    if GX0 <= x <= GX1 and y <= top and y >= EAVE + HG - GABLE_D - _sag(x, HG):
        if _prof(min(z - EZ0, EZ1 - z)) >= HG - GABLE_E:
            return 2
    return 0


MARCH_PAD = sf(4.0)


@njit(**_JIT)
def _march(sx0, sy0, w, h, dz):
    out_s = np.zeros((h, w), np.int32)
    out_f = np.zeros((h, w), np.int32)
    out_p = np.zeros((h, w, 3))
    nz = int((EZ1 - EZ0 + MARCH_PAD * 2.0) / dz)
    for j in range(h):
        for i in range(w):
            X0 = sx0 + i + 0.5 - SX0
            Y0 = SY0 - (sy0 + j + 0.5)
            px, py, pz = 0.0, 0.0, 0.0
            for k in range(nz):
                z = EZ0 - MARCH_PAD + k * dz
                x = X0 + A * z
                y = Y0 - B * z
                s = _inside(x, y, z)
                if s != 0:
                    f = 0
                    if s == 4:
                        cx0, cx1, cz0, cz1, ctop = CHIM
                        if py > ctop - 0.05 or y > ctop:
                            f = F_CHIM_TOP
                        elif px < cx0 - 0.0 and pz >= cz0 - 1:
                            f = F_CHIM_L
                        else:
                            f = F_CHIM
                    elif s == 3:
                        if py > _ridge_top(px):
                            f = F_RIDGE_TOP
                        elif px < GX0 - BARGE - 1.0:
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
                        elif abs(x - GX1) < 0.35:
                            f = F_RHIP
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


def march(box_, dz=0.05):
    x0, y0, x1, y1 = box_
    return _march(float(x0), float(y0), x1 - x0, y1 - y0, dz)


# ---------------------------------------------------------------- shading the roof
TILE = ['fgrey0', 'fgrey1', 'fgrey2', 'fgrey3', 'fgrey4']
CH = 5.0
CHZ = 8.0
COURSE = 6.0
VPROF = np.vectorize(prof)


def _hash2(a, b, salt=0):
    h = (np.asarray(a, np.int64) * 73856093) ^ (np.asarray(b, np.int64) * 19349663) ^ (salt * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0


def _tile_idx(k, r, lift):
    body = np.array([2, 2, 1, 0, 1])
    ends = np.array([3, 3, 2, 0, 1])
    under = np.array([1, 1, 0, 0, 0])
    t = np.where(r == 0, ends[k], np.where(r == int(COURSE) - 1, under[k], body[k]))
    return t + lift


def _weather(idx, ci, qi, k, salt):
    h = _hash2(ci, qi, salt)
    idx = np.where((h < 0.03) & (k < 3), idx - 1, idx)
    idx = np.where((h > 0.975) & (k < 3), idx + 1, idx)
    streak = _hash2(ci, 7, salt + 1)
    start = (_hash2(ci, 8, salt + 3) * 7).astype(int)
    run = (_hash2(ci, 9, salt + 2) * 3).astype(int) + 2
    idx = np.where((streak < 0.25) & (qi >= start) & (qi < start + run) & (k >= 1), idx - 1, idx)
    return idx


def _sh(a, dy, dx):
    hh, ww = a.shape
    o = np.zeros_like(a)
    o[max(0, dy):hh + min(0, dy), max(0, dx):ww + min(0, dx)] = a[max(0, -dy):hh - max(0, dy), max(0, -dx):ww - max(0, dx)]
    return o


def _damage(names, m, ci, qi, k, r, salt, missing, cracked, slipped):
    """Broken tiling, in tile space: missing round tiles (the clay bed and its shadow show), cracked
    tiles (a dark split with a lit lip), tiles slipped down a course."""
    C = int(COURSE)
    for (c0, q0) in missing:
        t = m & (ci == c0) & (qi == q0)
        hole = t & (k <= 3)
        names[hole] = 'wood2'                                     # the clay bed
        names[hole & ((r >= C - 2) | (k == 0))] = 'wood0'         # shadow of the course above / the flank
        names[hole & (r >= C - 1)] = 'ink'
        names[hole & (k == 3) & (r < C - 2)] = 'wood1'
        names[hole & (r == 1) & (k == 2)] = 'wood3'
        names[t & (k == 4)] = 'fgrey2'                            # the pan beside, its edge bared
        below = m & (ci == c0) & (qi == q0 - 1) & (k == 1) & (r == C - 1)
        names[below] = 'fgrey3'                                   # a shard caught on the course below
    for (c0, q0) in cracked:
        t = m & (ci == c0) & (qi == q0) & (k < 3)
        line = t & (((r == 1) & (k == 0)) | ((r == 2) & (k == 1)) | ((r == 3) & (k == 1)) | ((r == 4) & (k == 2)))
        lip = t & (((r == 1) & (k == 1)) | ((r == 2) & (k == 2)))
        names[line] = 'fgrey0'
        names[lip] = 'fgrey3'
    for (c0, q0) in slipped:
        t = m & (ci == c0) & (qi == q0) & (k < 3)
        names[t & (r >= C - 3)] = 'ink'                           # the gap it left at the top
        names[t & (r == C - 4)] = 'fgrey0'
        lo = m & (ci == c0) & (qi == q0 - 1) & (k < 3) & (r >= C - 2)
        names[lo & (r == C - 2)] = 'fgrey3'                       # its end, now down on the course below
        names[lo & (r == C - 1)] = 'fgrey4'
        names[lo & (r == C - 1) & (k == 2)] = 'fgrey2'


def _moss(names, m, U, Vc, k, r, qi, salt, blobs, band=1.0, chan=0.3, q=None):
    """Moss where the damp sits, as cushions: a lumpy band along the lowest courses, threads that
    climb the wet pan channels, and round cushions further up. Shaded like moss.clump: a lit rim
    on the upper left, a dark rim lower right, the body in two clustered tones."""
    n = WG.noise2(U / 7.0, Vc / 3.0, 3.0 + salt)
    dens = np.full(m.shape, -1.0)
    qq = (q / COURSE) if q is not None else qi
    if band > 0:
        dens = np.maximum(dens, n * 0.9 + band * 0.55 - 0.62 * qq - 0.15)
    if chan > 0:                                       # tufts sitting in the wet pan channels above the band
        rr = random.Random(salt * 31 + 7)
        umin, umax = float(np.nanmin(np.where(m, U, np.nan))), float(np.nanmax(np.where(m, U, np.nan)))
        for _ in range(int(chan * (umax - umin) / CH)):
            cu = umin + (rr.randint(0, int((umax - umin) / CH)) + 0.75) * CH
            qv = rr.uniform(2.0, 4.6)
            sel = m & (np.abs(U - cu) < 3.0)
            if not sel.any():
                continue
            qs = np.where(sel, qq, np.nan)
            near = sel & (np.abs(qs - qv) < 0.45)
            if not near.any():
                continue
            cv_ = float(np.nanmean(np.where(near, Vc, np.nan)))
            dd = np.hypot((U - cu) / 3.4, (Vc - cv_) / 4.5)
            dens = np.maximum(dens, 1.0 - dd + (n - 0.5) * 0.4)
    n2 = WG.noise2(U / 2.2, Vc / 1.4, 13.0 + salt)
    for (bu, bv, ru, rv) in blobs:
        dd = np.hypot((U - bu) / (ru * 1.15), (Vc - bv) / rv)
        dens = np.maximum(dens, 1.0 - dd + (n - 0.5) * 0.5 + (n2 - 0.5) * 0.8)
    grow = m & (dens > 0.0)
    grow = ndimage.binary_closing(grow, np.ones((2, 2), bool)) & m
    grow = ndimage.binary_opening(grow, np.ones((2, 2), bool))
    lab, nl = ndimage.label(grow)
    if nl:
        size = ndimage.sum(grow, lab, np.arange(1, nl + 1))
        grow &= np.isin(lab, np.nonzero(size >= 6)[0] + 1)
    hh, ww = m.shape
    bump = WG.noise2(np.arange(ww)[None, :] / 2.2 + 0 * np.arange(hh)[:, None], np.arange(hh)[:, None] / 1.8, 17 + salt)
    names[grow] = 'leaf2'
    names[grow & (bump > 0.62)] = 'leaf3'
    names[grow & (bump < 0.22)] = 'leaf1'
    lit = grow & ~_sh(grow, 1, 1)
    names[lit] = 'leaf3'
    names[lit & ~_sh(grow, 1, 0) & (bump > 0.4)] = 'leaf4'
    dark = grow & ~_sh(grow, -1, -1)
    names[dark] = 'leaf1'
    names[grow & ~_sh(grow, -1, 0)] = 'leaf0'
    # the tiles just under a cushion stay damp and dark
    damp = m & ~grow & _sh(grow, 1, 0) & np.isin(names, TILE)
    for i in range(1, len(TILE)):
        names[damp & (names == TILE[i])] = TILE[i - 1]
    return grow


MOSS_FRONT = ((sf(92), sf(-10), 10, 4), (sf(18), sf(-9), 7, 3), (sf(62), sf(0), 6, 2.6), (sf(40), sf(-12), 7, 3),
              (sf(110), sf(-3), 6, 2.6), (sf(75), sf(12), 4.5, 2.2), (sf(28), sf(16), 4, 2),
              (sf(50), sf(14), 4.5, 2.2), (sf(101), sf(8), 5, 2.4), (sf(6), sf(2), 5, 2.5), (sf(122), sf(11), 4, 2))
MOSS_HIP = ((sf(14), sf(-8), 7, 3), (sf(30), sf(-12), 5, 2.5), (sf(44), sf(2), 4, 2))
DAMAGE_FRONT = dict(missing=[(9, 3), (27, 5), (34, 2), (12, 8)], cracked=[(5, 6), (20, 4), (31, 7), (16, 2), (39, 5),
                                                                          (24, 9), (8, 10)],
                    slipped=[(22, 6), (36, 9)])
DAMAGE_HIP = dict(missing=[(4, 2)], cracked=[(2, 1), (7, 2)], slipped=[(10, 1)])


def shade_roof(s, f, p, rng):
    """Turn the march result into pixels (RGBA, the march box's size)."""
    h, w = f.shape
    out = np.zeros((h, w, 4), np.uint8)
    X, Y, Z = p[..., 0], p[..., 1], p[..., 2]
    names = np.full((h, w), '', object)

    def put_idx(m, idx, ramp):
        idx = np.clip(idx, 0, len(ramp) - 1)
        for i, c in enumerate(ramp):
            names[m & (idx == i)] = c

    # the long front slope
    m = f == F_FRONT
    d = Z - EZ0
    q = VPROF(d) + 0.25 * d
    r = np.floor(np.mod(q, COURSE)).astype(int)
    qi = np.floor(q / COURSE).astype(int)
    ph = np.mod(X - EX0, CH)
    k = np.floor(ph).astype(int).clip(0, 4)
    ci = np.floor((X - EX0) / CH).astype(int)
    idx = _tile_idx(k, r, 0)
    idx = _weather(idx, ci, qi, k, 1)
    near_ridge = (RIDGE_Y - (EAVE + VPROF(d) + 0)) < 4.0
    idx = np.where(near_ridge & (k < 3), idx - 1, idx)
    tone = 0.55 - 0.75 * (X - EX0) / (EX1 - EX0) + 0.5 * (_hash2(ci, qi, 11) - 0.5)
    idx = np.where((tone > 0.42) & (k < 3) & (r > 0), idx + 1, idx)
    idx = np.where((tone < -0.32) & (k < 3) & (r > 0), idx - 1, idx)
    put_idx(m, idx, TILE)
    # lichen rosettes on a few tile crowns: little pale-gold clusters
    lh = _hash2(ci, qi, 29)
    li = m & (lh < 0.014) & (qi > 1)
    names[li & (k == 1) & ((r == 2) | (r == 3))] = 'gold1'
    names[li & (k == 2) & (r == 2)] = 'paper2'
    names[li & (k == 0) & (r == 3)] = 'paper1'
    _damage(names, m, ci, qi, k, r, 1, **DAMAGE_FRONT)
    _moss(names, m, X, Z, k, r, qi, 1, MOSS_FRONT, band=1.0, chan=0.25, q=q)
    # the left hip: lit by the sun
    m = f == F_HIP
    d = X - EX0
    q = VPROF(d)
    r = np.floor(np.mod(q, COURSE)).astype(int)
    qi = np.floor(q / COURSE).astype(int)
    ph = np.mod(EZ1 - Z, CHZ) / (CHZ / 4)
    k = np.floor(ph).astype(int).clip(0, 3)
    k = np.array([0, 1, 2, 4])[k]
    ci = np.floor((EZ1 - Z) / CHZ).astype(int)
    idx = _tile_idx(k, r, 1)
    idx = _weather(idx, ci, qi, k, 2)
    put_idx(m, idx, TILE)
    _damage(names, m, ci, qi, k, r, 2, **DAMAGE_HIP)
    _moss(names, m, Z * 0.7, X * 1.4, k, r, qi, 2, MOSS_HIP, band=0.55, chan=0.15, q=q)
    # the eave fascias: round tile ends, the dark under them, the fascia board, a bold course of
    # rafter ends with black gaps between
    for face, along, lit in ((F_FASCIA, X - EX0, 0), (F_SFASCIA, (EZ1 - Z) / (CHZ / CH), 1), (F_RFASCIA, X, -1)):
        m = f == face
        if not m.any():
            continue
        tops = np.zeros((h, w))
        ys, xs = np.nonzero(m)
        for yy, xx in zip(ys, xs):
            tops[yy, xx] = _roof(X[yy, xx], Z[yy, xx])[0]
        t = tops - Y
        k = np.floor(np.mod(along, CH)).astype(int).clip(0, 4)
        row0 = np.array([3, 4, 2, 1, 1])[k] + lit
        row1 = np.array([2, 3, 1, 0, 0])[k] + lit
        put_idx(m & (t < 1.2), row0, TILE)
        put_idx(m & (t >= 1.2) & (t < 2.3), row1, TILE)
        names[m & (t >= 2.3) & (t < 3.0)] = 'ink'
        fas = ['wood3', 'wood4', 'wood2'][lit + 1 if lit >= 0 else 2]
        fas2 = ['wood2', 'wood3', 'wood1'][lit + 1 if lit >= 0 else 2]
        names[m & (t >= 3.0) & (t < 3.8)] = fas
        names[m & (t >= 3.8) & (t < 5.4)] = fas2
        pe = m & (t >= 3.8) & (t < 5.4) & (_hash2(np.floor(along / 3).astype(int), 5, 4 + lit) < 0.18)
        names[pe] = 'stone2' if lit >= 0 else 'stone1'          # the fascia's paint is long gone in places
        names[m & (t >= 5.4) & (t < 6.2)] = 'wood0'
        rk = np.mod(along, 4.0)
        raf = m & (t >= 6.2)
        names[raf] = 'ink'
        lt = ['wood3', 'wood4', 'wood2'][lit + 1 if lit >= 0 else 2]
        md = ['wood2', 'wood3', 'wood1'][lit + 1 if lit >= 0 else 2]
        dk = ['wood1', 'wood2', 'wood0'][lit + 1 if lit >= 0 else 2]
        names[raf & (rk < 1.0)] = lt
        names[raf & (rk >= 1.0) & (rk < 2.0)] = md
        names[raf & (rk >= 2.0) & (rk < 2.8)] = dk
        names[raf & (rk < 2.8) & (t < 7.0)] = ns(lt, 1)
        names[raf & (rk < 2.8) & (t >= EAVE_T - 1.0)] = dk
    # the barge boards over the gable, with gilt studs
    m = f == F_BARGE
    if m.any():
        tops = np.zeros((h, w))
        for yy, xx in zip(*np.nonzero(m)):
            tops[yy, xx] = _roof(X[yy, xx], Z[yy, xx])[0]
        t = tops - Y
        names[m] = 'wood3'
        names[m & (t < 1.0)] = 'fgrey3'
        names[m & (t >= 1.0) & (t < 1.8)] = 'wood4'
        names[m & (t >= 2.4)] = 'wood1'
        stud = m & (np.mod(Z - GZ0f() + 2.0, 8.0) < 1.6) & (t >= 1.0) & (t < 2.4)
        names[stud] = 'gold3'
        rot = m & (t >= 1.0) & (_hash2(np.floor(Z / 4).astype(int), 2, 9) < 0.2)
        names[rot & ~stud] = 'stone2'
    m = f == F_BARGE_U
    names[m] = 'ink'
    names[m & (np.mod(Z, 4.0) < 1.6)] = 'wood1'
    # the gable: old plaster under the barge boards, cracked, a patch fallen off to the lath
    m = f == F_GABLE
    if m.any():
        under = np.zeros((h, w))
        for yy, xx in zip(*np.nonzero(m)):
            under[yy, xx] = _roof(GX0 - 0.5, Z[yy, xx])[0] - BARGE_T - Y[yy, xx]
        base = EAVE + HG - _sag(GX0, HG)
        names[m] = 'paper3'
        stain = m & (WG.noise2(Z / 5.0, Y / 3.0, 5.0) < 0.3)
        names[stain] = 'paper2'
        drip = m & (np.mod(np.floor(Z), 9) == 4) & (under < sf(7)) & (under > 1.0)
        names[drip] = 'paper2'
        # the fallen patch: lath strips with dark gaps, a lit plaster edge below, a shadowed edge above
        pz, py_ = RIDGE_Z + sf(6), base + sf(7)
        pd = np.hypot((Z - pz) / sf(4.6), (Y - py_) / sf(2.8)) + (WG.noise2(Z / 2.0, Y / 2.0, 8.0) - 0.5) * 0.45
        lath = m & (pd < 1.0)
        names[lath] = np.where(np.mod(np.floor(Y), 2) == 0, 'wood2', 'wood0')[lath]
        names[lath & (np.mod(np.floor(Y), 2) == 0) & (np.mod(np.floor(Z / 2) + np.floor(Y / 2), 7) == 0)] = 'wood3'
        edge_hi = m & (pd >= 1.0) & (pd < 1.18) & (Y < py_)
        edge_lo = m & (pd >= 1.0) & (pd < 1.18) & (Y >= py_)
        names[edge_hi] = 'paper4'
        names[edge_lo] = 'paper1'
        # cracks running from the patch
        cr = m & (np.abs((Y - py_) - 0.55 * (Z - pz - sf(6))) < 0.5) & (Z > pz + sf(5)) & (Z < pz + sf(12))
        names[cr] = 'paper1'
        cr2 = m & (np.abs((Y - py_ - sf(3)) + 0.9 * (Z - pz + sf(7))) < 0.5) & (Z < pz - sf(5)) & (Z > pz - sf(11))
        names[cr2] = 'paper1'
        names[m & (under < 1.6)] = 'paper1'
        names[m & (under < 0.7)] = 'wood0'
        names[m & (Y < base + 1.5)] = 'wood1'
        names[m & (Y >= base + 1.5) & (Y < base + 2.6)] = 'wood3'
        names[m & (Y >= base + 2.6) & (Y < base + 3.4)] = 'wood1'
        kp = m & (np.abs(Z - RIDGE_Z) < 1.7) & (Y >= base + 2.6)
        names[kp] = 'wood2'
        names[kp & (Z < RIDGE_Z - 0.6)] = 'wood3'
        names[kp & (Z > RIDGE_Z + 0.9)] = 'wood1'
        apex = m & (np.abs(Z - RIDGE_Z) < sf(2.6)) & (under < sf(4.0)) & (under >= 0.7)
        names[apex] = 'gold2'
        names[apex & (Z < RIDGE_Z - sf(0.4))] = 'gold3'
        names[apex & (np.abs(Z - RIDGE_Z) > sf(1.8))] = 'gold1'
    # the ridge: stacked noshi tiles under a green copper cap; onigawara at the ends
    m = (f == F_RIDGE) | (f == F_RIDGE_END)
    if m.any():
        rt = np.zeros((h, w))
        for yy, xx in zip(*np.nonzero(m)):
            rt[yy, xx] = _ridge_top(X[yy, xx])
        t = rt - Y
        end = m & (np.minimum(X - (GX0 - BARGE - 1), (GX1 + BARGE + 1) - X) < ONI_E)
        nl = np.floor((t - 2.0) / 1.25).astype(int)
        names[m] = np.where(nl % 2 == 0, 'fgrey3', 'fgrey1')[m]
        names[m & (t >= 2.0 + 1.25 * 4 * S)] = 'fgrey0'
        names[m & (t < 2.0)] = 'teal2'
        names[m & (t < 0.9)] = 'teal3'
        names[m & (t >= 2.0) & (t < 2.6)] = 'teal1'
        # a stretch of the cap has rotted through: the noshi show, darker, under a broken lip
        gone = m & (X > sf(70)) & (X < sf(78)) & (t < 2.6)
        names[gone & (t < 1.2)] = 'fgrey2'
        names[gone & (t >= 1.2)] = 'fgrey1'
        names[gone & (t >= 1.2) & (np.mod(X, 3.0) < 1.0)] = 'fgrey0'
        names[m & (np.abs(X - sf(70)) < 0.6) & (t < 2.6)] = 'teal3'
        names[end & (t >= 2.0)] = 'fgrey2'
        names[end & (t >= 2.0) & (np.mod(t, 3.0) < 0.9)] = 'fgrey3'
        names[m & (f == F_RIDGE_END)] = 'teal1'
    names[f == F_RIDGE_TOP] = 'teal3'
    m = f == F_HIPR
    if m.any():
        dF, dB, dL, dR = Z - EZ0, EZ1 - Z, X - EX0, EX1 - X
        g = np.minimum(dF, dB) - np.minimum(dL, dR)
        names[m] = 'teal2'
        names[m & (g > 0.35)] = 'teal3'
        names[m & (np.abs(g) <= 0.35)] = 'teal3'
        names[m & (g < -0.9)] = 'teal1'
    # the chimney
    for face in (F_CHIM, F_CHIM_L, F_CHIM_TOP):
        m = f == face
        if not m.any():
            continue
        if face == F_CHIM_TOP:
            names[m] = 'stone3'
            hole = m & (np.abs(X - (CHIM[0] + CHIM[1]) / 2) < sf(3)) & (np.abs(Z - (CHIM[2] + CHIM[3]) / 2) < sf(2.5))
            names[hole] = 'ink'
            continue
        tex = CHIM_TEX[0] if face == F_CHIM else CHIM_TEX[1]
        u = (X - CHIM[0]) if face == F_CHIM else (CHIM[3] - Z) / 2.0
        v = CHIM[4] + 2 - Y
        ui = np.clip(np.floor(u).astype(int), 0, tex.w - 1)
        vi = np.clip(np.floor(v).astype(int), 0, tex.h - 1)
        ys, xs = np.nonzero(m)
        for yy, xx in zip(ys, xs):
            out[yy, xx, :3] = tex.a[vi[yy, xx], ui[yy, xx], :3]
            out[yy, xx, 3] = 255
    for nm in set(names[names != ''].tolist()):
        mm = names == nm
        out[mm, :3] = PAL[nm]
        out[mm, 3] = 255
    return out


def GZ0f():
    return EZ0 + (GX0 - EX0)


def stone(cv, rng, x, y, w, h, ramp=None, tone=None):
    if w >= 4 and h >= 4:
        CT._rock(cv, rng, x, y, w, h, ramp or CT.STONE)
        return
    ramp = ramp or CT.STONE
    t = rng.choice((0, 1, 1)) if tone is None else tone
    for yy in range(h):
        for xx in range(w):
            corner = (xx in (0, w - 1)) and (yy in (0, h - 1)) and w > 2 and h > 2
            if corner:
                continue
            i = t + 1
            if yy == 0 or xx == 0:
                i += 1
            if yy == h - 1 or xx == w - 1:
                i -= 1
            cv.px(x + xx, y + yy, ramp[max(0, min(len(ramp) - 1, i))])


def chimney_textures(rng):
    """Front and side faces of the furnace chimney, rock by rock; mortar washed out of some joints,
    soot down from the flue, a crack, moss at the foot."""
    cx0, cx1, cz0, cz1, top = CHIM
    hgt = int(top + 2 - EAVE)
    out = []
    for wdt, ramp_lift in ((cx1 - cx0 + 1, 0), ((cz1 - cz0) // 2 + 1, 1)):
        cv = Canvas(int(wdt), hgt)
        cv.rect(0, 0, cv.w, cv.h, 'stone0')
        y = 2
        while y < hgt:
            rh = rng.randint(3, 5)
            x = -rng.randint(0, 3)
            while x < cv.w:
                sw = rng.randint(4, 7) if ramp_lift == 0 else rng.randint(2, 4)
                ramp = CT.WARM_STONE if rng.random() < 0.15 else CT.STONE
                if ramp_lift:
                    ramp = ramp[1:] + ramp[-1:]
                stone(cv, rng, x, y, sw - 1, rh - 1, ramp)
                x += sw
            y += rh
        cv.rect(0, 0, cv.w, 2, 'stone2' if ramp_lift == 0 else 'stone3')
        cv.hline(0, cv.w - 1, 0, 'stone4')
        cv.hline(0, cv.w - 1, 2, 'stone0')
        for yy in range(3, 12):                                         # soot from the flue
            for xx in range(cv.w):
                if (yy - 3) < 4 + 3 * math.sin(xx * 0.9 + ramp_lift):
                    cv.shift(xx, yy, -1)
        if ramp_lift == 0:                                              # a crack down the face
            x = cv.w // 2 + 1
            for yy in range(8, 20):
                cv.px(x, yy, 'ink')
                if yy % 4 == 0:
                    x += 1
        out.append(cv)
    return out


CHIM_TEX = chimney_textures(random.Random(5))

# ---------------------------------------------------------------- sunlight
SUN = np.array([-0.75, 0.85, -1.0])
SUN = SUN / np.linalg.norm(SUN)
VPOSTS = ((float(VX0), float(VX0 + 5), float(VZ0 + 1), float(VZ0 + 5)),
          (float(BX1 + 1), float(BX1 + 6), float(VZ0 + 1), float(VZ0 + 5)))
BODY_UP = sf(14.0)
SHADOW_T, SHADOW_Y = sf(160.0), sf(140.0)
# timbers that cast shadows too: x0, x1, y0, y1, z0, z1 (filled in below)
BOXES = np.zeros((0, 6))


def _timbers():
    """The boxes of the structure (as drawn by structure()): x0, x1, y0, y1, z0, z1, kind."""
    bx = []
    for (a, b) in POSTS_FRONT:
        z0, z1 = (-2, 4) if (a < 0 or b > BX1) else (-3, 1)
        bx.append((a, b, FLOOR, HEAD[0], z0, z1, 'post'))
    bx.append((-6, -2, HEAD[0], HEAD[1], -2, BZ1, 'sbeam'))
    bx.append((-4, BX1 + 3, HEAD[0], HEAD[1], -7, -2, 'beam'))
    bx.append((DOOR[0] - 1, DOOR[1] + 1, DOOR_TOP, DOOR_TOP + 4, -4, 0, 'lintel'))
    bx.append((WIN[0] - 3, WIN[1] + 3, WIN[3], WIN[3] + 3, -3, 0, 'whead'))
    bx.append((WIN[0] - 3, WIN[0], WIN[2], WIN[3], -3, 0, 'wpost'))
    bx.append((WIN[1], WIN[1] + 3, WIN[2], WIN[3], -3, 0, 'wpost'))
    bx.append((WIN[0] - 3, WIN[1] + 3, WIN[2], WIN[2] + 2, -3, 0, 'whead'))
    bx.append((WIN[0] - si(4), WIN[1] + si(4), WIN[2] - 3, WIN[2], -7, 0, 'sill'))
    return bx


TIMBERS = _timbers()
BOXES = np.array([t[:6] for t in TIMBERS], float)
STEP_BOX = (DOOR[0] - 4, DOOR[1] + 4, 0.0, float(si(6)), float(VZ0 - 10), float(VZ0))


@njit(**_JIT)
def _solid_all(x, y, z):
    if _inside(x, y, z) != 0:
        return True
    if BX0 <= x <= BX1 and BZ0 <= z <= BZ1 and 0.0 <= y <= WALL_TOP + BODY_UP:
        return True
    if VX0 <= x <= VX1 and VZ0 <= z <= 0.0 and FLOOR - VT <= y <= FLOOR:
        return True
    for (a, b, c, d) in VPOSTS:
        if a <= x <= b and c <= z <= d and FLOOR <= y <= EAVE:
            return True
    for i in range(BOXES.shape[0]):
        if BOXES[i, 0] <= x <= BOXES[i, 1] and BOXES[i, 2] <= y <= BOXES[i, 3] and BOXES[i, 4] <= z <= BOXES[i, 5]:
            return True
    sx0, sx1, sy0, sy1, sz0, sz1 = STEP_BOX
    if sx0 <= x <= sx1 and sy0 <= y <= sy1 and sz0 <= z <= sz1:
        return True
    return False


@njit(**_JIT)
def _shadowed(pts, lx, ly, lz):
    n = pts.shape[0]
    out = np.zeros(n, np.bool_)
    for i in range(n):
        x, y, z = pts[i, 0], pts[i, 1], pts[i, 2]
        t = 0.7
        while t < SHADOW_T:
            yy = y + ly * t
            if yy > SHADOW_Y:
                break
            if _solid_all(x + lx * t, yy, z + lz * t):
                out[i] = True
                break
            t += 0.5
    return out


def shadowed(pts, sun=None):
    sun = SUN if sun is None else sun
    pts = np.ascontiguousarray(np.asarray(pts, float).reshape(-1, 3))
    return _shadowed(pts, sun[0], sun[1], sun[2])


GROUND_SUN = np.array([-0.55, 1.5, -0.45])
GROUND_SUN = GROUND_SUN / np.linalg.norm(GROUND_SUN)


# ---------------------------------------------------------------- the structure's timbers
def post_tex(w, h, seed):
    """A square post's front face: bevelled edges, grain, a split, a rusted nail or two, damp at its
    foot."""
    cv = wood_tex(w, h, 'wood2', 'v', seed, contrast=0.9)
    rng = random.Random(int(seed * 100))
    if w >= 4:
        x = rng.randint(1, w - 2)
        y0 = rng.randint(h // 5, h // 2)
        for y in range(y0, y0 + rng.randint(8, 16)):            # a dry split along the grain
            if y < h - 1:
                cv.px(x, y, 'wood0')
                if y % 5 == 0:
                    x = max(1, min(w - 2, x + rng.choice((-1, 1))))
        cv.px(x + 1 if x + 1 < w - 1 else x - 1, y0, 'wood3')
    for y in range(h - 6, h):                                    # the foot: damp, darker
        for x in range(w):
            if y > h - 4 or (x + y) % 2 == 0:
                cv.shift(x, y, -1)
    return cv


def structure(dst, gb, rng):
    """The timbers, back to front, as boxes."""
    for (x0, x1, y0, y1, z0, z1, kind) in TIMBERS:
        seed = x0 * 0.31 + y0 * 0.17
        w, h = x1 - x0, y1 - y0
        if kind == 'post':
            front = post_tex(w, h, seed)
            left = wood_tex((z1 - z0) / 2, h, 'wood3', 'v', seed + 1, contrast=0.7, bev=False)
            box(dst, x0, x1, y0, y1, z0, z1, front, left, None, gb)
        elif kind in ('beam', 'sbeam'):
            front = wood_tex(w, h, 'wood2', 'h', seed, contrast=1.0)
            for x in range(3, w - 3, rng.randint(26, 38)):           # old dents and a nail line
                cv_ = front
                cv_.px(x, h // 2, 'wood0')
                cv_.px(x + 1, h // 2, 'stone3')
            if kind == 'beam':
                for (cx, cw) in ((si(30), 6), (si(88), 9)):          # chips out of the beam's lower edge
                    chip(front, cx, h - 3, cw, 3, rng, under='wood3', under_dark='wood0', n=2, rmin=0.8,
                         rmax=1.4, elong=0.5)
            left = wood_tex(max(1, (z1 - z0) / 2), h, 'wood3', 'h', seed + 2, contrast=0.6)
            top = wood_tex(w, max(1, (z1 - z0) / 4), 'wood4', 'h', seed + 3, contrast=0.5, bev=False)
            if kind == 'sbeam':
                box(dst, x0, x1, y0, y1, z0, z1, Canvas(1, 1, 'wood1'), left, top, gb)
            else:
                box(dst, x0, x1, y0, y1, z0, z1, front, left, top, gb)
        elif kind == 'lintel':
            front = wood_tex(w, h, 'wood2', 'h', seed, contrast=0.9)
            box(dst, x0, x1, y0, y1, z0, z1, front, 'wood3', 'wood4', gb)
        elif kind in ('whead', 'wpost'):
            front = Canvas(w, h, 'red1')
            WG.grain_pass(front, 0, 0, w, h, 'h' if kind == 'whead' else 'v', seed=seed, board=max(2, min(w, h)),
                          contrast=0.5, ramps=('red',))
            bevel(front, lit=2, dark=-1)
            left = Canvas(max(1, int(round((z1 - z0) / 2))), h, 'red3')
            box(dst, x0, x1, y0, y1, z0, z1, front, left, 'red3', gb)
        elif kind == 'sill':
            front = wood_tex(w, h, 'wood2', 'h', seed, contrast=0.9)
            top = wood_tex(w, max(1, (z1 - z0) / 4), 'wood4', 'h', seed + 1, contrast=0.6, bev=False)
            for x in range(4, w - 4, 11):                            # rings left by cups set down on it
                top.px(x, 0, 'wood3')
            box(dst, x0, x1, y0, y1, z0, z1, front, 'wood4', top, gb)


# ---------------------------------------------------------------- the veranda and the footings
def veranda_top(rng):
    """The engawa's boards: grey and weathered, texels 4 units deep (one screen row). A replaced board,
    a split one, the path worn pale in front of the door, nail heads over the joists."""
    w = VX1 - VX0
    nr = -VZ0 // 4
    cv = Canvas(w, nr)
    for row in range(nr):
        cv.hline(0, w - 1, row, 'stone3' if row % 2 == 0 else 'stone2')
    WG.grain_pass(cv, 0, 0, w, nr, 'h', seed=4.0, board=2, contrast=0.6, ramps=('stone',))
    for k, row in enumerate(range(0, nr, 2)):
        cv.hline(0, w - 1, row, 'stone3')
        if row + 1 < nr:
            cv.hline(0, w - 1, row + 1, 'stone2')
        x = rng.randint(4, 30)
        while x < w:
            cv.vline(x, row, min(nr - 1, row + 1), 'stone0')
            cv.px(x + 1, row, 'stone4')
            x += rng.randint(26, 44)
    for jx in range(si(6), w, si(14)):                       # nail heads over the joists
        for row in range(0, nr, 2):
            cv.px(jx, row, 'stone1')
    # a replacement board (warmer, newer wood) and a split board
    rx = si(70)
    for row in (2, 3):
        for x in range(rx, rx + si(22)):
            cv.px(x, row, 'wood3' if row == 2 else 'wood2')
    cv.vline(rx, 2, 3, 'stone0'); cv.vline(rx + si(22), 2, 3, 'stone0')
    for x in range(si(95), si(105)):
        cv.px(x, 4 + (x // 5) % 2, 'stone0')
    # worn pale in front of the door, and where people sit on the edge
    dx0, dx1 = DOOR[0] - VX0 - si(1), DOOR[1] - VX0 + si(2)
    for row in range(nr):
        for xx in range(dx0 + (nr - row), dx1 - (nr - row) // 2):
            p = cv.get(xx, row)
            if p[3] and p[:3] != PAL['stone0']:
                cv.px(xx, row, 'stone4' if row % 2 == 0 else 'stone3')
    for xx in range(si(60), si(100)):
        if cv.get(xx, nr - 1)[:3] == PAL['stone2']:
            cv.px(xx, nr - 1, 'stone3')
    return cv


def veranda_front(rng):
    """The engawa's front: a lit nosing, the board ends, and the dark under the floor with the joist
    ends and footings faint in it."""
    w = VX1 - VX0
    cv = Canvas(w, FLOOR)
    cv.hline(0, w - 1, 0, 'stone4')
    cv.hline(0, w - 1, 1, 'stone3')
    for row in range(2, VT):
        cv.hline(0, w - 1, row, 'stone2')
    WG.grain_pass(cv, 0, 1, w, VT, 'h', seed=9.0, board=VT - 1, contrast=0.7, ramps=('stone',))
    cv.hline(0, w - 1, VT - 1, 'stone1')
    x = 0
    while x < w:                                              # chips out of the nosing
        x += rng.randint(18, 40)
        if x < w - 3:
            cv.px(x, 0, 'stone2'); cv.px(x + 1, 0, 'stone2'); cv.px(x + 1, 1, 'stone1')
    cv.rect(0, VT, w, FLOOR - VT, 'ink')
    cv.hline(0, w - 1, VT, 'ink')
    for row in range(VT + 1, VT + 3):
        cv.hline(0, w - 1, row, 'wood0')
    for x in range(si(6), w - 4, si(26)):                     # joist ends and footings in the dark
        cv.rect(x, VT + 1, 3, 3, 'wood1')
        cv.px(x, VT + 1, 'wood2')
        cv.rect(x - 1, FLOOR - 4, 5, 3, 'stone1')
        cv.hline(x - 1, x + 2, FLOOR - 4, 'stone2')
    return cv


def side_foundation(rng):
    w = (BZ1 - BZ0) // 2
    cv = Canvas(w, FLOOR)
    cv.rect(0, 0, w, FLOOR, 'wood0')
    cv.rect(0, 2, w, FLOOR - 2, 'ink')
    cv.hline(0, w - 1, 0, 'wood2')
    cv.hline(0, w - 1, 1, 'wood1')
    for x in range(3, w, 11):
        cv.rect(x, FLOOR - 4, 4, 3, 'stone1')
        cv.hline(x, x + 3, FLOOR - 4, 'stone2')
    return cv


def step_box(dst, gb, rng):
    """The wooden step at the door, its top dished and worn pale by feet, its corners knocked off."""
    x0, x1, y0, y1, z0, z1 = STEP_BOX
    w, h = int(x1 - x0), int(y1 - y0)
    G = ('stone',)
    front = wood_tex(w, h, 'stone2', 'h', 3.3, contrast=0.8, ramps=G)
    front.hline(0, w - 1, 0, 'stone3')
    front.hline(0, w - 1, h // 2, 'stone1')                    # two boards, one over the other
    front.hline(0, w - 1, h // 2 + 1, 'stone3')
    front.hline(0, w - 1, h - 1, 'stone0')
    front.px(0, 0, 'stone2'); front.px(w - 1, 0, 'stone1')
    for y in range(h - 3, h - 1):                              # damp and grime at the foot
        for x in range(w):
            if (x // 2 + y) % 3 == 0 or y == h - 2:
                front.shift(x, y, -1)
    for x in (3, w - 5):                                       # nail heads
        front.px(x, 2, 'stone0'); front.px(x, h // 2 + 2, 'stone0')
    nr = max(2, int(round((z1 - z0) / 4)))
    top = wood_tex(w, nr, 'stone3', 'h', 3.9, contrast=0.6, bev=False, ramps=G)
    for row in range(nr):
        for x in range(w):
            c = abs(x - w / 2) / (w / 2)
            if c < 0.6 - 0.1 * row:
                top.px(x, row, 'stone4')                       # worn pale and smooth by feet
    top.hline(0, w - 1, nr - 1, 'stone4')
    top.px(2, nr - 1, 'stone2'); top.px(w - 3, nr - 1, 'stone2')
    left = wood_tex((z1 - z0) / 2, h, 'stone3', 'h', 4.4, contrast=0.6, ramps=G)
    box(dst, x0, x1, y0, y1, z0, z1, front, left, top, gb)


# ---------------------------------------------------------------- firewood against the sunny side wall
WOOD_X0, WOOD_X1 = -sf(11.5), -1.0
WOOD_Z0, WOOD_Z1 = sf(9.0), sf(27.0)


def firewood(cv, rng):
    """Split logs stacked against the side wall: bark sides running back along the wall, the cut
    ends facing out with pale end grain, rings, a check; an old board laid on top with a stone."""
    logs = []
    y = 0.0
    row = 0
    xs = np.linspace(WOOD_X0 + 3.2, WOOD_X1 - 3.0, 3)
    while y < sf(13):
        r_ = rng.uniform(2.7, 3.4)
        n = 3 if row % 2 == 0 else 2
        for i in range(n):
            cx = (xs[i] if n == 3 else (xs[i] + xs[i + 1]) / 2) + rng.uniform(-0.4, 0.4)
            rr = rng.uniform(2.6, 3.5)
            dz = rng.uniform(-1.5, 2.0)
            logs.append((cx, y + rr, rr, WOOD_Z0 + dz, rng.random()))
        y += 2 * r_ - 1.0
        row += 1
    top_y = y
    # sweep every log from its back end to its cut end, nearest last
    steps = np.arange(WOOD_Z1, WOOD_Z0 - 2.5, -0.5)
    for zz in steps:
        for (cx, cy, rr, zf, sd) in logs:
            if zz < zf:
                continue
            sx, sy = P(cx, cy, zz)
            for yy in range(int(sy - rr) - 1, int(sy + rr) + 2):
                for xx in range(int(sx - rr) - 1, int(sx + rr) + 2):
                    u, v = (xx + 0.5 - sx) / rr, (yy + 0.5 - sy) / rr
                    if u * u + v * v > 1.0:
                        continue
                    lit = -0.7 * u - 0.7 * v
                    ang = math.atan2(v, u)
                    fis = math.sin(ang * 7 + sd * 9) > 0.55          # bark fissures run along the log
                    c = 'wood3' if lit > 0.5 else ('wood2' if lit > -0.25 else ('wood1' if lit > -0.7 else 'wood0'))
                    if fis:
                        c = stepc(c, -1)
                    cv.px(xx, yy, c)
    for (cx, cy, rr, zf, sd) in sorted(logs, key=lambda l: -l[3]):      # the cut ends
        sx, sy = P(cx, cy, zf)
        crack_a = sd * 6.0
        for yy in range(int(sy - rr) - 1, int(sy + rr) + 2):
            for xx in range(int(sx - rr) - 1, int(sx + rr) + 2):
                u, v = (xx + 0.5 - sx) / rr, (yy + 0.5 - sy) / rr
                d = math.hypot(u, v)
                if d > 1.0:
                    continue
                if d > 0.78:
                    c = 'wood1' if (u + v) > -0.4 else 'wood2'           # bark rim
                elif d > 0.6:
                    c = 'hinoki4' if (u + v) < 0 else 'hinoki3'           # pale sapwood
                elif abs(d - 0.35) < 0.12:
                    c = 'hinoki2'                                        # a growth ring
                else:
                    c = 'hinoki3'
                if d < 0.15:
                    c = 'hinoki1'
                a = math.atan2(v, u)
                if d < 0.75 and abs(((a - crack_a + math.pi) % (2 * math.pi)) - math.pi) < 0.22:
                    c = 'wood0'                                          # the check
                if sd > 0.8 and d <= 0.78:
                    c = {'hinoki4': 'paper3', 'hinoki3': 'paper2', 'hinoki2': 'paper1', 'hinoki1': 'paper1'}.get(c, c)
                cv.px(xx, yy, c)
    # an old board laid over the pile, mossy, a stone to hold it down
    bx0, bx1 = WOOD_X0 - 1.5, WOOD_X1 + 0.5
    by = top_y + 1.5
    t = Canvas(int(bx1 - bx0), max(1, int((WOOD_Z1 - WOOD_Z0 + 3) / 4)), 'wood3')
    WG.grain_pass(t, 0, 0, t.w, t.h, 'v', seed=2.2, board=t.w, contrast=0.7)
    for row in range(t.h):
        if row % 3 == 1:
            t.px(t.w // 2, row, 'wood1')
    fr = wood_tex(bx1 - bx0, 2, 'wood2', 'h', 1.1)
    lf = Canvas(max(1, int((WOOD_Z1 - WOOD_Z0 + 3) / 2)), 2, 'wood3')
    lf.hline(0, lf.w - 1, 1, 'wood2')
    box(cv, bx0, bx1, by - 2, by, WOOD_Z0 - 2.5, WOOD_Z1, fr, lf, t)
    MOSS.clump(cv, rng, _sx(bx0, WOOD_Z1 - 8), _sy(by, WOOD_Z1 - 8) + 1, 8, 3, 'ledge', spores=0.0)
    sx, sy = P((bx0 + bx1) / 2, by, WOOD_Z0 + sf(10))
    stone(cv, rng, int(sx) - 4, int(sy) - 4, 8, 5)


# ---------------------------------------------------------------- putting it together
MARCH_BOX = T(120, 90) + T(360, 200)


def build_static(seed=11):
    """Everything that does not move, with every surface shaded by the sun tracer."""
    rng = random.Random(seed)
    cv = Canvas(W, H)
    gb = new_gbuf()
    POS, KIND = gb
    warp(cv, side_foundation(rng), (0, FLOOR, BZ1), (0, 0, -2), (0, -1, 0), gb, 2)
    warp(cv, side_wall(rng), (BX0, WALL_TOP, BZ1), (0, 0, -2), (0, -1, 0), gb, 1)
    fw, fkind = front_wall(rng)
    warp(cv, fw, (BX0, WALL_TOP, 0), (1, 0, 0), (0, -1, 0), gb, fkind)
    structure(cv, gb, rng)
    warp(cv, veranda_front(rng), (VX0, FLOOR, VZ0), (1, 0, 0), (0, -1, 0), gb, 2)
    warp(cv, veranda_top(rng), (VX0, FLOOR, 0), (1, 0, 0), (0, 0, -4), gb, 1)
    for i, (a, b, c, d) in enumerate(VPOSTS):
        front = post_tex(int(b - a), int(EAVE - FLOOR), 21.0 + i)
        left = wood_tex((d - c) / 2, EAVE - FLOOR, 'wood3', 'v', 22.0 + i, contrast=0.6, bev=False)
        box(cv, a, b, FLOOR, EAVE, c, d, front, left, None, gb)
    step_box(cv, gb, rng)
    # sun and shade: one tracer for every surface; under the eave it is deep
    sel = (KIND == 1) | (KIND == 3)
    ys, xs = np.nonzero(sel)
    pts = POS[ys, xs]
    sh = shadowed(pts)
    m = np.zeros((H, W), bool)
    m[ys[sh], xs[sh]] = True
    shift_arr(cv.a, m, -1)
    # ambient occlusion: the top of the walls right under the eaves, the wall's foot behind the veranda
    y_ = POS[..., 1]
    z_ = POS[..., 2]
    ao = sel & (y_ > WALL_TOP - sf(5)) & (z_ > -1.0)
    shift_arr(cv.a, ao, -1, floor=1)
    ao2 = sel & (y_ > WALL_TOP - sf(2)) & (z_ > -1.0)
    shift_arr(cv.a, ao2, -1, floor=1)
    moon_window(cv)
    firewood(cv, rng)
    wall_mask = (KIND == 3)
    # the roof
    s, f, p = march(MARCH_BOX)
    roof = shade_roof(s, f, p, rng)
    x0, y0, x1, y1 = MARCH_BOX
    reg = cv.a[y0:y1, x0:x1]
    mm = roof[..., 3] > 0
    reg[mm] = roof[mm]
    wall_mask &= cv.a[..., 3] > 0
    wall_mask[y0:y1, x0:x1] &= ~mm
    return cv, wall_mask


# ---------------------------------------------------------------- the gutter, its chain and the barrel
GUT_X0, GUT_X1 = sf(-2.0), sf(119.0)
GUT_Z = EZ0 - 2.0
GUT_HANG = [sf(-1), sf(22), sf(46), sf(70), sf(94), sf(118)]
GUT_BROKEN = 3                    # the hanger at GUT_HANG[3] has given way


def gutter_y(x):
    """The gutter's top (world y) at x: hung under the tile ends, sagging between its hangers and
    drooping where a hanger has given way."""
    top = _roof(float(x), float(EZ0))[0] - 2.4
    hs = GUT_HANG
    for i in range(len(hs) - 1):
        if hs[i] <= x <= hs[i + 1]:
            t = (x - hs[i]) / (hs[i + 1] - hs[i])
            sag = 1.2 * math.sin(math.pi * t)
            if i + 1 == GUT_BROKEN:
                sag += 9.0 * t ** 1.8
            if i == GUT_BROKEN:
                sag += 9.0 * (1 - t) ** 1.8
            return top - sag
    return top


def gutter(cv, rng):
    """A half-round copper gutter gone to verdigris: the dark inside showing over its lit front lip,
    the hangers, leaves and moss choking it where it droops, a funnel at the end."""
    xs = np.arange(GUT_X0, GUT_X1 + 0.5, 0.5)
    cols = {}
    for x in xs:
        y = gutter_y(x)
        sx, sy = _sx(x, GUT_Z), _sy(y, GUT_Z)
        cols[sx] = sy
    lowest = max(cols.items(), key=lambda kv: kv[1])
    for sx, sy in cols.items():
        cv.px(sx, sy - 1, 'ink')                             # the inside of the gutter, seen from above
        cv.px(sx, sy, 'teal3')
        cv.px(sx, sy + 1, 'teal2')
        cv.px(sx, sy + 2, 'teal1')
        cv.px(sx, sy + 3, 'teal0')
        if (sx * 7) % 13 == 0:
            cv.px(sx, sy + 1, 'teal1')
        if (sx * 5) % 17 == 1:                               # verdigris runs and a rusty seam
            cv.px(sx, sy + 2, 'copper1')
    for sx in sorted(cols)[::23]:
        cv.px(sx, cols[sx], 'teal1')
        cv.px(sx, cols[sx] + 1, 'teal0')                     # seams between the lengths
    for i, hx in enumerate(GUT_HANG):                        # hangers: thin iron straps to the fascia
        sx = _sx(hx, GUT_Z)
        if sx not in cols:
            continue
        top = _sy(_roof(float(hx), float(EZ0))[0] - 2.3, EZ0)
        if i == GUT_BROKEN:
            cv.px(sx, top, 'stone1'); cv.px(sx, top + 1, 'copper1')        # its snapped stub
            cv.px(sx + 1, cols[sx] - 2, 'copper1')
            continue
        for y in range(top, cols[sx]):
            cv.px(sx, y, 'stone2')
            cv.px(sx + 1, y, 'stone0')
        cv.px(sx, cols[sx], 'stone3')
    # leaves and moss choking the low point
    lx, ly = lowest
    for dx in range(-7, 8):
        if lx + dx in cols:
            h_ = int(2.2 - abs(dx) * 0.3)
            for k in range(max(0, h_)):
                cv.px(lx + dx, cols[lx + dx] - 1 - k, 'leaf2' if (dx + k) % 3 else 'leaf3')
            if abs(dx) < 3:
                cv.px(lx + dx, cols[lx + dx] - 1 - max(0, h_), 'leaf4' if dx < 0 else 'leaf3')
    for (dx, c) in ((-4, 'copper2'), (2, 'gold2'), (5, 'copper3')):   # a few dead leaves
        if lx + dx in cols:
            cv.px(lx + dx, cols[lx + dx] - 1, c)
    # the funnel at the right end
    ex = max(cols)
    ey = cols[ex]
    for k, wdt in enumerate((4, 3, 2)):
        for d in range(-wdt + 1, wdt):
            cv.px(ex - 1 + d, ey + 3 + k, 'teal2' if d < 0 else 'teal1')
        cv.px(ex - 1 - wdt + 1, ey + 3 + k, 'teal3')
    return ex - 1, ey + 6


def rain_chain(cv, f, top, bottom_y):
    """The kusari-doi: copper links gone green, from the gutter's funnel down into the barrel, an
    oval link seen flat then one seen edge-on, swinging a little in the wind."""
    x0, y0 = top
    s = sway(x0, f, amp=0.6, lag=2.0) * S
    n = bottom_y - y0
    for k in range(0, n):
        t = k / max(1, n)
        x = x0 + int(round(s * t * (1 - t) * 2.2))
        ph = k % 4
        if ph == 0:
            cv.px(x, y0 + k, 'teal3'); cv.px(x + 1, y0 + k, 'teal2')
        elif ph == 1:
            cv.px(x, y0 + k, 'teal2'); cv.px(x + 1, y0 + k, 'teal0')
        elif ph == 2:
            cv.px(x, y0 + k, 'teal2'); cv.px(x + 1, y0 + k, 'teal1')
        else:
            cv.px(x, y0 + k, 'copper2' if (k // 4) % 3 == 1 else 'teal1')


BARREL_Z = GUT_Z - 1.0
BARREL_X = GUT_X1 - 1.5 - A * (GUT_Z - BARREL_Z)


def barrel(rng):
    """The rain barrel: coopered staves shaded as a cylinder, two iron hoops gone to rust, a
    replaced pale stave, rain water inside with the sky in it and a leaf floating, moss at its foot."""
    rx, ry = 8.5, 3.0
    hgt = 19
    w, h = 21, hgt + 9
    cv = Canvas(w, h)
    cx, top = w / 2, 4
    for yy in range(top, top + hgt + 3):
        for xx in range(w):
            u = (xx + 0.5 - cx) / rx
            if abs(u) > 1.0:
                continue
            bot = top + hgt + ry * math.sqrt(max(0.0, 1 - u * u))
            if yy > bot:
                continue
            stave = int(math.floor((u + 1.0) * 4.5))
            lit = -u
            c = 'wood4' if lit > 0.5 else ('wood3' if lit > 0.05 else ('wood2' if lit > -0.5 else 'wood1'))
            if stave == 5:                                        # the replaced stave, paler and newer
                c = {'wood4': 'hinoki4', 'wood3': 'hinoki3', 'wood2': 'hinoki2', 'wood1': 'hinoki1'}[c]
            ue = (u + 1.0) * 4.5 - stave
            if ue < 0.12 and abs(u) < 0.95:
                c = stepc(c, -2)                                  # the joint between staves
            if yy > bot - 3:                                      # wet and dark at the foot
                c = stepc(c, -1)
            cv.px(xx, yy, c)
    for hy in (top + 5, top + hgt - 3):                            # the hoops
        for xx in range(w):
            u = (xx + 0.5 - cx) / rx
            if abs(u) > 1.0:
                continue
            yy = int(round(hy + ry * math.sqrt(max(0.0, 1 - u * u))))
            lit = -u
            c = 'stone3' if lit > 0.5 else ('stone2' if lit > -0.2 else 'stone1')
            if (xx * 3) % 7 == 2:
                c = 'copper1' if lit < 0.4 else 'copper2'
            cv.px(xx, yy, c)
            cv.px(xx, yy + 1, 'stone0' if lit < 0.5 else 'stone1')
    for k in range(5):                                            # a crack in a stave, weeping
        cv.px(int(cx + 4), top + 8 + k, 'wood0')
    cv.px(int(cx + 5), top + 13, 'water1')
    # the top: the rim lit at the back, the water inside
    for yy in range(top - 4, top + 4):
        for xx in range(w):
            u, v = (xx + 0.5 - cx) / rx, (yy + 0.5 - top) / ry
            d = u * u + v * v
            if d > 1.0:
                continue
            if d > 0.62:
                c = 'wood4' if v < 0 else 'wood3'
                if v < 0 and u > 0.4:
                    c = 'wood3'
            else:
                c = 'water0' if v < -0.2 else 'water1'
                if -0.5 < u < 0.1 and v > -0.1:
                    c = 'water2'
                if abs(u + 0.25) < 0.1 and v > 0:
                    c = 'sky3'                                    # the sky in the water
            cv.px(xx, yy, c)
    cv.px(int(cx + 2), top, 'leaf3'); cv.px(int(cx + 3), top, 'leaf2'); cv.px(int(cx + 3), top - 1, 'leaf3')
    out = Canvas(w, h)
    out.a = AP.selout(cv.a)
    MOSS.clump(out, rng, 2, top + hgt + 3, 6, 2, 'ledge', spores=0.0)
    MOSS.clump(out, rng, 11, top + hgt + 4, 6, 2, 'ledge', spores=0.0)
    return out


# ---------------------------------------------------------------- the things that move
LANTERNS = [(sf(15.0), sf(-8.0), 0.0), (sf(49.0), sf(-8.0), 2.0)]
FURIN = (sf(-9.0), sf(-17.0))
NOREN_W = si(6)
NOREN_PANELS = tuple(DOOR[0] + si(1) + p * (NOREN_W + si(1)) for p in range(3))
NOREN_LEN = si(15)


def noren(cv, f):
    """Indigo noren over the door: three panels on a rod, a white teacup crest. The gust lifts them,
    pushes them out and swings them apart. The right panel carries a paler square patch stitched on;
    the left has a torn corner; the hems are frayed and the cloth sun-faded at the top."""
    y0 = _sy(DOOR_TOP) + 1
    x0, x1 = _sx(DOOR[0]) - 1, _sx(DOOR[1])
    spr = Canvas(DOOR[1] - DOOR[0] + 20, NOREN_LEN + 11)
    ox, oy = x0 - 8, y0
    g = max(0.0, wind(x0 + 10, f) - 0.25)
    pw = NOREN_W
    crest = _noren_crest()
    for p, px0 in enumerate(NOREN_PANELS):
        sx0 = _sx(px0) - ox
        s = sway(_sx(px0 + pw // 2), f, amp=1.25, lag=1.0 + p * 1.6) * S
        spread = (p - 1) * g * 1.4 * S
        lift = int(round(max(0.0, s) * 0.9 + g * 1.5 * S))
        L_ = NOREN_LEN - lift - (1 if p == 1 else 0)
        for row in range(L_):
            t = row / max(1, L_ - 1)
            dx = (s + spread) * t * t * 1.5
            xx = sx0 + int(round(dx))
            bulge = s * 4 * t * (1 - t)
            for k in range(pw):
                c = 'indigo3' if k == 0 else ('indigo1' if k >= pw - 2 else 'indigo2')
                if bulge > 0.9 * S and 1 <= k < pw // 2 and 0.3 < t < 0.85:
                    c = 'indigo3'
                if bulge < -0.6 * S and pw // 2 <= k < pw - 1:
                    c = 'indigo0'
                if row < 3 and c == 'indigo2':
                    c = 'indigo3' if (k + row) % 3 else 'indigo2'     # sun-faded along the rod
                if p == 2 and 7 <= row <= 11 and 1 <= k <= pw - 3:  # the patch: newer cloth, stitched
                    c = 'indigo4' if (k == 1 or row == 7) else 'indigo3'
                    if row in (7, 11) and k % 2 == 1 or k in (1, pw - 3) and row % 2 == 0:
                        c = 'paper2'
                if row == 0:
                    c = 'indigo1' if k < pw - 1 else 'indigo0'
                if row == L_ - 1:
                    c = 'indigo1' if k < pw - 2 else 'indigo0'
                    if (k + p * 2) % 4 == 3:
                        continue
                if p == 0 and row >= L_ - 4 and k >= pw - 1 - (row - (L_ - 4)):
                    continue                                     # the torn corner
                spr.px(xx + k, row + 1, c)
            if row == L_ - 1:                                    # loose threads at the hem
                for k in range(1, pw - 1, 3):
                    spr.px(xx + k, row + 2, 'indigo1')
            cr = row - si(3)
            if p == 1 and 0 <= cr < len(crest):
                for k, ch in enumerate(crest[cr]):
                    if ch in '#+':
                        spr.px(xx + (pw - len(crest[cr])) // 2 + k, row + 1, 'paper4' if ch == '#' else 'paper3')
    out = Canvas(spr.w + 2, spr.h + 2)
    out.blit(spr, 1, 1)
    out.a = AP.selout(out.a)
    for xx in range(x0 - 1, x1 + 2):
        cv.px(xx, y0, 'wood3')
    cv.px(x0 - 2, y0, 'wood1'); cv.px(x1 + 2, y0, 'wood1')
    cv.blit(out, ox - 1, oy - 1)
    for xx in range(x0 - 1, x1 + 2):
        cv.px(xx, y0, 'wood3' if xx % 7 else 'wood4')
        cv.px(xx, y0 - 1, 'wood1')


def _noren_crest():
    n = max(5, NOREN_W - 1 - (NOREN_W % 2))
    c = (n - 1) / 2
    out = []
    for y in range(n):
        row = ''
        for x in range(n):
            d = math.hypot(x - c, y - c)
            ring = c - 0.65 <= d <= c + 0.45
            u, v = (x - c) / c, (y - c) / c
            leaf = abs(u + v) < 0.42 and abs(u - v) < 0.75 * (1 - abs(u + v) / 0.5) + 0.25
            leaf = leaf and d < c - 1.0
            row += ('#' if (x < c or y < c) else '+') if (ring or leaf) else '.'
        out.append(row)
    return out


def _lantern_rows():
    lw = 2 * si(3.5) - 1 if si(7) % 2 == 0 else si(7)
    lh = si(9)
    c = (lw - 1) / 2
    rows = []
    body0, body1 = 2, lh - 3
    for y in range(lh):
        if y in (0, lh - 1):
            rows.append('.' * 2 + 'k' * (lw - 4) + '.' * 2)
            continue
        if y in (1, lh - 2):
            rows.append('.' + 'g' + 'G' * (lw - 4) + 'g' + '.')
            continue
        t = (y - body0) / max(1, body1 - body0)
        half = c - (1 if (y in (body0, body1)) else 0)
        mid = abs(t - 0.5) < 0.3
        row = ''
        for x in range(lw):
            u = abs(x - c)
            if u > half + 0.01:
                row += '.'
            elif u > half - 0.99:
                row += 'd' if (mid and abs(t - 0.5) < 0.12) else 'r'
            elif u > half - 1.99:
                row += 'R'
            elif u < 0.5 and mid:
                row += 'H'
            elif u < 1.5 + 0.5 * (not mid):
                row += 'F'
            else:
                row += 'R'
        rows.append(row)
    ribs = [int(round(body0 + (body1 - body0) * k / 3)) for k in (1, 2)]
    return rows, ribs


LANTERN_ROWS, LANTERN_RIBS = _lantern_rows()


def _lantern_sprite(f, flick, torn=False):
    rows = LANTERN_ROWS
    hot = 'fire5' if flick else 'fire4'
    cmap = {'k': 'wood0', 'g': 'gold1', 'G': 'gold2', 'r': 'red2', 'R': 'red4', 'F': 'fire3', 'H': hot,
            'd': 'red1'}
    lw, lh = len(rows[0]), len(rows)
    spr = Canvas(lw + 2, lh + 5)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                spr.px(x + 1, y + 1, cmap[ch])
    for ry in LANTERN_RIBS:
        for x in range(2, lw):
            spr.shift(x, ry + 1, -1)
    if torn:                                                  # a split in the paper, mended with a strip
        for k in range(3):
            spr.px(2 + k, LANTERN_RIBS[0] + 2 + k, 'paper3' if k != 1 else 'paper2')
    return spr


def lanterns(cv, f):
    for i, (x, z, lag) in enumerate(LANTERNS):
        ax, ay = _sx(x, z), _sy(EAVE - EAVE_T + 1, EZ0)
        s = sway(ax, f, amp=1.2, lag=4.0 + lag) * S
        dx = int(round(s))
        flick = math.sin(2 * math.pi * (f * 7 / N + i * 0.37)) + 0.6 * math.sin(2 * math.pi * f * 17 / N) > -0.9
        top = ay + si(7)
        cx = ax + dx
        cv.line(ax, ay, cx, top - 1, 'wood1')
        spr = _lantern_sprite(f, flick, torn=(i == 1))
        o = Canvas(spr.w + 2, spr.h + 2)
        o.blit(spr, 1, 1)
        o.a = AP.selout(o.a)
        lw, lh = len(LANTERN_ROWS[0]), len(LANTERN_ROWS)
        cv.blit(o, cx - lw // 2 - 2, top - 2)
        tx = cx + int(round(sway(ax, f, amp=0.8, lag=6.0 + lag) * S - s * 0.6))
        nt = si(3)
        for k in range(nt):
            cv.px(cx + (tx - cx) * k // nt, top + lh + k, 'red1' if k < nt - 1 else 'gold2')


def lantern_glow(cv, f, wall_mask):
    for i, (x, z, lag) in enumerate(LANTERNS):
        ax, ay = _sx(x, z), _sy(EAVE - EAVE_T + 1, EZ0)
        s = sway(ax, f, amp=1.2, lag=4.0 + lag) * S
        cx, cy = ax + s, ay + si(12)
        y0, y1 = int(cy) - si(9), int(cy) + si(10)
        x0, x1 = int(cx) - si(8), int(cx) + si(9)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.hypot((xx + 0.5 - cx) / sf(7.0), (yy + 0.5 - cy) / sf(8.0))
        bay = np.array(BAYER4)[yy % 4, xx % 4] / 16
        m = (d < 0.7) | ((d < 1.0) & (bay < (1.0 - d) / 0.3))
        m &= wall_mask[y0:y1, x0:x1]
        full = np.zeros((H, W), bool)
        full[y0:y1, x0:x1] = m
        shift_arr(cv.a, full, 1, only=('red', 'wood', 'stone'))


def furin(cv, f):
    x, z = FURIN
    ax = _sx(x, z)
    ay = int(math.floor(SY0 - (EAVE - EAVE_T + _kick(float(x), float(EZ0))) - B * EZ0)) + 1
    w = wind(ax, f)
    s = sway(ax, f, amp=1.0, lag=1.0) * S
    bx = ax + int(round(s * 0.5))
    cv.line(ax, ay, bx, ay + si(2), 'paper1')
    by = ay + si(3)
    bh = _furin_bell(cv, bx, by)
    sx = bx + int(round(s * 0.8))
    cv.px(sx, by + bh, 'gold2')
    cv.px(sx, by + bh + 1, 'paper1')
    nj = si(6)
    for j in range(nj):
        t = (j + 1) / nj
        fl = 0.9 * w * math.sin(2 * math.pi * f * 6 / N + t * 2.2) * S
        xx = sx + int(round((s * 1.6 + fl) * t))
        wide = abs(math.sin(2 * math.pi * f * 4 / N + t * 1.7 + 0.5)) > 0.35 * w + 0.15
        cv.px(xx, by + bh + 2 + j, 'paper4' if j != si(2) else 'red2')
        cv.px(xx + 1, by + bh + 2 + j, 'paper2' if wide else 'paper3')


def _furin_bell(cv, bx, by):
    r = si(2)
    bh = si(3)
    cv.hline(bx - r + 1, bx + r - 1, by - 1, 'sky0')
    cv.px(bx - 1, by - 1, 'sky1'); cv.px(bx, by - 1, 'sky1')
    for dy in range(bh):
        half = min(r, int(round(r * math.sqrt((dy + 1.0) / bh) + 0.3)))
        for dx in range(-half, half + 1):
            u = dx / max(1, half)
            c = 'sky3' if u < -0.5 else ('sky2' if u < 0.1 else ('sky1' if u < 0.7 else 'sky0'))
            if dy == 0 and dx == 0:
                c = 'cloud3'
            if dy == bh - 1:
                c = 'sky0' if abs(u) > 0.7 else c
            cv.px(bx + dx, by + dy, c)
    cv.px(bx - r + 1, by + bh - 2, 'red3')
    cv.px(bx - r + 2, by + bh - 2, 'red2')
    cv.px(bx + 1, by + bh - 1, 'leaf3')
    return bh


SMOKE_TOP = (sum(CHIM[:2]) / 2, CHIM[4] + 2, sum(CHIM[2:4]) / 2)


def smoke(f):
    """A thin curl of smoke off the furnace chimney, quantised to three soft levels."""
    cx, cy = P(*SMOKE_TOP)
    f = f % N
    K, LIFE = 16, 64
    w, h = si(110), si(70)
    ox, oy = int(cx) - si(12), int(cy) - h + si(4)
    yy, xx = np.mgrid[0:h, 0:w]
    D = np.zeros((h, w))
    for j in range(-K, K):
        b = j * N / K
        age = f - b
        if not (0 <= age < LIFE):
            continue
        a = age / LIFE
        drift = 0.0
        for i in range(int(age)):
            drift += 0.1 + 0.85 * wind(cx + drift, f - i)
        y = cy - a * sf(52) - sf(2)
        ph = 2 * math.pi * 3 * b / N
        x = cx + drift * S * (0.35 + 0.65 * a) + math.sin(a * 5.5 - ph) * sf(3.2) * a
        r = sf(1.7 + 3.6 * a)
        amp = 1.45 * min(1.0, 0.35 + a / 0.05) * (1 - a) ** 1.25
        amp *= 1.0 - 0.45 * a * (0.5 + 0.5 * math.sin(2 * math.pi * 4 * b / N))
        D += amp * np.exp(-(((xx + 0.5 - (x - ox)) ** 2) / (r * r * 1.6) + ((yy + 0.5 - (y - oy)) ** 2) / (r * r)))
    out = np.zeros((h, w, 4), np.uint8)
    levels = [(1.0, 'cloud3', 215), (0.6, 'cloud2', 165), (0.3, 'cloud1', 105)]
    done = np.zeros((h, w), bool)
    for th, c, al in levels:
        m = (D > th) & ~done
        out[m, :3] = PAL[c]
        out[m, 3] = al
        done |= m
    faint = (out[..., 3] == 105) & ((xx + yy) % 2 == 0) & (D < 0.3)
    out[faint] = 0
    return out, ox, oy


ROOF_TUFTS = [(sf(-9.0), sf(2.0)), (sf(88.0), sf(-15.0)), (sf(118.0), sf(-14.0)), (sf(60.0), sf(-16.5)),
              (sf(36.0), sf(-15.5))]
ROOF_FERNS = [(sf(96.0), sf(-7.0), 8, False), (sf(57.0), sf(-4.5), 7, True), (sf(21.0), sf(-6.5), 6, False),
              (sf(-6.0), sf(16.0), 7, True), (sf(33.0), sf(21.0), 6, False), (sf(80.0), sf(-11.0), 5, True)]


def roof_tufts(cv, f):
    """Grass rooted in the moss on the roof; it nods in the gust."""
    rng = random.Random(41)
    for (x, z) in ROOF_TUFTS:
        top = _roof(float(x), float(z))[0]
        bx, by = _sx(x, z), _sy(top, z)
        s = sway(bx, f, amp=1.0, lag=0.5) * S
        for b in range(rng.randint(3, 5)):
            hgt = si(rng.randint(2, 4))
            base = bx + b - 1
            lean = rng.choice((-1, 0, 0, 1))
            for k in range(1, hgt + 1):
                t = k / hgt
                xx = base + int(round((s + lean * 0.6) * t * t))
                cv.px(xx, by - k, 'leaf4' if k == hgt else ('leaf3' if k > 1 else 'leaf2'))


def roof_ferns(cv, f):
    """Little ferns rooted in the moss and the broken tiles: a dark crown, arching fronds with
    paired leaflets lit on their upper side, darker under, nodding with the wind."""
    rng = random.Random(77)
    for (x, z, size, flip) in ROOF_FERNS:
        top = _roof(float(x), float(z))[0]
        bx, by = _sx(x, z), _sy(top, z) + 1
        s = sway(bx, f, amp=0.7, lag=1.5) * S
        n = 5 if size > 6 else 4
        fronds = []
        for k in range(n):
            a = math.pi * (0.12 + 0.76 * (k + rng.uniform(-0.15, 0.15)) / max(1, n - 1))
            if flip:
                a = math.pi - a
            fronds.append((a, size * rng.uniform(0.7, 1.0)))
        fronds.sort(key=lambda fr_: -abs(math.cos(fr_[0])))         # the upright ones in front
        for (a, L_) in fronds:
            prev = None
            pts = []
            for i in range(int(L_ * 3) + 1):
                t = i / (L_ * 3)
                x_ = bx + math.cos(a) * L_ * t * 1.25 + s * t * t
                y_ = by - math.sin(a) * L_ * t * 1.1 + (L_ * 0.55) * t * t
                X, Y = int(round(x_)), int(round(y_))
                if (X, Y) != prev:
                    pts.append((X, Y, t))
                prev = (X, Y)
            for j, (X, Y, t) in enumerate(pts):
                cv.px(X, Y, 'leaf1' if t < 0.2 else 'leaf2')
                if 0.18 < t < 0.92 and j % 2 == 1:
                    cv.px(X, Y - 1, 'leaf4' if t < 0.55 else 'leaf3')   # leaflets, lit on top
                    cv.px(X, Y + 1, 'leaf2' if t < 0.6 else 'leaf1')
            if pts:
                X, Y, _ = pts[-1]
                cv.px(X, Y, 'leaf3')
        cv.px(bx, by, 'leaf0'); cv.px(bx - 1, by, 'leaf1'); cv.px(bx + 1, by, 'leaf0')


# ---------------------------------------------------------------- the sign, the stone lantern, the ground
def sign(rng):
    """The vertical signboard by the door, its runes gilded (CHA, tea); weathered: the gilt worn off
    the lower strokes, a split, a corner chipped, the cords rotted to one."""
    w, h = SIGN_W, SIGN_H
    cv = Canvas(w, h)
    cv.rect(0, 0, w, h, 'wood2')
    WG.grain_pass(cv, 1, 0, w - 1, h, 'v', seed=3.3, board=w - 2, contrast=0.8)
    cv.vline(0, 0, h - 1, 'wood3')
    cv.hline(0, w - 1, 0, 'wood3')
    cv.vline(w - 1, 0, h - 1, 'wood1')
    cv.hline(0, w - 1, h - 1, 'wood1')
    cv.rect(2, 2, w - 4, h - 4, 'wood1')
    WG.grain_pass(cv, 2, 2, w - 2, h - 2, 'v', seed=4.1, board=w - 4, contrast=0.6)
    cv.vline(2, 2, h - 3, 'wood0')
    cv.hline(2, w - 3, 2, 'wood0')
    cv.vline(w - 2, 1, h - 2, 'wood1')
    cv.hline(1, w - 2, h - 2, 'wood1')
    gx0 = (w - 3) // 2
    pitch = (h - 4 - 15 - 2) // 2 + 5
    gy0 = (h - 2 * pitch - 5) // 2
    for i, ch in enumerate('CHA'):
        text(cv, gx0, gy0 + pitch * i, ch, 'gold3')
        for gy in range(5):
            for gx in range(3):
                X, Y = gx0 + gx, gy0 + pitch * i + gy
                if cv.get(X, Y)[:3] == PAL['gold3'] and (gx + gy) % 3 == 2:
                    cv.px(X, Y, 'gold2')
                elif cv.get(X, Y)[:3] == PAL['gold3'] and cv.get(X + 1, Y + 1)[:3] not in (PAL['gold3'], PAL['gold2']):
                    cv.px(X + 1, Y + 1, 'wood0')
                if i == 2 and gy >= 3 and cv.get(X, Y)[:3] in (PAL['gold3'], PAL['gold2']):
                    cv.px(X, Y, 'gold1')                          # the gilt is worn off the lowest rune
    for y in range(3, h // 2):                                    # a split down the board
        cv.px(w - 3, y, 'wood0')
    cv.px(w - 4, 3, 'wood3')
    chip(cv, gx0 + 1, h - 6, 3, 3, rng, under='wood3', under_dark='wood1', n=1, rmin=0.8, rmax=1.2, elong=1.0)
    cv.a[h - 2:, w - 2:] = 0                                       # a knocked-off corner
    cv.px(w - 3, h - 2, 'wood3')
    o = Canvas(w + 2, h + 2)
    o.blit(cv, 1, 1)
    o.a = AP.selout(o.a)
    return o


SIGN_W, SIGN_H = si(7) + (si(7) % 2 == 0), si(21)
SIGN_X, SIGN_Y = si(7), si(48)


def toro(rng, glow=True):
    """A kasuga stone lantern: base, round post, platform, the fire box with its window glowing, an
    umbrella cap with curled corners and a jewel on top. Every block shows its lit top; thick moss on
    the cap and the platform, lichen rosettes, a chipped corner, the base sunk in moss."""
    SR = ['stone0', 'stone1', 'stone2', 'stone3', 'stone4']
    w, h = si(17), si(31)
    q = si
    Y = lambda v: h - si(v)
    cx = w / 2
    cv = Canvas(w, h)

    def slab(x0, x1, y0, y1, lift=0, topface=1):
        for y in range(y0, y1):
            for x in range(x0, x1):
                i = 2 + lift
                if y < y0 + topface:
                    i += 2 if x < x1 - 2 else 1                   # the lit top
                elif x == x0:
                    i += 1
                if (x == x1 - 1 or y == y1 - 1) and y >= y0 + topface:
                    i -= 1
                if y == y0 + topface and y > y0:
                    i -= 1 if x > x0 else 0                       # the crisp edge under the top
                cv.px(x, y, SR[max(0, min(4, i))])
        cv.px(x0, y0, SR[2 + lift]); cv.px(x1 - 1, y0, SR[1 + lift])
    slab(q(3), w - q(3), Y(3), h, topface=2)
    slab(q(4), w - q(4), Y(5), Y(3), 0, topface=1)
    pc = ('stone3', 'stone4', 'stone3', 'stone2', 'stone2', 'stone1')
    pn = q(11) - q(6)
    for y in range(Y(14), Y(5)):
        for k in range(pn):
            cv.px(q(6) + k, y, pc[k * 6 // pn])
    cv.hline(q(6), q(11) - 1, Y(10), 'stone1')
    cv.hline(q(6), q(6) + 1, Y(9), 'stone4')
    slab(q(3), w - q(3), Y(17), Y(14), topface=2)
    slab(q(5), w - q(5), Y(23), Y(17), topface=1)
    for y in range(Y(22), Y(18)):
        for x in range(q(7), q(10)):
            if glow:
                cv.px(x, y, 'fire3' if y > Y(21) else 'fire2')
            else:
                cv.px(x, y, 'fire2' if y > Y(21) else 'fire1')
    xc = int(cx)
    cv.px(xc, Y(20), 'fire5' if glow else 'fire4'); cv.px(xc, Y(19), 'fire4')
    cv.px(xc + 1, Y(20), 'fire4'); cv.px(xc, Y(20) - 1, 'fire4' if glow else 'fire3')
    cv.vline(q(6), Y(22), Y(18), 'stone1')
    cv.hline(q(7), q(10) - 1, Y(22), 'stone0')
    nrow = Y(23) - Y(28) - 1
    for y in range(Y(28), Y(23)):
        t = (y - Y(28)) / nrow
        half = (2 + t * 6.5) * S
        x0, x1 = int(round(cx - half)), int(round(cx + half))
        for x in range(x0, x1):
            c = 'stone3' if x < cx - half * 0.2 else 'stone2'
            if x < cx - half * 0.6:
                c = 'stone4'
            if y == Y(24):
                c = 'stone1' if x > q(5) else 'stone2'
            if y == Y(28):
                c = 'stone4' if x < cx + 0.5 * S else 'stone3'
            cv.px(x, y, c)
    cv.px(q(1), Y(25), 'stone3'); cv.px(w - 1 - q(1), Y(25), 'stone2')
    cv.px(0, Y(26), 'stone3'); cv.px(w - 1, Y(26), 'stone1')
    cv.px(0, Y(25), 'stone4'); cv.px(w - 1, Y(25), 'stone2')
    cv.hline(q(2), w - 1 - q(2), Y(23), 'stone0')
    jr = Y(28)
    for i in range(jr):
        hw = max(0, int(round(sf(1.3) * math.sin(math.pi * (i + 0.8) / (jr + 0.6)))))
        for x in range(xc - hw, xc + hw + 1):
            c = 'stone4' if (i == 0 or x < xc) else ('stone3' if x == xc else 'stone2')
            if i == jr - 1:
                c = 'stone2' if x <= xc else 'stone1'
            cv.px(x, i, c)
    # a chipped corner off the platform
    cv.a[Y(17):Y(17) + 2, w - q(3) - 2:w - q(3)] = 0
    cv.px(w - q(3) - 3, Y(17) + 1, 'stone1')
    # lichen rosettes (pale, in little clusters)
    for (x, y) in ((q(11), Y(2)), (q(5), Y(12)), (q(4), Y(16))):
        cv.px(x, y, 'paper2'); cv.px(x + 1, y, 'paper1'); cv.px(x, y + 1, 'paper1')
    MOSS.clump(cv, rng, q(1), Y(25), q(10), 3, 'ledge', spores=0.0, shadow=True)
    MOSS.clump(cv, rng, q(2), Y(17), q(6), 3, 'ledge', spores=0.3, shadow=True)
    MOSS.clump(cv, rng, q(9), Y(17), q(5), 2, 'ledge', spores=0.0, shadow=True)
    MOSS.clump(cv, rng, q(3), Y(3), q(6), 3, 'ledge', spores=0.4, shadow=True)
    MOSS.clump(cv, rng, q(9), Y(5), q(4), 2, 'ledge', spores=0.0, shadow=True)
    MOSS.clump(cv, rng, q(6), Y(11), q(2), 4, 'wall')
    o = Canvas(w + 2, h + 2)
    o.blit(cv, 1, 1)
    o.a = AP.selout(o.a)
    return o


def fern(rng, n=5, size=8, flip=False):
    """A clump of fern: arching fronds with paired leaflets, lit on top."""
    w, h = size * 3, size + 4
    cv = Canvas(w, h)
    bx, by = w // 2, h - 1
    for k in range(n):
        a = math.pi * (0.15 + 0.7 * (k + rng.uniform(-0.2, 0.2)) / max(1, n - 1))
        L_ = size * rng.uniform(0.7, 1.0)
        pts = []
        for i in range(int(L_ * 2) + 1):
            t = i / (L_ * 2)
            x = bx + math.cos(a) * L_ * t * 1.25
            y = by - math.sin(a) * L_ * t + (L_ * 0.55) * t * t
            pts.append((int(round(x)), int(round(y))))
        for i, (x, y) in enumerate(pts):
            t = i / max(1, len(pts) - 1)
            cv.px(x, y, 'leaf2' if t < 0.3 else 'leaf3')
            if 0.2 < t < 0.95 and i % 2 == 0:
                cv.px(x, y - 1, 'leaf4' if t > 0.4 else 'leaf3')
                cv.px(x, y + 1, 'leaf1')
    o = Canvas(w + 2, h + 2)
    o.blit(cv, 1, 1)
    o.a = AP.selout(o.a)
    if flip:
        o.a = o.a[:, ::-1].copy()
    return o


def ground_shadow():
    x0, y0 = T(140, 200)
    x1, y1 = T(380, 262)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    z = (SY0 - (yy + 0.5)) / B
    x = xx + 0.5 - SX0 + A * z
    ok = (z > VZ0 - sf(8)) & (z < BZ1 + sf(30)) & (x > EX0 - sf(6)) & (x < EX1 + sf(18))
    pts = np.stack([x[ok], np.full(ok.sum(), 0.2), z[ok]], 1)
    sh = shadowed(pts, GROUND_SUN)
    m = np.zeros(xx.shape, bool)
    m[ok] = sh
    out = np.zeros((H, W, 4), np.uint8)
    reg = out[y0:y1, x0:x1]
    core = m.copy()
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        core &= np.roll(m, d, (0, 1))
    reg[m] = (*PAL['ink'], 60)
    reg[core] = (*PAL['ink'], 105)
    # contact shadow hugging the foot of the building and the veranda
    foot = np.zeros(xx.shape, bool)
    foot |= (z > VZ0 - sf(2.5)) & (z < VZ0 + 1) & (x > VX0 - 2) & (x < VX1 + 2)
    foot |= (x > -sf(3)) & (x < 1) & (z > 0) & (z < BZ1)
    reg[foot] = (*PAL['ink'], 140)
    return out


STEP_Z = sf(-27)
STEP_GROUND = (int(math.floor(SX0 + (DOOR[0] + DOOR[1]) / 2 - A * (STEP_Z - sf(1)))),
               int(math.floor(SY0 - B * (STEP_Z - sf(1)))))
LANTERN_AT = (-sf(46.0), -sf(14.0))                          # the stone lantern's foot (world x, z)


def shoe_stone(rng):
    """The kutsunugi-ishi at the door: a broad flat slab, its top worn smooth and pale where the feet
    go, its front a rough lower band, moss in the cracks round its edge."""
    sw, th, fh = si(19), 5, 4
    w, h = sw + 2, th + fh + 1
    st = Canvas(w, h)
    for y in range(h):
        for x in range(w):
            if y < th:                                            # the top, seen from above
                inset = [3, 1, 0, 0, 0][y]
                if x < inset or x >= w - inset + (1 if y == 0 else 0) - 1:
                    continue
                u = abs(x - w / 2) / (w / 2)
                c = 'stone3' if y > 0 else 'stone4'
                if u < 0.45 and 0 < y < th - 1:
                    c = 'stone4'                                  # worn smooth by feet
                if x <= inset + 1 and y > 0:
                    c = 'stone4'
                if x >= w - inset - 3:
                    c = 'stone2'
            else:                                                 # the rough front
                inset = [0, 1, 2, 4, 6][min(4, y - th)]
                if x < inset or x >= w - inset:
                    continue
                c = 'stone2' if x < w * 0.4 else 'stone1'
                if y == th:
                    c = 'stone1' if x > w * 0.25 else 'stone2'
                if (x * 5 + y * 3) % 11 == 0:
                    c = 'stone0'
            st.px(x, y, c)
    st.px(w // 2 + 3, 2, 'stone2'); st.px(w // 2 + 4, 2, 'stone2'); st.px(w // 2 + 5, 3, 'stone2')   # a crack
    MOSS.clump(st, rng, w - 7, th + 1, 6, 2, 'ledge', spores=0.0, shadow=False)
    MOSS.clump(st, rng, 1, th + 2, 4, 2, 'ledge', spores=0.0, shadow=False)
    o = Canvas(st.w + 2, st.h + 2)
    o.blit(st, 1, 1)
    o.a = AP.selout(o.a)
    return o


def ground_items(rng):
    """The things at the building's foot, as (y_sort, x, y, frames or sprite)."""
    items = []
    st = shoe_stone(rng)
    gy = STEP_GROUND[1]
    items.append((gy, _sx(DOOR[0] + si(1), STEP_Z) - 1, gy - st.h + 3, st))
    for (x, y, w_) in ((230, 250, 9), (222, 254, 9), (216, 258, 8)):
        x, y = T(x, y)
        w_, h_ = si(w_), si(4)
        s = Canvas(w_ + 1, h_ + 1)
        CT._rock(s, rng, 0, 0, w_, h_, CT.STONE)
        s.px(w_ - 2, h_ - 1, 'leaf2'); s.px(w_ - 3, h_ - 1, 'leaf1'); s.px(2, h_ - 1, 'leaf2')
        o = Canvas(s.w + 2, s.h + 2)
        o.blit(s, 1, 1)
        o.a = AP.selout(o.a)
        items.append((y + si(3), x - 1, y - 1, o))
    # the stone lantern, flickering
    t_off = toro(random.Random(9), False)
    t_on = toro(random.Random(9), True)
    lx, ly = P(LANTERN_AT[0], 0, LANTERN_AT[1])
    lx, ly = int(lx), int(ly)
    seq = []
    for f in range(N):
        on = math.sin(2 * math.pi * (f * 5 / N + 0.2)) + 0.7 * math.sin(2 * math.pi * f * 13 / N) > -1.1
        seq.append(t_on if on else t_off)
    items.append((ly, lx - t_on.w // 2, ly - t_on.h + 2, seq))
    # the rain barrel at the front right corner, under the gutter's chain
    br = barrel(rng)
    bx, by = P(BARREL_X, 0, BARREL_Z)
    items.append((int(by), int(bx) - br.w // 2, int(by) - br.h + 3, br))
    # ferns at the corners
    for (x, y, n, sz, fl) in ((184, 250, 6, 7, False), (300, 248, 5, 6, True), (160, 242, 4, 6, False),
                              (318, 251, 4, 5, False)):
        x, y = T(x, y)
        fr = fern(rng, si(n), si(sz), fl)
        items.append((y, x - fr.w // 2, y - fr.h + 1, fr))
    spots = [(158, 238, 6, 4), (176, 244, 7, 5), (196, 247, 5, 4), (214, 248, 6, 4), (258, 248, 6, 5),
             (276, 248, 5, 4), (292, 249, 7, 5), (312, 247, 6, 4), (168, 253, 8, 6), (249, 250, 5, 3),
             (205, 248, 5, 3), (267, 249, 6, 4), (302, 248, 5, 4), (186, 246, 6, 4), (322, 245, 5, 3),
             (150, 247, 6, 4), (326, 252, 6, 4)]
    for (x, y, hgt, nb) in spots:
        x, y = T(x, y)
        MD._GUST = -2 * math.pi * x / (W / 2.0)
        fr = MD.tuft(rng, hgt, nb, 0 if y > T(0, 246)[1] else 1)
        items.append((y, x - fr[0].w // 2, y - fr[0].h + 1, fr))
    MD._GUST = 0.0
    items.sort(key=lambda it: it[0])
    return items


def roof_moss(cv, rng):
    """Cushions of moss bulging over the eave edge, short curtains hanging off the fascia."""
    cush = [(-7, -19.5, 9, 3), (74, -19.7, 11, 3), (106, -19.4, 8, 3), (-15.5, 30.0, 8, 3), (36, -19.6, 8, 3),
            (-15.6, 8.0, 7, 3), (55, -19.6, 6, 2), (90, -19.5, 7, 3)]
    hang = [(84, 9, 5), (12, 6, 4), (52, 5, 3), (30, 5, 3), (104, 6, 4)]
    for (x, z, w_, h_) in cush:
        x, z = sf(x), sf(z)
        top = _roof(float(x), float(z))[0]
        MOSS.clump(cv, rng, _sx(x, z), _sy(top, z) + 2, w_, h_, 'ledge', spores=0.12)
    for (x, w_, d_) in hang:
        x = sf(x)
        bot = _roof(float(x), float(EZ0))[0] - EAVE_T
        MOSS.clump(cv, rng, _sx(x, EZ0), _sy(bot, EZ0), w_, d_, 'hang')


def foot_moss(cv, rng):
    """Moss creeping on the footings, the veranda's edge, the sill and the lowest boards."""
    for x in range(si(-2), VX1 + si(2), 9):
        if rng.random() < 0.6:
            MOSS.clump(cv, rng, _sx(x, VZ0), _sy(FLOOR - VT, VZ0) + 1, rng.randint(4, 7), 2, 'ledge', spores=0.0)
    for z in range(si(2), BZ1, 10):
        MOSS.clump(cv, rng, _sx(0, z) - 3, _sy(FLOOR + si(3), z), 4, 3, 'wall')
    for x in (si(8), si(50), si(96)):
        MOSS.clump(cv, rng, _sx(x, 0), _sy(FLOOR + 3, 0) - 2, 6, 3, 'wall')


def cobwebs(cv):
    """Cobwebs where nothing has been swept for years: under the eave in the corner of the right
    post and the head beam, and in the left corner above the sign."""
    def web(x, y, size, corner):
        """A corner web: three anchor threads fanning out of the corner, two threads strung across
        them sagging toward the corner. (x, y) is the corner; it opens right ('tl') or left ('tr')."""
        sx = 1 if corner in ('tl', 'bl') else -1
        angles = (0.08, 0.78, 1.45)
        for a in angles:
            for k in range(1, size + 1):
                cv.px(x + sx * int(round(math.cos(a) * k)), y + int(round(math.sin(a) * k)),
                      'stone3' if k < size * 0.6 else 'stone2')
        for r_ in (size * 0.45, size * 0.8):
            for j in range(len(angles) - 1):
                a0, a1 = angles[j], angles[j + 1]
                for i in range(1, 6):
                    a = a0 + (a1 - a0) * i / 6
                    rr = r_ - 0.9 * math.sin(math.pi * i / 6)          # sags in toward the corner
                    cv.px(x + sx * int(round(math.cos(a) * rr)), y + int(round(math.sin(a) * rr)),
                          'stone3' if r_ < size * 0.6 else 'stone2')
    a, b = POSTS_FRONT[3]
    web(_sx(a, -3) - 1, _sy(HEAD[0], -3) + 1, 9, 'tr')
    web(_sx(4, -2), _sy(HEAD[0], -2) + 1, 7, 'tl')


def _oni_plate():
    pw, ph = si(5), si(6)
    pw += (pw % 2 == 0)
    c = (pw - 1) / 2
    my = ph * 0.42
    rows = []
    for y in range(ph):
        row = ''
        for x in range(pw):
            if y == 0 and x in (0, pw - 1):
                row += '.'
                continue
            if math.hypot(x - c, (y - my) * 1.1) < pw * 0.2:
                row += '.' if (x >= c or y >= my) else 'm'
                continue
            u = x / (pw - 1)
            ch = 'a' if (u < 0.25 or y == 0) else ('b' if u < 0.7 else 'c')
            if y >= ph - 2 and u > 0.5:
                ch = 'c'
            if y == ph - 1 and u < 0.25:
                ch = 'b'
            row += ch
        rows.append(row)
    return rows


ONI_PLATE = _oni_plate()


def ridge_ends(cv, rng):
    plate = ONI_PLATE
    pw = len(plate[0])
    cmap = {'a': 'fgrey3', 'b': 'fgrey2', 'c': 'fgrey1', '.': None}
    for x in (GX0 - BARGE - sf(0.5), GX1 + BARGE - sf(2.5)):
        sx = _sx(x, RIDGE_Z - RIDGE_W)
        sy = _sy(_ridge_top(float(x) + sf(1.0)), RIDGE_Z - RIDGE_W) - si(2)
        spr = Canvas(pw, len(plate))
        for yy, row in enumerate(plate):
            for xx, ch in enumerate(row):
                if ch == 'm':
                    spr.px(xx, yy, 'teal3')
                elif ch != '.':
                    spr.px(xx, yy, cmap[ch])
                elif 0 < xx < pw - 1:
                    spr.px(xx, yy, 'teal2')
        o = Canvas(pw + 2, len(plate) + 2)
        o.blit(spr, 1, 1)
        o.a = AP.selout(o.a)
        cv.blit(o, sx - pw // 2 - 1, sy - 2)
    y_cap = _sy(RIDGE_Y + RIDGE_H - 2.0, RIDGE_Z - RIDGE_W) + 1
    for _ in range(si(9)):
        x = rng.uniform(GX0 + si(4), GX1 - si(6))
        sx = _sx(x, RIDGE_Z - RIDGE_W)
        yc = _sy(_ridge_top(float(x)) - 2.0, RIDGE_Z - RIDGE_W) + 1
        for k in range(rng.randint(2, 4)):
            p_ = cv.get(sx, yc + k)
            if p_[3] and p_[:3] in (PAL['fgrey1'], PAL['fgrey3'], PAL['fgrey0'], PAL['fgrey2']):
                cv.px(sx, yc + k, 'teal1' if k else 'teal2')


def veranda_props(cv, rng):
    """A potted shrub at the far end of the engawa, a broom by the door."""
    pot = _pot_big(rng)
    sx, sy = P(sf(104), FLOOR, sf(-6))
    o = Canvas(pot.w + 2, pot.h + 2)
    o.blit(pot, 1, 1)
    o.a = AP.selout(o.a)
    cv.blit(o, int(sx) - pot.w // 2 - 1, int(sy) - pot.h)
    bh, hl = si(18), si(12)
    br = Canvas(si(6), bh)
    for k in range(hl):
        br.px(br.w - 2 - k * 2 // hl, k, 'hinoki4' if k % 3 else 'hinoki2')
    br.hline(2, br.w - 3, hl, 'red2')
    br.hline(2, br.w - 3, hl + 1, 'red1')
    bw = br.w / 2 - 0.5
    for yy in range(hl + 2, bh):
        half = 1 + (yy - hl - 2) * 0.6 / S
        for xx in range(int(round(bw - half)), int(round(bw + half)) + 1):
            c = 'gold3' if xx < bw else ('gold2' if (xx + yy) % 2 else 'gold1')
            if yy == bh - 1 and (xx % 2):
                continue                                          # the bristles worn ragged
            br.px(xx, yy, c)
    o = Canvas(br.w + 2, br.h + 2)
    o.blit(br, 1, 1)
    o.a = AP.selout(o.a)
    sx, sy = P(sf(47.5), FLOOR, sf(-1))
    cv.blit(o, int(sx) - br.w // 2, int(sy) - bh - 1)


def _pot_big(rng):
    """The potted shrub: a tapering copper-glazed pot with a lit rim and a chip out of it, a round
    shrub of small leaves lit from the upper left, in clusters."""
    w, h = si(9) + (si(9) % 2 == 0), si(12)
    pot = Canvas(w, h)
    c = (w - 1) / 2
    ph = si(5)
    top = h - ph
    for yy in range(top, h):
        hw = (w - 1) / 2 - 1 - (yy - top) * 1.0 / max(1, ph - 1) * 1.2
        for xx in range(int(math.ceil(c - hw)), int(math.floor(c + hw)) + 1):
            u = (xx - (c - hw)) / max(1.0, 2 * hw)
            pot.px(xx, yy, 'copper3' if u < 0.3 else ('copper2' if u < 0.72 else 'copper1'))
    pot.hline(1, w - 2, top, 'copper4')
    pot.hline(1, w - 2, top + 1, 'copper1')
    pot.px(w - 3, top, 'wood2'); pot.px(w - 4, top, 'wood3')
    r = (w - 2) / 2
    cy = top - r * 0.75
    for yy in range(0, top + 1):
        for xx in range(w):
            d = math.hypot((xx - c) / r, (yy - cy) / (r * 0.95))
            if d > 1.0 or (d > 0.85 and (xx * 3 + yy * 5) % 4 == 0):
                continue
            n = WG.noise2(xx / 2.0, yy / 2.0, 3.0)
            lit = -(xx - c) / r * 0.6 - (yy - cy) / r * 0.8 + 0.5 * (n - 0.5)
            col = 'leaf4' if lit > 0.75 else ('leaf3' if lit > 0.15 else ('leaf2' if lit > -0.45 else 'leaf1'))
            if yy == top:
                col = 'leaf1'
            pot.px(xx, yy, col)
    return pot


# ---------------------------------------------------------------- the whole thing, frame by frame
_CACHE = {}
CHAIN = {}


def _base():
    if 'base' in _CACHE:
        return _CACHE['base']
    rng = random.Random(23)
    bld, wall_mask = build_static()
    roof_moss(bld, rng)
    ridge_ends(bld, rng)
    foot_moss(bld, rng)
    veranda_props(bld, rng)
    s = sign(rng)
    bld.blit(s, _sx(SIGN_X) - 2, _sy(SIGN_Y) - 2)
    cxs = (_sx(SIGN_X + 1), _sx(SIGN_X + SIGN_W - 2))
    bld.vline(cxs[0], _sy(HEAD[0]) + 1, _sy(SIGN_Y) - 2, 'wood1')
    bld.vline(cxs[1], _sy(HEAD[0]) + 1, _sy(SIGN_Y) - 6, 'wood1')     # the other cord has rotted through
    bld.px(cxs[1], _sy(SIGN_Y) - 2, 'wood1'); bld.px(cxs[1] + 1, _sy(SIGN_Y) - 3, 'wood1')
    cobwebs(bld)
    CHAIN['top'] = gutter(bld, rng)
    a = AP.selout(bld.a)
    out = Canvas(W, H)
    out.a = a
    full = Canvas(W, H)
    full.a = ground_shadow()
    full.blit(out, 0, 0)
    _CACHE['base'] = (full, wall_mask, ground_items(rng))
    return _CACHE['base']


def window_light(cv, f):
    x0, x1, y0, y1 = WIN
    k = 0.5 + 0.5 * math.sin(2 * math.pi * f * 3 / N) * math.sin(2 * math.pi * f * 5 / N + 1.0)
    if k < 0.25:
        reg = cv.a[_sy(y1):_sy(y0), _sx(x0):_sx(x1)]
        m = np.all(reg[..., :3] == PAL['fire5'], axis=-1)
        reg[m, :3] = PAL['fire4']


def frame(f):
    f = f % N
    base, wall_mask, items = _base()
    cv = base.copy()
    window_light(cv, f)
    lantern_glow(cv, f, wall_mask)
    noren(cv, f)
    lanterns(cv, f)
    furin(cv, f)
    roof_tufts(cv, f)
    roof_ferns(cv, f)
    bx, by = P(BARREL_X, 0, BARREL_Z)
    rain_chain(cv, f, CHAIN['top'], int(by) - 22)
    for (_, x, y, spr) in items:
        s = spr[f % len(spr)] if isinstance(spr, list) else spr
        cv.blit(s, x, y)
    sm, ox, oy = smoke(f)
    tmp = Canvas(sm.shape[1], sm.shape[0])
    tmp.a = sm
    cv.blit(tmp, ox, oy)
    return cv


def teahouse_frames():
    return [frame(f).a for f in range(N)]


# ---------------------------------------------------------------- export
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT_DIR = os.path.join(ROOT, 'remake', 'exterior')
PARTS = os.path.join(ROOT, 'remake', 'parts', 'exterior.json')
OLD_DIR = os.path.join(ROOT, 'main_menu_wide', 'teahouse_big')
SHEET_COLS = 12
GRASS = (150, 196, 110)


def on_grass(a, scale=3):
    im = Image.new('RGBA', (a.shape[1], a.shape[0]), GRASS + (255,))
    im.alpha_composite(Image.fromarray(a, 'RGBA'))
    return im.resize((a.shape[1] * scale, a.shape[0] * scale), Image.NEAREST)


def export(out_dir=OUT_DIR, frames=None):
    """Write the layer: the cropped frames as a grid sheet (12 columns, under 4096 px wide), frame 0,
    its record, a 3x preview on plain grass, a GIF, an old-vs-new comparison, and the scene part."""
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(os.path.dirname(PARTS), exist_ok=True)
    frames = frames if frames is not None else teahouse_frames()
    for a in frames:
        ys, xs = np.nonzero(a[..., 3] > 0)
        assert xs.min() > 0 and ys.min() > 0 and xs.max() < W - 1 and ys.max() < H - 1, 'teahouse clipped'
    alpha = np.zeros((H, W), bool)
    for a in frames:
        alpha |= a[..., 3] > 0
    ys, xs = np.nonzero(alpha)
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    w, h = x1 - x0, y1 - y0
    rows = (len(frames) + SHEET_COLS - 1) // SHEET_COLS
    sheet = np.zeros((rows * h, SHEET_COLS * w, 4), np.uint8)
    crops = []
    for i, a in enumerate(frames):
        r, c = divmod(i, SHEET_COLS)
        sheet[r * h:(r + 1) * h, c * w:(c + 1) * w] = a[y0:y1, x0:x1]
        crops.append(a[y0:y1, x0:x1])
    Image.fromarray(sheet, 'RGBA').save(os.path.join(out_dir, 'exterior_sheet.png'), optimize=True)
    Image.fromarray(crops[0], 'RGBA').save(os.path.join(out_dir, 'exterior.png'), optimize=True)
    on_grass(crops[0], 3).save(os.path.join(out_dir, 'exterior_preview_3x.png'))
    gif = [on_grass(c, 2).convert('RGB').quantize(colors=255, method=Image.Quantize.MEDIANCUT) for c in crops]
    gif[0].save(os.path.join(out_dir, 'exterior_2x.gif'), save_all=True, append_images=gif[1:],
                duration=int(1000 / FPS), loop=0, disposal=1)
    door_box = [_sx(DOOR[0]), _sy(DOOR_TOP), _sx(DOOR[1]) - _sx(DOOR[0]), _sy(FLOOR) - _sy(DOOR_TOP)]
    door_pt = [(_sx(DOOR[0]) + _sx(DOOR[1])) // 2, _sy(FLOOR)]
    pts = [P(VX0, FLOOR, VZ0), P(VX1, FLOOR, VZ0), P(VX1, FLOOR, 0), P(VX0, FLOOR, 0)]
    porch_poly = [[int(round(px)), int(round(py))] for (px, py) in pts]
    porch_box = [min(p[0] for p in porch_poly), min(p[1] for p in porch_poly),
                 max(p[0] for p in porch_poly) - min(p[0] for p in porch_poly),
                 max(p[1] for p in porch_poly) - min(p[1] for p in porch_poly)]
    rec = {
        'name': 'exterior',
        'layer': 'teahouse',
        'frames': len(frames),
        'fps': FPS,
        'x': x0, 'y': y0, 'w': w, 'h': h,
        'screen': [W, H],
        'sheet': 'exterior_sheet.png',
        'sheet_cols': SHEET_COLS,
        'sheet_columns': SHEET_COLS,
        'sheet_rows': rows,
        'sheet_order': 'row by row, left to right: frame i is at column i % sheet_cols, row i // sheet_cols',
        'frame0': 'exterior.png',
        'loops': True,
        'ground_centre': list(STEP_GROUND),
        'door': {'box': door_box, 'threshold': door_pt,
                 'note': 'box x, y, w, h of the door opening (behind the noren); threshold: the middle of the sill'},
        'porch': {'top_polygon': porch_poly, 'box': porch_box, 'floor_y_front': int(round(P(0, FLOOR, VZ0)[1])),
                  'note': 'the engawa\'s walkable top, a parallelogram (front-left, front-right, back-right, '
                          'back-left) in screen px; floor_y_front: the screen row of its front edge'},
        'draw_after': '08_meadow_back',
        'draw_before': '09_meadow_front',
        'scale': S,
        'replaces': 'main_menu_wide/teahouse_big/teahouse.json (same canvas, same place)',
        'note': ('exterior.png is frame 0, cropped like every sheet cell to the box x, y, w, h of the '
                 '640x%d working canvas of main_menu_wide/teahouse_big (same coordinates); draw at (x, y). '
                 'Loops seamlessly over the frames with menu_layout.wind / sway: the noren billows, the lanterns '
                 'swing, the chime strip flutters, the rain chain swings, the smoke drifts, roof grass and ferns '
                 'nod, the stone lantern flickers, the window light breathes; the grass at the footings uses the '
                 'meadow tufts. The ground shadow is see-through (ink at alpha 60 / 105 / 140). ground_centre is '
                 'the screen point under the middle of the door\'s shoe stone where it meets the ground.' % H),
    }
    with open(os.path.join(out_dir, 'exterior.json'), 'w') as fh:
        json.dump(rec, fh, indent=1)
    part = {
        'name': 'exterior', 'scene': 'main_menu_wide', 'layer': 'teahouse',
        'x': x0, 'y': y0, 'w': w, 'h': h, 'screen': [W, H],
        'file': 'remake/exterior/exterior.png', 'sheet': 'remake/exterior/exterior_sheet.png',
        'frames': len(frames), 'fps': FPS, 'sheet_cols': SHEET_COLS, 'sheet_rows': rows, 'loops': True,
        'ground_centre': rec['ground_centre'], 'door': rec['door'], 'porch': rec['porch'],
        'draw_after': rec['draw_after'], 'draw_before': rec['draw_before'],
        'replaces': rec['replaces'],
        'desc': ('The teahouse from the meadow, remade: every timber a lit box with real cast shadows, deep eave '
                 'shade over a bold rafter course; peeling vermilion lacquer down to grey wood, rust under the '
                 'nails, a warped board, patches and a replacement board; cracked, slipped and missing tiles, '
                 'moss cushions and ferns on the roof; a sagging verdigris gutter and rain chain into a barrel; '
                 'a torn shoji pane, cobwebs, a patched noren, a worn step, firewood, a mossy stone lantern. '
                 'Animated: noren, lanterns, chime, rain chain, smoke, roof grass and ferns, lantern flame.'),
    }
    with open(PARTS, 'w') as fh:
        json.dump([part], fh, indent=1)
    compare(crops[0], (x0, y0), os.path.join(out_dir, 'compare_old_new_3x.png'))
    compare_details(frames[0], os.path.join(out_dir, 'compare_details_3x.png'))
    return rec


DETAIL_BOXES = ((150, 188, 300, 268), (196, 282, 346, 382), (95, 290, 215, 410), (296, 278, 400, 410))


def compare_details(new_full, path):
    """Old vs new detail crops at 3x (roof, facade, left corner, right corner), old left, new right."""
    try:
        meta = json.load(open(os.path.join(OLD_DIR, 'teahouse.json')))
        old = np.array(Image.open(os.path.join(OLD_DIR, 'teahouse.png')).convert('RGBA'))
    except OSError:
        return
    full_old = np.zeros((H, W, 4), np.uint8)
    full_old[meta['y']:meta['y'] + old.shape[0], meta['x']:meta['x'] + old.shape[1]] = old
    rows = []
    for (x0, y0, x1, y1) in DETAIL_BOXES:
        a, b = on_grass(full_old[y0:y1, x0:x1], 3), on_grass(new_full[y0:y1, x0:x1], 3)
        r = Image.new('RGBA', (a.width * 2 + 12, a.height), (40, 40, 40, 255))
        r.paste(a, (0, 0))
        r.paste(b, (a.width + 12, 0))
        rows.append(r)
    wmax = max(r.width for r in rows)
    im = Image.new('RGBA', (wmax, sum(r.height for r in rows) + 12 * (len(rows) - 1)), (40, 40, 40, 255))
    y = 0
    for r in rows:
        im.paste(r, (0, y))
        y += r.height + 12
    im.save(path)


def compare(new, xy, path):
    """Old (main_menu_wide/teahouse_big frame 0) beside new at 3x, both on grass, aligned on the canvas."""
    try:
        meta = json.load(open(os.path.join(OLD_DIR, 'teahouse.json')))
        old = np.array(Image.open(os.path.join(OLD_DIR, 'teahouse.png')).convert('RGBA'))
    except OSError:
        return
    ox, oy = meta['x'], meta['y']
    nx, ny = xy
    X0, Y0 = min(ox, nx), min(oy, ny)
    X1 = max(ox + old.shape[1], nx + new.shape[1])
    Y1 = max(oy + old.shape[0], ny + new.shape[0])
    a = np.zeros((Y1 - Y0, X1 - X0, 4), np.uint8)
    b = a.copy()
    a[oy - Y0:oy - Y0 + old.shape[0], ox - X0:ox - X0 + old.shape[1]] = old
    b[ny - Y0:ny - Y0 + new.shape[0], nx - X0:nx - X0 + new.shape[1]] = new
    A_, B_ = on_grass(a, 3), on_grass(b, 3)
    im = Image.new('RGBA', (A_.width * 2 + 24, A_.height), (40, 40, 40, 255))
    im.paste(A_, (0, 0))
    im.paste(B_, (A_.width + 24, 0))
    im.save(path)


if __name__ == '__main__':
    rec = export()
    print(json.dumps({k: rec[k] for k in ('frames', 'fps', 'x', 'y', 'w', 'h', 'ground_centre', 'door', 'porch')}))
