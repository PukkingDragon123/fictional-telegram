"""The teahouse beyond the counter, seen from the brewer's place: the seating room.

It is further away and in shade, so it is painted with lower-contrast 'far' ramps and less
detail than the bench (value and detail fall off with distance - no blur on pixel art):

  back wall   dark wainscot planks, the teal rail, red-painted vertical boards, the girder;
              the big window (the outside parallax layers show through its panes) with its
              mullions, sill and green curtains tied back; a hanging scroll and menu plaques.
  side walls  the same boards receding; on the right a doorway hung with an indigo noren.
  ceiling     boards running to the vanishing point, cross beams.
  floor       a sliver of planks by the back wall, low tables and cushions.
  a post      at the right, framing the customer's place.
  the stool   the customer's seat across the counter: a round wooden stool with a thick indigo
              cushion, tied with a cord (empty: the game seats its customers here).
"""
import math
import numpy as np

import brew_station_kit as K
from brew_station_kit import W, H, F, VPX, VPY, Yh, proj, BAYER4
import woodgrain as WG

ZB = 4.0                       # back wall
HW = 2.6                       # half width of the room
CEIL = 2.6
WIN = dict(x0=-1.3, x1=1.3, h0=0.93, h1=2.1)
POST = dict(x=1.55, z=2.3, w=0.13)
STOOL = dict(x=0.02, z=2.0, r=0.17, seat_h=0.70, cushion=0.075)


def _pal(name):
    return np.array(K.ramp(name), np.uint8)


def _boards_v(u, v, w, seed, ramp, base, contrast=0.8, gap=True):
    """vertical boards on a wall: u across (m), v up (m). Returns index array."""
    bi = np.floor(u / w)
    fu = u / w - bi
    tone = (K.hash2(bi, seed, 1.0) - 0.5) * 1.2
    g = WG.levels(v * 260 + bi * 37, fu * w * 260, seed + bi, w * 260, ring=3.0, knots=True, contrast=contrast)
    idx = base + tone + g * 0.6
    if gap:
        idx = np.where(fu < 0.06, base - 2, idx)
        idx = np.where((fu > 0.06) & (fu < 0.12), idx + 0.6, idx)
    return idx


def _boards_h(u, v, hgt, seed, base, contrast=0.8):
    bi = np.floor(v / hgt)
    fv = v / hgt - bi
    tone = (K.hash2(bi, seed, 2.0) - 0.5) * 1.1
    g = WG.levels(u * 240 + bi * 53, fv * hgt * 240, seed + bi * 3, hgt * 240, ring=3.2, knots=True, contrast=contrast)
    idx = base + tone + g * 0.6
    idx = np.where(fv > 0.92, base - 2, idx)
    idx = np.where(fv < 0.1, idx + 0.7, idx)
    return idx


def wall_paint(u, h, xx, yy, seed, win=None):
    """Back/side wall colour: wainscot (h < 0.86), teal rail, red boards, girder. Returns rgba."""
    out = np.zeros(u.shape + (4,), np.uint8)
    fw, fr, ft = _pal('farwood'), _pal('farred'), _pal('farteal')
    d = BAYER4[yy % 4, xx % 4] * 0.5
    low = h < 0.84
    i = np.clip(np.floor(_boards_h(u, h, 0.16, seed, 2.6) + d), 0, 5).astype(int)
    out[low, :3] = fw[i[low]]
    rail = (h >= 0.84) & (h < 0.9)
    ri = np.where(h > 0.885, 3, np.where(h < 0.85, 0, 2))
    ri = np.clip(ri + ((xx // 9) % 7 == 0), 0, 3)
    out[rail, :3] = ft[ri[rail]]
    up = (h >= 0.9) & (h < CEIL - 0.16)
    i2 = np.clip(np.floor(_boards_v(u, h, 0.21, seed + 5, 'farred', 2.4) + d), 0, 4).astype(int)
    out[up, :3] = fr[i2[up]]
    # paint worn through to the wood here and there
    worn = up & (WG.noise2(u * 9, h * 7, seed + 2.0) > 0.78)
    out[worn, :3] = fw[np.clip(i2[worn] + 1, 0, 5)]
    gird = h >= CEIL - 0.16
    gi = np.where(h > CEIL - 0.03, 1, np.where(h < CEIL - 0.14, 0, 2))
    gi = np.clip(gi + (WG.noise2(u * 30, h * 30, 1.0) > 0.7), 0, 5)
    out[gird, :3] = fw[gi[gird]]
    out[..., 3] = 255
    # moss along the rail and under the girder (old house)
    mo = (((h > 0.9) & (h < 0.93)) | ((h > CEIL - 0.19) & (h < CEIL - 0.16))) & (WG.noise2(u * 14, h, seed + 9.0) > 0.66)
    out[mo, :3] = _pal('sage')[2]
    return out


def room_layer(layer, outside_rect):
    """Paint the far room into `layer`. outside_rect is filled in with the window opening."""
    yy, xx = np.mgrid[0:H, 0:W]
    # ---- back wall (frontal)
    sc = F / ZB
    U = (xx + 0.5 - VPX) / sc
    Hh = K.EYE - (yy + 0.5 - VPY) / sc
    back = (np.abs(U) <= HW) & (Hh >= 0) & (Hh <= CEIL)
    rg = wall_paint(U, Hh, xx, yy, 3.0)
    win = (U > WIN['x0']) & (U < WIN['x1']) & (Hh > WIN['h0']) & (Hh < WIN['h1'])
    fw = _pal('farwood')
    # window frame: a 7 cm surround, mullions in three bays and a transom
    fr = back & (U > WIN['x0'] - 0.07) & (U < WIN['x1'] + 0.07) & (Hh > WIN['h0'] - 0.07) & (Hh < WIN['h1'] + 0.07) & ~win
    fi = np.where(Hh > WIN['h1'], 3, np.where(U < WIN['x0'], 4, np.where(U > WIN['x1'], 2, 3)))
    fi = np.where(Hh < WIN['h0'], 5, fi)
    rg[fr, :3] = fw[fi[fr]]
    bay = (WIN['x1'] - WIN['x0']) / 3
    mull = win & ((np.abs(((U - WIN['x0']) % bay)) < 0.035) | (np.abs(((U - WIN['x0']) % bay) - bay) < 0.035))
    tr_h = WIN['h0'] + (WIN['h1'] - WIN['h0']) * 0.7
    tran = win & (np.abs(Hh - tr_h) < 0.03)
    # small upper lights: lattice in the transom row
    lat = win & (Hh > tr_h) & ((np.abs(((U - WIN['x0']) % (bay / 3)) - bay / 6) < 0.012))
    bars = mull | tran | lat
    bi = np.where(np.abs(((U - WIN['x0']) % bay)) < 0.012, 5, 3)
    rg[bars, :3] = fw[np.clip(bi[bars], 0, 5)]
    glass = win & ~bars
    rg[glass] = 0
    # the sill: a lit top edge projecting into the room
    sill = back & (Hh < WIN['h0'] - 0.035) & (Hh > WIN['h0'] - 0.075) & (np.abs(U) < 1.45)
    rg[sill, :3] = fw[np.where(Hh[sill] > WIN['h0'] - 0.05, 5, 3)]
    rg[~back] = 0
    m = rg[..., 3] > 0
    nrm = np.zeros((H, W, 3))
    nrm[..., 2] = -1
    P = np.dstack([U, (yy + 0.5 - VPY) / sc, np.full((H, W), ZB)])
    kind = np.ones((H, W), np.int16)
    layer.put_box(0, 0, rg, z=np.where(m, ZB, np.inf), n=nrm, p=P, mask=m)
    outside_rect['mask'] = glass
    ys, xs = np.nonzero(win)
    outside_rect['box'] = (int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1))
    # hanging scroll left of the window, menu plaques right of it
    _scroll(layer, -1.95, 1.05, 0.34, 0.9)
    _plaques(layer, 1.62, 1.25)
    _curtains(layer)
    # ---- side walls
    for side in (-1, 1):
        Ps, ok = K.plane(0, 0, W, H, (1, 0, 0), side * HW)
        Zs, Ys = Ps[..., 2], Ps[..., 1]
        hs = K.EYE - Ys
        m = ok & (Zs > 1.2) & (Zs < ZB) & (hs >= 0) & (hs <= CEIL)
        if not m.any():
            continue
        rgs = wall_paint(Zs * side, hs, xx, yy, 7.0 + side)
        # side walls are in deeper shade
        for (y, x) in zip(*np.nonzero(m & ((xx + yy) % 3 == 0))):
            K.step_px(rgs, y, x, -1)
        if side > 0:
            _doorway(rgs, Zs, hs, m, xx, yy)
        rgs[~m] = 0
        n2 = np.zeros((H, W, 3))
        n2[..., 0] = -side
        layer.put_box(0, 0, rgs, z=np.where(m, Zs, np.inf), n=n2, p=Ps, mask=m)
    # ---- floor and ceiling
    Pf, ok = K.plane(0, 0, W, H, (0, 1, 0), K.EYE)
    Xf, Zf = Pf[..., 0], Pf[..., 2]
    fl = ok & (Zf > 1.2) & (Zf < ZB) & (np.abs(Xf) < HW)
    bi = np.floor(Zf / 0.17)
    g = WG.levels(Xf * 200 + bi * 41, (Zf / 0.17 - bi) * 34, 4.0 + bi, 34, ring=3.0, contrast=0.8)
    fi = np.clip(np.floor(2.4 + g * 0.6 + (K.hash2(bi, 1.0) - 0.5) + BAYER4[yy % 4, xx % 4] * 0.5), 0, 5).astype(int)
    fi = np.where((Zf / 0.17 - bi) < 0.08, 0, fi)
    rf = np.zeros((H, W, 4), np.uint8)
    rf[fl, :3] = fw[fi[fl]]
    rf[fl, 3] = 255
    nf = np.zeros((H, W, 3))
    nf[..., 1] = -1
    layer.put_box(0, 0, rf, z=np.where(fl, Zf, np.inf), n=nf, p=Pf, mask=fl)
    Pc, ok = K.plane(0, 0, W, H, (0, 1, 0), Yh(CEIL))
    Xc, Zc = Pc[..., 0], Pc[..., 2]
    ce = ok & (Zc > 0.5) & (Zc < ZB) & (np.abs(Xc) < HW)
    # boards running away from you, cross beams every 0.9 m
    bw = 0.2
    bxi = np.floor(Xc / bw)
    ci = np.clip(np.floor(1.6 + (K.hash2(bxi, 2.0) - 0.5) * 1.2 + BAYER4[yy % 4, xx % 4] * 0.4
                          + WG.noise2(Xc * 30, Zc * 6, 3.0) * 0.8), 0, 5).astype(int)
    ci = np.where((Xc / bw - bxi) < 0.08, 0, ci)
    rc = np.zeros((H, W, 4), np.uint8)
    rc[ce, :3] = fw[ci[ce]]
    rc[ce, 3] = 255
    nc = np.zeros((H, W, 3))
    nc[..., 1] = 1
    layer.put_box(0, 0, rc, z=np.where(ce, Zc, np.inf), n=nc, p=Pc, mask=ce)
    for zb in (2.2, 3.1):
        _beam(layer, zb)
    _post(layer)
    _tables(layer)


def _beam(layer, zb):
    """a cross beam under the ceiling (box along X), seen from below-front"""
    S = K.Sculpt()
    S.box((0.0, Yh(CEIL - 0.08), zb), (HW, 0.08, 0.07), rnd=0.01, mat=1)
    g = S.trace((0.0, Yh(CEIL - 0.08), zb), HW + 0.2, steps=90)
    rgba, idx, v = K.style(g, {1: dict(ramp='farwood', amb=0.3, kd=0.7, ao=0.3)})
    yy, xx = np.mgrid[0:g['h'], 0:g['w']]
    gl = WG.levels(g['p'][..., 0] * 220, (g['p'][..., 1]) * 220, zb, 30, ring=3.0, contrast=0.7)
    i2 = np.clip(idx + np.round(gl * 0.6).astype(int), 0, 5)
    pal = _pal('farwood')
    rgba[g['hit'], :3] = pal[i2[g['hit']]]
    K.g_place(layer, g, rgba)


def _post(layer):
    S = K.Sculpt()
    p = POST
    S.box((p['x'], Yh(CEIL / 2), p['z']), (p['w'] / 2, CEIL / 2 + 0.2, p['w'] / 2), rnd=0.006, mat=1)
    g = S.trace((p['x'], Yh(1.3), p['z']), 1.6, steps=90)
    rgba, idx, v = K.style(g, {1: dict(ramp='farwood', amb=0.35, kd=0.75, ao=0.2)})
    gl = WG.levels(g['p'][..., 1] * 260, (g['p'][..., 0] + g['p'][..., 2]) * 260, 9.0, 30, ring=2.5, contrast=0.8)
    i2 = np.clip(idx + np.round(gl * 0.7).astype(int), 0, 5)
    pal = _pal('farwood')
    rgba[g['hit'], :3] = pal[i2[g['hit']]]
    # a paper charm (ofuda) nailed to the post, and an old notch
    cx, cy = proj(p['x'] - p['w'] / 2, Yh(1.55), p['z'] - p['w'] / 2)
    for dy in range(9):
        for dx in range(4):
            K.put(rgba, int(cy) + dy - g['y0'], int(cx) + 4 + dx - g['x0'], 'washi3' if dy > 0 else 'washi2')
    for dy in (2, 4, 6):
        K.put(rgba, int(cy) + dy - g['y0'], int(cx) + 5 - g['x0'], 'shu2')
        K.put(rgba, int(cy) + dy - g['y0'], int(cx) + 6 - g['x0'], 'shu1')
    K.g_place(layer, g, rgba)


def _scroll(layer, X, h0, w, hgt):
    """a hanging scroll: brocade mount, an ink-painted mountain on pale silk"""
    sc = F / (ZB - 0.02)
    x0, y0 = proj(X - w / 2, Yh(h0 + hgt), ZB - 0.02)
    x1, y1 = proj(X + w / 2, Yh(h0), ZB - 0.02)
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    rg = layer.rgba
    for y in range(y0, y1):
        for x in range(x0, x1):
            t = (y - y0) / max(1, y1 - y0)
            inner = (x0 + 2 <= x < x1 - 2) and (y0 + 4 <= y < y1 - 5)
            if inner:
                c = 'washi2' if (x + y) % 7 else 'washi1'
            else:
                c = 'jade1' if (x + 2 * y) % 5 else 'jade0'
            K.put(rg, y, x, c)
        if y in (y0, y1 - 1):
            for x in range(x0 - 1, x1 + 1):
                K.put(rg, y, x, 'farwood4' if y == y0 else 'farwood3')
    # ink mountain + moon
    mx = (x0 + x1) // 2
    for k in range(-6, 7):
        top = y0 + 10 + abs(k) * 1.4 + (2 if k in (-2, 3) else 0)
        for y in range(int(top), y1 - 6):
            if (y - top) < 2 or (x0 + 2 <= mx + k < x1 - 2 and (y + k) % 3 == 0):
                K.put(rg, y, mx + k, 'ink' if (y - top) < 2 else 'washi0')
    K.put(rg, y0 + 7, mx + 4, 'shu3')
    K.put(rg, y0 + 7, mx + 5, 'shu3')
    # cord to the nail
    for k in range(4):
        K.put(rg, y0 - 1 - k, mx - 1 - k // 2, 'twine1')
        K.put(rg, y0 - 1 - k, mx + 1 + k // 2, 'twine1')
    K.put(rg, y0 - 5, mx, 'iron4')


def _plaques(layer, X, h):
    """three wooden menu plaques hung on cords (rune text in white)"""
    rg = layer.rgba
    for k, (dx, ln, c) in enumerate(((0.0, 0.5, 'farwood4'), (0.22, 0.42, 'farwood5'), (0.44, 0.55, 'farwood4'))):
        x0, y0 = proj(X + dx, Yh(h + 0.62), ZB - 0.02)
        x1, y1 = proj(X + dx + 0.15, Yh(h + 0.62 - ln), ZB - 0.02)
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        for y in range(y0, y1):
            for x in range(x0, x1):
                cc = c
                if x == x0:
                    cc = 'farwood5'
                if x == x1 - 1 or y == y1 - 1:
                    cc = 'farwood2'
                K.put(rg, y, x, cc)
        for y in range(y0 + 3, y1 - 3, 3):
            if (y + k) % 2 == 0 or True:
                K.put(rg, y, x0 + 2, 'washi4')
                K.put(rg, y, x0 + 3 + (y % 2), 'washi3')
                K.put(rg, y + 1, x0 + 3, 'washi4')
        K.put(rg, y1 - 3, x0 + 2, 'shu3')
        for kk in range(3):
            K.put(rg, y0 - 1 - kk, (x0 + x1) // 2, 'twine1')


def _curtains(layer):
    """green curtains tied back at each side of the window: gathered folds, a tie-back cord"""
    rg = layer.rgba
    jade = _pal('jade')
    for side in (-1, 1):
        Xo = WIN['x0'] if side < 0 else WIN['x1']
        for y in range(H):
            hh = K.EYE - (y + 0.5 - VPY) / (F / (ZB - 0.05))
            if hh > WIN['h1'] + 0.08 or hh < WIN['h0'] - 0.18:
                continue
            # width of the gathered curtain: full at the top, pinched at the tie (h 1.25), flaring below
            t = (WIN['h1'] + 0.08 - hh)
            tie = 1.25
            if hh > tie:
                wd = 0.32 - 0.2 * (1 - (hh - tie) / (WIN['h1'] + 0.08 - tie)) ** 1.4
            else:
                wd = 0.12 + 0.17 * min(1, (tie - hh) / 0.3) ** 0.7
            xa = Xo - (wd if side < 0 else 0.05) + (0.08 if side < 0 else 0)
            xb = Xo + (0.05 if side < 0 else wd) - (0 if side < 0 else 0.08)
            if side < 0:
                xa, xb = Xo - 0.06 - wd * 0.35, Xo - 0.06 + wd * 0.65
            else:
                xa, xb = Xo + 0.06 - wd * 0.65, Xo + 0.06 + wd * 0.35
            pa = proj(xa, 0, ZB - 0.05)[0]
            pb = proj(xb, 0, ZB - 0.05)[0]
            for x in range(int(pa), int(pb) + 1):
                f = (x - pa) / max(1, pb - pa)
                fold = math.sin(f * math.pi * (4.0 if hh > tie else 3.0) + side * 0.6)
                i = int(np.clip(2.2 + fold * 1.3 + (0.6 if side > 0 else 0) - (0.8 if f > 0.9 or f < 0.06 else 0) +
                                BAYER4[y % 4, x % 4] * 0.5, 0, 5))
                if abs(hh - tie) < 0.025:
                    K.put(rg, y, x, 'gold2' if (x + y) % 3 else 'gold1')
                    continue
                c = jade[i]
                rg[y, x, :3] = c
                rg[y, x, 3] = 255
            if abs(hh - (WIN['h0'] - 0.17)) < 0.012:
                for x in range(int(pa), int(pb) + 1):
                    K.put(rg, y, x, 'gold2' if x % 2 else 'gold3')
        # the rod across the top
    x0 = proj(WIN['x0'] - 0.45, 0, ZB - 0.06)[0]
    x1 = proj(WIN['x1'] + 0.45, 0, ZB - 0.06)[0]
    yr = proj(0, Yh(WIN['h1'] + 0.11), ZB - 0.06)[1]
    for x in range(int(x0), int(x1)):
        K.put(rg, int(yr), x, 'gold3')
        K.put(rg, int(yr) + 1, x, 'gold1')
    for x in (int(x0) - 1, int(x1)):
        for d in range(-1, 3):
            K.put(rg, int(yr) + d, x, 'gold2')


def _doorway(rgs, Zs, hs, m, xx, yy):
    """an opening in the right wall, an indigo noren hanging half way down it"""
    d = m & (Zs > 2.75) & (Zs < 3.45) & (hs < 1.95)
    rgs[d, :3] = _pal('farwood')[0]
    jamb = m & (((Zs > 2.7) & (Zs <= 2.75)) | ((Zs >= 3.45) & (Zs < 3.5))) & (hs < 2.0)
    rgs[jamb, :3] = _pal('farwood')[3]
    lint = m & (Zs > 2.7) & (Zs < 3.5) & (hs >= 1.95) & (hs < 2.02)
    rgs[lint, :3] = _pal('farwood')[4]
    ind = _pal('indigo')
    nor = d & (hs > 1.32)
    panel = np.floor((Zs - 2.75) / 0.175)
    fpos = (Zs - 2.75) / 0.175 - panel
    ii = np.clip(np.floor(1.6 + np.sin(fpos * math.pi) * 0.9 + BAYER4[yy % 4, xx % 4] * 0.4), 0, 4).astype(int)
    ii = np.where(fpos < 0.07, 0, ii)
    rgs[nor, :3] = ind[ii[nor]]
    # a white crest (a tea leaf) across the middle panels
    crest = nor & (np.hypot((Zs - 3.1) / 0.09, (hs - 1.62) / 0.1) < 1) & ~(np.hypot((Zs - 3.12) / 0.06, (hs - 1.6) / 0.07) < 1)
    rgs[crest, :3] = _pal('washi')[3]


def _tables(layer):
    """two low tables by the back wall, a cushion at each, a small vase on one"""
    for (X, Z) in ((-1.55, 3.62), (1.45, 3.6)):
        S = K.Sculpt()
        S.box((X, Yh(0.33), Z), (0.38, 0.018, 0.26), rnd=0.008, mat=1)
        for sx in (-1, 1):
            for sz in (-1, 1):
                S.box((X + sx * 0.32, Yh(0.16), Z + sz * 0.2), (0.025, 0.16, 0.025), mat=2)
        g = S.trace((X, Yh(0.25), Z), 0.6, steps=90)
        rgba, idx, v = K.style(g, {1: dict(ramp='farwood', amb=0.3, kd=0.8, lift=1), 2: dict(ramp='farwood', amb=0.2, kd=0.6)})
        K.g_place(layer, g, rgba)
    # a stoneware vase with a branch of plum blossom on the right table
    S = K.Sculpt()
    S.upright_cone((1.6, Yh(0.35), 3.62), 0.045, 0.03, 0.11, rnd=0.01, mat=1)
    S.ell((1.6, Yh(0.40), 3.62), (0.05, 0.045, 0.05), mat=1)
    g = S.trace((1.6, Yh(0.42), 3.62), 0.12)
    rgba, idx, v = K.style(g, {1: dict(ramp='celadon', amb=0.3, kd=0.8, spec=0.05)})
    K.g_place(layer, g, rgba)
    x, y = proj(1.6, Yh(0.47), 3.62)
    rg = layer.rgba
    for k, (dx, dy) in enumerate(((0, 0), (1, -1), (1, -2), (2, -3), (2, -4), (3, -5), (-1, -2), (-2, -3), (-2, -4))):
        K.put(rg, int(y) + dy, int(x) + dx, 'farwood1')
    for (dx, dy) in ((2, -5), (4, -6), (-3, -5), (1, -3), (3, -4)):
        K.put(rg, int(y) + dy, int(x) + dx, 'pink2')
        K.put(rg, int(y) + dy - 1, int(x) + dx, 'pink3')
    # zabuton cushions on the floor beside the tables
    for (X, Z, c) in ((-1.0, 3.55, 'indigo'), (2.0, 3.5, 'shu'), (-2.1, 3.5, 'indigo')):
        S = K.Sculpt()
        S.box((X, Yh(0.05), Z), (0.25, 0.04, 0.25), rnd=0.035, mat=1)
        g = S.trace((X, Yh(0.05), Z), 0.4, steps=80)
        rgba, idx, v = K.style(g, {1: dict(ramp=c, amb=0.25, kd=0.7, lift=-1 if c == 'shu' else 0)})
        K.g_place(layer, g, rgba)


def stool_layer(layer):
    """the customer's stool and cushion (sits across the counter, centred on the brew spot)"""
    s = STOOL
    S = K.Sculpt()
    X, Z = s['x'], s['z']
    hs = s['seat_h']
    # seat: a thick round of elm with a rounded edge
    S.upright_cyl((X, Yh(hs - 0.045), Z), s['r'], 0.045, rnd=0.012, mat=1)
    # three splayed legs (only their tops show over the counter, but they cast the right shadow)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.4
        S.cap((X + 0.09 * math.cos(a), Yh(hs - 0.05), Z + 0.09 * math.sin(a)),
              (X + 0.15 * math.cos(a), Yh(0.0), Z + 0.15 * math.sin(a)), 0.02, 0.016, mat=1)
    # the cushion: a plump disc, tufted in the middle, a cord round its waist
    S.ell((X, Yh(hs + s['cushion'] * 0.5), Z), (s['r'] * 0.98, s['cushion'] * 0.55, s['r'] * 0.98), mat=2)
    S.cut('ell', (X, Yh(hs + s['cushion'] * 1.08), Z), (0.03, 0.02, 0.03), mat=3)
    S.tor((X, Yh(hs + s['cushion'] * 0.45), Z), s['r'] * 0.93, 0.0065, mat=4)
    g = S.trace((X, Yh(hs), Z), 0.36, steps=120)
    mats = {1: dict(ramp='wood', amb=0.25, kd=0.9, rim=0.2), 2: dict(ramp='indigo', amb=0.22, kd=1.0, wrap=0.3, rim=0.15),
            3: dict(ramp='indigo', amb=0.05, kd=0.6), 4: dict(ramp='gold', amb=0.2, kd=0.9)}
    rgba, idx, v = K.style(g, mats)
    # quilting: the cushion is stitched in eight segments, a button tuft in the middle
    P = g['p']
    ang = np.arctan2(P[..., 2] - Z, P[..., 0] - X)
    rad = np.hypot(P[..., 2] - Z, P[..., 0] - X)
    seg = (np.abs(((ang + math.pi) / (2 * math.pi) * 8) % 1 - 0.5) > 0.45) & (g['mat'] == 2) & (rad > 0.035) & (rad < s['r'] * 0.86)
    for (y, x) in zip(*np.nonzero(seg)):
        K.step_px(rgba, y, x, -1)
    g, rgba = K.pad_box(g, rgba, 1)
    out = K.outline_into(g, rgba)
    K.g_place(layer, g, out)
    ax, ay = proj(X, Yh(hs + s['cushion']), Z)
    return dict(seat=(int(round(ax)), int(round(ay))))
