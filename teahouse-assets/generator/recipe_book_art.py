"""The ledger itself: parchment pages, the leather boards, the crest, the marbled endpapers, page-stack
edges, the cloth index tabs, specimen cards, wax seal, tape, pins, little icons and the pencil doodles
in the margins. Painted at native density by recipe_book.py."""
import math
import random

import numpy as np

import recipe_book_paint as P
import recipe_book_fonts as F

PAGE_W, PAGE_H = 268, 296
BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BOARD_W, BOARD_H = 276, 310          # one board: 7 px squares beyond the text block on 3 sides
SPINE_W = 10
TAB_W = 18                           # cloth tabs stick out of the fore-edge by this much


# ===================================================================================== paper
def paper(side, seed, ring=False, ruled=None, dog_ear=False, heavy_fox=False, clean=False):
    """One parchment page (PAGE_W x PAGE_H). side 'L' has its gutter on the right, 'R' on the left.
    ruled: (y0, y1, step) pencil guide lines for a text column. clean: a fine, even sheet (no foxing,
    stains, chain lines or tide line; only a soft tone at the margins, the gutter's shadow and a
    barely-visible grain). Returns RGBA."""
    rng = random.Random(seed)
    W, H = PAGE_W, PAGE_H
    X, Y = P.grid(W, H)
    gx = (W - X) if side == 'L' else X                     # distance from the gutter
    fx = X if side == 'L' else (W - X)                     # distance from the fore-edge
    edge_d = np.minimum(np.minimum(fx, Y), H - Y)
    if clean:
        ring = dog_ear = heavy_fox = False
        ruled = None
        import recipe_book_brush as BR
        # a painted ground: broad uneven washes laid in horizontal strokes, warmer and darker toward
        # the handled outer margins, the sheet a little paler where the lamp falls
        v = 0.70 + BR.wash_field(W, H, rng, 1.25)
        tn = P.vnoise(W, H, 16, rng, 2)
        v -= 0.075 * np.exp(-edge_d / (14.0 + 6 * tn)) + 0.03 * np.exp(-edge_d / 40.0)
    else:
        v = 0.64 + 0.06 * P.vnoise(W, H, 70, rng, 2) + 0.03 * P.vnoise(W, H, 18, rng, 2)
        # sun and fingers have aged the outer margins: an irregular toned band with a defined tide line
        tn = P.vnoise(W, H, 12, rng, 2)
        v -= 0.07 * (edge_d < 9 + 4 * tn) + 0.06 * (edge_d < 3.5 + 2 * tn) + 0.05 * np.exp(-edge_d / 30.0)
    # a lighter patch where the lamp falls (upper left of the spread)
    lx = 0.25 * W if side == 'L' else 0.1 * W
    v += 0.05 * np.exp(-(((X - lx) / 160) ** 2 + ((Y - 60) / 150) ** 2))
    if clean:
        # quantised by hand-placed clusters (a 2 px blotchy threshold), not an ordered dither
        cols = np.array(P.R('paper'), float)
        lo_, hi_ = 2, len(cols) - 1
        cl = (P.vnoise(W, H, 1.6, rng, 1) + 1) / 2
        f = np.clip(v, 0, 0.999) * (hi_ - lo_ + 1) + lo_ - 0.5
        idx = np.clip(np.floor(f + 0.5 * (cl - 0.5) + 0.5).astype(int), lo_, hi_)
        rgb = cols[idx].astype(np.uint8)
    else:
        rgb, idx = P.quant(np.clip(v, 0, 0.999), 'parch', 2, 7, dither=0.4)
    a = P.canvas(W, H)
    P.put(a, np.ones((H, W), bool), rgb)
    # the page bows up out of the gutter: deep shadow in the fold, a soft swell (dithered, it is a
    # smooth curve), then flat
    gsh = 0.42 * np.exp(-gx / 4.0) + 0.16 * np.exp(-gx / 13.0) - 0.05 * np.exp(-((gx - 26) / 10.0) ** 2)
    if clean:
        gsh = 0.3 * np.exp(-gx / 3.0) + 0.05 * np.exp(-gx / 10.0)     # the 3D page does the rest
    yy0, xx0 = np.mgrid[0:H, 0:W]
    dth = BAY[yy0 % 4, xx0 % 4] if not clean else 0.5 + 0.12 * BAY[yy0 % 4, xx0 % 4]
    steps = np.floor(gsh * 7 + dth).astype(int)
    for k in range(1, 5):
        P.shift_ramp(a, steps == k, -k)
    P.shift_ramp(a, steps <= -1, 1)
    # paper tooth: small clusters a shade off, not per-pixel noise
    tooth = P.vnoise(W, H, 1.7, rng, 1)
    tooth2 = P.vnoise(W, H, 6, rng, 1)
    P.shift_ramp(a, (tooth > (0.74 if clean else 0.62)) & (tooth2 > -0.2), -1)
    P.shift_ramp(a, (tooth < (-0.82 if clean else -0.7)) & (tooth2 < 0.3), 1)
    def step_at(m, n):
        P.shift_ramp(a, m, n)

    # paper fibres: short hairs, a shade lighter or darker than the sheet
    for _ in range(int(W * H / (1400 if clean else 260))):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        ang = rng.uniform(0, math.pi)
        ln = rng.choice((2, 2, 3, 3, 4, 5))
        pts = [(x + math.cos(ang) * t + 0.6 * math.sin(t * 1.3 + x), y + math.sin(ang) * t) for t in range(ln)]
        m = np.zeros((H, W), bool)
        for px, py in pts:
            ix, iy = int(px), int(py)
            if 0 <= ix < W and 0 <= iy < H:
                m[iy, ix] = True
        step_at(m, -1 if rng.random() < 0.55 else 1)
    # laid-paper chain lines: very faint, vertical, every ~22 px, broken by the fibre
    for cx in ([] if clean else range(rng.randint(6, 16), W, 22)):
        m = np.zeros((H, W), bool)
        col = np.array([rng.random() < 0.35 for _ in range(H)])
        m[:, cx] = col
        step_at(m, 1)
    # foxing: rust freckles in clusters, each with a faint halo
    nfox = 0 if clean else rng.randint(14, 22) + (18 if heavy_fox else 0)
    for _ in range(nfox):
        if rng.random() < 0.7:          # most near the edges
            if rng.random() < 0.5:
                y = rng.uniform(0, H)
                x = rng.uniform(0, 30) if side == 'R' and rng.random() < 0.15 else (
                    W - rng.uniform(0, 40) if side == 'R' else rng.uniform(0, 40))
            else:
                x = rng.uniform(0, W)
                y = rng.uniform(0, 30) if rng.random() < 0.5 else H - rng.uniform(0, 30)
        else:
            x, y = rng.uniform(10, W - 10), rng.uniform(10, H - 10)
        r = rng.choice((0.8, 1.0, 1.2, 1.5, 2.0, 2.6))
        core = P.ellipse(W, H, x, y, r, r * rng.uniform(0.7, 1.2), rng.uniform(0, 3))
        halo = P.ellipse(W, H, x, y, r + 2.2, r + 1.8) & ~core
        yy, xx = np.mgrid[0:H, 0:W]
        step_at(halo & ((xx + yy) % 2 == 0), -1)
        P.put(a, core, P.C('fox', rng.choice((1, 2, 2, 3))))
        if r >= 1.5:
            P.put(a, P.ellipse(W, H, x - 0.3, y - 0.3, r * 0.45, r * 0.45), P.C('fox', 0))
        # satellites
        for _ in range(rng.randint(0, 3)):
            sx, sy = x + rng.uniform(-6, 6), y + rng.uniform(-6, 6)
            if 0 <= sx < W and 0 <= sy < H:
                a[int(sy), int(sx), :3] = P.C('fox', rng.choice((2, 3)))
    # a tea ring where a cup was set down on the open book
    if ring:
        cx = rng.uniform(70, W - 50) if side == 'R' else rng.uniform(50, W - 70)
        cy = rng.uniform(H * 0.55, H - 40)
        rr = rng.uniform(19, 24)
        th = np.arctan2(Y - cy, X - cx)
        d = np.hypot(X - cx, Y - cy)
        start = rng.uniform(0, 2 * math.pi)
        arc = ((th - start) % (2 * math.pi)) < rng.uniform(4.2, 5.6)
        wob = rr + 0.8 * np.sin(th * 3 + start) + 0.5 * np.sin(th * 7)
        band = (np.abs(d - wob) < 1.0) & arc
        outer = (np.abs(d - wob - 1.2) < 0.6) & arc
        inner_wash = (d < wob - 1) & ((X.astype(int) + Y.astype(int)) % 2 == 0)
        step_at(inner_wash, -1)
        P.put(a, band, P.C('fox', 3))
        P.put(a, outer & (np.sin(th * 5 + start) > -0.2), P.C('fox', 2))
        # a drip run off the ring
        dx_ = cx + wob.max() * math.cos(start + 0.4)
        for i in range(rng.randint(5, 9)):
            yy_ = int(cy + rr * math.sin(start + 0.4) + i)
            xx_ = int(dx_ + 0.3 * i)
            if 0 <= xx_ < W and 0 <= yy_ < H:
                a[yy_, xx_, :3] = P.C('fox', 3)
    # pencil guide lines for a text column, ruled faintly and not perfectly
    if ruled:
        y0, y1, stp, x0, x1 = ruled
        for ry in range(y0, y1, stp):
            m = np.zeros((H, W), bool)
            for x in range(x0, x1):
                if rng.random() < 0.88:
                    m[ry, x] = True
            P.put(a, m & (rng.random() < 2), P.C('parch', 4))
        # the margin rule, a hair heavier
        mx = x0 - 3
        m = np.zeros((H, W), bool)
        m[y0 - 6:y1, mx] = True
        P.put(a, m, P.C('graph', 3))
    # deckle: the hand-made sheet's ragged outer edges
    alpha = np.ones((H, W), bool)
    jag = P.vnoise(W + H, 1, 3, rng, 1)[0]
    amp, base = (0.7, 0.1) if clean else (1.6, 0.6)
    for y in range(H):
        cut = int(max(0, jag[y] * amp + base))
        if side == 'L':
            alpha[y, :cut] = False
        else:
            alpha[y, W - cut:] = False
    for x in range(W):
        alpha[:int(max(0, jag[H + x % W] * amp + base)), x] = False
        alpha[H - int(max(0, jag[(x * 7) % (W + H)] * amp + base)):, x] = False
    a[~alpha] = 0
    # the outer edge darkens where it was handled
    e = P.edge_of(alpha) & ~((gx < 2))
    P.shift_ramp(a, e, -1)
    if dog_ear:
        # a folded-down outer bottom corner: the triangle shows the back of the leaf
        s = rng.randint(9, 13)
        cxp = 0 if side == 'L' else W - 1
        for i in range(s):
            for j in range(s - i):
                x = cxp + (j if side == 'L' else -j)
                y = H - 1 - i
                a[y, x] = 0
        fold = np.zeros((H, W), bool)
        for i in range(s):
            for j in range(i + 1):
                x = cxp + ((s - 1 - i + j) if side == 'L' else -(s - 1 - i + j))
                y = H - 1 - j
                if 0 <= x < W:
                    fold[y, x] = True
        P.put(a, fold, P.C('parch', 5))
        diag = np.zeros((H, W), bool)
        for i in range(s):
            x = cxp + (i if side == 'L' else -i)
            y = H - s + i
            if 0 <= x < W and 0 <= y < H:
                diag[y, x] = True
        P.put(a, diag, P.C('parch', 3))
    return a


# ===================================================================================== leather
def leather_field(W, H, rng, base=0.52):
    v = base + 0.045 * P.vnoise(W, H, 60, rng, 2) + 0.03 * P.vnoise(W, H, 14, rng, 2)
    return v


def pebble(W, H, rng, density=0.28):
    """Leather pebble grain: a network of fine creases between small raised grains, lit on their
    upper-left shoulders (small clusters, not per-pixel noise)."""
    n = P.vnoise(W, H, 1.6, rng, 1)
    n2 = P.vnoise(W, H, 7, rng, 1)
    crease = (np.abs(n) < 0.09 + 0.05 * n2) & (n2 > -0.45)
    grain_top = (n > 0.55) & ~P.shift(n > 0.55, 1, 1) & (n2 > -0.1)
    return crease, grain_top


def board_shape(W, H, r=3):
    """Board outline with softly rounded, worn corners."""
    X, Y = P.grid(W, H)
    m = np.ones((H, W), bool)
    for cx, cy in ((r, r), (W - r, r), (r, H - r), (W - r, H - r)):
        q = ((X < r) if cx == r else (X > W - r)) & ((Y < r) if cy == r else (Y > H - r))
        m &= ~(q & (np.hypot(X - cx, Y - cy) > r))
    return m


def bevel(a, m, w=2, top_lit=1, bot_dark=2):
    """Lift the board's edge: lit top/left bevel, shadowed bottom/right bevel."""
    for i in range(w):
        mm = P.erode(m, i)
        P.shift_ramp(a, P.edge_dir(mm, -1, 0) | P.edge_dir(mm, 0, -1), top_lit if i == 0 else 0)
        P.shift_ramp(a, P.edge_dir(mm, 1, 0) | P.edge_dir(mm, 0, 1), -bot_dark + i)


def groove_rect(a, x0, y0, x1, y1, gaps=0.0, rng=None, gilt=None):
    """Blind-tooled line: the groove's top-left wall in shadow, its lip catching the light."""
    H, W = a.shape[:2]
    dark = np.zeros((H, W), bool)
    light = np.zeros((H, W), bool)
    dark[y0, x0:x1 + 1] = True
    dark[y0:y1 + 1, x0] = True
    dark[y1, x0:x1 + 1] = True
    dark[y0:y1 + 1, x1] = True
    light[y0 + 1, x0 + 1:x1] = True
    light[y0 + 1:y1, x0 + 1] = True
    light[y1 + 1, x0 + 1:x1 + 2] = True
    light[y0 + 1:y1 + 2, x1 + 1] = True
    if gilt is not None:
        g = dark.copy()
        worn = P.vnoise(W, H, 6, rng, 2) > gilt
        P.put(a, g & ~worn, P.C('brass', 5))
        P.put(a, g & ~worn & (((np.arange(W)[None, :] + np.arange(H)[:, None]) % 7) == 0), P.C('brass', 6))
        P.put(a, g & worn, P.C('leath', 1))
        sh = P.shift(g, 1, 1) & ~g
        P.shift_ramp(a, sh, -2)
        return
    P.shift_ramp(a, dark, -2)
    P.shift_ramp(a, light & ~dark, 1)


def emboss(a, hmask_h, gilt_mask=None, rng=None, gilt_wear=0.15):
    """Shade an embossed relief (height field over the leather) by stepping the leather ramp."""
    gy, gx = np.gradient(hmask_h)
    s = -(gx * 0.72 + gy * 0.85)           # slope facing the upper-left light
    H, W = hmask_h.shape
    up = s > 0.35
    up2 = s > 0.9
    dn = s < -0.35
    dn2 = s < -0.9
    P.shift_ramp(a, up, 1)
    P.shift_ramp(a, up2, 1)
    P.shift_ramp(a, dn, -1)
    P.shift_ramp(a, dn2, -1)
    if gilt_mask is not None:
        worn = (P.vnoise(W, H, 5, rng, 2) > 1 - gilt_wear * 2.2) | (P.vnoise(W, H, 2, rng, 1) > 0.75)
        g = gilt_mask & ~worn
        v = np.clip(0.55 + s * 0.35, 0, 0.999)
        rgb, _ = P.quant(v, 'brass', 3, 7)
        P.put(a, g, rgb)
        # the gilt sits in the tooling: its down-right edge drops into shadow
        P.shift_ramp(a, P.shift(g, 1, 1) & ~g & gilt_mask, -1)


def kettle_crest(W, H, cx, cy, rr, rng):
    """Height field + gilt mask of the teahouse crest: a roundel holding an iron kettle with a tea leaf
    rising from its spout like steam."""
    X, Y = P.grid(W, H)
    d = np.hypot(X - cx, Y - cy)
    hgt = np.zeros((H, W))
    gilt = np.zeros((H, W), bool)
    # roundel: a raised rope-twist ring and a thin inner ring
    ring = (d > rr - 4) & (d < rr)
    th = np.arctan2(Y - cy, X - cx)
    twist = np.sin(th * 34 + (d - rr) * 1.4)
    hgt += np.where(ring, 1.6 + 0.7 * twist, 0)
    gilt |= ring & (twist > -0.1)
    inner = (d > rr - 7) & (d < rr - 5.8)
    hgt += np.where(inner, 1.0, 0)
    gilt |= inner
    # kettle body: a squat sphere (tetsubin), hobnail bumps, lid and knob, spout, bail handle
    kx, ky = cx - 3, cy + 7
    body = ((X - kx) / 17.0) ** 2 + ((Y - ky) / 13.0) ** 2 <= 1
    bh = np.sqrt(np.clip(1 - ((X - kx) / 17.0) ** 2 - ((Y - ky) / 13.0) ** 2, 0, 1)) * 5.0
    hob = np.zeros((H, W), bool)
    for row in range(3):
        for k in range(-3, 4):
            bx, by = kx + k * 4.6 + (row % 2) * 2.3, ky - 2 + row * 4.4
            if ((bx - kx) / 15.0) ** 2 + ((by - ky) / 11.0) ** 2 < 1:
                hob |= np.hypot(X - bx, Y - by) < 1.1
    hgt += np.where(body, bh + hob * 0.8, 0)
    lid = (np.abs(Y - (ky - 12.5)) < 1.6) & (np.abs(X - kx) < 9)
    knob = np.hypot(X - kx, Y - (ky - 15.5)) < 2.2
    hgt += np.where(lid, 3.2, 0) + np.where(knob, 3.6, 0)
    gilt |= knob
    # spout off the right shoulder
    sp_m, sp_a, _ = P.tube(W, H, [(kx + 13, ky - 2), (kx + 19, ky - 5), (kx + 23, ky - 10)], 2.4, 1.3)
    hgt += np.where(sp_m, 2.2 * np.sqrt(1 - sp_a ** 2), 0)
    # bail handle arching over the lid
    hb = P.bez((kx - 13, ky - 8), (kx - 12, ky - 30), (kx + 12, ky - 30), (kx + 13, ky - 8), n=80)
    hm, ha, _ = P.tube(W, H, hb, 1.3)
    hgt += np.where(hm & ~body, 1.8 * np.sqrt(1 - ha ** 2), 0)
    gilt |= hm & ~body
    # the leaf rising from the spout, curling like steam
    lb = P.bez((kx + 23, ky - 11), (kx + 30, ky - 22), (kx + 18, ky - 30), (kx + 22, ky - 40), n=90)
    leaf = np.zeros((H, W), bool)
    lh = np.zeros((H, W))
    for i, (px, py) in enumerate(lb):
        t = i / (len(lb) - 1)
        wdt = 5.2 * math.sin(math.pi * min(1, t * 1.05)) ** 0.8
        m = np.hypot(X - px, Y - py) < max(0.4, wdt)
        leaf |= m
        lh = np.maximum(lh, np.where(m, 2.4 * np.clip(1 - np.hypot(X - px, Y - py) / max(0.5, wdt), 0, None) ** 0.5, 0))
    rib = P.stroke(W, H, lb[5:-4], 1)
    hgt += lh - np.where(rib & leaf, 1.4, 0)
    gilt |= leaf
    # steam curls left of the leaf
    for k, (ox, oy) in enumerate(((-6, -28), (2, -33))):
        st = P.bez((kx + ox, ky + oy + 6), (kx + ox - 5, ky + oy), (kx + ox + 4, ky + oy - 4), (kx + ox, ky + oy - 9), n=40)
        sm, sa, _ = P.tube(W, H, st, 0.9)
        hgt += np.where(sm & ~leaf, 1.0, 0)
    # little stars in the field (the teahouse runs at night)
    for (sx, sy) in ((cx - 22, cy - 18), (cx + 26, cy + 4), (cx - 25, cy + 12)):
        star = (np.abs(X - sx) + np.abs(Y - sy) < 2.2) & ((np.abs(X - sx) < 0.6) | (np.abs(Y - sy) < 0.6))
        hgt += np.where(star, 1.2, 0)
        gilt |= star
    # the base line the kettle stands on
    base = (np.abs(Y - (ky + 15)) < 0.8) & (np.abs(X - kx) < 20)
    hgt += np.where(base, 1.0, 0)
    gilt |= base
    # the kettle's silhouette is gilt-tooled so it reads across the room
    sil = body | lid | knob | sp_m
    out = P.edge_of(sil) & ~P.edge_dir(sil, 1, 0) & ~P.edge_dir(sil, 0, 1)
    gilt |= out
    gilt |= body & (np.abs(Y - (ky - 5.5)) < 0.6)
    return hgt, gilt, body | lid | knob | sp_m | (hm & ~body)


def brass_corner(W, H, corner, rng, size=36):
    """Height field and masks for a cast brass corner piece: a plate folded over the board's corner,
    a scalloped inner edge with a raised rolled rim, a boss and three nails."""
    X, Y = P.grid(W, H)
    if corner == 'tr':
        u, v = W - X, Y
    elif corner == 'br':
        u, v = W - X, H - Y
    elif corner == 'tl':
        u, v = X, Y
    else:
        u, v = X, H - Y
    s = size
    edge = s - (u + v) + 3.2 * np.cos((u - v) * 2 * math.pi / (s * 0.62)) - 1.0
    m = (edge > 0) & (u < s + 4) & (v < s + 4)
    hgt = np.zeros((H, W))
    rim = m & (edge < 3.2)
    hgt += np.where(m, 1.2, 0) + np.where(rim, 1.0 * np.sin(np.clip(edge / 3.2, 0, 1) * math.pi), 0)
    # the fold over the board edges rolls away
    hgt -= np.where(m, np.clip(2.5 - np.minimum(u, v), 0, 2.5) * 0.8, 0)
    bx = by = s * 0.30
    boss = np.hypot(u - bx, v - by) < 4.2
    hgt += np.where(boss, 1.4 * np.sqrt(np.clip(1 - (np.hypot(u - bx, v - by) / 4.2) ** 2, 0, 1)), 0)
    ring = np.abs(np.hypot(u - bx, v - by) - 5.6) < 0.6
    hgt -= np.where(ring & m, 0.6, 0)
    nails = np.zeros((H, W), bool)
    for (nu, nv) in ((s * 0.62, 4.5), (4.5, s * 0.62), (bx, by)):
        nails |= np.hypot(u - nu, v - nv) < 1.7
    return m, hgt, nails, u, v


def paint_brass(a, m, hgt, nails, u, v, rng):
    H, W = m.shape
    n = P.normals(hgt * 1.4)
    l = np.clip(n @ P.LIGHT, 0, 1)
    hv = P.LIGHT + np.array([0, 0, 1.0])
    hv /= np.linalg.norm(hv)
    sp = np.clip(n @ hv, 0, 1) ** 18
    rgb, _ = P.quant(np.clip(0.05 + l * 0.95, 0, 0.999), 'brass', 1, 5)
    P.put(a, m, rgb)
    P.put(a, m & (sp > 0.6), P.C('brass', 6))
    P.put(a, m & (sp > 0.86), P.C('brass', 7))
    # tarnish pools in the low, untouched parts; verdigris creeps from the nails and the seams
    tn = P.vnoise(W, H, 3.5, rng, 2)
    P.shift_ramp(a, m & (tn > 0.4) & (sp < 0.3), -1)
    vd = P.vnoise(W, H, 2.2, rng, 1)
    near = P.dilate(nails, 2) | (P.dilate(~m, 1) & m)
    P.put(a, m & near & (vd > 0.35) & ~nails, P.C('verd', 1))
    P.put(a, m & near & (vd > 0.62) & ~nails, P.C('verd', 2))
    # nail heads: domed, dark slot
    P.put(a, nails, P.C('brass', 3))
    P.put(a, nails & ~P.shift(nails, 1, 1), P.C('brass', 6))
    P.put(a, nails & ~P.shift(nails, -1, -1), P.C('brass', 1))
    # scratches catching the light
    for _ in range(4):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        ys, xs = np.nonzero(m)
        if len(xs) == 0:
            break
        i = rng.randrange(len(xs))
        x, y = xs[i], ys[i]
        for t in range(rng.randint(2, 4)):
            xx, yy = x + t, y - t // 2
            if 0 <= xx < W and 0 <= yy < H and m[yy, xx] and not nails[yy, xx]:
                a[yy, xx, :3] = P.C('brass', 6)
    # cast shadow onto the leather and a dark outline on the shadowed side
    sh = P.shift(m, 1, 1) & ~m
    P.shift_ramp(a, sh, -2)
    P.shift_ramp(a, P.shift(m, 2, 2) & ~m & ~sh, -1)
    P.shift_ramp(a, P.edge_dir(m, 1, 0) | P.edge_dir(m, 0, 1), -2)


def cover_front(seed=7):
    """The closed book's top board (outside), with the spine strip on its left. Returns RGBA
    (SPINE_W + BOARD_W) x BOARD_H, hinge at x = SPINE_W."""
    rng = random.Random(seed)
    W, H = BOARD_W, BOARD_H
    a = P.canvas(W, H)
    m = board_shape(W, H)
    X, Y = P.grid(W, H)
    v = leather_field(W, H, rng)
    # a padded board: gently domed, lit from the upper left
    v += 0.10 * (1 - ((X - W * 0.42) / W) ** 2 - ((Y - H * 0.4) / H) ** 2)
    # rubbed edges and corners: lighter, toward suede
    ed = np.minimum(np.minimum(X, W - X), np.minimum(Y, H - Y))
    rub = np.exp(-ed / 5.0) * (0.5 + 0.5 * P.vnoise(W, H, 9, rng, 2))
    # a dark sweat patch where the palm rests near the fore-edge, and a faded sun patch
    v -= 0.10 * np.exp(-(((X - W * 0.82) / 40) ** 2 + ((Y - H * 0.6) / 50) ** 2))
    v -= 0.10 * np.exp(-np.minimum(np.minimum(X, W - X), np.minimum(Y, H - Y)) / 22.0)
    rgb, idx = P.quant(np.clip(v, 0, 0.999), 'leath', 2, 6, dither=0.35)
    P.put(a, m, rgb)
    dark, light = pebble(W, H, rng)
    P.shift_ramp(a, m & dark, -1)
    P.shift_ramp(a, m & light & (v > 0.52), 1)
    worn = m & (rub > 0.42)
    sv = np.clip(0.3 + 0.7 * rub + 0.15 * P.vnoise(W, H, 4, rng, 1), 0, 0.999)
    srgb, _ = P.quant(sv, 'suede', 1, 4)
    P.put(a, worn, srgb)
    # tooling: two blind fillets and a gilt frame with corner sprigs
    groove_rect(a, 9, 9, W - 10, H - 10)
    groove_rect(a, 12, 12, W - 13, H - 13)
    groove_rect(a, 20, 20, W - 21, H - 21, rng=rng, gilt=0.25)
    for (cx_, cy_, sx, sy) in ((20, 20, 1, 1), (W - 21, 20, -1, 1), (20, H - 21, 1, -1), (W - 21, H - 21, -1, -1)):
        corner_sprig(a, cx_, cy_, sx, sy, rng)
    # mid-edge lozenges on the gilt frame
    for (lx, ly) in ((W // 2, 20), (W // 2, H - 21), (20, H // 2), (W - 21, H // 2)):
        lz = (np.abs(X - lx - 0.5) + np.abs(Y - ly - 0.5) < 3.4)
        P.put(a, lz, P.C('brass', 5))
        P.put(a, lz & (X < lx) & (Y < ly), P.C('brass', 6))
        P.shift_ramp(a, P.shift(lz, 1, 1) & ~lz, -2)
    # the crest
    ccx, ccy, crr = W * 0.5, H * 0.43, 46
    hgt, gilt, iron = kettle_crest(W, H, ccx, ccy, crr, rng)
    # pressed panel inside the roundel: a shade darker, smooth (no grain)
    d = np.hypot(X - ccx, Y - ccy)
    panel = d < crr - 4
    pv = 0.45 + 0.05 * P.vnoise(W, H, 20, rng, 1)
    prgb, _ = P.quant(np.clip(pv, 0, 0.999), 'leath', 2, 4, dither=0.5)
    P.put(a, panel, prgb)
    P.shift_ramp(a, panel & (hgt > 0.6) & ~gilt, 1)
    P.shift_ramp(a, panel & (hgt > 3.2) & ~gilt, 1)
    emboss(a, hgt, gilt, rng, gilt_wear=0.16)
    # iron parts get a deeper, smoother leather tone where not gilt
    P.shift_ramp(a, iron & ~gilt & (hgt > 2.6), 1)
    # title block, gilt-tooled
    title_y = int(ccy + crr + 14)
    gilt_text(a, 'LEDGER', W // 2, title_y, rng, F.DISPLAY)
    gilt_text(a, 'OF LEAVES & BREWS', W // 2, title_y + 17, rng, F.BODY, upper=True)
    # flourish rule between
    fl = np.zeros((H, W), bool)
    fy = title_y + 13
    for x in range(W // 2 - 34, W // 2 + 35):
        fl[fy + int(round(math.sin((x - W / 2) * 0.35) * 0.6 * (abs(x - W / 2) > 6))), x] = True
    fl &= (np.abs(X - W / 2) > 3)
    P.put(a, fl, P.C('brass', 5))
    dot = np.abs(X - W / 2) + np.abs(Y - fy - 0.5) < 2
    P.put(a, dot, P.C('brass', 6))
    P.shift_ramp(a, P.shift(fl | dot, 1, 1) & ~(fl | dot), -2)
    # small rune line under the title (the teahouse's own script, blind-tooled)
    rl = np.zeros((H, W), bool)
    import pixel as PX
    rx = W // 2 - (PX.text_width('OLD TEAHOUSE')) // 2
    for ch in 'OLD TEAHOUSE':
        g = PX.RUNES.get(ch)
        if g:
            for gy, row in enumerate(g):
                for gx_, c in enumerate(row):
                    if c == '#':
                        rl[title_y + 30 + gy, rx + gx_] = True
        rx += 4
    P.shift_ramp(a, rl, -2)
    P.shift_ramp(a, P.shift(rl, 1, 1) & ~rl, 1)
    # brass corners on the fore-edge
    for corner in ('tr', 'br'):
        bm, bh, bn, u, vv = brass_corner(W, H, corner, rng)
        bm &= m
        paint_brass(a, bm, bh, bn, u, vv, rng)
    # rubbed with handling: scuffs and fine scratches (no stains)
    scuffs(a, m, rng, 26)
    bevel(a, m, 2)
    # the cloth hinge line (the joint) next to the spine
    j = np.zeros((H, W), bool)
    j[2:H - 2, 2] = True
    P.shift_ramp(a, j, -2)
    j2 = np.zeros((H, W), bool)
    j2[2:H - 2, 3] = True
    P.shift_ramp(a, j2, 1)
    a[~m] = 0
    # spine strip: rounded spine with raised bands, seen from above
    sp = spine_strip(H, rng)
    out = P.canvas(SPINE_W + W, H)
    P.paste(out, sp, 0, 0)
    P.paste(out, a, SPINE_W, 0)
    return out


def spine_strip(H, rng):
    W = SPINE_W + 1
    a = P.canvas(W, H)
    X, Y = P.grid(W, H)
    m = board_shape(W, H, 2) & (Y > 1) & (Y < H - 1)
    # round across the strip: light on the left (upper-left light), dark into the joint
    v = 0.25 + 0.55 * np.sin(np.clip(X / W, 0, 1) * math.pi * 0.9) - 0.25 * (X / W)
    v += 0.06 * P.vnoise(W, H, 12, rng, 1)
    rgb, _ = P.quant(np.clip(v, 0, 0.999), 'leath', 2, 6, dither=0.5)
    P.put(a, m, rgb)
    dark, light = pebble(W, H, rng)
    P.shift_ramp(a, m & dark, -1)
    # raised bands (the cords) across the spine
    for by in np.linspace(42, H - 42, 5):
        band = m & (np.abs(Y - by) < 2.2)
        P.shift_ramp(a, band & (Y < by), 1)
        P.shift_ramp(a, band & (Y >= by + 1), -1)
        P.shift_ramp(a, m & (np.abs(Y - by - 3) < 0.6), -2)
        P.put(a, m & (np.abs(Y - by + 3.2) < 0.5) & (X > 2) & (X < W - 3), P.C('brass', 4))
    # worn top and tail
    P.put(a, m & ((Y < 5) | (Y > H - 5)) & (P.vnoise(W, H, 3, rng, 1) > 0), P.C('suede', 2))
    a[:, -1] = 0
    return a


def corner_sprig(a, x, y, sx, sy, rng):
    """A tiny gilt tea sprig tooled into each corner of the frame."""
    H, W = a.shape[:2]
    m = np.zeros((H, W), bool)
    pts = [(x + sx * (3 + i), y + sy * (3 + i)) for i in range(9)]
    for px, py in pts:
        m[int(py), int(px)] = True
    for k, t in enumerate((3, 6)):
        bx, by = x + sx * (3 + t), y + sy * (3 + t)
        for j in range(1, 4):
            for (dx, dy) in ((sx * j, 0), (0, sy * j)):
                xx, yy = int(bx + dx), int(by + dy - sy * (j // 2))
                if 0 <= xx < W and 0 <= yy < H:
                    m[yy, xx] = True
    bud = (x + sx * 12, y + sy * 12)
    for dx in (0, sx):
        for dy in (0, sy):
            m[int(bud[1] + dy), int(bud[0] + dx)] = True
    worn = P.vnoise(W, H, 3, rng, 1) > 0.6
    P.put(a, m & ~worn, P.C('brass', 5))
    P.put(a, m & worn, P.C('leath', 1))
    P.shift_ramp(a, P.shift(m, 1, 1) & ~m, -2)


def gilt_text(a, s, cx, y, rng, font, upper=False):
    H, W = a.shape[:2]
    s = s.upper() if upper else s
    w = F.width(font, s, 2 if font is F.DISPLAY else 1)
    tmp = P.canvas(W, H)
    F.render(tmp, int(cx - w / 2), y, s, (255, 255, 255), font, 2 if font is F.DISPLAY else 1)
    m = P.alpha(tmp)
    # tooled: the impression around the letters is a step darker
    P.shift_ramp(a, P.dilate(m, 1, diag=False) & ~m, -1)
    worn = (P.vnoise(W, H, 4, rng, 2) > 0.5) & (P.vnoise(W, H, 1.5, rng, 1) > 0.2)
    X, Y = P.grid(W, H)
    top = m & ~P.shift(m, 0, 1)
    P.put(a, m & ~worn, P.C('brass', 4))
    P.put(a, m & ~worn & (top | ~P.shift(m, 1, 0)), P.C('brass', 6))
    P.put(a, m & ~worn & ~P.shift(m, 0, -1), P.C('brass', 3))
    P.put(a, m & worn, P.C('leath', 1))
    P.shift_ramp(a, P.shift(m, 1, 1) & ~m, -2)


def scuffs(a, m, rng, n):
    H, W = a.shape[:2]
    for _ in range(n):
        x, y = rng.uniform(10, W - 10), rng.uniform(10, H - 10)
        ang = rng.uniform(-0.6, 0.6) + (math.pi / 2 if rng.random() < 0.3 else 0)
        ln = rng.randint(3, 10)
        mm = np.zeros((H, W), bool)
        for t in range(ln):
            xx, yy = int(x + math.cos(ang) * t), int(y + math.sin(ang) * t + 0.4 * math.sin(t))
            if 0 <= xx < W and 0 <= yy < H:
                mm[yy, xx] = True
        mm &= m
        P.shift_ramp(a, mm, 1 if rng.random() < 0.7 else -1)
        if rng.random() < 0.5:
            P.shift_ramp(a, P.shift(mm, 0, 1) & m & ~mm, -1)


def water_ring(a, rng, cx, cy, r):
    H, W = a.shape[:2]
    X, Y = P.grid(W, H)
    d = np.hypot(X - cx, (Y - cy) * 1.05)
    th = np.arctan2(Y - cy, X - cx)
    wob = r + 0.9 * np.sin(th * 3 + 1) + 0.5 * np.sin(th * 7)
    arc = np.sin(th + 0.6) > -0.75
    ring = (np.abs(d - wob) < 0.7) & arc
    P.shift_ramp(a, ring, -1)
    P.shift_ramp(a, (np.abs(d - wob + 1.4) < 0.5) & arc & (np.sin(th * 2) > 0), 1)


def scorch(a, m, rng, cx, cy):
    H, W = a.shape[:2]
    X, Y = P.grid(W, H)
    n = P.vnoise(W, H, 4, rng, 2)
    d = np.hypot(X - cx, (Y - cy) * 1.4) + n * 4
    P.put(a, m & (d < 7), P.C('leath', 1))
    P.put(a, m & (d < 4), P.C('leath', 0))
    P.shift_ramp(a, m & (d >= 7) & (d < 10), -1)
    P.put(a, m & (np.abs(d - 7.3) < 0.5) & (n > 0.1), P.C('suede', 1))


# ===================================================================================== endpapers
def marbled(W, H, seed, scheme='stone'):
    """Stone marbled paper (the old pastedown kind): drops of muted ink that pushed each other into
    cells, each cell ringed by its own paler edge, dark veins of the vein colour between them, then
    lightly swirled with a stylus. Low contrast so the bookplate and the page stand in front of it."""
    rng = random.Random(seed)
    X, Y = P.grid(W, H)
    u, vv = X.astype(float).copy(), Y.astype(float).copy()
    for k in range(3):
        cx, cy = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(40, 90)
        d = np.hypot(u - cx, vv - cy)
        ang = 0.75 * np.exp(-(d / r) ** 2) * rng.choice((-1, 1))
        c, s_ = np.cos(ang), np.sin(ang)
        u, vv = cx + (u - cx) * c - (vv - cy) * s_, cy + (u - cx) * s_ + (vv - cy) * c
    u = u + 2.5 * P.vnoise(W, H, 14, rng, 2) * 2
    vv = vv * 1.35 + 2.0 * P.vnoise(W, H, 11, rng, 2) * 2      # drops drawn out a little by the comb
    cell = 11.0
    O = 4                                                        # margin cells: the warp reaches outside
    gw, gh = int(W / cell) + 2 * O + 2, int(H * 1.35 / cell) + 2 * O + 2
    nrng = np.random.default_rng(seed)
    jx = nrng.uniform(0.1, 0.9, (gh, gw)); jy = nrng.uniform(0.1, 0.9, (gh, gw))
    sz = nrng.uniform(0.7, 1.3, (gh, gw))                       # some drops spread further
    gx = np.floor(u / cell).astype(int) + O; gy = np.floor(vv / cell).astype(int) + O
    d1 = np.full(u.shape, 1e9); d2 = np.full(u.shape, 1e9); idx = np.zeros(u.shape, int)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cxg = np.clip(gx + ox, 0, gw - 1); cyg = np.clip(gy + oy, 0, gh - 1)
            px = (cxg - O + jx[cyg, cxg]) * cell; py = (cyg - O + jy[cyg, cxg]) * cell
            d = np.hypot(u - px, vv - py) / sz[cyg, cxg]
            k = cyg * gw + cxg
            closer = d < d1
            d2 = np.where(closer, d1, np.minimum(d2, d))
            idx = np.where(closer, k, idx)
            d1 = np.where(closer, d, d1)
    edge = d2 - d1
    inks = [('marbi', 1), ('marbi', 1), ('marbi', 2), ('rubric', 0), ('marbo', 0), ('verd', 0), ('marbi', 1), ('sepia', 3)]
    weights = np.array([5, 4, 3, 2, 1.4, 1.6, 3, 1.5]); weights = weights / weights.sum()
    pick = nrng.choice(len(inks), size=gw * gh, p=weights)[idx]
    a = P.canvas(W, H)
    for i, (ramp, j) in enumerate(inks):
        m = pick == i
        P.put(a, m, P.C(ramp, j))
        # each drop's own rim, a step paler, just inside the vein
        P.put(a, m & (edge > 1.1) & (edge < 2.0), P.C(ramp, j + 1))
    P.put(a, edge <= 1.1, P.C('sepia', 1))
    # the stylus pass: a few hair-fine pale lines dragged through the drops
    hair = (np.abs(np.sin(u / 23.0 + 0.6 * np.sin(vv / 31.0)) ) < 0.035) & (edge > 1.1)
    P.put(a, hair, P.C('marbi', 3))
    # flecks of the gold-ochre size that never quite took
    fl = (P.vnoise(W, H, 2, rng, 1) > 0.93) & (edge > 2.4)
    P.put(a, fl, P.C('marbo', 1))
    return a


def cover_inside(seed=11, side='L'):
    """The inside of a board: leather turned over the edges, the marbled pastedown, and (front board)
    the owner's bookplate. side 'L' = front board lying open on the left (spine on its right)."""
    rng = random.Random(seed)
    W, H = BOARD_W, BOARD_H
    a = P.canvas(W, H)
    m = board_shape(W, H)
    X, Y = P.grid(W, H)
    v = leather_field(W, H, rng, 0.44)
    rgb, _ = P.quant(np.clip(v, 0, 0.999), 'leath', 2, 5, dither=0.5)
    P.put(a, m, rgb)
    dark, light = pebble(W, H, rng)
    P.shift_ramp(a, m & dark, -1)
    # pastedown: inset 9 px on the outer three sides, flush to the hinge
    inset = 9
    if side == 'L':
        pd = (X > inset) & (X < W - 1) & (Y > inset) & (Y < H - inset)
    else:
        pd = (X > 0) & (X < W - inset) & (Y > inset) & (Y < H - inset)
    import recipe_book_ui as UI
    mb = UI.damask(W, H, 'indigo', 1)
    P.put(a, pd, mb[..., :3])
    # the turn-in edge: the leather's cut edge under the paper, then the paper's own edge and shadow
    P.shift_ramp(a, P.dilate(pd, 1, diag=False) & ~pd & m, -2)
    P.shift_ramp(a, P.edge_dir(pd, 0, -1) | P.edge_dir(pd, -1, 0) | P.edge_dir(pd, 1, 0), 1)
    # mitred leather corners at the turn-ins
    for (cx, cy) in ((0, 0), (0, H), (W, 0), (W, H)):
        diag = (np.abs(np.abs(X - cx) - np.abs(Y - cy)) < 0.6) & (np.hypot(X - cx, Y - cy) < inset * 1.4)
        P.shift_ramp(a, diag & m & ~pd, -1)
    if side == 'L':
        UI.bookplate(a, W // 2 - 4, int(H * 0.46))
    bevel(a, m, 1)
    a[~m] = 0
    return a


def bookplate(a, rng, cx, cy):
    """Ex libris label pasted on the front endpaper."""
    H, W = a.shape[:2]
    pw, ph = 136, 100
    x0, y0 = cx - pw // 2, cy - ph // 2
    sheet = paper_scrap(pw, ph, rng, tone=6)
    # shadow under the label
    sh = P.shift(P.alpha(sheet), 1, 2)
    big = np.zeros((H, W), bool)
    big[y0:y0 + ph, x0:x0 + pw] = sh
    P.shift_ramp(a, big, -2)
    P.paste(a, sheet, x0, y0)
    ink = P.C('sepia', 1)
    red = P.C('rubric', 2)
    # double ruled frame
    b = np.zeros((H, W), bool)
    for ins in (4, 6):
        b[y0 + ins, x0 + ins:x0 + pw - ins] = True
        b[y0 + ph - ins - 1, x0 + ins:x0 + pw - ins] = True
        b[y0 + ins:y0 + ph - ins, x0 + ins] = True
        b[y0 + ins:y0 + ph - ins, x0 + pw - ins - 1] = True
    P.put(a, b, ink)
    t = 'EX LIBRIS'
    F.render(a, cx - F.width(F.DISPLAY, t, 2) // 2, y0 + 10, t, red, F.DISPLAY, 2)
    lines = ['this ledger belongs to', 'the Tea Master of the', 'Old Teahouse', '',
             'if found, return it', 'with a pinch of hojicha']
    for i, s in enumerate(lines):
        if s:
            F.render(a, cx - F.width(F.BODY, s) // 2, y0 + 30 + i * 10, s, ink)
    # a little ornament between the lines
    for dx in (-1, 0, 1):
        a[y0 + 30 + 3 * 10 + 4, cx + dx * 2, :3] = red


def paper_scrap(w, h, rng, tone=6):
    a = P.canvas(w, h)
    X, Y = P.grid(w, h)
    v = 0.7 + 0.08 * P.vnoise(w, h, 20, rng, 2)
    v -= 0.18 * np.exp(-np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y)) / 4)
    rgb, _ = P.quant(np.clip(v, 0, 0.999), 'parch', tone - 3, tone + 1, dither=0.7)
    m = np.ones((h, w), bool)
    j = P.vnoise(w + h, 1, 2.5, rng, 1)[0]
    for x in range(w):
        if j[x] > 0.55:
            m[0, x] = False
        if j[(x + 13) % (w + h)] > 0.55:
            m[h - 1, x] = False
    for y in range(h):
        if j[(y + w) % (w + h)] > 0.55:
            m[y, 0] = False
        if j[(y * 3) % (w + h)] > 0.6:
            m[y, w - 1] = False
    P.put(a, m, rgb)
    for _ in range(w * h // 90):
        x, y = rng.randrange(w), rng.randrange(h)
        if m[y, x]:
            a[y, x, :3] = P.step_rgb(tuple(a[y, x, :3]), rng.choice((-1, 1)))
    P.shift_ramp(a, P.edge_of(m), -1)
    return a


# ===================================================================================== page stack edges
def stack_near(w, rows, rng, gilt=True):
    """The near face of a page block (seen under the bottom edge): striated sheets with worn gilt."""
    a = P.canvas(w, rows)
    X, Y = P.grid(w, rows)
    wear = P.vnoise(w, rows, 7, rng, 2)
    for y in range(rows):
        for x in range(w):
            if gilt and wear[y, x] < 0.25:
                c = P.C('brass', 4 if (y % 2 == 0) else 3)
                if (x + y * 3) % 11 == 0:
                    c = P.C('brass', 5)
            else:
                c = P.C('parch', 4 if (y % 2 == 0) else 3)
            a[y, x, :3] = c
            a[y, x, 3] = 255
    # a few sheets stick out or dip: darker sheet gaps
    for _ in range(w // 9):
        x = rng.randrange(w)
        y = rng.randrange(rows)
        ln = rng.randint(4, 14)
        a[y, x:x + ln, :3] = P.C('parch', 2)
    # grime toward the corners
    P.shift_ramp(a, (np.minimum(X, w - X) < 6) & ((X.astype(int) + Y.astype(int)) % 2 == 0), -1)
    return a


# ===================================================================================== tabs
def tab(color, icon, label, rng):
    """A cloth index tab glued round the fore-edge: linen in a colour, frayed end, the section's icon
    and its name stamped downward. Returns RGBA (TAB_W + 6) x 44; x < 6 sits on the page."""
    W, H = TAB_W + 6, 46
    a = P.canvas(W, H)
    X, Y = P.grid(W, H)
    m = (X > 0) & (Y > 1) & (Y < H - 1)
    # rounded outer corners
    m &= ~((X > W - 3) & ((Y < 4) | (Y > H - 4)) & (np.hypot(X - (W - 3), np.clip(Y, 4, H - 4) - Y) > 2.5))
    v = 0.58 + 0.10 * P.vnoise(W, H, 10, rng, 1)
    v += 0.18 * np.exp(-((X - W * 0.55) / 7) ** 2) - 0.25 * np.exp(-(W - X) / 2.0)
    v -= 0.2 * (Y / H)
    rgb, _ = P.quant(np.clip(v, 0, 0.999), color, 0, len(P.R(color)) - 1, dither=0.5)
    P.put(a, m, rgb)
    # linen weave: faint cross hatch
    weave = ((X.astype(int) % 2 == 0) & (Y.astype(int) % 3 == 0)) | ((Y.astype(int) % 2 == 1) & (X.astype(int) % 3 == 1))
    P.shift_ramp(a, m & weave & (P.vnoise(W, H, 3, rng, 1) > -0.2), -1)
    # glued part on the page: flatter and a little darker, with the glue's edge
    P.shift_ramp(a, m & (X < 6), -1)
    P.shift_ramp(a, m & (np.abs(X - 6) < 0.6), -1)
    # stitched line along the fold
    st = m & (np.abs(X - 7.5) < 0.6) & (Y.astype(int) % 3 == 0) & (Y > 3) & (Y < H - 3)
    P.put(a, st, P.C('parch', 6))
    if icon is None:                   # the back of the tab: plain cloth
        label = ''
    else:
        P.paste(a, icon, 6 + (TAB_W - icon.shape[1]) // 2 + 1, 4)
    # stamped label, reading downward
    lab = label.upper()
    tmp = P.canvas(64, 7)
    import pixel as PX
    x = 0
    for ch in lab:
        g = PX.FONT.get(ch, PX.FONT[' '])
        for gy, row in enumerate(g):
            for gx, c in enumerate(row):
                if c == '#':
                    tmp[gy + 1, x + gx] = (255, 255, 255, 255)
        x += 4
    rot = np.rot90(tmp, -1)
    lm = P.alpha(rot)
    ly0 = 18
    lx0 = 6 + (TAB_W - 7) // 2 + 1
    hh = min(H - ly0 - 2, lm.shape[0])
    sub = np.zeros((H, W), bool)
    sub[ly0:ly0 + hh, lx0:lx0 + lm.shape[1]] = lm[:hh]
    P.put(a, sub & m, P.C('parch', 7))
    P.shift_ramp(a, P.shift(sub, 1, 0) & ~sub & m, -1)
    # frayed threads at the outer edge
    for y in range(3, H - 3, 2):
        if rng.random() < 0.45:
            ln = rng.randint(1, 2)
            for k in range(ln):
                if W - 1 - k >= 0 and not m[y, min(W - 1, W - 1)]:
                    pass
            a[y, W - 1] = (*P.C(color, 1), 255) if rng.random() < 0.5 else (0, 0, 0, 0)
    P.inner_outline(a, m, 1, 0)
    return a


# ===================================================================================== cards
def specimen_card(w, h, rng, locked=False):
    """A mounted specimen card: heavier cream card with a bevelled window, corner mounts and a
    lettering strip at the bottom. Returns RGBA w x h (art window at (6,6) size (w-12) x (h-26))."""
    a = P.canvas(w, h)
    X, Y = P.grid(w, h)
    m = np.ones((h, w), bool)
    m[0, 0] = m[0, w - 1] = m[h - 1, 0] = m[h - 1, w - 1] = False
    v = 0.74 + 0.08 * P.vnoise(w, h, 18, rng, 2) - 0.12 * (Y / h)
    if locked:
        v -= 0.12
    rgb, _ = P.quant(np.clip(v, 0, 0.999), 'parch', 3, 7, dither=0.7)
    P.put(a, m, rgb)
    # window bevel
    wx0, wy0, wx1, wy1 = 6, 6, w - 7, h - 21
    win = (X > wx0) & (X < wx1) & (Y > wy0) & (Y < wy1)
    bev = (X > wx0 - 2) & (X < wx1 + 2) & (Y > wy0 - 2) & (Y < wy1 + 2) & ~win
    P.put(a, bev & ((X < wx0 + 0) | (Y < wy0 + 0)), P.C('parch', 3))
    P.put(a, bev & ((X > wx1 - 0) | (Y > wy1 - 0)), P.C('parch', 7))
    # window: a cooler, smoother backing paper
    wv = 0.62 + 0.05 * P.vnoise(w, h, 30, rng, 1)
    wrgb, _ = P.quant(np.clip(wv, 0, 0.999), 'parch', 4, 6, dither=0.6)
    P.put(a, win, wrgb)
    P.shift_ramp(a, win & ((X < wx0 + 2.2) | (Y < wy0 + 2.2)), -1)
    # inked frame line round the window
    fr = (((np.abs(X - (wx0 - 3)) < 0.5) | (np.abs(X - (wx1 + 3)) < 0.5)) & (Y > wy0 - 4) & (Y < wy1 + 4)) | \
         (((np.abs(Y - (wy0 - 3)) < 0.5) | (np.abs(Y - (wy1 + 3)) < 0.5)) & (X > wx0 - 4) & (X < wx1 + 4))
    P.put(a, fr, P.C('sepia', 4))
    # label strip ruled lines
    ly = h - 14
    P.put(a, (np.abs(Y - (ly + 10)) < 0.5) & (X > 8) & (X < w - 8), P.C('parch', 3))
    # corner mounts (photo corners) in ochre card
    for (cx, cy, sx, sy) in ((wx0 - 1, wy0 - 1, 1, 1), (wx1 + 1, wy0 - 1, -1, 1)):
        tri = (((X - cx) * sx >= -1) & ((Y - cy) * sy >= -1) & (((X - cx) * sx + (Y - cy) * sy) < 7))
        P.put(a, tri, P.C('marbo', 2))
        P.put(a, tri & ((((X - cx) * sx + (Y - cy) * sy) > 5.2)), P.C('marbo', 3))
        P.shift_ramp(a, P.shift(tri, 1, 1) & ~tri & m, -1)
    # card edge: lit top-left, shadowed bottom-right, worn
    P.shift_ramp(a, P.edge_dir(m, 1, 0) | P.edge_dir(m, 0, 1), -2)
    P.shift_ramp(a, P.edge_dir(m, -1, 0) | P.edge_dir(m, 0, -1), 1)
    for _ in range(int(w * h / 120)):
        x, y = rng.randrange(1, w - 1), rng.randrange(1, h - 1)
        if not win[y, x]:
            a[y, x, :3] = P.step_rgb(tuple(a[y, x, :3]), rng.choice((-1, 1)))
    return a, (wx0 + 1, wy0 + 1, wx1 - wx0 - 1, wy1 - wy0 - 1)


# ===================================================================================== wax seal, tape, pins
def _blur(h, k=1):
    o = h.copy()
    for _ in range(k):
        o = (o + np.roll(o, 1, 0) + np.roll(o, -1, 0) + np.roll(o, 1, 1) + np.roll(o, -1, 1)) / 5
    return o


def wax_seal(rng, d=30):
    """A blob of sealing wax pressed with the house stamp, painted by hand-placed light: the poured
    puddle with a softly lobed edge, the ridge of wax squeezed up round the stamp, the recessed field
    (shadowed under the ridge on the lamp side), the stamp's leaf and ring of dots standing up in it,
    and glossy glints."""
    W = H = d + 8
    a = P.canvas(W, H)
    Y, X = np.mgrid[0:H, 0:W].astype(float)
    X += 0.5; Y += 0.5
    cx = cy = W / 2
    th = np.arctan2(Y - cy, X - cx)
    dist = np.hypot(X - cx, Y - cy)
    rr = d / 2 + 0.9 * np.sin(th * 3 + 1.2) + 0.6 * np.sin(th * 7 + 2) + 0.35 * np.sin(th * 13)
    m = dist < rr
    C = lambda i: P.C('wax', i)
    tl = lambda mk: P.edge_dir(mk, -1, 0) | P.edge_dir(mk, 0, -1) | P.edge_dir(mk, -1, -1)
    br = lambda mk: P.edge_dir(mk, 1, 0) | P.edge_dir(mk, 0, 1) | P.edge_dir(mk, 1, 1)
    # puddle: mid wax, its rounded edge lit top-left and falling into shadow bottom-right
    P.put(a, m, C(3))
    edge2 = m & (dist > rr - 2.2)
    lit_side = (np.cos(th) * -0.7 + np.sin(th) * -0.7) > 0
    P.put(a, edge2 & lit_side, C(4))
    P.put(a, edge2 & ~lit_side, C(2))
    P.put(a, br(m), C(1))
    P.put(a, tl(m) & lit_side, C(3))
    # the squeezed-up ridge
    Rs = d / 2 - 4.5
    ridge = m & (np.abs(dist - (Rs + 1.0)) < 1.3)
    P.put(a, ridge, C(4))
    P.put(a, ridge & (dist > Rs + 1.0) & lit_side, C(5))
    P.put(a, ridge & (dist > Rs + 1.0) & ~lit_side, C(2))
    P.put(a, ridge & (dist <= Rs + 1.0) & ~lit_side, C(4))
    P.put(a, ridge & (dist <= Rs + 1.0) & lit_side, C(3))
    # recessed field: darker, shadowed under the ridge on the lamp side, lit on the far side
    field = dist < Rs - 0.2
    P.put(a, field, C(2))
    P.put(a, field & (dist > Rs - 1.6) & lit_side, C(1))
    P.put(a, field & (dist > Rs - 1.4) & ~lit_side, C(3))
    # the stamp: a tea leaf standing up in the field, its midrib and veins cut
    lb = P.bez((cx - 5.5, cy + 5.5), (cx - 4.5, cy - 3.5), (cx + 2.5, cy - 6.5), (cx + 5.5, cy - 5.5), n=48)
    leaf = np.zeros((H, W), bool)
    for i, (px, py) in enumerate(lb):
        t = i / (len(lb) - 1)
        leaf |= np.hypot(X - px, Y - py) < 0.5 + 3.0 * math.sin(math.pi * t) ** 0.8
    leaf &= field
    P.put(a, leaf, C(4))
    P.put(a, tl(leaf), C(5))
    P.put(a, br(leaf), C(1))
    rib = P.stroke(W, H, lb[6:-6], 1) & leaf
    P.put(a, rib, C(2))
    P.put(a, P.shift(rib, -1, 0) & leaf & ~rib & ~tl(leaf), C(5))
    # ring of dots round the leaf
    for k in range(14):
        ang = k * math.pi * 2 / 14 + 0.1
        px, py = int(cx + math.cos(ang) * (Rs - 2.6)), int(cy + math.sin(ang) * (Rs - 2.6))
        a[py, px, :3] = C(4); a[py, px, 3] = 255
        if px + 1 < W and py + 1 < H:
            a[py + 1, px + 1, :3] = C(1)
    # gloss: a few tight glints where the lamp catches the curves
    for (gx, gy) in ((cx - Rs * 0.72, cy - Rs * 0.78), (cx - rr.max() * 0.62, cy - 2), (cx - 2, cy - 3)):
        gx, gy = int(gx), int(gy)
        if m[gy, gx]:
            a[gy, gx, :3] = C(6)
            if m[gy, gx + 1]:
                a[gy, gx + 1, :3] = (255, 222, 200)
    return P.finish(a, 1, 0, 0)


def tape(w, h, rng, angle=0.0):
    """A strip of old paper tape, a bit translucent-looking (paler cream with a darker torn end).
    The canvas fits the rotated strip."""
    c, s = math.cos(angle), math.sin(angle)
    cw = int(math.ceil(abs(w * c) + abs(h * s))) + 4
    ch = int(math.ceil(abs(w * s) + abs(h * c))) + 4
    a = P.canvas(cw, ch)
    X, Y = P.grid(cw, ch)
    cx, cy = cw / 2, ch / 2
    u = (X - cx) * c + (Y - cy) * s
    v = -(X - cx) * s + (Y - cy) * c
    jag = P.vnoise(cw, ch, 1.5, rng, 1)
    m = (np.abs(u) < w / 2 + jag * 0.9) & (np.abs(v) < h / 2)
    val = 0.66 + 0.1 * P.vnoise(cw, ch, 6, rng, 1) - 0.12 * (np.abs(u) > w / 2 - 2)
    # the glue has gone amber along the long edges
    val -= 0.08 * (np.abs(v) > h / 2 - 1.3)
    rgb, _ = P.quant(np.clip(val, 0, 0.999), 'comb', 2, 4, dither=0.5)
    P.put(a, m, rgb)
    # paper fibres seen through the tape
    fib = m & (P.vnoise(cw, ch, 2, rng, 1) > 0.55)
    P.shift_ramp(a, fib, 1)
    P.shift_ramp(a, P.edge_dir(m, 0, 1) | P.edge_dir(m, 1, 0), -1)
    return a


def plate_mount(w, h, rng):
    """The card a specimen plate is painted on before it is tipped into the ledger: heavier, cooler
    paper than the page, a double ink rule, and corner ticks."""
    a = paper_scrap(w, h, rng, tone=6)
    m = P.alpha(a)
    Y, X = np.mgrid[0:h, 0:w]
    ink = P.C('sepia', 2)
    for ins, col in ((6, ink), (8, P.C('sepia', 3))):
        r = (((X == ins) | (X == w - 1 - ins)) & (Y >= ins) & (Y <= h - 1 - ins)) | \
            (((Y == ins) | (Y == h - 1 - ins)) & (X >= ins) & (X <= w - 1 - ins))
        # the pen skips here and there on the rough card
        r &= P.vnoise(w, h, 9, rng, 1) > -0.92
        P.put(a, r & m, col)
    # corner ticks
    for (cx, cy, sx, sy) in ((6, 6, 1, 1), (w - 7, 6, -1, 1), (6, h - 7, 1, -1), (w - 7, h - 7, -1, -1)):
        for k in range(1, 4):
            a[cy + sy * k, cx + sx * k, :3] = P.C('rubric', 1)
    # a faint ruled baseline for the caption strip
    P.put(a, (Y == h - 22) & (X > 14) & (X < w - 14) & ((X % 2) == 0), P.C('parch', 3))
    return a


def pin(rng, color='rubric'):
    a = P.canvas(7, 9)
    X, Y = P.grid(7, 9)
    head = np.hypot(X - 3.3, Y - 3.0) < 2.6
    n = P.normals(P.dome(head, 2.5))
    l = np.clip(n @ P.LIGHT, 0, 1)
    rgb, _ = P.quant(np.clip(0.1 + l * 0.9, 0, 0.999), color, 1, 5)
    P.put(a, head, rgb)
    a[1, 2, :3] = P.C(color, 5)
    a[6, 4, :3] = P.C('graph', 1)
    a[6, 4, 3] = 255
    a[7, 5, :3] = P.C('graph', 0)
    a[7, 5, 3] = 255
    return P.finish(a, 1, 1, 0)


# ===================================================================================== icons (inked)
def icon(name, rng, ramp='sepia', size=11):
    """Small inked icons: section marks and recipe glyphs."""
    S = size
    a = P.canvas(S + 2, S + 2)
    X, Y = P.grid(S + 2, S + 2)
    m = np.zeros((S + 2, S + 2), bool)
    fill = np.zeros_like(m)
    c = S / 2 + 1
    if name == 'leaf':
        lb = P.bez((2, S - 1), (3, 3), (8, 1), (S, 1), n=40)
        for i, (px, py) in enumerate(lb):
            t = i / 39
            fill |= np.hypot(X - px, Y - py) < 0.5 + 3.0 * math.sin(math.pi * t) ** 0.8
        m = P.edge_of(fill)
        m |= P.stroke(S + 2, S + 2, lb[:-6], 1)
    elif name == 'blossom':
        for k in range(5):
            ang = k * 2 * math.pi / 5 - math.pi / 2
            fill |= np.hypot(X - c - math.cos(ang) * 3.0, Y - c - math.sin(ang) * 3.0) < 2.3
        m = P.edge_of(fill)
        m |= np.hypot(X - c, Y - c) < 1.2
    elif name == 'root':
        fill |= P.ellipse(S + 2, S + 2, c, 3.5, 3.2, 2.2)
        m = P.edge_of(fill)
        for path in (((c, 5), (c - 1, 8), (c - 3, S)), ((c, 5), (c + 1, 8), (c + 1, S + 1)), ((c + 1, 6), (c + 4, 9), (c + 4, S))):
            m |= P.stroke(S + 2, S + 2, P.bez(*path, n=20), 1)
    elif name == 'cup':
        fill |= (Y > 4) & (Y < S) & (np.abs(X - c) < 4.5 - (Y - 4) * 0.12)
        m = P.edge_of(fill)
        m |= (np.abs(np.hypot(X - c - 5.5, Y - 7) - 2) < 0.6) & (X > c + 4.5)
        for sx in (-1.5, 1.5):
            m |= P.stroke(S + 2, S + 2, [(c + sx, 3), (c + sx - 1, 2), (c + sx, 1), (c + sx - 1, 0)], 1)
    elif name == 'quill':
        q = P.bez((2, S), (4, 6), (8, 3), (S, 1), n=40)
        for i, (px, py) in enumerate(q):
            t = i / 39
            fill |= np.hypot(X - px, Y - py) < 0.4 + 2.4 * math.sin(math.pi * min(1, t * 1.2)) ** 1.3 * (t > 0.2)
        m = P.edge_of(fill) | P.stroke(S + 2, S + 2, q, 1)
    elif name == 'clock':
        d = np.hypot(X - c, Y - c)
        m = np.abs(d - 4.6) < 0.55
        m |= P.stroke(S + 2, S + 2, [(c, c), (c, c - 3)], 1) | P.stroke(S + 2, S + 2, [(c, c), (c + 2, c + 1)], 1)
        fill = d < 4.6
    elif name == 'thermo':
        fill |= (np.abs(X - c) < 1.6) & (Y > 1) & (Y < S - 2)
        fill |= np.hypot(X - c, Y - (S - 2)) < 2.6
        m = P.edge_of(fill)
        for k in range(3):
            m[3 + k * 2, int(c) + 2] = True
    elif name == 'kettle':
        fill |= P.ellipse(S + 2, S + 2, c - 1, c + 1.5, 4.5, 3.6)
        m = P.edge_of(fill)
        m |= P.stroke(S + 2, S + 2, P.bez((c - 5, c - 1), (c - 4, 0), (c + 2, 0), (c + 3, c - 1), n=20), 1)
        m |= P.stroke(S + 2, S + 2, [(c + 3, c + 1), (c + 6, c - 2)], 1)
    elif name == 'flame':
        fb = P.bez((c, S), (c - 6, 6), (c + 1, 4), (c, 1), n=30)
        for i, (px, py) in enumerate(fb):
            fill |= np.hypot(X - px - 0.5, Y - py) < 0.6 + 2.8 * (1 - i / 29) ** 0.7
        m = P.edge_of(fill)
    elif name == 'moon':
        d1 = np.hypot(X - c, Y - c) < 4.6
        d2 = np.hypot(X - c - 2.4, Y - c + 1.4) < 3.8
        fill = d1 & ~d2
        m = P.edge_of(fill)
    elif name == 'sun':
        d = np.hypot(X - c, Y - c)
        fill = d < 2.6
        m = P.edge_of(fill)
        th = np.arctan2(Y - c, X - c)
        m |= (d > 3.6) & (d < 5.6) & (np.abs(np.sin(th * 4)) < 0.3)
    elif name == 'stone':
        fill = P.poly(S + 2, S + 2, [(1, S), (4, 4), (6, 6), (8, 2), (S + 1, S)])
        m = P.edge_of(fill)
    elif name == 'drop':
        d = np.hypot(X - c, Y - c - 2)
        fill = (d < 3.6) | ((Y < c + 2) & (np.abs(X - c) < (Y - 1) * 0.55) & (Y > 1))
        m = P.edge_of(fill)
    elif name == 'arrow':
        m = P.stroke(S + 2, S + 2, [(1, c), (S, c)], 1)
        m |= P.stroke(S + 2, S + 2, [(S - 3, c - 3), (S, c), (S - 3, c + 3)], 1)
    elif name == 'plus':
        m = (np.abs(X - c) < 0.6) & (np.abs(Y - c) < 3.6) | (np.abs(Y - c) < 0.6) & (np.abs(X - c) < 3.6)
    elif name == 'mortar':
        fill = (Y > c - 1) & (Y < S) & (np.hypot(X - c, Y - (c - 1)) < 5)
        m = P.edge_of(fill)
        m |= P.stroke(S + 2, S + 2, [(c + 1, c), (c + 5, 1)], 1)
    yy, xx = np.mgrid[0:S + 2, 0:S + 2]
    P.put(a, fill & ~m & ((xx + yy) % 2 == 0), P.C(ramp, 4))
    P.put(a, m, P.C(ramp, 1))
    return a


def tab_icon(name, rng):
    """Tab icons in cream thread on the cloth."""
    ic = icon(name, rng, 'parch', 11)
    m = P.alpha(ic)
    out = P.canvas(*ic.shape[1::-1])
    hard = (ic[..., 0] == P.C('parch', 1)[0]) & m
    P.put(out, hard, P.C('parch', 7))
    P.put(out, m & ~hard, P.C('parch', 5))
    return out


# ===================================================================================== ribbon
def ribbon_tex(rng, w=6, h=90):
    """Silk ribbon bookmark (drawn along a swinging rope by the page): columns light to dark, with a
    woven sheen; the tail is cut in a fishtail."""
    a = P.canvas(w, h)
    cols = [P.C('rubric', 1), P.C('rubric', 3), P.C('rubric', 4), P.C('rubric', 3), P.C('rubric', 2), P.C('rubric', 1)]
    for y in range(h):
        for x in range(w):
            c = cols[x]
            if (y + x) % 5 == 0 and 1 <= x <= 3:
                c = P.C('rubric', 5) if x == 2 else P.C('rubric', 4)
            a[y, x, :3] = c
            a[y, x, 3] = 255
    # fishtail
    for y in range(h - 5, h):
        k = y - (h - 5)
        for x in range(w):
            if abs(x - (w - 1) / 2) < k * 0.6:
                a[y, x] = 0
    # frayed threads at the tips
    a[h - 1, 0, :3] = P.C('rubric', 2)
    a[h - 1, w - 1, :3] = P.C('rubric', 2)
    return a


# ===================================================================================== pencil doodles
def doodle(name, rng):
    """Margin doodles in pencil (graphite) with a touch of ink: little sketches by the tea master."""
    W, H = 56, 44
    a = P.canvas(W, H)
    g1, g2 = P.C('graph', 1), P.C('graph', 2)
    ink = P.C('sepia', 2)

    def path(pts, c, jitter=0.25, width=1):
        pts = P.resample(pts, 0.6)
        pts = pts + np.array([[rng.uniform(-jitter, jitter), rng.uniform(-jitter, jitter)] for _ in pts])
        P.polyline_px(a, pts, c)

    if name == 'hedgehog_stove':
        # the stove's mouth with a sleepy hedgehog curled in the embers
        path([(6, 40), (6, 20)], g1)
        path([(50, 40), (50, 20)], g1)
        path(P.bez((6, 20), (8, 4), (48, 4), (50, 20), n=30), g1)
        path(P.bez((12, 40), (12, 18), (44, 18), (44, 40), n=30), g2)
        for x in range(4, 53, 3):
            a[41, x, :3] = g1
            a[41, x, 3] = 255
        # bricks
        for (x0, y0) in ((8, 26), (46, 30), (8, 34), (46, 22)):
            path([(x0 - 2, y0), (x0 + 2, y0)], g2)
        # hedgehog: spiky dome, little snout, closed eye
        hb = P.bez((17, 38), (17, 26), (37, 24), (39, 36), n=30)
        path(hb, ink)
        for i in range(0, 30, 3):
            px, py = hb[i]
            ang = math.atan2(py - 34, px - 28)
            path([(px, py), (px + math.cos(ang) * 2.5, py + math.sin(ang) * 2.5)], ink, 0.1)
        path([(39, 36), (42, 37), (40, 38), (17, 38)], ink, 0.1)
        a[34, 36, :3] = ink
        a[34, 35, :3] = ink
        # zzz and a curl of smoke
        for k, (x0, y0) in enumerate(((40, 18), (44, 13), (47, 9))):
            s = 2 + k // 2
            path([(x0, y0), (x0 + s, y0), (x0, y0 + s), (x0 + s, y0 + s)], g1, 0.05)
        for x0 in (22, 30):
            path([(x0, 33), (x0 - 1, 31), (x0 + 1, 29)], P.C('rubric', 3), 0.1)
    elif name == 'steam':
        for k, x0 in enumerate((18, 26, 34)):
            pts = [(x0 + 3 * math.sin(t * 0.5 + k), 40 - t * 1.2) for t in range(26)]
            path(pts, g1 if k != 1 else g2, 0.2)
        path(P.bez((10, 42), (14, 36), (40, 36), (46, 42), n=20), ink)
    elif name == 'moth':
        path(P.bez((28, 14), (14, 2), (6, 18), (26, 22), n=24), g1)
        path(P.bez((30, 14), (44, 2), (50, 18), (30, 22), n=24), g1)
        path(P.bez((26, 22), (16, 30), (22, 34), (28, 24), n=16), g2)
        path(P.bez((30, 22), (40, 30), (34, 34), (28, 24), n=16), g2)
        path([(28, 12), (28, 28)], ink)
        path([(28, 12), (25, 7)], g1)
        path([(28, 12), (31, 7)], g1)
        for (x, y) in ((18, 14), (38, 14)):
            a[y, x, :3] = ink
            a[y, x, 3] = 255
    elif name == 'leaf_study':
        lb = P.bez((8, 40), (12, 18), (34, 8), (50, 6), n=40)
        for i, (px, py) in enumerate(lb):
            t = i / 39
            wdt = 7 * math.sin(math.pi * t) ** 0.8
            nx, ny = -(lb[min(39, i + 1)][1] - lb[max(0, i - 1)][1]), lb[min(39, i + 1)][0] - lb[max(0, i - 1)][0]
            nl = math.hypot(nx, ny) or 1
            for sgn in (1, -1):
                x, y = int(px + sgn * nx / nl * wdt), int(py + sgn * ny / nl * wdt)
                if 0 <= x < W and 0 <= y < H:
                    a[y, x, :3] = g1
                    a[y, x, 3] = 255
        path(lb, g2, 0.1)
        for t in (0.25, 0.45, 0.65):
            i = int(t * 39)
            px, py = lb[i]
            path([(px, py), (px + 5, py - 6)], g2, 0.1)
            path([(px, py), (px - 3, py + 5)], g2, 0.1)
        # measuring arrow
        path([(4, 30), (4, 6)], ink, 0.05)
        a[6, 3, :3] = ink
        a[6, 5, :3] = ink
        a[29, 3, :3] = ink
        a[29, 5, :3] = ink
    elif name == 'kettle':
        path(P.bez((12, 34), (6, 18), (44, 14), (40, 34), n=30), g1)
        path([(12, 34), (40, 34)], g1)
        path(P.bez((14, 22), (14, 6), (38, 6), (38, 22), n=30), g2)
        path(P.bez((40, 26), (48, 22), (50, 18), (52, 14), n=10), g1)
        for k in range(5):
            x = 16 + k * 5
            a[27, x, :3] = g2
            a[27, x, 3] = 255
            a[30, x + 2, :3] = g2
            a[30, x + 2, 3] = 255
        path([(10, 38), (44, 38)], ink, 0.05)
    elif name == 'cat':
        path(P.bez((10, 40), (6, 22), (20, 16), (30, 18), n=30), g1)
        path(P.bez((30, 18), (44, 20), (48, 32), (42, 40), n=30), g1)
        path([(10, 40), (42, 40)], g1)
        path([(18, 18), (16, 11), (22, 16)], ink, 0.05)
        path([(26, 16), (30, 10), (31, 17)], ink, 0.05)
        path(P.bez((42, 40), (52, 38), (52, 30), (46, 30), n=12), g2)
        a[22, 20, :3] = ink
        a[22, 26, :3] = ink
    a[..., 3] = np.where(a[..., :3].sum(axis=2) > 0, 255, 0).astype(np.uint8)
    return a


# ===================================================================================== cursor
def cursor(rng):
    """The pointer: a small brass-tipped tea scoop... no, the brewer's own finger would hide the art, so
    a tiny ink nib (dip pen) whose point is the hot spot at (0, 0)."""
    W, H = 13, 17
    a = P.canvas(W, H)
    X, Y = P.grid(W, H)
    # nib: brass, pointing up-left
    nib = P.poly(W, H, [(0.5, 0.5), (6.5, 4.0), (5.0, 5.0), (4.0, 6.5)])
    hold = P.poly(W, H, [(5.0, 4.6), (12.5, 12.0), (11.0, 13.5), (4.6, 5.0)])
    sh = P.poly(W, H, [(4.6, 5.0), (11.0, 13.5), (10, 15), (3.2, 6.2)])
    P.put(a, hold, P.C('roast', 3))
    P.put(a, sh, P.C('roast', 2))
    P.put(a, hold & (np.abs((X - Y) - 0.5) < 0.8), P.C('roast', 5))
    P.put(a, nib, P.C('brass', 4))
    P.put(a, nib & (X - Y > 1), P.C('brass', 6))
    P.put(a, P.stroke(W, H, [(1, 1), (4, 4)], 1), P.C('sepia', 1))
    return AP_selout(a)


def AP_selout(a):
    import ash_palette as AP
    out = AP.selout(a, 2, 1)
    # keep the outline crisp dark (it is a cursor on busy art)
    return out
