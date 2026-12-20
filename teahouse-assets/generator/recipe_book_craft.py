"""Hand-made parts of the tea master's ledger as a physical object: the painted mount, the specimen
card stock, the ruled thumbnail frames, the cloth tabs, the edges of boards and page block (for the 3D
book), the brass clasp, paper pop-ups and the desk the book lies on.

All painted at native density with the brush helpers (recipe_book_brush): uneven washes, hand-ruled
ink lines that wobble and cross at the corners, clusters instead of gradients.
"""
import math
import random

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


def plate_frame(w=176, h=192):
    """The specimen plate's mount: painted card, a hand-ruled double rule (pen line outside, hairline
    inside) whose strokes cross at the corners, a ruled caption band."""
    rng = random.Random(5)
    a = stock(w, h, rng, base=0.7, lo=4, hi=8)
    BR.ink_frame(a, 5.5, 5.5, w - 6.5, h - 6.5, rng, INK, over=3.0, w0=2.0, w1=1.2, wob=0.3)
    BR.ink_frame(a, 8.5, 8.5, w - 9.5, h - 9.5, rng, HAIR, over=1.6, w0=1.2, w1=0.9, wob=0.25)
    BR.ink_path(a, [(15, h - 24.5), (w - 15, h - 24.5)], rng, HAIR, 1.1, 0.85, 0.35)
    # the mount's edge: a slightly ragged cut, lighter where the lamp catches it
    X, Y = _g(w, h)
    cut = (X < 1) | (Y < 1) | (X > w - 1) | (Y > h - 1)
    P.shift_ramp(a, cut, -1)
    a[0, 0, 3] = a[0, w - 1, 3] = a[h - 1, 0, 3] = a[h - 1, w - 1, 3] = 0
    return a


CARD_W, CARD_H = 98, 106
WIN = (7, 7, 84, 78)


def card(locked=False):
    """The specimen card: painted card stock, the window ruled in ink (strokes run past the corners),
    a ruled caption line. The card's thickness, lifted corner and shadow are drawn by the 3D page.
    Returns (rgba, window (x, y, w, h))."""
    rng = random.Random(23 if not locked else 29)
    w, h = CARD_W, CARD_H
    a = stock(w, h, rng, base=0.74, lo=4, hi=8, edge=0.08)
    wx, wy, ww, wh = WIN
    X, Y = _g(w, h)
    win = (X > wx) & (X < wx + ww) & (Y > wy) & (Y < wy + wh)
    # the window is washed a shade warmer than the card
    P.shift_ramp(a, win, -1)
    BR.ink_frame(a, wx - 1.5, wy - 1.5, wx + ww + 0.5, wy + wh + 0.5, rng, HAIR if locked else INK,
                 over=2.4, w0=1.5, w1=1.05, wob=0.4)
    BR.ink_path(a, [(12, h - 19.5), (w - 12, h - 19.5)], rng, HAIR, 1.0, 0.8, 0.3)
    a[0, 0, 3] = a[0, w - 1, 3] = a[h - 1, 0, 3] = a[h - 1, w - 1, 3] = 0
    return a, WIN


def window_bg(card_rgba):
    """The colour the window was washed with (for the locked stamps)."""
    wx, wy, ww, wh = WIN
    sub = card_rgba[wy + 4:wy + wh - 4, wx + 4:wx + ww - 4, :3].reshape(-1, 3)
    vals, cnt = np.unique(sub, axis=0, return_counts=True)
    return tuple(int(v) for v in vals[cnt.argmax()])


def thumb_frame(rng=None):
    """34 x 34: a small ruled box round a 30 x 30 window (window at 2, 2)."""
    rng = rng or random.Random(31)
    a = stock(34, 34, rng, base=0.66, lo=4, hi=7, edge=0.0)
    a[..., 3] = 0
    X, Y = _g(34, 34)
    win = (X > 2) & (X < 32) & (Y > 2) & (Y < 32)
    a[win, 3] = 255
    BR.ink_frame(a, 1.5, 1.5, 32.5, 32.5, rng, P.C('sepia', 2), over=1.2, w0=1.4, w1=1.0, wob=0.3)
    return a


# ===================================================================================== cloth tabs
def tab(ramp, icon_mask=None):
    """A cloth tongue glued round the fore-edge (x < 6 lies on the page, the fold at x = 6, the rest
    stands off the edge): woven cloth with a soft weave, the crease of the fold lit on its upper lip, a
    darker underside showing its thickness along the bottom, a rounded tip catching the lamp, a stitched
    glue line; the section's emblem embroidered in cream."""
    TW = 18
    W, H = TW + 6, 46
    rng = random.Random(hash(ramp) % 997)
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
        P.put(a, thread, P.C('parch', 7))
        # embroidered: every other stitch row a shade darker
        P.put(a, thread & (np.floor(Y) % 2 == 0) & (np.floor(X + Y) % 3 == 0), P.C('parch', 5))
    e = m & ~P.erode(m, 1)
    P.put(a, e & (X > 1), tuple(cols[0]))
    return a


# ===================================================================================== 3D book parts
def block_edge(n_leaves=40, length=310, rng=None):
    """The page block's edge seen side on (fore-edge and near face): one column per leaf (top leaf
    first), rows along the edge. Gilt, worn through to the cream sheets in places."""
    rng = rng or random.Random(41)
    a = P.canvas(n_leaves, length)
    wear = P.vnoise(n_leaves, length, 9, rng, 2)
    for x in range(n_leaves):
        for y in range(length):
            light = (x % 2 == 0)
            if wear[y, x] < 0.15:
                c = P.C('brass', 5 if light else 4)
                if (y * 7 + x * 13) % 29 == 0:
                    c = P.C('brass', 6)
            else:
                c = P.C('paper', 4 if light else 2)
            a[y, x, :3] = c
            a[y, x, 3] = 255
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
PAPER_RIM = (246, 237, 204)
PAPER_CUT = (198, 168, 128)


def popup(art, size=54, pad=3):
    """A paper cut-out for a pop-up: the painted subject boxed down to size, a die-cut paper rim round
    it and a fold foot along the bottom. Returns (front, back) RGBA."""
    import recipe_book_ingredients as I
    sub = I.thumb_from(art, size - 2 * pad, 0)
    S = size
    out = P.canvas(S, S)
    h, w = sub.shape[:2]
    ox, oy = (S - w) // 2, S - pad - h - 2
    out[oy:oy + h, ox:ox + w] = sub
    m = out[..., 3] > 0
    rim = P.dilate(m, 2) & ~m
    ys, xs = np.nonzero(m)
    foot = np.zeros((S, S), bool)
    fy = ys.max() + 1
    cx = (xs.min() + xs.max()) / 2
    hw = max(8, (xs.max() - xs.min()) * 0.3)
    X, Y = _g(S, S)
    foot |= (np.abs(X - cx) < hw) & (Y >= fy - 2) & (Y < fy + 3)
    rim |= foot & ~m
    # die-cut from one piece of card: whatever the art encloses is card too
    outside = np.zeros((S, S), bool)
    outside[0, :] = outside[-1, :] = outside[:, 0] = outside[:, -1] = True
    outside &= ~(m | rim)
    while True:
        grown = P.dilate(outside, 1, diag=False) & ~(m | rim)
        if (grown == outside).all():
            break
        outside = grown
    rim |= ~outside & ~m
    P.put(out, rim, PAPER_RIM)
    allm = m | rim
    e = allm & ~P.erode(allm, 1)
    P.put(out, e & ~m, PAPER_CUT)
    back = P.canvas(S, S)
    P.put(back, allm, (232, 218, 182))
    P.put(back, e, PAPER_CUT)
    # the back is printed with nothing; a faint fold crease down the middle
    P.put(back, allm & (np.abs(X - cx) < 0.5), (214, 196, 156))
    return out, back[:, ::-1].copy()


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
