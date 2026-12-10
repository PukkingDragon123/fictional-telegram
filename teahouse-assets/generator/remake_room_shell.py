"""10_room_shell, remade (same 2560x360 panorama, same rooms, same layout as room.py).

Each room is ray cast (remake_room_kit.raycast): the box of the room plus the timber that holds it
up, modelled as real boxes so every member shows the faces you would see from where you stand and
is lit from the upper left:

  rafters        boxes under the roof boards running to the vanishing point: lit left-facing
                 sides on the right of the room, shaded right-facing sides on the left, an arris
                 catching the light, a dark crease where they meet the boards
  wall plates    along the top of both side walls, the girder along the back wall, a post in each
                 back corner and one on each side wall, and in the cook room and the bedroom a big
                 adzed tie beam across the front of the ceiling (the bedroom's has sagged)
  roof boards    across the rafters, a lip on each, soot over the furnace, water rings, and in
                 the bedroom boards gone so the sky shows
  side walls     the back wall's bands carried round in perspective, the left wall in shade
  floor          boards to the vanishing point with gaps and lit arrises, staggered end joints with
                 nail pairs, mismatched replacement boards, a worn path, dust and grime against the
                 walls, water stains, broken boards in the bedroom

The back walls (remake_room_walls) are painted flat. Windows are cut through the wall with lit and
shaded reveals; their frames are moulded (a lit outer bevel where it faces the upper left, the inner
bevel the other way round), with sills, lattices, a paper-patched pane and moss creeping in."""
import math
import random
import numpy as np
from scipy import ndimage as ndi
import moss
import woodgrain as WG
from pixel import Canvas, PAL
from layout import (W, H, SW, SH, EYE_Y, BX, CEIL_Y, WALL_TOP, RAIL, WAINS, BASE, FLOOR, F_DEPTH,
                    WIN_MAIN, WIN_ROUND, WIN_BELL, WALL_T, HEARTH, TABLE, vp)
from remake_room_kit import (Paint, raycast, put, shift, C, grid, bayer, hashf, vnoise, fbm, sh, grow, shrink,
                             blob, edges, screen_of, despeckle_in, BACK, CEIL, LWALL, RWALL, FLOORL,
                             FL, FR, FU, FD, FF, HALF)
import remake_room_walls as RW

ROOFL = 1
RAFTER = 34
ROOF_Y = CEIL_Y - 8            # the roof boards; the rafters hang below them down to CEIL_Y and rest on the girder
YY, XX = grid()
# rooms with a tie beam across the front of the ceiling: depth (back, front), height, sag at mid-span
TIE = {}                        # (a tie beam across the front hid too much of the roof: none)
GIRDER_SAG = {2: 3.0, 3: 1.6}   # the tea room's girder has sagged at mid-span, the bedroom's a little
SIDE_POST_D = (30, 37)


def boxes_for(ri):
    bs = [dict(id=10, kind='girder', box=(BX, SW - BX, CEIL_Y, WALL_TOP, 0, 9)),
          dict(id=11, kind='plate', box=(BX, BX + 8, ROOF_Y, WALL_TOP + 3, 0, 900)),
          dict(id=12, kind='plate', box=(SW - BX - 8, SW - BX, ROOF_Y, WALL_TOP + 3, 0, 900)),
          dict(id=13, kind='post', box=(BX, BX + 8, ROOF_Y, FLOOR, 0, 8)),
          dict(id=14, kind='post', box=(SW - BX - 8, SW - BX, ROOF_Y, FLOOR, 0, 8)),
          dict(id=15, kind='spost', box=(BX, BX + 6, WALL_TOP, FLOOR, *SIDE_POST_D)),
          dict(id=16, kind='spost', box=(SW - BX - 6, SW - BX, WALL_TOP, FLOOR, *SIDE_POST_D))]
    if ri in TIE:
        t = TIE[ri]
        bs.append(dict(id=17, kind='tie', box=(BX - 20, SW - BX + 20, t['y'][0], t['y'][1], *t['D'])))
    for n in range(15):
        c = SW / 2 + RAFTER * (n - 7)
        bs.append(dict(id=20 + n, kind='rafter', box=(c - 4.5, c + 4.5, ROOF_Y, CEIL_Y, 0, 900)))
    return bs


def _sag(ri):
    out = {}
    if ri in TIE:
        a = TIE[ri]['sag']
        out[17] = lambda x: a * np.clip(1 - ((x - SW / 2) / HALF) ** 2, 0, 1)
    if ri in GIRDER_SAG:
        out[10] = girder_sag(ri)
    return out


def girder_sag(ri):
    """How far the back girder has sagged at x. The bedroom's rests on a middle post, so it sags in
    two spans."""
    g = GIRDER_SAG.get(ri, 0)
    if ri == 3:
        return lambda x: np.round(g * np.clip(1 - ((np.abs(x - SW / 2) - HALF / 2) / (HALF / 2)) ** 2, 0, 1))
    return lambda x: np.round(g * np.clip(1 - ((x - SW / 2) / HALF) ** 2, 0, 1))


def _contrast(v, dv):
    """Fade a grain offset where the texture is squeezed (dv: texture units per pixel)."""
    f = np.clip(1.7 / np.maximum(dv, 1e-3) - 0.15, 0, 1)
    return np.round(v * f).astype(int)


# ---------------------------------------------------------------- ceiling
def _ceiling(P, R, ri, rng):
    lab, xb, D = R['lab'], R['xb'], R['D']
    m = lab == CEIL
    row = np.floor((D + 4) / 18).astype(int)
    bay = np.floor((xb - SW / 2 + RAFTER / 2) / RAFTER).astype(int)
    h = hashf(row, bay, ri + 0.3)
    base = np.where(h < 0.2, 2, np.where(h > 0.93, 0, 1))
    P.fill(m, 'wood', base)
    dDy = np.abs(np.gradient(D, axis=0))
    lv = WG.levels(xb * 1.0 + row * 53.0, np.mod(D + 4, 18), row * 1.3 + ri * 7.0, 18, ring=3.0)
    P.add(m, _contrast(np.clip(lv, -1, 1), dDy * 0.6))
    seam = m & (sh(row, 1, 0) != row) & sh(m, 1, 0)
    P.fill(seam, 'wood', 0)
    P.add(sh(seam, -1, 0) & m & (hashf(row, bay, 2.0) < 0.7), 1)        # the nearer board's lip
    # soot and damp toward the back, darker in the cook room over the furnace
    P.add(m & (D < 14) & (bayer(SH, SW) < 1 - D / 14), -1)
    if ri == 0:
        so = (xb < HEARTH['x1'] + 30) & (fbm(xb / 40.0, D / 30.0, 4.0) < 0.62 + 0.002 * (HEARTH['x1'] - xb))
        P.add(m & so, -1)
    # water rings where the roof has leaked
    for (cx, cd, r) in ((SW / 2 + 70 - ri * 40, 60 + ri * 9, 16), (SW / 2 - 150 + ri * 30, 110, 12)):
        d = np.hypot((xb - cx) / r, (D - cd) / (r * 1.6)) + 0.2 * (vnoise(xb / 5.0, D / 5.0, cx) - 0.5)
        P.add(m & (d < 0.8), -1)
        P.add(m & (d >= 0.8) & (d < 1.0), 1)
    if ri == 3:                                                           # boards gone: the roof shows
        g = np.zeros((SH, SW), bool)
        for (bc, d0, d1) in ((2, 40, 92), (-4, 98, 126)):
            cx = SW / 2 + bc * RAFTER
            rel = xb - (cx - RAFTER / 2)
            jag = hashf(np.floor(rel / 3.0), bc) * 6
            g |= m & (rel > 5) & (rel < RAFTER - 5) & (D > d0 + jag) & (D < d1 - jag * 0.7)
        P.fill(g, 'ink', 0)
        # battens and the underside of the roof tiles above
        bat = g & (np.mod(D, 22) < 3)
        P.fill(bat, 'wood', 1)
        P.fill(bat & (np.mod(D, 22) < 1), 'wood', 2)
        sky = g & ~bat & (np.mod(D, 22) > 8) & (np.mod(D, 22) < 15) & (np.abs(xb - (SW / 2 + 2 * RAFTER)) < 6)
        P.fill(sky, 'sky', 2)
        P.fill(sky & ~sh(sky, 1, 0), 'sky', 4)
        # splintered board ends round the gap, lit on the far edge
        P.fill(grow(g) & ~g & m & (sh(g, -1, 0) | sh(g, -2, 0)), 'wood', 3)
        P.fill(grow(g) & ~g & m & sh(g, 1, 0), 'wood', 0)
        R['roof_gap'] = g


def _box_wood(P, R, ids, ramp='wood', base=None, along='D', seed=0.0, faces=None):
    """Shade timber boxes by the way each face looks. base: {face: tone}."""
    lab, face = R['lab'], R['face']
    base = base or {FD: 2, FL: 3, FR: 1, FF: 2, FU: 3}
    m_all = np.isin(lab, ids)
    for f, b in base.items():
        m = m_all & (face == f)
        if not m.any():
            continue
        P.fill(m, ramp, b)
        if along == 'D':
            u = R['D'] * 2.0
            v = (R['xb'] if f in (FD, FU) else R['yb']) * 1.0
        elif along == 'x':
            u = R['xb'] * 1.0
            v = (R['yb'] if f in (FF, FL, FR) else R['D']) * 1.0
        else:                                                              # vertical members
            u = R['yb'] * 1.0
            v = (R['xb'] if f == FF else R['D']) * 1.0
        lv = WG.levels(u + lab * 31.0, np.mod(v, 9), seed + lab * 1.7 + f, 9, ring=2.8)
        P.add(m, np.clip(lv, -1, 1))
    return m_all


def _structure(P, R, ri, rng):
    lab, face, xb, yb, D = R['lab'], R['face'], R['xb'], R['yb'], R['D']
    el, er, eu, ed = edges(lab)
    raf = (lab >= 20) & (lab < 40)
    _box_wood(P, R, list(range(20, 40)), base={FD: 3, FL: 4, FR: 1}, along='D', seed=ri * 3.0)
    # the arris between a rafter's underside and its lit side catches the light
    fdm = raf & (face == FD)
    fl_ = raf & (face == FL)
    P.add(fdm & (sh(fl_, 0, -1) | sh(fl_, 0, 1)), 1)
    P.add(fl_ & (sh(fdm, 0, -1) | sh(fdm, 0, 1)), 1)
    # dark crease where a rafter meets the roof boards
    cm = lab == CEIL
    P.add(cm & (sh(raf, 0, 1) | sh(raf, 0, -1)), -1)
    if ri == 0:                                                       # smoke-blackened over the furnace
        P.add(raf & (xb < HEARTH['x1'] + 10) & (fbm(xb / 30.0, D / 30.0, 6.0) < 0.6), -1)
    # wall plates
    pl = np.isin(lab, (11, 12))
    _box_wood(P, R, [11, 12], base={FD: 2, FL: 3, FR: 1}, along='D', seed=11.0)
    P.add(pl & (face == FD) & ~sh(np.isin(lab, (11, 12)) & (face == FD), -1, 0), -1)
    # back girder: face lit along the top arris, the underside dark, its shadow on the wall
    g = lab == 10
    _box_wood(P, R, [10], base={FF: 3, FD: 1}, along='x', seed=13.0)
    gs = girder_sag(ri)(xb)
    P.add(g & (face == FF) & (yb - gs < CEIL_Y + 1.2), 1)
    P.add(g & (face == FF) & (yb - gs > WALL_TOP - 1.6), -1)
    # corner posts and side-wall posts
    for pid, kind in ((13, 'post'), (14, 'post'), (15, 'spost'), (16, 'spost')):
        m = lab == pid
        _box_wood(P, R, [pid], base={FF: 2, FL: 3, FR: 1}, along='y', seed=pid * 1.1)
        fm = m & (face == FF)
        P.add(fm & ~sh(fm, 0, 1), 1)                                 # lit left arris
        P.add(fm & ~sh(fm, 0, -1) & sh(fm, 0, 1), -1)
        P.add(m & (yb > FLOOR - 6), -1)                              # damp, dark foot
    # the tie beam: an adzed log, rounded, scalloped facets catching the light, smoke-dark in the cook room
    t = lab == 17
    if t.any():
        tf = t & (face == FF)
        ty0, ty1 = TIE[ri]['y']
        sagv = _sag(ri)[17](xb)
        tt = np.clip((yb - ty0 - sagv) / (ty1 - ty0), 0, 1)
        b0 = 2 if ri == 0 else 3
        prof = np.select([tt < 0.12, tt < 0.3, tt < 0.62, tt < 0.86], [b0 - 1, b0, b0 + 1, b0], b0 - 1)
        P.fill(tf, 'wood', prof)
        lv = WG.levels(xb * 1.1, yb - ty0, 17.0 + ri, 14, ring=3.6, knots=True)
        P.add(tf & (lv <= -2), -1)
        # adze marks: rows of shallow scoops, each lit on its upper-left lip and dark at its foot
        rowp = np.floor((yb - ty0 - sagv) / 4.4)
        sc = np.mod(xb + 4.0 * rowp + 3 * hashf(rowp, ri), 11.0)
        P.add(tf & (sc < 1.3) & (tt > 0.12) & (tt < 0.86), 1)
        P.add(tf & (sc > 9.4) & (tt > 0.12) & (tt < 0.86), -1)
        bot_ = tf & ~sh(tf, -1, 0)
        P.fill(bot_, 'wood', b0 + 1)                                  # the lower arris
        P.fill(t & (face == FD), 'wood', b0 - 1)
        P.fill((lab == ROOFL) & sh(tf, 1, 0) & ~tf, 'wood', 0)         # tight under the roof
        # checking cracks along the log
        for (x0_, x1_, y_) in ((150, 300, 7), (390, 470, 4), (40, 110, 9)):
            seg = tf & (xb > x0_) & (xb < x1_) & (np.abs((yb - ty0 - sagv) - y_ - 1.2 * np.sin(xb / 23.0)) < 0.5)
            P.fill(seg, 'wood', 0)
            P.add(sh(seg, 1, 0) & tf & ~seg, 1)
        R['tie'] = t


# ---------------------------------------------------------------- side walls
def _side_walls(P, R, ri, rng):
    lab, D, yb, k = R['lab'], R['D'], R['yb'], R['k']
    m = (lab == LWALL) | (lab == RWALL)
    left = lab == LWALL
    band = np.digitize(yb, [WALL_TOP, RAIL[0], RAIL[1], WAINS[1], BASE[1]])
    dDx = np.abs(np.gradient(D, axis=1))
    up = m & (band == 1)
    # upper wall
    if ri == 3:
        P.fill(up, 'paper', 2)
        n = fbm(D / 20.0, yb / 24.0, 31.0 + left)
        P.fill(up & (n < 0.4), 'paper', 1)
        P.fill(up & (n > 0.68), 'paper', 3)
        P.add(up & (yb < TIE_Y4 + 18) & (bayer(SH, SW) < (TIE_Y4 + 18 - yb) / 12.0), -1)
        tie = up & (yb >= TIE_Y4) & (yb < TIE_Y4 + 9)
        P.fill(tie, 'wood', 3)
        P.fill(tie & (yb >= TIE_Y4 + 7), 'wood', 1)
    elif ri == 0:
        bw = up & left
        row = np.floor((yb - WALL_TOP) / 8).astype(int)
        brick = np.floor((D + (row % 2) * 9) / 18).astype(int)
        hb = hashf(brick, row, 3.0)
        P.fill(bw, 'red', 2)
        P.fill(bw & (hb < 0.35), 'red', 1)
        P.fill(bw & (hb > 0.8), 'copper', 1)
        P.add(bw & (sh(row, 1, 0) != row), 1)                         # lit top of each brick
        P.fill(bw & ((sh(row, -1, 0) != row) | (sh(brick, 0, 1) != brick)), 'stone', 1)
        _side_planks(P, R, up & ~left, ri, dDx)
    else:
        _side_planks(P, R, up, ri, dDx)
    rail = m & (band == 2)
    P.fill(rail, 'jade' if ri < 3 else 'wood', 2)
    P.fill(rail & (sh(band, 1, 0) != band), 'jade' if ri < 3 else 'wood', 4)
    P.fill(rail & (sh(band, -1, 0) != band), 'jade' if ri < 3 else 'wood', 0)
    wain = m & (band == 3)
    rowh = (WAINS[1] - WAINS[0]) / 3
    wr = np.floor((yb - WAINS[0]) / rowh).astype(int)
    joint = np.floor((D + wr * 37 + ri * 11) / 70).astype(int)
    if ri == 3:                                                        # cedar boards, vertical
        bj = np.floor((D + 3) / 13).astype(int)
        P.fill(wain, 'wood', 2 + (hashf(bj, 4.0) < 0.4))
        P.fill(wain & (sh(bj, 0, 1) != bj), 'wood', 0)
    else:
        P.fill(wain, 'wood', 2)
        lvw = WG.levels(D * 2.0 + wr * 37.0, np.mod(yb - WAINS[0], rowh), wr * 1.9 + joint * 0.7 + ri, rowh, ring=3.0)
        P.add(wain, _contrast(np.clip(lvw, -2, 1), dDx * 1.2))
        P.fill(wain & (sh(wr, 1, 0) != wr), 'wood', 3)
        P.fill(wain & (sh(wr, -1, 0) != wr), 'wood', 0)
        P.fill(wain & (sh(joint, 0, 1) != joint), 'wood', 0)
    base = m & (band >= 4)
    P.fill(base, 'wood', 1)
    P.fill(base & (sh(band, 1, 0) != band), 'wood', 3)
    # light: the left wall faces away from the light; both darken into the back corner and up top
    P.add(m & left, -1)
    P.add(m & (D < 7) & (bayer(SH, SW) < 1 - D / 7), -1)
    P.add(m & (yb < WALL_TOP + 8) & (bayer(SH, SW) < (WALL_TOP + 8 - yb) / 8), -1)


TIE_Y4 = RW.TIE_Y


def _side_planks(P, R, m, ri, dDx):
    D, yb = R['D'], R['yb']
    pl = np.floor((D + 5 + ri * 7) / 16).astype(int)
    hp = hashf(pl, ri + 11.0)
    P.fill(m, 'red', 2)
    P.fill(m & (hp < 0.3), 'red', 1)
    lv = WG.levels(yb * 1.0 + pl * 47.0, np.mod(D + 5 + ri * 7, 16), pl * 1.13 + ri, 16, ring=3.2)
    P.add(m & (lv <= -2), -1)
    # peeled to bare wood in places
    seg = np.floor((yb + hashf(pl, 3.0) * 40) / 34)
    fr = np.mod(yb + hashf(pl, 3.0) * 40, 34) / 34
    bare = m & (hashf(pl * 31 + seg, 21.0 + ri) < 0.18) & (fr > 0.2) & (fr < 0.8) & \
        (np.mod(D + 5 + ri * 7, 16) > 3) & (np.mod(D + 5 + ri * 7, 16) < 13)
    bare &= vnoise(D / 3.0, yb / 7.0, 5.0 + ri) > 0.35
    P.fill(bare, 'paper', 0)
    P.fill(bare & ~sh(bare, 1, 0), 'wood', 1)
    P.add(sh(bare, -1, 0) & m & ~bare, 1)
    seam = m & (sh(pl, 0, 1) != pl)
    P.fill(seam, 'red', 0)
    P.add(sh(seam, 0, 1) & m & ~seam, 1)


# ---------------------------------------------------------------- floor
WORN = {0: [(320, 280, 46), (230, 120, 30), (300, 20, 24)],
        1: [(320, 280, 60), (330, 60, 40)],
        2: [(320, 280, 60), (300, 60, 40)],
        3: [(300, 290, 44), (250, 150, 34), (420, 110, 30), (230, 40, 22)]}


def _floor(P, R, ri, rng):
    lab, xb, D, k = R['lab'], R['xb'], R['D'], R['k']
    m = lab == FLOORL
    bw = 22.0
    j = np.floor((xb - 6) / bw).astype(int)
    u = np.mod(xb - 6, bw)
    off = hashf(j, ri + 0.5) * 96
    seg = np.floor((D + off) / 96).astype(int)
    hseg = hashf(j, seg, ri + 1.7)
    base = np.where(hseg < 0.5, 3, np.where(hseg < 0.86, 2, 4))
    repl = m & (hseg > 0.955)                                       # a newer board let in
    P.fill(m, 'wood', base)
    lv = WG.levels(D * 1.4 + j * 41.0 + seg * 17.0, u, j * 1.31 + seg * 0.37 + ri * 5.0, bw, ring=3.0)
    # worn path: the finish gone, paler, the grain softened
    wp = np.zeros((SH, SW))
    pts = WORN[ri]
    for (a, b) in zip(pts[:-1], pts[1:]):
        ax, ad, aw = a
        bx_, bd, bw_ = b
        t = np.clip(((xb - ax) * (bx_ - ax) + (D - ad) * (bd - ad)) / ((bx_ - ax) ** 2 + (bd - ad) ** 2), 0, 1)
        px_, pd = ax + (bx_ - ax) * t, ad + (bd - ad) * t
        ww = aw + (bw_ - aw) * t
        wp = np.maximum(wp, 1 - np.hypot(xb - px_, (D - pd) * 0.7) / ww)
    wp += 0.35 * (fbm(xb / 26.0, D / 30.0, ri + 40.0) - 0.5)
    worn = m & (wp > 0.28)
    lvq = np.where(worn, np.clip(lv, -1, 0), np.clip(lv, -2, 1))
    P.add(m, lvq)
    P.add(worn, 1)
    P.add(worn & (wp > 0.55) & (base < 4), 1)
    P.fill(repl, 'wood', 4)
    P.add(repl, np.clip(lv, -1, 1))
    # gaps between boards, a lit arris on each board's left edge, shade on its right
    gap = m & (sh(j, 0, 1) != j)
    P.fill(gap, 'wood', 0)
    P.add(m & ~gap & sh(gap, 0, 1), 1)
    P.add(m & ~gap & sh(gap, 0, -1) & (k > 1.25), -1)
    # end joints across, the nearer board's end lit
    ej = m & (sh(seg, 1, 0) != seg) & ~gap
    P.fill(ej, 'wood', 0)
    P.add(m & sh(ej, 1, 0) & ~gap & ~ej, 1)
    # nails: a pair at each end of every board
    for jj in range(-2, 30):
        for sg in range(-1, 6):
            o = hashf(jj, ri + 0.5) * 96
            for dd, uu in ((sg * 96 - o + 3.5, 5.5), (sg * 96 - o + 3.5, 16.5), (sg * 96 - o - 3.5, 5.5),
                           (sg * 96 - o - 3.5, 16.5)):
                if dd < 2 or dd > 330:
                    continue
                x, y = screen_of(6 + jj * bw + uu, FLOOR, dd)
                xi, yi = int(x), int(y)
                if 0 <= xi < SW - 1 and 0 <= yi < SH and m[yi, xi]:
                    P.fill((XX == xi) & (YY == yi), 'stone', 1)
                    if yi > 0 and m[yi - 1, xi]:
                        P.fill((XX == xi) & (YY == yi - 1), 'wood', 0)
                    if R['k'][yi, xi] > 1.45:
                        P.fill((XX == xi + 1) & (YY == yi), 'stone', 3)
    # splits along the grain on some boards
    sp = m & (hashf(j, seg, 7.0) < 0.22) & (np.abs(u - 11 - 3 * np.sin(D * 0.05 + j)) < 0.5 / k) & \
        (np.mod(D + off, 96) > 20) & (np.mod(D + off, 96) < 70) & ~gap
    P.fill(sp, 'wood', 0)
    P.add(sh(sp, 1, 0) & m & ~sp, 1)
    # water stains, a dark ring at their rim
    for n in range(2):
        cx = 120 + rng.uniform(0, 400)
        cd = rng.uniform(40, 220)
        r = rng.uniform(16, 30)
        d = np.hypot((xb - cx) / r, (D - cd) / (r * 1.3)) + 0.25 * (vnoise(xb / 6.0, D / 6.0, cx) - 0.5)
        P.add(m & (d < 0.85), -1)
        P.add(m & (d >= 0.85) & (d < 1.0), -1)
    # dust and grime against the walls
    b = bayer(SH, SW)
    P.add(m & (D < 9) & (b < 1 - D / 9), -1)
    P.add(m & (D < 3), -1)
    ds = np.abs(xb - SW / 2) - (HALF - 12)
    P.add(m & (ds > 0) & (b < ds / 12), -1)
    if ri == 3:                                                       # broken and missing boards
        hole = np.zeros((SH, SW), bool)
        dd = np.mod(D + off, 96)
        for (hx, d0, d1) in ((196, 168, 214), (382, 122, 158), (404, 128, 150), (520, 200, 236)):
            jj = int((hx - 6) // bw)
            jag0 = 8 * hashf(np.floor(u / 2.4), jj, 1.0)              # splintered ends, sliver by sliver
            jag1 = 7 * hashf(np.floor(u / 2.1), jj, 2.0)
            hole |= m & (j == jj) & (D > d0 + jag0) & (D < d1 - jag1) & (u > 0.6) & (u < bw - 0.4)
        P.fill(hole, 'ink', 0)
        far_end = hole & ~sh(hole, 1, 0)                               # the broken end grain facing you
        P.fill(far_end, 'wood', 3)
        P.fill(sh(far_end, 1, 0) & hole & (k > 1.3), 'wood', 2)
        jo = hole & (np.abs(np.mod(D, 40) - 20) < 2.2) & ~far_end     # a joist down in the dark
        P.fill(jo, 'wood', 1)
        P.fill(jo & ~sh(jo, 1, 0), 'wood', 2)
        P.add(sh(hole, -1, 0) & m & ~hole, 1)                          # the near edge, lit
        P.add(sh(hole, 1, 0) & m & ~hole, -1)
        R['floor_hole'] = hole


def _under_table(P, R):
    """The floor under the prep table, in its shadow."""
    m = (R['lab'] == FLOORL) & (XX >= TABLE['x0'] + 4) & (XX < TABLE['x1'] - 4)
    P.add(m, -1)
    P.add(m & ((YY > TABLE['front'] + 6) | ((XX + YY) % 2 == 0)), -1)


# ---------------------------------------------------------------- back walls
def _back_wall(ri, rng, seed):
    P = Paint(SH, SW)
    x0, x1 = BX, SW - BX
    blk = (XX >= x0) & (XX < x1) & (YY >= ROOF_Y) & (YY < CEIL_Y)      # blocking between the rafter ends
    P.fill(blk, 'wood', 1)
    P.fill(blk & (YY < ROOF_Y + 2), 'wood', 0)
    P.fill(blk & (YY == CEIL_Y - 1), 'wood', 0)
    P.fill((XX >= x0) & (XX < x1) & (YY >= CEIL_Y) & (YY < WALL_TOP), 'ink', 0)   # the gap a sagging girder opens
    if ri < 3:
        clip = (XX >= x0) & (XX < x1) & (YY >= WALL_TOP) & (YY < RAIL[0])
        spans = RW.plank_wall(P, rng, x0, x1, WALL_TOP, RAIL[0], seed=seed)
        if ri == 0:
            RW.brick_wall(P, rng, x0, HEARTH['x1'] + 14, WALL_TOP, RAIL[0], plume_cx=(HEARTH['x0'] + HEARTH['x1']) / 2,
                          seed=seed)
            clip &= XX >= HEARTH['x1'] + 14
            spans = [s for s in spans if s[0] >= HEARTH['x1'] + 14]
        RW.plank_age(P, rng, spans, WALL_TOP, RAIL[0], clip, holes=1, patch=ri != 1, seed=seed)
        if ri == 2:                                                   # a ghost where a frame hung, its nail
            gx, gy, gw, gh = 360, 70, 30, 40
            g = (XX >= gx) & (XX < gx + gw) & (YY >= gy) & (YY < gy + gh)
            P.add(g & clip, -1)
            P.add(g & ~shrink(g) & clip & ((XX == gx) | (YY == gy)), -1)
            RW.nail(P, gx + gw // 2, gy - 8, rust=4)
        if ri == 1:                                                   # a fist-sized hole punched through
            hx, hy = 556, 156
            hole = ((XX - hx) / 5.2) ** 2 + ((YY - hy) / 6.5) ** 2 + 0.3 * np.sin(XX * 2.1 + YY) <= 1
            P.add(grow(hole, 1) & ~hole & (YY < hy), -1)
            P.fill(grow(hole, 1) & ~hole & (YY > hy + 2), 'red', 3)
            P.fill(hole, 'ink', 0)
            P.fill(hole & ~sh(hole, -1, 0), 'wood', 2)
        # the girder's shadow and grime above the rail
        b = bayer(SH, SW)
        gy = YY - girder_sag(ri)(XX)
        P.add(clip & (gy < WALL_TOP + 2), -1)
        P.add(clip & (gy >= WALL_TOP + 2) & (gy < WALL_TOP + 6) & (b < (WALL_TOP + 6 - gy) / 5), -1)
        P.add(clip & (YY > RAIL[0] - 7) & (b < (YY - RAIL[0] + 7) / 9), -1)
        RW.rail(P, rng, x0, x1)
        RW.wainscot(P, rng, x0, x1, seed=seed + 1)
        RW.baseboard(P, rng, x0, x1, seed=seed + 2)
    else:
        RW.plaster_wall(P, rng, x0, x1, seed=seed)
        RW.baseboard(P, rng, x0, x1, seed=seed + 2)
    return P


# ---------------------------------------------------------------- assembly
def _room(ri, rng):
    R = raycast(boxes_for(ri), _sag(ri), ceil_y=ROOF_Y)
    P = Paint(SH, SW)
    PB = _back_wall(ri, rng, seed=ri * 13.0 + 1)
    back = R['lab'] == BACK
    P.r[back], P.i[back] = PB.r[back], PB.i[back]
    _ceiling(P, R, ri, rng)
    _side_walls(P, R, ri, rng)
    _floor(P, R, ri, rng)
    if ri == 0:
        _under_table(P, R)
    _structure(P, R, ri, rng)
    return P, R


def bedroom_plaster(cv, R, rng):
    """Age the bedroom's back-wall plaster after everything else is down."""
    ox = 3 * SW
    a = cv.a[:, ox:ox + SW]
    P = Paint(SH, SW)
    from remake_room_kit import RID, RAMP_NAMES, ramp_idx
    idx = ramp_idx(a[..., :3])
    pap = np.zeros((SH, SW), bool)
    for c in ('paper1', 'paper2', 'paper3'):
        p = PAL[c]
        pap |= np.all(a[..., :3] == p, axis=2)
    pap &= (R['lab'] == BACK) & (a[..., 3] == 255) & (YY >= WALL_TOP) & (YY < RW.WAIN4)
    P.r[:] = -1
    P.fill(pap, 'paper', 2)
    RW.plaster_age(P, rng, BX, SW - BX, plaster=pap, seed=77.0)
    out = P.render()
    sel = P.r >= 0
    a[sel] = out[sel]
    cv.a[:, ox:ox + SW] = a


# ---------------------------------------------------------------- windows
LIGHT = np.array([-0.6, -0.8])


def _orient(region, opening, square=False):
    """Unit vector from the nearest opening pixel to each region pixel (outward normal) and the
    distance (chessboard distance for square, mitred corners)."""
    if square:
        d, ind = ndi.distance_transform_cdt(~opening, metric='chessboard', return_indices=True)
        d = d.astype(float)
    else:
        d, ind = ndi.distance_transform_edt(~opening, return_indices=True)
    iy, ix = ind
    oy = YYW - iy
    ox = XXW - ix
    n = np.hypot(ox, oy) + 1e-6
    return ox / n, oy / n, d


YYW, XXW = np.mgrid[0:H, 0:W].astype(float)


def _reveal(cv, near, far):
    """The wall's thickness inside an opening: jambs, head and sill, each lit by the way it faces."""
    rev = near & ~far
    ox, oy, _ = _orient(rev, far)
    lit = -(ox * LIGHT[0] + oy * LIGHT[1])        # face normal points back into the opening
    a = cv.a
    m1 = rev & (lit > 0.3)
    m2 = rev & (lit <= 0.3) & (lit > -0.3)
    m3 = rev & (lit <= -0.3)
    put(a, m1 & (oy > 0.5), 'wood4')               # the sill's top
    put(a, m1 & ~(oy > 0.5), 'wood3')
    put(a, m2, 'wood2')
    put(a, m3, 'wood1')
    put(a, rev & (oy < -0.5), 'wood0')             # the head, deep in shadow
    put(a, rev & sh(far, 1, 0) & ~far & (oy < -0.5), 'ink')
    a[near & far] = 0
    return near & far


def _frame(cv, opening, width, ramp, profile_lit, profile_dark, limit=None, square=False):
    """A moulded frame grown round an opening. profile_* give the tone at each step out from the
    opening (inner .. outer) for a face that turns to / away from the light."""
    ox, oy, d = _orient(None, opening, square)
    ring = (d > 0) & (d <= width + 0.5)
    if limit is not None:
        ring &= limit
    L = ox * LIGHT[0] + oy * LIGHT[1]               # >0: the outer bevel faces the light
    di = np.clip(np.ceil(d).astype(int) - 1, 0, width - 1)
    a = cv.a
    from pixel import RAMPS
    cs = np.array(RAMPS[ramp], np.uint8)
    pl, pd = np.array(profile_lit), np.array(profile_dark)
    t = np.where(L > 0.15, pl[di], np.where(L < -0.15, pd[di], (pl[di] + pd[di]) // 2))
    a[ring, :3] = cs[np.clip(t[ring], 0, len(cs) - 1)]
    a[ring, 3] = 255
    return ring, d, L


def _main_window(cv, rng):
    w = WIN_MAIN
    x0, y0, ww, hh = w['x'], w['y'], w['w'], w['h']
    vx, vy = vp(1)
    kf = 1 - WALL_T
    near = (XXW >= x0) & (XXW < x0 + ww) & (YYW >= y0) & (YYW < y0 + hh)
    fx0, fy0 = vx + (x0 - vx) * kf, vy + (y0 - vy) * kf
    fx1, fy1 = vx + (x0 + ww - vx) * kf, vy + (y0 + hh - vy) * kf
    far = (XXW + 0.5 >= fx0) & (XXW + 0.5 < fx1) & (YYW + 0.5 >= fy0) & (YYW + 0.5 < fy1)
    # sill first (the frame sits on it)
    sy = y0 + hh + 6
    sx0, sx1 = x0 - 20, x0 + ww + 20
    a = cv.a
    sill = (XXW >= sx0) & (XXW < sx1) & (YYW >= sy) & (YYW < sy + 10)
    shadow = (XXW >= sx0 + 2) & (XXW < sx1 + 2) & (YYW >= sy + 10) & (YYW < sy + 13)
    shift(a, shadow, -1)
    shift(a, shadow & (YYW == sy + 10), -1)
    top = sill & (YYW < sy + 5)
    put(a, top, 'wood4')
    lv = WG.levels(XXW * 1.0, (YYW - sy) * 2.0, 21.0, 10, ring=3.0)
    shift(a, top & (lv <= -2), -1)
    shift(a, top & (lv == 1), 1)
    put(a, sill & (YYW == sy), 'wood3')                              # the far edge, against the frame
    worn = top & (YYW >= sy + 1) & (np.abs(XXW - (x0 + ww / 2)) < 118 - 18 * vnoise(XXW / 9, YYW, 3))
    shift(a, worn, 1)
    face = sill & (YYW >= sy + 5)
    put(a, face, 'wood2')
    shift(a, face & (lv <= -2), -1)
    put(a, sill & (YYW == sy + 4), 'wood5')                          # the front arris catches the light
    put(a, sill & (YYW == sy + 5), 'wood3')
    put(a, sill & (YYW == sy + 8), 'wood1')
    put(a, sill & (YYW == sy + 9), 'wood0')
    put(a, sill & (XXW == sx0), 'wood4')
    put(a, sill & (XXW == sx1 - 1) & (YYW > sy), 'wood1')
    for cx_ in (x0 + 40, x0 + 210, x0 + 290):                         # dents and a chipped corner
        put(a, sill & (YYW == sy + 4) & (np.abs(XXW - cx_) < 2), 'wood3')
        put(a, sill & (YYW == sy + 5) & (np.abs(XXW - cx_) < 2), 'wood1')
    for bx in (x0 + 16, x0 + ww // 2 - 3, x0 + ww - 22):          # brackets under it
        for kk in range(9):
            ln = max(2, 8 - kk)
            put(a, (YYW == sy + 10 + kk) & (XXW >= bx) & (XXW < bx + ln), 'wood2')
            put(a, (YYW == sy + 10 + kk) & (XXW == bx), 'wood3')
            put(a, (YYW == sy + 10 + kk) & (XXW == bx + ln - 1), 'wood1')
            put(a, (YYW == sy + 10 + kk) & (XXW == bx + ln), 'wood0')
    # the lacquer frame, moulded (inner .. outer)
    ring, d, L = _frame(cv, near, 8, 'red', [0, 1, 1, 2, 3, 2, 4, 1], [0, 3, 4, 2, 2, 2, 1, 0],
                        limit=(YYW < sy + 1) | ~((XXW >= x0 - 8) & (XXW < x0 + ww + 8)), square=True)
    a[ring & (d > 7.5), :3] = PAL['wood0']
    # chips in the lacquer, a crack opened at the mitres
    for _ in range(9):
        side = rng.choice('tblr')
        if side in 'tb':
            cx_, cy_ = rng.randint(x0, x0 + ww - 10), (y0 - 5 if side == 't' else y0 + hh + 2)
        else:
            cx_, cy_ = (x0 - 5 if side == 'l' else x0 + ww + 2), rng.randint(y0, y0 + hh - 10)
        cw, ch = (rng.randint(3, 8), 3) if side in 'tb' else (3, rng.randint(3, 8))
        c = (XXW >= cx_) & (XXW < cx_ + cw) & (YYW >= cy_) & (YYW < cy_ + ch) & ring & (hashf(XXW, YYW, 2.0) < 0.85)
        put(a, c, 'wood3')
        put(a, c & ~sh(c, 1, 0), 'wood1')
        put(a, (sh(c, -1, 0) | sh(c, 0, -1)) & ring & ~c, 'red4')
    for (cx_, cy_, sx_, sy_) in ((x0 - 1, y0 - 1, -1, -1), (x0 + ww, y0 + hh, 1, 1)):
        for kk in range(7):
            put(a, (XXW == cx_ + sx_ * kk) & (YYW == cy_ + sy_ * kk), 'wood0')
    through = _reveal(cv, near, far)
    # the sash frame and the lattice, in the far plane
    fx0i, fy0i, fx1i, fy1i = int(round(fx0)), int(round(fy0)), int(round(fx1)), int(round(fy1))
    fw, fh = fx1i - fx0i, fy1i - fy0i

    def bar_v(cx, y_a, y_b, wdt=5):
        m = (XXW >= cx - wdt // 2) & (XXW < cx - wdt // 2 + wdt) & (YYW >= y_a) & (YYW < y_b)
        put(a, m, 'wood3')
        put(a, m & (XXW == cx - wdt // 2), 'wood4')
        put(a, m & (XXW == cx - wdt // 2 + 1), 'wood4')
        put(a, m & (XXW == cx - wdt // 2 + wdt - 1), 'wood1')
        a[m, 3] = 255
        return m

    def bar_h(cy, x_a, x_b, hgt=5):
        m = (YYW >= cy - hgt // 2) & (YYW < cy - hgt // 2 + hgt) & (XXW >= x_a) & (XXW < x_b)
        put(a, m, 'wood3')
        put(a, m & (YYW == cy - hgt // 2), 'wood5')
        put(a, m & (YYW == cy - hgt // 2 + hgt - 1), 'wood1')
        a[m, 3] = 255
        return m
    sash = through & ~((XXW >= fx0i + 3) & (XXW < fx1i - 3) & (YYW >= fy0i + 3) & (YYW < fy1i - 3))
    put(a, sash, 'wood2')
    put(a, sash & (YYW >= fy1i - 3), 'wood4')
    put(a, sash & (YYW < fy0i + 3), 'wood1')
    put(a, sash & (XXW >= fx1i - 3) & (YYW >= fy0i + 3) & (YYW < fy1i - 3), 'wood3')
    a[sash, 3] = 255
    tr = fy0i + 36
    cols = [fx0i + fw * kk // 4 for kk in range(1, 4)]
    for kk in range(1, 16):                                          # the small panes of the transom
        mx = fx0i + fw * kk // 16
        if any(abs(mx - c) < 5 for c in cols):
            continue
        m = (XXW >= mx) & (XXW < mx + 2) & (YYW >= fy0i + 3) & (YYW < tr - 2)
        put(a, m & (XXW == mx), 'wood4')
        put(a, m & (XXW == mx + 1), 'wood1')
        a[m, 3] = 255
    bar_h(fy0i + 19, fx0i + 3, fx1i - 3, 2)
    for c in cols:
        bar_v(c, fy0i + 3, fy1i - 3, 6)
    bar_h(tr, fx0i + 3, fx1i - 3, 6)
    for kk in range(4):                                              # a muntin across each sash
        px0, px1 = fx0i + fw * kk // 4 + 3, fx0i + fw * (kk + 1) // 4 - 3
        bar_h(fy0i + 87, px0, px1, 3)
    # one small pane of the transom broken and patched with paper, one crack in the glass
    pp = (XXW >= fx0i + fw * 9 // 16 + 2) & (XXW < fx0i + fw * 10 // 16) & (YYW >= fy0i + 21) & (YYW < tr - 3)
    pp &= a[..., 3] == 0
    put(a, pp, 'paper3')
    put(a, pp & (hashf(XXW, YYW, 3.0) < 0.2), 'paper2')
    put(a, pp & ~sh(pp, 1, 0), 'paper1')
    put(a, pp & ~sh(pp, 0, -1), 'paper2')
    a[pp, 3] = 255
    cx_, cy_ = fx0i + fw * 3 // 4 + 20, fy0i + 52
    for (dx_, dy_) in ((1, 1), (2, 1), (3, 2), (4, 4), (5, 5), (5, 6), (7, 7), (-1, 1), (-2, 3), (-3, 4), (-4, 6)):
        if a[cy_ + dy_, cx_ + dx_, 3] == 0:
            a[cy_ + dy_, cx_ + dx_] = (*PAL['cloud3'], 255)
    return through


def _round_window(cv, rng):
    w = WIN_ROUND
    cx, cy, r = w['cx'], w['cy'], w['r']
    vx, vy = vp(3)
    kf = 1 - WALL_T
    fcx, fcy, fr = vx + (cx - vx) * kf, vy + (cy - vy) * kf, r * kf
    near = np.hypot(XXW + 0.5 - cx, YYW + 0.5 - cy) <= r
    far = np.hypot(XXW + 0.5 - fcx, YYW + 0.5 - fcy) <= fr
    a = cv.a
    # plaster rim round the frame first (it is set into the wall)
    rim = (np.hypot(XXW + 0.5 - cx, YYW + 0.5 - cy) > r + 9) & (np.hypot(XXW + 0.5 - cx, YYW + 0.5 - cy) <= r + 11)
    ang = np.arctan2(YYW + 0.5 - cy, XXW + 0.5 - cx)
    put(a, rim, 'paper1')
    put(a, rim & (np.cos(ang - 0.93) > 0.3), 'paper0')               # shadow below-right of the ring
    ring, d, L = _frame(cv, near, 9, 'wood', [0, 1, 2, 3, 3, 4, 5, 4, 1], [0, 3, 4, 3, 3, 2, 2, 1, 0])
    inl = ring & (d > 4.2) & (d <= 5.2)                              # gold inlay
    put(a, inl, 'gold1')
    put(a, inl & (L > 0.2), 'gold2')
    put(a, inl & (L > 0.75), 'gold3')
    put(a, inl & (L < -0.5), 'gold0')
    put(a, ring & (d > 8.5), 'wood0')
    # cracks in the ring where the bent wood has split, and lacquer worn off the lower edge
    for a0 in (0.55, 2.4):
        for t in np.linspace(0, 1, 9):
            rr = r + 2 + t * 6
            xx_, yy_ = int(cx + math.cos(a0 + t * 0.06) * rr), int(cy + math.sin(a0 + t * 0.06) * rr)
            a[yy_, xx_] = (*PAL['wood0'], 255)
    through = _reveal(cv, near, far)
    # bamboo lattice in the far plane: canes shaded as cylinders, with nodes
    fcx_i, fcy_i = int(round(fcx)), int(round(fcy))
    inside = np.hypot(XXW + 0.5 - fcx, YYW + 0.5 - fcy) < fr

    def cane_v(gx, broken=None):
        m = inside & (XXW >= gx) & (XXW < gx + 3)
        if broken:
            m &= ~((YYW > broken[0]) & (YYW < broken[1]))
        put(a, m & (XXW == gx), 'paper3')
        put(a, m & (XXW == gx + 1), 'paper2')
        put(a, m & (XXW == gx + 2), 'paper0')
        nd = m & (np.mod(YYW - fcy_i + 7, 19) < 1)
        put(a, nd, 'wood2')
        put(a, sh(nd, 1, 0) & m & (XXW < gx + 2), 'paper4')
        a[m, 3] = 255

    def cane_h(gy):
        m = inside & (YYW >= gy) & (YYW < gy + 3)
        put(a, m & (YYW == gy), 'paper3')
        put(a, m & (YYW == gy + 1), 'paper2')
        put(a, m & (YYW == gy + 2), 'paper0')
        nd = m & (np.mod(XXW - fcx_i + 5, 23) < 1)
        put(a, nd, 'wood2')
        a[m, 3] = 255
    for gy in (fcy_i - 21, fcy_i + 19):
        cane_h(gy)
    for kk, gx in enumerate(range(fcx_i - 49, fcx_i + 50, 24)):
        cane_v(gx, broken=(fcy_i + 22, fcy_i + 30) if kk == 3 else None)
    # the snapped cane's ends, one hanging askew
    gx = fcx_i - 49 + 3 * 24
    a[fcy_i + 22, gx:gx + 3] = (*PAL['paper3'], 255)
    for t in range(7):
        a[fcy_i + 30 + t, gx + 1 + t // 3] = (*PAL['paper2'], 255)
        a[fcy_i + 30 + t, gx + 2 + t // 3] = (*PAL['paper0'], 255)
    # lashings where the canes cross
    for gy in (fcy_i - 21, fcy_i + 19):
        for gx in range(fcx_i - 49, fcx_i + 50, 24):
            if inside[gy + 1, gx + 1]:
                a[gy - 1:gy + 4, gx + 1] = (*PAL['wood2'], 255)
                a[gy + 1, gx - 1:gx + 4] = (*PAL['wood3'], 255)
                a[gy + 1, gx + 1] = (*PAL['wood1'], 255)
    return through


def bell_halfwidth(y):
    w = WIN_BELL
    if y < w['top'] or y >= w['bottom']:
        return -1
    if y >= w['spring']:
        t = (y - w['spring']) / (w['bottom'] - w['spring'])
        return w['hw'] + 2 * t * t
    t = (y + 0.5 - w['top']) / (w['spring'] - w['top'])
    if t < 0.28:
        g = 0.3 * (t / 0.28) ** 1.7
    else:
        g = 0.3 + 0.84 * math.sin((t - 0.28) / 0.72 * math.pi / 2)
    if t > 0.9:
        g -= (t - 0.9) / 0.1 * 0.14
    return w['hw'] * g


def _bell_window(cv, rng):
    w = WIN_BELL
    vx, vy = vp(2)
    kf = 1 - WALL_T
    near = np.zeros((H, W), bool)
    for y in range(w['top'], w['bottom']):
        hw = bell_halfwidth(y)
        near[y, int(round(w['cx'] - hw)):int(round(w['cx'] + hw))] = True
    far = np.zeros((H, W), bool)
    ys, xs = np.nonzero(near)
    far[np.round(vy + (ys - vy) * kf).astype(int), np.round(vx + (xs - vx) * kf).astype(int)] = True
    far = far | np.roll(far, 1, 1) | np.roll(far, 1, 0)
    far &= near | np.roll(near, -1, 1)
    a = cv.a
    sx0, sx1, sy = w['cx'] - w['hw'] - 14, w['cx'] + w['hw'] + 14, w['bottom']
    lim = YYW < sy
    ring, d, L = _frame(cv, near, 8, 'wood', [0, 1, 3, 4, 2, 3, 4, 1], [0, 3, 4, 2, 2, 1, 1, 0], limit=lim)
    inl = ring & (d > 3.4) & (d <= 4.4)
    put(a, inl, 'gold1')
    put(a, inl & (L > 0.2), 'gold3')
    put(a, inl & (L < -0.4), 'gold0')
    put(a, ring & (d > 7.5), 'ink')
    # finial
    fx_, fy_ = w['cx'], w['top'] - 11
    for (dx_, dy_, c) in ((0, 0, 'gold3'), (0, 1, 'gold2'), (-1, 1, 'gold3'), (1, 1, 'gold1'), (0, 2, 'gold1'),
                          (0, -1, 'gold2')):
        a[fy_ + dy_, fx_ + dx_] = (*PAL[c], 255)
    through = _reveal(cv, near, far)
    # a deep sill, worn pale in the middle, on two brackets
    sill = (XXW >= sx0) & (XXW < sx1) & (YYW >= sy) & (YYW < sy + 8)
    put(a, sill, 'wood3')
    put(a, sill & (YYW < sy + 4), 'wood4')
    put(a, sill & (YYW == sy + 3), 'wood5')
    put(a, sill & (YYW >= sy + 6), 'wood1')
    put(a, sill & (YYW == sy + 7), 'wood0')
    put(a, sill & (YYW >= sy + 1) & (YYW < sy + 3) & (np.abs(XXW - w['cx']) < 34), 'wood5')
    put(a, sill & (XXW == sx0), 'wood4')
    put(a, sill & (XXW == sx1 - 1), 'wood1')
    for bx in (sx0 + 6, sx1 - 12):
        for kk in range(7):
            ln = max(2, 6 - kk)
            put(a, (YYW == sy + 8 + kk) & (XXW >= bx) & (XXW < bx + ln), 'wood2')
            put(a, (YYW == sy + 8 + kk) & (XXW == bx), 'wood3')
            put(a, (YYW == sy + 8 + kk) & (XXW == bx + ln), 'red0')
    return through


# ---------------------------------------------------------------- cobwebs, moss, vines
def cobweb(a, x, y, size, corner='tl', seed=0):
    """A corner web: a few spokes from the corner and two or three catch threads sagging between
    them, some broken; a fleck of dust in the angle. Thin and pale, a shade off the wall behind."""
    sx = 1 if corner in ('tl', 'bl') else -1
    sy = 1 if corner in ('tl', 'tr') else -1
    r_ = random.Random(seed + x * 7 + y)
    spokes = sorted([0.06, 1.5] + [r_.uniform(0.3, 1.25) for _ in range(2)])
    lite, dark = np.array(PAL['stone3']), np.array(PAL['stone2'])

    def setp(px_, py_):
        px_, py_ = int(round(px_)), int(round(py_))
        if 0 <= px_ < W and 0 <= py_ < H and a[py_, px_, 3] == 255:
            bg = a[py_, px_, :3].astype(int)
            a[py_, px_, :3] = dark if bg.sum() > lite.sum() + 30 else lite
    for ang in spokes:
        L = size * r_.uniform(0.75, 1.0)
        for t in np.linspace(0.08, 1, int(L * 1.3)):
            setp(x + sx * math.cos(ang) * L * t, y + sy * math.sin(ang) * L * t)
    for r in (size * 0.34, size * 0.62, size * 0.88)[:2 + (size > 12)]:
        for i in range(len(spokes) - 1):
            if r_.random() < 0.22:
                continue                                              # a broken thread
            a0, a1 = spokes[i], spokes[i + 1]
            for t in np.linspace(0, 1, int(r * (a1 - a0) * 1.6) + 3):
                ang = a0 + (a1 - a0) * t
                rr = r * (1 - 0.18 * math.sin(math.pi * t))
                setp(x + sx * math.cos(ang) * rr, y + sy * math.sin(ang) * rr)
    for (i, j) in ((0, 0), (1, 0), (0, 1)):
        setp(x + sx * i, y + sy * j)
    if size > 10:                                                     # one strand hanging free
        ang = spokes[1]
        ex, ey = x + sx * math.cos(ang) * size * 0.62, y + sy * math.sin(ang) * size * 0.62
        for t in range(int(size * 0.45)):
            setp(ex + sx * 0.15 * t, ey + t)


def _webs(cv, rng):
    a = cv.a
    for ri in range(4):
        ox = ri * SW
        cobweb(a, ox + BX + 9, WALL_TOP + 1, 17, 'tl')
        cobweb(a, ox + SW - BX - 10, WALL_TOP + 1, 13, 'tr')
        cobweb(a, ox + 14, 21, 22, 'tl', seed=ri)                      # high in the front corners
        cobweb(a, ox + SW - 15, 21, 16, 'tr', seed=ri + 9)
    wx, wy = WIN_MAIN['x'], WIN_MAIN['y']
    cobweb(a, wx - 7, wy - 7, 9, 'tl')
    cobweb(a, WIN_ROUND['cx'] - 50, WIN_ROUND['cy'] - 30, 7, 'tl')


def _moss(cv, rng, R4):
    lush = (1.6, 0.8, 1.0, 1.4)
    for ri in range(4):
        ox = ri * SW
        bx0, bx1 = ox + BX + 8, ox + SW - BX - 8
        g = lush[ri]
        sp = lambda a_, b_: (int(a_ / g), int(b_ / g))
        moss.along(cv, rng, bx0 + 2, bx1 - 2, BASE[0], 'ledge', every=sp(10, 52), size=(10, 30), height=(3, 8))
        moss.along(cv, rng, bx0 + 2, bx1 - 2, FLOOR + 1, 'creep', every=sp(18, 70), size=(16, 40), height=(3, 6))
        if ri < 3:
            moss.along(cv, rng, bx0 + 10, bx1 - 10, RAIL[0], 'ledge', every=sp(60, 160), size=(8, 20), height=(3, 5))
        moss.hang_curtain(cv, rng, bx0 + 4, bx1 - 4, WALL_TOP, depth=(5, 15))
        for cx in (bx0, bx1):
            moss.patches(cv, rng, (cx - 8, 160, cx + 8, 258), int(3 * g), size=(7, 13))
        moss.patches(cv, rng, (bx0 + 12, 228, bx1 - 12, 254), int(3 * g), size=(8, 18))
    # moss creeping in at the windows: cushions on the sills, hanging over their fronts, up the jambs
    sy = WIN_MAIN['y'] + WIN_MAIN['h'] + 6
    moss.along(cv, rng, WIN_MAIN['x'] - 18, WIN_MAIN['x'] + WIN_MAIN['w'] + 18, sy + 1, 'ledge', every=(14, 50),
               size=(12, 30), height=(4, 8), spores=0.6)
    moss.along(cv, rng, WIN_MAIN['x'] - 14, WIN_MAIN['x'] + WIN_MAIN['w'] + 14, sy + 9, 'hang', every=(20, 70),
               size=(8, 18), height=(4, 9))
    for (x_, y_) in ((WIN_MAIN['x'] - 8, WIN_MAIN['y'] + WIN_MAIN['h'] - 36), (WIN_MAIN['x'] + WIN_MAIN['w'] + 1,
                                                                             WIN_MAIN['y'] + WIN_MAIN['h'] - 24)):
        moss.clump(cv, rng, x_, y_, 7, 18, 'wall')
    moss.along(cv, rng, WIN_BELL['cx'] - WIN_BELL['hw'] - 12, WIN_BELL['cx'] + WIN_BELL['hw'] + 12, WIN_BELL['bottom'] + 1,
               'ledge', every=(10, 34), size=(12, 24), height=(4, 7), spores=0.5)
    moss.along(cv, rng, WIN_BELL['cx'] - WIN_BELL['hw'] - 10, WIN_BELL['cx'] + WIN_BELL['hw'] + 10, WIN_BELL['bottom'] + 8,
               'hang', every=(16, 50), size=(8, 16), height=(3, 8))
    moss.ring(cv, rng, WIN_ROUND['cx'], WIN_ROUND['cy'], WIN_ROUND['r'] + 9, 20, 160, 8, size=(8, 16))
    moss.ring(cv, rng, WIN_ROUND['cx'], WIN_ROUND['cy'], WIN_ROUND['r'] + 2, 40, 140, 5, size=(6, 10))
    # round the bedroom's roof gaps
    g = R4.get('roof_gap')
    if g is not None:
        edge = g & ~sh(g, -1, 0)
        ys, xs = np.nonzero(edge)
        for i in range(0, len(ys), max(1, len(ys) // 8)):
            moss.clump(cv, rng, 3 * SW + xs[i] - 4, ys[i] + 1, rng.randint(8, 14), rng.randint(5, 12), 'hang')


def _vines(cv, rng):
    from shapes import vine
    fl = [('paper4', 'gold3'), ('purp3', 'gold2'), ('pink3', 'gold3')]
    for ri in range(4):
        ox = ri * SW
        pts = [(ox + BX + 12, WALL_TOP + 1)] + [(ox + BX + 12 + kk * 88 + (kk * 37) % 20, WALL_TOP + 1 + (kk % 2))
                                                for kk in range(1, 6)] + [(ox + SW - BX - 12, WALL_TOP + 1)]
        vine(cv, rng, pts, flowers=fl, density=0.4, flower_rate=0.08)
        vine(cv, rng, [(ox + BX + 9, WALL_TOP + 2), (ox + BX + 9, 120), (ox + BX + 10, 168 - ri * 10)],
             flowers=fl, density=0.5)
    wx, wy, ww_ = WIN_MAIN['x'], WIN_MAIN['y'], WIN_MAIN['w']
    vine(cv, rng, [(wx - 12, WALL_TOP + 3), (wx - 13, wy + 30), (wx - 12, wy + 76)], flowers=fl, density=0.65)
    vine(cv, rng, [(wx + ww_ + 12, WALL_TOP + 3), (wx + ww_ + 13, wy + 50), (wx + ww_ + 12, wy + 96)],
         flowers=fl, density=0.65)


# ---------------------------------------------------------------- build
def build_shell(seed=7):
    rng = random.Random(seed)
    cv = Canvas(W, H)
    rooms = []
    for ri in range(4):
        P, R = _room(ri, random.Random(seed * 100 + ri))
        cv.a[:, ri * SW:(ri + 1) * SW] = P.render()
        rooms.append(R)
    bedroom_plaster(cv, rooms[3], random.Random(seed + 77))
    _main_window(cv, rng)
    _round_window(cv, rng)
    _bell_window(cv, rng)
    _webs(cv, random.Random(seed + 5))
    _vines(cv, random.Random(seed + 6))
    _moss(cv, random.Random(seed + 101), rooms[3])
    cv.a = despeckle_in(cv.a, cv.a[..., 3] == 255)
    cv.rooms = rooms
    return cv


if __name__ == '__main__':
    import sys
    import time
    t = time.time()
    cv = build_shell()
    print('shell', time.time() - t)
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/shell.png'
    cv.save(out)
