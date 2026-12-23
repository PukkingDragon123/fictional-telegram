"""Hand-made parts of the tea master's ledger as a physical object: the painted mount, the specimen
card stock, the ruled thumbnail frames, the cloth tabs, the edges of boards and page block (for the 3D
book), the brass clasp, paper pop-ups and the desk the book lies on.

All painted at native density with the brush helpers (recipe_book_brush): uneven washes, hand-ruled
ink lines that wobble and cross at the corners, clusters instead of gradients.
"""
import math
import random
import zlib

import numpy as np

import recipe_book_paint as P
import recipe_book_brush as BR

PAPER = 'paper'


def _g(w, h):
    Y, X = np.mgrid[0:h, 0:w]
    return X + 0.5, Y + 0.5


def stock(w, h, rng, base=0.66, lo=3, hi=8, ramp=PAPER, strength=1.0, edge=0.06):
    """A painted sheet of card: uneven wash, a little darker where it was handled, hand-placed
    clusters for the tone steps."""
    X, Y = _g(w, h)
    v = base + BR.wash_field(w, h, rng, strength)
    ed = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y))
    v -= edge * np.exp(-ed / 6.0)
    cols = np.array(P.R(ramp), float)
    cl = (P.vnoise(w, h, 1.5, rng, 1) + 1) / 2
    f = np.clip(v, 0, 0.999) * (hi - lo + 1) + lo - 0.5
    idx = np.clip(np.floor(f + 0.55 * (cl - 0.5) + 0.5).astype(int), lo, hi)
    a = P.canvas(w, h)
    a[..., :3] = cols[idx].astype(np.uint8)
    a[..., 3] = 255
    # tooth: a few small clusters a shade off
    t = P.vnoise(w, h, 1.6, rng, 1)
    P.shift_ramp(a, t > 0.78, -1)
    return a


INK = P.C('sepia', 2)
HAIR = P.C('sepia', 4)


def ruled(a, p0, p1, rng, col=INK, w0=1.6, w1=1.0, over=(0.5, 3.5), wob=0.6, bow=0.7):
    """One line ruled by hand with a dip pen, pixel by pixel: it starts a little before p0 (or a pixel
    short of it) with a small blot where the nib landed, runs a little past p1, bows gently off the
    straight-edge and steps where it does (one pixel wide, no doubled runs), swells for a stretch where
    the hand pressed (w0 > 1.3), pales as the ink runs out, and lifts off broken at the end."""
    H, W = a.shape[:2]
    (x0, y0), (x1, y1) = p0, p1
    horiz = abs(x1 - x0) >= abs(y1 - y0)
    if not horiz:                              # rule it along y: transpose, draw, transpose back
        t = np.ascontiguousarray(a.transpose(1, 0, 2))
        ruled(t, (y0, x0), (y1, x1), rng, col, w0, w1, over, wob, bow)
        a[:] = t.transpose(1, 0, 2)
        return
    sgn = 1 if x1 >= x0 else -1
    a0 = rng.uniform(*over) if rng.random() > 0.2 else -rng.uniform(0, 1.2)
    a1 = rng.uniform(*over)
    xs = np.arange(x0 - sgn * a0, x1 + sgn * a1, sgn * 1.0)
    n = len(xs)
    if n < 2:
        return
    u = np.linspace(0, 1, n)
    b = rng.uniform(-bow, bow)
    ph = rng.uniform(0, 6.3)
    yv = y0 + (y1 - y0) * u + b * np.sin(math.pi * u) + wob * 0.6 * np.sin(u * n / 40.0 + ph)
    col = np.array(col, float)
    paper = np.array((226, 210, 172), float)
    swell_at, swell_len = rng.uniform(0.15, 0.7), rng.uniform(0.08, 0.2)
    for k in range(n):
        x, y = int(math.floor(xs[k])), int(round(yv[k] - 0.5))
        if not (0 <= x < W and 0 <= y < H):
            continue
        uk = u[k]
        if uk > 0.94 and rng.random() < (uk - 0.94) * 10:
            continue                           # the pen lifting off
        dry = min(1.0, max(0.0, (uk - 0.55) / 0.45))
        c = col * (1 - 0.32 * dry) + paper * 0.32 * dry
        a[y, x, :3] = c.astype(np.uint8)
        a[y, x, 3] = 255
        heavy = k < 2 + (w0 > 1.5) or (w0 > 1.3 and abs(uk - swell_at) < swell_len / 2)
        if heavy:
            yy = y + (1 if (yv[k] - 0.5 - y) >= 0 else -1)
            if 0 <= yy < H:
                cc = c if k < 2 else c * 0.55 + paper * 0.45
                a[yy, x, :3] = cc.astype(np.uint8)
                a[yy, x, 3] = 255


def ruled_frame(a, x0, y0, x1, y1, rng, col=INK, w0=1.6, w1=1.0, over=(0.5, 3.5), wob=0.6, bow=0.7):
    """A box ruled side by side, each stroke in its own direction, crossing at the corners."""
    sides = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    rng.shuffle(sides)
    for p, q in sides:
        if rng.random() < 0.5:
            p, q = q, p
        ruled(a, p, q, rng, col, w0, w1, over, wob, bow)


def deckle(w, h, rng, x0, y0, x1, y1, torn=(False, False, True, True)):
    """The silhouette of a sheet with deckled edges (the soft, fibrous edge of hand-made paper) on the
    sides flagged False and torn ones (a ragged tear, bitten deeper) on the sides flagged True;
    order: top, left, bottom, right. Returns (mask, fibre fringe mask)."""
    X, Y = _g(w, h)
    m = (X > x0) & (X < x1) & (Y > y0) & (Y < y1)
    n1 = P.vnoise(w, h, 1.3, rng, 1)
    n2 = P.vnoise(w, h, 3.2, rng, 1)
    d = np.stack([Y - y0, X - x0, y1 - Y, x1 - X])        # distance in from each side
    bite = np.zeros((h, w), bool)
    for k in range(4):
        depth = (1.2 + 1.4 * (n2 + 1) / 2) if torn[k] else (0.6 + 0.9 * (n1 + 1) / 2)
        bite |= d[k] < depth * ((n1 > -0.2) if not torn[k] else 1)
    m &= ~bite
    # rounded, softened corners
    for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        m &= np.hypot(X - cx, Y - cy) > 1.6 + 0.8 * rng.random()
    fringe = m & ~P.erode(m, 1)
    return m, fringe


def photo_corner(a, x, y, sx, sy, rng, leg=10, col=None):
    """A paper photo-corner glued over a corner of a card: a small triangle of darker stock, its
    diagonal edge ruled in ink by hand, a hint of its fold. (x, y) = the corner; sx, sy point inward."""
    H, W = a.shape[:2]
    X, Y = _g(W, H)
    u, v = (X - x) * sx, (Y - y) * sy
    L = leg + rng.uniform(-1, 1)
    m = (u > -1.6) & (v > -1.6) & (u + v < L)
    col = col or P.C('parch', 4)
    P.put(a, m, col)
    P.put(a, m & ((u < -0.4) | (v < -0.4)), P.C('parch', 3))          # where it wraps behind the card
    P.put(a, m & (u + v > L - 3) & (P.vnoise(W, H, 1.4, rng, 1) > 0.3), P.C('parch', 5))
    e = m & ~P.erode(m, 1)
    P.put(a, e & (u + v > L - 2.2), P.C('sepia', 3))
    P.put(a, e & ((u < -0.9) | (v < -0.9)), P.C('sepia', 3))
    # its shadow on the card along the diagonal
    sh = (u + v >= L) & (u + v < L + 1.2) & (u > -1) & (v > -1) & (a[..., 3] > 0)
    P.shift_ramp(a, sh, -1)


def shadow_of(m, rng, d=2):
    """A cast shadow as hand-placed clusters: the silhouette moved away from the lamp, its outer edge
    broken into clumps (no soft falloff). Returns (core mask, fringe mask)."""
    h, w = m.shape
    core = P.shift(m, d, d) & ~m
    fr = (P.shift(m, d + 1, d + 1) | P.shift(m, d, d + 1) | P.shift(m, d + 1, d)) & ~m & ~core
    fr &= P.vnoise(w, h, 1.6, rng, 1) > -0.15
    return core, fr


def plate_frame(w=176, h=192):
    """The specimen plate's mount: a card cut by hand (deckled top and left, torn along the bottom),
    a pen-ruled double rule whose strokes bow and cross at the corners, a ruled caption line, photo
    corners holding it to the page, and its shadow on the page as clusters (the PNG is 3 px larger
    to the right and below for it)."""
    rng = random.Random(5)
    W, H = w + 3, h + 3
    card = stock(W, H, rng, base=0.7, lo=4, hi=8)
    m, fringe = deckle(W, H, rng, 0, 0, w, h, torn=(False, False, True, False))
    a = P.canvas(W, H)
    a[m] = card[m]
    P.shift_ramp(a, fringe, 1)
    ruled_frame(a, 5.5, 5.5, w - 6.5, h - 6.5, rng, INK, w0=2.0, w1=1.2, over=(1, 4), wob=0.55, bow=0.8)
    ruled_frame(a, 8.5, 8.5, w - 9.5, h - 9.5, rng, HAIR, w0=1.2, w1=0.9, over=(0.3, 2), wob=0.45, bow=0.6)
    ruled(a, (15, h - 24.5), (w - 15, h - 24.5), rng, HAIR, 1.1, 0.85, (0, 2), 0.5, 0.6)
    for (x, y, sx, sy) in ((0, 0, 1, 1), (w, 0, -1, 1), (0, h, 1, -1), (w, h, -1, -1)):
        photo_corner(a, x, y, sx, sy, rng, leg=rng.uniform(11, 14))
    al = a[..., 3] > 0
    core, fr = shadow_of(al, rng, 2)
    a[core, :3] = (92, 62, 50)
    a[core, 3] = 72
    a[fr, :3] = (92, 62, 50)
    a[fr, 3] = 40
    return a


CARD_W, CARD_H = 98, 106
CARD_M = 4                                   # the face is drawn with this margin round the card
WIN = (7, 7, 84, 78)


def card(locked=False):
    """The specimen card: hand-made card stock with deckled top and left edges and a torn bottom and
    right, the window ruled in ink by hand (strokes bow and run past the corners), a ruled caption
    line, paper photo-corners holding three of its corners (the fourth has come unstuck; the page
    curls it). The PNG has a CARD_M margin round the card. Returns (rgba, window in PNG coords)."""
    rng = random.Random(23 if not locked else 29)
    w, h, M = CARD_W, CARD_H, CARD_M
    W, H = w + 2 * M, h + 2 * M
    st = stock(W, H, rng, base=0.74, lo=4, hi=8, edge=0.08)
    m, fringe = deckle(W, H, rng, M, M, M + w, M + h, torn=(False, False, True, True))
    a = P.canvas(W, H)
    a[m] = st[m]
    P.shift_ramp(a, fringe, 1)
    wx, wy, ww, wh = WIN
    wx, wy = wx + M, wy + M
    X, Y = _g(W, H)
    win = (X > wx) & (X < wx + ww) & (Y > wy) & (Y < wy + wh)
    P.shift_ramp(a, win, -1)                 # the window is washed a shade warmer than the card
    ruled_frame(a, wx - 1.5, wy - 1.5, wx + ww + 0.5, wy + wh + 0.5, rng, HAIR if locked else INK,
                w0=1.6, w1=1.05, over=(0.5, 3), wob=0.55, bow=0.7)
    ruled(a, (M + 12, M + h - 19.5), (M + w - 12, M + h - 19.5), rng, HAIR, 1.0, 0.8, (0, 2), 0.45, 0.5)
    for (x, y, sx, sy) in ((M, M, 1, 1), (M + w, M, -1, 1), (M, M + h, 1, -1)):
        photo_corner(a, x, y, sx, sy, rng, leg=rng.uniform(8, 10))
    return a, (wx, wy, ww, wh)


def window_bg(card_rgba, win=None):
    """The colour the window was washed with (for the locked stamps)."""
    wx, wy, ww, wh = win or (WIN[0] + CARD_M, WIN[1] + CARD_M, WIN[2], WIN[3])
    sub = card_rgba[wy + 4:wy + wh - 4, wx + 4:wx + ww - 4, :3].reshape(-1, 3)
    vals, cnt = np.unique(sub, axis=0, return_counts=True)
    return tuple(int(v) for v in vals[cnt.argmax()])


def thumb_frame(rng=None):
    """34 x 34: a small box ruled by hand round a 30 x 30 window (window at 2, 2): the strokes bow,
    taper and cross at the corners."""
    rng = rng or random.Random(31)
    a = stock(34, 34, rng, base=0.66, lo=4, hi=7, edge=0.0)
    a[..., 3] = 0
    X, Y = _g(34, 34)
    win = (X > 2) & (X < 32) & (Y > 2) & (Y < 32)
    a[win, 3] = 255
    ruled_frame(a, 1.5, 1.5, 32.5, 32.5, rng, P.C('sepia', 2), w0=1.5, w1=1.0, over=(0.3, 1.5), wob=0.4, bow=0.5)
    return a


# ===================================================================================== cloth tabs
def tab(ramp, icon_mask=None):
    """A cloth tongue glued round the fore-edge (x < 6 lies on the page, the fold at x = 6, the rest
    stands off the edge): woven cloth with a soft weave, the crease of the fold lit on its upper lip, a
    darker underside showing its thickness along the bottom, a rounded tip catching the lamp, a stitched
    glue line; the section's emblem embroidered in cream."""
    TW = 18
    W, H = TW + 6, 46
    rng = random.Random(zlib.crc32(ramp.encode()) % 997)
    X, Y = _g(W, H)
    a = P.canvas(W, H)
    cols = P.R(ramp)
    n = len(cols)
    m = (X > 0) & (Y > 0.5) & (Y < H - 1.5)
    tip = (X > W - 4) & ((Y < 3.5) | (Y > H - 5.5))
    for cy in (3.5, H - 5.5):
        m &= ~(tip & (np.hypot(X - (W - 4), Y - cy) > 3.5) & (np.abs(Y - cy) > 0) & ((Y - cy) * (1 if cy > 10 else -1) > 0))
    # cloth value: lit toward the lamp (upper left), a roll across the tongue, weave texture
    v = 0.55 - 0.18 * (Y / H) + 0.1 * np.exp(-((X - 9.5) / 2.2) ** 2) - 0.12 * np.clip((X - (W - 5)) / 4, 0, 1)
    weave = ((np.floor(X) + np.floor(Y)) % 2) * 0.06 + 0.05 * P.vnoise(W, H, 2.2, rng, 1)
    v = v + weave
    v -= 0.22 * (X < 6)                      # the flap glued on the page, in the shadow of the fold
    lo, hi = 0, min(n - 1, 4)
    rgb, _ = P.quant(np.clip(v, 0, 0.999), ramp, lo, hi, dither=0.0)
    P.put(a, m, rgb)
    # thickness: the cloth's underside shows along the bottom edge
    P.put(a, m & (Y > H - 3.5) & (X >= 6), tuple(cols[0]))
    # the crease at the fore-edge: a lit lip then a dark fold
    P.put(a, m & (np.abs(X - 6.5) < 0.5), tuple(cols[0]))
    P.put(a, m & (np.abs(X - 7.5) < 0.5) & (Y < H - 4), tuple(cols[min(n - 1, 4)]))
    # stitching along the glue line on the page
    st = m & (np.abs(X - 3.5) < 0.6) & (np.floor(Y) % 4 == 1) & (Y > 3) & (Y < H - 4)
    P.put(a, st, P.C('parch', 6))
    if icon_mask is not None:
        S = icon_mask.shape[0]
        ox, oy = 7 + (TW - S) // 2, (H - S) // 2 - 1
        sub = np.zeros((H, W), bool)
        sub[oy:oy + S, ox:ox + S] = icon_mask
        P.put(a, P.shift(sub, 1, 1) & ~sub & m, tuple(cols[0]))
        thread = sub & m
        # drawn on the cloth in cream ink with a pen: the ink sits thicker in a few places
        P.put(a, thread, P.C('parch', 7))
        P.put(a, thread & (P.vnoise(W, H, 1.6, rng, 1) > 0.35), P.C('parch', 6))
    e = m & ~P.erode(m, 1)
    P.put(a, e & (X > 1), tuple(cols[0]))
    # the end has frayed: the weave unravels in a ragged fringe, a few loose weft threads out past it
    fr = random.Random(zlib.crc32(ramp.encode()) % 991 + 7)
    for y in range(2, H - 3):
        cut = fr.choice((0, 1, 1, 2, 2, 3))
        if y < 5 or y > H - 7:
            cut = max(cut, 2)
        a[y, W - cut:] = 0
        if cut and fr.random() < 0.3:
            a[y, W - cut - 1, :3] = cols[min(n - 1, 3)]
        elif fr.random() < 0.18 and cut < 3 and a[y, W - cut - 1, 3]:
            a[y, W - cut - 1, :3] = cols[0]
    for y in (fr.randint(10, 18), fr.randint(26, 36)):
        a[y, W - 3:] = (*cols[min(n - 1, 3)], 255)
    return a


# ===================================================================================== 3D book parts
def block_edge(n_leaves=40, length=310, rng=None):
    """The page block's edge seen side on (fore-edge and near face): one column per leaf (top leaf
    first), rows along the edge. Fine parallel leaf lines in cream paper, each leaf unbroken along its
    whole length: light and shade alternate leaf by leaf, a signature's fold shows as a darker line
    every few leaves, deeper leaves sit a little further in shadow, the edge darkens gently along its
    length, and here and there one leaf stands a touch proud (lighter) or sits back (darker) for a
    stretch. No patches, no pattern."""
    rng = rng or random.Random(41)
    a = P.canvas(n_leaves, length)
    t = np.arange(length) / max(1, length - 1)
    sig = rng.randint(5, 7)
    for x in range(n_leaves):
        base = (5.2 if x % 2 == 0 else 4.25) + rng.uniform(-0.2, 0.2) - 0.7 * x / n_leaves
        if x % sig == sig - 1:
            base -= 0.85                                   # the fold of a signature
        ph, fr = rng.uniform(0, 2 * math.pi), rng.uniform(0.8, 1.8)
        v = base + 0.5 * (0.5 - t) + 0.14 * np.sin(t * fr * 2 * math.pi + ph)
        for _ in range(rng.choice((0, 0, 1, 1, 2))):
            y0, ln = rng.randrange(length), rng.randint(12, 70)
            v[y0:y0 + ln] += rng.choice((0.75, -0.7))
        idx = np.clip(np.round(v), 2, 7).astype(int)
        a[:, x, :3] = P.R('paper')[idx]
        a[:, x, 3] = 255
    return a


def board_edge(length=276, rng=None, corners=(True, False)):
    """A board's cut edge (its thickness, 5 rows): oxblood leather turned over the edge, rubbed
    lighter along the top arris, and brass where a corner piece wraps it."""
    rng = rng or random.Random(43)
    H = 5
    a = P.canvas(length, H)
    X, Y = _g(length, H)
    v = 0.62 - 0.12 * Y / H + 0.06 * P.vnoise(length, H, 6, rng, 1)
    rgb, _ = P.quant(np.clip(v, 0, 0.999), 'leath', 2, 6, dither=0.3)
    P.put(a, np.ones((H, length), bool), rgb)
    P.put(a, Y < 1, P.C('suede', 3))
    for left, on in zip((True, False), corners):
        if not on:
            continue
        br = (X < 16) if left else (X > length - 16)
        hv = 0.45 + 0.4 * np.exp(-((Y - 1.5) / 1.2) ** 2)
        brgb, _ = P.quant(np.clip(hv, 0, 0.999), 'brass', 2, 6)
        P.put(a, br, brgb)
        P.put(a, br & (Y < 1), P.C('brass', 7))
    return a


def spine_tex(H=310, W=24, rng=None):
    """The rounded leather spine, unrolled: columns run round the curve (top of the round first),
    raised bands across it."""
    rng = rng or random.Random(47)
    a = P.canvas(W, H)
    X, Y = _g(W, H)
    v = 0.58 + 0.06 * P.vnoise(W, H, 5, rng, 2)
    for by in (40, 92, 144, 196, 248):
        v += 0.22 * np.exp(-((Y - by) / 2.2) ** 2) - 0.14 * np.exp(-((Y - by - 3.2) / 1.2) ** 2)
    rgb, _ = P.quant(np.clip(v, 0, 0.999), 'leath', 2, 7, dither=0.35)
    P.put(a, np.ones((H, W), bool), rgb)
    # gilt rules beside each band
    for by in (40, 92, 144, 196, 248):
        for dy in (-4, 5):
            P.put(a, (np.abs(Y - (by + dy)) < 0.5) & (P.vnoise(W, H, 3, rng, 1) > -0.4), P.C('brass', 4))
    # the head of the spine split, threads come loose; the tail rubbed through
    import recipe_book_wear as WR
    WR.spine_split(a, random.Random(53), 18, W / 2)
    tail = (Y > H - 5) & (P.vnoise(W, H, 2.0, rng, 1) > -0.1)
    P.put(a, tail, P.C('suede', 2))
    return a


def clasp():
    """The close button: a leather strap (it wraps the fore-edge) ending in a domed brass catch with a
    keyhole, the lamp's highlight on the dome. 34 x 26."""
    rng = random.Random(53)
    W, H = 34, 26
    a = P.canvas(W, H)
    X, Y = _g(W, H)
    strap = (X > 0) & (X < 24) & (Y > 6) & (Y < 19)
    v = 0.5 + 0.22 * np.exp(-((Y - 9) / 3.5) ** 2) - 0.15 * (Y > 16) + 0.05 * P.vnoise(W, H, 3, rng, 1)
    rgb, _ = P.quant(np.clip(v, 0, 0.999), 'leath', 2, 7, dither=0.2)
    P.put(a, strap, rgb)
    P.put(a, strap & (Y > 17), P.C('leath', 1))
    st = strap & ((np.abs(Y - 8.5) < 0.5) | (np.abs(Y - 16.5) < 0.5)) & (np.floor(X) % 3 == 0) & (X > 2) & (X < 20)
    P.put(a, st, P.C('suede', 3))
    cx, cy, r = 23.5, 12.5, 8.6
    d = np.hypot(X - cx, Y - cy)
    dome = d < r
    nz = np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
    nx, ny = (X - cx) / r, (Y - cy) / r
    L = np.array([-0.5, -0.6, 0.62]); L /= np.linalg.norm(L)
    lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    hv = 0.12 + 0.8 * lam ** 1.4
    brgb, _ = P.quant(np.clip(hv, 0, 0.999), 'brass', 1, 6, dither=0.0)
    P.put(a, dome, brgb)
    # rim: a turned bead round the dome
    P.put(a, dome & (d > r - 1.2), P.C('brass', 2))
    P.put(a, dome & (d > r - 1.2) & (X < cx - 2) & (Y < cy - 1), P.C('brass', 5))
    spec = dome & (np.hypot(X - (cx - 3.2), Y - (cy - 3.4)) < 1.7)
    P.put(a, spec, P.C('brass', 7))
    P.put(a, dome & (np.hypot(X - (cx - 2.4), Y - (cy - 4.4)) < 0.8), (255, 255, 236))
    hole = (np.hypot(X - cx, Y - (cy - 0.6)) < 1.6) | ((np.abs(X - cx) < 0.7) & (Y > cy) & (Y < cy + 3.2))
    P.put(a, hole, P.C('brass', 0))
    P.put(a, P.shift(hole, 1, 1) & ~hole & dome, P.C('brass', 5))
    return P.finish(a, 2, 1, 0)


def ribbon(rng=None, w=6, h=120):
    """The silk ribbon, front (lit red) and back (deeper) in one strip: column 0 the front's
    tone along the length (shaded by the JS from the twist), column 1 the back."""
    rng = rng or random.Random(59)
    a = P.canvas(4, h)
    for y in range(h):
        sheen = (y % 7) in (0, 1)
        a[y, 0, :3] = P.C('rubric', 4 if sheen else 3)
        a[y, 1, :3] = P.C('rubric', 2)
        a[y, 2, :3] = P.C('rubric', 1)
        a[y, 3, :3] = P.C('rubric', 5)
        a[y, :, 3] = 255
    return a


# ===================================================================================== pop-ups
POP_CARD = (249, 243, 222)       # white card stock: a step lighter than the page it stands on
POP_FOLD = (232, 220, 190)       # the foot, turned a little from the lamp where it goes into the fold
POP_CUT = (176, 146, 110)        # the die-cut edge, so the piece reads apart from the paper behind it
POP_BACK = (236, 226, 198)
POP_FOOT = 4                     # rows of foot strip under the art (the renderer runs it on into the gutter)


def _label(m):
    """4-connected components of a mask: (labels, count)."""
    H, W = m.shape
    lab = np.zeros((H, W), np.int32)
    n = 0
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]:
            continue
        n += 1
        st = [(y0, x0)]
        lab[y0, x0] = n
        while st:
            y, x = st.pop()
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    st.append((yy, xx))
    return lab, n


def popup_piece(art, cx, rim=2, reach=9):
    """A pop-up piece die-cut from white card. art: the painted subject (RGBA, drawn at the size it is
    shown, 1:1). cx: where the art's centre stands, in page px from the gutter (negative = over the left
    page). Round the subject goes a narrow card rim (holes it encloses are card too); under it runs a
    foot strip across the gutter, `reach` px past it each side, which the V-fold tabs fold out of.
    Returns (front, back, x0): back is the bare card seen from behind (mirrored); x0 is the page x of
    column 0 (so the gutter is at column -x0)."""
    m0 = art[..., 3] > 0
    # stray specks far from the subject would come out as confetti: keep only the real pieces
    lab, n = _label(P.dilate(m0, rim))
    if n > 1:
        sizes = np.bincount(lab[m0], minlength=n + 1)
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes[1:] >= max(40, 0.05 * sizes[1:].max())
        m0 &= keep[lab]
        art = art.copy()
        art[~m0] = 0
    ys, xs = np.nonzero(m0)
    art = art[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    m0 = art[..., 3] > 0
    ah, aw = m0.shape
    ax0 = int(round(cx - aw / 2))                      # page x of the art's left column
    L = min(ax0 - rim - 1, -reach - 1)
    R = max(ax0 + aw + rim + 1, reach + 2)
    W, H = R - L, ah + rim + 1 + POP_FOOT
    g = -L                                             # the gutter's column
    out = P.canvas(W, H)
    ox, oy = ax0 - L, rim + 1
    m = np.zeros((H, W), bool)
    m[oy:oy + ah, ox:ox + aw] = m0
    card = P.dilate(m, rim) & ~m
    # the foot: from under the subject's own footing (its lowest rows) across the gutter
    fb = oy + ah                                       # first row under the art
    # every separate piece of the subject stands on the foot: under its lowest few px the card runs
    # straight down to the strip (a short post), and the strip spans all of them and the gutter
    X, Y = _g(W, H)
    lab, n = _label(P.dilate(m, rim))
    posts = np.zeros((H, W), bool)
    xs_all = [g - reach, g + reach]
    for k in range(1, n + 1):
        cm = m & (lab == k)
        if not cm.any():
            continue
        yb = np.nonzero(cm.any(1))[0].max()
        # it sits on what it has within a few px of its lowest point (a mound on its whole base)
        near = cm[max(0, yb - 5):yb + 1].any(0)
        cols = np.nonzero(near)[0]
        low = np.where(cm.any(0), H - 1 - np.argmax(cm[::-1], axis=0), -1)
        for x in cols:
            posts[low[x] + 1:fb, x] = True
        xs_all += [cols.min(), cols.max()]
    f0, f1 = min(xs_all), max(xs_all)
    foot = np.zeros((H, W), bool)
    foot[fb - 1:, f0:f1 + 1] = True
    card |= foot | ((posts | (P.dilate(posts, 1) & (Y >= fb - 2))) & ~m)
    # die-cut from one piece: whatever the outline encloses is card too
    solid = m | card
    outside = np.zeros((H, W), bool)
    outside[0, :] = outside[:, 0] = outside[:, -1] = True
    outside &= ~solid
    while True:
        grown = P.dilate(outside, 1, diag=False) & ~solid
        if (grown == outside).all():
            break
        outside = grown
    card |= ~outside & ~m
    solid = m | card
    # paint: the subject 1:1 (its washed edge pixels sit on the card), white card round it
    a = out
    P.put(a, card, POP_CARD)
    a[m, :3] = art[m0][:, :3]
    a[m, 3] = 255
    # the foot turns away from the lamp into the fold
    P.put(a, foot & ~m & (Y >= H - 2), POP_FOLD)
    # the cut edge: one px round the outline (not along the bottom row, which runs on into the gutter)
    e = solid & ~P.erode(solid, 1)
    e[H - 1, f0 + 1:f1] = False
    P.put(a, e & ~m, POP_CUT)
    back = P.canvas(W, H)
    P.put(back, solid, POP_BACK)
    P.put(back, e, POP_CUT)
    return a, back[:, ::-1].copy(), int(L)


# ===================================================================================== the desk
def desk(W=640, H=360, seed=61):
    """A close-up of the dark wooden desk the ledger lies on, seen from the brewer's chair: walnut
    planks running away from you (converging a little), varnish worn at the near edge, grain laid in
    long hand-placed strokes, a few knots and fine scratches; warm lamplight falls from the upper left
    into a pool where the book lies, the corners sink into dusk."""
    rng = random.Random(seed)
    X, Y = _g(W, H)
    ramp = [(14, 9, 10), (22, 13, 13), (32, 19, 16), (44, 26, 20), (58, 35, 25), (74, 45, 30), (92, 57, 36),
            (112, 71, 43), (134, 88, 52), (160, 110, 66), (188, 138, 86)]
    # perspective: a point at screen (x, y) lies on the desk at world u (across) and t (depth)
    s = 0.93 + 0.13 * (Y / H)                        # scale grows toward you
    cx = W / 2
    u = (X - cx) / s                                 # across the desk
    t = Y / (0.5 * (0.93 + s))                       # along the planks
    PW = 66.0
    k = np.floor((u + 1000) / PW).astype(int)
    fu = ((u + 1000) / PW) - np.floor((u + 1000) / PW)
    plank_tone = np.array([rng.uniform(-0.06, 0.06) for _ in range(64)])
    v = 0.42 + plank_tone[k % 64]
    # grain: long strokes along the plank, wavy, with a figured centre in some planks
    g1 = P.vnoise(W, H, 3, rng, 2)
    from PIL import Image as _Im
    # grain: noise stretched far along the plank (each plank its own), bent by a slow wave
    gn = P.vnoise(W * 2, max(2, H // 10), 1.6, rng, 2)
    grain = np.zeros((H, W))
    for kk in np.unique(k):
        sel = k == kk
        r2 = random.Random(int(kk) * 7 + seed)
        ph = r2.uniform(0, 6)
        w = fu[sel] * PW + np.sin(t[sel] * 0.012 + ph) * r2.uniform(3, 8)
        gx = np.clip(((w * 1.7 + (kk % 9) * 140) % (W * 2)).astype(int), 0, W * 2 - 1)
        gy = np.clip((t[sel] / 10 + r2.uniform(0, 8)).astype(int) % gn.shape[0], 0, gn.shape[0] - 1)
        grain[sel] = gn[gy, gx]
    v += 0.07 * grain + 0.03 * g1
    # long dark streaks (the strokes of the grain), stretched along the plank
    st = P.vnoise(W, max(2, H // 14), 2, rng, 2)
    from PIL import Image
    st = np.array(Image.fromarray(((st + 1) * 127).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(float) / 127 - 1
    v += 0.05 * st
    # knots
    for _ in range(5):
        kx, ky = rng.uniform(40, W - 40), rng.uniform(30, H - 30)
        d = np.hypot((X - kx) / 1.0, (Y - ky) / 2.2)
        v -= 0.12 * np.exp(-(d / 3.2) ** 2)
        v += 0.03 * np.sin(d * 1.4) * np.exp(-d / 10)
    # seams between planks: a dark gap with the lit lip of the next plank
    seam = (fu < 1.2 / PW * s) | (fu > 1 - 0.6 / PW * s)
    lip = (fu >= 1.2 / PW * s) & (fu < 2.4 / PW * s)
    # lamplight: a warm pool from the upper left, the corners in dusk
    L = np.exp(-(((X - 250) / 300) ** 2 + ((Y - 150) / 210) ** 2))
    v = v * (0.34 + 1.0 * L)
    v -= 0.07 * (1 - L)
    n = len(ramp)
    cl = (P.vnoise(W, H, 1.5, rng, 1) + 1) / 2
    f = np.clip(v, 0, 0.999) * (n - 1)
    idx = np.clip(np.floor(f + 0.5 * (cl - 0.5) + 0.5).astype(int), 0, n - 1)
    idx = np.where(seam, np.maximum(0, idx - 3), idx)
    idx = np.where(lip, np.minimum(n - 1, idx + 1), idx)
    a = np.zeros((H, W, 4), np.uint8)
    cols = np.array(ramp)
    a[..., :3] = cols[idx]
    a[..., 3] = 255
    # varnish sheen: short warm highlight strokes along the grain where the lamp is strongest
    for _ in range(220):
        x0, y0 = rng.uniform(0, W), rng.uniform(0, H)
        lv = math.exp(-(((x0 - 250) / 300) ** 2 + ((y0 - 150) / 210) ** 2))
        if rng.random() > lv:
            continue
        ln = rng.randint(4, 14)
        for i in range(ln):
            yy = int(y0 + i)
            xx = int(x0 + 0.05 * i * (x0 - cx) / 300)
            if 0 <= xx < W and 0 <= yy < H:
                c = a[yy, xx, :3].astype(int)
                j = int(np.argmin(((cols - c) ** 2).sum(1)))
                a[yy, xx, :3] = cols[min(n - 1, j + 1)]
    # a few fine scratches across the grain
    for _ in range(14):
        x0, y0 = rng.uniform(0, W), rng.uniform(0, H)
        ang = rng.uniform(-0.5, 0.5)
        ln = rng.randint(6, 22)
        for i in range(ln):
            xx, yy = int(x0 + math.cos(ang) * i), int(y0 + math.sin(ang) * i)
            if 0 <= xx < W and 0 <= yy < H and rng.random() < 0.8:
                c = a[yy, xx, :3].astype(int)
                j = int(np.argmin(((cols - c) ** 2).sum(1)))
                a[yy, xx, :3] = cols[min(n - 1, j + 2)]
    # warm the lit pool a touch (lamp colour), cool the dusk
    lit = L[..., None]
    out = a[..., :3].astype(float)
    out = out * (1 + 0.08 * lit * np.array([1.0, 0.4, -0.6])) * (1 - 0.06 * (1 - lit) * np.array([0.3, 0.1, -0.4]))
    a[..., :3] = np.clip(out, 0, 255).astype(np.uint8)
    return a
