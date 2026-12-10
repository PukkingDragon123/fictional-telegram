"""Cook room, the hearth: kama pot, iron kettle and their steam, the copper
hood, the bamboo drying pole and the four herb bundles drying over the fire."""
import math
import random
import numpy as np
from pixel import Canvas, PAL, step
import pixel
import remake_props_room1_kit as K
from remake_props_room1_kit import T, px, put, sh, ell, poly, lathe, tube, rope, stroke

IRON = ['ink1', 'stone0', 'stone1', 'stone2', 'stone3']
IRON_CUTS = [0.34, 0.5, 0.68, 0.84]
PROPS = {}


def reg(name, x, y, **shadow):
    def deco(fn):
        PROPS[name] = (fn, (x, y), shadow)
        return fn
    return deco


# ---------------------------------------------------------------- kama pot
@reg('kama_pot', 58, 170)
def kama_pot():
    W, H = 66, 44
    cv = Canvas(W, H)
    rng = random.Random(1001)
    cx = 33.0
    # belly below the flange: hand-cast iron, a soft bowl
    def belly(t):
        return 29.0 * math.sqrt(max(0.0, 1 - (t * 0.92) ** 2.6)) + 0.4
    S = lathe(cv, cx, 20, 24, belly, IRON, amb=0.25, refl=0.16, spec=0.04, spec_col='stone4',
              cuts=IRON_CUTS, wob=0.35, seed=3, vy=0.45)
    # soot builds up toward the fire, rust runs from the flange
    K.soot(cv, S.m, S.t + np.abs(S.u) * 0.12, [0.72, 0.9], amp=0.08, seed=2.0)
    for (x0, ln) in ((14, 6), (19, 3), (27, 8), (31, 4), (40, 5), (47, 3), (52, 6)):
        y0 = 23 + rng.randint(0, 1)
        for j in range(ln):
            xx = x0 + (1 if j > ln * 0.6 and x0 % 2 else 0)
            px(cv, xx, y0 + j, 'copper1' if j < ln - 2 else 'copper0')
        px(cv, x0, y0, 'copper2')
    for (x, y) in ((10, 27), (15, 31), (22, 25), (24, 34), (36, 29), (43, 33), (17, 37), (29, 38)):
        if cv.get(x, y)[3]:
            px(cv, x, y, 'ink')
            sh(cv, x + 1, y + 1, 1)                      # a pit in the casting, its far lip lit
    # the lit flank keeps one long soft highlight
    for y in range(24, 33):
        x = 11 + (y - 24) // 4
        if S.m[y, x]:
            px(cv, x, y, 'stone2' if y < 31 else 'stone1')
    # the wide flange (hane): a ring standing out round the waist
    fy, frx, fry = 19.0, 32.2, 4.2
    top = ell(W, H, cx, fy, frx, fry)
    edge = ell(W, H, cx, fy + 2, frx, fry) & ~top
    for (y, x) in zip(*np.nonzero(edge)):
        u = (x + 0.5 - cx) / frx
        c = 'stone2' if u < -0.55 else ('stone1' if u < 0.1 else ('stone0' if u < 0.75 else 'ink1'))
        px(cv, x, y, c)
    for (y, x) in zip(*np.nonzero(top)):
        u = (x + 0.5 - cx) / frx
        back = y + 0.5 < fy
        c = 'stone2' if u < 0.25 else 'stone1'
        if back:
            c = 'stone1' if u < 0.3 else 'stone0'
        px(cv, x, y, c)
    for (y, x) in zip(*np.nonzero(top & ~ell(W, H, cx, fy - 0.6, frx - 0.8, fry - 0.6))):
        if y + 0.5 > fy and (x + 0.5 - cx) < 12:
            px(cv, x, y, 'stone3')                         # the lit front lip of the flange
    for x in range(3, W - 3):                              # its shadow on the belly
        for k, n in ((0, -2), (1, -1)):
            y = int(fy + 2 + fry * math.sqrt(max(0, 1 - ((x + 0.5 - cx) / frx) ** 2))) + 1 + k
            if S.m[min(H - 1, y), x]:
                sh(cv, x, y, n)
    # collar between flange and lid
    S2 = lathe(cv, cx, 12, 7, lambda t: 25.4, IRON, amb=0.25, refl=0.1, cuts=IRON_CUTS)
    for x in range(int(cx - 25), int(cx + 26)):
        sh(cv, x, 12, -1)
    # iron lugs on the collar
    for side in (-1, 1):
        lx = int(cx + side * 25.5)
        for (dx, dy, c) in ((0, 0, 'stone1'), (side, 0, 'stone0'), (side * 2, 1, 'ink1'), (side * 2, 2, 'ink1'),
                            (side, 3, 'stone0'), (0, 3, 'ink1'), (side, 1, None), (side, 2, None)):
            if c:
                px(cv, lx + dx, 13 + dy, c)
        px(cv, lx + (0 if side < 0 else 0), 13, 'stone2' if side < 0 else 'stone1')
    # the wooden lid: boards running front to back, held by a cross cleat
    ly, lrx, lry = 10.0, 26.5, 5.0
    lt = ell(W, H, cx, ly, lrx, lry)
    le = ell(W, H, cx, ly + 2, lrx, lry) & ~lt
    seams = [cx - 14.5, cx - 1.5, cx + 12.5]
    bases = [4, 3, 4, 3]
    for (y, x) in zip(*np.nonzero(lt)):
        b = sum(1 for s in seams if x >= s)
        base = bases[b]
        u = (x + 0.5 - cx) / lrx
        tone = base + (1 if u < -0.55 and y < ly else 0) - (1 if u > 0.6 else 0)
        # grain: short dashes along the board
        g = (int(x * 1.7 + b * 3) % 5 == 0) and ((y + x // 3) % 4 != 0)
        if g:
            tone -= 1
        px(cv, x, y, T('wood', tone))
    for s in seams:
        for y in range(H):
            if lt[y, int(s)]:
                px(cv, int(s), y, 'wood1')
                if lt[y, int(s) + 1]:
                    sh(cv, int(s) + 1, y, 1)
    for (y, x) in zip(*np.nonzero(le)):
        u = (x + 0.5 - cx) / lrx
        c = 'wood3' if u < -0.5 else ('wood2' if u < 0.4 else 'wood1')
        if (x % 13) in (5, 6) and u > -0.3:
            c = 'wood1'                                    # end grain where the boards meet
        px(cv, x, y, c)
    rim = lt & ~ell(W, H, cx, ly - 0.5, lrx - 1, lry - 1)
    for (y, x) in zip(*np.nonzero(rim)):
        if y < ly:
            px(cv, x, y, 'wood2')                          # the far rim of the lid, a step down
    # scorched right edge, steam-dark front
    for (y, x) in zip(*np.nonzero(lt | le)):
        u = (x + 0.5 - cx) / lrx
        if u > 0.78 and (x + y) % 3 != 0:
            sh(cv, x, y, -1)
    for x in (12, 13, 21, 38, 39, 47):
        sh(cv, x, int(ly + lry + 1), -1)
    # the cleat across the boards
    x0, x1, cy0 = int(cx - 16), int(cx + 15), 5
    for x in range(x0, x1 + 1):
        lit = x < cx + 6
        px(cv, x, cy0, 'wood5' if lit else 'wood4')
        px(cv, x, cy0 + 1, 'wood4' if lit else 'wood3')
        px(cv, x, cy0 + 2, 'wood3' if lit else 'wood2')
        px(cv, x, cy0 + 3, 'wood2')
        px(cv, x, cy0 + 4, 'wood1')
        if x % 6 == 2:
            px(cv, x, cy0 + 2, 'wood2')                    # grain on the cleat face
    px(cv, x0, cy0, 'wood4'); px(cv, x1, cy0, 'wood3')
    for y in range(cy0, cy0 + 5):
        px(cv, x0, y, 'wood3' if y < cy0 + 3 else 'wood2')
        px(cv, x1, y, 'wood1')
    for x in range(x0 + 2, x1 + 3):                        # its shadow on the lid
        sh(cv, x, cy0 + 5, -1)
        if x > x1 - 1:
            sh(cv, x, cy0 + 4, -1); sh(cv, x, cy0 + 3, -1)
    for x in (x0 + 4, x1 - 4):
        px(cv, x, cy0 + 2, 'ink1')                         # wooden pegs
        px(cv, x, cy0 + 1, 'wood2')
    for x in range(int(cx - 6), int(cx + 4)):
        if x % 3:
            px(cv, x, cy0, 'paper3')                       # worn pale where hands lift it
    return K.finish(K.margin(cv))


# ---------------------------------------------------------------- tetsubin
@reg('kettle_tetsubin', 158, 160)
def kettle_tetsubin():
    W, H = 62, 56
    cv = Canvas(W, H)
    cx, by0, by1 = 27.0, 21, 53
    IR = IRON

    def prof(t):
        return 23.2 * (0.6 + 0.4 * math.sin(math.pi * min(1, 0.2 + t * 0.86)) ** 0.5)

    # the bail goes behind first (its far half), then the body
    bail = []
    for k in range(0, 121):
        a = math.radians(180 + k * 1.5)
        bail.append((cx + math.cos(a) * 21.5, by0 - 1 + math.sin(a) * 17.5))
    S = lathe(cv, cx, by0, by1 - by0 + 1, prof, IR, amb=0.25, refl=0.18, spec=0.03, spec_col='stone4',
              cuts=IRON_CUTS, wob=0.3, seed=5, vy=0.45)
    # arare: cast bumps on a grid wrapped round the body
    rows = list(range(by0 + 5, by1 - 4, 4))
    for i, y in enumerate(rows):
        xl, xr, ccx = S.rows[y]
        hw = (xr - xl) / 2
        for j in range(-9, 10):
            phi = (j + (0.5 if i % 2 else 0)) * 0.3
            if abs(phi) > 1.38:
                continue
            u = math.sin(phi)
            x = int(round(ccx + u * hw))
            if not S.m[y, x]:
                continue
            lit = u < 0.35
            if lit:
                sh(cv, x, y, 2 if u < -0.2 else 1)
            sh(cv, x + 1, y + 1, -1)
            if u < -0.1 and math.cos(phi) > 0.5:
                sh(cv, x + 1, y, 1)
    # shoulder ridge and the foot band
    for y, n in ((by0 + 2, -1), (by0 + 3, 1), (by1 - 3, -1), (by1 - 2, 1)):
        xl, xr, ccx = S.rows[y]
        for x in range(int(round(xl)) + 1, int(round(xr)) - 1):
            sh(cv, x, y, n)
    # rust bloom where the water boils over
    for (x, y, c) in ((34, 41, 'copper1'), (35, 41, 'copper2'), (35, 42, 'copper1'), (13, 46, 'copper1'),
                      (14, 46, 'copper0'), (42, 31, 'copper1'), (24, 50, 'copper0'), (25, 50, 'copper1'),
                      (44, 44, 'copper0')):
        px(cv, x, y, c)
    # spout: a tapered tube curving up and out
    sp = [(cx + 18, by0 + 17), (cx + 23, by0 + 13), (cx + 27, by0 + 7), (cx + 30, by0 + 1), (cx + 32.5, by0 - 3)]
    tube(cv, K.smooth_path(sp, 6), 3.3, IR, r_end=1.6, amb=0.25, refl=0.12, cuts=IRON_CUTS)
    px(cv, cx + 33, by0 - 4, 'ink'); px(cv, cx + 32, by0 - 4, 'stone2')
    for k in range(3):                                     # where the spout joins the body
        sh(cv, cx + 17 + k, by0 + 19 + k // 2, -1)
    # domed lid with a raised rim and a brass knob
    L = lathe(cv, cx, by0 - 5, 6, lambda t: 5.5 + 5.5 * t ** 0.6, IR, amb=0.25, refl=0.1, cuts=IRON_CUTS)
    for x in range(int(cx - 12), int(cx + 13)):
        u = (x + 0.5 - cx) / 12.5
        px(cv, x, by0 + 1, 'stone2' if u < -0.3 else ('stone1' if u < 0.4 else 'ink1'))
        px(cv, x, by0, 'ink1' if abs(u) < 0.9 else 'ink')
    for x in range(int(cx - 11), int(cx + 12)):
        sh(cv, x, by0 + 2, -1)
    kn = ell(W, H, cx, by0 - 7.5, 3.2, 2.8)
    K.shade_mask(cv, kn, ['gold0', 'gold1', 'gold2', 'gold3'], R=2.5, amb=0.2, spec=0.12, spec_col='gold4')
    px(cv, cx - 1, by0 - 4, 'gold0'); px(cv, cx, by0 - 4, 'gold0'); px(cv, cx + 1, by0 - 4, 'gold0')
    # lugs and the bail: forged iron at the ends, rattan wound round the grip
    for side in (-1, 1):
        lx = int(cx + side * 21.5)
        for (dx, dy, c) in ((0, 0, 'stone2'), (side, 0, 'stone1'), (0, 1, 'stone1'), (side, 1, 'ink1'),
                            (0, 2, 'stone0'), (side, 2, 'ink1'), (-side, 1, 'stone0')):
            px(cv, lx + dx, by0 - 1 + dy, c)

    def bail_tex(s, u, i, x, y):
        f = s / 98.0
        if 0.26 < f < 0.74:
            band = int((s + u * 1.2) / 1.6) % 2
            return i + (0 if band else -1) + 1
        return i
    seg = [(cx + math.cos(math.radians(180 + k * 3)) * 21.5, by0 - 2 + math.sin(math.radians(180 + k * 3)) * 18)
           for k in range(61)]
    tube(cv, seg, 1.35, ['ink1', 'stone0', 'stone1', 'stone2'], amb=0.2, refl=0.05, tex=None)
    grip = seg[15:46]
    tube(cv, grip, 1.7, ['wood1', 'wood2', 'gold1', 'gold2', 'gold3', 'gold4'], amb=0.2, refl=0.05,
         tex=lambda s, u, i, x, y: i - 1 if int((s + u * 1.5) / 1.7) % 2 == 0 else i)
    for k in (0, -1):                                       # binding at each end of the wrap
        for g in (grip[0], grip[-1]):
            px(cv, g[0], g[1] + k, 'wood1')
    return K.finish(K.margin(cv))


# ---------------------------------------------------------------- steam
def steam(w, h, n, sources):
    """Steam rising in thin curling ribbons. Along each ribbon the curl and the
    gaps travel upward one n-th of their wavelength per frame, so the loop is
    seamless. The ribbon widens and fades as it rises. Partial alpha in three
    crisp steps; the lit (left) side of a wisp is whiter."""
    frames = []
    yy, xx = np.mgrid[0:h, 0:w].astype(float) + 0.5
    for f in range(n):
        ph_f = 2 * math.pi * f / n
        dens = np.zeros((h, w))
        side = np.zeros((h, w))
        for (sx, sy, amp, lam, ph, gap) in sources:
            d = np.clip(sy - yy, 0, None)
            t = np.clip(d / h, 0, 1)
            xc = sx + np.sin(2 * math.pi * d / lam + ph - ph_f) * amp * (0.2 + t * 1.2) + t * 2.0
            wd = 0.7 + t * 2.4
            across = (xx - xc) / wd
            g = np.exp(-across ** 2 * 1.3)
            # breaks travelling up the ribbon
            br = 0.5 + 0.5 * np.sin(2 * math.pi * d / (lam * 0.75) + ph * 1.7 - ph_f)
            g *= (1 - gap) + gap * br
            g *= (1 - t) ** 1.25 * np.clip(d / 3.0, 0, 1)
            better = g > dens
            dens = np.where(better, g, dens)
            side = np.where(better, across, side)
        cv = Canvas(w, h)
        al = np.zeros((h, w), np.uint8)
        al[dens > 0.13] = 52
        al[dens > 0.3] = 100
        al[dens > 0.52] = 156
        col = np.where((dens > 0.42) & (side < 0.35), 2, np.where(dens > 0.25, 1, 0))
        names = ['cloud1', 'cloud2', 'white']
        for c in range(3):
            m = (al > 0) & (col == c)
            r_, g_, b_ = PAL[names[c]]
            cv.a[m, 0], cv.a[m, 1], cv.a[m, 2] = r_, g_, b_
            cv.a[m, 3] = al[m]
        frames.append(cv)
    return frames


@reg('steam_kama', 79, 140)
def steam_kama():
    return steam(24, 56, 8, [(12.0, 55.5, 2.3, 26.0, 0.0, 0.7), (7.0, 54.5, 1.5, 19.0, 2.4, 0.9),
                             (16.5, 55.0, 1.7, 30.0, 1.2, 0.85)])


@reg('steam_kettle', 219, 134)
def steam_kettle():
    return steam(18, 46, 8, [(4.5, 45.5, 2.0, 20.0, 0.6, 0.7), (7.0, 45.0, 1.5, 17.0, 3.3, 0.9)])


# ---------------------------------------------------------------- copper hood
@reg('hearth_hood', 35, 36)
def hearth_hood():
    W, H = 212, 174
    cv = Canvas(W, H)
    rng = random.Random(1010)
    CU = ['copper0', 'copper1', 'copper2', 'copper3', 'copper4']
    # flue pipe up into the ceiling
    S = lathe(cv, 106, 0, 80, lambda t: 15.0, CU, amb=0.2, refl=0.16, spec=0.05, spec_col='copper4',
              cuts=[0.3, 0.48, 0.66, 0.8], wob=0.0)
    for y in range(0, 80):                               # rolled seam down the pipe
        px(cv, 113, y, 'copper1')
        px(cv, 114, y, 'copper3' if y % 9 else 'copper2')
    for y0 in (14, 44, 70):                              # bands
        lathe(cv, 106, y0, 4, lambda t: 16.6, CU, amb=0.2, refl=0.16, spec=0.12, spec_col='copper4',
              cuts=[0.3, 0.48, 0.66, 0.8])
        for x in range(91, 122):
            sh(cv, x, y0 + 4, -1)
        for x in (95, 104, 116):
            K.rivet(cv, x, y0 + 1)
    K.soot(cv, S.m, np.clip((np.mgrid[0:H, 0:W][0] - 40) / 40.0, 0, 1), [0.55], amp=0.12, seed=1.0)
    # drying rod across the flue
    tube(cv, [(3, 23.5), (W - 4, 23.5)], 2.2, ['wood1', 'wood2', 'wood3', 'wood4', 'wood5'], amb=0.2,
         cuts=[0.25, 0.45, 0.62, 0.78])
    for x in (4, W - 9):
        cv.rect(x, 18, 5, 10, 'stone1'); cv.hline(x, x + 4, 18, 'stone3'); cv.vline(x, 18, 27, 'stone2')
        cv.vline(x + 4, 18, 27, 'stone0'); cv.hline(x, x + 4, 27, 'ink1')
        K.nail(cv, x + 1, 20)
    # the hood: a four-sided frustum of riveted, hammered copper
    top_y, bot_y = 76, 160
    TL, TR, BL, BR = (78, top_y), (134, top_y), (2, bot_y), (W - 2, bot_y)
    FTL, FTR, FBL, FBR = (88, top_y), (124, top_y), (34, bot_y), (W - 34, bot_y)
    left = poly(W, H, [TL, FTL, FBL, BL])
    front = poly(W, H, [FTL, FTR, FBR, FBL])
    right = poly(W, H, [FTR, TR, BR, FBR]) & ~front
    left &= ~front
    yy, xx = np.mgrid[0:H, 0:W]
    for m, base in ((left, 3), (front, 2), (right, 1)):
        tone = np.full((H, W), base)
        # hammered: a few soft dimples, each a dark dab with a lit lip below it
        hsh = K.WG._hash(np.floor(xx / 3), np.floor(yy / 3), 4.0 + base)
        dim = (hsh > 0.93) & (xx % 3 == 1) & (yy % 3 == 1)
        tone = np.where(dim, tone - 1, tone)
        lip = np.zeros_like(dim)
        lip[1:, :] = dim[:-1, :]
        tone = np.where(lip & (base > 1), tone + 1, tone)
        K.put_idx(cv, m, np.clip(tone, 0, 4), CU)
    t_h = np.clip((yy - top_y) / (bot_y - top_y), 0, 1)
    K.soot(cv, left | front | right, t_h, [0.72, 0.9], amp=0.07, seed=5.0)
    # crisp edges where the faces meet
    stroke(cv, [FTL, FBL], 'copper4')
    stroke(cv, [(FTR[0] + 1, FTR[1]), (FBR[0] + 1, FBR[1])], 'copper0')
    stroke(cv, [TL, BL], 'copper4')
    # panel seams with rivets (lap joints: dark line, lit lip under it)
    for k in range(1, 4):
        t = k / 4
        y = int(top_y + (bot_y - top_y) * t)
        xa = TL[0] + (BL[0] - TL[0]) * t
        xb = TR[0] + (BR[0] - TR[0]) * t
        for x in range(int(xa) + 1, int(xb)):
            if cv.get(x, y)[3]:
                px(cv, x, y, 'copper0')
                sh(cv, x, y + 1, 1)
        for x in range(int(xa) + 4, int(xb) - 3, 7):
            K.rivet(cv, x, y - 2)
            if rng.random() < 0.16 + 0.12 * k:           # verdigris weeping from the rivets
                ln = rng.randint(3, 9)
                for j in range(ln):
                    px(cv, x + 1 + (j > ln // 2 and x % 2), y + 1 + j, 'teal2' if j < ln - 3 else 'teal1')
                px(cv, x + 2, y + 1, 'teal3')
    # a riveted patch over a burnt-through spot, and a dent
    cv.rect(150, 128, 16, 11, 'copper2')
    K.bevel(cv, 150, 128, 16, 11, 'copper', 2, lit=2, dark=-2)
    for (x, y) in ((151, 129), (163, 129), (151, 136), (163, 136)):
        K.rivet(cv, x, y)
    for a in range(-60, 120, 12):
        r = math.radians(a)
        px(cv, 60 + math.cos(r) * 6, 110 + math.sin(r) * 3, 'copper4' if a < 30 else 'copper1')
    # the Kojin fire charm pasted on the front
    cv.rect(98, 96, 16, 44, 'paper4'); cv.vline(113, 96, 139, 'paper2'); cv.hline(98, 113, 139, 'paper2')
    cv.vline(98, 96, 139, 'paper3'); cv.hline(98, 113, 96, 'white')
    for i, ch in enumerate('FIRE'):
        pixel.text(cv, 104, 100 + i * 7, ch, 'red2' if i % 2 == 0 else 'ink', rng, True)
    cv.rect(102, 128, 8, 8, 'red2'); cv.hline(102, 109, 128, 'red4'); cv.px(104, 130, 'red4'); cv.px(106, 132, 'red4')
    for y in range(120, 140):
        if (y * 3) % 5 == 0:
            sh(cv, 112, y, -1)
    for (x, y) in ((99, 137), (100, 138), (99, 138), (111, 97), (112, 98)):
        sh(cv, x, y, -1)                                   # soot-browned corners
    # thick rolled lip and the rail
    for x in range(0, W):
        for k, c in enumerate(('copper4', 'copper3', 'copper3', 'copper2', 'copper1', 'copper0')):
            cv.px(x, bot_y + k, c if x < W - 30 or k < 1 else step(K.rgb(c), -1))
        if x % 9 == 4:
            cv.px(x, bot_y + 2, 'copper2')
    cv.rect(0, bot_y + 6, W, 2, 'stone1'); cv.hline(0, W - 1, bot_y + 6, 'stone2')
    for x in range(0, W, 17):
        K.nail(cv, x + 3, bot_y + 6)
    return K.finish(K.margin(cv))


# ---------------------------------------------------------------- drying pole
@reg('drying_pole', 35, 40)
def drying_pole():
    W, H = 212, 24
    cv = Canvas(W, H)
    rng = random.Random(1015)
    BAMBOO = ['wood0', 'wood1', 'wood2', 'wood3', 'wood4', 'paper2']     # smoke-browned susudake
    nodes = [3, 38, 71, 108, 141, 176, 208]
    ropes = (12, W - 14)

    def btex(s, u, i, x, y):
        k = min(range(len(nodes)), key=lambda j: abs(nodes[j] - x))
        d = x - nodes[k]
        if d == 0:
            return i - 2                                  # the node ring
        if d == 1 or (d == -1 and u < 0):
            return i + 1                                  # the swelling either side
        if (x * 7 + y * 13) % 29 == 0 and u > -0.4:
            return i - 1                                  # fibre streaks
        if u > 0.5 and 80 < x < 150:
            return i - 1                                  # soot on the underside over the fire
        return i
    tube(cv, [(1.5, 19.0), (W - 2.5, 19.0)], 2.6, BAMBOO, tex=btex, refl=0.06, cap=False, amb=0.2,
         cuts=[0.24, 0.4, 0.55, 0.7, 0.82])
    # a long split along one segment, and mould spots
    for x in range(118, 136):
        px(cv, x, 18, 'wood1')
        if x % 4 == 0:
            px(cv, x, 17, 'paper2')
    for (x, y) in ((51, 20), (52, 20), (52, 21), (160, 20), (161, 21), (189, 20)):
        px(cv, x, y, 'stone1')
    # cut ends showing the hollow
    for ex, sgn in ((1, -1), (W - 3, 1)):
        for y in range(17, 22):
            px(cv, ex, y, 'paper2' if y < 19 else 'wood2')
        px(cv, ex, 19, 'wood0'); px(cv, ex, 18, 'wood1')
    # frayed ropes up to the rafters, lashed round the pole
    for rx in ropes:
        for y in range(0, 17):                           # thin two-ply hemp: the ply crosses every 2 px
            wob = 1 if 6 <= y <= 9 else 0
            px(cv, rx + wob, y, 'paper2' if (y // 2) % 2 else 'paper1')
            if y % 2 == 0:
                px(cv, rx + wob + 1, y, 'paper0')
        px(cv, rx - 1, 3, 'paper1'); px(cv, rx + 2, 11, 'paper0')          # loose fibres
        for k in range(3):                               # lashing turns, wound diagonally round the pole
            for j in range(5):
                px(cv, rx - 3 + k * 2 + j // 2, 17 + j, 'paper2' if j < 2 else ('paper1' if j < 4 else 'paper0'))
        px(cv, rx + 4, 16, 'paper2'); px(cv, rx + 4, 17, 'paper1'); px(cv, rx + 5, 17, 'paper0')   # the knot
        for j, (dx, c) in enumerate(((5, 'paper1'), (6, 'paper1'), (6, 'paper0'), (7, 'paper1'))):
            px(cv, rx + dx, 18 + j, c)                    # and its frayed tail
        px(cv, rx + 8, 22, 'paper0')
    # soot gathers at the top of the pole between the ropes
    for x in range(20, W - 20):
        if x % 5 == 0 and 70 < x < 160:
            sh(cv, x, 17, -1)
    return K.finish(K.margin(cv))


# ---------------------------------------------------------------- herb bundles
def _leaf_px(cv, x, y, ang, ln, wd, ramp, lit=True, tr=None):
    """A small pointed leaf with a midrib from (x, y) along ang. ramp: dark..light (4)."""
    ca, sa = math.cos(ang), math.sin(ang)
    for j in range(0, int(ln) + 1):
        u = j / max(1, ln)
        half = wd * math.sin(math.pi * min(1, u * 0.95 + 0.08)) ** 0.7
        for i in (-1, 0, 1):
            if i and abs(i) > half + 0.3:
                continue
            X = x + j * ca - i * sa
            Y = y + j * sa + i * ca
            if i == 0:
                c = ramp[1] if j else ramp[0]
            elif (i < 0) == lit:
                c = ramp[3] if u < 0.75 else ramp[2]
            else:
                c = ramp[2] if u < 0.5 else ramp[1]
            if tr:
                X, Y = tr(X, Y)
            px(cv, X, Y, c)


HERB = {
    # kind: (sprigs, half angle of the fan (rad), where the flowers / heads start along a sprig)
    'sage': (7, 0.27, 0.12),
    'lavender': (8, 0.3, 0.3),
    'yarrow': (6, 0.28, 0.5),
    'chilli': (6, 0.26, 0.3),
}


def _sprigs(kind, seed, L, tie):
    rng = random.Random(seed)
    n, spread, h0 = HERB[kind]
    out = []
    for k in range(n):
        f = (k + 0.5) / n * 2 - 1 + rng.uniform(-0.12, 0.12)        # -1 .. 1 across the fan
        ln = (L - tie - 4) * rng.uniform(0.78, 1.0)
        if kind == 'chilli':
            ln -= 10
        if kind == 'yarrow':
            ln -= 3
        out.append(dict(f=f, a=f * spread, ln=ln, depth=rng.random(), seed=rng.random() * 100))
    out.sort(key=lambda d: d['depth'])
    return out, h0


def herb_frames(kind, seed, L, n=8):
    """A bundle of sprigs hung head down from a twine loop: they fan out from
    the red tie, the near ones lit on the left, the far ones a tone darker.
    The bundle swings on its string, the tips lagging behind."""
    W = 24
    tie = 10
    sprigs, h0 = _sprigs(kind, seed, L, tie)
    ph = random.Random(seed + 9).uniform(0, 6.28)
    frames = []
    for fi in range(n):
        cv = Canvas(W, L)
        a = 2 * math.pi * fi / n + ph

        def tr(x, y):
            lag = max(0.0, y - tie)
            th = math.radians(3.0) * math.sin(a - lag * 0.05) + math.radians(1.4) * math.sin(a * 2 - lag * 0.1) * lag / L
            return W / 2 + x * math.cos(th) - y * math.sin(th), x * math.sin(th) + y * math.cos(th)

        def P(x, y, c):
            X, Y = tr(x, y)
            px(cv, X, Y, c)
        for j in range(tie):                                  # the twine up to the pole
            P(0.0 if j % 4 < 2 else 0.4, j, 'paper2' if j % 3 else 'paper1')
        for sp in sprigs:
            back = sp['depth'] < 0.38
            lit = sp['f'] < -0.3
            shade = sp['f'] > 0.4
            dt = (1 if lit else 0) - (1 if shade else 0) - (1 if back else 0)
            ln = sp['ln']
            pts = []
            for k in range(int(ln) + 1):
                s_ = k / max(1, ln)
                ang = sp['a'] * (1 - 0.25 * s_)                   # tips droop toward plumb
                x = sp['f'] * 1.0 + math.sin(ang) * k
                y = tie + 2 + math.cos(ang) * k
                pts.append((x, y, s_))
            side_out = 1 if sp['f'] > 0 else -1
            if kind == 'sage':
                def leafc(s_):
                    if s_ < 0.3:
                        return [T('leaf', 1 + dt), T('leaf', 2 + dt), T('jade', 3 + dt), T('jade', 4 + dt)]
                    if s_ < 0.55:
                        return [T('leaf', 1 + dt), T('jade', 2 + dt), T('jade', 3 + dt), T('paper', 2 + dt)]
                    return [T('wood', 2 + dt), T('paper', 0 + dt), T('paper', 1 + dt), T('paper', 2 + dt)]
                for (x, y, s_) in pts:
                    P(x, y, T('leaf', 2 + dt) if s_ < 0.4 else T('paper', 0 + dt))
                for k in range(3, len(pts), 3):
                    x, y, s_ = pts[k]
                    if s_ < 0.22:
                        continue
                    sd = -1 if (k // 3) % 2 else 1
                    ang = math.pi / 2 - sd * (0.95 - 0.3 * s_) + sp['a']
                    _leaf_px(cv, x, y, ang, 3 if s_ < 0.85 else 2, 1.0, leafc(s_), lit=sd < 0, tr=tr)
                x, y, s_ = pts[-1]
                _leaf_px(cv, x, y - 1, math.pi / 2 + sp['a'], 3, 1.0, leafc(1.0), tr=tr)
            elif kind == 'lavender':
                for (x, y, s_) in pts:
                    if s_ < h0:
                        P(x, y, T('leaf', 2 + dt))
                        continue
                    k = int(round(y)) % 2
                    tip = s_ > 0.93
                    P(x, y, T('purp', 2 + dt) if not tip else T('purp', 1 + dt))
                    if k == 0 and not tip:
                        P(x - 1, y, T('purp', 3 + dt))
                        P(x + 1, y, T('purp', 1 + dt))
            elif kind == 'yarrow':
                for (x, y, s_) in pts:
                    P(x, y, T('leaf', 2 + dt) if s_ < 0.9 else T('leaf', 1 + dt))
                for k in range(4, int(len(pts) * 0.7), 4):          # feathery leaflets
                    x, y, s_ = pts[k]
                    sd = -1 if (k // 4) % 2 else 1
                    P(x + sd, y + 1, T('leaf', 3 + dt if sd < 0 else 1 + dt))
                    P(x + sd * 2, y + 2, T('leaf', 2 + dt))
                heads = []
                for q, o, r in ((0.42, -1.5, 2), (0.58, 1.5, 2), (0.74, -1.2, 2), (0.999, 0, 3)):
                    x, y, s_ = pts[int(len(pts) * q)]
                    heads.append(((x, y, s_), o * (1 if sp['depth'] > 0.5 else -1), r))
                for (x, y, s_), o, r in heads:
                    for dy in range(-1, 3):
                        hw_ = r - (1 if dy in (-1, 2) else 0)
                        for dx in range(-hw_, hw_ + 1):
                            c = 'gold3' if (dx < 0 and dy < 1) else ('gold2' if dy < 2 else 'gold1')
                            if (dx * 3 + dy * 5 + int(sp['seed'])) % 7 == 0:
                                c = 'paper4' if dy < 1 else 'paper3'
                            if dy == -1 and dx <= 0:
                                c = 'gold4' if not back else 'gold3'
                            if back or shade:
                                c = step(K.rgb(c), -1)
                            P(x + dx + o, y + dy, c)
            else:   # chilli
                for (x, y, s_) in pts:
                    P(x, y, T('leaf', 1 + dt) if s_ < 0.5 else T('wood', 2 + dt))
                pods = [(pts[-1], 9 + int(sp['depth'] * 4), side_out)]
                if sp['depth'] > 0.2:
                    pods.insert(0, (pts[int(len(pts) * 0.35)], 8, -side_out))
                for (x, y, s_), pl, curl in pods:
                    P(x, y, 'leaf2'); P(x - 1, y, 'leaf1'); P(x + 1, y, 'leaf1')
                    for j in range(1, pl):
                        tt = j / pl
                        X = x + curl * (tt ** 2) * 2.0
                        Y = y + j
                        wdt = 1.25 * (1 - tt ** 1.8) + 0.3
                        for i in (-1, 0, 1):
                            if i and abs(i) > wdt:
                                continue
                            c = ['red4', 'red3', 'red1'][i + 1]
                            if back:
                                c = step(K.rgb(c), -1)
                            P(X + i, Y, c)
                        if j in (2, 3) and not back:
                            P(X - 1 if wdt > 1 else X, Y, 'red5')
                        if tt > 0.85:
                            P(X, Y, 'red1' if not back else 'red0')
        # cut stem ends standing up above the tie
        for k in range(-2, 3):
            P(k * 0.8, tie - 1 - (abs(k) % 2), 'leaf1' if k % 2 else ('wood2' if kind == 'chilli' else 'leaf2'))
        # the tie: red cotton wound round three times, a loose end
        for k in range(3):
            for i in range(-2, 3):
                c = 'red4' if i < -1 else ('red3' if i < 2 else 'red1')
                if k == 1:
                    c = step(K.rgb(c), -1) if i > -2 else c
                P(i, tie + k, c)
        P(2.8, tie + 3, 'red2'); P(3.3, tie + 4, 'red1')
        frames.append(K.finish(K.margin(cv)))
    return frames


for _name, _kind, _x, _L, _seed in (('herbs_drying_a', 'sage', 47, 45, 1020), ('herbs_drying_b', 'lavender', 73, 52, 1021),
                                    ('herbs_drying_c', 'yarrow', 167, 46, 1022), ('herbs_drying_d', 'chilli', 193, 51, 1023)):
    def _mk(kind=_kind, L=_L, seed=_seed):
        return herb_frames(kind, seed, L)
    PROPS[_name] = (_mk, (_x, 60), {})
