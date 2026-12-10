"""20_counter, remade: the cook-room stone furnace with its arch, the prep table, and the long
serving counter across rooms 2-3. Same places and sizes as counter.py (the props and the fire
spirit still fit), drawn as solid things lit from the upper left:

  furnace   a thick wooden top of four planks (gaps, scorch rings where the pots stood, a charred
            lip over the mouth, iron nails), the face built stone by stone - each stone a rounded
            block with a lit top-left bevel and a shaded foot, recessed mortar, soot climbing from
            the arch, heat-reddened stones round it, a stone fallen out of the left pier, two bricks
            mortared into an old gap, lichen and moss on the cool stones. The arch: wedge stones and
            a carved keystone, their inner lips lit by the fire; stacked jamb blocks; a worn hearth
            slab with spilled ash. The mouth is left empty: the fire, the spirit and the coals go in it.
  table     three planks with gaps, knife scars, a burn, rings, a crack held by bowtie keys; an
            apron, square legs (one lashed with rope where it split), a stretcher and the low shelf.
  counter   a dark old slab: long boards, tea rings, a worn pale band where elbows rest, a crack
            with bowtie keys, a rounded front edge with dents; below it a lattice of slats over a
            dark recess between stiles - slats missing, one snapped, one pale replacement - the
            journal drawer, and the plinth with moss creeping along it."""
import math
import random
import numpy as np
import moss
import woodgrain as WG
from pixel import Canvas, PAL, RAMPS
from layout import W, H, TABLE, COUNTER, HEARTH, FLOOR, EYE_Y, FURN_CONV, room_of, vp
from remake_room_kit import Paint, hashf, vnoise, fbm, sh, grow, shrink, bayer, selout, despeckle_in, put

YY, XX = np.mgrid[0:H, 0:W].astype(float)
HEARTH_TOP = (198, 222)
LIP = 8
_HC = (HEARTH['x0'] + HEARTH['x1']) // 2
MOUTH = dict(cx=_HC, x0=_HC - 56, x1=_HC + 56, spring=288, top=258, bottom=350)
FIREBOX = dict(cx=_HC, top=MOUTH['top'], w=MOUTH['x1'] - MOUTH['x0'], bottom=MOUTH['bottom'])
DRAWERS = [(1481, 320, 96, 24)]
STONE_TOP = HEARTH_TOP[1] + LIP


def back_x(x, ri=None):
    ri = room_of(x) if ri is None else ri
    vx, _ = vp(ri)
    return vx + (x - vx) * FURN_CONV


def mouth_mask():
    m = MOUTH
    rx, ry = (m['x1'] - m['x0']) / 2, m['spring'] - m['top']
    inside = (XX >= m['x0']) & (XX < m['x1']) & (YY < m['bottom'])
    arch = ((XX + 0.5 - m['cx']) / rx) ** 2 + ((YY + 0.5 - m['spring']) / ry) ** 2 <= 1
    return inside & ((YY >= m['spring']) | arch)


def trap(xf0, xf1, yf, xb0, xb1, yb):
    """A table top in perspective: front edge xf0..xf1 at row yf, back edge xb0..xb1 at row yb.
    Returns mask, u (0..1 across), v (0 back .. 1 front)."""
    t = (YY + 0.5 - yb) / (yf - yb)
    xl = xb0 + (xf0 - xb0) * t
    xr = xb1 + (xf1 - xb1) * t
    m = (YY >= yb) & (YY < yf) & (XX + 0.5 >= xl) & (XX + 0.5 < xr)
    return m, (XX + 0.5 - xl) / np.maximum(xr - xl, 1), np.clip(t, 0, 1)


def rect(x0, y0, x1, y1):
    return (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)


def ell(cx, cy, rx, ry):
    return ((XX + 0.5 - cx) / rx) ** 2 + ((YY + 0.5 - cy) / ry) ** 2


# ---------------------------------------------------------------- stones
def stone(P, rng, x, y, w, h, ramp='stone', base=2, clip=None, warm=0.0, soot=None, lichen=False, crack=False):
    """One rough dressed stone: a squarish rounded block, lit on its upper-left bevel, its foot in
    shade, a few pits; maybe a crack, a crust of lichen. Returns its mask."""
    if w < 4 or h < 4:
        return None
    cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2, h / 2
    xa, xb_, ya, yb_ = int(x) - 1, int(x + w) + 2, int(y) - 1, int(y + h) + 2
    sy_, sx_ = slice(max(0, ya), min(H, yb_)), slice(max(0, xa), min(W, xb_))
    X, Y = XX[sy_, sx_], YY[sy_, sx_]
    u, v = (X + 0.5 - cx) / rx, (Y + 0.5 - cy) / ry
    u = u + rng.uniform(-0.15, 0.15) * v
    p = rng.uniform(2.8, 5.0)
    kq = [rng.uniform(0.82, 1.0) for _ in range(4)]
    q = (u >= 0).astype(int) + 2 * (v >= 0)
    r = (np.abs(u) ** p + np.abs(v) ** p) ** (1 / p) / np.choose(q, kq)
    m = r <= 1
    if clip is not None:
        m &= clip[sy_, sx_]
    if not m.any():
        return None
    light = -0.62 * u - 0.78 * v
    i = np.full(m.shape, base, int)
    bev = r > 0.74
    i += np.where(bev, np.where(light > 0.2, 1, np.where(light < -0.12, -1, 0)), 0)
    i += np.where(~bev & (light > 0.62), 1, 0)
    i -= (~bev & (light < -0.55)).astype(int)
    # the face's own lumps: a broad lit plane and a shaded one, split along a soft diagonal
    if w > 14 and rng.random() < 0.6:
        ang = rng.uniform(0, math.pi)
        side = (np.cos(ang) * u + np.sin(ang) * v + rng.uniform(-0.2, 0.2)) > 0
        i -= (~bev & side & (light < 0.3)).astype(int)
    pits = (hashf(np.floor(X / 2), np.floor(Y / 2), x * 1.3 + y) < 0.035) & (light < 0.4)
    i -= (m & pits & ~bev).astype(int)
    full = np.zeros((H, W), bool)
    full[sy_, sx_] = m
    sub_i = np.zeros((H, W), int)
    sub_i[sy_, sx_] = i
    P.fill(full, ramp, sub_i)
    if soot is not None:
        P.add(full & soot, -1)
    if crack:
        cx0 = rng.uniform(x + w * 0.3, x + w * 0.7)
        pts = []
        fy = y + 1
        fx = cx0
        while fy < y + h - 1:
            pts.append((int(fx), int(fy)))
            fx += rng.uniform(-0.9, 0.9)
            fy += 1
        for (px_, py_) in pts:
            if full[py_, px_]:
                P.fill((XX == px_) & (YY == py_), 'stone', 0)
                if px_ + 1 < W and full[py_, px_ + 1]:
                    P.add((XX == px_ + 1) & (YY == py_), 1)
    if lichen:                                    # a crust of lichen: a pale rosette with a darker rim
        lx, ly = rng.uniform(x + 3, x + w - 5), rng.uniform(y + 2, y + h - 4)
        lr = rng.uniform(2.0, 3.2)
        d = ell(lx, ly, lr * 1.3, lr)
        lc = full & (d < 1) & (hashf(XX, YY, 4.0) > 0.12)
        P.fill(lc, 'paper', 2)
        P.fill(lc & (d > 0.55), 'paper', 1)
        P.fill(lc & (d < 0.25), 'gold', 2)
    return full


def stone_face(P, rng, x0, x1, y0, y1, soot=None, skip=None, warm_near=None, row_h=(13, 19)):
    """Courses of rough stones with recessed mortar between them."""
    m_all = rect(x0, y0, x1, y1)
    P.fill(m_all, 'stone', 0)
    clip = m_all & (~skip if skip is not None else True)
    y = y0
    row = 0
    stones = []
    while y < y1:
        rh = min(rng.randint(*row_h), y1 - y)
        if y1 - y - rh < 8:
            rh = y1 - y
        x = x0 - rng.randint(4, 22)
        while x < x1:
            sw = rng.randint(20, 40) if row % 3 else rng.randint(26, 46)
            ramp, base = 'stone', rng.choice((1, 2, 2, 2, 3))
            if warm_near is not None and warm_near(x + sw / 2, y + rh / 2) and rng.random() < 0.4:
                ramp, base = 'copper', 1                                 # reddened by the heat
            elif rng.random() < 0.1:
                ramp, base = 'paper', 1                                 # a buff sandstone
            st = stone(P, rng, x + 1, y + 1, sw - 2, rh - 2, ramp, base, clip=clip, soot=soot,
                       lichen=warm_near is not None and not warm_near(x, y) and rng.random() < 0.18,
                       crack=rng.random() < 0.12)
            if st is not None:
                stones.append((x + 1, y + 1, sw - 2, rh - 2, st))
            x += sw
        y += rh
        row += 1
    # mortar: a lit lip under each stone's shadow, the deepest shadow tucked under stones
    mort = m_all & P.is_('stone') & (P.i == 0)
    above = sh(~mort & m_all, 1, 0)
    P.fill(mort & above, 'ink', 0)
    P.fill(mort & ~above & sh(~mort & m_all, -1, 0), 'stone', 1)
    return stones


# ---------------------------------------------------------------- furnace
def furnace(P, rng):
    x0, x1 = HEARTH['x0'], HEARTH['x1']
    tb, tf = HEARTH_TOP
    m = MOUTH
    sy = STONE_TOP
    mouth = mouth_mask()
    bx1 = back_x(x1, 0)

    # side face, turned to the room: shaded courses running back
    def back_y(y):
        r = (tb - EYE_Y) / (tf - EYE_Y)
        return EYE_Y + (y - EYE_Y) * r
    t = (XX + 0.5 - x1) / max(1, bx1 - x1)
    ytop = sy + (back_y(sy) - sy) * t
    side = (XX >= x1) & (XX < bx1) & (YY >= ytop) & (YY < H)
    P.fill(side, 'stone', 1)
    course = np.floor((YY - sy - (back_y(YY) - YY) * t) / 15)
    P.fill(side & (sh(course, 1, 0) != course), 'stone', 0)
    P.fill(side & (np.abs(t - 0.45 - 0.2 * (course % 2)) < 0.13) & (YY > sy + 2), 'stone', 0)
    P.add(side & (sh(course, 1, 0) != course) & False, 0)
    P.fill(side & (XX == x1), 'ink', 0)

    def soot(xx, yy):
        d = np.abs(xx + 0.5 - m['cx']) / (m['x1'] - m['cx'] + 10)
        reach = 0.45 + (m['top'] + 8 - yy) / 60.0 + 0.12 * (vnoise(xx / 7.0, yy / 7.0, 3.0) - 0.5)
        return (yy < m['top'] + 8) & (d < reach)

    def warm(xx, yy):
        return abs(xx - m['cx']) < 78 and yy > m['top'] - 26

    sootm = soot(XX, YY)
    soot2 = sootm & (np.abs(XX + 0.5 - m['cx']) < 40 + (m['top'] - YY) * 0.3) & (YY > m['top'] - 30)
    skip = mouth.copy()
    stones = stone_face(P, rng, x0, x1, sy, H - 6, soot=sootm, skip=None, warm_near=warm)
    P.add(soot2 & ~mouth & (P.i > 1), -1)
    # plinth: one course of big flat stones
    stone_face(P, random.Random(rng.random()), x0 - 2, x1 + 2, H - 6, H, row_h=(6, 6))
    # a stone fallen out of the left pier, two bricks mortared into an old gap on the right
    hx, hy = x0 + 8, 300
    hole = (ell(hx + 11, hy + 7, 11, 7) <= 1) & rect(x0 + 1, sy, x1, H)
    P.fill(grow(hole) & ~hole & (YY > hy + 7) & rect(x0, sy, x1, H), 'stone', 3)   # the lower lip, lit
    P.fill(hole, 'ink', 0)
    P.fill(hole & (YY > hy + 8), 'stone', 0)                             # the rough bed it sat on
    rub = hole & (ell(hx + 8, hy + 12, 4, 2.2) < 1) | hole & (ell(hx + 15, hy + 12.5, 3, 2) < 1)
    P.fill(rub, 'stone', 2)
    P.fill(rub & ~sh(rub, 1, 0), 'stone', 3)
    P.fill(hole & (YY < hy + 4) & (XX > hx + 3), 'ink', 0)
    for k, (bxx, byy) in enumerate(((x1 - 46, 252), (x1 - 46 + 17, 252), (x1 - 40, 259))):
        b = rect(bxx, byy, bxx + 15, byy + 6)
        P.fill(rect(bxx - 1, byy - 1, bxx + 16, byy + 7), 'stone', 1)
        P.fill(b, 'red', 2 - (k == 1))
        P.fill(b & (YY == byy), 'red', 3)
        P.fill(b & (YY == byy + 5), 'red', 0)
        P.fill(b & (XX == bxx + 14), 'red', 1)
        P.add(b & sootm, -1)
    # the arch: wedge stones round the mouth, a carved keystone standing proud
    rx, ry = (m['x1'] - m['x0']) / 2, m['spring'] - m['top']
    band, n = 14, 9
    ang = np.arctan2(YY + 0.5 - m['spring'], XX + 0.5 - m['cx'])
    rin = 1 / np.sqrt((np.cos(ang) / rx) ** 2 + (np.sin(ang) / ry) ** 2)
    rr = np.hypot(XX + 0.5 - m['cx'], YY + 0.5 - m['spring'])
    for i in range(n):
        key = i == n // 2
        a0 = math.pi + math.pi * i / n + 0.045
        a1 = math.pi + math.pi * (i + 1) / n - 0.045
        out = band + (5 if key else rng.randint(-1, 2))
        aa = np.where(ang < 0, ang + 2 * math.pi, ang)
        wedge = (aa >= a0) & (aa <= a1) & (rr >= rin + 1) & (rr <= rin + out) & (YY < m['spring'] + 1)
        if key:
            wedge |= (aa >= a0 - 0.02) & (aa <= a1 + 0.02) & (rr >= rin + 1) & (rr <= rin + out)
        P.fill(grow(wedge) & ~wedge & ~mouth & (YY < m['spring'] + 1), 'stone', 0)
        tt = (rr - rin) / out
        across = (aa - (a0 + a1) / 2) / ((a1 - a0) / 2)
        base = 3 if key else 2
        i_ = np.full((H, W), base)
        i_ = np.where(tt < 0.2, base + 1, i_)                         # the inner lip, lit by the fire
        i_ = np.where((tt > 0.82) | (across > 0.75), base - 1, i_)
        i_ = np.where((across < -0.72) & (tt >= 0.2), base + 1, i_)
        P.fill(wedge, 'stone', i_)
        P.add(wedge & sootm & (tt >= 0.2), -1)
        if key:
            kx, ky = m['cx'] - 2, m['top'] - out + 5
            for (gx, gy) in ((0, 0), (1, 1), (2, 2), (3, 1), (4, 0), (2, 3), (2, 4), (1, 5), (3, 5), (2, 6)):
                P.fill((XX == kx + gx) & (YY == ky + gy), 'stone', 1)
                P.fill((XX == kx + gx + 1) & (YY == ky + gy) & wedge & ~(P.is_('stone') & (P.i == 1)), 'stone', 4)
    # jambs: stacked blocks either side of the mouth
    jy = m['spring']
    for k, hgt in enumerate((16, 14, 17, 15, 20)):
        if jy >= m['bottom']:
            break
        hgt = min(hgt, m['bottom'] - jy)
        for s, xj in ((-1, m['x0'] - 1), (1, m['x1'])):
            wd = band - (3 if (k + (s > 0)) % 2 else 0)
            bx = xj - wd + 1 if s < 0 else xj
            P.fill(rect(bx - 1, jy, bx + wd + 1, jy + hgt), 'stone', 0)
            st = stone(P, rng, bx, jy + 1, wd - 1, hgt - 2, 'stone', 2)
            if st is not None:                                         # the edge facing the fire glows
                lipm = st & ((XX == bx + wd - 2) if s < 0 else (XX == bx))
                P.fill(lipm, 'copper', 3)
        jy += hgt
    # the mouth itself stays dark (the fire sprite fills it)
    P.fill(mouth, 'ink', 0)
    # hearth slab in front of the mouth, worn, ash spilled on it
    hs = rect(m['x0'] - 18, m['bottom'], m['x1'] + 18, m['bottom'] + 7) & ~(rect(m['x0'] - 18, m['bottom'], m['x0'] - 16, m['bottom'] + 1))
    P.fill(hs, 'stone', 2)
    P.fill(hs & (YY == m['bottom']), 'stone', 4)
    P.fill(hs & (YY == m['bottom'] + 1), 'stone', 3)
    P.fill(hs & (YY >= m['bottom'] + 5), 'stone', 1)
    P.fill(hs & (YY == m['bottom'] + 6), 'stone', 0)
    P.fill(hs & (XX == m['cx'] + 31) & (YY > m['bottom'] + 1), 'stone', 0)   # a crack across it
    ash = hs & (YY >= m['bottom'] + 1) & (YY < m['bottom'] + 4) & (np.abs(XX - m['cx'] + 6) < 40 + 10 * vnoise(XX / 5, 0, 2))
    P.fill(ash & (hashf(XX, YY, 3.0) > 0.35), 'paper', 2)
    P.fill(ash & (hashf(XX, YY, 4.0) > 0.85), 'paper', 3)
    P.fill(ash & (hashf(XX, YY, 5.0) > 0.92), 'stone', 1)
    # shadow under the wooden top's overhang
    P.add(rect(x0, sy, x1, sy + 1), -2)
    P.add(rect(x0, sy + 1, x1, sy + 3) & ((XX + YY) % 2 == 0), -1)
    P.add(rect(x0, sy + 1, x1, sy + 2), -1)

    # the wooden top: four thick planks, the far edge receding
    bx0w, bx1w = back_x(x0 - 4, 0), back_x(x1 + 4, 0)
    top, u, v = trap(x0 - 4, x1 + 4, tf, bx0w, bx1w, tb)
    plank = np.clip((v * 4).astype(int), 0, 3)
    tone_ = np.choose(plank, [4, 4, 5, 4])
    P.fill(top, 'wood', tone_)
    lv = WG.levels(XX * 1.0 + plank * 71.0, (v * 4 - plank) * 6, plank * 2.3 + 9.0, 6, ring=3.0)
    P.add(top, np.clip(lv, -2, 1))
    seam = top & (sh(plank, 1, 0) != plank)
    P.fill(seam, 'wood', 1)
    P.add(sh(seam, -1, 0) & top, 1)
    # scorch rings where the pots stood, a black ring and a charred centre
    for (sx, sy_, r) in ((m['cx'] - 50, 210, 17), (m['cx'] + 48, 210, 15)):
        d = ell(sx, sy_, r, r * 0.3) + 0.35 * (vnoise(XX / 3.0, YY / 2.0, sx) - 0.5)
        P.add(top & (d < 1.0), -1)                                    # charred where the pot stood
        P.add(top & (d < 1.0) & (d > 0.7) & (YY > sy_ - 1), -1)         # its sooty rim, thickest in front
        P.add(top & (d < 0.45), -1)
    P.add(top & (ell(m['cx'] - 4, tf - 4, 30, 3) < 1), -1)            # smoke from the mouth below
    far = top & ~sh(top, 1, 0)
    P.fill(far, 'wood', 1)
    P.fill(top & (XX < bx0w + 2 + (YY - tb) * (x0 - 4 - bx0w) / (tf - tb)), 'wood', 5)   # lit left end
    # its front lip: the face of the front plank
    lipm = rect(x0 - 4, tf, x1 + 4, tf + LIP)
    P.fill(lipm, 'wood', 3)
    lv = WG.levels(XX * 1.0, YY - tf, 10.0, LIP, ring=2.8)
    P.add(lipm, np.clip(lv, -2, 0))
    P.fill(lipm & (YY == tf), 'wood', 6)
    P.fill(lipm & (YY == tf + 1), 'wood', 4)
    P.fill(lipm & (YY == tf + LIP - 2), 'wood', 2)
    P.fill(lipm & (YY == tf + LIP - 1), 'wood', 1)
    P.fill(rect(x0 - 2, tf + LIP, x1 + 2, tf + LIP + 1), 'ink', 0)
    char = lipm & (np.abs(XX - m['cx']) < 30 + 6 * vnoise(YY, 0.0, 1.0)) & (YY > tf + 1)
    P.add(char, -2)
    P.add(char & (np.abs(XX - m['cx']) < 14) & (hashf(np.floor(XX / 2), YY) > 0.5), -1)
    P.fill(char & (np.abs(XX - m['cx']) < 18) & (YY == tf + 4) & (XX % 3 == 0), 'wood', 0)   # alligator char
    for nx in range(x0 + 6, x1, 33):
        P.fill((XX == nx) & (YY == tf + 4), 'stone', 1)
        P.fill((XX == nx) & (YY == tf + 3), 'stone', 3)
    P.fill(lipm & (XX == x0 - 4), 'wood', 4)
    P.fill(lipm & (XX == x1 + 3), 'wood', 1)
    P.fill(rect(x0 - 1, sy, x0, H), 'ink', 0)


# ---------------------------------------------------------------- prep table
def prep_table(P, rng):
    x0, x1, tb, tf = TABLE['x0'], TABLE['x1'], TABLE['back'], TABLE['front']
    bx0, bx1 = back_x(x0, 0), back_x(x1, 0)
    top, u, v = trap(x0, x1, tf, bx0, bx1, tb)
    plank = np.clip((v * 3).astype(int), 0, 2)
    tone_ = np.choose(plank, [3, 4, 4])
    P.fill(top, 'wood', tone_)
    lv = WG.levels(XX * 1.0 + plank * 91.0, (v * 3 - plank) * 10, plank * 1.7 + 1.0, 10, ring=3.2)
    P.add(top, np.clip(lv, -2, 1))
    seam = top & (sh(plank, 1, 0) != plank)
    P.fill(seam, 'wood', 1)
    P.add(sh(seam, -1, 0) & top, 1)
    # a crack held by two bowtie keys
    cy = tb + 5
    crk = top & (np.abs(YY - cy - 0.8 * np.sin(XX / 13.0)) < 0.5) & (XX > 330) & (XX < 470)
    P.fill(crk, 'wood', 0)
    for kx in (366, 432):
        bt = top & (np.abs(YY - cy) <= 2) & (np.abs(XX - kx) <= 3 - (np.abs(YY - cy) <= 0) * 1 + np.abs(YY - cy) * 0.6)
        P.fill(bt, 'wood', 1)
        P.fill(bt & (YY == cy - 2), 'wood', 2)
    # knife scars: short cuts, a dark slit with a lit lip
    for _ in range(22):
        kx, ky = rng.randint(x0 + 24, x1 - 30), rng.randint(tb + 3, tf - 3)
        ln = rng.randint(3, 7)
        d = rng.choice((-1, 1))
        for kk in range(ln):
            P.fill((XX == kx + kk) & (YY == ky + (kk * d) // 3) & top, 'wood', 2)
            P.fill((XX == kx + kk) & (YY == ky + (kk * d) // 3 + 1) & top, 'wood', 5)
    # rings from wet pots, a burn where a hot pan was set down, a dark stain
    for (cx, cy_, r) in ((470, 282, 9), (520, 275, 7), (330, 286, 8)):
        d = ell(cx, cy_, r, r * 0.3)
        P.add(top & (d < 1) & (d > 0.6), -1)
    d = ell(560, 287, 11, 3.2)
    P.add(top & (d < 1), -1)
    P.add(top & (d < 0.55), -1)
    d = ell(300, 276, 16, 4) + 0.3 * vnoise(XX / 3, YY / 2, 1.0)
    P.add(top & (d < 0.9), -1)
    P.fill(top & ~sh(top, 1, 0), 'wood', 2)
    P.fill(top & (XX < bx0 + 1 + (YY - tb) * (x0 - bx0) / (tf - tb)), 'wood', 5)
    # front edge, apron
    fy = tf
    ap = rect(x0, fy, x1, fy + 9)
    P.fill(ap, 'wood', 3)
    P.add(ap, np.clip(WG.levels(XX * 1.0, YY - fy, 2.0, 9, ring=3.0), -2, 1))
    P.fill(ap & (YY == fy), 'wood', 6)
    P.fill(ap & (YY == fy + 1), 'wood', 5)
    P.fill(ap & (YY == fy + 7), 'wood', 2)
    P.fill(ap & (YY == fy + 8), 'wood', 1)
    P.fill(rect(x0 + 2, fy + 9, x1 - 2, fy + 10), 'ink', 0)
    for _ in range(9):
        dx = rng.randint(x0 + 4, x1 - 8)
        P.fill(rect(dx, fy, dx + rng.randint(2, 5), fy + 1) & ap, 'wood', 3)    # dents in the arris
    # legs: square posts, lit left face, rotted feet; one split and lashed with rope
    legs = (x0 + 8, (x0 + x1) // 2 - 6, x1 - 20)
    for li, lx in enumerate(legs):
        lg = rect(lx, fy + 10, lx + 12, H)
        P.fill(lg, 'wood', 3)
        P.add(lg, np.clip(WG.levels(YY * 1.0, XX - lx, lx * 0.1, 12, ring=3.0), -2, 1))
        P.fill(lg & (XX <= lx + 1), 'wood', 5)
        P.fill(lg & (XX == lx + 2), 'wood', 4)
        P.fill(lg & (XX >= lx + 9), 'wood', 2)
        P.fill(lg & (XX == lx + 11), 'wood', 1)
        P.fill(lg & (YY < fy + 13), 'wood', 1)                              # in the apron's shadow
        P.add(lg & (YY > H - 9), -1)
        P.fill(rect(lx - 1, fy + 10, lx, H) | rect(lx + 12, fy + 10, lx + 13, H), 'ink', 0)
        if li == 2:                                                         # split, lashed with rope
            P.fill(lg & (np.abs(XX - lx - 6 - 0.3 * (YY - 312)) < 0.6) & (YY > 304) & (YY < 336), 'ink', 0)
            for ry in range(316, 330, 3):
                rp = rect(lx - 1, ry, lx + 13, ry + 2)
                P.fill(rp, 'paper', 2)
                P.fill(rp & (YY == ry), 'paper', 3)
                P.fill(rp & (XX >= lx + 9), 'paper', 1)
                P.fill(rp & (YY == ry + 1) & (XX % 3 == 0), 'paper', 1)
            P.fill(rect(lx + 12, 329, lx + 14, 337) & (YY % 2 == 0), 'paper', 2)   # the loose end
    # stretcher and the low shelf
    st = rect(x0 + 8, 306, x1 - 8, 310)
    P.fill(st & ~np.any([rect(lx, 0, lx + 12, H) for lx in legs], axis=0), 'wood', 2)
    P.fill(st & (YY == 306) & ~np.any([rect(lx, 0, lx + 12, H) for lx in legs], axis=0), 'wood', 4)
    sy = 336
    shf = rect(x0 + 8, sy, x1 - 8, sy + 8)
    P.fill(shf, 'wood', 3)
    P.add(shf, np.clip(WG.levels(XX * 1.0, YY - sy, 3.0, 8, ring=3.0), -2, 1))
    P.fill(shf & (YY == sy), 'wood', 5)
    P.fill(shf & (YY == sy + 3), 'wood', 4)
    P.fill(shf & (YY == sy + 4), 'wood', 2)
    P.fill(shf & (YY == sy + 7), 'wood', 0)
    for lx in legs:                                                         # the legs pass in front
        lg = rect(lx, sy, lx + 12, sy + 8)
        P.fill(lg, 'wood', 3)
        P.fill(lg & (XX <= lx + 1), 'wood', 5)
        P.fill(lg & (XX >= lx + 9), 'wood', 2)


# ---------------------------------------------------------------- serving counter
def counter(P, rng):
    x0, x1, tb, tf = COUNTER['x0'], COUNTER['x1'], COUNTER['back'], COUNTER['front']
    bx0, bx1 = back_x(x0, room_of(x0)), back_x(x1, room_of(x1))
    top, u, v = trap(x0, x1, tf, bx0, bx1, tb)
    plank = np.clip((v * 4).astype(int), 0, 3)
    joint = np.floor((XX + plank * 173 + 60) / 410)                         # boards butt-jointed along
    hb = hashf(plank, joint, 3.0)
    tone_ = np.where(hb < 0.3, 2, np.where(hb < 0.8, 3, 4))
    P.fill(top, 'wood', tone_)
    lv = WG.levels(XX * 1.0 + plank * 131.0 + joint * 57.0, (v * 4 - plank) * 9.5, plank * 2.9 + joint + 5.0, 9.5,
                   ring=3.4, knots=True)
    P.add(top, np.clip(lv, -2, 1))
    seam = top & (sh(plank, 1, 0) != plank)
    P.fill(seam, 'wood', 1)
    P.add(sh(seam, -1, 0) & top, 1)
    ej = top & (sh(joint, 0, 1) != joint) & ~seam
    P.fill(ej, 'wood', 1)
    P.add(sh(ej, 0, -1) & top, 1)
    # a worn pale band along the front where elbows and cups rest, in each room's middle
    for cx in (960, 1600):
        d = np.abs(XX - cx) / 230 + (1 - v) * 1.6 + 0.25 * (vnoise(XX / 14, YY / 3, cx) - 0.5)
        P.add(top & (d < 0.75), 1)
        P.add(top & (d < 0.75) & (lv <= -2), 1)
    # old tea rings and spills
    for _ in range(18):
        rx_, ry_ = rng.randint(x0 + 60, x1 - 40), rng.randint(tb + 6, tf - 5)
        r = rng.uniform(5, 8)
        d = ell(rx_, ry_, r, r * 0.32)
        P.add(top & (d < 1) & (d > 0.55), -1)
    for _ in range(8):
        sx, sy_, r = rng.randint(x0 + 50, x1 - 50), rng.randint(tb + 6, tf - 6), rng.uniform(7, 18)
        d = ell(sx, sy_, r, r / 3) + 0.4 * vnoise(XX / 3, YY / 2, sx)
        P.add(top & (d < 0.9), -1)
    # gouges, and a long crack in the back board held by bowtie keys
    for _ in range(10):
        gx, gy = rng.randint(x0 + 30, x1 - 40), rng.randint(tb + 8, tf - 4)
        ln = rng.randint(4, 12)
        g = rect(gx, gy, gx + ln, gy + 1) & top
        P.add(g, -2)
        P.add(sh(g, 1, 0) & top, 1)
    for (cx0, cx1) in ((880, 1110), (1330, 1520), (1700, 1820)):
        cy = tb + 4
        crk = top & (np.abs(YY - cy - 1.0 * np.sin(XX / 17.0 + cx0)) < 0.5) & (XX > cx0) & (XX < cx1)
        P.fill(crk, 'wood', 0)
        P.add(sh(crk, 1, 0) & top & ~crk, 1)
        for kx in (cx0 + (cx1 - cx0) // 3, cx0 + 2 * (cx1 - cx0) // 3):
            bt = top & (np.abs(YY - cy) <= 1.5) & (np.abs(XX - kx) <= 2 + np.abs(YY - cy) * 0.9)
            P.fill(bt, 'wood', 1)
            P.fill(bt & (YY < cy), 'wood', 2)
    # grime along the far edge, the edge itself dark
    P.add(top & (v < 0.12) & (bayer(H, W) < (0.12 - v) / 0.12), -1)
    P.fill(top & ~sh(top, 1, 0), 'wood', 1)
    lt = top & (XX < bx0 + 2 + (YY - tb) * (x0 - bx0) / (tf - tb))
    P.fill(lt, 'wood', 5)
    rt = top & (XX >= bx1 - 2 + (YY - tb) * (x1 - bx1) / (tf - tb))
    P.fill(rt, 'wood', 2)
    # the slab's rounded front edge
    fy = tf
    ed = rect(x0, fy, x1, fy + 8)
    P.fill(ed, 'wood', 3)
    P.add(ed, np.clip(WG.levels(XX * 1.0, YY - fy, 7.0, 8, ring=3.0), -2, 1))
    P.fill(ed & (YY == fy), 'wood', 6)
    P.fill(ed & (YY == fy + 1), 'wood', 5)
    P.fill(ed & (YY == fy + 2), 'wood', 4)
    P.fill(ed & (YY == fy + 6), 'wood', 2)
    P.fill(ed & (YY == fy + 7), 'wood', 0)
    P.fill(ed & (XX == x0), 'wood', 4)
    P.fill(ed & (XX == x1 - 1), 'wood', 1)
    for _ in range(26):                                     # dents and chips in the edge
        ex = rng.randint(x0 + 4, x1 - 10)
        ew = rng.randint(2, 6)
        dep = rng.randint(1, 3)
        c = rect(ex, fy, ex + ew, fy + dep)
        P.fill(c, 'wood', 3)
        P.fill(c & (YY == fy + dep - 1), 'wood', 2)
    # the lattice front
    ly0, ly1 = fy + 9, H - 8
    P.fill(rect(x0, fy + 8, x1, fy + 9), 'ink', 0)
    front = rect(x0, ly0, x1, H)
    P.fill(front, 'wood', 0)
    stiles = list(range(x0, x1 - 20, 152)) + [x1 - 7]
    dcx = DRAWERS[0][0] + DRAWERS[0][2] // 2
    kz = max(i for i in range(len(stiles) - 1) if stiles[i] <= dcx)
    dz0, dz1 = stiles[kz] + 7, stiles[kz + 1]
    for i in range(len(stiles) - 1):
        sx0, sx1 = stiles[i] + 7, stiles[i + 1]
        if sx1 - sx0 < 8 or (sx0 < dz1 and sx1 > dz0):
            continue
        # rails top and bottom
        for (ra, rb) in ((ly0, ly0 + 4), (ly1 - 4, ly1)):
            rl = rect(sx0, ra, sx1, rb)
            P.fill(rl, 'wood', 2)
            P.fill(rl & (YY == ra), 'wood', 4)
            P.fill(rl & (YY == rb - 1), 'wood', 1)
        P.fill(rect(sx0, ly0 + 4, sx1, ly0 + 6), 'ink', 0)                  # deep shadow under the top rail
        for sx in range(sx0 + 3, sx1 - 2, 6):
            r = rng.random()
            if r < 0.05:
                continue                                                    # a slat gone
            top_s = ly0 + 4 + (rng.randint(6, 16) if r < 0.11 else 0)       # snapped
            ramp_ = 'hinoki' if 0.11 <= r < 0.15 else 'wood'                 # a pale replacement
            b = 0 if ramp_ == 'hinoki' else 2
            sl = rect(sx, top_s, sx + 3, ly1 - 4)
            P.fill(sl & (XX == sx), ramp_, b + 2)
            P.fill(sl & (XX == sx + 1), ramp_, b + 1)
            P.fill(sl & (XX == sx + 2), ramp_, b)
            P.add(sl & (hashf(XX, np.floor(YY / 4), sx) < 0.18), -1)          # grain flecks
            P.fill(rect(sx + 3, top_s + 1, sx + 4, ly1 - 4), 'ink', 0)       # its shadow on the recess
            if top_s > ly0 + 4:
                P.fill(rect(sx, top_s, sx + 3, top_s + 1), 'wood', 5 if ramp_ == 'wood' else 4)
            rh = rng.randint(1, 7)                                          # rot at the foot
            P.add(sl & (YY >= ly1 - 4 - rh), -1)
    for sx in stiles:                                                       # stiles, lit left arris
        s_ = rect(sx, ly0, sx + 7, H - 8)
        P.fill(s_, 'wood', 2)
        P.add(s_, np.clip(WG.levels(YY * 1.0, XX - sx, sx * 0.05, 7, ring=3.0), -1, 1))
        P.fill(s_ & (XX == sx), 'wood', 4)
        P.fill(s_ & (XX == sx + 1), 'wood', 3)
        P.fill(s_ & (XX == sx + 6), 'wood', 0)
    # the drawer panel and the journal drawer
    pan = rect(dz0, ly0, dz1, H - 8)
    P.fill(pan, 'wood', 2)
    P.add(pan, np.clip(WG.levels(XX * 1.0, YY - ly0, 4.0, 12, ring=3.0), -1, 1))
    P.fill(pan & (YY == ly0), 'wood', 4)
    for (dx, dy, dw, dh) in DRAWERS:
        P.fill(rect(dx - 2, dy - 2, dx + dw + 2, dy + dh + 2), 'ink', 0)
        dr = rect(dx, dy, dx + dw, dy + dh)
        P.fill(dr, 'wood', 3)
        P.add(dr, np.clip(WG.levels(XX * 1.0, YY - dy, 8.0, dh, ring=3.2), -2, 1))
        P.fill(dr & ((YY == dy) | (XX == dx)), 'wood', 5)
        P.fill(dr & ((YY == dy + 1) | (XX == dx + 1)) & (YY > dy) & (XX > dx), 'wood', 4)
        P.fill(dr & ((YY == dy + dh - 1) | (XX == dx + dw - 1)), 'wood', 1)
        P.fill(dr & (rect(dx + 4, dy + 4, dx + dw - 4, dy + dh - 4) & ~rect(dx + 5, dy + 5, dx + dw - 5, dy + dh - 5)),
               'wood', 2)                                                    # the raised panel's bevel line
        cx, cy = dx + dw // 2, dy + dh // 2
        ring = (np.abs(ell(cx, cy + 2, 4, 3.4) - 0.8) < 0.3)
        P.fill(ring, 'gold', 1)
        P.fill(ring & (YY < cy + 2) & (XX < cx), 'gold', 3)
        P.fill(ring & (YY > cy + 3), 'gold', 0)
        P.fill(rect(cx - 1, cy - 3, cx + 2, cy), 'gold', 2)
        P.fill((XX == cx) & (YY == cy - 3), 'gold', 3)
        P.fill(rect(cx - 1, cy - 9, cx + 1, cy - 6), 'ink', 0)               # keyhole
        P.fill((XX == cx - 1) & (YY == cy - 9), 'wood', 1)
    P.fill(rect(dz0 + 2, DRAWERS[0][1] + DRAWERS[0][3] + 6, dz1 - 2, H - 8), 'wood', 1)
    # plinth, scuffed
    pl = rect(x0, H - 8, x1, H)
    P.fill(pl, 'wood', 1)
    P.fill(pl & (YY == H - 8), 'wood', 3)
    P.fill(pl & (YY == H - 7), 'wood', 2)
    for _ in range(30):
        sx = rng.randint(x0, x1 - 6)
        P.fill(rect(sx, H - 5, sx + rng.randint(2, 6), H - 4), 'wood', 2)


def build_counter(seed=17):
    rng = random.Random(seed)
    P = Paint(H, W)
    furnace(P, rng)
    prep_table(P, random.Random(seed + 1))
    counter(P, random.Random(seed + 2))
    cv = Canvas(W, H)
    cv.a = P.render()
    _moss(cv, random.Random(seed + 9))
    cv.a = despeckle_in(cv.a, cv.a[..., 3] == 255)
    cv.a = selout(cv.a)
    return cv


def _moss(cv, rng):
    x0, x1 = HEARTH['x0'], HEARTH['x1']
    m = MOUTH

    def away(x, y):
        if m['x0'] - 22 <= x < m['x1'] + 22 and y > m['top'] - 20:
            return False
        for (dx, dy, dw, dh) in DRAWERS:
            if dx - 4 <= x < dx + dw + 4 and dy - 4 <= y < dy + dh + 4:
                return False
        return True
    moss.patches(cv, rng, (x0, 290, x0 + 40, H - 2), 5, size=(8, 18), where=away)
    moss.patches(cv, rng, (x1 - 36, 300, x1, H - 2), 3, size=(8, 16), where=away)
    moss.patches(cv, rng, (x1, 252, x1 + 10, H - 2), 4, size=(6, 10), where=away)
    moss.patches(cv, rng, (x0, HEARTH_TOP[1] + 10, x0 + 30, HEARTH_TOP[1] + 40), 2, size=(6, 12), where=away)
    moss.along(cv, rng, x0 - 2, x0 + 50, H - 6, 'ledge', every=(4, 14), size=(8, 16), height=(3, 6))
    moss.along(cv, rng, COUNTER['x0'], COUNTER['x1'], H - 8, 'ledge', every=(30, 110), size=(10, 26), height=(3, 7))
    moss.patches(cv, rng, (COUNTER['x0'], 334, COUNTER['x1'], H - 9), 12, size=(8, 20), mode='creep', where=away)
    moss.patches(cv, rng, (COUNTER['x0'], 318, COUNTER['x0'] + 120, H - 2), 3, size=(8, 16), where=away)
    moss.patches(cv, rng, (COUNTER['x1'] - 120, 318, COUNTER['x1'], H - 2), 3, size=(8, 16), where=away)
    for lx in (TABLE['x0'] + 8, TABLE['x1'] - 20):
        moss.clump(cv, rng, lx - 2, H - 1, 16, 5, 'ledge')


if __name__ == '__main__':
    import sys
    import time
    t = time.time()
    cv = build_counter()
    print('counter', time.time() - t)
    cv.save(sys.argv[1] if len(sys.argv) > 1 else '/tmp/counter.png')
