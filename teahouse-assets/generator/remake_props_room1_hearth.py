"""Cook room, the hearth: kama pot, iron kettle and their steam, the copper
hood, the bamboo drying pole and the four herb bundles drying over the fire."""
import math
import random
import numpy as np
from pixel import Canvas, PAL, step
import pixel
import remake_props_room1_kit as K
from remake_props_room1_kit import T, px, put, sh, ell, poly, lathe, tube, rope, stroke

IRON = ['ink', 'ink1', 'stone0', 'stone1', 'stone2', 'stone3']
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
    S = lathe(cv, cx, 20, 24, belly, IRON, amb=0.1, kd=1.0, refl=0.16, spec=0.04, spec_col='stone3',
              cuts=[0.24, 0.42, 0.62, 0.86, 1.02], wob=0.35, seed=3)
    # soot builds up toward the fire, rust runs from the flange
    for (y, x) in zip(*np.nonzero(S.m)):
        t = S.t[y, x]
        if t > 0.55 and K.BAYER4[y % 4, x % 4] + 0.47 < (t - 0.55) * 2.2:
            sh(cv, x, y, -1)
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
    S2 = lathe(cv, cx, 12, 7, lambda t: 25.4, IRON, amb=0.12, kd=0.95, refl=0.1, cuts=[0.24, 0.42, 0.62, 0.86, 1.02])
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
    IR = ['ink', 'ink1', 'stone0', 'stone1', 'stone2', 'stone3']

    def prof(t):
        return 23.2 * (0.6 + 0.4 * math.sin(math.pi * min(1, 0.2 + t * 0.86)) ** 0.5)

    # the bail goes behind first (its far half), then the body
    bail = []
    for k in range(0, 121):
        a = math.radians(180 + k * 1.5)
        bail.append((cx + math.cos(a) * 21.5, by0 - 1 + math.sin(a) * 17.5))
    S = lathe(cv, cx, by0, by1 - by0 + 1, prof, IR, amb=0.08, kd=1.0, refl=0.18, spec=0.03, spec_col='stone3',
              cuts=[0.22, 0.4, 0.6, 0.84, 1.03], wob=0.3, seed=5)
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
    tube(cv, K.smooth_path(sp, 6), 3.3, IR[1:], r_end=1.6, amb=0.1, refl=0.12, cuts=[0.3, 0.5, 0.75, 1.0])
    px(cv, cx + 33, by0 - 4, 'ink'); px(cv, cx + 32, by0 - 4, 'stone2')
    for k in range(3):                                     # where the spout joins the body
        sh(cv, cx + 17 + k, by0 + 19 + k // 2, -1)
    # domed lid with a raised rim and a brass knob
    L = lathe(cv, cx, by0 - 5, 6, lambda t: 5.5 + 5.5 * t ** 0.6, IR, amb=0.1, kd=1.0, refl=0.1,
              cuts=[0.22, 0.4, 0.6, 0.84, 1.03])
    for x in range(int(cx - 12), int(cx + 13)):
        u = (x + 0.5 - cx) / 12.5
        px(cv, x, by0 + 1, 'stone2' if u < -0.3 else ('stone1' if u < 0.4 else 'ink1'))
        px(cv, x, by0, 'ink1' if abs(u) < 0.9 else 'ink')
    for x in range(int(cx - 11), int(cx + 12)):
        sh(cv, x, by0 + 2, -1)
    kn = ell(W, H, cx, by0 - 7.5, 3.2, 2.8)
    K.shade_mask(cv, kn, ['gold0', 'gold1', 'gold2', 'gold3'], R=2.5, spec=0.12, spec_col='gold4')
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
    tube(cv, seg, 1.35, ['ink', 'ink1', 'stone0', 'stone1', 'stone2'], refl=0.05, tex=None)
    grip = seg[15:46]
    tube(cv, grip, 1.7, ['wood1', 'wood2', 'gold1', 'gold2', 'gold3', 'gold4'], refl=0.05,
         tex=lambda s, u, i, x, y: i - 1 if int((s + u * 1.5) / 1.7) % 2 == 0 else i)
    for k in (0, -1):                                       # binding at each end of the wrap
        for g in (grip[0], grip[-1]):
            px(cv, g[0], g[1] + k, 'wood1')
    return K.finish(K.margin(cv))


# ---------------------------------------------------------------- steam
def steam(w, h, n, sources, seed, rise=1.0):
    """Puffs of steam rising and curling, each frame moving every puff up by
    one n-th of their spacing, so the loop is seamless. Partial alpha in a few
    crisp steps; lit from the upper left."""
    rng = random.Random(seed)
    frames = []
    spacing = 9.0
    for f in range(n):
        dens = np.zeros((h, w))
        lit = np.zeros((h, w))
        yy, xx = np.mgrid[0:h, 0:w].astype(float) + 0.5
        for si, (sx, sy, amp, ph) in enumerate(sources):
            for k in range(-1, int(h / spacing) + 3):
                d = (k + f / n) * spacing * rise              # distance risen
                if d < 0:
                    continue
                y = sy - d
                if y < -6:
                    continue
                t = d / h
                x = sx + math.sin(d * 0.16 + ph) * amp * (0.3 + t * 1.4) + t * 2.0
                r = 1.4 + t * 4.2
                ry = r * 0.85
                q = ((xx - x) / r) ** 2 + ((yy - y) / ry) ** 2
                g = np.exp(-q * 1.6) * (1.0 - t) ** 1.2 * (min(1.0, d / 3.0))
                dens = np.maximum(dens, g)
                lit += np.exp(-(((xx - x + r * 0.45) / r) ** 2 + ((yy - y + ry * 0.4) / ry) ** 2) * 2.2) * (1 - t)
        cv = Canvas(w, h)
        al = np.zeros((h, w), np.uint8)
        al[dens > 0.18] = 70
        al[dens > 0.34] = 125
        al[dens > 0.55] = 180
        col = np.where(lit > 0.5, 2, np.where(dens > 0.42, 1, 0))
        names = ['cloud1', 'cloud2', 'white']
        for c in range(3):
            m = (al > 0) & (col == c)
            r_, g_, b_ = PAL[names[c]]
            cv.a[m] = (r_, g_, b_, 0)
            cv.a[m, 3] = al[m]
        frames.append(cv)
    return frames


@reg('steam_kama', 79, 140)
def steam_kama():
    return steam(24, 56, 8, [(11.5, 55.0, 2.2, 0.0), (8.0, 54.0, 1.6, 2.4), (15.0, 54.5, 1.8, 4.1)], 7)


@reg('steam_kettle', 219, 134)
def steam_kettle():
    return steam(18, 46, 8, [(4.0, 45.0, 1.6, 0.6), (6.0, 45.5, 1.2, 3.3)], 8, rise=0.95)


# ---------------------------------------------------------------- copper hood
@reg('hearth_hood', 35, 36)
def hearth_hood():
    W, H = 212, 174
    cv = Canvas(W, H)
    rng = random.Random(1010)
    CU = ['copper0', 'copper1', 'copper2', 'copper3', 'copper4']
    # flue pipe up into the ceiling
    S = lathe(cv, 106, 0, 80, lambda t: 15.0, CU, amb=0.12, kd=1.0, refl=0.16, spec=0.05, spec_col='copper4',
              cuts=[0.3, 0.55, 0.8, 1.0], wob=0.0)
    for y in range(0, 80):                               # rolled seam down the pipe
        px(cv, 113, y, 'copper1')
        px(cv, 114, y, 'copper3' if y % 9 else 'copper2')
    for y0 in (14, 44, 70):                              # bands
        lathe(cv, 106, y0, 4, lambda t: 16.6, CU, amb=0.14, kd=1.0, refl=0.16, spec=0.12, spec_col='copper4',
              cuts=[0.3, 0.55, 0.8, 1.0])
        for x in range(91, 122):
            sh(cv, x, y0 + 4, -1)
        for x in (95, 104, 116):
            K.rivet(cv, x, y0 + 1)
    for y in range(0, 80):                               # soot climbing the pipe
        for x in range(91, 122):
            if S.m[y, x] and y > 50 and K.BAYER4[y % 4, x % 4] + 0.47 < (y - 50) / 60:
                sh(cv, x, y, -1)
    # drying rod across the flue
    tube(cv, [(3, 23.5), (W - 4, 23.5)], 2.2, ['wood1', 'wood2', 'wood3', 'wood4', 'wood5'])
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
        # hammered: dimples in staggered rows, each a dark dot with a lit lip
        dim = ((yy % 5 == 2) & (((xx + (yy // 5) * 3) % 6) == 0))
        tone = np.where(dim, tone - 1, tone)
        lip = np.zeros_like(dim)
        lip[1:, 1:] = dim[:-1, :-1]
        tone = np.where(lip & (base > 1), tone + 1, tone)
        # light falls off toward the bottom (soot) - ordered dither on the big gradient
        t = np.clip((yy - top_y) / (bot_y - top_y), 0, 1)
        soot = (K.BAYER4[yy % 4, xx % 4] + 0.47) < (t - 0.62) * 2.0
        tone = np.where(soot, tone - 1, tone)
        K.put_idx(cv, m, np.clip(tone, 0, 4), CU)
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
            if rng.random() < 0.45:                       # verdigris weeping from the rivets
                ln = rng.randint(2, 6)
                for j in range(ln):
                    px(cv, x + 1, y + 1 + j, 'teal2' if j < ln - 2 else 'teal1')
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
            cv.px(x, bot_y + k, c if x < W - 30 or k < 1 else step(PAL[c], -1))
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
    BAMBOO = ['wood1', 'wood2', 'paper1', 'paper2', 'paper3', 'paper4']
    nodes = [3, 38, 71, 108, 141, 176, 208]
    ropes = (12, W - 14)

    def btex(s, u, i, x, y):
        k = min(range(len(nodes)), key=lambda j: abs(nodes[j] - x))
        d = x - nodes[k]
        if d == 0:
            return i - 2                                  # the node ring
        if d in (-1, 1):
            return i + 1                                  # the swelling either side
        if (x * 7 + y * 13) % 29 == 0 and u > -0.4:
            return i - 1                                  # fibre streaks
        if u > 0.5 and 80 < x < 150:
            return i - 1                                  # soot on the underside over the fire
        return i
    tube(cv, [(1.5, 19.0), (W - 2.5, 19.0)], 2.6, BAMBOO, tex=btex, refl=0.06, cap=False,
         cuts=[0.3, 0.45, 0.62, 0.8, 0.98])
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
        top = [(rx + 0.2, -1.0), (rx - 0.4, 6.0), (rx + 0.5, 12.0), (rx, 16.0)]
        rope(cv, K.smooth_path(top, 5), 1.2, ['wood1', 'paper0', 'paper1', 'paper2', 'paper3'], twist=2.2)
        for k in range(3):                               # lashing turns
            x0 = rx - 3 + k * 2
            for j in range(6):
                px(cv, x0 + j // 2, 16 + j, 'paper2' if j < 3 else 'paper1')
            px(cv, x0 + 3, 22, 'paper0')
        # the knot and a frayed tail
        px(cv, rx + 3, 16, 'paper3'); px(cv, rx + 4, 16, 'paper2'); px(cv, rx + 4, 17, 'paper1')
        for j, (dx, c) in enumerate(((5, 'paper2'), (5, 'paper1'), (6, 'paper1'), (6, 'paper0'))):
            px(cv, rx + dx, 17 + j, c)
        px(cv, rx + 7, 21, 'paper1')
    # soot gathers at the top of the pole between the ropes
    for x in range(20, W - 20):
        if x % 5 == 0 and 70 < x < 160:
            sh(cv, x, 17, -1)
    return K.finish(K.margin(cv))


# ---------------------------------------------------------------- herb bundles
def _leaf_px(cv, x, y, ang, ln, wd, ramp, lit=True):
    """A small pointed leaf with a midrib, at (x, y) pointing along ang."""
    ca, sa = math.cos(ang), math.sin(ang)
    for j in range(0, int(ln) + 1):
        u = j / max(1, ln)
        half = wd * math.sin(math.pi * min(1, u * 1.05 + 0.04)) ** 0.8
        for i in (-1, 0, 1):
            if abs(i) > half + 0.35:
                continue
            X = x + j * ca - i * sa * 0.9
            Y = y + j * sa + i * ca * 0.9
            if i == 0:
                c = ramp[1]
            elif (i < 0) == lit:
                c = ramp[3] if u < 0.7 else ramp[2]
            else:
                c = ramp[2] if u < 0.6 else ramp[1]
            px(cv, X, Y, c)
    px(cv, x + ln * ca, y + ln * sa, ramp[1])


def _herb_geometry(kind, seed, L):
    """Stems in bundle space (pivot at the string top), as lists of points,
    plus leaves / heads hung on them."""
    rng = random.Random(seed)
    stems = []
    tie = 11
    n = {'sage': 9, 'lavender': 13, 'yarrow': 8, 'chilli': 7}[kind]
    for k in range(n):
        f = (k + 0.5) / n - 0.5
        ln = L - tie - rng.randint(4, 10)
        spread = f * (9.5 if kind != 'lavender' else 7.5) + rng.uniform(-0.8, 0.8)
        pts = []
        for j in range(ln):
            t = j / max(1, ln - 1)
            pts.append((spread * (t ** 0.7) + rng.uniform(-0.15, 0.15), tie + 2 + j))
        depth = rng.random()
        stems.append(dict(pts=pts, depth=depth, f=f))
    stems.sort(key=lambda s: s['depth'])
    return stems, tie


def herb_frames(kind, seed, L, n=8):
    W = 24
    stems, tie = _herb_geometry(kind, seed, L)
    rng0 = random.Random(seed + 9)
    ph = rng0.uniform(0, 6.28)
    frames = []
    for fi in range(n):
        cv = Canvas(W, L)
        a = 2 * math.pi * fi / n + ph
        piv = (W / 2, 0.0)

        def tr(x, y, lag=0.0):
            th = math.radians(3.2) * math.sin(a - lag * 0.06) * (1 + lag * 0.012)
            dx, dy = x, y
            return piv[0] + dx * math.cos(th) - dy * math.sin(th), piv[1] + dx * math.sin(th) + dy * math.cos(th)
        # string
        for j in range(tie + 1):
            X, Y = tr(0.0, j)
            px(cv, X, Y, 'paper2' if j % 3 else 'paper1')
        rng = random.Random(seed)
        # cut stem ends sticking up above the tie
        for k in range(-3, 4):
            X, Y = tr(k * 0.8, tie - 1 - (abs(k) % 2))
            px(cv, X, Y, 'leaf1' if k % 2 else 'wood2')
        for st in stems:
            back = st['depth'] < 0.45
            pts = [tr(x, y, y) for (x, y) in st['pts']]
            if kind == 'lavender':
                stem_c = 'leaf1' if back else 'leaf2'
            elif kind == 'chilli':
                stem_c = 'wood2' if back else 'leaf1'
            else:
                stem_c = 'leaf1' if back else 'leaf2'
            stroke(cv, pts, stem_c)
            m = len(pts)
            if kind == 'sage':
                ramp = ['leaf0', 'leaf1', 'leaf2', 'leaf3'] if back else ['leaf1', 'leaf2', 'leaf3', 'paper2']
                for j in range(3, m, 5):
                    x, y = pts[j]
                    side = 1 if (j // 5) % 2 else -1
                    ang = math.pi / 2 + side * 0.75 + st['f'] * 0.5
                    _leaf_px(cv, x, y, ang, 4 + (j % 3 == 0), 1.0, ramp, lit=side < 0)
                x, y = pts[-1]
                _leaf_px(cv, x, y - 1, math.pi / 2 + st['f'], 4, 1.0, ramp)
            elif kind == 'lavender':
                ramp = ['purp0', 'purp1', 'purp2'] if back else ['purp1', 'purp2', 'purp3']
                spike = 9 + int(st['depth'] * 4)
                for j in range(m - spike, m):
                    x, y = pts[j]
                    if j % 2 == 0:
                        px(cv, x - 1, y, ramp[1]); px(cv, x + 1, y, ramp[0])
                        px(cv, x, y, ramp[2])
                    else:
                        px(cv, x, y, ramp[1])
                x, y = pts[-1]
                px(cv, x, y + 1, ramp[1])
            elif kind == 'yarrow':
                for j in range(4, m - 4, 6):
                    x, y = pts[j]
                    for k in range(3):                       # feathery leaf
                        px(cv, x - 1 - k // 2, y + k, 'leaf2' if back else 'leaf3')
                        px(cv, x + 1 + k // 2, y + k + 1, 'leaf1')
                x, y = pts[-1]
                head = [(-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (-2, -1), (2, -1),
                        (0, 2), (-1, -1), (1, -1)]
                for (dx, dy) in head:
                    c = 'gold3' if dy <= 0 and dx <= 0 else ('gold2' if dy < 2 else 'gold1')
                    if back:
                        c = step(PAL[c], -1)
                    px(cv, x + dx, y + dy + 1, c)
                px(cv, x - 1, y, 'paper3' if not back else 'gold2')
            else:   # chilli: glossy red pods hanging from the stems
                x, y = pts[-1]
                ln = 7 + int(st['depth'] * 4)
                curl = 1 if st['f'] > 0 else -1
                for j in range(ln):
                    t = j / ln
                    X = x + curl * (t ** 2) * 2.2
                    Y = y + j
                    wdt = 1.6 * (1 - t ** 1.6) + 0.5
                    for i in range(-1, 2):
                        if abs(i) > wdt:
                            continue
                        c = 'red4' if i < 0 else ('red3' if i == 0 else 'red1')
                        if back:
                            c = step(PAL[c], -1)
                        px(cv, X + i, Y, c)
                    if j == 2 and not back:
                        px(cv, X - 1, Y, 'red5')
                px(cv, x, y, 'leaf2'); px(cv, x - 1, y, 'leaf1'); px(cv, x + 1, y, 'leaf1')
        # the tie: red cotton wound three times
        for k in range(3):
            for i in range(-3, 4):
                X, Y = tr(i, tie + k)
                c = 'red4' if i < -1 else ('red3' if i < 2 else 'red1')
                if k == 1 and i == 0:
                    c = 'red2'
                px(cv, X, Y, c)
        X, Y = tr(3.6, tie + 3)
        px(cv, X, Y, 'red2'); px(cv, X + 1, Y + 1, 'red1')
        frames.append(K.finish(K.margin(cv), despeckle=False))
    return frames


for _name, _kind, _x, _L, _seed in (('herbs_drying_a', 'sage', 47, 45, 1020), ('herbs_drying_b', 'lavender', 73, 52, 1021),
                                    ('herbs_drying_c', 'yarrow', 167, 46, 1022), ('herbs_drying_d', 'chilli', 193, 51, 1023)):
    def _mk(kind=_kind, L=_L, seed=_seed):
        return herb_frames(kind, seed, L)
    PROPS[_name] = (_mk, (_x, 60), {})
