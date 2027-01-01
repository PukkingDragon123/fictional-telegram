"""The teahouse beyond the counter, seen from the brewer's place: the seating room.

It is further away and in shade, so it is painted with lower-contrast 'far' ramps and less
detail than the bench (value and detail fall off with distance - no blur on pixel art):

  back wall   dark wainscot planks, the teal rail, red-painted vertical boards, the girder;
              the big window (the outside parallax layers show through its panes) with its
              mullions, sill and green curtains tied back; a hanging scroll and menu plaques.
  side walls  the same boards receding; on the right a doorway hung with an indigo noren.
  floor       a sliver of planks.
  window seat built in under the window: a panelled front, a woven mat, cushions in three cloths.
  a post      at the right, framing the customer's place.
  the stool   the customer's seat across the counter: a round wooden stool with a thick indigo
              cushion, tied with a cord (empty: the game seats its customers here).
"""
import math
import numpy as np

import brew_station_kit as K
from brew_station_kit import W, H, F, Yh, proj, BAYER4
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
    P, okb = K.plane(0, 0, W, H, (0, 0, 1), ZB)
    U, Hh = P[..., 0], K.EYE - P[..., 1]
    back = okb & (np.abs(U) <= HW) & (Hh >= 0) & (Hh <= CEIL)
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
    # ---- floor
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
    _post(layer)
    _window_seat(layer)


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


def hang(layer, u0, h1, w, hgt, paint, Z=ZB - 0.02):
    """something flat hung on the back wall: paint(tex, x pixels, y pixels) draws it face on, at the size it
    is seen; then it is looked at from where the camera stands"""
    s = K.scale_at(u0 + w / 2, Yh(h1 - hgt / 2), Z)
    tw, th = int(round(w * s)), int(round(hgt * s))
    tex = np.zeros((th, tw, 4), np.uint8)
    paint(tex, tw, th)
    P, ok = K.plane(0, 0, W, H, (0, 0, 1), Z)
    x = np.floor((P[..., 0] - u0) / w * tw)
    y = np.floor((h1 - K.EYE + P[..., 1]) / hgt * th)
    m = ok & (x >= 0) & (y >= 0) & (x < tw) & (y < th)
    out = np.zeros((H, W, 4), np.uint8)
    out[m] = tex[y[m].astype(int), x[m].astype(int)]
    on = out[..., 3] > 0
    n = np.zeros((H, W, 3))
    n[..., 2] = -1
    layer.put_box(0, 0, out, z=np.where(on, Z, np.inf), n=n, p=P, mask=on)


def _scroll(layer, X, h0, w, hgt):
    """a hanging scroll: brocade mount, an ink-painted mountain on pale silk"""
    def paint(t, tw, th):
        for y in range(6, th):
            for x in range(1, tw - 1):
                inner = 3 <= x < tw - 3 and 15 <= y < th - 12
                line = (x in (2, tw - 3) and 14 <= y < th - 11) or (y in (14, th - 12) and 2 <= x < tw - 2)
                c = ('washi2' if K.hash2(x, y) > 0.14 else 'washi1') if inner else 'gold2' if line else \
                    ('jade2' if (x + 2 * y) % 6 == 0 else 'jade1' if (x + y) % 4 else 'jade0')
                K.put(t, y, x, c)
        for x in range(tw):
            K.put(t, 6, x, 'farwood5'); K.put(t, 7, x, 'farwood2')
            K.put(t, th - 3, x, 'farwood5'); K.put(t, th - 2, x, 'farwood3'); K.put(t, th - 1, x, 'farwood1')
        mx = tw // 2
        # three ranges in ink, the far ones in thinner ink, mist left bare between them
        for (cx, top, slope, c, c2) in ((mx + 5, 24, 1.5, 'washi1', 'washi1'), (mx - 3, 30, 1.9, 'farwood3', 'washi0'),
                                        (mx + 2, 44, 1.2, 'ink', 'farwood2')):
            for x in range(4, tw - 4):
                y0 = int(top + abs(x - cx) * slope + 2.2 * math.sin(x * 1.7 + top))
                for y in range(y0, min(y0 + 15, th - 13)):
                    k = y - y0
                    if k < 2 or (x + k * 2) % 5 == 0 and k < 10:
                        K.put(t, y, x, c if k < 2 else c2)
        for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 1), (1, 2), (0, 2), (-1, 1)):
            K.put(t, 19 + dy, tw - 9 + dx, 'shu3')
        for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1), (0, 2)):
            K.put(t, th - 17 + dy, 5 + dx, 'shu2')
        for k in range(6):
            K.put(t, 5 - k, mx - 1 - k, 'twine1' if k < 5 else 'iron4') if k < 0 else None
            K.put(t, k, mx + (k - 0), 'twine1')
            K.put(t, k, mx - (k - 0), 'twine1')
    hang(layer, X - w / 2, h0 + hgt, w, hgt, paint)


def _plaques(layer, X, h):
    """wooden menu boards hung on cords: a brushed name down each, the price in red below"""
    rng = np.random.default_rng(4)
    for k, ln in enumerate((0.52, 0.44, 0.56, 0.48)):
        def paint(t, tw, th, k=k):
            for y in range(4, th):
                for x in range(tw):
                    g = WG.noise2(x * 0.5, y * 0.12, 3.0 + k)
                    c = 'farwood5' if x == 0 or y == 4 else 'farwood1' if x == tw - 1 or y == th - 1 else \
                        'farwood4' if g > 0.4 else 'farwood3'
                    K.put(t, y, x, c)
            y = 8
            m = tw // 2
            while y < th - 11:
                for (dx, dy) in [[(-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (0, 1), (0, 2), (-2, 3), (2, 3)],
                                 [(-1, 0), (1, 0), (-2, 1), (0, 1), (2, 1), (0, 2), (-1, 3), (1, 3)],
                                 [(0, 0), (-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1), (-1, 2), (1, 2), (-2, 3)]][int(rng.integers(3))]:
                    K.put(t, y + dy, m + dx, 'washi3' if dy < 2 else 'washi2')
                y += 6
            for dx in (-1, 0, 1):
                K.put(t, th - 6, m + dx, 'shu3'); K.put(t, th - 4, m + dx, 'shu3')
            for q in range(4):
                K.put(t, q, tw // 2 - 3 + q, 'twine1'); K.put(t, q, tw // 2 + 3 - q, 'twine1')
        hang(layer, X + k * 0.2, h + 0.62, 0.145, ln, paint)


def _curtains(layer):
    """green curtains tied back at each side of the window: gathered folds, a tie-back cord, a hem"""
    jade, tie = _pal('jade'), 1.25
    top, bot, w = WIN['h1'] + 0.08, WIN['h0'] - 0.18, 0.5
    for side in (-1, 1):
        def paint(t, tw, th, side=side):
            for y in range(th):
                hh = top - (y + 0.5) / th * (top - bot)
                if hh > tie:
                    wd = 0.36 - 0.24 * (1 - (hh - tie) / (top - tie)) ** 1.4
                else:
                    wd = 0.12 + 0.2 * min(1, (tie - hh) / 0.3) ** 0.7
                a, b = (0.16 - wd * 0.35, 0.16 + wd * 0.65) if side < 0 else (0.34 - wd * 0.65, 0.34 + wd * 0.35)
                xa, xb = int(a / w * tw), int(b / w * tw)
                for x in range(xa, xb + 1):
                    f = (x - xa) / max(1, xb - xa)
                    # five folds, gathered into the cord: a narrow lit crest and a deep valley to each
                    q = (f * 5 + 0.25 * math.sin(hh * 9)) % 1
                    i = 4 if q < 0.16 else 3 if q < 0.42 else 2 if q < 0.68 else 1 if q < 0.86 else 0
                    i -= (f > 0.92) + (abs(hh - tie) < 0.09)
                    if K.hash2(x, y // 3, 3.0) > 0.9:
                        i += 1
                    c = jade[int(np.clip(i, 0, 5))]
                    if abs(hh - tie) < 0.03:
                        c = K.rgb_of('gold3' if (x + y) % 3 == 0 else 'gold1' if (x + y) % 3 == 1 else 'gold2')
                    elif hh < bot + 0.035 or abs(hh - bot - 0.06) < 0.006:
                        c = K.rgb_of('gold2' if x % 2 else 'gold1')
                    t[y, x % tw] = (*c, 255)
        x0 = WIN['x0'] - 0.22 if side < 0 else WIN['x1'] + 0.22 - w
        hang(layer, x0, top, w, top - bot, paint, ZB - 0.05)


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


def _window_seat(layer):
    """the seat built in under the window: a plank top on a panelled front, a long mat on it and cushions
    leaning on the wall, each in its own cloth"""
    x0, x1, z0, h = WIN['x0'] - 0.5, WIN['x1'] + 0.9, 3.42, 0.46
    S = K.Sculpt()
    xc, hw = (x0 + x1) / 2, (x1 - x0) / 2
    S.box((xc, Yh(h - 0.02), (z0 + ZB) / 2), (hw + 0.03, 0.02, (ZB - z0) / 2 + 0.03), rnd=0.008, mat=1)
    S.box((xc, Yh((h - 0.04) / 2), (z0 + ZB) / 2 + 0.03), (hw, (h - 0.04) / 2, (ZB - z0) / 2), mat=2)
    S.box((xc, Yh(h + 0.014), (z0 + ZB) / 2 + 0.01), (hw - 0.06, 0.016, (ZB - z0) / 2 - 0.05), rnd=0.012, mat=3)
    rng = np.random.default_rng(8)
    cush = []
    for k, (X, c) in enumerate(((-1.42, 5), (-1.0, 4), (-0.46, 6), (0.3, 4), (0.72, 5), (1.24, 6), (1.66, 4))):
        rot = K.rot_y(rng.uniform(-0.2, 0.2)) @ K.rot_z(rng.uniform(-0.12, 0.12)) @ K.rot_x(-0.32)
        q = (X, Yh(h + 0.2), ZB - 0.17)
        pid = S.box(q, (0.185, 0.17, 0.02), rot=rot, rnd=0.045, mat=c)
        cush.append((pid, q, rot))
    g = S.trace((xc, Yh(0.45), 3.7), 2.4, steps=140)
    rgba, idx, v = K.style(g, {1: dict(ramp='farwood', amb=0.35, kd=0.8, lift=1), 2: dict(ramp='farwood', amb=0.3, kd=0.7),
                               3: dict(ramp='jade', amb=0.3, kd=0.7), 4: dict(ramp='indigo', amb=0.3, kd=0.8, wrap=0.3),
                               5: dict(ramp='shu', amb=0.25, kd=0.7, wrap=0.3, lift=-1),
                               6: dict(ramp='washi', amb=0.2, kd=0.55, wrap=0.3, lift=-1)})
    P, mat, n = g['p'], g['mat'], g['n']
    hh = K.EYE - P[..., 1]
    top = (mat == 1) & (n[..., 1] < -0.7)
    gl = WG.levels(P[..., 0] * 150, P[..., 2] * 150, 7.0, 30, ring=3.0, contrast=0.8)
    fr = mat == 2
    cell = ((P[..., 0] - x0) / 0.42) % 1
    rail = fr & ((cell < 0.09) | (hh > h - 0.09) | (hh < 0.06))
    edge = fr & ~rail & ((cell < 0.115) | (hh > h - 0.105))
    gf = WG.levels(hh * 170, P[..., 0] * 170, 5.0, 26, ring=3.0, contrast=0.8)
    far = _pal('farwood')
    for sel, i in ((top, idx + np.round(gl * 0.7)), (fr & ~rail, 2 + np.round(gf * 0.7)), (rail, 3 + np.round(gf * 0.4)),
                   (edge, np.zeros_like(gf))):
        rgba[sel, :3] = far[np.clip(i, 0, 5).astype(int)[sel]]
    def step(sel, k):
        for (y, x) in zip(*np.nonzero(sel)):
            K.step_px(rgba, y, x, k)
    # the mat's weave and its bound edge
    mt = mat == 3
    step(mt & ((np.floor(P[..., 0] / 0.05) + np.floor(P[..., 2] / 0.05)) % 2 == 0), -1)
    # the cushions: a sashiko cross-stitch on one cloth, stripes on the next, a border on the third, piped seams
    for (pid, q, rot) in cush:
        on = g['pid'] == pid
        loc = (P - np.array(q)) @ rot
        a, b = loc[..., 0], loc[..., 1]
        if not on.any():
            continue
        m = int(np.median(mat[on]))
        if m == 4:
            st = (((a + b) / 0.055) % 1 < 0.22) ^ (((a - b) / 0.055) % 1 < 0.22)
            step(on & st, 2)
        elif m == 5:
            step(on & ((a / 0.06) % 1 < 0.3), 2)
            step(on & ((a / 0.06 + 0.45) % 1 < 0.14), -1)
        else:
            bd = np.maximum(np.abs(a) / 0.185, np.abs(b) / 0.17)
            jd = np.array(_pal('jade'), np.uint8)
            rgba[on & (bd > 0.86) & (bd < 1.0), :3] = jd[3]
            # a tea sprig worked in green thread: a stem and five leaves
            sprig = np.abs(a - 0.1 * b * np.abs(b) / 0.1) < 0.005
            for (lx, ly, t) in ((-0.045, 0.035, 0.6), (0.05, 0.02, -0.7), (-0.04, -0.03, 0.75), (0.042, -0.045, -0.6), (0.0, -0.095, 1.57)):
                da, db = (a - lx) * math.cos(t) + (b - ly) * math.sin(t), -(a - lx) * math.sin(t) + (b - ly) * math.cos(t)
                lf = np.hypot(da / 0.046, db / 0.02) < 1
                rgba[on & lf, :3] = jd[2]
                rgba[on & lf & (db < -0.003), :3] = jd[4]
            rgba[on & sprig & (b > -0.06) & (b < 0.1), :3] = jd[2]
        step(on & (np.maximum(np.abs(a) / 0.23, np.abs(b) / 0.215) > 0.93), -1)
    g, out = K.pad_box(g, rgba, 1)
    K.g_place(layer, g, K.outline_into(g, out))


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
