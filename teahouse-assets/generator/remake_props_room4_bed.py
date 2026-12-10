"""Remake of the silk bed (room 4), at the pack's own pixel size (264 x 124 of art, as before).

A low bed of old lacquered wood with a torii-style headboard and brass fittings. The silk is modelled as
before - the quilt on top a height field, the front a row of hanging folds with rounded crests and sharp
creases, lit with a diffuse and a tight specular term and snapped to the ramps - and on it now: the
quilting, a diamond lattice of sunken running stitches; plum blossoms embroidered with five lit petals and
a dark heart; gold piping and border. The turned-down head shows the gold lining over a cream silk sheet,
creased where it was slept in, and a small buckwheat pillow in indigo ticking. The thick futon underneath
is in striped ticking with its tufts. The frame: wood grain under worn red lacquer (chipped along the
arrises, bare wood showing), a red inlay line, brass corner plates engraved with a cloud scroll and
pinned with domed nails, brass shoes on the feet, a brass finial on the foot post, the kasagi rail with its
upturned ends and brass caps; a crack in the rail and dust along its top. The hanging folds sway and the
sheen slides across them (12 frames)."""
import math
import random
import numpy as np

import remake_props_room24_kit as K
from remake_props_room24_kit import rprop, put, new, fill, paste
import silk_bed as SB

W, H = 266, 126                  # the art + 1 px margin each side
O = 1                            # offset of the old art coordinates
TB, TF = SB.TB, SB.TF
MX0, MX1 = SB.MX0, SB.MX1
FOLD, FLAP, DEPTH = SB.FOLD, SB.FLAP, SB.DEPTH
SILK, LINING, SHEET, THREAD = SB.SILK, SB.LINING, SB.SHEET, SB.THREAD
_n, _shade = SB._n, SB._shade
_h_quilt, _h_sheet, _normal_top, _y_top = SB._h_quilt, SB._h_sheet, SB._normal_top, SB._y_top
_fold_f, _hem = SB._fold_f, SB._hem
SILK_IDX = {K.rgb(c): i for i, c in enumerate(SILK[0])}


def _blossom(u, v):
    """Embroidered plum blossoms on a staggered grid (u, v in world units): 'c' heart, 'p' petal (lit),
    'q' petal (shaded side), 'e' a dark outline stitch between petals."""
    row = math.floor(v / 17)
    cu = (math.floor((u - (17 if row % 2 else 0)) / 34) + 0.5) * 34 + (17 if row % 2 else 0)
    cv_ = (row + 0.5) * 17
    du, dv = u - cu, (v - cv_) * 0.9
    r = math.hypot(du, dv)
    if r < 0.9:
        return 'c'
    if r > 4.0:
        return None
    a = math.atan2(dv, du)
    petal = abs(((a + math.pi / 2) / (2 * math.pi / 5) + 0.5) % 1 - 0.5)
    if r < 4.0 - petal * 4.4:
        if petal > 0.36 and r > 1.6:
            return 'e'
        return 'p' if (du + dv) < 0.5 else 'q'
    return None


def _quilt_line(u, v):
    """A diamond lattice of quilting stitches (sunken running stitches) in world units."""
    a = (u + v * 2.0) % 24
    b = (u - v * 2.0) % 24
    on = (a < 0.7) or (b < 0.7)
    dash = (int(u) % 3) != 0
    return on and dash


def _px(cv, x, y, c):
    put(cv, x + O, y + O, c)


def _bedding(a, ph):
    """The quilt, sheet, lining and futon (old silk_bed._bedding, with quilting, petals and ticking)."""
    def px_(x, y, c):
        put(a, x + O, y + O, c)
    # futon front face: striped ticking, the sheet's turned-over edge, tufts
    for x in range(MX0, MX1):
        for y in range(TF, 84):
            c = 'paper2'
            if x % 6 == 0 and y > TF + 6:
                c = 'paper1'                                          # the ticking's thin stripe
            if y == TF + 6:
                c = 'paper3'
            elif y >= 82:
                c = 'paper1'
            px_(x, y, c)
        if (x - MX0) % 14 == 7:                                       # tufts: a dimple, lit on its lower lip
            px_(x, TF + 10, 'paper0'); px_(x + 1, TF + 10, 'paper1'); px_(x, TF + 11, 'paper3')
    N = 110
    for k in range(N, -1, -1):
        d = k / N
        for x in range(MX0 - 2, MX1):
            if x < FOLD + 4 * d:
                h = _h_quilt(x, d)
                n = _normal_top(_h_quilt, x, d)
                mat = SILK
                uu, vv = x, d * DEPTH * 0.5
                b = _blossom(uu, vv)
                sunk = False
                if 0.05 <= d <= 0.1 or 0.16 <= d <= 0.19:
                    mat = THREAD
                elif b in ('p', 'q'):
                    mat = THREAD
                elif b == 'c':
                    mat = SILK
                    sunk = True
                elif b == 'e':
                    mat = SILK
                elif _quilt_line(uu, vv) and d > 0.2:
                    sunk = True
            else:
                hs = lambda xx, dd: _h_sheet(xx, dd) + 0.35 * math.exp(-((xx - 205 - 6 * dd) / 3.5) ** 2) * dd \
                    + 0.3 * math.exp(-((xx - 226 + 4 * dd) / 4.0) ** 2) * (1 - dd)
                h = hs(x, d)
                n = _normal_top(hs, x, d)
                mat = SHEET
                sunk = False
                b = None
            y = _y_top(x, d, h)
            c = _shade(n, mat, amb=0.05 * (1 - d) - (0.18 if b == 'q' else 0))
            if sunk:
                rr = K.LOOKUP.get(K.rgb(c))
                if rr:
                    c = K.RAMPS[rr[0]][max(0, rr[1] - 2)]
            px_(x, int(round(y)), c)
            px_(x, int(round(y)) + 1, c)
    # the sheet hangs a little over the front edge
    for x in range(FOLD, MX1):
        y0 = int(round(_y_top(x, 0, _h_sheet(x, 0))))
        for y in range(y0, TF + 6):
            s = (y - y0) / 6
            ph_ = math.radians(90 * min(1, (y - y0 + 1) / 4))
            fx = 0.6 * math.cos(0.3 * x)
            n = _n((-fx * math.sin(ph_), math.cos(ph_), math.sin(ph_)))
            px_(x, y, _shade(n, SHEET, amb=-0.1 * s))
        px_(x, TF + 6, 'paper1')
    # the quilt spills over the front edge in folds
    for x in range(MX0 - 3, FOLD + 1):
        y0 = _y_top(x, 0, _h_quilt(x, 0))
        hem = _hem(x, ph)
        for y in range(int(round(y0)), int(round(hem)) + 1):
            s = max(0.0, (y - y0) / (hem - y0))
            phi = math.radians(90 * min(1.0, (y - y0 + 1) / 6))
            f, fx = _fold_f(x, s, ph)
            n = _n((-fx * math.sin(phi), math.cos(phi) - 0.12 * s, math.sin(phi)))
            mat = SILK
            hr = int(round(hem))
            if y >= hr or y == hr - 3:
                mat = THREAD
            crease = max(0.0, 1 - f / 1.2) if s > 0.15 else 0.0
            c = _shade(n, mat, amb=-0.12 * s - 0.3 * crease)
            # blossoms carry on down the drop, squeezed by the folds
            if mat is SILK and 0.2 < s < 0.85:
                bb = _blossom(x + fx * 2, 40 + y * 1.7)
                if bb in ('p', 'q') and crease < 0.6:
                    c = _shade(n, THREAD, amb=-0.12 * s - 0.3 * crease - (0.15 if bb == 'q' else 0))
            px_(x, y, c)
        if x % 3 == 0:
            px_(x, int(round(hem)) + 1, 'red0')
        if x % 7 == 3:                                               # a loose gold thread at the piping
            px_(x, int(round(hem)) + 1, 'gold1')
    for y in range(TF, int(round(_hem(FOLD, ph)))):
        px_(FOLD + 1, y, 'gold1' if y % 4 else 'gold2')
    # turned-down flap: the lining on top, crease toward the head
    for k in range(int(N * 0.95), -1, -1):
        d = k / N
        xc = FOLD + 4 * d
        x0 = xc - FLAP + 2.5 * math.sin(d * 5.5) + 2 * (1 - d)
        for x in range(int(x0), int(xc) + 1):
            t = (x - x0) / max(1, xc - x0)
            h = _h_quilt(x, d) + 1.0 + (1.2 * (t - 0.6) / 0.4 if t > 0.6 else 0)
            roll = max(0.0, (t - 0.72) / 0.28)
            n = _n((roll * 1.4 + 0.35 * math.sin(d * 9 + t * 2), 1.0 - roll * 0.3, 0.3 * math.cos(d * 7)))
            mat = SILK if roll > 0.82 else LINING
            y = _y_top(x, d, h)
            c = _shade(n, mat)
            px_(x, int(round(y)), c)
            px_(x, int(round(y)) + 1, c)
        ly = int(round(_y_top(int(x0) - 1, d, _h_quilt(int(x0) - 1, d)))) + 1
        px_(int(x0) - 1, ly, 'red0')
    for x in range(FOLD - FLAP + 2, FOLD + 2):
        t = (x - (FOLD - FLAP + 2)) / FLAP
        y0 = _y_top(x, 0, _h_quilt(x, 0) + 1.6)
        drop = 2 + 9 * t ** 1.4
        for y in range(int(round(y0)), int(round(TF + drop)) + 1):
            phi = math.radians(90 * min(1.0, (y - y0 + 1) / 5))
            n = _n((0.25 * math.sin(phi), math.cos(phi), math.sin(phi)))
            px_(x, y, _shade(n, LINING, amb=-0.1))
        px_(x, int(round(TF + drop)) + 1, 'red0')
    # a small buckwheat pillow at the head: indigo ticking, a lit top, its weight sinking into the sheet
    pm = K.ell(W, H, 220 + O, 52 + O, 13, 6.2)
    X, Y = K.grid(W, H)
    n = K.dome_normals(pm, R=6)
    v = K.lambert(n, amb=0.2)
    stripe = ((X - O) % 4) == 0
    K.paint_v(a, pm & ~stripe, v, ['paper1', 'paper2', 'paper3', 'paper4'], cuts=[0.35, 0.55, 0.78])
    K.paint_v(a, pm & stripe, v, ['indigo0', 'indigo1', 'indigo2', 'indigo3'], cuts=[0.35, 0.55, 0.78])
    for x in range(210 + O, 231 + O):
        put(a, x, 57 + O, 'paper1')                                   # its shadow pressed into the sheet
    for (x, y, c) in ((206, 51, 'paper2'), (206, 53, 'paper1'), (205, 52, 'paper2'), (233, 51, 'paper2'), (234, 52, 'paper1')):
        put(a, x + O, y + O, c)                                       # the tied ends


def _frame_back(a, rng):
    def board(x, y, w, h, along, base, seed, **kw):
        K.board(a, x + O, y + O, w, h, along, base=base, seed=seed, **kw)
    # back post and kumiko panel of the headboard
    board(250, 4, 9, TB + 14, 'v', 2, 41.0)
    pm = K.rect(W, H, 244 + O, 12 + O, 7, TB + 4)
    fill(a, pm, 'wood0')
    for y in range(14, TB + 14, 6):
        for x in range(244, 251):
            _px(a, x, y, 'wood2')
            _px(a, x, y + 1, 'wood1')
    for x in (246, 249):
        for y in range(12, TB + 16):
            _px(a, x, y, 'wood2')
    # platform rail: lacquer over wood, a red inlay line, chips along the arris
    board(4, 84, 240, 14, 'h', 2, 7.3)
    for x in range(4, 244):
        _px(a, x, 84, 'wood4'); _px(a, x, 85, 'wood3')
        _px(a, x, 89, 'red2' if (x // 9) % 7 else 'wood2')            # the inlay, worn through in places
        _px(a, x, 90, 'red0')
        _px(a, x, 96, 'wood1'); _px(a, x, 97, 'wood0')
    for (cx_, ln) in ((40, 5), (118, 3), (170, 6)):                    # chips off the top arris, bare wood
        for i in range(ln):
            _px(a, cx_ + i, 84, 'wood5'); _px(a, cx_ + i, 85, 'wood4')
    for i in range(14):                                               # a crack along the rail
        _px(a, 96 + i, 92 + (i > 7), 'wood0')
    for x0 in (4, 228):                                               # brass corner plates
        m = K.rect(W, H, x0 + O, 84 + O, 16, 14)
        K.dome(a, m, ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], R=3, profile='flat', amb=0.3,
               spec_pow=30, spec_cols=['white'], spec_thr=0.93)
        for (dx, dy) in ((2, 2), (12, 2), (2, 10), (12, 10)):
            _px(a, x0 + dx, 84 + dy, 'gold4'); _px(a, x0 + dx + 1, 84 + dy, 'gold2')
            _px(a, x0 + dx, 85 + dy, 'gold1'); _px(a, x0 + dx + 1, 85 + dy, 'gold0')
        for dx in range(5, 11):                                       # engraved cloud scroll
            _px(a, x0 + dx, 90 + (1 if dx in (6, 9) else 0), 'gold1')
        _px(a, x0 + 5, 89, 'gold1'); _px(a, x0 + 10, 89, 'gold1')
        _px(a, x0 + 3, 95, 'teal2'); _px(a, x0 + 4, 96, 'teal1')       # verdigris
    # feet with brass shoes
    for x0 in (6, 230):
        board(x0, 98, 12, SB.H - 98, 'v', 2, x0 * 0.13)
        m = K.rect(W, H, x0 - 1 + O, SB.H - 5 + O, 14, 5)
        K.dome(a, m, ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], R=2, profile='flat', amb=0.3)


def _frame_front(a, rng):
    def board(x, y, w, h, along, base, seed, **kw):
        K.board(a, x + O, y + O, w, h, along, base=base, seed=seed, **kw)
    # footboard post: chamfered, red lacquer band, brass collar, cap and finial
    board(0, 30, 12, SB.H - 30, 'v', 3, 11.1, chips=2, rng=rng)
    for y in range(30, SB.H):
        _px(a, 0, y, 'wood5'); _px(a, 1, y, 'wood4'); _px(a, 10, y, 'wood1'); _px(a, 11, y, 'wood0')
    for y in range(40, 43):
        for x in range(12):
            _px(a, x, y, ('red3', 'red2', 'red0')[y - 40] if x < 10 else 'red0')
    _px(a, 8, 41, 'wood3'); _px(a, 9, 41, 'wood2')                     # lacquer chipped off the band
    for (yy, hh, rx) in ((24, 6, 7.4), (19, 5, 4.6), (16, 3, 2.4)):
        m = K.rect(W, H, int(6 - rx) + O, yy + O, int(2 * rx), hh)
        K.dome(a, m, ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], R=2.5, amb=0.25, spec_pow=30,
               spec_cols=['white'], spec_thr=0.9)
    # headboard front post
    board(236, 8, 11, SB.H - 8, 'v', 2, 23.4, chips=2, rng=rng)
    for y in range(8, SB.H):
        _px(a, 236, y, 'wood4'); _px(a, 237, y, 'wood3'); _px(a, 246, y, 'wood0'); _px(a, 245, y, 'wood1')
    for y in range(20, 23):
        for x in range(236, 247):
            _px(a, x, y, ('red3', 'red2', 'red0')[y - 20])
    # kasagi: the top rail with upturned ends and brass caps; dust along its top
    for x in range(230, 264):
        t = (x - 247) / 17
        lift = int(round(3.2 * t ** 4))
        top = 2 - lift
        for y in range(top, 8):
            c = 'wood2' if y > top + 1 else 'wood3'
            _px(a, x, y, c)
        _px(a, x, top, 'wood5' if x % 5 else 'paper2'); _px(a, x, top + 1, 'wood4'); _px(a, x, 7, 'wood0')
        if x % 6 == 2:
            _px(a, x, top + 3, 'wood1')
    for (x0, y0) in ((228, -1), (260, -1)):
        m = K.rect(W, H, x0 + O, max(0, y0 + O), 4, 5)
        K.dome(a, m, ['gold0', 'gold1', 'gold2', 'gold3', 'gold4'], R=1.5, amb=0.3)
    for x in range(234, 249):
        _px(a, x, 8, 'wood2'); _px(a, x, 9, 'wood1'); _px(a, x, 10, 'wood0')


@rprop('silk_bed', anchor='none')
def silk_bed():
    out = []
    n = 12
    for f in range(n):
        rng = random.Random(77)
        ph = 0.32 * math.sin(2 * math.pi * f / n)
        a = new(W, H)
        _frame_back(a, rng)
        _bedding(a, ph)
        bed = K.rect(W, H, MX0 - 3 + O, TB - 4 + O, MX1 - MX0 + 3, 60)
        cleaned = K.AP.despeckle(a)
        a[bed] = cleaned[bed]
        _frame_front(a, rng)
        a = K.finish(a)
        rec = np.zeros((132, 269, 4), np.uint8)
        paste(rec, a, 3, 0)
        out.append(rec)
    return out
