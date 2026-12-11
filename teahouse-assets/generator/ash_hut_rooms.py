"""The Ashwood lumber hut's rooms, built with the teahouse's own room engine.

Three rooms side by side in a 1920x360 strip, each a 640x360 box in one-point perspective exactly like
the teahouse rooms (layout.py: eye line 150, back wall inset 48, wall top 52, floor 265):

  1  the workshop   x    0 -  640   the stone hearth (the woodcutter's stove), the workbench
  2  the shop       x  640 - 1280   the counter and the big window onto the forest, shelves of goods
  3  the storage    x 1280 - 1920   the sorting bench, the small window, sacks, barrels, racks

The rooms are drawn by the remade teahouse's machinery (remake_room_kit.raycast, remake_room_shell's
ceiling / floor / timber, its windows, remake_room_counter's hearth, table and counter, remake_room_fire,
remake_room_fx), driven here for rooms 1-3 on the teahouse's 2560 panorama and cut to 1920. The walls
are the hut's own: ash logs laid up with chinking, lit from the upper left, checks and knots along them,
strips of bark left on, a stone chimney breast behind the hearth. Every colour is then moved from the
teahouse's ramps onto Ashwood's (wood -> ashsoil, lacquer -> ash, jade and leaf -> ashleaf ...), so the
timber is smoke-warmed ash, the moss grey-violet, and nothing is green.

    python3 ash_hut_rooms.py OUT_DIR       # layers/room/*.png
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pixel                                                       # noqa: E402
import ash_palette as AP                                           # noqa: E402
from pixel import Canvas, PAL, RAMPS, LOOKUP                       # noqa: E402
import woodgrain as WG                                             # noqa: E402
import moss as MOSS                                                # noqa: E402
import layout as LY                                                # noqa: E402
from layout import SW, SH, EYE_Y, BX, CEIL_Y, WALL_TOP, FLOOR, HEARTH, RAIL, WAINS, BASE  # noqa: E402
import remake_room_kit as RK                                       # noqa: E402
from remake_room_kit import Paint, RID, raycast, sh, grow, shrink, hashf, vnoise, fbm, bayer  # noqa: E402
import remake_room_shell as RS                                     # noqa: E402
import remake_room_walls as RW                                     # noqa: E402

NROOMS = 3
HW = NROOMS * SW                                                   # 1920: the hut's strip
W2 = LY.W                                                          # 2560: the teahouse panorama we build on
ROOM_NAMES = ['workshop', 'shop', 'storage']

# the teahouse's ramps -> Ashwood's (ramp, tone offset)
REMAP = {'wood': ('ashsoil', 0), 'red': ('ash', 1), 'jade': ('ashleaf', 0), 'leaf': ('ashleaf', 0),
         'teal': ('ashleaf', 1), 'hinoki': ('ash', 2), 'pink': ('spirit', 0), 'purp': ('spirit', 1),
         'indigo': ('mistberry', 0), 'sky': ('mist', 1), 'alien': ('ashleaf', 0), 'haze': ('mist', 1),
         'cloud': ('mist', 3), 'bark': ('ash', 1), 'lilac': ('spirit', 0), 'fgrey': ('ash', 1)}


def remap_paint(P):
    for ramp, (new, off) in REMAP.items():
        if ramp not in RID:
            continue
        m = P.r == RID[ramp]
        if m.any():
            P.r[m] = RID[new]
            P.i[m] += off


_LUT = {}
for _ramp, (_new, _off) in REMAP.items():
    if _ramp not in RAMPS:
        continue
    for _i, _c in enumerate(RAMPS[_ramp]):
        n = len(RAMPS[_new])
        if LOOKUP.get(tuple(_c), (_ramp,))[0] == _ramp:
            _LUT[tuple(_c)] = RAMPS[_new][max(0, min(n - 1, _i + _off))]


def remap_rgb(a):
    """Every teahouse colour in an RGBA array moved onto the Ashwood ramps."""
    a = a.copy()
    rgb = a[..., :3].astype(np.int32)
    key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    for src, dst in _LUT.items():
        k = (src[0] << 16) | (src[1] << 8) | src[2]
        m = (key == k) & (a[..., 3] > 0)
        if m.any():
            a[m, :3] = dst
    return a


def gold_to_wood(a):
    """The teahouse's gilded window trim (and brass fittings) on the shell as pale peeled wood: gold tone i
    becomes ashsoil i+1. Only for the shell; the fire and the light keep their gold."""
    a = a.copy()
    rgb = a[..., :3].astype(np.int32)
    key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    for i, c in enumerate(RAMPS['gold']):
        m = (key == ((c[0] << 16) | (c[1] << 8) | c[2])) & (a[..., 3] > 0)
        a[m, :3] = RAMPS['ashsoil'][min(i + 1, len(RAMPS['ashsoil']) - 1)]
    return a


# ---------------------------------------------------------------- the hut's log walls
LOGH = 12                         # one log, in back-wall pixels
LOG_PROF = [3, 4, 5, 5, 5, 4, 4, 4, 3, 3, 2, 0]          # its rows, top to bottom (ash steps): lit crown, shaded belly, chink
LOG_Y0 = WALL_TOP + 1


def log_rows(yb):
    """Which log (index) and which row in it a back-wall height falls on."""
    r = np.floor((yb - LOG_Y0) / LOGH).astype(int)
    q = np.clip(np.floor(np.mod(yb - LOG_Y0, LOGH)).astype(int), 0, LOGH - 1)
    return r, q


def log_back_wall(P, rng, ri, x0, x1, y0, y1, seed=0.0):
    """Ash logs laid one on another across the back wall: each round in light (a lit crown, a shaded
    belly), the chinking dark between them, the grain running along, drying checks, knots, a strip of
    bark left on here and there, pegs where shelves hang, and a few logs a shade apart."""
    yy, xx = RK.grid()
    m = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    r, q = log_rows(yy.astype(float) + 0.5)
    base = np.array(LOG_PROF)[q]
    tone_log = np.where(hashf(r, ri + 0.7) < 0.25, -1, np.where(hashf(r, ri + 1.3) > 0.85, 1, 0))
    P.fill(m, 'ash', base + tone_log)
    lv = WG.levels(xx * 1.0 + r * 61.0, np.mod(yy - LOG_Y0, LOGH), r * 1.37 + ri * 3.1 + seed, LOGH, ring=3.4)
    P.add(m & (q > 1) & (q < LOGH - 2) & (lv <= -2), -1)                  # fine dark grain lines only
    P.add(m & (q == 2) & (hashf(np.floor(xx / 7.0), r, 9.0) < 0.55), 1)      # the crown catching the light
    # checks: long thin cracks along the belly of a log, lit on their upper lip
    for k in range(40):
        rr = int(hashf(k, ri, 1.0) * 18)
        cx = x0 + hashf(k, ri, 2.0) * (x1 - x0)
        ln = 14 + hashf(k, ri, 3.0) * 46
        cy = LOG_Y0 + rr * LOGH + 6 + int(hashf(k, ri, 4.0) * 3)
        seg = m & (np.abs(yy - cy - np.round(np.sin((xx - cx) / 9.0) * 0.6)) < 0.5) & (xx > cx) & (xx < cx + ln)
        P.fill(seg, 'ash', 1)
        P.add(sh(seg, 1, 0) & m & ~seg, 1)
    # knots: a small dark eye with a ring, lit on its upper left
    for k in range(12):
        rr = int(hashf(k, ri, 5.0) * 17)
        kx = x0 + 10 + hashf(k, ri, 6.0) * (x1 - x0 - 20)
        ky = LOG_Y0 + rr * LOGH + 5
        d = np.hypot((xx - kx) / 2.0, (yy - ky) / 1.4)
        P.fill(m & (d < 0.8), 'ash', 2)
        P.fill(m & (d >= 0.8) & (d < 1.5) & ((xx - kx) + (yy - ky) < 0), 'ash', 5)
        P.fill(m & (d >= 0.8) & (d < 1.5) & ((xx - kx) + (yy - ky) >= 0), 'ash', 3)
    # bark left on: a darker stretch along a log, two or three long fissures wandering through it
    for k in range(5):
        rr = int(hashf(k, ri, 7.0) * 17)
        bx0 = x0 + hashf(k, ri, 8.0) * (x1 - x0 - 60)
        bw = 24 + hashf(k, ri, 9.0) * 40
        band = m & (r == rr) & (xx >= bx0) & (xx < bx0 + bw) & (q >= 2) & (q <= LOGH - 3)
        P.add(band, -1)
        for j in range(2):
            fy = LOG_Y0 + rr * LOGH + 4 + j * 3
            fis = band & (np.abs(yy - fy - np.round(np.sin((xx + k * 7 + j * 11) / 5.0))) < 0.5) & \
                (hashf(np.floor(xx / 6.0), j, k) < 0.7)
            P.fill(fis, 'ash', 1)
    # chinking: clay and moss between the logs, a little lighter where it bulges out
    ch = m & (q == LOGH - 1)
    P.fill(ch, 'ashsoil', 2)
    P.fill(ch & (hashf(np.floor(xx / 5.0), r, 3.0) < 0.3), 'ashsoil', 3)
    P.fill(m & (q == 0) & (hashf(np.floor(xx / 4.0), r, 4.0) < 0.12), 'ashleaf', 2)   # a tuft of moss in the chink
    # darker toward the corners and the floor (soot, damp)
    P.add(m & (yy > y1 - 18) & (bayer(SH, SW) < (yy - (y1 - 18)) / 18.0), -1)
    P.add(m & ((xx < x0 + 10) | (xx > x1 - 11)) & (bayer(SH, SW) < 0.5), -1)
    return m


def log_side_walls(P, R, ri):
    """The side walls carry the same logs round, toward you, the left wall in shade."""
    lab, D, yb = R['lab'], R['D'], R['yb']
    m = (lab == RK.LWALL) | (lab == RK.RWALL)
    left = lab == RK.LWALL
    up = m & (yb >= WALL_TOP)
    r, q = log_rows(yb)
    base = np.array(LOG_PROF)[q]
    tone_log = np.where(hashf(r, ri + 2.1, left * 1.0) < 0.25, -1, 0)
    P.fill(up, 'ash', base + tone_log)
    dDx = np.abs(np.gradient(D, axis=1))
    lv = WG.levels(D * 2.0 + r * 61.0, np.mod(yb - LOG_Y0, LOGH), r * 1.37 + ri * 5.1 + left, LOGH, ring=3.4)
    P.add(up & (q > 1) & (q < LOGH - 2) & (lv <= -2) & (dDx < 1.5), -1)
    P.fill(up & (q == LOGH - 1), 'ashsoil', 2)
    top = m & (yb < WALL_TOP)
    P.fill(top, 'ashsoil', 2)
    P.add(m & left, -1)
    P.add(m & (D < 7) & (bayer(SH, SW) < 1 - D / 7), -1)
    P.add(m & (yb > FLOOR - 10), -1)


def chimney_breast(P, rng):
    """Room 1: a breast of rough stones behind the hearth, carrying its smoke up through the roof (built on
    the panorama, as remake_room_counter.stone_face works there, then copied into the room)."""
    import remake_room_counter as RC
    P2 = Paint(SH, W2)
    x0, x1 = HEARTH['x0'] + 18, HEARTH['x1'] - 18
    yy2, xx2 = np.mgrid[0:SH, 0:W2]
    soot = (yy2 < 110) | ((np.abs(xx2 - (x0 + x1) / 2) < 28) & (hashf(xx2 // 7, yy2 // 9, 3.0) < 0.6))
    RC.stone_face(P2, rng, x0, x1, WALL_TOP - 2, 200, soot=soot, row_h=(11, 16))
    m = P2.r[:, :SW] >= 0
    P.r[m], P.i[m] = P2.r[:, :SW][m], P2.i[:, :SW][m]
    yy, xx = RK.grid()
    edge = ((xx == x0) | (xx == x1 - 1)) & (yy >= WALL_TOP) & (yy < 200)
    P.fill(edge, 'stone', 0)


def _room(ri, rng):
    R = raycast(RS.boxes_for(ri), RS._sag(ri), ceil_y=RS.ROOF_Y)
    P = Paint(SH, SW)
    PB = Paint(SH, SW)
    x0, x1 = BX, SW - BX
    yy, xx = RK.grid()
    blk = (xx >= x0) & (xx < x1) & (yy >= RS.ROOF_Y) & (yy < CEIL_Y)
    PB.fill(blk, 'wood', 1)
    PB.fill(blk & (yy < RS.ROOF_Y + 2), 'wood', 0)
    log_back_wall(PB, rng, ri, x0, x1, WALL_TOP, FLOOR, seed=ri * 13.0)
    if ri == 0:
        chimney_breast(PB, rng)
    back = R['lab'] == RK.BACK
    P.r[back], P.i[back] = PB.r[back], PB.i[back]
    RS._ceiling(P, R, ri, rng)
    log_side_walls(P, R, ri)
    RS._floor(P, R, ri, rng)
    if ri == 0:
        RS._under_table(P, R)
    RS._structure(P, R, ri, rng)
    remap_paint(P)
    return P, R


def build_shell(seed=7):
    """The three rooms' shell, on the teahouse's 2560 panorama (room 4 left empty)."""
    rng = random.Random(seed)
    cv = Canvas(W2, SH)
    rooms = []
    for ri in range(NROOMS):
        P, R = _room(ri, random.Random(seed * 100 + ri))
        cv.a[:, ri * SW:(ri + 1) * SW] = P.render()
        rooms.append(R)
    RS._main_window(cv, rng)
    RS._bell_window(cv, rng)
    RS._webs(cv, random.Random(seed + 5))
    _moss(cv, random.Random(seed + 101))
    cv.a[:, HW:] = 0
    cv.a = gold_to_wood(remap_rgb(cv.a))
    cv.a = RK.despeckle_in(cv.a, cv.a[..., 3] == 255)
    cv.rooms = rooms
    return cv


def _moss(cv, rng):
    """Grey-violet moss where the hut is damp: along the floor and the chinks low down, in the corners."""
    for ri in range(NROOMS):
        ox = ri * SW
        bx0, bx1 = ox + BX, ox + SW - BX
        MOSS.along(cv, rng, bx0 + 2, bx1 - 2, FLOOR + 1, 'creep', every=(30, 90), size=(14, 36), height=(3, 6))
        MOSS.along(cv, rng, bx0 + 4, bx1 - 4, FLOOR - 1, 'ledge', every=(24, 80), size=(8, 22), height=(3, 6))
        for cx in (bx0, bx1):
            MOSS.patches(cv, rng, (cx - 8, 170, cx + 8, 262), 3, size=(7, 14))


def build_counter(seed=17):
    """The furniture layer: the stone hearth and the workbench (room 1), the counter (rooms 2-3)."""
    import remake_room_counter as RC
    rng = random.Random(seed)
    P = Paint(SH, W2)
    RC.furnace(P, rng)
    RC.prep_table(P, random.Random(seed + 1))
    RC.counter(P, random.Random(seed + 2))
    remap_paint(P)
    cv = Canvas(W2, SH)
    cv.a = P.render()
    RC._moss(cv, random.Random(seed + 9))
    cv.a[:, HW:] = 0
    cv.a = remap_rgb(cv.a)
    cv.a = RK.despeckle_in(cv.a, cv.a[..., 3] == 255)
    cv.a = RK.selout(cv.a)
    return cv


def fire_frames():
    """The remade fire, without its translucent smoke plume (over the hut's stone arch it read as a grey
    blob); the soot it leaves is hearth_soot instead."""
    import remake_room_fire as RF
    out = []
    for f in RF.fire_frames():
        a = remap_rgb(f.a)
        a[(a[..., 3] > 0) & (a[..., 3] < 255)] = 0
        out.append(a)
    return out, [remap_rgb(f.a) for f in RF.coals_frames()], RF


def hearth_soot(cx=140.0, base=262.0, rx=48.0, ry=44.0):
    """Soot over the hearth mouth: char at low opacity in three steps, darkest just over the arch,
    fading up the stones, its edge broken. Returns (canvas, x0, y0) in room coordinates."""
    from pixel import Canvas, PAL
    import ash_kit as K
    w, h = int(rx * 2) + 2, int(ry) + 2
    x0, y0 = int(cx - rx) - 1, int(base - ry) - 1
    cv = Canvas(w, h)
    for y in range(h):
        for x in range(w):
            X, Y = x0 + x + 0.5, y0 + y + 0.5
            if Y > base:
                continue
            r = math.hypot((X - cx) / rx, (Y - base) / ry)
            r += (K.hsh(x // 2, y // 2, 77) - 0.5) * 0.22
            if r >= 1.0:
                continue
            al = 78 if r < 0.45 else (52 if r < 0.72 else 26)
            cv.a[y, x, :3] = PAL['char0']
            cv.a[y, x, 3] = al
    return cv, x0, y0


def foreground_frames():
    import remake_room_fx as FX
    out = []
    for f in FX.foreground():
        a = remap_rgb(f.a)
        a[:, HW + RS.SW // 40:] = 0 if False else a[:, HW + RS.SW // 40:]
        out.append(a)
    return out


def light_frames(open_mask):
    import remake_room_fx as FX
    return [remap_rgb(f.a) for f in FX.light(open_mask)]


def crop(a):
    return np.ascontiguousarray(a[:, :HW])


def save(a, *parts):
    p = os.path.join(*parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    Image.fromarray(a, 'RGBA').save(p, optimize=True)
    return p


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/ash_hut_rooms'
    import time
    t = time.time()
    shell = build_shell()
    print('shell', time.time() - t)
    save(crop(shell.a), out, '10_room_shell.png')
    t = time.time()
    cnt = build_counter()
    print('counter', time.time() - t)
    save(crop(cnt.a), out, '20_counter.png')
